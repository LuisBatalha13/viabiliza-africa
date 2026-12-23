"""Repositório Supabase para o Hub Universal ERP/CRM (migração 075).

Persiste:
- Consentimentos opt-in por empresa (`erp_company_consents`)
- Auditoria imutável de sincronizações e webhooks (`erp_sync_runs`)
- Benchmarks agregados de RH com k-anonimato >= 5 (`cost_payroll_benchmarks`)
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any
from uuid import UUID

from supabase import Client

from app.infrastructure.erp.connectors.contabiliza_connector import MIN_K_ANONYMITY
from app.infrastructure.supabase.response_helpers import get_rows

logger = logging.getLogger(__name__)


class SupabaseErpHubRepository:
    CONNECTIONS_TABLE = "erp_connections"
    CONSENTS_TABLE = "erp_company_consents"
    SYNC_RUNS_TABLE = "erp_sync_runs"
    PAYROLL_TABLE = "cost_payroll_benchmarks"

    def __init__(self, client: Client) -> None:
        self._client = client

    def record_sync_run(
        self,
        *,
        provider_code: str = "contabiliza",
        pack_type: str,
        status: str,
        external_company_id: str | None = None,
        connection_id: UUID | str | None = None,
        event_name: str | None = None,
        records_ingested: int = 0,
        records_quarantined: int = 0,
        quality_class: str = "D3",
        dataset_version: str = "v1",
        payload_sha256: str | None = None,
        error_summary: str | None = None,
    ) -> dict[str, Any] | None:
        payload: dict[str, Any] = {
            "provider_code": str(provider_code or "contabiliza").strip().lower(),
            "pack_type": str(pack_type).strip().lower(),
            "status": str(status).strip().lower(),
            "external_company_id": (external_company_id or None),
            "connection_id": str(connection_id) if connection_id else None,
            "event_name": event_name,
            "records_ingested": max(0, int(records_ingested)),
            "records_quarantined": max(0, int(records_quarantined)),
            "quality_class": str(quality_class or "D3")[:4],
            "dataset_version": str(dataset_version or "v1")[:40],
            "payload_sha256": payload_sha256[:64] if payload_sha256 else None,
            "error_summary": str(error_summary)[:500] if error_summary else None,
        }
        try:
            res = self._client.table(self.SYNC_RUNS_TABLE).insert(payload).execute()
            rows = get_rows(res)
            return dict(rows[0]) if rows else payload
        except Exception as exc:
            logger.debug("Falha ao persistir erp_sync_runs: %s", exc)
            return None

    def list_sync_runs(
        self,
        *,
        provider_code: str | None = "contabiliza",
        external_company_id: str | None = None,
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        try:
            q = (
                self._client.table(self.SYNC_RUNS_TABLE)
                .select(
                    "id, provider_code, external_company_id, pack_type, event_name, "
                    "status, records_ingested, records_quarantined, quality_class, "
                    "dataset_version, payload_sha256, error_summary, created_at"
                )
                .order("created_at", desc=True)
                .limit(safe_limit)
            )
            if provider_code:
                q = q.eq("provider_code", provider_code.strip().lower())
            if external_company_id:
                q = q.eq("external_company_id", external_company_id.strip())
            return get_rows(q.execute())
        except Exception as exc:
            logger.debug("Falha ao listar erp_sync_runs: %s", exc)
            return []

    def list_company_consents(
        self,
        *,
        connection_id: UUID | str | None = None,
        only_enabled: bool = False,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 200))
        try:
            q = (
                self._client.table(self.CONSENTS_TABLE)
                .select(
                    "id, connection_id, external_company_id, company_name, country_code, "
                    "currency, viabiliza_enabled, allow_valuation_sync, allow_price_benchmark, "
                    "allow_hr_benchmark, linked_project_id, consent_granted_at, consent_revoked_at, "
                    "last_synced_at, updated_at"
                )
                .order("updated_at", desc=True)
                .limit(safe_limit)
            )
            if connection_id:
                q = q.eq("connection_id", str(connection_id))
            if only_enabled:
                q = q.eq("viabiliza_enabled", True)
            return get_rows(q.execute())
        except Exception as exc:
            logger.debug("Falha ao listar erp_company_consents: %s", exc)
            return []

    def save_payroll_benchmark(
        self,
        *,
        country_code: str = "AO",
        province: str = "Luanda",
        sector: str = "geral",
        period_ym: str,
        currency: str = "AOA",
        active_employees_count: int,
        avg_gross_salary: float | None = None,
        avg_inss_employer_pct: float | None = None,
        avg_inss_employee_pct: float | None = None,
        avg_total_personnel_cost: float | None = None,
        source_id: str = "CONTABILIZA_ERP",
        external_ref_hash: str | None = None,
    ) -> dict[str, Any] | None:
        """Persiste benchmark agregado de RH impondo k >= 5 (zero PII, Lei 22/11 APD)."""
        count = max(0, int(active_employees_count or 0))
        k_passed = count >= MIN_K_ANONYMITY
        now_iso = datetime.now(timezone.utc).isoformat()
        payload: dict[str, Any] = {
            "source_id": str(source_id or "CONTABILIZA_ERP")[:64],
            "country_code": str(country_code or "AO").upper()[:8],
            "province": str(province or "Luanda")[:80],
            "sector": str(sector or "geral")[:80],
            "period_ym": str(period_ym or now_iso[:7])[:7],
            "currency": str(currency or "AOA").upper()[:8],
            "active_employees_count": count,
            "k_anonymity_passed": k_passed,
            "avg_gross_salary": round(float(avg_gross_salary), 2) if (k_passed and avg_gross_salary is not None) else None,
            "avg_inss_employer_pct": round(float(avg_inss_employer_pct), 4) if (k_passed and avg_inss_employer_pct is not None) else None,
            "avg_inss_employee_pct": round(float(avg_inss_employee_pct), 4) if (k_passed and avg_inss_employee_pct is not None) else None,
            "avg_total_personnel_cost": round(float(avg_total_personnel_cost), 2) if (k_passed and avg_total_personnel_cost is not None) else None,
            "quality_class": "D6",
            "validation_status": "pending" if k_passed else "quarantined",
            "external_ref_hash": external_ref_hash[:64] if external_ref_hash else None,
        }
        try:
            res = self._client.table(self.PAYROLL_TABLE).insert(payload).execute()
            rows = get_rows(res)
            return dict(rows[0]) if rows else payload
        except Exception as exc:
            logger.debug("Falha ao persistir cost_payroll_benchmarks: %s", exc)
            return None

    def list_payroll_benchmarks(
        self,
        *,
        country_code: str | None = None,
        only_k_safe: bool = True,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        try:
            q = (
                self._client.table(self.PAYROLL_TABLE)
                .select(
                    "id, source_id, country_code, province, sector, period_ym, currency, "
                    "active_employees_count, k_anonymity_passed, avg_gross_salary, "
                    "avg_inss_employer_pct, avg_inss_employee_pct, avg_total_personnel_cost, "
                    "quality_class, validation_status, created_at"
                )
                .order("created_at", desc=True)
                .limit(safe_limit)
            )
            if country_code and country_code.upper() != "ALL":
                q = q.eq("country_code", country_code.upper().strip())
            if only_k_safe:
                q = q.eq("k_anonymity_passed", True)
            return get_rows(q.execute())
        except Exception as exc:
            logger.debug("Falha ao listar cost_payroll_benchmarks: %s", exc)
            return []

    def count_webhook_runs(self, *, provider_code: str = "contabiliza") -> int:
        try:
            res = (
                self._client.table(self.SYNC_RUNS_TABLE)
                .select("id", count="exact")
                .eq("provider_code", provider_code.strip().lower())
                .eq("pack_type", "webhook")
                .execute()
            )
            return int(getattr(res, "count", None) or len(get_rows(res)))
        except Exception as exc:
            logger.debug("Falha ao contar webhooks em erp_sync_runs: %s", exc)
            return 0

    def list_quarantined_sync_runs(self, *, limit: int = 30) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        try:
            res = (
                self._client.table(self.SYNC_RUNS_TABLE)
                .select(
                    "id, provider_code, external_company_id, pack_type, status, "
                    "records_quarantined, quality_class, payload_sha256, error_summary, created_at"
                )
                .eq("status", "quarantined")
                .order("created_at", desc=True)
                .limit(safe_limit)
                .execute()
            )
            return get_rows(res)
        except Exception as exc:
            logger.debug("Falha ao listar sync_runs em quarentena: %s", exc)
            return []

    def list_quarantined_prices(self, *, limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 100))
        try:
            res = (
                self._client.table("cost_market_prices")
                .select(
                    "id, product_code, product_name, country_code, province, "
                    "supplier_name, price, currency, unit, source_type, verified, collected_at"
                )
                .eq("verified", False)
                .order("collected_at", desc=True)
                .limit(safe_limit)
                .execute()
            )
            return get_rows(res)
        except Exception as exc:
            logger.debug("Falha ao listar preços em quarentena: %s", exc)
            return []

    def review_quarantined_price(self, price_id: UUID, *, decision: str) -> dict[str, Any] | None:
        act = decision.strip().lower()
        if act not in ("approve", "reject"):
            raise ValueError("Decisão inválida. Use 'approve' ou 'reject'.")
        if act == "approve":
            res = (
                self._client.table("cost_market_prices")
                .update({"verified": True})
                .eq("id", str(price_id))
                .execute()
            )
            rows = get_rows(res)
            return {"id": str(price_id), "decision": "approved", "verified": True, "updated": len(rows) > 0}
        res = (
            self._client.table("cost_market_prices")
            .delete()
            .eq("id", str(price_id))
            .eq("verified", False)
            .execute()
        )
        rows = get_rows(res)
        return {"id": str(price_id), "decision": "rejected", "deleted": len(rows) > 0}
