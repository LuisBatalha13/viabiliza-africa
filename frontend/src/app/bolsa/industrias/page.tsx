import type { Metadata } from "next";
import { Suspense } from "react";

import { IndustriasWorkspace } from "@/features/markets/components/industrias/industrias-workspace";

export const metadata: Metadata = {
  title: "Índice Viabiliza+Indústrias (DST 001/2026) | Viabiliza+Markets",
  description:
    "Sistema estatístico auditável do Índice Viabiliza+Indústrias (Base Janeiro 2027 = 100), com validação diária, upload Excel (.xlsx) e Sandbox D5 isolado.",
};

export default function IndustriasPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#f4f6f8]" />}>
      <IndustriasWorkspace />
    </Suspense>
  );
}
