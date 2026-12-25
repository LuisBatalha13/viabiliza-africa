"use client";

import { useRef, type ChangeEvent } from "react";
import { Check, Compass, Download, Globe2, HelpCircle, Palette, RotateCcw, Settings, SlidersHorizontal, Upload, Volume2, VolumeX } from "lucide-react";
import { toast } from "sonner";

import { CURRENCY_OPTIONS } from "@/components/i18n/currency-config";
import { LOCALE_OPTIONS } from "@/components/i18n/locale-config";
import { LocaleFlag } from "@/components/i18n/locale-flag";
import { useI18n } from "@/components/providers/locale-provider";
import { usePreferences } from "@/components/providers/preferences-provider";
import { THEME_OPTIONS, useTheme, type AppTheme, type ThemeMeta } from "@/components/providers/theme-provider";
import { Card } from "@/components/ui/card";
import { tri } from "@/i18n/tri";
import { normalizeCurrency } from "@/lib/currency";
import { playChatNotificationSound } from "@/lib/chat/chat-notification-sound";
import { cn } from "@/lib/utils/cn";
import { dispatchOpenScreenGuide } from "@/features/onboarding/components/screen-guide-dialog";
import { useSpeechNarration } from "@/features/onboarding/hooks/use-speech-narration";

function ThemePreviewThumbnail({ opt }: { opt: ThemeMeta }) {
  if (opt.id === "system") {
    return (
      <div className="va-light-surface relative h-24 w-full overflow-hidden rounded-xl border border-black/15">
        <div className="grid h-full w-full grid-cols-2">
          <div className="flex flex-col gap-1.5 p-2.5" style={{ backgroundColor: "#F1F5F9" }}>
            <div className="h-2.5 w-10 rounded-full" style={{ backgroundColor: "#FFFFFF" }} />
            <div className="h-2 w-12 rounded-full" style={{ backgroundColor: "#CBD5E1" }} />
            <div className="h-2 w-8 rounded-full" style={{ backgroundColor: "#E2E8F0" }} />
          </div>
          <div className="flex flex-col gap-1.5 p-2.5" style={{ backgroundColor: "#0B1120" }}>
            <div className="h-2.5 w-10 rounded-full" style={{ backgroundColor: "#1E293B" }} />
            <div className="h-2 w-12 rounded-full" style={{ backgroundColor: "#334155" }} />
            <div className="h-2 w-8 rounded-full" style={{ backgroundColor: "#059669" }} />
          </div>
        </div>
      </div>
    );
  }

  if (opt.id === "aurora") {
    return (
      <div
        className="va-light-surface relative flex h-24 w-full flex-col justify-between overflow-hidden rounded-xl border border-slate-500/35 p-2.5"
        style={{
          background:
            "radial-gradient(circle at 25% 20%, rgba(236,72,153,0.45), transparent 55%), radial-gradient(circle at 80% 70%, rgba(99,102,241,0.45), transparent 55%), #1B0A26",
        }}
      >
        <div className="flex items-center justify-between">
          <span className="h-2 w-12 rounded-full" style={{ backgroundColor: "rgba(255,255,255,0.28)" }} />
          <span className="h-3 w-7 rounded-full" style={{ backgroundColor: "#047857" }} />
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          <span className="h-8 rounded-lg border" style={{ backgroundColor: "rgba(255,255,255,0.12)", borderColor: "rgba(255,255,255,0.18)" }} />
          <span className="h-8 rounded-lg border" style={{ backgroundColor: "rgba(255,255,255,0.16)", borderColor: "rgba(244,114,182,0.35)" }} />
          <span className="h-8 rounded-lg border" style={{ backgroundColor: "rgba(255,255,255,0.12)", borderColor: "rgba(255,255,255,0.18)" }} />
        </div>
      </div>
    );
  }

  if (opt.id === "minimal_light" || opt.id === "minimal_dark") {
    const isLightMin = opt.id === "minimal_light";
    return (
      <div
        className="va-light-surface flex h-24 w-full flex-col justify-between rounded-xl border p-3"
        style={{
          backgroundColor: opt.bgSwatch,
          borderColor: isLightMin ? "#E4E4E7" : "rgba(255,255,255,0.16)",
        }}
      >
        <div className="flex items-center justify-between">
          <span className="h-2.5 w-14 rounded-full" style={{ backgroundColor: isLightMin ? "#09090B" : "#F8FAFC" }} />
          <span className="h-3.5 w-8 rounded-full" style={{ backgroundColor: opt.accentSwatch }} />
        </div>
        <div className="space-y-1.5">
          <span className="block h-2 w-full rounded-full" style={{ backgroundColor: isLightMin ? "#E4E4E7" : "rgba(255,255,255,0.14)" }} />
          <span className="block h-2 w-3/4 rounded-full" style={{ backgroundColor: isLightMin ? "#F4F4F5" : "rgba(255,255,255,0.09)" }} />
        </div>
      </div>
    );
  }

  return (
    <div
      className="va-light-surface flex h-24 w-full flex-col justify-between rounded-xl border p-2.5"
      style={{
        backgroundColor: opt.bgSwatch,
        borderColor: opt.isDark ? "rgba(255,255,255,0.16)" : "#CBD5E1",
      }}
    >
      <div
        className="flex items-center justify-between rounded-md px-2 py-1"
        style={{ backgroundColor: opt.tileSwatch }}
      >
        <span className="h-2 w-12 rounded-full" style={{ backgroundColor: opt.isDark ? "rgba(255,255,255,0.5)" : "rgba(255,255,255,0.8)" }} />
        <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: opt.accentSwatch }} />
      </div>
      <div className="space-y-1.5 px-1">
        <span
          className="block h-2 w-4/5 rounded-full"
          style={{ backgroundColor: opt.isDark ? "rgba(255,255,255,0.22)" : "#CBD5E1" }}
        />
        <span
          className="block h-2 w-3/5 rounded-full"
          style={{ backgroundColor: opt.isDark ? "rgba(255,255,255,0.14)" : "#E2E8F0" }}
        />
      </div>
    </div>
  );
}

function ToggleRow({
  title,
  description,
  checked,
  onToggle,
}: {
  title: string;
  description: string;
  checked: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-xl border border-zinc-200 bg-zinc-50/70 px-4 py-3">
      <div className="min-w-0">
        <p className="text-sm font-semibold text-zinc-900">{title}</p>
        <p className="text-xs text-zinc-500">{description}</p>
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={onToggle}
        className={cn(
          "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition",
          checked
            ? "border-emerald-500 bg-emerald-700"
            : "border-zinc-300 bg-zinc-200",
        )}
      >
        <span
          className={cn(
            "va-light-surface inline-block h-4 w-4 rounded-full bg-white shadow-sm transition-transform",
            checked ? "translate-x-6" : "translate-x-1",
          )}
        />
      </button>
    </div>
  );
}

export function PreferencesWorkspace() {
  const { theme, setTheme } = useTheme();
  const { locale, setLocale, currency, setCurrency } = useI18n();
  const { preferences, updatePreferences, resetAllGuides } = usePreferences();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const { status: voiceStatus, supported: voiceSupported, speak, stop } = useSpeechNarration(
    locale,
    preferences.voiceRate,
  );
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleSelectTheme(id: AppTheme) {
    setTheme(id);
    const chosen = THEME_OPTIONS.find((item) => item.id === id);
    if (chosen) {
      toast.success(
        t3(
          `Tema alterado para ${chosen.labelPt}.`,
          `Theme switched to ${chosen.labelEn}.`,
          `Thème activé : ${chosen.labelFr}.`,
        ),
      );
    }
  }

  function handleTestVoice() {
    if (!voiceSupported) {
      toast.info(
        t3(
          "Este navegador não suporta leitura por voz (Web Speech API).",
          "Text-to-speech is not supported in this browser.",
          "La synthèse vocale n'est pas disponible dans ce navigateur.",
        ),
      );
      return;
    }
    if (voiceStatus === "speaking") {
      stop();
      return;
    }
    speak(
      t3(
        "Olá! Bem-vindo ao ViabilizA+ África. A sua narração por voz e os guias práticos por ecrã estão configurados com sucesso.",
        "Hello! Welcome to ViabilizA+ Africa. Your interactive voice guide and step-by-step walkthroughs are configured and ready.",
        "Bonjour ! Bienvenue sur ViabilizA+ Africa. Votre guide vocal interactif et vos tutoriels sont prêts.",
      ),
    );
  }

  function handleExportJson() {
    const payload = {
      exported_at: new Date().toISOString(),
      platform: "ViabilizA+ Africa",
      version: 1,
      theme,
      locale,
      currency,
      preferences,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `viabiliza-preferencias-${new Date().toISOString().slice(0, 10)}.json`;
    link.click();
    URL.revokeObjectURL(url);
    toast.success(
      t3(
        "Cópia de segurança exportada em JSON.",
        "Preferences JSON backup downloaded.",
        "Sauvegarde JSON des préférences téléchargée.",
      ),
    );
  }

  async function handleImportJson(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text()) as Record<string, unknown>;
      if (typeof parsed.theme === "string" && THEME_OPTIONS.some((item) => item.id === parsed.theme)) {
        setTheme(parsed.theme as AppTheme);
      }
      if (parsed.locale === "pt" || parsed.locale === "en" || parsed.locale === "fr") {
        setLocale(parsed.locale);
      }
      if (typeof parsed.currency === "string") {
        setCurrency(normalizeCurrency(parsed.currency));
      }
      if (parsed.preferences && typeof parsed.preferences === "object") {
        updatePreferences(parsed.preferences as Record<string, unknown>);
      }
      toast.success(
        t3(
          "Preferências restauradas com sucesso.",
          "Preferences restored successfully.",
          "Préférences restaurées avec succès.",
        ),
      );
    } catch {
      toast.error(
        t3(
          "Ficheiro JSON inválido ou corrompido.",
          "Invalid or corrupted JSON backup file.",
          "Fichier JSON invalide ou corrompu.",
        ),
      );
    }
  }

  return (
    <div className="min-w-0 max-w-full space-y-6 pb-20">
      {/* Cabeçalho */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3.5">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-emerald-500/25 bg-emerald-700/10 text-emerald-500">
            <Settings className="h-5 w-5" />
          </span>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-zinc-900">
              {t3("Preferências", "Preferences", "Préférences")}
            </h1>
            <p className="text-sm text-zinc-500">
              {t3(
                "Personalize temas visuais, voz em português/inglês/francês, guias práticos e backups.",
                "Customize visual themes, multilingual voice narration, screen guides, and backups.",
                "Personnalisez les thèmes visuels, la voix multilingue, les guides et vos sauvegardes.",
              )}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={dispatchOpenScreenGuide}
          className="inline-flex items-center gap-2 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3.5 py-2 text-xs font-semibold text-zinc-700 shadow-xs transition hover:bg-zinc-50"
        >
          <HelpCircle className="h-4 w-4 text-teal-600" />
          {t3("Abrir Guia deste Ecrã", "Open Screen Guide", "Ouvrir le Guide")}
        </button>
      </div>

      {/* Secção 1: Aparência (8 Temas) */}
      <Card className="space-y-4">
        <div className="flex items-center gap-3">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-teal-500/25 bg-teal-700/10 text-teal-600">
            <Palette className="h-4 w-4" />
          </span>
          <div>
            <h2 className="text-base font-bold text-zinc-900">
              {t3("Aparência (8 Temas Visuais)", "Appearance (8 Visual Themes)", "Apparence (8 Thèmes Visuels)")}
            </h2>
            <p className="text-xs text-zinc-500">
              {t3(
                "Escolha entre modos claros, escuros, vidro Aurora, COMFAR 4 ou Ubuntu Yaru com contraste optimizado.",
                "Switch between Light, Dark, Aurora Glass, COMFAR 4, or Ubuntu Yaru with WCAG contrast.",
                "Choisissez entre modes clairs, sombres, Aurora Glass, COMFAR 4 ou Ubuntu Yaru.",
              )}
            </p>
          </div>
        </div>

        <div className="grid min-w-0 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => handleSelectTheme(opt.id)}
                className={cn(
                  "group relative flex min-w-0 w-full flex-col gap-3 rounded-2xl border p-3.5 text-left transition",
                  active
                    ? "border-emerald-500 bg-emerald-50/40 ring-2 ring-emerald-500/30"
                    : "border-zinc-200 bg-zinc-50/50 hover:border-zinc-300 hover:bg-zinc-100/70",
                )}
              >
                {active ? (
                  <span className="va-preserve-ink absolute right-3 top-3 z-10 flex h-5 w-5 items-center justify-center rounded-full bg-emerald-700 text-white shadow-sm">
                    <Check className="h-3 w-3" />
                  </span>
                ) : null}

                <ThemePreviewThumbnail opt={opt} />

                <div className="min-w-0">
                  <p className="truncate text-sm font-bold text-zinc-900">
                    {t3(opt.labelPt, opt.labelEn, opt.labelFr)}
                  </p>
                  <p className="truncate text-xs text-zinc-500">
                    {t3(opt.descPt, opt.descEn, opt.descFr)}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      </Card>

      {/* Secção 2: Guias Práticos, Voz & Feedback Sonoro */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-amber-500/25 bg-amber-700/10 text-amber-600">
              <Compass className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-base font-bold text-zinc-900">
                {t3("Voz Interactiva, Guias Passo a Passo & Som", "Interactive Voice, Step Guides & Sound", "Voix Interactive, Guides & Audio")}
              </h2>
              <p className="text-xs text-zinc-500">
                {t3(
                  `${preferences.seenGuides.length} ecrãs já marcados como vistos nesta estação.`,
                  `${preferences.seenGuides.length} screen walkthroughs marked as seen on this browser.`,
                  `${preferences.seenGuides.length} guides d'écran déjà consultés sur cet appareil.`,
                )}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleTestVoice}
              className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-1.5 text-xs font-semibold text-zinc-700 transition hover:bg-zinc-50"
            >
              {voiceStatus === "speaking" ? <VolumeX className="h-3.5 w-3.5 text-rose-500" /> : <Volume2 className="h-3.5 w-3.5 text-emerald-500" />}
              {voiceStatus === "speaking"
                ? t3("Parar Teste de Voz", "Stop Voice Test", "Arrêter le Test")
                : t3("Testar Voz Agora", "Test Voice Now", "Tester la Voix")}
            </button>

            <button
              type="button"
              onClick={() => {
                resetAllGuides();
                toast.success(
                  t3(
                    "Todos os guias práticos e tour inicial foram reativados.",
                    "All per-screen practical guides and tour were re-enabled.",
                    "Tous les guides pratiques et la visite guidée ont été réactivés.",
                  ),
                );
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-1.5 text-xs font-semibold text-zinc-700 transition hover:bg-zinc-50"
            >
              <RotateCcw className="h-3.5 w-3.5 text-teal-600" />
              {t3("Reativar Todos os Guias", "Reset & Re-enable Guides", "Réactiver les Guides")}
            </button>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          <ToggleRow
            title={t3("Abrir Guia Prático automaticamente", "Auto-open Step Guide on new screens", "Ouvrir automatiquement les guides")}
            description={t3(
              "Exibe o diálogo orientador na primeira visita a cada módulo.",
              "Displays the practical walkthrough box the first time you visit each module.",
              "Affiche l'assistant pratique lors de votre première visite sur chaque écran.",
            )}
            checked={preferences.autoShowScreenGuides}
            onToggle={() => updatePreferences({ autoShowScreenGuides: !preferences.autoShowScreenGuides })}
          />

          <ToggleRow
            title={t3("Leitura automática por voz (TTS)", "Auto-play voice narration", "Lecture vocale automatique")}
            description={t3(
              "Inicia a narração falada automaticamente ao abrir um Guia Prático.",
              "Starts reading the guide aloud immediately when opened.",
              "Démarre automatiquement la lecture vocale à l'ouverture d'un guide.",
            )}
            checked={preferences.voiceAutoRead}
            onToggle={() => updatePreferences({ voiceAutoRead: !preferences.voiceAutoRead })}
          />

          <ToggleRow
            title={t3("Feedback sonoro e alertas de chat", "Notification & chat sound cues", "Alertes sonores & notifications")}
            description={t3(
              "Activa sinais acústicos discretos em novas mensagens e confirmações.",
              "Plays subtle audio feedback for incoming collaboration messages.",
              "Active les notifications sonores discrètes pour le chat d'équipe.",
            )}
            checked={preferences.soundEffects}
            onToggle={() => {
              const next = !preferences.soundEffects;
              updatePreferences({ soundEffects: next });
              if (next) {
                window.setTimeout(() => playChatNotificationSound(), 50);
              }
            }}
          />

          <div className="flex items-center justify-between gap-4 rounded-xl border border-zinc-200 bg-zinc-50/70 px-4 py-3">
            <div>
              <p className="text-sm font-semibold text-zinc-900">
                {t3("Velocidade da narração", "Voice speech rate", "Vitesse vocale")}
              </p>
              <p className="text-xs text-zinc-500">
                {t3("Ritmo da voz sintética nos guias.", "Playback cadence across guides.", "Cadence de la voix synthétique.")}
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              {[
                { rate: 0.85, label: "0.85x" },
                { rate: 1.0, label: "1.0x" },
                { rate: 1.15, label: "1.15x" },
              ].map((item) => {
                const selected = Math.abs(preferences.voiceRate - item.rate) < 0.05;
                return (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => updatePreferences({ voiceRate: item.rate })}
                    className={cn(
                      "rounded-lg border px-2.5 py-1 text-xs font-semibold transition",
                      selected
                        ? "va-preserve-ink border-emerald-500 bg-emerald-600 text-white"
                        : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-100",
                    )}
                  >
                    {item.label}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </Card>

      {/* Secção 3: Idioma, Moeda & Cópia de Segurança */}
      <div className="grid min-w-0 gap-6 lg:grid-cols-2">
        <Card className="min-w-0 space-y-4">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-blue-500/25 bg-blue-500/10 text-blue-600">
              <Globe2 className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-base font-bold text-zinc-900">
                {t3("Idioma & Moeda de Trabalho", "Language & Reporting Currency", "Langue & Devise de Travail")}
              </h2>
              <p className="text-xs text-zinc-500">
                {t3("Sincronizado com o perfil da sua conta.", "Synced across dashboards and exports.", "Synchronisé sur tous vos tableaux.")}
              </p>
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
              {t3("Idioma da Interface & Guias", "Interface & Voice Language", "Langue de l'Interface")}
            </p>
            <div className="grid grid-cols-3 gap-2">
              {LOCALE_OPTIONS.map((item) => {
                const selected = locale === item.value;
                return (
                  <button
                    key={item.value}
                    type="button"
                    onClick={() => setLocale(item.value)}
                    className={cn(
                      "flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-xs font-semibold transition",
                      selected
                        ? "border-emerald-500 bg-emerald-700/15 text-emerald-700 ring-1 ring-emerald-500/40"
                        : "border-zinc-200 bg-zinc-50 text-zinc-700 hover:bg-zinc-100",
                    )}
                  >
                    <LocaleFlag flag={item.flag} className="h-4 w-4" />
                    <span>{item.name}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="space-y-2">
            <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-500">
              {t3("Moeda Base de Apresentação (29 Países)", "Default Display Currency (29 Markets)", "Devise d'Affichage (29 Marchés)")}
            </label>
            <select
              value={currency}
              onChange={(e) => setCurrency(normalizeCurrency(e.target.value))}
              className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3.5 py-2.5 text-sm font-medium text-zinc-800 outline-none focus:border-teal-500"
            >
              {CURRENCY_OPTIONS.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label} — {c.name} ({c.symbol})
                </option>
              ))}
            </select>
          </div>
        </Card>

        <Card className="flex flex-col justify-between space-y-4">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-500/25 bg-emerald-700/10 text-emerald-700">
              <SlidersHorizontal className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-base font-bold text-zinc-900">
                {t3("Cópia de Segurança das Preferências", "Preferences Backup & Restore", "Sauvegarde des Préférences")}
              </h2>
              <p className="text-xs text-zinc-500">
                {t3(
                  "Exporte ou restaure temas, idioma, moeda e configurações de voz entre dispositivos.",
                  "Export or restore theme, locale, currency, and voice preferences across devices.",
                  "Exportez ou restaurez thème, langue, devise et paramètres vocaux entre appareils.",
                )}
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4 text-xs text-zinc-600">
            <p className="font-semibold text-zinc-800">
              {t3("Estado actual:", "Current snapshot:", "Configuration actuelle :")}
            </p>
            <p className="mt-1">
              {t3("Tema:", "Theme:", "Thème :")} <strong>{theme}</strong> ·{" "}
              {t3("Idioma:", "Language:", "Langue :")} <strong>{locale.toUpperCase()}</strong> ·{" "}
              {t3("Moeda:", "Currency:", "Devise :")} <strong>{currency}</strong>
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={handleExportJson}
              className="va-preserve-ink inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-teal-700 px-4 py-2.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-600"
            >
              <Download className="h-4 w-4" />
              {t3("Exportar JSON", "Export JSON", "Exporter JSON")}
            </button>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-4 py-2.5 text-xs font-bold text-zinc-700 transition hover:bg-zinc-50"
            >
              <Upload className="h-4 w-4" />
              {t3("Restaurar Backup", "Restore Backup", "Restaurer JSON")}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="application/json,.json"
              onChange={(e) => void handleImportJson(e)}
              className="hidden"
            />
          </div>
        </Card>
      </div>
    </div>
  );
}
