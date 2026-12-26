"""Matriz Padronizada de Testes de Resistência (Stress Tests) do VDI.

Recalcula deterministicamente VAL, TIR, DSCR mínimo e Payback através do
próprio ViabilityCalculator em 6 cenários padronizados:
1. OPTIMISTIC      (+15% vendas)
2. BASE            (pressupostos centrais)
3. ADVERSE_SALES   (-20% vendas)
4. FX_SHOCK        (+25% desvalorização cambial sobre componentes FX)
5. COST_OVERRUN    (+20% custos operacionais OPEX)
6. COMBINED_STRESS (-15% vendas + +15% OPEX + +15% choque cambial)
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


def _scale_decimal(val: Decimal | None, factor: float) -> Decimal | None:
    if val is None:
        return None
    return (val * Decimal(str(round(factor, 6)))).quantize(Decimal("0.01"))


def _clone_and_shock(
    base: FinancialAssumptions,
    *,
    sales_mult: float = 1.0,
    opex_mult: float = 1.0,
    fx_deval_pct: float = 0.0,
    base_investment: float,
) -> tuple[FinancialAssumptions, float]:
    """Cria cópia imutável dos pressupostos aplicando choques económicos reais sem mutar o original."""
    d = base.to_dict()
    fx_rev_share = float(base.fx_revenue_share_pct) / 100.0
    fx_opex_share = float(base.fx_opex_share_pct) / 100.0
    fx_capex_share = float(base.fx_capex_share_pct) / 100.0

    # Efeito líquido do choque cambial sobre receita, OPEX e CAPEX em moeda local
    eff_sales_mult = sales_mult * (1.0 + fx_deval_pct * fx_rev_share)
    eff_opex_mult = opex_mult * (1.0 + fx_deval_pct * fx_opex_share)
    eff_capex_mult = 1.0 + fx_deval_pct * fx_capex_share

    rev1 = _scale_decimal(base.annual_revenue_year1, eff_sales_mult)
    d["annual_revenue_year1"] = str(rev1 if rev1 is not None else base.annual_revenue_year1)

    if base.opex_annual is not None:
        d["opex_annual"] = str(_scale_decimal(base.opex_annual, eff_opex_mult))

    if base.capex_total is not None:
        d["capex_total"] = str(_scale_decimal(base.capex_total, eff_capex_mult))

    if fx_deval_pct > 0 and base.exchange_rate_local_per_usd:
        d["exchange_rate_local_per_usd"] = str(
            _scale_decimal(base.exchange_rate_local_per_usd, 1.0 + fx_deval_pct)
        )

    shocked_investment = round(base_investment * eff_capex_mult, 2)
    shocked = FinancialAssumptions.from_dict(d)
    return shocked, shocked_investment


def run_standardized_stress_matrix(
    assumptions: FinancialAssumptions,
    *,
    initial_investment: float,
    horizon_years: int = 5,
    calculator: ViabilityCalculator | None = None,
) -> dict[str, Any]:
    """Executa os 6 cenários padronizados e calcula a pontuação de resistência (0-100)."""
    calc = calculator or ViabilityCalculator()
    horizon = max(1, min(30, int(horizon_years or 5)))
    inv = max(1.0, float(initial_investment or 0.0))

    specs = (
        ("OPTIMISTIC", "Optimista", "Vendas +15%", 1.15, 1.00, 0.00, False),
        ("BASE", "Cenário-Base", "Pressupostos centrais", 1.00, 1.00, 0.00, False),
        ("ADVERSE_SALES", "Adverso (Vendas)", "Vendas -20%", 0.80, 1.00, 0.00, True),
        ("FX_SHOCK", "Choque Cambial", "Desvalorização +25%", 1.00, 1.00, 0.25, True),
        ("COST_OVERRUN", "Choque Operacional", "Custos OPEX +20%", 1.00, 1.20, 0.00, True),
        ("COMBINED_STRESS", "Stress Combinado", "Vendas -15%, OPEX +15%, Câmbio +15%", 0.85, 1.15, 0.15, True),
    )

    scenarios: list[dict[str, Any]] = []
    adverse_total = 0
    adverse_surviving = 0
    adverse_points = 0.0
    breaking_scenarios: list[str] = []
    has_debt = float(assumptions.debt_ratio) > 0.0

    for code, label, shock_desc, s_m, o_m, fx_d, is_adverse in specs:
        shocked_assump, shocked_inv = _clone_and_shock(
            assumptions,
            sales_mult=s_m,
            opex_mult=o_m,
            fx_deval_pct=fx_d,
            base_investment=inv,
        )
        cf = calc.build_cash_flows(shocked_assump, horizon, shocked_inv)
        res = calc.calculate_indicators(shocked_assump, cf, shocked_inv, horizon)
        summ = res.summary or {}
        raw_vpl = summ.get("vpl")
        if raw_vpl is None:
            raw_vpl = summ.get("val")
        if raw_vpl is None:
            raw_vpl = summ.get("npv")
        val_vpl = float(raw_vpl or 0.0)
        tir = summ.get("tir")
        dscr_min = summ.get("dscr_min")
        payback = summ.get("payback_years")

        dscr_ok = (not has_debt) or (dscr_min is None) or (float(dscr_min) >= 1.05)
        survives = (val_vpl > 0.0) and dscr_ok

        if is_adverse:
            adverse_total += 1
            if survives:
                adverse_surviving += 1
                adverse_points += 100.0
            elif val_vpl > 0.0 or (has_debt and dscr_min is not None and float(dscr_min) >= 1.0):
                adverse_points += 45.0
                breaking_scenarios.append(label)
            else:
                breaking_scenarios.append(label)

        scenarios.append(
            {
                "code": code,
                "label": label,
                "shock_description": shock_desc,
                "is_adverse": is_adverse,
                "investment_effective": shocked_inv,
                "val": round(val_vpl, 2),
                "tir_pct": round(float(tir), 2) if tir is not None else None,
                "dscr_min": round(float(dscr_min), 3) if dscr_min is not None else None,
                "payback_years": round(float(payback), 2) if payback is not None else None,
                "survives": survives,
            }
        )

    resilience_score = round(adverse_points / max(1, adverse_total), 2)
    return {
        "scenarios": scenarios,
        "adverse_scenarios_tested": adverse_total,
        "adverse_scenarios_surviving": adverse_surviving,
        "breaking_scenarios": breaking_scenarios,
        "resilience_score_0_100": resilience_score,
    }
