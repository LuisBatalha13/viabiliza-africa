"""Entidade de domínio para ficheiros reais do Data Room IPO."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class IpoDataroomFile:
    id: UUID
    mandate_id: UUID
    owner_id: UUID
    checklist_code: str | None
    folder: str
    filename: str
    content_type: str
    size_bytes: int
    sha256_hash: str
    storage_path: str | None = None
    file_base64: str | None = None
    uploaded_by_email: str | None = None
    created_at: datetime | None = None
