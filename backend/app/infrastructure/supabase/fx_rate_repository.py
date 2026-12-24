"""Implementação Supabase para tabela public.fx_rates."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from supabase import Client

from app.domain.repositories.fx_rate_repository import IFxRateRepository
from app.infrastructure.supabase.response_helpers import get_rows


class SupabaseFxRateRepository(IFxRateRepository):
    TABLE = "fx_rates"
    _COLS = "currency_code,source,units_per_usd,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    def list_all(self) -> list[dict[str, Any]]:
        res = self._client.table(self.TABLE).select(self._COLS).order("currency_code").execute()
        return get_rows(res)

    def upsert_many(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = [
            {
                "currency_code": str(r["currency_code"]).upper(),
                "units_per_usd": float(r["units_per_usd"]),
                "source": str(r.get("source") or "live_api"),
                "updated_at": str(r.get("updated_at") or now_iso),
            }
            for r in rows
        ]
        res = self._client.table(self.TABLE).upsert(payload, on_conflict="currency_code").execute()
        return get_rows(res)
