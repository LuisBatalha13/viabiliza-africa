"use client";

import Link from "next/link";
import { FileSpreadsheet, Landmark, Lock, Presentation } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";

interface IpoValuationExportBarProps {
  locale: string;
  ipoAccess: boolean;
  selectedExchange: string;
  ipoDownloading: string | null;
  onExchangeChange: (exchange: string) => void;
  onDownload: (docType: string, format: "pdf" | "docx" | "xlsx" | "pptx") => void;
}

export function IpoValuationExportBar({
  locale,
  ipoAccess,
  selectedExchange,
  ipoDownloading,
  onExchangeChange,
  onDownload,
}: IpoValuationExportBarProps) {
  return (
    <Card
      variant="panel"
      className="border-[#0B2265]/20 bg-gradient-to-br from-slate-50 via-white to-amber-50/30"
    >
      <CardHeader
        eyebrow="Mercado de Capitais & Admissão em Bolsa (Big Four Suite)"
        title={
          locale === "en"
            ? "Exchange-Specific IPO & Corporate Valuation Pack"
            : "Valuation Corporativo & Documentação por Bolsa Africana"
        }
        description={
          locale === "en"
            ? "Auto-synced directly from this project's indicators & financials for BODIVA, JSE, NGX, BVM, BVC, EGX or Casablanca."
            : "Sincronizado automaticamente com os indicadores e fluxos deste projecto para BODIVA, JSE, NGX, BVM, BVC, EGX ou Casablanca."
        }
      />
      {!ipoAccess ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300/70 bg-amber-50/60 p-4">
          <div className="flex items-start gap-2.5">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <div className="text-xs text-amber-950">
              <p className="font-semibold">
                {locale === "en"
                  ? "Stock Exchange Packs (BODIVA, JSE, NGX, BVM, BVC) belong to the standalone IPO Advisory module."
                  : "Os pacotes para Bolsas de Valores (BODIVA, JSE, NGX, BVM, BVC, EGX, CSE) pertencem ao módulo autónomo IPO Advisory."}
              </p>
              <p className="mt-0.5 text-amber-800">
                {locale === "en"
                  ? "You can still generate International Equity Valuation Reports above with your active plan."
                  : "Pode continuar a gerar acima os Relatórios de Valuation Geral / Internacional incluídos no seu plano."}
              </p>
            </div>
          </div>
          <Link href="/planos">
            <Button size="sm" variant="secondary">
              {locale === "en" ? "Unlock IPO Advisory" : "Activar em /planos"}
            </Button>
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                {locale === "en" ? "Target Stock Exchange" : "Bolsa de Valores Alvo"}
              </label>
              <select
                value={selectedExchange}
                onChange={(e) => onExchangeChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-[#0B2265]"
              >
                <option value="BODIVA">BODIVA — Angola (AOA · CMC)</option>
                <option value="JSE">JSE — África do Sul (ZAR · King IV)</option>
                <option value="NGX">NGX — Nigéria (NGN · SEC Nigeria)</option>
                <option value="BVM">BVM — Moçambique (MZN · CMVM/BM)</option>
                <option value="BVC">BVC — Cabo Verde (CVE · AGMVM)</option>
                <option value="EGX">EGX — Egipto (EGP · FRA)</option>
                <option value="CSE">Casablanca CSE — Marrocos (MAD · AMMC)</option>
              </select>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                size="sm"
                onClick={() => onDownload("ipo_excel_model", "xlsx")}
                loading={ipoDownloading === "ipo_excel_model:xlsx"}
              >
                <FileSpreadsheet className="h-4 w-4" /> Excel 9 Abas IPO
              </Button>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => onDownload("investor_deck", "pptx")}
                loading={ipoDownloading === "investor_deck:pptx"}
              >
                <Presentation className="h-4 w-4" /> Roadshow Deck (.pptx)
              </Button>
              <Link href="/ipo">
                <Button size="sm" variant="outline">
                  <Landmark className="h-4 w-4" /> Abrir Workspace /ipo
                </Button>
              </Link>
            </div>
          </div>

          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {(
              [
                ["valuation_10ch", `Valuation ${selectedExchange} (10 Capítulos)`],
                ["ipo_prospectus", `Prospecto Preliminar ${selectedExchange} (14 Capítulos)`],
                ["due_diligence_pack", `Due Diligence 5 Frentes (${selectedExchange})`],
                ["governance_esg_pack", `ESG & Governação (${selectedExchange})`],
                ["legal_audit_growth_pack", "Pareceres, Auditor & Pós-IPO"],
              ] as const
            ).map(([docType, label]) => (
              <div
                key={docType}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5"
              >
                <span className="truncate text-xs font-semibold text-slate-800">{label}</span>
                <div className="flex shrink-0 gap-1">
                  <Button
                    size="sm"
                    variant="outline"
                    loading={ipoDownloading === `${docType}:pdf`}
                    onClick={() => onDownload(docType, "pdf")}
                  >
                    PDF
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    loading={ipoDownloading === `${docType}:docx`}
                    onClick={() => onDownload(docType, "docx")}
                  >
                    Word
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}
