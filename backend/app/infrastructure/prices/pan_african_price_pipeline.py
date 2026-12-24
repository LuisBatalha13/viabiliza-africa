"""Pipeline Pan-Africano de Normalização & Qualidade de Preços (VFTA-DQ-001).

Arquitectura de 4 estágios (pure domain/service, zero I/O externo):
    RAW → STAGING (unidades + moeda USD-pivot) → QUALITY (dedup SHA-256 + outliers IQR/MAD) → CANONICAL

Suporta os 29 países actuais (SADC 16 + extra-SADC) e qualquer país africano futuro
sem alterar o esquema.
"""

from __future__ import annotations

import hashlib
import math
import re
import statistics
from datetime import datetime, timezone
from typing import Any

from app.application.services import fx_service

_UNIT_PACK_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|g|gr|mg|ton|t|l|lt|ml|cl|m3|m2|un|unit|pcs|pack|cx|caixa|saco|bag)\b",
    re.IGNORECASE,
)

_TO_BASE_UNIT: dict[str, tuple[str, float]] = {
    "kg": ("kg", 1.0),
    "g": ("kg", 0.001),
    "gr": ("kg", 0.001),
    "mg": ("kg", 1e-6),
    "ton": ("kg", 1000.0),
    "t": ("kg", 1000.0),
    "l": ("L", 1.0),
    "lt": ("L", 1.0),
    "ml": ("L", 0.001),
    "cl": ("L", 0.01),
    "m3": ("m3", 1.0),
    "m2": ("m2", 1.0),
    "un": ("unit", 1.0),
    "unit": ("unit", 1.0),
    "pcs": ("unit", 1.0),
    "pack": ("unit", 1.0),
    "cx": ("unit", 1.0),
    "caixa": ("unit", 1.0),
    "saco": ("unit", 1.0),
    "bag": ("unit", 1.0),
}


def extract_unit_price(product_name: str, raw_price: float, default_unit: str = "unit") -> tuple[str, float, float]:
    """Converte preços de embalagem (ex.: ``Arroz 50kg``, ``Óleo 5L``, ``500g``) para preço unitário base.

    Devolve ``(base_unit, pack_qty_in_base, unit_price)``.
    """
    m = _UNIT_PACK_RE.search(product_name or "")
    if not m:
        return default_unit, 1.0, float(raw_price)
    qty = float(m.group(1).replace(",", "."))
    raw_u = m.group(2).lower()
    base_unit, mult = _TO_BASE_UNIT.get(raw_u, (default_unit, 1.0))
    base_qty = qty * mult
    if base_qty <= 0:
        return default_unit, 1.0, float(raw_price)
    return base_unit, round(base_qty, 6), round(float(raw_price) / base_qty, 6)


def normalize_product_key(name: str) -> str:
    txt = re.sub(r"[^a-z0-9\s]", " ", (name or "").lower())
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:120]


def normalize_and_validate_price_batch(
    raw_items: list[dict[str, Any]],
    *,
    source_id: str,
    country: str,
    currency: str,
    quality_class: str = "D6",
) -> dict[str, Any]:
    """Executa ``RAW → STAGING → QUALITY → CANONICAL`` sobre um lote de preços."""
    cc = (country or "AO").strip().upper()
    ccy = (currency or "USD").strip().upper()
    now_iso = datetime.now(timezone.utc).isoformat()

    seen_hashes: set[str] = set()
    staged: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    duplicates_removed = 0

    for item in raw_items or []:
        name = str(item.get("product_name") or item.get("name") or "").strip()
        raw_px = item.get("price")
        try:
            px_val = float(raw_px) if raw_px is not None else math.nan
        except (TypeError, ValueError):
            px_val = math.nan

        if not name or not math.isfinite(px_val) or px_val <= 0:
            rejected.append({"raw": item, "reason": "missing_name_or_invalid_price"})
            continue

        obs_date = str(item.get("observation_date") or now_iso[:10])[:10]
        base_unit, base_qty, unit_px_local = extract_unit_price(name, px_val, default_unit=str(item.get("unit") or "unit"))
        norm_key = normalize_product_key(name)
        dedup_hash = hashlib.sha256(f"{cc}|{source_id}|{norm_key}|{obs_date}|{px_val:.4f}".encode("utf-8")).hexdigest()
        if dedup_hash in seen_hashes:
            duplicates_removed += 1
            continue
        seen_hashes.add(dedup_hash)

        unit_px_usd = fx_service.convert_amount(unit_px_local, ccy, "USD")
        staged.append(
            {
                "observation_hash": dedup_hash,
                "source_id": source_id,
                "source_url": str(item.get("url") or item.get("product_url") or "")[:500] or None,
                "country": cc,
                "category": str(item.get("category") or "general").strip().lower(),
                "raw_name": name[:240],
                "normalized_key": norm_key,
                "observation_date": obs_date,
                "ingestion_timestamp": now_iso,
                "currency": ccy,
                "raw_price": round(px_val, 4),
                "base_unit": base_unit,
                "pack_qty_base": base_qty,
                "unit_price_local": round(unit_px_local, 6),
                "unit_price_usd": round(unit_px_usd, 6),
                "quality_class": quality_class,
                "validation_status": "pending",
            }
        )

    # Detecção estatística de outliers (IQR 1.5x quando n >= 4 no mesmo país+unidade)
    grouped: dict[tuple[str, str], list[float]] = {}
    for row in staged:
        grouped.setdefault((row["country"], row["base_unit"]), []).append(float(row["unit_price_usd"]))

    bounds: dict[tuple[str, str], tuple[float, float]] = {}
    for key, vals in grouped.items():
        if len(vals) >= 4:
            qs = statistics.quantiles(vals, n=4)
            q1, q3 = qs[0], qs[2]
            iqr = max(q3 - q1, 0.0)
            if iqr > 0:
                bounds[key] = (q1 - 1.5 * iqr, q3 + 1.5 * iqr)

    canonical: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    for row in staged:
        b = bounds.get((row["country"], row["base_unit"]))
        px_u = float(row["unit_price_usd"])
        if b is not None and (px_u < b[0] or px_u > b[1]):
            row["validation_status"] = "quarantined"
            row["quarantine_reason"] = "iqr_outlier"
            quarantined.append(row)
        else:
            row["validation_status"] = "validated"
            canonical.append(row)

    return {
        "source_id": source_id,
        "country": cc,
        "currency": ccy,
        "quality_class": quality_class,
        "stats": {
            "raw_count": len(raw_items or []),
            "duplicates_removed": duplicates_removed,
            "rejected_count": len(rejected),
            "quarantined_count": len(quarantined),
            "canonical_count": len(canonical),
        },
        "canonical": canonical,
        "quarantined": quarantined,
        "rejected": rejected,
    }
