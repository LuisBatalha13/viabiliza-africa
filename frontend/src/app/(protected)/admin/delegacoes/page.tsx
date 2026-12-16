"use client";

import { ShieldCheck } from "lucide-react";

import { AdminCountrySectionShell } from "@/features/admin/components/admin-country-section-shell";
import { AdminDelegationsPanel } from "@/features/admin/components/admin-delegations-panel";

export default function AdminDelegationsPage() {
  return (
    <AdminCountrySectionShell
      department="executive"
      eyebrowPt="Direcção Geral & Governação RBAC"
      eyebrowEn="Executive Directorate & RBAC Governance"
      eyebrowFr="Direction Générale & Gouvernance RBAC"
      titlePt="Direcções, Competências & Delegação por País"
      titleEn="Directorates, Mandates & Country Delegation"
      titleFr="Directions, Mandats & Délégations par Pays"
      icon={<ShieldCheck className="h-6 w-6 text-[#0B2265]" />}
    >
      {({ country }) => <AdminDelegationsPanel countryScope={country} />}
    </AdminCountrySectionShell>
  );
}
