from marshmallow import Schema, fields, validate

_ALL_BILLING_CYCLES = [
    "semiannual",
    "yearly",
    "monthly",
    "quarterly",
    "pass_24h",
    "pass_48h",
    "pass_72h",
    "pass_7d",
]


class CheckoutQuerySchema(Schema):
    plan_code = fields.Str(required=True, validate=validate.Length(min=2, max=30))
    billing_cycle = fields.Str(
        load_default="semiannual",
        validate=validate.OneOf(_ALL_BILLING_CYCLES),
    )
    currency = fields.Str(
        load_default="USD",
        validate=validate.OneOf(["USD", "AOA"]),
    )


class InitiateAppyPayPaymentSchema(Schema):
    plan_code = fields.Str(required=True, validate=validate.Length(min=2, max=30))
    billing_cycle = fields.Str(
        load_default="semiannual",
        validate=validate.OneOf(_ALL_BILLING_CYCLES),
    )
    payment_method = fields.Str(required=True, validate=validate.OneOf(["gpo", "ref"]))
    phone_number = fields.Str(load_default=None)


class SubscribeSchema(Schema):
    plan_code = fields.Str(required=True, validate=validate.Length(min=2, max=30))
    billing_cycle = fields.Str(
        load_default="semiannual",
        validate=validate.OneOf(_ALL_BILLING_CYCLES),
    )
    currency = fields.Str(
        load_default="AOA",
        validate=validate.OneOf(["USD", "AOA"]),
    )
    payment_method = fields.Str(required=False)
