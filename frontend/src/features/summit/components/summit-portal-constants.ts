import type { SummitPermission, SummitRole } from "@/lib/api/summit-api";

export const PILOT_BUDGET_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  venue_logistics: {
    pt: "Local, Audiovisual, Tradução & Segurança",
    en: "Venue, Audiovisual, Translation & Security",
    fr: "Lieu, Audiovisuel, Traduction & Sécurité",
  },
  marketing_comms: {
    pt: "Marketing, Branding, Website & RP",
    en: "Marketing, Branding, Website & PR",
    fr: "Marketing, Branding, Site Web & RP",
  },
  organizing_team: {
    pt: "Equipa de Organização",
    en: "Organizing Committee & Staff",
    fr: "Équipe d'Organisation",
  },
  delegate_hospitality: {
    pt: "Recepção de Delegados, Almoços & Jantar",
    en: "Delegate Hospitality, Lunches & Gala Dinner",
    fr: "Accueil des Délégués, Déjeuners & Dîner",
  },
  platform_tech: {
    pt: "Plataforma, Portal, Dashboard & Data Room",
    en: "Platform, Portal, Dashboard & Data Room",
    fr: "Plateforme, Portail, Tableau de bord & Data Room",
  },
  contingency_10pct: {
    pt: "Reserva para Contingências (10%)",
    en: "Contingency Reserve (10%)",
    fr: "Réserve pour Imprévus (10%)",
  },
  sponsorships: {
    pt: "Patrocínios (2 Platinum, 4 Gold, 8 Silver)",
    en: "Sponsorships (2 Platinum, 4 Gold, 8 Silver)",
    fr: "Sponsorings (2 Platinum, 4 Gold, 8 Silver)",
  },
  tickets: {
    pt: "Bilhetes (300 pagantes × USD 150)",
    en: "Tickets (300 paid × USD 150)",
    fr: "Billets (300 payants × USD 150)",
  },
  exhibitors: {
    pt: "Exposição (20 stands × USD 1.000)",
    en: "Exhibition (20 booths × USD 1,000)",
    fr: "Exposition (20 stands × USD 1 000)",
  },
  submissions: {
    pt: "Submissão de Projectos (100 × USD 100 · c/ isenções)",
    en: "Project Submissions (100 × USD 100 · incl. waivers)",
    fr: "Soumissions de Projets (100 × USD 100 · avec exonérations)",
  },
};

export const PHASES = [
  { id: "1_identification", pt: "1. Identificação", en: "1. Identification", fr: "1. Identification" },
  { id: "2_screening", pt: "2. Triagem", en: "2. Screening", fr: "2. Sélection" },
  { id: "3_technical_eval", pt: "3. Avaliação Técnica", en: "3. Technical Eval", fr: "3. Évaluation Tech." },
  { id: "4_financial_structuring", pt: "4. Estruturação Financeira", en: "4. Financial Struct.", fr: "4. Structuration Fin." },
  { id: "5_investor_prep", pt: "5. Data Room / Prep.", en: "5. Investor Prep", fr: "5. Data Room" },
  { id: "6_investor_pitch", pt: "6. Pitch Investidores", en: "6. Investor Pitch", fr: "6. Pitch Investisseurs" },
  { id: "7_monitoring", pt: "7. Acompanhamento", en: "7. Monitoring", fr: "7. Suivi" },
] as const;

export const ROLE_OPTIONS: Array<{ id: SummitRole; pt: string; en: string; fr: string }> = [
  { id: "executive_director", pt: "Director(a) do Summit (Acesso Total)", en: "Summit Executive Director (Full)", fr: "Directeur du Sommet (Complet)" },
  { id: "delegate_operations", pt: "Gestor de Inscrições & Delegados", en: "Delegate Operations Manager", fr: "Gestionnaire Délégués" },
  { id: "investment_committee", pt: "Comité Técnico & Scoring / Data Rooms", en: "Investment Committee & Scoring", fr: "Comité d'Investissement & Scoring" },
  { id: "partnerships_sponsors", pt: "Parcerias, Patrocínios & Orçamento", en: "Partnerships, Sponsors & Budget", fr: "Partenariats, Sponsors & Budget" },
  { id: "academic_observatory", pt: "Conselho Académico & Observatório", en: "Academic & Observatory Council", fr: "Conseil Académique & Observatoire" },
];

export const ALL_PERM_OPTIONS: Array<{ id: SummitPermission; pt: string; en: string; fr: string }> = [
  { id: "manage_delegates", pt: "Gerir Inscrições & Check-in", en: "Manage Delegates", fr: "Gérer Délégués" },
  { id: "evaluate_projects", pt: "Avaliar Projectos (7 Critérios)", en: "Evaluate Projects (Scoring)", fr: "Évaluer Projets" },
  { id: "manage_datarooms", pt: "Gerir Data Rooms & Pitch", en: "Manage Data Rooms", fr: "Gérer Data Rooms" },
  { id: "manage_sponsors", pt: "Gerir Patrocínios & Stands", en: "Manage Sponsors & Stands", fr: "Gérer Sponsors" },
  { id: "manage_budget", pt: "Controlar Orçamento Piloto", en: "Manage Pilot Budget", fr: "Gérer Budget" },
  { id: "manage_team", pt: "Gerir Equipas & Senhas", en: "Manage Team & Passwords", fr: "Gérer Équipe & Accès" },
  { id: "view_analytics", pt: "Ver Indicadores Gerais", en: "View Analytics", fr: "Voir Statistiques" },
];
