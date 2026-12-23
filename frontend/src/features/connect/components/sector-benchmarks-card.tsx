"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { BarChart3, RefreshCw, ShieldCheck } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { connectApi } from "@/lib/api/connect-api";
import type { ContabilizaSectorBenchmarksResponse } from "@/lib/types/connect";
import { safeFixed, safeLocale } from "@/lib/utils/number-format";

const COUNTRY_OPTIONS = [
  { code: "ALL", label: "SADC · ALL" },
  { code: "AO", label: "AO · Angola" },
  { code: "MZ", label: "MZ · Moçambique" },
  { code: "ZA", label: "ZA · South Africa" },
  { code: "NA", label: "NA · Namibia" },
  { code: "BW", label: "BW · Botswana" },
  { code: "ZM", label: "ZM · Zambia" },
  { code: "CV", label: "CV · Cabo Verde" },
  { code: "NG", label: "NG · Nigeria" },
] as const;

export function SectorBenchmarksCard() {
  const { locale, intlLocale } = useI18n();
  const [country, setCountry] = useState<string>("ALL");
  const [data, setData] = useState<ContabilizaSectorBenchmarksResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async (selectedCountry: string) => {
    setLoading(true);
    try {
      const res = await connectApi.getContabilizaSectorBenchmarks(selectedCountry);
      setData(res);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(country);
  }, [country, load]);

  const summary = useMemo(() => {
    const items = data?.items ?? [];
    const totalEmployees = items.reduce((acc, row) => acc + (Number(row.total_employees_covered) || 0), 0);
    const d3Count = items.filter((row) => row.quality_class === "D3").length;
    const inssSamples = items.filter((row) => row.weighted_avg_inss_employer_pct !== null);
    const avgInssEr =
      inssSamples.length > 0
        ? inssSamples.reduce((acc, row) => acc + Number(row.weighted_avg_inss_employer_pct ?? 0), 0) /
          inssSamples.length
        : null;
    return {
      totalSectors: data?.total_sectors ?? items.length,
      totalEmployees,
      d3Count,
      avgInssEr,
    };
  }, [data]);

  const fmtMoney = (value: number | null, currency: string) =>
    value === null ? "—" : `${safeLocale(value, intlLocale, { maximumFractionDigits: 0 })} ${currency}`;

  return (
    <Card variant="panel" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <BarChart3 className="h-4 w-4 text-[#047857]" />
            <h3 className="text-sm font-semibold tracking-tight text-slate-900">
              {tri(
                locale,
                "Benchmarks Sectoriais Ponderados — Contabiliza ERP",
                "Weighted Sector Benchmarks — Contabiliza ERP",
                "Benchmarks Sectoriels Pondérés — Contabiliza ERP",
              )}
            </h3>
            <Badge variant="success">
              <ShieldCheck className="mr-1 h-3 w-3" />
              k ≥ {data?.min_k_anonymity ?? 5} · {tri(locale, "Zero PII", "Zero PII", "Zéro PII")}
            </Badge>
          </div>
          <p className="text-xs text-slate-500">
            {tri(
              locale,
              `Médias ponderadas por colaboradores agregadas por país e sector (${data?.legal_basis ?? "Lei n.º 22/11 APD Angola"}).`,
              `Headcount-weighted averages aggregated by country and sector (${data?.legal_basis ?? "Law No. 22/11 APD Angola"}).`,
              `Moyennes pondérées par effectif agrégées par pays et secteur (${data?.legal_basis ?? "Loi n° 22/11 APD Angola"}).`,
            )}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label={tri(locale, "Filtrar por país", "Filter by country", "Filtrer par pays")}
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 outline-none focus:border-emerald-600"
          >
            {COUNTRY_OPTIONS.map((opt) => (
              <option key={opt.code} value={opt.code}>
                {opt.label}
              </option>
            ))}
          </select>
          <Button size="sm" variant="outline" onClick={() => void load(country)} disabled={loading}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      {/* KPI summary strip — Wise-minimal, tabular-nums */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            {tri(locale, "Sectores Agregados", "Aggregated Sectors", "Secteurs Agrégés")}
          </p>
          <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
            {summary.totalSectors}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            {tri(locale, "Trabalhadores Cobertos", "Employees Covered", "Salariés Couverts")}
          </p>
          <p className="mt-0.5 text-lg font-semibold tabular-nums text-[#047857]">
            {safeLocale(summary.totalEmployees, intlLocale)}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            {tri(locale, "INSS Empregador Médio", "Avg Employer INSS", "INSS Employeur Moyen")}
          </p>
          <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
            {summary.avgInssEr !== null ? `${safeFixed(summary.avgInssEr, 2)}%` : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
            {tri(locale, "Séries D3 (≥ 3 fontes)", "D3 Series (≥ 3 feeds)", "Séries D3 (≥ 3 flux)")}
          </p>
          <p className="mt-0.5 text-lg font-semibold tabular-nums text-[#0B2265]">
            {summary.d3Count} / {summary.totalSectors}
          </p>
        </div>
      </div>

      {!data || data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/60 px-4 py-5 text-center text-xs text-slate-500">
          {loading
            ? tri(locale, "A carregar benchmarks sectoriais...", "Loading sector benchmarks...", "Chargement des benchmarks sectoriels...")
            : tri(
                locale,
                "Ainda não existem séries sectoriais com k ≥ 5 colaboradores activos para este filtro. Assim que empresas com ≥ 5 trabalhadores sincronizarem o pack RH do Contabiliza, as médias ponderadas surgem aqui automaticamente (zero PII).",
                "No sector series with k ≥ 5 active employees match this filter yet. Once companies with ≥ 5 employees sync the Contabiliza HR pack, headcount-weighted averages appear here automatically (zero PII).",
                "Aucune série sectorielle k ≥ 5 pour ce filtre. Dès que des entreprises de ≥ 5 salariés synchronisent le pack RH Contabiliza, les moyennes pondérées apparaissent ici (zéro PII).",
              )}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">{tri(locale, "País", "Country", "Pays")}</th>
                <th className="py-2 pr-3">{tri(locale, "Sector", "Sector", "Secteur")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "Amostras", "Samples", "Éch.")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "n (≥ 5)", "n (≥ 5)", "n (≥ 5)")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "Salário Ponderado", "Weighted Gross", "Salaire Pondéré")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "INSS Emp.", "INSS Er.", "INSS Empl.")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "INSS Trab.", "INSS Ee.", "INSS Sal.")}</th>
                <th className="py-2 pr-3 text-right">{tri(locale, "Custo Total / Trab.", "Total Cost / Emp.", "Coût Total / Sal.")}</th>
                <th className="py-2 text-right">VFTA</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((row) => (
                <tr key={`${row.country_code}-${row.sector}-${row.currency}`} className="transition-colors hover:bg-slate-50/70">
                  <td className="py-2 pr-3 font-mono font-medium text-slate-700">{row.country_code}</td>
                  <td className="py-2 pr-3 font-medium capitalize text-slate-900">{row.sector}</td>
                  <td className="py-2 pr-3 text-right tabular-nums text-slate-600">{row.sample_entries}</td>
                  <td className="py-2 pr-3 text-right font-semibold tabular-nums text-slate-800">{safeLocale(row.total_employees_covered, intlLocale)}</td>
                  <td className="py-2 pr-3 text-right font-semibold tabular-nums text-slate-900">
                    {fmtMoney(row.weighted_avg_gross_salary, row.currency)}
                  </td>
                  <td className="py-2 pr-3 text-right tabular-nums text-slate-700">
                    {row.weighted_avg_inss_employer_pct !== null ? `${safeFixed(row.weighted_avg_inss_employer_pct, 2)}%` : "—"}
                  </td>
                  <td className="py-2 pr-3 text-right tabular-nums text-slate-700">
                    {row.weighted_avg_inss_employee_pct !== null ? `${safeFixed(row.weighted_avg_inss_employee_pct, 2)}%` : "—"}
                  </td>
                  <td className="py-2 pr-3 text-right font-semibold tabular-nums text-[#047857]">
                    {fmtMoney(row.weighted_avg_total_personnel_cost, row.currency)}
                  </td>
                  <td className="py-2 text-right">
                    <Badge variant={row.quality_class === "D3" ? "success" : "info"}>
                      {row.quality_class}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
