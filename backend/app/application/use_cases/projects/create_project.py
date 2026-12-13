from datetime import datetime, timezone
from decimal import Decimal

from app.application.dto.project_dto import CreateProjectInput, ProjectOutput
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.strategic_insights_service import StrategicInsightsService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.projects.project_mapper import to_project_output
from app.domain.catalog.angola_admin_divisions import (
    is_valid_municipality,
    is_valid_province,
)
from app.domain.catalog.import_taxonomy import classify_project_import_alignment
from app.domain.enums.access_action import AccessAction
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.financing_bank import FinancingBank
from app.domain.enums.financing_type import FinancingType
from app.domain.enums.project_sector import ProjectSector
from app.domain.exceptions.domain_exceptions import (
    AuthorizationError,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.repositories.access_log_repository import IAccessLogRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.repositories.user_repository import IUserRepository
from app.domain.validators.angola_national import validate_bi_format, validate_local_phone
from app.domain.services.africa_geo_engine import compute_site_telemetry
from app.infrastructure.external.angola_api_client import AngolaApiClient
from app.infrastructure.geocoding.location_geocoder import LocationGeocoder


class CreateProjectUseCase:
    """UC06 — Criar novo projeto."""

    def __init__(
        self,
        user_repository: IUserRepository,
        project_repository: IProjectRepository,
        access_log_repository: IAccessLogRepository,
        access_policy: ProjectAccessPolicy,
        subscription_service: SubscriptionService | None = None,
        geocoder: LocationGeocoder | None = None,
        angola_api: AngolaApiClient | None = None,
        strategic_insights: StrategicInsightsService | None = None,
    ) -> None:
        self._users = user_repository
        self._projects = project_repository
        self._access_logs = access_log_repository
        self._policy = access_policy
        self._subscriptions = subscription_service
        self._geocoder = geocoder or LocationGeocoder()
        self._angola = angola_api or AngolaApiClient()
        self._strategic_insights = strategic_insights

    def execute(self, input_data: CreateProjectInput) -> ProjectOutput:
        actor = self._users.find_by_id(input_data.actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(input_data.actor_id))
        if not self._policy.can_create(actor):
            raise AuthorizationError("Não tem permissão para criar projectos")

        if self._subscriptions:
            self._subscriptions.ensure_can_create_project(actor)

        self._validate(input_data)

        is_angola = input_data.country.upper() == "AO"
        if is_angola:
            try:
                normalized_bi = (
                    validate_bi_format(input_data.rep_id_number)
                    if input_data.rep_id_number and input_data.rep_id_number.strip()
                    else None
                )
                normalized_rep_phone = (
                    validate_local_phone(input_data.rep_phone, field_label="Contacto do representante")
                    if input_data.rep_phone and input_data.rep_phone.strip()
                    else None
                )
                normalized_company_phone = (
                    validate_local_phone(input_data.company_phone, field_label="Telefone da empresa")
                    if input_data.company_phone and input_data.company_phone.strip()
                    else None
                )
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc
        else:
            normalized_bi = (input_data.rep_id_number or "").strip() or None
            normalized_rep_phone = (input_data.rep_phone or "").strip() or None
            normalized_company_phone = (
                input_data.company_phone.strip()
                if input_data.company_phone and input_data.company_phone.strip()
                else None
            )

        lat = input_data.company_latitude
        lng = input_data.company_longitude
        geocode_verified = input_data.geocode_verified
        geocode_source = input_data.geocode_source

        if (not geocode_verified or lat is None or lng is None) and (
            input_data.company_province or input_data.company_municipality or input_data.company_address
        ):
            try:
                geo = self._geocoder.geocode(
                    country_code=input_data.country.upper(),
                    province_code=input_data.company_province or "",
                    municipality_code=input_data.company_municipality or "",
                    address=input_data.company_address,
                    allow_live_osm=False,
                )
                lat = Decimal(str(geo.latitude))
                lng = Decimal(str(geo.longitude))
                geocode_verified = geo.verified
                geocode_source = geo.source
            except ValueError:
                if is_angola:
                    raise

        enriched_dossier = dict(input_data.bankable_dossier) if isinstance(input_data.bankable_dossier, dict) else {}
        if lat is not None and lng is not None and "geo_telemetry" not in enriched_dossier:
            tel = compute_site_telemetry(
                latitude=float(lat),
                longitude=float(lng),
                country_code=input_data.country.upper(),
                query_live_osm=False,
            )
            enriched_dossier["geo_telemetry"] = tel
            tech_sec = dict(enriched_dossier.get("technical") or {})
            tech_sec.setdefault("distance_to_market_km", tel["distance_to_market_km"])
            tech_sec.setdefault("avg_transport_time_hours", tel["avg_transport_time_hours"])
            tech_sec.setdefault("has_power", tel["has_power_near"])
            tech_sec.setdefault("has_water", tel["has_water_near"])
            tech_sec.setdefault("has_road_access", tel["has_road_near"])
            enriched_dossier["technical"] = tech_sec

        classification = classify_project_import_alignment(
            sector=input_data.sector,
            name=input_data.name,
            description=input_data.description,
            company_activity=input_data.company_activity,
            explicit_categories=input_data.matched_import_categories,
            explicit_commodities=input_data.commodity_tags,
        )

        effective_company_name = (input_data.company_name or input_data.name).strip()
        effective_rep_name = (
            input_data.rep_full_name.strip()
            if input_data.rep_full_name and input_data.rep_full_name.strip()
            else (getattr(actor, "full_name", None) or None)
        )
        effective_rep_email = (
            input_data.rep_email.strip()
            if input_data.rep_email and input_data.rep_email.strip()
            else (getattr(actor, "email", None) or None)
        )

        project = self._projects.create(
            owner_id=actor.id,
            name=input_data.name.strip(),
            description=input_data.description.strip() if input_data.description else None,
            company_name=effective_company_name,
            company_tax_id=input_data.company_tax_id.strip() if input_data.company_tax_id else None,
            sector=ProjectSector(input_data.sector),
            country=Country(input_data.country.upper()),
            currency=Currency(input_data.currency.upper()),
            investment_amount=input_data.investment_amount,
            project_horizon_years=input_data.project_horizon_years,
            discount_rate=input_data.discount_rate,
            bank_code=input_data.bank_code,
            bank_rate_label=input_data.bank_rate_label,
            bank_rate_source_url=input_data.bank_rate_source_url,
            rep_full_name=effective_rep_name,
            rep_email=effective_rep_email,
            rep_id_number=normalized_bi,
            rep_phone=normalized_rep_phone,
            rep_role=input_data.rep_role.strip() if input_data.rep_role else None,
            company_province=input_data.company_province,
            company_municipality=input_data.company_municipality,
            company_address=input_data.company_address.strip() if input_data.company_address else None,
            company_activity=input_data.company_activity.strip() if input_data.company_activity else None,
            company_phone=normalized_company_phone,
            company_email=input_data.company_email.strip() if input_data.company_email else None,
            company_website=input_data.company_website.strip() if input_data.company_website else None,
            company_latitude=lat,
            company_longitude=lng,
            geocode_verified=geocode_verified,
            geocode_source=geocode_source,
            financing_type=input_data.financing_type,
            loan_term_months=input_data.loan_term_months,
            bank_branch=input_data.bank_branch.strip() if input_data.bank_branch else None,
            bankable_dossier=enriched_dossier or input_data.bankable_dossier,
            matched_import_categories=classification["matched_import_categories"],
            commodity_tags=classification["commodity_tags"],
            hs_code=input_data.hs_code,
            promoter_type=input_data.promoter_type,
            client_company_id=input_data.client_company_id,
            vim_stage=input_data.vim_stage,
            study_tier=input_data.study_tier,
            project_mode=input_data.project_mode,
        )

        if self._strategic_insights:
            try:
                insights_payload = self._strategic_insights.generate(project)
                now_utc = datetime.now(timezone.utc)
                project = self._projects.update_strategic_insights(
                    project.id,
                    mission=insights_payload["mission"],
                    vision=insights_payload["vision"],
                    core_values=insights_payload["core_values"],
                    swot_analysis=insights_payload["swot_analysis"],
                    risk_register=insights_payload["risk_register"],
                    aipex_incentives=insights_payload["aipex_incentives"],
                    strategic_generated_at=now_utc,
                )
            except Exception:
                pass

        self._access_logs.create(
            user_id=actor.id,
            action=AccessAction.PROJECT_CREATED,
            ip_address=input_data.ip_address,
            user_agent=input_data.user_agent,
            metadata={"project_id": str(project.id), "name": project.name},
        )

        return to_project_output(project, owner=actor, actor_id=actor.id)

    def _validate(self, input_data: CreateProjectInput) -> None:
        if not input_data.name.strip():
            raise ValidationError("Nome do projeto é obrigatório")
        if not input_data.quick_mode and (not input_data.company_name or not input_data.company_name.strip()):
            raise ValidationError("Nome da empresa é obrigatório")
        if not ProjectSector.is_valid(input_data.sector):
            raise ValidationError(f"Setor inválido. Valores: {', '.join(ProjectSector.values())}")
        if not Country.is_valid(input_data.country):
            raise ValidationError(f"País inválido. Valores: {', '.join(Country.values())}")
        if not Currency.is_valid(input_data.currency):
            raise ValidationError(f"Moeda inválida. Valores: {', '.join(Currency.values())}")
        if input_data.investment_amount <= Decimal("0"):
            raise ValidationError("Montante de investimento deve ser superior a zero")
        if input_data.project_horizon_years < 1 or input_data.project_horizon_years > 50:
            raise ValidationError("Horizonte do projeto deve estar entre 1 e 50 anos")
        if input_data.discount_rate is not None and (
            input_data.discount_rate < Decimal("0")
            or input_data.discount_rate > Decimal("100")
        ):
            raise ValidationError("Taxa de desconto deve estar entre 0 e 100")
        if input_data.bank_code and not FinancingBank.is_valid(input_data.bank_code):
            raise ValidationError(
                f"Banco inválido. Valores: {', '.join(FinancingBank.values())}"
            )
        if not input_data.quick_mode:
            if not input_data.rep_full_name or not input_data.rep_full_name.strip():
                raise ValidationError("Nome do representante é obrigatório")
            if not input_data.rep_email or not input_data.rep_email.strip():
                raise ValidationError("Email do representante é obrigatório")
            if not input_data.rep_id_number or not input_data.rep_id_number.strip():
                raise ValidationError("Documento de identificação do representante é obrigatório")
            if not input_data.rep_phone or not input_data.rep_phone.strip():
                raise ValidationError("Contacto do representante é obrigatório")

        is_angola = input_data.country.upper() == "AO"
        if is_angola:
            try:
                if input_data.rep_id_number and input_data.rep_id_number.strip():
                    bi_result = self._angola.validate_bi(input_data.rep_id_number)
                    if not bi_result.valid:
                        raise ValidationError(bi_result.message)

                if input_data.rep_phone and input_data.rep_phone.strip():
                    phone_result = self._angola.validate_phone(input_data.rep_phone)
                    if not phone_result.valid:
                        raise ValidationError(phone_result.message)

                if input_data.company_phone and input_data.company_phone.strip():
                    company_phone_result = self._angola.validate_phone(
                        input_data.company_phone, optional=True
                    )
                    if not company_phone_result.valid:
                        raise ValidationError(company_phone_result.message)
            except ValueError as exc:
                raise ValidationError(str(exc)) from exc

            if input_data.company_province:
                if not is_valid_province(input_data.company_province):
                    raise ValidationError("Província da empresa é obrigatória e deve ser válida")
                if input_data.company_municipality and not is_valid_municipality(
                    input_data.company_province, input_data.company_municipality
                ):
                    raise ValidationError("Município da empresa é obrigatório e deve ser válido")
            elif not input_data.quick_mode:
                raise ValidationError("Província da empresa é obrigatória e deve ser válida")
            if not input_data.quick_mode and (
                not input_data.company_municipality
                or not is_valid_municipality(input_data.company_province or "", input_data.company_municipality)
            ):
                raise ValidationError("Município da empresa é obrigatório e deve ser válido")
        else:
            if input_data.rep_id_number and len(input_data.rep_id_number.strip()) < 4:
                raise ValidationError("Documento de identificação inválido (mínimo 4 caracteres)")
            if not input_data.quick_mode:
                if not input_data.company_province or not input_data.company_province.strip():
                    raise ValidationError("Província / Estado da entidade é obrigatório")
                if not input_data.company_municipality or not input_data.company_municipality.strip():
                    raise ValidationError("Cidade / Município da entidade é obrigatório")
        if input_data.financing_type and not FinancingType.is_valid(input_data.financing_type):
            raise ValidationError(
                f"Tipo de financiamento inválido. Valores: {', '.join(FinancingType.values())}"
            )
        if input_data.loan_term_months is not None and (
            input_data.loan_term_months < 1 or input_data.loan_term_months > 360
        ):
            raise ValidationError("Prazo do financiamento deve estar entre 1 e 360 meses")
