"use client";

import { Plus } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { CONNECT_COUNTRIES as COUNTRIES } from "@/features/connect/lib/connect-defaults";
import { PanAfricanObservatoryBridge } from "@/features/connect/components/pan-african-observatory-bridge";
import { PriceForecastCard } from "@/features/connect/components/price-forecast-card";
import { tri } from "@/i18n/tri";
import type { PriceHistoryResponse, PricesQueryResponse } from "@/lib/types/connect";
import { safeLocale } from "@/lib/utils/number-format";

export function CostDbTab({
  costCountry,
  onCostCountryChange,
  costProvince,
  onCostProvinceChange,
  availableProvinces,
  costCategory,
  onCostCategoryChange,
  costSearch,
  onCostSearchChange,
  costCurrency,
  onCostCurrencyChange,
  pricesData,
  selectedProduct,
  onSelectProduct,
  priceHistory,
  onOpenContributeModal,
}: {
  costCountry: string;
  onCostCountryChange: (v: string) => void;
  costProvince: string;
  onCostProvinceChange: (v: string) => void;
  availableProvinces: string[];
  costCategory: string;
  onCostCategoryChange: (v: string) => void;
  costSearch: string;
  onCostSearchChange: (v: string) => void;
  costCurrency: string;
  onCostCurrencyChange: (v: string) => void;
  pricesData: PricesQueryResponse | null;
  selectedProduct: string;
  onSelectProduct: (v: string) => void;
  priceHistory: PriceHistoryResponse | null;
  onOpenContributeModal: () => void;
}) {
  const { locale, intlLocale } = useI18n();

  return (
    <div className="space-y-4">
      <Card variant="panel" className="p-3.5">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-end gap-2.5 text-xs">
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "País", "Country", "Pays")}
              </label>
              <select
                value={costCountry}
                onChange={(e) => {
                  onCostCountryChange(e.target.value);
                  onCostProvinceChange("ALL");
                }}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
              >
                {COUNTRIES.map((c) => (
                  <option key={c.code} value={c.code}>
                    {tri(locale, c.pt, c.en, c.fr)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Província / Praça", "Province / City", "Province / Ville")}
              </label>
              <select
                value={costProvince}
                onChange={(e) => onCostProvinceChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
              >
                <option value="ALL">
                  {tri(locale, "Todas as Províncias", "All Provinces", "Toutes les Provinces")}
                </option>
                {availableProvinces.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Categoria", "Category", "Catégorie")}
              </label>
              <select
                value={costCategory}
                onChange={(e) => onCostCategoryChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
              >
                <option value="all">
                  {tri(locale, "Todas", "All", "Toutes")} ({pricesData?.products?.length ?? 700})
                </option>
                {(pricesData?.categories ?? []).map((cat) => (
                  <option key={cat.code} value={cat.code}>
                    {tri(locale, cat.label_pt, cat.label_en, cat.label_fr ?? cat.label_en)}
                    {pricesData?.categoryCounts?.[cat.code] != null
                      ? ` (${pricesData.categoryCounts[cat.code]})`
                      : ""}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Pesquisar Item", "Search Item", "Rechercher Article")}
              </label>
              <input
                type="text"
                value={costSearch}
                onChange={(e) => onCostSearchChange(e.target.value)}
                placeholder={tri(
                  locale,
                  "Cimento, solar, tractor, CFO...",
                  "Cement, solar, tractor, CFO...",
                  "Ciment, solaire, tracteur, DAF...",
                )}
                className="h-9 w-48 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Moeda", "Currency", "Devise")}
              </label>
              <select
                value={costCurrency}
                onChange={(e) => onCostCurrencyChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
              >
                {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <Button size="sm" onClick={onOpenContributeModal}>
            <Plus className="h-3.5 w-3.5" />{" "}
            {tri(locale, "Registar Cotação Real", "Log Real Quote", "Enregistrer Cotation Réelle")}
          </Button>
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-12">
        <Card variant="panel" className="lg:col-span-8">
          <CardHeader
            title={tri(
              locale,
              `Preços de Mercado Verificados (${pricesData?.total ?? 0} referências)`,
              `Verified Market Prices (${pricesData?.total ?? 0} references)`,
              `Prix de Marché Vérifiés (${pricesData?.total ?? 0} références)`,
            )}
            description={tri(
              locale,
              "Clique num produto para inspeccionar a série histórica de inflação sectorial à direita.",
              "Click a product to inspect its historical sector inflation series on the right.",
              "Cliquez sur un produit pour consulter son historique d'inflation sectorielle à droite.",
            )}
          />
          <div className="max-h-[420px] overflow-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2 text-left">{tri(locale, "Produto", "Product", "Produit")}</th>
                  <th className="p-2 text-left">{tri(locale, "Praça", "Market", "Place")}</th>
                  <th className="p-2 text-right">
                    {tri(locale, "Médio", "Avg", "Moyen")} ({costCurrency})
                  </th>
                  <th className="p-2 text-right">{tri(locale, "Mín – Máx", "Min – Max", "Min – Max")}</th>
                  <th className="p-2 text-center">{tri(locale, "Fontes", "Sources", "Sources")}</th>
                </tr>
              </thead>
              <tbody>
                {(pricesData?.items ?? [])
                  .filter((it) => {
                    const q = costSearch.trim().toLowerCase();
                    if (!q) return true;
                    return (
                      it.product.toLowerCase().includes(q) ||
                      it.product_code.toLowerCase().includes(q) ||
                      it.province.toLowerCase().includes(q)
                    );
                  })
                  .map((it) => (
                    <tr
                      key={`${it.product_code}-${it.country}-${it.province}`}
                      onClick={() => onSelectProduct(it.product_code)}
                      className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${
                        selectedProduct === it.product_code ? "bg-amber-50/50" : ""
                      }`}
                    >
                      <td className="p-2">
                        <p className="font-semibold text-[#0B2265]">{it.product}</p>
                        <p className="text-[10px] text-slate-500">
                          {it.product_code} · {it.unit}
                        </p>
                      </td>
                      <td className="p-2 font-medium">
                        {it.country} · {it.province}
                      </td>
                      <td className="p-2 text-right font-bold tabular-nums text-slate-900">
                        {safeLocale(it.averagePrice, intlLocale, { maximumFractionDigits: 2 })}
                      </td>
                      <td className="p-2 text-right text-[11px] tabular-nums text-slate-500">
                        {safeLocale(it.minimumPrice, intlLocale, { maximumFractionDigits: 0 })} –{" "}
                        {safeLocale(it.maximumPrice, intlLocale, { maximumFractionDigits: 0 })}
                      </td>
                      <td className="p-2 text-center">
                        <Badge variant="info">{it.sources}</Badge>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card variant="panel" className="lg:col-span-4">
          <CardHeader
            eyebrow="GET /api/v1/prices/history"
            title={`${tri(locale, "Histórico:", "History:", "Historique :")} ${priceHistory?.product ?? selectedProduct}`}
            description={`${tri(locale, "Variação 6 meses", "6-month change", "Variation 6 mois")} (${priceHistory?.currency ?? costCurrency}): ${priceHistory?.periodChangePct ?? 0}%`}
          />
          <div className="space-y-2 text-xs">
            {(priceHistory?.history ?? []).map((pt) => (
              <div
                key={pt.date}
                className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
              >
                <span className="font-mono font-semibold text-slate-700">{pt.date}</span>
                <span className="font-bold text-[#0B2265] tabular-nums">
                  {safeLocale(pt.price, intlLocale, { maximumFractionDigits: 2 })} {priceHistory?.currency}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <PanAfricanObservatoryBridge />
      <PriceForecastCard country={costCountry} />
    </div>
  );
}
