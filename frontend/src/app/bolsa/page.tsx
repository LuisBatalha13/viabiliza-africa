import type { Metadata } from "next";

import { MarketsPublicPortal } from "@/features/markets/components/markets-public-portal";

export const metadata: Metadata = {
  title: "Bolsa de Angola (BODIVA) & SADC | ViabilizA+ Markets",
  description:
    "Cotações de fecho das 7 empresas cotadas na BODIVA (BAI, BFA, SBA, BCGA, UNITEL, ENSA, BODIVA), obrigações OT-NR e comparáveis pan-africanos.",
};

export default function BolsaPublicDirectoryPage() {
  return <MarketsPublicPortal defaultExchange="BODIVA" />;
}
