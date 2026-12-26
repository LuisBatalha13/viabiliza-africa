"use client";

import { useCallback, useEffect, useState } from "react";
import { FolderPlus, RefreshCw, Search } from "lucide-react";
import { Database } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { GlassIcon } from "@/components/ui/glass-icon";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { connectApi } from "@/lib/api/connect-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { Project } from "@/lib/types/project";
import { safeFixed } from "@/lib/utils/number-format";

type ObservatoryResponse = Awaited<ReturnType<typeof connectApi.getPanAfricanObservatoryPrices>>;

export function PanAfricanObservatoryBridge() {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [country, setCountry] = useState("ALL");
  const [macroSector, setMacroSector] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<ObservatoryResponse | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [targetProjectId, setTargetProjectId] = useState("");
  const [itemType, setItemType] = useState<"capex" | "opex">("opex");
  const [injectQty, setInjectQty] = useState("1");
  const [injectingKey, setInjectingKey] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await connectApi.getPanAfricanObservatoryPrices({
        country,
        macro_sector: macroSector,
        search: search.trim() || undefined,
        limit: 40,
      });
      setData(res);
    } catch {
      /* fail gracefully */
    } finally {
      setLoading(false);
    }
  }, [country, macroSector, search]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    void projectsApi
      .list({ limit: 30, offset: 0 })
      .then((res) => {
        const list = res.items ?? [];
        setProjects(list);
        if (list.length > 0 && !targetProjectId) {
          setTargetProjectId(list[0].id);
        }
      })
      .catch(() => undefined);
  }, []);

  async function handleInject(item: ObservatoryResponse["items"][number]) {
    if (!targetProjectId) {
      toast.error(t3("Seleccione um estudo de viabilidade primeiro.", "Select a feasibility study first.", "Sélectionnez une étude."));
      return;
    }
    const qty = Math.max(0.01, Number(injectQty) || 1);
    const key = `${item.country}-${item.normalized_key}-${item.base_unit}`;
    setInjectingKey(key);
    try {
      const res = await connectApi.injectObservatoryPriceToProject({
        project_id: targetProjectId,
        normalized_key: item.normalized_key,
        description: item.normalized_key.replace(/_/g, " "),
        unit_price: item.median_price_usd,
        currency: "USD",
        base_unit: item.base_unit,
        quantity: qty,
        item_type: itemType,
        country: item.country,
        quality_class: item.quality_class,
        category: item.category,
      });
      toast.success(
        t3(
          `Preço injectado no estudo (${itemType.toUpperCase()}): ${res.cost_item.total_amount.toLocaleString()} ${res.cost_item.currency}`,
          `Price injected into study (${itemType.toUpperCase()}): ${res.cost_item.total_amount.toLocaleString()} ${res.cost_item.currency}`,
          `Prix injecté dans l'étude.`,
        ),
      );
    } catch {
      toast.error(t3("Falha ao injectar preço no estudo.", "Failed to inject price into study.", "Échec de l'injection."));
    } finally {
      setInjectingKey(null);
    }
  }

  const cov = data?.coverage;

  return (
    <Card variant="panel" className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-2 text-sm font-semibold tracking-[-0.02em] text-[#111312]">
            <GlassIcon icon={Database} tone="emerald" size="sm" />
            {t3(
              "Observatório Pan-Africano de Preços (SQL 079/080 · 4 Sectores · Injecção 1-Clique)",
              "Pan-African Price Observatory (SQL 079/080 · 4 Sectors · 1-Click Inject)",
              "Observatoire Pan-Africain des Prix (SQL 079/080 · Injection 1-Clic)",
            )}
          </h3>
          <p className="text-xs text-slate-500">
            {t3(
              "Preços reais normalizados por unidade base (Mediana / P25–P75 / k ≥ 5) prontos a injectar no CAPEX ou OPEX do seu estudo.",
              "Normalized real benchmark prices (Median / P25–P75 / k ≥ 5) ready to inject into your study CAPEX or OPEX.",
              "Prix réels normalisés prêts à injecter dans votre étude.",
            )}
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => void load()} disabled={loading}>
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          {t3("Actualizar", "Refresh", "Actualiser")}
        </Button>
      </div>

      {cov ? (
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <Badge variant="success">
            {cov.total_observations.toLocaleString()} / {cov.target_goal.toLocaleString()} ({cov.progress_pct}%)
          </Badge>
          <Badge variant="default">Primário: {cov.by_macro_sector.primary}</Badge>
          <Badge variant="default">Secundário: {cov.by_macro_sector.secondary}</Badge>
          <Badge variant="default">Terciário: {cov.by_macro_sector.tertiary}</Badge>
          <Badge variant="default">Quaternário: {cov.by_macro_sector.quaternary}</Badge>
          <Badge variant="info">{cov.countries_covered} {t3("países", "countries", "pays")}</Badge>
        </div>
      ) : null}

      {/* Filtros + Selector de Estudo Destino */}
      <div className="grid gap-2.5 sm:grid-cols-6">
        <label className="block space-y-1 text-xs font-medium text-slate-700">
          <span>{t3("País", "Country", "Pays")}</span>
          <select value={country} onChange={(e) => setCountry(e.target.value)} className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900">
            <option value="ALL">{t3("Todos (África)", "All Africa", "Toute l'Afrique")}</option>
            {["AO", "ZA", "NG", "KE", "NA", "MZ", "TZ", "GH", "EG", "MA", "SN", "CI", "UG", "CN"].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </label>
        <label className="block space-y-1 text-xs font-medium text-slate-700">
          <span>{t3("Sector", "Sector", "Secteur")}</span>
          <select value={macroSector} onChange={(e) => setMacroSector(e.target.value)} className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900">
            <option value="all">{t3("Todos (4 Sectores)", "All (4 Sectors)", "Tous")}</option>
            <option value="primary">Primário</option>
            <option value="secondary">Secundário</option>
            <option value="tertiary">Terciário</option>
            <option value="quaternary">Quaternário</option>
          </select>
        </label>
        <div className="sm:col-span-2">
          <Input
            label={t3("Pesquisar item / categoria", "Search item / category", "Rechercher")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="rice, cement, laptop, solar..."
          />
        </div>
        <label className="block space-y-1 text-xs font-medium text-slate-700 sm:col-span-2">
          <span>{t3("Estudo para Injecção 1-Clique", "Target Study (1-Click Inject)", "Étude Cible")}</span>
          <div className="flex gap-1.5">
            <select value={targetProjectId} onChange={(e) => setTargetProjectId(e.target.value)} className="h-9 min-w-0 flex-1 rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900">
              {projects.length === 0 ? (
                <option value="">{t3("Sem projectos", "No projects", "Aucun")}</option>
              ) : (
                projects.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))
              )}
            </select>
            <select value={itemType} onChange={(e) => setItemType(e.target.value as "capex" | "opex")} className="h-9 w-20 rounded-md border border-slate-300 bg-white px-1.5 text-xs text-slate-900">
              <option value="opex">OPEX</option>
              <option value="capex">CAPEX</option>
            </select>
            <input
              type="number"
              min={1}
              value={injectQty}
              onChange={(e) => setInjectQty(e.target.value)}
              className="h-9 w-16 rounded-md border border-slate-300 bg-white px-2 text-xs text-slate-900"
              aria-label="Quantidade"
            />
          </div>
        </label>
      </div>

      {/* Tabela de Preços Normalizados */}
      <div className="overflow-x-auto rounded-lg border border-slate-200">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-200 bg-slate-50 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-3 py-2">{t3("Item Normalizado", "Normalized Item", "Article")}</th>
              <th className="px-2 py-2">{t3("País", "Country", "Pays")}</th>
              <th className="px-2 py-2">{t3("Unid.", "Unit", "Unité")}</th>
              <th className="px-2 py-2 text-right">{t3("Mediana USD", "Median USD", "Médiane USD")}</th>
              <th className="px-2 py-2 text-right">P25 – P75</th>
              <th className="px-2 py-2 text-center">N / VFTA</th>
              <th className="px-3 py-2 text-right">{t3("Acção", "Action", "Action")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(data?.items ?? []).length === 0 ? (
              <tr>
                <td colSpan={7} className="px-3 py-6 text-center text-slate-500">
                  <Search className="mx-auto mb-1 h-4 w-4 text-slate-400" />
                  {t3("Sem preços canónicos para este filtro.", "No canonical prices for this filter.", "Aucun prix.")}
                </td>
              </tr>
            ) : (
              (data?.items ?? []).map((it) => {
                const rowKey = `${it.country}-${it.normalized_key}-${it.base_unit}`;
                return (
                  <tr key={`${rowKey}-${it.period_month}-${it.quality_class}`} className="hover:bg-slate-50/80">
                    <td className="px-3 py-2">
                      <p className="font-medium text-slate-900">{it.normalized_key.replace(/_/g, " ")}</p>
                      <p className="text-[10px] text-slate-500">{it.category}</p>
                    </td>
                    <td className="px-2 py-2 font-mono font-semibold text-slate-700">{it.country}</td>
                    <td className="px-2 py-2 font-mono text-slate-600">/{it.base_unit}</td>
                    <td className="px-2 py-2 text-right font-mono font-bold tabular-nums text-emerald-700">
                      ${safeFixed(it.median_price_usd, 2)}
                    </td>
                    <td className="px-2 py-2 text-right font-mono text-[11px] tabular-nums text-slate-500">
                      ${safeFixed(it.p25_price_usd, 2)} – ${safeFixed(it.p75_price_usd, 2)}
                    </td>
                    <td className="px-2 py-2 text-center">
                      <Badge variant="default">
                        n={it.n_obs} · {it.quality_class}
                      </Badge>
                    </td>
                    <td className="px-3 py-2 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!targetProjectId}
                        loading={injectingKey === rowKey}
                        onClick={() => void handleInject(it)}
                      >
                        <FolderPlus className="h-3.5 w-3.5 text-emerald-700" />
                        {t3("Injectar", "Inject", "Injecter")}
                      </Button>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
