"use client";

import type { ReactNode } from "react";

import { EditorialCalendarPill } from "@/components/ui/editorial-calendar-pill";
import { cn } from "@/lib/utils/cn";

interface EditorialPageHeaderProps {
  brand?: string;
  eyebrow: string;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  showCalendar?: boolean;
  className?: string;
}

/**
 * Cabeçalho editorial global em Preto Vidrado (.va-obsidian-hero)
 * com calendário ao vivo e hierarquia tipográfica Wise-Minimal.
 */
export function EditorialPageHeader({
  brand = "VIABILIZA+",
  eyebrow,
  title,
  subtitle,
  actions,
  showCalendar = true,
  className,
}: EditorialPageHeaderProps) {
  return (
    <header
      className={cn(
        "va-obsidian-hero flex flex-col gap-4 p-5 lg:flex-row lg:items-center lg:justify-between",
        className,
      )}
    >
      <div className="min-w-0 space-y-1.5">
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-display text-lg font-extrabold tracking-[-0.03em] text-white sm:text-xl">
            {brand}
          </span>
          <span className="border-l border-white/15 pl-3 font-display text-[10px] font-semibold uppercase tracking-[0.16em] text-[#B4BEB9]">
            {eyebrow}
          </span>
        </div>
        <h1 className="font-display text-xl font-bold tracking-[-0.02em] text-white sm:text-2xl">
          {title}
        </h1>
        {subtitle ? (
          <p className="max-w-2xl text-xs leading-relaxed text-[#B4BEB9] sm:text-sm">
            {subtitle}
          </p>
        ) : null}
      </div>

      <div className="flex shrink-0 flex-wrap items-center gap-2.5">
        {showCalendar ? <EditorialCalendarPill variant="dark" /> : null}
        {actions}
      </div>
    </header>
  );
}
