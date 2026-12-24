"use client";

import Image from "next/image";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import {
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Globe2,
  Leaf,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import {
  MARKETING_HERO_AFRICA,
  MARKETING_HERO_MULTISECTOR,
  MARKETING_HERO_TRACEABILITY,
  MARKETING_HERO_VIABILITY,
} from "@/lib/constants/brand-assets";
import { useI18n } from "@/components/providers/locale-provider";
import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";

type TriText = { pt: string; en: string; fr: string };

type Slide = {
  id: string;
  badge: TriText;
  title: TriText;
  highlight: TriText;
  description: TriText;
  icon: typeof TrendingUp;
  image: string;
  stats: { label: TriText; value: TriText | string }[];
  theme: "navy" | "emerald" | "ocean" | "gold";
};

function pick(val: TriText | string, locale: AppLocale): string {
  return typeof val === "string" ? val : tri(locale, val.pt, val.en, val.fr);
}

const SLIDES: Slide[] = [
  {
    id: "viability",
    badge: { pt: "Análise de Viabilidade", en: "Feasibility Analysis", fr: "Analyse de Faisabilité" },
    title: { pt: "Transforme dados em", en: "Turn data into", fr: "Transformez vos données en" },
    highlight: { pt: "decisões de investimento", en: "investment decisions", fr: "décisions d'investissement" },
    description: {
      pt: "Modelação financeira rigorosa, cenários Monte Carlo e indicadores de retorno — tudo numa plataforma pensada para o mercado africano.",
      en: "Rigorous financial modeling, Monte Carlo scenarios and return metrics — engineered in a single platform for African markets.",
      fr: "Modélisation financière rigoureuse, scénarios Monte Carlo et indicateurs de rentabilité — sur une plateforme conçue pour les marchés africains.",
    },
    icon: TrendingUp,
    image: MARKETING_HERO_VIABILITY,
    stats: [
      { label: { pt: "Sectores", en: "Sectors", fr: "Secteurs" }, value: "6+" },
      { label: { pt: "Relatórios", en: "Reports", fr: "Rapports" }, value: "BFA · BDA · AIPEX" },
      { label: { pt: "Desde", en: "From", fr: "À partir de" }, value: { pt: "$15/mês", en: "$15/mo", fr: "15 $/mois" } },
    ],
    theme: "navy",
  },
  {
    id: "traceability",
    badge: { pt: "Rastreabilidade Total", en: "Full Traceability", fr: "Traçabilité Totale" },
    title: { pt: "Cada premissa com", en: "Every assumption with", fr: "Chaque hypothèse avec" },
    highlight: { pt: "hash SHA-256 verificável", en: "verifiable SHA-256 hash", fr: "empreinte SHA-256 vérifiable" },
    description: {
      pt: "Transparência absoluta em orçamentos, custos e relatórios. QR Code e trilha de auditoria para conformidade institucional.",
      en: "Complete transparency across budgets, costs and reports. QR Code verification and full audit trail for institutional compliance.",
      fr: "Transparence absolue sur les budgets, coûts et rapports. Vérification par QR Code et piste d'audit institutionnelle.",
    },
    icon: ShieldCheck,
    image: MARKETING_HERO_TRACEABILITY,
    stats: [
      { label: { pt: "Integridade", en: "Integrity", fr: "Intégrité" }, value: "100%" },
      { label: { pt: "Auditoria", en: "Audit Trail", fr: "Audit" }, value: { pt: "Completa", en: "Complete", fr: "Complet" } },
      { label: { pt: "Conformidade", en: "Compliance", fr: "Conformité" }, value: "BNA · AIPEX" },
    ],
    theme: "emerald",
  },
  {
    id: "multisector",
    badge: { pt: "Multi-setorial", en: "Multi-sector", fr: "Multi-sectoriel" },
    title: { pt: "Agricultura, Indústria,", en: "Agriculture, Industry,", fr: "Agriculture, Industrie," },
    highlight: { pt: "Infraestruturas e ESG", en: "Infrastructure & ESG", fr: "Infrastructures et ESG" },
    description: {
      pt: "DSSAT para 42+ culturas, Digital Twin industrial, análise de sensibilidade e relatórios ESG integrados num só ecossistema.",
      en: "DSSAT crop modeling (42+ crops), industrial Digital Twin, sensitivity analysis and integrated ESG reports in one ecosystem.",
      fr: "Modélisation DSSAT (42+ cultures), Digital Twin industriel, analyse de sensibilité et rapports ESG intégrés dans un même écosystème.",
    },
    icon: Leaf,
    image: MARKETING_HERO_MULTISECTOR,
    stats: [
      { label: { pt: "Culturas DSSAT", en: "DSSAT Crops", fr: "Cultures DSSAT" }, value: "42+" },
      { label: { pt: "Digital Twin", en: "Digital Twin", fr: "Digital Twin" }, value: "✓" },
      { label: { pt: "ESG / SROI", en: "ESG / SROI", fr: "ESG / SROI" }, value: { pt: "Avançado", en: "Advanced", fr: "Avancé" } },
    ],
    theme: "ocean",
  },
  {
    id: "africa",
    badge: { pt: "Angola · África · SADC", en: "Angola · Africa · SADC", fr: "Angola · Afrique · SADC" },
    title: { pt: "Software SaaS feito para", en: "SaaS built for", fr: "SaaS conçu pour" },
    highlight: { pt: "a realidade africana", en: "African realities", fr: "les réalités africaines" },
    description: {
      pt: "Preços acessíveis, faturação em AOA e USD/ZAR/XOF, suporte multilíngue (PT/EN/FR) e integração com bancos e DFI africanas.",
      en: "Transparent pricing, AOA/USD/ZAR billing, PT/EN/FR support and native integration with African commercial banks & DFIs.",
      fr: "Tarification adaptée, facturation multi-devises, support PT/EN/FR et intégration avec les banques et institutions africaines.",
    },
    icon: Globe2,
    image: MARKETING_HERO_AFRICA,
    stats: [
      { label: { pt: "Moedas", en: "Currencies", fr: "Devises" }, value: "USD · AOA · ZAR" },
      { label: { pt: "Desconto anual", en: "Annual discount", fr: "Remise annuelle" }, value: "17%" },
      { label: { pt: "Suporte", en: "Support", fr: "Support" }, value: "PT · EN · FR" },
    ],
    theme: "gold",
  },
];

const THEME_STYLES: Record<
  Slide["theme"],
  { overlay: string; accent: string; badge: string; panel: string }
> = {
  navy: {
    overlay: "from-[#0a1a2e]/95 via-[#0a1a2e]/75 to-[#0a1a2e]/40",
    accent: "text-[#c6a43f]",
    badge: "border-white/15 bg-white/10 text-emerald-100",
    panel: "from-[#0a1a2e] via-[#1a3a5c] to-[#0f2744]",
  },
  emerald: {
    overlay: "from-[#064e3b]/95 via-[#064e3b]/75 to-[#064e3b]/40",
    accent: "text-emerald-200",
    badge: "border-white/15 bg-white/10 text-emerald-50",
    panel: "from-[#064e3b] via-[#047857] to-[#065f46]",
  },
  ocean: {
    overlay: "from-[#0c4a6e]/95 via-[#0c4a6e]/75 to-[#0c4a6e]/40",
    accent: "text-cyan-200",
    badge: "border-white/15 bg-white/10 text-sky-50",
    panel: "from-[#0c4a6e] via-[#1e5a8a] to-[#1a3a5c]",
  },
  gold: {
    overlay: "from-[#1a1508]/95 via-[#1a1508]/75 to-[#1a1508]/40",
    accent: "text-[#e8c96a]",
    badge: "border-[#c6a43f]/30 bg-[#c6a43f]/10 text-[#f5e6b8]",
    panel: "from-[#1a1508] via-[#2d2410] to-[#0a1a2e]",
  },
};

const INTERVAL_MS = 6000;

export function PricingHeroCarousel({ currentPlanBanner }: { currentPlanBanner?: ReactNode }) {
  const { locale } = useI18n();
  const [active, setActive] = useState(0);
  const [direction, setDirection] = useState<"next" | "prev">("next");
  const [paused, setPaused] = useState(false);
  const [animKey, setAnimKey] = useState(0);

  const goTo = useCallback((index: number, dir: "next" | "prev" = "next") => {
    setDirection(dir);
    setAnimKey((k) => k + 1);
    setActive((index + SLIDES.length) % SLIDES.length);
  }, []);

  const next = useCallback(() => goTo(active + 1, "next"), [active, goTo]);
  const prev = useCallback(() => goTo(active - 1, "prev"), [active, goTo]);

  useEffect(() => {
    if (paused) return;
    const timer = setInterval(next, INTERVAL_MS);
    return () => clearInterval(timer);
  }, [paused, next]);

  const slide = SLIDES[active];
  const theme = THEME_STYLES[slide.theme];
  const Icon = slide.icon;

  return (
    <div
      className="w-full"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      aria-roledescription="carousel"
      aria-label={tri(locale, "Destaques ViabilizA+ África", "ViabilizA+ Africa Highlights", "Points forts ViabilizA+ Afrique")}
    >
      <div className="pricing-hero-slide relative w-full overflow-hidden rounded-2xl shadow-[0_32px_80px_-24px_rgba(10,26,46,0.45)] sm:rounded-3xl">
        {/* Background image full bleed */}
        <div className="absolute inset-0">
          <Image
            key={slide.image}
            src={slide.image}
            alt=""
            fill
            priority={active === 0}
            className="pricing-hero-image object-cover object-center transition-transform duration-[1200ms] ease-out"
            sizes="(max-width: 1280px) 100vw, 1280px"
          />
          <div className={`absolute inset-0 bg-gradient-to-r ${theme.overlay}`} />
          <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-black/10" />
          <div className="pricing-hero-grid absolute inset-0 opacity-[0.06]" aria-hidden />
        </div>

        {/* Content — full width grid */}
        <div
          key={`${slide.id}-${animKey}`}
          className={`relative z-10 grid min-h-[480px] w-full grid-cols-1 lg:min-h-[520px] lg:grid-cols-[1.1fr_0.9fr] ${
            direction === "next" ? "pricing-slide-enter-next" : "pricing-slide-enter-prev"
          }`}
        >
          <div className="flex flex-col justify-between px-6 py-10 sm:px-10 sm:py-12 lg:px-12 lg:py-14">
            <div className="flex items-start justify-between gap-4">
              <span
                className={`pricing-slide-badge inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-[11px] font-bold uppercase tracking-[0.2em] backdrop-blur-sm ${theme.badge}`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                {pick(slide.badge, locale)}
              </span>
              <span className="hidden items-center gap-1.5 rounded-full border border-white/10 bg-black/30 px-3 py-1 text-[10px] font-semibold uppercase tracking-widest text-white/70 backdrop-blur-sm sm:inline-flex">
                <BarChart3 className="h-3 w-3" />
                {tri(locale, "Plano de Preços v1.0", "Pricing Catalog v1.0", "Grille Tarifaire v1.0")}
              </span>
            </div>

            <div className="my-6 max-w-2xl lg:my-8">
              <div className="pricing-slide-icon mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/20 bg-black/25 backdrop-blur-md">
                <Icon className={`h-7 w-7 ${theme.accent}`} />
              </div>
              <h1 className="font-[family-name:var(--font-poppins)] text-3xl font-bold leading-[1.1] tracking-tight text-white sm:text-4xl lg:text-[2.75rem] xl:text-5xl">
                <span className="pricing-slide-line block">{pick(slide.title, locale)}</span>
                <span className={`pricing-slide-line pricing-slide-highlight mt-1 block ${theme.accent}`}>
                  {pick(slide.highlight, locale)}
                </span>
              </h1>
              <p className="pricing-slide-desc mt-4 max-w-xl text-base leading-relaxed text-white/80 sm:text-lg">
                {pick(slide.description, locale)}
              </p>
            </div>

            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="flex flex-wrap gap-3">
                {slide.stats.map((stat, i) => {
                  const statLabel = pick(stat.label, locale);
                  return (
                    <div
                      key={statLabel}
                      className="pricing-slide-stat rounded-2xl border border-white/15 bg-black/30 px-4 py-3 backdrop-blur-md"
                      style={{ animationDelay: `${200 + i * 80}ms` }}
                    >
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-white/55">
                        {statLabel}
                      </p>
                      <p className="mt-0.5 font-[family-name:var(--font-poppins)] text-base font-bold text-white sm:text-lg">
                        {pick(stat.value, locale)}
                      </p>
                    </div>
                  );
                })}
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={prev}
                  aria-label={tri(locale, "Slide anterior", "Previous slide", "Diapositive précédente")}
                  className="flex h-11 w-11 items-center justify-center rounded-full border border-white/25 bg-black/30 text-white backdrop-blur-sm transition hover:bg-white/20"
                >
                  <ChevronLeft className="h-5 w-5" />
                </button>
                <button
                  type="button"
                  onClick={next}
                  aria-label={tri(locale, "Próximo slide", "Next slide", "Diapositive suivante")}
                  className="flex h-11 w-11 items-center justify-center rounded-full border border-white/25 bg-black/30 text-white backdrop-blur-sm transition hover:bg-white/20"
                >
                  <ChevronRight className="h-5 w-5" />
                </button>
              </div>
            </div>
          </div>

          {/* Visual accent panel — desktop only */}
          <div className="relative hidden lg:block">
            <div className={`absolute inset-4 rounded-2xl bg-gradient-to-br opacity-20 ${theme.panel}`} />
            <div className="absolute inset-4 overflow-hidden rounded-2xl border border-white/10 shadow-2xl">
              <Image
                src={slide.image}
                alt={pick(slide.badge, locale)}
                fill
                className="object-cover object-center"
                sizes="560px"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent" />
            </div>
          </div>
        </div>

        <div className="absolute bottom-0 left-0 right-0 z-20 h-1 bg-black/30">
          <div
            key={`progress-${active}-${animKey}`}
            className={`pricing-hero-progress h-full bg-gradient-to-r from-[#c6a43f] to-emerald-400 ${paused ? "pricing-hero-progress-paused" : ""}`}
          />
        </div>
      </div>

      <div className="mt-6 flex flex-col items-center gap-5">
        <div className="flex items-center gap-2" role="tablist" aria-label="Slides">
          {SLIDES.map((s, i) => (
            <button
              key={s.id}
              type="button"
              role="tab"
              aria-selected={i === active}
              aria-label={`${tri(locale, "Slide", "Slide", "Diapo")} ${i + 1}: ${pick(s.badge, locale)}`}
              onClick={() => goTo(i, i > active ? "next" : "prev")}
              className={`rounded-full transition-colors duration-500 ${
                i === active ? "h-2.5 w-8 bg-[#0a1a2e]" : "h-2.5 w-2.5 bg-zinc-300 hover:bg-zinc-400"
              }`}
            />
          ))}
        </div>
        {currentPlanBanner}
      </div>
    </div>
  );
}
