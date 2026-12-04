"""Implementação Supabase para ViabilizA+ Connect & Africa Cost Intelligence Platform."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from supabase import Client

from app.domain.catalog.cost_intelligence_seed import (
    get_seed_cost_products,
    get_seed_market_prices,
)
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.infrastructure.supabase.response_helpers import get_rows


def _f(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


class SupabaseConnectCostRepository(IConnectCostRepository):
    PRODUCTS_TABLE = "cost_products"
    PRICES_TABLE = "cost_market_prices"
    HISTORY_TABLE = "cost_price_history"
    FEEDS_TABLE = "connect_normalized_feeds"
    KEYS_TABLE = "connect_api_keys"

    def __init__(self, client: Client) -> None:
        self._client = client
        self._seeded_checked = False

    def _fetch_all(self, query_builder, *, page_size: int = 1000) -> list[dict[str, Any]]:
        """Pagina automaticamente acima do limite padrão de 1000 linhas do PostgREST."""
        rows: list[dict[str, Any]] = []
        offset = 0
        for _ in range(50):
            res = query_builder.range(offset, offset + page_size - 1).execute()
            batch = get_rows(res)
            if not batch:
                break
            rows.extend(batch)
            if len(batch) < page_size:
                break
            offset += page_size
        return rows

    def _ensure_seeded(self) -> None:
        if self._seeded_checked:
            return
        prods = get_seed_cost_products()
        res_p = self._client.table(self.PRODUCTS_TABLE).select("product_code").limit(2000).execute()
        existing_codes = {str(r["product_code"]) for r in get_rows(res_p)}

        missing_prods = [p for p in prods if p["product_code"] not in existing_codes]
        if missing_prods:
            for i in range(0, len(missing_prods), 200):
                self._client.table(self.PRODUCTS_TABLE).upsert(
                    missing_prods[i : i + 200], on_conflict="product_code"
                ).execute()

        res_m = self._client.table(self.PRICES_TABLE).select("id").limit(1).execute()
        if not get_rows(res_m) or missing_prods:
            missing_set = {p["product_code"] for p in missing_prods} if get_rows(res_m) else None
            prices, history = get_seed_market_prices()
            if missing_set is not None:
                prices = [p for p in prices if p["product_code"] in missing_set]
                history = [h for h in history if h["product_code"] in missing_set]
            for i in range(0, len(prices), 150):
                self._client.table(self.PRICES_TABLE).insert(prices[i : i + 150]).execute()
            for i in range(0, len(history), 200):
                self._client.table(self.HISTORY_TABLE).upsert(
                    history[i : i + 200],
                    on_conflict="product_code,country_code,province,period_ym",
                ).execute()
        self._seeded_checked = True

    def list_products(self, *, category: str | None = None) -> list[dict[str, Any]]:
        self._ensure_seeded()
        q = self._client.table(self.PRODUCTS_TABLE).select("*").order("category").order("name_pt")
        if category and category.lower() != "all":
            q = q.eq("category", category.lower().strip())
        rows = self._fetch_all(q)
        for r in rows:
            r["base_price_aoa"] = _f(r.get("base_price_aoa"), 0.0)
        return rows

    def list_prices(
        self,
        *,
        country_code: str | None = None,
        product_code: str | None = None,
        province: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        self._ensure_seeded()
        prods = self.list_products(category=category)
        allowed_codes = {p["product_code"] for p in prods}

        q = self._client.table(self.PRICES_TABLE).select("*").order("collected_at", desc=True)
        if country_code and country_code.upper() != "ALL":
            q = q.eq("country_code", country_code.upper().strip())
        if product_code:
            q = q.eq("product_code", product_code.strip().lower())
        rows = self._fetch_all(q)

        prov_f = (province or "").strip().lower()
        out = []
        for r in rows:
            if category and category.lower() != "all" and r.get("product_code") not in allowed_codes:
                continue
            if prov_f and prov_f != "all" and str(r.get("province") or "").lower() != prov_f:
                continue
            r["price"] = _f(r.get("price"), 0.0)
            out.append(r)
        return out

    def add_market_price(self, row: dict[str, Any]) -> dict[str, Any]:
        self._ensure_seeded()
        now_dt = datetime.now(timezone.utc)
        payload = {
            "product_code": str(row["product_code"]).strip().lower(),
            "product_name": str(row["product_name"]).strip(),
            "country_code": str(row.get("country_code") or "AO").upper().strip(),
            "province": str(row.get("province") or "Luanda").strip(),
            "supplier_name": str(row.get("supplier_name") or "Recolha de Mercado").strip(),
            "price": float(row["price"]),
            "currency": str(row.get("currency") or "AOA").upper().strip(),
            "unit": str(row.get("unit") or "Unidade").strip(),
            "source_type": str(row.get("source_type") or "field_survey"),
            "verified": bool(row.get("verified", True)),
            "collected_at": str(row.get("collected_at") or now_dt.date().isoformat()),
        }
        res = self._client.table(self.PRICES_TABLE).insert(payload).execute()
        inserted = get_rows(res)[0] if get_rows(res) else payload

        # Actualizar/reagregar ponto do mês corrente no histórico
        ym = now_dt.strftime("%Y-%m")
        all_same = self.list_prices(
            country_code=payload["country_code"],
            product_code=payload["product_code"],
            province=payload["province"],
        )
        vals = [float(x["price"]) for x in all_same if float(x.get("price") or 0) > 0]
        if vals:
            hist_row = {
                "product_code": payload["product_code"],
                "country_code": payload["country_code"],
                "province": payload["province"],
                "period_ym": ym,
                "average_price": round(sum(vals) / len(vals), 2),
                "minimum_price": round(min(vals), 2),
                "maximum_price": round(max(vals), 2),
                "currency": payload["currency"],
                "sample_count": len(vals),
            }
            self._client.table(self.HISTORY_TABLE).upsert(
                hist_row,
                on_conflict="product_code,country_code,province,period_ym",
            ).execute()
        return inserted

    def list_price_history(
        self,
        *,
        product_code: str,
        country_code: str | None = None,
        province: str | None = None,
    ) -> list[dict[str, Any]]:
        self._ensure_seeded()
        q = (
            self._client.table(self.HISTORY_TABLE)
            .select("*")
            .eq("product_code", product_code.strip().lower())
            .order("period_ym")
        )
        if country_code and country_code.upper() != "ALL":
            q = q.eq("country_code", country_code.upper().strip())
        rows = get_rows(q.execute())
        prov_f = (province or "").strip().lower()
        if prov_f and prov_f != "all":
            rows = [r for r in rows if str(r.get("province") or "").lower() == prov_f]
        for r in rows:
            r["average_price"] = _f(r.get("average_price"), 0.0)
            r["minimum_price"] = _f(r.get("minimum_price"), 0.0)
            r["maximum_price"] = _f(r.get("maximum_price"), 0.0)
        return rows

    def save_normalized_feed(self, row: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "owner_id": str(row["owner_id"]),
            "feed_kind": str(row["feed_kind"]),
            "source_system": str(row["source_system"]),
            "company_name": str(row["company_name"]),
            "period_label": str(row["period_label"]),
            "currency": str(row.get("currency") or "AOA").upper(),
            "canonical_payload": row["canonical_payload"],
            "raw_mapping_stats": row.get("raw_mapping_stats") or {},
        }
        res = self._client.table(self.FEEDS_TABLE).insert(payload).execute()
        rows = get_rows(res)
        return rows[0] if rows else payload

    def list_normalized_feeds(self, *, owner_id: UUID, feed_kind: str | None = None) -> list[dict[str, Any]]:
        q = (
            self._client.table(self.FEEDS_TABLE)
            .select("*")
            .eq("owner_id", str(owner_id))
            .order("created_at", desc=True)
            .limit(40)
        )
        if feed_kind:
            q = q.eq("feed_kind", feed_kind)
        return get_rows(q.execute())

    def create_api_key(self, row: dict[str, Any]) -> dict[str, Any]:
        current_ym = datetime.now(timezone.utc).strftime("%Y-%m")
        payload = {
            "owner_id": str(row["owner_id"]),
            "key_name": str(row["key_name"]),
            "key_prefix": str(row["key_prefix"]),
            "key_hash": str(row["key_hash"]),
            "scopes": row.get("scopes") or ["prices:read", "costing:write", "connect:read"],
            "requests_count": 0,
            "monthly_quota": int(row.get("monthly_quota") or 100),
            "quota_period_ym": str(row.get("quota_period_ym") or current_ym),
            "is_active": True,
        }
        res = self._client.table(self.KEYS_TABLE).insert(payload).execute()
        rows = get_rows(res)
        out = dict(rows[0] if rows else payload)
        out.pop("key_hash", None)
        return out

    def list_api_keys(self, *, owner_id: UUID) -> list[dict[str, Any]]:
        res = (
            self._client.table(self.KEYS_TABLE)
            .select(
                "id, owner_id, key_name, key_prefix, scopes, requests_count, "
                "monthly_quota, quota_period_ym, last_used_at, is_active, created_at"
            )
            .eq("owner_id", str(owner_id))
            .order("created_at", desc=True)
            .execute()
        )
        return get_rows(res)

    def revoke_api_key(self, *, owner_id: UUID, key_id: UUID) -> bool:
        res = (
            self._client.table(self.KEYS_TABLE)
            .update({"is_active": False})
            .eq("id", str(key_id))
            .eq("owner_id", str(owner_id))
            .execute()
        )
        return len(get_rows(res)) > 0

    def record_api_key_usage(self, *, key_hash: str) -> dict[str, Any] | None:
        res = (
            self._client.table(self.KEYS_TABLE)
            .select(
                "id, owner_id, key_name, key_prefix, scopes, requests_count, "
                "monthly_quota, quota_period_ym, is_active"
            )
            .eq("key_hash", key_hash)
            .eq("is_active", True)
            .limit(1)
            .execute()
        )
        rows = get_rows(res)
        if not rows:
            return None
        row = rows[0]
        current_ym = datetime.now(timezone.utc).strftime("%Y-%m")
        monthly_quota = int(row.get("monthly_quota") or 100)
        stored_ym = str(row.get("quota_period_ym") or current_ym)
        current_count = 0 if stored_ym != current_ym else int(row.get("requests_count") or 0)
        if current_count >= monthly_quota:
            return {
                **row,
                "requests_count": current_count,
                "monthly_quota": monthly_quota,
                "quota_period_ym": current_ym,
                "quota_exceeded": True,
            }
        next_count = current_count + 1
        self._client.table(self.KEYS_TABLE).update(
            {
                "requests_count": next_count,
                "quota_period_ym": current_ym,
                "last_used_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", row["id"]).execute()
        row["requests_count"] = next_count
        row["monthly_quota"] = monthly_quota
        row["quota_period_ym"] = current_ym
        row["quota_exceeded"] = False
        return row
