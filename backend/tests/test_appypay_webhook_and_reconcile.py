"""Testes do Webhook AppyPay (/api/v1/webhooks/appypay) e Reconciliador de Pagamentos Pendentes."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
from types import SimpleNamespace
import unittest
from uuid import UUID, uuid4

from flask import Flask

from app.application.services.commercial_pricing_service import CommercialPricingService
from app.application.use_cases.subscriptions.appy_pay_payments import (
    PollAppyPayPaymentUseCase,
    ProcessAppyPayWebhookUseCase,
    ReconcilePendingAppyPayPaymentsUseCase,
)
from app.domain.entities.admin_config import SubscriptionPlan, UserSubscription
from app.domain.enums.subscription_status import SubscriptionStatus
from app.domain.exceptions.domain_exceptions import AuthenticationError
from app.infrastructure.payments.appy_pay_client import AppyPayError
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.subscription_routes import subscriptions_bp


class _StubSettingsRepo:
    def get_pricing_promotion(self):
        return {"active": False}


class _MemSubRepo:
    def __init__(self) -> None:
        self.plan = SubscriptionPlan(
            id=uuid4(),
            code="ipo_advisory",
            name="IPO & Corporate Valuation",
            description="",
            price_monthly=1500,
            price_yearly=2600,
            currency="AOA",
            max_projects=None,
            max_users=10,
            max_monte_carlo_iterations=50000,
            features={"billing_periods": ["semiannual", "yearly"]},
            is_active=True,
            display_order=6,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.assigned: list[UserSubscription] = []

    def find_plan_by_code(self, code: str):
        return self.plan if code == "ipo_advisory" else None

    def assign_subscription(self, *, user_id, plan_id, status, ends_at, created_by):
        sub = UserSubscription(
            id=uuid4(),
            user_id=user_id,
            plan_id=plan_id,
            status=status,
            starts_at=datetime.now(timezone.utc),
            ends_at=ends_at,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.assigned.append(sub)
        return sub


class _MemPaymentRepo:
    def __init__(self, initial_rows: list[dict]) -> None:
        self.rows: dict[str, dict] = {r["id"]: dict(r) for r in initial_rows}

    def find_by_id(self, payment_id: UUID, *, user_id: UUID | None = None):
        row = self.rows.get(str(payment_id))
        if not row:
            return None
        if user_id and str(row["user_id"]) != str(user_id):
            return None
        return dict(row)

    def find_by_charge_id(self, charge_id: str):
        return next((dict(r) for r in self.rows.values() if r.get("appypay_charge_id") == charge_id), None)

    def find_by_merchant_transaction_id(self, merchant_tx: str):
        return next((dict(r) for r in self.rows.values() if r.get("merchant_transaction_id") == merchant_tx), None)

    def find_pending_reconciliation(self, *, limit: int = 40):
        return [
            dict(r)
            for r in list(self.rows.values())[:limit]
            if r["status"] in ("pending", "processing") and r.get("appypay_charge_id")
        ]

    def update_from_appypay(self, payment_id: UUID, **kwargs):
        row = self.rows[str(payment_id)]
        for k, v in kwargs.items():
            if v is not None:
                row[k] = v.isoformat() if isinstance(v, datetime) else str(v) if isinstance(v, UUID) else v
        return dict(row)


class _StubAppyClient:
    def __init__(self, charge_result: dict | Exception, *, configured: bool = True) -> None:
        self._res = charge_result
        self._client_id = "cid" if configured else ""
        self._client_secret = "csec" if configured else ""

    def get_charge(self, charge_id: str):
        if isinstance(self._res, Exception):
            raise self._res
        return dict(self._res)


class AppyPayWebhookAndReconcileTests(unittest.TestCase):
    def _sample_payment(self) -> dict:
        return {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "plan_code": "ipo_advisory",
            "billing_cycle": "semiannual",
            "amount": "1875000.00",
            "currency": "AOA",
            "payment_method": "ref",
            "status": "pending",
            "merchant_transaction_id": "TXABC1234567890",
            "appypay_charge_id": "chg_999",
            "reference_entity": "00348",
            "reference_number": "999888777",
        }

    def test_spoofed_webhook_without_server_confirmation_never_activates(self) -> None:
        p = self._sample_payment()
        subs = _MemSubRepo()
        pays = _MemPaymentRepo([p])
        appy = _StubAppyClient(AppyPayError("Unauthorized"), configured=True)
        pricing = CommercialPricingService(_StubSettingsRepo())
        uc = ProcessAppyPayWebhookUseCase(subs, pays, appy, pricing, sandbox=True, webhook_secret="")

        res = uc.execute(payload={"id": "chg_999", "status": "Paid"})
        self.assertFalse(res["processed"])
        self.assertEqual(len(subs.assigned), 0)
        self.assertEqual(pays.rows[p["id"]]["status"], "pending")

    def test_valid_webhook_confirms_via_appypay_and_activates_subscription_idempotently(self) -> None:
        p = self._sample_payment()
        subs = _MemSubRepo()
        pays = _MemPaymentRepo([p])
        appy = _StubAppyClient({"id": "chg_999", "status": "Success"}, configured=True)
        pricing = CommercialPricingService(_StubSettingsRepo())
        uc = ProcessAppyPayWebhookUseCase(subs, pays, appy, pricing, sandbox=False, webhook_secret="")

        res = uc.execute(payload={"merchantTransactionId": "TXABC1234567890"})
        self.assertTrue(res["activated"])
        self.assertEqual(res["status"], "paid")
        self.assertEqual(len(subs.assigned), 1)
        self.assertEqual(subs.assigned[0].status, SubscriptionStatus.ACTIVE)

        # Replay webhook must be idempotent
        again = uc.execute(payload={"id": "chg_999"})
        self.assertTrue(again.get("already_paid"))
        self.assertEqual(len(subs.assigned), 1)

    def test_hmac_webhook_signature_enforcement_and_flask_route(self) -> None:
        p = self._sample_payment()
        subs = _MemSubRepo()
        pays = _MemPaymentRepo([p])
        appy = _StubAppyClient({"id": "chg_999", "status": "Paid"}, configured=True)
        pricing = CommercialPricingService(_StubSettingsRepo())
        secret = "whsec_live_12345"
        uc = ProcessAppyPayWebhookUseCase(subs, pays, appy, pricing, sandbox=False, webhook_secret=secret)

        app = Flask(__name__)
        subscriptions_bp.container = SimpleNamespace(process_appypay_webhook_use_case=uc)  # type: ignore[attr-defined]
        app.register_blueprint(subscriptions_bp)
        register_error_handlers(app)
        client = app.test_client()

        raw = json.dumps({"id": "chg_999", "status": "Paid"}).encode("utf-8")
        bad = client.post("/api/v1/webhooks/appypay", data=raw, content_type="application/json", headers={"X-AppyPay-Signature": "sha256=bad"})
        self.assertEqual(bad.status_code, 401)
        self.assertEqual(len(subs.assigned), 0)

        sig = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        good = client.post("/api/v1/webhooks/appypay", data=raw, content_type="application/json", headers={"X-AppyPay-Signature": f"sha256={sig}"})
        self.assertEqual(good.status_code, 200)
        self.assertTrue(good.get_json()["activated"])
        self.assertEqual(len(subs.assigned), 1)

    def test_pending_reconciler_activates_closed_browser_payments(self) -> None:
        p = self._sample_payment()
        subs = _MemSubRepo()
        pays = _MemPaymentRepo([p])
        pricing = CommercialPricingService(_StubSettingsRepo())

        unconf_appy = _StubAppyClient({"id": "chg_999", "status": "Paid"}, configured=False)
        poll_unconf = PollAppyPayPaymentUseCase(subs, pays, unconf_appy, pricing)
        rec_skip = ReconcilePendingAppyPayPaymentsUseCase(pays, poll_unconf, unconf_appy).execute()
        self.assertEqual(rec_skip["skipped"], "appypay_not_configured")

        conf_appy = _StubAppyClient({"id": "chg_999", "status": "Paid"}, configured=True)
        poll_conf = PollAppyPayPaymentUseCase(subs, pays, conf_appy, pricing, sandbox=False)
        rec_ok = ReconcilePendingAppyPayPaymentsUseCase(pays, poll_conf, conf_appy).execute()
        self.assertEqual(rec_ok["checked"], 1)
        self.assertEqual(rec_ok["activated"], 1)
        self.assertEqual(pays.rows[p["id"]]["status"], "paid")
        self.assertEqual(len(subs.assigned), 1)


if __name__ == "__main__":
    unittest.main()
