"use client";

import type { Dispatch, SetStateAction } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ReportBrandingPayload, SignatoryCategory } from "@/lib/api/reports-api";
import type { Project } from "@/lib/types/project";
import type {
  ReportCoverModelId,
  ReportCoverModelOption,
  ReportDividerPresetOption,
} from "@/lib/types/reports";

import { CoverModelSelector, DividerPresetsSelector } from "./report-cover-studio";
import { suggestSignatoryOrder } from "./report-institutional-meta";

export function ReportBrandingModal({
  open,
  onClose,
  onSave,
  saving,
  project,
  branding,
  setBranding,
  coverModels,
  coverStyle,
  setCoverStyle,
  dividerPresets,
  hasPremiumCoverAccess,
  onBrandingImagePick,
}: {
  open: boolean;
  onClose: () => void;
  onSave: () => void;
  saving: boolean;
  project: Project;
  branding: ReportBrandingPayload;
  setBranding: Dispatch<SetStateAction<ReportBrandingPayload>>;
  coverModels: ReportCoverModelOption[];
  coverStyle: ReportCoverModelId;
  setCoverStyle: Dispatch<SetStateAction<ReportCoverModelId>>;
  dividerPresets: ReportDividerPresetOption[];
  hasPremiumCoverAccess: boolean;
  onBrandingImagePick: (
    field: keyof ReportBrandingPayload,
    file: File | null,
    maxW: number,
    isLogo: boolean,
  ) => void;
}) {
  const { t, locale } = useI18n();

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={tri(
        locale,
        "Identidade da Capa, Consultoria & Imagens",
        "Report Cover, Consultancy & Chapter Art",
        "Identité de Couverture, Cabinet & Illustrations",
      )}
      description={tri(
        locale,
        "Personalize a licença da consultoria no rodapé, o logótipo prioritário (Promotora > Consultoria) e imagens de capa/capítulos.",
        "Customize consultancy license footer, promoter/consultancy logo priority and cover/chapter illustrations.",
        "Personnalisez la licence du cabinet en pied de page, le logo prioritaire (Promoteur > Cabinet) et les visuels de couverture/chapitres.",
      )}
      size="lg"
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button onClick={onSave} loading={saving}>
            {tri(locale, "Guardar Identidade", "Save Branding", "Enregistrer l'Identité")}
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        <CoverModelSelector
          locale={locale}
          coverModels={coverModels}
          selectedCoverId={branding.cover_style ?? coverStyle}
          hasPremiumAccess={hasPremiumCoverAccess}
          onSelect={(id) => {
            setCoverStyle(id);
            setBranding((prev) => ({ ...prev, cover_style: id }));
          }}
        />

        <DividerPresetsSelector
          locale={locale}
          presets={dividerPresets}
          hasPremiumAccess={hasPremiumCoverAccess}
          values={{
            divider_i_preset: branding.divider_i_preset,
            divider_ii_preset: branding.divider_ii_preset,
            divider_iii_preset: branding.divider_iii_preset,
            divider_iv_preset: branding.divider_iv_preset,
          }}
          onChange={(field, presetId) =>
            setBranding((prev) => ({ ...prev, [field]: presetId }))
          }
        />

        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label={tri(locale, "Nome da Consultoria", "Consultancy Firm Name", "Nom du Cabinet de Conseil")}
            value={branding.consultancy_name ?? ""}
            onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_name: e.target.value }))}
            placeholder={tri(locale, "Ex.: Horizonte Consultores, Lda", "e.g. Horizon Advisory Ltd.", "Ex. : Horizon Conseil SARL")}
          />
          <Input
            label={tri(locale, "Licença da Consultoria", "Consultancy License Number", "Numéro d'Agrément du Cabinet")}
            value={branding.consultancy_license ?? ""}
            onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_license: e.target.value }))}
            placeholder="Ex.: Lic. N.º 042/MINFIN/2026"
          />
          <Input
            label={tri(locale, "Telefone (Consultoria / Promotora)", "Contact Phone (Consultancy / Promoter)", "Téléphone (Cabinet / Promoteur)")}
            value={branding.consultancy_phone ?? ""}
            onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_phone: e.target.value }))}
            placeholder="+244 923 000 000"
          />
          <Input
            label={tri(locale, "E-mail (Consultoria / Promotora)", "Contact Email (Consultancy / Promoter)", "E-mail (Cabinet / Promoteur)")}
            value={branding.consultancy_email ?? ""}
            onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_email: e.target.value }))}
            placeholder="contacto@consultoria.co.ao"
          />
        </div>

        <div className="space-y-3 rounded-xl border border-teal-200 bg-teal-50/50 p-3.5">
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wide text-teal-900">
              {tri(
                locale,
                "Responsável Técnico & Cédula Profissional (Contracapa, DRE e Balanço)",
                "Technical Signatory & Professional License (Back Cover, P&L & Balance Sheet)",
                "Responsable Technique & Licence Professionnelle (4e de couverture, Compte de Résultat & Bilan)",
              )}
            </h4>
            <p className="mt-1 text-[11px] leading-relaxed text-teal-800">
              {tri(
                locale,
                "Economistas (OEA), Analistas Financeiros e Gestores Certificados assinam legalmente Estudos de Viabilidade e Demonstrações Previsionais. Contas históricas de empresas em operação são subscritas por Contabilista/Auditor (ex.: OCPCA).",
                "Certified Economists, Financial Analysts, and Managers legally subscribe Feasibility Studies and Projected Statements. Historical statutory accounts remain under a registered Accountant/Auditor.",
                "Les Économistes, Analystes et Gestionnaires certifiés signent les Études de Faisabilité et États Prévisionnels. Les comptes historiques restent sous la responsabilité d'un Comptable/Expert-Comptable inscrit.",
              )}
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={tri(locale, "Nome do Profissional Assinante", "Technical Signatory Full Name", "Nom du Signataire Technique")}
              value={branding.signatory_name ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, signatory_name: e.target.value }))}
              placeholder={tri(locale, "Ex.: Dr. Luís Batalha", "e.g. Dr. Thabo Mokoena", "Ex. : Dr. Amadou Diallo")}
            />
            <Select
              label={tri(locale, "Categoria Profissional", "Professional Category", "Catégorie Professionnelle")}
              value={branding.signatory_category ?? "economist"}
              onChange={(e) => {
                const nextCat = e.target.value as SignatoryCategory;
                setBranding((prev) => ({
                  ...prev,
                  signatory_category: nextCat,
                  signatory_order: suggestSignatoryOrder(project.country, nextCat),
                }));
              }}
            >
              <option value="economist">{tri(locale, "Economista Certificado", "Certified Economist", "Économiste Certifié")}</option>
              <option value="accountant">{tri(locale, "Contabilista Certificado", "Certified Accountant", "Comptable Certifié")}</option>
              <option value="chartered_accountant">{tri(locale, "Perito Contabilista / Revisor de Contas", "Chartered Accountant / Auditor", "Expert-Comptable / Commissaire aux Comptes")}</option>
              <option value="financial_analyst">{tri(locale, "Analista Financeiro Certificado", "Certified Financial Analyst", "Analyste Financier Certifié")}</option>
              <option value="manager">{tri(locale, "Gestor de Projectos Certificado", "Certified Project Manager", "Gestionnaire de Projet Certifié")}</option>
              <option value="engineer">{tri(locale, "Engenheiro Especialista Certificado (OEAng)", "Certified Specialist Engineer", "Ingénieur Spécialiste Certifié")}</option>
              <option value="other">{tri(locale, "Outro Especialista Técnico", "Other Technical Specialist", "Autre Spécialiste Technique")}</option>
            </Select>
            <Input
              label={tri(locale, "Ordem / Entidade Registo", "Professional Order / Body", "Ordre / Organisme Régulateur")}
              value={branding.signatory_order ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, signatory_order: e.target.value }))}
              placeholder="Ex.: OEA / OCPCA / SAICA / ONECCA"
            />
            <Input
              label={tri(locale, "N.º da Cédula Profissional", "Professional License / Cédula No.", "Numéro de Licence / Carte Pro.")}
              value={branding.signatory_license ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, signatory_license: e.target.value }))}
              placeholder="Ex.: Cédula N.º 1482/OEA-AO"
            />
          </div>

          {(project.project_mode === "expansion" ||
            Boolean(branding.historical_accountant_name) ||
            Boolean(branding.historical_accountant_license)) && (
            <div className="mt-2 rounded-lg border border-teal-200/80 bg-white/80 p-3">
              <p className="mb-2 text-[11px] font-semibold text-zinc-700">
                {tri(
                  locale,
                  "Contabilista / Perito de Contas Históricas (Expansão / IPO — Opcional)",
                  "Historical Accounts Accountant / Auditor (Expansion / IPO — Optional)",
                  "Comptable / Auditeur des Comptes Historiques (Extension / IPO — Optionnel)",
                )}
              </p>
              <div className="grid gap-2.5 sm:grid-cols-3">
                <Input
                  label={tri(locale, "Nome do Contabilista", "Accountant Name", "Nom du Comptable")}
                  value={branding.historical_accountant_name ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_name: e.target.value }))}
                  placeholder={tri(locale, "Ex.: Ana Paula Costa", "e.g. Jane Doe", "Ex. : Fatou Ndiaye")}
                />
                <Input
                  label={tri(locale, "Ordem Contabilística", "Accounting Body", "Ordre Comptable")}
                  value={branding.historical_accountant_order ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_order: e.target.value }))}
                  placeholder="OCPCA / SAICA / ONECCA"
                />
                <Input
                  label={tri(locale, "Cédula Contabilista", "Accountant License", "Licence Comptable")}
                  value={branding.historical_accountant_license ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_license: e.target.value }))}
                  placeholder="Ex.: OCPCA-0891"
                />
              </div>
            </div>
          )}

          <div className="mt-2 rounded-lg border border-amber-200/80 bg-amber-50/40 p-3">
            <p className="mb-2 text-[11px] font-semibold text-amber-950">
              {tri(
                locale,
                "Co-Assinatura Técnica de Engenharia (OEAng — Selo Estudo Técnico-Económico Certificado)",
                "Engineering Technical Co-Signatory (Engineering Order — Certified Study Seal)",
                "Co-Signature Technique d'Ingénierie (Ordre des Ingénieurs — Label Étude Certifiée)",
              )}
            </p>
            <div className="grid gap-2.5 sm:grid-cols-2">
              <Input
                label={tri(locale, "Engenheiro Especialista", "Lead Engineer Name", "Nom de l'Ingénieur")}
                value={branding.engineering_reviewer_name ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_name: e.target.value }))}
                placeholder={tri(locale, "Ex.: Eng.º Mateus Quiosa", "e.g. Eng. David Banda", "Ex. : Ing. Moussa Diop")}
              />
              <Input
                label={tri(locale, "Especialidade (Construção / Energia / Agro / Indústria)", "Engineering Specialty", "Spécialité d'Ingénierie")}
                value={branding.engineering_specialty ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, engineering_specialty: e.target.value }))}
                placeholder={tri(locale, "Ex.: Engenharia Industrial / Energia", "e.g. Industrial / Energy Engineering", "Ex. : Génie Industriel")}
              />
              <Input
                label={tri(locale, "Ordem de Engenharia", "Engineering Order / Council", "Ordre des Ingénieurs")}
                value={branding.engineering_reviewer_order ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_order: e.target.value }))}
                placeholder="Ex.: OEAng — Ordem dos Engenheiros de Angola"
              />
              <Input
                label={tri(locale, "Cédula / Carteira Engenheiro", "Engineer License No.", "Licence Ingénieur N°")}
                value={branding.engineering_reviewer_license ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_license: e.target.value }))}
                placeholder="Ex.: OEAng-3104/M"
              />
            </div>
            <label className="mt-2.5 inline-flex items-center gap-2 text-xs font-medium text-amber-950">
              <input
                type="checkbox"
                checked={Boolean(branding.certified_joint_seal)}
                onChange={(e) => setBranding((prev) => ({ ...prev, certified_joint_seal: e.target.checked }))}
                className="rounded border-amber-400"
              />
              {tri(
                locale,
                "Emitir Selo Conjunto: «Estudo Técnico-Económico Certificado» (requer Cédula/Ordem de Engenharia acima ou no assinante principal)",
                "Issue Joint Seal: «Certified Technical-Economic Study» (requires Engineering License/Order)",
                "Émettre le Label Conjoint : «Étude Technico-Économique Certifiée» (requiert Licence d'Ingénieur)",
              )}
            </label>
          </div>
        </div>

        <div className="grid gap-3 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3 sm:grid-cols-3">
          {(
            [
              ["promoter_logo", tri(locale, "1. Logótipo Promotora", "1. Promoter Logo", "1. Logo Promoteur"), 420, true],
              ["consultancy_logo", tri(locale, "2. Logótipo Consultoria", "2. Consultancy Logo (Fallback)", "2. Logo Cabinet (Secours)"), 420, true],
              ["cover_image", tri(locale, "Imagem HD de Capa (Opcional)", "HD Cover Image (Optional)", "Image HD de Couverture (Optionnel)"), 1100, false],
            ] as Array<[keyof ReportBrandingPayload, string, number, boolean]>
          ).map(([field, lbl, maxW, isLogo]) => (
            <div key={field} className="space-y-1.5">
              <label className="block text-xs font-semibold text-zinc-700">{lbl}</label>
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => onBrandingImagePick(field, e.target.files?.[0] ?? null, maxW, isLogo)}
                className="block w-full text-[11px] text-zinc-600 file:mr-2 file:rounded-md file:border-0 file:bg-teal-50 file:px-2.5 file:py-1 file:text-xs file:font-medium file:text-teal-800 hover:file:bg-teal-100"
              />
              {branding[field] ? (
                <div className="flex items-center justify-between gap-2 rounded border border-zinc-200 bg-white px-2 py-1 text-[11px] text-emerald-700">
                  <span>{tri(locale, "Carregada", "Image loaded", "Image chargée")}</span>
                  <button
                    type="button"
                    onClick={() => setBranding((prev) => ({ ...prev, [field]: null }))}
                    className="text-red-600 hover:underline"
                  >
                    {tri(locale, "Limpar", "Clear", "Effacer")}
                  </button>
                </div>
              ) : (
                <p className="text-[10px] text-zinc-500">
                  {field === "cover_image"
                    ? tri(
                        locale,
                        "Automática pelo Sector/Cidade",
                        "Auto-uses Sector/City HD photo",
                        "Photo HD automatique Secteur/Ville",
                      )
                    : tri(locale, "Opcional (PNG/JPG)", "Optional PNG/JPG", "Optionnel (PNG/JPG)")}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>
    </Modal>
  );
}
