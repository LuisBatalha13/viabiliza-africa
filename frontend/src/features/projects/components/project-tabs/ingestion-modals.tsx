"use client";

import { toast } from "sonner";
import { ExternalLink } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import type { AppLocale } from "@/i18n";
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
  { code: "land", pt: "Terrenos & Solos (0% · Não Deprec.)", en: "Land & Sites (0% · Non-Deprec.)", rate: "0%", life: "—", pgc: "11.1" },
  { code: "buildings_commercial", pt: "Edifícios Comerciais / Escritórios (2% · 50 anos)", en: "Commercial / Office Buildings (2% · 50 yrs)", rate: "2.0%", life: "50", pgc: "11.2.1" },
  { code: "buildings_industrial", pt: "Edifícios Industriais & Armazéns (4% · 25 anos)", en: "Industrial Buildings & Warehouses (4% · 25 yrs)", rate: "4.0%", life: "25", pgc: "11.2.2" },
  { code: "heavy_infrastructure", pt: "Infraestruturas & Obras Civis (5% · 20 anos)", en: "Civil Works & Infrastructure (5% · 20 yrs)", rate: "5.0%", life: "20", pgc: "11.2.5" },
  { code: "machinery_industrial", pt: "Máquinas & Equip. Industriais (12,5% · 8 anos)", en: "Industrial Machinery & Plant (12.5% · 8 yrs)", rate: "12.5%", life: "8", pgc: "11.3.1" },
  { code: "equipment_general", pt: "Equipamentos Operacionais & Frio (20% · 5 anos)", en: "Operating Equipment & Cold-Chain (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "11.3.4" },
  { code: "vehicles_heavy", pt: "Viaturas Pesadas & Tractores (20% · 5 anos)", en: "Heavy Trucks & Tractors (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "11.4.1" },
  { code: "vehicles_light", pt: "Viaturas Ligeiras de Serviço (25% · 4 anos)", en: "Light Commercial Vehicles (25% · 4 yrs)", rate: "25.0%", life: "4", pgc: "11.4.2" },
  { code: "furniture", pt: "Mobiliário & Equip. Administrativo (10% · 10 anos)", en: "Office Furniture & Fixtures (10% · 10 yrs)", rate: "10.0%", life: "10", pgc: "11.5.1" },
  { code: "it_software", pt: "Informática, POS & Software (33,3% · 3 anos)", en: "IT Hardware, POS & Software (33.3% · 3 yrs)", rate: "33.33%", life: "3", pgc: "11.5.3 / 12.2" },
  { code: "intangibles", pt: "Despesas Instalação & Intangíveis (20% · 5 anos)", en: "Pre-Operating & Intangibles (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "12.1" },
] as const;

export const COST_CENTER_OPTIONS = [
  { code: "CC-01", pt: "CC-01 · Produção & Operações Directas", en: "CC-01 · Production & Direct Operations" },
  { code: "CC-02", pt: "CC-02 · Logística, Frota & Abastecimento", en: "CC-02 · Logistics, Fleet & Supply Chain" },
  { code: "CC-03", pt: "CC-03 · Comercial, Vendas & Marketing", en: "CC-03 · Commercial, Sales & Marketing" },
  { code: "CC-04", pt: "CC-04 · Administração, Finanças & Estrutura Geral", en: "CC-04 · Administration, Finance & General Overhead" },
  { code: "CC-05", pt: "CC-05 · Manutenção, Engenharia, Qualidade & HSE", en: "CC-05 · Maintenance, Engineering, QA & HSE" },
  { code: "CC-06", pt: "CC-06 · Infraestrutura, Obras Civis & Expansão", en: "CC-06 · Infrastructure, Civil Works & Expansion" },
  { code: "CC-07", pt: "CC-07 · Tecnologia, Cloud, Segurança & Telecom", en: "CC-07 · Technology, Cloud, Cybersecurity & Telecom" },
  { code: "CC-08", pt: "CC-08 · Regulatório, Licenciamento, Auditoria & Compliance", en: "CC-08 · Regulatory, Licensing, Audit & Compliance" },
] as const;

async function copyVerifyLink(url: string, locale: AppLocale) {
  try {
    await navigator.clipboard.writeText(url);
    toast.success(
      locale === "en"
        ? "Link copied — paste in Chrome on your phone"
        : "Link copiado — cole no Chrome do telemóvel",
    );
  } catch {
    toast.error(
      locale === "en"
        ? "Could not copy. Select the link manually."
        : "Não foi possível copiar. Seleccione o link manualmente.",
    );
  }
}

function downloadQrPng(base64: string, filename: string, locale: AppLocale) {
  const a = document.createElement("a");
  a.href = `data:image/png;base64,${base64}`;
  a.download = filename;
  a.click();
  toast.success(
    locale === "en"
      ? "QR image saved — open on your phone and use Google Lens"
      : "Imagem QR guardada — abra no telemóvel e use o Google Lens",
  );
}

function QrScanTips({ url, locale }: { url: string | null; locale: AppLocale }) {
  if (!url) return null;
  const isLan = /192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\./.test(url);
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-950">
      <p className="font-semibold">{locale === "en" ? "Android tips" : "Dicas para Android"}</p>
      <ul className="mt-2 list-disc space-y-1 pl-4">
        <li>
          {locale === "en" ? (
            <>Phone and PC on the <strong>same Wi-Fi</strong> (no VPN).</>
          ) : (
            <>Telemóvel e PC na <strong>mesma Wi-Fi</strong> (sem VPN).</>
          )}
        </li>
        <li>
          {locale === "en" ? (
            <>If the camera does not detect: use <strong>Copy link</strong> and open in Chrome.</>
          ) : (
            <>Se a câmara não detectar: use <strong>Copiar link</strong> e abra no Chrome.</>
          )}
        </li>
        <li>
          {locale === "en" ? (
            <>Or download the PNG and open with <strong>Google Lens</strong>.</>
          ) : (
            <>Ou descarregue o PNG e abra com <strong>Google Lens</strong>.</>
          )}
        </li>
        {isLan ? (
          <li>
            {locale === "en" ? "Link uses local IP — confirm on phone: " : "O link usa IP local — confirme no telemóvel: "}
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
        title={locale === "en" ? "Traceable budget" : "Orçamento rastreável"}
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
                  alt={locale === "en" ? "Verification QR Code" : "QR Code de verificação"}
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrBudget.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="secondary" onClick={() => void copyVerifyLink(qrBudget.qr_code_data!, locale)}>
                  {locale === "en" ? "Copy link" : "Copiar link"}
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
                  alt={locale === "en" ? "Proforma invoice QR Code" : "QR Code da fatura proforma"}
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrProforma.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="secondary" onClick={() => void copyVerifyLink(qrProforma.qr_code_data!, locale)}>
                  {locale === "en" ? "Copy link" : "Copiar link"}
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
        title={locale === "en" ? "Scraping results" : "Resultados do scraping"}
      >
        {jobModal ? (
          <div className="space-y-4 text-sm">
            <div>
              <p><span className="font-medium">{locale === "en" ? "Search:" : "Pesquisa:"}</span> {jobModal.job.search_query}</p>
              <p><span className="font-medium">{t("common.status")}:</span> {jobModal.job.status}</p>
              <p><span className="font-medium">{locale === "en" ? "Results:" : "Resultados:"}</span> {jobModal.results.length}</p>
            </div>
            {jobModal.results.length === 0 ? (
              <p className="text-zinc-500">
                {locale === "en" ? "No products found. Try another term or source." : "Nenhum produto encontrado. Tente outro termo ou outra fonte."}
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
                            {locale === "en" ? "View on site" : "Ver no site"} <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : null}
                      </div>
                      {canEdit ? (
                        <Button size="sm" disabled={result.is_selected} loading={selectingId === result.id} onClick={() => onSelectResult(result)}>
                          {result.is_selected ? (locale === "en" ? "Selected" : "Seleccionado") : locale === "en" ? "Use" : "Usar"}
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

      <Modal open={auditModal} onClose={onCloseAuditModal} title="Audit trail">
        {auditEntries.length === 0 ? (
          <p className="text-sm text-zinc-500">{locale === "en" ? "No records found." : "Nenhum registo encontrado."}</p>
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
        title={locale === "en" ? "Price transparency document" : "Documento de transparência de preços"}
      >
        {transparency ? (
          <div className="space-y-4 text-sm">
            <p className="text-xs text-zinc-600">{transparency.methodology}</p>
            <p className="text-xs">
              {locale === "en" ? "Sources consulted" : "Fontes consultadas"}: {transparency.sources_consulted.join(", ")}
            </p>
            <div className="max-h-72 overflow-auto">
              <table className="min-w-full text-xs">
                <thead className="bg-zinc-50 text-left">
                  <tr>
                    <th className="p-2">{locale === "en" ? "Item" : "Item"}</th>
                    <th className="p-2">{locale === "en" ? "Price" : "Preço"}</th>
                    <th className="p-2">{locale === "en" ? "Source" : "Fonte"}</th>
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
                            {locale === "en" ? "Open" : "Abrir"} <ExternalLink className="h-3 w-3" />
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
              <p className="font-semibold">{locale === "en" ? "Total" : "Total"}: {fmtMoney(transparency.totals.grand_total, transparency.currency)}</p>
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
            ? (locale === "en"
                ? "Statutory Depreciation & Amortization Schedule (DP 207/15 Angola)"
                : "Tabela Legal Oficial de Reintegrações e Amortizações (DP 207/15 Angola)")
            : (locale === "en"
                ? `Statutory Depreciation & Amortization Schedule (${cCode} / IAS 16)`
                : `Tabela Legal de Reintegrações e Amortizações (${cCode} / IAS 16)`)
        }
        description={
          cCode === "AO"
            ? (locale === "en"
                ? "Presidential Decree No. 207/15 tax rates per fixed-asset class, PGC account codes, and useful life years."
                : "Taxas anuais oficiais do Decreto Presidencial n.º 207/15 por classe de imobilizado, conta PGC e vida útil fiscal.")
            : isAcceleratedCountry
              ? (locale === "en"
                  ? `National accelerated allowances (${cCode === "ZA" ? "SARS Sec. 12B/12C" : cCode === "NA" ? "NamRA Sec. 17" : "Decree 72/2013"}) and IAS 16 base reference rates.`
                  : `Regime fiscal nacional com depreciação acelerada (${cCode === "ZA" ? "SARS Sec. 12B/12C" : cCode === "NA" ? "NamRA Sec. 17" : "Dec. 72/2013"}) e referência base IAS 16.`)
              : (locale === "en"
                  ? `Statutory straight-line rates & IAS 16 benchmarks aligned with ${cCode} national tax law.`
                  : `Taxas anuais de referência fiscal alinhadas à norma IAS 16 e regime nacional (${cCode}).`)
        }
      >
        <div className="max-h-[60vh] overflow-auto">
          <table className="w-full text-xs">
            <thead className="bg-zinc-50 text-left text-[11px] uppercase text-zinc-500">
              <tr>
                <th className="p-2">{cCode === "AO" ? (locale === "en" ? "PGC" : "Conta") : "IAS 16"}</th>
                <th className="p-2">{locale === "en" ? "Asset Class" : "Classe de Activo"}</th>
                <th className="p-2 text-right">{locale === "en" ? "Rate/Yr" : "Taxa/Ano"}</th>
                <th className="p-2 text-right">{locale === "en" ? "Life (Yrs)" : "Vida Útil"}</th>
              </tr>
            </thead>
            <tbody>
              {LEGAL_ASSET_CLASS_OPTIONS.map((row) => (
                <tr key={row.code} className="border-t border-zinc-100">
                  <td className="p-2 font-mono text-zinc-500">{row.pgc}</td>
                  <td className="p-2 font-medium text-zinc-800">{locale === "en" ? row.en : row.pt}</td>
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
