"""Testes de regressão do Gate 0 / Sprint 01 (VFTA 2027).

Cobre:
- V-FIN-06: Separação entre salvage_terminal (imobilizado) e wc_recovery_terminal (com sinal, sem clamp).
- V-FIN-08: Base consistente (private_i0) em ROIC e economic_profit quando há subvenção VGF.
- V-FIN-09: Identidade de Fisher sem clamp arbitrário -0.95 em hiperinflação.
- V-FIN-10: Sem dividend_payout_pct hardcoded (None -> None; explícito -> calculado).
- V-SEC-02: Claim assinada admin_depts no JWT.
- V-SEC-03: Bloqueio fail-closed em runtime hosted (RENDER=true) com segredos fracos.
- V-SEC-04: Escape HTML XSS em todos os campos da Proforma.
- V-SEC-05: Rejeição HTTP 400 de HTML arbitrário no endpoint PDF proforma.
- V-SEC-06: Ausência de fallback TLS verify=False no lookup AGT NIF.
"""

from decimal import Decimal
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

import requests

from app import create_app
from app.application.interfaces.token_service import TokenPayload
from app.application.services.proforma_generator_service import ProformaGeneratorService
from app.config import Config
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.scraping.agt_nif_lookup import AgtNifLookupService
from app.infrastructure.security.jwt_token_service import JwtTokenService


class _DummyTable:
    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class _DummySupabase:
    def table(self, _name: str):
        return _DummyTable()


class TestGate0FinancialCaveats(unittest.TestCase):
    def setUp(self):
        self.calc = ViabilityCalculator()
        self.rec = FinancialReconciliationEngine()

    def test_vfin06_salvage_and_signed_wc_recovery_negative_not_clamped(self):
        """Quando recover_working_capital_at_exit=True, WC negativo é reflectido com sinal (sem max(0,...))."""
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "100000",
                "revenue_growth_rate": "5",
                "opex_annual": "40000",
                "opex_growth_rate": "3",
                "discount_rate": "12",
                "debt_ratio": "0",
                "interest_rate": "10",
                "depreciation_years": 5,
                "salvage_value_pct": "10",
                "nfm_stock_days": 0,
                "nfm_receivable_days": 0,
                "nfm_payable_days": 120,
                "treasury_reserve_months": 0,
                "recover_working_capital_at_exit": True,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 100000.0)
        res = self.calc.calculate_indicators(assump, cf, 100000.0, 5)
        rep = self.rec.validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=100000.0,
            horizon_years=5,
        )
        self.assertTrue(rep.is_reconciled, f"Erros de reconciliação: {rep.errors}")
        self.assertAlmostEqual(cf.salvage_terminal, 10000.0, places=2)
        self.assertLess(cf.working_capital[-1], 0.0)
        self.assertLess(cf.wc_recovery_terminal, 0.0)
        cash_0 = float(cf.balance_sheet[0].get("cash", 0.0))
        self.assertAlmostEqual(cf.wc_recovery_terminal, cf.working_capital[-1] + cash_0, places=2)

    def test_vfin08_vgf_aligns_roic_and_economic_profit_to_private_base(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "80000",
                "opex_annual": "30000",
                "discount_rate": "12",
                "debt_ratio": "40",
                "interest_rate": "10",
                "vgf_grant_pct": "30",
                "depreciation_years": 5,
                "salvage_value_pct": "10",
                "working_capital_pct": "5",
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 100000.0)
        res = self.calc.calculate_indicators(assump, cf, 100000.0, 5)
        rep = self.rec.validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=100000.0,
            horizon_years=5,
        )
        self.assertTrue(rep.is_reconciled, f"Erros: {rep.errors}")
        private_i0 = round(cf.global_investment_i0 - cf.vgf_grant_amount, 2)
        self.assertAlmostEqual(abs(cf.free_cash_flow[0]), private_i0, places=2)
        by_key = {ind.key: ind.value for ind in res.indicators}
        unlev = cf.unlevered_tax
        total_nopat = sum(eb - ut for eb, ut in zip(cf.ebit[1:], unlev[1:]))
        expected_roic = (total_nopat / private_i0) * 100.0
        expected_ep = (total_nopat / 5.0) - (private_i0 * 0.12)
        self.assertAlmostEqual(by_key["roic"], round(expected_roic, 4), places=2)
        self.assertAlmostEqual(by_key["economic_profit"], round(expected_ep, 4), places=2)

    def test_vfin09_fisher_identity_preserved_in_hyperinflation(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "100000",
                "opex_annual": "40000",
                "discount_rate": "10",
                "inflation_rate": "2500",  # real_disc_rate = 1.1/26 - 1 = -0.9577 (< -0.95!)
                "debt_ratio": "0",
                "depreciation_years": 5,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 100000.0)
        res = self.calc.calculate_indicators(assump, cf, 100000.0, 5)
        by_key = {ind.key: ind.value for ind in res.indicators}
        self.assertAlmostEqual(by_key["inflation_adjusted_npv"], res.summary["vpl"], places=1)
        self.assertAlmostEqual(fm.npv(0.10, cf.free_cash_flow), res.summary["vpl"], places=1)

    def test_vfin10_sustainable_growth_requires_explicit_dividend_payout(self):
        base = {
            "annual_revenue_year1": "100000",
            "opex_annual": "40000",
            "discount_rate": "12",
            "debt_ratio": "40",
            "interest_rate": "10",
            "depreciation_years": 5,
        }
        assump_none = FinancialAssumptions.from_dict(base)
        cf_none = self.calc.build_cash_flows(assump_none, 5, 100000.0)
        res_none = self.calc.calculate_indicators(assump_none, cf_none, 100000.0, 5)
        val_none = next(i.value for i in res_none.indicators if i.key == "sustainable_growth")
        self.assertIsNone(val_none)

        assump_40 = FinancialAssumptions.from_dict({**base, "dividend_payout_pct": "40"})
        cf_40 = self.calc.build_cash_flows(assump_40, 5, 100000.0)
        res_40 = self.calc.calculate_indicators(assump_40, cf_40, 100000.0, 5)
        val_40 = next(i.value for i in res_40.indicators if i.key == "sustainable_growth")
        self.assertIsNotNone(val_40)
        equity = res_40.summary["equity_amount"]
        avg_ni = sum(cf_40.net_income[1:]) / 5.0
        expected_g = ((avg_ni / equity) * 100.0) * 0.60
        self.assertAlmostEqual(val_40, round(expected_g, 4), places=2)


class TestGate0SecurityRegressions(unittest.TestCase):
    def _build_app(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-service-role-key",
        )
        with patch("app.di.container.create_supabase_client", return_value=_DummySupabase()):
            app = create_app(cfg)
        return app, cfg

    def test_vsec02_jwt_carries_signed_admin_departments(self):
        _, cfg = self._build_app()
        svc = JwtTokenService(cfg)
        uid = uuid4()
        token = svc.create_access_token(
            TokenPayload(
                user_id=uid,
                email="finance@viabiliza.test",
                role="user",
                admin_departments=("finance",),
            )
        )
        decoded = svc.decode_access_token(token)
        self.assertEqual(decoded.user_id, uid)
        self.assertEqual(decoded.role, "user")
        self.assertEqual(decoded.admin_departments, ("finance",))

    def test_vsec03_hosted_runtime_rejects_weak_secrets(self):
        cfg = Config(
            SECRET_KEY="dev-secret-key",
            JWT_SECRET_KEY="dev-jwt-key",
            FLASK_ENV="development",
            DEBUG=True,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-key",
        )
        with patch.dict(os.environ, {"RENDER": "true"}, clear=False):
            with self.assertRaises(ValueError):
                cfg.validate()

    def test_vsec04_proforma_escapes_xss_in_all_text_fields(self):
        svc = ProformaGeneratorService()
        xss = '<img src=x onerror="alert(1)">'
        out = svc.generate(
            sector="agricultura",
            target_budget=Decimal("1000000"),
            client_name=xss,
            client_tax_id=xss,
            client_address=xss,
            supplier_name=xss,
            supplier_nif=xss,
            custom_items=[{"name": xss, "quantity": 1, "unit_price": 1000}],
        )
        html = out["html"]
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)

    def test_vsec05_proforma_pdf_endpoint_rejects_raw_html(self):
        from datetime import datetime, timezone
        from app.domain.entities.user import User
        from app.domain.enums.user_role import UserRole

        app, cfg = self._build_app()
        uid = uuid4()
        now = datetime.now(timezone.utc)
        user = User(
            id=uid,
            email="u@viabiliza.test",
            password_hash="x",
            full_name="User Test",
            role=UserRole.USER,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        token = JwtTokenService(cfg).create_access_token(
            TokenPayload(user_id=uid, email=user.email, role="user")
        )
        client = app.test_client()
        unauth = client.post("/api/v1/companies/proforma/download-pdf", json={"html": "<script>1</script>"})
        self.assertEqual(unauth.status_code, 401)
        with patch.object(app.extensions["container"].user_repository, "find_by_id", return_value=user):
            resp = client.post(
                "/api/v1/companies/proforma/download-pdf",
                headers={"Authorization": f"Bearer {token}"},
                json={"html": "<script>alert(1)</script>"},
            )
        self.assertEqual(resp.status_code, 400)

    def test_vsec06_agt_nif_never_falls_back_to_verify_false(self):
        svc = AgtNifLookupService()
        verify_flags: list[bool] = []

        class _BoomSession:
            def get(self, *_args, **_kwargs):
                raise requests.exceptions.SSLError("TLS cert invalid")

            def post(self, *_args, **_kwargs):
                raise requests.exceptions.SSLError("TLS cert invalid")

        def _fake_session(*, verify: bool = True):
            verify_flags.append(verify)
            return _BoomSession()

        with patch.object(svc, "_session", side_effect=_fake_session):
            with self.assertRaises(LookupError):
                svc.lookup("5000123456")

        self.assertTrue(len(verify_flags) >= 1)
        self.assertTrue(all(v is True for v in verify_flags), f"Insecure verify flags: {verify_flags}")


if __name__ == "__main__":
    unittest.main()
