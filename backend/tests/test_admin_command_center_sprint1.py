"""Testes do Sprint 1 — Command Center Administrativo Multi-Direcção & Multi-País, RBAC Delegado, Agenda/Gantt, Excel, Alertas, Finanças Internas e RH."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import UUID, uuid4

from app import create_app
from app.application.interfaces.token_service import TokenPayload
from app.application.services.admin_scope_service import AdminScopeService
from app.config import Config
from app.domain.catalog.admin_command_catalog import (
    ADMIN_DEPARTMENTS,
    ANGOLA_2027_AGENDA_EVENTS,
    INTERNAL_FINANCE_CATEGORIES,
    PRIORITY_ANGOLA_INSTITUTIONS,
)
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError
from app.domain.services.agenda_excel_service import (
    build_agenda_template_xlsx,
    parse_agenda_xlsx,
)
from app.infrastructure.supabase.command_center_repository import (
    SupabaseCommandCenterRepository,
)


class _MemCommandRepo(SupabaseCommandCenterRepository):
    """Repositório em memória que reaproveita lógica de domínio/alertas do repo real."""

    def __init__(self) -> None:
        self._client = None  # type: ignore[assignment]
        self.assignments: list[dict] = []
        self.events: list[dict] = []
        self.finance: list[dict] = []
        self.hr: list[dict] = []

    def list_assignments(self, *, user_id=None, department=None):
        rows = list(self.assignments)
        if user_id:
            rows = [r for r in rows if str(r.get("user_id")) == str(user_id)]
        if department:
            rows = [r for r in rows if r.get("department") == department]
        return {"items": rows, "total": len(rows), "migration_required": False}

    def list_for_user(self, user_id):
        return [r for r in self.assignments if str(r.get("user_id")) == str(user_id) and r.get("is_active", True)]

    def upsert_assignment(self, payload, *, assigned_by=None):
        row = {
            "id": str(uuid4()),
            "user_id": str(payload["user_id"]),
            "department": payload["department"],
            "country_scope": payload.get("country_scope") or ["ALL"],
            "access_level": payload.get("access_level") or "operator",
            "job_title": payload.get("job_title"),
            "is_active": bool(payload.get("is_active", True)),
            "assigned_by": str(assigned_by) if assigned_by else None,
        }
        self.assignments = [
            r for r in self.assignments if not (r["user_id"] == row["user_id"] and r["department"] == row["department"])
        ]
        self.assignments.append(row)
        return row

    def list_events(self, *, country=None, department=None, confirmation_status=None, limit=300):
        rows = list(self.events)
        if country and country.upper() != "ALL":
            rows = [r for r in rows if str(r.get("country") or "AO").upper() == country.upper()]
        if department:
            rows = [r for r in rows if r.get("department") == department]
        if confirmation_status:
            rows = [r for r in rows if r.get("confirmation_status") == confirmation_status]
        return {"items": rows[:limit], "total": len(rows), "migration_required": False}

    def get_event(self, event_id):
        for r in self.events:
            if str(r.get("id")) == str(event_id):
                return r
        return None

    def create_event(self, payload, *, created_by=None):
        ev = {
            "id": str(uuid4()),
            **payload,
            "country": str(payload.get("country") or "AO").upper(),
            "confirmation_status": payload.get("confirmation_status") or "planned",
            "alert_days_before": int(payload.get("alert_days_before") or 3),
        }
        self.events.append(ev)
        return ev

    def set_confirmation_status(self, event_id, *, status, actor_id, actor_name, note=None, meeting_datetime=None, location_or_link=None):
        ev = self.get_event(event_id)
        if ev is None:
            return None
        ev["confirmation_status"] = status
        ev["confirmed_by"] = str(actor_id)
        ev["confirmed_by_name"] = actor_name
        ev["confirmed_at"] = datetime.now(timezone.utc).isoformat()
        if note is not None:
            ev["confirmation_note"] = note
        if meeting_datetime is not None:
            ev["meeting_datetime"] = meeting_datetime
        if location_or_link is not None:
            ev["location_or_link"] = location_or_link
        return ev

    def list_finance_entries(self, *, country=None, category=None, status=None, limit=250):
        rows = list(self.finance)
        if country and country.upper() != "ALL":
            rows = [r for r in rows if str(r.get("country") or "AO").upper() == country.upper()]
        if category:
            rows = [r for r in rows if r.get("category") == category]
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return {"items": rows[:limit], "total": len(rows), "migration_required": False}

    def create_finance_entry(self, payload, *, created_by=None):
        from app.infrastructure.supabase.command_center_repository import _to_usd

        amt = float(payload.get("amount") or 0.0)
        ccy = str(payload.get("currency") or "AOA").upper()
        row = {
            "id": str(uuid4()),
            "country": str(payload.get("country") or "AO").upper(),
            "entry_type": payload.get("entry_type") or "expense",
            "category": payload.get("category") or "misc",
            "vendor_name": payload["vendor_name"],
            "description": payload["description"],
            "amount": amt,
            "currency": ccy,
            "amount_usd": _to_usd(amt, ccy),
            "status": payload.get("status") or "pending",
        }
        self.finance.append(row)
        return row

    def list_hr_staff(self, *, country=None, department=None, status=None, limit=250):
        rows = list(self.hr)
        if country and country.upper() != "ALL":
            rows = [r for r in rows if str(r.get("country") or "AO").upper() == country.upper()]
        return {"items": rows[:limit], "total": len(rows), "migration_required": False}

    def create_hr_staff(self, payload, *, created_by=None):
        from app.infrastructure.supabase.command_center_repository import _to_usd

        sal = float(payload.get("monthly_salary") or 0.0)
        ccy = str(payload.get("currency") or "AOA").upper()
        row = {
            "id": str(uuid4()),
            "country": str(payload.get("country") or "AO").upper(),
            "full_name": payload["full_name"],
            "email": payload["email"],
            "department": payload.get("department") or "executive",
            "role_title": payload["role_title"],
            "monthly_salary": sal,
            "currency": ccy,
            "salary_usd": _to_usd(sal, ccy),
            "status": payload.get("status") or "active",
        }
        self.hr.append(row)
        return row


class _MemPartnersRepo:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def list_partnerships(self, *, country=None, status=None, partner_type=None, priority_tier=None, search=None, limit=300):
        rows = list(self.items)
        if country and country.upper() != "ALL":
            rows = [r for r in rows if str(r.get("country") or "AO").upper() == country.upper()]
        return {"items": rows[:limit], "total": len(rows), "migration_required": False}

    def create_partnership(self, payload, *, created_by=None):
        row = {"id": str(uuid4()), **payload}
        self.items.append(row)
        return row

    def update_partnership(self, pid, patch):
        for r in self.items:
            if str(r.get("id")) == str(pid):
                r.update(patch)
                return r
        return None


class TestAdminCommandCenterSprint1(unittest.TestCase):
    def test_strategic_angola_catalog_and_idempotent_seeding(self):
        acronyms = {i["acronym"] for i in PRIORITY_ANGOLA_INSTITUTIONS}
        self.assertEqual(len(PRIORITY_ANGOLA_INSTITUTIONS), 25)
        self.assertTrue(
            {
                "OCPCA", "OEA", "CCIA", "AIPEX", "CCIGPMA", "AIA", "ISPTEC", "UAN", "UCAN", "UMA", "UPRA",
                "BNA", "BFA", "BAI", "BIC", "ATLANTICO", "SBA", "BDA", "FADA", "FACRA", "BODIVA", "INE",
                "OEANG", "LUSIADA", "SADC-DFRC",
            }.issubset(acronyms),
        )
        ocpca = next(i for i in PRIORITY_ANGOLA_INSTITUTIONS if i["acronym"] == "OCPCA")
        self.assertEqual(ocpca["contact_email"], "secretariado@ocpcangola.org")
        self.assertIn("+244 928 190 652", ocpca["contact_phone"])
        self.assertIn("Edifício Goya", ocpca["address"])

        oea = next(i for i in PRIORITY_ANGOLA_INSTITUTIONS if i["acronym"] == "OEA")
        self.assertEqual(oea["contact_email"], "secretaria.geral@ordemeconomistas.ao")
        self.assertIn("ordemeconomistas.ao", oea["website_url"])

        opening_priority = {e["institution_acronym"] for e in ANGOLA_2027_AGENDA_EVENTS if e.get("is_opening_priority")}
        self.assertTrue({"OCPCA", "OEA", "CCIA"}.issubset(opening_priority))
        self.assertGreaterEqual(len(ADMIN_DEPARTMENTS), 8)
        cat_ids = {c["id"] for c in INTERNAL_FINANCE_CATEGORIES}
        self.assertTrue({"hosting", "ai_licenses", "internet", "water_energy", "misc"}.issubset(cat_ids))

        cc_repo = _MemCommandRepo()
        p_repo = _MemPartnersRepo()
        first = cc_repo.seed_priority_institutions_and_agenda(p_repo, created_by=uuid4())
        self.assertEqual(first["institutions_added"], 25)
        self.assertEqual(first["events_added"], len(ANGOLA_2027_AGENDA_EVENTS))

        # Segunda execução é 100% idempotente (zero duplicados)
        second = cc_repo.seed_priority_institutions_and_agenda(p_repo, created_by=uuid4())
        self.assertEqual(second["institutions_added"], 0)
        self.assertEqual(second["events_added"], 0)

    def test_departmental_and_country_scoped_rbac(self):
        cc_repo = _MemCommandRepo()
        scope_svc = AdminScopeService(cc_repo)

        super_admin = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, is_active=True)
        fin_namibia_user = SimpleNamespace(id=uuid4(), role=UserRole.USER, is_active=True)
        plain_user = SimpleNamespace(id=uuid4(), role=UserRole.USER, is_active=True)

        cc_repo.upsert_assignment(
            {
                "user_id": fin_namibia_user.id,
                "department": "finance",
                "country_scope": ["NA"],
                "access_level": "operator",
                "job_title": "Gestor Financeiro Namíbia",
            }
        )

        # Super Admin tem tudo
        self.assertTrue(scope_svc.resolve_scope(super_admin)["is_super_admin"])
        self.assertTrue(scope_svc.has_department_access(super_admin, "hr", min_level="director", country="NA"))

        # Gestor Financeiro da Namíbia só acede a Finanças + País NA até nível operator
        self.assertTrue(scope_svc.has_department_access(fin_namibia_user, "finance", min_level="operator", country="NA"))
        self.assertFalse(scope_svc.has_department_access(fin_namibia_user, "finance", min_level="director", country="NA"))
        self.assertFalse(scope_svc.has_department_access(fin_namibia_user, "finance", min_level="viewer", country="AO"))
        self.assertFalse(scope_svc.has_department_access(fin_namibia_user, "hr", min_level="viewer", country="NA"))
        with self.assertRaises(AuthorizationError):
            scope_svc.ensure_access(fin_namibia_user, "finance", min_level="operator", country="AO")

        self.assertFalse(scope_svc.resolve_scope(plain_user)["has_admin_access"])

    def test_agenda_excel_template_roundtrip_alerts_and_finance_hr_summaries(self):
        xlsx = build_agenda_template_xlsx(country="NA")
        parsed = parse_agenda_xlsx(xlsx, default_country="NA")
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["country"], "NA")
        self.assertEqual(parsed[0]["institution_acronym"], "OCPCA")
        self.assertEqual(parsed[1]["confirmation_status"], "confirmed")

        with self.assertRaises(ValidationError):
            parse_agenda_xlsx(b"")

        # Alertas de eventos próximos + Confirmação / Desconfirmação
        cc_repo = _MemCommandRepo()
        today = date(2027, 1, 10)
        ev = cc_repo.create_event(
            {
                "country": "AO",
                "institution_acronym": "OCPCA",
                "institution_name": "OCPCA",
                "title": "Reunião 1",
                "start_date": (today + timedelta(days=2)).isoformat(),
                "end_date": (today + timedelta(days=4)).isoformat(),
                "confirmation_status": "awaiting_confirmation",
                "alert_days_before": 5,
                "is_opening_priority": True,
            }
        )
        alerts = cc_repo.list_upcoming_alerts(country="AO", horizon_days=7, reference_date=today)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["urgency"], "urgent_48h")

        uid = uuid4()
        confirmed = cc_repo.set_confirmation_status(
            ev["id"], status="confirmed", actor_id=uid, actor_name="Luis Batalha", note="Confirmado com Secretariado"
        )
        self.assertEqual(confirmed["confirmation_status"], "confirmed")
        unconfirmed = cc_repo.set_confirmation_status(
            ev["id"], status="unconfirmed", actor_id=uid, actor_name="Luis Batalha", note="Remarcado"
        )
        self.assertEqual(unconfirmed["confirmation_status"], "unconfirmed")

        # Finanças Internas (AI, Hosting, Internet, Água) + RH Multi-País
        cc_repo.create_finance_entry(
            {"country": "AO", "category": "hosting", "vendor_name": "Vercel & Render", "description": "Cloud Prod", "amount": 100.0, "currency": "USD", "status": "paid"}
        )
        cc_repo.create_finance_entry(
            {"country": "AO", "category": "ai_licenses", "vendor_name": "OpenAI / Gemini", "description": "AI APIs", "amount": 91500.0, "currency": "AOA", "status": "pending"}
        )
        fin_sum = cc_repo.summarize_finance(country="AO")
        self.assertEqual(fin_sum["paid_expenses_usd"], 100.0)
        self.assertEqual(fin_sum["pending_expenses_usd"], 100.0)

        cc_repo.create_hr_staff(
            {"country": "NA", "full_name": "Helena Shikongo", "email": "helena@viabiliza-africa.com", "department": "partnerships", "role_title": "Country Lead Namibia", "monthly_salary": 18200.0, "currency": "NAD"}
        )
        hr_na = cc_repo.summarize_hr(country="NA")
        self.assertEqual(hr_na["active_headcount"], 1)
        self.assertEqual(hr_na["monthly_payroll_usd"], 1000.0)

    def test_command_center_routes_enforce_departmental_rbac_and_country_scope(self):
        cfg = Config(
            FLASK_ENV="development",
            SECRET_KEY="test-secret-cc",
            JWT_SECRET_KEY="jwt-secret-cc",
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-service-role-key",
        )
        fin_user_id = uuid4()
        fin_user = SimpleNamespace(
            id=fin_user_id,
            email="fin.na@viabiliza-africa.com",
            full_name="Gestor Financeiro NA",
            role=UserRole.USER,
            is_active=True,
        )
        cc_repo = _MemCommandRepo()
        p_repo = _MemPartnersRepo()
        cc_repo.upsert_assignment(
            {
                "user_id": fin_user_id,
                "department": "finance",
                "country_scope": ["NA"],
                "access_level": "operator",
                "job_title": "Finance Manager Namibia",
            }
        )

        with patch("app.di.container.create_supabase_client", return_value=SimpleNamespace()), patch(
            "app.di.container.SupabaseUserRepository.find_by_id",
            side_effect=lambda uid: fin_user if str(uid) == str(fin_user_id) else None,
        ):
            app = create_app(cfg)
            container = app.extensions["container"]
            container.command_center_repository = cc_repo
            container.partnerships_repository = p_repo
            container.admin_scope_service = AdminScopeService(cc_repo)

            token = container.token_service.create_access_token(
                TokenPayload(user_id=fin_user_id, email=fin_user.email, role=UserRole.USER.value)
            )
            headers = {"Authorization": f"Bearer {token}"}

            client = app.test_client()
            # my-scope devolve escopo NA/finance
            r_scope = client.get("/api/v1/admin/command/my-scope", headers=headers)
            self.assertEqual(r_scope.status_code, 200, r_scope.get_data(as_text=True))
            body_scope = r_scope.get_json()
            self.assertTrue(body_scope["has_admin_access"])
            self.assertEqual(body_scope["countries"], ["NA"])
            self.assertEqual(body_scope["departments"], ["finance"])

            # Pode criar despesa na Namíbia (NA)
            r_ok = client.post(
                "/api/v1/admin/command/finance",
                headers=headers,
                json={"country": "NA", "category": "internet", "vendor_name": "Telecom Namibia", "description": "Fibra Windhoek", "amount": 1820, "currency": "NAD"},
            )
            self.assertEqual(r_ok.status_code, 201, r_ok.get_data(as_text=True))

            # Bloqueado (403) ao tentar lançar em Angola (AO) ou aceder a RH ou aprovar (director)
            r_wrong_country = client.post(
                "/api/v1/admin/command/finance",
                headers=headers,
                json={"country": "AO", "category": "water_energy", "vendor_name": "EPAL", "description": "Água Luanda", "amount": 50000, "currency": "AOA"},
            )
            self.assertEqual(r_wrong_country.status_code, 403)

            r_wrong_dept = client.get("/api/v1/admin/command/hr?country=NA", headers=headers)
            self.assertEqual(r_wrong_dept.status_code, 403)


if __name__ == "__main__":
    unittest.main()
