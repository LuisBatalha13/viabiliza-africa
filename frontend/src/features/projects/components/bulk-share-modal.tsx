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
import { tri } from "@/i18n/tri";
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
        tri(
          locale,
          "Limite máximo de 250 destinatários por lote.",
          "Maximum 250 recipients per batch.",
          "Maximum 250 destinataires par lot.",
        ),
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
        tri(
          locale,
          `Processados ${res.total_requested}: ${res.shared_count} partilhados, ${res.pending_invites_count} convites enviados`,
          `Processed ${res.total_requested}: ${res.shared_count} shared, ${res.pending_invites_count} invited`,
          `${res.total_requested} traités : ${res.shared_count} partagés, ${res.pending_invites_count} invitations envoyées`,
        ),
      );
      if (onShared) await onShared();
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(
              locale,
              "Erro na partilha em lote",
              "Batch sharing failed",
              "Échec du partage par lot",
            ),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={tri(
        locale,
        "Partilha em Lote (Turma Académica / Comité PPP)",
        "Batch Share (University Class / PPP Committee)",
        "Partage par Lot (Promotion / Comité PPP)",
      )}
    >
      <div className="space-y-4">
        <p className="text-xs leading-relaxed text-zinc-600">
          {tri(
            locale,
            "Cole até 250 e-mails separados por quebra de linha, vírgula ou ponto-e-vírgula, ou importe um ficheiro CSV/TXT. Contas ainda não registadas recebem convite automático.",
            "Paste up to 250 emails separated by line breaks, commas, or semicolons, or import a CSV/TXT roster. Accounts that do not exist yet receive an automatic invitation.",
            "Collez jusqu'à 250 e-mails séparés par retour à la ligne, virgule ou point-virgule, ou importez un fichier CSV/TXT. Les comptes non encore inscrits reçoivent une invitation automatique.",
          )}
        </p>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <Badge variant={parsedEmails.length > 0 ? "success" : "default"}>
            <Users className="mr-1 h-3 w-3" />
            {parsedEmails.length}{" "}
            {tri(
              locale,
              "e-mail(s) único(s) válido(s)",
              "valid unique email(s)",
              "e-mail(s) unique(s) valide(s)",
            )}
          </Badge>
          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-100">
            <Upload className="h-3.5 w-3.5" />
            {tri(locale, "Carregar CSV / TXT", "Load CSV / TXT", "Importer CSV / TXT")}
            <input
              type="file"
              accept=".csv,.txt,text/csv,text/plain"
              className="hidden"
              onChange={(e) => void handleFileUpload(e)}
            />
          </label>
        </div>

        <Textarea
          label={tri(locale, "Endereços de e-mail", "Recipient emails", "Adresses e-mail")}
          rows={5}
          value={rawEmails}
          onChange={(e) => setRawEmails(e.target.value)}
          placeholder={"estudante1@uan.ao\nestudante2@up.ac.za, tecnico@minfin.gov.ao"}
        />

        <div className="grid gap-3 sm:grid-cols-2">
          <Select
            label={tri(locale, "Permissão de acesso", "Access permission", "Autorisation d'accès")}
            value={permission}
            onChange={(e) => setPermission(e.target.value)}
          >
            <option value="view">
              {tri(
                locale,
                "Apenas visualização (Turmas / Consulta)",
                "View only (Recommended for classes)",
                "Lecture seule (Recommandé pour les promotions)",
              )}
            </option>
            <option value="collaborate">
              {tri(
                locale,
                "Colaborador (Pode editar e analisar)",
                "Collaborate (Can edit & analyze)",
                "Collaborateur (Peut modifier et analyser)",
              )}
            </option>
          </Select>

          <Input
            label={tri(
              locale,
              "Papel / Turma (opcional)",
              "Cohort / Committee role (optional)",
              "Rôle / Promotion (optionnel)",
            )}
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            placeholder={tri(locale, "ex.: Turma Finanças 2026", "e.g. MBA Cohort 2026", "ex. : Promotion Finance 2026")}
            maxLength={100}
          />
        </div>

        {result ? (
          <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-3 text-xs text-zinc-700">
            <p className="font-semibold text-teal-900">
              {tri(locale, "Resumo do processamento", "Batch summary", "Résumé du traitement")}
            </p>
            <div className="mt-1.5 flex flex-wrap gap-2">
              <Badge variant="success">
                {tri(locale, "Partilhados", "Shared", "Partagés")}: {result.shared_count}
              </Badge>
              <Badge variant="default">
                {tri(locale, "Convites pendentes", "Pending invites", "Invitations en attente")}: {result.pending_invites_count}
              </Badge>
              {result.skipped_count > 0 ? (
                <Badge variant="default">
                  {tri(locale, "Já com acesso", "Already shared", "Déjà partagé")}: {result.skipped_count}
                </Badge>
              ) : null}
              {result.error_count > 0 ? (
                <Badge variant="warning">
                  {tri(locale, "Erros", "Errors", "Erreurs")}: {result.error_count}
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
            {tri(locale, "Fechar", "Close", "Fermer")}
          </Button>
          <Button
            size="sm"
            onClick={() => void handleSubmit()}
            loading={submitting}
            disabled={parsedEmails.length === 0 || parsedEmails.length > 250}
          >
            <Users className="h-4 w-4" />
            {tri(
              locale,
              `Partilhar em lote (${parsedEmails.length})`,
              `Send batch (${parsedEmails.length})`,
              `Envoyer le lot (${parsedEmails.length})`,
            )}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
