"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Download, FileText, Paperclip, Trash2, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import {
  partnershipsApi,
  readFileAsDataUri,
  type PartnershipAttachment,
  type PartnershipDocType,
} from "@/lib/api/partnerships-api";

interface PartnershipAttachmentsModalProps {
  open: boolean;
  onClose: () => void;
  entityLabel: string;
  partnershipId?: string;
  marketingContactId?: string;
  mode: "admin" | "summit";
  onChanged?: () => void;
}

const DOC_TYPES: Array<{ id: PartnershipDocType; pt: string; en: string; fr: string }> = [
  { id: "outreach_letter", pt: "Ofício / Carta Enviada", en: "Outreach Letter", fr: "Courrier Officiel Envoyé" },
  { id: "proposal", pt: "Proposta de Parceria / Minuta", en: "Partnership Proposal", fr: "Proposition de Partenariat" },
  { id: "signed_protocol", pt: "Protocolo Assinado", en: "Signed Protocol", fr: "Protocole Signé" },
  { id: "minutes", pt: "Acta / Reunião Institucional", en: "Meeting Minutes", fr: "Procès-Verbal" },
  { id: "logo_brand", pt: "Logótipo / Manual de Marca", en: "Logo / Brand Asset", fr: "Logo / Charte Graphique" },
  { id: "other", pt: "Outro Documento", en: "Other Document", fr: "Autre Document" },
];

export function PartnershipAttachmentsModal({
  open,
  onClose,
  entityLabel,
  partnershipId,
  marketingContactId,
  mode,
  onChanged,
}: PartnershipAttachmentsModalProps) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [items, setItems] = useState<PartnershipAttachment[]>([]);
  const [loading, setLoading] = useState(false);
  const [docType, setDocType] = useState<PartnershipDocType>("outreach_letter");
  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  const loadList = useCallback(async () => {
    if (!open || (!partnershipId && !marketingContactId)) return;
    setLoading(true);
    try {
      const res =
        mode === "summit" && partnershipId
          ? await partnershipsApi.summitListAttachments(partnershipId)
          : await partnershipsApi.adminListAttachments({
              partnership_id: partnershipId,
              marketing_contact_id: marketingContactId,
            });
      setItems(res.items ?? []);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao carregar anexos", "Failed to load attachments", "Échec du chargement"));
    } finally {
      setLoading(false);
    }
  }, [open, partnershipId, marketingContactId, mode, t3]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  async function handleUpload(e: FormEvent) {
    e.preventDefault();
    if (!selectedFile) {
      toast.error(t3("Selecione um ficheiro PDF, DOCX ou imagem (máx. 2 MB).", "Select a PDF, DOCX or image file (max 2 MB).", "Sélectionnez un fichier (max 2 Mo)."));
      return;
    }
    if (selectedFile.size > 2 * 1024 * 1024) {
      toast.error(t3("O ficheiro excede o limite de 2 MB.", "File exceeds the 2 MB limit.", "Le fichier dépasse 2 Mo."));
      return;
    }
    setUploading(true);
    try {
      const dataUri = await readFileAsDataUri(selectedFile);
      const payload = {
        document_type: docType,
        title: title.trim() || selectedFile.name,
        file_name: selectedFile.name,
        mime_type: selectedFile.type || undefined,
        file_data_b64: dataUri,
        notes: notes.trim() || undefined,
      };
      if (mode === "summit" && partnershipId) {
        await partnershipsApi.summitAddAttachment(partnershipId, payload);
      } else {
        await partnershipsApi.adminAddAttachment({
          ...payload,
          partnership_id: partnershipId,
          marketing_contact_id: marketingContactId,
        });
      }
      toast.success(t3("Anexo institucional guardado!", "Institutional document attached!", "Document joint avec succès !"));
      setTitle("");
      setNotes("");
      setSelectedFile(null);
      await loadList();
      onChanged?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao carregar anexo", "Upload failed", "Échec d'envoi"));
    } finally {
      setUploading(false);
    }
  }

  async function handleDownload(att: PartnershipAttachment) {
    try {
      if (mode === "summit") {
        await partnershipsApi.summitDownloadAttachment(att.id, att.file_name);
      } else {
        await partnershipsApi.adminDownloadAttachment(att.id, att.file_name);
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao descarregar", "Download failed", "Échec du téléchargement"));
    }
  }

  async function handleDelete(attId: string) {
    try {
      if (mode === "summit") {
        await partnershipsApi.summitDeleteAttachment(attId);
      } else {
        await partnershipsApi.adminDeleteAttachment(attId);
      }
      toast.success(t3("Anexo removido", "Attachment deleted", "Pièce jointe supprimée"));
      await loadList();
      onChanged?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao remover", "Delete failed", "Échec de la suppression"));
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t3(`Anexos & Ofícios — ${entityLabel}`, `Documents & Letters — ${entityLabel}`, `Pièces jointes — ${entityLabel}`)}
    >
      <div className="space-y-4">
        <form onSubmit={(e) => void handleUpload(e)} className="space-y-3 rounded-xl border border-teal-200 bg-teal-50/40 p-3.5">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Tipo de Documento", "Document Type", "Type de Document")}
              </label>
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value as PartnershipDocType)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                {DOC_TYPES.map((dt) => (
                  <option key={dt.id} value={dt.id}>
                    {t3(dt.pt, dt.en, dt.fr)}
                  </option>
                ))}
              </select>
            </div>
            <Input
              label={t3("Título / Referência", "Title / Reference", "Titre / Référence")}
              placeholder={t3("Ex.: Ofício N.º 014/OEA/2026", "e.g. Official Letter #014", "Ex. : Courrier N° 014")}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Ficheiro (PDF, DOCX, PNG/JPG · máx. 2 MB)", "File (PDF, DOCX, PNG/JPG · max 2 MB)", "Fichier (max 2 Mo)")}
              </label>
              <input
                type="file"
                accept=".pdf,.docx,.doc,.png,.jpg,.jpeg,.webp"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                className="block w-full text-xs text-zinc-700 file:mr-2 file:rounded-lg file:border-0 file:bg-teal-600 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-teal-700"
              />
            </div>
            <Input
              label={t3("Observações de contacto (opcional)", "Contact notes (optional)", "Notes de contact")}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>

          <div className="flex justify-end">
            <Button type="submit" size="sm" loading={uploading}>
              <Upload className="h-3.5 w-3.5" />
              {t3("Anexar Documento", "Attach Document", "Joindre le Document")}
            </Button>
          </div>
        </form>

        <div className="space-y-2">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-zinc-500">
            <Paperclip className="h-3.5 w-3.5" />
            {t3(`Documentos Arquivados (${items.length})`, `Archived Documents (${items.length})`, `Documents Archivés (${items.length})`)}
          </p>

          {loading ? (
            <p className="py-4 text-center text-xs text-zinc-500">{t3("A carregar anexos...", "Loading...", "Chargement...")}</p>
          ) : items.length === 0 ? (
            <p className="rounded-xl border border-dashed border-zinc-200 p-4 text-center text-xs text-zinc-500">
              {t3(
                "Ainda sem ofícios, minutas ou protocolos anexados a esta instituição.",
                "No official letters or protocols attached yet.",
                "Aucune pièce jointe archivée pour cette institution.",
              )}
            </p>
          ) : (
            <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
              {items.map((att) => {
                const dtMeta = DOC_TYPES.find((x) => x.id === att.document_type);
                return (
                  <div
                    key={att.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2.5 text-xs"
                  >
                    <div className="min-w-0 flex-1 space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <FileText className="h-3.5 w-3.5 shrink-0 text-teal-700" />
                        <span className="truncate font-semibold text-zinc-900">{att.title}</span>
                        <Badge variant="info">{dtMeta ? t3(dtMeta.pt, dtMeta.en, dtMeta.fr) : att.document_type}</Badge>
                      </div>
                      <p className="text-[11px] text-zinc-500">
                        {att.file_name} · {(att.file_size_bytes / 1024).toFixed(1)} KB ·{" "}
                        {new Date(att.created_at).toLocaleDateString(intlLocale)}
                      </p>
                    </div>
                    <div className="flex items-center gap-1">
                      <Button type="button" size="sm" variant="outline" onClick={() => void handleDownload(att)}>
                        <Download className="h-3.5 w-3.5" />
                      </Button>
                      <Button type="button" size="sm" variant="ghost" onClick={() => void handleDelete(att.id)}>
                        <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}
