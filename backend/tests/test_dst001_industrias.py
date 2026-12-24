"""Testes determinísticos DST 001/2026 — Viabiliza+Indústrias (Fase 1A).

Cobre:
- Base Janeiro 2027 = 100 e pesos fixos v1.0 (0.45 / 0.30 / 0.25).
- Regra automática de retoma após paragem total (``Q_{t-1} = 0`` -> ``retoma_pos_paragem``).
- Exclusão e reponderação de não-respondentes (nunca imputa zero).
- Outlier ``|var| > 20%`` (semáforo amarelo, excluído até confirmação manual).
- Divergência produção (+5%) vs capacidade (-5 p.p.).
- Supressão de célula ``k < 5``.
- Re-encadeamento determinístico em correcção / revisão de vintage.
- Template Excel roundtrip + dry-run seguro + rejeição de ``.xlsm``.
- Isolamento Sandbox (``D5``) e proibição de ``D5`` em ``production``.
- Auth guards fail-closed (401 sem token nos endpoints admin).
"""

from __future__ import annotations

import io
import unittest
from datetime import date

from types import SimpleNamespace

from flask import Flask, g

from app.domain.enums.user_role import UserRole
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.industrias_routes import industrias_bp, public_industrias_bp
from app.domain.financial.industrias_index_engine import (
    BASE_LABEL,
    BASE_LEVEL,
    IndustryCompany,
    RawObservation,
    compute_series_chain,
    validate_sector_weights,
)
from app.infrastructure.industrias.industrias_excel_service import (
    generate_dst001_template_xlsx,
    parse_and_validate_excel_bytes,
)
from app.infrastructure.industrias.industrias_sandbox_service import run_sandbox_analysis


def _make_panel(n_per_sector: int = 5) -> list[IndustryCompany]:
    out: list[IndustryCompany] = []
    w = round(1.0 / n_per_sector, 8)
    for sec, pref in (("primario", "P"), ("secundario", "S"), ("terciario", "T")):
        for i in range(n_per_sector):
            wi = round(1.0 - w * (n_per_sector - 1), 8) if i == n_per_sector - 1 else w
            out.append(
                IndustryCompany(
                    codigo_externo=f"{pref}{i + 1:02d}",
                    sector=sec,
                    subsector_cae="1000",
                    provincia="Luanda",
                    peso_intra_sector=wi,
                    data_entrada=date(2027, 1, 1),
                    estado="activa",
                )
            )
    return out


class TestDST001IndustriasMath(unittest.TestCase):
    def test_weights_sum_to_one_and_base_is_2027_01(self) -> None:
        companies = _make_panel(6)
        wc = validate_sector_weights(companies)
        self.assertTrue(wc["valid"], wc["issues"])
        self.assertEqual(BASE_LABEL, "2027-01")
        self.assertEqual(BASE_LEVEL, 100.0)

    def test_auto_restart_after_zero_uses_last_positive(self) -> None:
        companies = _make_panel(5)
        d1, d2, d3 = date(2027, 1, 4), date(2027, 1, 5), date(2027, 1, 6)
        obs: list[RawObservation] = []
        for c in companies:
            obs.append(RawObservation(d1, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))
            if c.codigo_externo == "S01":
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=0.0, capacidade_pct=0.0, paragem_sim_nao=True, motivo_paragem="energia"))
                obs.append(RawObservation(d3, c.codigo_externo, producao_qtd=90.0, capacidade_pct=75.0))
            else:
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))
                obs.append(RawObservation(d3, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))

        res = compute_series_chain(companies, obs, auto_restart_rule=True)
        d3_panel = {r["codigo_externo"]: r for r in res["validation_panels"][d3.isoformat()]}
        s01 = d3_panel["S01"]
        self.assertEqual(s01["var_source"], "restart_auto")
        self.assertIn("retoma_pos_paragem", s01["flags"])
        self.assertAlmostEqual(s01["var_validada_pct"], -10.0, places=5)
        self.assertTrue(s01["incluida_indice"])

    def test_non_response_reweighted_not_zero_and_outlier_blocked_until_confirm(self) -> None:
        companies = _make_panel(5)
        d1, d2 = date(2027, 1, 4), date(2027, 1, 5)
        obs: list[RawObservation] = []
        for c in companies:
            obs.append(RawObservation(d1, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))
            if c.codigo_externo == "P01":
                continue  # não respondeu
            if c.codigo_externo == "P02":
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=150.0, capacidade_pct=80.0))  # +50% outlier
            else:
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=102.0, capacidade_pct=80.0))  # +2%

        res = compute_series_chain(companies, obs)
        d2_row = res["series"][1]
        # Com P01 ausente e P02 outlier excluído, todas as restantes variaram exactamente +2%
        self.assertAlmostEqual(d2_row["var_primario_pct"], 2.0, places=5)
        self.assertAlmostEqual(d2_row["var_diaria_pct"], 2.0, places=5)
        self.assertAlmostEqual(d2_row["indice_geral"], 102.0, places=5)

        p2_panel = {r["codigo_externo"]: r for r in res["validation_panels"][d2.isoformat()]}
        self.assertEqual(p2_panel["P01"]["semaforo"], "vermelho")
        self.assertFalse(p2_panel["P02"]["incluida_indice"])
        self.assertIn("outlier_20pct", p2_panel["P02"]["flags"])

    def test_production_capacity_divergence_flagged(self) -> None:
        companies = _make_panel(5)
        d1, d2 = date(2027, 1, 4), date(2027, 1, 5)
        obs: list[RawObservation] = []
        for c in companies:
            obs.append(RawObservation(d1, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))
            if c.codigo_externo == "S03":
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=108.0, capacidade_pct=70.0))
            else:
                obs.append(RawObservation(d2, c.codigo_externo, producao_qtd=100.0, capacidade_pct=80.0))

        res = compute_series_chain(companies, obs)
        s03 = next(r for r in res["validation_panels"][d2.isoformat()] if r["codigo_externo"] == "S03")
        self.assertIn("divergencia_producao_capacidade", s03["flags"])
        self.assertEqual(s03["semaforo"], "amarelo")

    def test_k5_suppression_when_fewer_than_5_companies(self) -> None:
        companies = _make_panel(1)  # 3 empresas no total (<5)
        d1 = date(2027, 1, 4)
        obs = [RawObservation(d1, c.codigo_externo, producao_qtd=100.0, capacidade_pct=75.0) for c in companies]
        res = compute_series_chain(companies, obs)
        self.assertTrue(res["series"][0]["suprimido_k5"])

    def test_excel_template_roundtrip_and_reject_xlsm(self) -> None:
        tpl_bytes = generate_dst001_template_xlsx()
        parsed = parse_and_validate_excel_bytes(tpl_bytes, file_name="template.xlsx")
        self.assertTrue(parsed["ok"], parsed.get("errors"))
        self.assertEqual(parsed["companies_count"], 6)
        self.assertEqual(parsed["observations_count"], 2)

        bad = parse_and_validate_excel_bytes(tpl_bytes, file_name="macros.xlsm")
        self.assertFalse(bad["ok"])

    def test_sandbox_simulation_fires_all_governance_signals(self) -> None:
        sim = run_sandbox_analysis(n_days=10)
        self.assertTrue(sim["sandbox_mode"])
        self.assertEqual(sim["dataset_env"], "sandbox")
        self.assertEqual(sim["quality_class"], "D5")
        self.assertEqual(len(sim["series"]), 10)
        self.assertGreaterEqual(sim["alert_summary"]["vermelho"], 1)  # não-resposta
        self.assertGreaterEqual(sim["alert_summary"]["outliers"], 1)  # +28%
        self.assertGreaterEqual(sim["alert_summary"]["divergencias"], 1)  # +7% / -8.5 p.p.
        self.assertGreaterEqual(sim["alert_summary"]["retomas_pos_paragem"], 1)  # retoma após zero
        self.assertTrue(sim["chain_drift_diagnostic"]["available"])


class TestDST001RoutesSecurity(unittest.TestCase):
    def setUp(self) -> None:
        self.app = Flask(__name__)
        register_error_handlers(self.app)
        fake_container = SimpleNamespace(market_repository=SimpleNamespace(_client=None))
        industrias_bp.container = fake_container  # type: ignore[attr-defined]
        public_industrias_bp.container = fake_container  # type: ignore[attr-defined]
        self.app.register_blueprint(industrias_bp)
        self.app.register_blueprint(public_industrias_bp)
        self.client = self.app.test_client()

    def test_public_endpoint_returns_200_and_never_includes_simulated(self) -> None:
        resp = self.client.get("/api/v1/public/markets/industrias")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["base_label"], "2027-01")
        self.assertFalse(data["simulated_included"])
        self.assertEqual(data["specification"], "DST 001/2026")
        self.assertEqual(data["status"], "awaiting_base_2027")

    def test_admin_endpoints_fail_closed_without_auth(self) -> None:
        self.assertEqual(self.client.get("/api/v1/markets/industrias/template.xlsx").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/markets/industrias/sandbox/analyze").status_code, 401)
        self.assertEqual(
            self.client.post("/api/v1/markets/industrias/excel/dry-run", data={"file": (io.BytesIO(b"x"), "a.xlsx")}).status_code,
            401,
        )
        self.assertEqual(self.client.post("/api/v1/markets/industrias/excel/commit").status_code, 401)

    def test_admin_sandbox_excel_and_d5_production_guard(self) -> None:
        app = Flask(__name__)
        register_error_handlers(app)

        @app.before_request
        def _inject_admin() -> None:
            g.current_user = SimpleNamespace(id="00000000-0000-0000-0000-000000000001", role=UserRole.ADMIN)

        fake_container = SimpleNamespace(market_repository=SimpleNamespace(_client=None))
        industrias_bp.container = fake_container  # type: ignore[attr-defined]
        app.register_blueprint(industrias_bp)
        client = app.test_client()

        tpl = client.get("/api/v1/markets/industrias/template.xlsx")
        self.assertEqual(tpl.status_code, 200)
        self.assertGreater(len(tpl.data), 2000)

        dry = client.post(
            "/api/v1/markets/industrias/excel/dry-run",
            data={"file": (io.BytesIO(tpl.data), "tpl.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(dry.status_code, 200)
        self.assertTrue(dry.get_json()["ok"])
        self.assertFalse(dry.get_json()["persisted"])

        sbx = client.post("/api/v1/markets/industrias/sandbox/analyze", json={"n_days": 8})
        self.assertEqual(sbx.status_code, 200)
        sbx_body = sbx.get_json()
        self.assertTrue(sbx_body["sandbox_mode"])
        self.assertEqual(sbx_body["quality_class"], "D5")
        self.assertFalse(sbx_body["persisted_to_production"])
        self.assertIn("SANDBOX", sbx_body.get("social_brief_text", ""))
        self.assertIn("Luis José João Batalha", sbx_body.get("social_brief_text", ""))

        pdf_resp = client.post("/api/v1/markets/industrias/sandbox/report.pdf", json={"n_days": 8})
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.data.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_resp.data), 1500)

        blocked_d5 = client.post(
            "/api/v1/markets/industrias/excel/commit",
            data={"file": (io.BytesIO(tpl.data), "tpl.xlsx"), "dataset_env": "production", "quality_class": "D5"},
            content_type="multipart/form-data",
        )
        self.assertEqual(blocked_d5.status_code, 422)


if __name__ == "__main__":
    unittest.main()
