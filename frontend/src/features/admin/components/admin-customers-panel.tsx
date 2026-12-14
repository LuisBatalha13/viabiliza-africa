"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ExternalLink, RefreshCw, UserCog } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { adminApi } from "@/lib/api/admin-api";
import { usersApi } from "@/lib/api/users-api";
import { ApiError } from "@/lib/api/http-client";
import type { AdminCustomer, AdminPlan } from "@/lib/types/admin";
import { cn } from "@/lib/utils/cn";
import { formatDateTime } from "@/lib/utils/format";

type Props = {
  plans: AdminPlan[];
  onChanged: () => void;
};

const STATUS_LABELS: Record<string, { pt: string; en: string; fr: string; className: string }> = {
  active: { pt: "Activo", en: "Active", fr: "Actif", className: "bg-emerald-100 text-emerald-700" },
  active_expiring: { pt: "Expira em breve", en: "Expiring soon", fr: "Expire bientôt", className: "bg-amber-100 text-amber-800" },
  payment_pending: { pt: "Pagamento pendente", en: "Payment pending", fr: "Paiement en attente", className: "bg-orange-100 text-orange-800" },
  expired: { pt: "Expirado", en: "Expired", fr: "Expiré", className: "bg-rose-100 text-rose-700" },
  trial: { pt: "Trial", en: "Trial", fr: "Essai", className: "bg-blue-100 text-blue-700" },
  no_subscription: { pt: "Sem subscrição", en: "No subscription", fr: "Sans abonnement", className: "bg-zinc-200 text-zinc-600" },
};

export function AdminCustomersPanel({ plans, onChanged }: Props) {
  const { locale, intlLocale, formatMoney } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);
  const [items, setItems] = useState<AdminCustomer[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<string>("all");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminApi.listCustomers({ limit: 200 });
      setItems(res.items ?? []);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao carregar clientes", "Failed to load clients", "Erreur lors du chargement des clients"),
      );
    } finally {
      setLoading(false);
    }
  }, [t3]);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = useMemo(() => {
    let list = items;
    if (filter !== "all") {
      list = list.filter((c) => c.billing_status === filter);
    }
    const q = search.trim().toLowerCase();
    if (!q) return list;
    return list.filter(
      (c) =>
        c.user.email.toLowerCase().includes(q) ||
        c.user.full_name.toLowerCase().includes(q) ||
        c.subscription?.plan?.name.toLowerCase().includes(q),
    );
  }, [items, search, filter]);

  async function toggleUserActive(customer: AdminCustomer) {
    try {
      await usersApi.update(customer.user.id, { is_active: !customer.user.is_active });
      toast.success(t3("Utilizador actualizado", "User updated", "Utilisateur mis à jour"));
      void load();
      onChanged();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha", "Update failed", "Échec de la mise à jour"));
    }
  }

  async function assignFreePlan(customer: AdminCustomer) {
    const freePlan = plans.find((p) => p.code === "free");
    if (!freePlan) {
      toast.error(
        t3(
          "Plano free não encontrado — sincronize o catálogo",
          "Free plan not found — sync catalog first",
          "Plan gratuit introuvable — synchronisez d'abord le catalogue",
        ),
      );
      return;
    }
    try {
      await adminApi.assignSubscription({ user_id: customer.user.id, plan_id: freePlan.id, status: "active" });
      toast.success(t3("Plano atribuído", "Plan assigned", "Plan attribué"));
      void load();
      onChanged();
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Falha ao atribuir", "Assign failed", "Échec de l'attribution"),
      );
    }
  }

  const filters = [
    { id: "all", label: t3("Todos", "All", "Tous") },
    { id: "active", label: t3("Activos", "Active", "Actifs") },
    { id: "payment_pending", label: t3("Pag. pendente", "Pending pay", "Paiement en attente") },
    { id: "active_expiring", label: t3("A expirar", "Expiring", "Expire bientôt") },
    { id: "expired", label: t3("Expirados", "Expired", "Expirés") },
    { id: "no_subscription", label: t3("Sem plano", "No plan", "Sans plan") },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">{t3("Clientes", "Clients", "Clients")}</h2>
          <p className="text-sm text-zinc-500">
            {t3(
              "Tudo o que acontece com os clientes em tempo real",
              "Everything happening with your customers in real time",
              "Tout ce qui se passe avec vos clients en temps réel",
            )}
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => { void load(); onChanged(); }}>
          <RefreshCw className="h-4 w-4" />
        </Button>
      </div>

      <div className="flex flex-wrap gap-2">
        {filters.map((f) => (
          <button
            key={f.id}
            type="button"
            onClick={() => setFilter(f.id)}
            className={cn(
              "rounded-full px-3 py-1 text-xs font-semibold transition",
              filter === f.id ? "bg-teal-600 text-white" : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200",
            )}
          >
            {f.label}
          </button>
        ))}
        <Input
          placeholder={t3("Pesquisar cliente...", "Search client...", "Rechercher un client...")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {loading ? (
        <PageLoader message={t3("A carregar clientes...", "Loading clients...", "Chargement des clients...")} />
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="min-w-full text-sm">
            <thead className="border-b border-zinc-200 bg-zinc-50 text-left text-xs uppercase tracking-wide text-zinc-500">
              <tr>
                <th className="px-4 py-3">{t3("Cliente", "Client", "Client")}</th>
                <th className="px-4 py-3">{t3("Plano", "Plan", "Plan")}</th>
                <th className="px-4 py-3">{t3("Facturação", "Billing", "Facturation")}</th>
                <th className="px-4 py-3">{t3("Último pagamento", "Last payment", "Dernier paiement")}</th>
                <th className="px-4 py-3">{t3("Projectos", "Projects", "Projets")}</th>
                <th className="px-4 py-3">{t3("Expira", "Expires", "Expire")}</th>
                <th className="px-4 py-3">{t3("Acções", "Actions", "Actions")}</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((customer) => {
                const status = STATUS_LABELS[customer.billing_status] ?? STATUS_LABELS.no_subscription;
                const sub = customer.subscription;
                const pay = customer.latest_payment;
                return (
                  <tr key={customer.user.id} className="border-b border-zinc-100 hover:bg-zinc-50/60">
                    <td className="px-4 py-3">
                      <p className="font-medium text-zinc-900">{customer.user.full_name}</p>
                      <p className="text-xs text-zinc-500">{customer.user.email}</p>
                      <p className="text-[10px] text-zinc-400">
                        {customer.user.role} · {customer.user.is_active ? t3("activo", "active", "actif") : t3("inactivo", "inactive", "inactif")}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      {sub?.plan ? (
                        <>
                          <p className="font-medium">{sub.plan.features?.emoji ? `${sub.plan.features.emoji} ` : ""}{sub.plan.name}</p>
                          <p className="text-xs text-zinc-500">{sub.plan.code}</p>
                        </>
                      ) : (
                        <span className="text-zinc-400">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className={cn("rounded-full px-2 py-0.5 text-xs font-semibold", status.className)}>
                        {t3(status.pt, status.en, status.fr)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {pay ? (
                        <>
                          <p className="font-medium">{formatMoney(Number(pay.amount), pay.currency)}</p>
                          <p className="text-xs capitalize text-zinc-500">{pay.status}</p>
                        </>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-4 py-3 font-semibold">{customer.projects_count}</td>
                    <td className="px-4 py-3">
                      {sub?.ends_at ? (
                        <span className={cn(sub.days_remaining != null && sub.days_remaining <= 7 && "font-bold text-rose-600")}>
                          {sub.days_remaining != null ? `${sub.days_remaining}${t3("d", "d", "j")}` : formatDateTime(sub.ends_at, intlLocale)}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        <Button size="sm" variant="outline" onClick={() => void toggleUserActive(customer)}>
                          <UserCog className="h-3.5 w-3.5" />
                        </Button>
                        {!sub ? (
                          <Button size="sm" variant="outline" onClick={() => void assignFreePlan(customer)}>
                            {t3("Gratuito", "Free", "Gratuit")}
                          </Button>
                        ) : null}
                        <Link href="/planos" target="_blank" className="inline-flex">
                          <Button size="sm" variant="outline">
                            <ExternalLink className="h-3.5 w-3.5" />
                          </Button>
                        </Link>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
