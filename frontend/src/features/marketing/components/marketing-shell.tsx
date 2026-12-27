"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { MessageCircle, Users, X } from "lucide-react";

import { MarketingHeader } from "@/features/marketing/components/marketing-header";
import { BrandLogo } from "@/components/brand/brand-logo";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  WHATSAPP_COMMERCIAL_PHONE,
  WHATSAPP_COMMERCIAL_URL,
  WHATSAPP_GROUP_INVITE_URL,
} from "@/lib/constants/community-links";

export function MarketingShell({
  children,
  topTicker,
}: {
  children: ReactNode;
  topTicker?: ReactNode;
}) {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [waOpen, setWaOpen] = useState(false);

  return (
    <div className="landing-page min-h-screen bg-[#f8faf9] font-[family-name:var(--font-inter)] text-zinc-900">
      <MarketingHeader topSlot={topTicker} />
      <main>{children}</main>
      <footer className="landing-footer border-t border-zinc-200 bg-white">
        <div className="landing-footer-accent" aria-hidden />
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
          <div className="flex flex-col gap-8 lg:flex-row lg:items-start lg:justify-between">
            <div className="max-w-sm">
              <BrandLogo variant="full" size="sm" theme="light" href="/" />
              <p className="mt-4 text-sm leading-relaxed text-zinc-500">
                {t3(
                  "Estudos de viabilidade com rigor bancário, rastreabilidade SHA-256 e relatórios BFA/BDA para Angola e África.",
                  "Bank-grade feasibility studies, SHA-256 traceability, and institutional BFA/BDA/IFC reporting for Angola and Africa.",
                  "Études de faisabilité de niveau bancaire, traçabilité SHA-256 et rapports institutionnels pour l'Angola et l'Afrique.",
                )}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-8 sm:grid-cols-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-zinc-400">
                  {t3("Produto", "Product", "Produit")}
                </p>
                <ul className="mt-3 space-y-2 text-sm font-medium text-zinc-600">
                  <li>
                    <Link href="/screening" className="transition hover:text-[#047857]">
                      {t3("Triagem Gratuita (2 min)", "Free Screening (2 min)", "Tri Gratuit (2 min)")}
                    </Link>
                  </li>
                  <li>
                    <Link href="/institucional" className="transition hover:text-[#047857]">
                      {t3("Dossier Institucional", "Institutional Dossier", "Dossier Institutionnel")}
                    </Link>
                  </li>
                  <li>
                    <Link href="/dados-api" className="transition hover:text-[#047857]">
                      {t3("API de Dados (DaaS)", "Data API (DaaS)", "API Données (DaaS)")}
                    </Link>
                  </li>
                  <li>
                    <Link href="/#funcionalidades" className="transition hover:text-[#047857]">
                      {t3("Funcionalidades", "Features", "Fonctionnalités")}
                    </Link>
                  </li>
                  <li>
                    <Link href="/planos" className="transition hover:text-[#047857]">
                      {t3("Planos", "Pricing", "Tarifs")}
                    </Link>
                  </li>
                </ul>
              </div>
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-zinc-400">
                  {t3("Conta", "Account", "Compte")}
                </p>
                <ul className="mt-3 space-y-2 text-sm font-medium text-zinc-600">
                  <li>
                    <Link href="/login" className="transition hover:text-[#047857]">
                      {t3("Entrar", "Sign In", "Connexion")}
                    </Link>
                  </li>
                  <li>
                    <Link href="/signup" className="transition hover:text-[#047857]">
                      {t3("Registar", "Sign Up", "Créer un compte")}
                    </Link>
                  </li>
                </ul>
              </div>
              <div className="col-span-2 sm:col-span-1">
                <p className="text-xs font-bold uppercase tracking-wider text-zinc-400">
                  {t3("Contacto", "Contact", "Contact")}
                </p>
                <ul className="mt-3 space-y-2 text-sm text-zinc-600">
                  <li>
                    <a href="mailto:comercial@viabiliza.africa" className="transition hover:text-[#047857]">
                      comercial@viabiliza.africa
                    </a>
                  </li>
                  <li>
                    <a
                      href={WHATSAPP_COMMERCIAL_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 font-medium text-[#047857] transition hover:underline"
                    >
                      <MessageCircle className="h-3.5 w-3.5" />
                      <span>WhatsApp: {WHATSAPP_COMMERCIAL_PHONE}</span>
                    </a>
                  </li>
                  <li>
                    <a
                      href={WHATSAPP_GROUP_INVITE_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 font-medium text-zinc-700 transition hover:text-[#047857] hover:underline"
                    >
                      <Users className="h-3.5 w-3.5" />
                      <span>{t3("Grupo Oficial WhatsApp", "Official WhatsApp Group", "Groupe WhatsApp Officiel")}</span>
                    </a>
                  </li>
                </ul>
              </div>
            </div>
          </div>
          <p className="mt-10 border-t border-zinc-100 pt-6 text-center text-xs text-zinc-400">
            © {new Date().getFullYear()} ViabilizA+ África.{" "}
            {t3("Todos os direitos reservados.", "All rights reserved.", "Tous droits réservés.")}
          </p>
        </div>
      </footer>

      {/* Floating Commercial WhatsApp & Official Group Widget (Public Pages Only) */}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-2">
        {waOpen ? (
          <div className="w-72 rounded-2xl border border-emerald-200 bg-white p-3.5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-100 pb-2">
              <p className="text-xs font-bold text-zinc-900">
                {t3("ViabilizA+ no WhatsApp", "ViabilizA+ on WhatsApp", "ViabilizA+ sur WhatsApp")}
              </p>
              <button
                type="button"
                onClick={() => setWaOpen(false)}
                className="rounded-md p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700"
                aria-label={t3("Fechar WhatsApp", "Close WhatsApp", "Fermer WhatsApp")}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="mt-2.5 space-y-2">
              <a
                href={WHATSAPP_COMMERCIAL_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50/70 px-3 py-2 text-xs font-semibold text-emerald-950 transition hover:bg-emerald-100"
              >
                <MessageCircle className="h-4 w-4 shrink-0 text-[#047857]" />
                <div>
                  <p>{t3("Atendimento Comercial", "Commercial Support", "Service Commercial")}</p>
                  <p className="text-[11px] font-normal text-emerald-800">{WHATSAPP_COMMERCIAL_PHONE}</p>
                </div>
              </a>
              <a
                href={WHATSAPP_GROUP_INVITE_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2.5 rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-semibold text-zinc-900 transition hover:bg-zinc-100"
              >
                <Users className="h-4 w-4 shrink-0 text-[#047857]" />
                <div>
                  <p>{t3("Grupo Oficial de Novidades", "Official Updates Group", "Groupe Officiel d'Actualités")}</p>
                  <p className="text-[11px] font-normal text-zinc-600">
                    {t3("Dicas bancárias, planos & campanhas", "Banking insights, plans & campaigns", "Conseils bancaires, offres & campagnes")}
                  </p>
                </div>
              </a>
            </div>
          </div>
        ) : null}

        <button
          type="button"
          onClick={() => setWaOpen((v) => !v)}
          className="inline-flex items-center gap-2 rounded-full bg-[#25D366] px-4 py-2.5 text-xs font-bold text-white shadow-lg transition hover:bg-[#1ebe5d]"
          aria-label="WhatsApp ViabilizA+"
        >
          <MessageCircle className="h-4 w-4" />
          <span className="hidden sm:inline">WhatsApp</span>
        </button>
      </div>
    </div>
  );
}
