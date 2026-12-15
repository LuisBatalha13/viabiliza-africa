import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import type { SubscriptionPlan } from "@/lib/types/subscription";

function plan(
  code: string,
  name: string,
  description: string,
  order: number,
  tier: "main" | "special",
  prices: { s: number; y: number; rs: number; ry: number },
  extra: Record<string, unknown>,
): SubscriptionPlan {
  return {
    id: `fallback-${code}`,
    code,
    name,
    description,
    price_monthly: String(prices.s / 1000),
    price_yearly: String(prices.y / 1000),
    currency: "AOA",
    max_projects: (extra.max_projects as number | null | undefined) ?? null,
    max_users: (extra.max_users as number | null | undefined) ?? null,
    max_monte_carlo_iterations: (extra.max_monte_carlo_iterations as number) ?? 10000,
    features: {
      plan_tier: tier,
      billing_periods: ["semiannual", "yearly"],
      price_semiannual_aoa: prices.s,
      price_yearly_aoa: prices.y,
      reference_semiannual_aoa: prices.rs,
      reference_yearly_aoa: prices.ry,
      ...extra,
    },
    is_active: true,
    display_order: order,
    plan_tier: tier,
    price_semiannual_aoa: prices.s,
    price_yearly_aoa: prices.y,
    reference_semiannual_aoa: prices.rs,
    reference_yearly_aoa: prices.ry,
    billing_periods: ["semiannual", "yearly"],
    contact_only: Boolean(extra.contact_only),
    popular: Boolean(extra.popular),
    emoji: extra.emoji as string | undefined,
  };
}

/** Fallback alinhado ao catálogo comercial — ciclos Semestral e Anual. */
export const FALLBACK_PLANS: SubscriptionPlan[] = [
  plan(
    "starter",
    "Starter",
    "Para PMEs e consultores individuais",
    1,
    "main",
    { s: 300_000, y: 550_000, rs: 375_000, ry: 687_500 },
    {
      emoji: "🚀",
      scraping: true,
      max_scraping_items_monthly: 50,
      max_projects: 20,
      max_users: 1,
      popular: true,
      support_sla: "Email (48h)",
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: false,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      digital_twin: true,
      sroi: false,
    },
  ),
  plan(
    "business",
    "Business",
    "Para empresas e consultorias de médio porte",
    2,
    "main",
    { s: 550_000, y: 950_000, rs: 600_000, ry: 1_200_000 },
    {
      emoji: "🏢",
      scraping: true,
      max_scraping_items_monthly: 500,
      max_projects: null,
      max_users: 5,
      max_monte_carlo_iterations: 50000,
      support_sla: "Prioritário (24h)",
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: true,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      esg_advanced: true,
      digital_twin: true,
      sroi: true,
      priority_support: true,
    },
  ),
  plan(
    "enterprise",
    "Enterprise",
    "Para grandes empresas, bancos e organizações",
    3,
    "main",
    { s: 650_000, y: 1_250_000, rs: 700_000, ry: 1_400_000 },
    {
      emoji: "👑",
      scraping: true,
      max_projects: null,
      max_users: null,
      max_monte_carlo_iterations: 50000,
      support_sla: "Dedicado (4h)",
      contact_only: true,
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: true,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      esg_advanced: true,
      digital_twin: true,
      sroi: true,
      priority_support: true,
    },
  ),
  plan(
    "academia_institutional",
    "Academia Institucional",
    "Para universidades, faculdades e centros de investigação",
    4,
    "special",
    { s: 650_000, y: 1_250_000, rs: 812_500, ry: 1_562_500 },
    {
      emoji: "🏛️",
      scraping: true,
      max_projects: null,
      max_users: 250,
      max_monte_carlo_iterations: 50000,
      support_sla: "Prioritário",
      contact_only: true,
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: true,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      esg_advanced: true,
      digital_twin: true,
      sroi: true,
    },
  ),
  plan(
    "government",
    "Governo",
    "Para instituições públicas e governamentais",
    5,
    "special",
    { s: 2_000_000, y: 3_000_000, rs: 2_500_000, ry: 3_750_000 },
    {
      emoji: "🏛️",
      scraping: true,
      max_projects: null,
      max_users: null,
      max_monte_carlo_iterations: 50000,
      contact_only: true,
      support_sla: "24/7",
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: true,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      esg_advanced: true,
      digital_twin: true,
      sroi: true,
      priority_support: true,
    },
  ),
  plan(
    "ipo_advisory",
    "IPO & Corporate Valuation (Add-On)",
    "Módulo autónomo para abertura de capital em bolsas africanas (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)",
    6,
    "special",
    { s: 1_500_000, y: 2_600_000, rs: 1_875_000, ry: 3_250_000 },
    {
      emoji: "📈",
      scraping: true,
      max_projects: null,
      max_users: 10,
      max_monte_carlo_iterations: 50000,
      contact_only: false,
      support_sla: "Dedicado (4h)",
      reports_international: true,
      reports_bfa: true,
      reports_bda: true,
      reports_aipex: true,
      bank_api: true,
      monte_carlo: true,
      sensitivity: true,
      esg_basic: true,
      esg_advanced: true,
      digital_twin: true,
      sroi: true,
      priority_support: true,
      ipo_valuation_module: true,
    },
  ),
];

const PLAN_FEATURE_FLAG_KEYS = [
  "reports_international",
  "reports_bfa",
  "reports_bda",
  "reports_aipex",
  "bank_api",
  "scraping",
  "monte_carlo",
  "sensitivity",
  "esg_basic",
  "esg_advanced",
  "digital_twin",
  "sroi",
  "priority_support",
  "contact_only",
  "ipo_valuation_module",
] as const;

export const PLAN_FEATURE_LINES: Record<string, string[]> = {
  starter: [
    "Todos os módulos setoriais",
    "Até 20 projetos activos",
    "Scraping automático (50 itens/mês)",
    "Relatórios BFA, BDA, AIPEX, Internacional",
    "Análise de sensibilidade e cenários",
    "Suporte por email (48h)",
  ],
  business: [
    "Projetos ilimitados",
    "Scraping automático (500 itens/mês)",
    "Todos os relatórios institucionais",
    "Análise ESG integrada",
    "API e integrações (ERP, CRM)",
    "Até 5 utilizadores",
    "Suporte prioritário (24h)",
  ],
  enterprise: [
    "Projetos e scraping ilimitados",
    "Relatórios personalizáveis",
    "Análise ESG avançada",
    "Utilizadores ilimitados",
    "Formação e onboarding",
    "Consultoria incluída",
    "Suporte dedicado (4h)",
  ],
  academia_institutional: [
    "Acesso completo para professores e alunos",
    "Projetos académicos ilimitados",
    "Manual didático (Viabiliza+Academia)",
    "Formação para docentes",
    "Certificação de competências",
  ],
  government: [
    "Todos os módulos setoriais",
    "Relatórios personalizados",
    "Integração com sistemas governamentais",
    "Suporte 24/7",
    "Conformidade com lei angolana",
  ],
  ipo_advisory: [
    "Checklists BODIVA, JSE, NGX, EGX, CSE, BVM, BVC",
    "Histórico 3–5 anos + Valuation 4 métodos (DCF, Múltiplos, NAV, SOTP)",
    "Prospecto IPO (14 Capítulos) & Relatório Valuation (10 Capítulos)",
    "Modelo Excel 9 Abas com fórmulas + Roadshow Deck PPTX",
    "Due Diligence 5 Frentes, ESG, Governação & Data Room",
  ],
};

const CATALOG_PRICE_KEYS = [
  "price_semiannual_aoa",
  "price_yearly_aoa",
  "reference_semiannual_aoa",
  "reference_yearly_aoa",
] as const;

/** Preenche preços em falta quando a API devolve planos desactualizados da BD. */
export function mergePlanWithFallback(plan: SubscriptionPlan): SubscriptionPlan {
  const fb = FALLBACK_PLANS.find((p) => p.code === plan.code);
  if (!fb) return plan;

  const merged: SubscriptionPlan = {
    ...fb,
    ...plan,
    features: { ...fb.features, ...plan.features },
  };

  for (const key of CATALOG_PRICE_KEYS) {
    if (merged[key] == null && fb[key] != null) merged[key] = fb[key];
    const featKey = key as keyof SubscriptionPlan["features"];
    if (merged.features[featKey] == null && fb.features?.[featKey] != null) {
      merged.features = { ...merged.features, [featKey]: fb.features[featKey] };
    }
  }

  for (const key of PLAN_FEATURE_FLAG_KEYS) {
    if (merged.features[key] == null && fb.features?.[key] != null) {
      merged.features = { ...merged.features, [key]: fb.features[key] };
    }
  }
  if (merged.contact_only == null && fb.contact_only != null) {
    merged.contact_only = fb.contact_only;
  }

  return merged;
}

export const PLAN_FEATURE_LINES_BY_LOCALE: Record<
  AppLocale,
  Record<string, string[]>
> = {
  pt: PLAN_FEATURE_LINES,
  en: {
    starter: [
      "All sector modules",
      "Up to 20 active projects",
      "Automated scraping (50 items/mo)",
      "BFA, BDA, AIPEX & International reports",
      "Sensitivity and scenario analysis",
      "Email support (48h)",
    ],
    business: [
      "Unlimited projects",
      "Automated scraping (500 items/mo)",
      "All institutional bankable reports",
      "Integrated ESG analysis",
      "API & integrations (ERP, CRM)",
      "Up to 5 users",
      "Priority support (24h)",
    ],
    enterprise: [
      "Unlimited projects and scraping",
      "Customizable reports",
      "Advanced ESG & impact analysis",
      "Unlimited users",
      "Team training and onboarding",
      "Included advisory hours",
      "Dedicated support (4h)",
    ],
    academia_institutional: [
      "Full access for faculty and students",
      "Unlimited academic projects",
      "Didactic manual (Viabiliza+Academia)",
      "Faculty training sessions",
      "Competency certification",
    ],
    government: [
      "All sector modules",
      "Custom institutional reports",
      "Government system integration",
      "24/7 dedicated support",
      "Public compliance & audit trail",
    ],
    ipo_advisory: [
      "Checklists for BODIVA, JSE, NGX, EGX, CSE, BVM, BVC",
      "3–5 yr history + 4 valuation methods (DCF, Multiples, NAV, SOTP)",
      "IPO Prospectus (14 Chapters) & Valuation Report (10 Chapters)",
      "9-Sheet Excel model with formulas + Roadshow Deck PPTX",
      "5-Front Due Diligence, ESG, Governance & Data Room",
    ],
  },
  fr: {
    starter: [
      "Tous les modules sectoriels",
      "Jusqu'à 20 projets actifs",
      "Scraping automatisé (50 articles/mois)",
      "Rapports BFA, BDA, AIPEX & Internationaux",
      "Analyse de sensibilité et scénarios",
      "Support par e-mail (48h)",
    ],
    business: [
      "Projets illimités",
      "Scraping automatisé (500 articles/mois)",
      "Tous les rapports bancables",
      "Analyse ESG intégrée",
      "API et intégrations (ERP, CRM)",
      "Jusqu'à 5 utilisateurs",
      "Support prioritaire (24h)",
    ],
    enterprise: [
      "Projets et scraping illimités",
      "Rapports personnalisables",
      "Analyse ESG avancée",
      "Utilisateurs illimités",
      "Formation et intégration d'équipe",
      "Accompagnement conseil inclus",
      "Support dédié (4h)",
    ],
    academia_institutional: [
      "Accès complet enseignants et étudiants",
      "Projets académiques illimités",
      "Manuel didactique (Viabiliza+Academia)",
      "Formation pour enseignants",
      "Certification des compétences",
    ],
    government: [
      "Tous les modules sectoriels",
      "Rapports institutionnels sur mesure",
      "Intégration aux systèmes publics",
      "Support 24/7 dédié",
      "Conformité réglementaire & piste d'audit",
    ],
    ipo_advisory: [
      "Listes BODIVA, JSE, NGX, EGX, CSE, BVM, BVC",
      "Historique 3–5 ans + Évaluation 4 méthodes (DCF, Multiples, ANR, SOTP)",
      "Prospectus IPO (14 Chapitres) & Rapport d'Évaluation (10 Chapitres)",
      "Modèle Excel 9 onglets avec formules + Pitch Deck PPTX",
      "Due Diligence 5 volets, ESG, Gouvernance & Data Room",
    ],
  },
};

export function getPlanFeatureLines(code: string, locale: AppLocale): string[] {
  return PLAN_FEATURE_LINES_BY_LOCALE[locale]?.[code] ?? PLAN_FEATURE_LINES[code] ?? [];
}

export function getPlanDescription(plan: SubscriptionPlan, locale: AppLocale): string {
  switch (plan.code) {
    case "starter":
      return tri(locale, "Para PMEs e consultores individuais", "For SMEs and independent consultants", "Pour PME et consultants indépendants");
    case "business":
      return tri(locale, "Para empresas e consultorias de médio porte", "For mid-sized companies and advisory firms", "Pour moyennes entreprises et cabinets");
    case "enterprise":
      return tri(locale, "Para grandes empresas, bancos e organizações", "For large corporates, banks and institutions", "Pour grands groupes, banques et institutions");
    case "academia_institutional":
      return tri(locale, "Para universidades, faculdades e centros de investigação", "For universities, faculties and research centers", "Pour universités et centres de recherche");
    case "government":
      return tri(locale, "Para instituições públicas e governamentais", "For ministries and public institutions", "Pour institutions publiques et ministères");
    case "ipo_advisory":
      return tri(
        locale,
        "Módulo autónomo para abertura de capital em bolsas africanas (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)",
        "Standalone IPO & corporate valuation module for African exchanges (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)",
        "Module autonome d'introduction en bourse et évaluation pour les places africaines (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)",
      );
    case "markets_investor":
      return tri(
        locale,
        "Terminal ViabilizA+ Markets para investidores individuais: BODIVA + 9 bolsas SADC, múltiplos e curva OT-NR.",
        "ViabilizA+ Markets Terminal for individual investors: BODIVA + 9 SADC exchanges, multiples & sovereign yield curve.",
        "Terminal ViabilizA+ Markets pour investisseurs individuels : BODIVA + 9 bourses SADC, multiples et courbe souveraine.",
      );
    case "markets_institutional":
      return tri(
        locale,
        "Terminal Institucional completo para bancos, corretoras e fundos: simulador AEO, CSV BODIVA, PDF e API.",
        "Full Institutional Terminal for banks, brokers & funds: AEO policy simulator, BODIVA ingest, PDF & API.",
        "Terminal Institutionnel complet pour banques, courtiers et fonds : simulateur AEO, import BODIVA, PDF & API.",
      );
    default:
      return plan.description ?? "";
  }
}

const PLAN_NAME_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  free: { pt: "Gratuito", en: "Free", fr: "Gratuit" },
  starter: { pt: "Starter", en: "Starter", fr: "Starter" },
  business: { pt: "Business", en: "Business", fr: "Business" },
  enterprise: { pt: "Enterprise", en: "Enterprise", fr: "Enterprise" },
  academia_institutional: {
    pt: "Academia Institucional",
    en: "Institutional Academia",
    fr: "Académie Institutionnelle",
  },
  government: { pt: "Governo", en: "Government", fr: "Gouvernement" },
  ipo_advisory: {
    pt: "IPO & Corporate Valuation (Add-On)",
    en: "IPO & Corporate Valuation (Add-On)",
    fr: "IPO & Évaluation d'Entreprise (Add-On)",
  },
  markets_investor: {
    pt: "ViabilizA+ Markets Investidor",
    en: "ViabilizA+ Markets Investor",
    fr: "ViabilizA+ Markets Investisseur",
  },
  markets_institutional: {
    pt: "ViabilizA+ Markets Institucional",
    en: "ViabilizA+ Markets Institutional",
    fr: "ViabilizA+ Markets Institutionnel",
  },
};

export function getPlanDisplayName(
  plan: { code?: string | null; name?: string | null } | null | undefined,
  locale: AppLocale,
  fallbackFree?: string,
): string {
  const code = (plan?.code ?? "").trim().toLowerCase();
  if (code && PLAN_NAME_LABELS[code]) {
    const entry = PLAN_NAME_LABELS[code];
    return tri(locale, entry.pt, entry.en, entry.fr);
  }
  const raw = (plan?.name ?? "").trim();
  if (raw.toLowerCase() === "gratuito") {
    return tri(locale, "Gratuito", "Free", "Gratuit");
  }
  return raw || fallbackFree || tri(locale, "Gratuito", "Free", "Gratuit");
}

const PLAN_RECOMMENDATION_FALLBACKS: Record<
  string,
  {
    headline: { pt: string; en: string; fr: string };
    reason: { pt: string; en: string; fr: string };
    upgrade: { pt: string; en: string; fr: string };
  }
> = {
  starter: {
    headline: {
      pt: "Ideal para começar com rigor bancário",
      en: "Ideal to start with bank-grade rigour",
      fr: "Idéal pour démarrer avec une rigueur bancaire",
    },
    reason: {
      pt: "Se gere até 20 estudos e precisa de scraping moderado, o Starter equilibra custo e credibilidade perante investidores.",
      en: "If you run up to 20 studies and need moderate scraping, Starter balances cost and credibility with investors.",
      fr: "Si vous gérez jusqu'à 20 études avec un scraping modéré, Starter équilibre coût et crédibilité auprès des investisseurs.",
    },
    upgrade: {
      pt: "Precisa de equipa ou API bancária? Considere o Business.",
      en: "Need a team or bank API? Consider Business.",
      fr: "Besoin d'une équipe ou d'une API bancaire ? Optez pour Business.",
    },
  },
  business: {
    headline: {
      pt: "O sweet spot para consultoras em crescimento",
      en: "The sweet spot for growing consultancies",
      fr: "Le choix optimal pour les cabinets en croissance",
    },
    reason: {
      pt: "Projetos ilimitados, 500 itens de scraping/mês e integrações ERP reduzem o tempo até ao relatório aprovado pelo banco.",
      en: "Unlimited projects, 500 scraping items/month and ERP integrations shorten time to bank-ready reports.",
      fr: "Projets illimités, 500 articles de scraping/mois et intégrations ERP accélèrent la validation bancaire des rapports.",
    },
    upgrade: {
      pt: "Operação multi-sede ou banca? O Enterprise desbloqueia onboarding dedicado.",
      en: "Multi-site or banking ops? Enterprise unlocks dedicated onboarding.",
      fr: "Opérations multi-sites ou bancaires ? Enterprise inclut un accompagnement dédié.",
    },
  },
  enterprise: {
    headline: {
      pt: "Escala institucional com suporte dedicado",
      en: "Institutional scale with dedicated support",
      fr: "Échelle institutionnelle avec support dédié",
    },
    reason: {
      pt: "Para bancos, holdings e grandes consultoras que exigem utilizadores ilimitados, consultoria incluída e SLA de 4 horas.",
      en: "For banks, holdings and large firms needing unlimited users, included consulting and a 4-hour SLA.",
      fr: "Pour banques, holdings et grands groupes exigeant utilisateurs illimités, conseil inclus et SLA de 4 heures.",
    },
    upgrade: {
      pt: "Campanha activa: aproveite 20% sobre o preço de referência.",
      en: "Active campaign: enjoy 20% off the reference price.",
      fr: "Campagne en cours : profitez de 20 % de remise sur le tarif de référence.",
    },
  },
  academia_institutional: {
    headline: {
      pt: "Formação e investigação com licença institucional",
      en: "Teaching and research with an institutional licence",
      fr: "Enseignement et recherche sous licence institutionnelle",
    },
    reason: {
      pt: "Licenciamento para docentes e alunos, manual académico e certificação de competências em viabilidade.",
      en: "Licence for faculty and students, academic manual and feasibility skills certification.",
      fr: "Licence enseignants et étudiants, manuel académique et certification des compétences en faisabilité.",
    },
    upgrade: {
      pt: "Combine com parceria MOU para condições de volume.",
      en: "Combine with an MOU partnership for volume terms.",
      fr: "Associez à un partenariat MOU pour des conditions de volume.",
    },
  },
  government: {
    headline: {
      pt: "Conformidade e integração para o sector público",
      en: "Compliance and integration for the public sector",
      fr: "Conformité et intégration pour le secteur public",
    },
    reason: {
      pt: "Relatórios personalizados, integração com sistemas governamentais e suporte 24/7 para programas de investimento público.",
      en: "Custom reports, government system integration and 24/7 support for public investment programmes.",
      fr: "Rapports sur mesure, intégration aux systèmes publics et support 24/7 pour les programmes d'investissement.",
    },
    upgrade: {
      pt: "Contacte comercial para proposta formal e SLA contratual.",
      en: "Contact sales for a formal proposal and contractual SLA.",
      fr: "Contactez notre équipe commerciale pour une offre formelle et un SLA contractuel.",
    },
  },
  ipo_advisory: {
    headline: {
      pt: "Preparação completa para IPO em bolsas africanas",
      en: "End-to-end IPO readiness for African exchanges",
      fr: "Préparation complète aux introductions en bourse africaines",
    },
    reason: {
      pt: "Modelo 9 abas Excel, Prospecto IPO 14 capítulos, Valuation 4 métodos (DCF, Múltiplos, NAV, SOTP), Due Diligence 5 frentes e Checklist BODIVA/JSE/NGX/BVM/BVC/CSE/EGX.",
      en: "9-tab Excel model, 14-chapter IPO Prospectus, 4-method Valuation (DCF, Multiples, NAV, SOTP), 5-stream Due Diligence and Pan-African exchange readiness checklists.",
      fr: "Modèle Excel 9 onglets, Prospectus IPO 14 chapitres, Évaluation 4 méthodes (DCF, Multiples, ANR, SOTP), Due Diligence 5 volets et listes bourses panafricaines.",
    },
    upgrade: {
      pt: "Inclui todos os entregáveis Big Four para apresentação a bancos de investimento e reguladores.",
      en: "Includes full Big Four ECM deliverables for investment banks and capital markets regulators.",
      fr: "Inclut tous les livrables ECM pour les banques d'investissement et les régulateurs boursiers.",
    },
  },
};

export function getPlanRecommendation(
  plan: SubscriptionPlan,
  locale: AppLocale,
): { headline?: string; reason?: string; upgrade?: string } {
  const rec = plan.recommendation;
  const fb = PLAN_RECOMMENDATION_FALLBACKS[plan.code];
  const pick = (
    apiPt: string | undefined,
    apiEn: string | undefined,
    apiFr: string | undefined,
    mapVal: { pt: string; en: string; fr: string } | undefined,
  ): string | undefined => {
    if (locale === "fr") return apiFr || mapVal?.fr || apiEn || apiPt;
    if (locale === "en") return apiEn || mapVal?.en || apiPt;
    return apiPt || mapVal?.pt;
  };
  return {
    headline: pick(rec?.headline_pt, rec?.headline_en, rec?.headline_fr, fb?.headline),
    reason: pick(rec?.reason_pt, rec?.reason_en, rec?.reason_fr, fb?.reason),
    upgrade: pick(rec?.upgrade_pt, rec?.upgrade_en, rec?.upgrade_fr, fb?.upgrade),
  };
}

export const COMPARISON_ROWS = [
  { label: "Projetos activos", starter: "20", business: "Ilimitado", enterprise: "Ilimitado", academia: "Ilimitado", governo: "Ilimitado" },
  { label: "Scraping automático", starter: "50/mês", business: "500/mês", enterprise: "Ilimitado", academia: "Ilimitado", governo: "Ilimitado" },
  { label: "Relatório BFA", starter: "✓", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
  { label: "Relatório BDA", starter: "✓", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
  { label: "Análise ESG", starter: "Básica", business: "Avançada", enterprise: "Avançada", academia: "Avançada", governo: "Avançada" },
  { label: "API e integrações", starter: "—", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
  { label: "Utilizadores", starter: "1", business: "5", enterprise: "Ilimitado", academia: "250", governo: "Ilimitado" },
  { label: "Suporte", starter: "Email (48h)", business: "24h", enterprise: "4h", academia: "Prioritário", governo: "24/7" },
];

export function getComparisonRows(locale: AppLocale) {
  const unlim = tri(locale, "Ilimitado", "Unlimited", "Illimité");
  const adv = tri(locale, "Avançada", "Advanced", "Avancée");
  const pm = tri(locale, "/mês", "/mo", "/mois");
  return [
    { label: tri(locale, "Projetos activos", "Active projects", "Projets actifs"), starter: "20", business: unlim, enterprise: unlim, academia: unlim, governo: unlim },
    { label: tri(locale, "Scraping automático", "Automated scraping", "Scraping automatisé"), starter: `50${pm}`, business: `500${pm}`, enterprise: unlim, academia: unlim, governo: unlim },
    { label: tri(locale, "Relatório BFA", "BFA Report", "Rapport BFA"), starter: "✓", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
    { label: tri(locale, "Relatório BDA", "BDA Report", "Rapport BDA"), starter: "✓", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
    { label: tri(locale, "Análise ESG", "ESG Analysis", "Analyse ESG"), starter: tri(locale, "Básica", "Basic", "De base"), business: adv, enterprise: adv, academia: adv, governo: adv },
    { label: tri(locale, "API e integrações", "API & integrations", "API et intégrations"), starter: "—", business: "✓", enterprise: "✓", academia: "✓", governo: "✓" },
    { label: tri(locale, "Utilizadores", "Users", "Utilisateurs"), starter: "1", business: "5", enterprise: unlim, academia: "250", governo: unlim },
    { label: tri(locale, "Suporte", "Support", "Support"), starter: tri(locale, "Email (48h)", "Email (48h)", "E-mail (48h)"), business: "24h", enterprise: "4h", academia: tri(locale, "Prioritário", "Priority", "Prioritaire"), governo: "24/7" },
  ];
}
