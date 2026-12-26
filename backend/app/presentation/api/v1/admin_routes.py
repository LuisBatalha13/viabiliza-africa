from datetime import datetime
from uuid import UUID

from flask import Blueprint, g, jsonify, request
from marshmallow import ValidationError as MarshmallowValidationError

from app.application.dto.auth_dto import (
    ApproveUserInput,
    ExtendUserAccessInput,
    UpdateUserInput,
    UpdateUserRoleInput,
)
from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.api.input_parsers import parse_iso_datetime_param, parse_uuid_param
from app.presentation.decorators.rbac import require_roles
from app.presentation.schemas.admin_config_schemas import (
    AssignSubscriptionSchema,
    CreateBudgetTemplateSchema,
    CreateScrapingSourceSchema,
    CreateSubscriptionPlanSchema,
    UpdateBudgetTemplateSchema,
    UpdateIntegrationSchema,
    UpdateScrapingSourceSchema,
    UpdateSubscriptionPlanSchema,
    UpdateSubscriptionStatusSchema,
)
from app.presentation.schemas.auth_schemas import (
    ApproveUserSchema,
    ExtendUserAccessSchema,
    UpdateUserRoleSchema,
    UpdateUserSchema,
)
from app.presentation.serializers import to_dict


admin_bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


from app.domain.exceptions.domain_exceptions import ValidationError


def _client_meta() -> dict:
    return {
        "ip_address": request.remote_addr,
        "user_agent": request.headers.get("User-Agent"),
    }


def _parse_pagination() -> tuple[int, int]:
    raw_limit = request.args.get("limit", "50")
    raw_offset = request.args.get("offset", "0")
    try:
        parsed_limit = int(raw_limit)
        parsed_offset = int(raw_offset)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Parâmetros 'limit' e 'offset' devem ser números inteiros válidos.") from exc
    limit = max(1, min(parsed_limit, 100))
    offset = max(parsed_offset, 0)
    return limit, offset


@admin_bp.get("/users")
@require_roles(UserRole.ADMIN)
def list_users():
    """Listar utilizadores (UC01/UC04)."""
    limit, offset = _parse_pagination()
    role = request.args.get("role")
    is_active_param = request.args.get("is_active")
    is_active = None
    if is_active_param is not None:
        is_active = is_active_param.lower() in ("true", "1", "yes")

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_users_use_case.execute(
        admin_user_id=g.current_user.id,
        role=role,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )
    return jsonify(to_dict(result)), 200


@admin_bp.get("/users/<uuid:user_id>")
@require_roles(UserRole.ADMIN)
def get_user(user_id: UUID):
    """Detalhes de um utilizador."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.get_user_use_case.execute(
        admin_user_id=g.current_user.id,
        target_user_id=user_id,
    )
    return jsonify(to_dict(result)), 200


@admin_bp.patch("/users/<uuid:user_id>")
@require_roles(UserRole.ADMIN)
def update_user(user_id: UUID):
    """UC04 — Editar utilizador (perfil, nome, estado)."""
    try:
        data = UpdateUserSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_user_use_case.execute(
        UpdateUserInput(
            target_user_id=user_id,
            admin_user_id=g.current_user.id,
            full_name=data.get("full_name"),
            role=data.get("role"),
            bank_code=data.get("bank_code"),
            is_active=data.get("is_active"),
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@admin_bp.post("/users/<uuid:user_id>/approve")
@require_roles(UserRole.ADMIN)
def approve_user(user_id: UUID):
    """Aprovar registo pendente — activar, plano e prazo."""
    try:
        data = ApproveUserSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.approve_user_use_case.execute(
        ApproveUserInput(
            admin_user_id=g.current_user.id,
            target_user_id=user_id,
            role=data.get("role"),
            plan_id=data.get("plan_id"),
            access_days=data.get("access_days"),
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@admin_bp.post("/users/<uuid:user_id>/extend-access")
@require_roles(UserRole.ADMIN)
def extend_user_access(user_id: UUID):
    """Renovar plano e prazo de acesso de um analista."""
    try:
        data = ExtendUserAccessSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.extend_user_access_use_case.execute(
        ExtendUserAccessInput(
            admin_user_id=g.current_user.id,
            target_user_id=user_id,
            plan_id=data["plan_id"],
            access_days=data["access_days"],
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@admin_bp.patch("/users/<uuid:user_id>/role")
@require_roles(UserRole.ADMIN)
def update_user_role(user_id: UUID):
    """UC04 — Atribuir ou revogar perfil de acesso."""
    try:
        data = UpdateUserRoleSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_user_role_use_case.execute(
        UpdateUserRoleInput(
            target_user_id=user_id,
            role=data["role"],
            bank_code=data.get("bank_code"),
            admin_user_id=g.current_user.id,
            **_client_meta(),
        )
    )
    return jsonify(to_dict(result)), 200


@admin_bp.get("/access-logs")
@require_roles(UserRole.ADMIN)
def get_access_logs():
    """UC05 — Ver log de acessos."""
    limit, offset = _parse_pagination()
    user_id_param = request.args.get("user_id")
    action = request.args.get("action")
    from_date_param = request.args.get("from_date")
    to_date_param = request.args.get("to_date")

    from_date = parse_iso_datetime_param(from_date_param, "from_date")
    to_date = parse_iso_datetime_param(to_date_param, "to_date")
    user_id = parse_uuid_param(user_id_param, "user_id")

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.get_access_logs_use_case.execute(
        admin_user_id=g.current_user.id,
        user_id=user_id,
        action=action,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )
    return jsonify(to_dict(result)), 200


# ---------------------------------------------------------------------------
# Módulo 7 — Administração e Configuração
# ---------------------------------------------------------------------------


@admin_bp.get("/customers")
@require_roles(UserRole.ADMIN)
def list_admin_customers():
    limit, offset = _parse_pagination()
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_admin_customers_use_case.execute(
        actor_id=g.current_user.id, limit=limit, offset=offset
    )
    return jsonify(result), 200


@admin_bp.post("/plans/sync-catalog")
@require_roles(UserRole.ADMIN)
def sync_plans_catalog():
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.sync_subscription_plans_use_case.execute(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.get("/commercial/promotion")
@require_roles(UserRole.ADMIN)
def get_pricing_promotion():
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.manage_pricing_promotion_use_case.get_status(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.get("/commercial/promotion/overview")
@require_roles(UserRole.ADMIN)
def get_pricing_promotion_overview():
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.manage_pricing_promotion_use_case.get_overview(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.post("/commercial/promotion/activate")
@require_roles(UserRole.ADMIN)
def activate_pricing_promotion():
    body = request.get_json(silent=True) or {}
    duration = int(body.get("duration_months") or 3)
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.manage_pricing_promotion_use_case.activate(
        actor_id=g.current_user.id,
        duration_months=duration,
    )
    return jsonify(result), 200


@admin_bp.post("/commercial/promotion/deactivate")
@require_roles(UserRole.ADMIN)
def deactivate_pricing_promotion():
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.manage_pricing_promotion_use_case.deactivate(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.get("/billing/overview")
@require_roles(UserRole.ADMIN)
def billing_overview():
    """Resumo financeiro: subscrições, pagamentos, utilizadores."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.get_billing_overview_use_case.execute(actor_id=g.current_user.id)
    scraping = container.list_scraping_sources_admin_use_case.execute(actor_id=g.current_user.id)
    integrations = container.list_integrations_use_case.execute(actor_id=g.current_user.id)
    templates = container.list_budget_templates_use_case.execute(actor_id=g.current_user.id)
    plans = container.list_subscription_plans_use_case.execute(actor_id=g.current_user.id)
    audit = container.get_global_audit_trail_use_case.execute(
        actor_id=g.current_user.id, limit=1, offset=0
    )
    result["system"] = {
        "scraping_sources": scraping["total"],
        "integrations": integrations["total"],
        "budget_templates": templates["total"],
        "subscription_plans": plans["total"],
        "audit_records": audit["total"],
    }
    return jsonify(result), 200


@admin_bp.get("/payments")
@require_roles(UserRole.ADMIN)
def list_admin_payments():
    limit, offset = _parse_pagination()
    status = request.args.get("status")
    user_id_param = request.args.get("user_id")
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_admin_payments_use_case.execute(
        actor_id=g.current_user.id,
        status=status,
        user_id=parse_uuid_param(user_id_param, "user_id"),
        limit=limit,
        offset=offset,
    )
    return jsonify(result), 200


@admin_bp.get("/settings/overview")
@require_roles(UserRole.ADMIN)
def settings_overview():
    """Resumo de todas as configurações do sistema."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    scraping = container.list_scraping_sources_admin_use_case.execute(actor_id=g.current_user.id)
    integrations = container.list_integrations_use_case.execute(actor_id=g.current_user.id)
    templates = container.list_budget_templates_use_case.execute(actor_id=g.current_user.id)
    plans = container.list_subscription_plans_use_case.execute(actor_id=g.current_user.id)
    return jsonify(
        {
            "scraping_sources": scraping["total"],
            "integrations": integrations["total"],
            "budget_templates": templates["total"],
            "subscription_plans": plans["total"],
        }
    ), 200


@admin_bp.get("/scraping-sources")
@require_roles(UserRole.ADMIN)
def list_scraping_sources_admin():
    """UC35 — Listar fontes de scraping."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_scraping_sources_admin_use_case.execute(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.post("/scraping-sources")
@require_roles(UserRole.ADMIN)
def create_scraping_source():
    """UC35 — Adicionar fonte de scraping."""
    try:
        data = CreateScrapingSourceSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.create_scraping_source_use_case.execute(
        actor_id=g.current_user.id, **data
    )
    return jsonify(result), 201


@admin_bp.patch("/scraping-sources/<uuid:source_id>")
@require_roles(UserRole.ADMIN)
def update_scraping_source(source_id: UUID):
    """UC35 — Actualizar fonte de scraping."""
    try:
        data = UpdateScrapingSourceSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_scraping_source_use_case.execute(
        actor_id=g.current_user.id, source_id=source_id, **data
    )
    return jsonify(result), 200


@admin_bp.delete("/scraping-sources/<uuid:source_id>")
@require_roles(UserRole.ADMIN)
def delete_scraping_source(source_id: UUID):
    """UC35 — Remover fonte de scraping."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.delete_scraping_source_use_case.execute(
        actor_id=g.current_user.id, source_id=source_id
    )
    return jsonify(result), 200


@admin_bp.get("/integrations")
@require_roles(UserRole.ADMIN)
def list_integrations():
    """UC36 — Listar integrações."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_integrations_use_case.execute(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.get("/integrations/<integration_key>")
@require_roles(UserRole.ADMIN)
def get_integration(integration_key: str):
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.get_integration_use_case.execute(
        actor_id=g.current_user.id, integration_key=integration_key
    )
    return jsonify(result), 200


@admin_bp.patch("/integrations/<integration_key>")
@require_roles(UserRole.ADMIN)
def update_integration(integration_key: str):
    """UC36 — Configurar credenciais de integração."""
    try:
        data = UpdateIntegrationSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_integration_use_case.execute(
        actor_id=g.current_user.id,
        integration_key=integration_key,
        settings=data["settings"],
        is_active=data.get("is_active", True),
    )
    return jsonify(result), 200


@admin_bp.post("/integrations/<integration_key>/test")
@require_roles(UserRole.ADMIN)
def test_integration(integration_key: str):
    """UC36 — Testar ligação à API."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.test_integration_use_case.execute(
        actor_id=g.current_user.id, integration_key=integration_key
    )
    return jsonify(result), 200


@admin_bp.get("/budget-templates")
@require_roles(UserRole.ADMIN)
def list_budget_templates():
    """UC37 — Listar templates."""
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_budget_templates_use_case.execute(actor_id=g.current_user.id)
    return jsonify(result), 200


@admin_bp.post("/budget-templates")
@require_roles(UserRole.ADMIN)
def create_budget_template():
    """UC37 — Criar template."""
    try:
        data = CreateBudgetTemplateSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.create_budget_template_use_case.execute(
        actor_id=g.current_user.id, **data
    )
    return jsonify(result), 201


@admin_bp.patch("/budget-templates/<uuid:template_id>")
@require_roles(UserRole.ADMIN)
def update_budget_template(template_id: UUID):
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    try:
        data = UpdateBudgetTemplateSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    result = container.update_budget_template_use_case.execute(
        actor_id=g.current_user.id, template_id=template_id, **data
    )
    return jsonify(result), 200


@admin_bp.post("/budget-templates/<uuid:template_id>/set-default")
@require_roles(UserRole.ADMIN)
def set_default_budget_template(template_id: UUID):
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.set_default_budget_template_use_case.execute(
        actor_id=g.current_user.id, template_id=template_id
    )
    return jsonify(result), 200


@admin_bp.delete("/budget-templates/<uuid:template_id>")
@require_roles(UserRole.ADMIN)
def delete_budget_template(template_id: UUID):
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.delete_budget_template_use_case.execute(
        actor_id=g.current_user.id, template_id=template_id
    )
    return jsonify(result), 200


@admin_bp.get("/audit-trail")
@require_roles(UserRole.ADMIN)
def get_global_audit_trail():
    """UC38 — Auditoria completa (todos os projectos)."""
    limit, offset = _parse_pagination()
    project_id_param = request.args.get("project_id")
    actor_param = request.args.get("actor_id")
    entity_type = request.args.get("entity_type")
    action = request.args.get("action")
    from_date_param = request.args.get("from_date")
    to_date_param = request.args.get("to_date")

    from_date = parse_iso_datetime_param(from_date_param, "from_date")
    to_date = parse_iso_datetime_param(to_date_param, "to_date")

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.get_global_audit_trail_use_case.execute(
        actor_id=g.current_user.id,
        project_id=parse_uuid_param(project_id_param, "project_id"),
        filter_actor_id=parse_uuid_param(actor_param, "actor_id"),
        entity_type=entity_type,
        action=action,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset,
    )
    return jsonify(to_dict(result)), 200


@admin_bp.get("/plans")
@require_roles(UserRole.ADMIN)
def list_subscription_plans():
    """UC39 — Listar planos."""
    active_only = request.args.get("active_only", "false").lower() in ("true", "1")
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_subscription_plans_use_case.execute(
        actor_id=g.current_user.id, active_only=active_only
    )
    return jsonify(result), 200


@admin_bp.post("/plans")
@require_roles(UserRole.ADMIN)
def create_subscription_plan():
    try:
        data = CreateSubscriptionPlanSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.create_subscription_plan_use_case.execute(
        actor_id=g.current_user.id, **data
    )
    return jsonify(result), 201


@admin_bp.patch("/plans/<uuid:plan_id>")
@require_roles(UserRole.ADMIN)
def update_subscription_plan(plan_id: UUID):
    try:
        data = UpdateSubscriptionPlanSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_subscription_plan_use_case.execute(
        actor_id=g.current_user.id, plan_id=plan_id, **data
    )
    return jsonify(result), 200


@admin_bp.delete("/plans/<uuid:plan_id>")
@require_roles(UserRole.ADMIN)
def delete_subscription_plan(plan_id: UUID):
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.delete_subscription_plan_use_case.execute(
        actor_id=g.current_user.id, plan_id=plan_id
    )
    return jsonify(result), 200


@admin_bp.get("/subscriptions")
@require_roles(UserRole.ADMIN)
def list_user_subscriptions():
    limit, offset = _parse_pagination()
    user_id_param = request.args.get("user_id")
    status = request.args.get("status")
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.list_user_subscriptions_use_case.execute(
        actor_id=g.current_user.id,
        user_id=parse_uuid_param(user_id_param, "user_id"),
        status=status,
        limit=limit,
        offset=offset,
    )
    return jsonify(to_dict(result)), 200


@admin_bp.post("/subscriptions")
@require_roles(UserRole.ADMIN)
def assign_user_subscription():
    try:
        data = AssignSubscriptionSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.assign_user_subscription_use_case.execute(
        actor_id=g.current_user.id,
        user_id=data["user_id"],
        plan_id=data["plan_id"],
        status=data.get("status", "active"),
        ends_at=data.get("ends_at"),
    )
    return jsonify(to_dict(result)), 201


@admin_bp.patch("/subscriptions/<uuid:subscription_id>")
@require_roles(UserRole.ADMIN)
def update_user_subscription(subscription_id: UUID):
    try:
        data = UpdateSubscriptionStatusSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    result = container.update_user_subscription_status_use_case.execute(
        actor_id=g.current_user.id,
        subscription_id=subscription_id,
        status=data["status"],
    )
    return jsonify(to_dict(result)), 200


@admin_bp.get("/error-telemetry")
@require_roles(UserRole.ADMIN)
def list_error_telemetry():
    """Computador de Bordo — lista erros encontrados por clientes/escritórios + diagnóstico & correcção sugerida."""
    limit, offset = _parse_pagination()
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    res = container.error_telemetry_repository.list_events(
        status=request.args.get("status") or "open",
        module=request.args.get("module") or "all",
        severity=request.args.get("severity") or "all",
        search=request.args.get("search"),
        limit=limit,
        offset=offset,
    )
    return jsonify(res), 200


@admin_bp.patch("/error-telemetry/<uuid:error_id>")
@require_roles(UserRole.ADMIN)
def update_error_telemetry_status(error_id: UUID):
    """Marca um incidente como resolvido, ignorado ou reabre-o com nota de suporte."""
    body = request.get_json(silent=True) or {}
    next_status = str(body.get("status") or "resolved").strip().lower()
    note = body.get("resolution_note")
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    updated = container.error_telemetry_repository.update_status(
        error_id,
        status=next_status,
        resolved_by=g.current_user.id,
        resolution_note=str(note) if note is not None else None,
    )
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Incidente não encontrado"}}), 404
    return jsonify({"item": updated}), 200


@admin_bp.get("/price-observatory/overview")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_overview():
    """Observatório Pan-Africano de Preços (SQL 079) — resumo, raw, canónicos e estado das APIs."""
    from app.application.services.price_observatory_service import get_price_observatory_overview

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    limit = max(1, min(int(request.args.get("limit") or 50), 100))
    data = get_price_observatory_overview(
        sb,
        country=request.args.get("country"),
        status=request.args.get("status"),
        source_id=request.args.get("source_id"),
        limit=limit,
    )
    return jsonify(data), 200


@admin_bp.post("/price-observatory/collect")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_collect():
    """Dispara recolha manual (Apify Jumia / ReefAPI) com diagnóstico imediato e persistência SQL 079."""
    from app.application.services.price_observatory_service import collect_prices_for_observatory

    body = request.get_json(silent=True) or {}
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    res = collect_prices_for_observatory(
        sb,
        provider=str(body.get("provider") or "reef_api"),
        country=str(body.get("country") or "NG"),
        query=str(body.get("query") or ""),
        max_items=int(body.get("max_items") or 20),
        endpoint_path=str(body.get("endpoint_path") or ""),
        engine=str(body.get("engine") or "jumia"),
    )
    status_code = 200 if res.get("ok") else (400 if res.get("configured", True) else 503)
    return jsonify(res), status_code


@admin_bp.get("/price-observatory/basket")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_basket():
    """Resumo da cesta multi-sector (Primário → Quaternário) e estimativa de créditos ReefAPI."""
    from app.domain.catalog.price_collection_basket import get_basket_summary

    return jsonify(get_basket_summary()), 200


@admin_bp.post("/price-observatory/run-basket")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_run_basket():
    """Executa recolha em lote controlada via ReefAPI (máx. 8 queries/chamada) para o SQL 079/080."""
    from app.application.services.price_observatory_service import run_price_basket_batch

    body = request.get_json(silent=True) or {}
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    res = run_price_basket_batch(
        sb,
        macro_sector=body.get("macro_sector"),
        engine=body.get("engine"),
        country=body.get("country"),
        max_queries=int(body.get("max_queries") or 4),
        offset=int(body.get("offset") or 0),
        max_items_per_query=int(body.get("max_items_per_query") or 20),
    )
    return jsonify(res), (200 if res.get("ok") else 400)


@admin_bp.get("/price-observatory/coverage")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_coverage():
    """Cobertura real por Macro-Sector (Primário -> Quaternário) e por País SADC/África rumo aos 10.000+ itens."""
    from app.application.services.price_bulk_ingestion_service import get_sector_country_coverage

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    return jsonify(get_sector_country_coverage(sb)), 200


@admin_bp.get("/price-observatory/template.csv")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_template_csv():
    """Devolve modelo CSV (4 sectores) para importação em massa no Observatório de Preços."""
    from flask import Response
    from app.application.services.price_bulk_ingestion_service import generate_price_import_template_csv

    csv_text = generate_price_import_template_csv()
    return Response(
        csv_text.encode("utf-8-sig"),
        status=200,
        headers={
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": 'attachment; filename="viabiliza-price-observatory-template.csv"',
        },
    )


@admin_bp.post("/price-observatory/import-bulk")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_import_bulk():
    """Importa em massa Excel/CSV (até 5.000 linhas) com normalização de unidade, FX USD-pivot e quarentena IQR."""
    from app.application.services.price_bulk_ingestion_service import import_price_spreadsheet_to_observatory

    file_obj = request.files.get("file")
    if file_obj is None or not file_obj.filename:
        return jsonify({"error": {"code": "validation_error", "message": "Carregue um ficheiro .xlsx ou .csv."}}), 400
    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    try:
        res = import_price_spreadsheet_to_observatory(
            sb,
            file_bytes=file_obj.read(),
            filename=file_obj.filename,
            default_country=request.form.get("country") or "AO",
            default_currency=request.form.get("currency") or "AOA",
            default_macro_sector=request.form.get("macro_sector") or "secondary",
            quality_class=request.form.get("quality_class") or "D3",
            evidence_level=request.form.get("evidence_level") or "E1",
        )
    except (TypeError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(res), 201


@admin_bp.post("/price-observatory/sync-wb-icp")
@require_roles(UserRole.ADMIN)
def admin_price_observatory_sync_wb_icp():
    """Sincroniza benchmarks oficiais D1 (E4) do Banco Mundial ICP para os 29 países africanos (custo $0)."""
    from app.application.services.price_observatory_service import persist_price_batch_to_observatory
    from app.infrastructure.prices.world_bank_icp_adapter import fetch_world_bank_icp_29_countries

    container: Container = admin_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    batch = fetch_world_bank_icp_29_countries(timeout=14.0)
    persisted = persist_price_batch_to_observatory(sb, batch) if batch.get("ok") else {"inserted_raw": 0, "canonical_upserted": 0}
    return jsonify(
        {
            "ok": bool(batch.get("ok")),
            "provider": batch.get("provider"),
            "quality_class": "D1",
            "evidence_level": "E4",
            "countries_covered": batch.get("countries_covered", 0),
            "stats": batch.get("stats", {}),
            **persisted,
        }
    ), (200 if batch.get("ok") else 502)
