"use client";

import { tri } from "@/i18n/tri";

const MONTH_LABELS = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12"] as const;

export const SEASONALITY_PRESETS: Array<{
  key: string;
  pt: string;
  en: string;
  fr: string;
  weights: number[];
}> = [
  {
    key: "uniform",
    pt: "Uniforme",
    en: "Uniform",
    fr: "Uniforme",
    weights: [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
  },
  {
    key: "agri",
    pt: "Agrícola / Colheita",
    en: "Agriculture / Harvest",
    fr: "Agricole / Récolte",
    weights: [0.5, 0.5, 0.7, 1.0, 1.5, 1.8, 1.6, 1.3, 1.0, 0.8, 0.7, 0.6],
  },
  {
    key: "tourism",
    pt: "Turismo / Época Alta",
    en: "Tourism / Peak Season",
    fr: "Tourisme / Haute Saison",
    weights: [1.3, 1.0, 0.8, 0.7, 0.6, 0.9, 1.3, 1.4, 1.0, 0.8, 0.9, 1.3],
  },
  {
    key: "retail",
    pt: "Retalho / Pico Q4",
    en: "Retail / Q4 Peak",
    fr: "Commerce / Pic T4",
    weights: [0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 0.95, 0.95, 1.0, 1.1, 1.25, 1.6],
  },
];

interface Year1SeasonalityEditorProps {
  locale: string;
  enabled: boolean;
  weights: string[];
  onToggle: (next: boolean) => void;
  onChangeWeights: (next: string[]) => void;
}

export function Year1SeasonalityEditor({
  locale,
  enabled,
  weights,
  onToggle,
  onChangeWeights,
}: Year1SeasonalityEditorProps) {
  const numeric = weights.map((w) => {
    const n = Number(w);
    return Number.isFinite(n) && n >= 0 ? n : 0;
  });
  const total = numeric.reduce((acc, v) => acc + v, 0);

  return (
    <div className="mt-2.5 rounded-md border border-zinc-200 bg-white px-3 py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-zinc-800">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(e) => onToggle(e.target.checked)}
            className="h-3.5 w-3.5 rounded border-zinc-400 text-emerald-700"
          />
          {tri(
            locale,
            "Sazonalidade mensal da receita no Ano 1 (M1–M12, substitui a rampa linear)",
            "Year-1 monthly revenue seasonality (M1–M12, overrides linear ramp)",
            "Saisonnalité mensuelle du revenu An 1 (M1–M12, remplace la montée linéaire)",
          )}
        </label>
        {enabled ? (
          <div className="flex flex-wrap items-center gap-1.5">
            {SEASONALITY_PRESETS.map((preset) => (
              <button
                key={preset.key}
                type="button"
                onClick={() => onChangeWeights(preset.weights.map((x) => String(x)))}
                className="rounded-full border border-zinc-200 bg-zinc-50 px-2 py-0.5 text-[10px] font-medium text-zinc-700 hover:border-emerald-600 hover:bg-emerald-50 hover:text-emerald-800 transition-colors"
              >
                {tri(locale, preset.pt, preset.en, preset.fr)}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      {enabled ? (
        <div className="mt-2.5 grid grid-cols-4 gap-1.5 sm:grid-cols-6 lg:grid-cols-12">
          {MONTH_LABELS.map((lbl, idx) => {
            const sharePct = total > 0 ? ((numeric[idx] / total) * 100).toFixed(1) : "0.0";
            return (
              <label key={lbl} className="block text-center">
                <span className="block text-[10px] font-semibold text-zinc-500">{lbl}</span>
                <input
                  type="number"
                  min={0}
                  step="0.1"
                  value={weights[idx] ?? "1"}
                  onChange={(e) => {
                    const next = [...weights];
                    next[idx] = e.target.value;
                    onChangeWeights(next);
                  }}
                  className="mt-0.5 h-7 w-full rounded border border-zinc-300 bg-white px-1 text-center text-[11px] tabular-nums text-zinc-900 focus:border-emerald-600 focus:outline-none"
                />
                <span className="block text-[9px] tabular-nums text-emerald-700">{sharePct}%</span>
              </label>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
