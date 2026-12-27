"""Investment Screening Rápido em 2 Minutos (World Bank PSAT-style — Nível 1).

Permite a empreendedores, PMEs e consultores testar uma ideia de investimento com apenas
6 inputs essenciais em < 150 ms, emitindo:
- Decisão preliminar independente (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO)
- Indicadores determinísticos (VAL/VPL, TIR, DSCR mínimo, Payback, Margem EBITDA)
- Alertas de pressupostos irrealistas (Assumption Validator)
- Recomendação clara de próximo passo (Avançar para Pré-Viabilidade vs. Reformular)
- Payload pronto para conversão 1-clique em Estudo Completo.
"""

from __future__ import annotations

from typing import Any

from app.domain.decision.decision_engine import DecisionCode, evaluate_investment_decision
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


def run_quick_investment_screening(payload: dict[str, Any]) -> dict[str, Any]:
    """Executa triagem preliminar de investimento (Nível 1 PSAT) 100% determinística."""
    project_name = str(payload.get("project_name") or "Projecto em Triagem").strip()[:160]
    sector = str(payload.get("sector") or "industry").strip().lower()
    country = str(payload.get("country") or "AO").strip().upper()[:2]
    currency = str(payload.get("currency") or "USD").strip().upper()[:5]

    try:
        initial_investment = float(payload.get("initial_investment") or 0)
        annual_revenue_year1 = float(payload.get("annual_revenue_year1") or 0)
        annual_opex_year1 = float(payload.get("annual_opex_year1") or 0)
        debt_ratio = max(0.0, min(95.0, float(payload.get("debt_ratio", 40.0))))
        discount_rate = max(1.0, min(60.0, float(payload.get("discount_rate", 14.0))))
        interest_rate = max(0.0, min(60.0, float(payload.get("interest_rate", 15.0))))
        revenue_growth_rate = max(-30.0, min(100.0, float(payload.get("revenue_growth_rate", 8.0))))
        horizon_years = max(3, min(15, int(payload.get("horizon_years", 5))))
    except (TypeError, ValueError) as exc:
        raise ValidationError("Parâmetros numéricos inválidos na triagem rápida.") from exc

    if initial_investment <= 0:
        raise ValidationError("O investimento inicial (CAPEX) deve ser superior a zero.")
    if annual_revenue_year1 <= 0:
        raise ValidationError("A receita anual estimada (Ano 1) deve ser superior a zero.")
    if annual_opex_year1 < 0:
        raise ValidationError("Os custos operacionais anuais (OPEX) não podem ser negativos.")

    assump_dict = {
        "annual_revenue_year1": str(round(annual_revenue_year1, 2)),
        "opex_annual": str(round(annual_opex_year1, 2)),
        "capex_total": str(round(initial_investment, 2)),
        "revenue_growth_rate": str(round(revenue_growth_rate, 2)),
        "opex_growth_rate": "5",
        "tax_rate": "25",
        "inflation_rate": "8",
        "discount_rate": str(round(discount_rate, 2)),
        "debt_ratio": str(round(debt_ratio, 2)),
        "interest_rate": str(round(interest_rate, 2)),
        "year1_ramp_months": 3,
        "sector": sector,
        "country": country,
    }
    assumptions = FinancialAssumptions.from_dict(assump_dict)
    calc = ViabilityCalculator()
    cf = calc.build_cash_flows(assumptions, horizon_years, initial_investment)
    res = calc.calculate_indicators(assumptions, cf, initial_investment, horizon_years)
    summary = res.summary or {}

    vdi = evaluate_investment_decision(
        project_name=project_name,
        sector=sector,
        country=country,
        currency=currency,
        initial_investment=initial_investment,
        horizon_years=horizon_years,
        assumptions=assumptions,
        summary=summary,
        risk_profile=str(payload.get("risk_profile") or "dfi_balanced"),
        calculator=calc,
    )

    decision = vdi["decision"]
    if decision == DecisionCode.GO.value:
        next_stage = "Avançar imediatamente para Estudo Completo de Viabilidade e Dossiê Bancável."
    elif decision == DecisionCode.CONDITIONAL_GO.value:
        next_stage = "Avançar para Pré-Viabilidade focando na validação documental dos pressupostos e licenças."
    elif decision == DecisionCode.REDESIGN.value:
        next_stage = "Reformular estrutura de CAPEX, margem operacional ou dívida antes de investir em estudo completo."
    elif decision == DecisionCode.DEFER.value:
        next_stage = "Adiar decisão e rever os pressupostos classificados como inconsistentes."
    else:
        next_stage = "Não avançar nas condições actuais; avaliar alternativas (arrendar, terceirizar ou não investir)."

    ebitda_margin_pct = round(((annual_revenue_year1 - annual_opex_year1) / annual_revenue_year1) * 100.0, 2)
    red_flags = [g["detail"] for g in vdi["hard_gates"]]
    for row in vdi["assumptions_validation"]["matrix"]:
        if row["status"] == "INCONSISTENT":
            red_flags.append(f"Pressuposto inconsistente ({row['label']}): {row['check_summary']}")

    return {
        "screening_level": "LEVEL_1_SCREENING",
        "project_name": project_name,
        "sector": sector,
        "country": country,
        "currency": currency,
        "horizon_years": horizon_years,
        "preliminary_decision": decision,
        "decision_label": vdi["decision_label"],
        "viri_score": vdi["viri"]["score"],
        "viri_band": vdi["viri"]["band"],
        "resilience_score": vdi["stress_tests"]["resilience_score_0_100"],
        "assumption_quality_score": vdi["assumptions_validation"]["quality_score_0_100"],
        "key_metrics": {
            "vpl": round(float(summary.get("vpl") or 0.0), 2),
            "tir_pct": round(float(summary["tir"]), 2) if summary.get("tir") is not None else None,
            "dscr_min": round(float(summary["dscr_min"]), 3) if summary.get("dscr_min") is not None else None,
            "payback_years": round(float(summary["payback_years"]), 2) if summary.get("payback_years") is not None else None,
            "ebitda_margin_pct": ebitda_margin_pct,
        },
        "red_flags": red_flags,
        "next_stage_recommendation": next_stage,
        "disclaimer": (
            "Triagem preliminar Nível 1 (2 minutos). Não substitui um estudo completo de viabilidade, "
            "auditoria contabilística nem avaliação bancária."
        ),
        "prefill_project_payload": {
            "name": project_name,
            "sector": sector,
            "country": country,
            "currency": currency,
            "investment_amount": initial_investment,
            "project_horizon_years": horizon_years,
        },
    }
