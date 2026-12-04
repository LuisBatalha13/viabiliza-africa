"""Testes do módulo ViabilizA+ Markets (Angola BODIVA + SADC, Yahoo 15m, Boletim BODIVA e integração /ipo)."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.application.services.fx_service import reset_runtime_fx_rates
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.markets.market_use_cases import (
    ApplyMarketPeersToIpoUseCase,
    GetMarketCompanyDetailUseCase,
    GetMarketsOverviewUseCase,
    GetSectorBenchmarksUseCase,
    ImportBodivaBulletinUseCase,
    SyncMarketsLiveUseCase,
)
from app.domain.catalog.sadc_markets_seed import (
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.enums.user_role import UserRole
from app.infrastructure.market_data.market_feed_adapter import parse_bodiva_bulletin_file
from tests.test_ipo_valuation_module import _StubSubRepo


class _MemMarketRepo:
    def __init__(self) -> None:
        self.companies = {c["ticker"]: dict(c) for c in get_seed_market_companies()}
        self.yields = {y["instrument_code"]: dict(y) for y in get_seed_sovereign_yields()}

    def list_companies(self, *, exchange_code=None, sector=None, query=None):
        rows = list(self.companies.values())
        if exchange_code and exchange_code.upper() != "ALL":
            rows = [r for r in rows if r["exchange_code"].upper() == exchange_code.upper()]
        if sector and sector.lower() != "all":
            rows = [r for r in rows if r["sector"].lower() == sector.lower()]
        if query:
            q = query.lower()
            rows = [r for r in rows if q in f"{r['ticker']} {r['company_name']}".lower()]
        return rows

    def get_company_by_ticker(self, ticker: str):
        return self.companies.get(ticker.upper())

    def upsert_companies(self, rows):
        out = []
        for r in rows:
            self.companies[r["ticker"]] = dict(r)
            out.append(dict(r))
        return out

    def list_sovereign_yields(self, *, country=None):
        rows = list(self.yields.values())
        if country and country.upper() != "ALL":
            rows = [r for r in rows if r["country"].upper() == country.upper()]
        return rows

    def upsert_sovereign_yields(self, rows):
        for r in rows:
            self.yields[r["instrument_code"]] = dict(r)
        return list(rows)


class _MemMandateRepo:
    def __init__(self, mandate: IpoMandate) -> None:
        self.mandate = mandate

    def find_by_id(self, mandate_id):
        return self.mandate if mandate_id == self.mandate.id else None

    def update(self, mandate: IpoMandate) -> IpoMandate:
        self.mandate = mandate
        return mandate


class ViabilizaMarketsTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_runtime_fx_rates()
        self.repo = _MemMarketRepo()
        self.sub_repo = _StubSubRepo(plan_code="ipo_advisory")
        self.sub_svc = SubscriptionService(self.sub_repo)
        self.ipo_ent = IpoEntitlementService(self.sub_repo, self.sub_svc)
        self.admin_user = SimpleNamespace(
            id=uuid4(),
            role=UserRole.ADMIN,
            email="admin@viabiliza.ao",
        )
        self.consultant_user = SimpleNamespace(
            id=uuid4(),
            role=UserRole.FINANCIAL,
            email="consultor@viabiliza.ao",
        )

    def test_overview_fx_conversion_and_filters(self) -> None:
        uc = GetMarketsOverviewUseCase(self.repo, None, self.sub_svc, self.ipo_ent)
        res = uc.execute(user=self.consultant_user, exchange_code="BODIVA", display_currency="USD")
        self.assertGreaterEqual(res["summary"]["total_companies"], 4)
        self.assertEqual(res["display_currency"], "USD")
        bai = next(c for c in res["companies"] if c["ticker"] == "BAIAAAAA")
        self.assertLess(bai["price_display"], bai["latest_price"])  # USD < AOA numeric

        det = GetMarketCompanyDetailUseCase(self.repo, None).execute(ticker="BAIAAAAA", display_currency="AOA")
        self.assertEqual(det["company"]["ticker"], "BAIAAAAA")
        self.assertGreater(len(det["sector_peers"]), 0)

    def test_bodiva_csv_bulletin_import_updates_price_and_multiples(self) -> None:
        csv_bytes = (
            "Codigo de Negociacao;ISIN;Ultima Cotacao;Variacao;Quantidade\n"
            "BAIAAAAA;AOBAI0000018;60.000,00;10,09;3200\n"
            "BFAAAAAA;AOBFA0000015;45.500,00;6,31;1800\n"
        ).encode("utf-8")
        res = ImportBodivaBulletinUseCase(self.repo).execute(
            user=self.consultant_user,
            filename="bodiva_fecho.csv",
            raw_bytes=csv_bytes,
        )
        self.assertEqual(res["updated_count"], 2)
        bai = self.repo.get_company_by_ticker("BAIAAAAA")
        self.assertAlmostEqual(bai["latest_price"], 60000.0)
        self.assertEqual(bai["data_freshness"], "bulletin_official")
        self.assertGreater(bai["pe_ratio"], 6.31)  # P/E subiu com o aumento da cotação

    def test_yahoo_sync_normalizes_zac_cents_to_zar(self) -> None:
        class _FakeResp:
            status_code = 200

            def __init__(self, px_cents: float) -> None:
                self._px = px_cents

            def json(self):
                return {
                    "chart": {
                        "result": [
                            {
                                "meta": {
                                    "currency": "ZAc",
                                    "regularMarketPrice": self._px,
                                    "chartPreviousClose": 23000.0,
                                    "regularMarketVolume": 1900000,
                                },
                                "timestamp": [1730000000, 1730086400],
                                "indicators": {"quote": [{"close": [23000.0, self._px]}]},
                            }
                        ]
                    }
                }

        with patch("app.infrastructure.market_data.market_feed_adapter.requests.get", return_value=_FakeResp(24500.0)):
            res = SyncMarketsLiveUseCase(self.repo).execute(user=self.admin_user)
        self.assertGreater(res["synced_count"], 0)
        sbk = self.repo.get_company_by_ticker("SBK.JO")
        self.assertAlmostEqual(sbk["latest_price"], 245.0)  # 24500 ZAc -> 245.0 ZAR
        self.assertEqual(sbk["data_freshness"], "delayed_15m")

    def test_apply_market_peers_to_ipo_mandate_recalculates(self) -> None:
        mandate = IpoMandate(
            id=uuid4(),
            owner_id=self.consultant_user.id,
            client_company_id=None,
            project_id=None,
            company_name="Banco Comercial Teste SA",
            exchange_code="BODIVA",
            listing_segment="MBA",
            country="AO",
            currency="AOA",
            sector="banking",
            is_fintech=False,
            auditor_name="PwC",
            legal_advisor="Legal",
            lead_coordinator="BAI Investimentos",
            historical_financials=[],
            valuation_inputs={"drivers": {"base_revenue": 250_000_000_000}},
            readiness_checklist={},
            last_valuation_result={},
            status="structuring",
            last_calculated_at=datetime.now(timezone.utc),
        )
        m_repo = _MemMandateRepo(mandate)
        res = ApplyMarketPeersToIpoUseCase(self.repo, m_repo, self.ipo_ent).execute(
            user=self.consultant_user,
            mandate_id=mandate.id,
            tickers=["BAIAAAAA", "BFAAAAAA", "SBK.JO"],
            sovereign_instrument_code="AO-OTNR-5Y",
            apply_sector_beta=True,
        )
        self.assertEqual(res["imported_peers_count"], 3)
        self.assertAlmostEqual(res["applied_risk_free_pct"], 19.65)
        val = res["mandate"]["last_valuation_result"]
        self.assertEqual(len(val["multiples"]["peers"]), 3)
        self.assertEqual(val["macro_wacc_capm"]["risk_free_rate_pct"], 19.65)

        bench = GetSectorBenchmarksUseCase(self.repo).execute(sector="banking")
        self.assertGreater(bench["bodiva_count"], 0)
        self.assertAlmostEqual(bench["angola_otnr_5y_pct"], 19.65)


if __name__ == "__main__":
    unittest.main()
