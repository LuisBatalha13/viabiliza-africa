"""Repositório Supabase + Storage Privado para Documentos de Suporte (Click-to-Source Audit Trail)."""

from __future__ import annotations

import base64
from typing import Any
from uuid import UUID, uuid4

from supabase import Client

from app.infrastructure.supabase.response_helpers import get_rows, get_single_row

SOURCE_DOCS_BUCKET = "project-source-docs"

_SAFE_COLS = (
    "id,project_id,cost_item_id,statement_line_key,doc_type,title,supplier_name,"
    "document_date,amount,currency,evidence_level,filename,content_type,size_bytes,"
    "file_sha256,storage_path,uploaded_by,uploaded_by_email,notes,created_at"
)


class SupabaseSourceDocumentRepository:
    TABLE = "project_source_documents"

    def __init__(self, client: Client | None) -> None:
        self._client = client

    def _try_upload_storage(self, path: str, raw_bytes: bytes, content_type: str) -> str | None:
        if self._client is None:
            return None
        try:
            try:
                self._client.storage.create_bucket(SOURCE_DOCS_BUCKET, options={"public": False})
            except Exception:
                pass
            self._client.storage.from_(SOURCE_DOCS_BUCKET).upload(
                path=path,
                file=raw_bytes,
                file_options={"content-type": content_type, "upsert": "true"},
            )
            return path
        except Exception:
            return None

    def create_signed_url(self, storage_path: str | None, expires_in: int = 900) -> str | None:
        if self._client is None or not storage_path:
            return None
        try:
            res = self._client.storage.from_(SOURCE_DOCS_BUCKET).create_signed_url(storage_path, expires_in)
            if isinstance(res, dict):
                return res.get("signedURL") or res.get("signedUrl") or res.get("signed_url")
            return None
        except Exception:
            return None

    def create(
        self,
        *,
        project_id: UUID,
        cost_item_id: UUID | None,
        statement_line_key: str,
        doc_type: str,
        title: str,
        supplier_name: str | None,
        document_date: str | None,
        amount: float | None,
        currency: str,
        evidence_level: str,
        filename: str,
        content_type: str,
        size_bytes: int,
        file_sha256: str,
        raw_bytes: bytes,
        uploaded_by: UUID | None,
        uploaded_by_email: str | None,
        notes: str | None,
    ) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("Supabase client não configurado")
        safe_fn = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)[:120]
        storage_key = f"{project_id}/{statement_line_key.replace('.', '_')}/{uuid4()}_{safe_fn}"
        uploaded_path = self._try_upload_storage(storage_key, raw_bytes, content_type)
        b64_fallback = None if uploaded_path else base64.b64encode(raw_bytes).decode("ascii")

        row_payload: dict[str, Any] = {
            "project_id": str(project_id),
            "cost_item_id": str(cost_item_id) if cost_item_id else None,
            "statement_line_key": statement_line_key,
            "doc_type": doc_type,
            "title": title,
            "supplier_name": supplier_name,
            "document_date": document_date,
            "amount": amount,
            "currency": currency,
            "evidence_level": evidence_level,
            "filename": filename,
            "content_type": content_type,
            "size_bytes": size_bytes,
            "file_sha256": file_sha256,
            "storage_path": uploaded_path,
            "file_base64": b64_fallback,
            "uploaded_by": str(uploaded_by) if uploaded_by else None,
            "uploaded_by_email": uploaded_by_email,
            "notes": notes,
        }
        res = self._client.table(self.TABLE).insert(row_payload).execute()
        row = get_single_row(res) or row_payload
        row.pop("file_base64", None)
        row["signed_url"] = self.create_signed_url(row.get("storage_path"))
        return row

    def list_by_project(
        self,
        project_id: UUID,
        *,
        cost_item_id: UUID | None = None,
        statement_line_key: str | None = None,
        include_signed_urls: bool = True,
    ) -> list[dict[str, Any]]:
        if self._client is None:
            return []
        try:
            q = (
                self._client.table(self.TABLE)
                .select(_SAFE_COLS)
                .eq("project_id", str(project_id))
                .order("created_at", desc=True)
            )
            if cost_item_id is not None:
                q = q.eq("cost_item_id", str(cost_item_id))
            if statement_line_key:
                q = q.eq("statement_line_key", statement_line_key)
            rows = get_rows(q.execute())
            if include_signed_urls:
                for r in rows:
                    r["signed_url"] = self.create_signed_url(r.get("storage_path"))
            return rows
        except Exception:
            return []

    def get_with_bytes(self, project_id: UUID, doc_id: UUID) -> tuple[dict[str, Any], bytes] | None:
        if self._client is None:
            return None
        res = (
            self._client.table(self.TABLE)
            .select(f"{_SAFE_COLS},file_base64")
            .eq("id", str(doc_id))
            .eq("project_id", str(project_id))
            .limit(1)
            .execute()
        )
        row = get_single_row(res)
        if not row:
            return None
        raw: bytes | None = None
        if row.get("storage_path"):
            try:
                raw = self._client.storage.from_(SOURCE_DOCS_BUCKET).download(row["storage_path"])
            except Exception:
                raw = None
        if raw is None and row.get("file_base64"):
            raw = base64.b64decode(row["file_base64"])
        if raw is None:
            return None
        row.pop("file_base64", None)
        return row, raw

    def delete(self, project_id: UUID, doc_id: UUID) -> bool:
        if self._client is None:
            return False
        res = (
            self._client.table(self.TABLE)
            .select("id,storage_path")
            .eq("id", str(doc_id))
            .eq("project_id", str(project_id))
            .limit(1)
            .execute()
        )
        row = get_single_row(res)
        if not row:
            return False
        if row.get("storage_path"):
            try:
                self._client.storage.from_(SOURCE_DOCS_BUCKET).remove([row["storage_path"]])
            except Exception:
                pass
        self._client.table(self.TABLE).delete().eq("id", str(doc_id)).eq("project_id", str(project_id)).execute()
        return True
