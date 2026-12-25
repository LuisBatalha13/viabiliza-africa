"use client";

import { Suspense } from "react";

import { PageLoader } from "@/components/ui/spinner";
import { CustomsSimulatorPanel } from "@/features/customs/components/customs-simulator-panel";
import { ImportsDashboardView } from "@/features/imports/components/imports-dashboard-view";

export default function ImportacoesPage() {
  return (
    <Suspense fallback={<PageLoader layout="section" />}>
      <div className="space-y-6">
        <CustomsSimulatorPanel />
        <ImportsDashboardView />
      </div>
    </Suspense>
  );
}
