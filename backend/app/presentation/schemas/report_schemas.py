from marshmallow import Schema, fields, validate

from app.domain.catalog.report_cover_catalog import (
    COVER_MODELS,
    DIVIDER_PRESETS,
)
from app.domain.enums.bank_code import BankCode
from app.domain.enums.currency import Currency
from app.domain.enums.report_deliverable import ReportDeliverable
from app.domain.enums.report_language import ReportLanguage
from app.domain.enums.report_template import ReportTemplate
from app.domain.enums.report_type import ReportType

_COVER_IDS = [c["id"] for c in COVER_MODELS]
_DIVIDER_IDS = [d["id"] for d in DIVIDER_PRESETS]


class GenerateReportSchema(Schema):
    report_type = fields.String(required=True, validate=validate.OneOf(ReportType.values()))
    language = fields.String(load_default="pt", validate=validate.OneOf([*ReportLanguage.values(), "auto"]))
    currency = fields.String(required=False, allow_none=True, load_default=None, validate=validate.OneOf(Currency.values()))
    print_optimized = fields.Boolean(load_default=False)
    template_style = fields.String(load_default="classic", validate=validate.OneOf(ReportTemplate.values()))
    cover_style = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_COVER_IDS))
    divider_presets = fields.Dict(
        keys=fields.String(validate=validate.OneOf(["i", "ii", "iii", "iv", "I", "II", "III", "IV"])),
        values=fields.String(validate=validate.OneOf(_DIVIDER_IDS)),
        allow_none=True,
        load_default=None,
    )
    deliverable_format = fields.String(load_default="feasibility_study", validate=validate.OneOf(ReportDeliverable.values()))
    include_teacher_guide = fields.Boolean(load_default=True)


class SendReportEmailSchema(Schema):
    to_email = fields.Email(required=True)
    subject = fields.String(required=False, validate=validate.Length(min=3, max=200))
    message = fields.String(required=False, validate=validate.Length(max=4000))


class ShareReportWhatsAppSchema(Schema):
    phone = fields.String(required=False)


class SubmitBankReportSchema(Schema):
    bank_code = fields.String(required=True, validate=validate.OneOf(BankCode.values()))


class ReportBrandingSchema(Schema):
    consultancy_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=140))
    consultancy_license = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    consultancy_phone = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=40))
    consultancy_email = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=160))
    signatory_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=140))
    signatory_category = fields.String(
        allow_none=True,
        load_default=None,
        validate=validate.OneOf(
            ["", "economist", "accountant", "chartered_accountant", "financial_analyst", "manager", "engineer", "other"]
        ),
    )
    signatory_order = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    signatory_license = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    historical_accountant_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=140))
    historical_accountant_order = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    historical_accountant_license = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    engineering_reviewer_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=140))
    engineering_reviewer_order = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    engineering_reviewer_license = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=80))
    engineering_specialty = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=100))
    certified_joint_seal = fields.Boolean(allow_none=True, load_default=None)
    promoter_logo = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_000_000))
    consultancy_logo = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_000_000))
    cover_image = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_500_000))
    cover_style = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_COVER_IDS))
    divider_i_preset = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_DIVIDER_IDS))
    divider_ii_preset = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_DIVIDER_IDS))
    divider_iii_preset = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_DIVIDER_IDS))
    divider_iv_preset = fields.String(allow_none=True, load_default=None, validate=validate.OneOf(_DIVIDER_IDS))
    divider_i_image = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_500_000))
    divider_ii_image = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_500_000))
    divider_iii_image = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_500_000))
    divider_iv_image = fields.String(allow_none=True, load_default=None, validate=validate.Length(max=2_500_000))
