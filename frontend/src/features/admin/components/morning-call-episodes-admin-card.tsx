"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ExternalLink, Pencil, Plus, Radio, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { useConfirmDialog } from "@/components/ui/confirm-modal";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { marketsApi } from "@/lib/api/markets-api";
import type { MorningCallEpisode, MorningCallEpisodeInput } from "@/lib/types/markets";

const EMPTY_FORM: MorningCallEpisodeInput = {
  episode_number: 1,
  title: "",
  summary: "",
  air_date: new Date().toISOString().slice(0, 10),
  duration_minutes: 75,
  youtube_url: "",
  linkedin_post_url: "",
  facebook_post_url: "",
  status: "draft",
};

const STATUS_BADGE: Record<MorningCallEpisode["status"], "default" | "info" | "warning" | "success" | "danger"> = {
  draft: "default",
  scheduled: "info",
  live: "danger",
  published: "success",
  archived: "warning",
};

export function MorningCallEpisodesAdminCard() {
  const { locale } = useI18n();
  const { confirmAction, confirmModalElement } = useConfirmDialog();

  const [items, setItems] = useState<MorningCallEpisode[]>([]);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<MorningCallEpisodeInput>(EMPTY_FORM);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await marketsApi.adminListMorningCallEpisodes();
      setItems(res.items ?? []);
      setMigrationRequired(Boolean(res.migration_required));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Falha ao carregar episódios.", "Failed to load episodes.", "Échec du chargement."));
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    void load();
  }, [load]);

  function openCreate() {
    const nextNum = items.length > 0 ? Math.max(...items.map((i) => i.episode_number)) + 1 : 1;
    setEditingId(null);
    setForm({ ...EMPTY_FORM, episode_number: nextNum, air_date: new Date().toISOString().slice(0, 10) });
    setModalOpen(true);
  }

  function openEdit(ep: MorningCallEpisode) {
    setEditingId(ep.id);
    setForm({
      episode_number: ep.episode_number,
      title: ep.title,
      summary: ep.summary ?? "",
      air_date: ep.air_date,
      duration_minutes: ep.duration_minutes ?? 75,
      youtube_url: ep.youtube_url ?? "",
      linkedin_post_url: ep.linkedin_post_url ?? "",
      facebook_post_url: ep.facebook_post_url ?? "",
      status: ep.status,
    });
    setModalOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const payload: MorningCallEpisodeInput = {
        ...form,
        episode_number: Number(form.episode_number) || 1,
        duration_minutes: form.duration_minutes ? Number(form.duration_minutes) : null,
        summary: form.summary?.trim() || null,
        youtube_url: form.youtube_url?.trim() || null,
        linkedin_post_url: form.linkedin_post_url?.trim() || null,
        facebook_post_url: form.facebook_post_url?.trim() || null,
      };
      if (editingId) {
        await marketsApi.adminUpdateMorningCallEpisode(editingId, payload);
        toast.success(tri(locale, "Episódio actualizado.", "Episode updated.", "Épisode mis à jour."));
      } else {
        await marketsApi.adminCreateMorningCallEpisode(payload);
        toast.success(tri(locale, "Episódio criado.", "Episode created.", "Épisode créé."));
      }
      setModalOpen(false);
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao guardar episódio.", "Failed to save episode.", "Échec de l'enregistrement."));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(ep: MorningCallEpisode) {
    const ok = await confirmAction({
      title: tri(locale, "Eliminar episódio", "Delete episode", "Supprimer l'épisode"),
      message: tri(
        locale,
        `Confirmar eliminação do EP. ${ep.episode_number} — "${ep.title}"?`,
        `Confirm deleting EP. ${ep.episode_number} — "${ep.title}"?`,
        `Confirmer la suppression de l'EP. ${ep.episode_number} — "${ep.title}" ?`,
      ),
      confirmLabel: tri(locale, "Eliminar", "Delete", "Supprimer"),
      danger: true,
    });
    if (!ok) return;
    try {
      await marketsApi.adminDeleteMorningCallEpisode(ep.id);
      toast.success(tri(locale, "Episódio eliminado.", "Episode deleted.", "Épisode supprimé."));
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao eliminar episódio.", "Failed to delete episode.", "Échec de la suppression."));
    }
  }

  return (
    <Card variant="panel" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <CardHeader
          eyebrow="Viabiliza+Markets · 08:00–09:15 WAT"
          title={tri(locale, "Morning Call Original — Biblioteca de Episódios", "Morning Call Original — Episodes Library", "Morning Call Original — Bibliothèque d'Épisodes")}
          description={tri(
            locale,
            "Gira sessões em directo, links gravados do YouTube e publicações no LinkedIn/Facebook visíveis em /bolsa/morning-call.",
            "Manage live sessions, recorded YouTube links, and LinkedIn/Facebook posts displayed on /bolsa/morning-call.",
            "Gérez les sessions en direct, liens YouTube enregistrés et publications LinkedIn/Facebook sur /bolsa/morning-call.",
          )}
        />
        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/bolsa/morning-call"
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-white px-3 py-1.5 text-xs font-semibold text-zinc-700 hover:bg-zinc-50"
          >
            <Radio className="h-3.5 w-3.5 text-rose-600" />
            {tri(locale, "Abrir Estúdio", "Open Studio", "Ouvrir Studio")}
            <ExternalLink className="h-3 w-3" />
          </Link>
          <Button size="sm" onClick={openCreate} disabled={migrationRequired}>
            <Plus className="h-3.5 w-3.5" />
            {tri(locale, "Novo Episódio", "New Episode", "Nouvel Épisode")}
          </Button>
        </div>
      </div>

      {migrationRequired ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-900">
          {tri(
            locale,
            "Migração pendente: execute backend/migrations/supabase/077_morning_call_episodes.sql no Supabase SQL Editor para activar o CRUD de episódios.",
            "Migration pending: run backend/migrations/supabase/077_morning_call_episodes.sql in Supabase SQL Editor to enable episode CRUD.",
            "Migration en attente : exécutez 077_morning_call_episodes.sql dans Supabase SQL Editor.",
          )}
        </div>
      ) : null}

      {loading ? (
        <p className="py-6 text-center text-xs text-zinc-500">{tri(locale, "A carregar episódios...", "Loading episodes...", "Chargement...")}</p>
      ) : items.length === 0 ? (
        <p className="py-6 text-center text-xs text-zinc-500">
          {tri(locale, "Nenhum episódio registado ainda.", "No episodes registered yet.", "Aucun épisode enregistré.")}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs">
            <thead>
              <tr className="border-b border-zinc-200 text-left text-[11px] font-semibold uppercase text-zinc-500">
                <th className="py-2 pr-3">EP.</th>
                <th className="py-2 pr-3">{tri(locale, "Título", "Title", "Titre")}</th>
                <th className="py-2 pr-3">{tri(locale, "Data", "Date", "Date")}</th>
                <th className="py-2 pr-3">{tri(locale, "Estado", "Status", "Statut")}</th>
                <th className="py-2 pr-3">YouTube</th>
                <th className="py-2 text-right">{tri(locale, "Acções", "Actions", "Actions")}</th>
              </tr>
            </thead>
            <tbody>
              {items.map((ep) => (
                <tr key={ep.id} className="border-b border-zinc-100">
                  <td className="py-2.5 pr-3 font-mono font-bold text-zinc-800">{ep.episode_number}</td>
                  <td className="py-2.5 pr-3 font-medium text-zinc-900">{ep.title}</td>
                  <td className="py-2.5 pr-3 font-mono text-zinc-600">{ep.air_date}</td>
                  <td className="py-2.5 pr-3">
                    <Badge variant={STATUS_BADGE[ep.status]}>{ep.status}</Badge>
                  </td>
                  <td className="py-2.5 pr-3 text-zinc-600">
                    {ep.youtube_video_id ? (
                      <span className="font-mono text-[11px] text-emerald-700">{ep.youtube_video_id}</span>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="py-2.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <Button size="sm" variant="outline" onClick={() => openEdit(ep)}>
                        <Pencil className="h-3.5 w-3.5" />
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void handleDelete(ep)}>
                        <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={
          editingId
            ? tri(locale, "Editar Episódio Morning Call", "Edit Morning Call Episode", "Modifier l'Épisode")
            : tri(locale, "Novo Episódio Morning Call", "New Morning Call Episode", "Nouvel Épisode")
        }
      >
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-2.5">
            <Input
              label={tri(locale, "Nº Episódio", "Episode #", "N° Épisode")}
              type="number"
              min={1}
              required
              value={String(form.episode_number)}
              onChange={(e) => setForm((f) => ({ ...f, episode_number: Number(e.target.value) }))}
            />
            <Input
              label={tri(locale, "Data de Emissão", "Air Date", "Date de Diffusion")}
              type="date"
              required
              value={form.air_date}
              onChange={(e) => setForm((f) => ({ ...f, air_date: e.target.value }))}
            />
          </div>
          <Input
            label={tri(locale, "Título", "Title", "Titre")}
            required
            value={form.title}
            onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
            placeholder="Análise Diária de Mercados, Câmbio e Dívida Pública"
          />
          <Textarea
            label={tri(locale, "Resumo / Notas da Sessão", "Summary / Session Notes", "Résumé")}
            rows={2}
            value={form.summary ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, summary: e.target.value }))}
          />
          <div className="grid grid-cols-2 gap-2.5">
            <Input
              label={tri(locale, "Duração (min)", "Duration (min)", "Durée (min)")}
              type="number"
              min={1}
              max={240}
              value={form.duration_minutes != null ? String(form.duration_minutes) : ""}
              onChange={(e) =>
                setForm((f) => ({ ...f, duration_minutes: e.target.value ? Number(e.target.value) : null }))
              }
            />
            <div className="flex flex-col gap-1">
              <label className="font-semibold text-zinc-700">{tri(locale, "Estado", "Status", "Statut")}</label>
              <select
                value={form.status}
                onChange={(e) => setForm((f) => ({ ...f, status: e.target.value as MorningCallEpisode["status"] }))}
                className="h-9 rounded-lg border border-zinc-300 bg-white px-2.5 text-xs"
              >
                <option value="draft">draft</option>
                <option value="scheduled">scheduled</option>
                <option value="live">live</option>
                <option value="published">published</option>
                <option value="archived">archived</option>
              </select>
            </div>
          </div>
          <Input
            label="YouTube URL (https://youtu.be/... ou /live/...)"
            type="url"
            value={form.youtube_url ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, youtube_url: e.target.value }))}
          />
          <Input
            label="LinkedIn Post URL (HTTPS)"
            type="url"
            value={form.linkedin_post_url ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, linkedin_post_url: e.target.value }))}
          />
          <Input
            label="Facebook Post URL (HTTPS)"
            type="url"
            value={form.facebook_post_url ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, facebook_post_url: e.target.value }))}
          />
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button type="button" size="sm" variant="outline" onClick={() => setModalOpen(false)}>
              {tri(locale, "Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" size="sm" loading={saving}>
              {tri(locale, "Guardar Episódio", "Save Episode", "Enregistrer")}
            </Button>
          </div>
        </form>
      </Modal>

      {confirmModalElement}
    </Card>
  );
}
