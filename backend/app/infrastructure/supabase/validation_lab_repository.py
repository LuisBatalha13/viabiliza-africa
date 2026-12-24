"""Repositório Supabase para ViabilizA+ Validation Lab (`validation_runs` & `validation_details`)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from supabase import Client

from app.infrastructure.supabase.response_helpers import get_rows


class SupabaseValidationLabRepository:
    RUNS_TABLE = "validation_runs"
    DETAILS_TABLE = "validation_details"
    _RUNS_COLS = "certification_status,company_name,created_at,external_result,grade_label,input_snapshot,model_types,overall_accuracy,owner_id,reference_engine,reference_result,source_id,source_type,validation_date,validation_id,viabiliza_result"
    _DETAILS_COLS = "accuracy_pct,external_value,id,metric_name,model_type,passed,reference_value,tolerance_pct,validation_id,variance_pct,viabiliza_value"

    def __init__(self, client: Client) -> None:
        self._client = client

    def save_run(self, run_row: dict[str, Any], details: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {
            "owner_id": str(run_row["owner_id"]),
            "company_name": str(run_row["company_name"])[:200],
            "source_type": str(run_row.get("source_type") or "manual")[:40],
            "source_id": str(run_row["source_id"]) if run_row.get("source_id") else None,
            "model_types": run_row.get("model_types") or ["DCF", "MULTIPLES", "FORECAST", "IPO", "ESG"],
            "reference_engine": str(run_row.get("reference_engine") or "clean_room_python")[:50],
            "input_snapshot": run_row.get("input_snapshot") or {},
            "viabiliza_result": run_row.get("viabiliza_result") or {},
            "reference_result": run_row.get("reference_result") or {},
            "external_result": run_row.get("external_result"),
            "overall_accuracy": float(run_row.get("overall_accuracy") or 0.0),
            "certification_status": str(run_row.get("certification_status") or "PASSED")[:30],
            "grade_label": str(run_row.get("grade_label") or "Excelente")[:40],
        }
        res = self._client.table(self.RUNS_TABLE).insert(payload).execute()
        saved = dict(get_rows(res)[0] if get_rows(res) else payload)
        vid = str(saved["validation_id"])

        detail_payloads = [
            {
                "validation_id": vid,
                "model_type": d["model_type"],
                "metric_name": d["metric_name"],
                "viabiliza_value": float(d["viabiliza_value"]),
                "reference_value": float(d["reference_value"]),
                "external_value": float(d["external_value"]) if d.get("external_value") is not None else None,
                "variance_pct": float(d["variance_pct"]),
                "tolerance_pct": float(d["tolerance_pct"]),
                "accuracy_pct": float(d["accuracy_pct"]),
                "passed": bool(d["passed"]),
            }
            for d in details
        ]
        if detail_payloads:
            self._client.table(self.DETAILS_TABLE).insert(detail_payloads).execute()
        saved["details"] = detail_payloads
        return saved

    def list_runs(self, *, owner_id: UUID, limit: int = 30) -> list[dict[str, Any]]:
        res = (
            self._client.table(self.RUNS_TABLE)
            .select(self._RUNS_COLS)
            .eq("owner_id", str(owner_id))
            .order("validation_date", desc=True)
            .limit(limit)
            .execute()
        )
        return get_rows(res)

    def get_run(self, validation_id: UUID) -> dict[str, Any] | None:
        res = (
            self._client.table(self.RUNS_TABLE)
            .select(self._RUNS_COLS)
            .eq("validation_id", str(validation_id))
            .limit(1)
            .execute()
        )
        rows = get_rows(res)
        if not rows:
            return None
        run = dict(rows[0])
        det_res = (
            self._client.table(self.DETAILS_TABLE)
            .select(self._DETAILS_COLS)
            .eq("validation_id", str(validation_id))
            .execute()
        )
        run["details"] = get_rows(det_res)
        return run

    def update_with_external_csv(
        self,
        validation_id: UUID,
        *,
        external_result: dict[str, Any],
        overall_accuracy: float,
        certification_status: str,
        grade_label: str,
        details: list[dict[str, Any]],
        input_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        update_payload: dict[str, Any] = {
            "reference_engine": "external_csv",
            "external_result": external_result,
            "overall_accuracy": float(overall_accuracy),
            "certification_status": certification_status,
            "grade_label": grade_label,
        }
        if input_snapshot is not None:
            update_payload["input_snapshot"] = input_snapshot
        self._client.table(self.RUNS_TABLE).update(update_payload).eq("validation_id", str(validation_id)).execute()

        self._client.table(self.DETAILS_TABLE).delete().eq("validation_id", str(validation_id)).execute()
        detail_payloads = [
            {
                "validation_id": str(validation_id),
                "model_type": d["model_type"],
                "metric_name": d["metric_name"],
                "viabiliza_value": float(d["viabiliza_value"]),
                "reference_value": float(d["reference_value"]),
                "external_value": float(d["external_value"]) if d.get("external_value") is not None else None,
                "variance_pct": float(d["variance_pct"]),
                "tolerance_pct": float(d["tolerance_pct"]),
                "accuracy_pct": float(d["accuracy_pct"]),
                "passed": bool(d["passed"]),
            }
            for d in details
        ]
        if detail_payloads:
            self._client.table(self.DETAILS_TABLE).insert(detail_payloads).execute()
        return self.get_run(validation_id)
