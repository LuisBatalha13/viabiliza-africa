"use client";

import { motion, useReducedMotion } from "framer-motion";
import { BarChart3, Leaf, ShieldCheck, TrendingUp } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { fadeUp, staggerContainer } from "@/features/marketing/lib/landing-motion";

const ITEM_DEFS = [
  {
    icon: TrendingUp,
    pt: "Modelação financeira",
    en: "Financial modelling",
    fr: "Modélisation financière",
    descPt: "VPL, TIR, payback, Monte Carlo e sensibilidade para comités de investimento.",
    descEn: "NPV, IRR, payback, Monte Carlo & sensitivity for investment committees.",
    descFr: "VAN, TRI, payback, Monte-Carlo et sensibilité pour comités d'investissement.",
  },
  {
    icon: ShieldCheck,
    pt: "Integridade SHA-256",
    en: "SHA-256 Integrity",
    fr: "Intégrité SHA-256",
    descPt: "Orçamentos e relatórios com hash verificável, QR Code e auditoria completa.",
    descEn: "Verifiable budget & study hashes, QR Code verification & full audit trail.",
    descFr: "Budgets et rapports avec empreinte vérifiable, QR Code et piste d'audit.",
  },
  {
    icon: Leaf,
    pt: "Multi-setorial & ESG",
    en: "Multi-sector & ESG",
    fr: "Multi-sectoriel & ESG",
    descPt: "Agricultura, indústria, infraestruturas, Digital Twin e relatórios ESG.",
    descEn: "Agribusiness, industry, infrastructure, Digital Twin & IFC ESG compliance.",
    descFr: "Agro-industrie, industrie, infrastructures, Jumeau Numérique et rapports ESG.",
  },
  {
    icon: BarChart3,
    pt: "Angola · SADC · África",
    en: "Angola · SADC · Africa",
    fr: "Angola · SADC · Afrique",
    descPt: "29 países, Geo-Intelligence, V-MICO e portal dedicado para financiadores.",
    descEn: "29 countries, Geo-Intelligence, V-MICO benchmarks & lender portal.",
    descFr: "29 pays, Géo-Intelligence, V-MICO et portail dédié aux banques & IFI.",
  },
];

export function LandingFeaturesGrid() {
  const { locale } = useI18n();
  const reduce = useReducedMotion();
  const items = ITEM_DEFS.map((it) => ({
    icon: it.icon,
    title: tri(locale, it.pt, it.en, it.fr),
    description: tri(locale, it.descPt, it.descEn, it.descFr),
  }));

  return (
    <section className="relative z-10 -mt-8 pb-4 sm:-mt-12">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <motion.div
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.25 }}
          variants={staggerContainer(0.08)}
          className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          {items.map((item, i) => (
            <motion.div
              key={item.title}
              variants={fadeUp}
              custom={i}
              whileHover={reduce ? undefined : { y: -10, transition: { type: "spring", stiffness: 320, damping: 22 } }}
              className="landing-glow-border group border border-zinc-200/90 bg-white p-6 shadow-sm sm:p-7"
            >
              <motion.div
                initial={reduce ? false : { scale: 0, rotate: -120 }}
                whileInView={{ scale: 1, rotate: 0 }}
                viewport={{ once: true }}
                transition={{ type: "spring", stiffness: 200, damping: 16, delay: 0.06 * i }}
                whileHover={reduce ? undefined : { scale: 1.12, rotate: 6 }}
                className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-emerald-50 text-[#047857] transition-colors group-hover:bg-[#047857] group-hover:text-white"
              >
                <item.icon className="h-6 w-6" />
              </motion.div>
              <h2 className="mb-2 text-base font-bold text-[#0a1a2e]">{item.title}</h2>
              <p className="text-sm leading-relaxed text-zinc-600">{item.description}</p>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
