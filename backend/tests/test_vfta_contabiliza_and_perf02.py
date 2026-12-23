"""Testes do Hub Universal ERP/CRM, Conector Contabiliza (APD k>=5, HMAC) & V-PERF-02."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.application.services.financier_portfolio_loader import FinancierPortfolioLoader
from app.application.services.integration_config_service import IntegrationConfigService, mask_settings
from app.config import Config
from app.domain.enums.integration_key import IntegrationKey
from app.domain.enums.user_role import UserRole
from app.infrastructure.erp.connectors.contabiliza_connector import (
    ContabilizaConnector,
    normalize_financial_pack,
    normalize_hr_pack_aggregated,
    normalize_sales_pack_prices,
    normalize_valuation_inputs,
    verify_contabiliza_webhook_signature,
)


class TestMigration075AndConfig(unittest.TestCase):
    def test_migration_075_defines_tables_k_anonymity_and_rls(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "075_erp_ecosystem_hub.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for tok in (
            "public.erp_connections",
            "public.erp_company_consents",
            "public.erp_sync_runs",
            "public.cost_payroll_benchmarks",
            "chk_payroll_k_anonymity_strict",
            "active_employees_count >= 5",
            "TO service_role",
            "REVOKE ALL ON TABLE public.erp_connections FROM anon, authenticated",
        ):
            self.assertIn(tok, sql, tok)

    def test_integration_key_and_mask_settings_hide_webhook_secret(self):
        self.assertEqual(IntegrationKey.CONTABILIZA.value, "contabiliza")
        masked = mask_settings(
            {
                "base_url": "https://contabiliza.website",
                "api_key": "fake_test_key_12345678",
                "webhook_secret": "fake_wh_secret_9876",
            }
        )
        self.assertEqual(masked["base_url"], "https://contabiliza.website")
        self.assertTrue(masked["api_key"].startswith("****"))
        self.assertTrue(masked["webhook_secret"].startswith("****"))

        repo = SimpleNamespace(find_by_key=lambda _k: None)
        cfg = Config(
            CONTABILIZA_BASE_URL="https://contabiliza.website/",
            CONTABILIZA_API_KEY="env-test-key",
            CONTABILIZA_WEBHOOK_SECRET="env-wh-secret",
        )
        svc = IntegrationConfigService(repo, cfg)
        out = svc.get_contabiliza_config()
        self.assertEqual(out["base_url"], "https://www.contabiliza.website")
        self.assertEqual(out["api_key"], "env-test-key")
        self.assertEqual(out["webhook_secret"], "env-wh-secret")

    def test_erp_hub_repository_enforces_k_anonymity_on_insert(self):
        from app.infrastructure.supabase.erp_hub_repository import SupabaseErpHubRepository

        inserted: list[dict] = []

        class _Tbl:
            def insert(self, payload):
                inserted.append(dict(payload))
                return SimpleNamespace(execute=lambda: SimpleNamespace(data=[payload]))

        repo = SupabaseErpHubRepository(SimpleNamespace(table=lambda _n: _Tbl()))
        repo.save_payroll_benchmark(
            country_code="AO",
            province="Luanda",
            sector="industria",
            period_ym="2026-12",
            currency="AOA",
            active_employees_count=3,
            avg_gross_salary=900000.0,
            avg_total_personnel_cost=972000.0,
        )
        self.assertFalse(inserted[-1]["k_anonymity_passed"])
        self.assertIsNone(inserted[-1]["avg_gross_salary"])
        self.assertIsNone(inserted[-1]["avg_total_personnel_cost"])
        self.assertEqual(inserted[-1]["validation_status"], "quarantined")

        repo.save_payroll_benchmark(
            country_code="AO",
            province="Luanda",
            sector="industria",
            period_ym="2026-12",
            currency="AOA",
            active_employees_count=10,
            avg_gross_salary=450000.0,
            avg_total_personnel_cost=486000.0,
        )
        self.assertTrue(inserted[-1]["k_anonymity_passed"])
        self.assertEqual(inserted[-1]["avg_gross_salary"], 450000.0)
        self.assertEqual(inserted[-1]["validation_status"], "pending")


class TestContabilizaConnectorAndApdGuardrails(unittest.TestCase):
    def test_pack_urls_append_anonymized_flag_and_opt_in_companies(self):
        conn = ContabilizaConnector(base_url="https://contabiliza.website", api_key="dummy-key")
        self.assertIn("anonymized=1", conn._pack_url("sales-pack", "c1", 2026, anonymized=True))
        self.assertIn("anonymized=1", conn._pack_url("hr-pack", "c1", 2026, anonymized=True))
        self.assertNotIn("anonymized=1", conn._pack_url("financial-pack", "c1", 2026))

        with patch(
            "app.infrastructure.erp.connectors.contabiliza_connector.safe_erp_get_json",
            return_value={
                "companies": [
                    {"companyId": "c1", "name": "Opt-in SA", "viabilizaEnabled": True},
                    {"id": "c3", "nome": "Alias Empresa Lda", "nif": "500123456", "moeda": "AOA"},
                    {"companyId": "c2", "name": "Opt-out Lda", "viabilizaEnabled": False},
                ]
            },
        ):
            rows = conn.list_companies()
        self.assertEqual([r["companyId"] for r in rows], ["c1", "c3"])
        self.assertEqual(rows[1]["name"], "Alias Empresa Lda")
        self.assertEqual(rows[1]["taxId"], "500123456")
        self.assertEqual(rows[1]["currency"], "AOA")

    def test_financial_pack_checks_balance_identity(self):
        balanced = {
            "entity": {"companyId": "c1", "name": "Alpha", "countryCode": "AO", "currency": "AOA", "year": 2026},
            "kpis": {"revenue": 145000000, "ebitda": 38400000, "netIncome": 24100000, "totalAssets": 210, "totalEquity": 128, "totalLiabilities": 82},
        }
        res_ok = normalize_financial_pack(balanced)
        self.assertEqual(res_ok["vfta_meta"]["validation_status"], "validated")
        self.assertEqual(res_ok["vfta_meta"]["quality_class"], "D3")
        self.assertEqual(res_ok["canonical"]["balance_identity_diff"], 0.0)

        unbalanced = {
            "entity": {"companyId": "c1", "name": "Beta", "year": 2026},
            "kpis": {"totalAssets": 500, "totalEquity": 100, "totalLiabilities": 100},
        }
        res_bad = normalize_financial_pack(unbalanced)
        self.assertEqual(res_bad["vfta_meta"]["validation_status"], "quarantined")
        self.assertEqual(res_bad["vfta_meta"]["quality_class"], "D6")
        self.assertEqual(res_bad["canonical"]["balance_identity_diff"], 300.0)

    def test_valuation_sales_pii_strip_and_hr_k_anonymity(self):
        val = normalize_valuation_inputs(
            {
                "entity": {"companyId": "c1", "countryCode": "AO", "currency": "AOA"},
                "dcfSummary": {"baseYear": 2026, "latestFreeCashFlow": 29500000, "latestEbitda": 38400000},
                "historicalSeries": [{"year": 2025, "revenue": 120000000, "freeCashFlow": 20000000}],
            }
        )
        self.assertEqual(val["vfta_meta"]["quality_class"], "D3")
        self.assertEqual(len(val["historical_series"]), 1)

        sales = normalize_sales_pack_prices(
            {
                "entity": {"companyId": "c1", "year": 2026},
                "summary": {"avgUnitPrice": 5200, "customerName": "João Silva", "nif": "500111222", "email": "a@b.ao"},
                "monthlySeries": [{"month": "2026-01", "avgPrice": 5100, "client": "Secret Client"}],
            }
        )
        self.assertEqual(sales["vfta_meta"]["quality_class"], "D6")
        self.assertEqual(sales["vfta_meta"]["validation_status"], "quarantined")
        self.assertNotIn("customerName", sales["summary"])
        self.assertNotIn("nif", sales["summary"])
        self.assertNotIn("email", sales["summary"])
        self.assertNotIn("client", sales["monthly_series"][0])

        # k < 5 -> suprimição obrigatória de salários
        hr_small = normalize_hr_pack_aggregated(
            {
                "entity": {"companyId": "c1", "year": 2026},
                "summary": {"activeEmployees": 3, "avgGrossSalary": 850000, "employees": [{"name": "Ana"}]},
                "payrollHistory": [{"period": "2026-01", "avgSalary": 850000}],
            }
        )
        self.assertFalse(hr_small["k_anonymity_passed"])
        self.assertTrue(hr_small["suppressed_for_k_anonymity"])
        self.assertIsNone(hr_small["summary"]["avgGrossSalary"])
        self.assertEqual(hr_small["payroll_history"], [])

        # k >= 5 -> permitido agregado mas SEM PII individual
        hr_ok = normalize_hr_pack_aggregated(
            {
                "entity": {"companyId": "c1", "year": 2026},
                "summary": {"activeEmployees": 12, "avgGrossSalary": 420000, "employees": [{"name": "Ana"}], "iban": "AO06..."},
                "payrollHistory": [{"period": "2026-01", "avgSalary": 420000, "employeeName": "Ana"}],
            }
        )
        self.assertTrue(hr_ok["k_anonymity_passed"])
        self.assertFalse(hr_ok["suppressed_for_k_anonymity"])
        self.assertEqual(hr_ok["summary"]["avgGrossSalary"], 420000)
        self.assertNotIn("employees", hr_ok["summary"])
        self.assertNotIn("iban", hr_ok["summary"])
        self.assertNotIn("employeeName", hr_ok["payroll_history"][0])

    def test_hmac_webhook_signature_verification(self):
        body = b'{"event":"month.closed","companyId":"c1"}'
        secret = "test-webhook-secret"
        good_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_contabiliza_webhook_signature(body, good_sig, secret))
        self.assertTrue(verify_contabiliza_webhook_signature(body, f"sha256={good_sig}", secret))
        self.assertFalse(verify_contabiliza_webhook_signature(body, "deadbeef", secret))
        self.assertFalse(verify_contabiliza_webhook_signature(body, good_sig, ""))
        self.assertFalse(verify_contabiliza_webhook_signature(body, "", secret))


class TestContabilizaFlaskRoutes(unittest.TestCase):
    def _build_app(self, *, api_key: str = "", webhook_secret: str = ""):
        from app import create_app

        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
            CONTABILIZA_BASE_URL="https://contabiliza.website",
            CONTABILIZA_API_KEY=api_key,
            CONTABILIZA_WEBHOOK_SECRET=webhook_secret,
        )
        dummy_sb = SimpleNamespace(
            table=lambda _n: SimpleNamespace(
                select=lambda *_a, **_k: SimpleNamespace(
                    eq=lambda *_a, **_k: SimpleNamespace(
                        limit=lambda *_a, **_k: SimpleNamespace(
                            execute=lambda: SimpleNamespace(data=[])
                        )
                    )
                )
            )
        )
        with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
            return create_app(cfg)

    def test_webhook_fail_closed_and_accepts_valid_hmac(self):
        app_no_sec = self._build_app(webhook_secret="")
        r503 = app_no_sec.test_client().post(
            "/api/v1/connect/webhooks/contabiliza",
            data=b'{"event":"month.closed"}',
            content_type="application/json",
        )
        self.assertEqual(r503.status_code, 503)

        app = self._build_app(webhook_secret="wh-secret-test")
        client = app.test_client()
        raw = json.dumps({"event": "month.closed", "companyId": "c1"}).encode("utf-8")
        bad = client.post(
            "/api/v1/connect/webhooks/contabiliza",
            data=raw,
            headers={"Content-Type": "application/json", "X-Contabiliza-Signature": "wrong"},
        )
        self.assertEqual(bad.status_code, 401)

        sig = hmac.new(b"wh-secret-test", raw, hashlib.sha256).hexdigest()
        bad_evt_raw = json.dumps({"event": "delete.all"}).encode("utf-8")
        bad_evt_sig = hmac.new(b"wh-secret-test", bad_evt_raw, hashlib.sha256).hexdigest()
        r400 = client.post(
            "/api/v1/connect/webhooks/contabiliza",
            data=bad_evt_raw,
            headers={"Content-Type": "application/json", "X-Contabiliza-Signature": bad_evt_sig},
        )
        self.assertEqual(r400.status_code, 400)

        r202 = client.post(
            "/api/v1/connect/webhooks/contabiliza",
            data=raw,
            headers={"Content-Type": "application/json", "X-Contabiliza-Signature": f"sha256={sig}"},
        )
        self.assertEqual(r202.status_code, 202)
        self.assertTrue(r202.get_json()["accepted"])

    def test_companies_and_sync_routes_enforce_admin_key_config(self):
        app = self._build_app(api_key="")
        container = app.extensions["container"]
        admin = SimpleNamespace(
            id=uuid4(),
            email="admin@viabiliza.ao",
            role=UserRole.ADMIN,
            is_active=True,
            admin_depts=(),
            admin_countries=(),
        )
        from datetime import datetime, timezone
        from app.application.interfaces.token_service import TokenPayload

        token = container.token_service.create_access_token(
            TokenPayload(user_id=admin.id, email=admin.email, role=admin.role.value)
        )
        with patch.object(container.user_repository, "find_by_id", return_value=admin):
            r503 = app.test_client().get(
                "/api/v1/connect/erp/contabiliza/companies",
                headers={"Authorization": f"Bearer {token}"},
            )
        self.assertEqual(r503.status_code, 503)


class TestVPerf02NoRedundantQueries(unittest.TestCase):
    def test_financier_loader_caches_owned_projects_and_single_doc_query(self):
        pid = uuid4()
        fid = uuid4()
        uid = uuid4()
        actor = SimpleNamespace(id=uid, role=SimpleNamespace(value="financial"))
        proj = SimpleNamespace(
            id=pid,
            owner_id=uid,
            name="P1",
            company_name="C1",
            sector=SimpleNamespace(value="industria"),
            status=SimpleNamespace(value="approved"),
            investment_amount=1000,
            updated_at=datetime.now(timezone.utc),
        )
        fin = SimpleNamespace(
            id=fid,
            project_id=pid,
            approved_amount=500,
            monitoring_status="green",
            is_portfolio_active=lambda: True,
        )
        find_by_id_calls = 0

        def _find_by_id(_pid):
            nonlocal find_by_id_calls
            find_by_id_calls += 1
            return proj

        doc_count_calls = 0
        doc_list_calls = 0

        class _DocsRepo:
            def count_pending_by_financing(self, _fid):
                nonlocal doc_count_calls
                doc_count_calls += 1
                return 0

            def list_by_financing(self, _fid):
                nonlocal doc_list_calls
                doc_list_calls += 1
                return [
                    SimpleNamespace(doc_type="measurement", validation_status="pending"),
                    SimpleNamespace(doc_type="contract", validation_status="pending"),
                ]

        policy = SimpleNamespace(
            can_list_portfolio=lambda _a: True,
            portfolio_bank_code=lambda _a: None,
            financial_owner_id_filter=lambda _a: uid,
            can_view_financing=lambda _a, _f, project=None: True,
        )
        loader = FinancierPortfolioLoader(
            users=SimpleNamespace(find_by_id=lambda _u: actor),
            projects=SimpleNamespace(find_all=lambda *_a, **_k: [proj], find_by_id=_find_by_id),
            financing_repo=SimpleNamespace(
                find_by_project=lambda _p: [fin],
                update_monitoring_status=lambda _i, _s: fin,
            ),
            cost_items=SimpleNamespace(find_by_project=lambda _p: []),
            tasks=SimpleNamespace(find_by_project=lambda _p: []),
            disbursements=SimpleNamespace(count_pending_by_financing=lambda _f: 0),
            documents=_DocsRepo(),
            policy=policy,
        )
        _, visible, _ = loader.load_visible_financings(uid)
        self.assertEqual(len(visible), 1)
        self.assertEqual(find_by_id_calls, 0)  # Cache reutilizou projecto de `owned`

        with patch("app.application.services.financier_portfolio_loader.build_financial_snapshot", return_value={}), \
             patch("app.application.services.financier_portfolio_loader.detect_project_alerts", return_value=[]), \
             patch("app.application.services.financier_portfolio_loader.build_schedule_snapshot", return_value={}), \
             patch("app.application.services.financier_portfolio_loader._financing_output", return_value={}):
            item = loader.enrich_item(fin, proj)
        self.assertEqual(doc_count_calls, 0)  # Sem query count duplicada
        self.assertEqual(doc_list_calls, 1)
        self.assertEqual(item["project_status"], "approved")


class TestSprintE3E4ReadRoutes(unittest.TestCase):
    def test_sync_runs_consents_and_payroll_routes(self):
        from app import create_app
        from app.application.interfaces.token_service import TokenPayload

        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        dummy_sb = SimpleNamespace(
            table=lambda _n: SimpleNamespace(
                select=lambda *_a, **_k: SimpleNamespace(
                    eq=lambda *_a, **_k: SimpleNamespace(
                        limit=lambda *_a, **_k: SimpleNamespace(
                            execute=lambda: SimpleNamespace(data=[])
                        )
                    )
                )
            )
        )
        with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
            app = create_app(cfg)
        container = app.extensions["container"]
        admin = SimpleNamespace(
            id=uuid4(),
            email="admin@viabiliza.ao",
            role=UserRole.ADMIN,
            is_active=True,
            admin_depts=(),
            admin_countries=(),
        )
        tok = container.token_service.create_access_token(
            TokenPayload(user_id=admin.id, email=admin.email, role=admin.role.value)
        )
        hdrs = {"Authorization": f"Bearer {tok}"}
        client = app.test_client()
        with patch.object(container.user_repository, "find_by_id", return_value=admin), \
             patch.object(container.erp_hub_repository, "list_sync_runs", return_value=[{"id": "1", "pack_type": "webhook"}]), \
             patch.object(container.erp_hub_repository, "list_company_consents", return_value=[{"id": "c1", "viabiliza_enabled": True}]), \
             patch.object(container.erp_hub_repository, "list_payroll_benchmarks", return_value=[{"id": "p1", "k_anonymity_passed": True}]):
            r_runs = client.get("/api/v1/connect/erp/sync-runs", headers=hdrs)
            r_cons = client.get("/api/v1/connect/erp/consents", headers=hdrs)
            r_pay = client.get("/api/v1/connect/erp/payroll-benchmarks", headers=hdrs)
        self.assertEqual(r_runs.status_code, 200)
        self.assertEqual(r_runs.get_json()["total"], 1)
        self.assertEqual(r_cons.status_code, 200)
        self.assertEqual(r_cons.get_json()["total"], 1)
        self.assertEqual(r_pay.status_code, 200)
        self.assertEqual(r_pay.get_json()["k_anonymity_min"], 5)


if __name__ == "__main__":
    unittest.main()
