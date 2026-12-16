"use client";

import { useEffect, useState, type ReactNode } from "react";
import { Globe2 } from "lucide-react";

import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AdminDepartmentId } from "@/lib/types/auth";

const QUICK_COUNTRIES = [
  { code: "ALL", pt: "ALL · Visão Continental", en: "ALL · Continental View", fr: "ALL · Vue Continentale" },
  { code: "AO", pt: "AO · Angola", en: "AO · Angola", fr: "AO · Angola" },
  { code: "NA", pt: "NA · Namíbia", en: "NA · Namibia", fr: "NA · Namibie" },
  { code: "ZA", pt: "ZA · África do Sul", en: "ZA · South Africa", fr: "ZA · Afrique du Sud" },
  { code: "MZ", pt: "MZ · Moçambique", en: "MZ · Mozambique", fr: "MZ · Mozambique" },
  { code: "BW", pt: "BW · Botsuana", en: "BW · Botswana", fr: "BW · Botswana" },
  { code: "CV", pt: "CV · Cabo Verde", en: "CV · Cabo Verde", fr: "CV · Cap-Vert" },
  { code: "NG", pt: "NG · Nigéria", en: "NG · Nigeria", fr: "NG · Nigéria" },
  { code: "KE", pt: "KE · Quénia", en: "KE · Kenya", fr: "KE · Kenya" },
  { code: "RW", pt: "RW · Ruanda", en: "RW · Rwanda", fr: "RW · Rwanda" },
  { code: "EG", pt: "EG · Egipto", en: "EG · Egypt", fr: "EG · Égypte" },
  { code: "SN", pt: "SN · Senegal", en: "SN · Senegal", fr: "SN · Sénégal" },
];

export interface DepartmentPermissions {
  country: string;
  canEdit: boolean;
  canDirector: boolean;
}

interface AdminCountrySectionShellProps {
  department: AdminDepartmentId;
  eyebrowPt: string;
  eyebrowEn: string;
  eyebrowFr: string;
  titlePt: string;
  titleEn: string;
  titleFr: string;
  icon: ReactNode;
  children: (ctx: DepartmentPermissions) => ReactNode;
}

export function AdminCountrySectionShell({
  department,
  eyebrowPt,
  eyebrowEn,
  eyebrowFr,
  titlePt,
  titleEn,
  titleFr,
  icon,
  children,
}: AdminCountrySectionShellProps) {
  const { user } = useAuth();
  const { locale } = useI18n();
  const scope = user?.admin_scope;
  const isSuper = user?.role === "admin" || Boolean(scope?.is_super_admin);
  const allowed = scope?.countries ?? ["ALL"];
  const canAll = isSuper || allowed.includes("ALL");

  const [country, setCountry] = useState<string>(canAll ? "ALL" : (allowed[0] || "AO"));

  useEffect(() => {
    if (!canAll && allowed.length > 0 && !allowed.includes(country)) {
      setCountry(allowed[0]);
    }
  }, [canAll, allowed, country]);

  const matching = (scope?.assignments ?? []).filter(
    (a) => a.is_active !== false && (a.department === department || a.department === "executive"),
  );
  const canDirector = isSuper || matching.some((a) => a.access_level === "director");
  const canEdit = canDirector || matching.some((a) => a.access_level === "operator");

  const options = QUICK_COUNTRIES.filter(
    (c) => (c.code === "ALL" ? canAll : canAll || allowed.includes(c.code)),
  );

  return (
    <main className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-teal-700">
            {tri(locale, eyebrowPt, eyebrowEn, eyebrowFr)}
          </p>
          <h1 className="mt-1 flex items-center gap-2 text-2xl font-bold text-slate-900">
            {icon}
            {tri(locale, titlePt, titleEn, titleFr)}
          </h1>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 shadow-sm">
          <Globe2 className="h-4 w-4 text-[#0B2265]" />
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="bg-transparent text-xs font-bold text-[#0B2265] focus:outline-none"
          >
            {options.map((c) => (
              <option key={c.code} value={c.code}>
                {tri(locale, c.pt, c.en, c.fr)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {children({ country, canEdit, canDirector })}
    </main>
  );
}
