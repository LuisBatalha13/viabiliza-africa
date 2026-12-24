"use client";

import type { Dispatch, SetStateAction } from "react";

import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ReportBrandingPayload } from "@/lib/api/reports-api";
import type { DeliverableFormatOption, Project } from "@/lib/types/project";
import type {
  ReportCoverModelId,
  ReportCoverModelOption,
  ReportTemplateOption,
  ReportTemplateStyle,
  ReportType,
} from "@/lib/types/reports";

import { CoverModelSelector } from "./report-cover-studio";
import { DELIVERABLE_FR_MAP, INSTITUTIONAL_META } from "./report-institutional-meta";
import { ReportOutlinePreview } from "./report-outline-preview";
import { ReportTemplateSelector } from "./report-template-selector";

export function ReportGenerateModal({
  open,
  onClose,
  onGenerate,
  generating,
  generateError,
  setGenerateError,
  prereqCheck,
  project,
  branding,
  setBranding,
  coverModels,
  coverStyle,
  setCoverStyle,
  hasPremiumCoverAccess,
  templateStyle,
  templateOptions,
  setTemplateStyle,
  onOpenBrandingModal,
  reportType,
  setReportType,
  reportTypes,
  deliverableFormat,
  setDeliverableFormat,
  deliverableOptions,
  language,
  setLanguage,
  officialCountryLang,
  reportCurrency,
  setReportCurrency,
  includeTeacherGuide,
  setIncludeTeacherGuide,
}: {
  open: boolean;
  onClose: () => void;
  onGenerate: () => void;
  generating: boolean;
  generateError: string | null;
  setGenerateError: (v: string | null) => void;
  prereqCheck: { ready: boolean; pending: string[] } | null;
  project: Project;
  branding: ReportBrandingPayload;
  setBranding: Dispatch<SetStateAction<ReportBrandingPayload>>;
  coverModels: ReportCoverModelOption[];
  coverStyle: ReportCoverModelId;
  setCoverStyle: Dispatch<SetStateAction<ReportCoverModelId>>;
  hasPremiumCoverAccess: boolean;
  templateStyle: ReportTemplateStyle;
  templateOptions: ReportTemplateOption[];
  setTemplateStyle: Dispatch<SetStateAction<ReportTemplateStyle>>;
  onOpenBrandingModal: () => void;
  reportType: ReportType;
  setReportType: (v: ReportType) => void;
  reportTypes: Array<{ value: ReportType; label: string }>;
  deliverableFormat: DeliverableFormatOption["id"];
  setDeliverableFormat: (v: DeliverableFormatOption["id"]) => void;
  deliverableOptions: DeliverableFormatOption[];
  language: "pt" | "en" | "fr";
  setLanguage: (v: "pt" | "en" | "fr") => void;
  officialCountryLang: string;
  reportCurrency: string;
  setReportCurrency: (v: string) => void;
  includeTeacherGuide: boolean;
  setIncludeTeacherGuide: (v: boolean) => void;
}) {
  const { t, locale } = useI18n();

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t("reports.generateModal")}
      description={t("reports.description")}
      size="lg"
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button onClick={onGenerate} loading={generating}>
            {t("reports.generatePdf")}
          </Button>
        </div>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2">
        {generateError && (
          <div className="whitespace-pre-line rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 sm:col-span-2">
            <p className="mb-1 font-semibold text-amber-800">
              {tri(locale, "Pré-requisitos em falta:", "Missing prerequisites:", "Prérequis manquants :")}
            </p>
            {generateError}
          </div>
        )}

        {prereqCheck && !prereqCheck.ready && prereqCheck.pending.length > 0 && (
          <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-900 sm:col-span-2">
            <p className="mb-1 font-semibold text-rose-950">
              {tri(
                locale,
                "Itens pendentes para este formato:",
                "Action required before generating:",
                "Éléments requis avant la génération :",
              )}
            </p>
            <ul className="list-disc space-y-0.5 pl-4">
              {prereqCheck.pending.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        <CoverModelSelector
          locale={locale}
          coverModels={coverModels}
          selectedCoverId={coverStyle}
          hasPremiumAccess={hasPremiumCoverAccess}
          onSelect={(id) => {
            setCoverStyle(id);
            setBranding((prev) => ({ ...prev, cover_style: id }));
          }}
        />

        <ReportTemplateSelector
          locale={locale}
          templateStyle={templateStyle}
          templateOptions={templateOptions}
          onSelect={setTemplateStyle}
        />

        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs sm:col-span-2">
          <span className="text-zinc-600">
            {tri(
              locale,
              "Páginas Intercalares (Parte I–IV) configuradas:",
              "Part I–IV Section Dividers configured:",
              "Pages intercalaires (Parties I–IV) configurées :",
            )}{" "}
            <b className="text-zinc-900">
              {branding.divider_i_preset || "thinker_angola"} /{" "}
              {branding.divider_ii_preset || "africa_skyline"} /{" "}
              {branding.divider_iii_preset || "serra_da_leba"} /{" "}
              {branding.divider_iv_preset || "esg_nature"}
            </b>
          </span>
          <button
            type="button"
            onClick={onOpenBrandingModal}
            className="font-semibold text-teal-700 underline hover:text-teal-900"
          >
            {tri(locale, "Alterar Páginas Intercalares", "Customize Part Dividers", "Modifier les Pages Intercalaires")}
          </button>
        </div>

        <div className="sm:col-span-2">
          <ReportOutlinePreview
            reportType={reportType}
            deliverableFormat={deliverableFormat}
            locale={locale}
            sector={project.sector}
            defaultOpen
          />
        </div>

        <div className="rounded-lg border border-teal-100 bg-teal-50/70 p-3 text-xs text-teal-900 sm:col-span-2">
          <p className="mb-1 font-semibold text-teal-950">
            {tri(locale, "Requisitos para este relatório:", "Requirements for this format:", "Exigences pour ce format :")}
          </p>
          {reportType === "international" && (
            <p className="leading-relaxed">
              {tri(
                locale,
                "Modelo Universal Viabiliza+Africa (VUIFF v1.0 — 22 Capítulos, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requer: Itens de custo (tab Ingestão), Indicadores & Monte Carlo (tab Análise) e Orçamento rastreável com QR Code.",
                "Viabiliza+Africa Universal Investment Feasibility Framework (VUIFF v1.0 — 22 Chapters, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requires: Cost items (Ingestion), Indicators & Monte Carlo (Analysis), and Traceable Budget.",
                "Modèle Universel Viabiliza+Africa (VUIFF v1.0 — 22 Chapitres, Score 0–100, IFC/BM/BAD/ONUDI/ADB). Requis : Postes de coûts (Ingérer), Indicateurs & Monte Carlo (Analyse) et Budget traçable avec QR Code.",
              )}
            </p>
          )}
          {reportType === "academic" && (
            <p className="leading-relaxed">
              {tri(
                locale,
                "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF Didáctico, Word (.docx) com memória de cálculo passo-a-passo e Slides de Aula (.pptx).",
                "Requires: Cost items (Ingestion tab) and Financial indicators calculated (Analysis tab). Generates Didactic PDF, editable Word (.docx) with worked formulas, and 12-slide Lecture Deck (.pptx).",
                "Requis : Postes de coûts (Ingérer) et Indicateurs financiers calculés (Analyse). Génère un PDF Pédagogique, un Word (.docx) avec notes de calcul et des Diapositives de Cours (.pptx).",
              )}
            </p>
          )}
          {reportType === "bfa" && (
            <p className="leading-relaxed">
              {tri(
                locale,
                "Requer: NIF e Nome da empresa, BI do representante legal (Definições do projecto), Moeda em Kwanza (AOA), Indicadores calculados e Orçamento aprovado.",
                "Requires: Company NIF and legal representative ID (Project settings), Currency in AOA, Financial indicators calculated, and an Approved Budget.",
                "Requis : NIF et Raison sociale, pièce d'identité du représentant légal (Paramètres du projet), Devise en Kwanza (AOA), Indicateurs calculés et Budget approuvé.",
              )}
            </p>
          )}
          {reportType === "bda" && (
            <p className="leading-relaxed">
              {tri(
                locale,
                "Requer: Moeda em USD (Plano de Negócios) ou AOA (Financiamento BDA), Montante de investimento, Horizonte (mín. 1 ano), Itens de custo e Indicadores calculados (inclui EVTEF PDF oficial, Word e Formulário Excel BDA).",
                "Requires: Currency in USD (Business Plan) or AOA (BDA Loan), Investment amount, Project horizon (min. 1 year), Cost items, and Calculated financial indicators (includes official EVTEF PDF, Word & BDA Excel Form).",
                "Requis : Devise en USD (Business Plan) ou AOA (Crédit BDA), Montant d'investissement, Horizon (min. 1 an), Postes de coûts et Indicateurs calculés (inclut EVTEF PDF officiel, Word et Formulaire Excel BDA).",
              )}
            </p>
          )}
          {INSTITUTIONAL_META[reportType] ? (
            <div className="space-y-1 leading-relaxed">
              <p>
                <strong>{tri(locale, "Foco Institucional:", "Focus:", "Axe Institutionnel :")}</strong>{" "}
                {tri(
                  locale,
                  INSTITUTIONAL_META[reportType]!.focus_pt,
                  INSTITUTIONAL_META[reportType]!.focus_en,
                  INSTITUTIONAL_META[reportType]!.focus_fr,
                )}
              </p>
              <p>
                <strong>{tri(locale, "Perfil:", "Profile:", "Profil :")}</strong>{" "}
                {tri(locale, "Risco", "Risk", "Risque")}:{" "}
                <b>{tri(locale, INSTITUTIONAL_META[reportType]!.risk, INSTITUTIONAL_META[reportType]!.risk_en, INSTITUTIONAL_META[reportType]!.risk_fr)}</b>{" "}
                · ESG:{" "}
                <b>{tri(locale, INSTITUTIONAL_META[reportType]!.esg, INSTITUTIONAL_META[reportType]!.esg_en, INSTITUTIONAL_META[reportType]!.esg_fr)}</b>{" "}
                · Stakeholder:{" "}
                <b>{tri(locale, INSTITUTIONAL_META[reportType]!.stakeholder, INSTITUTIONAL_META[reportType]!.stakeholder_en, INSTITUTIONAL_META[reportType]!.stakeholder_fr)}</b>{" "}
                · {tri(locale, "Melhor Uso:", "Best for:", "Usage Optimal :")}{" "}
                <b>{tri(locale, INSTITUTIONAL_META[reportType]!.use_pt, INSTITUTIONAL_META[reportType]!.use_en, INSTITUTIONAL_META[reportType]!.use_fr)}</b>
              </p>
              <p className="text-[11px] text-teal-800">
                {tri(
                  locale,
                  "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF especializado, Word (.docx) e Slides (.pptx).",
                  "Requires: Cost items (Ingestion) and Financial indicators (Analysis). Exports PDF, editable Word (.docx) & 12-slide Deck (.pptx).",
                  "Requis : Postes de coûts (Ingérer) et Indicateurs financiers (Analyse). Exporte PDF spécialisé, Word (.docx) et Slides (.pptx).",
                )}
              </p>
            </div>
          ) : null}
          {reportType === "fada" && (
            <p className="leading-relaxed">
              {tri(
                locale,
                "Requer: Identificação da entidade promotora, Moeda em Kwanza (AOA), Montante de investimento, Itens de custo e Indicadores financeiros calculados (11 páginas oficiais).",
                "Requires: Promoter identification, Currency in AOA, Investment budget, Cost items, and Calculated financial indicators (11 official pages).",
                "Requis : Identification du promoteur, Devise en Kwanza (AOA), Budget d'investissement, Postes de coûts et Indicateurs financiers calculés (11 pages officielles).",
              )}
            </p>
          )}
        </div>

        <Select
          label={t("common.format")}
          value={reportType}
          onChange={(e) => {
            setReportType(e.target.value as ReportType);
            setGenerateError(null);
          }}
        >
          {reportTypes.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </Select>
        <Select
          label={tri(locale, "Finalidade Bancável (Manual)", "Bankable Deliverable Format", "Format Livrable Bancable")}
          value={deliverableFormat}
          onChange={(e) => setDeliverableFormat(e.target.value as DeliverableFormatOption["id"])}
        >
          {deliverableOptions.map((item) => {
            const frDeliv = DELIVERABLE_FR_MAP[item.id];
            return (
              <option key={item.id} value={item.id}>
                {tri(locale, item.label_pt, item.label_en, frDeliv?.label ?? item.label_en)} —{" "}
                {tri(
                  locale,
                  item.audience_pt,
                  item.audience_en ?? item.audience_pt,
                  frDeliv?.audience ?? item.audience_en ?? item.audience_pt,
                )}
              </option>
            );
          })}
        </Select>
        <Select
          label={`${t("common.language")} (${tri(
            locale,
            `Língua Oficial do País: ${officialCountryLang.toUpperCase()}`,
            `Official Country Language: ${officialCountryLang.toUpperCase()}`,
            `Langue Officielle du Pays : ${officialCountryLang.toUpperCase()}`,
          )})`}
          value={language}
          onChange={(e) => setLanguage(e.target.value as "pt" | "en" | "fr")}
        >
          <option value="pt">{t("reports.languages.pt")}</option>
          <option value="en">{t("reports.languages.en")}</option>
          <option value="fr">{t("reports.languages.fr")}</option>
        </Select>
        <Select
          label={t("common.currency")}
          value={reportCurrency}
          onChange={(e) => setReportCurrency(e.target.value)}
        >
          <option value="USD">USD</option>
          <option value="EUR">EUR</option>
          <option value="AOA">AOA</option>
          <option value="ZAR">ZAR ({tri(locale, "África do Sul", "South Africa", "Afrique du Sud")})</option>
          <option value="NGN">NGN ({tri(locale, "Nigéria", "Nigeria", "Nigéria")})</option>
          <option value="KES">KES ({tri(locale, "Quénia", "Kenya", "Kenya")})</option>
          <option value="RWF">RWF ({tri(locale, "Ruanda", "Rwanda", "Rwanda")})</option>
          <option value="EGP">EGP ({tri(locale, "Egipto", "Egypt", "Égypte")})</option>
          <option value="XOF">XOF (UEMOA / Sénégal)</option>
          <option value="XAF">XAF (CEMAC)</option>
          <option value="MZN">MZN ({tri(locale, "Moçambique", "Mozambique", "Mozambique")})</option>
          <option value="BWP">BWP (Botswana)</option>
          <option value="NAD">NAD ({tri(locale, "Namíbia", "Namibia", "Namibie")})</option>
          <option value="ZMW">ZMW ({tri(locale, "Zâmbia", "Zambia", "Zambie")})</option>
          <option value="TZS">TZS ({tri(locale, "Tanzânia", "Tanzania", "Tanzanie")})</option>
          <option value="CDF">CDF (RD Congo)</option>
          <option value="GHS">GHS (Ghana)</option>
          <option value="MAD">MAD ({tri(locale, "Marrocos", "Morocco", "Maroc")})</option>
          {project.currency &&
          ![
            "USD", "EUR", "AOA", "ZAR", "NGN", "KES", "RWF", "EGP",
            "XOF", "XAF", "MZN", "BWP", "NAD", "ZMW", "TZS", "CDF", "GHS", "MAD",
          ].includes(project.currency) ? (
            <option value={project.currency}>{project.currency}</option>
          ) : null}
        </Select>
        {reportType === "academic" && (
          <label className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-emerald-200 bg-emerald-50/60 p-3 text-xs text-emerald-950 sm:col-span-2">
            <input
              type="checkbox"
              checked={includeTeacherGuide}
              onChange={(e) => setIncludeTeacherGuide(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-emerald-400 text-emerald-700 focus:ring-emerald-600"
            />
            <span>
              <span className="block font-semibold">
                {tri(
                  locale,
                  "Incluir Gabarito & Guia Pedagógico do Docente (Módulo Docente)",
                  "Include Teacher Solution Key & Pedagogical Notes",
                  "Inclure le Corrigé & Guide Pédagogique Enseignant",
                )}
              </span>
              <span className="mt-0.5 block text-[11px] text-emerald-800">
                {tri(
                  locale,
                  "Desmarque para distribuir a Edição do Estudante (PDF, Word e Slides de Aula) sem revelar as respostas comentadas das 6 questões.",
                  "When unchecked, generates the Student Case Study Edition (PDF, Word & Lecture Slides) without revealing exam solutions.",
                  "Décochez pour générer l'Édition Étudiant (PDF, Word et Diapositives de Cours) sans révéler les corrigés.",
                )}
              </span>
            </span>
          </label>
        )}
      </div>
    </Modal>
  );
}
