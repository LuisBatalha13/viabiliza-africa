export const SUPPORTED_CURRENCIES = [
  "AOA",
  "USD",
  "EUR",
  "ZAR",
  "NGN",
  "KES",
  "RWF",
  "EGP",
  "XOF",
  "XAF",
  "MZN",
  "BWP",
  "NAD",
  "ZMW",
  "TZS",
  "CDF",
  "ZWG",
  "MGA",
  "MWK",
  "MUR",
  "SZL",
  "LSL",
  "SCR",
  "KMF",
  "GHS",
  "MAD",
  "ETB",
  "UGX",
  "CVE",
] as const;

export type DisplayCurrency = (typeof SUPPORTED_CURRENCIES)[number];

export const DEFAULT_CURRENCY: DisplayCurrency = "AOA";

export const CURRENCY_STORAGE_KEY = "viabiliza-currency";

/** Taxas pan-africanas alinhadas ao pivot USD de fx_service.py (unidades por 1 USD). */
export const UNITS_PER_USD: Record<DisplayCurrency, number> = {
  USD: 1.0,
  EUR: 0.92,
  AOA: 915.0,
  ZAR: 18.2,
  NGN: 1580.0,
  KES: 129.0,
  RWF: 1360.0,
  EGP: 49.5,
  XOF: 603.5,
  XAF: 603.5,
  MZN: 63.9,
  BWP: 13.6,
  NAD: 18.2,
  ZMW: 26.8,
  TZS: 2680.0,
  CDF: 2840.0,
  ZWG: 25.6,
  MGA: 4560.0,
  MWK: 1735.0,
  MUR: 46.2,
  SZL: 18.2,
  LSL: 18.2,
  SCR: 13.7,
  KMF: 452.5,
  GHS: 15.8,
  MAD: 9.9,
  ETB: 120.0,
  UGX: 3690.0,
  CVE: 101.4,
};

const SUPPORTED_SET = new Set<string>(SUPPORTED_CURRENCIES);

export function normalizeCurrency(code: string | null | undefined): DisplayCurrency {
  const upper = (code ?? DEFAULT_CURRENCY).trim().toUpperCase();
  if (SUPPORTED_SET.has(upper)) return upper as DisplayCurrency;
  return DEFAULT_CURRENCY;
}

export function convertCurrency(
  amount: number,
  fromCurrency: string,
  toCurrency: DisplayCurrency,
): number {
  const from = normalizeCurrency(fromCurrency);
  if (from === toCurrency) return amount;
  const fromUnits = UNITS_PER_USD[from] ?? 1.0;
  const toUnits = UNITS_PER_USD[toCurrency] ?? 1.0;
  return (amount / fromUnits) * toUnits;
}

export function getStoredCurrency(): DisplayCurrency {
  if (typeof window === "undefined") return DEFAULT_CURRENCY;
  return normalizeCurrency(window.localStorage.getItem(CURRENCY_STORAGE_KEY));
}

export function storeCurrency(currency: DisplayCurrency) {
  window.localStorage.setItem(CURRENCY_STORAGE_KEY, currency);
}
