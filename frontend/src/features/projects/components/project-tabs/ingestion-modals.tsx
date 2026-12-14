"use client";

import { toast } from "sonner";
import { ExternalLink } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import type {
  AuditTrailEntry,
  Budget,
  ProformaInvoice,
  ScrapingJob,
  ScrapingResult,
  TransparencyDocument,
} from "@/lib/types/ingestion";
import type { Project } from "@/lib/types/project";

export const LEGAL_ASSET_CLASS_OPTIONS = [
  { code: "land", pt: "Terrenos & Solos (0% · Não Deprec.)", en: "Land & Sites (0% · Non-Deprec.)", fr: "Terrains & Sols (0 % · Non amort.)", rate: "0%", life: "—", pgc: "11.1" },
  { code: "buildings_commercial", pt: "Edifícios Comerciais / Escritórios (2% · 50 anos)", en: "Commercial / Office Buildings (2% · 50 yrs)", fr: "Immeubles Commerciaux / Bureaux (2 % · 50 ans)", rate: "2.0%", life: "50", pgc: "11.2.1" },
  { code: "buildings_industrial", pt: "Edifícios Industriais & Armazéns (4% · 25 anos)", en: "Industrial Buildings & Warehouses (4% · 25 yrs)", fr: "Bâtiments Industriels & Entrepôts (4 % · 25 ans)", rate: "4.0%", life: "25", pgc: "11.2.2" },
  { code: "heavy_infrastructure", pt: "Infraestruturas & Obras Civis (5% · 20 anos)", en: "Civil Works & Infrastructure (5% · 20 yrs)", fr: "Infrastructures & Génie Civil (5 % · 20 ans)", rate: "5.0%", life: "20", pgc: "11.2.5" },
  { code: "machinery_industrial", pt: "Máquinas & Equip. Industriais (12,5% · 8 anos)", en: "Industrial Machinery & Plant (12.5% · 8 yrs)", fr: "Machines & Équip. Industriels (12,5 % · 8 ans)", rate: "12.5%", life: "8", pgc: "11.3.1" },
  { code: "equipment_general", pt: "Equipamentos Operacionais & Frio (20% · 5 anos)", en: "Operating Equipment & Cold-Chain (20% · 5 yrs)", fr: "Équipements Opérationnels & Froid (20 % · 5 ans)", rate: "20.0%", life: "5", pgc: "11.3.4" },
  { code: "vehicles_heavy", pt: "Viaturas Pesadas & Tractores (20% · 5 anos)", en: "Heavy Trucks & Tractors (20% · 5 yrs)", fr: "Poids Lourds & Tracteurs (20 % · 5 ans)", rate: "20.0%", life: "5", pgc: "11.4.1" },
  { code: "vehicles_light", pt: "Viaturas Ligeiras de Serviço (25% · 4 anos)", en: "Light Commercial Vehicles (25% · 4 yrs)", fr: "Véhicules Utilitaires Légers (25 % · 4 ans)", rate: "25.0%", life: "4", pgc: "11.4.2" },
  { code: "furniture", pt: "Mobiliário & Equip. Administrativo (10% · 10 anos)", en: "Office Furniture & Fixtures (10% · 10 yrs)", fr: "Mobilier & Équip. Administratif (10 % · 10 ans)", rate: "10.0%", life: "10", pgc: "11.5.1" },
  { code: "it_software", pt: "Informática, POS & Software (33,3% · 3 anos)", en: "IT Hardware, POS & Software (33.3% · 3 yrs)", fr: "Informatique, TPV & Logiciels (33,3 % · 3 ans)", rate: "33.33%", life: "3", pgc: "11.5.3 / 12.2" },
  { code: "intangibles", pt: "Despesas Instalação & Intangíveis (20% · 5 anos)", en: "Pre-Operating & Intangibles (20% · 5 yrs)", fr: "Frais d'Établissement & Incorporels (20 % · 5 ans)", rate: "20.0%", life: "5", pgc: "12.1" },
] as const;

export const COST_CENTER_OPTIONS = [
  { code: "CC-01", pt: "CC-01 · Produção & Operações Directas", en: "CC-01 · Production & Direct Operations", fr: "CC-01 · Production & Opérations Directes" },
  { code: "CC-02", pt: "CC-02 · Logística, Frota & Abastecimento", en: "CC-02 · Logistics, Fleet & Supply Chain", fr: "CC-02 · Logistique, Flotte & Approvisionnement" },
  { code: "CC-03", pt: "CC-03 · Comercial, Vendas & Marketing", en: "CC-03 · Commercial, Sales & Marketing", fr: "CC-03 · Commercial, Ventes & Marketing" },
  { code: "CC-04", pt: "CC-04 · Administração, Finanças & Estrutura Geral", en: "CC-04 · Administration, Finance & General Overhead", fr: "CC-04 · Administration, Finance & Frais Généraux" },
  { code: "CC-05", pt: "CC-05 · Manutenção, Engenharia, Qualidade & HSE", en: "CC-05 · Maintenance, Engineering, QA & HSE", fr: "CC-05 · Maintenance, Ingénierie, Qualité & HSE" },
  { code: "CC-06", pt: "CC-06 · Infraestrutura, Obras Civis & Expansão", en: "CC-06 · Infrastructure, Civil Works & Expansion", fr: "CC-06 · Infrastructure, Génie Civil & Expansion" },
  { code: "CC-07", pt: "CC-07 · Tecnologia, Cloud, Segurança & Telecom", en: "CC-07 · Technology, Cloud, Cybersecurity & Telecom", fr: "CC-07 · Technologie, Cloud, Cybersécurité & Télécoms" },
  { code: "CC-08", pt: "CC-08 · Regulatório, Licenciamento, Auditoria & Compliance", en: "CC-08 · Regulatory, Licensing, Audit & Compliance", fr: "CC-08 · Réglementaire, Licences, Audit & Conformité" },
] as const;

async function copyVerifyLink(url: string, locale: AppLocale) {
  try {
    await navigator.clipboard.writeText(url);
    toast.success(
      tri(
        locale,
        "Link copiado — cole no Chrome do telemóvel",
        "Link copied — paste in Chrome on your phone",
        "Lien copié — collez-le dans Chrome sur votre téléphone",
      ),
    );
  } catch {
    toast.error(
      tri(
        locale,
        "Não foi possível copiar. Seleccione o link manualmente.",
        "Could not copy. Select the link manually.",
        "Impossible de copier. Sélectionnez le lien manuellement.",
      ),
    );
  }
}

function downloadQrPng(base64: string, filename: string, locale: AppLocale) {
  const a = document.createElement("a");
  a.href = `data:image/png;base64,${base64}`;
  a.download = filename;
  a.click();
  toast.success(
    tri(
      locale,
      "Imagem QR guardada — abra no telemóvel e use o Google Lens",
      "QR image saved — open on your phone and use Google Lens",
      "Image QR enregistrée — ouvrez sur votre téléphone avec Google Lens",
    ),
  );
}

function QrScanTips({ url, locale }: { url: string | null; locale: AppLocale }) {
  if (!url) return null;
  const isLan = /192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\./.test(url);
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-950">
      <p className="font-semibold">
        {tri(locale, "Dicas para Android", "Android tips", "Conseils pour Android")}
      </p>
      <ul className="mt-2 list-disc space-y-1 pl-4">
        <li>
          {tri(locale, "Telemóvel e PC na ", "Phone and PC on the ", "Téléphone et PC sur le ")}
          <strong>{tri(locale, "mesma Wi-Fi", "same Wi-Fi", "même Wi-Fi")}</strong>{" "}
          {tri(locale, "(sem VPN).", "(no VPN).", "(sans VPN).")}
        </li>
        <li>
          {tri(
            locale,
            "Se a câmara não detectar: use ",
            "If the camera does not detect: use ",
            "Si la caméra ne détecte pas : utilisez ",
          )}
          <strong>{tri(locale, "Copiar link", "Copy link", "Copier le lien")}</strong>{" "}
          {tri(locale, "e abra no Chrome.", "and open in Chrome.", "et ouvrez dans Chrome.")}
        </li>
        <li>
          {tri(
            locale,
            "Ou descarregue o PNG e abra com ",
            "Or download the PNG and open with ",
            "Ou téléchargez le PNG et ouvrez-le avec ",
          )}
          <strong>Google Lens</strong>.
        </li>
        {isLan ? (
          <li>
            {tri(
              locale,
              "O link usa IP local — confirme no telemóvel: ",
              "Link uses local IP — confirm on phone: ",
              "Le lien utilise une IP locale — vérifiez sur votre téléphone : ",
            )}
            <span className="font-mono">{url.split("/verify")[0]}</span>
          </li>
        ) : null}
      </ul>
    </div>
  );
}

interface IngestionSecondaryModalsProps {
  project: Project;
  locale: AppLocale;
  intlLocale: string;
  canEdit: boolean;
  t: (key: string, vars?: Record<string, string | number>) => string;
  fmtMoney: (amount: string | number | undefined, currency?: string) => string;
  qrBudget: Budget | null;
  onCloseQrBudget: () => void;
  qrProforma: ProformaInvoice | null;
  onCloseQrProforma: () => void;
  jobModal: { job: ScrapingJob; results: ScrapingResult[] } | null;
  onCloseJobModal: () => void;
  selectingId: string | null;
  onSelectResult: (result: ScrapingResult) => void;
  auditModal: boolean;
  onCloseAuditModal: () => void;
  auditEntries: AuditTrailEntry[];
  transparency: TransparencyDocument | null;
  onCloseTransparency: () => void;
  legalTableModal: boolean;
  onCloseLegalTable: () => void;
}

export function IngestionSecondaryModals({
  project,
  locale,
  intlLocale,
  canEdit,
  t,
  fmtMoney,
  qrBudget,
  onCloseQrBudget,
  qrProforma,
  onCloseQrProforma,
  jobModal,
  onCloseJobModal,
  selectingId,
  onSelectResult,
  auditModal,
  onCloseAuditModal,
  auditEntries,
  transparency,
  onCloseTransparency,
  legalTableModal,
  onCloseLegalTable,
}: IngestionSecondaryModalsProps) {
  const cCode = (project.country || "AO").toUpperCase();
  const isAcceleratedCountry = cCode === "ZA" || cCode === "NA" || cCode === "MZ";

  return (
    <>
      <Modal
        open={qrBudget !== null}
        onClose={onCloseQrBudget}
        title={tri(locale, "Orçamento rastreável", "Traceable budget", "Budget traçable")}
      >
        {qrBudget ? (
          <div className="space-y-4 text-sm">
            <p>
              <span className="font-medium">{qrBudget.budget_number}</span> ·{" "}
              {fmtMoney(qrBudget.total_amount, qrBudget.currency || project.currency)}
            </p>
            {qrBudget.qr_code_image ? (
              <div className="rounded-xl border bg-white p-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`data:image/png;base64,${qrBudget.qr_code_image}`}
                  alt={tri(locale, "QR Code de verificação", "Verification QR Code", "Code QR de vérification")}
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrBudget.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="secondary" onClick={() => void copyVerifyLink(qrBudget.qr_code_data!, locale)}>
                  {tri(locale, "Copiar link", "Copy link", "Copier le lien")}
                </Button>
                {qrBudget.qr_code_image ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => downloadQrPng(qrBudget.qr_code_image!, `orcamento-${qrBudget.budget_number || "qr"}.png`, locale)}
                  >
                    {t("common.download")} QR (PNG)
                  </Button>
                ) : null}
              </div>
            ) : null}
            {qrBudget.qr_code_data ? (
              <a href={qrBudget.qr_code_data} target="_blank" rel="noopener noreferrer" className="block break-all text-emerald-700 underline">
                {qrBudget.qr_code_data}
              </a>
            ) : null}
            <QrScanTips url={qrBudget.qr_code_data} locale={locale} />
            {qrBudget.verification_hash ? (
              <p className="font-mono text-xs text-zinc-500 break-all">Hash: {qrBudget.verification_hash}</p>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <Modal open={qrProforma !== null} onClose={onCloseQrProforma} title={t("ingestion.proformas")}>
        {qrProforma ? (
          <div className="space-y-4 text-sm">
            <p>
              <span className="font-medium">{qrProforma.invoice_number}</span> · {qrProforma.client_name} ·{" "}
              {fmtMoney(qrProforma.total_amount, qrProforma.currency || project.currency)}
            </p>
            {qrProforma.qr_code_image ? (
              <div className="rounded-xl border bg-white p-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`data:image/png;base64,${qrProforma.qr_code_image}`}
                  alt={tri(locale, "QR Code da fatura proforma", "Proforma invoice QR Code", "Code QR de la facture proforma")}
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrProforma.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="secondary" onClick={() => void copyVerifyLink(qrProforma.qr_code_data!, locale)}>
                  {tri(locale, "Copiar link", "Copy link", "Copier le lien")}
                </Button>
                {qrProforma.qr_code_image ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => downloadQrPng(qrProforma.qr_code_image!, `proforma-${qrProforma.invoice_number}.png`, locale)}
                  >
                    {t("common.download")} QR (PNG)
                  </Button>
                ) : null}
              </div>
            ) : null}
            {qrProforma.qr_code_data ? (
              <a href={qrProforma.qr_code_data} target="_blank" rel="noopener noreferrer" className="block break-all text-emerald-700 underline">
                {qrProforma.qr_code_data}
              </a>
            ) : null}
            <QrScanTips url={qrProforma.qr_code_data} locale={locale} />
            {qrProforma.verification_hash ? (
              <p className="font-mono text-xs text-zinc-500 break-all">Hash: {qrProforma.verification_hash}</p>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <Modal
        open={jobModal !== null}
        onClose={onCloseJobModal}
        title={tri(locale, "Resultados do scraping", "Scraping results", "Résultats de collecte")}
      >
        {jobModal ? (
          <div className="space-y-4 text-sm">
            <div>
              <p><span className="font-medium">{tri(locale, "Pesquisa:", "Search:", "Recherche :")}</span> {jobModal.job.search_query}</p>
              <p><span className="font-medium">{t("common.status")}:</span> {jobModal.job.status}</p>
              <p><span className="font-medium">{tri(locale, "Resultados:", "Results:", "Résultats :")}</span> {jobModal.results.length}</p>
            </div>
            {jobModal.results.length === 0 ? (
              <p className="text-zinc-500">
                {tri(
                  locale,
                  "Nenhum produto encontrado. Tente outro termo ou outra fonte.",
                  "No products found. Try another term or source.",
                  "Aucun produit trouvé. Essayez un autre terme ou une autre source.",
                )}
              </p>
            ) : (
              <ul className="max-h-80 space-y-2 overflow-y-auto">
                {jobModal.results.map((result) => (
                  <li key={result.id} className="rounded-lg border p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="font-medium">{result.product_name}</p>
                        <p className="text-zinc-500">{result.supplier_name} · {result.source}</p>
                        <p className="mt-1 font-semibold text-emerald-700">{fmtMoney(result.price, result.currency || project.currency)}</p>
                        {result.product_url ? (
                          <a href={result.product_url} target="_blank" rel="noreferrer" className="mt-1 inline-flex items-center gap-1 text-xs text-emerald-700 hover:underline">
                            {tri(locale, "Ver no site", "View on site", "Voir sur le site")} <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : null}
                      </div>
                      {canEdit ? (
                        <Button size="sm" disabled={result.is_selected} loading={selectingId === result.id} onClick={() => onSelectResult(result)}>
                          {result.is_selected
                            ? tri(locale, "Seleccionado", "Selected", "Sélectionné")
                            : tri(locale, "Usar", "Use", "Utiliser")}
                        </Button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
      </Modal>

      <Modal open={auditModal} onClose={onCloseAuditModal} title={tri(locale, "Trilha de Auditoria", "Audit trail", "Piste d'audit")}>
        {auditEntries.length === 0 ? (
          <p className="text-sm text-zinc-500">
            {tri(locale, "Nenhum registo encontrado.", "No records found.", "Aucun enregistrement trouvé.")}
          </p>
        ) : (
          <ul className="max-h-80 space-y-2 overflow-y-auto text-sm">
            {auditEntries.map((entry) => (
              <li key={entry.id} className="rounded-lg border p-3">
                <p className="font-medium">{entry.action}</p>
                <p className="text-zinc-500">{entry.entity_type} · {new Date(entry.created_at).toLocaleString(intlLocale)}</p>
              </li>
            ))}
          </ul>
        )}
      </Modal>

      <Modal
        open={transparency !== null}
        onClose={onCloseTransparency}
        title={tri(locale, "Documento de transparência de preços", "Price transparency document", "Document de transparence des prix")}
      >
        {transparency ? (
          <div className="space-y-4 text-sm">
            <p className="text-xs text-zinc-600">{transparency.methodology}</p>
            <p className="text-xs">
              {tri(locale, "Fontes consultadas", "Sources consulted", "Sources consultées")}: {transparency.sources_consulted.join(", ")}
            </p>
            <div className="max-h-72 overflow-auto">
              <table className="min-w-full text-xs">
                <thead className="bg-zinc-50 text-left">
                  <tr>
                    <th className="p-2">{tri(locale, "Item", "Item", "Article")}</th>
                    <th className="p-2">{tri(locale, "Preço", "Price", "Prix")}</th>
                    <th className="p-2">{tri(locale, "Fonte", "Source", "Source")}</th>
                  </tr>
                </thead>
                <tbody>
                  {transparency.lines.map((line, index) => (
                    <tr key={line.item_id ?? `${line.item_type}-${line.description}-${index}`} className="border-t">
                      <td className="p-2">
                        <p className="font-medium">{line.description}</p>
                        <p className="text-zinc-500">{line.item_type.toUpperCase()} · {line.quantity} {line.unit}</p>
                      </td>
                      <td className="p-2 whitespace-nowrap">{fmtMoney(line.unit_price, line.currency)}</td>
                      <td className="p-2">
                        <p>{line.source}</p>
                        {line.source_url ? (
                          <a href={line.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-emerald-700 hover:underline">
                            {tri(locale, "Abrir", "Open", "Ouvrir")} <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="rounded-lg bg-emerald-50 p-3 text-emerald-900">
              <p>CAPEX: {fmtMoney(transparency.totals.capex, transparency.currency)}</p>
              <p>OPEX: {fmtMoney(transparency.totals.opex, transparency.currency)}</p>
              <p className="font-semibold">Total: {fmtMoney(transparency.totals.grand_total, transparency.currency)}</p>
            </div>
            <ol className="list-decimal space-y-1 pl-4 text-xs text-zinc-600">
              {transparency.next_steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </div>
        ) : null}
      </Modal>

      <Modal
        open={legalTableModal}
        onClose={onCloseLegalTable}
        title={
          cCode === "AO"
            ? tri(
                locale,
                "Tabela Legal Oficial de Reintegrações e Amortizações (DP 207/15 Angola)",
                "Statutory Depreciation & Amortization Schedule (DP 207/15 Angola)",
                "Barème Légal des Amortissements (Décret Prés. 207/15 Angola)",
              )
            : tri(
                locale,
                `Tabela Legal de Reintegrações e Amortizações (${cCode} / IAS 16)`,
                `Statutory Depreciation & Amortization Schedule (${cCode} / IAS 16)`,
                `Barème Légal des Amortissements (${cCode} / IAS 16)`,
              )
        }
        description={
          cCode === "AO"
            ? tri(
                locale,
                "Taxas anuais oficiais do Decreto Presidencial n.º 207/15 por classe de imobilizado, conta PGC e vida útil fiscal.",
                "Presidential Decree No. 207/15 tax rates per fixed-asset class, PGC account codes, and useful life years.",
                "Taux fiscaux annuels du Décret Présidentiel n° 207/15 par classe d'immobilisation, compte PGC et durée de vie.",
              )
            : isAcceleratedCountry
              ? tri(
                  locale,
                  `Regime fiscal nacional com depreciação acelerada (${cCode === "ZA" ? "SARS Sec. 12B/12C" : cCode === "NA" ? "NamRA Sec. 17" : "Dec. 72/2013"}) e referência base IAS 16.`,
                  `National accelerated allowances (${cCode === "ZA" ? "SARS Sec. 12B/12C" : cCode === "NA" ? "NamRA Sec. 17" : "Decree 72/2013"}) and IAS 16 base reference rates.`,
                  `Régime fiscal national avec amortissement accéléré (${cCode === "ZA" ? "SARS Sec. 12B/12C" : cCode === "NA" ? "NamRA Sec. 17" : "Décret 72/2013"}) et référence IAS 16.`,
                )
              : tri(
                  locale,
                  `Taxas anuais de referência fiscal alinhadas à norma IAS 16 e regime nacional (${cCode}).`,
                  `Statutory straight-line rates & IAS 16 benchmarks aligned with ${cCode} national tax law.`,
                  `Taux linéaires légaux et références IAS 16 alignés sur le droit fiscal national (${cCode}).`,
                )
        }
      >
        <div className="max-h-[60vh] overflow-auto">
          <table className="w-full text-xs">
            <thead className="bg-zinc-50 text-left text-[11px] uppercase text-zinc-500">
              <tr>
                <th className="p-2">{cCode === "AO" ? tri(locale, "Conta", "PGC", "Compte") : "IAS 16"}</th>
                <th className="p-2">{tri(locale, "Classe de Activo", "Asset Class", "Classe d'Actif")}</th>
                <th className="p-2 text-right">{tri(locale, "Taxa/Ano", "Rate/Yr", "Taux/An")}</th>
                <th className="p-2 text-right">{tri(locale, "Vida Útil", "Life (Yrs)", "Durée (Ans)")}</th>
              </tr>
            </thead>
            <tbody>
              {LEGAL_ASSET_CLASS_OPTIONS.map((row) => (
                <tr key={row.code} className="border-t border-zinc-100">
                  <td className="p-2 font-mono text-zinc-500">{row.pgc}</td>
                  <td className="p-2 font-medium text-zinc-800">{tri(locale, row.pt, row.en, row.fr)}</td>
                  <td className="p-2 text-right font-semibold tabular-nums text-teal-800">{row.rate}</td>
                  <td className="p-2 text-right tabular-nums text-zinc-600">{row.life}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </>
  );
}
