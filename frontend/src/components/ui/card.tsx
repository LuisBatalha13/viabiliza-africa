import type { ReactNode } from "react";

import { cn } from "@/lib/utils/cn";

export function Card({
  children,
  className,
  variant = "default",
}: {
  children: ReactNode;
  className?: string;
  variant?: "default" | "panel";
}) {
  return (
    <div
      className={cn(
        variant === "panel"
          ? "va-project-panel rounded-2xl border border-black/[0.08] bg-white/90 backdrop-blur-xl shadow-[inset_0_1px_0_rgba(255,255,255,0.9),0_1px_3px_rgba(15,23,42,0.05)] p-3 sm:p-4 dark:border-white/[0.10] dark:bg-[#111715]/92"
          : "rounded-2xl border border-black/[0.08] bg-[#FFFFFF]/90 backdrop-blur-xl p-5 shadow-[inset_0_1px_0_rgba(255,255,255,0.9),0_1px_3px_rgba(15,23,42,0.04)] dark:border-white/[0.10] dark:bg-[#111715]/92",
        className,
      )}
    >
      {children}
    </div>
  );
}

export function CardHeader({
  title,
  description,
  action,
  eyebrow,
  compact = false,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  eyebrow?: string;
  compact?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex items-start justify-between gap-3 border-b border-[var(--border)]",
        compact ? "mb-3 pb-2" : "mb-5 pb-4",
      )}
    >
      <div className="min-w-0">
        {eyebrow ? (
          <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#047857]">{eyebrow}</p>
        ) : null}
        <h2 className={cn("font-display font-semibold tracking-[-0.02em] text-[#111312]", compact ? "text-base" : "text-lg")}>
          {title}
        </h2>
        {description ? (
          <p className={cn("text-[#525B56]", compact ? "mt-0.5 text-xs" : "mt-1 text-sm")}>{description}</p>
        ) : null}
      </div>
      {action}
    </div>
  );
}
