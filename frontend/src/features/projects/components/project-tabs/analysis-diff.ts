export interface AnalysisDiffMetric {
  key: string;
  label_pt: string;
  label_en: string;
  label_fr: string;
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
  label_fr: string;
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
  label_fr: string;
  kind: AnalysisDiffMetric["kind"];
  higherIsBetter: boolean;
}> = [
  { key: "vpl", label_pt: "VPL (Projecto @ WACC)", label_en: "NPV (Project @ WACC)", label_fr: "VAN (Projet @ WACC)", kind: "currency", higherIsBetter: true },
  { key: "vpl_equity", label_pt: "VPL Accionista (FCFE @ Ke)", label_en: "Equity NPV (FCFE @ Ke)", label_fr: "VAN Actionnaire (FCFE @ Ke)", kind: "currency", higherIsBetter: true },
  { key: "tir", label_pt: "TIR (%)", label_en: "IRR (%)", label_fr: "TRI (%)", kind: "pct", higherIsBetter: true },
  { key: "payback_years", label_pt: "Payback Simples (anos)", label_en: "Simple Payback (yrs)", label_fr: "Délai de récupération (ans)", kind: "years", higherIsBetter: false },
  { key: "dscr_min", label_pt: "DSCR Mínimo (x)", label_en: "Min DSCR (x)", label_fr: "DSCR Minimum (x)", kind: "ratio", higherIsBetter: true },
  { key: "vuiff_score", label_pt: "Score VUIFF (0–100)", label_en: "VUIFF Score (0–100)", label_fr: "Score VUIFF (0–100)", kind: "score", higherIsBetter: true },
  { key: "discount_rate", label_pt: "WACC (%)", label_en: "WACC (%)", label_fr: "WACC (%)", kind: "pct", higherIsBetter: false },
  { key: "cost_of_equity_ke_pct", label_pt: "Custo Capital Próprio Ke (%)", label_en: "Cost of Equity Ke (%)", label_fr: "Coût des Fonds Propres Ke (%)", kind: "pct", higherIsBetter: false },
  { key: "year1_cash_trough", label_pt: "Vale Tesouraria Ano 1", label_en: "Yr-1 Cash Trough", label_fr: "Creux de Trésorerie An 1", kind: "currency", higherIsBetter: true },
];

const ASSUMP_SPECS: Array<{
  key: string;
  label_pt: string;
  label_en: string;
  label_fr: string;
}> = [
  { key: "revenue_growth_rate", label_pt: "Crescimento Receita (%)", label_en: "Revenue Growth (%)", label_fr: "Croissance des Revenus (%)" },
  { key: "opex_growth_rate", label_pt: "Crescimento OPEX (%)", label_en: "OPEX Growth (%)", label_fr: "Croissance OPEX (%)" },
  { key: "tax_rate", label_pt: "Imposto Industrial / CIT (%)", label_en: "Corporate Tax Rate (%)", label_fr: "Impôt sur les Sociétés (%)" },
  { key: "discount_rate", label_pt: "WACC / Taxa Desconto (%)", label_en: "WACC / Discount Rate (%)", label_fr: "WACC / Taux d'Actualisation (%)" },
  { key: "debt_ratio", label_pt: "Alavancagem Dívida (%)", label_en: "Debt Ratio (%)", label_fr: "Ratio d'Endettement (%)" },
  { key: "tax_loss_carryforward_years", label_pt: "Reporte Prejuízos (anos)", label_en: "Tax Loss Carryforward (yrs)", label_fr: "Report Déficitaire (ans)" },
  { key: "year1_ramp_months", label_pt: "Ramp-up Ano 1 (meses)", label_en: "Year-1 Ramp-up (months)", label_fr: "Montée en charge An 1 (mois)" },
  { key: "balloon_pct", label_pt: "Parcela Balloon (%)", label_en: "Balloon Payment (%)", label_fr: "Échéance Ballon (%)" },
  { key: "moratorium_type", label_pt: "Tipo de Carência", label_en: "Moratorium Type", label_fr: "Type de Différé" },
  { key: "step_up_pct", label_pt: "Step-up SAC (%)", label_en: "SAC Step-up (%)", label_fr: "Progression SAC (%)" },
  { key: "year1_seasonality_weights", label_pt: "Sazonalidade M1–M12", label_en: "M1–M12 Seasonality", label_fr: "Saisonnalité M1–M12" },
  { key: "terminal_value_method", label_pt: "Método Valor Terminal", label_en: "Terminal Value Method", label_fr: "Méthode Valeur Terminale" },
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
      label_fr: spec.label_fr,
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
  const formatAssump = (raw: unknown): string => {
    if (raw === undefined || raw === null) return "—";
    if (Array.isArray(raw)) {
      return raw.length === 12 ? raw.map((x) => Number(x).toFixed(0)).join("/") : raw.join(", ");
    }
    return String(raw);
  };
  const assumptions: AnalysisAssumptionDelta[] = ASSUMP_SPECS.map((spec) => {
    const bv = formatAssump(bAssump[spec.key]);
    const cv = formatAssump(cAssump[spec.key]);
    return {
      key: spec.key,
      label_pt: spec.label_pt,
      label_en: spec.label_en,
      label_fr: spec.label_fr,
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
