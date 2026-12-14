"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  FolderKanban,
  LayoutDashboard,
  Menu,
  Plus,
  Shield,
  Briefcase,
  CreditCard,
  Landmark,
} from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { cn } from "@/lib/utils/cn";
import type { User } from "@/lib/types/auth";

interface MobileBottomNavProps {
  user: User;
  onOpenMenu: () => void;
}

export function MobileBottomNav({ user, onOpenMenu }: MobileBottomNavProps) {
  const pathname = usePathname();
  const { t, locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const isBank = user.role === "bank";
  const isAdmin = user.role === "admin";
  const isFinancial = user.role === "financial";

  const contextualItem = isBank
    ? { href: "/financiador", label: t("nav.financier"), icon: Landmark }
    : isAdmin
      ? { href: "/admin", label: "Admin", icon: Shield }
      : isFinancial
        ? { href: "/escritorio", label: t("nav.myOffice"), icon: Briefcase }
        : { href: "/conta/assinatura", label: t3("Conta", "Plan", "Compte"), icon: CreditCard };

  const items = isBank
    ? [contextualItem]
    : [
        { href: "/dashboard", label: t("nav.dashboard"), icon: LayoutDashboard },
        { href: "/projects", label: t("nav.projects"), icon: FolderKanban },
        { href: "/projects/new", label: t3("Novo", "New", "Nouveau"), icon: Plus, isCta: true },
        contextualItem,
      ];

  return (
    <nav className="va-bottom-nav fixed bottom-0 left-0 right-0 z-40 flex h-16 items-center justify-around border-t border-zinc-200 bg-white/95 px-1.5 pb-[env(safe-area-inset-bottom)] backdrop-blur-md shadow-lg lg:hidden">
      {items.map((item) => {
        const Icon = item.icon;
        const active =
          item.href === "/projects/new"
            ? pathname === "/projects/new"
            : item.href === "/dashboard"
              ? pathname === "/dashboard"
              : item.href === "/projects"
                ? pathname === "/projects" || (pathname.startsWith("/projects/") && pathname !== "/projects/new")
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
        return (
          <Link
            key={item.href}
            href={item.href}
            className={cn(
              "flex flex-1 flex-col items-center justify-center gap-0.5 py-1.5 text-[11px] font-medium transition",
              active ? "text-teal-800 font-bold" : "text-zinc-500 hover:text-zinc-900",
            )}
          >
            <div
              className={cn(
                "flex h-7 w-7 items-center justify-center rounded-lg transition",
                "isCta" in item && item.isCta
                  ? "bg-teal-700 text-white shadow-sm"
                  : active
                    ? "bg-teal-100/70 text-teal-800"
                    : "text-zinc-500",
              )}
            >
              <Icon className="h-4 w-4" />
            </div>
            <span className="truncate max-w-[66px]">{item.label}</span>
          </Link>
        );
      })}

      {/* Botão para abrir o Drawer completo com todos os links */}
      <button
        type="button"
        onClick={onOpenMenu}
        className="flex flex-1 flex-col items-center justify-center gap-1 py-1.5 text-[11px] font-medium text-zinc-500 hover:text-zinc-900 transition"
      >
        <div className="flex h-7 w-7 items-center justify-center rounded-lg text-zinc-500">
          <Menu className="h-5 w-5" />
        </div>
        <span>Menu</span>
      </button>
    </nav>
  );
}
