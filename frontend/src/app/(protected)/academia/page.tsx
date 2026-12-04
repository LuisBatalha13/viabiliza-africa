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
import { ValidationLabPanel } from "@/features/academia/components/validation-lab-panel";
import { academiaApi } from "@/lib/api/academia-api";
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
  const [manualLang, setManualLang] = useState<"pt" | "en">(locale === "en" ? "en" : "pt");
  const [manual, setManual] = useState<AcademiaManualResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeChapterId, setActiveChapterId] = useState<string>(initialChapter || "cap1_viability");
  const [searchQ, setSearchQ] = useState("");
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);

  const loadManual = useCallback(async (lang: "pt" | "en") => {
    setLoading(true);
    try {
      const data = await academiaApi.getManual(lang);
      setManual(data);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar Manual ViabilizA+ Academia");
    } finally {
      setLoading(false);
    }
  }, []);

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
      toast.success(`${filename} transferido com sucesso`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao exportar manual");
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

  const isEn = manual.language === "en";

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
              <Badge variant="warning">Reference Manual · EViews / Stata Style</Badge>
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
            </div>

            <Button
              size="sm"
              className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300"
              loading={downloadingKey === "pdf:full"}
              onClick={() => void handleExport("pdf")}
            >
              <Download className="h-3.5 w-3.5" />
              {isEn ? "Download Full Manual (PDF)" : "Descarregar Manual Completo (PDF)"}
            </Button>
            <Button
              size="sm"
              variant="secondary"
              className="bg-white text-[#0B2265] hover:bg-slate-100"
              loading={downloadingKey === "docx:full"}
              onClick={() => void handleExport("docx")}
            >
              <FileText className="h-3.5 w-3.5" />
              {isEn ? "Instructor Word (.docx)" : "Syllabus & Guia Docente (.docx)"}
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
          {isEn ? "Academic Reference Manual" : "Manual Académico Oficial"}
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
          {isEn ? "Validation Lab (Stata / R / EViews / Gretl)" : "Validation Lab (Auditoria Stata / R / EViews)"}
        </button>
      </div>

      {activeTab === "validation-lab" ? (
        <ValidationLabPanel
          language={manualLang}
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
              placeholder={
                isEn
                  ? "Search any formula, variable or exam note (e.g. WACC, Hamada, Black-Scholes, DSCR, LTV, Gordon)..."
                  : "Pesquisar fórmula, variável ou conceito (ex.: WACC, Hamada, Black-Scholes, DSCR, LTV, Gordon, Fisher)..."
              }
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
              {isEn ? `Export ${activeChapter.code} PDF` : `Baixar ${activeChapter.code} em PDF`}
            </Button>
          ) : null}
        </div>
      </Card>

      {/* Main Split: Left TOC + Right Manual Reader */}
      <div className="grid gap-5 lg:grid-cols-12">
        <aside className="space-y-2 lg:col-span-4">
          <Card variant="panel" className="p-3">
            <p className="mb-2 px-1 text-[10px] font-bold uppercase tracking-wider text-slate-500">
              {isEn ? "Reference Manual Index" : "Índice do Manual Académico"}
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
                        {ch.topics.length} {isEn ? "topics" : "tópicos"}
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
              {isEn ? "For Universities & Instructors" : "Uso em Sala de Aula & Moodle"}
            </p>
            <p className="mt-1.5 leading-relaxed text-slate-600">
              {isEn
                ? "Professors can export the editable DOCX Syllabus or combine these formulas with the Student/Instructor Academic Reports inside any Project."
                : "Os docentes podem exportar o Word (.docx) editável do plano de curso e combinar este manual com o Relatório Académico (Edição Docente / Estudante) dentro dos Projectos."}
            </p>
          </Card>
        </aside>

        <div className="space-y-4 lg:col-span-8">
          {!activeChapter ? (
            <Card variant="panel" className="py-10 text-center text-xs text-slate-500">
              {isEn ? "No matching formula found." : "Nenhuma fórmula encontrada para essa pesquisa."}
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
                          <th className="w-32 p-2 text-left">{isEn ? "Symbol" : "Variável"}</th>
                          <th className="p-2 text-left">{isEn ? "Definition & Economic Meaning" : "Definição & Significado Económico"}</th>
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
                      <strong>{isEn ? "Inputs:" : "Dados:"}</strong> {topic.worked_example.inputs}
                    </p>
                    <ul className="mt-1.5 space-y-0.5 font-mono text-[11px] text-slate-800">
                      {topic.worked_example.steps.map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                    <p className="mt-2 font-semibold text-emerald-900">
                      {isEn ? "Result:" : "Resultado:"} {topic.worked_example.result}
                    </p>
                    <p className="mt-0.5 text-slate-700">{topic.worked_example.interpretation}</p>
                  </div>

                  {/* Software Traceability & Exam Trap */}
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 bg-white p-2.5 text-[11px]">
                      <p className="flex items-center gap-1 font-bold text-[#0B2265]">
                        <Cpu className="h-3.5 w-3.5" />
                        {isEn ? "Where Computed in ViabilizA+" : "Onde é Calculado no Software"}
                      </p>
                      <p className="mt-1 text-slate-600">{topic.software_module}</p>
                    </div>
                    <div className="rounded-lg border border-amber-300/70 bg-amber-50/60 p-2.5 text-[11px]">
                      <p className="flex items-center gap-1 font-bold text-amber-950">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-700" />
                        {isEn ? "Exam / Analyst Trap" : "Armadilha Clássica em Exame / Análise"}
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
              eyebrow={isEn ? "Faculty Teaching Plan" : "Plano Lectivo Universitário"}
              title={isEn ? "12-Week University Course Syllabus & Computer Labs" : "Mapa Semanal de Disciplina (12 Semanas) & Laboratórios"}
              description={isEn ? "Ready to import into MIT/SADC/PALOP Corporate Finance & Project Appraisal courses." : "Pronto para adopção em cursos de Finanças Corporativas, Econometria Aplicada e Avaliação de Projectos."}
            />
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2 text-left">{isEn ? "Week" : "Semana"}</th>
                    <th className="p-2 text-left">{isEn ? "Topic & Formulas" : "Tema Lectivo & Fórmulas"}</th>
                    <th className="p-2 text-left">{isEn ? "ViabilizA+ Computer Lab" : "Laboratório no Software"}</th>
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
                {isEn ? "Core Academic Bibliography" : "Bibliografia Académica & Referências Institucionais"}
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
