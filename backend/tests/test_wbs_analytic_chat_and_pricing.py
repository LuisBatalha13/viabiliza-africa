"""Testes do Chat Analítico EAC/WBS, Precificação em Lote, Commit para Viabilidade & Exportação ERP."""

from __future__ import annotations

import hashlib
import io
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

import openpyxl

from app.application.interfaces.market_scraper import ScrapedProduct
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.wbs_inventory_chat_service import WbsInventoryChatService
from app.application.use_cases.ingestion.wbs_inventory import (
    CommitWbsInventoryUseCase,
    ConverseWbsInventoryUseCase,
    PriceWbsInventoryUseCase,
    build_wbs_erp_export_xlsx,
)
from app.config import Config
from app.domain.enums.budget_status import BudgetStatus
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.presentation.schemas.ingestion_schemas import (
    WbsCommitSchema,
    WbsConverseSchema,
    WbsExportSchema,
    WbsPriceSchema,
)


class _CtxResolverStub:
    def __init__(self, project, actor) -> None:
        self._ctx = SimpleNamespace(project=project, actor=actor)

    def resolve(self, actor_id, project_id):
        return self._ctx

    def require_read(self, ctx):
        return None

    def require_ingest(self, ctx):
        return None


class _ScrapingOrchestratorStub:
    def register_dynamic_sources(self, rows):
        return None

    def available_sources(self):
        return ["jiji", "jumia"]

    def search(self, query, sources, **kwargs):
        return [
            ScrapedProduct(
                product_name=f"Cotação {query}",
                price=Decimal("450000.00"),
                currency=kwargs.get("currency", "AOA"),
                product_url="https://example.ao/produto",
                source="jiji",
                supplier_name="Fornecedor Mercado AO",
            )
        ]


class _ScrapingRepoStub:
    def __init__(self) -> None:
        self.jobs = []

    def get_active_sources(self):
        return [{"code": "jiji", "country": "AO", "is_active": True}]

    def create_job(self, **kwargs):
        j = SimpleNamespace(id=uuid4(), **kwargs)
        self.jobs.append(j)
        return j

    def update_job_status(self, job_id, **kwargs):
        return None


class _CostDbStub:
    def list_prices(self, *, country_code="AO"):
        return [
            {
                "product_code": "solar_panel_550w",
                "product_name": "Painel Solar 550W",
                "country_code": country_code,
                "province": "Luanda",
                "supplier_name": "CostDB Angola",
                "price": 135000.0,
                "currency": "AOA",
                "unit": "un",
            }
        ]

    def list_products(self):
        return []


class _CostItemRepoStub:
    def __init__(self) -> None:
        self.items = []

    def find_by_project(self, project_id):
        return list(self.items)

    def delete(self, item_id):
        self.items = [i for i in self.items if i.id != item_id]

    def create(self, **kwargs):
        qty = Decimal(str(kwargs["quantity"]))
        up = Decimal(str(kwargs["unit_price"]))
        item = SimpleNamespace(
            id=uuid4(),
            total_amount=(qty * up).quantize(Decimal("0.01")),
            created_at=datetime.now(timezone.utc),
            **kwargs,
        )
        self.items.append(item)
        return item


class _BudgetRepoStub:
    def __init__(self) -> None:
        self.budgets = []

    def delete_by_project(self, project_id):
        self.budgets.clear()

    def next_budget_number(self):
        return "BUD-2026-0001"

    def create_budget(self, **kwargs):
        b = SimpleNamespace(
            id=uuid4(),
            status=BudgetStatus.DRAFT,
            created_at=datetime.now(timezone.utc),
            approved_at=None,
            qr_code_data=kwargs.get("qr_code_data"),
            qr_code_image=kwargs.get("qr_code_image"),
            budget_number=kwargs.get("budget_number"),
            title=kwargs.get("title"),
            total_amount=kwargs.get("total_amount"),
            currency=kwargs.get("currency"),
            verification_hash=kwargs.get("verification_hash"),
            project_id=kwargs.get("project_id"),
        )
        self.budgets.append(b)
        return b


class _AuditRepoStub:
    def __init__(self) -> None:
        self.entries = []

    def create(self, **kwargs):
        self.entries.append(kwargs)
        return SimpleNamespace(id=uuid4(), **kwargs)


class _AssumptionsRepoStub:
    def __init__(self) -> None:
        self.data = {}

    def find_by_project(self, project_id):
        return self.data.get(project_id)

    def upsert(self, project_id, assumptions, updated_by):
        self.data[project_id] = dict(assumptions)
        return self.data[project_id]


class _HashStub:
    def hash_string(self, s: str) -> str:
        return hashlib.sha256(s.encode("utf-8")).hexdigest()

    def hash_dict(self, d: dict) -> str:
        raw = "|".join(f"{k}={v}" for k, v in sorted(d.items()))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def hash_chain(self, *parts: str) -> str:
        return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


class _QrStub:
    def generate(self, data: str):
        return SimpleNamespace(data=data, image_base64="data:image/png;base64,stub")


class TestWbsAnalyticChatAndPricing(unittest.TestCase):
    def _make_project(self, currency=Currency.AOA, country=Country("AO")):
        return SimpleNamespace(
            id=uuid4(),
            name="Centro de Engenharia de Dessalinização SWRO",
            sector=ProjectSector.WATER_SANITATION,
            country=country,
            currency=currency,
            discount_rate=Decimal("16.5"),
            project_horizon_years=10,
            initial_investment=Decimal("0"),
            financing_type=None,
            loan_term_years=None,
        )

    def test_desalination_wbs_chat_refinement_pricing_commit_and_excel(self):
        project = self._make_project()
        actor = SimpleNamespace(id=uuid4())
        ctx = _CtxResolverStub(project, actor)

        converse_uc = ConverseWbsInventoryUseCase(ctx, WbsInventoryChatService())
        res_gen = converse_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            message="Gerar estrutura analítica para fábrica de dessalinização e universidade",
        )
        self.assertEqual(res_gen["blueprint_key"], "desalination_swro")
        codes = {r["code"] for r in res_gen["items"]}
        for expected in ("CAP-1001", "CAP-5001", "CAP-11008", "OPE-1001", "OPE-6005", "PRD-1001", "PRD-1013"):
            self.assertIn(expected, codes)

        # Refinar: remover CAP-9001 e adicionar bomba reserva
        res_rm = converse_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            message="remover CAP-9001",
            current_items=res_gen["items"],
        )
        cap_9001 = next(r for r in res_rm["items"] if r["code"] == "CAP-9001")
        self.assertFalse(cap_9001["selected"])

        res_add = converse_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            message="adicionar bomba submersível reserva 2 un capex",
            current_items=res_rm["items"],
        )
        added = [r for r in res_add["items"] if "submersível reserva" in r["description"].lower()]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["code"], "CAP-12001")
        self.assertEqual(added[0]["item_kind"], "capex")
        self.assertEqual(added[0]["quantity"], 2.0)

        # Escalar quantidades 2x
        res_scale = converse_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            message="escalar 2x",
            current_items=res_add["items"],
        )
        cap_1001_scaled = next(r for r in res_scale["items"] if r["code"] == "CAP-1001")
        self.assertEqual(cap_1001_scaled["quantity"], 10000.0)

        # Precificação em lote
        scraping_repo = _ScrapingRepoStub()
        price_uc = PriceWbsInventoryUseCase(
            ctx,
            _ScrapingOrchestratorStub(),
            scraping_repo,
            _CostDbStub(),
        )
        res_priced = price_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            items=res_scale["items"],
            use_live_scraping=True,
        )
        self.assertGreater(res_priced["summary"]["capex_total"], 0)
        self.assertGreater(res_priced["summary"]["opex_total"], 0)
        self.assertGreater(res_priced["summary"]["revenue_total"], 0)
        self.assertEqual(len(scraping_repo.jobs), 1)

        # Commit para cost_items, orçamento e revenue_streams -> Análise financeira SSoT
        cost_repo = _CostItemRepoStub()
        budget_repo = _BudgetRepoStub()
        audit_repo = _AuditRepoStub()
        assumptions_repo = _AssumptionsRepoStub()
        hash_stub = _HashStub()
        commit_uc = CommitWbsInventoryUseCase(
            ctx,
            cost_repo,
            budget_repo,
            audit_repo,
            CostItemHashBuilder(hash_stub),
            hash_stub,
            _QrStub(),
            Config(),
            assumptions_repo,
        )
        res_commit = commit_uc.execute(
            actor_id=actor.id,
            project_id=project.id,
            items=res_priced["items"],
            replace_existing=True,
            generate_budget=True,
        )
        self.assertGreater(res_commit["committed_cost_items"], 80)
        self.assertEqual(res_commit["committed_products"], 13)
        self.assertIsNotNone(res_commit["budget"])

        saved = assumptions_repo.find_by_project(project.id)
        self.assertEqual(len(saved["revenue_streams"]), 13)

        built = AnalysisContextBuilder().build_assumptions(project, cost_repo.items, saved=saved)
        self.assertGreater(float(built.annual_revenue_year1), 0)
        self.assertGreater(float(built.capex_total), 0)
        self.assertGreater(float(built.opex_annual), 0)

        # Exportação ERP multi-folha (.xlsx)
        xlsx_bytes = build_wbs_erp_export_xlsx(
            project_name=project.name,
            currency="AOA",
            items=res_priced["items"],
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
        self.assertEqual(wb.sheetnames, ["Resumo EAC", "CAPEX (CAP)", "OPEX (OPE)", "Produtos (PRD)"])
        self.assertGreater(wb["CAPEX (CAP)"].max_row, 50)
        self.assertGreater(wb["Produtos (PRD)"].max_row, 13)

    def test_wbs_schemas_and_fintech_archetype(self):
        project = self._make_project(currency=Currency.USD, country=Country("AO"))
        project.name = "AngoPay Pagamentos Digitais"
        project.sector = ProjectSector.TECHNOLOGY
        res = WbsInventoryChatService().converse(
            project=project,
            blueprint_key="fintech_digital_payments",
        )
        self.assertEqual(res["blueprint_key"], "fintech_digital_payments")
        self.assertTrue(WbsConverseSchema().load({"message": "fintech", "language": "pt"}))
        self.assertTrue(WbsPriceSchema().load({"items": res["items"]}))
        self.assertTrue(WbsCommitSchema().load({"items": res["items"], "replace_existing": True}))
        self.assertTrue(WbsExportSchema().load({"items": res["items"]}))


if __name__ == "__main__":
    unittest.main()
