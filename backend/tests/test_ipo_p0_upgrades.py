"""Testes das 3 melhorias P0:
1. Data Room Físico IPO (Upload, SHA-256, Download, Delete, Export ZIP indexado);
2. Importação Inteligente de Histórico Financeiro Auditado 3–5 Anos (Excel/CSV + Template);
3. Motor de Câmbio Dinâmico (`fx_rates` DB sync + cache runtime).
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4
import zipfile

from app.application.services.fx_service import (
    convert_amount,
    ensure_db_fx_loaded,
    fx_rate,
    get_fx_snapshot,
    reset_runtime_fx_rates,
    set_runtime_fx_rates,
)
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.ipo.ipo_use_cases import (
    DeleteIpoDataroomFileUseCase,
    DownloadIpoDataroomFileUseCase,
    ExportIpoDataroomZipUseCase,
    ImportHistoricalFinancialsUseCase,
    ListIpoDataroomUseCase,
    UploadIpoDataroomFileUseCase,
)
from app.domain.catalog.ipo_checklists import build_default_checklist_state
from app.domain.entities.ipo_dataroom_file import IpoDataroomFile
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.excel.ipo_financial_importer import (
    build_historical_template_xlsx,
    parse_historical_financials_file,
)
from tests.test_ipo_valuation_module import _StubSubRepo


class _MemDataroomRepo:
    def __init__(self):
        self.files: dict[str, tuple[IpoDataroomFile, bytes]] = {}

    def create(self, *, mandate_id, owner_id, checklist_code, folder, filename, content_type, size_bytes, sha256_hash, raw_bytes, uploaded_by_email=None):
        fid = uuid4()
        ent = IpoDataroomFile(
            id=fid,
            mandate_id=mandate_id,
            owner_id=owner_id,
            checklist_code=checklist_code,
            folder=folder,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256_hash=sha256_hash,
            uploaded_by_email=uploaded_by_email,
            created_at=datetime.now(timezone.utc),
        )
        self.files[str(fid)] = (ent, raw_bytes)
        return ent

    def list_by_mandate(self, mandate_id):
        return [ent for ent, _ in self.files.values() if ent.mandate_id == mandate_id]

    def find_by_id(self, file_id):
        return self.files.get(str(file_id))

    def delete(self, file_id):
        self.files.pop(str(file_id), None)


class _MemMandateRepo:
    def __init__(self, mandate: IpoMandate):
        self.m = mandate

    def find_by_id(self, mid):
        return self.m if mid == self.m.id else None

    def update(self, mid, **fields):
        for k, v in fields.items():
            setattr(self.m, k, v)
        return self.m


class TestIpoP0Upgrades(unittest.TestCase):
    def test_dynamic_fx_service_runtime_and_db_loader(self):
        try:
            set_runtime_fx_rates({"AOA": 950.0, "ZAR": 19.0}, source="test_live")
            self.assertAlmostEqual(fx_rate("USD", "AOA"), 950.0, places=2)
            self.assertAlmostEqual(convert_amount(100, "USD", "ZAR"), 1900.0, places=2)
            snap = get_fx_snapshot()
            self.assertEqual(snap["source"], "test_live")
            self.assertEqual(snap["total"], 29)

            class _StubFxRepo:
                def list_all(self):
                    return [
                        {"currency_code": "AOA", "units_per_usd": 925.0, "source": "open_er_api_live", "updated_at": "2026-12-04T00:00:00Z"}
                    ]

            ensure_db_fx_loaded(_StubFxRepo(), force=True)
            self.assertAlmostEqual(fx_rate("USD", "AOA"), 925.0, places=2)
        finally:
            reset_runtime_fx_rates()

    def test_historical_financial_template_and_xlsx_csv_smart_importer(self):
        xlsx = build_historical_template_xlsx("USD")
        rows_xlsx = parse_historical_financials_file("template.xlsx", xlsx)
        self.assertEqual([r["year"] for r in rows_xlsx], ["2021", "2022", "2023", "2024", "2025"])
        self.assertGreater(rows_xlsx[-1]["revenue"], rows_xlsx[0]["revenue"])

        csv_sample = (
            "Rubrica;2022;2023;2024\n"
            "Volume de Negócios;100.000.000,00;125.000.000,00;160.000.000,00\n"
            "EBITDA;22.000.000,00;29.000.000,00;38.400.000,00\n"
            "Resultado Líquido;12.000.000,00;16.000.000,00;22.000.000,00\n"
            "Total Activo;110.000.000,00;135.000.000,00;170.000.000,00\n"
            "Capital Próprio;60.000.000,00;76.000.000,00;98.000.000,00\n"
        ).encode("utf-8")
        rows_csv = parse_historical_financials_file("balancete.csv", csv_sample)
        self.assertEqual([r["year"] for r in rows_csv], ["2022", "2023", "2024"])
        self.assertAlmostEqual(rows_csv[2]["revenue"], 160_000_000.0, places=2)
        self.assertAlmostEqual(rows_csv[2]["equity"], 98_000_000.0, places=2)

        owner_id = uuid4()
        mandate = IpoMandate(
            id=uuid4(),
            owner_id=owner_id,
            company_name="Banco SADC Teste",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            readiness_checklist=build_default_checklist_state("BODIVA"),
        )
        m_repo = _MemMandateRepo(mandate)
        sub_repo = _StubSubRepo("ipo_advisory", active_sub=True)
        ent = IpoEntitlementService(sub_repo, SubscriptionService(sub_repo))
        user = SimpleNamespace(id=owner_id, role=UserRole.FINANCIAL, email="ana@viabiliza.ao")

        res = ImportHistoricalFinancialsUseCase(m_repo, ent).execute(
            user=user, mandate_id=mandate.id, filename="balancete.csv", raw_bytes=csv_sample
        )
        self.assertEqual(res["years_count"], 3)
        self.assertGreater(mandate.last_valuation_result["ipo_offer"]["valuation_pre_money"], 0.0)

    def test_dataroom_upload_download_delete_and_zip_bundle(self):
        owner_id = uuid4()
        mandate = IpoMandate(
            id=uuid4(),
            owner_id=owner_id,
            company_name="KwanzaPay Fintech SA",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            is_fintech=True,
            readiness_checklist=build_default_checklist_state("BODIVA"),
        )
        m_repo = _MemMandateRepo(mandate)
        dr_repo = _MemDataroomRepo()
        sub_repo = _StubSubRepo("ipo_advisory", active_sub=True)
        ent = IpoEntitlementService(sub_repo, SubscriptionService(sub_repo))
        user = SimpleNamespace(id=owner_id, role=UserRole.FINANCIAL, email="analyst@kwanzapay.ao")

        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
        expected_sha = hashlib.sha256(pdf_bytes).hexdigest()

        up = UploadIpoDataroomFileUseCase(m_repo, dr_repo, ent).execute(
            user=user,
            mandate_id=mandate.id,
            filename="Certidao_Comercial_2026.pdf",
            content_type="application/pdf",
            raw_bytes=pdf_bytes,
            checklist_code="corp_cert",
        )
        self.assertEqual(up["file"]["folder"], "02_Documentos_Corporativos")
        self.assertEqual(up["file"]["sha256_hash"], expected_sha)
        self.assertEqual(mandate.readiness_checklist["corp_cert"], "done")

        # Formato proibido (.exe) deve rejeitar
        with self.assertRaises(ValidationError):
            UploadIpoDataroomFileUseCase(m_repo, dr_repo, ent).execute(
                user=user, mandate_id=mandate.id, filename="malware.exe", content_type="application/octet-stream", raw_bytes=b"MZ"
            )

        listed = ListIpoDataroomUseCase(m_repo, dr_repo, ent).execute(user=user, mandate_id=mandate.id)
        self.assertEqual(len(listed["items"]), 1)

        dl_raw, _, dl_name = DownloadIpoDataroomFileUseCase(m_repo, dr_repo, ent).execute(
            user=user, mandate_id=mandate.id, file_id=up["file"]["id"] if isinstance(up["file"]["id"], type(mandate.id)) else __import__("uuid").UUID(up["file"]["id"])
        )
        self.assertEqual(dl_raw, pdf_bytes)
        self.assertEqual(dl_name, "Certidao_Comercial_2026.pdf")

        zip_raw, zip_mime, _ = ExportIpoDataroomZipUseCase(m_repo, dr_repo, ent).execute(
            user=user, mandate_id=mandate.id, language="pt"
        )
        self.assertEqual(zip_mime, "application/zip")
        with zipfile.ZipFile(io.BytesIO(zip_raw)) as zf:
            names = set(zf.namelist())
            self.assertIn("00_INDICE_DATA_ROOM.txt", names)
            self.assertIn("00_CHECKLIST_PRONTIDAO.csv", names)
            self.assertIn("00_Relatorios_BigFour/Relatorio_Valuation_10Cap.pdf", names)
            self.assertIn("00_Relatorios_BigFour/Modelo_Financeiro_IPO_9Abas.xlsx", names)
            self.assertIn("02_Documentos_Corporativos/Certidao_Comercial_2026.pdf", names)

        DeleteIpoDataroomFileUseCase(m_repo, dr_repo, ent).execute(
            user=user, mandate_id=mandate.id, file_id=__import__("uuid").UUID(up["file"]["id"])
        )
        self.assertEqual(len(ListIpoDataroomUseCase(m_repo, dr_repo, ent).execute(user=user, mandate_id=mandate.id)["items"]), 0)
