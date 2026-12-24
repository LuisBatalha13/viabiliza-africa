from marshmallow import Schema, fields, validate


class FinancialAssumptionsSchema(Schema):
    annual_revenue_year1 = fields.Decimal(required=False)
    revenue_growth_rate = fields.Decimal(required=False)
    opex_growth_rate = fields.Decimal(required=False)
    tax_rate = fields.Decimal(required=False)
    inflation_rate = fields.Decimal(required=False)
    discount_rate = fields.Decimal(required=False)
    debt_ratio = fields.Decimal(required=False)
    interest_rate = fields.Decimal(required=False)
    equity_amount = fields.Decimal(required=False, allow_none=True)
    depreciation_years = fields.Integer(required=False)
    salvage_value_pct = fields.Decimal(required=False)
    working_capital_pct = fields.Decimal(required=False)
    capex_total = fields.Decimal(required=False, allow_none=True)
    opex_annual = fields.Decimal(required=False, allow_none=True)
    amortization_system = fields.String(required=False, validate=validate.OneOf(["price", "sac"]))
    loan_term_years = fields.Integer(required=False, allow_none=True)
    grace_period_years = fields.Integer(required=False)
    balloon_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=80))
    moratorium_type = fields.String(
        required=False,
        validate=validate.OneOf(["interest_only", "full_moratorium"]),
    )
    step_up_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=25))
    nfm_stock_days = fields.Integer(required=False)
    nfm_receivable_days = fields.Integer(required=False)
    nfm_payable_days = fields.Integer(required=False)
    treasury_reserve_months = fields.Float(required=False)
    operational_drivers = fields.Dict(required=False, allow_none=True)
    construction_years = fields.Integer(required=False, validate=validate.Range(min=0, max=5))
    sustaining_capex_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=25))
    is_public_ppp = fields.Boolean(required=False)
    vgf_grant_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    availability_payment_annual = fields.Decimal(required=False, validate=validate.Range(min=0))
    economic_benefit_multiplier = fields.Decimal(required=False, validate=validate.Range(min=1, max=5))
    use_legal_depreciation_table = fields.Boolean(required=False)
    terminal_value_method = fields.String(
        required=False,
        validate=validate.OneOf(["salvage", "gordon_growth", "exit_multiple"]),
    )
    perpetuity_growth_rate = fields.Decimal(required=False, validate=validate.Range(min=-5, max=20))
    exit_ebitda_multiple = fields.Decimal(required=False, validate=validate.Range(min=0.5, max=30))
    project_mode = fields.String(
        required=False,
        validate=validate.OneOf(["greenfield", "expansion_modernization"]),
    )
    baseline_revenue_without_project = fields.Decimal(required=False, validate=validate.Range(min=0))
    baseline_opex_without_project = fields.Decimal(required=False, validate=validate.Range(min=0))
    baseline_revenue_growth_pct = fields.Decimal(required=False, validate=validate.Range(min=-25, max=35))
    existing_assets_value = fields.Decimal(required=False, validate=validate.Range(min=0))
    existing_debt_balance = fields.Decimal(required=False, validate=validate.Range(min=0))
    existing_debt_annual_service = fields.Decimal(required=False, validate=validate.Range(min=0))
    existing_debt_remaining_years = fields.Integer(required=False, validate=validate.Range(min=0, max=50))
    existing_cash_balance = fields.Decimal(required=False, validate=validate.Range(min=0))
    existing_working_capital = fields.Decimal(required=False)
    current_capacity_utilization_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    expansion_downtime_months = fields.Integer(required=False, validate=validate.Range(min=0, max=12))
    asset_disposal_proceeds = fields.Decimal(required=False, validate=validate.Range(min=0))
    retained_earnings_contribution = fields.Decimal(required=False, validate=validate.Range(min=0))
    historical_financials = fields.List(fields.Dict(), required=False, allow_none=True)
    fx_revenue_share_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    fx_capex_share_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    fx_opex_share_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    fx_debt_share_pct = fields.Decimal(required=False, validate=validate.Range(min=0, max=100))
    exchange_rate_local_per_usd = fields.Decimal(required=False, validate=validate.Range(min=0.01))
    ecba_scf = fields.Decimal(required=False, allow_none=True, validate=validate.Range(min=0.5, max=1.5))
    ecba_swr = fields.Decimal(required=False, allow_none=True, validate=validate.Range(min=0.2, max=1.5))
    ecba_ser_premium_pct = fields.Decimal(required=False, allow_none=True, validate=validate.Range(min=-10, max=100))
    ecba_externalities_annual = fields.Decimal(required=False)
    revenue_streams = fields.List(fields.Dict(), required=False, allow_none=True)
    opex_breakdown = fields.List(fields.Dict(), required=False, allow_none=True)
    operational_notes = fields.List(fields.String(), required=False, allow_none=True)
    tax_loss_carryforward_years = fields.Integer(required=False, validate=validate.Range(min=0, max=20))
    year1_ramp_months = fields.Integer(required=False, validate=validate.Range(min=0, max=12))
    year1_seasonality_weights = fields.List(
        fields.Float(validate=validate.Range(min=0)),
        required=False,
        allow_none=True,
        validate=validate.Length(equal=12),
    )
    cap_table = fields.List(fields.Dict(), required=False, allow_none=True)


class CalculateIndicatorsSchema(Schema):
    assumptions = fields.Nested(FinancialAssumptionsSchema, required=False)
    language = fields.String(required=False, allow_none=True, validate=validate.OneOf(["pt", "en", "fr"]))


class MonteCarloSchema(Schema):
    iterations = fields.Integer(
        required=False,
        load_default=10000,
        validate=validate.Range(min=1000, max=50000),
    )
    analysis_id = fields.UUID(required=False, allow_none=True)
    seed = fields.Integer(required=False, allow_none=True)
    distribution = fields.String(
        required=False,
        load_default="normal",
        validate=validate.OneOf(["normal", "triangular", "correlated_normal"]),
    )
    variable_std_devs = fields.Dict(
        keys=fields.String(),
        values=fields.Float(),
        required=False,
    )


class SensitivityVariableSchema(Schema):
    key = fields.String(required=True)
    label = fields.String(required=False)
    shock_low_pct = fields.Float(required=False, load_default=-10)
    shock_high_pct = fields.Float(required=False, load_default=10)
    base_value = fields.Float(required=False)


class SensitivitySchema(Schema):
    analysis_id = fields.UUID(required=False, allow_none=True)
    variables = fields.List(fields.Nested(SensitivityVariableSchema), required=False)
