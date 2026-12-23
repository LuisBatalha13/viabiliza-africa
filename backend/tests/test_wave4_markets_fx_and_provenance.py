"""Testes Onda 4: efeito cambial histórico no iVAB-AO20-USD, auditoria de proveniência e metodologia iVAB."""

from __future__ import annotations

import os
import sys
import unittest
from types import SimpleNamespace
from uuid import uuid4

from flask import Flask, g

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.application.services import fx_service
from app.domain.catalog.sadc_markets_seed import get_seed_market_companies, get_seed_sovereign_yields
from app.domain.enums.user_role import UserRole
from app.domain.financial.market_analytics import (
    build_issuer_360_analytics,
    build_ivab_methodology_spec,
    build_proprietary_indices,
)
from app.presentation.api.v1.market_routes import markets_bp, public_markets_bp


class Wave4MarketsFxAndProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()
        self.repo = SimpleNamespace(
            list_companies=lambda **_kw: self.companies,
            get_company_by_ticker=lambda t: next(
                (c for c in self.companies if str(c.get("ticker") or "").upper() == str(t).upper()),
                None,
            ),
            list_sovereign_yields=lambda: self.yields,
            list_ohlcv_history=lambda _t: [],
            list_ohlcv_history_bulk=lambda _ts: {},
        )
        self.container = SimpleNamespace(market_repository=self.repo, fx_rate_repository=None)
        self.app = Flask(__name__)
        public_markets_bp.container = self.container  # type: ignore[attr-defined]
        markets_bp.container = self.container  # type: ignore[attr-defined]
        self.app.register_blueprint(public_markets_bp)
        self.app.register_blueprint(markets_bp)

        @self.app.before_request
        def _inject_user() -> None:
            g.current_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, email="admin@viabiliza.ao")

        self.client = self.app.test_client()

    def test_ivab_ao20_usd_diverges_from_aoa_due_to_historical_fx(self) -> None:
        for hz in ("60S", "MAX_IPO"):
            idxs = build_proprietary_indices(
                self.companies,
                self.yields,
                convert_fn=fx_service.convert_amount,
                horizon=hz,
            )
            by_code = {i["code"]: i for i in idxs}
            ao20 = by_code["iVAB-AO20"]
            ao20_usd = by_code["iVAB-AO20-USD"]
            self.assertNotAlmostEqual(
                ao20["latest_value"],
                ao20_usd["latest_value"],
                places=2,
                msg=f"iVAB-AO20 and iVAB-AO20-USD must diverge under FX ({hz})",
            )
            self.assertEqual(ao20_usd["fx_methodology"], "bna_historical_chain_linked")
            # No horizonte desde 2022, a depreciação do AOA (~431->915) torna o retorno USD menor que o nominal AOA
            if hz == "MAX_IPO":
                self.assertLess(ao20_usd["latest_value"], ao20["latest_value"])

    def test_unitel_provenance_audit_and_multiples_breakdown(self) -> None:
        unitel = next(c for c in self.companies if c["ticker"] == "UNTLAAAA")
        peers = [c for c in self.companies if c["ticker"] != "UNTLAAAA"][:3]
        a360 = build_issuer_360_analytics(
            unitel,
            peers,
            self.yields,
            convert_fn=fx_service.convert_amount,
        )
        pa = a360["provenance_audit"]
        self.assertEqual(pa["data_mode"], "reference_baseline")
        self.assertIn("PROPRIV", pa["badge_pt"])
        mb = a360["multiples_breakdown"]
        self.assertEqual(mb["pe_ratio"]["numerator_value"], 1_350_000_000_000.0)
        self.assertEqual(mb["pe_ratio"]["denominator_value"], 146_000_000_000.0)
        self.assertEqual(mb["ev_ebitda"]["numerator_value"], 1_295_000_000_000.0)

    def test_public_and_auth_methodology_endpoints(self) -> None:
        spec = build_ivab_methodology_spec()
        self.assertEqual(spec["base_value"], 1000.0)
        self.assertEqual(len(spec["indices"]), 5)
        for path in ("/api/v1/public/markets/methodology", "/api/v1/markets/methodology"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200)
            body = r.get_json()
            self.assertEqual(body["document_id"], "VAB-MKT-METH-iVAB-2026.2")
            self.assertEqual(body["document_code"], "VAB-MKT-METH-iVAB-2026.2")
            self.assertIn("fx_policy_pt", body["calculation_principles"])


if __name__ == "__main__":
    unittest.main()
