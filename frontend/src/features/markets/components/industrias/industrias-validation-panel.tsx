"use client";

import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { IndustriasValidationRow } from "@/lib/api/industrias-api";

interface IndustriasValidationPanelProps {
  panels: Record<string, IndustriasValidationRow[]>;
}

const FLAG_LABELS: Record<string, string> = {
  outlier_20pct: "Outlier >20%",
  divergencia_producao_capacidade: "Div. Prod/Cap",
  divergencia_var_vs_producao: "Div. Var/Qtd",
  retoma_pos_paragem: "Retoma pós-paragem",
  paragem_total: "Paragem total",
  paragem_continuada: "Paragem cont.",
  nao_respondeu: "Não respondeu",
  override_economista: "Override manual",
};

export function IndustriasValidationPanel({ panels }: IndustriasValidationPanelProps) {
  const dates = useMemo(() => Object.keys(panels).sort().reverse(), [panels]);
  const [selectedDate, setSelectedDate] = useState<string>(dates[0] ?? "");
  const [semaforoFilter, setSemaforoFilter] = useState<"all" | "verde" | "amarelo" | "vermelho">("all");

  const activeDate = dates.includes(selectedDate) ? selectedDate : dates[0] ?? "";
  const rows = useMemo(() => {
    const list = panels[activeDate] ?? [];
    if (semaforoFilter === "all") return list;
    return list.filter((r) => r.semaforo === semaforoFilter);
  }, [panels, activeDate, semaforoFilter]);

  if (!dates.length) {
    return (
      <div className="rounded-xl border border-dashed border-zinc-200 bg-zinc-50 p-6 text-center text-sm text-zinc-500">
        Nenhum painel de validação diária disponível ainda.
      </div>
    );
  }

  const allForDate = panels[activeDate] ?? [];
  const counts = {
    verde: allForDate.filter((r) => r.semaforo === "verde").length,
    amarelo: allForDate.filter((r) => r.semaforo === "amarelo").length,
    vermelho: allForDate.filter((r) => r.semaforo === "vermelho").length,
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <label className="text-xs font-medium text-zinc-600" htmlFor="ind-val-date">
            Data de referência:
          </label>
          <select
            id="ind-val-date"
            value={activeDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-900"
          >
            {dates.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {(
            [
              { id: "all", label: `Todos (${allForDate.length})` },
              { id: "verde", label: `Verde (${counts.verde})` },
              { id: "amarelo", label: `Amarelo (${counts.amarelo})` },
              { id: "vermelho", label: `Vermelho (${counts.vermelho})` },
            ] as const
          ).map((btn) => (
            <button
              key={btn.id}
              type="button"
              onClick={() => setSemaforoFilter(btn.id)}
              className={`rounded-lg px-2.5 py-1 text-xs font-medium transition-colors ${
                semaforoFilter === btn.id
                  ? "bg-[#0f2b46] text-white"
                  : "border border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50"
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl">
        <table className="w-full min-w-[760px] text-left text-xs">
          <thead className="border-b border-zinc-200 bg-zinc-50 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
            <tr>
              <th className="px-3 py-2.5">Semáforo</th>
              <th className="px-3 py-2.5">Código</th>
              <th className="px-3 py-2.5">Sector</th>
              <th className="px-3 py-2.5 text-right">Var. (%)</th>
              <th className="px-3 py-2.5 text-right">Capacidade</th>
              <th className="px-3 py-2.5 text-right">Δ Cap. (p.p.)</th>
              <th className="px-3 py-2.5">No Índice</th>
              <th className="px-3 py-2.5">Alertas / Origem</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {rows.map((r) => (
              <tr key={r.codigo_externo} className="hover:bg-zinc-50/70">
                <td className="px-3 py-2">
                  {r.semaforo === "verde" ? (
                    <span className="inline-flex items-center gap-1 font-medium text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Verde
                    </span>
                  ) : r.semaforo === "amarelo" ? (
                    <span className="inline-flex items-center gap-1 font-medium text-amber-700">
                      <AlertTriangle className="h-3.5 w-3.5" /> Amarelo
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 font-medium text-rose-700">
                      <XCircle className="h-3.5 w-3.5" /> Vermelho
                    </span>
                  )}
                </td>
                <td className="px-3 py-2 font-mono font-semibold text-zinc-900">{r.codigo_externo}</td>
                <td className="px-3 py-2 capitalize text-zinc-600">{r.sector}</td>
                <td className="px-3 py-2 text-right font-mono tabular-nums text-zinc-900">
                  {r.var_validada_pct !== null ? `${r.var_validada_pct >= 0 ? "+" : ""}${r.var_validada_pct.toFixed(2)}%` : "—"}
                </td>
                <td className="px-3 py-2 text-right font-mono tabular-nums text-zinc-700">
                  {r.capacidade_validada !== null ? `${r.capacidade_validada.toFixed(1)}%` : "—"}
                </td>
                <td className="px-3 py-2 text-right font-mono tabular-nums text-zinc-700">
                  {r.delta_capacidade_pp !== null ? `${r.delta_capacidade_pp >= 0 ? "+" : ""}${r.delta_capacidade_pp.toFixed(1)}` : "—"}
                </td>
                <td className="px-3 py-2">
                  {r.incluida_indice ? (
                    <Badge variant="success">Sim</Badge>
                  ) : (
                    <Badge variant="danger">Excluída</Badge>
                  )}
                </td>
                <td className="px-3 py-2">
                  <div className="flex flex-wrap gap-1">
                    {r.flags.length ? (
                      r.flags.map((f) => (
                        <span
                          key={f}
                          className="rounded-md bg-zinc-100 px-1.5 py-0.5 text-[10px] font-medium text-zinc-700"
                        >
                          {FLAG_LABELS[f] ?? f}
                        </span>
                      ))
                    ) : (
                      <span className="text-[11px] text-zinc-400">{r.var_source}</span>
                    )}
                    {r.motivo_paragem ? (
                      <span className="rounded-md bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-800">
                        {r.motivo_paragem}
                      </span>
                    ) : null}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
