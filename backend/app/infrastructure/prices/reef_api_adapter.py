"""Conector ReefAPI (``api.reefapi.com``) — Agregador Multi-Fonte Pan-Africano & B2B Wholesale.

Contrato oficial ReefAPI:
    ``POST https://api.reefapi.com/{engine}/v1/{action}``
    Header: ``x-api-key: <REEF_API_KEY>``
    Envelope: ``{"ok": true|false, "data": {...}, "meta": {...}, "error": {...}}``

Motores suportados directamente para o ecossistema Viabiliza+Africa / VCI:
- ``jumia`` (NG, KE, EG, MA, CI, GH, UG, SN) — retail local em moeda local (40/pág., 1 crédito)
- ``takealot`` (ZA) — maior marketplace da África do Sul (ZAR, 36/pág., 1 crédito)
- ``shoprite`` / ``checkers`` (ZA) — retalho alimentar incl. preço/kg (ZAR, 1 crédito)
- ``jiji`` (NG, GH, KE, TZ, UG) — viaturas, imóveis, agricultura, equipamentos, serviços (2 créditos)
- ``alibaba`` (GLOBAL FOB) — preços grossistas B2B para alimentar o **VCI** (USD, 48/pág., 1 crédito)
"""

from __future__ import annotations

import os
import re
from typing import Any

import requests

from app.infrastructure.prices.pan_african_price_pipeline import normalize_and_validate_price_batch

REEF_ENGINE_COUNTRIES: dict[str, dict[str, str]] = {
    "jumia": {
        "EG": "EGP",
        "NG": "NGN",
        "KE": "KES",
        "MA": "MAD",
        "CI": "XOF",
        "GH": "GHS",
        "UG": "UGX",
        "SN": "XOF",
    },
    "takealot": {"ZA": "ZAR"},
    "shoprite": {"ZA": "ZAR"},
    "checkers": {"ZA": "ZAR"},
    "jiji": {"NG": "NGN", "GH": "GHS", "KE": "KES", "TZ": "TZS", "UG": "UGX"},
    "alibaba": {"GLOBAL": "USD", "CN": "USD", "AO": "USD", "NG": "USD", "ZA": "USD"},
}


def _extract_numeric_price(raw: Any) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw > 0 else None
    if isinstance(raw, dict):
        for k in ("amount", "value", "current", "min", "price", "sale", "low"):
            if raw.get(k) is not None:
                got = _extract_numeric_price(raw.get(k))
                if got is not None:
                    return got
        return None
    txt = str(raw).strip()
    m = re.search(r"(\d[\d,.\s]*)", txt)
    if not m:
        return None
    num_s = m.group(1).replace(" ", "").replace("\xa0", "")
    # Normaliza separadores milhares/decimais (ex.: "12,500.00" vs "12.500,00")
    if "," in num_s and "." in num_s:
        if num_s.rfind(",") > num_s.rfind("."):
            num_s = num_s.replace(".", "").replace(",", ".")
        else:
            num_s = num_s.replace(",", "")
    elif "," in num_s:
        parts = num_s.split(",")
        num_s = num_s.replace(",", ".") if len(parts[-1]) == 2 else num_s.replace(",", "")
    try:
        val = float(num_s)
        return val if val > 0 else None
    except ValueError:
        return None


def _extract_items_list(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    data = envelope.get("data") if isinstance(envelope.get("data"), dict) else envelope
    for key in ("products", "results", "items", "offers", "listings", "ads", "data"):
        cand = data.get(key)
        if isinstance(cand, list):
            return [x for x in cand if isinstance(x, dict)]
    return []


def get_reef_status() -> dict[str, Any]:
    key_set = bool((os.getenv("REEF_API_KEY") or "").strip())
    base = (os.getenv("REEF_API_BASE") or "https://api.reefapi.com").strip().rstrip("/")
    return {
        "provider": "reef_api",
        "configured": key_set,
        "base_url": base,
        "supported_engines": sorted(REEF_ENGINE_COUNTRIES.keys()),
    }


def fetch_reef_prices(
    *,
    engine: str = "jumia",
    action: str = "search",
    query: str,
    country: str = "NG",
    currency: str | None = None,
    max_items: int = 25,
    endpoint_path: str | None = None,
    timeout: float = 25.0,
) -> dict[str, Any]:
    """Consulta um motor oficial ReefAPI via ``POST /{engine}/v1/{action}`` e normaliza via VFTA."""
    api_key = (os.getenv("REEF_API_KEY") or "").strip()
    if not api_key:
        return {
            "ok": False,
            "configured": False,
            "provider": "reef_api",
            "error": "REEF_API_KEY não configurada.",
        }

    base = (os.getenv("REEF_API_BASE") or "https://api.reefapi.com").strip().rstrip("/")
    # Limpa caso o utilizador tenha configurado REEF_API_BASE com /v1 no fim
    if base.endswith("/v1"):
        base = base[:-3]

    eng = (engine or "jumia").strip().lower()
    act = (action or "search").strip().lower()
    cc_up = (country or "NG").strip().upper()
    cc_map = REEF_ENGINE_COUNTRIES.get(eng, {})
    ccy = (currency or cc_map.get(cc_up) or ("USD" if eng == "alibaba" else "USD")).strip().upper()

    url = f"{base}/{endpoint_path.strip().lstrip('/')}" if (endpoint_path and "/v1/" in endpoint_path) else f"{base}/{eng}/v1/{act}"
    body: dict[str, Any] = {"query": query}
    if eng in ("jumia", "jiji", "takealot"):
        eff_cc = cc_up.lower() if cc_up in cc_map else next(iter(cc_map.keys()), "ng").lower()
        body["country"] = eff_cc
        cc_up = eff_cc.upper()
        ccy = currency or cc_map.get(cc_up) or ccy

    resp = requests.post(
        url,
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        json=body,
        timeout=timeout,
        verify=True,
    )
    if resp.status_code >= 400:
        safe_detail = (resp.text or "")[:240]
        return {
            "ok": False,
            "configured": True,
            "provider": "reef_api",
            "engine": eng,
            "status": resp.status_code,
            "error": "reef_api_failed",
            "detail": safe_detail,
        }

    payload = resp.json() if resp.content else {}
    if isinstance(payload, dict) and payload.get("ok") is False:
        err_obj = payload.get("error") or {}
        return {
            "ok": False,
            "configured": True,
            "provider": "reef_api",
            "engine": eng,
            "status": resp.status_code,
            "error": str(err_obj.get("code") or "reef_api_error"),
            "detail": str(err_obj.get("message") or err_obj)[:240],
        }

    items = _extract_items_list(payload if isinstance(payload, dict) else {})
    mapped: list[dict[str, Any]] = []
    lim = max(1, min(int(max_items or 25), 50))
    for row in items[:lim]:
        title = row.get("title") or row.get("name") or row.get("product_name")
        px = (
            _extract_numeric_price(row.get("price"))
            or _extract_numeric_price(row.get("current_price"))
            or _extract_numeric_price(row.get("price_range"))
            or _extract_numeric_price(row.get("min_price"))
            or _extract_numeric_price(row.get("amount"))
        )
        row_ccy = str(row.get("currency") or ccy).strip().upper()
        if row_ccy and len(row_ccy) == 3:
            ccy = row_ccy
        cat_raw = row.get("category") or row.get("category_path") or query
        if isinstance(cat_raw, list):
            cat_raw = " > ".join(str(x) for x in cat_raw[:3])
        mapped.append(
            {
                "product_name": title,
                "price": px,
                "category": str(cat_raw)[:60],
                "url": row.get("url") or row.get("link") or row.get("product_url"),
            }
        )

    normalized = normalize_and_validate_price_batch(
        mapped,
        source_id="REEF_API_AGGREGATOR",
        country=cc_up if len(cc_up) == 2 else "GL",
        currency=ccy,
        quality_class="D6",
    )
    return {
        "ok": True,
        "configured": True,
        "provider": "reef_api",
        "engine": eng,
        "items_fetched": len(items),
        **normalized,
    }
