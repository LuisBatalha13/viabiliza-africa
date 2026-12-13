export interface QuickProjectInputValues {
  name: string;
  country: string;
  currency?: string;
  sector: string;
  investment_amount: string;
  project_horizon_years?: number;
  company_name?: string;
  description?: string;
  client_company_id?: string | null;
  study_tier?: string;
  project_mode?: string;
}

export const QUICK_DEFAULT_CURRENCY_BY_COUNTRY: Record<string, string> = {
  AO: "AOA",
  ZA: "ZAR",
  NG: "NGN",
  KE: "KES",
  GH: "GHS",
  MZ: "MZN",
  TZ: "TZS",
  SN: "XOF",
  CI: "XOF",
  CM: "XAF",
  GA: "XAF",
  EG: "EGP",
  MA: "MAD",
  ET: "ETB",
  BW: "BWP",
  NA: "NAD",
  RW: "RWF",
  UG: "UGX",
  ZM: "ZMW",
  CD: "CDF",
  ZW: "ZWG",
  MG: "MGA",
  MW: "MWK",
  MU: "MUR",
  SZ: "SZL",
  LS: "LSL",
  SC: "SCR",
  KM: "KMF",
  CV: "CVE",
};

function sanitizeMoneyString(raw: string): string {
  const cleaned = String(raw ?? "")
    .trim()
    .replace(/\s+/g, "")
    .replace(/[^\d.,-]/g, "");
  if (!cleaned) return "";
  if (cleaned.includes(",") && cleaned.includes(".")) {
    return cleaned.lastIndexOf(",") > cleaned.lastIndexOf(".")
      ? cleaned.replace(/\./g, "").replace(",", ".")
      : cleaned.replace(/,/g, "");
  }
  if (cleaned.includes(",")) {
    const parts = cleaned.split(",");
    if (parts[1] && parts[1].length === 3 && parts.length === 2) {
      return cleaned.replace(",", "");
    }
    return cleaned.replace(",", ".");
  }
  if (/^\d{1,3}(\.\d{3})+$/.test(cleaned)) {
    return cleaned.replace(/\./g, "");
  }
  return cleaned;
}

export function buildQuickCreatePayload(input: QuickProjectInputValues) {
  const country = (input.country || "AO").trim().toUpperCase();
  const currency = (
    input.currency ||
    QUICK_DEFAULT_CURRENCY_BY_COUNTRY[country] ||
    "USD"
  )
    .trim()
    .toUpperCase();
  const trimmedName = input.name.trim();
  const companyName = input.company_name?.trim() || trimmedName;
  const normalizedInvestment = sanitizeMoneyString(input.investment_amount) || "1000000";
  const horizon = Math.max(1, Math.min(50, Number(input.project_horizon_years) || 5));

  return {
    quick_mode: true as const,
    name: trimmedName,
    company_name: companyName,
    sector: input.sector,
    country,
    currency,
    investment_amount: normalizedInvestment,
    project_horizon_years: horizon,
    description: input.description?.trim() || undefined,
    client_company_id: input.client_company_id || undefined,
    study_tier: input.study_tier || "full_feasibility",
    project_mode: input.project_mode || "greenfield",
    promoter_type: "private_corporate",
  };
}
