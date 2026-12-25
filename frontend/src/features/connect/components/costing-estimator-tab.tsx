"use client";

import Link from "next/link";
import { ArrowRight, Building2, Calculator, Send } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { CONNECT_COUNTRIES as COUNTRIES } from "@/features/connect/lib/connect-defaults";
import { tri } from "@/i18n/tri";
import type {
  ProjectCostingResponse,
  VmicoBudgetTemplateItem,
  VmicoDynamicBudgetResponse,
} from "@/lib/types/connect";
import type { Project } from "@/lib/types/project";
import { safeLocale } from "@/lib/utils/number-format";

export function CostingEstimatorTab({
  cType,
  onCTypeChange,
  budgetTemplates,
  cCountry,
  onCCountryChange,
  cProvince,
  onCProvinceChange,
  cCapacity,
  onCCapacityChange,
  cArea,
  onCAreaChange,
  cEmployees,
  onCEmployeesChange,
  cCurrency,
  onCCurrencyChange,
  generatingDynamic,
  estimatingCost,
  injectingBudget,
  onGenerateDynamicBudget,
  onEstimateCosting,
  userProjects,
  injectProjectId,
  onInjectProjectIdChange,
  dynamicBudget,
  costingResult,
}: {
  cType: string;
  onCTypeChange: (v: string) => void;
  budgetTemplates: VmicoBudgetTemplateItem[];
  cCountry: string;
  onCCountryChange: (v: string) => void;
  cProvince: string;
  onCProvinceChange: (v: string) => void;
  cCapacity: string;
  onCCapacityChange: (v: string) => void;
  cArea: string;
  onCAreaChange: (v: string) => void;
  cEmployees: string;
  onCEmployeesChange: (v: string) => void;
  cCurrency: string;
  onCCurrencyChange: (v: string) => void;
  generatingDynamic: boolean;
  estimatingCost: boolean;
  injectingBudget: boolean;
  onGenerateDynamicBudget: (injectIntoProject: boolean) => void;
  onEstimateCosting: () => void;
  userProjects: Project[];
  injectProjectId: string;
  onInjectProjectIdChange: (v: string) => void;
  dynamicBudget: VmicoDynamicBudgetResponse | null;
  costingResult: ProjectCostingResponse | null;
}) {
  const { locale, intlLocale } = useI18n();

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-12">
        <Card variant="panel" className="space-y-3 lg:col-span-5">
          <CardHeader
            eyebrow="POST /api/v1/budget/generate & /project/costing"
            title={tri(locale, "Gerador Dinâmico de Orçamento V-MICO", "V-MICO Dynamic Budget Generator", "Générateur Dynamique de Budget V-MICO")}
            description={tri(
              locale,
              "Calcula linhas WBS CAPEX/OPEX por fórmulas de capacidade usando os preços vivos validados do V-MICO e injecta directamente num projecto.",
              "Computes CAPEX/OPEX WBS lines by capacity formulas using live validated V-MICO prices and injects them directly into a project.",
              "Calcule les lignes WBS CAPEX/OPEX par formules de capacité à partir des prix V-MICO validés et les injecte dans un projet.",
            )}
          />
          <div className="space-y-3 text-xs">
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                {tri(locale, "Template / Tipologia de Projecto", "Project Template / Typology", "Modèle / Typologie de Projet")}
              </label>
              <select
                value={cType}
                onChange={(e) => onCTypeChange(e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5"
              >
                {budgetTemplates.map((t) => (
                  <option key={t.template_code} value={t.template_code}>
                    {tri(locale, t.name_pt, t.name_en, t.name_fr ?? t.name_en)} ({t.template_code})
                  </option>
                ))}
                {!budgetTemplates.some((t) => t.template_code === "water_factory") ? (
                  <option value="water_factory">
                    {tri(
                      locale,
                      "Fábrica de Água & Dessalinização (water_factory)",
                      "Water & Desalination Plant (water_factory)",
                      "Usine d'Eau & Dessalement (water_factory)",
                    )}
                  </option>
                ) : null}
                <option value="warehouse">
                  {tri(locale, "Armazém Logístico & Cadeia de Frio", "Logistics Warehouse & Cold Chain", "Entrepôt Logistique & Chaîne du Froid")}
                </option>
                <option value="clinic">
                  {tri(locale, "Clínica Médica / Centro Diagnóstico", "Medical Clinic / Diagnostic Center", "Clinique Médicale / Centre de Diagnostic")}
                </option>
                <option value="hotel">
                  {tri(locale, "Hotel & Complexo Turístico", "Hotel & Hospitality Resort", "Hôtel & Complexe Touristique")}
                </option>
                <option value="retail_store">
                  {tri(locale, "Supermercado / Centro Comercial", "Supermarket / Retail Center", "Supermarché / Centre Commercial")}
                </option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block font-semibold text-slate-700">
                  {tri(locale, "País", "Country", "Pays")}
                </label>
                <select
                  value={cCountry}
                  onChange={(e) => onCCountryChange(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5"
                >
                  {COUNTRIES.map((c) => (
                    <option key={c.code} value={c.code}>
                      {tri(locale, c.pt, c.en, c.fr)}
                    </option>
                  ))}
                </select>
              </div>
              <Input
                label={tri(locale, "Província / Cidade", "Province / City", "Province / Ville")}
                value={cProvince}
                onChange={(e) => onCProvinceChange(e.target.value)}
              />
            </div>
            <div className="grid grid-cols-4 gap-2">
              <Input
                label={tri(locale, "Capacidade", "Capacity", "Capacité")}
                type="number"
                value={cCapacity}
                onChange={(e) => onCCapacityChange(e.target.value)}
              />
              <Input
                label={tri(locale, "Área (m²)", "Area (m²)", "Surface (m²)")}
                type="number"
                value={cArea}
                onChange={(e) => onCAreaChange(e.target.value)}
              />
              <Input
                label={tri(locale, "Equipa (nº)", "Staff (qty)", "Équipe (eff.)")}
                type="number"
                value={cEmployees}
                onChange={(e) => onCEmployeesChange(e.target.value)}
              />
              <div>
                <label className="mb-1 block font-semibold text-slate-700">
                  {tri(locale, "Moeda", "Currency", "Devise")}
                </label>
                <select
                  value={cCurrency}
                  onChange={(e) => onCCurrencyChange(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2"
                >
                  {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <Button className="w-full" loading={generatingDynamic} onClick={() => onGenerateDynamicBudget(false)}>
                <Calculator className="h-4 w-4" /> {tri(locale, "Gerar WBS V-MICO", "Generate V-MICO WBS", "Générer WBS V-MICO")}
              </Button>
              <Button variant="outline" className="w-full" loading={estimatingCost} onClick={onEstimateCosting}>
                {tri(locale, "Estimar /costing", "Estimate /costing", "Estimer /costing")}
              </Button>
            </div>

            {userProjects.length > 0 ? (
              <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                <label className="block font-semibold text-slate-700">
                  {tri(
                    locale,
                    "Injectar Itens Directamente num Projecto do Estúdio",
                    "Inject Items Directly into a Studio Project",
                    "Injecter les Lignes dans un Projet du Studio",
                  )}
                </label>
                <select
                  value={injectProjectId}
                  onChange={(e) => onInjectProjectIdChange(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                >
                  {userProjects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.currency} · {p.country})
                    </option>
                  ))}
                </select>
                <Button
                  size="sm"
                  className="w-full bg-emerald-700 text-white hover:bg-emerald-600"
                  loading={injectingBudget}
                  onClick={() => onGenerateDynamicBudget(true)}
                >
                  <Send className="h-3.5 w-3.5" />{" "}
                  {tri(
                    locale,
                    "Gerar & Injectar no Projecto Seleccionado",
                    "Generate & Inject into Selected Project",
                    "Générer & Injecter dans le Projet",
                  )}
                </Button>
              </div>
            ) : null}
          </div>
        </Card>

        <Card variant="panel" className="lg:col-span-7">
          <CardHeader
            title={
              dynamicBudget
                ? `${dynamicBudget.template_name} · Cap. ${safeLocale(dynamicBudget.capacity, intlLocale)} ${dynamicBudget.capacity_unit}`
                : costingResult
                  ? `${costingResult.projectTypeLabel} · ${costingResult.province} (${costingResult.country})`
                  : tri(locale, "Resultado do Gerador Dinâmico V-MICO", "V-MICO Dynamic Generator Output", "Résultat du Générateur Dynamique V-MICO")
            }
            description={
              dynamicBudget
                ? `${tri(locale, "Praça:", "Market:", "Place :")} ${dynamicBudget.province} (${dynamicBudget.country}) · ${tri(locale, "Factor Regional:", "Regional Factor:", "Facteur Régional :")} ${dynamicBudget.regional_logistics_factor}x · ${tri(locale, "Preços vivos V-MICO", "Live V-MICO prices", "Prix V-MICO en direct")}`
                : costingResult
                  ? `${tri(locale, "Factor Logístico Regional:", "Regional Logistics Factor:", "Facteur Logistique Régional :")} ${costingResult.regionalLogisticsFactor}x · ${tri(locale, "Potência Solar Ref.:", "Ref. Solar Power:", "Puissance Solaire Réf. :")} ${costingResult.estimatedPowerKw} kW`
                  : tri(
                      locale,
                      "Seleccione um template (ex.: water_factory) e clique em Gerar WBS V-MICO",
                      "Select a template (e.g. water_factory) and click Generate V-MICO WBS",
                      "Sélectionnez un modèle (ex. : water_factory) et cliquez sur Générer WBS V-MICO",
                    )
            }
          />

          {dynamicBudget ? (
            <div className="space-y-3">
              <div className="grid gap-2.5 sm:grid-cols-3">
                <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                  <p className="text-[10px] font-semibold uppercase text-amber-300">
                    {tri(locale, "CAPEX Dinâmico V-MICO", "V-MICO Dynamic CAPEX", "CAPEX Dynamique V-MICO")}
                  </p>
                  <p className="mt-1 text-lg font-bold tabular-nums">
                    {safeLocale(dynamicBudget.capex_total, intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                  </p>
                  <p className="text-[10px] text-slate-200">
                    {dynamicBudget.capex_items.length} {tri(locale, "linhas WBS CAP-*", "WBS CAP-* lines", "lignes WBS CAP-*")}
                  </p>
                </div>
                <div className="rounded-xl bg-emerald-800 p-3 text-white">
                  <p className="text-[10px] font-semibold uppercase text-emerald-200">
                    {tri(locale, "OPEX Anual (Ano 1)", "Annual OPEX (Year 1)", "OPEX Annuel (An 1)")}
                  </p>
                  <p className="mt-1 text-lg font-bold tabular-nums">
                    {safeLocale(dynamicBudget.opex_annual_total, intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                  </p>
                  <p className="text-[10px] text-emerald-100">
                    {dynamicBudget.opex_items.length} {tri(locale, "linhas WBS OPE-*", "WBS OPE-* lines", "lignes WBS OPE-*")}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                  <p className="font-semibold uppercase text-slate-500">
                    {tri(locale, "Orçamento Ano 1 Total", "Total Year 1 Budget", "Budget Total An 1")}
                  </p>
                  <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                    {safeLocale(dynamicBudget.total_first_year_budget, intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                  </p>
                </div>
              </div>

              <div className="max-h-72 space-y-1.5 overflow-y-auto text-xs">
                {[...dynamicBudget.capex_items, ...dynamicBudget.opex_items].map((it, idx) => (
                  <div
                    key={`${it.wbs_code}-${idx}`}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
                  >
                    <div>
                      <div className="flex items-center gap-1.5">
                        <Badge variant={it.item_type === "capex" ? "info" : "warning"}>{it.item_type.toUpperCase()}</Badge>
                        <span className="font-mono text-[10px] font-bold text-slate-500">{it.wbs_code}</span>
                        <strong className="text-slate-900">{it.category}</strong>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">
                        {it.description} · {safeLocale(it.quantity, intlLocale)} {it.unit} ×{" "}
                        {safeLocale(it.unit_price, intlLocale, { maximumFractionDigits: 0 })} ({it.price_source})
                      </p>
                    </div>
                    <span className="font-bold tabular-nums text-[#0B2265]">
                      {safeLocale(it.amount, intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                    </span>
                  </div>
                ))}
              </div>

              <div className="flex flex-wrap justify-end gap-2">
                <Link
                  href={`/projects/new?sector=${encodeURIComponent(dynamicBudget.sector)}&country=${encodeURIComponent(dynamicBudget.country)}&province=${encodeURIComponent(dynamicBudget.province)}&currency=${encodeURIComponent(dynamicBudget.currency)}&investment_amount=${encodeURIComponent(String(Math.round(dynamicBudget.capex_total)))}&name=${encodeURIComponent(`${dynamicBudget.template_name} (${dynamicBudget.province})`)}`}
                >
                  <Button size="sm" className="bg-amber-600 font-semibold text-slate-950 hover:bg-amber-300">
                    {tri(locale, "Criar Novo Projecto com Este Orçamento", "Create New Project with This Budget", "Créer un Projet avec ce Budget")}{" "}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            </div>
          ) : !costingResult ? (
            <div className="flex h-52 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-500">
              <Building2 className="mb-2 h-8 w-8 text-[#0B2265]/40" />
              {tri(
                locale,
                "Gere aqui um orçamento paramétrico auditável por fórmulas (`/budget/generate`) e lance ou injecte num projecto.",
                "Generate a formula-auditable parametric budget (`/budget/generate`) here and launch or inject into a project.",
                "Générez ici un budget paramétrique auditable (`/budget/generate`) et injectez-le dans un projet.",
              )}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-2.5 sm:grid-cols-4">
                <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                  <p className="text-[10px] font-semibold uppercase text-amber-300">
                    {tri(locale, "CAPEX Total Estimado", "Estimated Total CAPEX", "CAPEX Total Estimé")}
                  </p>
                  <p className="mt-1 text-lg font-bold tabular-nums">
                    {safeLocale(costingResult.capexTotal ?? costingResult.totalCost, intlLocale, { maximumFractionDigits: 0 })}{" "}
                    {costingResult.currency}
                  </p>
                  <p className="text-[10px] text-slate-200">
                    {safeLocale(costingResult.costPerM2, intlLocale, { maximumFractionDigits: 0 })} / m²
                  </p>
                </div>
                <div className="rounded-xl bg-emerald-800 p-3 text-white">
                  <p className="text-[10px] font-semibold uppercase text-emerald-200">
                    {tri(locale, "OPEX Anual (Ano 1)", "Annual OPEX (Year 1)", "OPEX Annuel (An 1)")}
                  </p>
                  <p className="mt-1 text-lg font-bold tabular-nums">
                    {safeLocale(costingResult.opexTotalAnnual ?? costingResult.laborCost, intlLocale, { maximumFractionDigits: 0 })}{" "}
                    {costingResult.currency}
                  </p>
                  <p className="text-[10px] text-emerald-100">
                    {tri(locale, "Pessoal · Energia · Insumos", "Staff · Energy · Inputs", "Personnel · Énergie · Intrants")}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                  <p className="text-slate-500">{tri(locale, "Construção Civil", "Civil Works", "Génie Civil")}</p>
                  <p className="mt-1 font-bold text-slate-900 tabular-nums">
                    {safeLocale(costingResult.constructionCost, intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                  <p className="text-slate-500">{tri(locale, "Equipamentos & Linhas", "Equipment & Lines", "Équipements & Lignes")}</p>
                  <p className="mt-1 font-bold text-slate-900 tabular-nums">
                    {safeLocale(costingResult.equipmentCost, intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                  </p>
                </div>
              </div>

              <div className="space-y-1.5 text-xs">
                {costingResult.suggestedProjectItems.map((it) => (
                  <div
                    key={it.category}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
                  >
                    <span>
                      <strong>{it.category}</strong> <span className="text-slate-400">({it.unit})</span>
                    </span>
                    <span className="font-bold tabular-nums text-[#0B2265]">
                      {safeLocale(it.amount, intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                    </span>
                  </div>
                ))}
              </div>

              <div className="flex justify-end">
                <Link
                  href={`/projects/new?sector=${encodeURIComponent(costingResult.sectorCode)}&country=${encodeURIComponent(costingResult.country)}&province=${encodeURIComponent(costingResult.province)}&currency=${encodeURIComponent(costingResult.currency)}&investment_amount=${encodeURIComponent(String(Math.round(costingResult.totalCost)))}&name=${encodeURIComponent(`${costingResult.projectTypeLabel} (${costingResult.province})`)}`}
                >
                  <Button size="sm" className="bg-amber-600 font-semibold text-slate-950 hover:bg-amber-300">
                    {tri(locale, "Criar Projecto com Este Orçamento", "Create Project with This Budget", "Créer un Projet avec ce Budget")}{" "}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
