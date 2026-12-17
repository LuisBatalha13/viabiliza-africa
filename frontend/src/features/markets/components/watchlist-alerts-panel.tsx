"use client";

import { useState, type FormEvent } from "react";
import { Bell, BellRing, Plus, Star, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { marketsApi } from "@/lib/api/markets-api";
import type {
  MarketAlertType,
  MarketCompany,
  MarketPriceAlert,
  MarketWatchlistItem,
  SovereignYieldItem,
} from "@/lib/types/markets";

export function WatchlistAlertsPanel({
  companies,
  yields,
  watchlist,
  alerts,
  quotaLimit,
  migrationRequired,
  onRefresh,
  onSelectTicker,
}: {
  companies: MarketCompany[];
  yields: SovereignYieldItem[];
  watchlist: MarketWatchlistItem[];
  alerts: MarketPriceAlert[];
  quotaLimit: number;
  migrationRequired: boolean;
  onRefresh: () => Promise<void>;
  onSelectTicker: (ticker: string) => void;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [targetCode, setTargetCode] = useState(companies[0]?.ticker ?? "BAIAAAAA");
  const [alertType, setAlertType] = useState<MarketAlertType>("price_above");
  const [threshold, setThreshold] = useState("92000");
  const [saving, setSaving] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  const byTicker = new Map(companies.map((c) => [c.ticker.toUpperCase(), c]));

  async function handleCreateAlert(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await marketsApi.createAlert({
        target_code: alertType === "fx_usd_aoa_above" ? "USD/AOA" : targetCode,
        alert_type: alertType,
        threshold_value: Number(threshold) || 0,
      });
      toast.success(t3("Alerta pós-fecho agendado com sucesso!", "Post-close alert scheduled!", "Alerte enregistrée !"));
      await onRefresh();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao criar alerta", "Error creating alert", "Erreur alerte"));
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteAlert(id: string) {
    try {
      await marketsApi.deleteAlert(id);
      await onRefresh();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao remover alerta", "Error deleting alert", "Erreur suppression alerte"));
    }
  }

  async function handleRemoveWatchlist(tk: string) {
    try {
      await marketsApi.removeFromWatchlist(tk);
      await onRefresh();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao remover da lista", "Error removing from watchlist", "Erreur retrait liste"));
    }
  }

  async function handleEvaluateNow() {
    setEvaluating(true);
    try {
      const res = await marketsApi.evaluateAlerts();
      if (res.triggered_count > 0) {
        toast.success(
          t3(
            `${res.triggered_count} alerta(s) disparado(s) e enviados para as suas notificações!`,
            `${res.triggered_count} alert(s) triggered and sent to notifications!`,
            `${res.triggered_count} alerte(s) déclenchée(s) !`,
          ),
        );
      } else {
        toast.info(
          t3(
            `Verificados ${res.checked_count} alertas activos: nenhum atingiu o gatilho nesta sessão.`,
            `Checked ${res.checked_count} active alerts: none triggered on current prices.`,
            `${res.checked_count} alertes vérifiées : aucun déclenchement.`,
          ),
        );
      }
      await onRefresh();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao verificar alertas", "Error evaluating alerts", "Erreur évaluation alertes"));
    } finally {
      setEvaluating(false);
    }
  }

  return (
    <div className="space-y-4">
      {migrationRequired ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950">
          {t3(
            "Para persistir a Watchlist e os Alertas em produção, execute o script 068_markets_watchlist_and_alerts.sql no SQL Editor do Supabase.",
            "Run 068_markets_watchlist_and_alerts.sql in Supabase SQL Editor to persist Watchlists and Alerts.",
            "Exécutez 068_markets_watchlist_and_alerts.sql dans Supabase pour activer Watchlist et Alertes.",
          )}
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Watchlist Pessoal */}
        <Card variant="panel">
          <CardHeader
            eyebrow={t3("Acompanhamento Pessoal", "Personal Watchlist", "Liste de Suivi")}
            title={t3(`A Minha Lista (${watchlist.length} títulos)`, `My Watchlist (${watchlist.length})`, `Ma Liste (${watchlist.length})`)}
            description={t3(
              "Adicione estrelas ★ na tabela principal para acompanhar rapidamente preços e variações.",
              "Click ★ in the Market Board to track tickers here.",
              "Cliquez sur ★ dans le tableau pour suivre vos titres ici.",
            )}
          />
          {watchlist.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 py-8 text-center text-xs text-slate-500">
              <Star className="mx-auto mb-2 h-6 w-6 text-amber-400" />
              {t3("Ainda não tem títulos na sua lista. Clique na estrela ★ ao lado de qualquer acção.", "No starred tickers yet.", "Aucun titre suivi pour l'instant.")}
            </div>
          ) : (
            <div className="space-y-2">
              {watchlist.map((w) => {
                const c = byTicker.get(w.ticker.toUpperCase());
                return (
                  <div key={w.ticker} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs">
                    <button
                      type="button"
                      onClick={() => onSelectTicker(w.ticker)}
                      className="text-left hover:underline"
                    >
                      <p className="font-bold text-[#0B2265]">{w.ticker}</p>
                      <p className="text-[11px] text-slate-500">{c?.company_name ?? w.ticker}</p>
                    </button>
                    <div className="flex items-center gap-3">
                      {c ? (
                        <div className="text-right font-mono">
                          <p className="font-bold text-slate-900">
                            {c.latest_price.toLocaleString(intlLocale)} {c.currency}
                          </p>
                          <p className={`text-[11px] font-semibold ${c.change_pct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                            {c.change_pct >= 0 ? "+" : ""}
                            {c.change_pct.toFixed(2)}%
                          </p>
                        </div>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => void handleRemoveWatchlist(w.ticker)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        title={t3("Remover", "Remove", "Retirer")}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>

        {/* Alertas Pós-Fecho 16h30 */}
        <Card variant="panel">
          <CardHeader
            eyebrow={t3("Motor Pós-Sessão 16h30 WAT", "Post-Close Monitor (16:30 WAT)", "Moniteur Post-Clôture (16h30)")}
            title={t3(`Alertas Programáveis (${alerts.length} / ${quotaLimit})`, `Scheduled Alerts (${alerts.length} / ${quotaLimit})`, `Alertes (${alerts.length} / ${quotaLimit})`)}
            action={
              <Button size="sm" variant="outline" loading={evaluating} onClick={() => void handleEvaluateNow()}>
                <BellRing className="h-3.5 w-3.5" />
                {t3("Verificar Agora", "Check Now", "Vérifier")}
              </Button>
            }
          />

          <form onSubmit={(e) => void handleCreateAlert(e)} className="mb-4 grid gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-4">
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Condição", "Condition", "Condition")}</label>
              <select
                value={alertType}
                onChange={(e) => {
                  const next = e.target.value as MarketAlertType;
                  setAlertType(next);
                  if (next === "yield_above" && yields[0]) {
                    setTargetCode(yields[0].instrument_code);
                    setThreshold(String(yields[0].yield_pct));
                  } else if (next === "fx_usd_aoa_above") {
                    setTargetCode("USD/AOA");
                    setThreshold("930");
                  }
                }}
                className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
              >
                <option value="price_above">{t3("Preço ≥", "Price ≥", "Cours ≥")}</option>
                <option value="price_below">{t3("Preço ≤", "Price ≤", "Cours ≤")}</option>
                <option value="change_pct_abs_gte">{t3("Variação ±% ≥", "Move ±% ≥", "Var. ±% ≥")}</option>
                <option value="yield_above">{t3("Yield OT-NR % ≥", "Yield % ≥", "Taux % ≥")}</option>
                <option value="fx_usd_aoa_above">{t3("Câmbio USD/AOA ≥", "FX USD/AOA ≥", "Change USD/AOA ≥")}</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Activo", "Asset", "Actif")}</label>
              {alertType === "fx_usd_aoa_above" ? (
                <div className="flex h-9 items-center rounded-lg border border-slate-200 bg-slate-100 px-2.5 text-xs font-bold text-[#0B2265]">
                  USD / AOA
                </div>
              ) : alertType === "yield_above" ? (
                <select
                  value={targetCode}
                  onChange={(e) => setTargetCode(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
                >
                  {yields.map((y) => (
                    <option key={y.instrument_code} value={y.instrument_code}>
                      {y.instrument_code}
                    </option>
                  ))}
                </select>
              ) : (
                <select
                  value={targetCode}
                  onChange={(e) => setTargetCode(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
                >
                  {companies.map((c) => (
                    <option key={c.ticker} value={c.ticker}>
                      {c.ticker}
                    </option>
                  ))}
                </select>
              )}
            </div>

            <Input
              label={t3("Alvo", "Threshold", "Seuil")}
              type="number"
              step="0.01"
              value={threshold}
              onChange={(e) => setThreshold(e.target.value)}
              required
            />

            <div className="flex items-end">
              <Button type="submit" size="sm" loading={saving} className="w-full justify-center">
                <Plus className="h-3.5 w-3.5" />
                {t3("Criar", "Create", "Créer")}
              </Button>
            </div>
          </form>

          <div className="space-y-2 max-h-64 overflow-y-auto">
            {alerts.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 py-6 text-center text-xs text-slate-500">
                <Bell className="mx-auto mb-1.5 h-5 w-5 text-slate-400" />
                {t3("Nenhum alerta configurado ainda.", "No alerts configured yet.", "Aucune alerte configurée.")}
              </div>
            ) : (
              alerts.map((al) => (
                <div key={al.id} className="flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2 text-xs">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-[#0B2265]">{al.target_code}</span>
                      <Badge variant="info">
                        {al.alert_type === "price_above"
                          ? t3("Preço ≥", "Price ≥", "Cours ≥")
                          : al.alert_type === "price_below"
                            ? t3("Preço ≤", "Price ≤", "Cours ≤")
                            : al.alert_type === "change_pct_abs_gte"
                              ? t3("Variação ±%", "Move ±%", "Var. ±%")
                              : al.alert_type === "yield_above"
                                ? t3("Yield ≥", "Yield ≥", "Taux ≥")
                                : t3("Câmbio ≥", "FX ≥", "Change ≥")}
                      </Badge>
                      <span className="font-mono font-semibold text-slate-800">{al.threshold_value.toLocaleString(intlLocale)}</span>
                    </div>
                    {al.last_triggered_at ? (
                      <p className="mt-0.5 text-[10px] text-emerald-700">
                        {t3("Disparado", "Triggered", "Déclenché")} {al.trigger_count}x · {t3("último", "last", "dernier")} {new Date(al.last_triggered_at).toLocaleString(intlLocale)}
                      </p>
                    ) : null}
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleDeleteAlert(al.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title={t3("Eliminar", "Delete", "Supprimer")}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
