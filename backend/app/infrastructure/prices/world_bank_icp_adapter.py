"""Colector Oficial D1 — World Bank ICP & Macro Cost Benchmarks (29 países africanos, custo $0).

Consulta a API pública oficial do Banco Mundial (`api.worldbank.org/v2`) em paralelo para:
- `PA.NUS.PPPC.RF` : Price level ratio of PPP conversion factor (GDP) to market exchange rate (Índice ICP)
- `FP.CPI.TOTL.ZG` : Inflação anual ao consumidor (%)
- `PA.NUS.FCRF`    : Taxa de câmbio oficial média anual (LCU/USD)
- `NY.GDP.PCAP.CD` : PIB per capita (USD correntes — referência de poder de compra)

Governança VFTA-DQ-001:
- Classe de qualidade: `D1` (Oficial Banco Mundial) · Nível de evidência: `E4`.
- Nunca fabrica valores em caso de ausência no Banco Mundial.
- Persiste append-only em `price_observations_raw` e `price_canonical_aggregates` (SQL 079/080).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from typing import Any

import requests

AFRICAN_29_COUNTRIES: dict[str, tuple[str, str]] = {
    # SADC (16)
    "AO": ("AGO", "AOA"),
    "ZA": ("ZAF", "ZAR"),
    "NA": ("NAM", "NAD"),
    "BW": ("BWA", "BWP"),
    "MZ": ("MOZ", "MZN"),
    "ZM": ("ZMB", "ZMW"),
    "ZW": ("ZWE", "USD"),
    "TZ": ("TZA", "TZS"),
    "MG": ("MDG", "MGA"),
    "MW": ("MWI", "MWK"),
    "MU": ("MUS", "MUR"),
    "CD": ("COD", "CDF"),
    "SZ": ("SWZ", "SZL"),
    "LS": ("LSO", "LSL"),
    "SC": ("SYC", "SCR"),
    "KM": ("COM", "KMF"),
    # Resto de África Estratégico (13)
    "NG": ("NGA", "NGN"),
    "KE": ("KEN", "KES"),
    "EG": ("EGY", "EGP"),
    "GH": ("GHA", "GHS"),
    "MA": ("MAR", "MAD"),
    "SN": ("SEN", "XOF"),
    "CI": ("CIV", "XOF"),
    "UG": ("UGA", "UGX"),
    "ET": ("ETH", "ETB"),
    "RW": ("RWA", "RWF"),
    "CM": ("CMR", "XAF"),
    "TN": ("TUN", "TND"),
    "DZ": ("DZA", "DZD"),
}

_WB_INDICATORS: tuple[dict[str, str], ...] = (
    {
        "code": "PA.NUS.PPPC.RF",
        "key": "wb_icp_price_level_ratio",
        "label": "World Bank ICP — Índice Relativo de Nível de Preços (PPP/FX)",
        "unit": "index",
        "macro_sector": "tertiary",
        "category": "wb_icp_tertiary",
    },
    {
        "code": "FP.CPI.TOTL.ZG",
        "key": "wb_cpi_inflation_annual_pct",
        "label": "World Bank — Inflação Anual ao Consumidor (%)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_macro_tertiary",
    },
    {
        "code": "PA.NUS.FCRF",
        "key": "wb_official_fx_lcu_per_usd",
        "label": "World Bank — Taxa de Câmbio Oficial Média (LCU/USD)",
        "unit": "lcu_usd",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
    {
        "code": "NY.GDP.PCAP.CD",
        "key": "wb_gdp_per_capita_usd",
        "label": "World Bank — PIB per Capita (USD correntes)",
        "unit": "usd_pc",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
)

_HEADERS = {"User-Agent": "ViabilizaAfrica-PriceObservatory/1.0"}


def _fetch_single_wb_indicator(spec: dict[str, str], iso3_to_iso2: dict[str, str], timeout: float) -> list[dict[str, Any]]:
    iso3_list = ";".join(iso3_to_iso2.keys())
    url = (
        f"https://api.worldbank.org/v2/country/{iso3_list}/indicator/{spec['code']}"
        "?format=json&per_page=500&mrnev=1"
    )
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=timeout)
        if resp.status_code != 200:
            return []
        payload = resp.json()
        if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
            return []
    except Exception:
        return []

    now_iso = datetime.now(timezone.utc).isoformat()
    today_iso = datetime.now(timezone.utc).date().isoformat()
    out: list[dict[str, Any]] = []
    seen_cc: set[str] = set()

    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        iso3 = str(row.get("countryiso3code") or "").strip().upper()
        iso2 = iso3_to_iso2.get(iso3)
        if not iso2 or iso2 in seen_cc:
            continue
        raw_val = row.get("value")
        if raw_val is None:
            continue
        try:
            val = round(float(raw_val), 6)
        except (TypeError, ValueError):
            continue
        if val <= 0:
            continue
        seen_cc.add(iso2)
        yr = str(row.get("date") or today_iso[:4]).strip()[:4]
        obs_date = f"{yr}-12-31" if yr.isdigit() and len(yr) == 4 else today_iso
        ccy = AFRICAN_29_COUNTRIES[iso2][1]
        obs_hash = hashlib.sha256(
            f"wb_d1|{iso2}|{spec['code']}|{yr}|{val}".encode("utf-8")
        ).hexdigest()

        out.append(
            {
                "observation_hash": obs_hash,
                "source_id": "WORLD_BANK_ICP_D1",
                "source_url": f"https://data.worldbank.org/indicator/{spec['code']}?locations={iso2}",
                "country": iso2,
                "category": spec["category"],
                "raw_name": f"{spec['label']} ({iso2} · {yr})",
                "normalized_key": spec["key"],
                "observation_date": obs_date,
                "ingestion_timestamp": now_iso,
                "currency": "USD" if spec["unit"] in ("index", "pct", "usd_pc") else ccy,
                "raw_price": val,
                "base_unit": spec["unit"],
                "pack_qty_base": 1.0,
                "unit_price_local": val,
                "unit_price_usd": 1.0 if spec["unit"] == "lcu_usd" else val,
                "quality_class": "D1",
                "validation_status": "validated",
                "quarantine_reason": None,
                "price_type": "market_observed",
                "evidence_level": "E4",
                "hs_code": None,
                "macro_sector": spec["macro_sector"],
            }
        )
    return out


def fetch_world_bank_icp_29_countries(timeout: float = 12.0) -> dict[str, Any]:
    """Recolhe benchmarks oficiais D1 do Banco Mundial para os 29 países africanos."""
    iso3_to_iso2 = {iso3: iso2 for iso2, (iso3, _ccy) in AFRICAN_29_COUNTRIES.items()}
    all_obs: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=len(_WB_INDICATORS)) as pool:
        buckets = list(pool.map(lambda sp: _fetch_single_wb_indicator(sp, iso3_to_iso2, timeout), _WB_INDICATORS))
    for b in buckets:
        all_obs.extend(b)

    countries_found = sorted({o["country"] for o in all_obs})
    return {
        "ok": len(all_obs) > 0,
        "provider": "world_bank_icp_d1",
        "quality_class": "D1",
        "evidence_level": "E4",
        "countries_covered": len(countries_found),
        "countries": countries_found,
        "canonical": all_obs,
        "quarantined": [],
        "stats": {
            "raw_count": len(all_obs),
            "canonical_count": len(all_obs),
            "quarantined_count": 0,
        },
    }
