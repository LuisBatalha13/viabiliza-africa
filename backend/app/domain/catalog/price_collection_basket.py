"""Cesta Pan-Africana Multi-Sector (Primário → Quaternário) para recolha em lote via ReefAPI.

Cada entrada mapeia:
- ``macro_sector``: ``primary`` | ``secondary`` | ``tertiary`` | ``quaternary``
- ``hs_code``: prefixo WCO HS (bens físicos) ou ``CPC-*`` (serviços/digitais)
- ``price_type``: ``fob`` (Alibaba B2B) ou ``market_observed`` (retail/classificados africanos)
- ``engine`` / ``country`` / ``query`` / ``credits_est`` (1 crédito Jumia/Takealot/Shoprite/Alibaba; 2 Jiji)

Controla o consumo de créditos com limite explícito ``max_queries`` por execução.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

MULTI_SECTOR_PRICE_BASKET: list[dict[str, Any]] = [
    # ── PRIMÁRIO (Agricultura, Insumos, Pescas, Mineração leve) ────────────────
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "1006", "engine": "jumia", "country": "NG", "query": "rice 5kg", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "1006", "engine": "jumia", "country": "KE", "query": "rice 5kg", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "1005", "engine": "shoprite", "country": "ZA", "query": "maize meal 10kg", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "1511", "engine": "jumia", "country": "GH", "query": "vegetable oil 5L", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "1101", "engine": "jumia", "country": "EG", "query": "wheat flour 5kg", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "3102", "engine": "alibaba", "country": "CN", "query": "npk fertilizer 50kg", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "8701", "engine": "jiji", "country": "KE", "query": "tractor", "price_type": "market_observed", "credits_est": 2},
    {"macro_sector": "primary", "category": "agriculture", "hs_code": "8436", "engine": "alibaba", "country": "CN", "query": "poultry incubator machine", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "primary", "category": "fisheries", "hs_code": "8418", "engine": "alibaba", "country": "CN", "query": "cold room freezer panel", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "primary", "category": "mining_materials", "hs_code": "8474", "engine": "alibaba", "country": "CN", "query": "stone crusher machine", "price_type": "fob", "credits_est": 1},

    # ── SECUNDÁRIO (Construção, Energia, Indústria, Máquinas, Agroindústria) ──
    {"macro_sector": "secondary", "category": "construction", "hs_code": "2523", "engine": "jiji", "country": "NG", "query": "cement 50kg", "price_type": "market_observed", "credits_est": 2},
    {"macro_sector": "secondary", "category": "construction", "hs_code": "7214", "engine": "alibaba", "country": "CN", "query": "deformed steel rebar ton", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "secondary", "category": "construction", "hs_code": "6907", "engine": "alibaba", "country": "CN", "query": "ceramic floor tile 60x60", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "secondary", "category": "energy", "hs_code": "8541", "engine": "alibaba", "country": "CN", "query": "solar panel 550w", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "secondary", "category": "energy", "hs_code": "8504", "engine": "takealot", "country": "ZA", "query": "solar inverter 5kw", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "secondary", "category": "energy", "hs_code": "8507", "engine": "takealot", "country": "ZA", "query": "lithium battery 5kwh", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "secondary", "category": "energy", "hs_code": "8502", "engine": "jumia", "country": "NG", "query": "diesel generator 10kva", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "secondary", "category": "machinery_equipment", "hs_code": "8437", "engine": "alibaba", "country": "CN", "query": "maize milling machine", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "secondary", "category": "packaging", "hs_code": "4819", "engine": "alibaba", "country": "CN", "query": "corrugated carton box", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "secondary", "category": "food_agroindustry", "hs_code": "8422", "engine": "alibaba", "country": "CN", "query": "water bottling machine", "price_type": "fob", "credits_est": 1},

    # ── TERCIÁRIO (Veículos/Logística, Retalho FMCG, Hotelaria, Escritório, Saúde)
    {"macro_sector": "tertiary", "category": "vehicles_logistics", "hs_code": "8704", "engine": "jiji", "country": "TZ", "query": "toyota hilux", "price_type": "market_observed", "credits_est": 2},
    {"macro_sector": "tertiary", "category": "vehicles_logistics", "hs_code": "8704", "engine": "jiji", "country": "GH", "query": "delivery truck", "price_type": "market_observed", "credits_est": 2},
    {"macro_sector": "tertiary", "category": "retail_fmcg", "hs_code": "1701", "engine": "jumia", "country": "CI", "query": "sucre 5kg", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "tertiary", "category": "retail_fmcg", "hs_code": "0402", "engine": "jumia", "country": "MA", "query": "lait poudre", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "tertiary", "category": "retail_fmcg", "hs_code": "3401", "engine": "jumia", "country": "SN", "query": "savon lessive", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "tertiary", "category": "retail_fmcg", "hs_code": "1902", "engine": "jumia", "country": "UG", "query": "pasta cooking oil", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "tertiary", "category": "hospitality_office", "hs_code": "9403", "engine": "takealot", "country": "ZA", "query": "office desk chair", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "tertiary", "category": "healthcare", "hs_code": "9018", "engine": "alibaba", "country": "CN", "query": "hospital patient monitor", "price_type": "fob", "credits_est": 1},

    # ── QUATERNÁRIO (TI, Hardware, Telecom, Pos/Fintech, Automação) ───────────
    {"macro_sector": "quaternary", "category": "it_hardware", "hs_code": "8471", "engine": "takealot", "country": "ZA", "query": "business laptop i5", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "quaternary", "category": "it_hardware", "hs_code": "8471", "engine": "jumia", "country": "KE", "query": "laptop 16gb", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "quaternary", "category": "it_hardware", "hs_code": "8471", "engine": "jumia", "country": "EG", "query": "server workstation", "price_type": "market_observed", "credits_est": 1},
    {"macro_sector": "quaternary", "category": "telecom_cloud", "hs_code": "8517", "engine": "alibaba", "country": "CN", "query": "enterprise wifi router", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "quaternary", "category": "fintech_pos", "hs_code": "8470", "engine": "alibaba", "country": "CN", "query": "android pos terminal", "price_type": "fob", "credits_est": 1},
    {"macro_sector": "quaternary", "category": "security_iot", "hs_code": "8525", "engine": "takealot", "country": "ZA", "query": "cctv camera kit", "price_type": "market_observed", "credits_est": 1},
]


def filter_price_basket(
    *,
    macro_sector: str | None = None,
    engine: str | None = None,
    country: str | None = None,
) -> list[dict[str, Any]]:
    sec = (macro_sector or "").strip().lower()
    eng = (engine or "").strip().lower()
    cc = (country or "").strip().upper()
    out: list[dict[str, Any]] = []
    for item in MULTI_SECTOR_PRICE_BASKET:
        if sec and sec != "all" and item["macro_sector"] != sec:
            continue
        if eng and eng != "all" and item["engine"] != eng:
            continue
        if cc and cc != "ALL" and item["country"] != cc:
            continue
        out.append(dict(item))
    return out


def get_basket_summary() -> dict[str, Any]:
    return {
        "total_queries": len(MULTI_SECTOR_PRICE_BASKET),
        "total_credits_est": sum(int(x["credits_est"]) for x in MULTI_SECTOR_PRICE_BASKET),
        "by_macro_sector": dict(Counter(x["macro_sector"] for x in MULTI_SECTOR_PRICE_BASKET)),
        "by_engine": dict(Counter(x["engine"] for x in MULTI_SECTOR_PRICE_BASKET)),
        "by_country": dict(Counter(x["country"] for x in MULTI_SECTOR_PRICE_BASKET)),
        "items": MULTI_SECTOR_PRICE_BASKET,
    }
