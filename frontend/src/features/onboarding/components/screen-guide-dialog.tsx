"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { usePathname } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Compass,
  Loader2,
  Pause,
  Play,
  Volume2,
  X,
} from "lucide-react";
import { toast } from "sonner";

import { useI18n } from "@/components/providers/locale-provider";
import { usePreferences } from "@/components/providers/preferences-provider";
import { tri } from "@/i18n/tri";
import { cn } from "@/lib/utils/cn";
import { useSpeechNarration } from "@/features/onboarding/hooks/use-speech-narration";
import {
  VIABILIZA_GLOSSARY,
  buildSpeechScript,
  getLocalizedGuideContent,
  resolveScreenGuide,
} from "@/features/onboarding/lib/screen-guides";

export const OPEN_SCREEN_GUIDE_EVENT = "va:open-screen-guide";

export function dispatchOpenScreenGuide() {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(OPEN_SCREEN_GUIDE_EVENT));
}

export function ScreenGuideDialog() {
  const pathname = usePathname();
  const { locale } = useI18n();
  const { preferences, ready, markGuideSeen, silenceAllAutoGuides } = usePreferences();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const guide = useMemo(() => resolveScreenGuide(pathname || "/dashboard"), [pathname]);
  const content = useMemo(() => getLocalizedGuideContent(guide, locale), [guide, locale]);
  const script = useMemo(() => buildSpeechScript(content, locale), [content, locale]);

  const [open, setOpen] = useState(false);
  const [showGlossary, setShowGlossary] = useState(false);

  const { status, supported, speak, stop, toggle } = useSpeechNarration(locale, preferences.voiceRate);

  const closeAndRemember = useCallback(() => {
    stop();
    markGuideSeen(guide.id);
    setOpen(false);
    setShowGlossary(false);
  }, [guide.id, markGuideSeen, stop]);

  // Abertura manual via botão "?" no cabeçalho ou via /preferencias
  useEffect(() => {
    function handleOpen() {
      setShowGlossary(false);
      setOpen(true);
      if (preferences.voiceAutoRead && supported) {
        speak(script);
      }
    }
    window.addEventListener(OPEN_SCREEN_GUIDE_EVENT, handleOpen);
    return () => window.removeEventListener(OPEN_SCREEN_GUIDE_EVENT, handleOpen);
  }, [preferences.voiceAutoRead, script, speak, supported]);

  // Fecha e interrompe áudio ao mudar de rota
  useEffect(() => {
    stop();
    setShowGlossary(false);
    setOpen(false);
  }, [pathname, stop]);

  // Auto-abertura inteligente na primeira visita ao ecrã (se não silenciado)
  useEffect(() => {
    if (!ready || !preferences.autoShowScreenGuides) return;
    if (preferences.seenGuides.includes(guide.id)) return;

    const timer = window.setTimeout(() => {
      // Evita sobreposição caso outro diálogo/boas-vindas esteja visível no DOM
      if (document.querySelector('[role="dialog"]')) return;
      setShowGlossary(false);
      setOpen(true);
      if (preferences.voiceAutoRead && supported) {
        speak(script);
      }
    }, 850);

    return () => window.clearTimeout(timer);
  }, [
    guide.id,
    preferences.autoShowScreenGuides,
    preferences.seenGuides,
    preferences.voiceAutoRead,
    ready,
    script,
    speak,
    supported,
  ]);

  // Tecla Escape fecha o guia
  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") closeAndRemember();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [closeAndRemember, open]);

  if (!open) return null;

  function handleVoiceClick() {
    if (!supported) {
      toast.info(
        t3(
          "Este navegador não suporta leitura por voz (Web Speech API).",
          "This browser does not support text-to-speech playback.",
          "Ce navigateur ne prend pas en charge la synthèse vocale.",
        ),
      );
      return;
    }
    toggle(script);
  }

  function handleSilenceAll() {
    stop();
    markGuideSeen(guide.id);
    silenceAllAutoGuides();
    setOpen(false);
    setShowGlossary(false);
    toast.success(
      t3(
        "Auto-guias silenciados. Pode reativar em qualquer altura em Preferências ou no botão '?'.",
        "Auto-guides silenced. You can re-enable them anytime in Preferences or via '?'.",
        "Guides automatiques désactivés. Réactivez-les dans Préférences ou via '?'.",
      ),
    );
  }

  return (
    <div className="fixed inset-0 z-[95] flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-slate-950/60 backdrop-blur-[2px]"
        onClick={closeAndRemember}
        aria-hidden="true"
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="va-screen-guide-title"
        className="va-modal-surface relative z-10 flex w-full max-w-[540px] flex-col overflow-hidden rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl shadow-2xl"
      >
        {/* Cabeçalho */}
        <div className="px-6 pt-5 pb-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-emerald-500/25 bg-emerald-700/10 text-emerald-500">
                <Compass className="h-5 w-5" />
              </span>
              <span className="inline-flex items-center rounded-full border border-zinc-200 bg-zinc-50 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-zinc-700">
                {t3("Guia Prático Passo a Passo", "Step-by-Step Practical Guide", "Guide Pratique Étape par Étape")}
              </span>
            </div>
            <button
              type="button"
              onClick={closeAndRemember}
              aria-label={t3("Fechar guia", "Close guide", "Fermer le guide")}
              className="rounded-lg p-1.5 text-zinc-500 transition hover:bg-zinc-100 hover:text-zinc-900"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <h2 id="va-screen-guide-title" className="mt-4 text-xl font-bold tracking-tight text-zinc-900">
            {content.title}
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-zinc-500">{content.subtitle}</p>
        </div>

        {/* Corpo */}
        <div className="max-h-[58vh] space-y-5 overflow-y-auto px-6 pb-5">
          {showGlossary ? (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-zinc-500">
                  {t3(
                    "Glossário Técnico de Viabilidade & WBS",
                    "Feasibility & WBS Technical Glossary",
                    "Lexique Technique de Faisabilité & WBS",
                  )}
                </p>
                <button
                  type="button"
                  onClick={() => setShowGlossary(false)}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  {t3("Voltar ao guia", "Back to guide", "Retour au guide")}
                </button>
              </div>
              <div className="space-y-2">
                {VIABILIZA_GLOSSARY.map((item) => (
                  <div
                    key={item.term}
                    className="rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5"
                  >
                    <p className="text-xs font-bold text-teal-700">{item.term}</p>
                    <p className="mt-0.5 text-xs leading-relaxed text-zinc-600">
                      {t3(item.pt, item.en, item.fr)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <>
              <div>
                <p className="mb-2.5 text-[11px] font-bold uppercase tracking-[0.14em] text-zinc-500">
                  {t3("O que encontra neste ecrã", "What is on this screen", "Ce que vous trouvez ici")}
                </p>
                <ul className="space-y-2">
                  {content.highlights.map((item) => (
                    <li key={item} className="flex items-start gap-2.5 text-xs leading-relaxed text-zinc-700">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <p className="mb-2.5 text-[11px] font-bold uppercase tracking-[0.14em] text-zinc-500">
                  {t3("Como usar passo a passo", "How to use step by step", "Comment utiliser étape par étape")}
                </p>
                <div className="space-y-2">
                  {content.steps.map((stepText, idx) => (
                    <div
                      key={stepText}
                      className="flex items-center gap-3 rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-xs text-zinc-800"
                    >
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-zinc-200 bg-white text-[11px] font-bold text-zinc-700">
                        {idx + 1}
                      </span>
                      <span className="leading-snug">{stepText}</span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>

        {/* Barra de Acções Inferior */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border)] bg-zinc-50/70 px-6 py-3.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={handleVoiceClick}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition",
                status === "speaking" || status === "loading"
                  ? "border-emerald-600/50 bg-emerald-700/15 text-emerald-700"
                  : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-100",
              )}
            >
              {status === "loading" ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : status === "speaking" ? (
                <Pause className="h-3.5 w-3.5" />
              ) : status === "paused" ? (
                <Play className="h-3.5 w-3.5" />
              ) : (
                <Volume2 className="h-3.5 w-3.5" />
              )}
              <span>
                {status === "loading"
                  ? t3("A gerar voz...", "Preparing voice...", "Préparation...")
                  : status === "speaking"
                    ? t3("Pausar voz", "Pause voice", "Pause")
                    : status === "paused"
                      ? t3("Retomar voz", "Resume voice", "Reprendre")
                      : t3("Ouvir guia", "Listen", "Écouter")}
              </span>
            </button>

            <button
              type="button"
              onClick={() => setShowGlossary((v) => !v)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-semibold transition",
                showGlossary ? "text-teal-700 underline" : "text-zinc-600 hover:text-zinc-900",
              )}
            >
              <BookOpen className="h-3.5 w-3.5" />
              <span>{t3("Glossário", "Glossary", "Lexique")}</span>
            </button>

            {preferences.autoShowScreenGuides ? (
              <button
                type="button"
                onClick={handleSilenceAll}
                className="text-xs font-medium text-zinc-500 underline underline-offset-4 transition hover:text-zinc-800"
              >
                {t3("Silenciar auto-guias", "Silence auto-guides", "Masquer guides auto")}
              </button>
            ) : null}
          </div>

          <button
            type="button"
            onClick={closeAndRemember}
            className="va-preserve-ink inline-flex items-center gap-2 rounded-full bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-700"
          >
            <span>{t3("Entendi, começar", "Got it, start", "Compris, démarrer")}</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
