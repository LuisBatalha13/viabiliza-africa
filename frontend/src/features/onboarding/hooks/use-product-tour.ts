"use client";

import { useCallback, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

const STORAGE_KEY = "va-product-tour-v1";

export type TourStep = {
  id: string;
  target: string;
  titlePt: string;
  titleEn: string;
  titleFr: string;
  bodyPt: string;
  bodyEn: string;
  bodyFr: string;
  route?: string;
  tab?: string;
};

export const PRODUCT_TOUR_STEPS: TourStep[] = [
  {
    id: "dashboard",
    target: '[data-tour="dashboard-hero"]',
    titlePt: "Bem-vindo ao ViabilizA+",
    titleEn: "Welcome to ViabilizA+",
    titleFr: "Bienvenue sur ViabilizA+",
    bodyPt: "O seu painel centraliza projectos, alertas de plano e actividade recente.",
    bodyEn: "Your dashboard centralizes projects, plan alerts and recent activity.",
    bodyFr: "Votre tableau de bord centralise projets, alertes et activité récente.",
    route: "/dashboard",
  },
  {
    id: "projects",
    target: '[data-tour="nav-projects"]',
    titlePt: "Projectos de viabilidade",
    titleEn: "Feasibility projects",
    titleFr: "Projets de faisabilité",
    bodyPt: "Crie estudos estruturados por sector, país e moeda.",
    bodyEn: "Create structured studies by sector, country and currency.",
    bodyFr: "Créez des études structurées par secteur, pays et devise.",
    route: "/projects",
  },
  {
    id: "ingestion",
    target: '[data-tour="tab-ingestion"]',
    titlePt: "Ingestão rastreável",
    titleEn: "Traceable ingestion",
    titleFr: "Ingestion traçable",
    bodyPt: "Importe Excel, faça scraping ou ingestão automática com hash SHA-256.",
    bodyEn: "Import Excel, scrape prices or run auto-ingestion with SHA-256 hashes.",
    bodyFr: "Importez Excel ou lancez l'auto-ingestion traçable par SHA-256.",
    route: "/projects",
    tab: "ingestion",
  },
  {
    id: "analysis",
    target: '[data-tour="tab-analysis"]',
    titlePt: "Análise financeira",
    titleEn: "Financial analysis",
    titleFr: "Analyse financière",
    bodyPt: "Calcule 60+ indicadores, Monte Carlo e cenários comparáveis.",
    bodyEn: "Calculate 60+ indicators, Monte Carlo and comparable scenarios.",
    bodyFr: "Calculez 60+ indicateurs, Monte Carlo et scénarios comparables.",
    route: "/projects",
    tab: "analysis",
  },
  {
    id: "reports",
    target: '[data-tour="tab-reports"]',
    titlePt: "Relatórios institucionais",
    titleEn: "Institutional reports",
    titleFr: "Rapports institutionnels",
    bodyPt: "Gere PDF Internacional, BFA ou BDA com QR de verificação.",
    bodyEn: "Generate International, BFA or BDA PDFs with verification QR.",
    bodyFr: "Générez des rapports PDF vérifiés par QR code.",
    route: "/projects",
    tab: "reports",
  },
];

export function useProductTour() {
  const pathname = usePathname();
  const router = useRouter();
  const [active, setActive] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onStart = () => {
      setStepIndex(0);
      setActive(true);
    };
    window.addEventListener("va:start-product-tour", onStart);
    return () => window.removeEventListener("va:start-product-tour", onStart);
  }, []);

  const step = PRODUCT_TOUR_STEPS[stepIndex];

  const goToStep = useCallback(
    (index: number) => {
      const s = PRODUCT_TOUR_STEPS[index];
      if (!s) return;
      setStepIndex(index);
      if (s.route && !pathname.startsWith(s.route)) {
        router.push(s.route);
      }
      if (s.tab && typeof window !== "undefined") {
        sessionStorage.setItem("va-tour-tab", s.tab);
      }
    },
    [pathname, router],
  );

  function next() {
    if (stepIndex >= PRODUCT_TOUR_STEPS.length - 1) {
      finish();
      return;
    }
    goToStep(stepIndex + 1);
  }

  function skip() {
    finish();
  }

  function finish() {
    localStorage.setItem(STORAGE_KEY, "1");
    setActive(false);
    sessionStorage.removeItem("va-tour-tab");
  }

  function restart() {
    localStorage.removeItem(STORAGE_KEY);
    setStepIndex(0);
    setActive(true);
    goToStep(0);
  }

  return { active, step, stepIndex, total: PRODUCT_TOUR_STEPS.length, next, skip, finish, restart, goToStep };
}
