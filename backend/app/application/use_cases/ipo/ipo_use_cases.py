"""Casos de uso do módulo autónomo ViabilizA+ IPO & Corporate Valuation."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.application.services.ipo_entitlement import IpoEntitlementService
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
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.infrastructure.docx.ipo_docx_generator import IpoDocxGenerator
from app.infrastructure.excel.ipo_excel_exporter import IpoExcelExporter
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


def _authorize_mandate(m: IpoMandate, user: User) -> None:
    if user.role == UserRole.ADMIN:
        return
    if m.owner_id != user.id:
        raise ValidationError("Sem permissão para aceder a este mandato IPO.")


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
            raise EntityNotFoundError("Mandato IPO não encontrado")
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
            raise EntityNotFoundError("Mandato IPO não encontrado")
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
            raise EntityNotFoundError("Mandato IPO não encontrado")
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
            raise EntityNotFoundError("Mandato IPO não encontrado")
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
