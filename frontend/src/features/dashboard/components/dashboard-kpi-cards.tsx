"use client";

import { Briefcase, ShareNetwork, Stack, TrendDown, TrendUp, Wallet } from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { GlassIcon } from "@/components/ui/glass-icon";
import { Sparkline } from "@/features/dashboard/components/sparkline";
import { type DashboardMetrics } from "@/features/dashboard/lib/dashboard-analytics";
import { useAnimatedNumber } from "@/hooks/use-animated-number";
import { useInView } from "@/hooks/use-in-view";

type DashboardKpiCardsProps = {
  metrics: DashboardMetrics;
  baseDelay?: number;
};

function TrendChip({ value }: { value: number | null }) {
  if (value == null || value === 0) return null;
  const up = value > 0;
  const Icon = up ? TrendUp : TrendDown;
  return (
    <span
      className={`va-badge-pop inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
        up ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
      }`}
    >
      <Icon weight="bold" className="h-2.5 w-2.5" />
      {up ? "+" : ""}
      {value}%
    </span>
  );
}

export function DashboardKpiCards({ metrics, baseDelay = 80 }: DashboardKpiCardsProps) {
  const { t, formatCompactMoney } = useI18n();
  const { ref, inView } = useInView();

  const animProjects = useAnimatedNumber(metrics.totalProjects, 1000, inView);
  const animInvestment = useAnimatedNumber(metrics.totalInvestment, 1400, inView);
  const animBudgets = useAnimatedNumber(metrics.approvedBudgets, 900, inView);
  const animShared = useAnimatedNumber(metrics.sharedProjects, 800, inView);

  const projectSpark = metrics.monthlyTrend.map((m) => m.projects);
  const investSpark = metrics.monthlyTrend.map((m) => m.investment);

  const cards = [
    {
      label: t("dashboard.totalProjects"),
      display: String(Math.round(animProjects)),
      sub: t("dashboard.kpi.projectsSub", { active: metrics.activeProjects }),
      icon: Briefcase,
      tone: "emerald" as const,
      spark: projectSpark,
      trend: metrics.projectsGrowthPct,
      delay: baseDelay,
    },
    {
      label: t("dashboard.kpi.investmentTotal"),
      display: formatCompactMoney(animInvestment),
      sub: t("dashboard.kpi.investmentSub", { currency: metrics.displayCurrency }),
      icon: Wallet,
      tone: "slate" as const,
      spark: investSpark,
      trend: metrics.investmentGrowthPct,
      delay: baseDelay + 70,
    },
    {
      label: t("dashboard.kpi.approvedBudgets"),
      display: String(Math.round(animBudgets)),
      sub: t("dashboard.kpi.budgetsSub", { drafts: metrics.draftProjects }),
      icon: Stack,
      tone: "emerald" as const,
      spark: investSpark.map((v, i) => (projectSpark[i] > 0 ? v / projectSpark[i] : 0)),
      trend: null,
      delay: baseDelay + 140,
    },
    {
      label: t("dashboard.sharedWithMe"),
      display: String(Math.round(animShared)),
      sub:
        metrics.planUsagePct != null
          ? t("dashboard.kpi.planUsage", { pct: metrics.planUsagePct })
          : t("dashboard.kpi.unlimitedPlan"),
      icon: ShareNetwork,
      tone: "slate" as const,
      spark: projectSpark,
      trend: null,
      delay: baseDelay + 210,
    },
  ];

  return (
    <div ref={ref} className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card) => (
          <article
            key={card.label}
            className="va-glass-card va-dash-enter group relative overflow-hidden rounded-2xl border border-black/[0.08] bg-white/88 p-4 backdrop-blur-md transition-[transform,box-shadow] duration-200 ease-out hover:-translate-y-0.5 hover:shadow-md"
            style={{ animationDelay: `${card.delay}ms` }}
          >
            <div className="relative flex items-start justify-between gap-2">
              <GlassIcon icon={card.icon} tone={card.tone} size="md" />
              <TrendChip value={card.trend} />
            </div>
            <p className="relative mt-3 text-2xl font-bold leading-none tabular-nums text-[var(--foreground)] va-count-glow">
              {card.display}
            </p>
            <p className="relative mt-1.5 truncate text-xs font-semibold text-[var(--foreground)]">{card.label}</p>
            <p className="relative mt-0.5 truncate text-[11px] text-[var(--muted)]">{card.sub}</p>
            <div className="relative mt-3 flex justify-end">
              <Sparkline data={card.spark} active={inView} />
            </div>
          </article>
      ))}
    </div>
  );
}
