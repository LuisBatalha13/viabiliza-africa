"""Rotas REST Flask — Viabiliza Customs Intelligence (VCI Multi-País: Angola, SADC & África)."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from app.domain.customs.customs_engine import (
    calculate_customs_estimate,
    compute_customs_variance,
    get_country_customs_profile,
    list_country_customs_profiles,
)
from app.infrastructure.pdf.customs_report_pdf import generate_customs_estimate_pdf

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
