/**
 * Safe numeric formatting helpers to prevent runtime TypeErrors when API/DB payloads
 * return null, undefined, NaN, Infinity, or numeric strings.
 */

export function toFiniteNumber(value: unknown): number | null {
  if (value === null || value === undefined || value === "") return null;
  const n = typeof value === "number" ? value : Number(value);
  return Number.isFinite(n) ? n : null;
}

export function safeFixed(
  value: unknown,
  decimals = 2,
  fallback = "—",
): string {
  const n = toFiniteNumber(value);
  if (n === null) return fallback;
  return n.toFixed(decimals);
}

export function safeLocale(
  value: unknown,
  locales?: string | string[],
  options?: Intl.NumberFormatOptions,
  fallback = "—",
): string {
  const n = toFiniteNumber(value);
  if (n === null) return fallback;
  try {
    return n.toLocaleString(locales, options);
  } catch {
    return n.toLocaleString(undefined, options);
  }
}

export function safePct(
  value: unknown,
  decimals = 1,
  fallback = "—",
): string {
  const n = toFiniteNumber(value);
  if (n === null) return fallback;
  return `${n.toFixed(decimals)}%`;
}

export function safeArray<T>(value: unknown): T[] {
  return Array.isArray(value) ? (value as T[]) : [];
}
