"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { Award, CheckCircle2, Coins, ExternalLink, GraduationCap, Milestone, Plus, ArrowUpRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import {
  ecosystemApi,
  type AcademicCohort,
  type CertificationProgramCode,
  type EcosystemOverviewResponse,
  type JointRevenueSplitEntry,
  type JointRevenueStream,
  type PilotMilestone,
  type ProfessionalCertification,
} from "@/lib/api/ecosystem-api";

const PROGRAM_OPTIONS: Array<{ id: CertificationProgramCode; pt: string; en: string; fr: string }> = [
  { id: "eac_oea", pt: "EAC · Economista Avaliador Certificado (OEA)", en: "EAC · Certified Valuation Economist", fr: "EAC · Économiste Évaluateur Certifié" },
  { id: "cci_ocpca", pt: "CCI · Contabilista Consultor de Investimentos (OCPCA)", en: "CCI · Investment Advisory Accountant", fr: "CCI · Comptable Conseiller en Investissements" },
  { id: "eng_oeang", pt: "Engenharia & Investimento (OEAng)", en: "Engineering & Investment Appraisal", fr: "Ingénierie & Évaluation d'Investissement" },
  { id: "academia_cert", pt: "Certificado Prático ViabilizA+ Academia", en: "ViabilizA+ Academy Practical Certificate", fr: "Certificat Pratique ViabilizA+ Académie" },
];

export function EcosystemProgramsPanel() {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [tab, setTab] = useState<"pilot" | "certifications" | "cohorts" | "revenue">("pilot");
  const [data, setData] = useState<EcosystemOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedPartnershipId, setSelectedPartnershipId] = useState("");

  // Form Certificação
  const [certProgram, setCertProgram] = useState<CertificationProgramCode>("eac_oea");
  const [certName, setCertName] = useState("");
  const [certEmail, setCertEmail] = useState("");
  const [certLicense, setCertLicense] = useState("");
  const [certScore, setCertScore] = useState("85");
  const [certSaving, setCertSaving] = useState(false);

  // Form Turma Académica
  const [cohUniv, setCohUniv] = useState("");
  const [cohCourse, setCohCourse] = useState("");
  const [cohLecturer, setCohLecturer] = useState("");
  const [cohEmail, setCohEmail] = useState("");
  const [cohSeats, setCohSeats] = useState("40");
  const [cohSaving, setCohSaving] = useState(false);

  // Form Receita Partilhada (APENAS Formação e Certificação Conjunta 80/10/10)
  const [revStream, setRevStream] = useState<JointRevenueStream>("training");
  const [revDesc, setRevDesc] = useState("");
  const [revCurrency, setRevCurrency] = useState("AOA");
  const [revAmount, setRevAmount] = useState("");
  const [revPartnerId, setRevPartnerId] = useState("");
  const [revFundNote, setRevFundNote] = useState("Bolsas de investigação & prémios académicos (10%)");
  const [revSaving, setRevSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const ov = await ecosystemApi.adminOverview();
      setData(ov);
      if (!selectedPartnershipId && ov.partnerships.length > 0) {
        setSelectedPartnershipId(ov.partnerships[0]!.id);
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao carregar ecossistema", "Error loading ecosystem", "Erreur lors du chargement de l'écosystème"));
    } finally {
      setLoading(false);
    }
  }, [selectedPartnershipId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleSeedPilot() {
    if (!selectedPartnershipId) {
      toast.error(t3("Registe ou selecione primeiro uma instituição parceira acima.", "Select an institutional partner first.", "Sélectionnez d'abord un partenaire."));
      return;
    }
    try {
      await ecosystemApi.seedPilot90d(selectedPartnershipId);
      toast.success(t3("Plano Piloto de 90 Dias inicializado (Mês 1 a Mês 3)!", "90-Day Pilot initialized!", "Pilote 90 Jours initialisé !"));
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao inicializar piloto", "Error initializing pilot", "Erreur d'initialisation du pilote"));
    }
  }

  async function handleUpdateMilestone(m: PilotMilestone, patch: { actual_value?: number; status?: PilotMilestone["status"] }) {
    try {
      await ecosystemApi.updatePilotMilestone(m.id, patch);
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao actualizar meta", "Error updating milestone", "Erreur de mise à jour du jalon"));
    }
  }

  async function handleIssueCert(e: FormEvent) {
    e.preventDefault();
    setCertSaving(true);
    try {
      const res = await ecosystemApi.issueCertification({
        partnership_id: selectedPartnershipId || undefined,
        program_code: certProgram,
        holder_name: certName.trim(),
        holder_email: certEmail.trim(),
        order_license: certLicense.trim() || undefined,
        final_score: Number(certScore) || 0,
        force_issue: Number(certScore) >= 70,
      });
      toast.success(t3(`Certificado emitido: ${res.item.certificate_code}`, `Certificate issued: ${res.item.certificate_code}`, `Certificat émis : ${res.item.certificate_code}`));
      setCertName("");
      setCertEmail("");
      setCertLicense("");
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao emitir certificado", "Error issuing certificate", "Erreur d'émission du certificat"));
    } finally {
      setCertSaving(false);
    }
  }

  async function handleCreateCohort(e: FormEvent) {
    e.preventDefault();
    setCohSaving(true);
    try {
      await ecosystemApi.createCohort({
        partnership_id: selectedPartnershipId || undefined,
        university_name: cohUniv.trim(),
        course_name: cohCourse.trim(),
        lecturer_name: cohLecturer.trim(),
        lecturer_email: cohEmail.trim(),
        student_seats_total: Number(cohSeats) || 30,
      });
      toast.success(t3("Turma académica registada!", "Academic cohort created!", "Cohorte académique créée !"));
      setCohUniv("");
      setCohCourse("");
      setCohLecturer("");
      setCohEmail("");
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao registar turma", "Error creating cohort", "Erreur de création de la cohorte"));
    } finally {
      setCohSaving(false);
    }
  }

  async function handleRecordRevenue(e: FormEvent) {
    e.preventDefault();
    setRevSaving(true);
    try {
      await ecosystemApi.recordJointRevenueSplit({
        partnership_id: revPartnerId || undefined,
        revenue_stream: revStream,
        description: revDesc.trim(),
        currency: revCurrency,
        gross_amount: Number(revAmount) || 0,
        fund_allocation_note: revFundNote.trim() || undefined,
      });
      toast.success(t3("Partilha de Formação/Certificação calculada e registada!", "Joint split recorded!", "Partage enregistré !"));
      setRevDesc("");
      setRevAmount("");
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao registar partilha", "Error recording split", "Erreur d'enregistrement du partage"));
    } finally {
      setRevSaving(false);
    }
  }

  const grossNum = Number(revAmount) || 0;
  const vPct = 80;
  const pPct = 10;
  const fPct = 10;

  const partnerships = data?.partnerships ?? [];
  const milestones = (data?.pilot_milestones ?? []).filter(
    (m) => !selectedPartnershipId || m.partnership_id === selectedPartnershipId,
  );
  const certs: ProfessionalCertification[] = data?.certifications ?? [];
  const cohorts: AcademicCohort[] = data?.cohorts ?? [];
  const splits: JointRevenueSplitEntry[] = data?.revenue_splits ?? [];
  const totalsByCcy = data?.revenue_totals_by_currency ?? {};

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-bold text-zinc-900">
            {t3(
              "Ecossistema Ordens & Universidades — Piloto 90D, Certificações, Academia & Fundo 10%",
              "Orders & Universities Ecosystem — 90D Pilot, Certifications, Academy & 10% Fund",
              "Écosystème Ordres & Universités — Pilote 90J, Certifications, Académie & Fonds 10%",
            )}
          </h3>
          <p className="text-xs text-zinc-500">
            {t3(
              "Execução operacional dos protocolos OEA (EAC), OCPCA (CCI), OEAng e Universidades.",
              "Operational tracking for OEA (EAC), OCPCA (CCI), OEAng and University protocols.",
              "Suivi opérationnel des protocoles OEA (EAC), OCPCA (CCI), OEAng et Universités.",
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {[
            { id: "pilot", icon: ArrowUpRight, pt: "Piloto 90 Dias", en: "90D Pilot", fr: "Pilote 90J" },
            { id: "certifications", icon: Award, pt: "Certificações EAC/CCI", en: "Certifications", fr: "Certifications" },
            { id: "cohorts", icon: GraduationCap, pt: "Academia Turmas", en: "Academy Cohorts", fr: "Cohortes Académie" },
            { id: "revenue", icon: Coins, pt: "Receitas Formação/Cert.", en: "Training/Cert. Splits", fr: "Partages Formation/Cert." },
          ].map((tb) => {
            const Icon = tb.icon;
            return (
              <Button
                key={tb.id}
                type="button"
                size="sm"
                variant={tab === tb.id ? "primary" : "outline"}
                onClick={() => setTab(tb.id as typeof tab)}
              >
                <Icon className="h-3.5 w-3.5" />
                {t3(tb.pt, tb.en, tb.fr)}
              </Button>
            );
          })}
        </div>
      </div>

      {data?.migration_required ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
          {t3(
            "Migração SQL pendente no Supabase: execute 066_ecosystem_pilot_certifications_academics_split.sql (junto com 065).",
            "Supabase SQL migration pending: run 066_ecosystem_pilot_certifications_academics_split.sql.",
            "Migration SQL requise : exécutez 066_ecosystem_pilot_certifications_academics_split.sql.",
          )}
        </div>
      ) : null}

      {loading && !data ? (
        <p className="py-6 text-center text-xs text-zinc-500">
          {t3("A carregar painel do ecossistema...", "Loading ecosystem panel...", "Chargement du panneau de l'écosystème...")}
        </p>
      ) : null}

      {tab === "pilot" ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-end gap-3 rounded-xl border border-zinc-200 bg-zinc-50 p-3">
            <div className="min-w-60 flex-1">
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {t3("Instituição Parceira (Protocolo 3 Anos)", "Institutional Partner", "Partenaire Institutionnel")}
              </label>
              <select
                value={selectedPartnershipId}
                onChange={(e) => setSelectedPartnershipId(e.target.value)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                <option value="">{t3("Selecione uma instituição registada...", "Select partner...", "Sélectionnez...")}</option>
                {partnerships.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.institution_name} ({p.acronym || p.partner_type})
                  </option>
                ))}
              </select>
            </div>
            <Button type="button" size="sm" onClick={() => void handleSeedPilot()} disabled={!selectedPartnershipId}>
              <Milestone className="h-3.5 w-3.5" />
              {t3("Inicializar Plano Piloto 90 Dias (Mês 1–3)", "Initialize 90-Day Pilot", "Initialiser Pilote 90J")}
            </Button>
          </div>

          <div className="space-y-2">
            {milestones.length === 0 ? (
              <p className="rounded-xl border border-dashed border-zinc-200 p-4 text-center text-xs text-zinc-500">
                {t3(
                  "Sem marcos do Piloto 90 Dias para esta instituição. Clique em 'Inicializar Plano Piloto 90 Dias' acima.",
                  "No 90-Day Pilot milestones yet. Click Initialize above.",
                  "Aucun jalon Pilote 90J pour ce partenaire.",
                )}
              </p>
            ) : (
              milestones.map((m) => {
                const pct = Math.min(100, Math.round((Number(m.actual_value || 0) / Math.max(1, Number(m.target_value || 1))) * 100));
                return (
                  <div key={m.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-3 text-xs">
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={m.status === "completed" ? "success" : m.status === "in_progress" ? "warning" : "default"}>
                          {m.status}
                        </Badge>
                        <p className="font-semibold text-zinc-900">{m.title}</p>
                      </div>
                      <div className="h-2 w-full max-w-md overflow-hidden rounded-full bg-zinc-100">
                        <div className="h-full rounded-full bg-teal-600" style={{ width: `${pct}%` }} />
                      </div>
                      <p className="text-[11px] text-zinc-500">
                        {t3("Progresso:", "Progress:", "Progrès :")} <strong className="font-mono">{m.actual_value} / {m.target_value}</strong> ({pct}%)
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <input
                        type="number"
                        defaultValue={m.actual_value}
                        onBlur={(e) => {
                          const v = Number(e.target.value);
                          if (v !== Number(m.actual_value)) {
                            void handleUpdateMilestone(m, {
                              actual_value: v,
                              status: v >= Number(m.target_value) ? "completed" : v > 0 ? "in_progress" : "pending",
                            });
                          }
                        }}
                        className="w-20 rounded-lg border border-zinc-200 px-2 py-1 text-xs font-mono"
                      />
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => void handleUpdateMilestone(m, { actual_value: Number(m.target_value), status: "completed" })}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" />
                      </Button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      ) : null}

      {tab === "certifications" ? (
        <div className="space-y-4">
          <form onSubmit={(e) => void handleIssueCert(e)} className="grid gap-3 rounded-xl border border-teal-200 bg-teal-50/40 p-3.5 sm:grid-cols-5">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Programa / Ordem", "Program / Order", "Programme / Ordre")}</label>
              <select
                value={certProgram}
                onChange={(e) => setCertProgram(e.target.value as CertificationProgramCode)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                {PROGRAM_OPTIONS.map((op) => (
                  <option key={op.id} value={op.id}>{t3(op.pt, op.en, op.fr)}</option>
                ))}
              </select>
            </div>
            <Input label={t3("Nome do Titular *", "Holder Name *", "Nom du Titulaire *")} value={certName} onChange={(e) => setCertName(e.target.value)} required />
            <Input label="E-mail *" type="email" value={certEmail} onChange={(e) => setCertEmail(e.target.value)} required />
            <div className="flex items-end gap-2">
              <div className="w-24">
                <Input label={t3("Nota (%)", "Score (%)", "Note (%)")} type="number" min={0} max={100} value={certScore} onChange={(e) => setCertScore(e.target.value)} />
              </div>
              <Button type="submit" size="sm" loading={certSaving}>
                <Plus className="h-3.5 w-3.5" />
                {t3("Emitir", "Issue", "Émettre")}
              </Button>
            </div>
            <div className="sm:col-span-2">
              <Input label={t3("Cédula da Ordem (Opcional)", "Professional License (Optional)", "Licence Professionnelle (Optionnel)")} placeholder={t3("Ex.: Cédula OEA / OCPCA / OEAng", "e.g. Order License ID", "Ex. : N° Ordre / Licence")} value={certLicense} onChange={(e) => setCertLicense(e.target.value)} />
            </div>
          </form>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-zinc-200 text-xs">
              <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                <tr>
                  <th className="px-3 py-2">{t3("Código & Programa", "Code & Program", "Code & Programme")}</th>
                  <th className="px-3 py-2">{t3("Titular", "Holder", "Titulaire")}</th>
                  <th className="px-3 py-2">{t3("Nota", "Score", "Note")}</th>
                  <th className="px-3 py-2">{t3("Estado", "Status", "Statut")}</th>
                  <th className="px-3 py-2">{t3("Verificação", "Verification", "Vérification")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 bg-white">
                {certs.map((c) => (
                  <tr key={c.id}>
                    <td className="px-3 py-2">
                      <p className="font-mono font-bold text-teal-900">{c.certificate_code}</p>
                      <p className="text-[11px] text-zinc-500">{c.program_code.toUpperCase()}</p>
                    </td>
                    <td className="px-3 py-2">
                      <p className="font-semibold text-zinc-900">{c.holder_name}</p>
                      <p className="text-[11px] text-zinc-500">{c.holder_email} {c.order_license ? `· ${c.order_license}` : ""}</p>
                    </td>
                    <td className="px-3 py-2 font-mono">{Number(c.final_score).toFixed(1)}%</td>
                    <td className="px-3 py-2">
                      <Badge variant={c.status === "issued" ? "success" : c.status === "revoked" ? "danger" : "warning"}>{c.status}</Badge>
                    </td>
                    <td className="px-3 py-2">
                      <Link href={`/verify/certificate/${c.certificate_code}`} target="_blank" className="inline-flex items-center gap-1 font-medium text-teal-700 hover:underline">
                        {t3("Validar QR", "Verify QR", "Vérifier QR")} <ExternalLink className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      {tab === "cohorts" ? (
        <div className="space-y-4">
          <form onSubmit={(e) => void handleCreateCohort(e)} className="grid gap-3 rounded-xl border border-teal-200 bg-teal-50/40 p-3.5 sm:grid-cols-5">
            <Input label={t3("Universidade *", "University *", "Université *")} placeholder="Universidade Agostinho Neto / UCT" value={cohUniv} onChange={(e) => setCohUniv(e.target.value)} required />
            <Input label={t3("Disciplina / Curso *", "Course / Subject *", "Cours / Discipline *")} placeholder={t3("Avaliação de Projectos", "Project Appraisal", "Évaluation de Projets")} value={cohCourse} onChange={(e) => setCohCourse(e.target.value)} required />
            <Input label={t3("Docente Responsável *", "Lead Lecturer *", "Enseignant Responsable *")} value={cohLecturer} onChange={(e) => setCohLecturer(e.target.value)} required />
            <Input label={t3("E-mail Docente *", "Lecturer Email *", "E-mail Enseignant *")} type="email" value={cohEmail} onChange={(e) => setCohEmail(e.target.value)} required />
            <div className="flex items-end gap-2">
              <div className="w-24">
                <Input label={t3("Licenças", "Seats", "Licences")} type="number" min={1} value={cohSeats} onChange={(e) => setCohSeats(e.target.value)} />
              </div>
              <Button type="submit" size="sm" loading={cohSaving}>
                <Plus className="h-3.5 w-3.5" />
                {t3("Criar", "Create", "Créer")}
              </Button>
            </div>
          </form>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-zinc-200 text-xs">
              <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                <tr>
                  <th className="px-3 py-2">{t3("Turma / Universidade", "Cohort / University", "Cohorte / Université")}</th>
                  <th className="px-3 py-2">{t3("Docente", "Lecturer", "Enseignant")}</th>
                  <th className="px-3 py-2">{t3("Licenças (Uso/Total)", "Seats (Used/Total)", "Licences (Util./Total)")}</th>
                  <th className="px-3 py-2">{t3("TFCs & Dissertações", "Research Outputs", "Mémoires & Recherche")}</th>
                  <th className="px-3 py-2">{t3("Estágios", "Internships", "Stages")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 bg-white">
                {cohorts.map((ch) => (
                  <tr key={ch.id}>
                    <td className="px-3 py-2">
                      <p className="font-semibold text-zinc-900">{ch.university_name}</p>
                      <p className="text-[11px] text-zinc-500">{ch.cohort_code} · {ch.course_name}</p>
                    </td>
                    <td className="px-3 py-2">
                      <p>{ch.lecturer_name}</p>
                      <p className="text-[11px] text-zinc-500">{ch.lecturer_email}</p>
                    </td>
                    <td className="px-3 py-2 font-mono">{ch.student_seats_used} / {ch.student_seats_total}</td>
                    <td className="px-3 py-2 font-mono">{ch.research_outputs_count}</td>
                    <td className="px-3 py-2 font-mono">{ch.internships_placed_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      {tab === "revenue" ? (
        <div className="space-y-4">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950">
            <p className="font-bold">
              {t3(
                "Regra Estrita: Partilha de Receitas EXCLUSIVA para Formação Conjunta e Certificação Conjunta (80/10/10)",
                "Strict Rule: Revenue sharing applies ONLY to Joint Training & Joint Certification (80/10/10)",
                "Règle Stricte : Partage EXCLUSIF pour Formation Conjointe et Certification Conjointe (80/10/10)",
              )}
            </p>
            <p className="mt-0.5 text-emerald-800">
              {t3(
                "Subscrições SaaS, Licenciamento Institucional, Consultoria e outras receitas da plataforma permanecem 100% fora de partilha e são ignoradas pelo motor de distribuição.",
                "Platform SaaS subscriptions, licensing, consulting and all other revenues are 100% excluded from partner splitting.",
                "Les abonnements SaaS, licences et conseils restent exclus à 100% du partage.",
              )}
            </p>
          </div>

          <form onSubmit={(e) => void handleRecordRevenue(e)} className="grid gap-3 rounded-xl border border-zinc-200 bg-zinc-50 p-3.5 sm:grid-cols-6">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Categoria Elegível *", "Eligible Stream *", "Catégorie Éligible *")}</label>
              <select
                value={revStream}
                onChange={(e) => setRevStream(e.target.value as JointRevenueStream)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                <option value="training">{t3("Formação Conjunta (80% Viab. / 10% Ordem / 10% Fundo)", "Joint Training (80% Viab. / 10% Partner / 10% Fund)", "Formation Conjointe (80% Viab. / 10% Part. / 10% Fonds)")}</option>
                <option value="certification">{t3("Certificação Conjunta (80% Viab. / 10% Ordem / 10% Fundo)", "Joint Certification (80% Viab. / 10% Partner / 10% Fund)", "Certification Conjointe (80% Viab. / 10% Part. / 10% Fonds)")}</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Ordem / Universidade", "Order / University", "Ordre / Université")}</label>
              <select
                value={revPartnerId}
                onChange={(e) => setRevPartnerId(e.target.value)}
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-xs"
              >
                <option value="">{t3("Geral / Sem filtro", "General / Unfiltered", "Général / Sans filtre")}</option>
                {partnerships.map((p) => (
                  <option key={p.id} value={p.id}>{p.acronym || p.institution_name}</option>
                ))}
              </select>
            </div>
            <Input label={t3("Descrição *", "Description *", "Description *")} placeholder={t3("Turma EAC Turma 1", "EAC Cohort 1", "Cohorte EAC 1")} value={revDesc} onChange={(e) => setRevDesc(e.target.value)} required />
            <div className="flex gap-2">
              <div className="w-20">
                <label className="mb-1 block text-xs font-medium text-zinc-700">{t3("Moeda", "Ccy", "Devise")}</label>
                <select value={revCurrency} onChange={(e) => setRevCurrency(e.target.value)} className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-2 py-2 text-xs">
                  <option value="AOA">AOA</option>
                  <option value="USD">USD</option>
                </select>
              </div>
              <Input label={t3("Valor Bruto *", "Gross Amount *", "Montant Brut *")} type="number" min={1} value={revAmount} onChange={(e) => setRevAmount(e.target.value)} required />
            </div>
            <div className="flex items-end">
              <Button type="submit" size="sm" loading={revSaving} className="w-full justify-center">
                {t3("Registar Split", "Record Split", "Enregistrer Split")}
              </Button>
            </div>
            <div className="sm:col-span-4">
              <Input label={t3("Aplicação Fundo Desenvolvimento (10%)", "Development Fund Allocation (10%)", "Affectation Fonds Dév. (10%)")} value={revFundNote} onChange={(e) => setRevFundNote(e.target.value)} />
            </div>
            <div className="sm:col-span-2 flex items-center justify-end text-[11px] font-mono text-zinc-700">
              {grossNum > 0
                ? `Viab: ${(grossNum * vPct / 100).toLocaleString(intlLocale)} · ${t3("Parceiro", "Partner", "Partenaire")}: ${(grossNum * pPct / 100).toLocaleString(intlLocale)} · ${t3("Fundo", "Fund", "Fonds")}: ${(grossNum * fPct / 100).toLocaleString(intlLocale)}`
                : t3("Pré-visualização automática", "Automatic preview", "Aperçu automatique")}
            </div>
          </form>

          {Object.keys(totalsByCcy).length > 0 ? (
            <div className="grid gap-3 sm:grid-cols-3">
              {Object.entries(totalsByCcy).map(([ccy, t]) => (
                <div key={ccy} className="rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-3 text-xs space-y-1">
                  <p className="font-bold text-zinc-900">{t3("Consolidado", "Consolidated", "Consolidé")} ({ccy})</p>
                  <p>{t3("Bruto Formação/Cert.:", "Gross Training/Cert.:", "Brut Formation/Cert. :")} <strong className="font-mono">{t.gross.toLocaleString(intlLocale)}</strong></p>
                  <p>ViabilizA+ África: <strong className="font-mono text-teal-700">{t.viabiliza.toLocaleString(intlLocale)}</strong></p>
                  <p>{t3("Ordem / Universidade:", "Order / University:", "Ordre / Université :")} <strong className="font-mono text-blue-700">{t.partner.toLocaleString(intlLocale)}</strong></p>
                  <p>{t3("Fundo Desenvolvimento (10%):", "Development Fund (10%):", "Fonds de Dév. (10%) :")} <strong className="font-mono text-amber-700">{t.fund.toLocaleString(intlLocale)}</strong></p>
                </div>
              ))}
            </div>
          ) : null}

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-zinc-200 text-xs">
              <thead className="bg-zinc-50 text-left text-[11px] font-semibold uppercase text-zinc-500">
                <tr>
                  <th className="px-3 py-2">{t3("Acção", "Action", "Action")}</th>
                  <th className="px-3 py-2">{t3("Regra", "Rule", "Règle")}</th>
                  <th className="px-3 py-2">{t3("Bruto", "Gross", "Brut")}</th>
                  <th className="px-3 py-2">ViabilizA+</th>
                  <th className="px-3 py-2">{t3("Ordem/Univ.", "Order/Univ.", "Ordre/Univ.")}</th>
                  <th className="px-3 py-2">{t3("Fundo 10%", "10% Fund", "Fonds 10%")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 bg-white">
                {splits.map((s) => (
                  <tr key={s.id}>
                    <td className="px-3 py-2">
                      <p className="font-semibold text-zinc-900">{s.description}</p>
                      {s.fund_allocation_note ? <p className="text-[11px] text-zinc-500">{s.fund_allocation_note}</p> : null}
                    </td>
                    <td className="px-3 py-2">
                      <Badge variant={s.revenue_stream === "training" ? "info" : "success"}>
                        {s.revenue_stream === "training" ? t3("Formação", "Training", "Formation") : t3("Certificação", "Certification", "Certification")}{" "}
                        {Math.round(Number(s.viabiliza_share_pct || 80))}/{Math.round(Number(s.partner_share_pct || 10))}/{Math.round(Number(s.fund_share_pct || 10))}
                      </Badge>
                    </td>
                    <td className="px-3 py-2 font-mono">{Number(s.gross_amount).toLocaleString(intlLocale)} {s.currency}</td>
                    <td className="px-3 py-2 font-mono text-teal-800">{Number(s.viabiliza_amount).toLocaleString(intlLocale)}</td>
                    <td className="px-3 py-2 font-mono text-blue-800">{Number(s.partner_amount).toLocaleString(intlLocale)}</td>
                    <td className="px-3 py-2 font-mono text-amber-800">{Number(s.fund_amount).toLocaleString(intlLocale)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
