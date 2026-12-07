"use client";

import type { RefObject } from "react";
import {
  Building2,
  CheckCircle2,
  Coins,
  Download,
  FileSpreadsheet,
  FileText,
  FileUp,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <div className="flex items-center gap-2">
          <Badge variant="success" className="px-2.5 py-0.5 text-xs">
            Inteligência Documental Bancária
          </Badge>
          <span className="text-xs text-zinc-500">Aviso 10/2022 BNA · AIPEX</span>
        </div>
        <h2 className="text-xl font-semibold text-zinc-900">Dossier Documental da Empresa</h2>
        <p className="text-sm text-zinc-600">
          Carregue os documentos oficiais da empresa. A inteligência do ViabilizA+ extrai automaticamente NIF,
          Capital Social, Sócios, Equipamentos/CAPEX e Faturação para preencher os formulários e enriquecer
          as 22 secções do estudo de viabilidade.
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="flex flex-col justify-between rounded-xl border border-emerald-100 bg-white p-5 shadow-sm transition-all hover:border-emerald-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
              <Building2 className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">Certidão Comercial / Pacto Social</h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                Extrai NIF, Razão Social, Sede, Objecto Social, Capital Social e Sócios-Gerentes.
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
                    NIF: <strong>{dossierFiles["certidao"].extracted.nif}</strong>
                  </p>
                ) : null}
                {dossierFiles["certidao"].extracted.share_capital ? (
                  <p>
                    Capital: <strong>{dossierFiles["certidao"].extracted.share_capital}</strong>
                  </p>
                ) : null}
                {dossierFiles["certidao"].extracted.partners &&
                dossierFiles["certidao"].extracted.partners.length > 0 ? (
                  <p className="truncate">
                    Sócios: <strong>{dossierFiles["certidao"].extracted.partners.join(", ")}</strong>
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
              {dossierFiles["certidao"] ? "Substituir Certidão" : "Carregar Certidão (PDF)"}
            </Button>
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-teal-100 bg-white p-5 shadow-sm transition-all hover:border-teal-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
              <Coins className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">Factura Pró-Forma / Cotações CAPEX</h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                Cotações de máquinas, equipamentos e obras para justificar o montante de investimento.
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
                    Orçamento:{" "}
                    <strong>
                      {Number(dossierFiles["proforma"].extracted.total_budget).toLocaleString()} AOA
                    </strong>
                  </p>
                ) : null}
                {dossierFiles["proforma"].extracted.capex_items &&
                dossierFiles["proforma"].extracted.capex_items.length > 0 ? (
                  <p>
                    Itens identificados:{" "}
                    <strong>{dossierFiles["proforma"].extracted.capex_items.length} equipamentos</strong>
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
              <Sparkles className="h-3.5 w-3.5 text-amber-300 mr-1" />
              {dossierFiles["proforma"] ? "Regerar / Personalizar Pró-Forma" : "Gerar Pró-Forma Automática"}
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
                {dossierFiles["proforma"] ? "Carregar Outro" : "Carregar Ficheiro (PDF)"}
              </Button>

              {proformaHtml ? (
                <Button
                  type="button"
                  variant="outline"
                  className="text-xs shrink-0 px-2.5 text-teal-700 hover:bg-teal-50"
                  onClick={onDownloadProformaPdf}
                  loading={downloadingProformaPdf}
                  title="Descarregar PDF Oficial da Factura Pró-Forma"
                >
                  <Download className="h-3.5 w-3.5" />
                </Button>
              ) : null}
            </div>
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-sky-100 bg-white p-5 shadow-sm transition-all hover:border-sky-300">
          <div className="space-y-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-sky-50 text-sky-700">
              <TrendingUp className="h-6 w-6" />
            </div>
            <div>
              <h3 className="font-semibold text-zinc-900">Balanço / Modelo 1 AGT</h3>
              <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                Demonstrações financeiras de exercícios anteriores (opcional para empresas em constituição).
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
                    Receita: <strong>{dossierFiles["balanco"].extracted.financial_metrics.revenue}</strong>
                  </p>
                ) : null}
                {dossierFiles["balanco"].extracted.financial_metrics?.total_assets ? (
                  <p>
                    Activos: <strong>{dossierFiles["balanco"].extracted.financial_metrics.total_assets}</strong>
                  </p>
                ) : null}
                {dossierFiles["balanco"].extracted.financial_metrics?.total_debt ? (
                  <p>
                    Dívida: <strong>{dossierFiles["balanco"].extracted.financial_metrics.total_debt}</strong>
                  </p>
                ) : null}
                <p className="text-[11px] text-sky-700">
                  Métricas integradas automaticamente no modo Expansão.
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
              {dossierFiles["balanco"] ? "Substituir Balanço" : "Carregar Balanço (PDF)"}
            </Button>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200/80 bg-amber-50/60 p-4 text-xs text-amber-900 flex items-start gap-3">
        <Sparkles className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
        <div>
          <p className="font-medium text-amber-950">Avançar com inserção manual ou documentos existentes:</p>
          <p className="mt-0.5 text-amber-800">
            Se não tiver os ficheiros agora, pode clicar directamente em <strong>«Seguinte»</strong> para preencher ou validar os dados da empresa e do investimento manualmente. Poderá anexar o dossier documental a qualquer momento.
          </p>
        </div>
      </div>
    </section>
  );
}
