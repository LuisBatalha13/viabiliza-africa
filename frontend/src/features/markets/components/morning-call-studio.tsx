"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowSquareOut,
  ArrowsOutSimple,
  Broadcast,
  MusicNotes,
  Play,
  ArrowsClockwise,
  SpeakerHigh,
  SpeakerSlash,
  Television,
  WhatsappLogo,
  X,
} from "@phosphor-icons/react";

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
    ? "bg-[#ECFDF5] text-[#047857]"
    : neg
      ? "bg-rose-50 text-[#9F1239]"
      : "bg-black/[0.05] text-[#525B56]";
  const sign = pos ? "+" : "";
  return (
    <span className={`inline-flex items-center rounded-md px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${cls}`}>
      {sign}{safeFixed(value, 2)}%
    </span>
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
          ? "fixed inset-0 z-50 flex flex-col overflow-hidden bg-gradient-to-b from-[#F3F6F4] to-[#E9EFEA] text-[#111312]"
          : "min-h-screen bg-gradient-to-b from-[#F3F6F4] to-[#E9EFEA] text-[#111312]"
      }
    >
      {/* Top Broadcast Header — Clean Liquid Glass */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-black/[0.08] bg-white/82 px-4 py-3 backdrop-blur-2xl sm:px-6">
        <div className="flex items-center gap-3">
          {!isBroadcast ? (
            <Link
              href="/mercados"
              className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-black/[0.08] bg-white/90 text-[#111312] transition-colors hover:bg-white"
              aria-label={tri(locale, "Voltar aos Mercados", "Back to Markets", "Retour aux Marchés")}
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
          ) : null}
          <div>
            <div className="flex items-center gap-2.5">
              <span className="font-display text-base font-extrabold tracking-[-0.02em] text-[#111312]">
                Viabiliza+Markets
              </span>
              <span className="h-4 w-px bg-black/[0.12]" />
              <span className="font-display text-[11px] font-bold uppercase tracking-[0.16em] text-[#047857]">
                Morning Call Original
              </span>
            </div>
            <p className="text-[11px] text-[#525B56]">
              {tri(locale, "Estúdio Institucional · Angola & SADC", "Institutional Broadcast · Angola & SADC", "Studio Institutionnel · Angola & SADC")}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div
            className={`inline-flex items-center gap-2 rounded-xl border px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider ${
              wat.isLive
                ? "border-rose-200 bg-rose-50 text-[#9F1239]"
                : "border-[#047857]/20 bg-[#ECFDF5] text-[#047857]"
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${wat.isLive ? "bg-[#9F1239]" : "bg-[#047857]"}`} />
            {wat.isLive
              ? tri(locale, "EM DIRECTO · 08:00–09:15 WAT", "LIVE · 08:00–09:15 WAT", "EN DIRECT · 08:00–09:15 WAT")
              : tri(locale, "DIAS ÚTEIS · 08:00–09:15 WAT", "WEEKDAYS · 08:00–09:15 WAT", "JOURS OUVRABLES · 08:00–09:15 WAT")}
          </div>

          <span className="hidden rounded-xl border border-black/[0.08] bg-white/85 px-2.5 py-1 font-mono text-[11px] font-semibold tabular-nums text-[#111312] sm:inline">
            {wat.dateLabel} · {wat.clock}
          </span>

          {!isBroadcast ? (
            <>
              <Button
                size="sm"
                variant="outline"
                onClick={() => void loadSnapshot()}
                disabled={loading}
                className="border-black/[0.08] bg-white/90 text-[#111312] hover:bg-white"
              >
                <ArrowsClockwise className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              </Button>
              <Link
                href="/bolsa/industrias"
                className="inline-flex items-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-1.5 text-xs font-semibold text-[#111312] transition-colors hover:bg-white"
              >
                {tri(locale, "Índice Indústrias (08h47)", "Industries Index (08:47)", "Indice Industries (08h47)")}
              </Link>
              <Link
                href="/bolsa/morning-call?broadcast=1"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#065f46]"
              >
                <ArrowsOutSimple className="h-3.5 w-3.5" weight="bold" />
                {tri(locale, "Modo OBS 16:9", "OBS 16:9 Mode", "Mode OBS 16:9")}
              </Link>
            </>
          ) : null}
        </div>
      </header>

      {/* Main Broadcast Stage — Liquid Glass Editorial (Zero Orbs, Zero Gold Stripes) */}
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col items-center justify-center px-4 py-8 sm:px-6">
        <div className="grid w-full items-center gap-5 lg:grid-cols-12">
          {/* Left 3 Indicator Cards (Liquid Glass) */}
          <div className="space-y-3 lg:col-span-3">
            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">BRENT OIL (BZ=F)</p>
              <div className="mt-1.5 flex items-baseline justify-between gap-2">
                <p className="font-mono text-xl font-bold tabular-nums text-[#111312]">
                  {ind?.brent?.price != null ? `$${safeFixed(ind.brent.price, 2)}` : "—"}
                </p>
                <DeltaPill value={ind?.brent?.change_pct} />
              </div>
              <p className="mt-1 text-[10px] text-[#6B7570]">
                {ind?.brent ? "Yahoo Finance · Delayed 15m" : tri(locale, "Feed indisponível (VFTA-DQ-001)", "Feed unavailable", "Flux indisponible")}
              </p>
            </div>

            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">USD / AOA</p>
              <p className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#111312]">
                {ind?.usd_aoa != null ? safeLocale(ind.usd_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}
              </p>
              <p className="mt-1 text-[10px] text-[#6B7570]">BNA · Câmbio de Referência</p>
            </div>

            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">EUR / AOA</p>
              <p className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#111312]">
                {ind?.eur_aoa != null ? safeLocale(ind.eur_aoa, intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}
              </p>
              <p className="mt-1 text-[10px] text-[#6B7570]">BNA · Câmbio de Referência</p>
            </div>
          </div>

          {/* Center Editorial Studio Countdown / Live Player */}
          <div className="va-bento-shell flex flex-col items-center p-6 text-center lg:col-span-6">
            <p className="font-display text-[11px] font-bold uppercase tracking-[0.18em] text-[#047857]">
              {tri(
                locale,
                "O MERCADO ANGOLANO & SADC, ANTES DA ABERTURA",
                "ANGOLAN & SADC MARKETS, BEFORE THE BELL",
                "LES MARCHÉS ANGOLAIS & SADC, AVANT L'OUVERTURE",
              )}
            </p>

            {wat.isLive && liveEmbedId ? (
              <div className="mt-4 aspect-video w-full overflow-hidden rounded-2xl border border-black/[0.08] bg-black">
                <iframe
                  src={`https://www.youtube-nocookie.com/embed/${liveEmbedId}?autoplay=0&rel=0`}
                  title="Viabiliza+Markets Morning Call Original Live"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                  className="h-full w-full"
                />
              </div>
            ) : (
              <div className="mt-5 w-full rounded-2xl border border-black/[0.07] bg-white/80 px-6 py-7 backdrop-blur-xl">
                <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#6B7570]">
                  {wat.isLive
                    ? tri(locale, "Sessão em directo", "Live session", "Session en direct")
                    : tri(locale, "Próxima abertura em", "Next bell in", "Prochaine ouverture dans")}
                </p>
                {wat.isLive ? (
                  <div className="mt-3 flex flex-col items-center gap-2">
                    <Broadcast className="h-10 w-10 text-[#9F1239]" weight="duotone" />
                    <span className="font-display text-2xl font-bold tracking-tight text-[#111312]">EM DIRECTO</span>
                  </div>
                ) : (
                  <p className="mt-2 font-mono text-5xl font-extrabold tracking-[-0.04em] tabular-nums text-[#111312] sm:text-6xl">
                    {wat.countdownText}
                  </p>
                )}
                <p className="mt-3 inline-flex items-center rounded-lg bg-[#ECFDF5] px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#047857]">
                  08:00 – 09:15 WAT · LUANDA
                </p>
              </div>
            )}

            {/* Chapters Strip */}
            <div className="mt-4 flex flex-wrap items-center justify-center gap-1.5">
              {chapters.map((ch) => (
                <span
                  key={ch}
                  className="rounded-lg border border-black/[0.07] bg-white/85 px-2.5 py-1 text-[11px] font-medium text-[#525B56]"
                >
                  {ch}
                </span>
              ))}
            </div>

            {goingLiveCue ? (
              <div className="mt-4 inline-flex items-center gap-2 rounded-xl border border-[#047857]/30 bg-[#ECFDF5] px-4 py-1.5 text-xs font-bold uppercase tracking-wider text-[#047857]">
                <Broadcast className="h-4 w-4" weight="duotone" />
                {tri(
                  locale,
                  "NO AR · GRÁFICOS, NOTÍCIAS & CONVIDADOS",
                  "ON AIR · CHARTS, NEWS & GUESTS",
                  "À L'ANTENNE · GRAPHIQUES & INVITÉS",
                )}
              </div>
            ) : null}

            {/* Clean Broadcast Audio Console + Social Links */}
            {!isBroadcast ? (
              <>
                <div className="mt-5 flex w-full flex-wrap items-center justify-center gap-2 rounded-xl border border-black/[0.07] bg-[#F4F6F5]/90 p-2.5 text-xs">
                  <button
                    type="button"
                    onClick={() => void toggleTheme()}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-semibold transition-colors ${
                      themePlaying
                        ? "bg-[#111312] text-white"
                        : "border border-black/[0.08] bg-white text-[#111312] hover:bg-[#F7F9F8]"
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
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#047857] px-3 py-1.5 font-semibold text-white transition-colors hover:bg-[#065f46]"
                  >
                    <Broadcast className="h-3.5 w-3.5" weight="duotone" />
                    {tri(locale, "Iniciar Emissão (F)", "Go Live (F)", "Démarrer (F)")}
                  </button>

                  <label className="inline-flex items-center gap-1.5 px-1 text-[11px] text-[#525B56]">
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
                      className="h-1.5 w-16 accent-[#047857]"
                    />
                  </label>

                  <div className="inline-flex items-center gap-1 rounded-lg border border-black/[0.08] bg-white p-0.5 text-[10px] font-semibold">
                    <span className="px-1.5 text-[#6B7570]">Ticker</span>
                    {(["0.5", "1"] as const).map((sp) => (
                      <button
                        key={sp}
                        type="button"
                        onClick={() => setTickerSpeed(sp)}
                        className={`rounded-md px-2 py-0.5 transition-colors ${
                          tickerSpeed === sp ? "bg-[#047857] text-white" : "text-[#525B56] hover:text-[#111312]"
                        }`}
                      >
                        {sp}x
                      </button>
                    ))}
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                  {youtubeUrl ? (
                    <a
                      href={youtubeUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-1.5 text-xs font-semibold text-[#111312] transition-colors hover:border-[#047857]/40 hover:bg-white"
                    >
                      <Play className="h-3.5 w-3.5 text-[#047857]" weight="fill" />
                      {tri(locale, "Sessões Gravadas (YouTube)", "Recorded Sessions (YouTube)", "Sessions YouTube")}
                    </a>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/75 px-3 py-1.5 text-xs text-[#6B7570]">
                      <Television className="h-3.5 w-3.5" weight="duotone" />
                      {tri(locale, "YouTube Live (em configuração)", "YouTube Live (pending)", "YouTube Live")}
                    </span>
                  )}
                  {linkedinUrl ? (
                    <a
                      href={linkedinUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-1.5 text-xs font-medium text-[#111312] transition-colors hover:bg-white"
                    >
                      LinkedIn <ArrowSquareOut className="h-3 w-3 text-[#6B7570]" />
                    </a>
                  ) : null}
                  {facebookUrl ? (
                    <a
                      href={facebookUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-1.5 text-xs font-medium text-[#111312] transition-colors hover:bg-white"
                    >
                      Facebook <ArrowSquareOut className="h-3 w-3 text-[#6B7570]" />
                    </a>
                  ) : null}
                  <a
                    href={whatsappHref}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#047857]/25 bg-[#ECFDF5] px-3 py-1.5 text-xs font-semibold text-[#047857] transition-colors hover:bg-[#D1FAE5]"
                  >
                    <WhatsappLogo className="h-3.5 w-3.5" weight="duotone" />
                    {whatsappDisplay}
                  </a>
                </div>
              </>
            ) : null}
          </div>

          {/* Right 3 Indicator Cards (Liquid Glass) */}
          <div className="space-y-3 lg:col-span-3">
            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">iVAB-AO (BODIVA)</p>
              <div className="mt-1.5 flex items-baseline justify-between gap-2">
                <p className="font-mono text-xl font-bold tabular-nums text-[#111312]">
                  {ind?.ivab_ao?.value != null ? `${safeLocale(ind.ivab_ao.value, intlLocale, { maximumFractionDigits: 2 })} pts` : "—"}
                </p>
                <DeltaPill value={ind?.ivab_ao?.change_1d_pct} />
              </div>
              <p className="mt-1 text-[10px] text-[#6B7570]">Índice Proprietário Angola</p>
            </div>

            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">
                {ind?.bna_policy_rate_pct != null
                  ? "TAXA BNA"
                  : ind?.ao_bt_91d_pct != null
                    ? "T-BILLS 91D (AO)"
                    : "TAXA BNA / BT-91D"}
              </p>
              <p className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#111312]">
                {ind?.bna_policy_rate_pct != null
                  ? `${safeFixed(ind.bna_policy_rate_pct, 2)}%`
                  : ind?.ao_bt_91d_pct != null
                    ? `${safeFixed(ind.ao_bt_91d_pct, 2)}%`
                    : "—"}
              </p>
              <p className="mt-1 text-[10px] text-[#6B7570]">Política Monetária · Luanda</p>
            </div>

            <div className="va-bento-card p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.10em] text-[#6B7570]">SADC MARKETS (iVAB-SADC)</p>
              <div className="mt-1.5 flex items-baseline justify-between gap-2">
                <p className="font-display text-lg font-bold text-[#111312]">
                  {ind?.sadc_sentiment ?? "—"}
                </p>
                <DeltaPill value={ind?.ivab_sadc?.change_1d_pct} />
              </div>
              <p className="mt-1 text-[10px] text-[#6B7570]">Compósito Regional SADC</p>
            </div>
          </div>
        </div>

        {/* Angola Export Commodities Strip (Brent, Gás LNG, Café, Ouro, Cobre, Diamantes) */}
        {commodities.length > 0 ? (
          <div className="mt-5 grid w-full grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
            {commodities.map((c) => {
              const lbl = locale === "en" ? c.label_en : c.label_pt;
              return (
                <div
                  key={c.key}
                  className={`va-bento-card px-3 py-2.5 transition-colors ${
                    tickPulse && c.price != null ? "border-[#047857]/50" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-[#525B56]">{lbl}</span>
                    <span className="font-mono text-[9px] text-[#6B7570]">{c.price != null ? c.unit : "OTC"}</span>
                  </div>
                  <div className="mt-1 flex items-baseline justify-between gap-1">
                    <p className="font-mono text-sm font-bold tabular-nums text-[#111312]">
                      {c.price != null ? `$${safeFixed(c.price, 2)}` : "—"}
                    </p>
                    <DeltaPill value={c.change_pct} />
                  </div>
                </div>
              );
            })}
          </div>
        ) : null}
      </main>

      {/* Bottom Episode Info Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-black/[0.08] bg-white/85 px-4 py-2 text-xs backdrop-blur-xl sm:px-6">
        <span className="font-display font-semibold text-[#111312]">
          {featuredEpisode
            ? `EP. ${featuredEpisode.episode_number} — ${featuredEpisode.title}`
            : `Viabiliza+Markets Morning Call Original · ${tri(locale, "Análise Diária de Mercados, Câmbio e Dívida Pública", "Daily Markets, FX & Sovereign Debt Briefing", "Briefing Quotidien Marchés, Change & Dette")}`}
        </span>
        <span className="font-mono text-[11px] tabular-nums text-[#525B56]">
          {featuredEpisode?.air_date ?? snapshot?.session.air_date ?? wat.dateLabel} · {snapshot?.data_governance.policy ?? "VFTA-DQ-001"}
        </span>
      </div>

      {/* Bottom Live Marquee Ticker */}
      <footer className="flex items-center gap-2 overflow-hidden bg-[#111413] py-2 pl-3 pr-4 text-[10px] text-[#F3F6F4]">
        <div className="relative flex-1 overflow-hidden">
          <div
            className="va-ticker-track font-mono tabular-nums text-[#D6DDD9]"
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
        <div className="z-10 shrink-0 whitespace-nowrap rounded-md bg-[#047857] px-2.5 py-0.5 font-mono text-[10px] font-semibold text-white">
          viabiliza-africa.com · {whatsappDisplay}
        </div>
      </footer>

      {/* Recorded YouTube Episodes Library (hidden in OBS mode) */}
      {!isBroadcast ? (
        <section className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-black/[0.08] pb-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#047857]">
                {tri(locale, "Biblioteca de Sessões Gravadas", "Recorded Sessions Library", "Bibliothèque des Sessions Enregistrées")}
              </p>
              <h2 className="mt-1 font-display text-xl font-bold text-[#111312]">
                {tri(locale, "Episódios do Morning Call Original", "Morning Call Original Episodes", "Épisodes Morning Call Original")}
              </h2>
            </div>
            {youtubeUrl ? (
              <a
                href={youtubeUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-black/[0.08] bg-white/90 px-3 py-1.5 text-xs font-semibold text-[#111312] transition-colors hover:bg-white"
              >
                {tri(locale, "Ver canal completo no YouTube", "View full YouTube channel", "Voir la chaîne YouTube")}
                <ArrowSquareOut className="h-3.5 w-3.5 text-[#525B56]" />
              </a>
            ) : null}
          </div>

          {featuredEpisode ? (
            <div className="va-bento-shell mb-6 flex flex-wrap items-center justify-between gap-4 p-5">
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <span className="rounded-lg bg-[#ECFDF5] px-2.5 py-0.5 font-bold uppercase tracking-wider text-[#047857]">
                    {featuredEpisode.status === "live"
                      ? tri(locale, "EM DIRECTO AGORA", "LIVE NOW", "EN DIRECT")
                      : tri(locale, "EMISSÃO EM DESTAQUE", "FEATURED EPISODE", "ÉPISODE À LA UNE")}
                  </span>
                  <span className="font-mono text-[#525B56] tabular-nums">
                    EP. {featuredEpisode.episode_number} · {featuredEpisode.air_date}
                  </span>
                  {featuredEpisode.duration_minutes ? (
                    <span className="font-mono text-[#6B7570] tabular-nums">{featuredEpisode.duration_minutes} min</span>
                  ) : null}
                </div>
                <h3 className="font-display text-lg font-bold text-[#111312]">{featuredEpisode.title}</h3>
                {featuredEpisode.summary ? (
                  <p className="max-w-3xl text-xs text-[#525B56]">{featuredEpisode.summary}</p>
                ) : null}
              </div>
              {featuredEmbedId ? (
                <Button
                  size="sm"
                  onClick={() => setSelectedEpisode(featuredEpisode)}
                  className="bg-[#047857] text-white hover:bg-[#065f46]"
                >
                  <Play className="h-3.5 w-3.5" weight="fill" />
                  {tri(locale, "Assistir agora", "Watch now", "Regarder")}
                </Button>
              ) : null}
            </div>
          ) : null}

          {episodes.length === 0 ? (
            <div className="va-bento-card px-6 py-10 text-center text-sm text-[#525B56]">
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
                  <article key={ep.id} className="va-bento-card flex flex-col justify-between p-4">
                    <div>
                      <div className="flex items-center justify-between gap-2 text-[11px]">
                        <span className="rounded-md bg-[#ECFDF5] px-2 py-0.5 font-mono font-bold text-[#047857] tabular-nums">
                          EP. {ep.episode_number}
                        </span>
                        <span className="font-mono text-[#6B7570]">{ep.air_date}</span>
                      </div>
                      <h3 className="mt-2.5 font-display text-sm font-bold leading-snug text-[#111312]">{ep.title}</h3>
                      {ep.summary ? (
                        <p className="mt-1.5 line-clamp-2 text-xs text-[#525B56]">{ep.summary}</p>
                      ) : null}
                    </div>
                    <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-black/[0.07] pt-3">
                      {vid ? (
                        <Button
                          size="sm"
                          onClick={() => setSelectedEpisode(ep)}
                          className="bg-[#047857] text-white hover:bg-[#065f46]"
                        >
                          <Play className="h-3.5 w-3.5" weight="fill" />
                          {tri(locale, "Assistir", "Watch", "Regarder")}
                        </Button>
                      ) : ep.youtube_url ? (
                        <a
                          href={ep.youtube_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg bg-[#047857] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#065f46]"
                        >
                          <Play className="h-3.5 w-3.5" weight="fill" /> YouTube
                        </a>
                      ) : null}
                      {ep.duration_minutes ? (
                        <span className="font-mono text-[11px] text-[#6B7570] tabular-nums">{ep.duration_minutes} min</span>
                      ) : null}
                      {ep.linkedin_post_url ? (
                        <a
                          href={ep.linkedin_post_url}
                          target="_blank"
                          rel="noreferrer"
                          className="ml-auto text-[11px] font-semibold text-[#047857] hover:underline"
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

      {/* Safe YouTube Embed Modal */}
      {selectedEpisode && selectedEmbedId ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4 backdrop-blur-md"
          role="dialog"
          aria-modal="true"
          onClick={() => setSelectedEpisode(null)}
        >
          <div
            className="va-bento-shell w-full max-w-4xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-black/[0.08] px-4 py-3">
              <div>
                <p className="font-mono text-[11px] font-bold uppercase tracking-wider text-[#047857]">
                  EP. {selectedEpisode.episode_number} · {selectedEpisode.air_date}
                </p>
                <h3 className="font-display text-sm font-bold text-[#111312]">{selectedEpisode.title}</h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedEpisode(null)}
                className="rounded-lg border border-black/[0.08] bg-white p-1.5 text-[#111312] hover:bg-[#F4F6F5]"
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
