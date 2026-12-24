"""Serviço de Persistência do Observatório de Preços Pan-Africano (SQL 079) e Estado de Integrações."""

from __future__ import annotations

import os
import statistics
from datetime import datetime, timezone
from typing import Any

from app.application.services.source_sla_monitor import (
    dispatch_trello_sla_alert,
    evaluate_source_slas,
)

_RAW_COLUMNS = (
    "observation_hash",
    "source_id",
    "source_url",
    "country",
    "category",
    "raw_name",
    "normalized_key",
    "observation_date",
    "ingestion_timestamp",
    "currency",
    "raw_price",
    "base_unit",
    "pack_qty_base",
    "unit_price_local",
    "unit_price_usd",
    "quality_class",
    "validation_status",
    "quarantine_reason",
)


def _has_env(name: str) -> bool:
    return bool((os.getenv(name) or "").strip())


def get_integrations_status() -> dict[str, Any]:
    """Devolve apenas booleanos de configuração das APIs externas (NUNCA valores secretos)."""
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "integrations": {
            "contabiliza": _has_env("CONTABILIZA_API_KEY") and _has_env("CONTABILIZA_WEBHOOK_SECRET"),
            "apify_jumia": _has_env("APIFY_API_TOKEN"),
            "reef_api": _has_env("REEF_API_KEY"),
            "trello_alerts": _has_env("TRELLO_API_KEY") and _has_env("TRELLO_API_TOKEN") and _has_env("TRELLO_ALERT_LIST_ID"),
            "google_maps": _has_env("GOOGLE_MAPS_API_KEY"),
            "numbeo": _has_env("NUMBEO_API_KEY"),
            "stripe": _has_env("STRIPE_SECRET_KEY"),
            "paystack": _has_env("PAYSTACK_SECRET_KEY"),
            "flutterwave": _has_env("FLUTTERWAVE_SECRET_KEY"),
            "mpesa": _has_env("MPESA_CONSUMER_KEY") and _has_env("MPESA_CONSUMER_SECRET"),
            "cron_secret": _has_env("CRON_SECRET"),
        },
    }


def persist_price_batch_to_observatory(sb_client: Any, batch_result: dict[str, Any]) -> dict[str, Any]:
    """Persiste observações (append-only, dedup via ``observation_hash``) e actualiza agregados mensais."""
    rows_in = list(batch_result.get("canonical") or []) + list(batch_result.get("quarantined") or [])
    if not rows_in or sb_client is None:
        return {"inserted_raw": 0, "canonical_upserted": 0}

    payload = [{k: r.get(k) for k in _RAW_COLUMNS} for r in rows_in]
    # Append-only: nunca actualiza nem apaga linhas existentes (trigger SQL 079)
    sb_client.table("price_observations_raw").upsert(
        payload,
        on_conflict="observation_hash",
        ignore_duplicates=True,
    ).execute()

    # Recalcula agregados canónicos apenas sobre linhas validadas do lote
    grouped: dict[tuple[str, str, str, str, str, str, str], list[dict[str, Any]]] = {}
    for r in batch_result.get("canonical") or []:
        month_start = f"{str(r.get('observation_date') or '')[:7]}-01"
        if len(month_start) != 10:
            continue
        key = (
            str(r["country"]),
            str(r["category"]),
            str(r["normalized_key"]),
            str(r["base_unit"]),
            month_start,
            str(r["currency"]),
            str(r["quality_class"]),
        )
        grouped.setdefault(key, []).append(r)

    agg_rows: list[dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for (cc, cat, norm_key, base_u, period_m, ccy, q_cls), grp in grouped.items():
        usd_vals = sorted(float(x["unit_price_usd"]) for x in grp)
        loc_vals = sorted(float(x["unit_price_local"]) for x in grp)
        n = len(usd_vals)
        p25 = statistics.quantiles(usd_vals, n=4)[0] if n >= 4 else usd_vals[0]
        p75 = statistics.quantiles(usd_vals, n=4)[2] if n >= 4 else usd_vals[-1]
        # Regra APD/VFTA: k >= 5 para fontes reconciliadas de parceiros (D3)
        suppressed = q_cls == "D3" and n < 5
        agg_rows.append(
            {
                "country": cc,
                "category": cat,
                "normalized_key": norm_key,
                "base_unit": base_u,
                "period_month": period_m,
                "n_obs": n,
                "median_price_usd": round(statistics.median(usd_vals), 6),
                "p25_price_usd": round(p25, 6),
                "p75_price_usd": round(p75, 6),
                "median_price_local": round(statistics.median(loc_vals), 6),
                "currency": ccy,
                "quality_class": q_cls,
                "suppressed_k5": suppressed,
                "updated_at": now_iso,
            }
        )

    if agg_rows:
        sb_client.table("price_canonical_aggregates").upsert(
            agg_rows,
            on_conflict="country,category,normalized_key,base_unit,period_month,quality_class",
        ).execute()

    return {"inserted_raw": len(payload), "canonical_upserted": len(agg_rows)}


def run_source_sla_check(sb_client: Any, *, send_trello: bool = True) -> dict[str, Any]:
    """Lê ``data_sources`` e avalia SLAs; envia cartão no Trello apenas se configurado."""
    if sb_client is None:
        return {"ok": False, "error": "supabase_client_unavailable"}
    res = (
        sb_client.table("data_sources")
        .select("source_id,source_name,last_successful_sync,failure_sla_hours")
        .execute()
    )
    report = evaluate_source_slas(res.data or [])
    trello_out = dispatch_trello_sla_alert(report) if (send_trello and report["breached_count"] > 0) else {"sent": False, "reason": "no_breaches_or_disabled"}
    return {"ok": True, **report, "trello_alert": trello_out}
