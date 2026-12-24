"""Implementação Supabase para mandatos IPO & Corporate Valuation."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from supabase import Client

from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row

_FIELDS = (
    "client_company_id",
    "project_id",
    "company_name",
    "exchange_code",
    "listing_segment",
    "country",
    "currency",
    "sector",
    "is_fintech",
    "auditor_name",
    "legal_advisor",
    "lead_coordinator",
    "historical_financials",
    "valuation_inputs",
    "readiness_checklist",
    "last_valuation_result",
    "status",
    "last_calculated_at",
)


def _parse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    return datetime.fromisoformat(val.replace("Z", "+00:00"))


def _parse_uuid(val: str | None) -> UUID | None:
    if not val:
        return None
    return UUID(val)


def _map_row(row: dict) -> IpoMandate:
    return IpoMandate(
        id=UUID(row["id"]),
        owner_id=UUID(row["owner_id"]),
        client_company_id=_parse_uuid(row.get("client_company_id")),
        project_id=_parse_uuid(row.get("project_id")),
        company_name=row["company_name"],
        exchange_code=row.get("exchange_code") or "BODIVA",
        listing_segment=row.get("listing_segment"),
        country=row.get("country") or "AO",
        currency=row.get("currency") or "AOA",
        sector=row.get("sector") or "services",
        is_fintech=bool(row.get("is_fintech", False)),
        auditor_name=row.get("auditor_name"),
        legal_advisor=row.get("legal_advisor"),
        lead_coordinator=row.get("lead_coordinator"),
        historical_financials=list(row.get("historical_financials") or []),
        valuation_inputs=dict(row.get("valuation_inputs") or {}),
        readiness_checklist=dict(row.get("readiness_checklist") or {}),
        last_valuation_result=dict(row.get("last_valuation_result") or {}),
        status=row.get("status") or "structuring",
        last_calculated_at=_parse_dt(row.get("last_calculated_at")),
        created_at=_parse_dt(row.get("created_at")),
        updated_at=_parse_dt(row.get("updated_at")),
    )


def _clean_payload(fields: dict) -> dict:
    payload: dict = {}
    for key in _FIELDS:
        if key not in fields:
            continue
        val = fields[key]
        if isinstance(val, UUID):
            val = str(val)
        elif isinstance(val, datetime):
            val = val.isoformat()
        elif isinstance(val, str):
            val = val.strip()
            if val == "" and key != "company_name":
                val = None
        payload[key] = val
    return payload


class SupabaseIpoMandateRepository(IIpoMandateRepository):
    TABLE = "ipo_mandates"
    _COLS = "auditor_name,client_company_id,company_name,country,created_at,currency,exchange_code,historical_financials,id,is_fintech,last_calculated_at,last_valuation_result,lead_coordinator,legal_advisor,listing_segment,owner_id,project_id,readiness_checklist,sector,status,updated_at,valuation_inputs"

    def __init__(self, client: Client) -> None:
        self._client = client

    def create(self, *, owner_id: UUID, **fields) -> IpoMandate:
        payload = {"owner_id": str(owner_id), **_clean_payload(fields)}
        if not payload.get("exchange_code"):
            payload["exchange_code"] = "BODIVA"
        res = self._client.table(self.TABLE).insert(payload).execute()
        row = get_single_row(res)
        if not row:
            raise EntityNotFoundError("Mandato IPO", "create")
        return _map_row(row)

    def list_by_owner(self, owner_id: UUID) -> list[IpoMandate]:
        res = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("owner_id", str(owner_id))
            .neq("status", "archived")
            .order("updated_at", desc=True)
            .execute()
        )
        return [_map_row(r) for r in get_rows(res)]

    def find_by_id(self, mandate_id: UUID) -> IpoMandate | None:
        res = self._client.table(self.TABLE).select(self._COLS).eq("id", str(mandate_id)).execute()
        row = get_single_row(res)
        return _map_row(row) if row else None

    def find_by_project_id(self, project_id: UUID, *, owner_id: UUID | None = None) -> IpoMandate | None:
        q = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("project_id", str(project_id))
            .neq("status", "archived")
        )
        if owner_id is not None:
            q = q.eq("owner_id", str(owner_id))
        res = q.order("updated_at", desc=True).limit(1).execute()
        row = get_single_row(res)
        return _map_row(row) if row else None

    def update(self, mandate_id: UUID, **fields) -> IpoMandate:
        payload = _clean_payload(fields)
        if not payload:
            found = self.find_by_id(mandate_id)
            if not found:
                raise EntityNotFoundError("Mandato IPO", str(mandate_id))
            return found
        res = self._client.table(self.TABLE).update(payload).eq("id", str(mandate_id)).execute()
        row = get_single_row(res)
        if not row:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        return _map_row(row)
