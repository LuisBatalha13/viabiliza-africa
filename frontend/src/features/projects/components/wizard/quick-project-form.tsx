"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowRight, SlidersHorizontal, Activity } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { Textarea } from "@/components/ui/textarea";
import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { projectsApi } from "@/lib/api/projects-api";
import type { Project, ProjectMetadata } from "@/lib/types/project";
import { buildQuickCreatePayload } from "./quick-payload";
import {
  DEFAULT_CURRENCY_BY_COUNTRY,
  toSelectOptions,
  type SadcSectorFilter,
} from "./wizard-schema";

interface QuickProjectFormProps {
  metadata: ProjectMetadata;
  isEn: boolean;
  locale?: AppLocale;
  initialCountry?: string;
  initialCurrency?: string;
  initialSector?: string;
  initialName?: string;
  initialInvestment?: string;
  selectedClientId?: string;
  onSwitchToFullWizard: (draft: {
    name: string;
    country: string;
    currency: string;
    sector: string;
    investment_amount: string;
    project_horizon_years: number;
    company_name: string;
    description: string;
    project_mode?: string;
  }) => void;
  onSuccess?: (project: Project) => void;
}

export function QuickProjectForm({
  metadata,
  isEn,
  locale,
  initialCountry = "AO",
  initialCurrency,
  initialSector = "",
  initialName = "",
  initialInvestment = "50000000",
  selectedClientId,
  onSwitchToFullWizard,
  onSuccess,
}: QuickProjectFormProps) {
  const activeLocale: AppLocale = locale ?? (isEn ? "en" : "pt");
  const t3 = (pt: string, en: string, fr: string) => tri(activeLocale, pt, en, fr);
  const router = useRouter();
  const [name, setName] = useState(initialName);
  const [companyName, setCompanyName] = useState("");
  const [country, setCountry] = useState(initialCountry.toUpperCase());
  const [currency, setCurrency] = useState(
    initialCurrency || DEFAULT_CURRENCY_BY_COUNTRY[initialCountry.toUpperCase()] || "AOA",
  );
  const [sector, setSector] = useState(initialSector);
  const [investment, setInvestment] = useState(initialInvestment);
  const [horizonYears, setHorizonYears] = useState(5);
  const [projectMode, setProjectMode] = useState<"greenfield" | "expansion_modernization">("greenfield");
  const [description, setDescription] = useState("");
  const [sectorFilter, setSectorFilter] = useState<SadcSectorFilter>("all");
  const [submitting, setSubmitting] = useState(false);

  const activeCountry = (country || "AO").toUpperCase();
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
  const selectedSectorInfo = sector ? countryMatrix[sector] : undefined;

  async function handleQuickSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (name.trim().length < 2) {
      toast.error(
        t3(
          "Indique o nome do projecto (mín. 2 caracteres)",
          "Enter a project name (min. 2 chars)",
          "Indiquez le nom du projet (min. 2 caractères)",
        ),
      );
      return;
    }
    if (!sector) {
      toast.error(
        t3("Seleccione o sector de actividade", "Select a sector of activity", "Sélectionnez le secteur d'activité"),
      );
      return;
    }

    const payload = buildQuickCreatePayload({
      name,
      country,
      currency,
      sector,
      investment_amount: investment,
      project_horizon_years: horizonYears,
      company_name: companyName,
      description,
      client_company_id: selectedClientId,
      project_mode: projectMode,
    });

    if (Number(payload.investment_amount) <= 0 || Number.isNaN(Number(payload.investment_amount))) {
      toast.error(
        t3(
          "O investimento deve ser superior a zero",
          "Investment amount must be greater than zero",
          "Le montant de l'investissement doit être supérieur à zéro",
        ),
      );
      return;
    }

    setSubmitting(true);
    try {
      const created = await projectsApi.create(payload);
      toast.success(
        t3(
          "Projecto criado em modo rápido! Pode completar NIF/BI mais tarde antes da submissão bancária.",
          "Project created in quick mode! You can complete tax/bank IDs later before bank submission.",
          "Projet créé en mode rapide ! Vous pourrez compléter le NIF/ID avant la soumission bancaire.",
        ),
      );
      onSuccess?.(created);
      router.push(`/projects/${created.id}`);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao criar projecto", "Failed to create project", "Erreur lors de la création du projet"),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={(e) => void handleQuickSubmit(e)} className="space-y-5">
      <div className="rounded-xl border border-teal-200/80 bg-gradient-to-r from-teal-50/80 via-white to-emerald-50/50 p-4 text-xs text-teal-950">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold">
            <Activity className="h-4 w-4 text-teal-700" />
            <span>
              {t3(
                "Criação Rápida de Estudo — Comece a modelar em 30 segundos",
                "Quick Study Setup — Model feasibility in 30 seconds",
                "Création Rapide d'Étude — Modélisez en 30 secondes",
              )}
            </span>
          </div>
          <Badge variant="success">
            {t3(
              "BI/NIF só na etapa bancária",
              "Tax/ID optional until bank filing",
              "NIF/ID optionnel jusqu'au dépôt bancaire",
            )}
          </Badge>
        </div>
        <p className="mt-1 text-teal-800/90">
          {t3(
            "Preencha apenas Nome, País, Sector e Investimento para entrar directamente na Ingestão de Custos, Drivers Sectoriais, Análise Financeira e Excel.",
            "Fill in Project Name, Country, Sector and Investment to unlock Cost Ingestion, Sector Drivers, Sensitivity, Monte Carlo and VUIFF analysis immediately.",
            "Renseignez le Nom, le Pays, le Secteur et l'Investissement pour accéder directement à l'Ingestion des Coûts, aux Moteurs Sectoriels, à l'Analyse Financière et à Excel.",
          )}
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Input
          label={t3("Nome do projecto *", "Project name *", "Nom du projet *")}
          placeholder={t3(
            "Ex: AngoPay Pagamentos Digitais ou Unidade de Moagem",
            "e.g. AngoPay Digital Payments or Biomass Plant",
            "Ex : AngoPay Paiements Numériques ou Unité Agro-industrielle",
          )}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <Input
          label={t3(
            "Entidade promotora / Empresa (opcional)",
            "Promoter / Company (optional)",
            "Promoteur / Société (optionnel)",
          )}
          placeholder={t3(
            "Se vazio, assume o nome do projecto",
            "Defaults to project name if omitted",
            "Reprend le nom du projet par défaut",
          )}
          value={companyName}
          onChange={(e) => setCompanyName(e.target.value)}
        />

        <SearchableSelect
          label={t3("País *", "Country *", "Pays *")}
          value={country}
          onChange={(value) => {
            const upper = value.toUpperCase();
            setCountry(upper);
            if (DEFAULT_CURRENCY_BY_COUNTRY[upper]) {
              setCurrency(DEFAULT_CURRENCY_BY_COUNTRY[upper]);
            }
          }}
          options={toSelectOptions(metadata.countries)}
        />
        <SearchableSelect
          label={t3("Moeda base *", "Base currency *", "Devise de base *")}
          value={currency}
          onChange={setCurrency}
          options={toSelectOptions(metadata.currencies)}
        />

        <div className="space-y-2 md:col-span-2">
          {hasMatrix ? (
            <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-100 bg-teal-50/50 px-3 py-2">
              <span className="mr-1 text-[11px] font-semibold text-teal-900">
                {t3("Filtro Regional", "Regional Filter", "Filtre Régional")} ({agencyInfo?.agency_name ?? activeCountry}):
              </span>
              {(
                [
                  { id: "all", label: t3("Todos", "All", "Tous") },
                  {
                    id: "PROMOVIDO_COM_INCENTIVOS",
                    label: t3("Promovido c/ Incentivos", "Promoted / Incentives", "Promu avec Incitations"),
                  },
                  {
                    id: "NECESSIDADE_ESTRUTURAL",
                    label: t3("Défice Estrutural", "Structural Need", "Déficit Structurel"),
                  },
                  { id: "DUAL", label: t3("Dupla Prioridade", "Dual Priority", "Double Priorité") },
                ] as const
              ).map((chip) => (
                <button
                  key={chip.id}
                  type="button"
                  onClick={() => setSectorFilter(chip.id)}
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
            label={t3(
              "Sector / Macro-Sector Económico *",
              "Economic Sector / Macro-Sector *",
              "Secteur / Macro-secteur économique *",
            )}
            placeholder={t3("Seleccionar sector...", "Select sector...", "Sélectionner un secteur...")}
            searchPlaceholder={t3("Pesquisar sector...", "Search sector...", "Rechercher un secteur...")}
            value={sector}
            onChange={setSector}
            options={toSelectOptions(filteredSectors.length > 0 ? filteredSectors : metadata.sectors)}
          />

          {agencyInfo && selectedSectorInfo ? (
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/80 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-zinc-900">
                  {metadata.countries.find((c) => c.value === activeCountry)?.label ?? agencyInfo.country_name_pt}{" "}
                  · {agencyInfo.agency_name}
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {selectedSectorInfo.tags.includes("PROMOVIDO_COM_INCENTIVOS") ? (
                    <Badge variant="success">
                      {t3("PROMOVIDO c/ INCENTIVOS", "PROMOTED / INCENTIVES", "PROMU AVEC INCITATIONS")}
                    </Badge>
                  ) : null}
                  {selectedSectorInfo.tags.includes("NECESSIDADE_ESTRUTURAL") ? (
                    <Badge variant="warning">
                      {t3("DÉFICE ESTRUTURAL", "STRUCTURAL NEED", "DÉFICIT STRUCTUREL")}
                    </Badge>
                  ) : null}
                </div>
              </div>
              {(selectedSectorInfo.promoted_note_pt || selectedSectorInfo.promoted_note_en) ? (
                <p className="mt-1 text-zinc-700">
                  {t3(
                    selectedSectorInfo.promoted_note_pt ?? "",
                    selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                    selectedSectorInfo.promoted_note_fr ?? selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                  )}
                </p>
              ) : null}
            </div>
          ) : null}
        </div>

        <MoneyInput
          label={t3(
            `Investimento estimado (${currency}) *`,
            `Estimated Investment (${currency}) *`,
            `Investissement estimé (${currency}) *`,
          )}
          placeholder={t3("Ex: 50.000.000", "e.g. 50,000,000", "Ex. : 50 000 000")}
          value={investment}
          onValueChange={setInvestment}
        />
        <div className="space-y-1.5">
          <Input
            label={t3("Horizonte (anos) *", "Horizon (years) *", "Horizon (années) *")}
            type="number"
            min={1}
            max={50}
            value={horizonYears}
            onChange={(e) => setHorizonYears(Math.max(1, Math.min(50, Number(e.target.value) || 5)))}
          />
          <div className="flex flex-wrap gap-1.5">
            {(metadata.standard_horizons ?? [5, 10, 15]).map((yr) => (
              <button
                key={yr}
                type="button"
                onClick={() => setHorizonYears(yr)}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                  horizonYears === yr
                    ? "border-teal-700 bg-teal-50 text-teal-800"
                    : "border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50"
                }`}
              >
                {yr} {t3("anos", "yrs", "ans")}
              </button>
            ))}
          </div>
        </div>

        <div className="md:col-span-2 space-y-1.5">
          <label className="block text-xs font-semibold text-zinc-700">
            {t3("Regime do Projecto *", "Project Regime *", "Régime du Projet *")}
          </label>
          <div className="grid gap-2 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => setProjectMode("greenfield")}
              className={`rounded-xl border px-3.5 py-2.5 text-left text-xs transition ${
                projectMode === "greenfield"
                  ? "border-teal-700 bg-teal-50/90 text-teal-950 ring-1 ring-teal-700"
                  : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
              }`}
            >
              <p className="font-bold">
                {t3("Novo Empreendimento (Greenfield)", "New Venture (Greenfield)", "Nouveau Projet (Greenfield)")}
              </p>
              <p className="mt-0.5 text-[11px] opacity-80">
                {t3(
                  "Empresa em constituição ou unidade criada de raiz.",
                  "Company under formation or project started from scratch.",
                  "Société en constitution ou unité créée de zéro.",
                )}
              </p>
            </button>
            <button
              type="button"
              onClick={() => setProjectMode("expansion_modernization")}
              className={`rounded-xl border px-3.5 py-2.5 text-left text-xs transition ${
                projectMode === "expansion_modernization"
                  ? "border-amber-600 bg-amber-50/90 text-amber-950 ring-1 ring-amber-600"
                  : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
              }`}
            >
              <p className="font-bold">
                {t3(
                  "Expansão / Empresa em Operação",
                  "Expansion / Operating Company (Brownfield)",
                  "Expansion / Entreprise en Activité (Brownfield)",
                )}
              </p>
              <p className="mt-0.5 text-[11px] opacity-80">
                {t3(
                  "Empresa já activa — inclui histórico de Balanço/DRE, dívida pré-existente e retorno incremental.",
                  "Already operating — includes historical financials, existing assets/debt & incremental ROI.",
                  "Entreprise déjà active — inclut bilan/compte de résultat historique, dette existante et ROI incrémental.",
                )}
              </p>
            </button>
          </div>
        </div>

        <div className="md:col-span-2">
          <Textarea
            label={t3("Objecto sumário (opcional)", "Brief scope (optional)", "Objet sommaire (optionnel)")}
            rows={2}
            placeholder={t3(
              "Mercado-alvo, capacidade produtiva ou resumo da tese...",
              "Target market, unit capacity or strategic thesis...",
              "Marché cible, capacité productive ou résumé de la thèse...",
            )}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>
      </div>

      <div className="flex flex-col-reverse gap-3 border-t border-zinc-100 pt-5 sm:flex-row sm:items-center sm:justify-between">
        <Button
          type="button"
          variant="outline"
          onClick={() =>
            onSwitchToFullWizard({
              name,
              country,
              currency,
              sector,
              investment_amount: investment,
              project_horizon_years: horizonYears,
              company_name: companyName || name,
              description,
              project_mode: projectMode,
            })
          }
        >
          <SlidersHorizontal className="h-4 w-4" />
          {t3(
            "Ir para Dossiê Completo (5 Passos · BI/NIF/Pro-forma)",
            "Switch to Full 5-Step Bankable Dossier",
            "Passer au Dossier Complet (5 Étapes · Statuts/NIF/Pro-forma)",
          )}
        </Button>
        <Button type="submit" loading={submitting} className="shadow-md">
          {t3("Criar Estudo Agora", "Create Study Now", "Créer l'Étude Maintenant")}
          <ArrowRight className="h-4 w-4" />
        </Button>
      </div>
    </form>
  );
}
