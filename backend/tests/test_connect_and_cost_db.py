"""Testes do ViabilizA+ Connect, Data Standardizer, Africa Cost Intelligence Platform & API Keys."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.application.services.fx_service import reset_runtime_fx_rates
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.connect.connect_cost_use_cases import (
    ApplyConnectFeedToIpoUseCase,
    EstimateProjectCostingUseCase,
    ExportVmicoMarketPdfUseCase,
    ForecastProductPriceUseCase,
    ForecastProductSalesUseCase,
    GenerateDynamicBudgetUseCase,
    GetCanonicalCompanyFinancialsUseCase,
    GetExternalBenchmarksStatusUseCase,
    ImportErpInvoicesUseCase,
    IngestMarketPriceUseCase,
    LearnProductAliasUseCase,
    ListErpInvoicesUseCase,
    ListVmicoBudgetTemplatesUseCase,
    ManageConnectApiKeysUseCase,
    QueryPriceBenchmarkUseCase,
    QueryPriceHistoryUseCase,
    QueryPricesUseCase,
    QuerySectorIndicesUseCase,
    StandardizeBankFeedUseCase,
    StandardizeErpFeedUseCase,
)
from app.domain.services.vmico_budget_engine import (
    compute_vmico_investcontrol_risk_alerts,
    get_seed_budget_templates,
    safe_eval_formula,
)
from app.domain.catalog.cost_intelligence_seed import (
    get_seed_cost_products,
    get_seed_market_prices,
)
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.enums.user_role import UserRole
from tests.test_ipo_valuation_module import _StubSubRepo
from tests.test_viabiliza_markets import _MemMandateRepo


class _MemConnectCostRepo:
    def __init__(self) -> None:
        self.products = get_seed_cost_products()
        self.prices, self.history = get_seed_market_prices()
        self.feeds: list[dict] = []
        self.keys: dict[str, dict] = {}
        self.aliases: list[dict] = []
        self.invoices: list[dict] = []
        self.benchmarks: list[dict] = []
        self.icp_cache: list[dict] = []
        self.numbeo_cache: list[dict] = []

    def list_products(self, *, category=None):
        if category and category != "all":
            return [p for p in self.products if p["category"] == category]
        return list(self.products)

    def list_prices(self, *, country_code=None, product_code=None, province=None, category=None):
        allowed = {p["product_code"] for p in self.list_products(category=category)}
        out = []
        for r in self.prices:
            if category and category != "all" and r["product_code"] not in allowed:
                continue
            if country_code and country_code != "ALL" and r["country_code"].upper() != country_code.upper():
                continue
            if product_code and r["product_code"] != product_code:
                continue
            if province and province != "ALL" and r["province"].lower() != province.lower():
                continue
            out.append(dict(r))
        return out

    def add_market_price(self, row):
        item = {**row, "id": str(uuid4()), "collected_at": "2026-12-04"}
        self.prices.insert(0, item)
        self.history.append(
            {
                "product_code": row["product_code"],
                "country_code": row["country_code"],
                "province": row["province"],
                "period_ym": "2026-12",
                "average_price": float(row["price"]),
                "minimum_price": float(row["price"]),
                "maximum_price": float(row["price"]),
                "currency": row["currency"],
                "sample_count": 1,
            }
        )
        return item

    def list_price_history(self, *, product_code, country_code=None, province=None):
        out = [h for h in self.history if h["product_code"] == product_code]
        if country_code and country_code != "ALL":
            out = [h for h in out if h["country_code"].upper() == country_code.upper()]
        if province and province != "ALL":
            out = [h for h in out if h["province"].lower() == province.lower()]
        return out

    def save_normalized_feed(self, row):
        item = {**row, "id": str(uuid4()), "created_at": datetime.now(timezone.utc).isoformat()}
        self.feeds.insert(0, item)
        return item

    def list_normalized_feeds(self, *, owner_id, feed_kind=None):
        out = [f for f in self.feeds if str(f["owner_id"]) == str(owner_id)]
        if feed_kind:
            out = [f for f in out if f["feed_kind"] == feed_kind]
        return out

    def create_api_key(self, row):
        kid = str(uuid4())
        item = {**row, "id": kid, "requests_count": 0, "last_used_at": None, "is_active": True, "created_at": datetime.now(timezone.utc).isoformat()}
        self.keys[kid] = item
        return {k: v for k, v in item.items() if k != "key_hash"}

    def list_api_keys(self, *, owner_id):
        return [{k: v for k, v in it.items() if k != "key_hash"} for it in self.keys.values() if str(it["owner_id"]) == str(owner_id)]

    def revoke_api_key(self, *, owner_id, key_id):
        it = self.keys.get(str(key_id))
        if not it or str(it["owner_id"]) != str(owner_id):
            return False
        it["is_active"] = False
        return True

    def record_api_key_usage(self, *, key_hash):
        for it in self.keys.values():
            if it["key_hash"] == key_hash and it["is_active"]:
                it["requests_count"] += 1
                return it
        return None

    def list_product_aliases(self):
        return list(self.aliases)

    def save_product_alias(self, row):
        self.aliases = [a for a in self.aliases if a["alias_normalized"] != row["alias_normalized"]]
        item = {**row, "id": str(uuid4())}
        self.aliases.insert(0, item)
        return item

    def save_erp_invoice(self, *, header, lines):
        item = {**header, "id": str(uuid4()), "lines": list(lines), "created_at": datetime.now(timezone.utc).isoformat()}
        self.invoices.insert(0, item)
        return item

    def list_erp_invoices(self, *, owner_id, limit=30):
        return [i for i in self.invoices if str(i["owner_id"]) == str(owner_id)][:limit]

    def upsert_price_benchmark(self, row):
        self.benchmarks = [
            b
            for b in self.benchmarks
            if not (b["product_code"] == row["product_code"] and b["country_code"] == row["country_code"] and b.get("city") == row.get("city"))
        ]
        self.benchmarks.insert(0, dict(row))
        return row

    def list_price_benchmarks(self, *, country_code=None, product_code=None):
        out = list(self.benchmarks)
        if country_code and country_code != "ALL":
            out = [b for b in out if b["country_code"] == country_code.upper()]
        if product_code:
            out = [b for b in out if b["product_code"] == product_code.lower()]
        return out

    def upsert_sector_indices(self, rows):
        return list(rows)

    def upsert_price_forecasts(self, rows):
        return list(rows)

    def upsert_sales_forecasts(self, rows):
        return list(rows)

    def list_budget_templates(self):
        return get_seed_budget_templates()

    def upsert_external_icp_cache(self, rows):
        by_cc = {r["country_code"]: dict(r) for r in self.icp_cache}
        for r in rows:
            by_cc[r["country_code"]] = dict(r)
        self.icp_cache = list(by_cc.values())
        return self.icp_cache

    def list_external_icp_cache(self):
        return list(self.icp_cache)

    def upsert_external_numbeo_cache(self, rows):
        self.numbeo_cache.extend(rows)
        return list(rows)

    def list_external_numbeo_cache(self, *, country_code=None, city=None):
        out = list(self.numbeo_cache)
        if country_code and country_code != "ALL":
            out = [r for r in out if r["country_code"].upper() == country_code.upper()]
        if city and city.lower() not in ("all", "todas"):
            out = [r for r in out if r["city"].lower() == city.lower()]
        return out


class ConnectAndCostDbTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_runtime_fx_rates()
        self.repo = _MemConnectCostRepo()
        self.sub_repo = _StubSubRepo(plan_code="ipo_advisory")
        self.sub_svc = SubscriptionService(self.sub_repo)
        self.ipo_ent = IpoEntitlementService(self.sub_repo, self.sub_svc)
        self.user = SimpleNamespace(id=uuid4(), role=UserRole.FINANCIAL, email="consultor@viabiliza.ao")

    def test_erp_saft_and_banking_standardization_plus_ipo_apply(self) -> None:
        # 1) CSV Primavera/Sage -> Schema Canónico
        erp_csv = (
            "Conta;Valor\n"
            "Volume de Negocios;180000000\n"
            "CMVMC;95000000\n"
            "FSE;30000000\n"
            "Resultado Liquido;32000000\n"
            "Activo Total;240000000\n"
            "Passivo Total;90000000\n"
        ).encode("utf-8")
        res_erp = StandardizeErpFeedUseCase(self.repo).execute(
            user=self.user,
            source_system="primavera",
            company_name="Fabrica Huambo SA",
            period_label="2025",
            currency="AOA",
            filename="balancete_primavera.csv",
            raw_bytes=erp_csv,
        )
        can = res_erp["canonical"]
        self.assertEqual(can["revenue"], 180_000_000.0)
        self.assertEqual(can["ebitda"], 55_000_000.0)
        self.assertEqual(can["equity"], 150_000_000.0)

        # 2) SAF-T AO XML
        saft_xml = b"<AuditFile><Header><CompanyName>Angola SA</CompanyName><FiscalYear>2025</FiscalYear><CurrencyCode>AOA</CurrencyCode></Header><SourceDocuments><SalesInvoices><TotalCredit>120000000</TotalCredit></SalesInvoices></SourceDocuments></AuditFile>"
        res_saft = StandardizeErpFeedUseCase(self.repo).execute(
            user=self.user,
            source_system="saft_ao",
            company_name="Fallback SA",
            period_label="2025",
            currency="AOA",
            filename="saft_ao.xml",
            raw_bytes=saft_xml,
        )
        self.assertEqual(res_saft["canonical"]["company"], "Angola SA")
        self.assertEqual(res_saft["canonical"]["revenue"], 120_000_000.0)

        # 3) Banking CSV
        bank_csv = "Data;Descricao;Credito;Debito;Saldo\n2026-11-01;Deposito;500000;0;1200000\n2026-11-05;Fornecedor;0;350000;850000\n".encode("utf-8")
        res_bk = StandardizeBankFeedUseCase(self.repo).execute(
            user=self.user,
            bank_code="bai",
            account_number="AO060040",
            currency="AOA",
            filename="extrato_bai.csv",
            raw_bytes=bank_csv,
        )
        self.assertEqual(res_bk["canonical"]["inflows"], 500_000.0)
        self.assertEqual(res_bk["canonical"]["outflows"], 350_000.0)
        self.assertEqual(res_bk["canonical"]["balance"], 850_000.0)

        gw = GetCanonicalCompanyFinancialsUseCase(self.repo).execute(owner_id=self.user.id)
        self.assertIsNotNone(gw["latest_financials"])
        self.assertIsNotNone(gw["latest_banking"])

        # 4) Injectar no Mandato IPO
        mandate = IpoMandate(
            id=uuid4(),
            owner_id=self.user.id,
            client_company_id=None,
            project_id=None,
            company_name="Fabrica Huambo SA",
            exchange_code="BODIVA",
            listing_segment="MBA",
            country="AO",
            currency="AOA",
            sector="manufacturing",
            is_fintech=False,
            auditor_name="KPMG",
            legal_advisor="Legal",
            lead_coordinator="BAI",
            historical_financials=[],
            valuation_inputs={},
            readiness_checklist={},
            last_valuation_result={},
            status="structuring",
            last_calculated_at=datetime.now(timezone.utc),
        )
        m_repo = _MemMandateRepo(mandate)
        ipo_res = ApplyConnectFeedToIpoUseCase(self.repo, m_repo, self.ipo_ent).execute(
            user=self.user,
            mandate_id=mandate.id,
            feed_id=res_erp["feed"]["id"],
        )
        self.assertEqual(ipo_res["imported_period"], "2025")
        self.assertIn("football_field", ipo_res["mandate"]["last_valuation_result"])

    def test_cost_db_prices_history_and_parametric_costing(self) -> None:
        pr = QueryPricesUseCase(self.repo, None).execute(country_code="AO", product_code="cimento_50kg", province="Luanda")
        self.assertEqual(pr["total"], 1)
        self.assertGreater(pr["items"][0]["averagePrice"], 5000.0)

        hist = QueryPriceHistoryUseCase(self.repo, None).execute(product_code="cimento_50kg", country_code="AO", province="Luanda")
        self.assertGreaterEqual(len(hist["history"]), 6)

        IngestMarketPriceUseCase(self.repo).execute(
            user=self.user,
            payload={"product_code": "cimento_50kg", "country_code": "AO", "province": "Luanda", "price": 6900.0, "currency": "AOA"},
        )

        costing_luanda = EstimateProjectCostingUseCase(self.repo, None).execute(
            project_type="factory", country_code="AO", province="Luanda", area_m2=5000, employees=120, currency="AOA"
        )
        costing_huambo = EstimateProjectCostingUseCase(self.repo, None).execute(
            project_type="factory", country_code="AO", province="Huambo", area_m2=5000, employees=120, currency="AOA"
        )
        self.assertGreater(costing_luanda["totalCost"], 0.0)
        self.assertEqual(costing_luanda["totalCost"], costing_luanda["capexTotal"])
        self.assertGreater(costing_luanda["opexTotalAnnual"], 0.0)
        self.assertEqual(len(costing_luanda["capexItems"]), 4)
        self.assertEqual(len(costing_luanda["opexItems"]), 4)
        self.assertTrue(all(it["item_type"] == "capex" for it in costing_luanda["capexItems"]))
        self.assertTrue(all(it["item_type"] == "opex" for it in costing_luanda["opexItems"]))
        self.assertEqual(len(costing_huambo["suggestedProjectItems"]), 5)
        self.assertNotEqual(costing_luanda["totalCost"], costing_huambo["totalCost"])

    def test_api_key_lifecycle_and_metering(self) -> None:
        mgr = ManageConnectApiKeysUseCase(self.repo)
        created = mgr.create_key(user=self.user, key_name="Core Bancario BAI")
        secret = created["plain_secret_once"]
        self.assertTrue(secret.startswith("vbz_live_"))

        auth1 = mgr.authenticate_key(secret)
        self.assertIsNotNone(auth1)
        self.assertEqual(auth1["requests_count"], 1)

        mgr.revoke_key(user=self.user, key_id=created["api_key"]["id"])
        self.assertIsNone(mgr.authenticate_key(secret))

    def test_catalog_has_100_items_per_sector_and_regional_fallback(self) -> None:
        all_prods = self.repo.list_products()
        self.assertEqual(len(all_prods), 700)
        counts: dict[str, int] = {}
        for p in all_prods:
            counts[p["category"]] = counts.get(p["category"], 0) + 1
        for cat in ("construction", "energy", "equipment", "agriculture", "labor", "logistics", "technology"):
            self.assertEqual(counts.get(cat), 100)

        uc = QueryPricesUseCase(self.repo, None)  # type: ignore[arg-type]
        res_energy_huambo = uc.execute(country_code="AO", province="Huambo", category="energy", display_currency="AOA")
        self.assertEqual(res_energy_huambo["categoryCounts"]["energy"], 100)
        self.assertEqual(len(res_energy_huambo["items"]), 100)

    def test_auto_ingestion_resolves_cost_db_for_non_ao_capex_and_opex(self) -> None:
        from decimal import Decimal
        from app.application.use_cases.ingestion.auto_ingestion import RunAutoIngestionUseCase
        from app.domain.catalog.sector_item_catalog import CatalogItem

        capex_item = CatalogItem(
            key="cimento_obra",
            item_type="capex",
            category="Construção",
            description="Cimento Portland 42.5R (50kg)",
            quantity=Decimal("100"),
            unit="Saco 50kg",
            search_query="cimento 50kg",
            pricing_mode="hybrid",
            reference_price=Decimal("5800"),
        )
        opex_item = CatalogItem(
            key="gasoleo_opex",
            item_type="opex",
            category="Combustível",
            description="Gasóleo rodoviário operacional",
            quantity=Decimal("500"),
            unit="Litro",
            search_query="gasoleo litro",
            pricing_mode="hybrid",
            reference_price=Decimal("300"),
        )
        dummy_uc = RunAutoIngestionUseCase(
            context_resolver=SimpleNamespace(),
            catalog=SimpleNamespace(),
            orchestrator=SimpleNamespace(search=lambda *a, **kw: []),
            scraping_repository=SimpleNamespace(),
            cost_item_repository=SimpleNamespace(),
            budget_repository=SimpleNamespace(),
            audit_trail_repository=SimpleNamespace(),
            hash_builder=SimpleNamespace(),
            hash_service=SimpleNamespace(),
            qr_service=SimpleNamespace(),
            config=SimpleNamespace(),
            connect_cost_repository=self.repo,
        )
        rows = self.repo.list_prices(country_code="ZA")
        res_capex = dummy_uc._resolve_price(capex_item, [], currency="ZAR", country="ZA", cost_db_rows=rows)
        res_opex = dummy_uc._resolve_price(opex_item, [], currency="ZAR", country="ZA", cost_db_rows=rows)
        self.assertEqual(res_capex["source"], "africa_cost_db")
        self.assertEqual(res_opex["source"], "africa_cost_db")
        self.assertGreater(res_capex["unit_price"], Decimal("0"))
        self.assertGreater(res_opex["unit_price"], Decimal("0"))

    def test_vmico_erp_invoice_mapping_outliers_and_benchmarks(self) -> None:
        # 1) Ensinar alias customizado no Mapping Engine
        alias_saved = LearnProductAliasUseCase(self.repo).execute(
            raw_description="Saco Cimangola Especial 50Kg Obra",
            product_code="cimento_50kg",
            source_system="primavera",
        )
        self.assertEqual(alias_saved["product_code"], "cimento_50kg")

        # 2) Importar fatura ERP com variações nominais e 1 outlier extremo (95.000 AOA por saco)
        imp = ImportErpInvoicesUseCase(self.repo).execute(
            owner_id=self.user.id,
            payload={
                "company_id": 12,
                "company_name": "Construtora Planalto Lda",
                "source_system": "primavera",
                "invoice_number": "FA-2026-101",
                "supplier": "Armazém Construção Huambo",
                "country": "AO",
                "province": "Luanda",
                "currency": "AOA",
                "items": [
                    {"description": "Cimento Portland 50kg", "quantity": 120, "unit_price": 6200},
                    {"description": "Saco Cimangola Especial 50Kg Obra", "quantity": 80, "unit_price": 6350},
                    {"description": "Cimento CEM II", "quantity": 5, "unit_price": 95000},
                    {"description": "Gasoleo Rodoviario Frota", "quantity": 500, "unit_price": 305},
                ],
            },
        )
        self.assertEqual(imp["total_lines"], 4)
        self.assertEqual(imp["mapped_lines"], 4)
        self.assertEqual(imp["observations_published"], 4)
        self.assertEqual(imp["outliers_flagged"], 1)

        inv_list = ListErpInvoicesUseCase(self.repo).execute(owner_id=self.user.id)
        self.assertEqual(inv_list["total"], 1)
        self.assertEqual(inv_list["items"][0]["invoice_number"], "FA-2026-101")

        # 3) Consultar Benchmark cruzado (ERP vs Numbeo vs ICP) via nome natural ("cement")
        bm = QueryPriceBenchmarkUseCase(self.repo).execute(
            item_query="cement",
            country_code="AO",
            city="Luanda",
            display_currency="AOA",
        )
        self.assertEqual(bm["product_code"], "cimento_50kg")
        self.assertIsNotNone(bm["erp_average"])
        # Outlier de 95.000 não pode contaminar a média ERP (~6275 AOA)
        self.assertLess(bm["erp_average"], 10000)
        self.assertGreater(bm["outlier_count"], 0)
        self.assertGreater(bm["numbeo"], 0)
        self.assertGreater(bm["icp"], 0)
        self.assertIsNotNone(bm["deviation_numbeo"])
        self.assertIsNotNone(bm["deviation_icp"])
        self.assertGreater(bm["confidence_score"], 0.4)

        # 4) Listagem sem item específico devolve tabela comparativa de âncoras
        bm_list = QueryPriceBenchmarkUseCase(self.repo).execute(country_code="AO")
        self.assertGreaterEqual(bm_list["total"], 5)

    def test_vmico_sector_indices_forecasts_and_market_pdf(self) -> None:
        # 1) Índices Compostos Base 100 (Construção, Industrial, Agricultura)
        idx_res = QuerySectorIndicesUseCase(self.repo).execute(country_code="AO", display_currency="AOA")
        self.assertIn("construction", idx_res["indices"])
        self.assertIn("industrial", idx_res["indices"])
        self.assertIn("agriculture", idx_res["indices"])
        self.assertGreater(idx_res["indices"]["construction"]["current_index"], 95.0)
        self.assertGreaterEqual(len(idx_res["indices"]["construction"]["series"]), 6)

        # 2) Previsão NumPy Holt-Winters de Preço (6 meses à frente com banda inf/sup)
        px_fc = ForecastProductPriceUseCase(self.repo).execute(
            item_query="cement",
            country_code="AO",
            province="Luanda",
            horizon_months=6,
            display_currency="AOA",
        )
        self.assertEqual(px_fc["product_code"], "cimento_50kg")
        self.assertEqual(px_fc["model_name"], "holt_damped_numpy")
        self.assertEqual(len(px_fc["forecast"]), 6)
        first_pt = px_fc["forecast"][0]
        self.assertLessEqual(first_pt["lower_bound"], first_pt["predicted_price"])
        self.assertGreaterEqual(first_pt["upper_bound"], first_pt["predicted_price"])

        # 3) Previsão de Vendas (SalesForecast: sazonalidade SADC + PIB AEO)
        sales_fc = ForecastProductSalesUseCase(self.repo).execute(
            product_code="cimento_50kg",
            country_code="AO",
            province="Luanda",
            base_monthly_volume=12000,
            horizon_months=12,
            display_currency="AOA",
        )
        self.assertEqual(len(sales_fc["forecast"]), 12)
        self.assertGreater(sales_fc["total_predicted_volume"], 100000)
        self.assertGreater(sales_fc["total_predicted_revenue"], 500000000)

        # 4) Relatório Executivo PDF de Mercado V-MICO
        pdf_out = ExportVmicoMarketPdfUseCase(self.repo).execute(
            item_query="cimento_50kg",
            country_code="AO",
            city="Luanda",
            display_currency="AOA",
            horizon_months=6,
        )
        self.assertTrue(pdf_out["filename"].endswith(".pdf"))
        self.assertTrue(pdf_out["pdf_bytes"].startswith(b"%PDF-"))
        self.assertGreater(len(pdf_out["pdf_bytes"]), 4000)

    def test_vmico_dynamic_budget_generator_and_investcontrol_risk_bridge(self) -> None:
        # 1) AST formula security guard
        self.assertAlmostEqual(safe_eval_formula("max(100, capacity * 0.14)", {"capacity": 10000}), 1400.0, places=6)
        with self.assertRaises(ValueError):
            safe_eval_formula("__import__('os').system('echo x')", {"capacity": 100})

        # 2) Listar templates dinâmicos & gerar orçamento water_factory (capacity=10000)
        tpls = ListVmicoBudgetTemplatesUseCase(self.repo).execute()
        codes = {t["template_code"] for t in tpls["items"]}
        self.assertIn("water_factory", codes)

        captured_bulk: dict = {}

        class _FakeBulkCreator:
            def execute(self, *, actor_id, project_id, items_data):
                captured_bulk["actor_id"] = actor_id
                captured_bulk["project_id"] = project_id
                captured_bulk["items_data"] = items_data
                return {"created": len(items_data), "skipped_duplicates": 0}

        proj_id = uuid4()
        budget = GenerateDynamicBudgetUseCase(
            self.repo,
            bulk_creator=_FakeBulkCreator(),
        ).execute(
            project_type="water_factory",
            country_code="AO",
            province="Luanda",
            capacity=10000,
            display_currency="AOA",
            target_project_id=proj_id,
            actor_id=self.user.id,
        )
        self.assertEqual(budget["template_code"], "water_factory")
        self.assertGreater(budget["capex_total"], 0)
        self.assertGreater(budget["opex_annual_total"], 0)
        self.assertEqual(captured_bulk["project_id"], proj_id)
        self.assertGreaterEqual(len(captured_bulk["items_data"]), 5)
        self.assertEqual(budget["injected_to_project"]["created"], len(captured_bulk["items_data"]))

        # 3) Bridge V-MICO -> InvestControl 360: simular alta de +22% no cimento -> alerta HIGH & impacto EAC
        self.repo.add_market_price(
            {
                "product_code": "cimento_50kg",
                "product_name": "Cimento 50kg",
                "country_code": "AO",
                "province": "Luanda",
                "supplier_name": "ERP Inflacionado",
                "price": 9800.0,
                "currency": "AOA",
                "unit": "Saco 50kg",
                "source_type": "erp_invoice",
                "quality_status": "VALID",
            }
        )
        risk = compute_vmico_investcontrol_risk_alerts(
            sector="construction",
            country_code="AO",
            currency="AOA",
            baseline_capex_total=120_000_000.0,
            baseline_opex_annual=25_000_000.0,
            current_evm={"bac": 120_000_000.0, "eac": 122_000_000.0, "cpi": 0.98, "weighted_physical_pct": 25.0},
            products=self.repo.list_products(),
            live_prices=self.repo.list_prices(country_code="AO"),
        )
        self.assertGreater(risk["alerts_count"], 0)
        self.assertGreater(risk["estimated_eac_exposure_delta"], 0)
        self.assertGreater(risk["projected_eac_with_market_drift"], 122_000_000.0)

    def test_vmico_live_icp_and_numbeo_provenance(self) -> None:
        # 1) Estado inicial transparente (sem cache ainda -> fallback explícito)
        st0 = GetExternalBenchmarksStatusUseCase(self.repo, numbeo_api_key="").execute(country_code="ZA")
        self.assertFalse(st0["icp_live_cached"])
        self.assertFalse(st0["numbeo_api_configured"])

        bm0 = QueryPriceBenchmarkUseCase(self.repo).execute(item_query="salario_operario_mes", country_code="ZA", display_currency="ZAR")
        self.assertEqual(bm0["icp_source"], "parametric_icp_model")
        self.assertEqual(bm0["numbeo_source"], "parametric_city_model")

        # 2) Cache ICP real World Bank (PA.NUS.PPP / PA.NUS.FCRF) + cache Numbeo oficial
        self.repo.upsert_external_icp_cache([
            {"country_code": "AO", "iso3_code": "AGO", "price_level_ratio": 0.3541, "private_price_level_ratio": 0.3992, "data_year": "2025"},
            {"country_code": "ZA", "iso3_code": "ZAF", "price_level_ratio": 0.4148, "private_price_level_ratio": 0.4327, "data_year": "2025"},
        ])
        self.repo.upsert_external_numbeo_cache([
            {"country_code": "ZA", "city": "Johannesburg", "product_code": "salario_operario_mes", "price_local": 8950.0, "currency": "ZAR"}
        ])

        bm1 = QueryPriceBenchmarkUseCase(self.repo).execute(
            item_query="salario_operario_mes",
            country_code="ZA",
            city="Johannesburg",
            display_currency="ZAR",
        )
        self.assertEqual(bm1["icp_source"], "wb_icp_live")
        self.assertEqual(bm1["icp_year"], "2025")
        self.assertEqual(bm1["numbeo_source"], "numbeo_live_api")
        self.assertAlmostEqual(bm1["numbeo"], 8950.0, places=1)


if __name__ == "__main__":
    unittest.main()
