"""Conector Apify — Jumia Product Scraper (Actor ``E64Zgjyc8Kg23Dhf0``).

Documentação oficial Apify REST v2:
    ``POST https://api.apify.com/v2/actors/E64Zgjyc8Kg23Dhf0/run-sync-get-dataset-items``

Segurança & VFTA-DQ-001:
- Lê ``APIFY_API_TOKEN`` exclusivamente de variáveis de ambiente (fail-closed sem token).
- Normaliza todos os preços devolvidos via ``pan_african_price_pipeline`` com
  ``quality_class = "D6"`` (dado recolhido externamente ainda não auditado).
- Suporta os mercados Jumia africanos: ``AO, NG, KE, EG, GH, MA, SN, CI, UG``.
"""

from __future__ import annotations

import os
from typing import Any

import requests

from app.infrastructure.prices.pan_african_price_pipeline import normalize_and_validate_price_batch

DEFAULT_JUMIA_ACTOR_ID = "E64Zgjyc8Kg23Dhf0"

JUMIA_COUNTRY_DOMAINS: dict[str, tuple[str, str]] = {
    "NG": ("https://www.jumia.com.ng", "NGN"),
    "KE": ("https://www.jumia.co.ke", "KES"),
    "EG": ("https://www.jumia.com.eg", "EGP"),
    "GH": ("https://www.jumia.com.gh", "GHS"),
    "MA": ("https://www.jumia.ma", "MAD"),
    "SN": ("https://www.jumia.sn", "XOF"),
    "CI": ("https://www.jumia.ci", "XOF"),
    "UG": ("https://www.jumia.ug", "UGX"),
    "AO": ("https://www.jumia.ao", "AOA"),
}


def fetch_jumia_prices_via_apify(
    *,
    country: str,
    search_query: str,
    max_items: int = 25,
    actor_id: str | None = None,
    timeout: float = 90.0,
) -> dict[str, Any]:
    """Executa o Actor Jumia na Apify e normaliza para a base de preços VFTA."""
    token = (os.getenv("APIFY_API_TOKEN") or "").strip()
    if not token:
        return {
            "ok": False,
            "configured": False,
            "provider": "apify_jumia",
            "error": "APIFY_API_TOKEN não configurada.",
        }

    cc = (country or "NG").strip().upper()
    domain, ccy = JUMIA_COUNTRY_DOMAINS.get(cc, ("https://www.jumia.com.ng", "NGN"))
    aid = (actor_id or os.getenv("APIFY_JUMIA_ACTOR_ID") or DEFAULT_JUMIA_ACTOR_ID).strip()
    url = f"https://api.apify.com/v2/actors/{aid}/run-sync-get-dataset-items"

    resp = requests.post(
        url,
        params={"token": token, "format": "json", "timeout": int(min(timeout, 240))},
        json={
            "search": search_query,
            "domain": domain,
            "maxItems": max(1, min(int(max_items), 100)),
        },
        timeout=timeout,
        verify=True,
    )
    if resp.status_code >= 400:
        return {
            "ok": False,
            "configured": True,
            "provider": "apify_jumia",
            "status": resp.status_code,
            "error": "apify_actor_failed",
            "detail": (resp.text or "")[:240],
        }

    raw_rows = resp.json() if resp.content else []
    mapped = []
    for row in raw_rows if isinstance(raw_rows, list) else []:
        if not isinstance(row, dict):
            continue
        mapped.append(
            {
                "product_name": row.get("name") or row.get("title"),
                "price": row.get("price") or row.get("currentPrice"),
                "category": row.get("category") or search_query,
                "url": row.get("url") or row.get("link"),
            }
        )

    normalized = normalize_and_validate_price_batch(
        mapped,
        source_id="APIFY_JUMIA_SCRAPER",
        country=cc,
        currency=ccy,
        quality_class="D6",
    )
    return {"ok": True, "configured": True, "provider": "apify_jumia", **normalized}
