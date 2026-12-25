"use client";

import { useEffect, useState, type ReactNode } from "react";
import { Globe2 } from "lucide-react";

import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AdminDepartmentId } from "@/lib/types/auth";

const QUICK_COUNTRIES = [
  { code: "ALL", pt: "ALL · Visão Continental (África)", en: "ALL · Continental View (Africa)", fr: "ALL · Vue Continentale (Afrique)" },
  { code: "AO", pt: "AO · Angola (AOA)", en: "AO · Angola (AOA)", fr: "AO · Angola (AOA)" },
  { code: "NA", pt: "NA · Namíbia (NAD)", en: "NA · Namibia (NAD)", fr: "NA · Namibie (NAD)" },
  { code: "ZA", pt: "ZA · África do Sul (ZAR)", en: "ZA · South Africa (ZAR)", fr: "ZA · Afrique du Sud (ZAR)" },
  { code: "MZ", pt: "MZ · Moçambique (MZN)", en: "MZ · Mozambique (MZN)", fr: "MZ · Mozambique (MZN)" },
  { code: "BW", pt: "BW · Botsuana (BWP)", en: "BW · Botswana (BWP)", fr: "BW · Botswana (BWP)" },
  { code: "CV", pt: "CV · Cabo Verde (CVE)", en: "CV · Cabo Verde (CVE)", fr: "CV · Cap-Vert (CVE)" },
  { code: "ZM", pt: "ZM · Zâmbia (ZMW)", en: "ZM · Zambia (ZMW)", fr: "ZM · Zambie (ZMW)" },
  { code: "ZW", pt: "ZW · Zimbabué (USD)", en: "ZW · Zimbabwe (USD)", fr: "ZW · Zimbabwe (USD)" },
  { code: "TZ", pt: "TZ · Tanzânia (TZS)", en: "TZ · Tanzania (TZS)", fr: "TZ · Tanzanie (TZS)" },
  { code: "CD", pt: "CD · RD Congo (CDF)", en: "CD · DR Congo (CDF)", fr: "CD · RD Congo (CDF)" },
  { code: "NG", pt: "NG · Nigéria (NGN)", en: "NG · Nigeria (NGN)", fr: "NG · Nigéria (NGN)" },
  { code: "KE", pt: "KE · Quénia (KES)", en: "KE · Kenya (KES)", fr: "KE · Kenya (KES)" },
  { code: "RW", pt: "RW · Ruanda (RWF)", en: "RW · Rwanda (RWF)", fr: "RW · Rwanda (RWF)" },
  { code: "EG", pt: "EG · Egipto (EGP)", en: "EG · Egypt (EGP)", fr: "EG · Égypte (EGP)" },
  { code: "SN", pt: "SN · Senegal (XOF)", en: "SN · Senegal (XOF)", fr: "SN · Sénégal (XOF)" },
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
    <div className="space-y-5">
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
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 py-1.5 shadow-sm">
          <Globe2 className="h-4 w-4 text-[#0B2265]" />
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="h-7 bg-transparent text-xs font-bold leading-none text-[#0B2265] focus:outline-none"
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
    </div>
  );
}
