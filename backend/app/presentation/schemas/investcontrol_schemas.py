"""Schemas Marshmallow para o módulo ViabilizA+ InvestControl 360 (PIPM)."""

from __future__ import annotations

from marshmallow import Schema, fields, validate


class ActivateInvestControlSchema(Schema):
    approval_source = fields.String(
        load_default="project_approval",
        validate=validate.OneOf(["project_approval", "financier_approval", "manual_freeze"]),
    )
    notes = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1500))
    seed_wbs_if_empty = fields.Boolean(load_default=True)


class LogMeasurementSchema(Schema):
    wbs_code = fields.String(required=True, validate=validate.Length(min=1, max=32))
    cost_code = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=32))
    cost_group = fields.String(
        load_default="CAPEX",
        validate=validate.OneOf(["CAPEX", "OPEX", "REVENUE", "SCHEDULE"]),
    )
    period_label = fields.String(required=True, validate=validate.Length(min=2, max=16))
    physical_pct = fields.Float(load_default=0.0, validate=validate.Range(min=0.0, max=100.0))
    planned_value = fields.Decimal(load_default=0, as_string=True)
    earned_value = fields.Decimal(load_default=0, as_string=True)
    committed_amount = fields.Decimal(load_default=0, as_string=True)
    actual_cost = fields.Decimal(load_default=0, as_string=True)
    revenue_actual = fields.Decimal(load_default=0, as_string=True)
    evidence_ref = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=300))
    notes = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1500))
    task_id = fields.UUID(load_default=None, allow_none=True)


class SimulateChangeRequestSchema(Schema):
    delta_capex = fields.Decimal(load_default=0, as_string=True)
    delta_opex_annual = fields.Decimal(load_default=0, as_string=True)
    delta_days = fields.Integer(load_default=0, validate=validate.Range(min=-365, max=3650))


class CreateChangeRequestSchema(SimulateChangeRequestSchema):
    request_type = fields.String(
        required=True,
        validate=validate.OneOf(["capex_adjustment", "opex_adjustment", "schedule_extension", "scope_change"]),
    )
    title = fields.String(required=True, validate=validate.Length(min=3, max=180))
    justification = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=2000))
    wbs_code = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=32))
    cost_code = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=32))


class DecideChangeRequestSchema(Schema):
    status = fields.String(required=True, validate=validate.OneOf(["approved", "rejected"]))
    decision_notes = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1500))
