from dataclasses import replace
from decimal import Decimal

from app.application.interfaces.financial_calculator import (
    FinancialAnalysisResult,
    IFinancialCalculator,
    IndicatorResult,
)
from app.domain.catalog.economic_context import SECTOR_ECONOMIC_PROFILES
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.vim_methodology import get_ecba_conversion_factors
from app.domain.value_objects.financial_assumptions import CashFlowProjection, FinancialAssumptions
from app.infrastructure.financial import financial_math as fm


# Dicionário SSoT trilingue (PT -> (EN, FR)) para rótulos dos 60+ indicadores sem alterar chaves ou cálculos.
_INDICATOR_LABELS: dict[str, tuple[str, str]] = {
    "vpl": ("NPV (Net Present Value)", "VAN (Valeur Actuelle Nette)"),
    "tir": ("IRR (Internal Rate of Return)", "TRI (Taux de Rentabilité Interne)"),
    "mirr": ("Modified IRR (MIRR)", "TRI Modifié (TRIM / MIRR)"),
    "pi": ("Profitability Index (PI)", "Indice de Profitabilité (IP / PI)"),
    "payback_simple": ("Simple Payback", "Délai de Récupération Simple"),
    "payback_discounted": ("Discounted Payback", "Délai de Récupération Actualisé"),
    "npv_investment_ratio": ("NPV / Investment (I0)", "VAN / Investissement (I0)"),
    "break_even_revenue": ("Annual Break-Even Revenue", "Chiffre d'Affaires Critique Annuel"),
    "margin_of_safety": ("Margin of Safety", "Marge de Sécurité"),
    "viability_score": ("Viability Score", "Score de Viabilité"),
    "roi": ("ROI (Return on Investment)", "ROI (Retour sur Investissement)"),
    "roe": ("ROE (Return on Equity)", "ROE (Rentabilité des Capitaux Propres)"),
    "roa": ("ROA (Return on Assets)", "ROA (Rentabilité des Actifs)"),
    "roic": ("ROIC (Return on Invested Capital)", "ROIC (Rentabilité du Capital Investi)"),
    "ebitda": ("Total EBITDA", "EBITDA / EBE Total"),
    "ebitda_margin": ("EBITDA Margin", "Marge d'EBITDA"),
    "ebitda_margin_year_n": ("EBITDA Margin (Year N)", "Marge d'EBITDA (Année N)"),
    "net_margin": ("Net Margin", "Marge Nette"),
    "gross_margin": ("Gross Margin", "Marge Brute"),
    "operating_margin": ("Operating Margin", "Marge Opérationnelle"),
    "net_income_total": ("Total Net Income", "Résultat Net Total"),
    "avg_annual_profit": ("Average Annual Net Profit", "Résultat Net Annuel Moyen"),
    "current_ratio": ("Current Ratio", "Ratio de Liquidité Générale"),
    "quick_ratio": ("Quick Ratio (Acid Test)", "Ratio de Liquidité Réduite"),
    "cash_ratio": ("Cash Ratio", "Ratio de Liquidité Immédiate"),
    "working_capital": ("Ending Working Capital (NWC)", "BFR Final"),
    "debt_ratio": ("Debt Ratio", "Ratio d'Endettement"),
    "equity_ratio": ("Equity Ratio", "Ratio de Fonds Propres"),
    "debt_to_equity": ("Debt / Equity", "Dette / Capitaux Propres"),
    "interest_coverage": ("Interest Coverage", "Couverture des Intérêts"),
    "asset_turnover": ("Asset Turnover", "Rotation des Actifs"),
    "revenue_per_investment": ("Revenue per Unit Invested", "Revenu par Unité Investie"),
    "opex_efficiency": ("OPEX Efficiency", "Efficacité OPEX"),
    "capex_intensity": ("CAPEX Intensity", "Intensité CAPEX"),
    "revenue_growth_cagr": ("Revenue CAGR", "TCAM du Chiffre d'Affaires"),
    "opex_ratio": ("OPEX / Revenue Ratio", "Ratio OPEX / Revenus"),
    "depreciation_ratio": ("Depreciation / Revenue Ratio", "Ratio Amortissements / Revenus"),
    "tax_burden": ("Effective Tax Burden", "Charge Fiscale Effective"),
    "fcf_total": ("Total Free Cash Flow (FCFF)", "Flux de Trésorerie Disponible Total (FCFF)"),
    "fcf_avg": ("Average Annual FCFF", "FCFF Annuel Moyen"),
    "fcf_year_n": ("Year N FCFF", "FCFF Année N"),
    "operating_cash_flow": ("Operating Cash Flow (Total CFADS)", "Flux Opérationnel (CFADS Total)"),
    "capex_total": ("Total CAPEX", "CAPEX Total"),
    "opex_annual_avg": ("Average Annual OPEX", "OPEX Annuel Moyen"),
    "revenue_annual_avg": ("Average Annual Revenue", "Chiffre d'Affaires Annuel Moyen"),
    "fcf_margin": ("FCFF Margin", "Marge FCFF"),
    "cumulative_fcf_final": ("Ending Cumulative FCFF", "FCFF Cumulé Final"),
    "discounted_fcf_total": ("Total Discounted FCFF", "FCFF Actualisé Total"),
    "debt_service_coverage": ("Average DSCR", "DSCR Moyen"),
    "debt_service_coverage_min": ("Minimum DSCR", "DSCR Minimum"),
    "financial_leverage": ("Financial Leverage", "Levier Financier"),
    "operating_leverage": ("Operating Leverage", "Levier Opérationnel"),
    "breakeven_units_pct": ("Break-Even (% Revenue)", "Seuil de Rentabilité (% Revenus)"),
    "sensitivity_discount_1pct": ("Discount Rate Sensitivity (+1%)", "Sensibilité Taux (+1%)"),
    "sensitivity_revenue_minus_10": ("Revenue Sensitivity (-10%)", "Sensibilité Revenus (-10%)"),
    "inflation_adjusted_npv": ("Inflation-Adjusted NPV", "VAN Ajustée de l'Inflation"),
    "eva": ("EVA (Economic Value Added)", "EVA (Valeur Économique Ajoutée)"),
    "economic_profit": ("Economic Profit", "Profit Économique"),
    "residual_income": ("Residual Income", "Revenu Résiduel"),
    "capital_recovery_factor": ("Capital Recovery Factor", "Facteur de Récupération du Capital"),
    "annuity_equivalent": ("Equivalent Annual Annuity", "Annuité Équivalente"),
    "investment_turnover": ("Investment Turnover", "Rotation de l'Investissement"),
    "profitability_index_adj": ("Profitability Index (PI)", "Indice de Profitabilité (IP)"),
    "sustainable_growth": ("Sustainable Growth", "Croissance Soutenable"),
    "enpv": ("ENPV (Economic-Social NPV)", "VAN Économique-Sociale (ENPV)"),
    "eirr": ("EIRR (Economic IRR)", "TRI Économique-Social (EIRR)"),
    "bcr": ("Benefit-Cost Ratio (BCR)", "Ratio Bénéfices-Coûts (BCR)"),
    "ecba_value_added_avg": ("Average Annual Gross Value Added (GVA)", "Valeur Ajoutée Brute Annuelle Moyenne (VAB)"),
    "fx_coverage_ratio": ("FX Coverage Ratio (FX Rev / FX Debt+OPEX)", "Couverture Change (Revenus FX / Dette+OPEX FX)"),
    "vfm_savings_pct": ("Value for Money (VfM vs PSC)", "Rapport Qualité-Prix (VfM vs PSC)"),
    "llcr": ("LLCR (Loan Life Coverage Ratio)", "LLCR (Couverture sur Durée du Prêt)"),
    "icr_min": ("Minimum ICR (EBIT Interest Coverage)", "ICR Minimum (Couverture des Intérêts)"),
    "debt_capacity": ("Max Debt Capacity (1.25x)", "Capacité d'Endettement Max. (1,25x)"),
    "collateral_coverage": ("Collateral Coverage (Assets)", "Couverture des Garanties (Actifs)"),
    "eva_avg": ("Average Annual EVA", "EVA Annuelle Moyenne"),
    "year1_cash_trough": ("Year 1 Monthly Cash Trough", "Point Bas Trésorerie Mensuelle (An 1)"),
    "cost_of_equity_ke": ("Cost of Equity (Ke)", "Coût des Capitaux Propres (Ke)"),
}


def _translate_indicator_label(key: str, pt_label: str, lang: str) -> str:
    """Devolve o rótulo localizado (PT/EN/FR) preservando exactamente todas as chaves SSoT."""
    if lang == "pt":
        return pt_label
    if key in _INDICATOR_LABELS:
        en_lbl, fr_lbl = _INDICATOR_LABELS[key]
        return fr_lbl if lang == "fr" else en_lbl
    if key.startswith("revenue_year_"):
        yr = key.rsplit("_", 1)[-1]
        return f"Chiffre d'Affaires Année {yr}" if lang == "fr" else f"Revenue Year {yr}"
    if key.startswith("ebitda_year_"):
        yr = key.rsplit("_", 1)[-1]
        return f"EBITDA Année {yr}" if lang == "fr" else f"EBITDA Year {yr}"
    if key.startswith("fcf_year_"):
        yr = key.rsplit("_", 1)[-1]
        return f"FCFF Année {yr}" if lang == "fr" else f"FCFF Year {yr}"
    return pt_label


def _translate_indicator_unit(unit: str, lang: str) -> str:
    if lang == "pt":
        return unit
    if unit == "anos":
        return "ans" if lang == "fr" else "years"
    if unit == "pontos":
        return "pts"
    return unit


def _summarize_historical_financials(rows: list[dict] | None) -> dict | None:
    """Normaliza e apura tendência/rácios históricos de empresas já em operação (últimos 2–5 anos)."""
    if not isinstance(rows, list) or not rows:
        return None
    cleaned: list[dict] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        yr_raw = raw.get("year")
        try:
            yr = int(yr_raw) if yr_raw not in (None, "") else 0
        except (TypeError, ValueError):
            yr = 0
        rev = max(0.0, float(raw.get("revenue") or 0))
        opex = max(0.0, float(raw.get("opex") or 0))
        ebitda = float(raw.get("ebitda") if raw.get("ebitda") not in (None, "") else (rev - opex))
        net_inc = float(raw.get("net_income") or 0)
        tot_assets = max(0.0, float(raw.get("total_assets") or 0))
        tot_debt = max(0.0, float(raw.get("total_debt") or 0))
        eq_raw = raw.get("equity")
        eq = float(eq_raw) if eq_raw not in (None, "") else round(max(0.0, tot_assets - tot_debt), 2)
        cash = max(0.0, float(raw.get("cash") or 0))
        if yr <= 0 and rev <= 0 and tot_assets <= 0:
            continue
        cleaned.append(
            {
                "year": yr or (2022 + len(cleaned)),
                "revenue": round(rev, 2),
                "opex": round(opex, 2),
                "ebitda": round(ebitda, 2),
                "net_income": round(net_inc, 2),
                "total_assets": round(tot_assets, 2),
                "total_debt": round(tot_debt, 2),
                "equity": round(eq, 2),
                "cash": round(cash, 2),
            }
        )
    if not cleaned:
        return None
    cleaned.sort(key=lambda r: r["year"])
    latest = cleaned[-1]
    first = cleaned[0]
    n_spans = max(1, len(cleaned) - 1)
    rev_cagr = (
        round(((latest["revenue"] / first["revenue"]) ** (1.0 / n_spans) - 1.0) * 100.0, 2)
        if len(cleaned) >= 2 and first["revenue"] > 0 and latest["revenue"] > 0
        else 0.0
    )
    ebitda_cagr = (
        round(((latest["ebitda"] / first["ebitda"]) ** (1.0 / n_spans) - 1.0) * 100.0, 2)
        if len(cleaned) >= 2 and first["ebitda"] > 0 and latest["ebitda"] > 0
        else 0.0
    )
    latest_margin = round((latest["ebitda"] / latest["revenue"] * 100.0), 2) if latest["revenue"] > 0 else 0.0
    d_e = round(latest["total_debt"] / latest["equity"], 2) if latest["equity"] > 0 else None
    net_d_ebitda = round((latest["total_debt"] - latest["cash"]) / latest["ebitda"], 2) if latest["ebitda"] > 0 else None
    return {
        "years_count": len(cleaned),
        "years": cleaned,
        "latest_year": latest["year"],
        "latest_revenue": latest["revenue"],
        "latest_opex": latest["opex"],
        "latest_ebitda": latest["ebitda"],
        "latest_ebitda_margin_pct": latest_margin,
        "latest_total_assets": latest["total_assets"],
        "latest_total_debt": latest["total_debt"],
        "latest_equity": latest["equity"],
        "latest_cash": latest["cash"],
        "latest_debt_to_equity": d_e,
        "latest_net_debt_to_ebitda": net_d_ebitda,
        "historical_revenue_cagr_pct": rev_cagr,
        "historical_ebitda_cagr_pct": ebitda_cagr,
    }


def _compute_expansion_summary(
    assumptions: FinancialAssumptions,
    cf: CashFlowProjection,
    horizon_years: int,
    tax_dec: float,
    discount_rate_dec: float,
    equity_capital: float,
    debt: float,
) -> dict | None:
    """Apura fluxo incremental (Com vs Sem Projecto), DSCR consolidado e Balanço Inicial (UNIDO IPPA Mód. 6)."""
    mode = str(getattr(assumptions, "project_mode", "greenfield") or "greenfield").lower()
    hist_sum = _summarize_historical_financials(getattr(assumptions, "historical_financials", None))
    base_rev = max(0.0, float(getattr(assumptions, "baseline_revenue_without_project", 0) or 0))
    base_opex = max(0.0, float(getattr(assumptions, "baseline_opex_without_project", 0) or 0))
    existing_assets = max(0.0, float(getattr(assumptions, "existing_assets_value", 0) or 0))
    existing_debt = max(0.0, float(getattr(assumptions, "existing_debt_balance", 0) or 0))
    if mode == "expansion_modernization" and hist_sum:
        if base_rev == 0:
            base_rev = hist_sum["latest_revenue"]
        if base_opex == 0:
            base_opex = hist_sum["latest_opex"]
        if existing_assets == 0:
            existing_assets = hist_sum["latest_total_assets"]
        if existing_debt == 0:
            existing_debt = hist_sum["latest_total_debt"]

    base_growth_dec = float(getattr(assumptions, "baseline_revenue_growth_pct", 0) or 0) / 100.0
    existing_debt_svc = max(0.0, float(getattr(assumptions, "existing_debt_annual_service", 0) or 0))
    rem_debt_yrs = int(getattr(assumptions, "existing_debt_remaining_years", 0) or 0)
    if existing_debt_svc > 0 and rem_debt_yrs <= 0:
        rem_debt_yrs = horizon_years
    existing_cash = max(0.0, float(getattr(assumptions, "existing_cash_balance", 0) or 0))
    if existing_cash == 0 and hist_sum:
        existing_cash = hist_sum["latest_cash"]
    existing_wc = float(getattr(assumptions, "existing_working_capital", 0) or 0)
    cap_util = max(0.0, min(100.0, float(getattr(assumptions, "current_capacity_utilization_pct", 0) or 0)))
    downtime_months = max(0, min(12, int(getattr(assumptions, "expansion_downtime_months", 0) or 0)))
    disposal_proceeds = max(0.0, float(getattr(assumptions, "asset_disposal_proceeds", 0) or 0))
    retained_contrib = max(0.0, float(getattr(assumptions, "retained_earnings_contribution", 0) or 0))

    is_exp = (
        mode == "expansion_modernization"
        or base_rev > 0
        or existing_assets > 0
        or hist_sum is not None
    )
    if not is_exp:
        return None

    without_ebitda_y1 = round(base_rev - base_opex, 2)
    without_tax_y1 = round(max(0.0, without_ebitda_y1) * tax_dec, 2)
    without_fcf_yr = round(without_ebitda_y1 - without_tax_y1, 2)

    inc_fcf = [round(cf.free_cash_flow[0] + disposal_proceeds, 2)]
    without_series = [0.0]
    without_rev_series = [0.0]
    without_opex_series = [0.0]
    inc_rev_series = [0.0]
    inc_ebitda_series = [0.0]
    consolidated_ds_series = [0.0]
    consolidated_dscr_series: list[float | None] = [None]
    downtime_y1_impact = 0.0

    for idx in range(1, horizon_years + 1):
        scale = (1.0 + base_growth_dec) ** (idx - 1) if base_growth_dec != 0.0 else 1.0
        w_rev_t = round(base_rev * scale, 2)
        w_opex_t = round(base_opex * scale, 2)
        w_ebitda_t = round(w_rev_t - w_opex_t, 2)
        w_tax_t = round(max(0.0, w_ebitda_t) * tax_dec, 2)
        w_fcf_t = round(w_ebitda_t - w_tax_t, 2) if base_growth_dec != 0.0 else without_fcf_yr

        with_fcf_t = cf.free_cash_flow[idx] if idx < len(cf.free_cash_flow) else 0.0
        with_rev_t = cf.revenue[idx] if idx < len(cf.revenue) else 0.0
        with_ebitda_t = cf.ebitda[idx] if idx < len(cf.ebitda) else 0.0

        # Impacto de paragem/transição no Ano 1 durante modernização (desconta proporcionalmente ao baseline)
        if idx == 1 and downtime_months > 0 and w_fcf_t > 0:
            downtime_y1_impact = round(w_fcf_t * (downtime_months / 12.0) * 0.5, 2)
            with_fcf_t = round(with_fcf_t - downtime_y1_impact, 2)

        without_rev_series.append(w_rev_t)
        without_opex_series.append(w_opex_t)
        without_series.append(w_fcf_t)
        inc_fcf.append(round(with_fcf_t - w_fcf_t, 2))
        inc_rev_series.append(round(with_rev_t - w_rev_t, 2))
        inc_ebitda_series.append(round(with_ebitda_t - w_ebitda_t, 2))

        new_ds_t = cf.debt_service[idx] if idx < len(cf.debt_service) else 0.0
        old_ds_t = existing_debt_svc if idx <= rem_debt_yrs else 0.0
        tot_ds_t = round(new_ds_t + old_ds_t, 2)
        consolidated_ds_series.append(tot_ds_t)
        base_cfads_t = cf.cfads[idx] if idx < len(cf.cfads) else 0.0
        # Se a receita baseline não estiver incluída no cfads do projecto, preservamos cfads tal como modelado
        cons_dscr = round(base_cfads_t / tot_ds_t, 4) if tot_ds_t > 0 else None
        consolidated_dscr_series.append(cons_dscr)

    valid_cons_dscrs = [d for d in consolidated_dscr_series[1:] if d is not None]
    cons_min_dscr = round(min(valid_cons_dscrs), 4) if valid_cons_dscrs else None

    inc_npv = round(fm.npv(discount_rate_dec, inc_fcf), 2)
    inc_irr = fm.irr(inc_fcf)
    inc_payback = fm.payback_period(inc_fcf)

    existing_equity = round(existing_assets - existing_debt, 2)
    total_assets_post = round(existing_assets + cf.capex_initial + cf.nfm_initial, 2)
    total_debt_post = round(existing_debt + debt, 2)
    total_equity_post = round(existing_equity + equity_capital, 2)
    post_de = round(total_debt_post / total_equity_post, 2) if total_equity_post > 0 else None

    return {
        "is_expansion": True,
        "project_mode": mode,
        "baseline_revenue_without_project": round(base_rev, 2),
        "baseline_opex_without_project": round(base_opex, 2),
        "baseline_revenue_growth_pct": round(base_growth_dec * 100.0, 2),
        "without_project_fcf_annual": without_fcf_yr,
        "without_project_revenue": without_rev_series,
        "without_project_opex": without_opex_series,
        "without_project_fcf": without_series,
        "incremental_fcf": inc_fcf,
        "incremental_revenue": inc_rev_series,
        "incremental_ebitda": inc_ebitda_series,
        "incremental_npv": inc_npv,
        "incremental_irr": round(inc_irr, 4) if inc_irr is not None else None,
        "incremental_payback_years": round(inc_payback, 2) if inc_payback is not None else None,
        "existing_debt_annual_service": round(existing_debt_svc, 2),
        "existing_debt_remaining_years": rem_debt_yrs,
        "consolidated_debt_service": consolidated_ds_series,
        "consolidated_dscr_series": consolidated_dscr_series,
        "consolidated_min_dscr": cons_min_dscr,
        "current_capacity_utilization_pct": round(cap_util, 1),
        "expansion_downtime_months": downtime_months,
        "downtime_y1_impact": downtime_y1_impact,
        "asset_disposal_proceeds": round(disposal_proceeds, 2),
        "retained_earnings_contribution": round(retained_contrib, 2),
        "historical_summary": hist_sum,
        "starting_balance_sheet": {
            "existing_assets_value": round(existing_assets, 2),
            "existing_cash_balance": round(existing_cash, 2),
            "existing_working_capital": round(existing_wc, 2),
            "existing_debt_balance": round(existing_debt, 2),
            "existing_equity_balance": existing_equity,
            "retained_earnings_contribution": round(retained_contrib, 2),
            "new_capex": round(cf.capex_initial, 2),
            "new_nfm": round(cf.nfm_initial, 2),
            "new_debt": round(debt, 2),
            "new_equity": round(equity_capital, 2),
            "total_post_expansion_assets": total_assets_post,
            "total_post_expansion_debt": total_debt_post,
            "total_post_expansion_equity": total_equity_post,
            "post_expansion_debt_to_equity": post_de,
            "balance_diff": round(total_assets_post - (total_debt_post + total_equity_post), 2),
        },
    }


def _compute_dual_currency_summary(
    assumptions: FinancialAssumptions,
    cf: CashFlowProjection,
    currency: str,
    debt_initial: float,
) -> dict:
    """Split Moeda Local vs Moeda Forte USD/EUR (padrão UNIDO COMFAR III)."""
    raw_fx = getattr(assumptions, "exchange_rate_local_per_usd", None)
    fx_rate = max(1e-6, float(raw_fx if raw_fx is not None else 915.0))
    raw_rev_s = getattr(assumptions, "fx_revenue_share_pct", None)
    raw_cap_s = getattr(assumptions, "fx_capex_share_pct", None)
    raw_opex_s = getattr(assumptions, "fx_opex_share_pct", None)
    raw_debt_s = getattr(assumptions, "fx_debt_share_pct", None)
    rev_s = max(0.0, min(100.0, float(raw_rev_s if raw_rev_s is not None else 0.0))) / 100.0
    cap_s = max(0.0, min(100.0, float(raw_cap_s if raw_cap_s is not None else 50.0))) / 100.0
    opex_s = max(0.0, min(100.0, float(raw_opex_s if raw_opex_s is not None else 25.0))) / 100.0
    debt_s = max(0.0, min(100.0, float(raw_debt_s if raw_debt_s is not None else 40.0))) / 100.0
    is_usd_base = (currency or "AOA").strip().upper() in ("USD", "EUR")
    div = 1.0 if is_usd_base else fx_rate

    capex_fx_local = round(cf.capex_initial * cap_s, 2)
    capex_fx_usd = round(capex_fx_local / div, 2)
    debt_fx_usd = round((debt_initial * debt_s) / div, 2)

    series = []
    tot_in_usd = 0.0
    tot_out_usd = 0.0
    for idx in range(1, len(cf.revenue)):
        in_usd = round((cf.revenue[idx] * rev_s) / div, 2)
        op_usd = round((cf.opex[idx] * opex_s) / div, 2)
        ds_usd = round(((cf.debt_service[idx] if idx < len(cf.debt_service) else 0.0) * debt_s) / div, 2)
        out_usd = round(op_usd + ds_usd, 2)
        net_usd = round(in_usd - out_usd, 2)
        tot_in_usd += in_usd
        tot_out_usd += out_usd
        series.append(
            {
                "year": idx,
                "fx_inflow_usd": in_usd,
                "fx_opex_usd": op_usd,
                "fx_debt_service_usd": ds_usd,
                "fx_outflow_usd": out_usd,
                "net_fx_usd": net_usd,
            }
        )

    n_yrs = max(1, len(series))
    fx_cov = round(tot_in_usd / tot_out_usd, 2) if tot_out_usd > 0 else (99.0 if tot_in_usd > 0 else 0.0)
    net_avg_usd = round((tot_in_usd - tot_out_usd) / n_yrs, 2)
    return {
        "local_currency": (currency or "AOA").strip().upper(),
        "exchange_rate_local_per_usd": round(fx_rate, 2),
        "fx_revenue_share_pct": round(rev_s * 100.0, 1),
        "fx_capex_share_pct": round(cap_s * 100.0, 1),
        "fx_opex_share_pct": round(opex_s * 100.0, 1),
        "fx_debt_share_pct": round(debt_s * 100.0, 1),
        "capex_local_amount": round(cf.capex_initial - capex_fx_local, 2),
        "capex_fx_amount": capex_fx_local,
        "capex_fx_usd": capex_fx_usd,
        "debt_fx_usd": debt_fx_usd,
        "fx_coverage_ratio": fx_cov,
        "net_fx_position_annual_usd": net_avg_usd,
        "fx_devaluation_20pct_annual_impact_local": round(max(0.0, tot_out_usd - tot_in_usd) / n_yrs * (fx_rate * 0.20 if not is_usd_base else 0.20), 2),
        "series": series,
    }


def _compute_ecba_evaluation(
    assumptions: FinancialAssumptions,
    cf: CashFlowProjection,
    i0: float,
    sec_code: str,
    is_ppp: bool,
    financial_npv: float,
) -> tuple[float, float | None, float, float, dict]:
    """Análise Económica Custo-Benefício (ECBA) com Preços-Sombra UNIDO IPPA Módulo 5."""
    country_code = getattr(assumptions, "country", None) or "AO"
    defaults = get_ecba_conversion_factors(country_code)
    raw_scf = getattr(assumptions, "ecba_scf", None)
    raw_swr = getattr(assumptions, "ecba_swr", None)
    scf = float(raw_scf if raw_scf is not None else defaults["scf"])
    swr = float(raw_swr if raw_swr is not None else defaults["swr"])
    raw_ser = getattr(assumptions, "ecba_ser_premium_pct", None)
    ser_pct = float(raw_ser if raw_ser is not None else defaults["ser_premium_pct"])
    ser_factor = 1.0 + (ser_pct / 100.0)
    social_rate = defaults["social_discount_rate_pct"] / 100.0
    raw_ext = getattr(assumptions, "ecba_externalities_annual", None)
    raw_mult = getattr(assumptions, "economic_benefit_multiplier", None)
    ext_annual = float(raw_ext if raw_ext is not None else 0.0)
    econ_mult = max(1.0, float(raw_mult if raw_mult is not None else 1.35))

    raw_cap_fx = getattr(assumptions, "fx_capex_share_pct", None)
    raw_rev_fx = getattr(assumptions, "fx_revenue_share_pct", None)
    raw_opex_fx = getattr(assumptions, "fx_opex_share_pct", None)
    cap_fx_s = max(0.0, min(1.0, float(raw_cap_fx if raw_cap_fx is not None else 50.0) / 100.0))
    rev_fx_s = max(0.0, min(1.0, float(raw_rev_fx if raw_rev_fx is not None else 0.0) / 100.0))
    opex_fx_s = max(0.0, min(1.0, float(raw_opex_fx if raw_opex_fx is not None else 25.0) / 100.0))
    sec_prof = SECTOR_ECONOMIC_PROFILES.get(sec_code, SECTOR_ECONOMIC_PROFILES["services"])
    payroll_share = float(sec_prof.get("payroll_opex_share", 0.28))
    unskilled_share = max(0.0, min(1.0 - opex_fx_s, payroll_share * 0.65))
    local_opex_share = max(0.0, 1.0 - opex_fx_s - unskilled_share)

    econ_i0 = round(i0 * ((1.0 - cap_fx_s) * scf + cap_fx_s * ser_factor), 2)
    econ_cf = [-econ_i0]
    econ_opex_list: list[float] = []
    vab_list: list[float] = []
    for idx in range(1, len(cf.free_cash_flow)):
        rev_t = cf.revenue[idx] if idx < len(cf.revenue) else 0.0
        opex_t = cf.opex[idx] if idx < len(cf.opex) else 0.0
        sust_t = cf.sustaining_capex[idx] if idx < len(cf.sustaining_capex) else 0.0
        ebitda_t = cf.ebitda[idx] if idx < len(cf.ebitda) else (rev_t - opex_t)
        econ_rev = rev_t * ((1.0 - rev_fx_s) * scf + rev_fx_s * ser_factor)
        econ_opex = opex_t * (unskilled_share * swr + opex_fx_s * ser_factor + local_opex_share * scf)
        econ_opex_list.append(econ_opex)
        spillover = rev_t * scf * (econ_mult - 1.0)
        econ_net_t = round(econ_rev - econ_opex - sust_t * scf + spillover + ext_annual, 2)
        econ_cf.append(econ_net_t)
        vab_list.append(round(ebitda_t + opex_t * payroll_share + ext_annual, 2))

    enpv = fm.npv(social_rate, econ_cf)
    eirr = fm.irr(econ_cf)
    pv_benefits = sum(max(0.0, econ_cf[idx]) / ((1.0 + social_rate) ** idx) for idx in range(1, len(econ_cf)))
    pv_costs = econ_i0 + sum(
        max(0.0, -econ_cf[idx]) / ((1.0 + social_rate) ** idx) for idx in range(1, len(econ_cf))
    )
    bcr = round(pv_benefits / pv_costs, 4) if pv_costs > 0 else 0.0
    vfm_pct = round(max(-25.0, min(35.0, (enpv - financial_npv) / i0 * 12.0)) if (is_ppp and i0 > 0) else 0.0, 2)
    summary = {
        "country": country_code.upper(),
        "scf": round(scf, 3),
        "swr": round(swr, 3),
        "ser_premium_pct": round(ser_pct, 2),
        "social_discount_rate_pct": round(social_rate * 100.0, 2),
        "economic_capex": econ_i0,
        "economic_opex_avg": round(sum(econ_opex_list) / len(econ_opex_list), 2) if econ_opex_list else 0.0,
        "externalities_annual": round(ext_annual, 2),
        "value_added_annual_avg": round(sum(vab_list) / len(vab_list), 2) if vab_list else 0.0,
        "economic_cash_flow": econ_cf,
        "enpv": round(enpv, 2),
        "eirr": round(eirr, 4) if eirr is not None else None,
        "bcr": bcr,
    }
    return enpv, eirr, bcr, vfm_pct, summary


def _project_operational_series(
    assumptions: FinancialAssumptions,
    horizon_years: int,
    constr_yrs: int,
    base_revenue: float,
    base_opex: float,
    rev_g: float,
    opex_g: float,
    avail_pay: float,
) -> tuple[list[float], list[float], list[dict], list[dict]]:
    """Projeta receitas multi-fonte (com CAGR individual) e OPEX fixo vs variável (Ano 0..N)."""
    rev_series = [0.0] * (horizon_years + 1)
    rev_excl_avail = [0.0] * (horizon_years + 1)
    opex_series = [0.0] * (horizon_years + 1)
    stream_rows: list[dict] = []
    opex_rows: list[dict] = []

    raw_streams = getattr(assumptions, "revenue_streams", None) or []
    active_streams: list[dict] = []
    for st in raw_streams:
        if not isinstance(st, dict):
            continue
        if st.get("enabled", True) is False:
            continue
        if str(st.get("regulatory_status") or "allowed").lower().strip() == "excluded_by_regulation":
            continue
        amt = st.get("annual_amount")
        if amt in (None, ""):
            try:
                amt_val = float(st.get("volume") or 0.0) * float(st.get("unit_price") or 0.0)
            except (TypeError, ValueError):
                amt_val = 0.0
        else:
            try:
                amt_val = float(amt)
            except (TypeError, ValueError):
                amt_val = 0.0
        if amt_val > 0:
            try:
                g_val = float(st["growth_rate_pct"]) / 100.0 if st.get("growth_rate_pct") not in (None, "") else rev_g
            except (TypeError, ValueError):
                g_val = rev_g
            active_streams.append({**st, "_amt": amt_val, "_g": g_val})

    active_sum = sum(st["_amt"] for st in active_streams)
    if active_streams and active_sum > 0:
        rev_scale = base_revenue / active_sum
        for st in active_streams:
            st_series = [0.0] * (horizon_years + 1)
            st_base = st["_amt"] * rev_scale
            g_i = st["_g"]
            for year in range(1, horizon_years + 1):
                if year > constr_yrs:
                    op_yr = year - constr_yrs
                    val_y = round(st_base * ((1.0 + g_i) ** (op_yr - 1)), 2)
                    st_series[year] = val_y
                    rev_excl_avail[year] = round(rev_excl_avail[year] + val_y, 2)
            stream_rows.append(
                {
                    "name": str(st.get("name") or "Receita"),
                    "category": str(st.get("category") or "Operacional"),
                    "billing_model": str(st.get("billing_model") or "Recorrente"),
                    "growth_rate_pct": round(g_i * 100.0, 2),
                    "y1_amount": round(st_base, 2),
                    "series": st_series,
                }
            )
        for year in range(1, horizon_years + 1):
            if year > constr_yrs:
                rev_series[year] = round(rev_excl_avail[year] + avail_pay, 2)
    else:
        for year in range(1, horizon_years + 1):
            if year > constr_yrs:
                op_yr = year - constr_yrs
                core = round(base_revenue * ((1.0 + rev_g) ** (op_yr - 1)), 2)
                rev_excl_avail[year] = core
                rev_series[year] = round(core + avail_pay, 2)

    raw_opex_bd = getattr(assumptions, "opex_breakdown", None) or []
    active_opex: list[dict] = []
    for ob in raw_opex_bd:
        if not isinstance(ob, dict):
            continue
        try:
            amt_ob = float(ob.get("annual_amount") or 0.0)
        except (TypeError, ValueError):
            amt_ob = 0.0
        if amt_ob > 0:
            beh = str(ob.get("cost_behavior") or "fixed").lower().strip()
            if beh not in ("fixed", "variable"):
                beh = "fixed"
            try:
                g_ob = (
                    float(ob["growth_rate_pct"]) / 100.0
                    if ob.get("growth_rate_pct") not in (None, "")
                    else None
                )
            except (TypeError, ValueError):
                g_ob = None
            active_opex.append({**ob, "_amt": amt_ob, "_beh": beh, "_g": g_ob})

    opex_sum = sum(ob["_amt"] for ob in active_opex)
    if active_opex and opex_sum > 0:
        opex_scale = base_opex / opex_sum
        ref_rev_y1 = getattr(assumptions, "_reference_revenue_year1", None)
        denom_rev = (
            float(ref_rev_y1)
            if getattr(assumptions, "opex_annual", None) is not None
            and ref_rev_y1 not in (None, "")
            and float(ref_rev_y1) > 0
            else base_revenue
        )
        grouped: dict[str, dict] = {}
        for ob in active_opex:
            grp_code = str(ob.get("group_code") or ob.get("category") or "operational_costs")
            grp_lbl = str(ob.get("group_label") or ob.get("category") or grp_code)
            beh = ob["_beh"]
            ob_base = ob["_amt"] * opex_scale
            g_custom = ob["_g"]
            ob_series = [0.0] * (horizon_years + 1)
            for year in range(1, horizon_years + 1):
                if year > constr_yrs:
                    op_yr = year - constr_yrs
                    if g_custom is not None:
                        val_y = round(ob_base * ((1.0 + g_custom) ** (op_yr - 1)), 2)
                    elif beh == "variable" and denom_rev > 0:
                        rev_idx = rev_excl_avail[year] / denom_rev
                        val_y = round(ob_base * rev_idx, 2)
                    else:
                        val_y = round(ob_base * ((1.0 + opex_g) ** (op_yr - 1)), 2)
                    ob_series[year] = val_y
                    opex_series[year] = round(opex_series[year] + val_y, 2)
            bucket = grouped.setdefault(
                f"{grp_code}:{beh}",
                {
                    "group_code": grp_code,
                    "label": grp_lbl,
                    "cost_behavior": beh,
                    "y1_amount": 0.0,
                    "series": [0.0] * (horizon_years + 1),
                },
            )
            bucket["y1_amount"] = round(bucket["y1_amount"] + ob_base, 2)
            for yr in range(1, horizon_years + 1):
                bucket["series"][yr] = round(bucket["series"][yr] + ob_series[yr], 2)
        opex_rows = list(grouped.values())
    else:
        for year in range(1, horizon_years + 1):
            if year > constr_yrs:
                op_yr = year - constr_yrs
                opex_series[year] = round(base_opex * ((1.0 + opex_g) ** (op_yr - 1)), 2)

    return rev_series, opex_series, stream_rows, opex_rows


def _build_year1_monthly_treasury(
    *,
    cash_0: float,
    rev_y1: float,
    opex_y1: float,
    tax_y1: float,
    debt_service_y1: float,
    rec_days: int,
    pay_days: int,
    ramp_months: int,
    is_construction_y1: bool,
    opex_by_group: list[dict],
    seasonality_weights: list[float] | None = None,
) -> list[dict]:
    """Constrói mapa mensal de tesouraria do Ano 1 (M1..M12) com sazonalidade, rampa e prazos."""
    var_y1 = sum(g["y1_amount"] for g in opex_by_group if g.get("cost_behavior") == "variable")
    fix_y1 = max(0.0, opex_y1 - var_y1)
    if is_construction_y1:
        weights = [0.0] * 12
    elif seasonality_weights and len(seasonality_weights) == 12 and sum(max(0.0, float(x)) for x in seasonality_weights) > 0:
        clean_s = [max(0.0, float(x)) for x in seasonality_weights]
        tot_s = sum(clean_s)
        weights = [x / tot_s for x in clean_s]
    elif ramp_months and ramp_months > 0:
        ramp = max(1, min(12, int(ramp_months)))
        raw_w = [min(1.0, (m + 1) / ramp) for m in range(12)]
        total_w = sum(raw_w) or 12.0
        weights = [w / total_w for w in raw_w]
    else:
        weights = [1.0 / 12.0] * 12

    rec_lag_frac = min(0.75, max(0.0, float(rec_days) / 60.0))
    pay_lag_frac = min(0.75, max(0.0, float(pay_days) / 60.0))

    monthly_rows: list[dict] = []
    running_cash = float(cash_0)
    prev_rec_hold = 0.0
    prev_pay_hold = 0.0
    m_fix_opex = round(fix_y1 / 12.0, 2)
    m_tax = round(tax_y1 / 12.0, 2)
    m_ds = round(debt_service_y1 / 12.0, 2)

    for m_idx in range(12):
        w = weights[m_idx]
        m_rev_accrued = round(rev_y1 * w, 2)
        m_var_opex = round(var_y1 * w, 2)
        m_opex_accrued = round(m_fix_opex + m_var_opex, 2)
        m_ebitda = round(m_rev_accrued - m_opex_accrued, 2)

        # Caixa efectivo ajustado pelo desfasamento clientes/fornecedores nos primeiros meses
        if m_idx == 11:
            cash_in = round(m_rev_accrued + prev_rec_hold, 2)
            cash_out_opex = round(m_opex_accrued + prev_pay_hold, 2)
            prev_rec_hold = 0.0
            prev_pay_hold = 0.0
        else:
            deferred_in = round(m_rev_accrued * rec_lag_frac, 2)
            cash_in = round(m_rev_accrued - deferred_in + prev_rec_hold, 2)
            prev_rec_hold = deferred_in

            deferred_out = round(m_opex_accrued * pay_lag_frac, 2)
            cash_out_opex = round(m_opex_accrued - deferred_out + prev_pay_hold, 2)
            prev_pay_hold = deferred_out

        net_cf = round(cash_in - cash_out_opex - m_tax - m_ds, 2)
        running_cash = round(running_cash + net_cf, 2)
        monthly_rows.append(
            {
                "month": f"M{m_idx + 1}",
                "month_index": m_idx + 1,
                "revenue": m_rev_accrued,
                "opex": m_opex_accrued,
                "ebitda": m_ebitda,
                "tax": m_tax,
                "debt_service": m_ds,
                "net_cash_flow": net_cf,
                "closing_cash": running_cash,
            }
        )
    return monthly_rows


class ViabilityCalculator(IFinancialCalculator):
    """Motor de cálculo financeiro V2.0 (Single Source of Truth, FCFF/FCFE, Price/SAC, Balanço PGC)."""

    def build_cash_flows(
        self, assumptions: FinancialAssumptions, horizon_years: int, initial_investment: float
    ) -> CashFlowProjection:
        rev_g = float(assumptions.revenue_growth_rate) / 100
        opex_g = float(assumptions.opex_growth_rate) / 100
        tax = float(assumptions.tax_rate) / 100
        int_rate = float(assumptions.interest_rate) / 100
        debt_pct = float(assumptions.debt_ratio) / 100
        dep_years = max(assumptions.depreciation_years, 1)
        salvage_pct = max(0.0, float(assumptions.salvage_value_pct)) / 100.0
        wc_pct = float(assumptions.working_capital_pct) / 100

        base_revenue = float(assumptions.annual_revenue_year1)
        base_opex = float(assumptions.opex_annual) if assumptions.opex_annual is not None else base_revenue * 0.4

        stock_days = max(0, int(getattr(assumptions, "nfm_stock_days", 30)))
        rec_days = max(0, int(getattr(assumptions, "nfm_receivable_days", 15)))
        pay_days = max(0, int(getattr(assumptions, "nfm_payable_days", 30)))
        reserve_months = max(0.0, float(getattr(assumptions, "treasury_reserve_months", 1.5)))

        inv_1 = base_opex * (stock_days / 365.0)
        rec_1 = base_revenue * (rec_days / 365.0)
        pay_1 = base_opex * (pay_days / 365.0)
        nfm_days_base = max(0.0, inv_1 + rec_1 - pay_1) + base_opex * (reserve_months / 12.0)
        nfm_pct_base = base_revenue * wc_pct
        nfm_initial = round(max(nfm_pct_base, nfm_days_base), 2)

        capex_total = round(float(initial_investment), 2)
        global_i0 = round(capex_total + nfm_initial, 2)

        loan_term = max(1, int(getattr(assumptions, "loan_term_years", None) or horizon_years))
        amort_system = getattr(assumptions, "amortization_system", "price") or "price"
        constr_yrs = max(0, min(5, min(max(0, horizon_years - 1), int(getattr(assumptions, "construction_years", 0) or 0))))
        grace_years = max(int(getattr(assumptions, "grace_period_years", 0) or 0), constr_yrs)
        sust_pct = max(0.0, min(25.0, float(getattr(assumptions, "sustaining_capex_pct", 0) or 0))) / 100.0
        vgf_pct = max(0.0, min(100.0, float(getattr(assumptions, "vgf_grant_pct", 0) or 0))) / 100.0
        avail_pay = max(0.0, float(getattr(assumptions, "availability_payment_annual", 0) or 0))

        vgf_grant_amount = round(min(global_i0, capex_total * vgf_pct), 2)
        private_i0 = round(max(0.0, global_i0 - vgf_grant_amount), 2)

        explicit_eq = getattr(assumptions, "equity_amount", None)
        if explicit_eq is not None and float(explicit_eq) > 0:
            equity_capital = round(min(float(explicit_eq), private_i0), 2)
            debt = round(max(0.0, private_i0 - equity_capital), 2)
        else:
            debt = round(private_i0 * debt_pct, 2)
            equity_capital = round(private_i0 - debt, 2)

        amort_schedule = fm.build_amortization_schedule(
            debt,
            int_rate,
            loan_term,
            system=amort_system,
            grace_years=grace_years,
            balloon_pct=float(getattr(assumptions, "balloon_pct", 0.0) or 0.0),
            moratorium_type=str(getattr(assumptions, "moratorium_type", "interest_only") or "interest_only"),
            step_up_pct=float(getattr(assumptions, "step_up_pct", 0.0) or 0.0),
        )

        salvage_target = round(capex_total * salvage_pct, 2)
        depreciable_base = max(0.0, round(capex_total - salvage_target, 2))
        annual_dep = round(depreciable_base / dep_years, 2)

        cf = CashFlowProjection()
        cf.years = list(range(horizon_years + 1))
        cf.capex_initial = capex_total
        cf.nfm_initial = nfm_initial
        cf.global_investment_i0 = global_i0
        cf.vgf_grant_amount = vgf_grant_amount
        cf.construction_years = constr_yrs

        # Ano 0 (Investimento Global I0 = CAPEX + NFM0; privado líquido = I0 - VGF)
        inv_0 = min(nfm_initial, round(inv_1, 2))
        cash_0 = round(nfm_initial - inv_0, 2)
        net_trade_wc_prev = inv_0

        cf.revenue.append(0.0)
        cf.opex.append(0.0)
        cf.ebitda.append(0.0)
        cf.depreciation.append(0.0)
        cf.ebit.append(0.0)
        cf.interest.append(0.0)
        cf.ebt.append(0.0)
        cf.tax.append(0.0)
        cf.net_income.append(0.0)
        cf.working_capital.append(nfm_initial)
        cf.delta_working_capital.append(nfm_initial)
        cf.closing_cash.append(cash_0)
        cf.free_cash_flow.append(-private_i0)  # FCFF Ano 0 = -I0 privado líquido de subvenção VGF
        cf.fcfe.append(-equity_capital)
        cf.cfads.append(0.0)
        cf.debt_principal.append(0.0)
        cf.debt_service.append(0.0)
        cf.debt_balance.append(debt)
        cf.dscr_annual.append(None)
        cf.sustaining_capex.append(0.0)

        cumulative = -private_i0
        cf.cumulative_fcf.append(cumulative)

        # Balanço Ano 0
        assets_0 = round(capex_total + inv_0 + cash_0, 2)
        total_eq_0 = round(equity_capital + vgf_grant_amount, 2)
        eq_liab_0 = round(total_eq_0 + debt, 2)
        cf.balance_sheet.append(
            {
                "year": 0,
                "non_current_gross": capex_total,
                "accumulated_depreciation": 0.0,
                "non_current_net": capex_total,
                "inventory": inv_0,
                "receivables": 0.0,
                "cash": cash_0,
                "current_assets": round(inv_0 + cash_0, 2),
                "total_assets": assets_0,
                "share_capital": equity_capital,
                "capital_grants": vgf_grant_amount,
                "retained_earnings": 0.0,
                "net_income_yr": 0.0,
                "total_equity": total_eq_0,
                "debt_long_term": debt,
                "payables": 0.0,
                "bank_overdraft": 0.0,
                "current_liabilities": 0.0,
                "total_equity_and_liabilities": eq_liab_0,
                "balance_diff": round(assets_0 - eq_liab_0, 2),
            }
        )

        cum_dep = 0.0
        base_cum_dep = 0.0
        gross_fixed_t = capex_total
        cash_ledger = cash_0
        retained_prior = 0.0
        prev_debt = debt
        sust_vintages: list[tuple[int, int, float]] = []
        rev_series, opex_series, stream_rows, opex_rows = _project_operational_series(
            assumptions=assumptions,
            horizon_years=horizon_years,
            constr_yrs=constr_yrs,
            base_revenue=base_revenue,
            base_opex=base_opex,
            rev_g=rev_g,
            opex_g=opex_g,
            avail_pay=avail_pay,
        )
        cf.revenue_by_stream = stream_rows
        cf.opex_by_group = opex_rows

        pre_rows: list[dict] = []
        ebit_series = [0.0]
        ebt_series = [0.0]

        for year in range(1, horizon_years + 1):
            revenue = rev_series[year]
            opex = opex_series[year]
            if year <= constr_yrs:
                base_dep_t = 0.0
                sust_capex_t = 0.0
            else:
                op_yr = year - constr_yrs
                legal_series = getattr(assumptions, "legal_depreciation_series", None)
                if getattr(assumptions, "use_legal_depreciation_table", False) and isinstance(legal_series, list) and year < len(legal_series):
                    base_dep_t = round(min(max(0.0, float(legal_series[year])), max(0.0, capex_total - base_cum_dep)), 2)
                elif op_yr < dep_years:
                    base_dep_t = round(min(annual_dep, max(0.0, depreciable_base - base_cum_dep)), 2)
                elif op_yr == dep_years:
                    base_dep_t = round(max(0.0, depreciable_base - base_cum_dep), 2)
                else:
                    base_dep_t = 0.0
                sust_capex_t = round(capex_total * sust_pct, 2)

            # CAPEX de manutenção: capitalizado e depreciado por vintage (vida útil dep_years, residual salvage_pct)
            gross_fixed_t = round(gross_fixed_t + sust_capex_t, 2)
            if sust_capex_t > 0:
                annual_sust_dep = round(sust_capex_t * (1.0 - salvage_pct) / dep_years, 2)
                if annual_sust_dep > 0:
                    sust_vintages.append((year, year + dep_years - 1, annual_sust_dep))
            sust_dep_t = sum(ann for s_y, e_y, ann in sust_vintages if s_y <= year <= e_y)
            base_cum_dep = round(base_cum_dep + base_dep_t, 2)
            depreciation = round(
                min(max(0.0, base_dep_t + sust_dep_t), max(0.0, gross_fixed_t - cum_dep)), 2
            )

            ebitda = round(revenue - opex, 2)
            ebit = round(ebitda - depreciation, 2)

            if year <= len(amort_schedule):
                sched = amort_schedule[year - 1]
                interest = sched["interest"]
                principal_pay = sched["principal"]
                sched_payment = sched["payment"]
                closing_debt = sched["closing_balance"]
            else:
                interest = 0.0
                principal_pay = 0.0
                sched_payment = 0.0
                closing_debt = prev_debt
            # Juros capitalizados (full_moratorium / PIK): não saem de caixa no período
            pik_interest = max(0.0, round(principal_pay + interest - sched_payment, 2))

            prev_debt = closing_debt
            ebt = round(ebit - interest, 2)

            inv_t = round(opex * (stock_days / 365.0), 2)
            rec_t = round(revenue * (rec_days / 365.0), 2)
            pay_t = round(opex * (pay_days / 365.0), 2)
            net_trade_wc_t = round(inv_t + rec_t - pay_t, 2)
            delta_wc = round(net_trade_wc_t - net_trade_wc_prev, 2)
            net_trade_wc_prev = net_trade_wc_t

            cum_dep = round(cum_dep + depreciation, 2)
            non_current_net_t = round(max(0.0, gross_fixed_t - cum_dep), 2)

            ebit_series.append(ebit)
            ebt_series.append(ebt)
            pre_rows.append(
                {
                    "year": year,
                    "revenue": revenue,
                    "opex": opex,
                    "ebitda": ebitda,
                    "depreciation": depreciation,
                    "ebit": ebit,
                    "interest": interest,
                    "principal_pay": principal_pay,
                    "sched_payment": sched_payment,
                    "pik_interest": pik_interest,
                    "closing_debt": closing_debt,
                    "ebt": ebt,
                    "inv_t": inv_t,
                    "rec_t": rec_t,
                    "pay_t": pay_t,
                    "net_trade_wc_t": net_trade_wc_t,
                    "delta_wc": delta_wc,
                    "gross_fixed_t": gross_fixed_t,
                    "cum_dep": cum_dep,
                    "non_current_net_t": non_current_net_t,
                    "sust_capex_t": sust_capex_t,
                }
            )

        # Reporte FIFO de Prejuízos Fiscais (EBT alavancado e EBIT unlevered)
        raw_carry_yrs = getattr(assumptions, "tax_loss_carryforward_years", None)
        carry_yrs = max(0, int(raw_carry_yrs if raw_carry_yrs is not None else 5))
        lev_taxes, _lev_offsets, nol_pools = fm.apply_tax_loss_carryforward(
            ebt_series, tax, carry_yrs, includes_year_zero=True
        )
        unlev_taxes, _unlev_offsets, _unlev_pools = fm.apply_tax_loss_carryforward(
            ebit_series, tax, carry_yrs, includes_year_zero=True
        )
        cf.unlevered_tax = [0.0] + [unlev_taxes[idx] for idx in range(1, horizon_years + 1)]
        cf.tax_loss_carryforward = [0.0] + [nol_pools[idx] for idx in range(1, horizon_years + 1)]

        for item in pre_rows:
            year = item["year"]
            revenue = item["revenue"]
            opex = item["opex"]
            ebitda = item["ebitda"]
            depreciation = item["depreciation"]
            ebit = item["ebit"]
            interest = item["interest"]
            principal_pay = item["principal_pay"]
            sched_payment = item["sched_payment"]
            pik_interest = item["pik_interest"]
            closing_debt = item["closing_debt"]
            ebt = item["ebt"]
            inv_t = item["inv_t"]
            rec_t = item["rec_t"]
            pay_t = item["pay_t"]
            net_trade_wc_t = item["net_trade_wc_t"]
            delta_wc = item["delta_wc"]
            gross_fixed_t = item["gross_fixed_t"]
            cum_dep = item["cum_dep"]
            non_current_net_t = item["non_current_net_t"]
            sust_capex_t = item["sust_capex_t"]

            tax_amt = lev_taxes[year]
            unlevered_tax = unlev_taxes[year]
            net_income = round(ebt - tax_amt, 2)

            if year == horizon_years:
                tv_method = str(getattr(assumptions, "terminal_value_method", "salvage") or "salvage").lower()
                if tv_method == "gordon_growth":
                    steady_reinvest = max(sust_capex_t, depreciation)
                    pre_tv_fcff = ebit - unlevered_tax + depreciation - delta_wc - steady_reinvest
                    raw_g_rate = getattr(assumptions, "perpetuity_growth_rate", None)
                    g_rate = float(raw_g_rate if raw_g_rate is not None else 2.5) / 100.0
                    w_rate = float(assumptions.discount_rate) / 100.0
                    tv_gordon = fm.gordon_terminal_value(pre_tv_fcff, w_rate, g_rate)
                    terminal_salvage = round(max(non_current_net_t, tv_gordon), 2)
                    wc_recovery_n = 0.0
                elif tv_method == "exit_multiple":
                    raw_exit_mult = getattr(assumptions, "exit_ebitda_multiple", None)
                    exit_mult = max(0.5, float(raw_exit_mult if raw_exit_mult is not None else 5.0))
                    terminal_salvage = round(max(non_current_net_t, ebitda * exit_mult), 2)
                    wc_recovery_n = 0.0
                else:
                    terminal_salvage = round(non_current_net_t, 2)
                    wc_recovery_n = (
                        round(net_trade_wc_t + cash_0, 2)
                        if bool(getattr(assumptions, "recover_working_capital_at_exit", False))
                        else 0.0
                    )
                cf.salvage_terminal = terminal_salvage
                cf.wc_recovery_terminal = wc_recovery_n
                terminal_total = round(terminal_salvage + wc_recovery_n, 2)
                # Valor Terminal do Accionista deduz dívida remanescente no fecho do horizonte
                equity_terminal = round(max(0.0, terminal_total - closing_debt), 2)
                cf.salvage_terminal_equity = equity_terminal
            else:
                terminal_salvage = 0.0
                wc_recovery_n = 0.0
                terminal_total = 0.0
                equity_terminal = 0.0

            # FCFF (Fluxo Livre do Projecto, antes do serviço da dívida)
            fcff_t = round(ebit - unlevered_tax + depreciation - delta_wc - sust_capex_t + terminal_total, 2)

            # FCFE operacional (tesouraria) e FCFE do accionista (com Valor Terminal líquido da dívida remanescente)
            fcfe_op_t = round(
                net_income + depreciation - delta_wc - sust_capex_t - principal_pay + pik_interest, 2
            )
            fcfe_t = round(fcfe_op_t + equity_terminal, 2)

            # CFADS (Fase 1.3): EBITDA - Imposto_Industrial - ΔNFM - CAPEX manutenção
            cfads_t = round(ebitda - tax_amt - delta_wc - sust_capex_t, 2)
            debt_service_t = round(sched_payment, 2)
            dscr_t = round(cfads_t / debt_service_t, 4) if debt_service_t > 0 else None

            cash_ledger = round(cash_ledger + fcfe_op_t, 2)
            cash_asset_t = round(max(0.0, cash_ledger), 2)
            overdraft_t = round(max(0.0, -cash_ledger), 2)

            cf.revenue.append(revenue)
            cf.opex.append(opex)
            cf.ebitda.append(ebitda)
            cf.depreciation.append(depreciation)
            cf.ebit.append(ebit)
            cf.interest.append(interest)
            cf.ebt.append(ebt)
            cf.tax.append(tax_amt)
            cf.net_income.append(net_income)
            cf.working_capital.append(net_trade_wc_t)
            cf.delta_working_capital.append(delta_wc)
            cf.closing_cash.append(cash_ledger)
            cf.free_cash_flow.append(fcff_t)
            cf.fcfe.append(fcfe_t)
            cf.cfads.append(cfads_t)
            cf.debt_principal.append(principal_pay)
            cf.debt_service.append(debt_service_t)
            cf.debt_balance.append(closing_debt)
            cf.dscr_annual.append(dscr_t)
            cf.sustaining_capex.append(sust_capex_t)

            cumulative = round(cumulative + fcff_t, 2)
            cf.cumulative_fcf.append(cumulative)

            # Balanço Previsional PGC (equação patrimonial exacta)
            current_assets_t = round(inv_t + rec_t + cash_asset_t, 2)
            total_assets_t = round(non_current_net_t + current_assets_t, 2)

            total_equity_t = round(equity_capital + vgf_grant_amount + retained_prior + net_income, 2)
            current_liab_t = round(pay_t + overdraft_t, 2)
            total_eq_liab_t = round(total_equity_t + closing_debt + current_liab_t, 2)

            cf.balance_sheet.append(
                {
                    "year": year,
                    "non_current_gross": gross_fixed_t,
                    "accumulated_depreciation": cum_dep,
                    "non_current_net": non_current_net_t,
                    "inventory": inv_t,
                    "receivables": rec_t,
                    "cash": cash_asset_t,
                    "current_assets": current_assets_t,
                    "total_assets": total_assets_t,
                    "share_capital": equity_capital,
                    "capital_grants": vgf_grant_amount,
                    "retained_earnings": round(retained_prior, 2),
                    "net_income_yr": net_income,
                    "total_equity": total_equity_t,
                    "debt_long_term": closing_debt,
                    "payables": pay_t,
                    "bank_overdraft": overdraft_t,
                    "current_liabilities": current_liab_t,
                    "total_equity_and_liabilities": total_eq_liab_t,
                    "balance_diff": round(total_assets_t - total_eq_liab_t, 2),
                }
            )
            retained_prior = round(retained_prior + net_income, 2)

        cf.monthly_year1 = _build_year1_monthly_treasury(
            cash_0=cash_0,
            rev_y1=cf.revenue[1] if len(cf.revenue) > 1 else 0.0,
            opex_y1=cf.opex[1] if len(cf.opex) > 1 else 0.0,
            tax_y1=cf.tax[1] if len(cf.tax) > 1 else 0.0,
            debt_service_y1=cf.debt_service[1] if len(cf.debt_service) > 1 else 0.0,
            rec_days=rec_days,
            pay_days=pay_days,
            ramp_months=int(getattr(assumptions, "year1_ramp_months", 0) or 0),
            is_construction_y1=(constr_yrs >= 1),
            opex_by_group=opex_rows,
            seasonality_weights=getattr(assumptions, "year1_seasonality_weights", None),
        )

        disc_dec = float(assumptions.discount_rate) / 100.0
        cf.expansion_summary = _compute_expansion_summary(
            assumptions, cf, horizon_years, tax, disc_dec, equity_capital, debt
        )
        _proj_ccy = (getattr(assumptions, "currency", None) or "AOA").strip().upper() or "AOA"
        cf.dual_currency_summary = _compute_dual_currency_summary(
            assumptions, cf, _proj_ccy, debt
        )
        return cf

    def calculate_indicators(
        self,
        assumptions: FinancialAssumptions,
        cash_flows: CashFlowProjection,
        initial_investment: float,
        horizon_years: int,
        currency: str = "AOA",
        language: str = "pt",
    ) -> FinancialAnalysisResult:
        lang = normalize_report_lang(language)
        ccy = (currency or "AOA").strip().upper() or "AOA"
        rate = float(assumptions.discount_rate) / 100
        tax_rate_f = float(assumptions.tax_rate) / 100
        fcff = cash_flows.free_cash_flow
        fcfe = cash_flows.fcfe or []
        i0 = cash_flows.global_investment_i0 or (abs(fcff[0]) if fcff else initial_investment)
        vgf_amt_calc = float(getattr(cash_flows, "vgf_grant_amount", 0.0) or 0.0)
        private_i0_calc = round(max(0.0, i0 - vgf_amt_calc), 2)
        capital_base_priv = (
            private_i0_calc
            if (vgf_amt_calc > 0 and fcff and abs(abs(fcff[0]) - private_i0_calc) <= 1.0)
            else i0
        )
        total_revenue = sum(cash_flows.revenue[1:])
        total_opex = sum(cash_flows.opex[1:])
        total_ebitda = sum(cash_flows.ebitda[1:])
        total_net_income = sum(cash_flows.net_income[1:])
        total_dep = sum(cash_flows.depreciation[1:])
        total_interest = sum(cash_flows.interest[1:])
        unlev_tax_series = getattr(cash_flows, "unlevered_tax", None) or []
        if len(unlev_tax_series) >= len(cash_flows.ebit):
            total_nopat = sum(
                float(eb) - float(ut) for eb, ut in zip(cash_flows.ebit[1:], unlev_tax_series[1:])
            )
        else:
            total_nopat = sum(eb - max(0.0, eb * tax_rate_f) for eb in cash_flows.ebit[1:])

        bs0 = cash_flows.balance_sheet[0] if cash_flows.balance_sheet else {}
        if bs0 and ("share_capital" in bs0 or "debt_long_term" in bs0):
            equity = float(bs0.get("share_capital", 0.0))
            debt = float(bs0.get("debt_long_term", 0.0))
        else:
            explicit_eq = getattr(assumptions, "equity_amount", None)
            if explicit_eq is not None and float(explicit_eq) > 0:
                equity = round(min(float(explicit_eq), i0), 2)
                debt = round(max(0.0, i0 - equity), 2)
            else:
                debt = round(i0 * float(assumptions.debt_ratio) / 100, 2)
                equity = round(i0 - debt, 2)
        eff_debt_ratio = fm.safe_div(debt, i0) * 100.0 if i0 > 0 else float(assumptions.debt_ratio)

        from app.domain.catalog.country_packs import compute_capm_wacc

        capm_audit = compute_capm_wacc(
            country_code=getattr(assumptions, "country", None) or "AO",
            currency=ccy,
            debt_ratio_pct=eff_debt_ratio,
            interest_rate_pct=float(assumptions.interest_rate if assumptions.interest_rate is not None else 0.0),
            tax_rate_pct=float(assumptions.tax_rate if assumptions.tax_rate is not None else 25.0),
            applied_wacc_pct=float(assumptions.discount_rate),
        )
        # Taxa de desconto própria do accionista (Ke): em projecto alavancado nunca inferior ao Ke CAPM / implícito
        if debt <= 0.0 or eff_debt_ratio < 1e-6:
            ke_pct = float(assumptions.discount_rate)
        else:
            kd_at_pct = float(assumptions.interest_rate if assumptions.interest_rate is not None else 0.0) * (1.0 - tax_rate_f)
            w_d_frac = eff_debt_ratio / 100.0
            w_e_frac = max(0.01, 1.0 - w_d_frac)
            implied_ke = (float(assumptions.discount_rate) - w_d_frac * kd_at_pct) / w_e_frac
            ke_pct = round(max(float(capm_audit["ke_pct"]), implied_ke), 2)
        ke_rate = ke_pct / 100.0

        last_revenue = cash_flows.revenue[-1] if len(cash_flows.revenue) > 1 else 0.0
        last_ebitda = cash_flows.ebitda[-1] if len(cash_flows.ebitda) > 1 else 0.0

        vpl = fm.npv(rate, fcff)
        tir = fm.irr(fcff)
        mirr_val = fm.mirr(fcff, rate, rate)
        payback = fm.payback_period(fcff)
        dpayback = fm.discounted_payback(rate, fcff)
        pi = fm.profitability_index(rate, fcff)

        vpl_equity = fm.npv(ke_rate, fcfe) if fcfe else None
        tir_equity = fm.irr(fcfe) if fcfe else None
        fcff_irr_roots = fm.irr_roots(fcff)
        has_multiple_irr = len(fcff_irr_roots) > 1

        roi = fm.safe_div(total_net_income, i0) * 100
        roe = fm.safe_div(total_net_income, equity) * 100
        avg_assets = (
            sum(float(b.get("total_assets", 0.0)) for b in cash_flows.balance_sheet) / len(cash_flows.balance_sheet)
            if cash_flows.balance_sheet
            else i0
        )
        avg_annual_net_income = (total_net_income / horizon_years) if horizon_years else 0.0
        roa = fm.safe_div(avg_annual_net_income, avg_assets) * 100
        roic = fm.safe_div(total_nopat, capital_base_priv) * 100
        ebitda_margin = fm.safe_div(total_ebitda, total_revenue) * 100
        net_margin = fm.safe_div(total_net_income, total_revenue) * 100
        gross_margin = fm.safe_div(total_revenue - total_opex, total_revenue) * 100
        opex_ratio = fm.safe_div(total_opex, total_revenue) * 100

        # DSCR real por ano (em projectos com fase EPC de construção, avalia-se a solvabilidade operacional)
        op_start = 1 + int(getattr(cash_flows, "construction_years", 0) or 0)
        dscr_values = [d for d in cash_flows.dscr_annual[op_start:] if d is not None]
        if not dscr_values:
            dscr_values = [d for d in cash_flows.dscr_annual[1:] if d is not None]
        raw_dscr_min = min(dscr_values) if dscr_values else None
        raw_dscr_avg = (sum(dscr_values) / len(dscr_values)) if dscr_values else None
        # Leverage Guard: dívida < 5% do I0 torna DSCR/LLCR/ICR artificialmente inflacionados (ex.: 161x)
        is_unlevered = (debt <= 0.0) or (eff_debt_ratio < 5.0)
        dscr_min = None if is_unlevered else raw_dscr_min
        dscr_avg = None if is_unlevered else raw_dscr_avg

        # Liquidez real do Balanço Previsional (sem constantes falsas se passivo corrente == 0)
        bs_last = cash_flows.balance_sheet[-1] if len(cash_flows.balance_sheet) > 1 else {}
        curr_assets = float(bs_last.get("current_assets", 0.0))
        curr_liab = float(bs_last.get("current_liabilities", 0.0))
        inv_last = float(bs_last.get("inventory", 0.0))
        cash_last = float(bs_last.get("cash", 0.0))
        current_ratio = round(curr_assets / curr_liab, 4) if curr_liab > 0 else None
        quick_ratio = round((curr_assets - inv_last) / curr_liab, 4) if curr_liab > 0 else None
        cash_ratio = round(cash_last / curr_liab, 4) if curr_liab > 0 else None

        # Break-even real em % da receita média (separa custos variáveis vs fixos quando disponíveis)
        opex_rows_list = getattr(cash_flows, "opex_by_group", None) or []
        variable_opex_total = sum(
            sum(float(v) for v in (row.get("series") or [])[1:])
            for row in opex_rows_list
            if isinstance(row, dict) and str(row.get("cost_behavior") or "").lower() == "variable"
        )
        variable_opex_total = min(total_opex, max(0.0, variable_opex_total))
        fixed_opex_total = max(0.0, total_opex - variable_opex_total)
        cm_total = total_revenue - variable_opex_total
        cm_ratio = fm.safe_div(cm_total, total_revenue) if total_revenue > 0 else 1.0
        avg_rev = total_revenue / horizon_years if horizon_years else 0.0
        if variable_opex_total > 0 and cm_ratio > 0:
            break_even_rev = fm.safe_div((fixed_opex_total + total_dep) / horizon_years, cm_ratio) if horizon_years else 0.0
        else:
            break_even_rev = (total_opex + total_dep) / horizon_years if horizon_years else 0.0
        breakeven_pct = min(200.0, fm.safe_div(break_even_rev, avg_rev, default=100.0) * 100.0) if avg_rev > 0 else 100.0

        # Sensibilidade real (-10% Receita) preservando receita base de referência para OPEX variável
        shocked = replace(
            assumptions,
            annual_revenue_year1=assumptions.annual_revenue_year1 * Decimal("0.9")
            if hasattr(assumptions.annual_revenue_year1, "__mul__")
            else float(assumptions.annual_revenue_year1) * 0.9,
        )
        object.__setattr__(shocked, "_reference_revenue_year1", float(assumptions.annual_revenue_year1))
        shocked_cf = self.build_cash_flows(shocked, horizon_years, initial_investment)
        sens_rev_minus_10 = fm.npv(rate, shocked_cf.free_cash_flow) - vpl

        indicators: list[IndicatorResult] = []

        def add(key, label, value, unit, category):
            indicators.append(
                IndicatorResult(
                    key,
                    _translate_indicator_label(key, label, lang),
                    round(value, 4) if value is not None else None,
                    _translate_indicator_unit(unit, lang),
                    category,
                )
            )

        # Viabilidade (10)
        add("vpl", "VPL (Valor Presente Líquido)", vpl, ccy, "viabilidade")
        add("tir", "TIR (Taxa Interna de Retorno)", tir, "%", "viabilidade")
        add("mirr", "TIR Modificada (MIRR)", mirr_val, "%", "viabilidade")
        add("pi", "Índice de Rentabilidade (IL/PI)", pi, "x", "viabilidade")
        add("payback_simple", "Payback Simples", payback, "anos", "viabilidade")
        add("payback_discounted", "Payback Descontado", dpayback, "anos", "viabilidade")
        add("npv_investment_ratio", "VPL / Investimento (I0)", fm.safe_div(vpl, i0) * 100, "%", "viabilidade")
        add("break_even_revenue", "Receita Break-Even Anual", break_even_rev, ccy, "viabilidade")
        add("margin_of_safety", "Margem de Segurança", fm.safe_div(last_revenue - break_even_rev, last_revenue) * 100 if last_revenue else 0, "%", "viabilidade")
        add("viability_score", "Score de Viabilidade", min(100.0, max(0.0, (tir or 0.0) * 2.0 + (15.0 if vpl > 0 else 0.0))), "pontos", "viabilidade")

        # Rentabilidade (12)
        add("roi", "ROI (Retorno sobre Investimento)", roi, "%", "rentabilidade")
        add("roe", "ROE (Retorno sobre Capital Próprio)", roe, "%", "rentabilidade")
        add("roa", "ROA (Retorno sobre Activos)", roa, "%", "rentabilidade")
        add("roic", "ROIC (Retorno sobre Capital Investido)", roic, "%", "rentabilidade")
        add("ebitda", "EBITDA Total", total_ebitda, ccy, "rentabilidade")
        add("ebitda_margin", "Margem EBITDA", ebitda_margin, "%", "rentabilidade")
        add("ebitda_margin_year_n", "Margem EBITDA (Ano N)", fm.safe_div(last_ebitda, last_revenue) * 100 if last_revenue else 0, "%", "rentabilidade")
        add("net_margin", "Margem Líquida", net_margin, "%", "rentabilidade")
        add("gross_margin", "Margem Bruta", gross_margin, "%", "rentabilidade")
        add("operating_margin", "Margem Operacional", fm.safe_div(total_ebitda - total_dep, total_revenue) * 100, "%", "rentabilidade")
        add("net_income_total", "Lucro Líquido Total", total_net_income, ccy, "rentabilidade")
        add("avg_annual_profit", "Lucro Médio Anual", total_net_income / horizon_years if horizon_years else 0, ccy, "rentabilidade")

        # Liquidez e estrutura (8) — Derivados do Balanço Previsional PGC
        add("current_ratio", "Rácio de Liquidez Corrente", current_ratio, "x", "liquidez")
        add("quick_ratio", "Rácio de Liquidez Seca", quick_ratio, "x", "liquidez")
        add("cash_ratio", "Rácio de Caixa", cash_ratio, "x", "liquidez")
        add("working_capital", "NFM Final", cash_flows.working_capital[-1] if cash_flows.working_capital else 0.0, ccy, "liquidez")
        add("debt_ratio", "Rácio de Endividamento", eff_debt_ratio, "%", "liquidez")
        add("equity_ratio", "Rácio de Capital Próprio", 100.0 - eff_debt_ratio, "%", "liquidez")
        add("debt_to_equity", "Dívida / Capital Próprio", fm.safe_div(debt, equity), "x", "liquidez")
        add("interest_coverage", "Cobertura de Juros", fm.safe_div(total_ebitda, total_interest) if total_interest else None, "x", "liquidez")

        # Eficiência (8)
        add("asset_turnover", "Rotação de Activos", fm.safe_div(total_revenue, i0), "x", "eficiencia")
        add("revenue_per_investment", "Receita por Unidade de Investimento", fm.safe_div(total_revenue, i0), "x", "eficiencia")
        add("opex_efficiency", "Eficiência OPEX", fm.safe_div(total_revenue, total_opex), "x", "eficiencia")
        add("capex_intensity", "Intensidade de CAPEX", fm.safe_div(initial_investment, total_revenue) * 100, "%", "eficiencia")
        add("revenue_growth_cagr", "CAGR Receita", float(assumptions.revenue_growth_rate), "%", "eficiencia")
        add("opex_ratio", "Rácio OPEX/Receita", opex_ratio, "%", "eficiencia")
        add("depreciation_ratio", "Rácio Depreciação/Receita", fm.safe_div(total_dep, total_revenue) * 100, "%", "eficiencia")
        add("tax_burden", "Carga Fiscal Efectiva", fm.safe_div(sum(cash_flows.tax[1:]), sum(cash_flows.ebt[1:])) * 100 if sum(cash_flows.ebt[1:]) > 0 else 0, "%", "eficiencia")

        # Fluxo de caixa (10)
        add("fcf_total", "Fluxo de Caixa Livre Total (FCFF)", sum(fcff[1:]), ccy, "fluxo_caixa")
        add("fcf_avg", "FCFF Médio Anual", sum(fcff[1:]) / horizon_years if horizon_years else 0, ccy, "fluxo_caixa")
        add("fcf_year_n", "FCFF Ano N", fcff[-1] if fcff else 0, ccy, "fluxo_caixa")
        add("operating_cash_flow", "Fluxo Operacional (CFADS Total)", sum(cash_flows.cfads[1:]), ccy, "fluxo_caixa")
        add("capex_total", "CAPEX Total", initial_investment, ccy, "fluxo_caixa")
        add("opex_annual_avg", "OPEX Médio Anual", total_opex / horizon_years if horizon_years else 0, ccy, "fluxo_caixa")
        add("revenue_annual_avg", "Receita Média Anual", avg_rev, ccy, "fluxo_caixa")
        add("fcf_margin", "Margem FCFF", fm.safe_div(sum(fcff[1:]), total_revenue) * 100, "%", "fluxo_caixa")
        add("cumulative_fcf_final", "FCFF Acumulado Final", cash_flows.cumulative_fcf[-1] if cash_flows.cumulative_fcf else 0, ccy, "fluxo_caixa")
        add("discounted_fcf_total", "FCFF Descontado Total", vpl + i0, ccy, "fluxo_caixa")

        total_ebit = sum(cash_flows.ebit[1:])
        dol_val = fm.safe_div(cm_total, total_ebit) if total_ebit else 0.0
        infl_dec = float(assumptions.inflation_rate) / 100.0
        if fcff and horizon_years and (1.0 + infl_dec) > 0:
            real_cf_series = [fcff[0]] + [
                fcff[t] / ((1.0 + infl_dec) ** t) for t in range(1, len(fcff))
            ]
            real_disc_rate = ((1.0 + rate) / (1.0 + infl_dec)) - 1.0
            infl_adj_npv_val = fm.npv(real_disc_rate, real_cf_series) if real_disc_rate > -1.0 else None
        else:
            infl_adj_npv_val = vpl

        # Risco e cenário (8)
        add("debt_service_coverage", "DSCR Médio", dscr_avg, "x", "risco")
        add("debt_service_coverage_min", "DSCR Mínimo", dscr_min, "x", "risco")
        add("financial_leverage", "Alavancagem Financeira", fm.safe_div(i0, equity), "x", "risco")
        add("operating_leverage", "Alavancagem Operacional", dol_val, "x", "risco")
        add("breakeven_units_pct", "Break-Even (% receita)", breakeven_pct, "%", "risco")
        add("sensitivity_discount_1pct", "Sensibilidade Taxa (+1%)", fm.npv(rate + 0.01, fcff) - vpl, ccy, "risco")
        add("sensitivity_revenue_minus_10", "Sensibilidade Receita (-10%)", sens_rev_minus_10, ccy, "risco")
        add("inflation_adjusted_npv", "VPL Ajustado Inflação", infl_adj_npv_val, ccy, "risco")

        # Indicadores anuais por ano (até 10 anos)
        for i in range(1, min(horizon_years + 1, 11)):
            if i < len(cash_flows.revenue):
                add(f"revenue_year_{i}", f"Receita Ano {i}", cash_flows.revenue[i], ccy, "anual")
                add(f"ebitda_year_{i}", f"EBITDA Ano {i}", cash_flows.ebitda[i], ccy, "anual")
                add(f"fcf_year_{i}", f"FCFF Ano {i}", cash_flows.free_cash_flow[i], ccy, "anual")

        avg_annual_nopat = (total_nopat / horizon_years) if horizon_years else 0.0
        annual_roe_pct = fm.safe_div(avg_annual_net_income, equity) * 100.0 if equity > 0 else 0.0
        raw_payout = getattr(assumptions, "dividend_payout_pct", None)
        if raw_payout is None or raw_payout == "":
            sustainable_growth_val = None
        else:
            payout_pct = max(0.0, min(100.0, float(raw_payout)))
            retention_ratio = 1.0 - (payout_pct / 100.0)
            sustainable_growth_val = (annual_roe_pct * retention_ratio) if annual_roe_pct else 0.0

        # Indicadores complementares
        add("eva", "EVA (Valor Económico Acrescentado)", vpl, ccy, "valor")
        add("economic_profit", "Lucro Económico Anual", avg_annual_nopat - capital_base_priv * rate, ccy, "valor")
        add("residual_income", "Rendimento Residual Anual", avg_annual_net_income - equity * ke_rate, ccy, "valor")
        add("capital_recovery_factor", "Factor de Recuperação", fm.safe_div(i0, sum(fcff[1:])) if sum(fcff[1:]) else 0, "x", "valor")
        add("annuity_equivalent", "Anuidade Equivalente", fm.safe_div(vpl * rate * (1 + rate) ** horizon_years, ((1 + rate) ** horizon_years - 1)) if horizon_years and rate else 0, ccy, "valor")
        add("investment_turnover", "Giro do Investimento", fm.safe_div(total_revenue, i0), "x", "valor")
        add("profitability_index_adj", "Índice Lucratividade (IL)", pi, "x", "valor")
        add("sustainable_growth", "Crescimento Sustentável", sustainable_growth_val, "%", "valor")

        sec_code = (getattr(assumptions, "sector", None) or "other").lower()
        is_ppp = bool(getattr(assumptions, "is_public_ppp", False)) or sec_code in (
            "roads_bridges", "ports_maritime", "airports", "water_sanitation"
        )
        enpv, eirr, bcr, vfm_pct, ecba_sum = _compute_ecba_evaluation(
            assumptions, cash_flows, i0, sec_code, is_ppp, vpl
        )
        cash_flows.dual_currency_summary = _compute_dual_currency_summary(
            assumptions, cash_flows, ccy, debt
        )
        cash_flows.ecba_summary = ecba_sum

        add("enpv", "ENPV (VAL Económico-Social CBA)", enpv, ccy, "valor")
        add("eirr", "EIRR (TIR Económica Social CBA)", eirr, "%", "valor")
        add("bcr", "Rácio Benefício-Custo (BCR)", bcr, "x", "valor")
        add("ecba_value_added_avg", "Valor Acrescentado Médio Anual (VAB)", ecba_sum["value_added_annual_avg"], ccy, "valor")
        fx_sum = cash_flows.dual_currency_summary or {}
        add("fx_coverage_ratio", "Cobertura Cambial (Receita FX / Serviço+OPEX FX)", fx_sum.get("fx_coverage_ratio"), "x", "risco")
        if is_ppp:
            add("vfm_savings_pct", "Value for Money (VfM vs PSC)", vfm_pct, "%", "valor")

        from app.domain.catalog.bankable_manual import DSCR_BANKABLE_TARGET
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
        from app.domain.catalog.vuiff_framework import (
            compute_dynamic_vuiff_pillars,
            compute_institutional_banking_and_investment_metrics,
        )

        adv_vuiff = compute_institutional_banking_and_investment_metrics(
            free_cash_flow=fcff,
            revenue=cash_flows.revenue,
            opex=cash_flows.opex,
            ebitda=cash_flows.ebitda,
            ebit=cash_flows.ebit,
            tax=cash_flows.tax,
            interest=cash_flows.interest,
            cfads=cash_flows.cfads,
            debt_balance=cash_flows.debt_balance,
            discount_rate_pct=float(assumptions.discount_rate),
            debt_interest_rate_pct=float(assumptions.interest_rate if assumptions.interest_rate is not None else 10.0),
            tax_rate_pct=float(assumptions.tax_rate if assumptions.tax_rate is not None else 25.0),
            debt_term_years=int(assumptions.loan_term_years or horizon_years),
            initial_investment=i0,
            capex_total=cash_flows.capex_initial,
            debt_amount=debt,
        )
        llcr_rep = None if is_unlevered else adv_vuiff["llcr"]
        plcr_rep = None if is_unlevered else adv_vuiff.get("plcr")
        icr_min_rep = None if is_unlevered else adv_vuiff["icr_min"]
        icr_avg_rep = None if is_unlevered else adv_vuiff["icr_avg"]
        collateral_rep = None if is_unlevered else adv_vuiff["collateral_coverage"]

        add("llcr", "LLCR (Loan Life Coverage Ratio)", llcr_rep, "x", "risco")
        add("plcr", "PLCR (Project Life Coverage Ratio)", plcr_rep, "x", "risco")
        add("icr_min", "ICR Mínimo (Cobertura de Juros EBIT)", icr_min_rep, "x", "liquidez")
        add("debt_capacity", "Capacidade Máx. Dívida (1.25x)", adv_vuiff["debt_capacity"], ccy, "liquidez")
        add("collateral_coverage", "Cobertura de Garantias (Activos)", collateral_rep, "x", "risco")
        add("eva_avg", "EVA Médio Anual", adv_vuiff["eva_avg"], ccy, "valor")

        by_category: dict[str, list[dict]] = {}
        for ind in indicators:
            by_category.setdefault(ind.category, []).append(
                {"key": ind.key, "label": ind.label, "value": ind.value, "unit": ind.unit}
            )

        dscr_ok = True if is_unlevered else ((dscr_min is None) or (dscr_min >= 1.20))
        dscr_bankable_ok = False if is_unlevered else ((dscr_min is not None) and (dscr_min > DSCR_BANKABLE_TARGET))
        has_neg_initial = bool(fcff and fcff[0] < 0)
        tir_ok = (tir is not None and tir > float(assumptions.discount_rate)) if has_neg_initial else True
        is_viable = bool((vpl > 0 and tir_ok and dscr_ok) or (is_ppp and enpv > 0 and dscr_ok))

        # Check de capacidade instalada ANTES do cálculo dinâmico do índice VUIFF (SSoT)
        cap_exceeded = False
        cap_exceeded_year = None
        cap_max_util_pct = None
        cap_warning_pt = None
        op_drv = getattr(assumptions, "operational_drivers", None) or {}
        if isinstance(op_drv, dict) and op_drv.get("utilization_pct") not in (None, ""):
            try:
                u0 = float(op_drv["utilization_pct"])
                real_g = (1.0 + float(assumptions.revenue_growth_rate) / 100.0) / max(
                    0.5, 1.0 + float(assumptions.inflation_rate) / 100.0
                )
                peak_u = u0
                for yr_idx in range(1, horizon_years + 1):
                    u_yr = u0 * (real_g ** max(0, yr_idx - 1))
                    if u_yr > peak_u:
                        peak_u = u_yr
                    if u_yr > 100.5 and cap_exceeded_year is None:
                        cap_exceeded = True
                        cap_exceeded_year = yr_idx
                cap_max_util_pct = round(peak_u, 1)
                if cap_exceeded:
                    cap_warning_pt = (
                        f"Volume implícito atinge {cap_max_util_pct:.1f}% da capacidade instalada no Ano {horizon_years} "
                        f"(ultrapassa 100% no Ano {cap_exceeded_year}) sem CAPEX de expansão."
                    )
            except (TypeError, ValueError):
                pass

        # Índice Universal VUIFF v1.0 dinâmico (mesma SSoT de compute_vuiff_assessment nos relatórios)
        active_rev_streams = [
            st for st in (getattr(assumptions, "revenue_streams", None) or [])
            if isinstance(st, dict)
            and st.get("enabled", True) is not False
            and str(st.get("regulatory_status") or "allowed").lower() != "excluded_by_regulation"
        ]
        opex_bd_groups = getattr(assumptions, "opex_breakdown", None) or []
        constr_yrs = int(getattr(cash_flows, "construction_years", 0) or 0)
        mos_pct = fm.safe_div(last_revenue - break_even_rev, last_revenue) * 100 if last_revenue else 0.0
        sens_rel = (sens_rev_minus_10 / abs(vpl)) if abs(vpl) > 1.0 else None

        dyn_vuiff = compute_dynamic_vuiff_pillars(
            vpl=vpl,
            tir=tir,
            discount_rate_pct=float(assumptions.discount_rate),
            pi=pi,
            ebitda_margin_pct=ebitda_margin,
            dscr_min=dscr_min,
            llcr=llcr_rep,
            is_unlevered=is_unlevered,
            enpv=enpv,
            bcr=bcr,
            vab_avg=ecba_sum["value_added_annual_avg"],
            initial_investment=i0,
            revenue_growth_pct=float(assumptions.revenue_growth_rate),
            inflation_pct=float(assumptions.inflation_rate),
            revenue_streams_count=len(active_rev_streams),
            opex_groups_count=len(opex_bd_groups),
            cost_items_count=len(cash_flows.revenue_by_stream) + len(cash_flows.opex_by_group),
            has_operational_drivers=bool(op_drv),
            uses_legal_depreciation=bool(getattr(assumptions, "use_legal_depreciation_table", False)),
            capacity_exceeded=cap_exceeded,
            capacity_max_util_pct=cap_max_util_pct,
            margin_of_safety_pct=mos_pct,
            fx_coverage_ratio=fx_sum.get("fx_coverage_ratio"),
            sens_rev_minus_10_pct_of_vpl=sens_rel,
            construction_years=constr_yrs,
        )
        base_vuiff = dyn_vuiff["overall_score"]
        vuiff_rating = dyn_vuiff["rating"]
        vuiff_decision = dyn_vuiff["decision"]
        from app.domain.catalog.vim_methodology import classify_viri_score

        viri_meta = classify_viri_score(
            base_vuiff,
            dscr_min=round(dscr_min, 2) if dscr_min is not None else None,
            vpl=round(vpl, 2),
        )

        cf_dict = {
            "revenue": cash_flows.revenue,
            "opex": cash_flows.opex,
            "global_investment_i0": cash_flows.global_investment_i0,
        }
        sec_kpis = compute_sector_specific_kpis(
            getattr(assumptions, "sector", None) or "other",
            getattr(assumptions, "operational_drivers", None),
            cash_flows=cf_dict,
            indicators_summary={"vpl": round(vpl, 2), "ebitda_margin": round(ebitda_margin, 4), "dscr_min": round(dscr_min, 2) if dscr_min is not None else None, "initial_investment": i0},
        )

        vgf_amt = float(getattr(cash_flows, "vgf_grant_amount", 0.0) or 0.0)
        tv_method = str(getattr(assumptions, "terminal_value_method", "salvage") or "salvage").lower()
        tv_amt = round(float(getattr(cash_flows, "salvage_terminal", 0.0) or 0.0), 2)
        tv_eq_amt = round(float(getattr(cash_flows, "salvage_terminal_equity", tv_amt) or 0.0), 2)
        dcf_ev = round(max(0.0, vpl + i0), 2)
        dcf_eq = round(max(0.0, dcf_ev - debt), 2)
        ro_sigma = 0.22
        ro_r = max(0.01, float(assumptions.discount_rate) / 100.0)
        ro_expand = fm.black_scholes_real_option(dcf_ev * 0.30, cash_flows.capex_initial * 0.30, 2.0, ro_r, ro_sigma, "call")
        ro_defer = round(max(0.0, fm.black_scholes_real_option(dcf_ev, i0, 1.0, ro_r, ro_sigma, "call") - max(0.0, dcf_ev - i0)), 2)
        ro_abandon = fm.black_scholes_real_option(dcf_ev * 0.55, cash_flows.capex_initial * 0.55, 2.0, ro_r, ro_sigma, "put")

        monthly_y1 = getattr(cash_flows, "monthly_year1", None) or []
        y1_trough = None
        y1_trough_month = None
        if monthly_y1:
            min_m = min(monthly_y1, key=lambda r: float(r.get("closing_cash", 0.0)))
            y1_trough = round(float(min_m.get("closing_cash", 0.0)), 2)
            y1_trough_month = min_m.get("month")
            add("year1_cash_trough", "Caixa Mínimo Mensal (Ano 1)", y1_trough, ccy, "fluxo_caixa")
        add("cost_of_equity_ke", "Custo do Capital Próprio (Ke)", ke_pct, "%", "valor")

        summary = {
            "vpl": round(vpl, 2),
            "tir": round(tir, 4) if tir is not None else None,
            "mirr": adv_vuiff["mirr"],
            "vpl_equity": round(vpl_equity, 2) if vpl_equity is not None else None,
            "tir_equity": round(tir_equity, 4) if tir_equity is not None else None,
            "cost_of_equity_ke_pct": ke_pct,
            "dcf_enterprise_value": dcf_ev,
            "equity_value_dcf": dcf_eq,
            "terminal_value": tv_amt,
            "terminal_value_equity": tv_eq_amt,
            "terminal_value_method": tv_method,
            "year1_cash_trough": y1_trough,
            "year1_trough_month": y1_trough_month,
            "real_options_expand": ro_expand,
            "real_options_defer": ro_defer,
            "real_options_abandon": ro_abandon,
            "expanded_npv": round(vpl + ro_expand, 2),
            "pi": round(pi, 4) if pi is not None else None,
            "roi": round(roi, 4),
            "roe": round(roe, 4),
            "ebitda_margin": round(ebitda_margin, 4),
            "payback_years": round(payback, 2) if payback is not None else None,
            "payback_discounted_years": round(dpayback, 2) if dpayback is not None else None,
            "dscr_avg": round(dscr_avg, 2) if dscr_avg is not None else None,
            "dscr_min": round(dscr_min, 2) if dscr_min is not None else None,
            "llcr": llcr_rep,
            "icr_avg": icr_avg_rep,
            "icr_min": icr_min_rep,
            "debt_capacity": adv_vuiff["debt_capacity"],
            "collateral_coverage": collateral_rep,
            "is_unlevered": is_unlevered,
            "capm_analysis": capm_audit,
            "capm_wacc_warning": capm_audit["warning_pt"],
            "capacity_exceeded": cap_exceeded,
            "capacity_exceeded_year": cap_exceeded_year,
            "capacity_max_utilization_pct": cap_max_util_pct,
            "capacity_warning": cap_warning_pt,
            "eva_avg": adv_vuiff["eva_avg"],
            "dscr_bankable_target": DSCR_BANKABLE_TARGET,
            "dscr_bankable_compliant": dscr_bankable_ok,
            "is_viable": is_viable,
            "vuiff_score": base_vuiff,
            "vuiff_rating": vuiff_rating,
            "vuiff_recommendation": vuiff_decision,
            "vuiff_pillars": dyn_vuiff["pillars"],
            "viri_score": viri_meta["viri_score"],
            "viri_class": viri_meta["viri_class"],
            "viri_gate": viri_meta["viri_gate"],
            "indicators_count": len(indicators),
            "horizon_years": horizon_years,
            "capex_total": cash_flows.capex_initial,
            "nfm_initial": cash_flows.nfm_initial,
            "initial_investment": i0,
            "debt_amount": debt,
            "equity_amount": equity,
            "debt_ratio": round(eff_debt_ratio, 4),
            "discount_rate": float(assumptions.discount_rate),
            "amortization_system": getattr(assumptions, "amortization_system", "price"),
            "break_even_revenue": round(break_even_rev, 2),
            "sector_kpis": sec_kpis,
            "enpv": round(enpv, 2),
            "eirr": round(eirr, 4) if eirr is not None else None,
            "bcr": bcr,
            "vfm_savings_pct": vfm_pct if is_ppp else None,
            "is_public_ppp": is_ppp,
            "vgf_grant_amount": round(vgf_amt, 2),
            "net_private_investment": round(max(0.0, i0 - vgf_amt), 2),
            "construction_years": constr_yrs,
            "ecba_scf": ecba_sum["scf"],
            "ecba_swr": ecba_sum["swr"],
            "ecba_ser_premium_pct": ecba_sum["ser_premium_pct"],
            "ecba_value_added_avg": ecba_sum["value_added_annual_avg"],
            "fx_coverage_ratio": fx_sum.get("fx_coverage_ratio"),
            "net_fx_position_annual_usd": fx_sum.get("net_fx_position_annual_usd"),
            "incremental_npv": (cash_flows.expansion_summary or {}).get("incremental_npv"),
            "incremental_irr": (cash_flows.expansion_summary or {}).get("incremental_irr"),
            "incremental_payback_years": (cash_flows.expansion_summary or {}).get("incremental_payback_years"),
            "consolidated_min_dscr": (cash_flows.expansion_summary or {}).get("consolidated_min_dscr"),
            "is_expansion_project": bool((cash_flows.expansion_summary or {}).get("is_expansion")),
            "vfta_meta": {
                "norm": "VFTA-FIN-001",
                "formula_versions": {
                    "npv": "2.0.0",
                    "irr": "2.0.0",
                    "payback": "2.0.0",
                    "wacc": "1.0.0",
                },
                "quality_class": "D4",
                "validation_status": "validated",
                "irr_multiple_roots": has_multiple_irr,
            },
        }

        return FinancialAnalysisResult(
            indicators=indicators,
            indicators_by_category=by_category,
            cash_flows=cash_flows,
            summary=summary,
        )
