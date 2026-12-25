import type { Metadata } from "next";

import { LandingPage } from "@/features/marketing/components/landing-page";

export const metadata: Metadata = {
  title: "ViabilizA+ África | Estudos de viabilidade e investimento",
  description:
    "Plataforma SaaS angolana: modelação financeira, relatórios BFA/BDA, rastreabilidade SHA-256 e portal para financiadores.",
};

export default function HomePage() {
  return (
    <div className="pricing-font-scope min-h-screen font-sans">
      <LandingPage />
    </div>
  );
}
