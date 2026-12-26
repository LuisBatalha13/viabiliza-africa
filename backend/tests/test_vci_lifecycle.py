"""Testes unitários do ciclo VCI-09 (Verificação Real + Gemini OCR), VCI-10 (Observatório) e VCI-12 (Viabilidade)."""

from __future__ import annotations

from decimal import Decimal
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from app.application.services.vci_lifecycle_service import (
    extract_actual_costs_from_document,
    inject_vci_into_project_cost_items,
    persist_vci_verification_and_publish_price,
)


class _FakeTable:
    def __init__(self, rows_store: list[dict], name: str) -> None:
        self._store = rows_store
        self._name = name

    def insert(self, row: dict):
        saved = {"id": str(uuid4()), **row}
        self._store.append((self._name, saved))
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=[saved]))

    def upsert(self, rows, **_kwargs):
        self._store.append((self._name, rows))
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=rows))


class _FakeSupabase:
    def __init__(self) -> None:
        self.writes: list = []

    def table(self, name: str) -> _FakeTable:
        return _FakeTable(self.writes, name)


class TestVciLifecycle(unittest.TestCase):
    def _sample_estimate_input(self) -> dict:
        return {
            "destination_country": "AO",
            "export_country": "AE",
            "origin_country": "JP",
            "incoterm": "FOB",
            "currency": "USD",
            "quantity": 2,
            "purchase_price_per_unit": 5000,
            "freight": 1600,
            "insurance": 200,
            "local_logistics": 700,
            "other_expenses": 300,
            "vat_recoverable": True,
            "product_description": "Toyota Hilux usada 2023",
            "hs_code": "8704.21",
            "tariff_rule": {
                "import_duty_pct": 10,
                "iec_excise_pct": 0,
                "vat_pct": 14,
                "other_fees_pct": 2,
                "validation_status": "active",
            },
        }

    def test_vci09_and_vci10_persist_variance_and_publish_actual_landed_cost(self) -> None:
        sb = _FakeSupabase()
        res = persist_vci_verification_and_publish_price(
            sb,
            owner_id=str(uuid4()),
            estimate_input=self._sample_estimate_input(),
            actual_lines={"total_landed_cost": 16500},
            evidence_level="E3",
            document_ref="DU-2026-AO-9981",
            publish_to_observatory=True,
        )
        self.assertIsNotNone(res["estimation_id"])
        self.assertIsNotNone(res["actual_cost_id"])
        self.assertIsNotNone(res["variance_id"])
        self.assertTrue(res["observatory"]["published"])
        self.assertEqual(res["observatory"]["macro_sector"], "secondary")
        tables_written = [t for t, _ in sb.writes]
        self.assertIn("customs_estimations", tables_written)
        self.assertIn("customs_actual_costs", tables_written)
        self.assertIn("customs_variances", tables_written)
        self.assertIn("price_observations_raw", tables_written)
        self.assertIn("price_canonical_aggregates", tables_written)

    def test_vci12_injects_landed_cost_into_project_with_immutable_snapshot(self) -> None:
        sb = _FakeSupabase()
        added_id = uuid4()
        mock_uc = MagicMock()
        mock_uc.execute.return_value = SimpleNamespace(
            id=added_id,
            description="Toyota Hilux usada 2023 [HS 8704.21] — VCI AO (Custo Económico)",
            quantity=Decimal("2"),
            unit_price=Decimal("7100.00"),
            total_amount=Decimal("14200.00"),
            currency="USD",
        )
        container = SimpleNamespace(supabase_client=sb, add_cost_item_uc=mock_uc)
        pid = uuid4()
        res = inject_vci_into_project_cost_items(
            container,
            owner_id=uuid4(),
            project_id=pid,
            estimate_input=self._sample_estimate_input(),
            item_type="capex",
            cost_basis="economic",
        )
        self.assertTrue(res["injected"])
        self.assertEqual(res["project_id"], str(pid))
        self.assertEqual(res["cost_item"]["id"], str(added_id))
        self.assertIsNotNone(res["estimation_id"])
        mock_uc.execute.assert_called_once()

    @patch("app.application.services.vci_lifecycle_service.requests.post")
    def test_vci09_gemini_document_extractor_marks_e2(self, mock_post: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "currency": "USD",
                                        "document_ref": "NL-AGT-2026-0042",
                                        "hs_code": "8704.21",
                                        "total_landed_cost": 16420.5,
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
        mock_post.return_value = mock_resp

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            res = extract_actual_costs_from_document(b"Nota de Liquidacao AGT Total 16420.50 USD", "nota.txt")
        self.assertTrue(res["ok"])
        self.assertEqual(res["evidence_level"], "E2")
        self.assertEqual(res["extracted"]["total_landed_cost"], 16420.5)


if __name__ == "__main__":
    unittest.main()
