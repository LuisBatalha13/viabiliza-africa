"""Rotas REST do módulo ViabilizA+ Markets (Angola BODIVA + SADC & África)."""

from __future__ import annotations

import io
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file

from app.application.services import fx_service
from app.application.use_cases.subscriptions.public_plans import _catalog_fallback_plan, to_public_plan_output
from app.di.container import Container
from app.domain.catalog.plan_commercial_pricing import MARKETS_PLAN_CODES
from app.domain.catalog.sadc_markets_seed import MARKET_EXCHANGES
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.financial.market_analytics import (
    build_company_ohlc_series,
    build_exchange_liquidity_and_hhi,
    build_issuer_360_analytics,
    build_proprietary_indices,
)
from app.presentation.decorators.rbac import require_auth

markets_bp = Blueprint("markets", __name__, url_prefix="/api/v1/markets")
public_markets_bp = Blueprint("public_markets", __name__, url_prefix="/api/v1/public/markets")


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


@markets_bp.get("/indices")
@require_auth
def get_proprietary_indices():
    """Retorna a família completa de índices proprietários iViabilizA+ (AOA, USD, SADC, OT-NR) & HHI."""
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    all_companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    indices = build_proprietary_indices(
        all_companies,
        yields,
        convert_fn=fx_service.convert_amount,
    )
    hhi = build_exchange_liquidity_and_hhi(
        all_companies,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )
    return jsonify({"display_currency": target_ccy, "indices": indices, "exchange_hhi": hhi}), 200


@public_markets_bp.get("/snapshot")
def get_public_markets_snapshot():
    """Snapshot público para a landing independente /markets e rotas SEO /bolsa (sem autenticação)."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    ex_filter = (request.args.get("exchange") or "").strip().upper()
    if ex_filter in ("", "ALL"):
        ex_filter = ""

    all_companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()

    def _enrich(c: dict) -> dict:
        src_ccy = str(c.get("currency") or "USD")
        px_native = float(c.get("latest_price") or 0.0)
        mcap_native = float(c.get("market_cap") or 0.0)
        return {
            "ticker": c.get("ticker"),
            "isin": c.get("isin"),
            "company_name": c.get("company_name"),
            "exchange_code": c.get("exchange_code"),
            "country": c.get("country"),
            "currency": src_ccy,
            "sector": c.get("sector"),
            "latest_price": px_native,
            "prev_close": float(c.get("prev_close") or 0.0),
            "change_pct": float(c.get("change_pct") or 0.0),
            "volume": float(c.get("volume") or 0.0),
            "display_currency": target_ccy,
            "price_display": round(fx_service.convert_amount(px_native, src_ccy, target_ccy), 4),
            "market_cap_display": round(fx_service.convert_amount(mcap_native, src_ccy, target_ccy), 2),
            "ev_ebitda": c.get("ev_ebitda"),
            "pe_ratio": c.get("pe_ratio"),
            "pbv_ratio": c.get("pbv_ratio"),
            "dividend_yield_pct": c.get("dividend_yield_pct"),
            "data_freshness": c.get("data_freshness"),
            "source_provider": c.get("source_provider"),
        }

    bodiva_rows = [_enrich(c) for c in all_companies if str(c.get("exchange_code") or "").upper() == "BODIVA"]
    filtered = [
        _enrich(c)
        for c in all_companies
        if (not ex_filter or str(c.get("exchange_code") or "").upper() == ex_filter)
    ]

    hhi_map = build_exchange_liquidity_and_hhi(
        all_companies,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )
    exchanges_summary = []
    for ex in MARKET_EXCHANGES:
        ex_items = [c for c in all_companies if str(c.get("exchange_code") or "").upper() == ex["code"]]
        ex_mcap = sum(
            fx_service.convert_amount(float(r.get("market_cap") or 0.0), str(r.get("currency") or "USD"), target_ccy)
            for r in ex_items
        )
        hhi_meta = hhi_map.get(ex["code"], {})
        exchanges_summary.append(
            {
                **ex,
                "listed_count": len(ex_items),
                "total_market_cap_display": round(ex_mcap, 2),
                "hhi": hhi_meta.get("hhi", 0),
                "hhi_status": hhi_meta.get("hhi_status", "diversified"),
                "top1_ticker": hhi_meta.get("top1_ticker", "—"),
                "top1_weight_pct": hhi_meta.get("top1_weight_pct", 0.0),
                "daily_turnover_display": hhi_meta.get("daily_turnover_display", 0.0),
            }
        )

    standalone_plans = []
    for pcode in MARKETS_PLAN_CODES:
        plan_obj = container.subscription_repository.find_plan_by_code(pcode) or _catalog_fallback_plan(pcode)
        if plan_obj is not None:
            standalone_plans.append(
                to_public_plan_output(plan_obj, pricing=container.commercial_pricing_service)
            )

    return (
        jsonify(
            {
                "display_currency": target_ccy,
                "fx_snapshot": fx_service.get_fx_snapshot(),
                "exchanges": exchanges_summary,
                "indices": build_proprietary_indices(
                    all_companies,
                    yields,
                    convert_fn=fx_service.convert_amount,
                ),
                "bodiva_companies": bodiva_rows,
                "companies": filtered,
                "sovereign_yields": yields,
                "standalone_plans": standalone_plans,
                "disclaimer": (
                    "Dados consolidados a partir de boletins oficiais pós-fecho (BODIVA / BNA) e feeds pan-africanos "
                    "(JSE/SADC) exclusivamente para análise quantitativa e benchmarking. Não constitui recomendação "
                    "personalizada de investimento nem execução de ordens."
                ),
            }
        ),
        200,
    )


@public_markets_bp.get("/companies/<string:ticker>")
def get_public_market_company(ticker: str):
    """Ficha pública SEO da cotada (/bolsa/[ticker]) sem necessidade de login."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    norm = ticker.strip().upper()
    all_companies = container.market_repository.list_companies()
    company = next((c for c in all_companies if str(c.get("ticker") or "").upper() == norm), None)
    if company is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404

    src_ccy = str(company.get("currency") or "AOA")
    px = float(company.get("latest_price") or 0.0)
    mcap = float(company.get("market_cap") or 0.0)
    sector_peers = [
        c
        for c in all_companies
        if str(c.get("sector") or "") == str(company.get("sector") or "")
        and str(c.get("ticker") or "").upper() != norm
    ]
    yields = container.market_repository.list_sovereign_yields()
    ohlc = build_company_ohlc_series(
        company,
        target_ccy=src_ccy,
        convert_fn=fx_service.convert_amount,
    )
    analytics_360 = build_issuer_360_analytics(
        company,
        sector_peers,
        yields,
        convert_fn=fx_service.convert_amount,
    )
    peers = [
        {
            "ticker": c.get("ticker"),
            "company_name": c.get("company_name"),
            "exchange_code": c.get("exchange_code"),
            "latest_price": float(c.get("latest_price") or 0.0),
            "currency": c.get("currency"),
            "change_pct": float(c.get("change_pct") or 0.0),
        }
        for c in all_companies
        if str(c.get("exchange_code") or "") == str(company.get("exchange_code") or "")
        and str(c.get("ticker") or "").upper() != norm
    ][:8]

    return (
        jsonify(
            {
                "display_currency": target_ccy,
                "company": {
                    **company,
                    "display_currency": target_ccy,
                    "price_display": round(fx_service.convert_amount(px, src_ccy, target_ccy), 4),
                    "price_usd": round(fx_service.convert_amount(px, src_ccy, "USD"), 2),
                    "market_cap_display": round(fx_service.convert_amount(mcap, src_ccy, target_ccy), 2),
                    "ohlc_series": ohlc,
                    "analytics_360": analytics_360,
                },
                "peers": peers,
                "fx_snapshot": fx_service.get_fx_snapshot(),
            }
        ),
        200,
    )
