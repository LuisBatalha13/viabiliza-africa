export const GEO_SECTOR_OPTIONS = [
  { value: "energy", pt: "Central Eléctrica / Energia Solar", en: "Power Plant / Solar Energy", fr: "Centrale Électrique / Solaire" },
  { value: "manufacturing", pt: "Indústria Transformadora", en: "Manufacturing Industry", fr: "Industrie Manufacturière" },
  { value: "agriculture", pt: "Agricultura / Agro-Indústria", en: "Agriculture & Agribusiness", fr: "Agriculture & Agro-industrie" },
  { value: "agroindustry", pt: "Agroindústria & Transformação", en: "Agro-Processing", fr: "Agro-transformation" },
  { value: "transport", pt: "Logística, Transportes & Porto Seco", en: "Logistics, Transport & Dry Port", fr: "Logistique, Transports & Port Sec" },
  { value: "mining", pt: "Mineração & Minerais Críticos", en: "Mining & Critical Minerals", fr: "Mines & Minéraux Critiques" },
  { value: "water_sanitation", pt: "Água & Saneamento", en: "Water & Sanitation", fr: "Eau & Assainissement" },
  { value: "technology", pt: "Fintech / Infraestrutura Digital", en: "Fintech & Digital Infrastructure", fr: "Fintech & Infrastructure Numérique" },
  { value: "tourism", pt: "Turismo & Hotelaria", en: "Tourism & Hospitality", fr: "Tourisme & Hôtellerie" },
  { value: "services", pt: "Serviços Empresariais", en: "Business Services", fr: "Services aux Entreprises" },
] as const;

export const GEO_RADIUS_OPTIONS = [25, 50, 100, 150] as const;

export function formatGeoUsd(amount: number): string {
  if (!Number.isFinite(amount)) return "$0";
  if (amount >= 1_000_000_000) return `$${(amount / 1_000_000_000).toFixed(2)}B`;
  if (amount >= 1_000_000) return `$${(amount / 1_000_000).toFixed(2)}M`;
  if (amount >= 1_000) return `$${(amount / 1_000).toFixed(0)}k`;
  return `$${amount.toFixed(0)}`;
}
