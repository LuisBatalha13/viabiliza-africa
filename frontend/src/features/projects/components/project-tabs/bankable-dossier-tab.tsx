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
import { tri } from "@/i18n/tri";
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
          : tri(
              locale,
              "Erro ao carregar dossiê bancável A–F",
              "Could not load bankable dossier",
              "Impossible de charger le dossier bancable A–F",
            ),
      );
    } finally {
      setLoading(false);
    }
  }, [project.id, locale]);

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
        tri(
          locale,
          "Dossiê bancável A–F guardado e KPIs recalculados",
          "Bankable dossier saved and formulas recalculated",
          "Dossier bancable A–F enregistré et KPI recalculés",
        ),
      );
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(
              locale,
              "Erro ao guardar dossiê bancável",
              "Failed to save dossier",
              "Échec de l'enregistrement du dossier",
            ),
      );
    } finally {
      setSaving(false);
    }
  }

  const sectionButtons = useMemo(
    () => [
      { id: "commercial" as const, label: tri(locale, "A. Comercial", "A. Commercial", "A. Commercial"), icon: TrendingUp },
      { id: "technical" as const, label: tri(locale, "B. Técnica", "B. Technical", "B. Technique"), icon: Compass },
      { id: "operational" as const, label: tri(locale, "C. Operacional", "C. Operational", "C. Opérationnel"), icon: Factory },
      { id: "financial" as const, label: tri(locale, "D. Financeira", "D. Financial (CAPEX)", "D. Financier (CAPEX)"), icon: Building2 },
      { id: "governance" as const, label: tri(locale, "E. Governação", "E. Governance", "E. Gouvernance"), icon: ShieldCheck },
      { id: "esg" as const, label: "F. ESG", icon: Leaf },
      { id: "sector_kpis" as const, label: tri(locale, "KPIs Sectoriais", "Sector KPIs", "KPIs Sectoriels"), icon: CheckCircle2 },
      { id: "chapters" as const, label: tri(locale, "13 Capítulos", "13 Chapters", "13 Chapitres"), icon: ListChecks },
    ],
    [locale],
  );

  if (loading || !data || !draft) {
    return (
      <PageLoader
        layout="embedded"
        message={tri(locale, "A carregar Dossiê Bancável A–F...", "Loading bankable dossier...", "Chargement du dossier bancable A–F...")}
      />
    );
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
              {tri(
                locale,
                "Manual Profissional de Projectos Bancáveis (IFC · AfDB · BADEA · BDA)",
                "Professional Bankable Project Manual (IFC · AfDB · BADEA · BDA)",
                "Manuel Professionnel de Projets Bancables (IFC · BAD · BADEA · BDA)",
              )}
            </p>
            <h2 className="mt-1 text-xl font-bold tracking-tight text-zinc-900 sm:text-2xl">
              {tri(
                locale,
                "Diagnóstico Bancável A–F & Prontidão em 13 Capítulos",
                "Diagnostic Dossier A–F & 13-Chapter Readiness",
                "Dossier de Diagnostic A–F & Préparation en 13 Chapitres",
              )}
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-zinc-600">
              {tri(
                locale,
                "Registo institucional padronizado (Comercial, Técnica, Operacional, Financeira, Governação e ESG) sincronizado com PDF, Word e Excel.",
                "Standardized institutional due diligence data fed directly into PDF, Word (.docx) and Excel exports.",
                "Données institutionnelles normalisées (Commercial, Technique, Opérationnel, Financier, Gouvernance et ESG) synchronisées avec PDF, Word et Excel.",
              )}
            </p>
          </div>
          {canEdit ? (
            <Button onClick={() => void handleSave()} loading={saving} className="shrink-0">
              <Save className="h-4 w-4" />
              {tri(locale, "Guardar Dossiê A–F", "Save Dossier", "Enregistrer le Dossier A–F")}
            </Button>
          ) : (
            <Badge variant="default">
              {tri(locale, "Modo de consulta", "Read-only access", "Accès en lecture seule")}
            </Badge>
          )}
        </div>

        <div className="mt-4 grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "CAGR Mercado", "Market CAGR", "TCAC Marché")}
            </p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.commercial.cagr_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "Taxa Utilização", "Capacity Used", "Taux d'Utilisation")}
            </p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.technical.utilization_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "Produtividade", "Productivity", "Productivité")}
            </p>
            <p className="mt-0.5 text-base font-bold text-zinc-900 tabular-nums">
              {formatNumber(diag.operational.productivity_per_worker, "", intlLocale)}{" "}
              <span className="text-[11px] font-normal text-zinc-500">
                {tri(locale, "un/trab", "u/worker", "u/emp.")}
              </span>
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "DSCR Meta", "DSCR Target", "DSCR Cible")}
            </p>
            <div className="mt-0.5 flex items-center gap-1.5">
              <span className="text-base font-bold text-zinc-900">&gt; 1.25x</span>
              <Badge variant={diag.financial.dscr_bankable_compliant ? "success" : "warning"}>
                {diag.financial.dscr_bankable_compliant ? "OK" : tri(locale, "Atenção", "Review", "À revoir")}
              </Badge>
            </div>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "Governação", "Governance", "Gouvernance")}
            </p>
            <p className="mt-0.5 text-base font-bold text-teal-700 tabular-nums">
              {formatNumber(diag.governance.governance_score_pct, "%", intlLocale)}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-200/80 bg-white/90 px-3 py-2.5">
            <p className="text-[11px] font-medium text-zinc-500">
              {tri(locale, "Score ESG", "ESG Score", "Score ESG")}
            </p>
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
                  {tri(
                    locale,
                    "Índice Global de Prontidão Bancável",
                    "Bankability Readiness Index",
                    "Indice de Préparation Bancable",
                  )}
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
                  {tri(
                    locale,
                    diag.bankability_index.tier_pt,
                    diag.bankability_index.tier_en,
                    diag.bankability_index.tier_en,
                  )}
                </Badge>
              </div>
              <span className="text-base font-extrabold text-teal-800 tabular-nums">
                {formatNumber(diag.bankability_index.overall_score_pct, "%", intlLocale)}
              </span>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-zinc-100">
              <div
                className={cn(
                  "h-full rounded-full transition-[width,background-color,opacity] duration-500",
                  diag.bankability_index.overall_score_pct >= 80
                    ? "bg-emerald-600"
                    : diag.bankability_index.overall_score_pct >= 60
                      ? "bg-teal-600"
                      : "bg-amber-700",
                )}
                style={{ width: `${Math.min(100, Math.max(4, diag.bankability_index.overall_score_pct))}%` }}
              />
            </div>
            {diag.bankability_index.pending_actions.length > 0 ? (
              <p className="mt-2 text-xs text-amber-800">
                <span className="font-semibold">
                  {tri(locale, "Pendências para 100%:", "To reach 100%:", "Pour atteindre 100 % :")}
                </span>{" "}
                {diag.bankability_index.pending_actions.join(" · ")}
              </p>
            ) : (
              <p className="mt-2 text-xs font-medium text-emerald-700">
                {tri(
                  locale,
                  "Todos os 6 pilares bancáveis (A–F) verificados para submissão institucional.",
                  "All 6 bankable due-diligence pillars (A–F) are verified for institutional submission.",
                  "Les 6 piliers de due diligence bancables (A–F) sont vérifiés pour soumission institutionnelle.",
                )}
              </p>
            )}
          </div>
        ) : null}
      </div>

      <div className="flex flex-wrap gap-1.5 rounded-xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-2 shadow-sm">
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
            eyebrow={tri(locale, "Secção A", "Section A", "Section A")}
            title={tri(locale, "Viabilidade Comercial (Mercado & Clientes)", "Commercial Feasibility (Market & Clients)", "Faisabilité Commerciale (Marché & Clients)")}
            description={`${tri(locale, "Quota de Mercado", "Market Share", "Part de Marché")}: ${formatNumber(diag.commercial.market_share_pct, "%", intlLocale)} · ${tri(locale, "Penetração SOM", "SOM Penetration", "Pénétration SOM")}: ${formatNumber(diag.commercial.penetration_som_pct, "%", intlLocale)} · LTV: ${formatNumber(diag.commercial.client_ltv_aoa, project.currency, intlLocale)}`}
          />
          <div className="grid gap-3 md:grid-cols-3">
            <Input
              label={tri(locale, "Quem compra?", "Who buys? (Target buyers)", "Qui achète ? (Clients cibles)")}
              disabled={!canEdit}
              value={draft.commercial.target_buyers}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, target_buyers: e.target.value } })
              }
            />
            <Input
              label={tri(locale, "Quantos compram? (nº clientes)", "How many buy? (Buyer count)", "Combien achètent ? (Nb clients)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.buyers_count)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, buyers_count: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Onde compram? (Geografia)", "Where do they buy? (Geography)", "Où achètent-ils ? (Géographie)")}
              disabled={!canEdit}
              value={draft.commercial.geography}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, geography: e.target.value } })
              }
            />
            <Input
              label={tri(locale, "TAM (Mercado Total)", "TAM (Total Addressable Market)", "TAM (Marché Total)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.tam_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, tam_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "SAM (Mercado Endereçável)", "SAM (Serviceable Market)", "SAM (Marché Adressable)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.sam_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, sam_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "SOM (Mercado Alcançável)", "SOM (Obtainable Market)", "SOM (Marché Captable)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.som_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, som_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Valor Inicial Mercado (CAGR)", "Initial Market Value (CAGR)", "Valeur Initiale Marché (TCAC)")}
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
              label={tri(locale, "Valor Final Mercado (CAGR)", "Final Market Value (CAGR)", "Valeur Finale Marché (TCAC)")}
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
              label={tri(locale, "Período CAGR (anos)", "CAGR Period (years)", "Période TCAC (ans)")}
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
              label={tri(locale, "Ticket Médio", "Average Ticket", "Panier Moyen")}
              type="number"
              disabled={!canEdit}
              value={String(draft.commercial.avg_ticket_aoa)}
              onChange={(e) =>
                setDraft({ ...draft, commercial: { ...draft.commercial, avg_ticket_aoa: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Frequência Compra / Ano", "Purchase Frequency / Yr", "Fréquence d'Achat / An")}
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
              label={tri(locale, "Vida Média do Cliente (anos)", "Customer Lifetime (years)", "Durée de Vie Client (ans)")}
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
              label={tri(locale, "O mercado está a crescer?", "Is the market growing?", "Le marché est-il en croissance ?")}
              checked={draft.commercial.market_growing}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, commercial: { ...draft.commercial, market_growing: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Existem substitutos directos no mercado?", "Are there direct market substitutes?", "Existe-t-il des substituts directs ?")}
              checked={draft.commercial.has_substitutes}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, commercial: { ...draft.commercial, has_substitutes: v } })}
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <Input
              label={tri(locale, "Perfil do Cliente-Alvo", "Target Client Profile", "Profil du Client Cible")}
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
              label={tri(locale, "Substitutos & Diferenciação", "Substitutes & Differentiation", "Substituts & Différenciation")}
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
            eyebrow={tri(locale, "Secção B", "Section B", "Section B")}
            title={tri(locale, "Viabilidade Técnica (Localização & Capacidade)", "Technical Feasibility (Location & Capacity)", "Faisabilité Technique (Site & Capacité)")}
            description={`${tri(locale, "Infraestrutura pronta", "Infrastructure readiness", "Disponibilité infrastructure")}: ${formatNumber(diag.technical.infra_readiness_pct, "%", intlLocale)} · ${tri(locale, "Taxa de Utilização", "Utilization Rate", "Taux d'Utilisation")}: ${formatNumber(diag.technical.utilization_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <BoolSwitch
              label={tri(locale, "Localização adequada?", "Adequate location?", "Localisation adaptée ?")}
              checked={draft.technical.location_adequate}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, location_adequate: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Existe energia eléctrica?", "Power supply available?", "Électricité disponible ?")}
              checked={draft.technical.has_power}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_power: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Existe água?", "Water supply available?", "Eau disponible ?")}
              checked={draft.technical.has_water}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_water: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Existem acessos rodoviários?", "Road access available?", "Accès routiers disponibles ?")}
              checked={draft.technical.has_road_access}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, technical: { ...draft.technical, has_road_access: v } })}
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-3">
            <Input
              label={tri(locale, "Distância ao Mercado (km)", "Distance to Market (km)", "Distance au Marché (km)")}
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
              label={tri(locale, "Custos Logísticos Anuais", "Annual Logistics Costs", "Coûts Logistiques Annuels")}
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
              label={tri(locale, "Tempo Médio Transporte (horas)", "Avg Transport Time (hours)", "Temps Moyen Transport (h)")}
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
              label={tri(locale, "Capacidade Instalada", "Installed Capacity", "Capacité Installée")}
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
              label={tri(locale, "Capacidade Utilizada", "Utilized Capacity", "Capacité Utilisée")}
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
              label={tri(locale, "Unidade de Capacidade", "Capacity Unit", "Unité de Capacité")}
              disabled={!canEdit}
              value={draft.technical.capacity_unit}
              onChange={(e) =>
                setDraft({ ...draft, technical: { ...draft.technical, capacity_unit: e.target.value } })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>{tri(locale, "Fundamentação da Localização", "Location Rationale", "Justification du Site")}</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.technical.location_rationale}
                onChange={(e) =>
                  setDraft({ ...draft, technical: { ...draft.technical, location_rationale: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>{tri(locale, "Escalabilidade (Expansão modular)", "Scalability (Modular expansion)", "Évolutivité (Extension modulaire)")}</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.technical.scalability_note}
                onChange={(e) =>
                  setDraft({ ...draft, technical: { ...draft.technical, scalability_note: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
          </div>
        </Card>
      ) : null}

      {section === "operational" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow={tri(locale, "Secção C", "Section C", "Section C")}
            title={tri(locale, "Viabilidade Operacional", "Operational Feasibility", "Faisabilité Opérationnelle")}
            description={`${tri(locale, "Produtividade", "Productivity", "Productivité")}: ${formatNumber(diag.operational.productivity_per_worker, "", intlLocale)} ${tri(locale, "un/trab", "u/worker", "u/emp.")} · ${tri(locale, "Receita/Trab", "Revenue/Worker", "Revenu/Emp.")}: ${formatNumber(diag.operational.revenue_per_worker_aoa, project.currency, intlLocale)}`}
          />
          <div className="grid gap-3 md:grid-cols-2">
            <Input
              label={tri(locale, "Quem executa? (Equipa executora)", "Executing entity / team", "Équipe d'exécution")}
              disabled={!canEdit}
              value={draft.operational.executing_entity}
              onChange={(e) =>
                setDraft({ ...draft, operational: { ...draft.operational, executing_entity: e.target.value } })
              }
            />
            <div className="grid gap-2 sm:grid-cols-2">
              <BoolSwitch
                label={tri(locale, "Existem RH qualificados?", "Qualified HR available?", "RH qualifiées disponibles ?")}
                checked={draft.operational.has_qualified_hr}
                disabled={!canEdit}
                onChange={(v) =>
                  setDraft({ ...draft, operational: { ...draft.operational, has_qualified_hr: v } })
                }
              />
              <BoolSwitch
                label={tri(locale, "Processos documentados?", "Processes documented?", "Processus documentés ?")}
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
              label={tri(locale, "Output Anual (unidades)", "Annual Output (units)", "Production Annuelle (unités)")}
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
              label={tri(locale, "Número de Trabalhadores", "Headcount / Workers", "Effectif (Employés)")}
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
              label={tri(locale, "Eficiência Operacional (%)", "Operational Efficiency (%)", "Efficience Opérationnelle (%)")}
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
              label={tri(locale, "Lead Time Médio (dias)", "Avg Lead Time (days)", "Délai Moyen (jours)")}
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
            eyebrow={tri(locale, "Secção D", "Section D", "Section D")}
            title={tri(
              locale,
              "Investimento Inicial (6 Categorias) & Break-Even / DSCR",
              "Initial Investment (6 Categories) & Break-Even / DSCR",
              "Investissement Initial (6 Catégories) & Seuil de Rentabilité / DSCR",
            )}
            description={`${tri(locale, "CAPEX Apurado", "Computed CAPEX", "CAPEX Calculé")}: ${formatNumber(effectiveCapex, project.currency, intlLocale)} · ${tri(locale, "Ponto de Equilíbrio", "Break-Even Point", "Seuil de Rentabilité")}: ${diag.financial.break_even_units != null ? `${formatNumber(diag.financial.break_even_units, "", intlLocale)} ${tri(locale, "un/ano", "u/yr", "u/an")}` : "—"}`}
          />
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-zinc-500">
            {tri(
              locale,
              "Template CAPEX (deixe em 0 para derivar automaticamente dos itens da aba Ingestão)",
              "CAPEX Template (leave at 0 to auto-derive from Ingestion tab items)",
              "Modèle CAPEX (laisser à 0 pour dériver automatiquement de l'onglet Ingestion)",
            )}
          </p>
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {(
              [
                ["land_aoa", tri(locale, "Terreno", "Land", "Terrain")],
                ["infrastructure_aoa", tri(locale, "Infraestrutura", "Infrastructure", "Infrastructure")],
                ["equipment_aoa", tri(locale, "Equipamentos", "Equipment", "Équipements")],
                ["software_aoa", "Software"],
                ["licenses_aoa", tri(locale, "Licenças", "Licenses", "Licences")],
                ["working_capital_aoa", tri(locale, "Capital Circulante", "Working Capital", "Fonds de Roulement")],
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
              {tri(locale, "Derivado automaticamente da Ingestão / Fluxo de Caixa: Terreno", "Auto-derived from Ingestion / Cash Flow: Land", "Dérivé automatiquement de l'Ingestion / Trésorerie : Terrain")}{" "}
              {formatNumber(diag.financial.capex_breakdown.land_aoa, project.currency, intlLocale)} ·{" "}
              {tri(locale, "Infraestrutura", "Infrastructure", "Infrastructure")}{" "}
              {formatNumber(diag.financial.capex_breakdown.infrastructure_aoa, project.currency, intlLocale)} ·{" "}
              {tri(locale, "Equipamentos", "Equipment", "Équipements")}{" "}
              {formatNumber(diag.financial.capex_breakdown.equipment_aoa, project.currency, intlLocale)} ·{" "}
              {tri(locale, "Capital Circulante", "Working Capital", "Fonds de Roulement")}{" "}
              {formatNumber(diag.financial.capex_breakdown.working_capital_aoa, project.currency, intlLocale)}
            </p>
          ) : null}

          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <Input
              label={tri(locale, "Preço Unitário (Break-Even)", "Unit Price (Break-Even)", "Prix Unitaire (Seuil)")}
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
              label={tri(locale, "Custo Variável Unitário", "Variable Unit Cost", "Coût Variable Unitaire")}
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
              label={tri(locale, "Custos Fixos Anuais", "Annual Fixed Costs", "Coûts Fixes Annuels")}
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
              label={tri(locale, "Meta DSCR Bancável (x)", "Bankable DSCR Target (x)", "Cible DSCR Bancable (x)")}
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
            eyebrow={tri(locale, "Secção E", "Section E", "Section E")}
            title={tri(locale, "Governação e Gestão", "Governance & Management", "Gouvernance & Gestion")}
            description={`${tri(locale, "Score de Governação", "Governance Score", "Score de Gouvernance")}: ${formatNumber(diag.governance.governance_score_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <BoolSwitch
              label={tri(locale, "Conselho de Administração?", "Board of Directors?", "Conseil d'Administration ?")}
              checked={draft.governance.has_board}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, governance: { ...draft.governance, has_board: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Auditoria Externa/Interna?", "External/Internal Audit?", "Audit Externe/Interne ?")}
              checked={draft.governance.has_audit}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, governance: { ...draft.governance, has_audit: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Políticas Internas Formais?", "Formal Internal Policies?", "Politiques Internes Formelles ?")}
              checked={draft.governance.has_internal_policies}
              disabled={!canEdit}
              onChange={(v) =>
                setDraft({ ...draft, governance: { ...draft.governance, has_internal_policies: v } })
              }
            />
            <BoolSwitch
              label={tri(locale, "Segregação de Funções?", "Segregation of Duties?", "Séparation des Fonctions ?")}
              checked={draft.governance.has_segregation_of_duties}
              disabled={!canEdit}
              onChange={(v) =>
                setDraft({ ...draft, governance: { ...draft.governance, has_segregation_of_duties: v } })
              }
            />
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            <Input
              label={tri(locale, "Número de Administradores", "Number of Directors", "Nombre d'Administrateurs")}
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
              label={tri(locale, "Reuniões Anuais do Conselho", "Annual Board Meetings", "Réunions Annuelles du Conseil")}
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
              label={tri(locale, "Incidentes de Compliance", "Compliance Incidents", "Incidents de Conformité")}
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
            eyebrow={tri(locale, "Secção F", "Section F", "Section F")}
            title={tri(locale, "ESG (Ambiental · Social · Governação)", "ESG (Environmental · Social · Governance)", "ESG (Environnement · Social · Gouvernance)")}
            description={`${tri(locale, "Score ESG", "ESG Score", "Score ESG")}: ${formatNumber(diag.esg.esg_score_pct, "%", intlLocale)} · ${tri(locale, "Mulheres", "Women", "Femmes")}: ${formatNumber(diag.esg.women_pct, "%", intlLocale)} · ${tri(locale, "Jovens", "Youth", "Jeunes")}: ${formatNumber(diag.esg.youth_pct, "%", intlLocale)}`}
          />
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-4">
            <Input
              label={tri(locale, "Emissões CO2 (t/ano)", "CO2 Emissions (t/yr)", "Émissions CO2 (t/an)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.co2_tons_year)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, co2_tons_year: numVal(e.target.value) } })}
            />
            <Input
              label={tri(locale, "Consumo de Água (m³/ano)", "Water Consumption (m³/yr)", "Consommation d'Eau (m³/an)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.water_consumption_m3_year)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, water_consumption_m3_year: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Energia Renovável (%)", "Renewable Energy (%)", "Énergie Renouvelable (%)")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.renewable_energy_pct)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, renewable_energy_pct: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Empregos Directos Criados", "Direct Jobs Created", "Emplois Directs Créés")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.jobs_created)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, jobs_created: numVal(e.target.value) } })}
            />
            <Input
              label={tri(locale, "Mulheres na Equipa", "Women in Workforce", "Femmes dans l'Équipe")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.women_count)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, women_count: numVal(e.target.value) } })}
            />
            <Input
              label={tri(locale, "Jovens na Equipa", "Youth in Workforce", "Jeunes dans l'Équipe")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.youth_count)}
              onChange={(e) => setDraft({ ...draft, esg: { ...draft.esg, youth_count: numVal(e.target.value) } })}
            />
            <Input
              label={tri(locale, "Treinamentos / Ano", "Trainings / Year", "Formations / An")}
              type="number"
              disabled={!canEdit}
              value={String(draft.esg.annual_trainings)}
              onChange={(e) =>
                setDraft({ ...draft, esg: { ...draft.esg, annual_trainings: numVal(e.target.value) } })
              }
            />
            <Input
              label={tri(locale, "Índice de Compliance (%)", "Compliance Index (%)", "Indice de Conformité (%)")}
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
              label={tri(locale, "Código de Ética & Anticorrupção (IFC PS1)?", "Ethics & Anti-Corruption Code (IFC PS1)?", "Code d'Éthique & Anti-Corruption (IFC PS1) ?")}
              checked={draft.esg.has_ethics_code}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, esg: { ...draft.esg, has_ethics_code: v } })}
            />
            <BoolSwitch
              label={tri(locale, "Monitorização de Emissões Activa?", "Active Emissions Monitoring?", "Suivi des Émissions Actif ?")}
              checked={draft.esg.has_emissions}
              disabled={!canEdit}
              onChange={(v) => setDraft({ ...draft, esg: { ...draft.esg, has_emissions: v } })}
            />
          </div>
          <div className="mt-3">
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>{tri(locale, "Plano de Gestão Ambiental & Mitigação", "Environmental Management & Mitigation Plan", "Plan de Gestion Environnementale & Atténuation")}</span>
              <textarea
                rows={2}
                disabled={!canEdit}
                value={draft.esg.environmental_impact_note}
                onChange={(e) =>
                  setDraft({ ...draft, esg: { ...draft.esg, environmental_impact_note: e.target.value } })
                }
                className="w-full rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 py-2 text-sm text-zinc-900 focus:border-teal-600 focus:outline-none disabled:bg-zinc-50"
              />
            </label>
          </div>
        </Card>
      ) : null}

      {section === "sector_kpis" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow={`${tri(locale, "Sector", "Sector", "Secteur")}: ${data.sector.toUpperCase()}`}
            title={tri(locale, "KPIs Específicos do Sector (Manual Bancável)", "Sector-Specific Bankable KPIs", "KPIs Sectoriels Bancables")}
            description={tri(
              locale,
              "Indicadores e fórmulas determinísticas calculadas com base nos drivers do sector e fluxo de caixa.",
              "Deterministic formulas computed from sector operational drivers and financial model.",
              "Formules déterministes calculées à partir des facteurs sectoriels et du modèle financier.",
            )}
          />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.sector_kpis.map((kpi) => (
              <div key={kpi.key} className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5">
                <p className="text-xs font-semibold text-zinc-800">
                  {tri(locale, kpi.label_pt, kpi.label_en, kpi.label_en)}
                </p>
                <p className="mt-1 text-xl font-bold text-teal-800 tabular-nums">
                  {typeof kpi.value === "number"
                    ? formatNumber(kpi.value, "", intlLocale)
                    : kpi.value}{" "}
                  <span className="text-xs font-medium text-zinc-500">{kpi.unit}</span>
                </p>
                <p className="mt-1.5 text-[11px] text-zinc-500">
                  {tri(locale, "Fórmula:", "Formula:", "Formule :")} {kpi.formula}
                </p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      {section === "chapters" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="IFC · AfDB · BADEA · BDA"
            title={tri(
              locale,
              "Estrutura Padrão de 13 Capítulos (Todos os Sectores)",
              "Standardized 13-Chapter Architecture",
              "Architecture Standardisée en 13 Chapitres (Tous Secteurs)",
            )}
            description={tri(
              locale,
              "Base estrutural replicável para Estudo de Viabilidade, Investment Memo, Business Case, PPP, Project Finance e Dossiê IFC/AfDB/BDA.",
              "Every Feasibility Study, Investment Memorandum, PPP or Project Finance report complies with these 13 chapters.",
              "Chaque Étude de Faisabilité, Mémo d'Investissement, PPP ou Project Finance respecte ces 13 chapitres.",
            )}
          />
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {diag.chapters.map((ch) => (
              <div key={ch.key} className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3">
                <p className="text-xs font-bold text-teal-800">
                  {tri(locale, ch.title_pt, ch.title_en, ch.title_en)}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-zinc-600">
                  {tri(locale, ch.desc_pt, ch.desc_en || ch.desc_pt, ch.desc_en || ch.desc_pt)}
                </p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
