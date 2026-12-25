"use client";

import Link from "next/link";
import { GraduationCap, HelpCircle } from "lucide-react";

import { UserMenu } from "@/components/layout/user-menu";
import { CurrencySelector } from "@/components/layout/currency-selector";
import { LocaleSelector } from "@/components/layout/locale-selector";
import { NotificationCenter } from "@/components/layout/notification-center";
import { ThemeSelector } from "@/components/layout/theme-selector";
import { useI18n } from "@/components/providers/locale-provider";
import { dispatchOpenScreenGuide } from "@/features/onboarding/components/screen-guide-dialog";
import { tri } from "@/i18n/tri";
import type { User } from "@/lib/types/auth";

interface AppHeaderActionsProps {
  user: User;
  onLogout: () => void | Promise<void>;
}

export function AppHeaderActions({ user, onLogout }: AppHeaderActionsProps) {
  const { locale } = useI18n();
  return (
    <div className="flex items-center gap-1.5 sm:gap-2">
      <button
        type="button"
        onClick={dispatchOpenScreenGuide}
        title={tri(
          locale,
          "Abrir Guia Prático Passo a Passo com Voz",
          "Open Step-by-Step Voice Guide",
          "Ouvrir le Guide Pratique Vocal",
        )}
        aria-label={tri(locale, "Guia Prático do Ecrã", "Screen Guide", "Guide de l'Écran")}
        className="va-header-pill inline-flex h-8 w-8 items-center justify-center rounded-lg border border-black/[0.08] bg-white/90 text-[#525B56] transition-colors hover:bg-white hover:text-[#111312]"
      >
        <HelpCircle className="h-4 w-4" />
      </button>
      <Link
        href="/academia"
        title={tri(
          locale,
          "Manual Didático ViabilizA+ Academia (MIT / SADC)",
          "ViabilizA+ Academia Reference Manual (MIT / SADC)",
          "Manuel Didactique ViabilizA+ Academia (MIT / SADC)",
        )}
        className="va-header-pill hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-black/[0.08] bg-white/90 px-2.5 py-1.5 text-xs font-semibold text-[#111312] transition-colors hover:bg-white"
      >
        <GraduationCap className="h-3.5 w-3.5 text-[#525B56]" />
        <span className="hidden md:inline">{tri(locale, "Manual", "Guide", "Manuel")}</span>
      </Link>
      <NotificationCenter />
      <div className="hidden sm:block">
        <ThemeSelector />
      </div>
      <div className="hidden md:flex items-center gap-1.5">
        <CurrencySelector />
        <LocaleSelector />
      </div>
      <UserMenu user={user} onLogout={onLogout} />
    </div>
  );
}
