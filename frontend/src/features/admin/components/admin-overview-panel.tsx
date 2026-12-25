"use client";

import {
  AlertTriangle,
  Building2,
  CalendarCheck2,
  CheckCircle2,
  Clock,
  CreditCard,
  Megaphone,
  ScrollText,
  Users,
  Wallet,
  XCircle,
} from "lucide-react";

import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AdminTabId } from "@/features/admin/components/admin-settings-hub";
import type { CommandCenterOverview } from "@/lib/api/command-center-api";
import type { AdminBillingOverview } from "@/lib/types/admin";
import { cn } from "@/lib/utils/cn";

type Props = {
  overview: AdminBillingOverview;
  commandOverview?: CommandCenterOverview | null;
  selectedCountry?: string;
  onNavigate: (tab: AdminTabId) => void;
};

export function AdminOverviewPanel({ overview, commandOverview, selectedCountry = "ALL", onNavigate }: Props) {
  const { locale, formatMoney } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const { subscriptions: subs, payments, system } = overview;

  const kpis = [
    {
      label: t3("Utilizadores", "Total users", "Utilisateurs"),
      value: String(overview.users_total),
      icon: Users,
      color: "text-blue-600 bg-blue-50",
      tab: "clients" as AdminTabId,
    },
    {
      label: t3("Subscrições activas", "Active subscriptions", "Abonnements actifs"),
      value: String(subs.active),
      icon: CheckCircle2,
      color: "text-emerald-600 bg-emerald-50",
      tab: "subscriptions" as AdminTabId,
    },
    {
      label: t3("Expiram em 7 dias", "Expiring in 7 days", "Expirent sous 7 jours"),
      value: String(subs.expiring_7_days),
      icon: AlertTriangle,
      color: "text-amber-600 bg-amber-50",
      tab: "subscriptions" as AdminTabId,
    },
    {
      label: t3("Expiradas / canceladas", "Expired / cancelled", "Expirés / annulés"),
      value: String(subs.expired + subs.cancelled),
      icon: XCircle,
      color: "text-rose-600 bg-rose-50",
      tab: "subscriptions" as AdminTabId,
    },
    {
      label: t3("Pagamentos pendentes", "Pending payments", "Paiements en attente"),
      value: String(payments.pending_count),
      icon: Clock,
      color: "text-orange-600 bg-orange-50",
      tab: "payments" as AdminTabId,
    },
    {
      label: t3("Pagos (total)", "Paid (total)", "Payés (total)"),
      value: formatMoney(Number(payments.paid_total_amount), payments.paid_currency),
      icon: Wallet,
      color: "text-teal-600 bg-teal-50",
      tab: "payments" as AdminTabId,
    },
    {
      label: t3("Pagos este mês", "Paid this month", "Payés ce mois-ci"),
      value: formatMoney(Number(payments.paid_this_month_amount), payments.paid_currency),
      sub: `${payments.paid_this_month_count} ${t3("transacções", "transactions", "transactions")}`,
      icon: CreditCard,
      color: "text-emerald-700 bg-emerald-50",
      tab: "payments" as AdminTabId,
    },
    {
      label: t3("Pagamentos falhados", "Failed payments", "Paiements échoués"),
      value: String(payments.failed_count),
      icon: XCircle,
      color: "text-zinc-600 bg-zinc-100",
      tab: "payments" as AdminTabId,
    },
  ];

  const systemCards = [
    {
      label: t3("Marketing e Relações", "Marketing & Relations", "Marketing & Relations"),
      value: "Summit 2028",
      tab: "marketing" as AdminTabId,
      highlight: true,
    },
    { label: t3("Planos", "Plans", "Plans"), value: system.subscription_plans, tab: "plans" as AdminTabId },
    {
      label: t3("Promoções", "Promotions", "Promotions"),
      value: t3("Campanha", "Campaign", "Campagne"),
      tab: "promotions" as AdminTabId,
      highlight: true,
    },
    { label: t3("Integrações", "Integrations", "Intégrations"), value: system.integrations, tab: "integrations" as AdminTabId },
    { label: t3("Fontes scraping", "Scraping sources", "Sources de scraping"), value: system.scraping_sources, tab: "scraping" as AdminTabId },
    { label: t3("Templates", "Budget templates", "Modèles"), value: system.budget_templates, tab: "templates" as AdminTabId },
    { label: t3("Auditoria", "Audit records", "Audit"), value: system.audit_records, tab: "audit" as AdminTabId },
  ];

  return (
    <div className="space-y-6">
      {commandOverview ? (
        <Card className="border-[#0B2265]/20 bg-gradient-to-r from-[#0B2265]/[0.03] to-teal-50/40 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Building2 className="h-4 w-4 text-[#0B2265]" />
              <h2 className="text-sm font-bold text-[#0B2265]">
                {t3(
                  `Command Center Regional — Escopo: ${selectedCountry}`,
                  `Regional Command Center — Scope: ${selectedCountry}`,
                  `Centre de Commandement — Pays : ${selectedCountry}`,
                )}
              </h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigate("partnerships_agenda")}
              className="inline-flex items-center gap-1 rounded-lg bg-[#0B2265] px-3 py-1 text-xs font-semibold text-white hover:opacity-95"
            >
              <CalendarCheck2 className="h-3.5 w-3.5" />
              {t3("Abrir Agenda Gantt", "Open Gantt Agenda", "Ouvrir Gantt")}
            </button>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <button
              type="button"
              onClick={() => onNavigate("partnerships_agenda")}
              className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3 text-left hover:border-[#0B2265]"
            >
              <p className="text-xs text-slate-500">{t3("Instituições Parceiras", "Partner Institutions", "Institutions Partenaires")}</p>
              <p className="mt-1 text-xl font-bold text-slate-900">{commandOverview.partnerships.total}</p>
              <p className="text-[11px] text-teal-700">
                {commandOverview.partnerships.active_feed_count} {t3("no Feed Público", "on Public Feed", "sur Feed Public")}
              </p>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("partnerships_agenda")}
              className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3 text-left hover:border-[#0B2265]"
            >
              <p className="text-xs text-slate-500">{t3("Agenda Gantt & Encontros", "Gantt Meetings", "Agenda & Réunions")}</p>
              <p className="mt-1 text-xl font-bold text-slate-900">
                {commandOverview.agenda.confirmed_count} / {commandOverview.agenda.total}
              </p>
              <p className="text-[11px] text-amber-700">
                {commandOverview.agenda.unconfirmed_count} {t3("pendentes / desconfirm.", "awaiting / unconf.", "en attente")}
              </p>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("internal_finance")}
              className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3 text-left transition hover:border-[#0B2265]"
            >
              <p className="text-xs text-slate-500">{t3("Custos Internos (USD)", "Internal OPEX (USD)", "Charges Internes (USD)")}</p>
              <p className="mt-1 text-xl font-bold text-slate-900">
                ${(commandOverview.internal_finance.paid_expenses_usd + commandOverview.internal_finance.approved_expenses_usd).toLocaleString()}
              </p>
              <p className="text-[11px] text-slate-500">
                +${commandOverview.internal_finance.pending_expenses_usd.toLocaleString()} {t3("pendente", "pending", "en attente")}
              </p>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("hr")}
              className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3 text-left transition hover:border-[#0B2265]"
            >
              <p className="text-xs text-slate-500">{t3("Equipa RH Activa", "Active HR Staff", "Équipe RH Active")}</p>
              <p className="mt-1 text-xl font-bold text-slate-900">{commandOverview.hr.active_headcount}</p>
              <p className="text-[11px] text-slate-500">
                ${commandOverview.hr.monthly_payroll_usd.toLocaleString()}/{t3("mês", "mo", "mois")}
              </p>
            </button>
          </div>
          {commandOverview.agenda.upcoming_alerts.length > 0 ? (
            <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <strong>{t3("Próximo alerta de agenda:", "Next agenda alert:", "Prochaine alerte :")}</strong>{" "}
              {commandOverview.agenda.upcoming_alerts[0].institution_acronym || commandOverview.agenda.upcoming_alerts[0].institution_name} —{" "}
              {commandOverview.agenda.upcoming_alerts[0].title} ({commandOverview.agenda.upcoming_alerts[0].start_date})
            </div>
          ) : null}
        </Card>
      ) : null}

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <button
              key={kpi.label}
              type="button"
              onClick={() => onNavigate(kpi.tab)}
              className="rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 text-left transition hover:border-teal-200 hover:shadow-md"
            >
              <div className="flex items-start justify-between gap-2">
                <span className={cn("rounded-xl p-2.5", kpi.color)}>
                  <Icon className="h-5 w-5" />
                </span>
              </div>
              <p className="mt-3 text-2xl font-bold text-zinc-900">{kpi.value}</p>
              <p className="text-sm font-medium text-zinc-600">{kpi.label}</p>
              {"sub" in kpi && kpi.sub ? <p className="text-xs text-zinc-400">{kpi.sub}</p> : null}
            </button>
          );
        })}
      </div>

      <Card>
        <div className="mb-4 flex items-center gap-2">
          <ScrollText className="h-5 w-5 text-teal-600" />
          <h2 className="text-lg font-semibold">{t3("Recursos do sistema", "System resources", "Ressources du système")}</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {systemCards.map((item) => (
            <button
              key={item.label}
              type="button"
              onClick={() => onNavigate(item.tab)}
              className={cn(
                "rounded-xl border px-4 py-3 text-left transition",
                "highlight" in item && item.highlight
                  ? "border-[#B45309]/40 bg-gradient-to-br from-amber-50 to-teal-50 hover:border-[#B45309]"
                  : "border-zinc-200 bg-zinc-50/60 hover:border-teal-200 hover:bg-teal-50/40",
              )}
            >
              {"highlight" in item && item.highlight ? (
                <Megaphone className="mb-1 h-4 w-4 text-[#B45309]" />
              ) : null}
              <p className="text-2xl font-bold text-zinc-900">{item.value}</p>
              <p className="text-sm text-zinc-600">{item.label}</p>
            </button>
          ))}
        </div>
      </Card>

      {(subs.expiring_7_days > 0 || payments.pending_count > 0) && (
        <Card className="border-amber-200 bg-amber-50/50">
          <h3 className="font-semibold text-amber-900">
            {t3("Acção necessária", "Attention required", "Action requise")}
          </h3>
          <ul className="mt-2 space-y-1 text-sm text-amber-800">
            {subs.expiring_7_days > 0 ? (
              <li>
                • {subs.expiring_7_days}{" "}
                {t3(
                  "subscrição(ões) expiram em 7 dias",
                  "subscription(s) expire within 7 days",
                  "abonnement(s) expirent sous 7 jours",
                )}
              </li>
            ) : null}
            {payments.pending_count > 0 ? (
              <li>
                • {payments.pending_count}{" "}
                {t3(
                  "pagamento(s) pendente(s) aguardam confirmação",
                  "pending payment(s) awaiting confirmation",
                  "paiement(s) en attente de confirmation",
                )}
              </li>
            ) : null}
          </ul>
        </Card>
      )}

      {overview.subscribers_by_plan && overview.subscribers_by_plan.length > 0 ? (
        <Card>
          <h2 className="mb-4 text-lg font-semibold">
            {t3("Clientes por plano", "Clients by plan", "Clients par plan")}
          </h2>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {overview.subscribers_by_plan.map((plan) => (
              <button
                key={plan.plan_code}
                type="button"
                onClick={() => onNavigate("plans")}
                className="rounded-xl border border-zinc-200 bg-zinc-50/80 px-4 py-3 text-left transition hover:border-teal-200 hover:bg-teal-50/40"
              >
                <p className="font-semibold text-zinc-900">
                  {plan.emoji ? `${plan.emoji} ` : ""}{plan.plan_name}
                </p>
                <p className="text-2xl font-bold text-teal-700">{plan.active_subscribers}</p>
                <p className="text-xs text-zinc-500">
                  {t3("clientes activos", "active clients", "clients actifs")} · {plan.total_subscriptions}{" "}
                  {t3("total", "total", "au total")}
                </p>
              </button>
            ))}
          </div>
        </Card>
      ) : null}

      {overview.recent_payments && overview.recent_payments.length > 0 ? (
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">
              {t3("Pagamentos recentes", "Recent payments", "Paiements récents")}
            </h2>
            <button type="button" onClick={() => onNavigate("payments")} className="text-sm font-semibold text-teal-700 hover:underline">
              {t3("Ver todos", "View all", "Voir tout")}
            </button>
          </div>
          <div className="space-y-2">
            {overview.recent_payments.map((p) => (
              <div key={p.id} className="flex items-center justify-between rounded-lg border border-zinc-100 px-3 py-2 text-sm">
                <div>
                  <p className="font-medium">{p.user_name ?? p.user_email ?? p.user_id}</p>
                  <p className="text-xs text-zinc-500">{p.plan_code} · {p.status}</p>
                </div>
                <p className="font-semibold text-teal-700">{formatMoney(Number(p.amount), p.currency)}</p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
