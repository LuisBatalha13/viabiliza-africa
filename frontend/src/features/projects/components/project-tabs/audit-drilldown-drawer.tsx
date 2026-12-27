"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import {
  CheckCircle2,
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Layers,
  Paperclip,
  ShieldCheck,
  Trash2,
  Upload,
  X,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { auditTrailApi } from "@/lib/api/audit-trail-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  CellAuditTrailResponse,
  EvidenceLevel,
  ProjectSourceDocument,
  SourceDocType,
} from "@/lib/types/audit-trail";

export interface AuditTarget {
  lineKey: string;
  label?: string;
  year?: number | null;
  value?: number | null;
}

const EVIDENCE_META: Record<EvidenceLevel, { labelPt: string; labelEn: string; cls: string }> = {
  E0: {
    labelPt: "E0 · Sem comprovativo anexado",
    labelEn: "E0 · Unverified (No attachment)",
    cls: "border-amber-200 bg-amber-50 text-amber-800",
  },
  E1: {
    labelPt: "E1 · Documento carregado",
    labelEn: "E1 · Supporting file uploaded",
    cls: "border-sky-200 bg-sky-50 text-sky-800",
  },
  E2: {
    labelPt: "E2 · Evidência estruturada / pro-forma",
    labelEn: "E2 · Structured pro-forma / quote",
    cls: "border-teal-200 bg-teal-50 text-teal-800",
  },
  E3: {
    labelPt: "E3 · Validado por revisor",
    labelEn: "E3 · Reviewer validated",
    cls: "border-emerald-200 bg-emerald-50 text-emerald-800",
  },
  E4: {
    labelPt: "E4 · Fonte oficial / ERP verificado",
    labelEn: "E4 · Official / ERP verified",
    cls: "border-emerald-300 bg-emerald-100 text-emerald-900",
  },
};

const DOC_TYPE_LABELS: Record<SourceDocType, string> = {
  proforma: "Factura Pro-Forma",
  budget: "Orçamento / Mapa de Quantidades",
  invoice: "Factura Definitiva",
  quote: "Cotação de Fornecedor",
  contract: "Contrato / Acordo",
  customs: "Guia Aduaneira / VCI",
  license: "Licença / Autorização",
  bank_statement: "Extracto / Proposta Bancária",
  other: "Outro Documento",
};

export function AuditDrilldownDrawer({
  projectId,
  target,
  onClose,
  canEdit = true,
}: {
  projectId: string;
  target: AuditTarget | null;
  onClose: () => void;
  canEdit?: boolean;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<CellAuditTrailResponse | null>(null);
  const [uploading, setUploading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [docTitle, setDocTitle] = useState("");
  const [docType, setDocType] = useState<SourceDocType>("proforma");
  const [supplierName, setSupplierName] = useState("");
  const [costItemId, setCostItemId] = useState<string>("");
  const [evidenceLevel, setEvidenceLevel] = useState<EvidenceLevel>("E2");
  const [previewDoc, setPreviewDoc] = useState<{ doc: ProjectSourceDocument; url: string } | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const loadTrail = useCallback(async () => {
    if (!target) return;
    setLoading(true);
    try {
      const res = await auditTrailApi.getCellAuditTrail(projectId, {
        line_key: target.lineKey,
        year: target.year,
        value: target.value,
      });
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar auditoria da célula.", "Failed to load cell audit trail.", "Erreur d'audit."));
    } finally {
      setLoading(false);
    }
  }, [projectId, target, t3]);

  useEffect(() => {
    if (target) {
      setPreviewDoc(null);
      setShowUpload(false);
      void loadTrail();
    }
  }, [target, loadTrail]);

  useEffect(() => {
    return () => {
      if (previewDoc?.url && previewDoc.url.startsWith("blob:")) {
        URL.revokeObjectURL(previewDoc.url);
      }
    };
  }, [previewDoc]);

  if (!target) return null;

  const fmtMoney = (v: number | null | undefined, ccy: string) => {
    if (v === null || v === undefined) return "—";
    return `${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)} ${ccy}`;
  };

  async function handleUploadFile(file: File | undefined) {
    if (!file || !target) return;
    setUploading(true);
    try {
      await auditTrailApi.uploadSourceDocument(projectId, {
        file,
        title: docTitle.trim() || file.name,
        doc_type: docType,
        statement_line_key: target.lineKey,
        cost_item_id: costItemId || null,
        supplier_name: supplierName.trim() || undefined,
        evidence_level: evidenceLevel,
      });
      toast.success(t3("Documento anexado ao cofre na nuvem com selo SHA-256!", "Document uploaded to cloud vault with SHA-256!", "Document archivé avec SHA-256 !"));
      setDocTitle("");
      setSupplierName("");
      setCostItemId("");
      setShowUpload(false);
      await loadTrail();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Falha ao enviar documento.", "Upload failed.", "Échec de l'envoi."));
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function handlePreview(doc: ProjectSourceDocument) {
    try {
      if (doc.signed_url && (doc.content_type === "application/pdf" || doc.content_type.startsWith("image/"))) {
        setPreviewDoc({ doc, url: doc.signed_url });
        return;
      }
      const { blob } = await auditTrailApi.fetchDocumentBlob(projectId, doc.id, true);
      const url = URL.createObjectURL(blob);
      setPreviewDoc({ doc, url });
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao abrir pré-visualização.", "Preview failed.", "Échec de l'aperçu."));
    }
  }

  async function handleDownload(doc: ProjectSourceDocument) {
    try {
      const { blob, filename } = await auditTrailApi.fetchDocumentBlob(projectId, doc.id, false);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || doc.filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao descarregar documento.", "Download failed.", "Échec du téléchargement."));
    }
  }

  async function handleDelete(doc: ProjectSourceDocument) {
    try {
      await auditTrailApi.deleteSourceDocument(projectId, doc.id);
      toast.success(t3("Documento removido do cofre.", "Document removed.", "Document supprimé."));
      if (previewDoc?.doc.id === doc.id) setPreviewDoc(null);
      await loadTrail();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao remover documento.", "Delete failed.", "Échec de suppression."));
    }
  }

  const evMeta = EVIDENCE_META[data?.evidence_level ?? "E0"];

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/45 backdrop-blur-[2px]">
      <div className="va-drawer-panel flex h-full w-full max-w-2xl flex-col overflow-hidden border-l border-zinc-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-zinc-200 bg-zinc-50/90 px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-[0.14em] text-emerald-700">
                <ShieldCheck className="h-3.5 w-3.5" />
                {t3("Auditoria por Clique · Click-to-Source", "Click-to-Source Audit Trail", "Audit par Clic")}
              </span>
              {data ? (
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${evMeta.cls}`}>
                  {locale === "en" ? evMeta.labelEn : evMeta.labelPt}
                </span>
              ) : null}
            </div>
            <h3 className="mt-1 truncate text-base font-bold text-zinc-900">
              {target.label || (locale === "en" ? data?.label_en : data?.label_pt) || target.lineKey}
              {target.year !== undefined && target.year !== null ? ` · Ano ${target.year}` : ""}
            </h3>
            {data ? (
              <p className="mt-0.5 font-mono text-xs font-bold text-emerald-800">
                {fmtMoney(data.cell_value, data.currency)}
                <span className="ml-2 font-normal text-zinc-500">
                  · Cobertura Documental: {Number(data.document_coverage_pct ?? 0).toFixed(0)}%
                </span>
              </p>
            ) : null}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-zinc-500 hover:bg-zinc-200/70 hover:text-zinc-900"
            aria-label="Fechar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {loading && !data ? (
            <div className="space-y-3 py-10 text-center text-xs text-zinc-500">
              {t3("A rastrear fórmula, parcelas e documentos na nuvem…", "Tracing formula, cost lines and cloud documents…", "Traçage en cours…")}
            </div>
          ) : data ? (
            <>
              {/* Nível 1: Fórmula & Selo SHA-256 */}
              <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4">
                <p className="text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                  1. {t3("Fórmula Determinística & Integridade", "Deterministic Formula & Integrity", "Formule Déterministe")}
                </p>
                <p className="mt-1.5 rounded-lg bg-white px-3 py-2 font-mono text-xs font-semibold text-zinc-900 border border-zinc-200">
                  {data.formula}
                </p>
                <p className="mt-2 font-mono text-[10px] text-zinc-500 break-all">
                  SHA-256 Auditoria: {data.audit_sha256}
                </p>
              </div>

              {/* Nível 4: Documentos de Suporte na Nuvem */}
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-zinc-700">
                    <Paperclip className="h-3.5 w-3.5 text-emerald-700" />
                    2. {t3("Documentos de Suporte na Nuvem", "Cloud Supporting Documents", "Pièces Justificatives")} ({data.source_documents_count})
                  </p>
                  {canEdit ? (
                    <Button size="sm" variant="outline" onClick={() => setShowUpload((v) => !v)}>
                      <Upload className="mr-1.5 h-3.5 w-3.5" />
                      {t3("Anexar Pro-Forma / Orçamento", "Attach Pro-Forma / Budget", "Joindre Document")}
                    </Button>
                  ) : null}
                </div>

                {showUpload ? (
                  <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs">
                    <div className="grid gap-2.5 sm:grid-cols-2">
                      <input
                        type="text"
                        value={docTitle}
                        onChange={(e) => setDocTitle(e.target.value)}
                        placeholder={t3("Título (ex.: Pro-Forma Maquinaria #2026)", "Title (e.g. Machinery Pro-Forma)", "Titre")}
                        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                      />
                      <select
                        value={docType}
                        onChange={(e) => setDocType(e.target.value as SourceDocType)}
                        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                      >
                        {Object.entries(DOC_TYPE_LABELS).map(([k, lbl]) => (
                          <option key={k} value={k}>
                            {lbl}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={supplierName}
                        onChange={(e) => setSupplierName(e.target.value)}
                        placeholder={t3("Fornecedor / Emissor (opcional)", "Supplier / Issuer (optional)", "Fournisseur")}
                        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                      />
                      <select
                        value={evidenceLevel}
                        onChange={(e) => setEvidenceLevel(e.target.value as EvidenceLevel)}
                        className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                      >
                        <option value="E1">E1 · Documento carregado</option>
                        <option value="E2">E2 · Pro-Forma / Cotação formal</option>
                        <option value="E3">E3 · Validado por revisor</option>
                        <option value="E4">E4 · Documento oficial / ERP</option>
                      </select>
                    </div>
                    {data.cost_items.length > 0 ? (
                      <select
                        value={costItemId}
                        onChange={(e) => setCostItemId(e.target.value)}
                        className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                      >
                        <option value="">
                          {t3("Associar à rubrica inteira (ou escolher item de custo específico)", "Link to entire rubric (or pick specific cost item)", "Lier à la rubrique entière")}
                        </option>
                        {data.cost_items.map((ci) => (
                          <option key={ci.id} value={ci.id}>
                            [{ci.item_type.toUpperCase()}] {ci.description} ({fmtMoney(ci.total_amount, ci.currency)})
                          </option>
                        ))}
                      </select>
                    ) : null}
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] text-zinc-600">
                        PDF, PNG/JPG, Excel (.xlsx/.xls), CSV ou Word · Máx. 10 MB
                      </span>
                      <input
                        ref={fileRef}
                        type="file"
                        accept=".pdf,.png,.jpg,.jpeg,.webp,.xlsx,.xls,.csv,.docx,.doc"
                        className="hidden"
                        onChange={(e) => void handleUploadFile(e.target.files?.[0])}
                      />
                      <Button
                        size="sm"
                        loading={uploading}
                        onClick={() => fileRef.current?.click()}
                        className="bg-emerald-700 text-white hover:bg-emerald-800"
                      >
                        <Upload className="mr-1.5 h-3.5 w-3.5" />
                        {t3("Escolher Ficheiro", "Choose File", "Choisir Fichier")}
                      </Button>
                    </div>
                  </div>
                ) : null}

                {previewDoc ? (
                  <div className="overflow-hidden rounded-xl border border-zinc-300 bg-zinc-900/5">
                    <div className="flex items-center justify-between bg-zinc-100 px-3 py-2 text-xs">
                      <span className="truncate font-semibold text-zinc-800">
                        {t3("Pré-visualização:", "Preview:", "Aperçu :")} {previewDoc.doc.title}
                      </span>
                      <button
                        type="button"
                        onClick={() => setPreviewDoc(null)}
                        className="rounded px-2 py-0.5 text-zinc-600 hover:bg-zinc-200"
                      >
                        {t3("Fechar", "Close", "Fermer")}
                      </button>
                    </div>
                    {previewDoc.doc.content_type.startsWith("image/") ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={previewDoc.url} alt={previewDoc.doc.title} className="max-h-96 w-full object-contain bg-white" />
                    ) : previewDoc.doc.content_type === "application/pdf" ? (
                      <iframe src={previewDoc.url} title={previewDoc.doc.title} className="h-96 w-full bg-white" />
                    ) : (
                      <div className="p-4 text-center text-xs text-zinc-600">
                        {t3("Pré-visualização inline disponível para PDF e imagens. Use Descarregar para abrir no Excel/Word.", "Inline preview available for PDF & images. Use Download for Excel/Word.", "Aperçu en ligne pour PDF/images.")}
                      </div>
                    )}
                  </div>
                ) : null}

                {data.source_documents.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-amber-300 bg-amber-50/40 p-4 text-xs text-amber-900">
                    {t3(
                      "Nenhum documento de suporte anexado a esta rubrica (Nível E0). Clique em «Anexar Pro-Forma / Orçamento» para comprovar este valor perante bancos e auditores.",
                      "No supporting document attached to this line item (Level E0). Click «Attach Pro-Forma / Budget» to substantiate this figure for credit committees.",
                      "Aucune pièce justificative jointe (Niveau E0).",
                    )}
                  </div>
                ) : (
                  <div className="space-y-2">
                    {data.source_documents.map((doc) => {
                      const isImg = doc.content_type.startsWith("image/");
                      const isSheet = doc.content_type.includes("spreadsheet") || doc.content_type.includes("excel") || doc.content_type.includes("csv");
                      const Icon = isImg ? ImageIcon : isSheet ? FileSpreadsheet : FileText;
                      return (
                        <div
                          key={doc.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200 bg-white p-3 text-xs shadow-xs"
                        >
                          <div className="flex min-w-0 items-start gap-2.5">
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                              <Icon className="h-4 w-4" />
                            </div>
                            <div className="min-w-0">
                              <p className="truncate font-semibold text-zinc-900">{doc.title}</p>
                              <p className="text-[11px] text-zinc-500">
                                {DOC_TYPE_LABELS[doc.doc_type] ?? doc.doc_type}
                                {doc.supplier_name ? ` · ${doc.supplier_name}` : ""} · {doc.evidence_level} · {(doc.size_bytes / 1024).toFixed(0)} KB
                              </p>
                              <p className="font-mono text-[10px] text-zinc-400">
                                SHA-256: {doc.file_sha256.slice(0, 20)}…
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-1">
                            {(isImg || doc.content_type === "application/pdf") ? (
                              <Button size="sm" variant="outline" onClick={() => void handlePreview(doc)} title="Pré-visualizar">
                                <Eye className="h-3.5 w-3.5" />
                              </Button>
                            ) : null}
                            <Button size="sm" variant="outline" onClick={() => void handleDownload(doc)} title="Descarregar">
                              <Download className="h-3.5 w-3.5" />
                            </Button>
                            {canEdit ? (
                              <Button size="sm" variant="outline" onClick={() => void handleDelete(doc)} title="Remover">
                                <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                              </Button>
                            ) : null}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Nível 2: Composição Analítica (Parcelas CostItems) */}
              <div className="space-y-2.5">
                <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-zinc-700">
                  <Layers className="h-3.5 w-3.5 text-emerald-700" />
                  3. {t3("Composição Analítica / Parcelas de Custo", "Analytical Breakdown / Cost Lines", "Décomposition Analytique")} ({data.cost_items_count})
                </p>
                {data.cost_items.length === 0 ? (
                  <p className="rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-xs text-zinc-500">
                    {t3("Rubrica derivada directamente dos pressupostos financeiros globais.", "Derived directly from global financial assumptions.", "Dérivé des hypothèses financières.")}
                  </p>
                ) : (
                  <div className="overflow-hidden rounded-xl border border-zinc-200">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
                        <tr>
                          <th className="px-3 py-2">Item / Fornecedor</th>
                          <th className="px-3 py-2 text-right">Valor</th>
                          <th className="px-3 py-2 text-center">Evidência</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-100">
                        {data.cost_items.map((ci) => (
                          <tr key={ci.id} className="hover:bg-zinc-50">
                            <td className="px-3 py-2">
                              <p className="font-semibold text-zinc-900">{ci.description}</p>
                              <p className="text-[10px] text-zinc-500">
                                {ci.item_type.toUpperCase()} · {ci.quantity} {ci.unit} × {fmtMoney(ci.unit_price, ci.currency)}
                                {ci.supplier_name ? ` · ${ci.supplier_name}` : ""}
                              </p>
                            </td>
                            <td className="px-3 py-2 text-right font-mono font-semibold text-zinc-900">
                              {fmtMoney(ci.total_amount, ci.currency)}
                            </td>
                            <td className="px-3 py-2 text-center">
                              {ci.documents_count > 0 ? (
                                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                                  <CheckCircle2 className="h-3 w-3" />
                                  {ci.evidence_level} ({ci.documents_count})
                                </span>
                              ) : (
                                <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">
                                  E0
                                </span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
