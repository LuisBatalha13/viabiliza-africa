"""Repositório Supabase do Command Center Administrativo:
Delegações RBAC por Direcção & País, Agenda/Gantt Institucional, Finanças Internas & RH Multi-País.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from supabase import Client

from app.application.services.fx_service import convert_amount, normalize_currency
from app.domain.catalog.admin_command_catalog import (
    ACCESS_LEVEL_RANK,
    AGENDA_CONFIRMATION_STATUSES,
    ANGOLA_2027_AGENDA_EVENTS,
    PARTNER_PRIORITY_TIERS,
    PRIORITY_ANGOLA_INSTITUTIONS,
    VALID_DEPARTMENT_IDS,
    VALID_FINANCE_CATEGORIES,
    VALID_FINANCE_STATUSES,
    VALID_HR_CONTRACT_TYPES,
    VALID_HR_STATUSES,
)
from app.infrastructure.supabase.response_helpers import get_rows


def _is_missing_cc_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(
        tok in msg
        for tok in (
            "institutional_agenda_events",
            "admin_staff_assignments",
            "internal_finance_entries",
            "internal_hr_staff",
            "42p01",
            "pgrst205",
            "does not exist",
        )
    )


def _to_usd(amount: float, currency: str) -> float:
    ccy = normalize_currency(currency)
    if ccy == "USD":
        return round(float(amount), 2)
    try:
        return round(float(convert_amount(float(amount), ccy, "USD")), 2)
    except Exception:
        return round(float(amount), 2)


def _norm_country(country: str | None, default: str = "AO") -> str:
    cc = (country or default).strip().upper()
    return cc[:10] if cc else default


class SupabaseCommandCenterRepository:
    """Persistência unificada para Agenda/Gantt, Delegações por Direcção, Finanças Internas e RH."""

    AGENDA_TABLE = "institutional_agenda_events"
    ASSIGNMENTS_TABLE = "admin_staff_assignments"
    FINANCE_TABLE = "internal_finance_entries"
    HR_TABLE = "internal_hr_staff"
    _AGENDA_COLS = "id,partnership_id,country,department,institution_acronym,institution_name,title,objective,period_label,start_date,end_date,meeting_datetime,location_or_link,confirmation_status,confirmed_by,confirmed_by_name,confirmed_at,confirmation_note,is_opening_priority,priority_tier,alert_days_before,last_alert_sent_at,import_batch_id,created_by,created_at,updated_at"
    _ASSIGN_COLS = "id,user_id,department,country_scope,access_level,job_title,is_active,notes,assigned_by,created_at,updated_at"
    _FIN_COLS = "id,country,entry_type,category,vendor_name,description,cost_center,amount,currency,amount_usd,due_date,paid_date,status,payment_reference,receipt_b64,receipt_mime,approved_by,created_by,notes,created_at,updated_at"
    _HR_COLS = "id,country,full_name,email,phone,department,role_title,contract_type,monthly_salary,currency,salary_usd,start_date,status,user_id,notes,created_by,created_at,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # 1. DELEGAÇÕES ADMINISTRATIVAS (DIRECÇÕES & ESCOPO POR PAÍS)
    # ------------------------------------------------------------------
    def list_assignments(self, *, user_id: UUID | str | None = None, department: str | None = None) -> dict[str, Any]:
        try:
            q = self._client.table(self.ASSIGNMENTS_TABLE).select(self._ASSIGN_COLS).order("created_at", desc=True)
            if user_id:
                q = q.eq("user_id", str(user_id))
            if department and department in VALID_DEPARTMENT_IDS:
                q = q.eq("department", department)
            rows = get_rows(q.execute())
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def list_for_user(self, user_id: UUID | str) -> list[dict[str, Any]]:
        try:
            res = (
                self._client.table(self.ASSIGNMENTS_TABLE)
                .select(self._ASSIGN_COLS)
                .eq("user_id", str(user_id))
                .eq("is_active", True)
                .execute()
            )
            return get_rows(res)
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return []
            raise

    def upsert_assignment(self, payload: dict[str, Any], *, assigned_by: UUID | str | None = None) -> dict[str, Any]:
        dept = str(payload.get("department") or "").strip().lower()
        if dept not in VALID_DEPARTMENT_IDS:
            raise ValueError(f"Direcção inválida: {dept}")
        lvl = str(payload.get("access_level") or "operator").strip().lower()
        if lvl not in ACCESS_LEVEL_RANK:
            raise ValueError(f"Nível de acesso inválido: {lvl}")
        raw_countries = payload.get("country_scope") or ["ALL"]
        if isinstance(raw_countries, str):
            raw_countries = [c.strip().upper() for c in raw_countries.split(",") if c.strip()]
        countries = sorted({str(c).strip().upper()[:10] for c in raw_countries if str(c).strip()}) or ["ALL"]
        if "ALL" in countries:
            countries = ["ALL"]

        row = {
            "user_id": str(payload["user_id"]),
            "department": dept,
            "country_scope": countries,
            "access_level": lvl,
            "job_title": (str(payload["job_title"]).strip()[:160] if payload.get("job_title") else None),
            "is_active": bool(payload.get("is_active", True)),
            "notes": (str(payload["notes"]).strip()[:1000] if payload.get("notes") else None),
            "assigned_by": str(assigned_by) if assigned_by else None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        res = self._client.table(self.ASSIGNMENTS_TABLE).upsert(row, on_conflict="user_id,department").execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def delete_assignment(self, assignment_id: UUID | str) -> bool:
        res = self._client.table(self.ASSIGNMENTS_TABLE).delete().eq("id", str(assignment_id)).execute()
        return len(get_rows(res)) > 0

    # ------------------------------------------------------------------
    # 2. AGENDA & GANTT INSTITUCIONAL (CONFIRMAÇÕES, EXCEL & ALERTAS)
    # ------------------------------------------------------------------
    def list_events(
        self,
        *,
        country: str | None = None,
        department: str | None = None,
        confirmation_status: str | None = None,
        limit: int = 300,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.AGENDA_TABLE)
                .select(self._AGENDA_COLS, count="exact")
                .order("start_date", desc=False)
                .limit(limit)
            )
            if country and country.strip().upper() != "ALL":
                q = q.eq("country", country.strip().upper())
            if department and department in VALID_DEPARTMENT_IDS:
                q = q.eq("department", department)
            if confirmation_status and confirmation_status in AGENDA_CONFIRMATION_STATUSES:
                q = q.eq("confirmation_status", confirmation_status)
            res = q.execute()
            rows = get_rows(res)
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def get_event(self, event_id: UUID | str) -> dict[str, Any] | None:
        try:
            res = self._client.table(self.AGENDA_TABLE).select(self._AGENDA_COLS).eq("id", str(event_id)).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return None
            raise

    def create_event(self, payload: dict[str, Any], *, created_by: UUID | str | None = None) -> dict[str, Any]:
        cstatus = str(payload.get("confirmation_status") or "planned").strip().lower()
        if cstatus not in AGENDA_CONFIRMATION_STATUSES:
            cstatus = "planned"
        dept = str(payload.get("department") or "partnerships").strip().lower()
        if dept not in VALID_DEPARTMENT_IDS:
            dept = "partnerships"
        prio = str(payload.get("priority_tier") or "high").strip().lower()
        if prio not in PARTNER_PRIORITY_TIERS:
            prio = "high"

        s_date = str(payload["start_date"])[:10]
        e_date = str(payload.get("end_date") or s_date)[:10]
        if e_date < s_date:
            e_date = s_date

        row = {
            "partnership_id": str(payload["partnership_id"]) if payload.get("partnership_id") else None,
            "country": _norm_country(payload.get("country"), "AO"),
            "department": dept,
            "institution_acronym": (str(payload["institution_acronym"]).strip().upper()[:40] if payload.get("institution_acronym") else None),
            "institution_name": str(payload["institution_name"]).strip()[:220],
            "title": str(payload["title"]).strip()[:220],
            "objective": (str(payload["objective"]).strip()[:2000] if payload.get("objective") else None),
            "period_label": (str(payload["period_label"]).strip()[:80] if payload.get("period_label") else None),
            "start_date": s_date,
            "end_date": e_date,
            "meeting_datetime": payload.get("meeting_datetime") or None,
            "location_or_link": (str(payload["location_or_link"]).strip()[:300] if payload.get("location_or_link") else None),
            "confirmation_status": cstatus,
            "is_opening_priority": bool(payload.get("is_opening_priority", False)),
            "priority_tier": prio,
            "alert_days_before": max(0, min(int(payload.get("alert_days_before") or 3), 30)),
            "import_batch_id": (str(payload["import_batch_id"]).strip()[:80] if payload.get("import_batch_id") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.AGENDA_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_event(self, event_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for k in (
            "institution_name",
            "institution_acronym",
            "title",
            "objective",
            "period_label",
            "start_date",
            "end_date",
            "meeting_datetime",
            "location_or_link",
            "confirmation_note",
            "partnership_id",
        ):
            if k in patch:
                clean[k] = patch[k]
        if "country" in patch and patch["country"]:
            clean["country"] = _norm_country(patch["country"], "AO")
        if "department" in patch and patch["department"] in VALID_DEPARTMENT_IDS:
            clean["department"] = patch["department"]
        if "priority_tier" in patch and patch["priority_tier"] in PARTNER_PRIORITY_TIERS:
            clean["priority_tier"] = patch["priority_tier"]
        if "confirmation_status" in patch and patch["confirmation_status"] in AGENDA_CONFIRMATION_STATUSES:
            clean["confirmation_status"] = patch["confirmation_status"]
        if "is_opening_priority" in patch:
            clean["is_opening_priority"] = bool(patch["is_opening_priority"])
        if "alert_days_before" in patch and patch["alert_days_before"] is not None:
            clean["alert_days_before"] = max(0, min(int(patch["alert_days_before"]), 30))
        if not clean:
            return self.get_event(event_id)
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        res = self._client.table(self.AGENDA_TABLE).update(clean).eq("id", str(event_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def set_confirmation_status(
        self,
        event_id: UUID | str,
        *,
        status: str,
        actor_id: UUID | str,
        actor_name: str,
        note: str | None = None,
        meeting_datetime: str | None = None,
        location_or_link: str | None = None,
    ) -> dict[str, Any] | None:
        if status not in AGENDA_CONFIRMATION_STATUSES:
            raise ValueError(f"Estado de confirmação inválido: {status}")
        now_iso = datetime.now(timezone.utc).isoformat()
        clean: dict[str, Any] = {
            "confirmation_status": status,
            "confirmed_by": str(actor_id),
            "confirmed_by_name": actor_name[:180],
            "confirmed_at": now_iso,
            "updated_at": now_iso,
        }
        if note is not None:
            clean["confirmation_note"] = str(note).strip()[:1000]
        if meeting_datetime is not None:
            clean["meeting_datetime"] = meeting_datetime or None
        if location_or_link is not None:
            clean["location_or_link"] = str(location_or_link).strip()[:300]
        res = self._client.table(self.AGENDA_TABLE).update(clean).eq("id", str(event_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def delete_event(self, event_id: UUID | str) -> bool:
        res = self._client.table(self.AGENDA_TABLE).delete().eq("id", str(event_id)).execute()
        return len(get_rows(res)) > 0

    def list_upcoming_alerts(
        self,
        *,
        country: str | None = None,
        horizon_days: int = 14,
        reference_date: date | None = None,
    ) -> list[dict[str, Any]]:
        """Devolve eventos próximos dentro da janela de alerta ou pendentes/desconfirmados próximos."""
        today = reference_date or datetime.now(timezone.utc).date()
        res = self.list_events(country=country, limit=300)
        alerts: list[dict[str, Any]] = []
        for ev in res.get("items") or []:
            cstatus = str(ev.get("confirmation_status") or "planned")
            if cstatus in ("completed", "cancelled"):
                continue
            try:
                start_d = date.fromisoformat(str(ev["start_date"])[:10])
            except Exception:
                continue
            days_until = (start_d - today).days
            lead = int(ev.get("alert_days_before") or 3)
            window = max(horizon_days, lead)
            if -2 <= days_until <= window:
                alerts.append(
                    {
                        **ev,
                        "days_until": days_until,
                        "urgency": (
                            "overdue_unconfirmed"
                            if days_until < 0
                            else "urgent_48h"
                            if days_until <= 2
                            else "upcoming_lead"
                            if days_until <= lead
                            else "window"
                        ),
                    }
                )
        alerts.sort(key=lambda x: (x["days_until"], not bool(x.get("is_opening_priority"))))
        return alerts

    def mark_alert_sent(self, event_id: UUID | str) -> None:
        self._client.table(self.AGENDA_TABLE).update(
            {"last_alert_sent_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", str(event_id)).execute()

    # ------------------------------------------------------------------
    # 3. FINANÇAS & CONTABILIDADE INTERNA (DESPESAS OPEX POR PAÍS)
    # ------------------------------------------------------------------
    def list_finance_entries(
        self,
        *,
        country: str | None = None,
        category: str | None = None,
        status: str | None = None,
        limit: int = 250,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.FINANCE_TABLE)
                .select(self._FIN_COLS, count="exact")
                .order("due_date", desc=True)
                .limit(limit)
            )
            if country and country.strip().upper() != "ALL":
                q = q.eq("country", country.strip().upper())
            if category and category in VALID_FINANCE_CATEGORIES:
                q = q.eq("category", category)
            if status and status in VALID_FINANCE_STATUSES:
                q = q.eq("status", status)
            res = q.execute()
            rows = get_rows(res)
            # Evitar devolver receipt Base64 pesado nas listagens agregadas
            for r in rows:
                r["has_receipt"] = bool(r.get("receipt_b64"))
                r.pop("receipt_b64", None)
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def get_finance_entry(self, entry_id: UUID | str) -> dict[str, Any] | None:
        res = self._client.table(self.FINANCE_TABLE).select(self._FIN_COLS).eq("id", str(entry_id)).limit(1).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def create_finance_entry(self, payload: dict[str, Any], *, created_by: UUID | str | None = None) -> dict[str, Any]:
        cat = str(payload.get("category") or "misc").strip().lower()
        if cat not in VALID_FINANCE_CATEGORIES:
            cat = "misc"
        etype = str(payload.get("entry_type") or "expense").strip().lower()
        if etype not in ("expense", "revenue_adjustment"):
            etype = "expense"
        status = str(payload.get("status") or "pending").strip().lower()
        if status not in VALID_FINANCE_STATUSES:
            status = "pending"
        amt = max(0.0, float(payload.get("amount") or 0.0))
        ccy = normalize_currency(payload.get("currency") or "AOA")
        amt_usd = _to_usd(amt, ccy)

        row = {
            "country": _norm_country(payload.get("country"), "AO"),
            "entry_type": etype,
            "category": cat,
            "vendor_name": str(payload["vendor_name"]).strip()[:200],
            "description": str(payload["description"]).strip()[:300],
            "cost_center": str(payload.get("cost_center") or "ops").strip()[:64],
            "amount": round(amt, 2),
            "currency": ccy,
            "amount_usd": amt_usd,
            "due_date": str(payload.get("due_date") or date.today().isoformat())[:10],
            "paid_date": (str(payload["paid_date"])[:10] if payload.get("paid_date") else None),
            "status": status,
            "payment_reference": (str(payload["payment_reference"]).strip()[:120] if payload.get("payment_reference") else None),
            "receipt_b64": (str(payload["receipt_b64"]).strip() if payload.get("receipt_b64") else None),
            "receipt_mime": (str(payload["receipt_mime"]).strip()[:80] if payload.get("receipt_mime") else None),
            "notes": (str(payload["notes"]).strip()[:1500] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.FINANCE_TABLE).insert(row).execute()
        rows = get_rows(res)
        out = rows[0] if rows else row
        out["has_receipt"] = bool(out.get("receipt_b64"))
        out.pop("receipt_b64", None)
        return out

    def update_finance_entry(self, entry_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        current = self.get_finance_entry(entry_id)
        if not current:
            return None
        clean: dict[str, Any] = {}
        for k in ("vendor_name", "description", "cost_center", "due_date", "paid_date", "payment_reference", "notes", "approved_by"):
            if k in patch:
                clean[k] = patch[k]
        if "country" in patch and patch["country"]:
            clean["country"] = _norm_country(patch["country"], "AO")
        if "category" in patch and patch["category"] in VALID_FINANCE_CATEGORIES:
            clean["category"] = patch["category"]
        if "status" in patch and patch["status"] in VALID_FINANCE_STATUSES:
            clean["status"] = patch["status"]
        if "amount" in patch or "currency" in patch:
            amt = max(0.0, float(patch.get("amount", current.get("amount") or 0.0)))
            ccy = normalize_currency(patch.get("currency", current.get("currency") or "AOA"))
            clean["amount"] = round(amt, 2)
            clean["currency"] = ccy
            clean["amount_usd"] = _to_usd(amt, ccy)
        if not clean:
            return current
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        res = self._client.table(self.FINANCE_TABLE).update(clean).eq("id", str(entry_id)).execute()
        rows = get_rows(res)
        out = rows[0] if rows else current
        out["has_receipt"] = bool(out.get("receipt_b64"))
        out.pop("receipt_b64", None)
        return out

    def delete_finance_entry(self, entry_id: UUID | str) -> bool:
        res = self._client.table(self.FINANCE_TABLE).delete().eq("id", str(entry_id)).execute()
        return len(get_rows(res)) > 0

    def summarize_finance(self, *, country: str | None = None) -> dict[str, Any]:
        res = self.list_finance_entries(country=country, limit=500)
        items = res.get("items") or []
        paid_usd = 0.0
        pending_usd = 0.0
        approved_usd = 0.0
        rev_adj_usd = 0.0
        by_category: dict[str, float] = {}
        for r in items:
            st = str(r.get("status") or "pending")
            if st == "cancelled":
                continue
            usd = float(r.get("amount_usd") or 0.0)
            if str(r.get("entry_type") or "expense") == "revenue_adjustment":
                if st == "paid":
                    rev_adj_usd += usd
                continue
            cat = str(r.get("category") or "misc")
            by_category[cat] = round(by_category.get(cat, 0.0) + usd, 2)
            if st == "paid":
                paid_usd += usd
            elif st == "approved":
                approved_usd += usd
            else:
                pending_usd += usd
        return {
            "paid_expenses_usd": round(paid_usd, 2),
            "approved_expenses_usd": round(approved_usd, 2),
            "pending_expenses_usd": round(pending_usd, 2),
            "revenue_adjustments_usd": round(rev_adj_usd, 2),
            "by_category_usd": by_category,
            "count": len(items),
        }

    # ------------------------------------------------------------------
    # 4. RECURSOS HUMANOS (RH & EQUIPAS POR PAÍS)
    # ------------------------------------------------------------------
    def list_hr_staff(
        self,
        *,
        country: str | None = None,
        department: str | None = None,
        status: str | None = None,
        limit: int = 250,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.HR_TABLE)
                .select(self._HR_COLS, count="exact")
                .order("full_name", desc=False)
                .limit(limit)
            )
            if country and country.strip().upper() != "ALL":
                q = q.eq("country", country.strip().upper())
            if department and department in VALID_DEPARTMENT_IDS:
                q = q.eq("department", department)
            if status and status in VALID_HR_STATUSES:
                q = q.eq("status", status)
            res = q.execute()
            rows = get_rows(res)
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_cc_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_hr_staff(self, payload: dict[str, Any], *, created_by: UUID | str | None = None) -> dict[str, Any]:
        dept = str(payload.get("department") or "executive").strip().lower()
        if dept not in VALID_DEPARTMENT_IDS:
            dept = "executive"
        ctype = str(payload.get("contract_type") or "full_time").strip().lower()
        if ctype not in VALID_HR_CONTRACT_TYPES:
            ctype = "full_time"
        status = str(payload.get("status") or "active").strip().lower()
        if status not in VALID_HR_STATUSES:
            status = "active"
        sal = max(0.0, float(payload.get("monthly_salary") or 0.0))
        ccy = normalize_currency(payload.get("currency") or "AOA")
        row = {
            "country": _norm_country(payload.get("country"), "AO"),
            "full_name": str(payload["full_name"]).strip()[:200],
            "email": str(payload["email"]).strip().lower()[:200],
            "phone": (str(payload["phone"]).strip()[:40] if payload.get("phone") else None),
            "department": dept,
            "role_title": str(payload["role_title"]).strip()[:160],
            "contract_type": ctype,
            "monthly_salary": round(sal, 2),
            "currency": ccy,
            "salary_usd": _to_usd(sal, ccy),
            "start_date": str(payload.get("start_date") or date.today().isoformat())[:10],
            "status": status,
            "user_id": str(payload["user_id"]) if payload.get("user_id") else None,
            "notes": (str(payload["notes"]).strip()[:1500] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.HR_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def get_hr_staff(self, staff_id: UUID | str) -> dict[str, Any] | None:
        res = self._client.table(self.HR_TABLE).select(self._HR_COLS).eq("id", str(staff_id)).limit(1).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def update_hr_staff(self, staff_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        res0 = self._client.table(self.HR_TABLE).select(self._HR_COLS).eq("id", str(staff_id)).limit(1).execute()
        rows0 = get_rows(res0)
        if not rows0:
            return None
        current = rows0[0]
        clean: dict[str, Any] = {}
        for k in ("full_name", "email", "phone", "role_title", "start_date", "user_id", "notes"):
            if k in patch:
                clean[k] = patch[k]
        if "country" in patch and patch["country"]:
            clean["country"] = _norm_country(patch["country"], "AO")
        if "department" in patch and patch["department"] in VALID_DEPARTMENT_IDS:
            clean["department"] = patch["department"]
        if "contract_type" in patch and patch["contract_type"] in VALID_HR_CONTRACT_TYPES:
            clean["contract_type"] = patch["contract_type"]
        if "status" in patch and patch["status"] in VALID_HR_STATUSES:
            clean["status"] = patch["status"]
        if "monthly_salary" in patch or "currency" in patch:
            sal = max(0.0, float(patch.get("monthly_salary", current.get("monthly_salary") or 0.0)))
            ccy = normalize_currency(patch.get("currency", current.get("currency") or "AOA"))
            clean["monthly_salary"] = round(sal, 2)
            clean["currency"] = ccy
            clean["salary_usd"] = _to_usd(sal, ccy)
        if not clean:
            return current
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        res = self._client.table(self.HR_TABLE).update(clean).eq("id", str(staff_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else current

    def delete_hr_staff(self, staff_id: UUID | str) -> bool:
        res = self._client.table(self.HR_TABLE).delete().eq("id", str(staff_id)).execute()
        return len(get_rows(res)) > 0

    def summarize_hr(self, *, country: str | None = None) -> dict[str, Any]:
        res = self.list_hr_staff(country=country, limit=500)
        items = res.get("items") or []
        active = [r for r in items if str(r.get("status") or "active") == "active"]
        payroll_usd = sum(float(r.get("salary_usd") or 0.0) for r in active)
        by_country: dict[str, int] = {}
        for r in active:
            cc = str(r.get("country") or "AO")
            by_country[cc] = by_country.get(cc, 0) + 1
        return {
            "active_headcount": len(active),
            "total_records": len(items),
            "monthly_payroll_usd": round(payroll_usd, 2),
            "by_country": by_country,
        }

    # ------------------------------------------------------------------
    # 5. SEED IDEMPOTENTE: 11 INSTITUIÇÕES PRIORITÁRIAS AO + AGENDA 2027
    # ------------------------------------------------------------------
    def seed_priority_institutions_and_agenda(
        self,
        partnerships_repo,
        *,
        created_by: UUID | str | None = None,
    ) -> dict[str, Any]:
        existing_p = partnerships_repo.list_partnerships(limit=300)
        if existing_p.get("migration_required"):
            return {"migration_required": True, "institutions_added": 0, "events_added": 0}

        by_key: dict[tuple[str, str], dict[str, Any]] = {}
        for row in existing_p.get("items") or []:
            acr = str(row.get("acronym") or "").strip().upper()
            cc = str(row.get("country") or "AO").strip().upper()
            if acr:
                by_key[(cc, acr)] = row

        inst_added = 0
        for item in PRIORITY_ANGOLA_INSTITUTIONS:
            k = (item["country"], item["acronym"].upper())
            if k in by_key:
                # Enriquece metadados estratégicos em registos existentes sem sobrescrever estado manual
                partnerships_repo.update_partnership(
                    by_key[k]["id"],
                    {
                        "priority_tier": by_key[k].get("priority_tier") or item["priority_tier"],
                        "ecosystem_role": by_key[k].get("ecosystem_role") or item.get("ecosystem_role"),
                        "strategic_benefit": by_key[k].get("strategic_benefit") or item.get("strategic_benefit"),
                        "address": by_key[k].get("address") or item.get("address"),
                    },
                )
            else:
                created = partnerships_repo.create_partnership(
                    {**item, "source": "direct_outreach"},
                    created_by=created_by,
                )
                by_key[k] = created
                inst_added += 1

        existing_ev = self.list_events(limit=300)
        if existing_ev.get("migration_required"):
            return {"migration_required": True, "institutions_added": inst_added, "events_added": 0}

        ev_keys = {
            (
                str(e.get("country") or "AO").upper(),
                str(e.get("institution_acronym") or "").upper(),
                str(e.get("start_date") or "")[:10],
            )
            for e in (existing_ev.get("items") or [])
        }
        ev_added = 0
        for ev in ANGOLA_2027_AGENDA_EVENTS:
            ek = (ev["country"], ev["institution_acronym"], ev["start_date"])
            if ek in ev_keys:
                continue
            linked = by_key.get((ev["country"], ev["institution_acronym"]))
            self.create_event(
                {**ev, "partnership_id": linked["id"] if linked else None},
                created_by=created_by,
            )
            ev_keys.add(ek)
            ev_added += 1

        return {
            "migration_required": False,
            "institutions_added": inst_added,
            "events_added": ev_added,
        }
