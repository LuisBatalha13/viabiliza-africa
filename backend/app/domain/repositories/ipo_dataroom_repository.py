"""Contrato de repositório para ficheiros do Data Room IPO."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.ipo_dataroom_file import IpoDataroomFile


class IIpoDataroomRepository(ABC):
    @abstractmethod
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
        raise NotImplementedError

    @abstractmethod
    def list_by_mandate(self, mandate_id: UUID) -> list[IpoDataroomFile]:
        raise NotImplementedError

    @abstractmethod
    def find_by_id(self, file_id: UUID) -> tuple[IpoDataroomFile, bytes] | None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, file_id: UUID) -> None:
        raise NotImplementedError
