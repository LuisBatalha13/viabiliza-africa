import type { AppLocale } from "./index";

/** Helper compacto trilingue (PT / EN / FR) para componentes TSX. */
export function tri(locale: AppLocale | string, pt: string, en: string, fr?: string): string {
  if (locale === "en") return en;
  if (locale === "fr") return fr ?? en;
  return pt;
}
