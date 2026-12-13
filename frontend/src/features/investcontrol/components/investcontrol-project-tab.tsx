"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  FileDown,
  GitPullRequest,
  Lock,
  Plus,
  Rocket,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiError } from "@/lib/api/http-client";
import { investControlApi } from "@/lib/api/investcontrol-api";
import type {
  InvestControlChangeSimulation,
  InvestControlDashboardResponse,
} from "@/lib/types/investcontrol";
import type { Project } from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";

type SubView = "evm" | "variance" | "changes" | "covenants";

function SCurveSvg({
  points,
  en,
}: {
  points: { period: string; pv: number; ev: number; ac: number }[];
  en: boolean;
}) {
  const safe = points.length >= 2 ? points : [{ period: "T0", pv: 0, ev: 0, ac: 0 }, ...(points.length ? points : [{ period: "Atual", pv: 0, ev: 0, ac: 0 }])];
  const W = 680;
  const H = 220;
  const padL = 56;
  const padR = 20;
  const padT = 18;
  const padB = 34;
  const cw = W - padL - padR;
  const ch = H - padT - padB;
  const maxVal = Math.max(1, ...safe.flatMap((p) => [p.pv, p.ev, p.ac])) * 1.12;

  const toX = (i: number) => padL + (i / Math.max(1, safe.length - 1)) * cw;
  const toY = (v: number) => padT + ch - (v / maxVal) * ch;
  const poly = (getter: (p: (typeof safe)[0]) => number) =>
    safe.map((p, i) => `${toX(i).toFixed(1)},${toY(getter(p)).toFixed(1)}`).join(" ");

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${W} ${H}`} className="h-56 w-full min-w-[480px]">
        {[0, 0.25, 0.5, 0.75, 1].map((t) => {
          const y = padT + ch * (1 - t);
          return (
            <g key={t}>
              <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
              <text x={padL - 6} y={y + 3} textAnchor="end" fontSize="10" fill="#64748b">
                {Math.round(maxVal * t).toLocaleString("pt-PT")}
              </text>
            </g>
          );
        })}
        <polyline fill="none" stroke="#64748b" strokeWidth="2.2" strokeDasharray="5 4" points={poly((p) => p.pv)} />
        <polyline fill="none" stroke="#0B2265" strokeWidth="2.8" points={poly((p) => p.ev)} />
        <polyline fill="none" stroke="#D97706" strokeWidth="2.4" points={poly((p) => p.ac)} />
        {safe.map((p, i) => (
          <g key={p.period + i}>
            <circle cx={toX(i)} cy={toY(p.ev)} r="3.5" fill="#0B2265" />
            <circle cx={toX(i)} cy={toY(p.ac)} r="3" fill="#D97706" />
            <text x={toX(i)} y={H - 10} textAnchor="middle" fontSize="10" fill="#475569">
              {p.period}
            </text>
          </g>
        ))}
      </svg>
      <div className="mt-1 flex flex-wrap gap-5 px-2 text-xs text-slate-600">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-slate-500" />
          {en ? "PV (Planned Value)" : "PV (Valor Planeado)"}
        </span>
        <span className="flex items-center gap-1.5 font-semibold text-[#0B2265]">
          <span className="inline-block h-1 w-4 bg-[#0B2265]" />
          {en ? "EV (Earned Value)" : "EV (Valor Agregado)"}
        </span>
        <span className="flex items-center gap-1.5 font-semibold text-amber-700">
          <span className="inline-block h-1 w-4 bg-amber-600" />
          {en ? "AC (Actual Cost)" : "AC (Custo Real)"}
        </span>
      </div>
    </div>
  );
}

export function InvestControlProjectTab({
  project,
  onProjectUpdated,
}: {
  project: Project;
  onProjectUpdated?: () => void;
}) {
  const { locale, formatMoney } = useI18n();
  const en = locale === "en";
  const [data, setData] = useState<InvestControlDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activating, setActivating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [subView, setSubView] = useState<SubView>("evm");

  // Modal Medição Física / Custo Real
  const [measOpen, setMeasOpen] = useState(false);
  const [measWbs, setMeasWbs] = useState("WBS.1");
  const [measCode, setMeasCode] = useState("");
  const [measGroup, setMeasGroup] = useState<"CAPEX" | "OPEX" | "REVENUE">("CAPEX");
  const [measPeriod, setMeasPeriod] = useState(() => new Date().toISOString().slice(0, 7));
  const [measPct, setMeasPct] = useState("50");
  const [measPv, setMeasPv] = useState("0");
  const [measComm, setMeasComm] = useState("0");
  const [measActual, setMeasActual] = useState("0");
  const [measRev, setMeasRev] = useState("0");
  const [measRef, setMeasRef] = useState("");
  const [savingMeas, setSavingMeas] = useState(false);

  // Modal Change Order + Simulador
  const [chgOpen, setChgOpen] = useState(false);
  const [chgType, setChgType] = useState<"capex_adjustment" | "opex_adjustment" | "schedule_extension" | "scope_change">("capex_adjustment");
  const [chgTitle, setChgTitle] = useState("");
  const [chgCode, setChgCode] = useState("");
  const [chgDeltaCapex, setChgDeltaCapex] = useState("0");
  const [chgDeltaOpex, setChgDeltaOpex] = useState("0");
  const [chgDeltaDays, setChgDeltaDays] = useState("0");
  const [chgJust, setChgJust] = useState("");
  const [chgSim, setChgSim] = useState<InvestControlChangeSimulation | null>(null);
  const [savingChg, setSavingChg] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await investControlApi.getDashboard(project.id, locale));
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Erro ao carregar InvestControl 360");
    } finally {
      setLoading(false);
    }
  }, [project.id, locale]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleActivate() {
    setActivating(true);
    try {
      await investControlApi.activate(
        project.id,
        { approval_source: "project_approval", seed_wbs_if_empty: true },
        locale,
      );
      toast.success(
        en
          ? "Study approved! Baseline frozen & InvestControl 360 Terminal activated."
          : "Estudo aprovado! Linha de base congelada e Terminal InvestControl 360 activado.",
      );
      await load();
      onProjectUpdated?.();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Erro ao activar InvestControl 360");
    } finally {
      setActivating(false);
    }
  }

  async function handleLogMeasurement(e: React.FormEvent) {
    e.preventDefault();
    setSavingMeas(true);
    try {
      await investControlApi.logMeasurement(project.id, {
        wbs_code: measWbs,
        cost_code: measCode || undefined,
        cost_group: measGroup,
        period_label: measPeriod,
        physical_pct: Number(measPct || 0),
        planned_value: Number(measPv || 0),
        committed_amount: Number(measComm || 0),
        actual_cost: measGroup === "REVENUE" ? 0 : Number(measActual || 0),
        revenue_actual: measGroup === "REVENUE" ? Number(measRev || measActual || 0) : 0,
        evidence_ref: measRef || undefined,
      });
      toast.success(en ? "Execution measurement logged" : "Medição física/financeira registada com sucesso");
      setMeasOpen(false);
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao registar medição");
    } finally {
      setSavingMeas(false);
    }
  }

  async function handleSimulateChange() {
    try {
      const sim = await investControlApi.simulateChangeRequest(project.id, {
        delta_capex: Number(chgDeltaCapex || 0),
        delta_opex_annual: Number(chgDeltaOpex || 0),
        delta_days: Number(chgDeltaDays || 0),
      });
      setChgSim(sim);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro na simulação");
    }
  }

  async function handleCreateChange(e: React.FormEvent) {
    e.preventDefault();
    setSavingChg(true);
    try {
      await investControlApi.createChangeRequest(project.id, {
        request_type: chgType,
        title: chgTitle,
        cost_code: chgCode || undefined,
        delta_capex: Number(chgDeltaCapex || 0),
        delta_opex_annual: Number(chgDeltaOpex || 0),
        delta_days: Number(chgDeltaDays || 0),
        justification: chgJust || undefined,
      });
      toast.success(en ? "Change Request submitted" : "Pedido de Alteração submetido com impacto simulado");
      setChgOpen(false);
      setChgTitle("");
      setChgSim(null);
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao submeter pedido");
    } finally {
      setSavingChg(false);
    }
  }

  async function handleDecideChange(id: string, status: "approved" | "rejected") {
    try {
      await investControlApi.decideChangeRequest(project.id, id, { status });
      toast.success(status === "approved" ? "Change Order aprovado e reflectido na baseline" : "Change Order rejeitado");
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao decidir Change Order");
    }
  }

  async function handleExportPdf() {
    setExporting(true);
    try {
      const { blob, filename } = await investControlApi.downloadReportPdf(project.id, locale);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar PDF");
    } finally {
      setExporting(false);
    }
  }

  const cur = data?.currency ?? project.currency ?? "AOA";
  const fmt = useCallback((v: number) => formatMoney(v, cur), [formatMoney, cur]);

  const wbsOptions = useMemo(() => {
    const list = (data?.wbs_packages ?? []).map((w) => ({
      value: w.wbs_code,
      label: `${w.wbs_code} — ${w.title}`,
    }));
    return list.length ? list : [{ value: "WBS.1", label: "WBS.1 — Implantação Geral" }];
  }, [data?.wbs_packages]);

  if (loading && !data) {
    return <PageLoader layout="embedded" message="A carregar Terminal InvestControl 360..." />;
  }

  if (!data?.activated || !data.baseline || !data.evm) {
    return (
      <Card variant="panel" className="border-emerald-200 bg-gradient-to-br from-slate-900 via-[#0B2265] to-slate-900 text-white">
        <div className="space-y-4 p-2">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-teal-300">
                TERMINAL VIABILIZA+ INVESTCONTROL 360 · PIPM / EXECUTE
              </p>
              <h2 className="mt-1 text-xl font-bold sm:text-2xl">
                {en
                  ? "Post-Approval Execution & Performance Management"
                  : "Controlo de Execução & Performance Pós-Aprovação"}
              </h2>
              <p className="mt-1.5 max-w-2xl text-sm text-slate-200">
                {en
                  ? "Freeze the approved study baseline (CAPEX WBS, OPEX, Revenue & Target IRR/DSCR), generate the 8-package UNIDO PIP schedule, and track live S-Curve EVM, change orders and covenants."
                  : "Ao aprovar o estudo de viabilidade, o sistema congela a Linha de Base imutável (CAPEX WBS CAP-*, OPEX, Receitas e TIR/VAL/DSCR alvo), activa o cronograma PIP e abre o cockpit EVM com Curva S, Change Orders e Covenants."}
              </p>
            </div>
            <Link
              href="/investcontrol"
              className="rounded-lg border border-white/25 bg-white/10 px-3 py-2 text-xs font-semibold text-white hover:bg-white/20"
            >
              {en ? "Open Terminal 360 Portfolio" : "Abrir Terminal InvestControl 360"}
            </Link>
          </div>

          <div className="grid gap-3 pt-2 sm:grid-cols-4">
            {[
              { t: "1. Baseline Freeze", d: "Snapshot SHA-256 CAP-*/OPE-*/PRD-*" },
              { t: "2. Motor EVM", d: "PV, EV, AC, CPI, SPI & Curva S" },
              { t: "3. Change Orders", d: "Simulação de impacto na TIR/VAL" },
              { t: "4. ERP & Covenants", d: "DSCR real e bloqueio de tranches" },
            ].map((b) => (
              <div key={b.t} className="rounded-xl border border-white/15 bg-white/5 p-3">
                <p className="text-xs font-bold text-amber-300">{b.t}</p>
                <p className="mt-0.5 text-xs text-slate-300">{b.d}</p>
              </div>
            ))}
          </div>

          <div className="pt-2">
            <Button
              onClick={() => void handleActivate()}
              loading={activating}
              className="bg-emerald-500 text-slate-950 hover:bg-emerald-400 font-bold"
            >
              <Rocket className="h-4 w-4" />
              {en
                ? "Approve Study & Activate InvestControl 360"
                : "Aprovar Estudo & Activar Terminal InvestControl 360"}
            </Button>
          </div>
        </div>
      </Card>
    );
  }

  const { baseline, evm } = data;
  const cpiHealthy = evm.cpi >= 0.95;
  const spiHealthy = evm.spi >= 0.9;

  return (
    <div className="space-y-5">
      {/* Cabeçalho & Integridade da Linha de Base */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#0B2265]/15 bg-gradient-to-r from-[#0B2265] via-[#102E7A] to-[#0f3d4c] p-4 text-white shadow-sm">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-emerald-200">
              Baseline v{baseline.version} Congelada
            </span>
            <span className="text-[11px] text-slate-300">
              SHA-256 · {baseline.baseline_hash.slice(0, 12)}…
            </span>
            {data.disbursement_blocked_by_covenants ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/90 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Lock className="h-3 w-3" /> Desembolso Bloqueado por Covenant
              </span>
            ) : null}
          </div>
          <h2 className="mt-1.5 text-lg font-bold">
            Terminal ViabilizA+ InvestControl 360 — {project.name}
          </h2>
          <p className="text-xs text-slate-200">
            Alvo Estudo: VAL {fmt(baseline.target_npv)} · TIR {baseline.target_irr_pct.toFixed(1)}% · DSCR {baseline.target_dscr.toFixed(2)}x
            {data.live_impact ? (
              <>
                {"  "}|{"  "}
                <span className="font-semibold text-amber-200">
                  Pós-Desvios: TIR {data.live_impact.simulated_irr_pct.toFixed(1)}% · DSCR {data.live_impact.live_dscr.toFixed(2)}x
                </span>
              </>
            ) : null}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" onClick={() => setMeasOpen(true)}>
            <Plus className="h-4 w-4" />
            {en ? "Log Measurement" : "Registar Medição"}
          </Button>
          <Button size="sm" variant="secondary" onClick={() => setChgOpen(true)}>
            <GitPullRequest className="h-4 w-4" />
            Change Order
          </Button>
          <Button
            size="sm"
            onClick={() => void handleExportPdf()}
            loading={exporting}
            className="bg-amber-400 text-slate-950 hover:bg-amber-300 font-semibold"
          >
            <FileDown className="h-4 w-4" />
            PDF 360
          </Button>
        </div>
      </div>

      {/* Cartões KPI EVM */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-xl border border-slate-200 bg-white p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">BAC (CAPEX Aprovado)</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-[#0B2265]">{fmt(evm.bac)}</p>
          <p className="text-[11px] text-slate-500">Comprometido: {fmt(evm.committed)}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">AC (Realizado)</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-amber-700">{fmt(evm.ac)}</p>
          <p className="text-[11px] text-slate-500">Queima CAPEX: {evm.capex_burn_pct.toFixed(1)}%</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">Avanço Físico (EV)</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-emerald-700">{evm.weighted_physical_pct.toFixed(1)}%</p>
          <p className="text-[11px] text-slate-500">EV: {fmt(evm.ev)}</p>
        </div>
        <div className={cn("rounded-xl border p-3.5", cpiHealthy ? "border-emerald-200 bg-emerald-50/40" : "border-rose-200 bg-rose-50/50")}>
          <p className="text-[11px] font-semibold uppercase text-slate-600">CPI (Custo)</p>
          <p className={cn("mt-1 text-lg font-bold tabular-nums", cpiHealthy ? "text-emerald-800" : "text-rose-800")}>
            {evm.cpi.toFixed(2)}x
          </p>
          <p className="text-[11px] text-slate-600">EAC: {fmt(evm.eac)}</p>
        </div>
        <div className={cn("rounded-xl border p-3.5", spiHealthy ? "border-emerald-200 bg-emerald-50/40" : "border-amber-200 bg-amber-50/50")}>
          <p className="text-[11px] font-semibold uppercase text-slate-600">SPI (Prazo)</p>
          <p className={cn("mt-1 text-lg font-bold tabular-nums", spiHealthy ? "text-emerald-800" : "text-amber-800")}>
            {evm.spi.toFixed(2)}x
          </p>
          <p className="text-[11px] text-slate-600">VAC: {fmt(evm.vac)}</p>
        </div>
      </div>

      {/* V-MICO Live Market Drift Risk Banner (CPI / EAC Warning) */}
      {data.vmico_market_alerts && data.vmico_market_alerts.alerts_count > 0 ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-3.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 font-bold text-amber-950">
              <AlertTriangle className="h-4 w-4 text-amber-700" />
              Observatório V-MICO: {data.vmico_market_alerts.alerts_count} variação(ões) de preço com impacto potencial no EAC/CPI
            </div>
            <div className="flex flex-wrap items-center gap-3 text-[11px] font-semibold text-amber-900">
              <span>Exposição EAC: +{fmt(data.vmico_market_alerts.estimated_eac_exposure_delta)}</span>
              <span>CPI Projectado: {data.vmico_market_alerts.projected_cpi_with_market_drift.toFixed(2)}x</span>
              <Link href="/connect" className="underline hover:text-[#0B2265]">
                Abrir V-MICO →
              </Link>
            </div>
          </div>
          <div className="mt-2 grid gap-2 md:grid-cols-2">
            {data.vmico_market_alerts.alerts.slice(0, 4).map((al) => (
              <div key={al.product_code} className="flex items-center justify-between rounded-lg bg-white/90 px-3 py-2 border border-amber-200">
                <div>
                  <p className="font-semibold text-slate-900">{al.product_name}</p>
                  <p className="text-[10px] text-slate-600">{al.recommendation}</p>
                </div>
                <Badge variant={al.severity === "HIGH" ? "danger" : al.severity === "MEDIUM" ? "warning" : "success"}>
                  {al.drift_pct >= 0 ? "+" : ""}{al.drift_pct}%
                </Badge>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* Sub-navegação */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(
          [
            { id: "evm", label: en ? "S-Curve & WBS" : "Curva S & Pacotes WBS", icon: TrendingUp },
            { id: "variance", label: en ? "CAPEX/OPEX Variance" : "Variância CAP-* / OPE-* / PRD-*", icon: ClipboardCheck },
            { id: "changes", label: `Change Orders (${data.change_requests?.length ?? 0})`, icon: GitPullRequest },
            { id: "covenants", label: en ? "Covenants & ERP" : "Covenants & Terminal ERP", icon: ShieldAlert },
          ] as const
        ).map((item) => {
          const Icon = item.icon;
          const active = subView === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setSubView(item.id)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition",
                active ? "bg-[#0B2265] text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200",
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      {subView === "evm" ? (
        <div className="grid gap-4 lg:grid-cols-12">
          <Card variant="panel" className="lg:col-span-7">
            <CardHeader
              eyebrow="EVM TELEMETRY"
              title={en ? "Cumulative S-Curve (PV vs EV vs AC)" : "Curva S Acumulada (PV vs EV vs AC)"}
            />
            <SCurveSvg points={data.s_curve ?? []} en={en} />
          </Card>
          <Card variant="panel" className="lg:col-span-5">
            <CardHeader
              eyebrow="UNIDO IPPA PIP"
              title={en ? "WBS Physical Progress" : "Avanço por Pacote WBS"}
            />
            <div className="space-y-3">
              {(data.wbs_packages ?? []).map((w) => (
                <div key={w.wbs_code} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-800">
                      {w.wbs_code} · {w.title}
                    </span>
                    <span className="font-bold tabular-nums text-[#0B2265]">{w.physical_pct.toFixed(0)}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-[#0B2265] transition-all"
                      style={{ width: `${Math.min(100, Math.max(0, w.physical_pct))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      ) : null}

      {subView === "variance" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="ANALYTICAL WBS LEDGER"
            title={en ? "Approved Baseline vs Committed vs Actual" : "Orçamento Aprovado vs Comprometido vs Realizado"}
          />
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-xs">
              <thead className="bg-slate-900 text-[11px] uppercase text-white">
                <tr>
                  <th className="px-3 py-2.5">Grupo</th>
                  <th className="px-3 py-2.5">Código</th>
                  <th className="px-3 py-2.5">Descrição</th>
                  <th className="px-3 py-2.5 text-right">Orçado Revisto</th>
                  <th className="px-3 py-2.5 text-right">Comprometido</th>
                  <th className="px-3 py-2.5 text-right">Realizado</th>
                  <th className="px-3 py-2.5 text-right">Desvio %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {(data.variance_items ?? []).map((r, i) => (
                  <tr key={`${r.code}-${i}`} className="bg-white even:bg-slate-50/70">
                    <td className="px-3 py-2 font-semibold text-slate-600">{r.cost_group}</td>
                    <td className="px-3 py-2 font-mono font-bold text-[#0B2265]">{r.code}</td>
                    <td className="px-3 py-2 text-slate-800">{r.description}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{fmt(r.revised_budget)}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{fmt(r.committed_amount)}</td>
                    <td className="px-3 py-2 text-right font-semibold tabular-nums">{fmt(r.actual_amount)}</td>
                    <td
                      className={cn(
                        "px-3 py-2 text-right font-bold tabular-nums",
                        r.variance_pct > 10 ? "text-rose-700" : r.variance_pct < 0 ? "text-emerald-700" : "text-slate-700",
                      )}
                    >
                      {r.variance_pct > 0 ? "+" : ""}
                      {r.variance_pct}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}

      {subView === "changes" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="SCOPE & CAPEX GOVERNANCE"
            title={en ? "Change Requests & Viability Re-simulation" : "Pedidos de Alteração (Change Orders) & Impacto"}
          />
          <div className="space-y-3">
            {(data.change_requests ?? []).length === 0 ? (
              <p className="text-sm text-slate-500">Nenhum pedido de alteração registado até ao momento.</p>
            ) : (
              (data.change_requests ?? []).map((cr) => (
                <div key={cr.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant={cr.status === "approved" ? "success" : cr.status === "rejected" ? "danger" : "warning"}>
                        {cr.status.toUpperCase()}
                      </Badge>
                      <span className="font-semibold text-slate-900">{cr.title}</span>
                      {cr.cost_code ? <span className="font-mono text-xs text-slate-500">{cr.cost_code}</span> : null}
                    </div>
                    <p className="mt-1 text-xs text-slate-600">
                      Δ CAPEX: {fmt(cr.delta_capex)} · Δ OPEX/ano: {fmt(cr.delta_opex_annual)} · Δ Prazo: {cr.delta_days} dias
                      {cr.simulated_irr_pct != null ? ` · TIR Simulada: ${cr.simulated_irr_pct.toFixed(1)}% · DSCR: ${cr.simulated_dscr?.toFixed(2) ?? "—"}x` : ""}
                    </p>
                  </div>
                  {cr.status === "pending" ? (
                    <div className="flex gap-2">
                      <Button size="sm" onClick={() => void handleDecideChange(cr.id, "approved")}>
                        Aprovar
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void handleDecideChange(cr.id, "rejected")}>
                        Rejeitar
                      </Button>
                    </div>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </Card>
      ) : null}

      {subView === "covenants" ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card variant="panel">
            <CardHeader eyebrow="COVENANTS ENGINE" title="Regras Contratuais & Desembolso" />
            <div className="space-y-2.5">
              {(data.covenants ?? []).map((cov) => (
                <div
                  key={cov.id}
                  className={cn(
                    "flex items-center justify-between rounded-xl border p-3 text-xs",
                    cov.status === "breached"
                      ? "border-rose-200 bg-rose-50/70"
                      : cov.status === "warning"
                        ? "border-amber-200 bg-amber-50/60"
                        : "border-emerald-200 bg-emerald-50/50",
                  )}
                >
                  <div className="flex items-start gap-2">
                    {cov.status === "breached" ? (
                      <AlertTriangle className="mt-0.5 h-4 w-4 text-rose-600" />
                    ) : (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 text-emerald-600" />
                    )}
                    <div>
                      <p className="font-bold text-slate-900">{cov.title}</p>
                      <p className="text-slate-600">
                        Actual: <b>{cov.evaluated_value ?? "—"}</b> · Limite: {cov.operator} {cov.threshold_value}
                        {cov.blocks_disbursement ? " · Bloqueia tranche" : ""}
                      </p>
                    </div>
                  </div>
                  <Badge variant={cov.status === "breached" ? "danger" : cov.status === "warning" ? "warning" : "success"}>
                    {cov.status.toUpperCase()}
                  </Badge>
                </div>
              ))}
            </div>
          </Card>

          <Card variant="panel">
            <CardHeader eyebrow="ERP LIVE SYNC" title="Integração ERP / Facturação (X-Terminal-Api-Key)" />
            <div className="space-y-2 text-xs text-slate-700">
              <p>
                Receita Real Sincronizada: <b className="text-[#0B2265]">{fmt(data.erp_actuals?.revenue_actual ?? 0)}</b>
              </p>
              <p>
                OPEX Real Sincronizado: <b className="text-[#0B2265]">{fmt(data.erp_actuals?.opex_actual ?? 0)}</b>
              </p>
              <p>
                EBITDA Real: <b className="text-emerald-700">{fmt(data.erp_actuals?.ebitda_actual ?? 0)}</b>
              </p>
              <div className="pt-2">
                <Link
                  href={`/projects/${project.id}?tab=financing`}
                  className="inline-flex items-center gap-1.5 font-semibold text-teal-700 hover:underline"
                >
                  <Activity className="h-3.5 w-3.5" /> Configurar chave API ERP na aba Financiamento &rarr;
                </Link>
              </div>
            </div>
          </Card>
        </div>
      ) : null}

      {/* Modal Auto de Medição */}
      <Modal
        open={measOpen}
        onClose={() => setMeasOpen(false)}
        title="Registar Medição Física / Custo Real (InvestControl 360)"
      >
        <form onSubmit={handleLogMeasurement} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Pacote WBS"
              value={measWbs}
              onChange={(e) => setMeasWbs(e.target.value)}
            >
              {wbsOptions.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </Select>
            <Select
              label="Grupo Analítico"
              value={measGroup}
              onChange={(e) => setMeasGroup(e.target.value as "CAPEX" | "OPEX" | "REVENUE")}
            >
              <option value="CAPEX">CAPEX (CAP-*)</option>
              <option value="OPEX">OPEX (OPE-*)</option>
              <option value="REVENUE">Receita (PRD-*)</option>
            </Select>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label="Código EAC (ex: CAP-1001)" value={measCode} onChange={(e) => setMeasCode(e.target.value)} />
            <Input label="Período (ex: 2026-12)" value={measPeriod} onChange={(e) => setMeasPeriod(e.target.value)} required />
            <Input label="% Avanço Físico (0-100)" type="number" min="0" max="100" value={measPct} onChange={(e) => setMeasPct(e.target.value)} />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label="PV (Planeado)" type="number" value={measPv} onChange={(e) => setMeasPv(e.target.value)} />
            <Input label="Comprometido (PO)" type="number" value={measComm} onChange={(e) => setMeasComm(e.target.value)} />
            {measGroup === "REVENUE" ? (
              <Input label="Receita Real" type="number" value={measRev} onChange={(e) => setMeasRev(e.target.value)} />
            ) : (
              <Input label="AC (Custo Real)" type="number" value={measActual} onChange={(e) => setMeasActual(e.target.value)} />
            )}
          </div>
          <Input label="Ref. Auto / Factura" value={measRef} onChange={(e) => setMeasRef(e.target.value)} placeholder="AUTO-2026-01 / FT-445" />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setMeasOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={savingMeas}>Guardar Medição</Button>
          </div>
        </form>
      </Modal>

      {/* Modal Change Order */}
      <Modal
        open={chgOpen}
        onClose={() => setChgOpen(false)}
        title="Novo Change Order + Simulação de Impacto na Viabilidade"
      >
        <form onSubmit={handleCreateChange} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Tipo de Alteração"
              value={chgType}
              onChange={(e) => setChgType(e.target.value as typeof chgType)}
            >
              <option value="capex_adjustment">Aditamento CAPEX</option>
              <option value="opex_adjustment">Ajuste OPEX Anual</option>
              <option value="schedule_extension">Extensão de Prazo</option>
              <option value="scope_change">Alteração de Âmbito</option>
            </Select>
            <Input label="Código WBS / Rubrica" value={chgCode} onChange={(e) => setChgCode(e.target.value)} placeholder="CAP-2001" />
          </div>
          <Input label="Título do Aditamento" value={chgTitle} onChange={(e) => setChgTitle(e.target.value)} required placeholder="Ex: Reforço fundações linha industrial" />
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label="Δ CAPEX" type="number" value={chgDeltaCapex} onChange={(e) => setChgDeltaCapex(e.target.value)} />
            <Input label="Δ OPEX / ano" type="number" value={chgDeltaOpex} onChange={(e) => setChgDeltaOpex(e.target.value)} />
            <Input label="Δ Prazo (dias)" type="number" value={chgDeltaDays} onChange={(e) => setChgDeltaDays(e.target.value)} />
          </div>
          <Input label="Justificação Técnica" value={chgJust} onChange={(e) => setChgJust(e.target.value)} />

          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="text-xs text-slate-700">
              {chgSim ? (
                <span>
                  VAL Simulado: <b>{fmt(chgSim.simulated_npv)}</b> · TIR: <b>{chgSim.simulated_irr_pct.toFixed(1)}%</b> ({chgSim.delta_irr_pp >= 0 ? "+" : ""}{chgSim.delta_irr_pp.toFixed(2)} pp) · DSCR: <b>{chgSim.simulated_dscr.toFixed(2)}x</b>
                </span>
              ) : (
                <span>Clique em &laquo;Simular Impacto&raquo; para calcular nova VAL/TIR/DSCR.</span>
              )}
            </div>
            <Button type="button" size="sm" variant="outline" onClick={() => void handleSimulateChange()}>
              Simular Impacto
            </Button>
          </div>

          <div className="flex justify-end gap-2 pt-1">
            <Button type="button" variant="outline" onClick={() => setChgOpen(false)}>Cancelar</Button>
            <Button type="submit" loading={savingChg}>Submeter Change Order</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
