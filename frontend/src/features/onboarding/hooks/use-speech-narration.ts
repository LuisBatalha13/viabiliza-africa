"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { getIntlLocale, type AppLocale } from "@/i18n";

export type SpeechStatus = "idle" | "loading" | "speaking" | "paused" | "unsupported";

const LOCALE_VOICE_PRIORITY: Record<AppLocale, string[]> = {
  pt: ["pt"],
  en: ["en-gb", "en-za", "en-us", "en"],
  fr: ["fr-fr", "fr-be", "fr-ca", "fr"],
};

const SPEECH_LANG: Record<AppLocale, string> = {
  pt: getIntlLocale("pt"),
  en: "en-GB",
  fr: "fr-FR",
};

function pickBestVoice(voices: SpeechSynthesisVoice[], locale: AppLocale): SpeechSynthesisVoice | null {
  if (!voices.length) return null;
  if (locale === "pt") {
    const intl = getIntlLocale("pt").toLowerCase();
    const exact = voices.find((v) => v.lang.toLowerCase() === intl);
    if (exact) return exact;
    const nonBr = voices.find((v) => v.lang.toLowerCase().startsWith("pt") && !v.lang.toLowerCase().endsWith("-br"));
    if (nonBr) return nonBr;
    return voices.find((v) => v.lang.toLowerCase().startsWith("pt")) ?? null;
  }
  const prefs = LOCALE_VOICE_PRIORITY[locale] ?? LOCALE_VOICE_PRIORITY.pt;
  for (const tag of prefs) {
    const exact = voices.find((v) => v.lang.toLowerCase() === tag);
    if (exact) return exact;
    const prefix = voices.find((v) => v.lang.toLowerCase().startsWith(tag));
    if (prefix) return prefix;
  }
  return null;
}

export function useSpeechNarration(locale: AppLocale, rate = 1.0) {
  const [status, setStatus] = useState<SpeechStatus>("idle");
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const startTimerRef = useRef<number | null>(null);

  const supported = typeof window !== "undefined" && "speechSynthesis" in window;

  useEffect(() => {
    if (!supported) {
      setStatus("unsupported");
      return;
    }
    const synth = window.speechSynthesis;
    const warmUp = () => synth.getVoices();
    warmUp();
    synth.addEventListener?.("voiceschanged", warmUp);
    return () => {
      if (startTimerRef.current) window.clearTimeout(startTimerRef.current);
      synth.removeEventListener?.("voiceschanged", warmUp);
      synth.cancel();
    };
  }, [supported]);

  const stop = useCallback(() => {
    if (startTimerRef.current) {
      window.clearTimeout(startTimerRef.current);
      startTimerRef.current = null;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    utteranceRef.current = null;
    setStatus(supported ? "idle" : "unsupported");
  }, [supported]);

  const speak = useCallback(
    (text: string) => {
      if (!supported) {
        setStatus("unsupported");
        return;
      }
      const clean = text.trim();
      if (!clean) return;

      const synth = window.speechSynthesis;
      synth.cancel();
      if (startTimerRef.current) window.clearTimeout(startTimerRef.current);
      setStatus("loading");

      // Pequeno atraso após cancel() evita bug do Chrome/Edge onde speak() silenciosamente ignora a fala
      startTimerRef.current = window.setTimeout(() => {
        const utterance = new SpeechSynthesisUtterance(clean);
        utterance.lang = SPEECH_LANG[locale] ?? getIntlLocale(locale);
        utterance.rate = Math.max(0.7, Math.min(1.5, rate));
        utterance.pitch = 1.0;

        const chosenVoice = pickBestVoice(synth.getVoices(), locale);
        if (chosenVoice) utterance.voice = chosenVoice;

        utterance.onstart = () => setStatus("speaking");
        utterance.onpause = () => setStatus("paused");
        utterance.onresume = () => setStatus("speaking");
        utterance.onend = () => {
          utteranceRef.current = null;
          setStatus("idle");
        };
        utterance.onerror = () => {
          utteranceRef.current = null;
          setStatus("idle");
        };

        utteranceRef.current = utterance;
        synth.speak(utterance);
      }, 90);
    },
    [locale, rate, supported],
  );

  const toggle = useCallback(
    (text: string) => {
      if (!supported) return;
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
      if (status === "loading") {
        stop();
        return;
      }
      speak(text);
    },
    [speak, status, stop, supported],
  );

  return {
    status,
    supported,
    speak,
    stop,
    toggle,
  };
}
