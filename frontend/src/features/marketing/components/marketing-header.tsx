"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Menu, X } from "lucide-react";

import { BrandLogo } from "@/components/brand/brand-logo";
import { LocaleSelector } from "@/components/layout/locale-selector";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { cn } from "@/lib/utils/cn";

const NAV_DEFS = [
  { href: "/markets", pt: "Markets Terminal", en: "Markets Terminal", fr: "Markets Terminal", routeMatch: "/markets" },
  { href: "/institucional", pt: "Institucional", en: "Institutional", fr: "Institutionnel", routeMatch: "/institucional" },
  { href: "/summit", pt: "Summit 2028", en: "Summit 2028", fr: "Summit 2028", routeMatch: "/summit" },
  { href: "/#funcionalidades", pt: "Funcionalidades", en: "Features", fr: "Fonctionnalités" },
  { href: "/planos", pt: "Planos", en: "Pricing", fr: "Tarifs", routeMatch: "/planos" },
] as const;

function NavLink({
  href,
  label,
  active,
  onClick,
  className,
}: {
  href: string;
  label: string;
  active?: boolean;
  onClick?: () => void;
  className?: string;
}) {
  return (
    <Link
      href={href}
      onClick={onClick}
      className={cn(
        "group landing-nav-link relative block py-2 text-[13px] font-semibold tracking-wide transition-colors sm:text-sm",
        active ? "text-[#047857]" : "text-zinc-600 hover:text-[#0a1a2e]",
        className,
      )}
      aria-current={active ? "page" : undefined}
    >
      {label}
      <span
        className={cn(
          "absolute bottom-0 left-0 h-0.5 rounded-full bg-[#047857] transition-[width,background-color,opacity] duration-300",
          active ? "w-full opacity-100" : "w-0 opacity-0 group-hover:w-full group-hover:opacity-100",
        )}
        aria-hidden
      />
    </Link>
  );
}

export function MarketingHeader({ topSlot }: { topSlot?: ReactNode } = {}) {
  const pathname = usePathname();
  const { isAuthenticated, isLoading } = useAuth();
  const { locale } = useI18n();
  const reduce = useReducedMotion();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navItems = NAV_DEFS.map((item) => ({
    ...item,
    label: tri(locale, item.pt, item.en, item.fr),
  }));

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    document.body.style.overflow = mobileOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [mobileOpen]);

  const closeMobile = useCallback(() => setMobileOpen(false), []);

  return (
    <>
      <div className="bg-[#111715]/95 backdrop-blur-2xl px-4 py-1.5 text-center text-[11px] font-medium text-white">
        <Link href="/#summit-2028" className="inline-flex flex-wrap items-center justify-center gap-2 hover:underline">
          <span className="rounded-full bg-amber-600 px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-zinc-950">
            SUMMIT 2028
          </span>
          <span>
            {tri(
              locale,
              "Viabiliza+Africa Summit 2028 — From Ideas to Bankable Projects · Pré-registo institucional aberto →",
              "Viabiliza+Africa Summit 2028 — From Ideas to Bankable Projects · Institutional pre-registration open →",
              "Viabiliza+Africa Summit 2028 — Des Idées aux Projets Bancables · Pré-inscription ouverte →",
            )}
          </span>
        </Link>
      </div>
      <div className="sticky top-0 z-50">
        {topSlot}
        <motion.header
          initial={reduce ? false : { y: -20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className={cn(
            "landing-header transition-[box-shadow,background] duration-300",
            scrolled
              ? "landing-header-scrolled border-b border-zinc-200/90 bg-white/95 shadow-[0_8px_30px_-12px_rgba(10,26,46,0.12)] backdrop-blur-xl"
              : "border-b border-zinc-200/60 bg-white/80 backdrop-blur-lg",
          )}
        >
        <div className="landing-header-accent" aria-hidden />
        <div
          className={cn(
            "mx-auto flex w-full max-w-7xl items-center justify-between gap-3 px-4 sm:px-6",
            scrolled ? "py-2.5" : "py-3.5",
          )}
        >
          <BrandLogo variant="full" size="md" theme="light" href="/" priority />

          <nav className="hidden items-center md:flex lg:gap-1" aria-label={tri(locale, "Navegação principal", "Primary navigation", "Navigation principale")}>
            {navItems.map((item) => (
              <div key={item.href} className="px-3 lg:px-4">
                <NavLink
                  href={item.href}
                  label={item.label}
                  active={"routeMatch" in item && pathname.startsWith(item.routeMatch)}
                />
              </div>
            ))}
          </nav>

          <div className="hidden items-center gap-2.5 md:flex">
            <LocaleSelector />
            {!isLoading && isAuthenticated ? (
              <>
                <Link
                  href="/conta/assinatura"
                  className="rounded-full px-4 py-2 text-sm font-medium text-zinc-600 transition hover:bg-zinc-100 hover:text-zinc-900"
                >
                  {tri(locale, "Assinatura", "Subscription", "Abonnement")}
                </Link>
                <Link href="/dashboard" className="landing-header-cta-primary">
                  {tri(locale, "Dashboard", "Dashboard", "Tableau de bord")}
                </Link>
              </>
            ) : (
              <>
                <Link
                  href="/login"
                  className="rounded-full border border-zinc-200 bg-white px-4 py-2.5 text-sm font-semibold text-zinc-700 transition hover:border-zinc-300 hover:bg-zinc-50"
                >
                  {tri(locale, "Entrar", "Sign in", "Connexion")}
                </Link>
                <Link href="/signup" className="landing-header-cta-primary">
                  {tri(locale, "Começar grátis", "Start free", "Commencer")}
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            className="flex h-10 w-10 items-center justify-center rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl text-zinc-800 shadow-sm transition hover:bg-zinc-50 md:hidden"
            aria-expanded={mobileOpen}
            aria-controls="landing-mobile-nav"
            aria-label={mobileOpen ? tri(locale, "Fechar menu", "Close menu", "Fermer le menu") : tri(locale, "Abrir menu", "Open menu", "Ouvrir le menu")}
            onClick={() => setMobileOpen((o) => !o)}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </motion.header>
      </div>

      <div
        id="landing-mobile-nav"
        className={cn(
          "fixed inset-0 z-40 md:hidden",
          mobileOpen ? "pointer-events-auto" : "pointer-events-none",
        )}
        aria-hidden={!mobileOpen}
      >
        <button
          type="button"
          className={cn(
            "absolute inset-0 bg-[#0a1a2e]/45 backdrop-blur-sm transition-opacity duration-300",
            mobileOpen ? "opacity-100" : "opacity-0",
          )}
          aria-label={tri(locale, "Fechar menu", "Close menu", "Fermer le menu")}
          onClick={closeMobile}
        />
        <div
          className={cn(
            "landing-mobile-panel absolute left-0 right-0 top-16 border-b border-zinc-200 bg-white px-4 pb-6 pt-3 shadow-xl transition-[transform,opacity,box-shadow,background-color] duration-300 ease-out",
            mobileOpen ? "translate-y-0 opacity-100" : "-translate-y-3 opacity-0",
          )}
        >
          <nav className="flex flex-col gap-0.5" aria-label={tri(locale, "Navegação móvel", "Mobile navigation", "Navigation mobile")}>
            {navItems.map((item) => (
              <NavLink
                key={item.href}
                href={item.href}
                label={item.label}
                active={"routeMatch" in item && pathname.startsWith(item.routeMatch)}
                onClick={closeMobile}
                className="rounded-xl px-3 py-3.5 hover:bg-emerald-50/60"
              />
            ))}
          </nav>
          <div className="mt-4 flex flex-col gap-2 border-t border-zinc-100 pt-4">
            <div className="pb-2">
              <LocaleSelector />
            </div>
            {!isLoading && isAuthenticated ? (
              <>
                <Link
                  href="/dashboard"
                  className="landing-header-cta-primary text-center"
                  onClick={closeMobile}
                >
                  {tri(locale, "Dashboard", "Dashboard", "Tableau de bord")}
                </Link>
                <Link
                  href="/conta/assinatura"
                  className="rounded-full border border-zinc-200 py-3 text-center text-sm font-semibold text-zinc-700"
                  onClick={closeMobile}
                >
                  {tri(locale, "Minha assinatura", "My subscription", "Mon abonnement")}
                </Link>
              </>
            ) : (
              <>
                <Link href="/signup" className="landing-header-cta-primary text-center" onClick={closeMobile}>
                  {tri(locale, "Começar grátis", "Start free", "Commencer")}
                </Link>
                <Link
                  href="/login"
                  className="rounded-full border border-zinc-200 py-3 text-center text-sm font-semibold text-zinc-700"
                  onClick={closeMobile}
                >
                  {tri(locale, "Entrar", "Sign in", "Connexion")}
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
