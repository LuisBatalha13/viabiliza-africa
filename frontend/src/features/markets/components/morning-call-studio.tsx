"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ArrowLeft, ExternalLink, Maximize2, MessageCircle, Music, Play, Radio, RefreshCw, Tv, Volume2, VolumeX, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { createMorningCallThemeEngine, type MorningCallAudioController } from "@/features/markets/lib/morning-call-audio";
import { marketsApi } from "@/lib/api/markets-api";
import type { MorningCallEpisode, MorningCallSnapshot } from "@/lib/types/markets";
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
  // Africa/Luanda (WAT) = UTC+1 fixed (no DST)
  const watMs = nowMs + 3600_000;
  const wat = new Date(watMs);
  const wd = wat.getUTCDay(); // 0=Sun .. 6=Sat
  const isWeekday = wd >= 1 && wd <= 5;
  const curMin = wat.getUTCHours() * 60 + wat.getUTCMinutes();
  const startMin = 8 * 60;      // 08:00 WAT
  const endMin = 9 * 60 + 15;   // 09:15 WAT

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
  const cls = pos ? "text-[#34D399]" : neg ? "text-rose-400" : "text-slate-300";
  const sign = pos ? "+" : "";
  return <span className={`font-semibold tabular-nums ${cls}`}>({sign}{safeFixed(value, 2)}%)</span>;
}

function SidePattern() {
  return (
    <div
      aria-hidden
      className="pointer-events-none hidden w-10 shrink-0 border-x border-[#C6A43F]/20 opacity-45 xl:block"
      style={{
        backgroundImage:
          "repeating-linear-gradient(45deg, rgba(198,164,63,0.22) 0, rgba(198,164,63,0.22) 2px, transparent 2px, transparent 14px), repeating-linear-gradient(-45deg, rgba(198,164,63,0.16) 0, rgba(198,164,63,0.16) 2px, transparent 2px, transparent 14px)",
      }}
    />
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
  const audioRef = useRef<MorningCallAudioController | null>(null);
  const cueTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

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
      // Keep previous real data; never fabricate synthetic fallback values (VFTA-DQ-001)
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

  const commodities = ind?.commodities ?? [];
  const tickerDurationSec = tickerSpeed === "1" ? 32 : 64;

  const commodityTickerItems = commodities.map((c) => {
    const lbl = locale === "en" ? c.label_en : c.label_pt;
    if (c.price == null) return `${lbl}: — (OTC)`;
    const chg = c.change_pct != null ? ` (${c.change_pct > 0 ? "+" : ""}${safeFixed(c.change_pct, 2)}%)` : "";
    return `${lbl}: $${safeFixed(c.price, 2)}${chg}`;
  });

  const tickerItems = [
    `iVAB-AO: ${ind?.ivab_ao?.value != null ? safeLocale(ind.ivab_ao.value, intlLocale, { maximumFractionDigits: 2 }) : "—"}`,
    ...(commodityTickerItems.length > 0
      ? commodityTickerItems
      : [`BRENT: ${ind?.brent?.price != null ? `$${safeFixed(ind.brent.price, 2)}` : "—"}`]),
    `USD/AOA: ${ind?.usd_aoa != null ? safeLocale(ind.usd_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}`,
    `EUR/AOA: ${ind?.eur_aoa != null ? safeLocale(ind.eur_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}`,
    `INFL. AO: ${ind?.ao_inflation_pct != null ? `${safeFixed(ind.ao_inflation_pct, 1)}%` : "—"}`,
    `BT-91D: ${ind?.ao_bt_91d_pct != null ? `${safeFixed(ind.ao_bt_91d_pct, 2)}%` : "—"}`,
    `iVAB-SADC: ${ind?.ivab_sadc?.value != null ? safeLocale(ind.ivab_sadc.value, intlLocale, { maximumFractionDigits: 2 }) : "—"}`,
  ];

  return (
    <div
      className={
        isBroadcast
          ? "fixed inset-0 z-50 flex flex-col overflow-hidden bg-[#07162c] text-white"
          : "min-h-screen bg-[#07162c] text-white"
      }
    >
      {/* Top Broadcast Header */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#C6A43F]/40 bg-[#0a1d3a] px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          {!isBroadcast ? (
            <Link
              href="/mercados"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-white/15 bg-white/5 text-slate-200 transition-colors hover:bg-white/10"
              aria-label={tri(locale, "Voltar aos Mercados", "Back to Markets", "Retour aux Marchés")}
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
          ) : null}
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-white">Viabiliza+Markets</span>
              <span className="h-4 w-px bg-[#C6A43F]/50" />
              <span className="text-xs font-bold uppercase tracking-[0.18em] text-[#E6C86E]">
                Morning Call Original
              </span>
            </div>
            <p className="text-[11px] text-slate-300">
              {tri(locale, "Plataforma Viabiliza+Africa · Angola & SADC", "Viabiliza+Africa Platform · Angola & SADC", "Plateforme Viabiliza+Africa · Angola & SADC")}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <div className="inline-flex items-center gap-2 rounded-full border border-rose-500/60 bg-rose-950/70 px-3 py-1 font-semibold uppercase tracking-wider text-rose-100">
            <span className={`h-2 w-2 rounded-full ${wat.isLive ? "bg-rose-500" : "bg-amber-400"}`} />
            {wat.isLive
              ? tri(locale, "EM DIRECTO · 08:00–09:15 WAT", "LIVE · 08:00–09:15 WAT", "EN DIRECT · 08:00–09:15 WAT")
              : tri(locale, "DIAS ÚTEIS · 08:00–09:15 WAT", "WEEKDAYS · 08:00–09:15 WAT", "JOURS OUVRABLES · 08:00–09:15 WAT")}
          </div>
          <span className="hidden font-mono tabular-nums text-slate-200 sm:inline">
            {wat.dateLabel} · {wat.clock}
          </span>
          {!isBroadcast ? (
            <>
              <Button
                size="sm"
                variant="outline"
                onClick={() => void loadSnapshot()}
                disabled={loading}
                className="border-white/20 bg-white/5 text-white hover:bg-white/10"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              </Button>
              <Link
                href="/bolsa/industrias"
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-white/10"
              >
                {tri(locale, "Índice Indústrias (08h47)", "Industries Index (08:47)", "Indice Industries (08h47)")}
              </Link>
              <Link
                href="/bolsa/morning-call?broadcast=1"
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#C6A43F]/60 bg-[#C6A43F]/15 px-3 py-1.5 text-xs font-semibold text-[#F4E3A1] transition-colors hover:bg-[#C6A43F]/25"
              >
                <Maximize2 className="h-3.5 w-3.5" />
                {tri(locale, "Modo OBS 16:9", "OBS 16:9 Mode", "Mode OBS 16:9")}
              </Link>
            </>
          ) : null}
        </div>
      </header>

      {/* Main Broadcast Canvas */}
      <div className="relative flex flex-1 overflow-hidden">
        <SidePattern />

        <main
          className="relative flex flex-1 flex-col items-center justify-center px-4 py-8 sm:px-8"
          style={{
            backgroundImage:
              "radial-gradient(circle at 50% 45%, rgba(16, 185, 129, 0.12), transparent 55%), linear-gradient(rgba(198,164,63,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(198,164,63,0.06) 1px, transparent 1px)",
            backgroundSize: "100% 100%, 48px 48px, 48px 48px",
          }}
        >
          <div className="grid w-full max-w-6xl items-center gap-6 lg:grid-cols-12">
            {/* Left 3 Indicator Cards */}
            <div className="space-y-3 lg:col-span-3">
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">• BRENT OIL (BZ=F)</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.brent?.price != null ? `$${safeFixed(ind.brent.price, 2)}` : "—"}{" "}
                  <span className="text-xs"><DeltaPill value={ind?.brent?.change_pct} /></span>
                </p>
                <p className="mt-0.5 text-[10px] text-slate-400">
                  {ind?.brent ? "Yahoo Finance · Delayed 15m" : tri(locale, "Feed indisponível (VFTA-DQ-001)", "Feed unavailable", "Flux indisponible")}
                </p>
              </div>
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">• USD / AOA</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.usd_aoa != null ? safeLocale(ind.usd_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}
                </p>
              </div>
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">• EUR / AOA</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.eur_aoa != null ? safeLocale(ind.eur_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}
                </p>
              </div>
            </div>

            {/* Center Countdown / Live Player */}
            <div className="flex flex-col items-center text-center lg:col-span-6">
              <p className="text-xs font-bold uppercase tracking-[0.22em] text-[#E6C86E]">
                {tri(
                  locale,
                  "O MERCADO ANGOLANO & SADC, ANTES DA ABERTURA",
                  "ANGOLAN & SADC MARKETS, BEFORE THE BELL",
                  "LES MARCHÉS ANGOLAIS & SADC, AVANT L'OUVERTURE",
                )}
              </p>

              {wat.isLive && liveEmbedId ? (
                <div className="mt-4 aspect-video w-full overflow-hidden rounded-2xl border border-[#C6A43F]/50 bg-black shadow-2xl">
                  <iframe
                    src={`https://www.youtube-nocookie.com/embed/${liveEmbedId}?autoplay=0&rel=0`}
                    title="Viabiliza+Markets Morning Call Original Live"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                    className="h-full w-full"
                  />
                </div>
              ) : (
                <div className="relative mt-5 flex h-56 w-56 flex-col items-center justify-center rounded-full border-2 border-[#C6A43F]/70 bg-[#081931]/90 shadow-2xl sm:h-64 sm:w-64">
                  <div className="pointer-events-none absolute inset-2 rounded-full border border-dashed border-[#C6A43F]/40" />
                  <p className="text-xs font-medium text-slate-200">
                    {wat.isLive
                      ? tri(locale, "Sessão em directo", "Live session", "Session en direct")
                      : tri(locale, "Começa em", "Starts in", "Démarre dans")}
                  </p>
                  {wat.isLive ? (
                    <div className="mt-2 flex flex-col items-center gap-1.5">
                      <Radio className="h-10 w-10 text-rose-400" />
                      <span className="text-xl font-bold tracking-wider text-white">EM DIRECTO</span>
                    </div>
                  ) : (
                    <p className="mt-1 font-mono text-4xl font-extrabold tracking-tight tabular-nums text-[#FFF7DA] sm:text-5xl">
                      {wat.countdownText}
                    </p>
                  )}
                  <p className="mt-2 text-[10px] font-semibold uppercase tracking-widest text-[#E6C86E]">
                    08:00 – 09:15 WAT
                  </p>
                </div>
              )}

              {/* Chapters Pill Bar */}
              <div className="mt-6 flex flex-wrap items-center justify-center gap-x-2.5 gap-y-1 rounded-full border border-[#C6A43F]/50 bg-[#0a1d3a]/90 px-4 py-1.5 text-[11px] font-medium text-[#F4E3A1]">
                {chapters.map((ch, idx) => (
                  <span key={ch} className="inline-flex items-center gap-2.5">
                    {idx > 0 ? <span className="h-1 w-1 rounded-full bg-[#C6A43F]" /> : null}
                    {ch}
                  </span>
                ))}
              </div>

              {/* Opening Transition Cue (triggered on "Iniciar Emissão" / key F) */}
              {goingLiveCue ? (
                <div className="mt-4 inline-flex items-center gap-2 rounded-full border border-[#E6C86E] bg-[#C6A43F]/20 px-4 py-1.5 text-xs font-bold uppercase tracking-widest text-[#FFF7DA]">
                  <Radio className="h-3.5 w-3.5 text-rose-400" />
                  {tri(
                    locale,
                    "NO AR · GRÁFICOS, NOTÍCIAS & CONVIDADOS",
                    "ON AIR · CHARTS, NEWS & GUESTS",
                    "À L'ANTENNE · GRAPHIQUES & INVITÉS",
                  )}
                </div>
              ) : null}

              {/* Broadcast Audio Console + Social Links (hidden in clean OBS mode; shortcuts M / F active in OBS too) */}
              {!isBroadcast ? (
                <>
                  <div className="mt-4 flex flex-wrap items-center justify-center gap-2 rounded-xl border border-[#C6A43F]/30 bg-[#0a1d3a]/90 px-3 py-2 text-xs">
                    <button
                      type="button"
                      onClick={() => void toggleTheme()}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition-colors ${
                        themePlaying
                          ? "bg-[#C6A43F] text-[#07162c] hover:bg-[#d8b753]"
                          : "border border-[#C6A43F]/50 bg-[#C6A43F]/15 text-[#F4E3A1] hover:bg-[#C6A43F]/25"
                      }`}
                    >
                      {themePlaying ? <Volume2 className="h-3.5 w-3.5" /> : <Music className="h-3.5 w-3.5" />}
                      {themePlaying
                        ? tri(locale, "Trilha em Reprodução (Parar · M)", "Theme Playing (Stop · M)", "Thème en Cours (Stop · M)")
                        : tri(locale, "Trilha de Abertura (M)", "Opening Theme (M)", "Thème d'Ouverture (M)")}
                    </button>
                    <button
                      type="button"
                      onClick={triggerGoLive}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 font-semibold text-white transition-colors hover:bg-rose-500"
                    >
                      <Radio className="h-3.5 w-3.5" />
                      {tri(locale, "Iniciar Emissão (Fade-out · F)", "Go Live (Fade-out · F)", "Démarrer (Fade-out · F)")}
                    </button>
                    <label className="inline-flex items-center gap-1.5 text-[11px] text-slate-300">
                      {themeVolume <= 0.01 ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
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
                        className="h-1.5 w-20 accent-[#C6A43F]"
                      />
                    </label>
                    <div className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 p-0.5 text-[10px] font-semibold">
                      <span className="px-1.5 text-slate-400">Ticker</span>
                      {(["0.5", "1"] as const).map((sp) => (
                        <button
                          key={sp}
                          type="button"
                          onClick={() => setTickerSpeed(sp)}
                          className={`rounded px-2 py-0.5 transition-colors ${
                            tickerSpeed === sp ? "bg-[#C6A43F] text-[#07162c]" : "text-slate-300 hover:bg-white/10"
                          }`}
                        >
                          {sp}x
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
                  {youtubeUrl ? (
                    <a
                      href={youtubeUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-rose-500"
                    >
                      <Play className="h-3.5 w-3.5" />
                      {tri(locale, "Sessões Gravadas (YouTube)", "Recorded Sessions (YouTube)", "Sessions Enregistrées (YouTube)")}
                    </a>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-3 py-2 text-xs text-slate-300">
                      <Tv className="h-3.5 w-3.5 text-[#E6C86E]" />
                      {tri(locale, "YouTube Live (link público em configuração)", "YouTube Live (public URL pending)", "YouTube Live (lien public en attente)")}
                    </span>
                  )}
                  {linkedinUrl ? (
                    <a
                      href={linkedinUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-white/20 bg-white/5 px-3 py-2 text-xs font-medium text-white hover:bg-white/10"
                    >
                      LinkedIn (Founder &amp; CEO) <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : null}
                  {facebookUrl ? (
                    <a
                      href={facebookUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-white/20 bg-white/5 px-3 py-2 text-xs font-medium text-white hover:bg-white/10"
                    >
                      Facebook <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : null}
                  <a
                    href={whatsappHref}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-950/60 px-3 py-2 text-xs font-semibold text-emerald-200 transition-colors hover:bg-emerald-900/70"
                  >
                    <MessageCircle className="h-3.5 w-3.5" />
                    WhatsApp {whatsappDisplay}
                  </a>
                  </div>
                </>
              ) : null}
            </div>

            {/* Right 3 Indicator Cards */}
            <div className="space-y-3 lg:col-span-3">
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">• iVAB-AO (BODIVA)</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.ivab_ao?.value != null ? `${safeLocale(ind.ivab_ao.value, intlLocale, { maximumFractionDigits: 2 })} pts` : "—"}{" "}
                  <span className="text-xs"><DeltaPill value={ind?.ivab_ao?.change_1d_pct} /></span>
                </p>
              </div>
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
                  {ind?.bna_policy_rate_pct != null
                    ? "• TAXA BNA"
                    : ind?.ao_bt_91d_pct != null
                      ? "• T-BILLS 91D (AO)"
                      : "• TAXA BNA / BT-91D"}
                </p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.bna_policy_rate_pct != null
                    ? `${safeFixed(ind.bna_policy_rate_pct, 2)}%`
                    : ind?.ao_bt_91d_pct != null
                      ? `${safeFixed(ind.ao_bt_91d_pct, 2)}%`
                      : "—"}
                </p>
              </div>
              <div className="rounded-xl border border-[#C6A43F]/30 bg-[#0d2240]/90 p-3.5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">• SADC MARKETS (iVAB-SADC)</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-white">
                  {ind?.sadc_sentiment ?? "—"}{" "}
                  <span className="text-xs"><DeltaPill value={ind?.ivab_sadc?.change_1d_pct} /></span>
                </p>
              </div>
            </div>
          </div>

          {/* Angola Export Commodities Strip (Brent, Gás LNG, Café, Ouro, Cobre, Diamantes) */}
          {commodities.length > 0 ? (
            <div className="mt-5 grid w-full max-w-6xl grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
              {commodities.map((c) => {
                const lbl = locale === "en" ? c.label_en : c.label_pt;
                return (
                  <div
                    key={c.key}
                    className={`rounded-lg border px-2.5 py-2 transition-colors ${
                      tickPulse && c.price != null
                        ? "border-[#34D399]/70 bg-[#102b4f]"
                        : "border-[#C6A43F]/25 bg-[#0a1d3a]/80"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-[#E6C86E]">{lbl}</span>
                      <span className="text-[9px] font-mono text-slate-400">{c.price != null ? c.unit : "OTC"}</span>
                    </div>
                    <p className="mt-0.5 text-sm font-bold tabular-nums text-white">
                      {c.price != null ? `$${safeFixed(c.price, 2)}` : "—"}{" "}
                      <span className="text-[10px]"><DeltaPill value={c.change_pct} /></span>
                    </p>
                  </div>
                );
              })}
            </div>
          ) : null}
        </main>

        <SidePattern />
      </div>

      {/* Bottom Episode Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#C6A43F]/40 bg-[#091a33] px-4 py-2 text-xs sm:px-6">
        <span className="font-semibold text-[#F4E3A1]">
          {featuredEpisode
            ? `EP. ${featuredEpisode.episode_number} — ${featuredEpisode.title}`
            : `Viabiliza+Markets Morning Call Original · ${tri(locale, "Análise Diária de Mercados, Câmbio e Dívida Pública", "Daily Markets, FX & Sovereign Debt Briefing", "Briefing Quotidien Marchés, Change & Dette")}`}
        </span>
        <span className="font-mono tabular-nums text-slate-300">
          {featuredEpisode?.air_date ?? snapshot?.session.air_date ?? wat.dateLabel} · {snapshot?.data_governance.policy ?? "VFTA-DQ-001"}
        </span>
      </div>

      {/* Bottom Live Marquee Ticker (0.5x / 1x, seamless loop, pauses on hover) */}
      <footer className="flex items-center gap-2 overflow-hidden bg-[#050f1e] py-1.5 pl-2 pr-3 text-[10px] sm:pr-5">
        <div className="relative flex-1 overflow-hidden">
          <div
            className="va-ticker-track font-mono tabular-nums text-slate-200"
            style={{ animationDuration: `${tickerDurationSec}s` }}
          >
            {[0, 1].map((dup) => (
              <div key={dup} className="flex shrink-0 items-center gap-5 pr-5" aria-hidden={dup === 1}>
                {tickerItems.map((item) => (
                  <span key={`${dup}-${item}`} className="whitespace-nowrap">
                    • {item}
                  </span>
                ))}
              </div>
            ))}
          </div>
        </div>
        <div className="z-10 shrink-0 whitespace-nowrap rounded-sm bg-[#C6A43F] px-2.5 py-0.5 text-[10px] font-bold text-[#07162c]">
          www.viabiliza-africa.com | WhatsApp: {whatsappDisplay}
        </div>
      </footer>

      {/* Recorded YouTube Episodes Library (hidden in OBS clean broadcast mode) */}
      {!isBroadcast ? (
        <section className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-white/10 pb-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#E6C86E]">
                {tri(locale, "Biblioteca de Sessões Gravadas", "Recorded Sessions Library", "Bibliothèque des Sessions Enregistrées")}
              </p>
              <h2 className="mt-1 text-xl font-bold text-white">
                {tri(locale, "Episódios do Morning Call Original", "Morning Call Original Episodes", "Épisodes Morning Call Original")}
              </h2>
            </div>
            {youtubeUrl ? (
              <a
                href={youtubeUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-100 hover:bg-white/10"
              >
                {tri(locale, "Ver canal completo no YouTube", "View full YouTube channel", "Voir la chaîne YouTube")}
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            ) : null}
          </div>

          {featuredEpisode ? (
            <div className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#C6A43F]/50 bg-[#0d2240]/95 p-5">
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <span className="rounded-full bg-[#C6A43F] px-2.5 py-0.5 font-bold uppercase tracking-wider text-[#07162c]">
                    {featuredEpisode.status === "live"
                      ? tri(locale, "EM DIRECTO AGORA", "LIVE NOW", "EN DIRECT")
                      : tri(locale, "EMISSÃO EM DESTAQUE", "FEATURED EPISODE", "ÉPISODE À LA UNE")}
                  </span>
                  <span className="font-mono text-[#F4E3A1] tabular-nums">
                    EP. {featuredEpisode.episode_number} · {featuredEpisode.air_date}
                  </span>
                  {featuredEpisode.duration_minutes ? (
                    <span className="font-mono text-slate-300 tabular-nums">{featuredEpisode.duration_minutes} min</span>
                  ) : null}
                </div>
                <h3 className="text-lg font-bold text-white">{featuredEpisode.title}</h3>
                {featuredEpisode.summary ? (
                  <p className="max-w-3xl text-xs text-slate-300">{featuredEpisode.summary}</p>
                ) : null}
              </div>
              {featuredEmbedId ? (
                <Button
                  size="sm"
                  onClick={() => setSelectedEpisode(featuredEpisode)}
                  className="bg-rose-600 text-white hover:bg-rose-500"
                >
                  <Play className="h-3.5 w-3.5" />
                  {tri(locale, "Assistir agora", "Watch now", "Regarder")}
                </Button>
              ) : null}
            </div>
          ) : null}

          {episodes.length === 0 ? (
            <div className="rounded-xl border border-dashed border-white/15 bg-[#0a1d3a]/60 px-6 py-10 text-center text-sm text-slate-300">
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
                  <article
                    key={ep.id}
                    className="flex flex-col justify-between rounded-xl border border-[#C6A43F]/25 bg-[#0d2240]/85 p-4 transition-colors hover:border-[#C6A43F]/60"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="rounded-full bg-[#C6A43F]/20 px-2.5 py-0.5 font-bold text-[#F4E3A1] tabular-nums">
                          EP. {ep.episode_number}
                        </span>
                        <span className="font-mono text-slate-300">{ep.air_date}</span>
                      </div>
                      <h3 className="mt-2.5 text-sm font-bold leading-snug text-white">{ep.title}</h3>
                      {ep.summary ? (
                        <p className="mt-1.5 line-clamp-2 text-xs text-slate-300">{ep.summary}</p>
                      ) : null}
                    </div>
                    <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-white/10 pt-3">
                      {vid ? (
                        <Button
                          size="sm"
                          onClick={() => setSelectedEpisode(ep)}
                          className="bg-rose-600 text-white hover:bg-rose-500"
                        >
                          <Play className="h-3.5 w-3.5" />
                          {tri(locale, "Assistir", "Watch", "Regarder")}
                        </Button>
                      ) : ep.youtube_url ? (
                        <a
                          href={ep.youtube_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-500"
                        >
                          <Play className="h-3.5 w-3.5" /> YouTube
                        </a>
                      ) : null}
                      {ep.duration_minutes ? (
                        <span className="text-[11px] font-mono text-slate-400 tabular-nums">{ep.duration_minutes} min</span>
                      ) : null}
                      {ep.linkedin_post_url ? (
                        <a
                          href={ep.linkedin_post_url}
                          target="_blank"
                          rel="noreferrer"
                          className="ml-auto text-[11px] font-medium text-sky-300 hover:underline"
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

      {/* Safe YouTube Embed Modal for Selected Episode */}
      {selectedEpisode && selectedEmbedId ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4"
          role="dialog"
          aria-modal="true"
          onClick={() => setSelectedEpisode(null)}
        >
          <div
            className="w-full max-w-4xl overflow-hidden rounded-2xl border border-[#C6A43F]/40 bg-[#07162c] shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-[#E6C86E]">
                  EP. {selectedEpisode.episode_number} · {selectedEpisode.air_date}
                </p>
                <h3 className="text-sm font-bold text-white">{selectedEpisode.title}</h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedEpisode(null)}
                className="rounded-lg border border-white/15 p-1.5 text-slate-200 hover:bg-white/10"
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
