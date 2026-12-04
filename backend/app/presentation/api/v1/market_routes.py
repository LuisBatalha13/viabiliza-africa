"""Rotas REST do módulo ViabilizA+ Markets (Angola BODIVA + SADC & África)."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, g, jsonify, request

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
