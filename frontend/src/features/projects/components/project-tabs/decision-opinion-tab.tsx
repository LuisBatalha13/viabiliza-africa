"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle,
  ClockCountdown,
  Prohibit,
  Scales,
  ShieldCheck,
  Sparkle,
  WarningCircle,
  Wrench,
} from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { BankabilityReadinessPanel } from "@/features/projects/components/project-tabs/bankability-readiness-panel";
import { CalculationLineagePanel } from "@/features/projects/components/project-tabs/calculation-lineage-panel";
import { DecisionAlternativesPanel } from "@/features/projects/components/project-tabs/decision-alternatives-panel";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  AssumptionStatus,
  DecisionCode,
  LicenseStatus,
  RiskProfile,
  VdiDecisionOpinionResponse,
  VdiHistoryItem,
} from "@/lib/types/decision";
import type { Project } from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";

const DECISION_STYLES: Record<
  DecisionCode,
  { badge: string; border: string; bg: string; labelPt: string; labelEn: string }
> = {
  GO: {
    badge: "bg-emerald-700 text-white",
    border: "border-emerald-300 dark:border-emerald-700/60",
    bg: "bg-emerald-50/70 dark:bg-emerald-950/30",
    labelPt: "GO — Prosseguir",
    labelEn: "GO — Proceed",
  },
  CONDITIONAL_GO: {
    badge: "bg-amber-600 text-white",
    border: "border-amber-300 dark:border-amber-700/60",
    bg: "bg-amber-50/70 dark:bg-amber-950/30",
    labelPt: "CONDITIONAL GO — Condicionado",
    labelEn: "CONDITIONAL GO — Conditional",
  },
  REDESIGN: {
    badge: "bg-orange-600 text-white",
    border: "border-orange-300 dark:border-orange-700/60",
    bg: "bg-orange-50/70 dark:bg-orange-950/30",
    labelPt: "REDESIGN — Reformular",
    labelEn: "REDESIGN — Restructure",
  },
  DEFER: {
    badge: "bg-sky-700 text-white",
    border: "border-sky-300 dark:border-sky-700/60",
    bg: "bg-sky-50/70 dark:bg-sky-950/30",
    labelPt: "DEFER — Adiar Decisão",
    labelEn: "DEFER — Postpone",
  },
  NO_GO: {
    badge: "bg-red-700 text-white",
    border: "border-red-300 dark:border-red-700/60",
    bg: "bg-red-50/70 dark:bg-red-950/30",
    labelPt: "NO-GO — Não Executar",
    labelEn: "NO-GO — Do Not Execute",
  },
};

const ASSUMPTION_BADGE: Record<AssumptionStatus, string> = {
  VERIFIED: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300",
  PLAUSIBLE: "bg-sky-100 text-sky-800 dark:bg-sky-950/60 dark:text-sky-300",
  UNVERIFIED: "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300",
  INCONSISTENT: "bg-red-100 text-red-800 dark:bg-red-950/60 dark:text-red-300",
};

function DecisionIcon({ code }: { code: DecisionCode }) {
  if (code === "GO") return <CheckCircle className="h-5 w-5 text-emerald-600 dark:text-emerald-400" weight="fill" />;
  if (code === "CONDITIONAL_GO") return <WarningCircle className="h-5 w-5 text-amber-600 dark:text-amber-400" weight="fill" />;
  if (code === "REDESIGN") return <Wrench className="h-5 w-5 text-orange-600 dark:text-orange-400" weight="fill" />;
  if (code === "DEFER") return <ClockCountdown className="h-5 w-5 text-sky-600 dark:text-sky-400" weight="fill" />;
  return <Prohibit className="h-5 w-5 text-red-600 dark:text-red-400" weight="fill" />;
}

export function DecisionOpinionTab({ project }: { project: Project }) {
  const { locale, intlLocale } = useI18n();
  const [riskProfile, setRiskProfile] = useState<RiskProfile>("dfi_balanced");
  const [licenseStatus, setLicenseStatus] = useState<LicenseStatus>("not_assessed");
  const [financingSecured, setFinancingSecured] = useState(true);
  const [activityProhibited, setActivityProhibited] = useState(false);
  const [includeAi, setIncludeAi] = useState(true);
  const [loading, setLoading] = useState(false);
  const [opinion, setOpinion] = useState<VdiDecisionOpinionResponse | null>(null);
  const [history, setHistory] = useState<VdiHistoryItem[]>([]);

  // Inline evidence editor state
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [evStatus, setEvStatus] = useState<AssumptionStatus>("VERIFIED");
  const [evSource, setEvSource] = useState("");
  const [evNotes, setEvNotes] = useState("");
  const [savingEv, setSavingEv] = useState(false);

  const loadHistory = useCallback(async () => {
    try {
      const res = await decisionApi.history(project.id, 10);
      setHistory(res.items || []);
    } catch {
      // ignore initial history load error
    }
  }, [project.id]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const handleEvaluate = useCallback(async () => {
    setLoading(true);
    try {
      const res = await decisionApi.evaluate(project.id, {
        risk_profile: riskProfile,
        regulatory_flags: {
          activity_prohibited: activityProhibited,
          mandatory_license_status: licenseStatus,
          financing_secured: financingSecured,
        },
        persist: true,
        include_ai_explanation: includeAi,
        locale,
      });
      setOpinion(res);
      toast.success(
        tri(
          locale,
          `Parecer VDI emitido: ${res.decision}`,
          `VDI opinion issued: ${res.decision}`,
          `Avis VDI émis : ${res.decision}`,
        ),
      );
      void loadHistory();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Execute primeiro o cálculo financeiro na aba Análise.",
              "Run the financial analysis first.",
              "Exécutez d'abord l'analyse financière.",
            ),
      );
    } finally {
      setLoading(false);
    }
  }, [project.id, riskProfile, activityProhibited, licenseStatus, financingSecured, includeAi, locale, loadHistory]);

  async function handleSaveEvidence(assumptionKey: string, reportedVal: string | number | null) {
    if (evStatus === "VERIFIED" && !evSource.trim()) {
      toast.error(tri(locale, "Informe a fonte documental para marcar como VERIFIED.", "Provide a source to mark VERIFIED.", "Indiquez la source."));
      return;
    }
    setSavingEv(true);
    try {
      await decisionApi.upsertEvidence(project.id, {
        assumption_key: assumptionKey,
        status: evStatus,
        reported_value: reportedVal,
        source: evSource.trim(),
        notes: evNotes.trim(),
      });
      toast.success(tri(locale, "Evidência registada. A recalcular parecer...", "Evidence saved. Re-evaluating...", "Preuve enregistrée."));
      setEditingKey(null);
      setEvSource("");
      setEvNotes("");
      await handleEvaluate();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gravar evidência.");
    } finally {
      setSavingEv(false);
    }
  }

  const fmtMoney = (v: number, ccy?: string) =>
    `${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)} ${ccy || project.currency}`;

  const dStyle = opinion ? DECISION_STYLES[opinion.decision] : null;

  return (
    <div className="space-y-5">
      {/* Header & Controls */}
      <Card className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Scales className="h-5 w-5 text-emerald-700 dark:text-emerald-400" weight="duotone" />
              <h2 className="font-display text-base font-bold text-zinc-900 dark:text-zinc-100">
                {tri(
                  locale,
                  "Viabiliza+ Decision Intelligence — Parecer Independente",
                  "Viabiliza+ Decision Intelligence — Independent Opinion",
                  "Viabiliza+ Decision Intelligence — Avis Indépendant",
                )}
              </h2>
            </div>
            <p className="max-w-2xl text-xs text-zinc-600 dark:text-zinc-300">
              {tri(
                locale,
                "O motor financeiro calcula, o motor de regras decide (GO / CONDITIONAL GO / REDESIGN / DEFER / NO-GO) e a IA explica sem alterar números nem contornar critérios eliminatórios.",
                "The financial engine computes, the rule engine decides (GO / CONDITIONAL GO / REDESIGN / DEFER / NO-GO), and AI explains without altering numbers or bypassing hard gates.",
                "Le moteur financier calcule, le moteur de règles décide et l'IA explique sans modifier les chiffres.",
              )}
            </p>
          </div>
          <Button onClick={() => void handleEvaluate()} loading={loading} className="bg-emerald-700 text-white hover:bg-emerald-800">
            <ShieldCheck className="h-4 w-4" weight="bold" />
            {tri(locale, "Emitir Parecer Independente", "Issue Independent Opinion", "Émettre l'Avis Indépendant")}
          </Button>
        </div>

        <div className="mt-4 grid gap-3 border-t border-zinc-200/80 pt-4 dark:border-zinc-800 sm:grid-cols-2 lg:grid-cols-4">
          <label className="space-y-1 text-xs">
            <span className="font-semibold text-zinc-700 dark:text-zinc-300">
              {tri(locale, "Perfil de Risco / Política", "Risk Profile", "Profil de Risque")}
            </span>
            <select
              value={riskProfile}
              onChange={(e) => setRiskProfile(e.target.value as RiskProfile)}
              className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
            >
              <option value="bank_conservative">{tri(locale, "Bancário Conservador (DSCR ≥ 1,25x)", "Bank Conservative (DSCR ≥ 1.25x)", "Banque Conservateur")}</option>
              <option value="dfi_balanced">{tri(locale, "DFI / Institucional Equilibrado (DSCR ≥ 1,15x)", "DFI Balanced (DSCR ≥ 1.15x)", "DFI Équilibré")}</option>
              <option value="private_equity">{tri(locale, "Private Equity / Risco (DSCR ≥ 1,10x)", "Private Equity (DSCR ≥ 1.10x)", "Private Equity")}</option>
            </select>
          </label>

          <label className="space-y-1 text-xs">
            <span className="font-semibold text-zinc-700 dark:text-zinc-300">
              {tri(locale, "Licença Obrigatória (Ambiental/Sectorial)", "Mandatory License", "Licence Obligatoire")}
            </span>
            <select
              value={licenseStatus}
              onChange={(e) => setLicenseStatus(e.target.value as LicenseStatus)}
              className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100"
            >
              <option value="not_assessed">{tri(locale, "Não avaliada", "Not assessed", "Non évaluée")}</option>
              <option value="approved">{tri(locale, "Aprovada / Emitida", "Approved", "Approuvée")}</option>
              <option value="pending">{tri(locale, "Pendente de emissão", "Pending", "En attente")}</option>
              <option value="refused">{tri(locale, "Recusada definitivamente (NO-GO)", "Refused (NO-GO)", "Refusée (NO-GO)")}</option>
            </select>
          </label>

          <div className="flex flex-col justify-center gap-2 pt-1 text-xs">
            <label className="inline-flex items-center gap-2 text-zinc-700 dark:text-zinc-300">
              <input
                type="checkbox"
                checked={financingSecured}
                onChange={(e) => setFinancingSecured(e.target.checked)}
                className="rounded border-zinc-300"
              />
              <span>{tri(locale, "Financiamento assegurado", "Financing secured", "Financement assuré")}</span>
            </label>
            <label className="inline-flex items-center gap-2 text-zinc-700 dark:text-zinc-300">
              <input
                type="checkbox"
                checked={activityProhibited}
                onChange={(e) => setActivityProhibited(e.target.checked)}
                className="rounded border-zinc-300"
              />
              <span>{tri(locale, "Actividade legalmente proibida", "Legally prohibited activity", "Activité interdite")}</span>
            </label>
          </div>

          <div className="flex flex-col justify-center gap-2 pt-1 text-xs">
            <label className="inline-flex items-center gap-2 text-zinc-700 dark:text-zinc-300">
              <input
                type="checkbox"
                checked={includeAi}
                onChange={(e) => setIncludeAi(e.target.checked)}
                className="rounded border-zinc-300"
              />
              <span className="inline-flex items-center gap-1">
                <Sparkle className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" weight="duotone" />
                {tri(locale, "Explicação Executiva Gemini", "Gemini Executive Explanation", "Explication Gemini")}
              </span>
            </label>
          </div>
        </div>
      </Card>

      {opinion && dStyle ? (
        <>
          {/* 1. Decision Banner + VIRI + Confidence */}
          <div className={cn("rounded-xl border p-5", dStyle.border, dStyle.bg)}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <DecisionIcon code={opinion.decision} />
                  <span className={cn("rounded-md px-2.5 py-0.5 font-mono text-xs font-bold tracking-wide", dStyle.badge)}>
                    {locale === "en" ? dStyle.labelEn : dStyle.labelPt}
                  </span>
                  <span className="rounded-md border border-zinc-300/80 bg-white/80 px-2 py-0.5 font-mono text-[10px] font-semibold text-zinc-700 dark:border-zinc-700 dark:bg-zinc-900/80 dark:text-zinc-300">
                    {opinion.model_version}
                  </span>
                </div>
                <p className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{opinion.decision_label}</p>
                <p className="text-[11px] text-zinc-600 dark:text-zinc-400">{opinion.independent_opinion.disclaimer}</p>
              </div>

              <div className="flex flex-wrap gap-3">
                <div className="rounded-lg border border-zinc-200/90 bg-white/90 px-3.5 py-2 text-right dark:border-zinc-800 dark:bg-zinc-900/90">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
                    VIRI (Experimental v1.0)
                  </p>
                  <p className="font-mono text-xl font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                    {opinion.viri.score.toFixed(1)}<span className="text-xs font-normal text-zinc-500">/100</span>
                  </p>
                  <p className="text-[10px] text-zinc-500">{opinion.viri.band}</p>
                </div>

                <div className="rounded-lg border border-zinc-200/90 bg-white/90 px-3.5 py-2 text-right dark:border-zinc-800 dark:bg-zinc-900/90">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
                    {tri(locale, "Confiança dos Dados", "Data Confidence", "Confiance Données")}
                  </p>
                  <p className="font-mono text-xl font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                    {opinion.independent_opinion["8_assessment_confidence"].level}
                  </p>
                  <p className="text-[10px] text-zinc-500">
                    {opinion.independent_opinion["8_assessment_confidence"].score_0_100}/100
                  </p>
                </div>
              </div>
            </div>

            {/* VIRI 5 Dimensions */}
            <div className="mt-4 grid gap-2 border-t border-black/5 pt-3 dark:border-white/10 sm:grid-cols-5">
              {(
                [
                  ["Rentabilidade (25%)", opinion.viri.dimensions.financial_profitability],
                  ["Resistência Stress (25%)", opinion.viri.dimensions.adverse_resilience],
                  ["Pressupostos (20%)", opinion.viri.dimensions.assumption_quality],
                  ["Financiamento (15%)", opinion.viri.dimensions.financing_capacity],
                  ["Execução/Legal (15%)", opinion.viri.dimensions.operational_execution],
                ] as const
              ).map(([lbl, score]) => (
                <div key={lbl} className="rounded-lg bg-white/80 p-2 dark:bg-zinc-900/70">
                  <div className="flex items-center justify-between text-[10px] font-medium text-zinc-600 dark:text-zinc-400">
                    <span>{lbl}</span>
                    <span className="font-mono font-bold text-zinc-900 dark:text-zinc-100">{score.toFixed(0)}</span>
                  </div>
                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
                    <div
                      className="h-full rounded-full bg-emerald-600 transition-[width] duration-300"
                      style={{ width: `${Math.max(2, Math.min(100, score))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* 2. Gemini Explanation (bound to deterministic verdict) */}
          {opinion.ai_explanation ? (
            <Card className="space-y-3 p-5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Sparkle className="h-4 w-4 text-emerald-600 dark:text-emerald-400" weight="fill" />
                  <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
                    {tri(locale, "Síntese Executiva para Comité de Crédito", "Credit Committee Executive Narrative", "Synthèse Comité de Crédit")}
                  </h3>
                </div>
                <span className="rounded bg-zinc-100 px-2 py-0.5 font-mono text-[10px] text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300">
                  {opinion.ai_explanation.engine} · {opinion.ai_explanation.bound_to_decision}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-zinc-700 dark:text-zinc-300">
                {opinion.ai_explanation.decision_narrative}
              </p>
              <div className="grid gap-3 pt-1 sm:grid-cols-2">
                <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
                    {tri(locale, "Vulnerabilidades Críticas", "Key Vulnerabilities", "Vulnérabilités Clés")}
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-zinc-700 dark:text-zinc-300">
                    {opinion.ai_explanation.key_vulnerabilities.map((v, i) => (
                      <li key={i}>{v}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
                    {tri(locale, "Plano de Acção Recomendado", "Actionable Roadmap", "Plan d'Action")}
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-zinc-700 dark:text-zinc-300">
                    {opinion.ai_explanation.actionable_roadmap.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </Card>
          ) : includeAi ? (
            <div className="rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-4 py-2.5 text-[11px] text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400">
              {tri(
                locale,
                "Síntese narrativa Gemini temporariamente indisponível nesta chamada — todos os indicadores, critérios eliminatórios, testes de stress e o veredicto determinístico acima permanecem 100% válidos.",
                "Gemini narrative synthesis was temporarily unavailable for this request — all deterministic metrics, hard gates, stress tests, and verdict above remain 100% valid.",
                "Synthèse narrative Gemini temporairement indisponible — le verdict déterministe ci-dessus reste 100% valide.",
              )}
            </div>
          ) : null}

          {/* 3. Hard Gates + Conditions + Redesign Actions */}
          {opinion.hard_gates.length > 0 ? (
            <Card className="space-y-3 p-5">
              <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
                {tri(locale, "Critérios Eliminatórios & Condições Vinculativas", "Hard Gates & Binding Conditions", "Critères Éliminatoires")}
              </h3>
              <div className="space-y-2">
                {opinion.hard_gates.map((g, i) => (
                  <div
                    key={`${g.code}-${i}`}
                    className={cn(
                      "flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs",
                      g.severity === "blocker"
                        ? "border-red-200 bg-red-50/70 text-red-900 dark:border-red-900/60 dark:bg-red-950/30 dark:text-red-200"
                        : "border-amber-200 bg-amber-50/70 text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200",
                    )}
                  >
                    <span>{g.detail}</span>
                    <span className="rounded bg-black/10 px-2 py-0.5 font-mono text-[10px] font-bold dark:bg-white/10">
                      {g.consequence}
                    </span>
                  </div>
                ))}
              </div>
            </Card>
          ) : null}

          {/* 4. 6-Scenario Standardized Stress Matrix */}
          <Card className="space-y-3 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
                {tri(locale, "Matriz de Testes de Resistência (6 Cenários)", "Standardized Stress Matrix (6 Scenarios)", "Matrice de Résistance (6 Scénarios)")}
              </h3>
              <span className="font-mono text-xs font-semibold text-emerald-700 dark:text-emerald-400">
                {opinion.stress_tests.adverse_scenarios_surviving}/{opinion.stress_tests.adverse_scenarios_tested}{" "}
                {tri(locale, "adversos aprovados", "adverse passed", "adverses réussis")} · {opinion.stress_tests.resilience_score_0_100}/100
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-200 text-[10px] uppercase tracking-wider text-zinc-500 dark:border-zinc-800">
                    <th className="py-2 pr-3">Cenário</th>
                    <th className="py-2 pr-3">Choque</th>
                    <th className="py-2 pr-3 text-right">VAL / VPL</th>
                    <th className="py-2 pr-3 text-right">TIR</th>
                    <th className="py-2 pr-3 text-right">DSCR Mín.</th>
                    <th className="py-2 text-right">Estado</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800/80">
                  {opinion.stress_tests.scenarios.map((sc) => (
                    <tr key={sc.code} className={sc.code === "BASE" ? "font-semibold" : ""}>
                      <td className="py-2 pr-3 text-zinc-900 dark:text-zinc-100">{sc.label}</td>
                      <td className="py-2 pr-3 text-zinc-500">{sc.shock_description}</td>
                      <td className={cn("py-2 pr-3 text-right font-mono tabular-nums", sc.val < 0 ? "text-red-600 dark:text-red-400" : "text-zinc-900 dark:text-zinc-100")}>
                        {fmtMoney(sc.val, opinion.independent_opinion["2_financial_rationale"].currency)}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {sc.tir_pct !== null ? `${sc.tir_pct.toFixed(1)}%` : "N/D"}
                      </td>
                      <td className="py-2 pr-3 text-right font-mono tabular-nums text-zinc-700 dark:text-zinc-300">
                        {sc.dscr_min !== null ? `${sc.dscr_min.toFixed(2)}x` : "—"}
                      </td>
                      <td className="py-2 text-right">
                        <span
                          className={cn(
                            "rounded px-2 py-0.5 font-mono text-[10px] font-bold",
                            sc.survives
                              ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300"
                              : "bg-red-100 text-red-800 dark:bg-red-950/60 dark:text-red-300",
                          )}
                        >
                          {sc.survives ? "PASS" : "QUEBRA"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {/* 5. Assumption Validation Matrix + Inline Evidence Capture */}
          <Card className="space-y-3 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
                {tri(locale, "Matriz de Validação de Pressupostos & Evidências", "Assumption Validation Matrix & Evidences", "Validation des Hypothèses")}
              </h3>
              <span className="font-mono text-xs text-zinc-600 dark:text-zinc-400">
                Score: {opinion.assumptions_validation.quality_score_0_100}/100
              </span>
            </div>
            <div className="space-y-2">
              {opinion.assumptions_validation.matrix.map((row) => (
                <div key={row.assumption_key} className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-0.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-bold text-zinc-900 dark:text-zinc-100">{row.label}</span>
                        <span className="font-mono text-[11px] text-zinc-600 dark:text-zinc-400">
                          {row.reported_value !== null ? `${row.reported_value} ${row.unit}` : "N/D"}
                        </span>
                        <span className={cn("rounded px-1.5 py-0.5 font-mono text-[10px] font-bold", ASSUMPTION_BADGE[row.status])}>
                          {row.status}
                        </span>
                      </div>
                      <p className="text-[11px] text-zinc-600 dark:text-zinc-400">{row.check_summary}</p>
                      {row.evidence?.source ? (
                        <p className="text-[11px] font-medium text-emerald-700 dark:text-emerald-400">
                          Fonte registada: {row.evidence.source}
                        </p>
                      ) : null}
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => {
                        setEditingKey(editingKey === row.assumption_key ? null : row.assumption_key);
                        setEvStatus(row.status === "INCONSISTENT" ? "VERIFIED" : "VERIFIED");
                        setEvSource(row.evidence?.source || "");
                        setEvNotes(row.evidence?.notes || "");
                      }}
                    >
                      {editingKey === row.assumption_key ? "Cancelar" : "Registar Evidência"}
                    </Button>
                  </div>

                  {editingKey === row.assumption_key ? (
                    <div className="mt-3 grid gap-2 border-t border-zinc-200/80 pt-3 dark:border-zinc-800 sm:grid-cols-3">
                      <select
                        value={evStatus}
                        onChange={(e) => setEvStatus(e.target.value as AssumptionStatus)}
                        className="rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs dark:border-zinc-700 dark:bg-zinc-900"
                      >
                        <option value="VERIFIED">VERIFIED (Comprovado)</option>
                        <option value="PLAUSIBLE">PLAUSIBLE (Coerente)</option>
                        <option value="UNVERIFIED">UNVERIFIED (Pendente)</option>
                        <option value="INCONSISTENT">INCONSISTENT (Inconsistente)</option>
                      </select>
                      <input
                        type="text"
                        value={evSource}
                        onChange={(e) => setEvSource(e.target.value)}
                        placeholder="Fonte documental (ex.: Proforma, BNA, INE)"
                        className="rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs dark:border-zinc-700 dark:bg-zinc-900"
                      />
                      <div className="flex gap-2">
                        <input
                          type="text"
                          value={evNotes}
                          onChange={(e) => setEvNotes(e.target.value)}
                          placeholder="Notas (opcional)"
                          className="min-w-0 flex-1 rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs dark:border-zinc-700 dark:bg-zinc-900"
                        />
                        <Button
                          size="sm"
                          loading={savingEv}
                          onClick={() => void handleSaveEvidence(row.assumption_key, row.reported_value)}
                        >
                          Gravar
                        </Button>
                      </div>
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          </Card>
        </>
      ) : (
        <Card className="p-8 text-center">
          <Scales className="mx-auto h-8 w-8 text-zinc-400" weight="duotone" />
          <p className="mt-2 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
            {tri(locale, "Pronto para emitir o Parecer Independente VDI", "Ready to issue the VDI Independent Opinion", "Prêt à émettre l'Avis VDI")}
          </p>
          <p className="mx-auto mt-1 max-w-lg text-xs text-zinc-500">
            {tri(
              locale,
              "Seleccione o perfil de risco e o estado de licenciamento acima e clique em «Emitir Parecer Independente» para testar pressupostos, 6 cenários de resistência e critérios eliminatórios.",
              "Select the risk profile and licensing status above and click «Issue Independent Opinion» to audit assumptions, 6 stress scenarios, and hard gates.",
              "Sélectionnez le profil de risque ci-dessus puis cliquez sur «Émettre l'Avis Indépendant».",
            )}
          </p>
        </Card>
      )}

      {/* 6. Alternatives Workbench (Onda 1C) */}
      <DecisionAlternativesPanel
        projectId={project.id}
        currency={project.currency}
        riskProfile={riskProfile}
      />

      {/* 7. Financial Calculation Lineage (Sprint C1 — Mosaic-style) */}
      <CalculationLineagePanel projectId={project.id} />

      {/* 8. Bankability Readiness & Data Room Checklist (Sprint C2 — DealRoom-style) */}
      <BankabilityReadinessPanel projectId={project.id} />

      {/* Audit History (SQL 081) */}
      {history.length > 0 ? (
        <Card className="space-y-2 p-5">
          <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-500">
            {tri(locale, "Histórico Imutável de Pareceres (Auditoria SQL 081)", "Immutable Opinion Audit History", "Historique d'Audit des Avis")}
          </h3>
          <div className="divide-y divide-zinc-100 text-xs dark:divide-zinc-800">
            {history.map((h) => (
              <div key={h.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <div className="flex items-center gap-2">
                  <span className={cn("rounded px-2 py-0.5 font-mono text-[10px] font-bold", DECISION_STYLES[h.decision_code].badge)}>
                    {h.decision_code}
                  </span>
                  <span className="font-mono text-zinc-700 dark:text-zinc-300">VIRI {Number(h.viri_score).toFixed(1)}</span>
                  <span className="text-zinc-500">· {h.risk_profile} · Confiança {h.confidence_level}</span>
                </div>
                <span className="font-mono text-[11px] text-zinc-500">
                  {new Date(h.created_at).toLocaleString(intlLocale)}
                </span>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
