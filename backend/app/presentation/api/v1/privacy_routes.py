"""Rotas REST de Privacidade, Consentimentos e Direitos DSAR (30 Países Africanos)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from flask import Blueprint, Response, g, jsonify, request

from app.domain.catalog.data_protection_catalog import (
    DATA_PROTECTION_30_COUNTRIES,
    get_country_data_protection,
)
from app.domain.services.price_forecast_engine import compute_price_series_forecast
from app.infrastructure.supabase.response_helpers import get_rows
from app.presentation.decorators.rbac import require_auth

if TYPE_CHECKING:
    from app.di.container import Container

privacy_bp = Blueprint("privacy", __name__, url_prefix="/api/v1")

_CONSENT_COLS = "id,user_id,country_code,policy_version,consent_type,granted,granted_at,revoked_at"
_DSAR_COLS = "id,user_id,country_code,request_type,status,reason,audit_sha256,requested_at,completed_at"


@privacy_bp.get("/public/privacy/countries")
def list_30_country_data_protection_laws():
    """Catálogo público das leis de protecção de dados dos 30 países africanos suportados."""
    return jsonify(
        {
            "count": len(DATA_PROTECTION_30_COUNTRIES),
            "policy_version": "2027.1",
            "dpo_email": "privacidade@viabiliza.africa",
            "k_anonymity_threshold": 5,
            "countries": DATA_PROTECTION_30_COUNTRIES,
        }
    ), 200


@privacy_bp.get("/me/privacy/overview")
@require_auth
def get_my_privacy_overview():
    """Resumo de privacidade, lei aplicável ao país do utilizador, consentimentos e pedidos DSAR."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    user = g.current_user
    cc = (request.args.get("country") or "AO").strip().upper()
    law = get_country_data_protection(cc)

    consents: list[dict[str, Any]] = []
    dsar_requests: list[dict[str, Any]] = []
    if sb is not None:
        try:
            consents = get_rows(
                sb.table("user_privacy_consents")
                .select(_CONSENT_COLS)
                .eq("user_id", str(user.id))
                .order("granted_at", desc=True)
                .execute()
            )
        except Exception:
            consents = []
        try:
            dsar_requests = get_rows(
                sb.table("privacy_dsar_requests")
                .select(_DSAR_COLS)
                .eq("user_id", str(user.id))
                .order("requested_at", desc=True)
                .limit(20)
                .execute()
            )
        except Exception:
            dsar_requests = []

    return jsonify(
        {
            "user_id": str(user.id),
            "email": user.email,
            "country_law": law,
            "policy_version": "2027.1",
            "dpo_email": "privacidade@viabiliza.africa",
            "consents": consents,
            "dsar_requests": dsar_requests,
        }
    ), 200


@privacy_bp.post("/me/privacy/consents")
@require_auth
def update_my_privacy_consent():
    """Regista ou revoga consentimento auditável (terms / privacy / marketing / erp_sync / statistical_k5)."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    user = g.current_user
    body = request.get_json(silent=True) or {}

    consent_type = str(body.get("consent_type") or "").strip().lower()
    if consent_type not in ("terms", "privacy", "marketing", "erp_sync", "statistical_k5"):
        return jsonify({"error": {"code": "validation_error", "message": "Tipo de consentimento inválido."}}), 400

    granted = bool(body.get("granted", False))
    cc = str(body.get("country_code") or "AO").strip().upper()[:4]
    ip_raw = request.headers.get("X-Forwarded-For", request.remote_addr or "")
    ip_hash = hashlib.sha256(ip_raw.encode("utf-8")).hexdigest()[:32]
    now_iso = datetime.now(timezone.utc).isoformat()

    row = {
        "user_id": str(user.id),
        "country_code": cc,
        "policy_version": "2027.1",
        "consent_type": consent_type,
        "granted": granted,
        "ip_hash": ip_hash,
        "granted_at": now_iso,
        "revoked_at": None if granted else now_iso,
    }
    if sb is not None:
        try:
            sb.table("user_privacy_consents").upsert(
                row, on_conflict="user_id,consent_type,policy_version"
            ).execute()
        except Exception:
            pass
    return jsonify({"consent": row}), 200


@privacy_bp.get("/me/privacy/export")
@require_auth
def export_my_personal_data():
    """Direito de Portabilidade (DSAR): exporta pacote JSON auditável dos dados do titular."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    user = g.current_user

    projects: list[dict[str, Any]] = []
    consents: list[dict[str, Any]] = []
    if sb is not None:
        try:
            projects = get_rows(
                sb.table("projects")
                .select("id,name,sector,country,currency,investment_amount,status,created_at")
                .eq("owner_id", str(user.id))
                .limit(500)
                .execute()
            )
        except Exception:
            projects = []
        try:
            consents = get_rows(
                sb.table("user_privacy_consents")
                .select(_CONSENT_COLS)
                .eq("user_id", str(user.id))
                .execute()
            )
        except Exception:
            consents = []

    export_doc = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "platform": "Viabiliza+Africa",
        "policy_version": "2027.1",
        "data_subject": {
            "id": str(user.id),
            "email": user.email,
            "full_name": getattr(user, "full_name", None),
            "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        },
        "projects_count": len(projects),
        "projects": projects,
        "consents": consents,
    }
    raw_json = json.dumps(export_doc, ensure_ascii=False, indent=2, default=str)
    sha256 = hashlib.sha256(raw_json.encode("utf-8")).hexdigest()

    if sb is not None:
        try:
            sb.table("privacy_dsar_requests").insert(
                {
                    "user_id": str(user.id),
                    "country_code": "AO",
                    "request_type": "export",
                    "status": "completed",
                    "audit_sha256": sha256,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
            ).execute()
        except Exception:
            pass

    return Response(
        raw_json.encode("utf-8"),
        mimetype="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="viabiliza_meus_dados_dsar.json"',
            "X-Audit-SHA256": sha256,
        },
    )


@privacy_bp.post("/me/privacy/delete-request")
@require_auth
def request_account_erasure():
    """Direito ao Esquecimento (DSAR): regista pedido formal de eliminação/anonimização."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    user = g.current_user
    body = request.get_json(silent=True) or {}

    cc = str(body.get("country_code") or "AO").strip().upper()[:4]
    reason = str(body.get("reason") or "Pedido do titular (DSAR)").strip()[:500]
    now_iso = datetime.now(timezone.utc).isoformat()
    audit_sha = hashlib.sha256(f"{user.id}:erasure:{now_iso}".encode("utf-8")).hexdigest()

    record = {
        "user_id": str(user.id),
        "country_code": cc,
        "request_type": "erasure",
        "status": "pending",
        "reason": reason,
        "audit_sha256": audit_sha,
        "requested_at": now_iso,
    }
    if sb is not None:
        try:
            sb.table("privacy_dsar_requests").insert(record).execute()
        except Exception:
            pass

    law = get_country_data_protection(cc)
    return jsonify(
        {
            "request": record,
            "legal_sla_days": law["dsar_days"],
            "applicable_law": law["law"],
            "message": f"Pedido de eliminação/anonimização registado (SLA legal: {law['dsar_days']} dias · {law['law']}).",
        }
    ), 201


# ── Frente 2: Previsão de Preços 2026–2030 sobre Série Histórica do Observatório ──


@privacy_bp.get("/prices/observatory/forecast")
@require_auth
def get_observatory_price_forecast():
    """Devolve Preço Corrente (Spot) + Série Histórica Real + Previsão 2026–2030 (P10/P50/P90 + MAPE)."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    country = (request.args.get("country") or "AO").strip().upper()
    normalized_key = (request.args.get("normalized_key") or "").strip()
    horizon_years = int(request.args.get("horizon_years") or 5)

    rows: list[dict[str, Any]] = []
    if sb is not None:
        try:
            q = (
                sb.table("price_canonical_aggregates")
                .select("country,category,normalized_key,base_unit,period_month,median_price_usd,median_price_local,quality_class")
                .eq("country", country)
                .order("period_month", desc=False)
                .limit(200)
            )
            if normalized_key:
                q = q.eq("normalized_key", normalized_key)
            rows = get_rows(q.execute())
        except Exception:
            rows = []

    if not normalized_key and rows:
        # Escolher automaticamente o indicador com maior profundidade histórica para o país
        counts: dict[str, int] = {}
        for r in rows:
            k = str(r.get("normalized_key") or "")
            if k:
                counts[k] = counts.get(k, 0) + 1
        if counts:
            normalized_key = max(counts, key=lambda k: counts[k])
            rows = [r for r in rows if r.get("normalized_key") == normalized_key]

    forecast = compute_price_series_forecast(rows, horizon_years=horizon_years, price_field="median_price_usd")
    return jsonify(
        {
            "country": country,
            "normalized_key": normalized_key or "wb_icp_reference",
            "base_unit": rows[-1].get("base_unit") if rows else "un",
            "category": rows[-1].get("category") if rows else "general",
            **forecast,
        }
    ), 200


@privacy_bp.post("/prices/observatory/forecast/freeze")
@require_auth
def freeze_observatory_forecast_vintage():
    """Congela um snapshot imutável (Forecast Vintage) em price_forecasts_cache (SQL 083) para auditar Previsto vs. Real."""
    container: Container = privacy_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    body = request.get_json(silent=True) or {}
    country = str(body.get("country") or "AO").strip().upper()
    normalized_key = str(body.get("normalized_key") or "").strip()
    horizon_years = max(1, min(10, int(body.get("horizon_years") or 5)))

    rows: list[dict[str, Any]] = []
    if sb is not None:
        q = (
            sb.table("price_canonical_aggregates")
            .select("country,category,normalized_key,base_unit,period_month,median_price_usd,median_price_local")
            .eq("country", country)
            .order("period_month", desc=False)
            .limit(200)
        )
        if normalized_key:
            q = q.eq("normalized_key", normalized_key)
        rows = get_rows(q.execute())

    if not normalized_key and rows:
        counts: dict[str, int] = {}
        for r in rows:
            k = str(r.get("normalized_key") or "")
            if k:
                counts[k] = counts.get(k, 0) + 1
        if counts:
            normalized_key = max(counts, key=lambda k: counts[k])
            rows = [r for r in rows if r.get("normalized_key") == normalized_key]

    fc = compute_price_series_forecast(rows, horizon_years=horizon_years)
    series = fc.get("forecast_series") or []
    if sb is not None and series:
        try:
            sb.table("price_forecasts_cache").upsert(
                {
                    "country": country,
                    "category": rows[-1].get("category") if rows else "general",
                    "normalized_key": normalized_key or "wb_icp_reference",
                    "base_unit": rows[-1].get("base_unit") if rows else "un",
                    "horizon_start": int(series[0]["year"]),
                    "horizon_end": int(series[-1]["year"]),
                    "model_name": fc.get("model_name") or "damped_holt_winters_v1",
                    "backtest_mape_pct": fc.get("backtest_mape_pct"),
                    "series_json": series,
                    "data_cutoff_date": datetime.now(timezone.utc).date().isoformat(),
                },
                on_conflict="country,normalized_key,base_unit,horizon_start,horizon_end",
            ).execute()
        except Exception:
            pass
    return jsonify({"frozen": True, "country": country, "normalized_key": normalized_key, **fc}), 201
