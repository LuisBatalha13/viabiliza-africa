"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Building2, Handshake, ShieldCheck } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { partnershipsApi, type PublicPartnerItem } from "@/lib/api/partnerships-api";

export function LandingPartnersFeed({ compact = false }: { compact?: boolean }) {
  const { locale } = useI18n();
  const reduce = useReducedMotion();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [partners, setPartners] = useState<PublicPartnerItem[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    void partnershipsApi
      .listPublicFeed()
      .then((res) => {
        if (active) {
          setPartners(res.items ?? []);
          setLoaded(true);
        }
      })
      .catch(() => {
        if (active) setLoaded(true);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loaded && partners.length === 0) {
    return (
      <section className={compact ? "rounded-3xl border border-teal-200/70 bg-gradient-to-r from-[#07162c] to-[#0a2a38] p-6 text-white" : "border-y border-white/10 bg-[#07182d] py-12 text-white"}>
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-4 sm:flex-row sm:items-center sm:px-6">
          <div className="space-y-1">
            <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.2em] text-amber-300">
              <Handshake className="h-3.5 w-3.5" />
              {t3("Rede de Parcerias Institucionais", "Institutional Partnerships Network", "Réseau de Partenariats Institutionnels")}
            </p>
            <h3 className="text-lg font-bold text-white sm:text-xl">
              {t3(
                "Ordens Profissionais, Universidades, Bancos & DFIs",
                "Professional Orders, Universities, Banks & DFIs",
                "Ordres Professionnels, Universités, Banques & IFI",
              )}
            </h3>
            <p className="max-w-2xl text-xs text-slate-300">
              {t3(
                "Todas as instituições com protocolo activo ou patrocínio confirmado na ViabilizA+ África surgem automaticamente nesta vitrine oficial.",
                "Every institution with an active protocol or confirmed Summit partnership is showcased automatically in this official feed.",
                "Toute institution disposant d'un protocole actif ou d'un partenariat confirmé apparaît automatiquement dans cette vitrine officielle.",
              )}
            </p>
          </div>
          <Link
            href="/summit#parcerias"
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-amber-600 px-4 py-2.5 text-xs font-bold text-slate-950 shadow-sm transition hover:bg-amber-300"
          >
            {t3("Propor Parceria Institucional", "Propose Institutional Partnership", "Proposer un Partenariat")}
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>
    );
  }

  if (!loaded) return null;

  const marqueeLoop = partners.length >= 4 ? [...partners, ...partners] : partners;

  return (
    <section
      aria-label={t3("Feed de Parceiros Institucionais", "Institutional Partners Feed", "Vitrine des Partenaires")}
      className={compact ? "overflow-hidden rounded-3xl border border-teal-200/70 bg-[#07182d] py-7 text-white shadow-lg" : "overflow-hidden border-y border-white/10 bg-[#07182d] py-12 text-white"}
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.2em] text-amber-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              {t3("Parceiros Institucionais Oficiais", "Official Institutional Partners", "Partenaires Institutionnels Officiels")}
            </p>
            <h2 className="mt-1 text-xl font-bold text-white sm:text-2xl">
              {t3(
                "Instituições em Parceria com a ViabilizA+ África",
                "Institutions Partnered with ViabilizA+ Africa",
                "Institutions Partenaires de ViabilizA+ Afrique",
              )}
            </h2>
          </div>
          <Link
            href="/summit#parcerias"
            className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300/40 bg-amber-600/10 px-3.5 py-2 text-xs font-semibold text-amber-200 transition hover:bg-amber-600/20"
          >
            {t3("Aderir às Parcerias", "Join Partnerships", "Rejoindre les Partenariats")}
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      <div className="relative mt-7 overflow-hidden">
        {reduce || partners.length < 4 ? (
          <div className="mx-auto flex max-w-7xl flex-wrap justify-center gap-4 px-4 sm:px-6">
            {partners.map((p) => (
              <PartnerFeedCard key={p.id || p.institution_name} partner={p} />
            ))}
          </div>
        ) : (
          <motion.div
            className="flex w-max gap-5 px-4"
            animate={{ x: ["0%", "-50%"] }}
            transition={{ x: { type: "tween", repeat: Infinity, duration: Math.max(24, partners.length * 6), ease: "linear" } }}
          >
            {marqueeLoop.map((p, idx) => (
              <PartnerFeedCard key={`${p.id || p.institution_name}-${idx}`} partner={p} />
            ))}
          </motion.div>
        )}
      </div>
    </section>
  );
}

function PartnerFeedCard({ partner }: { partner: PublicPartnerItem }) {
  return (
    <div className="flex w-72 shrink-0 items-center gap-3.5 rounded-2xl border border-white/15 bg-white/95 p-3.5 text-slate-900 shadow-md">
      <div className="flex h-14 w-14 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
        {partner.logo_data_uri ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={partner.logo_data_uri}
            alt={partner.institution_name}
            className="h-full w-full object-contain p-1"
          />
        ) : partner.acronym ? (
          <span className="text-xs font-extrabold tracking-tight text-[#07162c]">{partner.acronym}</span>
        ) : (
          <Building2 className="h-6 w-6 text-[#07162c]" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          <p className="truncate text-xs font-bold text-slate-900">{partner.institution_name}</p>
          <span className="shrink-0 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-bold text-emerald-800">
            {partner.country}
          </span>
        </div>
        {partner.program_focus ? (
          <p className="mt-0.5 truncate text-[11px] font-medium text-teal-800">{partner.program_focus}</p>
        ) : null}
        {partner.tagline ? (
          <p className="mt-0.5 truncate text-[10px] text-slate-500">{partner.tagline}</p>
        ) : null}
      </div>
    </div>
  );
}
