"use client";

import type { Dispatch, SetStateAction } from "react";
import { Database, Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { MoneyInput } from "@/components/ui/money-input";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { CostPriceSummaryItem } from "@/lib/types/connect";
import type { CompanyNifLookup, Project } from "@/lib/types/project";

import { COST_CENTER_OPTIONS, LEGAL_ASSET_CLASS_OPTIONS } from "./ingestion-modals";

export interface IngestionNewItemState {
  item_type: string;
  category: string;
  description: string;
  quantity: string;
  unit: string;
  unit_price: string;
  currency: string;
  supplier_nif: string;
  asset_class: string;
  cost_center: string;
  cost_group: string;
}

export function IngestionAddItemModal({
  open,
  onClose,
  onAddItem,
  project,
  fmtMoney,
  newItem,
  setNewItem,
  costDbItems,
  costDbLoading,
  costDbSearch,
  setCostDbSearch,
  onApplyCostDbSelection,
  opexGroupTemplates,
  supplierInfo,
  setSupplierInfo,
  lookingUpNif,
  onLookupSupplierNif,
}: {
  open: boolean;
  onClose: () => void;
  onAddItem: () => void;
  project: Project;
  fmtMoney: (amount: string | number | undefined, currency?: string) => string;
  newItem: IngestionNewItemState;
  setNewItem: Dispatch<SetStateAction<IngestionNewItemState>>;
  costDbItems: CostPriceSummaryItem[];
  costDbLoading: boolean;
  costDbSearch: string;
  setCostDbSearch: (v: string) => void;
  onApplyCostDbSelection: (item: CostPriceSummaryItem) => void;
  opexGroupTemplates: Array<{
    key: string;
    label: string;
    cost_center: string;
    sub_items: Array<{ label: string }>;
  }>;
  supplierInfo: CompanyNifLookup | null;
  setSupplierInfo: (v: CompanyNifLookup | null) => void;
  lookingUpNif: boolean;
  onLookupSupplierNif: () => void;
}) {
  const { t, locale } = useI18n();
  const isAngola = (project.country || "AO").toUpperCase() === "AO";

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={tri(locale, "Adicionar item de custo", "Add cost item", "Ajouter un poste de coût")}
      description={tri(
        locale,
        "Consulte o NIF do fornecedor na AGT antes de adicionar.",
        "Consult supplier NIF on AGT before adding.",
        "Consultez le NIF du fournisseur avant d'ajouter.",
      )}
      size="lg"
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button onClick={onAddItem}>
            {tri(locale, "Adicionar", "Add", "Ajouter")}
          </Button>
        </div>
      }
    >
      <div className="mb-3 rounded-xl border border-teal-200 bg-teal-50/40 p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="flex items-center gap-1.5 text-xs font-semibold text-teal-900">
            <Database className="h-3.5 w-3.5" />
            {tri(
              locale,
              `Preencher com Cost Connect (${project.country || "AO"} · ${project.currency})`,
              `Africa Cost DB (${project.country || "AO"} · ${project.currency})`,
              `Remplir via Cost Connect (${project.country || "AO"} · ${project.currency})`,
            )}
          </span>
          <span className="text-[11px] text-teal-700">
            {costDbLoading
              ? tri(locale, "A carregar…", "Loading catalog…", "Chargement du catalogue…")
              : `${costDbItems.length} ${tri(locale, "referências", "items", "références")}`}
          </span>
        </div>
        <Input
          label=""
          placeholder={tri(
            locale,
            "Pesquisar na Cost DB (ex.: cimento, solar, salário, gasóleo, tractor…)",
            "Search Cost DB (e.g. cement, solar, salary, diesel, tractor…)",
            "Rechercher dans Cost DB (ex. : ciment, solaire, salaire, diesel, tracteur…)",
          )}
          value={costDbSearch}
          onChange={(e) => setCostDbSearch(e.target.value)}
          className="mt-2"
        />
        {costDbItems.length > 0 ? (
          <div className="mt-2 max-h-36 divide-y divide-zinc-100 overflow-y-auto rounded-lg border border-zinc-200 bg-white">
            {costDbItems
              .filter((it) => {
                const q = costDbSearch.trim().toLowerCase();
                if (!q) {
                  return newItem.item_type === "opex"
                    ? it.category === "labor" || it.category === "agriculture" || it.category === "logistics"
                    : it.category === "construction" || it.category === "equipment" || it.category === "energy";
                }
                return (
                  it.product.toLowerCase().includes(q) ||
                  it.product_code.toLowerCase().includes(q)
                );
              })
              .slice(0, 10)
              .map((it) => (
                <button
                  key={`${it.product_code}-${it.province}`}
                  type="button"
                  onClick={() => onApplyCostDbSelection(it)}
                  className="flex w-full items-center justify-between gap-2 px-2.5 py-1.5 text-left text-xs hover:bg-teal-50"
                >
                  <span className="truncate font-medium text-zinc-800">
                    {it.product} <span className="text-zinc-400">({it.unit})</span>
                  </span>
                  <span className="shrink-0 font-mono font-semibold text-teal-700">
                    {fmtMoney(it.averagePrice, it.currency)}
                  </span>
                </button>
              ))}
          </div>
        ) : null}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {newItem.item_type === "opex" && opexGroupTemplates.length > 0 ? (
          <div className="rounded-lg border border-emerald-200/80 bg-emerald-50/40 p-2.5 text-xs sm:col-span-2">
            <p className="mb-1.5 font-semibold text-emerald-950">
              {tri(
                locale,
                "Bloco Funcional OPEX & Sub-rubricas (Clique para preencher)",
                "Functional OPEX Group & Sub-items (Click to pre-fill)",
                "Groupe Fonctionnel OPEX & Sous-rubriques (Cliquez pour pré-remplir)",
              )}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {opexGroupTemplates.map((grp) => (
                <button
                  key={grp.key}
                  type="button"
                  onClick={() =>
                    setNewItem((p) => ({
                      ...p,
                      category: grp.label,
                      cost_group: grp.key,
                      cost_center: grp.cost_center,
                    }))
                  }
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                    newItem.cost_group === grp.key || newItem.category === grp.label
                      ? "border-emerald-700 bg-emerald-100 text-emerald-900"
                      : "border-zinc-200 bg-white text-zinc-700 hover:bg-emerald-50"
                  }`}
                >
                  {grp.label}
                </button>
              ))}
            </div>
            {(() => {
              const activeGrp = opexGroupTemplates.find(
                (g) => g.key === newItem.cost_group || g.label === newItem.category,
              );
              if (!activeGrp || !activeGrp.sub_items.length) return null;
              return (
                <div className="mt-2 flex flex-wrap items-center gap-1">
                  <span className="text-[10px] text-zinc-500">
                    {tri(locale, "Sub-rubricas:", "Sub-items:", "Sous-rubriques :")}
                  </span>
                  {activeGrp.sub_items.map((si) => (
                    <button
                      key={si.label}
                      type="button"
                      onClick={() => setNewItem((p) => ({ ...p, description: si.label }))}
                      className="rounded border border-zinc-200 bg-white px-2 py-0.5 text-[10px] text-zinc-700 hover:border-teal-500 hover:text-teal-800"
                    >
                      + {si.label}
                    </button>
                  ))}
                </div>
              );
            })()}
          </div>
        ) : null}
        <Select
          label={tri(locale, "Tipo", "Type", "Type")}
          value={newItem.item_type}
          onChange={(e) => setNewItem((p) => ({ ...p, item_type: e.target.value }))}
        >
          <option value="capex">CAPEX</option>
          <option value="opex">OPEX</option>
        </Select>
        <Input
          label={t("ingestion.category")}
          value={newItem.category}
          onChange={(e) => setNewItem((p) => ({ ...p, category: e.target.value }))}
        />
        <Input
          label={t("ingestion.description")}
          value={newItem.description}
          onChange={(e) => setNewItem((p) => ({ ...p, description: e.target.value }))}
          className="sm:col-span-2"
        />
        <MoneyInput
          label={t("ingestion.quantity")}
          value={newItem.quantity}
          maxDecimals={4}
          onValueChange={(raw) => setNewItem((p) => ({ ...p, quantity: raw || "1" }))}
        />
        <Input
          label={tri(locale, "Unidade", "Unit", "Unité")}
          placeholder={tri(locale, "un / kg / L / mês", "un / kg / L / mo", "u / kg / L / mois")}
          value={newItem.unit}
          onChange={(e) => setNewItem((p) => ({ ...p, unit: e.target.value }))}
        />
        <MoneyInput
          label={t("ingestion.unitPrice")}
          placeholder={tri(locale, "Ex: 250.000", "E.g. 250,000", "Ex. : 250 000")}
          value={newItem.unit_price}
          onValueChange={(raw) => setNewItem((p) => ({ ...p, unit_price: raw }))}
        />
        <Select
          label={tri(locale, "Moeda do Preço (auto FX)", "Price Currency (auto-FX)", "Devise du Prix (change auto.)")}
          value={newItem.currency}
          onChange={(e) => setNewItem((p) => ({ ...p, currency: e.target.value }))}
        >
          <option value={project.currency}>{project.currency}</option>
          {["AOA", "USD", "EUR", "ZAR", "MZN", "NGN", "KES", "BWP", "NAD", "ZMW"]
            .filter((c) => c !== project.currency)
            .map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
        </Select>
        <Select
          label={tri(locale, "Centro de Custos (Analítica)", "Cost Center (Analytical)", "Centre de Coûts (Analytique)")}
          value={newItem.cost_center}
          onChange={(e) => setNewItem((p) => ({ ...p, cost_center: e.target.value }))}
        >
          <option value="">{tri(locale, "Automático por categoria", "Auto-classify by category", "Automatique par catégorie")}</option>
          {COST_CENTER_OPTIONS.map((cc) => (
            <option key={cc.code} value={cc.code}>
              {tri(locale, cc.pt, cc.en, cc.fr)}
            </option>
          ))}
        </Select>
        {newItem.item_type === "capex" ? (
          <Select
            label={
              isAngola
                ? tri(locale, "Classe Legal Amortização (DP 207/15)", "Statutory Asset Class (DP 207/15)", "Classe Légale Amortissement (DP 207/15)")
                : tri(
                    locale,
                    `Classe Legal Amortização (${project.country || "SADC"})`,
                    `Statutory Asset Class (${project.country || "SADC"} / IAS 16)`,
                    `Classe Légale Amortissement (${project.country || "SADC"} / IAS 16)`,
                  )
            }
            value={newItem.asset_class}
            onChange={(e) => setNewItem((p) => ({ ...p, asset_class: e.target.value }))}
          >
            <option value="">{tri(locale, "Automático por activo", "Auto-infer from asset", "Automatique par actif")}</option>
            {LEGAL_ASSET_CLASS_OPTIONS.map((ac) => (
              <option key={ac.code} value={ac.code}>
                {tri(locale, ac.pt, ac.en, ac.fr)}
              </option>
            ))}
          </Select>
        ) : null}
        <Input
          label={
            isAngola
              ? tri(locale, "NIF do fornecedor *", "Supplier NIF *", "NIF du fournisseur *")
              : tri(locale, "NIF / NUIT do fornecedor (opcional)", "Supplier Tax ID (optional)", "N° fiscal du fournisseur (optionnel)")
          }
          placeholder={isAngola ? "Ex: 5410003284" : tri(locale, "NIF opcional", "Optional Tax ID", "N° fiscal optionnel")}
          value={newItem.supplier_nif}
          onChange={(e) => {
            setSupplierInfo(null);
            setNewItem((p) => ({ ...p, supplier_nif: e.target.value }));
          }}
        />
        <div className="flex items-end">
          <Button
            type="button"
            variant="outline"
            className="w-full"
            loading={lookingUpNif}
            onClick={onLookupSupplierNif}
          >
            <Search className="h-4 w-4" />
            {isAngola
              ? tri(locale, "Buscar AGT", "AGT lookup", "Vérifier AGT")
              : tri(locale, "Consultar NIF", "Lookup Tax ID", "Vérifier N° fiscal")}
          </Button>
        </div>
        {supplierInfo ? (
          <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-3 text-sm text-teal-950 sm:col-span-2">
            <p className="font-semibold">{supplierInfo.company_name}</p>
            <p className="mt-1 text-xs">NIF {supplierInfo.nif}</p>
          </div>
        ) : (
          <p className="text-xs text-zinc-500 sm:col-span-2">
            {isAngola
              ? tri(
                  locale,
                  "Consulte o NIF no portal AGT/MINFIN para preencher automaticamente os dados do fornecedor.",
                  "Look up the NIF on the AGT/MINFIN portal to auto-fill supplier details.",
                  "Consultez le NIF sur le portail AGT/MINFIN pour pré-remplir le fournisseur.",
                )
              : tri(
                  locale,
                  "Para projectos SADC fora de Angola, a consulta fiscal do fornecedor é opcional.",
                  "For non-Angola SADC projects, supplier Tax ID lookup is optional.",
                  "Pour les projets SADC hors Angola, la vérification fiscale du fournisseur est optionnelle.",
                )}
          </p>
        )}
      </div>
    </Modal>
  );
}
