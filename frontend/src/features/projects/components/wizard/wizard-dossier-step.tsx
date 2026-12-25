"use client";

import type { RefObject } from "react";
import { Building2, CheckCircle2, Coins, Download, FileSpreadsheet, FileText, FileUp, SlidersHorizontal, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ExtractedCompanyFields } from "@/lib/types/project";

export interface DossierFileEntry {
  filename: string;
  category: string;
  extracted: ExtractedCompanyFields;
  uploadedAt: Date;
}

interface WizardDossierStepProps {
  certidaoFileRef: RefObject<HTMLInputElement | null>;
  proformaFileRef: RefObject<HTMLInputElement | null>;
  balancoFileRef: RefObject<HTMLInputElement | null>;
  dossierFiles: Record<string, DossierFileEntry>;
  extractingDoc: boolean;
  proformaHtml: string | null;
  downloadingProformaPdf: boolean;
  onExtractDocument: (file: File, category: "certidao" | "proforma" | "balanco" | "outro") => void;
  onOpenProformaModal: () => void;
  onDownloadProformaPdf: () => void;
}

export function WizardDossierStep({
  certidaoFileRef,
  proformaFileRef,
  balancoFileRef,
  dossierFiles,
  extractingDoc,
  proformaHtml,
  downloadingProformaPdf,
  onExtractDocument,
  onOpenProformaModal,
  onDownloadProformaPdf,
}: WizardDossierStepProps) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <div className="flex items-center gap-2">
          <Badge variant="success" className="px-2.5 py-0.5 text-xs">
            {t3("Inteligência Documental Bancária", "Bank Document Intelligence", "Intelligence Documentaire Bancaire")}
          </Badge>
          <span className="text-xs text-zinc-500">Aviso 10/2022 BNA · AIPEX</span>
        </div>
        <h2 className="text-xl font-semibold text-zinc-900">
          {t3("Dossier Documental da Empresa", "Company Document Dossier", "Dossier Documentaire de l'Entreprise")}
        </h2>
        <p className="text-sm text-zinc-600">
          {t3(
            "Carregue os documentos oficiais da empresa. A inteligência do ViabilizA+ extrai automaticamente NIF, Capital Social, Sócios, Equipamentos/CAPEX e Faturação para preencher os formulários e enriquecer as 22 secções do estudo de viabilidade.",
            "Upload official company files. ViabilizA+ AI automatically extracts Tax ID, Share Capital, Partners, Equipment/CAPEX and Revenue to pre-fill forms and enrich all 22 study chapters.",
            "Téléversez les documents officiels. L'IA ViabilizA+ extrait automatiquement le NIF, le capital social, les associés, les équipements CAPEX et les revenus pour préremplir l'étude.",
          )}
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="flex flex-col justify-between rounded-xl border border-emerald-100 bg-white p-5 shadow-sm transition-[background-color,border-color,color,box-shadow,transform] hover:border-emerald-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
              <Building2 className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">
                {t3("Certidão Comercial / Pacto Social", "Commercial Certificate / Articles", "Extrait Commercial / Statuts")}
              </h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                {t3(
                  "Extrai NIF, Razão Social, Sede, Objecto Social, Capital Social e Sócios-Gerentes.",
                  "Extracts Tax ID, Legal Name, HQ, Corporate Purpose, Share Capital & Managing Partners.",
                  "Extrait le NIF, la dénomination, le siège, l'objet social, le capital et les gérants.",
                )}
              </p>
            </div>
            {dossierFiles["certidao"] ? (
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5 text-xs text-emerald-800 space-y-1">
                <div className="flex items-center gap-1.5 font-semibold text-emerald-900">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                  <span className="truncate">{dossierFiles["certidao"].filename}</span>
                </div>
                {dossierFiles["certidao"].extracted.nif ? (
                  <p>
                    {t3("NIF:", "Tax ID:", "NIF :")} <strong>{dossierFiles["certidao"].extracted.nif}</strong>
                  </p>
                ) : null}
                {dossierFiles["certidao"].extracted.share_capital ? (
                  <p>
                    {t3("Capital:", "Capital:", "Capital :")} <strong>{dossierFiles["certidao"].extracted.share_capital}</strong>
                  </p>
                ) : null}
                {dossierFiles["certidao"].extracted.partners &&
                dossierFiles["certidao"].extracted.partners.length > 0 ? (
                  <p className="truncate">
                    {t3("Sócios:", "Partners:", "Associés :")} <strong>{dossierFiles["certidao"].extracted.partners.join(", ")}</strong>
                  </p>
                ) : null}
              </div>
            ) : null}
          </div>
          <div className="mt-4 pt-3 border-t border-zinc-100">
            <input
              type="file"
              ref={certidaoFileRef}
              className="hidden"
              accept=".pdf,.txt"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) onExtractDocument(file, "certidao");
              }}
            />
            <Button
              type="button"
              variant={dossierFiles["certidao"] ? "outline" : "primary"}
              className="w-full text-xs"
              loading={extractingDoc}
              onClick={() => certidaoFileRef.current?.click()}
            >
              <FileUp className="h-3.5 w-3.5" />
              {dossierFiles["certidao"]
                ? t3("Substituir Certidão", "Replace Certificate", "Remplacer le document")
                : t3("Carregar Certidão (PDF)", "Upload Certificate (PDF)", "Charger l'extrait (PDF)")}
            </Button>
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-teal-100 bg-white p-5 shadow-sm transition-[background-color,border-color,color,box-shadow,transform] hover:border-teal-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
              <Coins className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">
                {t3("Factura Pró-Forma / Cotações CAPEX", "Pro-Forma Invoice / CAPEX Quotes", "Facture Pro-Forma / Devis CAPEX")}
              </h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                {t3(
                  "Cotações de máquinas, equipamentos e obras para justificar o montante de investimento.",
                  "Machinery, equipment & civil works quotes substantiating the capital budget.",
                  "Devis de machines, équipements et travaux justifiant le montant d'investissement.",
                )}
              </p>
            </div>
            {dossierFiles["proforma"] ? (
              <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-2.5 text-xs text-teal-800 space-y-1">
                <div className="flex items-center gap-1.5 font-semibold text-teal-900">
                  <CheckCircle2 className="h-4 w-4 text-teal-600 shrink-0" />
                  <span className="truncate">{dossierFiles["proforma"].filename}</span>
                </div>
                {dossierFiles["proforma"].extracted.total_budget ? (
                  <p>
                    {t3("Orçamento:", "Budget:", "Budget :")}{" "}
                    <strong>
                      {Number(dossierFiles["proforma"].extracted.total_budget).toLocaleString(intlLocale)} AOA
                    </strong>
                  </p>
                ) : null}
                {dossierFiles["proforma"].extracted.capex_items &&
                dossierFiles["proforma"].extracted.capex_items.length > 0 ? (
                  <p>
                    {t3("Itens identificados:", "Identified items:", "Postes identifiés :")}{" "}
                    <strong>
                      {dossierFiles["proforma"].extracted.capex_items.length}{" "}
                      {t3("equipamentos", "items", "équipements")}
                    </strong>
                  </p>
                ) : null}
              </div>
            ) : null}
          </div>
          <div className="mt-4 pt-3 border-t border-zinc-100 space-y-2">
            <Button
              type="button"
              variant="primary"
              className="w-full text-xs bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-medium shadow-sm"
              onClick={onOpenProformaModal}
            >
              <SlidersHorizontal className="h-3.5 w-3.5 text-amber-300 mr-1" />
              {dossierFiles["proforma"]
                ? t3("Regerar / Personalizar Pró-Forma", "Regenerate / Customize Pro-Forma", "Régénérer / Personnaliser Pro-Forma")
                : t3("Gerar Pró-Forma Automática", "Auto-Generate Pro-Forma", "Générer Pro-Forma Automatique")}
            </Button>

            <div className="flex gap-2">
              <input
                type="file"
                ref={proformaFileRef}
                className="hidden"
                accept=".pdf,.txt"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) onExtractDocument(file, "proforma");
                }}
              />
              <Button
                type="button"
                variant="outline"
                className="w-full text-xs"
                loading={extractingDoc}
                onClick={() => proformaFileRef.current?.click()}
              >
                <FileSpreadsheet className="h-3.5 w-3.5 mr-1" />
                {dossierFiles["proforma"]
                  ? t3("Carregar Outro", "Upload Another", "Charger un autre")
                  : t3("Carregar Ficheiro (PDF)", "Upload File (PDF)", "Charger Fichier (PDF)")}
              </Button>

              {proformaHtml ? (
                <Button
                  type="button"
                  variant="outline"
                  className="text-xs shrink-0 px-2.5 text-teal-700 hover:bg-teal-50"
                  onClick={onDownloadProformaPdf}
                  loading={downloadingProformaPdf}
                  title={t3("Descarregar PDF Oficial da Factura Pró-Forma", "Download Official Pro-Forma PDF", "Télécharger le PDF Pro-Forma Officiel")}
                >
                  <Download className="h-3.5 w-3.5" />
                </Button>
              ) : null}
            </div>
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-sky-100 bg-white p-5 shadow-sm transition-[background-color,border-color,color,box-shadow,transform] hover:border-sky-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-sky-50 text-sky-700">
              <TrendingUp className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">
                {t3("Balanço / Modelo 1 AGT", "Balance Sheet / Tax Filing", "Bilan Comptable / Déclaration")}
              </h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                {t3(
                  "Demonstrações financeiras de exercícios anteriores (opcional para empresas em constituição).",
                  "Prior-year financial statements (optional for newly incorporated companies).",
                  "États financiers antérieurs (facultatif pour les entreprises en cours de constitution).",
                )}
              </p>
            </div>
            {dossierFiles["balanco"] ? (
              <div className="rounded-lg border border-sky-200 bg-sky-50/70 p-2.5 text-xs text-sky-800 space-y-1">
                <div className="flex items-center gap-1.5 font-semibold text-sky-900">
                  <CheckCircle2 className="h-4 w-4 text-sky-600 shrink-0" />
                  <span className="truncate">{dossierFiles["balanco"].filename}</span>
                </div>
                {dossierFiles["balanco"].extracted.financial_metrics?.revenue ? (
                  <p>
                    {t3("Receita:", "Revenue:", "Revenus :")} <strong>{dossierFiles["balanco"].extracted.financial_metrics.revenue}</strong>
                  </p>
                ) : null}
                {dossierFiles["balanco"].extracted.financial_metrics?.total_assets ? (
                  <p>
                    {t3("Activos:", "Assets:", "Actifs :")} <strong>{dossierFiles["balanco"].extracted.financial_metrics.total_assets}</strong>
                  </p>
                ) : null}
                {dossierFiles["balanco"].extracted.financial_metrics?.total_debt ? (
                  <p>
                    {t3("Dívida:", "Debt:", "Dette :")} <strong>{dossierFiles["balanco"].extracted.financial_metrics.total_debt}</strong>
                  </p>
                ) : null}
                <p className="text-[11px] text-sky-700">
                  {t3(
                    "Métricas integradas automaticamente no modo Expansão.",
                    "Metrics automatically synced into Expansion mode.",
                    "Indicateurs intégrés automatiquement en mode Expansion.",
                  )}
                </p>
              </div>
            ) : null}
          </div>
          <div className="mt-4 pt-3 border-t border-zinc-100">
            <input
              type="file"
              ref={balancoFileRef}
              className="hidden"
              accept=".pdf,.txt"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) onExtractDocument(file, "balanco");
              }}
            />
            <Button
              type="button"
              variant={dossierFiles["balanco"] ? "outline" : "secondary"}
              className="w-full text-xs"
              loading={extractingDoc}
              onClick={() => balancoFileRef.current?.click()}
            >
              <FileText className="h-3.5 w-3.5" />
              {dossierFiles["balanco"]
                ? t3("Substituir Balanço", "Replace Balance Sheet", "Remplacer le Bilan")
                : t3("Carregar Balanço (PDF)", "Upload Balance Sheet (PDF)", "Charger le Bilan (PDF)")}
            </Button>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200/80 bg-amber-50/60 p-4 text-xs text-amber-900 flex items-start gap-3">
        <SlidersHorizontal className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
        <div>
          <p className="font-medium text-amber-950">
            {t3(
              "Avançar com inserção manual ou documentos existentes:",
              "Proceed with manual entry or existing files:",
              "Poursuivre avec saisie manuelle ou documents existants :",
            )}
          </p>
          <p className="mt-0.5 text-amber-800">
            {t3(
              "Se não tiver os ficheiros agora, pode clicar directamente em «Seguinte» para preencher ou validar os dados da empresa e do investimento manualmente. Poderá anexar o dossier documental a qualquer momento.",
              "If you do not have files right now, click «Next» to fill or verify company and investment details manually. You can attach documents anytime.",
              "Si vous n'avez pas les fichiers maintenant, cliquez sur « Suivant » pour saisir ou valider les données manuellement. Vous pourrez joindre le dossier plus tard.",
            )}
          </p>
        </div>
      </div>
    </section>
  );
}
