"""Implementação Supabase para Africa Economic Observatory (AEO) & Regulatory Alerts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from supabase import Client

from app.domain.catalog.aeo_countries_seed import (
    get_seed_aeo_countries,
    get_seed_regulatory_alerts,
)
from app.domain.repositories.aeo_repository import IAeoRepository
from app.infrastructure.supabase.response_helpers import get_rows


def _f(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _normalize_country(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    for col in (
        "gdp_usd_billions",
        "gdp_growth_pct",
        "inflation_pct",
        "policy_rate_pct",
        "fiscal_balance_gdp_pct",
        "tax_revenue_gdp_pct",
        "public_debt_gdp_pct",
        "external_debt_gdp_pct",
        "reserves_months_imports",
        "fdi_gdp_pct",
        "exports_gdp_pct",
        "imports_gdp_pct",
        "electricity_access_pct",
        "internet_users_pct",
        "vat_rate_pct",
        "cit_rate_pct",
        "country_risk_premium_pct",
        "esg_score",
        "governance_score",
    ):
        if col in out and out[col] is not None:
            out[col] = _f(out[col], 0.0)
    out.setdefault("policy_scores", {})
    out.setdefault("scenarios", {})
    out.setdefault("top_reforms", [])
    return out


class SupabaseAeoRepository(IAeoRepository):
    COUNTRIES_TABLE = "aeo_country_profiles"
    ALERTS_TABLE = "aeo_regulatory_alerts"
    _COUNTRIES_COLS = "central_bank,cit_rate_pct,country_code,country_name_en,country_name_pt,country_risk_premium_pct,created_at,currency,electricity_access_pct,esg_score,exports_gdp_pct,external_debt_gdp_pct,fdi_gdp_pct,fiscal_balance_gdp_pct,gdp_growth_pct,gdp_usd_billions,governance_score,id,imports_gdp_pct,inflation_pct,internet_users_pct,iso3_code,last_synced_at,policy_rate_pct,policy_scores,public_debt_gdp_pct,region_group,reserves_months_imports,scenarios,source_provider,tax_revenue_gdp_pct,top_reforms,updated_at,vat_rate_pct"
    _ALERTS_COLS = "category,country_code,created_at,id,impact_level,is_active,published_date,source_name,source_url,summary_en,summary_pt,title_en,title_pt"

    def __init__(self, client: Client) -> None:
        self._client = client

    def _ensure_countries_seeded(self) -> list[dict[str, Any]]:
        res = self._client.table(self.COUNTRIES_TABLE).select(self._COUNTRIES_COLS).order("gdp_usd_billions", desc=True).execute()
        rows = get_rows(res)
        if not rows:
            rows = self.upsert_countries(get_seed_aeo_countries())
        return [_normalize_country(r) for r in rows]

    def _ensure_alerts_seeded(self) -> list[dict[str, Any]]:
        res = (
            self._client.table(self.ALERTS_TABLE)
            .select(self._ALERTS_COLS)
            .eq("is_active", True)
            .order("published_date", desc=True)
            .execute()
        )
        rows = get_rows(res)
        if not rows:
            seeds = get_seed_regulatory_alerts()
            ins = self._client.table(self.ALERTS_TABLE).insert(seeds).execute()
            rows = get_rows(ins)
        return rows

    def list_countries(self, *, region: str | None = None) -> list[dict[str, Any]]:
        rows = self._ensure_countries_seeded()
        reg = (region or "").strip().upper()
        if not reg or reg == "ALL":
            return rows
        return [r for r in rows if reg in str(r.get("region_group") or "").upper()]

    def get_country(self, country_code: str) -> dict[str, Any] | None:
        cc = (country_code or "").strip().upper()
        if not cc:
            return None
        res = self._client.table(self.COUNTRIES_TABLE).select(self._COUNTRIES_COLS).eq("country_code", cc).limit(1).execute()
        rows = get_rows(res)
        if rows:
            return _normalize_country(rows[0])
        all_rows = self._ensure_countries_seeded()
        for r in all_rows:
            if str(r.get("country_code") or "").upper() == cc:
                return r
        return None

    def upsert_countries(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        allowed = {
            "country_code",
            "iso3_code",
            "country_name_pt",
            "country_name_en",
            "region_group",
            "currency",
            "central_bank",
            "gdp_usd_billions",
            "gdp_growth_pct",
            "inflation_pct",
            "policy_rate_pct",
            "fiscal_balance_gdp_pct",
            "tax_revenue_gdp_pct",
            "public_debt_gdp_pct",
            "external_debt_gdp_pct",
            "reserves_months_imports",
            "fdi_gdp_pct",
            "exports_gdp_pct",
            "imports_gdp_pct",
            "electricity_access_pct",
            "internet_users_pct",
            "vat_rate_pct",
            "cit_rate_pct",
            "country_risk_premium_pct",
            "esg_score",
            "governance_score",
            "policy_scores",
            "scenarios",
            "top_reforms",
            "source_provider",
            "last_synced_at",
        }
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = []
        for r in rows:
            clean = {k: v for k, v in r.items() if k in allowed}
            clean["country_code"] = str(clean["country_code"]).upper().strip()
            clean.setdefault("last_synced_at", now_iso)
            payload.append(clean)
        res = self._client.table(self.COUNTRIES_TABLE).upsert(payload, on_conflict="country_code").execute()
        return [_normalize_country(r) for r in get_rows(res)]

    def list_alerts(self, *, country_code: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        rows = self._ensure_alerts_seeded()
        cc = (country_code or "").strip().upper()
        if cc and cc != "ALL":
            rows = [r for r in rows if str(r.get("country_code") or "").upper() == cc]
        return rows[: max(1, min(100, limit))]

    def create_alert(self, row: dict[str, Any]) -> dict[str, Any]:
        raw_url = str(row.get("source_url") or "").strip()
        safe_url = raw_url[:400] if raw_url.startswith(("http://", "https://")) else None
        payload = {
            "country_code": str(row["country_code"]).upper().strip(),
            "category": str(row.get("category") or "fiscal_monetary"),
            "impact_level": str(row.get("impact_level") or "high"),
            "title_pt": str(row["title_pt"]).strip(),
            "title_en": str(row.get("title_en") or row["title_pt"]).strip(),
            "summary_pt": str(row["summary_pt"]).strip(),
            "summary_en": str(row.get("summary_en") or row["summary_pt"]).strip(),
            "source_name": str(row.get("source_name") or "Regulador Nacional").strip(),
            "source_url": safe_url,
            "published_date": str(row.get("published_date") or datetime.now(timezone.utc).date().isoformat()),
            "is_active": True,
        }
        res = self._client.table(self.ALERTS_TABLE).insert(payload).execute()
        rows = get_rows(res)
        return rows[0] if rows else payload
