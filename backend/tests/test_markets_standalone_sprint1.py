"""Tests for ViabilizA+ Markets Standalone Portal Sprint 1 (Monthly, Passes 24h-7d, BODIVA 7/7, Public Snapshot)."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest

from flask import Flask

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.application.services.commercial_pricing_service import CommercialPricingService  # noqa: E402
from app.application.services.plan_capabilities import build_plan_capabilities  # noqa: E402
from app.application.use_cases.subscriptions.public_plans import (  # noqa: E402
    PrepareCheckoutUseCase,
    _catalog_fallback_plan,
)
from app.domain.catalog.plan_commercial_pricing import (  # noqa: E402
    ALL_CYCLE_DAYS,
    MARKETS_CYCLES,
    PLAN_AOA_PRICING,
)
from app.domain.catalog.sadc_markets_seed import (  # noqa: E402
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.exceptions.domain_exceptions import ValidationError  # noqa: E402
from app.domain.financial.market_analytics import (  # noqa: E402
    build_company_ohlc_series,
    build_exchange_liquidity_and_hhi,
    build_issuer_360_analytics,
    build_proprietary_indices,
)
from app.infrastructure.supabase.market_repository import _normalize_company_row  # noqa: E402
from app.presentation.api.v1.market_routes import public_markets_bp  # noqa: E402
from app.presentation.schemas.subscription_schemas import (  # noqa: E402
    CheckoutQuerySchema,
    InitiateAppyPayPaymentSchema,
)


class _StubSettingsRepo:
    def get_pricing_promotion(self) -> dict:
        return {"active": False, "discount_pct": 20}


class _StubSubRepo:
    def find_plan_by_code(self, code: str):
        return _catalog_fallback_plan(code)


class _StubFxRepo:
    def list_rates(self):
        return []


class _StubMarketRepo:
    def list_companies(self, **_kwargs):
        return get_seed_market_companies()

    def list_sovereign_yields(self):
        return get_seed_sovereign_yields()


class MarketsStandaloneSprint1TestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.pricing = CommercialPricingService(_StubSettingsRepo())
        self.sub_repo = _StubSubRepo()
        self.container = SimpleNamespace(
            market_repository=_StubMarketRepo(),
            fx_rate_repository=_StubFxRepo(),
            subscription_repository=self.sub_repo,
            commercial_pricing_service=self.pricing,
        )
        self.app = Flask(__name__)
        public_markets_bp.container = self.container  # type: ignore[attr-defined]
        self.app.register_blueprint(public_markets_bp)
        self.client = self.app.test_client()

    def test_markets_monthly_and_short_passes_pricing_and_durations(self) -> None:
        expected_days = {
            "pass_24h": 1,
            "pass_48h": 2,
            "pass_72h": 3,
            "pass_7d": 7,
            "monthly": 30,
            "semiannual": 180,
            "yearly": 365,
        }
        for cycle, days in expected_days.items():
            self.assertEqual(self.pricing.subscription_duration_days(cycle), days)
            self.assertEqual(ALL_CYCLE_DAYS[cycle], days)

        # Investor prices
        self.assertEqual(PLAN_AOA_PRICING["markets_investor"]["monthly"]["fixed"], 35_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_investor"]["pass_24h"]["fixed"], 5_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_investor"]["pass_48h"]["fixed"], 8_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_investor"]["pass_72h"]["fixed"], 11_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_investor"]["pass_7d"]["fixed"], 18_000)

        # Institutional prices
        self.assertEqual(PLAN_AOA_PRICING["markets_institutional"]["monthly"]["fixed"], 350_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_institutional"]["pass_24h"]["fixed"], 65_000)
        self.assertEqual(PLAN_AOA_PRICING["markets_institutional"]["pass_7d"]["fixed"], 220_000)

        # Checkout preparation works for monthly and passes
        checkout_uc = PrepareCheckoutUseCase(self.sub_repo, self.pricing)  # type: ignore[arg-type]
        for code in ("markets_investor", "markets_institutional"):
            for cycle in MARKETS_CYCLES:
                res = checkout_uc.execute(plan_code=code, billing_cycle=cycle, currency="AOA")
                self.assertEqual(res["billing_cycle"], cycle)
                self.assertEqual(res["amount"]["price_fixed_aoa"], PLAN_AOA_PRICING[code][cycle]["fixed"])

        # Legacy feasibility plans must keep mapping monthly -> semiannual cleanly
        starter_res = checkout_uc.execute(plan_code="starter", billing_cycle="monthly", currency="AOA")
        self.assertEqual(starter_res["billing_cycle"], "semiannual")

        # Invalid cycle for Markets fails cleanly
        with self.assertRaises(ValidationError):
            checkout_uc.execute(plan_code="markets_investor", billing_cycle="weekly", currency="AOA")

        # Marshmallow schemas allow passes & monthly
        for cy in ("monthly", "pass_24h", "pass_48h", "pass_72h", "pass_7d"):
            loaded_q = CheckoutQuerySchema().load({"plan_code": "markets_investor", "billing_cycle": cy, "currency": "AOA"})
            self.assertEqual(loaded_q["billing_cycle"], cy)
            loaded_pay = InitiateAppyPayPaymentSchema().load(
                {"plan_code": "markets_investor", "billing_cycle": cy, "payment_method": "ref"}
            )
            self.assertEqual(loaded_pay["billing_cycle"], cy)

    def test_markets_capabilities_decoupled_from_feasibility(self) -> None:
        inv_caps = build_plan_capabilities(_catalog_fallback_plan("markets_investor"))  # type: ignore[arg-type]
        self.assertTrue(inv_caps["markets_terminal"])
        self.assertFalse(inv_caps["markets_institutional"])
        self.assertFalse(inv_caps["ipo_valuation_module"])
        self.assertFalse(inv_caps["reports_bfa"])

        inst_caps = build_plan_capabilities(_catalog_fallback_plan("markets_institutional"))  # type: ignore[arg-type]
        self.assertTrue(inst_caps["markets_terminal"])
        self.assertTrue(inst_caps["markets_institutional"])
        self.assertTrue(inst_caps["aeo_simulator_and_export"])
        self.assertFalse(inst_caps["ipo_valuation_module"])

    def test_bodiva_7_equities_otnr_curve_and_public_endpoints(self) -> None:
        # Anonymous public snapshot
        snap_res = self.client.get("/api/v1/public/markets/snapshot?currency=AOA")
        self.assertEqual(snap_res.status_code, 200)
        snap = snap_res.get_json()

        bodiva_tickers = {c["ticker"] for c in snap["bodiva_companies"]}
        self.assertEqual(
            bodiva_tickers,
            {"BAIAAAAA", "BFAAAAAA", "SBAOAAAA", "BCGAAAAA", "UNTLAAAA", "ENSAAAAA", "BDVAAAAA"},
        )
        ao_yield_codes = {y["instrument_code"] for y in snap["sovereign_yields"] if y["country"] == "AO"}
        self.assertTrue({"AO-BT-91D", "AO-BT-182D", "AO-BT-364D", "AO-OTNR-2Y", "AO-OTNR-3Y", "AO-OTNR-5Y", "AO-OTNR-7Y", "AO-OTNR-10Y"}.issubset(ao_yield_codes))
        plan_codes = [p["code"] for p in snap["standalone_plans"]]
        self.assertEqual(plan_codes, ["markets_investor", "markets_institutional"])
        self.assertEqual(snap["standalone_plans"][0]["price_monthly_aoa"], 35_000)
        self.assertEqual(snap["standalone_plans"][0]["price_pass_24h_aoa"], 5_000)

        # Public SEO company page endpoint
        co_res = self.client.get("/api/v1/public/markets/companies/UNTLAAAA?currency=AOA")
        self.assertEqual(co_res.status_code, 200)
        co_data = co_res.get_json()
        self.assertEqual(co_data["company"]["ticker"], "UNTLAAAA")
        self.assertEqual(co_data["company"]["latest_price"], 27_000.0)
        self.assertGreater(len(co_data["peers"]), 0)

        missing_res = self.client.get("/api/v1/public/markets/companies/NONEXISTENT")
        self.assertEqual(missing_res.status_code, 404)

    def test_sprint2_proprietary_indices_ohlc_hhi_and_issuer_360(self) -> None:
        companies = get_seed_market_companies()
        yields = get_seed_sovereign_yields()

        # 1. Proprietary iViabilizA+ Indices (including Capped 20% and OT-NR)
        indices = build_proprietary_indices(companies, yields)
        codes = [ix["code"] for ix in indices]
        self.assertEqual(codes, ["iVAB-AO", "iVAB-AO20", "iVAB-AO20-USD", "iVAB-SADC", "iVAB-OT"])
        ao20 = next(ix for ix in indices if ix["code"] == "iVAB-AO20")
        self.assertEqual(len(ao20["series"]), 60)
        self.assertEqual(ao20["constituents_count"], 7)
        for wt in ao20["weights"]:
            self.assertLessEqual(wt["effective_weight_pct"], 20.01)

        # 2. HHI Exchange Concentration
        hhi_map = build_exchange_liquidity_and_hhi(companies, target_ccy="AOA")
        self.assertIn("BODIVA", hhi_map)
        self.assertGreater(hhi_map["BODIVA"]["hhi"], 1500)
        self.assertIn(hhi_map["BODIVA"]["top1_ticker"], {"BAIAAAAA", "BFAAAAAA", "UNTLAAAA"})

        # 3. 60-Session OHLC + MM20 + MM50 + 360 Analytics on Public Endpoint
        co_res = self.client.get("/api/v1/public/markets/companies/BAIAAAAA?currency=AOA")
        self.assertEqual(co_res.status_code, 200)
        comp = co_res.get_json()["company"]
        ohlc = comp["ohlc_series"]
        self.assertEqual(len(ohlc["bars"]), 60)
        self.assertIn("mm20", ohlc["bars"][-1])
        self.assertIn("mm50", ohlc["bars"][-1])
        self.assertGreaterEqual(ohlc["stats"]["high_52w"], comp["latest_price"])

        a360 = comp["analytics_360"]
        self.assertGreater(a360["liquidity"]["days_to_exit_500k_usd"], 0)
        self.assertGreater(a360["state_exposure"]["overall_score"], 0)
        self.assertIn(a360["financial_soundness"]["grade"], {"A", "B+", "B", "C"})

        # 4. Dynamic Multiple Coherence (fixes stale DB P/E after market_cap update)
        stale_row = {
            "ticker": "BAIAAAAA",
            "market_cap": 1_769_950_000_000.0,
            "net_income_ttm": 168_000_000_000.0,
            "ebitda_ttm": 225_000_000_000.0,
            "total_equity": 642_000_000_000.0,
            "net_debt": -74_525_000_000.0,
            "pe_ratio": 6.31,
            "ev_ebitda": 4.38,
        }
        norm = _normalize_company_row(stale_row)
        self.assertAlmostEqual(norm["pe_ratio"], 10.54, places=2)
        self.assertGreater(norm["ev_ebitda"], 7.0)

        # Public snapshot exposes all 5 proprietary indices too
        snap_res = self.client.get("/api/v1/public/markets/snapshot?currency=AOA")
        self.assertEqual(snap_res.status_code, 200)
        self.assertEqual(len(snap_res.get_json()["indices"]), 5)


if __name__ == "__main__":
    unittest.main()
