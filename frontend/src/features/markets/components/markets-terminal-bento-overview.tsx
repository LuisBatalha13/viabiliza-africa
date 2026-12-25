"use client";

import { useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, CalendarBlank, ChartBar, ChartLineUp } from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  MarketCompany,
  MarketsOverviewResponse,
  SovereignYieldItem,
} from "@/lib/types/markets";
import { cn } from "@/lib/utils/cn";

interface MarketsTerminalBentoOverviewProps {
  overview: MarketsOverviewResponse;
  displayCurrency: string;
  onSelectTicker: (ticker: string) => void;
}

type RightChartMode = "sovereign" | "yields";

export function MarketsTerminalBentoOverview({
  overview,
  displayCurrency,
  onSelectTicker,
}: MarketsTerminalBentoOverviewProps) {
  const { locale, intlLocale } = useI18n();
  const [chartMode, setChartMode] = useState<RightChartMode>("sovereign");

  const companies = overview.companies ?? [];
  const yields = overview.sovereign_yields ?? [];
  const summary = overview.summary;

  const sessionStats = useMemo(() => {
    const total = companies.length;
    const advancers = companies.filter((c) => c.change_pct > 0).length;
    const decliners = companies.filter((c) => c.change_pct < 0).length;
    const avgChg =
      total > 0
        ? companies.reduce((acc, c) => acc + (Number(c.change_pct) || 0), 0) / total
        : 0;

    // Group advancers vs decliners by top 6 sectors
    const sectorMap = new Map<string, { label: string; up: number; down: number }>();
    for (const c of companies) {
      const key = (c.sector || "other").toLowerCase();
      const cur = sectorMap.get(key) ?? {
        label: key.slice(0, 7).toUpperCase(),
        up: 0,
        down: 0,
      };
      if (c.change_pct >= 0) cur.up += 1;
      else cur.down += 1;
      sectorMap.set(key, cur);
    }
    const sectorBars = Array.from(sectorMap.values())
      .sort((a, b) => b.up + b.down - (a.up + a.down))
      .slice(0, 6);
    const maxBar = Math.max(1, ...sectorBars.map((s) => Math.max(s.up, s.down)));

    // Top movers (gainers + losers)
    const sortedByChg = [...companies].sort((a, b) => b.change_pct - a.change_pct);
    const topMovers = [
      ...sortedByChg.slice(0, 3),
      ...sortedByChg.slice(-2).reverse(),
    ].filter((v, i, arr) => arr.findIndex((x) => x.ticker === v.ticker) === i);

    return { total, advancers, decliners, avgChg, sectorBars, maxBar, topMovers };
  }, [companies]);

  // Right chart series (Sovereign Curve or Top Dividend Yield)
  const rightSeries = useMemo(() => {
    if (chartMode === "sovereign" && yields.length > 0) {
      const pts = [...yields]
        .filter((y: SovereignYieldItem) => Number(y.yield_pct) > 0)
        .sort((a, b) => (a.maturity_years ?? 0) - (b.maturity_years ?? 0))
        .slice(0, 8)
        .map((y) => ({
          label: (y.instrument_code || "").replace(/^AO-/, "").slice(0, 8),
          value: Number(y.yield_pct) || 0,
        }));
      return {
        unit: "%",
        pts,
      };
    }
    const pts = [...companies]
      .filter((c: MarketCompany) => (c.dividend_yield_pct ?? 0) > 0)
      .sort((a, b) => (b.dividend_yield_pct ?? 0) - (a.dividend_yield_pct ?? 0))
      .slice(0, 8)
      .map((c) => ({
        label: c.ticker.slice(0, 7),
        value: Number(c.dividend_yield_pct) || 0,
      }));
    return {
      unit: "%",
      pts,
    };
  }, [chartMode, yields, companies]);

  const areaGeometry = useMemo(() => {
    const pts = rightSeries.pts;
    if (pts.length === 0) return { line: "", area: "", dots: [] as Array<{ x: number; y: number; label: string; value: number }> };
    const maxV = Math.max(1, ...pts.map((p) => p.value)) * 1.15;
    const minV = 0;
    const w = 340;
    const h = 112;
    const padX = 16;
    const padY = 12;
    const dots = pts.map((p, i) => {
      const x = padX + (i / Math.max(1, pts.length - 1)) * (w - padX * 2);
      const y = h - padY - ((p.value - minV) / Math.max(1, maxV - minV)) * (h - padY * 2);
      return { x, y, label: p.label, value: p.value };
    });
    const line = dots.map((d) => `${d.x.toFixed(1)},${d.y.toFixed(1)}`).join(" ");
    const area = `${padX},${h - padY} ${line} ${dots[dots.length - 1].x.toFixed(1)},${h - padY}`;
    return { line, area, dots };
  }, [rightSeries]);

  // Monthly Market Session Calendar (Real weekday schedule — zero fabricated returns)
  const calendarData = useMemo(() => {
    const now = new Date();
    const year = now.getFullYear();
    const month = now.getMonth();
    const todayDate = now.getDate();
    const firstDay = new Date(year, month, 1);
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    // Monday = 0 .. Sunday = 6
    const startOffset = (firstDay.getDay() + 6) % 7;

    const cells: Array<{
      day: number | null;
      isWeekday: boolean;
      isFriday: boolean;
      isToday: boolean;
    }> = [];
    for (let i = 0; i < startOffset; i++) {
      cells.push({ day: null, isWeekday: false, isFriday: false, isToday: false });
    }
    for (let d = 1; d <= daysInMonth; d++) {
      const dow = (new Date(year, month, d).getDay() + 6) % 7;
      cells.push({
        day: d,
        isWeekday: dow < 5,
        isFriday: dow === 4,
        isToday: d === todayDate,
      });
    }
    while (cells.length % 7 !== 0) {
      cells.push({ day: null, isWeekday: false, isFriday: false, isToday: false });
    }
    const weeks: Array<{ days: typeof cells; sessions: number }> = [];
    for (let i = 0; i < cells.length; i += 7) {
      const slice = cells.slice(i, i + 7);
      weeks.push({
        days: slice,
        sessions: slice.filter((c) => c.day !== null && c.isWeekday).length,
      });
    }
    const monthLabel = now
      .toLocaleDateString(intlLocale, { month: "long", year: "numeric" })
      .toUpperCase();
    return { monthLabel, weeks, totalSessions: cells.filter((c) => c.day !== null && c.isWeekday).length };
  }, [intlLocale]);

  return (
    <div className="space-y-4">
      {/* 1. Top 4-Card Analytical Pill Strip (TradesViz-inspired, Wise-Minimal palette) */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="va-bento-card flex flex-col items-center justify-center p-4 text-center">
          <span className="inline-flex items-center rounded-lg bg-[#ECFDF5] px-3 py-1 font-mono text-base font-bold tabular-nums text-[#047857] dark:bg-[#059669]/15 dark:text-[#6EE7B7]">
            {sessionStats.total} {tri(locale, "cotadas", "listed", "cotées")}
          </span>
          <p className="mt-2 text-[10px] font-semibold uppercase tracking-[0.10em] text-[#6B7570]">
            {tri(locale, "COBERTURA BODIVA + SADC", "BODIVA + SADC COVERAGE", "COUVERTURE BODIVA + SADC")}
          </p>
        </div>

        <div className="va-bento-card flex flex-col items-center justify-center p-4 text-center">
          <span
            className={cn(
              "inline-flex items-center gap-1 rounded-lg px-3 py-1 font-mono text-base font-bold tabular-nums",
              sessionStats.avgChg >= 0
                ? "bg-[#ECFDF5] text-[#047857] dark:bg-[#059669]/15 dark:text-[#6EE7B7]"
                : "bg-rose-50 text-rose-800 dark:bg-rose-950/50 dark:text-rose-300",
            )}
          >
            {sessionStats.avgChg >= 0 ? "+" : ""}
            {sessionStats.avgChg.toFixed(2)}%
          </span>
          <p className="mt-2 text-[10px] font-semibold uppercase tracking-[0.10em] text-[#6B7570]">
            {tri(locale, "VARIAÇÃO MÉDIA DA SESSÃO", "AVERAGE SESSION CHANGE", "VARIATION MOYENNE")}
          </p>
        </div>

        <div className="va-bento-card flex flex-col items-center justify-center p-4 text-center">
          <span className="font-mono text-lg font-bold tabular-nums text-[#111312]">
            {summary ? `${summary.median_ev_ebitda.toFixed(1)}x · ${summary.median_pe.toFixed(1)}x` : "—"}
          </span>
          <p className="mt-1.5 text-[10px] font-semibold uppercase tracking-[0.10em] text-[#6B7570]">
            {tri(locale, "EV/EBITDA · P/E MEDIANO", "MEDIAN EV/EBITDA · P/E", "EV/EBITDA · P/E MÉDIAN")}
          </p>
        </div>

        <div className="va-bento-card flex flex-col items-center justify-center p-4 text-center">
          <span className="inline-flex items-center rounded-lg bg-[#ECFDF5] px-3 py-1 font-mono text-base font-bold tabular-nums text-[#047857] dark:bg-[#059669]/15 dark:text-[#6EE7B7]">
            {summary ? `${summary.angola_otnr_5y_pct.toFixed(2)}%` : "—"}
          </span>
          <p className="mt-2 text-[10px] font-semibold uppercase tracking-[0.10em] text-[#6B7570]">
            {tri(locale, "TAXA SOBERANA OT-NR 5A", "ANGOLA OT-NR 5Y YIELD", "TAUX SOUVERAIN OT-NR 5A")}
          </p>
        </div>
      </div>

      {/* 2. Middle 2-Column Analytical Charts Stage */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left: Advancers vs Decliners by Sector */}
        <section className="va-bento-card p-4 lg:col-span-6">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ChartBar className="h-4 w-4 text-[#047857]" weight="duotone" />
              <h3 className="font-display text-xs font-bold uppercase tracking-[0.10em] text-[#111312]">
                {tri(locale, "Altas vs Baixas por Sector", "Advancers vs Decliners by Sector", "Hausses vs Baisses par Secteur")}
              </h3>
            </div>
            <div className="flex items-center gap-3 text-[10px] font-semibold text-[#525B56]">
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-[#047857]" />
                {tri(locale, "Em Alta", "Advancers", "Hausse")} ({sessionStats.advancers})
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-[#9F1239]" />
                {tri(locale, "Em Baixa", "Decliners", "Baisse")} ({sessionStats.decliners})
              </span>
            </div>
          </div>

          <div className="flex h-[136px] items-end gap-3 rounded-xl border border-black/[0.06] bg-white/80 px-4 pb-3 pt-4">
            {sessionStats.sectorBars.length > 0 ? (
              sessionStats.sectorBars.map((sec) => {
                const upH = Math.max(sec.up > 0 ? 14 : 0, Math.round((sec.up / sessionStats.maxBar) * 100));
                const dnH = Math.max(sec.down > 0 ? 14 : 0, Math.round((sec.down / sessionStats.maxBar) * 100));
                return (
                  <div key={sec.label} className="flex flex-1 flex-col items-center gap-1.5">
                    <div className="flex h-[90px] w-full items-end justify-center gap-1">
                      <div
                        className="w-3.5 rounded-t-sm bg-[#047857] transition-[height]"
                        style={{ height: `${upH}%` }}
                        title={`${sec.label}: ${sec.up} em alta`}
                      />
                      <div
                        className="w-3.5 rounded-t-sm bg-[#9F1239]/80 transition-[height]"
                        style={{ height: `${dnH}%` }}
                        title={`${sec.label}: ${sec.down} em baixa`}
                      />
                    </div>
                    <span className="truncate font-mono text-[9px] font-semibold text-[#6B7570]">
                      {sec.label}
                    </span>
                  </div>
                );
              })
            ) : (
              <div className="flex h-full w-full items-center justify-center text-xs text-[#6B7570]">—</div>
            )}
          </div>
        </section>

        {/* Right: Sovereign Curve / Yield Area Chart with Monochrome Switcher */}
        <section className="va-bento-card p-4 lg:col-span-6">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ChartLineUp className="h-4 w-4 text-[#047857]" weight="duotone" />
              <h3 className="font-display text-xs font-bold uppercase tracking-[0.10em] text-[#111312]">
                {chartMode === "sovereign"
                  ? tri(locale, "Curva de Rendimento Soberana", "Sovereign Yield Curve", "Courbe des Taux Souverains")
                  : tri(locale, "Top Dividend Yield SADC", "Top SADC Dividend Yield", "Meilleurs Dividendes SADC")}
              </h3>
            </div>
            <div className="inline-flex rounded-lg border border-black/[0.08] bg-white/85 p-0.5 text-[10px] font-semibold">
              <button
                type="button"
                onClick={() => setChartMode("sovereign")}
                className={cn(
                  "rounded-md px-2.5 py-1 transition-colors",
                  chartMode === "sovereign"
                    ? "bg-[#111312] text-white dark:bg-[#047857] dark:text-white"
                    : "text-[#525B56] hover:text-[#111312]",
                )}
              >
                {tri(locale, "Curva Soberana", "Sovereign", "Souverain")}
              </button>
              <button
                type="button"
                onClick={() => setChartMode("yields")}
                className={cn(
                  "rounded-md px-2.5 py-1 transition-colors",
                  chartMode === "yields"
                    ? "bg-[#111312] text-white dark:bg-[#047857] dark:text-white"
                    : "text-[#525B56] hover:text-[#111312]",
                )}
              >
                {tri(locale, "Dividendos", "Div. Yield", "Dividendes")}
              </button>
            </div>
          </div>

          <div className="rounded-xl border border-black/[0.06] bg-white/80 px-3 py-2">
            {areaGeometry.dots.length > 0 ? (
              <>
                <svg viewBox="0 0 340 112" className="h-[104px] w-full" aria-hidden>
                  <line x1="16" y1="100" x2="324" y2="100" stroke="var(--bento-track)" strokeWidth="1" />
                  <line x1="16" y1="56" x2="324" y2="56" stroke="var(--bento-grid)" strokeDasharray="3 3" strokeWidth="1" />
                  <polygon points={areaGeometry.area} fill="rgba(4, 120, 87, 0.14)" />
                  <polyline
                    fill="none"
                    stroke="#047857"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={areaGeometry.line}
                  />
                  {areaGeometry.dots.map((d, i) => (
                    <circle key={i} cx={d.x} cy={d.y} r="3" fill="var(--bento-ink)" />
                  ))}
                </svg>
                <div className="mt-1 flex items-center justify-between gap-1 px-1">
                  {areaGeometry.dots.map((d, i) => (
                    <div key={i} className="min-w-0 text-center">
                      <p className="truncate font-mono text-[9px] font-semibold text-[#111312]">
                        {d.value.toFixed(1)}%
                      </p>
                      <p className="truncate font-mono text-[8px] text-[#6B7570]">{d.label}</p>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <div className="flex h-[120px] items-center justify-center text-xs text-[#6B7570]">—</div>
            )}
          </div>
        </section>
      </div>

      {/* 3. Bottom Split: Top Movers Tape (Left 5 cols) + Monthly Session Calendar Grid (Right 7 cols) */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left: Top Movers Quick Table */}
        <section className="va-bento-card p-4 lg:col-span-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-xs font-bold uppercase tracking-[0.10em] text-[#111312]">
              {tri(locale, "Destaques da Sessão", "Session Top Movers", "Mouvements de Séance")}
            </h3>
            <span className="font-mono text-[10px] font-semibold text-[#6B7570]">{displayCurrency}</span>
          </div>

          <div className="space-y-2">
            {sessionStats.topMovers.map((c) => {
              const up = c.change_pct >= 0;
              return (
                <button
                  key={c.ticker}
                  type="button"
                  onClick={() => onSelectTicker(c.ticker)}
                  className="flex w-full items-center justify-between gap-2 rounded-xl border border-black/[0.07] bg-white/85 px-3 py-2 text-left transition-colors hover:border-[#047857]/40"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-[#111312]">{c.ticker}</span>
                      <span className="rounded border border-black/[0.07] bg-[#F4F6F5] px-1.5 py-0.5 font-mono text-[9px] font-semibold text-[#525B56]">
                        {c.exchange_code}
                      </span>
                    </div>
                    <p className="truncate text-[11px] text-[#6B7570]">{c.company_name}</p>
                  </div>

                  <div className="shrink-0 text-right">
                    <p className="font-mono text-xs font-semibold tabular-nums text-[#111312]">
                      {(c.price_display ?? c.latest_price).toLocaleString(intlLocale, { maximumFractionDigits: 2 })}
                    </p>
                    <span
                      className={cn(
                        "inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums",
                        up
                          ? "bg-[#ECFDF5] text-[#047857] dark:bg-[#059669]/15 dark:text-[#6EE7B7]"
                          : "bg-rose-50 text-rose-800 dark:bg-rose-950/50 dark:text-rose-300",
                      )}
                    >
                      {up ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
                      {up ? "+" : ""}
                      {c.change_pct.toFixed(2)}%
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Right: Monthly Market Session Calendar (TradesViz Calendar Pattern with Weekly Summary Column) */}
        <section className="va-bento-card p-4 lg:col-span-7">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <CalendarBlank className="h-4 w-4 text-[#047857]" weight="duotone" />
              <h3 className="font-display text-xs font-bold uppercase tracking-[0.10em] text-[#111312]">
                {tri(locale, "Calendário de Sessões ·", "Market Sessions Calendar ·", "Calendrier de Séances ·")}{" "}
                <span className="font-mono">{calendarData.monthLabel}</span>
              </h3>
            </div>
            <span className="rounded-lg bg-[#ECFDF5] px-2.5 py-0.5 font-mono text-[10px] font-bold text-[#047857] dark:bg-[#059669]/15 dark:text-[#6EE7B7]">
              {calendarData.totalSessions} {tri(locale, "sessões úteis", "trading days", "séances")}
            </span>
          </div>

          <div className="grid grid-cols-8 gap-1 text-center text-[9px] font-bold uppercase tracking-[0.08em] text-[#6B7570]">
            <span>SEG</span>
            <span>TER</span>
            <span>QUA</span>
            <span>QUI</span>
            <span>SEX</span>
            <span>SÁB</span>
            <span>DOM</span>
            <span className="text-[#047857]">{tri(locale, "SEM", "WK", "SEM")}</span>
          </div>

          <div className="mt-1.5 space-y-1">
            {calendarData.weeks.map((wk, wIdx) => (
              <div key={wIdx} className="grid grid-cols-8 gap-1">
                {wk.days.map((cell, dIdx) => (
                  <div
                    key={dIdx}
                    className={cn(
                      "flex h-11 flex-col justify-between rounded-lg border p-1.5 text-left transition-colors",
                      cell.day === null
                        ? "border-transparent bg-transparent"
                        : cell.isToday
                          ? "border-[#047857] bg-[#047857]/12 ring-1 ring-[#047857]/40"
                          : cell.isWeekday
                            ? "border-black/[0.06] bg-[#ECFDF5]/60 dark:border-white/[0.08] dark:bg-[#059669]/10"
                            : "border-black/[0.05] bg-white/60 dark:border-white/[0.06] dark:bg-white/[0.02]",
                    )}
                  >
                    {cell.day !== null ? (
                      <>
                        <span
                          className={cn(
                            "font-mono text-[10px] font-bold tabular-nums leading-none",
                            cell.isToday ? "text-[#047857] dark:text-[#6EE7B7]" : "text-[#111312]",
                          )}
                        >
                          {cell.day}
                        </span>
                        {cell.isWeekday ? (
                          <span className="truncate font-mono text-[8px] font-semibold text-[#047857] dark:text-[#6EE7B7]">
                            {cell.isFriday ? "DST·FECHO" : "08:00 MC"}
                          </span>
                        ) : (
                          <span className="font-mono text-[8px] text-[#6B7570]">—</span>
                        )}
                      </>
                    ) : null}
                  </div>
                ))}

                {/* Weekly Summary Column */}
                <div className="flex h-11 flex-col items-center justify-center rounded-lg border border-black/[0.07] bg-white/85 px-1 text-center">
                  <span className="font-mono text-[10px] font-bold tabular-nums text-[#111312]">
                    {wk.sessions}d
                  </span>
                  <span className="text-[7px] font-semibold uppercase tracking-wider text-[#6B7570]">
                    S{wIdx + 1}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
