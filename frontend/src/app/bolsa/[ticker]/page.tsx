import type { Metadata } from "next";

import { PublicIssuerProfile } from "@/features/markets/components/public-issuer-profile";

export const metadata: Metadata = {
  title: "Emitente Cotado | ViabilizA+ Markets (BODIVA & SADC)",
  description:
    "Perfil público, cotação de fecho, múltiplos e pares comparáveis de emitentes admitidos na BODIVA e bolsas africanas.",
};

export default async function PublicIssuerPage({
  params,
}: {
  params: Promise<{ ticker: string }>;
}) {
  const { ticker } = await params;
  return <PublicIssuerProfile ticker={ticker} />;
}
