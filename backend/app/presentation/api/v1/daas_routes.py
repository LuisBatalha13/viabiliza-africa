"""Rotas REST do Portal Comercial de Dados via API (Viabiliza Data-as-a-Service · DaaS).

Regras de Governança:
- Chaves API geradas com prefixo `va_live_` e guardadas APENAS em hash SHA-256.
- Quotas mensais verificadas em cada pedido (429 Too Many Requests se excedida).
- Expõe EXCLUSIVAMENTE dados agregados (k >= 5), quartis normalizados, previsões próprias
  e índices proprietários (iVAB / DST) — NUNCA dados individuais de clientes.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from datetime import datetime, timezone
from functools import wraps
from typing import TYPE_CHECKING, Any
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.domain.services.gov_impact_aggregator import compute_government_impact_summary
from app.domain.services.price_forecast_engine import compute_price_series_forecast
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row
from app.presentation.decorators.rbac import require_auth

if TYPE_CHECKING:
    from app.di.container import Container

daas_bp = Blueprint("daas", __name__, url_prefix="/api/v1/daas")

DAAS_PLANS: list[dict[str, Any]] = [
    {
        "tier": "sandbox",
        "name": "Sandbox & Universidades",
        "price_aoa_month": 0,
        "monthly_quota": 500,
        "scopes": ["prices", "forecasts", "indices"],
        "sla": "Best-effort",
    },
    {
        "tier": "pro",
        "name": "Pro Analista & Consultora",
        "price_aoa_month": 150_000,
        "monthly_quota": 25_000,
        "scopes": ["prices", "forecasts", "indices"],
        "sla": "99,5% · Suporte Técnico",
    },
    {
        "tier": "institutional",
        "name": "Institucional · Bancos & DFIs",
        "price_aoa_month": None,
        "monthly_quota": 250_000,
        "scopes": ["prices", "forecasts", "indices", "impact"],
        "sla": "99,9% · DPA + Dedicado",
    },
    {
        "tier": "government",
        "name": "Governo, AIPEX & Estatística",
        "price_aoa_month": None,
        "monthly_quota": 500_000,
        "scopes": ["prices", "forecasts", "indices", "impact"],
        "sla": "99,9% · Boletins k ≥ 5 + DPA",
    },
]

_KEY_SAFE_COLS = (
    "id,owner_id,organization_name,label,key_prefix,tier,monthly_quota,"
    "requests_this_month,quota_month,allowed_scopes,is_active,last_used_at,created_at,revoked_at"
)


def hash_daas_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()


def generate_daas_api_key() -> tuple[str, str, str]:
    """Devolve (raw_key_exibida_1x, key_prefix, key_hash_sha256)."""
    raw = f"va_live_{secrets.token_hex(20)}"
    return raw, raw[:14], hash_daas_key(raw)


def _require_daas_api_key(required_scope: str):
    """Autentica header `X-API-Key`, verifica escopo e quota mensal, e regista uso."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            t0 = time.perf_counter()
            raw_key = (request.headers.get("X-API-Key") or "").strip()
            if not raw_key or not raw_key.startswith("va_live_"):
                return jsonify(
                    {
                        "error": {
                            "code": "api_key_required",
                            "message": "Envie uma chave válida no header X-API-Key (ex.: va_live_...). Crie a sua chave em /dados-api.",
                        }
                    }
                ), 401

            container: Container = daas_bp.container  # type: ignore[attr-defined]
            sb = getattr(container, "supabase_client", None)
            if sb is None:
                return jsonify({"error": {"code": "service_unavailable", "message": "DaaS indisponível."}}), 503

            khash = hash_daas_key(raw_key)
            row = get_single_row(
                sb.table("daas_api_keys")
                .select(f"{_KEY_SAFE_COLS},key_hash")
                .eq("key_hash", khash)
                .eq("is_active", True)
                .limit(1)
                .execute()
            )
            if not row:
                return jsonify({"error": {"code": "invalid_api_key", "message": "Chave API inválida ou revogada."}}), 401

            scopes = row.get("allowed_scopes") or []
            if required_scope not in scopes:
                return jsonify(
                    {
                        "error": {
                            "code": "scope_forbidden",
                            "message": f"O seu plano ({row.get('tier')}) não inclui acesso ao feed '{required_scope}'.",
                        }
                    }
                ), 403

            cur_month = datetime.now(timezone.utc).strftime("%Y-%m")
            used = int(row.get("requests_this_month") or 0) if row.get("quota_month") == cur_month else 0
            quota = int(row.get("monthly_quota") or 500)
            if used >= quota:
                return jsonify(
                    {
                        "error": {
                            "code": "quota_exceeded",
                            "message": f"Quota mensal atingida ({used}/{quota}). Faça upgrade em /dados-api.",
                        }
                    }
                ), 429

            g.daas_key = row
            resp = fn(*args, **kwargs)
            latency_ms = int((time.perf_counter() - t0) * 1000)

            try:
                sb.table("daas_api_keys").update(
                    {
                        "requests_this_month": used + 1,
                        "quota_month": cur_month,
                        "last_used_at": datetime.now(timezone.utc).isoformat(),
                    }
                ).eq("id", row["id"]).execute()
                sb.table("daas_usage_logs").insert(
                    {
                        "api_key_id": row["id"],
                        "endpoint": request.path,
                        "country_filter": (request.args.get("country") or "ALL").upper()[:6],
                        "status_code": 200,
                        "latency_ms": latency_ms,
                    }
                ).execute()
            except Exception:
                pass
            return resp

        return wrapper

    return decorator


# ── Catálogo Público DaaS ──


@daas_bp.get("/catalog")
def get_daas_public_catalog():
    """Catálogo público dos 4 feeds comerciais DaaS e tabela de planos."""
    return jsonify(
        {
            "platform": "Viabiliza+Africa Data-as-a-Service (DaaS)",
            "privacy_guarantee": "100% dados agregados (k >= 5) · Zero exposição individual · VFTA-DQ-001",
            "plans": DAAS_PLANS,
            "feeds": [
                {
                    "id": "prices",
                    "endpoint": "/api/v1/daas/prices/benchmarks",
                    "title": "Benchmarks de Preços Pan-Africanos (30 Países)",
                    "description": "Medianas normalizadas (USD e moeda local), P25–P75, contagem N e classe D1–D6.",
                },
                {
                    "id": "forecasts",
                    "endpoint": "/api/v1/daas/prices/forecasts",
                    "title": "Previsões de Preços 2026–2030 (P10 / P50 / P90)",
                    "description": "Preço corrente (spot) + projecção Holt-Winters amortecida com Backtest MAPE sem look-ahead.",
                },
                {
                    "id": "indices",
                    "endpoint": "/api/v1/daas/indices/markets",
                    "title": "Índices Proprietários iVAB & Mercados SADC",
                    "description": "iVAB-AO, iVAB-SADC, curva soberana de referência e indicadores macro.",
                },
                {
                    "id": "impact",
                    "endpoint": "/api/v1/daas/impact/macro",
                    "title": "Impacto Macro & Emprego (Governos · k ≥ 5)",
                    "description": "Empregos a gerar vs. gerados, CAPEX privado mobilizado e impostos por Província/Sector.",
                },
            ],
        }
    ), 200


# ── Gestão de Chaves API (Utilizador Autenticado) ──


@daas_bp.get("/keys")
@require_auth
def list_my_daas_keys():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return jsonify({"keys": []}), 200
    try:
        rows = get_rows(
            sb.table("daas_api_keys")
            .select(_KEY_SAFE_COLS)
            .eq("owner_id", str(g.current_user.id))
            .order("created_at", desc=True)
            .execute()
        )
    except Exception:
        rows = []
    return jsonify({"keys": rows}), 200


@daas_bp.post("/keys")
@require_auth
def create_my_daas_key():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return jsonify({"error": {"code": "service_unavailable", "message": "Base de dados indisponível."}}), 503

    body = request.get_json(silent=True) or {}
    org_name = str(body.get("organization_name") or g.current_user.full_name or g.current_user.email).strip()[:160]
    label = str(body.get("label") or "Chave DaaS Principal").strip()[:100]

    # Admin pode criar Institutional/Government; utilizadores normais arrancam em Sandbox (500 req/mês)
    is_admin = str(getattr(g.current_user.role, "value", g.current_user.role)).lower() == "admin"
    req_tier = str(body.get("tier") or "sandbox").strip().lower()
    tier = req_tier if (is_admin and req_tier in ("sandbox", "pro", "institutional", "government")) else "sandbox"
    plan_meta = next((p for p in DAAS_PLANS if p["tier"] == tier), DAAS_PLANS[0])

    raw_key, prefix, khash = generate_daas_api_key()
    inserted = get_single_row(
        sb.table("daas_api_keys")
        .insert(
            {
                "owner_id": str(g.current_user.id),
                "organization_name": org_name,
                "label": label,
                "key_prefix": prefix,
                "key_hash": khash,
                "tier": tier,
                "monthly_quota": plan_meta["monthly_quota"],
                "allowed_scopes": plan_meta["scopes"],
                "is_active": True,
            }
        )
        .execute()
    )
    if inserted:
        inserted.pop("key_hash", None)
    return jsonify(
        {
            "api_key": raw_key,
            "warning": "Guarde esta chave agora — por segurança, nunca mais será exibida em texto claro.",
            "key_meta": inserted,
        }
    ), 201


@daas_bp.delete("/keys/<uuid:key_id>")
@require_auth
def revoke_my_daas_key(key_id: UUID):
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is not None:
        sb.table("daas_api_keys").update(
            {"is_active": False, "revoked_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", str(key_id)).eq("owner_id", str(g.current_user.id)).execute()
    return jsonify({"revoked": True, "id": str(key_id)}), 200


# ── Os 4 Feeds Comerciais Protegidos por X-API-Key ──


@daas_bp.get("/prices/benchmarks")
@_require_daas_api_key("prices")
def daas_prices_benchmarks():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = container.supabase_client
    country = (request.args.get("country") or "AO").strip().upper()
    limit = max(1, min(200, int(request.args.get("limit") or 50)))
    rows = get_rows(
        sb.table("price_canonical_aggregates")
        .select("country,category,normalized_key,base_unit,period_month,n_obs,median_price_usd,median_price_local,p25_price_usd,p75_price_usd,quality_class")
        .eq("country", country)
        .order("period_month", desc=True)
        .limit(limit)
        .execute()
    )
    return jsonify({"country": country, "count": len(rows), "items": rows}), 200


@daas_bp.get("/prices/forecasts")
@_require_daas_api_key("forecasts")
def daas_prices_forecasts():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = container.supabase_client
    country = (request.args.get("country") or "AO").strip().upper()
    normalized_key = (request.args.get("normalized_key") or "").strip()
    horizon = max(1, min(10, int(request.args.get("horizon_years") or 5)))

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
        first_key = str(rows[0].get("normalized_key") or "")
        rows = [r for r in rows if r.get("normalized_key") == first_key]
        normalized_key = first_key

    fc = compute_price_series_forecast(rows, horizon_years=horizon)
    return jsonify({"country": country, "normalized_key": normalized_key, **fc}), 200


@daas_bp.get("/indices/markets")
@_require_daas_api_key("indices")
def daas_indices_markets():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = container.supabase_client
    yields_rows: list[dict[str, Any]] = []
    try:
        yields_rows = get_rows(
            sb.table("sovereign_yields")
            .select("country,tenor_label,yield_pct,currency,reference_date,source")
            .order("reference_date", desc=True)
            .limit(30)
            .execute()
        )
    except Exception:
        yields_rows = []
    return jsonify(
        {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "indices": ["iVAB-AO", "iVAB-SADC", "DST-001/2026"],
            "sovereign_yields": yields_rows,
        }
    ), 200


@daas_bp.get("/impact/macro")
@_require_daas_api_key("impact")
def daas_impact_macro():
    container: Container = daas_bp.container  # type: ignore[attr-defined]
    sb = container.supabase_client
    country = (request.args.get("country") or "ALL").strip().upper()
    projects = get_rows(
        sb.table("projects")
        .select("id,country,sector,status,currency,investment_amount,company_province,bankable_dossier,deleted_at")
        .is_("deleted_at", "null")
        .limit(5000)
        .execute()
    )
    return jsonify(compute_government_impact_summary(projects, country_filter=country)), 200
