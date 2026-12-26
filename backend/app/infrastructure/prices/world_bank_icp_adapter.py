"""Colector Oficial D1 — World Bank ICP & 4-Sector Benchmarks (29 países africanos, 24 séries, 5 anos, custo $0).

Consulta a API pública oficial do Banco Mundial (`api.worldbank.org/v2`) em paralelo para 24 indicadores
oficiais equilibrados pelos 4 macro-sectores da economia (6 Primário, 6 Secundário, 6 Terciário, 6 Quaternário)
para todos os 29 países africanos (SADC 16 + 13 economias estratégicas), profundidade até 5 anos (`mrnev=5`).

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

WB_INDICATORS: tuple[dict[str, str], ...] = (
    # ── PRIMÁRIO (Agro, Fertilizantes, Minas, Petróleo — 6 séries) ────────────
    {
        "code": "AG.YLD.CREL.KG",
        "key": "wb_cereal_yield_kg_ha",
        "label": "World Bank — Produtividade de Cereais (kg/ha)",
        "unit": "kg_ha",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.CON.FERT.ZS",
        "key": "wb_fertilizer_use_kg_ha",
        "label": "World Bank — Consumo de Fertilizantes (kg/ha arável)",
        "unit": "kg_ha",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.LND.AGRI.ZS",
        "key": "wb_agricultural_land_pct",
        "label": "World Bank — Terras Agrícolas (% área total)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "NY.GDP.MINR.RT.ZS",
        "key": "wb_mineral_rents_gdp_pct",
        "label": "World Bank — Rendas Minerais (% PIB)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_mining_primary",
    },
    {
        "code": "NY.GDP.PETR.RT.ZS",
        "key": "wb_oil_rents_gdp_pct",
        "label": "World Bank — Rendas Petrolíferas (% PIB)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_energy_primary",
    },
    {
        "code": "NV.AGR.TOTL.ZS",
        "key": "wb_agriculture_value_added_gdp_pct",
        "label": "World Bank — Valor Acrescentado Agro/Pescas (% PIB)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.PRD.FOOD.XD",
        "key": "wb_food_production_index",
        "label": "World Bank — Índice de Produção Alimentar (2014-2016=100)",
        "unit": "index",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.PRD.CROP.XD",
        "key": "wb_crop_production_index",
        "label": "World Bank — Índice de Produção Agrícola (2014-2016=100)",
        "unit": "index",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.PRD.LVSK.XD",
        "key": "wb_livestock_production_index",
        "label": "World Bank — Índice de Produção Pecuária (2014-2016=100)",
        "unit": "index",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "AG.LND.ARBL.ZS",
        "key": "wb_arable_land_pct",
        "label": "World Bank — Terra Arável (% área terrestre)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "SL.AGR.EMPL.ZS",
        "key": "wb_agriculture_employment_pct",
        "label": "World Bank — Emprego na Agricultura (% emprego total)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_agro_primary",
    },
    {
        "code": "NY.GDP.TOTL.RT.ZS",
        "key": "wb_natural_resources_rents_gdp_pct",
        "label": "World Bank — Rendas Totais de Recursos Naturais (% PIB)",
        "unit": "pct",
        "macro_sector": "primary",
        "category": "wb_mining_primary",
    },
    # ── SECUNDÁRIO (Indústria, Energia Eléctrica, CAPEX — 6 séries) ──────────
    {
        "code": "NV.IND.MANF.ZS",
        "key": "wb_manufacturing_value_added_gdp_pct",
        "label": "World Bank — Indústria Transformadora (% PIB)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_industry_secondary",
    },
    {
        "code": "NV.IND.TOTL.ZS",
        "key": "wb_industry_construction_gdp_pct",
        "label": "World Bank — Indústria & Construção (% PIB)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_construction_secondary",
    },
    {
        "code": "EG.ELC.ACCS.ZS",
        "key": "wb_electricity_access_pct",
        "label": "World Bank — Acesso à Electricidade (% população)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_energy_secondary",
    },
    {
        "code": "EG.USE.ELEC.KH.PC",
        "key": "wb_electricity_consumption_kwh_pc",
        "label": "World Bank — Consumo de Electricidade (kWh per capita)",
        "unit": "kwh_pc",
        "macro_sector": "secondary",
        "category": "wb_energy_secondary",
    },
    {
        "code": "IC.ELC.TIME",
        "key": "wb_industrial_electricity_connection_days",
        "label": "World Bank — Prazo de Ligação Eléctrica (dias)",
        "unit": "days",
        "macro_sector": "secondary",
        "category": "wb_industry_secondary",
    },
    {
        "code": "NE.GDI.FTOT.ZS",
        "key": "wb_gross_fixed_capital_formation_gdp_pct",
        "label": "World Bank — Formação Bruta de Capital Fixo CAPEX (% PIB)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_construction_secondary",
    },
    {
        "code": "EG.FEC.RNEW.ZS",
        "key": "wb_renewable_energy_share_pct",
        "label": "World Bank — Energia Renovável (% consumo final)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_energy_secondary",
    },
    {
        "code": "SL.IND.EMPL.ZS",
        "key": "wb_industry_employment_pct",
        "label": "World Bank — Emprego na Indústria (% emprego total)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_industry_secondary",
    },
    {
        "code": "NV.IND.MANF.KD.ZG",
        "key": "wb_manufacturing_growth_annual_pct",
        "label": "World Bank — Crescimento Anual Indústria Transformadora (%)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_industry_secondary",
    },
    {
        "code": "TX.VAL.MANF.ZS.UN",
        "key": "wb_manufactures_exports_pct",
        "label": "World Bank — Exportações de Manufacturados (% mercadorias)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_industry_secondary",
    },
    {
        "code": "TM.VAL.MANF.ZS.UN",
        "key": "wb_manufactures_imports_pct",
        "label": "World Bank — Importações de Manufacturados (% mercadorias)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_construction_secondary",
    },
    {
        "code": "EG.ELC.ACCS.UR.ZS",
        "key": "wb_urban_electricity_access_pct",
        "label": "World Bank — Acesso à Electricidade Urbana (%)",
        "unit": "pct",
        "macro_sector": "secondary",
        "category": "wb_energy_secondary",
    },
    # ── TERCIÁRIO (Preços ICP, Inflação, Logística, Aduana, Crédito — 6 séries)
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
        "code": "LP.LPI.OVRL.XQ",
        "key": "wb_logistics_performance_index",
        "label": "World Bank — Índice de Desempenho Logístico LPI (1-5)",
        "unit": "index",
        "macro_sector": "tertiary",
        "category": "wb_logistics_tertiary",
    },
    {
        "code": "LP.LPI.CUST.XQ",
        "key": "wb_customs_efficiency_lpi",
        "label": "World Bank — Eficiência Aduaneira LPI (1-5)",
        "unit": "index",
        "macro_sector": "tertiary",
        "category": "wb_logistics_tertiary",
    },
    {
        "code": "FR.INR.LEND",
        "key": "wb_bank_lending_interest_rate_pct",
        "label": "World Bank — Taxa de Juro Bancária de Crédito (%)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_finance_tertiary",
    },
    {
        "code": "TM.TAX.MRCH.SM.AR.ZS",
        "key": "wb_applied_tariff_rate_mean_pct",
        "label": "World Bank — Tarifa Aduaneira Média Aplicada (%)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_trade_tertiary",
    },
    {
        "code": "NV.SRV.TOTL.ZS",
        "key": "wb_services_value_added_gdp_pct",
        "label": "World Bank — Valor Acrescentado Serviços (% PIB)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_trade_tertiary",
    },
    {
        "code": "SL.SRV.EMPL.ZS",
        "key": "wb_services_employment_pct",
        "label": "World Bank — Emprego nos Serviços (% emprego total)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_trade_tertiary",
    },
    {
        "code": "FS.AST.PRVT.GD.ZS",
        "key": "wb_domestic_credit_private_sector_gdp_pct",
        "label": "World Bank — Crédito Interno ao Sector Privado (% PIB)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_finance_tertiary",
    },
    {
        "code": "NE.TRD.GNFS.ZS",
        "key": "wb_trade_openness_gdp_pct",
        "label": "World Bank — Abertura Comercial Bens & Serviços (% PIB)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_trade_tertiary",
    },
    {
        "code": "BX.KLT.DINV.WD.GD.ZS",
        "key": "wb_fdi_net_inflows_gdp_pct",
        "label": "World Bank — Investimento Directo Estrangeiro IDE (% PIB)",
        "unit": "pct",
        "macro_sector": "tertiary",
        "category": "wb_finance_tertiary",
    },
    {
        "code": "IS.SHP.GOOD.TU",
        "key": "wb_container_port_traffic_teu",
        "label": "World Bank — Tráfego Portuário de Contentores (TEU)",
        "unit": "teu",
        "macro_sector": "tertiary",
        "category": "wb_logistics_tertiary",
    },
    # ── QUATERNÁRIO (TI, Telecomunicações, Banda Larga, Alta Tech, Câmbio — 6 séries)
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
    {
        "code": "IT.NET.USER.ZS",
        "key": "wb_internet_users_pct",
        "label": "World Bank — Penetração de Internet (% população)",
        "unit": "pct",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "IT.CEL.SETS.P2",
        "key": "wb_mobile_subscriptions_per_100",
        "label": "World Bank — Subscrições Móveis (por 100 hab.)",
        "unit": "per_100",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "IT.NET.BBND.P2",
        "key": "wb_fixed_broadband_per_100",
        "label": "World Bank — Banda Larga Fixa (por 100 hab.)",
        "unit": "per_100",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "TX.VAL.TECH.MF.ZS",
        "key": "wb_high_tech_exports_pct",
        "label": "World Bank — Exportações de Alta Tecnologia (% manufacturados)",
        "unit": "pct",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "IT.NET.SECR.P6",
        "key": "wb_secure_internet_servers_per_m",
        "label": "World Bank — Servidores Internet Seguros (por milhão hab.)",
        "unit": "per_m",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "NY.GDP.PCAP.PP.CD",
        "key": "wb_gdp_per_capita_ppp_intl_usd",
        "label": "World Bank — PIB per Capita em PPC (USD internacionais)",
        "unit": "usd_pc",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
    {
        "code": "NY.GNP.PCAP.CD",
        "key": "wb_gni_per_capita_atlas_usd",
        "label": "World Bank — RNB per Capita Método Atlas (USD)",
        "unit": "usd_pc",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
    {
        "code": "SL.GDP.PCAP.EM.KD",
        "key": "wb_gdp_per_person_employed_usd",
        "label": "World Bank — Produtividade Laboral PIB/Empregado (USD PPC)",
        "unit": "usd_emp",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
    {
        "code": "SE.XPD.TOTL.GD.ZS",
        "key": "wb_education_expenditure_gdp_pct",
        "label": "World Bank — Despesa Pública em Educação (% PIB)",
        "unit": "pct",
        "macro_sector": "quaternary",
        "category": "wb_tech_quaternary",
    },
    {
        "code": "SP.URB.TOTL.IN.ZS",
        "key": "wb_urban_population_pct",
        "label": "World Bank — Taxa de Urbanização (% população)",
        "unit": "pct",
        "macro_sector": "quaternary",
        "category": "wb_macro_quaternary",
    },
)

# Retro-compatibilidade para imports internos
_WB_INDICATORS = WB_INDICATORS

_HEADERS = {"User-Agent": "ViabilizaAfrica-PriceObservatory/2.0"}


def _fetch_single_wb_indicator(
    spec: dict[str, str],
    iso3_to_iso2: dict[str, str],
    timeout: float,
    years_depth: int = 5,
) -> list[dict[str, Any]]:
    iso3_list = ";".join(iso3_to_iso2.keys())
    depth = max(1, min(10, int(years_depth)))
    url = (
        f"https://api.worldbank.org/v2/country/{iso3_list}/indicator/{spec['code']}"
        f"?format=json&per_page=1000&mrnev={depth}"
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
    seen_pairs: set[tuple[str, str]] = set()

    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        iso3 = str(row.get("countryiso3code") or "").strip().upper()
        iso2 = iso3_to_iso2.get(iso3)
        if not iso2:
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
        yr = str(row.get("date") or today_iso[:4]).strip()[:4]
        if (iso2, yr) in seen_pairs:
            continue
        seen_pairs.add((iso2, yr))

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
                "currency": ccy if spec["unit"] == "lcu_usd" else "USD",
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


def fetch_world_bank_icp_29_countries(
    timeout: float = 14.0,
    years_depth: int = 5,
) -> dict[str, Any]:
    """Recolhe benchmarks oficiais D1/E4 do Banco Mundial para 29 países africanos x 24 séries x 4 sectores."""
    iso3_to_iso2 = {iso3: iso2 for iso2, (iso3, _ccy) in AFRICAN_29_COUNTRIES.items()}
    all_obs: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        buckets = list(
            pool.map(
                lambda sp: _fetch_single_wb_indicator(sp, iso3_to_iso2, timeout, years_depth=years_depth),
                WB_INDICATORS,
            )
        )
    for b in buckets:
        all_obs.extend(b)

    countries_found = sorted({o["country"] for o in all_obs})
    by_sector: dict[str, int] = {"primary": 0, "secondary": 0, "tertiary": 0, "quaternary": 0}
    for o in all_obs:
        ms = str(o.get("macro_sector") or "")
        if ms in by_sector:
            by_sector[ms] += 1

    return {
        "ok": len(all_obs) > 0,
        "provider": "world_bank_icp_d1",
        "quality_class": "D1",
        "evidence_level": "E4",
        "indicators_count": len(WB_INDICATORS),
        "years_depth": years_depth,
        "countries_covered": len(countries_found),
        "countries": countries_found,
        "by_macro_sector": by_sector,
        "canonical": all_obs,
        "quarantined": [],
        "stats": {
            "raw_count": len(all_obs),
            "canonical_count": len(all_obs),
            "quarantined_count": 0,
        },
    }
