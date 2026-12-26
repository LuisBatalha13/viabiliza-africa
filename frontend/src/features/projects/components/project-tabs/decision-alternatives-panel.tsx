"use client";

import { useState } from "react";
import { ArrowsLeftRight, CheckCircle, SlidersHorizontal } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  RiskProfile,
  VdiAlternativeInput,
  VdiAlternativesComparisonResponse,
} from "@/lib/types/decision";
import { cn } from "@/lib/utils/cn";

const INITIAL_EDITABLE_ALTS: VdiAlternativeInput[] = [
  {
    code: "LEASE_EXISTING",
    label: "Arrendar Instalações Existentes",
    description: "Reduz CAPEX inicial em troca de renda operacional.",
    capex_multiplier: 0.45,
    opex_multiplier: 1.14,
    revenue_multiplier: 0.95,
    implementation_months: 3,
    ramp_months: 2,
    risk_level: "MODERADO",
  },
  {
    code: "ACQUIRE_OPERATING",
    label: "Adquirir Empresa Operacional",
    description: "Entrada imediata com carteira activa mediante prémio de aquisição.",
    capex_multiplier: 1.15,
    opex_multiplier: 0.98,
    revenue_multiplier: 1.05,
    implementation_months: 4,
    ramp_months: 0,
    risk_level: "MODERADO-ALTO",
  },
  {
    code: "OUTSOURCE_PRODUCTION",
    label: "Terceirizar Produção / Operação",
    description: "Modelo asset-light com CAPEX mínimo e maior custo variável.",
    capex_multiplier: 0.25,
    opex_multiplier: 1.24,
    revenue_multiplier: 0.90,
    implementation_months: 2,
    ramp_months: 1,
    risk_level: "BAIXO-MODERADO",
  },
];

export function DecisionAlternativesPanel({
  projectId,
  currency,
  riskProfile,
}: {
  projectId: string;
  currency: string;
  riskProfile: RiskProfile;
}) {
  const { locale, intlLocale } = useI18n();
  const [loading, setLoading] = useState(false);
  const [showEditor, setShowEditor] = useState(false);
  const [alts, setAlts] = useState<VdiAlternativeInput[]>(INITIAL_EDITABLE_ALTS);
  const [result, setResult] = useState<VdiAlternativesComparisonResponse | null>(null);

  const fmtMoney = (v: number, ccy?: string) =>
    `${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)} ${ccy || currency}`;

  async function handleCompare(useCustom: boolean) {
    setLoading(true);
    try {
      const res = await decisionApi.compareAlternatives(projectId, {
        risk_profile: riskProfile,
        alternatives: useCustom ? alts : undefined,
      });
      setResult(res);
      toast.success(
        tri(
          locale,
          `Alternativa superior: ${res.recommended_label}`,
          `Superior alternative: ${res.recommended_label}`,
          `Alternative supérieure : ${res.recommended_label}`,
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Execute primeiro o cálculo financeiro do projecto.", "Run financial analysis first.", "Exécutez d'abord l'analyse."),
      );
    } finally {
      setLoading(false);
    }
  }

  function updateAltField(index: number, field: keyof VdiAlternativeInput, value: number) {
    setAlts((prev) => prev.map((item, i) => (i === index ? { ...item, [field]: value } : item)));
  }

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <ArrowsLeftRight className="h-4 w-4 text-emerald-700 dark:text-emerald-400" weight="bold" />
            <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
              {tri(
                locale,
                "Comparador de Alternativas de Investimento (Construir vs. Arrendar vs. Adquirir vs. Terceirizar vs. Não Investir)",
                "Investment Alternatives Workbench (Build vs. Lease vs. Acquire vs. Outsource vs. Do Not Invest)",
                "Comparateur d'Alternatives d'Investissement",
              )}
            </h3>
          </div>
          <p className="max-w-2xl text-xs text-zinc-600 dark:text-zinc-400">
            {tri(
              locale,
              "Avalia se existe uma alternativa economicamente superior sob exactamente o mesmo horizonte e TMA/WACC — incluindo «Não Investir» como opção legítima.",
              "Tests whether a superior alternative exists under identical horizon and WACC — including «Do Not Invest» as a legitimate benchmark.",
              "Évalue les alternatives sous un horizon et un WACC identiques, incluant l'option «Ne Pas Investir».",
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="outline" onClick={() => setShowEditor((v) => !v)}>
            <SlidersHorizontal className="h-3.5 w-3.5" />
            {showEditor
              ? tri(locale, "Ocultar Parâmetros", "Hide Parameters", "Masquer")
              : tri(locale, "Ajustar Parâmetros", "Customize Parameters", "Ajuster")}
          </Button>
          <Button size="sm" loading={loading} onClick={() => void handleCompare(showEditor)} className="bg-emerald-700 text-white hover:bg-emerald-800">
            <ArrowsLeftRight className="h-3.5 w-3.5" />
            {tri(locale, "Comparar Alternativas", "Compare Alternatives", "Comparer")}
          </Button>
        </div>
      </div>

      {showEditor ? (
        <div className="grid gap-3 rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3 dark:border-zinc-800 dark:bg-zinc-900/50 md:grid-cols-3">
          {alts.map((alt, idx) => (
            <div key={alt.code} className="space-y-2 rounded-lg border border-zinc-200 bg-white p-3 text-xs dark:border-zinc-800 dark:bg-zinc-950">
              <p className="font-bold text-zinc-900 dark:text-zinc-100">{alt.label}</p>
              <div className="grid grid-cols-3 gap-1.5">
                <label className="space-y-0.5">
                  <span className="text-[10px] text-zinc-500">CAPEX (x)</span>
                  <input
                    type="number"
                    step="0.05"
                    min="0.05"
                    max="3"
                    value={alt.capex_multiplier}
                    onChange={(e) => updateAltField(idx, "capex_multiplier", Number(e.target.value) || 0.5)}
                    className="w-full rounded border border-zinc-300 bg-white px-1.5 py-1 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
                  />
                </label>
                <label className="space-y-0.5">
                  <span className="text-[10px] text-zinc-500">OPEX (x)</span>
                  <input
                    type="number"
                    step="0.02"
                    min="0.2"
                    max="3"
                    value={alt.opex_multiplier}
                    onChange={(e) => updateAltField(idx, "opex_multiplier", Number(e.target.value) || 1)}
                    className="w-full rounded border border-zinc-300 bg-white px-1.5 py-1 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
                  />
                </label>
                <label className="space-y-0.5">
                  <span className="text-[10px] text-zinc-500">Receita (x)</span>
                  <input
                    type="number"
                    step="0.05"
                    min="0.2"
                    max="3"
                    value={alt.revenue_multiplier}
                    onChange={(e) => updateAltField(idx, "revenue_multiplier", Number(e.target.value) || 1)}
                    className="w-full rounded border border-zinc-300 bg-white px-1.5 py-1 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
                  />
                </label>
              </div>
            </div>
          ))}
        </div>
      ) : null}

      {result ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200">
            <CheckCircle className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700 dark:text-emerald-400" weight="fill" />
            <div>
              <p className="font-bold">
                {tri(locale, "Alternativa Recomendada:", "Recommended Alternative:", "Alternative Recommandée :")}{" "}
                {result.recommended_label}
              </p>
              <p className="mt-0.5 text-[11px] opacity-90">{result.selection_rationale}</p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-zinc-200 text-[10px] uppercase tracking-wider text-zinc-500 dark:border-zinc-800">
                  <th className="py-2 pr-3">Alternativa</th>
                  <th className="py-2 pr-3 text-right">CAPEX</th>
                  <th className="py-2 pr-3 text-right">VAL / VPL</th>
                  <th className="py-2 pr-3 text-right">TIR</th>
                  <th className="py-2 pr-3 text-right">DSCR Mín.</th>
                  <th className="py-2 pr-3 text-right">IR (PI)</th>
                  <th className="py-2 pr-3 text-right">Prazo</th>
                  <th className="py-2 text-right">Risco</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800/80">
                {result.alternatives.map((alt) => {
                  const isRec = alt.code === result.recommended_code;
                  return (
                    <tr key={alt.code} className={isRec ? "bg-emerald-50/50 font-semibold dark:bg-emerald-950/20" : ""}>
                      <td className="py-2 pr-3 text-zinc-900 dark:text-zinc-100">
                        <div className="flex items-center gap-1.5">
                          <span>{alt.label}</span>
                          {isRec ? (
                            <span className="rounded bg-emerald-700 px-1.5 py-0.5 font-mono text-[9px] font-bold text-white">
                              MELHOR
                            </span>
                          ) : null}
                        </div>
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {fmtMoney(alt.capital_required, result.currency)}
                      </td>
                      <td
                        className={cn(
                          "py-2 pr-3 text-right font-mono tabular-nums",
                          alt.val < 0 ? "text-red-600 dark:text-red-400" : "text-zinc-900 dark:text-zinc-100",
                        )}
                      >
                        {fmtMoney(alt.val, result.currency)}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {alt.tir_pct !== null ? `${alt.tir_pct.toFixed(1)}%` : "—"}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {alt.dscr_min !== null ? `${alt.dscr_min.toFixed(2)}x` : "—"}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {alt.profitability_index.toFixed(2)}x
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-500">
                        {alt.parameters.implementation_months}m
                      </td>
                      <td className="py-2 text-right font-mono text-[10px] text-zinc-600 dark:text-zinc-400">
                        {alt.risk_level}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="text-[10px] text-zinc-500">{result.methodology_note}</p>
        </div>
      ) : null}
    </Card>
  );
}
