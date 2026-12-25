import type { Metadata } from "next";
import { Suspense } from "react";

import { PricingPage } from "@/features/subscription/components/pricing-page";

export const metadata: Metadata = {
  title: "ViabilizA+ África | Plans & Pricing",
  description:
    "Starter, Business, Enterprise, IPO & Valuation, Academia & Government — semiannual or annual billing across 29 African markets.",
};

export default function PlanosPage() {
  return (
    <div className="pricing-font-scope min-h-screen font-sans">
      <Suspense fallback={<div className="flex min-h-screen items-center justify-center bg-[#F6F7F6]">ViabilizA+ África…</div>}>
        <PricingPage />
      </Suspense>
    </div>
  );
}
