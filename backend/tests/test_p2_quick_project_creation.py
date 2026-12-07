"""Sprint P2 tests: Quick project creation mode + strict banking prerequisites preservation."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from marshmallow import ValidationError as MarshmallowValidationError

from app.application.dto.project_dto import CreateProjectInput
from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
from app.application.use_cases.projects.create_project import CreateProjectUseCase
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import ValidationError
from app.presentation.schemas.project_schemas import CreateProjectSchema


class TestP2QuickProjectCreation(unittest.TestCase):
    def test_schema_accepts_quick_mode_without_bi_or_address_but_keeps_full_mode_strict(self):
        quick_loaded = CreateProjectSchema().load(
            {
                "quick_mode": True,
                "name": "AngoPay Estudo Rápido",
                "sector": "technology",
                "country": "AO",
                "currency": "AOA",
                "investment_amount": "50000000",
                "project_horizon_years": 5,
            }
        )
        CreateProjectSchema.validate_location(quick_loaded)
        self.assertTrue(quick_loaded["quick_mode"])

        with self.assertRaises(MarshmallowValidationError):
            CreateProjectSchema().load(
                {
                    "name": "Projeto Sem Modo Rápido",
                    "sector": "fintech",
                    "country": "AO",
                    "currency": "AOA",
                    "investment_amount": "50000000",
                }
            )

    def test_use_case_quick_mode_creates_project_and_bfa_still_blocks_until_nif_bi_filled(self):
        actor_id = uuid4()
        pid = uuid4()
        actor = SimpleNamespace(
            id=actor_id,
            full_name="Carlos Mendes",
            email="carlos@angopay.ao",
            role="financial",
        )
        created_store: list[object] = []

        def _create_repo(**kwargs):
            proj = SimpleNamespace(
                id=pid,
                owner_id=actor_id,
                name=kwargs["name"],
                description=kwargs.get("description"),
                company_name=kwargs["company_name"],
                company_tax_id=kwargs.get("company_tax_id"),
                sector=kwargs["sector"],
                country=kwargs["country"],
                currency=kwargs["currency"],
                investment_amount=kwargs["investment_amount"],
                project_horizon_years=kwargs["project_horizon_years"],
                discount_rate=kwargs.get("discount_rate"),
                status=ProjectStatus.DRAFT,
                has_approved_budget=False,
                deleted_at=None,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                rep_full_name=kwargs.get("rep_full_name"),
                rep_email=kwargs.get("rep_email"),
                rep_id_number=kwargs.get("rep_id_number"),
                rep_phone=kwargs.get("rep_phone"),
                company_province=kwargs.get("company_province"),
                company_municipality=kwargs.get("company_municipality"),
                promoter_type=kwargs.get("promoter_type", "private_corporate"),
                client_company_id=kwargs.get("client_company_id"),
                vim_stage=kwargs.get("vim_stage") or "idear",
                study_tier=kwargs.get("study_tier") or "full_feasibility",
                project_mode=kwargs.get("project_mode") or "greenfield",
                opportunity_profile=None,
                viri_assessment=None,
                bank_code=None,
                bank_rate_label=None,
                bank_rate_source_url=None,
                rep_role=None,
                company_address=None,
                company_activity=None,
                company_phone=None,
                company_email=None,
                company_website=None,
                company_latitude=None,
                company_longitude=None,
                geocode_verified=False,
                geocode_source=None,
                financing_type=None,
                loan_term_months=None,
                bank_branch=None,
                mission=None,
                vision=None,
                core_values=None,
                swot_analysis=None,
                risk_register=None,
                aipex_incentives=None,
                bankable_dossier=None,
                strategic_generated_at=None,
                matched_import_categories=[],
                commodity_tags=[],
                hs_code=None,
            )
            created_store.append(proj)
            return proj

        uc = CreateProjectUseCase(
            SimpleNamespace(find_by_id=lambda _id: actor),
            SimpleNamespace(create=_create_repo),
            SimpleNamespace(create=lambda **_kw: None),
            SimpleNamespace(can_create=lambda _a: True),
        )

        out = uc.execute(
            CreateProjectInput(
                actor_id=actor_id,
                name="Fintech Express",
                description=None,
                company_name="Fintech Express",
                company_tax_id=None,
                sector="technology",
                country="AO",
                currency="AOA",
                investment_amount=Decimal("50000000"),
                project_horizon_years=5,
                discount_rate=None,
                quick_mode=True,
            )
        )
        self.assertEqual(out.name, "Fintech Express")
        self.assertEqual(out.rep_full_name, "Carlos Mendes")
        self.assertIsNone(out.rep_id_number)

        # Bank report prerequisites MUST still block BFA when NIF/BI were deferred in quick mode
        validator = ReportPrerequisitesValidator(
            SimpleNamespace(find_by_id=lambda _id: created_store[0]),
            SimpleNamespace(find_by_project=lambda _id: [SimpleNamespace(id=uuid4())]),
            SimpleNamespace(find_by_project=lambda _id: []),
            SimpleNamespace(find_by_project=lambda _id, limit=1: [SimpleNamespace(id=uuid4())]),
            SimpleNamespace(find_by_project=lambda _id, limit=1: []),
        )
        pending = validator.collect_pending(pid, ReportType.BFA, currency="AOA")
        self.assertTrue(any("NIF" in p for p in pending))
        self.assertTrue(any("BI" in p for p in pending))

        # Strict mode without BI/province raises ValidationError
        with self.assertRaises(ValidationError):
            uc.execute(
                CreateProjectInput(
                    actor_id=actor_id,
                    name="Strict Fail",
                    description=None,
                    company_name="Strict Fail",
                    company_tax_id=None,
                    sector="technology",
                    country="AO",
                    currency="AOA",
                    investment_amount=Decimal("50000000"),
                    project_horizon_years=5,
                    discount_rate=None,
                    quick_mode=False,
                )
            )


if __name__ == "__main__":
    unittest.main()
