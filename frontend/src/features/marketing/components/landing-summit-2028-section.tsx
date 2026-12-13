"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";
import {
  ArrowRight,
  Building2,
  Calendar,
  CheckCircle2,
  Globe2,
  Landmark,
  Lightbulb,
  MapPin,
  Network,
  Sparkles,
  Users,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { apiRequest, ApiError } from "@/lib/api/http-client";

const TRACK_CARDS = [
  {
    id: "track_1",
    code: "TRACK 1",
    icon: Landmark,
    titlePt: "Africa Investment & Project Preparation",
    titleEn: "Africa Investment & Project Preparation",
    titleFr: "Investissement Africain & Préparation de Projets",
    descPt: "Estudos de viabilidade, Project Finance, PPP, fundos soberanos, DFIs e garantias de crédito.",
    descEn: "Feasibility studies, Project Finance, PPP, sovereign funds, DFIs & credit guarantees.",
    descFr: "Études de faisabilité, financement de projet, PPP, fonds souverains, IFI et garanties.",
  },
  {
    id: "track_2",
    code: "TRACK 2",
    icon: Network,
    titlePt: "Infrastructure & Regional Corridors",
    titleEn: "Infrastructure & Regional Corridors",
    titleFr: "Infrastructures & Corridors Régionaux",
    descPt: "Corredores do Lobito, Walvis Bay e Nacala, portos, energia renovável, águas e telecom.",
    descEn: "Lobito, Walvis Bay & Nacala corridors, ports, renewable power, water & telecoms.",
    descFr: "Corridors de Lobito, Walvis Bay & Nacala, ports, énergie renouvelable, eau et télécoms.",
  },
  {
    id: "track_3",
    code: "TRACK 3",
    icon: Building2,
    titlePt: "Value Chains & Industrialisation",
    titleEn: "Value Chains & Industrialisation",
    titleFr: "Chaînes de Valeur & Industrialisation",
    descPt: "Agroindústria, transformação alimentar, beneficiação mineral, siderurgia e indústria farmacêutica.",
    descEn: "Agro-industry, food processing, mineral beneficiation, steel, chemicals & pharma.",
    descFr: "Agro-industrie, transformation alimentaire, valorisation minière, sidérurgie & pharmacie.",
  },
  {
    id: "track_4",
    code: "TRACK 4",
    icon: Lightbulb,
    titlePt: "African Innovation & Commercialisation",
    titleEn: "African Innovation & Commercialisation",
    titleFr: "Innovation Africaine & Commercialisation",
    descPt: "IA, Fintech, AgriTech, ClimateTech, investigação universitária e startups financiáveis.",
    descEn: "AI, Fintech, AgriTech, ClimateTech, university R&D & venture-ready startups.",
    descFr: "IA, Fintech, AgriTech, ClimateTech, recherche universitaire & startups financables.",
  },
] as const;

const STAKEHOLDER_CATEGORIES = [
  { id: "enterprise", pt: "Empresa / Promotor PME", en: "Enterprise / SME Promoter", fr: "Entreprise / Promoteur PME" },
  { id: "investor", pt: "Investidor / Venture / PE", en: "Investor / VC / Private Equity", fr: "Investisseur / VC / Private Equity" },
  { id: "bank", pt: "Banco Comercial", en: "Commercial Bank", fr: "Banque Commerciale" },
  { id: "dfi", pt: "Instituição Multilateral (DFI)", en: "Multilateral Institution (DFI)", fr: "Institution Multilatérale (IFI)" },
  { id: "government", pt: "Governo / Ministério / Agência", en: "Government / Ministry / Agency", fr: "Gouvernement / Ministère / Agence" },
  { id: "university", pt: "Universidade / Centro I&D", en: "University / Research Center", fr: "Université / Centre R&D" },
] as const;

const PILOT_METRICS = [
  { value: "2028", pt: "Edição Piloto (2 Dias)", en: "Pilot Edition (2 Days)", fr: "Édition Pilote (2 Jours)" },
  { value: "500+", pt: "Delegados & Capital", en: "Delegates & Capital", fr: "Délégués & Capitaux" },
  { value: "15+", pt: "Países Africanos", en: "African Countries", fr: "Pays Africains" },
  { value: "USD 20M+", pt: "Pipeline Estruturado", en: "Structured Pipeline", fr: "Pipeline Structuré" },
] as const;

export function LandingSummit2028Section() {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [selectedTrack, setSelectedTrack] = useState<string>("track_1");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [organization, setOrganization] = useState("");
  const [country, setCountry] = useState("AO");
  const [category, setCategory] = useState("enterprise");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (fullName.trim().length < 2 || !email.includes("@")) {
      toast.error(t3("Indique nome completo e e-mail válido.", "Enter your full name and a valid email.", "Indiquez votre nom et un e-mail valide."));
      return;
    }
    setSubmitting(true);
    try {
      await apiRequest(
        "/marketing/summit-interest",
        "POST",
        {
          full_name: fullName.trim(),
          email: email.trim(),
          organization: organization.trim() || undefined,
          country: country.trim().toUpperCase() || "AO",
          category,
          summit_track: selectedTrack,
          preferred_language: locale,
          notes: notes.trim() || undefined,
        },
        false,
      );
      setSubmitted(true);
      toast.success(
        t3(
          "Pré-registo confirmado no Viabiliza+Africa Summit 2028!",
          "Pre-registration confirmed for Viabiliza+Africa Summit 2028!",
          "Pré-inscription confirmée pour le Viabiliza+Africa Summit 2028 !",
        ),
      );
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Não foi possível enviar agora. Tente novamente.", "Could not submit right now. Please try again.", "Impossible d'envoyer pour le moment."),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section
      id="summit-2028"
      className="relative overflow-hidden bg-gradient-to-br from-[#07162c] via-[#0a233d] to-[#044d3c] py-16 text-white sm:py-20"
    >
      <div className="pointer-events-none absolute -left-24 top-10 h-80 w-80 rounded-full bg-emerald-500/15 blur-3xl" />
      <div className="pointer-events-none absolute -right-24 bottom-10 h-80 w-80 rounded-full bg-[#c6a43f]/15 blur-3xl" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6">
        {/* Cabeçalho Oficial do Anúncio */}
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-300/40 bg-amber-400/10 px-3.5 py-1 text-xs font-bold uppercase tracking-[0.16em] text-amber-300">
              <Calendar className="h-3.5 w-3.5" />
              <span>VIABILIZA+AFRICA SUMMIT · 2028</span>
            </div>
            <h2 className="font-[family-name:var(--font-poppins)] text-3xl font-bold tracking-tight text-white sm:text-4xl">
              {t3(
                "Viabiliza+Africa Summit 2028 — Das Ideias aos Projectos Bancáveis",
                "Viabiliza+Africa Summit 2028 — From Ideas to Bankable Projects",
                "Viabiliza+Africa Summit 2028 — Des Idées aux Projets Bancables",
              )}
            </h2>
            <p className="text-base leading-relaxed text-emerald-50/85">
              {t3(
                "Turning African Opportunities into Real Investments. O Summit é o encontro anual; a plataforma ViabilizA+ África opera 365 dias por ano a estruturar estudos de viabilidade, modelação financeira e Data Rooms para a SADC e África.",
                "Turning African Opportunities into Real Investments. While the Summit is the annual flagship gathering, the ViabilizA+ Africa platform works 365 days a year preparing bankable projects and Data Rooms across Africa.",
                "Transformer les opportunités africaines en investissements réels. Le Sommet est le rendez-vous annuel ; la plateforme ViabilizA+ Afrique opère 365 jours par an pour préparer des projets bancables en Afrique.",
              )}
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-teal-200/90">
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5 text-amber-300" />
                {t3(
                  "Cidades candidatas: Gaborone (BW) · Windhoek (NA) · Luanda (AO)",
                  "Candidate hosts: Gaborone (BW) · Windhoek (NA) · Luanda (AO)",
                  "Villes candidates : Gaborone (BW) · Windhoek (NA) · Luanda (AO)",
                )}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Users className="h-3.5 w-3.5 text-amber-300" />
                {t3(
                  "Governos · Bancos · DFIs · Investidores · Universidades · Empresas",
                  "Governments · Banks · DFIs · Investors · Universities · Enterprises",
                  "Gouvernements · Banques · IFI · Investisseurs · Universités · Entreprises",
                )}
              </span>
            </div>
            <div className="pt-2">
              <Link
                href="/summit"
                className="inline-flex items-center gap-2 rounded-full bg-amber-400 px-5 py-2.5 text-xs font-extrabold text-zinc-950 shadow-lg transition hover:bg-amber-300"
              >
                {t3(
                  "Abrir Portal Oficial Summit 2028 (Inscrições, Projectos & Equipa)",
                  "Open Official Summit 2028 Portal (Delegates, Projects & Team)",
                  "Ouvrir le Portail Officiel Summit 2028 (Délégués, Projets & Équipe)",
                )}
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:shrink-0">
            {PILOT_METRICS.map((m) => (
              <div key={m.value} className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 backdrop-blur-sm">
                <p className="font-[family-name:var(--font-poppins)] text-xl font-bold text-amber-300">
                  {m.value}
                </p>
                <p className="mt-0.5 text-[11px] text-zinc-200">{t3(m.pt, m.en, m.fr)}</p>
              </div>
            ))}
          </div>
        </div>

        {/* 4 Eixos Temáticos + Formulário de Interesse */}
        <div className="mt-10 grid gap-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-7">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-300">
              {t3(
                "Os 4 Eixos Estratégicos (Clique para seleccionar no seu pré-registo)",
                "The 4 Strategic Tracks (Click to select for your pre-registration)",
                "Les 4 Axes Stratégiques (Cliquez pour sélectionner)",
              )}
            </p>
            <div className="grid gap-3.5 sm:grid-cols-2">
              {TRACK_CARDS.map((tr) => {
                const Icon = tr.icon;
                const active = selectedTrack === tr.id;
                return (
                  <button
                    key={tr.id}
                    type="button"
                    onClick={() => setSelectedTrack(tr.id)}
                    className={`group rounded-2xl border p-4 text-left transition ${
                      active
                        ? "border-amber-300 bg-white/15 shadow-lg ring-1 ring-amber-300/70"
                        : "border-white/10 bg-white/5 hover:border-white/25 hover:bg-white/10"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 text-[11px] font-bold tracking-wider text-amber-300">
                        <Icon className="h-4 w-4" />
                        {tr.code}
                      </span>
                      {active ? <CheckCircle2 className="h-4 w-4 text-emerald-300" /> : null}
                    </div>
                    <h3 className="mt-2 text-sm font-bold text-white">
                      {t3(tr.titlePt, tr.titleEn, tr.titleFr)}
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-zinc-200/85">
                      {t3(tr.descPt, tr.descEn, tr.descFr)}
                    </p>
                  </button>
                );
              })}
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-emerald-100/90">
              <p className="font-semibold text-white">
                {t3(
                  "Ciclo Permanente de Preparação de Projectos (7 Fases):",
                  "Permanent 7-Stage Project Preparation Pipeline:",
                  "Cycle Permanent de Préparation de Projets (7 Phases) :",
                )}
              </p>
              <p className="mt-1 leading-relaxed text-zinc-200/80">
                {t3(
                  "1. Identificação · 2. Triagem · 3. Avaliação Técnica & Económica · 4. Estruturação Financeira (VPL/TIR/DSCR) · 5. Data Room & Memorando · 6. Apresentação a Investidores · 7. Acompanhamento (InvestControl 360).",
                  "1. Identification · 2. Screening · 3. Technical & Economic Appraisal · 4. Financial Structuring (NPV/IRR/DSCR) · 5. Data Room & IM · 6. Investor Pitch · 7. Execution Tracking (InvestControl 360).",
                  "1. Identification · 2. Sélection · 3. Évaluation Technique · 4. Structuration Financière (VAN/TRI/DSCR) · 5. Data Room & Mémorandum · 6. Présentation Investisseurs · 7. Suivi InvestControl 360.",
                )}
              </p>
            </div>
          </div>

          {/* Formulário Público de Pré-Registo */}
          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-white/15 bg-white p-6 text-zinc-900 shadow-2xl">
              <div className="flex items-center justify-between gap-2 border-b border-zinc-100 pb-3">
                <div>
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-teal-700">
                    <Sparkles className="h-3.5 w-3.5 text-amber-500" />
                    SUMMIT 2028 · {t3("PRÉ-REGISTO OFICIAL", "OFFICIAL PRE-REGISTRATION", "PRÉ-INSCRIPTION OFFICIELLE")}
                  </span>
                  <h3 className="mt-1 text-lg font-bold text-zinc-900">
                    {t3(
                      "Manifestar Interesse Institucional",
                      "Register Institutional Interest",
                      "Manifester votre Intérêt",
                    )}
                  </h3>
                </div>
                <Globe2 className="h-6 w-6 text-teal-700" />
              </div>

              {submitted ? (
                <div className="py-8 text-center space-y-3">
                  <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                    <CheckCircle2 className="h-6 w-6" />
                  </div>
                  <h4 className="text-base font-bold text-zinc-900">
                    {t3("Registo Recebido com Sucesso!", "Interest Registered Successfully!", "Inscription Enregistrée !")}
                  </h4>
                  <p className="text-xs leading-relaxed text-zinc-600">
                    {t3(
                      "A equipa de Relações Institucionais da ViabilizA+ África irá contactá-lo com o calendário, patrocínios e submissão de projectos para o Summit 2028.",
                      "The ViabilizA+ Africa Institutional Relations team will follow up with the official agenda, sponsorship dossier, and project submission guidelines.",
                      "L'équipe Relations Institutionnelles de ViabilizA+ Afrique vous contactera avec l'agenda, le sponsoring et les modalités de soumission.",
                    )}
                  </p>
                  <Button type="button" variant="outline" size="sm" onClick={() => setSubmitted(false)}>
                    {t3("Submeter outro contacto", "Submit another contact", "Inscrire un autre contact")}
                  </Button>
                </div>
              ) : (
                <form onSubmit={(e) => void handleSubmit(e)} className="mt-4 space-y-3">
                  <Input
                    label={t3("Nome completo *", "Full name *", "Nom complet *")}
                    placeholder={t3("Dr./Eng. Nome Completo", "Full name", "Nom complet")}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label="E-mail *"
                      type="email"
                      placeholder="nome@instituicao.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                    />
                    <Input
                      label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")}
                      placeholder="AO / ZA / BW / SN"
                      value={country}
                      onChange={(e) => setCountry(e.target.value)}
                    />
                  </div>
                  <Input
                    label={t3("Instituição / Empresa", "Organization / Company", "Institution / Entreprise")}
                    placeholder={t3("Ministério, Banco, Fundo, Universidade ou Empresa", "Ministry, Bank, Fund, University or Enterprise", "Ministère, Banque, Fonds, Université ou Entreprise")}
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                  />
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-zinc-700">
                      {t3("Perfil de Participação *", "Stakeholder Profile *", "Profil de Participation *")}
                    </label>
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-900"
                    >
                      {STAKEHOLDER_CATEGORIES.map((sc) => (
                        <option key={sc.id} value={sc.id}>
                          {t3(sc.pt, sc.en, sc.fr)}
                        </option>
                      ))}
                    </select>
                  </div>
                  <Textarea
                    label={t3("Projecto / Interesse (Opcional)", "Project / Interest Note (Optional)", "Projet / Intérêt (Optionnel)")}
                    rows={2}
                    placeholder={t3(
                      "Ex: Apresentar projecto agro-industrial, patrocínio Gold ou painel PPP...",
                      "e.g. Pitch project, Gold sponsorship, or investor roundtable...",
                      "Ex : Présenter un projet, sponsoring Gold ou table ronde investisseurs...",
                    )}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                  />
                  <Button type="submit" loading={submitting} className="w-full justify-center">
                    {t3("Confirmar Interesse no Summit 2028", "Confirm Summit 2028 Interest", "Confirmer mon Intérêt Summit 2028")}
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </form>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
