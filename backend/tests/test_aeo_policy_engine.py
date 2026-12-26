"""Testes do Africa Economic Observatory (AEO) & Policy Intelligence Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.markets.aeo_use_cases import (
    ApplyAeoMacroToIpoUseCase,
    CreateAeoAlertUseCase,
    ExportAeoOutlookPdfUseCase,
    GetAeoOverviewUseCase,
    SimulateAeoPolicyUseCase,
    SyncAeoWorldBankUseCase,
)
from app.domain.catalog.aeo_countries_seed import (
    get_seed_aeo_countries,
    get_seed_regulatory_alerts,
)
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError
from tests.test_ipo_valuation_module import _StubSubRepo
from tests.test_viabiliza_markets import _MemMandateRepo


class _MemAeoRepo:
    def __init__(self) -> None:
        self.countries = {c["country_code"]: dict(c) for c in get_seed_aeo_countries()}
        self.alerts = [dict(a) for a in get_seed_regulatory_alerts()]

    def list_countries(self, *, region=None):
        rows = list(self.countries.values())
        if region and region.upper() != "ALL":
            rows = [r for r in rows if region.upper() in r["region_group"].upper()]
        return rows

    def get_country(self, country_code: str):
        return self.countries.get(country_code.upper())

    def upsert_countries(self, rows):
        for r in rows:
            self.countries[r["country_code"]] = dict(r)
        return list(rows)

    def list_alerts(self, *, country_code=None, limit=30):
        rows = list(self.alerts)
        if country_code and country_code.upper() != "ALL":
            rows = [a for a in rows if a["country_code"] == country_code.upper()]
        return rows[:limit]

    def create_alert(self, row):
        item = {**row, "id": str(uuid4()), "published_date": "2026-12-04"}
        self.alerts.insert(0, item)
        return item


class AeoPolicyEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = _MemAeoRepo()
        self.sub_repo = _StubSubRepo(plan_code="ipo_advisory")
        self.sub_svc = SubscriptionService(self.sub_repo)
        self.ipo_ent = IpoEntitlementService(self.sub_repo, self.sub_svc)
        self.consultant = SimpleNamespace(id=uuid4(), role=UserRole.FINANCIAL, email="ana@viabiliza.ao")

    def test_overview_covers_22_countries_10_indices_and_reforms(self) -> None:
        res = GetAeoOverviewUseCase(self.repo).execute(country_code="AO")
        self.assertGreaterEqual(res["summary"]["countries_covered"], 22)
        ao = res["selected_country"]
        self.assertEqual(ao["country_code"], "AO")
        ps = ao["policy_scores"]
        for key in (
            "overall_aeo_index",
            "macroeconomic_risk_score",
            "fiscal_sustainability_index",
            "monetary_stability_score",
            "debt_risk_index",
            "investment_attractiveness_score",
            "sector_opportunity_index",
            "national_competitiveness_index",
            "trade_performance_index",
            "national_esg_index",
        ):
            self.assertGreaterEqual(ps[key], 0.0)
            self.assertLessEqual(ps[key], 100.0)
        self.assertEqual(len(ao["top_reforms"]), 10)
        self.assertIn("optimistic", ao["scenarios"])
        self.assertGreater(len(res["sector_opportunities"]), 0)

    def test_policy_simulator_angola_vat_cut_14_to_10(self) -> None:
        sim = SimulateAeoPolicyUseCase(self.repo).execute(
            country_code="AO",
            new_vat_rate_pct=10.0,
            policy_rate_delta_bps=-100,
        )
        self.assertGreater(sim["impacts"]["gdp_delta_pp"], 0.0)
        self.assertGreater(sim["impacts"]["household_consumption_delta_pct"], 0.0)
        self.assertLess(sim["impacts"]["inflation_delta_pp"], 0.0)
        self.assertGreater(sim["methodology"]["open_fiscal_multiplier"], 0.5)

    def test_world_bank_sync_updates_and_outlook_pdf(self) -> None:
        class _FakeWbResp:
            status_code = 200

            def json(self):
                return [
                    {"page": 1},
                    [
                        {"countryiso3code": "AGO", "date": "2025", "value": 4.15},
                        {"countryiso3code": "ZAF", "date": "2025", "value": 2.05},
                    ],
                ]

        with patch("app.infrastructure.market_data.world_bank_adapter.requests.get", return_value=_FakeWbResp()):
            sync_res = SyncAeoWorldBankUseCase(self.repo).execute(user=self.consultant)
        self.assertGreaterEqual(sync_res["synced_countries"], 2)

        pdf_bytes, fname = ExportAeoOutlookPdfUseCase(self.repo).execute(country_code="AO", language="pt")
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertEqual(fname, "AEO_Outlook_AO_pt.pdf")
        self.assertGreater(len(pdf_bytes), 5000)

        with self.assertRaises(AuthorizationError):
            CreateAeoAlertUseCase(self.repo).execute(
                user=self.consultant,
                payload={"country_code": "AO", "title_pt": "Novo Aviso BNA", "summary_pt": "Ajuste cambial", "source_name": "BNA"},
            )

        admin_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, email="admin@viabiliza.ao")
        created = CreateAeoAlertUseCase(self.repo).execute(
            user=admin_user,
            payload={"country_code": "AO", "title_pt": "Novo Aviso BNA", "summary_pt": "Ajuste cambial", "source_name": "BNA"},
        )
        self.assertEqual(created["country_code"], "AO")

    def test_apply_aeo_macro_to_ipo_mandate(self) -> None:
        mandate = IpoMandate(
            id=uuid4(),
            owner_id=self.consultant.id,
            client_company_id=None,
            project_id=None,
            company_name="Banco Angolano Teste SA",
            exchange_code="BODIVA",
            listing_segment="MBA",
            country="AO",
            currency="AOA",
            sector="banking",
            is_fintech=False,
            auditor_name="Deloitte",
            legal_advisor="Legal",
            lead_coordinator="BFA",
            historical_financials=[],
            valuation_inputs={"drivers": {"base_revenue": 150_000_000_000}},
            readiness_checklist={},
            last_valuation_result={},
            status="structuring",
            last_calculated_at=datetime.now(timezone.utc),
        )
        m_repo = _MemMandateRepo(mandate)
        res = ApplyAeoMacroToIpoUseCase(self.repo, m_repo, self.ipo_ent).execute(
            user=self.consultant,
            mandate_id=mandate.id,
            country_code="AO",
        )
        self.assertEqual(res["applied_country"], "AO")
        self.assertAlmostEqual(res["applied_crp_pct"], 6.8)
        self.assertIn("football_field", res["mandate"]["last_valuation_result"])


if __name__ == "__main__":
    unittest.main()
