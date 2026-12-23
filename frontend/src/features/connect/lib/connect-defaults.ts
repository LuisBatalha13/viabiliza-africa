export type ConnectTab =
  | "standardizer"
  | "cost_db"
  | "costing"
  | "gateway"
  | "vmico"
  | "contabiliza";

export interface ConnectCountryOption {
  code: string;
  pt: string;
  en: string;
  fr: string;
}

export const CONNECT_COUNTRIES: ConnectCountryOption[] = [
  { code: "AO", pt: "Angola (AOA)", en: "Angola (AOA)", fr: "Angola (AOA)" },
  { code: "ZA", pt: "África do Sul (ZAR)", en: "South Africa (ZAR)", fr: "Afrique du Sud (ZAR)" },
  { code: "MZ", pt: "Moçambique (MZN)", en: "Mozambique (MZN)", fr: "Mozambique (MZN)" },
  { code: "NA", pt: "Namíbia (NAD)", en: "Namibia (NAD)", fr: "Namibie (NAD)" },
  { code: "BW", pt: "Botswana (BWP)", en: "Botswana (BWP)", fr: "Botswana (BWP)" },
  { code: "ZM", pt: "Zâmbia (ZMW)", en: "Zambia (ZMW)", fr: "Zambie (ZMW)" },
  { code: "NG", pt: "Nigéria (NGN)", en: "Nigeria (NGN)", fr: "Nigeria (NGN)" },
  { code: "CV", pt: "Cabo Verde (CVE)", en: "Cape Verde (CVE)", fr: "Cap-Vert (CVE)" },
];

export function buildDefaultInvoiceLinesJson(locale: string): string {
  const isEn = locale === "en";
  const isFr = locale === "fr";
  const lines = isEn
    ? [
        { description: "Portland Cement 50kg", quantity: 120, unit_price: 6200 },
        { description: "CEM II Cement 50kg", quantity: 80, unit_price: 6350 },
        { description: "Ribbed Steel Rebar (ton)", quantity: 4, unit_price: 890000 },
        { description: "Road Diesel (liter)", quantity: 500, unit_price: 305 },
      ]
    : isFr
      ? [
          { description: "Ciment Portland 50kg", quantity: 120, unit_price: 6200 },
          { description: "Ciment CEM II 50kg", quantity: 80, unit_price: 6350 },
          { description: "Acier à béton nervuré (t)", quantity: 4, unit_price: 890000 },
          { description: "Gazole routier (litre)", quantity: 500, unit_price: 305 },
        ]
      : [
          { description: "Cimento Portland 50kg", quantity: 120, unit_price: 6200 },
          { description: "Cimento CEM II", quantity: 80, unit_price: 6350 },
          { description: "Varão de aço nervurado", quantity: 4, unit_price: 890000 },
          { description: "Gasóleo rodoviário", quantity: 500, unit_price: 305 },
        ];
  return JSON.stringify(lines, null, 2);
}
