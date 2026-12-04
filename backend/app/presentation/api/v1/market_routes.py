"""Rotas REST do módulo ViabilizA+ Markets (Angola BODIVA + SADC & África)."""

from __future__ import annotations

import io
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file

from app.di.container import Container
from app.domain.exceptions.domain_exceptions import ValidationError
from app.presentation.decorators.rbac import require_auth

markets_bp = Blueprint("markets", __name__, url_prefix="/api/v1/markets")


@markets_bp.get("/overview")
@require_auth
def get_markets_overview():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_markets_overview_use_case.execute(
        user=g.current_user,
        exchange_code=request.args.get("exchange"),
        sector=request.args.get("sector"),
        query=request.args.get("q"),
        display_currency=request.args.get("currency") or "USD",
    )
    return jsonify(res), 200


@markets_bp.get("/companies/<string:ticker>")
@require_auth
def get_market_company_detail(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_market_company_detail_use_case.execute(
        ticker=ticker,
        display_currency=request.args.get("currency") or "USD",
    )
    return jsonify(res), 200


@markets_bp.get("/sector-benchmarks")
@require_auth
def get_sector_benchmarks():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_sector_benchmarks_use_case.execute(sector=request.args.get("sector"))
    return jsonify(res), 200


@markets_bp.post("/sync")
@require_auth
def sync_markets_live():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.sync_markets_live_use_case.execute(user=g.current_user)
    return jsonify(res), 200


@markets_bp.post("/import-bodiva-bulletin")
@require_auth
def import_bodiva_bulletin():
    if "file" not in request.files:
        raise ValidationError("Anexe um ficheiro .csv ou .xlsx exportado do portal da BODIVA.")
    up = request.files["file"]
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.import_bodiva_bulletin_use_case.execute(
        user=g.current_user,
        filename=up.filename or "bodiva_boletim.csv",
        raw_bytes=up.read(),
    )
    return jsonify(res), 200


@markets_bp.post("/ipo-mandates/<uuid:mandate_id>/apply-peers")
@require_auth
def apply_market_peers_to_ipo(mandate_id: UUID):
    body = request.get_json(silent=True) or {}
    tickers = body.get("tickers") or []
    sovereign_code = body.get("sovereign_instrument_code")
    apply_beta = bool(body.get("apply_sector_beta", True))
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.apply_market_peers_to_ipo_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        tickers=tickers if isinstance(tickers, list) else [],
        sovereign_instrument_code=str(sovereign_code).strip() if sovereign_code else None,
        apply_sector_beta=apply_beta,
    )
    return jsonify(res), 200


# ── Africa Economic Observatory (AEO) & Policy Intelligence Engine ─────────────


@markets_bp.get("/aeo/overview")
@require_auth
def get_aeo_overview():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_aeo_overview_use_case.execute(
        country_code=request.args.get("country") or "AO",
        region=request.args.get("region"),
    )
    return jsonify(res), 200


@markets_bp.post("/aeo/sync")
@require_auth
def sync_aeo_world_bank():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.sync_aeo_world_bank_use_case.execute(user=g.current_user)
    return jsonify(res), 200


@markets_bp.post("/aeo/simulate")
@require_auth
def simulate_aeo_policy():
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.simulate_aeo_policy_use_case.execute(
        country_code=str(body.get("country_code") or "AO"),
        new_vat_rate_pct=body.get("new_vat_rate_pct"),
        new_cit_rate_pct=body.get("new_cit_rate_pct"),
        policy_rate_delta_bps=float(body.get("policy_rate_delta_bps") or 0.0),
        fx_depreciation_pct=float(body.get("fx_depreciation_pct") or 0.0),
        import_tariff_delta_pct=float(body.get("import_tariff_delta_pct") or 0.0),
    )
    return jsonify(res), 200


@markets_bp.post("/aeo/alerts")
@require_auth
def create_aeo_alert():
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.create_aeo_alert_use_case.execute(user=g.current_user, payload=body)
    return jsonify(res), 201


@markets_bp.get("/aeo/outlook-pdf")
@require_auth
def export_aeo_outlook_pdf():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    pdf_bytes, fname = container.export_aeo_outlook_pdf_use_case.execute(
        country_code=request.args.get("country") or "AO",
        language=request.args.get("language") or "pt",
        user=g.current_user,
    )
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=fname,
    )


@markets_bp.post("/aeo/apply-to-ipo/<uuid:mandate_id>")
@require_auth
def apply_aeo_macro_to_ipo(mandate_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.apply_aeo_macro_to_ipo_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        country_code=str(body.get("country_code") or "AO"),
    )
    return jsonify(res), 200
