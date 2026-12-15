"use client";

import Link from "next/link";
import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpenCheck,
  Briefcase,
  Building2,
  CandlestickChart,
  ChevronDown,
  ChevronUp,
  CircleDollarSign,
  FolderOpen,
  Globe2,
  MessageCircle,
  Network,
  Palette,
  Play,
  Plus,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Users,
  Wrench,
  type LucideIcon,
} from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { formatDisplayMoney } from "@/lib/currency/format-display";
import { localizeProjectSector } from "@/lib/i18n/project-labels";
import { THEME_OPTIONS, useTheme } from "@/components/providers/theme-provider";
import {
  WHATSAPP_COMMERCIAL_PHONE,
  WHATSAPP_COMMERCIAL_URL,
  WHATSAPP_GROUP_INVITE_URL,
} from "@/lib/constants/community-links";
import type { DashboardAlert, DashboardMetrics } from "@/features/dashboard/lib/dashboard-analytics";
import type { User } from "@/lib/types/auth";
import type { Project } from "@/lib/types/project";
import type { MySubscriptionResponse } from "@/lib/types/subscription";
import { cn } from "@/lib/utils/cn";

interface EcosystemLinkDef {
  id: string;
  labelPt: string;
  labelEn: string;
  labelFr: string;
  hintPt: string;
  hintEn: string;
  hintFr: string;
  href: string;
  icon: LucideIcon;
}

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

function getStudyProgress(project: Project): { step: number; total: number; labelPt: string; labelEn: string; labelFr: string } {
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
    return { step: 4, total: 4, labelPt: "Pronto p/ Banco", labelEn: "Bank Ready", labelFr: "Prêt p/ Banque" };
  }
  if (isAnalyzed) {
    return { step: 3, total: 4, labelPt: "Analisado", labelEn: "Analyzed", labelFr: "Analysé" };
  }
  if (hasCosts) {
    return { step: 2, total: 4, labelPt: "Com Orçamento", labelEn: "Budgeted", labelFr: "Budgété" };
  }
  if (project.name && project.sector && opening > 0) {
    return { step: 1, total: 4, labelPt: "Perfil Criado", labelEn: "Profile Ready", labelFr: "Profil Prêt" };
  }
  return { step: 1, total: 4, labelPt: "Rascunho", labelEn: "Draft", labelFr: "Brouillon" };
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

  const [statsOpen, setStatsOpen] = useState(true);
  const [newsOpen, setNewsOpen] = useState(true);

  const ecosystemLinks: EcosystemLinkDef[] = [
    {
      id: "markets-aeo",
      labelPt: "Mercados & AEO",
      labelEn: "Markets & AEO",
      labelFr: "Marchés & AEO",
      hintPt: "Indicadores macro SADC & câmbio",
      hintEn: "SADC macro & FX benchmarks",
      hintFr: "Indicateurs macro SADC & change",
      href: "/mercados",
      icon: CandlestickChart,
    },
    {
      id: "connect",
      labelPt: "Connect & Preços",
      labelEn: "Connect & Prices",
      labelFr: "Connect & Prix",
      hintPt: "Base de custos de referência",
      hintEn: "Reference unit cost DB",
      hintFr: "Base de coûts unitaires de référence",
      href: "/connect",
      icon: Network,
    },
    {
      id: "ipo-valuation",
      labelPt: "IPO & Valuation",
      labelEn: "IPO & Valuation",
      labelFr: "IPO & Valorisation",
      hintPt: "Múltiplos e avaliação empresarial",
      hintEn: "Corporate multiples & valuation",
      hintFr: "Multiples et évaluation d'entreprise",
      href: "/ipo",
      icon: TrendingUp,
    },
    {
      id: "imports",
      labelPt: "Radar Importações",
      labelEn: "Import Radar",
      labelFr: "Radar Importations",
      hintPt: "Substituição de importações INE",
      hintEn: "Import substitution opportunities",
      hintFr: "Substitution des importations INE",
      href: "/importacoes",
      icon: Globe2,
    },
    {
      id: "validation-lab",
      labelPt: "Validation Lab",
      labelEn: "Validation Lab",
      labelFr: "Validation Lab",
      hintPt: "Auditoria Excel, Stata, R & EViews",
      hintEn: "Audit vs Excel, Stata, R & EViews",
      hintFr: "Audit Excel, Stata, R & EViews",
      href: "/academia?tab=validation-lab",
      icon: ShieldCheck,
    },
    {
      id: "academia",
      labelPt: "Manual Academia",
      labelEn: "Academia Guide",
      labelFr: "Guide Academia",
      hintPt: "Metodologia MIT / BNA / UNIDO",
      hintEn: "MIT / UNIDO methodology guide",
      hintFr: "Méthodologie MIT / BNA / ONUDI",
      href: "/academia",
      icon: BookOpenCheck,
    },
    {
      id: "subscriptions",
      labelPt: "Plano & Subscrição",
      labelEn: "Plans & Billing",
      labelFr: "Plans & Abonnement",
      hintPt: "Limites de estudos e PDF",
      hintEn: "Study quotas and exports",
      hintFr: "Quotas d'études et exports PDF",
      href: "/conta/assinatura",
      icon: CircleDollarSign,
    },
  ];

  const remainingProjects =
    subscription?.plan?.max_projects && subscription.plan.max_projects > 0
      ? Math.max(0, subscription.plan.max_projects - projectsTotal)
      : "∞";

  const lastProject = recentProjects[0];
  const firstName =
    (user?.full_name || "").trim().split(/\s+/)[0] ||
    tri(locale, "Utilizador", "there", "Utilisateur");
  const formattedInvestment = new Intl.NumberFormat(intlLocale, {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(metrics.totalInvestment || 0);

  return (
    <div className="mx-auto max-w-[1260px] space-y-4">
      {/* Top Bar: Clear Workspace Identity + Theme Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-[var(--card)] px-4 py-2.5 shadow-xs">
        <div className="flex items-center gap-2 text-xs font-semibold">
          <span className="opacity-70">{tri(locale, "Início", "Home", "Accueil")}</span>
          <span className="opacity-40">&rsaquo;</span>
          <span className="font-bold text-teal-600">
            {tri(locale, "Painel de Estudos", "Studies Workspace", "Espace d'Études")}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <Palette className="mr-1 h-3.5 w-3.5 opacity-70" />
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setTheme(opt.id)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition",
                  active
                    ? "border-[var(--primary)] bg-[var(--primary)] text-white shadow-xs"
                    : "va-header-pill border-slate-300/70 bg-white/80 text-slate-700 hover:bg-white",
                )}
              >
                <span
                  className="h-2.5 w-2.5 rounded-xs border border-black/20"
                  style={{ backgroundColor: opt.bgSwatch }}
                />
                {tri(locale, opt.shortLabel, opt.shortLabelEn ?? opt.shortLabel, opt.shortLabelFr ?? opt.shortLabel)}
              </button>
            );
          })}
        </div>
      </div>

      {/* Action-First Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl border border-teal-900/20 bg-gradient-to-br from-[#011636] via-[#0B2D48] to-[#0B4F6C] p-5 text-white shadow-md sm:p-6">
        <div className="pointer-events-none absolute -right-12 -top-12 h-48 w-48 rounded-full bg-teal-400/15 blur-2xl" />
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-semibold text-teal-200">
              <Sparkles className="h-3 w-3 text-amber-300" />
              <span>{planName}</span>
            </div>
            <h1 className="font-[family-name:var(--font-poppins)] text-xl font-bold tracking-tight sm:text-2xl">
              {tri(
                locale,
                `Olá, ${firstName} — o que vamos viabilizar hoje?`,
                `Welcome back, ${firstName}`,
                `Bonjour ${firstName} — quel projet allons-nous évaluer aujourd'hui ?`,
              )}
            </h1>
            <p className="max-w-2xl text-xs leading-relaxed text-slate-200/90 sm:text-sm">
              {tri(
                locale,
                "Crie um estudo de viabilidade em 30 segundos, retome o seu último projecto ou consulte referências do mercado.",
                "Create a new feasibility study in 30 seconds, resume an existing model, or explore SADC market benchmarks.",
                "Créez une étude de faisabilité en 30 secondes, reprenez votre dernier projet ou consultez les références SADC.",
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {canCreate ? (
              <Link
                href="/projects/new"
                className="inline-flex items-center gap-2 rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#011636] shadow-sm transition hover:bg-teal-300 sm:text-sm"
              >
                <Plus className="h-4 w-4" />
                <span>{tri(locale, "Novo Estudo de Viabilidade", "New Feasibility Study", "Nouvelle Étude de Faisabilité")}</span>
              </Link>
            ) : null}

            {lastProject ? (
              <Link
                href={`/projects/${lastProject.id}`}
                className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-white/20 sm:text-sm"
              >
                <Play className="h-3.5 w-3.5 text-amber-300" />
                <span className="max-w-[180px] truncate">
                  {tri(locale, "Continuar:", "Resume:", "Reprendre :")} {lastProject.name}
                </span>
              </Link>
            ) : null}

            {isOffice ? (
              <Link
                href="/escritorio"
                className="inline-flex items-center gap-2 rounded-xl border border-amber-300/40 bg-amber-400/15 px-3.5 py-2.5 text-xs font-semibold text-amber-100 transition hover:bg-amber-400/25"
              >
                <Briefcase className="h-4 w-4 text-amber-300" />
                <span>{tri(locale, "Meu Escritório", "My Office", "Mon Cabinet")}</span>
              </Link>
            ) : null}
          </div>
        </div>
      </section>

      {/* Main Split Grid: Studies & Ecosystem (8 cols) + Live Portfolio Stats & Lab (4 cols) */}
      <div className="grid items-start gap-5 lg:grid-cols-12">
        {/* Left: Recent Studies First + Ecosystem Shortcuts */}
        <div className="space-y-5 lg:col-span-8">
          {/* Active Studies Card */}
          <section className="va-light-surface overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--card)] shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] px-4 py-3">
              <div>
                <h2 className="font-[family-name:var(--font-poppins)] text-sm font-bold text-[var(--foreground)] sm:text-base">
                  {tri(locale, "Os Seus Estudos Recentes", "Your Recent Studies", "Vos Études Récentes")}
                </h2>
                <p className="text-xs text-[var(--muted)]">
                  {projectsTotal > 0
                    ? tri(
                        locale,
                        `A mostrar os ${recentProjects.length} mais recentes de ${projectsTotal} estudos`,
                        `Showing the latest ${recentProjects.length} of ${projectsTotal} studies`,
                        `Affichage des ${recentProjects.length} plus récentes sur ${projectsTotal} études`,
                      )
                    : tri(
                        locale,
                        "Ainda não tem estudos criados",
                        "No feasibility studies created yet",
                        "Aucune étude de faisabilité créée pour le moment",
                      )}
                </p>
              </div>
              <Link
                href="/projects"
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                <FolderOpen className="h-3.5 w-3.5 text-teal-700" />
                <span>{tri(locale, "Ver Todos os Projectos", "All Studies", "Toutes les Études")}</span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {recentProjects.length === 0 ? (
              <div className="flex flex-col items-center px-6 py-10 text-center">
                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
                  <Building2 className="h-6 w-6" />
                </div>
                <p className="text-sm font-semibold text-[var(--foreground)]">
                  {tri(
                    locale,
                    "Comece o seu primeiro estudo em 30 segundos",
                    "Start your first feasibility study",
                    "Lancez votre première étude en 30 secondes",
                  )}
                </p>
                <p className="mt-1 max-w-md text-xs text-[var(--muted)]">
                  {tri(
                    locale,
                    "Indique o sector e investimento — a plataforma calcula fluxos, VPL, TIR, DSCR e gera relatórios bancários.",
                    "Choose sector and capital — ViabilizA+ automatically builds cash flows, NPV, IRR, DSCR and bankable reports.",
                    "Indiquez le secteur et le capital — ViabilizA+ génère flux de trésorerie, VAN, TRI, DSCR et rapports bancaires.",
                  )}
                </p>
                {canCreate ? (
                  <Link
                    href="/projects/new"
                    className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-teal-800"
                  >
                    <Plus className="h-4 w-4" />
                    <span>{tri(locale, "Criar Primeiro Estudo", "Create First Study", "Créer la Première Étude")}</span>
                  </Link>
                ) : null}
              </div>
            ) : (
              <div className="grid gap-3 p-4 sm:grid-cols-2">
                {recentProjects.slice(0, 4).map((project) => {
                  const prog = getStudyProgress(project);
                  const pct = Math.round((prog.step / prog.total) * 100);
                  return (
                    <Link
                      key={project.id}
                      href={`/projects/${project.id}`}
                      className="group flex flex-col justify-between rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 transition hover:-translate-y-0.5 hover:border-teal-400 hover:bg-white hover:shadow-sm"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <h3 className="truncate text-sm font-bold text-slate-900 group-hover:text-teal-800">
                              {project.name}
                            </h3>
                            <p className="truncate text-[11px] text-slate-500">
                              {project.company_name || localizeProjectSector(project.sector, project.sector_label ?? project.sector, locale)}
                            </p>
                          </div>
                          <span className="shrink-0 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-800 ring-1 ring-teal-200">
                            {tri(locale, prog.labelPt, prog.labelEn, prog.labelFr)}
                          </span>
                        </div>

                        <div className="mt-2.5 flex items-baseline justify-between gap-2">
                          <span className="text-sm font-bold tabular-nums text-[#011636]">
                            {formatMoney(project.investment_amount, project.currency)}
                          </span>
                          <span className="truncate text-[11px] text-slate-500">
                            {localizeProjectSector(project.sector, project.sector_label ?? project.sector, locale)}
                          </span>
                        </div>
                      </div>

                      <div className="mt-3 space-y-1.5">
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                          <div
                            className="h-full rounded-full bg-teal-600 transition-all"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <div className="flex items-center justify-between text-[11px] font-semibold text-slate-600">
                          <span>
                            {tri(
                              locale,
                              `Passo ${prog.step} de ${prog.total}`,
                              `Step ${prog.step} of ${prog.total}`,
                              `Étape ${prog.step} sur ${prog.total}`,
                            )}
                          </span>
                          <span className="inline-flex items-center gap-1 text-teal-700 group-hover:translate-x-0.5 transition">
                            {tri(locale, "Abrir", "Open", "Ouvrir")}
                            <ArrowRight className="h-3 w-3" />
                          </span>
                        </div>
                      </div>
                    </Link>
                  );
                })}
              </div>
            )}
          </section>

          {/* Compact Ecosystem & Tools Grid */}
          <section className="va-light-surface overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--card)] p-4 shadow-xs">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h2 className="font-[family-name:var(--font-poppins)] text-sm font-bold text-[var(--foreground)]">
                  {tri(
                    locale,
                    "Ecossistema & Ferramentas de Apoio",
                    "Market Data & Specialized Tools",
                    "Écosystème & Outils Spécialisés",
                  )}
                </h2>
                <p className="text-xs text-[var(--muted)]">
                  {tri(
                    locale,
                    "Indicadores macro, preços de referência, valuation e validação matemática",
                    "Market benchmarks, valuation multiples, unit prices and methodology guides",
                    "Indicateurs macro, prix de référence, valorisation et validation mathématique",
                  )}
                </p>
              </div>
            </div>
            <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-3">
              {ecosystemLinks.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.id}
                    href={item.href}
                    className="group flex items-start gap-3 rounded-xl border border-slate-200/80 bg-white p-3 transition hover:border-teal-400 hover:shadow-xs"
                  >
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-[#0B4F6C] transition group-hover:bg-teal-50 group-hover:text-teal-700">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-slate-900">
                        {tri(locale, item.labelPt, item.labelEn, item.labelFr)}
                      </p>
                      <p className="mt-0.5 line-clamp-1 text-[11px] text-slate-500">
                        {tri(locale, item.hintPt, item.hintEn, item.hintFr)}
                      </p>
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>
        </div>

        {/* Right: Stacked Portfolio KPIs & News/Validation Lab */}
        <div className="space-y-4 lg:col-span-4">
          <div className="va-light-surface overflow-hidden rounded-xl border border-slate-300/70 bg-white text-slate-900 shadow-xs">
            <button
              type="button"
              onClick={() => setStatsOpen((v) => !v)}
              style={{ backgroundColor: "var(--tile-bg)" }}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-bold tracking-wide text-white"
            >
              <span>{tri(locale, "Resumo do Portfólio", "Portfolio Summary", "Résumé du Portefeuille")}</span>
              {statsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>

            {statsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {tri(locale, "TOTAL ESTUDOS", "TOTAL STUDIES", "TOTAL ÉTUDES")}
                    </div>
                    <div className="mt-1 text-lg font-bold text-[#0B4F6C]">{projectsTotal}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {tri(locale, "QUOTA DISPONÍVEL", "REMAINING QUOTA", "QUOTA RESTANT")}
                    </div>
                    <div className="mt-1 text-lg font-bold text-[#0B4F6C]">{remainingProjects}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {tri(locale, "SUBSCRIÇÃO", "PLAN", "ABONNEMENT")}
                    </div>
                    <div className="mt-1.5">
                      <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800">
                        {planName}
                      </span>
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {tri(locale, "INVESTIMENTO GLOBAL", "PORTFOLIO CAPEX", "CAPEX GLOBAL")}
                    </div>
                    <div className="mt-1 text-base font-bold text-[#0B4F6C]">
                      {formattedInvestment} {currency}
                    </div>
                  </div>
                </div>
              </div>
            ) : null}
          </div>

          <div className="va-light-surface overflow-hidden rounded-xl border border-slate-300/70 bg-white text-slate-900 shadow-xs">
            <button
              type="button"
              onClick={() => setNewsOpen((v) => !v)}
              style={{ backgroundColor: "var(--tile-bg)" }}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-bold tracking-wide text-white"
            >
              <span>{tri(locale, "Qualidade & Alertas", "Quality & Alerts", "Qualité & Alertes")}</span>
              {newsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>

            {newsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="rounded-lg border border-slate-200 border-r-4 border-r-[#E46C32] bg-white p-3">
                  <div className="flex items-start gap-2.5">
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-orange-50 text-[#E46C32]">
                      <Wrench className="h-3.5 w-3.5" />
                    </div>
                    <div className="space-y-1">
                      <span className="inline-block rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                        Validation Lab
                      </span>
                      <p className="text-xs font-bold text-[#E46C32]">
                        {tri(
                          locale,
                          "Auditoria Excel (.xlsx), Stata, R & EViews",
                          "Dual Validation Lab & Excel Audit",
                          "Audit Excel (.xlsx), Stata, R & EViews",
                        )}
                      </p>
                      <p className="text-[11px] leading-relaxed text-slate-600">
                        {tri(
                          locale,
                          "Valide cálculos de VPL, TIR, MTIR e DSCR contra Excel nativo e obtenha certificação de auditabilidade.",
                          "Verify NPV, IRR, MIRR, DSCR & Monte Carlo formulas with automated Bronze–Platinum scoring.",
                          "Validez vos calculs VAN, TRI, TRIM, DSCR et Monte Carlo face à Excel avec notation Bronze à Platine.",
                        )}
                      </p>
                    </div>
                  </div>
                </div>

                {alerts.slice(0, 2).map((al) => (
                  <div key={al.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-2.5">
                    <div className="text-xs font-bold text-slate-800">{al.title}</div>
                    <div className="mt-0.5 text-[11px] text-slate-600">{al.message}</div>
                  </div>
                ))}

                <Link
                  href="/academia?tab=validation-lab"
                  className="block w-full rounded-lg border border-slate-300 bg-white py-2 text-center text-xs font-bold text-slate-800 transition hover:bg-slate-50"
                >
                  {tri(locale, "Abrir Validation Lab", "Open Validation Lab", "Ouvrir Validation Lab")}
                </Link>
              </div>
            ) : null}
          </div>

          {/* Community & Commercial WhatsApp Card */}
          <div className="va-light-surface overflow-hidden rounded-xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50/70 via-white to-teal-50/40 p-3.5 text-slate-900 shadow-xs">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#25D366]/15 text-[#047857]">
                <MessageCircle className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-900">
                  {tri(
                    locale,
                    "Comunidade & Suporte WhatsApp",
                    "ViabilizA+ Community & Support",
                    "Communauté & Support WhatsApp",
                  )}
                </p>
                <p className="text-[11px] text-slate-600">
                  {tri(
                    locale,
                    "Novidades, dicas bancárias e atendimento comercial",
                    "Bankable tips, updates & commercial support",
                    "Nouveautés, conseils bancaires et support commercial",
                  )}
                </p>
              </div>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2">
              <a
                href={WHATSAPP_GROUP_INVITE_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#047857] px-2.5 py-2 text-[11px] font-bold text-white transition hover:bg-[#065f46]"
              >
                <Users className="h-3.5 w-3.5" />
                <span>{tri(locale, "Grupo Oficial", "Official Group", "Groupe Officiel")}</span>
              </a>
              <a
                href={WHATSAPP_COMMERCIAL_URL}
                target="_blank"
                rel="noopener noreferrer"
                title={WHATSAPP_COMMERCIAL_PHONE}
                className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-2.5 py-2 text-[11px] font-bold text-emerald-900 transition hover:bg-emerald-50"
              >
                <MessageCircle className="h-3.5 w-3.5 text-[#047857]" />
                <span>{tri(locale, "Comercial", "Commercial", "Commercial")}</span>
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
