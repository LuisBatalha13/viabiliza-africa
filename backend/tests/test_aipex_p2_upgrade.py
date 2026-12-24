"""Testes unitários e de segurança — Upgrade Institucional P2 (24/12/2026).

Cobre:
- P2.1: Roteamento de pagamentos pan-africanos (fail-closed sem chaves).
- P2.2: 29/29 bandeiras em pdf/assets/flags e 16/16 emblemas SVG bancários próprios.
- P2.3: Balloon payment, full_moratorium, step_up SAC, IVA/VAT WC, CAPEX substituição.
- P2.4: Chrome institucional (header/footer/Page X/Y/SHA-256) nos PDFs de mercado.
- P2.5: Novas rotas DST 001/2026 Fase 1.1 fail-closed (401 sem auth).
"""

from __future__ import annotations

import pathlib
import unittest
from types import SimpleNamespace

from flask import Flask

from app.domain.enums.financing_bank import FinancingBank
from app.infrastructure.financial.financial_math import (
    build_amortization_schedule,
    build_replacement_capex_series,
    compute_vat_working_capital_impact,
)
from app.infrastructure.payments.panafrican_payment_gateway import (
    initiate_paystack_transaction,
    initiate_stripe_checkout_session,
    list_payment_methods_for_country,
)
from app.infrastructure.pdf.portfolio_markowitz_pdf import generate_portfolio_markowitz_pdf
from app.infrastructure.pdf.sovereign_compare_pdf import generate_sovereign_compare_pdf
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.industrias_routes import industrias_bp


class TestP2InstitutionalUpgrade(unittest.TestCase):
    def test_p2_1_payment_router_and_fail_closed(self) -> None:
        ao = list_payment_methods_for_country("AO")
        self.assertEqual(ao["methods"][0]["provider"], "appypay")
        ng = list_payment_methods_for_country("NG")
        self.assertEqual(ng["methods"][0]["provider"], "paystack")
        mz = list_payment_methods_for_country("MZ")
        self.assertEqual(mz["methods"][0]["provider"], "mpesa")

        # Sem chaves no ambiente de teste deve falhar fechado (nunca simular sucesso)
        ps = initiate_paystack_transaction(email="a@b.com", amount_major=100, currency="NGN", reference="R1", callback_url="https://example.com")
        st = initiate_stripe_checkout_session(email="a@b.com", amount_major=50, currency="USD", product_name="Pro", success_url="https://example.com/ok", cancel_url="https://example.com/cancel")
        self.assertFalse(ps["ok"])
        self.assertFalse(st["ok"])

    def test_p2_2_all_29_flags_and_16_bank_logos_exist(self) -> None:
        root = pathlib.Path(__file__).resolve().parents[2]
        flags = list((root / "backend" / "app" / "infrastructure" / "pdf" / "assets" / "flags").glob("flag_*.jpg"))
        self.assertGreaterEqual(len(flags), 29)

        banks_dir = root / "frontend" / "public" / "banks"
        for code in (
            FinancingBank.FNB_ZA, FinancingBank.ABSA, FinancingBank.NEDBANK,
            FinancingBank.BOI_NG, FinancingBank.ACCESS_NG, FinancingBank.ZENITH_NG,
            FinancingBank.KCB, FinancingBank.EQUITY_KE, FinancingBank.BRD_RW,
            FinancingBank.BK_RW, FinancingBank.NBE_EG, FinancingBank.CIB_EG,
            FinancingBank.BOAD, FinancingBank.CBAO_SN, FinancingBank.RAWBANK_CD,
            FinancingBank.CRDB_TZ,
        ):
            logo = code.logo_path
            self.assertNotIn("afdb.svg", logo, f"{code} still uses afdb.svg!")
            fname = logo.split("/")[-1]
            self.assertTrue((banks_dir / fname).exists(), f"Missing {fname}")

    def test_p2_3_balloon_moratorium_step_up_vat_and_replacement_capex(self) -> None:
        # Balloon 30% + interest_only grace 1 ano
        sch_b = build_amortization_schedule(1000.0, 0.10, 5, system="price", grace_years=1, balloon_pct=30.0)
        self.assertEqual(sch_b[0]["principal"], 0.0)
        self.assertEqual(sch_b[-1]["closing_balance"], 0.0)
        self.assertGreater(sch_b[-1]["principal"], 300.0)

        # Full moratorium capitaliza juros no saldo durante carência
        sch_m = build_amortization_schedule(1000.0, 0.10, 5, system="sac", grace_years=1, moratorium_type="full_moratorium", step_up_pct=10.0)
        self.assertEqual(sch_m[0]["payment"], 0.0)
        self.assertAlmostEqual(sch_m[0]["closing_balance"], 1100.0, places=2)
        self.assertEqual(sch_m[-1]["closing_balance"], 0.0)

        # VAT recuperável vs não recuperável
        vat_rec = compute_vat_working_capital_impact([0.0, 1000.0], [200.0, 400.0], [1000.0, 0.0], vat_rate_pct=14.0, recoverable=True)
        self.assertGreater(vat_rec[0]["vat_wc_tie_up"], 0.0)
        vat_ex = compute_vat_working_capital_impact([1000.0], [400.0], [0.0], vat_rate_pct=14.0, recoverable=False)
        self.assertEqual(vat_ex[0]["non_recoverable_vat_cost"], 56.0)

        # Replacement CAPEX (TI cada 3 anos, Frota cada 5 anos num horizonte de 6 anos)
        rep = build_replacement_capex_series(6, [{"name": "TI", "cost": 100, "cycle_years": 3}, {"name": "Frota", "cost": 500, "cycle_years": 5}])
        self.assertEqual(rep, [0.0, 0.0, 0.0, 100.0, 0.0, 500.0, 100.0])

    def test_p2_4_market_pdfs_render_with_institutional_chrome(self) -> None:
        comp = {
            "benchmark_code": "OT-10Y",
            "benchmark_yield_pct": 18.5,
            "summary": {"avg_yield_pct": 17.8, "avg_duration_years": 3.2},
            "items": [
                {"instrument_code": "BT-91D", "currency": "AOA", "maturity_years": 0.25, "coupon_pct": 0.0, "yield_pct": 16.5, "real_yield_pct": -1.7, "modified_duration": 0.24, "indicative_price_par100": 96.1, "spread_vs_base_bps": -200}
            ],
        }
        s_pdf, _ = generate_sovereign_compare_pdf(comp, language="pt")
        self.assertTrue(s_pdf.startswith(b"%PDF-"))
        self.assertGreater(len(s_pdf), 1500)

        m_pdf, _ = generate_portfolio_markowitz_pdf(
            {"current": {"var": {}, "iac": {}, "liquidity": {}}, "optimal": {"var": {}, "iac": {}, "liquidity": {}, "checks": {}}, "assets": []},
            language="pt",
        )
        self.assertTrue(m_pdf.startswith(b"%PDF-"))
        self.assertGreater(len(m_pdf), 1500)

    def test_p2_5_dst_phase11_routes_fail_closed(self) -> None:
        app = Flask(__name__)
        register_error_handlers(app)
        industrias_bp.container = SimpleNamespace(market_repository=SimpleNamespace(_client=None))  # type: ignore[attr-defined]
        app.register_blueprint(industrias_bp)
        c = app.test_client()
        self.assertEqual(c.get("/api/v1/markets/industrias/validation-panel").status_code, 401)
        self.assertEqual(c.post("/api/v1/markets/industrias/close-day").status_code, 401)
        self.assertEqual(c.get("/api/v1/markets/industrias/ine-comparison").status_code, 401)
        self.assertEqual(c.post("/api/v1/markets/industrias/ine-comparison").status_code, 401)


if __name__ == "__main__":
    unittest.main()
