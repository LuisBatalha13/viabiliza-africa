"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import {
  ArrowLeft,
  Award,
  Briefcase,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FolderKanban,
  Globe2,
  Handshake,
  KeyRound,
  Lock,
  LogOut,
  MapPin,
  ShieldCheck,
  Sparkles,
  UserCheck,
  UserPlus,
  Users,
} from "lucide-react";

import { BrandLogo } from "@/components/brand/brand-logo";
import { LocaleSelector } from "@/components/layout/locale-selector";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  getStoredSummitToken,
  storeSummitToken,
  summitApi,
  type SummitDashboardResponse,
  type SummitPermission,
  type SummitProjectSubmission,
  type SummitRegistration,
  type SummitRole,
  type SummitSponsor,
  type SummitTeamMember,
} from "@/lib/api/summit-api";
import { ApiError } from "@/lib/api/http-client";
import {
  partnershipsApi,
  readFileAsDataUri,
  type InstitutionalPartnership,
  type PartnerType,
} from "@/lib/api/partnerships-api";
import { LandingPartnersFeed } from "@/features/marketing/components/landing-partners-feed";
import { PartnershipsManagerCard } from "@/features/partnerships/components/partnerships-manager-card";

const PILOT_BUDGET_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  venue_logistics: {
    pt: "Local, Audiovisual, Tradução & Segurança",
    en: "Venue, Audiovisual, Translation & Security",
    fr: "Lieu, Audiovisuel, Traduction & Sécurité",
  },
  marketing_comms: {
    pt: "Marketing, Branding, Website & RP",
    en: "Marketing, Branding, Website & PR",
    fr: "Marketing, Branding, Site Web & RP",
  },
  organizing_team: {
    pt: "Equipa de Organização",
    en: "Organizing Committee & Staff",
    fr: "Équipe d'Organisation",
  },
  delegate_hospitality: {
    pt: "Recepção de Delegados, Almoços & Jantar",
    en: "Delegate Hospitality, Lunches & Gala Dinner",
    fr: "Accueil des Délégués, Déjeuners & Dîner",
  },
  platform_tech: {
    pt: "Plataforma, Portal, Dashboard & Data Room",
    en: "Platform, Portal, Dashboard & Data Room",
    fr: "Plateforme, Portail, Tableau de bord & Data Room",
  },
  contingency_10pct: {
    pt: "Reserva para Contingências (10%)",
    en: "Contingency Reserve (10%)",
    fr: "Réserve pour Imprévus (10%)",
  },
  sponsorships: {
    pt: "Patrocínios (2 Platinum, 4 Gold, 8 Silver)",
    en: "Sponsorships (2 Platinum, 4 Gold, 8 Silver)",
    fr: "Sponsorings (2 Platinum, 4 Gold, 8 Silver)",
  },
  tickets: {
    pt: "Bilhetes (300 pagantes × USD 150)",
    en: "Tickets (300 paid × USD 150)",
    fr: "Billets (300 payants × USD 150)",
  },
  exhibitors: {
    pt: "Exposição (20 stands × USD 1.000)",
    en: "Exhibition (20 booths × USD 1,000)",
    fr: "Exposition (20 stands × USD 1 000)",
  },
  submissions: {
    pt: "Submissão de Projectos (100 × USD 100 · c/ isenções)",
    en: "Project Submissions (100 × USD 100 · incl. waivers)",
    fr: "Soumissions de Projets (100 × USD 100 · avec exonérations)",
  },
};

const PHASES = [
  { id: "1_identification", pt: "1. Identificação", en: "1. Identification", fr: "1. Identification" },
  { id: "2_screening", pt: "2. Triagem", en: "2. Screening", fr: "2. Sélection" },
  { id: "3_technical_eval", pt: "3. Avaliação Técnica", en: "3. Technical Eval", fr: "3. Évaluation Tech." },
  { id: "4_financial_structuring", pt: "4. Estruturação Financeira", en: "4. Financial Struct.", fr: "4. Structuration Fin." },
  { id: "5_investor_prep", pt: "5. Data Room / Prep.", en: "5. Investor Prep", fr: "5. Data Room" },
  { id: "6_investor_pitch", pt: "6. Pitch Investidores", en: "6. Investor Pitch", fr: "6. Pitch Investisseurs" },
  { id: "7_monitoring", pt: "7. Acompanhamento", en: "7. Monitoring", fr: "7. Suivi" },
] as const;

const ROLE_OPTIONS: Array<{ id: SummitRole; pt: string; en: string; fr: string }> = [
  { id: "executive_director", pt: "Director(a) do Summit (Acesso Total)", en: "Summit Executive Director (Full)", fr: "Directeur du Sommet (Complet)" },
  { id: "delegate_operations", pt: "Gestor de Inscrições & Delegados", en: "Delegate Operations Manager", fr: "Gestionnaire Délégués" },
  { id: "investment_committee", pt: "Comité Técnico & Scoring / Data Rooms", en: "Investment Committee & Scoring", fr: "Comité d'Investissement & Scoring" },
  { id: "partnerships_sponsors", pt: "Parcerias, Patrocínios & Orçamento", en: "Partnerships, Sponsors & Budget", fr: "Partenariats, Sponsors & Budget" },
  { id: "academic_observatory", pt: "Conselho Académico & Observatório", en: "Academic & Observatory Council", fr: "Conseil Académique & Observatoire" },
];

const ALL_PERM_OPTIONS: Array<{ id: SummitPermission; pt: string; en: string; fr: string }> = [
  { id: "manage_delegates", pt: "Gerir Inscrições & Check-in", en: "Manage Delegates", fr: "Gérer Délégués" },
  { id: "evaluate_projects", pt: "Avaliar Projectos (7 Critérios)", en: "Evaluate Projects (Scoring)", fr: "Évaluer Projets" },
  { id: "manage_datarooms", pt: "Gerir Data Rooms & Pitch", en: "Manage Data Rooms", fr: "Gérer Data Rooms" },
  { id: "manage_sponsors", pt: "Gerir Patrocínios & Stands", en: "Manage Sponsors & Stands", fr: "Gérer Sponsors" },
  { id: "manage_budget", pt: "Controlar Orçamento Piloto", en: "Manage Pilot Budget", fr: "Gérer Budget" },
  { id: "manage_team", pt: "Gerir Equipas & Senhas", en: "Manage Team & Passwords", fr: "Gérer Équipe & Accès" },
  { id: "view_analytics", pt: "Ver Indicadores Gerais", en: "View Analytics", fr: "Voir Statistiques" },
];

export function SummitPortalView() {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [portalMode, setPortalMode] = useState<"public" | "staff">("public");
  const [publicTab, setPublicTab] = useState<"delegate" | "project" | "sponsor" | "partnerships">("delegate");

  // Dados públicos da Carta
  const [charter, setCharter] = useState<Awaited<ReturnType<typeof summitApi.charter>> | null>(null);

  // Forms públicos
  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regOrg, setRegOrg] = useState("");
  const [regCountry, setRegCountry] = useState("AO");
  const [regCat, setRegCat] = useState("enterprise");
  const [regPass, setRegPass] = useState("delegate_paid");
  const [regTrack, setRegTrack] = useState("track_1");
  const [regResult, setRegResult] = useState<SummitRegistration | null>(null);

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

  const [spOrg, setSpOrg] = useState("");
  const [spContact, setSpContact] = useState("");
  const [spEmail, setSpEmail] = useState("");
  const [spCountry, setSpCountry] = useState("AO");
  const [spTier, setSpTier] = useState("gold");
  const [spNotes, setSpNotes] = useState("");
  const [spResult, setSpResult] = useState<SummitSponsor | null>(null);

  // Formulário Público — Parcerias Institucionais (Botão 4)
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

  const [publicBusy, setPublicBusy] = useState(false);

  // Área Autónoma da Equipa / Gestores
  const [staffLoading, setStaffLoading] = useState(false);
  const [dashboard, setDashboard] = useState<SummitDashboardResponse | null>(null);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);

  const [staffTab, setStaffTab] = useState<"overview" | "delegates" | "projects" | "sponsors" | "partnerships" | "team">("overview");
  const [registrations, setRegistrations] = useState<SummitRegistration[]>([]);
  const [projects, setProjects] = useState<SummitProjectSubmission[]>([]);
  const [sponsors, setSponsors] = useState<SummitSponsor[]>([]);
  const [teamMembers, setTeamMembers] = useState<SummitTeamMember[]>([]);

  // Modal/Drawer inline avaliação de projecto (7 critérios)
  const [evalTarget, setEvalTarget] = useState<SummitProjectSubmission | null>(null);
  const [evalScores, setEvalScores] = useState({
    score_financial_25: 75,
    score_technical_15: 75,
    score_market_15: 75,
    score_employment_15: 70,
    score_regional_10: 70,
    score_esg_10: 75,
    score_governance_10: 75,
    pipeline_phase: "3_technical_eval",
    dataroom_url: "",
    pitch_slot: "",
    mou_committed_usd: 0,
    committee_notes: "",
  });
  const [savingEval, setSavingEval] = useState(false);

  // Gestão de equipa + senhas
  const [tmEmail, setTmEmail] = useState("");
  const [tmName, setTmName] = useState("");
  const [tmPassword, setTmPassword] = useState("");
  const [tmRole, setTmRole] = useState<SummitRole>("delegate_operations");
  const [tmPerms, setTmPerms] = useState<SummitPermission[]>(["manage_delegates", "view_analytics"]);
  const [tmDept, setTmDept] = useState("");
  const [creatingMember, setCreatingMember] = useState(false);

  const loadCharter = useCallback(async () => {
    try {
      setCharter(await summitApi.charter());
    } catch {
      // Silencioso no arranque público se offline
    }
  }, []);

  const loadStaffWorkspace = useCallback(async () => {
    setStaffLoading(true);
    try {
      const dash = await summitApi.dashboard();
      setDashboard(dash);
      const perms = new Set(dash.actor.permissions);
      const tasks: Promise<void>[] = [];
      if (perms.has("manage_delegates") || perms.has("view_analytics")) {
        tasks.push(summitApi.listRegistrations().then((r) => setRegistrations(r.items ?? [])));
      }
      if (perms.has("evaluate_projects") || perms.has("manage_datarooms") || perms.has("view_analytics")) {
        tasks.push(summitApi.listProjects().then((r) => setProjects(r.items ?? [])));
      }
      if (perms.has("manage_sponsors") || perms.has("manage_budget") || perms.has("view_analytics")) {
        tasks.push(summitApi.listSponsors().then((r) => setSponsors(r.items ?? [])));
      }
      if (perms.has("manage_team")) {
        tasks.push(summitApi.listTeam().then((r) => setTeamMembers(r.items ?? [])));
      }
      await Promise.allSettled(tasks);
    } catch {
      setDashboard(null);
    } finally {
      setStaffLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCharter();
    if (typeof window !== "undefined" && window.location.hash === "#parcerias") {
      setPublicTab("partnerships");
    }
    if (getStoredSummitToken()) {
      void loadStaffWorkspace();
    }
  }, [loadCharter, loadStaffWorkspace]);

  async function handleStaffLogin(e: FormEvent) {
    e.preventDefault();
    setLoggingIn(true);
    try {
      const res = await summitApi.login({ email: loginEmail.trim(), password: loginPassword });
      storeSummitToken(res.summit_token);
      setLoginPassword("");
      toast.success(
        t3(
          `Bem-vindo ao ambiente Summit, ${res.member.full_name}`,
          `Welcome to Summit workspace, ${res.member.full_name}`,
          `Bienvenue dans l'espace Sommet, ${res.member.full_name}`,
        ),
      );
      await loadStaffWorkspace();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha no login Summit", "Summit login failed", "Échec de connexion"));
    } finally {
      setLoggingIn(false);
    }
  }

  function handleStaffLogout() {
    storeSummitToken(null);
    setDashboard(null);
    toast.message(t3("Sessão Summit encerrada", "Summit session closed", "Session Sommet fermée"));
  }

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
      void loadCharter();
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
      void loadCharter();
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
      void loadCharter();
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
      void loadCharter();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao submeter parceria", "Submission failed", "Échec d'envoi"));
    } finally {
      setPublicBusy(false);
    }
  }

  async function handleUpdateRegistration(id: string, patch: Partial<SummitRegistration>) {
    try {
      await summitApi.updateRegistration(id, patch);
      toast.success(t3("Registo actualizado", "Registration updated", "Inscription mise à jour"));
      await loadStaffWorkspace();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro");
    }
  }

  async function handleSaveEvaluation(e: FormEvent) {
    e.preventDefault();
    if (!evalTarget) return;
    setSavingEval(true);
    try {
      await summitApi.evaluateProject(evalTarget.id, evalScores);
      toast.success(t3("Avaliação ponderada e Categoria A/B/C guardadas!", "Weighted score & Category saved!", "Scoring pondéré enregistré !"));
      setEvalTarget(null);
      await loadStaffWorkspace();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro");
    } finally {
      setSavingEval(false);
    }
  }

  async function handleUpdateSponsor(id: string, patch: Partial<SummitSponsor>) {
    try {
      await summitApi.updateSponsor(id, patch);
      toast.success(t3("Patrocinador actualizado", "Sponsor updated", "Sponsor mis à jour"));
      await loadStaffWorkspace();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro");
    }
  }

  async function handleCreateTeamMember(e: FormEvent) {
    e.preventDefault();
    setCreatingMember(true);
    try {
      await summitApi.createTeamMember({
        email: tmEmail.trim(),
        full_name: tmName.trim(),
        password: tmPassword,
        summit_role: tmRole,
        permissions: tmPerms,
        department: tmDept.trim() || undefined,
      });
      toast.success(t3("Gestor Summit criado com senha atribuída!", "Summit manager account created!", "Gestionnaire créé avec mot de passe !"));
      setTmEmail("");
      setTmName("");
      setTmPassword("");
      setTmDept("");
      await loadStaffWorkspace();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro");
    } finally {
      setCreatingMember(false);
    }
  }

  const perms = new Set<SummitPermission>(dashboard?.actor.permissions ?? []);
  const liveWeightedPreview =
    evalScores.score_financial_25 * 0.25 +
    evalScores.score_technical_15 * 0.15 +
    evalScores.score_market_15 * 0.15 +
    evalScores.score_employment_15 * 0.15 +
    evalScores.score_regional_10 * 0.10 +
    evalScores.score_esg_10 * 0.10 +
    evalScores.score_governance_10 * 0.10;
  const previewCategory = liveWeightedPreview >= 75 ? "A" : liveWeightedPreview >= 50 ? "B" : "C";

  return (
    <div className="min-h-screen bg-[#f4f7f6] text-zinc-900">
      {/* Cabeçalho Independente do Portal Summit 2028 */}
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#07162c] text-white shadow-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link href="/" className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1.5 text-xs text-zinc-200 hover:bg-white/10">
              <ArrowLeft className="h-3.5 w-3.5" />
              {t3("Plataforma", "Platform", "Plateforme")}
            </Link>
            <BrandLogo variant="mark" size="sm" theme="dark" href="/" />
            <div>
              <p className="text-xs font-extrabold tracking-[0.14em] text-amber-300">VIABILIZA+AFRICA SUMMIT 2028</p>
              <p className="text-[11px] text-zinc-300">From Ideas to Bankable Projects · SADC &amp; África</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl border border-white/15 bg-white/5 p-1">
              <button
                type="button"
                onClick={() => setPortalMode("public")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  portalMode === "public" ? "bg-amber-400 text-zinc-950" : "text-zinc-200 hover:text-white"
                }`}
              >
                {t3("Portal Público & Inscrições", "Public Portal & Submissions", "Portail Public & Inscriptions")}
              </button>
              <button
                type="button"
                onClick={() => {
                  setPortalMode("staff");
                  if (!dashboard) void loadStaffWorkspace();
                }}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  portalMode === "staff" ? "bg-emerald-500 text-zinc-950" : "text-zinc-200 hover:text-white"
                }`}
              >
                <Lock className="h-3 w-3" />
                {t3("Área Gestores & Equipas", "Summit Staff Workspace", "Espace Équipes & Gestionnaires")}
              </button>
            </div>
            <LocaleSelector />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
        {portalMode === "public" ? (
          <div className="space-y-8">
            {/* Hero Carta Institucional */}
            <div className="rounded-3xl bg-gradient-to-br from-[#07162c] via-[#0a233d] to-[#044d3c] p-7 text-white shadow-xl sm:p-10">
              <div className="grid gap-6 lg:grid-cols-12 lg:items-center">
                <div className="space-y-3 lg:col-span-8">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300/40 bg-amber-400/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-amber-300">
                    <Calendar className="h-3.5 w-3.5" />
                    {t3(
                      "CARTA ESTRATÉGICA · PILOTO 2028 (2 DIAS · INFRAESTRUTURA 365 DIAS)",
                      "STRATEGIC CHARTER · 2028 PILOT (2 DAYS · 365-DAY PLATFORM)",
                      "CHARTE STRATÉGIQUE · PILOTE 2028 (2 JOURS · PLATEFORME 365 JOURS)",
                    )}
                  </span>
                  <h1 className="font-[family-name:var(--font-poppins)] text-3xl font-bold tracking-tight sm:text-4xl">
                    {t3(
                      "Portal Oficial do Viabiliza+Africa Summit 2028",
                      "Official Portal — Viabiliza+Africa Summit 2028",
                      "Portail Officiel — Viabiliza+Africa Summit 2028",
                    )}
                  </h1>
                  <p className="text-sm leading-relaxed text-emerald-50/90 sm:text-base">
                    {t3(
                      "Turning African Opportunities into Real Investments. Inscreva-se como delegado institucional, submeta projectos para o Comité de Investimento (Scoring 7 Critérios & Data Room) ou candidate-se a Patrocinador/Expositor.",
                      "Turning African Opportunities into Real Investments. Register as an institutional delegate, submit projects to the Investment Committee, or apply for Platinum/Gold/Silver sponsorship & exhibition stands.",
                      "Inscrivez-vous comme délégué, soumettez vos projets au Comité d'Investissement ou devenez Sponsor / Exposant.",
                    )}
                  </p>
                  <div className="flex flex-wrap gap-4 pt-1 text-xs text-teal-200">
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-amber-300" />
                      {t3(
                        "Gaborone (Botswana) · Windhoek (Namíbia) · Luanda (Angola)",
                        "Gaborone (Botswana) · Windhoek (Namibia) · Luanda (Angola)",
                        "Gaborone (Botswana) · Windhoek (Namibie) · Luanda (Angola)",
                      )}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-amber-300" />
                      {t3(
                        "Meta Piloto: 500 Participantes · 15 Países · USD 20M+ Pipeline",
                        "Pilot Target: 500 Delegates · 15 Countries · USD 20M+ Pipeline",
                        "Objectif Pilote : 500 Participants · 15 Pays · Pipeline USD 20M+",
                      )}
                    </span>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3 lg:col-span-4">
                  {[
                    { label: t3("Delegados Inscritos", "Registered Delegates", "Délégués Inscrits"), val: String(charter?.public_kpis.delegates_total ?? 0) },
                    { label: t3("Projectos em Pipeline", "Submitted Projects", "Projets Soumis"), val: String(charter?.public_kpis.projects_total ?? 0) },
                    { label: t3("Países Alcançados", "Countries Reached", "Pays Représentés"), val: String(charter?.public_kpis.countries_represented ?? 0) },
                    { label: t3("Patrocinadores & Stands", "Sponsors & Stands", "Sponsors & Stands"), val: String(charter?.public_kpis.sponsors_count ?? 0) },
                  ].map((s) => (
                    <div key={s.label} className="rounded-2xl border border-white/10 bg-white/10 p-3.5">
                      <p className="text-2xl font-bold text-amber-300">{s.val}</p>
                      <p className="mt-0.5 text-[11px] text-zinc-200">{s.label}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Agenda 2 Dias + Formulários Públicos */}
            <div className="grid gap-6 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-5">
                <Card className="space-y-3">
                  <h2 className="text-base font-bold text-zinc-900">
                    {t3("Estrutura Operacional (2 Dias)", "Operational Program (2 Days)", "Programme Opérationnel (2 Jours)")}
                  </h2>
                  <div className="rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-xs space-y-1">
                    <p className="font-bold text-teal-900">
                      {t3(
                        "DIA 1 — Estratégia, Investimento & Corredores",
                        "DAY 1 — Strategy, Investment & Corridors",
                        "JOUR 1 — Stratégie, Investissement & Corridors",
                      )}
                    </p>
                    <p className="text-zinc-600">
                      {t3(
                        "Abertura Oficial · Sessão Ministerial SADC · Africa Investment & Project Preparation (Track 1) · Infrastructure & Corridors: Lobito, Walvis Bay, Nacala (Track 2) · Project Finance & Reuniões B2B/G2B.",
                        "Official Opening · SADC Ministerial Session · Africa Investment & Project Preparation (Track 1) · Infrastructure & Corridors: Lobito, Walvis Bay, Nacala (Track 2) · Project Finance & B2B/G2B Meetings.",
                        "Ouverture Officielle · Session Ministérielle SADC · Africa Investment & Project Preparation (Track 1) · Infrastructures & Corridors : Lobito, Walvis Bay, Nacala (Track 2) · Project Finance & Réunions B2B/G2B.",
                      )}
                    </p>
                  </div>
                  <div className="rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-xs space-y-1">
                    <p className="font-bold text-teal-900">
                      {t3(
                        "DIA 2 — Cadeias de Valor, Inovação & MoUs",
                        "DAY 2 — Value Chains, Innovation & MoUs",
                        "JOUR 2 — Chaînes de Valeur, Innovation & MoU",
                      )}
                    </p>
                    <p className="text-zinc-600">
                      {t3(
                        "Value Chains & Industrialisation (Track 3) · African Innovation & University Commercialisation (Track 4) · Pitch Final Projectos Cat. A · Assinatura de MoUs & Investor Roundtables.",
                        "Value Chains & Industrialisation (Track 3) · African Innovation & University Commercialisation (Track 4) · Final Pitch Cat. A Projects · MoU Signings & Investor Roundtables.",
                        "Chaînes de Valeur & Industrialisation (Track 3) · Innovation Africaine & Valorisation Universitaire (Track 4) · Pitch Final Projets Cat. A · Signature de MoU & Tables Rondes Investisseurs.",
                      )}
                    </p>
                  </div>
                </Card>

                <Card className="space-y-3">
                  <h3 className="text-sm font-bold text-zinc-900">
                    {t3("Categorias de Participação & Patrocínio", "Participation & Sponsorship Tiers", "Catégories & Sponsoring")}
                  </h3>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-2.5">
                      <p className="font-bold text-amber-900">Platinum Sponsor</p>
                      <p className="font-mono text-amber-800">{t3("USD 25.000 (2 vagas)", "USD 25,000 (2 slots)", "USD 25 000 (2 places)")}</p>
                    </div>
                    <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-2.5">
                      <p className="font-bold text-amber-900">Gold Sponsor</p>
                      <p className="font-mono text-amber-800">{t3("USD 10.000 (4 vagas)", "USD 10,000 (4 slots)", "USD 10 000 (4 places)")}</p>
                    </div>
                    <div className="rounded-xl border border-zinc-200 bg-zinc-50 p-2.5">
                      <p className="font-bold text-zinc-900">Silver Sponsor</p>
                      <p className="font-mono text-zinc-700">{t3("USD 3.000 · Stand USD 1.000", "USD 3,000 · Booth USD 1,000", "USD 3 000 · Stand USD 1 000")}</p>
                    </div>
                    <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-2.5">
                      <p className="font-bold text-teal-900">{t3("Delegado / Projectos", "Delegate / Projects", "Délégué / Projets")}</p>
                      <p className="font-mono text-teal-800">{t3("USD 150 · Isenções institucionais", "USD 150 · Institutional waivers", "USD 150 · Exonérations inst.")}</p>
                    </div>
                  </div>
                </Card>
              </div>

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
                          onClick={() => setPublicTab(tb.id as typeof publicTab)}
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
                            <select value={regCat} onChange={(e) => setRegCat(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs">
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
                            <select value={regPass} onChange={(e) => setRegPass(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs">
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
                          <select value={regTrack} onChange={(e) => setRegTrack(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs">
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
                          <select value={prjTrack} onChange={(e) => setPrjTrack(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs">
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
                          <select value={spTier} onChange={(e) => setSpTier(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs">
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
                              className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs"
                            >
                              <option value="professional_order">{t3("Ordem Profissional (OEA, OCPCA, OEAng)", "Professional Order", "Ordre Professionnel")}</option>
                              <option value="university">{t3("Universidade / Centro de Investigação", "University / Research Center", "Université / R&D")}</option>
                              <option value="bank">{t3("Banco Comercial / Desenvolvimento", "Commercial / Development Bank", "Banque")}</option>
                              <option value="dfi">{t3("Instituição Multilateral (DFI)", "Multilateral / DFI", "IFI")}</option>
                              <option value="government">{t3("Governo / Ministério / Agência", "Government / Ministry", "Gouvernement / Ministère")}</option>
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
            </div>

            <LandingPartnersFeed compact />
          </div>
        ) : staffLoading ? (
          <PageLoader message={t3("A autenticar ambiente Summit...", "Loading Summit workspace...", "Chargement de l'espace Sommet...")} />
        ) : !dashboard ? (
          /* Login Independente das Equipas e Gestores Summit */
          <div className="mx-auto max-w-md py-10">
            <Card className="space-y-5 p-6 sm:p-8 shadow-xl">
              <div className="text-center space-y-2">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#07162c] text-amber-300">
                  <KeyRound className="h-6 w-6" />
                </div>
                <h1 className="text-xl font-bold text-zinc-900">
                  {t3("Ambiente da Equipa Summit 2028", "Summit 2028 Team Workspace", "Espace Équipe Sommet 2028")}
                </h1>
                <p className="text-xs leading-relaxed text-zinc-500">
                  {t3(
                    "Entre com o e-mail e a senha atribuída pelo Director do Summit ou Administrador ViabilizA+ para aceder às suas funções específicas.",
                    "Sign in with your dedicated Summit manager email and password to access your assigned tasks.",
                    "Connectez-vous avec votre e-mail et mot de passe dédié au Sommet pour accéder à vos missions.",
                  )}
                </p>
              </div>

              <form onSubmit={(e) => void handleStaffLogin(e)} className="space-y-3">
                <Input
                  label={t3("E-mail do Gestor Summit", "Summit Manager Email", "E-mail Gestionnaire")}
                  type="email"
                  placeholder="gestor@viabiliza-africa.com"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  required
                />
                <Input
                  label={t3("Senha de Acesso", "Password", "Mot de passe")}
                  type="password"
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  required
                />
                <Button type="submit" loading={loggingIn} className="w-full justify-center">
                  <ShieldCheck className="h-4 w-4" />
                  {t3("Entrar no Ambiente Summit", "Enter Summit Workspace", "Accéder à l'Espace Sommet")}
                </Button>
              </form>

              <p className="rounded-xl border border-zinc-200 bg-zinc-50 p-3 text-[11px] text-zinc-600">
                {t3(
                  "Administradores da plataforma ViabilizA+ que estejam com sessão iniciada têm entrada directa de supervisão para criar os primeiros gestores e emitir as respectivas senhas.",
                  "Signed-in ViabilizA+ SaaS administrators have direct supervisory access to bootstrap Summit team members and issue credentials.",
                  "Les administrateurs SaaS connectés disposent d'un accès direct de supervision pour créer les premiers gestionnaires.",
                )}
              </p>
            </Card>
          </div>
        ) : (
          /* Workspace Autenticado & Segregado por Permissões Summit */
          <div className="space-y-6">
            {dashboard.migration_required ? (
              <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
                <p className="font-bold">
                  {t3(
                    "Migração SQL pendente no Supabase: execute o ficheiro 064_summit_2028_independent_portal.sql para persistir equipas, inscrições, scoring e patrocínios.",
                    "Pending Supabase SQL migration: run 064_summit_2028_independent_portal.sql to persist teams, delegates, scoring and sponsorships.",
                    "Migration SQL Supabase en attente : exécutez 064_summit_2028_independent_portal.sql.",
                  )}
                </p>
              </div>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-4 shadow-xs">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#07162c] text-amber-300 font-bold text-sm">
                  {dashboard.actor.full_name.slice(0, 2).toUpperCase()}
                </span>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-bold text-zinc-900">{dashboard.actor.full_name}</p>
                    <Badge variant="success">{dashboard.actor.summit_role}</Badge>
                    <Badge variant="info">{dashboard.actor.actor_type === "platform_admin" ? "SaaS Admin Supervision" : "Summit Staff"}</Badge>
                  </div>
                  <p className="text-xs text-zinc-500">
                    {dashboard.actor.email} · {dashboard.actor.permissions.join(", ")}
                  </p>
                </div>
              </div>
              {dashboard.actor.actor_type === "summit_member" ? (
                <Button type="button" size="sm" variant="outline" onClick={handleStaffLogout}>
                  <LogOut className="h-3.5 w-3.5" />
                  {t3("Terminar Sessão Summit", "Sign Out Summit", "Déconnexion")}
                </Button>
              ) : null}
            </div>

            {/* Navegação interna filtrada pelo perfil do gestor */}
            <div className="flex flex-wrap gap-2">
              <Button type="button" size="sm" variant={staffTab === "overview" ? "primary" : "outline"} onClick={() => setStaffTab("overview")}>
                <Sparkles className="h-3.5 w-3.5" />
                {t3("Visão & Orçamento", "Overview & Budget", "Vue & Budget")}
              </Button>
              {perms.has("manage_delegates") || perms.has("view_analytics") ? (
                <Button type="button" size="sm" variant={staffTab === "delegates" ? "primary" : "outline"} onClick={() => setStaffTab("delegates")}>
                  <Users className="h-3.5 w-3.5" />
                  {t3("Inscrições & Delegados", "Delegates", "Délégués")} ({registrations.length})
                </Button>
              ) : null}
              {perms.has("evaluate_projects") || perms.has("manage_datarooms") || perms.has("view_analytics") ? (
                <Button type="button" size="sm" variant={staffTab === "projects" ? "primary" : "outline"} onClick={() => setStaffTab("projects")}>
                  <ClipboardCheck className="h-3.5 w-3.5" />
                  {t3("Comité & Scoring (7 Critérios)", "Project Scoring", "Scoring Projets")} ({projects.length})
                </Button>
              ) : null}
              {perms.has("manage_sponsors") || perms.has("manage_budget") || perms.has("view_analytics") ? (
                <Button type="button" size="sm" variant={staffTab === "sponsors" ? "primary" : "outline"} onClick={() => setStaffTab("sponsors")}>
                  <Award className="h-3.5 w-3.5" />
                  {t3("Patrocínios & Stands", "Sponsors & Stands", "Sponsors & Stands")} ({sponsors.length})
                </Button>
              ) : null}
              {perms.has("manage_sponsors") || perms.has("manage_budget") || perms.has("view_analytics") ? (
                <Button type="button" size="sm" variant={staffTab === "partnerships" ? "primary" : "outline"} onClick={() => setStaffTab("partnerships")}>
                  <Handshake className="h-3.5 w-3.5" />
                  {t3("Parcerias Institucionais", "Institutional Partnerships", "Partenariats")}
                </Button>
              ) : null}
              {perms.has("manage_team") ? (
                <Button type="button" size="sm" variant={staffTab === "team" ? "primary" : "outline"} onClick={() => setStaffTab("team")}>
                  <Briefcase className="h-3.5 w-3.5" />
                  {t3("Equipa & Senhas", "Team & Passwords", "Équipe & Accès")} ({teamMembers.length})
                </Button>
              ) : null}
            </div>

            {staffTab === "overview" ? (
              <div className="space-y-5">
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {[
                    {
                      label: t3("Delegados (Aprov. / Total)", "Delegates (Appr. / Total)", "Délégués"),
                      value: `${dashboard.kpis.delegates_approved} / ${dashboard.kpis.delegates_total}`,
                      sub: `${dashboard.kpis.delegates_checked_in} check-in · ${dashboard.kpis.countries_represented} ${t3("países", "countries", "pays")}`,
                    },
                    {
                      label: t3("Pipeline de Projectos (Cat. A/B/C)", "Projects Pipeline (A/B/C)", "Projets (Cat A/B/C)"),
                      value: `${dashboard.kpis.projects_cat_a}A · ${dashboard.kpis.projects_cat_b}B · ${dashboard.kpis.projects_cat_c}C`,
                      sub: `CAPEX USD ${dashboard.kpis.pipeline_capex_usd.toLocaleString(intlLocale)}`,
                    },
                    {
                      label: t3("Receita Realizada / MoUs", "Realized Revenue / MoUs", "Recettes / MoU"),
                      value: `USD ${dashboard.kpis.total_revenue_realized_usd.toLocaleString(intlLocale)}`,
                      sub: `${t3("Comprometido MoU:", "Committed MoU:", "Engagé MoU :")} USD ${dashboard.kpis.mou_committed_usd.toLocaleString(intlLocale)}`,
                    },
                    {
                      label: t3("Equipa & Patrocinadores", "Team & Sponsors", "Équipe & Sponsors"),
                      value: `${dashboard.kpis.team_members_count} ${t3("gestores", "managers", "gestionnaires")}`,
                      sub: `${dashboard.kpis.sponsors_count} ${t3("parceiros", "partners", "partenaires")} · USD ${dashboard.kpis.sponsors_pledged_usd.toLocaleString(intlLocale)}`,
                    },
                  ].map((k) => (
                    <Card key={k.label} className="space-y-1">
                      <p className="text-xs font-medium text-zinc-500">{k.label}</p>
                      <p className="text-xl font-bold text-zinc-900">{k.value}</p>
                      <p className="text-[11px] text-zinc-500">{k.sub}</p>
                    </Card>
                  ))}
                </div>

                <div className="grid gap-5 lg:grid-cols-2">
                  <Card className="space-y-3">
                    <h3 className="text-sm font-bold text-zinc-900">
                      {t3("Orçamento do Piloto (Carta Sec. 16–17) — Base USD", "Pilot Budget (Charter Sec. 16–17) — Base USD", "Budget Pilote (Charte Sec. 16–17) — Base USD")} {dashboard.pilot_budget.base_expenses_usd.toLocaleString(intlLocale)}
                    </h3>
                    <div className="space-y-2 text-xs">
                      {dashboard.pilot_budget.expense_blocks.map((eb) => {
                        const lbl = PILOT_BUDGET_LABELS[eb.key];
                        return (
                          <div key={eb.key} className="flex items-center justify-between border-b border-zinc-100 pb-1.5">
                            <span className="text-zinc-700">{lbl ? t3(lbl.pt, lbl.en, lbl.fr) : eb.label_pt}</span>
                            <span className="font-mono font-semibold text-zinc-900">USD {eb.usd.toLocaleString(intlLocale)}</span>
                          </div>
                        );
                      })}
                    </div>
                  </Card>

                  <Card className="space-y-3">
                    <h3 className="text-sm font-bold text-zinc-900">
                      {t3("Receitas Projectadas (Carta Sec. 18–22) — USD", "Projected Revenue (Charter Sec. 18–22) — USD", "Recettes Projetées (Charte Sec. 18–22) — USD")} {dashboard.pilot_budget.projected_revenue_usd.toLocaleString(intlLocale)} (+{dashboard.pilot_budget.projected_margin_pct}%)
                    </h3>
                    <div className="space-y-2 text-xs">
                      {dashboard.pilot_budget.revenue_targets.map((rt) => {
                        const lbl = PILOT_BUDGET_LABELS[rt.key];
                        return (
                          <div key={rt.key} className="flex items-center justify-between border-b border-zinc-100 pb-1.5">
                            <span className="text-zinc-700">{lbl ? t3(lbl.pt, lbl.en, lbl.fr) : rt.label_pt}</span>
                            <span className="font-mono font-semibold text-emerald-700">USD {rt.usd.toLocaleString(intlLocale)}</span>
                          </div>
                        );
                      })}
                    </div>
                    <p className="text-[11px] text-zinc-500">
                      {t3("Excedente operacional preliminar: USD", "Preliminary operating surplus: USD", "Excédent d'exploitation préliminaire : USD")} {dashboard.pilot_budget.projected_surplus_usd.toLocaleString(intlLocale)}
                    </p>
                  </Card>
                </div>
              </div>
            ) : null}

            {staffTab === "delegates" ? (
              <Card className="space-y-3">
                <h3 className="text-base font-bold text-zinc-900">
                  {t3("Gestão de Inscrições & Credenciais Summit 2028", "Summit 2028 Registration & Credentials", "Gestion des Inscriptions & Badges Sommet 2028")}
                </h3>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-zinc-200 text-xs">
                    <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                      <tr>
                        <th className="px-3 py-2">{t3("Badge / Nome", "Badge / Name", "Badge / Nom")}</th>
                        <th className="px-3 py-2">{t3("Organização & País", "Organization & Country", "Organisation & Pays")}</th>
                        <th className="px-3 py-2">{t3("Categoria / Passe", "Category / Pass", "Catégorie / Pass")}</th>
                        <th className="px-3 py-2">{t3("Pagamento & Estado", "Payment & Status", "Paiement & Statut")}</th>
                        <th className="px-3 py-2">{t3("Acções", "Actions", "Actions")}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-100">
                      {registrations.map((r) => (
                        <tr key={r.id}>
                          <td className="px-3 py-2">
                            <p className="font-mono text-[11px] font-bold text-teal-700">{r.badge_code}</p>
                            <p className="font-semibold text-zinc-900">{r.full_name}</p>
                            <p className="text-[11px] text-zinc-500">{r.email}</p>
                          </td>
                          <td className="px-3 py-2">
                            <p>{r.organization || "—"}</p>
                            <p className="text-[11px] text-zinc-500">{r.country} · {r.summit_track}</p>
                          </td>
                          <td className="px-3 py-2">
                            <Badge variant="default">{r.stakeholder_category}</Badge>
                            <p className="mt-1 text-[11px] text-zinc-500">{r.pass_type} (${r.fee_usd})</p>
                          </td>
                          <td className="px-3 py-2 space-y-1">
                            <Badge variant={r.registration_status === "checked_in" ? "success" : r.registration_status === "approved" ? "info" : "warning"}>
                              {r.registration_status}
                            </Badge>
                            <p className="text-[11px] text-zinc-500">Pay: {r.payment_status}</p>
                          </td>
                          <td className="px-3 py-2">
                            {perms.has("manage_delegates") ? (
                              <div className="flex flex-wrap gap-1">
                                <Button type="button" size="sm" variant="outline" onClick={() => void handleUpdateRegistration(r.id, { registration_status: "approved" })}>
                                  {t3("Aprovar", "Approve", "Approuver")}
                                </Button>
                                <Button type="button" size="sm" variant="outline" onClick={() => void handleUpdateRegistration(r.id, { registration_status: "checked_in", payment_status: r.fee_waived ? "waived" : "paid" })}>
                                  Check-in
                                </Button>
                                {!r.fee_waived ? (
                                  <Button type="button" size="sm" variant="ghost" onClick={() => void handleUpdateRegistration(r.id, { fee_waived: true })}>
                                    {t3("Isentar", "Waive Fee", "Exonérer")}
                                  </Button>
                                ) : null}
                              </div>
                            ) : null}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            ) : null}

            {staffTab === "projects" ? (
              <div className="space-y-4">
                {evalTarget ? (
                  <Card className="border-2 border-teal-500 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-xs font-bold uppercase text-teal-700">
                          {t3("Comité Técnico — Scoring Oficial (Carta Secção 12)", "Technical Committee — Official Scoring (Charter Sec. 12)", "Comité Technique — Scoring Officiel (Charte Sec. 12)")}
                        </p>
                        <h3 className="text-base font-bold text-zinc-900">
                          {evalTarget.submission_code} · {evalTarget.project_title}
                        </h3>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={previewCategory === "A" ? "success" : previewCategory === "B" ? "warning" : "danger"}>
                          Cat. {previewCategory} ({liveWeightedPreview.toFixed(1)} / 100)
                        </Badge>
                        <Button type="button" size="sm" variant="ghost" onClick={() => setEvalTarget(null)}>
                          {t3("Fechar", "Close", "Fermer")}
                        </Button>
                      </div>
                    </div>

                    <form onSubmit={(e) => void handleSaveEvaluation(e)} className="space-y-4">
                      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                        {(
                          [
                            ["score_financial_25", t3("Viabilidade Económico-Financeira (25%)", "Economic & Financial Viability (25%)", "Viabilité Économique & Financière (25%)")],
                            ["score_technical_15", t3("Viabilidade Técnica & Operacional (15%)", "Technical & Operational Viability (15%)", "Viabilité Technique & Opérationnelle (15%)")],
                            ["score_market_15", t3("Potencial de Mercado (15%)", "Market Potential (15%)", "Potentiel de Marché (15%)")],
                            ["score_employment_15", t3("Impacto Económico & Emprego (15%)", "Economic Impact & Jobs (15%)", "Impact Économique & Emploi (15%)")],
                            ["score_regional_10", t3("Integração Regional & Cadeias (10%)", "Regional Integration & Chains (10%)", "Intégration Régionale & Chaînes (10%)")],
                            ["score_esg_10", t3("Sustentabilidade Ambiental & ESG (10%)", "Environmental & ESG (10%)", "Durabilité & ESG (10%)")],
                            ["score_governance_10", t3("Capacidade Promotor & Governação (10%)", "Promoter & Governance (10%)", "Capacité Promoteur & Gouvernance (10%)")],
                          ] as const
                        ).map(([key, label]) => (
                          <div key={key} className="rounded-xl border border-zinc-200 p-2.5">
                            <div className="flex justify-between font-medium text-zinc-700">
                              <span>{label}</span>
                              <span className="font-mono font-bold">{evalScores[key]}</span>
                            </div>
                            <input
                              type="range"
                              min={0}
                              max={100}
                              value={evalScores[key]}
                              onChange={(e) =>
                                setEvalScores((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                              }
                              className="mt-2 w-full accent-teal-700"
                            />
                          </div>
                        ))}
                      </div>

                      <div className="grid gap-3 sm:grid-cols-4">
                        <div>
                          <label className="mb-1 block text-xs font-medium text-zinc-700">
                            {t3("Fase (Ciclo 7 Fases)", "Phase (7-Stage Cycle)", "Phase (Cycle 7 Étapes)")}
                          </label>
                          <select
                            value={evalScores.pipeline_phase}
                            onChange={(e) => setEvalScores((p) => ({ ...p, pipeline_phase: e.target.value }))}
                            className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs"
                          >
                            {PHASES.map((ph) => (
                              <option key={ph.id} value={ph.id}>{t3(ph.pt, ph.en, ph.fr)}</option>
                            ))}
                          </select>
                        </div>
                        <Input
                          label={t3("Link Data Room / IM", "Data Room / IM Link", "Lien Data Room / IM")}
                          placeholder="https://..."
                          value={evalScores.dataroom_url}
                          onChange={(e) => setEvalScores((p) => ({ ...p, dataroom_url: e.target.value }))}
                        />
                        <Input
                          label={t3("Slot Pitch / Mesa Redonda", "Pitch / Roundtable Slot", "Créneau Pitch / Table Ronde")}
                          placeholder={t3("Dia 2 · 11h00 · Sala SADC", "Day 2 · 11:00 · SADC Hall", "Jour 2 · 11h00 · Salle SADC")}
                          value={evalScores.pitch_slot}
                          onChange={(e) => setEvalScores((p) => ({ ...p, pitch_slot: e.target.value }))}
                        />
                        <Input
                          label={t3("MoU Comprometido (USD)", "Committed MoU (USD)", "MoU Engagé (USD)")}
                          type="number"
                          value={evalScores.mou_committed_usd}
                          onChange={(e) => setEvalScores((p) => ({ ...p, mou_committed_usd: Number(e.target.value) || 0 }))}
                        />
                      </div>

                      <Textarea
                        label={t3("Notas do Comité Técnico (Due Diligence / Condições)", "Technical Committee Notes (Due Diligence / Conditions)", "Notes du Comité Technique (Due Diligence)")}
                        rows={2}
                        value={evalScores.committee_notes}
                        onChange={(e) => setEvalScores((p) => ({ ...p, committee_notes: e.target.value }))}
                      />

                      <div className="flex justify-end">
                        <Button type="submit" loading={savingEval}>
                          {t3("Guardar Scoring & Classificação", "Save Score & Classification", "Enregistrer Scoring & Catégorie")}
                        </Button>
                      </div>
                    </form>
                  </Card>
                ) : null}

                <Card className="space-y-3">
                  <h3 className="text-base font-bold text-zinc-900">
                    {t3("Pipeline de Projectos (Scoring 7 Critérios & Categorias A/B/C)", "Projects Pipeline (7-Criteria Scoring & Cat. A/B/C)", "Pipeline Projets (Scoring 7 Critères & Cat. A/B/C)")}
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-zinc-200 text-xs">
                      <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                        <tr>
                          <th className="px-3 py-2">{t3("Código / Projecto", "Code / Project", "Code / Projet")}</th>
                          <th className="px-3 py-2">{t3("País & Track", "Country & Track", "Pays & Axe")}</th>
                          <th className="px-3 py-2">{t3("CAPEX / MoU (USD)", "CAPEX / MoU (USD)", "CAPEX / MoU (USD)")}</th>
                          <th className="px-3 py-2">{t3("Score & Categoria", "Score & Tier", "Score & Catégorie")}</th>
                          <th className="px-3 py-2">{t3("Fase / Data Room", "Phase / Data Room", "Phase / Data Room")}</th>
                          <th className="px-3 py-2">{t3("Acção", "Action", "Action")}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-100">
                        {projects.map((p) => (
                          <tr key={p.id}>
                            <td className="px-3 py-2.5">
                              <p className="font-mono text-[11px] font-bold text-teal-700">{p.submission_code}</p>
                              <p className="font-semibold text-zinc-900">{p.project_title}</p>
                              <p className="text-[11px] text-zinc-500">{p.promoter_name} · {p.promoter_email}</p>
                            </td>
                            <td className="px-3 py-2.5">
                              <p className="font-semibold">{p.country}</p>
                              <p className="text-[11px] text-zinc-500">{p.summit_track}</p>
                            </td>
                            <td className="px-3 py-2.5 font-mono">
                              <p>${Number(p.capex_usd || 0).toLocaleString()}</p>
                              {Number(p.mou_committed_usd || 0) > 0 ? (
                                <p className="text-[11px] text-emerald-700">MoU: ${Number(p.mou_committed_usd).toLocaleString()}</p>
                              ) : null}
                            </td>
                            <td className="px-3 py-2.5">
                              <Badge variant={p.maturity_category === "A" ? "success" : p.maturity_category === "B" ? "warning" : "danger"}>
                                Cat. {p.maturity_category} · {Number(p.weighted_score || 0).toFixed(1)}%
                              </Badge>
                            </td>
                            <td className="px-3 py-2.5">
                              <p>{p.pipeline_phase}</p>
                              {p.dataroom_url ? (
                                <a href={p.dataroom_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[11px] text-teal-700 hover:underline">
                                  Data Room <ExternalLink className="h-3 w-3" />
                                </a>
                              ) : null}
                            </td>
                            <td className="px-3 py-2.5">
                              {perms.has("evaluate_projects") || perms.has("manage_datarooms") ? (
                                <Button
                                  type="button"
                                  size="sm"
                                  variant="outline"
                                  onClick={() => {
                                    setEvalTarget(p);
                                    setEvalScores({
                                      score_financial_25: Number(p.score_financial_25 || 0),
                                      score_technical_15: Number(p.score_technical_15 || 0),
                                      score_market_15: Number(p.score_market_15 || 0),
                                      score_employment_15: Number(p.score_employment_15 || 0),
                                      score_regional_10: Number(p.score_regional_10 || 0),
                                      score_esg_10: Number(p.score_esg_10 || 0),
                                      score_governance_10: Number(p.score_governance_10 || 0),
                                      pipeline_phase: p.pipeline_phase,
                                      dataroom_url: p.dataroom_url || "",
                                      pitch_slot: p.pitch_slot || "",
                                      mou_committed_usd: Number(p.mou_committed_usd || 0),
                                      committee_notes: p.committee_notes || "",
                                    });
                                  }}
                                >
                                  {t3("Avaliar / Editar", "Score / Edit", "Évaluer / Éditer")}
                                </Button>
                              ) : null}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </div>
            ) : null}

            {staffTab === "sponsors" ? (
              <Card className="space-y-3">
                <h3 className="text-base font-bold text-zinc-900">
                  {t3("Patrocinadores, Stands & Parceiros Institucionais", "Sponsors, Booths & Institutional Partners", "Sponsors, Stands & Partenaires Institutionnels")}
                </h3>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-zinc-200 text-xs">
                    <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                      <tr>
                        <th className="px-3 py-2">{t3("Organização", "Organization", "Organisation")}</th>
                        <th className="px-3 py-2">{t3("Categoria", "Tier", "Catégorie")}</th>
                        <th className="px-3 py-2">{t3("Compromisso / Pago (USD)", "Pledged / Paid (USD)", "Engagé / Payé (USD)")}</th>
                        <th className="px-3 py-2">{t3("Estado", "Status", "Statut")}</th>
                        <th className="px-3 py-2">{t3("Acções", "Actions", "Actions")}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-100">
                      {sponsors.map((sp) => (
                        <tr key={sp.id}>
                          <td className="px-3 py-2.5">
                            <p className="font-semibold text-zinc-900">{sp.organization_name}</p>
                            <p className="text-[11px] text-zinc-500">{sp.contact_name || "—"} · {sp.contact_email} ({sp.country})</p>
                          </td>
                          <td className="px-3 py-2.5">
                            <Badge variant="info">{sp.tier}</Badge>
                            {sp.stand_code ? <p className="mt-1 font-mono text-[11px]">Stand: {sp.stand_code}</p> : null}
                          </td>
                          <td className="px-3 py-2.5 font-mono">
                            ${Number(sp.pledged_usd).toLocaleString()} /{" "}
                            <span className="text-emerald-700">${Number(sp.paid_usd).toLocaleString()}</span>
                          </td>
                          <td className="px-3 py-2.5">
                            <Badge variant={sp.status === "paid" || sp.status === "confirmed" ? "success" : "warning"}>{sp.status}</Badge>
                          </td>
                          <td className="px-3 py-2.5">
                            {perms.has("manage_sponsors") || perms.has("manage_budget") ? (
                              <div className="flex flex-wrap gap-1">
                                <Button type="button" size="sm" variant="outline" onClick={() => void handleUpdateSponsor(sp.id, { status: "confirmed" })}>
                                  {t3("Confirmar", "Confirm", "Confirmer")}
                                </Button>
                                <Button type="button" size="sm" variant="outline" onClick={() => void handleUpdateSponsor(sp.id, { status: "paid", paid_usd: sp.pledged_usd })}>
                                  {t3("Marcar Pago", "Mark Paid", "Marquer Payé")}
                                </Button>
                              </div>
                            ) : null}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            ) : null}

            {staffTab === "partnerships" ? (
              <PartnershipsManagerCard
                mode="summit"
                canEdit={perms.has("manage_sponsors") || perms.has("manage_budget")}
                onPublicFeedUpdated={() => void loadCharter()}
              />
            ) : null}

            {staffTab === "team" && perms.has("manage_team") ? (
              <div className="space-y-5">
                <Card className="space-y-4">
                  <div className="flex items-center gap-2">
                    <UserPlus className="h-5 w-5 text-teal-700" />
                    <div>
                      <h3 className="text-base font-bold text-zinc-900">
                        {t3("Emitir Credencial e Senha para Gestor Summit 2028", "Issue Summit 2028 Manager Credential & Password", "Créer un Accès Gestionnaire Sommet 2028")}
                      </h3>
                      <p className="text-xs text-zinc-500">
                        {t3(
                          "Cada membro acede ao seu ambiente independente em /summit com as permissões exactas abaixo atribuídas.",
                          "Each team member accesses their independent workspace at /summit with the exact permissions assigned below.",
                          "Chaque membre accède à son espace dédié sur /summit avec les droits définis ci-dessous.",
                        )}
                      </p>
                    </div>
                  </div>
                  <form onSubmit={(e) => void handleCreateTeamMember(e)} className="space-y-4">
                    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                      <Input label={t3("Nome Completo *", "Full Name *", "Nom Complet *")} value={tmName} onChange={(e) => setTmName(e.target.value)} required />
                      <Input label="E-mail *" type="email" value={tmEmail} onChange={(e) => setTmEmail(e.target.value)} required />
                      <Input label={t3("Senha Inicial *", "Initial Password *", "Mot de passe initial *")} type="password" value={tmPassword} onChange={(e) => setTmPassword(e.target.value)} required />
                      <Input label={t3("Departamento / Área", "Department / Track", "Département")} placeholder={t3("Comité Técnico, Patrocínios...", "Committee, Sponsors...", "Comité, Sponsors...")} value={tmDept} onChange={(e) => setTmDept(e.target.value)} />
                    </div>
                    <div className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-zinc-700">
                          {t3("Função Institucional no Summit", "Summit Institutional Role", "Rôle Institutionnel au Sommet")}
                        </label>
                        <select
                          value={tmRole}
                          onChange={(e) => {
                            const r = e.target.value as SummitRole;
                            setTmRole(r);
                            const defPerms = dashboard.role_definitions[r]?.permissions;
                            if (defPerms) setTmPerms(defPerms);
                          }}
                          className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs"
                        >
                          {ROLE_OPTIONS.map((ro) => (
                            <option key={ro.id} value={ro.id}>{t3(ro.pt, ro.en, ro.fr)}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-zinc-700">
                          {t3("Funções & Tarefas Atribuídas", "Assigned Tasks & Permissions", "Droits & Tâches Assignés")}
                        </label>
                        <div className="grid grid-cols-2 gap-1.5 text-xs">
                          {ALL_PERM_OPTIONS.map((po) => {
                            const checked = tmPerms.includes(po.id);
                            return (
                              <label key={po.id} className="flex items-center gap-1.5 text-zinc-700">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={(e) =>
                                    setTmPerms((prev) =>
                                      e.target.checked ? [...prev, po.id] : prev.filter((x) => x !== po.id),
                                    )
                                  }
                                />
                                <span>{t3(po.pt, po.en, po.fr)}</span>
                              </label>
                            );
                          })}
                        </div>
                      </div>
                    </div>
                    <Button type="submit" loading={creatingMember}>
                      <KeyRound className="h-4 w-4" />
                      {t3("Criar Acesso & Senha do Gestor", "Create Manager Account & Password", "Créer Accès & Mot de passe")}
                    </Button>
                  </form>
                </Card>

                <Card className="space-y-3">
                  <h3 className="text-sm font-bold text-zinc-900">
                    {t3("Equipa e Gestores Registados no Summit 2028", "Registered Summit 2028 Team & Managers", "Équipe & Gestionnaires Sommet 2028")}
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-zinc-200 text-xs">
                      <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                        <tr>
                          <th className="px-3 py-2">{t3("Gestor", "Manager", "Gestionnaire")}</th>
                          <th className="px-3 py-2">{t3("Função & Departamento", "Role & Department", "Rôle & Département")}</th>
                          <th className="px-3 py-2">{t3("Permissões", "Permissions", "Droits")}</th>
                          <th className="px-3 py-2">{t3("Estado", "Status", "Statut")}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-100">
                        {teamMembers.map((m) => (
                          <tr key={m.id}>
                            <td className="px-3 py-2.5">
                              <p className="font-semibold text-zinc-900">{m.full_name}</p>
                              <p className="text-[11px] text-zinc-500">{m.email}</p>
                            </td>
                            <td className="px-3 py-2.5">
                              <Badge variant="info">{m.summit_role}</Badge>
                              <p className="mt-0.5 text-[11px] text-zinc-500">{m.department || "—"}</p>
                            </td>
                            <td className="px-3 py-2.5">
                              <div className="flex flex-wrap gap-1">
                                {m.permissions.map((p) => (
                                  <span key={p} className="rounded bg-zinc-100 px-1.5 py-0.5 text-[10px] font-medium text-zinc-700">
                                    {p}
                                  </span>
                                ))}
                              </div>
                            </td>
                            <td className="px-3 py-2.5">
                              <Button
                                type="button"
                                size="sm"
                                variant="outline"
                                onClick={async () => {
                                  await summitApi.updateTeamMember(m.id, { is_active: !m.is_active });
                                  await loadStaffWorkspace();
                                }}
                              >
                                {m.is_active
                                  ? t3("Activo (Desactivar)", "Active (Deactivate)", "Actif (Désactiver)")
                                  : t3("Inactivo (Activar)", "Inactive (Activate)", "Inactif (Activer)")}
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </div>
            ) : null}
          </div>
        )}
      </main>
    </div>
  );
}
