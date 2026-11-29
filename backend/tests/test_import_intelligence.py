from datetime import date, datetime, timezone
from decimal import Decimal
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.application.interfaces.token_service import TokenPayload
from app.config import Config
from app.domain.catalog.import_taxonomy import classify_project_import_alignment
from app.domain.entities.import_intelligence import ImportStatistic, IneImportCategory
from app.domain.entities.project import Project
from app.domain.entities.user import User
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.user_role import UserRole
from app.domain.services.import_intelligence_engine import (
    compute_import_intelligence,
    extract_project_capacity_snapshot,
)


def _dummy_project(
    *,
    name: str,
    sector: ProjectSector,
    status: ProjectStatus = ProjectStatus.APPROVED,
    province: str = "moxico",
    activity: str | None = None,
    tax_id: str | None = None,
    investment_aoa: str = "500000000",
) -> Project:
    now = datetime.now(timezone.utc)
    return Project(
        id=uuid4(),
        owner_id=uuid4(),
        name=name,
        description=activity,
        company_name=f"Empresa {name}",
        company_tax_id=tax_id,
        sector=sector,
        country=Country.ANGOLA,
        currency=Currency.AOA,
        investment_amount=Decimal(investment_aoa),
        project_horizon_years=5,
        discount_rate=Decimal("14"),
        status=status,
        has_approved_budget=False,
        deleted_at=None,
        created_at=now,
        updated_at=now,
        company_province=province,
        company_activity=activity,
    )


def _cat(code: str, name_pt: str, sort_order: int = 10) -> IneImportCategory:
    return IneImportCategory(
        code=code,
        name_pt=name_pt,
        name_en=name_pt,
        mapped_sectors=["agriculture", "agroindustry", "manufacturing"],
        primary_upstream_sectors=["agriculture"],
        secondary_downstream_sectors=["agroindustry", "manufacturing"],
        default_conversion_rate=Decimal("0.85"),
        is_applicable=True,
        sort_order=sort_order,
    )


def _stat(
    category_code: str,
    period: str,
    pdate: date,
    aoa: float,
    yoy: float,
    struct_pct: float = 10.0,
    top5: list | None = None,
) -> ImportStatistic:
    return ImportStatistic(
        id=uuid4(),
        category_code=category_code,
        hs_code=None,
        product_label=category_code,
        period=period,
        period_type="monthly",
        period_date=pdate,
        import_value_aoa=Decimal(str(aoa)),
        import_value_usd=Decimal(str(round(aoa / 915.0, 2))),
        exchange_rate_bna=Decimal("915.0"),
        structure_pct=Decimal(str(struct_pct)),
        yoy_growth=Decimal(str(yoy)),
        origin_country_top5=top5 or [{"country": "China", "share_pct": 45.0}],
        continent_share={"Ásia": 55.0},
    )


class TestImportIntelligenceModule(unittest.TestCase):
    def test_auto_classifier_maps_crops_and_non_applicable_sectors(self):
        rice = classify_project_import_alignment(
            sector="agriculture",
            name="Fazenda Arroz do Leste",
            company_activity="Cultivo de arroz irrigado no Moxico",
        )
        self.assertTrue(rice["is_applicable"])
        self.assertIn("alimentares", rice["matched_import_categories"])
        self.assertIn("arroz", rice["commodity_tags"])
        self.assertEqual(rice["chain_stage"], "primary")

        edu = classify_project_import_alignment(
            sector="education",
            name="Instituto Politécnico Privado",
        )
        self.assertFalse(edu["is_applicable"])
        self.assertEqual(edu["matched_import_categories"], ["not_applicable"])

    def test_predictive_agro_industrial_blind_spot_and_k_anonymity(self):
        cats = [
            _cat("alimentares", "Produtos Alimentares", 10),
            _cat("maquinas", "Máquinas e Aparelhos", 20),
        ]
        stats = [
            _stat("alimentares", "2026-08", date(2026, 8, 1), 100e9, 25.0, 8.0),
            _stat("alimentares", "2026-09", date(2026, 9, 1), 104e9, 28.0, 8.2),
            _stat("alimentares", "2026-10", date(2026, 10, 1), 108e9, 31.14, 8.37, [{"country": "Brasil", "share_pct": 25.0}]),
            _stat("maquinas", "2026-10", date(2026, 10, 1), 344e9, 26.8, 26.59, [{"country": "China", "share_pct": 44.6}]),
        ]
        # 2 simulações da mesma empresa (mesmo NIF) em rascunho + 1 fazenda aprovada de arroz no Moxico
        farm_approved = _dummy_project(
            name="Food Life Arroz Moxico",
            sector=ProjectSector.AGRICULTURE,
            status=ProjectStatus.APPROVED,
            province="moxico",
            activity="Plantação de arroz em grande escala",
            tax_id="5410001111",
        )
        farm_draft_dup = _dummy_project(
            name="Simulação Draft Duplicada",
            sector=ProjectSector.AGRICULTURE,
            status=ProjectStatus.DRAFT,
            province="moxico",
            activity="Plantação de arroz",
            tax_id="5410001111",
        )
        snaps = [
            extract_project_capacity_snapshot(farm_approved),
            extract_project_capacity_snapshot(farm_draft_dup),
        ]

        masked_view = compute_import_intelligence(
            categories=cats,
            statistics=stats,
            project_snapshots=snaps,
            reveal_entity_details=False,
            min_k_anonymity=2,
        )
        self.assertEqual(len(masked_view["industrialization_opportunities"]), 1)
        opp = masked_view["industrialization_opportunities"][0]
        self.assertEqual(opp["province_code"], "moxico")
        self.assertEqual(opp["commodity_tag"], "arroz")
        # Draft excluído -> apenas 1 promotor contado
        self.assertEqual(opp["upstream_projects_count"], 1)
        self.assertEqual(opp["downstream_projects_count"], 0)
        self.assertTrue(opp["privacy_masked"])
        self.assertIsNone(opp["upstream_annual_value_aoa"])

        # Admin/Banco vê volume exacto e risco de concentração da China (>40% em máquinas)
        admin_view = compute_import_intelligence(
            categories=cats,
            statistics=stats,
            project_snapshots=snaps,
            reveal_entity_details=True,
        )
        self.assertFalse(admin_view["industrialization_opportunities"][0]["privacy_masked"])
        self.assertIsNotNone(admin_view["industrialization_opportunities"][0]["upstream_annual_value_aoa"])
        self.assertEqual(len(admin_view["origin_concentration_risks"]), 1)
        self.assertEqual(admin_view["origin_concentration_risks"][0]["category_code"], "maquinas")

    def test_imports_api_auth_and_rbac(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-service-role-key",
        )
        with patch("app.di.container.create_supabase_client") as mock_supa:
            from tests.test_api_security_and_routes import _DummySupabase, _FakeUserRepo

            mock_supa.return_value = _DummySupabase()
            app = create_app(cfg)
            user_id = uuid4()
            regular_user = User(
                id=user_id,
                email="user@viabiliza.africa",
                full_name="Promotor Teste",
                role=UserRole.USER,
                is_active=True,
                password_hash="h",
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            container = app.extensions["container"]
            container.user_repository._by_id = {user_id: regular_user}  # type: ignore[attr-defined]

        client = app.test_client()
        self.assertEqual(client.get("/api/v1/imports/dashboard").status_code, 401)
        self.assertEqual(client.post("/api/v1/imports/alerts/evaluate", json={}).status_code, 401)

        with patch.object(
            container.token_service,
            "decode_access_token",
            return_value=TokenPayload(
                user_id=user_id,
                email=regular_user.email,
                role=UserRole.USER.value,
            ),
        ), patch.object(container.user_repository, "find_by_id", return_value=regular_user):
            # Utilizador comum não pode publicar séries oficiais INE/AGT (403)
            res = client.post(
                "/api/v1/imports/statistics",
                headers={"Authorization": "Bearer fake-token"},
                json={},
            )
            self.assertEqual(res.status_code, 403)
