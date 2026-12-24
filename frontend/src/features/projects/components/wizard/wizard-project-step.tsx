"use client";

import type { UseFormReturn } from "react-hook-form";

import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import {
  DEFAULT_CURRENCY_BY_COUNTRY,
  toSelectOptions,
  type SadcSectorFilter,
  type WizardValues,
} from "@/features/projects/components/wizard/wizard-schema";
import { tri } from "@/i18n/tri";
import { localizeCountry } from "@/lib/i18n/project-labels";
import type { Project, ProjectMetadata } from "@/lib/types/project";

export function WizardProjectStep({
  form,
  values: w,
  metadata,
  project,
  sectorFilter,
  onSectorFilterChange,
  watchedHorizonYears,
  onBankChange,
}: {
  form: UseFormReturn<WizardValues>;
  values: Partial<WizardValues>;
  metadata: ProjectMetadata;
  project?: Project;
  sectorFilter: SadcSectorFilter;
  onSectorFilterChange: (v: SadcSectorFilter) => void;
  watchedHorizonYears: number | undefined;
  onBankChange: (bankCode: string) => void;
}) {
  const { locale } = useI18n();

  const activeCountry = (w.country || "AO").toUpperCase();
  const sadcIntel = metadata.sadc_intelligence;
  const countryMatrix = sadcIntel?.country_sector_matrix?.[activeCountry] ?? {};
  const agencyInfo = sadcIntel?.agencies?.[activeCountry];
  const hasMatrix = Object.keys(countryMatrix).length > 0;
  const filteredSectors = metadata.sectors.filter((sec) => {
    if (sectorFilter === "all" || !hasMatrix) return true;
    const info = countryMatrix[sec.value];
    if (!info) return false;
    if (sectorFilter === "DUAL") return info.tags.length === 2;
    return info.tags.includes(sectorFilter);
  });
  const selectedSectorInfo = w.sector ? countryMatrix[w.sector] : undefined;

  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <h2 className="text-xl font-semibold text-zinc-900">
          {tri(locale, "Dados do projecto", "Project Details", "Données du projet")}
        </h2>
        <p className="text-sm text-zinc-500">
          {tri(
            locale,
            "Defina o investimento, sector de actividade e horizonte temporal do estudo.",
            "Define total capital investment, business sector and study horizon.",
            "Définissez l'investissement, le secteur d'activité et l'horizon temporel de l'étude.",
          )}
        </p>
      </header>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="md:col-span-2">
          <Input
            label={tri(locale, "Nome do projecto *", "Project name *", "Nom du projet *")}
            {...form.register("name")}
            error={form.formState.errors.name?.message}
          />
        </div>
        <div className="space-y-2 md:col-span-2">
          {hasMatrix ? (
            <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-100 bg-teal-50/50 px-3 py-2">
              <span className="mr-1 text-[11px] font-semibold text-teal-900">
                {tri(locale, "Filtro SADC", "SADC Filter", "Filtre SADC")} ({agencyInfo?.agency_name ?? activeCountry}):
              </span>
              {(
                [
                  { id: "all", label: tri(locale, "Todos", "All", "Tous") },
                  {
                    id: "PROMOVIDO_COM_INCENTIVOS",
                    label: tri(locale, "Promovido c/ Incentivos", "Promoted w/ Incentives", "Encouragé avec Incitations"),
                  },
                  {
                    id: "NECESSIDADE_ESTRUTURAL",
                    label: tri(locale, "Défice Estrutural", "Structural Deficit", "Déficit Structurel"),
                  },
                  {
                    id: "DUAL",
                    label: tri(locale, "Dupla Prioridade", "Dual Priority", "Double Priorité"),
                  },
                ] as const
              ).map((chip) => (
                <button
                  key={chip.id}
                  type="button"
                  onClick={() => onSectorFilterChange(chip.id)}
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                    sectorFilter === chip.id
                      ? "bg-teal-700 text-white shadow-sm"
                      : "bg-white text-zinc-700 ring-1 ring-zinc-200 hover:bg-teal-50"
                  }`}
                >
                  {chip.label}
                </button>
              ))}
            </div>
          ) : null}

          <SearchableSelect
            label={tri(locale, "Sector *", "Sector *", "Secteur *")}
            placeholder={tri(locale, "Seleccionar sector...", "Select sector...", "Sélectionner un secteur...")}
            searchPlaceholder={tri(locale, "Pesquisar sector...", "Search sector...", "Rechercher un secteur...")}
            value={w.sector || ""}
            onChange={(value) => {
              form.setValue("sector", value, { shouldValidate: true });
              const bank = form.getValues("bank_code");
              if (bank) onBankChange(bank);
            }}
            options={toSelectOptions(
              filteredSectors.length > 0 ? filteredSectors : metadata.sectors,
            )}
            error={form.formState.errors.sector?.message}
          />

          {agencyInfo && selectedSectorInfo ? (
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/80 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-zinc-900">
                  {localizeCountry(agencyInfo.country, agencyInfo.country_name_pt, locale)} · {tri(locale, "Agência", "Agency", "Agence")} {agencyInfo.agency_name}
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {selectedSectorInfo.tags.includes("PROMOVIDO_COM_INCENTIVOS") ? (
                    <Badge variant="success">
                      {tri(locale, "PROMOVIDO_COM_INCENTIVOS", "PROMOTED_WITH_INCENTIVES", "ENCOURAGÉ_AVEC_INCITATIONS")}
                    </Badge>
                  ) : null}
                  {selectedSectorInfo.tags.includes("NECESSIDADE_ESTRUTURAL") ? (
                    <Badge variant="warning">
                      {tri(locale, "NECESSIDADE_ESTRUTURAL", "STRUCTURAL_NEED", "BESOIN_STRUCTUREL")}
                    </Badge>
                  ) : null}
                </div>
              </div>
              {selectedSectorInfo.promoted_note_pt || selectedSectorInfo.promoted_note_en ? (
                <p className="mt-1 text-zinc-700">
                  <strong>{tri(locale, "Incentivos / Foco IDE:", "Incentives / FDI Focus:", "Incitations / Focus IDE :")}</strong>{" "}
                  {tri(
                    locale,
                    selectedSectorInfo.promoted_note_pt ?? "",
                    selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                    selectedSectorInfo.promoted_note_fr ?? selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                  )}
                </p>
              ) : null}
              {selectedSectorInfo.deficit_note_pt || selectedSectorInfo.deficit_note_en ? (
                <p className="mt-0.5 text-zinc-700">
                  <strong>{tri(locale, "Procura / Défice Estrutural:", "Demand / Structural Deficit:", "Demande / Déficit Structurel :")}</strong>{" "}
                  {tri(
                    locale,
                    selectedSectorInfo.deficit_note_pt ?? "",
                    selectedSectorInfo.deficit_note_en ?? selectedSectorInfo.deficit_note_pt ?? "",
                    selectedSectorInfo.deficit_note_fr ?? selectedSectorInfo.deficit_note_en ?? selectedSectorInfo.deficit_note_pt ?? "",
                  )}
                </p>
              ) : null}
            </div>
          ) : null}
        </div>
        <SearchableSelect
          label={tri(locale, "País *", "Country *", "Pays *")}
          value={w.country || ""}
          onChange={(value) => {
            const upper = value.toUpperCase();
            form.setValue("country", upper, { shouldValidate: true });
            if (!project && DEFAULT_CURRENCY_BY_COUNTRY[upper]) {
              form.setValue("currency", DEFAULT_CURRENCY_BY_COUNTRY[upper], {
                shouldValidate: true,
              });
            }
          }}
          options={toSelectOptions(metadata.countries)}
          error={form.formState.errors.country?.message}
        />
        <SearchableSelect
          label={tri(locale, "Moeda *", "Currency *", "Devise *")}
          value={w.currency || ""}
          onChange={(value) => form.setValue("currency", value, { shouldValidate: true })}
          options={toSelectOptions(metadata.currencies)}
          error={form.formState.errors.currency?.message}
        />
        <MoneyInput
          label={tri(locale, "Investimento total *", "Total investment *", "Investissement total *")}
          placeholder="Ex: 1.500.000"
          value={w.investment_amount || ""}
          onValueChange={(raw) =>
            form.setValue("investment_amount", raw, { shouldValidate: true, shouldDirty: true })
          }
          error={form.formState.errors.investment_amount?.message}
        />
        <div className="space-y-1.5">
          <Input
            label={tri(locale, "Horizonte (anos) *", "Horizon (years) *", "Horizon (années) *")}
            type="number"
            {...form.register("project_horizon_years", { valueAsNumber: true })}
            error={form.formState.errors.project_horizon_years?.message}
          />
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] text-zinc-500">
              {tri(locale, "Padrão Angola/SADC:", "Angola/SADC standard:", "Standard Angola/SADC :")}
            </span>
            {(metadata.standard_horizons ?? [5, 10, 15]).map((yr) => {
              const active = Number(watchedHorizonYears) === yr;
              return (
                <button
                  key={yr}
                  type="button"
                  onClick={() =>
                    form.setValue("project_horizon_years", yr, {
                      shouldValidate: true,
                      shouldDirty: true,
                    })
                  }
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                    active
                      ? "border-teal-700 bg-teal-50 text-teal-800"
                      : "border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50"
                  }`}
                >
                  {yr} {tri(locale, "anos", "years", "ans")}
                </button>
              );
            })}
          </div>
        </div>
        <div className="grid gap-4 md:col-span-2 md:grid-cols-2">
          <SearchableSelect
            label={tri(
              locale,
              "Grau do Estudo VIM® (Precisão UNIDO)",
              "UNIDO / VIM® Study Precision Gate",
              "Niveau d'Étude VIM® (Précision ONUDI)",
            )}
            value={w.study_tier || "full_feasibility"}
            onChange={(value) => form.setValue("study_tier", value, { shouldValidate: true })}
            options={(
              metadata.vim?.study_tiers ?? [
                {
                  value: "opportunity",
                  label: tri(locale, "Estudo de Oportunidade (±30%)", "Opportunity Study (±30%)", "Étude d'Opportunité (±30%)"),
                },
                {
                  value: "pre_feasibility",
                  label: tri(locale, "Pré-Viabilidade (±20%)", "Pre-Feasibility (±20%)", "Pré-Faisabilité (±20%)"),
                },
                {
                  value: "full_feasibility",
                  label: tri(locale, "Viabilidade Completa (±10%)", "Full Feasibility (±10%)", "Faisabilité Complète (±10%)"),
                },
                {
                  value: "bankable_appraisal",
                  label: tri(locale, "Appraisal Bancável / DFI (±5%)", "Bankable / DFI Appraisal (±5%)", "Évaluation Bancable / IFD (±5%)"),
                },
              ]
            ).map((st) => ({ value: st.value, label: st.label }))}
          />
          <SearchableSelect
            label={tri(
              locale,
              "Modo de Implantação (IPPA Mód. 6)",
              "Project Mode (IPPA Module 6)",
              "Mode d'Implantation (IPPA Mod. 6)",
            )}
            value={w.project_mode || "greenfield"}
            onChange={(value) => form.setValue("project_mode", value, { shouldValidate: true })}
            options={(
              metadata.vim?.project_modes ?? [
                {
                  value: "greenfield",
                  label: tri(locale, "Novo Empreendimento (Greenfield)", "New Venture (Greenfield)", "Nouveau Projet (Greenfield)"),
                },
                {
                  value: "expansion_modernization",
                  label: tri(locale, "Expansão / Modernização (Brownfield)", "Expansion / Modernization (Brownfield)", "Expansion / Modernisation (Brownfield)"),
                },
              ]
            ).map((m) => ({ value: m.value, label: m.label }))}
          />
        </div>
        <div className="md:col-span-2">
          <Textarea
            label={tri(locale, "Descrição do projecto", "Project description", "Description du projet")}
            rows={4}
            placeholder={tri(
              locale,
              "Descreva brevemente o objecto do investimento, mercado-alvo e diferenciais...",
              "Briefly describe the investment scope, target market and competitive edge...",
              "Décrivez brièvement l'objet de l'investissement, le marché cible et les avantages...",
            )}
            {...form.register("description")}
          />
        </div>
      </div>
    </section>
  );
}
