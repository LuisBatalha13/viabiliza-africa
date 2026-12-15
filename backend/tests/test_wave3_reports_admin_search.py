"""Testes da Onda 3: PDF Académico FR, Pitch Deck IPO PT/EN/FR, Gráficos DOCX, Indicadores trilingues, Capas persistidas, Integrações Admin e Motor de Busca."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from pptx import Presentation
from pypdf import PdfReader

from app.application.interfaces.market_scraper import ScrapedProduct
from app.application.services.integration_config_service import IntegrationConfigService, mask_settings
from app.application.use_cases.admin.integrations import (
    TestIntegrationUseCase,
    UpdateIntegrationUseCase,
)
from app.application.use_cases.reports.generate_report import GenerateReportUseCase
from app.config import Config
from app.domain.catalog.angolan_market_price_board import lookup_market_board
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.integration_key import IntegrationKey
from app.domain.enums.project_sector import ProjectSector
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.docx_charts import (
    _t as docx_chart_t,
    render_cashflow_dscr_png,
    render_dre_chart_png,
    render_vuiff_pillars_png,
)
from app.infrastructure.email.smtp_email_service import _build_from_addresses
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pptx.ipo_pitch_deck_generator import IpoPitchDeckGenerator
from app.infrastructure.scraping.generic_html_scraper import (
    filter_relevant_products,
    relevance_score,
)
from app.infrastructure.scraping.http_utils import (
    DEFAULT_HEADERS,
    clear_scrape_cache,
    detect_currency_from_text,
    ttl_cache_get,
    ttl_cache_set,
)
from app.infrastructure.scraping.scraping_orchestrator import (
    _COUNTRY_TO_CURRENCY,
    ScrapingOrchestrator,
)
from app.infrastructure.supabase.market_repository import _fold_search
from tests.test_phase2_excel_pdf_ssot import _build_bundle


def _extract_pptx_all_text(prs: Presentation) -> str:
    parts: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
    return "\n".join(parts)


class _MemIntegrationRepo:
    def __init__(self) -> None:
        self.rows: dict[str, SimpleNamespace] = {}

    def find_all(self):
        return list(self.rows.values())

    def find_by_key(self, key: IntegrationKey):
        return self.rows.get(key.value)

    def upsert(self, key: IntegrationKey, *, settings: dict, is_active: bool, updated_by):
        row = SimpleNamespace(
            id=uuid4(),
            integration_key=key,
            settings=dict(settings),
            is_active=is_active,
            updated_by=updated_by,
            updated_at=datetime.now(timezone.utc),
        )
        self.rows[key.value] = row
        return row


class _DummyAdminPolicy:
    def require_admin(self, _actor_id) -> None:
        return None


class _DummyAccessLogs:
    def __init__(self) -> None:
        self.entries: list[dict] = []

    def create(self, **kw) -> None:
        self.entries.append(kw)


class TestWave3ReportsAdminSearch(unittest.TestCase):
    def test_academic_pdf_french_localization(self):
        vhash = "f" * 64
        bundle, _, _, _ = _build_bundle(currency="XOF", verification_hash=vhash)
        bundle.report_language = "fr"
        bundle.include_teacher_guide = True
        pdf_bytes = AcademicReportPdf(
            bundle,
            verification_url=f"https://www.viabiliza-africa.com/verify/report/{vhash}",
            qr_image_b64=None,
            template_style="classic",
        ).build()
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = "\n".join(p.extract_text() or "" for p in reader.pages)
        self.assertIn("CAHIER ACADÉMIQUE", text)
        self.assertIn("MODULE DIDACTIQUE I", text)
        self.assertIn("GUIDE ENSEIGNANT", text)
        self.assertIn("BIBLIOGRAPHIE", text)
        self.assertNotIn("DIDACTIC MODULE I", text)

    def test_ipo_pitch_deck_trilingual_pt_en_fr(self):
        mandate = SimpleNamespace(
            company_name="Africell Fintech",
            lead_coordinator="BAI Investimentos",
        )
        val = {
            "currency": "USD",
            "company_name": "Africell Fintech",
            "exchange": {
                "code": "JSE",
                "name_pt": "Bolsa de Joanesburgo (JSE)",
                "name_en": "Johannesburg Stock Exchange (JSE)",
                "regulator": "FSCA",
            },
            "historical": {
                "years": [{"year": 2024, "revenue": 10_000_000, "ebitda": 3_000_000}],
                "latest": {"revenue": 10_000_000, "ebitda": 3_000_000, "ratios": {"ebitda_margin_pct": 30.0, "roe_pct": 18.0}},
                "historical_revenue_cagr_pct": 12.5,
            },
            "projections": {"years": [{"year": 2026, "revenue": 15_000_000, "ebitda": 4_800_000}]},
            "ipo_offer": {
                "valuation_pre_money": 50_000_000,
                "valuation_post_money": 65_000_000,
                "capital_to_raise": 15_000_000,
                "actual_free_float_pct": 23.1,
                "share_price_low": 10.0,
                "share_price_mid": 12.0,
                "share_price_high": 14.0,
                "post_money_shares": 5_416_666,
                "use_of_proceeds": {"expansion_amount": 9_000_000, "technology_amount": 2_000_000, "working_capital_amount": 2_500_000, "debt_reduction_amount": 1_500_000},
            },
            "market": {"tam": 400_000_000, "sam": 120_000_000, "som": 25_000_000, "market_cagr_pct": 11.0, "market_share_pct": 8.3},
            "fintech": {"enabled": True, "mau": 250000, "dau": 90000, "stickiness_dau_mau_pct": 36.0, "arpu_monthly": 4.5, "churn_rate_monthly_pct": 1.2, "ltv_cac_ratio": 4.2, "cac_payback_months": 6.5, "registered_users": 600000, "active_users": 300000},
            "esg": {"esg_compliance_score": 85, "female_leadership_pct": 40, "renewable_energy_pct": 50},
            "readiness": {
                "score_pct": 82.0,
                "completed_items": 16,
                "total_items": 20,
                "recommendation_pt": "Emitente apto para listagem.",
                "recommendation_en": "Issuer ready for Main Board listing.",
            },
            "macro_wacc_capm": {"wacc_pct": 13.4, "cost_of_equity_ke_pct": 16.2},
            "football_field": [{"method": "DCF", "low": 45, "mid": 50, "high": 58}],
        }

        en_prs = Presentation(io.BytesIO(IpoPitchDeckGenerator().generate(mandate, val, language="en")))
        en_txt = _extract_pptx_all_text(en_prs)
        self.assertIn("INVESTOR ROADSHOW & IPO OFFERING", en_txt)
        self.assertIn("Issuer ready for Main Board listing.", en_txt)
        self.assertIn("Slide 6", en_txt)

        fr_prs = Presentation(io.BytesIO(IpoPitchDeckGenerator().generate(mandate, val, language="fr")))
        fr_txt = _extract_pptx_all_text(fr_prs)
        self.assertIn("ROADSHOW INVESTISSEURS & OFFRE IPO", fr_txt)
        self.assertIn("LEVÉE CIBLE IPO", fr_txt)
        self.assertIn("Émetteur prêt pour", fr_txt)
        self.assertIn("Diapositive 6", fr_txt)

        pt_prs = Presentation(io.BytesIO(IpoPitchDeckGenerator().generate(mandate, val, language="pt")))
        pt_txt = _extract_pptx_all_text(pt_prs)
        self.assertIn("ROADSHOW DE INVESTIDORES & OFERTA IPO", pt_txt)
        self.assertIn("Diapositivo 6", pt_txt)

    def test_docx_charts_support_french_cleanly(self):
        self.assertEqual(docx_chart_t("fr", "Receita", "Revenue", "Revenus"), "Revenus")
        self.assertEqual(docx_chart_t("en", "Receita", "Revenue"), "Revenue")
        dre_png = render_dre_chart_png(
            years=[1, 2, 3],
            revenue=[100.0, 130.0, 160.0],
            opex=[60.0, 75.0, 90.0],
            ebitda=[40.0, 55.0, 70.0],
            currency="USD",
            primary_hex="#0B2265",
            accent_hex="#0D9488",
            language="fr",
        )
        cf_png = render_cashflow_dscr_png(
            years=[1, 2, 3],
            fcf=[20.0, 35.0, 50.0],
            cumulative=[-40.0, -5.0, 45.0],
            dscr_vals=[1.4, 1.8, 2.2],
            currency="USD",
            primary_hex="#0B2265",
            accent_hex="#0D9488",
            language="fr",
        )
        vuiff_png = render_vuiff_pillars_png(
            pillars=[{"label": "Rentabilité", "score": 82.0, "weight_pct": 25}],
            overall_score=82.0,
            decision="PROJET VIABLE",
            primary_hex="#0B2265",
            accent_hex="#0D9488",
            language="fr",
        )
        for img in (dre_png, cf_png, vuiff_png):
            self.assertTrue(img.startswith(b"\x89PNG"))
            self.assertGreater(len(img), 1500)

    def test_viability_calculator_trilingual_labels_preserve_math_integrity(self):
        assumptions = FinancialAssumptions(
            annual_revenue_year1=Decimal("120000000"),
            revenue_growth_rate=Decimal("10"),
            opex_growth_rate=Decimal("6"),
            tax_rate=Decimal("25"),
            inflation_rate=Decimal("15"),
            discount_rate=Decimal("18"),
            debt_ratio=Decimal("40"),
            interest_rate=Decimal("14"),
            depreciation_years=8,
            salvage_value_pct=Decimal("10"),
            working_capital_pct=Decimal("10"),
            capex_total=Decimal("150000000"),
            opex_annual=Decimal("65000000"),
        )
        calc = ViabilityCalculator()
        cf = calc.build_cash_flows(assumptions, 5, 150_000_000.0)

        res_pt = calc.calculate_indicators(assumptions, cf, 150_000_000.0, 5, currency="AOA", language="pt")
        res_en = calc.calculate_indicators(assumptions, cf, 150_000_000.0, 5, currency="AOA", language="en")
        res_fr = calc.calculate_indicators(assumptions, cf, 150_000_000.0, 5, currency="AOA", language="fr")

        self.assertGreaterEqual(len(res_en.indicators), 60)
        self.assertGreaterEqual(len(res_fr.indicators), 60)

        map_pt = {i.key: i for i in res_pt.indicators}
        map_en = {i.key: i for i in res_en.indicators}
        map_fr = {i.key: i for i in res_fr.indicators}

        self.assertEqual(map_en["vpl"].label, "NPV (Net Present Value)")
        self.assertEqual(map_fr["vpl"].label, "VAN (Valeur Actuelle Nette)")
        self.assertEqual(map_en["payback_simple"].unit, "years")
        self.assertEqual(map_fr["payback_simple"].unit, "ans")
        self.assertEqual(map_pt["payback_simple"].unit, "anos")

        # Integridade numérica exacta entre PT/EN/FR
        for key in map_pt:
            self.assertEqual(map_pt[key].value, map_en[key].value)
            self.assertEqual(map_pt[key].value, map_fr[key].value)

        rec = FinancialReconciliationEngine().validate(
            assumptions=assumptions,
            cash_flows=cf,
            summary=res_fr.summary,
            horizon_years=5,
            currency="AOA",
        )
        self.assertTrue(rec.is_reconciled)

    def test_admin_integration_keys_alignment_and_test_usecase(self):
        cfg = Config(SECRET_KEY="unit-test-secret-key", SMTP_HOST="", TRELLO_API_KEY="", TRELLO_API_TOKEN="")
        repo = _MemIntegrationRepo()
        svc = IntegrationConfigService(repo, cfg)
        logs = _DummyAccessLogs()
        updater = UpdateIntegrationUseCase(_DummyAdminPolicy(), repo, svc, logs)
        tester = TestIntegrationUseCase(_DummyAdminPolicy(), svc)
        admin_id = uuid4()

        updater.execute(
            actor_id=admin_id,
            integration_key="smtp",
            settings={
                "host": "smtp.example.com",
                "port": "587",
                "user": "mailer@example.com",
                "password": "pw123",
                "from_email": "noreply@viabiliza-africa.com",
                "from_name": "ViabilizA+ Institutional",
            },
            is_active=True,
        )
        smtp_cfg = svc.get_smtp_config()
        self.assertEqual(smtp_cfg["port"], 587)
        self.assertEqual(smtp_cfg["from"], "noreply@viabiliza-africa.com")
        self.assertEqual(smtp_cfg["from_name"], "ViabilizA+ Institutional")
        hdr_from, env_from = _build_from_addresses(smtp_cfg, "fallback@example.com")
        self.assertIn("ViabilizA+ Institutional", hdr_from)
        self.assertEqual(env_from, "mailer@example.com")

        out_trello = updater.execute(
            actor_id=admin_id,
            integration_key="trello",
            settings={"api_key": "trello-key-99", "token": "trello-tok-secret"},
            is_active=True,
        )
        self.assertEqual(svc.get_trello_config(), ("trello-key-99", "trello-tok-secret"))
        self.assertTrue(str(out_trello["settings"]["token"]).startswith("****"))
        self.assertTrue(str(mask_settings({"token": "abcdef"})["token"]).startswith("****"))

        # TestIntegrationUseCase agora trata SMTP/Trello sem lançar "Teste disponível apenas para BFA e BDA"
        repo.rows.clear()
        svc.invalidate_cache()
        res_smtp = tester.execute(actor_id=admin_id, integration_key="smtp")
        self.assertFalse(res_smtp["success"])
        self.assertIn("SMTP", res_smtp["message"])
        res_trello = tester.execute(actor_id=admin_id, integration_key="trello")
        self.assertFalse(res_trello["success"])
        self.assertIn("Trello", res_trello["message"])

    def test_search_and_scraping_engine_panafrican_pt_en_fr(self):
        self.assertIn("fr", DEFAULT_HEADERS["Accept-Language"])
        for cc, exp_ccy in (("AO", "AOA"), ("ZA", "ZAR"), ("EG", "EGP"), ("MA", "MAD"), ("SN", "XOF"), ("CM", "XAF"), ("RW", "RWF"), ("NG", "NGN"), ("KE", "KES")):
            self.assertEqual(_COUNTRY_TO_CURRENCY.get(cc), exp_ccy)

        # Tabela de mercado multilíngue e insensível a acentos
        self.assertTrue(lookup_market_board("Cimento Portland", currency="AOA"))
        self.assertTrue(lookup_market_board("cement bag 50kg", currency="USD"))
        self.assertTrue(lookup_market_board("ciment portland", currency="XOF"))
        self.assertTrue(lookup_market_board("panneau solaire", currency="EUR"))
        self.assertTrue(lookup_market_board("chambre froide", currency="AOA"))
        self.assertTrue(lookup_market_board("Câmara Fria Industrial", currency="AOA"))
        # Palavras curtas não devem gerar falsos positivos por substring (ex: "aco" em "agricola")
        self.assertEqual(lookup_market_board("produto agricola diverso", currency="AOA"), [])

        # Cache normalizada para espaços e acentos
        clear_scrape_cache()
        sample = [ScrapedProduct(source="siluz", supplier_name="Siluz", product_name="Painel solar 550W", price=Decimal("240000"), currency="AOA", product_url="https://siluz.co.ao/p/550w")]
        ttl_cache_set("siluz", "Câmara   Fria", "AOA", sample)
        cached = ttl_cache_get("siluz", "camara fria", "AOA")
        self.assertIsNotNone(cached)
        self.assertEqual(len(cached or []), 1)

        # Detecção de moedas Pan-Africanas e filtragem anti-ruído EN/FR
        self.assertEqual(detect_currency_from_text("Preço: GH₵ 1,250.00"), "GHS")
        self.assertEqual(detect_currency_from_text("Total: 45,000 FCFA"), "XOF")
        self.assertEqual(detect_currency_from_text("Amount: 850 MAD"), "MAD")

        self.assertGreater(relevance_score("TV 50 Smart", "TV LED Smart 50", Decimal("725000")), 0)
        filtered = filter_relevant_products(
            [
                ScrapedProduct(source="s1", supplier_name="S1", product_name="Laptop HP ProBook", price=Decimal("1200000"), currency="AOA", product_url="https://example.com/1"),
                ScrapedProduct(source="s1", supplier_name="S1", product_name="Laptop charger USB adapter", price=Decimal("15000"), currency="AOA", product_url="https://example.com/2"),
            ],
            "laptop",
        )
        self.assertEqual(len(filtered), 1)
        self.assertIn("ProBook", filtered[0].product_name)

        # Deduplicação e query limpa no Orchestrator
        orch = ScrapingOrchestrator(scrapers=[])
        items = orch.search("  painel   solar  ", sources=[], currency="USD", country="AO")
        self.assertTrue(items)
        self.assertEqual(orch.search("   ", sources=[], currency="AOA"), [])

        # Bolsa/Markets normalização de acentos
        self.assertEqual(_fold_search("Banco São Tomé — Petróleo"), "banco sao tome — petroleo")

    def test_generate_report_persists_cover_and_divider_presets(self):
        project_id = uuid4()
        actor_id = uuid4()
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash="a" * 64)
        bundle.project.id = project_id

        updated_calls: list[tuple] = []

        class _MemProjectRepo:
            def update(self, pid, **fields):
                updated_calls.append((pid, fields))
                return fields

        ctx_resolver = SimpleNamespace(
            resolve=lambda _a, _p: SimpleNamespace(
                actor=SimpleNamespace(id=actor_id, role="admin"),
                is_shared=False,
                project=SimpleNamespace(
                    id=project_id,
                    name="Projeto SADC",
                    country=Country.ANGOLA,
                    currency=Currency.AOA,
                    bankable_dossier={"branding": {"consultancy_name": "Batalha Consultores"}},
                ),
            )
        )
        uc = GenerateReportUseCase(
            context_resolver=ctx_resolver,
            report_policy=SimpleNamespace(can_generate=lambda *_a, **_kw: True),
            aggregator=SimpleNamespace(aggregate=lambda _pid, **_kw: bundle),
            prerequisites=SimpleNamespace(validate=lambda *_a, **_kw: None),
            report_repository=SimpleNamespace(
                store_pdf=lambda pid, _b: f"reports/{pid}/out.pdf",
                create=lambda **fields: SimpleNamespace(
                    id=uuid4(),
                    project_id=project_id,
                    report_type=fields["report_type"],
                    language=fields["language"],
                    template_style=fields.get("template_style") or fields["metadata"]["template_style"],
                    title=fields["title"],
                    currency=fields["currency"],
                    file_name="report.pdf",
                    file_size_bytes=fields["file_size_bytes"],
                    verification_hash=fields["verification_hash"],
                    qr_code_data=fields["qr_code_data"],
                    qr_code_image=fields["qr_code_image"],
                    pdf_storage_path=fields["pdf_storage_path"],
                    metadata=fields["metadata"],
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                    generated_by=actor_id,
                ),
            ),
            pdf_generator=SimpleNamespace(generate=lambda *_a, **_kw: b"%PDF-1.4 mock"),
            hash_service=SimpleNamespace(hash_string=lambda _s: "h1", hash_bytes=lambda _b: "hb1"),
            qr_service=SimpleNamespace(generate=lambda u: SimpleNamespace(data=u, image_base64="b64")),
            audit_repository=SimpleNamespace(create=lambda **_kw: None),
            config=Config(FRONTEND_BASE_URL="https://www.viabiliza-africa.com"),
            integrity_validator=SimpleNamespace(validate_study_integrity=lambda _d: SimpleNamespace(is_valid=True, warnings=[], errors=[])),
            project_repository=_MemProjectRepo(),
        )
        uc.execute(
            actor_id=actor_id,
            project_id=project_id,
            report_type="international",
            language="fr",
            cover_style="navy_duotone_editorial",
            divider_presets={"i": "africa_skyline", "ii": "esg_nature"},
        )
        self.assertEqual(len(updated_calls), 1)
        pid, fields = updated_calls[0]
        self.assertEqual(pid, project_id)
        branding = fields["bankable_dossier"]["branding"]
        self.assertEqual(branding["cover_style"], "navy_duotone_editorial")
        self.assertEqual(branding["divider_i_preset"], "africa_skyline")
        self.assertEqual(branding["divider_ii_preset"], "esg_nature")
        self.assertEqual(branding["consultancy_name"], "Batalha Consultores")


if __name__ == "__main__":
    unittest.main()
