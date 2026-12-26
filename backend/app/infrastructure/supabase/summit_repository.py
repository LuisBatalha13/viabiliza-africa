"""Repositório Supabase para o Portal Independente Viabiliza+Africa Summit 2028."""

from __future__ import annotations

from datetime import datetime, timezone
import secrets
from typing import Any
from uuid import UUID

from supabase import Client

from app.domain.catalog.summit_2028_framework import (
    PIPELINE_PHASES,
    SPONSOR_TIER_PRICING_USD,
    SUMMIT_ROLE_DEFINITIONS,
    compute_summit_project_score,
)
from app.infrastructure.security.input_sanitizers import sanitize_postgrest_term
from app.infrastructure.supabase.response_helpers import get_rows


def _is_missing_summit_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "summit_team_members" in msg
        or "summit_registrations" in msg
        or "summit_project_submissions" in msg
        or "summit_sponsors_partners" in msg
        or "42p01" in msg
        or "pgrst205" in msg
        or "does not exist" in msg
    )


def _gen_code(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(3).upper()}"


class SupabaseSummitRepository:
    TEAM_TABLE = "summit_team_members"
    REG_TABLE = "summit_registrations"
    PROJ_TABLE = "summit_project_submissions"
    SPONSORS_TABLE = "summit_sponsors_partners"
    _TEAM_COLS = "assigned_tracks,country,created_at,created_by,department,email,full_name,id,is_active,last_login_at,password_hash,permissions,summit_role,updated_at"
    _REG_COLS = "id,badge_code,full_name,email,organization,role_title,country,phone,stakeholder_category,pass_type,summit_track,preferred_language,fee_usd,fee_waived,payment_status,registration_status,assigned_manager_id,notes,created_at,updated_at"
    _PROJ_COLS = "capex_usd,committee_notes,country,created_at,dataroom_url,evaluated_at,evaluated_by,fee_waived,funding_sought_usd,id,jobs_estimated,linked_viabiliza_project_id,maturity_category,mou_committed_usd,organization,pipeline_phase,pitch_slot,project_title,promoter_email,promoter_name,score_employment_15,score_esg_10,score_financial_25,score_governance_10,score_market_15,score_regional_10,score_technical_15,sector,submission_code,summary_description,summit_track,updated_at,weighted_score"
    _SPONSORS_COLS = "id,organization_name,contact_name,contact_email,country,tier,pledged_usd,paid_usd,stand_code,status,assigned_manager_id,notes,created_at,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    # ── Equipa & Credenciais ────────────────────────────────────────────────
    def find_team_member_by_email(self, email: str) -> dict[str, Any] | None:
        clean = (email or "").strip().lower()
        if not clean:
            return None
        try:
            res = self._client.table(self.TEAM_TABLE).select(self._TEAM_COLS).eq("email", clean).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return None
            raise

    def find_team_member_by_id(self, member_id: UUID | str) -> dict[str, Any] | None:
        try:
            res = self._client.table(self.TEAM_TABLE).select(self._TEAM_COLS).eq("id", str(member_id)).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return None
            raise

    def list_team_members(self) -> dict[str, Any]:
        try:
            res = (
                self._client.table(self.TEAM_TABLE)
                .select(
                    "id,email,full_name,summit_role,permissions,department,assigned_tracks,country,is_active,last_login_at,created_at",
                    count="exact",
                )
                .order("created_at", desc=True)
                .execute()
            )
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_team_member(self, payload: dict[str, Any], *, created_by: UUID | None = None) -> dict[str, Any]:
        role = str(payload.get("summit_role") or "delegate_operations").strip().lower()
        if role not in SUMMIT_ROLE_DEFINITIONS:
            role = "delegate_operations"
        perms = payload.get("permissions")
        if not isinstance(perms, list) or not perms:
            perms = SUMMIT_ROLE_DEFINITIONS[role]["permissions"]

        row = {
            "email": str(payload["email"]).strip().lower(),
            "full_name": str(payload["full_name"]).strip()[:200],
            "password_hash": str(payload["password_hash"]),
            "summit_role": role,
            "permissions": perms,
            "department": (str(payload["department"])[:120] if payload.get("department") else None),
            "assigned_tracks": list(payload.get("assigned_tracks") or ["all"]),
            "country": str(payload.get("country") or "AO").upper()[:10],
            "is_active": bool(payload.get("is_active", True)),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.TEAM_TABLE).insert(row).execute()
        rows = get_rows(res)
        saved = rows[0] if rows else row
        saved.pop("password_hash", None)
        return saved

    def update_team_member(self, member_id: UUID, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        if "full_name" in patch and patch["full_name"]:
            clean["full_name"] = str(patch["full_name"]).strip()[:200]
        if "summit_role" in patch and patch["summit_role"] in SUMMIT_ROLE_DEFINITIONS:
            clean["summit_role"] = patch["summit_role"]
        if "permissions" in patch and isinstance(patch["permissions"], list):
            clean["permissions"] = patch["permissions"]
        if "department" in patch:
            clean["department"] = patch["department"]
        if "assigned_tracks" in patch and isinstance(patch["assigned_tracks"], list):
            clean["assigned_tracks"] = patch["assigned_tracks"]
        if "country" in patch and patch["country"]:
            clean["country"] = str(patch["country"]).upper()[:10]
        if "is_active" in patch:
            clean["is_active"] = bool(patch["is_active"])
        if "password_hash" in patch and patch["password_hash"]:
            clean["password_hash"] = patch["password_hash"]
        if not clean:
            item = self.find_team_member_by_id(member_id)
            if item:
                item.pop("password_hash", None)
            return item
        res = self._client.table(self.TEAM_TABLE).update(clean).eq("id", str(member_id)).execute()
        rows = get_rows(res)
        if not rows:
            return None
        rows[0].pop("password_hash", None)
        return rows[0]

    def mark_team_login(self, member_id: str) -> None:
        try:
            self._client.table(self.TEAM_TABLE).update(
                {"last_login_at": datetime.now(timezone.utc).isoformat()}
            ).eq("id", str(member_id)).execute()
        except Exception:
            pass

    # ── Inscrições & Delegados ──────────────────────────────────────────────
    def list_registrations(
        self,
        *,
        status: str | None = None,
        category: str | None = None,
        country: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        try:
            q = self._client.table(self.REG_TABLE).select(self._REG_COLS, count="exact").order("created_at", desc=True)
            if status and status != "all":
                q = q.eq("registration_status", status)
            if category and category != "all":
                q = q.eq("stakeholder_category", category)
            if country and country != "all":
                q = q.eq("country", country.upper())
            if search and search.strip():
                t = search.strip()
                t = sanitize_postgrest_term(search)
                if t:
                    q = q.or_(f"full_name.ilike.%{t}%,email.ilike.%{t}%,organization.ilike.%{t}%,badge_code.ilike.%{t}%")
            res = q.range(offset, offset + limit - 1).execute()
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_registration(
        self,
        payload: dict[str, Any],
        *,
        allow_admin_overrides: bool = False,
    ) -> dict[str, Any]:
        pass_type = str(payload.get("pass_type") or "delegate_paid").strip().lower()
        complimentary = pass_type in {"institutional_complimentary", "speaker_vip", "sponsor_rep"}
        if allow_admin_overrides:
            waived = bool(payload.get("fee_waived", complimentary))
            default_fee = 0.0 if waived else (1000.0 if pass_type == "exhibitor" else 150.0)
            fee = max(0.0, float(payload.get("fee_usd") if payload.get("fee_usd") is not None else default_fee))
            pay_status = "waived" if waived else str(payload.get("payment_status") or "pending")
            reg_status = str(payload.get("registration_status") or "pending")
        else:
            # V-SEC-14: allowlist estrita no registo público — impede auto-selecção de passes isentos (fee_usd=0)
            if pass_type not in {"delegate_paid", "exhibitor"}:
                raise ValueError(
                    "Tipo de passe inválido para inscrição pública. Passes institucionais ou VIP exigem convite da equipa Summit."
                )
            waived = False
            fee = 1000.0 if pass_type == "exhibitor" else 150.0
            pay_status = "pending"
            reg_status = "pending"
        row = {
            "badge_code": _gen_code("VAF28"),
            "full_name": str(payload["full_name"]).strip()[:200],
            "email": str(payload["email"]).strip().lower()[:200],
            "organization": (str(payload["organization"])[:200] if payload.get("organization") else None),
            "role_title": (str(payload["role_title"])[:160] if payload.get("role_title") else None),
            "country": str(payload.get("country") or "AO").upper()[:10],
            "phone": (str(payload["phone"])[:40] if payload.get("phone") else None),
            "stakeholder_category": str(payload.get("stakeholder_category") or "enterprise").lower(),
            "pass_type": pass_type,
            "summit_track": str(payload.get("summit_track") or "track_1").lower(),
            "preferred_language": str(payload.get("preferred_language") or "pt").lower()[:2],
            "fee_usd": fee,
            "fee_waived": waived,
            "payment_status": pay_status,
            "registration_status": reg_status,
            "notes": (str(payload["notes"])[:2000] if payload.get("notes") else None),
        }
        res = self._client.table(self.REG_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_registration(self, reg_id: UUID, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for k in ("registration_status", "payment_status", "pass_type", "summit_track", "notes", "assigned_manager_id"):
            if k in patch:
                clean[k] = patch[k]
        if "fee_waived" in patch:
            clean["fee_waived"] = bool(patch["fee_waived"])
            if clean["fee_waived"]:
                clean["fee_usd"] = 0.0
                clean["payment_status"] = "waived"
        if "fee_usd" in patch and patch["fee_usd"] is not None:
            clean["fee_usd"] = float(patch["fee_usd"])
        if not clean:
            return None
        res = self._client.table(self.REG_TABLE).update(clean).eq("id", str(reg_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    # ── Projectos & Scoring (7 Critérios = 100%, Cat A/B/C) ─────────────────
    def list_projects(
        self,
        *,
        category: str | None = None,
        phase: str | None = None,
        track: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        try:
            q = self._client.table(self.PROJ_TABLE).select(self._PROJ_COLS, count="exact").order("weighted_score", desc=True)
            if category and category != "all":
                q = q.eq("maturity_category", category.upper())
            if phase and phase != "all":
                q = q.eq("pipeline_phase", phase)
            if track and track != "all":
                q = q.eq("summit_track", track)
            res = q.range(offset, offset + limit - 1).execute()
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_project_submission(
        self,
        payload: dict[str, Any],
        *,
        allow_admin_overrides: bool = False,
    ) -> dict[str, Any]:
        scoring_input = (
            payload
            if allow_admin_overrides
            else {
                k: v
                for k, v in payload.items()
                if k
                not in {
                    "score_financial_25",
                    "score_technical_15",
                    "score_market_15",
                    "score_employment_15",
                    "score_regional_10",
                    "score_esg_10",
                    "score_governance_10",
                    "weighted_score",
                    "maturity_category",
                }
            }
        )
        scored = compute_summit_project_score(scoring_input)
        phase = (
            payload["pipeline_phase"]
            if (allow_admin_overrides and payload.get("pipeline_phase") in PIPELINE_PHASES)
            else "1_identification"
        )
        waived = bool(payload.get("fee_waived", False)) if allow_admin_overrides else False
        row = {
            "submission_code": _gen_code("PRJ28"),
            "project_title": str(payload["project_title"]).strip()[:220],
            "promoter_name": str(payload["promoter_name"]).strip()[:200],
            "promoter_email": str(payload["promoter_email"]).strip().lower()[:200],
            "organization": (str(payload["organization"])[:200] if payload.get("organization") else None),
            "country": str(payload.get("country") or "AO").upper()[:10],
            "sector": str(payload.get("sector") or "manufacturing")[:64],
            "summit_track": str(payload.get("summit_track") or "track_1").lower(),
            "linked_viabiliza_project_id": payload.get("linked_viabiliza_project_id"),
            "capex_usd": max(0.0, float(payload.get("capex_usd") or 0)),
            "funding_sought_usd": max(0.0, float(payload.get("funding_sought_usd") or 0)),
            "jobs_estimated": max(0, int(payload.get("jobs_estimated") or 0)),
            "pipeline_phase": phase,
            "score_financial_25": scored["score_financial_25"],
            "score_technical_15": scored["score_technical_15"],
            "score_market_15": scored["score_market_15"],
            "score_employment_15": scored["score_employment_15"],
            "score_regional_10": scored["score_regional_10"],
            "score_esg_10": scored["score_esg_10"],
            "score_governance_10": scored["score_governance_10"],
            "weighted_score": scored["weighted_score"],
            "maturity_category": scored["maturity_category"],
            "dataroom_url": (str(payload["dataroom_url"])[:500] if payload.get("dataroom_url") else None),
            "fee_waived": waived,
            "summary_description": (str(payload["summary_description"])[:3000] if payload.get("summary_description") else None),
        }
        res = self._client.table(self.PROJ_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def evaluate_project_submission(
        self,
        sub_id: UUID,
        payload: dict[str, Any],
        *,
        evaluator_id: str | None = None,
    ) -> dict[str, Any] | None:
        existing_res = self._client.table(self.PROJ_TABLE).select(self._PROJ_COLS).eq("id", str(sub_id)).limit(1).execute()
        existing_rows = get_rows(existing_res)
        if not existing_rows:
            return None
        merged_scores = {**existing_rows[0], **payload}
        scored = compute_summit_project_score(merged_scores)
        update_data: dict[str, Any] = {
            "score_financial_25": scored["score_financial_25"],
            "score_technical_15": scored["score_technical_15"],
            "score_market_15": scored["score_market_15"],
            "score_employment_15": scored["score_employment_15"],
            "score_regional_10": scored["score_regional_10"],
            "score_esg_10": scored["score_esg_10"],
            "score_governance_10": scored["score_governance_10"],
            "weighted_score": scored["weighted_score"],
            "maturity_category": scored["maturity_category"],
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
        if evaluator_id:
            update_data["evaluated_by"] = evaluator_id
        if payload.get("pipeline_phase") in PIPELINE_PHASES:
            update_data["pipeline_phase"] = payload["pipeline_phase"]
        for opt in ("dataroom_url", "pitch_slot", "committee_notes"):
            if opt in payload:
                update_data[opt] = payload[opt]
        if "mou_committed_usd" in payload and payload["mou_committed_usd"] is not None:
            update_data["mou_committed_usd"] = float(payload["mou_committed_usd"])

        res = self._client.table(self.PROJ_TABLE).update(update_data).eq("id", str(sub_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else {**existing_rows[0], **update_data}

    # ── Patrocínios, Stands & Parceiros ─────────────────────────────────────
    def list_sponsors(self, *, tier: str | None = None, status: str | None = None) -> dict[str, Any]:
        try:
            q = self._client.table(self.SPONSORS_TABLE).select(self._SPONSORS_COLS, count="exact").order("pledged_usd", desc=True)
            if tier and tier != "all":
                q = q.eq("tier", tier)
            if status and status != "all":
                q = q.eq("status", status)
            res = q.execute()
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_summit_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def create_sponsor(
        self,
        payload: dict[str, Any],
        *,
        allow_admin_overrides: bool = False,
    ) -> dict[str, Any]:
        tier = str(payload.get("tier") or "silver").strip().lower()
        default_pledge = SPONSOR_TIER_PRICING_USD.get(tier, 3000.0)
        if allow_admin_overrides:
            pledged = max(0.0, float(payload.get("pledged_usd") if payload.get("pledged_usd") is not None else default_pledge))
            paid = max(0.0, float(payload.get("paid_usd") or 0))
            stand_code = str(payload["stand_code"])[:32] if payload.get("stand_code") else None
            sp_status = str(payload.get("status") or "prospect")
        else:
            pledged = float(default_pledge)
            paid = 0.0
            stand_code = None
            sp_status = "prospect"
        row = {
            "organization_name": str(payload["organization_name"]).strip()[:200],
            "contact_name": (str(payload["contact_name"])[:200] if payload.get("contact_name") else None),
            "contact_email": str(payload["contact_email"]).strip().lower()[:200],
            "country": str(payload.get("country") or "AO").upper()[:10],
            "tier": tier,
            "pledged_usd": pledged,
            "paid_usd": paid,
            "stand_code": stand_code,
            "status": sp_status,
            "notes": (str(payload["notes"])[:2000] if payload.get("notes") else None),
        }
        res = self._client.table(self.SPONSORS_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_sponsor(self, sponsor_id: UUID, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for k in ("status", "stand_code", "notes", "tier", "assigned_manager_id"):
            if k in patch:
                clean[k] = patch[k]
        for num_k in ("pledged_usd", "paid_usd"):
            if num_k in patch and patch[num_k] is not None:
                clean[num_k] = float(patch[num_k])
        if not clean:
            return None
        res = self._client.table(self.SPONSORS_TABLE).update(clean).eq("id", str(sponsor_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    # ── Estatísticas Consolidadas do Summit Portal ──────────────────────────
    def get_summit_dashboard_summary(self) -> dict[str, Any]:
        regs = self.list_registrations(limit=500)
        projs = self.list_projects(limit=500)
        sponsors = self.list_sponsors()
        team = self.list_team_members()

        migration_required = bool(
            regs.get("migration_required")
            or projs.get("migration_required")
            or sponsors.get("migration_required")
            or team.get("migration_required")
        )

        reg_items = regs["items"]
        proj_items = projs["items"]
        sp_items = sponsors["items"]

        cat_counts = {"A": 0, "B": 0, "C": 0}
        pipeline_usd = 0.0
        mou_usd = 0.0
        for p in proj_items:
            mc = str(p.get("maturity_category") or "C").upper()
            if mc in cat_counts:
                cat_counts[mc] += 1
            pipeline_usd += float(p.get("capex_usd") or 0)
            mou_usd += float(p.get("mou_committed_usd") or 0)

        sponsors_pledged = sum(float(s.get("pledged_usd") or 0) for s in sp_items if s.get("status") != "cancelled")
        sponsors_paid = sum(float(s.get("paid_usd") or 0) for s in sp_items if s.get("status") != "cancelled")
        tickets_paid = sum(float(r.get("fee_usd") or 0) for r in reg_items if r.get("payment_status") == "paid")

        countries = {
            str(x.get("country") or "").upper()
            for x in (*reg_items, *proj_items)
            if x.get("country")
        }

        return {
            "migration_required": migration_required,
            "kpis": {
                "delegates_total": regs["total"],
                "delegates_approved": sum(1 for r in reg_items if r.get("registration_status") in {"approved", "checked_in"}),
                "delegates_checked_in": sum(1 for r in reg_items if r.get("registration_status") == "checked_in"),
                "countries_represented": len(countries),
                "projects_total": projs["total"],
                "projects_cat_a": cat_counts["A"],
                "projects_cat_b": cat_counts["B"],
                "projects_cat_c": cat_counts["C"],
                "pipeline_capex_usd": round(pipeline_usd, 2),
                "mou_committed_usd": round(mou_usd, 2),
                "sponsors_count": sponsors["total"],
                "sponsors_pledged_usd": round(sponsors_pledged, 2),
                "sponsors_paid_usd": round(sponsors_paid, 2),
                "tickets_collected_usd": round(tickets_paid, 2),
                "total_revenue_realized_usd": round(sponsors_paid + tickets_paid, 2),
                "team_members_count": team["total"],
            },
        }
