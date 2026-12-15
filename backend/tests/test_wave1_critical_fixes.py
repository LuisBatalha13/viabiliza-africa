"""Regressão Onda 1 — Integridade de Cálculo, Paywall, Checkout AppyPay e Segurança."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import os
from types import SimpleNamespace
import unittest
from uuid import uuid4

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.application.services.terminal_monitoring_service import build_terminal_panel  # noqa: E402
from app.application.use_cases.financier.financier_portal_use_cases import (  # noqa: E402
    CreateFinancingDisbursementUseCase,
)
from app.application.use_cases.investcontrol.investcontrol_use_cases import (  # noqa: E402
    _can_write_investcontrol,
)
from app.application.use_cases.markets.aeo_use_cases import SimulateAeoPolicyUseCase  # noqa: E402
from app.application.use_cases.subscriptions.appy_pay_payments import _payment_instructions  # noqa: E402
from app.application.use_cases.subscriptions.public_plans import SubscribeToPlanUseCase  # noqa: E402
from app.domain.catalog.investcontrol_evm_engine import (  # noqa: E402
    _ind_map,
    build_approved_baseline_payload,
    simulate_change_order_impact,
)
from app.domain.enums.country import Country  # noqa: E402
from app.domain.enums.currency import Currency  # noqa: E402
from app.domain.enums.project_sector import ProjectSector  # noqa: E402
from app.domain.enums.project_status import ProjectStatus  # noqa: E402
from app.domain.enums.user_role import UserRole  # noqa: E402
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError  # noqa: E402
from app.infrastructure.pdf.report_themes import Paragraph, escape_xml_amps  # noqa: E402
from app.presentation.api.input_parsers import (  # noqa: E402
    parse_float_param,
    parse_int_param,
    parse_iso_datetime_param,
    parse_json_obj_param,
    parse_uuid_param,
)


class _MemSubRepo:
    def __init__(self) -> None:
        self.assigned = None

    def find_plan_by_code(self, _code: str):
        return None

    def assign_subscription(self, **kwargs):
        now = datetime.now(timezone.utc)
        self.assigned = kwargs
        return SimpleNamespace(
            **kwargs,
            id=uuid4(),
            starts_at=now,
            created_at=now,
            updated_at=now,
        )


class Wave1CriticalFixesTests(unittest.TestCase):
    def test_investcontrol_ind_map_and_change_order_zero_shift(self) -> None:
        analysis = SimpleNamespace(
            indicators={
                "items": [
                    {"key": "vpl", "value": 125_000_000.0},
                    {"key": "tir", "value": 24.8},
                    {"key": "payback_simple", "value": 3.2},
                    {"key": "dscr_min", "value": 1.45},
                ],
                "summary": {"vpl": 125_000_000.0, "tir": 24.8, "payback_simple": 3.2},
            },
            cash_flows={
                "years": [0, 1, 2, 3, 4, 5],
                "revenue": [0.0, 200.0, 220.0, 240.0, 260.0, 280.0],
                "opex": [0.0, 90.0, 95.0, 100.0, 105.0, 110.0],
                "ebitda": [0.0, 110.0, 125.0, 140.0, 155.0, 170.0],
                "free_cash_flow": [-100.0, 40.0, 45.0, 50.0, 55.0, 60.0],
                "debt_service": [0.0, 20.0, 20.0, 20.0, 20.0, 20.0],
                "dscr_annual": [None, 2.0, 2.25, 2.5, 2.75, 3.0],
                "discount_rate_pct": 12.0,
            },
            assumptions={"annual_revenue_year1": 200.0, "opex_annual": 90.0},
        )
        m = _ind_map(analysis)
        self.assertEqual(m["vpl"], 125_000_000.0)
        self.assertEqual(m["tir"], 24.8)
        self.assertEqual(m["payback_simple"], 3.2)

        proj = SimpleNamespace(
            id=uuid4(),
            name="Projeto Teste",
            currency=Currency.AOA,
            investment_amount=Decimal("100"),
            discount_rate=Decimal("12"),
        )
        snap = build_approved_baseline_payload(project=proj, cost_items=[], analysis=analysis, tasks=[])
        self.assertEqual(float(snap["target_npv"]), 125_000_000.0)
        self.assertEqual(float(snap["target_irr_pct"]), 24.8)
        self.assertEqual(float(snap["target_payback_years"]), 3.2)

        # Simulate 0-delta Change Order: FCF series must NOT double -I0 or shift +1 year!
        baseline = SimpleNamespace(
            cashflow_forecast_json=snap["cashflow_forecast_json"],
            baseline_capex_total=snap["baseline_capex_total"],
            baseline_revenue_y1=snap["baseline_revenue_y1"],
            baseline_opex_annual=snap["baseline_opex_annual"],
            target_npv=snap["target_npv"],
            target_irr_pct=snap["target_irr_pct"],
            target_dscr=snap["target_dscr"],
        )
        sim_zero = simulate_change_order_impact(baseline=baseline, delta_capex=0.0, delta_opex_annual=0.0, delta_days=0)
        # Exact NPV of [-100, 40, 45, 50, 55, 60] at 12% is ~76.18
        self.assertAlmostEqual(sim_zero["simulated_npv"], 76.18, places=1)
        self.assertAlmostEqual(sim_zero["simulated_irr_pct"], 37.35, places=1)

    def test_investcontrol_blocks_readonly_shared_viewer(self) -> None:
        owner_id = uuid4()
        viewer = SimpleNamespace(id=uuid4(), role=UserRole.FINANCIAL)
        project = SimpleNamespace(owner_id=owner_id)
        ctx = SimpleNamespace(actor=viewer, project=project, is_shared=True)
        readonly_caps = SimpleNamespace(can=lambda *_args, **_kw: False)
        self.assertFalse(_can_write_investcontrol(ctx, readonly_caps, "edit_project"))
        editor_caps = SimpleNamespace(can=lambda *_args, **_kw: True)
        self.assertTrue(_can_write_investcontrol(ctx, editor_caps, "edit_project"))

    def test_financier_disbursement_enforces_approved_limit_and_covenants(self) -> None:
        uid = uuid4()
        pid = uuid4()
        fid = uuid4()
        actor = SimpleNamespace(id=uid, role=UserRole.FINANCIAL, full_name="Promotor")
        project = SimpleNamespace(id=pid, owner_id=uid)
        financing = SimpleNamespace(
            id=fid,
            project_id=pid,
            bank_code="bfa",
            currency="AOA",
            approved_amount=Decimal("1000"),
            disbursed_amount=Decimal("600"),
        )
        uc_ceiling = CreateFinancingDisbursementUseCase(
            users=SimpleNamespace(find_by_id=lambda _id: actor),
            projects=SimpleNamespace(find_by_id=lambda _id: project),
            financing_repo=SimpleNamespace(find_by_id=lambda _id: financing),
            disbursements=SimpleNamespace(
                find_by_financing=lambda _fid: [SimpleNamespace(id=uuid4(), status="paid", paid_amount=Decimal("600"), approved_amount=Decimal("600"), requested_amount=Decimal("600"))]
            ),
            activity=SimpleNamespace(append=lambda **_k: None),
            policy=SimpleNamespace(can_operate_financing=lambda *_a, **_k: True),
            investcontrol=SimpleNamespace(list_covenants=lambda _pid: []),
        )
        with self.assertRaises(ValidationError):
            uc_ceiling.execute(actor_id=uid, financing_id=fid, requested_amount=Decimal("500"), purpose="Excesso")

        uc_cov = CreateFinancingDisbursementUseCase(
            users=SimpleNamespace(find_by_id=lambda _id: actor),
            projects=SimpleNamespace(find_by_id=lambda _id: project),
            financing_repo=SimpleNamespace(find_by_id=lambda _id: financing),
            disbursements=SimpleNamespace(find_by_financing=lambda _fid: []),
            activity=SimpleNamespace(append=lambda **_k: None),
            policy=SimpleNamespace(can_operate_financing=lambda *_a, **_k: True),
            investcontrol=SimpleNamespace(
                list_covenants=lambda _pid: [SimpleNamespace(code="MIN_DSCR", blocks_disbursement=True, status="breached")]
            ),
        )
        with self.assertRaises(ValidationError):
            uc_cov.execute(actor_id=uid, financing_id=fid, requested_amount=Decimal("100"), purpose="Covenant violado")

    def test_terminal_no_false_insolvency_when_billing_disconnected(self) -> None:
        proj = SimpleNamespace(
            currency=Currency.AOA,
            investment_amount=Decimal("10000000"),
            country=Country.ANGOLA,
            sector=ProjectSector.MANUFACTURING,
            status=ProjectStatus.APPROVED,
        )
        panel = build_terminal_panel(project=proj, analysis=None, integration=None, physical_pct=15.0)
        self.assertIsNone(panel["liquidity_index"])
        self.assertFalse(any(a.get("code") == "insolvency_risk" for a in panel["alerts"]))

    def test_appypay_ref_instructions_and_markets_subscribe_fallback(self) -> None:
        ref_instr = _payment_instructions(
            {"payment_method": "ref", "reference_entity": "00112", "reference_number": "99887766"}
        )
        self.assertIsNotNone(ref_instr)
        self.assertEqual(ref_instr["type"], "ref")
        self.assertEqual(ref_instr["entity"], "00112")

        sub_repo = _MemSubRepo()
        res = SubscribeToPlanUseCase(sub_repo).execute(
            user_id=uuid4(),
            plan_code="markets_investor",
            billing_cycle="pass_24h",
            payment_verified=True,
        )
        self.assertIsNotNone(res["subscription"])
        self.assertEqual(res["subscription"]["plan"]["code"], "markets_investor")

    def test_aeo_simulator_enforces_entitlement_for_free_user(self) -> None:
        user = SimpleNamespace(id=uuid4(), role=UserRole.USER)
        subs = SimpleNamespace(get_capabilities=lambda _uid: {"aeo_simulator_and_export": False})
        aeo_repo = SimpleNamespace(get_country=lambda _c: {})
        uc = SimulateAeoPolicyUseCase(aeo_repo, subscription_service=subs)
        with self.assertRaises(AuthorizationError):
            uc.execute(country_code="AO", user=user)

    def test_reportlab_xml_escape_preserves_tags_and_escapes_angles(self) -> None:
        escaped = escape_xml_amps("<b>Receita < 10M & Lucro > 2M</b> <script>bad</script>")
        self.assertIn("<b>", escaped)
        self.assertIn("</b>", escaped)
        self.assertIn("&lt; 10M &amp; Lucro &gt; 2M", escaped)
        self.assertIn("&lt;script&gt;", escaped)
        p = Paragraph("Empresa <Teste> & Parceria <b>OEA</b>")
        self.assertIsNotNone(p)

    def test_input_parsers_raise_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            parse_int_param("abc", "limit")
        with self.assertRaises(ValidationError):
            parse_float_param(float("nan"), "latitude")
        with self.assertRaises(ValidationError):
            parse_uuid_param("not-a-uuid", "user_id")
        with self.assertRaises(ValidationError):
            parse_iso_datetime_param("invalid-date", "from_date")
        with self.assertRaises(ValidationError):
            parse_json_obj_param("{bad-json", "payload")


if __name__ == "__main__":
    unittest.main()
