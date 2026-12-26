"""Repositório Supabase para telemetria proactiva de erros e diagnósticos."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from supabase import Client

from app.infrastructure.supabase.response_helpers import get_rows


class SupabaseErrorTelemetryRepository:
    TABLE = "system_error_events"
    _COLS = "id,created_at,user_id,user_email,user_name,user_role,project_id,module,error_category,severity,http_status,http_method,endpoint,error_code,error_message,error_details,stack_excerpt,root_cause_pt,suggested_fix_pt,client_message_pt,status,resolved_at,resolved_by,resolution_note"

    def __init__(self, client: Client) -> None:
        self._client = client

    def record_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        clean_payload = {
            "user_id": str(payload["user_id"]) if payload.get("user_id") else None,
            "user_email": (str(payload["user_email"])[:200] if payload.get("user_email") else None),
            "user_name": (str(payload["user_name"])[:200] if payload.get("user_name") else None),
            "user_role": (str(payload["user_role"])[:30] if payload.get("user_role") else None),
            "project_id": str(payload["project_id"]) if payload.get("project_id") else None,
            "module": str(payload.get("module") or "system")[:50],
            "error_category": str(payload.get("error_category") or "validation_input")[:60],
            "severity": str(payload.get("severity") or "medium")[:20],
            "http_status": int(payload["http_status"]) if payload.get("http_status") is not None else None,
            "http_method": (str(payload["http_method"])[:12] if payload.get("http_method") else None),
            "endpoint": (str(payload["endpoint"])[:400] if payload.get("endpoint") else None),
            "error_code": (str(payload["error_code"])[:80] if payload.get("error_code") else None),
            "error_message": str(payload.get("error_message") or "Erro")[:2000],
            "error_details": payload.get("error_details") or {},
            "stack_excerpt": (str(payload["stack_excerpt"])[:3000] if payload.get("stack_excerpt") else None),
            "root_cause_pt": str(payload.get("root_cause_pt") or "")[:2000],
            "suggested_fix_pt": str(payload.get("suggested_fix_pt") or "")[:2000],
            "client_message_pt": str(payload.get("client_message_pt") or "")[:2000],
            "status": "open",
        }
        res = self._client.table(self.TABLE).insert(clean_payload).execute()
        rows = get_rows(res)
        return rows[0] if rows else clean_payload

    def list_events(
        self,
        *,
        status: str | None = None,
        module: str | None = None,
        severity: str | None = None,
        search: str | None = None,
        limit: int = 60,
        offset: int = 0,
    ) -> dict[str, Any]:
        q = self._client.table(self.TABLE).select(self._COLS, count="exact").order("created_at", desc=True)
        if status and status != "all":
            q = q.eq("status", status)
        if module and module != "all":
            q = q.eq("module", module)
        if severity and severity != "all":
            q = q.eq("severity", severity)
        res = q.range(offset, offset + limit - 1).execute()
        rows = get_rows(res)

        if search and search.strip():
            s = search.strip().lower()
            rows = [
                r
                for r in rows
                if s in str(r.get("user_email") or "").lower()
                or s in str(r.get("user_name") or "").lower()
                or s in str(r.get("error_message") or "").lower()
                or s in str(r.get("endpoint") or "").lower()
                or s in str(r.get("root_cause_pt") or "").lower()
            ]

        total = res.count if (getattr(res, "count", None) is not None and not (search and search.strip())) else len(rows)

        # Estatísticas agregadas sobre eventos recentes
        stats_res = (
            self._client.table(self.TABLE)
            .select("status, severity, module, created_at")
            .order("created_at", desc=True)
            .limit(500)
            .execute()
        )
        all_recent = get_rows(stats_res)
        today_prefix = datetime.now(timezone.utc).date().isoformat()
        open_count = sum(1 for r in all_recent if r.get("status") == "open")
        critical_high_open = sum(
            1 for r in all_recent if r.get("status") == "open" and r.get("severity") in ("critical", "high")
        )
        reports_open = sum(
            1 for r in all_recent if r.get("status") == "open" and r.get("module") == "reports"
        )
        today_count = sum(
            1 for r in all_recent if str(r.get("created_at") or "").startswith(today_prefix)
        )
        by_module: dict[str, int] = {}
        for r in all_recent:
            if r.get("status") == "open":
                m = str(r.get("module") or "system")
                by_module[m] = by_module.get(m, 0) + 1

        return {
            "items": rows,
            "total": total,
            "summary": {
                "open_count": open_count,
                "critical_high_open": critical_high_open,
                "reports_open": reports_open,
                "today_count": today_count,
                "open_by_module": by_module,
            },
        }

    def update_status(
        self,
        error_id: UUID,
        *,
        status: str,
        resolved_by: UUID,
        resolution_note: str | None = None,
    ) -> dict[str, Any] | None:
        if status not in ("open", "resolved", "ignored"):
            raise ValueError("Estado inválido")
        payload: dict[str, Any] = {
            "status": status,
            "resolution_note": (resolution_note or "").strip()[:1000] or None,
        }
        if status in ("resolved", "ignored"):
            payload["resolved_at"] = datetime.now(timezone.utc).isoformat()
            payload["resolved_by"] = str(resolved_by)
        else:
            payload["resolved_at"] = None
            payload["resolved_by"] = None

        res = self._client.table(self.TABLE).update(payload).eq("id", str(error_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None
