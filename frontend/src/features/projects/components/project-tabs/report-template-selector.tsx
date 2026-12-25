"use client";

import { tri } from "@/i18n/tri";
import type { ReportTemplateOption, ReportTemplateStyle } from "@/lib/types/reports";

export const TEMPLATE_FR_MAP: Record<string, { label: string; desc: string }> = {
  classic: {
    label: "Classique Éditorial (Chevron Photo)",
    desc: "Découpe latérale chevron en angle avec photo sectorielle teintée et emblème hexagonal.",
  },
  modern: {
    label: "Moderne Exécutif (Diagonal)",
    desc: "Angle géométrique supérieur, triangles d'accent et photo sectorielle diagonale en pied.",
  },
  minimal: {
    label: "Minimaliste Suisse & Campus",
    desc: "Mise en page suisse épurée avec photo sectorielle encadrée en haut à droite (idéal Académie/Santé).",
  },
  executive: {
    label: "Executive Banking & Éditorial BDC",
    desc: "Style institutionnel BDC : bleu marine royal, or ambré, index en pastilles romaines et états IFRS/PGC soignés.",
  },
  corporate: {
    label: "Corporate Agro, Énergie & ESG",
    desc: "Chevron vert forêt et ambre avec photographie sectorielle d'agro-industrie, d'énergie ou d'ESG.",
  },
};

export const DEFAULT_TEMPLATE_OPTIONS: ReportTemplateOption[] = [
  {
    id: "classic",
    label_pt: "Clássico Editorial (Chevron Foto)",
    label_en: "Editorial Classic (Chevron Photo)",
    description_pt: "Recorte lateral chevron em ângulo com foto do sector tonalizada e emblema hexagonal.",
    description_en: "Angled chevron right split with sector-tinted photography & hexagonal crest.",
    colors: { primary: "#4D2011", secondary: "#9A3412", accent: "#2F6B3B", surface: "#FAF7F2", cover_layout: "split_right" },
  },
  {
    id: "modern",
    label_pt: "Moderno Executivo (Diagonal)",
    label_en: "Modern Executive (Diagonal)",
    description_pt: "Canto geométrico superior, triângulos de destaque e foto sectorial diagonal na base.",
    description_en: "Upper geometric corner, accent triangles & diagonal bottom-right sector photo.",
    colors: { primary: "#0A2540", secondary: "#0F2942", accent: "#0D9488", surface: "#F8FAFC", cover_layout: "hero_banner" },
  },
  {
    id: "minimal",
    label_pt: "Minimalista & Campus / Clínicas",
    label_en: "Swiss Minimalist & Campus",
    description_pt: "Papel puro suíço com quadro fotográfico arquitectónico no topo direito (ideal Academia/Saúde).",
    description_en: "Pure Swiss layout with top-right framed sector photo inset (ideal Academy/Health).",
    colors: { primary: "#18181B", secondary: "#3F3F46", accent: "#0F766E", surface: "#FFFFFF", cover_layout: "swiss_minimal" },
  },
  {
    id: "executive",
    label_pt: "Executive Banking & Editorial BDC",
    label_en: "Executive Banking & BDC Editorial",
    description_pt: "Estética institucional BDC: azul-marinho real, ouro âmbar, índice em pílulas romanas e demonstrações IFRS limpas.",
    description_en: "BDC institutional style: Royal Navy, warm gold, Roman pill index & crisp IFRS/PGC financial tables.",
    colors: { primary: "#0B2265", secondary: "#1E3A8A", accent: "#B45309", surface: "#EFE6DC", cover_layout: "split_left" },
  },
  {
    id: "corporate",
    label_pt: "Corporativo Agro, Energia & ESG",
    label_en: "Corporate Agro, Energy & ESG",
    description_pt: "Chevron verde floresta & âmbar com fotografia sectorial de agronegócio, energia ou ESG.",
    description_en: "Forest green & amber chevron cut featuring agribusiness, energy or ESG photography.",
    colors: { primary: "#064E3B", secondary: "#047857", accent: "#D97706", surface: "#F4FBF7", cover_layout: "split_right" },
  },
];

function TemplateMiniCover({ colors }: { colors: ReportTemplateOption["colors"] }) {
  return (
    <div
      className="relative h-14 w-11 shrink-0 overflow-hidden rounded border border-zinc-200 shadow-xs"
      style={{ backgroundColor: colors.surface }}
    >
      {colors.cover_layout === "split_right" ? (
        <>
          <div
            className="absolute inset-y-0 right-0 w-4.5"
            style={{
              backgroundColor: colors.primary,
              clipPath: "polygon(28% 0%, 100% 0%, 100% 100%, 28% 100%, 0% 50%)",
            }}
          >
            <div
              className="mx-auto mt-5 h-2 w-2 rounded-full border"
              style={{ backgroundColor: colors.surface, borderColor: colors.accent }}
            />
          </div>
          <div className="p-1.5 pr-4">
            <div className="h-1 w-4 rounded-xs" style={{ backgroundColor: colors.accent }} />
            <div className="mt-2 h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs" style={{ backgroundColor: colors.secondary }} />
          </div>
        </>
      ) : colors.cover_layout === "split_left" ? (
        <>
          <div className="absolute inset-y-0 left-0 w-2" style={{ backgroundColor: colors.primary }} />
          <div className="absolute inset-y-0 left-2 w-0.5" style={{ backgroundColor: colors.accent }} />
          <div
            className="absolute inset-x-0 bottom-0 left-2 h-3.5 opacity-90"
            style={{
              backgroundColor: colors.secondary,
              clipPath: "polygon(0 28%, 100% 0, 100% 100%, 0% 100%)",
            }}
          />
          <div className="p-1.5 pl-3">
            <div className="mt-1 h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs opacity-60" style={{ backgroundColor: colors.secondary }} />
          </div>
        </>
      ) : colors.cover_layout === "hero_banner" ? (
        <>
          <div
            className="absolute left-0 top-0 h-5 w-5 bg-zinc-300"
            style={{ clipPath: "polygon(0 0, 100% 0, 0 100%)" }}
          />
          <div
            className="absolute left-3 top-1 h-1.5 w-1.5"
            style={{ backgroundColor: colors.accent, clipPath: "polygon(0 0, 100% 0, 0 100%)" }}
          />
          <div
            className="absolute bottom-0 right-0 h-5 w-6"
            style={{ backgroundColor: colors.primary, clipPath: "polygon(100% 0, 0 100%, 100% 100%)" }}
          />
          <div className="p-1.5 pt-4">
            <div className="h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs" style={{ backgroundColor: colors.accent }} />
          </div>
        </>
      ) : (
        <div className="relative h-full w-full p-1.5">
          <div className="h-0.5 w-3" style={{ backgroundColor: colors.primary }} />
          <div
            className="absolute right-1 top-1 h-4 w-3.5 border"
            style={{ backgroundColor: colors.secondary, borderColor: colors.accent }}
          />
          <div className="mt-2 h-1.5 w-4 rounded-xs" style={{ backgroundColor: colors.primary }} />
          <div className="mt-3 h-0.5 w-full bg-zinc-200" />
          <div className="mt-1 h-0.5 w-6" style={{ backgroundColor: colors.accent }} />
        </div>
      )}
    </div>
  );
}

interface ReportTemplateSelectorProps {
  locale: string;
  templateStyle: ReportTemplateStyle;
  templateOptions: ReportTemplateOption[];
  onSelect: (style: ReportTemplateStyle) => void;
}

export function ReportTemplateSelector({
  locale,
  templateStyle,
  templateOptions,
  onSelect,
}: ReportTemplateSelectorProps) {
  return (
    <div className="space-y-2 sm:col-span-2">
      <div className="flex items-center justify-between">
        <label className="text-xs font-semibold text-zinc-700">
          {tri(
            locale,
            "Modelo Visual do Relatório",
            "Visual Template Style",
            "Modèle Visuel du Rapport",
          )}
        </label>
        <span className="text-[11px] text-zinc-500">
          {tri(
            locale,
            "Aplica-se à capa, arranjo, tabelas, gráficos e Word (.docx)",
            "Applies to PDF cover, layout, charts & Word export",
            "S'applique à la couverture PDF, mise en page, graphiques et Word (.docx)",
          )}
        </span>
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {templateOptions.map((tpl) => {
          const active = templateStyle === tpl.id;
          const frMeta = TEMPLATE_FR_MAP[tpl.id];
          const label = tri(locale, tpl.label_pt, tpl.label_en, frMeta?.label ?? tpl.label_en);
          const desc = tri(locale, tpl.description_pt, tpl.description_en, frMeta?.desc ?? tpl.description_en);
          return (
            <button
              key={tpl.id}
              type="button"
              onClick={() => onSelect(tpl.id)}
              className={`flex items-start gap-2.5 rounded-xl border p-2.5 text-left transition ${
                active
                  ? "border-teal-700 bg-teal-50/70 ring-1 ring-teal-700"
                  : "border-zinc-200 bg-white hover:border-zinc-300 hover:bg-zinc-50"
              }`}
            >
              <TemplateMiniCover colors={tpl.colors} />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5">
                  <span className="truncate text-xs font-semibold text-zinc-900">{label}</span>
                </div>
                <p className="mt-0.5 line-clamp-2 text-[10px] leading-snug text-zinc-500">{desc}</p>
                <div className="mt-1.5 flex items-center gap-1">
                  <span className="h-2 w-2 rounded-full border border-black/10" style={{ backgroundColor: tpl.colors.primary }} />
                  <span className="h-2 w-2 rounded-full border border-black/10" style={{ backgroundColor: tpl.colors.secondary }} />
                  <span className="h-2 w-2 rounded-full border border-black/10" style={{ backgroundColor: tpl.colors.accent }} />
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
