"""Reavaliação Financeira Contínua & Forecast Accuracy Engine (Sprint C3 — Primavera + Oracle EPM).

Permite durante a execução real de um projecto (InvestControl 360 / Contabiliza+ ERP):
1. Medir desvios sistemáticos Previsto vs. Realizado (MAPE por dimensão: CAPEX, Receita, OPEX, Prazo).
2. Recalcular deterministicamente VAL/VPL, TIR, DSCR mínimo e Payback com os custos/receitas reais
   e atrasos de cronograma (sem alterar o estudo original aprovado).
3. Emitir um Parecer VDI Actualizado (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO)
   destacando o impacto financeiro real da execução.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.domain.decision.decision_engine import evaluate_investment_decision
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


def _pct_variance(planned: float, actual: float) -> float | None:
    if planned is None or abs(planned) < 1e-6:
        return None
    return round(((actual - planned) / planned) * 100.0, 2)


def _classify_mape(mape_pct: float | None) -> str:
    if mape_pct is None:
        return "SEM_DADOS"
    if mape_pct <= 5.0:
        return "EXCELENTE"
    if mape_pct <= 15.0:
        return "BOA"
    if mape_pct <= 25.0:
        return "MODERADA"
    return "CRÍTICA"


def run_continuous_revaluation(
    *,
    project_name: str,
    sector: str,
    country: str,
    currency: str,
    planned_assumptions: FinancialAssumptions,
    planned_investment: float,
    horizon_years: int,
    actual_capex_eac: float | None = None,
    actual_revenue_annualized: float | None = None,
    actual_opex_annualized: float | None = None,
    schedule_delay_months: int = 0,
    completion_pct: float = 0.0,
    risk_profile: str = "dfi_balanced",
    calculator: ViabilityCalculator | None = None,
) -> dict[str, Any]:
    """Recalcula viabilidade com dados reais de execução e mede Forecast Accuracy (MAPE)."""
    calc = calculator or ViabilityCalculator()
    horizon = max(1, min(30, int(horizon_years or 5)))
    p_inv = max(1.0, float(planned_investment or 0.0))
    p_rev = float(planned_assumptions.annual_revenue_year1)
    p_opex = (
        float(planned_assumptions.opex_annual)
        if planned_assumptions.opex_annual is not None
        else round(p_rev * 0.45, 2)
    )

    # 1. Baseline original (estudo aprovado)
    base_cf = calc.build_cash_flows(planned_assumptions, horizon, p_inv)
    base_res = calc.calculate_indicators(planned_assumptions, base_cf, p_inv, horizon)
    base_sum = base_res.summary or {}
    base_vpl = round(float(base_sum.get("vpl") or 0.0), 2)
    base_tir = round(float(base_sum["tir"]), 2) if base_sum.get("tir") is not None else None
    base_dscr = round(float(base_sum["dscr_min"]), 3) if base_sum.get("dscr_min") is not None else None

    # 2. Pressupostos reavaliados com dados reais (sem mutar o estudo original)
    eff_inv = max(1.0, float(actual_capex_eac)) if actual_capex_eac and actual_capex_eac > 0 else p_inv
    eff_rev = max(1.0, float(actual_revenue_annualized)) if actual_revenue_annualized and actual_revenue_annualized > 0 else p_rev
    eff_opex = max(0.0, float(actual_opex_annualized)) if actual_opex_annualized is not None and actual_opex_annualized >= 0 else p_opex
    delay_m = max(0, min(36, int(schedule_delay_months or 0)))

    reval_dict = planned_assumptions.to_dict()
    reval_dict["annual_revenue_year1"] = str(Decimal(str(round(eff_rev, 2))))
    reval_dict["opex_annual"] = str(Decimal(str(round(eff_opex, 2))))
    reval_dict["capex_total"] = str(Decimal(str(round(eff_inv, 2))))
    if delay_m > 0:
        cur_ramp = int(planned_assumptions.year1_ramp_months or 0)
        reval_dict["year1_ramp_months"] = min(11, cur_ramp + min(6, delay_m))
        if delay_m >= 12:
            reval_dict["construction_years"] = min(5, int(planned_assumptions.construction_years or 0) + (delay_m // 12))

    reval_assump = FinancialAssumptions.from_dict(reval_dict)
    reval_cf = calc.build_cash_flows(reval_assump, horizon, eff_inv)
    reval_res = calc.calculate_indicators(reval_assump, reval_cf, eff_inv, horizon)
    reval_sum = reval_res.summary or {}
    reval_vpl = round(float(reval_sum.get("vpl") or 0.0), 2)
    reval_tir = round(float(reval_sum["tir"]), 2) if reval_sum.get("tir") is not None else None
    reval_dscr = round(float(reval_sum["dscr_min"]), 3) if reval_sum.get("dscr_min") is not None else None

    # 3. Novo Parecer VDI actualizado
    reval_vdi = evaluate_investment_decision(
        project_name=project_name,
        sector=sector,
        country=country,
        currency=currency,
        initial_investment=eff_inv,
        horizon_years=horizon,
        assumptions=reval_assump,
        summary=reval_sum,
        risk_profile=risk_profile,
        calculator=calc,
    )

    # 4. Forecast Accuracy Engine (MAPE + Causas de Desvio)
    capex_var_pct = _pct_variance(p_inv, eff_inv)
    rev_var_pct = _pct_variance(p_rev, eff_rev)
    opex_var_pct = _pct_variance(p_opex, eff_opex)
    abs_errors = [abs(x) for x in (capex_var_pct, rev_var_pct, opex_var_pct) if x is not None]
    overall_mape = round(sum(abs_errors) / len(abs_errors), 2) if abs_errors else 0.0

    deviation_drivers: list[str] = []
    if capex_var_pct is not None and capex_var_pct > 10.0:
        deviation_drivers.append(f"Estouro de CAPEX de +{capex_var_pct:.1f}% face ao orçamento aprovado.")
    if rev_var_pct is not None and rev_var_pct < -10.0:
        deviation_drivers.append(f"Sub-realização comercial de {rev_var_pct:.1f}% face à receita projectada.")
    if opex_var_pct is not None and opex_var_pct > 10.0:
        deviation_drivers.append(f"Pressão de custos operacionais (OPEX +{opex_var_pct:.1f}%).")
    if delay_m >= 3:
        deviation_drivers.append(f"Atraso de cronograma de {delay_m} meses com impacto na entrada em caixa.")

    return {
        "project_name": project_name,
        "currency": currency,
        "completion_pct": round(max(0.0, min(100.0, float(completion_pct or 0.0))), 1),
        "schedule_delay_months": delay_m,
        "planned_vs_revaluated": {
            "capex": {"planned": round(p_inv, 2), "actual_eac": round(eff_inv, 2), "variance_pct": capex_var_pct},
            "revenue_annual": {"planned": round(p_rev, 2), "actual": round(eff_rev, 2), "variance_pct": rev_var_pct},
            "opex_annual": {"planned": round(p_opex, 2), "actual": round(eff_opex, 2), "variance_pct": opex_var_pct},
            "vpl": {"planned": base_vpl, "revaluated": reval_vpl, "delta": round(reval_vpl - base_vpl, 2)},
            "tir_pct": {"planned": base_tir, "revaluated": reval_tir},
            "dscr_min": {"planned": base_dscr, "revaluated": reval_dscr},
        },
        "forecast_accuracy": {
            "overall_mape_pct": overall_mape,
            "accuracy_band": _classify_mape(overall_mape),
            "deviation_drivers": deviation_drivers,
        },
        "updated_vdi": {
            "decision": reval_vdi["decision"],
            "decision_label": reval_vdi["decision_label"],
            "viri_score": reval_vdi["viri"]["score"],
            "hard_gates": reval_vdi["hard_gates"],
        },
        "governance_note": (
            "Reavaliação contínua não destrutiva: o estudo de viabilidade original aprovado permanece intacto para auditoria."
        ),
    }
