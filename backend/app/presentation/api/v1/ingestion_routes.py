from decimal import Decimal
from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request
from marshmallow import ValidationError as MarshmallowValidationError

from app.application.interfaces.excel_parser import IExcelParser
from app.application.use_cases.ingestion.wbs_inventory import build_wbs_erp_export_xlsx
from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.infrastructure.excel.openpyxl_parser import build_cost_items_template_xlsx
from app.presentation.api.input_parsers import parse_int_param
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.ingestion_schemas import (
    BulkCreateCostItemsSchema,
    CreateCostItemSchema,
    ExecuteScrapingSchema,
    GenerateBudgetSchema,
    GenerateProformaSchema,
    RunAutoIngestionSchema,
    SelectSupplierSchema,
    UpdateCostItemSchema,
    WbsCommitSchema,
    WbsConverseSchema,
    WbsExportSchema,
    WbsPriceSchema,
)
from app.presentation.serializers import to_dict


ingestion_bp = Blueprint("ingestion", __name__, url_prefix="/api/v1/projects")


def _ip_address() -> str | None:
    return request.headers.get("X-Forwarded-For", request.remote_addr)


def _validation_error(exc: MarshmallowValidationError):
    return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400


@ingestion_bp.get("/scraping/sources")
@require_auth
def list_scraping_sources():
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    return jsonify(container.list_scraping_sources_use_case.execute()), 200


@ingestion_bp.get("/<uuid:project_id>/ingestion/auto/preview")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def preview_auto_ingestion(project_id: UUID):
    """Pré-visualiza itens do catálogo setorial para ingestão automática."""
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.preview_auto_ingestion_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(result), 200


@ingestion_bp.post("/<uuid:project_id>/ingestion/auto/run")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def run_auto_ingestion(project_id: UUID):
    """
    Pipeline: catálogo setorial → preços reais → cost items → orçamento → proforma.
    Devolve documento de transparência (preço + fonte por item).
    """
    try:
        data = RunAutoIngestionSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.run_auto_ingestion_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        sources=data.get("sources"),
        replace_existing=bool(data.get("replace_existing")),
        generate_proforma=bool(data.get("generate_proforma", True)),
        item_overrides=data.get("items"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/cost-items")
@require_auth
def list_cost_items(project_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.list_cost_items_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        item_type=request.args.get("item_type"),
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/cost-items")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def create_cost_item(project_id: UUID):
    """UC12 — Importar manualmente."""
    try:
        data = CreateCostItemSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.create_cost_item_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        item_type=data["item_type"],
        category=data["category"],
        description=data["description"],
        quantity=Decimal(str(data["quantity"])),
        unit=data.get("unit", "un"),
        unit_price=Decimal(str(data["unit_price"])),
        currency=data.get("currency"),
        supplier_nif=data.get("supplier_nif"),
        supplier_name=data.get("supplier_name"),
        asset_class=data.get("asset_class"),
        cost_center=data.get("cost_center"),
        cost_group=data.get("cost_group"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.post("/<uuid:project_id>/cost-items/bulk")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def bulk_create_cost_items(project_id: UUID):
    """Importação rápida em lote de múltiplos itens de custo (até 100 por pedido)."""
    try:
        data = BulkCreateCostItemsSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.bulk_create_cost_items_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        items_data=data["items"],
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/cost-items/template.xlsx")
@require_auth
def download_cost_items_template(project_id: UUID):
    """Descarrega modelo Excel (.xlsx) pronto para preencher e importar."""
    payload = build_cost_items_template_xlsx()
    return Response(
        payload,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="modelo_custos_viabiliza.xlsx"'},
    )


@ingestion_bp.post("/<uuid:project_id>/cost-items/import/excel")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def import_excel(project_id: UUID):
    """UC13 — Importar via Excel (.xlsx) ou CSV."""
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro em falta"}}), 400
    file = request.files["file"]
    fname = (file.filename or "").lower()
    if fname.endswith(".xls"):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Formato .xls antigo não suportado. Converta para .xlsx ou .csv.",
                    }
                }
            ),
            400,
        )
    if not fname or not fname.endswith((".xlsx", ".xlsm", ".csv")):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Formato deve ser .xlsx ou .csv",
                    }
                }
            ),
            400,
        )

    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        raw_bytes = read_upload_bounded(file, max_bytes=IExcelParser.MAX_FILE_BYTES)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    if len(raw_bytes) > IExcelParser.MAX_FILE_BYTES:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Ficheiro excede o limite máximo de 4 MB por importação.",
                    }
                }
            ),
            400,
        )

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.import_cost_items_excel_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        file_bytes=raw_bytes,
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.patch("/<uuid:project_id>/cost-items/<uuid:item_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def update_cost_item(project_id: UUID, item_id: UUID):
    """Actualizar item de custo manualmente (re-hash SHA-256)."""
    try:
        data = UpdateCostItemSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.update_cost_item_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        item_id=item_id,
        category=data.get("category"),
        description=data.get("description"),
        quantity=Decimal(str(data["quantity"])) if data.get("quantity") is not None else None,
        unit=data.get("unit"),
        unit_price=Decimal(str(data["unit_price"])) if data.get("unit_price") is not None else None,
        currency=data.get("currency"),
        asset_class=data.get("asset_class"),
        cost_center=data.get("cost_center"),
        cost_group=data.get("cost_group"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.delete("/<uuid:project_id>/cost-items/<uuid:item_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def delete_cost_item(project_id: UUID, item_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.delete_cost_item_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        item_id=item_id,
        ip_address=_ip_address(),
    )
    return jsonify(result), 200


@ingestion_bp.post("/<uuid:project_id>/scraping/jobs")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def execute_scraping(project_id: UUID):
    """UC14 — Executar scraping."""
    try:
        data = ExecuteScrapingSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.execute_scraping_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        search_query=data["search_query"],
        sources=data.get("sources"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/scraping/jobs")
@require_auth
def list_scraping_jobs(project_id: UUID):
    """Lista jobs de pesquisa de preços guardados para o projecto."""
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.list_scraping_jobs_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.get("/<uuid:project_id>/scraping/jobs/<uuid:job_id>")
@require_auth
def get_scraping_job(project_id: UUID, job_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.get_scraping_job_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        job_id=job_id,
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/scraping/results/<uuid:result_id>/select")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def select_supplier(project_id: UUID, result_id: UUID):
    """UC15 — Selecionar fornecedor."""
    try:
        data = SelectSupplierSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.select_supplier_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        result_id=result_id,
        item_type=data.get("item_type", "capex"),
        category=data.get("category", "Equipamento"),
        quantity=Decimal(str(data.get("quantity", "1"))),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/budgets")
@require_auth
def list_budgets(project_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.list_budgets_use_case.execute(
        actor_id=g.current_user.id, project_id=project_id
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/budgets")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def generate_budget(project_id: UUID):
    """UC16 — Gerar orçamento rastreável."""
    try:
        data = GenerateBudgetSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.generate_budget_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        title=data.get("title", "Orçamento Rastreável"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/budgets/<uuid:budget_id>")
@require_auth
def get_budget(project_id: UUID, budget_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.get_budget_use_case.execute(
        actor_id=g.current_user.id, project_id=project_id, budget_id=budget_id
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/budgets/<uuid:budget_id>/approve")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def approve_budget(project_id: UUID, budget_id: UUID):
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.approve_budget_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        budget_id=budget_id,
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/budgets/<uuid:budget_id>/proforma")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def generate_proforma(project_id: UUID, budget_id: UUID):
    """UC17 — Fatura proforma."""
    try:
        data = GenerateProformaSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.generate_proforma_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        budget_id=budget_id,
        client_name=data.get("client_name"),
        client_tax_id=data.get("client_tax_id"),
        notes=data.get("notes"),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.get("/<uuid:project_id>/proformas")
@require_auth
def list_proformas(project_id: UUID):
    """UC17 — Listar faturas proforma do projecto."""
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.list_proformas_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.get("/<uuid:project_id>/audit-trail")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def get_audit_trail(project_id: UUID):
    """UC18 — Audit trail."""
    limit = parse_int_param(request.args.get("limit"), "limit", default=50, min_val=1, max_val=100) or 50
    offset = parse_int_param(request.args.get("offset"), "offset", default=0, min_val=0) or 0
    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.get_audit_trail_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        entity_type=request.args.get("entity_type"),
        limit=limit,
        offset=offset,
    )
    return jsonify(to_dict(result)), 200


@ingestion_bp.post("/<uuid:project_id>/ingestion/wbs-chat/converse")
@require_auth
def converse_wbs_inventory(project_id: UUID):
    """Chat Inventariação dos OPEX e CAPEX analítica (EAC/WBS + Produtos)."""
    try:
        data = WbsConverseSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.converse_wbs_inventory_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        message=data.get("message", ""),
        current_items=data.get("current_items"),
        blueprint_key=data.get("blueprint_key"),
        language=data.get("language", "pt"),
    )
    return jsonify(result), 200


@ingestion_bp.post("/<uuid:project_id>/ingestion/wbs-chat/price")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def price_wbs_inventory(project_id: UUID):
    """Precifica em lote a inventariação EAC/WBS via Scraping, Africa Cost DB & APIs."""
    try:
        data = WbsPriceSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.price_wbs_inventory_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        items=data["items"],
        sources=data.get("sources"),
        use_live_scraping=bool(data.get("use_live_scraping", True)),
    )
    return jsonify(result), 200


@ingestion_bp.post("/<uuid:project_id>/ingestion/wbs-chat/commit")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def commit_wbs_inventory(project_id: UUID):
    """Transfere EAC/WBS precificada para CAPEX/OPEX, Receitas (revenue_streams) e Orçamento."""
    try:
        data = WbsCommitSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    result = container.commit_wbs_inventory_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        items=data["items"],
        replace_existing=bool(data.get("replace_existing", True)),
        generate_budget=bool(data.get("generate_budget", True)),
        ip_address=_ip_address(),
    )
    return jsonify(to_dict(result)), 201


@ingestion_bp.post("/<uuid:project_id>/ingestion/wbs-chat/export.xlsx")
@require_auth
def export_wbs_inventory_xlsx(project_id: UUID):
    """Exporta a inventariação EAC/WBS codificada em Excel (.xlsx) compatível com SAP/Odoo/Dynamics."""
    try:
        data = WbsExportSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = ingestion_bp.container  # type: ignore[attr-defined]
    detail = container.get_project_use_case.execute(actor_id=g.current_user.id, project_id=project_id)
    proj_obj = getattr(detail, "project", detail)
    if isinstance(proj_obj, dict):
        p_name = str(proj_obj.get("name") or "Projecto")
        ccy_raw = proj_obj.get("currency")
    else:
        p_name = str(getattr(proj_obj, "name", None) or "Projecto")
        ccy_raw = getattr(proj_obj, "currency", None)
    ccy = ccy_raw.value if hasattr(ccy_raw, "value") else str(ccy_raw or "AOA")
    payload = build_wbs_erp_export_xlsx(project_name=p_name, currency=ccy, items=data["items"])
    return Response(
        payload,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="eac_wbs_viabiliza.xlsx"'},
    )
