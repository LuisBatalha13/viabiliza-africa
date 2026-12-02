from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.office_client_company import OfficeClientCompany


class IOfficeClientCompanyRepository(ABC):
    @abstractmethod
    def create(self, *, owner_id: UUID, **fields) -> OfficeClientCompany:
        ...

    @abstractmethod
    def find_by_id(self, client_id: UUID) -> OfficeClientCompany | None:
        ...

    @abstractmethod
    def find_by_owner(
        self, owner_id: UUID, *, include_archived: bool = False
    ) -> list[OfficeClientCompany]:
        ...

    @abstractmethod
    def find_by_owner_and_tax_id(
        self, owner_id: UUID, company_tax_id: str
    ) -> OfficeClientCompany | None:
        ...

    @abstractmethod
    def update(self, client_id: UUID, **fields) -> OfficeClientCompany:
        ...

    @abstractmethod
    def count_by_owner(self, owner_id: UUID) -> int:
        ...
