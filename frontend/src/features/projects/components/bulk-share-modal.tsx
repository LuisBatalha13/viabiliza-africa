"use client";

import { useMemo, useState } from "react";
import { toast } from "sonner";
import { Upload, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiError } from "@/lib/api/http-client";
import { projectsApi, type BulkShareResult } from "@/lib/api/projects-api";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function parseEmails(raw: string): string[] {
  const tokens = raw
    .split(/[\s,;]+/)
    .map((s) => s.trim().toLowerCase())
    .filter((s) => EMAIL_RE.test(s));
  return Array.from(new Set(tokens));
}

export function BulkShareModal({
  open,
  onClose,
  projectId,
  onShared,
}: {
  open: boolean;
  onClose: () => void;
  projectId: string;
  onShared?: () => void | Promise<void>;
}) {
  const { locale } = useI18n();
  const en = locale === "en";
  const [rawEmails, setRawEmails] = useState("");
  const [permission, setPermission] = useState("view");
  const [jobTitle, setJobTitle] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<BulkShareResult | null>(null);

  const parsedEmails = useMemo(() => parseEmails(rawEmails), [rawEmails]);

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setRawEmails((prev) => (prev ? `${prev}\n${text}` : text));
    e.target.value = "";
  }

  async function handleSubmit() {
    if (parsedEmails.length === 0) return;
    if (parsedEmails.length > 250) {
      toast.error(
        en
          ? "Maximum 250 recipients per batch."
          : "Limite máximo de 250 destinatários por lote.",
      );
      return;
    }
    setSubmitting(true);
    setResult(null);
    try {
      const res = await projectsApi.bulkShare(
        projectId,
        parsedEmails,
        permission,
        jobTitle.trim() || undefined,
      );
      setResult(res);
      toast.success(
        en
          ? `Processed ${res.total_requested}: ${res.shared_count} shared, ${res.pending_invites_count} invited`
          : `Processados ${res.total_requested}: ${res.shared_count} partilhados, ${res.pending_invites_count} convites enviados`,
      );
      if (onShared) await onShared();
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : en
            ? "Batch sharing failed"
            : "Erro na partilha em lote",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={
        en
          ? "Batch Share (University Class / PPP Committee)"
          : "Partilha em Lote (Turma Académica / Comité PPP)"
      }
    >
      <div className="space-y-4">
        <p className="text-xs leading-relaxed text-zinc-600">
          {en
            ? "Paste up to 250 emails separated by line breaks, commas, or semicolons, or import a CSV/TXT roster. Accounts that do not exist yet receive an automatic invitation."
            : "Cole até 250 e-mails separados por quebra de linha, vírgula ou ponto-e-vírgula, ou importe um ficheiro CSV/TXT. Contas ainda não registadas recebem convite automático."}
        </p>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <Badge variant={parsedEmails.length > 0 ? "success" : "default"}>
            <Users className="mr-1 h-3 w-3" />
            {parsedEmails.length}{" "}
            {en ? "valid unique email(s)" : "e-mail(s) único(s) válido(s)"}
          </Badge>
          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-100">
            <Upload className="h-3.5 w-3.5" />
            {en ? "Load CSV / TXT" : "Carregar CSV / TXT"}
            <input
              type="file"
              accept=".csv,.txt,text/csv,text/plain"
              className="hidden"
              onChange={(e) => void handleFileUpload(e)}
            />
          </label>
        </div>

        <Textarea
          label={en ? "Recipient emails" : "Endereços de e-mail"}
          rows={5}
          value={rawEmails}
          onChange={(e) => setRawEmails(e.target.value)}
          placeholder={"estudante1@uan.ao\nestudante2@up.ac.za, tecnico@minfin.gov.ao"}
        />

        <div className="grid gap-3 sm:grid-cols-2">
          <Select
            label={en ? "Access permission" : "Permissão de acesso"}
            value={permission}
            onChange={(e) => setPermission(e.target.value)}
          >
            <option value="view">
              {en ? "View only (Recommended for classes)" : "Apenas visualização (Turmas / Consulta)"}
            </option>
            <option value="collaborate">
              {en ? "Collaborate (Can edit & analyze)" : "Colaborador (Pode editar e analisar)"}
            </option>
          </Select>

          <Input
            label={en ? "Cohort / Committee role (optional)" : "Papel / Turma (opcional)"}
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            placeholder={en ? "e.g. MBA Cohort 2026" : "ex.: Turma Finanças 2026"}
            maxLength={100}
          />
        </div>

        {result ? (
          <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-3 text-xs text-zinc-700">
            <p className="font-semibold text-teal-900">
              {en ? "Batch summary" : "Resumo do processamento"}
            </p>
            <div className="mt-1.5 flex flex-wrap gap-2">
              <Badge variant="success">
                {en ? "Shared" : "Partilhados"}: {result.shared_count}
              </Badge>
              <Badge variant="default">
                {en ? "Pending invites" : "Convites pendentes"}: {result.pending_invites_count}
              </Badge>
              {result.skipped_count > 0 ? (
                <Badge variant="default">
                  {en ? "Already shared" : "Já com acesso"}: {result.skipped_count}
                </Badge>
              ) : null}
              {result.error_count > 0 ? (
                <Badge variant="warning">
                  {en ? "Errors" : "Erros"}: {result.error_count}
                </Badge>
              ) : null}
            </div>
            {result.errors.length > 0 ? (
              <p className="mt-2 text-[11px] text-amber-800">
                {result.errors[0].email}: {result.errors[0].error}
              </p>
            ) : null}
          </div>
        ) : null}

        <div className="flex justify-end gap-2">
          <Button variant="ghost" size="sm" onClick={onClose}>
            {en ? "Close" : "Fechar"}
          </Button>
          <Button
            size="sm"
            onClick={() => void handleSubmit()}
            loading={submitting}
            disabled={parsedEmails.length === 0 || parsedEmails.length > 250}
          >
            <Users className="h-4 w-4" />
            {en
              ? `Send batch (${parsedEmails.length})`
              : `Partilhar em lote (${parsedEmails.length})`}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
