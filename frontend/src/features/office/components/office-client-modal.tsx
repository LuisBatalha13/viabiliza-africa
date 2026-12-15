"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { projectsApi } from "@/lib/api/projects-api";
import type { OfficeClientPayload } from "@/lib/api/office-api";
import type { OfficeClientCompany } from "@/lib/types/office";
import type { ProjectMetadata } from "@/lib/types/project";

interface ClientCompanyFormModalProps {
  open: boolean;
  onClose: () => void;
  editing: OfficeClientCompany | null;
  onSubmit: (payload: OfficeClientPayload) => Promise<void>;
  submitting: boolean;
}

const EMPTY_CLIENT: OfficeClientPayload = {
  company_name: "",
  company_tax_id: "",
  promoter_type: "private_corporate",
  sector: "industry",
  country: "AO",
  currency: "AOA",
  company_province: "",
  company_municipality: "",
  company_address: "",
  company_activity: "",
  company_phone: "",
  company_email: "",
  company_website: "",
  rep_full_name: "",
  rep_email: "",
  rep_id_number: "",
  rep_phone: "",
  rep_role: "",
  notes: "",
};

export function ClientCompanyFormModal({
  open,
  onClose,
  editing,
  onSubmit,
  submitting,
}: ClientCompanyFormModalProps) {
  const { t, locale } = useI18n();
  const [metadata, setMetadata] = useState<ProjectMetadata | null>(null);
  const [lookingUpNif, setLookingUpNif] = useState(false);
  const [form, setForm] = useState<OfficeClientPayload>(EMPTY_CLIENT);

  useEffect(() => {
    if (!open) return;
    void projectsApi.metadata(locale).then(setMetadata).catch(() => {});
  }, [open, locale]);

  useEffect(() => {
    if (editing) {
      setForm({
        company_name: editing.company_name,
        company_tax_id: editing.company_tax_id ?? "",
        promoter_type: editing.promoter_type || "private_corporate",
        sector: editing.sector ?? "industry",
        country: editing.country || "AO",
        currency: editing.currency || "AOA",
        company_province: editing.company_province ?? "",
        company_municipality: editing.company_municipality ?? "",
        company_address: editing.company_address ?? "",
        company_activity: editing.company_activity ?? "",
        company_phone: editing.company_phone ?? "",
        company_email: editing.company_email ?? "",
        company_website: editing.company_website ?? "",
        rep_full_name: editing.rep_full_name ?? "",
        rep_email: editing.rep_email ?? "",
        rep_id_number: editing.rep_id_number ?? "",
        rep_phone: editing.rep_phone ?? "",
        rep_role: editing.rep_role ?? "",
        notes: editing.notes ?? "",
      });
    } else {
      setForm(EMPTY_CLIENT);
    }
  }, [editing, open]);

  async function handleLookupNif() {
    const nif = (form.company_tax_id || "").trim();
    if (!nif) return;
    setLookingUpNif(true);
    try {
      const res = await projectsApi.lookupNif(nif);
      setForm((prev) => ({
        ...prev,
        company_name: res.company_name || prev.company_name,
        company_address: res.address || prev.company_address,
        company_activity: res.activity || prev.company_activity,
        company_province: res.province || prev.company_province,
        company_municipality: res.municipality || prev.company_municipality,
        company_phone: res.phone || prev.company_phone,
        company_email: res.email || prev.company_email,
      }));
      toast.success(
        tri(
          locale,
          "Dados AGT preenchidos com sucesso",
          "AGT company details loaded",
          "Données AGT chargées avec succès",
        ),
      );
    } catch {
      toast.error(
        tri(
          locale,
          "Consulta automática AGT indisponível para este NIF",
          "Tax ID lookup unavailable",
          "Recherche automatique AGT indisponible pour ce NIF",
        ),
      );
    } finally {
      setLookingUpNif(false);
    }
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={editing ? t("office.editClient") : t("office.addClient")}
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose} disabled={submitting}>
            {t("common.cancel")}
          </Button>
          <Button
            onClick={() => void onSubmit(form)}
            loading={submitting}
            disabled={!form.company_name.trim()}
          >
            {t("common.confirm")}
          </Button>
        </div>
      }
    >
      <div className="max-h-[70vh] space-y-4 overflow-y-auto pr-1">
        <div className="rounded-lg border border-zinc-200 bg-zinc-50/70 p-3 space-y-3">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#0B1F3A]">
            {tri(
              locale,
              "1. Dados da Empresa Promotora / Cliente",
              "1. Promoter Entity Details",
              "1. Données de l'Entreprise Promotrice / Client",
            )}
          </p>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <Input
                label={tri(locale, "Nome / Razão Social *", "Legal / Trade Name *", "Raison Sociale / Nom *")}
                placeholder={tri(
                  locale,
                  "Ex: Fazenda Sul Agropecuária, Lda",
                  "e.g. Southern Agro-Industries Ltd",
                  "Ex : Ferme du Sud SARL",
                )}
                value={form.company_name}
                onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {tri(locale, "NIF / Identificador Fiscal", "NIF / Tax ID", "NIF / Identifiant Fiscal")}
              </label>
              <div className="flex gap-1.5">
                <input
                  type="text"
                  placeholder="540..."
                  value={form.company_tax_id ?? ""}
                  onChange={(e) => setForm({ ...form, company_tax_id: e.target.value })}
                  className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-900 focus:border-[#0B1F3A] focus:outline-none"
                />
                {(form.country || "AO").toUpperCase() === "AO" ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void handleLookupNif()}
                    loading={lookingUpNif}
                    title={tri(locale, "Consultar NIF AGT", "Lookup AGT Tax ID", "Consulter NIF AGT")}
                  >
                    <Search className="h-3.5 w-3.5" />
                  </Button>
                ) : null}
              </div>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {tri(locale, "Perfil Institucional", "Promoter Type", "Profil Institutionnel")}
              </label>
              <select
                value={form.promoter_type || "private_corporate"}
                onChange={(e) => setForm({ ...form, promoter_type: e.target.value })}
                className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-900"
              >
                {(metadata?.promoter_types ?? [
                  {
                    value: "private_corporate",
                    label: tri(locale, "Empresa Privada", "Private Company", "Entreprise Privée"),
                  },
                  {
                    value: "government_public",
                    label: tri(locale, "Governo / Público", "Government / Public", "Gouvernement / Public"),
                  },
                  {
                    value: "ppp_concession",
                    label: tri(locale, "PPP / Concessão", "PPP / Concession", "PPP / Concession"),
                  },
                  {
                    value: "university_academic",
                    label: tri(locale, "Universidade / Ensino", "University / Academic", "Université / Enseignement"),
                  },
                  {
                    value: "ngo_dfi",
                    label: tri(locale, "ONG / Cooperativa / DFI", "NGO / Cooperative / DFI", "ONG / Coopérative / IFD"),
                  },
                ]).map((pt) => (
                  <option key={pt.value} value={pt.value}>
                    {tri(locale, pt.label, pt.label_en || pt.label, pt.label_fr || pt.label_en || pt.label)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {tri(locale, "Sector Principal", "Primary Sector", "Secteur Principal")}
              </label>
              <select
                value={form.sector || "industry"}
                onChange={(e) => setForm({ ...form, sector: e.target.value })}
                className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-900"
              >
                {(metadata?.sectors ?? [
                  { value: "agriculture", label: tri(locale, "Agricultura & Agroindústria", "Agriculture & Agro-industry", "Agriculture & Agro-industrie") },
                  { value: "industry", label: tri(locale, "Indústria & Transformação", "Industry & Manufacturing", "Industrie & Transformation") },
                  { value: "commerce", label: tri(locale, "Comércio & Serviços", "Commerce & Services", "Commerce & Services") },
                  { value: "energy", label: tri(locale, "Energia & Renováveis", "Energy & Renewables", "Énergie & Renouvelables") },
                  { value: "transport_logistics", label: tri(locale, "Transportes & Logística", "Transport & Logistics", "Transports & Logistique") },
                  { value: "tourism", label: tri(locale, "Turismo & Hotelaria", "Tourism & Hospitality", "Tourisme & Hôtellerie") },
                ]).map((sec) => (
                  <option key={sec.value} value={sec.value}>
                    {sec.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {tri(locale, "País", "Country", "Pays")}
                </label>
                <select
                  value={form.country || "AO"}
                  onChange={(e) => setForm({ ...form, country: e.target.value })}
                  className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2 text-xs text-zinc-900"
                >
                  {(metadata?.countries ?? [
                    { value: "AO", label: "Angola (AO)" },
                    { value: "MZ", label: tri(locale, "Moçambique (MZ)", "Mozambique (MZ)", "Mozambique (MZ)") },
                    { value: "ZA", label: tri(locale, "África do Sul (ZA)", "South Africa (ZA)", "Afrique du Sud (ZA)") },
                    { value: "NA", label: tri(locale, "Namíbia (NA)", "Namibia (NA)", "Namibie (NA)") },
                  ]).map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.value}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {tri(locale, "Moeda", "Currency", "Devise")}
                </label>
                <select
                  value={form.currency || "AOA"}
                  onChange={(e) => setForm({ ...form, currency: e.target.value })}
                  className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2 text-xs text-zinc-900"
                >
                  {(metadata?.currencies ?? [
                    { value: "AOA", label: "AOA" },
                    { value: "USD", label: "USD" },
                    { value: "EUR", label: "EUR" },
                    { value: "ZAR", label: "ZAR" },
                    { value: "NAD", label: "NAD" },
                    { value: "MZN", label: "MZN" },
                  ]).map((cur) => (
                    <option key={cur.value} value={cur.value}>
                      {cur.value}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={tri(locale, "Província / Estado", "Province / State", "Province / État")}
              placeholder="Ex: Luanda"
              value={form.company_province ?? ""}
              onChange={(e) => setForm({ ...form, company_province: e.target.value })}
            />
            <Input
              label={tri(locale, "Município / Cidade", "Municipality / City", "Municipalité / Ville")}
              placeholder="Ex: Viana"
              value={form.company_municipality ?? ""}
              onChange={(e) => setForm({ ...form, company_municipality: e.target.value })}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={tri(locale, "Email da Empresa", "Company Email", "E-mail de l'Entreprise")}
              value={form.company_email ?? ""}
              onChange={(e) => setForm({ ...form, company_email: e.target.value })}
            />
            <Input
              label={tri(locale, "Telefone da Empresa", "Company Phone", "Téléphone de l'Entreprise")}
              placeholder="923..."
              value={form.company_phone ?? ""}
              onChange={(e) => setForm({ ...form, company_phone: e.target.value })}
            />
          </div>
          <Input
            label={tri(locale, "Morada da Sede", "Headquarters Address", "Adresse du Siège")}
            value={form.company_address ?? ""}
            onChange={(e) => setForm({ ...form, company_address: e.target.value })}
          />
        </div>

        <div className="rounded-lg border border-zinc-200 bg-white p-3 space-y-3">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#0B1F3A]">
            {tri(
              locale,
              "2. Representante Legal (Pré-preenche Estudos)",
              "2. Legal Representative (Pre-fills New Studies)",
              "2. Représentant Légal (Pré-remplit les Études)",
            )}
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={tri(locale, "Nome do Representante", "Representative Name", "Nom du Représentant")}
              value={form.rep_full_name ?? ""}
              onChange={(e) => setForm({ ...form, rep_full_name: e.target.value })}
            />
            <Input
              label={tri(locale, "Cargo", "Role / Title", "Poste / Fonction")}
              placeholder={tri(locale, "Ex: Sócio-Gerente", "e.g. Managing Partner", "Ex : Associé-Gérant")}
              value={form.rep_role ?? ""}
              onChange={(e) => setForm({ ...form, rep_role: e.target.value })}
            />
            <Input
              label={tri(locale, "Email do Representante", "Representative Email", "E-mail du Représentant")}
              value={form.rep_email ?? ""}
              onChange={(e) => setForm({ ...form, rep_email: e.target.value })}
            />
            <Input
              label={tri(locale, "BI / Documento", "ID / BI Document", "Pièce d'Identité / BI")}
              placeholder="Ex: 006151112LA041"
              value={form.rep_id_number ?? ""}
              onChange={(e) => setForm({ ...form, rep_id_number: e.target.value })}
            />
            <Input
              label={tri(locale, "Contacto", "Representative Phone", "Téléphone")}
              value={form.rep_phone ?? ""}
              onChange={(e) => setForm({ ...form, rep_phone: e.target.value })}
            />
            <Input
              label={t("office.fieldNotes")}
              value={form.notes ?? ""}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
            />
          </div>
        </div>
      </div>
    </Modal>
  );
}
