"""Country Packs SSoT (Angola, África do Sul, Moçambique, Namíbia, Botswana, Zâmbia & África).

Centraliza impostos societários, segurança social, banco central, autoridade tributária,
registo comercial, taxas soberanas / CAPM na moeda local vs USD e regimes de depreciação fiscal,
eliminando referências hardcoded angolanas em projectos internacionais.
"""

from __future__ import annotations

from typing import Any

COUNTRY_PACKS: dict[str, dict[str, Any]] = {
    "AO": {
        "code": "AO",
        "name_pt": "Angola",
        "name_en": "Angola",
        "currency": "AOA",
        "tax_authority": "AGT (Administração Geral Tributária)",
        "corporate_tax_name_pt": "Imposto Industrial",
        "corporate_tax_name_en": "Corporate Income Tax (Imposto Industrial)",
        "corporate_tax_rate_pct": 25.0,
        "payroll_tax_label_pt": "INSS (8% Patronal + 3% Trabalhador)",
        "payroll_tax_label_en": "INSS Social Security (8% Employer + 3% Employee)",
        "payroll_employer_pct": 8.0,
        "payroll_employee_pct": 3.0,
        "central_bank": "Banco Nacional de Angola (BNA)",
        "banking_notice_pt": "Aviso BNA 10/2020 · DSCR >= 1,20x",
        "banking_notice_en": "BNA Notice 10/2020 · DSCR >= 1.20x",
        "registry_agency": "Guichet Único da Empresa (GUE) / Conservatória",
        "investment_agency": "AIPEX",
        "accounting_standard_pt": "PGC Angolano (Decreto n.º 82/01)",
        "accounting_standard_en": "Angolan PGC (Decree No. 82/01)",
        "depreciation_statute_pt": "Decreto Presidencial n.º 207/15 (AGT)",
        "depreciation_statute_en": "Presidential Decree No. 207/15 (AGT)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 16.50,
        "sovereign_10y_yield_pct": 16.50,
        "erp_pct": 5.00,
        "crp_pct": 6.80,
        "beta_unlevered": 0.95,
        "prime_rate_pct": 19.50,
        "inflation_ref_pct": 18.0,
    },
    "ZA": {
        "code": "ZA",
        "name_pt": "África do Sul",
        "name_en": "South Africa",
        "currency": "ZAR",
        "tax_authority": "SARS (South African Revenue Service)",
        "corporate_tax_name_pt": "Imposto Corporativo (CIT — SARS)",
        "corporate_tax_name_en": "Corporate Income Tax (CIT — SARS)",
        "corporate_tax_rate_pct": 27.0,
        "payroll_tax_label_pt": "UIF (1% + 1%, tecto R17.712/mês) + SDL (1%)",
        "payroll_tax_label_en": "UIF (1% + 1% capped at R17,712/mo) + SDL (1%)",
        "payroll_employer_pct": 2.0,  # 1% UIF employer + 1% SDL
        "payroll_employee_pct": 1.0,  # 1% UIF employee
        "central_bank": "South African Reserve Bank (SARB)",
        "banking_notice_pt": "SARB Prudential Standards · King IV · JSE",
        "banking_notice_en": "SARB Prudential Standards · King IV · JSE",
        "registry_agency": "CIPC (Companies and Intellectual Property Commission)",
        "investment_agency": "InvestSA (dtic)",
        "accounting_standard_pt": "IFRS Pleno (Companies Act 71 of 2008)",
        "accounting_standard_en": "Full IFRS (Companies Act 71 of 2008)",
        "depreciation_statute_pt": "Income Tax Act 58/1962 (SARS Sec. 12C 40/20/20/20, Sec. 12B & Sec. 13 5%)",
        "depreciation_statute_en": "Income Tax Act 58/1962 (SARS Sec. 12C 40/20/20/20, Sec. 12B & Sec. 13 5%)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 8.64,  # SA 10Y ZAR government bond yield (Nov 2026)
        "sovereign_10y_yield_pct": 8.64,
        "erp_pct": 5.00,
        "crp_pct": 3.10,
        "beta_unlevered": 1.00,
        "prime_rate_pct": 10.75,
        "inflation_ref_pct": 4.8,
    },
    "MZ": {
        "code": "MZ",
        "name_pt": "Moçambique",
        "name_en": "Mozambique",
        "currency": "MZN",
        "tax_authority": "Autoridade Tributária de Moçambique (AT)",
        "corporate_tax_name_pt": "IRPC (Imposto sobre o Rendimento das Pessoas Colectivas)",
        "corporate_tax_name_en": "Corporate Tax (IRPC)",
        "corporate_tax_rate_pct": 32.0,
        "payroll_tax_label_pt": "INSS Moçambique (4% Patronal + 3% Trabalhador)",
        "payroll_tax_label_en": "INSS Mozambique (4% Employer + 3% Employee)",
        "payroll_employer_pct": 4.0,
        "payroll_employee_pct": 3.0,
        "central_bank": "Banco de Moçambique (BM)",
        "banking_notice_pt": "Aviso Banco de Moçambique · PGC-NIRF",
        "banking_notice_en": "Bank of Mozambique Prudential Rules · PGC-NIRF",
        "registry_agency": "BAU (Balcão de Atendimento Único) / Conservatória",
        "investment_agency": "APIEX Moçambique",
        "accounting_standard_pt": "PGC-NIRF (Decreto n.º 70/2009)",
        "accounting_standard_en": "PGC-NIRF (Decree No. 70/2009)",
        "depreciation_statute_pt": "Decreto n.º 72/2013 (AT Moçambique)",
        "depreciation_statute_en": "Decree No. 72/2013 (Mozambique Tax Authority)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 14.20,
        "sovereign_10y_yield_pct": 14.20,
        "erp_pct": 5.00,
        "crp_pct": 6.90,
        "beta_unlevered": 1.02,
        "prime_rate_pct": 17.50,
        "inflation_ref_pct": 6.2,
    },
    "NA": {
        "code": "NA",
        "name_pt": "Namíbia",
        "name_en": "Namibia",
        "currency": "NAD",
        "tax_authority": "NamRA (Namibia Revenue Agency)",
        "corporate_tax_name_pt": "Imposto Corporativo (NamRA)",
        "corporate_tax_name_en": "Corporate Income Tax (NamRA)",
        "corporate_tax_rate_pct": 31.0,
        "payroll_tax_label_pt": "SSC (0.9% + 0.9%) & VET Levy (1%)",
        "payroll_tax_label_en": "SSC (0.9% + 0.9%) & VET Levy (1%)",
        "payroll_employer_pct": 1.9,
        "payroll_employee_pct": 0.9,
        "central_bank": "Bank of Namibia (BoN)",
        "banking_notice_pt": "Bank of Namibia Prudential Guidelines",
        "banking_notice_en": "Bank of Namibia Prudential Guidelines",
        "registry_agency": "BIPA (Business and Intellectual Property Authority)",
        "investment_agency": "NIPDB",
        "accounting_standard_pt": "IFRS / Namibian GAAP",
        "accounting_standard_en": "IFRS / Namibian GAAP",
        "depreciation_statute_pt": "Income Tax Act 24/1981 (NamRA Sec. 17)",
        "depreciation_statute_en": "Income Tax Act 24/1981 (NamRA Sec. 17)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 9.40,
        "sovereign_10y_yield_pct": 9.40,
        "erp_pct": 5.00,
        "crp_pct": 4.10,
        "beta_unlevered": 1.00,
        "prime_rate_pct": 11.25,
        "inflation_ref_pct": 4.8,
    },
    "BW": {
        "code": "BW",
        "name_pt": "Botswana",
        "name_en": "Botswana",
        "currency": "BWP",
        "tax_authority": "BURS (Botswana Unified Revenue Service)",
        "corporate_tax_name_pt": "Imposto Corporativo (BURS)",
        "corporate_tax_name_en": "Corporate Income Tax (BURS)",
        "corporate_tax_rate_pct": 22.0,
        "payroll_tax_label_pt": "Encargos Laborais & Training Levy Botswana",
        "payroll_tax_label_en": "Botswana Employment & Training Levy",
        "payroll_employer_pct": 2.0,
        "payroll_employee_pct": 0.0,
        "central_bank": "Bank of Botswana (BoB)",
        "banking_notice_pt": "Bank of Botswana Prudential Framework",
        "banking_notice_en": "Bank of Botswana Prudential Framework",
        "registry_agency": "CIPA (Companies and Intellectual Property Authority)",
        "investment_agency": "BITC",
        "accounting_standard_pt": "IFRS Pleno (Companies Act Cap 42:01)",
        "accounting_standard_en": "Full IFRS (Companies Act Cap 42:01)",
        "depreciation_statute_pt": "Income Tax Act Botswana (BURS Capital Allowances)",
        "depreciation_statute_en": "Botswana Income Tax Act (BURS Capital Allowances)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 7.60,
        "sovereign_10y_yield_pct": 7.60,
        "erp_pct": 5.00,
        "crp_pct": 2.85,
        "beta_unlevered": 0.95,
        "prime_rate_pct": 6.50,
        "inflation_ref_pct": 3.8,
    },
    "ZM": {
        "code": "ZM",
        "name_pt": "Zâmbia",
        "name_en": "Zambia",
        "currency": "ZMW",
        "tax_authority": "ZRA (Zambia Revenue Authority)",
        "corporate_tax_name_pt": "Imposto Corporativo (ZRA)",
        "corporate_tax_name_en": "Corporate Income Tax (ZRA)",
        "corporate_tax_rate_pct": 30.0,
        "payroll_tax_label_pt": "NAPSA (5% + 5%) & NHIMA (1% + 1%)",
        "payroll_tax_label_en": "NAPSA (5% + 5%) & NHIMA (1% + 1%)",
        "payroll_employer_pct": 6.0,
        "payroll_employee_pct": 6.0,
        "central_bank": "Bank of Zambia (BoZ)",
        "banking_notice_pt": "Bank of Zambia Prudential Guidelines",
        "banking_notice_en": "Bank of Zambia Prudential Guidelines",
        "registry_agency": "PACRA (Patents and Companies Registration Agency)",
        "investment_agency": "ZDA",
        "accounting_standard_pt": "IFRS / IFRS for SMEs (ZiCA)",
        "accounting_standard_en": "IFRS / IFRS for SMEs (ZiCA)",
        "depreciation_statute_pt": "Income Tax Act Zambia (ZRA Capital Allowances)",
        "depreciation_statute_en": "Zambia Income Tax Act (ZRA Capital Allowances)",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 18.50,
        "sovereign_10y_yield_pct": 18.50,
        "erp_pct": 5.00,
        "crp_pct": 7.40,
        "beta_unlevered": 1.05,
        "prime_rate_pct": 22.0,
        "inflation_ref_pct": 11.5,
    },
}

_ALIASES = {
    "AO": "AO",
    "ANGOLA": "AO",
    "ZA": "ZA",
    "SOUTH AFRICA": "ZA",
    "ÁFRICA DO SUL": "ZA",
    "AFRICA DO SUL": "ZA",
    "MZ": "MZ",
    "MOÇAMBIQUE": "MZ",
    "MOCAMBIQUE": "MZ",
    "MOZAMBIQUE": "MZ",
    "NA": "NA",
    "NAMÍBIA": "NA",
    "NAMIBIA": "NA",
    "BW": "BW",
    "BOTSWANA": "BW",
    "ZM": "ZM",
    "ZÂMBIA": "ZM",
    "ZAMBIA": "ZM",
}


_LUSOPHONE_CODES = {"AO", "MZ", "CV", "ST", "GW"}


def get_country_official_language(country_code: str | None) -> str:
    """Devolve a língua de relatório alinhada ao idioma oficial do país ('pt' ou 'en')."""
    raw = (country_code or "AO").strip().upper()
    code = _ALIASES.get(raw, raw)
    return "pt" if code in _LUSOPHONE_CODES else "en"


def get_country_pack(country_code: str | None) -> dict[str, Any]:
    """Devolve o Country Pack completo (fallback estruturado IFRS/DFI para demais países)."""
    raw = (country_code or "AO").strip().upper()
    code = _ALIASES.get(raw, raw)
    official_lang = get_country_official_language(code)
    if code in COUNTRY_PACKS:
        pack = dict(COUNTRY_PACKS[code])
        pack.setdefault("official_language", official_lang)
        return pack
    return {
        "code": code,
        "name_pt": code,
        "name_en": code,
        "official_language": official_lang,
        "currency": "USD",
        "tax_authority": f"Autoridade Tributária Nacional ({code})",
        "corporate_tax_name_pt": "Imposto Corporativo (CIT)",
        "corporate_tax_name_en": "Corporate Income Tax (CIT)",
        "corporate_tax_rate_pct": 25.0,
        "payroll_tax_label_pt": "Segurança Social Obrigatória",
        "payroll_tax_label_en": "Statutory Social Security",
        "payroll_employer_pct": 5.0,
        "payroll_employee_pct": 3.0,
        "central_bank": f"Banco Central ({code})",
        "banking_notice_pt": "Normas Prudenciais & IFC PS",
        "banking_notice_en": "Central Bank Prudential Rules & IFC PS",
        "registry_agency": f"Registo Comercial ({code})",
        "investment_agency": f"Agência Nacional de Investimento ({code})",
        "accounting_standard_pt": "IFRS Pleno (IAS/IFRS)",
        "accounting_standard_en": "Full IFRS (IAS/IFRS)",
        "depreciation_statute_pt": f"IAS 16 / Regime Fiscal Nacional ({code})",
        "depreciation_statute_en": f"IAS 16 / National Tax Allowances ({code})",
        "rf_usd_pct": 4.25,
        "rf_local_pct": 9.50,
        "sovereign_10y_yield_pct": 9.50,
        "erp_pct": 5.00,
        "crp_pct": 5.20,
        "beta_unlevered": 1.00,
        "prime_rate_pct": 12.0,
        "inflation_ref_pct": 6.5,
    }


def compute_capm_wacc(
    *,
    country_code: str | None,
    currency: str | None,
    debt_ratio_pct: float,
    interest_rate_pct: float,
    tax_rate_pct: float | None = None,
    applied_wacc_pct: float | None = None,
) -> dict[str, Any]:
    """Calcula Ke, Kd pós-imposto e WACC CAPM coerentes com a moeda do fluxo de caixa."""
    pack = get_country_pack(country_code)
    ccy = (currency or pack["currency"]).strip().upper()
    is_usd_eur = ccy in ("USD", "EUR")
    rf_pct = float(pack["rf_usd_pct"] if is_usd_eur else pack["rf_local_pct"])
    erp_pct = float(pack["erp_pct"])
    crp_pct = 0.0 if not is_usd_eur else float(pack["crp_pct"])
    # Na moeda local, o prémio soberano já está embutido na yield local rf_local_pct (evita dupla contagem)
    tax_r = float(tax_rate_pct if tax_rate_pct is not None else pack["corporate_tax_rate_pct"])
    tax_dec = max(0.0, min(0.60, tax_r / 100.0))
    d_pct = max(0.0, min(100.0, float(debt_ratio_pct)))
    e_pct = 100.0 - d_pct
    d_over_e = (d_pct / max(1.0, e_pct)) if d_pct < 100.0 else 4.0
    beta_u = float(pack["beta_unlevered"])
    beta_l = beta_u * (1.0 + (1.0 - tax_dec) * d_over_e)
    ke_pct = rf_pct + beta_l * erp_pct + crp_pct
    kd_after_tax = max(0.0, float(interest_rate_pct)) * (1.0 - tax_dec)
    wacc_capm = (e_pct / 100.0) * ke_pct + (d_pct / 100.0) * kd_after_tax
    wacc_applied = float(applied_wacc_pct if applied_wacc_pct is not None else wacc_capm)

    sov_yield = float(pack["sovereign_10y_yield_pct"] if not is_usd_eur else pack["rf_usd_pct"])
    below_sovereign = wacc_applied < (sov_yield + 1.0) and not is_usd_eur
    below_bounds = wacc_applied < (min(ke_pct, kd_after_tax) - 0.25)
    warning_pt = None
    if below_bounds or below_sovereign:
        warning_pt = (
            f"WACC aplicado ({wacc_applied:.2f}%) é inconsistente com o CAPM/WACC calculado "
            f"({wacc_capm:.2f}% em {ccy}) ou está muito próximo da taxa soberana ({sov_yield:.2f}%)."
        )

    return {
        "country_code": pack["code"],
        "currency": ccy,
        "rf_pct": round(rf_pct, 2),
        "rf_basis": f"USD 10Y Treasury ({rf_pct:.2f}%)" if is_usd_eur else f"{pack['code']} 10Y Sovereign {ccy} ({rf_pct:.2f}%)",
        "erp_pct": round(erp_pct, 2),
        "crp_pct": round(crp_pct, 2),
        "beta_unlevered": round(beta_u, 2),
        "beta_levered": round(beta_l, 2),
        "ke_pct": round(ke_pct, 2),
        "kd_after_tax_pct": round(kd_after_tax, 2),
        "wacc_capm_pct": round(wacc_capm, 2),
        "wacc_applied_pct": round(wacc_applied, 2),
        "sovereign_10y_yield_pct": round(sov_yield, 2),
        "is_coherent": not (below_bounds or below_sovereign),
        "warning_pt": warning_pt,
    }
