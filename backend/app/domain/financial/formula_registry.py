"""Viabiliza Financial Formula Registry executável (VFTA-FIN-001 / Sprint 04)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FormulaStatus = Literal[
    "Draft",
    "Under Review",
    "Validated",
    "Approved",
    "Deprecated",
    "Suspended",
]


@dataclass(frozen=True)
class FormulaSpec:
    formula_id: str
    name: str
    module: str
    version: str
    rate_type: str
    tolerance_abs: float | None
    tolerance_rel: float | None
    validation_status: FormulaStatus
    reference_tests: tuple[str, ...]
    approval_date: str | None = None


FINANCIAL_FORMULA_REGISTRY: dict[str, FormulaSpec] = {
    "VFTA-FIN-NPV-001": FormulaSpec(
        formula_id="VFTA-FIN-NPV-001",
        name="Net Present Value (VAL/VPL)",
        module="app.infrastructure.financial.financial_math.npv",
        version="2.0.0",
        rate_type="nominal_or_real_consistent",
        tolerance_abs=1e-4,
        tolerance_rel=1e-6,
        validation_status="Validated",
        reference_tests=("VFTA-NPV-001", "VFTA-NPV-002", "VFTA-NPV-003"),
    ),
    "VFTA-FIN-IRR-001": FormulaSpec(
        formula_id="VFTA-FIN-IRR-001",
        name="Internal Rate of Return (TIR)",
        module="app.infrastructure.financial.financial_math.irr",
        version="2.0.0",
        rate_type="annual_decimal",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-IRR-001", "VFTA-IRR-002", "VFTA-IRR-003", "VFTA-IRR-004"),
    ),
    "VFTA-FIN-MIRR-001": FormulaSpec(
        formula_id="VFTA-FIN-MIRR-001",
        name="Modified Internal Rate of Return (MTIR)",
        module="app.infrastructure.financial.financial_math.mirr",
        version="1.0.0",
        rate_type="annual_decimal",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-MIRR-001",),
    ),
    "VFTA-FIN-PB-001": FormulaSpec(
        formula_id="VFTA-FIN-PB-001",
        name="Simple & Discounted Payback",
        module="app.infrastructure.financial.financial_math.payback_period",
        version="2.0.0",
        rate_type="years",
        tolerance_abs=1e-4,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-PB-001", "VFTA-PB-002", "VFTA-DPB-001"),
    ),
    "VFTA-FIN-WACC-001": FormulaSpec(
        formula_id="VFTA-FIN-WACC-001",
        name="WACC / CAPM (Currency-Consistent SSoT)",
        module="app.domain.catalog.country_packs.compute_capm_wacc",
        version="1.0.0",
        rate_type="annual_decimal",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-WACC-001", "VFTA-WACC-002", "VFTA-WACC-003"),
    ),
    "VFTA-FIN-WACC-002": FormulaSpec(
        formula_id="VFTA-FIN-WACC-002",
        name="WACC / CAPM (IPO Engine Delegated)",
        module="app.infrastructure.financial.ipo_valuation_engine._compute_wacc_capm",
        version="2.0.0",
        rate_type="annual_decimal",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-WACC-001", "VFTA-WACC-002"),
    ),
    "VFTA-FIN-NAV-001": FormulaSpec(
        formula_id="VFTA-FIN-NAV-001",
        name="Net Asset Value (NAV)",
        module="app.infrastructure.financial.ipo_valuation_engine",
        version="2.0.0",
        rate_type="stock_currency",
        tolerance_abs=0.01,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-NAV-001", "VFTA-NAV-002"),
    ),
    "VFTA-FIN-BT-001": FormulaSpec(
        formula_id="VFTA-FIN-BT-001",
        name="Portfolio Backtest Volatility & VaR",
        module="app.domain.financial.portfolio_optimizer",
        version="2.0.0",
        rate_type="annualized_statistical",
        tolerance_abs=0.005,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-BT-001",),
    ),
    "VFTA-FIN-EVM-001": FormulaSpec(
        formula_id="VFTA-FIN-EVM-001",
        name="Earned Value Management (PV/EV/AC/SPI/CPI/EAC)",
        module="app.domain.catalog.investcontrol_evm_engine",
        version="2.0.0",
        rate_type="cumulative_ratio",
        tolerance_abs=0.01,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-EVM-001", "VFTA-EVM-002", "VFTA-EVM-003", "VFTA-EVM-004"),
    ),
    "VFTA-FIN-VMICO-001": FormulaSpec(
        formula_id="VFTA-FIN-VMICO-001",
        name="V-MICO Composite Index Backfill",
        module="app.domain.services.vmico_forecast_engine",
        version="2.0.0",
        rate_type="index_base_100",
        tolerance_abs=1e-4,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-VMICO-001",),
    ),
    "VFTA-FIN-IVAB-EQ-001": FormulaSpec(
        formula_id="VFTA-FIN-IVAB-EQ-001",
        name="iVAB Equity Indices (Laspeyres Divisor v2)",
        module="app.domain.financial.market_analytics.compute_canonical_ivab_equity_index",
        version="2.0.0",
        rate_type="daily_index",
        tolerance_abs=1e-9,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-IVAB-001",),
    ),
    "VFTA-FIN-LLCR-001": FormulaSpec(
        formula_id="VFTA-FIN-LLCR-001",
        name="Loan Life Coverage Ratio (LLCR)",
        module="app.domain.financial.project_finance_math.llcr",
        version="1.0.0",
        rate_type="coverage_ratio",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-LLCR-001", "VFTA-LLCR-002"),
    ),
    "VFTA-FIN-PLCR-001": FormulaSpec(
        formula_id="VFTA-FIN-PLCR-001",
        name="Project Life Coverage Ratio (PLCR)",
        module="app.domain.financial.project_finance_math.plcr",
        version="1.0.0",
        rate_type="coverage_ratio",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-PLCR-001",),
    ),
    "VFTA-FIN-DEBT-001": FormulaSpec(
        formula_id="VFTA-FIN-DEBT-001",
        name="Bankable Debt Capacity (DSCR/LLCR Sculpted)",
        module="app.domain.financial.project_finance_math.debt_capacity",
        version="1.0.0",
        rate_type="currency_amount",
        tolerance_abs=0.01,
        tolerance_rel=1e-6,
        validation_status="Validated",
        reference_tests=("VFTA-DEBT-001", "VFTA-DEBT-002"),
    ),
    "VFTA-FIN-CPM-001": FormulaSpec(
        formula_id="VFTA-FIN-CPM-001",
        name="Critical Path Method (CPM Forward/Backward Pass)",
        module="app.domain.financial.project_finance_math.critical_path_method",
        version="1.0.0",
        rate_type="schedule_duration",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-CPM-001", "VFTA-CPM-002"),
    ),
    "VFTA-FIN-NS-001": FormulaSpec(
        formula_id="VFTA-FIN-NS-001",
        name="Nelson-Siegel Zero-Coupon Yield Curve (1987)",
        module="app.domain.financial.project_finance_math.nelson_siegel_yield",
        version="1.0.0",
        rate_type="annual_yield",
        tolerance_abs=1e-6,
        tolerance_rel=None,
        validation_status="Validated",
        reference_tests=("VFTA-NS-001", "VFTA-NS-002"),
    ),
}


def get_formula_spec(formula_id: str) -> FormulaSpec | None:
    return FINANCIAL_FORMULA_REGISTRY.get(formula_id)


def list_formula_specs() -> list[dict]:
    return [
        {
            "formula_id": spec.formula_id,
            "name": spec.name,
            "module": spec.module,
            "version": spec.version,
            "rate_type": spec.rate_type,
            "tolerance_abs": spec.tolerance_abs,
            "tolerance_rel": spec.tolerance_rel,
            "validation_status": spec.validation_status,
            "reference_tests": list(spec.reference_tests),
            "approval_date": spec.approval_date,
        }
        for spec in FINANCIAL_FORMULA_REGISTRY.values()
    ]
