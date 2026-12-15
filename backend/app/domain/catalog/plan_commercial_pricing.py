"""Preços comerciais AOA — semestral e anual (fonte única)."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

BillingPeriod = Literal["semiannual", "yearly"]
MarketsBillingCycle = Literal[
    "pass_24h",
    "pass_48h",
    "pass_72h",
    "pass_7d",
    "monthly",
    "semiannual",
    "yearly",
]

PROMOTION_DISCOUNT_PCT = 20

# Planos comercializados na página /planos (free mantém-se só para contas implícitas)
PUBLIC_PLAN_CODES = (
    "starter",
    "business",
    "enterprise",
    "ipo_advisory",
    "academia_institutional",
    "government",
)

# Planos independentes do terminal ViabilizA+ Markets (/markets)
MARKETS_PLAN_CODES = (
    "markets_investor",
    "markets_institutional",
)

MARKETS_CYCLES: tuple[MarketsBillingCycle, ...] = (
    "pass_24h",
    "pass_48h",
    "pass_72h",
    "pass_7d",
    "monthly",
    "semiannual",
    "yearly",
)

# Planos self-service (inclui terminais Markets mensais & passes 24h..7d)
ONLINE_CHECKOUT_PLAN_CODES = frozenset(
    {"starter", "business", "ipo_advisory", "markets_investor", "markets_institutional"}
)

BILLING_PERIOD_DAYS: dict[BillingPeriod, int] = {
    "semiannual": 180,
    "yearly": 365,
}

ALL_CYCLE_DAYS: dict[str, int] = {
    "pass_24h": 1,
    "pass_48h": 2,
    "pass_72h": 3,
    "pass_7d": 7,
    "monthly": 30,
    "semiannual": 180,
    "yearly": 365,
}


def cycles_for_plan(plan_code: str) -> tuple[str, ...]:
    if plan_code.strip().lower() in MARKETS_PLAN_CODES:
        return MARKETS_CYCLES
    return ("semiannual", "yearly")

# fixed_aoa = preço actual; reference_aoa = preço anterior (base da campanha −20%)
PLAN_AOA_PRICING: dict[str, dict[str, dict[str, int]]] = {
    "starter": {
        "semiannual": {"fixed": 300_000, "reference": 375_000},
        "yearly": {"fixed": 550_000, "reference": 687_500},
    },
    "business": {
        "semiannual": {"fixed": 550_000, "reference": 600_000},
        "yearly": {"fixed": 950_000, "reference": 1_200_000},
    },
    "enterprise": {
        "semiannual": {"fixed": 650_000, "reference": 700_000},
        "yearly": {"fixed": 1_250_000, "reference": 1_400_000},
    },
    "ipo_advisory": {
        "semiannual": {"fixed": 1_500_000, "reference": 1_875_000},
        "yearly": {"fixed": 2_600_000, "reference": 3_250_000},
    },
    "academia_institutional": {
        "semiannual": {"fixed": 650_000, "reference": 812_500},
        "yearly": {"fixed": 1_250_000, "reference": 1_562_500},
    },
    "government": {
        "semiannual": {"fixed": 2_000_000, "reference": 2_500_000},
        "yearly": {"fixed": 3_000_000, "reference": 3_750_000},
    },
    # ── Planos Independentes ViabilizA+ Markets (Mensalidade + Passes 24h/48h/72h/7d) ──
    "markets_investor": {
        "pass_24h": {"fixed": 5_000, "reference": 6_250},
        "pass_48h": {"fixed": 8_000, "reference": 10_000},
        "pass_72h": {"fixed": 11_000, "reference": 13_750},
        "pass_7d": {"fixed": 18_000, "reference": 22_500},
        "monthly": {"fixed": 35_000, "reference": 43_750},
        "semiannual": {"fixed": 180_000, "reference": 225_000},
        "yearly": {"fixed": 320_000, "reference": 400_000},
    },
    "markets_institutional": {
        "pass_24h": {"fixed": 65_000, "reference": 81_250},
        "pass_48h": {"fixed": 105_000, "reference": 131_250},
        "pass_72h": {"fixed": 140_000, "reference": 175_000},
        "pass_7d": {"fixed": 220_000, "reference": 275_000},
        "monthly": {"fixed": 350_000, "reference": 437_500},
        "semiannual": {"fixed": 1_850_000, "reference": 2_312_500},
        "yearly": {"fixed": 3_300_000, "reference": 4_125_000},
    },
}

PLAN_RECOMMENDATION: dict[str, dict[str, str]] = {
    "starter": {
        "headline_pt": "Ideal para começar com rigor bancário",
        "headline_en": "Ideal to start with bank-grade rigour",
        "headline_fr": "Idéal pour démarrer avec une rigueur bancaire",
        "reason_pt": (
            "Se gere até 20 estudos e precisa de scraping moderado, o Starter "
            "equilibra custo e credibilidade perante investidores."
        ),
        "reason_en": (
            "If you run up to 20 studies and need moderate scraping, Starter "
            "balances cost and credibility with investors."
        ),
        "reason_fr": (
            "Si vous gérez jusqu'à 20 études avec un scraping modéré, Starter "
            "équilibre coût et crédibilité auprès des investisseurs."
        ),
        "upgrade_pt": "Precisa de equipa ou API bancária? Considere o Business.",
        "upgrade_en": "Need a team or bank API? Consider Business.",
        "upgrade_fr": "Besoin d'une équipe ou d'une API bancaire ? Optez pour Business.",
    },
    "business": {
        "headline_pt": "O sweet spot para consultoras em crescimento",
        "headline_en": "The sweet spot for growing consultancies",
        "headline_fr": "Le choix optimal pour les cabinets en croissance",
        "reason_pt": (
            "Projetos ilimitados, 500 itens de scraping/mês e integrações ERP "
            "reduzem o tempo até ao relatório aprovado pelo banco."
        ),
        "reason_en": (
            "Unlimited projects, 500 scraping items/month and ERP integrations "
            "shorten time to bank-ready reports."
        ),
        "reason_fr": (
            "Projets illimités, 500 articles de scraping/mois et intégrations ERP "
            "accélèrent la validation bancaire des rapports."
        ),
        "upgrade_pt": "Operação multi-sede ou banca? O Enterprise desbloqueia onboarding dedicado.",
        "upgrade_en": "Multi-site or banking ops? Enterprise unlocks dedicated onboarding.",
        "upgrade_fr": "Opérations multi-sites ou bancaires ? Enterprise inclut un accompagnement dédié.",
    },
    "enterprise": {
        "headline_pt": "Escala institucional com suporte dedicado",
        "headline_en": "Institutional scale with dedicated support",
        "headline_fr": "Échelle institutionnelle avec support dédié",
        "reason_pt": (
            "Para bancos, holdings e grandes consultoras que exigem utilizadores "
            "ilimitados, consultoria incluída e SLA de 4 horas."
        ),
        "reason_en": (
            "For banks, holdings and large firms needing unlimited users, "
            "included consulting and a 4-hour SLA."
        ),
        "reason_fr": (
            "Pour banques, holdings et grands groupes exigeant utilisateurs illimités, "
            "conseil inclus et SLA de 4 heures."
        ),
        "upgrade_pt": "Campanha activa: aproveite 20% sobre o preço de referência.",
        "upgrade_en": "Active campaign: enjoy 20% off the reference price.",
        "upgrade_fr": "Campagne en cours : profitez de 20 % de remise sur le tarif de référence.",
    },
    "academia_institutional": {
        "headline_pt": "Formação e investigação com licença institucional",
        "headline_en": "Teaching and research with an institutional licence",
        "headline_fr": "Enseignement et recherche sous licence institutionnelle",
        "reason_pt": (
            "Licenciamento para docentes e alunos, manual académico e certificação "
            "de competências em viabilidade."
        ),
        "reason_en": (
            "Licence for faculty and students, academic manual and "
            "feasibility skills certification."
        ),
        "reason_fr": (
            "Licence enseignants et étudiants, manuel académique et "
            "certification des compétences en faisabilité."
        ),
        "upgrade_pt": "Combine com parceria MOU para condições de volume.",
        "upgrade_en": "Combine with an MOU partnership for volume terms.",
        "upgrade_fr": "Associez à un partenariat MOU pour des conditions de volume.",
    },
    "government": {
        "headline_pt": "Conformidade e integração para o sector público",
        "headline_en": "Compliance and integration for the public sector",
        "headline_fr": "Conformité et intégration pour le secteur public",
        "reason_pt": (
            "Relatórios personalizados, integração com sistemas governamentais "
            "e suporte 24/7 para programas de investimento público."
        ),
        "reason_en": (
            "Custom reports, government system integration and 24/7 support "
            "for public investment programmes."
        ),
        "reason_fr": (
            "Rapports sur mesure, intégration aux systèmes publics et support 24/7 "
            "pour les programmes d'investissement."
        ),
        "upgrade_pt": "Contacte comercial para proposta formal e SLA contratual.",
        "upgrade_en": "Contact sales for a formal proposal and contractual SLA.",
        "upgrade_fr": "Contactez notre équipe commerciale pour une offre formelle et un SLA contractuel.",
    },
    "ipo_advisory": {
        "headline_pt": "Preparação completa para IPO em bolsas africanas",
        "headline_en": "End-to-end IPO readiness for African exchanges",
        "headline_fr": "Préparation complète aux introductions en bourse africaines",
        "reason_pt": (
            "Modelo 9 abas Excel, Prospecto IPO 14 capítulos, Valuation 4 métodos (DCF, Múltiplos, NAV, SOTP), "
            "Due Diligence 5 frentes e Checklist BODIVA/JSE/NGX/BVM/BVC/CSE/EGX."
        ),
        "reason_en": (
            "9-tab Excel model, 14-chapter IPO Prospectus, 4-method Valuation (DCF, Multiples, NAV, SOTP), "
            "5-stream Due Diligence and Pan-African exchange readiness checklists."
        ),
        "reason_fr": (
            "Modèle Excel 9 onglets, Prospectus IPO 14 chapitres, Évaluation 4 méthodes (DCF, Multiples, ANR, SOTP), "
            "Due Diligence 5 volets et listes bourses panafricaines."
        ),
        "upgrade_pt": "Inclui todos os entregáveis Big Four para apresentação a bancos de investimento e reguladores.",
        "upgrade_en": "Includes full Big Four ECM deliverables for investment banks and capital markets regulators.",
        "upgrade_fr": "Inclut tous les livrables ECM pour les banques d'investissement et les régulateurs boursiers.",
    },
    "markets_investor": {
        "headline_pt": "Terminal independente para investidores em BODIVA & SADC",
        "headline_en": "Standalone terminal for BODIVA & SADC investors",
        "headline_fr": "Terminal indépendant pour investisseurs BODIVA & SADC",
        "reason_pt": (
            "Acesso às 7 cotadas BODIVA + 10 bolsas africanas, curva de dívida pública OT-NR/OT-ME, "
            "múltiplos comparáveis e cotações convertidas em AOA, USD, ZAR ou EUR."
        ),
        "reason_en": (
            "Access all 7 BODIVA equities + 10 African exchanges, OT-NR/OT-ME sovereign yield curve, "
            "comparable multiples, and live AOA/USD/ZAR/EUR conversion."
        ),
        "reason_fr": (
            "Accès aux 7 actions BODIVA + 10 bourses africaines, courbe souveraine OT-NR/OT-ME, "
            "multiples comparables et conversion AOA/USD/ZAR/EUR."
        ),
        "upgrade_pt": "Disponível com passe rápido (24h–7d) ou mensalidade recorrente.",
        "upgrade_en": "Available with short passes (24h–7d) or monthly subscription.",
        "upgrade_fr": "Disponible en pass court (24h–7j) ou abonnement mensuel.",
    },
    "markets_institutional": {
        "headline_pt": "Inteligência de capitais para bancos, corretoras e fundos",
        "headline_en": "Capital markets intelligence for banks, brokers & funds",
        "headline_fr": "Intelligence des marchés pour banques, courtiers et fonds",
        "reason_pt": (
            "Até 10 utilizadores, Observatório Económico (AEO), simulador de política fiscal/BNA, "
            "importação de boletins BODIVA (.csv/.xlsx) e relatórios PDF institucionais."
        ),
        "reason_en": (
            "Up to 10 seats, Africa Economic Observatory (AEO), fiscal/monetary policy simulator, "
            "BODIVA bulletin ingestion and institutional PDF outlooks."
        ),
        "reason_fr": (
            "Jusqu'à 10 utilisateurs, Observatoire Économique (AEO), simulateur fiscal/monétaire, "
            "importation de bulletins BODIVA et rapports PDF institutionnels."
        ),
        "upgrade_pt": "Para modelação de IPO e estudos completos de viabilidade, associe ao Enterprise ou IPO Advisory.",
        "upgrade_en": "Pair with Enterprise or IPO Advisory for full IPO modelling and feasibility studies.",
        "upgrade_fr": "Associez à Enterprise ou IPO Advisory pour la modélisation IPO et les études complètes.",
    },
}


def aoa_to_usd_display(aoa: int) -> Decimal:
    """Taxa de referência UI (1 USD = 1 000 AOA)."""
    return (Decimal(aoa) / Decimal("1000")).quantize(Decimal("0.01"))


def fixed_aoa(plan_code: str, period: str) -> int:
    return PLAN_AOA_PRICING[plan_code][period]["fixed"]


def reference_aoa(plan_code: str, period: str) -> int:
    return PLAN_AOA_PRICING[plan_code][period]["reference"]


def promotional_aoa(plan_code: str, period: str) -> int:
    ref = reference_aoa(plan_code, period)
    return int((Decimal(ref) * (Decimal("100") - Decimal(PROMOTION_DISCOUNT_PCT)) / Decimal("100")).quantize(Decimal("1")))
