from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class OfficeClientCompany:
    """Empresa promotora / cliente gerida dentro do escritório do analista."""

    id: UUID
    owner_id: UUID
    company_name: str
    company_tax_id: str | None
    promoter_type: str
    sector: str | None
    country: str
    currency: str
    company_province: str | None
    company_municipality: str | None
    company_address: str | None
    company_activity: str | None
    company_phone: str | None
    company_email: str | None
    company_website: str | None
    rep_full_name: str | None
    rep_email: str | None
    rep_id_number: str | None
    rep_phone: str | None
    rep_role: str | None
    notes: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    @property
    def is_active(self) -> bool:
        return self.status == "active"
