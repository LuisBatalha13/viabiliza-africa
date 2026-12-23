"""Testes da integração oficial MINFIN JSON API para reconhecimento automático via NIF."""

from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.infrastructure.scraping.agt_nif_lookup import AgtNifLookupService


class TestMinfinTaxpayerJsonApi(unittest.TestCase):
    def test_parses_minfin_json_and_strips_personal_representative_ids(self):
        sample_payload = {
            "success": True,
            "data": {
                "nif": "5001767798",
                "gsmc": "EMPRESA DEMO COMERCIO, LDA",
                "companyName": "EMPRESA DEMO COMERCIO, LDA",
                "addressDbb": "Avenida 4 de Fevereiro, Luanda",
                "nsrdz": "Avenida 4 de Fevereiro, Luanda",
                "ssswjg": "04.02",
                "hdjy": "32904",
                "lxfs": "900000000",
                "email": "geral@demo.ao",
                "hdzt": "active",
                "tap_type_code": "TIPO5",
                "regimeIva": "EXCL",
                "nsrfrdb": "000000000LA000",
                "nsrcwfzr": "000000000LA001",
            },
            "error": None,
        }
        seen_kwargs: dict = {}

        class _FakeSession:
            def get(self, url, **kwargs):
                seen_kwargs["url"] = url
                seen_kwargs.update(kwargs)
                return SimpleNamespace(status_code=200, json=lambda: sample_payload)

        svc = AgtNifLookupService()
        with patch.object(svc, "_session", return_value=_FakeSession()) as mock_sess:
            res = svc.lookup("5001767798")

        mock_sess.assert_called_once_with(verify=True)
        self.assertFalse(seen_kwargs["allow_redirects"])
        self.assertEqual(res.nif, "5001767798")
        self.assertEqual(res.company_name, "EMPRESA DEMO COMERCIO, LDA")
        self.assertEqual(res.address, "Avenida 4 de Fevereiro, Luanda")
        self.assertEqual(res.phone, "900000000")
        self.assertEqual(res.email, "geral@demo.ao")
        self.assertEqual(res.status, "Activo")
        self.assertIn("CAE 32904", res.activity or "")
        self.assertIn("Regime de Exclusão", res.activity or "")
        # Protecção de dados pessoais (BI representante legal excluído)
        self.assertNotIn("nsrfrdb", res.raw_fields)
        self.assertNotIn("nsrcwfzr", res.raw_fields)
        self.assertEqual(res.raw_fields["regime_iva_label"], "Regime de Exclusão")

    def test_rejects_malformed_nif_and_prevents_path_injection(self):
        svc = AgtNifLookupService()
        for bad in ("", "123", "../etc/passwd", "5001767798/admin", "50017?x=1"):
            with self.assertRaises(ValueError):
                svc.lookup(bad)

    def test_falls_back_to_known_catalog_when_minfin_api_fails(self):
        class _FailSession:
            def get(self, _url, **_kwargs):
                raise TimeoutError("MINFIN timeout")

        svc = AgtNifLookupService()
        with patch.object(svc, "_session", return_value=_FailSession()):
            res = svc.lookup("5410000866")
        self.assertEqual(res.company_name, "Unitel S.A.")


if __name__ == "__main__":
    unittest.main()
