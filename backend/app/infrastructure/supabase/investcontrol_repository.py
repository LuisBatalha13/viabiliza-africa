"""Repositório Supabase do módulo ViabilizA+ InvestControl 360 (PIPM)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from supabase import Client

from app.domain.entities.investcontrol import (
    ExecutionBaseline,
    ExecutionChangeRequest,
    ExecutionCovenantRule,
    ExecutionProgressLog,
)
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.investcontrol_repository import IInvestControlRepository
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _dec(value, default: str = "0") -> Decimal:
    return Decimal(str(value if value is not None else default))


def _map_baseline(row: dict) -> ExecutionBaseline:
    return ExecutionBaseline(
        id=UUID(row["id"]),
        project_id=UUID(row["project_id"]),
        version=int(row.get("version") or 1),
        is_active=bool(row.get("is_active", True)),
        approval_source=str(row.get("approval_source") or "project_approval"),
        approved_by=UUID(row["approved_by"]) if row.get("approved_by") else None,
        approved_at=_parse_dt(row["approved_at"]),
        currency=str(row.get("currency") or "AOA"),
        baseline_capex_total=_dec(row.get("baseline_capex_total")),
        baseline_opex_annual=_dec(row.get("baseline_opex_annual")),
        baseline_revenue_y1=_dec(row.get("baseline_revenue_y1")),
        target_npv=_dec(row.get("target_npv")),
        target_irr_pct=_dec(row.get("target_irr_pct")),
        target_payback_years=_dec(row.get("target_payback_years")),
        target_dscr=_dec(row.get("target_dscr")),
        capex_items_json=list(row.get("capex_items_json") or []),
        opex_items_json=list(row.get("opex_items_json") or []),
        revenue_items_json=list(row.get("revenue_items_json") or []),
        wbs_tasks_json=list(row.get("wbs_tasks_json") or []),
        cashflow_forecast_json=dict(row.get("cashflow_forecast_json") or {}),
        baseline_hash=str(row.get("baseline_hash") or ""),
        notes=row.get("notes"),
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


def _map_log(row: dict) -> ExecutionProgressLog:
    return ExecutionProgressLog(
        id=UUID(row["id"]),
        project_id=UUID(row["project_id"]),
        baseline_id=UUID(row["baseline_id"]),
        task_id=UUID(row["task_id"]) if row.get("task_id") else None,
        wbs_code=str(row["wbs_code"]),
        cost_code=row.get("cost_code"),
        cost_group=str(row.get("cost_group") or "CAPEX"),
        period_label=str(row["period_label"]),
        physical_pct=_dec(row.get("physical_pct")),
        planned_value=_dec(row.get("planned_value")),
        earned_value=_dec(row.get("earned_value")),
        committed_amount=_dec(row.get("committed_amount")),
        actual_cost=_dec(row.get("actual_cost")),
        revenue_actual=_dec(row.get("revenue_actual")),
        evidence_ref=row.get("evidence_ref"),
        notes=row.get("notes"),
        logged_by=UUID(row["logged_by"]) if row.get("logged_by") else None,
        logged_at=_parse_dt(row["logged_at"]),
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


def _map_change(row: dict) -> ExecutionChangeRequest:
    return ExecutionChangeRequest(
        id=UUID(row["id"]),
        project_id=UUID(row["project_id"]),
        baseline_id=UUID(row["baseline_id"]),
        request_type=str(row["request_type"]),
        title=str(row["title"]),
        justification=row.get("justification"),
        wbs_code=row.get("wbs_code"),
        cost_code=row.get("cost_code"),
        delta_capex=_dec(row.get("delta_capex")),
        delta_opex_annual=_dec(row.get("delta_opex_annual")),
        delta_days=int(row.get("delta_days") or 0),
        simulated_npv=_dec(row["simulated_npv"]) if row.get("simulated_npv") is not None else None,
        simulated_irr_pct=_dec(row["simulated_irr_pct"]) if row.get("simulated_irr_pct") is not None else None,
        simulated_dscr=_dec(row["simulated_dscr"]) if row.get("simulated_dscr") is not None else None,
        status=str(row.get("status") or "pending"),
        requested_by=UUID(row["requested_by"]) if row.get("requested_by") else None,
        decided_by=UUID(row["decided_by"]) if row.get("decided_by") else None,
        decided_at=_parse_dt(row["decided_at"]) if row.get("decided_at") else None,
        decision_notes=row.get("decision_notes"),
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


def _map_covenant(row: dict) -> ExecutionCovenantRule:
    return ExecutionCovenantRule(
        id=UUID(row["id"]),
        project_id=UUID(row["project_id"]),
        code=str(row["code"]),
        title=str(row["title"]),
        metric_key=str(row["metric_key"]),
        operator=str(row.get("operator") or "gte"),
        threshold_value=_dec(row["threshold_value"]),
        blocks_disbursement=bool(row.get("blocks_disbursement", True)),
        status=str(row.get("status") or "compliant"),
        last_evaluated_value=(
            _dec(row["last_evaluated_value"]) if row.get("last_evaluated_value") is not None else None
        ),
        last_evaluated_at=_parse_dt(row["last_evaluated_at"]) if row.get("last_evaluated_at") else None,
        created_at=_parse_dt(row["created_at"]),
        updated_at=_parse_dt(row["updated_at"]),
    )


class SupabaseInvestControlRepository(IInvestControlRepository):
    BASE_TABLE = "project_execution_baseline"
    LOG_TABLE = "execution_progress_log"
    CHANGE_TABLE = "execution_change_request"
    COV_TABLE = "execution_covenant_rule"
    _BASE_COLS = "id,project_id,version,is_active,approval_source,approved_by,approved_at,currency,baseline_capex_total,baseline_opex_annual,baseline_revenue_y1,target_npv,target_irr_pct,target_payback_years,target_dscr,capex_items_json,opex_items_json,revenue_items_json,wbs_tasks_json,cashflow_forecast_json,baseline_hash,notes,created_at,updated_at"
    _LOG_COLS = "id,project_id,baseline_id,task_id,wbs_code,cost_code,cost_group,period_label,physical_pct,planned_value,earned_value,committed_amount,actual_cost,revenue_actual,evidence_ref,notes,logged_by,logged_at,created_at,updated_at"
    _CHANGE_COLS = "id,project_id,baseline_id,request_type,title,justification,wbs_code,cost_code,delta_capex,delta_opex_annual,delta_days,simulated_npv,simulated_irr_pct,simulated_dscr,status,requested_by,decided_by,decided_at,decision_notes,created_at,updated_at"
    _COV_COLS = "id,project_id,code,title,metric_key,operator,threshold_value,blocks_disbursement,status,last_evaluated_value,last_evaluated_at,created_at,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    def get_active_baseline(self, project_id: UUID) -> ExecutionBaseline | None:
        res = (
            self._client.table(self.BASE_TABLE)
            .select(self._BASE_COLS)
            .eq("project_id", str(project_id))
            .eq("is_active", True)
            .order("version", desc=True)
            .limit(1)
            .execute()
        )
        rows = get_rows(res)
        return _map_baseline(rows[0]) if rows else None

    def list_baselines(self, project_id: UUID) -> list[ExecutionBaseline]:
        res = (
            self._client.table(self.BASE_TABLE)
            .select(self._BASE_COLS)
            .eq("project_id", str(project_id))
            .order("version", desc=True)
            .execute()
        )
        return [_map_baseline(r) for r in get_rows(res)]

    def create_baseline(
        self,
        *,
        project_id: UUID,
        approval_source: str,
        approved_by: UUID | None,
        currency: str,
        baseline_capex_total: Decimal,
        baseline_opex_annual: Decimal,
        baseline_revenue_y1: Decimal,
        target_npv: Decimal,
        target_irr_pct: Decimal,
        target_payback_years: Decimal,
        target_dscr: Decimal,
        capex_items_json: list[dict],
        opex_items_json: list[dict],
        revenue_items_json: list[dict],
        wbs_tasks_json: list[dict],
        cashflow_forecast_json: dict,
        baseline_hash: str,
        notes: str | None = None,
    ) -> ExecutionBaseline:
        existing = self.list_baselines(project_id)
        next_ver = (max(b.version for b in existing) + 1) if existing else 1
        self._client.table(self.BASE_TABLE).update({"is_active": False}).eq(
            "project_id", str(project_id)
        ).execute()

        payload = {
            "project_id": str(project_id),
            "version": next_ver,
            "is_active": True,
            "approval_source": approval_source,
            "approved_by": str(approved_by) if approved_by else None,
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "currency": currency,
            "baseline_capex_total": str(baseline_capex_total),
            "baseline_opex_annual": str(baseline_opex_annual),
            "baseline_revenue_y1": str(baseline_revenue_y1),
            "target_npv": str(target_npv),
            "target_irr_pct": str(target_irr_pct),
            "target_payback_years": str(target_payback_years),
            "target_dscr": str(target_dscr),
            "capex_items_json": capex_items_json,
            "opex_items_json": opex_items_json,
            "revenue_items_json": revenue_items_json,
            "wbs_tasks_json": wbs_tasks_json,
            "cashflow_forecast_json": cashflow_forecast_json,
            "baseline_hash": baseline_hash,
            "notes": notes,
        }
        res = self._client.table(self.BASE_TABLE).insert(payload).execute()
        row = get_single_row(res)
        if row is None:
            raise EntityNotFoundError("ExecutionBaseline", str(project_id))
        return _map_baseline(row)

    def list_progress_logs(self, project_id: UUID, *, limit: int = 200) -> list[ExecutionProgressLog]:
        res = (
            self._client.table(self.LOG_TABLE)
            .select(self._LOG_COLS)
            .eq("project_id", str(project_id))
            .order("logged_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [_map_log(r) for r in get_rows(res)]

    def create_progress_log(
        self,
        *,
        project_id: UUID,
        baseline_id: UUID,
        task_id: UUID | None,
        wbs_code: str,
        cost_code: str | None,
        cost_group: str,
        period_label: str,
        physical_pct: Decimal,
        planned_value: Decimal,
        earned_value: Decimal,
        committed_amount: Decimal,
        actual_cost: Decimal,
        revenue_actual: Decimal,
        evidence_ref: str | None,
        notes: str | None,
        logged_by: UUID | None,
    ) -> ExecutionProgressLog:
        payload = {
            "project_id": str(project_id),
            "baseline_id": str(baseline_id),
            "task_id": str(task_id) if task_id else None,
            "wbs_code": wbs_code,
            "cost_code": cost_code,
            "cost_group": cost_group,
            "period_label": period_label,
            "physical_pct": str(physical_pct),
            "planned_value": str(planned_value),
            "earned_value": str(earned_value),
            "committed_amount": str(committed_amount),
            "actual_cost": str(actual_cost),
            "revenue_actual": str(revenue_actual),
            "evidence_ref": evidence_ref,
            "notes": notes,
            "logged_by": str(logged_by) if logged_by else None,
        }
        res = self._client.table(self.LOG_TABLE).insert(payload).execute()
        row = get_single_row(res)
        if row is None:
            raise EntityNotFoundError("ExecutionProgressLog", str(project_id))
        return _map_log(row)

    def list_change_requests(self, project_id: UUID) -> list[ExecutionChangeRequest]:
        res = (
            self._client.table(self.CHANGE_TABLE)
            .select(self._CHANGE_COLS)
            .eq("project_id", str(project_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [_map_change(r) for r in get_rows(res)]

    def get_change_request(self, change_id: UUID) -> ExecutionChangeRequest | None:
        res = (
            self._client.table(self.CHANGE_TABLE)
            .select(self._CHANGE_COLS)
            .eq("id", str(change_id))
            .limit(1)
            .execute()
        )
        rows = get_rows(res)
        return _map_change(rows[0]) if rows else None

    def create_change_request(
        self,
        *,
        project_id: UUID,
        baseline_id: UUID,
        request_type: str,
        title: str,
        justification: str | None,
        wbs_code: str | None,
        cost_code: str | None,
        delta_capex: Decimal,
        delta_opex_annual: Decimal,
        delta_days: int,
        simulated_npv: Decimal | None,
        simulated_irr_pct: Decimal | None,
        simulated_dscr: Decimal | None,
        requested_by: UUID | None,
    ) -> ExecutionChangeRequest:
        payload = {
            "project_id": str(project_id),
            "baseline_id": str(baseline_id),
            "request_type": request_type,
            "title": title,
            "justification": justification,
            "wbs_code": wbs_code,
            "cost_code": cost_code,
            "delta_capex": str(delta_capex),
            "delta_opex_annual": str(delta_opex_annual),
            "delta_days": int(delta_days),
            "simulated_npv": str(simulated_npv) if simulated_npv is not None else None,
            "simulated_irr_pct": str(simulated_irr_pct) if simulated_irr_pct is not None else None,
            "simulated_dscr": str(simulated_dscr) if simulated_dscr is not None else None,
            "status": "pending",
            "requested_by": str(requested_by) if requested_by else None,
        }
        res = self._client.table(self.CHANGE_TABLE).insert(payload).execute()
        row = get_single_row(res)
        if row is None:
            raise EntityNotFoundError("ExecutionChangeRequest", str(project_id))
        return _map_change(row)

    def decide_change_request(
        self,
        change_id: UUID,
        *,
        status: str,
        decided_by: UUID,
        decision_notes: str | None = None,
    ) -> ExecutionChangeRequest:
        res = (
            self._client.table(self.CHANGE_TABLE)
            .update(
                {
                    "status": status,
                    "decided_by": str(decided_by),
                    "decided_at": datetime.now(timezone.utc).isoformat(),
                    "decision_notes": decision_notes,
                }
            )
            .eq("id", str(change_id))
            .execute()
        )
        rows = get_rows(res)
        if not rows:
            raise EntityNotFoundError("ExecutionChangeRequest", str(change_id))
        return _map_change(rows[0])

    def list_covenants(self, project_id: UUID) -> list[ExecutionCovenantRule]:
        res = (
            self._client.table(self.COV_TABLE)
            .select(self._COV_COLS)
            .eq("project_id", str(project_id))
            .order("code")
            .execute()
        )
        return [_map_covenant(r) for r in get_rows(res)]

    def upsert_default_covenants(
        self,
        project_id: UUID,
        rules: list[dict],
    ) -> list[ExecutionCovenantRule]:
        existing = {c.code for c in self.list_covenants(project_id)}
        to_insert = []
        for r in rules:
            if r["code"] in existing:
                continue
            to_insert.append(
                {
                    "project_id": str(project_id),
                    "code": r["code"],
                    "title": r["title"],
                    "metric_key": r["metric_key"],
                    "operator": r.get("operator", "gte"),
                    "threshold_value": str(r["threshold_value"]),
                    "blocks_disbursement": bool(r.get("blocks_disbursement", True)),
                    "status": "compliant",
                }
            )
        if to_insert:
            self._client.table(self.COV_TABLE).insert(to_insert).execute()
        return self.list_covenants(project_id)

    def update_covenant_status(
        self,
        covenant_id: UUID,
        *,
        status: str,
        last_evaluated_value: Decimal | None,
    ) -> ExecutionCovenantRule:
        res = (
            self._client.table(self.COV_TABLE)
            .update(
                {
                    "status": status,
                    "last_evaluated_value": str(last_evaluated_value) if last_evaluated_value is not None else None,
                    "last_evaluated_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            .eq("id", str(covenant_id))
            .execute()
        )
        rows = get_rows(res)
        if not rows:
            raise EntityNotFoundError("ExecutionCovenantRule", str(covenant_id))
        return _map_covenant(rows[0])

    def list_projects_with_active_baseline(self) -> list[ExecutionBaseline]:
        res = (
            self._client.table(self.BASE_TABLE)
            .select(self._BASE_COLS)
            .eq("is_active", True)
            .order("approved_at", desc=True)
            .execute()
        )
        return [_map_baseline(r) for r in get_rows(res)]
