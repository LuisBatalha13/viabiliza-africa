"""Taxas de câmbio pan-africanas e internacionais centralizadas via pivot USD."""

from __future__ import annotations

from decimal import Decimal

from app.domain.enums.currency import Currency

SUPPORTED_CURRENCIES: frozenset[str] = frozenset(Currency.values())
DEFAULT_CURRENCY = "AOA"

# Unidades de cada moeda por 1 USD (taxas institucionais indicativas de referência)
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
    if (source, target) in FX_RATES:
        return FX_RATES[(source, target)]
    src_usd = UNITS_PER_USD.get(source, 1.0)
    tgt_usd = UNITS_PER_USD.get(target, 1.0)
    return tgt_usd / src_usd if src_usd else 1.0


def convert_amount(
    amount: Decimal | float | int,
    from_currency: str,
    to_currency: str,
) -> float:
    value = float(amount)
    return value * fx_rate(from_currency, to_currency)
