"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, Compass, Layers, ShieldCheck, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { VimDepthSummary } from "@/features/projects/components/vim-depth-summary";
import { projectsApi } from "@/lib/api/projects-api";
import { ApiError } from "@/lib/api/http-client";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { Project, VimAssessmentResponse } from "@/lib/types/project";

interface VimMethodologyPanelProps {
  project: Project;
  canEdit: boolean;
  onUpdate: (project: Project) => void;
}

const VIRI_CLASS_TONE: Record<string, string> = {
  "A+": "border-emerald-500/40 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  A: "border-teal-500/40 bg-teal-500/15 text-teal-700 dark:text-teal-300",
  B: "border-amber-500/40 bg-amber-500/15 text-amber-700 dark:text-amber-300",
  C: "border-orange-500/40 bg-orange-500/15 text-orange-700 dark:text-orange-300",
  D: "border-rose-500/40 bg-rose-500/15 text-rose-700 dark:text-rose-300",
};

const MODULE_STATUS_BADGE: Record<string, "success" | "info" | "default"> = {
  ready: "success",
  in_progress: "info",
  pending: "default",
  not_applicable: "default",
};

export function VimMethodologyPanel({
  project,
  canEdit,
  onUpdate,
}: VimMethodologyPanelProps) {
  const { locale, intlLocale, formatMoney } = useI18n();
  const [assessment, setAssessment] = useState<VimAssessmentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [generatingOpp, setGeneratingOpp] = useState(false);
  const [savingConfig, setSavingConfig] = useState(false);

  async function loadAssessment() {
    setLoading(true);
    try {
      const data = await projectsApi.getVimAssessment(project.id, locale);
      setAssessment(data);
    } catch {
      setAssessment(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAssessment();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [project.id, project.vim_stage, project.study_tier, project.project_mode, locale]);

  async function handlePatchVim(patch: {
    vim_stage?: string;
    study_tier?: string;
    project_mode?: string;
  }) {
    if (!canEdit || !project.status || project.status !== "draft") {
      toast.info(
        tri(
          locale,
          "A configuração VIM pode ser alterada enquanto o projecto está em Rascunho.",
          "Stage-Gate configuration can be edited while project status is Draft.",
          "La configuration VIM peut être modifiée tant que le projet est en Brouillon.",
        ),
      );
      return;
    }
    setSavingConfig(true);
    try {
      const updated = await projectsApi.update(project.id, patch);
      onUpdate(updated);
      toast.success(tri(locale, "Configuração VIM® actualizada", "VIM® configuration updated", "Configuration VIM® mise à jour"));
      await loadAssessment();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Falha ao actualizar configuração VIM®",
              "Could not update VIM® settings",
              "Échec de la mise à jour VIM®",
            ),
      );
    } finally {
      setSavingConfig(false);
    }
  }

  async function handleGenerateOpportunity() {
    setGeneratingOpp(true);
    try {
      const res = await projectsApi.generateOpportunityProfile(project.id, {
        lang: locale,
      });
      onUpdate({
        ...project,
        opportunity_profile: res.opportunity_profile,
        vim_stage: res.vim_stage,
        study_tier: res.study_tier,
        project_mode: res.project_mode,
      });
      toast.success(
        tri(
          locale,
          "Perfil de Oportunidade (±30% · ACIP) gerado com sucesso",
          "Opportunity Profile (±30% · ACIP) generated",
          "Profil d'Opportunité (±30% · ACIP) généré avec succès",
        ),
      );
      await loadAssessment();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao gerar Perfil de Oportunidade",
              "Could not generate Opportunity Profile",
              "Impossible de générer le Profil d'Opportunité",
            ),
      );
    } finally {
      setGeneratingOpp(false);
    }
  }

  const viri = assessment?.viri;
  const meth = assessment?.methodology;
  const opp = assessment?.opportunity_profile ?? project.opportunity_profile;
  const isDraft = project.status === "draft";

  return (
    <Card variant="panel" className="rounded-none border-[var(--border-subtle)]">
      <CardHeader
        eyebrow="VIM® · VIABILIZA INVESTMENT METHODOLOGY"
        title={tri(
          locale,
          "Ciclo de Vida VIM® (7 Estágios) & Índice VIRI®",
          "VIM® 7-Stage Lifecycle & VIRI® Readiness Index",
          "Cycle de Vie VIM® (7 Phases) & Indice VIRI®",
        )}
        description={
          meth
            ? `${meth.study_tier_label} · ${meth.project_mode_label} · ${tri(
                locale,
                "Custo estudo ref.",
                "Study cost benchmark",
                "Coût d'étude réf.",
              )}: ${meth.study_cost_range_pct}`
            : tri(
                locale,
                "Stage-Gates UNIDO IPPA (±30% / ±20% / ±10%), Motor VUIFF & Validation Lab",
                "Unified UNIDO IPPA Stage-Gates, VUIFF Engine & Validation Lab",
                "Jalons ONUDI IPPA (±30% / ±20% / ±10%), Moteur VUIFF & Validation Lab",
              )
        }
        action={
          <div className="flex flex-wrap items-center gap-2">
            {viri ? (
              <span
                className={`inline-flex items-center gap-1.5 border px-3 py-1 text-xs font-bold ${
                  VIRI_CLASS_TONE[viri.viri_class] ?? VIRI_CLASS_TONE.B
                }`}
              >
                VIRI® {viri.viri_class} · {viri.viri_score.toFixed(1)}/100 · {viri.viri_gate}
              </span>
            ) : null}
            {canEdit ? (
              <Button
                size="sm"
                variant="outline"
                onClick={() => void handleGenerateOpportunity()}
                loading={generatingOpp}
              >
                <SlidersHorizontal className="h-4 w-4" />
                {opp?.scores
                  ? tri(locale, "Actualizar VIM-OPP (±30%)", "Refresh VIM-OPP (±30%)", "Actualiser VIM-OPP (±30%)")
                  : tri(
                      locale,
                      "Gerar Perfil Oportunidade (±30%)",
                      "Generate Opportunity Profile (±30%)",
                      "Générer Profil d'Opportunité (±30%)",
                    )}
              </Button>
            ) : null}
          </div>
        }
      />

      {/* Controles Stage-Gate & Modo (Greenfield vs Expansão IPPA Mód. 6) */}
      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <Select
          label={tri(locale, "Grau de Estudo (UNIDO Gate)", "UNIDO Stage-Gate Precision", "Niveau d'Étude (Jalon ONUDI)")}
          value={project.study_tier || "full_feasibility"}
          disabled={!canEdit || !isDraft || savingConfig}
          onChange={(e) => void handlePatchVim({ study_tier: e.target.value })}
        >
          <option value="opportunity">
            {tri(locale, "Estudo de Oportunidade (±30%)", "Opportunity Study (±30%)", "Étude d'Opportunité (±30%)")}
          </option>
          <option value="pre_feasibility">
            {tri(locale, "Pré-Viabilidade (±20%)", "Pre-Feasibility (±20%)", "Pré-Faisabilité (±20%)")}
          </option>
          <option value="full_feasibility">
            {tri(locale, "Viabilidade Completa (±10%)", "Full Feasibility (±10%)", "Faisabilité Complète (±10%)")}
          </option>
          <option value="bankable_appraisal">
            {tri(locale, "Appraisal Bancável / DFI (±5%)", "Bankable Appraisal (±5%)", "Évaluation Bancable / DFI (±5%)")}
          </option>
        </Select>

        <Select
          label={tri(locale, "Modo de Implantação (IPPA Mód. 6)", "Project Mode (IPPA Mod. 6)", "Mode d'Implantation (IPPA Mod. 6)")}
          value={project.project_mode || "greenfield"}
          disabled={!canEdit || !isDraft || savingConfig}
          onChange={(e) => void handlePatchVim({ project_mode: e.target.value })}
        >
          <option value="greenfield">
            {tri(locale, "Novo Projecto (Greenfield)", "New Venture (Greenfield)", "Nouveau Projet (Greenfield)")}
          </option>
          <option value="expansion_modernization">
            {tri(locale, "Expansão / Modernização (Brownfield)", "Expansion / Modernization (Brownfield)", "Expansion / Modernisation (Brownfield)")}
          </option>
        </Select>

        <Select
          label={tri(locale, "Estágio Activo VIM®", "Active VIM® Stage", "Phase Active VIM®")}
          value={project.vim_stage || "analisar"}
          disabled={!canEdit || !isDraft || savingConfig}
          onChange={(e) => void handlePatchVim({ vim_stage: e.target.value })}
        >
          <option value="idear">{tri(locale, "1. IDEAR", "1. IDEATE", "1. IDÉER")}</option>
          <option value="analisar">{tri(locale, "2. ANALISAR", "2. ANALYZE", "2. ANALYSER")}</option>
          <option value="validar">{tri(locale, "3. VALIDAR", "3. VALIDATE", "3. VALIDER")}</option>
          <option value="estruturar">{tri(locale, "4. ESTRUTURAR", "4. STRUCTURE", "4. STRUCTURER")}</option>
          <option value="financiar">{tri(locale, "5. FINANCIAR", "5. FINANCE", "5. FINANCER")}</option>
          <option value="implementar">{tri(locale, "6. IMPLEMENTAR", "6. IMPLEMENT", "6. METTRE EN ŒUVRE")}</option>
          <option value="monitorizar">{tri(locale, "7. MONITORIZAR", "7. MONITOR", "7. SUIVRE")}</option>
        </Select>
      </div>

      {/* 7 Estágios VIM® em formato quadrado COMFAR */}
      {assessment?.stages ? (
        <div className="mb-5 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
          {assessment.stages.map((st) => {
            const active = st.status === "in_progress";
            const done = st.status === "completed";
            return (
              <div
                key={st.code}
                className={`border p-2.5 text-left transition ${
                  active
                    ? "border-[var(--accent)] bg-[var(--accent)]/12"
                    : done
                      ? "border-emerald-500/35 bg-emerald-500/8"
                      : "border-[var(--border-subtle)] bg-[var(--surface-card)]"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                    0{st.order}
                  </span>
                  {done ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  ) : active ? (
                    <Compass className="h-3.5 w-3.5 text-[var(--accent)]" />
                  ) : null}
                </div>
                <p className="mt-1 text-xs font-semibold leading-snug text-zinc-900 dark:text-zinc-100">
                  {st.label.replace(/^\d+\.\s*/, "")}
                </p>
              </div>
            );
          })}
        </div>
      ) : loading ? (
        <p className="mb-4 text-xs text-zinc-500">
          {tri(locale, "A carregar diagnóstico VIM®…", "Loading VIM® lifecycle…", "Chargement du cycle de vie VIM®…")}
        </p>
      ) : null}

      {/* Perfil de Oportunidade VIM-OPP (±30%) + Catálogo ACIP */}
      {opp?.scores ? (
        <div className="mb-5 border border-[var(--border-subtle)] bg-[var(--surface-muted)]/40 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">
                VIM-OPP · {tri(locale, "Perfil de Oportunidade & Concept Note (±30%)", "Opportunity Study (±30%)", "Étude d'Opportunité & Note Conceptuelle (±30%)")}
              </p>
              <p className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                {opp.gate_label}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge variant="success">
                {tri(locale, "Oportunidade", "Opportunity", "Opportunité")} {opp.scores.opportunity_score.toFixed(1)}
              </Badge>
              <Badge variant="info">
                {tri(locale, "Sector", "Sector", "Secteur")} {opp.scores.sector_attractiveness_score.toFixed(1)}
              </Badge>
              <Badge variant="default">
                {tri(locale, "Mercado", "Market", "Marché")} {opp.scores.market_potential_score.toFixed(1)}
              </Badge>
            </div>
          </div>

          {opp.concept_note ? (
            <div className="grid gap-3 md:grid-cols-2">
              <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3 text-xs">
                <p className="font-semibold text-zinc-900 dark:text-zinc-100">
                  {tri(locale, "Tese Macro & Sectorial", "Macro & Sector Thesis", "Thèse Macro & Sectorielle")}
                </p>
                <p className="mt-1 leading-relaxed text-zinc-600 dark:text-zinc-400">
                  {opp.concept_note.macro_thesis || opp.concept_note.global_context}
                </p>
                <p className="mt-2 text-[11px] text-zinc-500">
                  CAPEX ±30%:{" "}
                  <strong className="text-zinc-800 dark:text-zinc-200">
                    {formatMoney(opp.concept_note.capex_low_minus_30)} —{" "}
                    {formatMoney(opp.concept_note.capex_high_plus_30)}
                  </strong>
                </p>
              </div>
              <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3 text-xs">
                <p className="font-semibold text-zinc-900 dark:text-zinc-100">
                  {tri(locale, "Benchmarks ACIP do Sector (Top 6)", "ACIP Sector Cost Benchmarks (Top 6)", "Références de Coûts ACIP du Secteur (Top 6)")}
                </p>
                <ul className="mt-1.5 space-y-1">
                  {(opp.acip_reference_items ?? []).slice(0, 4).map((item) => (
                    <li
                      key={item.product_code}
                      className="flex items-center justify-between gap-2 text-[11px] text-zinc-600 dark:text-zinc-400"
                    >
                      <span className="truncate">{tri(locale, item.name_pt, item.name_en, item.name_en)}</span>
                      <span className="shrink-0 font-mono font-medium text-zinc-800 dark:text-zinc-200">
                        {item.base_price_aoa.toLocaleString(intlLocale)} AOA/{item.unit}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Módulos VIM® & Selo Validation Lab */}
      {assessment ? (
        <div className="grid gap-3 md:grid-cols-2">
          <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-zinc-500">
              <Layers className="h-3.5 w-3.5" />
              {tri(locale, "Matriz dos 10 Módulos VIM®", "10 VIM® Modules Matrix", "Matrice des 10 Modules VIM®")}
            </div>
            <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {assessment.modules.map((mod) => (
                <div
                  key={mod.code}
                  className="flex items-center justify-between gap-2 border border-[var(--border-subtle)] px-2.5 py-1.5 text-[11px]"
                >
                  <span className="truncate font-medium text-zinc-800 dark:text-zinc-200">
                    <strong className="font-mono">{mod.code}</strong> · {mod.name}
                  </span>
                  <Badge variant={MODULE_STATUS_BADGE[mod.status] ?? "default"}>
                    {mod.status === "ready"
                      ? "OK"
                      : mod.status === "in_progress"
                        ? tri(locale, "Activo", "Active", "Actif")
                        : mod.status === "not_applicable"
                          ? "N/A"
                          : tri(locale, "Pendente", "Pending", "En attente")}
                  </Badge>
                </div>
              ))}
            </div>
          </div>

          <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-zinc-500">
              <ShieldCheck className="h-3.5 w-3.5" />
              {tri(
                locale,
                "Selo Validation Lab & Estudos de Suporte (UNIDO)",
                "Validation Lab & Support Studies (UNIDO)",
                "Label Validation Lab & Études d'Appui (ONUDI)",
              )}
            </div>
            <p className="text-xs text-zinc-600 dark:text-zinc-400">
              {assessment.validation_lab.has_runs &&
              assessment.validation_lab.latest_accuracy_pct !== null
                ? `${tri(
                    locale,
                    "Última Acurácia Independente:",
                    "Latest Validation Accuracy:",
                    "Dernière Précision Indépendante :",
                  )} ${assessment.validation_lab.latest_accuracy_pct.toFixed(1)}% (${
                    assessment.validation_lab.latest_grade ?? "OK"
                  })`
                : tri(
                    locale,
                    "Nenhuma execução do Validation Lab associada — execute o Lab I/II para certificar a precisão face a Excel/Stata/R.",
                    "No independent validation run linked yet — run Validation Lab I/II to certify Excel/Stata/R accuracy.",
                    "Aucune exécution Validation Lab liée — lancez le Lab I/II pour certifier la précision par rapport à Excel/Stata/R.",
                  )}
            </p>
            {meth?.support_studies?.length ? (
              <ul className="mt-2.5 space-y-1 text-[11px] text-zinc-600 dark:text-zinc-400">
                {meth.support_studies.map((s) => (
                  <li key={s.code} className="flex items-center gap-1.5">
                    <span className="font-mono font-semibold text-zinc-800 dark:text-zinc-200">
                      [{s.code}]
                    </span>
                    <span>{tri(locale, s.title_pt, s.title_en, s.title_en)}</span>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        </div>
      ) : null}

      {assessment ? (
        <VimDepthSummary
          currency={project.currency}
          expansion={assessment.expansion_summary}
          dualCurrency={assessment.dual_currency_summary}
          ecba={assessment.ecba_summary}
        />
      ) : null}
    </Card>
  );
}
