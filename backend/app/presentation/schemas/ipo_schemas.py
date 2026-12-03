"""Schemas de validação Marshmallow para o módulo IPO & Corporate Valuation."""

from __future__ import annotations

from marshmallow import Schema, fields, validate

from app.domain.catalog.ipo_checklists import AFRICAN_EXCHANGES
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector


class CreateIpoMandateSchema(Schema):
    company_name = fields.String(required=True, validate=validate.Length(min=2, max=220))
    exchange_code = fields.String(
        load_default="BODIVA",
        validate=validate.OneOf(list(AFRICAN_EXCHANGES.keys())),
    )
    listing_segment = fields.String(allow_none=True, validate=validate.Length(max=120))
    country = fields.String(load_default="AO", validate=validate.OneOf(Country.values()))
    currency = fields.String(load_default="AOA", validate=validate.OneOf(Currency.values()))
    sector = fields.String(load_default="services", validate=validate.OneOf(ProjectSector.values()))
    is_fintech = fields.Boolean(load_default=False)
    auditor_name = fields.String(allow_none=True, validate=validate.Length(max=200))
    legal_advisor = fields.String(allow_none=True, validate=validate.Length(max=200))
    lead_coordinator = fields.String(allow_none=True, validate=validate.Length(max=200))
    client_company_id = fields.UUID(allow_none=True)
    project_id = fields.UUID(allow_none=True)
    historical_financials = fields.List(fields.Dict(), load_default=list)
    valuation_inputs = fields.Dict(load_default=dict)
    readiness_checklist = fields.Dict(keys=fields.String(), values=fields.String(), load_default=dict)
    status = fields.String(
        load_default="structuring",
        validate=validate.OneOf(["structuring", "due_diligence", "filing", "listed", "archived"]),
    )


class UpdateIpoMandateSchema(Schema):
    company_name = fields.String(validate=validate.Length(min=2, max=220))
    exchange_code = fields.String(validate=validate.OneOf(list(AFRICAN_EXCHANGES.keys())))
    listing_segment = fields.String(allow_none=True, validate=validate.Length(max=120))
    country = fields.String(validate=validate.OneOf(Country.values()))
    currency = fields.String(validate=validate.OneOf(Currency.values()))
    sector = fields.String(validate=validate.OneOf(ProjectSector.values()))
    is_fintech = fields.Boolean()
    auditor_name = fields.String(allow_none=True, validate=validate.Length(max=200))
    legal_advisor = fields.String(allow_none=True, validate=validate.Length(max=200))
    lead_coordinator = fields.String(allow_none=True, validate=validate.Length(max=200))
    historical_financials = fields.List(fields.Dict())
    valuation_inputs = fields.Dict()
    readiness_checklist = fields.Dict(keys=fields.String(), values=fields.String())
    status = fields.String(validate=validate.OneOf(["structuring", "due_diligence", "filing", "listed", "archived"]))
