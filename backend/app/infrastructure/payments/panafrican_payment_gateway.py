"""Roteador de Gateways de Pagamento Pan-Africanos (P2.1 — Fail-Closed / VFTA-DQ-001).

Mapeia automaticamente os métodos disponíveis por país/moeda:
- Angola (`AO` / `AOA`): **AppyPay** (Multicaixa Express / Referência)
- África Ocidental / Austral (`NG`, `GH`, `ZA`, `KE`, `CI`, `EG`, `RW`): **Paystack** / **Flutterwave**
- África Oriental / Moçambique (`TZ`, `MZ`, `KE`, `UG`, `RW`): **M-Pesa** (via agregador ou directo)
- Internacional (`USD`, `EUR` + 29 países): **Stripe**

Princípio estrito:
- Sem credenciais reais configuradas nas variáveis de ambiente, ``configured`` é
  sempre ``False`` e ``initiate_checkout()`` **falha fechado** (nunca simula
  confirmação de pagamento em produção).
"""

from __future__ import annotations

import os
from typing import Any

import requests

COUNTRY_PREFERRED_RAILS: dict[str, list[str]] = {
    "AO": ["appypay", "stripe"],
    "ZA": ["paystack", "stripe", "flutterwave"],
    "NG": ["paystack", "flutterwave", "stripe"],
    "GH": ["paystack", "flutterwave", "stripe"],
    "KE": ["paystack", "mpesa", "flutterwave", "stripe"],
    "MZ": ["mpesa", "flutterwave", "stripe"],
    "TZ": ["mpesa", "flutterwave", "stripe"],
    "UG": ["mpesa", "flutterwave", "stripe"],
    "RW": ["flutterwave", "mpesa", "stripe"],
    "CI": ["paystack", "flutterwave", "stripe"],
    "SN": ["flutterwave", "stripe"],
    "EG": ["paystack", "stripe"],
}


def _env_present(*keys: str) -> bool:
    return all(bool((os.getenv(k) or "").strip()) for k in keys)


def get_gateway_registry() -> dict[str, dict[str, Any]]:
    """Devolve o estado real de configuração de cada gateway (zero segredos expostos)."""
    return {
        "appypay": {
            "provider": "appypay",
            "display_name": "AppyPay (Multicaixa Express / Referência)",
            "currencies": ["AOA"],
            "region": "AO",
            "configured": _env_present("APPYPAY_CLIENT_ID", "APPYPAY_CLIENT_SECRET", "APPYPAY_RESOURCE"),
        },
        "stripe": {
            "provider": "stripe",
            "display_name": "Stripe (Cartões Internacionais / USD / EUR)",
            "currencies": ["USD", "EUR", "ZAR", "NGN", "KES", "EGP", "MAD"],
            "region": "GLOBAL",
            "configured": _env_present("STRIPE_SECRET_KEY"),
        },
        "paystack": {
            "provider": "paystack",
            "display_name": "Paystack (NGN / GHS / ZAR / KES / USD)",
            "currencies": ["NGN", "GHS", "ZAR", "KES", "XOF", "EGP", "USD"],
            "region": "AFRICA",
            "configured": _env_present("PAYSTACK_SECRET_KEY"),
        },
        "flutterwave": {
            "provider": "flutterwave",
            "display_name": "Flutterwave (Pan-África Card & Mobile Money)",
            "currencies": ["NGN", "GHS", "KES", "UGX", "TZS", "RWF", "ZAR", "XOF", "XAF", "USD", "EUR"],
            "region": "AFRICA",
            "configured": _env_present("FLUTTERWAVE_SECRET_KEY"),
        },
        "mpesa": {
            "provider": "mpesa",
            "display_name": "M-Pesa Mobile Money (MZ / KE / TZ / UG)",
            "currencies": ["MZN", "KES", "TZS", "UGX"],
            "region": "EAST_SOUTH_AFRICA",
            "configured": _env_present("MPESA_CONSUMER_KEY", "MPESA_CONSUMER_SECRET"),
        },
    }


def list_payment_methods_for_country(country: str = "AO") -> dict[str, Any]:
    """Lista os meios de pagamento elegíveis e quais estão activos para o país."""
    cc = (country or "AO").strip().upper()
    registry = get_gateway_registry()
    rail_ids = COUNTRY_PREFERRED_RAILS.get(cc, ["stripe", "flutterwave"])
    methods = [registry[r] for r in rail_ids if r in registry]
    return {
        "country": cc,
        "methods": methods,
        "has_active_gateway": any(m["configured"] for m in methods),
    }


def initiate_paystack_transaction(
    *,
    email: str,
    amount_major: float,
    currency: str,
    reference: str,
    callback_url: str,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Inicializa transacção real na API Paystack (fail-closed sem ``PAYSTACK_SECRET_KEY``)."""
    secret = (os.getenv("PAYSTACK_SECRET_KEY") or "").strip()
    if not secret:
        return {"ok": False, "configured": False, "provider": "paystack", "error": "PAYSTACK_SECRET_KEY não configurada."}
    if amount_major <= 0:
        return {"ok": False, "configured": True, "provider": "paystack", "error": "Montante inválido."}

    resp = requests.post(
        "https://api.paystack.co/transaction/initialize",
        headers={"Authorization": f"Bearer {secret}", "Content-Type": "application/json"},
        json={
            "email": email,
            "amount": int(round(amount_major * 100)),
            "currency": currency.upper(),
            "reference": reference,
            "callback_url": callback_url,
        },
        timeout=timeout,
        verify=True,
    )
    if resp.status_code >= 400:
        return {"ok": False, "configured": True, "provider": "paystack", "status": resp.status_code, "error": "paystack_init_failed"}
    payload = resp.json() if resp.content else {}
    data = payload.get("data") or {}
    return {
        "ok": bool(payload.get("status")),
        "configured": True,
        "provider": "paystack",
        "authorization_url": data.get("authorization_url"),
        "reference": data.get("reference") or reference,
    }


def initiate_stripe_checkout_session(
    *,
    email: str,
    amount_major: float,
    currency: str,
    product_name: str,
    success_url: str,
    cancel_url: str,
    timeout: float = 12.0,
) -> dict[str, Any]:
    """Cria sessão real Stripe Checkout (fail-closed sem ``STRIPE_SECRET_KEY``)."""
    secret = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not secret:
        return {"ok": False, "configured": False, "provider": "stripe", "error": "STRIPE_SECRET_KEY não configurada."}
    if amount_major <= 0:
        return {"ok": False, "configured": True, "provider": "stripe", "error": "Montante inválido."}

    resp = requests.post(
        "https://api.stripe.com/v1/checkout/sessions",
        headers={"Authorization": f"Bearer {secret}"},
        data={
            "mode": "payment",
            "customer_email": email,
            "success_url": success_url,
            "cancel_url": cancel_url,
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][currency]": currency.lower(),
            "line_items[0][price_data][unit_amount]": str(int(round(amount_major * 100))),
            "line_items[0][price_data][product_data][name]": product_name[:120],
        },
        timeout=timeout,
        verify=True,
    )
    if resp.status_code >= 400:
        return {"ok": False, "configured": True, "provider": "stripe", "status": resp.status_code, "error": "stripe_init_failed"}
    data = resp.json() if resp.content else {}
    return {
        "ok": bool(data.get("url")),
        "configured": True,
        "provider": "stripe",
        "checkout_url": data.get("url"),
        "session_id": data.get("id"),
    }
