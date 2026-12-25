"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, type ComponentType } from "react";
import { LogOut, X, Shield, Plus } from "lucide-react";

import { BrandLogo } from "@/components/brand/brand-logo";
import { CurrencySelector } from "@/components/layout/currency-selector";
import { LocaleSelector } from "@/components/layout/locale-selector";
import { useI18n } from "@/components/providers/locale-provider";
import { useTheme } from "@/components/providers/theme-provider";
import { tri } from "@/i18n/tri";
import { cn } from "@/lib/utils/cn";
import type { User } from "@/lib/types/auth";

type NavIconComponent = ComponentType<{
  className?: string;
  weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone";
}>;

type NavItem = {
  href: string;
  label: string;
  icon: NavIconComponent;
  children?: Array<{
    href: string;
    label: string;
    icon?: NavIconComponent;
    isCta?: boolean;
  }>;
};

interface MobileDrawerProps {
  open: boolean;
  onClose: () => void;
  user: User;
  navItems: NavItem[];
  adminItems: NavItem[];
  isAdmin: boolean;
  onLogout: () => void | Promise<void>;
}

export function MobileDrawer({
  open,
  onClose,
  user,
  navItems,
  adminItems,
  isAdmin,
  onLogout,
}: MobileDrawerProps) {
  const pathname = usePathname();
  const { t, locale } = useI18n();
  const { isDark } = useTheme();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  // Previne rolagem do body quando o drawer estiver aberto
  useEffect(() => {
    if (open) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[60] lg:hidden" aria-modal="true" role="dialog">
      {/* Overlay escuro de fundo com animação suave */}
      <div
        className="va-drawer-backdrop fixed inset-0 z-[60] bg-black/60 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Painel lateral deslizante com animação suave */}
      <div className="va-drawer-panel fixed inset-y-0 left-0 z-[70] flex w-[min(85vw,320px)] flex-col bg-white shadow-2xl">
        {/* Topo do Drawer com Logo e Fechar */}
        <div className="flex h-14 items-center justify-between border-b border-zinc-100 px-4">
          <BrandLogo variant="full" size="sm" theme={isDark ? "dark" : "light"} href="/dashboard" />
          <button
            type="button"
            onClick={onClose}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-100 hover:text-zinc-800"
            aria-label={t3("Fechar menu", "Close menu", "Fermer le menu")}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Informações do Utilizador */}
        <div className="border-b border-zinc-100 bg-zinc-50/70 p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-teal-800 font-semibold text-white shadow-sm">
              {user.full_name?.charAt(0).toUpperCase() || "U"}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-zinc-900">{user.full_name}</p>
              <p className="truncate text-xs text-zinc-500">{user.email}</p>
            </div>
          </div>
          <div className="mt-2.5 flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-md bg-teal-100 px-2 py-0.5 text-[11px] font-semibold text-teal-800">
              {isAdmin ? (
                <>
                  <Shield className="h-3 w-3" />
                  {t3("Administrador", "Administrator", "Administrateur")}
                </>
              ) : user.role === "bank" ? (
                t3("Instituição Financeira", "Financial Institution", "Institution Financière")
              ) : user.role === "financial" ? (
                t3("Consultor Financeiro", "Financial Advisor", "Conseiller Financier")
              ) : (
                t3("Promotor / Empresa", "Promoter / Company", "Promoteur / Entreprise")
              )}
            </span>
          </div>
        </div>

        {/* Links de Navegação com Scroll */}
        <div className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {user.role !== "bank" ? (
            <div>
              <Link
                href="/projects/new"
                onClick={onClose}
                className="flex items-center justify-center gap-2 rounded-lg bg-teal-800 text-white font-semibold text-sm py-2.5 px-4 shadow-sm hover:bg-teal-900 transition"
              >
                <Plus className="h-4 w-4" />
                <span>{t("projects.newProject")}</span>
              </Link>
            </div>
          ) : null}

          {/* Seção Principal */}
          <div>
            <p className="mb-2 px-2 text-[10px] font-bold uppercase tracking-wider text-zinc-400">
              {t("nav.home")}
            </p>
            <nav className="space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                return (
                  <div key={item.href} className="space-y-1">
                    <Link
                      href={item.href}
                      onClick={onClose}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition",
                        active
                          ? "bg-teal-800 text-white shadow-sm"
                          : "text-zinc-700 hover:bg-zinc-100 hover:text-zinc-900",
                      )}
                    >
                      <Icon className={cn("h-4 w-4", active ? "text-white" : "text-zinc-500")} />
                      {item.label}
                    </Link>
                    {item.children?.length ? (
                      <div className="ml-4 space-y-1 border-l-2 border-teal-100 pl-3">
                        {item.children.map((child) => {
                          const ChildIcon = child.icon;
                          return (
                            <Link
                              key={child.href}
                              href={child.href}
                              onClick={onClose}
                              className={cn(
                                "flex items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-semibold transition",
                                child.isCta
                                  ? "bg-[#0B1F3A] text-white"
                                  : pathname === child.href
                                    ? "bg-teal-50 text-teal-900"
                                    : "text-zinc-600 hover:bg-zinc-100",
                              )}
                            >
                              {ChildIcon ? <ChildIcon className="h-3.5 w-3.5" /> : null}
                              {child.label}
                            </Link>
                          );
                        })}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </nav>
          </div>

          {/* Seção de Administração */}
          {isAdmin ? (
            <div>
              <p className="mb-2 px-2 text-[10px] font-bold uppercase tracking-wider text-zinc-400">
                {t("nav.admin")}
              </p>
              <nav className="space-y-1">
                {adminItems.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={onClose}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
                        active
                          ? "bg-teal-800 text-white shadow-sm"
                          : "text-zinc-700 hover:bg-zinc-100 hover:text-zinc-900",
                      )}
                    >
                      <Icon className={cn("h-4 w-4", active ? "text-white" : "text-zinc-500")} />
                      {item.label}
                    </Link>
                  );
                })}
              </nav>
            </div>
          ) : null}

          {/* Preferências (Moeda & Idioma) */}
          <div className="border-t border-zinc-100 pt-4">
            <p className="mb-2.5 px-2 text-[10px] font-bold uppercase tracking-wider text-zinc-400">
              {t3("Preferências", "Preferences", "Préférences")}
            </p>
            <div className="space-y-2.5 px-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-zinc-600">{t3("Moeda", "Currency", "Devise")}</span>
                <CurrencySelector />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-zinc-600">{t3("Idioma", "Language", "Langue")}</span>
                <LocaleSelector />
              </div>
            </div>
          </div>
        </div>

        {/* Rodapé do Drawer com Logout */}
        <div className="border-t border-zinc-100 p-3">
          <button
            type="button"
            onClick={() => {
              onClose();
              void onLogout();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm font-semibold text-rose-700 transition hover:bg-rose-100 active:bg-rose-200"
          >
            <LogOut className="h-4 w-4" />
            {t("common.logout")}
          </button>
        </div>
      </div>
    </div>
  );
}
