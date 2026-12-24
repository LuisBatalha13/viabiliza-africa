"use client";

import { Calculator } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ProjectCostingResponse } from "@/lib/types/connect";
import type { Project } from "@/lib/types/project";

export function IngestionCostingModal({
  open,
  onClose,
  project,
  fmtMoney,
  costingType,
  setCostingType,
  costingArea,
  setCostingArea,
  costingEmployees,
  setCostingEmployees,
  costingLoading,
  costingImporting,
  costingPreview,
  onPreviewCosting,
  onImportCosting,
}: {
  open: boolean;
  onClose: () => void;
  project: Project;
  fmtMoney: (amount: string | number | undefined, currency?: string) => string;
  costingType: string;
  setCostingType: (v: string) => void;
  costingArea: string;
  setCostingArea: (v: string) => void;
  costingEmployees: string;
  setCostingEmployees: (v: string) => void;
  costingLoading: boolean;
  costingImporting: boolean;
  costingPreview: ProjectCostingResponse | null;
  onPreviewCosting: () => void;
  onImportCosting: () => void;
}) {
  const { t, locale } = useI18n();

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={tri(
        locale,
        "Orçamentador Cost Connect (CAPEX + OPEX)",
        "Cost Connect Parametric Estimator (CAPEX + OPEX)",
        "Estimateur Paramétrique Cost Connect (CAPEX + OPEX)",
      )}
      description={tri(
        locale,
        `Estima rubricas reais de CAPEX e OPEX (Ano 1) a partir da Africa Cost DB em ${project.currency}.`,
        `Generates live CAPEX & Year-1 OPEX lines from Africa Cost DB in ${project.currency}.`,
        `Génère des postes CAPEX et OPEX (An 1) à partir de l'Africa Cost DB en ${project.currency}.`,
      )}
      size="lg"
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          {costingPreview ? (
            <Button loading={costingImporting} onClick={onImportCosting}>
              {tri(
                locale,
                "Importar CAPEX + OPEX para o Projecto",
                "Import CAPEX + OPEX items",
                "Importer les postes CAPEX + OPEX",
              )}
            </Button>
          ) : null}
        </div>
      }
    >
      <div className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <Select
              label={tri(locale, "Tipologia", "Project Archetype", "Typologie de Projet")}
              value={costingType}
              onChange={(e) => setCostingType(e.target.value)}
            >
              <option value="agro_farm">{tri(locale, "Agro-Indústria & Processamento", "Agro-Industry & Processing", "Agro-industrie & Transformation")}</option>
              <option value="factory">{tri(locale, "Unidade Industrial / Fábrica", "Industrial Plant / Factory", "Unité Industrielle / Usine")}</option>
              <option value="warehouse">{tri(locale, "Armazém & Cadeia de Frio", "Warehouse & Cold Chain", "Entrepôt & Chaîne du Froid")}</option>
              <option value="clinic">{tri(locale, "Clínica Médica / Diagnóstico", "Medical Clinic / Diagnostics", "Clinique Médicale / Diagnostic")}</option>
              <option value="hotel">{tri(locale, "Hotel & Complexo Turístico", "Hotel & Tourism Resort", "Hôtel & Complexe Touristique")}</option>
              <option value="solar_plant">{tri(locale, "Central Solar / Mini-Rede", "Solar Plant / Mini-Grid", "Centrale Solaire / Mini-Réseau")}</option>
              <option value="retail_store">{tri(locale, "Supermercado / Retalho", "Supermarket / Retail", "Supermarché / Commerce")}</option>
            </Select>
          </div>
          <Input
            label={tri(locale, "Área (m²)", "Area (m²)", "Surface (m²)")}
            type="number"
            value={costingArea}
            onChange={(e) => setCostingArea(e.target.value)}
          />
          <Input
            label={tri(locale, "Equipa", "Staff", "Effectif")}
            type="number"
            value={costingEmployees}
            onChange={(e) => setCostingEmployees(e.target.value)}
          />
        </div>
        <Button size="sm" variant="secondary" loading={costingLoading} onClick={onPreviewCosting}>
          <Calculator className="h-4 w-4" />{" "}
          {tri(locale, "Calcular CAPEX + OPEX", "Calculate CAPEX & OPEX", "Calculer CAPEX & OPEX")}
        </Button>
        {costingPreview ? (
          <div className="space-y-3 text-xs">
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="rounded-lg border border-blue-200 bg-blue-50/70 p-2.5">
                <p className="font-semibold text-blue-900">
                  {tri(locale, "CAPEX Total:", "Total CAPEX:", "CAPEX Total :")} {fmtMoney(costingPreview.capexTotal ?? costingPreview.totalCost, costingPreview.currency)}
                </p>
              </div>
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5">
                <p className="font-semibold text-emerald-900">
                  {tri(locale, "OPEX Ano 1:", "Year-1 OPEX:", "OPEX An 1 :")} {fmtMoney(costingPreview.opexTotalAnnual ?? costingPreview.laborCost, costingPreview.currency)}
                </p>
              </div>
            </div>
            <div className="max-h-52 divide-y overflow-y-auto rounded-lg border">
              {[...(costingPreview.capexItems ?? []), ...(costingPreview.opexItems ?? [])].map((row, idx) => (
                <div key={`${row.category}-${idx}`} className="flex items-center justify-between gap-2 px-3 py-2">
                  <div className="min-w-0">
                    <Badge variant={row.item_type === "capex" ? "info" : "default"} className="mr-1.5">
                      {row.item_type.toUpperCase()}
                    </Badge>
                    <span className="font-medium text-zinc-900">{row.description}</span>
                  </div>
                  <span className="shrink-0 font-mono font-semibold text-zinc-900">
                    {fmtMoney(row.amount, costingPreview.currency)}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </Modal>
  );
}
