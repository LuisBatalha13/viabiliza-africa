"""Entidades de domínio do módulo pós-aprovação ViabilizA+ InvestControl 360 (PIPM)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass
class ExecutionBaseline:
    id: UUID
    project_id: UUID
    version: int
    is_active: bool
    approval_source: str
    approved_by: UUID | None
    approved_at: datetime
    currency: str
    baseline_capex_total: Decimal
    baseline_opex_annual: Decimal
    baseline_revenue_y1: Decimal
    target_npv: Decimal
    target_irr_pct: Decimal
    target_payback_years: Decimal
    target_dscr: Decimal
    baseline_hash: str
    created_at: datetime
    updated_at: datetime
    capex_items_json: list[dict] = field(default_factory=list)
    opex_items_json: list[dict] = field(default_factory=list)
    revenue_items_json: list[dict] = field(default_factory=list)
    wbs_tasks_json: list[dict] = field(default_factory=list)
    cashflow_forecast_json: dict = field(default_factory=dict)
    notes: str | None = None


@dataclass
class ExecutionProgressLog:
    id: UUID
    project_id: UUID
    baseline_id: UUID
    wbs_code: str
    cost_group: str
    period_label: str
    physical_pct: Decimal
    planned_value: Decimal
    earned_value: Decimal
    committed_amount: Decimal
    actual_cost: Decimal
    revenue_actual: Decimal
    logged_at: datetime
    created_at: datetime
    updated_at: datetime
    task_id: UUID | None = None
    cost_code: str | None = None
    evidence_ref: str | None = None
    notes: str | None = None
    logged_by: UUID | None = None


@dataclass
class ExecutionChangeRequest:
    id: UUID
    project_id: UUID
    baseline_id: UUID
    request_type: str
    title: str
    delta_capex: Decimal
    delta_opex_annual: Decimal
    delta_days: int
    status: str
    created_at: datetime
    updated_at: datetime
    justification: str | None = None
    wbs_code: str | None = None
    cost_code: str | None = None
    simulated_npv: Decimal | None = None
    simulated_irr_pct: Decimal | None = None
    simulated_dscr: Decimal | None = None
    requested_by: UUID | None = None
    decided_by: UUID | None = None
    decided_at: datetime | None = None
    decision_notes: str | None = None


@dataclass
class ExecutionCovenantRule:
    id: UUID
    project_id: UUID
    code: str
    title: str
    metric_key: str
    operator: str
    threshold_value: Decimal
    blocks_disbursement: bool
    status: str
    created_at: datetime
    updated_at: datetime
    last_evaluated_value: Decimal | None = None
    last_evaluated_at: datetime | None = None
