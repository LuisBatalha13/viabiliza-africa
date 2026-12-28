"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState, type ComponentType } from "react";
import { Menu } from "lucide-react";
import {
  Bank,
  Briefcase,
  Buildings,
  CalendarCheck,
  ChartBar,
  ChartLineUp,
  CreditCard,
  Database,
  EnvelopeSimple,
  Factory,
  GearSix,
  GlobeHemisphereWest,
  GraduationCap,
  Graph,
  Handshake,
  MapPinArea,
  Megaphone,
  Pulse,
  Scroll,
  ShieldCheck,
  SlidersHorizontal,
  SquaresFour,
  TrendUp,
  Users,
  UsersThree,
  Wallet,
} from "@phosphor-icons/react";

import { BrandLogo } from "@/components/brand/brand-logo";
import { AppHeaderActions } from "@/components/layout/app-header-actions";
import { AppSidebar } from "@/components/layout/app-sidebar";
import { MobileDrawer } from "@/components/layout/mobile-drawer";
import { MobileBottomNav } from "@/components/layout/mobile-bottom-nav";
import { EditorialCalendarPill } from "@/components/ui/editorial-calendar-pill";
import { FloatingProjectChat } from "@/features/collaboration/components/floating-project-chat";
import { AccountWelcomeCelebration } from "@/features/onboarding/components/account-welcome-celebration";
import { ProductTour } from "@/features/onboarding/components/product-tour";
import { ScreenGuideDialog } from "@/features/onboarding/components/screen-guide-dialog";
import { ClientErrorReporter } from "@/components/telemetry/client-error-reporter";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { useTheme } from "@/components/providers/theme-provider";
import { tri } from "@/i18n/tri";
import { BankPortalShell } from "@/features/financier/components/bank-portal-shell";
import { PageLoader } from "@/components/ui/spinner";

export default function ProtectedLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const { user, isLoading, isAuthenticated, logout } = useAuth();
  const { t, locale } = useI18n();
  const { isDark } = useTheme();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  useEffect(() => {
    setMobileDrawerOpen(false);
  }, [pathname]);

  const navItems = useMemo(() => {
    if (user?.role === "bank") {
      return [{ href: "/financiador", label: t("nav.financier"), icon: Bank }];
    }
    const isOfficeUser = user?.role === "financial" || user?.role === "admin";
    type NavIcon = ComponentType<{ className?: string; weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone" }>;
    const items: Array<{
      href: string;
      label: string;
      icon: NavIcon;
      group?: "primary" | "ecosystem";
      children?: Array<{ href: string; label: string; icon?: NavIcon; isCta?: boolean }>;
    }> = [
      { href: "/dashboard", label: t("nav.dashboard"), icon: SquaresFour, group: "primary" },
      { href: "/projects", label: t("nav.projects"), icon: Briefcase, group: "primary" },
    ];

    if (isOfficeUser) {
      items.push({
        href: "/escritorio",
        label: t("nav.myOffice"),
        icon: Buildings,
        group: "primary",
      });
    }
    items.push({ href: "/conta/assinatura", label: t("nav.subscription"), icon: CreditCard, group: "primary" });
    items.push({
      href: "/preferencias",
      label: tri(locale, "Preferências", "Preferences", "Préférences"),
      icon: SlidersHorizontal,
      group: "primary",
    });

    items.push({ href: "/mercados", label: t("nav.markets"), icon: ChartLineUp, group: "ecosystem" });
    items.push({ href: "/geo", label: "Geo-Intelligence", icon: MapPinArea, group: "ecosystem" });
    items.push({ href: "/investcontrol", label: "InvestControl 360", icon: Pulse, group: "ecosystem" });
    items.push({
      href: "/investidor",
      label: tri(locale, "Viabiliza+ Investor", "Viabiliza+ Investor", "Viabiliza+ Investor"),
      icon: Handshake,
      group: "ecosystem",
    });
    items.push({
      href: "/talento",
      label: tri(locale, "Talento 80–95%", "Talent 80–95%", "Talents 80–95%"),
      icon: GraduationCap,
      group: "ecosystem",
    });
    items.push({
      href: "/ponte-industrial",
      label: tri(locale, "Ponte Industrial", "Industrial Bridge", "Pont Industriel"),
      icon: Factory,
      group: "ecosystem",
    });
    items.push({ href: "/connect", label: t("nav.connect"), icon: Graph, group: "ecosystem" });
    items.push({
      href: "/dados-api",
      label: tri(locale, "Dados API (DaaS)", "Data API (DaaS)", "API Données (DaaS)"),
      icon: Database,
      group: "ecosystem",
    });
    if (isOfficeUser || user?.role === "user") {
      items.push({ href: "/ipo", label: "IPO & Valuation", icon: TrendUp, group: "ecosystem" });
    }
    items.push({ href: "/importacoes", label: t("nav.imports"), icon: GlobeHemisphereWest, group: "ecosystem" });
    return items;
  }, [t, locale, user?.role]);

  const adminItems = useMemo(() => {
    const isSuper = user?.role === "admin" || Boolean(user?.admin_scope?.is_super_admin);
    const depts = new Set(user?.admin_scope?.departments ?? []);
    const hasDept = (dept: string) => isSuper || depts.has("executive") || depts.has(dept as never);

    type NavIcon = ComponentType<{ className?: string; weight?: "thin" | "light" | "regular" | "bold" | "fill" | "duotone" }>;
    const list: Array<{ href: string; label: string; icon: NavIcon; dept?: string }> = [
      { href: "/admin", label: t("nav.adminConsole"), icon: GearSix },
      {
        href: "/admin/parcerias-agenda",
        label: tri(locale, "Relações & Gantt", "Relations & Gantt", "Relations & Gantt"),
        icon: CalendarCheck,
        dept: "partnerships",
      },
      {
        href: "/admin/impacto-governamental",
        label: tri(locale, "Impacto Governamental", "Gov Impact Report", "Impact Gouvernemental"),
        icon: ChartBar,
        dept: "partnerships",
      },
      {
        href: "/admin/financas",
        label: tri(locale, "Finanças Internas", "Internal Finance", "Finances Internes"),
        icon: Wallet,
        dept: "finance",
      },
      {
        href: "/admin/rh",
        label: tri(locale, "Recursos Humanos", "Human Resources", "Ressources Humaines"),
        icon: UsersThree,
        dept: "hr",
      },
      {
        href: "/admin/delegacoes",
        label: tri(locale, "Direcções & Delegações", "Depts & Delegations", "Directions & Délégations"),
        icon: ShieldCheck,
        dept: "executive",
      },
      {
        href: "/admin/marketing",
        label: tri(locale, "Marketing & Relações", "Marketing & Relations", "Marketing & Relations"),
        icon: EnvelopeSimple,
        dept: "marketing",
      },
      { href: "/admin/promocoes", label: t("nav.promotions"), icon: Megaphone, dept: "marketing" },
      { href: "/admin/utilizadores", label: t("nav.users"), icon: Users, dept: "executive" },
      { href: "/admin/escritorios", label: t("nav.offices"), icon: Buildings, dept: "commercial" },
      { href: "/admin/access-logs", label: t("nav.accessLogs"), icon: Scroll, dept: "executive" },
      { href: "/admin/instituicoes", label: t("nav.bankInstitutions"), icon: Bank, dept: "partnerships" },
    ];
    return list.filter((it) => !it.dept || hasDept(it.dept));
  }, [t, locale, user?.role, user?.admin_scope]);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      const search = typeof window !== "undefined" ? window.location.search : "";
      const returnTo = `${pathname}${search}`;
      router.replace(`/login?redirect=${encodeURIComponent(returnTo)}`);
    }
  }, [isLoading, isAuthenticated, pathname, router]);

  useEffect(() => {
    if (!isLoading && user?.role === "bank" && pathname === "/dashboard") {
      router.replace("/financiador");
    }
    const hasAdminAccess = user?.role === "admin" || Boolean(user?.admin_scope?.has_admin_access);
    if (!isLoading && user && pathname.startsWith("/admin") && !hasAdminAccess) {
      router.replace("/dashboard");
    }
  }, [isLoading, user, pathname, router]);

  if (isLoading || !user) {
    return (
      <main className="min-h-screen bg-[var(--background)]">
        <PageLoader message={t("common.loadingSession")} layout="fullscreen" />
      </main>
    );
  }

  const isAdmin = user.role === "admin" || Boolean(user.admin_scope?.has_admin_access);
  const isBankPortal = user.role === "bank";

  if (isBankPortal) {
    return (
      <BankPortalShell user={user} onLogout={() => void logout()}>
        {children}
        <AccountWelcomeCelebration />
        <ScreenGuideDialog />
      </BankPortalShell>
    );
  }

  return (
    <div className="va-themed-shell min-h-screen overflow-x-clip bg-[var(--background)] text-[var(--foreground)]">
      <AppSidebar user={user} navItems={navItems} adminItems={adminItems} isAdmin={isAdmin} />

      <MobileDrawer
        open={mobileDrawerOpen}
        onClose={() => setMobileDrawerOpen(false)}
        user={user}
        navItems={navItems}
        adminItems={adminItems}
        isAdmin={isAdmin}
        onLogout={logout}
      />

      <div className="relative flex min-h-screen min-w-0 flex-col transition-[padding] duration-300 ease-out lg:pl-[var(--sidebar-width,220px)]">
        <header className="sticky top-0 z-40 border-b border-black/[0.08] bg-[#F2F4F2]/90 backdrop-blur-xl dark:border-white/[0.10] dark:bg-[#141716]/90">
          <div className="flex h-14 items-center justify-between gap-2 px-3 sm:px-4 lg:px-5">
            <div className="flex items-center gap-2 lg:hidden">
              <button
                type="button"
                onClick={() => setMobileDrawerOpen(true)}
                className="va-header-pill inline-flex h-9 w-9 items-center justify-center rounded-lg text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900 active:bg-zinc-200 transition"
                aria-label={tri(locale, "Abrir menu", "Open menu", "Ouvrir le menu")}
              >
                <Menu className="h-5 w-5" />
              </button>
              <BrandLogo variant="mark" size="sm" theme={isDark ? "dark" : "light"} href="/dashboard" />
            </div>
            <div className="hidden flex-1 items-center gap-3 lg:flex">
              <EditorialCalendarPill variant="light" />
            </div>
            <AppHeaderActions user={user} onLogout={logout} />
          </div>
        </header>

        <main className="relative min-w-0 flex-1 px-3 py-3 sm:px-4 sm:py-4 lg:px-5 lg:py-5 pb-24 lg:pb-6">{children}</main>
        <AccountWelcomeCelebration />
        <ClientErrorReporter />
        <ProductTour />
        <ScreenGuideDialog />
        {pathname !== "/projects" && pathname !== "/preferencias" ? <FloatingProjectChat /> : null}

        <MobileBottomNav user={user} onOpenMenu={() => setMobileDrawerOpen(true)} />
      </div>
    </div>
  );
}
