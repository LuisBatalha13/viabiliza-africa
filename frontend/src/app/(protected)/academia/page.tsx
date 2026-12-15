"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Cpu,
  Download,
  FileText,
  GraduationCap,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ValidationLabPanel } from "@/features/academia/components/validation-lab-panel";
import { academiaApi } from "@/lib/api/academia-api";
import { ecosystemApi, type AcademicCohort } from "@/lib/api/ecosystem-api";
import { ApiError } from "@/lib/api/http-client";
import type { AcademiaManualResponse, ManualChapter } from "@/lib/types/academia";

function AcademiaManualContent() {
  const { locale } = useI18n();
  const searchParams = useSearchParams();
  const initialChapter = searchParams.get("chapter");
  const initialTab = searchParams.get("tab") === "validation-lab" ? "validation-lab" : "manual";
  const initialSourceTypeRaw = searchParams.get("source_type");
  const initialSourceType =
    initialSourceTypeRaw === "ipo_mandate" || initialSourceTypeRaw === "project"
      ? initialSourceTypeRaw
      : "manual";
  const initialSourceId = searchParams.get("source_id") || undefined;

  const [activeTab, setActiveTab] = useState<"manual" | "validation-lab">(initialTab);
  const [manualLang, setManualLang] = useState<"pt" | "en" | "fr">(
    locale === "fr" ? "fr" : locale === "en" ? "en" : "pt",
  );
  useEffect(() => {
    setManualLang(locale === "fr" ? "fr" : locale === "en" ? "en" : "pt");
  }, [locale]);
  const [manual, setManual] = useState<AcademiaManualResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeChapterId, setActiveChapterId] = useState<string>(initialChapter || "cap1_viability");
  const [searchQ, setSearchQ] = useState("");
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [cohorts, setCohorts] = useState<AcademicCohort[]>([]);
  const [issuedCertificationsCount, setIssuedCertificationsCount] = useState<number>(0);

  useEffect(() => {
    let active = true;
    ecosystemApi
      .academiaOverview()
      .then((res) => {
        if (!active) return;
        setCohorts(res.cohorts || []);
        setIssuedCertificationsCount(res.certifications_count || 0);
      })
      .catch(() => {
        // Silent fallback before Supabase 066 migration or network unavailability
      });
    return () => {
      active = false;
    };
  }, []);

  const loadManual = useCallback(async (lang: "pt" | "en" | "fr") => {
    setLoading(true);
    try {
      const data = await academiaApi.getManual(lang);
      setManual(data);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao carregar Manual ViabilizA+ Academia",
              "Error loading ViabilizA+ Academy Manual",
              "Erreur lors du chargement du Manuel ViabilizA+ Académie",
            ),
      );
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    void loadManual(manualLang);
  }, [loadManual, manualLang]);

  useEffect(() => {
    if (initialChapter && manual?.chapters.some((c) => c.id === initialChapter)) {
      setActiveChapterId(initialChapter);
    }
  }, [initialChapter, manual]);

  async function handleExport(fmt: "pdf" | "docx", chapterOnly?: string) {
    const key = `${fmt}:${chapterOnly || "full"}`;
    setDownloadingKey(key);
    try {
      const { blob, filename } = await academiaApi.exportManual(fmt, manualLang, chapterOnly);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(
        tri(
          locale,
          `${filename} transferido com sucesso`,
          `${filename} downloaded successfully`,
          `${filename} téléchargé avec succès`,
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao exportar manual", "Error exporting manual", "Erreur lors de l'exportation du manuel"),
      );
    } finally {
      setDownloadingKey(null);
    }
  }

  const filteredChapters = useMemo(() => {
    if (!manual) return [];
    const q = searchQ.trim().toLowerCase();
    if (!q) return manual.chapters;
    return manual.chapters
      .map((ch) => ({
        ...ch,
        topics: ch.topics.filter((t) => {
          const blob = `${t.title} ${t.formula} ${t.exam_trap} ${t.software_module} ${t.variables.map((v) => `${v.symbol} ${v.meaning}`).join(" ")}`.toLowerCase();
          return blob.includes(q);
        }),
      }))
      .filter((ch) => ch.topics.length > 0 || `${ch.title} ${ch.subtitle}`.toLowerCase().includes(q));
  }, [manual, searchQ]);

  const activeChapter: ManualChapter | null = useMemo(() => {
    if (!filteredChapters.length) return null;
    if (searchQ.trim()) return filteredChapters[0];
    return filteredChapters.find((c) => c.id === activeChapterId) ?? filteredChapters[0];
  }, [filteredChapters, activeChapterId, searchQ]);

  if (loading && !manual) return <PageLoader />;
  if (!manual) return null;

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-br from-[#07163E] via-[#0B2265] to-[#132F7A] p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <GraduationCap className="h-5 w-5 text-amber-400" />
              <span className="text-xs font-bold uppercase tracking-wider text-amber-300">
                {manual.edition}
              </span>
              <Badge variant="warning">
                {tri(locale, "Manual de Referência · Estilo EViews / Stata", "Reference Manual · EViews / Stata Style", "Manuel de Référence · Style EViews / Stata")}
              </Badge>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">{manual.title}</h1>
            <p className="max-w-3xl text-xs text-slate-200">{manual.subtitle}</p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {manual.alignment_badges.map((b) => (
                <span key={b} className="rounded-full bg-white/10 px-2.5 py-0.5 text-[10px] font-semibold text-amber-200">
                  {b}
                </span>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-lg border border-white/20 bg-white/10 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setManualLang("pt")}
                className={`rounded-md px-2.5 py-1 font-semibold transition ${
                  manualLang === "pt" ? "bg-amber-400 text-slate-950" : "text-white hover:bg-white/10"
                }`}
              >
                Português
              </button>
              <button
                type="button"
                onClick={() => setManualLang("en")}
                className={`rounded-md px-2.5 py-1 font-semibold transition ${
                  manualLang === "en" ? "bg-amber-400 text-slate-950" : "text-white hover:bg-white/10"
                }`}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => setManualLang("fr")}
                className={`rounded-md px-2.5 py-1 font-semibold transition ${
                  manualLang === "fr" ? "bg-amber-400 text-slate-950" : "text-white hover:bg-white/10"
                }`}
              >
                Français
              </button>
            </div>

            <Button
              size="sm"
              className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300"
              loading={downloadingKey === "pdf:full"}
              onClick={() => void handleExport("pdf")}
            >
              <Download className="h-3.5 w-3.5" />
              {tri(locale, "Descarregar Manual Completo (PDF)", "Download Full Manual (PDF)", "Télécharger le Manuel Complet (PDF)")}
            </Button>
            <Button
              size="sm"
              variant="secondary"
              className="bg-white text-[#0B2265] hover:bg-slate-100"
              loading={downloadingKey === "docx:full"}
              onClick={() => void handleExport("docx")}
            >
              <FileText className="h-3.5 w-3.5" />
              {tri(locale, "Syllabus & Guia Docente (.docx)", "Instructor Word (.docx)", "Syllabus & Guide Enseignant (.docx)")}
            </Button>
          </div>
        </div>
      </div>

      {/* Top Workspace Tabs */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setActiveTab("manual")}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-bold transition ${
            activeTab === "manual"
              ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
              : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          <BookOpen className="h-4 w-4" />
          {tri(locale, "Manual Académico Oficial", "Academic Reference Manual", "Manuel Académique Officiel")}
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("validation-lab")}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-bold transition ${
            activeTab === "validation-lab"
              ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
              : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          <ShieldCheck className="h-4 w-4 text-amber-400" />
          {tri(locale, "Validation Lab (Auditoria Stata / R / EViews)", "Validation Lab (Stata / R / EViews / Gretl)", "Validation Lab (Audit Stata / R / EViews)")}
        </button>
      </div>

      {activeTab === "validation-lab" ? (
        <ValidationLabPanel
          language={manualLang === "pt" ? "pt" : "en"}
          initialSourceType={initialSourceType}
          initialSourceId={initialSourceId}
        />
      ) : (
        <>
          {/* Search & Filter */}
          <Card variant="panel" className="p-3.5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="relative flex-1 min-w-[260px]">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={searchQ}
              onChange={(e) => setSearchQ(e.target.value)}
              placeholder={tri(
                locale,
                "Pesquisar fórmula, variável ou conceito (ex.: WACC, Hamada, Black-Scholes, DSCR, LTV, Gordon, Fisher)...",
                "Search any formula, variable or exam note (e.g. WACC, Hamada, Black-Scholes, DSCR, LTV, Gordon)...",
                "Rechercher une formule, variable ou notion (ex. : WACC, Hamada, Black-Scholes, DSCR, LTV, Gordon)...",
              )}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-xs text-slate-800"
            />
          </div>
          {activeChapter ? (
            <Button
              size="sm"
              variant="outline"
              loading={downloadingKey === `pdf:${activeChapter.id}`}
              onClick={() => void handleExport("pdf", activeChapter.id)}
            >
              <Download className="h-3.5 w-3.5" />
              {tri(locale, `Baixar ${activeChapter.code} em PDF`, `Export ${activeChapter.code} PDF`, `Exporter ${activeChapter.code} en PDF`)}
            </Button>
          ) : null}
        </div>
      </Card>

      {/* Main Split: Left TOC + Right Manual Reader */}
      <div className="grid gap-5 lg:grid-cols-12">
        <aside className="space-y-2 lg:col-span-4">
          <Card variant="panel" className="p-3">
            <p className="mb-2 px-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              {tri(locale, "Índice do Manual Académico", "Reference Manual Index", "Index du Manuel Académique")}
            </p>
            <div className="space-y-1.5">
              {(searchQ.trim() ? filteredChapters : manual.chapters).map((ch) => {
                const isActive = activeChapter?.id === ch.id;
                return (
                  <button
                    key={ch.id}
                    type="button"
                    onClick={() => {
                      setSearchQ("");
                      setActiveChapterId(ch.id);
                    }}
                    className={`w-full rounded-xl border p-3 text-left transition ${
                      isActive
                        ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
                        : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`text-[10px] font-bold uppercase ${
                          isActive ? "text-amber-300" : "text-[#0B2265]"
                        }`}
                      >
                        {ch.code}
                      </span>
                      <span className={`text-[10px] ${isActive ? "text-slate-200" : "text-slate-400"}`}>
                        {ch.topics.length} {tri(locale, "tópicos", "topics", "sujets")}
                      </span>
                    </div>
                    <p className="mt-0.5 text-xs font-bold leading-snug">{ch.title}</p>
                    <p className={`mt-0.5 text-[11px] leading-snug ${isActive ? "text-slate-200" : "text-slate-500"}`}>
                      {ch.curriculum_alignment}
                    </p>
                  </button>
                );
              })}
            </div>
          </Card>

          <Card variant="panel" className="p-3.5 text-xs">
            <p className="flex items-center gap-1.5 font-bold text-[#0B2265]">
              <BookOpen className="h-4 w-4 text-amber-500" />
              {tri(locale, "Uso em Sala de Aula & Moodle", "For Universities & Instructors", "Usage Universitaire & Moodle")}
            </p>
            <p className="mt-1.5 leading-relaxed text-slate-600">
              {tri(
                locale,
                "Os docentes podem exportar o Word (.docx) editável do plano de curso e combinar este manual com o Relatório Académico (Edição Docente / Estudante) dentro dos Projectos.",
                "Professors can export the editable DOCX Syllabus or combine these formulas with the Student/Instructor Academic Reports inside any Project.",
                "Les enseignants peuvent exporter le plan de cours modifiable (.docx) et combiner ce manuel avec le Rapport Académique (Édition Enseignant / Étudiant) dans chaque Projet.",
              )}
            </p>
          </Card>
        </aside>

        <div className="space-y-4 lg:col-span-8">
          {!activeChapter ? (
            <Card variant="panel" className="py-10 text-center text-xs text-slate-500">
              {tri(locale, "Nenhuma fórmula encontrada para essa pesquisa.", "No matching formula found.", "Aucune formule trouvée pour cette recherche.")}
            </Card>
          ) : (
            <>
              <Card variant="panel">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="info">{activeChapter.code}</Badge>
                  <span className="text-[11px] font-medium text-slate-500">
                    {activeChapter.curriculum_alignment}
                  </span>
                </div>
                <h2 className="mt-1.5 text-xl font-bold text-[#0B2265]">{activeChapter.title}</h2>
                <p className="text-xs font-medium text-slate-600">{activeChapter.subtitle}</p>
                <p className="mt-2 text-xs leading-relaxed text-slate-700">{activeChapter.summary}</p>
              </Card>

              {activeChapter.topics.map((topic) => (
                <Card key={topic.id} variant="panel" className="space-y-3">
                  <h3 className="text-base font-bold text-slate-900">{topic.title}</h3>

                  {/* Formula Callout */}
                  <div className="rounded-xl border-l-4 border-l-amber-400 border border-slate-200 bg-slate-50 px-4 py-3 font-mono text-xs font-bold text-[#0B2265] sm:text-sm">
                    {topic.formula}
                  </div>

                  {/* Variables Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                          <th className="w-32 p-2 text-left">{tri(locale, "Variável", "Symbol", "Variable")}</th>
                          <th className="p-2 text-left">{tri(locale, "Definição & Significado Económico", "Definition & Economic Meaning", "Définition & Sens Économique")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {topic.variables.map((v) => (
                          <tr key={v.symbol} className="border-b border-slate-100">
                            <td className="p-2 font-mono font-bold text-[#0B2265]">{v.symbol}</td>
                            <td className="p-2 text-slate-700">{v.meaning}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Worked Numerical Example */}
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3.5 text-xs">
                    <p className="flex items-center gap-1.5 font-bold text-emerald-950">
                      <Sparkles className="h-3.5 w-3.5 text-emerald-700" />
                      {topic.worked_example.title}
                    </p>
                    <p className="mt-1 text-slate-700">
                      <strong>{tri(locale, "Dados:", "Inputs:", "Données :")}</strong> {topic.worked_example.inputs}
                    </p>
                    <ul className="mt-1.5 space-y-0.5 font-mono text-[11px] text-slate-800">
                      {topic.worked_example.steps.map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                    <p className="mt-2 font-semibold text-emerald-900">
                      {tri(locale, "Resultado:", "Result:", "Résultat :")} {topic.worked_example.result}
                    </p>
                    <p className="mt-0.5 text-slate-700">{topic.worked_example.interpretation}</p>
                  </div>

                  {/* Software Traceability & Exam Trap */}
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 bg-white p-2.5 text-[11px]">
                      <p className="flex items-center gap-1 font-bold text-[#0B2265]">
                        <Cpu className="h-3.5 w-3.5" />
                        {tri(locale, "Onde é Calculado no Software", "Where Computed in ViabilizA+", "Où Calculé dans le Logiciel")}
                      </p>
                      <p className="mt-1 text-slate-600">{topic.software_module}</p>
                    </div>
                    <div className="rounded-lg border border-amber-300/70 bg-amber-50/60 p-2.5 text-[11px]">
                      <p className="flex items-center gap-1 font-bold text-amber-950">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-700" />
                        {tri(locale, "Armadilha Clássica em Exame / Análise", "Exam / Analyst Trap", "Piège Classique d'Examen / Analyse")}
                      </p>
                      <p className="mt-1 text-amber-900">{topic.exam_trap}</p>
                    </div>
                  </div>
                </Card>
              ))}
            </>
          )}

          {/* Syllabus & Bibliography */}
          <Card variant="panel">
            <CardHeader
              eyebrow={tri(locale, "Plano Lectivo Universitário", "Faculty Teaching Plan", "Plan de Cours Universitaire")}
              title={tri(
                locale,
                "Mapa Semanal de Disciplina (12 Semanas) & Laboratórios",
                "12-Week University Course Syllabus & Computer Labs",
                "Programme Hebdomadaire de Cours (12 Semaines) & TP",
              )}
              description={tri(
                locale,
                "Pronto para adopção em cursos de Finanças Corporativas, Econometria Aplicada e Avaliação de Projectos.",
                "Ready to import into MIT/SADC/PALOP Corporate Finance & Project Appraisal courses.",
                "Prêt pour l'intégration dans les cours de Finance d'Entreprise, Économétrie Appliquée et Évaluation de Projets.",
              )}
            />
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2 text-left">{tri(locale, "Semana", "Week", "Semaine")}</th>
                    <th className="p-2 text-left">{tri(locale, "Tema Lectivo & Fórmulas", "Topic & Formulas", "Thème & Formules")}</th>
                    <th className="p-2 text-left">{tri(locale, "Laboratório no Software", "ViabilizA+ Computer Lab", "Atelier sur le Logiciel")}</th>
                  </tr>
                </thead>
                <tbody>
                  {manual.syllabus_weeks.map((w) => (
                    <tr key={w.week} className="border-b border-slate-100">
                      <td className="p-2 font-bold text-[#0B2265] whitespace-nowrap">{w.week}</td>
                      <td className="p-2 font-medium text-slate-800">{w.theme}</td>
                      <td className="p-2 text-slate-600">{w.lab}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 border-t border-slate-200 pt-3">
              <p className="text-xs font-bold text-[#0B2265]">
                {tri(locale, "Bibliografia Académica & Referências Institucionais", "Core Academic Bibliography", "Bibliographie Académique & Références")}
              </p>
              <ul className="mt-1.5 space-y-1 text-[11px] text-slate-600">
                {manual.bibliography.map((ref) => (
                  <li key={ref}>• {ref}</li>
                ))}
              </ul>
            </div>
          </Card>
        </div>
      </div>

      {cohorts.length > 0 && (
        <Card className="mt-6 border-[#0059B2]/20 bg-white">
          <CardHeader
            title={tri(
              locale,
              "Turmas Universitárias Activas & Certificação Académica",
              "Active University Cohorts & Academic Certification",
              "Cohortes Universitaires Actives & Certification Académique",
            )}
            description={tri(
              locale,
              `${cohorts.length} turma(s) em curso · ${issuedCertificationsCount} certificação(ões) emitida(s)`,
              `${cohorts.length} active cohort(s) · ${issuedCertificationsCount} issued certification(s)`,
              `${cohorts.length} cohorte(s) active(s) · ${issuedCertificationsCount} certification(s) émise(s)`,
            )}
            action={
              <Badge variant="info">
                {tri(locale, "Academia ViabilizA+", "ViabilizA+ Academy", "Académie ViabilizA+")}
              </Badge>
            }
          />
          <div className="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {cohorts.map((cohort) => (
              <div
                key={cohort.id}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs text-slate-700"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-bold text-[#0B2265]">{cohort.university_name}</p>
                    <p className="text-[11px] font-medium text-[#0059B2]">
                      {cohort.cohort_code} · {cohort.course_name}
                    </p>
                  </div>
                  <Badge variant={cohort.status === "active" ? "success" : "default"}>
                    {cohort.country}
                  </Badge>
                </div>
                <p className="mt-2 text-[11px] text-slate-600">
                  {tri(locale, "Docente:", "Lecturer:", "Enseignant:")}{" "}
                  <span className="font-semibold text-slate-800">{cohort.lecturer_name}</span>
                </p>
                <div className="mt-2.5 grid grid-cols-3 gap-1.5 rounded-lg border border-slate-200 bg-white p-2 text-center text-[11px]">
                  <div>
                    <p className="text-slate-500">{tri(locale, "Vagas", "Seats", "Places")}</p>
                    <p className="font-bold text-[#0B2265]">
                      {cohort.student_seats_used}/{cohort.student_seats_total}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">{tri(locale, "TFC/Inv.", "Research", "Recherche")}</p>
                    <p className="font-bold text-[#0B2265]">{cohort.research_outputs_count}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">{tri(locale, "Estágios", "Interns", "Stages")}</p>
                    <p className="font-bold text-[#0B2265]">{cohort.internships_placed_count}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
        </>
      )}
    </div>
  );
}

export default function AcademiaPage() {
  return (
    <Suspense fallback={<PageLoader layout="section" />}>
      <AcademiaManualContent />
    </Suspense>
  );
}
