"""Adaptador real para World Bank Open Data API v2 (Indicadores Macro, Fiscais, Dívida, Comércio e Infraestrutura)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any
import requests

from app.domain.catalog.aeo_countries_seed import (
    build_default_top_reforms,
    compute_economic_scenarios,
    compute_policy_scores,
)

WB_BASE_URL = "https://api.worldbank.org/v2/country/{iso3_list}/indicator/{indicator}?format=json&per_page=120&mrv=3"

# Mapeamento oficial World Bank Indicator ID -> coluna em public.aeo_country_profiles
WB_INDICATOR_MAP: dict[str, tuple[str, float]] = {
    "NY.GDP.MKTP.KD.ZG": ("gdp_growth_pct", 1.0),
    "FP.CPI.TOTL.ZG": ("inflation_pct", 1.0),
    "NY.GDP.MKTP.CD": ("gdp_usd_billions", 1e-9),
    "GC.DOD.TOTL.GD.ZS": ("public_debt_gdp_pct", 1.0),
    "GC.TAX.TOTL.GD.ZS": ("tax_revenue_gdp_pct", 1.0),
    "BX.KLT.DINV.WD.GD.ZS": ("fdi_gdp_pct", 1.0),
    "NE.EXP.GNFS.ZS": ("exports_gdp_pct", 1.0),
    "NE.IMP.GNFS.ZS": ("imports_gdp_pct", 1.0),
    "EG.ELC.ACCS.ZS": ("electricity_access_pct", 1.0),
    "IT.NET.USER.ZS": ("internet_users_pct", 1.0),
}


def _fetch_wb_indicator(
    item: tuple[str, tuple[str, float]],
    iso3_str: str,
    timeout: float,
) -> tuple[str, float, list[dict[str, Any]], str | None]:
    ind_id, (col_name, scale) = item
    url = WB_BASE_URL.format(iso3_list=iso3_str, indicator=ind_id)
    try:
        resp = requests.get(url, timeout=timeout, allow_redirects=False)
        if resp.status_code != 200:
            return col_name, scale, [], f"{ind_id}: HTTP {resp.status_code}"
        payload = resp.json()
        if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
            return col_name, scale, [], None
        return col_name, scale, payload[1], None
    except Exception as exc:
        return col_name, scale, [], f"{ind_id}: {type(exc).__name__}"


def sync_world_bank_indicators(
    countries: list[dict[str, Any]],
    *,
    timeout: float = 8.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Consulta a API pública do Banco Mundial em paralelo para todos os países AEO e recalcula os 10 índices."""
    if not countries:
        return [], {"synced_countries": 0, "indicators_updated": 0}

    by_iso3 = {str(c.get("iso3_code") or "").upper(): dict(c) for c in countries if c.get("iso3_code")}
    iso3_str = ";".join(sorted(by_iso3.keys()))
    touched_codes: set[str] = set()
    latest_years: dict[str, str] = {}
    errors: list[str] = []
    updated_points = 0

    items = list(WB_INDICATOR_MAP.items())
    with ThreadPoolExecutor(max_workers=min(6, len(items))) as pool:
        results = list(pool.map(lambda it: _fetch_wb_indicator(it, iso3_str, timeout), items))

    for col_name, scale, obs_list, err in results:
        if err:
            errors.append(err)
            continue
        seen_for_ind: set[str] = set()
        for obs in obs_list:
            iso3 = str(obs.get("countryiso3code") or "").upper()
            val = obs.get("value")
            yr = str(obs.get("date") or "")
            if iso3 not in by_iso3 or val is None or iso3 in seen_for_ind:
                continue
            seen_for_ind.add(iso3)
            by_iso3[iso3][col_name] = round(float(val) * scale, 2)
            touched_codes.add(by_iso3[iso3]["country_code"])
            if yr and (iso3 not in latest_years or yr > latest_years[iso3]):
                latest_years[iso3] = yr
            updated_points += 1

    now_iso = datetime.now(timezone.utc).isoformat()
    updated_rows: list[dict[str, Any]] = []
    for c_row in by_iso3.values():
        if c_row["country_code"] in touched_codes:
            c_row["policy_scores"] = compute_policy_scores(c_row)
            c_row["scenarios"] = compute_economic_scenarios(c_row)
            c_row["top_reforms"] = build_default_top_reforms(c_row)
            c_row["last_synced_at"] = now_iso
            c_row["source_provider"] = "World Bank Open Data API (v2) + Central Banks / ViabilizA Curadoria"
            updated_rows.append(c_row)

    return updated_rows, {
        "synced_countries": len(updated_rows),
        "indicators_updated": updated_points,
        "errors": errors[:5],
        "synced_at": now_iso,
    }


# ── V-MICO Live World Bank ICP (Paridade de Poder de Compra & Price Level Ratio)


WB_ICP_MRNEV_URL = (
    "https://api.worldbank.org/v2/country/{iso3_list}/indicator/{indicator}?format=json&per_page=120&mrnev=1"
)

WB_ICP_COUNTRY_MAP: dict[str, str] = {
    "AO": "AGO",
    "ZA": "ZAF",
    "MZ": "MOZ",
    "NA": "NAM",
    "BW": "BWA",
    "ZM": "ZMB",
    "NG": "NGA",
    "CV": "CPV",
}

_WB_ICP_INDICATORS: dict[str, str] = {
    "PA.NUS.PPP": "ppp_gdp",
    "PA.NUS.PRVT.PP": "ppp_private",
    "PA.NUS.FCRF": "wb_exchange_rate",
}


def _fetch_wb_icp_series(
    ind_id: str,
    col_name: str,
    iso3_str: str,
    timeout: float,
) -> tuple[str, list[dict[str, Any]], str | None]:
    url = WB_ICP_MRNEV_URL.format(iso3_list=iso3_str, indicator=ind_id)
    try:
        resp = requests.get(url, timeout=timeout, allow_redirects=False)
        if resp.status_code != 200:
            return col_name, [], f"{ind_id}: HTTP {resp.status_code}"
        payload = resp.json()
        if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
            return col_name, [], None
        return col_name, payload[1], None
    except Exception as exc:
        return col_name, [], f"{ind_id}: {type(exc).__name__}"


def sync_world_bank_icp(
    country_codes: list[str] | None = None,
    *,
    timeout: float = 8.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Busca PPP (PA.NUS.PPP, PA.NUS.PRVT.PP) e câmbio (PA.NUS.FCRF) ao vivo na API World Bank v2."""
    targets = [c.upper().strip() for c in (country_codes or list(WB_ICP_COUNTRY_MAP.keys())) if c.upper().strip() in WB_ICP_COUNTRY_MAP]
    if not targets:
        targets = list(WB_ICP_COUNTRY_MAP.keys())

    iso3_to_cc = {WB_ICP_COUNTRY_MAP[cc]: cc for cc in targets}
    iso3_str = ";".join(sorted(iso3_to_cc.keys()))
    records: dict[str, dict[str, Any]] = {
        cc: {
            "country_code": cc,
            "iso3_code": WB_ICP_COUNTRY_MAP[cc],
            "ppp_gdp": None,
            "ppp_private": None,
            "wb_exchange_rate": None,
            "price_level_ratio": None,
            "private_price_level_ratio": None,
            "data_year": None,
            "source_provider": "World Bank Open Data API (v2) — ICP PPP (PA.NUS.PPP / PA.NUS.PRVT.PP / PA.NUS.FCRF)",
        }
        for cc in targets
    }
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(
            pool.map(lambda kv: _fetch_wb_icp_series(kv[0], kv[1], iso3_str, timeout), _WB_ICP_INDICATORS.items())
        )

    for col_name, obs_list, err in results:
        if err:
            errors.append(err)
            continue
        for obs in obs_list:
            iso3 = str(obs.get("countryiso3code") or "").upper()
            cc = iso3_to_cc.get(iso3)
            val = obs.get("value")
            yr = str(obs.get("date") or "")
            if not cc or val is None:
                continue
            records[cc][col_name] = round(float(val), 6)
            if yr and (not records[cc]["data_year"] or yr > str(records[cc]["data_year"])):
                records[cc]["data_year"] = yr

    now_iso = datetime.now(timezone.utc).isoformat()
    valid_rows: list[dict[str, Any]] = []
    for cc, rec in records.items():
        fx = float(rec.get("wb_exchange_rate") or 0.0)
        ppp_g = float(rec.get("ppp_gdp") or 0.0)
        ppp_p = float(rec.get("ppp_private") or 0.0)
        if fx > 0 and ppp_g > 0:
            rec["price_level_ratio"] = round(ppp_g / fx, 4)
        if fx > 0 and ppp_p > 0:
            rec["private_price_level_ratio"] = round(ppp_p / fx, 4)
        if rec.get("price_level_ratio") is not None or rec.get("ppp_gdp") is not None:
            rec["synced_at"] = now_iso
            valid_rows.append(rec)

    return valid_rows, {
        "provider": "World Bank Open Data API v2 (ICP PPP)",
        "synced_countries": len(valid_rows),
        "errors": errors,
        "synced_at": now_iso,
    }
