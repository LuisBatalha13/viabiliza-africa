import type { DisplayCurrency } from "@/lib/currency";

export type CurrencyOption = {
  value: DisplayCurrency;
  label: string;
  name: string;
  symbol: string;
};

export const CURRENCY_OPTIONS: CurrencyOption[] = [
  { value: "AOA", label: "AOA", name: "Kwanza (AO)", symbol: "Kz" },
  { value: "USD", label: "USD", name: "US Dollar", symbol: "$" },
  { value: "EUR", label: "EUR", name: "Euro", symbol: "€" },
  { value: "ZAR", label: "ZAR", name: "Rand (ZA)", symbol: "R" },
  { value: "NGN", label: "NGN", name: "Naira (NG)", symbol: "₦" },
  { value: "KES", label: "KES", name: "Shilling (KE)", symbol: "KSh" },
  { value: "RWF", label: "RWF", name: "Franc (RW)", symbol: "FRw" },
  { value: "EGP", label: "EGP", name: "Pound (EG)", symbol: "E£" },
  { value: "XOF", label: "XOF", name: "CFA UEMOA (SN/CI)", symbol: "CFA" },
  { value: "XAF", label: "XAF", name: "CFA CEMAC (CM/GA)", symbol: "FCFA" },
  { value: "MZN", label: "MZN", name: "Metical (MZ)", symbol: "MT" },
  { value: "BWP", label: "BWP", name: "Pula (BW)", symbol: "P" },
  { value: "NAD", label: "NAD", name: "Dollar (NA)", symbol: "N$" },
  { value: "ZMW", label: "ZMW", name: "Kwacha (ZM)", symbol: "ZK" },
  { value: "TZS", label: "TZS", name: "Shilling (TZ)", symbol: "TSh" },
  { value: "CDF", label: "CDF", name: "Franc (CD)", symbol: "FC" },
  { value: "ZWG", label: "ZWG", name: "ZiG (ZW)", symbol: "ZiG" },
  { value: "MGA", label: "MGA", name: "Ariary (MG)", symbol: "Ar" },
  { value: "MWK", label: "MWK", name: "Kwacha (MW)", symbol: "MK" },
  { value: "MUR", label: "MUR", name: "Rupee (MU)", symbol: "Rs" },
  { value: "SZL", label: "SZL", name: "Lilangeni (SZ)", symbol: "L" },
  { value: "LSL", label: "LSL", name: "Loti (LS)", symbol: "L" },
  { value: "SCR", label: "SCR", name: "Rupee (SC)", symbol: "SR" },
  { value: "KMF", label: "KMF", name: "Franc (KM)", symbol: "CF" },
  { value: "GHS", label: "GHS", name: "Cedi (GH)", symbol: "₵" },
  { value: "MAD", label: "MAD", name: "Dirham (MA)", symbol: "DH" },
  { value: "ETB", label: "ETB", name: "Birr (ET)", symbol: "Br" },
  { value: "UGX", label: "UGX", name: "Shilling (UG)", symbol: "USh" },
  { value: "CVE", label: "CVE", name: "Escudo (CV)", symbol: "$" },
];

export function getCurrencyOption(code: DisplayCurrency): CurrencyOption {
  return CURRENCY_OPTIONS.find((item) => item.value === code) ?? CURRENCY_OPTIONS[0];
}
