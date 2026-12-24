from datetime import datetime
from uuid import UUID

from supabase import Client

from app.domain.entities.office_client_company import OfficeClientCompany
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.office_client_company_repository import IOfficeClientCompanyRepository
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row

_CLIENT_FIELDS = (
    "company_name",
    "company_tax_id",
    "promoter_type",
    "sector",
    "country",
    "currency",
    "company_province",
    "company_municipality",
    "company_address",
    "company_activity",
    "company_phone",
    "company_email",
    "company_website",
    "rep_full_name",
    "rep_email",
    "rep_id_number",
    "rep_phone",
    "rep_role",
    "notes",
    "status",
)


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _map_row(row: dict) -> OfficeClientCompany:
    return OfficeClientCompany(
        id=UUID(row["id"]),
        owner_id=UUID(row["owner_id"]),
        company_name=row["company_name"],
        company_tax_id=row.get("company_tax_id"),
        promoter_type=row.get("promoter_type") or "private_corporate",
        sector=row.get("sector"),
        country=row.get("country") or "AO",
        currency=row.get("currency") or "AOA",
        company_province=row.get("company_province"),
        company_municipality=row.get("company_municipality"),
        company_address=row.get("company_address"),
        company_activity=row.get("company_activity"),
        company_phone=row.get("company_phone"),
        company_email=row.get("company_email"),
        company_website=row.get("company_website"),
        rep_full_name=row.get("rep_full_name"),
        rep_email=row.get("rep_email"),
        rep_id_number=row.get("rep_id_number"),
        rep_phone=row.get("rep_phone"),
        rep_role=row.get("rep_role"),
        notes=row.get("notes"),
        status=row.get("status") or "active",
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


def _clean_payload(fields: dict) -> dict:
    payload: dict = {}
    for key in _CLIENT_FIELDS:
        if key not in fields:
            continue
        val = fields[key]
        if isinstance(val, str):
            val = val.strip()
            if val == "" and key != "company_name":
                val = None
        payload[key] = val
    return payload


class SupabaseOfficeClientCompanyRepository(IOfficeClientCompanyRepository):
    TABLE = "office_client_companies"
    _COLS = "company_activity,company_address,company_email,company_municipality,company_name,company_phone,company_province,company_tax_id,company_website,country,created_at,currency,id,notes,owner_id,promoter_type,rep_email,rep_full_name,rep_id_number,rep_phone,rep_role,sector,status,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    def create(self, *, owner_id: UUID, **fields) -> OfficeClientCompany:
        payload = {"owner_id": str(owner_id), **_clean_payload(fields)}
        if not payload.get("promoter_type"):
            payload["promoter_type"] = "private_corporate"
        if not payload.get("country"):
            payload["country"] = "AO"
        if not payload.get("currency"):
            payload["currency"] = "AOA"
        if not payload.get("status"):
            payload["status"] = "active"
        response = self._client.table(self.TABLE).insert(payload).execute()
        row = get_single_row(response)
        if row is None:
            raise RuntimeError("Falha ao registar empresa promotora do escritório")
        return _map_row(row)

    def find_by_id(self, client_id: UUID) -> OfficeClientCompany | None:
        response = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("id", str(client_id))
            .limit(1)
            .execute()
        )
        row = get_single_row(response)
        return _map_row(row) if row else None

    def find_by_owner(
        self, owner_id: UUID, *, include_archived: bool = False
    ) -> list[OfficeClientCompany]:
        query = self._client.table(self.TABLE).select(self._COLS).eq("owner_id", str(owner_id))
        if not include_archived:
            query = query.eq("status", "active")
        response = query.order("company_name").execute()
        return [_map_row(row) for row in get_rows(response)]

    def find_by_owner_and_tax_id(
        self, owner_id: UUID, company_tax_id: str
    ) -> OfficeClientCompany | None:
        nif = (company_tax_id or "").strip()
        if not nif:
            return None
        response = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("owner_id", str(owner_id))
            .ilike("company_tax_id", nif)
            .eq("status", "active")
            .limit(1)
            .execute()
        )
        row = get_single_row(response)
        return _map_row(row) if row else None

    def update(self, client_id: UUID, **fields) -> OfficeClientCompany:
        payload = _clean_payload(fields)
        if not payload:
            existing = self.find_by_id(client_id)
            if existing is None:
                raise EntityNotFoundError("Empresa Promotora", str(client_id))
            return existing
        response = (
            self._client.table(self.TABLE)
            .update(payload)
            .eq("id", str(client_id))
            .execute()
        )
        row = get_single_row(response)
        if row is None:
            raise EntityNotFoundError("Empresa Promotora", str(client_id))
        return _map_row(row)

    def count_by_owner(self, owner_id: UUID) -> int:
        response = (
            self._client.table(self.TABLE)
            .select("id", count="exact")
            .eq("owner_id", str(owner_id))
            .eq("status", "active")
            .execute()
        )
        return int(response.count or 0)
