"""Testes unitários e de integração das melhorias P0/P1/P2 aos Módulos de Ingestão e Relatórios."""

from __future__ import annotations

import hashlib
import io
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

import docx
import openpyxl
from pptx import Presentation
from pypdf import PdfReader

from app.application.services.company_document_extractor import CompanyDocumentExtractor
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.fx_service import UNITS_PER_USD
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.report_access_policy import ReportAccessPolicy
from app.application.use_cases.ingestion.auto_ingestion import RunAutoIngestionUseCase
from app.application.use_cases.ingestion.cost_items import (
    BulkCreateCostItemsUseCase,
    ImportCostItemsExcelUseCase,
)
from app.application.use_cases.ingestion.scraping import (
    ListScrapingJobsUseCase,
    SelectSupplierUseCase,
)
from app.application.use_cases.reports.report_actions import (
    CheckReportPrerequisitesUseCase,
    DownloadReportUseCase,
    ListReportsUseCase,
    SendReportEmailUseCase,
)
from app.config import Config
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.data_source import DataSource
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_language import ReportLanguage
from app.domain.enums.report_type import ReportType
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.email.smtp_email_service import SmtpEmailService
from app.infrastructure.excel.bda_excel_exporter import BdaExcelExporter
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.excel.openpyxl_parser import (
    OpenpyxlExcelParser,
    build_cost_items_template_xlsx,
)
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from tests.test_p1_bank_pdfs_excel_hash_and_sadc_tax import _build_fintech_bundle
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class _HashStub:
    def hash_string(self, s: str) -> str:
        return hashlib.sha256(s.encode("utf-8")).hexdigest()

    def hash_dict(self, d: dict) -> str:
        raw = "|".join(f"{k}={v}" for k, v in sorted(d.items()))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def hash_chain(self, *parts: str) -> str:
        return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


class _AuditRepoStub:
    def __init__(self) -> None:
        self.entries: list[dict] = []

    def create(self, **kwargs):
        self.entries.append(kwargs)
        return SimpleNamespace(id=uuid4(), **kwargs)


class _BudgetRepoStub:
    def __init__(self) -> None:
        self.superseded_calls: list = []
        self.created_budgets: list = []
        self.approved_ids: list = []
        self.created_proformas: list = []

    def mark_superseded_by_project(self, project_id) -> int:
        self.superseded_calls.append(project_id)
        return 1

    def next_budget_number(self) -> str:
        return "ORÇ-2026-0001"

    def next_invoice_number(self) -> str:
        return "PF-2026-0001"

    def create_budget(self, **kwargs):
        b = SimpleNamespace(
            id=uuid4(),
            project_id=kwargs["project_id"],
            budget_number="ORÇ-2026-0001",
            title=kwargs["title"],
            status=SimpleNamespace(value="draft"),
            total_amount=kwargs["total_amount"],
            currency=kwargs["currency"],
            verification_hash=kwargs["verification_hash"],
            qr_code_data="",
            qr_code_image="",
            items_count=kwargs.get("items_count", len(kwargs.get("items") or [])),
            created_at=datetime.now(timezone.utc),
            approved_at=None,
        )
        self.created_budgets.append(b)
        return b

    def approve_budget(self, budget_id, approved_by=None):
        self.approved_ids.append((budget_id, approved_by))
        for b in self.created_budgets:
            if b.id == budget_id:
                b.status = SimpleNamespace(value="approved")
                b.approved_at = datetime.now(timezone.utc)
                return b
        return SimpleNamespace(
            id=budget_id,
            project_id=uuid4(),
            budget_number="ORÇ-2026-0001",
            title="Orçamento",
            status=SimpleNamespace(value="approved"),
            total_amount=Decimal("15000000.00"),
            currency=Currency.AOA,
            verification_hash="h",
            qr_code_data="",
            qr_code_image="",
            created_at=datetime.now(timezone.utc),
            approved_at=datetime.now(timezone.utc),
        )

    def create_proforma(self, **kwargs):
        p = SimpleNamespace(
            id=uuid4(),
            budget_id=kwargs["budget_id"],
            project_id=kwargs["project_id"],
            invoice_number=kwargs.get("invoice_number", "PF-2026-0001"),
            client_name=kwargs["client_name"],
            client_tax_id=kwargs.get("client_tax_id"),
            total_amount=kwargs["total_amount"],
            currency=kwargs["currency"],
            verification_hash=kwargs["verification_hash"],
            qr_code_data="",
            qr_code_image="",
            issued_at=datetime.now(timezone.utc),
        )
        self.created_proformas.append(p)
        return p


class _ProjectRepoStub:
    def __init__(self) -> None:
        self.approved_flags: list[tuple] = []

    def set_has_approved_budget(self, project_id, flag: bool) -> None:
        self.approved_flags.append((project_id, flag))


class _NifLookupStub:
    def lookup(self, _nif: str):
        raise ConnectionError("offline")


class _CostRepoStub:
    def __init__(self, initial=None) -> None:
        self.items = list(initial or [])
        self.deleted_project_ids: list = []

    def find_by_project(self, _project_id):
        return list(self.items)

    def delete_by_project(self, project_id):
        self.deleted_project_ids.append(project_id)
        self.items.clear()

    def create(self, **kw):
        return self.create_many(
            [
                {
                    "project_id": str(kw["project_id"]),
                    "item_type": kw["item_type"].value if hasattr(kw["item_type"], "value") else kw["item_type"],
                    "category": kw["category"],
                    "description": kw["description"],
                    "quantity": str(kw["quantity"]),
                    "unit": kw["unit"],
                    "unit_price": str(kw["unit_price"]),
                    "currency": kw["currency"].value if hasattr(kw["currency"], "value") else kw["currency"],
                    "source": kw["source"].value if hasattr(kw["source"], "value") else kw["source"],
                    "data_hash": kw["data_hash"],
                    "supplier_name": kw.get("supplier_name"),
                    "supplier_nif": kw.get("supplier_nif"),
                    "supplier_url": kw.get("supplier_url"),
                    "metadata": kw.get("metadata"),
                }
            ]
        )[0]

    def create_many(self, payloads: list[dict]):
        created = []
        for p in payloads:
            qty = Decimal(str(p["quantity"]))
            up = Decimal(str(p["unit_price"]))
            obj = SimpleNamespace(
                id=uuid4(),
                project_id=UUID_CONST(p["project_id"]),
                item_type=CostItemType(p["item_type"]),
                category=p["category"],
                description=p["description"],
                quantity=qty,
                unit=p["unit"],
                unit_price=up,
                total_amount=(qty * up).quantize(Decimal("0.01")),
                currency=Currency(p["currency"]),
                source=DataSource(p["source"]),
                data_hash=p["data_hash"],
                supplier_name=p.get("supplier_name"),
                supplier_nif=p.get("supplier_nif"),
                supplier_url=p.get("supplier_url"),
                metadata=p.get("metadata") or {},
                created_at=datetime.now(timezone.utc),
            )
            self.items.append(obj)
            created.append(obj)
        return created


def UUID_CONST(val):
    from uuid import UUID

    return val if isinstance(val, UUID) else UUID(str(val))


def _make_ctx(currency: Currency = Currency.AOA, country: Country = Country.ANGOLA):
    actor = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, is_active=True)
    project = SimpleNamespace(
        id=uuid4(),
        owner_id=actor.id,
        name="Projecto Teste",
        company_name="Empresa Teste Lda",
        company_tax_id="5417009999",
        sector=ProjectSector.AGRICULTURE,
        country=country,
        currency=currency,
        is_deleted=False,
    )
    ctx = SimpleNamespace(actor=actor, project=project, is_shared=False)
    resolver = SimpleNamespace(resolve=lambda _a, _p: ctx, require_ingest=lambda _c: None)
    return ctx, resolver


def _make_expansion_bundle(currency: str = "AOA", language: str = "pt"):
    bundle, assump, cf, res = _build_bundle(currency=currency, verification_hash="b" * 64)
    bundle.report_language = language
    bundle.language = language
    bundle.project.project_mode = "expansion_modernization"
    bundle.project.sector = "agribusiness"
    rev_len = max(len((bundle.cash_flows or {}).get("revenue") or []), 7)
    bundle.assumptions = {
        **(bundle.assumptions or {}),
        "project_mode": "expansion_modernization",
        "baseline_revenue_without_project": 80_000_000.0,
        "baseline_opex_without_project": 55_000_000.0,
        "existing_assets_value": 150_000_000.0,
        "existing_debt_balance": 20_000_000.0,
        "working_capital_delta_expansion": 5_000_000.0,
        "historical_financials": [
            {"year": 2023, "revenue": 72_000_000.0, "opex": 50_000_000.0, "ebitda": 22_000_000.0, "net_income": 12_000_000.0},
            {"year": 2024, "revenue": 80_000_000.0, "opex": 55_000_000.0, "ebitda": 25_000_000.0, "net_income": 14_000_000.0},
        ],
    }
    bundle.cash_flows = {
        **(bundle.cash_flows or {}),
        "project_mode": "expansion_modernization",
        "with_project_revenue": [120_000_000.0 + i * 10_000_000.0 for i in range(rev_len)],
        "with_project_opex": [70_000_000.0 + i * 5_000_000.0 for i in range(rev_len)],
        "baseline_revenue_without_project": [80_000_000.0 for _ in range(rev_len)],
        "baseline_opex_without_project": [55_000_000.0 for _ in range(rev_len)],
        "revenue": [40_000_000.0 + i * 10_000_000.0 for i in range(rev_len)],
    }
    bundle.indicators_summary = {
        **(bundle.indicators_summary or {}),
        "project_mode": "expansion_modernization",
        "baseline_revenue_without_project": 80_000_000.0,
        "baseline_opex_without_project": 55_000_000.0,
        "existing_assets_value": 150_000_000.0,
        "existing_debt_balance": 20_000_000.0,
        "working_capital_delta_expansion": 5_000_000.0,
    }
    return bundle, assump, cf, res


class TestIngestionAndReportsImprovements(unittest.TestCase):
    def test_excel_parser_template_csv_localized_decimals_and_legacy_xls_rejection(self) -> None:
        parser = OpenpyxlExcelParser()

        # 1. Template roundtrip preserves extended columns
        tpl_bytes = build_cost_items_template_xlsx()
        parsed_tpl = parser.parse_cost_items(tpl_bytes)
        self.assertGreaterEqual(len(parsed_tpl), 2)
        self.assertEqual(parsed_tpl[0].currency, "AOA")
        self.assertEqual(parsed_tpl[0].cost_center, "producao")
        self.assertEqual(parsed_tpl[0].asset_class, "equipment")
        self.assertEqual(parsed_tpl[0].cost_group, "infraestrutura")

        # 2. CSV semicolon + localized PT/AO decimal + trailing blank lines
        csv_text = (
            "tipo;categoria;descricao;quantidade;unidade;preco_unitario;moeda;fornecedor\n"
            ";;;;;;;\n"
            "capex;Tecnologia;Servidor Cloud Híbrido;2;un;250.000,50;USD;Tech Angola\n"
            "\n\n"
        )
        parsed_csv = parser.parse_cost_items(csv_text.encode("utf-8"))
        self.assertEqual(len(parsed_csv), 1)
        self.assertEqual(parsed_csv[0].unit_price, Decimal("250000.50"))
        self.assertEqual(parsed_csv[0].currency, "USD")

        # 3. Blank rows before data should not fail MAX_ROWS
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["tipo", "categoria", "descricao", "quantidade", "preco_unitario"])
        for _ in range(15):
            ws.append([None, None, None, None, None])
        ws.append(["opex", "Energia", "Gerador 50kVA", 1, "1.500,00"])
        buf = io.BytesIO()
        wb.save(buf)
        parsed_blank = parser.parse_cost_items(buf.getvalue())
        self.assertEqual(len(parsed_blank), 1)
        self.assertEqual(parsed_blank[0].unit_price, Decimal("1500.00"))

        # 4. Legacy .xls and oversized files rejected explicitly
        with self.assertRaises(ValidationError) as ctx_xls:
            parser.parse_cost_items(b"\xd0\xcf\x11\xe0legacy")
        self.assertIn(".xls", str(ctx_xls.exception))

        with self.assertRaises(ValidationError):
            parser.parse_cost_items(b"0" * (4 * 1024 * 1024 + 10))

    def test_import_excel_and_bulk_create_dedupe_fx_and_budget_invalidation(self) -> None:
        ctx, resolver = _make_ctx(Currency.AOA)
        cost_repo = _CostRepoStub()
        audit_repo = _AuditRepoStub()
        budget_repo = _BudgetRepoStub()
        proj_repo = _ProjectRepoStub()
        hash_svc = _HashStub()
        hash_builder = CostItemHashBuilder(hash_svc)

        bulk_uc = BulkCreateCostItemsUseCase(
            resolver,
            cost_repo,
            audit_repo,
            hash_builder,
            hash_svc,
            _NifLookupStub(),
            budget_repo,
            proj_repo,
        )
        res_bulk = bulk_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            items_data=[
                {
                    "item_type": "capex",
                    "category": "Equipamento",
                    "description": "Sistema Solar 10kW",
                    "quantity": Decimal("1"),
                    "unit": "un",
                    "unit_price": Decimal("1000.00"),
                    "currency": "USD",
                    "supplier_name": "Solar AO",
                },
                {
                    "item_type": "capex",
                    "category": "Equipamento",
                    "description": "Sistema Solar 10kW",
                    "quantity": Decimal("1"),
                    "unit": "un",
                    "unit_price": Decimal("1000.00"),
                    "currency": "USD",
                    "supplier_name": "Solar AO",
                },
            ],
        )
        self.assertEqual(res_bulk["imported"], 1)
        self.assertEqual(res_bulk["skipped_duplicates"], 1)
        expected_aoa = (Decimal("1000.00") * Decimal(str(UNITS_PER_USD["AOA"]))).quantize(Decimal("0.01"))
        self.assertEqual(Decimal(res_bulk["items"][0].unit_price), expected_aoa)
        self.assertEqual(len(budget_repo.superseded_calls), 1)
        self.assertEqual(proj_repo.approved_flags[-1], (ctx.project.id, False))

        # Intra-file dedupe (2 identical rows -> 1 imported, 1 skipped) + distinct row
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["tipo", "categoria", "descricao", "quantidade", "unidade", "preco_unitario", "moeda", "fornecedor"])
        ws.append(["opex", "Energia", "Manutenção Solar", 12, "mês", 25000.00, "AOA", "Solar AO"])
        ws.append(["opex", "Energia", "Manutenção Solar", 12, "mês", 25000.00, "AOA", "Solar AO"])
        ws.append(["opex", "Logística", "Frete Rodoviário", 4, "viagem", 50000.00, "AOA", "TransAO"])
        buf = io.BytesIO()
        wb.save(buf)

        import_uc = ImportCostItemsExcelUseCase(
            resolver,
            cost_repo,
            audit_repo,
            hash_builder,
            hash_svc,
            OpenpyxlExcelParser(),
            budget_repo,
            proj_repo,
        )
        res_imp = import_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            file_bytes=buf.getvalue(),
        )
        self.assertEqual(res_imp["imported"], 2)
        self.assertEqual(res_imp["skipped_duplicates"], 1)

        # Re-uploading identical Excel is 100% deduplicated
        res_reimp = import_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            file_bytes=buf.getvalue(),
        )
        self.assertEqual(res_reimp["imported"], 0)
        self.assertEqual(res_reimp["skipped_duplicates"], 3)

    def test_scraping_select_fx_dedupe_and_list_jobs(self) -> None:
        ctx, resolver = _make_ctx(Currency.AOA)
        result_id = uuid4()
        job_id = uuid4()
        scraping_result = SimpleNamespace(
            id=result_id,
            job_id=job_id,
            project_id=ctx.project.id,
            product_name="Notebook Dell",
            price=Decimal("1000.00"),
            currency="USD",
            supplier_name="GlobalTech",
            product_url="https://globaltech.example/nb",
            source="jumia",
            is_selected=False,
            data_hash="h-res",
        )
        jobs_list = [
            SimpleNamespace(
                id=job_id,
                project_id=ctx.project.id,
                search_query="notebook",
                sources=["jumia"],
                status=SimpleNamespace(value="completed"),
                results_count=1,
                created_at=datetime.now(timezone.utc),
                completed_at=datetime.now(timezone.utc),
            )
        ]
        scraping_repo = SimpleNamespace(
            find_result_by_id=lambda rid: scraping_result if rid == result_id else None,
            find_jobs_by_project=lambda pid: jobs_list,
            find_results_by_job=lambda jid: [scraping_result],
            select_result=lambda rid, cost_item_id=None: None,
        )
        cost_repo = _CostRepoStub()
        cost_repo.create = lambda **kw: cost_repo.create_many([
            {
                "project_id": str(kw["project_id"]),
                "item_type": kw["item_type"].value,
                "category": kw["category"],
                "description": kw["description"],
                "quantity": str(kw["quantity"]),
                "unit": kw["unit"],
                "unit_price": str(kw["unit_price"]),
                "currency": kw["currency"].value,
                "source": kw["source"].value,
                "data_hash": kw["data_hash"],
                "supplier_name": kw.get("supplier_name"),
                "supplier_nif": kw.get("supplier_nif"),
                "supplier_url": kw.get("supplier_url"),
                "metadata": kw.get("metadata"),
            }
        ])[0]
        audit_repo = _AuditRepoStub()
        hash_builder = CostItemHashBuilder(_HashStub())

        select_uc = SelectSupplierUseCase(
            resolver, scraping_repo, cost_repo, audit_repo, hash_builder
        )
        out = select_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            result_id=result_id,
            item_type="capex",
            category="TI",
            quantity=Decimal("1"),
        )
        expected_aoa = (Decimal("1000.00") * Decimal(str(UNITS_PER_USD["AOA"]))).quantize(Decimal("0.01"))
        self.assertEqual(Decimal(out.unit_price), expected_aoa)

        with self.assertRaises(ValidationError):
            select_uc.execute(
                actor_id=ctx.actor.id,
                project_id=ctx.project.id,
                result_id=result_id,
                item_type="capex",
                category="TI",
                quantity=Decimal("1"),
            )

        list_uc = ListScrapingJobsUseCase(resolver, scraping_repo)
        jobs_out = list_uc.execute(actor_id=ctx.actor.id, project_id=ctx.project.id)
        self.assertEqual(jobs_out["total"], 1)
        self.assertEqual(jobs_out["items"][0]["job"].status, "completed")

    def test_auto_ingestion_safe_replace_and_proforma_budget_approval(self) -> None:
        ctx, resolver = _make_ctx(Currency.AOA)
        existing_hash = "h-existing"
        cost_repo = _CostRepoStub(
            initial=[SimpleNamespace(id=uuid4(), data_hash=existing_hash, item_type=CostItemType.CAPEX, total_amount=Decimal("100"))]
        )
        audit_repo = _AuditRepoStub()
        hash_svc = _HashStub()
        hash_builder = CostItemHashBuilder(hash_svc)
        budget_repo = _BudgetRepoStub()
        proj_repo = _ProjectRepoStub()

        # Empty catalog should raise BEFORE delete_by_project
        empty_catalog = SimpleNamespace(list_for_sector=lambda _s: [])
        uc_fail = RunAutoIngestionUseCase(
            context_resolver=resolver,
            catalog=empty_catalog,
            orchestrator=SimpleNamespace(register_dynamic_sources=lambda _r: None, available_sources=lambda: [], search=lambda **_kw: ([], [], {})),
            scraping_repository=SimpleNamespace(get_active_sources=lambda: []),
            cost_item_repository=cost_repo,
            budget_repository=budget_repo,
            audit_trail_repository=audit_repo,
            hash_builder=hash_builder,
            hash_service=hash_svc,
            qr_service=SimpleNamespace(generate=lambda url: SimpleNamespace(data=url, image_base64="b64")),
            config=Config(),
            project_repository=proj_repo,
        )
        with self.assertRaises(ValidationError):
            uc_fail.execute(
                actor_id=ctx.actor.id,
                project_id=ctx.project.id,
                replace_existing=True,
                generate_proforma=True,
            )
        self.assertEqual(cost_repo.deleted_project_ids, [])
        self.assertEqual(len(cost_repo.items), 1)

        # Populated catalog with generate_proforma=True approves budget and sets project flag
        from app.domain.catalog.sector_item_catalog import CatalogItem

        cat_item = CatalogItem(
            key="tractor",
            item_type=CostItemType.CAPEX.value,
            category="Maquinaria",
            description="Tractor Agrícola",
            quantity=Decimal("1"),
            unit="un",
            search_query="tractor",
            pricing_mode="reference",
            reference_price=Decimal("15000000"),
        )
        uc_ok = RunAutoIngestionUseCase(
            context_resolver=resolver,
            catalog=SimpleNamespace(list_for_sector=lambda _s: [cat_item]),
            orchestrator=SimpleNamespace(register_dynamic_sources=lambda _r: None, available_sources=lambda: [], search=lambda **_kw: ([], [], {})),
            scraping_repository=SimpleNamespace(
                get_active_sources=lambda: [],
                create_job=lambda **_kw: SimpleNamespace(id=uuid4()),
                update_job_status=lambda *_a, **_kw: None,
                create_results=lambda *_a, **_kw: [],
            ),
            cost_item_repository=cost_repo,
            budget_repository=budget_repo,
            audit_trail_repository=audit_repo,
            hash_builder=hash_builder,
            hash_service=hash_svc,
            qr_service=SimpleNamespace(generate=lambda url: SimpleNamespace(data=url, image_base64="b64")),
            config=Config(),
            project_repository=proj_repo,
        )
        res = uc_ok.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            replace_existing=True,
            generate_proforma=True,
        )
        self.assertEqual(res["budget"].status, "approved")
        self.assertEqual(len(budget_repo.approved_ids), 1)
        self.assertIn((ctx.project.id, True), proj_repo.approved_flags)

    def test_document_extractor_docx_xlsx_and_scanned_pdf(self) -> None:
        extractor = CompanyDocumentExtractor()

        # 1. DOCX extraction
        doc = docx.Document()
        doc.add_paragraph("Denominação: AngoTech Energia, Lda")
        doc.add_paragraph("NIF: 5417008811")
        doc.add_paragraph("Capital Social: 15.000.000 Kz")
        t = doc.add_table(rows=2, cols=4)
        t.cell(0, 0).text = "Descrição"
        t.cell(0, 1).text = "Qtd"
        t.cell(0, 2).text = "Preço Unitário"
        t.cell(0, 3).text = "Total"
        t.cell(1, 0).text = "Painel Solar 550W"
        t.cell(1, 1).text = "10 un"
        t.cell(1, 2).text = "150.000,00"
        t.cell(1, 3).text = "1.500.000,00"
        docx_buf = io.BytesIO()
        doc.save(docx_buf)
        res_docx = extractor.extract(docx_buf.getvalue(), filename="proforma.docx")
        self.assertEqual(res_docx["extraction_method"], "docx_text")
        self.assertEqual(res_docx["nif"], "5417008811")
        self.assertEqual(len(res_docx["capex_items"]), 1)

        # 2. XLSX multi-year historical extraction
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Rubrica", "2022", "2023", "2024"])
        ws.append(["Volume de Negócios", 100_000_000, 125_000_000, 160_000_000])
        ws.append(["OPEX", 65_000_000, 75_000_000, 90_000_000])
        ws.append(["EBITDA", 35_000_000, 50_000_000, 70_000_000])
        xlsx_buf = io.BytesIO()
        wb.save(xlsx_buf)
        res_xlsx = extractor.extract(xlsx_buf.getvalue(), filename="historico.xlsx")
        self.assertEqual(res_xlsx["extraction_method"], "xlsx_text")
        hist = res_xlsx["financial_metrics"].get("historical_years") or []
        self.assertEqual(len(hist), 3)
        self.assertEqual(str(hist[-1]["year"]), "2024")
        self.assertEqual(hist[-1]["revenue"], 160_000_000.0)

        # 3. Valid blank PDF (no text layer / scanned) returns scanned PDF warning
        from pypdf import PdfWriter

        pw = PdfWriter()
        pw.add_blank_page(width=200, height=200)
        pdf_buf = io.BytesIO()
        pw.write(pdf_buf)
        res_pdf = extractor.extract(pdf_buf.getvalue(), filename="scan.pdf")
        self.assertTrue(res_pdf["is_scanned_pdf"])
        self.assertTrue(bool(res_pdf["ocr_warning"]))

    def test_report_email_requires_delivery_and_download_caches_xlsx_for_all_types(self) -> None:
        cfg = type("Cfg", (Config,), {"SMTP_HOST": "", "SMTP_USER": "", "SMTP_PASSWORD": "", "FRONTEND_BASE_URL": "https://app.viabiliza-africa.com"})()
        email_svc = SmtpEmailService(cfg)

        # Without SMTP_HOST or RESEND_API_KEY, must raise ValidationError explicitly
        with self.assertRaises(ValidationError):
            email_svc.send_report_email(
                "client@example.com",
                subject="Teste",
                body_html="<p>Hi</p>",
                body_text="Hi",
                pdf_bytes=b"%PDF-1.4",
                filename="test.pdf",
            )

        ctx, resolver = _make_ctx(Currency.AOA)
        report_id = uuid4()
        report_obj = SimpleNamespace(
            id=report_id,
            project_id=ctx.project.id,
            report_type=ReportType.INTERNATIONAL,
            title="Estudo Internacional",
            currency="AOA",
            language=ReportLanguage.PT,
            verification_hash="c" * 64,
            file_size_bytes=1234,
            pdf_storage_path=f"{ctx.project.id}/{report_id}.pdf",
            qr_code_data="",
            qr_code_image=None,
            metadata={"status": "ready", "template_style": "classic"},
            generated_by=ctx.actor.id,
            created_at=datetime.now(timezone.utc),
        )
        storage: dict[str, bytes] = {report_obj.pdf_storage_path: b"%PDF-1.4-cached"}

        class _ReportRepoStub:
            def find_by_id(self, rid):
                return report_obj if rid == report_id else None

            def find_by_project(self, _pid, limit=20):
                return [report_obj, report_obj, report_obj][:limit]

            def read_pdf_bytes(self, path):
                if path in storage:
                    return storage[path]
                raise FileNotFoundError(path)

            def write_pdf_bytes(self, path, payload):
                storage[path] = payload

        repo_stub = _ReportRepoStub()
        audit_stub = _AuditRepoStub()
        policy = ReportAccessPolicy(ProjectAccessPolicy())

        # Email failure must NOT write audit log
        send_fail_uc = SendReportEmailUseCase(resolver, policy, repo_stub, email_svc, audit_stub, config=cfg)
        with self.assertRaises(ValidationError):
            send_fail_uc.execute(
                actor_id=ctx.actor.id,
                project_id=ctx.project.id,
                report_id=report_id,
                to_email="dest@example.com",
            )
        self.assertEqual(len(audit_stub.entries), 0)

        # Email success writes audit log synchronously
        ok_email = SimpleNamespace(send_report_email=lambda *a, **kw: None)
        send_ok_uc = SendReportEmailUseCase(resolver, policy, repo_stub, ok_email, audit_stub, config=cfg)
        out_email = send_ok_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            report_id=report_id,
            to_email="dest@example.com",
        )
        self.assertEqual(out_email["to"], "dest@example.com")
        self.assertFalse(out_email["async"])
        self.assertEqual(len(audit_stub.entries), 1)
        self.assertEqual(audit_stub.entries[0]["action"], AuditAction.REPORT_SENT_EMAIL)

        # Prerequisites & pagination use cases
        prereq_uc = CheckReportPrerequisitesUseCase(
            resolver,
            policy,
            SimpleNamespace(collect_pending=lambda _pid, _rt, currency="AOA": []),
        )
        prereq_res = prereq_uc.execute(actor_id=ctx.actor.id, project_id=ctx.project.id, report_type="bda", currency="usd")
        self.assertTrue(prereq_res["ready"])
        self.assertEqual(prereq_res["currency"], "USD")

        list_uc = ListReportsUseCase(resolver, policy, repo_stub)
        listed = list_uc.execute(actor_id=ctx.actor.id, project_id=ctx.project.id, limit=2, offset=1)
        self.assertEqual(len(listed["items"]), 2)
        self.assertEqual(listed["items"][0]["status"], "ready")

        # DownloadReportUseCase generates and caches XLSX for INTERNATIONAL
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash="c" * 64)
        agg_calls = []

        def _agg(_pid, report_currency="AOA", report_language="pt"):
            agg_calls.append(1)
            return bundle

        dl_uc = DownloadReportUseCase(
            resolver,
            policy,
            repo_stub,
            aggregator=SimpleNamespace(aggregate=_agg),
            config=cfg,
        )
        xlsx_bytes, fname, inline = dl_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            report_id=report_id,
            file_format="xlsx",
        )
        self.assertFalse(inline)
        self.assertTrue(fname.endswith(".xlsx"))
        self.assertEqual(len(agg_calls), 1)
        self.assertIn(f"{report_obj.pdf_storage_path}.xlsx", storage)
        # Second download hits cache (agg_calls stays 1)
        dl_uc.execute(
            actor_id=ctx.actor.id,
            project_id=ctx.project.id,
            report_id=report_id,
            file_format="xlsx",
        )
        self.assertEqual(len(agg_calls), 1)

    def test_pptx_tam_fx_fix_and_expansion_and_operational_slides(self) -> None:
        bundle, _, _, _ = _make_expansion_bundle(currency="USD", language="en")
        bundle.assumptions = {
            **(bundle.assumptions or {}),
            "opex_breakdown": [
                {"group": "Custos operacionais", "name": "Direct Operations", "annual_amount": 10000000},
                {"group": "Custos comerciais", "name": "Sales & Marketing", "annual_amount": 5000000},
            ],
        }
        usd_aoa = float(UNITS_PER_USD["AOA"])
        bundle.diagnostic = {
            "commercial": {
                "tam_aoa": usd_aoa * 1_000_000.0,
                "sam_aoa": usd_aoa * 500_000.0,
                "som_aoa": usd_aoa * 100_000.0,
                "avg_ticket_aoa": usd_aoa * 100.0,
                "client_ltv_aoa": usd_aoa * 1_000.0,
                "cagr_pct": 12.0,
                "market_share_pct": 10.0,
            }
        }
        pptx_bytes = PitchDeckPptxGenerator().generate(bundle, verification_url="https://example.com/v")
        prs = Presentation(io.BytesIO(pptx_bytes))
        all_texts = [
            sh.text
            for slide in prs.slides
            for sh in slide.shapes
            if hasattr(sh, "text") and sh.text
        ]
        joined = "\n".join(all_texts)
        self.assertTrue("2.7M USD" in joined or "M USD" in joined, joined)
        self.assertNotIn("831", joined)
        self.assertIn("08B", joined)
        self.assertIn("08C", joined)

    def test_academic_two_pass_toc_and_expansion_module(self) -> None:
        bundle, _, _, _ = _make_expansion_bundle(currency="AOA", language="pt")
        pdf_bytes = AcademicReportPdf(bundle, verification_url="https://example.com/v", qr_image_b64=None).build()
        text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("Pág.", text)
        self.assertIn("BROWNFIELD", text.upper())

    def test_indicators_excel_keeps_12_sheets_with_expansion_and_fx_scaling(self) -> None:
        bundle, _, _, analysis = _make_expansion_bundle(currency="AOA", language="pt")
        xlsx_bytes = IndicatorsExcelExporter().export(
            analysis,
            project_name=bundle.project.name,
            company_name=bundle.project.company_name,
            sector=bundle.project.sector,
            country="AO",
            currency="USD",
            exchange_rate=float(bundle.exchange_rate or 0.001096),
            assumptions=bundle.assumptions,
            calculation_hash="h" * 64,
            language="pt",
            cost_items=bundle.cost_items,
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        self.assertEqual(len(wb.sheetnames), 12)
        viab_text = " ".join(
            str(cell.value or "")
            for row in wb["Viabilidade"].iter_rows(values_only=False)
            for cell in row
        )
        self.assertIn("EXPANSÃO", viab_text.upper())

    def test_bda_excel_english_taxonomy_expansion_and_fada_currency_clean(self) -> None:
        bundle, _, _, _ = _make_expansion_bundle(currency="USD", language="en")
        bundle.assumptions["sector"] = "fintech"
        bundle.project.sector = "fintech"
        bda_bytes = BdaExcelExporter().export(bundle)
        wb = openpyxl.load_workbook(io.BytesIO(bda_bytes), data_only=False)
        ep_text = " ".join(str(c.value or "") for row in wb["Mapas - EP"].iter_rows() for c in row)
        ind_text = " ".join(str(c.value or "") for row in wb["Indicadores"].iter_rows() for c in row)
        self.assertIn("OPERATIONAL", ep_text.upper())
        self.assertIn("EXPANSION", ind_text.upper())

        fintech_bundle, _, _, _ = _build_fintech_bundle()
        fintech_bundle.project.currency = "USD"
        fintech_bundle.report_currency = "USD"
        fada_bytes = FadaReportPdf(fintech_bundle, verification_url="https://example.com/v", qr_image_b64=None).build()
        fada_text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(fada_bytes)).pages)
        self.assertNotIn("hectares", fada_text.lower())
        self.assertIn("USD", fada_text)

        mz_bundle, _, _, _ = _build_bundle(currency="MZN", verification_hash="m" * 64)
        mz_bundle.project.country = "MZ"
        intl_bytes = InternationalReportPdf(mz_bundle, verification_url="https://example.com/v", qr_image_b64=None).build()
        intl_text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(intl_bytes)).pages)
        self.assertNotIn("Legislação de Angola", intl_text)


if __name__ == "__main__":
    unittest.main()
