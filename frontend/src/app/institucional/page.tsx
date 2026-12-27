import type { Metadata } from "next";

import { InstitutionalDossierPage } from "@/features/marketing/components/institutional-dossier-page";

export const metadata: Metadata = {
  title: "Dossier Institucional & Parcerias | Viabiliza+Africa",
  description:
    "Proposta de Piloto Técnico (60 dias, sem custos) para Bancos Comerciais, DFIs, AIPEX, BNA, Ordens Profissionais e Universidades em Angola e SADC.",
};

export default function InstitucionalPage() {
  return (
    <div className="pricing-font-scope min-h-screen font-sans">
      <InstitutionalDossierPage />
    </div>
  );
}
