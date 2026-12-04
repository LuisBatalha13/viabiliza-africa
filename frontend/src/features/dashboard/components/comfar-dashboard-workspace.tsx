"use client";

import Link from "next/link";
import { useState } from "react";
import {
  BookOpenCheck,
  Briefcase,
  CandlestickChart,
  ChevronDown,
  ChevronUp,
  CircleDollarSign,
  FileEdit,
  FolderOpen,
  Globe2,
  IdCard,
  Landmark,
  LogOut,
  Network,
  Palette,
  PlusSquare,
  Settings,
  ShieldCheck,
  TrendingUp,
  Wrench,
  type LucideIcon,
} from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { THEME_OPTIONS, useTheme } from "@/components/providers/theme-provider";
import type { DashboardAlert, DashboardMetrics } from "@/features/dashboard/lib/dashboard-analytics";
import type { User } from "@/lib/types/auth";
import type { Project } from "@/lib/types/project";
import type { MySubscriptionResponse } from "@/lib/types/subscription";

interface TileDef {
  id: string;
  labelPt: string;
  labelEn: string;
  href?: string;
  onClick?: () => void;
  icon: LucideIcon;
  variant?: "default" | "accent";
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
  onLogout: () => void | Promise<void>;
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
  onLogout,
}: ComfarDashboardWorkspaceProps) {
  const { locale, intlLocale, currency } = useI18n();
  const { theme, setTheme } = useTheme();
  const isEn = locale === "en";
  const isOffice = user?.role === "financial" || isAdmin;

  const [statsOpen, setStatsOpen] = useState(true);
  const [newsOpen, setNewsOpen] = useState(true);

  const tiles: TileDef[] = [
    ...(canCreate
      ? [
          {
            id: "create-project",
            labelPt: "Criar Projeto",
            labelEn: "Create Project",
            href: "/projects/new",
            icon: PlusSquare,
          },
        ]
      : []),
    {
      id: "open-project",
      labelPt: "Abrir Projeto",
      labelEn: "Open Project",
      href: recentProjects[0] ? `/projects/${recentProjects[0].id}` : "/projects",
      icon: FileEdit,
    },
    {
      id: "my-projects",
      labelPt: "Meus Projetos",
      labelEn: "My Projects",
      href: "/projects",
      icon: FolderOpen,
    },
    ...(isOffice
      ? [
          {
            id: "my-office",
            labelPt: "Meu Escritório",
            labelEn: "Office & Clients",
            href: "/escritorio",
            icon: Briefcase,
          },
        ]
      : []),
    {
      id: "my-profile",
      labelPt: "Meu Perfil",
      labelEn: "My Profile",
      href: "/conta/assinatura",
      icon: IdCard,
    },
    {
      id: "subscriptions",
      labelPt: "Subscrições",
      labelEn: "My Subscriptions",
      href: "/planos",
      icon: CircleDollarSign,
    },
    {
      id: "ipo-valuation",
      labelPt: "IPO & Valuation",
      labelEn: "IPO & Valuation",
      href: "/ipo",
      icon: TrendingUp,
    },
    {
      id: "markets-aeo",
      labelPt: "Mercados & AEO",
      labelEn: "Markets & AEO",
      href: "/mercados",
      icon: CandlestickChart,
    },
    {
      id: "validation-lab",
      labelPt: "Validation Lab",
      labelEn: "Validation Lab",
      href: "/academia?tab=validation-lab",
      icon: ShieldCheck,
    },
    {
      id: "academia",
      labelPt: "Manual Academia",
      labelEn: "Reference Manual",
      href: "/academia",
      icon: BookOpenCheck,
    },
    {
      id: "connect",
      labelPt: "ViabilizA+ Connect",
      labelEn: "Connect & Prices",
      href: "/connect",
      icon: Network,
    },
    {
      id: "imports",
      labelPt: "Importações",
      labelEn: "Comex Imports",
      href: "/importacoes",
      icon: Globe2,
    },
    ...(isOffice
      ? [
          {
            id: "financier",
            labelPt: "Portal Financiador",
            labelEn: "Financier Portal",
            href: "/financiador",
            icon: Landmark,
          },
        ]
      : []),
    ...(isAdmin
      ? [
          {
            id: "admin",
            labelPt: "Consola Admin",
            labelEn: "Admin Settings",
            href: "/admin",
            icon: Settings,
          },
        ]
      : []),
    {
      id: "logout",
      labelPt: "Sair",
      labelEn: "Logout",
      icon: LogOut,
      variant: "accent",
      onClick: () => void onLogout(),
    },
  ];

  const remainingProjects =
    subscription?.plan?.max_projects && subscription.plan.max_projects > 0
      ? Math.max(0, subscription.plan.max_projects - projectsTotal)
      : "∞";

  const lastProject = recentProjects[0];
  const formattedInvestment = new Intl.NumberFormat(intlLocale, {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(metrics.totalInvestment || 0);

  return (
    <div className="mx-auto max-w-[1260px] space-y-4">
      {/* COMFAR 4 Top Breadcrumb + Quick Color Theme Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-sm border border-[var(--border)] bg-[var(--card)] px-4 py-2.5 shadow-xs">
        <div className="flex items-center gap-2 text-xs font-semibold">
          <span className="opacity-75">Dashboard</span>
          <span className="opacity-50">&rarr;</span>
          <span className="text-[#E46C32] font-bold">
            {isEn ? "Workspace Grid (COMFAR Style)" : "Painel Quadrado (Estilo COMFAR 4)"}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <Palette className="h-3.5 w-3.5 opacity-75 mr-1" />
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setTheme(opt.id)}
                className={`inline-flex items-center gap-1.5 rounded-sm border px-2.5 py-1 text-[11px] font-bold transition ${
                  active
                    ? "border-amber-400 bg-slate-900 text-white shadow-xs"
                    : "border-slate-300/60 bg-white/80 text-slate-800 hover:bg-white"
                }`}
              >
                <span
                  className="h-2.5 w-2.5 rounded-xs border border-black/20"
                  style={{ backgroundColor: opt.bgSwatch }}
                />
                {opt.id === "comfar"
                  ? "COMFAR 4"
                  : opt.id === "ubuntu"
                    ? "Ubuntu"
                    : opt.id === "dark"
                      ? "Dark"
                      : isEn
                        ? "Light"
                        : "Claro"}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Split Grid: Left Square Tiles (7 cols) + Right Statistics/Updates (5 cols) */}
      <div className="grid gap-5 lg:grid-cols-12 items-start">
        {/* Left: COMFAR 4 Square Tile Grid */}
        <div className="lg:col-span-7">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
            {tiles.map((tile) => {
              const Icon = tile.icon;
              const isAccent = tile.variant === "accent";
              const baseStyle = isAccent
                ? {
                    backgroundColor: "var(--tile-accent)",
                    borderColor: "rgba(255,255,255,0.28)",
                  }
                : {
                    backgroundColor: "var(--tile-bg)",
                    borderColor: "var(--tile-border)",
                  };

              const inner = (
                <div
                  style={baseStyle}
                  className="group relative flex aspect-square flex-col justify-between rounded-sm border p-3.5 text-white shadow-sm transition duration-150 hover:-translate-y-0.5 hover:brightness-110"
                >
                  <div className="flex items-start justify-between">
                    <Icon className="h-7 w-7 stroke-[1.6] text-white/90 transition group-hover:scale-105" />
                  </div>
                  <div className="text-[12px] sm:text-[13px] font-semibold leading-snug tracking-tight text-white">
                    {isEn ? tile.labelEn : tile.labelPt}
                  </div>
                </div>
              );

              if (tile.onClick) {
                return (
                  <button key={tile.id} type="button" onClick={tile.onClick} className="text-left">
                    {inner}
                  </button>
                );
              }
              return (
                <Link key={tile.id} href={tile.href || "/dashboard"}>
                  {inner}
                </Link>
              );
            })}
          </div>
        </div>

        {/* Right: Stacked Statistics & News/Updates Panels */}
        <div className="space-y-4 lg:col-span-5">
          {/* Panel 1: Statistics */}
          <div className="va-light-surface overflow-hidden rounded-sm border border-slate-300/70 bg-white text-slate-900 shadow-sm">
            <button
              type="button"
              onClick={() => setStatsOpen((v) => !v)}
              style={{ backgroundColor: "var(--tile-bg)" }}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-bold tracking-wide text-white"
            >
              <span>{isEn ? "Statistics" : "Estatísticas do Portfólio"}</span>
              {statsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>

            {statsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="rounded-sm border border-slate-200 bg-slate-50/60 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {isEn ? "TOTAL PROJECTS" : "TOTAL PROJETOS"}
                    </div>
                    <div className="mt-1 text-lg font-bold text-[#0B4F6C]">{projectsTotal}</div>
                  </div>
                  <div className="rounded-sm border border-slate-200 bg-slate-50/60 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {isEn ? "REMAINING QUOTA" : "QUOTA DISPONÍVEL"}
                    </div>
                    <div className="mt-1 text-lg font-bold text-[#0B4F6C]">{remainingProjects}</div>
                  </div>
                  <div className="rounded-sm border border-slate-200 bg-slate-50/60 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {isEn ? "SUBSCRIPTION" : "SUBSCRIÇÃO"}
                    </div>
                    <div className="mt-1.5">
                      <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800">
                        {planName}
                      </span>
                    </div>
                  </div>
                  <div className="rounded-sm border border-slate-200 bg-slate-50/60 p-3">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                      {isEn ? "PORTFOLIO CAPEX" : "INVESTIMENTO GLOBAL"}
                    </div>
                    <div className="mt-1 text-base font-bold text-[#0B4F6C]">
                      {formattedInvestment} {currency}
                    </div>
                  </div>
                </div>

                <div className="rounded-sm border border-slate-200 bg-slate-50/60 p-3">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                    {isEn ? "LAST PROJECT UPDATED" : "ÚLTIMO PROJETO ATUALIZADO"}
                  </div>
                  {lastProject ? (
                    <Link
                      href={`/projects/${lastProject.id}`}
                      className="mt-1 block truncate text-xs font-bold text-[#0B4F6C] hover:underline"
                    >
                      {lastProject.company_name || lastProject.name} ({lastProject.sector_label})
                    </Link>
                  ) : (
                    <div className="mt-1 text-xs text-slate-500">
                      {isEn ? "No projects yet" : "Ainda sem projetos criados"}
                    </div>
                  )}
                </div>
              </div>
            ) : null}
          </div>

          {/* Panel 2: News, Validation & Alerts */}
          <div className="va-light-surface overflow-hidden rounded-sm border border-slate-300/70 bg-white text-slate-900 shadow-sm">
            <button
              type="button"
              onClick={() => setNewsOpen((v) => !v)}
              style={{ backgroundColor: "var(--tile-bg)" }}
              className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-bold tracking-wide text-white"
            >
              <span>{isEn ? "News & Updates" : "Novidades & Alertas"}</span>
              {newsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>

            {newsOpen ? (
              <div className="space-y-2.5 p-3.5">
                <div className="rounded-sm border border-slate-200 border-r-4 border-r-[#E46C32] bg-white p-3">
                  <div className="flex items-start gap-2.5">
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-orange-50 text-[#E46C32]">
                      <Wrench className="h-3.5 w-3.5" />
                    </div>
                    <div className="space-y-1">
                      <span className="inline-block rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                        Validation Lab
                      </span>
                      <p className="text-xs font-bold text-[#E46C32]">
                        {isEn
                          ? "Dual Validation Lab & Excel Audit Live"
                          : "Lab I & Lab II + Audit Excel (.xlsx) Disponíveis"}
                      </p>
                      <p className="text-[11px] leading-relaxed text-slate-600">
                        {isEn
                          ? "Validate DCF, Multiples, NAV, VC, NPV, IRR, MIRR, DSCR & Monte Carlo against Excel, Stata, R & EViews."
                          : "Audite os seus estudos contra Excel nativo (=NPV/=IRR/=MIRR), Stata, R, EViews e obtenha certificação Bronze a Platinum."}
                      </p>
                    </div>
                  </div>
                </div>

                {alerts.slice(0, 2).map((al) => (
                  <div key={al.id} className="rounded-sm border border-slate-200 bg-slate-50/60 p-2.5">
                    <div className="text-xs font-bold text-slate-800">{al.title}</div>
                    <div className="mt-0.5 text-[11px] text-slate-600">{al.message}</div>
                  </div>
                ))}

                <Link
                  href="/academia?tab=validation-lab"
                  className="block w-full rounded-sm border border-slate-300 bg-white py-2 text-center text-xs font-bold text-slate-800 transition hover:bg-slate-50"
                >
                  {isEn ? "Open Validation Lab & Updates" : "Abrir Validation Lab & Relatórios"}
                </Link>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
