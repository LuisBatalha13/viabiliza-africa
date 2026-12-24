"use client";

import { Activity, Download, FileSpreadsheet, RefreshCw, ShieldAlert, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { CONNECT_COUNTRIES as COUNTRIES } from "@/features/connect/lib/connect-defaults";
import { tri } from "@/i18n/tri";
import type {
  VmicoErpImportResponse,
  VmicoErpInvoiceRecord,
  VmicoPriceBenchmark,
  VmicoPriceForecastResponse,
  VmicoSalesForecastResponse,
  VmicoSectorIndicesResponse,
} from "@/lib/types/connect";
import { safeFixed, safeLocale } from "@/lib/utils/number-format";

export function VmicoObservatoryTab({
  bmQuery,
  onBmQueryChange,
  costCountry,
  onCostCountryChange,
  costProvince,
  onCostProvinceChange,
  availableProvinces,
  costCurrency,
  onCostCurrencyChange,
  onLoadBenchmarks,
  exportingPdf,
  onExportPdf,
  syncingExternal,
  onSyncExternal,
  sectorIndices,
  bmDetail,
  bmAnchorList,
  invNumber,
  onInvNumberChange,
  invSupplier,
  onInvSupplierChange,
  invLinesJson,
  onInvLinesJsonChange,
  importingInvoice,
  onImportErpInvoice,
  erpInvoices,
  lastInvoiceResult,
  priceForecast,
  salesVolume,
  onSalesVolumeChange,
  loadingSales,
  onSimulateSalesForecast,
  salesForecast,
}: {
  bmQuery: string;
  onBmQueryChange: (v: string) => void;
  costCountry: string;
  onCostCountryChange: (v: string) => void;
  costProvince: string;
  onCostProvinceChange: (v: string) => void;
  availableProvinces: string[];
  costCurrency: string;
  onCostCurrencyChange: (v: string) => void;
  onLoadBenchmarks: () => void;
  exportingPdf: boolean;
  onExportPdf: () => void;
  syncingExternal: boolean;
  onSyncExternal: () => void;
  sectorIndices: VmicoSectorIndicesResponse | null;
  bmDetail: VmicoPriceBenchmark | null;
  bmAnchorList: VmicoPriceBenchmark[];
  invNumber: string;
  onInvNumberChange: (v: string) => void;
  invSupplier: string;
  onInvSupplierChange: (v: string) => void;
  invLinesJson: string;
  onInvLinesJsonChange: (v: string) => void;
  importingInvoice: boolean;
  onImportErpInvoice: () => void;
  erpInvoices: VmicoErpInvoiceRecord[];
  lastInvoiceResult: VmicoErpImportResponse | null;
  priceForecast: VmicoPriceForecastResponse | null;
  salesVolume: string;
  onSalesVolumeChange: (v: string) => void;
  loadingSales: boolean;
  onSimulateSalesForecast: () => void;
  salesForecast: VmicoSalesForecastResponse | null;
}) {
  const { locale, intlLocale } = useI18n();

  return (
    <div className="space-y-4">
      {/* Filtro & Consulta de Benchmark */}
      <Card variant="panel" className="p-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-end gap-2.5 text-xs">
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Item / Termo Livre (Mapping Engine)", "Item / Free Term (Mapping Engine)", "Article / Terme Libre (Moteur de Mapping)")}
              </label>
              <input
                type="text"
                value={bmQuery}
                onChange={(e) => onBmQueryChange(e.target.value)}
                placeholder={tri(locale, "Ex.: cimento_50kg, cement, diesel, solar...", "E.g. cimento_50kg, cement, diesel, solar...", "Ex. : cimento_50kg, ciment, diesel, solaire...")}
                className="h-9 w-64 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "País", "Country", "Pays")}</label>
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
                {tri(locale, "Cidade / Província", "City / Province", "Ville / Province")}
              </label>
              <select
                value={costProvince}
                onChange={(e) => onCostProvinceChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
              >
                <option value="ALL">{tri(locale, "Todas", "All", "Toutes")}</option>
                {availableProvinces.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Moeda", "Currency", "Devise")}</label>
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
            <Button size="sm" onClick={onLoadBenchmarks}>
              <Activity className="h-3.5 w-3.5" /> {tri(locale, "Consultar Benchmark", "Query Benchmark", "Consulter Benchmark")}
            </Button>
            <Button size="sm" variant="outline" loading={exportingPdf} onClick={onExportPdf}>
              <Download className="h-3.5 w-3.5" /> {tri(locale, "PDF Mercado V-MICO", "V-MICO Market PDF", "PDF Marché V-MICO")}
            </Button>
            <Button size="sm" variant="outline" loading={syncingExternal} onClick={onSyncExternal}>
              <RefreshCw className="h-3.5 w-3.5" /> {tri(locale, "Sincronizar WB ICP", "Sync WB ICP", "Synchro PCI BM")}
            </Button>
          </div>
          <Badge variant="info">Z-Score · IQR · ICP · Holt-Winters</Badge>
        </div>
      </Card>

      {/* Índices Sectoriais Compostos (Base 100) */}
      {sectorIndices?.indices ? (
        <div className="grid gap-3 md:grid-cols-3">
          {(["construction", "industrial", "agriculture"] as const).map((idxKey) => {
            const idx = sectorIndices.indices[idxKey];
            if (!idx) return null;
            return (
              <Card key={idxKey} variant="panel" className="p-3.5">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">
                    {tri(locale, idx.label_pt, idx.label_en, idx.label_fr ?? idx.label_en)}
                  </p>
                  <Badge variant={idx.cumulative_change_pct >= 0 ? "warning" : "success"}>
                    {idx.cumulative_change_pct >= 0 ? "+" : ""}
                    {idx.cumulative_change_pct}%
                  </Badge>
                </div>
                <p className="mt-1 text-xl font-extrabold text-[#0B2265] tabular-nums">
                  {safeFixed(idx.current_index, 2)}{" "}
                  <span className="text-xs font-normal text-slate-500">pts (Base 100)</span>
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  {tri(locale, "Janela:", "Window:", "Fenêtre :")} {sectorIndices.base_month ?? "—"} →{" "}
                  {sectorIndices.latest_month ?? "—"} · {sectorIndices.country} ({sectorIndices.currency})
                </p>
              </Card>
            );
          })}
        </div>
      ) : null}

      {/* Cards Comparativos do Benchmark Seleccionado */}
      {bmDetail ? (
        <div className="grid gap-3 md:grid-cols-5">
          <Card variant="panel" className="p-3.5">
            <p className="text-[11px] font-semibold uppercase text-slate-500">
              {tri(locale, "Média ERP Real", "Actual ERP Avg", "Moyenne ERP Réelle")}
            </p>
            <p className="mt-1 text-lg font-extrabold text-[#0B2265] tabular-nums">
              {bmDetail.erp_average != null
                ? `${safeLocale(bmDetail.erp_average, intlLocale, { maximumFractionDigits: 2 })} ${bmDetail.currency}`
                : tri(locale, "Sem faturas ERP", "No ERP invoices", "Aucune facture ERP")}
            </p>
            <p className="text-[11px] text-slate-500">
              {bmDetail.erp_min != null ? `Min ${bmDetail.erp_min} · Max ${bmDetail.erp_max}` : bmDetail.product_name}
            </p>
          </Card>
          <Card variant="panel" className="p-3.5">
            <p className="text-[11px] font-semibold uppercase text-slate-500">
              {tri(locale, "Mercado Validado", "Validated Market", "Marché Validé")}
            </p>
            <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
              {safeLocale(bmDetail.market_average, intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
            </p>
            <p className="text-[11px] text-slate-500">
              {tri(locale, "Mediana:", "Median:", "Médiane :")}{" "}
              {safeLocale(bmDetail.market_median, intlLocale, { maximumFractionDigits: 2 })}
            </p>
          </Card>
          <Card variant="panel" className="p-3.5">
            <div className="flex items-center justify-between gap-1">
              <p className="text-[11px] font-semibold uppercase text-slate-500">
                {tri(locale, "Referência Numbeo", "Numbeo Reference", "Référence Numbeo")}
              </p>
              <Badge variant={bmDetail.numbeo_source === "numbeo_live_api" ? "success" : "default"}>
                {bmDetail.numbeo_source === "numbeo_live_api" ? "API Live" : tri(locale, "Modelo Cidade", "City Model", "Modèle Ville")}
              </Badge>
            </div>
            <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
              {safeLocale(bmDetail.numbeo, intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
            </p>
            <p className="text-[11px] text-slate-500">
              {tri(locale, "Desvio:", "Deviation:", "Écart :")}{" "}
              {bmDetail.deviation_numbeo != null ? `${bmDetail.deviation_numbeo > 0 ? "+" : ""}${bmDetail.deviation_numbeo}%` : "—"}
            </p>
          </Card>
          <Card variant="panel" className="p-3.5">
            <div className="flex items-center justify-between gap-1">
              <p className="text-[11px] font-semibold uppercase text-slate-500">
                {tri(locale, "Equivalente World Bank ICP", "World Bank ICP Equivalent", "Équivalent PCI Banque Mondiale")}
              </p>
              <Badge variant={bmDetail.icp_source === "wb_icp_live" ? "success" : "default"}>
                {bmDetail.icp_source === "wb_icp_live" ? `WB Live ${bmDetail.icp_year ?? ""}` : tri(locale, "Paramétrico", "Parametric", "Paramétrique")}
              </Badge>
            </div>
            <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
              {safeLocale(bmDetail.icp, intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
            </p>
            <p className="text-[11px] text-slate-500">
              {tri(locale, "Desvio ICP:", "ICP Deviation:", "Écart PCI :")}{" "}
              {bmDetail.deviation_icp != null ? `${bmDetail.deviation_icp > 0 ? "+" : ""}${bmDetail.deviation_icp}%` : "—"}
            </p>
          </Card>
          <Card variant="panel" className="p-3.5">
            <p className="text-[11px] font-semibold uppercase text-slate-500">
              {tri(locale, "Score de Confiança & Qualidade", "Confidence & Quality Score", "Score de Confiance & Qualité")}
            </p>
            <p className="mt-1 text-lg font-extrabold text-emerald-700 tabular-nums">
              {Math.round(bmDetail.confidence_score * 100)}%
            </p>
            <p className="text-[11px] text-slate-500">
              {bmDetail.valid_count} {tri(locale, "válidas", "valid", "valides")} · {bmDetail.suspect_count}{" "}
              {tri(locale, "suspeitas", "suspect", "suspectes")} · {bmDetail.outlier_count}{" "}
              {tri(locale, "outliers", "outliers", "aberrantes")}
            </p>
          </Card>
        </div>
      ) : null}

      {/* Grid Importação ERP + Tabela Benchmark Âncora */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Card variant="panel" className="space-y-3 lg:col-span-6">
          <CardHeader
            eyebrow="POST /api/v1/erp/import"
            title={tri(locale, "Ingestão de Linhas de Faturas ERP", "ERP Invoice Lines Ingestion", "Ingestion de Lignes de Factures ERP")}
            description={tri(
              locale,
              "Mapeamento semântico de descrições, anonimização de fornecedor e filtro automático Z-Score + IQR.",
              "Semantic description mapping, supplier anonymization, and automatic Z-Score + IQR filtering.",
              "Mapping sémantique des libellés, anonymisation fournisseur et filtrage automatique Z-Score + IQR.",
            )}
          />
          <div className="grid gap-2.5 sm:grid-cols-2">
            <Input
              label={tri(locale, "Nº Fatura", "Invoice No.", "N° Facture")}
              value={invNumber}
              onChange={(e) => onInvNumberChange(e.target.value)}
            />
            <Input
              label={tri(locale, "Fornecedor (privado do tenant)", "Supplier (tenant-private)", "Fournisseur (privé)")}
              value={invSupplier}
              onChange={(e) => onInvSupplierChange(e.target.value)}
            />
          </div>
          <div className="text-xs">
            <label className="mb-1 block font-semibold text-slate-700">
              {tri(locale, "Linhas da Fatura (`items[]` JSON)", "Invoice Lines (`items[]` JSON)", "Lignes de Facture (`items[]` JSON)")}
            </label>
            <textarea
              rows={7}
              value={invLinesJson}
              onChange={(e) => onInvLinesJsonChange(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button size="sm" loading={importingInvoice} onClick={onImportErpInvoice}>
              <FileSpreadsheet className="h-3.5 w-3.5" />{" "}
              {tri(locale, "Processar Fatura & Alimentar V-MICO", "Process Invoice & Feed V-MICO", "Traiter Facture & Alimenter V-MICO")}
            </Button>
            <span className="text-[11px] text-slate-500">
              {tri(locale, "Histórico privado:", "Private history:", "Historique privé :")} {erpInvoices.length}{" "}
              {tri(locale, "faturas", "invoices", "factures")}
            </span>
          </div>

          {lastInvoiceResult ? (
            <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
              <div className="flex items-center justify-between font-semibold text-[#0B2265]">
                <span>
                  {tri(locale, "Resultado", "Result", "Résultat")} {lastInvoiceResult.invoice_number}
                </span>
                <span>
                  {lastInvoiceResult.mapped_lines}/{lastInvoiceResult.total_lines}{" "}
                  {tri(locale, "mapeadas", "mapped", "mappées")} · {lastInvoiceResult.outliers_flagged}{" "}
                  {tri(locale, "outliers", "outliers", "aberrantes")}
                </span>
              </div>
              <div className="max-h-48 space-y-1.5 overflow-y-auto">
                {lastInvoiceResult.lines.map((ln, idx) => (
                  <div
                    key={`${ln.description}-${idx}`}
                    className="flex items-center justify-between rounded bg-white px-2.5 py-1.5"
                  >
                    <div>
                      <p className="font-semibold text-slate-900">{ln.description}</p>
                      <p className="text-[10px] text-slate-500">
                        → {ln.product_code ?? tri(locale, "Não mapeado", "Unmapped", "Non mappé")} (
                        {Math.round(ln.mapping_confidence * 100)}%) · Z={ln.z_score}
                      </p>
                    </div>
                    <Badge
                      variant={
                        ln.quality_status === "VALID"
                          ? "success"
                          : ln.quality_status === "SUSPECT"
                            ? "warning"
                            : "danger"
                      }
                    >
                      {ln.quality_status}
                    </Badge>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </Card>

        <Card variant="panel" className="lg:col-span-6">
          <CardHeader
            eyebrow="GET /api/v1/prices/benchmark"
            title={`${tri(locale, "Matriz Benchmark", "Benchmark Matrix", "Matrice Benchmark")} ${costCountry} (${costCurrency})`}
            description={tri(
              locale,
              "Clique num item para inspeccionar desvios ERP vs ICP/Numbeo e anomalias detectadas.",
              "Click any item to inspect ERP vs ICP/Numbeo spreads and detected anomalies.",
              "Cliquez sur un article pour inspecter les écarts ERP vs PCI/Numbeo et les anomalies.",
            )}
          />
          <div className="max-h-[420px] overflow-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2 text-left">{tri(locale, "Item Mestre", "Master Item", "Article Maître")}</th>
                  <th className="p-2 text-right">{tri(locale, "Mercado", "Market", "Marché")}</th>
                  <th className="p-2 text-right">Numbeo</th>
                  <th className="p-2 text-right">{tri(locale, "ICP", "ICP", "PCI")}</th>
                  <th className="p-2 text-center">{tri(locale, "Confiança", "Confidence", "Confiance")}</th>
                </tr>
              </thead>
              <tbody>
                {bmAnchorList.map((row) => (
                  <tr
                    key={`${row.product_code}-${row.country}`}
                    onClick={() => onBmQueryChange(row.product_code)}
                    className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${
                      bmDetail?.product_code === row.product_code ? "bg-amber-50/60" : ""
                    }`}
                  >
                    <td className="p-2">
                      <p className="font-semibold text-[#0B2265]">{row.product_name}</p>
                      <p className="text-[10px] text-slate-500">
                        {row.product_code} · {row.unit}
                      </p>
                    </td>
                    <td className="p-2 text-right font-bold tabular-nums">
                      {safeLocale(row.market_average, intlLocale, { maximumFractionDigits: 0 })}
                    </td>
                    <td className="p-2 text-right tabular-nums text-slate-600">
                      {safeLocale(row.numbeo, intlLocale, { maximumFractionDigits: 0 })}
                    </td>
                    <td className="p-2 text-right tabular-nums text-slate-600">
                      {safeLocale(row.icp, intlLocale, { maximumFractionDigits: 0 })}
                    </td>
                    <td className="p-2 text-center">
                      <Badge variant={row.outlier_count > 0 ? "warning" : "success"}>
                        {Math.round(row.confidence_score * 100)}%
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {bmDetail?.anomalies && bmDetail.anomalies.length > 0 ? (
            <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-[11px] text-rose-900">
              <div className="flex items-center gap-1.5 font-bold">
                <ShieldAlert className="h-3.5 w-3.5" />{" "}
                {tri(locale, "Anomalias Filtradas", "Filtered Anomalies", "Anomalies Filtrées")} (
                {bmDetail.anomalies.length})
              </div>
              <p className="mt-1">
                {bmDetail.anomalies.map((a) => `${a.quality_status}: ${a.price} ${a.currency} (Z=${a.z_score})`).join(" · ")}
              </p>
            </div>
          ) : null}
        </Card>
      </div>

      {/* Forecast Engine (Holt-Winters NumPy PriceForecast & SalesForecast) */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Card variant="panel" className="space-y-3 lg:col-span-6">
          <CardHeader
            eyebrow="GET /api/v1/forecast/price · Holt-Winters Damped"
            title={`${tri(locale, "Previsão de Preço 6M", "6M Price Forecast", "Prévision Prix 6M")} — ${priceForecast?.product_name ?? bmQuery}`}
            description={
              priceForecast
                ? `${tri(locale, "Variação projectada:", "Projected change:", "Variation projetée :")} ${priceForecast.expected_change_pct >= 0 ? "+" : ""}${priceForecast.expected_change_pct}% · ${tri(locale, "Volatilidade residual:", "Residual volatility:", "Volatilité résiduelle :")} ${priceForecast.residual_volatility_pct}%`
                : tri(
                    locale,
                    "Banda de confiança 85% calculada em NumPy + âncora inflacionária AEO",
                    "85% confidence band computed in NumPy + AEO inflation anchor",
                    "Bande de confiance à 85% calculée sous NumPy + ancre inflation AEO",
                  )
            }
          />
          <div className="space-y-1.5 text-xs">
            {(priceForecast?.forecast ?? []).map((pt) => (
              <div
                key={pt.date}
                className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
              >
                <div>
                  <span className="font-mono font-bold text-[#0B2265]">{pt.date}</span>
                  <span className="ml-2 text-[10px] text-slate-500">
                    {tri(locale, "Banda:", "Band:", "Bande :")}{" "}
                    {safeLocale(pt.lower_bound, intlLocale, { maximumFractionDigits: 0 })} –{" "}
                    {safeLocale(pt.upper_bound, intlLocale, { maximumFractionDigits: 0 })}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-bold tabular-nums text-slate-900">
                    {safeLocale(pt.predicted_price, intlLocale, { maximumFractionDigits: 2 })} {priceForecast?.currency}
                  </span>
                  <Badge variant="info">{Math.round(pt.confidence * 100)}%</Badge>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card variant="panel" className="space-y-3 lg:col-span-6">
          <CardHeader
            eyebrow="POST /api/v1/forecast/sales · SADC Seasonality + AEO GDP"
            title={tri(locale, "Simulador de Previsão de Vendas (12 Meses)", "Sales Forecast Simulator (12 Months)", "Simulateur de Prévision des Ventes (12 Mois)")}
            description={tri(
              locale,
              "Cruza previsão de preço, rampa comercial, sazonalidade regional e crescimento do PIB AEO.",
              "Combines price forecast, commercial ramp-up, regional seasonality, and AEO GDP growth.",
              "Croise prévision des prix, montée en charge, saisonnalité régionale et croissance du PIB AEO.",
            )}
          />
          <div className="flex flex-wrap items-end gap-2 text-xs">
            <Input
              label={`${tri(locale, "Volume Base Mensal", "Base Monthly Volume", "Volume Mensuel de Base")} (${bmDetail?.unit ?? tri(locale, "un", "unit", "u")})`}
              type="number"
              value={salesVolume}
              onChange={(e) => onSalesVolumeChange(e.target.value)}
            />
            <Button size="sm" loading={loadingSales} onClick={onSimulateSalesForecast}>
              <TrendingUp className="h-3.5 w-3.5" /> {tri(locale, "Projectar Receita 12M", "Project 12M Revenue", "Projeter Revenus 12M")}
            </Button>
          </div>
          {salesForecast ? (
            <div className="space-y-2.5 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg bg-slate-100 p-2.5">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">
                    {tri(locale, "Volume Anual Previsto", "Projected Annual Volume", "Volume Annuel Prévu")}
                  </p>
                  <p className="text-base font-extrabold text-[#0B2265] tabular-nums">
                    {safeLocale(salesForecast.total_predicted_volume, intlLocale, { maximumFractionDigits: 0 })}
                  </p>
                </div>
                <div className="rounded-lg bg-emerald-50 p-2.5">
                  <p className="text-[10px] font-semibold uppercase text-emerald-700">
                    {tri(locale, "Receita Anual Prevista", "Projected Annual Revenue", "Revenu Annuel Prévu")}
                  </p>
                  <p className="text-base font-extrabold text-emerald-900 tabular-nums">
                    {safeLocale(salesForecast.total_predicted_revenue, intlLocale, { maximumFractionDigits: 0 })}{" "}
                    {salesForecast.currency}
                  </p>
                </div>
              </div>
              <div className="max-h-44 space-y-1 overflow-y-auto">
                {salesForecast.forecast.slice(0, 6).map((sf) => (
                  <div
                    key={sf.forecast_ym}
                    className="flex items-center justify-between rounded border border-slate-100 px-2.5 py-1.5"
                  >
                    <span className="font-mono font-semibold text-slate-700">
                      {sf.forecast_ym}{" "}
                      <span className="text-[10px] text-slate-400">
                        ({safeLocale(sf.predicted_volume, intlLocale, { maximumFractionDigits: 0 })}{" "}
                        {tri(locale, "un", "unit", "u")})
                      </span>
                    </span>
                    <span className="font-bold tabular-nums text-[#0B2265]">
                      {safeLocale(sf.predicted_revenue, intlLocale, { maximumFractionDigits: 0 })} {salesForecast.currency}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="py-6 text-center text-xs text-slate-500">
              {tri(
                locale,
                'Indique o volume mensal estimado e clique em "Projectar Receita 12M" para gerar o SalesForecast.',
                'Enter estimated monthly volume and click "Project 12M Revenue" to generate SalesForecast.',
                'Indiquez le volume mensuel estimé et cliquez sur « Projeter Revenus 12M » pour générer SalesForecast.',
              )}
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
