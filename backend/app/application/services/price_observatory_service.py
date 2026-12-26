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
    "price_type",
    "evidence_level",
    "hs_code",
    "macro_sector",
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


_KNOWN_SOURCES: dict[str, dict[str, Any]] = {
    "WORLD_BANK_ICP_D1": {
        "source_id": "WORLD_BANK_ICP_D1",
        "source_name": "World Bank — Official ICP & Macro Benchmarks (D1)",
        "country": "AFR",
        "source_type": "official_international",
        "collection_method": "rest_api",
        "update_frequency": "WEEKLY",
        "licence_status": "verified",
        "redistribution_allowed": True,
        "validation_status": "validated",
        "failure_sla_hours": 336,
    },
    "BULK_EXCEL_CSV_IMPORT": {
        "source_id": "BULK_EXCEL_CSV_IMPORT",
        "source_name": "Viabiliza — Bulk Excel/CSV Field & Partner Import",
        "country": "AFR",
        "source_type": "partner_survey",
        "collection_method": "excel_csv_upload",
        "update_frequency": "ADHOC",
        "licence_status": "internal",
        "redistribution_allowed": False,
        "validation_status": "validated",
        "failure_sla_hours": 720,
    },
    "VCI_ACTUAL_SETTLEMENT": {
        "source_id": "VCI_ACTUAL_SETTLEMENT",
        "source_name": "Viabiliza Customs Intelligence — Actual Landed Cost (VCI-10)",
        "country": "AFR",
        "source_type": "verified_customs_settlement",
        "collection_method": "vci_actual_verification",
        "update_frequency": "ADHOC",
        "licence_status": "internal",
        "redistribution_allowed": False,
        "validation_status": "validated",
        "failure_sla_hours": 720,
    },
}


def persist_price_batch_to_observatory(sb_client: Any, batch_result: dict[str, Any]) -> dict[str, Any]:
    """Persiste observações (append-only, dedup via ``observation_hash``) e actualiza agregados mensais."""
    rows_in = list(batch_result.get("canonical") or []) + list(batch_result.get("quarantined") or [])
    if not rows_in or sb_client is None:
        return {"inserted_raw": 0, "canonical_upserted": 0}

    # Garantir que source_id existe em data_sources (FK NOT NULL em SQL 079)
    needed_sources = {
        str(r.get("source_id") or "").strip()
        for r in rows_in
        if str(r.get("source_id") or "").strip() in _KNOWN_SOURCES
    }
    if needed_sources:
        sb_client.table("data_sources").upsert(
            [_KNOWN_SOURCES[s] for s in sorted(needed_sources)],
            on_conflict="source_id",
            ignore_duplicates=True,
        ).execute()

    payload = [
        {
            **{k: r.get(k) for k in _RAW_COLUMNS},
            "price_type": str(r.get("price_type") or "market_observed"),
            "evidence_level": str(r.get("evidence_level") or "E0"),
        }
        for r in rows_in
    ]
    # Append-only em chunks de 250 linhas: nunca actualiza nem apaga linhas existentes (trigger SQL 079)
    _CHUNK = 250
    for start in range(0, len(payload), _CHUNK):
        sb_client.table("price_observations_raw").upsert(
            payload[start : start + _CHUNK],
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
    # Para lotes massivos (>40 grupos, ex.: sync World Bank 24 séries x 29 países x 5 anos),
    # agrega em memória sem disparar N+1 queries HTTP que causariam timeout em serverless.
    use_cumulative_db_query = len(grouped) <= 40
    for (cc, cat, norm_key, base_u, period_m, ccy, q_cls), grp in grouped.items():
        month_prefix = period_m[:7]
        combined_rows = list(grp)
        if use_cumulative_db_query:
            try:
                existing_res = (
                    sb_client.table("price_observations_raw")
                    .select("unit_price_usd,unit_price_local,observation_date")
                    .eq("country", cc)
                    .eq("category", cat)
                    .eq("normalized_key", norm_key)
                    .eq("base_unit", base_u)
                    .eq("quality_class", q_cls)
                    .eq("validation_status", "validated")
                    .gte("observation_date", period_m)
                    .limit(500)
                    .execute()
                )
                month_rows = [
                    r
                    for r in (existing_res.data or [])
                    if str(r.get("observation_date") or "").startswith(month_prefix)
                    and r.get("unit_price_usd") is not None
                    and r.get("unit_price_local") is not None
                ]
                if len(month_rows) >= len(grp):
                    combined_rows = month_rows
            except Exception:
                combined_rows = list(grp)

        usd_vals = sorted(float(x["unit_price_usd"]) for x in combined_rows)
        loc_vals = sorted(float(x["unit_price_local"]) for x in combined_rows)
        n = len(usd_vals)
        p25 = statistics.quantiles(usd_vals, n=4, method="inclusive")[0] if n >= 4 else usd_vals[0]
        p75 = statistics.quantiles(usd_vals, n=4, method="inclusive")[2] if n >= 4 else usd_vals[-1]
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
        for start in range(0, len(agg_rows), _CHUNK):
            sb_client.table("price_canonical_aggregates").upsert(
                agg_rows[start : start + _CHUNK],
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


def get_price_observatory_overview(
    sb_client: Any,
    *,
    country: str | None = None,
    status: str | None = None,
    source_id: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Resumo administrativo do Observatório de Preços Pan-Africano (SQL 079)."""
    from app.infrastructure.prices.apify_jumia_adapter import JUMIA_COUNTRY_DOMAINS

    lim = max(1, min(int(limit or 50), 100))
    if sb_client is None:
        return {
            "available": False,
            "error": "supabase_client_unavailable",
            "integrations": get_integrations_status()["integrations"],
            "supported_apify_countries": sorted(JUMIA_COUNTRY_DOMAINS.keys()),
        }

    raw_q = sb_client.table("price_observations_raw").select(",".join(_RAW_COLUMNS))
    agg_q = sb_client.table("price_canonical_aggregates").select(
        "country,category,normalized_key,base_unit,period_month,n_obs,median_price_usd,"
        "p25_price_usd,p75_price_usd,median_price_local,currency,quality_class,suppressed_k5,updated_at"
    )
    if country and country.strip().upper() != "ALL":
        cc = country.strip().upper()
        raw_q = raw_q.eq("country", cc)
        agg_q = agg_q.eq("country", cc)
    if status and status.strip().lower() != "all":
        raw_q = raw_q.eq("validation_status", status.strip().lower())
    if source_id and source_id.strip().upper() != "ALL":
        raw_q = raw_q.eq("source_id", source_id.strip().upper())

    raw_res = raw_q.order("ingestion_timestamp", desc=True).limit(lim).execute()
    agg_res = agg_q.order("updated_at", desc=True).limit(lim).execute()
    raw_rows = raw_res.data or []
    agg_rows = agg_res.data or []

    def _safe_count(tbl: str, col: str | None = None, val: str | None = None) -> int:
        try:
            q = sb_client.table(tbl).select("id", count="exact")
            if col and val:
                q = q.eq(col, val)
            return int(q.limit(1).execute().count or 0)
        except Exception:
            return 0

    return {
        "available": True,
        "summary": {
            "raw_total": _safe_count("price_observations_raw"),
            "validated_total": _safe_count("price_observations_raw", "validation_status", "validated"),
            "quarantined_total": _safe_count("price_observations_raw", "validation_status", "quarantined"),
            "canonical_aggregates_total": _safe_count("price_canonical_aggregates"),
        },
        "raw_observations": raw_rows,
        "canonical_aggregates": agg_rows,
        "integrations": get_integrations_status()["integrations"],
        "supported_apify_countries": sorted(JUMIA_COUNTRY_DOMAINS.keys()),
    }


def collect_prices_for_observatory(
    sb_client: Any,
    *,
    provider: str,
    country: str,
    query: str,
    max_items: int = 15,
    endpoint_path: str = "",
    engine: str = "jumia",
) -> dict[str, Any]:
    """Dispara recolha manual (Apify Jumia ou ReefAPI) e persiste no SQL 079 com diagnóstico."""
    from app.infrastructure.prices.apify_jumia_adapter import (
        JUMIA_COUNTRY_DOMAINS,
        fetch_jumia_prices_via_apify,
    )
    from app.infrastructure.prices.reef_api_adapter import fetch_reef_prices

    prov = (provider or "reef_api").strip().lower()
    cc = (country or "NG").strip().upper()
    q = (query or "").strip()[:100]
    if not q:
        return {"ok": False, "error": "Indique um termo de pesquisa (ex.: rice 5kg, cement)."}

    if prov == "apify_jumia":
        if cc not in JUMIA_COUNTRY_DOMAINS:
            return {
                "ok": False,
                "provider": prov,
                "error": f"País '{cc}' não suportado pela Jumia. Use: {', '.join(sorted(JUMIA_COUNTRY_DOMAINS))}.",
            }
        batch = fetch_jumia_prices_via_apify(
            country=cc,
            search_query=q,
            max_items=max(1, min(int(max_items or 15), 50)),
            timeout=50.0,
        )
    elif prov == "reef_api":
        batch = fetch_reef_prices(
            engine=(engine or "jumia").strip().lower(),
            query=q,
            country=cc,
            max_items=max(1, min(int(max_items or 25), 50)),
            endpoint_path=endpoint_path or None,
            timeout=30.0,
        )
    else:
        return {"ok": False, "error": f"Provider inválido: {prov}"}

    if not batch.get("ok"):
        return {
            "ok": False,
            "provider": prov,
            "configured": bool(batch.get("configured", False)),
            "status": batch.get("status"),
            "error": batch.get("error") or "collection_failed",
            "detail": batch.get("detail"),
        }

    persisted = persist_price_batch_to_observatory(sb_client, batch)
    if sb_client is not None and persisted.get("inserted_raw", 0) > 0:
        sid = "APIFY_JUMIA_SCRAPER" if prov == "apify_jumia" else "REEF_API_AGGREGATOR"
        try:
            sb_client.table("data_sources").update(
                {
                    "last_successful_sync": datetime.now(timezone.utc).isoformat(),
                    "validation_status": "active",
                }
            ).eq("source_id", sid).execute()
        except Exception:
            pass

    return {
        "ok": True,
        "provider": prov,
        "country": cc,
        "query": q,
        "stats": batch.get("stats", {}),
        **persisted,
    }


def run_price_basket_batch(
    sb_client: Any,
    *,
    macro_sector: str | None = None,
    engine: str | None = None,
    country: str | None = None,
    max_queries: int = 4,
    offset: int = 0,
    max_items_per_query: int = 20,
) -> dict[str, Any]:
    """Executa recolha em lote controlada via ReefAPI com tags HS + macro_sector (SQL 080)."""
    from app.domain.catalog.price_collection_basket import filter_price_basket
    from app.infrastructure.prices.reef_api_adapter import fetch_reef_prices

    pool = filter_price_basket(macro_sector=macro_sector, engine=engine, country=country)
    if not pool:
        return {"ok": False, "error": "Nenhuma query na cesta corresponde aos filtros."}

    off = max(0, int(offset or 0))
    lim_q = max(1, min(int(max_queries or 4), 8))
    selected = pool[off : off + lim_q]
    if not selected:
        return {"ok": False, "error": f"Offset {off} fora da lista filtrada ({len(pool)} queries)."}

    per_query: list[dict[str, Any]] = []
    tot_raw = 0
    tot_inserted = 0
    tot_quar = 0
    tot_canon = 0
    tot_credits = 0

    for item in selected:
        batch = fetch_reef_prices(
            engine=item["engine"],
            query=item["query"],
            country=item["country"],
            max_items=max(1, min(int(max_items_per_query or 20), 40)),
            timeout=25.0,
        )
        if not batch.get("ok"):
            per_query.append(
                {
                    **item,
                    "ok": False,
                    "error": batch.get("error"),
                    "detail": batch.get("detail"),
                }
            )
            continue

        # Enriquecer cada linha com taxonomia SQL 080 (macro_sector, hs_code, price_type, evidence_level)
        for bucket in ("canonical", "quarantined"):
            for r in batch.get(bucket) or []:
                r["macro_sector"] = item["macro_sector"]
                r["hs_code"] = item["hs_code"]
                r["category"] = item["category"]
                r["price_type"] = item["price_type"]
                r["evidence_level"] = "E0"

        persisted = persist_price_batch_to_observatory(sb_client, batch)
        st = batch.get("stats", {})
        tot_raw += int(st.get("raw_count") or 0)
        tot_inserted += int(persisted.get("inserted_raw") or 0)
        tot_quar += int(st.get("quarantined_count") or 0)
        tot_canon += int(persisted.get("canonical_upserted") or 0)
        tot_credits += int(item.get("credits_est") or 1)
        per_query.append(
            {
                **item,
                "ok": True,
                "raw_count": int(st.get("raw_count") or 0),
                "inserted_raw": int(persisted.get("inserted_raw") or 0),
                "quarantined_count": int(st.get("quarantined_count") or 0),
                "canonical_upserted": int(persisted.get("canonical_upserted") or 0),
            }
        )

    if sb_client is not None and tot_inserted > 0:
        try:
            sb_client.table("data_sources").update(
                {
                    "last_successful_sync": datetime.now(timezone.utc).isoformat(),
                    "validation_status": "active",
                }
            ).eq("source_id", "REEF_API_AGGREGATOR").execute()
        except Exception:
            pass

    return {
        "ok": True,
        "pool_total": len(pool),
        "offset": off,
        "queries_run": len(selected),
        "next_offset": off + len(selected) if (off + len(selected)) < len(pool) else None,
        "credits_est_used": tot_credits,
        "totals": {
            "raw_total": tot_raw,
            "inserted_raw": tot_inserted,
            "quarantined_total": tot_quar,
            "canonical_upserted": tot_canon,
        },
        "per_query": per_query,
    }
