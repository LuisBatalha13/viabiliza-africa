from decimal import Decimal
from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request
from marshmallow import ValidationError as MarshmallowValidationError

from app.application.dto.project_dto import (
    BulkShareProjectInput,
    CreateProjectInput,
    ListProjectsInput,
    RemoveProjectShareInput,
    ShareProjectInput,
    UpdateProjectInput,
)
from app.application.use_cases.projects.project_mapper import summarize_project_spend
from app.di.container import Container
from app.domain.catalog.angola_admin_divisions import list_municipalities, list_provinces
from app.domain.catalog.vim_methodology import get_vim_metadata
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.financing_bank import FinancingBank
from app.domain.enums.financing_type import FinancingType
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.promoter_type import PromoterType
from app.domain.enums.share_permission import SharePermission
from app.domain.enums.user_role import UserRole
from app.domain.services.africa_geo_engine import compute_site_telemetry
from app.infrastructure.geocoding.location_geocoder import LocationGeocoder
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.project_schemas import (
    BulkShareProjectSchema,
    CreateProjectSchema,
    GeocodeLocationSchema,
    ShareProjectSchema,
    UpdateProjectSchema,
)
from app.presentation.serializers import to_dict


projects_bp = Blueprint("projects", __name__, url_prefix="/api/v1/projects")


def _client_meta() -> dict:
    return {
        "ip_address": request.headers.get("X-Forwarded-For", request.remote_addr),
        "user_agent": request.headers.get("User-Agent"),
    }


def _parse_pagination() -> tuple[int, int]:
    from app.domain.exceptions.domain_exceptions import ValidationError

    try:
        limit = max(1, min(int(request.args.get("limit", 20)), 100))
        offset = max(int(request.args.get("offset", 0)), 0)
    except (ValueError, TypeError) as exc:
        raise ValidationError("Parâmetros limit/offset inválidos") from exc
    return limit, offset


def _validation_error(exc: MarshmallowValidationError):
    details = exc.messages
    if isinstance(details, dict):
        parts: list[str] = []
        for field, messages in details.items():
            if isinstance(messages, (list, tuple)):
                parts.append(f"{field}: {'; '.join(str(m) for m in messages)}")
            else:
                parts.append(f"{field}: {messages}")
        message = "; ".join(parts) if parts else "Dados inválidos"
    else:
        message = str(details) if details else "Dados inválidos"
    return jsonify(
        {"error": {"code": "validation_error", "message": message, "details": details}}
    ), 400


@projects_bp.get("/metadata")
@require_auth
def get_metadata():
    """Opções para formulários do frontend (setores, países, moedas, bancos, status) em PT/EN/FR."""
    lang = (request.args.get("lang") or "pt").strip().lower()
    if lang not in ("pt", "en", "fr"):
        lang = "pt"
    return jsonify(
        {
            "language": lang,
            "languages": [
                {"value": "pt", "label": "Português"},
                {"value": "en", "label": "English"},
                {"value": "fr", "label": "Français"},
            ],
            "sectors": [
                {
                    "value": s.value,
                    "label": s.label(lang),
                    "label_pt": s.label_pt,
                    "label_en": s.label_en,
                    "label_fr": s.label_fr,
                }
                for s in ProjectSector
            ],
            "countries": [
                {
                    "value": c.value,
                    "label": c.label(lang),
                    "label_pt": c.label_pt,
                    "label_en": c.label_en,
                    "label_fr": c.label_fr,
                }
                for c in Country
            ],
            "currencies": [{"value": c.value, "label": c.value} for c in Currency],
            "statuses": [
                {
                    "value": s.value,
                    "label": s.label(lang),
                    "label_pt": s.label_pt,
                    "label_en": s.label_en,
                    "label_fr": s.label_fr,
                }
                for s in ProjectStatus
            ],
            "promoter_types": [
                {
                    "value": p.value,
                    "label": p.label(lang),
                    "label_pt": p.label_pt,
                    "label_en": p.label_en,
                    "label_fr": p.label_fr,
                }
                for p in PromoterType
            ],
            "share_permissions": [
                {"value": p.value, "label": p.value} for p in SharePermission
            ],
            "banks": [
                {
                    "value": b.value,
                    "label": b.label_pt,
                    "website": b.website,
                    "logo": b.logo_path,
                }
                for b in FinancingBank
            ],
            "provinces": list_provinces(),
            "financing_types": [
                {
                    "value": f.value,
                    "label": f.label(lang),
                    "label_pt": f.label_pt,
                    "label_en": f.label_en,
                    "label_fr": f.label_fr,
                }
                for f in FinancingType
            ],
            "deliverable_formats": [
                d.meta() for d in __import__("app.domain.enums.report_deliverable", fromlist=["ReportDeliverable"]).ReportDeliverable
            ],
            "angola_sadc_scenarios": list(
                __import__("app.domain.catalog.bankable_manual", fromlist=["ANGOLA_SADC_SCENARIOS"]).ANGOLA_SADC_SCENARIOS.values()
            ),
            "standard_horizons": [5, 10, 15],
            "discount_rate_range": [12, 18],
            "sadc_intelligence": __import__(
                "app.domain.catalog.sadc_sector_intelligence",
                fromlist=["build_sadc_metadata_payload"],
            ).build_sadc_metadata_payload(),
            "legal_asset_classes": __import__(
                "app.domain.catalog.depreciation_schedule",
                fromlist=["list_legal_asset_classes"],
            ).list_legal_asset_classes(),
            "cost_centers": __import__(
                "app.domain.catalog.cost_centers",
                fromlist=["list_cost_centers"],
            ).list_cost_centers(),
            "vim": get_vim_metadata(request.args.get("lang", "pt")),
        }
    ), 200


@projects_bp.get("/metadata/municipalities")
@require_auth
def get_municipalities():
    """Municípios por província (catálogo INE)."""
    province = request.args.get("province", "").strip()
    if not province:
        return jsonify({"error": {"code": "validation_error", "message": "province é obrigatório"}}), 400
    return jsonify({"municipalities": list_municipalities(province)}), 200


@projects_bp.post("/geocode")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def geocode_location():
    """Valida localização pan-africana (Google Maps -> OSM Nominatim -> INE/Hubs África) + Telemetria."""
    try:
        data = GeocodeLocationSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    country_code = str(data.get("country") or "AO").upper().strip()
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    geocoder = LocationGeocoder(google_maps_api_key=container.config.GOOGLE_MAPS_API_KEY)
    try:
        result = geocoder.geocode(
            country_code=country_code,
            province_code=str(data.get("province") or ""),
            municipality_code=str(data.get("municipality") or ""),
            address=data.get("address"),
        )
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400

    telemetry = (
        compute_site_telemetry(
            latitude=result.latitude,
            longitude=result.longitude,
            country_code=country_code,
            query_live_osm=True,
        )
        if data.get("include_telemetry", True)
        else None
    )

    return jsonify(
        {
            "latitude": str(result.latitude),
            "longitude": str(result.longitude),
            "formatted_address": result.formatted_address,
            "source": result.source,
            "verified": result.verified,
            "telemetry": telemetry,
        }
    ), 200


@projects_bp.post("")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def create_project():
    """UC06 — Criar novo projeto."""
    try:
        data = CreateProjectSchema().load(request.get_json() or {})
        CreateProjectSchema.validate_location(data)
    except MarshmallowValidationError as exc:
        if isinstance(exc.messages, str):
            return jsonify({"error": {"code": "validation_error", "message": exc.messages}}), 400
        return _validation_error(exc)

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.create_project_use_case.execute(
        CreateProjectInput(
            actor_id=g.current_user.id,
            name=data["name"],
            description=data.get("description"),
            company_name=data.get("company_name") or data["name"],
            company_tax_id=data.get("company_tax_id"),
            sector=data["sector"],
            country=data["country"],
            currency=data["currency"],
            investment_amount=Decimal(str(data["investment_amount"])),
            project_horizon_years=data.get("project_horizon_years", 5),
            discount_rate=(
                Decimal(str(data["discount_rate"])) if data.get("discount_rate") is not None else None
            ),
            bank_code=data.get("bank_code"),
            bank_rate_label=data.get("bank_rate_label"),
            bank_rate_source_url=data.get("bank_rate_source_url"),
            rep_full_name=data.get("rep_full_name"),
            rep_email=data.get("rep_email"),
            rep_id_number=data.get("rep_id_number"),
            rep_phone=data.get("rep_phone"),
            rep_role=data.get("rep_role"),
            company_province=data.get("company_province"),
            company_municipality=data.get("company_municipality"),
            company_address=data.get("company_address"),
            company_activity=data.get("company_activity"),
            company_phone=data.get("company_phone"),
            company_email=data.get("company_email"),
            company_website=data.get("company_website"),
            company_latitude=(
                Decimal(str(data["company_latitude"]))
                if data.get("company_latitude") is not None
                else None
            ),
            company_longitude=(
                Decimal(str(data["company_longitude"]))
                if data.get("company_longitude") is not None
                else None
            ),
            geocode_verified=bool(data.get("geocode_verified", False)),
            geocode_source=data.get("geocode_source"),
            financing_type=data.get("financing_type"),
            loan_term_months=data.get("loan_term_months"),
            bank_branch=data.get("bank_branch"),
            bankable_dossier=data.get("bankable_dossier"),
            matched_import_categories=data.get("matched_import_categories"),
            commodity_tags=data.get("commodity_tags"),
            hs_code=data.get("hs_code"),
            promoter_type=data.get("promoter_type", "private_corporate"),
            client_company_id=data.get("client_company_id"),
            vim_stage=data.get("vim_stage"),
            study_tier=data.get("study_tier"),
            project_mode=data.get("project_mode"),
            quick_mode=bool(data.get("quick_mode", False)),
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 201


@projects_bp.get("")
@require_auth
def list_projects():
    """UC07 — Listar projetos com filtros."""
    limit, offset = _parse_pagination()
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.list_projects_use_case.execute(
        ListProjectsInput(
            actor_id=g.current_user.id,
            status=request.args.get("status"),
            country=request.args.get("country"),
            sector=request.args.get("sector"),
            search=request.args.get("search"),
            limit=limit,
            offset=offset,
        )
    )
    return jsonify(to_dict(result)), 200


@projects_bp.get("/<uuid:project_id>")
@require_auth
def get_project(project_id: UUID):
    """UC10 — Detalhes do projeto."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.get_project_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(to_dict(result)), 200


@projects_bp.patch("/<uuid:project_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def update_project(project_id: UUID):
    """UC08 — Editar projeto."""
    try:
        data = UpdateProjectSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.update_project_use_case.execute(
        UpdateProjectInput(
            actor_id=g.current_user.id,
            project_id=project_id,
            name=data.get("name"),
            description=data.get("description"),
            company_name=data.get("company_name"),
            company_tax_id=data.get("company_tax_id"),
            sector=data.get("sector"),
            country=data.get("country"),
            currency=data.get("currency"),
            investment_amount=(
                Decimal(str(data["investment_amount"]))
                if data.get("investment_amount") is not None
                else None
            ),
            project_horizon_years=data.get("project_horizon_years"),
            discount_rate=(
                Decimal(str(data["discount_rate"]))
                if data.get("discount_rate") is not None
                else None
            ),
            bank_code=data.get("bank_code"),
            bank_rate_label=data.get("bank_rate_label"),
            bank_rate_source_url=data.get("bank_rate_source_url"),
            rep_full_name=data.get("rep_full_name"),
            rep_email=data.get("rep_email"),
            rep_id_number=data.get("rep_id_number"),
            rep_phone=data.get("rep_phone"),
            rep_role=data.get("rep_role"),
            company_province=data.get("company_province"),
            company_municipality=data.get("company_municipality"),
            company_address=data.get("company_address"),
            company_activity=data.get("company_activity"),
            company_phone=data.get("company_phone"),
            company_email=data.get("company_email"),
            company_website=data.get("company_website"),
            company_latitude=(
                Decimal(str(data["company_latitude"]))
                if data.get("company_latitude") is not None
                else None
            ),
            company_longitude=(
                Decimal(str(data["company_longitude"]))
                if data.get("company_longitude") is not None
                else None
            ),
            geocode_verified=data.get("geocode_verified"),
            geocode_source=data.get("geocode_source"),
            financing_type=data.get("financing_type"),
            loan_term_months=data.get("loan_term_months"),
            bank_branch=data.get("bank_branch"),
            bankable_dossier=data.get("bankable_dossier"),
            matched_import_categories=data.get("matched_import_categories"),
            commodity_tags=data.get("commodity_tags"),
            hs_code=data.get("hs_code"),
            promoter_type=data.get("promoter_type"),
            client_company_id=data.get("client_company_id"),
            vim_stage=data.get("vim_stage"),
            study_tier=data.get("study_tier"),
            project_mode=data.get("project_mode"),
            quick_mode=bool(data["quick_mode"]) if "quick_mode" in data else False,
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@projects_bp.delete("/<uuid:project_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def delete_project(project_id: UUID):
    """UC09 — Excluir projeto (soft delete)."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.delete_project_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        **_client_meta(),
    )
    return jsonify(result), 200


@projects_bp.get("/sector-templates")
@require_auth
def list_sector_templates():
    """Catálogo declarativo de templates operacionais sectoriais (Fase 4)."""
    from dataclasses import asdict
    from app.domain.catalog.sector_templates import SectorTemplateRegistry

    return jsonify(
        {
            "templates": [asdict(t) for t in SectorTemplateRegistry.list_templates()],
        }
    ), 200


@projects_bp.get("/sector-templates/<string:sector>")
@require_auth
def get_sector_template(sector: str):
    """Template operacional dinâmico para um sector específico."""
    from app.domain.catalog.sector_templates import SectorTemplateRegistry

    currency = request.args.get("currency", "AOA")
    language = request.args.get("lang", "pt")
    country = request.args.get("country", "AO")
    return jsonify(
        SectorTemplateRegistry.serialize(
            sector, currency=currency, language=language, country=country
        )
    ), 200


@projects_bp.get("/<uuid:project_id>/sector-profile")
@require_auth
def get_sector_profile(project_id: UUID):
    """Perfil setorial — módulo, casos de uso, catálogo e benchmarks."""
    language = request.args.get("lang", "pt")
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.get_sector_profile_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        language=language,
    )
    return jsonify(result), 200


@projects_bp.post("/<uuid:project_id>/strategic-insights")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def generate_strategic_insights(project_id: UUID):
    """Gerar Missão, Visão, Valores, SWOT, riscos e incentivos AIPEX."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.generate_strategic_insights_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(result), 201


def _build_dossier_response(container: Container, project, dossier_raw: dict | None, *, actor_id: UUID) -> dict:
    from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics, merge_bankable_dossier
    from app.domain.catalog.sector_kpis import compute_sector_specific_kpis

    sector_val = project.sector.value if hasattr(project.sector, "value") else str(project.sector)
    analyses = container.analysis_repository.find_by_project(project.id, limit=1)
    latest = analyses[0] if analyses else None
    assump = container.assumptions_repository.find_by_project(project.id) if container.assumptions_repository else None
    items = container.cost_item_repository.find_by_project(project.id)
    cost_item_dicts = [
        {"type": i.item_type.value, "category": i.category, "description": i.description, "total": str(i.total_amount)}
        for i in items
    ]
    cf = latest.cash_flows if latest else {}
    summary = (latest.indicators or {}).get("summary", {}) if latest and isinstance(latest.indicators, dict) else {}
    merged = merge_bankable_dossier(sector_val, dossier_raw, province=project.company_province)
    diagnostics = compute_bankable_diagnostic_metrics(
        sector=sector_val,
        dossier=merged,
        cash_flows=cf,
        indicators_summary=summary,
        assumptions=assump,
        cost_items=cost_item_dicts,
        province=project.company_province,
    )
    op_drivers = (assump or {}).get("operational_drivers") if isinstance(assump, dict) else None
    sector_kpis = compute_sector_specific_kpis(
        sector_val,
        op_drivers,
        cash_flows=cf,
        indicators_summary=summary,
        currency=project.currency.value if hasattr(project.currency, "value") else str(project.currency),
    )
    return {
        "project_id": str(project.id),
        "sector": sector_val,
        "dossier": merged,
        "diagnostics": diagnostics,
        "sector_kpis": sector_kpis,
    }


@projects_bp.get("/<uuid:project_id>/bankable-dossier")
@require_auth
def get_bankable_dossier(project_id: UUID):
    """Dossiê bancável A–F (Comercial, Técnica, Operacional, Financeira, Governação, ESG + 13 Capítulos)."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    ctx = container.project_context_resolver.resolve(g.current_user.id, project_id)
    if not container.project_access_policy.can_view(ctx.actor, ctx.project, is_shared=ctx.is_shared):
        return jsonify({"error": {"code": "forbidden", "message": "Sem permissão para aceder ao dossiê"}}), 403
    return jsonify(_build_dossier_response(container, ctx.project, ctx.project.bankable_dossier, actor_id=g.current_user.id)), 200


@projects_bp.put("/<uuid:project_id>/bankable-dossier")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def update_bankable_dossier(project_id: UUID):
    """Guardar/actualizar o diagnóstico bancável A–F, Governação & ESG do projecto."""
    from app.domain.catalog.bankable_manual import merge_bankable_dossier

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    ctx = container.project_context_resolver.resolve(g.current_user.id, project_id)
    is_admin = g.current_user.role == UserRole.ADMIN
    is_owner = ctx.project.owner_id == g.current_user.id
    if not (is_admin or is_owner):
        return jsonify({"error": {"code": "forbidden", "message": "Apenas o promotor ou administrador podem editar o dossiê"}}), 403
    payload = request.get_json() or {}
    raw_dossier = payload.get("dossier") if isinstance(payload.get("dossier"), dict) else payload
    if not isinstance(raw_dossier, dict):
        return jsonify({"error": {"code": "validation_error", "message": "Formato inválido para bankable_dossier"}}), 400
    sector_val = ctx.project.sector.value if hasattr(ctx.project.sector, "value") else str(ctx.project.sector)
    merged = merge_bankable_dossier(sector_val, raw_dossier, province=ctx.project.company_province)
    updated = container.project_repository.update(project_id, bankable_dossier=merged)
    return jsonify(_build_dossier_response(container, updated, updated.bankable_dossier, actor_id=g.current_user.id)), 200


@projects_bp.post("/<uuid:project_id>/shares")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def share_project(project_id: UUID):
    """UC11 — Partilhar projeto."""
    try:
        data = ShareProjectSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.share_project_use_case.execute(
        ShareProjectInput(
            actor_id=g.current_user.id,
            project_id=project_id,
            user_email=data["user_email"],
            permission=data.get("permission", "view"),
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 201


@projects_bp.post("/<uuid:project_id>/shares/bulk")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def bulk_share_project(project_id: UUID):
    """UC11B — Partilha em lote para turmas académicas ou comités PPP."""
    try:
        data = BulkShareProjectSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.bulk_share_project_use_case.execute(
        BulkShareProjectInput(
            actor_id=g.current_user.id,
            project_id=project_id,
            emails=data["emails"],
            permission=data.get("permission", "view"),
            job_title=data.get("job_title"),
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@projects_bp.get("/<uuid:project_id>/shares")
@require_auth
def list_project_shares(project_id: UUID):
    """Listar colaboradores do projeto."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.list_project_shares_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(to_dict(result)), 200


@projects_bp.delete("/<uuid:project_id>/shares/<uuid:user_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def remove_project_share(project_id: UUID, user_id: UUID):
    """Remover partilha de projeto."""
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.remove_project_share_use_case.execute(
        RemoveProjectShareInput(
            actor_id=g.current_user.id,
            project_id=project_id,
            target_user_id=user_id,
            **_client_meta(),
        )
    )
    return jsonify(result), 200


@projects_bp.get("/<uuid:project_id>/billing-integration")
@require_auth
def get_billing_integration(project_id: UUID):
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.get_project_billing_integration_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(result), 200


@projects_bp.post("/<uuid:project_id>/billing-integration")
@require_auth
def configure_billing_integration(project_id: UUID):
    data = request.get_json() or {}
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.configure_project_billing_integration_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        erp_label=str(data.get("erp_label", "")),
    )
    return jsonify(result), 201


@projects_bp.post("/<uuid:project_id>/billing-integration/regenerate-key")
@require_auth
def regenerate_billing_api_key(project_id: UUID):
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.regenerate_project_billing_api_key_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(result), 200


@projects_bp.post("/<uuid:project_id>/billing-integration/sync")
@require_auth
def sync_billing_integration(project_id: UUID):
    data = request.get_json() or {}
    payload = data.get("payload") or data
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.sync_project_billing_integration_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        payload=payload if isinstance(payload, dict) else {},
    )
    return jsonify(result), 200


@projects_bp.get("/vim/metadata")
@require_auth
def get_vim_framework_metadata():
    """Metadados oficiais VIM® (7 Estágios, Stage-Gates UNIDO, Modos e Classes VIRI®)."""
    lang = request.args.get("lang", "pt")
    return jsonify(get_vim_metadata(lang)), 200


@projects_bp.get("/<uuid:project_id>/vim/assessment")
@require_auth
def get_project_vim_assessment(project_id: UUID):
    """Diagnóstico unificado VIM® & Índice VIRI® para o projecto."""
    lang = request.args.get("lang", "pt")
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.get_vim_assessment_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        language=lang,
    )
    return jsonify(to_dict(result)), 200


@projects_bp.post("/<uuid:project_id>/vim/opportunity-profile")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def generate_project_opportunity_profile(project_id: UUID):
    """Gera e persiste o Perfil de Oportunidade & Concept Note (VIM-OPP · UNIDO ±30%)."""
    data = request.get_json(silent=True) or {}
    lang = str(data.get("lang") or request.args.get("lang") or "pt")
    container: Container = projects_bp.container  # type: ignore[attr-defined]
    result = container.generate_opportunity_profile_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        language=lang,
        set_opportunity_tier=bool(data.get("set_opportunity_tier", False)),
        advance_stage=bool(data.get("advance_stage", False)),
    )
    return jsonify(to_dict(result)), 200


@projects_bp.get("/<uuid:project_id>/historical-financials/template.xlsx")
@require_auth
def download_project_historical_template(project_id: UUID):
    """Descarrega modelo Excel (2021–2025) para empresas em expansão (Brownfield)."""
    from app.infrastructure.excel.ipo_financial_importer import (
        generate_historical_financials_template,
    )

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    ctx = container.project_context_resolver.resolve(g.current_user.id, project_id)
    currency = ctx.project.currency.value if ctx.project.currency else "AOA"
    payload = generate_historical_financials_template(currency=currency)
    return Response(
        payload,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="historico_brownfield_{currency}.xlsx"'},
    )


@projects_bp.post("/<uuid:project_id>/historical-financials/import")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def import_project_historical_financials(project_id: UUID):
    """Importa histórico financeiro plurianual (1–8 anos) de Excel/CSV para projecto Brownfield."""
    from app.infrastructure.excel.ipo_financial_importer import (
        parse_historical_financials_file,
    )

    container: Container = projects_bp.container  # type: ignore[attr-defined]
    ctx = container.project_context_resolver.resolve(g.current_user.id, project_id)
    container.project_context_resolver.require_ingest(ctx)

    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro em falta"}}), 400
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    file = request.files["file"]
    try:
        raw_bytes = read_upload_bounded(file, max_bytes=8 * 1024 * 1024)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    years = parse_historical_financials_file(file.filename or "historico.xlsx", raw_bytes)
    latest = years[-1] if years else {}
    return (
        jsonify(
            {
                "historical_years": years,
                "years_count": len(years),
                "latest_summary": {
                    "year": latest.get("year"),
                    "historical_revenue": latest.get("revenue", 0),
                    "historical_opex": latest.get("opex", 0),
                    "historical_ebitda": latest.get("ebitda", 0),
                    "historical_assets": latest.get("total_assets", 0),
                    "existing_debt": latest.get("debt_total", 0),
                    "existing_equity": latest.get("equity", 0),
                    "existing_cash": latest.get("cash", 0),
                },
            }
        ),
        200,
    )
