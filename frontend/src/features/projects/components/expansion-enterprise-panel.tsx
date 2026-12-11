"use client";

import { useRef, useState } from "react";
import { toast } from "sonner";
import { Building2, Copy, FileUp, Play, Plus, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { projectsApi } from "@/lib/api/projects-api";
import { ApiError } from "@/lib/api/http-client";
import type { HistoricalFinancialYear } from "@/lib/types/analysis";

export interface ExpansionEnterpriseValues {
  baseline_revenue_without_project: string;
  baseline_opex_without_project: string;
  baseline_revenue_growth_pct: string;
  existing_assets_value: string;
  existing_cash_balance: string;
  existing_working_capital: string;
  existing_debt_balance: string;
  existing_debt_annual_service: string;
  existing_debt_remaining_years: string;
  current_capacity_utilization_pct: string;
  expansion_downtime_months: string;
  asset_disposal_proceeds: string;
  retained_earnings_contribution: string;
  historical_financials: HistoricalFinancialYear[];
}

interface ExpansionEnterprisePanelProps {
  projectId: string;
  currency: string;
  locale: string;
  canRun: boolean;
  calculating: boolean;
  values: ExpansionEnterpriseValues;
  onChange: (next: ExpansionEnterpriseValues) => void;
  onCalculate: () => void | Promise<void>;
}

export function ExpansionEnterprisePanel({
  projectId,
  currency,
  locale,
  canRun,
  calculating,
  values,
  onChange,
  onCalculate,
}: ExpansionEnterprisePanelProps) {
  const isEn = locale === "en";
  const fileRef = useRef<HTMLInputElement>(null);
  const [importing, setImporting] = useState(false);

  function setField<K extends keyof ExpansionEnterpriseValues>(key: K, val: ExpansionEnterpriseValues[K]) {
    onChange({ ...values, [key]: val });
  }

  function updateHistRow(index: number, field: keyof HistoricalFinancialYear, raw: string) {
    const next = values.historical_financials.map((row, idx) => {
      if (idx !== index) return row;
      const num = parseFloat(raw);
      const safeNum = Number.isFinite(num) ? num : 0;
      const updated = { ...row, [field]: field === "year" ? Math.round(safeNum) : safeNum };
      if (field === "revenue" || field === "opex") {
        updated.ebitda = Math.round((updated.revenue || 0) - (updated.opex || 0));
      }
      return updated;
    });
    setField("historical_financials", next);
  }

  function addHistYear() {
    const lastYr =
      values.historical_financials.length > 0
        ? Math.max(...values.historical_financials.map((y) => y.year || 2024))
        : 2022;
    setField("historical_financials", [
      ...values.historical_financials,
      {
        year: lastYr + 1,
        revenue: 0,
        opex: 0,
        ebitda: 0,
        net_income: 0,
        total_assets: 0,
        total_debt: 0,
        equity: 0,
        cash: 0,
      },
    ]);
  }

  function removeHistYear(index: number) {
    setField(
      "historical_financials",
      values.historical_financials.filter((_, idx) => idx !== index),
    );
  }

  function syncBaselineFromLatestHistory() {
    if (!values.historical_financials.length) return;
    const sorted = [...values.historical_financials].sort((a, b) => a.year - b.year);
    const latest = sorted[sorted.length - 1];
    onChange({
      ...values,
      baseline_revenue_without_project: String(latest.revenue || 0),
      baseline_opex_without_project: String(latest.opex || 0),
      existing_assets_value: String(latest.total_assets || 0),
      existing_debt_balance: String(latest.total_debt || 0),
      existing_cash_balance: String(latest.cash || 0),
    });
    toast.success(
      isEn
        ? `Baseline copied from ${latest.year} audited figures.`
        : `Linha de base preenchida a partir de ${latest.year}.`,
    );
  }

  async function handleDownloadTemplate() {
    try {
      const { blob, filename } = await projectsApi.downloadHistoricalTemplate(projectId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || `historico_brownfield_${currency}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : isEn ? "Template error" : "Erro ao baixar modelo");
    }
  }

  async function handleImportBalanco(file: File) {
    setImporting(true);
    try {
      const lower = file.name.toLowerCase();
      if (lower.endsWith(".xlsx") || lower.endsWith(".xlsm") || lower.endsWith(".csv")) {
        const res = await projectsApi.importHistoricalFinancials(projectId, file);
        const mappedHist: HistoricalFinancialYear[] = (res.historical_years ?? []).map((r) => ({
          year: Number(r.year) || new Date().getFullYear() - 1,
          revenue: Number(r.revenue || 0),
          opex: Number(r.opex || 0),
          ebitda: Number(r.ebitda ?? Math.max(0, Number(r.revenue || 0) - Number(r.opex || 0))),
          net_income: Number(r.net_income || 0),
          total_assets: Number(r.total_assets || 0),
          total_debt: Number(r.debt_total || 0),
          equity: Number(r.equity ?? Math.max(0, Number(r.total_assets || 0) - Number(r.debt_total || 0))),
          cash: Number(r.cash || 0),
        }));
        const ls = res.latest_summary;
        onChange({
          ...values,
          baseline_revenue_without_project: ls.historical_revenue > 0 ? String(ls.historical_revenue) : values.baseline_revenue_without_project,
          baseline_opex_without_project: ls.historical_opex > 0 ? String(ls.historical_opex) : values.baseline_opex_without_project,
          existing_assets_value: ls.historical_assets > 0 ? String(ls.historical_assets) : values.existing_assets_value,
          existing_debt_balance: ls.existing_debt > 0 ? String(ls.existing_debt) : values.existing_debt_balance,
          existing_cash_balance: ls.existing_cash > 0 ? String(ls.existing_cash) : values.existing_cash_balance,
          historical_financials: mappedHist.length > 0 ? mappedHist.sort((a, b) => a.year - b.year) : values.historical_financials,
        });
        toast.success(
          isEn
            ? `Imported ${mappedHist.length} audited historical year(s) into Brownfield baseline!`
            : `${mappedHist.length} exercício(s) histórico(s) importado(s) com sucesso!`,
        );
        return;
      }

      const res = await projectsApi.extractCompanyDocument(file);
      const multi = (res.extracted as unknown as { historical_years?: Array<Record<string, unknown>> })?.historical_years;
      if (Array.isArray(multi) && multi.length >= 2) {
        const mappedMulti: HistoricalFinancialYear[] = multi.map((r) => ({
          year: Number(r.year) || new Date().getFullYear() - 1,
          revenue: Number(r.revenue || 0),
          opex: Number(r.opex || 0),
          ebitda: Number(r.ebitda || 0),
          net_income: Number(r.net_income || 0),
          total_assets: Number(r.total_assets || 0),
          total_debt: Number(r.debt_total || 0),
          equity: Number(r.equity || 0),
          cash: Number(r.cash || 0),
        }));
        const latest = mappedMulti[mappedMulti.length - 1]!;
        onChange({
          ...values,
          baseline_revenue_without_project: latest.revenue > 0 ? String(latest.revenue) : values.baseline_revenue_without_project,
          baseline_opex_without_project: latest.opex > 0 ? String(latest.opex) : values.baseline_opex_without_project,
          existing_assets_value: (latest.total_assets ?? 0) > 0 ? String(latest.total_assets) : values.existing_assets_value,
          existing_debt_balance: (latest.total_debt ?? 0) > 0 ? String(latest.total_debt) : values.existing_debt_balance,
          historical_financials: mappedMulti,
        });
        toast.success(
          isEn
            ? `Extracted ${mappedMulti.length} historical year(s) from ${file.name}!`
            : `${mappedMulti.length} exercício(s) histórico(s) extraído(s) de ${file.name}!`,
        );
        return;
      }

      const num = res.extracted?.financial_metrics?.numeric;
      if (!num || Object.keys(num).length === 0) {
        toast.info(
          isEn
            ? "Document read, but numeric Balance Sheet / Income Statement totals were not recognized."
            : "Documento lido, mas não foram detectados totais numéricos de Balanço/DRE.",
        );
        return;
      }

      const yearNow = new Date().getFullYear() - 1;
      const rev = num.revenue ?? 0;
      const opex = num.opex ?? (num.ebitda ? Math.max(0, rev - num.ebitda) : 0);
      const ebitda = num.ebitda ?? Math.max(0, rev - opex);
      const assets = num.total_assets ?? 0;
      const debt = num.total_debt ?? 0;
      const eq = num.equity ?? Math.max(0, assets - debt);
      const cash = num.cash ?? 0;
      const netInc = num.net_income ?? 0;

      const existingIdx = values.historical_financials.findIndex((r) => r.year === yearNow);
      const newRow: HistoricalFinancialYear = {
        year: yearNow,
        revenue: rev,
        opex,
        ebitda,
        net_income: netInc,
        total_assets: assets,
        total_debt: debt,
        equity: eq,
        cash,
      };
      const nextHist =
        existingIdx >= 0
          ? values.historical_financials.map((r, i) => (i === existingIdx ? newRow : r))
          : [...values.historical_financials, newRow].sort((a, b) => a.year - b.year);

      onChange({
        ...values,
        baseline_revenue_without_project: rev > 0 ? String(rev) : values.baseline_revenue_without_project,
        baseline_opex_without_project: opex > 0 ? String(opex) : values.baseline_opex_without_project,
        existing_assets_value: assets > 0 ? String(assets) : values.existing_assets_value,
        existing_debt_balance: debt > 0 ? String(debt) : values.existing_debt_balance,
        existing_cash_balance: cash > 0 ? String(cash) : values.existing_cash_balance,
        historical_financials: nextHist,
      });
      toast.success(
        isEn
          ? "Balance Sheet / Income Statement numbers imported into Expansion baseline!"
          : "Dados do Balanço/DRE importados para a Linha de Base da Expansão!",
      );
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : isEn ? "Import failed" : "Erro ao importar Balanço");
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="rounded-xl border border-amber-200/90 bg-gradient-to-br from-amber-50/50 via-white to-teal-50/40 p-4 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-amber-700" />
            <h3 className="text-sm font-bold text-[#011636]">
              {isEn
                ? "Operating Company Baseline & Historicals (Expansion / Brownfield)"
                : "Dados da Empresa em Operação & Histórico (Expansão / Brownfield)"}
            </h3>
            <Badge variant="warning">UNIDO Mód. 6</Badge>
          </div>
          <p className="mt-0.5 text-xs text-zinc-600">
            {isEn
              ? "Import your Balance Sheet / Income Statement or enter audited history, existing debt service and transition downtime to compute true Incremental NPV, IRR & Consolidated DSCR."
              : "Importe o Balanço/DRE ou preencha o histórico auditado, dívida pré-existente e paragem técnica para apurar VPL Incremental, TIR Incremental e DSCR Consolidado."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,.xlsx,.xlsm,.csv,.txt"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void handleImportBalanco(f);
              e.target.value = "";
            }}
          />
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={() => void handleDownloadTemplate()}
          >
            {isEn ? "5-Yr Excel Template" : "Modelo Excel 5 Anos"}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            loading={importing}
            onClick={() => fileRef.current?.click()}
          >
            <FileUp className="h-3.5 w-3.5 text-sky-700" />
            {isEn ? "Import History (XLSX/PDF/DOCX)" : "Importar Balanço / Excel Multi-Ano"}
          </Button>
          {canRun ? (
            <Button type="button" size="sm" loading={calculating} onClick={() => void onCalculate()}>
              <Play className="h-3.5 w-3.5" />
              {isEn ? "Recalculate Incremental" : "Calcular Viabilidade Incremental"}
            </Button>
          ) : null}
        </div>
      </div>

      {/* Block 1: Baseline Without-Project + Existing Balance Sheet */}
      <div className="rounded-xl border border-zinc-200/80 bg-white p-3.5 space-y-3">
        <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          {isEn
            ? `1. Current Operations ("Without-Project") & Existing Debt (${currency})`
            : `1. Operação Actual ("Sem Projecto") & Dívida Pré-Existente (${currency})`}
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input
            label={isEn ? "Current Revenue / Yr (Without)" : "Receita Actual / Ano (Sem Proj.)"}
            type="number"
            min={0}
            value={values.baseline_revenue_without_project}
            onChange={(e) => setField("baseline_revenue_without_project", e.target.value)}
          />
          <Input
            label={isEn ? "Current OPEX / Yr (Without)" : "OPEX Actual / Ano (Sem Proj.)"}
            type="number"
            min={0}
            value={values.baseline_opex_without_project}
            onChange={(e) => setField("baseline_opex_without_project", e.target.value)}
          />
          <Input
            label={isEn ? "Inertial Baseline Growth (%/yr)" : "Crescimento Inercial Sem Proj. (%/ano)"}
            type="number"
            step="0.5"
            min={-25}
            max={35}
            value={values.baseline_revenue_growth_pct}
            onChange={(e) => setField("baseline_revenue_growth_pct", e.target.value)}
          />
          <Input
            label={isEn ? "Existing Net Assets Value" : "Activos Existentes (Valor Actual)"}
            type="number"
            min={0}
            value={values.existing_assets_value}
            onChange={(e) => setField("existing_assets_value", e.target.value)}
          />
          <Input
            label={isEn ? "Existing Bank Debt Balance" : "Dívida Bancária Existente (Saldo)"}
            type="number"
            min={0}
            value={values.existing_debt_balance}
            onChange={(e) => setField("existing_debt_balance", e.target.value)}
          />
          <Input
            label={isEn ? "Annual Service of Existing Debt" : "Prestação Anual Dívida Antiga"}
            type="number"
            min={0}
            value={values.existing_debt_annual_service}
            onChange={(e) => setField("existing_debt_annual_service", e.target.value)}
          />
          <Input
            label={isEn ? "Remaining Debt Years" : "Anos Remanescentes Dívida Antiga"}
            type="number"
            min={0}
            max={50}
            value={values.existing_debt_remaining_years}
            onChange={(e) => setField("existing_debt_remaining_years", e.target.value)}
          />
          <Input
            label={isEn ? "Existing Cash Balance" : "Caixa / Disponibilidades Actuais"}
            type="number"
            min={0}
            value={values.existing_cash_balance}
            onChange={(e) => setField("existing_cash_balance", e.target.value)}
          />
        </div>
      </div>

      {/* Block 2: Operational Capacity, Transition Downtime & Internal Funding */}
      <div className="rounded-xl border border-zinc-200/80 bg-white p-3.5 space-y-3">
        <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          {isEn
            ? "2. Capacity Utilization, Transition Downtime & Internal Funding"
            : "2. Capacidade Instalada, Transição & Autofinanciamento"}
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Input
            label={isEn ? "Current Capacity Used (%)" : "Uso Capacidade Actual (%)"}
            type="number"
            min={0}
            max={100}
            value={values.current_capacity_utilization_pct}
            onChange={(e) => setField("current_capacity_utilization_pct", e.target.value)}
          />
          <Input
            label={isEn ? "Retrofit Downtime (Months Y1)" : "Meses Paragem / Obras (Ano 1)"}
            type="number"
            min={0}
            max={12}
            value={values.expansion_downtime_months}
            onChange={(e) => setField("expansion_downtime_months", e.target.value)}
          />
          <Input
            label={isEn ? "Old Equipment Disposal" : "Venda / Abate Activos Antigos"}
            type="number"
            min={0}
            value={values.asset_disposal_proceeds}
            onChange={(e) => setField("asset_disposal_proceeds", e.target.value)}
          />
          <Input
            label={isEn ? "Retained Earnings Contrib." : "Autofinanciamento (Lucros Ret.)"}
            type="number"
            min={0}
            value={values.retained_earnings_contribution}
            onChange={(e) => setField("retained_earnings_contribution", e.target.value)}
          />
          <Input
            label={isEn ? "Existing Working Capital" : "Fundo de Maneio Actual"}
            type="number"
            value={values.existing_working_capital}
            onChange={(e) => setField("existing_working_capital", e.target.value)}
          />
        </div>
      </div>

      {/* Block 3: Audited Multi-Year Historical Financials */}
      <div className="rounded-xl border border-zinc-200/80 bg-white p-3.5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              {isEn
                ? "3. Historical Financial Statements (Last 2–3 Audited Years)"
                : "3. Histórico Auditado (Últimos 2–3 Exercícios da Empresa)"}
            </p>
            <p className="text-[11px] text-zinc-500">
              {isEn
                ? "Automatically computes Historical Revenue/EBITDA CAGR, Leverage (D/E) and seeds baseline if empty."
                : "Calcula CAGR Histórico de Receita/EBITDA, alavancagem actual (Dívida/CP) e alimenta a linha de base."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {values.historical_financials.length > 0 ? (
              <Button type="button" size="sm" variant="outline" onClick={syncBaselineFromLatestHistory}>
                <Copy className="h-3.5 w-3.5" />
                {isEn ? "Copy Last Year → Baseline" : "Copiar Último Ano → Linha Base"}
              </Button>
            ) : null}
            <Button type="button" size="sm" variant="outline" onClick={addHistYear}>
              <Plus className="h-3.5 w-3.5" />
              {isEn ? "Add Fiscal Year" : "Adicionar Exercício"}
            </Button>
          </div>
        </div>

        {values.historical_financials.length === 0 ? (
          <div className="rounded-lg border border-dashed border-zinc-200 bg-zinc-50/70 px-4 py-5 text-center text-xs text-zinc-500">
            {isEn
              ? "No historical years registered yet. Click «Add Fiscal Year» or import a Balance Sheet PDF above."
              : "Sem exercícios históricos registados. Clique em «Adicionar Exercício» ou importe um Balanço PDF acima."}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-[780px] w-full text-xs">
              <thead>
                <tr className="border-b border-zinc-200 text-left text-[10px] font-bold uppercase text-zinc-500">
                  <th className="py-2 pr-2">{isEn ? "Year" : "Ano"}</th>
                  <th className="py-2 pr-2">{isEn ? "Revenue" : "Receita"}</th>
                  <th className="py-2 pr-2">OPEX</th>
                  <th className="py-2 pr-2">EBITDA</th>
                  <th className="py-2 pr-2">{isEn ? "Net Inc." : "Res. Líq."}</th>
                  <th className="py-2 pr-2">{isEn ? "Total Assets" : "Activo Total"}</th>
                  <th className="py-2 pr-2">{isEn ? "Debt" : "Dívida"}</th>
                  <th className="py-2 pr-2">{isEn ? "Equity" : "Cap. Próprio"}</th>
                  <th className="py-2 text-right">{isEn ? "Del" : "Rem."}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {values.historical_financials.map((row, idx) => (
                  <tr key={`${row.year}-${idx}`}>
                    <td className="py-1.5 pr-1.5 w-20">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs"
                        value={row.year}
                        onChange={(e) => updateHistRow(idx, "year", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.revenue}
                        onChange={(e) => updateHistRow(idx, "revenue", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.opex}
                        onChange={(e) => updateHistRow(idx, "opex", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5 font-mono text-zinc-700">
                      {Math.round(row.ebitda ?? row.revenue - row.opex).toLocaleString()}
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.net_income ?? 0}
                        onChange={(e) => updateHistRow(idx, "net_income", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.total_assets ?? 0}
                        onChange={(e) => updateHistRow(idx, "total_assets", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.total_debt ?? 0}
                        onChange={(e) => updateHistRow(idx, "total_debt", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 pr-1.5">
                      <input
                        type="number"
                        className="w-full rounded-md border border-zinc-200 px-2 py-1 text-xs tabular-nums"
                        value={row.equity ?? 0}
                        onChange={(e) => updateHistRow(idx, "equity", e.target.value)}
                      />
                    </td>
                    <td className="py-1.5 text-right">
                      <button
                        type="button"
                        onClick={() => removeHistYear(idx)}
                        className="rounded p-1 text-rose-500 hover:bg-rose-50"
                        aria-label="Remover exercício"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
