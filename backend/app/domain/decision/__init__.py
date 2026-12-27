"""Viabiliza+ Decision Intelligence (VDI) — Motor de Avaliação Independente de Decisões de Investimento.

Princípio fundamental:
    O motor financeiro calcula (Camada A).
    O motor de decisão aplica regras documentadas e critérios eliminatórios (Camada B).
    A IA apenas explica os resultados sem alterar números nem decisões (Camada C).
"""

from app.domain.decision.alternatives_engine import (
    DEFAULT_ALTERNATIVE_TEMPLATES,
    compare_investment_alternatives,
)
from app.domain.decision.assumption_validator import (
    AssumptionStatus,
    validate_project_assumptions,
)
from app.domain.decision.bankability_readiness import compute_bankability_readiness
from app.domain.decision.calculation_lineage import build_calculation_lineage
from app.domain.decision.continuous_revaluation import run_continuous_revaluation
from app.domain.decision.portfolio_rationing import optimize_portfolio_capital_rationing
from app.domain.decision.decision_engine import (
    DECISION_ENGINE_VERSION,
    DecisionCode,
    RISK_PROFILES,
    evaluate_investment_decision,
)
from app.domain.decision.screening_engine import run_quick_investment_screening
from app.domain.decision.stress_matrix import run_standardized_stress_matrix

__all__ = [
    "AssumptionStatus",
    "DECISION_ENGINE_VERSION",
    "DEFAULT_ALTERNATIVE_TEMPLATES",
    "DecisionCode",
    "RISK_PROFILES",
    "build_calculation_lineage",
    "compare_investment_alternatives",
    "evaluate_investment_decision",
    "run_quick_investment_screening",
    "run_standardized_stress_matrix",
    "validate_project_assumptions",
]
