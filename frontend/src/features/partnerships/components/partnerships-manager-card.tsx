"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import {
  Building2,
  Clock,
  Eye,
  EyeOff,
  FileDown,
  Handshake,
  Mail,
  Paperclip,
  Play,
  Plus,
  Trash2,
  XCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import {
  partnershipsApi,
  readFileAsDataUri,
  type InstitutionalPartnership,
  type PartnershipStatus,
  type PartnerType,
} from "@/lib/api/partnerships-api";
import { partnershipOutreachApi, type OutreachQueueItem } from "@/lib/api/investor-outreach-api";
import { PartnershipAttachmentsModal } from "@/features/partnerships/components/partnership-attachments-modal";

const PARTNER_TYPE_LABELS: Array<{ id: PartnerType; pt: string; en: string; fr: string }> = [
  { id: "professional_order", pt: "Ordem Profissional (OEA / OCPCA / OEAng)", en: "Professional Order / Body", fr: "Ordre Professionnel" },
  { id: "university", pt: "Universidade / Centro I&D", en: "University / Research Center", fr: "Université / Centre R&D" },
  { id: "bank", pt: "Banco Comercial / Fomento", en: "Commercial / Dev Bank", fr: "Banque Commerciale / Dév." },
  { id: "dfi", pt: "Instituição Multilateral (DFI)", en: "Multilateral Institution (DFI)", fr: "Institution Multilatérale (IFI)" },
  { id: "government", pt: "Governo / Ministério / Agência", en: "Government / Ministry", fr: "Gouvernement / Ministère" },
  { id: "association", pt: "Associação / Câmara Empresarial", en: "Association / Chamber", fr: "Association / Chambre" },
  { id: "enterprise", pt: "Grupo / Empresa Parceira", en: "Partner Enterprise", fr: "Entreprise Partenaire" },
  { id: "media", pt: "Media Partner", en: "Media Partner", fr: "Partenaire Média" },
  { id: "other", pt: "Outro", en: "Other", fr: "Autre" },
];

const STATUS_LABELS: Array<{ id: PartnershipStatus; pt: string; en: string; fr: string }> = [
  { id: "prospect", pt: "Prospecção", en: "Prospect", fr: "Prospection" },
  { id: "contacted", pt: "Em Contacto", en: "Contacted", fr: "Contacté" },
  { id: "proposal_sent", pt: "Ofício Enviado", en: "Proposal Sent", fr: "Courrier Envoyé" },
  { id: "negotiation", pt: "Em Negociação", en: "Negotiation", fr: "Négociation" },
  { id: "pilot_90d", pt: "Piloto 90 Dias", en: "90-Day Pilot", fr: "Pilote 90 Jours" },
  { id: "active_partner", pt: "Parceiro Activo", en: "Active Partner", fr: "Partenaire Actif" },
  { id: "suspended", pt: "Suspenso", en: "Suspended", fr: "Suspendu" },
];

export function PartnershipsManagerCard({
  mode,
  canEdit = true,
  onPublicFeedUpdated,
}: {
  mode: "admin" | "summit";
  canEdit?: boolean;
  onPublicFeedUpdated?: () => void;
}) {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [items, setItems] = useState<InstitutionalPartnership[]>([]);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);

  const [name, setName] = useState("");
  const [acronym, setAcronym] = useState("");
  const [partnerType, setPartnerType] = useState<PartnerType>("professional_order");
  const [programFocus, setProgramFocus] = useState("");
  const [country, setCountry] = useState("AO");
  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [tagline, setTagline] = useState("");
  const [status, setStatus] = useState<PartnershipStatus>("proposal_sent");
  const [showPublicFeed, setShowPublicFeed] = useState(true);
  const [logoUri, setLogoUri] = useState<string>("");
  const [notes, setNotes] = useState("");

  const [attTarget, setAttTarget] = useState<InstitutionalPartnership | null>(null);
  const [outreachBusyId, setOutreachBusyId] = useState<string | null>(null);
  const [scheduleTarget, setScheduleTarget] = useState<InstitutionalPartnership | null>(null);
  const [scheduleDateTime, setScheduleDateTime] = useState("");
  const [scheduleFollowupDays, setScheduleFollowupDays] = useState("5");
  const [scheduleNote, setScheduleNote] = useState("");
  const [queueItems, setQueueItems] = useState<OutreachQueueItem[]>([]);
  const [showQueue, setShowQueue] = useState(false);
  const [runningQueue, setRunningQueue] = useState(false);

  const loadQueue = useCallback(async () => {
    if (mode !== "admin") return;
    try {
      const res = await partnershipOutreachApi.listOutreachQueue();
      setQueueItems(res.items ?? []);
    } catch {
      // Silencioso caso migração ainda não executada
    }
  }, [mode]);

  useEffect(() => {
    if (mode === "admin") void loadQueue();
  }, [mode, loadQueue]);

  async function handleScheduleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!scheduleTarget || !scheduleDateTime) return;
    setOutreachBusyId(scheduleTarget.id);
    try {
      const iso = new Date(scheduleDateTime).toISOString();
      const res = await partnershipOutreachApi.scheduleOutreachEmail(scheduleTarget.id, {
        scheduled_for: iso,
        recipient_email: scheduleTarget.contact_email,
        custom_note: scheduleNote || undefined,
        auto_followup_days: scheduleFollowupDays ? Number(scheduleFollowupDays) : null,
      });
      toast.success(
        t3(
          `Ofício ${res.item.document_ref_code} agendado para ${new Date(iso).toLocaleString()}!`,
          `Letter ${res.item.document_ref_code} scheduled for ${new Date(iso).toLocaleString()}!`,
          `Courrier ${res.item.document_ref_code} programmé !`,
        ),
      );
      setScheduleTarget(null);
      setScheduleNote("");
      setShowQueue(true);
      await loadQueue();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao agendar email", "Error scheduling email", "Erreur"));
    } finally {
      setOutreachBusyId(null);
    }
  }

  async function handleCancelScheduled(logId: string) {
    try {
      await partnershipOutreachApi.cancelScheduledOutreach(logId);
      toast.success(t3("Agendamento cancelado.", "Scheduled email cancelled.", "Envoi annulé."));
      await loadQueue();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao cancelar agendamento.");
    }
  }

  async function handleRunDueNow() {
    setRunningQueue(true);
    try {
      const res = await partnershipOutreachApi.runDueOutreachNow();
      toast.success(
        t3(
          `Fila processada: ${res.sent} enviado(s), ${res.followups_sent} follow-up(s), ${res.failed} falha(s).`,
          `Queue processed: ${res.sent} sent, ${res.followups_sent} follow-up(s), ${res.failed} failed.`,
          `File traitée : ${res.sent} envoyé(s).`,
        ),
      );
      await loadQueue();
      await loadList();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao processar fila agendada.");
    } finally {
      setRunningQueue(false);
    }
  }

  async function handleDownloadOficio(item: InstitutionalPartnership) {
    setOutreachBusyId(item.id);
    try {
      const fn = await partnershipOutreachApi.downloadOficioPdf(item.id);
      toast.success(t3(`Ofício PDF gerado: ${fn}`, `Official PDF generated: ${fn}`, `Courrier PDF généré: ${fn}`));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao gerar Ofício PDF", "Error generating PDF", "Erreur PDF"));
    } finally {
      setOutreachBusyId(null);
    }
  }

  async function handleSendOutreachEmail(item: InstitutionalPartnership) {
    if (!item.contact_email || !item.contact_email.includes("@")) {
      toast.error(t3("Esta instituição não tem email de contacto válido.", "Missing valid contact email.", "Email de contact invalide."));
      return;
    }
    setOutreachBusyId(item.id);
    try {
      const res = await partnershipOutreachApi.sendOutreachEmail(item.id);
      toast.success(
        t3(
          `Ofício ${res.document_ref_code} enviado por email para ${res.recipient_email}!`,
          `Letter ${res.document_ref_code} emailed to ${res.recipient_email}!`,
          `Courrier ${res.document_ref_code} envoyé à ${res.recipient_email}!`
        )
      );
      await loadList();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao enviar email institucional", "Error sending email", "Erreur d'envoi"));
    } finally {
      setOutreachBusyId(null);
    }
  }

  const loadList = useCallback(async () => {
    setLoading(true);
    try {
      const res =
        mode === "summit"
          ? await partnershipsApi.summitListPartnerships()
          : await partnershipsApi.adminListPartnerships();
      setItems(res.items ?? []);
      setMigrationRequired(Boolean(res.migration_required));
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao carregar parcerias", "Error loading partnerships", "Erreur lors du chargement des partenariats"));
    } finally {
      setLoading(false);
    }
  }, [mode]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  async function handleLogoPick(file: File | null) {
    if (!file) {
      setLogoUri("");
      return;
    }
    if (file.size > 450 * 1024) {
      toast.error(t3("Logótipo deve ter no máximo 450 KB.", "Logo must be <= 450 KB.", "Logo max 450 Ko."));
      return;
    }
    setLogoUri(await readFileAsDataUri(file));
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        institution_name: name.trim(),
        acronym: acronym.trim() || undefined,
        partner_type: partnerType,
        program_focus: programFocus.trim() || undefined,
        country: country.trim().toUpperCase() || "AO",
        contact_name: contactName.trim() || undefined,
        contact_email: contactEmail.trim(),
        contact_phone: contactPhone.trim() || undefined,
        tagline: tagline.trim() || undefined,
        logo_data_uri: logoUri || undefined,
        status,
        show_in_public_feed: showPublicFeed,
        notes: notes.trim() || undefined,
      };
      if (mode === "summit") {
        await partnershipsApi.summitCreatePartnership(payload);
      } else {
        await partnershipsApi.adminCreatePartnership(payload);
      }
      toast.success(t3("Parceria institucional registada!", "Institutional partnership saved!", "Partenariat enregistré !"));
      setName("");
      setAcronym("");
      setProgramFocus("");
      setContactName("");
      setContactEmail("");
      setContactPhone("");
      setTagline("");
      setLogoUri("");
      setNotes("");
      setShowForm(false);
      await loadList();
      onPublicFeedUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao registar parceria", "Error saving partnership", "Erreur lors de l'enregistrement"));
    } finally {
      setSaving(false);
    }
  }

  async function handlePatch(id: string, patch: Partial<InstitutionalPartnership>) {
    try {
      if (mode === "summit") {
        await partnershipsApi.summitUpdatePartnership(id, patch);
      } else {
        await partnershipsApi.adminUpdatePartnership(id, patch);
      }
      toast.success(t3("Parceria actualizada!", "Partnership updated!", "Partenariat mis à jour !"));
      await loadList();
      onPublicFeedUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao actualizar", "Update failed", "Erreur lors de la mise à jour"));
    }
  }

  async function handleDelete(id: string) {
    if (mode !== "admin") return;
    try {
      await partnershipsApi.adminDeletePartnership(id);
      toast.success(t3("Parceria removida", "Partnership removed", "Partenariat supprimé"));
      await loadList();
      onPublicFeedUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao eliminar", "Delete failed", "Erreur lors de la suppression"));
    }
  }

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Handshake className="h-5 w-5 text-teal-700" />
          <div>
            <h3 className="text-base font-bold text-zinc-900">
              {t3(
                "Parcerias Institucionais, Ofícios & Feed Público",
                "Institutional Partnerships, Official Letters & Public Feed",
                "Partenariats Institutionnels, Courriers & Vitrine Publique",
              )}
            </h3>
            <p className="text-xs text-zinc-500">
              {t3(
                "Ordens Profissionais (OEA, OCPCA, OEAng), Universidades, Bancos e DFIs. As parcerias activas visíveis alimentam automaticamente o feed de publicidade.",
                "Professional Orders, Universities, Banks & DFIs. Active partnerships set to public appear automatically in the publicity feed.",
                "Ordres professionnels, universités, banques & IFI. Les partenaires actifs publiés apparaissent automatiquement dans la vitrine.",
              )}
            </p>
          </div>
        </div>
        {canEdit ? (
          <Button type="button" size="sm" onClick={() => setShowForm((v) => !v)}>
            <Plus className="h-3.5 w-3.5" />
            {t3("Nova Instituição / Parceria", "New Partnership", "Nouveau Partenariat")}
          </Button>
        ) : null}
      </div>

      {migrationRequired ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
          {t3(
            "Migração SQL pendente no Supabase: execute o ficheiro 065_institutional_partnerships_and_attachments.sql.",
            "Pending Supabase SQL migration: execute 065_institutional_partnerships_and_attachments.sql.",
            "Migration SQL requise : exécutez 065_institutional_partnerships_and_attachments.sql.",
          )}
        </div>
      ) : null}

      {showForm && canEdit ? (
        <form onSubmit={(e) => void handleCreate(e)} className="space-y-3 rounded-2xl border border-teal-200 bg-teal-50/40 p-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <Input
              label={t3("Nome da Instituição *", "Institution Name *", "Nom de l'Institution *")}
              placeholder="Ordem dos Economistas de Angola"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            <Input
              label={t3("Sigla / Acrónimo", "Acronym", "Sigle")}
              placeholder="OEA / OCPCA / OEAng / UAN"
              value={acronym}
              onChange={(e) => setAcronym(e.target.value)}
            />
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Tipo de Instituição *", "Institution Type *", "Type d'Institution *")}
              </label>
              <select
                value={partnerType}
                onChange={(e) => setPartnerType(e.target.value as PartnerType)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                {PARTNER_TYPE_LABELS.map((pt) => (
                  <option key={pt.id} value={pt.id}>
                    {t3(pt.pt, pt.en, pt.fr)}
                  </option>
                ))}
              </select>
            </div>
            <Input
              label={t3("Pessoa de Contacto", "Contact Person", "Personne de Contact")}
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
            />
            <Input
              label="E-mail *"
              type="email"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              required
            />
            <Input
              label={t3("Telefone / WhatsApp", "Phone", "Téléphone")}
              value={contactPhone}
              onChange={(e) => setContactPhone(e.target.value)}
            />
            <Input
              label={t3("Programa Conjunto", "Joint Program", "Programme Conjoint")}
              placeholder={t3(
                "Ex.: Certificação EAC / Selo OEAng / Academia",
                "E.g.: EAC Certification / OEAng Seal / Academy",
                "Ex. : Certification EAC / Label OEAng / Académie",
              )}
              value={programFocus}
              onChange={(e) => setProgramFocus(e.target.value)}
            />
            <Input
              label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")}
              value={country}
              onChange={(e) => setCountry(e.target.value)}
            />
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Estado da Parceria", "Status", "Statut")}
              </label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as PartnershipStatus)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                {STATUS_LABELS.map((st) => (
                  <option key={st.id} value={st.id}>
                    {t3(st.pt, st.en, st.fr)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={t3("Frase no Feed de Publicidade", "Publicity Feed Tagline", "Slogan Vitrine")}
              placeholder={t3(
                "Protocolo 3 Anos · Formação & Certificação Nacional",
                "3-Year Protocol · Training & National Certification",
                "Protocole 3 ans · Formation & Certification Nationale",
              )}
              value={tagline}
              onChange={(e) => setTagline(e.target.value)}
            />
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Logótipo Oficial (PNG/JPG/WEBP · máx. 450 KB)", "Official Logo (max 450 KB)", "Logo Officiel (max 450 Ko)")}
              </label>
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => void handleLogoPick(e.target.files?.[0] ?? null)}
                className="block w-full text-xs text-zinc-700 file:mr-2 file:rounded-lg file:border-0 file:bg-zinc-200 file:px-3 file:py-1.5 file:text-xs font-medium"
              />
            </div>
          </div>

          <Textarea
            label={t3("Notas de acompanhamento / ofícios", "Tracking notes", "Notes de suivi")}
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex items-center gap-2 text-xs font-medium text-zinc-700">
              <input
                type="checkbox"
                checked={showPublicFeed}
                onChange={(e) => setShowPublicFeed(e.target.checked)}
                className="rounded border-zinc-300"
              />
              {t3(
                "Exibir no Feed Público de Publicidade quando Piloto 90D / Activo",
                "Display in Public Publicity Feed when Pilot 90D / Active",
                "Afficher dans la Vitrine Publique dès Pilote 90J / Actif",
              )}
            </label>
            <Button type="submit" size="sm" loading={saving}>
              {t3("Guardar Instituição", "Save Partnership", "Enregistrer")}
            </Button>
          </div>
        </form>
      ) : null}

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-zinc-200 text-xs">
          <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
            <tr>
              <th className="px-3 py-2">{t3("Instituição", "Institution", "Institution")}</th>
              <th className="px-3 py-2">{t3("Programa & Tipo", "Program & Type", "Programme & Type")}</th>
              <th className="px-3 py-2">{t3("Estado", "Status", "Statut")}</th>
              <th className="px-3 py-2">{t3("Feed Público", "Public Feed", "Vitrine")}</th>
              <th className="px-3 py-2">{t3("Anexos & Acções", "Attachments & Actions", "Pièces & Actions")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100 bg-white">
            {loading ? (
              <tr>
                <td colSpan={5} className="px-3 py-5 text-center text-zinc-400">
                  {t3("A carregar parcerias...", "Loading...", "Chargement...")}
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-3 py-5 text-center text-zinc-400">
                  {t3("Ainda sem instituições registadas.", "No institutional partnerships registered yet.", "Aucun partenariat enregistré.")}
                </td>
              </tr>
            ) : (
              items.map((item) => {
                const statusMeta = STATUS_LABELS.find((x) => x.id === item.status);
                const isPublished =
                  item.show_in_public_feed &&
                  (item.status === "active_partner" || item.status === "pilot_90d");
                return (
                  <tr key={item.id}>
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-zinc-200 bg-zinc-50">
                          {item.logo_data_uri ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img src={item.logo_data_uri} alt={item.institution_name} className="h-full w-full object-contain p-0.5" />
                          ) : (
                            <Building2 className="h-4 w-4 text-zinc-500" />
                          )}
                        </div>
                        <div>
                          <p className="font-semibold text-zinc-900">
                            {item.institution_name} {item.acronym ? `(${item.acronym})` : ""}
                          </p>
                          <p className="text-[11px] text-zinc-500">
                            {item.contact_name || "—"} · {item.contact_email} ({item.country})
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <Badge variant="default">{item.partner_type}</Badge>
                      <p className="mt-1 text-[11px] text-zinc-600">{item.program_focus || "—"}</p>
                    </td>
                    <td className="px-3 py-2.5">
                      {canEdit ? (
                        <select
                          value={item.status}
                          onChange={(e) => void handlePatch(item.id, { status: e.target.value as PartnershipStatus })}
                          className="rounded-lg border border-zinc-200 bg-white px-2 py-1 text-[11px]"
                        >
                          {STATUS_LABELS.map((st) => (
                            <option key={st.id} value={st.id}>
                              {t3(st.pt, st.en, st.fr)}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <Badge variant={isPublished ? "success" : "info"}>
                          {statusMeta ? t3(statusMeta.pt, statusMeta.en, statusMeta.fr) : item.status}
                        </Badge>
                      )}
                    </td>
                    <td className="px-3 py-2.5">
                      <button
                        type="button"
                        disabled={!canEdit}
                        onClick={() => void handlePatch(item.id, { show_in_public_feed: !item.show_in_public_feed })}
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                          isPublished
                            ? "bg-emerald-100 text-emerald-800"
                            : item.show_in_public_feed
                              ? "bg-amber-100 text-amber-800"
                              : "bg-zinc-100 text-zinc-600"
                        }`}
                      >
                        {item.show_in_public_feed ? <Eye className="h-3 w-3" /> : <EyeOff className="h-3 w-3" />}
                        {isPublished
                          ? t3("No Feed", "Live", "Publié")
                          : item.show_in_public_feed
                            ? t3("Aguarda Activar", "Pending Active", "En attente")
                            : t3("Oculto", "Hidden", "Masqué")}
                      </button>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {mode === "admin" && canEdit ? (
                          <>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={outreachBusyId === item.id}
                              onClick={() => void handleDownloadOficio(item)}
                              title={t3("Gerar Ofício PDF Timbrado com Políticas Institucionais", "Generate Official Letterhead PDF", "Générer Courrier PDF")}
                            >
                              <FileDown className="h-3 w-3 text-emerald-700" />
                              {t3("Ofício PDF", "Letter PDF", "PDF")}
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={outreachBusyId === item.id || !item.contact_email}
                              onClick={() => void handleSendOutreachEmail(item)}
                              title={t3("Enviar Ofício PDF por Email SMTP", "Send Official Letter via Email", "Envoyer par Email")}
                            >
                              <Mail className="h-3 w-3 text-sky-700" />
                              {t3("Enviar Email", "Send Email", "Email")}
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              disabled={outreachBusyId === item.id || !item.contact_email}
                              onClick={() => {
                                setScheduleTarget(item);
                                const d = new Date(Date.now() + 24 * 3600 * 1000);
                                setScheduleDateTime(d.toISOString().slice(0, 16));
                              }}
                              title={t3("Agendar envio automático por data/hora + follow-up", "Schedule automatic email dispatch", "Programmer l'envoi")}
                            >
                              <Clock className="h-3 w-3 text-amber-600" />
                              {t3("Agendar", "Schedule", "Planifier")}
                            </Button>
                          </>
                        ) : null}
                        <Button type="button" size="sm" variant="outline" onClick={() => setAttTarget(item)}>
                          <Paperclip className="h-3 w-3" />
                          {t3("Anexos", "Docs", "Pièces")} ({item.attachments_count ?? 0})
                        </Button>
                        {mode === "admin" && canEdit ? (
                          <Button type="button" size="sm" variant="ghost" onClick={() => void handleDelete(item.id)}>
                            <Trash2 className="h-3 w-3 text-rose-600" />
                          </Button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {mode === "admin" && scheduleTarget ? (
        <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50/70 p-4">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-xs font-bold text-amber-950">
              <Clock className="mr-1.5 inline h-3.5 w-3.5" />
              {t3("Agendar Envio Automático (Ofício PDF + Email) — ", "Schedule Automatic Outreach — ", "Programmer l'envoi — ")}
              {scheduleTarget.institution_name} ({scheduleTarget.contact_email})
            </p>
            <Button type="button" size="sm" variant="ghost" onClick={() => setScheduleTarget(null)}>
              <XCircle className="h-4 w-4" />
            </Button>
          </div>
          <form onSubmit={handleScheduleSubmit} className="grid gap-3 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-zinc-700">
                {t3("Data e Hora do Disparo", "Dispatch Date & Time", "Date et heure")}
              </label>
              <Input
                type="datetime-local"
                required
                value={scheduleDateTime}
                onChange={(e) => setScheduleDateTime(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-zinc-700">
                {t3("Follow-up Automático (dias, opcional)", "Auto Follow-Up (days)", "Relance auto (jours)")}
              </label>
              <Input
                type="number"
                min="0"
                max="60"
                placeholder="5"
                value={scheduleFollowupDays}
                onChange={(e) => setScheduleFollowupDays(e.target.value)}
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-zinc-700">
                {t3("Nota específica da reunião", "Custom meeting note", "Note spécifique")}
              </label>
              <Input
                placeholder="Ex.: Propomos terça-feira às 10h00 em Luanda"
                value={scheduleNote}
                onChange={(e) => setScheduleNote(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-2 md:col-span-3">
              <Button type="submit" size="sm" variant="primary" disabled={outreachBusyId === scheduleTarget.id}>
                <Clock className="mr-1.5 h-3.5 w-3.5" />
                {t3("Confirmar Agendamento Automático", "Confirm Scheduled Send", "Confirmer")}
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setScheduleTarget(null)}>
                {t3("Cancelar", "Cancel", "Annuler")}
              </Button>
            </div>
          </form>
        </div>
      ) : null}

      {mode === "admin" ? (
        <div className="mt-4 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setShowQueue((s) => !s)}
              className="text-xs font-semibold text-zinc-800 hover:text-emerald-700"
            >
              <Clock className="mr-1.5 inline h-3.5 w-3.5 text-emerald-700" />
              {t3("Fila de Emails Programados & Enviados", "Scheduled & Sent Outreach Queue", "File des Envois Programmés")} ({queueItems.length})
            </button>
            <Button type="button" size="sm" variant="outline" disabled={runningQueue} onClick={() => void handleRunDueNow()}>
              <Play className="mr-1 h-3 w-3 text-emerald-700" />
              {runningQueue ? t3("A processar...", "Running...", "En cours...") : t3("Processar Vencidos Agora", "Run Due Now", "Exécuter")}
            </Button>
          </div>
          {showQueue && queueItems.length > 0 ? (
            <div className="mt-3 space-y-1.5 text-xs">
              {queueItems.slice(0, 15).map((q) => (
                <div key={q.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200 bg-white px-3 py-2">
                  <div>
                    <span className="font-semibold text-zinc-900">{q.institution_acronym}</span> ·{" "}
                    <span className="text-zinc-600">{q.recipient_email || "—"}</span> ·{" "}
                    <span className="font-mono text-[11px] text-zinc-500">{q.document_ref_code}</span>
                    {q.scheduled_for ? (
                      <span className="ml-2 text-[11px] text-amber-700">
                        Agendado: {new Date(q.scheduled_for).toLocaleString()}
                      </span>
                    ) : null}
                    {q.auto_followup_days ? (
                      <span className="ml-2 text-[11px] text-sky-700">
                        Follow-up: +{q.auto_followup_days}d {q.followup_sent_at ? "(enviado)" : ""}
                      </span>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={q.status === "sent" ? "success" : q.status === "scheduled" ? "warning" : q.status === "failed" ? "danger" : "default"}>
                      {q.status}
                    </Badge>
                    {q.status === "scheduled" && canEdit ? (
                      <Button type="button" size="sm" variant="ghost" onClick={() => void handleCancelScheduled(q.id)}>
                        <XCircle className="h-3.5 w-3.5 text-rose-600" />
                      </Button>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      <PartnershipAttachmentsModal
        open={Boolean(attTarget)}
        onClose={() => setAttTarget(null)}
        entityLabel={attTarget?.institution_name || ""}
        partnershipId={attTarget?.id}
        mode={mode}
        onChanged={() => void loadList()}
      />
    </Card>
  );
}
