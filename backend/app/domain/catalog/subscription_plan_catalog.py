"""Catálogo comercial alinhado à página /planos (5 pacotes + free interno)."""

from decimal import Decimal

from app.domain.catalog.plan_commercial_pricing import (
    PLAN_AOA_PRICING,
    aoa_to_usd_display,
    cycles_for_plan,
)
from app.domain.catalog.plan_feature_matrix import commercial_feature_overrides


def _aoa_features(code: str, extra: dict) -> dict:
    cycles = list(cycles_for_plan(code))
    base = {
        **extra,
        "billing_periods": cycles,
    }
    pricing = PLAN_AOA_PRICING.get(code)
    if pricing is None:
        return {
            **base,
            "price_semiannual_aoa": 0,
            "price_yearly_aoa": 0,
            "reference_semiannual_aoa": 0,
            "reference_yearly_aoa": 0,
        }
    result = dict(base)
    for cycle in cycles:
        entry = pricing.get(cycle)
        if entry:
            result[f"price_{cycle}_aoa"] = entry["fixed"]
            result[f"reference_{cycle}_aoa"] = entry["reference"]
    return result


def _features(code: str, *, support_sla: str) -> dict:
    return _aoa_features(code, {**commercial_feature_overrides(code), "support_sla": support_sla})


SUBSCRIPTION_PLAN_CATALOG: list[dict] = [
    {
        "code": "free",
        "name": "Gratuito",
        "description": "Plano inicial interno para experimentar a plataforma",
        "price_monthly": Decimal("0"),
        "price_yearly": Decimal("0"),
        "currency": "AOA",
        "max_projects": 3,
        "max_users": 1,
        "max_monte_carlo_iterations": 1000,
        "display_order": 0,
        "features": {
            **_features("free", support_sla="Email (72h)"),
            "price_semiannual_aoa": 0,
            "price_yearly_aoa": 0,
        },
    },
    {
        "code": "starter",
        "name": "Starter",
        "description": "Para PMEs e consultores individuais",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["starter"]["semiannual"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["starter"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": 20,
        "max_users": 1,
        "max_monte_carlo_iterations": 10000,
        "display_order": 1,
        "features": _features("starter", support_sla="Email (48h)"),
    },
    {
        "code": "business",
        "name": "Business",
        "description": "Para empresas e consultorias de médio porte",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["business"]["semiannual"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["business"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": None,
        "max_users": 5,
        "max_monte_carlo_iterations": 50000,
        "display_order": 2,
        "features": _features("business", support_sla="Prioritário (24h)"),
    },
    {
        "code": "enterprise",
        "name": "Enterprise",
        "description": "Para grandes empresas, bancos e organizações",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["enterprise"]["semiannual"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["enterprise"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": None,
        "max_users": None,
        "max_monte_carlo_iterations": 50000,
        "display_order": 3,
        "features": _features("enterprise", support_sla="Dedicado (4h)"),
    },
    {
        "code": "academia_institutional",
        "name": "Academia Institucional",
        "description": "Para universidades, faculdades e centros de investigação",
        "price_monthly": aoa_to_usd_display(
            PLAN_AOA_PRICING["academia_institutional"]["semiannual"]["fixed"]
        ),
        "price_yearly": aoa_to_usd_display(
            PLAN_AOA_PRICING["academia_institutional"]["yearly"]["fixed"]
        ),
        "currency": "AOA",
        "max_projects": None,
        "max_users": 250,
        "max_monte_carlo_iterations": 50000,
        "display_order": 4,
        "features": _features("academia_institutional", support_sla="Prioritário"),
    },
    {
        "code": "government",
        "name": "Governo",
        "description": "Para instituições públicas e governamentais",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["government"]["semiannual"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["government"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": None,
        "max_users": None,
        "max_monte_carlo_iterations": 50000,
        "display_order": 5,
        "features": _features("government", support_sla="24/7"),
    },
    {
        "code": "ipo_advisory",
        "name": "IPO & Corporate Valuation (Add-On)",
        "description": "Módulo separado para abertura de capital em bolsas africanas (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["ipo_advisory"]["semiannual"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["ipo_advisory"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": None,
        "max_users": 10,
        "max_monte_carlo_iterations": 50000,
        "display_order": 6,
        "features": _features("ipo_advisory", support_sla="Dedicado (4h)"),
    },
    {
        "code": "markets_investor",
        "name": "ViabilizA+ Markets Investidor",
        "description": "Acesso independente ao terminal BODIVA (7 acções), dívida pública OT-NR e 10 bolsas africanas com passes 24h–7d ou mensalidade.",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["markets_investor"]["monthly"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["markets_investor"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": 1,
        "max_users": 1,
        "max_monte_carlo_iterations": 1000,
        "display_order": 7,
        "features": _features("markets_investor", support_sla="Email (24h)"),
    },
    {
        "code": "markets_institutional",
        "name": "ViabilizA+ Markets Institucional",
        "description": "Terminal profissional multi-utilizador (10 lugares) com Observatório AEO, simulador macro, importação BODIVA e exportações PDF.",
        "price_monthly": aoa_to_usd_display(PLAN_AOA_PRICING["markets_institutional"]["monthly"]["fixed"]),
        "price_yearly": aoa_to_usd_display(PLAN_AOA_PRICING["markets_institutional"]["yearly"]["fixed"]),
        "currency": "AOA",
        "max_projects": 3,
        "max_users": 10,
        "max_monte_carlo_iterations": 10000,
        "display_order": 8,
        "features": _features("markets_institutional", support_sla="Dedicado (4h)"),
    },
]

DEPRECATED_PLAN_CODES = frozenset({"academic", "social_impact", "professional"})
