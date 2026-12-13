import type { Metadata } from "next";
import { SummitPortalView } from "@/features/summit/components/summit-portal-view";

export const metadata: Metadata = {
  title: "Viabiliza+Africa Summit 2028 | Portal Institucional & Operações",
  description:
    "Portal independente do Viabiliza+Africa Summit 2028: inscrições de delegados, submissão de projectos, scoring 7 critérios, patrocínios e equipas gestoras.",
};

export default function SummitPortalPage() {
  return <SummitPortalView />;
}
