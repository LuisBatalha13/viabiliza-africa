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
} from "@phosphor-icons/react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { MorningCallHmiClock } from "@/features/markets/components/morning-call-hmi-clock";
import { MorningCallEpisodesSection } from "@/features/markets/components/morning-call-episodes-section";
import {
  DeltaPill,
  MiniTrendSparkline,
  MorningCallAmbientDepth,
} from "@/features/markets/components/morning-call-visuals";
import {
  ASSET_CATEGORIES,
  ASSET_CATEGORY_MS,
  DEFAULT_CHAPTERS,
  ENERGY_KEYS,
  HISTORY_WINDOWS,
  HISTORY_WINDOW_MS,
  MINERAL_KEYS,
  RAIL_MODE_MS,
  RIGHT_RAIL_MODES,
  SPARK_REPLAY_MS,
  computeClientWatState,
  computeWindowDelta,
  extractSafeYoutubeEmbedId,
  sliceHistoryWindow,
  type AssetCategory,
  type HistoryWindow,
  type RightRailMode,
} from "@/features/markets/lib/morning-call-helpers";
import { createMorningCallThemeEngine, type MorningCallAudioController } from "@/features/markets/lib/morning-call-audio";
import { marketsApi } from "@/lib/api/markets-api";
import type { MorningCallEpisode, MorningCallNewsItem, MorningCallSnapshot } from "@/lib/types/markets";
import { safeFixed, safeLocale } from "@/lib/utils/number-format";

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

        {/* Recorded YouTube Episodes Library & Modal (hidden in OBS mode) */}
        {!isBroadcast ? (
          <MorningCallEpisodesSection
            locale={locale}
            youtubeUrl={youtubeUrl}
            featuredEpisode={featuredEpisode}
            featuredEmbedId={featuredEmbedId}
            episodes={episodes}
            episodesMigrationRequired={snapshot?.episodes_migration_required}
            selectedEpisode={selectedEpisode}
            selectedEmbedId={selectedEmbedId}
            onSelectEpisode={setSelectedEpisode}
          />
        ) : null}
      </div>
    </div>
  );
}
