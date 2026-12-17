import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";

const STATUS_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  draft: { pt: "Rascunho", en: "Draft", fr: "Brouillon" },
  in_progress: { pt: "Em Andamento", en: "In Progress", fr: "En cours" },
  under_review: { pt: "Em Revisão", en: "Under Review", fr: "En révision" },
  approved: { pt: "Aprovado", en: "Approved", fr: "Approuvé" },
  archived: { pt: "Arquivado", en: "Archived", fr: "Archivé" },
};

const SECTOR_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  agriculture: { pt: "Agricultura", en: "Agriculture", fr: "Agriculture" },
  livestock: { pt: "Pecuária", en: "Livestock", fr: "Élevage" },
  fisheries: { pt: "Pescas & Aquacultura", en: "Fisheries & Aquaculture", fr: "Pêche & Aquaculture" },
  mining: { pt: "Mineração", en: "Mining", fr: "Mines & Extraction" },
  agroindustry: { pt: "Agroindústria", en: "Agro-industry", fr: "Agro-industrie" },
  manufacturing: { pt: "Indústria", en: "Manufacturing", fr: "Industrie manufacturière" },
  services: { pt: "Serviços", en: "Services", fr: "Services" },
  energy: { pt: "Energia", en: "Energy & Renewables", fr: "Énergie & Renouvelables" },
  construction: { pt: "Construção & Obras Públicas", en: "Construction & Public Works", fr: "BTP & Construction" },
  roads_bridges: { pt: "Estradas, Pontes & Obras Viárias", en: "Roads, Bridges & Highways", fr: "Routes, Ponts & Voiries" },
  ports_maritime: { pt: "Portos & Terminais Marítimos", en: "Ports & Maritime Terminals", fr: "Ports & Terminaux maritimes" },
  airports: { pt: "Aeroportos & Infraestrutura Aeronáutica", en: "Airports & Aviation Infrastructure", fr: "Aéroports & Infrastructures aériennes" },
  water_sanitation: { pt: "Água, Saneamento & Utilities", en: "Water, Sanitation & Utilities", fr: "Eau, Assainissement & Services publics" },
  tourism: { pt: "Turismo & Hotelaria", en: "Tourism & Hospitality", fr: "Tourisme & Hôtellerie" },
  technology: { pt: "Tecnologia / Fintech", en: "Technology & Fintech", fr: "Technologie / Fintech" },
  health: { pt: "Saúde, Clínicas & Consultórios", en: "Healthcare & Clinics", fr: "Santé & Cliniques" },
  education: { pt: "Educação & Universidades", en: "Education & Universities", fr: "Éducation & Universités" },
  retail: { pt: "Retalho & Comércio", en: "Retail & Commerce", fr: "Commerce & Distribution" },
  transport: { pt: "Aviação, Transportes & Logística", en: "Aviation, Transport & Logistics", fr: "Aviation, Transports & Logistique" },
  real_estate: { pt: "Imobiliário", en: "Real Estate", fr: "Immobilier" },
  banking: { pt: "Banca", en: "Banking", fr: "Banque" },
  insurance: { pt: "Seguros", en: "Insurance", fr: "Assurance" },
  financial_services: { pt: "Serviços Financeiros & Bolsa", en: "Financial Services & Exchange", fr: "Services Financiers & Bourse" },
  telecom: { pt: "Telecomunicações & MoMo", en: "Telecom & Mobile Money", fr: "Télécoms & Mobile Money" },
  other: { pt: "Outro", en: "Other", fr: "Autre" },
};

const COUNTRY_CODE_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  AO: { pt: "Angola", en: "Angola", fr: "Angola" },
  ZA: { pt: "África do Sul", en: "South Africa", fr: "Afrique du Sud" },
  NG: { pt: "Nigéria", en: "Nigeria", fr: "Nigéria" },
  KE: { pt: "Quénia", en: "Kenya", fr: "Kenya" },
  GH: { pt: "Gana", en: "Ghana", fr: "Ghana" },
  MZ: { pt: "Moçambique", en: "Mozambique", fr: "Mozambique" },
  TZ: { pt: "Tanzânia", en: "Tanzania", fr: "Tanzanie" },
  SN: { pt: "Senegal", en: "Senegal", fr: "Sénégal" },
  CM: { pt: "Camarões", en: "Cameroon", fr: "Cameroun" },
  CI: { pt: "Costa do Marfim", en: "Côte d'Ivoire", fr: "Côte d'Ivoire" },
  ET: { pt: "Etiópia", en: "Ethiopia", fr: "Éthiopie" },
  EG: { pt: "Egipto", en: "Egypt", fr: "Égypte" },
  MA: { pt: "Marrocos", en: "Morocco", fr: "Maroc" },
  RW: { pt: "Ruanda", en: "Rwanda", fr: "Rwanda" },
  UG: { pt: "Uganda", en: "Uganda", fr: "Ouganda" },
  ZM: { pt: "Zâmbia", en: "Zambia", fr: "Zambie" },
  BW: { pt: "Botswana", en: "Botswana", fr: "Botswana" },
  NA: { pt: "Namíbia", en: "Namibia", fr: "Namibie" },
  CD: { pt: "Rep. Dem. do Congo", en: "DR Congo", fr: "Rép. Dém. du Congo" },
  GA: { pt: "Gabão", en: "Gabon", fr: "Gabon" },
  ZW: { pt: "Zimbabué", en: "Zimbabwe", fr: "Zimbabwe" },
  MG: { pt: "Madagáscar", en: "Madagascar", fr: "Madagascar" },
  MW: { pt: "Malawi", en: "Malawi", fr: "Malawi" },
  MU: { pt: "Maurício", en: "Mauritius", fr: "Maurice" },
  SZ: { pt: "Eswatini", en: "Eswatini", fr: "Eswatini" },
  LS: { pt: "Lesoto", en: "Lesotho", fr: "Lesotho" },
  SC: { pt: "Seicheles", en: "Seychelles", fr: "Seychelles" },
  KM: { pt: "Comores", en: "Comoros", fr: "Comores" },
  CV: { pt: "Cabo Verde", en: "Cabo Verde", fr: "Cap-Vert" },
};

const ORIGIN_COUNTRY_NAME_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  "áfrica do sul": { pt: "África do Sul", en: "South Africa", fr: "Afrique du Sud" },
  alemanha: { pt: "Alemanha", en: "Germany", fr: "Allemagne" },
  brasil: { pt: "Brasil", en: "Brazil", fr: "Brésil" },
  china: { pt: "China", en: "China", fr: "Chine" },
  eau: { pt: "EAU", en: "UAE", fr: "Émirats arabes unis" },
  espanha: { pt: "Espanha", en: "Spain", fr: "Espagne" },
  eua: { pt: "EUA", en: "USA", fr: "États-Unis" },
  "finlândia": { pt: "Finlândia", en: "Finland", fr: "Finlande" },
  "frança": { pt: "França", en: "France", fr: "France" },
  "índia": { pt: "Índia", en: "India", fr: "Inde" },
  "japão": { pt: "Japão", en: "Japan", fr: "Japon" },
  "países baixos": { pt: "Países Baixos", en: "Netherlands", fr: "Pays-Bas" },
  portugal: { pt: "Portugal", en: "Portugal", fr: "Portugal" },
  singapura: { pt: "Singapura", en: "Singapore", fr: "Singapour" },
  "tailândia": { pt: "Tailândia", en: "Thailand", fr: "Thaïlande" },
  togo: { pt: "Togo", en: "Togo", fr: "Togo" },
  turquia: { pt: "Turquia", en: "Turkey", fr: "Turquie" },
  "moçambique": { pt: "Moçambique", en: "Mozambique", fr: "Mozambique" },
  "namíbia": { pt: "Namíbia", en: "Namibia", fr: "Namibie" },
  "nigéria": { pt: "Nigéria", en: "Nigeria", fr: "Nigéria" },
  "quénia": { pt: "Quénia", en: "Kenya", fr: "Kenya" },
  egipto: { pt: "Egipto", en: "Egypt", fr: "Égypte" },
  marrocos: { pt: "Marrocos", en: "Morocco", fr: "Maroc" },
  "itália": { pt: "Itália", en: "Italy", fr: "Italie" },
  "bélgica": { pt: "Bélgica", en: "Belgium", fr: "Belgique" },
  "reino unido": { pt: "Reino Unido", en: "United Kingdom", fr: "Royaume-Uni" },
  "rússia": { pt: "Rússia", en: "Russia", fr: "Russie" },
};

const INE_CATEGORY_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  maquinas: {
    pt: "Máquinas, Aparelhos e Equipamentos Mecânicos",
    en: "Machinery, Appliances & Mechanical Equipment",
    fr: "Machines, Appareils et Équipements Mécaniques",
  },
  alimentares: {
    pt: "Produtos Alimentares, Bebidas e Agroindústria",
    en: "Food Products, Beverages & Agro-industry",
    fr: "Produits Alimentaires, Boissons et Agro-industrie",
  },
  combustiveis: {
    pt: "Combustíveis Minerais e Energia",
    en: "Mineral Fuels & Energy",
    fr: "Combustibles Minéraux et Énergie",
  },
  quimicos_farmaceuticos: {
    pt: "Produtos Químicos e Farmacêuticos",
    en: "Chemical & Pharmaceutical Products",
    fr: "Produits Chimiques et Pharmaceutiques",
  },
  metais_comuns: {
    pt: "Metais Comuns e Obras Metalúrgicas",
    en: "Base Metals & Metal Products",
    fr: "Métaux Communs et Ouvrages Métallurgiques",
  },
  veiculos_transporte: {
    pt: "Material de Transporte e Logística",
    en: "Transport Equipment & Logistics",
    fr: "Matériel de Transport et Logistique",
  },
  materiais_construcao: {
    pt: "Minerais Não Metálicos e Materiais de Construção",
    en: "Construction Materials & Non-Metallic Minerals",
    fr: "Minéraux Non Métalliques et Matériaux de Construction",
  },
  texteis_vestuario: {
    pt: "Têxteis, Vestuário e Calçado",
    en: "Textiles, Apparel & Footwear",
    fr: "Textiles, Habillement et Chaussures",
  },
  madeira_papel: {
    pt: "Madeira, Celulose, Papel e Embalagens",
    en: "Wood, Pulp, Paper & Packaging",
    fr: "Bois, Pâte à Papier, Papier et Emballages",
  },
  outros_consumo: {
    pt: "Outros Bens de Consumo e Manufaturas Diversas",
    en: "Other Consumer & Manufactured Goods",
    fr: "Autres Biens de Consommation et Produits Manufacturés",
  },
};

export function localizeProjectStatus(
  status: string | null | undefined,
  fallback: string | null | undefined,
  locale: AppLocale | string,
): string {
  const key = (status ?? "").trim().toLowerCase();
  const entry = STATUS_LABELS[key];
  if (entry) return tri(locale, entry.pt, entry.en, entry.fr);
  return fallback || status || "—";
}

export function localizeProjectSector(
  sector: string | null | undefined,
  fallback: string | null | undefined,
  locale: AppLocale | string,
): string {
  const key = (sector ?? "").trim().toLowerCase();
  const entry = SECTOR_LABELS[key];
  if (entry) return tri(locale, entry.pt, entry.en, entry.fr);
  return fallback || sector || "—";
}

export function localizeCountry(
  countryCodeOrName: string | null | undefined,
  fallback: string | null | undefined,
  locale: AppLocale | string,
): string {
  const code = (countryCodeOrName ?? "").trim().toUpperCase();
  if (code && COUNTRY_CODE_LABELS[code]) {
    const entry = COUNTRY_CODE_LABELS[code];
    return tri(locale, entry.pt, entry.en, entry.fr);
  }
  const nameKey = (fallback || countryCodeOrName || "").trim().toLowerCase();
  const originEntry = ORIGIN_COUNTRY_NAME_LABELS[nameKey];
  if (originEntry) return tri(locale, originEntry.pt, originEntry.en, originEntry.fr);
  return fallback || countryCodeOrName || "—";
}

export function localizeIneCategory(
  categoryCodeOrPt: string | null | undefined,
  namePt: string | null | undefined,
  nameEn: string | null | undefined,
  locale: AppLocale | string,
): string {
  const codeKey = (categoryCodeOrPt ?? "").trim().toLowerCase();
  if (codeKey && INE_CATEGORY_LABELS[codeKey]) {
    const entry = INE_CATEGORY_LABELS[codeKey];
    return tri(locale, entry.pt, entry.en, entry.fr);
  }
  const normalizedPt = (namePt || categoryCodeOrPt || "").trim().toLowerCase();
  const matched = Object.values(INE_CATEGORY_LABELS).find(
    (entry) =>
      entry.pt.toLowerCase() === normalizedPt || entry.en.toLowerCase() === normalizedPt,
  );
  if (matched) return tri(locale, matched.pt, matched.en, matched.fr);
  return tri(locale, namePt || categoryCodeOrPt || "—", nameEn || namePt || "—", nameEn || namePt || "—");
}
