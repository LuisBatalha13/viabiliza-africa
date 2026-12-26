"""Testes unitários da Fase 1 do Morning Call Original (08:00–09:15 WAT)."""

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from app.infrastructure.market_data.market_feed_adapter import (
    _fetch_single_yahoo_quote,
    fetch_angola_export_commodities,
    fetch_brent_crude_quote,
)
from app.presentation.api.v1.market_routes import compute_morning_call_session_state, public_markets_bp


class TestMorningCallPhase1(unittest.TestCase):
    def test_pre_market_countdown_weekday_wat(self) -> None:
        # Quarta 2026-12-23 06:30 UTC == 07:30 WAT (30 min antes das 08:00 WAT)
        res = compute_morning_call_session_state(datetime(2026, 12, 23, 6, 30, tzinfo=timezone.utc))
        self.assertEqual(res["state"], "pre_market")
        self.assertEqual(res["schedule_label"], "08:00 – 09:15 WAT")
        self.assertEqual(res["countdown_seconds"], 1800)

    def test_live_window_0800_to_0915_wat(self) -> None:
        # Quarta 2026-12-23 07:15 UTC == 08:15 WAT (EM DIRECTO)
        res = compute_morning_call_session_state(datetime(2026, 12, 23, 7, 15, tzinfo=timezone.utc))
        self.assertEqual(res["state"], "live")
        self.assertEqual(res["countdown_seconds"], 0)

    def test_weekend_skips_to_monday_0800_wat(self) -> None:
        # Sábado 2026-12-26 09:00 UTC == 10:00 WAT -> próxima sessão Segunda 2026-12-28 08:00 WAT
        res = compute_morning_call_session_state(datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc))
        self.assertEqual(res["state"], "weekend")
        self.assertEqual(res["air_date"], "2026-12-28")
        self.assertEqual(res["countdown_seconds"], 46 * 3600)

    def test_default_now_utc_none_does_not_crash(self) -> None:
        res = compute_morning_call_session_state()
        self.assertIn(res["state"], ("pre_market", "live", "post_market", "weekend"))
        self.assertEqual(res["tz_label"], "WAT")

    @patch("app.infrastructure.market_data.market_feed_adapter._fetch_single_yahoo_quote")
    def test_fetch_brent_crude_quote_uses_existing_yahoo_adapter(self, mock_fetch: MagicMock) -> None:
        mock_fetch.return_value = ({"latest_price": 73.5, "prev_close": 72.0}, "BZ=F", None, [])
        q = fetch_brent_crude_quote(timeout=4)
        self.assertIsNotNone(q)
        assert q is not None
        self.assertEqual(q["symbol"], "BZ=F")
        self.assertEqual(q["price"], 73.5)
        self.assertEqual(q["change_pct"], 2.08)
        self.assertEqual(mock_fetch.call_args.kwargs.get("chart_range"), "5d")

    @patch("app.infrastructure.market_data.market_feed_adapter.requests.get")
    def test_yahoo_adapter_prefers_previous_close_over_5y_chart_previous_close(self, mock_get: MagicMock) -> None:
        resp = MagicMock()
        resp.status_code = 200
        resp.content = b"{}"
        resp.json.return_value = {
            "chart": {
                "result": [
                    {
                        "meta": {
                            "currency": "USD",
                            "regularMarketPrice": 87.95,
                            "previousClose": 87.10,
                            "chartPreviousClose": 76.85,
                        },
                        "timestamp": [1766448000, 1766534400],
                        "indicators": {
                            "quote": [
                                {
                                    "open": [86.8, 87.2],
                                    "high": [87.5, 88.1],
                                    "low": [86.5, 87.0],
                                    "close": [87.10, 87.95],
                                    "volume": [1000, 1200],
                                }
                            ]
                        },
                    }
                ]
            }
        }
        mock_get.return_value = resp
        row, _tk, err, _bars = _fetch_single_yahoo_quote(
            {"ticker": "BZ=F", "yahoo_symbol": "BZ=F", "currency": "USD"},
            timeout=4,
            chart_range="5y",
        )
        self.assertIsNone(err)
        assert row is not None
        self.assertAlmostEqual(row["prev_close"], 87.10, places=2)
        self.assertAlmostEqual(row["change_pct"], 0.98, places=2)

    @patch("app.infrastructure.market_data.market_feed_adapter.fetch_angola_export_commodities")
    @patch("app.infrastructure.market_data.market_feed_adapter.fetch_brent_crude_quote")
    @patch("app.presentation.api.v1.market_routes.fx_service.ensure_db_fx_loaded")
    @patch("app.presentation.api.v1.market_routes.fx_service.get_fx_snapshot")
    def test_public_morning_call_endpoint_returns_200(
        self,
        mock_fx: MagicMock,
        _mock_load: MagicMock,
        mock_brent: MagicMock,
        mock_commodities: MagicMock,
    ) -> None:
        mock_fx.return_value = {"rates": {"AOA": 912.5, "EUR": 0.92}, "updated_at": "2026-12-24T00:00:00Z"}
        mock_brent.return_value = {"symbol": "BZ=F", "price": 73.5, "change_pct": 1.2, "currency": "USD"}
        mock_commodities.return_value = [
            {"key": "brent", "symbol": "BZ=F", "price": 73.5, "change_pct": 1.2, "currency": "USD"},
            {"key": "coffee", "symbol": "KC=F", "price": 2.94, "change_pct": 0.5, "currency": "USD"},
            {"key": "diamonds", "symbol": "DIAMOND-RAW", "price": None, "freshness": "otc_only"},
        ]
        mock_market_repo = MagicMock()
        mock_market_repo.list_companies.return_value = []
        mock_market_repo.list_sovereign_yields.return_value = [
            {"instrument_code": "AO-BT-91D", "yield_pct": 18.25}
        ]
        mock_market_repo.list_ohlcv_history_bulk.return_value = {}
        mock_market_repo.list_morning_call_episodes.return_value = {
            "items": [
                {"id": "2", "episode_number": 32, "title": "Fecho BODIVA & Câmbio", "status": "published"},
                {"id": "1", "episode_number": 33, "title": "Edição Especial OPEP", "status": "live"},
            ],
            "migration_required": False,
        }
        mock_aeo_repo = MagicMock()
        mock_aeo_repo.list_countries.return_value = [
            {"country_code": "AO", "policy_rate_pct": 19.5, "inflation_pct": 24.1}
        ]
        public_markets_bp.container = SimpleNamespace(  # type: ignore[attr-defined]
            fx_rate_repository=MagicMock(),
            market_repository=mock_market_repo,
            aeo_repository=mock_aeo_repo,
        )
        app = Flask(__name__)
        app.register_blueprint(public_markets_bp)
        resp = app.test_client().get("/api/v1/public/markets/morning-call")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["contact"]["whatsapp_display"], "+244 944 199 133")
        self.assertEqual(body["indicators"]["brent"]["price"], 73.5)
        self.assertEqual(len(body["indicators"]["commodities"]), 3)
        self.assertEqual(body["indicators"]["usd_aoa"], 912.5)
        self.assertEqual(body["indicators"]["bna_policy_rate_pct"], 19.5)
        self.assertEqual(body["indicators"]["ao_bt_91d_pct"], 18.25)
        self.assertFalse(body["episodes_migration_required"])
        self.assertIsNotNone(body["featured_episode"])
        self.assertEqual(body["featured_episode"]["episode_number"], 33)
        self.assertEqual(body["social"]["youtube_url"], "https://www.youtube.com/@BatalhaEconomics")
        self.assertEqual(body["social"]["linkedin_url"], "https://www.linkedin.com/in/lu%C3%ADs-j-j-batalha-035036169/")
        self.assertEqual(body["social"]["facebook_url"], "https://www.facebook.com/viabilizaafrica")

    @patch("app.infrastructure.market_data.market_feed_adapter._fetch_single_yahoo_quote")
    def test_angola_export_commodities_normalizes_coffee_usx_and_marks_diamonds_otc(
        self,
        mock_fetch: MagicMock,
    ) -> None:
        def _side_effect(comp: dict, timeout: float = 5.0, chart_range: str = "5d"):
            sym = comp["yahoo_symbol"]
            if sym == "KC=F":
                return ({"latest_price": 294.0, "prev_close": 290.0, "quote_currency": "USX"}, sym, None, [])
            if sym == "BZ=F":
                return ({"latest_price": 87.8, "prev_close": 90.0, "quote_currency": "USD"}, sym, None, [])
            return ({"latest_price": 100.0, "prev_close": 99.0, "quote_currency": "USD"}, sym, None, [])

        mock_fetch.side_effect = _side_effect
        items = fetch_angola_export_commodities(timeout=3.0)
        by_key = {x["key"]: x for x in items}
        self.assertEqual(by_key["coffee"]["price"], 2.94)
        self.assertEqual(by_key["coffee"]["prev_close"], 2.90)
        self.assertIsNone(by_key["diamonds"]["price"])
        self.assertEqual(by_key["diamonds"]["freshness"], "otc_only")

    def test_market_news_rss_parser_classifies_topics_and_sanitizes_urls(self) -> None:
        from app.infrastructure.market_data.market_news_adapter import _parse_rss_xml

        sample_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel>
          <item>
            <title>Noticia antiga de 2022 que nunca deve aparecer - Arquivo</title>
            <link>https://example.com/old-2022</link>
            <pubDate>Mon, 10 Oct 2022 08:00:00 GMT</pubDate>
          </item>
          <item>
            <title>Angola cresce 4% este ano, mas abranda para 1,8% em 2023 - Republicacao</title>
            <link>https://example.com/repub-2023</link>
            <pubDate>Fri, 25 Dec 2026 21:00:00 GMT</pubDate>
          </item>
          <item>
            <title>Cimeira da SADC aprova novo acordo tarifario regional - Jornal de Angola</title>
            <link>javascript:alert(1)</link>
            <pubDate>Fri, 25 Dec 2026 07:30:00 GMT</pubDate>
          </item>
          <item>
            <title>BNA mantem taxa basica de juros em 19,5% - Expansao</title>
            <link>https://expansao.co.ao/bna-juros</link>
            <pubDate>Fri, 25 Dec 2026 08:15:00 GMT</pubDate>
          </item>
        </channel></rss>"""

        ref_now = datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc)
        parsed = _parse_rss_xml(sample_xml, "ANGOLA", "Angola", limit=4, now_utc=ref_now)
        self.assertEqual(len(parsed), 2)
        # Deve ordenar mais recente primeiro e descartar a noticia de 2022
        self.assertEqual(parsed[0]["topic"], "FINANÇAS")
        self.assertEqual(parsed[0]["source"], "Expansao")
        self.assertEqual(parsed[0]["url"], "https://expansao.co.ao/bna-juros")
        self.assertEqual(parsed[0]["time_label"], "25/12/26 08:15")
        self.assertEqual(parsed[1]["topic"], "POLÍTICA")
        self.assertIsNone(parsed[1]["url"])


if __name__ == "__main__":
    unittest.main()
