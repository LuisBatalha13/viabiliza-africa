import { cn } from "@/lib/utils/cn";

const variants = {
  default: "border border-black/[0.07] bg-zinc-100/85 text-zinc-700 backdrop-blur-sm",
  success: "border border-emerald-700/15 bg-emerald-50/85 text-emerald-800 backdrop-blur-sm",
  warning: "border border-amber-700/15 bg-amber-50/85 text-amber-800 backdrop-blur-sm",
  danger: "border border-rose-700/15 bg-rose-50/85 text-rose-800 backdrop-blur-sm",
  info: "border border-slate-700/15 bg-slate-100/85 text-slate-700 backdrop-blur-sm",
} as const;

export function Badge({
  children,
  variant = "default",
  className,
}: {
  children: React.ReactNode;
  variant?: keyof typeof variants;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        variants[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
