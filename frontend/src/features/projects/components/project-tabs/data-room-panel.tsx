"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import {
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  FolderLock,
  Image as ImageIcon,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { auditTrailApi } from "@/lib/api/audit-trail-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  EvidenceLevel,
  ProjectSourceDocument,
  SourceDocType,
  SourceDocumentListResponse,
} from "@/lib/types/audit-trail";

const DOC_TYPE_OPTIONS: Array<{ id: SourceDocType; label: string }> = [
  { id: "proforma", label: "Factura Pro-Forma" },
  { id: "budget", label: "Orçamento / Mapa de Quantidades" },
  { id: "invoice", label: "Factura Definitiva" },
  { id: "quote", label: "Cotação de Fornecedor" },
  { id: "contract", label: "Contrato / Acordo" },
  { id: "customs", label: "Guia Aduaneira / VCI" },
  { id: "license", label: "Licença / Autorização" },
  { id: "bank_statement", label: "Extracto / Proposta Bancária" },
  { id: "other", label: "Outro Documento" },
];

export function DataRoomPanel({
  projectId,
  canEdit = true,
}: {
  projectId: string;
  canEdit?: boolean;
}) {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<SourceDocumentListResponse | null>(null);
  const [uploading, setUploading] = useState(false);
  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState<SourceDocType>("proforma");
  const [lineKey, setLineKey] = useState("cashflow.capex");
  const [supplier, setSupplier] = useState("");
  const [evidenceLevel, setEvidenceLevel] = useState<EvidenceLevel>("E2");
  const [filterType, setFilterType] = useState<string>("all");
  const [preview, setPreview] = useState<{ doc: ProjectSourceDocument; url: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await auditTrailApi.listSourceDocuments(projectId);
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar Data Room.", "Failed to load Data Room.", "Erreur Data Room."));
    } finally {
      setLoading(false);
    }
  }, [projectId, t3]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleUpload(file: File | undefined) {
    if (!file) return;
    setUploading(true);
    try {
      await auditTrailApi.uploadSourceDocument(projectId, {
        file,
        title: title.trim() || file.name,
        doc_type: docType,
        statement_line_key: lineKey,
        supplier_name: supplier.trim() || undefined,
        evidence_level: evidenceLevel,
      });
      toast.success(t3("Ficheiro arquivado no Data Room na nuvem com selo SHA-256!", "File stored in cloud Data Room with SHA-256!", "Fichier archivé avec SHA-256 !"));
      setTitle("");
      setSupplier("");
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar documento.", "Upload failed.", "Échec d'envoi."));
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handlePreview(doc: ProjectSourceDocument) {
    try {
      if (doc.signed_url && (doc.content_type === "application/pdf" || doc.content_type.startsWith("image/"))) {
        setPreview({ doc, url: doc.signed_url });
        return;
      }
      const { blob } = await auditTrailApi.fetchDocumentBlob(projectId, doc.id, true);
      setPreview({ doc, url: URL.createObjectURL(blob) });
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao pré-visualizar.");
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
      toast.error(err instanceof ApiError ? err.message : "Erro ao descarregar.");
    }
  }

  async function handleDelete(doc: ProjectSourceDocument) {
    try {
      await auditTrailApi.deleteSourceDocument(projectId, doc.id);
      toast.success(t3("Documento removido.", "Document removed.", "Document supprimé."));
      if (preview?.doc.id === doc.id) setPreview(null);
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao remover.");
    }
  }

  const docs = (data?.documents ?? []).filter((d) => filterType === "all" || d.doc_type === filterType);

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            <FolderLock className="h-4 w-4" />
            {t3("Data Room & Cofre Documental na Nuvem", "Cloud Data Room & Supporting Archive", "Data Room & Coffre Documentaire")}
          </p>
          <h3 className="mt-0.5 text-base font-bold text-zinc-900">
            {t3(
              "Facturas Pro-Forma, Orçamentos e Evidências Auditáveis (SHA-256)",
              "Pro-Forma Invoices, Budgets & Auditable Evidence (SHA-256)",
              "Factures Pro-Forma, Budgets & Pièces Auditables (SHA-256)",
            )}
          </h3>
          <p className="mt-0.5 text-xs text-zinc-500">
            {t3(
              "Todos os documentos arquivados aqui ficam automaticamente clicáveis no Balanço, DRE e Fluxo de Caixa (Auditoria por Clique).",
              "Every document archived here is automatically clickable from the Balance Sheet, Income Statement and Cash Flow (Click-to-Source Audit).",
              "Tous les documents archivés ici sont cliquables depuis le Bilan, Compte de Résultat et Flux de Trésorerie.",
            )}
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800">
          <ShieldCheck className="h-3.5 w-3.5" />
          {data?.count ?? 0} {t3("documentos", "documents", "documents")}
        </span>
      </div>

      {canEdit ? (
        <div className="grid gap-2.5 rounded-xl border border-zinc-200 bg-zinc-50/80 p-4 sm:grid-cols-2 lg:grid-cols-5">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder={t3("Título do documento", "Document title", "Titre")}
            className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
          />
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value as SourceDocType)}
            className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
          >
            {DOC_TYPE_OPTIONS.map((o) => (
              <option key={o.id} value={o.id}>
                {o.label}
              </option>
            ))}
          </select>
          <select
            value={lineKey}
            onChange={(e) => setLineKey(e.target.value)}
            className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
          >
            {(data?.line_catalog ?? [
              { key: "cashflow.capex", label_pt: "CAPEX / Equipamentos" },
              { key: "balance_sheet.fixed_assets", label_pt: "Balanço · Activo Fixo" },
              { key: "dre.opex", label_pt: "DRE · Custos Operacionais (OPEX)" },
              { key: "dre.revenue", label_pt: "DRE · Receita / Contratos" },
              { key: "balance_sheet.debt", label_pt: "Balanço · Dívida Bancária" },
            ]).map((item) => (
              <option key={item.key} value={item.key}>
                {item.label_pt}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={supplier}
            onChange={(e) => setSupplier(e.target.value)}
            placeholder={t3("Fornecedor / Entidade", "Supplier / Entity", "Fournisseur")}
            className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
          />
          <div className="flex items-center gap-2">
            <select
              value={evidenceLevel}
              onChange={(e) => setEvidenceLevel(e.target.value as EvidenceLevel)}
              className="w-20 rounded-lg border border-zinc-300 bg-white px-2 py-2 text-xs font-bold"
            >
              <option value="E1">E1</option>
              <option value="E2">E2</option>
              <option value="E3">E3</option>
              <option value="E4">E4</option>
            </select>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp,.xlsx,.xls,.csv,.docx,.doc"
              className="hidden"
              onChange={(e) => void handleUpload(e.target.files?.[0])}
            />
            <Button
              size="sm"
              loading={uploading}
              onClick={() => fileInputRef.current?.click()}
              className="flex-1 bg-emerald-700 text-white hover:bg-emerald-800"
            >
              <Upload className="mr-1 h-3.5 w-3.5" />
              {t3("Carregar", "Upload", "Envoyer")}
            </Button>
          </div>
        </div>
      ) : null}

      <div className="flex flex-wrap gap-1.5">
        <button
          type="button"
          onClick={() => setFilterType("all")}
          className={`rounded-full px-3 py-1 text-[11px] font-semibold ${
            filterType === "all" ? "bg-emerald-700 text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
          }`}
        >
          {t3("Todos", "All", "Tous")} ({data?.count ?? 0})
        </button>
        {DOC_TYPE_OPTIONS.slice(0, 6).map((o) => (
          <button
            key={o.id}
            type="button"
            onClick={() => setFilterType(o.id)}
            className={`rounded-full px-3 py-1 text-[11px] font-semibold ${
              filterType === o.id ? "bg-emerald-700 text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
            }`}
          >
            {o.label}
          </button>
        ))}
      </div>

      {preview ? (
        <div className="overflow-hidden rounded-xl border border-zinc-300">
          <div className="flex items-center justify-between bg-zinc-100 px-3 py-2 text-xs">
            <span className="font-semibold text-zinc-800">{preview.doc.title}</span>
            <button type="button" onClick={() => setPreview(null)} className="text-zinc-600 hover:underline">
              {t3("Fechar", "Close", "Fermer")}
            </button>
          </div>
          {preview.doc.content_type.startsWith("image/") ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={preview.url} alt={preview.doc.title} className="max-h-96 w-full object-contain bg-white" />
          ) : (
            <iframe src={preview.url} title={preview.doc.title} className="h-96 w-full bg-white" />
          )}
        </div>
      ) : null}

      {loading ? (
        <p className="py-6 text-center text-xs text-zinc-500">A carregar documentos…</p>
      ) : docs.length === 0 ? (
        <div className="rounded-xl border border-dashed border-zinc-300 p-6 text-center text-xs text-zinc-500">
          {t3(
            "Ainda não existem documentos neste cofre. Carregue acima uma factura pro-forma, orçamento ou contrato (PDF, imagem ou Excel até 10 MB).",
            "No documents in this vault yet. Upload a pro-forma invoice, budget or contract above (PDF, image or Excel up to 10 MB).",
            "Aucun document dans ce coffre.",
          )}
        </div>
      ) : (
        <div className="divide-y divide-zinc-100 rounded-xl border border-zinc-200">
          {docs.map((doc) => {
            const isImg = doc.content_type.startsWith("image/");
            const isSheet = doc.content_type.includes("spreadsheet") || doc.content_type.includes("excel") || doc.content_type.includes("csv");
            const Icon = isImg ? ImageIcon : isSheet ? FileSpreadsheet : FileText;
            return (
              <div key={doc.id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-xs">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-zinc-900">{doc.title}</p>
                    <p className="text-[11px] text-zinc-500">
                      {doc.statement_line_key} · {doc.evidence_level}
                      {doc.supplier_name ? ` · ${doc.supplier_name}` : ""} · {(doc.size_bytes / 1024).toFixed(0)} KB · SHA-256: {doc.file_sha256.slice(0, 14)}…
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1">
                  {(isImg || doc.content_type === "application/pdf") ? (
                    <Button size="sm" variant="outline" onClick={() => void handlePreview(doc)}>
                      <Eye className="h-3.5 w-3.5" />
                    </Button>
                  ) : null}
                  <Button size="sm" variant="outline" onClick={() => void handleDownload(doc)}>
                    <Download className="h-3.5 w-3.5" />
                  </Button>
                  {canEdit ? (
                    <Button size="sm" variant="outline" onClick={() => void handleDelete(doc)}>
                      <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                    </Button>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}
