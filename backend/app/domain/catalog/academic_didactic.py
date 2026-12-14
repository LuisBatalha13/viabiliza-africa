"""Motor Pedagógico SSoT Bilingue (PT/EN) & Pan-Africano para o Relatório Académico & Universitário."""

from __future__ import annotations

from typing import Any

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics
from app.domain.catalog.economic_context import compute_economic_impact_metrics
from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue

# Parâmetros indicativos CAPM & Soberanos por mercado universitário africano (uso didáctico)
_COUNTRY_CAPM_DEFAULTS: dict[str, dict[str, Any]] = {
    "AO": {
        "country_name_pt": "Angola",
        "country_name_en": "Angola",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 6.80,
        "beta_unlevered": 0.95,
        "inflation_ref_pct": 18.0,
        "reg_ref": ("Banco Nacional de Angola (BNA) & PGC", "BNA Notice 10/2020 · Angolan PGC Decree 82/01 · PRODESI", "Condições prudenciais (DSCR >= 1.20x), Balanço PGC e substituição de importações."),
    },
    "ZA": {
        "country_name_pt": "África do Sul",
        "country_name_en": "South Africa",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 3.10,
        "beta_unlevered": 1.00,
        "inflation_ref_pct": 4.8,
        "reg_ref": ("King IV & SARB / JSE Framework", "IFRS (IAS 16/36/41) · King IV Governance · SARB Prudential", "Corporate governance, IFRS financial reporting & JSE project finance standards."),
    },
    "NG": {
        "country_name_pt": "Nigéria",
        "country_name_en": "Nigeria",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 6.50,
        "beta_unlevered": 1.05,
        "inflation_ref_pct": 24.0,
        "reg_ref": ("CBN, CAMA 2020 & NGX Framework", "IFRS · Companies and Allied Matters Act (CAMA) · CBN / AfDB", "Corporate valuation under high inflation (Fisher parity), CBN debt coverage & infrastructure PPP."),
    },
    "KE": {
        "country_name_pt": "Quénia",
        "country_name_en": "Kenya",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 4.90,
        "beta_unlevered": 1.00,
        "inflation_ref_pct": 6.2,
        "reg_ref": ("CBK, CMA & Nairobi Securities Exchange", "IFRS · Kenya PPP Act 2021 · CBK Prudential Guidelines", "East African commercial feasibility, PPP procurement & IFC ESG standards."),
    },
    "GH": {
        "country_name_pt": "Gana",
        "country_name_en": "Ghana",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 6.20,
        "beta_unlevered": 1.00,
        "inflation_ref_pct": 16.0,
        "reg_ref": ("Bank of Ghana & Ghana Investment Promotion", "IFRS · Bank of Ghana Act · ECOWAS Investment Rules", "West African enterprise appraisal, FX risk sensitivity & debt sustainability."),
    },
    "NA": {
        "country_name_pt": "Namíbia",
        "country_name_en": "Namibia",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 4.10,
        "beta_unlevered": 1.00,
        "inflation_ref_pct": 4.8,
        "reg_ref": ("Bank of Namibia (BoN) & NSX / NIPDB", "IFRS · Namibian GAAP · NamRA Tax · Namibia PPP Act 4/2017", "CMA NAD 1:1 ZAR parity, critical minerals/green hydrogen & Walvis Bay corridor valuation."),
    },
    "BW": {
        "country_name_pt": "Botswana",
        "country_name_en": "Botswana",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 2.85,
        "beta_unlevered": 0.95,
        "inflation_ref_pct": 3.8,
        "reg_ref": ("Bank of Botswana (BoB) & BSE / BDC / BITC", "IFRS · Companies Act Cap 42:01 · BURS · SEZA/IFSC", "Investment-grade BWP cost of capital, citizen economic empowerment & mineral beneficiation."),
    },
    "ZM": {
        "country_name_pt": "Zâmbia",
        "country_name_en": "Zambia",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 7.40,
        "beta_unlevered": 1.05,
        "inflation_ref_pct": 11.5,
        "reg_ref": ("Bank of Zambia (BoZ) & LuSE / ZDA", "IFRS · ZRA Corporate Tax · ZDA MFEZ Incentives · PPP Act 2023", "Copper-belt industrial CAPM spread, ZMW inflation parity & agricultural farm-block appraisal."),
    },
    "MZ": {
        "country_name_pt": "Moçambique",
        "country_name_en": "Mozambique",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 6.90,
        "beta_unlevered": 1.02,
        "inflation_ref_pct": 6.2,
        "reg_ref": ("Banco de Moçambique (BM) & BVM / APIEX", "PGC-NIRF (Decree 70/2009) · Código IRPC · PPP Law 15/2011", "SADC logistics corridors (Maputo/Beira/Nacala), LNG anchor chains & CBF tax incentives."),
    },
    "CV": {
        "country_name_pt": "Cabo Verde",
        "country_name_en": "Cabo Verde",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 4.90,
        "beta_unlevered": 0.92,
        "inflation_ref_pct": 2.8,
        "reg_ref": ("Banco de Cabo Verde (BCV) & BVC / AGMVM", "SNCRF · Regime Fiscal BVC & Obrigações Azuis/ESG", "EUR-pegged CVE stability, Blue Economy bonds, tourism & digital islands Hub."),
    },
    "MA": {
        "country_name_pt": "Marrocos",
        "country_name_en": "Morocco",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 2.95,
        "beta_unlevered": 0.95,
        "inflation_ref_pct": 3.0,
        "reg_ref": ("Bank Al-Maghrib & AMMC / Casablanca Stock Exchange", "CGNC / IFRS · Casablanca Finance City (CFC)", "Industrial nearshoring, automotive/aerospace corridors & Casablanca Stock Exchange liquidity."),
    },
    "EG": {
        "country_name_pt": "Egipto",
        "country_name_en": "Egypt",
        "rf_pct": 4.25,
        "erp_pct": 5.00,
        "crp_pct": 7.80,
        "beta_unlevered": 1.04,
        "inflation_ref_pct": 18.0,
        "reg_ref": ("Central Bank of Egypt (CBE) & FRA / EGX", "EAS / IFRS · Suez Canal Economic Zone (SCZone)", "Large domestic consumer market, fintech/industrial scale & EGX capital market depth."),
    },
}


def _num(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def build_academic_pedagogical_pack(
    data: ReportDataBundle,
    *,
    include_teacher_guide: bool = True,
) -> dict[str, Any]:
    """Constrói memória de cálculo passo-a-passo (PT/EN), CAPM/Fisher, glossário, caso e gabarito."""
    p = data.project
    cf = data.cash_flows or {}
    s = data.indicators_summary or {}
    assump = data.assumptions or {}
    fx = float(data.exchange_rate or 1.0)
    ccy = data.report_currency or p.currency or "AOA"
    lang = normalize_report_lang(getattr(data, "report_language", "pt"))
    country_code = (getattr(p, "country", "AO") or "AO").upper().strip()
    horizon = max(1, int(p.horizon_years or 5))

    def _m(base_val: Any) -> str:
        return f"{_num(base_val) * fx:,.2f} {ccy}"

    def _mc(base_val: Any) -> str:
        v = _num(base_val) * fx
        av = abs(v)
        sign = "-" if v < 0 else ""
        if av >= 1_000_000_000:
            return f"{sign}{av / 1_000_000_000:.2f}B {ccy}"
        if av >= 1_000_000:
            return f"{sign}{av / 1_000_000:.2f}M {ccy}"
        return f"{sign}{av:,.0f} {ccy}"

    capex = _num(cf.get("capex_initial"), _num(data.capex_total, _num(p.investment_amount)))
    nfm0 = _num(cf.get("nfm_initial") if cf.get("nfm_initial") is not None else s.get("nfm_initial"), 0.0)
    i0 = _num(
        cf.get("global_investment_i0") if cf.get("global_investment_i0") is not None else s.get("initial_investment"),
        capex + nfm0,
    )
    wacc_pct = _num(s.get("discount_rate") or p.discount_rate or assump.get("discount_rate"), 12.0)
    wacc = max(0.001, wacc_pct / 100.0)
    vpl = _num(s.get("vpl"), 0.0)
    tir = s.get("tir")
    tir_str = f"{float(tir):.2f}%" if tir is not None else "N/A"
    dscr_min = s.get("dscr_min")
    dscr_str = (
        f"{float(dscr_min):.2f}x"
        if dscr_min is not None
        else trilingue(lang, "N/A (0% dívida)", "N/A (0% debt)", "N/D (0% dette)")
    )
    payback = (
        s.get("payback_discounted_years")
        if s.get("payback_discounted_years") is not None
        else (s.get("payback_discounted") or s.get("payback_years"))
    )
    unit_yrs = trilingue(lang, "anos", "years", "ans")
    pb_str = f"{float(payback):.1f} {unit_yrs}" if payback is not None else f"> {horizon} {unit_yrs}"
    il_val = _num(s.get("pi") or s.get("profitability_index"), (vpl + i0) / i0 if i0 > 0 else 0.0)

    # Derivação didáctica CAPM (Damodaran Sovereign CRP) & Equação de Fisher coerente com a moeda
    from app.domain.catalog.country_packs import compute_capm_wacc, get_country_pack

    c_pack = get_country_pack(country_code)
    capm_ref = _COUNTRY_CAPM_DEFAULTS.get(
        country_code,
        {
            "country_name_pt": c_pack["name_pt"],
            "country_name_en": c_pack["name_en"],
            "rf_pct": c_pack["rf_usd_pct"],
            "erp_pct": c_pack["erp_pct"],
            "crp_pct": c_pack["crp_pct"],
            "beta_unlevered": c_pack["beta_unlevered"],
            "inflation_ref_pct": c_pack["inflation_ref_pct"],
            "reg_ref": (
                f"{c_pack['central_bank']} & {c_pack['tax_authority']}",
                f"{c_pack['accounting_standard_en']} · {c_pack['banking_notice_en']}",
                "Cross-border corporate valuation, sovereign CRP & IFRS compliance.",
            ),
        },
    )
    debt_ratio_pct = max(0.0, min(100.0, _num(s.get("debt_ratio") or assump.get("debt_ratio"), 40.0)))
    tax_rate_pct = max(0.0, min(60.0, _num(assump.get("tax_rate"), c_pack["corporate_tax_rate_pct"])))
    inflation_pct = max(0.0, _num(assump.get("inflation_rate"), capm_ref["inflation_ref_pct"]))
    kd_pre = max(0.0, _num(assump.get("interest_rate"), 15.0))
    capm_res = compute_capm_wacc(
        country_code=country_code,
        currency=ccy,
        debt_ratio_pct=debt_ratio_pct,
        interest_rate_pct=kd_pre,
        tax_rate_pct=tax_rate_pct,
        applied_wacc_pct=wacc_pct,
    )
    beta_levered = capm_res["beta_levered"]
    ke_usd_pct = capm_res["ke_pct"]
    kd_after_tax = capm_res["kd_after_tax_pct"]
    wacc_real_pct = (((1.0 + wacc) / (1.0 + inflation_pct / 100.0)) - 1.0) * 100.0

    capm_breakdown = {
        "country_code": country_code,
        "currency": ccy,
        "country_label": trilingue(lang, c_pack["name_pt"], c_pack["name_en"], c_pack.get("name_fr", c_pack["name_en"])),
        "rf_pct": capm_res["rf_pct"],
        "rf_basis": capm_res["rf_basis"],
        "erp_pct": capm_res["erp_pct"],
        "crp_pct": capm_res["crp_pct"],
        "beta_unlevered": capm_res["beta_unlevered"],
        "beta_levered": beta_levered,
        "ke_usd_pct": ke_usd_pct,
        "ke_pct": ke_usd_pct,
        "kd_after_tax_pct": kd_after_tax,
        "wacc_capm_pct": capm_res["wacc_capm_pct"],
        "wacc_nominal_pct": round(wacc_pct, 2),
        "inflation_pct": round(inflation_pct, 2),
        "wacc_real_pct": round(wacc_real_pct, 2),
        "sovereign_10y_yield_pct": capm_res["sovereign_10y_yield_pct"],
        "is_coherent": capm_res["is_coherent"],
        "warning_pt": capm_res["warning_pt"],
    }

    years = cf.get("years") or list(range(horizon + 1))
    fcff_arr = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
    ebitda_arr = cf.get("ebitda") or []
    rev_arr = cf.get("revenue") or []
    cfads_arr = cf.get("cfads") or []
    ds_arr = cf.get("debt_service") or []

    discounting_schedule: list[dict[str, Any]] = []
    cum_pv = -i0
    discounting_schedule.append(
        {
            "year": 0,
            "fcff": -i0,
            "discount_factor": 1.0,
            "pv": -i0,
            "cum_pv": cum_pv,
            "formula_note": trilingue(lang, "Investimento Inicial (-I0)", "Initial Outlay (-I0)", "Investissement Initial (-I0)"),
        }
    )
    for idx, y in enumerate(years):
        yr = int(y)
        if yr <= 0:
            continue
        fcff_t = _num(fcff_arr[idx] if idx < len(fcff_arr) else 0.0)
        df = 1.0 / ((1.0 + wacc) ** yr)
        pv = fcff_t * df
        cum_pv += pv
        discounting_schedule.append(
            {
                "year": yr,
                "fcff": fcff_t,
                "discount_factor": df,
                "pv": pv,
                "cum_pv": cum_pv,
                "formula_note": f"1 / (1 + {wacc:.2f})^{yr} = {df:.4f}",
            }
        )

    recomputed_vpl = cum_pv
    rev_y1 = _num(rev_arr[1] if len(rev_arr) > 1 else assump.get("annual_revenue_year1"), 0.0)
    ebitda_y1 = _num(ebitda_arr[1] if len(ebitda_arr) > 1 else 0.0)
    cfads_y1 = _num(cfads_arr[1] if len(cfads_arr) > 1 else ebitda_y1)
    ds_y1 = _num(ds_arr[1] if len(ds_arr) > 1 else 0.0)

    diag = data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
        sector=p.sector,
        dossier=getattr(p, "bankable_dossier", None),
        cash_flows=cf,
        indicators_summary=s,
        assumptions=assump,
        cost_items=data.cost_items,
        province=getattr(p, "company_province", None),
    )
    eco = compute_economic_impact_metrics(
        sector=p.sector,
        product_name=getattr(p, "company_activity", None) or p.name,
        cash_flows=cf,
        indicators_summary=s,
        cost_items=data.cost_items,
        bankable_diagnostics=diag,
        exchange_rate=fx,
        language=lang,
        country=country_code,
    )

    c_lbl_en = capm_ref["country_name_en"]
    c_lbl_pt_ref = capm_ref["country_name_pt"]
    c_lbl_fr_ref = c_pack.get("name_fr", c_lbl_en)
    reg_author_early = capm_ref["reg_ref"][0]
    acc_std_en = "IFRS / PGC" if c_lbl_en == "Angola" else "IFRS / National GAAP"
    acc_std_pt = "PGC/IFRS" if c_lbl_en == "Angola" else "IFRS / Normativo Nacional"
    acc_std_fr = "PGC/IFRS" if c_lbl_en == "Angola" else "IFRS / Référentiel National"

    if lang == "en":
        formulas_walkthrough = [
            {
                "topic": "1. Global Investment (I0)",
                "formula": "I0 = CAPEX + NFM0",
                "variables": "CAPEX = Fixed assets outlay; NFM0 = Initial Net Working Capital requirement (cash cycle).",
                "substitution": f"I0 = {_m(capex)} + {_m(nfm0)} = {_m(i0)}",
                "pedagogical_note": "Common classroom trap: omitting initial working capital (NFM0) at t=0 understates the true funding requirement.",
            },
            {
                "topic": "2. Net Present Value (NPV / VAL)",
                "formula": "NPV = -I0 + Σ [ FCFF_t / (1 + WACC)^t ]",
                "variables": f"FCFF_t = Unlevered Free Cash Flow to the Firm in year t; WACC = {wacc_pct:.2f}%.",
                "substitution": f"NPV = -{_mc(i0)} + Σ(PV_t) = {_m(vpl)} (Step-by-step audit: {_m(recomputed_vpl)})",
                "pedagogical_note": "When NPV > 0, the project creates economic value above the risk-adjusted opportunity cost of capital.",
            },
            {
                "topic": "3. IRR & Profitability Index (PI)",
                "formula": "0 = -I0 + Σ [ FCFF_t / (1 + IRR)^t ]  |  PI = (NPV + I0) / I0",
                "variables": "IRR = Discount rate equating NPV to 0; PI = Present Value generated per unit invested.",
                "substitution": f"IRR = {tir_str} (vs WACC {wacc_pct:.2f}%)  |  PI = ({_mc(vpl)} + {_mc(i0)}) / {_mc(i0)} = {il_val:.2f}x",
                "pedagogical_note": "Always benchmark IRR against WACC: IRR > WACC confirms positive economic spread.",
            },
            {
                "topic": "4. CAPM Cost of Equity & Fisher Real Rate",
                "formula": "Ke = Rf + βL×ERP + CRP  |  r_real = [(1 + WACC) / (1 + π)] - 1",
                "variables": f"Market {capm_breakdown['country_label']}: Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%, π={inflation_pct:.1f}%.",
                "substitution": f"Ke({ccy}) = {ke_usd_pct:.2f}% | Kd(1-T) = {kd_after_tax:.2f}% | WACC CAPM = {capm_breakdown['wacc_capm_pct']:.2f}% | Real WACC (Fisher) = {wacc_real_pct:.2f}%",
                "pedagogical_note": f"Vital across African capital markets ({c_lbl_en}, regional peers): never mix nominal cash flows with a real discount rate.",
            },
            {
                "topic": "5. Debt Coverage Ratio (DSCR)",
                "formula": "DSCR_t = CFADS_t / Debt_Service_t = CFADS_t / (Principal_t + Interest_t)",
                "variables": "CFADS = EBITDA - Cash Taxes - ΔNWC (Cash Flow Available for Debt Service).",
                "substitution": (
                    f"Year 1: {_mc(cfads_y1)} / {_mc(ds_y1)} = {(cfads_y1 / ds_y1):.2f}x | Horizon Min: {dscr_str}"
                    if ds_y1 > 0
                    else f"Year 1 CFADS = {_mc(cfads_y1)} | Unlevered (0% debt financing)."
                ),
                "pedagogical_note": "A venture can show NPV > 0 over 10 years yet breach DSCR < 1.25x in Year 1 unless a grace period or longer tenor is structured.",
            },
            {
                "topic": "6. Gross Value Added (GVA / VAB) & FX Savings",
                "formula": "GVA = Payroll + Taxes + EBITDA  |  Net FX Savings = Gross Import Subst. - Imported Inputs",
                "variables": "Quantifies national income retained in the host country and net balance-of-payments relief.",
                "substitution": f"GVA ({horizon}Y) = {_m(eco['vab_total'])} ({eco['vab_over_rev_pct']:.1f}% rev.) | Net FX = {_m(eco['net_fx_savings'])}",
                "pedagogical_note": "Private sponsors look at Net Income/IRR; DFIs (IFC, AfDB, BDA) and Ministries also require GVA, jobs and net FX generation.",
            },
        ]
        didactic_callouts = [
            {
                "title": "Key Concept 1: Accounting Profit ≠ Free Cash Flow (FCFF)",
                "body": f"Under {acc_std_en}, depreciation lowers Accounting Net Income without consuming cash. Valuation starts from EBITDA, deducts cash taxes and increases in Net Working Capital (ΔNWC) to arrive at CFADS and FCFF.",
            },
            {
                "title": "Key Concept 2: Why Debt Service is Excluded from FCFF",
                "body": "FCFF measures the unlevered operating asset merit. Capital structure cost (debt + equity) is already priced inside the WACC denominator; interest and principal appear in FCFE and DSCR.",
            },
            {
                "title": "Key Concept 3: Sovereign Risk (CRP) & Nominal-Real Consistency",
                "body": "Across African emerging markets, analysts decompose Ke via Damodaran's Country Risk Premium (CRP) and reconcile nominal local-currency inflation via the Fisher equation before discounting.",
            },
            {
                "title": "Key Concept 4: Deterministic Sensitivity vs. Monte Carlo",
                "body": "Tornado sensitivity shifts one driver at a time (ceteris paribus), whereas Monte Carlo varies revenue, OPEX and discount rates jointly across thousands of trials to quantify P(NPV > 0).",
            },
        ]
        glossary = [
            ("CAPEX", "Capital Expenditure", "Long-term investment in property, plant, equipment and intangibles."),
            ("OPEX", "Operational Expenditure", "Recurring costs to run operations (staff, raw materials, energy, maintenance)."),
            ("NWC / NFM0", "Net Working Capital", "Capital tied up in inventory and receivables net of trade payables."),
            ("EBITDA", "Earnings Before Interest, Taxes, Depr. & Amort.", "Core operating cash proxy prior to tax, financing and depreciation."),
            ("CFADS", "Cash Flow Available for Debt Service", "Cash available in each period to pay debt principal and interest."),
            ("FCFF / FCFE", "Free Cash Flow to Firm / Equity", "Cash flow belonging to all capital providers (FCFF) vs shareholders only (FCFE)."),
            ("WACC / CAPM", "Weighted Average Cost of Capital", "Blended return hurdle combining cost of equity (Rf + β·ERP + CRP) and after-tax debt."),
            ("NPV / VAL", "Net Present Value", "Sum of discounted future FCFF minus initial investment I0."),
            ("IRR / TIR", "Internal Rate of Return", "Discount rate at which project NPV equals zero."),
            ("DSCR", "Debt Service Coverage Ratio", f"CFADS / Debt Service; typical DFI & {reg_author_early} benchmark > 1.20x–1.25x."),
            ("GVA / VAB", "Gross Value Added", "Economic wealth created locally (Wages + Taxes + Operating Surplus)."),
            ("ENPV / EIRR", "Economic NPV / IRR (CBA)", "Social cost-benefit return adjusting for shadow prices and public externalities."),
            ("MOIC", "Multiple on Invested Capital", "Total equity cash/exit value realized divided by initial equity invested."),
            ("ESG (IFC PS1–PS8)", "Environmental, Social & Governance", "International Finance Corporation sustainability standards for bankable finance."),
        ]
    elif lang == "fr":
        formulas_walkthrough = [
            {
                "topic": "1. Investissement Global (I0)",
                "formula": "I0 = CAPEX + BFR0",
                "variables": "CAPEX = Dépenses d'immobilisations initiales ; BFR0 = Besoin en Fonds de Roulement initial (cycle de trésorerie).",
                "substitution": f"I0 = {_m(capex)} + {_m(nfm0)} = {_m(i0)}",
                "pedagogical_note": "Piège académique courant : omettre le besoin en fonds de roulement initial (BFR0) à t=0 sous-estime le besoin réel de financement.",
            },
            {
                "topic": "2. Valeur Actuelle Nette (VAN / NPV)",
                "formula": "VAN = -I0 + Σ [ FCFF_t / (1 + CMPC)^t ]",
                "variables": f"FCFF_t = Flux de Trésorerie Disponible pour l'Entreprise (désendetté) à l'année t ; CMPC/WACC = {wacc_pct:.2f}%.",
                "substitution": f"VAN = -{_mc(i0)} + Σ(VA_t) = {_m(vpl)} (Vérification algébrique : {_m(recomputed_vpl)})",
                "pedagogical_note": "Lorsque VAN > 0, le projet crée de la valeur économique nette au-delà du coût d'opportunité du capital ajusté du risque.",
            },
            {
                "topic": "3. TRI & Indice de Profitabilité (IP)",
                "formula": "0 = -I0 + Σ [ FCFF_t / (1 + TRI)^t ]  |  IP = (VAN + I0) / I0",
                "variables": "TRI = Taux d'actualisation annulant la VAN ; IP = Valeur actuelle générée par unité monétaire investie.",
                "substitution": f"TRI = {tir_str} (vs CMPC {wacc_pct:.2f}%)  |  IP = ({_mc(vpl)} + {_mc(i0)}) / {_mc(i0)} = {il_val:.2f}x",
                "pedagogical_note": "Toujours comparer le TRI au CMPC (WACC) : TRI > CMPC confirme un spread économique positif.",
            },
            {
                "topic": "4. MEDAF Souverain (Ke) & Taux Réel de Fisher",
                "formula": "Ke = Rf + βL×ERP + CRP  |  r_réel = [(1 + CMPC) / (1 + π)] - 1",
                "variables": f"Marché {capm_breakdown['country_label']} : Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%, π={inflation_pct:.1f}%.",
                "substitution": f"Ke({ccy}) = {ke_usd_pct:.2f}% | Kd(1-T) = {kd_after_tax:.2f}% | CMPC MEDAF = {capm_breakdown['wacc_capm_pct']:.2f}% | CMPC Réel (Fisher) = {wacc_real_pct:.2f}%",
                "pedagogical_note": f"Règle d'or sur les marchés africains ({c_lbl_fr_ref} et pairs régionaux) : ne jamais actualiser des flux nominaux avec un taux réel (ou inversement).",
            },
            {
                "topic": "5. Ratio de Couverture du Service de la Dette (DSCR)",
                "formula": "DSCR_t = CFADS_t / Service_Dette_t = CFADS_t / (Principal_t + Intérêts_t)",
                "variables": "CFADS = EBITDA - Impôts en trésorerie - ΔBFR (Flux disponible pour le service de la dette).",
                "substitution": (
                    f"Année 1 : {_mc(cfads_y1)} / {_mc(ds_y1)} = {(cfads_y1 / ds_y1):.2f}x | Min. horizon : {dscr_str}"
                    if ds_y1 > 0
                    else f"Année 1 CFADS = {_mc(cfads_y1)} | Sans dette bancaire (0% levier)."
                ),
                "pedagogical_note": "Un projet peut afficher une VAN > 0 sur 10 ans tout en présentant un DSCR < 1,25x à l'Année 1 sans différé d'amortissement ou maturité plus longue.",
            },
            {
                "topic": "6. Valeur Ajoutée Brute (VAB) & Économies Nettes de Devises",
                "formula": "VAB = Masse Salariale + Impôts + EBITDA  |  Économies Nettes Devises = Subst. Importations - Intrants Importés",
                "variables": "Quantifie la richesse nationale retenue dans le pays hôte et l'allègement net de la balance des paiements.",
                "substitution": f"VAB ({horizon} ans) = {_m(eco['vab_total'])} ({eco['vab_over_rev_pct']:.1f}% CA) | Devises Nettes = {_m(eco['net_fx_savings'])}",
                "pedagogical_note": "Les promoteurs privés privilégient le Résultat Net/TRI ; les IFD (SFI, BAD, BDA) et ministères exigent aussi la VAB, l'emploi et la génération nette de devises.",
            },
        ]
        didactic_callouts = [
            {
                "title": "Concept Clé 1 : Bénéfice Comptable ≠ Flux de Trésorerie Disponible (FCFF)",
                "body": f"Selon {acc_std_fr}, les dotations aux amortissements réduisent le Résultat Net comptable sans sortie de trésorerie. L'évaluation part de l'EBITDA, déduit les impôts effectifs et la variation du BFR (ΔBFR) pour calculer le CFADS et le FCFF.",
            },
            {
                "title": "Concept Clé 2 : Pourquoi le Service de la Dette est Exclu du FCFF",
                "body": "Le FCFF mesure la performance intrinsèque des actifs désendettés. Le coût de la structure financière (dette + fonds propres) est déjà intégré au dénominateur via le CMPC/WACC ; les intérêts et le principal figurent dans le FCFE et le DSCR.",
            },
            {
                "title": "Concept Clé 3 : Risque Souverain (CRP) & Cohérence Nominal-Réel",
                "body": "Sur les marchés émergents africains, les analystes décomposent Ke via la prime de risque pays (CRP) de Damodaran et réconcilient l'inflation en monnaie locale par l'équation de Fisher avant d'actualiser.",
            },
            {
                "title": "Concept Clé 4 : Sensibilité Déterministe vs Simulation Monte-Carlo",
                "body": "L'analyse Tornado fait varier un facteur à la fois (ceteris paribus), tandis que Monte-Carlo fait varier conjointement chiffre d'affaires, OPEX et taux d'actualisation sur des milliers d'itérations pour estimer P(VAN > 0).",
            },
        ]
        glossary = [
            ("CAPEX", "Capital Expenditure (Dépenses d'Investissement)", "Investissements à long terme en terrains, génie civil, équipements et actifs incorporels."),
            ("OPEX", "Operational Expenditure (Coûts d'Exploitation)", "Charges récurrentes nécessaires à l'exploitation (personnel, matières premières, énergie, maintenance)."),
            ("BFR / NFM0", "Besoin en Fonds de Roulement (Working Capital)", "Capital immobilisé dans les stocks et créances clients net des dettes fournisseurs."),
            ("EBITDA", "Excédent Brut d'Exploitation (EBE / EBITDA)", "Indicateur brut de trésorerie opérationnelle avant impôts, financement et amortissements."),
            ("CFADS", "Cash Flow Available for Debt Service", "Flux de trésorerie disponible à chaque période pour rembourser le principal et payer les intérêts."),
            ("FCFF / FCFE", "Flux de Trésorerie Disponible Entreprise / Actionnaires", "Flux revenant à l'ensemble des bailleurs de capitaux (FCFF) vs aux seuls actionnaires (FCFE)."),
            ("CMPC / WACC", "Coût Moyen Pondéré du Capital", "Taux de rendement minimal combinant le coût des fonds propres (Rf + β·ERP + CRP) et la dette après impôt."),
            ("VAN / NPV", "Valeur Actuelle Nette", "Somme des FCFF futurs actualisés diminuée de l'investissement initial I0."),
            ("TRI / IRR", "Taux de Rentabilité Interne", "Taux d'actualisation annulant la VAN du projet."),
            ("DSCR", "Ratio de Couverture du Service de la Dette", f"CFADS / Service de la dette ; référence IFD et {reg_author_early} > 1,20x–1,25x."),
            ("VAB / GVA", "Valeur Ajoutée Brute", "Richesse économique créée localement (Salaires + Impôts + Excédent brut d'exploitation)."),
            ("VANÉ / ENPV", "VAN Économique / TRE (Analyse Coûts-Avantages)", "Rendement socio-économique ajusté des prix fictifs (shadow prices) et externalités publiques."),
            ("MOIC", "Multiple sur Capital Investi", "Total des flux et produits de sortie revenant aux actionnaires divisé par les fonds propres investis."),
            ("ESG (SFI PS1–PS8)", "Environnemental, Social & Gouvernance", "Normes de performance durable de la Société Financière Internationale (IFC) pour la bancabilité."),
        ]
    else:
        formulas_walkthrough = [
            {
                "topic": "1. Investimento Global (I0)",
                "formula": "I0 = CAPEX + NFM0",
                "variables": "CAPEX = Imobilizado inicial; NFM0 = Necessidade de Fundo de Maneio inicial (ciclo de caixa).",
                "substitution": f"I0 = {_m(capex)} + {_m(nfm0)} = {_m(i0)}",
                "pedagogical_note": "Erro comum em aula: esquecer o Fundo de Maneio (NFM0) na saída inicial do Ano 0 e subestimar o financiamento necessário.",
            },
            {
                "topic": "2. Valor Actual Líquido (VAL / VPL)",
                "formula": "VAL = -I0 + Σ [ FCFF_t / (1 + WACC)^t ]",
                "variables": f"FCFF_t = Fluxo de Caixa Livre da Empresa no ano t; WACC = {wacc_pct:.2f}% (custo médio ponderado do capital).",
                "substitution": f"VAL = -{_mc(i0)} + Σ(VA_t) = {_m(vpl)} (Conferência algébrica: {_m(recomputed_vpl)})",
                "pedagogical_note": "Se VAL > 0, o projecto cria riqueza económica acima da taxa de oportunidade exigida pelos financiadores e accionistas.",
            },
            {
                "topic": "3. Taxa Interna de Retorno (TIR) & Índice de Lucratividade (IL)",
                "formula": "0 = -I0 + Σ [ FCFF_t / (1 + TIR)^t ]  |  IL = (VAL + I0) / I0",
                "variables": "TIR = Taxa de desconto que anula o VAL; IL = Riqueza actualizada gerada por unidade investida.",
                "substitution": f"TIR apurada = {tir_str} (vs WACC {wacc_pct:.2f}%)  |  IL = ({_mc(vpl)} + {_mc(i0)}) / {_mc(i0)} = {il_val:.2f}x",
                "pedagogical_note": "A TIR deve sempre ser comparada ao WACC: TIR > WACC confirma criação líquida de valor.",
            },
            {
                "topic": "4. CAPM Soberano (Ke) & Taxa Real de Fisher",
                "formula": "Ke = Rf + βL×ERP + CRP  |  r_real = [(1 + WACC) / (1 + π)] - 1",
                "variables": f"Mercado {capm_breakdown['country_label']}: Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%, π={inflation_pct:.1f}%.",
                "substitution": f"Ke({ccy}) = {ke_usd_pct:.2f}% | Kd(1-T) = {kd_after_tax:.2f}% | WACC CAPM = {capm_breakdown['wacc_capm_pct']:.2f}% | WACC Real (Fisher) = {wacc_real_pct:.2f}%",
                "pedagogical_note": f"Regra de ouro em África ({c_lbl_pt_ref} e pares regionais): manter coerência estrita entre fluxos nominais vs reais e incorporar o Risco País (CRP).",
            },
            {
                "topic": "5. Fluxo Operacional & Cobertura Bancária (DSCR)",
                "formula": "DSCR_t = CFADS_t / Serviço_Dívida_t = CFADS_t / (Amortização_t + Juros_t)",
                "variables": "CFADS = EBITDA - Imposto - ΔNFM (fluxo disponível antes do serviço da dívida).",
                "substitution": (
                    f"Ano 1: {_mc(cfads_y1)} / {_mc(ds_y1)} = {(cfads_y1 / ds_y1):.2f}x | Mínimo horizonte: {dscr_str}"
                    if ds_y1 > 0
                    else f"Ano 1 CFADS = {_mc(cfads_y1)} | Sem dívida bancária contratada (0% alavancagem)."
                ),
                "pedagogical_note": "Um projecto pode ter VAL > 0 no longo prazo mas DSCR < 1.20x nos primeiros anos, causando incumprimento bancário sem carência.",
            },
            {
                "topic": "6. Valor Acrescentado Bruto (VAB) & Substituição de Importações",
                "formula": "VAB = Massa Salarial (c/ INSS) + Impostos + EBITDA  |  Poupança Líq. FX = Substituição - Insumos Importados",
                "variables": "Mede a riqueza macroeconómica retida no país e a poupança líquida de divisas.",
                "substitution": f"VAB ({horizon}A) = {_m(eco['vab_total'])} ({eco['vab_over_rev_pct']:.1f}% receita) | Poupança FX = {_m(eco['net_fx_savings'])}",
                "pedagogical_note": "Diferença crítica: a contabilidade privada olha ao Lucro Líquido; os governos e DFIs (AfDB, IFC, BDA) olham ao VAB e às divisas.",
            },
        ]
        didactic_callouts = [
            {
                "title": "Conceito-Chave 1: Lucro Contabilístico ≠ Fluxo de Caixa Livre (FCFF)",
                "body": f"Na DRE ({acc_std_pt}), as amortizações reduzem o Lucro Líquido sem representar saída real de dinheiro. Por isso, partimos do EBITDA, deduzimos Imposto efectivo e variação do Fundo de Maneio (ΔNFM) para apurar o CFADS e o FCFF.",
            },
            {
                "title": "Conceito-Chave 2: Porque o Financiamento Não Entra no FCFF",
                "body": "Nos fluxos FCFF (Unlevered), avaliamos o mérito económico intrínseco dos activos — o custo da dívida e do capital próprio já está reflectido no WACC. Juros e amortizações aparecem apenas no FCFE e no rácio DSCR.",
            },
            {
                "title": "Conceito-Chave 3: Prémio de Risco País (CRP) & Consistência de Fisher",
                "body": "Em economias africanas com inflação elevada, a taxa de desconto nominal deve ser consistente com fluxos nominais. O modelo de Damodaran soma o Risco Soberano (CRP) ao CAPM para reflectir o custo real do capital.",
            },
            {
                "title": "Conceito-Chave 4: Risco Determinístico vs. Simulação Estocástica (Monte Carlo)",
                "body": "A sensibilidade Tornado testa uma variável de cada vez (ceteris paribus), enquanto o Monte Carlo varia receita, OPEX e taxa simultaneamente em milhares de iterações para estimar P(VAL > 0).",
            },
        ]
        glossary = [
            ("CAPEX", "Capital Expenditure", "Investimento em activos fixos de longo prazo (terrenos, obras, máquinas, licenças)."),
            ("OPEX", "Operational Expenditure", "Despesas operacionais recorrentes necessárias para produzir e vender (salários, energia, insumos)."),
            ("NFM0 / ΔNFM", "Working Capital", "Capital imobilizado em existências e crédito a clientes líquido do crédito de fornecedores."),
            ("EBITDA", "Earnings Before Interest, Taxes, Depr. & Amort.", "Geração operacional bruta de caixa antes do efeito fiscal, financiamento e depreciações."),
            ("CFADS", "Cash Flow Available for Debt Service", "Fluxo de caixa efectivamente disponível para pagar capital e juros aos bancos credores."),
            ("FCFF / FCFE", "Free Cash Flow to Firm / Equity", "Fluxo livre gerado pelos activos para todos os provedores de capital vs. apenas accionistas."),
            ("WACC / CAPM", "Weighted Average Cost of Capital", "Taxa mínima exigida por credores e accionistas (Ke = Rf + β·ERP + CRP)."),
            ("VAL / NPV", "Net Present Value", "Soma actualizada de todos os fluxos futuros deduzida do investimento inicial I0."),
            ("TIR / IRR", "Internal Rate of Return", "Taxa de desconto intrínseca que iguala o VAL a zero."),
            ("DSCR", "Debt Service Coverage Ratio", f"Rácio CFADS / Serviço da Dívida; meta prudencial {reg_author_early} >= 1.20x e IFC > 1.25x."),
            ("VAB / GVA", "Gross Value Added", "Riqueza económica nova gerada na economia nacional (Salários + Impostos + Excedente Bruto)."),
            ("EVAL / ENPV", "Economic NPV / EIRR (CBA)", "Retorno económico-social descontado usando preços-sombra e benefícios públicos."),
            ("MOIC", "Multiple on Invested Capital", "Múltiplo de retorno total sobre o capital próprio investido em cenários de saída (Exit)."),
            ("ESG (IFC PS1–PS8)", "Environmental, Social & Governance", "Critérios internacionais de sustentabilidade ambiental, condições laborais e governação corporativa."),
        ]

    r_stress = wacc + 0.04
    vpl_stress_4pp = -i0 + sum(
        row["fcff"] / ((1.0 + r_stress) ** row["year"])
        for row in discounting_schedule
        if row["year"] > 0
    )

    if lang == "en":
        case_study_questions = [
            {
                "num": 1,
                "question": f"Using the Global Investment breakdown (I0 = {_m(i0)}), explain the role of Initial Net Working Capital (NFM0 = {_m(nfm0)}) at Year 0 and quantify the cash flow pressure if Debtor Days (Receivables) double.",
                "objective": "Master the operating cash cycle and avoid omitting working capital from Year 0.",
                "teacher_answer": f"NFM0 equals {_m(nfm0)} ({(nfm0 / i0 * 100.0) if i0 > 0 else 0.0:.1f}% of I0) tied up at launch. Doubling Receivable Days increases ΔNWC, compressing Year 1–2 CFADS and FCFF and requiring larger upfront liquidity buffers.",
            },
            {
                "num": 2,
                "question": f"From the discounting schedule at WACC = {wacc_pct:.2f}%, identify the exact year when Cumulative Discounted PV turns positive and justify the accept/reject decision using NPV ({_m(vpl)}) and IRR ({tir_str}).",
                "objective": "Verify manual (1+r)^-t discounting, NPV and Discounted Payback.",
                "teacher_answer": f"Computed NPV is {_m(vpl)} and Discounted Payback occurs in {pb_str}. Because IRR ({tir_str}) {'>' if (tir or 0) > wacc_pct else '<='} WACC ({wacc_pct:.2f}%), the project {'generates net economic surplus above its cost of capital' if vpl > 0 else 'fails to cover its hurdle rate and requires restructuring'}.",
            },
            {
                "num": 3,
                "question": f"Stress-test project resilience under a +4.0 percentage point monetary tightening (WACC rising from {wacc_pct:.2f}% to {(wacc_pct + 4.0):.2f}%). Does the investment remain viable?",
                "objective": "Link African sovereign/inflationary interest shocks to DCF valuation sensitivity.",
                "teacher_answer": f"Raising WACC to {(wacc_pct + 4.0):.2f}% compresses discount factors (1+r)^-t and shifts NPV from {_m(vpl)} to {_m(vpl_stress_4pp)}. The venture {'remains viable (NPV > 0)' if vpl_stress_4pp > 0 else 'turns NPV-negative, exposing high interest-rate sensitivity'}.",
            },
            {
                "num": 4,
                "question": f"Apply CAPM (Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%) and Fisher's equation (π={inflation_pct:.1f}%): interpret nominal WACC ({wacc_pct:.2f}%) vs real WACC ({wacc_real_pct:.2f}%).",
                "objective": "Apply Damodaran Country Risk Premium and Fisher nominal/real reconciliation.",
                "teacher_answer": f"Unlevered/levered CAPM yields USD Cost of Equity Ke = {ke_usd_pct:.2f}%, while Fisher deflates nominal WACC {wacc_pct:.2f}% at {inflation_pct:.1f}% inflation to a real WACC of {wacc_real_pct:.2f}%. Mixing real cash flows with nominal WACC severely undervalues long-term African assets.",
            },
            {
                "num": 5,
                "question": f"Evaluate bankability for a Credit Committee (DFI/Commercial Bank): examine leverage ({debt_ratio_pct:.0f}% debt) and minimum DSCR of {dscr_str}. What debt covenants or grace period would you structure?",
                "objective": "Distinguish long-run NPV from annual debt service liquidity (DSCR).",
                "teacher_answer": f"Prudential floors require DSCR >= 1.20x–1.25x. With min DSCR of {dscr_str}, {'cash generation comfortably covers principal and interest' if (dscr_min is None or float(dscr_min) >= 1.25) else 'the lender should extend loan tenor, introduce a 1–2 year principal grace period or inject more equity'}.",
            },
            {
                "num": 6,
                "question": f"Bridge private returns (Year 1 EBITDA = {_mc(ebitda_y1)}) to host-economy development impact: GVA of {_m(eco['vab_total'])} and Net FX Savings of {_m(eco['net_fx_savings'])}, alongside IFC PS1–PS8 ESG pillars ({float((diag.get('bankability_index') or {}).get('overall_score_pct', 0.0)):.1f}%).",
                "objective": "Integrate corporate finance, macro development (AfDB/IFC) and ESG risk mitigation.",
                "teacher_answer": f"The project retains {eco['vab_over_rev_pct']:.1f}% of turnover inside the domestic economy as GVA, supports {eco['total_jobs']} total jobs and improves the trade balance via net FX savings, provided the lowest-scoring A–F pillar is mitigated via off-take or ESMS covenants.",
            },
        ]
    elif lang == "fr":
        case_study_questions = [
            {
                "num": 1,
                "question": f"À partir de la décomposition de l'Investissement Global (I0 = {_m(i0)}), expliquez le rôle du BFR initial (NFM0 = {_m(nfm0)}) à l'Année 0 et quantifiez la tension de trésorerie si le Délai Client (PMR) double.",
                "objective": "Maîtriser le cycle d'exploitation et éviter d'omettre le BFR à l'Année 0.",
                "teacher_answer": f"Le BFR initial (NFM0) représente {_m(nfm0)} ({(nfm0 / i0 * 100.0) if i0 > 0 else 0.0:.1f}% de I0) immobilisés au démarrage. Le doublement du délai clients accroît ΔBFR, comprimant le CFADS et le FCFF des années 1–2 et exigeant un matelas de liquidité plus important.",
            },
            {
                "num": 2,
                "question": f"À l'aide du tableau d'actualisation au CMPC/WACC de {wacc_pct:.2f}%, identifiez l'année exacte où la VA cumulée devient positive et justifiez la décision d'acceptation ou de rejet selon la VAN ({_m(vpl)}) et le TRI ({tir_str}).",
                "objective": "Vérifier l'actualisation manuelle (1+r)^-t, la VAN et le Payback actualisé.",
                "teacher_answer": f"La VAN calculée s'établit à {_m(vpl)} et le Payback actualisé intervient à {pb_str}. Comme TRI ({tir_str}) {'>' if (tir or 0) > wacc_pct else '<='} CMPC ({wacc_pct:.2f}%), le projet {'génère un surplus économique net au-delà de son coût du capital' if vpl > 0 else 'ne couvre pas son taux plancher et nécessite une restructuration'}.",
            },
            {
                "num": 3,
                "question": f"Testez la résilience du projet face à un durcissement monétaire de +4,0 points de pourcentage (CMPC passant de {wacc_pct:.2f}% à {(wacc_pct + 4.0):.2f}%). L'investissement reste-t-il viable ?",
                "objective": "Relier les chocs souverains/inflationnistes de taux d'intérêt à la sensibilité DCF.",
                "teacher_answer": f"Porter le CMPC à {(wacc_pct + 4.0):.2f}% réduit les facteurs d'actualisation (1+r)^-t et fait passer la VAN de {_m(vpl)} à {_m(vpl_stress_4pp)}. Le projet {'reste viable (VAN > 0)' if vpl_stress_4pp > 0 else 'devient non rentable (VAN <= 0), révélant une forte sensibilité au coût du capital'}.",
            },
            {
                "num": 4,
                "question": f"Appliquez le MEDAF (Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%) et l'équation de Fisher (π={inflation_pct:.1f}%) : interprétez le CMPC nominal ({wacc_pct:.2f}%) par rapport au CMPC réel ({wacc_real_pct:.2f}%).",
                "objective": "Appliquer la prime de risque pays de Damodaran et la cohérence nominal/réel de Fisher.",
                "teacher_answer": f"Le MEDAF donne un coût des fonds propres en USD Ke = {ke_usd_pct:.2f}%, tandis que Fisher déflate le CMPC nominal de {wacc_pct:.2f}% (inflation {inflation_pct:.1f}%) vers un CMPC réel de {wacc_real_pct:.2f}%. Mélanger des flux réels avec un CMPC nominal sous-évalue fortement les actifs africains à long terme.",
            },
            {
                "num": 5,
                "question": f"Évaluez la bancabilité pour un Comité de Crédit (IFD / Banque Commerciale) : examinez le levier ({debt_ratio_pct:.0f}% dette) et le DSCR minimum de {dscr_str}. Quels covenants ou différé d'amortissement structureriez-vous ?",
                "objective": "Distinguer la VAN à long terme de la liquidité annuelle du service de la dette (DSCR).",
                "teacher_answer": f"Les normes prudentielles exigent un DSCR >= 1,20x–1,25x. Avec un DSCR min. de {dscr_str}, {'la génération de trésorerie couvre confortablement principal et intérêts' if (dscr_min is None or float(dscr_min) >= 1.25) else 'le prêteur devrait allonger la maturité, introduire 1 à 2 ans de différé en capital ou renforcer les fonds propres'}.",
            },
            {
                "num": 6,
                "question": f"Reliez les rendements privés (EBITDA Année 1 = {_mc(ebitda_y1)}) à l'impact de développement sur l'économie hôte : VAB de {_m(eco['vab_total'])} et Économies Nettes de Devises de {_m(eco['net_fx_savings'])}, ainsi que les piliers ESG SFI PS1–PS8 ({float((diag.get('bankability_index') or {}).get('overall_score_pct', 0.0)):.1f}%).",
                "objective": "Intégrer finance d'entreprise, développement macroéconomique (BAD/SFI) et atténuation des risques ESG.",
                "teacher_answer": f"Le projet retient {eco['vab_over_rev_pct']:.1f}% du chiffre d'affaires dans l'économie domestique sous forme de VAB, soutient {eco['total_jobs']} emplois et améliore la balance commerciale via les économies nettes de devises, sous réserve de couvrir le pilier A–F le plus faible par des contrats d'achat ou covenants ESMS.",
            },
        ]
    else:
        case_study_questions = [
            {
                "num": 1,
                "question": f"Com base na decomposição do Investimento Global (I0 = {_m(i0)}), explique o papel do NFM0 ({_m(nfm0)}) no Ano 0 e o impacto na tesouraria caso o Prazo Médio de Recebimento duplique.",
                "objective": "Compreender o ciclo operacional de caixa e evitar ignorar o capital circulante inicial.",
                "teacher_answer": f"O NFM0 representa {_m(nfm0)} ({(nfm0 / i0 * 100.0) if i0 > 0 else 0.0:.1f}% de I0) retidos no arranque. Se o PMR duplicar, sobe ΔNFM, reduzindo o CFADS e o FCFF nos primeiros exercícios e exigindo maior folga de tesouraria.",
            },
            {
                "num": 2,
                "question": f"Usando a tabela de actualização ao WACC de {wacc_pct:.2f}%, identifique em que exercício o VA Acumulado se torna positivo e interprete a decisão face ao VAL ({_m(vpl)}) e à TIR ({tir_str}).",
                "objective": "Dominar o cálculo manual de descontos (1+r)^-t, VAL e Payback Descontado.",
                "teacher_answer": f"O VAL apurado é {_m(vpl)} e o Payback Descontado ocorre em {pb_str}. Como TIR ({tir_str}) {'>' if (tir or 0) > wacc_pct else '<='} WACC ({wacc_pct:.2f}%), o projecto {'cria valor líquido acima do custo de capital' if vpl > 0 else 'não remunera o custo de oportunidade exigido, requerendo revisão'}.",
            },
            {
                "num": 3,
                "question": f"Teste a resiliência do projecto se a taxa de juro e o WACC subirem +4,0 p.p. (de {wacc_pct:.2f}% para {(wacc_pct + 4.0):.2f}%). O investimento mantém viabilidade?",
                "objective": "Relacionar choques de política monetária e risco país com sensibilidade DCF.",
                "teacher_answer": f"Com WACC em {(wacc_pct + 4.0):.2f}%, os factores (1+r)^-t caem e o VAL passa de {_m(vpl)} para {_m(vpl_stress_4pp)}. O projecto {'mantém viabilidade (VAL > 0)' if vpl_stress_4pp > 0 else 'torna-se inviável (VAL <= 0), revelando elevada sensibilidade ao custo do capital'}.",
            },
            {
                "num": 4,
                "question": f"Utilizando o CAPM soberano (Rf={capm_breakdown['rf_pct']:.2f}%, βL={beta_levered:.2f}, ERP={capm_breakdown['erp_pct']:.2f}%, CRP={capm_breakdown['crp_pct']:.2f}%) e Fisher (π={inflation_pct:.1f}%), explique a diferença entre WACC Nominal ({wacc_pct:.2f}%) e WACC Real ({wacc_real_pct:.2f}%).",
                "objective": "Aplicar Risco País de Damodaran e consistência nominal vs real de Fisher.",
                "teacher_answer": f"O CAPM resulta num Ke(USD) de {ke_usd_pct:.2f}%, enquanto a equação de Fisher converte o WACC nominal de {wacc_pct:.2f}% (inflação {inflation_pct:.1f}%) num WACC real de {wacc_real_pct:.2f}%. Misturar fluxos reais com taxa nominal distorce gravemente a avaliação.",
            },
            {
                "num": 5,
                "question": f"Avalie a bancabilidade em comité de crédito (Aviso BNA 10/2020 / IFC): considere a alavancagem ({debt_ratio_pct:.0f}% dívida) e DSCR mínimo de {dscr_str}. Que carência ou covenants recomendaria?",
                "objective": "Distinguir rentabilidade económica (VAL) de solvabilidade anual (DSCR).",
                "teacher_answer": f"As normas prudenciais exigem DSCR >= 1.20x–1.25x. Com DSCR mínimo de {dscr_str}, {'há folga robusta de caixa para honrar o serviço da dívida' if (dscr_min is None or float(dscr_min) >= 1.25) else 'recomenda-se alargar o prazo, aplicar 1–2 anos de carência de capital ou reforçar capitais próprios'}.",
            },
            {
                "num": 6,
                "question": f"Ligue os resultados privados (EBITDA Ano 1 = {_mc(ebitda_y1)}) ao impacto macroeconómico nacional: VAB de {_m(eco['vab_total'])}, poupança líquida FX de {_m(eco['net_fx_savings'])} e pilares IFC ({float((diag.get('bankability_index') or {}).get('overall_score_pct', 0.0)):.1f}%).",
                "objective": "Integrar finanças corporativas, impacto macro (AfDB/PRODESI) e ESG.",
                "teacher_answer": f"O projecto retém {eco['vab_over_rev_pct']:.1f}% das receitas na economia nacional (VAB), sustenta {eco['total_jobs']} empregos e gera poupança líquida de divisas, devendo mitigar o pilar A–F mais fraco via contratos off-take e ESMS.",
            },
        ]

    reg_author, reg_title, reg_scope = capm_ref["reg_ref"]
    c_lbl_pt = capm_ref["country_name_pt"]
    if lang == "pt":
        # Atualiza questões 5 e 6 para refletir o enquadramento do país do projeto
        case_study_questions[-2]["question"] = (
            f"Avalie a bancabilidade em comité de crédito ({reg_author} / IFC): considere a alavancagem "
            f"({debt_ratio_pct:.0f}% dívida) e DSCR mínimo de {dscr_str}. Que carência ou covenants recomendaria?"
        )
        case_study_questions[-1]["objective"] = f"Integrar finanças corporativas, impacto macro (AfDB / {c_lbl_pt}) e ESG."

    if lang == "en":
        bibliography = [
            ("1", "Brealey, R. A., Myers, S. C., & Allen, F.", "Principles of Corporate Finance (McGraw-Hill Education)", "NPV, IRR, WACC, CAPM, real vs nominal discounting & capital structure."),
            ("2", "Damodaran, A.", "Investment Valuation (John Wiley & Sons)", "FCFF/FCFE valuation, emerging market Country Risk Premium (CRP) & multiples."),
            ("3", "Ross, S. A., Westerfield, R. W., & Jaffe, J.", "Corporate Finance (McGraw-Hill)", "Break-even, financial leverage, working capital (NWC) & Monte Carlo risk."),
            ("4", "International Finance Corporation (IFC)", "Performance Standards on Environmental & Social Sustainability (PS1–PS8)", "International bankable ESG & environmental governance standards."),
            ("5", "African Development Bank (AfDB) & World Bank", "Economic Appraisal & PPP Value-for-Money Reference Guide", "ENPV, EIRR, Cost-Benefit Analysis (CBA) & African infrastructure concessions."),
            ("6", "IASB — International Accounting Standards Board", "International Financial Reporting Standards (IFRS / IAS 16, 36, 41, IFRS 15/16)", "Financial statement alignment across African and global capital markets."),
            ("7", reg_author, reg_title, reg_scope),
        ]
    elif lang == "fr":
        bibliography = [
            ("1", "Brealey, R. A., Myers, S. C., & Allen, F.", "Principles of Corporate Finance (McGraw-Hill Education)", "VAN, TRI, CMPC (WACC), MEDAF (CAPM), actualisation réelle vs nominale et structure du capital."),
            ("2", "Damodaran, A.", "Investment Valuation (John Wiley & Sons)", "Évaluation FCFF/FCFE, prime de risque pays (CRP) en marchés émergents et multiples."),
            ("3", "Ross, S. A., Westerfield, R. W., & Jaffe, J.", "Corporate Finance (McGraw-Hill)", "Seuil de rentabilité, levier financier, besoin en fonds de roulement (BFR) et risque Monte-Carlo."),
            ("4", "Société Financière Internationale (SFI / IFC)", "Normes de performance en matière de durabilité environnementale et sociale (PS1–PS8)", "Normes bancables internationales ESG et gouvernance environnementale."),
            ("5", "Banque Africaine de Développement (BAD / AfDB) & Banque Mondiale", "Economic Appraisal & PPP Value-for-Money Reference Guide", "VAN économique (ENPV), TRE (EIRR), analyse coûts-avantages (CBA) et concessions PPP en Afrique."),
            ("6", "IASB — International Accounting Standards Board", f"Normes IFRS / IAS (IAS 16, 36, 41, IFRS 15/16) & Cadre ({c_lbl_fr_ref})", "Convergence comptable africaine et états financiers auditables."),
            ("7", reg_author, reg_title, translate_en_to_fr_report_text(reg_scope)),
        ]
    else:
        bibliography = [
            ("1", "Brealey, R. A., Myers, S. C., & Allen, F.", "Principles of Corporate Finance (McGraw-Hill Education)", "Fundamentos de VAL (NPV), TIR, WACC, CAPM, Fisher e estrutura de capital."),
            ("2", "Damodaran, A.", "Investment Valuation (John Wiley & Sons)", "Fluxos de caixa livres (FCFF/FCFE), Risco País (CRP) e múltiplos EV/EBITDA."),
            ("3", "Ross, S. A., Westerfield, R. W., & Jaffe, J.", "Corporate Finance (McGraw-Hill)", "Break-Even, alavancagem financeira, Fundo de Maneio (NFM) e Monte Carlo."),
            ("4", "International Finance Corporation (IFC)", "Performance Standards on Environmental & Social Sustainability (PS1–PS8)", "Padrões bancáveis internacionais de gestão ambiental, laboral e ESG."),
            ("5", "Banco Africano de Desenvolvimento (AfDB / BAD)", "Economic Appraisal & PPP Value-for-Money Reference Guide", "ENPV, EIRR, Análise Custo-Benefício (CBA) e concessões PPP em África."),
            ("6", "IASB & Normalização Contabilística", f"IFRS / IAS (IAS 16, 36, 41, IFRS 15) & Quadro Contabilístico ({c_lbl_pt})", "Convergência contabilística africana e demonstrações financeiras auditáveis."),
            ("7", reg_author, reg_title, reg_scope),
        ]

    pack: dict[str, Any] = {
        "language": lang,
        "include_teacher_guide": include_teacher_guide,
        "currency": ccy,
        "horizon": horizon,
        "capex": capex,
        "nfm0": nfm0,
        "i0": i0,
        "wacc_pct": wacc_pct,
        "vpl": vpl,
        "vpl_stress_4pp": vpl_stress_4pp,
        "tir_str": tir_str,
        "dscr_str": dscr_str,
        "payback_str": pb_str,
        "il_val": il_val,
        "rev_y1": rev_y1,
        "ebitda_y1": ebitda_y1,
        "capm_breakdown": capm_breakdown,
        "eco": eco,
        "diag": diag,
        "discounting_schedule": discounting_schedule,
        "formulas_walkthrough": formulas_walkthrough,
        "didactic_callouts": didactic_callouts,
        "glossary": glossary,
        "case_study_questions": case_study_questions,
        "bibliography": bibliography,
    }
    return pack
