"""Conector ReefAPI (``reefapi.com``) — Agregador Multi-Fonte de Preços Retail & Mercado.

Segurança & VFTA-DQ-001:
- Lê ``REEF_API_KEY`` e ``REEF_API_BASE`` apenas de variáveis de ambiente (fail-closed).
- Nunca expõe chaves nem fabrica dados quando não configurado.
- Passa todos os registos pelo ``pan_african_price_pipeline`` (``quality_class = "D6"``).
"""

from __future__ import annotations

import os
from typing import Any

import requests

from app.infrastructure.prices.pan_african_price_pipeline import normalize_and_validate_price_batch


def get_reef_status() -> dict[str, Any]:
    key_set = bool((os.getenv("REEF_API_KEY") or "").strip())
    base = (os.getenv("REEF_API_BASE") or "https://api.reefapi.com/v1").strip().rstrip("/")
    return {
        "provider": "reef_api",
        "configured": key_set,
        "base_url": base,
    }


def fetch_reef_prices(
    *,
    endpoint_path: str,
    query: str,
    country: str = "AO",
    currency: str = "USD",
    timeout: float = 20.0,
) -> dict[str, Any]:
    """Consulta um endpoint ReefAPI configurado e normaliza via pipeline VFTA."""
    api_key = (os.getenv("REEF_API_KEY") or "").strip()
    if not api_key:
        return {
            "ok": False,
            "configured": False,
            "provider": "reef_api",
            "error": "REEF_API_KEY não configurada.",
        }

    base = (os.getenv("REEF_API_BASE") or "https://api.reefapi.com/v1").strip().rstrip("/")
    clean_path = "/" + endpoint_path.strip().lstrip("/")
    resp = requests.get(
        f"{base}{clean_path}",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        params={"q": query, "country": (country or "AO").upper()},
        timeout=timeout,
        verify=True,
    )
    if resp.status_code >= 400:
        return {
            "ok": False,
            "configured": True,
            "provider": "reef_api",
            "status": resp.status_code,
            "error": "reef_api_failed",
        }

    payload = resp.json() if resp.content else {}
    items = payload.get("items") or payload.get("results") or payload.get("data") or []
    mapped = []
    for row in items if isinstance(items, list) else []:
        if not isinstance(row, dict):
            continue
        mapped.append(
            {
                "product_name": row.get("title") or row.get("name") or row.get("product_name"),
                "price": row.get("price") or row.get("amount"),
                "category": row.get("category") or query,
                "url": row.get("url") or row.get("link"),
            }
        )

    normalized = normalize_and_validate_price_batch(
        mapped,
        source_id=f"REEF_API_{country.upper()}",
        country=country,
        currency=currency,
        quality_class="D6",
    )
    return {"ok": True, "configured": True, "provider": "reef_api", **normalized}
