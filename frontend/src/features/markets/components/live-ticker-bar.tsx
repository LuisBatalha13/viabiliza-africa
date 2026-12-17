"use client";

import Link from "next/link";
import { useMemo, useState, type CSSProperties } from "react";
import { Gauge, Pause, Play } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  MarketCompany,
  ProprietaryMarketIndex,
  SovereignYieldItem,
} from "@/lib/types/markets";

export type TickerCompanyLike = Pick<
  MarketCompany,
  "ticker" | "company_name" | "exchange_code" | "currency" | "latest_price" | "change_pct"
> & {
  price_display?: number;
  display_currency?: string;
};

interface TickerPillItem {
  key: string;
  badge?: string;
  label: string;
  valueText: string;
  delta?: number | null;
  href?: string;
  tickerClick?: string;
}

function formatTrend(delta: number | null | undefined) {
  if (delta == null || !Number.isFinite(delta)) return null;
  if (delta > 0.005) {
    return {
      symbol: "▲",
      cls: "text-emerald-400",
      text: `+${delta.toFixed(2)}%`,
    };
  }
  if (delta < -0.005) {
    return {
      symbol: "▼",
      cls: "text-rose-400",
      text: `${delta.toFixed(2)}%`,
    };
  }
  return {
    symbol: "■",
    cls: "text-slate-400",
    text: "0.00%",
  };
}

export function LiveMarketsTickerBar({
  companies = [],
  indices = [],
  yields = [],
  fxRates,
  displayCurrency,
  bnaRates,
  macroItems = [],
  sessionDate,
  variant = "public",
  onSelectTicker,
}: {
  companies?: TickerCompanyLike[];
  indices?: ProprietaryMarketIndex[];
  yields?: SovereignYieldItem[];
  fxRates?: Record<string, number>;
  displayCurrency?: string;
  bnaRates?: { policy_rate_pct?: number; luibor_3m_pct?: number } | null;
  macroItems?: Array<{ label: string; value: string; delta?: number | null }>;
  sessionDate?: string;
  variant?: "public" | "terminal";
  onSelectTicker?: (ticker: string) => void;
}) {
  const { locale, intlLocale } = useI18n();
  const [paused, setPaused] = useState(false);
  const [slowMode, setSlowMode] = useState(false);

  const dateLabel = useMemo(() => {
    if (sessionDate) return sessionDate;
    const d = new Date();
    const dd = String(d.getDate()).padStart(2, "0");
    const mm = String(d.getMonth() + 1).padStart(2, "0");
    const yyyy = d.getFullYear();
    return `${dd}/${mm}/${yyyy}`;
  }, [sessionDate]);

  const items: TickerPillItem[] = useMemo(() => {
    const out: TickerPillItem[] = [];

    // 1. Câmbios Pivot
    if (fxRates) {
      if (fxRates.AOA) {
        out.push({
          key: "fx-usd-aoa",
          badge: "FX",
          label: "USD/AOA",
          valueText: Number(fxRates.AOA).toLocaleString(intlLocale, { maximumFractionDigits: 2 }),
        });
      }
      if (fxRates.EUR && fxRates.AOA) {
        const eurAoa = Number(fxRates.AOA) / Math.max(Number(fxRates.EUR), 0.01);
        out.push({
          key: "fx-eur-aoa",
          badge: "FX",
          label: "EUR/AOA",
          valueText: eurAoa.toLocaleString(intlLocale, { maximumFractionDigits: 2 }),
        });
      }
      if (fxRates.ZAR) {
        out.push({
          key: "fx-usd-zar",
          badge: "FX",
          label: "USD/ZAR",
          valueText: Number(fxRates.ZAR).toLocaleString(intlLocale, { maximumFractionDigits: 2 }),
        });
      }
    }

    // 2. Referências BNA & Macro
    if (bnaRates?.policy_rate_pct != null) {
      out.push({
        key: "bna-policy",
        badge: "BNA",
        label: tri(locale, "Taxa BNA", "BNA Rate", "Taux BNA"),
        valueText: `${Number(bnaRates.policy_rate_pct).toFixed(2)}%`,
      });
    }
    if (bnaRates?.luibor_3m_pct != null) {
      out.push({
        key: "bna-luibor3m",
        badge: "BNA",
        label: "LUIBOR 3M",
        valueText: `${Number(bnaRates.luibor_3m_pct).toFixed(2)}%`,
      });
    }
    for (const mc of macroItems) {
      out.push({
        key: `macro-${mc.label}`,
        badge: "MACRO",
        label: mc.label,
        valueText: mc.value,
        delta: mc.delta,
      });
    }

    // 3. Índices Proprietários iVAB
    for (const ix of indices) {
      out.push({
        key: `idx-${ix.code}`,
        badge: "IDX",
        label: ix.code,
        valueText: `${ix.latest_value.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} pts`,
        delta: ix.change_1d_pct,
      });
    }

    // 4. Todas as Acções (BODIVA primeiro, depois SADC/Pan-África)
    const sortedCompanies = [...companies].sort((a, b) => {
      const aBod = a.exchange_code === "BODIVA" ? 0 : 1;
      const bBod = b.exchange_code === "BODIVA" ? 0 : 1;
      return aBod - bBod;
    });

    for (const c of sortedCompanies) {
      const useDisplay = displayCurrency && c.price_display != null && c.display_currency === displayCurrency;
      const px = useDisplay ? Number(c.price_display) : Number(c.latest_price || 0);
      const ccy = useDisplay ? displayCurrency : c.currency;
      const shortTicker = c.exchange_code === "BODIVA" && c.ticker.endsWith("AAAA") ? c.ticker.slice(0, 4) : c.ticker;
      out.push({
        key: `eq-${c.ticker}`,
        badge: c.exchange_code === "BODIVA" ? undefined : c.exchange_code,
        label: shortTicker,
        valueText: `${ccy === "AOA" ? "Kz " : `${ccy} `}${px.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}`,
        delta: c.change_pct,
        href: onSelectTicker ? undefined : `/bolsa/${c.ticker}`,
        tickerClick: onSelectTicker ? c.ticker : undefined,
      });
    }

    // 5. Títulos Soberanos & Dívida (BODIVA OT-NR / OT-ME / BT + SADC)
    for (const y of yields.slice(0, 10)) {
      out.push({
        key: `yld-${y.instrument_code}`,
        badge: y.currency,
        label: y.instrument_code,
        valueText: `${Number(y.yield_pct || 0).toFixed(2)}%`,
      });
    }

    return out;
  }, [bnaRates, companies, displayCurrency, fxRates, indices, intlLocale, locale, macroItems, onSelectTicker, yields]);

  if (items.length === 0) return null;

  // Duração proporcional ao número de indicadores para manter velocidade constante e fluida
  const baseSec = Math.max(40, Math.min(120, Math.round(items.length * 2.4)));
  const durationSec = slowMode ? Math.round(baseSec * 1.65) : baseSec;

  const wrapperCls =
    variant === "terminal"
      ? "va-preserve-ink sticky top-14 z-30 flex items-center gap-2 rounded-xl border border-amber-400/30 border-t-2 border-t-[#F5A623] bg-[#07162c]/95 px-3 py-2 text-xs text-white shadow-lg backdrop-blur-md"
      : "va-preserve-ink sticky top-0 z-50 flex items-center gap-2 border-b border-[#0f294a] border-t-2 border-t-[#F5A623] bg-[#07162c] px-3 py-2 text-xs text-white shadow-sm";

  const renderItem = (it: TickerPillItem, copyTag: string) => {
    const tr = formatTrend(it.delta);
    const inner = (
      <span className="inline-flex items-center gap-1.5 whitespace-nowrap border-r border-white/15 px-3 py-0.5 text-[11.5px]">
        {it.badge ? (
          <span className="rounded bg-white/10 px-1 py-0.2 text-[9.5px] font-bold uppercase tracking-wider text-amber-300">
            {it.badge}
          </span>
        ) : null}
        <span className="font-bold tracking-tight text-white">{it.label}</span>
        <span className="font-mono text-slate-200 tabular-nums">{it.valueText}</span>
        {tr ? (
          <span className={`font-mono font-bold tabular-nums ${tr.cls}`}>
            {tr.symbol} {tr.text}
          </span>
        ) : null}
      </span>
    );

    if (it.tickerClick && onSelectTicker) {
      return (
        <button
          key={`${copyTag}-${it.key}`}
          type="button"
          onClick={() => onSelectTicker(it.tickerClick!)}
          className="transition hover:bg-white/10 focus:outline-none"
        >
          {inner}
        </button>
      );
    }

    if (it.href) {
      return (
        <Link
          key={`${copyTag}-${it.key}`}
          href={it.href}
          className="transition hover:bg-white/10"
        >
          {inner}
        </Link>
      );
    }

    return <span key={`${copyTag}-${it.key}`}>{inner}</span>;
  };

  return (
    <div className={wrapperCls} role="region" aria-label={tri(locale, "Fita de Cotações e Indicadores", "Live Market Ticker", "Bandeau des Cotations")}>
      {/* Selo fixo da sessão à esquerda */}
      <div className="flex shrink-0 items-center gap-2 border-r border-white/15 pr-3">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400" />
        </span>
        <span className="font-mono text-[10.5px] font-extrabold uppercase tracking-wider text-[#F5A623]">
          {tri(locale, `SESSÃO ${dateLabel}`, `SESSION ${dateLabel}`, `SÉANCE ${dateLabel}`)}
        </span>
      </div>

      {/* Pista flutuante contínua (duplicada para loop infinito sem cortes) */}
      <div className="va-ticker-viewport">
        <div
          className="va-ticker-track"
          data-paused={paused ? "true" : "false"}
          style={{ "--va-ticker-duration": `${durationSec}s` } as CSSProperties}
        >
          <div className="flex items-center">{items.map((it) => renderItem(it, "a"))}</div>
          <div className="flex items-center" aria-hidden="true">
            {items.map((it) => renderItem(it, "b"))}
          </div>
        </div>
      </div>

      {/* Controlos compactos: Pausa & Velocidade */}
      <div className="flex shrink-0 items-center gap-1 border-l border-white/15 pl-2">
        <button
          type="button"
          onClick={() => setSlowMode((v) => !v)}
          className="inline-flex h-6 items-center gap-1 rounded bg-white/10 px-1.5 font-mono text-[10px] font-bold text-slate-200 transition hover:bg-white/20"
          title={tri(locale, "Alternar velocidade de deslize", "Toggle ticker speed", "Changer vitesse")}
        >
          <Gauge className="h-3 w-3 text-amber-300" />
          {slowMode ? "0.5×" : "1×"}
        </button>
        <button
          type="button"
          onClick={() => setPaused((p) => !p)}
          className="inline-flex h-6 w-6 items-center justify-center rounded bg-white/10 text-slate-200 transition hover:bg-white/20"
          aria-label={paused ? tri(locale, "Retomar barra", "Resume ticker", "Reprendre") : tri(locale, "Pausar barra", "Pause ticker", "Pause")}
          title={paused ? tri(locale, "Retomar", "Resume", "Reprendre") : tri(locale, "Pausar", "Pause", "Pause")}
        >
          {paused ? <Play className="h-3 w-3 text-emerald-400" /> : <Pause className="h-3 w-3 text-amber-300" />}
        </button>
      </div>
    </div>
  );
}
