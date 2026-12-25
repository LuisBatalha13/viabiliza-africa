"use client";

import type { ComponentType } from "react";

import { cn } from "@/lib/utils/cn";

export type GlassIconTone = "emerald" | "slate" | "amber" | "rose";

const TONE_CLASSES: Record<GlassIconTone, string> = {
  emerald:
    "border-emerald-700/15 bg-emerald-50/75 text-emerald-800 dark:border-emerald-500/25 dark:bg-emerald-950/55 dark:text-emerald-200",
  slate:
    "border-black/[0.08] bg-white/80 text-slate-800 dark:border-white/[0.12] dark:bg-white/[0.06] dark:text-slate-200",
  amber:
    "border-amber-700/15 bg-amber-50/80 text-amber-800 dark:border-amber-500/25 dark:bg-amber-950/50 dark:text-amber-200",
  rose:
    "border-rose-700/15 bg-rose-50/80 text-rose-800 dark:border-rose-500/25 dark:bg-rose-950/50 dark:text-rose-200",
};

const SIZE_CLASSES = {
  sm: "h-8 w-8 rounded-lg",
  md: "h-10 w-10 rounded-xl",
  lg: "h-11 w-11 rounded-2xl",
} as const;

export interface GlassIconProps {
  icon: ComponentType<{ className?: string; weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone" }>;
  tone?: GlassIconTone;
  size?: keyof typeof SIZE_CLASSES;
  iconClassName?: string;
  className?: string;
}

/**
 * Ícone vidrado (Smoked Frosted Glass Squircle + Phosphor Duotone).
 * Zero néon, profundidade subtil em duas camadas com borda hairline e reflexo superior.
 */
export function GlassIcon({
  icon: Icon,
  tone = "emerald",
  size = "md",
  iconClassName,
  className,
}: GlassIconProps) {
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center justify-center border backdrop-blur-md shadow-[inset_0_1px_0_rgba(255,255,255,0.85),0_1px_3px_rgba(15,23,42,0.06)] transition-colors duration-150 ease-out",
        SIZE_CLASSES[size],
        TONE_CLASSES[tone],
        className,
      )}
    >
      <Icon weight="duotone" className={cn(size === "sm" ? "h-4 w-4" : "h-5 w-5", iconClassName)} />
    </span>
  );
}
