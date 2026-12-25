"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { BarChart3, Building2, Calendar, CheckCircle2, Globe2, Mail, Paperclip, Plus, RefreshCw, Send, SlidersHorizontal, Trash2, UserPlus, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  adminApi,
  type MarketingCampaign,
  type MarketingContact,
  type MarketingOverview,
} from "@/lib/api/admin-api";
import { ApiError } from "@/lib/api/http-client";
import { EcosystemProgramsPanel } from "@/features/partnerships/components/ecosystem-programs-panel";
import { PartnershipAttachmentsModal } from "@/features/partnerships/components/partnership-attachments-modal";
import { PartnershipsManagerCard } from "@/features/partnerships/components/partnerships-manager-card";

const CATEGORY_OPTIONS = [
  { id: "government", pt: "Governo / Ministério", en: "Government / Ministry", fr: "Gouvernement / Ministère" },
  { id: "university", pt: "Universidade / I&D", en: "University / R&D", fr: "Université / R&D" },
  { id: "investor", pt: "Investidor / Fundo", en: "Investor / Fund", fr: "Investisseur / Fonds" },
  { id: "bank", pt: "Banco Comercial", en: "Commercial Bank", fr: "Banque Commerciale" },
  { id: "dfi", pt: "Instituição Multilateral (DFI)", en: "Multilateral / DFI", fr: "Institution Multilatérale / IFI" },
  { id: "enterprise", pt: "Empresa / PME", en: "Enterprise / SME", fr: "Entreprise / PME" },
  { id: "promoter", pt: "Promotor de Projecto", en: "Project Promoter", fr: "Promoteur de Projet" },
  { id: "media", pt: "Comunicação Social", en: "Media / Press", fr: "Média / Presse" },
  { id: "other", pt: "Outro", en: "Other", fr: "Autre" },
] as const;

const TRACK_OPTIONS = [
  { id: "all", pt: "Todos os Eixos", en: "All Tracks", fr: "Tous les Axes" },
  { id: "track_1", pt: "Eixo 1 · Investimento & Preparação de Projectos", en: "Track 1 · Investment & Project Preparation", fr: "Axe 1 · Investissement & Préparation de Projets" },
  { id: "track_2", pt: "Eixo 2 · Infraestruturas & Corredores Regionais", en: "Track 2 · Infrastructure & Regional Corridors", fr: "Axe 2 · Infrastructures & Corridors Régionaux" },
  { id: "track_3", pt: "Eixo 3 · Cadeias de Valor & Industrialização", en: "Track 3 · Value Chains & Industrialisation", fr: "Axe 3 · Chaînes de Valeur & Industrialisation" },
  { id: "track_4", pt: "Eixo 4 · Inovação Africana & Comercialização", en: "Track 4 · African Innovation & Commercialisation", fr: "Axe 4 · Innovation Africaine & Commercialisation" },
] as const;

export function AdminMarketingPanel() {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState<MarketingOverview | null>(null);
  const [contacts, setContacts] = useState<MarketingContact[]>([]);
  const [campaigns, setCampaigns] = useState<MarketingCampaign[]>([]);

  const [filterCategory, setFilterCategory] = useState("all");
  const [filterSearch, setFilterSearch] = useState("");
  const [summitOnlyFilter, setSummitOnlyFilter] = useState(false);

  // Formulário Novo Contacto
  const [showAddForm, setShowAddForm] = useState(false);
  const [newEmail, setNewEmail] = useState("");
  const [newName, setNewName] = useState("");
  const [newOrg, setNewOrg] = useState("");
  const [newRoleTitle, setNewRoleTitle] = useState("");
  const [newCountry, setNewCountry] = useState("AO");
  const [newPhone, setNewPhone] = useState("");
  const [newCategory, setNewCategory] = useState<MarketingContact["category"]>("enterprise");
  const [newTrack, setNewTrack] = useState("track_1");
  const [newSummitInterest, setNewSummitInterest] = useState(true);
  const [newPrefLang, setNewPrefLang] = useState<"pt" | "en" | "fr">("pt");
  const [savingContact, setSavingContact] = useState(false);
  const [syncingUsers, setSyncingUsers] = useState(false);

  // Compositor de Campanha / Email
  const [sendMode, setSendMode] = useState<"segment" | "custom">("segment");
  const [customEmails, setCustomEmails] = useState("");
  const [segCategory, setSegCategory] = useState("all");
  const [segCountry, setSegCountry] = useState("all");
  const [segSummitOnly, setSegSummitOnly] = useState(false);
  const [emailLang, setEmailLang] = useState<"pt" | "en" | "fr">(locale);
  const [campaignTitle, setCampaignTitle] = useState("");
  const [subject, setSubject] = useState("");
  const [bodyMarkdown, setBodyMarkdown] = useState("");
  const [ctaLabel, setCtaLabel] = useState("");
  const [ctaUrl, setCtaUrl] = useState("https://www.viabiliza-africa.com");
  const [sendingEmail, setSendingEmail] = useState(false);
  const [contactAttTarget, setContactAttTarget] = useState<MarketingContact | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [ov, ct, cp] = await Promise.all([
        adminApi.marketingOverview(),
        adminApi.listMarketingContacts({
          category: filterCategory,
          summit_only: summitOnlyFilter,
          search: filterSearch || undefined,
          limit: 100,
        }),
        adminApi.listMarketingCampaigns({ limit: 30 }),
      ]);
      setOverview(ov);
      setContacts(ct.items ?? []);
      setCampaigns(cp.items ?? []);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao carregar Marketing e Relações", "Failed to load Marketing & Relations", "Échec du chargement Marketing & Relations"),
      );
    } finally {
      setLoading(false);
    }
  }, [filterCategory, filterSearch, summitOnlyFilter]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleAddContact(e: FormEvent) {
    e.preventDefault();
    setSavingContact(true);
    try {
      await adminApi.createMarketingContact({
        email: newEmail.trim(),
        full_name: newName.trim(),
        organization: newOrg.trim() || undefined,
        role_title: newRoleTitle.trim() || undefined,
        country: newCountry.trim().toUpperCase() || "AO",
        phone: newPhone.trim() || undefined,
        category: newCategory,
        summit_track: newSummitInterest ? newTrack : undefined,
        summit_interest: newSummitInterest,
        preferred_language: newPrefLang,
        source: "admin_manual",
      });
      toast.success(t3("Contacto guardado no CRM!", "Contact saved to CRM!", "Contact enregistré dans le CRM !"));
      setNewEmail("");
      setNewName("");
      setNewOrg("");
      setNewRoleTitle("");
      setNewPhone("");
      setShowAddForm(false);
      await loadAll();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao guardar contacto", "Failed to save contact", "Erreur d'enregistrement"));
    } finally {
      setSavingContact(false);
    }
  }

  async function handleSyncUsers() {
    setSyncingUsers(true);
    try {
      const res = await adminApi.syncPlatformUsersToMarketing();
      toast.success(
        t3(
          `${res.synced} utilizadores sincronizados para o CRM!`,
          `${res.synced} platform users synced to CRM!`,
          `${res.synced} utilisateurs synchronisés dans le CRM !`,
        ),
      );
      await loadAll();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro na sincronização", "Sync failed", "Échec de synchronisation"));
    } finally {
      setSyncingUsers(false);
    }
  }

  async function handleDeleteContact(id: string) {
    try {
      await adminApi.deleteMarketingContact(id);
      toast.success(t3("Contacto removido", "Contact deleted", "Contact supprimé"));
      await loadAll();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao remover", "Delete failed", "Erreur de suppression"));
    }
  }

  function applyPreset(preset: "summit" | "onboarding" | "sadc") {
    if (preset === "summit") {
      setCampaignTitle(
        emailLang === "fr"
          ? "Viabiliza+Africa Summit 2028 — Invitation Officielle"
          : emailLang === "en"
            ? "Viabiliza+Africa Summit 2028 — Official Invitation"
            : "Viabiliza+Africa Summit 2028 — Convite Oficial",
      );
      setSubject(
        emailLang === "fr"
          ? "Viabiliza+Africa Summit 2028 : De l'Idée au Projet Bancable"
          : emailLang === "en"
            ? "Viabiliza+Africa Summit 2028: From Ideas to Bankable Projects"
            : "Viabiliza+Africa Summit 2028 — Convite Institucional de Parceiro",
      );
      setBodyMarkdown(
        emailLang === "fr"
          ? "Nous avons l'honneur de vous inviter à préparer votre participation au Viabiliza+Africa Summit 2028.\n\nNotre plateforme fonctionne 365 jours par an pour structurer des études de faisabilité bancables, modèles financiers (VAN/TRI/DSCR) et corridors d'infrastructure en Afrique (SADC, OHADA, Afrique de l'Est et du Nord).\n\nSoumettez votre intérêt ou vos projets prioritaires dès maintenant."
          : emailLang === "en"
            ? "We are pleased to invite you to prepare your delegation for the Viabiliza+Africa Summit 2028 (From Ideas to Bankable Projects).\n\nOur platform operates 365 days a year to structure bankable feasibility studies, financial models (NPV/IRR/DSCR), and regional corridor investments across Africa.\n\nConfirm your institutional interest and preferred thematic track today."
            : "Temos a honra de o convidar a integrar a preparação institucional do Viabiliza+Africa Summit 2028 (From Ideas to Bankable Projects).\n\nEnquanto infraestrutura permanente (365 dias/ano), a ViabilizA+ África estrutura estudos de viabilidade bancáveis, modelação financeira (VPL/TIR/DSCR) e Data Rooms de investimento em toda a SADC e África.\n\nManifeste o seu interesse e seleccione o seu Track temático para receber a documentação estratégica.",
      );
      setCtaLabel(
        emailLang === "fr"
          ? "Découvrir le Summit 2028"
          : emailLang === "en"
            ? "Explore Summit 2028"
            : "Aceder ao Portal Summit 2028",
      );
      setCtaUrl("https://www.viabiliza-africa.com/#summit-2028");
    } else if (preset === "onboarding") {
      setCampaignTitle(
        emailLang === "fr"
          ? "Bienvenue · Étude de Faisabilité Bancable"
          : emailLang === "en"
            ? "Welcome · Bankable Feasibility Study"
            : "Boas-vindas · Estudo de Viabilidade Bancável",
      );
      setSubject(
        emailLang === "fr"
          ? "Préparez votre étude de faisabilité bancable sur ViabilizA+ Afrique"
          : emailLang === "en"
            ? "Build your bankable feasibility study on ViabilizA+ Africa"
            : "Estruture o seu Estudo de Viabilidade Bancável na ViabilizA+ África",
      );
      setBodyMarkdown(
        emailLang === "fr"
          ? "Avec ViabilizA+ Afrique, transformez vos idées et projets d'expansion en études complètes avec WBS CAPEX/OPEX, prix réels africains (V-MICO), télémétrie géospatiale et rapports PDF/Word prêts pour les banques commerciales et les IFI.\n\nNotre équipe technique est à votre disposition pour accompagner votre institution."
          : emailLang === "en"
            ? "With ViabilizA+ Africa you turn ideas and expansion plans into complete feasibility studies with CAPEX/OPEX WBS, real African pricing (V-MICO), geospatial telemetry and PDF/Word reports ready for commercial banks and DFIs.\n\nOur technical team is ready to support your institution."
            : "Com a ViabilizA+ África converte ideias e projectos de expansão em estudos completos com WBS CAPEX/OPEX, preços reais africanos (V-MICO), telemetria geoespacial e relatórios PDF/Word prontos para bancos comerciais e DFIs.\n\nA nossa equipa técnica está disponível para apoiar a sua instituição.",
      );
      setCtaLabel(
        emailLang === "fr"
          ? "Créer une Étude Maintenant"
          : emailLang === "en"
            ? "Create Study Now"
            : "Criar Estudo Agora",
      );
      setCtaUrl("https://www.viabiliza-africa.com/projects/new");
    } else {
      setCampaignTitle(
        emailLang === "fr"
          ? "Bulletin Macro & Corridors Africains"
          : emailLang === "en"
            ? "Macro Bulletin & African Corridors"
            : "Boletim Macro & Corredores Africanos",
      );
      setSubject(
        emailLang === "fr"
          ? "Observatoire Économique Africain & Corridors Régionaux — ViabilizA+"
          : emailLang === "en"
            ? "African Economic Observatory & Regional Corridors — ViabilizA+"
            : "Observatório Económico Africano & Corredores Regionais — ViabilizA+",
      );
      setBodyMarkdown(
        emailLang === "fr"
          ? "Consultez les nouveaux indicateurs macroéconomiques des 29 pays africains (16 SADC + Nigeria, Rwanda, Égypte, Kenya et Sénégal), taux directeurs, clusters industriels et distances réelles aux infrastructures dans le module Geo-Intelligence."
          : emailLang === "en"
            ? "Explore the latest macroeconomic indicators across 29 African countries (16 SADC + Nigeria, Rwanda, Egypt, Kenya and Senegal), policy rates, industrial clusters and real distances to infrastructure in the Geo-Intelligence module."
            : "Consulte os novos indicadores macroeconómicos dos 29 países africanos (16 SADC + Nigéria, Ruanda, Egipto, Quénia e Senegal), taxas directoras, clusters industriais e distâncias reais a infraestruturas no módulo Geo-Intelligence.",
      );
      setCtaLabel(
        emailLang === "fr"
          ? "Ouvrir Geo-Intelligence"
          : emailLang === "en"
            ? "Open Geo-Intelligence"
            : "Abrir Geo-Intelligence",
      );
      setCtaUrl("https://www.viabiliza-africa.com/geo");
    }
  }

  async function handleSendCampaign(e: FormEvent) {
    e.preventDefault();
    setSendingEmail(true);
    try {
      const customList =
        sendMode === "custom"
          ? customEmails
              .split(/[,;\s]+/)
              .map((s) => s.trim())
              .filter(Boolean)
          : undefined;
      const res = await adminApi.sendMarketingCampaign({
        title: campaignTitle.trim() || subject.trim(),
        subject: subject.trim(),
        body_markdown: bodyMarkdown.trim(),
        language: emailLang,
        segment_category: segCategory,
        segment_country: segCountry,
        summit_only: segSummitOnly,
        custom_emails: customList,
        cta_label: ctaLabel.trim() || undefined,
        cta_url: ctaUrl.trim() || undefined,
      });
      toast.success(
        t3(
          `Campanha processada: ${res.summary.sent_count} enviados (${res.summary.simulated_count} simulados, ${res.summary.failed_count} falhas).`,
          `Campaign processed: ${res.summary.sent_count} sent (${res.summary.simulated_count} simulated, ${res.summary.failed_count} failed).`,
          `Campagne traitée : ${res.summary.sent_count} envoyés (${res.summary.simulated_count} simulés, ${res.summary.failed_count} échecs).`,
        ),
      );
      await loadAll();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao enviar campanha", "Failed to send campaign", "Échec d'envoi"));
    } finally {
      setSendingEmail(false);
    }
  }

  if (loading) {
    return (
      <PageLoader
        message={t3("A carregar Marketing e Relações...", "Loading Marketing & Relations...", "Chargement Marketing & Relations...")}
      />
    );
  }

  const pk = overview?.platform_kpis;
  const ck = overview?.crm_kpis;
  const st = overview?.summit_2028_targets;

  const summitTargetRows = st
    ? [
        { label: t3("Participantes / Leads Summit", "Participants / Leads", "Participants / Leads"), current: st.participants_registered, target: st.participants_target },
        { label: t3("Países Representados", "Countries Represented", "Pays Représentés"), current: st.countries_reached, target: st.countries_target },
        { label: t3("Investidores / Fundos", "Investors / Funds", "Investisseurs / Fonds"), current: st.investors_reached, target: st.investors_target },
        { label: t3("Bancos Comerciais", "Commercial Banks", "Banques Commerciales"), current: st.banks_reached, target: st.banks_target },
        { label: t3("Instituições Multilaterais (DFIs)", "Multilaterals / DFIs", "Institutions Multilatérales"), current: st.dfis_reached, target: st.dfis_target },
        { label: t3("Universidades & I&D", "Universities & R&D", "Universités & R&D"), current: st.universities_reached, target: st.universities_target },
        { label: t3("Empresas & Promotores", "Enterprises & Promoters", "Entreprises & Promoteurs"), current: st.enterprises_reached, target: st.enterprises_target },
        { label: t3("Projectos Estruturados na Plataforma", "Structured Projects", "Projets Structurés"), current: st.projects_prepared, target: st.projects_target },
      ]
    : [];

  return (
    <div className="space-y-6">
      {overview?.migration_required ? (
        <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
          <p className="font-bold">
            {t3(
              "Migração SQL pendente no Supabase: execute o ficheiro 063_marketing_relations_and_summit2028.sql",
              "Supabase SQL migration pending: run 063_marketing_relations_and_summit2028.sql",
              "Migration SQL requise dans Supabase : exécutez 063_marketing_relations_and_summit2028.sql",
            )}
          </p>
          <p className="mt-1 text-amber-800">
            {t3(
              "As métricas gerais do sistema abaixo já estão activas em tempo real; após executar a migração 063, o CRM, campanhas de e-mail e inscrições do Summit 2028 ficam persistidos.",
              "General platform metrics below are already live; running migration 063 persists CRM contacts, email campaigns, and Summit 2028 leads.",
              "Les métriques système ci-dessous sont déjà actives ; la migration 063 activera la persistance CRM et Summit 2028.",
            )}
          </p>
        </div>
      ) : null}

      {/* Métricas Gerais de Desempenho do Sistema */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: Users,
            label: t3("Utilizadores Activos / Total", "Active / Total Users", "Utilisateurs Actifs / Total"),
            value: `${pk?.active_users ?? 0} / ${pk?.users_total ?? 0}`,
            sub: `${pk?.active_subscriptions ?? 0} ${t3("subscrições activas", "active subs", "abonnements actifs")}`,
            tone: "text-blue-700 bg-blue-50",
          },
          {
            icon: BarChart3,
            label: t3("Projectos Estruturados", "Structured Projects", "Projets Structurés"),
            value: String(pk?.projects_total ?? 0),
            sub: `${pk?.geo_mapped_projects ?? 0} ${t3("georreferenciados", "geo-mapped", "géolocalisés")} · ${pk?.countries_with_projects ?? 0} ${t3("países", "countries", "pays")}`,
            tone: "text-teal-700 bg-teal-50",
          },
          {
            icon: CheckCircle2,
            label: t3("Relatórios Bancáveis Gerados", "Bankable Reports Generated", "Rapports Générés"),
            value: String(pk?.reports_generated ?? 0),
            sub: t3("PDF, DOCX, Excel & Teasers", "PDF, DOCX, Excel & Teasers", "PDF, DOCX, Excel & Teasers"),
            tone: "text-emerald-700 bg-emerald-50",
          },
          {
            icon: Mail,
            label: t3("CRM & Campanhas de E-mail", "CRM & Email Outreach", "CRM & Campagnes E-mail"),
            value: String(ck?.contacts_total ?? 0),
            sub: `${ck?.emails_sent_total ?? 0} ${t3("enviados", "sent", "envoyés")} · ${ck?.summit_leads_total ?? 0} Summit 2028`,
            tone: "text-amber-700 bg-amber-50",
          },
        ].map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 shadow-xs">
              <div className="flex items-center justify-between">
                <span className={`rounded-xl p-2 ${card.tone}`}>
                  <Icon className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-3 text-2xl font-bold text-zinc-900">{card.value}</p>
              <p className="text-xs font-semibold text-zinc-700">{card.label}</p>
              <p className="mt-0.5 text-[11px] text-zinc-500">{card.sub}</p>
            </div>
          );
        })}
      </div>

      {/* Distribuição Geográfica + Metas Viabiliza+Africa Summit 2028 */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Calendar className="h-5 w-5 text-amber-600" />
              <div>
                <h3 className="text-sm font-bold text-zinc-900">
                  Viabiliza+Africa Summit 2028 — {t3("Painel de Metas do Piloto", "Pilot Targets Tracker", "Suivi des Objectifs Pilote")}
                </h3>
                <p className="text-xs text-zinc-500">
                  {t3(
                    "Preparação permanente 365 dias/ano · Edição piloto (Gaborone / Windhoek / Luanda)",
                    "Permanent 365-day pipeline · Pilot hosts (Gaborone / Windhoek / Luanda)",
                    "Pipeline permanent 365 j/an · Villes hôtes (Gaborone / Windhoek / Luanda)",
                  )}
                </p>
              </div>
            </div>
            <Badge variant="warning">2028</Badge>
          </div>
          <div className="space-y-2.5 pt-1">
            {summitTargetRows.map((row) => {
              const pct = Math.min(100, Math.round((row.current / Math.max(1, row.target)) * 100));
              return (
                <div key={row.label} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-zinc-700">{row.label}</span>
                    <span className="font-mono font-semibold text-zinc-900">
                      {row.current} / {row.target}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-100">
                    <div
                      className="h-full rounded-full bg-[#047857] transition-[width,background-color,opacity]"
                      style={{ width: `${Math.max(pct, row.current > 0 ? 4 : 0)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-200 bg-teal-50/70 p-3 text-xs text-teal-950">
            <span className="font-medium">
              {t3(
                "Ambiente Independente Summit 2028 activo (/summit): gere senhas de gestores, scoring 7 critérios, delegados e stands.",
                "Independent Summit 2028 Workspace live (/summit): issue team passwords, 7-criteria scoring, delegates & stands.",
                "Espace Indépendant Summit 2028 actif (/summit) : mots de passe, scoring, délégués et stands.",
              )}
            </span>
            <Link
              href="/summit"
              target="_blank"
              className="rounded-lg bg-[#07162c] px-3 py-1.5 font-bold text-amber-300 transition hover:opacity-90"
            >
              {t3("Abrir Portal Summit 2028 →", "Open Summit 2028 Portal →", "Ouvrir le Portail Summit →")}
            </Link>
          </div>
        </Card>

        <Card className="space-y-4">
          <div className="flex items-center gap-2">
            <Globe2 className="h-5 w-5 text-teal-600" />
            <div>
              <h3 className="text-sm font-bold text-zinc-900">
                {t3("Presença Pan-Africana por País & Segmento", "Pan-African Footprint by Country & Category", "Présence Panafricaine par Pays & Segment")}
              </h3>
              <p className="text-xs text-zinc-500">
                {t3("Origem dos estudos activos e base CRM institucional", "Active feasibility projects and institutional CRM mix", "Projets actifs et répartition CRM institutionnelle")}
              </p>
            </div>
          </div>
          <div>
            <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-zinc-500">
              {t3("Projectos por País", "Projects by Country", "Projets par Pays")}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {(pk?.projects_by_country ?? []).length === 0 ? (
                <span className="text-xs text-zinc-400">—</span>
              ) : (
                pk?.projects_by_country.map((item) => (
                  <span
                    key={item.country}
                    className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs font-medium text-zinc-800"
                  >
                    <span className="font-bold text-teal-800">{item.country}</span>
                    <span>{item.count}</span>
                  </span>
                ))
              )}
            </div>
          </div>
          <div>
            <p className="mb-2 text-[11px] font-bold uppercase tracking-wide text-zinc-500">
              {t3("CRM por Categoria Institucional", "CRM by Institutional Category", "CRM par Catégorie Institutionnelle")}
            </p>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {CATEGORY_OPTIONS.map((cat) => {
                const count = ck?.contacts_by_category?.[cat.id] ?? 0;
                return (
                  <div key={cat.id} className="rounded-xl border border-zinc-100 bg-zinc-50/70 px-3 py-2 text-xs">
                    <p className="font-medium leading-snug text-zinc-600">{t3(cat.pt, cat.en, cat.fr)}</p>
                    <p className="mt-0.5 text-base font-bold text-zinc-900">{count}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </Card>
      </div>

      {/* Compositor de Campanhas & Envio de E-mail */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Send className="h-5 w-5 text-teal-600" />
            <div>
              <h3 className="text-base font-bold text-zinc-900">
                {t3("Envio de E-mails & Campanhas Institucionais", "Institutional Email & Campaign Dispatcher", "Envoi d'E-mails & Campagnes Institutionnelles")}
              </h3>
              <p className="text-xs text-zinc-500">
                {t3(
                  "Dispara via Resend / SMTP oficial para um endereço directo ou segmento completo do CRM (PT/EN/FR).",
                  "Send via official Resend / SMTP to direct recipients or segmented CRM lists (PT/EN/FR).",
                  "Envoi via Resend / SMTP officiel vers des destinataires directs ou des segments CRM (PT/EN/FR).",
                )}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            <Button type="button" size="sm" variant="outline" onClick={() => applyPreset("summit")}>
              <SlidersHorizontal className="h-3.5 w-3.5 text-amber-600" />
              Summit 2028
            </Button>
            <Button type="button" size="sm" variant="outline" onClick={() => applyPreset("onboarding")}>
              {t3("Viabilidade", "Feasibility", "Faisabilité")}
            </Button>
            <Button type="button" size="sm" variant="outline" onClick={() => applyPreset("sadc")}>
              SADC / Geo
            </Button>
          </div>
        </div>

        <form onSubmit={(e) => void handleSendCampaign(e)} className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setSendMode("segment")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                sendMode === "segment" ? "bg-teal-700 text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
              }`}
            >
              {t3("Segmento do CRM", "CRM Segment", "Segment CRM")}
            </button>
            <button
              type="button"
              onClick={() => setSendMode("custom")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                sendMode === "custom" ? "bg-teal-700 text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
              }`}
            >
              {t3("E-mail Directo / Lista Livre", "Direct Email / Custom List", "E-mail Direct / Liste Libre")}
            </button>
          </div>

          {sendMode === "segment" ? (
            <div className="grid gap-3 sm:grid-cols-4">
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-600">
                  {t3("Categoria", "Category", "Catégorie")}
                </label>
                <select
                  value={segCategory}
                  onChange={(e) => setSegCategory(e.target.value)}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  <option value="all">{t3("Todas as categorias", "All categories", "Toutes catégories")}</option>
                  {CATEGORY_OPTIONS.map((c) => (
                    <option key={c.id} value={c.id}>
                      {t3(c.pt, c.en, c.fr)}
                    </option>
                  ))}
                </select>
              </div>
              <Input
                label={t3("País (ex: AO, ZA, ALL)", "Country (e.g. AO, ALL)", "Pays (ex: SN, ALL)")}
                value={segCountry}
                onChange={(e) => setSegCountry(e.target.value)}
              />
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-600">
                  {t3("Idioma", "Language", "Langue")}
                </label>
                <select
                  value={emailLang}
                  onChange={(e) => setEmailLang(e.target.value as "pt" | "en" | "fr")}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  <option value="pt">Português (PT)</option>
                  <option value="en">English (EN)</option>
                  <option value="fr">Français (FR)</option>
                </select>
              </div>
              <label className="flex items-center gap-2 pt-5 text-xs font-medium text-zinc-700">
                <input
                  type="checkbox"
                  checked={segSummitOnly}
                  onChange={(e) => setSegSummitOnly(e.target.checked)}
                />
                {t3("Apenas interessados Summit 2028", "Summit 2028 leads only", "Leads Summit 2028 uniquement")}
              </label>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="sm:col-span-2">
                <Input
                  label={t3("Endereços de e-mail (separados por vírgula)", "Email addresses (comma-separated)", "Adresses e-mail (séparées par virgule)")}
                  placeholder="parceiro@banco.ao, investidor@fundo.co.za"
                  value={customEmails}
                  onChange={(e) => setCustomEmails(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-600">
                  {t3("Idioma", "Language", "Langue")}
                </label>
                <select
                  value={emailLang}
                  onChange={(e) => setEmailLang(e.target.value as "pt" | "en" | "fr")}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  <option value="pt">Português (PT)</option>
                  <option value="en">English (EN)</option>
                  <option value="fr">Français (FR)</option>
                </select>
              </div>
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={t3("Nome interno da campanha", "Campaign internal name", "Nom interne de la campagne")}
              placeholder={t3(
                "Convite Parceiros SADC — Summit 2028",
                "SADC Partners Invitation — Summit 2028",
                "Invitation Partenaires SADC — Summit 2028",
              )}
              value={campaignTitle}
              onChange={(e) => setCampaignTitle(e.target.value)}
            />
            <Input
              label={t3("Assunto do E-mail *", "Email Subject *", "Objet de l'E-mail *")}
              placeholder="Viabiliza+Africa Summit 2028 — From Ideas to Bankable Projects"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              required
            />
          </div>

          <Textarea
            label={t3("Mensagem institucional *", "Institutional Message *", "Message institutionnel *")}
            rows={5}
            placeholder={t3(
              "Escreva o conteúdo da comunicação (parágrafos separados por linha em branco)...",
              "Write message content (separate paragraphs with a blank line)...",
              "Rédigez le message (séparez les paragraphes par une ligne vide)...",
            )}
            value={bodyMarkdown}
            onChange={(e) => setBodyMarkdown(e.target.value)}
            required
          />

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={t3("Texto do Botão CTA (opcional)", "CTA Button Label (optional)", "Texte du bouton CTA (optionnel)")}
              placeholder={t3(
                "Registar Interesse no Summit 2028",
                "Register Interest in Summit 2028",
                "Manifester son intérêt au Summit 2028",
              )}
              value={ctaLabel}
              onChange={(e) => setCtaLabel(e.target.value)}
            />
            <Input
              label={t3("Link do Botão CTA (opcional)", "CTA Link URL (optional)", "URL du bouton CTA (optionnel)")}
              value={ctaUrl}
              onChange={(e) => setCtaUrl(e.target.value)}
            />
          </div>

          <div className="flex justify-end">
            <Button type="submit" loading={sendingEmail}>
              <Send className="h-4 w-4" />
              {t3("Disparar E-mail / Campanha", "Send Email / Campaign", "Envoyer E-mail / Campagne")}
            </Button>
          </div>
        </form>
      </Card>

      {/* Directório CRM de Contactos & Parceiros */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Building2 className="h-5 w-5 text-teal-600" />
            <div>
              <h3 className="text-base font-bold text-zinc-900">
                {t3("CRM de Relações, Parceiros & Summit 2028", "Relations CRM, Partners & Summit 2028", "CRM Relations, Partenaires & Summit 2028")}
              </h3>
              <p className="text-xs text-zinc-500">
                {t3(
                  "Adicione parceiros, bancos, ministérios, universidades, fundos e participantes do Summit 2028.",
                  "Add partners, banks, ministries, universities, funds and Summit 2028 delegates.",
                  "Ajoutez partenaires, banques, ministères, universités, fonds et délégués Summit 2028.",
                )}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" variant="outline" loading={syncingUsers} onClick={() => void handleSyncUsers()}>
              <RefreshCw className="h-3.5 w-3.5" />
              {t3("Importar Utilizadores da Plataforma", "Import Platform Users", "Importer Utilisateurs")}
            </Button>
            <Button type="button" size="sm" onClick={() => setShowAddForm((v) => !v)}>
              <UserPlus className="h-3.5 w-3.5" />
              {t3("Adicionar Contacto", "Add Contact", "Ajouter un Contact")}
            </Button>
          </div>
        </div>

        {showAddForm ? (
          <form onSubmit={(e) => void handleAddContact(e)} className="rounded-2xl border border-teal-200 bg-teal-50/40 p-4 space-y-3">
            <div className="grid gap-3 sm:grid-cols-3">
              <Input label={t3("Nome completo *", "Full name *", "Nom complet *")} value={newName} onChange={(e) => setNewName(e.target.value)} required />
              <Input label="E-mail *" type="email" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} required />
              <Input label={t3("Organização / Entidade", "Organization", "Organisation")} value={newOrg} onChange={(e) => setNewOrg(e.target.value)} />
              <Input label={t3("Cargo / Função", "Role / Title", "Poste / Fonction")} value={newRoleTitle} onChange={(e) => setNewRoleTitle(e.target.value)} />
              <Input label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")} value={newCountry} onChange={(e) => setNewCountry(e.target.value)} />
              <Input label={t3("Telefone / WhatsApp", "Phone / WhatsApp", "Téléphone / WhatsApp")} value={newPhone} onChange={(e) => setNewPhone(e.target.value)} />
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Categoria *", "Category *", "Catégorie *")}</label>
                <select
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value as MarketingContact["category"])}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  {CATEGORY_OPTIONS.map((c) => (
                    <option key={c.id} value={c.id}>{t3(c.pt, c.en, c.fr)}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {t3("Eixo Summit 2028", "Summit 2028 Track", "Axe Summit 2028")}
                </label>
                <select
                  value={newTrack}
                  onChange={(e) => setNewTrack(e.target.value)}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  {TRACK_OPTIONS.map((tr) => (
                    <option key={tr.id} value={tr.id}>{t3(tr.pt, tr.en, tr.fr)}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Idioma preferido", "Preferred language", "Langue préférée")}</label>
                <select
                  value={newPrefLang}
                  onChange={(e) => setNewPrefLang(e.target.value as "pt" | "en" | "fr")}
                  className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
                >
                  <option value="pt">Português</option>
                  <option value="en">English</option>
                  <option value="fr">Français</option>
                </select>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <label className="flex items-center gap-2 text-xs font-medium text-zinc-700">
                <input type="checkbox" checked={newSummitInterest} onChange={(e) => setNewSummitInterest(e.target.checked)} />
                {t3("Incluir no pipeline Viabiliza+Africa Summit 2028", "Include in Summit 2028 pipeline", "Inclure dans le pipeline Summit 2028")}
              </label>
              <div className="flex gap-2">
                <Button type="button" size="sm" variant="ghost" onClick={() => setShowAddForm(false)}>
                  {t3("Cancelar", "Cancel", "Annuler")}
                </Button>
                <Button type="submit" size="sm" loading={savingContact}>
                  <Plus className="h-3.5 w-3.5" />
                  {t3("Guardar Contacto", "Save Contact", "Enregistrer")}
                </Button>
              </div>
            </div>
          </form>
        ) : null}

        <div className="flex flex-wrap items-center gap-3">
          <Input
            placeholder={t3("Pesquisar por nome, e-mail ou organização...", "Search by name, email or organization...", "Rechercher par nom, e-mail ou entité...")}
            value={filterSearch}
            onChange={(e) => setFilterSearch(e.target.value)}
            className="max-w-xs"
          />
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
            className="rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
          >
            <option value="all">{t3("Todas as categorias", "All categories", "Toutes catégories")}</option>
            {CATEGORY_OPTIONS.map((c) => (
              <option key={c.id} value={c.id}>{t3(c.pt, c.en, c.fr)}</option>
            ))}
          </select>
          <label className="flex items-center gap-2 text-xs font-medium text-zinc-700">
            <input type="checkbox" checked={summitOnlyFilter} onChange={(e) => setSummitOnlyFilter(e.target.checked)} />
            {t3("Só leads Summit 2028", "Summit 2028 only", "Summit 2028 uniquement")}
          </label>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-zinc-200 text-xs">
            <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              <tr>
                <th className="px-3 py-2">{t3("Contacto", "Contact", "Contact")}</th>
                <th className="px-3 py-2">{t3("Organização & País", "Organization & Country", "Organisation & Pays")}</th>
                <th className="px-3 py-2">{t3("Categoria", "Category", "Catégorie")}</th>
                <th className="px-3 py-2">Summit 2028</th>
                <th className="px-3 py-2">{t3("Acções", "Actions", "Actions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 bg-white">
              {contacts.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-zinc-400">
                    {t3("Ainda sem contactos neste filtro.", "No contacts match this filter.", "Aucun contact dans ce filtre.")}
                  </td>
                </tr>
              ) : (
                contacts.map((c) => {
                  const catDef = CATEGORY_OPTIONS.find((x) => x.id === c.category);
                  return (
                    <tr key={c.id} className="hover:bg-zinc-50/70">
                      <td className="px-3 py-2.5">
                        <p className="font-semibold text-zinc-900">{c.full_name}</p>
                        <p className="text-[11px] text-zinc-500">{c.email}</p>
                      </td>
                      <td className="px-3 py-2.5">
                        <p className="text-zinc-800">{c.organization || "—"}</p>
                        <p className="text-[11px] text-zinc-500">
                          {c.country} · {c.preferred_language.toUpperCase()} {c.phone ? `· ${c.phone}` : ""}
                        </p>
                      </td>
                      <td className="px-3 py-2.5">
                        <Badge variant="default">{catDef ? t3(catDef.pt, catDef.en, catDef.fr) : c.category}</Badge>
                      </td>
                      <td className="px-3 py-2.5">
                        {c.summit_interest ? (
                          <Badge variant="warning">{c.summit_track || "2028"}</Badge>
                        ) : (
                          <span className="text-zinc-400">—</span>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="flex items-center gap-1.5">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => setContactAttTarget(c)}
                            title={t3("Anexar ofícios/propostas a este contacto", "Attach letters/documents", "Joindre documents")}
                          >
                            <Paperclip className="h-3 w-3" />
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setSendMode("custom");
                              setCustomEmails(c.email);
                              setEmailLang(c.preferred_language);
                              toast.info(t3(`Destinatário preenchido: ${c.email}`, `Recipient pre-filled: ${c.email}`, `Destinataire pré-rempli : ${c.email}`));
                            }}
                          >
                            <Mail className="h-3 w-3" />
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            onClick={() => void handleDeleteContact(c.id)}
                          >
                            <Trash2 className="h-3 w-3 text-rose-600" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Histórico de Campanhas */}
      <Card className="space-y-3">
        <h3 className="text-sm font-bold text-zinc-900">
          {t3("Histórico de Campanhas & Envios", "Campaign & Dispatch Log", "Historique des Campagnes")}
        </h3>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-zinc-200 text-xs">
            <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              <tr>
                <th className="px-3 py-2">{t3("Campanha / Assunto", "Campaign / Subject", "Campagne / Objet")}</th>
                <th className="px-3 py-2">{t3("Segmento", "Segment", "Segment")}</th>
                <th className="px-3 py-2">{t3("Entregas", "Delivery", "Envois")}</th>
                <th className="px-3 py-2">{t3("Estado", "Status", "Statut")}</th>
                <th className="px-3 py-2">{t3("Data", "Date", "Date")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 bg-white">
              {campaigns.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-5 text-center text-zinc-400">
                    {t3("Nenhuma campanha enviada ainda.", "No campaigns sent yet.", "Aucune campagne envoyée.")}
                  </td>
                </tr>
              ) : (
                campaigns.map((cp) => (
                  <tr key={cp.id}>
                    <td className="px-3 py-2">
                      <p className="font-semibold text-zinc-900">{cp.title}</p>
                      <p className="text-[11px] text-zinc-500">{cp.subject}</p>
                    </td>
                    <td className="px-3 py-2">
                      {cp.segment_category} · {cp.segment_country.toUpperCase()} · {cp.language.toUpperCase()}
                    </td>
                    <td className="px-3 py-2 font-mono">
                      {cp.sent_count}/{cp.recipients_total} ({cp.failed_count} err)
                    </td>
                    <td className="px-3 py-2">
                      <Badge variant={cp.status === "sent" ? "success" : cp.status === "partial" ? "warning" : "danger"}>
                        {cp.status}
                      </Badge>
                    </td>
                    <td className="px-3 py-2 text-zinc-500">
                      {cp.sent_at ? new Date(cp.sent_at).toLocaleString(intlLocale) : "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <PartnershipsManagerCard mode="admin" canEdit />

      <EcosystemProgramsPanel />

      <PartnershipAttachmentsModal
        open={Boolean(contactAttTarget)}
        onClose={() => setContactAttTarget(null)}
        entityLabel={contactAttTarget?.organization || contactAttTarget?.full_name || ""}
        marketingContactId={contactAttTarget?.id}
        mode="admin"
      />
    </div>
  );
}
