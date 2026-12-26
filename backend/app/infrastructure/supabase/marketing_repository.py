"""Repositório Supabase para Marketing e Relações, CRM, Campanhas de E-mail e Summit 2028."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from supabase import Client

from app.infrastructure.security.input_sanitizers import sanitize_postgrest_term
from app.infrastructure.supabase.response_helpers import get_rows

VALID_CATEGORIES = frozenset(
    {
        "government",
        "university",
        "investor",
        "bank",
        "dfi",
        "enterprise",
        "promoter",
        "media",
        "other",
    }
)

VALID_TRACKS = frozenset({"track_1", "track_2", "track_3", "track_4", "all"})


def _is_missing_table_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "marketing_contacts" in msg
        or "marketing_campaigns" in msg
        or "marketing_email_logs" in msg
        or "42p01" in msg
        or "pgrst205" in msg
        or "does not exist" in msg
    )


class SupabaseMarketingRepository:
    CONTACTS_TABLE = "marketing_contacts"
    CAMPAIGNS_TABLE = "marketing_campaigns"
    LOGS_TABLE = "marketing_email_logs"
    _CONTACTS_COLS = "category,country,created_at,created_by,email,full_name,id,last_contacted_at,notes,organization,phone,preferred_language,role_title,source,status,summit_interest,summit_track,tags,updated_at"
    _CAMPAIGNS_COLS = "id,title,subject,language,segment_category,segment_country,summit_only,body_markdown,cta_label,cta_url,recipients_total,sent_count,failed_count,status,sent_by,sent_at,created_at,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    def _safe_count(self, table: str, filters: dict[str, Any] | None = None, *, not_null: str | None = None, is_null: str | None = None) -> int:
        try:
            q = self._client.table(table).select("id", count="exact")
            if filters:
                for k, v in filters.items():
                    q = q.eq(k, v)
            if is_null:
                q = q.is_(is_null, "null")
            if not_null:
                q = q.not_.is_(not_null, "null")
            res = q.limit(1).execute()
            count = getattr(res, "count", None)
            if count is not None:
                return int(count)
            return len(get_rows(res))
        except Exception:
            return 0

    def list_contacts(
        self,
        *,
        category: str | None = None,
        country: str | None = None,
        status: str | None = None,
        summit_only: bool = False,
        search: str | None = None,
        limit: int = 80,
        offset: int = 0,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.CONTACTS_TABLE)
                .select(self._CONTACTS_COLS, count="exact")
                .order("created_at", desc=True)
            )
            if category and category != "all":
                q = q.eq("category", category)
            if country and country != "all":
                q = q.eq("country", country.upper())
            if status and status != "all":
                q = q.eq("status", status)
            if summit_only:
                q = q.eq("summit_interest", True)
            if search and search.strip():
                term = sanitize_postgrest_term(search)
                if term:
                    q = q.or_(
                        f"full_name.ilike.%{term}%,email.ilike.%{term}%,organization.ilike.%{term}%"
                    )
            res = q.range(offset, offset + limit - 1).execute()
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_table_error(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def find_contact_by_email(self, email: str) -> dict[str, Any] | None:
        clean = (email or "").strip().lower()
        if not clean:
            return None
        try:
            res = self._client.table(self.CONTACTS_TABLE).select(self._CONTACTS_COLS).eq("email", clean).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_table_error(exc):
                return None
            raise

    def upsert_contact(
        self,
        payload: dict[str, Any],
        *,
        created_by: UUID | None = None,
    ) -> dict[str, Any]:
        clean_email = str(payload.get("email") or "").strip().lower()
        cat = str(payload.get("category") or "enterprise").strip().lower()
        if cat not in VALID_CATEGORIES:
            cat = "other"
        track = payload.get("summit_track")
        if track is not None:
            track = str(track).strip().lower()
            if track not in VALID_TRACKS:
                track = "all"
        lang = str(payload.get("preferred_language") or "pt").strip().lower()[:2]
        if lang not in {"pt", "en", "fr"}:
            lang = "pt"

        existing = self.find_contact_by_email(clean_email)
        tags_in = payload.get("tags")
        if existing:
            merged_tags = list(dict.fromkeys([*(existing.get("tags") or []), *(tags_in or [])]))
            update_data: dict[str, Any] = {
                "full_name": str(payload.get("full_name") or existing.get("full_name") or clean_email)[:200],
                "country": str(payload.get("country") or existing.get("country") or "AO").upper()[:10],
                "category": cat if payload.get("category") else existing.get("category", "enterprise"),
                "preferred_language": lang if payload.get("preferred_language") else existing.get("preferred_language", "pt"),
                "tags": merged_tags,
            }
            for opt_key in ("organization", "role_title", "phone", "notes"):
                if payload.get(opt_key):
                    update_data[opt_key] = str(payload[opt_key])[:1000]
            if payload.get("summit_interest"):
                update_data["summit_interest"] = True
            if track:
                update_data["summit_track"] = track
            if payload.get("status") in {"active", "unsubscribed", "bounced"}:
                update_data["status"] = payload["status"]
            res = (
                self._client.table(self.CONTACTS_TABLE)
                .update(update_data)
                .eq("id", existing["id"])
                .execute()
            )
            rows = get_rows(res)
            return rows[0] if rows else {**existing, **update_data}

        insert_data: dict[str, Any] = {
            "email": clean_email,
            "full_name": str(payload.get("full_name") or clean_email)[:200],
            "organization": (str(payload["organization"])[:200] if payload.get("organization") else None),
            "role_title": (str(payload["role_title"])[:160] if payload.get("role_title") else None),
            "country": str(payload.get("country") or "AO").upper()[:10],
            "phone": (str(payload["phone"])[:40] if payload.get("phone") else None),
            "category": cat,
            "summit_track": track,
            "summit_interest": bool(payload.get("summit_interest", False)),
            "preferred_language": lang,
            "source": str(payload.get("source") or "admin_manual")[:40],
            "status": str(payload.get("status") or "active")[:24],
            "tags": list(tags_in or []),
            "notes": (str(payload["notes"])[:2000] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        res = self._client.table(self.CONTACTS_TABLE).insert(insert_data).execute()
        rows = get_rows(res)
        return rows[0] if rows else insert_data

    def update_contact(self, contact_id: UUID, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for k in ("full_name", "organization", "role_title", "phone", "notes"):
            if k in patch:
                clean[k] = patch[k]
        if "country" in patch and patch["country"]:
            clean["country"] = str(patch["country"]).upper()[:10]
        if "category" in patch and patch["category"] in VALID_CATEGORIES:
            clean["category"] = patch["category"]
        if "summit_interest" in patch:
            clean["summit_interest"] = bool(patch["summit_interest"])
        if "summit_track" in patch:
            clean["summit_track"] = patch["summit_track"] if patch["summit_track"] in VALID_TRACKS else None
        if "preferred_language" in patch and patch["preferred_language"] in {"pt", "en", "fr"}:
            clean["preferred_language"] = patch["preferred_language"]
        if "status" in patch and patch["status"] in {"active", "unsubscribed", "bounced"}:
            clean["status"] = patch["status"]
        if "tags" in patch and isinstance(patch["tags"], list):
            clean["tags"] = patch["tags"]
        if not clean:
            res = self._client.table(self.CONTACTS_TABLE).select(self._CONTACTS_COLS).eq("id", str(contact_id)).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        res = self._client.table(self.CONTACTS_TABLE).update(clean).eq("id", str(contact_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def delete_contact(self, contact_id: UUID) -> bool:
        res = self._client.table(self.CONTACTS_TABLE).delete().eq("id", str(contact_id)).execute()
        rows = get_rows(res)
        return len(rows) > 0

    def sync_platform_users(self, *, actor_id: UUID | None = None) -> dict[str, Any]:
        users_res = self._client.table("users").select("id,email,full_name,role,is_active").eq("is_active", True).limit(500).execute()
        users = get_rows(users_res)
        role_cat_map = {
            "bank": "bank",
            "financial": "promoter",
            "user": "enterprise",
            "admin": "other",
        }
        synced = 0
        for u in users:
            email = (u.get("email") or "").strip().lower()
            if not email:
                continue
            self.upsert_contact(
                {
                    "email": email,
                    "full_name": u.get("full_name") or email.split("@")[0],
                    "category": role_cat_map.get(str(u.get("role") or "").lower(), "enterprise"),
                    "source": "platform_user",
                    "tags": ["platform_user", f"role:{u.get('role') or 'user'}"],
                },
                created_by=actor_id,
            )
            synced += 1
        return {"synced": synced, "total_users_scanned": len(users)}

    def create_campaign(self, payload: dict[str, Any], *, sent_by: UUID | None = None) -> dict[str, Any]:
        row = {
            "title": str(payload.get("title") or payload.get("subject") or "Campanha")[:200],
            "subject": str(payload.get("subject") or "ViabilizA+ África")[:220],
            "language": str(payload.get("language") or "pt").lower()[:2],
            "segment_category": str(payload.get("segment_category") or "all")[:40],
            "segment_country": str(payload.get("segment_country") or "all")[:16],
            "summit_only": bool(payload.get("summit_only", False)),
            "body_markdown": str(payload.get("body_markdown") or ""),
            "cta_label": (str(payload["cta_label"])[:120] if payload.get("cta_label") else None),
            "cta_url": (str(payload["cta_url"])[:500] if payload.get("cta_url") else None),
            "recipients_total": int(payload.get("recipients_total") or 0),
            "sent_count": int(payload.get("sent_count") or 0),
            "failed_count": int(payload.get("failed_count") or 0),
            "status": str(payload.get("status") or "sent"),
            "sent_by": str(sent_by) if sent_by else None,
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }
        res = self._client.table(self.CAMPAIGNS_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def record_email_log(self, payload: dict[str, Any]) -> None:
        try:
            self._client.table(self.LOGS_TABLE).insert(
                {
                    "campaign_id": str(payload["campaign_id"]) if payload.get("campaign_id") else None,
                    "contact_id": str(payload["contact_id"]) if payload.get("contact_id") else None,
                    "to_email": str(payload.get("to_email") or "")[:200],
                    "subject": str(payload.get("subject") or "")[:220],
                    "status": str(payload.get("status") or "sent"),
                    "error_message": (str(payload["error_message"])[:500] if payload.get("error_message") else None),
                }
            ).execute()
        except Exception:
            pass

    def mark_contact_contacted(self, contact_id: str | None) -> None:
        if not contact_id:
            return
        try:
            self._client.table(self.CONTACTS_TABLE).update(
                {"last_contacted_at": datetime.now(timezone.utc).isoformat()}
            ).eq("id", str(contact_id)).execute()
        except Exception:
            pass

    def list_campaigns(self, *, limit: int = 30, offset: int = 0) -> dict[str, Any]:
        try:
            res = (
                self._client.table(self.CAMPAIGNS_TABLE)
                .select(self._CAMPAIGNS_COLS, count="exact")
                .order("created_at", desc=True)
                .range(offset, offset + limit - 1)
                .execute()
            )
            rows = get_rows(res)
            total = int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_table_error(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def get_overview_metrics(self) -> dict[str, Any]:
        users_total = self._safe_count("users")
        active_users = self._safe_count("users", {"is_active": True})
        projects_total = self._safe_count("projects", is_null="deleted_at")
        reports_total = self._safe_count("generated_reports")
        active_subs = self._safe_count("user_subscriptions", {"status": "active"})
        geo_mapped = self._safe_count("projects", is_null="deleted_at", not_null="company_latitude")

        # Country breakdown across projects
        country_counts: dict[str, int] = {}
        try:
            proj_res = (
                self._client.table("projects")
                .select("country")
                .is_("deleted_at", "null")
                .limit(1000)
                .execute()
            )
            for row in get_rows(proj_res):
                cc = str(row.get("country") or "AO").upper()
                country_counts[cc] = country_counts.get(cc, 0) + 1
        except Exception:
            pass

        contacts_payload = self.list_contacts(limit=500, offset=0)
        campaigns_payload = self.list_campaigns(limit=50, offset=0)
        contacts = contacts_payload["items"]
        campaigns = campaigns_payload["items"]
        migration_required = bool(
            contacts_payload.get("migration_required") or campaigns_payload.get("migration_required")
        )

        by_category: dict[str, int] = {}
        summit_countries: set[str] = set()
        summit_interest_total = 0
        for c in contacts:
            cat = str(c.get("category") or "other")
            by_category[cat] = by_category.get(cat, 0) + 1
            if c.get("summit_interest"):
                summit_interest_total += 1
                if c.get("country"):
                    summit_countries.add(str(c["country"]).upper())

        emails_sent_total = sum(int(cp.get("sent_count") or 0) for cp in campaigns)
        emails_failed_total = sum(int(cp.get("failed_count") or 0) for cp in campaigns)

        return {
            "migration_required": migration_required,
            "platform_kpis": {
                "users_total": users_total,
                "active_users": active_users,
                "projects_total": projects_total,
                "geo_mapped_projects": geo_mapped,
                "reports_generated": reports_total,
                "active_subscriptions": active_subs,
                "countries_with_projects": len(country_counts),
                "projects_by_country": [
                    {"country": k, "count": v}
                    for k, v in sorted(country_counts.items(), key=lambda item: (-item[1], item[0]))
                ],
            },
            "crm_kpis": {
                "contacts_total": contacts_payload["total"],
                "active_contacts": sum(1 for c in contacts if c.get("status") == "active"),
                "summit_leads_total": summit_interest_total,
                "summit_countries_represented": len(summit_countries),
                "campaigns_total": campaigns_payload["total"],
                "emails_sent_total": emails_sent_total,
                "emails_failed_total": emails_failed_total,
                "contacts_by_category": by_category,
            },
            "summit_2028_targets": {
                "participants_target": 500,
                "participants_registered": summit_interest_total,
                "countries_target": 15,
                "countries_reached": len(summit_countries),
                "universities_target": 30,
                "universities_reached": by_category.get("university", 0),
                "investors_target": 50,
                "investors_reached": by_category.get("investor", 0),
                "banks_target": 20,
                "banks_reached": by_category.get("bank", 0),
                "dfis_target": 10,
                "dfis_reached": by_category.get("dfi", 0),
                "enterprises_target": 200,
                "enterprises_reached": by_category.get("enterprise", 0) + by_category.get("promoter", 0),
                "projects_target": 100,
                "projects_prepared": projects_total,
            },
        }
