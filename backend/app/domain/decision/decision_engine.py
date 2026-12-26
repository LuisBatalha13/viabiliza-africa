"""Motor de Decisão Independente do Viabiliza+ Decision Intelligence (VDI).

Implementa:
- 5 decisões explícitas: GO, CONDITIONAL_GO, REDESIGN, DEFER, NO_GO.
- Critérios eliminatórios (hard-gates) legais, contabilísticos e financeiros.
- VIRI (Viabiliza Investment Robustness Index — Experimental v1.0, 0–100).
- Estrutura completa do Parecer Independente de Investimento (10 secções).

Regra de Governação:
    Um índice VIRI elevado NUNCA anula um critério eliminatório legal ou financeiro.
    O parecer automatizado é explicitamente distinguido de uma avaliação profissional independente.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from app.domain.decision.assumption_validator import AssumptionStatus, validate_project_assumptions
from app.domain.decision.stress_matrix import run_standardized_stress_matrix
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator

DECISION_ENGINE_VERSION = "VDI-1.0.0-deterministic"


class DecisionCode(str, Enum):
    GO = "GO"
    CONDITIONAL_GO = "CONDITIONAL_GO"
    REDESIGN = "REDESIGN"
    DEFER = "DEFER"
    NO_GO = "NO_GO"


_DECISION_LABELS_PT: dict[DecisionCode, str] = {
    DecisionCode.GO: "Prosseguir com o investimento",
    DecisionCode.CONDITIONAL_GO: "Prosseguir apenas mediante cumprimento das condições vinculativas",
    DecisionCode.REDESIGN: "Reformular estrutura financeira, comercial ou operacional do projecto",
    DecisionCode.DEFER: "Adiar decisão até regularização de evidências ou licenciamento obrigatório",
    DecisionCode.NO_GO: "Não executar o investimento nas condições analisadas",
}

RISK_PROFILES: dict[str, dict[str, float]] = {
    "bank_conservative": {
        "min_dscr": 1.25,
        "hurdle_spread_pct": 2.0,
        "min_resilience_for_go": 75.0,
        "min_assumption_quality_for_go": 70.0,
    },
    "dfi_balanced": {
        "min_dscr": 1.15,
        "hurdle_spread_pct": 0.0,
        "min_resilience_for_go": 60.0,
        "min_assumption_quality_for_go": 60.0,
    },
    "private_equity": {
        "min_dscr": 1.10,
        "hurdle_spread_pct": 0.0,
        "min_resilience_for_go": 50.0,
        "min_assumption_quality_for_go": 55.0,
    },
}

# Pesos explícitos do VIRI v1.0 (Experimental — não calibrado econometricamente ainda)
VIRI_WEIGHTS: dict[str, float] = {
    "financial_profitability": 0.25,
    "adverse_resilience": 0.25,
    "assumption_quality": 0.20,
    "financing_capacity": 0.15,
    "operational_execution": 0.15,
}


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return round(max(lo, min(hi, float(val))), 2)


def _score_profitability(val_vpl: float, tir: float | None, hurdle_rate: float, initial_investment: float) -> float:
    if initial_investment <= 0:
        return 0.0
    npv_ratio = val_vpl / initial_investment
    if val_vpl <= 0:
        # VAL negativo: pontuação severamente penalizada (0..30)
        return _clamp(30.0 + npv_ratio * 100.0, 0.0, 30.0)
    base = 55.0 + min(30.0, npv_ratio * 75.0)
    if tir is not None:
        spread = tir - hurdle_rate
        if spread >= 8.0:
            base += 15.0
        elif spread >= 3.0:
            base += 10.0
        elif spread >= 0.0:
            base += 5.0
        else:
            base -= 15.0
    return _clamp(base)


def _score_financing(debt_ratio: float, dscr_min: float | None, min_dscr_req: float, financing_secured: bool) -> float:
    if debt_ratio <= 0.0:
        score = 85.0
    elif dscr_min is None:
        score = 45.0
    elif dscr_min < 1.0:
        score = _clamp(dscr_min * 35.0, 0.0, 35.0)
    elif dscr_min < min_dscr_req:
        score = 50.0 + ((dscr_min - 1.0) / max(0.05, min_dscr_req - 1.0)) * 20.0
    else:
        score = 75.0 + min(25.0, (dscr_min - min_dscr_req) * 35.0)

    if debt_ratio > 80.0:
        score -= 15.0
    if not financing_secured and debt_ratio > 0.0:
        score -= 15.0
    return _clamp(score)


def _score_execution(
    regulatory: dict[str, Any],
    assumptions_dict: dict[str, Any],
    reconciliation_ok: bool,
) -> float:
    score = 80.0
    if regulatory.get("activity_prohibited"):
        return 0.0
    lic_status = str(regulatory.get("mandatory_license_status") or "not_assessed").lower()
    if lic_status == "refused":
        return 5.0
    if lic_status == "pending":
        score -= 20.0
    elif lic_status == "not_assessed":
        score -= 10.0
    elif lic_status == "approved":
        score += 10.0

    if not reconciliation_ok:
        score -= 35.0

    fx_debt = float(assumptions_dict.get("fx_debt_share_pct") or 0.0)
    fx_rev = float(assumptions_dict.get("fx_revenue_share_pct") or 0.0)
    if fx_debt >= 40.0 and fx_rev < 15.0:
        score -= 15.0

    return _clamp(score)


def evaluate_investment_decision(
    *,
    project_name: str,
    sector: str,
    country: str,
    currency: str,
    initial_investment: float,
    horizon_years: int,
    assumptions: FinancialAssumptions,
    summary: dict[str, Any],
    regulatory_flags: dict[str, Any] | None = None,
    assumption_evidences: list[dict[str, Any]] | None = None,
    reconciliation_ok: bool = True,
    risk_profile: str = "dfi_balanced",
    market_fx_reference: float | None = None,
    analyst_name: str | None = None,
    calculator: ViabilityCalculator | None = None,
) -> dict[str, Any]:
    """Avalia independentemente um projecto de investimento e emite Parecer Estruturado VDI."""
    profile_key = risk_profile if risk_profile in RISK_PROFILES else "dfi_balanced"
    profile = RISK_PROFILES[profile_key]
    reg = dict(regulatory_flags or {})
    assump_dict = assumptions.to_dict()

    raw_vpl = summary.get("vpl")
    if raw_vpl is None:
        raw_vpl = summary.get("val")
    if raw_vpl is None:
        raw_vpl = summary.get("npv")
    val_vpl = float(raw_vpl or 0.0)
    tir = float(summary["tir"]) if summary.get("tir") is not None else None
    dscr_min = float(summary["dscr_min"]) if summary.get("dscr_min") is not None else None
    payback = float(summary["payback_years"]) if summary.get("payback_years") is not None else None
    discount_rate = float(assumptions.discount_rate)
    hurdle_rate = round(discount_rate + profile["hurdle_spread_pct"], 2)
    debt_ratio = float(assumptions.debt_ratio)
    has_debt = debt_ratio > 0.0

    # 1. Validação de pressupostos
    assumption_audit = validate_project_assumptions(
        assump_dict,
        sector=sector,
        country=country,
        evidences=assumption_evidences,
        market_fx_reference=market_fx_reference,
    )

    # 2. Matriz padronizada de testes de resistência (6 cenários)
    stress_audit = run_standardized_stress_matrix(
        assumptions,
        initial_investment=initial_investment,
        horizon_years=horizon_years,
        calculator=calculator,
    )

    # Sincronia SSoT: se o summary histórico guardado na BD estiver incompleto (ex.: sem 'tir' ou 'dscr_min'),
    # utiliza os valores recalculados deterministicamente do cenário BASE para consistência absoluta.
    base_sc = next((s for s in stress_audit["scenarios"] if s["code"] == "BASE"), None)
    if base_sc:
        if summary.get("vpl") is None and summary.get("val") is None and summary.get("npv") is None:
            val_vpl = float(base_sc["val"])
        if tir is None and base_sc.get("tir_pct") is not None:
            tir = float(base_sc["tir_pct"])
        if dscr_min is None and base_sc.get("dscr_min") is not None:
            dscr_min = float(base_sc["dscr_min"])
        if payback is None and base_sc.get("payback_years") is not None:
            payback = float(base_sc["payback_years"])

    # 3. Critérios Eliminatórios (Hard-Gates)
    hard_gates: list[dict[str, Any]] = []
    conditions_for_approval: list[str] = []
    redesign_actions: list[str] = []

    def _gate(code: str, severity: str, consequence: DecisionCode, detail: str) -> None:
        hard_gates.append(
            {
                "code": code,
                "severity": severity,  # blocker | conditional
                "consequence": consequence.value,
                "detail": detail,
            }
        )

    if bool(reg.get("activity_prohibited")):
        _gate(
            "PROHIBITED_ACTIVITY",
            "blocker",
            DecisionCode.NO_GO,
            "Actividade legalmente proibida na jurisdição de destino.",
        )

    lic_status = str(reg.get("mandatory_license_status") or "not_assessed").lower()
    if lic_status == "refused":
        _gate(
            "ESSENTIAL_LICENSE_REFUSED",
            "blocker",
            DecisionCode.NO_GO,
            "Licença essencial (ambiental, sectorial ou operacional) recusada definitivamente.",
        )
    elif lic_status == "pending":
        _gate(
            "ESSENTIAL_LICENSE_PENDING",
            "conditional",
            DecisionCode.CONDITIONAL_GO,
            "Licença obrigatória ainda pendente — sem autorização de execução definitiva.",
        )
        conditions_for_approval.append("Obter emissão formal da licença obrigatória pendente antes do desembolso.")

    if not reconciliation_ok:
        _gate(
            "SEVERE_ACCOUNTING_INCONSISTENCY",
            "blocker",
            DecisionCode.DEFER,
            "Inconsistências contabilísticas/financeiras detectadas na reconciliação do modelo.",
        )
        conditions_for_approval.append("Corrigir o fecho contabilístico (Balanço/Fluxos de Caixa) e reexecutar a análise.")

    if initial_investment <= 0 or float(assumptions.annual_revenue_year1) <= 0:
        _gate(
            "INSUFFICIENT_ESSENTIAL_DATA",
            "blocker",
            DecisionCode.DEFER,
            "Dados essenciais insuficientes (investimento inicial ou receita do Ano 1 nulos).",
        )

    financing_secured = bool(reg.get("financing_secured", True))
    if has_debt and not financing_secured:
        _gate(
            "FINANCING_UNSECURED",
            "conditional",
            DecisionCode.CONDITIONAL_GO,
            f"Financiamento de terceiros ({debt_ratio:.0f}% do CAPEX) ainda não assegurado contratualmente.",
        )
        conditions_for_approval.append("Apresentar carta de aprovação bancária (term-sheet vinculativo) para a dívida projectada.")

    # Critérios financeiros eliminatórios
    if val_vpl < 0.0:
        severe_neg = (val_vpl < -0.15 * max(1.0, initial_investment)) or (tir is None) or (tir < hurdle_rate - 3.0)
        _gate(
            "NEGATIVE_NPV",
            "blocker",
            DecisionCode.NO_GO if severe_neg else DecisionCode.REDESIGN,
            f"VAL negativo ({val_vpl:,.2f} {currency}): o projecto destrói valor económico à TMA de {hurdle_rate:.2f}%.",
        )
        redesign_actions.append("Reduzir CAPEX inicial, melhorar margem operacional ou renegociar custo de capital.")

    if tir is None or tir < hurdle_rate:
        tir_txt = f"{tir:.2f}%" if tir is not None else "Indefinida/Negativa"
        _gate(
            "BELOW_HURDLE_IRR",
            "blocker",
            DecisionCode.NO_GO if val_vpl < 0 else DecisionCode.REDESIGN,
            f"TIR ({tir_txt}) inferior à taxa mínima exigida ({hurdle_rate:.2f}%).",
        )
        redesign_actions.append(f"Reestruturar o modelo até superar a taxa mínima de atractividade de {hurdle_rate:.2f}%.")

    if has_debt and dscr_min is not None and dscr_min < 1.0:
        _gate(
            "DSCR_INSUFFICIENT",
            "blocker",
            DecisionCode.NO_GO if val_vpl < 0 else DecisionCode.REDESIGN,
            f"Incapacidade de serviço da dívida: DSCR mínimo projectado de {dscr_min:.2f}x (< 1,00x).",
        )
        redesign_actions.append(
            f"Reduzir rácio de dívida ({debt_ratio:.0f}%), alargar prazo/carência ou reforçar capital próprio até DSCR >= {profile['min_dscr']:.2f}x."
        )
    elif has_debt and dscr_min is not None and dscr_min < profile["min_dscr"]:
        _gate(
            "DSCR_BELOW_PROFILE_THRESHOLD",
            "conditional",
            DecisionCode.CONDITIONAL_GO,
            f"DSCR mínimo de {dscr_min:.2f}x abaixo do limiar prudencial ({profile['min_dscr']:.2f}x para {profile_key}).",
        )
        conditions_for_approval.append(f"Constituir conta reserva de serviço da dívida (DSRA) ou ajustar prazos para DSCR >= {profile['min_dscr']:.2f}x.")

    # Qualidade de pressupostos
    incons_count = int(assumption_audit["counts"].get(AssumptionStatus.INCONSISTENT.value, 0))
    unver_count = int(assumption_audit["counts"].get(AssumptionStatus.UNVERIFIED.value, 0))
    if incons_count >= 2:
        _gate(
            "INCONSISTENT_ASSUMPTIONS",
            "blocker",
            DecisionCode.DEFER,
            f"{incons_count} pressupostos críticos classificados como INCONSISTENTES com limites técnicos/macro.",
        )
        conditions_for_approval.append("Rever todos os pressupostos inconsistentes e anexar evidências verificáveis.")
    elif incons_count == 1 or assumption_audit["quality_score_0_100"] < profile["min_assumption_quality_for_go"]:
        _gate(
            "ASSUMPTIONS_REQUIRE_EVIDENCE",
            "conditional",
            DecisionCode.CONDITIONAL_GO,
            f"Qualidade dos pressupostos ({assumption_audit['quality_score_0_100']:.1f}/100; {unver_count} não verificados) requer validação documental.",
        )
        conditions_for_approval.append("Validar pressupostos críticos (procura, preços e margens) com fontes de mercado ou contratos.")

    # Resistência a stress
    if stress_audit["resilience_score_0_100"] < profile["min_resilience_for_go"] and val_vpl > 0:
        _gate(
            "LOW_STRESS_RESILIENCE",
            "conditional",
            DecisionCode.CONDITIONAL_GO,
            f"Resistência a cenários adversos reduzida ({stress_audit['resilience_score_0_100']:.1f}/100; vulnerável em: {', '.join(stress_audit['breaking_scenarios'])}).",
        )
        conditions_for_approval.append(
            f"Implementar mitigação explícita (hedge cambial, contratos de preço ou reserva de liquidez) para os choques: {', '.join(stress_audit['breaking_scenarios'])}."
        )

    # 4. Resolução Determinística da Decisão Final (hierarquia estrita)
    gate_consequences = {DecisionCode(g["consequence"]) for g in hard_gates}
    if DecisionCode.NO_GO in gate_consequences:
        decision = DecisionCode.NO_GO
    elif DecisionCode.DEFER in gate_consequences:
        decision = DecisionCode.DEFER
    elif DecisionCode.REDESIGN in gate_consequences:
        decision = DecisionCode.REDESIGN
    elif DecisionCode.CONDITIONAL_GO in gate_consequences:
        decision = DecisionCode.CONDITIONAL_GO
    else:
        decision = DecisionCode.GO

    # 5. Cálculo do VIRI (Experimental v1.0)
    dim_scores = {
        "financial_profitability": _score_profitability(val_vpl, tir, hurdle_rate, initial_investment),
        "adverse_resilience": stress_audit["resilience_score_0_100"],
        "assumption_quality": assumption_audit["quality_score_0_100"],
        "financing_capacity": _score_financing(debt_ratio, dscr_min, profile["min_dscr"], financing_secured),
        "operational_execution": _score_execution(reg, assump_dict, reconciliation_ok),
    }
    viri_total = round(sum(VIRI_WEIGHTS[k] * dim_scores[k] for k in VIRI_WEIGHTS), 2)
    if viri_total >= 80.0:
        viri_band = "Robustez Elevada (Escala Experimental)"
    elif viri_total >= 65.0:
        viri_band = "Robustez Moderada (Escala Experimental)"
    elif viri_total >= 45.0:
        viri_band = "Robustez Frágil (Escala Experimental)"
    else:
        viri_band = "Robustez Crítica / Insuficiente (Escala Experimental)"

    # Grau de confiança da avaliação = função da suficiência e verificação dos dados (NÃO certeza de sucesso)
    data_confidence_score = round(
        0.75 * assumption_audit["quality_score_0_100"] + (25.0 if reconciliation_ok else 0.0),
        1,
    )
    if data_confidence_score >= 80.0:
        confidence_level = "ALTA"
    elif data_confidence_score >= 55.0:
        confidence_level = "MODERADA"
    else:
        confidence_level = "BAIXA"

    # Principais riscos sintetizados
    key_risks = [g["detail"] for g in hard_gates]
    if stress_audit["breaking_scenarios"]:
        key_risks.append(
            f"Sensibilidade adversa confirmada em {len(stress_audit['breaking_scenarios'])}/{stress_audit['adverse_scenarios_tested']} cenários de stress ({', '.join(stress_audit['breaking_scenarios'])})."
        )

    # 6. Parecer Independente Estruturado (10 secções oficiais)
    now_iso = datetime.now(timezone.utc).isoformat()
    independent_opinion = {
        "opinion_type": "AUTOMATED_DECISION_ENGINE",
        "disclaimer": (
            "Parecer técnico automatizado baseado em regras determinísticas documentadas. "
            "Não substitui uma avaliação profissional independente, auditoria legal ou decisão de comité de crédito."
        ),
        "1_recommended_decision": {
            "code": decision.value,
            "label": _DECISION_LABELS_PT[decision],
            "risk_profile": profile_key,
            "hard_gate_override_applied": any(g["severity"] == "blocker" for g in hard_gates),
        },
        "2_financial_rationale": {
            "val": round(val_vpl, 2),
            "currency": currency,
            "tir_pct": round(tir, 2) if tir is not None else None,
            "hurdle_rate_pct": hurdle_rate,
            "dscr_min": round(dscr_min, 3) if dscr_min is not None else None,
            "dscr_required_min": profile["min_dscr"] if has_debt else None,
            "payback_years": round(payback, 2) if payback is not None else None,
            "debt_ratio_pct": round(debt_ratio, 2),
        },
        "3_technical_and_execution_rationale": {
            "project_mode": assump_dict.get("project_mode", "greenfield"),
            "horizon_years": horizon_years,
            "mandatory_license_status": lic_status,
            "reconciliation_ok": reconciliation_ok,
        },
        "4_evidence_quality": assumption_audit,
        "5_key_risks": key_risks,
        "6_conditions_for_approval": conditions_for_approval,
        "redesign_recommendations": redesign_actions,
        "7_alternatives_analyzed": [],  # preenchido pela Onda 1C (Alternatives Workbench)
        "8_assessment_confidence": {
            "level": confidence_level,
            "score_0_100": data_confidence_score,
            "note": "Reflecte a qualidade e suficiência das evidências fornecidas, não a probabilidade de sucesso comercial.",
        },
        "9_accountability": {
            "analyst_name": analyst_name or "Sistema Automatizado Viabiliza+ Decision Intelligence",
            "model_version": DECISION_ENGINE_VERSION,
            "evaluated_at": now_iso,
        },
        "10_limitations": [
            "Pesos do índice VIRI (v1.0 Experimental) ainda não possuem calibração econométrica longitudinal.",
            "Restrições jurídicas, ambientais e fundiárias dependem de verificação documental externa.",
            *(
                [f"Existem {unver_count} pressuposto(s) ainda sem evidência documental verificada."]
                if unver_count > 0
                else []
            ),
        ],
    }

    return {
        "project_name": project_name,
        "decision": decision.value,
        "decision_label": _DECISION_LABELS_PT[decision],
        "risk_profile": profile_key,
        "hard_gates": hard_gates,
        "viri": {
            "score": viri_total,
            "scale_max": 100.0,
            "band": viri_band,
            "experimental": True,
            "disclaimer": "Índice experimental v1.0; um VIRI elevado nunca anula critérios eliminatórios.",
            "weights": VIRI_WEIGHTS,
            "dimensions": dim_scores,
        },
        "assumptions_validation": assumption_audit,
        "stress_tests": stress_audit,
        "independent_opinion": independent_opinion,
        "model_version": DECISION_ENGINE_VERSION,
        "evaluated_at": now_iso,
    }
