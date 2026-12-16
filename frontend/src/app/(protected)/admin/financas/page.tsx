"use client";

import { Wallet } from "lucide-react";

import { AdminCountrySectionShell } from "@/features/admin/components/admin-country-section-shell";
import { AdminInternalFinancePanel } from "@/features/admin/components/admin-internal-finance-panel";

export default function AdminInternalFinancePage() {
  return (
    <AdminCountrySectionShell
      department="finance"
      eyebrowPt="Direcção de Finanças & Contabilidade"
      eyebrowEn="Internal Finance Directorate"
      eyebrowFr="Direction des Finances Internes"
      titlePt="Finanças Internas, Cloud, APIs & Custos Operacionais"
      titleEn="Internal Finance, Cloud, APIs & Operational Costs"
      titleFr="Finances Internes, Cloud, API & Coûts Opérationnels"
      icon={<Wallet className="h-6 w-6 text-[#0B2265]" />}
    >
      {({ country, canEdit, canDirector }) => (
        <AdminInternalFinancePanel
          countryScope={country}
          canEdit={canEdit}
          canApprove={canDirector}
        />
      )}
    </AdminCountrySectionShell>
  );
}
