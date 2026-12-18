"""Casos de uso do módulo autónomo ViabilizA+ IPO & Corporate Valuation."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import csv
import hashlib
import io
from typing import Any
from uuid import UUID
import zipfile

from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.domain.catalog.ipo_checklists import (
    AFRICAN_EXCHANGES,
    BIG_FOUR_DELIVERABLES,
    CORPORATE_DOCUMENTS_CHECKLIST,
    DUE_DILIGENCE_STREAMS,
    GOVERNANCE_DOCUMENTS_CHECKLIST,
    build_default_checklist_state,
    get_exchange_checklist_items,
    get_exchange_spec,
)
from app.domain.entities.ipo_dataroom_file import IpoDataroomFile
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, EntityNotFoundError, ValidationError
from app.domain.repositories.analysis_repository import IFinancialAnalysisRepository
from app.domain.repositories.ipo_dataroom_repository import IIpoDataroomRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.infrastructure.docx.ipo_docx_generator import IpoDocxGenerator
from app.infrastructure.excel.ipo_excel_exporter import IpoExcelExporter
from app.infrastructure.excel.ipo_financial_importer import parse_historical_financials_file
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.pdf.ipo_reports import IPO_DOC_TYPES, IpoReportPdfGenerator
from app.infrastructure.pptx.ipo_pitch_deck_generator import IpoPitchDeckGenerator


def _serialize_mandate(m: IpoMandate) -> dict[str, Any]:
    data = asdict(m)
    for k in ("id", "owner_id", "client_company_id", "project_id"):
        if data.get(k) is not None:
            data[k] = str(data[k])
    for k in ("last_calculated_at", "created_at", "updated_at"):
        if isinstance(data.get(k), datetime):
            data[k] = data[k].isoformat()
    return data


def _safe_dataroom_segment(raw: str | None, default: str) -> str:
    import os
    cleaned = os.path.basename((raw or "").replace("\\", "/").strip())
    cleaned = "".join(c if c.isalnum() or c in "._- " else "_" for c in cleaned).strip(" .")
    if not cleaned or cleaned in (".", ".."):
        return default
    return cleaned[:120]


def _authorize_mandate(m: IpoMandate, user: User) -> None:
    if user.role == UserRole.ADMIN:
        return
    if m.owner_id != user.id:
        raise AuthorizationError("Sem permissão para aceder a este mandato IPO.")


class GetIpoCatalogUseCase:
    def __init__(self, entitlement: IpoEntitlementService) -> None:
        self._entitlement = entitlement

    def execute(self, *, user: User, exchange_code: str | None = None) -> dict[str, Any]:
        selected = get_exchange_spec(exchange_code)
        return {
            "has_access": self._entitlement.has_ipo_access(user),
            "plan_required": "ipo_advisory",
            "exchanges": list(AFRICAN_EXCHANGES.values()),
            "selected_exchange": selected,
            "checklist_template": get_exchange_checklist_items(selected["code"]),
            "corporate_documents": list(CORPORATE_DOCUMENTS_CHECKLIST),
            "governance_documents": list(GOVERNANCE_DOCUMENTS_CHECKLIST),
            "due_diligence_streams": list(DUE_DILIGENCE_STREAMS),
            "deliverables": list(BIG_FOUR_DELIVERABLES),
        }


class ListIpoMandatesUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User) -> dict[str, Any]:
        has_access = self._entitlement.has_ipo_access(user)
        if not has_access:
            return {"has_access": False, "items": []}
        mandates = self._repo.list_by_owner(user.id)
        return {"has_access": True, "items": [_serialize_mandate(m) for m in mandates]}


class CreateIpoMandateUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User, payload: dict[str, Any]) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        ex_code = str(payload.get("exchange_code") or "BODIVA").strip().upper()
        ex_spec = get_exchange_spec(ex_code)
        default_chk = build_default_checklist_state(ex_spec["code"])
        chk = {**default_chk, **(payload.get("readiness_checklist") or {})}

        m = self._repo.create(
            owner_id=user.id,
            company_name=payload["company_name"],
            exchange_code=ex_spec["code"],
            listing_segment=payload.get("listing_segment") or ex_spec["segments_pt"][0],
            country=payload.get("country") or ex_spec["country"],
            currency=payload.get("currency") or ex_spec["currency"],
            sector=payload.get("sector") or "services",
            is_fintech=bool(payload.get("is_fintech", False)),
            auditor_name=payload.get("auditor_name"),
            legal_advisor=payload.get("legal_advisor"),
            lead_coordinator=payload.get("lead_coordinator"),
            client_company_id=payload.get("client_company_id"),
            project_id=payload.get("project_id"),
            historical_financials=payload.get("historical_financials") or [],
            valuation_inputs=payload.get("valuation_inputs") or {},
            readiness_checklist=chk,
            status=payload.get("status") or "structuring",
        )
        computed = compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=m.historical_financials,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        m = self._repo.update(
            m.id,
            historical_financials=computed["historical"]["years"],
            last_valuation_result=computed,
            last_calculated_at=datetime.now(timezone.utc),
        )
        return _serialize_mandate(m)


class GetIpoMandateUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)
        return {
            "mandate": _serialize_mandate(m),
            "checklist_items": get_exchange_checklist_items(m.exchange_code),
        }


class UpdateIpoMandateUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID, payload: dict[str, Any]) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        update_fields = {k: v for k, v in payload.items() if v is not None}
        if "readiness_checklist" in update_fields:
            merged_chk = {**m.readiness_checklist, **update_fields["readiness_checklist"]}
            update_fields["readiness_checklist"] = merged_chk
        if "valuation_inputs" in update_fields:
            merged_vi = {**m.valuation_inputs, **update_fields["valuation_inputs"]}
            update_fields["valuation_inputs"] = merged_vi

        m = self._repo.update(mandate_id, **update_fields)
        computed = compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=m.historical_financials,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        m = self._repo.update(
            m.id,
            last_valuation_result=computed,
            last_calculated_at=datetime.now(timezone.utc),
        )
        return _serialize_mandate(m)


class CalculateIpoValuationUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        computed = compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=m.historical_financials,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        m = self._repo.update(
            m.id,
            last_valuation_result=computed,
            last_calculated_at=datetime.now(timezone.utc),
        )
        return _serialize_mandate(m)


class ExportIpoDeliverableUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(
        self,
        *,
        user: User,
        mandate_id: UUID,
        doc_type: str = "valuation_10ch",
        fmt: str = "pdf",
        language: str = "pt",
    ) -> tuple[bytes, str, str]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        val = m.last_valuation_result or compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=m.historical_financials,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in m.company_name.lower())[:32]
        f_norm = fmt.strip().lower()
        d_norm = doc_type.strip().lower()

        if f_norm == "xlsx":
            raw = IpoExcelExporter().export(m, val, language=language)
            return raw, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"{safe_name}_ipo_model_9tabs.xlsx"

        if f_norm == "pptx":
            raw = IpoPitchDeckGenerator().generate(m, val, language=language)
            return raw, "application/vnd.openxmlformats-officedocument.presentationml.presentation", f"{safe_name}_ipo_roadshow.pptx"

        if d_norm not in IPO_DOC_TYPES:
            d_norm = "valuation_10ch"

        if f_norm == "docx":
            raw = IpoDocxGenerator().generate(m, val, doc_type=d_norm, language=language)
            return raw, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{safe_name}_{d_norm}.docx"

        raw = IpoReportPdfGenerator().generate(m, val, doc_type=d_norm, language=language)
        return raw, "application/pdf", f"{safe_name}_{d_norm}.pdf"


class GetProjectIpoMandateUseCase:
    def __init__(
        self,
        repo: IIpoMandateRepository,
        projects: IProjectRepository,
        access_policy: ProjectAccessPolicy,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._projects = projects
        self._access = access_policy
        self._entitlement = entitlement

    def execute(self, *, user: User, project_id: UUID) -> dict[str, Any]:
        project = self._projects.find_by_id(project_id)
        if not project:
            raise EntityNotFoundError("Projecto", str(project_id))
        is_shared = self._projects.is_shared_with_user(project_id, user.id)
        if not self._access.can_view(user, project, is_shared=is_shared):
            raise AuthorizationError("Sem permissão para aceder a este projecto")

        has_access = self._entitlement.has_ipo_access(user)
        if not has_access:
            return {"has_access": False, "mandate": None}

        mandate = self._repo.find_by_project_id(project_id)
        return {
            "has_access": True,
            "mandate": _serialize_mandate(mandate) if mandate else None,
        }


class ExportProjectIpoValuationUseCase:
    """Sincroniza ou cria mandato IPO a partir do Projecto activo e exporta o entregável Big Four."""

    def __init__(
        self,
        repo: IIpoMandateRepository,
        projects: IProjectRepository,
        analyses: IFinancialAnalysisRepository,
        access_policy: ProjectAccessPolicy,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._projects = projects
        self._analyses = analyses
        self._access = access_policy
        self._entitlement = entitlement

    def execute(
        self,
        *,
        user: User,
        project_id: UUID,
        exchange_code: str = "BODIVA",
        doc_type: str = "valuation_10ch",
        fmt: str = "pdf",
        language: str = "pt",
    ) -> tuple[bytes, str, str]:
        project = self._projects.find_by_id(project_id)
        if not project:
            raise EntityNotFoundError("Projecto", str(project_id))
        is_shared = self._projects.is_shared_with_user(project_id, user.id)
        if not self._access.can_view(user, project, is_shared=is_shared):
            raise AuthorizationError("Sem permissão para aceder a este projecto")

        self._entitlement.ensure_can_access_ipo(user)

        ex_spec = get_exchange_spec(exchange_code)
        analyses = self._analyses.find_by_project(project_id, limit=1)
        latest_a = analyses[0] if analyses else None
        ind_summary = dict((latest_a.indicators or {}).get("summary") or {}) if latest_a else {}
        cf = dict(latest_a.cash_flows or {}) if latest_a else {}
        revs = cf.get("revenue") or []
        rev_y1 = float(revs[1]) if len(revs) > 1 and revs[1] else max(1_000_000.0, float(project.investment_amount or 50_000_000) * 0.55)
        eb_margin = float(ind_summary.get("ebitda_margin") or 22.0)

        p_country = project.country.value if hasattr(project.country, "value") else str(project.country)
        p_currency = project.currency.value if hasattr(project.currency, "value") else str(project.currency)
        p_sector = project.sector.value if hasattr(project.sector, "value") else str(project.sector)
        company_name = project.company_name or project.name

        mandate = self._repo.find_by_project_id(project_id)
        if mandate is None:
            if user.role != UserRole.ADMIN and project.owner_id != user.id:
                raise AuthorizationError("Apenas o proprietário do projecto ou administrador pode criar o mandato IPO.")
            chk = build_default_checklist_state(ex_spec["code"])
            mandate = self._repo.create(
                owner_id=user.id,
                project_id=project_id,
                client_company_id=getattr(project, "client_company_id", None),
                company_name=company_name,
                exchange_code=ex_spec["code"],
                listing_segment=ex_spec["segments_pt"][0],
                country=p_country,
                currency=p_currency,
                sector=p_sector,
                is_fintech=(p_sector == "technology"),
                valuation_inputs={
                    "drivers": {
                        "base_revenue": round(rev_y1, 2),
                        "ebitda_margin_pct": round(max(8.0, min(65.0, eb_margin)), 2),
                    }
                },
                readiness_checklist=chk,
            )
        else:
            _authorize_mandate(mandate, user)
            if mandate.exchange_code != ex_spec["code"]:
                merged_chk = {**build_default_checklist_state(ex_spec["code"]), **(mandate.readiness_checklist or {})}
                mandate = self._repo.update(
                    mandate.id,
                    exchange_code=ex_spec["code"],
                    listing_segment=ex_spec["segments_pt"][0],
                    readiness_checklist=merged_chk,
                )

        computed = compute_ipo_valuation(
            company_name=mandate.company_name,
            exchange_code=mandate.exchange_code,
            country=mandate.country,
            currency=mandate.currency,
            sector=mandate.sector,
            is_fintech=mandate.is_fintech,
            historical_financials=mandate.historical_financials,
            valuation_inputs=mandate.valuation_inputs,
            readiness_checklist=mandate.readiness_checklist,
        )
        mandate = self._repo.update(
            mandate.id,
            historical_financials=computed["historical"]["years"],
            last_valuation_result=computed,
            last_calculated_at=datetime.now(timezone.utc),
        )

        return ExportIpoDeliverableUseCase(self._repo, self._entitlement).execute(
            user=user,
            mandate_id=mandate.id,
            doc_type=doc_type,
            fmt=fmt,
            language=language,
        )


def _resolve_folder(checklist_code: str | None) -> str:
    c = (checklist_code or "").lower()
    if c.startswith("corp_"):
        return "02_Documentos_Corporativos"
    if c.startswith("gov_"):
        return "03_Governacao_ESG"
    if c.startswith("dd_"):
        return "04_Due_Diligence"
    if any(c.startswith(p) for p in ("bodiva_", "jse_", "ngx_", "egx_", "cse_", "bvm_", "bvc_")):
        return "01_Requisitos_Bolsa"
    return "05_Geral"


def _serialize_dr_file(f: IpoDataroomFile) -> dict[str, Any]:
    return {
        "id": str(f.id),
        "mandate_id": str(f.mandate_id),
        "checklist_code": f.checklist_code,
        "folder": f.folder,
        "filename": f.filename,
        "content_type": f.content_type,
        "size_bytes": f.size_bytes,
        "sha256_hash": f.sha256_hash,
        "uploaded_by_email": f.uploaded_by_email,
        "created_at": f.created_at.isoformat() if f.created_at else None,
    }


_ALLOWED_EXT = frozenset({"pdf", "docx", "doc", "xlsx", "xls", "csv", "png", "jpg", "jpeg"})
_MAX_FILE_BYTES = 8 * 1024 * 1024


class ImportHistoricalFinancialsUseCase:
    def __init__(self, repo: IIpoMandateRepository, entitlement: IpoEntitlementService) -> None:
        self._repo = repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID, filename: str, raw_bytes: bytes) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        parsed_years = parse_historical_financials_file(filename, raw_bytes)
        computed = compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=parsed_years,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        m = self._repo.update(
            m.id,
            historical_financials=computed["historical"]["years"],
            last_valuation_result=computed,
            last_calculated_at=datetime.now(timezone.utc),
        )
        return {
            "imported_years": [y["year"] for y in computed["historical"]["years"]],
            "years_count": len(computed["historical"]["years"]),
            "mandate": _serialize_mandate(m),
        }


class ListIpoDataroomUseCase:
    def __init__(
        self,
        repo: IIpoMandateRepository,
        dr_repo: IIpoDataroomRepository,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._dr = dr_repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)
        files = self._dr.list_by_mandate(mandate_id)
        return {"items": [_serialize_dr_file(f) for f in files]}


class UploadIpoDataroomFileUseCase:
    def __init__(
        self,
        repo: IIpoMandateRepository,
        dr_repo: IIpoDataroomRepository,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._dr = dr_repo
        self._entitlement = entitlement

    def execute(
        self,
        *,
        user: User,
        mandate_id: UUID,
        filename: str,
        content_type: str,
        raw_bytes: bytes,
        checklist_code: str | None = None,
        folder: str | None = None,
    ) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        if not raw_bytes:
            raise ValidationError("Ficheiro vazio.")
        if len(raw_bytes) > _MAX_FILE_BYTES:
            raise ValidationError("Tamanho máximo por ficheiro no Data Room é 8 MB.")
        ext = (filename or "").lower().rsplit(".", 1)[-1] if "." in (filename or "") else ""
        if ext not in _ALLOWED_EXT:
            raise ValidationError("Formato não permitido. Use PDF, DOCX, XLSX, CSV, PNG ou JPG.")

        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        resolved_folder = _safe_dataroom_segment(folder, _resolve_folder(checklist_code))
        safe_filename = _safe_dataroom_segment(filename, f"documento.{ext}")
        saved = self._dr.create(
            mandate_id=mandate_id,
            owner_id=user.id,
            checklist_code=(checklist_code or "").strip() or None,
            folder=resolved_folder,
            filename=safe_filename,
            content_type=content_type or "application/octet-stream",
            size_bytes=len(raw_bytes),
            sha256_hash=sha256,
            raw_bytes=raw_bytes,
            uploaded_by_email=getattr(user, "email", None),
        )

        # Se ligado a um requisito da checklist, marcar automaticamente como validado e recalcular readiness
        if saved.checklist_code:
            next_chk = {**m.readiness_checklist, saved.checklist_code: "done"}
            computed = compute_ipo_valuation(
                company_name=m.company_name,
                exchange_code=m.exchange_code,
                country=m.country,
                currency=m.currency,
                sector=m.sector,
                is_fintech=m.is_fintech,
                historical_financials=m.historical_financials,
                valuation_inputs=m.valuation_inputs,
                readiness_checklist=next_chk,
            )
            m = self._repo.update(
                m.id,
                readiness_checklist=next_chk,
                last_valuation_result=computed,
                last_calculated_at=datetime.now(timezone.utc),
            )

        return {"file": _serialize_dr_file(saved), "mandate": _serialize_mandate(m)}


class DownloadIpoDataroomFileUseCase:
    def __init__(
        self,
        repo: IIpoMandateRepository,
        dr_repo: IIpoDataroomRepository,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._dr = dr_repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID, file_id: UUID) -> tuple[bytes, str, str]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)
        found = self._dr.find_by_id(file_id)
        if not found or found[0].mandate_id != mandate_id:
            raise EntityNotFoundError("DataRoomFile", str(file_id))
        entity, raw = found
        return raw, entity.content_type, entity.filename


class DeleteIpoDataroomFileUseCase:
    def __init__(
        self,
        repo: IIpoMandateRepository,
        dr_repo: IIpoDataroomRepository,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._dr = dr_repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID, file_id: UUID) -> None:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)
        found = self._dr.find_by_id(file_id)
        if not found or found[0].mandate_id != mandate_id:
            raise EntityNotFoundError("DataRoomFile", str(file_id))
        self._dr.delete(file_id)


class ExportIpoDataroomZipUseCase:
    """Exporta pacote completo do Data Room (.zip) com Índice, Checklist, Ficheiros e Relatórios Big Four."""

    def __init__(
        self,
        repo: IIpoMandateRepository,
        dr_repo: IIpoDataroomRepository,
        entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._dr = dr_repo
        self._entitlement = entitlement

    def execute(self, *, user: User, mandate_id: UUID, language: str = "pt") -> tuple[bytes, str, str]:
        self._entitlement.ensure_can_access_ipo(user)
        m = self._repo.find_by_id(mandate_id)
        if not m:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        _authorize_mandate(m, user)

        val = m.last_valuation_result or compute_ipo_valuation(
            company_name=m.company_name,
            exchange_code=m.exchange_code,
            country=m.country,
            currency=m.currency,
            sector=m.sector,
            is_fintech=m.is_fintech,
            historical_financials=m.historical_financials,
            valuation_inputs=m.valuation_inputs,
            readiness_checklist=m.readiness_checklist,
        )
        files = self._dr.list_by_mandate(mandate_id)
        chk_items = get_exchange_checklist_items(m.exchange_code)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            # 1. Checklist CSV
            csv_buf = io.StringIO()
            writer = csv.writer(csv_buf)
            writer.writerow(["Codigo", "Grupo", "Pilar", "Requisito", "Estado"])
            for it in chk_items:
                writer.writerow([
                    it["code"],
                    it["group"],
                    it["pillar"],
                    it["label_pt"],
                    (m.readiness_checklist.get(it["code"]) or "pending").upper(),
                ])
            zf.writestr("00_CHECKLIST_PRONTIDAO.csv", csv_buf.getvalue().encode("utf-8-sig"))

            # 2. Relatórios Big Four gerados automaticamente
            zf.writestr("00_Relatorios_BigFour/Relatorio_Valuation_10Cap.pdf", IpoReportPdfGenerator().generate(m, val, doc_type="valuation_10ch", language=language))
            zf.writestr("00_Relatorios_BigFour/Prospecto_IPO_14Cap.pdf", IpoReportPdfGenerator().generate(m, val, doc_type="ipo_prospectus", language=language))
            zf.writestr("00_Relatorios_BigFour/Modelo_Financeiro_IPO_9Abas.xlsx", IpoExcelExporter().export(m, val, language=language))
            zf.writestr("00_Relatorios_BigFour/Investor_Roadshow_Deck.pptx", IpoPitchDeckGenerator().generate(m, val, language=language))

            # 3. Ficheiros reais carregados no Data Room
            index_lines = [
                f"VIABILIZA+ AFRICA — VIRTUAL DATA ROOM ({m.exchange_code})",
                f"Empresa Emissora: {m.company_name}",
                f"Gerado em: {datetime.now(timezone.utc).isoformat()}",
                f"Total Documentos Anexados: {len(files)}",
                "",
                "FICHEIROS DO DATA ROOM (SHA-256):",
            ]
            for f_meta in files:
                loaded = self._dr.find_by_id(f_meta.id)
                if not loaded:
                    continue
                _, raw = loaded
                safe_f = _safe_dataroom_segment(f_meta.folder, "09_Anexos")
                safe_n = _safe_dataroom_segment(f_meta.filename, "documento.bin")
                arcname = f"{safe_f}/{safe_n}"
                zf.writestr(arcname, raw)
                index_lines.append(
                    f" - {arcname} | {f_meta.size_bytes} bytes | SHA-256: {f_meta.sha256_hash} | Item: {f_meta.checklist_code or '-'}"
                )
            zf.writestr("00_INDICE_DATA_ROOM.txt", "\n".join(index_lines).encode("utf-8"))

        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in m.company_name.lower())[:28]
        return buf.getvalue(), "application/zip", f"{safe_name}_{m.exchange_code}_DataRoom.zip"
