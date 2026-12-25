"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { ArrowLeft, Award, Briefcase, Building2, Calendar, ClipboardCheck, ExternalLink, Globe2, Handshake, KeyRound, Lock, LogOut, MapPin, ShieldCheck, SlidersHorizontal, UserPlus, Users } from "lucide-react";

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
import { LandingPartnersFeed } from "@/features/marketing/components/landing-partners-feed";
import { PartnershipsManagerCard } from "@/features/partnerships/components/partnerships-manager-card";
import {
  ALL_PERM_OPTIONS,
  PHASES,
  PILOT_BUDGET_LABELS,
  ROLE_OPTIONS,
} from "@/features/summit/components/summit-portal-constants";
import {
  SummitPublicFormsSection,
  type SummitPublicTab,
} from "@/features/summit/components/summit-public-forms-section";

export function SummitPortalView() {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [portalMode, setPortalMode] = useState<"public" | "staff">("public");
  const [publicTab, setPublicTab] = useState<SummitPublicTab>("delegate");

  // Dados públicos da Carta
  const [charter, setCharter] = useState<Awaited<ReturnType<typeof summitApi.charter>> | null>(null);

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
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#0F1312] text-white shadow-md">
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
                  portalMode === "public" ? "bg-amber-600 text-zinc-950" : "text-zinc-200 hover:text-white"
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
                  portalMode === "staff" ? "bg-emerald-700 text-zinc-950" : "text-zinc-200 hover:text-white"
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
            <div className="rounded-3xl bg-[#111715]/95 backdrop-blur-2xl p-7 text-white shadow-xl sm:p-10">
              <div className="grid gap-6 lg:grid-cols-12 lg:items-center">
                <div className="space-y-3 lg:col-span-8">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300/40 bg-amber-600/10 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-amber-300">
                    <Calendar className="h-3.5 w-3.5" />
                    {t3(
                      "CARTA ESTRATÉGICA · PILOTO 2028 (2 DIAS · INFRAESTRUTURA 365 DIAS)",
                      "STRATEGIC CHARTER · 2028 PILOT (2 DAYS · 365-DAY PLATFORM)",
                      "CHARTE STRATÉGIQUE · PILOTE 2028 (2 JOURS · PLATEFORME 365 JOURS)",
                    )}
                  </span>
                  <h1 className="font-display tracking-[-0.02em] text-3xl font-bold tracking-tight sm:text-4xl">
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

              <SummitPublicFormsSection
                locale={locale}
                intlLocale={intlLocale}
                publicTab={publicTab}
                onPublicTabChange={setPublicTab}
                charter={charter}
                onSubmitted={loadCharter}
              />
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
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#0F1312] text-amber-300">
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

            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 shadow-xs">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F1312] text-amber-300 font-bold text-sm">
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
                <SlidersHorizontal className="h-3.5 w-3.5" />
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
                            className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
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
                          className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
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
