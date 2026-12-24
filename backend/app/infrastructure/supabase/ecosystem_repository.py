"""Repositório Supabase Sprint 3: Piloto 90 Dias, Certificações, Turmas Académicas & Split Formação/Certificação."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import secrets
from typing import Any
from uuid import UUID

from supabase import Client

from app.domain.catalog.ecosystem_programs import (
    CERTIFICATION_PROGRAMS,
    DEFAULT_PILOT_90D_MILESTONES,
    compute_joint_revenue_split,
)
from app.infrastructure.supabase.response_helpers import get_rows


def _is_missing_eco_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "partnership_pilot_milestones" in msg
        or "professional_certifications" in msg
        or "academic_cohorts" in msg
        or "joint_training_revenue_ledger" in msg
        or "42p01" in msg
        or "pgrst205" in msg
        or "does not exist" in msg
    )


class SupabaseEcosystemRepository:
    PILOT_TABLE = "partnership_pilot_milestones"
    CERT_TABLE = "professional_certifications"
    COHORT_TABLE = "academic_cohorts"
    LEDGER_TABLE = "joint_training_revenue_ledger"
    _PILOT_COLS = "actual_value,completed_at,created_at,due_date,id,metric_key,month_phase,notes,partnership_id,status,target_value,title,updated_at"
    _CERT_COLS = "certificate_code,country,created_at,created_by,expires_at,final_score,holder_email,holder_name,id,issued_at,linked_project_id,notes,order_license,partnership_id,program_code,status,updated_at,verification_hash"
    _COHORT_COLS = "cohort_code,country,course_name,created_at,created_by,id,internships_placed_count,lecturer_email,lecturer_name,notes,partnership_id,research_outputs_count,status,student_seats_total,student_seats_used,university_name,updated_at"
    _LEDGER_COLS = "created_by,currency,description,fund_allocation_note,fund_amount,fund_share_pct,gross_amount,id,partner_amount,partner_share_pct,partnership_id,recorded_at,revenue_stream,viabiliza_amount,viabiliza_share_pct"

    def __init__(self, client: Client) -> None:
        self._client = client

    # ── 1. Plano Piloto 90 Dias ─────────────────────────────────────────────
    def list_pilot_milestones(self, *, partnership_id: UUID | str | None = None) -> dict[str, Any]:
        try:
            q = self._client.table(self.PILOT_TABLE).select(self._PILOT_COLS).order("created_at", desc=False).limit(200)
            if partnership_id:
                q = q.eq("partnership_id", str(partnership_id))
            rows = get_rows(q.execute())
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_eco_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def seed_pilot_90d(self, partnership_id: UUID | str) -> dict[str, Any]:
        existing = self.list_pilot_milestones(partnership_id=partnership_id)
        if existing.get("migration_required"):
            return {"items": [], "total": 0, "migration_required": True}
        if existing["total"] > 0:
            return existing
        to_insert = [
            {
                "partnership_id": str(partnership_id),
                "month_phase": m["month_phase"],
                "metric_key": m["metric_key"],
                "title": m["title"],
                "target_value": m["target_value"],
                "actual_value": 0,
                "status": "pending",
            }
            for m in DEFAULT_PILOT_90D_MILESTONES
        ]
        res = self._client.table(self.PILOT_TABLE).insert(to_insert).execute()
        rows = get_rows(res)
        return {"items": rows, "total": len(rows), "migration_required": False}

    def update_pilot_milestone(self, milestone_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        if "actual_value" in patch and patch["actual_value"] is not None:
            clean["actual_value"] = float(patch["actual_value"])
        if "status" in patch and patch["status"] in {"pending", "in_progress", "completed"}:
            clean["status"] = patch["status"]
            if patch["status"] == "completed":
                clean["completed_at"] = datetime.now(timezone.utc).isoformat()
        if "notes" in patch:
            clean["notes"] = (str(patch["notes"])[:1000] if patch["notes"] else None)
        if "due_date" in patch:
            clean["due_date"] = patch["due_date"] or None
        if not clean:
            return None
        res = self._client.table(self.PILOT_TABLE).update(clean).eq("id", str(milestone_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    # ── 2. Certificações Profissionais (EAC / CCI / OEAng / Academia) ──────
    def list_certifications(self, *, program_code: str | None = None) -> dict[str, Any]:
        try:
            q = self._client.table(self.CERT_TABLE).select(self._CERT_COLS).order("issued_at", desc=True).limit(200)
            if program_code and program_code in CERTIFICATION_PROGRAMS:
                q = q.eq("program_code", program_code)
            rows = get_rows(q.execute())
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_eco_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def issue_certification(self, payload: dict[str, Any], *, created_by: UUID | None = None) -> dict[str, Any]:
        prog = str(payload.get("program_code") or "eac_oea").strip().lower()
        if prog not in CERTIFICATION_PROGRAMS:
            raise ValueError("Programa de certificação inválido.")
        prog_meta = CERTIFICATION_PROGRAMS[prog]
        year = datetime.now(timezone.utc).year
        cert_code = f"CERT-{prog_meta['short']}-{year}-{secrets.token_hex(3).upper()}"
        holder_name = str(payload["holder_name"]).strip()[:200]
        holder_email = str(payload["holder_email"]).strip().lower()[:200]
        score = float(payload.get("final_score") or 0.0)
        if score < 0 or score > 100:
            raise ValueError("A nota final deve situar-se entre 0 e 100.")
        status = str(payload.get("status") or ("issued" if score >= 70.0 or payload.get("force_issue") else "pending"))
        if status not in {"pending", "issued", "revoked"}:
            status = "issued"

        raw_digest = f"{cert_code}|{prog}|{holder_name}|{holder_email}|{score}"
        v_hash = hashlib.sha256(raw_digest.encode("utf-8")).hexdigest()

        row = {
            "certificate_code": cert_code,
            "partnership_id": str(payload["partnership_id"]) if payload.get("partnership_id") else None,
            "program_code": prog,
            "holder_name": holder_name,
            "holder_email": holder_email,
            "order_license": (str(payload["order_license"]).strip()[:120] if payload.get("order_license") else None),
            "country": str(payload.get("country") or "AO").strip().upper()[:10],
            "linked_project_id": str(payload["linked_project_id"]) if payload.get("linked_project_id") else None,
            "final_score": round(score, 2),
            "status": status,
            "verification_hash": v_hash,
            "expires_at": payload.get("expires_at") or None,
            "notes": (str(payload["notes"]).strip()[:1000] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.CERT_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_certification(self, cert_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        if "status" in patch and patch["status"] in {"pending", "issued", "revoked"}:
            clean["status"] = patch["status"]
        if "final_score" in patch and patch["final_score"] is not None:
            clean["final_score"] = float(patch["final_score"])
        if "order_license" in patch:
            clean["order_license"] = patch["order_license"]
        if "notes" in patch:
            clean["notes"] = patch["notes"]
        if not clean:
            return None
        res = self._client.table(self.CERT_TABLE).update(clean).eq("id", str(cert_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def find_certification_public(self, code_or_hash: str) -> dict[str, Any] | None:
        token = (code_or_hash or "").strip()
        if not token:
            return None
        try:
            col = "verification_hash" if len(token) == 64 else "certificate_code"
            val = token.lower() if len(token) == 64 else token.upper()
            res = self._client.table(self.CERT_TABLE).select(self._CERT_COLS).eq(col, val).limit(1).execute()
            rows = get_rows(res)
            if not rows:
                return None
            c = rows[0]
            raw_score = c.get("final_score") if c.get("final_score") is not None else c.get("exam_score_pct")
            return {
                "id": c.get("id"),
                "certificate_code": c.get("certificate_code"),
                "verification_hash": c.get("verification_hash"),
                "program_code": c.get("program_code"),
                "holder_name": c.get("holder_name"),
                "order_license": c.get("order_license") or c.get("holder_order_number"),
                "institution": c.get("institution") or c.get("institution_name"),
                "final_score": float(raw_score) if raw_score is not None else None,
                "status": c.get("status"),
                "issued_at": c.get("issued_at"),
                "expires_at": c.get("expires_at"),
                "program_meta": CERTIFICATION_PROGRAMS.get(c.get("program_code", ""), {}),
            }
        except Exception as exc:
            if _is_missing_eco_table(exc):
                return None
            raise

    # ── 3. Turmas Académicas Universitárias ────────────────────────────────
    def list_cohorts(self) -> dict[str, Any]:
        try:
            res = self._client.table(self.COHORT_TABLE).select(self._COHORT_COLS).order("created_at", desc=True).limit(200).execute()
            rows = get_rows(res)
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_eco_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_cohort(self, payload: dict[str, Any], *, created_by: UUID | None = None) -> dict[str, Any]:
        row = {
            "partnership_id": str(payload["partnership_id"]) if payload.get("partnership_id") else None,
            "university_name": str(payload["university_name"]).strip()[:220],
            "cohort_code": str(payload.get("cohort_code") or f"TURMA-{secrets.token_hex(2).upper()}").strip().upper()[:40],
            "course_name": str(payload["course_name"]).strip()[:200],
            "lecturer_name": str(payload["lecturer_name"]).strip()[:200],
            "lecturer_email": str(payload["lecturer_email"]).strip().lower()[:200],
            "country": str(payload.get("country") or "AO").strip().upper()[:10],
            "student_seats_total": max(1, int(payload.get("student_seats_total") or 30)),
            "student_seats_used": max(0, int(payload.get("student_seats_used") or 0)),
            "research_outputs_count": max(0, int(payload.get("research_outputs_count") or 0)),
            "internships_placed_count": max(0, int(payload.get("internships_placed_count") or 0)),
            "status": str(payload.get("status") or "active"),
            "notes": (str(payload["notes"]).strip()[:1000] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.COHORT_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_cohort(self, cohort_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for int_k in ("student_seats_total", "student_seats_used", "research_outputs_count", "internships_placed_count"):
            if int_k in patch and patch[int_k] is not None:
                clean[int_k] = max(0, int(patch[int_k]))
        if "status" in patch and patch["status"] in {"active", "completed", "archived"}:
            clean["status"] = patch["status"]
        if "notes" in patch:
            clean["notes"] = patch["notes"]
        if not clean:
            return None
        res = self._client.table(self.COHORT_TABLE).update(clean).eq("id", str(cohort_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    # ── 4. Receita Partilhada (EXCLUSIVO Formação & Certificação) + Fundo 10% ─
    def list_revenue_splits(self, *, partnership_id: UUID | str | None = None) -> dict[str, Any]:
        try:
            q = self._client.table(self.LEDGER_TABLE).select(self._LEDGER_COLS).order("recorded_at", desc=True).limit(250)
            if partnership_id:
                q = q.eq("partnership_id", str(partnership_id))
            rows = get_rows(q.execute())
            totals_by_ccy: dict[str, dict[str, float]] = {}
            for r in rows:
                ccy = str(r.get("currency") or "AOA")
                bucket = totals_by_ccy.setdefault(
                    ccy,
                    {"gross": 0.0, "viabiliza": 0.0, "partner": 0.0, "fund": 0.0},
                )
                bucket["gross"] = round(bucket["gross"] + float(r.get("gross_amount") or 0.0), 2)
                bucket["viabiliza"] = round(bucket["viabiliza"] + float(r.get("viabiliza_amount") or 0.0), 2)
                bucket["partner"] = round(bucket["partner"] + float(r.get("partner_amount") or 0.0), 2)
                bucket["fund"] = round(bucket["fund"] + float(r.get("fund_amount") or 0.0), 2)
            return {
                "items": rows,
                "total": len(rows),
                "totals_by_currency": totals_by_ccy,
                "migration_required": False,
            }
        except Exception as exc:
            if _is_missing_eco_table(exc):
                return {"items": [], "total": 0, "totals_by_currency": {}, "migration_required": True}
            raise

    def record_joint_revenue_split(self, payload: dict[str, Any], *, created_by: UUID | None = None) -> dict[str, Any]:
        split = compute_joint_revenue_split(
            str(payload.get("revenue_stream") or ""),
            float(payload.get("gross_amount") or 0.0),
        )
        row = {
            "partnership_id": str(payload["partnership_id"]) if payload.get("partnership_id") else None,
            "revenue_stream": split["revenue_stream"],
            "description": str(payload["description"]).strip()[:240],
            "currency": str(payload.get("currency") or "AOA").strip().upper()[:10],
            "gross_amount": split["gross_amount"],
            "viabiliza_share_pct": split["viabiliza_share_pct"],
            "viabiliza_amount": split["viabiliza_amount"],
            "partner_share_pct": split["partner_share_pct"],
            "partner_amount": split["partner_amount"],
            "fund_share_pct": split["fund_share_pct"],
            "fund_amount": split["fund_amount"],
            "fund_allocation_note": (
                str(payload["fund_allocation_note"]).strip()[:240]
                if payload.get("fund_allocation_note")
                else None
            ),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.LEDGER_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row
