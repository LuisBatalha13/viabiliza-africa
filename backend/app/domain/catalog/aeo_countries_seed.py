"""Catálogo SSoT e Motor Determinístico do Africa Economic Observatory (AEO) & Policy Intelligence Engine.

Calcula os 10 módulos de Policy Intelligence a partir dos indicadores macro/fiscais/monetários/dívida/ESG:
1. Macroeconomic Risk Score
2. Fiscal Sustainability Index
3. Monetary Stability Score
4. Debt Risk Index
5. Investment Attractiveness Score
6. Sector Opportunity Index (integrado com sadc_sector_intelligence)
7. National Competitiveness Index
8. Trade Performance Index
9. National ESG Index
10. Regulatory Intelligence (alertas oficiais curados)

Inclui ainda:
- Economic Scenario Engine (Base, Optimista, Pessimista)
- Policy Simulator auditável (choques de IVA, IRC, Taxa Directora, Câmbio e Tarifas)
- Reform Prioritization Engine (Top 10 reformas com impacto estimado no PIB, custo fiscal e prazo)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.domain.catalog.sadc_sector_intelligence import (
    SADC_COUNTRY_SECTOR_CATALOG,
    TAG_PROMOTED,
)


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return round(max(lo, min(hi, val)), 1)


def compute_policy_scores(row: dict[str, Any]) -> dict[str, Any]:
    """Calcula os 9 índices quantitativos (0–100, maior = melhor saúde/menor risco) + Composto AEO."""
    gdp_g = float(row.get("gdp_growth_pct") or 0.0)
    infl = float(row.get("inflation_pct") or 0.0)
    pol_r = float(row.get("policy_rate_pct") or 0.0)
    fisc_bal = float(row.get("fiscal_balance_gdp_pct") or 0.0)
    tax_rev = float(row.get("tax_revenue_gdp_pct") or 15.0)
    pub_debt = float(row.get("public_debt_gdp_pct") or 50.0)
    ext_debt = float(row.get("external_debt_gdp_pct") or 30.0)
    res_m = float(row.get("reserves_months_imports") or 3.0)
    fdi = float(row.get("fdi_gdp_pct") or 1.5)
    exp = float(row.get("exports_gdp_pct") or 25.0)
    imp = float(row.get("imports_gdp_pct") or 25.0)
    elec = float(row.get("electricity_access_pct") or 50.0)
    net = float(row.get("internet_users_pct") or 35.0)
    crp = float(row.get("country_risk_premium_pct") or 5.0)
    esg = float(row.get("esg_score") or 55.0)
    gov = float(row.get("governance_score") or 50.0)

    # 1. Macroeconomic Intelligence (Crescimento + Controlo Inflação + Reservas)
    macro_score = _clamp(48.0 + gdp_g * 5.2 - max(0.0, infl - 5.0) * 1.45 + min(18.0, res_m * 3.0))
    # 2. Fiscal Intelligence (Saldo Orçamental + Capacidade Tributária)
    fiscal_score = _clamp(62.0 + fisc_bal * 3.5 + min(22.0, tax_rev * 0.75))
    # 3. Monetary Intelligence (Ancoragem de Inflação + Taxa Real Positiva)
    real_rate = pol_r - infl
    monetary_score = _clamp(68.0 - max(0.0, infl - 4.0) * 1.6 + (6.0 if real_rate >= 0 else real_rate * 1.4))
    # 4. Debt Intelligence (Menor dívida pública e externa = maior resiliência)
    debt_score = _clamp(95.0 - pub_debt * 0.58 - ext_debt * 0.25)
    # 5. Investment Intelligence (IDE + Crescimento − Risco País)
    invest_score = _clamp(54.0 + min(24.0, fdi * 4.5) + gdp_g * 2.5 - crp * 2.8)
    # 6. Sector Opportunity Index (Diversificação & incentivos SADC)
    cc = str(row.get("country_code") or "AO").upper()
    sadc_entry = SADC_COUNTRY_SECTOR_CATALOG.get(cc) or {}
    sec_map = sadc_entry.get("sectors") or {}
    promoted_cnt = sum(1 for v in sec_map.values() if TAG_PROMOTED in (v.get("tags") or []))
    sector_score = _clamp(52.0 + min(28.0, promoted_cnt * 2.4) + gdp_g * 2.2)
    # 7. Competitiveness Intelligence (Energia + Digital + Governança)
    comp_score = _clamp(0.38 * elec + 0.34 * net + 0.28 * gov + 6.0)
    # 8. Trade Intelligence (Saldo Comercial % PIB + Abertura)
    trade_bal = exp - imp
    trade_score = _clamp(55.0 + trade_bal * 1.15 + min(20.0, exp * 0.38))
    # 9. ESG Intelligence
    esg_idx = _clamp(0.60 * esg + 0.40 * gov)

    overall = round(
        (
            macro_score * 0.16
            + fiscal_score * 0.12
            + monetary_score * 0.12
            + debt_score * 0.12
            + invest_score * 0.12
            + sector_score * 0.09
            + comp_score * 0.10
            + trade_score * 0.09
            + esg_idx * 0.08
        ),
        1,
    )

    if overall >= 72:
        band = "Baixo Risco / Alta Atractividade"
    elif overall >= 56:
        band = "Risco Moderado / Em Consolidação"
    elif overall >= 42:
        band = "Risco Elevado / Reformas Prioritárias"
    else:
        band = "Risco Crítico / Ajuste Estrutural"

    return {
        "overall_aeo_index": overall,
        "risk_band_pt": band,
        "macroeconomic_risk_score": macro_score,
        "fiscal_sustainability_index": fiscal_score,
        "monetary_stability_score": monetary_score,
        "debt_risk_index": debt_score,
        "investment_attractiveness_score": invest_score,
        "sector_opportunity_index": sector_score,
        "national_competitiveness_index": comp_score,
        "trade_performance_index": trade_score,
        "national_esg_index": esg_idx,
    }


def compute_economic_scenarios(row: dict[str, Any]) -> dict[str, Any]:
    """Economic Scenario Engine (Base, Optimista, Pessimista) para horizonte 3 anos."""
    g = float(row.get("gdp_growth_pct") or 3.0)
    infl = float(row.get("inflation_pct") or 10.0)
    debt = float(row.get("public_debt_gdp_pct") or 55.0)
    fisc = float(row.get("fiscal_balance_gdp_pct") or -2.0)
    rate = float(row.get("policy_rate_pct") or 12.0)
    return {
        "base": {
            "label_pt": "Cenário Base (Trajectória Actual)",
            "label_en": "Base Case (Current Path)",
            "gdp_growth_pct": round(g, 2),
            "inflation_pct": round(infl, 2),
            "policy_rate_pct": round(rate, 2),
            "public_debt_gdp_pct": round(debt, 1),
            "fiscal_balance_gdp_pct": round(fisc, 2),
            "fx_pressure": "Moderada" if infl < 15 else "Elevada",
        },
        "optimistic": {
            "label_pt": "Cenário Optimista (Aceleração de Reformas & IDE)",
            "label_en": "Upside Case (Reform Acceleration & FDI)",
            "gdp_growth_pct": round(g + 2.1, 2),
            "inflation_pct": round(max(2.0, infl * 0.76), 2),
            "policy_rate_pct": round(max(3.5, rate - 2.25), 2),
            "public_debt_gdp_pct": round(max(12.0, debt - 7.5), 1),
            "fiscal_balance_gdp_pct": round(fisc + 1.8, 2),
            "fx_pressure": "Estável / Apreciação",
        },
        "pessimistic": {
            "label_pt": "Cenário Pessimista (Choque Externo / Commodities)",
            "label_en": "Downside Case (External / Commodity Shock)",
            "gdp_growth_pct": round(g - 2.4, 2),
            "inflation_pct": round(infl * 1.28 + 1.5, 2),
            "policy_rate_pct": round(rate + 2.5, 2),
            "public_debt_gdp_pct": round(debt + 9.0, 1),
            "fiscal_balance_gdp_pct": round(fisc - 2.6, 2),
            "fx_pressure": "Forte Depreciação",
        },
    }


def build_default_top_reforms(row: dict[str, Any]) -> list[dict[str, Any]]:
    """Reform Prioritization Engine: Top 10 reformas estruturais ranqueadas por impacto no PIB e exequibilidade."""
    cc = str(row.get("country_code") or "AO").upper()
    name_pt = row.get("country_name_pt") or cc
    elec = float(row.get("electricity_access_pct") or 50.0)
    tax = float(row.get("tax_revenue_gdp_pct") or 15.0)
    debt = float(row.get("public_debt_gdp_pct") or 55.0)

    reforms = [
        {"rank": 1, "title_pt": f"Fiabilidade Energética & Redes Renováveis Industriais ({name_pt})", "gdp_impact_pp": 1.15 if elec < 65 else 0.70, "fiscal_cost": "Médio (PPP / DFI)", "horizon": "12–36 meses", "priority_score": 94},
        {"rank": 2, "title_pt": "Digitalização Aduaneira (Janela Única) & Corredores Logísticos SADC", "gdp_impact_pp": 0.95, "fiscal_cost": "Baixo", "horizon": "6–18 meses", "priority_score": 91},
        {"rank": 3, "title_pt": "Alargamento da Base Tributária & Formalização PME via Facturação Electrónica", "gdp_impact_pp": 0.85 if tax < 18 else 0.55, "fiscal_cost": "Baixo (Retorno Positivo)", "horizon": "6–24 meses", "priority_score": 89},
        {"rank": 4, "title_pt": "Substituição Selectiva de Importações Agro-Industriais & Crédito FADA/BNA", "gdp_impact_pp": 0.88, "fiscal_cost": "Moderado", "horizon": "12–30 meses", "priority_score": 87},
        {"rank": 5, "title_pt": "Aprofundamento do Mercado de Capitais & Privatizações em Bolsa (BODIVA/BVM/JSE)", "gdp_impact_pp": 0.74, "fiscal_cost": "Positivo (Receita OPV)", "horizon": "12–24 meses", "priority_score": 85},
        {"rank": 6, "title_pt": "Reperfilamento da Dívida Externa & Limites Fiscais Anti-Cíclicos", "gdp_impact_pp": 0.70 if debt > 60 else 0.45, "fiscal_cost": "Poupança de Juros", "horizon": "12–36 meses", "priority_score": 83},
        {"rank": 7, "title_pt": "Sistemas de Pagamentos Instantâneos, Open Banking & Inclusão Fintech", "gdp_impact_pp": 0.65, "fiscal_cost": "Baixo (Privado)", "horizon": "6–18 meses", "priority_score": 81},
        {"rank": 8, "title_pt": "Banda Larga Nacional, Fibra Óptica & Formação STEM/Técnica", "gdp_impact_pp": 0.62, "fiscal_cost": "Moderado", "horizon": "18–36 meses", "priority_score": 78},
        {"rank": 9, "title_pt": "Registo Predial Digital & Garantias Bancárias Móveis para PME", "gdp_impact_pp": 0.58, "fiscal_cost": "Baixo", "horizon": "12–24 meses", "priority_score": 76},
        {"rank": 10, "title_pt": "Certificação ESG / Carbono & Financiamento Climático Concessional (AfDB/IFC)", "gdp_impact_pp": 0.48, "fiscal_cost": "Baixo", "horizon": "12–24 meses", "priority_score": 73},
    ]
    return reforms


def simulate_policy_shock(
    country_row: dict[str, Any],
    *,
    new_vat_rate_pct: float | None = None,
    new_cit_rate_pct: float | None = None,
    policy_rate_delta_bps: float = 0.0,
    fx_depreciation_pct: float = 0.0,
    import_tariff_delta_pct: float = 0.0,
) -> dict[str, Any]:
    """Policy Simulator com modelo macro-fiscal auditável de elasticidades e multiplicador keynesiano."""
    base_vat = float(country_row.get("vat_rate_pct") or 14.0)
    base_cit = float(country_row.get("cit_rate_pct") or 25.0)
    base_gdp_g = float(country_row.get("gdp_growth_pct") or 3.0)
    base_infl = float(country_row.get("inflation_pct") or 10.0)
    base_tax_gdp = float(country_row.get("tax_revenue_gdp_pct") or 15.0)
    base_fisc_bal = float(country_row.get("fiscal_balance_gdp_pct") or -2.0)
    base_rate = float(country_row.get("policy_rate_pct") or 12.0)
    gdp_usd = float(country_row.get("gdp_usd_billions") or 50.0)
    imp_share = min(0.55, max(0.12, float(country_row.get("imports_gdp_pct") or 25.0) / 100.0))

    target_vat = base_vat if new_vat_rate_pct is None else max(0.0, min(30.0, float(new_vat_rate_pct)))
    target_cit = base_cit if new_cit_rate_pct is None else max(0.0, min(45.0, float(new_cit_rate_pct)))
    d_vat = target_vat - base_vat          # pontos percentuais (ex.: 10 - 14 = -4 pp)
    d_cit = target_cit - base_cit          # pp no IRC
    d_rate_pp = float(policy_rate_delta_bps) / 100.0
    d_fx = float(fx_depreciation_pct)
    d_tariff = float(import_tariff_delta_pct)

    # Pesos estruturais médios em economias africanas (IVA ~36% da receita tributária não-petrolífera, IRC ~24%)
    vat_share_of_tax = 0.36
    cit_share_of_tax = 0.24
    # Efeito compensatório de formalização (elasticidade Laffer moderada = 0.22 quando alíquota cai)
    formalization_offset = 0.22 if d_vat < 0 else 0.08
    vat_rev_delta_pct = (d_vat / max(1.0, base_vat)) * (1.0 - formalization_offset) * 100.0
    cit_rev_delta_pct = (d_cit / max(1.0, base_cit)) * (1.0 - 0.18) * 100.0

    # Impacto líquido na receita fiscal (% do PIB)
    tax_rev_delta_gdp_pp = base_tax_gdp * (
        vat_share_of_tax * (vat_rev_delta_pct / 100.0)
        + cit_share_of_tax * (cit_rev_delta_pct / 100.0)
        + 0.05 * (d_tariff / 10.0)
    )
    total_tax_rev_change_pct = (tax_rev_delta_gdp_pp / max(1.0, base_tax_gdp)) * 100.0

    # Multiplicador fiscal aberto: k = 1 / (1 - c*(1-t) + m) com c=0.72, m=imp_share
    mpc = 0.72
    open_multiplier = round(1.0 / (1.0 - mpc * (1.0 - min(0.35, base_tax_gdp / 100.0)) + imp_share), 2)

    # Choque no PIB real (pp): alívio fiscal estimula procura/investimento; subida de juros arrefece crédito
    fiscal_stimulus_pp = -tax_rev_delta_gdp_pp * open_multiplier * 0.45
    monetary_drag_pp = -0.32 * d_rate_pp
    fx_competitiveness_pp = 0.06 * d_fx - 0.04 * abs(d_fx)
    tariff_friction_pp = -0.11 * max(0.0, d_tariff)

    gdp_delta_pp = round(fiscal_stimulus_pp + monetary_drag_pp + fx_competitiveness_pp + tariff_friction_pp, 2)
    # Consumo privado reage directamente ao corte de IVA (pass-through ~0.75) e aos juros
    consumption_delta_pct = round(-0.75 * d_vat - 0.28 * d_rate_pp - 0.22 * max(0.0, d_fx) + 0.35 * max(0.0, gdp_delta_pp), 2)
    # Inflação: pass-through cambial (~0.32 em economias importadoras), IVA (0.45) e tarifas (0.20), travada pelos juros
    inflation_delta_pp = round(0.45 * d_vat + 0.32 * d_fx + 0.20 * d_tariff - 0.40 * d_rate_pp, 2)

    return {
        "country_code": country_row["country_code"],
        "country_name_pt": country_row["country_name_pt"],
        "inputs": {
            "base_vat_rate_pct": base_vat,
            "simulated_vat_rate_pct": round(target_vat, 2),
            "base_cit_rate_pct": base_cit,
            "simulated_cit_rate_pct": round(target_cit, 2),
            "policy_rate_delta_bps": round(float(policy_rate_delta_bps), 0),
            "fx_depreciation_pct": round(d_fx, 2),
            "import_tariff_delta_pct": round(d_tariff, 2),
        },
        "impacts": {
            "gdp_growth_before_pct": round(base_gdp_g, 2),
            "gdp_growth_after_pct": round(base_gdp_g + gdp_delta_pp, 2),
            "gdp_delta_pp": gdp_delta_pp,
            "gdp_usd_delta_billions": round(gdp_usd * (gdp_delta_pp / 100.0), 3),
            "tax_revenue_change_pct": round(total_tax_rev_change_pct, 2),
            "tax_revenue_gdp_delta_pp": round(tax_rev_delta_gdp_pp, 2),
            "fiscal_balance_after_gdp_pct": round(base_fisc_bal + tax_rev_delta_gdp_pp, 2),
            "household_consumption_delta_pct": consumption_delta_pct,
            "inflation_before_pct": round(base_infl, 2),
            "inflation_after_pct": round(max(0.5, base_infl + inflation_delta_pp), 2),
            "inflation_delta_pp": inflation_delta_pp,
            "policy_rate_after_pct": round(max(0.5, base_rate + d_rate_pp), 2),
        },
        "methodology": {
            "model_name": "ViabilizA+ Open-Economy Macro-Fiscal Elasticity Engine (v1.0)",
            "open_fiscal_multiplier": open_multiplier,
            "marginal_propensity_to_consume": mpc,
            "import_leakage_share": round(imp_share, 2),
            "vat_formalization_offset": formalization_offset,
            "equation_summary": (
                f"k = 1 / [1 - {mpc:.2f}×(1 - T) + {imp_share:.2f}] = {open_multiplier:.2f}x | "
                f"Δπ = 0,45·ΔIVA + 0,32·ΔFX + 0,20·ΔTarifa − 0,40·Δi"
            ),
        },
    }


def get_seed_aeo_countries() -> list[dict[str, Any]]:
    now_iso = datetime.now(timezone.utc).isoformat()
    base_list: list[dict[str, Any]] = [
        {"country_code": "AO", "iso3_code": "AGO", "country_name_pt": "Angola", "country_name_en": "Angola", "region_group": "SADC · PALOP", "currency": "AOA", "central_bank": "Banco Nacional de Angola (BNA)", "gdp_usd_billions": 115.2, "gdp_growth_pct": 3.1, "inflation_pct": 19.5, "policy_rate_pct": 19.5, "fiscal_balance_gdp_pct": -1.4, "tax_revenue_gdp_pct": 17.8, "public_debt_gdp_pct": 68.4, "external_debt_gdp_pct": 48.0, "reserves_months_imports": 6.4, "fdi_gdp_pct": -1.2, "exports_gdp_pct": 38.5, "imports_gdp_pct": 21.4, "electricity_access_pct": 48.5, "internet_users_pct": 39.3, "vat_rate_pct": 14.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 6.8, "esg_score": 52.0, "governance_score": 44.0},
        {"country_code": "ZA", "iso3_code": "ZAF", "country_name_pt": "África do Sul", "country_name_en": "South Africa", "region_group": "SADC", "currency": "ZAR", "central_bank": "South African Reserve Bank (SARB)", "gdp_usd_billions": 400.3, "gdp_growth_pct": 1.6, "inflation_pct": 4.4, "policy_rate_pct": 7.75, "fiscal_balance_gdp_pct": -4.6, "tax_revenue_gdp_pct": 26.8, "public_debt_gdp_pct": 74.1, "external_debt_gdp_pct": 40.5, "reserves_months_imports": 5.8, "fdi_gdp_pct": 1.4, "exports_gdp_pct": 32.8, "imports_gdp_pct": 31.2, "electricity_access_pct": 87.7, "internet_users_pct": 74.7, "vat_rate_pct": 15.0, "cit_rate_pct": 27.0, "country_risk_premium_pct": 3.1, "esg_score": 68.0, "governance_score": 65.0},
        {"country_code": "MZ", "iso3_code": "MOZ", "country_name_pt": "Moçambique", "country_name_en": "Mozambique", "region_group": "SADC · PALOP", "currency": "MZN", "central_bank": "Banco de Moçambique (BM)", "gdp_usd_billions": 22.4, "gdp_growth_pct": 4.3, "inflation_pct": 4.2, "policy_rate_pct": 12.75, "fiscal_balance_gdp_pct": -3.8, "tax_revenue_gdp_pct": 23.1, "public_debt_gdp_pct": 91.5, "external_debt_gdp_pct": 68.0, "reserves_months_imports": 4.1, "fdi_gdp_pct": 11.2, "exports_gdp_pct": 38.0, "imports_gdp_pct": 54.0, "electricity_access_pct": 33.2, "internet_users_pct": 21.2, "vat_rate_pct": 16.0, "cit_rate_pct": 32.0, "country_risk_premium_pct": 6.9, "esg_score": 50.0, "governance_score": 41.0},
        {"country_code": "BW", "iso3_code": "BWA", "country_name_pt": "Botswana", "country_name_en": "Botswana", "region_group": "SADC", "currency": "BWP", "central_bank": "Bank of Botswana (BoB)", "gdp_usd_billions": 20.4, "gdp_growth_pct": 3.2, "inflation_pct": 3.3, "policy_rate_pct": 2.15, "fiscal_balance_gdp_pct": -2.1, "tax_revenue_gdp_pct": 27.4, "public_debt_gdp_pct": 22.5, "external_debt_gdp_pct": 11.2, "reserves_months_imports": 7.8, "fdi_gdp_pct": 3.1, "exports_gdp_pct": 41.0, "imports_gdp_pct": 38.5, "electricity_access_pct": 75.9, "internet_users_pct": 77.3, "vat_rate_pct": 14.0, "cit_rate_pct": 22.0, "country_risk_premium_pct": 2.85, "esg_score": 69.0, "governance_score": 76.0},
        {"country_code": "ZM", "iso3_code": "ZMB", "country_name_pt": "Zâmbia", "country_name_en": "Zambia", "region_group": "SADC", "currency": "ZMW", "central_bank": "Bank of Zambia (BoZ)", "gdp_usd_billions": 29.8, "gdp_growth_pct": 4.5, "inflation_pct": 14.5, "policy_rate_pct": 14.0, "fiscal_balance_gdp_pct": -5.2, "tax_revenue_gdp_pct": 19.6, "public_debt_gdp_pct": 112.0, "external_debt_gdp_pct": 65.0, "reserves_months_imports": 3.8, "fdi_gdp_pct": 2.4, "exports_gdp_pct": 39.2, "imports_gdp_pct": 36.4, "electricity_access_pct": 47.8, "internet_users_pct": 31.2, "vat_rate_pct": 16.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 7.4, "esg_score": 55.0, "governance_score": 52.0},
        {"country_code": "NA", "iso3_code": "NAM", "country_name_pt": "Namíbia", "country_name_en": "Namibia", "region_group": "SADC", "currency": "NAD", "central_bank": "Bank of Namibia (BoN)", "gdp_usd_billions": 13.4, "gdp_growth_pct": 3.8, "inflation_pct": 4.3, "policy_rate_pct": 7.25, "fiscal_balance_gdp_pct": -3.4, "tax_revenue_gdp_pct": 28.9, "public_debt_gdp_pct": 64.2, "external_debt_gdp_pct": 29.0, "reserves_months_imports": 4.6, "fdi_gdp_pct": 9.8, "exports_gdp_pct": 44.5, "imports_gdp_pct": 52.0, "electricity_access_pct": 56.2, "internet_users_pct": 62.2, "vat_rate_pct": 15.0, "cit_rate_pct": 31.0, "country_risk_premium_pct": 4.1, "esg_score": 66.0, "governance_score": 67.0},
        {"country_code": "MU", "iso3_code": "MUS", "country_name_pt": "Maurícias", "country_name_en": "Mauritius", "region_group": "SADC", "currency": "MUR", "central_bank": "Bank of Mauritius (BoM)", "gdp_usd_billions": 14.9, "gdp_growth_pct": 4.9, "inflation_pct": 3.7, "policy_rate_pct": 4.0, "fiscal_balance_gdp_pct": -3.1, "tax_revenue_gdp_pct": 21.8, "public_debt_gdp_pct": 78.4, "external_debt_gdp_pct": 22.0, "reserves_months_imports": 11.4, "fdi_gdp_pct": 4.2, "exports_gdp_pct": 56.0, "imports_gdp_pct": 63.0, "electricity_access_pct": 100.0, "internet_users_pct": 75.5, "vat_rate_pct": 15.0, "cit_rate_pct": 15.0, "country_risk_premium_pct": 2.9, "esg_score": 74.0, "governance_score": 79.0},
        {"country_code": "TZ", "iso3_code": "TZA", "country_name_pt": "Tanzânia", "country_name_en": "Tanzania", "region_group": "SADC · EAC", "currency": "TZS", "central_bank": "Bank of Tanzania (BoT)", "gdp_usd_billions": 82.4, "gdp_growth_pct": 5.5, "inflation_pct": 3.1, "policy_rate_pct": 6.0, "fiscal_balance_gdp_pct": -2.9, "tax_revenue_gdp_pct": 12.8, "public_debt_gdp_pct": 46.5, "external_debt_gdp_pct": 31.0, "reserves_months_imports": 4.7, "fdi_gdp_pct": 2.1, "exports_gdp_pct": 18.2, "imports_gdp_pct": 21.5, "electricity_access_pct": 45.8, "internet_users_pct": 31.9, "vat_rate_pct": 18.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 5.2, "esg_score": 56.0, "governance_score": 53.0},
        {"country_code": "CD", "iso3_code": "COD", "country_name_pt": "R. D. do Congo", "country_name_en": "DR Congo", "region_group": "SADC", "currency": "CDF", "central_bank": "Banque Centrale du Congo (BCC)", "gdp_usd_billions": 72.1, "gdp_growth_pct": 5.8, "inflation_pct": 15.2, "policy_rate_pct": 25.0, "fiscal_balance_gdp_pct": -1.9, "tax_revenue_gdp_pct": 14.2, "public_debt_gdp_pct": 22.8, "external_debt_gdp_pct": 16.5, "reserves_months_imports": 2.6, "fdi_gdp_pct": 3.6, "exports_gdp_pct": 41.5, "imports_gdp_pct": 39.8, "electricity_access_pct": 21.5, "internet_users_pct": 27.2, "vat_rate_pct": 16.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 7.8, "esg_score": 44.0, "governance_score": 32.0},
        {"country_code": "MW", "iso3_code": "MWI", "country_name_pt": "Malawi", "country_name_en": "Malawi", "region_group": "SADC", "currency": "MWK", "central_bank": "Reserve Bank of Malawi", "gdp_usd_billions": 11.6, "gdp_growth_pct": 2.6, "inflation_pct": 27.5, "policy_rate_pct": 26.0, "fiscal_balance_gdp_pct": -7.8, "tax_revenue_gdp_pct": 14.9, "public_debt_gdp_pct": 82.0, "external_debt_gdp_pct": 41.0, "reserves_months_imports": 1.6, "fdi_gdp_pct": 1.5, "exports_gdp_pct": 14.2, "imports_gdp_pct": 31.0, "electricity_access_pct": 14.9, "internet_users_pct": 24.4, "vat_rate_pct": 16.5, "cit_rate_pct": 30.0, "country_risk_premium_pct": 8.4, "esg_score": 49.0, "governance_score": 46.0},
        {"country_code": "ZW", "iso3_code": "ZWE", "country_name_pt": "Zimbabué", "country_name_en": "Zimbabwe", "region_group": "SADC", "currency": "ZWG", "central_bank": "Reserve Bank of Zimbabwe", "gdp_usd_billions": 34.8, "gdp_growth_pct": 3.5, "inflation_pct": 18.0, "policy_rate_pct": 35.0, "fiscal_balance_gdp_pct": -1.8, "tax_revenue_gdp_pct": 15.8, "public_debt_gdp_pct": 94.0, "external_debt_gdp_pct": 62.0, "reserves_months_imports": 1.2, "fdi_gdp_pct": 1.8, "exports_gdp_pct": 24.5, "imports_gdp_pct": 30.2, "electricity_access_pct": 50.1, "internet_users_pct": 38.4, "vat_rate_pct": 15.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 9.1, "esg_score": 47.0, "governance_score": 35.0},
        {"country_code": "MG", "iso3_code": "MDG", "country_name_pt": "Madagáscar", "country_name_en": "Madagascar", "region_group": "SADC", "currency": "MGA", "central_bank": "Banky Foiben'i Madagasikara", "gdp_usd_billions": 16.5, "gdp_growth_pct": 4.2, "inflation_pct": 7.6, "policy_rate_pct": 10.5, "fiscal_balance_gdp_pct": -4.1, "tax_revenue_gdp_pct": 11.4, "public_debt_gdp_pct": 54.0, "external_debt_gdp_pct": 37.0, "reserves_months_imports": 4.5, "fdi_gdp_pct": 2.4, "exports_gdp_pct": 26.0, "imports_gdp_pct": 33.4, "electricity_access_pct": 36.1, "internet_users_pct": 20.6, "vat_rate_pct": 20.0, "cit_rate_pct": 20.0, "country_risk_premium_pct": 6.4, "esg_score": 53.0, "governance_score": 44.0},
        {"country_code": "SZ", "iso3_code": "SWZ", "country_name_pt": "Essuatíni", "country_name_en": "Eswatini", "region_group": "SADC", "currency": "SZL", "central_bank": "Central Bank of Eswatini", "gdp_usd_billions": 4.9, "gdp_growth_pct": 3.4, "inflation_pct": 4.2, "policy_rate_pct": 7.25, "fiscal_balance_gdp_pct": -2.4, "tax_revenue_gdp_pct": 27.1, "public_debt_gdp_pct": 41.2, "external_debt_gdp_pct": 18.0, "reserves_months_imports": 3.1, "fdi_gdp_pct": 1.6, "exports_gdp_pct": 45.0, "imports_gdp_pct": 48.0, "electricity_access_pct": 83.2, "internet_users_pct": 58.3, "vat_rate_pct": 15.0, "cit_rate_pct": 27.5, "country_risk_premium_pct": 4.5, "esg_score": 57.0, "governance_score": 48.0},
        {"country_code": "LS", "iso3_code": "LSO", "country_name_pt": "Lesoto", "country_name_en": "Lesotho", "region_group": "SADC", "currency": "LSL", "central_bank": "Central Bank of Lesotho", "gdp_usd_billions": 2.3, "gdp_growth_pct": 2.2, "inflation_pct": 5.5, "policy_rate_pct": 7.5, "fiscal_balance_gdp_pct": -1.2, "tax_revenue_gdp_pct": 34.0, "public_debt_gdp_pct": 58.0, "external_debt_gdp_pct": 42.0, "reserves_months_imports": 4.3, "fdi_gdp_pct": 1.8, "exports_gdp_pct": 46.0, "imports_gdp_pct": 78.0, "electricity_access_pct": 52.0, "internet_users_pct": 47.0, "vat_rate_pct": 15.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 4.9, "esg_score": 54.0, "governance_score": 51.0},
        {"country_code": "SC", "iso3_code": "SYC", "country_name_pt": "Seicheles", "country_name_en": "Seychelles", "region_group": "SADC", "currency": "SCR", "central_bank": "Central Bank of Seychelles", "gdp_usd_billions": 2.2, "gdp_growth_pct": 3.9, "inflation_pct": 1.8, "policy_rate_pct": 1.75, "fiscal_balance_gdp_pct": -0.9, "tax_revenue_gdp_pct": 29.8, "public_debt_gdp_pct": 59.0, "external_debt_gdp_pct": 28.0, "reserves_months_imports": 4.0, "fdi_gdp_pct": 11.4, "exports_gdp_pct": 78.0, "imports_gdp_pct": 81.0, "electricity_access_pct": 100.0, "internet_users_pct": 86.7, "vat_rate_pct": 15.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 3.8, "esg_score": 73.0, "governance_score": 74.0},
        {"country_code": "KM", "iso3_code": "COM", "country_name_pt": "Comores", "country_name_en": "Comoros", "region_group": "SADC", "currency": "KMF", "central_bank": "Banque Centrale des Comores", "gdp_usd_billions": 1.4, "gdp_growth_pct": 3.4, "inflation_pct": 3.2, "policy_rate_pct": 3.5, "fiscal_balance_gdp_pct": -3.3, "tax_revenue_gdp_pct": 13.5, "public_debt_gdp_pct": 34.0, "external_debt_gdp_pct": 29.0, "reserves_months_imports": 6.9, "fdi_gdp_pct": 0.9, "exports_gdp_pct": 12.5, "imports_gdp_pct": 35.0, "electricity_access_pct": 89.2, "internet_users_pct": 30.1, "vat_rate_pct": 10.0, "cit_rate_pct": 35.0, "country_risk_premium_pct": 6.2, "esg_score": 51.0, "governance_score": 43.0},
        # Potências Pan-Africanas & PALOP integradas
        {"country_code": "NG", "iso3_code": "NGA", "country_name_pt": "Nigéria", "country_name_en": "Nigeria", "region_group": "África Ocidental (ECOWAS)", "currency": "NGN", "central_bank": "Central Bank of Nigeria (CBN)", "gdp_usd_billions": 252.7, "gdp_growth_pct": 3.4, "inflation_pct": 27.5, "policy_rate_pct": 27.25, "fiscal_balance_gdp_pct": -4.4, "tax_revenue_gdp_pct": 9.8, "public_debt_gdp_pct": 49.5, "external_debt_gdp_pct": 21.0, "reserves_months_imports": 6.2, "fdi_gdp_pct": 0.8, "exports_gdp_pct": 14.5, "imports_gdp_pct": 16.0, "electricity_access_pct": 60.5, "internet_users_pct": 45.2, "vat_rate_pct": 7.5, "cit_rate_pct": 30.0, "country_risk_premium_pct": 6.5, "esg_score": 48.0, "governance_score": 42.0},
        {"country_code": "KE", "iso3_code": "KEN", "country_name_pt": "Quénia", "country_name_en": "Kenya", "region_group": "África Oriental (EAC)", "currency": "KES", "central_bank": "Central Bank of Kenya (CBK)", "gdp_usd_billions": 116.3, "gdp_growth_pct": 4.9, "inflation_pct": 4.8, "policy_rate_pct": 11.25, "fiscal_balance_gdp_pct": -4.7, "tax_revenue_gdp_pct": 16.4, "public_debt_gdp_pct": 69.8, "external_debt_gdp_pct": 35.5, "reserves_months_imports": 4.5, "fdi_gdp_pct": 1.6, "exports_gdp_pct": 12.1, "imports_gdp_pct": 19.8, "electricity_access_pct": 76.0, "internet_users_pct": 40.8, "vat_rate_pct": 16.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 4.9, "esg_score": 64.0, "governance_score": 56.0},
        {"country_code": "GH", "iso3_code": "GHA", "country_name_pt": "Gana", "country_name_en": "Ghana", "region_group": "África Ocidental (ECOWAS)", "currency": "GHS", "central_bank": "Bank of Ghana (BoG)", "gdp_usd_billions": 76.4, "gdp_growth_pct": 4.2, "inflation_pct": 21.2, "policy_rate_pct": 27.0, "fiscal_balance_gdp_pct": -4.2, "tax_revenue_gdp_pct": 14.5, "public_debt_gdp_pct": 79.0, "external_debt_gdp_pct": 42.0, "reserves_months_imports": 3.4, "fdi_gdp_pct": 2.1, "exports_gdp_pct": 34.5, "imports_gdp_pct": 33.2, "electricity_access_pct": 86.3, "internet_users_pct": 69.8, "vat_rate_pct": 15.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 6.2, "esg_score": 60.0, "governance_score": 58.0},
        {"country_code": "MA", "iso3_code": "MAR", "country_name_pt": "Marrocos", "country_name_en": "Morocco", "region_group": "África do Norte", "currency": "MAD", "central_bank": "Bank Al-Maghrib", "gdp_usd_billions": 152.4, "gdp_growth_pct": 3.7, "inflation_pct": 2.1, "policy_rate_pct": 2.75, "fiscal_balance_gdp_pct": -3.9, "tax_revenue_gdp_pct": 22.4, "public_debt_gdp_pct": 69.5, "external_debt_gdp_pct": 29.0, "reserves_months_imports": 5.4, "fdi_gdp_pct": 2.2, "exports_gdp_pct": 42.1, "imports_gdp_pct": 48.0, "electricity_access_pct": 100.0, "internet_users_pct": 90.7, "vat_rate_pct": 20.0, "cit_rate_pct": 20.0, "country_risk_premium_pct": 2.95, "esg_score": 69.0, "governance_score": 61.0},
        {"country_code": "EG", "iso3_code": "EGY", "country_name_pt": "Egipto", "country_name_en": "Egypt", "region_group": "África do Norte", "currency": "EGP", "central_bank": "Central Bank of Egypt (CBE)", "gdp_usd_billions": 380.0, "gdp_growth_pct": 3.6, "inflation_pct": 25.5, "policy_rate_pct": 27.25, "fiscal_balance_gdp_pct": -6.1, "tax_revenue_gdp_pct": 13.8, "public_debt_gdp_pct": 90.5, "external_debt_gdp_pct": 41.0, "reserves_months_imports": 5.9, "fdi_gdp_pct": 3.4, "exports_gdp_pct": 19.2, "imports_gdp_pct": 24.5, "electricity_access_pct": 100.0, "internet_users_pct": 72.2, "vat_rate_pct": 14.0, "cit_rate_pct": 22.5, "country_risk_premium_pct": 6.4, "esg_score": 57.0, "governance_score": 47.0},
        {"country_code": "CV", "iso3_code": "CPV", "country_name_pt": "Cabo Verde", "country_name_en": "Cabo Verde", "region_group": "PALOP · ECOWAS", "currency": "CVE", "central_bank": "Banco de Cabo Verde (BCV)", "gdp_usd_billions": 2.7, "gdp_growth_pct": 5.1, "inflation_pct": 2.4, "policy_rate_pct": 1.50, "fiscal_balance_gdp_pct": -2.5, "tax_revenue_gdp_pct": 20.5, "public_debt_gdp_pct": 109.0, "external_debt_gdp_pct": 74.0, "reserves_months_imports": 6.3, "fdi_gdp_pct": 5.4, "exports_gdp_pct": 48.0, "imports_gdp_pct": 61.5, "electricity_access_pct": 97.2, "internet_users_pct": 72.1, "vat_rate_pct": 15.0, "cit_rate_pct": 22.0, "country_risk_premium_pct": 4.9, "esg_score": 71.0, "governance_score": 73.0},
        {"country_code": "RW", "iso3_code": "RWA", "country_name_pt": "Ruanda", "country_name_en": "Rwanda", "region_group": "África Oriental (EAC)", "currency": "RWF", "central_bank": "National Bank of Rwanda (BNR)", "gdp_usd_billions": 14.8, "gdp_growth_pct": 6.9, "inflation_pct": 5.4, "policy_rate_pct": 6.50, "fiscal_balance_gdp_pct": -4.8, "tax_revenue_gdp_pct": 16.5, "public_debt_gdp_pct": 71.0, "external_debt_gdp_pct": 54.0, "reserves_months_imports": 4.8, "fdi_gdp_pct": 3.4, "exports_gdp_pct": 23.0, "imports_gdp_pct": 39.0, "electricity_access_pct": 61.0, "internet_users_pct": 34.4, "vat_rate_pct": 18.0, "cit_rate_pct": 28.0, "country_risk_premium_pct": 5.1, "esg_score": 67.0, "governance_score": 71.0},
        {"country_code": "SN", "iso3_code": "SEN", "country_name_pt": "Senegal", "country_name_en": "Senegal", "region_group": "África Ocidental (UEMOA)", "currency": "XOF", "central_bank": "BCEAO", "gdp_usd_billions": 33.8, "gdp_growth_pct": 6.2, "inflation_pct": 2.3, "policy_rate_pct": 3.50, "fiscal_balance_gdp_pct": -4.9, "tax_revenue_gdp_pct": 18.6, "public_debt_gdp_pct": 78.2, "external_debt_gdp_pct": 58.0, "reserves_months_imports": 4.4, "fdi_gdp_pct": 7.2, "exports_gdp_pct": 24.5, "imports_gdp_pct": 43.0, "electricity_access_pct": 71.5, "internet_users_pct": 60.0, "vat_rate_pct": 18.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 4.8, "esg_score": 61.0, "governance_score": 59.0},
        {"country_code": "CI", "iso3_code": "CIV", "country_name_pt": "Costa do Marfim", "country_name_en": "Cote d'Ivoire", "region_group": "África Ocidental (UEMOA)", "currency": "XOF", "central_bank": "BCEAO", "gdp_usd_billions": 86.9, "gdp_growth_pct": 6.4, "inflation_pct": 3.4, "policy_rate_pct": 3.50, "fiscal_balance_gdp_pct": -4.0, "tax_revenue_gdp_pct": 14.3, "public_debt_gdp_pct": 58.5, "external_debt_gdp_pct": 38.0, "reserves_months_imports": 4.5, "fdi_gdp_pct": 2.9, "exports_gdp_pct": 24.8, "imports_gdp_pct": 23.1, "electricity_access_pct": 73.0, "internet_users_pct": 42.0, "vat_rate_pct": 18.0, "cit_rate_pct": 25.0, "country_risk_premium_pct": 4.3, "esg_score": 59.0, "governance_score": 56.0},
        {"country_code": "CM", "iso3_code": "CMR", "country_name_pt": "Camarões", "country_name_en": "Cameroon", "region_group": "África Central (CEMAC)", "currency": "XAF", "central_bank": "BEAC", "gdp_usd_billions": 52.8, "gdp_growth_pct": 4.0, "inflation_pct": 4.5, "policy_rate_pct": 5.00, "fiscal_balance_gdp_pct": -1.4, "tax_revenue_gdp_pct": 13.5, "public_debt_gdp_pct": 43.0, "external_debt_gdp_pct": 29.0, "reserves_months_imports": 4.2, "fdi_gdp_pct": 1.8, "exports_gdp_pct": 18.5, "imports_gdp_pct": 20.1, "electricity_access_pct": 68.0, "internet_users_pct": 43.9, "vat_rate_pct": 19.25, "cit_rate_pct": 33.0, "country_risk_premium_pct": 5.6, "esg_score": 53.0, "governance_score": 45.0},
        {"country_code": "ET", "iso3_code": "ETH", "country_name_pt": "Etiópia", "country_name_en": "Ethiopia", "region_group": "África Oriental", "currency": "ETB", "central_bank": "National Bank of Ethiopia (NBE)", "gdp_usd_billions": 145.0, "gdp_growth_pct": 6.1, "inflation_pct": 19.0, "policy_rate_pct": 15.00, "fiscal_balance_gdp_pct": -2.8, "tax_revenue_gdp_pct": 8.4, "public_debt_gdp_pct": 39.0, "external_debt_gdp_pct": 22.0, "reserves_months_imports": 1.8, "fdi_gdp_pct": 2.7, "exports_gdp_pct": 8.0, "imports_gdp_pct": 16.2, "electricity_access_pct": 56.0, "internet_users_pct": 19.4, "vat_rate_pct": 15.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 7.5, "esg_score": 52.0, "governance_score": 44.0},
        {"country_code": "UG", "iso3_code": "UGA", "country_name_pt": "Uganda", "country_name_en": "Uganda", "region_group": "África Oriental (EAC)", "currency": "UGX", "central_bank": "Bank of Uganda (BoU)", "gdp_usd_billions": 55.6, "gdp_growth_pct": 5.8, "inflation_pct": 4.2, "policy_rate_pct": 10.00, "fiscal_balance_gdp_pct": -4.6, "tax_revenue_gdp_pct": 14.1, "public_debt_gdp_pct": 51.0, "external_debt_gdp_pct": 30.0, "reserves_months_imports": 3.4, "fdi_gdp_pct": 4.9, "exports_gdp_pct": 19.5, "imports_gdp_pct": 27.8, "electricity_access_pct": 48.0, "internet_users_pct": 27.0, "vat_rate_pct": 18.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 5.9, "esg_score": 54.0, "governance_score": 49.0},
        {"country_code": "GA", "iso3_code": "GAB", "country_name_pt": "Gabão", "country_name_en": "Gabon", "region_group": "África Central (CEMAC)", "currency": "XAF", "central_bank": "BEAC", "gdp_usd_billions": 21.3, "gdp_growth_pct": 3.1, "inflation_pct": 3.6, "policy_rate_pct": 5.00, "fiscal_balance_gdp_pct": -2.2, "tax_revenue_gdp_pct": 16.8, "public_debt_gdp_pct": 70.5, "external_debt_gdp_pct": 45.0, "reserves_months_imports": 3.9, "fdi_gdp_pct": 4.6, "exports_gdp_pct": 49.0, "imports_gdp_pct": 27.5, "electricity_access_pct": 92.8, "internet_users_pct": 71.9, "vat_rate_pct": 18.0, "cit_rate_pct": 30.0, "country_risk_premium_pct": 5.9, "esg_score": 58.0, "governance_score": 49.0},
    ]
    for row in base_list:
        row["policy_scores"] = compute_policy_scores(row)
        row["scenarios"] = compute_economic_scenarios(row)
        row["top_reforms"] = build_default_top_reforms(row)
        row["last_synced_at"] = now_iso
        row["source_provider"] = "World Bank Open Data + Central Banks / ViabilizA Curadoria"
    return base_list


def get_seed_regulatory_alerts() -> list[dict[str, Any]]:
    return [
        {
            "country_code": "AO",
            "category": "monetary_fx",
            "impact_level": "high",
            "title_pt": "BNA mantém vigilância sobre liquidez cambial e crédito sectorial ao sector produtivo (Aviso 10/2020)",
            "title_en": "BNA maintains FX liquidity guidance and concessional credit targets for real-sector production",
            "summary_pt": "Projectos agro-industriais e substitutos de importações mantêm prioridade no acesso a divisas e linhas bonificadas bancárias.",
            "summary_en": "Agro-industrial and import-substituting ventures retain priority access to FX allocation and bank credit lines.",
            "source_name": "Banco Nacional de Angola (BNA)",
            "source_url": "https://www.bna.ao",
            "published_date": "2026-11-18",
        },
        {
            "country_code": "AO",
            "category": "capital_markets",
            "impact_level": "high",
            "title_pt": "BODIVA & CMC reforçam regras de transparência para admissões no Mercado de Acções (MBA)",
            "title_en": "BODIVA & CMC reinforce disclosure rules for equity IPO admissions",
            "summary_pt": "Empresas elegíveis devem apresentar 3 anos de demonstrações financeiras auditadas e relatório de governação corporativa.",
            "summary_en": "Eligible issuers must submit 3 years of audited financials and corporate governance disclosures.",
            "source_name": "BODIVA / CMC Angola",
            "source_url": "https://www.bodiva.ao",
            "published_date": "2026-11-10",
        },
        {
            "country_code": "ZA",
            "category": "esg_governance",
            "impact_level": "medium",
            "title_pt": "JSE & King IV actualizam directrizes de reporte climático e transparência Scope 1/2",
            "title_en": "JSE & King IV update climate disclosure and Scope 1/2 reporting guidance",
            "summary_en": "Listed South African groups and cross-border SADC issuers face stricter sustainability assurance.",
            "summary_pt": "Grupos cotados na JSE e emissores SADC enfrentam requisitos mais exigentes de auditoria de sustentabilidade.",
            "source_name": "Johannesburg Stock Exchange (JSE)",
            "source_url": "https://www.jse.co.za",
            "published_date": "2026-11-04",
        },
        {
            "country_code": "MZ",
            "category": "trade_logistics",
            "impact_level": "medium",
            "title_pt": "Corredores de Maputo, Beira e Nacala aceleram facilitação aduaneira regional SADC",
            "title_en": "Maputo, Beira and Nacala corridors streamline SADC regional customs clearance",
            "summary_pt": "Redução de tempos fronteiriços melhora rentabilidade de exportações agrícolas e minerais na África Austral.",
            "summary_en": "Shorter border dwell times boost margins for agricultural and mineral exports across Southern Africa.",
            "source_name": "APIEX / BVM Moçambique",
            "source_url": "https://www.bvm.co.mz",
            "published_date": "2026-10-28",
        },
        {
            "country_code": "NG",
            "category": "fiscal_tax",
            "impact_level": "high",
            "title_pt": "Reforma Tributária & Digitalização Fiscal na Nigéria (SEC / CBN Framework)",
            "title_en": "Nigeria Tax Reform & Digital Revenue Administration (SEC / CBN)",
            "summary_pt": "Medidas para harmonizar impostos sobre empresas e ampliar a receita fiscal não-petrolífera.",
            "summary_en": "Measures aimed at harmonizing corporate taxes and broadening non-oil fiscal revenue.",
            "source_name": "CBN / SEC Nigeria",
            "source_url": "https://www.cbn.gov.ng",
            "published_date": "2026-10-20",
        },
    ]
