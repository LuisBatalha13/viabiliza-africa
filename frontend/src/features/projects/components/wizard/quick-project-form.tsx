"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowRight, Sparkles, Zap } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { Textarea } from "@/components/ui/textarea";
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
  initialCountry = "AO",
  initialCurrency,
  initialSector = "",
  initialName = "",
  initialInvestment = "50000000",
  selectedClientId,
  onSwitchToFullWizard,
  onSuccess,
}: QuickProjectFormProps) {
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
      toast.error(isEn ? "Enter a project name (min. 2 chars)" : "Indique o nome do projecto (mín. 2 caracteres)");
      return;
    }
    if (!sector) {
      toast.error(isEn ? "Select a sector of activity" : "Seleccione o sector de actividade");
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
      toast.error(isEn ? "Investment amount must be greater than zero" : "O investimento deve ser superior a zero");
      return;
    }

    setSubmitting(true);
    try {
      const created = await projectsApi.create(payload);
      toast.success(
        isEn
          ? "Project created in quick mode! You can complete tax/bank IDs later before BFA/BDA submission."
          : "Projecto criado em modo rápido! Pode completar NIF/BI mais tarde antes da submissão bancária.",
      );
      onSuccess?.(created);
      router.push(`/projects/${created.id}`);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : isEn ? "Failed to create project" : "Erro ao criar projecto");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={(e) => void handleQuickSubmit(e)} className="space-y-5">
      <div className="rounded-xl border border-teal-200/80 bg-gradient-to-r from-teal-50/80 via-white to-emerald-50/50 p-4 text-xs text-teal-950">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold">
            <Zap className="h-4 w-4 text-teal-700" />
            <span>
              {isEn
                ? "Quick Study Setup — Model feasibility in 30 seconds"
                : "Criação Rápida de Estudo — Comece a modelar em 30 segundos"}
            </span>
          </div>
          <Badge variant="success">
            {isEn ? "BI/NIF optional until bank filing" : "BI/NIF só na etapa bancária"}
          </Badge>
        </div>
        <p className="mt-1 text-teal-800/90">
          {isEn
            ? "Fill in Project Name, Country, Sector and Investment to unlock Cost Ingestion, Sector Drivers, Sensitivity, Monte Carlo and VUIFF analysis immediately."
            : "Preencha apenas Nome, País, Sector e Investimento para entrar directamente na Ingestão de Custos, Drivers Sectoriais, Análise Financeira e Excel."}
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Input
          label={isEn ? "Project name *" : "Nome do projecto *"}
          placeholder={isEn ? "e.g. AngoPay Digital Payments or Biomass Plant" : "Ex: AngoPay Pagamentos Digitais ou Unidade de Moagem"}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <Input
          label={isEn ? "Promoter / Company (optional)" : "Entidade promotora / Empresa (opcional)"}
          placeholder={isEn ? "Defaults to project name if omitted" : "Se vazio, assume o nome do projecto"}
          value={companyName}
          onChange={(e) => setCompanyName(e.target.value)}
        />

        <SearchableSelect
          label={isEn ? "Country *" : "País *"}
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
          label={isEn ? "Base currency *" : "Moeda base *"}
          value={currency}
          onChange={setCurrency}
          options={toSelectOptions(metadata.currencies)}
        />

        <div className="space-y-2 md:col-span-2">
          {hasMatrix ? (
            <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-100 bg-teal-50/50 px-3 py-2">
              <span className="mr-1 text-[11px] font-semibold text-teal-900">
                Filtro SADC ({agencyInfo?.agency_name ?? activeCountry}):
              </span>
              {(
                [
                  { id: "all", label: isEn ? "All" : "Todos" },
                  { id: "PROMOVIDO_COM_INCENTIVOS", label: isEn ? "Promoted / Incentives" : "Promovido c/ Incentivos" },
                  { id: "NECESSIDADE_ESTRUTURAL", label: isEn ? "Structural Need" : "Défice Estrutural" },
                  { id: "DUAL", label: isEn ? "Dual Priority" : "Dupla Prioridade" },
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
            label={isEn ? "Economic Sector / Macro-Sector *" : "Sector / Macro-Sector Económico *"}
            placeholder={isEn ? "Select sector..." : "Seleccionar sector..."}
            searchPlaceholder={isEn ? "Search sector..." : "Pesquisar sector..."}
            value={sector}
            onChange={setSector}
            options={toSelectOptions(filteredSectors.length > 0 ? filteredSectors : metadata.sectors)}
          />

          {agencyInfo && selectedSectorInfo ? (
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/80 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-zinc-900">
                  {agencyInfo.country_name_pt} · {agencyInfo.agency_name}
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {selectedSectorInfo.tags.includes("PROMOVIDO_COM_INCENTIVOS") ? (
                    <Badge variant="success">PROMOVIDO_COM_INCENTIVOS</Badge>
                  ) : null}
                  {selectedSectorInfo.tags.includes("NECESSIDADE_ESTRUTURAL") ? (
                    <Badge variant="warning">NECESSIDADE_ESTRUTURAL</Badge>
                  ) : null}
                </div>
              </div>
              {selectedSectorInfo.promoted_note_pt ? (
                <p className="mt-1 text-zinc-700">{selectedSectorInfo.promoted_note_pt}</p>
              ) : null}
            </div>
          ) : null}
        </div>

        <MoneyInput
          label={isEn ? `Estimated Investment (${currency}) *` : `Investimento estimado (${currency}) *`}
          placeholder="Ex: 50.000.000"
          value={investment}
          onValueChange={setInvestment}
        />
        <div className="space-y-1.5">
          <Input
            label={isEn ? "Horizon (years) *" : "Horizonte (anos) *"}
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
                {yr} {isEn ? "yrs" : "anos"}
              </button>
            ))}
          </div>
        </div>

        <div className="md:col-span-2 space-y-1.5">
          <label className="block text-xs font-semibold text-zinc-700">
            {isEn ? "Project Regime *" : "Regime do Projecto *"}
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
                {isEn ? "New Venture (Greenfield)" : "Novo Empreendimento (Greenfield)"}
              </p>
              <p className="mt-0.5 text-[11px] opacity-80">
                {isEn
                  ? "Empresa em constituição ou projecto iniciado do zero."
                  : "Empresa em constituição ou unidade criada de raiz."}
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
                {isEn ? "Expansion / Operating Company (Brownfield)" : "Expansão / Empresa em Operação"}
              </p>
              <p className="mt-0.5 text-[11px] opacity-80">
                {isEn
                  ? "Already operating — includes historical financials, existing assets/debt & incremental ROI."
                  : "Empresa já activa — inclui histórico de Balanço/DRE, dívida pré-existente e retorno incremental."}
              </p>
            </button>
          </div>
        </div>

        <div className="md:col-span-2">
          <Textarea
            label={isEn ? "Brief scope (optional)" : "Objecto sumário (opcional)"}
            rows={2}
            placeholder={
              isEn
                ? "Target market, unit capacity or strategic thesis..."
                : "Mercado-alvo, capacidade produtiva ou resumo da tese..."
            }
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
          <Sparkles className="h-4 w-4" />
          {isEn
            ? "Switch to Full 5-Step Bankable Dossier"
            : "Ir para Dossiê Completo (5 Passos · BI/NIF/Pro-forma)"}
        </Button>
        <Button type="submit" loading={submitting} className="shadow-md">
          {isEn ? "Create Study Now" : "Criar Estudo Agora"}
          <ArrowRight className="h-4 w-4" />
        </Button>
      </div>
    </form>
  );
}
