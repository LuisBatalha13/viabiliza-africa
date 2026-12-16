"use client";

import { UsersRound } from "lucide-react";

import { AdminCountrySectionShell } from "@/features/admin/components/admin-country-section-shell";
import { AdminHrPanel } from "@/features/admin/components/admin-hr-panel";

export default function AdminHrPage() {
  return (
    <AdminCountrySectionShell
      department="hr"
      eyebrowPt="Direcção de Recursos Humanos"
      eyebrowEn="Human Resources Directorate"
      eyebrowFr="Direction des Ressources Humaines"
      titlePt="Recursos Humanos, Equipas Nacionais & Comité Summit"
      titleEn="Human Resources, Country Teams & Summit Committee"
      titleFr="Ressources Humaines, Équipes Pays & Comité Sommet"
      icon={<UsersRound className="h-6 w-6 text-[#0B2265]" />}
    >
      {({ country, canEdit, canDirector }) => (
        <AdminHrPanel
          countryScope={country}
          canEdit={canEdit}
          canDelete={canDirector}
        />
      )}
    </AdminCountrySectionShell>
  );
}
