import unittest
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from app.application.use_cases.office.office_use_cases import (
    AdminListOfficesUseCase,
    ArchiveOfficeClientUseCase,
    CreateOfficeClientUseCase,
    GetOfficeClientUseCase,
    GetOfficeDashboardUseCase,
    ListOfficeClientsUseCase,
    OfficeAccessPolicy,
    SyncOfficeClientsFromProjectsUseCase,
    UpdateOfficeClientUseCase,
)
from app.domain.entities.office_client_company import OfficeClientCompany
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ConflictError


class _InMemoryUsers:
    def __init__(self, users):
        self._by_id = {u.id: u for u in users}

    def find_by_id(self, uid):
        return self._by_id.get(uid)

    def find_all(self, *, role=None, limit=100, offset=0):
        rows = list(self._by_id.values())
        if role is not None:
            rows = [u for u in rows if u.role == role]
        return rows[offset : offset + limit]


class _InMemoryClients:
    def __init__(self):
        self._items = {}

    def create(self, *, owner_id, **fields):
        now = datetime.now(timezone.utc)
        cid = uuid4()
        obj = OfficeClientCompany(
            id=cid,
            owner_id=owner_id,
            company_name=fields["company_name"],
            company_tax_id=fields.get("company_tax_id"),
            promoter_type=fields.get("promoter_type") or "private_corporate",
            sector=fields.get("sector"),
            country=fields.get("country") or "AO",
            currency=fields.get("currency") or "AOA",
            company_province=fields.get("company_province"),
            company_municipality=fields.get("company_municipality"),
            company_address=fields.get("company_address"),
            company_activity=fields.get("company_activity"),
            company_phone=fields.get("company_phone"),
            company_email=fields.get("company_email"),
            company_website=fields.get("company_website"),
            rep_full_name=fields.get("rep_full_name"),
            rep_email=fields.get("rep_email"),
            rep_id_number=fields.get("rep_id_number"),
            rep_phone=fields.get("rep_phone"),
            rep_role=fields.get("rep_role"),
            notes=fields.get("notes"),
            status=fields.get("status") or "active",
            created_at=now,
            updated_at=now,
        )
        self._items[cid] = obj
        return obj

    def find_by_id(self, client_id):
        return self._items.get(client_id)

    def find_by_owner(self, owner_id, *, include_archived=False):
        rows = [c for c in self._items.values() if c.owner_id == owner_id]
        if not include_archived:
            rows = [c for c in rows if c.status == "active"]
        return rows

    def find_by_owner_and_tax_id(self, owner_id, company_tax_id):
        target = (company_tax_id or "").strip().lower()
        for c in self._items.values():
            if c.owner_id == owner_id and c.status == "active" and (c.company_tax_id or "").strip().lower() == target:
                return c
        return None

    def update(self, client_id, **fields):
        obj = self._items[client_id]
        for k, v in fields.items():
            setattr(obj, k, v)
        obj.updated_at = datetime.now(timezone.utc)
        return obj

    def count_by_owner(self, owner_id):
        return len(self.find_by_owner(owner_id))


class _InMemoryProjects:
    def __init__(self, rows):
        self._rows = {r.id: r for r in rows}

    def find_all(self, filters, *, limit=200, offset=0):
        rows = [r for r in self._rows.values() if filters.owner_id is None or r.owner_id == filters.owner_id]
        return rows[offset : offset + limit]

    def update(self, project_id, **fields):
        row = self._rows[project_id]
        for k, v in fields.items():
            if v is not None:
                setattr(row, k, v)
        return row


class _StubOffice:
    def find_by_owner(self, owner_id, *, include_archived=False):
        return []

    def list_all_summaries(self, *, limit=500):
        return []

    def count_by_owner(self, owner_id):
        return 0


class _StubShares:
    def count_by_projects(self, project_ids):
        return {}


class TestOfficeClientCompanies(unittest.TestCase):
    def setUp(self):
        self.admin = SimpleNamespace(
            id=uuid4(),
            role=UserRole.ADMIN,
            is_active=True,
            full_name="Admin Office",
            email="admin@viabiliza-africa.com",
        )
        self.analyst = SimpleNamespace(
            id=uuid4(),
            role=UserRole.FINANCIAL,
            is_active=True,
            full_name="Analista Financeiro",
            email="analista@viabiliza-africa.com",
        )
        now = datetime.now(timezone.utc)
        self.proj1 = SimpleNamespace(
            id=uuid4(),
            owner_id=self.admin.id,
            name="Fazenda Namibe",
            company_name="Agro Sul, Lda",
            company_tax_id="5401234567",
            sector=ProjectSector.AGRICULTURE,
            country=Country("AO"),
            currency=Currency.AOA,
            investment_amount=Decimal("25000000"),
            status=ProjectStatus.APPROVED,
            promoter_type="private_corporate",
            client_company_id=None,
            company_province="Namibe",
            company_municipality="Mocamedes",
            company_address="Zona Agricola",
            company_activity="Agricultura",
            company_phone="923000111",
            company_email="contato@agrosul.ao",
            company_website=None,
            rep_full_name="Joao Silva",
            rep_email="joao@agrosul.ao",
            rep_id_number="006151112LA041",
            rep_phone="923000222",
            rep_role="Gerente",
            updated_at=now,
        )
        self.users = _InMemoryUsers([self.admin, self.analyst])
        self.clients = _InMemoryClients()
        self.projects = _InMemoryProjects([self.proj1])
        self.policy = OfficeAccessPolicy()

    def test_admin_defaults_to_own_office_and_sees_clients_and_projects(self):
        dash_uc = GetOfficeDashboardUseCase(
            self.users,
            self.projects,
            _StubShares(),
            _StubOffice(),
            self.policy,
            self.clients,
        )
        dash = dash_uc.execute(actor_id=self.admin.id)
        self.assertEqual(dash["owner"]["id"], str(self.admin.id))
        self.assertEqual(dash["stats"]["projects_count"], 1)
        self.assertEqual(dash["stats"]["unlinked_companies_count"], 1)

        admin_list = AdminListOfficesUseCase(self.users, _StubOffice(), self.projects).execute(
            actor_id=self.admin.id
        )
        owner_ids = {r["owner_id"] for r in admin_list["items"]}
        self.assertIn(str(self.admin.id), owner_ids)
        self.assertIn(str(self.analyst.id), owner_ids)

    def test_client_company_crud_sync_and_nif_dedup(self):
        create_uc = CreateOfficeClientUseCase(self.users, self.clients, self.policy)
        list_uc = ListOfficeClientsUseCase(self.users, self.clients, self.projects, self.policy)
        get_uc = GetOfficeClientUseCase(self.users, self.clients, self.projects, self.policy)
        upd_uc = UpdateOfficeClientUseCase(self.users, self.clients, self.policy)
        arch_uc = ArchiveOfficeClientUseCase(self.users, self.clients, self.policy)
        sync_uc = SyncOfficeClientsFromProjectsUseCase(self.users, self.clients, self.projects, self.policy)

        # Sync existing project automatically creates client + links project.client_company_id
        sync_res = sync_uc.execute(actor_id=self.admin.id)
        self.assertEqual(sync_res["created"], 1)
        self.assertEqual(sync_res["linked_projects"], 1)
        self.assertIsNotNone(self.proj1.client_company_id)

        listed = list_uc.execute(actor_id=self.admin.id)
        self.assertEqual(listed["total"], 1)
        cli = listed["items"][0]
        self.assertEqual(cli["company_name"], "Agro Sul, Lda")
        self.assertEqual(cli["projects_count"], 1)
        self.assertEqual(cli["total_investment"], 25000000.0)

        # Duplicate NIF in same office raises ConflictError
        with self.assertRaises(ConflictError):
            create_uc.execute(
                actor_id=self.admin.id,
                company_name="Agro Sul Copy",
                company_tax_id="5401234567",
            )

        # Update & fetch single
        cid = self.clients.find_by_owner(self.admin.id)[0].id
        upd_uc.execute(actor_id=self.admin.id, client_id=cid, company_province="Huila")
        fetched = get_uc.execute(actor_id=self.admin.id, client_id=cid)
        self.assertEqual(fetched["company_province"], "Huila")

        # Archive removes from active listing
        arch_uc.execute(actor_id=self.admin.id, client_id=cid)
        self.assertEqual(list_uc.execute(actor_id=self.admin.id)["total"], 0)
