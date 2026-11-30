"""Testes P0, P1 e P2 da auditoria ao Módulo Ingestão (FX, fontes dinâmicas Admin, cache TTL, filtros anti-ruído e origem de preços)."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.application.interfaces.market_scraper import IMarketScraper, ScrapedProduct
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.fx_service import UNITS_PER_USD
from app.application.use_cases.ingestion.auto_ingestion import RunAutoIngestionUseCase
from app.config import Config
from app.domain.catalog.angolan_market_price_board import (
    MARKET_BOARD_VALID_AS_OF,
    lookup_market_board,
)
from app.domain.catalog.sector_item_catalog import CatalogItem
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.data_source import DataSource
from app.domain.enums.project_sector import ProjectSector
from app.infrastructure.scraping.generic_html_scraper import (
    GenericHtmlMarketplaceScraper,
    filter_relevant_products,
)
from app.infrastructure.scraping.http_utils import (
    clear_scrape_cache,
    convert_scraped_price,
    detect_currency_from_text,
)
from app.infrastructure.scraping.scraping_orchestrator import ScrapingOrchestrator


class _DummyHashService:
    def hash_dict(self, d):
        return "h-" + str(abs(hash(frozenset((str(k), str(v)) for k, v in d.items()))))

    def hash_chain(self, *parts):
        return "chain-" + "-".join(parts)[:48]

    def hash_string(self, s):
        return "s-" + s[:16]


class _DummyCtxResolver:
    def __init__(self, country: Country, currency: Currency):
        self._ctx = SimpleNamespace(
            actor=SimpleNamespace(id=uuid4(), role="admin"),
            project=SimpleNamespace(
                id=uuid4(),
                name="Projeto SADC",
                company_name="Empresa SADC",
                company_tax_id="NIF123",
                sector=ProjectSector.ROADS_BRIDGES,
                country=country,
                currency=currency,
            ),
        )

    def resolve(self, _a, _p):
        return self._ctx

    def require_ingest(self, _ctx):
        return None


class _DummyCatalog:
    def __init__(self, items: list[CatalogItem]):
        self._items = items

    def list_for_sector(self, _sec: str) -> list[CatalogItem]:
        return self._items


class _DummyScrapingRepo:
    def __init__(self, rows: list[dict] | None = None):
        self._rows = rows or []
        self.created_results: list[dict] = []

    def get_active_sources(self):
        return self._rows

    def create_job(self, **_kw):
        return SimpleNamespace(id=uuid4())

    def update_job_status(self, job_id, **_kw):
        return SimpleNamespace(id=job_id)

    def create_results(self, payloads):
        self.created_results.extend(payloads)
        return []


class _DummyCostItemsRepo:
    def __init__(self):
        self.created: list = []

    def find_by_project(self, _pid):
        return []

    def create(self, **kw):
        obj = SimpleNamespace(
            id=uuid4(),
            project_id=kw["project_id"],
            item_type=kw["item_type"],
            category=kw["category"],
            description=kw["description"],
            quantity=kw["quantity"],
            unit=kw["unit"],
            unit_price=kw["unit_price"],
            total_amount=(kw["quantity"] * kw["unit_price"]).quantize(Decimal("0.01")),
            currency=kw["currency"],
            source=kw["source"],
            data_hash=kw["data_hash"],
            supplier_name=kw["supplier_name"],
            supplier_nif=kw["supplier_nif"],
            supplier_url=kw["supplier_url"],
            metadata=kw["metadata"],
            created_at=None,
        )
        self.created.append(obj)
        return obj


class _DummyBudgetRepo:
    def next_budget_number(self):
        return "ORC-TEST-001"

    def create_budget(self, **kw):
        return SimpleNamespace(
            id=uuid4(),
            project_id=kw["project_id"],
            budget_number=kw["budget_number"],
            title=kw["title"],
            total_amount=kw["total_amount"],
            currency=kw["currency"],
            verification_hash=kw["verification_hash"],
            qr_code_data=kw["qr_code_data"],
            qr_code_image=kw["qr_code_image"],
            status=SimpleNamespace(value="draft"),
            created_at=None,
            approved_at=None,
        )


class _DummyAuditRepo:
    def create(self, **_kw):
        return None


class _DummyQrService:
    def generate(self, url):
        return SimpleNamespace(data=url, image_base64="b64")


class _CountingScraper(IMarketScraper):
    def __init__(self, code: str, price: Decimal, name: str):
        self._code = code
        self._price = price
        self._name = name
        self.calls = 0

    @property
    def source_code(self) -> str:
        return self._code

    def search(self, query: str, *, currency: str = "AOA") -> list[ScrapedProduct]:
        self.calls += 1
        return [
            ScrapedProduct(
                source=self._code,
                supplier_name=self._code,
                product_name=self._name,
                price=self._price,
                currency=currency,
                product_url=f"https://{self._code}.example/{query}",
            )
        ]


class TestIngestionAuditFixes(unittest.TestCase):
    def setUp(self):
        clear_scrape_cache()

    def test_market_board_and_sector_reference_convert_fx_from_aoa(self):
        # P0: 18.500.000 AOA para tractor agrícola NÃO pode virar 18.500.000 USD!
        aoa_offers = lookup_market_board("tractor", currency="AOA")
        usd_offers = lookup_market_board("tractor", currency="USD")
        zar_offers = lookup_market_board("tractor", currency="ZAR")
        self.assertEqual(aoa_offers[0].price, Decimal("18500000.00"))
        expected_usd = Decimal(str(round(18500000 / UNITS_PER_USD["AOA"], 2))).quantize(Decimal("0.01"))
        self.assertEqual(usd_offers[0].price, expected_usd)
        self.assertEqual(usd_offers[0].currency, "USD")
        self.assertLess(zar_offers[0].price, Decimal("500000.00"))

        # HTML Kz extraído para projecto USD converte para USD
        html = '<a href="/p/1">Computador Portátil Dell i5 — 915.000 Kz</a>'
        scraper = GenericHtmlMarketplaceScraper(
            code="test_ao",
            name="Loja AO",
            base_url="https://loja.co.ao",
            search_urls=["https://loja.co.ao/?s={q}"],
            default_currency="AOA",
        )
        extracted = scraper._extract(html, "computador portátil", "USD", "https://loja.co.ao")
        self.assertEqual(len(extracted), 1)
        self.assertEqual(extracted[0].currency, "USD")
        self.assertEqual(extracted[0].price, Decimal("1000.00"))
        self.assertEqual(detect_currency_from_text("ZAR 12.500"), "ZAR")
        self.assertEqual(convert_scraped_price(Decimal("915000"), "AOA", "USD"), Decimal("1000.00"))

    def test_auto_ingestion_fx_conversion_and_honest_provenance(self):
        items = [
            CatalogItem(
                key="rd_terr",
                item_type="capex",
                category="Obra Civil",
                description="Terraplanagem rodoviária",
                quantity=Decimal("1"),
                unit="lote",
                search_query="terraplanagem",
                pricing_mode="reference",
                reference_price=Decimal("91500000"),  # = $100,000 USD
                reference_note="Referência engenharia civil",
            ),
            CatalogItem(
                key="ag_trator",
                item_type="capex",
                category="Equipamento",
                description="Tractor agrícola 4x4",
                quantity=Decimal("1"),
                unit="un",
                search_query="tractor",
                pricing_mode="scrape",
            ),
        ]
        cost_repo = _DummyCostItemsRepo()
        uc = RunAutoIngestionUseCase(
            context_resolver=_DummyCtxResolver(Country.SOUTH_AFRICA, Currency.USD),  # type: ignore[arg-type]
            catalog=_DummyCatalog(items),  # type: ignore[arg-type]
            orchestrator=ScrapingOrchestrator(scrapers=[]),
            scraping_repository=_DummyScrapingRepo(),  # type: ignore[arg-type]
            cost_item_repository=cost_repo,  # type: ignore[arg-type]
            budget_repository=_DummyBudgetRepo(),  # type: ignore[arg-type]
            audit_trail_repository=_DummyAuditRepo(),  # type: ignore[arg-type]
            hash_builder=CostItemHashBuilder(_DummyHashService()),  # type: ignore[arg-type]
            hash_service=_DummyHashService(),  # type: ignore[arg-type]
            qr_service=_DummyQrService(),  # type: ignore[arg-type]
            config=Config(),
        )
        res = uc.execute(
            actor_id=uuid4(),
            project_id=uuid4(),
            generate_proforma=False,
        )
        self.assertEqual(len(cost_repo.created), 2)
        road_item, tractor_item = cost_repo.created
        # USD convertido (~$100,000.00 e ~$20,218.58, nunca 91.5M USD ou 18.5M USD!)
        self.assertEqual(road_item.unit_price, Decimal("100000.00"))
        self.assertEqual(road_item.source, DataSource.MANUAL)
        self.assertEqual(road_item.metadata["price_origin_tier"], "sector_benchmark_reference")

        self.assertLess(tractor_item.unit_price, Decimal("25000.00"))
        self.assertEqual(tractor_item.source, DataSource.MANUAL)
        self.assertEqual(tractor_item.metadata["price_origin_tier"], "market_board_reference")
        self.assertEqual(tractor_item.metadata["price_valid_as_of"], MARKET_BOARD_VALID_AS_OF)
        self.assertFalse(res["transparency_document"]["lines"][1]["from_marketplace"])

    def test_dynamic_admin_sources_ttl_cache_and_anti_accessory_outlier_guard(self):
        # P0: Fontes criadas na BD pelo Admin registam-se dinamicamente e priorizam país
        orch = ScrapingOrchestrator(scrapers=[])
        reg = orch.register_dynamic_sources(
            [
                {
                    "code": "takealot_za",
                    "name": "Takealot ZA",
                    "base_url": "https://www.takealot.com",
                    "country": "ZA",
                    "is_active": True,
                    "config": {"currency": "ZAR"},
                },
                {
                    "code": "loja_ao",
                    "name": "Loja AO",
                    "base_url": "https://loja.co.ao",
                    "country": "AO",
                    "is_active": True,
                    "config": {},
                },
            ]
        )
        self.assertEqual(set(reg), {"takealot_za", "loja_ao"})
        self.assertEqual(
            orch.prioritize_for_country(["loja_ao", "takealot_za"], "ZA"),
            ["takealot_za", "loja_ao"],
        )

        # P1: TTL cache evita chamadas repetidas ao mesmo scraper
        s1 = _CountingScraper("mock_src", Decimal("500.00"), "Computador Portátil HP")
        cached_orch = ScrapingOrchestrator(scrapers=[s1])
        first = cached_orch.search("computador portátil", ["mock_src"], currency="USD", use_market_board=False)
        second = cached_orch.search("computador portátil", ["mock_src"], currency="USD", use_market_board=False)
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertEqual(s1.calls, 1)

        # P2: Anti-acessório filtra carregador/mochila de portátil
        filtered = filter_relevant_products(
            [
                ScrapedProduct("a", "A", "Carregador de computador portátil 65W", Decimal("25.00"), "USD", None),
                ScrapedProduct("b", "B", "Computador Portátil Dell Latitude 16GB", Decimal("850.00"), "USD", None),
            ],
            "computador portátil",
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].source, "b")


if __name__ == "__main__":
    unittest.main()
