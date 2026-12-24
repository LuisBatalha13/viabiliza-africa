"""Implementação Supabase para o cofre de ficheiros Data Room IPO (Storage + fallback Base64 Postgres)."""

from __future__ import annotations

import base64
from datetime import datetime
from uuid import UUID, uuid4

from supabase import Client

from app.domain.entities.ipo_dataroom_file import IpoDataroomFile
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.ipo_dataroom_repository import IIpoDataroomRepository
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row

BUCKET_NAME = "ipo-dataroom"


def _parse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    return datetime.fromisoformat(val.replace("Z", "+00:00"))


def _map_row(row: dict) -> IpoDataroomFile:
    return IpoDataroomFile(
        id=UUID(row["id"]),
        mandate_id=UUID(row["mandate_id"]),
        owner_id=UUID(row["owner_id"]),
        checklist_code=row.get("checklist_code"),
        folder=row.get("folder") or "05_Geral",
        filename=row["filename"],
        content_type=row.get("content_type") or "application/octet-stream",
        size_bytes=int(row.get("size_bytes") or 0),
        sha256_hash=row["sha256_hash"],
        storage_path=row.get("storage_path"),
        file_base64=row.get("file_base64"),
        uploaded_by_email=row.get("uploaded_by_email"),
        created_at=_parse_dt(row.get("created_at")),
    )


class SupabaseIpoDataroomRepository(IIpoDataroomRepository):
    TABLE = "ipo_dataroom_files"
    _COLS = "checklist_code,content_type,created_at,file_base64,filename,folder,id,mandate_id,owner_id,sha256_hash,size_bytes,storage_path,uploaded_by_email"

    def __init__(self, client: Client) -> None:
        self._client = client

    def _try_upload_storage(self, path: str, raw_bytes: bytes, content_type: str) -> str | None:
        try:
            try:
                self._client.storage.create_bucket(BUCKET_NAME, options={"public": False})
            except Exception:
                pass
            self._client.storage.from_(BUCKET_NAME).upload(
                path=path,
                file=raw_bytes,
                file_options={"content-type": content_type, "upsert": "true"},
            )
            return path
        except Exception:
            return None

    def create(
        self,
        *,
        mandate_id: UUID,
        owner_id: UUID,
        checklist_code: str | None,
        folder: str,
        filename: str,
        content_type: str,
        size_bytes: int,
        sha256_hash: str,
        raw_bytes: bytes,
        uploaded_by_email: str | None = None,
    ) -> IpoDataroomFile:
        safe_fn = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)[:120]
        storage_key = f"{mandate_id}/{folder}/{uuid4()}_{safe_fn}"
        uploaded_path = self._try_upload_storage(storage_key, raw_bytes, content_type)
        b64_fallback = None if uploaded_path else base64.b64encode(raw_bytes).decode("ascii")

        res = (
            self._client.table(self.TABLE)
            .insert(
                {
                    "mandate_id": str(mandate_id),
                    "owner_id": str(owner_id),
                    "checklist_code": checklist_code,
                    "folder": folder,
                    "filename": filename,
                    "content_type": content_type,
                    "size_bytes": size_bytes,
                    "sha256_hash": sha256_hash,
                    "storage_path": uploaded_path,
                    "file_base64": b64_fallback,
                    "uploaded_by_email": uploaded_by_email,
                }
            )
            .execute()
        )
        row = get_single_row(res)
        if not row:
            raise EntityNotFoundError("DataRoomFile", filename)
        return _map_row(row)

    def list_by_mandate(self, mandate_id: UUID) -> list[IpoDataroomFile]:
        res = (
            self._client.table(self.TABLE)
            .select(
                "id,mandate_id,owner_id,checklist_code,folder,filename,content_type,"
                "size_bytes,sha256_hash,storage_path,uploaded_by_email,created_at"
            )
            .eq("mandate_id", str(mandate_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [_map_row(r) for r in get_rows(res)]

    def find_by_id(self, file_id: UUID) -> tuple[IpoDataroomFile, bytes] | None:
        res = self._client.table(self.TABLE).select(self._COLS).eq("id", str(file_id)).execute()
        row = get_single_row(res)
        if not row:
            return None
        entity = _map_row(row)
        raw = b""
        if entity.storage_path:
            try:
                raw = self._client.storage.from_(BUCKET_NAME).download(entity.storage_path)
            except Exception:
                raw = b""
        if not raw and entity.file_base64:
            raw = base64.b64decode(entity.file_base64.encode("ascii"))
        return entity, raw

    def delete(self, file_id: UUID) -> None:
        res = self._client.table(self.TABLE).select("id,storage_path").eq("id", str(file_id)).execute()
        row = get_single_row(res)
        if row and row.get("storage_path"):
            try:
                self._client.storage.from_(BUCKET_NAME).remove([row["storage_path"]])
            except Exception:
                pass
        self._client.table(self.TABLE).delete().eq("id", str(file_id)).execute()
