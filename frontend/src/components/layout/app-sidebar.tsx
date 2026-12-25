"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ComponentType } from "react";
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Plus,
} from "lucide-react";

import { BrandLogo } from "@/components/brand/brand-logo";
import { Tooltip } from "@/components/ui/tooltip";
import { useI18n } from "@/components/providers/locale-provider";
import { useTheme } from "@/components/providers/theme-provider";
import { tri } from "@/i18n/tri";
import { cn } from "@/lib/utils/cn";
import type { User } from "@/lib/types/auth";

type NavIconComponent = ComponentType<{
  className?: string;
  weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone";
}>;

type NavChild = {
  href: string;
  label: string;
  icon?: NavIconComponent;
  isCta?: boolean;
};

type NavItem = {
  href: string;
  label: string;
  icon: NavIconComponent;
  group?: "primary" | "ecosystem";
  children?: NavChild[];
};

const STORAGE_KEY = "va-sidebar-collapsed";
const ECO_STORAGE_KEY = "va-sidebar-eco-open";

export function AppSidebar({
  user,
  navItems,
  adminItems,
  isAdmin,
}: {
  user: User;
  navItems: NavItem[];
  adminItems: NavItem[];
  isAdmin: boolean;
}) {
  const { t, locale } = useI18n();
  const { isDark } = useTheme();
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [ecoOpen, setEcoOpen] = useState(user.role === "financial" || user.role === "admin");

  const primaryItems = navItems.filter((it) => it.group !== "ecosystem");
  const ecosystemItems = navItems.filter((it) => it.group === "ecosystem");

  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === "1") setCollapsed(true);
    const onEcoPath = ecosystemItems.some(
      (it) => pathname === it.href || pathname.startsWith(`${it.href}/`),
    );
    const storedEco = localStorage.getItem(ECO_STORAGE_KEY);
    if (onEcoPath) {
      setEcoOpen(true);
    } else if (storedEco === "1" || storedEco === "0") {
      setEcoOpen(storedEco === "1");
    }
    setMounted(true);
  }, [pathname]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!mounted) return;
    localStorage.setItem(STORAGE_KEY, collapsed ? "1" : "0");
    document.documentElement.style.setProperty("--sidebar-width", collapsed ? "72px" : "220px");
  }, [collapsed, mounted]);

  useEffect(() => {
    document.documentElement.style.setProperty("--sidebar-width", "220px");
    return () => {
      document.documentElement.style.removeProperty("--sidebar-width");
    };
  }, []);

  function toggle() {
    setCollapsed((c) => !c);
  }

  return (
    <aside
      className={cn(
        "va-sidebar fixed inset-y-0 left-0 z-30 hidden flex-col border-r border-slate-200 bg-white shadow-sm transition-[width] duration-300 ease-out lg:flex",
        collapsed ? "w-[72px]" : "w-[220px]",
        mounted && "va-sidebar-in",
      )}
    >
      <div className={cn("flex h-14 items-center border-b border-[var(--border)]", collapsed ? "justify-center px-2" : "px-3")}>
        <BrandLogo
          variant={collapsed ? "mark" : "full"}
          size={collapsed ? "md" : "sm"}
          theme={isDark ? "dark" : "light"}
          href="/dashboard"
          priority
        />
      </div>

      {user.role !== "bank" ? (
        <div className="p-2 border-b border-slate-100">
          <Tooltip label={collapsed ? t("projects.newProject") : ""}>
            <Link
              href="/projects/new"
              className={cn(
                "flex items-center justify-center gap-2 rounded-lg bg-teal-700 text-white font-semibold text-xs py-2.5 px-3 hover:bg-teal-800 transition shadow-sm",
                collapsed && "px-0"
              )}
            >
              <Plus className="h-4 w-4 shrink-0" />
              {!collapsed ? <span>{t("projects.newProject")}</span> : null}
            </Link>
          </Tooltip>
        </div>
      ) : null}

      <nav className="flex-1 space-y-0.5 overflow-y-auto overflow-x-hidden px-2 py-3">
        {!collapsed ? (
          <p className="va-sidebar-label mb-1 px-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            {t("nav.home")}
          </p>
        ) : null}
        {primaryItems.map((item) => (
          <SidebarLink key={item.href} item={item} pathname={pathname} collapsed={collapsed} />
        ))}

        {ecosystemItems.length > 0 ? (
          <div className="mt-4 pt-3 border-t border-slate-100">
            {!collapsed ? (
              <button
                type="button"
                onClick={() => {
                  const next = !ecoOpen;
                  setEcoOpen(next);
                  localStorage.setItem(ECO_STORAGE_KEY, next ? "1" : "0");
                }}
                className="va-sidebar-label mb-1 flex w-full items-center justify-between px-2 py-1 text-[10px] font-bold uppercase tracking-wider text-slate-500 hover:text-slate-800 transition"
              >
                <span>{tri(locale, "Ecossistema & Dados", "Ecosystem & Markets", "Écosystème & Marchés")}</span>
                {ecoOpen ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
              </button>
            ) : null}
            {(collapsed || ecoOpen) ? (
              <div className="space-y-0.5">
                {ecosystemItems.map((item) => (
                  <SidebarLink key={item.href} item={item} pathname={pathname} collapsed={collapsed} />
                ))}
              </div>
            ) : null}
          </div>
        ) : null}

        {isAdmin ? (
          <>
            {!collapsed ? (
              <p className="va-sidebar-label mb-1 mt-5 px-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {t("nav.admin")}
              </p>
            ) : null}
            {adminItems.map((item) => (
              <SidebarLink key={item.href} item={item} pathname={pathname} collapsed={collapsed} />
            ))}
          </>
        ) : null}
      </nav>

      <div className="border-t border-[var(--border)] p-2">
        {!collapsed ? (
          <div className="va-sidebar-label mb-2 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2.5">
            <p className="truncate text-xs font-semibold text-slate-900">{user.full_name}</p>
            <p className="truncate text-[11px] text-slate-600">{user.email}</p>
          </div>
        ) : null}
        <Tooltip label={collapsed ? t("nav.expand") : t("nav.collapse")}>
          <button
            type="button"
            onClick={toggle}
            className="va-btn-interactive flex w-full items-center justify-center gap-2 rounded-lg border border-[var(--border)] bg-white py-2 text-xs font-medium text-[var(--muted)] hover:bg-slate-50 hover:text-[var(--foreground)]"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            {!collapsed ? <span className="va-sidebar-label">{t("nav.collapse")}</span> : null}
          </button>
        </Tooltip>
      </div>
    </aside>
  );
}

function SidebarLink({
  item,
  pathname,
  collapsed,
}: {
  item: NavItem;
  pathname: string;
  collapsed: boolean;
}) {
  const childActive =
    item.children?.some((c) => pathname === c.href || pathname.startsWith(`${c.href}/`)) ?? false;
  const active =
    item.href === "/admin"
      ? pathname === "/admin"
      : pathname === item.href || pathname.startsWith(`${item.href}/`) || childActive;
  const Icon = item.icon;

  const link = (
    <Link
      href={item.href}
      data-tour={item.href === "/projects" ? "nav-projects" : undefined}
      className={cn(
        "flex items-center rounded-lg py-2.5 text-[13px] font-semibold transition-colors duration-200",
        collapsed ? "justify-center px-2" : "gap-2.5 px-2.5",
        active
          ? "va-nav-active font-semibold text-teal-900"
          : "text-slate-700 hover:bg-teal-50/80 hover:text-slate-900",
      )}
    >
      <Icon weight="duotone" className={cn("h-[18px] w-[18px] shrink-0", active ? "text-emerald-700" : "text-slate-500")} />
      {!collapsed ? <span className="va-sidebar-label truncate">{item.label}</span> : null}
    </Link>
  );

  if (collapsed) {
    return <Tooltip label={item.label}>{link}</Tooltip>;
  }

  if (!item.children || item.children.length === 0) {
    return link;
  }

  return (
    <div className="space-y-1">
      {link}
      <div className="ml-3.5 space-y-1 border-l-2 border-teal-100 pl-2.5 py-0.5">
        {item.children.map((child) => {
          const ChildIcon = child.icon;
          const isExactNew = child.href === "/projects/new";
          const isChildActive = isExactNew
            ? pathname === "/projects/new"
            : child.href === "/escritorio"
              ? pathname === "/escritorio"
              : pathname === child.href ||
                (pathname.startsWith(`${child.href}/`) && pathname !== "/projects/new");

          if (child.isCta) {
            return (
              <Link
                key={child.href}
                href={child.href}
                className="mt-1 flex items-center gap-2 rounded-lg bg-[#0B1F3A] px-2.5 py-1.5 text-[12px] font-semibold text-white shadow-sm transition hover:bg-teal-800"
              >
                {ChildIcon ? <ChildIcon className="h-3.5 w-3.5 shrink-0 text-[#C6973F]" /> : null}
                <span className="truncate">{child.label}</span>
              </Link>
            );
          }

          return (
            <Link
              key={child.href}
              href={child.href}
              data-tour={child.href === "/projects" ? "nav-projects" : undefined}
              className={cn(
                "flex items-center gap-2 rounded-md px-2 py-1.5 text-[12px] font-medium transition",
                isChildActive
                  ? "bg-teal-50 font-semibold text-teal-900"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900",
              )}
            >
              {ChildIcon ? (
                <ChildIcon className={cn("h-3.5 w-3.5 shrink-0", isChildActive ? "text-teal-700" : "text-slate-400")} />
              ) : null}
              <span className="truncate">{child.label}</span>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
