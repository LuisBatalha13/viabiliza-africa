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

from flask import Blueprint, g, jsonify, request

from app.application.services.decision_intelligence_service import DecisionIntelligenceService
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
