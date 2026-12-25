"use client";

import { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Download,
  GraduationCap,
  Plus,
  RefreshCw,
  Send,
  Sliders,
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { marketsApi } from "@/lib/api/markets-api";
import { localizeCountry, localizeProjectSector } from "@/lib/i18n/project-labels";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  AeoOverviewResponse,
  AeoPolicySimulationResponse,
} from "@/lib/types/markets";

type AeoSubTab = "indices" | "simulator" | "alerts";

function scoreColor(val: number): string {
  if (val >= 70) return "bg-emerald-600";
  if (val >= 55) return "bg-blue-600";
  if (val >= 42) return "bg-amber-700";
  return "bg-rose-600";
}

export function AeoObservatoryPanel() {
  const { locale } = useI18n();

  const [countryCode, setCountryCode] = useState("AO");
  const [subTab, setSubTab] = useState<AeoSubTab>("indices");
  const [data, setData] = useState<AeoOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncingWb, setSyncingWb] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  // Simulator inputs
  const [vatRate, setVatRate] = useState("10");
  const [citRate, setCitRate] = useState("25");
  const [rateDeltaBps, setRateDeltaBps] = useState("-100");
  const [fxShockPct, setFxShockPct] = useState("0");
  const [tariffDeltaPct, setTariffDeltaPct] = useState("0");
  const [simResult, setSimResult] = useState<AeoPolicySimulationResponse | null>(null);
  const [simulating, setSimulating] = useState(false);

  // Apply to IPO
  const [showIpoModal, setShowIpoModal] = useState(false);
  const [mandates, setMandates] = useState<IpoMandate[]>([]);
  const [targetMandateId, setTargetMandateId] = useState("");
  const [applyingIpo, setApplyingIpo] = useState(false);

  // Publish Alert
  const [showAlertModal, setShowAlertModal] = useState(false);
  const [alertTitle, setAlertTitle] = useState("");
  const [alertSummary, setAlertSummary] = useState("");
  const [alertSource, setAlertSource] = useState("BNA / Ministério das Finanças");
  const [alertCategory, setAlertCategory] = useState("fiscal_monetary");
  const [savingAlert, setSavingAlert] = useState(false);

  const loadAeo = useCallback(async (cc: string) => {
    setLoading(true);
    try {
      const res = await marketsApi.getAeoOverview(cc);
      setData(res);
      if (res.selected_country) {
        setVatRate(String(Math.max(5, Number(res.selected_country.vat_rate_pct) - 4)));
        setCitRate(String(res.selected_country.cit_rate_pct));
      }
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar Observatório AEO", "Error loading AEO Observatory", "Erreur lors du chargement de l'Observatoire AEO"),
      );
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    void loadAeo(countryCode);
  }, [countryCode, loadAeo]);

  async function handleSyncWorldBank() {
    setSyncingWb(true);
    try {
      const res = await marketsApi.syncAeoWorldBank();
      toast.success(res.message);
      await loadAeo(countryCode);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao sincronizar World Bank Open Data", "Error syncing World Bank Open Data", "Erreur lors de la synchronisation World Bank Open Data"),
      );
    } finally {
      setSyncingWb(false);
    }
  }

  async function handleSimulate() {
    setSimulating(true);
    try {
      const res = await marketsApi.simulateAeoPolicy({
        country_code: countryCode,
        new_vat_rate_pct: parseFloat(vatRate) || 0,
        new_cit_rate_pct: parseFloat(citRate) || 0,
        policy_rate_delta_bps: parseFloat(rateDeltaBps) || 0,
        fx_depreciation_pct: parseFloat(fxShockPct) || 0,
        import_tariff_delta_pct: parseFloat(tariffDeltaPct) || 0,
      });
      setSimResult(res);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro na simulação macro-fiscal", "Macro-fiscal simulation error", "Erreur lors de la simulation macro-fiscale"),
      );
    } finally {
      setSimulating(false);
    }
  }

  async function handleDownloadOutlook() {
    setDownloadingPdf(true);
    try {
      const { blob, filename } = await marketsApi.downloadAeoOutlookPdf(countryCode, locale);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(tri(locale, `Relatório ${filename} transferido`, `Report ${filename} downloaded`, `Rapport ${filename} téléchargé`));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao gerar Outlook PDF", "Error generating Outlook PDF", "Erreur lors de la génération de l'Outlook PDF"));
    } finally {
      setDownloadingPdf(false);
    }
  }

  async function openApplyMacroModal() {
    try {
      const res = await ipoApi.listMandates();
      if (!res.has_access || !res.items.length) {
        toast.info(
          res.has_access
            ? tri(locale, "Crie primeiro um mandato em /ipo para injectar estes parâmetros macro.", "Create a mandate in /ipo first to inject these macro parameters.", "Créez d'abord un mandat dans /ipo pour injecter ces paramètres macro.")
            : tri(locale, "A injecção automática em mandatos requer o módulo IPO Advisory / Enterprise.", "Automatic injection into mandates requires the IPO Advisory / Enterprise module.", "L'injection automatique dans les mandats requiert le module IPO Advisory / Enterprise."),
        );
        return;
      }
      setMandates(res.items);
      setTargetMandateId(res.items[0].id);
      setShowIpoModal(true);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao listar mandatos IPO", "Error listing IPO mandates", "Erreur lors du chargement des mandats IPO"));
    }
  }

  async function handleApplyMacro() {
    if (!targetMandateId) return;
    setApplyingIpo(true);
    try {
      const res = await marketsApi.applyAeoMacroToIpo(targetMandateId, countryCode);
      toast.success(
        tri(
          locale,
          `CRP (${res.applied_crp_pct}%), Inflação (${res.applied_inflation_pct}%) e PIB (${res.applied_gdp_growth_pct}%) aplicados a ${res.mandate.company_name}`,
          `CRP (${res.applied_crp_pct}%), Inflation (${res.applied_inflation_pct}%) & GDP (${res.applied_gdp_growth_pct}%) applied to ${res.mandate.company_name}`,
          `CRP (${res.applied_crp_pct}%), Inflation (${res.applied_inflation_pct}%) et PIB (${res.applied_gdp_growth_pct}%) appliqués à ${res.mandate.company_name}`,
        ),
      );
      setShowIpoModal(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao aplicar macro ao /ipo", "Error applying macro to /ipo", "Erreur lors de l'application macro à /ipo"));
    } finally {
      setApplyingIpo(false);
    }
  }

  async function handlePublishAlert() {
    if (!alertTitle.trim() || !alertSummary.trim()) return;
    setSavingAlert(true);
    try {
      await marketsApi.createAeoAlert({
        country_code: countryCode,
        category: alertCategory,
        impact_level: "high",
        title_pt: alertTitle.trim(),
        summary_pt: alertSummary.trim(),
        source_name: alertSource.trim() || tri(locale, "Regulador Nacional", "National Regulator", "Régulateur National"),
      });
      toast.success(tri(locale, "Alerta regulatório publicado no Observatório AEO", "Regulatory alert published to AEO Observatory", "Alerte réglementaire publiée dans l'Observatoire AEO"));
      setShowAlertModal(false);
      setAlertTitle("");
      setAlertSummary("");
      await loadAeo(countryCode);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao publicar alerta", "Error publishing alert", "Erreur lors de la publication de l'alerte"));
    } finally {
      setSavingAlert(false);
    }
  }

  if (loading && !data) return <PageLoader layout="section" />;
  const sel = data?.selected_country;
  const ps = sel?.policy_scores;
  const countryLabel = sel
    ? localizeCountry(sel.country_code, tri(locale, sel.country_name_pt, sel.country_name_en, sel.country_name_en), locale)
    : "";

  const localizeRiskBand = (raw: string | undefined) => {
    const r = (raw || "").toLowerCase();
    if (r.includes("baixo")) return tri(locale, raw || "", "Low Risk / High Attractiveness", "Risque Faible / Haute Attractivité");
    if (r.includes("moderado")) return tri(locale, raw || "", "Moderate Risk / Consolidating", "Risque Modéré / En Consolidation");
    if (r.includes("elevado")) return tri(locale, raw || "", "High Risk / Priority Reforms", "Risque Élevé / Réformes Prioritaires");
    if (r.includes("crítico") || r.includes("critico")) return tri(locale, raw || "", "Critical Risk / Structural Adjustment", "Risque Critique / Ajustement Structurel");
    return raw || "";
  };

  const localizeFxPressure = (raw: string | undefined) => {
    const r = (raw || "").toLowerCase();
    if (r.includes("estável") || r.includes("apreciação")) return tri(locale, raw || "", "Stable / Appreciation", "Stable / Appréciation");
    if (r.includes("forte")) return tri(locale, raw || "", "Strong Depreciation", "Forte Dépréciation");
    if (r.includes("elevada")) return tri(locale, raw || "", "High", "Élevée");
    if (r.includes("moderada")) return tri(locale, raw || "", "Moderate", "Modérée");
    return raw || "";
  };

  const localizeHorizon = (raw: string | undefined) =>
    (raw || "").replace(/meses/gi, tri(locale, "meses", "months", "mois"));

  const tenModules = ps
    ? [
        { code: "01", name: tri(locale, "Inteligência Macroeconómica", "Macroeconomic Intelligence", "Intelligence Macroéconomique"), index: tri(locale, "Score de Risco Macroeconómico", "Macroeconomic Risk Score", "Score de Risque Macroéconomique"), val: ps.macroeconomic_risk_score },
        { code: "02", name: tri(locale, "Inteligência Fiscal", "Fiscal Intelligence", "Intelligence Fiscale"), index: tri(locale, "Índice de Sustentabilidade Fiscal", "Fiscal Sustainability Index", "Indice de Soutenabilité Fiscale"), val: ps.fiscal_sustainability_index },
        { code: "03", name: tri(locale, "Inteligência Monetária", "Monetary Intelligence", "Intelligence Monétaire"), index: tri(locale, "Score de Estabilidade Monetária", "Monetary Stability Score", "Score de Stabilité Monétaire"), val: ps.monetary_stability_score },
        { code: "04", name: tri(locale, "Inteligência de Dívida", "Debt Intelligence", "Intelligence de la Dette"), index: tri(locale, "Índice de Risco de Dívida", "Debt Risk Index", "Indice de Risque de Dette"), val: ps.debt_risk_index },
        { code: "05", name: tri(locale, "Inteligência de Investimento", "Investment Intelligence", "Intelligence d'Investissement"), index: tri(locale, "Score de Atractividade de Investimento", "Investment Attractiveness Score", "Score d'Attractivité"), val: ps.investment_attractiveness_score },
        { code: "06", name: tri(locale, "Inteligência Sectorial", "Sector Intelligence", "Intelligence Sectorielle"), index: tri(locale, "Índice de Oportunidade Sectorial", "Sector Opportunity Index", "Indice d'Opportunité Sectorielle"), val: ps.sector_opportunity_index },
        { code: "07", name: tri(locale, "Inteligência de Competitividade", "Competitiveness Intelligence", "Intelligence de Compétitivité"), index: tri(locale, "Índice de Competitividade Nacional", "National Competitiveness Index", "Indice de Compétitivité Nationale"), val: ps.national_competitiveness_index },
        { code: "08", name: tri(locale, "Inteligência Comercial", "Trade Intelligence", "Intelligence Commerciale"), index: tri(locale, "Índice de Desempenho Comercial", "Trade Performance Index", "Indice de Performance Commerciale"), val: ps.trade_performance_index },
        { code: "09", name: tri(locale, "Inteligência ESG", "ESG Intelligence", "Intelligence ESG"), index: tri(locale, "Índice ESG Nacional", "National ESG Index", "Indice ESG National"), val: ps.national_esg_index },
      ]
    : [];

  return (
    <div className="space-y-4">
      {/* Control Bar AEO */}
      <Card variant="panel" className="border-[#0B2265]/20 bg-slate-50/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wider text-amber-700">
                Africa Economic Observatory · {data?.summary.countries_covered ?? 22} {tri(locale, "Economias", "Economies", "Économies")}
              </p>
              <h2 className="text-base font-bold text-[#0B2265]">
                {sel ? `${countryLabel} (${sel.country_code}) · ${sel.central_bank}` : tri(locale, "Observatório África", "Africa Observatory", "Observatoire Afrique")}
              </h2>
            </div>

            <select
              value={countryCode}
              onChange={(e) => {
                setCountryCode(e.target.value);
                setSimResult(null);
              }}
              className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-900"
            >
              {(data?.countries ?? []).map((c) => (
                <option key={c.country_code} value={c.country_code}>
                  {localizeCountry(c.country_code, c.country_name_en, locale)} ({c.country_code})
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button size="sm" variant="outline" loading={syncingWb} onClick={() => void handleSyncWorldBank()}>
              <RefreshCw className="h-3.5 w-3.5" /> {tri(locale, "Sincronizar World Bank API", "Sync World Bank API", "Synchro API Banque Mondiale")}
            </Button>
            <Button size="sm" variant="outline" loading={downloadingPdf} onClick={() => void handleDownloadOutlook()}>
              <Download className="h-3.5 w-3.5" /> {tri(locale, "Relatório Outlook (PDF)", "Country Outlook (PDF)", "Rapport Perspectives (PDF)")}
            </Button>
            <Button
              size="sm"
              className="bg-[#047857] font-semibold text-white hover:bg-[#065f46]"
              onClick={() => void openApplyMacroModal()}
            >
              <Send className="h-3.5 w-3.5" /> {tri(locale, "Alimentar CRP/Macro no /ipo", "Feed CRP/Macro to /ipo", "Injecter CRP/Macro dans /ipo")}
            </Button>
          </div>
        </div>

        {/* Sub-tabs */}
        <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-200 pt-3">
          {(
            [
              ["indices", tri(locale, "Observatório & Policy Intelligence (10 Índices)", "Observatory & Policy Intelligence (10 Indices)", "Observatoire & Policy Intelligence (10 Indices)")],
              ["simulator", tri(locale, "Policy Simulator & Top 10 Reformas", "Policy Simulator & Top 10 Reforms", "Simulateur de Politiques & Top 10 Réformes")],
              ["alerts", `${tri(locale, "Inteligência Regulatória", "Regulatory Intelligence", "Veille Réglementaire")} (${data?.regulatory_alerts.length ?? 0} ${tri(locale, "Alertas", "Alerts", "Alertes")})`],
            ] as const
          ).map(([k, lbl]) => (
            <button
              key={k}
              type="button"
              onClick={() => setSubTab(k)}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                subTab === k ? "bg-[#047857] text-white" : "border border-black/[0.08] bg-white/90 text-[#525B56] hover:bg-white hover:text-[#111312]"
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>
      </Card>

      {/* SUBTAB 1: 10 POLICY INTELLIGENCE INDICES & SCENARIOS */}
      {subTab === "indices" && sel && ps ? (
        <div className="space-y-4">
          {/* Macro Header Cards */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <div className="va-bento-card border-[#047857]/30 bg-[#ECFDF5]/70 p-3.5 dark:bg-[#059669]/15">
              <p className="text-[10px] font-semibold uppercase text-[#047857] dark:text-[#6EE7B7]">{tri(locale, "Índice Composto AEO", "Composite AEO Index", "Indice Composite AEO")}</p>
              <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-[#111312]">{ps.overall_aeo_index} / 100</p>
              <p className="text-[10px] text-[#525B56]">{localizeRiskBand(ps.risk_band_pt)}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
              <p className="text-[10px] font-semibold uppercase text-slate-500">{tri(locale, "PIB & Crescimento", "GDP & Growth", "PIB & Croissance")}</p>
              <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
                USD {sel.gdp_usd_billions.toFixed(1)}B
              </p>
              <p className="text-[11px] font-semibold text-emerald-700">+{sel.gdp_growth_pct.toFixed(2)}% {tri(locale, "anual", "annual", "annuel")}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
              <p className="text-[10px] font-semibold uppercase text-slate-500">{tri(locale, "Inflação & Taxa BC", "Inflation & Policy Rate", "Inflation & Taux Directeur")}</p>
              <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{sel.inflation_pct.toFixed(1)}%</p>
              <p className="text-[11px] text-slate-600">{tri(locale, "Taxa Directora", "Policy Rate", "Taux Directeur")}: {sel.policy_rate_pct.toFixed(2)}%</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
              <p className="text-[10px] font-semibold uppercase text-slate-500">{tri(locale, "Dívida Pública & Défice", "Public Debt & Deficit", "Dette Publique & Déficit")}</p>
              <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{sel.public_debt_gdp_pct.toFixed(1)}% {tri(locale, "PIB", "GDP", "PIB")}</p>
              <p className="text-[11px] text-slate-600">{tri(locale, "Saldo Fiscal", "Fiscal Balance", "Solde Budgétaire")}: {sel.fiscal_balance_gdp_pct.toFixed(1)}% {tri(locale, "PIB", "GDP", "PIB")}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5">
              <p className="text-[10px] font-semibold uppercase text-slate-500">{tri(locale, "Reservas & IDE", "Reserves & FDI", "Réserves & IDE")}</p>
              <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{sel.reserves_months_imports.toFixed(1)} {tri(locale, "meses", "months", "mois")}</p>
              <p className="text-[11px] text-slate-600">{tri(locale, "IDE", "FDI", "IDE")}: {sel.fdi_gdp_pct.toFixed(2)}% {tri(locale, "PIB", "GDP", "PIB")}</p>
            </div>
            <div className="va-bento-card p-3.5">
              <p className="text-[10px] font-semibold uppercase text-[#6B7570]">{tri(locale, "Risco País (CAPM CRP)", "Country Risk (CAPM CRP)", "Risque Pays (MEDAF CRP)")}</p>
              <p className="mt-1 font-mono text-lg font-bold text-[#111312] tabular-nums">{sel.country_risk_premium_pct.toFixed(2)}%</p>
              <p className="text-[11px] text-[#525B56]">{tri(locale, "IVA", "VAT", "TVA")} {sel.vat_rate_pct}% · {tri(locale, "IRC", "CIT", "IS")} {sel.cit_rate_pct}%</p>
            </div>
          </div>

          {/* 10 Policy Intelligence Scorecards */}
          <Card variant="panel">
            <CardHeader
              eyebrow={tri(locale, "Policy Intelligence Engine — 10 Módulos", "Policy Intelligence Engine — 10 Modules", "Policy Intelligence Engine — 10 Modules")}
              title={`${tri(locale, "Matriz de Risco & Inteligência Económica", "Risk & Economic Intelligence Matrix", "Matrice de Risque & Intelligence Économique")}: ${countryLabel}`}
              description={`${tri(locale, "Fonte", "Source", "Source")}: ${sel.source_provider}`}
            />
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {tenModules.map((m) => (
                <div key={m.code} className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3">
                  <div className="flex items-center justify-between text-[10px] font-bold uppercase text-slate-500">
                    <span>{tri(locale, "Mód.", "Mod.", "Mod.")} {m.code}</span>
                    <span className="text-[#0B2265]">{m.val}/100</span>
                  </div>
                  <p className="mt-1 text-xs font-bold text-slate-900">{m.index}</p>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div className={`h-full rounded-full ${scoreColor(m.val)}`} style={{ width: `${m.val}%` }} />
                  </div>
                  <p className="mt-1 text-[10px] text-slate-500">{m.name}</p>
                </div>
              ))}
              <div className="rounded-xl border border-amber-300 bg-amber-50/40 p-3">
                <div className="flex items-center justify-between text-[10px] font-bold uppercase text-amber-900">
                  <span>{tri(locale, "Mód.", "Mod.", "Mod.")} 10</span>
                  <span>{data?.selected_country_alerts.length ?? 0} {tri(locale, "Alertas", "Alerts", "Alertes")}</span>
                </div>
                <p className="mt-1 text-xs font-bold text-amber-950">{tri(locale, "Inteligência Regulatória", "Regulatory Intelligence", "Veille Réglementaire")}</p>
                <button
                  type="button"
                  onClick={() => setSubTab("alerts")}
                  className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-[#0B2265] underline"
                >
                  {tri(locale, "Ver leis & avisos activos →", "View active laws & notices →", "Voir les lois & avis actifs →")}
                </button>
              </div>
            </div>
          </Card>

          {/* Scenarios + Sector Opportunity */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-7">
              <CardHeader
                title={tri(locale, "Economic Scenario Engine (Base · Optimista · Pessimista)", "Economic Scenario Engine (Base · Optimistic · Pessimistic)", "Moteur de Scénarios Économiques (Base · Optimiste · Pessimiste)")}
                description={tri(locale, "Projeções macroeconómicas para calibração de estudos de viabilidade, banca e IPO", "Macroeconomic projections for calibrating feasibility studies, banking and IPOs", "Projections macroéconomiques pour calibrer études de faisabilité, crédit et IPO")}
              />
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">{tri(locale, "Cenário", "Scenario", "Scénario")}</th>
                      <th className="p-2 text-right">{tri(locale, "PIB %", "GDP %", "PIB %")}</th>
                      <th className="p-2 text-right">{tri(locale, "Inflação", "Inflation", "Inflation")}</th>
                      <th className="p-2 text-right">{tri(locale, "Taxa BC", "Policy Rate", "Taux BC")}</th>
                      <th className="p-2 text-right">{tri(locale, "Dívida/PIB", "Debt/GDP", "Dette/PIB")}</th>
                      <th className="p-2 text-left">{tri(locale, "Pressão Cambial", "FX Pressure", "Pression Change")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(["base", "optimistic", "pessimistic"] as const).map((k) => {
                      const row = sel.scenarios?.[k];
                      if (!row) return null;
                      return (
                        <tr key={k} className="border-b border-slate-100">
                          <td className="p-2 font-semibold text-[#0B2265]">
                            {k === "base"
                              ? tri(locale, row.label_pt, row.label_en, "Scénario Central (Base)")
                              : k === "optimistic"
                                ? tri(locale, row.label_pt, row.label_en, "Optimiste (Réformes & Croissance)")
                                : tri(locale, row.label_pt, row.label_en, "Pessimiste (Choc Extérieur / Inflation)")}
                          </td>
                          <td className="p-2 text-right font-bold tabular-nums">{row.gdp_growth_pct.toFixed(2)}%</td>
                          <td className="p-2 text-right tabular-nums">{row.inflation_pct.toFixed(2)}%</td>
                          <td className="p-2 text-right tabular-nums">{row.policy_rate_pct.toFixed(2)}%</td>
                          <td className="p-2 text-right tabular-nums">{row.public_debt_gdp_pct.toFixed(1)}%</td>
                          <td className="p-2 text-slate-600">{localizeFxPressure(row.fx_pressure)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card variant="panel" className="lg:col-span-5">
              <CardHeader
                title={tri(locale, "Índice de Oportunidade Sectorial", "Sector Opportunity Index", "Indice d'Opportunité Sectorielle")}
                description={tri(locale, "Nichos prioritários & incentivos governamentais (SADC / AIPEX)", "Priority niches & government incentives (SADC / AIPEX)", "Niches prioritaires & incitations gouvernementales (SADC / AIPEX)")}
              />
              <div className="space-y-2 text-xs">
                {(data?.sector_opportunities ?? []).slice(0, 5).map((so) => (
                  <div key={so.sector} className="rounded-lg border border-slate-200 p-2.5">
                    <div className="flex items-center justify-between">
                      <span className="font-bold uppercase text-[#0B2265]">{localizeProjectSector(so.sector, so.sector, locale)}</span>
                      <Badge variant="success">{tri(locale, "Score", "Score", "Score")} {so.opportunity_score}</Badge>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-600">{so.note}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      ) : null}

      {/* SUBTAB 2: POLICY SIMULATOR & TOP 10 REFORMS */}
      {subTab === "simulator" && sel ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-5">
              <CardHeader
                eyebrow={tri(locale, "Policy Simulator (Elasticidades Auditáveis)", "Policy Simulator (Auditable Elasticities)", "Simulateur de Politiques (Élasticités Auditables)")}
                title={`${tri(locale, "Simulador de Choques Económicos", "Economic Shock Simulator", "Simulateur de Chocs Économiques")}: ${countryLabel}`}
                description={tri(locale, "Teste políticas fiscais, monetárias e cambiais (ex.: cortar IVA de 14% para 10%).", "Test fiscal, monetary, and FX policies (e.g. cutting VAT from 14% to 10%).", "Testez des politiques fiscales, monétaires et de change (ex. : réduire la TVA de 14% à 10%).")}
              />
              <div className="space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <Input label={`${tri(locale, "IVA Simulado (%)", "Simulated VAT (%)", "TVA Simulée (%)")} [${tri(locale, "Actual", "Current", "Actuel")}: ${sel.vat_rate_pct}%]`} type="number" step="0.5" value={vatRate} onChange={(e) => setVatRate(e.target.value)} />
                  <Input label={`${tri(locale, "IRC Empresas (%)", "Corporate Tax (%)", "Impôt Sociétés (%)")} [${tri(locale, "Actual", "Current", "Actuel")}: ${sel.cit_rate_pct}%]`} type="number" step="0.5" value={citRate} onChange={(e) => setCitRate(e.target.value)} />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <Input label={tri(locale, "Choque Taxa BC (bps)", "Rate Shock (bps)", "Choc Taux BC (bps)")} type="number" step="25" value={rateDeltaBps} onChange={(e) => setRateDeltaBps(e.target.value)} />
                  <Input label={tri(locale, "Choque Câmbio (%)", "FX Shock (%)", "Choc Change (%)")} type="number" step="1" value={fxShockPct} onChange={(e) => setFxShockPct(e.target.value)} />
                  <Input label={tri(locale, "Tarifa Aduan. (pp)", "Import Tariff (pp)", "Tarif Douanier (pp)")} type="number" step="1" value={tariffDeltaPct} onChange={(e) => setTariffDeltaPct(e.target.value)} />
                </div>
                <div className="flex items-center justify-between pt-1">
                  <Link href="/academia?chapter=cap5_development_esg" className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#0B2265] underline">
                    <GraduationCap className="h-3.5 w-3.5 text-amber-600" /> {tri(locale, "Metodologia no Manual Academia", "Methodology in Academy Manual", "Méthodologie dans le Manuel Académie")}
                  </Link>
                  <Button size="sm" loading={simulating} onClick={() => void handleSimulate()}>
                    <Sliders className="h-3.5 w-3.5" /> {tri(locale, "Simular Política", "Simulate Policy", "Simuler la Politique")}
                  </Button>
                </div>
              </div>
            </Card>

            <Card variant="panel" className="lg:col-span-7">
              <CardHeader
                title={tri(locale, "Impacto Estimado no PIB, Arrecadação, Consumo & Inflação", "Estimated Impact on GDP, Tax Revenue, Consumption & Inflation", "Impact Estimé sur le PIB, Recettes Fiscales, Consommation & Inflation")}
                description={simResult ? simResult.methodology.model_name : tri(locale, "Clique em 'Simular Política' para calcular os impactos", "Click 'Simulate Policy' to calculate impacts", "Cliquez sur « Simuler la Politique » pour calculer les impacts")}
              />
              {!simResult ? (
                <div className="flex h-40 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-500">
                  <BarChart3 className="mb-2 h-8 w-8 text-[#0B2265]/40" />
                  {tri(locale, "Defina os parâmetros ao lado e clique em Simular Política.", "Set parameters on the left and click Simulate Policy.", "Définissez les paramètres à gauche et cliquez sur Simuler la Politique.")}
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Crescimento PIB", "GDP Growth", "Croissance PIB")}</p>
                      <p className="mt-0.5 text-base font-bold text-[#0B2265] tabular-nums">
                        {simResult.impacts.gdp_growth_after_pct.toFixed(2)}%
                      </p>
                      <p className={`text-[11px] font-semibold ${simResult.impacts.gdp_delta_pp >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                        {simResult.impacts.gdp_delta_pp >= 0 ? "+" : ""}
                        {simResult.impacts.gdp_delta_pp.toFixed(2)} pp ({simResult.impacts.gdp_usd_delta_billions >= 0 ? "+" : ""}{simResult.impacts.gdp_usd_delta_billions}B USD)
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Arrecadação Fiscal", "Tax Revenue", "Recettes Fiscales")}</p>
                      <p className="mt-0.5 text-base font-bold text-slate-900 tabular-nums">
                        {simResult.impacts.tax_revenue_change_pct >= 0 ? "+" : ""}
                        {simResult.impacts.tax_revenue_change_pct.toFixed(1)}%
                      </p>
                      <p className="text-[11px] text-slate-600">
                        {tri(locale, "Saldo", "Balance", "Solde")}: {simResult.impacts.fiscal_balance_after_gdp_pct.toFixed(2)}% {tri(locale, "PIB", "GDP", "PIB")}
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Consumo Privado", "Private Consumption", "Consommation Privée")}</p>
                      <p className="mt-0.5 text-base font-bold text-emerald-700 tabular-nums">
                        {simResult.impacts.household_consumption_delta_pct >= 0 ? "+" : ""}
                        {simResult.impacts.household_consumption_delta_pct.toFixed(2)}%
                      </p>
                      <p className="text-[11px] text-slate-600">{tri(locale, "Efeito rendimento disponível", "Disposable income effect", "Effet revenu disponible")}</p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Inflação Projectada", "Projected Inflation", "Inflation Projetée")}</p>
                      <p className="mt-0.5 text-base font-bold text-slate-900 tabular-nums">
                        {simResult.impacts.inflation_after_pct.toFixed(2)}%
                      </p>
                      <p className="text-[11px] text-slate-600">
                        Δ {simResult.impacts.inflation_delta_pp >= 0 ? "+" : ""}{simResult.impacts.inflation_delta_pp.toFixed(2)} pp
                      </p>
                    </div>
                  </div>
                  <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-3 text-[11px] text-slate-700">
                    <p className="font-bold text-amber-950">{tri(locale, "Equação & Transparência do Modelo:", "Model Equation & Transparency:", "Équation & Transparence du Modèle :")}</p>
                    <p className="mt-0.5 font-mono text-[10px] text-[#0B2265]">{simResult.methodology.equation_summary}</p>
                    <p className="mt-1">
                      {tri(locale, "Multiplicador Fiscal Aberto", "Open Fiscal Multiplier", "Multiplicateur Budgétaire Ouvert")}: <strong>{simResult.methodology.open_fiscal_multiplier}x</strong> ·
                      {tri(locale, "Propensão a Importar", "Import Propensity", "Propension à Importer")}: <strong>{(simResult.methodology.import_leakage_share * 100).toFixed(0)}%</strong> ·
                      {tri(locale, "Compensação Laffer (Formalização)", "Laffer Formalization Offset", "Compensation Laffer (Formalisation)")}: <strong>{(simResult.methodology.vat_formalization_offset * 100).toFixed(0)}%</strong>
                    </p>
                  </div>
                </div>
              )}
            </Card>
          </div>

          {/* Reform Prioritization Engine */}
          <Card variant="panel">
            <CardHeader
              eyebrow="Reform Prioritization Engine"
              title={`${tri(locale, "Top 10 Reformas Económicas Prioritárias", "Top 10 Priority Economic Reforms", "Top 10 Réformes Économiques Prioritaires")} (${countryLabel})`}
              description={tri(locale, "Ranking multicritério por impacto potencial no PIB real, custo orçamental e horizonte de execução", "Multi-criteria ranking by potential real GDP impact, fiscal cost, and execution horizon", "Classement multicritère selon l'impact potentiel sur le PIB réel, le coût budgétaire et l'horizon")}
            />
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2 text-center">#</th>
                    <th className="p-2 text-left">{tri(locale, "Reforma Estrutural", "Structural Reform", "Réforme Structurelle")}</th>
                    <th className="p-2 text-right">{tri(locale, "Impacto PIB", "GDP Impact", "Impact PIB")}</th>
                    <th className="p-2 text-left">{tri(locale, "Custo Fiscal", "Fiscal Cost", "Coût Budgétaire")}</th>
                    <th className="p-2 text-left">{tri(locale, "Prazo", "Horizon", "Horizon")}</th>
                    <th className="p-2 text-right">Score</th>
                  </tr>
                </thead>
                <tbody>
                  {(sel.top_reforms ?? []).map((rf) => {
                    const rfAny = rf as typeof rf & { title_en?: string; title_fr?: string };
                    return (
                    <tr key={rf.rank} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="p-2 text-center font-bold text-[#0B2265]">{rf.rank}</td>
                      <td className="p-2 font-medium text-slate-900">
                        {tri(locale, rf.title_pt, rfAny.title_en ?? rf.title_pt, rfAny.title_fr ?? rfAny.title_en ?? rf.title_pt)}
                      </td>
                      <td className="p-2 text-right font-bold text-emerald-700">+{rf.gdp_impact_pp.toFixed(2)} pp</td>
                      <td className="p-2 text-slate-600">{rf.fiscal_cost}</td>
                      <td className="p-2 text-slate-600">{localizeHorizon(rf.horizon)}</td>
                      <td className="p-2 text-right font-bold text-[#0B2265]">{rf.priority_score}</td>
                    </tr>
                  );
                  })}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      ) : null}

      {/* SUBTAB 3: REGULATORY INTELLIGENCE */}
      {subTab === "alerts" ? (
        <Card variant="panel">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <CardHeader
              eyebrow={tri(locale, "Módulo 10 · Inteligência Regulatória", "Module 10 · Regulatory Intelligence", "Module 10 · Veille Réglementaire")}
              title={tri(locale, "Monitor de Leis, Avisos BNA/CMC/SARB & Reformas Africanas", "African Laws, Central Bank Notices & Reforms Monitor", "Suivi des Lois, Avis Banques Centrales & Réformes Africaines")}
              description={tri(locale, "Alertas institucionais com citação obrigatória de fonte oficial", "Institutional alerts with mandatory official source citation", "Alertes institutionnelles avec citation obligatoire de la source officielle")}
            />
            <Button size="sm" onClick={() => setShowAlertModal(true)}>
              <Plus className="h-3.5 w-3.5" /> {tri(locale, "Publicar Alerta Oficial", "Publish Official Alert", "Publier une Alerte Officielle")}
            </Button>
          </div>
          <div className="space-y-2.5">
            {(data?.regulatory_alerts ?? []).map((al, i) => (
              <div key={al.id || i} className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant={al.impact_level === "high" ? "danger" : "info"}>{al.country_code}</Badge>
                    <span className="font-bold text-[#0B2265]">{tri(locale, al.title_pt, al.title_en, al.title_en)}</span>
                  </div>
                  <span className="text-[11px] text-slate-400">{al.published_date}</span>
                </div>
                <p className="mt-1.5 text-slate-700">{tri(locale, al.summary_pt, al.summary_en, al.summary_en)}</p>
                <p className="mt-1.5 text-[11px] text-slate-500">
                  {tri(locale, "Fonte Oficial", "Official Source", "Source Officielle")}: <strong>{al.source_name}</strong>
                </p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      {/* Modal Aplicar Macro AEO ao /ipo */}
      <Modal
        open={showIpoModal}
        onClose={() => setShowIpoModal(false)}
        title={tri(locale, `Injectar Parâmetros Macro AEO (${countryCode}) no Módulo /ipo`, `Inject AEO Macro Parameters (${countryCode}) into /ipo`, `Injecter les Paramètres Macro AEO (${countryCode}) dans /ipo`)}
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            {tri(locale, "Serão injectados no WACC/CAPM e nas premissas do mandato:", "Will be injected into WACC/CAPM and mandate assumptions:", "Seront injectés dans le CMPC/MEDAF et les hypothèses du mandat :")} <strong>CRP {sel?.country_risk_premium_pct}%</strong>,{" "}
            <strong>{tri(locale, "Inflação", "Inflation", "Inflation")} {sel?.inflation_pct}%</strong> {tri(locale, "e", "and", "et")} <strong>{tri(locale, "Crescimento PIB", "GDP Growth", "Croissance PIB")} {sel?.gdp_growth_pct}%</strong>.
          </p>
          <select
            value={targetMandateId}
            onChange={(e) => setTargetMandateId(e.target.value)}
            className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
          >
            {mandates.map((m) => (
              <option key={m.id} value={m.id}>
                {m.company_name} ({m.exchange_code} · {m.currency})
              </option>
            ))}
          </select>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowIpoModal(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button size="sm" loading={applyingIpo} onClick={() => void handleApplyMacro()}>{tri(locale, "Aplicar & Recalcular Valuation", "Apply & Recalculate Valuation", "Appliquer & Recalculer la Valorisation")}</Button>
          </div>
        </div>
      </Modal>

      {/* Modal Publicar Alerta Regulatório */}
      <Modal open={showAlertModal} onClose={() => setShowAlertModal(false)} title={tri(locale, `Novo Alerta Regulatório (${countryCode})`, `New Regulatory Alert (${countryCode})`, `Nouvelle Alerte Réglementaire (${countryCode})`)}>
        <div className="space-y-3 text-xs">
          <Input
            label={tri(locale, "Título do Aviso / Decreto / Norma", "Notice / Decree / Regulation Title", "Titre de l'Avis / Décret / Norme")}
            value={alertTitle}
            onChange={(e) => setAlertTitle(e.target.value)}
            placeholder={tri(locale, "Ex.: BNA reduz taxa directora em 50 bps", "E.g. Central Bank cuts policy rate by 50 bps", "Ex. : La Banque centrale réduit son taux directeur de 50 pb")}
          />
          <Input
            label={tri(locale, "Resumo do Impacto Económico", "Economic Impact Summary", "Résumé de l'Impact Économique")}
            value={alertSummary}
            onChange={(e) => setAlertSummary(e.target.value)}
            placeholder={tri(locale, "Impacto no crédito bancário e taxas de juro...", "Impact on bank lending and interest rates...", "Impact sur le crédit bancaire et les taux d'intérêt...")}
          />
          <div className="grid grid-cols-2 gap-2">
            <Input label={tri(locale, "Fonte Oficial", "Official Source", "Source Officielle")} value={alertSource} onChange={(e) => setAlertSource(e.target.value)} />
            <div className="flex flex-col gap-1">
              <label className="font-medium text-slate-700">{tri(locale, "Categoria", "Category", "Catégorie")}</label>
              <select value={alertCategory} onChange={(e) => setAlertCategory(e.target.value)} className="h-10 rounded-lg border border-slate-300 bg-white px-2">
                <option value="fiscal_monetary">{tri(locale, "Fiscal & Monetária", "Fiscal & Monetary", "Fiscale & Monétaire")}</option>
                <option value="capital_markets">{tri(locale, "Mercado de Capitais", "Capital Markets", "Marchés de Capitaux")}</option>
                <option value="trade_logistics">{tri(locale, "Comércio & Aduaneira", "Trade & Customs", "Commerce & Douanes")}</option>
                <option value="esg_governance">{tri(locale, "ESG & Governança", "ESG & Governance", "ESG & Gouvernance")}</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowAlertModal(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button size="sm" loading={savingAlert} onClick={() => void handlePublishAlert()}>{tri(locale, "Publicar Alerta", "Publish Alert", "Publier l'Alerte")}</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
