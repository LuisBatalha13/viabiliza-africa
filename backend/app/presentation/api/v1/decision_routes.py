"""Rotas REST do Viabiliza+ Decision Intelligence (VDI) & Sprint C1 (Lineage + Screening).

Endpoints autenticados:
- POST /api/v1/projects/<project_id>/decision-opinion
- GET  /api/v1/projects/<project_id>/decision-opinion/history
- GET  /api/v1/projects/<project_id>/assumption-evidences
- PUT  /api/v1/projects/<project_id>/assumption-evidences
- POST /api/v1/projects/<project_id>/decision-alternatives
- GET  /api/v1/projects/<project_id>/calculation-lineage
- POST /api/v1/projects/screening
"""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request

from app.application.services.audit_trail_service import AuditTrailService, MAX_SOURCE_DOC_BYTES
from app.application.services.decision_intelligence_service import DecisionIntelligenceService
from app.domain.financial.comfar_periodicity_engine import (
    build_comfar_periodic_excel,
    compute_comfar_periodic_schedule,
)
from app.infrastructure.security.input_sanitizers import read_upload_bounded
from app.domain.decision.portfolio_rationing import optimize_portfolio_capital_rationing
from app.domain.decision.screening_engine import run_quick_investment_screening
from app.presentation.decorators.rbac import require_auth

decision_bp = Blueprint("decision_intelligence", __name__, url_prefix="/api/v1/projects")


def _service() -> DecisionIntelligenceService:
    container = getattr(decision_bp, "container", None)
    if container is None:
        raise RuntimeError("Container DI não inicializado em decision_bp.")
    return DecisionIntelligenceService(container)


@decision_bp.post("/<uuid:project_id>/decision-opinion")
@require_auth
def post_decision_opinion(project_id: UUID):
    """Emite Parecer Independente VDI (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO + VIRI)."""
    payload = request.get_json(silent=True) or {}
    risk_profile = str(payload.get("risk_profile") or "dfi_balanced").strip().lower()
    regulatory_flags = payload.get("regulatory_flags") if isinstance(payload.get("regulatory_flags"), dict) else {}
    persist = bool(payload.get("persist", True))
    include_ai_explanation = bool(payload.get("include_ai_explanation", False))
    locale = str(payload.get("locale") or "pt").strip().lower()[:5]

    result = _service().evaluate_project_decision(
        actor_id=g.current_user.id,
        project_id=project_id,
        risk_profile=risk_profile,
        regulatory_flags=regulatory_flags,
        persist=persist,
        include_ai_explanation=include_ai_explanation,
        locale=locale,
    )
    return jsonify(result), 200


@decision_bp.get("/<uuid:project_id>/decision-opinion/history")
@require_auth
def get_decision_opinion_history(project_id: UUID):
    """Lista o histórico auditável (append-only) de pareceres emitidos para o projecto."""
    try:
        limit = int(request.args.get("limit", 20))
    except (TypeError, ValueError):
        limit = 20
    data = _service().list_decision_history(g.current_user.id, project_id, limit=limit)
    return jsonify(data), 200


@decision_bp.get("/<uuid:project_id>/assumption-evidences")
@require_auth
def get_assumption_evidences(project_id: UUID):
    """Lista as evidências de validação de pressupostos do projecto."""
    data = _service().list_assumption_evidences(g.current_user.id, project_id)
    return jsonify(data), 200


@decision_bp.put("/<uuid:project_id>/assumption-evidences")
@require_auth
def put_assumption_evidence(project_id: UUID):
    """Regista ou actualiza a evidência documental de um pressuposto do projecto."""
    payload = request.get_json(silent=True) or {}
    data = _service().upsert_assumption_evidence(g.current_user.id, project_id, payload)
    return jsonify(data), 200


@decision_bp.post("/<uuid:project_id>/decision-alternatives")
@require_auth
def post_decision_alternatives(project_id: UUID):
    """Compara o Projecto Base contra alternativas (Arrendar, Adquirir, Terceirizar, Não Investir)."""
    payload = request.get_json(silent=True) or {}
    risk_profile = str(payload.get("risk_profile") or "dfi_balanced").strip().lower()
    raw_alts = payload.get("alternatives")
    custom_alts = raw_alts if isinstance(raw_alts, list) and len(raw_alts) > 0 else None
    data = _service().compare_project_alternatives(
        actor_id=g.current_user.id,
        project_id=project_id,
        risk_profile=risk_profile,
        custom_alternatives=custom_alts,
    )
    return jsonify(data), 200


@decision_bp.get("/<uuid:project_id>/calculation-lineage")
@require_auth
def get_project_calculation_lineage(project_id: UUID):
    """Devolve a árvore auditável de fórmulas, inputs e hash SHA-256 dos KPIs financeiros."""
    data = _service().get_calculation_lineage(g.current_user.id, project_id)
    return jsonify(data), 200


@decision_bp.post("/screening")
def post_quick_investment_screening():
    """Triagem Rápida Pública de Investimento em 2 minutos (Nível 1 PSAT · determinística, stateless)."""
    payload = request.get_json(silent=True) or {}
    data = run_quick_investment_screening(payload)
    return jsonify(data), 200


@decision_bp.get("/<uuid:project_id>/bankability-readiness")
@require_auth
def get_project_bankability_readiness(project_id: UUID):
    """Calcula o Bankability Readiness Score (0–100) + Checklist Data Room (DealRoom-style)."""
    data = _service().get_bankability_readiness(g.current_user.id, project_id)
    return jsonify(data), 200


@decision_bp.post("/<uuid:project_id>/continuous-revaluation")
@require_auth
def post_continuous_revaluation(project_id: UUID):
    """Recalcula viabilidade com dados reais de execução + Forecast Accuracy MAPE (Sprint C3)."""
    payload = request.get_json(silent=True) or {}
    data = _service().revaluate_project_with_actuals(g.current_user.id, project_id, payload)
    return jsonify(data), 200


@decision_bp.post("/portfolio-rationing")
@require_auth
def post_portfolio_capital_rationing():
    """Optimização multi-projecto sob restrição de CAPEX (0-1 Knapsack · Sprint C4)."""
    payload = request.get_json(silent=True) or {}
    projects = payload.get("projects") if isinstance(payload.get("projects"), list) else []
    budget_limit = float(payload.get("budget_limit") or 0.0)
    min_dscr_raw = payload.get("min_dscr")
    min_dscr = float(min_dscr_raw) if min_dscr_raw is not None else None
    currency = str(payload.get("currency") or "USD").strip().upper()[:5]
    data = optimize_portfolio_capital_rationing(
        projects,
        budget_limit=budget_limit,
        min_dscr=min_dscr,
        currency=currency,
    )
    return jsonify(data), 200


# ── Auditoria por Clique (Click-to-Source) & Cofre Documental (Data Room) ──


def _audit_service() -> AuditTrailService:
    container: Container = decision_bp.container  # type: ignore[attr-defined]
    return AuditTrailService(container)


@decision_bp.get("/<uuid:project_id>/cell-audit-trail")
@require_auth
def get_project_cell_audit_trail(project_id: UUID):
    """Rastreia uma célula do Balanço/DRE/Fluxo/KPIs até fórmula, parcelas e documentos na nuvem."""
    line_key = str(request.args.get("line_key") or "general.supporting").strip()
    year_raw = request.args.get("year")
    val_raw = request.args.get("value")
    try:
        year = int(year_raw) if year_raw not in (None, "") else None
    except (TypeError, ValueError):
        year = None
    try:
        cell_value = float(val_raw) if val_raw not in (None, "") else None
    except (TypeError, ValueError):
        cell_value = None
    data = _audit_service().get_cell_audit_trail(
        g.current_user.id,
        project_id,
        line_key=line_key,
        year=year,
        cell_value=cell_value,
    )
    return jsonify(data), 200


@decision_bp.get("/<uuid:project_id>/source-documents")
@require_auth
def list_project_source_documents(project_id: UUID):
    """Lista os documentos de suporte (pro-formas, orçamentos, facturas, contratos) do Data Room."""
    cid_raw = request.args.get("cost_item_id")
    cost_item_id = UUID(cid_raw) if cid_raw else None
    line_key = (request.args.get("statement_line_key") or "").strip() or None
    data = _audit_service().list_documents(
        g.current_user.id,
        project_id,
        cost_item_id=cost_item_id,
        statement_line_key=line_key,
    )
    return jsonify(data), 200


@decision_bp.post("/<uuid:project_id>/source-documents")
@require_auth
def upload_project_source_document(project_id: UUID):
    """Carrega documento de suporte (PDF, PNG/JPG, Excel/CSV até 10MB) para o cofre privado na nuvem."""
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Envie o ficheiro no campo 'file'."}}), 400
    f = request.files["file"]
    try:
        raw_bytes = read_upload_bounded(f, max_bytes=MAX_SOURCE_DOC_BYTES)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400

    form = request.form
    cid_raw = (form.get("cost_item_id") or "").strip()
    cost_item_id = UUID(cid_raw) if cid_raw else None
    amt_raw = (form.get("amount") or "").strip()
    try:
        amount = float(amt_raw) if amt_raw else None
    except ValueError:
        amount = None

    data = _audit_service().upload_document(
        g.current_user.id,
        getattr(g.current_user, "email", None),
        project_id,
        filename=f.filename or "documento.pdf",
        content_type=f.mimetype or "application/octet-stream",
        raw_bytes=raw_bytes,
        title=form.get("title"),
        doc_type=form.get("doc_type") or "proforma",
        statement_line_key=form.get("statement_line_key") or "general.supporting",
        cost_item_id=cost_item_id,
        supplier_name=form.get("supplier_name"),
        document_date=form.get("document_date"),
        amount=amount,
        currency=form.get("currency"),
        evidence_level=form.get("evidence_level") or "E1",
        notes=form.get("notes"),
    )
    return jsonify(data), 201


@decision_bp.get("/<uuid:project_id>/source-documents/<uuid:doc_id>/download")
@require_auth
def download_project_source_document(project_id: UUID, doc_id: UUID):
    """Serve o ficheiro original (inline preview ou download) após validação de autorização."""
    meta, raw_bytes = _audit_service().download_document(g.current_user.id, project_id, doc_id)
    inline = str(request.args.get("inline") or "").strip().lower() in ("1", "true", "yes")
    disp = "inline" if inline else "attachment"
    filename = str(meta.get("filename") or "documento.pdf").replace('"', "")
    return Response(
        raw_bytes,
        mimetype=str(meta.get("content_type") or "application/octet-stream"),
        headers={
            "Content-Disposition": f'{disp}; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "X-Document-SHA256": str(meta.get("file_sha256") or ""),
        },
    )


@decision_bp.delete("/<uuid:project_id>/source-documents/<uuid:doc_id>")
@require_auth
def delete_project_source_document(project_id: UUID, doc_id: UUID):
    """Remove documento de suporte do cofre do projecto."""
    data = _audit_service().delete_document(g.current_user.id, project_id, doc_id)
    return jsonify(data), 200


@decision_bp.post("/<uuid:project_id>/comfar-schedule")
@require_auth
def post_project_comfar_schedule(project_id: UUID):
    """Gera matriz periódica UNIDO COMFAR (Mensal/Trimestral/Anual/Híbrido + IDC + Sazonalidade) em JSON ou Excel."""
    container: Container = decision_bp.container  # type: ignore[attr-defined]
    ctx = container.project_context_resolver.resolve(g.current_user.id, project_id)
    if not container.analysis_access_policy.can_view_analysis(
        ctx.actor, ctx.project, is_shared=bool(getattr(ctx, "is_shared", False))
    ):
        return jsonify({"error": {"code": "forbidden", "message": "Sem permissão para este projecto."}}), 403

    project = ctx.project
    ccy = project.currency.value if hasattr(project.currency, "value") else str(project.currency or "AOA")
    analyses = container.analysis_repository.find_by_project(project_id, limit=1)
    assump = analyses[0].assumptions if analyses and isinstance(analyses[0].assumptions, dict) else {}

    body = request.get_json(silent=True) or {}
    schedule = compute_comfar_periodic_schedule(
        project_name=project.name,
        currency=ccy,
        periodicity=str(body.get("periodicity") or "quarterly"),
        horizon_years=int(body.get("horizon_years") or getattr(project, "horizon_years", 5) or 5),
        initial_investment=float(body.get("initial_investment") or getattr(project, "investment_amount", 0) or assump.get("capex_total") or 1_000_000),
        annual_revenue_year1=float(body.get("annual_revenue_year1") or assump.get("annual_revenue_year1") or 1_200_000),
        annual_opex_year1=float(body.get("annual_opex_year1") or assump.get("annual_opex_year1") or 750_000),
        revenue_growth_pct=float(body.get("revenue_growth_pct") if body.get("revenue_growth_pct") is not None else (assump.get("revenue_growth_rate") or 6.0)),
        opex_growth_pct=float(body.get("opex_growth_pct") if body.get("opex_growth_pct") is not None else (assump.get("opex_growth_rate") or 4.5)),
        discount_rate_pct=float(body.get("discount_rate_pct") if body.get("discount_rate_pct") is not None else (assump.get("discount_rate") or 14.0)),
        tax_rate_pct=float(body.get("tax_rate_pct") if body.get("tax_rate_pct") is not None else (assump.get("tax_rate") or 25.0)),
        debt_ratio_pct=float(body.get("debt_ratio_pct") if body.get("debt_ratio_pct") is not None else (assump.get("debt_ratio") or 40.0)),
        interest_rate_pct=float(body.get("interest_rate_pct") if body.get("interest_rate_pct") is not None else (assump.get("interest_rate") or 12.0)),
        construction_months=int(body.get("construction_months") or 0),
        capitalize_idc=bool(body.get("capitalize_idc", True)),
        seasonality_profile=str(body.get("seasonality_profile") or "uniform"),
    )

    fmt = (request.args.get("format") or "json").strip().lower()
    if fmt == "xlsx":
        xlsx_bytes = build_comfar_periodic_excel(schedule)
        return Response(
            xlsx_bytes,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="Viabiliza_COMFAR_{schedule["periodicity"]}_{project_id}.xlsx"'
            },
        )
    return jsonify(schedule), 200
