import type { Metadata } from "next";
import { Suspense } from "react";

import { MorningCallStudio } from "@/features/markets/components/morning-call-studio";

export const metadata: Metadata = {
  title: "Morning Call Original (08:00–09:15 WAT) | Viabiliza+Markets",
  description:
    "O Mercado Angolano & SADC, antes da abertura. Transmissão diária em directo das 08:00 às 09:15 WAT com indicadores reais de câmbio, índices iVAB, Brent e dívida pública.",
};

export default function MorningCallPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#07162c]" />}>
      <MorningCallStudio />
    </Suspense>
  );
}
