import type { Metadata } from "next";

import { MarketsPublicPortal } from "@/features/markets/components/markets-public-portal";

export const metadata: Metadata = {
  title: "ViabilizA+ Markets | Terminal Independente BODIVA, SADC & Dívida Pública",
  description:
    "Terminal independente de dados bolsistas de Angola (7 cotadas BODIVA), curva soberana OT-NR e 10 bolsas africanas com subscrição mensal e passes de 24h a 7 dias.",
};

export default function PublicMarketsPage() {
  return <MarketsPublicPortal />;
}
