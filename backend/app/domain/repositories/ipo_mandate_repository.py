"""Contrato de repositório para mandatos IPO & Corporate Valuation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.ipo_mandate import IpoMandate


class IIpoMandateRepository(ABC):
    @abstractmethod
    def create(self, *, owner_id: UUID, **fields) -> IpoMandate:
        raise NotImplementedError

    @abstractmethod
    def list_by_owner(self, owner_id: UUID) -> list[IpoMandate]:
        raise NotImplementedError

    @abstractmethod
    def find_by_id(self, mandate_id: UUID) -> IpoMandate | None:
        raise NotImplementedError

    @abstractmethod
    def find_by_project_id(self, project_id: UUID, *, owner_id: UUID | None = None) -> IpoMandate | None:
        raise NotImplementedError

    @abstractmethod
    def update(self, mandate_id: UUID, **fields) -> IpoMandate:
        raise NotImplementedError
