"""Financial Calculation Lineage (Mosaic-style) — Rastreabilidade Integral de Fórmulas e Origem.

Devolve, para cada indicador financeiro chave de um estudo de viabilidade:
- Fórmula matemática explícita (texto auditável).
- Lista fechada de inputs utilizados e respectiva origem (pressupostos, CAPEX, fluxo de caixa, benchmark).
- Norma de referência (PGC/IFRS · UNIDO COMFAR · IFC).
- Hash SHA-256 determinístico para prova de integridade em auditoria.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from app.domain.value_objects.financial_assumptions import FinancialAssumptions


def _f(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def build_calculation_lineage(
    *,
    project_name: str,
    currency: str,
    assumptions: FinancialAssumptions,
    summary: dict[str, Any],
    initial_investment: float,
    horizon_years: int,
) -> dict[str, Any]:
    """Constrói a árvore de rastreabilidade auditável dos 6 indicadores financeiros principais."""
    vpl = _f(summary.get("vpl") if summary.get("vpl") is not None else summary.get("val"))
    tir = _f(summary.get("tir"))
    dscr_min = _f(summary.get("dscr_min"))
    dscr_avg = _f(summary.get("dscr_avg"))
    payback = _f(summary.get("payback_years"))
    ebitda_margin = _f(summary.get("ebitda_margin"))
    wacc = float(assumptions.discount_rate)
    debt_ratio = float(assumptions.debt_ratio)
    interest_rate = float(assumptions.interest_rate)
    tax_rate = float(assumptions.tax_rate)
    rev1 = float(assumptions.annual_revenue_year1)
    opex1 = float(assumptions.opex_annual) if assumptions.opex_annual is not None else None

    nodes: list[dict[str, Any]] = [
        {
            "indicator_key": "vpl",
            "label": "VAL / VPL (Valor Actualizado Líquido)",
            "value": round(vpl, 2) if vpl is not None else None,
            "unit": currency,
            "formula_human": "VAL = -I_0 + SUM_{t=1..N} [ FCF_t / (1 + TMA)^t ]",
            "accounting_standard": "UNIDO COMFAR III / IFC Discounted Cash Flow",
            "inputs_used": [
                {"name": "Investimento Inicial (I_0)", "value": round(initial_investment, 2), "unit": currency, "source": "Orçamento CAPEX / Projecto"},
                {"name": "Taxa de Desconto (TMA / WACC)", "value": wacc, "unit": "%", "source": "Pressupostos Financeiros"},
                {"name": "Horizonte de Projecção (N)", "value": horizon_years, "unit": "anos", "source": "Configuração do Projecto"},
                {"name": "Método Valor Terminal", "value": assumptions.terminal_value_method, "unit": "regra", "source": "Pressupostos Financeiros"},
            ],
        },
        {
            "indicator_key": "tir",
            "label": "TIR (Taxa Interna de Rentabilidade)",
            "value": round(tir, 2) if tir is not None else None,
            "unit": "%",
            "formula_human": "Taxa r tal que SUM_{t=0..N} [ FCF_t / (1 + r)^t ] = 0 (Newton-Raphson + Bissecção)",
            "accounting_standard": "UNIDO COMFAR III / CFA Institute",
            "inputs_used": [
                {"name": "Série FCF (t=0..N)", "value": f"{horizon_years + 1} períodos", "unit": "fluxos", "source": "Motor Determinístico ViabilityCalculator"},
                {"name": "TMA de Comparação", "value": wacc, "unit": "%", "source": "Pressupostos Financeiros"},
            ],
        },
        {
            "indicator_key": "dscr_min",
            "label": "DSCR Mínimo (Cobertura do Serviço da Dívida)",
            "value": round(dscr_min, 3) if dscr_min is not None else None,
            "unit": "x",
            "formula_human": "DSCR_t = CFADS_t / (Juros_t + Amortização_t) ; DSCR_min = min_{t=1..N}(DSCR_t)",
            "accounting_standard": "Project Finance Banking Covenant (BNA / IFC)",
            "inputs_used": [
                {"name": "Rácio de Dívida", "value": debt_ratio, "unit": "% CAPEX", "source": "Estrutura de Financiamento"},
                {"name": "Taxa de Juro Nominal", "value": interest_rate, "unit": "%/ano", "source": "Estrutura de Financiamento"},
                {"name": "Sistema de Amortização", "value": assumptions.amortization_system.upper(), "unit": "tabela", "source": "Pressupostos Financeiros"},
                {"name": "DSCR Médio do Período", "value": round(dscr_avg, 3) if dscr_avg is not None else None, "unit": "x", "source": "ViabilityCalculator"},
            ],
        },
        {
            "indicator_key": "payback_years",
            "label": "Payback Simples (Prazo de Recuperação)",
            "value": round(payback, 2) if payback is not None else None,
            "unit": "anos",
            "formula_human": "Ano k-1 + |FCF_acum_{k-1}| / FCF_k onde FCF_acum_k >= 0",
            "accounting_standard": "Análise de Liquidez de Investimentos",
            "inputs_used": [
                {"name": "Investimento Inicial", "value": round(initial_investment, 2), "unit": currency, "source": "Orçamento CAPEX"},
                {"name": "Receita Ano 1", "value": round(rev1, 2), "unit": currency, "source": "Pressupostos Comerciais"},
            ],
        },
        {
            "indicator_key": "ebitda_margin",
            "label": "Margem EBITDA Operacional",
            "value": round(ebitda_margin, 2) if ebitda_margin is not None else (round(((rev1 - opex1) / rev1) * 100, 2) if opex1 is not None and rev1 > 0 else None),
            "unit": "%",
            "formula_human": "Margem EBITDA = (Receitas Operacionais - OPEX) / Receitas Operacionais × 100",
            "accounting_standard": "PGC Angola / IAS 1 IFRS",
            "inputs_used": [
                {"name": "Receita Ano 1", "value": round(rev1, 2), "unit": currency, "source": "Pressupostos Comerciais"},
                {"name": "OPEX Anual Base", "value": round(opex1, 2) if opex1 is not None else None, "unit": currency, "source": "Estrutura de Custos"},
                {"name": "Crescimento Vendas / OPEX", "value": f"{assumptions.revenue_growth_rate}% / {assumptions.opex_growth_rate}%", "unit": "%/ano", "source": "Pressupostos Financeiros"},
            ],
        },
        {
            "indicator_key": "wacc_tma",
            "label": "Taxa de Desconto (WACC / TMA) & Regime Fiscal",
            "value": wacc,
            "unit": "%",
            "formula_human": "WACC = (E/V)·Ke + (D/V)·Kd·(1 - T) ; Taxa real = (1 + TMA)/(1 + Inflação) - 1",
            "accounting_standard": "CAPM / Modigliani-Miller / Código Industrial",
            "inputs_used": [
                {"name": "Taxa de Imposto (T)", "value": tax_rate, "unit": "%", "source": "Enquadramento Fiscal"},
                {"name": "Inflação Projectada", "value": float(assumptions.inflation_rate), "unit": "%", "source": "Pressupostos Macro"},
                {"name": "Câmbio de Referência", "value": float(assumptions.exchange_rate_local_per_usd), "unit": "LCU/USD", "source": "Pressupostos Cambiais"},
            ],
        },
    ]

    canonical = json.dumps(
        {"project": project_name, "currency": currency, "horizon": horizon_years, "nodes": nodes},
        sort_keys=True,
        default=str,
    )
    audit_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    return {
        "project_name": project_name,
        "currency": currency,
        "horizon_years": horizon_years,
        "engine": "ViabilityCalculator + FinancialMath (100% determinístico)",
        "audit_sha256": audit_hash,
        "indicators": nodes,
    }
