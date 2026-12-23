"""Adaptador oficial opcional para Numbeo API (`/api/city_prices`).

Nota técnica e de conformidade:
- A API da Numbeo é comercial/paga e exige `NUMBEO_API_KEY`.
- Não realizamos scraping HTML não autorizado contra `numbeo.com`.
- Quando `NUMBEO_API_KEY` está presente, sincroniza itens sobreponíveis (combustível,
  salários médios e construção/m²) para a tabela de cache `external_numbeo_cache`.
"""

from __future__ import annotations

from datetime import datetime, timezone
import os
from typing import Any

import requests

NUMBEO_CITY_PRICES_URL = "https://www.numbeo.com/api/city_prices"

_COUNTRY_NAMES: dict[str, str] = {
    "AO": "Angola",
    "ZA": "South Africa",
    "MZ": "Mozambique",
    "NA": "Namibia",
    "BW": "Botswana",
    "ZM": "Zambia",
    "NG": "Nigeria",
    "CV": "Cape Verde",
}

# Mapeamento de itens padrão Numbeo -> product_code mestre em cost_products
_NUMBEO_TO_PRODUCT_CODE: list[tuple[str, str]] = [
    ("gasoline (1 liter)", "gasoleo_litro"),
    ("average monthly net salary (after tax)", "salario_operario_mes"),
    ("price per square meter to buy apartment outside of centre", "estrutura_metalica_m2"),
]


def sync_numbeo_city_prices(
    *,
    country_code: str,
    city: str,
    api_key: str | None = None,
    timeout: float = 8.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sincroniza preços Numbeo via API oficial quando `NUMBEO_API_KEY` estiver configurada."""
    key = (api_key or os.getenv("NUMBEO_API_KEY", "")).strip()
    cc = (country_code or "AO").upper().strip()
    city_clean = (city or "Luanda").strip()

    if not key:
        return [], {
            "configured": False,
            "provider": "Numbeo Official API",
            "synced_items": 0,
            "reason": "NUMBEO_API_KEY não configurada (requer chave comercial Numbeo); benchmarks usam modelo calibrado de cidade.",
        }

    country_name = _COUNTRY_NAMES.get(cc, cc)
    try:
        resp = requests.get(
            NUMBEO_CITY_PRICES_URL,
            params={"api_key": key, "query": f"{city_clean}, {country_name}"},
            timeout=timeout,
            allow_redirects=False,
        )
        if resp.status_code != 200:
            return [], {
                "configured": True,
                "provider": "Numbeo Official API",
                "synced_items": 0,
                "error": f"HTTP {resp.status_code}",
            }
        data = resp.json() or {}
        prices = data.get("prices") or []
        ccy = str(data.get("currency") or "USD").upper()
        now_iso = datetime.now(timezone.utc).isoformat()
        out: list[dict[str, Any]] = []
        for item in prices:
            item_name = str(item.get("item_name") or "").strip()
            low_name = item_name.lower()
            avg_px = item.get("average_price")
            if avg_px is None or float(avg_px) <= 0:
                continue
            for needle, p_code in _NUMBEO_TO_PRODUCT_CODE:
                if needle in low_name:
                    out.append(
                        {
                            "country_code": cc,
                            "city": city_clean,
                            "product_code": p_code,
                            "numbeo_item_name": item_name,
                            "price_local": round(float(avg_px), 4),
                            "currency": ccy,
                            "contributors": int(item.get("contributors") or 0),
                            "source_provider": "Numbeo Official API",
                            "synced_at": now_iso,
                        }
                    )
                    break
        return out, {
            "configured": True,
            "provider": "Numbeo Official API",
            "synced_items": len(out),
            "synced_at": now_iso,
        }
    except Exception as exc:
        return [], {
            "configured": True,
            "provider": "Numbeo Official API",
            "synced_items": 0,
            "error": f"{type(exc).__name__}: {exc}",
        }
