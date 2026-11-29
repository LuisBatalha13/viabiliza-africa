"use client";

import { Suspense } from "react";

import { PageLoader } from "@/components/ui/spinner";
import { ImportsDashboardView } from "@/features/imports/components/imports-dashboard-view";

export default function ImportacoesPage() {
  return (
    <Suspense fallback={<PageLoader layout="section" />}>
      <ImportsDashboardView />
    </Suspense>
  );
}
