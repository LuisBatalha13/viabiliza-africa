"""Taxas de câmbio pan-africanas e internacionais centralizadas via pivot USD.

Combina catálogo base determinístico (`UNITS_PER_USD`) com cache em memória alimentada
pela tabela `public.fx_rates` no Supabase e sincronização ao vivo sob pedido.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
import threading
import time
from typing import Any
import urllib.request

from app.domain.enums.currency import Currency

SUPPORTED_CURRENCIES: frozenset[str] = frozenset(Currency.values())
DEFAULT_CURRENCY = "AOA"
LIVE_FX_FEED_URL = "https://open.er-api.com/v6/latest/USD"

# Unidades de cada moeda por 1 USD (fallback offline determinístico)
UNITS_PER_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "AOA": 915.0,
    "ZAR": 18.2,
    "NGN": 1580.0,
    "KES": 129.0,
    "GHS": 15.8,
    "MZN": 63.9,
    "TZS": 2680.0,
    "XOF": 603.5,
    "XAF": 603.5,
    "EGP": 49.5,
    "MAD": 9.9,
    "ETB": 120.0,
    "BWP": 13.6,
    "NAD": 18.2,
    "RWF": 1360.0,
    "UGX": 3690.0,
    "ZMW": 26.8,
    "CDF": 2840.0,
    "ZWG": 25.6,
    "MGA": 4560.0,
    "MWK": 1735.0,
    "MUR": 46.2,
    "SZL": 18.2,
    "LSL": 18.2,
    "SCR": 13.7,
    "KMF": 452.5,
    "CVE": 101.4,
}

# Compatibilidade com leituras diretas de FX_RATES existentes
FX_RATES: dict[tuple[str, str], float] = {
    ("AOA", "USD"): 1.0 / UNITS_PER_USD["AOA"],
    ("AOA", "EUR"): UNITS_PER_USD["EUR"] / UNITS_PER_USD["AOA"],
    ("USD", "AOA"): UNITS_PER_USD["AOA"],
    ("EUR", "AOA"): UNITS_PER_USD["AOA"] / UNITS_PER_USD["EUR"],
    ("USD", "EUR"): UNITS_PER_USD["EUR"],
    ("EUR", "USD"): 1.0 / UNITS_PER_USD["EUR"],
}

_CACHE_LOCK = threading.Lock()
_RUNTIME_RATES: dict[str, float] = dict(UNITS_PER_USD)
_RUNTIME_META: dict[str, str] = {
    "source": "reference_catalog",
    "updated_at": "static_baseline",
}
_LAST_DB_LOAD_MONOTONIC: float = 0.0
_DB_TTL_SECONDS = 900.0


def set_runtime_fx_rates(
    rates: dict[str, float],
    *,
    source: str = "live_sync",
    updated_at: str | None = None,
) -> None:
    """Actualiza de forma segura as taxas em cache para todos os cálculos subsequentes."""
    with _CACHE_LOCK:
        merged = dict(UNITS_PER_USD)
        for code, val in rates.items():
            cc = str(code).upper().strip()
            try:
                num = float(val)
            except (TypeError, ValueError):
                continue
            if cc in SUPPORTED_CURRENCIES and num > 0:
                merged[cc] = num
        merged["USD"] = 1.0
        _RUNTIME_RATES.clear()
        _RUNTIME_RATES.update(merged)
        _RUNTIME_META["source"] = source
        _RUNTIME_META["updated_at"] = updated_at or datetime.now(timezone.utc).isoformat()
        # Actualizar também pares legados FX_RATES
        FX_RATES[("AOA", "USD")] = 1.0 / merged["AOA"]
        FX_RATES[("AOA", "EUR")] = merged["EUR"] / merged["AOA"]
        FX_RATES[("USD", "AOA")] = merged["AOA"]
        FX_RATES[("EUR", "AOA")] = merged["AOA"] / merged["EUR"]
        FX_RATES[("USD", "EUR")] = merged["EUR"]
        FX_RATES[("EUR", "USD")] = 1.0 / merged["EUR"]


def reset_runtime_fx_rates() -> None:
    set_runtime_fx_rates(UNITS_PER_USD, source="reference_catalog", updated_at="static_baseline")


def ensure_db_fx_loaded(fx_repo: Any | None, *, force: bool = False) -> None:
    global _LAST_DB_LOAD_MONOTONIC
    if fx_repo is None:
        return
    now = time.monotonic()
    if not force and (now - _LAST_DB_LOAD_MONOTONIC) < _DB_TTL_SECONDS:
        return
    try:
        rows = fx_repo.list_all()
        if rows:
            parsed = {
                str(r["currency_code"]).upper(): float(r["units_per_usd"])
                for r in rows
                if r.get("currency_code") and r.get("units_per_usd")
            }
            sources = {str(r.get("source") or "db") for r in rows}
            latest_ts = max(str(r.get("updated_at") or "") for r in rows)
            src = "open_er_api_db" if any("open" in s or "live" in s for s in sources) else next(iter(sources), "db")
            set_runtime_fx_rates(parsed, source=src, updated_at=latest_ts)
        _LAST_DB_LOAD_MONOTONIC = now
    except Exception:
        _LAST_DB_LOAD_MONOTONIC = now


def refresh_live_fx_rates(fx_repo: Any | None = None, *, feed_url: str = LIVE_FX_FEED_URL) -> dict[str, Any]:
    """Descarrega cotações ao vivo (pivot USD), persiste em public.fx_rates e actualiza cache."""
    req = urllib.request.Request(feed_url, headers={"User-Agent": "ViabilizaAfrica-FX/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    raw_rates = payload.get("rates") or {}
    if not isinstance(raw_rates, dict) or not raw_rates:
        raise ValueError("Feed cambial sem taxas válidas")

    now_iso = datetime.now(timezone.utc).isoformat()
    filtered: dict[str, float] = {}
    for code in sorted(SUPPORTED_CURRENCIES):
        v = raw_rates.get(code)
        if v is not None:
            try:
                fv = float(v)
                if fv > 0:
                    filtered[code] = round(fv, 6)
            except (TypeError, ValueError):
                pass
    # Algumas moedas com peg fixo (CVE=110.265*EUR, XOF/XAF=655.957*EUR, NAD/SZL/LSL=ZAR)
    eur = filtered.get("EUR")
    zar = filtered.get("ZAR")
    if eur:
        filtered.setdefault("CVE", round(eur * 110.265, 6))
        filtered.setdefault("XOF", round(eur * 655.957, 6))
        filtered.setdefault("XAF", round(eur * 655.957, 6))
        filtered.setdefault("KMF", round(eur * 491.96775, 6))
    if zar:
        for peg in ("NAD", "SZL", "LSL"):
            filtered.setdefault(peg, zar)

    source_label = "open_er_api_live"
    if fx_repo is not None and filtered:
        rows = [
            {
                "currency_code": k,
                "units_per_usd": v,
                "source": source_label,
                "updated_at": now_iso,
            }
            for k, v in filtered.items()
        ]
        fx_repo.upsert_many(rows)
        global _LAST_DB_LOAD_MONOTONIC
        _LAST_DB_LOAD_MONOTONIC = time.monotonic()

    set_runtime_fx_rates(filtered, source=source_label, updated_at=now_iso)
    return get_fx_snapshot()


def get_fx_snapshot() -> dict[str, Any]:
    with _CACHE_LOCK:
        rates_copy = dict(_RUNTIME_RATES)
        meta_copy = dict(_RUNTIME_META)
    aoa_per_usd = rates_copy.get("AOA", UNITS_PER_USD["AOA"])
    items = [
        {
            "currency_code": code,
            "units_per_usd": round(rates_copy[code], 6),
            "aoa_equivalent": round(aoa_per_usd / rates_copy[code], 4) if rates_copy[code] else 0.0,
        }
        for code in sorted(rates_copy.keys())
    ]
    return {
        "base": "USD",
        "source": meta_copy["source"],
        "updated_at": meta_copy["updated_at"],
        "total": len(items),
        "rates": rates_copy,
        "items": items,
    }


def normalize_currency(code: str | None, *, default: str = DEFAULT_CURRENCY) -> str:
    normalized = (code or default).upper()
    if normalized not in SUPPORTED_CURRENCIES:
        return default
    return normalized


def fx_rate(from_currency: str, to_currency: str) -> float:
    source = normalize_currency(from_currency)
    target = normalize_currency(to_currency)
    if source == target:
        return 1.0
    with _CACHE_LOCK:
        src_usd = _RUNTIME_RATES.get(source, UNITS_PER_USD.get(source, 1.0))
        tgt_usd = _RUNTIME_RATES.get(target, UNITS_PER_USD.get(target, 1.0))
    return tgt_usd / src_usd if src_usd else 1.0


def convert_amount(
    amount: Decimal | float | int,
    from_currency: str,
    to_currency: str,
) -> float:
    value = float(amount)
    return value * fx_rate(from_currency, to_currency)
