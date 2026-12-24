"""Rotas API v1 do Índice Viabiliza+Indústrias (DST 001/2026 v1.0).

Endpoints públicos (fail-safe VFTA-DQ-001 — nunca expõe dados Sandbox/D5 como observados):
- ``GET /api/v1/public/markets/industrias``

Endpoints protegidos (ADMIN / Economista responsável):
- ``GET  /api/v1/markets/industrias/template.xlsx``
- ``POST /api/v1/markets/industrias/excel/dry-run``
- ``POST /api/v1/markets/industrias/sandbox/analyze``
- ``POST /api/v1/markets/industrias/excel/commit``
"""

from __future__ import annotations

import hashlib
import io
import os
from datetime import date
from typing import Any

from flask import Blueprint, g, jsonify, request, send_file

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.domain.financial.industrias_index_engine import (
    BASE_LABEL,
    BASE_LEVEL,
    METHODOLOGY_VERSION,
    MIN_CELL_COUNT,
    SECTOR_WEIGHTS,
    compute_series_chain,
)
from app.infrastructure.industrias.industrias_excel_service import (
    MAX_EXCEL_BYTES,
    generate_dst001_template_xlsx,
    parse_and_validate_excel_bytes,
)
from app.infrastructure.industrias.industrias_report_service import (
    build_social_brief_text,
    generate_industrias_one_page_pdf,
)
from app.infrastructure.industrias.industrias_sandbox_service import run_sandbox_analysis
from app.presentation.decorators.rbac import require_roles

industrias_bp = Blueprint("industrias", __name__, url_prefix="/api/v1/markets/industrias")
public_industrias_bp = Blueprint("public_industrias", __name__, url_prefix="/api/v1/public/markets/industrias")

_ALLOWED_VINTAGES = ("provisorio", "semanal_definitivo", "mensal_fechado")


def _hash_ip(raw_ip: str | None) -> str | None:
    if not raw_ip:
        return None
    salt = os.getenv("IP_HASH_SALT", "viabiliza-dst001-apd")
    return hashlib.sha256(f"{salt}:{raw_ip}".encode("utf-8")).hexdigest()


def _get_supabase_client(container: Container) -> Any:
    direct = getattr(container, "supabase_client", None)
    if direct is not None:
        return direct
    market_repo = getattr(container, "market_repository", None)
    return getattr(market_repo, "_client", None)


def _is_missing_table_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "pgrst205" in msg or "does not exist" in msg or "ind_series_temporais" in msg or "ind_empresas" in msg


def _serialize_preview_for_json(result: dict[str, Any]) -> dict[str, Any]:
    """Garante saída compacta e segura para preview/dry-run (sem nomes reais)."""
    out = dict(result)
    out.pop("companies", None)
    out.pop("observations", None)
    return out


@public_industrias_bp.get("")
def get_public_industrias_index():
    """Série pública oficial (production apenas; supressão k < 5; zero D5 como observado)."""
    vintage = (request.args.get("vintage") or "provisorio").strip().lower()
    if vintage not in _ALLOWED_VINTAGES:
        vintage = "provisorio"

    container: Container = public_industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    series: list[dict[str, Any]] = []
    migration_required = False

    if client is not None:
        try:
            cols = (
                "data,vintage,base_label,methodology_version,quality_class,"
                "indice_geral,indice_primario,indice_secundario,indice_terciario,"
                "var_diaria_pct,var_semanal_pct,var_mensal_pct,var_homologa_pct,"
                "capacidade_media,n_empresas_respondentes,n_empresas_activas,taxa_resposta,suprimido_k5,data_publicacao"
            )
            res = (
                client.table("ind_series_temporais")
                .select(cols)
                .eq("dataset_env", "production")
                .eq("vintage", vintage)
                .eq("suprimido_k5", False)
                .order("data", desc=True)
                .limit(260)
                .execute()
            )
            series = list(reversed(res.data or []))
        except Exception as exc:
            if _is_missing_table_error(exc):
                migration_required = True
            else:
                return jsonify({"error": "Falha ao consultar série Viabiliza+Indústrias."}), 500

    return jsonify(
        {
            "index_code": "IND-VIABILIZA-AO",
            "name": "Índice Viabiliza+Indústrias",
            "specification": "DST 001/2026",
            "methodology_version": METHODOLOGY_VERSION,
            "base_label": BASE_LABEL,
            "base_level": BASE_LEVEL,
            "sector_weights": dict(SECTOR_WEIGHTS),
            "min_cell_count": MIN_CELL_COUNT,
            "vintage": vintage,
            "simulated_included": False,
            "status": "published" if series else "awaiting_base_2027",
            "migration_required": migration_required,
            "series": series,
        }
    ), 200


@industrias_bp.get("/template.xlsx")
@require_roles(UserRole.ADMIN)
def download_dst001_template():
    """Descarrega o template Excel oficial DST 001/2026 (4 folhas)."""
    xlsx_bytes = generate_dst001_template_xlsx()
    return send_file(
        io.BytesIO(xlsx_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="Viabiliza_Industrias_DST001_Template_2027.xlsx",
    )


def _extract_uploaded_excel() -> tuple[bytes | None, str, str | None]:
    f = request.files.get("file")
    if f is None:
        return None, "", "Envie o ficheiro no campo multipart 'file' (.xlsx)."
    file_name = f.filename or "upload.xlsx"
    raw = f.read(MAX_EXCEL_BYTES + 1)
    if len(raw) > MAX_EXCEL_BYTES:
        return None, file_name, f"Ficheiro excede o limite de {MAX_EXCEL_BYTES // (1024 * 1024)} MB."
    return raw, file_name, None


@industrias_bp.post("/excel/dry-run")
@require_roles(UserRole.ADMIN)
def excel_dry_run():
    """Pré-validação completa em memória + simulação de cálculo (zero escrita em BD)."""
    raw, file_name, err = _extract_uploaded_excel()
    if err or raw is None:
        return jsonify({"ok": False, "error": err}), 400

    parsed = parse_and_validate_excel_bytes(raw, file_name=file_name)
    if not parsed.get("ok"):
        return jsonify(_serialize_preview_for_json(parsed)), 422

    calc = compute_series_chain(
        parsed["companies"],
        parsed["observations"],
        vintage="provisorio",
        dataset_env="sandbox",
        quality_class="D6",
        auto_restart_rule=True,
    )
    response = _serialize_preview_for_json(parsed)
    response["preview"] = calc
    response["persisted"] = False
    return jsonify(response), 200


@industrias_bp.post("/sandbox/analyze")
@require_roles(UserRole.ADMIN)
def sandbox_analyze():
    """Executa tratamento analítico automático em Sandbox isolado (D5 · SIMULATED)."""
    auto_restart = True
    rebase_mean = False
    n_days = 12
    companies = None
    observations = None
    upload_meta: dict[str, Any] | None = None

    if request.files.get("file") is not None:
        raw, file_name, err = _extract_uploaded_excel()
        if err or raw is None:
            return jsonify({"ok": False, "error": err}), 400
        parsed = parse_and_validate_excel_bytes(raw, file_name=file_name)
        if not parsed.get("ok"):
            return jsonify(_serialize_preview_for_json(parsed)), 422
        companies = parsed["companies"]
        observations = parsed["observations"]
        upload_meta = {
            "file_name": file_name,
            "sha256_hash": parsed["sha256_hash"],
            "warnings": parsed["warnings"],
        }
        auto_restart = str(request.form.get("auto_restart_rule", "true")).lower() != "false"
        rebase_mean = str(request.form.get("rebase_to_base_month_mean", "false")).lower() == "true"
    else:
        body = request.get_json(silent=True) or {}
        try:
            n_days = max(3, min(int(body.get("n_days", 12)), 60))
        except (TypeError, ValueError):
            n_days = 12
        auto_restart = bool(body.get("auto_restart_rule", True))
        rebase_mean = bool(body.get("rebase_to_base_month_mean", False))

    result = run_sandbox_analysis(
        companies,
        observations,
        n_days=n_days,
        auto_restart_rule=auto_restart,
        rebase_to_base_month_mean=rebase_mean,
    )
    if upload_meta is not None:
        result["upload_meta"] = upload_meta
    result["social_brief_text"] = build_social_brief_text(result)
    result["persisted_to_production"] = False
    return jsonify(result), 200


@industrias_bp.post("/sandbox/report.pdf")
@require_roles(UserRole.ADMIN)
def sandbox_report_pdf():
    """Gera boletim PDF institucional de 1 página (08h47 WAT) em modo Sandbox D5."""
    auto_restart = True
    rebase_mean = False
    n_days = 12
    companies = None
    observations = None

    if request.files.get("file") is not None:
        raw, file_name, err = _extract_uploaded_excel()
        if err or raw is None:
            return jsonify({"ok": False, "error": err}), 400
        parsed = parse_and_validate_excel_bytes(raw, file_name=file_name)
        if not parsed.get("ok"):
            return jsonify(_serialize_preview_for_json(parsed)), 422
        companies = parsed["companies"]
        observations = parsed["observations"]
        auto_restart = str(request.form.get("auto_restart_rule", "true")).lower() != "false"
        rebase_mean = str(request.form.get("rebase_to_base_month_mean", "false")).lower() == "true"
    else:
        body = request.get_json(silent=True) or {}
        try:
            n_days = max(3, min(int(body.get("n_days", 12)), 60))
        except (TypeError, ValueError):
            n_days = 12
        auto_restart = bool(body.get("auto_restart_rule", True))
        rebase_mean = bool(body.get("rebase_to_base_month_mean", False))

    result = run_sandbox_analysis(
        companies,
        observations,
        n_days=n_days,
        auto_restart_rule=auto_restart,
        rebase_to_base_month_mean=rebase_mean,
    )
    pdf_bytes = generate_industrias_one_page_pdf(result)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="Viabiliza_Industrias_DST001_Boletim_08h47_SANDBOX_D5.pdf",
    )


@industrias_bp.post("/excel/commit")
@require_roles(UserRole.ADMIN)
def excel_commit():
    """Grava lote validado (.xlsx) em tabelas append-only após migração 078."""
    raw, file_name, err = _extract_uploaded_excel()
    if err or raw is None:
        return jsonify({"ok": False, "error": err}), 400

    dataset_env = (request.form.get("dataset_env") or "sandbox").strip().lower()
    if dataset_env not in ("sandbox", "production"):
        return jsonify({"ok": False, "error": "dataset_env inválido (sandbox|production)."}), 400

    quality_class = (request.form.get("quality_class") or ("D5" if dataset_env == "sandbox" else "D6")).strip().upper()
    if quality_class not in ("D1", "D2", "D3", "D4", "D5", "D6"):
        return jsonify({"ok": False, "error": "quality_class inválida."}), 400
    if dataset_env == "production" and quality_class == "D5":
        return jsonify({"ok": False, "error": "Dados simulados (D5) são proibidos em production (VFTA-DQ-001)."}), 422

    parsed = parse_and_validate_excel_bytes(raw, file_name=file_name)
    if not parsed.get("ok"):
        return jsonify(_serialize_preview_for_json(parsed)), 422

    container: Container = industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    if client is None:
        return jsonify({"error": "Cliente Supabase indisponível.", "migration_required": True}), 503

    try:
        batch_res = (
            client.table("ind_ingestion_batches")
            .insert(
                {
                    "dataset_env": dataset_env,
                    "source_channel": "excel_upload",
                    "file_name": file_name[:255],
                    "sha256_hash": parsed["sha256_hash"],
                    "quality_class": quality_class,
                    "status": "committed",
                    "rows_total": parsed["observations_count"],
                    "rows_valid": parsed["observations_count"],
                    "rows_warning": len(parsed["warnings"]),
                    "rows_error": len(parsed["errors"]),
                    "summary_json": {"companies_count": parsed["companies_count"], "weights_check": parsed["weights_check"]},
                    "uploaded_by": str(g.current_user.id),
                }
            )
            .execute()
        )
        batch_id = (batch_res.data or [{}])[0].get("batch_id")

        emp_rows = [
            {
                "dataset_env": dataset_env,
                "codigo_externo": c.codigo_externo,
                "sector": c.sector,
                "subsector_cae": c.subsector_cae,
                "provincia": c.provincia,
                "peso_intra_sector": c.peso_intra_sector,
                "data_entrada": c.data_entrada.isoformat(),
                "data_saida": c.data_saida.isoformat() if c.data_saida else None,
                "estado": c.estado,
            }
            for c in parsed["companies"]
        ]
        if emp_rows:
            client.table("ind_empresas").upsert(emp_rows, on_conflict="dataset_env,codigo_externo").execute()

        id_res = (
            client.table("ind_empresas")
            .select("id_empresa,codigo_externo")
            .eq("dataset_env", dataset_env)
            .execute()
        )
        code_to_id = {r["codigo_externo"]: r["id_empresa"] for r in (id_res.data or [])}

        ip_hash = _hash_ip(request.headers.get("X-Forwarded-For", request.remote_addr))
        raw_rows = []
        for obs in parsed["observations"]:
            emp_id = code_to_id.get(obs.codigo_externo)
            if not emp_id or obs.tipo_registo != "original":
                continue
            raw_rows.append(
                {
                    "dataset_env": dataset_env,
                    "batch_id": batch_id,
                    "data_referencia": obs.data_referencia.isoformat(),
                    "id_empresa": emp_id,
                    "tipo_registo": "original",
                    "producao_qtd": obs.producao_qtd,
                    "unidade": obs.unidade,
                    "var_diaria_pct": obs.var_diaria_pct,
                    "vendas_valor": obs.vendas_valor,
                    "capacidade_pct": obs.capacidade_pct,
                    "paragem_sim_nao": obs.paragem_sim_nao,
                    "motivo_paragem": obs.motivo_paragem,
                    "quality_class": quality_class,
                    "ip_origem_hash": ip_hash,
                }
            )
        if raw_rows:
            client.table("ind_dados_brutos").insert(raw_rows).execute()

        client.table("ind_audit_log").insert(
            {
                "dataset_env": dataset_env,
                "actor_user_id": str(g.current_user.id),
                "action": "excel_batch_committed",
                "target_table": "ind_dados_brutos",
                "target_id": str(batch_id),
                "reason": f"Upload Excel DST 001/2026 ({file_name})",
                "metadata_json": {"sha256_hash": parsed["sha256_hash"], "rows_inserted": len(raw_rows), "quality_class": quality_class},
            }
        ).execute()

        return jsonify(
            {
                "ok": True,
                "batch_id": batch_id,
                "dataset_env": dataset_env,
                "quality_class": quality_class,
                "sha256_hash": parsed["sha256_hash"],
                "companies_upserted": len(emp_rows),
                "raw_rows_inserted": len(raw_rows),
                "warnings": parsed["warnings"],
                "committed_at": date.today().isoformat(),
            }
        ), 201
    except Exception as exc:
        if _is_missing_table_error(exc):
            return jsonify({"error": "Execute a migração 078_viabiliza_industrias_dst001.sql no Supabase.", "migration_required": True}), 503
        return jsonify({"error": "Falha ao persistir lote DST 001/2026."}), 500


@industrias_bp.get("/validation-panel")
@require_roles(UserRole.ADMIN)
def get_validation_panel():
    """Painel persistido das 20h00 (lê ind_empresas + ind_dados_brutos + ind_dados_validados)."""
    dataset_env = (request.args.get("dataset_env") or "sandbox").strip().lower()
    if dataset_env not in ("sandbox", "production"):
        return jsonify({"error": "dataset_env inválido."}), 400
    ref_date_str = (request.args.get("date") or "").strip()

    container: Container = industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    if client is None:
        return jsonify({"error": "Cliente Supabase indisponível.", "migration_required": True}), 503

    try:
        emp_res = (
            client.table("ind_empresas")
            .select("id_empresa,codigo_externo,sector,subsector_cae,provincia,peso_intra_sector,data_entrada,data_saida,estado")
            .eq("dataset_env", dataset_env)
            .execute()
        )
        raw_q = (
            client.table("ind_dados_brutos")
            .select("id,data_referencia,id_empresa,tipo_registo,producao_qtd,unidade,var_diaria_pct,vendas_valor,capacidade_pct,paragem_sim_nao,motivo_paragem,quality_class,hora_rececao")
            .eq("dataset_env", dataset_env)
        )
        if ref_date_str:
            raw_q = raw_q.eq("data_referencia", ref_date_str)
        raw_res = raw_q.order("data_referencia", desc=False).limit(2000).execute()

        val_q = (
            client.table("ind_dados_validados")
            .select("data_referencia,id_empresa,vintage,var_validada_pct,capacidade_validada,incluida_indice,semaforo,flags_json,motivo_exclusao,data_hora_validacao")
            .eq("dataset_env", dataset_env)
        )
        if ref_date_str:
            val_q = val_q.eq("data_referencia", ref_date_str)
        val_res = val_q.limit(2000).execute()

        return jsonify(
            {
                "dataset_env": dataset_env,
                "date": ref_date_str or None,
                "companies": emp_res.data or [],
                "raw_observations": raw_res.data or [],
                "validated_rows": val_res.data or [],
            }
        ), 200
    except Exception as exc:
        if _is_missing_table_error(exc):
            return jsonify({"error": "Migração 078 pendente.", "migration_required": True}), 503
        return jsonify({"error": "Falha ao carregar painel de validação 20h00."}), 500


@industrias_bp.post("/close-day")
@require_roles(UserRole.ADMIN)
def close_day_vintage():
    """Fecha o dia, calcula vintage imutável e grava em ind_series_temporais + ind_audit_log."""
    body = request.get_json(silent=True) or {}
    dataset_env = str(body.get("dataset_env") or "sandbox").strip().lower()
    vintage = str(body.get("vintage") or "provisorio").strip().lower()
    quality_class = str(body.get("quality_class") or ("D5" if dataset_env == "sandbox" else "D3")).strip().upper()
    if dataset_env not in ("sandbox", "production"):
        return jsonify({"error": "dataset_env inválido."}), 400
    if vintage not in _ALLOWED_VINTAGES:
        return jsonify({"error": "vintage inválido."}), 400
    if dataset_env == "production" and quality_class == "D5":
        return jsonify({"error": "Dados simulados (D5) são proibidos em production."}), 422

    from app.domain.financial.industrias_index_engine import IndustryCompany, RawObservation

    container: Container = industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    if client is None:
        return jsonify({"error": "Cliente Supabase indisponível.", "migration_required": True}), 503

    try:
        emp_res = (
            client.table("ind_empresas")
            .select("id_empresa,codigo_externo,sector,subsector_cae,provincia,peso_intra_sector,data_entrada,data_saida,estado")
            .eq("dataset_env", dataset_env)
            .execute()
        )
        emp_rows = emp_res.data or []
        id_to_code = {r["id_empresa"]: r["codigo_externo"] for r in emp_rows}
        companies = [
            IndustryCompany(
                codigo_externo=r["codigo_externo"],
                sector=r["sector"],
                subsector_cae=r["subsector_cae"],
                provincia=r["provincia"],
                peso_intra_sector=float(r["peso_intra_sector"]),
                data_entrada=date.fromisoformat(str(r["data_entrada"])[:10]),
                data_saida=date.fromisoformat(str(r["data_saida"])[:10]) if r.get("data_saida") else None,
                estado=r["estado"],
            )
            for r in emp_rows
        ]
        raw_res = (
            client.table("ind_dados_brutos")
            .select("data_referencia,id_empresa,producao_qtd,unidade,var_diaria_pct,vendas_valor,capacidade_pct,paragem_sim_nao,motivo_paragem,tipo_registo,hora_rececao")
            .eq("dataset_env", dataset_env)
            .order("hora_rececao", desc=False)
            .limit(5000)
            .execute()
        )
        observations = [
            RawObservation(
                data_referencia=date.fromisoformat(str(r["data_referencia"])[:10]),
                codigo_externo=id_to_code[r["id_empresa"]],
                producao_qtd=float(r["producao_qtd"]) if r.get("producao_qtd") is not None else None,
                unidade=r.get("unidade") or "unit",
                var_diaria_pct=float(r["var_diaria_pct"]) if r.get("var_diaria_pct") is not None else None,
                vendas_valor=float(r["vendas_valor"]) if r.get("vendas_valor") is not None else None,
                capacidade_pct=float(r["capacidade_pct"]) if r.get("capacidade_pct") is not None else None,
                paragem_sim_nao=bool(r.get("paragem_sim_nao")),
                motivo_paragem=r.get("motivo_paragem"),
                tipo_registo=r.get("tipo_registo") or "original",
            )
            for r in (raw_res.data or [])
            if r.get("id_empresa") in id_to_code
        ]
        if not companies or not observations:
            return jsonify({"error": "Sem empresas ou observações brutas para fechar o dia."}), 422

        calc = compute_series_chain(
            companies,
            observations,
            vintage=vintage,
            dataset_env=dataset_env,
            quality_class=quality_class,
            auto_restart_rule=True,
        )
        series_rows = [
            {
                "dataset_env": dataset_env,
                "data": row["data"],
                "vintage": vintage,
                "base_label": row["base_label"],
                "methodology_version": row["methodology_version"],
                "dataset_version": "dst001-v1",
                "quality_class": quality_class,
                "indice_geral": row["indice_geral"],
                "indice_primario": row["indice_primario"],
                "indice_secundario": row["indice_secundario"],
                "indice_terciario": row["indice_terciario"],
                "var_diaria_pct": row["var_diaria_pct"],
                "var_semanal_pct": row["var_semanal_pct"],
                "var_mensal_pct": row["var_mensal_pct"],
                "var_homologa_pct": row["var_homologa_pct"],
                "capacidade_media": row["capacidade_media"],
                "n_empresas_respondentes": row["n_empresas_respondentes"],
                "n_empresas_activas": row["n_empresas_activas"],
                "taxa_resposta": row["taxa_resposta"],
                "suprimido_k5": row["suprimido_k5"],
                "hash_snapshot": row["hash_snapshot"],
            }
            for row in calc["series"]
        ]
        client.table("ind_series_temporais").insert(series_rows).execute()
        client.table("ind_audit_log").insert(
            {
                "dataset_env": dataset_env,
                "actor_user_id": str(g.current_user.id),
                "action": "close_day_vintage",
                "target_table": "ind_series_temporais",
                "target_id": vintage,
                "reason": str(body.get("reason") or f"Fecho de dia DST 001/2026 ({vintage})"),
                "metadata_json": {"rows_published": len(series_rows), "quality_class": quality_class},
            }
        ).execute()
        return jsonify({"ok": True, "vintage": vintage, "dataset_env": dataset_env, "rows_published": len(series_rows), "latest": calc["series"][-1]}), 201
    except Exception as exc:
        if _is_missing_table_error(exc):
            return jsonify({"error": "Migração 078 pendente.", "migration_required": True}), 503
        if "duplicate key" in str(exc).lower() or "23505" in str(exc):
            return jsonify({"error": "Este vintage já foi publicado (imutável segundo DST 001/2026). Use um novo vintage."}), 409
        return jsonify({"error": "Falha ao fechar o dia."}), 500


@industrias_bp.get("/ine-comparison")
@require_roles(UserRole.ADMIN)
def list_ine_comparison():
    """Lista tabela E_COMPARACAO_OFICIAL (Viabiliza Mensal vs INE IPI)."""
    container: Container = industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    if client is None:
        return jsonify({"error": "Cliente Supabase indisponível.", "migration_required": True}), 503
    try:
        res = (
            client.table("ind_comparacao_oficial")
            .select("mes_referencia,indice_viabiliza_mensal,ipi_ine_primeira_pub,ipi_ine_revisto,diferenca_pontos,data_publicacao_ine,source_reference,updated_at")
            .order("mes_referencia", desc=True)
            .limit(60)
            .execute()
        )
        return jsonify({"items": res.data or []}), 200
    except Exception as exc:
        if _is_missing_table_error(exc):
            return jsonify({"error": "Migração 078 pendente.", "migration_required": True}), 503
        return jsonify({"error": "Falha ao ler comparação INE."}), 500


@industrias_bp.post("/ine-comparison")
@require_roles(UserRole.ADMIN)
def upsert_ine_comparison():
    """Regista ou actualiza comparação mensal Viabiliza vs INE IPI (E_COMPARACAO_OFICIAL)."""
    body = request.get_json(silent=True) or {}
    mes_ref = str(body.get("mes_referencia") or "").strip()[:10]
    if not mes_ref:
        return jsonify({"error": "mes_referencia obrigatório (YYYY-MM-01)."}), 400
    viab_m = body.get("indice_viabiliza_mensal")
    ine_pub = body.get("ipi_ine_primeira_pub")
    ine_rev = body.get("ipi_ine_revisto")
    ref_ine = ine_rev if ine_rev is not None else ine_pub
    diff_pts = (float(viab_m) - float(ref_ine)) if (viab_m is not None and ref_ine is not None) else None

    container: Container = industrias_bp.container  # type: ignore[attr-defined]
    client = _get_supabase_client(container)
    if client is None:
        return jsonify({"error": "Cliente Supabase indisponível.", "migration_required": True}), 503
    try:
        row = {
            "mes_referencia": mes_ref,
            "indice_viabiliza_mensal": float(viab_m) if viab_m is not None else None,
            "ipi_ine_primeira_pub": float(ine_pub) if ine_pub is not None else None,
            "ipi_ine_revisto": float(ine_rev) if ine_rev is not None else None,
            "diferenca_pontos": round(diff_pts, 6) if diff_pts is not None else None,
            "data_publicacao_ine": body.get("data_publicacao_ine") or None,
            "source_reference": str(body.get("source_reference") or "")[:300] or None,
        }
        client.table("ind_comparacao_oficial").upsert(row, on_conflict="mes_referencia").execute()
        return jsonify({"ok": True, "item": row}), 200
    except Exception as exc:
        if _is_missing_table_error(exc):
            return jsonify({"error": "Migração 078 pendente.", "migration_required": True}), 503
        return jsonify({"error": "Falha ao gravar comparação INE."}), 500
