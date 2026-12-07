export interface AnalysisDiffMetric {
  key: string;
  label_pt: string;
  label_en: string;
  kind: "currency" | "pct" | "years" | "ratio" | "score";
  higherIsBetter: boolean;
  baseline: number | null;
  current: number | null;
  delta: number | null;
  deltaPct: number | null;
  improved: boolean | null;
}

export interface AnalysisAssumptionDelta {
  key: string;
  label_pt: string;
  label_en: string;
  baseline: string;
  current: string;
  changed: boolean;
}

export interface AnalysisDiffResult {
  metrics: AnalysisDiffMetric[];
  assumptions: AnalysisAssumptionDelta[];
  changedAssumptionsCount: number;
}

export interface ComparableAnalysisLike {
  id: string;
  created_at: string;
  indicators?: {
    summary?: Record<string, number | string | boolean | null>;
  };
  assumptions?: Record<string, unknown>;
}

const KPI_SPECS: Array<{
  key: string;
  label_pt: string;
  label_en: string;
  kind: AnalysisDiffMetric["kind"];
  higherIsBetter: boolean;
}> = [
  { key: "vpl", label_pt: "VPL (Projecto @ WACC)", label_en: "NPV (Project @ WACC)", kind: "currency", higherIsBetter: true },
  { key: "vpl_equity", label_pt: "VPL Accionista (FCFE @ Ke)", label_en: "Equity NPV (FCFE @ Ke)", kind: "currency", higherIsBetter: true },
  { key: "tir", label_pt: "TIR (%)", label_en: "IRR (%)", kind: "pct", higherIsBetter: true },
  { key: "payback_years", label_pt: "Payback Simples (anos)", label_en: "Simple Payback (yrs)", kind: "years", higherIsBetter: false },
  { key: "dscr_min", label_pt: "DSCR Mínimo (x)", label_en: "Min DSCR (x)", kind: "ratio", higherIsBetter: true },
  { key: "vuiff_score", label_pt: "Score VUIFF (0–100)", label_en: "VUIFF Score (0–100)", kind: "score", higherIsBetter: true },
  { key: "discount_rate", label_pt: "WACC (%)", label_en: "WACC (%)", kind: "pct", higherIsBetter: false },
  { key: "cost_of_equity_ke_pct", label_pt: "Custo Capital Próprio Ke (%)", label_en: "Cost of Equity Ke (%)", kind: "pct", higherIsBetter: false },
  { key: "year1_cash_trough", label_pt: "Vale Tesouraria Ano 1", label_en: "Yr-1 Cash Trough", kind: "currency", higherIsBetter: true },
];

const ASSUMP_SPECS: Array<{
  key: string;
  label_pt: string;
  label_en: string;
}> = [
  { key: "revenue_growth_rate", label_pt: "Crescimento Receita (%)", label_en: "Revenue Growth (%)" },
  { key: "opex_growth_rate", label_pt: "Crescimento OPEX (%)", label_en: "OPEX Growth (%)" },
  { key: "tax_rate", label_pt: "Imposto Industrial / CIT (%)", label_en: "Corporate Tax Rate (%)" },
  { key: "discount_rate", label_pt: "WACC / Taxa Desconto (%)", label_en: "WACC / Discount Rate (%)" },
  { key: "debt_ratio", label_pt: "Alavancagem Dívida (%)", label_en: "Debt Ratio (%)" },
  { key: "tax_loss_carryforward_years", label_pt: "Reporte Prejuízos (anos)", label_en: "Tax Loss Carryforward (yrs)" },
  { key: "year1_ramp_months", label_pt: "Ramp-up Ano 1 (meses)", label_en: "Year-1 Ramp-up (months)" },
  { key: "terminal_value_method", label_pt: "Método Valor Terminal", label_en: "Terminal Value Method" },
];

function numOrNull(raw: unknown): number | null {
  if (raw === null || raw === undefined || raw === "") return null;
  const n = Number(raw);
  return Number.isFinite(n) ? n : null;
}

export function computeAnalysisDiff(
  baseline: ComparableAnalysisLike,
  current: ComparableAnalysisLike,
): AnalysisDiffResult {
  const bSum = baseline.indicators?.summary ?? {};
  const cSum = current.indicators?.summary ?? {};

  const metrics: AnalysisDiffMetric[] = KPI_SPECS.map((spec) => {
    const bVal = numOrNull(bSum[spec.key]);
    const cVal = numOrNull(cSum[spec.key]);
    const delta = bVal !== null && cVal !== null ? Number((cVal - bVal).toFixed(4)) : null;
    const deltaPct =
      delta !== null && bVal !== null && Math.abs(bVal) > 1e-9
        ? Number(((delta / Math.abs(bVal)) * 100).toFixed(2))
        : null;
    const improved =
      delta === null || Math.abs(delta) < 1e-6
        ? null
        : spec.higherIsBetter
          ? delta > 0
          : delta < 0;

    return {
      key: spec.key,
      label_pt: spec.label_pt,
      label_en: spec.label_en,
      kind: spec.kind,
      higherIsBetter: spec.higherIsBetter,
      baseline: bVal,
      current: cVal,
      delta,
      deltaPct,
      improved,
    };
  });

  const bAssump = baseline.assumptions ?? {};
  const cAssump = current.assumptions ?? {};
  const assumptions: AnalysisAssumptionDelta[] = ASSUMP_SPECS.map((spec) => {
    const bv = bAssump[spec.key] !== undefined && bAssump[spec.key] !== null ? String(bAssump[spec.key]) : "—";
    const cv = cAssump[spec.key] !== undefined && cAssump[spec.key] !== null ? String(cAssump[spec.key]) : "—";
    return {
      key: spec.key,
      label_pt: spec.label_pt,
      label_en: spec.label_en,
      baseline: bv,
      current: cv,
      changed: bv !== cv,
    };
  });

  return {
    metrics,
    assumptions,
    changedAssumptionsCount: assumptions.filter((a) => a.changed).length,
  };
}
