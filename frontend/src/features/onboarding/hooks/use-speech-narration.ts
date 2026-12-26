"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { getIntlLocale, type AppLocale } from "@/i18n";
import { apiBlobPost } from "@/lib/api/http-client";

export type SpeechStatus = "idle" | "loading" | "speaking" | "paused" | "unsupported";
export type SpeechEngine = "neural" | "browser" | null;

const SPEECH_LANG: Record<AppLocale, string> = {
  pt: getIntlLocale("pt"),
  en: "en-GB",
  fr: "fr-FR",
};

// Cache de sessão no cliente para evitar chamadas repetidas ao Neural TTS para o mesmo texto
const CLIENT_AUDIO_CACHE = new Map<string, string>();
let neuralEndpointUnavailable = false;

/**
 * Classifica vozes do navegador dando máxima prioridade a vozes Neurais / Online Naturais
 * (ex.: Microsoft Duarte/Raquel Online (Natural), Google português) sobre vozes robóticas SAPI antigas.
 */
function scoreVoice(voice: SpeechSynthesisVoice, locale: AppLocale): number {
  const lang = (voice.lang || "").toLowerCase();
  const name = (voice.name || "").toLowerCase();
  let score = 0;

  if (locale === "pt") {
    const intl = getIntlLocale("pt").toLowerCase();
    if (lang === intl) score += 60;
    else if (lang === "pt-pt" || lang === "pt-ao") score += 55;
    else if (lang.startsWith("pt") && !lang.endsWith("-br")) score += 45;
    else if (lang.startsWith("pt")) score += 30;
    else return -1;
  } else if (locale === "en") {
    if (lang === "en-gb" || lang === "en-za") score += 55;
    else if (lang === "en-us") score += 45;
    else if (lang.startsWith("en")) score += 35;
    else return -1;
  } else {
    if (lang === "fr-fr" || lang === "fr-be") score += 55;
    else if (lang.startsWith("fr")) score += 40;
    else return -1;
  }

  if (name.includes("natural") || name.includes("neural")) score += 40;
  if (name.includes("online")) score += 20;
  if (name.includes("google")) score += 18;
  if (name.includes("duarte") || name.includes("raquel") || name.includes("ryan") || name.includes("sonia")) score += 12;
  if (!voice.localService) score += 8;
  return score;
}

function pickBestVoice(voices: SpeechSynthesisVoice[], locale: AppLocale): SpeechSynthesisVoice | null {
  if (!voices.length) return null;
  let best: SpeechSynthesisVoice | null = null;
  let bestScore = -1;
  for (const v of voices) {
    const s = scoreVoice(v, locale);
    if (s > bestScore) {
      bestScore = s;
      best = v;
    }
  }
  return best;
}

/** Divide textos longos em frases naturais para evitar cortes e garantir arranque rápido (< 4s) no Neural TTS. */
function splitIntoNaturalChunks(text: string, maxLen = 280): string[] {
  const sentences = text
    .replace(/\s+/g, " ")
    .trim()
    .split(/(?<=[.!?;:])\s+/)
    .filter(Boolean);
  const chunks: string[] = [];
  let current = "";
  for (const s of sentences) {
    if (current && current.length + s.length + 1 > maxLen) {
      chunks.push(current.trim());
      current = s;
    } else {
      current = current ? `${current} ${s}` : s;
    }
  }
  if (current) chunks.push(current.trim());
  return chunks.length ? chunks : [text.trim()];
}

/** Aplica cadeia de equalização de estúdio (High-Pass 85Hz + Warmth + Presence 3.2kHz + Compressor). */
function attachBroadcastEq(audioEl: HTMLAudioElement): AudioContext | null {
  if (typeof window === "undefined") return null;
  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) return null;
  try {
    const ctx = new AudioCtx();
    const source = ctx.createMediaElementSource(audioEl);

    const highPass = ctx.createBiquadFilter();
    highPass.type = "highpass";
    highPass.frequency.value = 85;

    const warmth = ctx.createBiquadFilter();
    warmth.type = "lowshelf";
    warmth.frequency.value = 180;
    warmth.gain.value = 1.5;

    const presence = ctx.createBiquadFilter();
    presence.type = "peaking";
    presence.frequency.value = 3200;
    presence.Q.value = 1.1;
    presence.gain.value = 2.4;

    const compressor = ctx.createDynamicsCompressor();
    compressor.threshold.value = -18;
    compressor.knee.value = 12;
    compressor.ratio.value = 3.2;
    compressor.attack.value = 0.008;
    compressor.release.value = 0.16;

    source.connect(highPass);
    highPass.connect(warmth);
    warmth.connect(presence);
    presence.connect(compressor);
    compressor.connect(ctx.destination);
    return ctx;
  } catch {
    return null;
  }
}

export function useSpeechNarration(locale: AppLocale, rate = 1.0) {
  const [status, setStatus] = useState<SpeechStatus>("idle");
  const [engine, setEngine] = useState<SpeechEngine>(null);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const eqCtxRef = useRef<AudioContext | null>(null);
  const startTimerRef = useRef<number | null>(null);
  const speakSeqRef = useRef(0);

  const browserSpeechSupported = typeof window !== "undefined" && "speechSynthesis" in window;
  const audioSupported = typeof window !== "undefined" && typeof Audio !== "undefined";
  const supported = audioSupported || browserSpeechSupported;

  useEffect(() => {
    if (!browserSpeechSupported) return undefined;
    const synth = window.speechSynthesis;
    const warmUp = () => synth.getVoices();
    warmUp();
    synth.addEventListener?.("voiceschanged", warmUp);
    return () => {
      synth.removeEventListener?.("voiceschanged", warmUp);
    };
  }, [browserSpeechSupported]);

  const stop = useCallback(() => {
    speakSeqRef.current += 1;
    if (startTimerRef.current) {
      window.clearTimeout(startTimerRef.current);
      startTimerRef.current = null;
    }
    if (audioRef.current) {
      try {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
      } catch {
        // ignore
      }
      audioRef.current = null;
    }
    if (eqCtxRef.current) {
      void eqCtxRef.current.close().catch(() => undefined);
      eqCtxRef.current = null;
    }
    if (browserSpeechSupported) {
      window.speechSynthesis.cancel();
    }
    utteranceRef.current = null;
    setEngine(null);
    setStatus(supported ? "idle" : "unsupported");
  }, [browserSpeechSupported, supported]);

  useEffect(() => () => stop(), [stop]);

  const speakWithBrowserFallback = useCallback(
    (clean: string, seq: number) => {
      if (!browserSpeechSupported) {
        setStatus("idle");
        return;
      }
      const synth = window.speechSynthesis;
      synth.cancel();
      const chunks = splitIntoNaturalChunks(clean);
      const chosenVoice = pickBestVoice(synth.getVoices(), locale);
      const safeRate = Math.max(0.7, Math.min(1.5, rate));

      const speakChunk = (idx: number) => {
        if (speakSeqRef.current !== seq) return;
        if (idx >= chunks.length) {
          utteranceRef.current = null;
          setStatus("idle");
          return;
        }
        const utterance = new SpeechSynthesisUtterance(chunks[idx]);
        utterance.lang = SPEECH_LANG[locale] ?? getIntlLocale(locale);
        utterance.rate = safeRate;
        utterance.pitch = 1.0;
        if (chosenVoice) utterance.voice = chosenVoice;

        utterance.onstart = () => {
          if (speakSeqRef.current !== seq) return;
          setEngine("browser");
          setStatus("speaking");
        };
        utterance.onpause = () => {
          if (speakSeqRef.current === seq) setStatus("paused");
        };
        utterance.onresume = () => {
          if (speakSeqRef.current === seq) setStatus("speaking");
        };
        utterance.onend = () => {
          if (speakSeqRef.current !== seq) return;
          speakChunk(idx + 1);
        };
        utterance.onerror = () => {
          if (speakSeqRef.current !== seq) return;
          utteranceRef.current = null;
          setStatus("idle");
        };

        utteranceRef.current = utterance;
        synth.speak(utterance);
      };

      startTimerRef.current = window.setTimeout(() => speakChunk(0), 80);
    },
    [browserSpeechSupported, locale, rate],
  );

  const speak = useCallback(
    (text: string) => {
      if (!supported) return;
      const clean = text.trim();
      if (!clean) return;

      stop();
      const seq = speakSeqRef.current;
      setStatus("loading");

      const safeRate = Math.max(0.7, Math.min(1.5, rate));

      if (!audioSupported || neuralEndpointUnavailable) {
        speakWithBrowserFallback(clean, seq);
        return;
      }

      const chunks = splitIntoNaturalChunks(clean, 280);

      const fetchChunkUrl = async (chunkText: string): Promise<string | null> => {
        const key = `${locale}|${safeRate.toFixed(2)}|${chunkText}`;
        const existing = CLIENT_AUDIO_CACHE.get(key);
        if (existing) return existing;
        try {
          const { blob } = await apiBlobPost("/tts/synthesize", {
            text: chunkText,
            locale,
            rate: safeRate,
          });
          if (!blob || blob.size < 64) return null;
          const url = URL.createObjectURL(blob);
          CLIENT_AUDIO_CACHE.set(key, url);
          return url;
        } catch (err: unknown) {
          const statusCode =
            typeof err === "object" && err !== null && "status" in err
              ? Number((err as { status?: number }).status)
              : 0;
          if (statusCode === 404) {
            neuralEndpointUnavailable = true;
          }
          return null;
        }
      };

      const playChunkIndex = async (idx: number, prefetched?: Promise<string | null>) => {
        if (speakSeqRef.current !== seq) return;
        if (idx >= chunks.length) {
          audioRef.current = null;
          if (eqCtxRef.current) {
            void eqCtxRef.current.close().catch(() => undefined);
            eqCtxRef.current = null;
          }
          setStatus("idle");
          return;
        }

        const objectUrl = await (prefetched ?? fetchChunkUrl(chunks[idx]));
        if (speakSeqRef.current !== seq) return;
        if (!objectUrl) {
          // Fallback suave para o restante texto sem interromper a experiência
          speakWithBrowserFallback(chunks.slice(idx).join(" "), seq);
          return;
        }

        // Prefetch do próximo bloco enquanto este toca -> zero pausas artificiais
        const nextPrefetch = idx + 1 < chunks.length ? fetchChunkUrl(chunks[idx + 1]) : undefined;

        const audioEl = new Audio(objectUrl);
        audioEl.playbackRate = safeRate;
        audioEl.preload = "auto";
        audioRef.current = audioEl;
        if (eqCtxRef.current) {
          void eqCtxRef.current.close().catch(() => undefined);
        }
        eqCtxRef.current = attachBroadcastEq(audioEl);

        audioEl.onplay = () => {
          if (speakSeqRef.current !== seq) return;
          setEngine("neural");
          setStatus("speaking");
        };
        audioEl.onpause = () => {
          if (speakSeqRef.current !== seq) return;
          if (!audioEl.ended && audioEl.currentTime > 0) {
            setStatus("paused");
          }
        };
        audioEl.onended = () => {
          if (speakSeqRef.current !== seq) return;
          void playChunkIndex(idx + 1, nextPrefetch);
        };
        audioEl.onerror = () => {
          if (speakSeqRef.current !== seq) return;
          audioRef.current = null;
          speakWithBrowserFallback(chunks.slice(idx).join(" "), seq);
        };

        try {
          if (eqCtxRef.current?.state === "suspended") {
            await eqCtxRef.current.resume();
          }
          await audioEl.play();
        } catch {
          if (speakSeqRef.current === seq) {
            speakWithBrowserFallback(chunks.slice(idx).join(" "), seq);
          }
        }
      };

      void playChunkIndex(0);
    },
    [audioSupported, locale, rate, speakWithBrowserFallback, stop, supported],
  );

  const toggle = useCallback(
    (text: string) => {
      if (!supported) return;
      if (audioRef.current) {
        if (status === "speaking") {
          audioRef.current.pause();
          setStatus("paused");
          return;
        }
        if (status === "paused") {
          void audioRef.current.play().then(() => setStatus("speaking")).catch(() => stop());
          return;
        }
      }
      if (browserSpeechSupported) {
        const synth = window.speechSynthesis;
        if (status === "speaking") {
          synth.pause();
          setStatus("paused");
          return;
        }
        if (status === "paused") {
          synth.resume();
          setStatus("speaking");
          return;
        }
      }
      if (status === "loading") {
        stop();
        return;
      }
      speak(text);
    },
    [browserSpeechSupported, speak, status, stop, supported],
  );

  return {
    status,
    engine,
    supported,
    speak,
    stop,
    toggle,
  };
}
