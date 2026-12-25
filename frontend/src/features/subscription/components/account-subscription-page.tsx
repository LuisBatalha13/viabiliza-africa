"use client";



import Link from "next/link";

import { useEffect, useState } from "react";

import { ArrowUpRight, Check, RefreshCw, X } from "lucide-react";
import { PageLoader } from "@/components/ui/spinner";

import { toast } from "sonner";



import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AppLocale } from "@/i18n";

import { ErpBillingPanel } from "@/features/subscription/components/erp-billing-panel";
import { PricingShell } from "@/features/subscription/components/pricing-shell";

import { subscriptionApi } from "@/lib/api/subscription-api";
import { getPlanDescription, getPlanDisplayName } from "@/lib/data/pricing-plans";

import { ApiError } from "@/lib/api/http-client";

import type { MySubscriptionResponse, PlanCapabilities } from "@/lib/types/subscription";



function UsageBar({

  label,

  used,

  limit,

}: {

  label: string;

  used: number;

  limit: number | null | undefined;

}) {

  const pct =

    limit != null && limit > 0 ? Math.min(100, (used / limit) * 100) : null;



  return (

    <div className="rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-5">

      <div className="flex justify-between text-sm">

        <span className="font-medium text-zinc-700">{label}</span>

        <span className="font-bold text-zinc-900">

          {used}

          {limit != null ? ` / ${limit}` : " / ∞"}

        </span>

      </div>

      {pct != null ? (

        <div className="mt-3 h-2 overflow-hidden rounded-full bg-zinc-100">

          <div

            className="h-full rounded-full bg-emerald-700 transition-[width,background-color,opacity]"

            style={{ width: `${pct}%` }}

          />

        </div>

      ) : null}

    </div>

  );

}



function CapabilityRow({

  label,

  enabled,

  detail,

}: {

  label: string;

  enabled: boolean;

  detail?: string;

}) {

  return (

    <li className="flex items-start gap-2.5 text-sm text-zinc-600">

      {enabled ? (

        <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />

      ) : (

        <X className="mt-0.5 h-4 w-4 shrink-0 text-red-500" />

      )}

      <span>

        {label}

        {detail ? <span className="text-zinc-400"> — {detail}</span> : null}

      </span>

    </li>

  );

}



function translateLimitLabel(val: string | null | undefined, locale: AppLocale): string {
  const raw = (val ?? "").trim();
  if (!raw) return "—";
  if (raw.toLowerCase() === "ilimitado") return tri(locale, "Ilimitado", "Unlimited", "Illimité");
  return raw;
}

function translateSlaLabel(val: string | null | undefined, locale: AppLocale): string {
  const raw = (val ?? "").trim();
  if (!raw) return "—";
  const low = raw.toLowerCase();
  if (low === "prioritário (24h)") return tri(locale, "Prioritário (24h)", "Priority (24h)", "Prioritaire (24h)");
  if (low === "dedicado (4h)") return tri(locale, "Dedicado (4h)", "Dedicated (4h)", "Dédié (4h)");
  if (low === "prioritário") return tri(locale, "Prioritário", "Priority", "Prioritaire");
  if (low === "email (48h)") return tri(locale, "Email (48h)", "Email (48h)", "E-mail (48h)");
  return raw;
}

function buildCapabilityRows(cap: PlanCapabilities, locale: AppLocale, intlLocale: string) {
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  return [
    {
      label: t3("Projectos activos", "Active projects", "Projets actifs"),
      enabled: true,
      detail: translateLimitLabel(cap.projects_limit_label, locale),
    },
    {
      label: t3("Ingestão automática / scraping", "Auto-ingestion / scraping", "Ingestion auto / scraping"),
      enabled: cap.auto_ingestion_enabled,
      detail: translateLimitLabel(cap.scraping_limit_label, locale),
    },
    {
      label: "Monte Carlo",
      enabled: cap.monte_carlo_enabled,
      detail: `${t3("até", "up to", "jusqu'à")} ${cap.monte_carlo_iterations_limit.toLocaleString(intlLocale)} ${t3("iterações", "iterations", "itérations")}`,
    },
    { label: t3("Análise de sensibilidade", "Sensitivity analysis", "Analyse de sensibilité"), enabled: cap.sensitivity_enabled },
    { label: t3("Relatório internacional", "International report", "Rapport international"), enabled: cap.reports_international },
    { label: t3("Relatório BFA", "BFA report", "Rapport BFA"), enabled: cap.reports_bfa },
    { label: t3("Relatório BDA", "BDA report", "Rapport BDA"), enabled: cap.reports_bda },
    { label: t3("Relatório AIPEX", "AIPEX report", "Rapport AIPEX"), enabled: cap.reports_aipex },
    { label: t3("API bancária", "Banking API", "API bancaire"), enabled: cap.bank_api_enabled },
    {
      label: t3("Análise ESG", "ESG analysis", "Analyse ESG"),
      enabled: cap.esg_enabled,
      detail: cap.esg_advanced_enabled
        ? t3("Avançada", "Advanced", "Avancée")
        : cap.esg_enabled
          ? t3("Básica", "Basic", "Basique")
          : undefined,
    },
    { label: "Digital Twin", enabled: cap.digital_twin_enabled },
    { label: t3("SROI / impacto social", "SROI / social impact", "SROI / impact social"), enabled: cap.sroi_enabled },
    {
      label: t3("ERP de facturação (API)", "Billing ERP (API)", "ERP de facturation (API)"),
      enabled: Boolean(cap.erp_billing_integration),
      detail: cap.erp_auto_fiscal_invoice
        ? t3("Factura auto (Business+)", "Auto invoice (Business+)", "Facturation auto (Business+)")
        : t3("Manual / export AGT", "Manual / AGT export", "Manuel / export AGT"),
    },
    {
      label: t3("Utilizadores na equipa", "Team members", "Membres d'équipe"),
      enabled: true,
      detail: translateLimitLabel(cap.team_members_limit_label, locale),
    },
    {
      label: t3("Suporte", "Support", "Assistance"),
      enabled: true,
      detail: translateSlaLabel(cap.support_sla, locale),
    },
  ];
}

export function AccountSubscriptionPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [data, setData] = useState<MySubscriptionResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const sub = await subscriptionApi.getMySubscription();
      setData(sub);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar assinatura", "Failed to load subscription", "Échec du chargement de l'abonnement"));
    } finally {
      setLoading(false);
    }
  };



  useEffect(() => {
    if (authLoading) return;
    if (isAuthenticated) {
      void load();
    } else {
      setLoading(false);
    }
  }, [authLoading, isAuthenticated]);



  if (authLoading || loading) {

    return (

      <PricingShell isAuthenticated>

        <PageLoader layout="section" />

      </PricingShell>

    );

  }



  const plan = data?.plan;

  const usage = data?.usage;

  const subscription = data?.subscription;

  const capabilities = data?.capabilities;

  const capabilityRows = capabilities ? buildCapabilityRows(capabilities, locale, intlLocale) : [];

  return (
    <PricingShell isAuthenticated>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="font-display tracking-[-0.02em] text-3xl font-bold text-[#0a1a2e]">
            {t3("Minha assinatura", "My subscription", "Mon abonnement")}
          </h1>
          <p className="mt-2 text-zinc-600">
            {t3(
              "Limites e funcionalidades do seu plano — alinhados com a página de preços",
              "Plan limits and capabilities aligned with the pricing catalog",
              "Limites et fonctionnalités de votre offre — alignées sur la grille tarifaire",
            )}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="inline-flex items-center gap-2 rounded-xl border border-zinc-200 px-4 py-2 text-sm font-medium text-zinc-700 hover:bg-zinc-50"
        >
          <RefreshCw className="h-4 w-4" />
          {t3("Actualizar", "Refresh", "Actualiser")}
        </button>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-zinc-200 bg-[#111715]/95 backdrop-blur-2xl p-6 text-white shadow-lg">
          <p className="text-xs font-semibold uppercase tracking-widest text-white/60">
            {t3("Plano actual", "Current plan", "Offre actuelle")}
          </p>
          <p className="mt-2 font-display tracking-[-0.02em] text-3xl font-bold">
            {plan?.emoji ? `${plan.emoji} ` : ""}
            {plan ? getPlanDisplayName(plan, locale) : "—"}
          </p>
          <p className="mt-2 text-sm text-white/70">
            {plan ? getPlanDescription(plan as never, locale) : ""}
          </p>
          {capabilities?.support_sla ? (
            <p className="mt-3 text-xs text-white/60">SLA: {translateSlaLabel(capabilities.support_sla, locale)}</p>
          ) : null}
          {subscription?.ends_at ? (
            <p className="mt-2 text-xs text-white/50">
              {t3("Renovação:", "Renewal:", "Renouvellement :")} {new Date(subscription.ends_at).toLocaleDateString(intlLocale)}
            </p>
          ) : null}
          <Link
            href="/planos"
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#c6a43f] px-5 py-2.5 text-sm font-bold text-white transition hover:bg-[#a8892e]"
          >
            {t3("Alterar plano", "Change plan", "Changer d'offre")}
            <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="space-y-4">
          <UsageBar
            label={t3("Projectos activos", "Active projects", "Projets actifs")}
            used={usage?.projects_count ?? 0}
            limit={usage?.projects_limit}
          />
          <UsageBar
            label={t3("Scraping / ingestão automática (este mês)", "Scraping / auto-ingestion (this month)", "Scraping / ingestion auto (ce mois)")}
            used={usage?.scraping_items_this_month ?? 0}
            limit={
              capabilities?.scraping_enabled ? usage?.scraping_items_limit : 0
            }
          />
          <UsageBar
            label={t3("Colaboradores na equipa", "Team collaborators", "Collaborateurs de l'équipe")}
            used={usage?.collaborators_count ?? 0}
            limit={
              usage?.team_members_limit != null
                ? Math.max(0, usage.team_members_limit - 1)
                : null
            }
          />
        </div>
      </div>

      {capabilities ? (
        <div className="mt-8 rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-6 shadow-sm">
          <h2 className="font-display tracking-[-0.02em] text-lg font-bold text-[#0a1a2e]">
            {t3("Funcionalidades incluídas", "Included features", "Fonctionnalités incluses")}
          </h2>
          <p className="mt-1 text-sm text-zinc-500">
            {(() => {
              const pName = getPlanDisplayName({ code: capabilities.plan_code, name: capabilities.plan_name }, locale);
              return t3(
                `O que o sistema permite com o plano «${pName}»`,
                `Capabilities enabled under the "${pName}" plan`,
                `Capacités incluses dans l'offre « ${pName} »`,
              );
            })()}
          </p>

          <ul className="mt-5 grid gap-2 sm:grid-cols-2">

            {capabilityRows.map((row) => (

              <CapabilityRow

                key={row.label}

                label={row.label}

                enabled={row.enabled}

                detail={row.detail}

              />

            ))}

          </ul>

        </div>

      ) : null}

      <div className="mt-8">
        <ErpBillingPanel capabilities={capabilities ?? null} />
      </div>

    </PricingShell>

  );

}


