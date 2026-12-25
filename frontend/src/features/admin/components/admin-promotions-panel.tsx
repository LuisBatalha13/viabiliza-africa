"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ExternalLink, Megaphone, RefreshCw, SlidersHorizontal, ToggleLeft, ToggleRight } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { useConfirmDialog } from "@/components/ui/confirm-modal";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { adminApi } from "@/lib/api/admin-api";
import { ApiError } from "@/lib/api/http-client";
import { formatAoa, periodLabel } from "@/lib/pricing/plan-price";
import { getPlanDisplayName } from "@/lib/data/pricing-plans";
import type { BillingPeriod } from "@/lib/types/subscription";
import type { AdminPromotionOverview } from "@/lib/types/admin";
import { cn } from "@/lib/utils/cn";

const DURATIONS = [3, 4, 5, 6] as const;

export function AdminPromotionsPanel() {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);
  const { confirmAction, confirmModalElement } = useConfirmDialog();
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [overview, setOverview] = useState<AdminPromotionOverview | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await adminApi.getPricingPromotionOverview();
      setOverview(data);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao carregar promoções", "Failed to load promotions", "Erreur lors du chargement des promotions"),
      );
      setOverview(null);
    } finally {
      setLoading(false);
    }
  }, [t3]);

  useEffect(() => {
    void load();
  }, [load]);

  async function activate(months: (typeof DURATIONS)[number]) {
    setActionLoading(true);
    try {
      const data = await adminApi.activatePricingPromotion(months);
      setOverview(data);
      toast.success(
        t3(
          `Campanha activa por ${months} meses`,
          `Campaign active for ${months} months`,
          `Campagne active pour ${months} mois`,
        ),
      );
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Falha ao activar", "Activation failed", "Échec de l'activation"),
      );
    } finally {
      setActionLoading(false);
    }
  }

  async function deactivate() {
    const confirmed = await confirmAction({
      message: t3("Terminar a campanha comercial?", "End the commercial campaign?", "Mettre fin à la campagne commerciale ?"),
      danger: true,
    });
    if (!confirmed) return;
    setActionLoading(true);
    try {
      const data = await adminApi.deactivatePricingPromotion();
      setOverview(data);
      toast.success(t3("Campanha terminada", "Campaign ended", "Campagne terminée"));
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha", "Failed", "Échec"));
    } finally {
      setActionLoading(false);
    }
  }

  if (loading) {
    return (
      <PageLoader
        message={t3("A carregar promoções...", "Loading promotions...", "Chargement des promotions...")}
      />
    );
  }

  if (!overview) {
    return (
      <Card className="p-8 text-center">
        <p className="text-sm text-zinc-600">
          {t3(
            "Não foi possível carregar promoções. Verifique o backend e a migration 025.",
            "Could not load promotion data. Check backend and migration 025.",
            "Impossible de charger les promotions. Vérifiez le backend et la migration 025.",
          )}
        </p>
        <Button className="mt-4" onClick={() => void load()}>
          {t3("Tentar novamente", "Retry", "Réessayer")}
        </Button>
      </Card>
    );
  }

  const { promotion, pricing_rules, matrix } = overview;
  const active = promotion.active;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#00777f]">
            {t3("Comercial", "Commercial", "Commercial")}
          </p>
          <h2 className="mt-1 flex items-center gap-2 text-xl font-bold text-[#011636]">
            <Megaphone className="h-6 w-6 text-[#B45309]" />
            {t3("Campanhas de preços", "Pricing campaigns", "Campagnes tarifaires")}
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-zinc-500">
            {locale === "pt"
              ? pricing_rules.description_pt
              : ((pricing_rules as { description_fr?: string }).description_fr && locale === "fr"
                  ? (pricing_rules as { description_fr?: string }).description_fr
                  : pricing_rules.description_en)}
          </p>
        </div>
        <div className="flex gap-2">
          <Link href="/planos" target="_blank">
            <Button variant="outline" size="sm">
              <ExternalLink className="h-4 w-4" />
              {t3("Ver /planos", "Public /planos", "Voir /planos")}
            </Button>
          </Link>
          <Button variant="outline" size="sm" onClick={() => void load()} disabled={actionLoading}>
            <RefreshCw className={cn("h-4 w-4", actionLoading && "animate-spin")} />
            {t3("Actualizar", "Refresh", "Actualiser")}
          </Button>
        </div>
      </div>

      <Card
        className={cn(
          "overflow-hidden border-2 p-0",
          active ? "border-[#B45309]/50" : "border-zinc-200",
        )}
      >
        <div
          className={cn(
            "px-6 py-5",
            active
              ? "bg-gradient-to-r from-[#fff8eb] via-white to-[#eef8f9]"
              : "bg-zinc-50",
          )}
        >
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {active ? (
                <ToggleRight className="h-10 w-10 text-[#00777f]" aria-hidden />
              ) : (
                <ToggleLeft className="h-10 w-10 text-zinc-400" aria-hidden />
              )}
              <div>
                <p className="text-lg font-bold text-[#011636]">
                  {active
                    ? t3("Campanha activa", "Campaign active", "Campagne active")
                    : t3("Campanha inactiva", "Campaign inactive", "Campagne inactive")}
                </p>
                <p className="text-sm text-zinc-600">
                  {active ? (
                    <>
                      −{promotion.discount_pct ?? 20}% ·{" "}
                      {promotion.duration_months
                        ? t3(
                            `${promotion.duration_months} meses`,
                            `${promotion.duration_months} months`,
                            `${promotion.duration_months} mois`,
                          )
                        : null}
                      {promotion.ends_at ? (
                        <>
                          {" "}
                          · {t3("Até", "Until", "Jusqu'au")}{" "}
                          {new Date(promotion.ends_at).toLocaleString(intlLocale)}
                        </>
                      ) : null}
                    </>
                  ) : (
                    t3(
                      "Preços fixos do catálogo no checkout e em /planos",
                      "Fixed catalog prices on checkout and /planos",
                      "Prix catalogue fixes au paiement et sur /planos",
                    )
                  )}
                </p>
              </div>
            </div>
            {active ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-[#B45309]/15 px-3 py-1 text-xs font-bold text-[#92400e]">
                <SlidersHorizontal className="h-3.5 w-3.5" />
                LIVE
              </span>
            ) : null}
          </div>

          <div className="mt-6 flex flex-wrap gap-2">
            {DURATIONS.map((m) => (
              <Button
                key={m}
                size="sm"
                disabled={actionLoading || active}
                onClick={() => void activate(m)}
                className="bg-[#011636] hover:bg-[#023048]"
              >
                {t3(`Activar ${m} meses`, `Activate ${m} months`, `Activer ${m} mois`)}
              </Button>
            ))}
            <Button
              size="sm"
              variant="danger"
              disabled={actionLoading || !active}
              onClick={() => void deactivate()}
            >
              {t3("Terminar campanha", "End campaign", "Terminer la campagne")}
            </Button>
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden p-0">
        <div className="border-b border-zinc-100 bg-white px-5 py-4">
          <h3 className="font-semibold text-zinc-900">
            {t3(
              "Matriz de preços (AOA, subtotal checkout)",
              "Price matrix (AOA, before VAT display)",
              "Matrice tarifaire (AOA, sous-total)",
            )}
          </h3>
          <p className="text-xs text-zinc-500">
            {t3(
              "Referência = preço anterior · Promo = −20% sobre referência · Fixo = catálogo actual",
              "Reference = legacy price · Promo = −20% on reference · Fixed = current catalog",
              "Référence = ancien prix · Promo = −20 % sur référence · Fixe = catalogue actuel",
            )}
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[880px] text-sm">
            <thead>
              <tr className="bg-[#011636] text-left text-xs uppercase tracking-wide text-white">
                <th className="px-4 py-3">{t3("Plano", "Plan", "Plan")}</th>
                <th className="px-4 py-3">{t3("Período", "Period", "Période")}</th>
                <th className="px-4 py-3 text-right">{t3("Referência", "Reference", "Référence")}</th>
                <th className="px-4 py-3 text-right">{t3("Fixo", "Fixed", "Fixe")}</th>
                <th className="px-4 py-3 text-right">{t3("Promo (−20%)", "Promo (−20%)", "Promo (−20 %)")}</th>
                <th className="px-4 py-3 text-right">{t3("Checkout actual", "Checkout now", "Paiement actuel")}</th>
              </tr>
            </thead>
            <tbody>
              {matrix.map((row, i) => (
                <tr key={`${row.plan_code}-${row.billing_period}`} className={i % 2 === 0 ? "bg-white" : "bg-zinc-50"}>
                  <td className="border-t border-zinc-100 px-4 py-2.5 font-medium text-zinc-800">
                    {getPlanDisplayName({ code: row.plan_code, name: row.plan_name }, locale)}
                  </td>
                  <td className="border-t border-zinc-100 px-4 py-2.5 text-zinc-600">
                    {periodLabel(row.billing_period as BillingPeriod, locale)}
                  </td>
                  <td className="border-t border-zinc-100 px-4 py-2.5 text-right text-zinc-500 line-through">
                    {formatAoa(row.reference_aoa)}
                  </td>
                  <td className="border-t border-zinc-100 px-4 py-2.5 text-right text-zinc-700">
                    {formatAoa(row.fixed_aoa)}
                  </td>
                  <td className="border-t border-zinc-100 px-4 py-2.5 text-right font-medium text-[#00777f]">
                    {formatAoa(row.promotional_aoa)}
                  </td>
                  <td className="border-t border-zinc-100 px-4 py-2.5 text-right">
                    <span
                      className={cn(
                        "font-bold",
                        row.promotion_applied ? "text-[#B45309]" : "text-[#011636]",
                      )}
                    >
                      {formatAoa(row.checkout_subtotal_aoa)}
                    </span>
                    <span className="ml-1 text-xs text-zinc-400">
                      (+ {t3("IVA", "VAT", "TVA")} → {formatAoa(row.checkout_total_aoa)})
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <p className="text-xs text-zinc-500">
        {t3(
          "Dica: sincronize os planos no separador Planos após alterar o catálogo. A migration 025 cria platform_settings.",
          "Tip: sync plans under the Plans tab after changing the catalog. Migration 025 creates platform_settings.",
          "Astuce : synchronisez les plans dans l'onglet Plans après toute modification du catalogue. La migration 025 crée platform_settings.",
        )}
      </p>
      {confirmModalElement}
    </div>
  );
}
