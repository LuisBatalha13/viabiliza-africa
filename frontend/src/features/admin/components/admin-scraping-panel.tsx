"use client";

import { useCallback, useEffect, useState } from "react";
import { History, Pencil, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useConfirmDialog } from "@/components/ui/confirm-modal";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { AdminPriceObservatoryPanel } from "@/features/admin/components/admin-price-observatory-panel";
import { adminApi } from "@/lib/api/admin-api";
import { ApiError } from "@/lib/api/http-client";
import type { ScrapingSource } from "@/lib/types/admin";
import { cn } from "@/lib/utils/cn";
import { formatDateTime } from "@/lib/utils/format";

export function AdminScrapingPanel() {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);
  const { confirmAction, confirmModalElement } = useConfirmDialog();
  const [items, setItems] = useState<ScrapingSource[]>([]);
  const [logs, setLogs] = useState<Array<{ action?: string; created_at: string; entity_type?: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [editItem, setEditItem] = useState<ScrapingSource | null>(null);
  const [form, setForm] = useState({ code: "", name: "", base_url: "", country: "AO" });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [srcRes, auditRes] = await Promise.all([
        adminApi.listScrapingSources(),
        adminApi.auditTrail({ limit: 30, action: "scraping_completed" }),
      ]);
      setItems(srcRes.items ?? []);
      setLogs(auditRes.items ?? []);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao carregar", "Failed to load", "Échec du chargement"));
    } finally {
      setLoading(false);
    }
  }, [t3]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCreate() {
    try {
      await adminApi.createScrapingSource(form);
      toast.success(t3("Fonte criada", "Source created", "Source créée"));
      setOpen(false);
      setForm({ code: "", name: "", base_url: "", country: "AO" });
      void load();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao criar", "Create failed", "Échec de la création"));
    }
  }

  async function handleUpdate() {
    if (!editItem) return;
    try {
      await adminApi.updateScrapingSource(editItem.id, form);
      toast.success(t3("Actualizado", "Updated", "Mis à jour"));
      setEditItem(null);
      void load();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha", "Update failed", "Échec de la mise à jour"));
    }
  }

  async function handleDelete(id: string) {
    const confirmed = await confirmAction({
      message: t3("Remover fonte?", "Delete source?", "Supprimer la source ?"),
      danger: true,
    });
    if (!confirmed) return;
    try {
      await adminApi.deleteScrapingSource(id);
      toast.success(t3("Removida", "Deleted", "Supprimée"));
      void load();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao remover", "Delete failed", "Échec de la suppression"));
    }
  }

  if (loading) return <PageLoader message={t3("A carregar...", "Loading...", "Chargement...")} />;

  return (
    <div className="space-y-6">
      <AdminPriceObservatoryPanel />
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">{t3("Fontes de scraping", "Scraping sources", "Sources de scraping")}</h2>
        <Button size="sm" onClick={() => setOpen(true)}>
          <Plus className="h-4 w-4" />
          {t3("Adicionar fonte", "Add source", "Ajouter une source")}
        </Button>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {items.map((src) => (
          <Card key={src.id} className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold">{src.name}</h3>
                <p className="text-xs text-zinc-500">{src.code} · {src.country}</p>
                <p className="mt-1 truncate text-sm text-teal-700">{src.base_url}</p>
              </div>
              <span className={cn("rounded-full px-2 py-0.5 text-xs font-semibold", src.is_active ? "bg-emerald-100 text-emerald-700" : "bg-zinc-200")}>
                {src.is_active ? t3("Activa", "Active", "Active") : t3("Inactivo", "Inactive", "Inactive")}
              </span>
            </div>
            <div className="mt-3 flex gap-2">
              <Button size="sm" variant="outline" onClick={() => { setEditItem(src); setForm({ code: src.code, name: src.name, base_url: src.base_url, country: src.country }); }}>
                <Pencil className="h-3.5 w-3.5" />
              </Button>
              <Button size="sm" variant="outline" onClick={() => void handleDelete(src.id)}>
                <Trash2 className="h-3.5 w-3.5 text-rose-600" />
              </Button>
            </div>
          </Card>
        ))}
      </div>

      <Card className="p-4">
        <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-zinc-800">
          <History className="h-4 w-4" />
          {t3("Actividade recente de scraping", "Recent scraping activity", "Activité récente de scraping")}
        </h3>
        {logs.length === 0 ? (
          <p className="text-sm text-zinc-500">{t3("Sem registos", "No logs yet", "Aucun journal pour le moment")}</p>
        ) : (
          <ul className="divide-y divide-zinc-100 text-sm">
            {logs.map((log) => (
              <li key={log.created_at + (log.action ?? "")} className="flex justify-between py-2">
                <span className="font-medium text-zinc-700">{log.action ?? "scraping"}</span>
                <span className="text-xs text-zinc-400">{formatDateTime(log.created_at, intlLocale)}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title={t3("Nova fonte", "New source", "Nouvelle source")} footer={<Button onClick={() => void handleCreate()}>{t3("Criar", "Create", "Créer")}</Button>}>
        <div className="space-y-3">
          <Input label={t3("Código", "Code", "Code")} value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="takealot_za" />
          <Input label={t3("Nome", "Name", "Nom")} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Takealot South Africa" />
          <Input label="URL" value={form.base_url} onChange={(e) => setForm({ ...form, base_url: e.target.value })} placeholder="https://www.takealot.com" />
          <Input label={t3("País ISO (AO, ZA, MZ, SADC)", "Country ISO (AO, ZA, MZ, SADC)", "Pays ISO (AO, ZA, MZ, SADC)")} value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value.toUpperCase() })} maxLength={5} />
        </div>
      </Modal>

      <Modal open={!!editItem} onClose={() => setEditItem(null)} title={t3("Editar fonte", "Edit source", "Modifier la source")} footer={<Button onClick={() => void handleUpdate()}>{t3("Guardar", "Save", "Enregistrer")}</Button>}>
        <div className="space-y-3">
          <Input label={t3("Nome", "Name", "Nom")} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Input label="URL" value={form.base_url} onChange={(e) => setForm({ ...form, base_url: e.target.value })} />
          <Input label={t3("País ISO (AO, ZA, MZ, SADC)", "Country ISO (AO, ZA, MZ, SADC)", "Pays ISO (AO, ZA, MZ, SADC)")} value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value.toUpperCase() })} maxLength={5} />
        </div>
      </Modal>
      {confirmModalElement}
    </div>
  );
}
