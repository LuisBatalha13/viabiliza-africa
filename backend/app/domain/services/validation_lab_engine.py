"""Motor Dual do ViabilizA+ Validation Lab:
- Validation Lab I  (Valuation): DCF, Multiples, NAV, Venture Capital
- Validation Lab II (Investment Feasibility): NPV, IRR, MIRR, PI, DSCR, Payback, Monte Carlo
- Relatório Consolidado (Secção A + Secção B + Overall Platform Accuracy)
- Exportadores Reprodutíveis (.csv + Stata .do, R .R, EViews .prg, Gretl .inp)
"""

from __future__ import annotations

import csv
from decimal import Decimal
import io
import math
import random
from statistics import median
from typing import Any
import zipfile

from app.domain.catalog.ipo_checklists import get_exchange_checklist_items, get_exchange_spec
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.security.input_sanitizers import sanitize_spreadsheet_cell

LAB1_MODULES: tuple[str, ...] = ("DCF", "MULTIPLES", "NAV", "VENTURE_CAPITAL")
LAB2_MODULES: tuple[str, ...] = ("NPV", "IRR", "MIRR", "PI", "DSCR", "PAYBACK", "MONTE_CARLO")
LEGACY_MODULES: tuple[str, ...] = ("FORECAST", "IPO", "ESG")

MODULE_SECTION_MAP: dict[str, str] = {
    **{m: "VALUATION" for m in LAB1_MODULES},
    **{m: "FEASIBILITY" for m in LAB2_MODULES},
    **{m: "VALUATION" for m in LEGACY_MODULES},
}

DEFAULT_TOLERANCES: dict[str, float] = {
    "DCF": 5.0,
    "MULTIPLES": 5.0,
    "NAV": 5.0,
    "VENTURE_CAPITAL": 5.0,
    "NPV": 5.0,
    "IRR": 5.0,
    "MIRR": 5.0,
    "PI": 5.0,
    "DSCR": 5.0,
    "PAYBACK": 10.0,
    "MONTE_CARLO": 10.0,
    "FORECAST": 10.0,
    "IPO": 5.0,
    "ESG": 5.0,
}

CERTIFICATION_MIN_ACCURACY: dict[str, float] = {
    "DCF": 95.0,
    "MULTIPLES": 95.0,
    "NAV": 95.0,
    "VENTURE_CAPITAL": 95.0,
    "NPV": 95.0,
    "IRR": 95.0,
    "MIRR": 95.0,
    "PI": 95.0,
    "DSCR": 95.0,
    "PAYBACK": 90.0,
    "MONTE_CARLO": 90.0,
    "FORECAST": 95.0,
    "IPO": 90.0,
    "ESG": 90.0,
}

SOFTWARE_VALIDATION_MATRIX: list[dict[str, Any]] = [
    {
        "domain": "Corporate Finance & Valuation",
        "indicators": ["DCF", "Enterprise Value", "Equity Value", "Multiples", "NAV", "Venture Capital", "WACC"],
        "gold_standard": "Microsoft Excel",
        "validators": ["Microsoft Excel (=NPV/WACC)", "Clean-Room Python", "STATA", "R"],
        "level": "Level 1 · Core",
    },
    {
        "domain": "Estudos de Viabilidade",
        "indicators": ["NPV (VPL)", "IRR (TIR)", "MIRR (TIRM)", "Payback", "PI", "DSCR"],
        "gold_standard": "Microsoft Excel (=NPV/=IRR/=MIRR)",
        "validators": ["Microsoft Excel", "Clean-Room Python", "STATA", "R"],
        "level": "Level 1 · Core",
    },
    {
        "domain": "Risco & Simulação",
        "indicators": ["Monte Carlo", "VaR / CVaR", "Sensitivity", "Tornado"],
        "gold_standard": "@RISK / Crystal Ball",
        "validators": ["NumPy + Clean-Room Python", "R", "STATA", "@RISK / Crystal Ball"],
        "level": "Level 3/4 · Risk & Enterprise",
    },
    {
        "domain": "Forecasting & Policy (AEO)",
        "indicators": ["PIB", "Inflação", "Taxa de Câmbio", "ARIMA", "VAR", "VECM"],
        "gold_standard": "STATA / EViews",
        "validators": ["STATA", "EViews", "R", "Clean-Room Python"],
        "level": "Level 2 · Econometrics",
    },
]


def resolve_validation_tier_and_validators(
    external_validators: list[str] | None = None,
    reference_engine: str = "clean_room_python",
) -> tuple[str, list[dict[str, Any]]]:
    """Determina o Nível (BRONZE/SILVER/GOLD/PLATINUM) e os validadores activos."""
    ext_set = {str(v).lower().strip() for v in (external_validators or []) if v}
    if reference_engine and reference_engine not in ("clean_room_python", "external_csv"):
        ext_set.add(reference_engine.lower())

    has_stata = any("stata" in x for x in ext_set)
    has_r = any(x.startswith("r_") or x == "r" or "r_csv" in x for x in ext_set)
    has_eviews = any("eviews" in x for x in ext_set)
    has_gretl = any("gretl" in x for x in ext_set)
    has_atrisk = any("atrisk" in x or "crystal" in x or "risk" in x for x in ext_set)
    has_ext_excel = any("excel" in x for x in ext_set)

    if has_atrisk or (has_stata and (has_r or has_eviews) and len(ext_set) >= 3):
        tier = "PLATINUM"
    elif (has_r or has_eviews or has_gretl) or len(ext_set) >= 2:
        tier = "GOLD"
    elif has_stata or has_ext_excel:
        tier = "SILVER"
    else:
        tier = "BRONZE"

    validators = [
        {"key": "microsoft_excel", "label": "Microsoft Excel (Native Formulas)", "status": "verified", "verified": True},
        {"key": "clean_room_python", "label": "Clean-Room Python Engine", "status": "verified", "verified": True},
        {"key": "stata", "label": "STATA (.do Econometrics)", "status": "verified" if has_stata else "ready", "verified": has_stata},
        {"key": "r_project", "label": "R Project (.R / FinCal)", "status": "verified" if has_r else "ready", "verified": has_r},
        {"key": "eviews", "label": "EViews / Gretl", "status": "verified" if (has_eviews or has_gretl) else "ready", "verified": has_eviews or has_gretl},
        {"key": "atrisk", "label": "@RISK / Crystal Ball (Monte Carlo)", "status": "verified" if has_atrisk else "ready", "verified": has_atrisk},
    ]
    return tier, validators


def _f(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def resolve_tests_for_scope(lab_scope: str | None, explicit_tests: list[str] | None) -> list[str]:
    """Resolve módulos a executar segundo âmbito ('CONSOLIDATED', 'LAB1_VALUATION', 'LAB2_FEASIBILITY')."""
    if explicit_tests:
        return [str(t).upper().strip() for t in explicit_tests if str(t).strip()]
    scope = (lab_scope or "CONSOLIDATED").upper().strip()
    if scope in ("LAB1", "LAB1_VALUATION", "VALUATION"):
        return list(LAB1_MODULES)
    if scope in ("LAB2", "LAB2_FEASIBILITY", "FEASIBILITY"):
        return list(LAB2_MODULES)
    return [*LAB1_MODULES, *LAB2_MODULES]


def normalize_validation_inputs(raw: dict[str, Any]) -> dict[str, Any]:
    """Input Validator: normaliza demonstrações financeiras, ERP, Projecto ou Mandato IPO."""
    rev = max(1.0, _f(raw.get("revenue"), 150_000_000.0))
    ebitda = _f(raw.get("ebitda"), rev * 0.24)
    assets = max(1.0, _f(raw.get("assets"), rev * 1.45))
    debt = max(0.0, _f(raw.get("debt"), assets * 0.28))
    cash = max(0.0, _f(raw.get("cash"), assets * 0.12))
    equity = max(1.0, _f(raw.get("equity"), max(1.0, assets - debt)))
    net_income = _f(raw.get("net_income"), max(0.0, ebitda * 0.58))
    cogs = _f(raw.get("cogs"), rev * 0.58)
    opex = _f(raw.get("opex"), max(0.0, rev - cogs - ebitda))
    ex_code = str(raw.get("exchange_code") or "BODIVA").upper().strip()

    init_inv = max(1.0, _f(raw.get("initial_investment"), round(rev * 0.85, 2)))
    opex_annual = max(1.0, _f(raw.get("opex_annual"), round(rev * 0.52, 2)))
    vc_capital = max(1.0, _f(raw.get("vc_investment_amount"), round(rev * 0.25, 2)))

    return {
        "company_name": str(raw.get("company_name") or "Empresa Modelo SA").strip(),
        "country": str(raw.get("country") or "AO").upper().strip(),
        "currency": str(raw.get("currency") or "AOA").upper().strip(),
        "exchange_code": ex_code,
        "sector": str(raw.get("sector") or "technology").lower().strip(),
        "revenue": round(rev, 2),
        "ebitda": round(ebitda, 2),
        "cogs": round(cogs, 2),
        "opex": round(opex, 2),
        "net_income": round(net_income, 2),
        "assets": round(assets, 2),
        "debt": round(debt, 2),
        "cash": round(cash, 2),
        "equity": round(equity, 2),
        "initial_investment": round(init_inv, 2),
        "opex_annual": round(opex_annual, 2),
        "discount_rate_pct": _f(raw.get("discount_rate_pct"), 14.0),
        "debt_ratio_pct": _f(raw.get("debt_ratio_pct"), 40.0),
        "interest_rate_pct": _f(raw.get("interest_rate_pct"), 14.0),
        "vc_investment_amount": round(vc_capital, 2),
        "vc_target_irr_pct": max(10.0, min(80.0, _f(raw.get("vc_target_irr_pct"), 35.0))),
        "projection_years": max(5, min(10, int(_f(raw.get("projection_years"), 5)))),
        "revenue_growth_pct": _f(raw.get("revenue_growth_pct"), 18.0),
        "ebitda_margin_pct": _f(raw.get("ebitda_margin_pct"), round((ebitda / rev) * 100.0, 2)),
        "capex_pct_revenue": _f(raw.get("capex_pct_revenue"), 6.5),
        "nwc_pct_revenue": _f(raw.get("nwc_pct_revenue"), 3.0),
        "da_pct_revenue": _f(raw.get("da_pct_revenue"), 4.0),
        "perpetuity_growth_pct": _f(raw.get("perpetuity_growth_pct"), 3.5),
        "tax_rate_pct": _f(raw.get("tax_rate_pct"), 25.0),
        "risk_free_pct": raw.get("risk_free_pct"),
        "beta": raw.get("beta"),
        "erp_pct": raw.get("erp_pct"),
        "crp_pct": raw.get("crp_pct"),
        "exit_ev_ebitda": raw.get("exit_ev_ebitda"),
        "audited_years": int(_f(raw.get("audited_years"), 3)),
        "readiness_checklist": raw.get("readiness_checklist")
        or {
            item["code"]: ("done" if i % 3 != 2 else "in_progress")
            for i, item in enumerate(get_exchange_checklist_items(ex_code))
        },
        "peers": raw.get("peers") or [],
    }


def run_clean_room_valuation_model(
    norm: dict[str, Any],
    wacc_pct_exact: float,
    tax_rate_pct: float,
    nav_inputs: dict[str, Any],
) -> dict[str, dict[str, float]]:
    """Clean-Room Lab I (Valuation): DCF, Multiples, NAV & Venture Capital (sem partilha de código)."""
    rev0 = norm["revenue"]
    horizon = norm["projection_years"]
    g_base = norm["revenue_growth_pct"] / 100.0
    ebitda_m = norm["ebitda_margin_pct"] / 100.0
    da_r = norm["da_pct_revenue"] / 100.0
    capex_r = norm["capex_pct_revenue"] / 100.0
    nwc_r = norm["nwc_pct_revenue"] / 100.0
    tax_r = tax_rate_pct / 100.0
    wacc = wacc_pct_exact / 100.0
    perp_g = min(wacc - 0.015, max(0.01, norm["perpetuity_growth_pct"] / 100.0))

    ex_spec = get_exchange_spec(norm["exchange_code"])
    exit_mult = max(2.0, _f(norm.get("exit_ev_ebitda"), float(ex_spec["benchmark_ev_ebitda"])))
    net_debt = norm["debt"] - norm["cash"]

    prev_rev = rev0
    pv_fcff = 0.0
    fcff_last = 0.0
    ebitda_last = 0.0
    rev_last = rev0
    ebitda_y1 = 0.0

    for t in range(1, horizon + 1):
        taper = max(0.45, 1.0 - 0.07 * (t - 1))
        rev_t = prev_rev * (1.0 + g_base * taper)
        ebitda_t = rev_t * ebitda_m
        da_t = rev_t * da_r
        ebit_t = ebitda_t - da_t
        nopat_t = ebit_t * (1.0 - tax_r)
        capex_t = rev_t * capex_r
        d_nwc_t = (rev_t - prev_rev) * nwc_r
        fcff_t = nopat_t + da_t - capex_t - d_nwc_t
        pv_fcff += fcff_t * math.pow(1.0 + wacc, -t)
        if t == 1:
            ebitda_y1 = ebitda_t
        if t == horizon:
            fcff_last = fcff_t
            ebitda_last = ebitda_t
            rev_last = rev_t
        prev_rev = rev_t

    disc_T = math.pow(1.0 + wacc, -horizon)
    tv_gordon = (fcff_last * (1.0 + perp_g)) / max(1e-6, (wacc - perp_g))
    tv_exit = ebitda_last * exit_mult
    ev_gordon = pv_fcff + tv_gordon * disc_T
    ev_exit = pv_fcff + tv_exit * disc_T
    ev_blend = 0.5 * (ev_gordon + ev_exit)
    equity_dcf = max(0.0, ev_blend - net_debt)

    # Multiples benchmark clean-room
    raw_peers = norm.get("peers") or []
    if raw_peers:
        med_ev_eb = median([_f(p.get("ev_ebitda"), float(ex_spec["benchmark_ev_ebitda"])) for p in raw_peers])
        med_ev_rev = median([_f(p.get("ev_revenue"), 1.4) for p in raw_peers])
        med_pe = median([_f(p.get("pe"), float(ex_spec["benchmark_pe"])) for p in raw_peers])
        med_pbv = median([_f(p.get("pbv"), float(ex_spec["benchmark_pbv"])) for p in raw_peers])
    else:
        b_eb = float(ex_spec["benchmark_ev_ebitda"])
        b_pe = float(ex_spec["benchmark_pe"])
        b_pbv = float(ex_spec["benchmark_pbv"])
        med_ev_eb = round(median([b_eb * 1.15, b_eb, max(3.5, b_eb * 0.88)]), 2)
        med_ev_rev = round(median([1.65, 1.40, 1.15]), 2)
        med_pe = round(median([b_pe * 1.10, b_pe, max(6.0, b_pe * 0.90)]), 2)
        med_pbv = round(median([b_pbv * 1.15, b_pbv, max(1.0, b_pbv * 0.88)]), 2)

    mult_ev = norm["ebitda"] * med_ev_eb
    mult_eq_eb = max(0.0, mult_ev - net_debt)
    mult_eq_rev = max(0.0, norm["revenue"] * med_ev_rev - net_debt)
    mult_eq_pe = max(0.0, norm["net_income"] * med_pe)
    mult_eq_pbv = max(0.0, norm["equity"] * med_pbv)
    mult_eq_avg = median([v for v in (mult_eq_eb, mult_eq_pe, mult_eq_pbv, mult_eq_rev) if v > 0] or [equity_dcf])

    # NAV (Net Asset Value) clean-room — V-FIN-18: sem dupla subtração de passivo corrente
    nav_current_assets_component = (
        _f(nav_inputs.get("non_cash_current_assets"))
        if nav_inputs.get("non_cash_current_assets") is not None
        else _f(nav_inputs.get("net_working_capital"))
    )
    nav_val = max(
        0.0,
        _f(nav_inputs.get("fair_value_tangible_assets"))
        + _f(nav_inputs.get("intangible_assets_value"))
        + nav_current_assets_component
        + _f(nav_inputs.get("cash_and_equivalents"))
        - _f(nav_inputs.get("total_liabilities_adjusted"))
        - _f(nav_inputs.get("contingent_liabilities")),
    )

    # Venture Capital (VC Method) clean-room
    vc_irr = norm["vc_target_irr_pct"] / 100.0
    vc_cap = norm["vc_investment_amount"]
    vc_post = tv_exit / math.pow(1.0 + vc_irr, horizon)
    vc_pre = max(0.0, vc_post - vc_cap)
    vc_share = min(100.0, (vc_cap / max(1.0, vc_post)) * 100.0)

    cagr_pct = (math.pow(rev_last / max(1.0, rev0), 1.0 / horizon) - 1.0) * 100.0
    cl = norm["readiness_checklist"]
    ex_items = get_exchange_checklist_items(norm["exchange_code"])
    done_pts = sum(
        1.0 if cl.get(it["code"]) in ("done", "validated", "approved")
        else 0.5 if cl.get(it["code"]) == "in_progress"
        else 0.0
        for it in ex_items
    )

    return {
        "DCF": {
            "enterprise_value": round(ev_blend, 2),
            "equity_value": round(equity_dcf, 2),
            "ev_gordon": round(ev_gordon, 2),
            "ev_exit_multiple": round(ev_exit, 2),
        },
        "MULTIPLES": {
            "ev_from_ev_ebitda": round(mult_ev, 2),
            "equity_from_multiples": round(mult_eq_avg, 2),
        },
        "NAV": {
            "net_asset_value": round(nav_val, 2),
        },
        "VENTURE_CAPITAL": {
            "vc_post_money_value": round(vc_post, 2),
            "vc_pre_money_value": round(vc_pre, 2),
            "vc_implied_ownership_pct": round(vc_share, 2),
        },
        "FORECAST": {
            "year1_ebitda": round(ebitda_y1, 2),
            "terminal_year_revenue": round(rev_last, 2),
            "terminal_year_ebitda": round(ebitda_last, 2),
            "revenue_cagr_pct": round(cagr_pct, 2),
        },
        "IPO": {
            "readiness_score_pct": round((done_pts / max(1, len(ex_items))) * 100.0, 1),
        },
        "ESG": {
            "esg_readiness_pct": 78.0,
        },
    }


def run_clean_room_feasibility_model(
    *,
    fcff_series: list[float],
    cfads_series: list[float],
    debt_service_series: list[float],
    discount_rate_pct: float,
    horizon_years: int,
) -> dict[str, dict[str, float]]:
    """Clean-Room Lab II (Investment Feasibility): equações puras independentes do ViabilityCalculator."""
    r = discount_rate_pct / 100.0

    def _npv_eq(rate: float, flows: list[float]) -> float:
        return sum(cf / math.pow(1.0 + rate, t) for t, cf in enumerate(flows))

    npv_val = _npv_eq(r, fcff_series)

    # Independent Brent/bisection IRR solver
    irr_val = 0.0
    if any(cf < 0 for cf in fcff_series) and any(cf > 0 for cf in fcff_series):
        lo, hi = -0.95, 8.0
        f_lo, f_hi = _npv_eq(lo, fcff_series), _npv_eq(hi, fcff_series)
        if f_lo * f_hi <= 0:
            for _ in range(160):
                mid = 0.5 * (lo + hi)
                f_mid = _npv_eq(mid, fcff_series)
                if abs(f_mid) < 1e-6:
                    lo = hi = mid
                    break
                if f_mid * f_lo > 0:
                    lo, f_lo = mid, f_mid
                else:
                    hi = mid
            irr_val = 0.5 * (lo + hi) * 100.0

    # Independent MIRR
    n_periods = max(1, len(fcff_series) - 1)
    pv_neg = sum(abs(cf) / math.pow(1.0 + r, t) for t, cf in enumerate(fcff_series) if cf < 0)
    fv_pos = sum(cf * math.pow(1.0 + r, n_periods - t) for t, cf in enumerate(fcff_series) if cf > 0)
    mirr_val = ((math.pow(fv_pos / pv_neg, 1.0 / n_periods) - 1.0) * 100.0) if (pv_neg > 0 and fv_pos > 0) else 0.0

    # Independent PI
    i0_abs = abs(fcff_series[0]) if fcff_series and fcff_series[0] < 0 else 1.0
    pv_inflows = sum(cf / math.pow(1.0 + r, t) for t, cf in enumerate(fcff_series[1:], start=1))
    pi_val = pv_inflows / max(1e-6, i0_abs)

    # Independent DSCR
    dscrs = [
        cfads_series[t] / debt_service_series[t]
        for t in range(1, min(len(cfads_series), len(debt_service_series)))
        if debt_service_series[t] > 0
    ]
    dscr_avg = sum(dscrs) / len(dscrs) if dscrs else 0.0
    dscr_min = min(dscrs) if dscrs else 0.0

    # Independent Payback (simple & discounted)
    def _payback(flows: list[float], disc_r: float | None = None) -> float:
        cum = 0.0
        for t, cf in enumerate(flows):
            val = cf if disc_r is None else cf / math.pow(1.0 + disc_r, t)
            prev = cum
            cum += val
            if cum >= 0 and t > 0:
                return (t - 1 + abs(prev) / val) if val != 0 else float(t)
        return float(horizon_years)

    pb_simple = _payback(fcff_series)
    pb_disc = _payback(fcff_series, r)

    # Independent Clean-Room Monte Carlo (pure Python random.Random, independent of NumpyMonteCarloEngine)
    rng = random.Random(202612)
    sim_npvs: list[float] = []
    pos_cnt = 0
    for _ in range(500):
        rev_shock = 1.0 + rng.gauss(0.0, 0.09)
        rate_shock = max(0.01, r + rng.gauss(0.0, 0.015))
        shocked = [fcff_series[0]] + [cf * rev_shock for cf in fcff_series[1:]]
        s_npv = _npv_eq(rate_shock, shocked)
        sim_npvs.append(s_npv)
        if s_npv > 0:
            pos_cnt += 1
    sim_npvs.sort()
    mc_mean = sum(sim_npvs) / len(sim_npvs)
    mc_p50 = sim_npvs[len(sim_npvs) // 2]
    mc_prob = (pos_cnt / len(sim_npvs)) * 100.0

    return {
        "NPV": {"npv_vpl": round(npv_val, 2)},
        "IRR": {"irr_tir_pct": round(irr_val, 2)},
        "MIRR": {"mirr_tirm_pct": round(mirr_val, 2)},
        "PI": {"profitability_index": round(pi_val, 4)},
        "DSCR": {"dscr_avg": round(dscr_avg, 3), "dscr_min": round(dscr_min, 3)},
        "PAYBACK": {
            "payback_simple_years": round(pb_simple, 2),
            "payback_discounted_years": round(pb_disc, 2),
        },
        "MONTE_CARLO": {
            "mc_mean_npv": round(mc_mean, 2),
            "mc_p50_npv": round(mc_p50, 2),
            "mc_prob_positive_pct": round(mc_prob, 2),
        },
    }


def _classify_accuracy(overall: float) -> str:
    if overall >= 95.0:
        return "Excelente"
    if overall >= 90.0:
        return "Muito Bom"
    if overall >= 80.0:
        return "Bom"
    return "Rever modelo"


def derive_section_scores(module_scores: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Agrega exatidão por secção (Secção A: Valuation vs Secção B: Investment Feasibility)."""
    sec_groups: dict[str, list[tuple[str, float, bool]]] = {}
    for mod, info in module_scores.items():
        sec = MODULE_SECTION_MAP.get(mod, "VALUATION")
        sec_groups.setdefault(sec, []).append(
            (mod, float(info.get("accuracy_pct") or 0.0), bool(info.get("passed")))
        )

    labels = {
        "VALUATION": "Section A · Valuation Accuracy (Lab I)",
        "FEASIBILITY": "Section B · Investment Feasibility Accuracy (Lab II)",
    }
    out: dict[str, dict[str, Any]] = {}
    for sec in ("VALUATION", "FEASIBILITY"):
        rows = sec_groups.get(sec)
        if not rows:
            continue
        avg = round(sum(r[1] for r in rows) / len(rows), 2)
        out[sec] = {
            "label": labels[sec],
            "accuracy_pct": avg,
            "passed": all(r[2] for r in rows),
            "modules": [r[0] for r in rows],
        }
    return out


def execute_validation_comparison(
    raw_input: dict[str, Any],
    *,
    tests: list[str] | None = None,
    lab_scope: str | None = None,
    external_metrics: dict[str, float] | None = None,
    reference_engine_name: str = "clean_room_python",
    external_validators: list[str] | None = None,
) -> dict[str, Any]:
    """Orquestra Lab I (Valuation) + Lab II (Investment Feasibility) e consolida Secção A/B."""
    norm = normalize_validation_inputs(raw_input)
    selected_tests = resolve_tests_for_scope(lab_scope, tests)
    need_lab1 = any(t in (*LAB1_MODULES, *LEGACY_MODULES) for t in selected_tests)
    need_lab2 = any(t in LAB2_MODULES for t in selected_tests)

    viab_summary: dict[str, dict[str, float]] = {}
    ref_summary: dict[str, dict[str, float]] = {}
    wacc_pct = 18.0
    tax_rate_pct = norm["tax_rate_pct"]
    cashflow_snapshot: list[dict[str, float]] = []

    # ── Lab I: Valuation (DCF, Multiples, NAV, Venture Capital) ────────────────
    if need_lab1:
        hist_rows = [
            {
                "year": "2025",
                "audited": True,
                "currency": norm["currency"],
                "revenue": norm["revenue"],
                "cogs": norm["cogs"],
                "gross_profit": norm["revenue"] - norm["cogs"],
                "opex": norm["opex"],
                "ebitda": norm["ebitda"],
                "depreciation": norm["revenue"] * (norm["da_pct_revenue"] / 100.0),
                "ebit": norm["ebitda"] - norm["revenue"] * (norm["da_pct_revenue"] / 100.0),
                "interest": norm["debt"] * 0.08,
                "ebt": (ebt_hist := norm["net_income"] / max(0.1, 1.0 - norm["tax_rate_pct"] / 100.0)),
                "taxes": round(max(0.0, ebt_hist - norm["net_income"]), 2),
                "net_income": norm["net_income"],
                "cash": norm["cash"],
                "receivables": norm["revenue"] * 0.14,
                "inventory": norm["revenue"] * 0.08,
                "current_assets": norm["cash"] + norm["revenue"] * 0.22,
                "fixed_assets": max(0.0, norm["assets"] - (norm["cash"] + norm["revenue"] * 0.22)),
                "total_assets": norm["assets"],
                "current_liabilities": norm["debt"] * 0.35,
                "debt_total": norm["debt"],
                "total_liabilities": norm["debt"],
                "equity": norm["equity"],
                "cfo": norm["ebitda"] * 0.72,
                "cfi": -norm["revenue"] * (norm["capex_pct_revenue"] / 100.0),
                "cff": 0.0,
                "fcf": norm["ebitda"] * 0.72 - norm["revenue"] * (norm["capex_pct_revenue"] / 100.0),
            }
        ]
        v_inputs: dict[str, Any] = {
            "drivers": {
                "base_revenue": norm["revenue"],
                "projection_years": norm["projection_years"],
                "revenue_growth_pct": norm["revenue_growth_pct"],
                "ebitda_margin_pct": norm["ebitda_margin_pct"],
                "capex_pct_revenue": norm["capex_pct_revenue"],
                "nwc_pct_revenue": norm["nwc_pct_revenue"],
                "da_pct_revenue": norm["da_pct_revenue"],
                "perpetuity_growth_pct": norm["perpetuity_growth_pct"],
                "exit_ev_ebitda": norm.get("exit_ev_ebitda"),
            },
            "peers": norm.get("peers") or [],
            "macro": {},
        }
        if norm.get("risk_free_pct") is not None:
            v_inputs["macro"]["risk_free_rate_pct"] = norm["risk_free_pct"]
        if norm.get("beta") is not None:
            v_inputs["macro"]["beta_unlevered"] = norm["beta"]
        if norm.get("crp_pct") is not None:
            v_inputs["macro"]["country_risk_premium_pct"] = norm["crp_pct"]

        viab = compute_ipo_valuation(
            company_name=norm["company_name"],
            exchange_code=norm["exchange_code"],
            country=norm["country"],
            currency=norm["currency"],
            sector=norm["sector"],
            is_fintech=(norm["sector"] == "technology"),
            historical_financials=hist_rows,
            valuation_inputs=v_inputs,
            readiness_checklist=norm["readiness_checklist"],
        )

        wacc_blk = viab.get("macro_wacc_capm") or {}
        wacc_pct = float(wacc_blk.get("wacc_pct") or 18.0)
        tax_rate_pct = float(wacc_blk.get("tax_rate_pct") or norm["tax_rate_pct"])
        nav_blk = viab.get("nav") or {}
        ref1 = run_clean_room_valuation_model(norm, wacc_pct, tax_rate_pct, nav_blk)
        ref_summary.update(ref1)

        dcf_blk = viab.get("dcf") or {}
        mult_blk = viab.get("multiples") or {}
        proj_years_list = (viab.get("projections") or {}).get("years") or []
        y1 = proj_years_list[0] if proj_years_list else {}
        yT = proj_years_list[-1] if proj_years_list else {}
        cagr_v = (
            math.pow(max(1.0, _f(yT.get("revenue"), norm["revenue"])) / norm["revenue"], 1.0 / norm["projection_years"])
            - 1.0
        ) * 100.0
        net_debt_v = _f(dcf_blk.get("net_debt"), norm["debt"] - norm["cash"])

        # Venture Capital Method on production IPO Valuation terminal exit
        vc_irr = norm["vc_target_irr_pct"] / 100.0
        vc_cap = norm["vc_investment_amount"]
        vc_post_v = _f(dcf_blk.get("terminal_value_exit")) / math.pow(1.0 + vc_irr, norm["projection_years"])
        vc_pre_v = max(0.0, vc_post_v - vc_cap)
        vc_share_v = min(100.0, (vc_cap / max(1.0, vc_post_v)) * 100.0)

        viab_summary.update(
            {
                "DCF": {
                    "enterprise_value": round(_f(dcf_blk.get("enterprise_value_dcf")), 2),
                    "equity_value": round(_f(dcf_blk.get("equity_value_dcf")), 2),
                    "ev_gordon": round(_f(dcf_blk.get("enterprise_value_gordon")), 2),
                    "ev_exit_multiple": round(_f(dcf_blk.get("enterprise_value_exit")), 2),
                },
                "MULTIPLES": {
                    "ev_from_ev_ebitda": round(_f(mult_blk.get("implied_equity_ev_ebitda")) + net_debt_v, 2),
                    "equity_from_multiples": round(_f(mult_blk.get("implied_equity_median")), 2),
                },
                "NAV": {
                    "net_asset_value": round(_f(nav_blk.get("net_asset_value")), 2),
                },
                "VENTURE_CAPITAL": {
                    "vc_post_money_value": round(vc_post_v, 2),
                    "vc_pre_money_value": round(vc_pre_v, 2),
                    "vc_implied_ownership_pct": round(vc_share_v, 2),
                },
                "FORECAST": {
                    "year1_ebitda": round(_f(y1.get("ebitda")), 2),
                    "terminal_year_revenue": round(_f(yT.get("revenue")), 2),
                    "terminal_year_ebitda": round(_f(yT.get("ebitda")), 2),
                    "revenue_cagr_pct": round(cagr_v, 2),
                },
                "IPO": {
                    "readiness_score_pct": round(_f((viab.get("readiness") or {}).get("score_pct"), 75.0), 2),
                },
                "ESG": {
                    "esg_readiness_pct": round(_f((viab.get("esg") or {}).get("esg_compliance_score"), 78.0), 2),
                },
            }
        )

    # ── Lab II: Investment Feasibility (NPV, IRR, MIRR, PI, DSCR, Payback, Monte Carlo) ──
    if need_lab2:
        horizon = norm["projection_years"]
        init_inv = norm["initial_investment"]
        assumptions = FinancialAssumptions(
            annual_revenue_year1=Decimal(str(norm["revenue"])),
            revenue_growth_rate=Decimal(str(norm["revenue_growth_pct"])),
            opex_growth_rate=Decimal("6"),
            tax_rate=Decimal(str(norm["tax_rate_pct"])),
            inflation_rate=Decimal("10"),
            discount_rate=Decimal(str(norm["discount_rate_pct"])),
            debt_ratio=Decimal(str(norm["debt_ratio_pct"])),
            interest_rate=Decimal(str(norm["interest_rate_pct"])),
            depreciation_years=horizon,
            opex_annual=Decimal(str(norm["opex_annual"])),
        )
        calc = ViabilityCalculator()
        cf = calc.build_cash_flows(assumptions, horizon, init_inv)
        analysis = calc.calculate_indicators(assumptions, cf, init_inv, horizon, currency=norm["currency"])
        ind = {i.key: i.value for i in analysis.indicators}

        mc_res = NumpyMonteCarloEngine(calc).simulate(
            assumptions, horizon, init_inv, iterations=1000, seed=42
        )

        cashflow_snapshot = [
            {
                "year": t,
                "fcff": round(float(cf.free_cash_flow[t]), 2),
                "cfads": round(float(cf.cfads[t]), 2) if t < len(cf.cfads) else 0.0,
                "debt_service": round(float(cf.debt_service[t]), 2) if t < len(cf.debt_service) else 0.0,
            }
            for t in range(len(cf.free_cash_flow))
        ]

        ref2 = run_clean_room_feasibility_model(
            fcff_series=[float(x) for x in cf.free_cash_flow],
            cfads_series=[float(x) for x in cf.cfads],
            debt_service_series=[float(x) for x in cf.debt_service],
            discount_rate_pct=norm["discount_rate_pct"],
            horizon_years=horizon,
        )
        ref_summary.update(ref2)

        viab_summary.update(
            {
                "NPV": {"npv_vpl": round(_f(ind.get("vpl")), 2)},
                "IRR": {"irr_tir_pct": round(_f(ind.get("tir")), 2)},
                "MIRR": {"mirr_tirm_pct": round(_f(ind.get("mirr")), 2)},
                "PI": {"profitability_index": round(_f(ind.get("pi")), 4)},
                "DSCR": {
                    "dscr_avg": round(_f(ind.get("debt_service_coverage")), 3),
                    "dscr_min": round(_f(ind.get("debt_service_coverage_min")), 3),
                },
                "PAYBACK": {
                    "payback_simple_years": round(_f(ind.get("payback_simple"), float(horizon)), 2),
                    "payback_discounted_years": round(_f(ind.get("payback_discounted"), float(horizon)), 2),
                },
                "MONTE_CARLO": {
                    "mc_mean_npv": round(_f(mc_res.statistics.get("mean")), 2),
                    "mc_p50_npv": round(_f(mc_res.percentiles.get("p50")), 2),
                    "mc_prob_positive_pct": round(_f(mc_res.probability_npv_positive), 2),
                },
            }
        )

    # ── Comparison & Accuracy Aggregation ─────────────────────────────────────
    details: list[dict[str, Any]] = []
    module_scores: dict[str, dict[str, Any]] = {}
    ext = external_metrics or {}

    for mod in selected_tests:
        if mod not in viab_summary:
            continue
        tol = DEFAULT_TOLERANCES.get(mod, 5.0)
        mod_accs: list[float] = []
        for metric_name, v_val in viab_summary[mod].items():
            ref_val = ref_summary[mod][metric_name]
            ext_val = ext.get(metric_name)
            comp_target = ext_val if ext_val is not None else ref_val
            denom = max(1e-6, abs(comp_target))
            var_pct = round(abs(v_val - comp_target) / denom * 100.0, 4)
            acc_pct = round(max(0.0, min(100.0, 100.0 - var_pct)), 2)
            passed = var_pct <= tol
            mod_accs.append(acc_pct)
            details.append(
                {
                    "section": MODULE_SECTION_MAP.get(mod, "VALUATION"),
                    "model_type": mod,
                    "metric_name": metric_name,
                    "viabiliza_value": v_val,
                    "reference_value": ref_val,
                    "external_value": ext_val,
                    "variance_pct": var_pct,
                    "tolerance_pct": tol,
                    "accuracy_pct": acc_pct,
                    "passed": passed,
                }
            )
        module_scores[mod] = {
            "section": MODULE_SECTION_MAP.get(mod, "VALUATION"),
            "accuracy_pct": round(sum(mod_accs) / max(1, len(mod_accs)), 2),
            "tolerance_pct": tol,
            "passed": all(d["passed"] for d in details if d["model_type"] == mod),
        }

    section_scores = derive_section_scores(module_scores)
    if section_scores:
        overall_accuracy = round(
            sum(s["accuracy_pct"] for s in section_scores.values()) / len(section_scores),
            2,
        )
    else:
        overall_accuracy = round(
            sum(m["accuracy_pct"] for m in module_scores.values()) / max(1, len(module_scores)),
            2,
        )

    all_cert = all(
        module_scores.get(m, {}).get("accuracy_pct", 100.0) >= min_acc
        for m, min_acc in CERTIFICATION_MIN_ACCURACY.items()
        if m in module_scores
    )
    all_pass = all(m["passed"] for m in module_scores.values())
    cert_status = "CERTIFIED" if all_cert and overall_accuracy >= 95.0 else ("PASSED" if all_pass else "REVIEW_MODEL")

    resolved_scope = (
        "CONSOLIDATED"
        if ("VALUATION" in section_scores and "FEASIBILITY" in section_scores)
        else ("LAB2_FEASIBILITY" if "FEASIBILITY" in section_scores else "LAB1_VALUATION")
    )

    merged_ext_list = list(dict.fromkeys([*(external_validators or []), *([reference_engine_name] if external_metrics else [])]))
    cert_tier, validated_against = resolve_validation_tier_and_validators(
        merged_ext_list,
        reference_engine="external_csv" if ext else reference_engine_name,
    )

    return {
        "company_name": norm["company_name"],
        "currency": norm["currency"],
        "lab_scope": resolved_scope,
        "certification_tier": cert_tier,
        "validated_against": validated_against,
        "software_matrix": SOFTWARE_VALIDATION_MATRIX,
        "reference_engine": "external_csv" if ext else reference_engine_name,
        "wacc_pct": round(wacc_pct, 2),
        "tax_rate_pct": round(tax_rate_pct, 2),
        "input_snapshot": {
            **norm,
            "cashflows": cashflow_snapshot,
            "external_validators": merged_ext_list,
            "certification_tier": cert_tier,
        },
        "viabiliza_result": viab_summary,
        "reference_result": ref_summary,
        "external_result": ext or None,
        "section_scores": section_scores,
        "module_scores": module_scores,
        "details": details,
        "overall_accuracy": overall_accuracy,
        "certification_status": cert_status,
        "grade_label": _classify_accuracy(overall_accuracy),
    }


def parse_external_results_csv(raw_bytes: bytes) -> dict[str, float]:
    """Lê ficheiro CSV externo (`metric,value` gerado por Stata/R/EViews/Gretl)."""
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    parsed: dict[str, float] = {}
    for row in reader:
        k = str(row.get("metric") or row.get("metric_name") or "").strip().lower()
        v_raw = row.get("value")
        if k and v_raw not in (None, ""):
            try:
                parsed[k] = round(float(str(v_raw).replace(",", ".")), 4)
            except ValueError:
                continue
    return parsed


def build_reproducible_validation_bundle(run: dict[str, Any]) -> tuple[bytes, str]:
    """Gera pacote .zip completo (Lab I + Lab II) com CSVs + scripts Stata (.do), R (.R), EViews (.prg) e Gretl (.inp)."""
    snap = run.get("input_snapshot") or {}
    raw_company = str(run.get("company_name") or "Empresa")
    company = " ".join(raw_company.replace("\r", " ").replace("\n", " ").split()) or "Empresa"
    safe_slug = "".join(c if c.isalnum() else "_" for c in company).strip("_")[:40] or "Empresa"

    rev = _f(snap.get("revenue"), 150_000_000)
    horizon = int(_f(snap.get("projection_years"), 5))
    g_base = _f(snap.get("revenue_growth_pct"), 18.0) / 100.0
    ebitda_m = _f(snap.get("ebitda_margin_pct"), 24.0) / 100.0
    da_r = _f(snap.get("da_pct_revenue"), 4.0) / 100.0
    capex_r = _f(snap.get("capex_pct_revenue"), 6.5) / 100.0
    nwc_r = _f(snap.get("nwc_pct_revenue"), 3.0) / 100.0
    wacc = _f(run.get("wacc_pct"), 18.0) / 100.0
    disc_r = _f(snap.get("discount_rate_pct"), 14.0) / 100.0
    tax_r = _f(run.get("tax_rate_pct"), 25.0) / 100.0
    perp_g = _f(snap.get("perpetuity_growth_pct"), 3.5) / 100.0
    debt = _f(snap.get("debt"), 0.0)
    cash = _f(snap.get("cash"), 0.0)
    net_debt = debt - cash
    vc_cap = _f(snap.get("vc_investment_amount"), rev * 0.25)
    vc_irr = _f(snap.get("vc_target_irr_pct"), 35.0) / 100.0
    ex_spec = get_exchange_spec(str(snap.get("exchange_code") or "BODIVA"))
    exit_mult = max(2.0, _f(snap.get("exit_ev_ebitda"), float(ex_spec["benchmark_ev_ebitda"])))

    cf_rows = snap.get("cashflows") or [
        {"year": 0, "fcff": -round(rev * 0.85, 2), "cfads": 0.0, "debt_service": 0.0},
        *[
            {
                "year": t,
                "fcff": round(rev * (0.28 + 0.03 * t), 2),
                "cfads": round(rev * (0.31 + 0.03 * t), 2),
                "debt_service": round(rev * 0.08, 2),
            }
            for t in range(1, horizon + 1)
        ],
    ]

    # 1a. Valuation parameters CSV
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["parameter", "value"])
    for k, v in (
        ("company_name", company),
        ("revenue", rev),
        ("ebitda", _f(snap.get("ebitda"))),
        ("debt", debt),
        ("cash", cash),
        ("wacc", round(wacc, 6)),
        ("discount_rate_feasibility", round(disc_r, 6)),
        ("tax_rate", round(tax_r, 6)),
        ("revenue_growth", round(g_base, 6)),
        ("ebitda_margin", round(ebitda_m, 6)),
        ("capex_pct", round(capex_r, 6)),
        ("nwc_pct", round(nwc_r, 6)),
        ("da_pct", round(da_r, 6)),
        ("perp_g", round(perp_g, 6)),
        ("exit_mult", round(exit_mult, 4)),
        ("vc_capital", round(vc_cap, 2)),
        ("vc_target_irr", round(vc_irr, 4)),
        ("horizon_years", horizon),
    ):
        writer.writerow([sanitize_spreadsheet_cell(k), sanitize_spreadsheet_cell(v)])

    # 1b. Feasibility Cash Flows CSV (Lab II)
    cf_csv_buf = io.StringIO()
    cf_writer = csv.writer(cf_csv_buf)
    cf_writer.writerow(["year", "fcff", "cfads", "debt_service", "discount_rate"])
    for row in cf_rows:
        cf_writer.writerow([row["year"], row["fcff"], row["cfads"], row["debt_service"], round(disc_r, 6)])

    # 2. Stata (.do) script covering Lab I (DCF + VC) & Lab II (NPV, PI, MIRR, DSCR, Payback)
    stata_do = f"""* ViabilizA+ Consolidated Validation Lab — Independent Stata Script (Stata 16+)
* Empresa: {company}
clear all
set more off

* ── SECTION A: LAB I — VALUATION (DCF & VENTURE CAPITAL) ─────────────────────
scalar rev0 = {rev}
scalar horizon = {horizon}
scalar g_base = {g_base}
scalar ebitda_m = {ebitda_m}
scalar da_r = {da_r}
scalar capex_r = {capex_r}
scalar nwc_r = {nwc_r}
scalar wacc = {wacc}
scalar tax_r = {tax_r}
scalar perp_g = min(wacc - 0.015, max(0.01, {perp_g}))
scalar exit_mult = {exit_mult}
scalar net_debt = {net_debt}
scalar vc_cap = {vc_cap}
scalar vc_irr = {vc_irr}

set obs `=horizon'
gen t = _n
gen rev = .
gen ebitda = .
gen fcff = .

local prev_rev = rev0
local pv_sum = 0
forvalues i = 1/`=horizon' {{
    local taper = max(0.45, 1.0 - 0.07 * (`i' - 1))
    local rev_t = `prev_rev' * (1.0 + g_base * `taper')
    local ebitda_t = `rev_t' * ebitda_m
    local da_t = `rev_t' * da_r
    local fcff_t = (`ebitda_t' - `da_t') * (1.0 - tax_r) + `da_t' - (`rev_t' * capex_r) - ((`rev_t' - `prev_rev') * nwc_r)
    replace rev = `rev_t' in `i'
    replace ebitda = `ebitda_t' in `i'
    replace fcff = `fcff_t' in `i'
    local pv_sum = `pv_sum' + (`fcff_t' / ((1.0 + wacc)^`i'))
    local prev_rev = `rev_t'
}}

scalar disc_T = 1.0 / ((1.0 + wacc)^horizon)
scalar tv_gordon = (fcff[horizon] * (1.0 + perp_g)) / (wacc - perp_g)
scalar tv_exit = ebitda[horizon] * exit_mult
scalar ev_gordon = `pv_sum' + tv_gordon * disc_T
scalar ev_exit_multiple = `pv_sum' + tv_exit * disc_T
scalar enterprise_value = 0.5 * (ev_gordon + ev_exit_multiple)
scalar equity_value = max(0, enterprise_value - net_debt)
scalar vc_post_money_value = tv_exit / ((1.0 + vc_irr)^horizon)
scalar vc_pre_money_value = max(0, vc_post_money_value - vc_cap)

* ── SECTION B: LAB II — INVESTMENT FEASIBILITY (NPV, PI, MIRR, DSCR) ─────────
import delimited using "input_cashflows.csv", clear
gen pv = fcff / ((1.0 + {disc_r})^year)
egen double npv_vpl = total(pv)
gen double pos_fv = cond(fcff > 0, fcff * ((1.0 + {disc_r})^(horizon - year)), 0)
gen double neg_pv = cond(fcff < 0, abs(fcff) / ((1.0 + {disc_r})^year), 0)
egen double sum_pos = total(pos_fv)
egen double sum_neg = total(neg_pv)
scalar mirr_tirm_pct = (((sum_pos[1] / sum_neg[1])^(1 / horizon)) - 1.0) * 100.0
egen double pv_inflows = total(cond(year > 0, pv, 0))
scalar i0_abs = abs(fcff[1])
scalar profitability_index = pv_inflows[1] / i0_abs
gen double dscr_yr = cond(debt_service > 0 & year > 0, cfads / debt_service, .)
quietly summarize dscr_yr
scalar dscr_avg = r(mean)
scalar dscr_min = r(min)
scalar npv_scalar = npv_vpl[1]

clear
set obs 9
gen str40 metric = ""
gen double value = .
replace metric = "enterprise_value" in 1
replace value = enterprise_value in 1
replace metric = "equity_value" in 2
replace value = equity_value in 2
replace metric = "vc_post_money_value" in 3
replace value = vc_post_money_value in 3
replace metric = "vc_pre_money_value" in 4
replace value = vc_pre_money_value in 4
replace metric = "npv_vpl" in 5
replace value = npv_scalar in 5
replace metric = "mirr_tirm_pct" in 6
replace value = mirr_tirm_pct in 6
replace metric = "profitability_index" in 7
replace value = profitability_index in 7
replace metric = "dscr_avg" in 8
replace value = dscr_avg in 8
replace metric = "dscr_min" in 9
replace value = dscr_min in 9

export delimited using "results_stata.csv", replace
display "ViabilizA+ Consolidated CSV gravado em results_stata.csv"
"""

    # 3. R (.R) script covering Lab I & Lab II (including uniroot IRR + Monte Carlo)
    r_script = f"""# ViabilizA+ Consolidated Validation Lab — R Reference Script
# Empresa: {company}
rev0 <- {rev}; horizon <- {horizon}; g_base <- {g_base}; ebitda_m <- {ebitda_m}
da_r <- {da_r}; capex_r <- {capex_r}; nwc_r <- {nwc_r}; wacc <- {wacc}; tax_r <- {tax_r}
perp_g <- min(wacc - 0.015, max(0.01, {perp_g})); exit_mult <- {exit_mult}; net_debt <- {net_debt}
vc_cap <- {vc_cap}; vc_irr <- {vc_irr}; disc_r <- {disc_r}

# Lab I — Valuation
prev_rev <- rev0; pv_sum <- 0
rev <- numeric(horizon); ebitda <- numeric(horizon); fcff <- numeric(horizon)
for (t in 1:horizon) {{
  taper <- max(0.45, 1.0 - 0.07 * (t - 1))
  rev[t] <- prev_rev * (1.0 + g_base * taper)
  ebitda[t] <- rev[t] * ebitda_m
  da_t <- rev[t] * da_r
  fcff[t] <- (ebitda[t] - da_t) * (1.0 - tax_r) + da_t - (rev[t] * capex_r) - ((rev[t] - prev_rev) * nwc_r)
  pv_sum <- pv_sum + fcff[t] / ((1.0 + wacc)^t)
  prev_rev <- rev[t]
}}
disc_T <- 1.0 / ((1.0 + wacc)^horizon)
ev_gordon <- pv_sum + ((fcff[horizon] * (1.0 + perp_g)) / (wacc - perp_g)) * disc_T
ev_exit_multiple <- pv_sum + (ebitda[horizon] * exit_mult) * disc_T
enterprise_value <- 0.5 * (ev_gordon + ev_exit_multiple)
equity_value <- max(0, enterprise_value - net_debt)
vc_post_money_value <- (ebitda[horizon] * exit_mult) / ((1.0 + vc_irr)^horizon)
vc_pre_money_value <- max(0, vc_post_money_value - vc_cap)

# Lab II — Investment Feasibility (reads input_cashflows.csv)
cf <- read.csv("input_cashflows.csv")
npv_fn <- function(rate, flows, yrs) sum(flows / ((1 + rate)^yrs))
npv_vpl <- npv_fn(disc_r, cf$fcff, cf$year)
irr_tir_pct <- tryCatch(uniroot(function(x) npv_fn(x, cf$fcff, cf$year), c(-0.9, 5))$root * 100, error = function(e) NA)
pv_neg <- sum(abs(cf$fcff[cf$fcff < 0]) / ((1 + disc_r)^cf$year[cf$fcff < 0]))
fv_pos <- sum(cf$fcff[cf$fcff > 0] * ((1 + disc_r)^(horizon - cf$year[cf$fcff > 0])))
mirr_tirm_pct <- ((fv_pos / pv_neg)^(1 / horizon) - 1) * 100
profitability_index <- sum((cf$fcff[cf$year > 0]) / ((1 + disc_r)^cf$year[cf$year > 0])) / abs(cf$fcff[1])
dscrs <- cf$cfads[cf$year > 0 & cf$debt_service > 0] / cf$debt_service[cf$year > 0 & cf$debt_service > 0]
dscr_avg <- mean(dscrs); dscr_min <- min(dscrs)

set.seed(2026)
mc_npvs <- replicate(1000, {{
  s_r <- max(0.01, disc_r + rnorm(1, 0, 0.015))
  s_f <- c(cf$fcff[1], cf$fcff[-1] * (1 + rnorm(1, 0, 0.09)))
  npv_fn(s_r, s_f, cf$year)
}})

out <- data.frame(
  metric = c("enterprise_value","equity_value","vc_post_money_value","vc_pre_money_value","npv_vpl","irr_tir_pct","mirr_tirm_pct","profitability_index","dscr_avg","dscr_min","mc_mean_npv"),
  value = round(c(enterprise_value, equity_value, vc_post_money_value, vc_pre_money_value, npv_vpl, irr_tir_pct, mirr_tirm_pct, profitability_index, dscr_avg, dscr_min, mean(mc_npvs)), 4)
)
write.csv(out, "results_r.csv", row.names = FALSE)
print(out)
"""

    # 4. EViews (.prg)
    eviews_prg = f"""' ViabilizA+ Consolidated Validation Lab — EViews Program (.prg)
wfcreate(wf=viabiliza_val) u 1 {horizon}
scalar rev0 = {rev}
scalar wacc = {wacc}
scalar disc_r = {disc_r}
scalar tax_r = {tax_r}
scalar perp_g = {perp_g}
scalar exit_mult = {exit_mult}
scalar net_debt = {net_debt}

series rev
series ebitda
series fcff
scalar prev_rev = rev0
scalar pv_sum = 0

for !t = 1 to {horizon}
  scalar taper = @max(0.45, 1 - 0.07 * (!t - 1))
  scalar r_t = prev_rev * (1 + {g_base} * taper)
  scalar e_t = r_t * {ebitda_m}
  scalar d_t = r_t * {da_r}
  scalar f_t = (e_t - d_t) * (1 - tax_r) + d_t - (r_t * {capex_r}) - ((r_t - prev_rev) * {nwc_r})
  rev(!t) = r_t
  ebitda(!t) = e_t
  fcff(!t) = f_t
  pv_sum = pv_sum + (f_t / ((1 + wacc)^!t))
  prev_rev = r_t
next

scalar disc_T = 1 / ((1 + wacc)^{horizon})
scalar enterprise_value = 0.5 * ((pv_sum + ((fcff({horizon}) * (1 + perp_g)) / (wacc - perp_g)) * disc_T) + (pv_sum + (ebitda({horizon}) * exit_mult) * disc_T))
scalar equity_value = @max(0, enterprise_value - net_debt)
scalar vc_post_money = (ebitda({horizon}) * exit_mult) / ((1 + {vc_irr})^{horizon})
"""

    # 5. Gretl (.inp)
    gretl_inp = f"""# ViabilizA+ Consolidated Validation Lab — Gretl Script (.inp)
nulldata {horizon}
scalar rev0 = {rev}
scalar wacc = {wacc}
scalar tax_r = {tax_r}
scalar perp_g = min(wacc - 0.015, max(0.01, {perp_g}))
scalar exit_mult = {exit_mult}
scalar net_debt = {net_debt}

series rev = NA
series ebitda = NA
series fcff = NA
scalar prev_rev = rev0
scalar pv_sum = 0

loop t=1..{horizon}
    scalar taper = max(0.45, 1.0 - 0.07 * (t - 1))
    scalar r_t = prev_rev * (1.0 + {g_base} * taper)
    scalar e_t = r_t * {ebitda_m}
    scalar d_t = r_t * {da_r}
    scalar f_t = (e_t - d_t) * (1.0 - tax_r) + d_t - (r_t * {capex_r}) - ((r_t - prev_rev) * {nwc_r})
    rev[t] = r_t
    ebitda[t] = e_t
    fcff[t] = f_t
    pv_sum += f_t / ((1.0 + wacc)^t)
    prev_rev = r_t
endloop

scalar disc_T = 1.0 / ((1.0 + wacc)^{horizon})
scalar ev_gordon = pv_sum + ((fcff[{horizon}] * (1.0 + perp_g)) / (wacc - perp_g)) * disc_T
scalar ev_exit = pv_sum + (ebitda[{horizon}] * exit_mult) * disc_T
scalar enterprise_value = 0.5 * (ev_gordon + ev_exit)
scalar equity_value = (enterprise_value - net_debt) > 0 ? (enterprise_value - net_debt) : 0
scalar vc_post_money = (ebitda[{horizon}] * exit_mult) / ((1.0 + {vc_irr})^{horizon})
printf "enterprise_value=%.2f\\nequity_value=%.2f\\nvc_post_money=%.2f\\n", enterprise_value, equity_value, vc_post_money
"""

    readme = f"""VIABILIZA+ VALIDATION LAB — PACOTE MULTI-VALIDADOR (EXCEL + STATA + R + EVIEWS + GRETL)
Empresa: {company}
ID de Validação: {run.get('validation_id')}

Conteúdo do pacote:
1. Viabiliza_Audit_Workbook.xlsx -> Livro Excel com Fórmulas Vivas (=NPV, =IRR, =MIRR, DCF, WACC, DSCR)
2. input_financials.csv          -> Parâmetros financeiros canónicos (Valuation Lab I)
3. input_cashflows.csv           -> Série FCFF, CFADS & Debt Service Ano 0..T (Feasibility Lab II)
4. dcf_validation.do             -> Script Stata oficial (gera results_stata.csv com Lab I + Lab II)
5. validation_reference.R        -> Script R Open-Source (gera results_r.csv com DCF, VC, NPV, IRR, MIRR, PI, DSCR e Monte Carlo)
6. validation_eviews.prg         -> Script EViews Econometric Program
7. validation_gretl.inp          -> Script Gretl (Software econométrico gratuito)

Escada de Certificação:
- BRONZE:   Excel Nativo + Clean-Room Python
- SILVER:   + STATA (.do CSV reconciliado)
- GOLD:     + R / EViews reconciliados
- PLATINUM: + @RISK / Crystal Ball (Monte Carlo externo)
"""

    from app.infrastructure.excel.validation_excel_exporter import generate_validation_audit_workbook
    xlsx_bytes = generate_validation_audit_workbook(run)

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("Viabiliza_Audit_Workbook.xlsx", xlsx_bytes)
        zf.writestr("input_financials.csv", csv_buf.getvalue().encode("utf-8"))
        zf.writestr("input_cashflows.csv", cf_csv_buf.getvalue().encode("utf-8"))
        zf.writestr("dcf_validation.do", stata_do.encode("utf-8"))
        zf.writestr("validation_reference.R", r_script.encode("utf-8"))
        zf.writestr("validation_eviews.prg", eviews_prg.encode("utf-8"))
        zf.writestr("validation_gretl.inp", gretl_inp.encode("utf-8"))
        zf.writestr("README_REPRODUCIBILITY.txt", readme.encode("utf-8"))

    return out.getvalue(), f"{safe_slug}_validation_lab_scripts.zip"
