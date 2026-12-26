import { en } from "./messages/en";
import { fr } from "./messages/fr";
import { pt, type Messages } from "./messages/pt";

export type AppLocale = "pt" | "en" | "fr";

export const STORAGE_KEY = "viabiliza-locale";

export const messages: Record<AppLocale, Messages> = { pt, en, fr };

export function getStoredLocale(): AppLocale {
  if (typeof window === "undefined") return "pt";
  const stored = window.localStorage.getItem(STORAGE_KEY);
  if (stored === "en" || stored === "fr") return stored;
  return "pt";
}

export function storeLocale(locale: AppLocale) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(STORAGE_KEY, locale);
}

export function getIntlLocale(locale: AppLocale): string {
  if (locale === "en") return "en-US";
  if (locale === "fr") return "fr-FR";
  return "pt-AO";
}

type MessageParams = Record<string, string | number>;

function resolvePath(obj: unknown, path: string): string | undefined {
  const value = path.split(".").reduce<unknown>((current, key) => {
    if (current && typeof current === "object" && key in (current as object)) {
      return (current as Record<string, unknown>)[key];
    }
    return undefined;
  }, obj);
  return typeof value === "string" ? value : undefined;
}

export function translate(
  locale: AppLocale,
  key: string,
  params?: MessageParams,
): string {
  const template = resolvePath(messages[locale], key) ?? resolvePath(messages.pt, key) ?? key;
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (_, name: string) =>
    params[name] !== undefined ? String(params[name]) : `{${name}}`,
  );
}
