"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Palette } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { THEME_OPTIONS, useTheme, type AppTheme } from "@/components/providers/theme-provider";
import { tri } from "@/i18n/tri";

export function ThemeSelector() {
  const { theme, setTheme } = useTheme();
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onDown(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, []);

  const active = THEME_OPTIONS.find((t) => t.id === theme) ?? THEME_OPTIONS[0];

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        title={t3("Trocar esquema de cores / tema", "Switch visual color theme", "Changer le thème visuel")}
        className="va-header-pill inline-flex h-8 items-center gap-1.5 rounded-lg border border-slate-300/70 bg-white/90 px-2.5 text-xs font-semibold text-slate-800 shadow-xs transition hover:bg-slate-100"
      >
        <span
          className="h-3 w-3 rounded-xs border border-black/20"
          style={{ backgroundColor: active.bgSwatch }}
        />
        <Palette className="h-3.5 w-3.5 opacity-75" />
        <span className="hidden xl:inline">
          {t3(active.shortLabel, active.shortLabelEn ?? active.shortLabel, active.shortLabelFr ?? active.shortLabel)}
        </span>
      </button>

      {open ? (
        <div className="va-light-surface absolute right-0 top-10 z-50 max-h-96 w-72 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl">
          <div className="px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            {t3("Tema Visual (8 Estilos)", "Visual Theme (8 Styles)", "Thème Visuel (8 Styles)")}
          </div>
          {THEME_OPTIONS.map((opt) => {
            const selected = opt.id === theme;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => {
                  setTheme(opt.id as AppTheme);
                  setOpen(false);
                }}
                className={`flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-xs transition ${
                  selected
                    ? "bg-slate-900 font-bold text-white"
                    : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span className="flex min-w-0 items-center gap-2.5">
                  <span className="flex shrink-0 overflow-hidden rounded-xs border border-black/20">
                    <span className="h-4 w-2" style={{ backgroundColor: opt.bgSwatch }} />
                    <span className="h-4 w-2" style={{ backgroundColor: opt.tileSwatch }} />
                    <span className="h-4 w-2" style={{ backgroundColor: opt.accentSwatch }} />
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate">{t3(opt.labelPt, opt.labelEn, opt.labelFr)}</span>
                    <span className={`block truncate text-[10px] font-normal ${selected ? "text-slate-300" : "text-slate-500"}`}>
                      {t3(opt.descPt, opt.descEn, opt.descFr)}
                    </span>
                  </span>
                </span>
                {selected ? <Check className="h-3.5 w-3.5 shrink-0 text-amber-400" /> : null}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
