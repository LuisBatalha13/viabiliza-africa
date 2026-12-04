"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { BarChart2, ChevronDown, ChevronUp } from "lucide-react";
import { toast } from "sonner";

import { ComfarDashboardWorkspace } from "@/features/dashboard/components/comfar-dashboard-workspace";
import { DashboardRecentProjects } from "@/features/dashboard/components/dashboard-recent-projects";
import { DashboardViabilityPanel } from "@/features/dashboard/components/dashboard-viability-panel";
import { PageLoader } from "@/components/ui/spinner";
import { PlanLimitBanner } from "@/features/dashboard/components/plan-limit-banner";
import {
  buildDashboardAlerts,
  buildDashboardMetrics,
} from "@/features/dashboard/lib/dashboard-analytics";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiError } from "@/lib/api/http-client";
import { projectsApi } from "@/lib/api/projects-api";
import { subscriptionApi } from "@/lib/api/subscription-api";
import type { Project } from "@/lib/types/project";
import type { MySubscriptionResponse } from "@/lib/types/subscription";

export default function DashboardPage() {
  return (
    <Suspense fallback={<PageLoader layout="section" />}>
      <DashboardContent />
    </Suspense>
  );
}

function DashboardContent() {
  const { user, logout } = useAuth();
  const { t, intlLocale, currency, locale } = useI18n();
  const searchParams = useSearchParams();
  const isWelcome = searchParams.get("welcome") === "1";

  const [allProjects, setAllProjects] = useState<Project[]>([]);
  const [recentProjects, setRecentProjects] = useState<Project[]>([]);
  const [total, setTotal] = useState(0);
  const [subscription, setSubscription] = useState<MySubscriptionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAnalytics, setShowAnalytics] = useState(false);

  const canCreate = user?.role !== "bank";

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      try {
        const [analyticsRes, subscriptionRes] = await Promise.all([
          projectsApi.list({ limit: 50 }),
          subscriptionApi.getMySubscription().catch(() => null),
        ]);
        if (cancelled) return;
        setAllProjects(analyticsRes.items);
        setRecentProjects(analyticsRes.items.slice(0, 6));
        setTotal(analyticsRes.total);
        setSubscription(subscriptionRes);
      } catch (error) {
        if (!cancelled) {
          toast.error(error instanceof ApiError ? error.message : t("dashboard.loadError"));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [t]);

  const metrics = useMemo(
    () => buildDashboardMetrics(allProjects, subscription, intlLocale, currency),
    [allProjects, subscription, intlLocale, currency],
  );

  const alerts = useMemo(
    () => buildDashboardAlerts(allProjects, subscription, canCreate, t),
    [allProjects, subscription, canCreate, t],
  );

  const isAdmin = user?.role === "admin";
  const planName = isAdmin
    ? intlLocale.startsWith("en")
      ? "Administrator"
      : "Administrador"
    : subscription?.plan.name ?? t("onboarding.freePlan");

  if (loading) {
    return <PageLoader message={t("common.loadingDashboard")} layout="section" />;
  }

  return (
    <div className="mx-auto max-w-[1260px] space-y-4 pb-8">
      <ComfarDashboardWorkspace
        user={user}
        projectsTotal={total}
        metrics={metrics}
        recentProjects={recentProjects}
        subscription={subscription}
        planName={planName}
        alerts={alerts}
        canCreate={canCreate}
        isAdmin={isAdmin}
        onLogout={logout}
      />

      {subscription && !isAdmin ? <PlanLimitBanner subscription={subscription} /> : null}

      {/* Secção opcional expansível para gráficos detalhados e tabela de projetos recentes */}
      <div className="rounded-sm border border-[var(--border)] bg-[var(--card)] shadow-xs">
        <button
          type="button"
          onClick={() => setShowAnalytics((v) => !v)}
          className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-bold"
        >
          <span className="inline-flex items-center gap-2">
            <BarChart2 className="h-4 w-4 text-amber-400" />
            {locale === "en" || isWelcome
              ? "Executive Portfolio Charts & Recent Projects"
              : "Gráficos Executivos do Portfólio & Lista de Projetos"}
          </span>
          {showAnalytics ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        {showAnalytics ? (
          <div className="space-y-4 border-t border-[var(--border)] p-4">
            <DashboardViabilityPanel projects={allProjects} canCreate={canCreate} enterDelay={0} />
            <DashboardRecentProjects projects={recentProjects} canCreate={canCreate} total={total} enterDelay={0} />
          </div>
        ) : null}
      </div>
    </div>
  );
}
