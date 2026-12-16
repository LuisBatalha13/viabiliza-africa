"use client";

import { useState } from "react";
import { CalendarCheck2, Globe2 } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { AdminPartnershipsAgendaPanel } from "@/features/admin/components/admin-partnerships-agenda-panel";
import { tri } from "@/i18n/tri";

const QUICK_COUNTRIES = [
  { code: "ALL", pt: "Todos os Países (Pan-África)", en: "All Countries (Pan-Africa)", fr: "Tous Pays (Pan-Afrique)" },
  { code: "AO", pt: "AO · Angola", en: "AO · Angola", fr: "AO · Angola" },
  { code: "NA", pt: "NA · Namíbia", en: "NA · Namibia", fr: "NA · Namibie" },
  { code: "ZA", pt: "ZA · África do Sul", en: "ZA · South Africa", fr: "ZA · Afrique du Sud" },
  { code: "MZ", pt: "MZ · Moçambique", en: "MZ · Mozambique", fr: "MZ · Mozambique" },
  { code: "BW", pt: "BW · Botsuana", en: "BW · Botswana", fr: "BW · Botswana" },
  { code: "CV", pt: "CV · Cabo Verde", en: "CV · Cabo Verde", fr: "CV · Cap-Vert" },
  { code: "NG", pt: "NG · Nigéria", en: "NG · Nigeria", fr: "NG · Nigéria" },
  { code: "KE", pt: "KE · Quénia", en: "KE · Kenya", fr: "KE · Kenya" },
];

export default function AdminPartnershipsAgendaPage() {
  const { locale } = useI18n();
  const [country, setCountry] = useState("ALL");

  return (
    <main className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-teal-700">
            {tri(locale, "Direcção de Relações Institucionais", "Institutional Relations Directorate", "Direction des Relations Institutionnelles")}
          </p>
          <h1 className="mt-1 flex items-center gap-2 text-2xl font-bold text-slate-900">
            <CalendarCheck2 className="h-6 w-6 text-[#0B2265]" />
            {tri(
              locale,
              "Relações Institucionais, Agenda Gantt & Alertas",
              "Institutional Relations, Gantt Agenda & Alerts",
              "Relations Institutionnelles, Gantt & Alertes",
            )}
          </h1>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 shadow-sm">
          <Globe2 className="h-4 w-4 text-[#0B2265]" />
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="bg-transparent text-xs font-bold text-[#0B2265] focus:outline-none"
          >
            {QUICK_COUNTRIES.map((c) => (
              <option key={c.code} value={c.code}>
                {tri(locale, c.pt, c.en, c.fr)}
              </option>
            ))}
          </select>
        </div>
      </div>

      <AdminPartnershipsAgendaPanel countryScope={country} canEdit canDelete />
    </main>
  );
}
