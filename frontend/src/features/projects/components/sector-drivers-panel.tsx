"use client";

import { useEffect, useMemo, useState } from "react";
import { ChevronDown, ChevronUp, Play, ShieldCheck, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { projectsApi } from "@/lib/api/projects-api";
import type { SectorKpiItem } from "@/lib/types/project";
import type { OperationalTemplateSpec, SectorFieldSpec } from "@/lib/types/sector-profile";

interface SectorDriversPanelProps {
  projectId?: string;
  sector: string;
  country?: string;
  currency: string;
  locale: string;
  calculating: boolean;
  initialAssumptions?: Record<string, unknown> | null;
  onApply: (assumptions: Record<string, unknown>) => Promise<void> | void;
}

type SectorTier = "primary" | "secondary" | "tertiary";

const SECTOR_TIER_MAP: Record<string, SectorTier> = {
  agriculture: "primary",
  livestock: "primary",
  fisheries: "primary",
  mining: "primary",
  agroindustry: "secondary",
  manufacturing: "secondary",
  energy: "secondary",
  construction: "secondary",
  roads_bridges: "secondary",
  ports_maritime: "secondary",
  water_sanitation: "secondary",
};

const ANGOLA_SADC_PRESETS = [
  { key: "conservative", label: "Conservador", rev: "5", inf: "12" },
  { key: "base", label: "Base", rev: "10", inf: "10" },
  { key: "optimistic", label: "Optimista", rev: "15", inf: "8" },
] as const;

function resolveTier(sector: string): SectorTier {
  return SECTOR_TIER_MAP[(sector || "").toLowerCase()] ?? "tertiary";
}

function buildFallbackTemplate(sector: string, countryCode = "AO", ccy = "AOA"): OperationalTemplateSpec {
  const tier = resolveTier(sector);
  const isAo = (countryCode || "AO").toUpperCase() === "AO";
  if (tier === "primary") {
    return {
      template_id: `${sector || "primary"}_fallback`,
      sector,
      sector_tier: "primary",
      label_pt: isAo ? "Sector Primário (IAS 41 / BNA 10/2020)" : "Sector Primário (IAS 41 / IFC)",
      label_en: isAo ? "Primary Sector (IAS 41 / BNA 10/2020)" : "Primary Sector (IAS 41 / IFC)",
      supported_sectors: [sector],
      default_horizon_years: 7,
      regulatory_frameworks: isAo ? ["IAS 41", "Aviso BNA 10/2020"] : ["IAS 41", "IFRS / IFC"],
      operational_fields: [
        { key: "units", label_pt: "Unidades (ha / efectivo)", label_en: "Units (ha / head)", field_type: "number", unit: "un", default: 50, min_value: 0, max_value: null, required: true },
        { key: "yield_per_unit", label_pt: "Produtividade / un.", label_en: "Yield / unit", field_type: "number", unit: "ton/un", default: 4, min_value: 0, max_value: null, required: true },
        { key: "cycles_per_year", label_pt: "Ciclos / ano", label_en: "Cycles / year", field_type: "number", unit: "ciclos/ano", default: 1.5, min_value: 1, max_value: 12, required: true },
        { key: "loss_rate_pct", label_pt: "Quebra / perda %", label_en: "Loss rate %", field_type: "percentage", unit: "%", default: 8, min_value: 0, max_value: 90, required: true },
        { key: "unit_price_aoa", label_pt: "Preço / un.", label_en: "Price / unit", field_type: "currency", unit: ccy, default: 250000, min_value: 0, max_value: null, required: true },
        { key: "unit_cost_aoa", label_pt: "Custo dir. / un.", label_en: "Direct cost / unit", field_type: "currency", unit: ccy, default: 120000, min_value: 0, max_value: null, required: true },
      ],
    };
  }
  if (tier === "secondary") {
    return {
      template_id: `${sector || "secondary"}_fallback`,
      sector,
      sector_tier: "secondary",
      label_pt: isAo ? "Sector Secundário (BOM Industrial / Dec. Pres. 207/15)" : "Sector Secundário (BOM Industrial / IAS 16)",
      label_en: isAo ? "Secondary Sector (Industrial BOM / DP 207/15)" : "Secondary Sector (Industrial BOM / IAS 16)",
      supported_sectors: [sector],
      default_horizon_years: 7,
      regulatory_frameworks: isAo ? ["CMVMC Industrial", "Dec. Pres. 207/15"] : ["Industrial BOM", "IAS 16 / IFRS"],
      operational_fields: [
        { key: "capacity_units", label_pt: "Cap. instalada (u/ano)", label_en: "Installed cap. (u/yr)", field_type: "number", unit: "un/ano", default: 100000, min_value: 0, max_value: null, required: true },
        { key: "utilization_pct", label_pt: "Utilização %", label_en: "Utilization %", field_type: "percentage", unit: "%", default: 65, min_value: 0, max_value: 100, required: true },
        { key: "unit_price_aoa", label_pt: "Preço un.", label_en: "Unit price", field_type: "currency", unit: ccy, default: 1500, min_value: 0, max_value: null, required: true },
        { key: "bom_unit_cost_aoa", label_pt: "Custo BOM", label_en: "BOM unit cost", field_type: "currency", unit: ccy, default: 750, min_value: 0, max_value: null, required: true },
        { key: "waste_rate_pct", label_pt: "Desperdício %", label_en: "Factory waste %", field_type: "percentage", unit: "%", default: 4, min_value: 0, max_value: 50, required: true },
        { key: "fixed_opex_annual", label_pt: "OPEX fixo / ano", label_en: "Fixed OPEX / yr", field_type: "currency", unit: `${ccy}/yr`, default: 12000000, min_value: 0, max_value: null, required: true },
      ],
    };
  }
  return {
    template_id: `${sector || "tertiary"}_fallback`,
    sector,
    sector_tier: "tertiary",
    label_pt: isAo ? "Sector Terciário (Comércio & Serviços / Retenção)" : "Sector Terciário (Comércio & Serviços / IFRS)",
    label_en: "Tertiary Sector (Commerce & Services / Tax)",
    supported_sectors: [sector],
    default_horizon_years: 5,
    regulatory_frameworks: isAo ? ["PGC Angolano", "AGT"] : ["IFRS / SADC", "Statutory Tax"],
    operational_fields: [
      { key: "volume_units", label_pt: "Volume / clientes", label_en: "Volume / clients", field_type: "number", unit: "un", default: 500, min_value: 0, max_value: null, required: true },
      { key: "occupancy_or_freq", label_pt: "Ocupação / freq. ano", label_en: "Occ. / freq. per yr", field_type: "number", unit: "ciclos/ano", default: 12, min_value: 0, max_value: null, required: true },
      { key: "avg_ticket_aoa", label_pt: "Ticket médio", label_en: "Avg ticket", field_type: "currency", unit: ccy, default: 45000, min_value: 0, max_value: null, required: true },
      { key: "direct_cost_pct", label_pt: "Custo direto / CMV %", label_en: "Direct cost / CMV %", field_type: "percentage", unit: "%", default: 35, min_value: 0, max_value: 95, required: true },
      { key: "fixed_opex_annual", label_pt: "OPEX fixo / ano", label_en: "Fixed OPEX / yr", field_type: "currency", unit: `${ccy}/yr`, default: 8000000, min_value: 0, max_value: null, required: true },
      { key: "withholding_tax_pct", label_pt: "Retenção na fonte %", label_en: "Withholding tax %", field_type: "percentage", unit: "%", default: sector === "services" || sector === "technology" ? 6.5 : 0, min_value: 0, max_value: 20, required: false },
    ],
  };
}

function initDriverState(
  fields: SectorFieldSpec[],
  savedDrivers?: Record<string, unknown> | null,
): Record<string, string> {
  const out: Record<string, string> = {};
  for (const f of fields) {
    const raw = savedDrivers?.[f.key];
    out[f.key] = raw !== undefined && raw !== null && raw !== "" ? String(raw) : String(f.default);
  }
  return out;
}

export function SectorDriversPanel({
  projectId,
  sector,
  country = "AO",
  currency,
  locale,
  calculating,
  initialAssumptions,
  onApply,
}: SectorDriversPanelProps) {
  const isEn = locale === "en";
  const isAo = (country || "AO").toUpperCase() === "AO";
  const [open, setOpen] = useState(false);

  const fallback = useMemo(() => buildFallbackTemplate(sector, country, currency), [sector, country, currency]);
  const [template, setTemplate] = useState<OperationalTemplateSpec>(fallback);

  const savedOpDrivers = useMemo(() => {
    const raw = initialAssumptions?.operational_drivers;
    return raw && typeof raw === "object" && !Array.isArray(raw)
      ? (raw as Record<string, unknown>)
      : null;
  }, [initialAssumptions]);

  const [driverValues, setDriverValues] = useState<Record<string, string>>(() =>
    initDriverState(fallback.operational_fields, savedOpDrivers),
  );

  // V2.0 Financing & NFM parameters hydrated from saved assumptions when available
  const [amortizationSystem, setAmortizationSystem] = useState<"price" | "sac">(() =>
    String(initialAssumptions?.amortization_system || "price").toLowerCase() === "sac" ? "sac" : "price",
  );
  const [loanTermYears, setLoanTermYears] = useState(() =>
    String(initialAssumptions?.loan_term_years ?? 5),
  );
  const [gracePeriodYears, setGracePeriodYears] = useState(() =>
    String(initialAssumptions?.grace_period_years ?? 0),
  );
  const [nfmStockDays, setNfmStockDays] = useState(() =>
    String(initialAssumptions?.nfm_stock_days ?? 30),
  );
  const [nfmReceivableDays, setNfmReceivableDays] = useState(() =>
    String(initialAssumptions?.nfm_receivable_days ?? 15),
  );
  const [nfmPayableDays, setNfmPayableDays] = useState(() =>
    String(initialAssumptions?.nfm_payable_days ?? 30),
  );
  const [treasuryMonths, setTreasuryMonths] = useState(() =>
    String(initialAssumptions?.treasury_reserve_months ?? 1.5),
  );
  const [revenueGrowthRate, setRevenueGrowthRate] = useState(() =>
    String(initialAssumptions?.revenue_growth_rate ?? 10),
  );
  const [inflationRate, setInflationRate] = useState(() =>
    String(initialAssumptions?.inflation_rate ?? 10),
  );
  const [constructionYears, setConstructionYears] = useState(() =>
    String(initialAssumptions?.construction_years ?? 0),
  );
  const [sustainingCapexPct, setSustainingCapexPct] = useState(() =>
    String(initialAssumptions?.sustaining_capex_pct ?? 0),
  );
  const [isPublicPpp, setIsPublicPpp] = useState<boolean>(() =>
    Boolean(
      initialAssumptions?.is_public_ppp ??
        ["roads_bridges", "ports_maritime", "airports", "water_sanitation"].includes(
          sector.toLowerCase(),
        ),
    ),
  );
  const [vgfGrantPct, setVgfGrantPct] = useState(() =>
    String(initialAssumptions?.vgf_grant_pct ?? 0),
  );
  const [availabilityPayAnnual, setAvailabilityPayAnnual] = useState(() =>
    String(initialAssumptions?.availability_payment_annual ?? 0),
  );
  const [economicMult, setEconomicMult] = useState(() =>
    String(initialAssumptions?.economic_benefit_multiplier ?? 1.35),
  );
  const [useLegalDepreciationTable, setUseLegalDepreciationTable] = useState<boolean>(() =>
    Boolean(initialAssumptions?.use_legal_depreciation_table ?? false),
  );
  const [sectorKpis, setSectorKpis] = useState<SectorKpiItem[]>([]);

  useEffect(() => {
    setAmortizationSystem(
      String(initialAssumptions?.amortization_system || "price").toLowerCase() === "sac" ? "sac" : "price",
    );
    setLoanTermYears(String(initialAssumptions?.loan_term_years ?? 5));
    setGracePeriodYears(String(initialAssumptions?.grace_period_years ?? 0));
    setNfmStockDays(String(initialAssumptions?.nfm_stock_days ?? 30));
    setNfmReceivableDays(String(initialAssumptions?.nfm_receivable_days ?? 15));
    setNfmPayableDays(String(initialAssumptions?.nfm_payable_days ?? 30));
    setTreasuryMonths(String(initialAssumptions?.treasury_reserve_months ?? 1.5));
    setRevenueGrowthRate(String(initialAssumptions?.revenue_growth_rate ?? 10));
    setInflationRate(String(initialAssumptions?.inflation_rate ?? 10));
    setConstructionYears(String(initialAssumptions?.construction_years ?? 0));
    setSustainingCapexPct(String(initialAssumptions?.sustaining_capex_pct ?? 0));
    setIsPublicPpp(
      Boolean(
        initialAssumptions?.is_public_ppp ??
          ["roads_bridges", "ports_maritime", "airports", "water_sanitation"].includes(
            sector.toLowerCase(),
          ),
      ),
    );
    setVgfGrantPct(String(initialAssumptions?.vgf_grant_pct ?? 0));
    setAvailabilityPayAnnual(String(initialAssumptions?.availability_payment_annual ?? 0));
    setEconomicMult(String(initialAssumptions?.economic_benefit_multiplier ?? 1.35));
    setUseLegalDepreciationTable(Boolean(initialAssumptions?.use_legal_depreciation_table ?? false));
  }, [projectId, sector, initialAssumptions]);

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    void projectsApi
      .getSectorProfile(projectId, isEn ? "en" : "pt")
      .then((profile) => {
        if (!cancelled && Array.isArray(profile?.sector_kpis)) {
          setSectorKpis(profile.sector_kpis);
        }
      })
      .catch(() => {
        /* ignore profile fetch error */
      });
    return () => {
      cancelled = true;
    };
  }, [projectId, isEn, initialAssumptions]);

  useEffect(() => {
    let cancelled = false;
    setTemplate(fallback);
    setDriverValues(initDriverState(fallback.operational_fields, savedOpDrivers));

    void projectsApi
      .getSectorTemplate(sector)
      .then((remote) => {
        if (!cancelled && remote?.operational_fields?.length) {
          setTemplate(remote);
          setDriverValues(initDriverState(remote.operational_fields, savedOpDrivers));
        }
      })
      .catch(() => {
        // Fallback template remains active gracefully
      });

    return () => {
      cancelled = true;
    };
  }, [sector, fallback, savedOpDrivers]);

  const preview = useMemo(() => {
    const n = (k: string, d = 0) => {
      const parsed = Number(driverValues[k]);
      return Number.isFinite(parsed) ? parsed : d;
    };
    const tier = template.sector_tier;
    if (tier === "primary") {
      const grossQty = Math.max(0, n("units")) * Math.max(0, n("yield_per_unit")) * Math.max(1, n("cycles_per_year", 1));
      const sellQty = grossQty * (1 - Math.min(90, Math.max(0, n("loss_rate_pct"))) / 100);
      return {
        revenue: Math.round(sellQty * Math.max(0, n("unit_price_aoa"))),
        opex: Math.round(grossQty * Math.max(0, n("unit_cost_aoa")) + Math.max(0, n("fixed_opex_annual"))),
      };
    }
    if (tier === "secondary") {
      const prodQty = Math.max(0, n("capacity_units")) * (Math.min(100, Math.max(0, n("utilization_pct"))) / 100);
      return {
        revenue: Math.round(prodQty * Math.max(0, n("unit_price_aoa"))),
        opex: Math.round(
          prodQty * Math.max(0, n("bom_unit_cost_aoa")) * (1 + Math.min(50, Math.max(0, n("waste_rate_pct"))) / 100) +
            Math.max(0, n("fixed_opex_annual")),
        ),
      };
    }
    const grossRev =
      Math.max(0, n("volume_units")) * Math.max(0, n("occupancy_or_freq")) * Math.max(0, n("avg_ticket_aoa"));
    return {
      revenue: Math.round(grossRev * (1 - Math.min(20, Math.max(0, n("withholding_tax_pct"))) / 100)),
      opex: Math.round(
        grossRev * (Math.min(95, Math.max(0, n("direct_cost_pct"))) / 100) + Math.max(0, n("fixed_opex_annual")),
      ),
    };
  }, [driverValues, template.sector_tier]);

  function handleSubmit() {
    const operational_drivers: Record<string, number> = {};
    for (const f of template.operational_fields) {
      const raw = Number(driverValues[f.key]);
      operational_drivers[f.key] = Number.isFinite(raw) ? raw : f.default;
    }

    const parseNumOr = (v: string, fb: number) => {
      const parsed = Number(v);
      return Number.isFinite(parsed) ? parsed : fb;
    };
    const parseIntOr = (v: string, fb: number) => {
      const parsed = parseInt(v, 10);
      return Number.isFinite(parsed) ? parsed : fb;
    };

    void onApply({
      amortization_system: amortizationSystem,
      loan_term_years: Math.max(1, parseIntOr(loanTermYears, 5)),
      grace_period_years: Math.max(0, parseIntOr(gracePeriodYears, 0)),
      nfm_stock_days: Math.max(0, parseIntOr(nfmStockDays, 30)),
      nfm_receivable_days: Math.max(0, parseIntOr(nfmReceivableDays, 15)),
      nfm_payable_days: Math.max(0, parseIntOr(nfmPayableDays, 30)),
      treasury_reserve_months: Math.max(0, parseNumOr(treasuryMonths, 1.5)),
      revenue_growth_rate: parseNumOr(revenueGrowthRate, 10),
      inflation_rate: parseNumOr(inflationRate, 10),
      construction_years: Math.max(0, Math.min(5, parseIntOr(constructionYears, 0))),
      sustaining_capex_pct: Math.max(0, Math.min(25, parseNumOr(sustainingCapexPct, 0))),
      is_public_ppp: isPublicPpp,
      vgf_grant_pct: Math.max(0, Math.min(100, parseNumOr(vgfGrantPct, 0))),
      availability_payment_annual: Math.max(0, parseNumOr(availabilityPayAnnual, 0)),
      economic_benefit_multiplier: Math.max(1, Math.min(5, parseNumOr(economicMult, 1.35))),
      use_legal_depreciation_table: useLegalDepreciationTable,
      operational_drivers,
    });
  }

  const tierLabel = isEn ? template.label_en : template.label_pt;
  const formulaLabel = isEn ? template.revenue_formula_en : template.revenue_formula_pt;

  return (
    <div className="mt-3 border-t border-zinc-100 pt-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          className="inline-flex items-center gap-2 text-xs font-semibold text-zinc-700 hover:text-emerald-700 transition-colors"
        >
          <SlidersHorizontal className="h-3.5 w-3.5 text-emerald-600" />
          <span>
            {isEn
              ? "Dynamic Sector Operational Template, Debt & Working Capital (V2.0)"
              : "Template Operacional Sectorial Dinâmico, Dívida & NFM (V2.0)"}
          </span>
          {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
        <div className="flex flex-wrap items-center gap-1.5">
          {savedOpDrivers ? (
            <Badge variant="success">{isEn ? "Drivers active" : "Drivers activos"}</Badge>
          ) : null}
          <Badge variant="info">{tierLabel}</Badge>
        </div>
      </div>

      {open ? (
        <div className="mt-3 space-y-3 rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3">
          <div>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {isEn
                  ? `1. Operational Drivers (${template.template_id})`
                  : `1. Drivers Operacionais (${template.template_id})`}
              </p>
              {formulaLabel ? (
                <span className="text-[11px] text-zinc-500">{formulaLabel}</span>
              ) : null}
            </div>

            <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
              {template.operational_fields.map((f) => {
                const rawLbl = isEn ? f.label_en : f.label_pt;
                const unitTxt = f.field_type === "currency" ? f.unit.replace("AOA", currency) : f.unit;
                const label = unitTxt && !rawLbl.includes(unitTxt) ? `${rawLbl} (${unitTxt})` : rawLbl;
                return (
                  <Input
                    key={f.key}
                    label={label}
                    type="number"
                    min={f.min_value}
                    max={f.max_value ?? undefined}
                    step={f.key === "cycles_per_year" || f.key === "withholding_tax_pct" ? "0.5" : "any"}
                    value={driverValues[f.key] ?? ""}
                    onChange={(e) =>
                      setDriverValues((prev) => ({
                        ...prev,
                        [f.key]: e.target.value,
                      }))
                    }
                  />
                );
              })}
            </div>

            <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-md border border-emerald-200/70 bg-emerald-50/60 px-3 py-2 text-xs text-emerald-950">
              <div className="flex flex-wrap items-center gap-4">
                <span>
                  {isEn ? "Est. Year 1 Revenue:" : "Receita Ano 1 Estimada:"}{" "}
                  <strong>
                    {preview.revenue.toLocaleString("pt-PT")} {currency}
                  </strong>
                </span>
                <span>
                  {isEn ? "Est. Annual OPEX:" : "OPEX Anual Estimado:"}{" "}
                  <strong>
                    {preview.opex.toLocaleString("pt-PT")} {currency}
                  </strong>
                </span>
              </div>
              {template.regulatory_frameworks.length > 0 ? (
                <span className="inline-flex items-center gap-1 text-[11px] text-emerald-800">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  {template.regulatory_frameworks.slice(0, 3).join(" · ")}
                </span>
              ) : null}
            </div>
          </div>

          <div className="border-t border-zinc-200/70 pt-2.5">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              {isEn
                ? "2. Debt Amortization & Working Capital (NFM₀)"
                : "2. Amortização Bancária & Fundo de Maneio (NFM₀)"}
            </p>
            <div className="grid gap-2.5 sm:grid-cols-4 lg:grid-cols-7">
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{isEn ? "System" : "Sistema"}</span>
                <select
                  value={amortizationSystem}
                  onChange={(e) => setAmortizationSystem(e.target.value as "price" | "sac")}
                  className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2.5 text-xs text-zinc-900 focus:border-emerald-600 focus:outline-none"
                >
                  <option value="price">Price (Prestações Fixas)</option>
                  <option value="sac">SAC (Amortização Const.)</option>
                </select>
              </label>
              <Input
                label={isEn ? "Loan term (yrs)" : "Prazo dívida (anos)"}
                type="number"
                min={1}
                max={20}
                value={loanTermYears}
                onChange={(e) => setLoanTermYears(e.target.value)}
              />
              <Input
                label={isEn ? "Grace (yrs)" : "Carência (anos)"}
                type="number"
                min={0}
                max={5}
                value={gracePeriodYears}
                onChange={(e) => setGracePeriodYears(e.target.value)}
              />
              <Input
                label={isEn ? "Stock (days)" : "Stocks (dias)"}
                type="number"
                min={0}
                value={nfmStockDays}
                onChange={(e) => setNfmStockDays(e.target.value)}
              />
              <Input
                label={isEn ? "Receivables PMR (d)" : "Clientes PMR (dias)"}
                type="number"
                min={0}
                value={nfmReceivableDays}
                onChange={(e) => setNfmReceivableDays(e.target.value)}
              />
              <Input
                label={isEn ? "Payables PMP (d)" : "Fornec. PMP (dias)"}
                type="number"
                min={0}
                value={nfmPayableDays}
                onChange={(e) => setNfmPayableDays(e.target.value)}
              />
              <Input
                label={isEn ? "Cash reserve (mos)" : "Reserva tesour. (meses)"}
                type="number"
                min={0}
                step="0.5"
                value={treasuryMonths}
                onChange={(e) => setTreasuryMonths(e.target.value)}
              />
            </div>
            <label className="mt-2.5 flex items-center gap-2 text-xs font-medium text-teal-900 cursor-pointer">
              <input
                type="checkbox"
                checked={useLegalDepreciationTable}
                onChange={(e) => setUseLegalDepreciationTable(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-teal-500 text-teal-700"
              />
              {isEn
                ? `Apply Statutory Depreciation & Amortization Table (${isAo ? "DP 207/15 Angola" : `${country || "SADC"} / IAS 16`} Rates by Asset Class)`
                : `Aplicar Tabela Legal de Reintegrações & Amortizações (${isAo ? "Decreto Presidencial n.º 207/15" : `${country || "SADC"} / IAS 16`} por Classe de Activo)`}
            </label>
          </div>

          <div className="border-t border-zinc-200/70 pt-2.5">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {isEn
                  ? `3. ${isAo ? "Angola / " : ""}SADC Macro Assumptions & Sector KPIs`
                  : `3. Premissas ${isAo ? "Angola / " : ""}SADC & KPIs Específicos do Sector`}
              </p>
              <div className="flex flex-wrap items-center gap-1.5">
                {ANGOLA_SADC_PRESETS.map((preset) => {
                  const active = revenueGrowthRate === preset.rev && inflationRate === preset.inf;
                  return (
                    <button
                      key={preset.key}
                      type="button"
                      onClick={() => {
                        setRevenueGrowthRate(preset.rev);
                        setInflationRate(preset.inf);
                      }}
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                        active
                          ? "border-teal-700 bg-teal-50 text-teal-800"
                          : "border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50"
                      }`}
                    >
                      {preset.label} ({preset.rev}% / {preset.inf}%)
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              <Input
                label={isEn ? "Revenue growth (%)" : "Crescimento Receita (%)"}
                type="number"
                step="0.5"
                value={revenueGrowthRate}
                onChange={(e) => setRevenueGrowthRate(e.target.value)}
              />
              <Input
                label={isEn ? "Annual inflation (%)" : "Inflação Anual (%)"}
                type="number"
                step="0.5"
                value={inflationRate}
                onChange={(e) => setInflationRate(e.target.value)}
              />
            </div>

            <div className="mt-3 rounded-lg border border-indigo-200/80 bg-indigo-50/50 p-3">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-indigo-900">
                  {isEn
                    ? "4. Multi-Year Construction, PPP & Economic CBA (Governments & Infrastructure)"
                    : "4. Construção Plurianual, PPP & Análise Custo-Benefício (Governos & Infraestrutura)"}
                </p>
                <label className="flex items-center gap-2 text-xs font-medium text-indigo-950 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isPublicPpp}
                    onChange={(e) => setIsPublicPpp(e.target.checked)}
                    className="h-3.5 w-3.5 rounded border-indigo-400 text-indigo-700"
                  />
                  {isEn ? "Enable Public / PPP CBA (ENPV / EIRR / VfM)" : "Activar Modo Público / PPP (ENPV / EIRR / VfM)"}
                </label>
              </div>
              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
                <Input
                  label={isEn ? "Construction phase (yrs, 0–5)" : "Anos de Construção (0–5)"}
                  type="number"
                  min={0}
                  max={5}
                  value={constructionYears}
                  onChange={(e) => setConstructionYears(e.target.value)}
                />
                <Input
                  label={isEn ? "Sustaining CAPEX (%/yr)" : "CAPEX Manutenção (%/ano)"}
                  type="number"
                  step="0.5"
                  min={0}
                  max={25}
                  value={sustainingCapexPct}
                  onChange={(e) => setSustainingCapexPct(e.target.value)}
                />
                <Input
                  label={isEn ? "VGF Public Grant (%)" : "Subvenção VGF Estado (%)"}
                  type="number"
                  step="1"
                  min={0}
                  max={100}
                  value={vgfGrantPct}
                  onChange={(e) => setVgfGrantPct(e.target.value)}
                />
                <Input
                  label={isEn ? `Availability Fee (${currency}/yr)` : `Disponibilidade PPP (${currency}/ano)`}
                  type="number"
                  min={0}
                  value={availabilityPayAnnual}
                  onChange={(e) => setAvailabilityPayAnnual(e.target.value)}
                />
                <Input
                  label={isEn ? "CBA Social Multiplier (x)" : "Multiplicador Social CBA (x)"}
                  type="number"
                  step="0.05"
                  min={1}
                  max={5}
                  value={economicMult}
                  onChange={(e) => setEconomicMult(e.target.value)}
                />
              </div>
            </div>
            {sectorKpis.length > 0 ? (
              <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {sectorKpis.map((kpi) => (
                  <div
                    key={kpi.key}
                    className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs"
                  >
                    <p className="font-semibold text-zinc-800">
                      {isEn ? kpi.label_en : kpi.label_pt}
                    </p>
                    <p className="mt-0.5 text-sm font-bold text-teal-800 tabular-nums">
                      {kpi.value} <span className="text-[11px] font-normal text-zinc-500">{kpi.unit}</span>
                    </p>
                    <p className="text-[10px] text-zinc-400">{kpi.formula}</p>
                  </div>
                ))}
              </div>
            ) : null}
          </div>

          <div className="flex justify-end pt-1">
            <Button size="sm" onClick={handleSubmit} loading={calculating}>
              <Play className="h-3.5 w-3.5" />{" "}
              {isEn ? "Recalculate with Sector Drivers" : "Recalcular com Drivers Sectoriais"}
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
