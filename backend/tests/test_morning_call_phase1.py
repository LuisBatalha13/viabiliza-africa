"""Testes da Fase 1 — Morning Call Original (08:00–09:15 WAT, sem números sintéticos)."""

from __future__ import annotations

from datetime import datetime, timezone
import unittest

from app.presentation.api.v1.market_routes import compute_morning_call_session_state


class TestMorningCallPhase1(unittest.TestCase):
    def test_pre_market_countdown_weekday_wat(self) -> None:
        # Wed 2026-12-23 06:55:00 UTC == 07:55:00 WAT (5 min before 08:00 WAT)
        now = datetime(2026, 12, 23, 6, 55, 0, tzinfo=timezone.utc)
        st = compute_morning_call_session_state(now)
        self.assertEqual(st["state"], "pre_market")
        self.assertEqual(st["countdown_seconds"], 300)
        self.assertEqual(st["schedule_label"], "08:00 – 09:15 WAT")
        self.assertEqual(st["timezone"], "Africa/Luanda")

    def test_live_window_0800_to_0915_wat(self) -> None:
        # Wed 2026-12-23 07:30:00 UTC == 08:30:00 WAT (LIVE!)
        now = datetime(2026, 12, 23, 7, 30, 0, tzinfo=timezone.utc)
        st = compute_morning_call_session_state(now)
        self.assertEqual(st["state"], "live")
        self.assertEqual(st["countdown_seconds"], 0)

    def test_weekend_skips_to_monday_0800_wat(self) -> None:
        # Sat 2026-12-26 10:00:00 UTC == 11:00:00 WAT -> next Mon 2026-12-28 08:00 WAT
        now = datetime(2026, 12, 26, 10, 0, 0, tzinfo=timezone.utc)
        st = compute_morning_call_session_state(now)
        self.assertEqual(st["state"], "weekend")
        self.assertEqual(st["air_date"], "2026-12-28")
        self.assertGreater(st["countdown_seconds"], 40 * 3600)


if __name__ == "__main__":
    unittest.main()
