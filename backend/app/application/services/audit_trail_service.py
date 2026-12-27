"""Serviço de Aplicação para Auditoria por Clique & Cofre Documental (Data Room)."""

from __future__ import annotations

import hashlib
from typing import Any
from uuid import UUID

from app.domain.decision.audit_trail_engine import STATEMENT_LINE_CATALOG, build_cell_audit_trail
from app.domain.exceptions.domain_exceptions import AuthorizationError, EntityNotFoundError, ValidationError
from app.infrastructure.supabase.source_document_repository import SupabaseSourceDocumentRepository

MAX_SOURCE_DOC_BYTES = 10 * 1024 * 1024  # 10 MB

ALLOWED_SOURCE_DOC_MIMES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/webp",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
        "text/csv",
        "application/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    }
)

VALID_DOC_TYPES: frozenset[str] = frozenset(
    {"proforma", "budget", "invoice", "quote", "contract", "customs", "license", "bank_statement", "other"}
)

VALID_EVIDENCE_LEVELS: frozenset[str] = frozenset({"E0", "E1", "E2", "E3", "E4"})


class AuditTrailService:
    """Orquestra rastreio por clique (Balanço/DRE/Fluxo/KPIs) e gestão de documentos de suporte."""

    def __init__(self, container: Any) -> None:
        self._container = container
        self._repo = SupabaseSourceDocumentRepository(getattr(container, "supabase_client", None))

    def _authorize_view(self, actor_id: UUID, project_id: UUID):
        ctx = self._container.project_context_resolver.resolve(actor_id, project_id)
        if not self._container.analysis_access_policy.can_view_analysis(
            ctx.actor, ctx.project, is_shared=bool(getattr(ctx, "is_shared", False))
        ):
            raise AuthorizationError("Sem permissão para auditar este projecto.")
        return ctx

    def _authorize_edit(self, actor_id: UUID, project_id: UUID):
        ctx = self._container.project_context_resolver.resolve(actor_id, project_id)
        if not self._container.analysis_access_policy.can_view_analysis(
            ctx.actor, ctx.project, is_shared=bool(getattr(ctx, "is_shared", False))
        ):
            raise AuthorizationError("Sem permissão para gerir documentos deste projecto.")
        return ctx

    def list_documents(
        self,
        actor_id: UUID,
        project_id: UUID,
        *,
        cost_item_id: UUID | None = None,
        statement_line_key: str | None = None,
    ) -> dict[str, Any]:
        self._authorize_view(actor_id, project_id)
        docs = self._repo.list_by_project(
            project_id,
            cost_item_id=cost_item_id,
            statement_line_key=statement_line_key,
            include_signed_urls=True,
        )
        return {
            "project_id": str(project_id),
            "count": len(docs),
            "documents": docs,
            "line_catalog": [
                {"key": k, "statement": v["statement"], "label_pt": v["label_pt"], "label_en": v["label_en"]}
                for k, v in STATEMENT_LINE_CATALOG.items()
            ],
        }

    def upload_document(
        self,
        actor_id: UUID,
        actor_email: str | None,
        project_id: UUID,
        *,
        filename: str,
        content_type: str,
        raw_bytes: bytes,
        title: str | None = None,
        doc_type: str = "proforma",
        statement_line_key: str = "general.supporting",
        cost_item_id: UUID | None = None,
        supplier_name: str | None = None,
        document_date: str | None = None,
        amount: float | None = None,
        currency: str | None = None,
        evidence_level: str = "E1",
        notes: str | None = None,
    ) -> dict[str, Any]:
        ctx = self._authorize_edit(actor_id, project_id)

        if not raw_bytes:
            raise ValidationError("Ficheiro vazio.")
        if len(raw_bytes) > MAX_SOURCE_DOC_BYTES:
            raise ValidationError("O ficheiro excede o limite máximo permitido de 10 MB.")

        clean_mime = (content_type or "application/octet-stream").split(";")[0].strip().lower()
        if clean_mime not in ALLOWED_SOURCE_DOC_MIMES:
            raise ValidationError(
                "Tipo de ficheiro não suportado. Envie PDF, PNG, JPG, WEBP, Excel (.xlsx/.xls), CSV ou Word (.docx)."
            )

        clean_doc_type = (doc_type or "proforma").strip().lower()
        if clean_doc_type not in VALID_DOC_TYPES:
            clean_doc_type = "other"

        clean_ev = (evidence_level or "E1").strip().upper()
        if clean_ev not in VALID_EVIDENCE_LEVELS:
            clean_ev = "E1"

        file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        ccy = (currency or (ctx.project.currency.value if hasattr(ctx.project.currency, "value") else str(ctx.project.currency or "AOA"))).upper()[:10]
        clean_title = (title or filename or "Documento de Suporte").strip()[:200]
        clean_line_key = (statement_line_key or "general.supporting").strip().lower()[:80]

        doc = self._repo.create(
            project_id=project_id,
            cost_item_id=cost_item_id,
            statement_line_key=clean_line_key,
            doc_type=clean_doc_type,
            title=clean_title,
            supplier_name=(supplier_name or "").strip()[:160] or None,
            document_date=(document_date or "").strip()[:10] or None,
            amount=float(amount) if amount is not None else None,
            currency=ccy,
            evidence_level=clean_ev,
            filename=(filename or "documento.pdf").strip()[:200],
            content_type=clean_mime,
            size_bytes=len(raw_bytes),
            file_sha256=file_sha256,
            raw_bytes=raw_bytes,
            uploaded_by=actor_id,
            uploaded_by_email=actor_email,
            notes=(notes or "").strip()[:1000] or None,
        )
        return {"document": doc}

    def download_document(self, actor_id: UUID, project_id: UUID, doc_id: UUID) -> tuple[dict[str, Any], bytes]:
        self._authorize_view(actor_id, project_id)
        found = self._repo.get_with_bytes(project_id, doc_id)
        if not found:
            raise EntityNotFoundError("Documento de suporte não encontrado.")
        return found

    def delete_document(self, actor_id: UUID, project_id: UUID, doc_id: UUID) -> dict[str, Any]:
        self._authorize_edit(actor_id, project_id)
        ok = self._repo.delete(project_id, doc_id)
        if not ok:
            raise EntityNotFoundError("Documento de suporte não encontrado.")
        return {"deleted": True, "id": str(doc_id)}

    def get_cell_audit_trail(
        self,
        actor_id: UUID,
        project_id: UUID,
        *,
        line_key: str,
        year: int | None = None,
        cell_value: float | None = None,
    ) -> dict[str, Any]:
        ctx = self._authorize_view(actor_id, project_id)
        project = ctx.project
        ccy = project.currency.value if hasattr(project.currency, "value") else str(project.currency or "AOA")

        cost_items_raw = self._container.cost_item_repository.find_by_project(project_id)
        cost_dicts = [
            {
                "id": str(ci.id),
                "description": getattr(ci, "description", "") or "",
                "category": getattr(ci, "category", "general") or "general",
                "item_type": ci.item_type.value if hasattr(ci.item_type, "value") else str(ci.item_type),
                "quantity": float(getattr(ci, "quantity", 1) or 1),
                "unit": getattr(ci, "unit", "un") or "un",
                "unit_price": float(getattr(ci, "unit_price", 0) or 0),
                "total_amount": float(getattr(ci, "total_amount", 0) or 0),
                "currency": getattr(ci, "currency", None) or ccy,
                "source": ci.source.value if hasattr(ci.source, "value") else str(getattr(ci, "source", "manual")),
                "supplier_name": getattr(ci, "supplier_name", None),
                "supplier_nif": getattr(ci, "supplier_nif", None),
                "data_hash": getattr(ci, "data_hash", None),
            }
            for ci in (cost_items_raw or [])
        ]

        analysis_repo = getattr(self._container, "analysis_repository", None)
        analyses = analysis_repo.find_by_project(project_id, limit=1) if analysis_repo is not None else []
        latest = analyses[0] if analyses else None
        assumptions = latest.assumptions if latest and isinstance(latest.assumptions, dict) else {}

        source_docs = self._repo.list_by_project(project_id, include_signed_urls=True)

        return build_cell_audit_trail(
            project_id=str(project_id),
            project_name=project.name,
            currency=ccy,
            line_key=line_key,
            year=year,
            cell_value=cell_value,
            cost_items=cost_dicts,
            source_documents=source_docs,
            assumptions=assumptions,
        )
