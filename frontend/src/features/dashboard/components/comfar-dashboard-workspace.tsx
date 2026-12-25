"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  Briefcase,
  CalendarBlank,
  CheckCircle,
  CheckSquare,
  Clock,
  CurrencyCircleDollar,
  Flame,
  FolderOpen,
  Palette,
  Play,
  Plus,
  Square,
  Target,
  UsersThree,
  WhatsappLogo,
} from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { localizeProjectSector } from "@/lib/i18n/project-labels";
import { THEME_OPTIONS, useTheme } from "@/components/providers/theme-provider";
import {
  WHATSAPP_COMMERCIAL_PHONE,
  WHATSAPP_COMMERCIAL_URL,
  WHATSAPP_GROUP_INVITE_URL,
} from "@/lib/constants/community-links";
import { EditorialBentoAnalytics } from "@/features/dashboard/components/editorial-bento-analytics";
import type { DashboardAlert, DashboardMetrics } from "@/features/dashboard/lib/dashboard-analytics";
import type { User } from "@/lib/types/auth";
import type { Project } from "@/lib/types/project";
import type { MySubscriptionResponse } from "@/lib/types/subscription";
import { cn } from "@/lib/utils/cn";

interface ComfarDashboardWorkspaceProps {
  user: User | null;
  projectsTotal: number;
  metrics: DashboardMetrics;
  recentProjects: Project[];
  subscription: MySubscriptionResponse | null;
  planName: string;
  alerts: DashboardAlert[];
  canCreate: boolean;
  isAdmin: boolean;
  onLogout?: () => void | Promise<void>;
}

function getStudyProgress(project: Project): {
  step: number;
  total: number;
  bucket: "bankReady" | "analyzed" | "budgeted" | "draft";
  labelPt: string;
  labelEn: string;
  labelFr: string;
} {
  const opening = parseFloat(project.investment_amount || "0") || 0;
  const spent = parseFloat(project.spent_total || "0") || 0;
  const hasCosts = spent > 0 || Boolean(project.has_approved_budget);
  const isAnalyzed =
    project.status === "analyzed" ||
    project.status === "submitted" ||
    project.status === "approved" ||
    project.status === "completed";
  const isSubmitted =
    project.status === "submitted" || project.status === "approved" || project.status === "completed";

  if (isSubmitted) {
    return {
      step: 4,
      total: 4,
      bucket: "bankReady",
      labelPt: "Pronto p/ Banco",
      labelEn: "Bank Ready",
      labelFr: "Prêt p/ Banque",
    };
  }
  if (isAnalyzed) {
    return {
      step: 3,
      total: 4,
      bucket: "analyzed",
      labelPt: "Analisado",
      labelEn: "Analyzed",
      labelFr: "Analysé",
    };
  }
  if (hasCosts) {
    return {
      step: 2,
      total: 4,
      bucket: "budgeted",
      labelPt: "Com Orçamento",
      labelEn: "Budgeted",
      labelFr: "Budgété",
    };
  }
  if (project.name && project.sector && opening > 0) {
    return {
      step: 1,
      total: 4,
      bucket: "draft",
      labelPt: "Perfil Criado",
      labelEn: "Profile Ready",
      labelFr: "Profil Prêt",
    };
  }
  return {
    step: 1,
    total: 4,
    bucket: "draft",
    labelPt: "Rascunho",
    labelEn: "Draft",
    labelFr: "Brouillon",
  };
}

export function ComfarDashboardWorkspace({
  user,
  projectsTotal,
  metrics,
  recentProjects,
  subscription,
  planName,
  alerts,
  canCreate,
  isAdmin,
}: ComfarDashboardWorkspaceProps) {
  const { locale, intlLocale, currency, formatMoney } = useI18n();
  const { theme, setTheme } = useTheme();
  const isOffice = user?.role === "financial" || isAdmin;

  const firstName =
    (user?.full_name || "").trim().split(/\s+/)[0] ||
    tri(locale, "Economista", "Analyst", "Analyste");

  const formattedInvestment = new Intl.NumberFormat(intlLocale, {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(metrics.totalInvestment || 0);

  const todayFormatted = useMemo(() => {
    const now = new Date();
    const dateStr = now.toLocaleDateString(intlLocale, {
      day: "2-digit",
      month: "long",
      year: "numeric",
    });
    const weekday = now.toLocaleDateString(intlLocale, { weekday: "long" });
    return { dateStr: dateStr.toUpperCase(), weekday: weekday.toUpperCase() };
  }, [intlLocale]);

  const studyStats = useMemo(() => {
    const buckets = {
      bankReady: [] as Project[],
      analyzed: [] as Project[],
      budgeted: [] as Project[],
      draft: [] as Project[],
    };
    let stepSum = 0;
    for (const p of recentProjects) {
      const prog = getStudyProgress(p);
      buckets[prog.bucket].push(p);
      stepSum += prog.step;
    }
    const maxSteps = Math.max(1, recentProjects.length * 4);
    const completionPct =
      recentProjects.length > 0 ? Math.round((stepSum / maxSteps) * 100) : 0;
    return {
      buckets,
      counts: {
        bankReady: buckets.bankReady.length,
        analyzed: buckets.analyzed.length,
        budgeted: buckets.budgeted.length,
        draft: buckets.draft.length,
      },
      completionPct,
    };
  }, [recentProjects]);

  const maxProjects = subscription?.plan?.max_projects ?? 0;
  const quotaPct =
    maxProjects > 0 ? Math.min(100, Math.round((projectsTotal / maxProjects) * 100)) : 75;
  const quotaBarsFilled = Math.max(1, Math.min(8, Math.round((quotaPct / 100) * 8)));

  const lastProject = recentProjects[0];
  const lastProg = lastProject ? getStudyProgress(lastProject) : null;

  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({
    profile: true,
    capex: true,
    financing: (lastProg?.step ?? 0) >= 2,
    viability: (lastProg?.step ?? 0) >= 3,
    sensitivity: (lastProg?.step ?? 0) >= 3,
    dossier: (lastProg?.step ?? 0) >= 4,
  });

  const checklistDefs = [
    {
      id: "profile",
      label: tri(locale, "Perfil, País & Sector definidos", "Profile, Country & Sector set", "Profil, Pays & Secteur"),
    },
    {
      id: "capex",
      label: tri(locale, "Orçamento CAPEX & OPEX", "CAPEX & OPEX Budget", "Budget CAPEX & OPEX"),
    },
    {
      id: "financing",
      label: tri(locale, "Estrutura de Financiamento & Dívida", "Debt & Financing Structure", "Structure de Financement"),
    },
    {
      id: "viability",
      label: tri(locale, "Validar VPL, TIR, MTIR & DSCR", "Verify NPV, IRR, MIRR & DSCR", "Valider VAN, TRI & DSCR"),
    },
    {
      id: "sensitivity",
      label: tri(locale, "Testes de Sensibilidade & Stress", "Sensitivity & Stress Testing", "Sensibilité & Stress Test"),
    },
    {
      id: "dossier",
      label: tri(locale, "Exportar Dossier PDF Bancário", "Export Bankable PDF Dossier", "Exporter Dossier PDF"),
    },
  ];

  const focusGoals = [
    {
      num: "01",
      title: tri(locale, "Mercados & AEO", "Markets & AEO", "Marchés & AEO"),
      sub: tri(locale, "BODIVA, SADC & Curva Soberana", "BODIVA, SADC & Sovereign Curve", "BODIVA, SADC & Courbe"),
      href: "/mercados",
    },
    {
      num: "02",
      title: tri(locale, "Connect & Preços", "Connect & Prices", "Connect & Prix"),
      sub: tri(locale, "Observatório Pan-Africano", "Pan-African Cost Observatory", "Observatoire des Coûts"),
      href: "/connect",
    },
    {
      num: "03",
      title: tri(locale, "IPO & Valuation", "IPO & Valuation", "IPO & Valorisation"),
      sub: tri(locale, "Múltiplos EV/EBITDA & DCF", "EV/EBITDA & DCF Multiples", "Multiples EV/EBITDA"),
      href: "/ipo",
    },
    {
      num: "04",
      title: tri(locale, "Radar Importações", "Customs & Imports", "Radar Importations"),
      sub: tri(locale, "Simulador Aduaneiro VCI", "VCI Customs Tax Engine", "Simulateur Douanier VCI"),
      href: "/importacoes",
    },
    {
      num: "05",
      title: "Validation Lab",
      sub: tri(locale, "Auditoria Excel, Stata & R", "Excel, Stata & R Audit", "Audit Excel, Stata & R"),
      href: "/academia?tab=validation-lab",
    },
  ];

  const feedMatrix = [
    { name: "BODIVA / BNA", dots: [true, true, true, true, true, false, false] },
    { name: "Observatório Preços", dots: [true, true, true, true, true, true, false] },
    { name: "Motor VCI Aduana", dots: [true, true, true, true, true, false, false] },
    { name: "DST 001 Indústrias", dots: [true, true, true, true, false, false, false] },
  ];

  const ringRadius = 38;
  const ringCircumference = 2 * Math.PI * ringRadius;
  const ringOffset = ringCircumference - (studyStats.completionPct / 100) * ringCircumference;

  return (
    <div className="mx-auto max-w-[1280px] space-y-4">
      {/* Contrasting Top Strip: Breadcrumb + Monochrome Theme Switcher */}
      <div className="va-top-strip flex flex-wrap items-center justify-between gap-3 px-4 py-2">
        <div className="flex items-center gap-2 text-xs font-medium text-[#525B56]">
          <span>{tri(locale, "Início", "Home", "Accueil")}</span>
          <span className="opacity-40">&rsaquo;</span>
          <span className="font-semibold text-[#111312]">
            {tri(locale, "Painel Executivo", "Executive Workspace", "Espace Exécutif")}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <Palette className="mr-0.5 h-3.5 w-3.5 text-[#525B56]" weight="duotone" />
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setTheme(opt.id)}
                className={cn(
                  "inline-flex items-center rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition-colors",
                  active
                    ? "border-[#111312] bg-[#111312] text-white dark:border-[#059669] dark:bg-[#047857] dark:text-white"
                    : "va-header-pill border-black/[0.08] bg-white/85 text-[#525B56] hover:bg-white hover:text-[#111312] dark:border-white/[0.10] dark:bg-white/[0.06] dark:text-[#B7C4BE] dark:hover:bg-white/[0.12] dark:hover:text-white",
                )}
              >
                {tri(locale, opt.shortLabel, opt.shortLabelEn ?? opt.shortLabel, opt.shortLabelFr ?? opt.shortLabel)}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Editorial Bento Canvas (Pinterest-Inspired Executive Layout in Viabiliza+ Identity) */}
      <div className="va-bento-shell space-y-5 p-4 sm:p-6">
        {/* 1. Editorial Masthead Header (Obsidian Frosted Glass) */}
        <header className="va-obsidian-hero flex flex-col gap-4 p-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="font-display text-2xl font-extrabold tracking-[-0.03em] text-white sm:text-3xl">
                VIABILIZA+
              </h1>
              <div className="border-l border-white/15 pl-3 leading-tight">
                <p className="font-display text-[11px] font-semibold uppercase tracking-[0.16em] text-white/90">
                  {tri(locale, "PAINEL EXECUTIVO", "EXECUTIVE WORKSPACE", "TABLEAU EXÉCUTIF")}
                </p>
                <p className="text-[11px] text-[#B4BEB9]">
                  {tri(locale, `Olá, ${firstName} · ${planName}`, `Welcome, ${firstName} · ${planName}`, `Bonjour ${firstName} · ${planName}`)}
                </p>
              </div>
            </div>
            <p className="max-w-xl text-xs text-[#B4BEB9]">
              {tri(
                locale,
                "Planeie com rigor. Modele com dados reais. Entregue estudos prontos para aprovação bancária.",
                "Plan with rigor. Model with live data. Deliver bankable feasibility studies.",
                "Planifiez avec rigueur. Modélisez avec des données réelles. Livrez des études bancables.",
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="inline-flex items-center gap-2 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-2 text-right backdrop-blur-md">
              <CalendarBlank className="h-4 w-4 text-white/75" weight="duotone" />
              <div className="leading-tight">
                <p className="font-mono text-[10px] font-semibold tracking-wider text-white">
                  {todayFormatted.dateStr}
                </p>
                <p className="text-[9px] font-medium tracking-[0.12em] text-[#B4BEB9]">
                  {todayFormatted.weekday}
                </p>
              </div>
            </div>

            {canCreate ? (
              <Link
                href="/projects/new"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-[#065f46]"
              >
                <Plus className="h-4 w-4" weight="bold" />
                <span>{tri(locale, "Novo Estudo", "New Study", "Nouvelle Étude")}</span>
              </Link>
            ) : null}

            {isOffice ? (
              <Link
                href="/escritorio"
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.14] bg-white/[0.08] px-3.5 py-2.5 text-xs font-semibold text-white backdrop-blur-md transition-colors hover:bg-white/[0.14]"
              >
                <Briefcase className="h-4 w-4 text-white/85" weight="duotone" />
                <span>{tri(locale, "Escritório", "Office", "Cabinet")}</span>
              </Link>
            ) : null}
          </div>
        </header>

        {/* 2. 4-Column Executive KPI Strip with Thin Progress Bars (Exact Reference Pattern) */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: CheckCircle,
              label: tri(locale, "SCORE DO PORTFÓLIO", "PORTFOLIO SCORE", "SCORE PORTEFEUILLE"),
              value: `${(studyStats.completionPct / 10).toFixed(1)}`,
              suffix: "/10",
              pct: studyStats.completionPct,
            },
            {
              icon: Target,
              label: tri(locale, "ESTUDOS ACTIVOS", "ACTIVE STUDIES", "ÉTUDES ACTIVES"),
              value: `${projectsTotal}`,
              suffix: maxProjects > 0 ? ` / ${maxProjects}` : " total",
              pct: quotaPct,
            },
            {
              icon: CurrencyCircleDollar,
              label: tri(locale, "CAPEX GLOBAL", "PORTFOLIO CAPEX", "CAPEX GLOBAL"),
              value: formattedInvestment,
              suffix: ` ${currency}`,
              pct: projectsTotal > 0 ? 78 : 10,
            },
            {
              icon: Flame,
              label: tri(locale, "PRONTOS P/ BANCO", "BANK READINESS", "PRÊTS BANQUE"),
              value: `${Math.round((studyStats.counts.bankReady / Math.max(1, recentProjects.length)) * 100)}%`,
              suffix: "",
              pct: Math.round((studyStats.counts.bankReady / Math.max(1, recentProjects.length)) * 100),
            },
          ].map((kpi) => {
            const Icon = kpi.icon;
            return (
              <div
                key={kpi.label}
                className="va-bento-card flex items-center gap-3 p-3.5"
              >
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-black/[0.08] bg-white text-[#111312]">
                  <Icon className="h-5 w-5" weight="duotone" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[10px] font-semibold uppercase tracking-[0.09em] text-[#6B7570]">
                    {kpi.label}
                  </p>
                  <p className="mt-0.5 font-mono text-lg font-bold tabular-nums text-[#111312]">
                    {kpi.value}
                    {kpi.suffix ? (
                      <span className="ml-0.5 text-xs font-medium text-[#6B7570]">{kpi.suffix}</span>
                    ) : null}
                  </p>
                  <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-black/[0.07]">
                    <div
                      className="h-full rounded-full bg-[#047857]"
                      style={{ width: `${Math.max(8, Math.min(100, kpi.pct))}%` }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* 3. Main 3-Column Editorial Bento Body */}
        <div className="grid items-start gap-5 lg:grid-cols-12">
          {/* COLUMN 1 (Left — 4 cols): Priority Matrix 2x2 + Checklist + Quota Meter */}
          <div className="space-y-4 lg:col-span-4">
            {/* 2x2 Portfolio Priority Matrix */}
            <section className="va-bento-card p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                  {tri(locale, "Matriz de Prioridade", "Portfolio Priority Matrix", "Matrice de Priorité")}
                </h2>
                <Link
                  href="/projects"
                  className="text-[10px] font-semibold text-[#047857] hover:underline"
                >
                  {tri(locale, "Ver todos", "View all", "Tout voir")}
                </Link>
              </div>

              <div className="grid grid-cols-2 gap-2">
                {/* Q1: Obsidian Dark */}
                <Link
                  href={studyStats.buckets.bankReady[0] ? `/projects/${studyStats.buckets.bankReady[0].id}` : "/projects"}
                  className="flex min-h-[112px] flex-col justify-between rounded-xl border border-white/[0.10] bg-[#0F1312] p-3 text-white transition-transform hover:-translate-y-0.5"
                >
                  <div>
                    <span className="font-mono text-sm font-bold text-white/90">1</span>
                    <p className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-white">
                      {tri(locale, "PRONTOS P/ BANCO", "BANK READY", "PRÊTS BANQUE")}
                    </p>
                  </div>
                  <div className="space-y-0.5 text-[10px] text-[#B4BEB9]">
                    <p className="truncate font-mono font-semibold text-white">
                      {studyStats.counts.bankReady} {tri(locale, "estudos", "studies", "études")}
                    </p>
                    <p className="truncate">
                      {studyStats.buckets.bankReady[0]?.name || tri(locale, "Submissão imediata", "Ready to submit", "Prêt à soumettre")}
                    </p>
                  </div>
                </Link>

                {/* Q2: Deep Emerald */}
                <Link
                  href={studyStats.buckets.analyzed[0] ? `/projects/${studyStats.buckets.analyzed[0].id}` : "/projects"}
                  className="flex min-h-[112px] flex-col justify-between rounded-xl border border-[#047857]/20 bg-[#047857] p-3 text-white transition-transform hover:-translate-y-0.5"
                >
                  <div>
                    <span className="font-mono text-sm font-bold text-white/90">2</span>
                    <p className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-white">
                      {tri(locale, "EM ANÁLISE", "ANALYZED", "ANALYSÉS")}
                    </p>
                  </div>
                  <div className="space-y-0.5 text-[10px] text-white/80">
                    <p className="truncate font-mono font-semibold text-white">
                      {studyStats.counts.analyzed} {tri(locale, "estudos", "studies", "études")}
                    </p>
                    <p className="truncate">
                      {studyStats.buckets.analyzed[0]?.name || tri(locale, "Rever VPL & TIR", "Review NPV & IRR", "Vérifier VAN & TRI")}
                    </p>
                  </div>
                </Link>

                {/* Q3: Soft Alabaster */}
                <Link
                  href={studyStats.buckets.budgeted[0] ? `/projects/${studyStats.buckets.budgeted[0].id}` : "/projects"}
                  className="flex min-h-[112px] flex-col justify-between rounded-xl border border-black/[0.08] bg-[#EEF2F0] p-3 text-[#111312] transition-transform hover:-translate-y-0.5"
                >
                  <div>
                    <span className="font-mono text-sm font-bold text-[#111312]">3</span>
                    <p className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-[#111312]">
                      {tri(locale, "ORÇAMENTADOS", "BUDGETED", "BUDGÉTÉS")}
                    </p>
                  </div>
                  <div className="space-y-0.5 text-[10px] text-[#525B56]">
                    <p className="truncate font-mono font-semibold text-[#111312]">
                      {studyStats.counts.budgeted} {tri(locale, "estudos", "studies", "études")}
                    </p>
                    <p className="truncate">
                      {studyStats.buckets.budgeted[0]?.name || tri(locale, "Correr modelo", "Run model", "Lancer modèle")}
                    </p>
                  </div>
                </Link>

                {/* Q4: Pure Frosted White */}
                <Link
                  href={studyStats.buckets.draft[0] ? `/projects/${studyStats.buckets.draft[0].id}` : "/projects/new"}
                  className="flex min-h-[112px] flex-col justify-between rounded-xl border border-black/[0.08] bg-white p-3 text-[#111312] transition-transform hover:-translate-y-0.5"
                >
                  <div>
                    <span className="font-mono text-sm font-bold text-[#6B7570]">4</span>
                    <p className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-[#525B56]">
                      {tri(locale, "RASCUNHOS", "DRAFTS", "BROUILLONS")}
                    </p>
                  </div>
                  <div className="space-y-0.5 text-[10px] text-[#6B7570]">
                    <p className="truncate font-mono font-semibold text-[#111312]">
                      {studyStats.counts.draft} {tri(locale, "estudos", "studies", "études")}
                    </p>
                    <p className="truncate">
                      {studyStats.buckets.draft[0]?.name || tri(locale, "Concluir perfil", "Complete profile", "Finir profil")}
                    </p>
                  </div>
                </Link>
              </div>
            </section>

            {/* Interactive Bankability Checklist ("TODAY'S CHECKLIST") */}
            <section className="va-bento-card p-4">
              <h2 className="mb-2.5 font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                {tri(locale, "Checklist de Bancabilidade", "Bankability Checklist", "Checklist Bancabilité")}
              </h2>
              <div className="space-y-2">
                {checklistDefs.map((item) => {
                  const checked = Boolean(checkedItems[item.id]);
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() =>
                        setCheckedItems((prev) => ({ ...prev, [item.id]: !prev[item.id] }))
                      }
                      className="flex w-full items-center gap-2.5 text-left text-xs transition-colors hover:text-[#111312]"
                    >
                      {checked ? (
                        <CheckSquare className="h-4 w-4 shrink-0 text-[#047857]" weight="fill" />
                      ) : (
                        <Square className="h-4 w-4 shrink-0 text-[#6B7570]" />
                      )}
                      <span
                        className={cn(
                          checked ? "font-medium text-[#111312]" : "text-[#525B56]",
                        )}
                      >
                        {item.label}
                      </span>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Visual 8-Segment Quota Meter ("WATER INTAKE" pattern) */}
            <section className="va-bento-card p-4">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                  {tri(locale, "Capacidade do Plano", "Plan Capacity", "Capacité du Plan")}
                </h2>
                <span className="font-mono text-[11px] font-semibold tabular-nums text-[#525B56]">
                  {projectsTotal} / {maxProjects > 0 ? maxProjects : "∞"}
                </span>
              </div>
              <div className="flex items-center gap-1.5">
                {Array.from({ length: 8 }).map((_, idx) => (
                  <div
                    key={idx}
                    className={cn(
                      "h-6 flex-1 rounded-md border transition-colors",
                      idx < quotaBarsFilled
                        ? "border-[#047857]/30 bg-[#047857]"
                        : "border-black/[0.08] bg-white",
                    )}
                  />
                ))}
              </div>
              <p className="mt-2 text-[10px] text-[#6B7570]">
                {planName} · {tri(locale, "Subscrição activa", "Active subscription", "Abonnement actif")}
              </p>
            </section>
          </div>

          {/* COLUMN 2 (Center — 4 cols): Study Timeline + Circular Readiness Ring */}
          <div className="space-y-4 lg:col-span-4">
            {/* Vertical Study Timeline ("SCHEDULE & TIMELINE") */}
            <section className="va-bento-card p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                  {tri(locale, "Linha de Estudos Recentes", "Recent Studies Timeline", "Chronologie des Études")}
                </h2>
                <Link
                  href="/projects"
                  className="inline-flex items-center gap-1 text-[10px] font-semibold text-[#525B56] hover:text-[#111312]"
                >
                  <FolderOpen className="h-3.5 w-3.5" weight="duotone" />
                  <span>{projectsTotal}</span>
                </Link>
              </div>

              {recentProjects.length === 0 ? (
                <div className="rounded-xl border border-dashed border-black/[0.12] bg-white/80 p-6 text-center">
                  <p className="text-xs font-semibold text-[#111312]">
                    {tri(locale, "Sem estudos recentes", "No studies yet", "Aucune étude")}
                  </p>
                  {canCreate ? (
                    <Link
                      href="/projects/new"
                      className="mt-3 inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-3.5 py-2 text-xs font-semibold text-white"
                    >
                      <Plus className="h-3.5 w-3.5" weight="bold" />
                      {tri(locale, "Criar Primeiro Estudo", "Create First Study", "Créer")}
                    </Link>
                  ) : null}
                </div>
              ) : (
                <div className="relative space-y-2.5 pl-5 before:absolute before:bottom-3 before:left-[7px] before:top-3 before:w-px before:bg-black/[0.12] dark:before:bg-white/[0.14]">
                  {recentProjects.slice(0, 6).map((project, idx) => {
                    const prog = getStudyProgress(project);
                    return (
                      <Link
                        key={project.id}
                        href={`/projects/${project.id}`}
                        className="group relative block rounded-xl border border-black/[0.08] bg-white/90 px-3 py-2.5 transition-[transform,border-color] hover:-translate-y-0.5 hover:border-[#047857]/50"
                      >
                        <span
                          className={cn(
                            "absolute -left-[18px] top-4 h-2.5 w-2.5 rounded-full border-2 border-white dark:border-[#161A19]",
                            idx === 0 ? "bg-[#047857]" : "bg-[#111312] dark:bg-[#F3F6F4]",
                          )}
                        />
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="truncate font-display text-xs font-semibold text-[#111312] group-hover:text-[#047857]">
                              {project.name}
                            </p>
                            <p className="truncate text-[10px] text-[#6B7570]">
                              {localizeProjectSector(project.sector, project.sector_label ?? project.sector, locale)}
                            </p>
                          </div>
                          <span className="shrink-0 rounded-md border border-black/[0.07] bg-[#F4F6F5] px-1.5 py-0.5 font-mono text-[9px] font-semibold text-[#111312]">
                            {prog.step}/{prog.total}
                          </span>
                        </div>
                        <div className="mt-1.5 flex items-center justify-between text-[11px]">
                          <span className="font-mono font-semibold tabular-nums text-[#111312]">
                            {formatMoney(project.investment_amount, project.currency)}
                          </span>
                          <span className="inline-flex items-center gap-0.5 text-[10px] font-semibold text-[#047857]">
                            {tri(locale, "Abrir", "Open", "Ouvrir")}
                            <ArrowRight className="h-2.5 w-2.5" />
                          </span>
                        </div>
                      </Link>
                    );
                  })}
                </div>
              )}
            </section>

            {/* Circular Readiness Tracker ("POMODORO TRACKER" ring pattern) */}
            <section className="va-bento-card p-4">
              <h2 className="mb-3 font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                {tri(locale, "Índice de Prontidão Bancária", "Bankability Readiness Ring", "Indice de Bancabilité")}
              </h2>
              <div className="flex items-center gap-4">
                <div className="relative flex h-[96px] w-[96px] shrink-0 items-center justify-center">
                  <svg viewBox="0 0 96 96" className="h-full w-full -rotate-90" aria-hidden>
                    <circle
                      cx="48"
                      cy="48"
                      r={ringRadius}
                      fill="none"
                      stroke="var(--bento-track)"
                      strokeWidth="8"
                    />
                    <circle
                      cx="48"
                      cy="48"
                      r={ringRadius}
                      fill="none"
                      stroke="var(--bento-ink)"
                      strokeWidth="8"
                      strokeLinecap="round"
                      strokeDasharray={ringCircumference}
                      strokeDashoffset={ringOffset}
                    />
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                    <span className="font-mono text-base font-bold tabular-nums text-[#111312]">
                      {studyStats.completionPct}%
                    </span>
                    <span className="text-[8px] font-semibold uppercase tracking-[0.12em] text-[#6B7570]">
                      SCORE
                    </span>
                  </div>
                </div>

                <div className="min-w-0 flex-1 space-y-2">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
                      {tri(locale, "ETAPAS CONCLUÍDAS", "COMPLETED STAGES", "ÉTAPES")}
                    </p>
                    <div className="mt-1 flex items-center gap-1.5">
                      {[1, 2, 3, 4].map((st) => (
                        <span
                          key={st}
                          className={cn(
                            "h-3 w-3 rounded-full",
                            (lastProg?.step ?? 0) >= st ? "bg-[#047857]" : "bg-black/[0.10]",
                          )}
                        />
                      ))}
                    </div>
                  </div>
                  {lastProject ? (
                    <Link
                      href={`/projects/${lastProject.id}`}
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#0F1312] px-3 py-2 text-[11px] font-semibold text-white transition-colors hover:bg-[#1E2422] dark:border dark:border-white/[0.14] dark:bg-white/[0.10] dark:hover:bg-white/[0.16]"
                    >
                      <Play className="h-3 w-3" weight="fill" />
                      <span className="truncate">
                        {tri(locale, "Retomar Estudo", "Resume Study", "Reprendre")}
                      </span>
                    </Link>
                  ) : null}
                </div>
              </div>
            </section>
          </div>

          {/* COLUMN 3 (Right — 4 cols): Numbered 01-05 Ecosystem + Feed Matrix + Notes/WhatsApp */}
          <div className="space-y-4 lg:col-span-4">
            {/* Numbered Ecosystem Shortcuts ("FOCUS GOALS" 01-05) */}
            <section className="va-bento-card p-4">
              <h2 className="mb-3 font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                {tri(locale, "Ecossistema & Inteligência", "Ecosystem & Intelligence", "Écosystème & Intelligence")}
              </h2>
              <div className="space-y-2">
                {focusGoals.map((goal) => (
                  <Link
                    key={goal.num}
                    href={goal.href}
                    className="group flex items-center gap-3 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-2.5 transition-colors hover:border-[#047857]/45 hover:bg-white"
                  >
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-black/[0.08] bg-[#F4F6F5] font-mono text-xs font-bold text-[#111312] group-hover:border-[#047857]/30 group-hover:bg-[#ECFDF5] group-hover:text-[#047857]">
                      {goal.num}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-display text-xs font-semibold text-[#111312]">
                        {goal.title}
                      </p>
                      <p className="truncate text-[10px] text-[#6B7570]">{goal.sub}</p>
                    </div>
                    <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-[#6B7570] group-hover:text-[#047857]" />
                  </Link>
                ))}
              </div>
            </section>

            {/* Live Data Feeds Dot Matrix ("HABIT TRACKER" pattern) */}
            <section className="va-bento-card p-4">
              <div className="mb-2.5 flex items-center justify-between">
                <h2 className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                  {tri(locale, "Actividade das Fontes", "Data Feeds Tracker", "Activité des Sources")}
                </h2>
                <span className="font-mono text-[9px] tracking-[0.22em] text-[#6B7570]">S T Q Q S S D</span>
              </div>
              <div className="space-y-2">
                {feedMatrix.map((row) => (
                  <div key={row.name} className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="truncate font-medium text-[#525B56]">{row.name}</span>
                    <div className="flex items-center gap-1">
                      {row.dots.map((active, i) => (
                        <span
                          key={i}
                          className={cn(
                            "h-2.5 w-2.5 rounded-full border",
                            active
                              ? "border-[#047857] bg-[#047857]"
                              : "border-black/[0.15] bg-white",
                          )}
                        />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Economist Notes & Alerts + WhatsApp ("NOTES" card) */}
            <section className="va-bento-card p-4">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
                  {tri(locale, "Notas & Alertas", "Notes & Alerts", "Notes & Alertes")}
                </h2>
                <Clock className="h-3.5 w-3.5 text-[#6B7570]" weight="duotone" />
              </div>

              <ul className="space-y-1.5 text-[11px] text-[#525B56]">
                {alerts.slice(0, 3).map((al) => (
                  <li key={al.id} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0F1312]" />
                    <span>
                      <strong className="font-semibold text-[#111312]">{al.title}:</strong> {al.message}
                    </span>
                  </li>
                ))}
                {alerts.length === 0 ? (
                  <li className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#047857]" />
                    <span>
                      {tri(
                        locale,
                        "Portfólio em conformidade. Valide modelos no Validation Lab antes de submeter.",
                        "Portfolio in good standing. Verify models in Validation Lab before submission.",
                        "Portefeuille conforme. Validez vos modèles dans le Validation Lab.",
                      )}
                    </span>
                  </li>
                ) : null}
              </ul>

              <div className="mt-3 grid grid-cols-2 gap-2 border-t border-black/[0.07] pt-3">
                <a
                  href={WHATSAPP_GROUP_INVITE_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#0F1312] px-2.5 py-2 text-[11px] font-semibold text-white transition-colors hover:bg-[#1E2422] dark:border dark:border-white/[0.14] dark:bg-white/[0.10] dark:hover:bg-white/[0.16]"
                >
                  <UsersThree className="h-3.5 w-3.5" weight="duotone" />
                  <span>{tri(locale, "Comunidade", "Community", "Communauté")}</span>
                </a>
                <a
                  href={WHATSAPP_COMMERCIAL_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  title={WHATSAPP_COMMERCIAL_PHONE}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-black/[0.10] bg-white px-2.5 py-2 text-[11px] font-semibold text-[#111312] transition-colors hover:bg-[#F4F6F5]"
                >
                  <WhatsappLogo className="h-3.5 w-3.5 text-[#047857]" weight="duotone" />
                  <span>{tri(locale, "Suporte", "Support", "Support")}</span>
                </a>
              </div>
            </section>
          </div>
        </div>

        {/* 4. Bottom Full-Width 4-Chart Analytics Strip + 4-Pillar Reminder */}
        <EditorialBentoAnalytics
          projects={recentProjects}
          metrics={metrics}
          counts={studyStats.counts}
        />
      </div>
    </div>
  );
}
