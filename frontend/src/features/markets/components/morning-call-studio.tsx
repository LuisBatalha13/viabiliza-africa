"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowSquareOut,
  ArrowsClockwise,
  ArrowsOutSimple,
  Broadcast,
  MusicNotes,
  Play,
  SpeakerHigh,
  SpeakerSlash,
  Television,
  WhatsappLogo,
  X,
} from "@phosphor-icons/react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { MorningCallHmiClock } from "@/features/markets/components/morning-call-hmi-clock";
import { createMorningCallThemeEngine, type MorningCallAudioController } from "@/features/markets/lib/morning-call-audio";
import { marketsApi } from "@/lib/api/markets-api";
import type { MorningCallEpisode, MorningCallNewsItem, MorningCallSnapshot } from "@/lib/types/markets";
import { safeFixed, safeLocale } from "@/lib/utils/number-format";

const DEFAULT_CHAPTERS = [
  "Bolsa (BODIVA)",
  "Petróleo & Gás",
  "Dívida Pública",
  "Câmbio",
  "Agenda",
  "Nossa Leitura",
];

function extractSafeYoutubeEmbedId(rawUrl: string | null | undefined): string | null {
  if (!rawUrl) return null;
  try {
    const parsed = new URL(rawUrl);
    const host = parsed.hostname.toLowerCase();
    let id = "";
    if (host === "youtu.be") {
      id = parsed.pathname.replace("/", "").trim();
    } else if (host.endsWith("youtube.com")) {
      if (parsed.pathname.startsWith("/embed/")) {
        id = parsed.pathname.split("/embed/")[1]?.split("/")[0] ?? "";
      } else if (parsed.pathname.startsWith("/live/")) {
        id = parsed.pathname.split("/live/")[1]?.split("/")[0] ?? "";
      } else {
        id = parsed.searchParams.get("v") ?? "";
      }
    }
    return /^[A-Za-z0-9_-]{6,20}$/.test(id) ? id : null;
  } catch {
    return null;
  }
}

function computeClientWatState(nowMs: number) {
  const watMs = nowMs + 3600_000;
  const wat = new Date(watMs);
  const wd = wat.getUTCDay();
  const isWeekday = wd >= 1 && wd <= 5;
  const curMin = wat.getUTCHours() * 60 + wat.getUTCMinutes();
  const startMin = 8 * 60;
  const endMin = 9 * 60 + 15;

  let state: "pre_market" | "live" | "post_market" | "weekend";
  let targetWat = new Date(watMs);
  if (isWeekday && curMin >= startMin && curMin < endMin) {
    state = "live";
  } else if (isWeekday && curMin < startMin) {
    state = "pre_market";
    targetWat.setUTCHours(8, 0, 0, 0);
  } else {
    state = isWeekday ? "post_market" : "weekend";
    do {
      targetWat.setUTCDate(targetWat.getUTCDate() + 1);
    } while (targetWat.getUTCDay() === 0 || targetWat.getUTCDay() === 6);
    targetWat.setUTCHours(8, 0, 0, 0);
  }

  const countdownSec = state === "live" ? 0 : Math.max(0, Math.floor((targetWat.getTime() - watMs) / 1000));
  const hh = String(Math.floor(countdownSec / 3600)).padStart(2, "0");
  const mm = String(Math.floor((countdownSec % 3600) / 60)).padStart(2, "0");
  const ss = String(countdownSec % 60).padStart(2, "0");
  const clock = `${String(wat.getUTCHours()).padStart(2, "0")}:${String(wat.getUTCMinutes()).padStart(2, "0")}:${String(wat.getUTCSeconds()).padStart(2, "0")} WAT`;

  const day = wat.getUTCDate();
  const monthsPt = [
    "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
    "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO",
  ];
  const dateLabel = `${day} ${monthsPt[wat.getUTCMonth()]} ${wat.getUTCFullYear()}`;
  const countdownText = Number(hh) > 0 ? `${hh}:${mm}:${ss}` : `${mm}:${ss}`;

  return { state, countdownText, clock, dateLabel, isLive: state === "live" };
}

function DeltaPill({ value }: { value: number | null | undefined }) {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  const pos = value > 0;
  const neg = value < 0;
  const cls = pos
    ? "bg-emerald-950/60 text-emerald-400 border-emerald-500/35"
    : neg
      ? "bg-red-950/60 text-red-400 border-red-500/35"
      : "bg-white/[0.06] text-[#B4BEB9] border-white/[0.10]";
  const sign = pos ? "+" : "";
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${cls}`}>
      {pos ? <span aria-hidden className="text-[8px] leading-none">▲</span> : null}
      {neg ? <span aria-hidden className="text-[8px] leading-none">▼</span> : null}
      {sign}{safeFixed(value, 2)}%
    </span>
  );
}

type HistoryWindow = "3D" | "7D" | "1M";
const HISTORY_WINDOWS: readonly HistoryWindow[] = ["3D", "7D", "1M"];
const HISTORY_WINDOW_MS = 60_000; // 60 segundos por janela histórica (3D -> 7D -> 1M)
const SPARK_REPLAY_MS = 12_000; // Replay automático dos mini-gráficos a cada 12 segundos
const ASSET_CATEGORY_MS = 30_000; // Rotação automática Energia -> Commodities -> Minerais a cada 30 segundos
const RAIL_MODE_MS = 25_000; // Rotação híbrida A+B na coluna vertical direita a cada 25 segundos

type AssetCategory = "energy" | "commodities" | "minerals";
type RightRailMode = "mixed" | "indicators" | "news";
const RIGHT_RAIL_MODES: readonly RightRailMode[] = ["mixed", "indicators", "news"];
const ASSET_CATEGORIES: readonly AssetCategory[] = ["energy", "commodities", "minerals"];
const ENERGY_KEYS = new Set(["brent", "wti", "gas", "heating_oil", "gasoline", "coal"]);
const MINERAL_KEYS = new Set(["gold", "copper", "silver", "platinum", "palladium", "diamonds"]);

function sliceHistoryWindow(
  series: Array<{ label: string; value: number }> | undefined,
  win: HistoryWindow,
): Array<{ label: string; value: number }> {
  if (!series || series.length === 0) return [];
  const count = win === "3D" ? 3 : win === "7D" ? 7 : 30;
  return series.slice(-count);
}

function computeWindowDelta(
  series: Array<{ label: string; value: number }>,
  fallbackDelta?: number | null,
): number | null | undefined {
  if (series.length >= 2) {
    const first = series[0].value;
    const last = series[series.length - 1].value;
    if (first > 0 && Math.abs(last - first) > 1e-9) {
      return ((last - first) / first) * 100;
    }
  }
  return fallbackDelta;
}

/**
 * Mini gráfico de tendência vivo estilo Yahoo Finance (3D / 7D / 1M).
 * Desenha progressivamente o histórico real até ao estado actual do indicador.
 */
function MiniTrendSparkline({
  series,
  windowKey,
  delta,
  seed = 1,
  replayTick = 0,
}: {
  series?: Array<{ label: string; value: number }>;
  windowKey: HistoryWindow;
  delta?: number | null;
  seed?: number;
  replayTick?: number;
}) {
  const sliced = sliceHistoryWindow(series, windowKey);
  const effDelta = computeWindowDelta(sliced, delta);
  const val = effDelta ?? 0;
  const isUp = val > 0.005;
  const isDown = val < -0.005;
  const stroke = isUp ? "#34D399" : isDown ? "#F87171" : "#6EE7B7";
  const fillTop = isUp
    ? "rgba(16, 185, 129, 0.34)"
    : isDown
      ? "rgba(239, 68, 68, 0.32)"
      : "rgba(110, 231, 183, 0.20)";
  const gradId = `mcSpark-${seed}-${windowKey}-${isUp ? "u" : isDown ? "d" : "n"}`;

  let ys: number[];
  if (sliced.length >= 2) {
    const vals = sliced.map((p) => p.value);
    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const span = maxV - minV;
    ys =
      span > 1e-9
        ? vals.map((v) => 25 - ((v - minV) / span) * 20)
        : vals.map(() => 15.5);
  } else {
    ys = isUp
      ? [24, 21, 18, 15, 11, 7]
      : isDown
        ? [7, 10, 14, 17, 21, 24]
        : [15.5, 15.5, 15.5, 15.5, 15.5, 15.5];
  }

  const stepX = 76 / Math.max(1, ys.length - 1);
  const coords = ys.map((y, i) => ({ x: 2 + i * stepX, y }));
  const linePts = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaPts = `2,28 ${linePts} 78,28`;
  const last = coords[coords.length - 1];

  return (
    <div className="flex shrink-0 flex-col items-end gap-0.5">
      <svg
        key={`${seed}-${windowKey}-${sliced.length}-${replayTick}`}
        viewBox="0 0 82 30"
        className="h-8 w-[84px] shrink-0"
        aria-hidden
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={fillTop} />
            <stop offset="100%" stopColor="rgba(0,0,0,0)" />
          </linearGradient>
        </defs>
        <line
          x1="2"
          y1="26"
          x2="78"
          y2="26"
          stroke="rgba(255,255,255,0.12)"
          strokeDasharray="2 2"
          strokeWidth="0.8"
        />
        <polygon points={areaPts} fill={`url(#${gradId})`} className="va-spark-area-live" />
        <polyline
          fill="none"
          stroke={stroke}
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={linePts}
          className="va-spark-path-live"
        />
        <circle cx={last.x} cy={last.y} r="2.4" fill={stroke} />
      </svg>
      <span className="font-mono text-[8px] font-semibold uppercase tracking-[0.12em] text-[#7D968C]">
        {windowKey}
        {sliced.length >= 2 && sliced[0].label ? ` · ${sliced[0].label}→${sliced[sliced.length - 1].label}` : ""}
      </span>
    </div>
  );
}

/**
 * Fundo dinâmico Preto-Esmeralda com elementos financeiros desfocados em rotação infinita
 * e linhas de mercado contínuas para sensação real de profundidade sob os cards Liquid Glass 2.0.
 */
function MorningCallAmbientDepth() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-gradient-to-br from-[#030806] via-[#06130E] to-[#030907]">
      {/* Infinite Rotating Blurred Emerald Depth Layers */}
      <div className="va-mc-orbit-slow absolute left-1/2 top-1/2 -ml-[460px] -mt-[460px] h-[920px] w-[920px] opacity-65">
        <div className="absolute left-[10%] top-[14%] h-[360px] w-[360px] rounded-full bg-[#047857]/28 blur-[80px]" />
        <div className="absolute bottom-[12%] right-[14%] h-[320px] w-[320px] rounded-full bg-[#065F46]/32 blur-[90px]" />
        <div className="absolute right-[24%] top-[22%] h-[180px] w-[180px] rounded-full bg-[#059669]/20 blur-[64px]" />
      </div>

      <div className="va-mc-orbit-reverse absolute left-1/2 top-1/2 -ml-[340px] -mt-[340px] h-[680px] w-[680px] opacity-55">
        <div className="absolute left-[18%] bottom-[16%] h-[240px] w-[240px] rounded-full bg-[#047857]/25 blur-[70px]" />
        <div className="absolute right-[10%] top-[36%] h-[220px] w-[220px] rounded-full bg-[#0D9488]/16 blur-[75px]" />
      </div>

      {/* Subtle Financial Grid + Animated Flowing Market Lines */}
      <svg viewBox="0 0 1440 900" preserveAspectRatio="none" className="absolute inset-0 h-full w-full opacity-55">
        {/* Hairline institutional grid */}
        <g stroke="rgba(110, 231, 183, 0.045)" strokeWidth="1">
          <line x1="0" y1="180" x2="1440" y2="180" />
          <line x1="0" y1="360" x2="1440" y2="360" />
          <line x1="0" y1="540" x2="1440" y2="540" />
          <line x1="0" y1="720" x2="1440" y2="720" />
          <line x1="288" y1="0" x2="288" y2="900" />
          <line x1="576" y1="0" x2="576" y2="900" />
          <line x1="864" y1="0" x2="864" y2="900" />
          <line x1="1152" y1="0" x2="1152" y2="900" />
        </g>

        {/* Static faint market curves */}
        <path
          d="M-40 610 C 160 560, 240 490, 420 515 C 600 540, 720 420, 920 445 C 1120 470, 1260 350, 1480 320"
          fill="none"
          stroke="rgba(4, 120, 87, 0.22)"
          strokeWidth="1.4"
        />
        <path
          d="M-40 730 C 180 700, 320 620, 520 640 C 720 660, 860 540, 1080 560 C 1240 575, 1340 490, 1480 460"
          fill="none"
          stroke="rgba(5, 150, 105, 0.16)"
          strokeWidth="1.2"
        />
        <path
          d="M-40 310 C 200 280, 360 340, 560 270 C 760 200, 960 260, 1180 210 C 1300 180, 1380 150, 1480 140"
          fill="none"
          stroke="rgba(110, 231, 183, 0.10)"
          strokeWidth="1"
        />

        {/* Luminous Moving Signal Streams */}
        <path
          d="M-40 610 C 160 560, 240 490, 420 515 C 600 540, 720 420, 920 445 C 1120 470, 1260 350, 1480 320"
          fill="none"
          stroke="rgba(110, 231, 183, 0.55)"
          strokeWidth="2"
          strokeLinecap="round"
          className="va-mc-line-stream"
        />
        <path
          d="M-40 310 C 200 280, 360 340, 560 270 C 760 200, 960 260, 1180 210 C 1300 180, 1380 150, 1480 140"
          fill="none"
          stroke="rgba(5, 150, 105, 0.45)"
          strokeWidth="1.6"
          strokeLinecap="round"
          className="va-mc-line-stream-slow"
        />
      </svg>
    </div>
  );
}

export function MorningCallStudio() {
  const { locale, intlLocale } = useI18n();
  const searchParams = useSearchParams();
  const isBroadcast = searchParams.get("broadcast") === "1";

  const [snapshot, setSnapshot] = useState<MorningCallSnapshot | null>(null);
  const [loading, setLoading] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [selectedEpisode, setSelectedEpisode] = useState<MorningCallEpisode | null>(null);
  const [tickerSpeed, setTickerSpeed] = useState<"0.5" | "1">(() =>
    searchParams.get("speed") === "1" ? "1" : "0.5",
  );
  const [tickPulse, setTickPulse] = useState(false);
  const [themePlaying, setThemePlaying] = useState(false);
  const [themeVolume, setThemeVolume] = useState(0.65);
  const [goingLiveCue, setGoingLiveCue] = useState(false);
  const [historyWindowIdx, setHistoryWindowIdx] = useState(0);
  const [historyPinned, setHistoryPinned] = useState(false);
  const [replayTick, setReplayTick] = useState(0);
  const [assetCategoryIdx, setAssetCategoryIdx] = useState(0);
  const [categoryPinned, setCategoryPinned] = useState(false);
  const [railModeIdx, setRailModeIdx] = useState(0);
  const [railPinned, setRailPinned] = useState(false);
  const audioRef = useRef<MorningCallAudioController | null>(null);
  const cueTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const historyWindow: HistoryWindow = HISTORY_WINDOWS[historyWindowIdx] ?? "3D";
  const assetCategory: AssetCategory = ASSET_CATEGORIES[assetCategoryIdx] ?? "energy";
  const railMode: RightRailMode = RIGHT_RAIL_MODES[railModeIdx] ?? "mixed";

  useEffect(() => {
    if (historyPinned) return undefined;
    const timer = setInterval(() => {
      setHistoryWindowIdx((prev) => (prev + 1) % HISTORY_WINDOWS.length);
    }, HISTORY_WINDOW_MS);
    return () => clearInterval(timer);
  }, [historyPinned]);

  useEffect(() => {
    const timer = setInterval(() => {
      setReplayTick((prev) => prev + 1);
    }, SPARK_REPLAY_MS);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (categoryPinned) return undefined;
    const timer = setInterval(() => {
      setAssetCategoryIdx((prev) => (prev + 1) % ASSET_CATEGORIES.length);
    }, ASSET_CATEGORY_MS);
    return () => clearInterval(timer);
  }, [categoryPinned]);

  useEffect(() => {
    if (railPinned) return undefined;
    const timer = setInterval(() => {
      setRailModeIdx((prev) => (prev + 1) % RIGHT_RAIL_MODES.length);
    }, RAIL_MODE_MS);
    return () => clearInterval(timer);
  }, [railPinned]);

  useEffect(() => {
    const engine = createMorningCallThemeEngine(process.env.NEXT_PUBLIC_MORNING_CALL_THEME_URL || null);
    audioRef.current = engine;
    if (searchParams.get("audio") === "1") {
      void engine.start(0.65).then(() => setThemePlaying(engine.isPlaying()));
    }
    return () => {
      if (cueTimerRef.current) clearTimeout(cueTimerRef.current);
      engine.dispose();
      audioRef.current = null;
    };
  }, [searchParams]);

  const toggleTheme = useCallback(async () => {
    const engine = audioRef.current;
    if (!engine) return;
    if (engine.isPlaying()) {
      engine.stop();
      setThemePlaying(false);
    } else {
      await engine.start(themeVolume);
      setThemePlaying(engine.isPlaying());
    }
  }, [themeVolume]);

  const triggerGoLive = useCallback(() => {
    const engine = audioRef.current;
    if (engine) {
      engine.fadeOutToLiveSting(2.4);
      setThemePlaying(false);
    }
    setGoingLiveCue(true);
    if (cueTimerRef.current) clearTimeout(cueTimerRef.current);
    cueTimerRef.current = setTimeout(() => setGoingLiveCue(false), 3800);
  }, []);

  useEffect(() => {
    const onKeyDown = (ev: KeyboardEvent) => {
      const target = ev.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (ev.key === "m" || ev.key === "M") {
        void toggleTheme();
      } else if (ev.key === "f" || ev.key === "F") {
        triggerGoLive();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [toggleTheme, triggerGoLive]);

  const loadSnapshot = useCallback(async () => {
    setLoading(true);
    try {
      const res = await marketsApi.getMorningCallSnapshot();
      setSnapshot(res);
      setTickPulse(true);
      setTimeout(() => setTickPulse(false), 900);
    } catch {
      // VFTA-DQ-001: never fabricate fallback values
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSnapshot();
    const poll = setInterval(() => void loadSnapshot(), 30_000);
    return () => clearInterval(poll);
  }, [loadSnapshot]);

  useEffect(() => {
    const tick = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(tick);
  }, []);

  const wat = useMemo(() => computeClientWatState(nowMs), [nowMs]);
  const ind = snapshot?.indicators;
  const hist = ind?.histories;

  const brentWinDelta = computeWindowDelta(sliceHistoryWindow(hist?.brent, historyWindow), ind?.brent?.change_pct);
  const ivabAoWinDelta = computeWindowDelta(sliceHistoryWindow(hist?.ivab_ao, historyWindow), ind?.ivab_ao?.change_1d_pct);
  const ivabSadcWinDelta = computeWindowDelta(sliceHistoryWindow(hist?.ivab_sadc, historyWindow), ind?.ivab_sadc?.change_1d_pct);

  const youtubeUrl =
    snapshot?.social.youtube_url ||
    process.env.NEXT_PUBLIC_MORNING_CALL_YOUTUBE_URL ||
    null;
  const linkedinUrl =
    snapshot?.social.linkedin_url ||
    process.env.NEXT_PUBLIC_MORNING_CALL_LINKEDIN_URL ||
    null;
  const facebookUrl =
    snapshot?.social.facebook_url ||
    process.env.NEXT_PUBLIC_MORNING_CALL_FACEBOOK_URL ||
    null;
  const liveEmbedId = extractSafeYoutubeEmbedId(
    snapshot?.social.live_youtube_url ||
      process.env.NEXT_PUBLIC_MORNING_CALL_LIVE_YOUTUBE_URL ||
      null,
  );
  const whatsappDisplay = snapshot?.contact.whatsapp_display || "+244 944 199 133";
  const whatsappHref = `https://wa.me/${(snapshot?.contact.whatsapp || "244944199133").replace(/[^\d]/g, "")}`;

  const episodes = snapshot?.episodes ?? [];
  const featuredEpisode = snapshot?.featured_episode ?? null;
  const chapters = featuredEpisode?.chapters?.length
    ? featuredEpisode.chapters
    : snapshot?.chapters?.length
      ? snapshot.chapters
      : DEFAULT_CHAPTERS;
  const featuredEmbedId = extractSafeYoutubeEmbedId(
    featuredEpisode?.youtube_video_id || featuredEpisode?.youtube_url || null,
  );
  const selectedEmbedId = extractSafeYoutubeEmbedId(
    selectedEpisode?.youtube_video_id || selectedEpisode?.youtube_url || null,
  );

  const newsItems: MorningCallNewsItem[] = snapshot?.news ?? [];

  type RightRailItem =
    | { kind: "indicator"; id: string; title: string; value: string; subtitle: string; badgeDelta?: number | null; showWindowTag?: boolean; series?: Array<{ label: string; value: number }>; fallbackDelta?: number | null; seed: number; isDisplay?: boolean }
    | { kind: "news"; id: string; item: MorningCallNewsItem };

  const unifiedIndicatorItems: RightRailItem[] = [
    {
      kind: "indicator",
      id: "ind-ivab-ao",
      title: "iVAB-AO (BODIVA)",
      value: ind?.ivab_ao?.value != null ? `${safeLocale(ind.ivab_ao.value, intlLocale, { maximumFractionDigits: 2 })} pts` : "—",
      subtitle: "Índice Proprietário Angola",
      badgeDelta: ivabAoWinDelta,
      series: hist?.ivab_ao,
      fallbackDelta: ind?.ivab_ao?.change_1d_pct,
      seed: 4,
    },
    {
      kind: "indicator",
      id: "ind-brent",
      title: "BRENT OIL (BZ=F)",
      value: ind?.brent?.price != null ? `$${safeFixed(ind.brent.price, 2)}` : "—",
      subtitle: ind?.brent ? "Yahoo Finance · Delayed 15m" : tri(locale, "Feed indisponível (VFTA-DQ-001)", "Feed unavailable", "Flux indisponible"),
      badgeDelta: brentWinDelta,
      series: hist?.brent,
      fallbackDelta: ind?.brent?.change_pct,
      seed: 1,
    },
    {
      kind: "indicator",
      id: "ind-bna",
      title:
        ind?.bna_policy_rate_pct != null
          ? "TAXA BNA"
          : ind?.ao_bt_91d_pct != null
            ? "T-BILLS 91D (AO)"
            : "TAXA BNA / BT-91D",
      value:
        ind?.bna_policy_rate_pct != null
          ? `${safeFixed(ind.bna_policy_rate_pct, 2)}%`
          : ind?.ao_bt_91d_pct != null
            ? `${safeFixed(ind.ao_bt_91d_pct, 2)}%`
            : "—",
      subtitle: "Política Monetária · Luanda",
      showWindowTag: true,
      series: hist?.bna_policy_rate,
      fallbackDelta: 0,
      seed: 5,
    },
    {
      kind: "indicator",
      id: "ind-usd-aoa",
      title: "USD / AOA",
      value: ind?.usd_aoa != null ? safeLocale(ind.usd_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—",
      subtitle: "BNA · Câmbio de Referência",
      showWindowTag: true,
      series: hist?.usd_aoa,
      fallbackDelta: 0,
      seed: 2,
    },
    {
      kind: "indicator",
      id: "ind-sadc",
      title: "SADC MARKETS (iVAB-SADC)",
      value: ind?.sadc_sentiment ?? "—",
      subtitle: "Compósito Regional SADC",
      badgeDelta: ivabSadcWinDelta,
      series: hist?.ivab_sadc,
      fallbackDelta: ind?.ivab_sadc?.change_1d_pct,
      seed: 6,
      isDisplay: true,
    },
    {
      kind: "indicator",
      id: "ind-eur-aoa",
      title: "EUR / AOA",
      value: ind?.eur_aoa != null ? safeLocale(ind.eur_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—",
      subtitle: "BNA · Câmbio de Referência",
      showWindowTag: true,
      series: hist?.eur_aoa,
      fallbackDelta: 0,
      seed: 3,
    },
  ];

  const railStreamItems: RightRailItem[] = (() => {
    if (railMode === "indicators") return unifiedIndicatorItems;
    if (railMode === "news") {
      if (newsItems.length > 0) {
        return newsItems.map((n) => ({ kind: "news" as const, id: `news-${n.id}`, item: n }));
      }
      return unifiedIndicatorItems;
    }
    // Modo Híbrido A+B ("mixed"): intercala indicadores ao vivo com notícias de mercados (Angola, SADC, África, Mundo)
    if (newsItems.length === 0) return unifiedIndicatorItems;
    const out: RightRailItem[] = [];
    const maxLen = Math.max(unifiedIndicatorItems.length, Math.min(newsItems.length, 8));
    for (let i = 0; i < maxLen; i += 1) {
      if (i < unifiedIndicatorItems.length) out.push(unifiedIndicatorItems[i]);
      if (i < newsItems.length) out.push({ kind: "news", id: `mix-news-${newsItems[i].id}`, item: newsItems[i] });
    }
    return out;
  })();

  // Duração de 25s para o ciclo vertical (escala suavemente conforme o número de cards)
  const verticalScrollDurationSec = Math.max(25, Math.round(railStreamItems.length * 4.2));

  const commodities = ind?.commodities ?? [];
  const resolveAssetCategory = (c: { key: string; category?: AssetCategory }): AssetCategory =>
    c.category ?? (ENERGY_KEYS.has(c.key) ? "energy" : MINERAL_KEYS.has(c.key) ? "minerals" : "commodities");
  const energyGroup = useMemo(
    () => commodities.filter((c) => resolveAssetCategory(c) === "energy"),
    [commodities],
  );
  const commoditiesGroup = useMemo(
    () => commodities.filter((c) => resolveAssetCategory(c) === "commodities"),
    [commodities],
  );
  const mineralsGroup = useMemo(
    () => commodities.filter((c) => resolveAssetCategory(c) === "minerals"),
    [commodities],
  );
  const activeAssetGroup =
    assetCategory === "energy" && energyGroup.length > 0
      ? energyGroup
      : assetCategory === "commodities" && commoditiesGroup.length > 0
        ? commoditiesGroup
        : assetCategory === "minerals" && mineralsGroup.length > 0
          ? mineralsGroup
          : commodities;
  const tickerDurationSec = tickerSpeed === "1" ? 32 : 64;

  const tickerEntries: Array<{
    key: string;
    label: string;
    value: string;
    delta?: number | null;
  }> = [
    {
      key: "ivab-ao",
      label: "iVAB-AO",
      value: ind?.ivab_ao?.value != null ? safeLocale(ind.ivab_ao.value, intlLocale, { maximumFractionDigits: 2 }) : "—",
      delta: ind?.ivab_ao?.change_1d_pct,
    },
    ...(commodities.length > 0
      ? commodities.map((c) => ({
          key: `comm-${c.key}`,
          label: (locale === "en" ? c.label_en : c.label_pt).toUpperCase(),
          value: c.price != null ? `$${safeFixed(c.price, 2)}` : "— (OTC)",
          delta: c.change_pct,
        }))
      : [
          {
            key: "brent",
            label: "BRENT",
            value: ind?.brent?.price != null ? `$${safeFixed(ind.brent.price, 2)}` : "—",
            delta: ind?.brent?.change_pct,
          },
        ]),
    {
      key: "usd-aoa",
      label: "USD/AOA",
      value: ind?.usd_aoa != null ? safeLocale(ind.usd_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—",
      delta: null,
    },
    {
      key: "eur-aoa",
      label: "EUR/AOA",
      value: ind?.eur_aoa != null ? safeLocale(ind.eur_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—",
      delta: null,
    },
    {
      key: "infl-ao",
      label: "INFL. AO",
      value: ind?.ao_inflation_pct != null ? `${safeFixed(ind.ao_inflation_pct, 1)}%` : "—",
      delta: null,
    },
    {
      key: "bt-91d",
      label: "BT-91D",
      value: ind?.ao_bt_91d_pct != null ? `${safeFixed(ind.ao_bt_91d_pct, 2)}%` : "—",
      delta: null,
    },
    {
      key: "ivab-sadc",
      label: "iVAB-SADC",
      value: ind?.ivab_sadc?.value != null ? safeLocale(ind.ivab_sadc.value, intlLocale, { maximumFractionDigits: 2 }) : "—",
      delta: ind?.ivab_sadc?.change_1d_pct,
    },
  ];

  return (
    <div
      className={
        isBroadcast
          ? "fixed inset-0 z-50 flex flex-col overflow-hidden text-[#F3F6F4]"
          : "relative min-h-screen text-[#F3F6F4]"
      }
    >
      <MorningCallAmbientDepth />

      {/* Foreground Broadcast Stack */}
      <div className="relative z-10 flex min-h-screen flex-col">
        {/* Top Broadcast Header — Liquid Glass 2.0 Dark Emerald */}
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.10] bg-[#06100C]/70 px-4 py-3 backdrop-blur-2xl sm:px-6">
          <div className="flex items-center gap-3">
            {!isBroadcast ? (
              <Link
                href="/mercados"
                className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-white/[0.12] bg-white/[0.06] text-[#F3F6F4] transition-colors hover:bg-white/[0.12]"
                aria-label={tri(locale, "Voltar aos Mercados", "Back to Markets", "Retour aux Marchés")}
              >
                <ArrowLeft className="h-4 w-4" />
              </Link>
            ) : null}
            <div>
              <div className="flex items-center gap-2.5">
                <span className="font-display text-base font-extrabold tracking-[-0.02em] text-white">
                  Viabiliza+Markets
                </span>
                <span className="h-4 w-px bg-white/15" />
                <span className="font-display text-[11px] font-bold uppercase tracking-[0.16em] text-[#6EE7B7]">
                  Morning Call Original
                </span>
              </div>
              <p className="text-[11px] text-[#9BB0A8]">
                {tri(locale, "Estúdio Institucional · Angola & SADC", "Institutional Broadcast · Angola & SADC", "Studio Institutionnel · Angola & SADC")}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div
              className={`inline-flex items-center gap-2 rounded-xl border px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider ${
                wat.isLive
                  ? "border-rose-500/40 bg-rose-950/60 text-rose-200"
                  : "border-[#059669]/35 bg-[#047857]/20 text-[#A7F3D0]"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${wat.isLive ? "bg-rose-400" : "bg-[#6EE7B7]"}`} />
              {wat.isLive
                ? tri(locale, "EM DIRECTO · 08:00–09:15 WAT", "LIVE · 08:00–09:15 WAT", "EN DIRECT · 08:00–09:15 WAT")
                : tri(locale, "DIAS ÚTEIS · 08:00–09:15 WAT", "WEEKDAYS · 08:00–09:15 WAT", "JOURS OUVRABLES · 08:00–09:15 WAT")}
            </div>

            <span className="hidden rounded-xl border border-white/[0.10] bg-white/[0.06] px-2.5 py-1 font-mono text-[11px] font-semibold tabular-nums text-[#E2ECE7] sm:inline">
              {wat.dateLabel} · {wat.clock}
            </span>

            {!isBroadcast ? (
              <>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => void loadSnapshot()}
                  disabled={loading}
                  className="border-white/[0.12] bg-white/[0.06] text-white hover:bg-white/[0.12]"
                >
                  <ArrowsClockwise className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                </Button>
                <Link
                  href="/bolsa/industrias"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-1.5 text-xs font-semibold text-[#F3F6F4] transition-colors hover:bg-white/[0.12]"
                >
                  {tri(locale, "Índice Indústrias (08h47)", "Industries Index (08:47)", "Indice Industries (08h47)")}
                </Link>
                <Link
                  href="/bolsa/morning-call?broadcast=1"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#059669]"
                >
                  <ArrowsOutSimple className="h-3.5 w-3.5" weight="bold" />
                  {tri(locale, "Modo OBS 16:9", "OBS 16:9 Mode", "Mode OBS 16:9")}
                </Link>
              </>
            ) : null}
          </div>
        </header>

        {/* Main Broadcast Stage — Left/Center HMI Stage + Right Infinite Vertical Live Rail */}
        <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col items-center justify-center px-4 py-6 sm:px-6">
          <div className="grid w-full items-center gap-6 lg:grid-cols-12">
            {/* Left / Center Broadcast Stage (HMI Emerald Sweep Clock + Console + Presenter Space) */}
            <div className="flex flex-col items-center text-center lg:col-span-7">
              <p className="font-display text-[11px] font-bold uppercase tracking-[0.22em] text-[#6EE7B7]">
                {tri(
                  locale,
                  "O MERCADO ANGOLANO & SADC, ANTES DA ABERTURA",
                  "ANGOLAN & SADC MARKETS, BEFORE THE BELL",
                  "LES MARCHÉS ANGOLAIS & SADC, AVANT L'OUVERTURE",
                )}
              </p>

              {wat.isLive && liveEmbedId ? (
                <div className="va-mc-liquid-card mt-5 aspect-video w-full overflow-hidden p-1.5">
                  <iframe
                    src={`https://www.youtube-nocookie.com/embed/${liveEmbedId}?autoplay=0&rel=0`}
                    title="Viabiliza+Markets Morning Call Original Live"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                    className="h-full w-full rounded-xl"
                  />
                </div>
              ) : (
                <div className="mt-5">
                  <MorningCallHmiClock
                    countdownText={wat.countdownText}
                    isLive={wat.isLive}
                    label={
                      wat.isLive
                        ? tri(locale, "SESSÃO EM DIRECTO", "LIVE SESSION", "EN DIRECT")
                        : tri(locale, "PRÓXIMA ABERTURA", "NEXT BELL IN", "PROCHAINE OUVERTURE")
                    }
                  />
                </div>
              )}

              {/* Chapters Strip */}
              <div className="mt-6 flex flex-wrap items-center justify-center gap-1.5">
                {chapters.map((ch) => (
                  <span
                    key={ch}
                    className="rounded-lg border border-white/[0.10] bg-white/[0.05] px-2.5 py-1 text-[11px] font-medium text-[#D6E3DD] backdrop-blur-md"
                  >
                    {ch}
                  </span>
                ))}
              </div>

              {goingLiveCue ? (
                <div className="mt-4 inline-flex items-center gap-2 rounded-xl border border-[#6EE7B7]/45 bg-[#047857]/30 px-4 py-1.5 text-xs font-bold uppercase tracking-wider text-[#ECFDF5] backdrop-blur-md">
                  <Broadcast className="h-4 w-4 text-[#6EE7B7]" weight="duotone" />
                  {tri(
                    locale,
                    "NO AR · GRÁFICOS, NOTÍCIAS & CONVIDADOS",
                    "ON AIR · CHARTS, NEWS & GUESTS",
                    "À L'ANTENNE · GRAPHIQUES & INVITÉS",
                  )}
                </div>
              ) : null}

              {/* Liquid Glass Broadcast Audio Console + Social Links */}
              {!isBroadcast ? (
                <>
                  <div className="va-mc-liquid-card mt-5 flex w-full flex-wrap items-center justify-center gap-2 px-3 py-2.5 text-xs">
                    <button
                      type="button"
                      onClick={() => void toggleTheme()}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition-colors ${
                        themePlaying
                          ? "bg-[#6EE7B7] text-[#04140E]"
                          : "border border-white/[0.14] bg-white/[0.07] text-white hover:bg-white/[0.13]"
                      }`}
                    >
                      {themePlaying ? <SpeakerHigh className="h-3.5 w-3.5" weight="duotone" /> : <MusicNotes className="h-3.5 w-3.5" weight="duotone" />}
                      {themePlaying
                        ? tri(locale, "Parar Trilha (M)", "Stop Theme (M)", "Arrêter (M)")
                        : tri(locale, "Trilha de Abertura (M)", "Opening Theme (M)", "Thème (M)")}
                    </button>

                    <button
                      type="button"
                      onClick={triggerGoLive}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-[#047857] px-3 py-1.5 font-semibold text-white transition-colors hover:bg-[#059669]"
                    >
                      <Broadcast className="h-3.5 w-3.5" weight="duotone" />
                      {tri(locale, "Iniciar Emissão (F)", "Go Live (F)", "Démarrer (F)")}
                    </button>

                    <label className="inline-flex items-center gap-1.5 px-1 text-[11px] text-[#9BB0A8]">
                      {themeVolume <= 0.01 ? <SpeakerSlash className="h-3.5 w-3.5" /> : <SpeakerHigh className="h-3.5 w-3.5" />}
                      <input
                        type="range"
                        min={0}
                        max={1}
                        step={0.05}
                        value={themeVolume}
                        onChange={(e) => {
                          const v = Number(e.target.value);
                          setThemeVolume(v);
                          audioRef.current?.setVolume(v);
                        }}
                        aria-label={tri(locale, "Volume da trilha sonora", "Theme volume", "Volume du thème")}
                        className="h-1.5 w-16 accent-[#059669]"
                      />
                    </label>

                    <div className="inline-flex items-center gap-1 rounded-lg border border-white/[0.12] bg-white/[0.05] p-0.5 text-[10px] font-semibold">
                      <span className="px-1.5 text-[#8FA89E]">Ticker</span>
                      {(["0.5", "1"] as const).map((sp) => (
                        <button
                          key={sp}
                          type="button"
                          onClick={() => setTickerSpeed(sp)}
                          className={`rounded-md px-2 py-0.5 transition-colors ${
                            tickerSpeed === sp ? "bg-[#047857] text-white" : "text-[#B4BEB9] hover:text-white"
                          }`}
                        >
                          {sp}x
                        </button>
                      ))}
                    </div>

                    <div className="inline-flex items-center gap-1 rounded-lg border border-white/[0.12] bg-white/[0.05] p-0.5 text-[10px] font-semibold">
                      <span className="px-1.5 text-[#8FA89E]">{historyPinned ? "Fixo" : "Auto 60s"}</span>
                      {HISTORY_WINDOWS.map((win, idx) => (
                        <button
                          key={win}
                          type="button"
                          onClick={() => {
                            if (historyWindowIdx === idx && historyPinned) {
                              setHistoryPinned(false);
                            } else {
                              setHistoryWindowIdx(idx);
                              setHistoryPinned(true);
                            }
                          }}
                          title={tri(locale, "Clique para fixar; clique novamente para Auto 60s", "Click to pin; click again for Auto 60s", "Cliquer pour fixer")}
                          className={`rounded-md px-2 py-0.5 transition-colors ${
                            historyWindow === win ? "bg-[#047857] text-white" : "text-[#B4BEB9] hover:text-white"
                          }`}
                        >
                          {win}
                        </button>
                      ))}
                      <button
                        type="button"
                        onClick={() => setReplayTick((prev) => prev + 1)}
                        title={tri(locale, "Repetir animação dos gráficos agora (automático a cada 12s)", "Replay sparklines now (auto every 12s)", "Rejouer les graphiques")}
                        className="inline-flex items-center gap-1 rounded-md border border-white/[0.10] bg-white/[0.06] px-2 py-0.5 text-[#A7F3D0] transition-colors hover:bg-white/[0.14] hover:text-white"
                      >
                        <ArrowsClockwise className="h-3 w-3" />
                        Replay
                      </button>
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                    {youtubeUrl ? (
                      <a
                        href={youtubeUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.12] bg-white/[0.07] px-3 py-1.5 text-xs font-semibold text-white backdrop-blur-md transition-colors hover:bg-white/[0.14]"
                      >
                        <Play className="h-3.5 w-3.5 text-[#6EE7B7]" weight="fill" />
                        {tri(locale, "Sessões Gravadas (YouTube)", "Recorded Sessions (YouTube)", "Sessions YouTube")}
                      </a>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.10] bg-white/[0.04] px-3 py-1.5 text-xs text-[#8FA89E]">
                        <Television className="h-3.5 w-3.5" weight="duotone" />
                        {tri(locale, "YouTube Live (em configuração)", "YouTube Live (pending)", "YouTube Live")}
                      </span>
                    )}
                    {linkedinUrl ? (
                      <a
                        href={linkedinUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-1.5 text-xs font-medium text-[#E2ECE7] backdrop-blur-md transition-colors hover:bg-white/[0.12]"
                      >
                        LinkedIn <ArrowSquareOut className="h-3 w-3 text-[#8FA89E]" />
                      </a>
                    ) : null}
                    {facebookUrl ? (
                      <a
                        href={facebookUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-1.5 text-xs font-medium text-[#E2ECE7] backdrop-blur-md transition-colors hover:bg-white/[0.12]"
                      >
                        Facebook <ArrowSquareOut className="h-3 w-3 text-[#8FA89E]" />
                      </a>
                    ) : null}
                    <a
                      href={whatsappHref}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#059669]/40 bg-[#047857]/25 px-3 py-1.5 text-xs font-semibold text-[#A7F3D0] backdrop-blur-md transition-colors hover:bg-[#047857]/40"
                    >
                      <WhatsappLogo className="h-3.5 w-3.5" weight="duotone" />
                      {whatsappDisplay}
                    </a>
                  </div>
                </>
              ) : null}
            </div>

            {/* Right Unified Infinite Vertical Stream Rail (Indicators + Market News · Hybrid A+B Auto 25s) */}
            <aside className="flex flex-col lg:col-span-5">
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-[#6EE7B7]" />
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.15em] text-[#A7F3D0]">
                    {railMode === "indicators"
                      ? tri(locale, "INDICADORES AO VIVO", "LIVE INDICATORS", "INDICATEURS EN DIRECT")
                      : railMode === "news"
                        ? tri(locale, "NOTÍCIAS · ANGOLA, SADC & MUNDO", "MARKET NEWS · ANGOLA, SADC & WORLD", "ACTUALITÉS · MARCHÉS")
                        : tri(locale, "MISTO · INDICADORES & NOTÍCIAS", "HYBRID · INDICATORS & NEWS", "MIXTE · INDICATEURS & INFOS")}
                  </span>
                  <span className="font-mono text-[9px] uppercase tracking-[0.12em] text-[#7D968C]">
                    · {railPinned ? tri(locale, "Fixo", "Pinned", "Fixe") : "Auto 25s"}
                  </span>
                </div>

                {!isBroadcast ? (
                  <div className="inline-flex items-center gap-1 rounded-lg border border-white/[0.12] bg-white/[0.05] p-0.5 text-[10px] font-semibold">
                    {(
                      [
                        { id: "mixed" as const, idx: 0, label: tri(locale, "Misto", "Mixed", "Mixte") },
                        { id: "indicators" as const, idx: 1, label: tri(locale, "Indicadores", "Indicators", "Indices") },
                        { id: "news" as const, idx: 2, label: tri(locale, "Notícias", "News", "Infos") },
                      ] as const
                    ).map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => {
                          if (railMode === tab.id && railPinned) {
                            setRailPinned(false);
                          } else {
                            setRailModeIdx(tab.idx);
                            setRailPinned(true);
                          }
                        }}
                        title={tri(locale, "Clique para fixar; clique novamente para Auto 25s", "Click to pin; click again for Auto 25s", "Cliquer pour fixer")}
                        className={`rounded-md px-2 py-0.5 transition-colors ${
                          railMode === tab.id ? "bg-[#047857] text-white" : "text-[#B4BEB9] hover:text-white"
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>

              <div className="va-mc-vertical-viewport h-[470px] w-full lg:h-[520px]">
                <div
                  key={`${railMode}-${railStreamItems.length}`}
                  className="va-mc-vertical-track"
                  style={{ ["--va-vscroll-duration" as string]: `${verticalScrollDurationSec}s` }}
                >
                  {[0, 1].map((dup) => (
                    <div key={dup} className="flex flex-col gap-3 pb-3" aria-hidden={dup === 1}>
                      {railStreamItems.map((entry) => {
                        if (entry.kind === "indicator") {
                          return (
                            <div key={`${dup}-${entry.id}`} className="va-mc-liquid-card p-3.5">
                              <div className="flex items-center justify-between gap-2">
                                <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-[#8FA89E]">
                                  {entry.title}
                                </p>
                                {entry.showWindowTag ? (
                                  <span className="font-mono text-[9px] font-semibold text-[#6EE7B7]">{historyWindow}</span>
                                ) : (
                                  <DeltaPill value={entry.badgeDelta} />
                                )}
                              </div>
                              <div className="mt-1.5 flex items-end justify-between gap-2">
                                <div>
                                  <p
                                    className={
                                      entry.isDisplay
                                        ? "font-display text-lg font-bold text-white"
                                        : "font-mono text-xl font-bold tabular-nums text-white"
                                    }
                                  >
                                    {entry.value}
                                  </p>
                                  <p className="mt-1 text-[10px] text-[#7D968C]">{entry.subtitle}</p>
                                </div>
                                <MiniTrendSparkline
                                  series={entry.series}
                                  windowKey={historyWindow}
                                  delta={entry.fallbackDelta}
                                  seed={entry.seed + dup * 10}
                                  replayTick={replayTick}
                                />
                              </div>
                            </div>
                          );
                        }

                        const n = entry.item;
                        const content = (
                          <div className="va-mc-liquid-card p-3.5 text-left transition-colors hover:border-[#6EE7B7]/35">
                            <div className="flex items-center justify-between gap-2">
                              <div className="flex items-center gap-1.5">
                                <span className="rounded-md border border-[#059669]/40 bg-[#047857]/25 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-wider text-[#A7F3D0]">
                                  {n.region_label}
                                </span>
                                <span className="rounded-md border border-white/[0.12] bg-white/[0.06] px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider text-[#D6E3DD]">
                                  {n.topic}
                                </span>
                              </div>
                              {n.time_label ? (
                                <span className="font-mono text-[9px] tabular-nums text-[#7D968C]">{n.time_label}</span>
                              ) : null}
                            </div>
                            <p className="mt-2 line-clamp-2 text-xs font-semibold leading-snug text-[#F3F6F4]">
                              {n.title}
                            </p>
                            <div className="mt-1.5 flex items-center justify-between gap-2 text-[10px] text-[#8FA89E]">
                              <span className="truncate">{n.source}</span>
                              {!isBroadcast && n.url ? <ArrowSquareOut className="h-3 w-3 shrink-0 text-[#6EE7B7]" /> : null}
                            </div>
                          </div>
                        );

                        if (!isBroadcast && n.url && dup === 0) {
                          return (
                            <a key={`${dup}-${entry.id}`} href={n.url} target="_blank" rel="noreferrer" className="block">
                              {content}
                            </a>
                          );
                        }
                        return <div key={`${dup}-${entry.id}`}>{content}</div>;
                      })}
                    </div>
                  ))}
                </div>
              </div>
            </aside>
          </div>

          {/* Rotating Energy / Agricultural Commodities / Minerals & Metals Strip (Auto 30s) */}
          {commodities.length > 0 ? (
            <div className="mt-6 w-full">
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-[#6EE7B7]" />
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-[#A7F3D0]">
                    {assetCategory === "energy"
                      ? tri(locale, "ENERGIA", "ENERGY", "ÉNERGIE")
                      : assetCategory === "minerals"
                        ? tri(locale, "MINERAIS & METAIS", "MINERALS & METALS", "MINÉRAUX & MÉTAUX")
                        : tri(locale, "COMMODITIES AGRÍCOLAS", "AGRICULTURAL COMMODITIES", "MATIÈRES AGRICOLES")}
                  </span>
                  <span className="font-mono text-[9px] uppercase tracking-[0.12em] text-[#7D968C]">
                    · {categoryPinned ? tri(locale, "Fixo", "Pinned", "Fixe") : "Auto 30s"}
                  </span>
                </div>

                {!isBroadcast ? (
                  <div className="inline-flex items-center gap-1 rounded-lg border border-white/[0.12] bg-white/[0.05] p-0.5 text-[10px] font-semibold">
                    {(
                      [
                        { id: "energy" as const, idx: 0, label: tri(locale, "Energia", "Energy", "Énergie") },
                        { id: "commodities" as const, idx: 1, label: tri(locale, "Commodities", "Commodities", "Matières") },
                        { id: "minerals" as const, idx: 2, label: tri(locale, "Minerais", "Minerals", "Minéraux") },
                      ] as const
                    ).map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => {
                          if (assetCategory === tab.id && categoryPinned) {
                            setCategoryPinned(false);
                          } else {
                            setAssetCategoryIdx(tab.idx);
                            setCategoryPinned(true);
                          }
                        }}
                        title={tri(locale, "Clique para fixar; clique novamente para Auto 30s", "Click to pin; click again for Auto 30s", "Cliquer pour fixer")}
                        className={`rounded-md px-2.5 py-0.5 transition-colors ${
                          assetCategory === tab.id ? "bg-[#047857] text-white" : "text-[#B4BEB9] hover:text-white"
                        }`}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>

              <div
                key={assetCategory}
                className="grid w-full grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6 animate-in fade-in duration-500"
              >
                {activeAssetGroup.map((c) => {
                  const lbl = locale === "en" ? c.label_en : c.label_pt;
                  return (
                    <div
                      key={c.key}
                      className={`va-mc-liquid-card px-3 py-2.5 transition-colors ${
                        tickPulse && c.price != null ? "border-[#6EE7B7]/45" : ""
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-[#9BB0A8]">{lbl}</span>
                        <span className="font-mono text-[9px] text-[#7D968C]">{c.price != null ? c.unit : "OTC"}</span>
                      </div>
                      <div className="mt-1 flex items-baseline justify-between gap-1">
                        <p className="font-mono text-sm font-bold tabular-nums text-white">
                          {c.price != null ? `$${safeFixed(c.price, 2)}` : "—"}
                        </p>
                        <DeltaPill value={c.change_pct} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : null}
        </main>

        {/* Bottom Episode Strip */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/[0.10] bg-[#06100C]/75 px-4 py-2 text-xs backdrop-blur-2xl sm:px-6">
          <span className="font-display font-semibold text-[#E2ECE7]">
            {featuredEpisode
              ? `EP. ${featuredEpisode.episode_number} — ${featuredEpisode.title}`
              : `Viabiliza+Markets Morning Call Original · ${tri(locale, "Análise Diária de Mercados, Câmbio e Dívida Pública", "Daily Markets, FX & Sovereign Debt Briefing", "Briefing Quotidien Marchés, Change & Dette")}`}
          </span>
          <span className="font-mono text-[11px] tabular-nums text-[#8FA89E]">
            {featuredEpisode?.air_date ?? snapshot?.session.air_date ?? wat.dateLabel} · {snapshot?.data_governance.policy ?? "VFTA-DQ-001"}
          </span>
        </div>

        {/* Bottom Live Marquee Ticker (Bloomberg-style Green ▲ / Red ▼ Directional Triangles) */}
        <footer className="flex items-center gap-2 overflow-hidden border-t border-white/[0.08] bg-[#030806]/95 py-2 pl-3 pr-4 text-[11px] text-[#D6E3DD]">
          <div className="relative flex-1 overflow-hidden">
            <div
              className="va-ticker-track font-mono tabular-nums text-[#D6E3DD]"
              style={{ animationDuration: `${tickerDurationSec}s` }}
            >
              {[0, 1].map((dup) => (
                <div key={dup} className="flex shrink-0 items-center gap-6 pr-6" aria-hidden={dup === 1}>
                  {tickerEntries.map((item) => {
                    const hasDelta = item.delta !== null && item.delta !== undefined && Number.isFinite(item.delta);
                    const up = hasDelta && (item.delta as number) > 0;
                    const down = hasDelta && (item.delta as number) < 0;
                    return (
                      <span key={`${dup}-${item.key}`} className="inline-flex items-center gap-1.5 whitespace-nowrap">
                        <span className="font-semibold text-[#8FA89E]">{item.label}</span>
                        <span className="font-bold text-white">{item.value}</span>
                        {up ? (
                          <span className="inline-flex items-center gap-0.5 font-bold text-emerald-400">
                            <span aria-hidden className="text-[10px]">▲</span>+{safeFixed(item.delta as number, 2)}%
                          </span>
                        ) : down ? (
                          <span className="inline-flex items-center gap-0.5 font-bold text-red-400">
                            <span aria-hidden className="text-[10px]">▼</span>{safeFixed(item.delta as number, 2)}%
                          </span>
                        ) : null}
                      </span>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
          <div className="z-10 shrink-0 whitespace-nowrap rounded-md bg-[#047857] px-2.5 py-0.5 font-mono text-[10px] font-semibold text-white">
            viabiliza-africa.com · {whatsappDisplay}
          </div>
        </footer>

        {/* Recorded YouTube Episodes Library (hidden in OBS mode) */}
        {!isBroadcast ? (
          <section className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
            <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-white/[0.10] pb-3">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#6EE7B7]">
                  {tri(locale, "Biblioteca de Sessões Gravadas", "Recorded Sessions Library", "Bibliothèque des Sessions Enregistrées")}
                </p>
                <h2 className="mt-1 font-display text-xl font-bold text-white">
                  {tri(locale, "Episódios do Morning Call Original", "Morning Call Original Episodes", "Épisodes Morning Call Original")}
                </h2>
              </div>
              {youtubeUrl ? (
                <a
                  href={youtubeUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-white/[0.12] bg-white/[0.06] px-3 py-1.5 text-xs font-semibold text-white backdrop-blur-md transition-colors hover:bg-white/[0.12]"
                >
                  {tri(locale, "Ver canal completo no YouTube", "View full YouTube channel", "Voir la chaîne YouTube")}
                  <ArrowSquareOut className="h-3.5 w-3.5 text-[#8FA89E]" />
                </a>
              ) : null}
            </div>

            {featuredEpisode ? (
              <div className="va-mc-liquid-card mb-6 flex flex-wrap items-center justify-between gap-4 p-5">
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2 text-[11px]">
                    <span className="rounded-lg bg-[#047857]/30 px-2.5 py-0.5 font-bold uppercase tracking-wider text-[#A7F3D0]">
                      {featuredEpisode.status === "live"
                        ? tri(locale, "EM DIRECTO AGORA", "LIVE NOW", "EN DIRECT")
                        : tri(locale, "EMISSÃO EM DESTAQUE", "FEATURED EPISODE", "ÉPISODE À LA UNE")}
                    </span>
                    <span className="font-mono text-[#9BB0A8] tabular-nums">
                      EP. {featuredEpisode.episode_number} · {featuredEpisode.air_date}
                    </span>
                    {featuredEpisode.duration_minutes ? (
                      <span className="font-mono text-[#7D968C] tabular-nums">{featuredEpisode.duration_minutes} min</span>
                    ) : null}
                  </div>
                  <h3 className="font-display text-lg font-bold text-white">{featuredEpisode.title}</h3>
                  {featuredEpisode.summary ? (
                    <p className="max-w-3xl text-xs text-[#9BB0A8]">{featuredEpisode.summary}</p>
                  ) : null}
                </div>
                {featuredEmbedId ? (
                  <Button
                    size="sm"
                    onClick={() => setSelectedEpisode(featuredEpisode)}
                    className="bg-[#047857] text-white hover:bg-[#059669]"
                  >
                    <Play className="h-3.5 w-3.5" weight="fill" />
                    {tri(locale, "Assistir agora", "Watch now", "Regarder")}
                  </Button>
                ) : null}
              </div>
            ) : null}

            {episodes.length === 0 ? (
              <div className="va-mc-liquid-card px-6 py-10 text-center text-sm text-[#9BB0A8]">
                {snapshot?.episodes_migration_required
                  ? tri(
                      locale,
                      "A biblioteca de episódios será activada assim que a migração 077_morning_call_episodes.sql for executada no Supabase.",
                      "The episodes library activates once migration 077_morning_call_episodes.sql is applied in Supabase.",
                      "La bibliothèque sera activée après l'exécution de la migration 077_morning_call_episodes.sql dans Supabase.",
                    )
                  : tri(
                      locale,
                      "Os próximos episódios gravados do Morning Call Original (08:00–09:15 WAT) serão publicados aqui.",
                      "Upcoming recorded Morning Call Original episodes (08:00–09:15 WAT) will appear here.",
                      "Les prochains épisodes enregistrés du Morning Call Original (08:00–09:15 WAT) seront publiés ici.",
                    )}
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {episodes.map((ep) => {
                  const vid = extractSafeYoutubeEmbedId(ep.youtube_video_id || ep.youtube_url || null);
                  return (
                    <article key={ep.id} className="va-mc-liquid-card flex flex-col justify-between p-4">
                      <div>
                        <div className="flex items-center justify-between gap-2 text-[11px]">
                          <span className="rounded-md bg-[#047857]/30 px-2 py-0.5 font-mono font-bold text-[#A7F3D0] tabular-nums">
                            EP. {ep.episode_number}
                          </span>
                          <span className="font-mono text-[#8FA89E]">{ep.air_date}</span>
                        </div>
                        <h3 className="mt-2.5 font-display text-sm font-bold leading-snug text-white">{ep.title}</h3>
                        {ep.summary ? (
                          <p className="mt-1.5 line-clamp-2 text-xs text-[#9BB0A8]">{ep.summary}</p>
                        ) : null}
                      </div>
                      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-white/[0.08] pt-3">
                        {vid ? (
                          <Button
                            size="sm"
                            onClick={() => setSelectedEpisode(ep)}
                            className="bg-[#047857] text-white hover:bg-[#059669]"
                          >
                            <Play className="h-3.5 w-3.5" weight="fill" />
                            {tri(locale, "Assistir", "Watch", "Regarder")}
                          </Button>
                        ) : ep.youtube_url ? (
                          <a
                            href={ep.youtube_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 rounded-lg bg-[#047857] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#059669]"
                          >
                            <Play className="h-3.5 w-3.5" weight="fill" /> YouTube
                          </a>
                        ) : null}
                        {ep.duration_minutes ? (
                          <span className="font-mono text-[11px] text-[#8FA89E] tabular-nums">{ep.duration_minutes} min</span>
                        ) : null}
                        {ep.linkedin_post_url ? (
                          <a
                            href={ep.linkedin_post_url}
                            target="_blank"
                            rel="noreferrer"
                            className="ml-auto text-[11px] font-semibold text-[#6EE7B7] hover:underline"
                          >
                            LinkedIn
                          </a>
                        ) : null}
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        ) : null}
      </div>

      {/* Safe YouTube Embed Modal */}
      {selectedEpisode && selectedEmbedId ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-md"
          role="dialog"
          aria-modal="true"
          onClick={() => setSelectedEpisode(null)}
        >
          <div
            className="va-mc-liquid-card w-full max-w-4xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/[0.10] px-4 py-3">
              <div>
                <p className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#6EE7B7]">
                  EP. {selectedEpisode.episode_number} · {selectedEpisode.air_date}
                </p>
                <h3 className="font-display text-sm font-bold text-white">{selectedEpisode.title}</h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedEpisode(null)}
                className="rounded-lg border border-white/[0.14] bg-white/[0.06] p-1.5 text-white hover:bg-white/[0.14]"
                aria-label={tri(locale, "Fechar", "Close", "Fermer")}
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="aspect-video w-full bg-black">
              <iframe
                src={`https://www.youtube-nocookie.com/embed/${selectedEmbedId}?autoplay=0&rel=0`}
                title={selectedEpisode.title}
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
                className="h-full w-full"
              />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
