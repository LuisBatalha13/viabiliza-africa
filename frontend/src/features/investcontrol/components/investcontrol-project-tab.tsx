"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Activity, AlertTriangle, CheckCircle2, ClipboardCheck, FileDown, GitPullRequest, Lock, Plus, ArrowUpRight, ShieldAlert, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ContinuousRevaluationPanel } from "@/features/investcontrol/components/continuous-revaluation-panel";
import { investControlApi } from "@/lib/api/investcontrol-api";
import type {
  InvestControlChangeSimulation,
  InvestControlDashboardResponse,
} from "@/lib/types/investcontrol";
import type { Project } from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";
import { safeFixed } from "@/lib/utils/number-format";

type SubView = "evm" | "variance" | "changes" | "covenants";

function SCurveSvg({
  points,
  locale,
  intlLocale,
}: {
  points: { period: string; pv: number; ev: number; ac: number }[];
  locale: string;
  intlLocale: string;
}) {
  const safe =
    points.length >= 2
      ? points
      : [
          { period: "T0", pv: 0, ev: 0, ac: 0 },
          ...(points.length ? points : [{ period: tri(locale, "Actual", "Current", "Actuel"), pv: 0, ev: 0, ac: 0 }]),
        ];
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
                {Math.round(maxVal * t).toLocaleString(intlLocale)}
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
          {tri(locale, "PV (Valor Planeado)", "PV (Planned Value)", "VP (Valeur Planifiée)")}
        </span>
        <span className="flex items-center gap-1.5 font-semibold text-[#0B2265]">
          <span className="inline-block h-1 w-4 bg-[#0B2265]" />
          {tri(locale, "EV (Valor Agregado)", "EV (Earned Value)", "VA (Valeur Acquise)")}
        </span>
        <span className="flex items-center gap-1.5 font-semibold text-amber-700">
          <span className="inline-block h-1 w-4 bg-amber-600" />
          {tri(locale, "AC (Custo Real)", "AC (Actual Cost)", "CR (Coût Réel)")}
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
  const { locale, intlLocale, formatMoney } = useI18n();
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
      toast.error(
        e instanceof ApiError
          ? e.message
          : tri(locale, "Erro ao carregar InvestControl 360", "Error loading InvestControl 360", "Erreur lors du chargement d'InvestControl 360"),
      );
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
        tri(
          locale,
          "Estudo aprovado! Linha de base congelada e Terminal InvestControl 360 activado.",
          "Study approved! Baseline frozen & InvestControl 360 Terminal activated.",
          "Étude approuvée ! Référentiel figé et Terminal InvestControl 360 activé.",
        ),
      );
      await load();
      onProjectUpdated?.();
    } catch (e) {
      toast.error(
        e instanceof ApiError
          ? e.message
          : tri(locale, "Erro ao activar InvestControl 360", "Error activating InvestControl 360", "Erreur lors de l'activation d'InvestControl 360"),
      );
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
      toast.success(
        tri(
          locale,
          "Medição física/financeira registada com sucesso",
          "Execution measurement logged",
          "Mesure physique/financière enregistrée avec succès",
        ),
      );
      setMeasOpen(false);
      await load();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao registar medição", "Error logging measurement", "Erreur lors de l'enregistrement de la mesure"),
      );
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
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro na simulação", "Simulation error", "Erreur de simulation"));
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
      toast.success(
        tri(
          locale,
          "Pedido de Alteração submetido com impacto simulado",
          "Change Request submitted",
          "Demande de modification soumise avec impact simulé",
        ),
      );
      setChgOpen(false);
      setChgTitle("");
      setChgSim(null);
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao submeter pedido", "Error submitting request", "Erreur lors de la soumission"));
    } finally {
      setSavingChg(false);
    }
  }

  async function handleDecideChange(id: string, status: "approved" | "rejected") {
    try {
      await investControlApi.decideChangeRequest(project.id, id, { status });
      toast.success(
        status === "approved"
          ? tri(
              locale,
              "Change Order aprovado e reflectido na baseline",
              "Change Order approved and applied to baseline",
              "Avenant approuvé et appliqué au référentiel",
            )
          : tri(locale, "Change Order rejeitado", "Change Order rejected", "Avenant rejeté"),
      );
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao decidir Change Order", "Error deciding Change Order", "Erreur lors de la décision sur l'avenant"));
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
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao gerar PDF", "Error generating PDF", "Erreur lors de la génération du PDF"));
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
    return list.length
      ? list
      : [{ value: "WBS.1", label: tri(locale, "WBS.1 — Implantação Geral", "WBS.1 — General Implementation", "WBS.1 — Implantation Générale") }];
  }, [data?.wbs_packages, locale]);

  if (loading && !data) {
    return (
      <PageLoader
        layout="embedded"
        message={tri(
          locale,
          "A carregar Terminal InvestControl 360...",
          "Loading InvestControl 360 Terminal...",
          "Chargement du Terminal InvestControl 360...",
        )}
      />
    );
  }

  if (!data?.activated || !data.baseline || !data.evm) {
    return (
      <Card variant="panel" className="border-emerald-200 bg-gradient-to-br from-slate-900 via-[#0B2265] to-slate-900 text-white">
        <div className="space-y-4 p-2">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#6EE7B7]">
                TERMINAL VIABILIZA+ INVESTCONTROL 360 · PIPM / EXECUTE
              </p>
              <h2 className="mt-1 text-xl font-bold sm:text-2xl">
                {tri(
                  locale,
                  "Controlo de Execução & Performance Pós-Aprovação",
                  "Post-Approval Execution & Performance Management",
                  "Pilotage d'Exécution & Performance Post-Approbation",
                )}
              </h2>
              <p className="mt-1.5 max-w-2xl text-sm text-slate-200">
                {tri(
                  locale,
                  "Ao aprovar o estudo de viabilidade, o sistema congela a Linha de Base imutável (CAPEX WBS CAP-*, OPEX, Receitas e TIR/VAL/DSCR alvo), activa o cronograma PIP e abre o cockpit EVM com Curva S, Change Orders e Covenants.",
                  "Freeze the approved study baseline (CAPEX WBS, OPEX, Revenue & Target IRR/DSCR), generate the 8-package UNIDO PIP schedule, and track live S-Curve EVM, change orders and covenants.",
                  "À l'approbation de l'étude, le système fige le référentiel immuable (CAPEX WBS CAP-*, OPEX, Revenus et TRI/VAN/DSCR cibles), active le planning PIP et ouvre le cockpit EVM avec Courbe en S, avenants et covenants.",
                )}
              </p>
            </div>
            <Link
              href="/investcontrol"
              className="rounded-lg border border-white/25 bg-white/10 px-3 py-2 text-xs font-semibold text-white hover:bg-white/20"
            >
              {tri(locale, "Abrir Terminal InvestControl 360", "Open Terminal 360 Portfolio", "Ouvrir le Portefeuille Terminal 360")}
            </Link>
          </div>

          <div className="grid gap-3 pt-2 sm:grid-cols-4">
            {[
              {
                t: tri(locale, "1. Congelamento da Baseline", "1. Baseline Freeze", "1. Gel du Référentiel"),
                d: tri(locale, "Snapshot SHA-256 CAP-*/OPE-*/PRD-*", "SHA-256 Snapshot CAP-*/OPE-*/PRD-*", "Instantané SHA-256 CAP-*/OPE-*/PRD-*"),
              },
              {
                t: tri(locale, "2. Motor EVM", "2. EVM Engine", "2. Moteur EVM"),
                d: tri(locale, "PV, EV, AC, CPI, SPI & Curva S", "PV, EV, AC, CPI, SPI & S-Curve", "VP, VA, CR, CPI, SPI & Courbe en S"),
              },
              {
                t: tri(locale, "3. Change Orders", "3. Change Orders", "3. Avenants"),
                d: tri(locale, "Simulação de impacto na TIR/VAL", "IRR/NPV impact simulation", "Simulation d'impact sur TRI/VAN"),
              },
              {
                t: tri(locale, "4. ERP & Covenants", "4. ERP & Covenants", "4. ERP & Covenants"),
                d: tri(locale, "DSCR real e bloqueio de tranches", "Live DSCR and tranche locks", "DSCR réel et blocage des tranches"),
              },
            ].map((b) => (
              <div key={b.t} className="rounded-xl border border-white/15 bg-white/5 p-3">
                <p className="text-xs font-bold text-amber-300">{b.t}</p>
                <p className="mt-0.5 text-xs text-slate-300">{b.d}</p>
              </div>
            ))}
          </div>

          {data?.can_edit !== false ? (
            <div className="pt-2">
              <Button
                onClick={() => void handleActivate()}
                loading={activating}
                className="bg-emerald-700 text-slate-950 hover:bg-emerald-600 font-bold"
              >
                <ArrowUpRight className="h-4 w-4" />
                {tri(
                  locale,
                  "Aprovar Estudo & Activar Terminal InvestControl 360",
                  "Approve Study & Activate InvestControl 360",
                  "Approuver l'Étude & Activer InvestControl 360",
                )}
              </Button>
            </div>
          ) : null}
        </div>
      </Card>
    );
  }

  const { baseline, evm } = data;
  const cpiHealthy = evm.cpi == null ? true : evm.cpi >= 0.95;
  const spiHealthy = evm.spi == null ? true : evm.spi >= 0.9;

  return (
    <div className="space-y-5">
      {/* Cabeçalho & Integridade da Linha de Base */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#0B2265]/15 bg-[#111715]/95 backdrop-blur-2xl p-4 text-white shadow-sm">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-emerald-600/20 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-emerald-200">
              {tri(locale, `Baseline v${baseline.version} Congelada`, `Baseline v${baseline.version} Frozen`, `Référentiel v${baseline.version} Figé`)}
            </span>
            <span className="text-[11px] text-slate-300">
              SHA-256 · {(baseline.baseline_hash ?? "").slice(0, 12) || "—"}…
            </span>
            {data.disbursement_blocked_by_covenants ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/90 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Lock className="h-3 w-3" /> {tri(locale, "Desembolso Bloqueado por Covenant", "Disbursement Blocked by Covenant", "Décaissement Bloqué par Covenant")}
              </span>
            ) : null}
          </div>
          <h2 className="mt-1.5 text-lg font-bold">
            Terminal ViabilizA+ InvestControl 360 — {project.name}
          </h2>
          <p className="text-xs text-slate-200">
            {tri(locale, "Alvo Estudo", "Study Target", "Cible Étude")}: {tri(locale, "VAL", "NPV", "VAN")} {fmt(baseline.target_npv)} · {tri(locale, "TIR", "IRR", "TRI")} {safeFixed(baseline.target_irr_pct, 1)}% · DSCR {safeFixed(baseline.target_dscr, 2)}x
            {data.live_impact ? (
              <>
                {"  "}|{"  "}
                <span className="font-semibold text-amber-200">
                  {tri(locale, "Pós-Desvios", "Post-Variance", "Post-Écarts")}: {tri(locale, "TIR", "IRR", "TRI")} {safeFixed(data.live_impact.simulated_irr_pct, 1)}% · DSCR {safeFixed(data.live_impact.live_dscr, 2)}x
                </span>
              </>
            ) : null}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {data?.can_edit !== false ? (
            <>
              <Button size="sm" variant="secondary" onClick={() => setMeasOpen(true)}>
                <Plus className="h-4 w-4" />
                {tri(locale, "Registar Medição", "Log Measurement", "Saisir une Mesure")}
              </Button>
              <Button size="sm" variant="secondary" onClick={() => setChgOpen(true)}>
                <GitPullRequest className="h-4 w-4" />
                {tri(locale, "Change Order", "Change Order", "Avenant")}
              </Button>
            </>
          ) : null}
          <Button
            size="sm"
            onClick={() => void handleExportPdf()}
            loading={exporting}
            className="bg-amber-600 text-slate-950 hover:bg-amber-700 font-semibold"
          >
            <FileDown className="h-4 w-4" />
            PDF 360
          </Button>
        </div>
      </div>

      {/* Cartões KPI EVM */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "BAC (CAPEX Aprovado)", "BAC (Approved CAPEX)", "BAC (CAPEX Approuvé)")}</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-[#0B2265]">{fmt(evm.bac)}</p>
          <p className="text-[11px] text-slate-500">{tri(locale, "Comprometido", "Committed", "Engagé")}: {fmt(evm.committed)}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "AC (Realizado)", "AC (Actual Cost)", "AC (Coût Réel)")}</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-amber-700">{fmt(evm.ac)}</p>
          <p className="text-[11px] text-slate-500">{tri(locale, "Queima CAPEX", "CAPEX Burn", "Consommation CAPEX")}: {safeFixed(evm.capex_burn_pct, 1)}%</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
          <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Avanço Físico (EV)", "Physical Progress (EV)", "Avancement Physique (VA)")}</p>
          <p className="mt-1 text-lg font-bold tabular-nums text-emerald-700">{safeFixed(evm.weighted_physical_pct, 1)}%</p>
          <p className="text-[11px] text-slate-500">EV: {fmt(evm.ev)}</p>
        </div>
        <div className={cn("rounded-xl border p-3.5", cpiHealthy ? "border-emerald-200 bg-emerald-50/40" : "border-rose-200 bg-rose-50/50")}>
          <p className="text-[11px] font-semibold uppercase text-slate-600">{tri(locale, "CPI (Custo)", "CPI (Cost)", "CPI (Coût)")}</p>
          <p className={cn("mt-1 text-lg font-bold tabular-nums", cpiHealthy ? "text-emerald-800" : "text-rose-800")}>
            {evm.cpi != null ? `${evm.cpi.toFixed(2)}x` : "N/A"}
          </p>
          <p className="text-[11px] text-slate-600">EAC: {evm.eac != null ? fmt(evm.eac) : "N/A"}</p>
        </div>
        <div className={cn("rounded-xl border p-3.5", spiHealthy ? "border-emerald-200 bg-emerald-50/40" : "border-amber-200 bg-amber-50/50")}>
          <p className="text-[11px] font-semibold uppercase text-slate-600">{tri(locale, "SPI (Prazo)", "SPI (Schedule)", "SPI (Délai)")}</p>
          <p className={cn("mt-1 text-lg font-bold tabular-nums", spiHealthy ? "text-emerald-800" : "text-amber-800")}>
            {evm.spi != null ? `${evm.spi.toFixed(2)}x` : "N/A"}
          </p>
          <p className="text-[11px] text-slate-600">VAC: {evm.vac != null ? fmt(evm.vac) : "N/A"}</p>
        </div>
      </div>

      {/* V-MICO Live Market Drift Risk Banner (CPI / EAC Warning) */}
      {data.vmico_market_alerts && data.vmico_market_alerts.alerts_count > 0 ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-3.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 font-bold text-amber-950">
              <AlertTriangle className="h-4 w-4 text-amber-700" />
              {tri(
                locale,
                `Observatório V-MICO: ${data.vmico_market_alerts.alerts_count} variação(ões) de preço com impacto potencial no EAC/CPI`,
                `V-MICO Observatory: ${data.vmico_market_alerts.alerts_count} price drift alert(s) impacting EAC/CPI`,
                `Observatoire V-MICO : ${data.vmico_market_alerts.alerts_count} variation(s) de prix impactant EAC/CPI`,
              )}
            </div>
            <div className="flex flex-wrap items-center gap-3 text-[11px] font-semibold text-amber-900">
              <span>{tri(locale, "Exposição EAC", "EAC Exposure", "Exposition EAC")}: +{fmt(data.vmico_market_alerts.estimated_eac_exposure_delta)}</span>
              <span>{tri(locale, "CPI Projectado", "Projected CPI", "CPI Projeté")}: {data.vmico_market_alerts.projected_cpi_with_market_drift != null ? `${data.vmico_market_alerts.projected_cpi_with_market_drift.toFixed(2)}x` : "N/A"}</span>
              <Link href="/connect" className="underline hover:text-[#0B2265]">
                {tri(locale, "Abrir V-MICO →", "Open V-MICO →", "Ouvrir V-MICO →")}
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
            { id: "evm", label: tri(locale, "Curva S & Pacotes WBS", "S-Curve & WBS", "Courbe en S & Lots WBS"), icon: TrendingUp },
            { id: "variance", label: tri(locale, "Variância CAP-* / OPE-* / PRD-*", "CAPEX/OPEX Variance", "Écarts CAP-* / OPE-* / PRD-*"), icon: ClipboardCheck },
            { id: "changes", label: `${tri(locale, "Change Orders", "Change Orders", "Avenants")} (${data.change_requests?.length ?? 0})`, icon: GitPullRequest },
            { id: "covenants", label: tri(locale, "Covenants & Terminal ERP", "Covenants & ERP", "Covenants & Terminal ERP"), icon: ShieldAlert },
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
              title={tri(locale, "Curva S Acumulada (PV vs EV vs AC)", "Cumulative S-Curve (PV vs EV vs AC)", "Courbe en S Cumulée (VP vs VA vs CR)")}
            />
            <SCurveSvg points={data.s_curve ?? []} locale={locale} intlLocale={intlLocale} />
          </Card>
          <Card variant="panel" className="lg:col-span-5">
            <CardHeader
              eyebrow="UNIDO IPPA PIP"
              title={tri(locale, "Avanço por Pacote WBS", "WBS Physical Progress", "Avancement par Lot WBS")}
            />
            <div className="space-y-3">
              {(data.wbs_packages ?? []).map((w) => (
                <div key={w.wbs_code} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-800">
                      {w.wbs_code} · {w.title}
                    </span>
                    <span className="font-bold tabular-nums text-[#0B2265]">{safeFixed(w.physical_pct, 0)}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-[#0B2265] transition-[width] duration-200 ease-out"
                      style={{ width: `${Math.min(100, Math.max(0, Number(w.physical_pct) || 0))}%` }}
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
            title={tri(locale, "Orçamento Aprovado vs Comprometido vs Realizado", "Approved Baseline vs Committed vs Actual", "Budget Approuvé vs Engagé vs Réalisé")}
          />
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-xs">
              <thead className="bg-slate-900 text-[11px] uppercase text-white">
                <tr>
                  <th className="px-3 py-2.5">{tri(locale, "Grupo", "Group", "Groupe")}</th>
                  <th className="px-3 py-2.5">{tri(locale, "Código", "Code", "Code")}</th>
                  <th className="px-3 py-2.5">{tri(locale, "Descrição", "Description", "Description")}</th>
                  <th className="px-3 py-2.5 text-right">{tri(locale, "Orçado Revisto", "Revised Budget", "Budget Révisé")}</th>
                  <th className="px-3 py-2.5 text-right">{tri(locale, "Comprometido", "Committed", "Engagé")}</th>
                  <th className="px-3 py-2.5 text-right">{tri(locale, "Realizado", "Actual", "Réalisé")}</th>
                  <th className="px-3 py-2.5 text-right">{tri(locale, "Desvio %", "Variance %", "Écart %")}</th>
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
            title={tri(locale, "Pedidos de Alteração (Change Orders) & Impacto", "Change Requests & Viability Re-simulation", "Demandes de Modification (Avenants) & Impact")}
          />
          <div className="space-y-3">
            {(data.change_requests ?? []).length === 0 ? (
              <p className="text-sm text-slate-500">
                {tri(locale, "Nenhum pedido de alteração registado até ao momento.", "No change requests logged yet.", "Aucune demande de modification enregistrée pour le moment.")}
              </p>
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
                      Δ CAPEX: {fmt(cr.delta_capex)} · Δ {tri(locale, "OPEX/ano", "OPEX/yr", "OPEX/an")}: {fmt(cr.delta_opex_annual)} · Δ {tri(locale, "Prazo", "Schedule", "Délai")}: {cr.delta_days} {tri(locale, "dias", "days", "jours")}
                      {cr.simulated_irr_pct != null ? ` · ${tri(locale, "TIR Simulada", "Simulated IRR", "TRI Simulé")}: ${cr.simulated_irr_pct.toFixed(1)}% · DSCR: ${cr.simulated_dscr?.toFixed(2) ?? "—"}x` : ""}
                    </p>
                  </div>
                  {cr.status === "pending" && data?.can_edit !== false ? (
                    <div className="flex gap-2">
                      <Button size="sm" onClick={() => void handleDecideChange(cr.id, "approved")}>
                        {tri(locale, "Aprovar", "Approve", "Approuver")}
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void handleDecideChange(cr.id, "rejected")}>
                        {tri(locale, "Rejeitar", "Reject", "Rejeter")}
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
            <CardHeader
              eyebrow="COVENANTS ENGINE"
              title={tri(locale, "Regras Contratuais & Desembolso", "Contractual Covenants & Disbursement", "Clauses Contractuelles & Décaissement")}
            />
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
                        {tri(locale, "Actual", "Actual", "Actuel")}: <b>{cov.evaluated_value ?? "—"}</b> · {tri(locale, "Limite", "Threshold", "Seuil")}: {cov.operator} {cov.threshold_value}
                        {cov.blocks_disbursement ? ` · ${tri(locale, "Bloqueia tranche", "Blocks tranche", "Bloque la tranche")}` : ""}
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
            <CardHeader
              eyebrow="ERP LIVE SYNC"
              title={tri(locale, "Integração ERP / Facturação (X-Terminal-Api-Key)", "ERP / Billing Integration (X-Terminal-Api-Key)", "Intégration ERP / Facturation (X-Terminal-Api-Key)")}
            />
            <div className="space-y-2 text-xs text-slate-700">
              <p>
                {tri(locale, "Receita Real Sincronizada", "Synced Actual Revenue", "Revenu Réel Synchronisé")}: <b className="text-[#0B2265]">{fmt(data.erp_actuals?.revenue_actual ?? 0)}</b>
              </p>
              <p>
                {tri(locale, "OPEX Real Sincronizado", "Synced Actual OPEX", "OPEX Réel Synchronisé")}: <b className="text-[#0B2265]">{fmt(data.erp_actuals?.opex_actual ?? 0)}</b>
              </p>
              <p>
                {tri(locale, "EBITDA Real", "Actual EBITDA", "EBITDA Réel")}: <b className="text-emerald-700">{fmt(data.erp_actuals?.ebitda_actual ?? 0)}</b>
              </p>
              <div className="pt-2">
                <Link
                  href={`/projects/${project.id}?tab=financing`}
                  className="inline-flex items-center gap-1.5 font-semibold text-teal-700 hover:underline"
                >
                  <Activity className="h-3.5 w-3.5" /> {tri(locale, "Configurar chave API ERP na aba Financiamento", "Configure ERP API key in Financing tab", "Configurer la clé API ERP dans l'onglet Financement")} &rarr;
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
        title={tri(locale, "Registar Medição Física / Custo Real (InvestControl 360)", "Log Physical Progress / Actual Cost (InvestControl 360)", "Saisir l'Avancement Physique / Coût Réel (InvestControl 360)")}
      >
        <form onSubmit={handleLogMeasurement} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label={tri(locale, "Pacote WBS", "WBS Package", "Lot WBS")}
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
              label={tri(locale, "Grupo Analítico", "Analytical Group", "Groupe Analytique")}
              value={measGroup}
              onChange={(e) => setMeasGroup(e.target.value as "CAPEX" | "OPEX" | "REVENUE")}
            >
              <option value="CAPEX">CAPEX (CAP-*)</option>
              <option value="OPEX">OPEX (OPE-*)</option>
              <option value="REVENUE">{tri(locale, "Receita (PRD-*)", "Revenue (PRD-*)", "Revenus (PRD-*)")}</option>
            </Select>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label={tri(locale, "Código EAC (ex: CAP-1001)", "EAC Code (e.g. CAP-1001)", "Code EAC (ex: CAP-1001)")} value={measCode} onChange={(e) => setMeasCode(e.target.value)} />
            <Input label={tri(locale, "Período (ex: 2026-12)", "Period (e.g. 2026-12)", "Période (ex: 2026-12)")} value={measPeriod} onChange={(e) => setMeasPeriod(e.target.value)} required />
            <Input label={tri(locale, "% Avanço Físico (0-100)", "% Physical Progress (0-100)", "% Avancement Physique (0-100)")} type="number" min="0" max="100" value={measPct} onChange={(e) => setMeasPct(e.target.value)} />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label={tri(locale, "PV (Planeado)", "PV (Planned)", "VP (Planifié)")} type="number" value={measPv} onChange={(e) => setMeasPv(e.target.value)} />
            <Input label={tri(locale, "Comprometido (PO)", "Committed (PO)", "Engagé (BC)")} type="number" value={measComm} onChange={(e) => setMeasComm(e.target.value)} />
            {measGroup === "REVENUE" ? (
              <Input label={tri(locale, "Receita Real", "Actual Revenue", "Revenu Réel")} type="number" value={measRev} onChange={(e) => setMeasRev(e.target.value)} />
            ) : (
              <Input label={tri(locale, "AC (Custo Real)", "AC (Actual Cost)", "CR (Coût Réel)")} type="number" value={measActual} onChange={(e) => setMeasActual(e.target.value)} />
            )}
          </div>
          <Input label={tri(locale, "Ref. Auto / Factura", "Certificate / Invoice Ref.", "Réf. Attachement / Facture")} value={measRef} onChange={(e) => setMeasRef(e.target.value)} placeholder="AUTO-2026-01 / FT-445" />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setMeasOpen(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button type="submit" loading={savingMeas}>{tri(locale, "Guardar Medição", "Save Measurement", "Enregistrer la Mesure")}</Button>
          </div>
        </form>
      </Modal>

      {/* Modal Change Order */}
      <Modal
        open={chgOpen}
        onClose={() => setChgOpen(false)}
        title={tri(locale, "Novo Change Order + Simulação de Impacto na Viabilidade", "New Change Order + Viability Impact Simulation", "Nouvel Avenant + Simulation d'Impact sur la Viabilité")}
      >
        <form onSubmit={handleCreateChange} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label={tri(locale, "Tipo de Alteração", "Change Type", "Type de Modification")}
              value={chgType}
              onChange={(e) => setChgType(e.target.value as typeof chgType)}
            >
              <option value="capex_adjustment">{tri(locale, "Aditamento CAPEX", "CAPEX Adjustment", "Ajustement CAPEX")}</option>
              <option value="opex_adjustment">{tri(locale, "Ajuste OPEX Anual", "Annual OPEX Adjustment", "Ajustement OPEX Annuel")}</option>
              <option value="schedule_extension">{tri(locale, "Extensão de Prazo", "Schedule Extension", "Prolongation de Délai")}</option>
              <option value="scope_change">{tri(locale, "Alteração de Âmbito", "Scope Change", "Modification de Périmètre")}</option>
            </Select>
            <Input label={tri(locale, "Código WBS / Rubrica", "WBS / Line Code", "Code WBS / Rubrique")} value={chgCode} onChange={(e) => setChgCode(e.target.value)} placeholder="CAP-2001" />
          </div>
          <Input
            label={tri(locale, "Título do Aditamento", "Change Order Title", "Titre de l'Avenant")}
            value={chgTitle}
            onChange={(e) => setChgTitle(e.target.value)}
            required
            placeholder={tri(locale, "Ex: Reforço fundações linha industrial", "E.g. Industrial line foundation reinforcement", "Ex : Renforcement des fondations de la ligne industrielle")}
          />
          <div className="grid gap-3 sm:grid-cols-3">
            <Input label="Δ CAPEX" type="number" value={chgDeltaCapex} onChange={(e) => setChgDeltaCapex(e.target.value)} />
            <Input label={tri(locale, "Δ OPEX / ano", "Δ OPEX / year", "Δ OPEX / an")} type="number" value={chgDeltaOpex} onChange={(e) => setChgDeltaOpex(e.target.value)} />
            <Input label={tri(locale, "Δ Prazo (dias)", "Δ Schedule (days)", "Δ Délai (jours)")} type="number" value={chgDeltaDays} onChange={(e) => setChgDeltaDays(e.target.value)} />
          </div>
          <Input label={tri(locale, "Justificação Técnica", "Technical Justification", "Justification Technique")} value={chgJust} onChange={(e) => setChgJust(e.target.value)} />

          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="text-xs text-slate-700">
              {chgSim ? (
                <span>
                  {tri(locale, "VAL Simulado", "Simulated NPV", "VAN Simulée")}: <b>{fmt(chgSim.simulated_npv)}</b> · {tri(locale, "TIR", "IRR", "TRI")}: <b>{safeFixed(chgSim.simulated_irr_pct, 1)}%</b> ({Number(chgSim.delta_irr_pp ?? 0) >= 0 ? "+" : ""}{safeFixed(chgSim.delta_irr_pp, 2)} pp) · DSCR: <b>{safeFixed(chgSim.simulated_dscr, 2)}x</b>
                </span>
              ) : (
                <span>
                  {tri(
                    locale,
                    "Clique em «Simular Impacto» para calcular nova VAL/TIR/DSCR.",
                    "Click «Simulate Impact» to recalculate NPV/IRR/DSCR.",
                    "Cliquez sur «Simuler l'Impact» pour recalculer VAN/TRI/DSCR.",
                  )}
                </span>
              )}
            </div>
            <Button type="button" size="sm" variant="outline" onClick={() => void handleSimulateChange()}>
              {tri(locale, "Simular Impacto", "Simulate Impact", "Simuler l'Impact")}
            </Button>
          </div>

          <div className="flex justify-end gap-2 pt-1">
            <Button type="button" variant="outline" onClick={() => setChgOpen(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button type="submit" loading={savingChg}>{tri(locale, "Submeter Change Order", "Submit Change Order", "Soumettre l'Avenant")}</Button>
          </div>
        </form>
      </Modal>

      {/* Sprint C3: Reavaliação Financeira Contínua & Forecast Accuracy (Previsto vs. Realizado) */}
      <ContinuousRevaluationPanel
        projectId={project.id}
        currency={project.currency}
        defaultEacCapex={data?.evm?.eac ?? null}
        defaultCompletionPct={data?.evm?.weighted_physical_pct ?? null}
      />
    </div>
  );
}
