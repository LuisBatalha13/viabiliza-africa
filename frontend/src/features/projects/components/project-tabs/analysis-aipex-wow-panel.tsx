"use client";

import { useMemo, useState } from "react";
import { RotateCcw, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { tri } from "@/i18n/tri";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import { formatIndicatorValue } from "@/lib/utils/format";

interface AnalysisAipexWowPanelProps {
  latest: FinancialAnalysis | null;
  currency: string;
  locale: string;
  intlLocale: string;
}

export function AnalysisAipexWowPanel({
  latest,
  currency,
  locale,
  intlLocale,
}: AnalysisAipexWowPanelProps) {
  const [revDeltaPct, setRevDeltaPct] = useState(0);
  const [opexDeltaPct, setOpexDeltaPct] = useState(0);
  const [waccDeltaPp, setWaccDeltaPp] = useState(0);

  const cf = latest?.cash_flows;
  const baseDiscountPct = Number(
    latest?.assumptions?.discount_rate ?? latest?.indicators?.summary?.discount_rate ?? 15,
  );
  const effectiveWaccPct = Math.max(1, baseDiscountPct + waccDeltaPp);

  // 1. Live client-side sensitivity recomputation (Brixx / Modeliks style)
  const live = useMemo(() => {
    if (!cf?.years?.length) return null;
    const r = effectiveWaccPct / 100;
    const revMult = 1 + revDeltaPct / 100;
    const opexMult = 1 + opexDeltaPct / 100;

    let baseNpv = 0;
    let simNpv = 0;
    const baseR = Math.max(0.01, baseDiscountPct / 100);

    for (let i = 0; i < cf.years.length; i++) {
      const yr = cf.years[i] ?? i;
      const baseFcf = Number(cf.free_cash_flow[i] ?? 0);
      baseNpv += baseFcf / Math.pow(1 + baseR, yr);

      if (yr === 0) {
        simNpv += baseFcf;
      } else {
        const rev = Number(cf.revenue[i] ?? 0);
        const opex = Number(cf.opex[i] ?? 0);
        const dRev = rev * (revMult - 1);
        const dOpex = opex * (opexMult - 1);
        // Ajuste aproximado de imposto efectivo sobre o delta operacional
        const taxRate = Number(latest?.assumptions?.tax_rate ?? 25) / 100;
        const deltaEbitda = dRev - dOpex;
        const deltaAfterTax = deltaEbitda > 0 ? deltaEbitda * (1 - Math.min(0.45, Math.max(0, taxRate))) : deltaEbitda;
        simNpv += (baseFcf + deltaAfterTax) / Math.pow(1 + r, yr);
      }
    }

    const revY1 = Number(cf.revenue[1] ?? 0) * revMult;
    const opexY1 = Number(cf.opex[1] ?? 0) * opexMult;
    const ebitdaY1 = revY1 - opexY1;
    const ebitdaMarginY1 = revY1 > 0 ? (ebitdaY1 / revY1) * 100 : 0;
    const i0 = Math.abs(Number(cf.global_investment_i0 ?? cf.free_cash_flow[0] ?? 0));
    const simplePayback = ebitdaY1 > 0 && i0 > 0 ? i0 / ebitdaY1 : null;

    return { baseNpv, simNpv, deltaNpv: simNpv - baseNpv, ebitdaMarginY1, simplePayback, revY1, opexY1 };
  }, [cf, revDeltaPct, opexDeltaPct, effectiveWaccPct, baseDiscountPct, latest?.assumptions?.tax_rate]);

  // 2. Break-even chart data (Revenue vs Total Cost vs Fixed Cost)
  const bep = useMemo(() => {
    if (!cf?.years || cf.years.length < 2) return null;
    const rev1 = Number(cf.revenue[1] ?? 0);
    const opex1 = Number(cf.opex[1] ?? 0);
    if (rev1 <= 0 || opex1 <= 0) return null;

    const grp = cf.opex_by_group as Record<string, unknown> | undefined;
    const rawVarShare = Number(grp?.variable_share_pct ?? latest?.indicators?.summary?.variable_cost_ratio ?? 45);
    const varRatio = Math.min(0.85, Math.max(0.1, Number.isFinite(rawVarShare) ? (rawVarShare > 1 ? rawVarShare / 100 : rawVarShare) : 0.45));
    const fixedCost = opex1 * (1 - varRatio);
    const varUnitRatio = (opex1 * varRatio) / rev1;
    const contribMarginRatio = 1 - varUnitRatio;
    const bepRevenue = contribMarginRatio > 0.05 ? fixedCost / contribMarginRatio : null;
    const maxRev = Math.max(rev1 * 1.35, (bepRevenue ?? rev1) * 1.25);

    const points = Array.from({ length: 11 }, (_, idx) => {
      const rVal = (maxRev * idx) / 10;
      const tcVal = fixedCost + rVal * varUnitRatio;
      return { r: rVal, tc: tcVal };
    });

    return { rev1, fixedCost, varUnitRatio, bepRevenue, maxRev, points };
  }, [cf, latest?.indicators?.summary?.variable_cost_ratio]);

  // 3. Year-1 Monthly Treasury
  const monthly = cf?.monthly_year1 ?? [];
  const trough = useMemo(() => {
    if (!monthly.length) return null;
    return monthly.reduce((min, cur) => (cur.closing_cash < min.closing_cash ? cur : min), monthly[0]);
  }, [monthly]);

  if (!cf?.years?.length || !live) return null;

  const isModified = revDeltaPct !== 0 || opexDeltaPct !== 0 || waccDeltaPp !== 0;

  return (
    <div className="space-y-4 xl:col-span-2">
      {/* 1. Sliders Interactivos ao Vivo (AIPEX Presentation Mode) */}
      <Card variant="panel" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardHeader
            title={tri(
              locale,
              "Simulador ao Vivo de Sensibilidade (Modo Apresentação)",
              "Live Sensitivity Simulator (Presentation Mode)",
              "Simulateur de Sensibilité en Direct (Mode Présentation)",
            )}
            description={tri(
              locale,
              "Ajuste receita, custos operacionais e WACC em tempo real para testar a robustez do projecto diante de investidores.",
              "Adjust revenue, OPEX and WACC in real time to stress-test project resilience with investors.",
              "Ajustez revenus, OPEX et CMPC en temps réel pour tester la résilience du projet.",
            )}
          />
          {isModified ? (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => {
                setRevDeltaPct(0);
                setOpexDeltaPct(0);
                setWaccDeltaPp(0);
              }}
            >
              <RotateCcw className="h-3.5 w-3.5" />
              {tri(locale, "Repor Base", "Reset Base", "Réinitialiser")}
            </Button>
          ) : (
            <Badge variant="info">
              <SlidersHorizontal className="mr-1 h-3 w-3 inline" />
              {tri(locale, "Caso Base", "Base Case", "Scénario Base")}
            </Badge>
          )}
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <div>
              <div className="mb-1 flex items-center justify-between text-xs font-medium">
                <span className="text-zinc-700">{tri(locale, "Choque na Receita", "Revenue Shock", "Choc Revenus")}</span>
                <span className={`font-mono font-bold tabular-nums ${revDeltaPct >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                  {revDeltaPct >= 0 ? "+" : ""}{revDeltaPct}%
                </span>
              </div>
              <input
                type="range"
                min={-30}
                max={30}
                step={1}
                value={revDeltaPct}
                onChange={(e) => setRevDeltaPct(Number(e.target.value))}
                className="w-full accent-[#0f2b46]"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-xs font-medium">
                <span className="text-zinc-700">{tri(locale, "Choque no OPEX", "OPEX Shock", "Choc OPEX")}</span>
                <span className={`font-mono font-bold tabular-nums ${opexDeltaPct <= 0 ? "text-emerald-700" : "text-amber-700"}`}>
                  {opexDeltaPct >= 0 ? "+" : ""}{opexDeltaPct}%
                </span>
              </div>
              <input
                type="range"
                min={-25}
                max={25}
                step={1}
                value={opexDeltaPct}
                onChange={(e) => setOpexDeltaPct(Number(e.target.value))}
                className="w-full accent-[#0f2b46]"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-xs font-medium">
                <span className="text-zinc-700">
                  {tri(locale, "Taxa de Desconto / WACC", "Discount Rate / WACC", "Taux d'Actualisation / CMPC")}
                </span>
                <span className="font-mono font-bold tabular-nums text-[#0f2b46]">
                  {effectiveWaccPct.toFixed(1)}% ({waccDeltaPp >= 0 ? "+" : ""}{waccDeltaPp} p.p.)
                </span>
              </div>
              <input
                type="range"
                min={-5}
                max={8}
                step={0.5}
                value={waccDeltaPp}
                onChange={(e) => setWaccDeltaPp(Number(e.target.value))}
                className="w-full accent-[#0f2b46]"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3 lg:col-span-7">
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {tri(locale, "VAL / VPL Simulado", "Simulated NPV", "VAN Simulée")}
              </p>
              <p className={`mt-1 text-xl font-bold tabular-nums ${live.simNpv >= 0 ? "text-[#0f2b46]" : "text-rose-700"}`}>
                {formatIndicatorValue(live.simNpv, currency, intlLocale)}
              </p>
              <p className={`mt-1 text-xs font-medium tabular-nums ${live.deltaNpv >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                Δ {live.deltaNpv >= 0 ? "+" : ""}{formatIndicatorValue(live.deltaNpv, currency, intlLocale)}
              </p>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {tri(locale, "Margem EBITDA Ano 1", "Year 1 EBITDA Margin", "Marge EBITDA An 1")}
              </p>
              <p className={`mt-1 text-xl font-bold tabular-nums ${live.ebitdaMarginY1 >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                {live.ebitdaMarginY1.toFixed(1)}%
              </p>
              <p className="mt-1 text-xs text-zinc-500 tabular-nums">
                {formatIndicatorValue(live.revY1, currency, intlLocale)}
              </p>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4">
              <p className="text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                {tri(locale, "Payback Simples Est.", "Est. Simple Payback", "Délai Récupération Est.")}
              </p>
              <p className="mt-1 text-xl font-bold tabular-nums text-zinc-900">
                {live.simplePayback !== null
                  ? `${live.simplePayback.toFixed(1)} ${tri(locale, "anos", "yrs", "ans")}`
                  : "—"}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                {tri(locale, "Base I₀ / EBITDA₁", "Base I₀ / EBITDA₁", "Base I₀ / EBITDA₁")}
              </p>
            </div>
          </div>
        </div>
      </Card>

      {/* 2 & 3. Break-Even Chart + Year-1 Monthly Treasury */}
      <div className="grid gap-4 xl:grid-cols-2">
        {bep ? (
          <Card variant="panel" className="space-y-3">
            <CardHeader
              title={tri(locale, "Ponto de Equilíbrio (Break-Even)", "Break-Even Chart", "Seuil de Rentabilité")}
              description={
                bep.bepRevenue !== null
                  ? `${tri(locale, "PE estimado:", "Est. BEP:", "SR estimé :")} ${formatIndicatorValue(bep.bepRevenue, currency, intlLocale)} · ${((bep.bepRevenue / bep.rev1) * 100).toFixed(1)}% ${tri(locale, "da Receita Ano 1", "of Year 1 Revenue", "du CA An 1")}`
                  : tri(locale, "Receita vs Custo Total", "Revenue vs Total Cost", "Revenus vs Coût Total")
              }
            />
            <svg viewBox="0 0 460 220" className="h-[220px] w-full" role="img" aria-label="Break-even chart">
              {(() => {
                const pad = { l: 48, r: 16, t: 16, b: 28 };
                const pw = 460 - pad.l - pad.r;
                const ph = 220 - pad.t - pad.b;
                const maxVal = Math.max(bep.maxRev, ...bep.points.map((pt) => pt.tc));
                const xOf = (v: number) => pad.l + (v / Math.max(bep.maxRev, 1)) * pw;
                const yOf = (v: number) => pad.t + (1 - v / Math.max(maxVal, 1)) * ph;

                const revPath = `M${xOf(0)},${yOf(0)} L${xOf(bep.maxRev)},${yOf(bep.maxRev)}`;
                const tcPath = bep.points
                  .map((pt, i) => `${i === 0 ? "M" : "L"}${xOf(pt.r).toFixed(1)},${yOf(pt.tc).toFixed(1)}`)
                  .join(" ");
                const fcY = yOf(bep.fixedCost);

                return (
                  <>
                    <line x1={pad.l} y1={pad.t} x2={pad.l} y2={220 - pad.b} stroke="#cbd5e1" />
                    <line x1={pad.l} y1={220 - pad.b} x2={460 - pad.r} y2={220 - pad.b} stroke="#cbd5e1" />
                    <line x1={pad.l} y1={fcY} x2={460 - pad.r} y2={fcY} stroke="#64748b" strokeDasharray="4 3" strokeWidth={1.2} />
                    <path d={tcPath} fill="none" stroke="#d97706" strokeWidth={2.2} />
                    <path d={revPath} fill="none" stroke="#059669" strokeWidth={2.4} />
                    {bep.bepRevenue !== null && bep.bepRevenue <= bep.maxRev ? (
                      <>
                        <line
                          x1={xOf(bep.bepRevenue)}
                          y1={yOf(bep.bepRevenue)}
                          x2={xOf(bep.bepRevenue)}
                          y2={220 - pad.b}
                          stroke="#0f2b46"
                          strokeDasharray="2 2"
                        />
                        <circle cx={xOf(bep.bepRevenue)} cy={yOf(bep.bepRevenue)} r={4.5} fill="#0f2b46" stroke="#ffffff" strokeWidth={1.5} />
                        <text x={xOf(bep.bepRevenue)} y={yOf(bep.bepRevenue) - 8} textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#0f2b46">
                          PE
                        </text>
                      </>
                    ) : null}
                    <text x={460 - pad.r} y={pad.t + 10} textAnchor="end" fontSize="9.5" fill="#059669" fontWeight="600">
                      {tri(locale, "Receita Total", "Total Revenue", "Revenus Totaux")}
                    </text>
                    <text x={460 - pad.r} y={pad.t + 22} textAnchor="end" fontSize="9.5" fill="#d97706" fontWeight="600">
                      {tri(locale, "Custo Total", "Total Cost", "Coût Total")}
                    </text>
                    <text x={pad.l + 4} y={Math.max(pad.t + 10, fcY - 4)} fontSize="9" fill="#64748b">
                      {tri(locale, "Custo Fixo", "Fixed Cost", "Coût Fixe")}
                    </text>
                  </>
                );
              })()}
            </svg>
          </Card>
        ) : null}

        {monthly.length > 0 ? (
          <Card variant="panel" className="space-y-3">
            <CardHeader
              title={tri(locale, "Tesouraria Mensal (Ano 1 — M1 a M12)", "Year-1 Monthly Treasury (M1–M12)", "Trésorerie Mensuelle (An 1 — M1–M12)")}
              description={
                trough
                  ? `${tri(locale, "Vale de caixa:", "Cash trough:", "Creux de trésorerie :")} ${trough.month} (${formatIndicatorValue(trough.closing_cash, currency, intlLocale)})`
                  : undefined
              }
            />
            <svg viewBox="0 0 460 220" className="h-[220px] w-full" role="img" aria-label="Year 1 monthly cash flow">
              {(() => {
                const pad = { l: 48, r: 14, t: 16, b: 28 };
                const pw = 460 - pad.l - pad.r;
                const ph = 220 - pad.t - pad.b;
                const allVals = monthly.flatMap((m) => [m.net_cash_flow, m.closing_cash, 0]);
                const minV = Math.min(...allVals);
                const maxV = Math.max(...allVals);
                const span = Math.max(maxV - minV, 1);
                const yOf = (v: number) => pad.t + (1 - (v - minV) / span) * ph;
                const zeroY = yOf(0);
                const slotW = pw / monthly.length;
                const barW = Math.max(8, slotW * 0.56);
                const linePts = monthly
                  .map((m, i) => `${i === 0 ? "M" : "L"}${(pad.l + slotW * (i + 0.5)).toFixed(1)},${yOf(m.closing_cash).toFixed(1)}`)
                  .join(" ");

                return (
                  <>
                    <line x1={pad.l} y1={zeroY} x2={460 - pad.r} y2={zeroY} stroke="#94a3b8" strokeWidth={1} />
                    {monthly.map((m, i) => {
                      const cx = pad.l + slotW * (i + 0.5);
                      const topY = Math.min(yOf(m.net_cash_flow), zeroY);
                      const h = Math.max(1.5, Math.abs(yOf(m.net_cash_flow) - zeroY));
                      return (
                        <g key={m.month}>
                          <rect
                            x={cx - barW / 2}
                            y={topY}
                            width={barW}
                            height={h}
                            rx={2}
                            fill={m.net_cash_flow >= 0 ? "#10b981" : "#f43f5e"}
                            opacity={0.78}
                          />
                          <text x={cx} y={220 - 10} textAnchor="middle" fontSize="9" fill="#64748b" fontFamily="monospace">
                            {m.month}
                          </text>
                        </g>
                      );
                    })}
                    <path d={linePts} fill="none" stroke="#0f2b46" strokeWidth={2.2} />
                    <text x={460 - pad.r} y={pad.t + 10} textAnchor="end" fontSize="9" fontWeight="600" fill="#0f2b46">
                      {tri(locale, "Linha: Caixa Acumulado", "Line: Closing Cash", "Ligne : Trésorerie Finale")}
                    </text>
                  </>
                );
              })()}
            </svg>
          </Card>
        ) : null}
      </div>
    </div>
  );
}
