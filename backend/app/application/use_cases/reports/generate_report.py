import json
from uuid import UUID

from app.application.interfaces.hash_service import IHashService
from app.application.interfaces.qr_code_service import IQRCodeService
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.report_access_policy import ReportAccessPolicy
from app.application.services.subscription_service import SubscriptionService
from app.application.services.report_data_aggregator import ReportDataAggregator
from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
from app.application.services.study_integrity_validator import StudyIntegrityValidator
from app.application.use_cases.reports.mappers import to_report_output
from app.application.use_cases.reports.report_actions import CURRENT_PDF_LAYOUT_VERSION
from app.config import Config
from app.domain.catalog.report_i18n_fr import trilingue
from app.domain.catalog.signatory_compliance import (
    build_signatory_audit_digest,
    extract_signatory_profile,
)
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.audit_entity_type import AuditEntityType
from app.domain.enums.currency import Currency
from app.domain.enums.report_deliverable import ReportDeliverable
from app.domain.enums.report_language import ReportLanguage
from app.domain.enums.report_template import ReportTemplate
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError
from app.domain.repositories.audit_trail_repository import IAuditTrailRepository
from app.application.services.notification_service import NotificationService
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.repositories.project_share_repository import IProjectShareRepository
from app.domain.repositories.report_repository import IReportRepository
from app.infrastructure.pdf.report_generator import ReportPdfGenerator


class GenerateReportUseCase:
    """UC28, UC29, UC30 — Gerar relatórios PDF institucionais."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        report_policy: ReportAccessPolicy,
        aggregator: ReportDataAggregator,
        prerequisites: ReportPrerequisitesValidator,
        report_repository: IReportRepository,
        pdf_generator: ReportPdfGenerator,
        hash_service: IHashService,
        qr_service: IQRCodeService,
        audit_repository: IAuditTrailRepository,
        config: Config,
        subscription_service: SubscriptionService | None = None,
        notification_service: NotificationService | None = None,
        project_share_repository: IProjectShareRepository | None = None,
        integrity_validator: StudyIntegrityValidator | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = report_policy
        self._aggregator = aggregator
        self._prerequisites = prerequisites
        self._reports = report_repository
        self._pdf = pdf_generator
        self._hash = hash_service
        self._qr = qr_service
        self._audit = audit_repository
        self._config = config
        self._subscriptions = subscription_service
        self._notifications = notification_service
        self._shares = project_share_repository
        self._integrity = integrity_validator or StudyIntegrityValidator()
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        report_type: str,
        language: str = "pt",
        currency: str | None = None,
        print_optimized: bool = False,
        template_style: str = "classic",
        cover_style: str | None = None,
        divider_presets: dict | None = None,
        deliverable_format: str = "feasibility_study",
        include_teacher_guide: bool = True,
    ) -> dict:
        from app.domain.catalog.country_packs import get_country_official_language
        from app.domain.catalog.report_cover_catalog import (
            get_cover_model,
            get_divider_preset,
            is_valid_cover_model,
        )

        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_generate(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Não tem permissão para gerar relatórios")

        project_currency = ctx.project.currency.value if ctx.project.currency else "AOA"
        resolved_currency = (currency or project_currency).strip().upper()
        if str(language or "").strip().lower() == "auto":
            country_code = ctx.project.country.value if hasattr(ctx.project.country, "value") else str(ctx.project.country or "AO")
            language = get_country_official_language(country_code)

        if not ReportType.is_valid(report_type):
            raise ValidationError(f"Tipo inválido. Valores: {', '.join(ReportType.values())}")
        if not ReportLanguage.is_valid(language):
            raise ValidationError(f"Idioma inválido. Valores: {', '.join(ReportLanguage.values())}")
        if not Currency.is_valid(resolved_currency):
            raise ValidationError(f"Moeda inválida. Valores: {', '.join(Currency.values())}")
        resolved_style = (template_style or "classic").strip().lower()
        if not ReportTemplate.is_valid(resolved_style):
            raise ValidationError(f"Modelo visual inválido. Valores: {', '.join(ReportTemplate.values())}")

        dossier = ctx.project.bankable_dossier if isinstance(getattr(ctx.project, "bankable_dossier", None), dict) else {}
        saved_branding = dossier.get("branding") if isinstance(dossier.get("branding"), dict) else {}
        resolved_cover = (cover_style or saved_branding.get("cover_style") or "sector_flag_white").strip().lower()
        if not is_valid_cover_model(resolved_cover):
            raise ValidationError("Modelo de capa inválido.")

        cover_meta = get_cover_model(resolved_cover)
        if self._subscriptions and cover_meta.get("tier") == "premium":
            self._subscriptions.ensure_premium_report_covers(
                ctx.actor, item_label=f"modelo de capa «{cover_meta['label_pt']}»"
            )

        effective_dividers: dict[str, str] = {}
        for part_k in ("i", "ii", "iii", "iv"):
            req_val = (divider_presets or {}).get(part_k) or (divider_presets or {}).get(part_k.upper())
            preset_val = req_val or saved_branding.get(f"divider_{part_k}_preset")
            if preset_val:
                p_meta = get_divider_preset(str(preset_val))
                if not p_meta:
                    raise ValidationError(f"Divisor inválido para Parte {part_k.upper()}.")
                if self._subscriptions and p_meta.get("tier") == "premium":
                    self._subscriptions.ensure_premium_report_covers(
                        ctx.actor, item_label=f"divisor «{p_meta['label_pt']}»"
                    )
                effective_dividers[f"divider_{part_k}_preset"] = p_meta["id"]

        rtype = ReportType(report_type)
        tpl = ReportTemplate(resolved_style)
        if self._subscriptions:
            self._subscriptions.ensure_report_type(ctx.actor, rtype)

        self._prerequisites.validate(project_id, rtype, currency=resolved_currency)

        data = self._aggregator.aggregate(
            project_id, report_currency=resolved_currency, report_language=language
        )
        data.template_style = tpl.value
        data.cover_model = cover_meta["id"]
        if effective_dividers or cover_meta["id"]:
            p_bd = dict(data.project.bankable_dossier) if isinstance(data.project.bankable_dossier, dict) else {}
            b_copy = dict(p_bd.get("branding")) if isinstance(p_bd.get("branding"), dict) else {}
            b_copy["cover_style"] = cover_meta["id"]
            b_copy.update(effective_dividers)
            p_bd["branding"] = b_copy
            data.project.bankable_dossier = p_bd
            # Persiste escolhas explícitas de capa/divisores no dossier do projecto entre recarregamentos
            if self._projects is not None and (cover_style is not None or divider_presets):
                persisted_bd = dict(dossier)
                persisted_brand = dict(saved_branding)
                persisted_brand["cover_style"] = cover_meta["id"]
                persisted_brand.update(effective_dividers)
                persisted_bd["branding"] = persisted_brand
                self._projects.update(project_id, bankable_dossier=persisted_bd)
        data.deliverable_format = ReportDeliverable.resolve(deliverable_format).value
        data.include_teacher_guide = bool(include_teacher_guide)

        if not data.indicators:
            raise ValidationError(
                "Execute o cálculo de indicadores (Módulo 4) antes de gerar o relatório"
            )

        integrity = self._integrity.validate_study_integrity(data)
        if not integrity.is_valid:
            raise ValidationError(
                "Falha de integridade matemática (V2.0): " + " | ".join(integrity.errors)
            )
        data.integrity_warnings = integrity.warnings

        assumptions_digest = self._hash.hash_string(
            json.dumps(data.assumptions or {}, sort_keys=True, default=str)
        )
        cost_items_digest = self._hash.hash_string(
            json.dumps(data.cost_items or [], sort_keys=True, default=str)
        )
        cash_flows_digest = self._hash.hash_string(
            json.dumps(data.cash_flows or {}, sort_keys=True, default=str)
        )

        p_dossier = data.project.bankable_dossier if isinstance(data.project.bankable_dossier, dict) else {}
        eff_branding = p_dossier.get("branding") if isinstance(p_dossier.get("branding"), dict) else {}
        if not eff_branding and isinstance(getattr(data, "branding", None), dict):
            eff_branding = data.branding
        signatory_profile = extract_signatory_profile(
            eff_branding,
            country_code=getattr(data.project, "country", "AO"),
            project_mode=getattr(data.project, "project_mode", "greenfield"),
            lang=language,
        )
        signatory_digest = (
            build_signatory_audit_digest(signatory_profile)
            if (
                signatory_profile.get("has_explicit_signatory")
                or signatory_profile.get("has_historical_accountant")
                or signatory_profile.get("has_engineering_reviewer")
            )
            else None
        )

        hash_payload = {
            "project_id": str(project_id),
            "type": report_type,
            "language": language,
            "currency": resolved_currency,
            "template_style": tpl.value,
            "deliverable_format": data.deliverable_format,
            "assumptions_digest": assumptions_digest,
            "cost_items_digest": cost_items_digest,
            "cash_flows_digest": cash_flows_digest,
            "summary": data.indicators_summary,
        }
        if signatory_digest:
            hash_payload["signatory"] = signatory_digest

        hash_input = json.dumps(
            hash_payload,
            sort_keys=True,
            default=str,
        )
        verification_hash = self._hash.hash_string(hash_input)
        data.verification_hash = verification_hash
        verify_url = f"{self._config.FRONTEND_BASE_URL}/verify/report/{verification_hash}"
        qr = self._qr.generate(verify_url)

        pdf_bytes = self._pdf.generate(
            rtype,
            data,
            verification_url=verify_url,
            qr_image_b64=qr.image_base64,
            print_optimized=print_optimized,
            template_style=tpl.value,
        )

        storage_path = self._reports.store_pdf(project_id, pdf_bytes)
        title = f"{rtype.label()} — {ctx.project.name}"

        report = self._reports.create(
            project_id=project_id,
            report_type=rtype,
            language=ReportLanguage(language),
            currency=resolved_currency,
            title=title,
            verification_hash=verification_hash,
            pdf_storage_path=storage_path,
            file_size_bytes=len(pdf_bytes),
            qr_code_data=qr.data,
            qr_code_image=qr.image_base64,
            metadata={
                "status": "ready",
                "pdf_layout_version": CURRENT_PDF_LAYOUT_VERSION,
                "sections": 22 if (rtype == ReportType.INTERNATIONAL or rtype.is_institutional_model()) else (10 if rtype == ReportType.ACADEMIC else None),
                "print_optimized": print_optimized,
                "indicators_count": len(data.indicators),
                "template_style": tpl.value,
                "template_label": tpl.label(language),
                "cover_style": cover_meta["id"],
                "divider_presets": effective_dividers,
                "deliverable_format": data.deliverable_format,
                "include_teacher_guide": bool(include_teacher_guide),
                **({"signatory": signatory_digest} if signatory_digest else {}),
            },
            generated_by=actor_id,
        )

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.REPORT,
            entity_id=report.id,
            action=AuditAction.REPORT_GENERATED,
            actor_id=actor_id,
            data_hash=verification_hash,
            metadata={"report_type": report_type},
        )

        if self._notifications:
            notify_ids = [ctx.project.owner_id]
            if self._shares:
                notify_ids.extend(s.user_id for s in self._shares.find_by_project(project_id))
            for uid in {u for u in notify_ids if u != actor_id}:
                self._notifications.notify(
                    user_id=uid,
                    type="report_ready",
                    title="Relatório gerado",
                    body=f"{rtype.label()} — {ctx.project.name}",
                    href=f"/projects/{project_id}",
                    project_id=project_id,
                )

        output = to_report_output(report)
        output["download_url"] = f"/api/v1/projects/{project_id}/reports/{report.id}/download"
        return output
