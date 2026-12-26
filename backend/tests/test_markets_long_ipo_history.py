"""Testes unitários do Sprint A: Séries Históricas Longas IPO (2022–2026+), Bucketing OHLCV e Yahoo 5Y."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from flask import Flask, g

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.application.services.fx_service import reset_runtime_fx_rates  # noqa: E402
from app.domain.catalog.sadc_markets_seed import (  # noqa: E402
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.enums.user_role import UserRole  # noqa: E402
from app.domain.financial.market_analytics import (  # noqa: E402
    build_company_ohlc_series,
    build_proprietary_indices,
)
from app.infrastructure.market_data.market_feed_adapter import (  # noqa: E402
    YAHOO_CHART_URL,
    parse_bodiva_bulletin_file,
    sync_yahoo_delayed_quotes,
)
from app.infrastructure.supabase.market_repository import SupabaseMarketRepository  # noqa: E402
from app.presentation.api.v1.market_routes import markets_bp, public_markets_bp  # noqa: E402


class _MemLongMarketRepo:
    def __init__(self) -> None:
        self.companies = {c["ticker"]: dict(c) for c in get_seed_market_companies()}
        self.yields = {y["instrument_code"]: dict(y) for y in get_seed_sovereign_yields()}
        self.history: dict[str, list[dict]] = {}

    def list_companies(self, *, exchange_code=None, sector=None, query=None):
        return list(self.companies.values())

    def get_company_by_ticker(self, ticker: str):
        return self.companies.get(ticker.upper())

    def upsert_companies(self, rows):
        for r in rows:
            self.companies[r["ticker"]] = dict(r)
        return list(rows)

    def list_sovereign_yields(self, *, country=None):
        return list(self.yields.values())

    def list_ohlcv_history(self, ticker: str, *, start_date=None, limit=1600):
        return list(self.history.get(ticker.upper(), []))

    def list_ohlcv_history_bulk(self, tickers, *, start_date=None):
        return {t.upper(): list(self.history.get(t.upper(), [])) for t in tickers if t.upper() in self.history}

    def upsert_ohlcv_history(self, rows):
        for r in rows:
            tk = str(r["ticker"]).upper()
            lst = [x for x in self.history.get(tk, []) if x["session_date"] != r["session_date"]]
            lst.append(dict(r))
            lst.sort(key=lambda x: x["session_date"])
            self.history[tk] = lst
        return len(rows)


class MarketsLongIpoHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_runtime_fx_rates()
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()
        self.by_ticker = {c["ticker"]: c for c in self.companies}

    def test_bai_max_ipo_starts_june_2022_and_buckets_monthly(self) -> None:
        bai = self.by_ticker["BAIAAAAA"]
        ohlc = build_company_ohlc_series(bai, target_ccy="AOA", horizon="MAX_IPO")
        self.assertEqual(ohlc["horizon"], "MAX_IPO")
        self.assertEqual(ohlc["granularity"], "monthly")
        self.assertEqual(ohlc["ipo_date"], "2022-06-09")
        self.assertAlmostEqual(ohlc["ipo_price"], 20640.0)
        self.assertGreater(ohlc["return_since_ipo_pct"], 300.0)
        self.assertGreater(ohlc["raw_sessions_count"], 500)
        # Mensal impede esmagamento no SVG (~55 barras)
        self.assertLessEqual(len(ohlc["bars"]), 90)
        self.assertTrue(ohlc["bars"][0]["date"].startswith("2022-06"))
        self.assertTrue(any(ev.get("tag") == "IPO_OPV" for ev in ohlc["events"]))

    def test_ensa_respects_real_2024_ipo_start_and_1y_uses_weekly(self) -> None:
        ensa = self.by_ticker["ENSAAAAA"]
        ohlc_max = build_company_ohlc_series(ensa, target_ccy="AOA", horizon="MAX_IPO")
        self.assertEqual(ohlc_max["ipo_date"], "2024-10-16")
        self.assertTrue(ohlc_max["bars"][0]["date"].startswith("2024-10"))

        bai = self.by_ticker["BAIAAAAA"]
        ohlc_1y = build_company_ohlc_series(bai, target_ccy="AOA", horizon="1A")
        self.assertEqual(ohlc_1y["horizon"], "1A")
        self.assertEqual(ohlc_1y["granularity"], "weekly")
        self.assertLessEqual(len(ohlc_1y["bars"]), 60)
        self.assertGreaterEqual(len(ohlc_1y["bars"]), 45)

        # Compatibilidade padrão (60S)
        ohlc_default = build_company_ohlc_series(bai, target_ccy="AOA")
        self.assertEqual(len(ohlc_default["bars"]), 60)
        self.assertEqual(ohlc_default["granularity"], "daily")

    def test_historical_bars_overlay_sets_official_provenance(self) -> None:
        bai = self.by_ticker["BAIAAAAA"]
        overlay = [
            {
                "ticker": "BAIAAAAA",
                "session_date": "2024-06-28",
                "open": 52100.0,
                "high": 53000.0,
                "low": 51900.0,
                "close": 52800.0,
                "volume": 4100.0,
                "provenance": "bulletin_official",
            }
        ]
        ohlc = build_company_ohlc_series(bai, target_ccy="AOA", horizon="MAX_IPO", historical_bars=overlay)
        self.assertEqual(ohlc["provenance_mode"], "official_history")
        jun24 = next((b for b in ohlc["bars"] if b["date"].startswith("2024-06")), None)
        self.assertIsNotNone(jun24)
        self.assertGreaterEqual(jun24["volume"], 4100.0)

    def test_proprietary_indices_multi_year_chain_linking(self) -> None:
        indices = build_proprietary_indices(self.companies, self.yields, horizon="MAX_IPO")
        self.assertEqual(len(indices), 5)
        ao = next(i for i in indices if i["code"] == "iVAB-AO")
        self.assertEqual(ao["horizon"], "MAX_IPO")
        self.assertEqual(ao["granularity"], "monthly")
        self.assertEqual(ao["base_value"], 1000.0)
        self.assertTrue(ao["series"][0]["date"].startswith("2022-06"))
        self.assertGreaterEqual(ao["series"][0]["value"], 950.0)
        self.assertLessEqual(ao["series"][0]["value"], 1080.0)
        self.assertGreater(ao["latest_value"], 1500.0)

    def test_bodiva_multi_date_csv_and_yahoo_5y_capture_ohlcv(self) -> None:
        csv_bytes = (
            "Data;Codigo;Ultima Cotacao;Volume\n"
            "2022-06-09;BAIAAAAA;20.640,00;15000\n"
            "2026-12-16;BAIAAAAA;91.500,00;2100\n"
        ).encode("utf-8")
        updated, meta = parse_bodiva_bulletin_file("historico_bai.csv", csv_bytes, self.companies, self.yields)
        self.assertEqual(len(updated), 1)
        self.assertAlmostEqual(updated[0]["latest_price"], 91500.0)  # Última data prevalece na cotação actual
        self.assertEqual(len(meta["ohlcv_rows"]), 2)
        self.assertEqual(meta["ohlcv_rows"][0]["session_date"], "2022-06-09")
        self.assertIn("range={range}", YAHOO_CHART_URL)

        class _FakeResp:
            status_code = 200
            content = b"{}"

            def json(self):
                return {
                    "chart": {
                        "result": [
                            {
                                "meta": {"currency": "ZAc", "regularMarketPrice": 24500.0, "chartPreviousClose": 24000.0},
                                "timestamp": [1654732800, 1734307200],
                                "indicators": {
                                    "quote": [{
                                        "open": [16000.0, 24000.0],
                                        "high": [16400.0, 24600.0],
                                        "low": [15900.0, 23900.0],
                                        "close": [16200.0, 24500.0],
                                        "volume": [1200000, 2100000],
                                    }]
                                },
                            }
                        ]
                    }
                }

        with patch("app.infrastructure.market_data.market_feed_adapter.requests.get", return_value=_FakeResp()):
            rows, ymeta = sync_yahoo_delayed_quotes([self.by_ticker["SBK.JO"]])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(ymeta["ohlcv_rows"]), 2)
        self.assertEqual(ymeta["ohlcv_rows"][0]["provenance"], "yahoo_5y")
        self.assertAlmostEqual(ymeta["ohlcv_rows"][0]["close"], 162.0)

    def test_missing_ohlcv_table_graceful_fallback_and_routes(self) -> None:
        class _BrokenClient:
            def table(self, _name: str):
                raise RuntimeError("PGRST205: Could not find the table 'public.market_ohlcv_history'")

        repo_broken = SupabaseMarketRepository(_BrokenClient())
        self.assertEqual(repo_broken.list_ohlcv_history("BAIAAAAA"), [])
        self.assertEqual(repo_broken.upsert_ohlcv_history([{"ticker": "BAIAAAAA", "session_date": "2022-06-09", "close": 20640}]), 0)

        app = Flask(__name__)
        mem = _MemLongMarketRepo()
        container = SimpleNamespace(
            market_repository=mem,
            fx_rate_repository=None,
        )
        markets_bp.container = container  # type: ignore[attr-defined]
        public_markets_bp.container = container  # type: ignore[attr-defined]
        app.register_blueprint(markets_bp)
        app.register_blueprint(public_markets_bp)

        @app.before_request
        def _inject_user():
            g.current_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, email="admin@viabiliza.ao")

        client = app.test_client()
        r1 = client.get("/api/v1/public/markets/companies/BAIAAAAA/ohlcv?horizon=MAX_IPO&currency=AOA")
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()
        # V-SEC-15: endpoint público trunca horizontes longos para preview 60S
        self.assertEqual(d1["ohlc_series"]["horizon"], "60S")
        self.assertTrue(d1["preview_only"])

        r2 = client.get("/api/v1/public/markets/indices?horizon=1A")
        self.assertEqual(r2.status_code, 200)
        d2 = r2.get_json()
        self.assertEqual(d2["horizon"], "60S")
        self.assertTrue(d2["preview_only"])

        r3 = client.get("/api/v1/markets/companies/BAIAAAAA/ohlcv?horizon=MAX_IPO")
        self.assertEqual(r3.status_code, 200)
        d3 = r3.get_json()
        self.assertEqual(d3["ohlc_series"]["horizon"], "MAX_IPO")
        self.assertEqual(d3["ohlc_series"]["granularity"], "monthly")


if __name__ == "__main__":
    unittest.main()
