"use client";

import { useMemo } from "react";
import { CalendarBlank } from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { cn } from "@/lib/utils/cn";

export function EditorialCalendarPill({
  variant = "light",
  className,
}: {
  variant?: "light" | "dark";
  className?: string;
}) {
  const { intlLocale } = useI18n();

  const { dateStr, weekday } = useMemo(() => {
    const now = new Date();
    return {
      dateStr: now
        .toLocaleDateString(intlLocale, {
          day: "2-digit",
          month: "short",
          year: "numeric",
        })
        .replace(/\./g, "")
        .toUpperCase(),
      weekday: now.toLocaleDateString(intlLocale, { weekday: "long" }).toUpperCase(),
    };
  }, [intlLocale]);

  return (
    <div
      className={cn(
        "inline-flex items-center gap-2 rounded-xl border px-3 py-1.5 backdrop-blur-md",
        variant === "dark"
          ? "border-white/[0.12] bg-white/[0.06] text-white"
          : "border-black/[0.08] bg-white/85 text-[#111312] dark:border-white/[0.10] dark:bg-white/[0.06] dark:text-[#F3F6F4]",
        className,
      )}
    >
      <CalendarBlank
        className={cn(
          "h-3.5 w-3.5 shrink-0",
          variant === "dark" ? "text-white/75" : "text-[#525B56] dark:text-[#B4BEB9]",
        )}
        weight="duotone"
      />
      <div className="leading-tight">
        <p className="font-mono text-[10px] font-semibold tracking-[0.06em]">{dateStr}</p>
        <p
          className={cn(
            "text-[8px] font-medium tracking-[0.12em]",
            variant === "dark" ? "text-[#B4BEB9]" : "text-[#6B7570] dark:text-[#8B9892]",
          )}
        >
          {weekday}
        </p>
      </div>
    </div>
  );
}
