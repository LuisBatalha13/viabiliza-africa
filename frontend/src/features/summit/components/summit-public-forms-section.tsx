"use client";

import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Award, CheckCircle2, FolderKanban, Handshake, UserCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import {
  summitApi,
  type SummitProjectSubmission,
  type SummitRegistration,
  type SummitSponsor,
} from "@/lib/api/summit-api";
import { ApiError } from "@/lib/api/http-client";
import {
  partnershipsApi,
  readFileAsDataUri,
  type InstitutionalPartnership,
  type PartnerType,
} from "@/lib/api/partnerships-api";

export type SummitPublicTab = "delegate" | "project" | "sponsor" | "partnerships";

interface SummitPublicFormsSectionProps {
  locale: AppLocale;
  intlLocale: string;
  publicTab: SummitPublicTab;
  onPublicTabChange: (tab: SummitPublicTab) => void;
  charter: Awaited<ReturnType<typeof summitApi.charter>> | null;
  onSubmitted: () => Promise<void>;
}

export function SummitPublicFormsSection({
  locale,
  intlLocale,
  publicTab,
  onPublicTabChange,
  charter,
  onSubmitted,
}: SummitPublicFormsSectionProps) {
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [publicBusy, setPublicBusy] = useState(false);

  // Delegate form
  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regOrg, setRegOrg] = useState("");
  const [regCountry, setRegCountry] = useState("AO");
  const [regCat, setRegCat] = useState("enterprise");
  const [regPass, setRegPass] = useState("delegate_paid");
  const [regTrack, setRegTrack] = useState("track_1");
  const [regResult, setRegResult] = useState<SummitRegistration | null>(null);

  // Project submission form
  const [prjTitle, setPrjTitle] = useState("");
  const [prjPromoter, setPrjPromoter] = useState("");
  const [prjEmail, setPrjEmail] = useState("");
  const [prjOrg, setPrjOrg] = useState("");
  const [prjCountry, setPrjCountry] = useState("AO");
  const [prjTrack, setPrjTrack] = useState("track_3");
  const [prjCapex, setPrjCapex] = useState("5000000");
  const [prjJobs, setPrjJobs] = useState("120");
  const [prjSummary, setPrjSummary] = useState("");
  const [prjResult, setPrjResult] = useState<SummitProjectSubmission | null>(null);

  // Sponsor form
  const [spOrg, setSpOrg] = useState("");
  const [spContact, setSpContact] = useState("");
  const [spEmail, setSpEmail] = useState("");
  const [spCountry, setSpCountry] = useState("AO");
  const [spTier, setSpTier] = useState("gold");
  const [spNotes, setSpNotes] = useState("");
  const [spResult, setSpResult] = useState<SummitSponsor | null>(null);

  // Institutional partnerships form
  const [ptName, setPtName] = useState("");
  const [ptAcronym, setPtAcronym] = useState("");
  const [ptType, setPtType] = useState<PartnerType>("professional_order");
  const [ptProgram, setPtProgram] = useState("EAC / CCI / Selo Técnico-Económico / Academia");
  const [ptContact, setPtContact] = useState("");
  const [ptEmail, setPtEmail] = useState("");
  const [ptPhone, setPtPhone] = useState("");
  const [ptCountry, setPtCountry] = useState("AO");
  const [ptNotes, setPtNotes] = useState("");
  const [ptLogoUri, setPtLogoUri] = useState("");
  const [ptDocFile, setPtDocFile] = useState<File | null>(null);
  const [ptResult, setPtResult] = useState<InstitutionalPartnership | null>(null);

  async function handlePublicDelegateSubmit(e: FormEvent) {
    e.preventDefault();
    setPublicBusy(true);
    try {
      const res = await summitApi.publicRegister({
        full_name: regName.trim(),
        email: regEmail.trim(),
        organization: regOrg.trim() || undefined,
        country: regCountry.trim().toUpperCase() || "AO",
        stakeholder_category: regCat,
        pass_type: regPass,
        summit_track: regTrack,
        preferred_language: locale,
      });
      setRegResult(res.item);
      toast.success(t3(`Credencial gerada: ${res.item.badge_code}`, `Credential issued: ${res.item.badge_code}`, `Badge généré : ${res.item.badge_code}`));
      void onSubmitted();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro na inscrição", "Registration error", "Erreur d'inscription"));
    } finally {
      setPublicBusy(false);
    }
  }

  async function handlePublicProjectSubmit(e: FormEvent) {
    e.preventDefault();
    setPublicBusy(true);
    try {
      const res = await summitApi.publicSubmitProject({
        project_title: prjTitle.trim(),
        promoter_name: prjPromoter.trim(),
        promoter_email: prjEmail.trim(),
        organization: prjOrg.trim() || undefined,
        country: prjCountry.trim().toUpperCase() || "AO",
        summit_track: prjTrack,
        capex_usd: Number(prjCapex) || 0,
        jobs_estimated: Number(prjJobs) || 0,
        summary_description: prjSummary.trim() || undefined,
      });
      setPrjResult(res.item);
      toast.success(t3(`Projecto submetido: ${res.item.submission_code}`, `Project submitted: ${res.item.submission_code}`, `Projet soumis : ${res.item.submission_code}`));
      void onSubmitted();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao submeter projecto", "Submission failed", "Échec de soumission"));
    } finally {
      setPublicBusy(false);
    }
  }

  async function handlePublicSponsorSubmit(e: FormEvent) {
    e.preventDefault();
    setPublicBusy(true);
    try {
      const res = await summitApi.publicApplySponsor({
        organization_name: spOrg.trim(),
        contact_name: spContact.trim() || undefined,
        contact_email: spEmail.trim(),
        country: spCountry.trim().toUpperCase() || "AO",
        tier: spTier,
        notes: spNotes.trim() || undefined,
      });
      setSpResult(res.item);
      toast.success(t3("Proposta de patrocínio/stand registada!", "Sponsor/exhibitor application received!", "Demande de sponsoring enregistrée !"));
      void onSubmitted();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao enviar candidatura", "Failed to apply", "Échec d'envoi"));
    } finally {
      setPublicBusy(false);
    }
  }

  async function handlePublicPartnershipSubmit(e: FormEvent) {
    e.preventDefault();
    if (ptDocFile && ptDocFile.size > 2 * 1024 * 1024) {
      toast.error(t3("O anexo PDF/DOCX excede o limite de 2 MB.", "Attachment exceeds 2 MB limit.", "La pièce jointe dépasse 2 Mo."));
      return;
    }
    setPublicBusy(true);
    try {
      const attachment = ptDocFile
        ? {
            document_type: "proposal" as const,
            title: `Proposta / Ofício — ${ptName.trim()}`,
            file_name: ptDocFile.name,
            mime_type: ptDocFile.type || undefined,
            file_data_b64: await readFileAsDataUri(ptDocFile),
          }
        : undefined;
      const res = await partnershipsApi.summitPublicApply({
        institution_name: ptName.trim(),
        acronym: ptAcronym.trim() || undefined,
        partner_type: ptType,
        program_focus: ptProgram.trim() || undefined,
        contact_name: ptContact.trim() || undefined,
        contact_email: ptEmail.trim(),
        contact_phone: ptPhone.trim() || undefined,
        country: ptCountry.trim().toUpperCase() || "AO",
        logo_data_uri: ptLogoUri || undefined,
        notes: ptNotes.trim() || undefined,
        attachment,
      });
      setPtResult(res.item);
      setPtDocFile(null);
      setPtLogoUri("");
      toast.success(t3("Proposta de Parceria Institucional registada!", "Institutional partnership request submitted!", "Demande de partenariat enregistrée !"));
      void onSubmitted();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao submeter parceria", "Submission failed", "Échec d'envoi"));
    } finally {
      setPublicBusy(false);
    }
  }

  return (
    <div id="parcerias" className="lg:col-span-7">
      <Card className="space-y-5">
        <div className="flex flex-wrap gap-2 border-b border-zinc-100 pb-3">
          {[
            { id: "delegate", icon: UserCheck, pt: "1. Inscrever Delegado", en: "1. Register Delegate", fr: "1. Inscription Délégué" },
            { id: "project", icon: FolderKanban, pt: "2. Submeter Projecto", en: "2. Submit Project", fr: "2. Soumettre un Projet" },
            { id: "sponsor", icon: Award, pt: "3. Patrocinador / Stand", en: "3. Sponsor / Stand", fr: "3. Sponsor / Stand" },
            { id: "partnerships", icon: Handshake, pt: "4. Parcerias Institucionais", en: "4. Institutional Partnerships", fr: "4. Partenariats Institutionnels" },
          ].map((tb) => {
            const Icon = tb.icon;
            return (
              <button
                key={tb.id}
                type="button"
                onClick={() => onPublicTabChange(tb.id as SummitPublicTab)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  publicTab === tb.id
                    ? "bg-[#07162c] text-white shadow-xs"
                    : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {t3(tb.pt, tb.en, tb.fr)}
              </button>
            );
          })}
        </div>

        {publicTab === "delegate" ? (
          regResult ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 text-center space-y-2">
              <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-700" />
              <h3 className="text-base font-bold text-emerald-950">
                {t3("Inscrição Summit 2028 Registada!", "Summit 2028 Registration Received!", "Inscription Enregistrée !")}
              </h3>
              <p className="text-sm font-mono font-bold text-emerald-800">{regResult.badge_code}</p>
              <p className="text-xs text-emerald-800">
                {regResult.full_name} · {regResult.country} · Fee: USD {regResult.fee_usd} ({regResult.payment_status})
              </p>
              <Button type="button" size="sm" variant="outline" onClick={() => setRegResult(null)}>
                {t3("Nova Inscrição", "Register Another", "Nouvelle Inscription")}
              </Button>
            </div>
          ) : (
            <form onSubmit={(e) => void handlePublicDelegateSubmit(e)} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input label={t3("Nome completo *", "Full name *", "Nom complet *")} value={regName} onChange={(e) => setRegName(e.target.value)} required />
                <Input label="E-mail *" type="email" value={regEmail} onChange={(e) => setRegEmail(e.target.value)} required />
                <Input label={t3("Instituição / Empresa", "Organization", "Organisation")} value={regOrg} onChange={(e) => setRegOrg(e.target.value)} />
                <Input label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")} value={regCountry} onChange={(e) => setRegCountry(e.target.value)} />
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Categoria", "Category", "Catégorie")}</label>
                  <select value={regCat} onChange={(e) => setRegCat(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs">
                    <option value="enterprise">{t3("Empresa / Empreendedor", "Enterprise / Entrepreneur", "Entreprise / Entrepreneur")}</option>
                    <option value="investor">{t3("Investidor / VC / Fundo", "Investor / VC / Fund", "Investisseur / VC / Fonds")}</option>
                    <option value="bank">{t3("Banco Comercial", "Commercial Bank", "Banque Commerciale")}</option>
                    <option value="dfi">{t3("Instituição Multilateral (DFI)", "Multilateral Institution (DFI)", "Institution Multilatérale (IFI)")}</option>
                    <option value="government">{t3("Governo / Ministério / Agência", "Government / Ministry / Agency", "Gouvernement / Ministère / Agence")}</option>
                    <option value="university">{t3("Universidade / Centro I&D", "University / Research Center", "Université / Centre R&D")}</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Tipo de Passe", "Pass Type", "Type de Pass")}</label>
                  <select value={regPass} onChange={(e) => setRegPass(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs">
                    <option value="delegate_paid">{t3("Delegado Empresarial (USD 150)", "Corporate Delegate (USD 150)", "Délégué Entreprise (USD 150)")}</option>
                    <option value="institutional_complimentary">{t3("Delegação Institucional / Governo / Univ. (Isento)", "Institutional / Govt / Univ. Delegation (Waived)", "Délégation Inst. / Gouv. / Univ. (Exonéré)")}</option>
                    <option value="speaker_vip">{t3("Orador / Convidado VIP", "Speaker / VIP Guest", "Intervenant / Invité VIP")}</option>
                    <option value="exhibitor">{t3("Expositor Stand (USD 1.000)", "Exhibition Stand (USD 1,000)", "Exposant Stand (USD 1 000)")}</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {t3("Track Estratégico Principal", "Primary Strategic Track", "Axe Stratégique Principal")}
                </label>
                <select value={regTrack} onChange={(e) => setRegTrack(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs">
                  <option value="track_1">Track 1 — Africa Investment &amp; Project Preparation</option>
                  <option value="track_2">Track 2 — Infrastructure &amp; Regional Corridors</option>
                  <option value="track_3">Track 3 — Value Chains &amp; Industrialisation</option>
                  <option value="track_4">Track 4 — African Innovation &amp; Commercialisation</option>
                </select>
              </div>
              <Button type="submit" loading={publicBusy}>
                {t3("Emitir Credencial Summit 2028", "Submit Delegate Registration", "Valider l'Inscription")}
              </Button>
            </form>
          )
        ) : null}

        {publicTab === "project" ? (
          prjResult ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 text-center space-y-2">
              <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-700" />
              <h3 className="text-base font-bold text-emerald-950">
                {t3("Projecto Submetido ao Comité Técnico!", "Project Submitted to Technical Committee!", "Projet Soumis au Comité Technique !")}
              </h3>
              <p className="text-sm font-mono font-bold text-emerald-800">{prjResult.submission_code}</p>
              <p className="text-xs text-emerald-800">
                {prjResult.project_title} · {t3("Fase: 1. Identificação · Taxa isenta para triagem preliminar", "Phase: 1. Identification · Preliminary screening fee waived", "Phase : 1. Identification · Tri préliminaire exonéré")}
              </p>
              <Button type="button" size="sm" variant="outline" onClick={() => setPrjResult(null)}>
                {t3("Submeter Outro Projecto", "Submit Another Project", "Soumettre un Autre Projet")}
              </Button>
            </div>
          ) : (
            <form onSubmit={(e) => void handlePublicProjectSubmit(e)} className="space-y-3">
              <Input label={t3("Título do Projecto *", "Project Title *", "Titre du Projet *")} value={prjTitle} onChange={(e) => setPrjTitle(e.target.value)} required />
              <div className="grid gap-3 sm:grid-cols-2">
                <Input label={t3("Promotor / Responsável *", "Promoter Name *", "Promoteur *")} value={prjPromoter} onChange={(e) => setPrjPromoter(e.target.value)} required />
                <Input label="E-mail *" type="email" value={prjEmail} onChange={(e) => setPrjEmail(e.target.value)} required />
                <Input label={t3("Empresa / Entidade", "Company / SPV", "Société")} value={prjOrg} onChange={(e) => setPrjOrg(e.target.value)} />
                <Input label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")} value={prjCountry} onChange={(e) => setPrjCountry(e.target.value)} />
                <Input label={t3("CAPEX Estimado (USD)", "Estimated CAPEX (USD)", "CAPEX Estimé (USD)")} type="number" value={prjCapex} onChange={(e) => setPrjCapex(e.target.value)} />
                <Input label={t3("Empregos Directos Est.", "Est. Direct Jobs", "Emplois Directs Est.")} type="number" value={prjJobs} onChange={(e) => setPrjJobs(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Track do Summit", "Summit Track", "Axe du Sommet")}</label>
                <select value={prjTrack} onChange={(e) => setPrjTrack(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs">
                  <option value="track_1">{t3("Track 1 — Project Finance / PPP", "Track 1 — Project Finance / PPP", "Track 1 — Financement de Projet / PPP")}</option>
                  <option value="track_2">{t3("Track 2 — Infraestruturas & Corredores", "Track 2 — Infrastructure & Corridors", "Track 2 — Infrastructures & Corridors")}</option>
                  <option value="track_3">{t3("Track 3 — Agroindústria / Cadeias de Valor", "Track 3 — Agro-industry & Value Chains", "Track 3 — Agro-industrie & Chaînes de Valeur")}</option>
                  <option value="track_4">{t3("Track 4 — Inovação / Fintech / Startups", "Track 4 — Innovation / Fintech / Startups", "Track 4 — Innovation / Fintech / Startups")}</option>
                </select>
              </div>
              <Textarea label={t3("Resumo executivo do investimento", "Executive summary", "Résumé exécutif")} rows={3} value={prjSummary} onChange={(e) => setPrjSummary(e.target.value)} />
              <Button type="submit" loading={publicBusy}>
                {t3("Submeter ao Comité de Investimento", "Submit to Investment Committee", "Soumettre au Comité")}
              </Button>
            </form>
          )
        ) : null}

        {publicTab === "sponsor" ? (
          spResult ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 text-center space-y-2">
              <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-700" />
              <h3 className="text-base font-bold text-emerald-950">
                {t3("Proposta de Patrocínio Registada!", "Sponsorship Application Submitted!", "Demande de Sponsoring Enregistrée !")}
              </h3>
              <p className="text-xs text-emerald-800">
                {spResult.organization_name} · {t3("Categoria", "Tier", "Catégorie")}: {spResult.tier.toUpperCase()} · {t3("Valor Indicativo", "Indicative Pledge", "Montant Indicatif")}: USD {spResult.pledged_usd.toLocaleString(intlLocale)}
              </p>
              <Button type="button" size="sm" variant="outline" onClick={() => setSpResult(null)}>
                {t3("Nova Proposta", "New Application", "Nouvelle Demande")}
              </Button>
            </div>
          ) : (
            <form onSubmit={(e) => void handlePublicSponsorSubmit(e)} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input label={t3("Nome da Instituição *", "Organization *", "Institution *")} value={spOrg} onChange={(e) => setSpOrg(e.target.value)} required />
                <Input label={t3("Pessoa de Contacto", "Contact Name", "Personne de Contact")} value={spContact} onChange={(e) => setSpContact(e.target.value)} />
                <Input label="E-mail *" type="email" value={spEmail} onChange={(e) => setSpEmail(e.target.value)} required />
                <Input label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")} value={spCountry} onChange={(e) => setSpCountry(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {t3("Pacote de Patrocínio / Exposição", "Sponsorship / Exhibition Package", "Formule Sponsoring / Exposition")}
                </label>
                <select value={spTier} onChange={(e) => setSpTier(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs">
                  <option value="platinum">Platinum Sponsor — USD 25,000</option>
                  <option value="gold">Gold Sponsor — USD 10,000</option>
                  <option value="silver">Silver Sponsor — USD 3,000</option>
                  <option value="exhibitor_stand">{t3("Stand de Exposição — USD 1.000", "Exhibition Booth — USD 1,000", "Stand d'Exposition — USD 1 000")}</option>
                  <option value="institutional_partner">Strategic Institutional Partner</option>
                  <option value="knowledge_partner">Knowledge / University Partner</option>
                  <option value="technology_partner">Technology Partner</option>
                  <option value="media_partner">Official Media Partner</option>
                </select>
              </div>
              <Textarea label={t3("Observações / Requisitos de Stand", "Notes / Booth Requirements", "Remarques")} rows={2} value={spNotes} onChange={(e) => setSpNotes(e.target.value)} />
              <Button type="submit" loading={publicBusy}>
                {t3("Enviar Manifestação de Patrocínio", "Submit Sponsorship Inquiry", "Envoyer la Demande")}
              </Button>
            </form>
          )
        ) : null}

        {publicTab === "partnerships" ? (
          ptResult ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 text-center space-y-2">
              <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-700" />
              <h3 className="text-base font-bold text-emerald-950">
                {t3("Proposta de Parceria Institucional Recebida!", "Institutional Partnership Proposal Received!", "Demande de Partenariat Reçue !")}
              </h3>
              <p className="text-xs text-emerald-800">
                {ptResult.institution_name} · {ptResult.program_focus || ptResult.partner_type}
              </p>
              <p className="text-[11px] text-emerald-700">
                {t3(
                  "A equipa de Relações Institucionais validará o ofício/protocolo para activação no Feed Público de Parceiros.",
                  "The Institutional Relations team will review your protocol and publish your institution to the Public Partners Feed.",
                  "L'équipe Relations Institutionnelles examinera votre protocole pour l'activer sur la vitrine publique.",
                )}
              </p>
              <Button type="button" size="sm" variant="outline" onClick={() => setPtResult(null)}>
                {t3("Registar Outra Instituição", "Submit Another Institution", "Autre Institution")}
              </Button>
            </div>
          ) : (
            <form onSubmit={(e) => void handlePublicPartnershipSubmit(e)} className="space-y-4">
              <div className="grid gap-2 sm:grid-cols-2">
                {(charter?.partnership_programs ?? []).map((prog) => (
                  <button
                    key={prog.id}
                    type="button"
                    onClick={() => {
                      setPtType(prog.partner_type as PartnerType);
                      setPtProgram(t3(prog.title_pt, prog.title_en, prog.title_fr));
                    }}
                    className="rounded-xl border border-teal-200/70 bg-teal-50/40 p-2.5 text-left transition hover:border-teal-600 hover:bg-teal-50"
                  >
                    <p className="text-xs font-bold text-teal-950">{t3(prog.title_pt, prog.title_en, prog.title_fr)}</p>
                    <p className="mt-0.5 text-[11px] text-zinc-600">{t3(prog.summary_pt, prog.summary_en, prog.summary_fr)}</p>
                  </button>
                ))}
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  label={t3("Instituição / Ordem / Universidade *", "Institution / Order / University *", "Institution / Ordre / Université *")}
                  placeholder={t3("Ex.: Ordem dos Economistas de Angola (OEA)", "e.g. Order of Economists / Chamber", "Ex. : Ordre des Économistes")}
                  value={ptName}
                  onChange={(e) => setPtName(e.target.value)}
                  required
                />
                <Input
                  label={t3("Sigla", "Acronym", "Sigle")}
                  placeholder="OEA / OCPCA / OEAng / UAN"
                  value={ptAcronym}
                  onChange={(e) => setPtAcronym(e.target.value)}
                />
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-700">
                    {t3("Enquadramento Institucional *", "Institutional Category *", "Catégorie Institutionnelle *")}
                  </label>
                  <select
                    value={ptType}
                    onChange={(e) => setPtType(e.target.value as PartnerType)}
                    className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                  >
                    <option value="professional_order">{t3("Ordem Profissional (OEA, OCPCA, OEAng)", "Professional Order", "Ordre Professionnel")}</option>
                    <option value="university">{t3("Universidade / Centro de Investigação", "University / Research Center", "Université / R&D")}</option>
                    <option value="bank">{t3("Banco Comercial / Desenvolvimento", "Commercial / Development Bank", "Banque")}</option>
                    <option value="dfi">{t3("Instituição Multilateral (DFI)", "Multilateral / DFI", "IFI")}</option>
                    <option value="government">{t3("Governo / Ministério / Agência", "Government / Ministry / Agency", "Gouvernement / Ministère")}</option>
                    <option value="association">{t3("Associação / Câmara Empresarial", "Business Association", "Association")}</option>
                  </select>
                </div>
                <Input
                  label={t3("Programa de Parceria", "Partnership Program", "Programme")}
                  value={ptProgram}
                  onChange={(e) => setPtProgram(e.target.value)}
                />
                <Input
                  label={t3("Representante / Contacto", "Representative Name", "Représentant")}
                  value={ptContact}
                  onChange={(e) => setPtContact(e.target.value)}
                />
                <Input
                  label={t3("E-mail Institucional *", "Institutional Email *", "E-mail Institutionnel *")}
                  type="email"
                  value={ptEmail}
                  onChange={(e) => setPtEmail(e.target.value)}
                  required
                />
                <Input
                  label={t3("Telefone / WhatsApp", "Phone / WhatsApp", "Téléphone")}
                  value={ptPhone}
                  onChange={(e) => setPtPhone(e.target.value)}
                />
                <Input
                  label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")}
                  value={ptCountry}
                  onChange={(e) => setPtCountry(e.target.value)}
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-700">
                    {t3("Anexar Ofício / Minuta de Protocolo (PDF/DOCX · opcional)", "Attach Letter / Draft Protocol (PDF/DOCX)", "Joindre Courrier / Protocole (PDF/DOCX)")}
                  </label>
                  <input
                    type="file"
                    accept=".pdf,.docx,.doc,.png,.jpg,.jpeg"
                    onChange={(e) => setPtDocFile(e.target.files?.[0] ?? null)}
                    className="block w-full text-xs text-zinc-700 file:mr-2 file:rounded-lg file:border-0 file:bg-teal-600 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-zinc-700">
                    {t3("Logótipo Oficial (para Feed de Publicidade · opcional)", "Official Logo (for Public Feed)", "Logo Officiel (Vitrine Publique)")}
                  </label>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (!f) {
                        setPtLogoUri("");
                        return;
                      }
                      if (f.size > 450 * 1024) {
                        toast.error(t3("Logótipo máx. 450 KB.", "Logo max 450 KB.", "Logo max 450 Ko."));
                        return;
                      }
                      setPtLogoUri(await readFileAsDataUri(f));
                    }}
                    className="block w-full text-xs text-zinc-700 file:mr-2 file:rounded-lg file:border-0 file:bg-zinc-200 file:px-3 file:py-1.5 file:text-xs file:font-medium"
                  />
                </div>
              </div>

              <Textarea
                label={t3("Âmbito proposto / Plano Piloto 90 Dias", "Proposed scope / 90-Day Pilot notes", "Périmètre proposé / Pilote 90 Jours")}
                rows={2}
                value={ptNotes}
                onChange={(e) => setPtNotes(e.target.value)}
              />
              <Button type="submit" loading={publicBusy}>
                <Handshake className="h-4 w-4" />
                {t3("Submeter Parceria Institucional", "Submit Institutional Partnership", "Soumettre le Partenariat")}
              </Button>
            </form>
          )
        ) : null}
      </Card>
    </div>
  );
}
