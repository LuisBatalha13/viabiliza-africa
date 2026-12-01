"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Building2,
  CheckCircle2,
  Compass,
  Factory,
  Leaf,
  ListChecks,
  Save,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiError } from "@/lib/api/http-client";
import { projectsApi } from "@/lib/api/projects-api";
import type {
  BankableDossierData,
  BankableDossierResponse,
  Project,
} from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";
import { formatNumber } from "@/lib/utils/format";

type DossierSection =
  | "chapters"
  | "commercial"
  | "technical"
  | "operational"
  | "financial"
  | "governance"
  | "esg"
  | "sector_kpis";

function numVal(v: string): number {
  const parsed = Number(v);
  return Number.isFinite(parsed) ? parsed : 0;
}

function BoolSwitch({
  label,
  checked,
  disabled,
  onChange,
}: {
  label: string;
  checked: boolean;
  disabled: boolean;
  onChange: (next: boolean) => void;
}) {
  return (
    <label className="flex items-center justify-between gap-3 rounded-lg border border-zinc-200 bg-zinc-50/70 px-3 py-2 text-xs font-medium text-zinc-700">
      <span>{label}</span>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.target.checked)}
        className="h-4 w-4 accent-teal-700"
      />
    </label>
  );
}

export function BankableDossierTab({ project }: { project: Project }) {
  const { user } = useAuth();
  const { locale, intlLocale } = useI18n();
  const isEn = locale === "en";
  const canEdit = user?.role === "admin" || project.is_owner;

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [data, setData] = useState<BankableDossierResponse | null>(null);
  const [draft, setDraft] = useState<BankableDossierData | null>(null);
  const [section, setSection] = useState<DossierSection>("commercial");

  const loadDossier = useCallback(async () => {
    setLoading(true);
    try {
      const res = await projectsApi.getBankableDossier(project.id);
      setData(res);
      setDraft(res.dossier);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : isEn
            ? "Could not load bankable dossier"
            : "Erro ao carregar dossiê bancável A–F",
      );
    } finally {
      setLoading(false);
    }
  }, [project.id, isEn]);

  useEffect(() => {
    void loadDossier();
  }, [loadDossier]);

  async function handleSave() {
    if (!draft || !canEdit) return;
    setSaving(true);
    try {
      const res = await projectsApi.updateBankableDossier(project.id, draft);
      setData(res);
      setDraft(res.dossier);
      toast.success(
        isEn
          ? "Bankable dossier saved and formulas recalculated"
          : "Dossiê bancável A–F guardado e KPIs recalculados",
      );
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : isEn
            ? "Failed to save dossier"
            : "Erro ao guardar dossiê bancável",
      );
    } finally {
      setSaving(false);
    }
  }

  const sectionButtons = useMemo(
    () => [
      { id: "commercial" as const, label: isEn ? "A. Commercial" : "A. Comercial", icon: TrendingUp },
      { id: "technical" as const, label: isEn ? "B. Technical" : "B. Técnica", icon: Compass },
      { id: "operational" as const, label: isEn ? "C. Operational" : "C. Operacional", icon: Factory },
      { id: "financial" as const, label: isEn ? "D. Financial (CAPEX)" : "D. Financeira", icon: Building2 },
      { id: "governance" as const, label: isEn ? "E. Governance" : "E. Governação", icon: ShieldCheck },
      { id: "esg" as const, label: "F. ESG", icon: Leaf },
      { id: "sector_kpis" as const, label: isEn ? "Sector KPIs" : "KPIs Sectoriais", icon: CheckCircle2 },
      { id: "chapters" as const, label: isEn ? "13 Chapters" : "13 Capítulos", icon: ListChecks },
    ],
    [isEn],
  );

  if (loading || !data || !draft) {
    return <PageLoader layout="embedded" message={isEn ? "Loading bankable dossier..." : "A carregar Dossiê Bancável A–F..."} />;
  }

  const diag = data.diagnostics;
  const capexSum = Object.values(draft.financial_structure.capex_breakdown).reduce(
    (acc, v) => acc + (Number(v) || 0),
    0,
  );
  const effectiveCapex = Object.values(diag.financial.capex_breakdown).reduce(
    (acc, v) => acc + (Number(v) || 0),
    0,
  );

  return (
    <div className="space-y-4">
      <div className="va-project-hero overflow-hidden rounded-2xl border border-teal-900/10 px-5 py-5 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-teal-700">
              {isEn
                ? "Professional Bankable Project Manual (IFC · AfDB · BADEA · BDA)"
                : "Manual Profissional de Projectos Bancáveis (IFC · AfDB · BADEA · BDA)"}
            </p>
            <h2 className="mt-1 text-xl font-bold tracking-tight text-zinc-900 sm:text-2xl">
              {isEn
                ? "Diagnostic Dossier A–F & 13-Chapter Readiness"
                : "Diagnóstico Bancável A–F & Prontidão em 13 Capítulos"}
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-zinc-600">
              {isEn
                ? "Standardized institutional due diligence data fed directly into PDF, Word (.docx) and Excel exports."
                : "Registo institucional padronizado (Comercial, Técnica, Operacional, Financeira, Governação e ESG) sincronizado com PDF, Word e Excel."}
            </p>
          </div>
          {canEdit ? (
            <Button onClick={() => void handleSave()} loading={saving} className="shrink-0">
              <Save className="h-4 w-4" />
              {isEn ? "Save Dossier" : "Guardar Dossiê A–F"}
            </Button>
          ) : (
            <Badge variant="default">
              {isEn ? "Read-only access" : "Modo de consulta"}
            </Badge>
          )}
        </div>

        <div className="mt-4 grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">CAGR Mercado</p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.commercial.cagr_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {isEn ? "Capacity Used" : "Taxa Utilização"}
            </p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.technical.utilization_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {isEn ? "Productivity" : "Produtividade"}
            </p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.operational.productivity_per_worker, "", intlLocale)}{" "}
              <span className="text-[11px] font-normal text-zinc-500">un/trab</span>
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">DSCR Meta</p>
            <div className="mt-0.5 flex items-center gap-1.5">
              <span className="text-base font-bold text-zinc-900">&gt; 1,25x</span>
              <Badge variant={diag.financial.dscr_bankable_compliant ? "success" : "warning"}>
                {diag.financial.dscr_bankable_compliant ? "OK" : "Atenção"}
              </Badge>
            </div>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">Governação</p>
            <p className="mt-0.5 text-base font-bold text-teal-700 tabular-nums">
              {formatNumber(diag.governance.governance_score_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">Score ESG</p>
            <p className="mt-0.5 text-base font-bold text-emerald-700 tabular-nums">
              {formatNumber(diag.esg.esg_score_pct, "%", intlLocale)}
            </p>
          </div>
        </div>

        {diag.bankability_index ? (
          <div className="mt-4 rounded-xl border border-teal-200/80 bg-white/95 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wide text-zinc-700">
                  {isEn ? "Bankability Readiness Index" : "Índice Global de Prontidão Bancável"}
                </span>
                <Badge
                  variant={
                    diag.bankability_index.overall_score_pct >= 80
                      ? "success"
                      : diag.bankability_index.overall_score_pct >= 60
                        ? "info"
                        : "warning"
                  }
                >
                  {isEn ? diag.bankability_index.tier_en : diag.bankability_index.tier_pt}
                </Badge>
              </div>
              <span className="text-base font-extrabold text-teal-800 tabular-nums">
                {formatNumber(diag.bankability_index.overall_score_pct, "%", intlLocale)}
              </span>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-zinc-100">
              <div
                className={cn(
                  "h-full rounded-full transition-all duration-500",
                  diag.bankability_index.overall_score_pct >= 80
                    ? "bg-emerald-600"
                    : diag.bankability_index.overall_score_pct >= 60
                      ? "bg-teal-600"
                      : "bg-amber-500",
                )}
                style={{ width: `${Math.min(100, Math.max(4, diag.bankability_index.overall_score_pct))}%` }}
              />
            </div>
            {diag.bankability_index.pending_actions.length > 0 ? (
              <p className="mt-2 text-xs text-amber-800">
                <span className="font-semibold">
                  {isEn ? "To reach 100%:" : "Pendências para 100%:"}
                </span>{" "}
                {diag.bankability_index.pending_actions.join(" · ")}
              </p>
            ) : (
              <p className="mt-2 text-xs font-medium text-emerald-700">
                {isEn
                  ? "All 6 bankable due-diligence pillars (A–F) are verified for institutional submission."
                  : "Todos os 6 pilares bancáveis (A–F) verificados para submissão institucional."}
              </p>
            )}
          </div>
        ) : null}
      </div>

      <div className="flex flex-wrap gap-1.5 rounded-xl border border-zinc-200/80 bg-white p-2 shadow-sm">
        {sectionButtons.map((item) => {
          const Icon = item.icon;
          const active = section === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setSection(item.id)}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition",
                active
                  ? "bg-teal-700 text-white shadow-sm"
                  : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900",
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      {section === "commercial" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção A"
            title={isEn ? "Commercial Feasibility (Market & Clients)" : "Viabilidade Comercial (Mercado & Clientes)"}
            description={`Quota de Mercado: ${formatNumber(diag.commercial.market_share_pct, "%", intlLocale)} · Penetração SOM: ${formatNumber(diag.commercial.penetration_som_pct, "%", intlLocale)} · LTV: ${formatNumber(diag.commercial.client_ltv_aoa, project.currency, intlLocale)}`}
          />
          <div className="grid gap-3 md:grid-cols-3">
            <Input
              label="Quem compra?"
              disabled={!canEdit}
              value={draft.commercial.target_buyers}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, target_buyers: e.target.value } })
              }
            />
            <Input
              label="Quantos compram? (nº clientes)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.buyers_count)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, buyers_count: numVal(e.target.value) } })
              }
            />
            <Input
              label="Onde compram? (Geografia)"
              disabled={!canEdit}
              value={draft.commercial.geography}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, geography: e.target.value } })
              }
            />
            <Input
              label="TAM (Mercado Total)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.tam_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, tam_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label="SAM (Mercado Endereçável)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.sam_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, sam_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label="SOM (Mercado Alcançável)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.som_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, som_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label="Valor Inicial Mercado (CAGR)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.market_initial_value_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, market_initial_value_aoa: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Valor Final Mercado (CAGR)"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.market_final_value_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, market_final_value_aoa: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Período CAGR (anos)"
              type="number"
              min={1}
              disabled={!canEdit}
              value={String(draft.commercial.market_growth_years)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, market_growth_years: Math.max(1, numVal(e.target.value)) },
                })
              }
            />
            <Input
              label="Ticket Médio"
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.avg_ticket_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, avg_ticket_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label="Frequência Compra / Ano"
              type="number"
              step="0.5"
              disabled={!canEdit}
              value={String(draft.commercial.purchase_frequency_annual)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, purchase_frequency_annual: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Vida Média do Cliente (anos)"
              type="number"
              step="0.5"
              disabled={!canEdit}
              value={String(draft.commercial.customer_lifetime_years)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, customer_lifetime_years: numVal(e.target.value) },
                })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <BoolSwitch
              label="O mercado está a crescer?"
              checked={draft.commercial.market_growing}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, commercial: { ...draft.commercial, market_growing: v } })}
            />
            <BoolSwitch
              label="Existem substitutos directos no mercado?"
              checked={draft.commercial.has_substitutes}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, commercial: { ...draft.commercial, has_substitutes: v } })}
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <Input
              label="Perfil do Cliente-Alvo"
              disabled={!canEdit}
              value={draft.commercial.target_client_profile}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  commercial: { ...draft.commercial, target_client_profile: e.target.value },
                })
              }
            />
            <Input
              label="Substitutos & Diferenciação"
              disabled={!canEdit}
              value={draft.commercial.substitutes_note}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, substitutes_note: e.target.value } })
              }
            />
          </div>
        </Card>
      ) : null}

      {section === "technical" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção B"
            title={isEn ? "Technical Feasibility (Location & Capacity)" : "Viabilidade Técnica (Localização & Capacidade)"}
            description={`Infraestrutura pronta: ${formatNumber(diag.technical.infra_readiness_pct, "%", intlLocale)} · Taxa de Utilização: ${formatNumber(diag.technical.utilization_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <BoolSwitch
              label="Localização adequada?"
              checked={draft.technical.location_adequate}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, location_adequate: v } })}
            />
            <BoolSwitch
              label="Existe energia eléctrica?"
              checked={draft.technical.has_power}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_power: v } })}
            />
            <BoolSwitch
              label="Existe água?"
              checked={draft.technical.has_water}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_water: v } })}
            />
            <BoolSwitch
              label="Existem acessos rodoviários?"
              checked={draft.technical.has_road_access}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_road_access: v } })}
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-3">
            <Input
              label="Distância ao Mercado (km)"
              type="number"
              disabled={!canEdit}
              value={String(draft.technical.distance_to_market_km)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  technical: { ...draft.technical, distance_to_market_km: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Custos Logísticos Anuais"
              type="number"
              disabled={!canEdit}
              value={String(draft.technical.logistics_cost_annual_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  technical: { ...draft.technical, logistics_cost_annual_aoa: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Tempo Médio Transporte (horas)"
              type="number"
              step="0.5"
              disabled={!canEdit}
              value={String(draft.technical.avg_transport_time_hours)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  technical: { ...draft.technical, avg_transport_time_hours: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Capacidade Instalada"
              type="number"
              disabled={!canEdit}
              value={String(draft.technical.installed_capacity)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  technical: { ...draft.technical, installed_capacity: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Capacidade Utilizada"
              type="number"
              disabled={!canEdit}
              value={String(draft.technical.utilized_capacity)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  technical: { ...draft.technical, utilized_capacity: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Unidade de Capacidade"
              disabled={!canEdit}
              value={draft.technical.capacity_unit}
              onChange={(e) =>
                setDraft({ ...draft, technical: { ...draft.technical, capacity_unit: e.target.value } })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>Fundamentação da Localização</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.technical.location_rationale}
                onChange={(e) =>
                  setDraft({ ...draft, technical: { ...draft.technical, location_rationale: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>Escalabilidade (Expansão modular)</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.technical.scalability_note}
                onChange={(e) =>
                  setDraft({ ...draft, technical: { ...draft.technical, scalability_note: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
          </div>
        </Card>
      ) : null}

      {section === "operational" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção C"
            title={isEn ? "Operational Feasibility" : "Viabilidade Operacional"}
            description={`Produtividade: ${formatNumber(diag.operational.productivity_per_worker, "", intlLocale)} un/trab · Receita/Trab: ${formatNumber(diag.operational.revenue_per_worker_aoa, project.currency, intlLocale)}`}
          />
          <div className="grid gap-3 md:grid-cols-2">
            <Input
              label="Quem executa? (Equipa executora)"
              disabled={!canEdit}
              value={draft.operational.executing_entity}
              onChange={(e) =>
                setDraft({ ...draft, operational: { ...draft.operational, executing_entity: e.target.value } })
              }
            />
            <div className="grid gap-2 sm:grid-cols-2">
              <BoolSwitch
                label="Existem RH qualificados?"
                checked={draft.operational.has_qualified_hr}
                disabled={!canEdit}
                onChange={(v) =>
                  setDraft({ ...draft, operational: { ...draft.operational, has_qualified_hr: v } })
                }
              />
              <BoolSwitch
                label="Processos documentados?"
                checked={draft.operational.processes_documented}
                disabled={!canEdit}
                onChange={(v) =>
                  setDraft({ ...draft, operational: { ...draft.operational, processes_documented: v } })
                }
              />
            </div>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-4">
            <Input
              label="Output Anual (unidades)"
              type="number"
              disabled={!canEdit}
              value={String(draft.operational.annual_output_units)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  operational: { ...draft.operational, annual_output_units: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Número de Trabalhadores"
              type="number"
              min={1}
              disabled={!canEdit}
              value={String(draft.operational.workers_count)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  operational: { ...draft.operational, workers_count: Math.max(1, numVal(e.target.value)) },
                })
              }
            />
            <Input
              label="Eficiência Operacional (%)"
              type="number"
              disabled={!canEdit}
              value={String(draft.operational.operational_efficiency_pct)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  operational: { ...draft.operational, operational_efficiency_pct: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Lead Time Médio (dias)"
              type="number"
              disabled={!canEdit}
              value={String(draft.operational.lead_time_days)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  operational: { ...draft.operational, lead_time_days: numVal(e.target.value) },
                })
              }
            />
          </div>
        </Card>
      ) : null}

      {section === "financial" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção D"
            title={
              isEn
                ? "Initial Investment (6 Categories) & Break-Even / DSCR"
                : "Investimento Inicial (6 Categorias) & Break-Even / DSCR"
            }
            description={`CAPEX Apurado: ${formatNumber(effectiveCapex, project.currency, intlLocale)} · Ponto de Equilíbrio: ${diag.financial.break_even_units != null ? `${formatNumber(diag.financial.break_even_units, "", intlLocale)} un/ano` : "—"}`}
          />
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-zinc-500">
            Template CAPEX (deixe em 0 para derivar automaticamente dos itens da aba Ingestão)
          </p>
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {(
              [
                ["land_aoa", "Terreno"],
                ["infrastructure_aoa", "Infraestrutura"],
                ["equipment_aoa", "Equipamentos"],
                ["software_aoa", "Software"],
                ["licenses_aoa", "Licenças"],
                ["working_capital_aoa", "Capital Circulante"],
              ] as const
            ).map(([key, label]) => (
              <Input
                key={key}
                label={label}
                type="number"
                disabled={!canEdit}
                value={String(draft.financial_structure.capex_breakdown[key])}
                onChange={(e) =>
                  setDraft({
                    ...draft,
                    financial_structure: {
                      ...draft.financial_structure,
                      capex_breakdown: {
                        ...draft.financial_structure.capex_breakdown,
                        [key]: numVal(e.target.value),
                      },
                    },
                  })
                }
              />
            ))}
          </div>
          {capexSum === 0 && effectiveCapex > 0 ? (
            <p className="mt-2 text-xs text-teal-700">
              {locale === "en" ? "Auto-derived from Ingestion / Cash Flow: Land" : "Derivado automaticamente da Ingestão / Fluxo de Caixa: Terreno"}{" "}
              {formatNumber(diag.financial.capex_breakdown.land_aoa, project.currency, intlLocale)} ·{" "}
              {locale === "en" ? "Infrastructure" : "Infraestrutura"}{" "}
              {formatNumber(diag.financial.capex_breakdown.infrastructure_aoa, project.currency, intlLocale)} ·{" "}
              {locale === "en" ? "Equipment" : "Equipamentos"}{" "}
              {formatNumber(diag.financial.capex_breakdown.equipment_aoa, project.currency, intlLocale)} ·{" "}
              {locale === "en" ? "Working Capital" : "Capital Circulante"}{" "}
              {formatNumber(diag.financial.capex_breakdown.working_capital_aoa, project.currency, intlLocale)}
            </p>
          ) : null}

          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <Input
              label={locale === "en" ? "Unit Price (Break-Even)" : "Preço Unitário (Break-Even)"}
              type="number"
              disabled={!canEdit}
              value={String(draft.financial_structure.unit_price_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  financial_structure: { ...draft.financial_structure, unit_price_aoa: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Custo Variável Unitário"
              type="number"
              disabled={!canEdit}
              value={String(draft.financial_structure.variable_unit_cost_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  financial_structure: {
                    ...draft.financial_structure,
                    variable_unit_cost_aoa: numVal(e.target.value),
                  },
                })
              }
            />
            <Input
              label="Custos Fixos Anuais"
              type="number"
              disabled={!canEdit}
              value={String(draft.financial_structure.fixed_costs_annual_aoa)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  financial_structure: {
                    ...draft.financial_structure,
                    fixed_costs_annual_aoa: numVal(e.target.value),
                  },
                })
              }
            />
            <Input
              label="Meta DSCR Bancável (x)"
              type="number"
              step="0.05"
              disabled={!canEdit}
              value={String(draft.financial_structure.dscr_target)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  financial_structure: { ...draft.financial_structure, dscr_target: numVal(e.target.value) },
                })
              }
            />
          </div>
        </Card>
      ) : null}

      {section === "governance" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção E"
            title={isEn ? "Governance & Management" : "Governação e Gestão"}
            description={`Score de Governação: ${formatNumber(diag.governance.governance_score_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <BoolSwitch
              label="Conselho de Administração?"
              checked={draft.governance.has_board}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, governance: { ...draft.governance, has_board: v } })}
            />
            <BoolSwitch
              label="Auditoria Externa/Interna?"
              checked={draft.governance.has_audit}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, governance: { ...draft.governance, has_audit: v } })}
            />
            <BoolSwitch
              label="Políticas Internas Formais?"
              checked={draft.governance.has_internal_policies}
              disabled={!canEdit}
              onChange={(v) =>
                setDraft({ ...draft, governance: { ...draft.governance, has_internal_policies: v } })
              }
            />
            <BoolSwitch
              label="Segregação de Funções?"
              checked={draft.governance.has_segregation_of_duties}
              disabled={!canEdit}
              onChange={(v) =>
                setDraft({ ...draft, governance: { ...draft.governance, has_segregation_of_duties: v } })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            <Input
              label="Número de Administradores"
              type="number"
              disabled={!canEdit}
              value={String(draft.governance.directors_count)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  governance: { ...draft.governance, directors_count: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Reuniões Anuais do Conselho"
              type="number"
              disabled={!canEdit}
              value={String(draft.governance.annual_board_meetings)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  governance: { ...draft.governance, annual_board_meetings: numVal(e.target.value) },
                })
              }
            />
            <Input
              label="Incidentes de Compliance"
              type="number"
              disabled={!canEdit}
              value={String(draft.governance.compliance_incidents)}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  governance: { ...draft.governance, compliance_incidents: numVal(e.target.value) },
                })
              }
            />
          </div>
        </Card>
      ) : null}

      {section === "esg" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="Secção F"
            title="ESG (Environmental · Social · Governance)"
            description={`Score ESG: ${formatNumber(diag.esg.esg_score_pct, "%", intlLocale)} · Mulheres: ${formatNumber(diag.esg.women_pct, "%", intlLocale)} · Jovens: ${formatNumber(diag.esg.youth_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-4">
            <Input
              label="Emissões CO2 (t/ano)"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.co2_tons_year)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, co2_tons_year: numVal(e.target.value) } })}
            />
            <Input
              label="Consumo de Água (m³/ano)"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.water_consumption_m3_year)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, water_consumption_m3_year: numVal(e.target.value) } })
              }
            />
            <Input
              label="Energia Renovável (%)"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.renewable_energy_pct)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, renewable_energy_pct: numVal(e.target.value) } })
              }
            />
            <Input
              label="Empregos Directos Criados"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.jobs_created)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, jobs_created: numVal(e.target.value) } })}
            />
            <Input
              label="Mulheres na Equipa"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.women_count)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, women_count: numVal(e.target.value) } })}
            />
            <Input
              label="Jovens na Equipa"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.youth_count)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, youth_count: numVal(e.target.value) } })}
            />
            <Input
              label="Treinamentos / Ano"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.annual_trainings)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, annual_trainings: numVal(e.target.value) } })
              }
            />
            <Input
              label="Índice de Compliance (%)"
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.compliance_score_pct)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, compliance_score_pct: numVal(e.target.value) } })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <BoolSwitch
              label="Código de Ética & Anticorrupção (IFC PS1)?"
              checked={draft.esg.has_ethics_code}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, esg: { ...draft.esg, has_ethics_code: v } })}
            />
            <BoolSwitch
              label="Monitorização de Emissões Activa?"
              checked={draft.esg.has_emissions}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, esg: { ...draft.esg, has_emissions: v } })}
            />
          </div>
          <div className="mt-3">
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>Plano de Gestão Ambiental & Mitigação</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.esg.environmental_impact_note}
                onChange={(e) =>
                  setDraft({ ...draft, esg: { ...draft.esg, environmental_impact_note: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
          </div>
        </Card>
      ) : null}

      {section === "sector_kpis" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow={`Sector: ${data.sector.toUpperCase()}`}
            title={isEn ? "Sector-Specific Bankable KPIs" : "KPIs Específicos do Sector (Manual Bancável)"}
            description={
              isEn
                ? "Deterministic formulas computed from sector operational drivers and financial model."
                : "Indicadores e fórmulas determinísticas calculadas com base nos drivers do sector e fluxo de caixa."
            }
          />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.sector_kpis.map((kpi) => (
              <div key={kpi.key} className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5">
                <p className="text-xs font-semibold text-zinc-800">
                  {isEn ? kpi.label_en : kpi.label_pt}
                </p>
                <p className="mt-1 text-xl font-bold text-teal-800 tabular-nums">
                  {typeof kpi.value === "number"
                    ? formatNumber(kpi.value, "", intlLocale)
                    : kpi.value}{" "}
                  <span className="text-xs font-medium text-zinc-500">{kpi.unit}</span>
                </p>
                <p className="mt-1.5 text-[11px] text-zinc-500">Fórmula: {kpi.formula}</p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      {section === "chapters" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="IFC · AfDB · BADEA · BDA"
            title={
              isEn
                ? "Standardized 13-Chapter Architecture"
                : "Estrutura Padrão de 13 Capítulos (Todos os Sectores)"
            }
            description={
              isEn
                ? "Every Feasibility Study, Investment Memorandum, PPP or Project Finance report complies with these 13 chapters."
                : "Base estrutural replicável para Estudo de Viabilidade, Investment Memo, Business Case, PPP, Project Finance e Dossiê IFC/AfDB/BDA."
            }
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {diag.chapters.map((ch) => (
              <div key={ch.key} className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3">
                <p className="text-xs font-bold text-teal-800">
                  {isEn ? ch.title_en : ch.title_pt}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-zinc-600">{isEn ? (ch.desc_en || ch.desc_pt) : ch.desc_pt}</p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
