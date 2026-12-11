"""Testes de regressão para o padrão editorial Pareto Consulting (Capa, Guarda, Ficha Técnica, TOC Dinâmico, Gráficos & Contracapa)."""

from __future__ import annotations

import io
import unittest

from pathlib import Path
from pypdf import PdfReader

from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pdf.sector_photos import PHOTOS_DIR, resolve_cover_photo_source
from tests.test_p1_bank_pdfs_excel_hash_and_sadc_tax import _build_fintech_bundle


class TestParetoEditorialReport(unittest.TestCase):
    def test_full_editorial_structure_dynamic_indices_and_covers(self):
        bundle, _, _, _ = _build_fintech_bundle()
        vhash = "a" * 64
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url=f"https://app.viabiliza-africa.com/verify/report/{vhash}",
            qr_image_b64=None,
            template_style="modern",
        ).build()

        reader = PdfReader(io.BytesIO(pdf_bytes))
        total_pages = len(reader.pages)
        self.assertGreaterEqual(total_pages, 38)

        # Nenhuma página em branco
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            self.assertGreater(len(txt), 15, f"Page {idx} unexpectedly blank")

        # Página 1: Capa arquitectónica limpa com título directo, empresa promotora, imagem HD e rodapé completo
        p1 = " ".join((reader.pages[0].extract_text() or "").split())
        self.assertIn("VIABILIZA+ ÁFRICA", p1)
        self.assertIn("Estudo de Viabilidade de Investimento — AngoPay Pagamentos Digitais", p1)
        self.assertIn("Empresa Promotora:", p1)
        self.assertIn("Plataforma: ViabilizA+ África", p1)
        self.assertIn("Licença da Consultoria:", p1)
        self.assertIn("Telefone:", p1)
        self.assertIn("E-mail:", p1)
        self.assertGreaterEqual(len(getattr(reader.pages[0], "images", [])), 1)

        # Página 2: Folha de guarda institucional
        p2 = reader.pages[1].extract_text() or ""
        self.assertIn("AngoPay Pagamentos Digitais", p2)

        # Página 3: Ficha Técnica + Advertência + Citação Sugerida
        p3 = reader.pages[2].extract_text() or ""
        self.assertIn("FICHA TÉCNICA", p3)
        self.assertIn("A D V E R T Ê N C I A", p3)
        self.assertIn("C I T A Ç Ã O", p3)

        # Página 4: Conteúdo dinâmico com números de página reais e blocos PARTE I..IV
        p4 = reader.pages[3].extract_text() or ""
        self.assertIn("Conteúdo", p4)
        self.assertIn("Parte I — Enquadramento", p4)
        self.assertIn("Parte II — Estratégia", p4)
        self.assertIn("R E F E R Ê N C I A", p4)
        self.assertIn("Glossário e siglas técnicas", p4)
        self.assertIn("Índice de figuras e gráficos", p4)
        self.assertIn("Índice de quadros e tabelas", p4)

        # Divisores Parte I..IV com ilustrações e legendas próprias
        div_img_pages = [idx for idx, pg in enumerate(reader.pages, 1) if len(getattr(pg, "images", [])) > 0]
        self.assertEqual(len(div_img_pages), 5)

        # Última página: Contracapa institucional com contactos oficiais ViabilizA+
        p_last = reader.pages[-1].extract_text() or ""
        self.assertIn("MÓDULOS & METODOLOGIA", p_last)
        self.assertIn("SOLUÇÕES & ENTREGÁVEIS", p_last)
        self.assertIn("+244 923 605 853", p_last)
        self.assertIn("comercial@viabiliza.africa", p_last)
        self.assertIn("www.viabiliza-africa.com", p_last)

        # End-matter & KPIs no corpo do relatório
        full_text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        for marker in (
            "INVESTIMENTO GLOBAL",
            "Rainha Njinga Mbandi",
            "Serra da Leba",
            "QUADRO 1 — Trajectória Operacional & Sparklines",
            "CAIXA 1",
            "CAIXA 2",
            "MENSAGENS-CHAVE",
            "Glossário e siglas",
            "Índice de figuras",
            "Índice de quadros",
            "FIGURA 1",
            "FIGURA 2",
            "FIGURA 3",
            "FIGURA 4",
        ):
            self.assertIn(marker, full_text, f"Missing editorial marker {marker!r}")

    def test_custom_consultancy_branding_and_promoter_logo_priority(self):
        import base64
        from PIL import Image

        bundle, _, _, _ = _build_fintech_bundle()
        # Cria mini PNG em memória para testar prioridade Promotora > Consultoria
        buf = io.BytesIO()
        Image.new("RGB", (120, 60), color=(15, 43, 70)).save(buf, format="PNG")
        logo_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        bundle.project.bankable_dossier = {
            "branding": {
                "consultancy_name": "Horizonte Consultores, Lda",
                "consultancy_license": "LIC-MINFIN-2026-099",
                "consultancy_phone": "+244 912 345 678",
                "consultancy_email": "estudos@horizonte.co.ao",
                "promoter_logo": logo_uri,
            }
        }
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/brand-test",
            qr_image_b64=None,
            template_style="classic",
        ).build()
        reader = PdfReader(io.BytesIO(pdf_bytes))
        p1 = reader.pages[0].extract_text() or ""
        self.assertIn("Horizonte Consultores, Lda", p1)
        self.assertIn("LIC-MINFIN-2026-099", p1)
        self.assertIn("+244 912 345 678", p1)
        self.assertIn("estudos@horizonte.co.ao", p1)
        # Capa contém logótipo personalizado + fotografia HD (>= 2 imagens na pág. 1)
        self.assertGreaterEqual(len(getattr(reader.pages[0], "images", [])), 2)

    def test_english_report_and_academic_back_cover(self):
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.report_language = "en"
        pdf_en = InternationalReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/test",
            qr_image_b64=None,
            template_style="classic",
        ).build()
        r_en = PdfReader(io.BytesIO(pdf_en))
        p4_en = r_en.pages[3].extract_text() or ""
        self.assertIn("Contents", p4_en)
        self.assertIn("R E F E R E N C E", p4_en)
        back_en = r_en.pages[-1].extract_text() or ""
        self.assertIn("MODULES & METHODOLOGY", back_en)
        self.assertIn("SOLUTIONS & DELIVERABLES", back_en)

        acad_pdf = AcademicReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/test",
            qr_image_b64=None,
            template_style="minimal",
        ).build()
        r_ac = PdfReader(io.BytesIO(acad_pdf))
        self.assertIn("www.viabiliza-africa.com", r_ac.pages[-1].extract_text() or "")

    def test_place_photo_resolution_covers_curated_regions_without_watermarks(self):
        new_assets = [
            "place_fenda_tundavala.jpg",
            "place_baobab_sunset.jpg",
            "place_hydro_dam.jpg",
            "place_miradouro_lua.jpg",
            "place_cuanza_valley.jpg",
            "place_green_baobab.jpg",
            "place_tchokwe_sona.jpg",
            "place_serra_da_leba_dusk.jpg",
            "place_huambo_peak.jpg",
            "place_palanca_negra.jpg",
            "place_pungo_andongo.jpg",
            "place_luanda_bay.jpg",
            "place_luanda_plaza.jpg",
            "agro_grain_harvest.jpg",
            "agro_tractor_planting.jpg",
            "agro_sugarcane_harvest.jpg",
            "agro_orchard_vineyard.jpg",
        ]
        for filename in new_assets:
            path = PHOTOS_DIR / filename
            self.assertTrue(path.is_file(), f"Missing curated place photo: {filename}")
            self.assertGreater(path.stat().st_size, 10_000, f"Empty/corrupt place photo: {filename}")

        cases = [
            (
                {"sector": "tourism", "country": "AO", "province": "Huíla", "municipality": "Tundavala"},
                "place_fenda_tundavala.jpg",
            ),
            (
                {"sector": "services", "country": "AO", "province": "Luanda", "municipality": "Talatona"},
                "place_miradouro_lua.jpg",
            ),
            (
                {"sector": "agroindustry", "country": "AO", "province": "Huambo", "municipality": "Caála"},
                "place_huambo_peak.jpg",
            ),
            (
                {"sector": "tourism", "country": "AO", "province": "Malanje", "municipality": "Cangandala"},
                "place_palanca_negra.jpg",
            ),
            (
                {"sector": "agriculture", "country": "AO", "province": "Kwanza Sul", "municipality": "Sumbe"},
                "place_cuanza_valley.jpg",
            ),
            (
                {"sector": "agriculture", "country": "AO", "province": "Bié", "municipality": "Cuanza"},
                "place_cuanza_valley.jpg",
            ),
            (
                {
                    "sector": "agroindustry",
                    "country": "AO",
                    "province": "Kwanza Sul",
                    "municipality": "Waku Kungo",
                    "project_name": "Indústria de Farinha de Bombóm",
                },
                "place_green_baobab.jpg",
            ),
            (
                {"sector": "commerce", "country": "AO", "province": "Lunda Sul", "municipality": "Saurimo"},
                "place_tchokwe_sona.jpg",
            ),
            (
                {"sector": "technology", "country": "AO", "province": "Luanda", "municipality": "Ingombota"},
                "place_luanda_bay.jpg",
            ),
            (
                {"sector": "retail", "country": "AO", "province": "Luanda", "municipality": "Viana"},
                "place_luanda_plaza.jpg",
            ),
            (
                {
                    "sector": "agriculture",
                    "country": "AO",
                    "province": "Huambo",
                    "municipality": "Bailundo",
                    "project_name": "Produção de Milho e Cereais",
                },
                "place_huambo_peak.jpg",
            ),
            (
                {
                    "sector": "agriculture",
                    "country": "AO",
                    "province": "Huambo",
                    "municipality": None,
                    "project_name": "Produção de Milho e Cereais",
                },
                "agro_grain_harvest.jpg",
            ),
            (
                {
                    "sector": "agriculture",
                    "country": "AO",
                    "province": "Kwanza Sul",
                    "municipality": None,
                    "project_name": "Sementeira e Fazenda Mecanizada",
                },
                "agro_tractor_planting.jpg",
            ),
            (
                {
                    "sector": "agroindustry",
                    "country": "AO",
                    "province": "Malanje",
                    "municipality": None,
                    "project_name": "Complexo Açucareiro de Cana",
                },
                "agro_sugarcane_harvest.jpg",
            ),
            (
                {
                    "sector": "agriculture",
                    "country": "AO",
                    "province": "Huíla",
                    "municipality": None,
                    "project_name": "Pomar de Fruticultura & Vinha",
                },
                "agro_orchard_vineyard.jpg",
            ),
        ]
        for kwargs, expected_name in cases:
            resolved = resolve_cover_photo_source(**kwargs)
            self.assertIsInstance(resolved, Path, f"Expected Path for {kwargs}, got {type(resolved)}")
            self.assertEqual(resolved.name, expected_name)

        bundle, _, _, _ = _build_fintech_bundle()
        bundle.province = "Luanda"
        bundle.municipality = "Miradouro da Lua"
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/miradouro",
            qr_image_b64=None,
            template_style="modern",
        ).build()
        self.assertLess(len(pdf_bytes), 1_450_000)
        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertGreaterEqual(len(getattr(reader.pages[0], "images", [])), 1)


if __name__ == "__main__":
    unittest.main()
