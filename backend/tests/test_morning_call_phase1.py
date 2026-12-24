"""Testes unitários da Fase 1 do Morning Call Original (08:00–09:15 WAT)."""

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from app.infrastructure.market_data.market_feed_adapter import fetch_brent_crude_quote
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

    @patch("app.infrastructure.market_data.market_feed_adapter.fetch_brent_crude_quote")
    @patch("app.presentation.api.v1.market_routes.fx_service.ensure_db_fx_loaded")
    @patch("app.presentation.api.v1.market_routes.fx_service.get_fx_snapshot")
    def test_public_morning_call_endpoint_returns_200(
        self,
        mock_fx: MagicMock,
        _mock_load: MagicMock,
        mock_brent: MagicMock,
    ) -> None:
        mock_fx.return_value = {"rates": {"AOA": 912.5, "EUR": 0.92}, "updated_at": "2026-12-24T00:00:00Z"}
        mock_brent.return_value = {"symbol": "BZ=F", "price": 73.5, "change_pct": 1.2, "currency": "USD"}
        mock_market_repo = MagicMock()
        mock_market_repo.list_companies.return_value = []
        mock_market_repo.list_sovereign_yields.return_value = [
            {"instrument_code": "AO-BT-91D", "yield_pct": 18.25}
        ]
        mock_market_repo.list_ohlcv_history_bulk.return_value = {}
        mock_market_repo.list_morning_call_episodes.return_value = {"items": [], "migration_required": True}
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
        self.assertEqual(body["indicators"]["usd_aoa"], 912.5)
        self.assertEqual(body["indicators"]["bna_policy_rate_pct"], 19.5)
        self.assertEqual(body["indicators"]["ao_bt_91d_pct"], 18.25)
        self.assertTrue(body["episodes_migration_required"])


if __name__ == "__main__":
    unittest.main()
