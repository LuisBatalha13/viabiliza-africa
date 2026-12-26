"""Rotas REST do ViabilizA+ Connect Layer, Africa Cost Intelligence Platform & API Gateway."""

from __future__ import annotations

from functools import wraps
import json
import re
from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthenticationError, AuthorizationError, ValidationError
from app.presentation.api.input_parsers import (
    parse_float_param,
    parse_int_param,
    parse_json_obj_param,
    parse_uuid_param,
)
from app.presentation.decorators.rbac import require_auth, require_roles

connect_bp = Blueprint("connect_cost", __name__, url_prefix="/api/v1")


def require_auth_or_api_key(fn=None, *, scope: str | None = None):
    """Permite acesso autenticado via JWT Bearer OU via chave API `X-Viabiliza-Api-Key` com scopes e metering."""

    def _decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            api_key = request.headers.get("X-Viabiliza-Api-Key")
            container: Container = connect_bp.container  # type: ignore[attr-defined]
            if api_key:
                key_rec = container.manage_connect_api_keys_use_case.authenticate_key(api_key)
                if key_rec is None:
                    raise AuthenticationError("Chave X-Viabiliza-Api-Key inválida ou revogada.")
                if scope:
                    granted = {str(s).strip().lower() for s in (key_rec.get("scopes") or []) if str(s).strip()}
                    if "*" not in granted and scope.lower() not in granted:
                        raise AuthorizationError(f"Chave API sem permissão para o escopo '{scope}'.")
                g.api_key_owner_id = UUID(str(key_rec["owner_id"]))
                g.api_key_record = key_rec
                return func(*args, **kwargs)

            return require_auth(func)(*args, **kwargs)

        return wrapper

    if fn is not None and callable(fn):
        return _decorator(fn)
    return _decorator


def _effective_owner_id() -> UUID:
    if getattr(g, "api_key_owner_id", None) is not None:
        return g.api_key_owner_id
    return g.current_user.id


# ── Africa Cost Intelligence Platform (ACIP) ──────────────────────────────────


@connect_bp.get("/prices")
@require_auth_or_api_key
def get_market_prices():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.query_prices_use_case.execute(
        country_code=request.args.get("country") or "AO",
        product_code=request.args.get("product"),
        province=request.args.get("province"),
        category=request.args.get("category"),
        display_currency=request.args.get("currency"),
    )
    return jsonify(res), 200


@connect_bp.get("/prices/history")
@require_auth_or_api_key
def get_market_price_history():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.query_price_history_use_case.execute(
        product_code=request.args.get("product") or "cimento_50kg",
        country_code=request.args.get("country") or "AO",
        province=request.args.get("province"),
        display_currency=request.args.get("currency"),
    )
    return jsonify(res), 200


@connect_bp.post("/prices/contribute")
@require_auth
def contribute_market_price():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.ingest_market_price_use_case.execute(
        user=g.current_user,
        payload=request.get_json(silent=True) or {},
    )
    return jsonify(res), 201


@connect_bp.post("/project/costing")
@require_auth_or_api_key
def estimate_project_costing():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.estimate_project_costing_use_case.execute(
        project_type=str(body.get("projectType") or body.get("project_type") or "factory"),
        country_code=str(body.get("country") or body.get("country_code") or "AO"),
        province=str(body.get("location") or body.get("province") or "Huambo"),
        area_m2=parse_float_param(body.get("area") or body.get("area_m2"), "area_m2", default=2500.0, min_val=1.0) or 2500.0,
        employees=parse_int_param(body.get("employees"), "employees", default=60, min_val=1) or 60,
        currency=str(body.get("currency") or "AOA"),
    )
    return jsonify(res), 200


# ── ViabilizA+ Connect Layer & Data Standardizer ──────────────────────────────


@connect_bp.get("/connect/company/financials")
@require_auth_or_api_key(scope="connect:read")
def get_canonical_company_financials():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.get_canonical_company_financials_use_case.execute(owner_id=_effective_owner_id())
    return jsonify(res), 200


@connect_bp.post("/connect/erp/standardize")
@require_auth
def standardize_erp_feed():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    if "file" in request.files:
        from app.infrastructure.security.input_sanitizers import read_upload_bounded

        up = request.files["file"]
        try:
            raw_bytes = read_upload_bounded(up, max_bytes=10 * 1024 * 1024)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if not raw_bytes:
            raise ValidationError("Ficheiro ERP/SAF-T vazio.")
        res = container.standardize_erp_feed_use_case.execute(
            user=g.current_user,
            source_system=request.form.get("source_system") or "primavera",
            company_name=request.form.get("company_name") or "Empresa Cliente SA",
            period_label=request.form.get("period_label") or "2025",
            currency=request.form.get("currency") or "AOA",
            filename=up.filename or "balancete.csv",
            raw_bytes=raw_bytes,
        )
        return jsonify(res), 201

    body = request.get_json(silent=True) or {}
    payload_obj = parse_json_obj_param(body.get("payload"), "payload")
    res = container.standardize_erp_feed_use_case.execute(
        user=g.current_user,
        source_system=str(body.get("source_system") or "sap"),
        company_name=str(body.get("company_name") or "Empresa Cliente SA"),
        period_label=str(body.get("period_label") or "2025"),
        currency=str(body.get("currency") or "AOA"),
        json_payload=payload_obj if isinstance(payload_obj, dict) else body,
    )
    return jsonify(res), 201


@connect_bp.post("/connect/banking/standardize")
@require_auth
def standardize_banking_feed():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    if "file" in request.files:
        from app.infrastructure.security.input_sanitizers import read_upload_bounded

        up = request.files["file"]
        try:
            raw_bytes = read_upload_bounded(up, max_bytes=10 * 1024 * 1024)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if not raw_bytes:
            raise ValidationError("Extracto bancário vazio.")
        res = container.standardize_bank_feed_use_case.execute(
            user=g.current_user,
            bank_code=request.form.get("bank_code") or "bai",
            account_number=request.form.get("account_number") or "0000-0000-01",
            currency=request.form.get("currency") or "AOA",
            filename=up.filename or "extrato.csv",
            raw_bytes=raw_bytes,
        )
        return jsonify(res), 201

    body = request.get_json(silent=True) or {}
    res = container.standardize_bank_feed_use_case.execute(
        user=g.current_user,
        bank_code=str(body.get("bank_code") or "bai"),
        account_number=str(body.get("account_number") or "0000-0000-01"),
        currency=str(body.get("currency") or "AOA"),
        json_payload=body,
    )
    return jsonify(res), 201


@connect_bp.post("/connect/apply-to-ipo/<uuid:mandate_id>")
@require_auth
def apply_connect_to_ipo(mandate_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.apply_connect_feed_to_ipo_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        feed_id=body.get("feed_id"),
    )
    return jsonify(res), 200


# ── API Gateway Key Management ────────────────────────────────────────────────


@connect_bp.get("/connect/api-keys")
@require_auth
def list_connect_api_keys():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    items = container.manage_connect_api_keys_use_case.list_keys(user=g.current_user)
    return jsonify({"items": items}), 200


@connect_bp.post("/connect/api-keys")
@require_auth
def create_connect_api_key():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.manage_connect_api_keys_use_case.create_key(
        user=g.current_user,
        key_name=str(body.get("key_name") or ""),
        scopes=body.get("scopes"),
    )
    return jsonify(res), 201


@connect_bp.delete("/connect/api-keys/<uuid:key_id>")
@require_auth
def revoke_connect_api_key(key_id: UUID):
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.manage_connect_api_keys_use_case.revoke_key(user=g.current_user, key_id=key_id)
    return jsonify(res), 200


# ── V-MICO Sprint 1: ERP Invoices, Aliases & Benchmark Engine ─────────────────


@connect_bp.post("/erp/import")
@require_auth_or_api_key(scope="erp:write")
def import_erp_invoice():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.import_erp_invoices_use_case.execute(
        owner_id=_effective_owner_id(),
        payload=body,
    )
    return jsonify(res), 201


@connect_bp.get("/erp/invoices")
@require_auth
def list_erp_invoices():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.list_erp_invoices_use_case.execute(owner_id=g.current_user.id)
    return jsonify(res), 200


@connect_bp.get("/prices/benchmark")
@require_auth_or_api_key
def get_price_benchmark():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.query_price_benchmark_use_case.execute(
        item_query=request.args.get("item") or request.args.get("product"),
        country_code=request.args.get("country") or "AO",
        city=request.args.get("city") or request.args.get("province"),
        display_currency=request.args.get("currency"),
    )
    return jsonify(res), 200


@connect_bp.post("/prices/aliases")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def learn_price_product_alias():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.learn_product_alias_use_case.execute(
        raw_description=str(body.get("raw_description") or body.get("description") or ""),
        product_code=str(body.get("product_code") or ""),
        source_system=str(body.get("source_system") or "manual"),
    )
    return jsonify(res), 201


# ── V-MICO Sprint 2: Composite Indices, Forecasting & Market PDF ──────────────


@connect_bp.get("/indices")
@require_auth_or_api_key
def get_vmico_sector_indices():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.query_sector_indices_use_case.execute(
        country_code=request.args.get("country") or "AO",
        display_currency=request.args.get("currency"),
    )
    return jsonify(res), 200


@connect_bp.get("/forecast/price")
@require_auth_or_api_key
def get_vmico_price_forecast():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.forecast_product_price_use_case.execute(
        item_query=request.args.get("item") or request.args.get("product") or "cimento_50kg",
        country_code=request.args.get("country") or "AO",
        province=request.args.get("city") or request.args.get("province"),
        horizon_months=parse_int_param(request.args.get("months"), "months", default=6, min_val=1, max_val=36) or 6,
        display_currency=request.args.get("currency"),
    )
    return jsonify(res), 200


@connect_bp.route("/forecast/sales", methods=["GET", "POST"])
@require_auth_or_api_key
def forecast_vmico_sales():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.forecast_product_sales_use_case.execute(
        product_code=str(body.get("product") or body.get("product_code") or request.args.get("product") or "cimento_50kg"),
        country_code=str(body.get("country") or request.args.get("country") or "AO"),
        province=body.get("province") or body.get("city") or request.args.get("province"),
        base_monthly_volume=parse_float_param(body.get("base_monthly_volume") or request.args.get("volume"), "base_monthly_volume", default=1000.0, min_val=0.0) or 1000.0,
        horizon_months=parse_int_param(body.get("months") or request.args.get("months"), "months", default=12, min_val=1, max_val=60) or 12,
        display_currency=body.get("currency") or request.args.get("currency"),
        override_unit_price=parse_float_param(body.get("unit_price"), "unit_price", min_val=0.0),
    )
    return jsonify(res), 200


@connect_bp.get("/prices/report.pdf")
@require_auth
def export_vmico_market_pdf():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.export_vmico_market_pdf_use_case.execute(
        item_query=request.args.get("item") or request.args.get("product") or "cimento_50kg",
        country_code=request.args.get("country") or "AO",
        city=request.args.get("city") or request.args.get("province"),
        display_currency=request.args.get("currency"),
        horizon_months=parse_int_param(request.args.get("months"), "months", default=6, min_val=1, max_val=36) or 6,
    )
    safe_fname = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(res.get("filename") or "vmico_market.pdf"))
    return Response(
        res["pdf_bytes"],
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_fname}"'},
    )


# ── V-MICO Sprint 3: Dynamic Formula Budget Generator & Project Injection ───


@connect_bp.get("/budget/templates")
@require_auth_or_api_key(scope="prices:read")
def list_vmico_budget_templates():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.list_vmico_budget_templates_use_case.execute()
    return jsonify(res), 200


@connect_bp.post("/budget/generate")
@require_auth_or_api_key(scope="costing:write")
def generate_vmico_dynamic_budget():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    raw_pid = body.get("project_id") or body.get("target_project_id")
    target_pid = parse_uuid_param(raw_pid, "project_id")
    res = container.generate_dynamic_budget_use_case.execute(
        project_type=str(body.get("project_type") or body.get("projectType") or "water_factory"),
        country_code=str(body.get("country") or body.get("country_code") or "AO"),
        province=body.get("province") or body.get("location") or body.get("city"),
        capacity=parse_float_param(body.get("capacity"), "capacity", min_val=0.0),
        area_m2=parse_float_param(body.get("area") or body.get("area_m2"), "area_m2", min_val=0.0),
        employees=parse_int_param(body.get("employees"), "employees", min_val=1),
        display_currency=body.get("currency"),
        target_project_id=target_pid,
        actor_id=_effective_owner_id(),
    )
    return jsonify(res), 200


@connect_bp.post("/prices/external/sync")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def sync_external_benchmarks():
    body = request.get_json(silent=True) or {}
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.sync_external_benchmarks_use_case.execute(
        country_code=str(body.get("country") or "AO"),
        city=str(body.get("city") or "Luanda"),
    )
    return jsonify(res), 200


@connect_bp.get("/prices/external/status")
@require_auth_or_api_key
def get_external_benchmarks_status():
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.get_external_benchmarks_status_use_case.execute(
        country_code=request.args.get("country") or "AO",
        city=request.args.get("city"),
    )
    return jsonify(res), 200


# ── Hub Universal ERP/CRM — Conector Contabiliza (read-only + HMAC webhook) ──


def _build_contabiliza_connector(container: Container):
    from app.infrastructure.erp.connectors.contabiliza_connector import ContabilizaConnector

    cfg = container.integration_config_service.get_contabiliza_config()
    return (
        ContabilizaConnector(base_url=cfg["base_url"], api_key=cfg["api_key"]),
        cfg,
    )


@connect_bp.get("/connect/erp/contabiliza/manifest")
@require_auth
def get_contabiliza_manifest():
    """Consulta o manifesto público de auto-descoberta do Contabiliza."""
    from app.infrastructure.erp.connectors.base_connector import ErpConnectorError

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    connector, cfg = _build_contabiliza_connector(container)
    try:
        manifest = connector.fetch_manifest()
    except ErpConnectorError as exc:
        from flask import current_app

        current_app.logger.warning("Contabiliza manifest fetch failed: %s", exc)
        return jsonify({"error": {"code": "erp_upstream_error", "message": "Falha ao contactar o ERP externo."}}), 502
    return jsonify({"provider": "contabiliza", "base_url": cfg["base_url"], "manifest": manifest}), 200


@connect_bp.get("/connect/erp/contabiliza/companies")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def list_contabiliza_companies():
    """Lista empresas do escritório com consentimento opt-in activo no Contabiliza."""
    from app.infrastructure.erp.connectors.base_connector import ErpConnectorError

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    connector, cfg = _build_contabiliza_connector(container)
    if not cfg["api_key"]:
        return jsonify(
            {
                "error": {
                    "code": "erp_not_configured",
                    "message": "CONTABILIZA_API_KEY não configurada no servidor.",
                }
            }
        ), 503
    try:
        companies = connector.list_companies()
    except ErpConnectorError as exc:
        from flask import current_app

        current_app.logger.warning("Contabiliza companies fetch failed: %s", exc)
        return jsonify({"error": {"code": "erp_upstream_error", "message": "Falha ao listar empresas do ERP externo."}}), 502
    return jsonify({"provider": "contabiliza", "items": companies, "total": len(companies)}), 200


@connect_bp.post("/connect/erp/contabiliza/sync")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def sync_contabiliza_packs():
    """Extrai e normaliza packs do Contabiliza com validação VFTA & anonimização APD (k>=5)."""
    from datetime import datetime, timezone

    from app.infrastructure.erp.connectors.base_connector import ErpConnectorError
    from app.infrastructure.erp.connectors.contabiliza_connector import (
        normalize_financial_pack,
        normalize_hr_pack_aggregated,
        normalize_sales_pack_prices,
        normalize_valuation_inputs,
    )

    body = request.get_json(silent=True) or {}
    company_id = str(body.get("company_id") or body.get("companyId") or "").strip()
    if not company_id:
        raise ValidationError("Parâmetro 'company_id' obrigatório.")
    year = parse_int_param(body.get("year"), "year", default=datetime.now(timezone.utc).year, min_val=2000, max_val=2100) or 2026
    raw_packs = body.get("packs")
    allowed_packs = ("financial_pack", "valuation_inputs", "sales_pack", "hr_pack")
    if isinstance(raw_packs, list) and raw_packs:
        packs = [str(p).strip().lower() for p in raw_packs if str(p).strip().lower() in allowed_packs]
        if not packs:
            raise ValidationError(f"Packs inválidos. Permitidos: {', '.join(allowed_packs)}.")
    else:
        packs = list(allowed_packs)

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    connector, cfg = _build_contabiliza_connector(container)
    if not cfg["api_key"]:
        return jsonify(
            {
                "error": {
                    "code": "erp_not_configured",
                    "message": "CONTABILIZA_API_KEY não configurada no servidor.",
                }
            }
        ), 503

    results: dict = {}
    errors: dict = {}
    sync_runs_saved = 0
    for pack in packs:
        try:
            if pack == "financial_pack":
                norm = normalize_financial_pack(connector.fetch_financial_pack(company_id, year))
            elif pack == "valuation_inputs":
                norm = normalize_valuation_inputs(connector.fetch_valuation_inputs(company_id, year))
            elif pack == "sales_pack":
                norm = normalize_sales_pack_prices(connector.fetch_sales_pack(company_id, year))
            else:
                norm = normalize_hr_pack_aggregated(connector.fetch_hr_pack(company_id, year))
            results[pack] = norm
            meta = norm.get("vfta_meta") or {}
            v_status = str(meta.get("validation_status") or "ok")
            run_status = "quarantined" if v_status == "quarantined" else "ok"
            if container.erp_hub_repository.record_sync_run(
                provider_code="contabiliza",
                pack_type=pack,
                status=run_status,
                external_company_id=company_id,
                records_ingested=0 if run_status == "quarantined" else 1,
                records_quarantined=1 if run_status == "quarantined" else 0,
                quality_class=str(meta.get("quality_class") or "D3"),
                payload_sha256=meta.get("payload_sha256"),
            ):
                sync_runs_saved += 1

            # Persistência segura de benchmarks agregados de RH (k >= 5 imposto no repo e na BD)
            if pack == "hr_pack":
                hr_sum = norm.get("summary") or {}
                hr_ent = norm.get("entity") or {}
                raw_active = hr_sum.get("activeEmployees")
                container.erp_hub_repository.save_payroll_benchmark(
                    country_code=str(hr_ent.get("country_code") or "AO"),
                    province=str(body.get("province") or "Luanda"),
                    sector=str(body.get("sector") or "geral"),
                    period_ym=f"{year}-{datetime.now(timezone.utc).month:02d}",
                    currency=str(hr_ent.get("currency") or "AOA"),
                    active_employees_count=int(raw_active) if raw_active is not None else 0,
                    avg_gross_salary=hr_sum.get("avgGrossSalary"),
                    avg_inss_employer_pct=hr_sum.get("inssEmployerPct"),
                    avg_inss_employee_pct=hr_sum.get("inssEmployeePct"),
                    avg_total_personnel_cost=hr_sum.get("avgTotalPersonnelCost"),
                    external_ref_hash=meta.get("payload_sha256"),
                )
        except ErpConnectorError as exc:
            errors[pack] = str(exc)
            container.erp_hub_repository.record_sync_run(
                provider_code="contabiliza",
                pack_type=pack,
                status="error",
                external_company_id=company_id,
                quality_class="D6",
                error_summary=str(exc),
            )

    if body.get("persist") and "financial_pack" in results:
        fin = results["financial_pack"]
        canon = fin.get("canonical") or {}
        try:
            container.connect_cost_repository.save_normalized_feed(
                {
                    "owner_id": g.current_user.id,
                    "feed_kind": "erp",
                    "source_system": "contabiliza",
                    "company_name": str(canon.get("company") or company_id),
                    "period_label": str(year),
                    "currency": str(canon.get("currency") or "AOA"),
                    "canonical_payload": canon,
                    "raw_mapping_stats": fin.get("vfta_meta") or {},
                }
            )
        except Exception as exc:
            errors["persist"] = f"Feed normalizado mas falhou persistência: {type(exc).__name__}"

    status = 200 if results else 502
    return jsonify(
        {
            "provider": "contabiliza",
            "company_id": company_id,
            "year": year,
            "packs": results,
            "sync_runs_saved": sync_runs_saved,
            "errors": errors,
        }
    ), status


@connect_bp.post("/connect/webhooks/contabiliza")
def receive_contabiliza_webhook():
    """Recebe eventos push do Contabiliza autenticados por HMAC-SHA256 (`X-Contabiliza-Signature`)."""
    from app.infrastructure.erp.connectors.contabiliza_connector import (
        ALLOWED_CONTABILIZA_WEBHOOK_EVENTS,
        payload_sha256,
        verify_contabiliza_webhook_signature,
    )

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    cfg = container.integration_config_service.get_contabiliza_config()
    secret = cfg.get("webhook_secret") or ""
    if not secret:
        return jsonify(
            {
                "error": {
                    "code": "webhook_secret_not_configured",
                    "message": "CONTABILIZA_WEBHOOK_SECRET não configurado (fail-closed).",
                }
            }
        ), 503

    raw_body = request.get_data(cache=True) or b""
    sig = request.headers.get("X-Contabiliza-Signature")
    if not verify_contabiliza_webhook_signature(raw_body, sig, secret):
        return jsonify(
            {"error": {"code": "invalid_signature", "message": "Assinatura HMAC inválida."}}
        ), 401

    try:
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        return jsonify({"error": {"code": "invalid_json", "message": "Payload JSON inválido."}}), 400
    if not isinstance(payload, dict):
        return jsonify({"error": {"code": "invalid_json", "message": "Payload deve ser objecto JSON."}}), 400

    event_name = str(payload.get("event") or payload.get("type") or "").strip().lower()
    if event_name not in ALLOWED_CONTABILIZA_WEBHOOK_EVENTS:
        return jsonify(
            {
                "error": {
                    "code": "unsupported_event",
                    "message": f"Evento não suportado: '{event_name}'.",
                }
            }
        ), 400

    company_id = str(payload.get("companyId") or payload.get("company_id") or "").strip()
    digest = payload_sha256(payload)
    container.erp_hub_repository.record_sync_run(
        provider_code="contabiliza",
        pack_type="webhook",
        status="accepted",
        external_company_id=company_id or None,
        event_name=event_name,
        records_ingested=1,
        quality_class="D3",
        payload_sha256=digest,
    )
    return jsonify(
        {
            "accepted": True,
            "provider": "contabiliza",
            "event": event_name,
            "company_id": company_id or None,
            "payload_sha256": digest,
        }
    ), 202


@connect_bp.get("/connect/erp/sync-runs")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def list_erp_sync_runs():
    """Lista histórico auditável de sincronizações e webhooks ERP."""
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    provider = request.args.get("provider") or "contabiliza"
    company_id = request.args.get("company_id") or None
    limit = parse_int_param(request.args.get("limit"), "limit", default=30, min_val=1, max_val=100) or 30
    items = container.erp_hub_repository.list_sync_runs(
        provider_code=None if provider == "all" else provider,
        external_company_id=company_id,
        limit=limit,
    )
    return jsonify({"items": items, "total": len(items)}), 200


@connect_bp.get("/connect/erp/consents")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def list_erp_company_consents():
    """Lista consentimentos opt-in registados por empresa."""
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    only_enabled = str(request.args.get("only_enabled") or "").lower() in ("1", "true", "yes")
    items = container.erp_hub_repository.list_company_consents(only_enabled=only_enabled)
    return jsonify({"items": items, "total": len(items)}), 200


@connect_bp.get("/connect/erp/payroll-benchmarks")
@require_auth_or_api_key(scope="prices:read")
def list_erp_payroll_benchmarks():
    """Retorna apenas benchmarks agregados de RH com k-anonimato >= 5 (zero PII)."""
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    country = request.args.get("country") or None
    limit = parse_int_param(request.args.get("limit"), "limit", default=50, min_val=1, max_val=100) or 50
    items = container.erp_hub_repository.list_payroll_benchmarks(
        country_code=country,
        only_k_safe=True,
        limit=limit,
    )
    return jsonify({"items": items, "total": len(items), "k_anonymity_min": 5}), 200


@connect_bp.get("/connect/erp/contabiliza/webhook-status")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def get_contabiliza_webhook_status():
    """Estado não-secreto da configuração do webhook HMAC Contabiliza."""
    from app.infrastructure.erp.connectors.contabiliza_connector import (
        ALLOWED_CONTABILIZA_WEBHOOK_EVENTS,
    )

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    cfg = container.integration_config_service.get_contabiliza_config()
    recent_count = container.erp_hub_repository.count_webhook_runs(provider_code="contabiliza")
    return jsonify(
        {
            "provider": "contabiliza",
            "configured": bool(cfg.get("webhook_secret")),
            "webhook_url": "https://api.viabiliza-africa.com/api/v1/connect/webhooks/contabiliza",
            "signature_header": "X-Contabiliza-Signature",
            "algorithm": "HMAC-SHA256",
            "allowed_events": sorted(ALLOWED_CONTABILIZA_WEBHOOK_EVENTS),
            "recent_webhook_count": recent_count,
        }
    ), 200


@connect_bp.post("/connect/erp/contabiliza/send-to-ipo")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def send_contabiliza_company_to_ipo():
    """Extrai packs D3 do Contabiliza no servidor e cria rascunho em IPO & Valuation."""
    from datetime import datetime, timezone

    from app.infrastructure.erp.connectors.base_connector import ErpConnectorError
    from app.infrastructure.erp.connectors.contabiliza_connector import (
        normalize_financial_pack,
        normalize_valuation_inputs,
    )

    body = request.get_json(silent=True) or {}
    company_id = str(body.get("company_id") or body.get("companyId") or "").strip()
    if not company_id:
        raise ValidationError("Parâmetro 'company_id' obrigatório.")
    year = parse_int_param(
        body.get("year"),
        "year",
        default=datetime.now(timezone.utc).year,
        min_val=2000,
        max_val=2100,
    ) or 2026
    exchange_code = str(body.get("exchange_code") or "BODIVA").strip().upper()[:16]

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    connector, cfg = _build_contabiliza_connector(container)
    if not cfg["api_key"]:
        return jsonify(
            {
                "error": {
                    "code": "erp_not_configured",
                    "message": "CONTABILIZA_API_KEY não configurada no servidor.",
                }
            }
        ), 503

    try:
        fin = normalize_financial_pack(connector.fetch_financial_pack(company_id, year))
        val = normalize_valuation_inputs(connector.fetch_valuation_inputs(company_id, year))
    except ErpConnectorError as exc:
        from flask import current_app

        current_app.logger.warning("Contabiliza send-to-ipo fetch failed: %s", exc)
        return jsonify({"error": {"code": "erp_upstream_error", "message": "Falha ao obter dados financeiros do ERP externo."}}), 502

    canon = fin.get("canonical") or {}
    hist = val.get("historical_series") or []
    dcf = val.get("dcf_summary") or {}
    company_name = str(canon.get("company") or body.get("company_name") or company_id).strip()
    country_code = str(canon.get("country_code") or "AO").upper()
    currency = str(canon.get("currency") or "AOA").upper()

    ipo_history = [
        {
            "year": int(row["year"]) if row.get("year") is not None else year,
            "revenue": float(row.get("revenue") or 0.0),
            "ebitda": float(row.get("ebitda") or 0.0),
            "ebit": float(row.get("ebit") or 0.0),
            "net_income": float(row.get("netIncome") or 0.0),
            "operating_cash_flow": float(row.get("operatingCashFlow") or 0.0),
            "capex": float(row.get("capex") or 0.0),
            "free_cash_flow": float(row.get("freeCashFlow") or 0.0),
            "cash": float(row.get("cashBalance") or 0.0),
            "equity": float(row.get("totalEquity") or 0.0),
            "debt": float(row.get("totalDebt") or 0.0),
        }
        for row in hist
        if isinstance(row, dict)
    ]

    mandate = container.ipo_mandate_repository.create(
        owner_id=g.current_user.id,
        company_name=company_name,
        exchange_code=exchange_code,
        country=country_code,
        currency=currency,
        sector=str(body.get("sector") or "services"),
        historical_financials=ipo_history,
        valuation_inputs={
            "source_system": "contabiliza",
            "external_company_id": company_id,
            "base_year": dcf.get("base_year") or year,
            "latest_free_cash_flow": dcf.get("latest_free_cash_flow"),
            "latest_ebitda": dcf.get("latest_ebitda") or canon.get("ebitda"),
            "latest_net_debt": dcf.get("latest_net_debt") if dcf.get("latest_net_debt") is not None else canon.get("net_debt"),
            "latest_equity_book_value": dcf.get("latest_equity_book_value") or canon.get("equity"),
            "vfta_meta": fin.get("vfta_meta") or {},
        },
        status="structuring",
    )

    container.erp_hub_repository.record_sync_run(
        provider_code="contabiliza",
        pack_type="valuation_inputs",
        status="ok",
        external_company_id=company_id,
        records_ingested=max(1, len(ipo_history)),
        quality_class=str((val.get("vfta_meta") or {}).get("quality_class") or "D3"),
        payload_sha256=(val.get("vfta_meta") or {}).get("payload_sha256"),
    )

    return jsonify(
        {
            "mandate_id": str(mandate.id),
            "company_name": mandate.company_name,
            "exchange_code": mandate.exchange_code,
            "country": mandate.country,
            "currency": mandate.currency,
            "historical_years": len(ipo_history),
            "vfta_meta": val.get("vfta_meta") or {},
        }
    ), 201


@connect_bp.get("/connect/erp/quarantine")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def list_erp_quarantine():
    """Lista fila de revisão D6 (preços não verificados + sync_runs em quarentena)."""
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    prices = container.erp_hub_repository.list_quarantined_prices(limit=50)
    sync_runs = container.erp_hub_repository.list_quarantined_sync_runs(limit=30)
    return jsonify(
        {
            "prices": prices,
            "sync_runs": sync_runs,
            "totals": {"prices": len(prices), "sync_runs": len(sync_runs)},
        }
    ), 200


@connect_bp.post("/connect/erp/quarantine/prices/<price_id>/review")
@require_roles(UserRole.ADMIN)
def review_erp_quarantined_price(price_id: str):
    """Aprova ou rejeita um preço em quarentena D6 (exclusivo ADMIN)."""
    pid = parse_uuid_param(price_id, "price_id")
    if pid is None:
        raise ValidationError("price_id inválido.")
    body = request.get_json(silent=True) or {}
    decision = str(body.get("decision") or "").strip().lower()
    if decision not in ("approve", "reject"):
        raise ValidationError("Decisão inválida. Use 'approve' ou 'reject'.")
    container: Container = connect_bp.container  # type: ignore[attr-defined]
    res = container.erp_hub_repository.review_quarantined_price(pid, decision=decision)
    return jsonify(res), 200


@connect_bp.get("/connect/erp/contabiliza/sector-benchmarks")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def get_contabiliza_sector_benchmarks():
    """Agrega benchmarks sectoriais de RH/INSS (k>=5, zero PII — Lei n.º 22/11 APD Angola)."""
    from app.infrastructure.erp.connectors.contabiliza_connector import MIN_K_ANONYMITY

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    country_filter = (request.args.get("country") or "ALL").strip().upper()
    rows = container.erp_hub_repository.list_payroll_benchmarks(
        country_code=country_filter if country_filter != "ALL" else None,
        only_k_safe=True,
        limit=100,
    )
    buckets: dict[tuple[str, str, str], dict] = {}
    for row in rows:
        count = int(row.get("active_employees_count") or 0)
        if not row.get("k_anonymity_passed") or count < MIN_K_ANONYMITY:
            continue
        key = (
            str(row.get("country_code") or "AO").upper(),
            str(row.get("sector") or "geral").strip().lower(),
            str(row.get("currency") or "AOA").upper(),
        )
        b = buckets.setdefault(
            key,
            {
                "country_code": key[0],
                "sector": key[1],
                "currency": key[2],
                "sample_entries": 0,
                "total_employees_covered": 0,
                "_sal_w": 0.0,
                "_sal_n": 0,
                "_inss_emp_w": 0.0,
                "_inss_emp_n": 0,
                "_inss_ee_w": 0.0,
                "_inss_ee_n": 0,
                "_tot_cost_w": 0.0,
                "_tot_cost_n": 0,
            },
        )
        b["sample_entries"] += 1
        b["total_employees_covered"] += count
        for src_k, w_k, n_k in (
            ("avg_gross_salary", "_sal_w", "_sal_n"),
            ("avg_inss_employer_pct", "_inss_emp_w", "_inss_emp_n"),
            ("avg_inss_employee_pct", "_inss_ee_w", "_inss_ee_n"),
            ("avg_total_personnel_cost", "_tot_cost_w", "_tot_cost_n"),
        ):
            val = row.get(src_k)
            if val is not None:
                b[w_k] += float(val) * count
                b[n_k] += count

    items = []
    for b in buckets.values():
        items.append(
            {
                "country_code": b["country_code"],
                "sector": b["sector"],
                "currency": b["currency"],
                "sample_entries": b["sample_entries"],
                "total_employees_covered": b["total_employees_covered"],
                "weighted_avg_gross_salary": round(b["_sal_w"] / b["_sal_n"], 2) if b["_sal_n"] else None,
                "weighted_avg_inss_employer_pct": round(b["_inss_emp_w"] / b["_inss_emp_n"], 4) if b["_inss_emp_n"] else None,
                "weighted_avg_inss_employee_pct": round(b["_inss_ee_w"] / b["_inss_ee_n"], 4) if b["_inss_ee_n"] else None,
                "weighted_avg_total_personnel_cost": round(b["_tot_cost_w"] / b["_tot_cost_n"], 2) if b["_tot_cost_n"] else None,
                "quality_class": "D3" if b["sample_entries"] >= 3 else "D4",
            }
        )
    items.sort(key=lambda x: (x["country_code"], -x["total_employees_covered"]))
    return jsonify(
        {
            "provider": "contabiliza",
            "min_k_anonymity": MIN_K_ANONYMITY,
            "zero_pii_guarantee": True,
            "legal_basis": "Lei n.º 22/11 (APD Angola)",
            "total_sectors": len(items),
            "items": items,
        }
    ), 200


@connect_bp.get("/prices/observatory")
@require_auth_or_api_key
def get_observatory_canonical_prices():
    """Pesquisa canónica no Observatório Pan-Africano de Preços (SQL 079/080) com supressão k >= 5."""
    from app.application.services.price_bulk_ingestion_service import get_sector_country_coverage

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    sb = getattr(getattr(container, "market_repository", None), "_client", None)
    country = (request.args.get("country") or "ALL").strip().upper()
    macro_sector = (request.args.get("macro_sector") or "all").strip().lower()
    search = (request.args.get("search") or "").strip().lower()
    limit = max(1, min(int(request.args.get("limit") or 50), 100))

    items: list[dict] = []
    if sb is not None:
        q = (
            sb.table("price_canonical_aggregates")
            .select(
                "country,category,normalized_key,base_unit,period_month,n_obs,"
                "median_price_usd,p25_price_usd,p75_price_usd,median_price_local,"
                "currency,quality_class,suppressed_k5,updated_at"
            )
            .eq("suppressed_k5", False)
            .order("updated_at", desc=True)
            .limit(300)
        )
        if country != "ALL" and len(country) == 2:
            q = q.eq("country", country)
        rows = q.execute().data or []
        for r in rows:
            cat = str(r.get("category") or "").lower()
            nkey = str(r.get("normalized_key") or "").lower()
            if macro_sector in ("primary", "secondary", "tertiary", "quaternary"):
                if macro_sector not in cat:
                    continue
            if search and (search not in nkey and search not in cat):
                continue
            items.append(r)
            if len(items) >= limit:
                break

    coverage = get_sector_country_coverage(sb)
    return jsonify({"count": len(items), "items": items, "coverage": coverage}), 200


@connect_bp.post("/prices/observatory/inject-project")
@require_auth
def inject_observatory_price_to_project():
    """Injecta 1-clique um preço normalizado do Observatório Pan-Africano no CAPEX/OPEX de um Estudo de Viabilidade."""
    from decimal import Decimal

    body = request.get_json(silent=True) or {}
    raw_pid = str(body.get("project_id") or "").strip()
    if not raw_pid:
        return jsonify({"error": {"code": "validation_error", "message": "Forneça project_id."}}), 400
    try:
        project_uuid = UUID(raw_pid)
        unit_price = Decimal(str(body.get("unit_price") or "0"))
        quantity = Decimal(str(body.get("quantity") or "1"))
    except Exception:
        return jsonify({"error": {"code": "validation_error", "message": "Parâmetros numéricos/UUID inválidos."}}), 400
    if unit_price <= 0 or quantity <= 0:
        return jsonify({"error": {"code": "validation_error", "message": "Preço e quantidade devem ser positivos."}}), 400

    container: Container = connect_bp.container  # type: ignore[attr-defined]
    item_type = "opex" if str(body.get("item_type") or "capex").strip().lower() == "opex" else "capex"
    currency = str(body.get("currency") or "USD").strip().upper()[:3]
    base_unit = str(body.get("base_unit") or "un").strip()[:16]
    country = str(body.get("country") or "AO").strip().upper()[:2]
    q_class = str(body.get("quality_class") or "D6").strip().upper()[:4]
    desc = str(body.get("description") or body.get("normalized_key") or "Item Observatório").strip()[:200]

    create_uc = getattr(container, "create_cost_item_use_case", None) or getattr(container, "add_cost_item_uc", None)
    if create_uc is None:
        return jsonify({"error": {"code": "service_unavailable", "message": "Serviço de custos indisponível."}}), 503
    out = create_uc.execute(
        actor_id=g.current_user.id,
        project_id=project_uuid,
        item_type=item_type,
        category=str(body.get("category") or f"Observatório {country} ({q_class})")[:80],
        description=f"{desc} [Observatório {country} · {q_class}]",
        quantity=quantity,
        unit=base_unit,
        unit_price=unit_price,
        currency=currency,
        supplier_name=f"Viabiliza Price Observatory ({country} · {q_class})",
    )
    return jsonify(
        {
            "injected": True,
            "project_id": str(project_uuid),
            "cost_item": {
                "id": str(out.id),
                "description": out.description,
                "quantity": float(out.quantity),
                "unit_price": float(out.unit_price),
                "total_amount": float(out.total_amount),
                "currency": out.currency,
            },
        }
    ), 201
