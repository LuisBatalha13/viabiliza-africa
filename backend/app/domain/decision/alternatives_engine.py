"""Motor Determinístico de Comparação de Alternativas de Investimento (VDI — Onda 1C).

Princípios económicos (VFTA-DQ-001):
- Compara o Projecto Base contra alternativas estratégicas (Arrendar, Adquirir, Terceirizar e Não Investir)
  usando exactamente o mesmo horizonte temporal e a mesma TMA/WACC para evitar distorções.
- A opção «Não Investir» (DO_NOT_INVEST) é sempre incluída como alternativa legítima de referência
  (VAL = 0, CAPEX = 0, liquidez 100% preservada).
- Nunca classifica alternativas exclusivamente pela TIR (evita armadilha de escala); prioriza
  VPL/VAL positivo, capacidade de serviço da dívida (DSCR) e eficiência de capital.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator

DEFAULT_ALTERNATIVE_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "code": "LEASE_EXISTING",
        "label": "Arrendar Instalações Existentes",
        "description": "Reduz imobilização inicial em obra/terreno em troca de renda operacional recorrente.",
        "capex_multiplier": 0.45,
        "opex_multiplier": 1.14,
        "revenue_multiplier": 0.95,
        "implementation_months": 3,
        "ramp_months": 2,
        "risk_level": "MODERADO",
    },
    {
        "code": "ACQUIRE_OPERATING",
        "label": "Adquirir Empresa Operacional",
        "description": "Entrada imediata com carteira e operação activa, mediante prémio de aquisição.",
        "capex_multiplier": 1.15,
        "opex_multiplier": 0.98,
        "revenue_multiplier": 1.05,
        "implementation_months": 4,
        "ramp_months": 0,
        "risk_level": "MODERADO-ALTO",
    },
    {
        "code": "OUTSOURCE_PRODUCTION",
        "label": "Terceirizar Produção / Operação",
        "description": "Modelo asset-light com CAPEX reduzido e custo unitário variável mais elevado.",
        "capex_multiplier": 0.25,
        "opex_multiplier": 1.24,
        "revenue_multiplier": 0.90,
        "implementation_months": 2,
        "ramp_months": 1,
        "risk_level": "BAIXO-MODERADO",
    },
)


def _scale_dec(val: Decimal | None, mult: float) -> Decimal | None:
    if val is None:
        return None
    return (val * Decimal(str(round(mult, 6)))).quantize(Decimal("0.01"))


def _extract_vpl(summary: dict[str, Any]) -> float:
    raw = summary.get("vpl")
    if raw is None:
        raw = summary.get("val")
    if raw is None:
        raw = summary.get("npv")
    return float(raw or 0.0)


def compare_investment_alternatives(
    *,
    project_name: str,
    currency: str,
    assumptions: FinancialAssumptions,
    initial_investment: float,
    horizon_years: int = 5,
    custom_alternatives: list[dict[str, Any]] | None = None,
    min_dscr_required: float = 1.15,
    calculator: ViabilityCalculator | None = None,
) -> dict[str, Any]:
    """Recalcula deterministicamente o Projecto Base e as alternativas estratégicas sob a mesma TMA e horizonte."""
    calc = calculator or ViabilityCalculator()
    horizon = max(1, min(30, int(horizon_years or 5)))
    base_inv = max(1.0, float(initial_investment or 0.0))
    has_debt = float(assumptions.debt_ratio) > 0.0
    base_dict = assumptions.to_dict()

    # 1. Avaliar Projecto Base
    base_cf = calc.build_cash_flows(assumptions, horizon, base_inv)
    base_res = calc.calculate_indicators(assumptions, base_cf, base_inv, horizon)
    base_sum = base_res.summary or {}
    base_vpl = round(_extract_vpl(base_sum), 2)
    base_tir = round(float(base_sum["tir"]), 2) if base_sum.get("tir") is not None else None
    base_dscr = round(float(base_sum["dscr_min"]), 3) if base_sum.get("dscr_min") is not None else None
    base_pb = round(float(base_sum["payback_years"]), 2) if base_sum.get("payback_years") is not None else None
    base_dscr_ok = (not has_debt) or (base_dscr is None) or (base_dscr >= min_dscr_required)

    items: list[dict[str, Any]] = [
        {
            "code": "BASE_BUILD",
            "label": f"Projecto Base — {project_name}",
            "description": "Execução integral nas condições originais do estudo.",
            "is_base": True,
            "is_do_not_invest": False,
            "is_user_customized": False,
            "parameters": {
                "capex_multiplier": 1.0,
                "opex_multiplier": 1.0,
                "revenue_multiplier": 1.0,
                "implementation_months": max(6, int(assumptions.construction_years or 0) * 12 + 6),
                "ramp_months": int(assumptions.year1_ramp_months or 0),
            },
            "capital_required": round(base_inv, 2),
            "liquidity_preserved": 0.0,
            "val": base_vpl,
            "tir_pct": base_tir,
            "dscr_min": base_dscr,
            "payback_years": base_pb,
            "profitability_index": round(1.0 + (base_vpl / base_inv), 3),
            "risk_level": "MODERADO-ALTO" if has_debt else "MODERADO",
            "economically_viable": (base_vpl > 0.0) and base_dscr_ok,
        }
    ]

    # 2. Alternativas configuradas (ou templates explícitos editáveis)
    specs = custom_alternatives if custom_alternatives else list(DEFAULT_ALTERNATIVE_TEMPLATES)
    is_custom = bool(custom_alternatives)

    for idx, raw in enumerate(specs[:6]):
        code = str(raw.get("code") or f"ALT_{idx + 1}").strip().upper()[:40]
        if code in ("BASE_BUILD", "DO_NOT_INVEST"):
            continue
        capex_m = max(0.05, min(3.0, float(raw.get("capex_multiplier", 1.0))))
        opex_m = max(0.20, min(3.0, float(raw.get("opex_multiplier", 1.0))))
        rev_m = max(0.20, min(3.0, float(raw.get("revenue_multiplier", 1.0))))
        impl_m = max(0, min(60, int(raw.get("implementation_months", 3))))
        ramp_m = max(0, min(11, int(raw.get("ramp_months", assumptions.year1_ramp_months or 0))))

        alt_d = dict(base_dict)
        alt_d["annual_revenue_year1"] = str(_scale_dec(assumptions.annual_revenue_year1, rev_m))
        if assumptions.opex_annual is not None:
            alt_d["opex_annual"] = str(_scale_dec(assumptions.opex_annual, opex_m))
        if assumptions.capex_total is not None:
            alt_d["capex_total"] = str(_scale_dec(assumptions.capex_total, capex_m))
        alt_d["year1_ramp_months"] = ramp_m

        alt_inv = round(base_inv * capex_m, 2)
        alt_assump = FinancialAssumptions.from_dict(alt_d)
        alt_cf = calc.build_cash_flows(alt_assump, horizon, alt_inv)
        alt_res = calc.calculate_indicators(alt_assump, alt_cf, alt_inv, horizon)
        alt_sum = alt_res.summary or {}

        alt_vpl = round(_extract_vpl(alt_sum), 2)
        alt_tir = round(float(alt_sum["tir"]), 2) if alt_sum.get("tir") is not None else None
        alt_dscr = round(float(alt_sum["dscr_min"]), 3) if alt_sum.get("dscr_min") is not None else None
        alt_pb = round(float(alt_sum["payback_years"]), 2) if alt_sum.get("payback_years") is not None else None
        alt_dscr_ok = (not has_debt) or (alt_dscr is None) or (alt_dscr >= min_dscr_required)

        items.append(
            {
                "code": code,
                "label": str(raw.get("label") or code)[:120],
                "description": str(raw.get("description") or "")[:240],
                "is_base": False,
                "is_do_not_invest": False,
                "is_user_customized": is_custom,
                "parameters": {
                    "capex_multiplier": round(capex_m, 3),
                    "opex_multiplier": round(opex_m, 3),
                    "revenue_multiplier": round(rev_m, 3),
                    "implementation_months": impl_m,
                    "ramp_months": ramp_m,
                },
                "capital_required": alt_inv,
                "liquidity_preserved": round(max(0.0, base_inv - alt_inv), 2),
                "val": alt_vpl,
                "tir_pct": alt_tir,
                "dscr_min": alt_dscr,
                "payback_years": alt_pb,
                "profitability_index": round(1.0 + (alt_vpl / max(1.0, alt_inv)), 3),
                "risk_level": str(raw.get("risk_level") or "MODERADO").upper()[:30],
                "economically_viable": (alt_vpl > 0.0) and alt_dscr_ok,
            }
        )

    # 3. Opção Legítima: Não Investir (DO_NOT_INVEST)
    items.append(
        {
            "code": "DO_NOT_INVEST",
            "label": "Não Investir Neste Momento",
            "description": "Preserva 100% da liquidez e evita destruição de capital ou exposição a risco desfavorável.",
            "is_base": False,
            "is_do_not_invest": True,
            "is_user_customized": False,
            "parameters": {
                "capex_multiplier": 0.0,
                "opex_multiplier": 0.0,
                "revenue_multiplier": 0.0,
                "implementation_months": 0,
                "ramp_months": 0,
            },
            "capital_required": 0.0,
            "liquidity_preserved": round(base_inv, 2),
            "val": 0.0,
            "tir_pct": None,
            "dscr_min": None,
            "payback_years": 0.0,
            "profitability_index": 1.0,
            "risk_level": "MÍNIMO",
            "economically_viable": True,
        }
    )

    # 4. Selecção da alternativa superior (prioriza VAL > 0 + DSCR viável; nunca apenas TIR!)
    viable_investments = [it for it in items if not it["is_do_not_invest"] and it["economically_viable"]]
    if viable_investments:
        # Critério económico principal: maior VAL/VPL (criação absoluta de valor sob a mesma TMA e horizonte)
        recommended = max(viable_investments, key=lambda it: (it["val"], it["profitability_index"]))
        rationale = (
            f"«{recommended['label']}» maximiza a criação líquida de valor (VAL = {recommended['val']:,.2f} {currency}, "
            f"Índice de Rentabilidade = {recommended['profitability_index']:.2f}x) mantendo consistência de horizonte ({horizon} anos) e TMA ({float(assumptions.discount_rate):.2f}%)."
        )
    else:
        recommended = next(it for it in items if it["is_do_not_invest"])
        rationale = (
            "Nenhuma alternativa de investimento apresenta VAL positivo com capacidade de serviço da dívida sustentável; "
            "a opção «Não Investir Neste Momento» é economicamente superior por preservar 100% da liquidez."
        )

    return {
        "project_name": project_name,
        "currency": currency,
        "horizon_years": horizon,
        "discount_rate_pct": round(float(assumptions.discount_rate), 2),
        "min_dscr_required": min_dscr_required if has_debt else None,
        "recommended_code": recommended["code"],
        "recommended_label": recommended["label"],
        "selection_rationale": rationale,
        "using_default_templates": not is_custom,
        "methodology_note": (
            "Todas as alternativas foram avaliadas sob o mesmo horizonte e TMA/WACC, classificadas por criação de valor (VAL) "
            "e sustentabilidade de dívida (DSCR), evitando o viés de ordenação exclusiva pela TIR."
        ),
        "alternatives": items,
    }
