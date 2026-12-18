from marshmallow import Schema, fields, validate

from app.domain.enums.cost_item_type import CostItemType


class CreateCostItemSchema(Schema):
    item_type = fields.String(required=True, validate=validate.OneOf(CostItemType.values()))
    category = fields.String(required=True, validate=validate.Length(min=1, max=100))
    description = fields.String(required=True, validate=validate.Length(min=1, max=2000))
    quantity = fields.Decimal(required=True, places=4, as_string=True, validate=validate.Range(min=0.0001))
    unit = fields.String(load_default="un", validate=validate.Length(max=30))
    unit_price = fields.Decimal(required=True, places=2, as_string=True, validate=validate.Range(min=0))
    currency = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=5))
    supplier_nif = fields.String(allow_none=True, validate=validate.Length(max=50))
    supplier_name = fields.String(allow_none=True, validate=validate.Length(max=200))
    asset_class = fields.String(allow_none=True, validate=validate.Length(max=50))
    cost_center = fields.String(allow_none=True, validate=validate.Length(max=80))
    cost_group = fields.String(allow_none=True, validate=validate.Length(max=100))


class BulkCreateCostItemsSchema(Schema):
    items = fields.List(
        fields.Nested(CreateCostItemSchema),
        required=True,
        validate=validate.Length(min=1, max=100),
    )


class UpdateCostItemSchema(Schema):
    category = fields.String(validate=validate.Length(min=1, max=100))
    description = fields.String(validate=validate.Length(min=1, max=2000))
    quantity = fields.Decimal(places=4, as_string=True, validate=validate.Range(min=0.0001))
    unit = fields.String(validate=validate.Length(max=30))
    unit_price = fields.Decimal(places=2, as_string=True, validate=validate.Range(min=0))
    currency = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=5))
    asset_class = fields.String(allow_none=True, validate=validate.Length(max=50))
    cost_center = fields.String(allow_none=True, validate=validate.Length(max=80))
    cost_group = fields.String(allow_none=True, validate=validate.Length(max=100))


class ExecuteScrapingSchema(Schema):
    search_query = fields.String(required=True, validate=validate.Length(min=2, max=300))
    sources = fields.List(fields.String(), load_default=None)


class SelectSupplierSchema(Schema):
    item_type = fields.String(load_default="capex", validate=validate.OneOf(CostItemType.values()))
    category = fields.String(load_default="Equipamento", validate=validate.Length(max=100))
    quantity = fields.Decimal(load_default="1", places=4, as_string=True)


class GenerateBudgetSchema(Schema):
    title = fields.String(load_default="Orçamento Rastreável", validate=validate.Length(max=200))


class GenerateProformaSchema(Schema):
    client_name = fields.String(allow_none=True, validate=validate.Length(min=2, max=200))
    client_tax_id = fields.String(allow_none=True, validate=validate.Length(max=50))
    notes = fields.String(allow_none=True, validate=validate.Length(max=2000))


class AutoIngestionItemOverrideSchema(Schema):
    key = fields.String(required=True, validate=validate.Length(min=1, max=80))
    quantity = fields.Decimal(
        required=True, places=4, as_string=True, validate=validate.Range(min=0.0001)
    )
    include = fields.Boolean(load_default=True)


class RunAutoIngestionSchema(Schema):
    sources = fields.List(fields.String(), load_default=None)
    replace_existing = fields.Boolean(load_default=False)
    generate_proforma = fields.Boolean(load_default=True)
    items = fields.List(
        fields.Nested(AutoIngestionItemOverrideSchema),
        load_default=None,
    )


class WbsItemSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=40))
    section_code = fields.String(load_default="1000", validate=validate.Length(max=40))
    section_title = fields.String(load_default="Geral", validate=validate.Length(max=200))
    item_kind = fields.String(
        required=True, validate=validate.OneOf(["capex", "opex", "product"])
    )
    category = fields.String(load_default="Geral", validate=validate.Length(max=100))
    description = fields.String(required=True, validate=validate.Length(min=1, max=500))
    unit = fields.String(load_default="un", validate=validate.Length(max=40))
    quantity = fields.Float(load_default=1.0, validate=validate.Range(min=0.0001))
    search_query = fields.String(allow_none=True, load_default="")
    pricing_mode = fields.String(load_default="hybrid", validate=validate.Length(max=30))
    reference_price_aoa = fields.Float(allow_none=True, load_default=0.0)
    cost_center = fields.String(allow_none=True, load_default="CC-01")
    asset_class = fields.String(allow_none=True, load_default=None)
    reference_note = fields.String(allow_none=True, load_default=None)
    selected = fields.Boolean(load_default=True)
    unit_price = fields.Float(allow_none=True, load_default=None)
    total_price = fields.Float(allow_none=True, load_default=None)
    price_source = fields.String(allow_none=True, load_default=None)
    price_source_label = fields.String(allow_none=True, load_default=None)
    source_url = fields.String(allow_none=True, load_default=None)
    confidence = fields.String(allow_none=True, load_default=None)
    supplier_name = fields.String(allow_none=True, load_default=None)


class WbsConverseSchema(Schema):
    message = fields.String(load_default="", validate=validate.Length(max=4000))
    blueprint_key = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    language = fields.String(load_default="pt", validate=validate.OneOf(["pt", "en", "fr"]))
    current_items = fields.List(fields.Nested(WbsItemSchema), load_default=None)


class WbsPriceSchema(Schema):
    items = fields.List(fields.Nested(WbsItemSchema), required=True, validate=validate.Length(min=1, max=300))
    sources = fields.List(fields.String(), load_default=None)
    use_live_scraping = fields.Boolean(load_default=True)


class WbsCommitSchema(Schema):
    items = fields.List(fields.Nested(WbsItemSchema), required=True, validate=validate.Length(min=1, max=300))
    replace_existing = fields.Boolean(load_default=True)
    generate_budget = fields.Boolean(load_default=True)


class WbsExportSchema(Schema):
    items = fields.List(fields.Nested(WbsItemSchema), required=True, validate=validate.Length(min=1, max=300))