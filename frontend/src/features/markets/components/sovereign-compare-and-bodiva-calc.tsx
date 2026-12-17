"use client";

import { useCallback, useEffect, useState } from "react";
import { Calculator, Download, GitCompare, Landmark } from "lucide-react";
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
  BodivaTradingCostResult,
  SovereignCompareResponse,
  SovereignYieldItem,
} from "@/lib/types/markets";

export function SovereignCompareAndBodivaCalc({ yields }: { yields: SovereignYieldItem[] }) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  // 1. Comparador de até 5 obrigações soberanas
  const [selectedCodes, setSelectedCodes] = useState<string[]>([
    "AO-BT-364D",
    "AO-OTNR-2Y",
    "AO-OTNR-5Y",
    "AO-OTNR-7Y",
    "AO-OTNR-10Y",
  ]);
  const [inflationPct, setInflationPct] = useState("18.5");
  const [comparison, setComparison] = useState<SovereignCompareResponse | null>(null);
  const [loadingComp, setLoadingComp] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);

  // 2. Calculadora BODIVA
  const [grossAmount, setGrossAmount] = useState("5000000");
  const [instType, setInstType] = useState<"equities" | "bonds" | "treasury_bills">("equities");
  const [brokeragePct, setBrokeragePct] = useState("0.50");
  const [calcResult, setCalcResult] = useState<BodivaTradingCostResult | null>(null);

  const runCompare = useCallback(async (codes: string[], inf: number) => {
    setLoadingComp(true);
    try {
      const res = await marketsApi.compareSovereign(codes, inf);
      setComparison(res);
    } catch {
      // ignore initial error
    } finally {
      setLoadingComp(false);
    }
  }, []);

  const runCalc = useCallback(
    async (amt: number, itype: "equities" | "bonds" | "treasury_bills", brk: number) => {
      try {
        const res = await marketsApi.calculateBodivaCosts({
          gross_amount_aoa: amt,
          instrument_type: itype,
          brokerage_fee_pct: brk,
        });
        setCalcResult(res);
      } catch {
        // ignore
      }
    },
    [],
  );

  useEffect(() => {
    void runCompare(selectedCodes, Number(inflationPct) || 18.5);
  }, [runCompare, selectedCodes, inflationPct]);

  useEffect(() => {
    void runCalc(Number(grossAmount) || 0, instType, Number(brokeragePct) || 0.5);
  }, [runCalc, grossAmount, instType, brokeragePct]);

  function toggleBondCode(code: string) {
    setSelectedCodes((prev) => {
      if (prev.includes(code)) {
        return prev.length > 1 ? prev.filter((x) => x !== code) : prev;
      }
      if (prev.length >= 5) {
        toast.info(t3("Máximo de 5 títulos no comparador lado-a-lado.", "Max 5 bonds in side-by-side comparison.", "Maximum 5 titres."));
        return prev;
      }
      return [...prev, code];
    });
  }

  async function handleExportPdf() {
    setExportingPdf(true);
    try {
      const { blob, filename } = await marketsApi.exportSovereignComparePdf(
        selectedCodes,
        Number(inflationPct) || 18.5,
        locale,
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(t3("PDF comparativo OT-NR descarregado!", "Sovereign comparison PDF downloaded!", "PDF comparatif téléchargé !"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao exportar PDF", "PDF export error", "Erreur export PDF"));
    } finally {
      setExportingPdf(false);
    }
  }

  const curvePts = comparison?.items ?? [];
  const curveMinY = curvePts.length ? Math.min(...curvePts.map((x) => x.yield_pct)) - 1 : 0;
  const curveMaxY = curvePts.length ? Math.max(...curvePts.map((x) => x.yield_pct)) + 1 : 25;
  const maxMat = curvePts.length ? Math.max(...curvePts.map((x) => x.maturity_years), 1) : 10;

  return (
    <div className="space-y-4">
      {/* 1. Comparador Lado-a-Lado de até 5 OT-NRs + Curva SVG + PDF */}
      <Card variant="panel" className="space-y-4">
        <CardHeader
          eyebrow={t3("Comparador Soberano (até 5 Títulos)", "Sovereign Bond Comparator (up to 5)", "Comparateur Souverain (max 5)")}
          title={t3("Comparar Lado-a-Lado OT-NR / BT / OT-ME & Curva de Rendimentos", "Side-by-Side OT-NR / BT Yield Curve, Real Yield & Duration", "Comparaison OT-NR / BT : Taux Réel & Duration")}
          action={
            <Button size="sm" loading={exportingPdf} onClick={() => void handleExportPdf()}>
              <Download className="h-3.5 w-3.5" />
              {t3("Exportar Comparação OT-NR (PDF)", "Export Comparison PDF", "Exporter PDF")}
            </Button>
          }
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {yields.map((y) => {
              const active = selectedCodes.includes(y.instrument_code);
              return (
                <button
                  key={y.instrument_code}
                  type="button"
                  onClick={() => toggleBondCode(y.instrument_code)}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                    active ? "bg-[#0B2265] text-white" : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {y.instrument_code}
                </button>
              );
            })}
          </div>
          <div className="w-40">
            <Input
              label={t3("Inflação AOA (%)", "AOA CPI (%)", "Inflation AOA (%)")}
              type="number"
              step="0.5"
              value={inflationPct}
              onChange={(e) => setInflationPct(e.target.value)}
            />
          </div>
        </div>

        {/* Yield Curve SVG */}
        {curvePts.length >= 2 ? (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <p className="mb-1 text-[11px] font-semibold text-slate-600">
              {t3("Curva de Rendimentos Comparada (Yield % vs Maturidade em Anos)", "Yield Curve Comparison (Yield % vs Maturity Years)", "Courbe des Taux Comparée")}
            </p>
            <svg viewBox="0 0 640 130" className="h-32 w-full overflow-visible">
              {(() => {
                const spanY = Math.max(curveMaxY - curveMinY, 0.5);
                const coords = curvePts.map((pt, idx) => {
                  const x = 28 + (pt.maturity_years / maxMat) * 584;
                  const y = 104 - ((pt.yield_pct - curveMinY) / spanY) * 84;
                  return { x, y, pt, idx };
                });
                const d = coords.map((c, i) => `${i === 0 ? "M" : "L"}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
                return (
                  <>
                    <path d={d} fill="none" stroke="#0B2265" strokeWidth="2.3" />
                    {coords.map((c) => (
                      <g key={c.pt.instrument_code}>
                        <circle cx={c.x} cy={c.y} r="4.2" fill="#F5A623" stroke="#0B2265" strokeWidth="1.5" />
                        <text x={c.x} y={c.y - 8} textAnchor="middle" fontSize="9" fontWeight="bold" fill="#0B2265">
                          {c.pt.yield_pct.toFixed(2)}%
                        </text>
                        <text x={c.x} y={122} textAnchor="middle" fontSize="8.5" fill="#475569">
                          {c.pt.maturity_years}{t3("A", "Y", "A")}
                        </text>
                      </g>
                    ))}
                  </>
                );
              })()}
            </svg>
          </div>
        ) : null}

        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                <th className="p-2.5 text-left">{t3("Título", "Instrument", "Titre")}</th>
                <th className="p-2.5 text-center">{t3("Moeda", "Ccy", "Dev.")}</th>
                <th className="p-2.5 text-right">{t3("Prazo", "Tenor", "Mat.")}</th>
                <th className="p-2.5 text-right">{t3("Cupão", "Coupon", "Coupon")}</th>
                <th className="p-2.5 text-right">Yield (Rf)</th>
                <th className="p-2.5 text-right">{t3("Yield Real", "Real Yield", "Taux Réel")}</th>
                <th className="p-2.5 text-right">Duration</th>
                <th className="p-2.5 text-right">{t3("Preço Par 100", "Ind. Price", "Prix Ind.")}</th>
                <th className="p-2.5 text-right">Spread</th>
              </tr>
            </thead>
            <tbody>
              {(comparison?.items ?? []).map((it) => (
                <tr key={it.instrument_code} className="border-b border-slate-100">
                  <td className="p-2.5">
                    <span className="font-bold text-[#0B2265]">{it.instrument_code}</span>
                    <span className="block text-[10px] text-slate-500">{it.issuer}</span>
                  </td>
                  <td className="p-2.5 text-center font-semibold">{it.currency}</td>
                  <td className="p-2.5 text-right font-mono">{it.maturity_years}{t3("A", "Y", "A")}</td>
                  <td className="p-2.5 text-right font-mono">{it.coupon_pct.toFixed(2)}%</td>
                  <td className="p-2.5 text-right font-mono font-bold text-[#0B2265]">{it.yield_pct.toFixed(2)}%</td>
                  <td className={`p-2.5 text-right font-mono font-semibold ${it.real_yield_pct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                    {it.real_yield_pct >= 0 ? "+" : ""}
                    {it.real_yield_pct.toFixed(2)}%
                  </td>
                  <td className="p-2.5 text-right font-mono">{it.modified_duration.toFixed(2)}</td>
                  <td className="p-2.5 text-right font-mono">{it.indicative_price_par100.toFixed(2)}</td>
                  <td className="p-2.5 text-right font-mono">
                    {it.spread_vs_base_bps >= 0 ? "+" : ""}
                    {it.spread_vs_base_bps} bps
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {loadingComp ? (
            <p className="mt-1 text-[11px] text-slate-400">
              {t3("A recalcular...", "Recalculating...", "Recalcul en cours...")}
            </p>
          ) : null}
        </div>
      </Card>

      {/* 2. Calculadora Oficial de Custos BODIVA */}
      <Card variant="panel" className="space-y-4">
        <CardHeader
          eyebrow={t3("Simulador de Execução BODIVA / CEVAMA", "BODIVA / CEVAMA Execution Cost Estimator", "Simulateur de Coûts BODIVA / CEVAMA")}
          title={t3("Calculadora de Custos de Negociação BODIVA (Corretagem, Taxas, IVA 14% & IAC)", "BODIVA Trading Cost Calculator (Brokerage, Market Fees, VAT 14% & IAC)", "Calculateur de Frais BODIVA")}
        />

        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Mercado / Instrumento", "Instrument Type", "Instrument")}</label>
            <select
              value={instType}
              onChange={(e) => {
                const v = e.target.value as "equities" | "bonds" | "treasury_bills";
                setInstType(v);
                setBrokeragePct(v === "equities" ? "0.50" : v === "bonds" ? "0.25" : "0.15");
              }}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
            >
              <option value="equities">{t3("Acções BODIVA (MBA)", "BODIVA Equities", "Actions BODIVA")}</option>
              <option value="bonds">{t3("Obrigações (OT-NR / OT-ME / Corp.)", "Treasury & Corporate Bonds", "Obligations")}</option>
              <option value="treasury_bills">{t3("Bilhetes do Tesouro (BT)", "Treasury Bills", "Bons du Trésor")}</option>
            </select>
          </div>
          <Input
            label={t3("Montante da Ordem (AOA)", "Order Amount (AOA)", "Montant (AOA)")}
            type="number"
            min={1000}
            value={grossAmount}
            onChange={(e) => setGrossAmount(e.target.value)}
          />
          <Input
            label={t3("Comissão Corretagem (%)", "Brokerage Fee (%)", "Courtage (%)")}
            type="number"
            step="0.05"
            min={0}
            value={brokeragePct}
            onChange={(e) => setBrokeragePct(e.target.value)}
          />
        </div>

        {calcResult ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5 text-xs">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <p className="text-slate-500">{t3("Corretagem + BODIVA + CEVAMA", "Broker + BODIVA + CEVAMA", "Courtage + Bourse")}</p>
              <p className="mt-1 font-mono text-base font-bold text-slate-900">
                {calcResult.breakdown_aoa.fees_subtotal.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} AOA
              </p>
              <p className="text-[10px] text-slate-500">
                BODIVA {calcResult.rates_pct.bodiva_pct}% · CEVAMA {calcResult.rates_pct.cevama_pct}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <p className="text-slate-500">{t3("IVA s/ Comissões (14%)", "VAT on Fees (14%)", "TVA sur Frais (14%)")}</p>
              <p className="mt-1 font-mono text-base font-bold text-slate-900">
                {calcResult.breakdown_aoa.iva_on_fees.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} AOA
              </p>
              <p className="text-[10px] text-slate-500">
                {t3("IAC s/ rendimento:", "Capital gains / IAC:", "IAC sur rendement :")} {calcResult.rates_pct.indicative_iac_pct}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <p className="text-slate-500">{t3("Total a Pagar (Compra)", "Total Buy Outlay", "Total Achat")}</p>
              <p className="mt-1 font-mono text-base font-bold text-[#0B2265]">
                {calcResult.breakdown_aoa.total_buy_outlay.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} AOA
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <p className="text-slate-500">{t3("Líquido a Receber (Venda)", "Net Sell Proceeds", "Net Vente")}</p>
              <p className="mt-1 font-mono text-base font-bold text-emerald-700">
                {calcResult.breakdown_aoa.net_sell_proceeds.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} AOA
              </p>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3">
              <p className="text-amber-900 font-semibold">{t3("Break-Even (Ida e Volta)", "Round-Trip Break-Even", "Seuil de Rentabilité")}</p>
              <p className="mt-1 font-mono text-base font-extrabold text-amber-950">
                +{calcResult.breakeven_gain_pct.toFixed(3)}%
              </p>
              <p className="text-[10px] text-amber-800">
                {calcResult.breakdown_aoa.round_trip_cost.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} AOA total
              </p>
            </div>
          </div>
        ) : null}
      </Card>
    </div>
  );
}
