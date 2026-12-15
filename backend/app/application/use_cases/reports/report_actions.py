import html
import logging
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.application.interfaces.email_service import IEmailService
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.report_access_policy import ReportAccessPolicy
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.reports.mappers import to_report_output, to_submission_output
from app.config import Config
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.audit_entity_type import AuditEntityType
from app.domain.enums.bank_code import BankCode
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import (
    AuthorizationError,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.repositories.audit_trail_repository import IAuditTrailRepository
from app.domain.repositories.report_repository import (
    IBankSubmissionRepository,
    IReportRepository,
    IReportShareRepository,
)
from app.infrastructure.bank.bank_api_client import BankApiClient

logger = logging.getLogger(__name__)
CURRENT_PDF_LAYOUT_VERSION = "2026.12.v6"


def _resolve_frontend_base(config: Config | None) -> str:
    if config is not None:
        base = getattr(config, "FRONTEND_BASE_URL", None)
        if isinstance(base, str) and base.strip():
            return base.strip().rstrip("/")
    return "https://app.viabiliza-africa.com"


def _read_or_regenerate_pdf(
    *,
    reports: IReportRepository,
    report,
    aggregator=None,
    pdf_generator=None,
    config: Config | None = None,
) -> bytes:
    """Lê o PDF da cache/Storage; regenera se ausente (cold start) ou de versão editorial antiga."""
    meta = report.metadata if isinstance(report.metadata, dict) else {}
    layout_current = meta.get("pdf_layout_version") == CURRENT_PDF_LAYOUT_VERSION
    can_regenerate = aggregator is not None and pdf_generator is not None
    cache_path = (
        report.pdf_storage_path
        if (layout_current or not can_regenerate)
        else f"{report.pdf_storage_path}.{CURRENT_PDF_LAYOUT_VERSION}.pdf"
    )
    try:
        content = reports.read_pdf_bytes(cache_path)
        if content:
            return content
    except (FileNotFoundError, OSError):
        pass

    if not can_regenerate:
        raise EntityNotFoundError("Ficheiro PDF do relatório", str(report.id))

    logger.info(
        "Regenerating PDF artifact on-demand for report %s (layout=%s)",
        report.id,
        CURRENT_PDF_LAYOUT_VERSION,
    )
    bundle = aggregator.aggregate(
        report.project_id,
        report_currency=report.currency,
        report_language=report.language.value,
    )
    bundle.verification_hash = report.verification_hash
    bundle.template_style = meta.get("template_style", "modern")
    if meta.get("cover_style"):
        bundle.cover_model = meta.get("cover_style")
    if isinstance(meta.get("divider_presets"), dict):
        p_bd = dict(bundle.project.bankable_dossier) if isinstance(bundle.project.bankable_dossier, dict) else {}
        b_copy = dict(p_bd.get("branding")) if isinstance(p_bd.get("branding"), dict) else {}
        if meta.get("cover_style"):
            b_copy["cover_style"] = meta.get("cover_style")
        b_copy.update(meta.get("divider_presets") or {})
        p_bd["branding"] = b_copy
        bundle.project.bankable_dossier = p_bd
    bundle.deliverable_format = meta.get("deliverable_format", "feasibility_study")
    bundle.include_teacher_guide = bool(meta.get("include_teacher_guide", True))
    verify_url = f"{_resolve_frontend_base(config)}/verify/report/{report.verification_hash}"

    pdf_bytes = pdf_generator.generate(
        report.report_type,
        bundle,
        verification_url=verify_url,
        qr_image_b64=report.qr_code_image,
        template_style=bundle.template_style,
    )
    try:
        reports.write_pdf_bytes(report.pdf_storage_path, pdf_bytes)
        if cache_path != report.pdf_storage_path:
            reports.write_pdf_bytes(cache_path, pdf_bytes)
    except Exception as exc:
        logger.warning("Could not cache regenerated PDF (%s): %s", cache_path, exc)
    return pdf_bytes


def _read_or_generate_cached_artifact(
    *,
    reports: IReportRepository,
    report,
    suffix: str,
    generator,
) -> bytes:
    """Lê artefacto derivado (docx/pptx/xlsx/teaser_pdf) da cache/Storage; gera e grava em caso de falha."""
    base_path = getattr(report, "pdf_storage_path", None) or f"{report.project_id}/{report.id}.pdf"
    cache_path = f"{base_path}.{suffix}"
    if hasattr(reports, "read_pdf_bytes"):
        try:
            cached = reports.read_pdf_bytes(cache_path)
            if cached:
                return cached
        except (FileNotFoundError, OSError):
            pass

    payload = generator()
    if hasattr(reports, "write_pdf_bytes"):
        try:
            reports.write_pdf_bytes(cache_path, payload)
        except Exception as exc:
            logger.warning("Could not cache %s artifact (%s): %s", suffix, cache_path, exc)
    return payload


def _build_indicators_result_from_bundle(bundle) -> "FinancialAnalysisResult":
    from app.application.interfaces.financial_calculator import FinancialAnalysisResult, IndicatorResult
    from app.domain.value_objects.financial_assumptions import CashFlowProjection

    cf_data = bundle.cash_flows if isinstance(bundle.cash_flows, dict) else {}
    cash_flows = CashFlowProjection(
        years=cf_data.get("years", []),
        revenue=cf_data.get("revenue", []),
        opex=cf_data.get("opex", []),
        ebitda=cf_data.get("ebitda", []),
        depreciation=cf_data.get("depreciation", []),
        ebit=cf_data.get("ebit", []),
        interest=cf_data.get("interest", []),
        ebt=cf_data.get("ebt", []),
        tax=cf_data.get("tax", []),
        net_income=cf_data.get("net_income", []),
        free_cash_flow=cf_data.get("free_cash_flow", []),
        cumulative_fcf=cf_data.get("cumulative_fcf", []),
        fcfe=cf_data.get("fcfe", []),
        cfads=cf_data.get("cfads", []),
        debt_principal=cf_data.get("debt_principal", []),
        debt_service=cf_data.get("debt_service", []),
        debt_balance=cf_data.get("debt_balance", []),
        dscr_annual=cf_data.get("dscr_annual", []),
        working_capital=cf_data.get("working_capital", []),
        delta_working_capital=cf_data.get("delta_working_capital", []),
        closing_cash=cf_data.get("closing_cash", []),
        balance_sheet=cf_data.get("balance_sheet", []),
        capex_initial=float(cf_data.get("capex_initial") or 0.0),
        nfm_initial=float(cf_data.get("nfm_initial") or 0.0),
        global_investment_i0=float(cf_data.get("global_investment_i0") or 0.0),
        salvage_terminal=float(cf_data.get("salvage_terminal") or 0.0),
    )
    indicators = [
        IndicatorResult(
            key=str(i.get("key") or ""),
            label=str(i.get("label") or ""),
            value=i.get("value"),
            unit=str(i.get("unit") or ""),
            category=str(i.get("category") or "geral"),
        )
        for i in (bundle.indicators or [])
        if isinstance(i, dict)
    ]
    return FinancialAnalysisResult(
        indicators=indicators,
        indicators_by_category={},
        cash_flows=cash_flows,
        summary=dict(bundle.indicators_summary or {}),
    )


class CheckReportPrerequisitesUseCase:
    """Verifica pré-requisitos em falta antes de gerar um relatório."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        prerequisites,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._prerequisites = prerequisites

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_type: str = "international",
        currency: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_download(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para consultar pré-requisitos")
        if not ReportType.is_valid(report_type):
            raise ValidationError(f"Tipo inválido. Valores: {', '.join(ReportType.values())}")
        rtype = ReportType(report_type)
        proj_ccy = ctx.project.currency.value if ctx.project.currency else "AOA"
        resolved_ccy = (currency or proj_ccy).strip().upper()
        pending = self._prerequisites.collect_pending(project_id, rtype, currency=resolved_ccy)
        return {
            "ready": len(pending) == 0,
            "pending": pending,
            "report_type": rtype.value,
            "currency": resolved_ccy,
        }


class UpdateReportBrandingUseCase:
    """Actualiza identidade visual, licença de consultoria, modelo de capa, divisores e logótipo."""

    _TEXT_KEYS = (
        "consultancy_name",
        "consultancy_license",
        "consultancy_phone",
        "consultancy_email",
        "signatory_name",
        "signatory_category",
        "signatory_order",
        "signatory_license",
        "historical_accountant_name",
        "historical_accountant_order",
        "historical_accountant_license",
        "engineering_reviewer_name",
        "engineering_reviewer_order",
        "engineering_reviewer_license",
        "engineering_specialty",
    )
    _BOOL_KEYS = ("certified_joint_seal",)
    _PRESET_KEYS = (
        "cover_style",
        "divider_i_preset",
        "divider_ii_preset",
        "divider_iii_preset",
        "divider_iv_preset",
    )
    _IMG_KEYS = (
        "promoter_logo",
        "consultancy_logo",
        "cover_image",
        "divider_i_image",
        "divider_ii_image",
        "divider_iii_image",
        "divider_iv_image",
    )

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        project_repository,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._projects = project_repository
        self._subscriptions = subscription_service

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        branding: dict,
    ) -> dict:
        from app.domain.catalog.report_cover_catalog import (
            get_cover_model,
            get_divider_preset,
        )

        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_generate(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para configurar identidade visual de relatórios")

        existing_dossier = (
            dict(ctx.project.bankable_dossier)
            if isinstance(getattr(ctx.project, "bankable_dossier", None), dict)
            else {}
        )
        current_brand = (
            dict(existing_dossier.get("branding"))
            if isinstance(existing_dossier.get("branding"), dict)
            else {}
        )
        for key in self._TEXT_KEYS:
            if key in branding:
                val = (branding.get(key) or "").strip()
                if val:
                    current_brand[key] = val
                else:
                    current_brand.pop(key, None)

        for key in self._BOOL_KEYS:
            if key in branding:
                if branding.get(key) is None:
                    current_brand.pop(key, None)
                else:
                    current_brand[key] = bool(branding.get(key))

        for key in self._PRESET_KEYS:
            if key in branding:
                val = (branding.get(key) or "").strip().lower()
                if not val:
                    current_brand.pop(key, None)
                    continue
                if key == "cover_style":
                    c_meta = get_cover_model(val)
                    if self._subscriptions and c_meta.get("tier") == "premium":
                        self._subscriptions.ensure_premium_report_covers(
                            ctx.actor, item_label=f"modelo de capa «{c_meta['label_pt']}»"
                        )
                    current_brand[key] = c_meta["id"]
                else:
                    d_meta = get_divider_preset(val)
                    if not d_meta:
                        raise ValidationError(f"Modelo de página intercalar inválido: {val}")
                    if self._subscriptions and d_meta.get("tier") == "premium":
                        self._subscriptions.ensure_premium_report_covers(
                            ctx.actor, item_label=f"divisor «{d_meta['label_pt']}»"
                        )
                    current_brand[key] = d_meta["id"]

        for key in self._IMG_KEYS:
            if key in branding:
                val = branding.get(key)
                if isinstance(val, str) and val.strip():
                    cleaned = val.strip()
                    if not cleaned.startswith("data:image/"):
                        raise ValidationError(f"Imagem inválida para {key}: envie um ficheiro PNG ou JPEG válido.")
                    current_brand[key] = cleaned
                elif val is None or val == "":
                    current_brand.pop(key, None)

        existing_dossier["branding"] = current_brand
        self._projects.update(project_id, bankable_dossier=existing_dossier)
        return {"branding": current_brand}


class ListReportsUseCase:
    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository

    def execute(self, *, actor_id: UUID, project_id: UUID, limit: int = 20, offset: int = 0) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_download(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para listar relatórios")
        safe_limit = min(max(int(limit), 1), 100)
        safe_offset = max(int(offset), 0)
        all_items = self._reports.find_by_project(project_id, limit=min(safe_offset + safe_limit, 200))
        sliced = all_items[safe_offset : safe_offset + safe_limit]
        return {"items": [to_report_output(r) for r in sliced], "total": len(all_items)}


class GetReportUseCase:
    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository

    def execute(self, *, actor_id: UUID, project_id: UUID, report_id: UUID) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_download(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão")
        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))
        return to_report_output(report)


class DownloadReportUseCase:
    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
        aggregator=None,
        docx_generator=None,
        config: Config | None = None,
        pdf_generator=None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository
        self._aggregator = aggregator
        self._docx = docx_generator
        self._config = config
        self._pdf = pdf_generator

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_id: UUID,
        inline: bool = False,
        file_format: str = "pdf",
    ) -> tuple[bytes, str, bool]:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_download(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para descarregar relatórios")
        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))

        fmt = (file_format or "pdf").lower().strip()
        if fmt == "xlsx":
            if self._aggregator is None:
                raise ValidationError("Exportação Excel (.xlsx) não configurada neste servidor")
            meta = report.metadata if isinstance(report.metadata, dict) else {}

            if report.report_type == ReportType.ACADEMIC:
                from app.infrastructure.excel.academic_excel_exporter import AcademicExcelExporter

                def _gen_academic_xlsx() -> bytes:
                    bundle = self._aggregator.aggregate(
                        project_id,
                        report_currency=report.currency,
                        report_language=report.language.value,
                    )
                    bundle.verification_hash = report.verification_hash
                    bundle.template_style = meta.get("template_style", "classic")
                    bundle.include_teacher_guide = bool(meta.get("include_teacher_guide", True))
                    return AcademicExcelExporter().export(bundle)

                xlsx_bytes = _read_or_generate_cached_artifact(
                    reports=self._reports, report=report, suffix="xlsx", generator=_gen_academic_xlsx
                )
                filename = f"Academia_Caso_Estudo_{report.id}.xlsx"
                return xlsx_bytes, filename, False

            if report.report_type == ReportType.BDA:
                from app.infrastructure.excel.bda_excel_exporter import BdaExcelExporter

                def _gen_bda_xlsx() -> bytes:
                    bundle = self._aggregator.aggregate(
                        project_id,
                        report_currency=report.currency,
                        report_language=report.language.value,
                    )
                    bundle.verification_hash = report.verification_hash
                    bundle.template_style = meta.get("template_style", "classic")
                    bundle.deliverable_format = meta.get("deliverable_format", "feasibility_study")
                    return BdaExcelExporter().export(bundle)

                xlsx_bytes = _read_or_generate_cached_artifact(
                    reports=self._reports, report=report, suffix="xlsx", generator=_gen_bda_xlsx
                )
                filename = f"BDA_Formulario_{report.id}.xlsx"
                return xlsx_bytes, filename, False

            from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter

            def _gen_indicators_xlsx() -> bytes:
                bundle = self._aggregator.aggregate(
                    project_id,
                    report_currency=report.currency,
                    report_language=report.language.value,
                )
                analysis_res = _build_indicators_result_from_bundle(bundle)
                bd_brand = (
                    (bundle.project.bankable_dossier or {}).get("branding")
                    if isinstance(getattr(bundle.project, "bankable_dossier", None), dict)
                    else None
                )
                return IndicatorsExcelExporter().export(
                    analysis_res,
                    project_name=bundle.project.name,
                    company_name=bundle.project.company_name,
                    sector=bundle.project.sector,
                    country=bundle.project.country,
                    currency=report.currency,
                    exchange_rate=float(getattr(bundle, "exchange_rate", 1.0) or 1.0),
                    assumptions=bundle.assumptions,
                    calculation_hash=report.verification_hash,
                    analysis_date=report.created_at,
                    indicators_count=len(bundle.indicators or []),
                    language=report.language.value,
                    cost_items=bundle.cost_items,
                    sensitivity=bundle.sensitivity,
                    investment_amount=float(bundle.project.investment_amount or 0.0),
                    horizon_years=bundle.project.horizon_years,
                    branding=bd_brand or getattr(bundle, "branding", None),
                    project_mode=getattr(bundle.project, "project_mode", "greenfield"),
                )

            xlsx_bytes = _read_or_generate_cached_artifact(
                reports=self._reports, report=report, suffix="xlsx", generator=_gen_indicators_xlsx
            )
            filename = f"ViabilizA_Modelo_{report.report_type.value}_{report.id}.xlsx"
            return xlsx_bytes, filename, False

        if fmt == "docx":
            if self._aggregator is None or self._docx is None:
                raise ValidationError("Exportação Word (.docx) não configurada neste servidor")

            def _gen_docx() -> bytes:
                bundle = self._aggregator.aggregate(
                    project_id,
                    report_currency=report.currency,
                    report_language=report.language.value,
                )
                bundle.verification_hash = report.verification_hash
                base_url = _resolve_frontend_base(self._config)
                verify_url = f"{base_url}/verify/report/{report.verification_hash}"
                meta = report.metadata if isinstance(report.metadata, dict) else {}
                bundle.template_style = meta.get("template_style", "classic")
                bundle.deliverable_format = meta.get("deliverable_format", "feasibility_study")
                bundle.include_teacher_guide = bool(meta.get("include_teacher_guide", True))
                return self._docx.generate(
                    report.report_type,
                    bundle,
                    verification_url=verify_url,
                    qr_image_b64=report.qr_code_image,
                    template_style=bundle.template_style,
                )

            docx_bytes = _read_or_generate_cached_artifact(
                reports=self._reports, report=report, suffix="docx", generator=_gen_docx
            )
            filename = f"relatorio_{report.report_type.value}_{report.id}.docx"
            return docx_bytes, filename, False

        if fmt == "pptx":
            if self._aggregator is None:
                raise ValidationError("Exportação PowerPoint (.pptx) não configurada neste servidor")
            from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator

            lecture_mode = report.report_type == ReportType.ACADEMIC

            def _gen_pptx() -> bytes:
                bundle = self._aggregator.aggregate(
                    project_id,
                    report_currency=report.currency,
                    report_language=report.language.value,
                )
                bundle.verification_hash = report.verification_hash
                meta = report.metadata if isinstance(report.metadata, dict) else {}
                bundle.template_style = meta.get("template_style", "modern")
                bundle.deliverable_format = meta.get("deliverable_format", "investment_memo")
                bundle.include_teacher_guide = bool(meta.get("include_teacher_guide", True))
                inst_code = report.report_type.value if report.report_type.is_institutional_model() else None
                base_url = _resolve_frontend_base(self._config)
                verify_url = f"{base_url}/verify/report/{report.verification_hash}"
                return PitchDeckPptxGenerator().generate(
                    bundle,
                    verification_url=verify_url,
                    qr_image_b64=report.qr_code_image,
                    template_style=bundle.template_style,
                    lecture_mode=lecture_mode,
                    institutional_model=inst_code,
                )

            pptx_bytes = _read_or_generate_cached_artifact(
                reports=self._reports, report=report, suffix="pptx", generator=_gen_pptx
            )
            prefix = "aula_didactica" if lecture_mode else "pitch_deck"
            filename = f"{prefix}_{report.project_id}_{report.id}.pptx"
            return pptx_bytes, filename, False

        if fmt == "teaser_pdf":
            if self._aggregator is None:
                raise ValidationError("Resumo Executivo 2 Páginas não configurado neste servidor")
            from app.infrastructure.pdf.international_report import InternationalReportPdf

            def _gen_teaser_pdf() -> bytes:
                bundle = self._aggregator.aggregate(
                    project_id,
                    report_currency=report.currency,
                    report_language=report.language.value,
                )
                bundle.verification_hash = report.verification_hash
                meta = report.metadata if isinstance(report.metadata, dict) else {}
                bundle.template_style = meta.get("template_style", "classic")
                bundle.deliverable_format = "executive_summary_2p"
                base_url = _resolve_frontend_base(self._config)
                verify_url = f"{base_url}/verify/report/{report.verification_hash}"
                return InternationalReportPdf(
                    bundle,
                    verification_url=verify_url,
                    qr_image_b64=report.qr_code_image,
                    template_style=bundle.template_style,
                    summary_2p=True,
                    institutional_model=report.report_type.value if report.report_type.is_institutional_model() else None,
                ).build()

            teaser_bytes = _read_or_generate_cached_artifact(
                reports=self._reports, report=report, suffix="teaser.pdf", generator=_gen_teaser_pdf
            )
            filename = f"resumo_executivo_2p_{report.id}.pdf"
            return teaser_bytes, filename, False

        content = _read_or_regenerate_pdf(
            reports=self._reports,
            report=report,
            aggregator=self._aggregator,
            pdf_generator=self._pdf,
            config=self._config,
        )
        filename = f"relatorio_{report.report_type.value}_{report.id}.pdf"
        return content, filename, inline


class SendReportEmailUseCase:
    """UC04 / UC31 — Enviar relatório por email (PDF anexo + auditoria)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
        email_service: IEmailService,
        audit_repository: IAuditTrailRepository,
        aggregator=None,
        pdf_generator=None,
        config: Config | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository
        self._email = email_service
        self._audit = audit_repository
        self._aggregator = aggregator
        self._pdf = pdf_generator
        self._config = config

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_id: UUID,
        to_email: str,
        subject: str | None = None,
        message: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_send_email_or_whatsapp(ctx.actor, ctx.project):
            raise AuthorizationError("Não tem permissão para enviar relatórios por email")

        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))

        recipient = to_email.strip().lower()
        if not recipient or "@" not in recipient:
            raise ValidationError("Email de destino inválido")

        is_en = report.language.value == "en"
        default_subject = f"ViabilizA+ África — {report.title}"
        resolved_subject = (subject or "").strip() or default_subject
        if is_en and not (subject or "").strip():
            resolved_subject = f"ViabilizA+ África — {report.title}"

        if (message or "").strip():
            body = message.strip()
        elif is_en:
            body = f"Please find attached the report «{report.title}» for project {ctx.project.name}."
        else:
            body = f"Segue em anexo o relatório «{report.title}» do projecto {ctx.project.name}."

        pdf = _read_or_regenerate_pdf(
            reports=self._reports,
            report=report,
            aggregator=self._aggregator,
            pdf_generator=self._pdf,
            config=self._config,
        )
        filename = f"relatorio_{report.report_type.value}_{report.id}.pdf"

        safe_body_html = html.escape(body).replace("\n", "<br/>")
        safe_filename = html.escape(filename)
        safe_project_name = html.escape(ctx.project.name)
        safe_hash = html.escape(str(report.verification_hash or ""))

        if is_en:
            body_html = (
                "<div style='font-family:Segoe UI,Arial,sans-serif;color:#18181b;line-height:1.55'>"
                f"<p>Hello,</p>"
                f"<p>{safe_body_html}</p>"
                "<p style='margin-top:20px;padding:14px 16px;background:#ecfdf5;border-radius:10px;"
                "border:1px solid #a7f3d0'>"
                f"<strong>Attachment:</strong> {safe_filename}<br/>"
                f"<strong>Project:</strong> {safe_project_name}<br/>"
                f"<strong>Type:</strong> {html.escape(report.report_type.label())} · {report.language.value.upper()} · {html.escape(str(report.currency))}<br/>"
                f"<strong>SHA-256 Hash:</strong> "
                f"<span style='font-family:monospace;font-size:12px'>{safe_hash}</span>"
                "</p>"
                "<p style='color:#71717a;font-size:12px;margin-top:24px'>"
                "Document generated and sent by ViabilizA+ África platform."
                "</p></div>"
            )
            body_text = (
                f"{body}\n\n"
                f"Attachment: {filename}\n"
                f"Project: {ctx.project.name}\n"
                f"Hash: {report.verification_hash}\n"
            )
        else:
            body_html = (
                "<div style='font-family:Segoe UI,Arial,sans-serif;color:#18181b;line-height:1.55'>"
                f"<p>Olá,</p>"
                f"<p>{safe_body_html}</p>"
                "<p style='margin-top:20px;padding:14px 16px;background:#ecfdf5;border-radius:10px;"
                "border:1px solid #a7f3d0'>"
                f"<strong>Anexo:</strong> {safe_filename}<br/>"
                f"<strong>Projecto:</strong> {safe_project_name}<br/>"
                f"<strong>Tipo:</strong> {html.escape(report.report_type.label())} · {report.language.value.upper()} · {html.escape(str(report.currency))}<br/>"
                f"<strong>Hash SHA-256:</strong> "
                f"<span style='font-family:monospace;font-size:12px'>{safe_hash}</span>"
                "</p>"
                "<p style='color:#71717a;font-size:12px;margin-top:24px'>"
                "Documento gerado e enviado pela plataforma ViabilizA+ África."
                "</p></div>"
            )
            body_text = (
                f"{body}\n\n"
                f"Anexo: {filename}\n"
                f"Projecto: {ctx.project.name}\n"
                f"Hash: {report.verification_hash}\n"
            )

        from datetime import datetime, timezone

        sent_at = datetime.now(timezone.utc).isoformat()

        # Envio síncrono seguro (serverless-friendly): só regista auditoria após entrega confirmada
        self._email.send_report_email(
            recipient,
            subject=resolved_subject,
            body_html=body_html,
            body_text=body_text,
            pdf_bytes=pdf,
            filename=filename,
        )

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.REPORT,
            entity_id=report.id,
            action=AuditAction.REPORT_SENT_EMAIL,
            actor_id=actor_id,
            data_hash=report.verification_hash,
            metadata={
                "to": recipient,
                "recipient": recipient,
                "subject": resolved_subject,
                "sent_at": sent_at,
                "report_title": report.title,
                "report_type": report.report_type.value,
                "filename": filename,
                "file_size_bytes": len(pdf),
                "delivery": "sync",
            },
        )

        return {
            "message": "Relatório enviado por email com sucesso (anexo PDF)",
            "to": recipient,
            "subject": resolved_subject,
            "sent_at": sent_at,
            "verification_hash": report.verification_hash,
            "async": False,
        }


class ShareReportWhatsAppUseCase:
    """UC32 — Link temporário (7 dias) para WhatsApp."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
        share_repository: IReportShareRepository,
        audit_repository: IAuditTrailRepository,
        config: Config,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository
        self._shares = share_repository
        self._audit = audit_repository
        self._config = config

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_id: UUID,
        phone: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_send_email_or_whatsapp(ctx.actor, ctx.project):
            raise AuthorizationError("Não tem permissão para partilhar relatórios")

        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))

        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(days=self._config.REPORT_SHARE_DAYS)
        link = self._shares.create(
            report_id=report.id,
            token=token,
            expires_at=expires,
            created_by=actor_id,
        )

        share_url = f"{self._config.REPORT_SHARE_BASE_URL}/{token}"
        text = f"Relatório ViabilizA+ África: {report.title}\n{share_url}"
        whatsapp_url = f"{self._config.WHATSAPP_SHARE_BASE_URL}{text.replace(' ', '%20')}"
        if phone:
            whatsapp_url = f"https://wa.me/{phone.lstrip('+')}?text={text.replace(' ', '%20')}"

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.REPORT,
            entity_id=report.id,
            action=AuditAction.REPORT_SHARED,
            actor_id=actor_id,
            data_hash=report.verification_hash,
            metadata={"expires_at": expires.isoformat()},
        )

        return {
            "share_url": share_url,
            "whatsapp_url": whatsapp_url,
            "expires_at": link.expires_at.isoformat(),
            "valid_days": self._config.REPORT_SHARE_DAYS,
        }


class SubmitReportToBankUseCase:
    """UC34 — Enviar relatório para banco via API."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
        bank_repository: IBankSubmissionRepository,
        bank_client: BankApiClient,
        audit_repository: IAuditTrailRepository,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository
        self._banks = bank_repository
        self._client = bank_client
        self._audit = audit_repository
        self._subscriptions = subscription_service

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_id: UUID,
        bank_code: str,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_submit_to_bank(ctx.actor, ctx.project):
            raise AuthorizationError("Não tem permissão para submeter a bancos")

        if not BankCode.is_valid(bank_code):
            raise ValidationError(f"Banco inválido. Valores: {', '.join(BankCode.values())}")

        if self._subscriptions:
            self._subscriptions.ensure_bank_api(ctx.actor)

        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))

        project_payload = {
            "id": str(ctx.project.id),
            "name": ctx.project.name,
            "company": ctx.project.company_name,
            "tax_id": ctx.project.company_tax_id,
            "sector": ctx.project.sector.value,
            "country": ctx.project.country.value,
            "investment": str(ctx.project.investment_amount),
        }

        result = self._client.submit(
            BankCode(bank_code),
            project_payload=project_payload,
            report_hash=report.verification_hash,
            pdf_size=report.file_size_bytes,
        )

        submission = self._banks.create(
            report_id=report.id,
            project_id=project_id,
            bank_code=BankCode(bank_code),
            status=result.get("status", "submitted"),
            request_payload=project_payload,
            response_payload=result,
            external_ref=result.get("external_ref"),
            submitted_by=actor_id,
        )

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.REPORT,
            entity_id=report.id,
            action=AuditAction.REPORT_SUBMITTED_BANK,
            actor_id=actor_id,
            data_hash=report.verification_hash,
            metadata={"bank": bank_code, "ref": result.get("external_ref")},
        )

        return to_submission_output(submission)


class PrintReportUseCase:
    """UC06 — Impressão com registo em auditoria."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        report_repository: IReportRepository,
        audit_repository: IAuditTrailRepository,
        aggregator=None,
        pdf_generator=None,
        config: Config | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._reports = report_repository
        self._audit = audit_repository
        self._aggregator = aggregator
        self._pdf = pdf_generator
        self._config = config

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_id: UUID,
    ) -> tuple[bytes, str]:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_download(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para imprimir relatórios")

        report = self._reports.find_by_id(report_id)
        if report is None or report.project_id != project_id:
            raise EntityNotFoundError("Relatório", str(report_id))

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.REPORT,
            entity_id=report.id,
            action=AuditAction.REPORT_PRINTED,
            actor_id=actor_id,
            data_hash=report.verification_hash,
        )

        content = _read_or_regenerate_pdf(
            reports=self._reports,
            report=report,
            aggregator=self._aggregator,
            pdf_generator=self._pdf,
            config=self._config,
        )
        filename = f"relatorio_{report.report_type.value}_{report.id}.pdf"
        return content, filename


class GetSharedReportUseCase:
    """Download público via token WhatsApp (UC32)."""

    def __init__(
        self,
        share_repository: IReportShareRepository,
        report_repository: IReportRepository,
        aggregator=None,
        pdf_generator=None,
        config: Config | None = None,
    ) -> None:
        self._shares = share_repository
        self._reports = report_repository
        self._aggregator = aggregator
        self._pdf = pdf_generator
        self._config = config

    def execute(self, *, token: str) -> tuple[bytes, str]:
        link = self._shares.find_by_token(token)
        if link is None:
            raise EntityNotFoundError("Link", token)
        if link.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
            raise ValidationError("Link expirado (validade de 7 dias)")

        report = self._reports.find_by_id(link.report_id)
        if report is None:
            raise EntityNotFoundError("Relatório", str(link.report_id))

        content = _read_or_regenerate_pdf(
            reports=self._reports,
            report=report,
            aggregator=self._aggregator,
            pdf_generator=self._pdf,
            config=self._config,
        )
        filename = f"relatorio_{report.report_type.value}.pdf"
        return content, filename
