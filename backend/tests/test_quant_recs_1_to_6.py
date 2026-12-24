"""Testes das 6 Recomendações Quantitativas & Migração 079 (24/12/2026)."""

from __future__ import annotations

import pathlib
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

from app.application.services.source_sla_monitor import (
    dispatch_trello_sla_alert,
    evaluate_source_slas,
)
from app.domain.financial.empirical_calibration import (
    calibrate_covariance_and_correlation,
    estimate_empirical_beta,
)
from app.infrastructure.financial.viability_calculator import _build_year1_monthly_treasury


class TestQuantRecs1To6(unittest.TestCase):
    def test_rec2_empirical_calibration_psd_and_beta(self) -> None:
        a = [100.0, 102.0, 101.0, 104.0, 106.0, 105.0, 108.0, 110.0, 112.0, 111.0]
        b = [100.0, 101.0, 100.5, 102.0, 103.0, 102.5, 104.0, 105.0, 106.0, 105.5]
        res = calibrate_covariance_and_correlation({"A": a, "B": b}, periods_per_year=252, shrinkage=0.15)
        self.assertTrue(res["available"])
        self.assertEqual(res["n_obs"], 9)
        cov = np.asarray(res["covariance_matrix"], dtype=float)
        eigvals = np.linalg.eigvalsh(cov)
        self.assertTrue(np.all(eigvals > 0), f"Matrix not PD: {eigvals}")
        beta = estimate_empirical_beta(a, b)
        self.assertIsNotNone(beta)
        self.assertGreater(beta, 1.0)

    def test_rec3_year1_seasonality_weights_applied(self) -> None:
        # Pico de colheita nos meses 6 e 7
        season = [0.5, 0.5, 0.5, 0.5, 1.0, 3.0, 3.0, 1.0, 0.5, 0.5, 0.5, 0.5]
        rows = _build_year1_monthly_treasury(
            cash_0=1000.0,
            rev_y1=12000.0,
            opex_y1=6000.0,
            tax_y1=0.0,
            debt_service_y1=0.0,
            rec_days=0,
            pay_days=0,
            ramp_months=0,
            is_construction_y1=False,
            opex_by_group=[],
            seasonality_weights=season,
        )
        self.assertEqual(len(rows), 12)
        self.assertGreater(rows[5]["revenue"], rows[0]["revenue"] * 4)
        self.assertAlmostEqual(sum(r["revenue"] for r in rows), 12000.0, places=1)

    def test_rec4_5_workflows_and_079_migration_hardened(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        ci_txt = (root / ".github" / "workflows" / "vfta-ci.yml").read_text(encoding="utf-8")
        self.assertIn("test_quant_recs_1_to_6", ci_txt)
        self.assertIn("tsc --noEmit", ci_txt)
        self.assertIn('.select', ci_txt)

        sched_txt = (root / ".github" / "workflows" / "vfta-dst001-scheduler.yml").read_text(encoding="utf-8")
        self.assertIn("47 7 * * 1-5", sched_txt)
        self.assertIn("0 16 * * 5", sched_txt)

        mig79 = (root / "backend" / "migrations" / "supabase" / "079_panafrican_price_observatory.sql").read_text(encoding="utf-8")
        self.assertIn("REVOKE ALL ON TABLE", mig79)
        self.assertIn("trg_price_obs_raw_immutable", mig79)
        self.assertIn("APIFY_JUMIA_SCRAPER", mig79)

    def test_rec6_source_sla_monitor_and_trello_fail_closed(self) -> None:
        now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
        sources = [
            {"source_id": "OK_SRC", "failure_sla_hours": 24, "last_successful_sync": (now - timedelta(hours=6)).isoformat()},
            {"source_id": "OLD_SRC", "failure_sla_hours": 24, "last_successful_sync": (now - timedelta(hours=36)).isoformat()},
            {"source_id": "NEW_SRC", "failure_sla_hours": 24, "last_successful_sync": None},
        ]
        rep = evaluate_source_slas(sources, now_utc=now)
        self.assertEqual(rep["healthy_count"], 1)
        self.assertEqual(rep["breached_count"], 2)
        self.assertEqual(rep["never_synced_count"], 1)

        alert = dispatch_trello_sla_alert(rep)
        self.assertFalse(alert["sent"])
        self.assertFalse(alert["configured"])


if __name__ == "__main__":
    unittest.main()
