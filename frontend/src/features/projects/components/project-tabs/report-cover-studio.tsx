"use client";

import { ShieldCheck, Lock, SlidersHorizontal } from "lucide-react";

import { tri } from "@/i18n/tri";
import type {
  ReportCoverModelId,
  ReportCoverModelOption,
  ReportDividerPresetOption,
  ReportLanguage,
} from "@/lib/types/reports";

const LUSOPHONE_CODES = new Set(["AO", "MZ", "CV", "ST", "GW"]);
const FRANCOPHONE_CODES = new Set(["SN", "CD", "CM", "CI", "GA", "MG", "KM", "MA"]);

export function resolveOfficialCountryLanguage(countryCode?: string | null): ReportLanguage {
  const code = String(countryCode || "AO").trim().toUpperCase();
  if (LUSOPHONE_CODES.has(code)) return "pt";
  if (FRANCOPHONE_CODES.has(code)) return "fr";
  return "en";
}

export const DEFAULT_COVER_MODELS: ReportCoverModelOption[] = [
  {
    id: "sector_flag_white",
    tier: "standard",
    label_pt: "Institucional Clara (Bandeira + Foto Sectorial)",
    label_en: "Institutional White (Flag + Sector Hero Photo)",
    label_fr: "Institutionnelle Claire (Drapeau + Photo Sectorielle)",
    description_pt: "Capa editorial limpa com bandeira no topo esquerdo, título ampliado e fotografia HD do sector.",
    description_en: "Clean editorial cover featuring top-left flag, enlarged typography and sector HD photography.",
    description_fr: "Couverture éditoriale épurée avec drapeau en haut à gauche, grand titre et photo HD du secteur.",
    preview: { bg: "#FFFFFF", primary: "#0B2265", accent: "#C6973F", layout: "flag_hero" },
  },
  {
    id: "navy_duotone_editorial",
    tier: "standard",
    label_pt: "Editorial Azul-Marinho Duotónico",
    label_en: "Royal Navy Duotone Editorial",
    label_fr: "Éditorial Bleu Marine Duotone",
    description_pt: "Tela azul-marinho texturizada com bandeira em duotónico, gráfico financeiro subtil e tipografia branca.",
    description_en: "Textured Royal Navy canvas with monochrome national flag, subtle market grid & crisp white text.",
    description_fr: "Toile bleu marine texturée avec drapeau monochrome, grille financière subtile et typographie blanche.",
    preview: { bg: "#0B2265", primary: "#FFFFFF", accent: "#93C5FD", layout: "navy_duotone" },
  },
  {
    id: "geometric_diagonal",
    tier: "standard",
    label_pt: "Geométrica Diagonal Vanguardista",
    label_en: "Avant-Garde Diagonal Geometric",
    label_fr: "Géométrique Diagonale Avant-Garde",
    description_pt: "Blocos diagonais de alto contraste nas cores nacionais, bandeira estilizada e leitura contemporânea.",
    description_en: "High-contrast diagonal panels in national colors, stylized flag & contemporary layout.",
    description_fr: "Panneaux diagonaux à fort contraste aux couleurs nationales, drapeau stylisé et lecture contemporaine.",
    preview: { bg: "#FAF7F2", primary: "#0F172A", accent: "#DC2626", layout: "diagonal_split" },
  },
  {
    id: "candlestick_flag_premium",
    tier: "premium",
    label_pt: "Soberana Mercados & Candlestick (Premium)",
    label_en: "Sovereign Markets & Candlestick (Premium)",
    label_fr: "Souveraine Marchés & Chandeliers (Premium)",
    description_pt: "Bandeira nacional em tela cheia texturizada com gráfico candlestick dourado de alta gama.",
    description_en: "Full-bleed textured national flag overlaid with golden financial candlestick telemetry.",
    description_fr: "Drapeau national plein écran texturé rehaussé de graphiques en chandeliers dorés haut de gamme.",
    preview: { bg: "#1F1209", primary: "#FFFFFF", accent: "#F5A623", layout: "candlestick_flag" },
  },
  {
    id: "sovereign_heritage_premium",
    tier: "premium",
    label_pt: "Património Africano & Sona Ouro (Premium)",
    label_en: "African Heritage & Gold Sona (Premium)",
    label_fr: "Patrimoine Africain & Sona Or (Premium)",
    description_pt: "Bandeira completa do país, cercadura tecida tradicional africana, candlestick e ornamento Sona ouro.",
    description_en: "Full national flag, traditional woven African border, candlestick & golden Tchokwe Sona art.",
    description_fr: "Drapeau national complet, bordure traditionnelle africaine, chandeliers et art Sona or.",
    preview: { bg: "#111827", primary: "#FFFFFF", accent: "#D97706", layout: "sovereign_heritage" },
  },
  {
    id: "sovereign_map_executive_premium",
    tier: "premium",
    label_pt: "Mapa Soberano, Geometria & Candlestick (Premium)",
    label_en: "Sovereign Map, Geometry & Candlestick (Premium)",
    label_fr: "Carte Souveraine, Géométrie & Chandeliers (Premium)",
    description_pt: "Tela azul-marinho facetada com coluna tradicional, mapa em ouro, candlestick financeiro e bandeira na base.",
    description_en: "Faceted royal-navy canvas with woven column, golden map glow, candlestick telemetry & bottom flag.",
    description_fr: "Toile bleu marine à facettes avec colonne traditionnelle, carte dorée, chandeliers et drapeau en pied.",
    preview: { bg: "#0B2C52", primary: "#FFFFFF", accent: "#F59E0B", layout: "sovereign_map_executive" },
  },
];

export const DEFAULT_DIVIDER_PRESETS: ReportDividerPresetOption[] = [
  {
    id: "thinker_angola",
    tier: "standard",
    filename: "divider_part1_thinker.jpg",
    source_dir: "dividers",
    recommended_parts: ["I"],
    label_pt: "O Pensador · Mercados & Visão",
    label_en: "The Thinker · Markets & Vision",
    label_fr: "Le Penseur · Marchés & Vision",
    dark_bg: null,
  },
  {
    id: "africa_skyline",
    tier: "standard",
    filename: "divider_part1_africa_market.jpg",
    source_dir: "dividers",
    recommended_parts: ["I", "II"],
    label_pt: "Horizonte Urbano & Mercados SADC",
    label_en: "Urban Skyline & SADC Markets",
    label_fr: "Horizon Urbain & Marchés SADC",
    dark_bg: null,
  },
  {
    id: "serra_da_leba",
    tier: "standard",
    filename: "divider_part3_finance_leba.jpg",
    source_dir: "dividers",
    recommended_parts: ["III"],
    label_pt: "Serra da Leba · Fluxos & Project Finance",
    label_en: "Serra da Leba · Flows & Project Finance",
    label_fr: "Serra da Leba · Flux & Financement de Projet",
    dark_bg: null,
  },
  {
    id: "esg_nature",
    tier: "standard",
    filename: "divider_part4_esg_nature.jpg",
    source_dir: "dividers",
    recommended_parts: ["IV"],
    label_pt: "Capital Natural & Resiliência IFC ESG",
    label_en: "Natural Capital & IFC ESG Resilience",
    label_fr: "Capital Naturel & Résilience IFC ESG",
    dark_bg: null,
  },
  {
    id: "tundavala_horizon",
    tier: "standard",
    filename: "place_fenda_tundavala.jpg",
    source_dir: "photos",
    recommended_parts: ["I", "IV"],
    label_pt: "Fenda da Tundavala · Território & Risco",
    label_en: "Tundavala Rift · Territory & Risk",
    label_fr: "Faille de Tundavala · Territoire & Risques",
    dark_bg: null,
  },
  {
    id: "njinga_dark_navy",
    tier: "premium",
    filename: "divider_part2_governance_njinga.jpg",
    source_dir: "dividers",
    recommended_parts: ["II"],
    label_pt: "Rainha Njinga Mbandi · Azul Soberano (Premium)",
    label_en: "Queen Njinga Mbandi · Sovereign Navy (Premium)",
    label_fr: "Reine Njinga Mbandi · Bleu Souverain (Premium)",
    dark_bg: "#003E5F",
  },
  {
    id: "lobito_corridor",
    tier: "premium",
    filename: "place_corredor_lobito.jpg",
    source_dir: "photos",
    recommended_parts: ["II", "III"],
    label_pt: "Corredor Ferroviário & Logística (Premium)",
    label_en: "Lobito Rail Corridor & Logistics (Premium)",
    label_fr: "Corridor Ferroviaire de Lobito & Logistique (Premium)",
    dark_bg: null,
  },
  {
    id: "sona_heritage_gold",
    tier: "premium",
    filename: "sona_candlestick_overlay.jpg",
    source_dir: "textures",
    recommended_parts: ["III", "IV"],
    label_pt: "Geometria Sona & Candlestick Ouro (Premium)",
    label_en: "Sona Geometry & Gold Candlestick (Premium)",
    label_fr: "Géométrie Sona & Chandeliers Or (Premium)",
    dark_bg: "#0F172A",
  },
];

function CoverMiniThumbnail({ preview }: { preview: ReportCoverModelOption["preview"] }) {
  return (
    <div
      className="relative h-14 w-11 shrink-0 overflow-hidden rounded border border-zinc-300 shadow-xs"
      style={{ backgroundColor: preview.bg }}
    >
      {preview.layout === "flag_hero" ? (
        <>
          <div className="h-3.5 w-7 rounded-br-md bg-gradient-to-r from-red-600 via-zinc-900 to-sky-100" />
          <div className="mx-1.5 mt-1 h-1 w-7 rounded bg-[#0B2265]" />
          <div className="absolute inset-x-0 bottom-2 h-4.5 bg-gradient-to-t from-emerald-800/80 to-sky-200/70" />
        </>
      ) : preview.layout === "navy_duotone" ? (
        <div className="m-0.5 flex h-[calc(100%-4px)] flex-col justify-between bg-[#0B2265] p-1">
          <div className="h-1 w-4 bg-white/80" />
          <div className="h-2.5 w-full rounded-xs bg-slate-600/20" />
          <div className="h-2 w-full border-t border-sky-300/30" />
        </div>
      ) : preview.layout === "diagonal_split" ? (
        <>
          <div
            className="absolute left-0 top-0 h-7 w-8 bg-[#0B2265]"
            style={{ clipPath: "polygon(0 0, 100% 0, 0 100%)" }}
          />
          <div
            className="absolute bottom-1 right-0 h-6 w-8 bg-red-600"
            style={{ clipPath: "polygon(100% 0, 0 100%, 100% 100%)" }}
          />
          <div className="relative z-10 mt-3 px-1">
            <div className="h-1.5 w-6 bg-zinc-900" />
          </div>
        </>
      ) : preview.layout === "candlestick_flag" ? (
        <div className="relative h-full w-full bg-gradient-to-b from-red-700 via-zinc-900 to-amber-950 p-1">
          <div className="mt-1.5 h-1.5 w-7 bg-white" />
          <div className="mt-0.5 h-1 w-5 bg-amber-300" />
          <div
            className="absolute inset-x-0 bottom-1 h-4 bg-amber-600/35"
            style={{ clipPath: "polygon(0 80%, 35% 40%, 65% 65%, 100% 15%, 100% 100%, 0 100%)" }}
          />
        </div>
      ) : preview.layout === "sovereign_map_executive" ? (
        <div className="relative h-full w-full overflow-hidden bg-gradient-to-br from-[#0B2C52] via-[#0E3A5D] to-[#061A33] p-1 pl-2">
          <div className="absolute inset-y-0 left-0.5 w-1 border-r border-sky-300/20 bg-sky-200/15" />
          <div className="ml-auto mr-0.5 mt-0.5 h-3.5 w-3 rounded-sm border border-amber-600/75 bg-amber-600/20 shadow-[0_0_6px_rgba(245,158,11,0.5)]" />
          <div className="mt-1.5 h-1.5 w-6 bg-white" />
          <div className="mt-0.5 h-1 w-4 bg-sky-200/80" />
          <div
            className="absolute inset-x-2 bottom-1 h-4 bg-amber-600/45"
            style={{ clipPath: "polygon(0 85%, 35% 50%, 65% 60%, 100% 10%, 100% 100%, 0 100%)" }}
          />
          <div className="absolute bottom-0 left-2 h-1.5 w-5 -rotate-12 bg-gradient-to-r from-red-600 via-zinc-900 to-amber-500" />
        </div>
      ) : (
        <div className="relative h-full w-full bg-gradient-to-b from-emerald-800 via-zinc-900 to-amber-950 p-1 pl-2">
          <div className="absolute inset-y-0 left-0 w-1.5 bg-gradient-to-b from-amber-500 via-red-700 to-amber-600" />
          <div className="mt-1.5 h-1.5 w-6 bg-white" />
          <div className="mt-0.5 h-1 w-4 bg-amber-300" />
          <div className="absolute bottom-1 right-1 h-3 w-3 rotate-45 border border-amber-600/90 bg-amber-700/30" />
        </div>
      )}
    </div>
  );
}

export function CoverModelSelector({
  locale,
  coverModels,
  selectedCoverId,
  hasPremiumAccess,
  onSelect,
}: {
  locale: string;
  coverModels: ReportCoverModelOption[];
  selectedCoverId: ReportCoverModelId;
  hasPremiumAccess: boolean;
  onSelect: (id: ReportCoverModelId) => void;
}) {
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  return (
    <div className="space-y-2 sm:col-span-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="block text-xs font-semibold uppercase tracking-wide text-zinc-700">
          {t3(
            "Modelo Visual da Capa (Standard & Premium)",
            "Cover Design Model (Country Flag & Tier)",
            "Modèle Visuel de Couverture (Standard & Premium)",
          )}
        </label>
        {!hasPremiumAccess ? (
          <a
            href="/planos"
            className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900 hover:bg-amber-100"
          >
            <ShieldCheck className="h-3 w-3 text-amber-600" />
            {t3(
              "Desbloquear Capas Premium em /planos",
              "Unlock Premium Covers in /planos",
              "Débloquer les Couvertures Premium dans /planos",
            )}
          </a>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
            <SlidersHorizontal className="h-3 w-3" />
            {t3(
              "Capas Standard & Premium desbloqueadas",
              "All Standard & Premium covers unlocked",
              "Toutes les couvertures Standard & Premium débloquées",
            )}
          </span>
        )}
      </div>
      <div className="grid gap-2.5 sm:grid-cols-2">
        {coverModels.map((model) => {
          const isPremium = model.tier === "premium";
          const locked = isPremium && !hasPremiumAccess;
          const active = selectedCoverId === model.id;
          return (
            <button
              key={model.id}
              type="button"
              disabled={locked}
              onClick={() => onSelect(model.id)}
              className={`flex items-start gap-3 rounded-xl border p-2.5 text-left transition ${
                locked
                  ? "cursor-not-allowed border-zinc-200 bg-zinc-100/80 opacity-65"
                  : active
                    ? "border-teal-600 bg-teal-50/70 ring-1 ring-teal-600"
                    : "border-zinc-200 bg-white hover:border-zinc-300 hover:bg-zinc-50"
              }`}
            >
              <CoverMiniThumbnail preview={model.preview} />
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-1.5">
                  <p className="truncate text-xs font-semibold text-zinc-900">
                    {t3(model.label_pt, model.label_en, model.label_fr || model.label_en)}
                  </p>
                  {isPremium ? (
                    <span className="inline-flex shrink-0 items-center gap-0.5 rounded bg-amber-100 px-1.5 py-0.5 text-[9px] font-bold uppercase text-amber-900">
                      {locked ? <Lock className="h-2.5 w-2.5" /> : <ShieldCheck className="h-2.5 w-2.5" />}
                      Premium
                    </span>
                  ) : (
                    <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-semibold uppercase text-slate-700">
                      Standard
                    </span>
                  )}
                </div>
                <p className="mt-0.5 line-clamp-2 text-[11px] leading-snug text-zinc-600">
                  {t3(model.description_pt, model.description_en, model.description_fr || model.description_en)}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

const PART_INFO: Array<{
  part: "I" | "II" | "III" | "IV";
  field: "divider_i_preset" | "divider_ii_preset" | "divider_iii_preset" | "divider_iv_preset";
  defaultPreset: string;
  titlePt: string;
  titleEn: string;
  titleFr: string;
}> = [
  {
    part: "I",
    field: "divider_i_preset",
    defaultPreset: "thinker_angola",
    titlePt: "Parte I — Enquadramento, Mercado & Ambiente Económico",
    titleEn: "Part I — Framework, Market & Macro Context",
    titleFr: "Partie I — Cadre, Marché & Environnement Macroéconomique",
  },
  {
    part: "II",
    field: "divider_ii_preset",
    defaultPreset: "njinga_dark_navy",
    titlePt: "Parte II — Estratégia, Governação, CAPEX/OPEX & Financiamento",
    titleEn: "Part II — Strategy, Governance, CAPEX/OPEX & Financing",
    titleFr: "Partie II — Stratégie, Gouvernance, CAPEX/OPEX & Financement",
  },
  {
    part: "III",
    field: "divider_iii_preset",
    defaultPreset: "serra_da_leba",
    titlePt: "Parte III — Engenharia Financeira, Viabilidade & Valuation",
    titleEn: "Part III — Financial Engineering, Viability & Valuation",
    titleFr: "Partie III — Ingénierie Financière, Faisabilité & Valorisation",
  },
  {
    part: "IV",
    field: "divider_iv_preset",
    defaultPreset: "esg_nature",
    titlePt: "Parte IV — Análise Económica, Riscos, ESG & Conclusões",
    titleEn: "Part IV — Economic Analysis, Risks, ESG & Conclusions",
    titleFr: "Partie IV — Analyse Économique, Risques, ESG & Conclusions",
  },
];

export function DividerPresetsSelector({
  locale,
  presets,
  hasPremiumAccess,
  values,
  onChange,
}: {
  locale: string;
  presets: ReportDividerPresetOption[];
  hasPremiumAccess: boolean;
  values: Partial<Record<"divider_i_preset" | "divider_ii_preset" | "divider_iii_preset" | "divider_iv_preset", string | null>>;
  onChange: (
    field: "divider_i_preset" | "divider_ii_preset" | "divider_iii_preset" | "divider_iv_preset",
    presetId: string | null,
  ) => void;
}) {
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  return (
    <div className="space-y-2.5">
      <div>
        <label className="block text-xs font-semibold uppercase tracking-wide text-zinc-700">
          {t3(
            "Páginas Intercalares / Divisores por Capítulo (Parte I – Parte IV)",
            "Chapter Section Divider Pages (Part I – Part IV)",
            "Pages Intercalaires / Séparateurs par Chapitre (Partie I – IV)",
          )}
        </label>
        <p className="mt-0.5 text-[11px] text-zinc-500">
          {t3(
            "Escolha a imagem e estilo editorial da página intercalar para cada grande Parte do relatório.",
            "Choose the curated artwork divider for each section of the report.",
            "Choisissez l'illustration éditoriale de la page intercalaire pour chaque Partie.",
          )}
        </p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {PART_INFO.map((pInfo) => {
          const fallbackStd =
            !hasPremiumAccess && pInfo.defaultPreset === "njinga_dark_navy"
              ? "africa_skyline"
              : pInfo.defaultPreset;
          const current = values[pInfo.field] || fallbackStd;
          return (
            <div key={pInfo.part} className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-2.5">
              <p className="mb-1.5 text-[11px] font-semibold text-zinc-800">
                {t3(pInfo.titlePt, pInfo.titleEn, pInfo.titleFr)}
              </p>
              <select
                value={current}
                onChange={(e) => onChange(pInfo.field, e.target.value || null)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-teal-600 focus:outline-none"
              >
                {presets.map((pr) => {
                  const locked = pr.tier === "premium" && !hasPremiumAccess;
                  const lbl = t3(pr.label_pt, pr.label_en, pr.label_fr || pr.label_en);
                  return (
                    <option key={pr.id} value={pr.id} disabled={locked}>
                      {lbl} {locked ? t3("(Bloqueado — Business+)", "(Locked — Business+)", "(Verrouillé — Business+)") : ""}
                    </option>
                  );
                })}
              </select>
            </div>
          );
        })}
      </div>
    </div>
  );
}
