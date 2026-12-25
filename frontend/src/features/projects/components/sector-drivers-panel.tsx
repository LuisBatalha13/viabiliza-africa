"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Layers, Play, Plus, ShieldCheck, SlidersHorizontal, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { projectsApi } from "@/lib/api/projects-api";
import type { SectorKpiItem } from "@/lib/types/project";
import type { OperationalTemplateSpec, RevenueStreamInput, SectorFieldSpec } from "@/lib/types/sector-profile";
import { Year1SeasonalityEditor } from "@/features/projects/components/year1-seasonality-editor";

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

type SectorTier = "primary" | "secondary" | "tertiary" | "quaternary";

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
  technology: "quaternary",
};

const ANGOLA_SADC_PRESETS = [
  { key: "conservative", pt: "Conservador", en: "Conservative", fr: "Prudent", rev: "5", inf: "12" },
  { key: "base", pt: "Base", en: "Base", fr: "Base", rev: "10", inf: "10" },
  { key: "optimistic", pt: "Optimista", en: "Optimistic", fr: "Optimiste", rev: "15", inf: "8" },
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
  const { intlLocale } = useI18n();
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
  const [revenueStreams, setRevenueStreams] = useState<RevenueStreamInput[]>(() =>
    Array.isArray(initialAssumptions?.revenue_streams)
      ? (initialAssumptions.revenue_streams as RevenueStreamInput[])
      : [],
  );
  const [operationalNotes, setOperationalNotes] = useState<string>(() =>
    Array.isArray(initialAssumptions?.operational_notes)
      ? (initialAssumptions.operational_notes as string[]).join("\n")
      : "",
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
  const [balloonPct, setBalloonPct] = useState(() =>
    String(initialAssumptions?.balloon_pct ?? 0),
  );
  const [moratoriumType, setMoratoriumType] = useState<"interest_only" | "full_moratorium">(() =>
    String(initialAssumptions?.moratorium_type || "interest_only").toLowerCase() === "full_moratorium"
      ? "full_moratorium"
      : "interest_only",
  );
  const [stepUpPct, setStepUpPct] = useState(() =>
    String(initialAssumptions?.step_up_pct ?? 0),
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
  const [taxCarryforwardYears, setTaxCarryforwardYears] = useState(() =>
    String(initialAssumptions?.tax_loss_carryforward_years ?? 5),
  );
  const [year1RampMonths, setYear1RampMonths] = useState(() =>
    String(initialAssumptions?.year1_ramp_months ?? 0),
  );
  const [useSeasonality, setUseSeasonality] = useState<boolean>(() => {
    const raw = initialAssumptions?.year1_seasonality_weights;
    return Array.isArray(raw) && raw.length === 12;
  });
  const [seasonalityWeights, setSeasonalityWeights] = useState<string[]>(() => {
    const raw = initialAssumptions?.year1_seasonality_weights;
    return Array.isArray(raw) && raw.length === 12
      ? raw.map((x) => String(x))
      : Array.from({ length: 12 }, () => "1");
  });
  const [sectorKpis, setSectorKpis] = useState<SectorKpiItem[]>([]);

  useEffect(() => {
    setAmortizationSystem(
      String(initialAssumptions?.amortization_system || "price").toLowerCase() === "sac" ? "sac" : "price",
    );
    setLoanTermYears(String(initialAssumptions?.loan_term_years ?? 5));
    setGracePeriodYears(String(initialAssumptions?.grace_period_years ?? 0));
    setBalloonPct(String(initialAssumptions?.balloon_pct ?? 0));
    setMoratoriumType(
      String(initialAssumptions?.moratorium_type || "interest_only").toLowerCase() === "full_moratorium"
        ? "full_moratorium"
        : "interest_only",
    );
    setStepUpPct(String(initialAssumptions?.step_up_pct ?? 0));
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
    setTaxCarryforwardYears(String(initialAssumptions?.tax_loss_carryforward_years ?? 5));
    setYear1RampMonths(String(initialAssumptions?.year1_ramp_months ?? 0));
    const rawSeas = initialAssumptions?.year1_seasonality_weights;
    const hasSeas = Array.isArray(rawSeas) && rawSeas.length === 12;
    setUseSeasonality(hasSeas);
    setSeasonalityWeights(
      hasSeas ? rawSeas.map((x) => String(x)) : Array.from({ length: 12 }, () => "1"),
    );
    setRevenueStreams(
      Array.isArray(initialAssumptions?.revenue_streams)
        ? (initialAssumptions.revenue_streams as RevenueStreamInput[])
        : [],
    );
    setOperationalNotes(
      Array.isArray(initialAssumptions?.operational_notes)
        ? (initialAssumptions.operational_notes as string[]).join("\n")
        : "",
    );
  }, [projectId, sector, initialAssumptions]);

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    void projectsApi
      .getSectorProfile(projectId, tri(locale, "pt", "en", "fr"))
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
  }, [projectId, locale, initialAssumptions]);

  useEffect(() => {
    let cancelled = false;
    setTemplate(fallback);
    setDriverValues(initDriverState(fallback.operational_fields, savedOpDrivers));

    void projectsApi
      .getSectorTemplate(sector, { currency, lang: tri(locale, "pt", "en", "fr"), country })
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
  }, [sector, fallback, savedOpDrivers, currency, locale, country]);

  const preview = useMemo(() => {
    const n = (k: string, d = 0) => {
      const parsed = Number(driverValues[k]);
      return Number.isFinite(parsed) ? parsed : d;
    };
    const allowedStreamRev = revenueStreams.reduce((acc, st) => {
      if (!st.enabled || st.regulatory_status === "excluded_by_regulation") return acc;
      return acc + Math.max(0, Number(st.annual_amount) || 0);
    }, 0);
    const hasStreamRev = revenueStreams.length > 0 && allowedStreamRev > 0;

    const tier = template.sector_tier;
    if (tier === "primary") {
      const grossQty = Math.max(0, n("units")) * Math.max(0, n("yield_per_unit")) * Math.max(1, n("cycles_per_year", 1));
      const sellQty = grossQty * (1 - Math.min(90, Math.max(0, n("loss_rate_pct"))) / 100);
      return {
        revenue: hasStreamRev ? Math.round(allowedStreamRev) : Math.round(sellQty * Math.max(0, n("unit_price_aoa"))),
        opex: Math.round(grossQty * Math.max(0, n("unit_cost_aoa")) + Math.max(0, n("fixed_opex_annual"))),
      };
    }
    if (tier === "secondary") {
      const prodQty = Math.max(0, n("capacity_units")) * (Math.min(100, Math.max(0, n("utilization_pct"))) / 100);
      return {
        revenue: hasStreamRev ? Math.round(allowedStreamRev) : Math.round(prodQty * Math.max(0, n("unit_price_aoa"))),
        opex: Math.round(
          prodQty * Math.max(0, n("bom_unit_cost_aoa")) * (1 + Math.min(50, Math.max(0, n("waste_rate_pct"))) / 100) +
            Math.max(0, n("fixed_opex_annual")),
        ),
      };
    }
    const grossRev =
      Math.max(0, n("volume_units")) * Math.max(0, n("occupancy_or_freq")) * Math.max(0, n("avg_ticket_aoa"));
    return {
      revenue: hasStreamRev
        ? Math.round(allowedStreamRev)
        : Math.round(grossRev * (1 - Math.min(20, Math.max(0, n("withholding_tax_pct"))) / 100)),
      opex: Math.round(
        grossRev * (Math.min(95, Math.max(0, n("direct_cost_pct"))) / 100) + Math.max(0, n("fixed_opex_annual")),
      ),
    };
  }, [driverValues, template.sector_tier, revenueStreams]);

  const taxonomy = template.operational_taxonomy;
  const regulatoryAlerts = useMemo(() => {
    const rules = taxonomy?.regulatory_rules ?? [];
    const alerts: Array<{ streamName: string; rule: string }> = [];
    for (const st of revenueStreams) {
      if (!st.enabled || st.regulatory_status === "excluded_by_regulation" || (Number(st.annual_amount) || 0) <= 0) {
        continue;
      }
      const txt = `${st.name} ${st.regulatory_note || ""}`;
      for (const r of rules) {
        if (r.forbidden_pattern) {
          try {
            if (new RegExp(r.forbidden_pattern, "i").test(txt)) {
              alerts.push({ streamName: st.name, rule: r.rule });
            }
          } catch {
            /* ignore invalid regex */
          }
        }
      }
    }
    return alerts;
  }, [revenueStreams, taxonomy]);

  function loadRecommendedStreams() {
    const templates = taxonomy?.revenue_stream_templates ?? [];
    if (!templates.length) return;
    const baseRev = Math.max(1000000, preview.revenue || 12000000);
    const perStream = Math.round(baseRev / templates.length);
    setRevenueStreams(
      templates.map((tpl) => ({
        name: tri(locale, tpl.name_pt, tpl.name_en, tpl.name_en),
        category: tpl.category,
        billing_model: tpl.billing_model,
        annual_amount: perStream,
        enabled: true,
        regulatory_status: "allowed",
      })),
    );
    if (!operationalNotes.trim() && taxonomy?.regulatory_rules?.length) {
      setOperationalNotes(taxonomy.regulatory_rules.map((r) => r.rule).join("\n"));
    }
  }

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

    const parsedNotes = operationalNotes
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

    void onApply({
      amortization_system: amortizationSystem,
      loan_term_years: Math.max(1, parseIntOr(loanTermYears, 5)),
      grace_period_years: Math.max(0, parseIntOr(gracePeriodYears, 0)),
      balloon_pct: Math.max(0, Math.min(80, parseNumOr(balloonPct, 0))),
      moratorium_type: moratoriumType,
      step_up_pct: Math.max(0, Math.min(25, parseNumOr(stepUpPct, 0))),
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
      tax_loss_carryforward_years: Math.max(0, Math.min(20, parseIntOr(taxCarryforwardYears, 5))),
      year1_ramp_months: Math.max(0, Math.min(12, parseIntOr(year1RampMonths, 0))),
      year1_seasonality_weights: useSeasonality
        ? (() => {
            const parsed = seasonalityWeights.map((w) => Math.max(0, parseNumOr(w, 0)));
            return parsed.length === 12 && parsed.reduce((a, b) => a + b, 0) > 0 ? parsed : null;
          })()
        : null,
      operational_drivers,
      revenue_streams: revenueStreams,
      operational_notes: parsedNotes,
    });
  }

  const tierLabel = tri(locale, template.label_pt, template.label_en, template.label_en);
  const formulaLabel = tri(locale, template.revenue_formula_pt ?? "", template.revenue_formula_en ?? "", template.revenue_formula_en ?? "");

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
            {tri(
              locale,
              "Template Operacional Sectorial Dinâmico, Dívida & NFM (V2.0)",
              "Dynamic Sector Operational Template, Debt & Working Capital (V2.0)",
              "Modèle Opérationnel Sectoriel Dynamique, Dette & BFR (V2.0)",
            )}
          </span>
          {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
        <div className="flex flex-wrap items-center gap-1.5">
          {savedOpDrivers ? (
            <Badge variant="success">{tri(locale, "Drivers activos", "Drivers active", "Facteurs actifs")}</Badge>
          ) : null}
          <Badge variant="info">{tierLabel}</Badge>
        </div>
      </div>

      {open ? (
        <div className="mt-3 space-y-3 rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3">
          <div>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {tri(
                  locale,
                  `1. Drivers Operacionais (${template.template_id})`,
                  `1. Operational Drivers (${template.template_id})`,
                  `1. Facteurs Opérationnels (${template.template_id})`,
                )}
              </p>
              {formulaLabel ? (
                <span className="text-[11px] text-zinc-500">{formulaLabel}</span>
              ) : null}
            </div>

            <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
              {template.operational_fields.map((f) => {
                const rawLbl = tri(locale, f.label_pt, f.label_en, f.label_en);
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
                  {tri(locale, "Receita Ano 1 Estimada:", "Est. Year 1 Revenue:", "Revenu Estimé An 1 :")}{" "}
                  <strong>
                    {preview.revenue.toLocaleString(intlLocale)} {currency}
                  </strong>
                </span>
                <span>
                  {tri(locale, "OPEX Anual Estimado:", "Est. Annual OPEX:", "OPEX Annuel Estimé :")}{" "}
                  <strong>
                    {preview.opex.toLocaleString(intlLocale)} {currency}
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

            <div className="mt-3 rounded-lg border border-zinc-200 bg-white p-3 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-zinc-700">
                    <Layers className="h-3.5 w-3.5 text-teal-700" />
                    {tri(
                      locale,
                      "1B. Fontes de Receita Estruturadas & Enquadramento Normativo",
                      "1B. Structured Revenue Streams & Regulatory Exclusions",
                      "1B. Sources de Revenus Structurées & Exclusions Réglementaires",
                    )}
                  </p>
                  {taxonomy?.macro_tier_label ? (
                    <p className="text-[11px] text-zinc-500">{taxonomy.macro_tier_label}</p>
                  ) : null}
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {taxonomy?.revenue_stream_templates?.length ? (
                    <Button type="button" size="sm" variant="outline" onClick={loadRecommendedStreams}>
                      {tri(locale, "Carregar fontes do sector", "Load sector streams", "Charger les sources du secteur")}
                    </Button>
                  ) : null}
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={() =>
                      setRevenueStreams((prev) => [
                        ...prev,
                        {
                          name: "",
                          category: tri(locale, "Operacional", "Operating", "Opérationnel"),
                          billing_model: tri(locale, "Fee / Tarifa anual", "Annual fee", "Tarif annuel"),
                          annual_amount: 0,
                          enabled: true,
                          regulatory_status: "allowed",
                        },
                      ])
                    }
                  >
                    <Plus className="h-3.5 w-3.5" /> {tri(locale, "Adicionar fonte", "Add stream", "Ajouter une source")}
                  </Button>
                </div>
              </div>

              {taxonomy?.regulatory_rules?.map((rule) => (
                <div
                  key={rule.code}
                  className="rounded-md border border-amber-200 bg-amber-50/70 px-2.5 py-2 text-[11px] text-amber-950"
                >
                  <p className="font-semibold">{rule.title}</p>
                  <p className="mt-0.5 text-amber-900">{rule.rule}</p>
                </div>
              ))}

              {regulatoryAlerts.map((al, i) => (
                <div
                  key={`${al.streamName}-${i}`}
                  className="flex items-start gap-2 rounded-md border border-rose-200 bg-rose-50 px-2.5 py-2 text-[11px] text-rose-900"
                >
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-700" />
                  <span>
                    <strong>{al.streamName}:</strong> {al.rule}
                  </span>
                </div>
              ))}

              {revenueStreams.length > 0 ? (
                <div className="space-y-1.5">
                  {revenueStreams.map((st, idx) => (
                    <div
                      key={idx}
                      className="grid gap-1.5 rounded-md border border-zinc-200/80 bg-zinc-50/60 p-2 sm:grid-cols-12 items-center"
                    >
                      <div className="sm:col-span-3">
                        <input
                          type="text"
                          value={st.name}
                          placeholder={tri(locale, "Nome da fonte de receita", "Revenue stream name", "Nom de la source de revenu")}
                          onChange={(e) =>
                            setRevenueStreams((prev) =>
                              prev.map((row, i) => (i === idx ? { ...row, name: e.target.value } : row)),
                            )
                          }
                          className="h-8 w-full rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-900"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <input
                          type="text"
                          value={st.billing_model}
                          placeholder={tri(locale, "Modelo de cobrança", "Billing model", "Modèle de facturation")}
                          onChange={(e) =>
                            setRevenueStreams((prev) =>
                              prev.map((row, i) => (i === idx ? { ...row, billing_model: e.target.value } : row)),
                            )
                          }
                          className="h-8 w-full rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-700"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <input
                          type="number"
                          min={0}
                          value={st.annual_amount}
                          disabled={st.regulatory_status === "excluded_by_regulation" || !st.enabled}
                          onChange={(e) =>
                            setRevenueStreams((prev) =>
                              prev.map((row, i) =>
                                i === idx ? { ...row, annual_amount: Math.max(0, Number(e.target.value) || 0) } : row,
                              ),
                            )
                          }
                          className="h-8 w-full rounded border border-zinc-300 bg-white px-2 text-xs text-right tabular-nums text-zinc-900 disabled:bg-zinc-100"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <input
                          type="number"
                          step="0.5"
                          min={-20}
                          max={200}
                          value={st.growth_rate_pct ?? ""}
                          placeholder={`CAGR (${revenueGrowthRate}%)`}
                          disabled={st.regulatory_status === "excluded_by_regulation" || !st.enabled}
                          onChange={(e) => {
                            const raw = e.target.value;
                            setRevenueStreams((prev) =>
                              prev.map((row, i) =>
                                i === idx
                                  ? { ...row, growth_rate_pct: raw === "" ? undefined : Number(raw) }
                                  : row,
                              ),
                            );
                          }}
                          title={tri(locale, "Crescimento anual % desta fonte", "Individual stream annual growth %", "Croissance annuelle % de cette source")}
                          className="h-8 w-full rounded border border-zinc-300 bg-white px-2 text-xs text-right tabular-nums text-zinc-900 disabled:bg-zinc-100"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <select
                          value={st.regulatory_status}
                          onChange={(e) => {
                            const status = e.target.value as "allowed" | "excluded_by_regulation";
                            setRevenueStreams((prev) =>
                              prev.map((row, i) =>
                                i === idx
                                  ? {
                                      ...row,
                                      regulatory_status: status,
                                      enabled: status === "allowed",
                                      annual_amount: status === "excluded_by_regulation" ? 0 : row.annual_amount,
                                    }
                                  : row,
                              ),
                            );
                          }}
                          className="h-8 w-full rounded border border-zinc-300 bg-white px-1.5 text-[11px] text-zinc-800"
                        >
                          <option value="allowed">{tri(locale, "Permitida", "Allowed", "Autorisée")}</option>
                          <option value="excluded_by_regulation">{tri(locale, "Vedada (Norma)", "Excluded (Rule)", "Exclue (Règle)")}</option>
                        </select>
                      </div>
                      <div className="sm:col-span-1 flex justify-end">
                        <button
                          type="button"
                          onClick={() => setRevenueStreams((prev) => prev.filter((_, i) => i !== idx))}
                          className="rounded p-1 text-zinc-400 hover:bg-rose-50 hover:text-rose-700"
                          title={tri(locale, "Remover", "Remove", "Supprimer")}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-zinc-500">
                  {tri(
                    locale,
                    "Opcional: carregue ou adicione múltiplas fontes de receita (somadas automaticamente na Receita Ano 1 e detalhadas no PDF, Excel e Word).",
                    "Optional: load or add multiple revenue streams (summed automatically into Year-1 Revenue and detailed in PDF/Excel/Word).",
                    "Optionnel : chargez ou ajoutez plusieurs sources de revenus (sommées automatiquement dans le Revenu An 1 et détaillées dans PDF/Excel/Word).",
                  )}
                </p>
              )}

              {taxonomy?.opex_group_templates?.length ? (
                <div className="border-t border-zinc-100 pt-2">
                  <p className="mb-1 text-[11px] font-semibold text-zinc-600">
                    {tri(
                      locale,
                      "Blocos de OPEX Recomendados para este Sector (use em Ingestão de Custos):",
                      "Recommended OPEX Functional Groups (for Cost Ingestion):",
                      "Groupes OPEX Recommandés pour ce Secteur (pour l'Ingestion des Coûts) :",
                    )}
                  </p>
                  <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-4">
                    {taxonomy.opex_group_templates.map((grp) => (
                      <div key={grp.key} className="rounded border border-zinc-200/80 bg-zinc-50/70 px-2 py-1.5 text-[11px]">
                        <p className="font-semibold text-zinc-800">{grp.label}</p>
                        <p className="mt-0.5 text-[10px] text-zinc-500">
                          {grp.sub_items.map((s) => s.label).join(" · ")}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}

              <div>
                <label className="block text-[11px] font-medium text-zinc-600 mb-1">
                  {tri(
                    locale,
                    "Notas Operacionais & Normativas (exibidas no Relatório)",
                    "Operational / Regulatory Notes (shown in Report)",
                    "Notes Opérationnelles & Réglementaires (affichées dans le Rapport)",
                  )}
                </label>
                <textarea
                  rows={2}
                  value={operationalNotes}
                  onChange={(e) => setOperationalNotes(e.target.value)}
                  placeholder={tri(
                    locale,
                    "Ex.: Não deverá ser prevista receita de comissão pela gestão ou manutenção de contas de moeda electrónica (Aviso BNA n.º 4/25)...",
                    "E.g. E-money account maintenance fees excluded per BNA Directive 4/25...",
                    "Ex. : Les frais de tenue de compte de monnaie électronique sont exclus conformément à la directive...",
                  )}
                  className="w-full rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-800 focus:border-emerald-600 focus:outline-none"
                />
              </div>
            </div>
          </div>

          <div className="border-t border-zinc-200/70 pt-2.5">
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              {tri(
                locale,
                "2. Amortização Bancária & Fundo de Maneio (NFM₀)",
                "2. Debt Amortization & Working Capital (NFM₀)",
                "2. Amortissement Bancaire & Besoin en Fonds de Roulement (BFR₀)",
              )}
            </p>
            <div className="grid gap-2.5 sm:grid-cols-4 lg:grid-cols-7">
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{tri(locale, "Sistema", "System", "Système")}</span>
                <select
                  value={amortizationSystem}
                  onChange={(e) => setAmortizationSystem(e.target.value as "price" | "sac")}
                  className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2.5 text-xs text-zinc-900 focus:border-emerald-600 focus:outline-none"
                >
                  <option value="price">{tri(locale, "Price (Prestações Fixas)", "Price (Fixed Installments)", "Annuités Constantes (Price)")}</option>
                  <option value="sac">{tri(locale, "SAC (Amortização Const.)", "SAC (Constant Amort.)", "Amortissement Constant (SAC)")}</option>
                </select>
              </label>
              <Input
                label={tri(locale, "Prazo dívida (anos)", "Loan term (yrs)", "Durée du prêt (ans)")}
                type="number"
                min={1}
                max={20}
                value={loanTermYears}
                onChange={(e) => setLoanTermYears(e.target.value)}
              />
              <Input
                label={tri(locale, "Carência (anos)", "Grace (yrs)", "Différé (ans)")}
                type="number"
                min={0}
                max={5}
                value={gracePeriodYears}
                onChange={(e) => setGracePeriodYears(e.target.value)}
              />
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{tri(locale, "Tipo Carência", "Moratorium", "Type Différé")}</span>
                <select
                  value={moratoriumType}
                  onChange={(e) => setMoratoriumType(e.target.value as "interest_only" | "full_moratorium")}
                  className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2.5 text-xs text-zinc-900 focus:border-emerald-600 focus:outline-none"
                >
                  <option value="interest_only">{tri(locale, "Só Juros", "Interest-Only", "Intérêts seuls")}</option>
                  <option value="full_moratorium">{tri(locale, "Total (Capitaliza)", "Full (Capitalized)", "Total (Capitalisé)")}</option>
                </select>
              </label>
              <Input
                label={tri(locale, "Balloon (%)", "Balloon (%)", "Ballon (%)")}
                type="number"
                min={0}
                max={80}
                step="5"
                value={balloonPct}
                onChange={(e) => setBalloonPct(e.target.value)}
              />
              <Input
                label={tri(locale, "Step-up SAC (%)", "SAC Step-up (%)", "Progression SAC (%)")}
                type="number"
                min={0}
                max={25}
                step="1"
                value={stepUpPct}
                onChange={(e) => setStepUpPct(e.target.value)}
              />
              <Input
                label={tri(locale, "Stocks (dias)", "Stock (days)", "Stocks (jours)")}
                type="number"
                min={0}
                value={nfmStockDays}
                onChange={(e) => setNfmStockDays(e.target.value)}
              />
              <Input
                label={tri(locale, "Clientes PMR (dias)", "Receivables PMR (d)", "Créances Clients (j)")}
                type="number"
                min={0}
                value={nfmReceivableDays}
                onChange={(e) => setNfmReceivableDays(e.target.value)}
              />
              <Input
                label={tri(locale, "Fornec. PMP (dias)", "Payables PMP (d)", "Dettes Fournisseurs (j)")}
                type="number"
                min={0}
                value={nfmPayableDays}
                onChange={(e) => setNfmPayableDays(e.target.value)}
              />
              <Input
                label={tri(locale, "Reserva tesour. (meses)", "Cash reserve (mos)", "Réserve trésorerie (mois)")}
                type="number"
                min={0}
                step="0.5"
                value={treasuryMonths}
                onChange={(e) => setTreasuryMonths(e.target.value)}
              />
              <Input
                label={tri(locale, "Rampa Ano 1 (meses)", "Yr-1 ramp (mos)", "Montée en charge An 1 (mois)")}
                type="number"
                min={0}
                max={12}
                value={year1RampMonths}
                onChange={(e) => setYear1RampMonths(e.target.value)}
              />
              <Input
                label={tri(locale, "Reporte Prejuízo (anos)", "NOL carryfwd (yrs)", "Report déficitaire (ans)")}
                type="number"
                min={0}
                max={20}
                value={taxCarryforwardYears}
                onChange={(e) => setTaxCarryforwardYears(e.target.value)}
              />
            </div>
            <Year1SeasonalityEditor
              locale={locale}
              enabled={useSeasonality}
              weights={seasonalityWeights}
              onToggle={setUseSeasonality}
              onChangeWeights={setSeasonalityWeights}
            />
            <label className="mt-2.5 flex items-center gap-2 text-xs font-medium text-teal-900 cursor-pointer">
              <input
                type="checkbox"
                checked={useLegalDepreciationTable}
                onChange={(e) => setUseLegalDepreciationTable(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-teal-500 text-teal-700"
              />
              {tri(
                locale,
                `Aplicar Tabela Legal de Reintegrações & Amortizações (${isAo ? "Decreto Presidencial n.º 207/15" : `${country || "SADC"} / IAS 16`} por Classe de Activo)`,
                `Apply Statutory Depreciation & Amortization Table (${isAo ? "DP 207/15 Angola" : `${country || "SADC"} / IAS 16`} Rates by Asset Class)`,
                `Appliquer le Barème Légal d'Amortissement (${isAo ? "Décret Prés. 207/15 Angola" : `${country || "SADC"} / IAS 16`} par Classe d'Actif)`,
              )}
            </label>
          </div>

          <div className="border-t border-zinc-200/70 pt-2.5">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {tri(
                  locale,
                  `3. Premissas ${isAo ? "Angola / " : ""}SADC & KPIs Específicos do Sector`,
                  `3. ${isAo ? "Angola / " : ""}SADC Macro Assumptions & Sector KPIs`,
                  `3. Hypothèses Macro ${isAo ? "Angola / " : ""}SADC & KPIs Sectoriels`,
                )}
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
                      {tri(locale, preset.pt, preset.en, preset.fr)} ({preset.rev}% / {preset.inf}%)
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              <Input
                label={tri(locale, "Crescimento Receita (%)", "Revenue growth (%)", "Croissance des revenus (%)")}
                type="number"
                step="0.5"
                value={revenueGrowthRate}
                onChange={(e) => setRevenueGrowthRate(e.target.value)}
              />
              <Input
                label={tri(locale, "Inflação Anual (%)", "Annual inflation (%)", "Inflation annuelle (%)")}
                type="number"
                step="0.5"
                value={inflationRate}
                onChange={(e) => setInflationRate(e.target.value)}
              />
            </div>

            <div className="mt-3 rounded-lg border border-emerald-200/80 bg-emerald-50/50 p-3">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-900">
                  {tri(
                    locale,
                    "4. Construção Plurianual, PPP & Análise Custo-Benefício (Governos & Infraestrutura)",
                    "4. Multi-Year Construction, PPP & Economic CBA (Governments & Infrastructure)",
                    "4. Construction Pluriannuelle, PPP & Analyse Coûts-Avantages (États & Infrastructures)",
                  )}
                </p>
                <label className="flex items-center gap-2 text-xs font-medium text-emerald-950 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isPublicPpp}
                    onChange={(e) => setIsPublicPpp(e.target.checked)}
                    className="h-3.5 w-3.5 rounded border-emerald-600 text-emerald-700"
                  />
                  {tri(
                    locale,
                    "Activar Modo Público / PPP (ENPV / EIRR / VfM)",
                    "Enable Public / PPP CBA (ENPV / EIRR / VfM)",
                    "Activer le Mode Public / PPP (VANE / TRIE / VfM)",
                  )}
                </label>
              </div>
              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
                <Input
                  label={tri(locale, "Anos de Construção (0–5)", "Construction phase (yrs, 0–5)", "Phase de construction (ans, 0–5)")}
                  type="number"
                  min={0}
                  max={5}
                  value={constructionYears}
                  onChange={(e) => setConstructionYears(e.target.value)}
                />
                <Input
                  label={tri(locale, "CAPEX Manutenção (%/ano)", "Sustaining CAPEX (%/yr)", "CAPEX de maintien (%/an)")}
                  type="number"
                  step="0.5"
                  min={0}
                  max={25}
                  value={sustainingCapexPct}
                  onChange={(e) => setSustainingCapexPct(e.target.value)}
                />
                <Input
                  label={tri(locale, "Subvenção VGF Estado (%)", "VGF Public Grant (%)", "Subvention publique VGF (%)")}
                  type="number"
                  step="1"
                  min={0}
                  max={100}
                  value={vgfGrantPct}
                  onChange={(e) => setVgfGrantPct(e.target.value)}
                />
                <Input
                  label={tri(locale, `Disponibilidade PPP (${currency}/ano)`, `Availability Fee (${currency}/yr)`, `Redevance disponibilité PPP (${currency}/an)`)}
                  type="number"
                  min={0}
                  value={availabilityPayAnnual}
                  onChange={(e) => setAvailabilityPayAnnual(e.target.value)}
                />
                <Input
                  label={tri(locale, "Multiplicador Social CBA (x)", "CBA Social Multiplier (x)", "Multiplicateur social ACA (x)")}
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
                      {tri(locale, kpi.label_pt, kpi.label_en, kpi.label_en)}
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
              {tri(locale, "Recalcular com Drivers Sectoriais", "Recalculate with Sector Drivers", "Recalculer avec Facteurs Sectoriels")}
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
