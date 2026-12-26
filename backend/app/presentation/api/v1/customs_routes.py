"""Rotas REST Flask — Viabiliza Customs Intelligence (VCI Multi-País: Angola, SADC & África)."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request

from app.application.services.vci_lifecycle_service import (
    extract_actual_costs_from_document,
    inject_vci_into_project_cost_items,
    list_user_vci_history,
    persist_vci_verification_and_publish_price,
)
from app.domain.customs.customs_engine import (
    calculate_customs_estimate,
    compute_customs_variance,
    get_country_customs_profile,
    list_country_customs_profiles,
)
from app.infrastructure.pdf.customs_report_pdf import generate_customs_estimate_pdf
from app.presentation.decorators.rbac import require_auth

_MAX_EXTRACT_BYTES = 8 * 1024 * 1024

customs_bp = Blueprint("customs", __name__, url_prefix="/api/v1/customs")


@customs_bp.get("/profiles")
def customs_profiles():
    """Lista perfis aduaneiros multi-país (29 países: Angola, SACU, SADC & África)."""
    country = request.args.get("country")
    if country:
        return jsonify({"profile": get_country_customs_profile(country)}), 200
    items = list_country_customs_profiles()
    return jsonify({"count": len(items), "profiles": items}), 200


@customs_bp.post("/estimate")
def customs_estimate():
    """VCI-03 — Calcula valor aduaneiro, impostos, desembolso de caixa e custo económico."""
    body = request.get_json(silent=True) or {}
    try:
        res = calculate_customs_estimate(body)
    except (TypeError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(res), 200


@customs_bp.post("/variance")
def customs_variance():
    """VCI-09 — Compara estimativa vs. liquidação real e devolve registo `actual_landed_cost`."""
    body = request.get_json(silent=True) or {}
    est = body.get("estimated_lines")
    act = body.get("actual_lines")
    if not isinstance(est, dict) or not isinstance(act, dict):
        return jsonify(
            {"error": {"code": "validation_error", "message": "Forneça estimated_lines e actual_lines (dict)."}}
        ), 400
    res = compute_customs_variance(
        estimated_lines=est,
        actual_lines=act,
        evidence_level=str(body.get("evidence_level") or "E0"),
        country=str(body.get("country") or "AO"),
        currency=str(body.get("currency") or "USD"),
        quantity=float(body.get("quantity") or 1.0),
        hs_code=body.get("hs_code"),
    )
    return jsonify(res), 200


@customs_bp.post("/report.pdf")
def customs_report_pdf():
    """VCI-08 — Gera PDF técnico auditável (SHA-256 + aviso legal VFTA-DQ-001)."""
    body = request.get_json(silent=True) or {}
    try:
        estimate = calculate_customs_estimate(body)
    except (TypeError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    pdf_bytes, digest = generate_customs_estimate_pdf(
        estimate,
        product_description=str(body.get("product_description") or "Mercadoria Geral"),
        hs_code=body.get("hs_code"),
        importer_name=body.get("importer_name"),
    )
    cc = str(estimate.get("destination_country") or "AO")
    return Response(
        pdf_bytes,
        status=200,
        headers={
            "Content-Type": "application/pdf",
            "Content-Disposition": f'attachment; filename="vci-estimativa-{cc}-{digest[:8]}.pdf"',
            "X-Report-SHA256": digest,
        },
    )


@customs_bp.post("/extract-document")
@require_auth
def customs_extract_document():
    """VCI-09 — Extracção assistida por Gemini (E2) de DU / Nota de Liquidação / Factura."""
    file_obj = request.files.get("file")
    if file_obj is None or not file_obj.filename:
        return jsonify({"error": {"code": "validation_error", "message": "Carregue um ficheiro PDF/PNG/JPG/TXT."}}), 400
    raw = file_obj.read(_MAX_EXTRACT_BYTES + 1)
    if len(raw) > _MAX_EXTRACT_BYTES:
        return jsonify({"error": {"code": "file_too_large", "message": "Ficheiro excede o limite de 8 MB."}}), 413
    res = extract_actual_costs_from_document(raw, file_obj.filename)
    if not res.get("ok"):
        return jsonify({"error": {"code": res.get("error", "extraction_failed"), "message": "Não foi possível extrair os valores do documento."}}), 422
    return jsonify(res), 200


@customs_bp.post("/verify-actual")
def customs_verify_actual():
    """VCI-09 + VCI-10 — Persiste liquidação real, calcula desvio e publica `actual_landed_cost` no Observatório."""
    user = getattr(g, "current_user", None)
    if user is None:
        return jsonify({"error": {"code": "unauthorized", "message": "Autenticação obrigatória."}}), 401
    body = request.get_json(silent=True) or {}
    estimate_input = body.get("estimate_input")
    actual_lines = body.get("actual_lines")
    if not isinstance(estimate_input, dict) or not isinstance(actual_lines, dict):
        return jsonify({"error": {"code": "validation_error", "message": "Forneça estimate_input e actual_lines."}}), 400
    container = getattr(customs_bp, "container", None)
    sb_client = getattr(container, "supabase_client", None)
    try:
        res = persist_vci_verification_and_publish_price(
            sb_client,
            owner_id=str(user.id),
            estimate_input=estimate_input,
            actual_lines=actual_lines,
            evidence_level=str(body.get("evidence_level") or "E1"),
            document_ref=body.get("document_ref"),
            publish_to_observatory=bool(body.get("publish_to_observatory", True)),
            macro_sector=body.get("macro_sector"),
        )
    except (TypeError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(res), 201


@customs_bp.get("/history")
def customs_history():
    """Lista simulações VCI imutáveis recentes do utilizador."""
    user = getattr(g, "current_user", None)
    if user is None:
        return jsonify({"error": {"code": "unauthorized", "message": "Autenticação obrigatória."}}), 401
    container = getattr(customs_bp, "container", None)
    sb_client = getattr(container, "supabase_client", None)
    limit = request.args.get("limit", default=20, type=int)
    items = list_user_vci_history(sb_client, owner_id=str(user.id), limit=limit)
    return jsonify({"count": len(items), "items": items}), 200


@customs_bp.post("/inject-project")
def customs_inject_project():
    """VCI-12 — Injecta o custo posto no destino num Estudo de Viabilidade (CAPEX/OPEX) com snapshot imutável."""
    user = getattr(g, "current_user", None)
    if user is None:
        return jsonify({"error": {"code": "unauthorized", "message": "Autenticação obrigatória."}}), 401
    body = request.get_json(silent=True) or {}
    raw_pid = str(body.get("project_id") or "").strip()
    estimate_input = body.get("estimate_input")
    if not raw_pid or not isinstance(estimate_input, dict):
        return jsonify({"error": {"code": "validation_error", "message": "Forneça project_id e estimate_input."}}), 400
    try:
        project_uuid = UUID(raw_pid)
    except ValueError:
        return jsonify({"error": {"code": "validation_error", "message": "project_id inválido."}}), 400

    container = getattr(customs_bp, "container", None)
    if container is None:
        return jsonify({"error": {"code": "service_unavailable", "message": "Container indisponível."}}), 503
    try:
        res = inject_vci_into_project_cost_items(
            container,
            owner_id=user.id,
            project_id=project_uuid,
            estimate_input=estimate_input,
            item_type=str(body.get("item_type") or "capex"),
            cost_basis=str(body.get("cost_basis") or "economic"),
            category=body.get("category"),
        )
    except (TypeError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(res), 201
