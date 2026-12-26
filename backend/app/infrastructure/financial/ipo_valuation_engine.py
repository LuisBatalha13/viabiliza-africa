"""Motor quantitativo Big Four / Investment Banking para IPO & Corporate Valuation.

Integra:
1. Normalização de 3–5 anos de Demonstrações Financeiras Auditadas (DRE, Balanço, Fluxos de Caixa);
2. Indicadores Financeiros (Liquidez Corrente/Rápida, Solvabilidade, ROA, ROE, ROI, Margem EBITDA);
3. CAPM & WACC ajustado por país e bolsa africana;
4. Quatro Métodos de Valuation: DCF (5–10 anos + Gordon & Exit + Sensibilidade 2D),
   Múltiplos Comparáveis (EV/EBITDA, EV/Revenue, P/E, PEG, P/BV, P/Sales),
   Valor Patrimonial (NAV) e Sum-of-the-Parts (SOTP);
5. Football Field Valuation, Preço por Acção, Pré/Pós-Money, Free Float & Use of Proceeds;
6. Mercado (TAM, SAM, SOM, CAGR), Fintech Unit Economics (MAU, DAU, ARPU, LTV, CAC, Churn),
   Risco, ESG e Checklist Readiness Score por Bolsa.
"""

from __future__ import annotations

from statistics import median
from typing import Any

from app.domain.catalog.academic_didactic import _COUNTRY_CAPM_DEFAULTS
from app.domain.catalog.ipo_checklists import (
    get_exchange_checklist_items,
    get_exchange_spec,
)
from app.infrastructure.financial import financial_math as fm


def _f(val: Any, default: float = 0.0) -> float:
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _default_historical_series(base_rev: float, currency: str) -> list[dict[str, Any]]:
    """Gera série histórica auditada de referência (3 anos) se o utilizador ainda não lançou."""
    rev_t3 = max(1_000_000.0, base_rev * 0.72)
    rows: list[dict[str, Any]] = []
    for idx, yr_label in enumerate(("2022", "2023", "2024")):
        rev = round(rev_t3 * (1.16 ** idx), 2)
        cogs = round(rev * 0.56, 2)
        gross = round(rev - cogs, 2)
        opex = round(rev * 0.21, 2)
        ebitda = round(gross - opex, 2)
        da = round(rev * 0.045, 2)
        ebit = round(ebitda - da, 2)
        interest = round(rev * 0.025, 2)
        ebt = round(ebit - interest, 2)
        tax = round(max(0.0, ebt * 0.25), 2)
        net_inc = round(ebt - tax, 2)
        cash = round(rev * 0.14, 2)
        receivables = round(rev * 0.15, 2)
        inventory = round(rev * 0.10, 2)
        cur_assets = round(cash + receivables + inventory, 2)
        fixed_assets = round(rev * 0.58, 2)
        total_assets = round(cur_assets + fixed_assets, 2)
        cur_liab = round(rev * 0.19, 2)
        debt_total = round(rev * 0.26, 2)
        total_liab = round(cur_liab + debt_total * 0.75, 2)
        equity = round(max(1.0, total_assets - total_liab), 2)
        cfo = round(net_inc + da - rev * 0.02, 2)
        cfi = round(-rev * 0.09, 2)
        cff = round(-rev * 0.02, 2)
        fcf = round(cfo + cfi, 2)
        rows.append(
            {
                "year": yr_label,
                "audited": True,
                "currency": currency,
                "revenue": rev,
                "cogs": cogs,
                "gross_profit": gross,
                "opex": opex,
                "ebitda": ebitda,
                "depreciation": da,
                "ebit": ebit,
                "interest": interest,
                "ebt": ebt,
                "taxes": tax,
                "net_income": net_inc,
                "cash": cash,
                "receivables": receivables,
                "inventory": inventory,
                "current_assets": cur_assets,
                "fixed_assets": fixed_assets,
                "total_assets": total_assets,
                "current_liabilities": cur_liab,
                "debt_total": debt_total,
                "total_liabilities": total_liab,
                "equity": equity,
                "cfo": cfo,
                "cfi": cfi,
                "cff": cff,
                "fcf": fcf,
            }
        )
    return rows


def _compute_historical_table(raw_years: list[dict[str, Any]], base_rev_hint: float, currency: str) -> dict[str, Any]:
    source = raw_years if raw_years else _default_historical_series(base_rev_hint, currency)
    normalized: list[dict[str, Any]] = []
    for i, row in enumerate(source):
        rev = max(0.0, _f(row.get("revenue")))
        cogs = max(0.0, _f(row.get("cogs"), rev * 0.56))
        gross = _f(row.get("gross_profit"), rev - cogs)
        opex = max(0.0, _f(row.get("opex"), rev * 0.21))
        ebitda = _f(row.get("ebitda"), gross - opex)
        da = max(0.0, _f(row.get("depreciation"), rev * 0.04))
        ebit = _f(row.get("ebit"), ebitda - da)
        interest = max(0.0, _f(row.get("interest"), rev * 0.02))
        ebt = _f(row.get("ebt"), ebit - interest)
        taxes = max(0.0, _f(row.get("taxes"), max(0.0, ebt * 0.25)))
        net_inc = _f(row.get("net_income"), ebt - taxes)

        cash = max(0.0, _f(row.get("cash"), rev * 0.12))
        receivables = max(0.0, _f(row.get("receivables"), rev * 0.14))
        inventory = max(0.0, _f(row.get("inventory"), rev * 0.09))
        cur_assets = max(cash + receivables + inventory, _f(row.get("current_assets"), cash + receivables + inventory))
        fixed_assets = max(0.0, _f(row.get("fixed_assets"), rev * 0.55))
        total_assets = max(cur_assets + fixed_assets, _f(row.get("total_assets"), cur_assets + fixed_assets))
        cur_liab = max(0.0, _f(row.get("current_liabilities"), rev * 0.18))
        debt_total = max(0.0, _f(row.get("debt_total"), rev * 0.25))
        total_liab = max(cur_liab, _f(row.get("total_liabilities"), cur_liab + debt_total * 0.75))
        equity = _f(row.get("equity"), max(1.0, total_assets - total_liab))

        cfo = _f(row.get("cfo"), net_inc + da)
        cfi = _f(row.get("cfi"), -rev * 0.08)
        cff = _f(row.get("cff"), -rev * 0.02)
        fcf = _f(row.get("fcf"), cfo + cfi)

        curr_ratio = round(fm.safe_div(cur_assets, cur_liab), 2) if cur_liab > 0 else 0.0
        quick_ratio = round(fm.safe_div(max(0.0, cur_assets - inventory), cur_liab), 2) if cur_liab > 0 else 0.0
        debt_ratio_pct = round(fm.safe_div(debt_total, total_assets) * 100.0, 2) if total_assets > 0 else 0.0
        debt_to_equity = round(fm.safe_div(debt_total, equity), 2) if equity > 0 else 0.0
        roa_pct = round(fm.safe_div(net_inc, total_assets) * 100.0, 2) if total_assets > 0 else 0.0
        roe_pct = round(fm.safe_div(net_inc, equity) * 100.0, 2) if equity > 0 else 0.0
        invested_cap = max(1.0, equity + debt_total - cash)
        roi_pct = round(fm.safe_div(net_inc, invested_cap) * 100.0, 2)
        ebitda_margin_pct = round(fm.safe_div(ebitda, rev) * 100.0, 2) if rev > 0 else 0.0
        net_margin_pct = round(fm.safe_div(net_inc, rev) * 100.0, 2) if rev > 0 else 0.0

        normalized.append(
            {
                "year": str(row.get("year") or f"H{i + 1}"),
                "audited": bool(row.get("audited", True)),
                "revenue": round(rev, 2),
                "cogs": round(cogs, 2),
                "gross_profit": round(gross, 2),
                "opex": round(opex, 2),
                "ebitda": round(ebitda, 2),
                "depreciation": round(da, 2),
                "ebit": round(ebit, 2),
                "interest": round(interest, 2),
                "ebt": round(ebt, 2),
                "taxes": round(taxes, 2),
                "net_income": round(net_inc, 2),
                "cash": round(cash, 2),
                "receivables": round(receivables, 2),
                "inventory": round(inventory, 2),
                "current_assets": round(cur_assets, 2),
                "fixed_assets": round(fixed_assets, 2),
                "total_assets": round(total_assets, 2),
                "current_liabilities": round(cur_liab, 2),
                "debt_total": round(debt_total, 2),
                "total_liabilities": round(total_liab, 2),
                "equity": round(equity, 2),
                "cfo": round(cfo, 2),
                "cfi": round(cfi, 2),
                "cff": round(cff, 2),
                "fcf": round(fcf, 2),
                "ratios": {
                    "current_ratio": curr_ratio,
                    "quick_ratio": quick_ratio,
                    "debt_ratio_pct": debt_ratio_pct,
                    "debt_to_equity": debt_to_equity,
                    "roa_pct": roa_pct,
                    "roe_pct": roe_pct,
                    "roi_pct": roi_pct,
                    "ebitda_margin_pct": ebitda_margin_pct,
                    "net_margin_pct": net_margin_pct,
                },
            }
        )

    cagr_rev = 0.0
    cagr_ebitda = 0.0
    if len(normalized) >= 2:
        n = len(normalized) - 1
        r0, rn = normalized[0]["revenue"], normalized[-1]["revenue"]
        e0, en = normalized[0]["ebitda"], normalized[-1]["ebitda"]
        if r0 > 0 and rn > 0:
            cagr_rev = round((((rn / r0) ** (1.0 / n)) - 1.0) * 100.0, 2)
        if e0 > 0 and en > 0:
            cagr_ebitda = round((((en / e0) ** (1.0 / n)) - 1.0) * 100.0, 2)

    return {
        "years": normalized,
        "years_count": len(normalized),
        "latest": normalized[-1],
        "historical_revenue_cagr_pct": cagr_rev,
        "historical_ebitda_cagr_pct": cagr_ebitda,
    }


def _compute_wacc_capm(
    country: str,
    inputs: dict[str, Any],
    debt_total: float,
    eq_approx: float,
    currency: str | None = None,
) -> dict[str, Any]:
    from app.domain.catalog.country_packs import compute_capm_wacc, get_country_pack

    pack = get_country_pack((country or "AO").upper())
    eff_ccy = (currency or pack.get("currency") or "USD").strip().upper()
    eq_base = max(1.0, eq_approx)
    total_v = max(1.0, eq_base + debt_total)
    w_e = eq_base / total_v
    w_d = debt_total / total_v
    debt_ratio_pct = w_d * 100.0

    macro = inputs.get("macro") or {}
    tax_rate_pct = _f(macro.get("corporate_tax_rate_pct"), float(pack.get("corporate_tax_rate_pct", 25.0)))
    if eff_ccy == "USD":
        kd_default = max(6.5, float(pack.get("rf_usd_pct", 4.25)) + float(pack.get("crp_pct", 3.0)) + 2.0)
    elif eff_ccy == "EUR":
        kd_default = max(4.5, float(pack.get("rf_eur_pct", 2.60)) + float(pack.get("crp_pct", 3.0)) + 2.0)
    else:
        kd_default = float(pack.get("prime_rate_pct", 12.0))
    kd_pre_tax_pct = _f(macro.get("cost_of_debt_pct"), kd_default)

    # V-FIN-19: delegar referência Rf/CRP/Beta ao SSoT country_packs coerente com a moeda do fluxo
    base_capm = compute_capm_wacc(
        country_code=country or "AO",
        currency=eff_ccy,
        debt_ratio_pct=debt_ratio_pct,
        interest_rate_pct=kd_pre_tax_pct,
        tax_rate_pct=tax_rate_pct,
    )
    rf_pct = _f(macro.get("risk_free_rate_pct"), float(base_capm["rf_pct"]))
    erp_pct = _f(macro.get("equity_risk_premium_pct"), float(base_capm["erp_pct"]))
    crp_pct = _f(macro.get("country_risk_premium_pct"), float(base_capm["crp_pct"]))
    beta_u = _f(macro.get("beta_unlevered"), float(base_capm["beta_unlevered"]))
    inflation_pct = _f(macro.get("inflation_pct"), float(pack.get("inflation_ref_pct", 10.0)))
    gdp_growth_pct = _f(macro.get("gdp_growth_pct"), 4.2)

    d_e = max(0.0, debt_total / eq_base)
    beta_levered = round(beta_u * (1.0 + (1.0 - tax_rate_pct / 100.0) * d_e), 3)
    ke_pct = round(rf_pct + beta_levered * erp_pct + crp_pct, 2)
    kd_after_tax_pct = round(kd_pre_tax_pct * (1.0 - tax_rate_pct / 100.0), 2)

    wacc_calc = round(w_e * ke_pct + w_d * kd_after_tax_pct, 2)
    wacc_pct = _f(macro.get("wacc_override_pct"), wacc_calc)
    wacc_pct = max(0.5, min(60.0, wacc_pct))

    return {
        "currency": eff_ccy,
        "risk_free_rate_pct": rf_pct,
        "equity_risk_premium_pct": erp_pct,
        "country_risk_premium_pct": crp_pct,
        "beta_unlevered": beta_u,
        "beta_levered": beta_levered,
        "tax_rate_pct": tax_rate_pct,
        "cost_of_equity_ke_pct": ke_pct,
        "cost_of_debt_pre_tax_pct": round(kd_pre_tax_pct, 2),
        "cost_of_debt_after_tax_pct": kd_after_tax_pct,
        "equity_weight_pct": round(w_e * 100.0, 1),
        "debt_weight_pct": round(w_d * 100.0, 1),
        "wacc_pct": round(wacc_pct, 2),
        "inflation_pct": inflation_pct,
        "gdp_growth_pct": gdp_growth_pct,
        "exchange_rate_label": str(macro.get("exchange_rate_label") or "Ref. Banco Central"),
    }


def compute_ipo_valuation(
    *,
    company_name: str,
    exchange_code: str,
    country: str,
    currency: str,
    sector: str,
    is_fintech: bool,
    historical_financials: list[dict[str, Any]] | None,
    valuation_inputs: dict[str, Any] | None,
    readiness_checklist: dict[str, str] | None,
) -> dict[str, Any]:
    """Calcula todo o dossiê IPO & Corporate Valuation a partir de um único estado SSoT."""
    ex_spec = get_exchange_spec(exchange_code)
    inputs = valuation_inputs or {}
    drivers = inputs.get("drivers") or {}
    base_rev_hint = _f(drivers.get("base_revenue"), 150_000_000.0)

    hist = _compute_historical_table(historical_financials or [], base_rev_hint, currency)
    latest_h = hist["latest"]
    net_debt = round(latest_h["debt_total"] - latest_h["cash"], 2)

    wacc_data = _compute_wacc_capm(country, inputs, latest_h["debt_total"], latest_h["equity"] * 2.5, currency=currency)
    wacc = wacc_data["wacc_pct"] / 100.0

    # ── Projecções Financeiras (5 a 10 anos) & DCF ──────────────────────────────
    horizon = max(5, min(10, int(_f(drivers.get("projection_years"), 5))))
    rev_growth_pct = _f(drivers.get("revenue_growth_pct"), 18.0)
    gross_margin_pct = _f(drivers.get("gross_margin_pct"), max(25.0, round(fm.safe_div(latest_h["gross_profit"], latest_h["revenue"]) * 100.0, 1)))
    ebitda_margin_pct = _f(drivers.get("ebitda_margin_pct"), max(12.0, latest_h["ratios"]["ebitda_margin_pct"]))
    capex_pct_rev = _f(drivers.get("capex_pct_revenue"), 6.5)
    nwc_pct_rev = _f(drivers.get("nwc_pct_revenue"), 3.0)
    da_pct_rev = _f(drivers.get("da_pct_revenue"), 4.0)
    perp_g_pct = min(wacc_data["wacc_pct"] - 1.5, max(1.0, _f(drivers.get("perpetuity_growth_pct"), 3.5)))
    perp_g = perp_g_pct / 100.0
    exit_mult = max(2.0, _f(drivers.get("exit_ev_ebitda"), float(ex_spec["benchmark_ev_ebitda"])))

    proj_pre: list[dict[str, Any]] = []
    prev_rev = latest_h["revenue"]
    pv_fcff_sum = 0.0
    tax_r = wacc_data["tax_rate_pct"] / 100.0
    carry_yrs = int(_f(drivers.get("tax_loss_carryforward_years"), 5))

    for t in range(1, horizon + 1):
        # Crescimento suaviza gradualmente em direcção à maturidade
        taper = max(0.45, 1.0 - 0.07 * (t - 1))
        g_yr = (rev_growth_pct * taper) / 100.0
        rev_t = prev_rev * (1.0 + g_yr)
        gross_t = rev_t * (gross_margin_pct / 100.0)
        ebitda_t = rev_t * (ebitda_margin_pct / 100.0)
        opex_t = max(0.0, gross_t - ebitda_t)
        da_t = rev_t * (da_pct_rev / 100.0)
        ebit_t = ebitda_t - da_t
        interest_t = latest_h["interest"] * max(0.5, 1.0 - 0.08 * t)
        ebt_t = ebit_t - interest_t
        capex_t = rev_t * (capex_pct_rev / 100.0)
        delta_nwc = (rev_t - prev_rev) * (nwc_pct_rev / 100.0)
        proj_pre.append(
            {
                "t": t,
                "g_yr": g_yr,
                "rev_t": rev_t,
                "gross_t": gross_t,
                "opex_t": opex_t,
                "ebitda_t": ebitda_t,
                "da_t": da_t,
                "ebit_t": ebit_t,
                "interest_t": interest_t,
                "ebt_t": ebt_t,
                "capex_t": capex_t,
                "delta_nwc": delta_nwc,
            }
        )
        prev_rev = rev_t

    ebt_taxes, _, _ = fm.apply_tax_loss_carryforward(
        [r["ebt_t"] for r in proj_pre], tax_r, carry_yrs, includes_year_zero=False
    )
    ebit_taxes, _, _ = fm.apply_tax_loss_carryforward(
        [r["ebit_t"] for r in proj_pre], tax_r, carry_yrs, includes_year_zero=False
    )

    proj_years: list[dict[str, Any]] = []
    for idx, r in enumerate(proj_pre):
        t = r["t"]
        taxes_t = ebt_taxes[idx]
        net_inc_t = r["ebt_t"] - taxes_t
        nopat_t = r["ebit_t"] - ebit_taxes[idx]
        fcff_t = nopat_t + r["da_t"] - r["capex_t"] - r["delta_nwc"]
        disc_factor = 1.0 / ((1.0 + wacc) ** t)
        pv_fcff_t = fcff_t * disc_factor
        pv_fcff_sum += pv_fcff_t

        proj_years.append(
            {
                "year": f"Ano {t}",
                "year_index": t,
                "growth_pct": round(r["g_yr"] * 100.0, 2),
                "revenue": round(r["rev_t"], 2),
                "cogs": round(r["rev_t"] - r["gross_t"], 2),
                "gross_profit": round(r["gross_t"], 2),
                "opex": round(r["opex_t"], 2),
                "ebitda": round(r["ebitda_t"], 2),
                "depreciation": round(r["da_t"], 2),
                "ebit": round(r["ebit_t"], 2),
                "interest": round(r["interest_t"], 2),
                "ebt": round(r["ebt_t"], 2),
                "taxes": round(taxes_t, 2),
                "net_income": round(net_inc_t, 2),
                "capex": round(r["capex_t"], 2),
                "delta_nwc": round(r["delta_nwc"], 2),
                "fcff": round(fcff_t, 2),
                "discount_factor": round(disc_factor, 4),
                "pv_fcff": round(pv_fcff_t, 2),
            }
        )

    last_p = proj_years[-1]
    tv_gordon = fm.gordon_terminal_value(last_p["fcff"], wacc, perp_g)
    pv_tv_gordon = tv_gordon * last_p["discount_factor"]
    ev_dcf_gordon = round(pv_fcff_sum + pv_tv_gordon, 2)

    tv_exit = last_p["ebitda"] * exit_mult
    pv_tv_exit = tv_exit * last_p["discount_factor"]
    ev_dcf_exit = round(pv_fcff_sum + pv_tv_exit, 2)

    ev_dcf_blend = round(0.5 * (ev_dcf_gordon + ev_dcf_exit), 2)
    eq_dcf = round(max(0.0, ev_dcf_blend - net_debt), 2)
    eq_dcf_gordon = round(max(0.0, ev_dcf_gordon - net_debt), 2)
    eq_dcf_exit = round(max(0.0, ev_dcf_exit - net_debt), 2)

    # Matriz 2D de Sensibilidade DCF (WACC × g)
    wacc_steps = [round(max(0.05, wacc + d), 4) for d in (-0.02, -0.01, 0.0, 0.01, 0.02)]
    g_steps = [round(max(0.005, perp_g + d), 4) for d in (-0.01, 0.0, 0.01)]
    sensitivity_grid = []
    for w_i in wacc_steps:
        row_vals = {}
        pv_stream = sum(p["fcff"] / ((1.0 + w_i) ** p["year_index"]) for p in proj_years)
        for g_j in g_steps:
            if w_i <= g_j + 0.005:
                ev_cell = ev_dcf_exit
            else:
                tv_cell = fm.gordon_terminal_value(last_p["fcff"], w_i, g_j)
                ev_cell = pv_stream + tv_cell / ((1.0 + w_i) ** horizon)
            row_vals[f"g_{round(g_j * 100, 1)}%"] = round(max(0.0, ev_cell - net_debt), 2)
        sensitivity_grid.append({"wacc_pct": round(w_i * 100.0, 2), **row_vals})

    # Cenários Optimista / Base / Pessimista (trilingue)
    scenarios = {
        "pessimistic": {
            "label": "Pessimista",
            "label_en": "Bear Case",
            "label_fr": "Scénario Pessimiste",
            "ev": round(ev_dcf_blend * 0.78, 2),
            "equity_value": round(max(0.0, ev_dcf_blend * 0.78 - net_debt), 2),
        },
        "base": {
            "label": "Base",
            "label_en": "Base Case",
            "label_fr": "Scénario de Base",
            "ev": ev_dcf_blend,
            "equity_value": eq_dcf,
        },
        "optimistic": {
            "label": "Optimista",
            "label_en": "Bull Case",
            "label_fr": "Scénario Optimiste",
            "ev": round(ev_dcf_blend * 1.24, 2),
            "equity_value": round(max(0.0, ev_dcf_blend * 1.24 - net_debt), 2),
        },
    }

    # ── Múltiplos Comparáveis (EV/EBITDA, EV/Revenue, P/E, PEG, P/BV, P/Sales) ─
    raw_peers = inputs.get("peers") or []
    peers_are_synthetic = not bool(raw_peers)
    if not raw_peers:
        b_ev_eb = float(ex_spec["benchmark_ev_ebitda"])
        b_pe = float(ex_spec["benchmark_pe"])
        b_pbv = float(ex_spec["benchmark_pbv"])
        raw_peers = [
            {"name": f"Par Cotado Líder ({ex_spec['code']})", "exchange": ex_spec["code"], "ev_ebitda": round(b_ev_eb * 1.15, 2), "ev_revenue": 1.65, "pe": round(b_pe * 1.10, 2), "peg": 1.10, "pbv": round(b_pbv * 1.15, 2), "psales": 1.45},
            {"name": f"Par Regional SADC / África", "exchange": "JSE/NGX", "ev_ebitda": b_ev_eb, "ev_revenue": 1.40, "pe": b_pe, "peg": 0.95, "pbv": b_pbv, "psales": 1.20},
            {"name": f"Par Crescimento / Sectorial", "exchange": ex_spec["code"], "ev_ebitda": round(max(3.5, b_ev_eb * 0.88), 2), "ev_revenue": 1.15, "pe": round(max(6.0, b_pe * 0.90), 2), "peg": 0.85, "pbv": round(max(1.0, b_pbv * 0.88), 2), "psales": 1.05},
        ]

    med_ev_ebitda = round(median([_f(p.get("ev_ebitda"), 5.5) for p in raw_peers]), 2)
    med_ev_rev = round(median([_f(p.get("ev_revenue"), 1.4) for p in raw_peers]), 2)
    med_pe = round(median([_f(p.get("pe"), 10.5) for p in raw_peers]), 2)
    med_peg = round(median([_f(p.get("peg"), 1.0) for p in raw_peers]), 2)
    med_pbv = round(median([_f(p.get("pbv"), 1.5) for p in raw_peers]), 2)
    med_psales = round(median([_f(p.get("psales"), 1.2) for p in raw_peers]), 2)

    eq_ev_ebitda = round(max(0.0, latest_h["ebitda"] * med_ev_ebitda - net_debt), 2)
    eq_ev_rev = round(max(0.0, latest_h["revenue"] * med_ev_rev - net_debt), 2)
    eq_pe = round(max(0.0, latest_h["net_income"] * med_pe), 2)
    growth_basis = max(5.0, min(40.0, rev_growth_pct))
    eq_peg = round(max(0.0, latest_h["net_income"] * (med_peg * growth_basis)), 2)
    eq_pbv = round(max(0.0, latest_h["equity"] * med_pbv), 2)
    eq_psales = round(max(0.0, latest_h["revenue"] * med_psales), 2)
    eq_multiples_avg = round(median([v for v in (eq_ev_ebitda, eq_pe, eq_pbv, eq_ev_rev) if v > 0] or [eq_dcf]), 2)

    # ── NAV (Net Asset Value) — V-FIN-18: sem dupla contagem de caixa nem passivo corrente ──
    nav_in = inputs.get("nav") or {}
    tangible_fv = _f(nav_in.get("fair_value_tangible_assets"), latest_h["fixed_assets"] * 1.15)
    intangible_fv = _f(nav_in.get("intangible_assets_value"), latest_h["revenue"] * 0.12)
    cash_fv = _f(nav_in.get("cash_and_equivalents"), latest_h["cash"])
    liab_fv = _f(nav_in.get("total_liabilities_adjusted"), latest_h["total_liabilities"])
    contingencies = _f(nav_in.get("contingent_liabilities"), 0.0)
    if "net_working_capital" in nav_in and "non_cash_current_assets" not in nav_in:
        debt_fv = _f(nav_in.get("total_liabilities_adjusted"), latest_h["debt_total"])
        working_cap_fv = _f(nav_in.get("net_working_capital"), 0.0)
        non_cash_ca_fv: float | None = None
        nav_equity = round(max(0.0, tangible_fv + intangible_fv + working_cap_fv + cash_fv - debt_fv - contingencies), 2)
    else:
        non_cash_ca_fv = _f(nav_in.get("non_cash_current_assets"), latest_h["current_assets"] - latest_h["cash"])
        working_cap_fv = round(non_cash_ca_fv - latest_h["current_liabilities"], 2)
        nav_equity = round(max(0.0, tangible_fv + intangible_fv + non_cash_ca_fv + cash_fv - liab_fv - contingencies), 2)

    # ── Sum-of-the-Parts (SOTP) ───────────────────────────────────────────────
    raw_segments = inputs.get("sotp_segments") or []
    sotp_is_synthetic = not bool(raw_segments)
    if not raw_segments:
        raw_segments = [
            {"name": "Unidade Principal (Core Business)", "ebitda": round(latest_h["ebitda"] * 0.72, 2), "ev_ebitda_multiple": med_ev_ebitda},
            {"name": "Serviços Digitais / Expansão", "ebitda": round(latest_h["ebitda"] * 0.28, 2), "ev_ebitda_multiple": round(med_ev_ebitda * 1.25, 2)},
        ]
    sotp_rows = []
    sotp_ev_total = 0.0
    for seg in raw_segments:
        seg_eb = _f(seg.get("ebitda"), 0.0)
        seg_m = _f(seg.get("ev_ebitda_multiple"), med_ev_ebitda)
        seg_ev = _f(seg.get("override_ev"), seg_eb * seg_m)
        sotp_ev_total += seg_ev
        sotp_rows.append({"name": seg.get("name") or "Segmento", "ebitda": round(seg_eb, 2), "multiple": round(seg_m, 2), "implied_ev": round(seg_ev, 2)})
    sotp_equity = round(max(0.0, sotp_ev_total - net_debt), 2)

    # ── Football Field & IPO Pricing ──────────────────────────────────────────
    football_field = [
        {"method": "DCF (Gordon Growth & Exit Multiple)", "low": round(min(eq_dcf_gordon, eq_dcf_exit) * 0.90, 2), "mid": eq_dcf, "high": round(max(eq_dcf_gordon, eq_dcf_exit) * 1.10, 2)},
        {"method": f"Múltiplo EV/EBITDA ({med_ev_ebitda}x)", "low": round(eq_ev_ebitda * 0.85, 2), "mid": eq_ev_ebitda, "high": round(eq_ev_ebitda * 1.15, 2)},
        {"method": f"Múltiplo P/E ({med_pe}x)", "low": round(eq_pe * 0.85, 2), "mid": eq_pe, "high": round(eq_pe * 1.15, 2)},
        {"method": f"Múltiplo P/BV ({med_pbv}x)", "low": round(eq_pbv * 0.90, 2), "mid": eq_pbv, "high": round(eq_pbv * 1.10, 2)},
        {"method": "Valor Patrimonial (NAV)", "low": round(nav_equity * 0.92, 2), "mid": nav_equity, "high": round(nav_equity * 1.08, 2)},
        {"method": "Sum-of-the-Parts (SOTP)", "low": round(sotp_equity * 0.90, 2), "mid": sotp_equity, "high": round(sotp_equity * 1.10, 2)},
    ]

    mid_candidates = [item["mid"] for item in football_field if item["mid"] > 0]
    fair_equity_mid = round(median(mid_candidates) if mid_candidates else eq_dcf, 2)
    # Blend institucional ponderado: 45% DCF, 30% Múltiplos, 15% SOTP, 10% NAV
    fair_equity_weighted = round(0.45 * eq_dcf + 0.30 * eq_multiples_avg + 0.15 * sotp_equity + 0.10 * nav_equity, 2)
    pre_money_valuation = fair_equity_weighted if fair_equity_weighted > 0 else fair_equity_mid
    fair_equity_low = round(pre_money_valuation * 0.85, 2)
    fair_equity_high = round(pre_money_valuation * 1.15, 2)

    offer = inputs.get("ipo_offer") or {}
    existing_shares = max(1, int(_f(offer.get("existing_shares"), 10_000_000)))
    target_free_float_pct = max(5.0, min(65.0, _f(offer.get("target_free_float_pct"), float(ex_spec["free_float_min_pct"]))))
    use_of_proceeds_in = inputs.get("use_of_proceeds") or {
        "expansion_pct": 40.0,
        "technology_pct": 20.0,
        "working_capital_pct": 15.0,
        "acquisitions_pct": 10.0,
        "debt_reduction_pct": 15.0,
    }
    explicit_raise = _f(offer.get("capital_to_raise"), 0.0)
    if explicit_raise <= 0:
        # Inferir captação primária compatível com free float alvo
        capital_to_raise = round(pre_money_valuation * (target_free_float_pct / (100.0 - target_free_float_pct)), 2)
    else:
        capital_to_raise = round(explicit_raise, 2)

    share_price_mid = round(pre_money_valuation / existing_shares, 2)
    share_price_low = round(fair_equity_low / existing_shares, 2)
    share_price_high = round(fair_equity_high / existing_shares, 2)
    new_shares = int(round(capital_to_raise / share_price_mid)) if share_price_mid > 0 else 0
    post_money_shares = existing_shares + new_shares
    post_money_valuation = round(pre_money_valuation + capital_to_raise, 2)
    actual_free_float_pct = round((new_shares / post_money_shares) * 100.0, 2) if post_money_shares > 0 else 0.0
    dilution_pct = actual_free_float_pct
    eps_latest = round(latest_h["net_income"] / existing_shares, 4)
    implied_ev = round(pre_money_valuation + net_debt, 2)

    use_of_proceeds_amounts = {
        "expansion_amount": round(capital_to_raise * (_f(use_of_proceeds_in.get("expansion_pct"), 40.0) / 100.0), 2),
        "technology_amount": round(capital_to_raise * (_f(use_of_proceeds_in.get("technology_pct"), 20.0) / 100.0), 2),
        "working_capital_amount": round(capital_to_raise * (_f(use_of_proceeds_in.get("working_capital_pct"), 15.0) / 100.0), 2),
        "acquisitions_amount": round(capital_to_raise * (_f(use_of_proceeds_in.get("acquisitions_pct"), 10.0) / 100.0), 2),
        "debt_reduction_amount": round(capital_to_raise * (_f(use_of_proceeds_in.get("debt_reduction_pct"), 15.0) / 100.0), 2),
        **{k: _f(v) for k, v in use_of_proceeds_in.items()},
    }

    # ── Mercado (TAM, SAM, SOM, Share, CAGR) ──────────────────────────────────
    mkt = inputs.get("market") or {}
    tam = max(latest_h["revenue"] * 12.0, _f(mkt.get("tam"), latest_h["revenue"] * 25.0))
    sam = max(latest_h["revenue"] * 4.0, min(tam, _f(mkt.get("sam"), tam * 0.35)))
    som = max(latest_h["revenue"], min(sam, _f(mkt.get("som"), sam * 0.25)))
    market_share_pct = round(fm.safe_div(latest_h["revenue"], sam) * 100.0, 2)
    market_cagr_pct = _f(mkt.get("market_cagr_pct"), 12.5)

    # ── Caso Específico Fintech / Digital Unit Economics ──────────────────────
    ft = inputs.get("fintech") or {}
    reg_users = max(1, int(_f(ft.get("registered_users"), 250_000)))
    active_users = max(1, int(_f(ft.get("active_users"), int(reg_users * 0.62))))
    mau = max(1, int(_f(ft.get("mau"), int(active_users * 0.78))))
    dau = max(1, int(_f(ft.get("dau"), int(mau * 0.34))))
    new_clients_yr = max(1, int(_f(ft.get("new_customers_annual"), int(reg_users * 0.28))))
    churn_pct = max(0.2, min(50.0, _f(ft.get("churn_rate_monthly_pct"), 2.4)))
    arpu_monthly = _f(ft.get("arpu_monthly"), round(latest_h["revenue"] / max(1, mau * 12), 2))
    cac = max(0.01, _f(ft.get("cac"), round(arpu_monthly * 3.2, 2)))
    gm_ratio = max(0.20, min(0.95, gross_margin_pct / 100.0))
    ltv = round((arpu_monthly * gm_ratio) / (churn_pct / 100.0), 2)
    ltv_cac = round(ltv / cac, 2)
    cac_payback_months = round(cac / max(0.01, arpu_monthly * gm_ratio), 1)
    fintech_block = {
        "enabled": bool(is_fintech or ft),
        "registered_users": reg_users,
        "active_users": active_users,
        "mau": mau,
        "dau": dau,
        "stickiness_dau_mau_pct": round((dau / mau) * 100.0, 1),
        "new_customers_annual": new_clients_yr,
        "churn_rate_monthly_pct": churn_pct,
        "arpu_monthly": round(arpu_monthly, 2),
        "cac": round(cac, 2),
        "ltv": ltv,
        "ltv_cac_ratio": ltv_cac,
        "cac_payback_months": cac_payback_months,
    }

    # ── Checklist Readiness Score (%) ─────────────────────────────────────────
    checklist_items = get_exchange_checklist_items(exchange_code)
    state_map = readiness_checklist or {}
    completed_cnt = sum(1 for item in checklist_items if state_map.get(item["code"]) in ("done", "validated", "approved"))
    in_prog_cnt = sum(1 for item in checklist_items if state_map.get(item["code"]) == "in_progress")
    total_chk = max(1, len(checklist_items))
    readiness_score_pct = round(((completed_cnt + 0.5 * in_prog_cnt) / total_chk) * 100.0, 1)
    audit_years_met = hist["years_count"] >= int(ex_spec["min_audit_years"])

    # ── ESG & Risco resumo ────────────────────────────────────────────────────
    esg_in = inputs.get("esg") or {}
    risk_in = inputs.get("risk") or {}
    governance_in = inputs.get("governance") or {}
    dividend_in = inputs.get("dividend_policy") or {}

    return {
        "company_name": company_name,
        "exchange": ex_spec,
        "country": country,
        "currency": currency,
        "sector": sector,
        "historical": hist,
        "macro_wacc_capm": wacc_data,
        "projections": {
            "horizon_years": horizon,
            "revenue_growth_pct": rev_growth_pct,
            "gross_margin_pct": gross_margin_pct,
            "ebitda_margin_pct": ebitda_margin_pct,
            "perpetuity_growth_pct": perp_g_pct,
            "exit_ev_ebitda": exit_mult,
            "years": proj_years,
        },
        "dcf": {
            "pv_fcff_sum": round(pv_fcff_sum, 2),
            "terminal_value_gordon": round(tv_gordon, 2),
            "pv_terminal_gordon": round(pv_tv_gordon, 2),
            "enterprise_value_gordon": ev_dcf_gordon,
            "equity_value_gordon": eq_dcf_gordon,
            "terminal_value_exit": round(tv_exit, 2),
            "pv_terminal_exit": round(pv_tv_exit, 2),
            "enterprise_value_exit": ev_dcf_exit,
            "equity_value_exit": eq_dcf_exit,
            "enterprise_value_dcf": ev_dcf_blend,
            "equity_value_dcf": eq_dcf,
            "net_debt": net_debt,
            "sensitivity_wacc_g": sensitivity_grid,
            "scenarios": scenarios,
        },
        "multiples": {
            "peers": raw_peers,
            "median_ev_ebitda": med_ev_ebitda,
            "median_ev_revenue": med_ev_rev,
            "median_pe": med_pe,
            "median_peg": med_peg,
            "median_pbv": med_pbv,
            "median_psales": med_psales,
            "implied_equity_ev_ebitda": eq_ev_ebitda,
            "implied_equity_ev_revenue": eq_ev_rev,
            "implied_equity_pe": eq_pe,
            "implied_equity_peg": eq_peg,
            "implied_equity_pbv": eq_pbv,
            "implied_equity_psales": eq_psales,
            "implied_equity_median": eq_multiples_avg,
        },
        "nav": {
            "fair_value_tangible_assets": round(tangible_fv, 2),
            "intangible_assets_value": round(intangible_fv, 2),
            "non_cash_current_assets": round(non_cash_ca_fv, 2) if non_cash_ca_fv is not None else None,
            "net_working_capital": round(working_cap_fv, 2),
            "cash_and_equivalents": round(cash_fv, 2),
            "total_liabilities_adjusted": round(liab_fv, 2),
            "contingent_liabilities": round(contingencies, 2),
            "net_asset_value": nav_equity,
        },
        "sotp": {
            "segments": sotp_rows,
            "total_segment_ev": round(sotp_ev_total, 2),
            "net_debt": net_debt,
            "sotp_equity_value": sotp_equity,
        },
        "football_field": football_field,
        "ipo_offer": {
            "valuation_pre_money": pre_money_valuation,
            "capital_to_raise": capital_to_raise,
            "valuation_post_money": post_money_valuation,
            "enterprise_value_implied": implied_ev,
            "existing_shares": existing_shares,
            "new_shares_issued": new_shares,
            "post_money_shares": post_money_shares,
            "share_price_low": share_price_low,
            "share_price_mid": share_price_mid,
            "share_price_high": share_price_high,
            "target_free_float_pct": target_free_float_pct,
            "actual_free_float_pct": actual_free_float_pct,
            "dilution_pct": dilution_pct,
            "market_cap_post_ipo": post_money_valuation,
            "eps_latest": eps_latest,
            "fair_equity_range": [fair_equity_low, pre_money_valuation, fair_equity_high],
            "use_of_proceeds": use_of_proceeds_amounts,
        },
        "market": {
            "tam": round(tam, 2),
            "sam": round(sam, 2),
            "som": round(som, 2),
            "market_share_pct": market_share_pct,
            "market_cagr_pct": market_cagr_pct,
            "competitors_summary": mkt.get("competitors_summary") or "Actores regionais SADC e importadores tradicionais",
            "trends_summary": mkt.get("trends_summary") or "Formalização corporativa, digitalização de pagamentos e integração africana (AfCFTA).",
        },
        "fintech": fintech_block,
        "esg": {
            "emissions_tco2e": _f(esg_in.get("emissions_tco2e"), 1450.0),
            "renewable_energy_pct": _f(esg_in.get("renewable_energy_pct"), 34.0),
            "female_leadership_pct": _f(esg_in.get("female_leadership_pct"), 35.0),
            "training_hours_per_employee": _f(esg_in.get("training_hours_per_employee"), 28.0),
            "esg_compliance_score": _f(esg_in.get("esg_compliance_score"), 78.0),
        },
        "risk_profile": {
            "fx_exposure_level": risk_in.get("fx_exposure_level") or ("Alto (exposição cambial BNA/FX)" if country == "AO" else "Moderado"),
            "interest_rate_sensitivity": risk_in.get("interest_rate_sensitivity") or "Moderada",
            "regulatory_framework": ex_spec["regulator"],
        },
        "governance_meta": {
            "board_members": int(_f(governance_in.get("board_members"), 7)),
            "independent_directors": int(_f(governance_in.get("independent_directors"), 3)),
            "audit_committee_active": bool(governance_in.get("audit_committee_active", True)),
            "fiscal_board_active": bool(governance_in.get("fiscal_board_active", True)),
        },
        "dividend_policy": {
            "target_payout_ratio_pct": _f(dividend_in.get("target_payout_ratio_pct"), 30.0),
            "dividend_growth_target_pct": _f(dividend_in.get("dividend_growth_target_pct"), 8.0),
            "covenants": dividend_in.get("covenants") or "DSCR >= 1.25x e reserva legal estatutária mínima de 5% do lucro líquido.",
        },
        "readiness": {
            "score_pct": readiness_score_pct,
            "completed_items": completed_cnt,
            "in_progress_items": in_prog_cnt,
            "total_items": total_chk,
            "min_audit_years_required": ex_spec["min_audit_years"],
            "audit_years_met": audit_years_met,
            "recommendation_pt": (
                "Pronto para submissão regulatória / roadshow institucional."
                if readiness_score_pct >= 80.0 and audit_years_met
                else "Estruturar itens pendentes de Due Diligence e Governação antes do registo em bolsa."
            ),
            "recommendation_en": (
                "Ready for regulatory filing and institutional roadshow."
                if readiness_score_pct >= 80.0 and audit_years_met
                else "Complete pending Due Diligence and Corporate Governance items prior to exchange filing."
            ),
            "recommendation_fr": (
                "Prêt pour le dépôt réglementaire et le roadshow institutionnel."
                if readiness_score_pct >= 80.0 and audit_years_met
                else "Compléter les éléments en attente de Due Diligence et Gouvernance avant l'introduction."
            ),
        },
        "data_provenance": {
            "historical_is_synthetic": not bool(historical_financials),
            "peers_are_synthetic": peers_are_synthetic,
            "fintech_is_synthetic": not bool(ft),
            "sotp_is_synthetic": sotp_is_synthetic,
            "nav_is_synthetic": not bool(nav_in),
            "market_is_synthetic": not bool(mkt),
            "any_synthetic": bool(
                not historical_financials
                or peers_are_synthetic
                or not ft
                or sotp_is_synthetic
                or not nav_in
                or not mkt
            ),
            "source_summary": (
                "Audited / user-supplied model"
                if (bool(historical_financials) and not peers_are_synthetic and not sotp_is_synthetic)
                else "Contains benchmark / fallback estimates for unpopulated sections"
            ),
        },
    }
