"""Carta Estratégica, Matriz de Scoring (7 Critérios = 100%) e RBAC do Viabiliza+Africa Summit 2028."""

from __future__ import annotations

from typing import Any

SUMMIT_ALL_PERMISSIONS = (
    "manage_team",
    "manage_delegates",
    "evaluate_projects",
    "manage_sponsors",
    "manage_budget",
    "manage_datarooms",
    "view_analytics",
)

SUMMIT_ROLE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "executive_director": {
        "label_pt": "Director(a) do Summit · Comissão Executiva",
        "label_en": "Summit Executive Director · Executive Board",
        "label_fr": "Directeur(rice) du Sommet · Comité Exécutif",
        "permissions": list(SUMMIT_ALL_PERMISSIONS),
    },
    "delegate_operations": {
        "label_pt": "Gestão de Inscrições, Logística & Delegados",
        "label_en": "Delegate Registrations, Logistics & Operations",
        "label_fr": "Gestion des Inscriptions, Logistique & Délégués",
        "permissions": ["manage_delegates", "view_analytics"],
    },
    "investment_committee": {
        "label_pt": "Comité Técnico e de Investimento (Scoring & Data Room)",
        "label_en": "Technical & Investment Committee (Scoring & Data Room)",
        "label_fr": "Comité Technique & d'Investissement (Scoring & Data Room)",
        "permissions": ["evaluate_projects", "manage_datarooms", "view_analytics"],
    },
    "partnerships_sponsors": {
        "label_pt": "Coordenador de Parcerias, Patrocínios & Stands",
        "label_en": "Partnerships, Sponsorships & Exhibition Coordinator",
        "label_fr": "Coordinateur Partenariats, Sponsoring & Stands",
        "permissions": ["manage_sponsors", "manage_budget", "view_analytics"],
    },
    "academic_observatory": {
        "label_pt": "Conselho Consultivo Académico & Observatório",
        "label_en": "Academic Advisory Council & Observatory",
        "label_fr": "Conseil Consultatif Académique & Observatoire",
        "permissions": ["evaluate_projects", "view_analytics"],
    },
}

SCORING_CRITERIA_WEIGHTS = {
    "score_financial_25": 0.25,
    "score_technical_15": 0.15,
    "score_market_15": 0.15,
    "score_employment_15": 0.15,
    "score_regional_10": 0.10,
    "score_esg_10": 0.10,
    "score_governance_10": 0.10,
}

PIPELINE_PHASES = (
    "1_identification",
    "2_screening",
    "3_technical_eval",
    "4_financial_structuring",
    "5_investor_prep",
    "6_investor_pitch",
    "7_monitoring",
)

SPONSOR_TIER_PRICING_USD = {
    "platinum": 25000.0,
    "gold": 10000.0,
    "silver": 3000.0,
    "exhibitor_stand": 1000.0,
    "institutional_partner": 0.0,
    "knowledge_partner": 0.0,
    "technology_partner": 0.0,
    "media_partner": 0.0,
}

SUMMIT_CHARTER_PILOT_BUDGET = {
    "base_expenses_usd": 137500.0,
    "projected_revenue_usd": 189000.0,
    "projected_surplus_usd": 51500.0,
    "projected_margin_pct": 27.25,
    "expense_blocks": [
        {"key": "venue_logistics", "label_pt": "Local, Audiovisual, Tradução & Segurança", "usd": 34000.0},
        {"key": "marketing_comms", "label_pt": "Marketing, Branding, Website & RP", "usd": 17000.0},
        {"key": "organizing_team", "label_pt": "Equipa de Organização", "usd": 19000.0},
        {"key": "delegate_hospitality", "label_pt": "Recepção de Delegados, Almoços & Jantar", "usd": 30000.0},
        {"key": "platform_tech", "label_pt": "Plataforma, Portal, Dashboard & Data Room", "usd": 25000.0},
        {"key": "contingency_10pct", "label_pt": "Reserva para Contingências (10%)", "usd": 12500.0},
    ],
    "revenue_targets": [
        {"key": "sponsorships", "label_pt": "Patrocínios (2 Platinum, 4 Gold, 8 Silver)", "usd": 114000.0},
        {"key": "tickets", "label_pt": "Bilhetes (300 pagantes × USD 150)", "usd": 45000.0},
        {"key": "exhibitors", "label_pt": "Exposição (20 stands × USD 1.000)", "usd": 20000.0},
        {"key": "submissions", "label_pt": "Submissão de Projectos (100 × USD 100 · c/ isenções)", "usd": 10000.0},
    ],
    "multi_year_goals": [
        {"year": "Ano 1 (Piloto 2028)", "participants": 500, "projects": 100, "pipeline_usd_m": 20, "mobilized_usd_m": "2–5"},
        {"year": "Ano 2", "participants": 800, "projects": 200, "pipeline_usd_m": 75, "mobilized_usd_m": "15"},
        {"year": "Ano 3", "participants": 1500, "projects": 400, "pipeline_usd_m": 250, "mobilized_usd_m": "50"},
    ],
}


def compute_summit_project_score(scores: dict[str, Any]) -> dict[str, Any]:
    """Calcula pontuação ponderada (0-100) e Categoria A/B/C conforme Secção 12 da Carta."""
    total = 0.0
    breakdown: dict[str, float] = {}
    for field, weight in SCORING_CRITERIA_WEIGHTS.items():
        try:
            raw = max(0.0, min(100.0, float(scores.get(field) or 0.0)))
        except (TypeError, ValueError):
            raw = 0.0
        breakdown[field] = round(raw, 2)
        total += raw * weight

    weighted = round(total, 2)
    if weighted >= 75.0:
        cat = "A"
        label_pt = "Categoria A — Pronto para apresentação a investidores"
        label_en = "Category A — Investor-ready pipeline"
        label_fr = "Catégorie A — Prêt pour présentation aux investisseurs"
    elif weighted >= 50.0:
        cat = "B"
        label_pt = "Categoria B — Requer aperfeiçoamento técnico/financeiro"
        label_en = "Category B — Requires technical/financial refinement"
        label_fr = "Catégorie B — Nécessite un affinage technique/financier"
    else:
        cat = "C"
        label_pt = "Categoria C — Fase inicial de desenvolvimento"
        label_en = "Category C — Early-stage project development"
        label_fr = "Catégorie C — Stade initial de développement"

    return {
        **breakdown,
        "weighted_score": weighted,
        "maturity_category": cat,
        "maturity_label_pt": label_pt,
        "maturity_label_en": label_en,
        "maturity_label_fr": label_fr,
    }
