import re

from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates_schema

from app.domain.catalog.angola_admin_divisions import is_valid_municipality, is_valid_province
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.financing_bank import FinancingBank
from app.domain.enums.financing_type import FinancingType
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.promoter_type import PromoterType
from app.domain.enums.share_permission import SharePermission
from app.domain.enums.vim_enums import ProjectMode, StudyTier, VIMStage
from app.domain.validators.angola_national import is_valid_bi_format, is_valid_local_phone

_OPTIONAL_BLANK_FIELDS = (
    "description",
    "company_tax_id",
    "discount_rate",
    "bank_code",
    "bank_rate_label",
    "bank_rate_source_url",
    "rep_role",
    "company_address",
    "company_activity",
    "company_phone",
    "company_email",
    "company_website",
    "company_latitude",
    "company_longitude",
    "geocode_source",
    "financing_type",
    "loan_term_months",
    "bank_branch",
    "promoter_type",
    "client_company_id",
    "vim_stage",
    "study_tier",
    "project_mode",
)


def _blank_to_none(data: dict) -> dict:
    """Converte strings vazias / NaN / 0 (prazo) em None nos campos opcionais."""
    if not isinstance(data, dict):
        return data
    cleaned = dict(data)
    for key in _OPTIONAL_BLANK_FIELDS:
        if key not in cleaned:
            continue
        value = cleaned[key]
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            cleaned[key] = None
        elif isinstance(value, float) and value != value:  # NaN
            cleaned[key] = None
        elif isinstance(value, str) and value.strip().lower() == "nan":
            cleaned[key] = None

    loan_term = cleaned.get("loan_term_months")
    if loan_term is not None:
        try:
            as_int = int(loan_term)
        except (TypeError, ValueError):
            as_int = None
        if as_int is not None and as_int <= 0:
            cleaned["loan_term_months"] = None

    return cleaned


def _validate_bi_field(value: str) -> None:
    if not is_valid_bi_format(value):
        raise ValidationError(
            "Formato de BI inválido. Use 9 dígitos + 2 letras + 3 dígitos (ex: 006151112LA041)",
            field_name="rep_id_number",
        )


def _validate_phone_field(value: str, field_name: str = "rep_phone") -> None:
    if value and not is_valid_local_phone(value):
        raise ValidationError(
            "Contacto inválido: 9 dígitos numéricos começando por 9",
            field_name=field_name,
        )


def _validate_intl_phone(value: str | None, field_name: str) -> None:
    if not value:
        return
    digits = re.sub(r"\D", "", value)
    if len(digits) < 7 or len(digits) > 16:
        raise ValidationError(
            "Contacto telefónico internacional inválido (mínimo 7 dígitos, ex: +27110001234)",
            field_name=field_name,
        )


class CreateProjectSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=2, max=200))
    description = fields.String(allow_none=True, validate=validate.Length(max=5000))
    quick_mode = fields.Boolean(load_default=False)
    company_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=2, max=200))
    company_tax_id = fields.String(allow_none=True, validate=validate.Length(max=50))
    sector = fields.String(required=True, validate=validate.OneOf(ProjectSector.values()))
    country = fields.String(required=True, validate=validate.OneOf(Country.values()))
    currency = fields.String(required=True, validate=validate.OneOf(Currency.values()))
    promoter_type = fields.String(
        load_default=PromoterType.PRIVATE_CORPORATE.value,
        validate=validate.OneOf(PromoterType.values()),
    )
    investment_amount = fields.Decimal(
        required=True, places=2, as_string=True, validate=validate.Range(min=0.01)
    )
    project_horizon_years = fields.Integer(
        load_default=5, validate=validate.Range(min=1, max=50)
    )
    discount_rate = fields.Decimal(
        allow_none=True, places=3, as_string=True, validate=validate.Range(min=0, max=100)
    )
    bank_code = fields.String(
        allow_none=True, validate=validate.OneOf(FinancingBank.values())
    )
    bank_rate_label = fields.String(allow_none=True, validate=validate.Length(max=300))
    bank_rate_source_url = fields.String(allow_none=True, validate=validate.Length(max=500))
    rep_full_name = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=2, max=200))
    rep_email = fields.Email(allow_none=True, load_default=None)
    rep_id_number = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=4, max=40))
    rep_phone = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=7, max=20))
    rep_role = fields.String(allow_none=True, validate=validate.Length(max=100))
    company_province = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=2, max=80))
    company_municipality = fields.String(allow_none=True, load_default=None, validate=validate.Length(min=2, max=100))
    company_address = fields.String(allow_none=True, validate=validate.Length(max=1000))
    company_activity = fields.String(allow_none=True, validate=validate.Length(max=300))
    company_phone = fields.String(allow_none=True, validate=validate.Length(min=7, max=20))
    company_email = fields.Email(allow_none=True)
    company_website = fields.String(allow_none=True, validate=validate.Length(max=300))
    company_latitude = fields.Decimal(allow_none=True, places=7, as_string=True)
    company_longitude = fields.Decimal(allow_none=True, places=7, as_string=True)
    geocode_verified = fields.Boolean(load_default=False)
    geocode_source = fields.String(allow_none=True, validate=validate.Length(max=30))
    financing_type = fields.String(
        allow_none=True, validate=validate.OneOf(FinancingType.values())
    )
    loan_term_months = fields.Integer(allow_none=True, validate=validate.Range(min=1, max=360))
    bank_branch = fields.String(allow_none=True, validate=validate.Length(max=150))
    bankable_dossier = fields.Dict(allow_none=True)
    matched_import_categories = fields.List(fields.String(validate=validate.Length(max=64)), allow_none=True)
    commodity_tags = fields.List(fields.String(validate=validate.Length(max=64)), allow_none=True)
    hs_code = fields.String(allow_none=True, validate=validate.Length(max=16))
    client_company_id = fields.UUID(allow_none=True)
    vim_stage = fields.String(allow_none=True, validate=validate.OneOf(VIMStage.values()))
    study_tier = fields.String(allow_none=True, validate=validate.OneOf(StudyTier.values()))
    project_mode = fields.String(allow_none=True, validate=validate.OneOf(ProjectMode.values()))

    @pre_load
    def _clean_optional_blanks(self, data, **kwargs):
        return _blank_to_none(data)

    @validates_schema
    def _validate_country_identity(self, data, **kwargs) -> None:
        quick = bool(data.get("quick_mode"))
        if not quick:
            required_full = (
                "company_name",
                "rep_full_name",
                "rep_email",
                "rep_id_number",
                "rep_phone",
                "company_province",
                "company_municipality",
            )
            missing = {
                f: ["Missing data for required field."]
                for f in required_full
                if not data.get(f)
            }
            if missing:
                raise ValidationError(missing)

        country = (data.get("country") or "AO").upper()
        if country == "AO":
            if data.get("rep_id_number"):
                _validate_bi_field(data["rep_id_number"])
            if data.get("rep_phone"):
                _validate_phone_field(data["rep_phone"], "rep_phone")
            if data.get("company_phone"):
                _validate_phone_field(data["company_phone"], "company_phone")
        else:
            if data.get("rep_phone"):
                _validate_intl_phone(data.get("rep_phone"), "rep_phone")
            if data.get("company_phone"):
                _validate_intl_phone(data.get("company_phone"), "company_phone")

    @staticmethod
    def validate_location(data: dict) -> None:
        country = (data.get("country") or "AO").upper()
        if country != "AO":
            return
        province = data.get("company_province")
        municipality = data.get("company_municipality")
        if province and not is_valid_province(province):
            raise ValidationError("Província inválida")
        if province and municipality and not is_valid_municipality(province, municipality):
            raise ValidationError("Município inválido para a província seleccionada")


class UpdateProjectSchema(Schema):
    name = fields.String(validate=validate.Length(min=2, max=200))
    description = fields.String(allow_none=True, validate=validate.Length(max=5000))
    company_name = fields.String(validate=validate.Length(min=2, max=200))
    company_tax_id = fields.String(allow_none=True, validate=validate.Length(max=50))
    sector = fields.String(validate=validate.OneOf(ProjectSector.values()))
    country = fields.String(validate=validate.OneOf(Country.values()))
    currency = fields.String(validate=validate.OneOf(Currency.values()))
    promoter_type = fields.String(validate=validate.OneOf(PromoterType.values()))
    investment_amount = fields.Decimal(
        places=2, as_string=True, validate=validate.Range(min=0.01)
    )
    project_horizon_years = fields.Integer(validate=validate.Range(min=1, max=50))
    discount_rate = fields.Decimal(
        allow_none=True, places=3, as_string=True, validate=validate.Range(min=0, max=100)
    )
    bank_code = fields.String(
        allow_none=True, validate=validate.OneOf(FinancingBank.values())
    )
    bank_rate_label = fields.String(allow_none=True, validate=validate.Length(max=300))
    bank_rate_source_url = fields.String(allow_none=True, validate=validate.Length(max=500))
    rep_full_name = fields.String(validate=validate.Length(min=2, max=200))
    rep_email = fields.Email()
    rep_id_number = fields.String(validate=validate.Length(min=4, max=40))
    rep_phone = fields.String(validate=validate.Length(min=7, max=20))
    rep_role = fields.String(allow_none=True, validate=validate.Length(max=100))
    company_province = fields.String(validate=validate.Length(min=2, max=80))
    company_municipality = fields.String(validate=validate.Length(min=2, max=100))
    company_address = fields.String(allow_none=True, validate=validate.Length(max=1000))
    company_activity = fields.String(allow_none=True, validate=validate.Length(max=300))
    company_phone = fields.String(allow_none=True, validate=validate.Length(min=7, max=20))
    company_email = fields.Email(allow_none=True)
    company_website = fields.String(allow_none=True, validate=validate.Length(max=300))
    company_latitude = fields.Decimal(allow_none=True, places=7, as_string=True)
    company_longitude = fields.Decimal(allow_none=True, places=7, as_string=True)
    geocode_verified = fields.Boolean()
    geocode_source = fields.String(allow_none=True, validate=validate.Length(max=30))
    financing_type = fields.String(
        allow_none=True, validate=validate.OneOf(FinancingType.values())
    )
    loan_term_months = fields.Integer(allow_none=True, validate=validate.Range(min=1, max=360))
    bank_branch = fields.String(allow_none=True, validate=validate.Length(max=150))
    bankable_dossier = fields.Dict(allow_none=True)
    matched_import_categories = fields.List(fields.String(validate=validate.Length(max=64)), allow_none=True)
    commodity_tags = fields.List(fields.String(validate=validate.Length(max=64)), allow_none=True)
    hs_code = fields.String(allow_none=True, validate=validate.Length(max=16))
    client_company_id = fields.UUID(allow_none=True)
    vim_stage = fields.String(allow_none=True, validate=validate.OneOf(VIMStage.values()))
    study_tier = fields.String(allow_none=True, validate=validate.OneOf(StudyTier.values()))
    project_mode = fields.String(allow_none=True, validate=validate.OneOf(ProjectMode.values()))

    @pre_load
    def _clean_optional_blanks(self, data, **kwargs):
        return _blank_to_none(data)

    @validates_schema
    def _validate_country_identity(self, data, **kwargs) -> None:
        country = (data.get("country") or "").upper()
        if country == "AO":
            if data.get("rep_id_number"):
                _validate_bi_field(data["rep_id_number"])
            if data.get("rep_phone"):
                _validate_phone_field(data["rep_phone"], "rep_phone")
            if data.get("company_phone"):
                _validate_phone_field(data["company_phone"], "company_phone")
        elif country:
            if data.get("rep_phone"):
                _validate_intl_phone(data["rep_phone"], "rep_phone")
            if data.get("company_phone"):
                _validate_intl_phone(data["company_phone"], "company_phone")


class GeocodeLocationSchema(Schema):
    country = fields.String(load_default="AO", validate=validate.OneOf(Country.values()))
    province = fields.String(allow_none=True, load_default="", validate=validate.Length(max=80))
    municipality = fields.String(allow_none=True, load_default="", validate=validate.Length(max=100))
    address = fields.String(allow_none=True, validate=validate.Length(max=1000))
    include_telemetry = fields.Boolean(load_default=True)


class ShareProjectSchema(Schema):
    user_email = fields.Email(required=True)
    permission = fields.String(
        load_default="view",
        validate=validate.OneOf(SharePermission.values()),
    )
    job_title = fields.String(allow_none=True, validate=validate.Length(max=100))
    office_member_id = fields.UUID(allow_none=True)
    capabilities = fields.Dict(keys=fields.String(), values=fields.Boolean(), allow_none=True)


class BulkShareProjectSchema(Schema):
    emails = fields.List(
        fields.Email(),
        required=True,
        validate=validate.Length(min=1, max=250),
    )
    permission = fields.String(
        load_default="view",
        validate=validate.OneOf(SharePermission.values()),
    )
    job_title = fields.String(allow_none=True, validate=validate.Length(max=100))
