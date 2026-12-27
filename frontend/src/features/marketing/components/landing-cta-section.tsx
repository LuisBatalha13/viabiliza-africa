"use client";

import Image from "next/image";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";

import { MessageCircle, Users } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { BRAND_LOGO_PATH } from "@/lib/constants/brand-assets";
import {
  WHATSAPP_COMMERCIAL_PHONE,
  WHATSAPP_COMMERCIAL_URL,
  WHATSAPP_GROUP_INVITE_URL,
} from "@/lib/constants/community-links";

export function LandingCtaSection() {
  const { locale } = useI18n();
  const reduce = useReducedMotion();

  return (
    <section className="landing-section-padding mx-auto max-w-7xl px-4 sm:px-6">
      <motion.div
        initial={{ opacity: 0, scale: 0.96, y: 40 }}
        whileInView={{ opacity: 1, scale: 1, y: 0 }}
        viewport={{ once: true, amount: 0.35 }}
        transition={{ duration: 0.75, ease: [0.22, 1, 0.36, 1] }}
        className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#064e3b] via-[#047857] to-[#0a1a2e] px-8 py-14 text-center text-white shadow-2xl sm:px-16"
      >
        <div className="relative mx-auto flex max-w-lg flex-col items-center">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.1 }}
          >
            <Image src={BRAND_LOGO_PATH} alt="" width={180} height={70} className="mb-6 h-14 w-auto opacity-95" />
          </motion.div>
          <motion.h2
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.15 }}
            className="landing-heading-xl text-white"
          >
            {tri(
              locale,
              "Não fazemos os números justificar decisões.",
              "We don't make numbers justify decisions.",
              "Nous ne faisons pas les chiffres justifier des décisions.",
            )}
          </motion.h2>
          <motion.p
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            transition={{ delay: 0.25 }}
            className="mt-4 text-base text-emerald-50/90"
          >
            {tri(
              locale,
              "Fazemos as evidências orientar decisões. Teste a viabilidade do seu projecto em 2 minutos ou conheça o nosso programa de pilotos institucionais.",
              "We let evidence guide decisions. Screen your project in 2 minutes or explore our institutional 60-day pilot program.",
              "Nous laissons les preuves guider les décisions. Testez votre projet en 2 minutes ou découvrez notre programme pilote institutionnel.",
            )}
          </motion.p>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: 0.35 }}
            className="mt-8 flex flex-wrap justify-center gap-3"
          >
            <motion.div whileHover={{ scale: 1.05, y: -2 }} whileTap={{ scale: 0.97 }}>
              <Link
                href="/screening"
                className="landing-cta-shine inline-block rounded-full bg-white px-8 py-3.5 text-sm font-bold text-[#064e3b] shadow-lg transition hover:bg-emerald-50"
              >
                {tri(locale, "Triagem gratuita (2 min)", "Free 2-min screening", "Tri gratuit (2 min)")}
              </Link>
            </motion.div>
            <motion.div whileHover={{ scale: 1.03, y: -2 }} whileTap={{ scale: 0.98 }}>
              <Link
                href="/institucional"
                className="inline-block rounded-full border border-white/40 px-7 py-3.5 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                {tri(locale, "Dossier Institucional", "Institutional Dossier", "Dossier Institutionnel")}
              </Link>
            </motion.div>
            <motion.div whileHover={{ scale: 1.03, y: -2 }} whileTap={{ scale: 0.98 }}>
              <Link
                href="/planos"
                className="inline-block rounded-full border border-white/25 px-7 py-3.5 text-sm font-semibold text-emerald-50 transition hover:bg-white/10"
              >
                {tri(locale, "Comparar planos", "Compare plans", "Comparer les offres")}
              </Link>
            </motion.div>
          </motion.div>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-4 text-xs text-emerald-100/90">
            <a
              href={WHATSAPP_GROUP_INVITE_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 font-medium underline-offset-4 hover:text-white hover:underline"
            >
              <Users className="h-3.5 w-3.5 text-[#25D366]" />
              <span>{tri(locale, "Entrar no Grupo Oficial WhatsApp", "Join Official WhatsApp Group", "Rejoindre le Groupe WhatsApp")}</span>
            </a>
            <span className="opacity-40">·</span>
            <a
              href={WHATSAPP_COMMERCIAL_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 font-medium underline-offset-4 hover:text-white hover:underline"
            >
              <MessageCircle className="h-3.5 w-3.5 text-[#25D366]" />
              <span>{tri(locale, "Comercial:", "Sales:", "Commercial :")} {WHATSAPP_COMMERCIAL_PHONE}</span>
            </a>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
