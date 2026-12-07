"""Fast unit test runner for CI (<10s) excluding heavy multi-PDF rendering suites."""

from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FAST_MODULES = [
    "tests.test_api_security_and_routes",
    "tests.test_appypay_webhook_and_reconcile",
    "tests.test_financial_engine_comprehensive",
    "tests.test_ingestion_audit_fixes",
    "tests.test_p0_p1_hardening",
    "tests.test_p0_valuation_and_tax_upgrades",
    "tests.test_p2_quick_project_creation",
    "tests.test_phase2_financial_integrity",
    "tests.test_sadc_16_matrix_and_currencies",
]


def main() -> int:
    t0 = time.perf_counter()
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for mod in FAST_MODULES:
        suite.addTests(loader.loadTestsFromName(mod))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    elapsed = time.perf_counter() - t0
    print(f"\n[FAST SUITE] {result.testsRun} tests in {elapsed:.2f}s (errors={len(result.errors)}, failures={len(result.failures)})")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
