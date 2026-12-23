from io import BytesIO
from flask import Blueprint, g, jsonify, request, send_file

from app.di.container import Container
from app.domain.exceptions.domain_exceptions import ValidationError
from app.presentation.decorators.rbac import require_auth


automation_bp = Blueprint("automation", __name__, url_prefix="/api/v1")


@automation_bp.get("/companies/nif/<string:nif>")
@require_auth
def lookup_company_nif(nif: str):
    """Consulta dados reais da empresa no portal AGT/MINFIN."""
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    result = container.lookup_company_by_nif_use_case.execute(nif)
    return jsonify(result), 200


@automation_bp.post("/companies/extract-document")
@require_auth
def extract_company_document():
    """Extrair NIF, nome, contactos, itens de proforma e balanços de PDF/DOCX/XLSX/CSV/TXT/Imagem."""
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro em falta"}}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": {"code": "validation_error", "message": "Nome de ficheiro inválido"}}), 400
    lower = file.filename.lower()
    allowed = (".pdf", ".txt", ".csv", ".docx", ".xlsx", ".xlsm", ".png", ".jpg", ".jpeg", ".webp")
    if not lower.endswith(allowed):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Formato não suportado. Utilize PDF, DOCX, XLSX, CSV, TXT ou imagem (PNG/JPG).",
                    }
                }
            ),
            400,
        )

    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    container: Container = automation_bp.container  # type: ignore[attr-defined]
    try:
        file_bytes = read_upload_bounded(file, max_bytes=8 * 1024 * 1024)
        result = container.extract_company_document_use_case.execute(
            file_bytes=file_bytes,
            filename=file.filename,
        )
    except (ValidationError, ValueError) as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(result), 200


@automation_bp.post("/companies/generate-proforma")
@require_auth
def generate_company_proforma():
    """Gera Factura Pró-Forma bancária inteligente (Aviso 10 BNA / BDA / BFA / BAI)."""
    body = request.get_json() or {}
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    try:
        result = container.generate_proforma_invoice_use_case.execute(
            sector=body.get("sector") or "agricultura",
            target_budget=body.get("target_budget"),
            client_name=body.get("client_name"),
            client_tax_id=body.get("client_tax_id"),
            client_address=body.get("client_address"),
            supplier_name=body.get("supplier_name"),
            supplier_nif=body.get("supplier_nif"),
            custom_items=body.get("custom_items"),
            tax_exempt=body.get("tax_exempt", True),
        )
    except ValueError as exc:
        return jsonify({"error": {"code": "proforma_generation_error", "message": str(exc)}}), 400
    except Exception as exc:
        from flask import current_app

        current_app.logger.warning("Proforma generation failed: %s", exc)
        return jsonify(
            {"error": {"code": "proforma_generation_error", "message": "Erro ao gerar pró-forma."}}
        ), 400
    return jsonify(result), 200


@automation_bp.post("/companies/proforma/download-pdf")
@require_auth
def download_company_proforma_pdf():
    """Converte Factura Pró-Forma estruturada para PDF bancário (rejeita HTML livre não-estruturado)."""
    body = request.get_json() or {}
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    proforma_data = body.get("proforma_data")

    if isinstance(proforma_data, dict) and proforma_data.get("items"):
        try:
            pdf_bytes, normalized = container.generate_proforma_invoice_use_case.render_pdf_from_data(
                proforma_data
            )
        except Exception:
            return jsonify({"error": {"code": "pdf_render_error", "message": "Erro ao gerar PDF"}}), 500
        raw_num = str(normalized.get("invoice_number") or "FP-2026")
    elif body.get("html") and not any(
        body.get(k) is not None for k in ("sector", "target_budget", "custom_items")
    ):
        return jsonify(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Envio directo de HTML arbitrário desactivado; envie proforma_data estruturado.",
                }
            }
        ), 400
    else:
        generated = container.generate_proforma_invoice_use_case.execute(
            sector=body.get("sector") or "agricultura",
            target_budget=body.get("target_budget"),
            client_name=body.get("client_name"),
            client_tax_id=body.get("client_tax_id"),
            client_address=body.get("client_address"),
            supplier_name=body.get("supplier_name"),
            supplier_nif=body.get("supplier_nif"),
            custom_items=body.get("custom_items"),
            tax_exempt=body.get("tax_exempt", True),
        )
        raw_num = str(generated.get("invoice_number") or "FP-2026")
        try:
            pdf_bytes = container.generate_proforma_invoice_use_case.render_pdf(
                generated["html"], proforma_data=generated
            )
        except Exception:
            return jsonify({"error": {"code": "pdf_render_error", "message": "Erro ao gerar PDF"}}), 500

    safe_num = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in raw_num) or "FP-2026"
    filename = f"Factura_ProForma_{safe_num}.pdf"

    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@automation_bp.get("/banks")
@require_auth
def list_financing_banks():
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    return jsonify(container.list_financing_banks_use_case.execute()), 200


@automation_bp.get("/validate/bi/<string:bi>")
@require_auth
def validate_bi(bi: str):
    """Valida Bilhete de Identidade angolano via Angola API."""
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    try:
        result = container.validate_angola_bi_use_case.execute(bi)
    except ValidationError as exc:
        return jsonify({"valid": False, "message": str(exc)}), 400
    return jsonify(result), 200


@automation_bp.get("/validate/phone/<string:phone>")
@require_auth
def validate_phone(phone: str):
    """Valida telefone angolano (9 dígitos, começa por 9) via Angola API."""
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    optional = request.args.get("optional", "false").lower() == "true"
    try:
        result = container.validate_angola_phone_use_case.execute(phone, optional=optional)
    except ValidationError as exc:
        return jsonify({"valid": False, "message": str(exc)}), 400
    return jsonify(result), 200


@automation_bp.get("/banks/<string:bank_code>/branches")
@require_auth
def list_bank_branches(bank_code: str):
    """Lista agências activas do banco (opcionalmente filtradas por província)."""
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    province = request.args.get("province")
    try:
        result = container.list_bank_branches_use_case.execute(bank_code, province=province)
    except ValidationError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify(result), 200


@automation_bp.get("/banks/<string:bank_code>/discount-rate")
@require_auth
def get_bank_discount_rate(bank_code: str):
    """Obtém taxa de juro/desconto real por scraping do site do banco."""
    container: Container = automation_bp.container  # type: ignore[attr-defined]
    sector = request.args.get("sector")
    result = container.get_bank_discount_rate_use_case.execute(
        bank_code, sector=sector
    )
    return jsonify(result), 200
