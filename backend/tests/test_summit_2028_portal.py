"""Testes abrangentes da Fase C: Portal Independente Summit 2028, Scoring 7 Critérios, RBAC & Senhas."""

from __future__ import annotations

from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask

from app.domain.catalog.summit_2028_framework import compute_summit_project_score
from app.domain.enums.user_role import UserRole
from app.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.summit_routes import summit_bp


class _FakeSummitRepo:
    def __init__(self) -> None:
        self.team: list[dict] = []
        self.registrations: list[dict] = []
        self.projects: list[dict] = []
        self.sponsors: list[dict] = []

    def find_team_member_by_email(self, email: str):
        em = (email or "").strip().lower()
        return next((m for m in self.team if m["email"] == em), None)

    def find_team_member_by_id(self, member_id):
        return next((m for m in self.team if m["id"] == str(member_id)), None)

    def list_team_members(self):
        safe = [{k: v for k, v in m.items() if k != "password_hash"} for m in self.team]
        return {"items": safe, "total": len(safe), "migration_required": False}

    def create_team_member(self, payload: dict, *, created_by=None):
        row = {
            "id": str(uuid4()),
            "email": payload["email"],
            "full_name": payload["full_name"],
            "password_hash": payload["password_hash"],
            "summit_role": payload.get("summit_role") or "delegate_operations",
            "permissions": payload.get("permissions") or ["manage_delegates", "view_analytics"],
            "department": payload.get("department"),
            "assigned_tracks": payload.get("assigned_tracks") or ["all"],
            "country": "AO",
            "is_active": True,
        }
        self.team.append(row)
        return {k: v for k, v in row.items() if k != "password_hash"}

    def update_team_member(self, member_id, patch: dict):
        m = self.find_team_member_by_id(member_id)
        if not m:
            return None
        m.update(patch)
        return {k: v for k, v in m.items() if k != "password_hash"}

    def mark_team_login(self, member_id: str) -> None:
        pass

    def list_registrations(self, **_kwargs):
        return {"items": self.registrations, "total": len(self.registrations), "migration_required": False}

    def create_registration(self, payload: dict):
        row = {
            "id": str(uuid4()),
            "badge_code": "VAF28-TEST01",
            "full_name": payload["full_name"],
            "email": payload["email"],
            "country": str(payload.get("country") or "AO").upper(),
            "stakeholder_category": payload.get("stakeholder_category") or "enterprise",
            "pass_type": payload.get("pass_type") or "delegate_paid",
            "summit_track": payload.get("summit_track") or "track_1",
            "fee_usd": 150.0,
            "fee_waived": False,
            "payment_status": "pending",
            "registration_status": "pending",
        }
        self.registrations.append(row)
        return row

    def update_registration(self, reg_id, patch: dict):
        for r in self.registrations:
            if r["id"] == str(reg_id):
                r.update(patch)
                return r
        return None

    def list_projects(self, **_kwargs):
        return {"items": self.projects, "total": len(self.projects), "migration_required": False}

    def create_project_submission(self, payload: dict):
        scored = compute_summit_project_score(payload)
        row = {
            "id": str(uuid4()),
            "submission_code": "PRJ28-TEST01",
            "project_title": payload["project_title"],
            "promoter_name": payload["promoter_name"],
            "promoter_email": payload["promoter_email"],
            "country": str(payload.get("country") or "AO").upper(),
            "summit_track": payload.get("summit_track") or "track_1",
            "capex_usd": float(payload.get("capex_usd") or 0),
            "pipeline_phase": "1_identification",
            "mou_committed_usd": 0.0,
            **scored,
        }
        self.projects.append(row)
        return row

    def evaluate_project_submission(self, sub_id, payload: dict, *, evaluator_id=None):
        for p in self.projects:
            if p["id"] == str(sub_id):
                merged = {**p, **payload}
                scored = compute_summit_project_score(merged)
                p.update(scored)
                for k in ("pipeline_phase", "dataroom_url", "pitch_slot", "mou_committed_usd", "committee_notes"):
                    if k in payload:
                        p[k] = payload[k]
                return p
        return None

    def list_sponsors(self, **_kwargs):
        return {"items": self.sponsors, "total": len(self.sponsors), "migration_required": False}

    def create_sponsor(self, payload: dict):
        row = {
            "id": str(uuid4()),
            "organization_name": payload["organization_name"],
            "contact_email": payload["contact_email"],
            "country": str(payload.get("country") or "AO").upper(),
            "tier": payload.get("tier") or "gold",
            "pledged_usd": 10000.0,
            "paid_usd": 0.0,
            "status": "prospect",
        }
        self.sponsors.append(row)
        return row

    def update_sponsor(self, sponsor_id, patch: dict):
        for s in self.sponsors:
            if s["id"] == str(sponsor_id):
                s.update(patch)
                return s
        return None

    def get_summit_dashboard_summary(self):
        return {
            "migration_required": False,
            "kpis": {
                "delegates_total": len(self.registrations),
                "delegates_approved": 0,
                "delegates_checked_in": 0,
                "countries_represented": 1,
                "projects_total": len(self.projects),
                "projects_cat_a": sum(1 for p in self.projects if p["maturity_category"] == "A"),
                "projects_cat_b": sum(1 for p in self.projects if p["maturity_category"] == "B"),
                "projects_cat_c": sum(1 for p in self.projects if p["maturity_category"] == "C"),
                "pipeline_capex_usd": sum(p["capex_usd"] for p in self.projects),
                "mou_committed_usd": 0.0,
                "sponsors_count": len(self.sponsors),
                "sponsors_pledged_usd": 10000.0,
                "sponsors_paid_usd": 0.0,
                "tickets_collected_usd": 0.0,
                "total_revenue_realized_usd": 0.0,
                "team_members_count": len(self.team),
            },
        }


class TestSummit2028Portal(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = _FakeSummitRepo()
        self.app = Flask(__name__)
        self.current_role: UserRole | None = None

        @self.app.before_request
        def _inject_saas_user():
            from flask import g
            if self.current_role is not None:
                g.current_user = SimpleNamespace(
                    id=uuid4(),
                    email="admin@viabiliza-africa.com",
                    full_name="SaaS Admin",
                    role=self.current_role,
                )
            else:
                g.current_user = None

        summit_bp.container = SimpleNamespace(  # type: ignore[attr-defined]
            summit_repository=self.repo,
            password_hasher=BcryptPasswordHasher(),
            config=SimpleNamespace(JWT_SECRET_KEY="summit-test-secret-key-min-32-chars", JWT_ALGORITHM="HS256"),
        )
        self.app.register_blueprint(summit_bp)
        register_error_handlers(self.app)
        self.client = self.app.test_client()

    def test_7_criteria_weighted_scoring_and_categories(self):
        cat_a = compute_summit_project_score(
            {
                "score_financial_25": 90,
                "score_technical_15": 80,
                "score_market_15": 80,
                "score_employment_15": 85,
                "score_regional_10": 75,
                "score_esg_10": 80,
                "score_governance_10": 80,
            }
        )
        self.assertGreaterEqual(cat_a["weighted_score"], 75.0)
        self.assertEqual(cat_a["maturity_category"], "A")

        cat_c = compute_summit_project_score({"score_financial_25": 40, "score_technical_15": 30})
        self.assertEqual(cat_c["maturity_category"], "C")

    def test_independent_summit_staff_auth_and_scoped_rbac(self):
        # 1. Submissões públicas sem login
        pub_reg = self.client.post(
            "/api/v1/summit/public/register",
            json={"full_name": "Kofi Mensah", "email": "kofi@ghana.gh", "country": "GH"},
        )
        self.assertEqual(pub_reg.status_code, 201)

        pub_prj = self.client.post(
            "/api/v1/summit/public/submit-project",
            json={
                "project_title": "Corredor Ferroviário Lobito Agro Hub",
                "promoter_name": "Ana Bastos",
                "promoter_email": "ana@agrohub.ao",
                "country": "AO",
                "summit_track": "track_2",
                "capex_usd": 12000000,
            },
        )
        self.assertEqual(pub_prj.status_code, 201)
        sub_id = pub_prj.get_json()["item"]["id"]

        # 2. Acesso sem credencial bloqueado (401)
        unauth = self.client.get("/api/v1/summit/team")
        self.assertEqual(unauth.status_code, 401)

        # 3. SaaS Admin cria gestor do Comité de Investimento com senha própria
        self.current_role = UserRole.ADMIN
        created = self.client.post(
            "/api/v1/summit/team",
            json={
                "email": "comite@summit.viabiliza-africa.com",
                "full_name": "Presidente Comité Técnico",
                "password": "SummitPassword#2028",
                "summit_role": "investment_committee",
                "permissions": ["evaluate_projects", "manage_datarooms", "view_analytics"],
            },
        )
        self.assertEqual(created.status_code, 201)

        # 4. Gestor faz login independente (sem SaaS session) e recebe X-Summit-Token
        self.current_role = None
        login = self.client.post(
            "/api/v1/summit/auth/login",
            json={"email": "comite@summit.viabiliza-africa.com", "password": "SummitPassword#2028"},
        )
        self.assertEqual(login.status_code, 200)
        summit_token = login.get_json()["summit_token"]

        # 5. Gestor do Comité NÃO pode gerir equipas nem patrocínios (403)
        forbidden_team = self.client.get("/api/v1/summit/team", headers={"X-Summit-Token": summit_token})
        self.assertEqual(forbidden_team.status_code, 403)

        # 6. Gestor do Comité PODE avaliar o projecto nos 7 critérios e classificar como Categoria A
        evaluated = self.client.patch(
            f"/api/v1/summit/projects/{sub_id}/evaluate",
            headers={"X-Summit-Token": summit_token},
            json={
                "score_financial_25": 88,
                "score_technical_15": 82,
                "score_market_15": 84,
                "score_employment_15": 80,
                "score_regional_10": 90,
                "score_esg_10": 85,
                "score_governance_10": 80,
                "pipeline_phase": "5_investor_prep",
                "dataroom_url": "https://dataroom.viabiliza-africa.com/lobito-agro",
                "mou_committed_usd": 3500000,
            },
        )
        self.assertEqual(evaluated.status_code, 200)
        ev_item = evaluated.get_json()["item"]
        self.assertEqual(ev_item["maturity_category"], "A")
        self.assertGreaterEqual(ev_item["weighted_score"], 80.0)


if __name__ == "__main__":
    unittest.main()
