"use client";

import Link from "next/link";
import { FileSpreadsheet, Landmark, Lock, Presentation } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { tri } from "@/i18n/tri";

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
        eyebrow={tri(
          locale,
          "Mercado de Capitais & Admissão em Bolsa (Big Four Suite)",
          "Capital Markets & Stock Exchange Listing (Big Four Suite)",
          "Marchés de Capitaux & Introduction en Bourse (Suite Big Four)",
        )}
        title={tri(
          locale,
          "Valuation Corporativo & Documentação por Bolsa Africana",
          "Exchange-Specific IPO & Corporate Valuation Pack",
          "Valorisation Corporate & Documentation par Bourse Africaine",
        )}
        description={tri(
          locale,
          "Sincronizado automaticamente com os indicadores e fluxos deste projecto para BODIVA, JSE, NGX, BVM, BVC, EGX ou Casablanca.",
          "Auto-synced directly from this project's indicators & financials for BODIVA, JSE, NGX, BVM, BVC, EGX or Casablanca.",
          "Synchronisé automatiquement avec les indicateurs et flux de ce projet pour BODIVA, JSE, NGX, BVM, BVC, EGX ou Casablanca.",
        )}
      />
      {!ipoAccess ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300/70 bg-amber-50/60 p-4">
          <div className="flex items-start gap-2.5">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <div className="text-xs text-amber-950">
              <p className="font-semibold">
                {tri(
                  locale,
                  "Os pacotes para Bolsas de Valores (BODIVA, JSE, NGX, BVM, BVC, EGX, CSE) pertencem ao módulo autónomo IPO Advisory.",
                  "Stock Exchange Packs (BODIVA, JSE, NGX, BVM, BVC) belong to the standalone IPO Advisory module.",
                  "Les packs pour Bourses de Valeurs (BODIVA, JSE, NGX, BVM, BVC, EGX, CSE) appartiennent au module autonome IPO Advisory.",
                )}
              </p>
              <p className="mt-0.5 text-amber-800">
                {tri(
                  locale,
                  "Pode continuar a gerar acima os Relatórios de Valuation Geral / Internacional incluídos no seu plano.",
                  "You can still generate International Equity Valuation Reports above with your active plan.",
                  "Vous pouvez toujours générer ci-dessus les Rapports de Valorisation Générale / Internationale inclus dans votre forfait.",
                )}
              </p>
            </div>
          </div>
          <Link href="/planos">
            <Button size="sm" variant="secondary">
              {tri(
                locale,
                "Activar em /planos",
                "Unlock IPO Advisory",
                "Activer dans /planos",
              )}
            </Button>
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                {tri(
                  locale,
                  "Bolsa de Valores Alvo",
                  "Target Stock Exchange",
                  "Bourse de Valeurs Cible",
                )}
              </label>
              <select
                value={selectedExchange}
                onChange={(e) => onExchangeChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-[#0B2265]"
              >
                <option value="BODIVA">BODIVA — Angola (AOA · CMC)</option>
                <option value="JSE">JSE — {tri(locale, "África do Sul", "South Africa", "Afrique du Sud")} (ZAR · King IV)</option>
                <option value="NGX">NGX — {tri(locale, "Nigéria", "Nigeria", "Nigéria")} (NGN · SEC Nigeria)</option>
                <option value="BVM">BVM — {tri(locale, "Moçambique", "Mozambique", "Mozambique")} (MZN · CMVM/BM)</option>
                <option value="BVC">BVC — {tri(locale, "Cabo Verde", "Cape Verde", "Cap-Vert")} (CVE · AGMVM)</option>
                <option value="EGX">EGX — {tri(locale, "Egipto", "Egypt", "Égypte")} (EGP · FRA)</option>
                <option value="CSE">Casablanca CSE — {tri(locale, "Marrocos", "Morocco", "Maroc")} (MAD · AMMC)</option>
              </select>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                size="sm"
                onClick={() => onDownload("ipo_excel_model", "xlsx")}
                loading={ipoDownloading === "ipo_excel_model:xlsx"}
              >
                <FileSpreadsheet className="h-4 w-4" />{" "}
                {tri(locale, "Excel 9 Abas IPO", "9-Tab IPO Excel Model", "Modèle Excel IPO 9 Onglets")}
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
                  <Landmark className="h-4 w-4" />{" "}
                  {tri(locale, "Abrir Workspace /ipo", "Open /ipo Workspace", "Ouvrir l'Espace /ipo")}
                </Button>
              </Link>
            </div>
          </div>

          <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {(
              [
                [
                  "valuation_10ch",
                  tri(
                    locale,
                    `Valuation ${selectedExchange} (10 Capítulos)`,
                    `${selectedExchange} Valuation (10 Chapters)`,
                    `Valorisation ${selectedExchange} (10 Chapitres)`,
                  ),
                ],
                [
                  "ipo_prospectus",
                  tri(
                    locale,
                    `Prospecto Preliminar ${selectedExchange} (14 Capítulos)`,
                    `${selectedExchange} Preliminary Prospectus (14 Ch.)`,
                    `Prospectus Préliminaire ${selectedExchange} (14 Chap.)`,
                  ),
                ],
                [
                  "due_diligence_pack",
                  tri(
                    locale,
                    `Due Diligence 5 Frentes (${selectedExchange})`,
                    `5-Workstream Due Diligence (${selectedExchange})`,
                    `Due Diligence 5 Volets (${selectedExchange})`,
                  ),
                ],
                [
                  "governance_esg_pack",
                  tri(
                    locale,
                    `ESG & Governação (${selectedExchange})`,
                    `ESG & Governance (${selectedExchange})`,
                    `ESG & Gouvernance (${selectedExchange})`,
                  ),
                ],
                [
                  "legal_audit_growth_pack",
                  tri(
                    locale,
                    "Pareceres, Auditor & Pós-IPO",
                    "Legal Opinions, Audit & Post-IPO",
                    "Avis Juridiques, Audit & Post-IPO",
                  ),
                ],
              ] as const
            ).map(([docType, label]) => (
              <div
                key={docType}
                className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 py-2.5"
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
