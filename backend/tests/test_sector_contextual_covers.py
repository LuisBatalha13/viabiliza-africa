"""Testes das capas personalizadas contextualizadas por tipo de projecto e sector."""

from __future__ import annotations

import io
import unittest

from pypdf import PdfReader

from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_template import ReportTemplate
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pdf.sector_photos import (
    FLAGS_DIR,
    PHOTOS_DIR,
    SECTOR_PHOTO_FILE,
    _load_waving_flag_corner_bytes,
    resolve_cover_photo_source,
    resolve_sector_photo_path,
)
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestSectorContextualCovers(unittest.TestCase):
    def test_all_21_project_sectors_have_existing_cover_photography(self):
        for sec in ProjectSector.values():
            self.assertIn(sec, SECTOR_PHOTO_FILE)
            photo = resolve_sector_photo_path(sec)
            self.assertIsNotNone(photo, f"Sector {sec} returned None photo")
            self.assertTrue(photo.exists(), f"Photo for sector {sec} does not exist: {photo}")

    def test_all_cover_layouts_embed_contextual_sector_images_across_project_types(self):
        cases = [
            ("classic", "energy", "private_corporate"),
            ("modern", "technology", "startup_innovation"),
            ("executive", "ports_maritime", "ppp_concession"),
            ("corporate", "agriculture", "sme_expansion"),
            ("minimal", "health", "private_corporate"),
            ("classic", "airports", "government_public"),
            ("modern", "mining", "private_corporate"),
            ("executive", "tourism", "private_corporate"),
        ]
        vhash = "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"

        for tpl, sector, promoter_type in cases:
            bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
            bundle.project.sector = sector
            bundle.project.promoter_type = promoter_type

            pdf_bytes = InternationalReportPdf(
                bundle,
                verification_url=verify_url,
                qr_image_b64=None,
                template_style=tpl,
            ).build()
            reader = PdfReader(io.BytesIO(pdf_bytes))
            self.assertGreaterEqual(len(reader.pages), 20)
            # Página 1 deve conter imagem fotográfica incorporada (XObject /Image)
            p1_images = getattr(reader.pages[0], "images", [])
            self.assertGreaterEqual(len(p1_images), 1, f"Cover page missing embedded photo for tpl={tpl}, sec={sector}")

        # Edição Académica (Universidade) + Edição BDA também embutem capa fotográfica contextual
        acad_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        acad_bundle.project.sector = "education"
        acad_pdf = AcademicReportPdf(
            acad_bundle, verification_url=verify_url, qr_image_b64=None, template_style="minimal"
        ).build()
        acad_reader = PdfReader(io.BytesIO(acad_pdf))
        self.assertGreaterEqual(len(acad_reader.pages[0].images), 1)

        bda_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bda_bundle.project.sector = "agroindustry"
        bda_pdf = BdaReportPdf(
            bda_bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        bda_reader = PdfReader(io.BytesIO(bda_pdf))
        self.assertGreaterEqual(len(bda_reader.pages[0].images), 1)
        bda_p1 = " ".join((bda_reader.pages[0].extract_text() or "").split())
        self.assertIn("Empresa Promotora:", bda_p1)
        self.assertIn("Plataforma: ViabilizA+ África", bda_p1)

        fada_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        fada_bundle.project.sector = "agriculture"
        fada_pdf = FadaReportPdf(
            fada_bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        fada_reader = PdfReader(io.BytesIO(fada_pdf))
        self.assertGreaterEqual(len(fada_reader.pages[0].images), 1)
        fada_p1 = " ".join((fada_reader.pages[0].extract_text() or "").split())
        self.assertIn("Empresa Promotora:", fada_p1)
        self.assertIn("Plataforma: ViabilizA+ África", fada_p1)

        bfa_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bfa_bundle.project.sector = "agroindustry"
        bfa_pdf = BfaReportPdf(
            bfa_bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        bfa_reader = PdfReader(io.BytesIO(bfa_pdf))
        self.assertGreaterEqual(len(bfa_reader.pages[0].images), 1)
        bfa_p1 = " ".join((bfa_reader.pages[0].extract_text() or "").split())
        self.assertIn("Empresa Promotora:", bfa_p1)
        self.assertIn("Plataforma: ViabilizA+ África", bfa_p1)

        # África do Sul (ZA): bandeira nacional + foto sectorial/hidro + rodapé completo
        za_bundle, _, _, _ = _build_bundle(currency="ZAR", verification_hash=vhash)
        za_bundle.project.country = "ZA"
        za_bundle.project.sector = "water_sanitation"
        za_bundle.project.company_tax_id = "ZA2026/441820/07"
        za_pdf = InternationalReportPdf(
            za_bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        za_reader = PdfReader(io.BytesIO(za_pdf))
        self.assertGreaterEqual(len(za_reader.pages[0].images), 2)
        za_p1 = " ".join((za_reader.pages[0].extract_text() or "").split())
        self.assertIn("ZA2026/441820/07", za_p1)
        self.assertIn("ZAR", za_p1)
        self.assertIn("Plataforma: ViabilizA+ África", za_p1)

        # Moçambique (MZ): bandeira procedimental + foto de energia + sem fuga textual Angola
        mz_bundle, _, _, _ = _build_bundle(currency="MZN", verification_hash=vhash)
        mz_bundle.project.country = "MZ"
        mz_bundle.project.sector = "energy"
        mz_bundle.project.location = "Maputo, Moçambique"
        mz_pdf = InternationalReportPdf(
            mz_bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        mz_reader = PdfReader(io.BytesIO(mz_pdf))
        self.assertGreaterEqual(len(mz_reader.pages[0].images), 2)
        mz_p1 = " ".join((mz_reader.pages[0].extract_text() or "").split())
        self.assertIn("MZN", mz_p1)
        self.assertIn("Plataforma: ViabilizA+ África", mz_p1)

        self.assertEqual(len(ReportTemplate.values()), 5)

    def test_flag_assets_and_extended_sector_library_resolution(self):
        for code in ("ao", "za", "eg", "zw"):
            fp = FLAGS_DIR / f"flag_{code}.jpg"
            self.assertTrue(fp.is_file(), f"Missing flag asset: {fp}")
            self.assertGreater(fp.stat().st_size, 5_000)
            rendered = _load_waving_flag_corner_bytes(code.upper())
            self.assertGreater(len(rendered), 5_000)

        new_photos = [
            "sector_real_estate_interiors.jpg",
            "agro_pivot_sunset.jpg",
            "agro_pivot_green.jpg",
            "sector_agritech.jpg",
            "agro_combine_wheat.jpg",
            "sector_logistics_corridor.jpg",
            "place_corredor_lobito.jpg",
            "place_porto_lobito.jpg",
        ]
        for fname in new_photos:
            pp = PHOTOS_DIR / fname
            self.assertTrue(pp.is_file(), f"Missing library photo: {pp}")
            self.assertGreater(pp.stat().st_size, 10_000)

        self.assertEqual(resolve_cover_photo_source(sector="real_estate").name, "sector_real_estate_interiors.jpg")
        self.assertEqual(resolve_cover_photo_source(sector="logistics").name, "sector_logistics_corridor.jpg")
        self.assertEqual(
            resolve_cover_photo_source(sector="ports_maritime", project_name="Terminal Porto do Lobito").name,
            "place_porto_lobito.jpg",
        )
        self.assertEqual(
            resolve_cover_photo_source(sector="logistics", project_name="Expansão Ferroviária Corredor do Lobito").name,
            "place_corredor_lobito.jpg",
        )
        self.assertEqual(
            resolve_cover_photo_source(sector="agriculture", project_name="Agritech Hidroponia Egipto").name,
            "sector_agritech.jpg",
        )
        self.assertEqual(
            resolve_cover_photo_source(sector="agriculture", project_name="Projecto de Irrigação por Pivô").name,
            "agro_pivot_sunset.jpg",
        )


if __name__ == "__main__":
    unittest.main()
