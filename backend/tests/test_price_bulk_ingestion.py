"""Testes unitários da ingestão em massa Excel/CSV, normalização de unidades, quarentena IQR e cobertura."""

from __future__ import annotations

from types import SimpleNamespace
import unittest

from app.application.services.price_bulk_ingestion_service import (
    generate_price_import_template_csv,
    get_sector_country_coverage,
    import_price_spreadsheet_to_observatory,
    normalize_unit_and_pack,
)


class _FakeSb:
    def __init__(self, rows: list[dict] | None = None) -> None:
        self.writes: list = []
        self._rows = rows or []

    def table(self, name: str):
        parent = self

        class _T:
            def upsert(self, payload, **_kwargs):
                parent.writes.append((name, payload))
                return SimpleNamespace(execute=lambda: SimpleNamespace(data=payload))

            def select(self, *_args):
                return self

            def limit(self, _n):
                return self

            def execute(self):
                return SimpleNamespace(data=parent._rows)

        return _T()


class TestPriceBulkIngestion(unittest.TestCase):
    def test_normalize_unit_and_pack_extracts_base_units(self) -> None:
        self.assertEqual(normalize_unit_and_pack("saco 50kg"), ("kg", 50.0))
        self.assertEqual(normalize_unit_and_pack("garrafa 500ml"), ("L", 0.5))
        self.assertEqual(normalize_unit_and_pack("ton"), ("kg", 1000.0))
        self.assertEqual(normalize_unit_and_pack("un", "Arroz 25kg"), ("kg", 25.0))

    def test_bulk_csv_import_normalizes_and_quarantines_iqr_outlier(self) -> None:
        csv_body = (
            "name;price;currency;unit;country;macro_sector;category;hs_code\n"
            "Cimento 42.5N;5800;USD;saco 50kg;AO;secondary;construcao;2523.29\n"
            "Cimento 42.5N;5900;USD;saco 50kg;AO;secondary;construcao;2523.29\n"
            "Cimento 42.5N;6000;USD;saco 50kg;AO;secondary;construcao;2523.29\n"
            "Cimento 42.5N;5750;USD;saco 50kg;AO;secondary;construcao;2523.29\n"
            "Cimento 42.5N;95000;USD;saco 50kg;AO;secondary;construcao;2523.29\n"
        ).encode("utf-8")
        sb = _FakeSb()
        res = import_price_spreadsheet_to_observatory(
            sb,
            file_bytes=csv_body,
            filename="precos_luanda.csv",
            default_country="AO",
            default_currency="USD",
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["rows_read"], 5)
        self.assertEqual(res["canonical_count"], 4)
        self.assertEqual(res["quarantined_count"], 1)
        self.assertEqual(res["inserted_raw"], 5)

    def test_template_csv_and_sector_coverage(self) -> None:
        tpl = generate_price_import_template_csv()
        self.assertIn("macro_sector", tpl)
        self.assertIn("quaternary", tpl)
        sb = _FakeSb(
            rows=[
                {"country": "AO", "macro_sector": "primary", "validation_status": "canonical"},
                {"country": "AO", "macro_sector": "secondary", "validation_status": "canonical"},
                {"country": "ZA", "macro_sector": "tertiary", "validation_status": "quarantined"},
                {"country": "NA", "macro_sector": "quaternary", "validation_status": "canonical"},
            ]
        )
        cov = get_sector_country_coverage(sb)
        self.assertEqual(cov["total_observations"], 4)
        self.assertEqual(cov["countries_covered"], 3)
        self.assertEqual(cov["by_macro_sector"]["primary"], 1)
        self.assertEqual(cov["by_macro_sector"]["quaternary"], 1)


if __name__ == "__main__":
    unittest.main()
