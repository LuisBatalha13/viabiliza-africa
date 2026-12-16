"use client";

import { CalendarCheck2 } from "lucide-react";

import { AdminCountrySectionShell } from "@/features/admin/components/admin-country-section-shell";
import { AdminPartnershipsAgendaPanel } from "@/features/admin/components/admin-partnerships-agenda-panel";

export default function AdminPartnershipsAgendaPage() {
  return (
    <AdminCountrySectionShell
      department="partnerships"
      eyebrowPt="Direcção de Relações Institucionais"
      eyebrowEn="Institutional Relations Directorate"
      eyebrowFr="Direction des Relations Institutionnelles"
      titlePt="Relações Institucionais, Agenda Gantt & Alertas"
      titleEn="Institutional Relations, Gantt Agenda & Alerts"
      titleFr="Relations Institutionnelles, Gantt & Alertes"
      icon={<CalendarCheck2 className="h-6 w-6 text-[#0B2265]" />}
    >
      {({ country, canEdit, canDirector }) => (
        <AdminPartnershipsAgendaPanel
          countryScope={country}
          canEdit={canEdit}
          canDelete={canDirector}
        />
      )}
    </AdminCountrySectionShell>
  );
}
