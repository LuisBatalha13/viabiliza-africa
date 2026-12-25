"use client";

import { useRef, useState } from "react";
import { toast } from "sonner";
import { Building2, Copy, FileUp, Play, Plus, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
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
  const { intlLocale } = useI18n();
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
      tri(
        locale,
        `Linha de base preenchida a partir de ${latest.year}.`,
        `Baseline copied from ${latest.year} audited figures.`,
        `Ligne de base renseignée à partir des données ${latest.year}.`,
      ),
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
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao baixar modelo", "Template error", "Erreur lors du téléchargement du modèle"),
      );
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
          tri(
            locale,
            `${mappedHist.length} exercício(s) histórico(s) importado(s) com sucesso!`,
            `Imported ${mappedHist.length} audited historical year(s) into Brownfield baseline!`,
            `${mappedHist.length} exercice(s) historique(s) importé(s) dans la base Brownfield !`,
          ),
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
          tri(
            locale,
            `${mappedMulti.length} exercício(s) histórico(s) extraído(s) de ${file.name}!`,
            `Extracted ${mappedMulti.length} historical year(s) from ${file.name}!`,
            `${mappedMulti.length} exercice(s) historique(s) extrait(s) de ${file.name} !`,
          ),
        );
        return;
      }

      const num = res.extracted?.financial_metrics?.numeric;
      if (!num || Object.keys(num).length === 0) {
        toast.info(
          tri(
            locale,
            "Documento lido, mas não foram detectados totais numéricos de Balanço/DRE.",
            "Document read, but numeric Balance Sheet / Income Statement totals were not recognized.",
            "Document lu, mais les totaux numériques du Bilan / Compte de résultat n'ont pas été détectés.",
          ),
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
        tri(
          locale,
          "Dados do Balanço/DRE importados para a Linha de Base da Expansão!",
          "Balance Sheet / Income Statement numbers imported into Expansion baseline!",
          "Données du Bilan / Compte de résultat importées dans la base d'Expansion !",
        ),
      );
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao importar Balanço", "Import failed", "Échec de l'importation du bilan"),
      );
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
              {tri(
                locale,
                "Dados da Empresa em Operação & Histórico (Expansão / Brownfield)",
                "Operating Company Baseline & Historicals (Expansion / Brownfield)",
                "Base de l'Entreprise en Activité & Historique (Expansion / Brownfield)",
              )}
            </h3>
            <Badge variant="warning">{tri(locale, "UNIDO Mód. 6", "UNIDO Mod. 6", "ONUDI Mod. 6")}</Badge>
          </div>
          <p className="mt-0.5 text-xs text-zinc-600">
            {tri(
              locale,
              "Importe o Balanço/DRE ou preencha o histórico auditado, dívida pré-existente e paragem técnica para apurar VPL Incremental, TIR Incremental e DSCR Consolidado.",
              "Import your Balance Sheet / Income Statement or enter audited history, existing debt service and transition downtime to compute true Incremental NPV, IRR & Consolidated DSCR.",
              "Importez votre Bilan / Compte de résultat ou saisissez l'historique audité, le service de la dette existante et l'arrêt technique pour calculer VAN Incrémentale, TRI et DSCR Consolidé.",
            )}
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
            {tri(locale, "Modelo Excel 5 Anos", "5-Yr Excel Template", "Modèle Excel 5 Ans")}
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            loading={importing}
            onClick={() => fileRef.current?.click()}
          >
            <FileUp className="h-3.5 w-3.5 text-sky-700" />
            {tri(locale, "Importar Balanço / Excel Multi-Ano", "Import History (XLSX/PDF/DOCX)", "Importer Historique (XLSX/PDF/DOCX)")}
          </Button>
          {canRun ? (
            <Button type="button" size="sm" loading={calculating} onClick={() => void onCalculate()}>
              <Play className="h-3.5 w-3.5" />
              {tri(locale, "Calcular Viabilidade Incremental", "Recalculate Incremental", "Recalculer l'Incrémental")}
            </Button>
          ) : null}
        </div>
      </div>

      {/* Block 1: Baseline Without-Project + Existing Balance Sheet */}
      <div className="rounded-xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-3.5 space-y-3">
        <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          {tri(
            locale,
            `1. Operação Actual ("Sem Projecto") & Dívida Pré-Existente (${currency})`,
            `1. Current Operations ("Without-Project") & Existing Debt (${currency})`,
            `1. Exploitation Actuelle (« Sans Projet ») & Dette Existante (${currency})`,
          )}
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input
            label={tri(locale, "Receita Actual / Ano (Sem Proj.)", "Current Revenue / Yr (Without)", "Revenu Actuel / An (Sans Proj.)")}
            type="number"
            min={0}
            value={values.baseline_revenue_without_project}
            onChange={(e) => setField("baseline_revenue_without_project", e.target.value)}
          />
          <Input
            label={tri(locale, "OPEX Actual / Ano (Sem Proj.)", "Current OPEX / Yr (Without)", "OPEX Actuel / An (Sans Proj.)")}
            type="number"
            min={0}
            value={values.baseline_opex_without_project}
            onChange={(e) => setField("baseline_opex_without_project", e.target.value)}
          />
          <Input
            label={tri(locale, "Crescimento Inercial Sem Proj. (%/ano)", "Inertial Baseline Growth (%/yr)", "Croissance Inertielle (%/an)")}
            type="number"
            step="0.5"
            min={-25}
            max={35}
            value={values.baseline_revenue_growth_pct}
            onChange={(e) => setField("baseline_revenue_growth_pct", e.target.value)}
          />
          <Input
            label={tri(locale, "Activos Existentes (Valor Actual)", "Existing Net Assets Value", "Actifs Existants (Valeur Nette)")}
            type="number"
            min={0}
            value={values.existing_assets_value}
            onChange={(e) => setField("existing_assets_value", e.target.value)}
          />
          <Input
            label={tri(locale, "Dívida Bancária Existente (Saldo)", "Existing Bank Debt Balance", "Dette Bancaire Existante (Solde)")}
            type="number"
            min={0}
            value={values.existing_debt_balance}
            onChange={(e) => setField("existing_debt_balance", e.target.value)}
          />
          <Input
            label={tri(locale, "Prestação Anual Dívida Antiga", "Annual Service of Existing Debt", "Service Annuel Dette Existante")}
            type="number"
            min={0}
            value={values.existing_debt_annual_service}
            onChange={(e) => setField("existing_debt_annual_service", e.target.value)}
          />
          <Input
            label={tri(locale, "Anos Remanescentes Dívida Antiga", "Remaining Debt Years", "Années Restantes de Dette")}
            type="number"
            min={0}
            max={50}
            value={values.existing_debt_remaining_years}
            onChange={(e) => setField("existing_debt_remaining_years", e.target.value)}
          />
          <Input
            label={tri(locale, "Caixa / Disponibilidades Actuais", "Existing Cash Balance", "Trésorerie Existante")}
            type="number"
            min={0}
            value={values.existing_cash_balance}
            onChange={(e) => setField("existing_cash_balance", e.target.value)}
          />
        </div>
      </div>

      {/* Block 2: Operational Capacity, Transition Downtime & Internal Funding */}
      <div className="rounded-xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-3.5 space-y-3">
        <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
          {tri(
            locale,
            "2. Capacidade Instalada, Transição & Autofinanciamento",
            "2. Capacity Utilization, Transition Downtime & Internal Funding",
            "2. Capacité Installée, Transition & Autofinancement",
          )}
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Input
            label={tri(locale, "Uso Capacidade Actual (%)", "Current Capacity Used (%)", "Utilisation Capacité (%)")}
            type="number"
            min={0}
            max={100}
            value={values.current_capacity_utilization_pct}
            onChange={(e) => setField("current_capacity_utilization_pct", e.target.value)}
          />
          <Input
            label={tri(locale, "Meses Paragem / Obras (Ano 1)", "Retrofit Downtime (Months Y1)", "Arrêt Travaux (Mois An 1)")}
            type="number"
            min={0}
            max={12}
            value={values.expansion_downtime_months}
            onChange={(e) => setField("expansion_downtime_months", e.target.value)}
          />
          <Input
            label={tri(locale, "Venda / Abate Activos Antigos", "Old Equipment Disposal", "Cession Anciens Équipements")}
            type="number"
            min={0}
            value={values.asset_disposal_proceeds}
            onChange={(e) => setField("asset_disposal_proceeds", e.target.value)}
          />
          <Input
            label={tri(locale, "Autofinanciamento (Lucros Ret.)", "Retained Earnings Contrib.", "Autofinancement (Bénéfices)")}
            type="number"
            min={0}
            value={values.retained_earnings_contribution}
            onChange={(e) => setField("retained_earnings_contribution", e.target.value)}
          />
          <Input
            label={tri(locale, "Fundo de Maneio Actual", "Existing Working Capital", "Fonds de Roulement Actuel")}
            type="number"
            value={values.existing_working_capital}
            onChange={(e) => setField("existing_working_capital", e.target.value)}
          />
        </div>
      </div>

      {/* Block 3: Audited Multi-Year Historical Financials */}
      <div className="rounded-xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-3.5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              {tri(
                locale,
                "3. Histórico Auditado (Últimos 2–3 Exercícios da Empresa)",
                "3. Historical Financial Statements (Last 2–3 Audited Years)",
                "3. Historique Audité (2–3 Derniers Exercices)",
              )}
            </p>
            <p className="text-[11px] text-zinc-500">
              {tri(
                locale,
                "Calcula CAGR Histórico de Receita/EBITDA, alavancagem actual (Dívida/CP) e alimenta a linha de base.",
                "Automatically computes Historical Revenue/EBITDA CAGR, Leverage (D/E) and seeds baseline if empty.",
                "Calcule le TCAC historique Revenu/EBITDA, le levier (Dette/FP) et pré-remplit la base.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {values.historical_financials.length > 0 ? (
              <Button type="button" size="sm" variant="outline" onClick={syncBaselineFromLatestHistory}>
                <Copy className="h-3.5 w-3.5" />
                {tri(locale, "Copiar Último Ano → Linha Base", "Copy Last Year → Baseline", "Copier Dernier An → Base")}
              </Button>
            ) : null}
            <Button type="button" size="sm" variant="outline" onClick={addHistYear}>
              <Plus className="h-3.5 w-3.5" />
              {tri(locale, "Adicionar Exercício", "Add Fiscal Year", "Ajouter Exercice")}
            </Button>
          </div>
        </div>

        {values.historical_financials.length === 0 ? (
          <div className="rounded-lg border border-dashed border-zinc-200 bg-zinc-50/70 px-4 py-5 text-center text-xs text-zinc-500">
            {tri(
              locale,
              "Sem exercícios históricos registados. Clique em «Adicionar Exercício» ou importe um Balanço PDF acima.",
              "No historical years registered yet. Click «Add Fiscal Year» or import a Balance Sheet PDF above.",
              "Aucun exercice historique enregistré. Cliquez sur « Ajouter Exercice » ou importez un Bilan PDF ci-dessus.",
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-[780px] w-full text-xs">
              <thead>
                <tr className="border-b border-zinc-200 text-left text-[10px] font-bold uppercase text-zinc-500">
                  <th className="py-2 pr-2">{tri(locale, "Ano", "Year", "Année")}</th>
                  <th className="py-2 pr-2">{tri(locale, "Receita", "Revenue", "Revenu")}</th>
                  <th className="py-2 pr-2">OPEX</th>
                  <th className="py-2 pr-2">EBITDA</th>
                  <th className="py-2 pr-2">{tri(locale, "Res. Líq.", "Net Inc.", "Rés. Net")}</th>
                  <th className="py-2 pr-2">{tri(locale, "Activo Total", "Total Assets", "Actif Total")}</th>
                  <th className="py-2 pr-2">{tri(locale, "Dívida", "Debt", "Dette")}</th>
                  <th className="py-2 pr-2">{tri(locale, "Cap. Próprio", "Equity", "Fonds Propres")}</th>
                  <th className="py-2 text-right">{tri(locale, "Rem.", "Del", "Suppr.")}</th>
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
                      {Math.round(row.ebitda ?? row.revenue - row.opex).toLocaleString(intlLocale)}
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
                        aria-label={tri(locale, "Remover exercício", "Remove fiscal year", "Supprimer l'exercice")}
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
