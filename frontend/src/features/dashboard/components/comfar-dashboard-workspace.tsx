"use client";

import Link from "next/link";
import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpenText,
  Briefcase,
  Buildings,
  CaretDown,
  CaretUp,
  ChartLineUp,
  CurrencyCircleDollar,
  FolderOpen,
  GlobeHemisphereEast,
  Graph,
  Palette,
  Play,
  Plus,
  ShieldCheck,
  SlidersHorizontal,
  TrendUp,
  UsersThree,
  WhatsappLogo,
  Wrench,
  type Icon as PhosphorIcon,
} from "@phosphor-icons/react";

import { GlassIcon } from "@/components/ui/glass-icon";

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
  icon: PhosphorIcon;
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
      icon: ChartLineUp,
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
      icon: Graph,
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
      icon: TrendUp,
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
      icon: GlobeHemisphereEast,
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
      icon: BookOpenText,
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
      icon: CurrencyCircleDollar,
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
      {/* Top Bar: Clear Workspace Identity + Theme Switcher (Frosted Glass) */}
      <div className="va-glass-card flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        <div className="flex items-center gap-2 text-xs font-medium text-[#525B56]">
          <span>{tri(locale, "Início", "Home", "Accueil")}</span>
          <span className="opacity-40">&rsaquo;</span>
          <span className="font-semibold text-[#047857]">
            {tri(locale, "Painel de Estudos", "Studies Workspace", "Espace d'Études")}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <Palette className="mr-1 h-3.5 w-3.5 text-[#525B56]" weight="duotone" />
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setTheme(opt.id)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition-colors",
                  active
                    ? "border-[#047857] bg-[#047857] text-white"
                    : "va-header-pill border-black/[0.08] bg-white/80 text-[#525B56] hover:bg-white hover:text-[#111312]",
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

      {/* Action-First Hero Banner — Smoked Architectural Glass (Zero Neon / Zero Heavy Blue Gradient) */}
      <section className="relative overflow-hidden rounded-2xl border border-white/[0.10] bg-[#111715]/95 p-5 text-[#F3F6F4] shadow-[inset_0_1px_0_rgba(255,255,255,0.08),0_12px_32px_-12px_rgba(17,19,18,0.35)] backdrop-blur-2xl sm:p-6">
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 rounded-lg border border-white/[0.12] bg-white/[0.07] px-2.5 py-0.5 text-[11px] font-semibold text-[#D1E7DD]">
              <SlidersHorizontal className="h-3.5 w-3.5 text-[#6EE7B7]" weight="duotone" />
              <span>{planName}</span>
            </div>
            <h1 className="font-display text-xl font-semibold tracking-[-0.02em] text-white sm:text-2xl">
              {tri(
                locale,
                `Olá, ${firstName} — o que vamos viabilizar hoje?`,
                `Welcome back, ${firstName}`,
                `Bonjour ${firstName} — quel projet allons-nous évaluer aujourd'hui ?`,
              )}
            </h1>
            <p className="max-w-2xl text-xs leading-relaxed text-[#B7C4BE] sm:text-sm">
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
                className="inline-flex items-center gap-2 rounded-xl bg-[#047857] px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-[#065f46] sm:text-sm"
              >
                <Plus className="h-4 w-4" weight="bold" />
                <span>{tri(locale, "Novo Estudo de Viabilidade", "New Feasibility Study", "Nouvelle Étude de Faisabilité")}</span>
              </Link>
            ) : null}

            {lastProject ? (
              <Link
                href={`/projects/${lastProject.id}`}
                className="inline-flex items-center gap-2 rounded-xl border border-white/[0.14] bg-white/[0.07] px-4 py-2.5 text-xs font-semibold text-[#F3F6F4] backdrop-blur-md transition-colors hover:bg-white/[0.12] sm:text-sm"
              >
                <Play className="h-3.5 w-3.5 text-[#6EE7B7]" weight="duotone" />
                <span className="max-w-[180px] truncate">
                  {tri(locale, "Continuar:", "Resume:", "Reprendre :")} {lastProject.name}
                </span>
              </Link>
            ) : null}

            {isOffice ? (
              <Link
                href="/escritorio"
                className="inline-flex items-center gap-2 rounded-xl border border-white/[0.14] bg-white/[0.06] px-3.5 py-2.5 text-xs font-semibold text-[#E2E8F0] backdrop-blur-md transition-colors hover:bg-white/[0.12]"
              >
                <Briefcase className="h-4 w-4 text-[#D97706]" weight="duotone" />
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
          {/* Active Studies Card — Frosted Glass */}
          <section className="va-glass-card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-black/[0.08] px-4 py-3.5">
              <div>
                <h2 className="font-display text-sm font-semibold tracking-[-0.02em] text-[#111312] sm:text-base">
                  {tri(locale, "Os Seus Estudos Recentes", "Your Recent Studies", "Vos Études Récentes")}
                </h2>
                <p className="text-xs text-[#525B56]">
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
                className="inline-flex items-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/85 px-3 py-1.5 text-xs font-semibold text-[#111312] backdrop-blur-md transition-colors hover:bg-white"
              >
                <FolderOpen className="h-3.5 w-3.5 text-[#047857]" weight="duotone" />
                <span>{tri(locale, "Ver Todos os Projectos", "All Studies", "Toutes les Études")}</span>
                <ArrowUpRight className="h-3.5 w-3.5 text-[#6B7570]" />
              </Link>
            </div>

            {recentProjects.length === 0 ? (
              <div className="flex flex-col items-center px-6 py-10 text-center">
                <GlassIcon icon={Buildings} tone="emerald" size="lg" className="mb-3" />
                <p className="font-display text-sm font-semibold text-[#111312]">
                  {tri(
                    locale,
                    "Comece o seu primeiro estudo em 30 segundos",
                    "Start your first feasibility study",
                    "Lancez votre première étude en 30 secondes",
                  )}
                </p>
                <p className="mt-1 max-w-md text-xs text-[#525B56]">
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
                    className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#065f46]"
                  >
                    <Plus className="h-4 w-4" weight="bold" />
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
                      className="group flex flex-col justify-between rounded-xl border border-black/[0.08] bg-[#F7F9F8]/85 p-3.5 backdrop-blur-md transition-[transform,border-color,background-color] duration-200 hover:-translate-y-0.5 hover:border-[#047857]/40 hover:bg-white/95"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <h3 className="truncate font-display text-sm font-semibold tracking-[-0.015em] text-[#111312] group-hover:text-[#047857]">
                              {project.name}
                            </h3>
                            <p className="truncate text-[11px] text-[#525B56]">
                              {project.company_name || localizeProjectSector(project.sector, project.sector_label ?? project.sector, locale)}
                            </p>
                          </div>
                          <span className="shrink-0 rounded-lg border border-[#047857]/20 bg-[#ECFDF5] px-2 py-0.5 text-[10px] font-semibold text-[#047857]">
                            {tri(locale, prog.labelPt, prog.labelEn, prog.labelFr)}
                          </span>
                        </div>

                        <div className="mt-2.5 flex items-baseline justify-between gap-2">
                          <span className="font-mono text-sm font-semibold tabular-nums text-[#111312]">
                            {formatMoney(project.investment_amount, project.currency)}
                          </span>
                          <span className="truncate text-[11px] text-[#6B7570]">
                            {localizeProjectSector(project.sector, project.sector_label ?? project.sector, locale)}
                          </span>
                        </div>
                      </div>

                      <div className="mt-3 space-y-1.5">
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/[0.07]">
                          <div
                            className="h-full rounded-full bg-[#047857] transition-[width]"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <div className="flex items-center justify-between text-[11px] font-medium text-[#525B56]">
                          <span className="font-mono tabular-nums">
                            {tri(
                              locale,
                              `Passo ${prog.step} de ${prog.total}`,
                              `Step ${prog.step} of ${prog.total}`,
                              `Étape ${prog.step} sur ${prog.total}`,
                            )}
                          </span>
                          <span className="inline-flex items-center gap-1 font-semibold text-[#047857] transition-transform group-hover:translate-x-0.5">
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

          {/* Compact Ecosystem & Tools Grid — Frosted Glass */}
          <section className="va-glass-card overflow-hidden p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h2 className="font-display text-sm font-semibold tracking-[-0.02em] text-[#111312]">
                  {tri(
                    locale,
                    "Ecossistema & Ferramentas de Apoio",
                    "Market Data & Specialized Tools",
                    "Écosystème & Outils Spécialisés",
                  )}
                </h2>
                <p className="text-xs text-[#525B56]">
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
                    className="group flex items-start gap-3 rounded-xl border border-black/[0.08] bg-white/85 p-3 backdrop-blur-md transition-colors hover:border-[#047857]/40 hover:bg-white"
                  >
                    <GlassIcon
                      icon={Icon}
                      tone="slate"
                      size="sm"
                      className="shrink-0 transition-colors group-hover:border-[#047857]/25 group-hover:bg-[#ECFDF5] group-hover:text-[#047857]"
                    />
                    <div className="min-w-0">
                      <p className="truncate font-display text-xs font-semibold text-[#111312]">
                        {tri(locale, item.labelPt, item.labelEn, item.labelFr)}
                      </p>
                      <p className="mt-0.5 line-clamp-1 text-[11px] text-[#525B56]">
                        {tri(locale, item.hintPt, item.hintEn, item.hintFr)}
                      </p>
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>
        </div>

        {/* Right: Stacked Portfolio KPIs & News/Validation Lab — Smoked Frosted Glass */}
        <div className="space-y-4 lg:col-span-4">
          <div className="va-glass-card overflow-hidden">
            <button
              type="button"
              onClick={() => setStatsOpen((v) => !v)}
              className="flex w-full items-center justify-between border-b border-black/[0.08] bg-[#F7F9F8]/90 px-4 py-3 text-left font-display text-xs font-semibold tracking-[-0.01em] text-[#111312] backdrop-blur-md"
            >
              <span>{tri(locale, "Resumo do Portfólio", "Portfolio Summary", "Résumé du Portefeuille")}</span>
              {statsOpen ? <CaretUp className="h-4 w-4 text-[#525B56]" /> : <CaretDown className="h-4 w-4 text-[#525B56]" />}
            </button>

            {statsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="rounded-xl border border-black/[0.07] bg-white/85 p-3 backdrop-blur-md">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
                      {tri(locale, "TOTAL ESTUDOS", "TOTAL STUDIES", "TOTAL ÉTUDES")}
                    </div>
                    <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#111312]">{projectsTotal}</div>
                  </div>
                  <div className="rounded-xl border border-black/[0.07] bg-white/85 p-3 backdrop-blur-md">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
                      {tri(locale, "QUOTA DISPONÍVEL", "REMAINING QUOTA", "QUOTA RESTANT")}
                    </div>
                    <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#111312]">{remainingProjects}</div>
                  </div>
                  <div className="rounded-xl border border-black/[0.07] bg-white/85 p-3 backdrop-blur-md">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
                      {tri(locale, "SUBSCRIÇÃO", "PLAN", "ABONNEMENT")}
                    </div>
                    <div className="mt-1.5">
                      <span className="inline-block rounded-lg border border-[#047857]/20 bg-[#ECFDF5] px-2.5 py-0.5 text-[11px] font-semibold text-[#047857]">
                        {planName}
                      </span>
                    </div>
                  </div>
                  <div className="rounded-xl border border-black/[0.07] bg-white/85 p-3 backdrop-blur-md">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
                      {tri(locale, "INVESTIMENTO GLOBAL", "PORTFOLIO CAPEX", "CAPEX GLOBAL")}
                    </div>
                    <div className="mt-1 font-mono text-base font-bold tabular-nums text-[#047857]">
                      {formattedInvestment} {currency}
                    </div>
                  </div>
                </div>
              </div>
            ) : null}
          </div>

          <div className="va-glass-card overflow-hidden">
            <button
              type="button"
              onClick={() => setNewsOpen((v) => !v)}
              className="flex w-full items-center justify-between border-b border-black/[0.08] bg-[#F7F9F8]/90 px-4 py-3 text-left font-display text-xs font-semibold tracking-[-0.01em] text-[#111312] backdrop-blur-md"
            >
              <span>{tri(locale, "Qualidade & Alertas", "Quality & Alerts", "Qualité & Alertes")}</span>
              {newsOpen ? <CaretUp className="h-4 w-4 text-[#525B56]" /> : <CaretDown className="h-4 w-4 text-[#525B56]" />}
            </button>

            {newsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="rounded-xl border border-black/[0.08] bg-white/85 p-3 backdrop-blur-md">
                  <div className="flex items-start gap-2.5">
                    <GlassIcon icon={Wrench} tone="amber" size="sm" className="shrink-0" />
                    <div className="space-y-1">
                      <span className="inline-block rounded-md border border-black/[0.08] bg-[#F6F7F6] px-1.5 py-0.5 text-[10px] font-semibold text-[#525B56]">
                        Validation Lab
                      </span>
                      <p className="font-display text-xs font-semibold text-[#111312]">
                        {tri(
                          locale,
                          "Auditoria Excel (.xlsx), Stata, R & EViews",
                          "Dual Validation Lab & Excel Audit",
                          "Audit Excel (.xlsx), Stata, R & EViews",
                        )}
                      </p>
                      <p className="text-[11px] leading-relaxed text-[#525B56]">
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
                  <div key={al.id} className="rounded-xl border border-black/[0.07] bg-[#F7F9F8]/85 p-2.5 backdrop-blur-md">
                    <div className="text-xs font-semibold text-[#111312]">{al.title}</div>
                    <div className="mt-0.5 text-[11px] text-[#525B56]">{al.message}</div>
                  </div>
                ))}

                <Link
                  href="/academia?tab=validation-lab"
                  className="block w-full rounded-xl border border-black/[0.08] bg-white/90 py-2 text-center text-xs font-semibold text-[#111312] transition-colors hover:bg-white"
                >
                  {tri(locale, "Abrir Validation Lab", "Open Validation Lab", "Ouvrir Validation Lab")}
                </Link>
              </div>
            ) : null}
          </div>

          {/* Community & Commercial WhatsApp Card — Frosted Glass */}
          <div className="va-glass-card overflow-hidden p-3.5">
            <div className="flex items-center gap-2.5">
              <GlassIcon icon={WhatsappLogo} tone="emerald" size="sm" className="shrink-0" />
              <div>
                <p className="font-display text-xs font-semibold text-[#111312]">
                  {tri(
                    locale,
                    "Comunidade & Suporte WhatsApp",
                    "ViabilizA+ Community & Support",
                    "Communauté & Support WhatsApp",
                  )}
                </p>
                <p className="text-[11px] text-[#525B56]">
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
                className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#047857] px-2.5 py-2 text-[11px] font-semibold text-white transition-colors hover:bg-[#065f46]"
              >
                <UsersThree className="h-3.5 w-3.5" weight="duotone" />
                <span>{tri(locale, "Grupo Oficial", "Official Group", "Groupe Officiel")}</span>
              </a>
              <a
                href={WHATSAPP_COMMERCIAL_URL}
                target="_blank"
                rel="noopener noreferrer"
                title={WHATSAPP_COMMERCIAL_PHONE}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/85 px-2.5 py-2 text-[11px] font-semibold text-[#111312] transition-colors hover:bg-white"
              >
                <WhatsappLogo className="h-3.5 w-3.5 text-[#047857]" weight="duotone" />
                <span>{tri(locale, "Comercial", "Commercial", "Commercial")}</span>
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
