import { forwardRef, type InputHTMLAttributes } from "react";

import { cn } from "@/lib/utils/cn";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, label, error, id, ...props }, ref) => (
    <label className="block">
      {label ? (
        <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-zinc-500">{label}</span>
      ) : null}
      <input
        ref={ref}
        id={id}
        className={cn(
          "w-full rounded-xl border border-black/[0.09] bg-white px-3.5 py-2.5 text-sm text-[#111312] shadow-sm outline-none transition-colors duration-150 ease-out placeholder:text-zinc-400",
          "focus:border-[#059669] focus:ring-2 focus:ring-[#059669]/20",
          "dark:[&:-webkit-autofill]:shadow-[inset_0_0_0_1000px_#161A19] dark:[&:-webkit-autofill]:[-webkit-text-fill-color:#F3F6F4]",
          error && "border-red-400 focus:border-red-400 focus:ring-red-100",
          className,
        )}
        {...props}
      />
      {error ? <p className="mt-1 text-xs text-red-500">{error}</p> : null}
    </label>
  ),
);
Input.displayName = "Input";
