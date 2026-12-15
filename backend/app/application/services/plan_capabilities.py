"""Mapa de capacidades por plano — alinhado à página /planos e migration 011."""

from __future__ import annotations

from app.domain.catalog.plan_feature_matrix import commercial_feature_overrides
from app.domain.entities.admin_config import SubscriptionPlan


def _limit_label(value: int | None, *, enabled: bool = True) -> str:
    if not enabled:
        return "—"
    if value is None:
        return "Ilimitado"
    return str(value)


def build_plan_capabilities(plan: SubscriptionPlan) -> dict:
    """Capacidades efectivas do plano para API e UI."""
    try:
        defaults = commercial_feature_overrides(plan.code)
    except KeyError:
        defaults = {}
    features = {**defaults, **(plan.features or {})}
    scraping = bool(features.get("scraping"))
    max_scraping = features.get("max_scraping_items_monthly")
    esg_advanced = bool(features.get("esg_advanced"))
    esg_basic = bool(features.get("esg_basic"))

    return {
        "plan_code": plan.code,
        "plan_name": plan.name,
        "support_sla": features.get("support_sla"),
        "projects_limit": plan.max_projects,
        "projects_limit_label": _limit_label(plan.max_projects, enabled=True),
        "team_members_limit": plan.max_users,
        "team_members_limit_label": _limit_label(plan.max_users, enabled=True),
        "monte_carlo_iterations_limit": plan.max_monte_carlo_iterations,
        "scraping_enabled": scraping,
        "auto_ingestion_enabled": scraping,
        "scraping_monthly_limit": max_scraping if scraping else 0,
        "scraping_limit_label": (
            _limit_label(max_scraping, enabled=scraping) if scraping else "—"
        ),
        "monte_carlo_enabled": bool(features.get("monte_carlo", False)),
        "sensitivity_enabled": bool(features.get("sensitivity", False)),
        "reports_international": bool(features.get("reports_international")),
        "reports_bfa": bool(features.get("reports_bfa")),
        "reports_bda": bool(features.get("reports_bda")),
        "reports_aipex": bool(features.get("reports_aipex")),
        "bank_api_enabled": bool(features.get("bank_api")),
        "esg_enabled": esg_basic or esg_advanced,
        "esg_advanced_enabled": esg_advanced,
        "digital_twin_enabled": bool(features.get("digital_twin")),
        "sroi_enabled": bool(features.get("sroi")),
        "priority_support": bool(features.get("priority_support")),
        "erp_billing_integration": bool(features.get("erp_billing_integration")),
        "erp_auto_fiscal_invoice": bool(features.get("erp_auto_fiscal_invoice")),
        "academic_cohort_sharing": bool(features.get("academic_cohort_sharing")),
        "public_ppp_cba": bool(features.get("public_ppp_cba")),
        "ipo_valuation_module": bool(features.get("ipo_valuation_module") or plan.code in ("ipo_advisory", "enterprise")),
        "markets_terminal": bool(
            features.get("markets_terminal")
            or features.get("markets_full_access")
            or features.get("ipo_valuation_module")
            or plan.code
            in (
                "markets_investor",
                "markets_institutional",
                "ipo_advisory",
                "enterprise",
                "academia_institutional",
                "government",
            )
        ),
        "markets_institutional": bool(
            features.get("markets_institutional")
            or features.get("ipo_valuation_module")
            or plan.code
            in (
                "markets_institutional",
                "ipo_advisory",
                "enterprise",
                "academia_institutional",
                "government",
            )
        ),
        "aeo_simulator_and_export": bool(
            features.get("aeo_simulator_and_export")
            or plan.code in ("business", "ipo_advisory", "enterprise", "academia_institutional", "government")
        ),
        "connect_standardizer_full": bool(
            features.get("connect_standardizer_full")
            or plan.code in ("business", "ipo_advisory", "enterprise", "academia_institutional", "government")
        ),
        "api_monthly_quota": int(features.get("api_monthly_quota") or 100),
        "max_api_keys": int(features.get("max_api_keys") or 1),
        "premium_report_covers": bool(
            features.get("premium_report_covers")
            or plan.code in ("business", "enterprise", "ipo_advisory", "academia_institutional", "government")
        ),
        "investcontrol_360": bool(
            features.get("investcontrol_360")
            or plan.code in ("starter", "business", "enterprise", "ipo_advisory", "academia_institutional", "government")
        ),
        "investcontrol_max_projects": features.get("investcontrol_max_projects"),
    }
