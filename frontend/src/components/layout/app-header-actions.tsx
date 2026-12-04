"use client";

import Link from "next/link";
import { GraduationCap } from "lucide-react";

import { UserMenu } from "@/components/layout/user-menu";
import { CurrencySelector } from "@/components/layout/currency-selector";
import { LocaleSelector } from "@/components/layout/locale-selector";
import { NotificationCenter } from "@/components/layout/notification-center";
import { ThemeSelector } from "@/components/layout/theme-selector";
import { useI18n } from "@/components/providers/locale-provider";
import type { User } from "@/lib/types/auth";

interface AppHeaderActionsProps {
  user: User;
  onLogout: () => void | Promise<void>;
}

export function AppHeaderActions({ user, onLogout }: AppHeaderActionsProps) {
  const { locale } = useI18n();
  return (
    <div className="flex items-center gap-1.5 sm:gap-2.5">
      <Link
        href="/academia"
        title={locale === "en" ? "ViabilizA+ Academia Reference Manual (MIT / SADC)" : "Manual Didático ViabilizA+ Academia (MIT / SADC)"}
        className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-[#0B2265] transition hover:bg-amber-100"
      >
        <GraduationCap className="h-3.5 w-3.5 text-amber-600" />
        <span className="hidden sm:inline">Manual Academia</span>
      </Link>
      <NotificationCenter />
      <ThemeSelector />
      <div className="hidden md:flex items-center gap-2">
        <CurrencySelector />
        <LocaleSelector />
      </div>
      <UserMenu user={user} onLogout={onLogout} />
    </div>
  );
}
