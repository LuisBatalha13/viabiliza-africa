"""Testes unitários e de integração de rotas para Marketing e Relações & Viabiliza+Africa Summit 2028."""

from __future__ import annotations

from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask

from app.domain.enums.user_role import UserRole
from app.infrastructure.email.templates import render_marketing_campaign_email
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.marketing_routes import marketing_bp


class _FakeMarketingRepo:
    def __init__(self) -> None:
        self.contacts: list[dict] = []
        self.campaigns: list[dict] = []
        self.logs: list[dict] = []

    def list_contacts(
        self,
        *,
        category=None,
        country=None,
        status=None,
        summit_only=False,
        search=None,
        limit=80,
        offset=0,
    ):
        items = list(self.contacts)
        if category and category != "all":
            items = [c for c in items if c.get("category") == category]
        if country and country != "all":
            items = [c for c in items if c.get("country") == country]
        if status and status != "all":
            items = [c for c in items if c.get("status") == status]
        if summit_only:
            items = [c for c in items if c.get("summit_interest")]
        if search:
            term = search.lower()
            items = [c for c in items if term in (c.get("full_name", "") + c.get("email", "")).lower()]
        return {"items": items[offset : offset + limit], "total": len(items), "migration_required": False}

    def find_contact_by_email(self, email: str):
        em = (email or "").strip().lower()
        return next((c for c in self.contacts if c["email"] == em), None)

    def upsert_contact(self, payload: dict, *, created_by=None):
        em = str(payload["email"]).strip().lower()
        existing = self.find_contact_by_email(em)
        if existing:
            existing.update(
                {
                    "full_name": payload.get("full_name") or existing["full_name"],
                    "summit_interest": bool(payload.get("summit_interest") or existing.get("summit_interest")),
                    "summit_track": payload.get("summit_track") or existing.get("summit_track"),
                }
            )
            return existing
        row = {
            "id": str(uuid4()),
            "email": em,
            "full_name": payload["full_name"],
            "organization": payload.get("organization"),
            "role_title": payload.get("role_title"),
            "country": str(payload.get("country") or "AO").upper(),
            "phone": payload.get("phone"),
            "category": payload.get("category") or "enterprise",
            "summit_track": payload.get("summit_track"),
            "summit_interest": bool(payload.get("summit_interest", False)),
            "preferred_language": payload.get("preferred_language") or "pt",
            "source": payload.get("source") or "admin_manual",
            "status": payload.get("status") or "active",
            "tags": payload.get("tags") or [],
            "notes": payload.get("notes"),
        }
        self.contacts.append(row)
        return row

    def update_contact(self, contact_id, patch: dict):
        for c in self.contacts:
            if c["id"] == str(contact_id):
                c.update(patch)
                return c
        return None

    def delete_contact(self, contact_id) -> bool:
        before = len(self.contacts)
        self.contacts = [c for c in self.contacts if c["id"] != str(contact_id)]
        return len(self.contacts) < before

    def sync_platform_users(self, *, actor_id=None):
        return {"synced": 2, "total_users_scanned": 2}

    def create_campaign(self, payload: dict, *, sent_by=None):
        row = {"id": str(uuid4()), **payload}
        self.campaigns.append(row)
        return row

    def record_email_log(self, payload: dict):
        self.logs.append(payload)

    def mark_contact_contacted(self, contact_id):
        pass

    def list_campaigns(self, *, limit=30, offset=0):
        return {"items": self.campaigns[offset : offset + limit], "total": len(self.campaigns), "migration_required": False}

    def get_overview_metrics(self):
        return {
            "migration_required": False,
            "platform_kpis": {"users_total": 10, "active_users": 8, "projects_total": 14, "geo_mapped_projects": 6, "reports_generated": 22, "active_subscriptions": 4, "countries_with_projects": 5, "projects_by_country": [{"country": "AO", "count": 9}]},
            "crm_kpis": {"contacts_total": len(self.contacts), "active_contacts": len(self.contacts), "summit_leads_total": sum(1 for c in self.contacts if c["summit_interest"]), "summit_countries_represented": 2, "campaigns_total": len(self.campaigns), "emails_sent_total": sum(c.get("sent_count", 0) for c in self.campaigns), "emails_failed_total": 0, "contacts_by_category": {}},
            "summit_2028_targets": {"participants_target": 500, "participants_registered": len(self.contacts), "countries_target": 15, "countries_reached": 2, "universities_target": 30, "universities_reached": 1, "investors_target": 50, "investors_reached": 2, "banks_target": 20, "banks_reached": 1, "dfis_target": 10, "dfis_reached": 1, "enterprises_target": 200, "enterprises_reached": 3, "projects_target": 100, "projects_prepared": 14},
        }


class _FakeEmailService:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send_marketing_email(self, to_email: str, *, full_name: str, subject: str, body_text: str, cta_label=None, cta_url=None, lang="pt") -> str:
        self.sent.append({"to": to_email, "name": full_name, "subject": subject, "lang": lang})
        return "sent"


class TestMarketingAndSummit2028(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = _FakeMarketingRepo()
        self.email = _FakeEmailService()
        self.app = Flask(__name__)
        self.current_role = UserRole.ADMIN

        @self.app.before_request
        def _inject_user():
            from flask import g, request
            if request.headers.get("X-Anon") == "1":
                g.current_user = None
            else:
                g.current_user = SimpleNamespace(id=uuid4(), role=self.current_role, is_active=True)

        marketing_bp.container = SimpleNamespace(marketing_repository=self.repo, email_service=self.email)  # type: ignore[attr-defined]
        self.app.register_blueprint(marketing_bp)
        register_error_handlers(self.app)
        self.client = self.app.test_client()

    def test_marketing_email_template_trilingual_pt_en_fr(self):
        for lang, expected_phrase in (
            ("pt", "COMUNICAÇÃO INSTITUCIONAL"),
            ("en", "INSTITUTIONAL RELATIONS"),
            ("fr", "RELATIONS INSTITUTIONNELLES"),
        ):
            txt, html = render_marketing_campaign_email(
                full_name="Dr. João Silva",
                subject="Viabiliza+Africa Summit 2028",
                body_text="Convite para participação estratégica.",
                cta_label="Aceder ao Portal",
                cta_url="https://www.viabiliza-africa.com/#summit-2028",
                lang=lang,
            )
            self.assertIn("João Silva", txt)
            self.assertIn(expected_phrase, html)
            self.assertIn("https://www.viabiliza-africa.com/#summit-2028", html)

    def test_public_summit_interest_and_admin_crm_campaign_flow(self):
        info = self.client.get("/api/v1/marketing/summit-2028/public-info", headers={"X-Anon": "1"})
        self.assertEqual(info.status_code, 200)
        self.assertEqual(len(info.get_json()["tracks"]), 4)

        lead = self.client.post(
            "/api/v1/marketing/summit-interest",
            headers={"X-Anon": "1"},
            json={
                "full_name": "Aminata Sow",
                "email": "aminata@fonsis.sn",
                "organization": "FONSIS Sénégal",
                "country": "SN",
                "category": "investor",
                "summit_track": "track_1",
                "preferred_language": "fr",
            },
        )
        self.assertEqual(lead.status_code, 201)
        self.assertTrue(lead.get_json()["registered_for_summit_2028"])

        # Segurança RBAC: utilizador comum não pode aceder /admin/marketing/*
        self.current_role = UserRole.USER
        forbidden = self.client.get("/api/v1/admin/marketing/overview")
        self.assertEqual(forbidden.status_code, 403)

        # Admin pode ver métricas, listar contactos e enviar campanha segmentada FR
        self.current_role = UserRole.ADMIN
        ov = self.client.get("/api/v1/admin/marketing/overview")
        self.assertEqual(ov.status_code, 200)
        self.assertEqual(ov.get_json()["crm_kpis"]["summit_leads_total"], 1)

        sent = self.client.post(
            "/api/v1/admin/marketing/campaigns/send",
            json={
                "title": "Invitation Investor SN",
                "subject": "Viabiliza+Africa Summit 2028",
                "body_markdown": "Bienvenue au Sommet Pan-Africain 2028.",
                "language": "fr",
                "segment_category": "investor",
                "segment_country": "SN",
                "summit_only": True,
            },
        )
        self.assertEqual(sent.status_code, 201)
        self.assertEqual(sent.get_json()["summary"]["sent_count"], 1)
        self.assertEqual(len(self.email.sent), 1)
        self.assertEqual(self.email.sent[0]["lang"], "fr")


if __name__ == "__main__":
    unittest.main()
