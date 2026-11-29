"""Schemas Marshmallow do Módulo Independente de Inteligência de Importações."""

from marshmallow import Schema, fields, validate


class OriginCountryItemSchema(Schema):
    country = fields.String(required=True, validate=validate.Length(min=1, max=100))
    share_pct = fields.Float(required=True, validate=validate.Range(min=0, max=100))


class UpsertImportStatisticSchema(Schema):
    category_code = fields.String(required=True, validate=validate.Length(min=2, max=64))
    hs_code = fields.String(allow_none=True, validate=validate.Length(max=16))
    product_label = fields.String(allow_none=True, validate=validate.Length(max=200))
    period = fields.String(required=True, validate=validate.Length(min=4, max=16))
    period_type = fields.String(
        load_default="monthly",
        validate=validate.OneOf(["monthly", "quarterly", "annual"]),
    )
    period_date = fields.Date(required=True)
    import_value_aoa = fields.Decimal(required=True, places=2, as_string=True, validate=validate.Range(min=0))
    import_value_usd = fields.Decimal(allow_none=True, places=2, as_string=True, validate=validate.Range(min=0))
    exchange_rate_bna = fields.Decimal(allow_none=True, places=4, as_string=True, validate=validate.Range(min=0))
    structure_pct = fields.Decimal(load_default="0", places=2, as_string=True, validate=validate.Range(min=0, max=100))
    yoy_growth = fields.Decimal(load_default="0", places=2, as_string=True, validate=validate.Range(min=-100, max=2000))
    origin_country_top5 = fields.List(fields.Nested(OriginCountryItemSchema), load_default=list)
    continent_share = fields.Dict(keys=fields.String(), values=fields.Float(), load_default=dict)
    source = fields.String(load_default="INE", validate=validate.OneOf(["INE", "AGT", "BNA", "MANUAL"]))
    source_document = fields.String(allow_none=True, validate=validate.Length(max=500))
    data_status = fields.String(load_default="definitive", validate=validate.OneOf(["preliminary", "definitive"]))


class CreateImportAlertRuleSchema(Schema):
    rule_type = fields.String(
        required=True,
        validate=validate.OneOf(["high_imi", "yoy_surge", "origin_concentration", "agro_industrial_gap"]),
    )
    category_code = fields.String(allow_none=True, validate=validate.Length(max=64))
    province = fields.String(allow_none=True, validate=validate.Length(max=80))
    threshold_value = fields.Decimal(
        load_default="70.00",
        places=2,
        as_string=True,
        validate=validate.Range(min=0, max=1000),
    )
    notify_in_app = fields.Boolean(load_default=True)


class UpdateImportAlertStatusSchema(Schema):
    status = fields.String(
        required=True,
        validate=validate.OneOf(["active", "acknowledged", "resolved"]),
    )
