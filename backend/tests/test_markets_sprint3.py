"""Tests for ViabilizA+ Markets Sprint 3 (Watchlist, Post-Close Alerts, OT-NR Compare + PDF, BODIVA Cost Calc)."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask, g

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.domain.catalog.sadc_markets_seed import (  # noqa: E402
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.enums.user_role import UserRole  # noqa: E402
from app.domain.financial.market_analytics import (  # noqa: E402
    build_company_ohlc_series,
    compare_sovereign_instruments,
    compute_bodiva_trading_costs,
)
from app.infrastructure.pdf.sovereign_compare_pdf import generate_sovereign_compare_pdf  # noqa: E402
from app.infrastructure.supabase.market_repository import (  # noqa: E402
    SupabaseMarketRepository,
    _normalize_company_row,
)
from app.presentation.api.error_handlers import register_error_handlers  # noqa: E402
from app.presentation.api.v1.market_routes import markets_bp  # noqa: E402


class _FakeQuery:
    def __init__(self, table_name: str, db: dict[str, list[dict]]) -> None:
        self._table_name = table_name
        self._db = db
        self._op = "select"
        self._filters: list[tuple[str, object]] = []
        self._payload: object = None
        self._on_conflict: str | None = None
        self._limit: int | None = None

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def upsert(self, payload, on_conflict: str | None = None):
        self._op = "upsert"
        self._payload = payload
        self._on_conflict = on_conflict
        return self

    def update(self, payload: dict):
        self._op = "update"
        self._payload = dict(payload)
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col: str, val: object):
        self._filters.append((col, val))
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: dict) -> bool:
        return all(str(row.get(c)) == str(v) for c, v in self._filters)

    def execute(self):
        rows = self._db.setdefault(self._table_name, [])
        if self._op == "insert":
            copy = dict(self._payload)  # type: ignore[arg-type]
            copy.setdefault("id", str(uuid4()))
            rows.append(copy)
            return SimpleNamespace(data=[copy])
        if self._op == "upsert":
            batch = self._payload if isinstance(self._payload, list) else [self._payload]
            cols = [c.strip() for c in (self._on_conflict or "").split(",") if c.strip()]
            out = []
            for item in batch:
                copy = dict(item)
                copy.setdefault("id", str(uuid4()))
                if cols:
                    idx = next(
                        (i for i, existing in enumerate(rows) if all(str(existing.get(c)) == str(copy.get(c)) for c in cols)),
                        None,
                    )
                    if idx is not None:
                        rows[idx].update(copy)
                        out.append(dict(rows[idx]))
                        continue
                rows.append(copy)
                out.append(copy)
            return SimpleNamespace(data=out)
        if self._op == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(self._payload or {})  # type: ignore[arg-type]
                    updated.append(dict(row))
            return SimpleNamespace(data=updated)
        if self._op == "delete":
            remaining = [r for r in rows if not self._matches(r)]
            self._db[self._table_name] = remaining
            return SimpleNamespace(data=[])

        matched = [dict(r) for r in rows if self._matches(r)]
        if self._limit is not None:
            matched = matched[: self._limit]
        return SimpleNamespace(data=matched)


class _FakeSbClient:
    def __init__(self) -> None:
        self.db: dict[str, list[dict]] = {
            "market_companies": get_seed_market_companies(),
            "market_sovereign_yields": get_seed_sovereign_yields(),
        }

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(name, self.db)


class _FakeNotificationRepo:
    def __init__(self) -> None:
        self.created: list[dict] = []

    def create(self, **kwargs):
        self.created.append(kwargs)
        return kwargs


class _FakeFxRepo:
    def list_rates(self):
        return []


class _FakeSubService:
    def get_user_plan(self, _user_id):
        return SimpleNamespace(code="markets_institutional")


class MarketsSprint3TestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.sb = _FakeSbClient()
        self.repo = SupabaseMarketRepository(self.sb)  # type: ignore[arg-type]
        self.notifs = _FakeNotificationRepo()
        self.container = SimpleNamespace(
            market_repository=self.repo,
            fx_rate_repository=_FakeFxRepo(),
            notification_repository=self.notifs,
            subscription_service=_FakeSubService(),
        )
        self.app = Flask(__name__)
        register_error_handlers(self.app)
        self.user_id = uuid4()

        @self.app.before_request
        def _auth():
            g.current_user = SimpleNamespace(
                id=self.user_id,
                email="investidor@viabiliza-africa.com",
                full_name="Investidor Angola",
                role=UserRole.USER,
                is_active=True,
            )

        markets_bp.container = self.container  # type: ignore[attr-defined]
        self.app.register_blueprint(markets_bp)
        self.client = self.app.test_client()

    def test_sovereign_compare_5_bonds_pdf_and_bodiva_cost_calculator(self) -> None:
        yields = get_seed_sovereign_yields()
        comp = compare_sovereign_instruments(
            yields,
            ["AO-BT-91D", "AO-BT-364D", "AO-OTNR-2Y", "AO-OTNR-5Y", "AO-OTNR-10Y", "AO-OTNR-7Y", "AO-OTNR-3Y"],
            aoa_inflation_pct=18.5,
        )
        # Enforces max 5 bonds
        self.assertEqual(len(comp["items"]), 5)
        self.assertEqual(comp["benchmark_code"], "AO-BT-364D")
        ten_yr = next(x for x in comp["items"] if x["instrument_code"] == "AO-OTNR-10Y")
        self.assertGreater(ten_yr["modified_duration"], 4.0)
        self.assertGreater(ten_yr["real_yield_pct"], 0.0)
        self.assertGreater(ten_yr["spread_vs_base_bps"], 200)

        pdf_bytes, fname = generate_sovereign_compare_pdf(comp, language="pt", user_label="Tester")
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1200)
        self.assertTrue(fname.endswith(".pdf"))

        # BODIVA Trading Cost Calculator
        eq_costs = compute_bodiva_trading_costs(gross_amount_aoa=10_000_000.0, instrument_type="equities")
        # 0.50% + 0.10% + 0.05% = 0.65% = 65,000 + 14% IVA (9,100) = 74,100 AOA
        self.assertEqual(eq_costs["breakdown_aoa"]["fees_subtotal"], 65_000.0)
        self.assertEqual(eq_costs["breakdown_aoa"]["iva_on_fees"], 9_100.0)
        self.assertEqual(eq_costs["breakdown_aoa"]["total_one_way_cost"], 74_100.0)
        self.assertAlmostEqual(eq_costs["breakeven_gain_pct"], 1.482, places=3)

    def test_watchlist_alerts_evaluate_compare_pdf_and_calc_routes(self) -> None:
        # Watchlist add / list / delete
        w_add = self.client.post("/api/v1/markets/watchlist", json={"ticker": "BAIAAAAA"})
        self.assertEqual(w_add.status_code, 201)
        w_list = self.client.get("/api/v1/markets/watchlist")
        self.assertEqual(w_list.status_code, 200)
        self.assertEqual(len(w_list.get_json()["items"]), 1)

        # Create 2 alerts (1 should trigger immediately: BAI price_above 80000 since BAI is 91000)
        al1 = self.client.post(
            "/api/v1/markets/alerts",
            json={"target_code": "BAIAAAAA", "alert_type": "price_above", "threshold_value": 80_000},
        )
        self.assertEqual(al1.status_code, 201)
        self.assertEqual(al1.get_json()["quota_limit"], 100)
        al_id = al1.get_json()["item"]["id"]

        al2 = self.client.post(
            "/api/v1/markets/alerts",
            json={"target_code": "AO-OTNR-10Y", "alert_type": "yield_above", "threshold_value": 20.0},
        )
        self.assertEqual(al2.status_code, 201)

        # Evaluate alerts
        eval_res = self.client.post("/api/v1/markets/alerts/evaluate")
        self.assertEqual(eval_res.status_code, 200)
        ev = eval_res.get_json()
        self.assertEqual(ev["checked_count"], 2)
        self.assertEqual(ev["triggered_count"], 2)
        self.assertEqual(len(self.notifs.created), 2)

        # Delete alert & watchlist
        self.assertEqual(self.client.delete(f"/api/v1/markets/alerts/{al_id}").status_code, 200)
        self.assertEqual(self.client.delete("/api/v1/markets/watchlist/BAIAAAAA").status_code, 200)

        # Sovereign compare JSON + PDF
        c_res = self.client.post(
            "/api/v1/markets/sovereign/compare",
            json={"codes": ["AO-BT-364D", "AO-OTNR-5Y", "AO-OTNR-10Y"]},
        )
        self.assertEqual(c_res.status_code, 200)
        self.assertEqual(len(c_res.get_json()["items"]), 3)

        pdf_res = self.client.post(
            "/api/v1/markets/sovereign/compare-pdf",
            json={"codes": ["AO-BT-364D", "AO-OTNR-5Y", "AO-OTNR-10Y"], "language": "pt"},
        )
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.mimetype, "application/pdf")
        self.assertTrue(pdf_res.data.startswith(b"%PDF"))

        # BODIVA cost calc route
        calc_res = self.client.post(
            "/api/v1/markets/bodiva-cost-calculator",
            json={"gross_amount_aoa": 5_000_000, "instrument_type": "bonds"},
        )
        self.assertEqual(calc_res.status_code, 200)
        self.assertEqual(calc_res.get_json()["rates_pct"]["bodiva_pct"], 0.05)

    def test_security_and_calculation_integrity_hardening(self) -> None:
        # 1. Stale 047 DB anchor self-healing (BAIAAAAA day_low=53800 vs latest_price=91000)
        stale_row = {
            "ticker": "BAIAAAAA",
            "name": "Banco BAI, S.A.",
            "currency": "AOA",
            "latest_price": 91000.0,
            "prev_close": 54000.0,
            "day_high": 55000.0,
            "day_low": 53800.0,
            "market_cap": 1_769_950_000_000.0,
            "net_income_ttm": 140_000_000_000.0,
            "ebitda_ttm": 210_000_000_000.0,
            "total_equity": 933_600_000_000.0,
            "net_debt": -420_000_000_000.0,
            "price_history": [
                {"date": "2026-01-10", "price": 53500.0},
                {"date": "2026-01-11", "price": 54000.0},
                {"date": "2026-01-12", "price": 54200.0},
                {"date": "2026-01-13", "price": 54500.0},
            ],
        }
        healed = _normalize_company_row(stale_row)
        self.assertEqual(healed["prev_close"], 91000.0)
        self.assertGreaterEqual(healed["day_low"], 85000.0)
        self.assertLessEqual(healed["day_low"], 91000.0)
        self.assertGreaterEqual(healed["day_high"], 91000.0)
        self.assertGreater(min(float(p["price"]) for p in healed["price_history"]), 80000.0)

        # OHLC series ignores any lingering drifted values
        ohlc = build_company_ohlc_series(healed, target_ccy="AOA", convert_fn=lambda v, _s, _d: v)
        self.assertGreater(len(ohlc["bars"]), 5)
        self.assertGreaterEqual(ohlc["stats"]["low_52w"], 80000.0)
        self.assertGreaterEqual(min(b["low"] for b in ohlc["bars"]), 80000.0)

        # 2. PDF XML escaping against injection in user_label
        yields = get_seed_sovereign_yields()
        comp = compare_sovereign_instruments(yields, ["AO-BT-364D", "AO-OTNR-10Y"], aoa_inflation_pct=-100.0)
        # -100% inflation falls back cleanly to 18.5% without ZeroDivisionError
        self.assertEqual(comp["aoa_inflation_assumption_pct"], 18.5)
        pdf_bytes, _ = generate_sovereign_compare_pdf(
            comp,
            language="pt",
            user_label='<script>alert("xss")</script> & <b>Analyst</b>',
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        # 3. API rejects NaN, Inf, non-numeric, and out-of-range inputs with HTTP 400 (never 500)
        bad_calc_neg = self.client.post(
            "/api/v1/markets/bodiva-cost-calculator",
            json={"gross_amount_aoa": -500, "instrument_type": "equities"},
        )
        self.assertEqual(bad_calc_neg.status_code, 400)

        bad_calc_str = self.client.post(
            "/api/v1/markets/bodiva-cost-calculator",
            json={"gross_amount_aoa": "not-a-number", "instrument_type": "equities"},
        )
        self.assertEqual(bad_calc_str.status_code, 400)

        bad_cmp = self.client.post(
            "/api/v1/markets/sovereign/compare",
            json={"codes": ["AO-BT-364D", "AO-OTNR-10Y"], "aoa_inflation_pct": -120},
        )
        self.assertEqual(bad_cmp.status_code, 400)

        bad_alert = self.client.post(
            "/api/v1/markets/alerts",
            json={"target_code": "BAIAAAAA", "alert_type": "price_above", "threshold_value": -10},
        )
        self.assertEqual(bad_alert.status_code, 400)


if __name__ == "__main__":
    unittest.main()
