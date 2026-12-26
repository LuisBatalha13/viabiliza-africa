"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  Copy,
  Download,
  FileSpreadsheet,
  FileText,
  FlaskConical,
  Play,
  Radio,
  ShieldCheck,
  Upload,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api/http-client";
import {
  industriasApi,
  type IndustriasDryRunResponse,
  type IndustriasPublicResponse,
  type IndustriasSandboxResponse,
  type IndustriasVintage,
} from "@/lib/api/industrias-api";
import { IndustriasIndexChart } from "@/features/markets/components/industrias/industrias-index-chart";
import { IndustriasValidationPanel } from "@/features/markets/components/industrias/industrias-validation-panel";

function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function IndustriasWorkspace() {
  const [tab, setTab] = useState<"public" | "sandbox">("public");
  const [vintage, setVintage] = useState<IndustriasVintage>("provisorio");
  const [pubData, setPubData] = useState<IndustriasPublicResponse | null>(null);
  const [pubLoading, setPubLoading] = useState(true);

  // Sandbox & Excel state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [nDays, setNDays] = useState<number>(12);
  const [autoRestart, setAutoRestart] = useState(true);
  const [rebaseMean, setRebaseMean] = useState(false);
  const [busy, setBusy] = useState(false);
  const [dryRun, setDryRun] = useState<IndustriasDryRunResponse | null>(null);
  const [sandbox, setSandbox] = useState<IndustriasSandboxResponse | null>(null);

  const loadPublic = useCallback(async (v: IndustriasVintage) => {
    setPubLoading(true);
    try {
      const res = await industriasApi.getPublic(v);
      setPubData(res);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro ao carregar série oficial.");
    } finally {
      setPubLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPublic(vintage);
  }, [loadPublic, vintage]);

  async function handleDownloadTemplate() {
    setBusy(true);
    try {
      const { blob, filename } = await industriasApi.downloadTemplate();
      triggerBlobDownload(blob, filename);
      toast.success("Template Excel DST 001/2026 descarregado.");
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.status === 401 || error.status === 403
            ? "Inicie sessão como Administrador/Economista para descarregar o template."
            : error.message
          : "Falha ao descarregar template.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleDryRun() {
    if (!selectedFile) {
      toast.error("Seleccione primeiro um ficheiro .xlsx.");
      return;
    }
    setBusy(true);
    try {
      const res = await industriasApi.excelDryRun(selectedFile);
      setDryRun(res);
      if (res.ok) {
        toast.success(`Dry-run aprovado: ${res.companies_count} empresas, ${res.observations_count} observações.`);
      } else {
        toast.error(`Dry-run encontrou ${res.errors.length} erro(s).`);
      }
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.status === 401 || error.status === 403
            ? "Inicie sessão como Administrador/Economista para validar ficheiros Excel."
            : error.message
          : "Falha na pré-validação Excel.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleRunSandbox(useUploadedFile: boolean) {
    if (useUploadedFile && !selectedFile) {
      toast.error("Seleccione primeiro um ficheiro .xlsx.");
      return;
    }
    setBusy(true);
    try {
      const res = await industriasApi.sandboxAnalyze({
        file: useUploadedFile ? selectedFile : null,
        n_days: nDays,
        auto_restart_rule: autoRestart,
        rebase_to_base_month_mean: rebaseMean,
      });
      setSandbox(res);
      toast.success("Análise Sandbox D5 concluída (zero impacto em produção).");
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.status === 401 || error.status === 403
            ? "Inicie sessão como Administrador/Economista para executar o Sandbox."
            : error.message
          : "Falha ao executar Sandbox.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleDownloadSandboxPdf() {
    setBusy(true);
    try {
      const { blob, filename } = await industriasApi.sandboxReportPdf({
        n_days: nDays,
        auto_restart_rule: autoRestart,
        rebase_to_base_month_mean: rebaseMean,
      });
      triggerBlobDownload(blob, filename);
      toast.success("Boletim PDF (08h47 WAT · Sandbox D5) descarregado.");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Falha ao gerar PDF.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCopySocialBrief() {
    if (!sandbox?.social_brief_text) return;
    try {
      await navigator.clipboard.writeText(sandbox.social_brief_text);
      toast.success("Texto pronto para WhatsApp / TikTok copiado!");
    } catch {
      toast.error("Não foi possível copiar automaticamente.");
    }
  }

  async function handleCommitExcel(env: "sandbox" | "production") {
    if (!selectedFile) {
      toast.error("Seleccione primeiro um ficheiro .xlsx.");
      return;
    }
    setBusy(true);
    try {
      const res = await industriasApi.excelCommit(selectedFile, env, env === "sandbox" ? "D5" : "D6");
      toast.success(`Lote gravado (${env}): ${res.raw_rows_inserted} observações em ind_dados_brutos.`);
      if (env === "production") {
        void loadPublic(vintage);
      }
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.status === 503
            ? "Execute a migração 078_viabiliza_industrias_dst001.sql no SQL Editor do Supabase antes de gravar lotes."
            : error.message
          : "Falha ao gravar lote Excel.",
      );
    } finally {
      setBusy(false);
    }
  }

  const latestSandbox = sandbox?.series[sandbox.series.length - 1];
  const latestPublic = pubData?.series[pubData.series.length - 1];

  return (
    <div className="min-h-screen bg-[#f4f6f8] text-zinc-900">
      {/* Cabeçalho institucional Wise-Minimal */}
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Link
                href="/bolsa"
                className="inline-flex items-center gap-1 text-xs font-medium text-zinc-500 hover:text-zinc-900"
              >
                <ArrowLeft className="h-3.5 w-3.5" /> Viabiliza+Markets
              </Link>
              <span className="text-zinc-300">/</span>
              <span className="text-xs font-semibold text-[#0f2b46]">DST 001/2026</span>
              <Badge variant="info">Base Jan 2027 = 100</Badge>
            </div>
            <h1 className="text-xl font-bold tracking-tight text-zinc-950 sm:text-2xl">
              Índice Viabiliza+Indústrias
            </h1>
            <p className="text-xs text-zinc-500">
              Sistema estatístico auditável · Pesos v1.0: Primário 45% · Secundário 30% · Terciário 25% · Regra k ≥ 5 (Lei n.º 22/11 APD)
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/bolsa/morning-call"
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <Radio className="h-3.5 w-3.5 text-emerald-600" />
              Morning Call (08h47 WAT)
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {/* Separadores */}
        <div className="flex flex-wrap items-center gap-2 border-b border-zinc-200 pb-3">
          <button
            type="button"
            onClick={() => setTab("public")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
              tab === "public" ? "bg-[#0f2b46] text-white" : "bg-white text-zinc-700 border border-zinc-200 hover:bg-zinc-50"
            }`}
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            Série Pública Oficial
          </button>
          <button
            type="button"
            onClick={() => setTab("sandbox")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
              tab === "sandbox" ? "bg-[#0f2b46] text-white" : "bg-white text-zinc-700 border border-zinc-200 hover:bg-zinc-50"
            }`}
          >
            <FlaskConical className="h-3.5 w-3.5" />
            Sandbox D5 &amp; Upload Excel (.xlsx)
          </button>
        </div>

        {/* ABA PÚBLICA OFICIAL */}
        {tab === "public" ? (
          <div className="space-y-6">
            {pubData?.migration_required ? (
              <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <div>
                  <p className="font-semibold">Persistência oficial pendente (Supabase)</p>
                  <p className="mt-0.5 text-amber-900">
                    Execute a migração <code className="font-mono">078_viabiliza_industrias_dst001.sql</code> no SQL Editor do Supabase quando estiver pronto para gravar séries reais. O modo Sandbox D5 e o dry-run Excel já funcionam de imediato.
                  </p>
                </div>
              </div>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <label className="text-xs font-medium text-zinc-600" htmlFor="ind-vintage">
                  Vintage publicado:
                </label>
                <select
                  id="ind-vintage"
                  value={vintage}
                  onChange={(e) => setVintage(e.target.value as IndustriasVintage)}
                  className="rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-900"
                >
                  <option value="provisorio">Provisório (08h47)</option>
                  <option value="semanal_definitivo">Semanal Definitivo (Sex 17h)</option>
                  <option value="mensal_fechado">Mensal Fechado (Dia 5)</option>
                </select>
              </div>
              <span className="text-xs text-zinc-500">
                VFTA-DQ-001 · <strong className="text-zinc-800">zero dados simulados</strong> misturados na série oficial
              </span>
            </div>

            {pubLoading ? (
              <Card className="p-8 text-center text-sm text-zinc-500">A consultar série Viabiliza+Indústrias…</Card>
            ) : pubData && pubData.series.length > 0 ? (
              <div className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Último Índice Geral</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-[#0f2b46]">
                      {latestPublic?.indice_geral?.toFixed(2) ?? "—"}
                    </p>
                    <p className="mt-0.5 text-xs text-zinc-500">{latestPublic?.data}</p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Variação Diária</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-zinc-900">
                      {latestPublic?.var_diaria_pct !== null && latestPublic?.var_diaria_pct !== undefined
                        ? `${latestPublic.var_diaria_pct >= 0 ? "+" : ""}${latestPublic.var_diaria_pct.toFixed(2)}%`
                        : "—"}
                    </p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Capacidade Média</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-zinc-900">
                      {latestPublic?.capacidade_media !== null && latestPublic?.capacidade_media !== undefined
                        ? `${latestPublic.capacidade_media.toFixed(1)}%`
                        : "—"}
                    </p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Taxa de Resposta</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-emerald-700">
                      {latestPublic?.taxa_resposta !== null && latestPublic?.taxa_resposta !== undefined
                        ? `${latestPublic.taxa_resposta.toFixed(1)}%`
                        : "—"}
                    </p>
                    <p className="mt-0.5 text-xs text-zinc-500">
                      {latestPublic?.n_empresas_respondentes ?? 0} / {latestPublic?.n_empresas_activas ?? 0} empresas
                    </p>
                  </Card>
                </div>

                <Card className="p-5">
                  <h2 className="mb-3 text-sm font-semibold text-zinc-900 dark:text-zinc-100">Evolução Diária (Base Janeiro 2027 = 100)</h2>
                  <IndustriasIndexChart series={pubData.series} baseLabel={pubData.base_label} />
                </Card>
              </div>
            ) : (
              <Card className="space-y-3 p-8 text-center">
                <Activity className="mx-auto h-8 w-8 text-zinc-400 dark:text-zinc-500" />
                <h2 className="text-base font-bold text-zinc-900 dark:text-zinc-100">Aguardando Base Oficial — Janeiro 2027 = 100</h2>
                <p className="mx-auto max-w-xl text-xs leading-relaxed text-zinc-600 dark:text-zinc-300">
                  De acordo com a norma <strong>VFTA-DQ-001</strong>, nenhum dado sintético é apresentado como índice observado. Assim que o painel oficial iniciar a recolha diária (ou carregar lotes verificados via Excel), a série pública aparecerá aqui automaticamente.
                </p>
                <div className="pt-2">
                  <Button type="button" onClick={() => setTab("sandbox")}>
                    <FlaskConical className="h-4 w-4" />
                    Abrir Sandbox D5 &amp; Excel Workbench
                  </Button>
                </div>
              </Card>
            )}
          </div>
        ) : (
          /* ABA SANDBOX D5 & EXCEL WORKBENCH */
          <div className="space-y-6">
            <div className="flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950 dark:border-amber-500/30 dark:bg-amber-950/40 dark:text-amber-200">
              <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 dark:text-amber-400" />
              <p>
                <strong>SANDBOX · D5 SIMULATED</strong> — Todo o processamento aqui decorre isolado em memória/staging e{" "}
                <strong>nunca contamina</strong> os índices oficiais publicados. Requer sessão de Administrador/Economista.
              </p>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              {/* Bloco Excel */}
              <Card className="space-y-4 p-5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FileSpreadsheet className="h-4 w-4 text-emerald-700" />
                    <h2 className="text-sm font-bold text-zinc-900">Ingestão Excel Auditável (.xlsx)</h2>
                  </div>
                  <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => void handleDownloadTemplate()}>
                    <Download className="h-3.5 w-3.5" />
                    Template
                  </Button>
                </div>
                <p className="text-xs text-zinc-600">
                  4 folhas obrigatórias/opcionais: <code className="font-mono">A_EMPRESAS</code>,{" "}
                  <code className="font-mono">B_DADOS_BRUTOS</code>, <code className="font-mono">CALENDARIO_FERIADOS</code>,{" "}
                  <code className="font-mono">INE_IPI_OFICIAL</code>. Ficheiros <code className="font-mono">.xlsm</code> são bloqueados.
                </p>

                <input
                  type="file"
                  accept=".xlsx"
                  onChange={(e) => {
                    setSelectedFile(e.target.files?.[0] ?? null);
                    setDryRun(null);
                  }}
                  className="block w-full rounded-lg border border-zinc-200 bg-zinc-50 p-2 text-xs text-zinc-700 file:mr-3 file:rounded-md file:border-0 file:bg-[#0f2b46] file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
                />

                <div className="flex flex-wrap gap-2">
                  <Button type="button" size="sm" variant="outline" disabled={busy || !selectedFile} onClick={() => void handleDryRun()}>
                    <Upload className="h-3.5 w-3.5" />
                    Dry-Run (Validar)
                  </Button>
                  <Button type="button" size="sm" disabled={busy || !selectedFile} onClick={() => void handleRunSandbox(true)}>
                    <Play className="h-3.5 w-3.5" />
                    Analisar em Sandbox
                  </Button>
                  <Button type="button" size="sm" variant="outline" disabled={busy || !selectedFile} onClick={() => void handleCommitExcel("sandbox")}>
                    Gravar Sandbox (078)
                  </Button>
                </div>

                {dryRun ? (
                  <div className="rounded-lg border border-zinc-200 bg-zinc-50 p-3 text-xs space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-zinc-900">
                        {dryRun.ok ? "Pré-validação aprovada" : "Erros encontrados"}
                      </span>
                      {dryRun.sha256_hash ? (
                        <span className="font-mono text-[10px] text-zinc-500">
                          SHA-256: {dryRun.sha256_hash.slice(0, 14)}…
                        </span>
                      ) : null}
                    </div>
                    <p className="text-zinc-600">
                      Empresas: <strong>{dryRun.companies_count ?? 0}</strong> · Observações:{" "}
                      <strong>{dryRun.observations_count ?? 0}</strong> · Avisos:{" "}
                      <strong>{dryRun.warnings?.length ?? 0}</strong> · Erros:{" "}
                      <strong>{dryRun.errors.length}</strong>
                    </p>
                    {dryRun.errors.slice(0, 3).map((er, i) => (
                      <p key={i} className="text-rose-700">
                        [{er.sheet} L{er.row}] {er.message}
                      </p>
                    ))}
                  </div>
                ) : null}
              </Card>

              {/* Bloco Sandbox Stress-Test */}
              <Card className="space-y-4 p-5">
                <div className="flex items-center gap-2">
                  <FlaskConical className="h-4 w-4 text-amber-700" />
                  <h2 className="text-sm font-bold text-zinc-900">Simulação Automática &amp; Stress-Test (D5)</h2>
                </div>
                <p className="text-xs text-zinc-600">
                  Testa o motor DST 001/2026 com 18 empresas (6 por sector) incluindo não-resposta, paragem por energia + retoma automática, outlier &gt;20% e divergência produção/capacidade.
                </p>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-medium text-zinc-700" htmlFor="sbx-days">
                      Dias úteis simulados
                    </label>
                    <select
                      id="sbx-days"
                      value={nDays}
                      onChange={(e) => setNDays(Number(e.target.value))}
                      className="w-full rounded-lg border border-zinc-200 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value={10}>10 dias úteis</option>
                      <option value={12}>12 dias úteis</option>
                      <option value={22}>22 dias úteis (~1 mês)</option>
                      <option value={44}>44 dias úteis (~2 meses)</option>
                    </select>
                  </div>
                  <div className="space-y-2 pt-5 text-xs">
                    <label className="flex items-center gap-2 text-zinc-700">
                      <input type="checkbox" checked={autoRestart} onChange={(e) => setAutoRestart(e.target.checked)} />
                      Regra automática pós-paragem (Q=0)
                    </label>
                    <label className="flex items-center gap-2 text-zinc-700">
                      <input type="checkbox" checked={rebaseMean} onChange={(e) => setRebaseMean(e.target.checked)} />
                      Renormalizar média Jan/2027 = 100
                    </label>
                  </div>
                </div>

                <Button type="button" loading={busy} onClick={() => void handleRunSandbox(false)}>
                  <Play className="h-4 w-4" />
                  Executar Análise Automática Sandbox D5
                </Button>
              </Card>
            </div>

            {sandbox ? (
              <div className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Último Índice (D5)</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-[#0f2b46]">
                      {latestSandbox?.indice_geral?.toFixed(2) ?? "—"}
                    </p>
                    <p className="text-[11px] text-zinc-500">{sandbox.series.length} dias úteis</p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Outliers &gt;20%</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-amber-700">
                      {sandbox.alert_summary.outliers}
                    </p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Div. Prod/Cap</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-amber-700">
                      {sandbox.alert_summary.divergencias}
                    </p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Retomas (Q=0)</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-emerald-700">
                      {sandbox.alert_summary.retomas_pos_paragem}
                    </p>
                  </Card>
                  <Card className="p-4">
                    <p className="text-[11px] font-medium uppercase tracking-wide text-zinc-500">Chain Drift</p>
                    <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-zinc-900">
                      {sandbox.chain_drift_diagnostic.available && sandbox.chain_drift_diagnostic.chain_drift_points !== undefined
                        ? `${sandbox.chain_drift_diagnostic.chain_drift_points >= 0 ? "+" : ""}${sandbox.chain_drift_diagnostic.chain_drift_points.toFixed(2)} pts`
                        : "—"}
                    </p>
                    <p className="text-[11px] text-zinc-500">Encadeado vs Laspeyres fixo</p>
                  </Card>
                </div>

                <Card className="space-y-3 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <h3 className="text-sm font-bold text-zinc-900">Série Sandbox — Geral &amp; 3 Sectores</h3>
                      <Badge variant="warning">D5 · SIMULATED</Badge>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => void handleDownloadSandboxPdf()}>
                        <FileText className="h-3.5 w-3.5" />
                        PDF 1 pág. (08h47)
                      </Button>
                      {sandbox.social_brief_text ? (
                        <Button type="button" size="sm" variant="outline" onClick={() => void handleCopySocialBrief()}>
                          <Copy className="h-3.5 w-3.5" />
                          Copiar WhatsApp/TikTok
                        </Button>
                      ) : null}
                    </div>
                  </div>
                  <IndustriasIndexChart series={sandbox.series} baseLabel={sandbox.base_label} />
                </Card>

                <Card className="space-y-3 p-5">
                  <h3 className="text-sm font-bold text-zinc-900">Painel de Validação (20h00) — Semáforo &amp; Cruzamentos</h3>
                  <IndustriasValidationPanel panels={sandbox.validation_panels} />
                </Card>

                <Card className="space-y-3 p-5">
                  <h3 className="text-sm font-bold text-zinc-900">Agregação Semanal (Média Aritmética dos Níveis Diários)</h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-zinc-200 bg-zinc-50 text-[11px] font-semibold uppercase text-zinc-500">
                        <tr>
                          <th className="px-3 py-2">Período</th>
                          <th className="px-3 py-2 text-right">Dias</th>
                          <th className="px-3 py-2 text-right">Média Geral</th>
                          <th className="px-3 py-2 text-right">Mín.</th>
                          <th className="px-3 py-2 text-right">Máx.</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-100">
                        {sandbox.aggregations.semanal.map((b) => (
                          <tr key={b.periodo}>
                            <td className="px-3 py-2 font-mono font-medium">{b.periodo}</td>
                            <td className="px-3 py-2 text-right font-mono tabular-nums">{b.n_dias}</td>
                            <td className="px-3 py-2 text-right font-mono font-semibold tabular-nums">{b.indice_geral_medio.toFixed(2)}</td>
                            <td className="px-3 py-2 text-right font-mono tabular-nums text-zinc-600">{b.min.toFixed(2)}</td>
                            <td className="px-3 py-2 text-right font-mono tabular-nums text-zinc-600">{b.max.toFixed(2)}</td>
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
