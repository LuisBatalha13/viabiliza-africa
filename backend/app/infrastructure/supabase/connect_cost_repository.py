"""Implementação Supabase para ViabilizA+ Connect & Africa Cost Intelligence Platform."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any
from uuid import UUID

from supabase import Client

logger = logging.getLogger(__name__)

from app.domain.catalog.cost_intelligence_seed import (
    get_seed_cost_products,
    get_seed_market_prices,
)
from app.domain.services.vmico_budget_engine import get_seed_budget_templates
from app.domain.exceptions.domain_exceptions import ValidationError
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
    ALIASES_TABLE = "cost_product_aliases"
    INVOICES_TABLE = "erp_invoice_headers"
    INVOICE_LINES_TABLE = "erp_invoice_lines"
    BENCHMARKS_TABLE = "price_benchmarks"
    SECTOR_INDICES_TABLE = "cost_sector_indices"
    PRICE_FORECASTS_TABLE = "price_forecasts"
    SALES_FORECASTS_TABLE = "sales_forecasts"
    BUDGET_TEMPLATES_TABLE = "budget_templates"
    BUDGET_LINES_TABLE = "budget_lines"
    EXTERNAL_ICP_TABLE = "external_icp_country_cache"
    EXTERNAL_NUMBEO_TABLE = "external_numbeo_cache"

    _PRODUCT_COLS = "id,product_code,name_pt,name_en,category,unit,base_price_aoa,specs,created_at,updated_at,subcategory,item_type,brand,country_origin,active"
    _PRICE_COLS = "id,product_code,product_name,country_code,province,supplier_name,price,currency,unit,source_type,verified,collected_at,created_at,city,item_type,quantity,exchange_rate,price_usd,buyer,project_id,invoice_reference,confidence_level,quality_status,z_score"
    _HISTORY_COLS = "id,product_code,country_code,province,period_ym,average_price,minimum_price,maximum_price,currency,sample_count"
    _FEED_COLS = "id,owner_id,feed_kind,source_system,company_name,period_label,currency,canonical_payload,raw_mapping_stats,created_at"
    _ALIAS_COLS = "id,alias_normalized,raw_example,product_code,source_system,confidence,created_at"
    _INVOICE_COLS = "id,owner_id,company_id,company_name,source_system,invoice_number,supplier,country_code,province,city,invoice_date,currency,total_amount,mapped_lines_count,published_observations_count,created_at"
    _INVOICE_LINE_COLS = "id,invoice_id,product_code,raw_sku,description,quantity,unit,unit_price,net_amount,mapping_confidence,quality_status,z_score,created_at"
    _BENCHMARK_COLS = "id,product_code,country_code,city,currency,erp_avg,erp_min,erp_max,numbeo_avg,icp_equivalent,market_avg,market_median,market_std_dev,deviation_numbeo,deviation_icp,valid_count,outlier_count,confidence_score,last_update,icp_source,icp_year,numbeo_source"
    _BUDGET_TPL_COLS = "id,template_code,name_pt,name_en,sector,project_type,project_size,default_capacity,capacity_unit,default_area_m2,default_employees,is_active,created_at"
    _BUDGET_LINE_COLS = "id,template_id,item_type,wbs_code,category,description,product_code,quantity_formula,unit_cost_formula,unit,cost_center,asset_class,sort_order,created_at"
    _EXT_ICP_COLS = "country_code,iso3_code,ppp_gdp,ppp_private,wb_exchange_rate,price_level_ratio,private_price_level_ratio,data_year,source_provider,synced_at"
    _EXT_NUMBEO_COLS = "id,country_code,city,product_code,numbeo_item_name,price_local,currency,contributors,source_provider,synced_at"

    def __init__(self, client: Client) -> None:
        self._client = client
        self._seeded_checked = False

    def _fetch_all(
        self,
        query_builder,
        *,
        page_size: int = 1000,
        max_rows: int = 5000,
    ) -> list[dict[str, Any]]:
        """Pagina acima do limite padrão de 1000 linhas do PostgREST com tecto anti-OOM (V-PERF-02)."""
        rows: list[dict[str, Any]] = []
        offset = 0
        eff_limit = max(1, min(int(max_rows), 10000))
        while offset < eff_limit:
            batch_size = min(page_size, eff_limit - offset)
            res = query_builder.range(offset, offset + batch_size - 1).execute()
            batch = get_rows(res)
            if not batch:
                break
            rows.extend(batch)
            if len(batch) < batch_size:
                break
            offset += batch_size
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
        q = self._client.table(self.PRODUCTS_TABLE).select(self._PRODUCT_COLS).order("category").order("name_pt")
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

        q = self._client.table(self.PRICES_TABLE).select(self._PRICE_COLS).order("collected_at", desc=True)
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
        base_payload: dict[str, Any] = {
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
        ext_payload = {
            **base_payload,
            "city": row.get("city") or base_payload["province"],
            "item_type": str(row.get("item_type") or "product"),
            "quantity": float(row.get("quantity") or 1.0),
            "exchange_rate": float(row["exchange_rate"]) if row.get("exchange_rate") is not None else None,
            "price_usd": float(row["price_usd"]) if row.get("price_usd") is not None else None,
            "buyer": row.get("buyer"),
            "invoice_reference": row.get("invoice_reference"),
            "confidence_level": float(row.get("confidence_level") or 0.85),
            "quality_status": str(row.get("quality_status") or "VALID").upper(),
            "z_score": float(row.get("z_score") or 0.0),
        }
        try:
            res = self._client.table(self.PRICES_TABLE).insert(ext_payload).execute()
        except Exception:
            # Retrocompatibilidade caso a migração 058 ainda não tenha sido aplicada no Supabase
            res = self._client.table(self.PRICES_TABLE).insert(base_payload).execute()
        inserted = get_rows(res)[0] if get_rows(res) else ext_payload

        # Actualizar/reagregar ponto do mês corrente no histórico excluindo OUTLIERs
        ym = now_dt.strftime("%Y-%m")
        all_same = self.list_prices(
            country_code=base_payload["country_code"],
            product_code=base_payload["product_code"],
            province=base_payload["province"],
        )
        vals = [
            float(x["price"])
            for x in all_same
            if float(x.get("price") or 0) > 0 and str(x.get("quality_status") or "VALID").upper() != "OUTLIER"
        ]
        if vals:
            hist_row = {
                "product_code": base_payload["product_code"],
                "country_code": base_payload["country_code"],
                "province": base_payload["province"],
                "period_ym": ym,
                "average_price": round(sum(vals) / len(vals), 2),
                "minimum_price": round(min(vals), 2),
                "maximum_price": round(max(vals), 2),
                "currency": base_payload["currency"],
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
            .select(self._HISTORY_COLS)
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
            .select(self._FEED_COLS)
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
        current_ym = datetime.now(timezone.utc).strftime("%Y-%m")
        # V-SEC-18: preferir RPC PostgreSQL atómico (migração 074); fallback seguro se indisponível
        rpc_fn = getattr(self._client, "rpc", None)
        if callable(rpc_fn):
            try:
                rpc_res = rpc_fn(
                    "record_connect_api_key_usage_atomic",
                    {"p_key_hash": key_hash, "p_period_ym": current_ym},
                ).execute()
                rpc_rows = getattr(rpc_res, "data", None)
                if isinstance(rpc_rows, list):
                    if not rpc_rows:
                        return None
                    first = rpc_rows[0]
                    if (
                        isinstance(first, dict)
                        and "quota_exceeded" in first
                        and "requests_count" in first
                    ):
                        return dict(first)
            except Exception as exc:
                logger.debug(
                    "RPC record_connect_api_key_usage_atomic indisponível, fallback tabela: %s",
                    exc,
                )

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

    # ── V-MICO Sprint 1: Aliases, ERP Invoices & Price Benchmarks ─────────────

    @staticmethod
    def _is_missing_vmico_table(exc: Exception) -> bool:
        msg = str(exc).lower()
        return any(
            tok in msg
            for tok in (
                "pgrst205",
                "42p01",
                "cost_product_aliases",
                "erp_invoice_headers",
                "price_benchmarks",
                "cost_sector_indices",
                "price_forecasts",
                "sales_forecasts",
                "budget_templates",
                "budget_lines",
                "external_icp_country_cache",
                "external_numbeo_cache",
            )
        )

    def list_product_aliases(self) -> list[dict[str, Any]]:
        try:
            res = self._client.table(self.ALIASES_TABLE).select(self._ALIAS_COLS).order("created_at", desc=True).limit(1000).execute()
            return get_rows(res)
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return []
            raise

    def save_product_alias(self, row: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "alias_normalized": str(row["alias_normalized"]).strip().lower(),
            "raw_example": str(row["raw_example"]).strip(),
            "product_code": str(row["product_code"]).strip().lower(),
            "source_system": str(row.get("source_system") or "manual").strip(),
            "confidence": float(row.get("confidence") or 1.0),
        }
        try:
            res = (
                self._client.table(self.ALIASES_TABLE)
                .upsert(payload, on_conflict="alias_normalized")
                .execute()
            )
            rows = get_rows(res)
            return rows[0] if rows else payload
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                raise ValidationError(
                    "Tabelas V-MICO ainda não criadas no Supabase. Execute 058_vmico_erp_invoices_benchmarks.sql no SQL Editor."
                ) from exc
            raise

    def save_erp_invoice(
        self,
        *,
        header: dict[str, Any],
        lines: list[dict[str, Any]],
    ) -> dict[str, Any]:
        header_payload = {
            "owner_id": str(header["owner_id"]),
            "company_id": str(header.get("company_id") or "") or None,
            "company_name": str(header.get("company_name") or "Empresa Cliente"),
            "source_system": str(header.get("source_system") or "erp"),
            "invoice_number": str(header["invoice_number"]),
            "supplier": header.get("supplier"),
            "country_code": str(header.get("country_code") or "AO").upper(),
            "province": str(header.get("province") or "Luanda"),
            "city": header.get("city") or str(header.get("province") or "Luanda"),
            "invoice_date": str(header.get("invoice_date") or datetime.now(timezone.utc).date().isoformat()),
            "currency": str(header.get("currency") or "AOA").upper(),
            "total_amount": float(header.get("total_amount") or 0.0),
            "mapped_lines_count": int(header.get("mapped_lines_count") or 0),
            "published_observations_count": int(header.get("published_observations_count") or 0),
        }
        try:
            h_res = self._client.table(self.INVOICES_TABLE).insert(header_payload).execute()
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                raise ValidationError(
                    "Execute a migração 058_vmico_erp_invoices_benchmarks.sql no SQL Editor do Supabase antes de importar faturas."
                ) from exc
            raise

        saved_header = get_rows(h_res)[0] if get_rows(h_res) else header_payload
        invoice_id = saved_header.get("id")
        saved_lines: list[dict[str, Any]] = []
        if invoice_id and lines:
            line_rows = [
                {
                    "invoice_id": str(invoice_id),
                    "product_code": ln.get("product_code"),
                    "raw_sku": ln.get("raw_sku"),
                    "description": str(ln.get("description") or "")[:300],
                    "quantity": float(ln.get("quantity") or 1.0),
                    "unit": str(ln.get("unit") or "un")[:40],
                    "unit_price": float(ln.get("unit_price") or 0.0),
                    "net_amount": float(ln.get("net_amount") or 0.0),
                    "mapping_confidence": float(ln.get("mapping_confidence") or 0.0),
                    "quality_status": str(ln.get("quality_status") or "VALID"),
                    "z_score": float(ln.get("z_score") or 0.0),
                }
                for ln in lines
            ]
            l_res = self._client.table(self.INVOICE_LINES_TABLE).insert(line_rows).execute()
            saved_lines = get_rows(l_res) or line_rows

        return {**saved_header, "lines": saved_lines}

    def list_erp_invoices(self, *, owner_id: UUID, limit: int = 30) -> list[dict[str, Any]]:
        try:
            h_res = (
                self._client.table(self.INVOICES_TABLE)
                .select(self._INVOICE_COLS)
                .eq("owner_id", str(owner_id))
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            headers = get_rows(h_res)
            if not headers:
                return []
            ids = [str(h["id"]) for h in headers if h.get("id")]
            lines_by_inv: dict[str, list[dict[str, Any]]] = {}
            if ids:
                l_res = (
                    self._client.table(self.INVOICE_LINES_TABLE)
                    .select(self._INVOICE_LINE_COLS)
                    .in_("invoice_id", ids)
                    .execute()
                )
                for ln in get_rows(l_res):
                    lines_by_inv.setdefault(str(ln["invoice_id"]), []).append(ln)
            return [{**h, "lines": lines_by_inv.get(str(h["id"]), [])} for h in headers]
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return []
            raise

    def upsert_price_benchmark(self, row: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "product_code": str(row["product_code"]).strip().lower(),
            "country_code": str(row["country_code"]).upper().strip(),
            "city": str(row.get("city") or "Todas").strip(),
            "currency": str(row.get("currency") or "AOA").upper().strip(),
            "erp_avg": row.get("erp_average"),
            "erp_min": row.get("erp_min"),
            "erp_max": row.get("erp_max"),
            "numbeo_avg": row.get("numbeo"),
            "icp_equivalent": row.get("icp"),
            "market_avg": float(row.get("market_average") or 0.0),
            "market_median": float(row.get("market_median") or 0.0),
            "market_std_dev": float(row.get("market_std_dev") or 0.0),
            "deviation_numbeo": row.get("deviation_numbeo"),
            "deviation_icp": row.get("deviation_icp"),
            "valid_count": int(row.get("valid_count") or 0),
            "outlier_count": int(row.get("outlier_count") or 0),
            "confidence_score": float(row.get("confidence_score") or 0.70),
            "icp_source": str(row.get("icp_source") or "parametric_icp_model"),
            "icp_year": row.get("icp_year"),
            "numbeo_source": str(row.get("numbeo_source") or "parametric_city_model"),
            "last_update": datetime.now(timezone.utc).isoformat(),
        }
        try:
            res = (
                self._client.table(self.BENCHMARKS_TABLE)
                .upsert(payload, on_conflict="product_code,country_code,city")
                .execute()
            )
            rows = get_rows(res)
            return rows[0] if rows else payload
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return payload
            raise

    def list_price_benchmarks(
        self,
        *,
        country_code: str | None = None,
        product_code: str | None = None,
    ) -> list[dict[str, Any]]:
        try:
            q = self._client.table(self.BENCHMARKS_TABLE).select(self._BENCHMARK_COLS).order("last_update", desc=True)
            if country_code and country_code.upper() != "ALL":
                q = q.eq("country_code", country_code.upper().strip())
            if product_code:
                q = q.eq("product_code", product_code.strip().lower())
            return get_rows(q.execute())
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return []
            raise

    def upsert_sector_indices(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        try:
            res = (
                self._client.table(self.SECTOR_INDICES_TABLE)
                .upsert(rows, on_conflict="index_type,country_code,month_ym")
                .execute()
            )
            return get_rows(res) or rows
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return rows
            raise

    def upsert_price_forecasts(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        try:
            res = (
                self._client.table(self.PRICE_FORECASTS_TABLE)
                .upsert(rows, on_conflict="product_code,country_code,province,forecast_ym")
                .execute()
            )
            return get_rows(res) or rows
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return rows
            raise

    def upsert_sales_forecasts(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        try:
            res = (
                self._client.table(self.SALES_FORECASTS_TABLE)
                .upsert(rows, on_conflict="product_code,country_code,province,forecast_ym")
                .execute()
            )
            return get_rows(res) or rows
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return rows
            raise

    def list_budget_templates(self) -> list[dict[str, Any]]:
        seed = get_seed_budget_templates()
        try:
            res_t = self._client.table(self.BUDGET_TEMPLATES_TABLE).select(self._BUDGET_TPL_COLS).order("template_code").execute()
            tpls = get_rows(res_t)
            if not tpls:
                for tpl in seed:
                    header_row = {k: v for k, v in tpl.items() if k != "lines"}
                    ins = (
                        self._client.table(self.BUDGET_TEMPLATES_TABLE)
                        .upsert(header_row, on_conflict="template_code")
                        .execute()
                    )
                    saved_t = get_rows(ins)[0] if get_rows(ins) else None
                    if saved_t and saved_t.get("id") and tpl.get("lines"):
                        line_rows = [
                            {**ln, "template_id": str(saved_t["id"])}
                            for ln in tpl["lines"]
                        ]
                        self._client.table(self.BUDGET_LINES_TABLE).insert(line_rows).execute()
                tpls = get_rows(
                    self._client.table(self.BUDGET_TEMPLATES_TABLE).select(self._BUDGET_TPL_COLS).order("template_code").execute()
                )
            res_l = self._client.table(self.BUDGET_LINES_TABLE).select(self._BUDGET_LINE_COLS).order("sort_order").execute()
            lines_by_tid: dict[str, list[dict[str, Any]]] = {}
            for ln in get_rows(res_l):
                lines_by_tid.setdefault(str(ln["template_id"]), []).append(ln)
            return [{**t, "lines": lines_by_tid.get(str(t["id"]), [])} for t in tpls]
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return seed
            raise

    def upsert_external_icp_cache(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        try:
            res = (
                self._client.table(self.EXTERNAL_ICP_TABLE)
                .upsert(rows, on_conflict="country_code")
                .execute()
            )
            return get_rows(res) or rows
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return rows
            raise

    def list_external_icp_cache(self) -> list[dict[str, Any]]:
        try:
            res = self._client.table(self.EXTERNAL_ICP_TABLE).select(self._EXT_ICP_COLS).order("country_code").execute()
            return get_rows(res)
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return []
            raise

    def upsert_external_numbeo_cache(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        try:
            res = (
                self._client.table(self.EXTERNAL_NUMBEO_TABLE)
                .upsert(rows, on_conflict="country_code,city,product_code")
                .execute()
            )
            return get_rows(res) or rows
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return rows
            raise

    def list_external_numbeo_cache(
        self, *, country_code: str | None = None, city: str | None = None
    ) -> list[dict[str, Any]]:
        try:
            q = self._client.table(self.EXTERNAL_NUMBEO_TABLE).select(self._EXT_NUMBEO_COLS)
            if country_code and country_code.upper() != "ALL":
                q = q.eq("country_code", country_code.upper().strip())
            if city and city.lower() not in ("all", "todas"):
                q = q.eq("city", city.strip())
            return get_rows(q.execute())
        except Exception as exc:
            if self._is_missing_vmico_table(exc):
                return []
            raise
