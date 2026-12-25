"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BookmarkCheck,
  Calculator,
  Database,
  FileDown,
  Layers,
  Plus,
  RefreshCw,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type {
  PortfolioBacktestResult,
  PortfolioHoldingInput,
  PortfolioOptimizationResult,
  SavedMarketPortfolio,
} from "@/lib/types/markets";

const LOCAL_STORAGE_PORTFOLIOS_KEY = "viabiliza_markets_local_portfolios_v1";

function loadLocalPortfolios(): SavedMarketPortfolio[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(LOCAL_STORAGE_PORTFOLIOS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveLocalPortfolios(items: SavedMarketPortfolio[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(LOCAL_STORAGE_PORTFOLIOS_KEY, JSON.stringify(items.slice(0, 20)));
  } catch {
    // ignorar falha de quota localStorage
  }
}

export function PortfolioMarkowitzPanel() {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [loading, setLoading] = useState(true);
  const [optimizing, setOptimizing] = useState(false);
  const [saving, setSaving] = useState(false);

  const [portfolioName, setPortfolioName] = useState("Carteira Institucional BODIVA + SADC");
  const [activePortfolioId, setActivePortfolioId] = useState<string | undefined>(undefined);
  const [objective, setObjective] = useState<"max_sharpe" | "min_variance" | "target_return">("max_sharpe");
  const [portfolioValueUsd, setPortfolioValueUsd] = useState<number>(1_000_000);
  const [rfPct, setRfPct] = useState<number>(12.0);
  const [targetReturnPct, setTargetReturnPct] = useState<number>(17.5);
  const [maxWeightPct, setMaxWeightPct] = useState<number>(45);
  const [maxStatePct, setMaxStatePct] = useState<number>(65);
  const [maxExitDays, setMaxExitDays] = useState<number>(45);
  const [fxUsdAoa, setFxUsdAoa] = useState<number>(920);

  const [holdings, setHoldings] = useState<PortfolioHoldingInput[]>([]);
  const [universe, setUniverse] = useState<Omit<PortfolioHoldingInput, "current_weight_pct">[]>([]);
  const [selectedAddCode, setSelectedAddCode] = useState<string>("");
  const [result, setResult] = useState<PortfolioOptimizationResult | null>(null);
  const [backtest, setBacktest] = useState<PortfolioBacktestResult | null>(null);
  const [exportingPdf, setExportingPdf] = useState(false);

  const [savedPortfolios, setSavedPortfolios] = useState<SavedMarketPortfolio[]>([]);
  const [migrationRequired, setMigrationRequired] = useState(false);

  const runOptimize = useCallback(
    async (
      customHoldings?: PortfolioHoldingInput[],
      customObj?: "max_sharpe" | "min_variance" | "target_return",
    ) => {
      const targetHoldings = customHoldings ?? holdings;
      if (targetHoldings.length < 2) {
        toast.error(
          tri(locale, "Adicione pelo menos 2 activos para optimizar.", "Add at least 2 assets to optimize.", "Ajoutez au moins 2 actifs."),
        );
        return;
      }
      setOptimizing(true);
      try {
        const res = await marketsApi.optimizePortfolio({
          holdings: targetHoldings,
          objective: customObj ?? objective,
          target_return_pct: (customObj ?? objective) === "target_return" ? targetReturnPct : undefined,
          portfolio_value_usd: portfolioValueUsd,
          rf_pct: rfPct,
          max_weight_pct: maxWeightPct,
          max_state_exposure_pct: maxStatePct,
          max_exit_days: maxExitDays,
          fx_usd_aoa: fxUsdAoa,
        });
        setResult(res);
        const optW = res.allocations.map((a) => a.optimal_weight_pct);
        const bt = await marketsApi.backtestPortfolio({
          holdings: targetHoldings,
          optimal_weights_pct: optW,
          months: 12,
        });
        setBacktest(bt);
      } catch (err) {
        toast.error(err instanceof Error ? err.message : t3("Erro na optimização", "Optimization error", "Erreur d'optimisation"));
      } finally {
        setOptimizing(false);
      }
    },
    [fxUsdAoa, holdings, locale, maxExitDays, maxStatePct, maxWeightPct, objective, portfolioValueUsd, rfPct, targetReturnPct],
  );

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [tpl, saved] = await Promise.all([marketsApi.getPortfolioTemplate(), marketsApi.listPortfolios()]);
      setFxUsdAoa(tpl.fx_usd_aoa || 920);
      const liveRf = typeof tpl.recommended_rf_pct === "number" && Number.isFinite(tpl.recommended_rf_pct)
        ? tpl.recommended_rf_pct
        : 12.0;
      setRfPct(liveRf);
      setHoldings(tpl.default_holdings || []);
      setUniverse(tpl.universe || []);
      if (tpl.universe?.length) {
        const unused = tpl.universe.find((u) => !tpl.default_holdings.some((h) => h.code === u.code));
        setSelectedAddCode(unused?.code || tpl.universe[0]!.code);
      }

      if (saved.migration_required) {
        setMigrationRequired(true);
        setSavedPortfolios(loadLocalPortfolios());
      } else {
        setMigrationRequired(false);
        setSavedPortfolios(saved.items || []);
      }

      if (tpl.default_holdings?.length >= 2) {
        const optRes = await marketsApi.optimizePortfolio({
          holdings: tpl.default_holdings,
          objective: "max_sharpe",
          portfolio_value_usd: 1_000_000,
          rf_pct: liveRf,
          max_weight_pct: 45,
          max_state_exposure_pct: 65,
          max_exit_days: 45,
          fx_usd_aoa: tpl.fx_usd_aoa || 920,
        });
        setResult(optRes);
        const btRes = await marketsApi.backtestPortfolio({
          holdings: tpl.default_holdings,
          optimal_weights_pct: optRes.allocations.map((a) => a.optimal_weight_pct),
          months: 12,
        });
        setBacktest(btRes);
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao inicializar Carteira", "Error loading Portfolio", "Erreur Portefeuille"));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  function addAssetFromUniverse() {
    if (!selectedAddCode) return;
    if (holdings.some((h) => h.code === selectedAddCode)) {
      toast.info(t3("Este activo já está na carteira.", "Asset already in portfolio.", "Actif déjà présent."));
      return;
    }
    const found = universe.find((u) => u.code === selectedAddCode);
    if (!found) return;
    setHoldings((prev) => [...prev, { ...found, current_weight_pct: 10 }]);
  }

  function removeAsset(code: string) {
    setHoldings((prev) => prev.filter((h) => h.code !== code));
  }

  function updateHoldingField(code: string, field: "current_weight_pct" | "expected_return_pct" | "volatility_pct", value: number) {
    setHoldings((prev) =>
      prev.map((h) => (h.code === code ? { ...h, [field]: Number.isFinite(value) ? value : 0 } : h)),
    );
  }

  async function handleSavePortfolio() {
    if (!portfolioName.trim()) return;
    setSaving(true);
    try {
      const res = await marketsApi.savePortfolio({
        id: activePortfolioId,
        name: portfolioName.trim(),
        objective,
        base_currency: "USD",
        target_value_usd: portfolioValueUsd,
        holdings,
        constraints: { maxWeightPct, maxStatePct, maxExitDays, rfPct },
        last_snapshot: result
          ? {
              objective: result.objective,
              optimal_portfolio: result.optimal_portfolio,
            }
          : {},
      });
      if (res.migration_required) {
        const localItem: SavedMarketPortfolio = {
          id: activePortfolioId || `local-${Date.now()}`,
          name: portfolioName.trim(),
          objective,
          base_currency: "USD",
          target_value_usd: portfolioValueUsd,
          holdings,
          constraints: { maxWeightPct, maxStatePct, maxExitDays, rfPct },
          updated_at: new Date().toISOString(),
        };
        const updated = [localItem, ...loadLocalPortfolios().filter((p) => p.id !== localItem.id)];
        saveLocalPortfolios(updated);
        setSavedPortfolios(updated);
        setActivePortfolioId(localItem.id);
        toast.info(
          t3(
            "Carteira guardada localmente (aplique SQL 070 para sincronização Supabase).",
            "Saved locally (apply SQL 070 for Supabase sync).",
            "Enregistré localement (appliquez SQL 070 pour Supabase).",
          ),
        );
      } else {
        setActivePortfolioId(res.item.id);
        const refreshed = await marketsApi.listPortfolios();
        setSavedPortfolios(refreshed.items || []);
        toast.success(t3("Carteira guardada com sucesso.", "Portfolio saved.", "Portefeuille enregistré."));
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao guardar carteira", "Error saving portfolio", "Erreur enregistrement"));
    } finally {
      setSaving(false);
    }
  }

  function loadSavedPortfolio(p: SavedMarketPortfolio) {
    setActivePortfolioId(p.id);
    setPortfolioName(p.name);
    setObjective(p.objective);
    setPortfolioValueUsd(p.target_value_usd || 1_000_000);
    setHoldings(p.holdings || []);
    const c = p.constraints as Record<string, unknown> | undefined;
    if (c) {
      if (typeof c.maxWeightPct === "number") setMaxWeightPct(c.maxWeightPct);
      if (typeof c.maxStatePct === "number") setMaxStatePct(c.maxStatePct);
      if (typeof c.maxExitDays === "number") setMaxExitDays(c.maxExitDays);
      if (typeof c.rfPct === "number") setRfPct(c.rfPct);
    }
    void runOptimize(p.holdings, p.objective);
  }

  async function handleDeleteSaved(p: SavedMarketPortfolio) {
    if (p.id.startsWith("local-")) {
      const next = loadLocalPortfolios().filter((x) => x.id !== p.id);
      saveLocalPortfolios(next);
      setSavedPortfolios(next);
      return;
    }
    try {
      await marketsApi.deletePortfolio(p.id);
      setSavedPortfolios((prev) => prev.filter((x) => x.id !== p.id));
      toast.success(t3("Carteira removida.", "Portfolio deleted.", "Portefeuille supprimé."));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao eliminar", "Delete error", "Erreur suppression"));
    }
  }

  async function handleExportPdf() {
    if (holdings.length < 2) return;
    setExportingPdf(true);
    try {
      const { blob, filename } = await marketsApi.exportPortfolioReportPdf({
        holdings,
        portfolio_name: portfolioName.trim() || "Carteira Institucional",
        objective,
        target_return_pct: objective === "target_return" ? targetReturnPct : undefined,
        portfolio_value_usd: portfolioValueUsd,
        rf_pct: rfPct,
        max_weight_pct: maxWeightPct,
        max_state_exposure_pct: maxStatePct,
        max_exit_days: maxExitDays,
        fx_usd_aoa: fxUsdAoa,
        language: locale,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "viabiliza_portfolio_markowitz_report.pdf";
      a.click();
      URL.revokeObjectURL(url);
      toast.success(t3("Relatório PDF da carteira exportado.", "Portfolio PDF report downloaded.", "Rapport PDF téléchargé."));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao gerar PDF", "PDF export error", "Erreur export PDF"));
    } finally {
      setExportingPdf(false);
    }
  }

  if (loading) {
    return <PageLoader layout="section" />;
  }

  const frontier = result?.efficient_frontier ?? [];
  const fW = 540;
  const fH = 210;
  const fPad = 28;
  const allVols = [
    ...frontier.map((p) => p.volatility_pct),
    result?.current_portfolio.volatility_pct ?? 10,
    result?.optimal_portfolio.volatility_pct ?? 10,
  ];
  const allRets = [
    ...frontier.map((p) => p.return_pct),
    result?.current_portfolio.gross_return_pct ?? 12,
    result?.optimal_portfolio.gross_return_pct ?? 15,
  ];
  const minV = Math.max(0, Math.min(...allVols) - 1.5);
  const maxV = Math.max(...allVols) + 1.5;
  const minR = Math.min(...allRets) - 1.5;
  const maxR = Math.max(...allRets) + 1.5;
  const fx = (v: number) => fPad + ((v - minV) / Math.max(maxV - minV, 0.5)) * (fW - fPad * 2);
  const fy = (r: number) => fH - fPad - ((r - minR) / Math.max(maxR - minR, 0.5)) * (fH - fPad * 2);
  const frontierPath = frontier
    .map((p, idx) => `${idx === 0 ? "M" : "L"}${fx(p.volatility_pct).toFixed(1)},${fy(p.return_pct).toFixed(1)}`)
    .join(" ");

  const opt = result?.optimal_portfolio;
  const cur = result?.current_portfolio;

  return (
    <div className="space-y-5">
      {migrationRequired ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <span>
            <Database className="mr-1.5 inline h-4 w-4" />
            {t3(
              "Optimização em memória 100% operacional; o histórico multi-carteira usa armazenamento local até executar SQL 070_markets_portfolios_and_research.sql.",
              "Optimization 100% active; saved portfolios use local storage until SQL 070 is executed.",
              "Optimisation active ; les portefeuilles enregistrés utilisent le stockage local jusqu'au SQL 070.",
            )}
          </span>
        </div>
      ) : null}

      {/* Gestão de Carteiras & Parâmetros */}
      <Card variant="panel">
        <CardHeader
          title={t3("Gestor Multi-Carteira & Optimizador de Markowitz (IAC Lei n.º 14/25)", "Multi-Portfolio Manager & Markowitz Optimizer (IAC Law 14/25)", "Gestionnaire Multi-Portefeuilles & Markowitz")}
          description={t3(
            "Combine acções BODIVA/JSE e títulos soberanos OTNR/OTME com fronteira eficiente (20 pts), bootstrap 100×, liquidez (dias para sair), VaR 99% e stress cambial bancário.",
            "Combine BODIVA/JSE equities & OTNR/OTME sovereign bonds with 20-pt frontier, 100× bootstrap, exit liquidity days, 99% VaR and bank FX stress.",
            "Combinez actions BODIVA/JSE et obligations OTNR/OTME avec frontière efficiente, bootstrap 100×, liquidité, VaR 99% et stress FX.",
          )}
          action={
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="outline" onClick={() => void handleExportPdf()} disabled={exportingPdf || holdings.length < 2}>
                <FileDown className="mr-1.5 h-3.5 w-3.5" />
                {exportingPdf ? t3("A gerar PDF...", "Exporting PDF...", "Export PDF...") : t3("Relatório PDF", "PDF Report", "Rapport PDF")}
              </Button>
              <Button size="sm" variant="outline" onClick={() => void handleSavePortfolio()} disabled={saving}>
                <BookmarkCheck className="mr-1.5 h-3.5 w-3.5" />
                {saving ? t3("A guardar...", "Saving...", "Enregistrement...") : t3("Guardar Carteira", "Save Portfolio", "Enregistrer")}
              </Button>
              <Button size="sm" onClick={() => void runOptimize()} disabled={optimizing}>
                {optimizing ? <RefreshCw className="mr-1.5 h-3.5 w-3.5 animate-spin" /> : <Calculator className="mr-1.5 h-3.5 w-3.5" />}
                {t3("Optimizar Markowitz", "Optimize Markowitz", "Optimiser Markowitz")}
              </Button>
            </div>
          }
        />

        {savedPortfolios.length > 0 ? (
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold uppercase text-slate-500">
              {t3("Carteiras Guardadas:", "Saved Portfolios:", "Portefeuilles :")}
            </span>
            {savedPortfolios.map((sp) => (
              <div
                key={sp.id}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs ${
                  activePortfolioId === sp.id ? "border-[#0B2265] bg-[#0B2265]/5 font-bold text-[#0B2265]" : "border-slate-200 bg-white text-slate-700"
                }`}
              >
                <button type="button" onClick={() => loadSavedPortfolio(sp)} className="hover:underline">
                  {sp.name}
                </button>
                <button
                  type="button"
                  onClick={() => void handleDeleteSaved(sp)}
                  className="text-slate-400 hover:text-rose-600"
                  aria-label="Delete"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        ) : null}

        <div className="grid gap-3 md:grid-cols-6">
          <div className="md:col-span-2">
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Nome da Carteira", "Portfolio Name", "Nom du Portefeuille")}</label>
            <input
              type="text"
              value={portfolioName}
              onChange={(e) => setPortfolioName(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Objectivo", "Objective", "Objectif")}</label>
            <select
              value={objective}
              onChange={(e) => setObjective(e.target.value as "max_sharpe" | "min_variance" | "target_return")}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs text-slate-800"
            >
              <option value="max_sharpe">{t3("Máximo Sharpe", "Max Sharpe", "Max Sharpe")}</option>
              <option value="min_variance">{t3("Mínima Variância", "Min Variance", "Variance Min")}</option>
              <option value="target_return">{t3("Retorno Alvo", "Target Return", "Rendement Cible")}</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Capital (USD)", "Capital (USD)", "Capital (USD)")}</label>
            <input
              type="number"
              min={10000}
              step={50000}
              value={portfolioValueUsd}
              onChange={(e) => setPortfolioValueUsd(Number(e.target.value) || 100000)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Máx. Exposição Estado %", "Max State Exp. %", "Exposition État Max %")}</label>
            <input
              type="number"
              min={10}
              max={100}
              value={maxStatePct}
              onChange={(e) => setMaxStatePct(Number(e.target.value) || 65)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Limite Saída (Dias)", "Max Exit (Days)", "Limite Sortie (Jours)")}</label>
            <input
              type="number"
              min={5}
              max={365}
              value={maxExitDays}
              onChange={(e) => setMaxExitDays(Number(e.target.value) || 45)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Taxa Livre de Risco (Rf %)", "Risk-Free Rate (Rf %)", "Taux Sans Risque %")}</label>
            <input
              type="number"
              step={0.5}
              value={rfPct}
              onChange={(e) => setRfPct(Number(e.target.value) || 0)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Teto Peso por Activo %", "Max Asset Weight %", "Poids Max par Actif %")}</label>
            <input
              type="number"
              min={15}
              max={95}
              value={maxWeightPct}
              onChange={(e) => setMaxWeightPct(Number(e.target.value) || 45)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
            />
          </div>
          {objective === "target_return" ? (
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Retorno Alvo (%)", "Target Return (%)", "Rendement Cible (%)")}</label>
              <input
                type="number"
                step={0.5}
                value={targetReturnPct}
                onChange={(e) => setTargetReturnPct(Number(e.target.value) || 16)}
                className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
              />
            </div>
          ) : null}
          <div className="flex items-end gap-2 sm:col-span-2">
            <select
              value={selectedAddCode}
              onChange={(e) => setSelectedAddCode(e.target.value)}
              className="h-9 flex-1 rounded-lg border border-slate-300 bg-white px-2 text-xs text-slate-800"
            >
              {universe.map((u) => (
                <option key={u.code} value={u.code}>
                  {u.code} — {u.name} ({u.exchange_code})
                </option>
              ))}
            </select>
            <Button size="sm" variant="outline" onClick={addAssetFromUniverse}>
              <Plus className="mr-1 h-3.5 w-3.5" />
              {t3("Adicionar", "Add", "Ajouter")}
            </Button>
          </div>
        </div>
      </Card>

      {/* KPIs + Fronteira Eficiente */}
      {result && opt && cur ? (
        <div className="grid gap-5 lg:grid-cols-12">
          <Card variant="panel" className="lg:col-span-7">
            <CardHeader
              title={t3("Fronteira Eficiente (20 Pontos) & Comparação Ótima", "20-Point Efficient Frontier & Optimal Comparison", "Frontière Efficiente & Comparaison")}
              description={`Rf = ${result.rf_pct.toFixed(1)}% · Bootstrap = ${result.bootstrap_runs}× · FX = ${result.fx_usd_aoa.toFixed(0)} AOA/USD`}
            />

            <div className="mb-4 grid gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <p className="text-slate-500">{t3("Retorno Bruto → Líquido IAC", "Gross → Net IAC Return", "Rendement Brut → Net IAC")}</p>
                <p className="mt-1 font-mono text-base font-extrabold text-[#0B2265]">
                  {opt.gross_return_pct.toFixed(1)}% → <span className="text-emerald-700">{opt.iac_lei_14_25.net_return_pct.toFixed(1)}%</span>
                </p>
                <p className="text-[10px] text-slate-500">IAC eff. {opt.iac_lei_14_25.effective_rate_pct.toFixed(1)}% (Lei 14/25)</p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <p className="text-slate-500">{t3("Sharpe & Volatilidade", "Sharpe & Volatility", "Sharpe & Volatilité")}</p>
                <p className="mt-1 font-mono text-base font-extrabold text-emerald-700">
                  {opt.sharpe_ratio.toFixed(2)} <span className="text-xs font-normal text-slate-500">(vs {cur.sharpe_ratio.toFixed(2)})</span>
                </p>
                <p className="text-[10px] text-slate-500">σ = {opt.volatility_pct.toFixed(1)}% ({t3("atual", "curr", "act.")} {cur.volatility_pct.toFixed(1)}%)</p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <p className="text-slate-500">{t3("VaR 99% (10d) & CVaR", "99% VaR (10d) & CVaR", "VaR 99% (10j) & CVaR")}</p>
                <p className="mt-1 font-mono text-base font-extrabold text-rose-700">
                  -{opt.risk_metrics.var_99_10d_pct.toFixed(2)}%
                </p>
                <p className="text-[10px] text-slate-500">
                  USD {opt.risk_metrics.var_99_10d_usd.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} · CVaR -{opt.risk_metrics.cvar_99_10d_pct.toFixed(1)}%
                </p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <p className="text-slate-500">{t3("Liquidez & Estado", "Liquidity & State", "Liquidité & État")}</p>
                <p className={`mt-1 font-mono text-base font-extrabold ${opt.liquidity.within_liquidity_limit ? "text-emerald-700" : "text-amber-600"}`}>
                  {opt.liquidity.weighted_exit_days}d / {opt.liquidity.bottleneck_exit_days}d
                </p>
                <p className="text-[10px] text-slate-500">
                  {t3("Estado:", "State:", "État:")} {opt.constraints_check.state_exposure_pct.toFixed(1)}% (
                  {opt.constraints_check.within_state_limit ? "OK" : t3("Alerta", "Alert", "Alerte")})
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3">
              <svg viewBox={`0 0 ${fW} ${fH}`} className="h-52 w-full">
                {[0.2, 0.5, 0.8].map((t) => (
                  <line
                    key={t}
                    x1={fPad}
                    y1={fPad + (fH - fPad * 2) * t}
                    x2={fW - fPad}
                    y2={fPad + (fH - fPad * 2) * t}
                    stroke="#e2e8f0"
                    strokeDasharray="3 3"
                  />
                ))}
                {frontierPath ? <path d={frontierPath} fill="none" stroke="#0B2265" strokeWidth="2.5" /> : null}
                {frontier.map((pt) => (
                  <circle
                    key={pt.point_index}
                    cx={fx(pt.volatility_pct)}
                    cy={fy(pt.return_pct)}
                    r={2.8}
                    fill="#3b82f6"
                  />
                ))}
                <circle cx={fx(cur.volatility_pct)} cy={fy(cur.gross_return_pct)} r={6} fill="#d97706" stroke="#ffffff" strokeWidth="1.5" />
                <text x={fx(cur.volatility_pct) + 8} y={fy(cur.gross_return_pct) + 3} fontSize="10" fontWeight="bold" fill="#b45309">
                  {t3("Atual", "Current", "Actuel")} ({cur.gross_return_pct.toFixed(1)}%)
                </text>

                <circle cx={fx(opt.volatility_pct)} cy={fy(opt.gross_return_pct)} r={7} fill="#059669" stroke="#ffffff" strokeWidth="2" />
                <text x={fx(opt.volatility_pct) + 9} y={fy(opt.gross_return_pct) - 4} fontSize="10.5" fontWeight="bold" fill="#047857">
                  {t3("Ótima", "Optimal", "Optimal")} ({opt.gross_return_pct.toFixed(1)}%)
                </text>

                <text x={fW / 2} y={fH - 5} textAnchor="middle" fontSize="9.5" fill="#64748b">
                  {t3("Volatilidade Anualizada (σ %)", "Annualized Volatility (σ %)", "Volatilité Annualisée (σ %)")}
                </text>
              </svg>
            </div>
          </Card>

          {/* Stress Cambial Bancário */}
          <Card variant="panel" className="lg:col-span-5">
            <CardHeader
              title={t3("Stress Cambial Bancário AOA/USD & Liquidez", "Bank AOA/USD FX Stress & Exit Liquidity", "Stress FX Bancaire & Liquidité")}
              description={t3(
                `Cobertura cambial USD-linked: ${opt.constraints_check.usd_linked_hedge_pct.toFixed(1)}% · Gargalo: ${opt.liquidity.bottleneck_asset_code}`,
                `USD-linked hedge: ${opt.constraints_check.usd_linked_hedge_pct.toFixed(1)}% · Bottleneck: ${opt.liquidity.bottleneck_asset_code}`,
                `Couverture USD : ${opt.constraints_check.usd_linked_hedge_pct.toFixed(1)}% · Goulot : ${opt.liquidity.bottleneck_asset_code}`,
              )}
            />

            <div className="space-y-2.5">
              {opt.fx_stress_bank.map((fxRow) => (
                <div
                  key={fxRow.shock_label}
                  className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs"
                >
                  <div>
                    <p className="font-bold text-[#0B2265]">{fxRow.shock_label}</p>
                    <p className="text-[11px] text-slate-500">
                      USD/AOA → <strong>{fxRow.projected_usd_aoa.toLocaleString(intlLocale)}</strong>
                    </p>
                  </div>
                  <div className="text-right font-mono">
                    <p className={`font-bold ${fxRow.portfolio_usd_change_pct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                      USD: {fxRow.portfolio_usd_change_pct >= 0 ? "+" : ""}
                      {fxRow.portfolio_usd_change_pct.toFixed(2)}%
                    </p>
                    <p className="text-[11px] text-slate-600">
                      AOA: {fxRow.portfolio_aoa_change_pct >= 0 ? "+" : ""}
                      {fxRow.portfolio_aoa_change_pct.toFixed(2)}%
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-4 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3 text-xs">
              <div className="flex items-center justify-between font-bold text-[#0B2265]">
                <span>
                  <Layers className="mr-1.5 inline h-3.5 w-3.5" />
                  {t3("Saída de Posição (20% Vol. Diário)", "Position Liquidation (20% Daily Vol.)", "Liquidation (20% Vol.)")}
                </span>
                <Badge variant={opt.liquidity.within_liquidity_limit ? "success" : "warning"}>
                  {opt.liquidity.bottleneck_exit_days}d / {opt.liquidity.max_exit_days_limit}d
                </Badge>
              </div>
              <div className="mt-2 space-y-1.5">
                {opt.liquidity.breakdown.map((b) => (
                  <div key={b.code} className="flex items-center justify-between text-[11px]">
                    <span className="font-mono font-semibold text-slate-700">{b.code} ({b.weight_pct.toFixed(1)}%)</span>
                    <span className="font-mono text-slate-600">
                      ${b.allocated_usd.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} →{" "}
                      <strong className={b.days_to_exit > maxExitDays ? "text-rose-600" : "text-emerald-700"}>
                        {b.days_to_exit}d
                      </strong>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </Card>
        </div>
      ) : null}

      {/* Tabela Editável + Bootstrap 100× */}
      <Card variant="panel">
        <CardHeader
          title={t3("Alocação Editável & Estabilidade Bootstrap (100 Simulações)", "Editable Holdings & 100-Run Bootstrap Stability", "Allocation Éditable & Stabilité Bootstrap")}
          description={t3(
            "Edite pesos atuais, retornos esperados e volatilidade; clique em 'Optimizar Markowitz' para recalcular pesos ideais e banda P10–P90.",
            "Edit current weights, expected returns & volatility; click 'Optimize Markowitz' to recompute optimal weights and P10–P90 bounds.",
            "Modifiez poids, rendements et volatilité ; cliquez 'Optimiser Markowitz' pour recalculer.",
          )}
        />

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                <th className="p-2.5 text-left">{t3("Activo", "Asset", "Actif")}</th>
                <th className="p-2.5 text-center">{t3("Classe / IAC", "Class / IAC", "Classe / IAC")}</th>
                <th className="p-2.5 text-right">{t3("Ret. %", "Ret. %", "Rend. %")}</th>
                <th className="p-2.5 text-right">{t3("Vol. %", "Vol. %", "Vol. %")}</th>
                <th className="p-2.5 text-right">{t3("Peso Atual %", "Curr Wt %", "Poids Act. %")}</th>
                <th className="p-2.5 text-right">{t3("Peso Ótimo %", "Opt Wt %", "Poids Opt. %")}</th>
                <th className="p-2.5 text-right">{t3("Banda P10–P90", "Bootstrap P10–P90", "Bande P10–P90")}</th>
                <th className="p-2.5 text-center">{t3("Acção", "Action", "Action")}</th>
              </tr>
            </thead>
            <tbody>
              {holdings.map((h) => {
                const st = result?.allocations.find((a) => a.code === h.code);
                return (
                  <tr key={h.code} className="border-b border-slate-100">
                    <td className="p-2">
                      <p className="font-mono font-bold text-[#0B2265]">{h.code}</p>
                      <p className="max-w-[180px] truncate text-[11px] text-slate-500">{h.name}</p>
                    </td>
                    <td className="p-2 text-center">
                      <Badge variant={h.asset_class === "bond" ? "info" : "default"}>
                        {h.asset_class === "bond"
                          ? t3("Obrigação", "Bond", "Obligation")
                          : h.asset_class === "fx_cash"
                            ? t3("Liquidez FX", "FX Cash", "Trésorerie FX")
                            : t3("Acção", "Equity", "Action")}
                      </Badge>
                      <p className="mt-0.5 text-[10px] text-slate-500">IAC {h.iac_exempt_eligible ? "10%" : "15%"}</p>
                    </td>
                    <td className="p-2 text-right">
                      <input
                        type="number"
                        step={0.5}
                        value={h.expected_return_pct}
                        onChange={(e) => updateHoldingField(h.code, "expected_return_pct", Number(e.target.value))}
                        className="h-7 w-16 rounded border border-slate-300 px-1.5 text-right font-mono text-xs"
                      />
                    </td>
                    <td className="p-2 text-right">
                      <input
                        type="number"
                        step={0.5}
                        value={h.volatility_pct}
                        onChange={(e) => updateHoldingField(h.code, "volatility_pct", Number(e.target.value))}
                        className="h-7 w-16 rounded border border-slate-300 px-1.5 text-right font-mono text-xs"
                      />
                    </td>
                    <td className="p-2 text-right">
                      <input
                        type="number"
                        step={1}
                        value={h.current_weight_pct}
                        onChange={(e) => updateHoldingField(h.code, "current_weight_pct", Number(e.target.value))}
                        className="h-7 w-16 rounded border border-slate-300 px-1.5 text-right font-mono text-xs"
                      />
                    </td>
                    <td className="p-2 text-right font-mono">
                      <span className="font-extrabold text-emerald-700">
                        {st ? `${st.optimal_weight_pct.toFixed(1)}%` : "—"}
                      </span>
                      {st ? (
                        <p className={`text-[10px] ${st.delta_weight_pp >= 0 ? "text-emerald-600" : "text-amber-600"}`}>
                          {st.delta_weight_pp >= 0 ? "+" : ""}
                          {st.delta_weight_pp.toFixed(1)} p.p.
                        </p>
                      ) : null}
                    </td>
                    <td className="p-2 text-right font-mono text-[11px] text-slate-600">
                      {st ? `${st.bootstrap_p10_pct.toFixed(0)}–${st.bootstrap_p90_pct.toFixed(0)}% (${st.inclusion_freq_pct.toFixed(0)}%)` : "—"}
                    </td>
                    <td className="p-2 text-center">
                      <button
                        type="button"
                        onClick={() => removeAsset(h.code)}
                        className="text-slate-400 hover:text-rose-600"
                        title={t3("Remover activo", "Remove asset", "Supprimer")}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <p className="mt-3 flex items-center gap-1.5 text-[11px] text-slate-500">
          <Activity className="h-3.5 w-3.5 text-[#0B2265]" />
          {t3(
            "Metodologia: Fronteira média-variância com restrição simplex limitada + IAC (Lei n.º 14/25) para apoio à decisão de tesouraria e fundos.",
            "Methodology: Bounded-simplex mean-variance frontier + Angolan IAC tax regime (Law 14/25) for institutional treasury decision support.",
            "Méthodologie : frontière moyenne-variance sous contraintes + régime fiscal IAC (Loi 14/25).",
          )}
          <ShieldAlert className="ml-2 h-3.5 w-3.5 text-amber-600" />
        </p>
      </Card>

      {/* Backtest 12M (Base 100): Ótima vs Atual vs Benchmark */}
      {backtest && backtest.series?.length >= 2 ? (
        <Card variant="panel">
          <CardHeader
            title={t3("Backtest Histórico Simulado 12M (Base 100 vs Benchmark IVBA-AO)", "12M Simulated Backtest (Base 100 vs IVBA-AO Benchmark)", "Backtest Simulé 12M (Base 100 vs Benchmark IVBA-AO)")}
            description={t3(
              `Retorno Ótima: +${backtest.summary.optimal_total_return_pct}% | Atual: +${backtest.summary.current_total_return_pct}% | Alpha: ${backtest.summary.alpha_vs_benchmark_pp >= 0 ? "+" : ""}${backtest.summary.alpha_vs_benchmark_pp} p.p. | Max Drawdown: -${backtest.summary.optimal_max_drawdown_pct}%`,
              `Optimal Return: +${backtest.summary.optimal_total_return_pct}% | Current: +${backtest.summary.current_total_return_pct}% | Alpha: ${backtest.summary.alpha_vs_benchmark_pp >= 0 ? "+" : ""}${backtest.summary.alpha_vs_benchmark_pp} pp | Max DD: -${backtest.summary.optimal_max_drawdown_pct}%`,
              `Rendement Optimal : +${backtest.summary.optimal_total_return_pct}% | Alpha : ${backtest.summary.alpha_vs_benchmark_pp >= 0 ? "+" : ""}${backtest.summary.alpha_vs_benchmark_pp} pp | Max DD : -${backtest.summary.optimal_max_drawdown_pct}%`,
            )}
          />
          {(() => {
            const btW = 680;
            const btH = 180;
            const btPad = 24;
            const s = backtest.series;
            const navs = s.flatMap((x) => [x.optimal_nav, x.current_nav, x.benchmark_nav]);
            const minN = Math.min(...navs) - 2;
            const maxN = Math.max(...navs) + 2;
            const bx = (i: number) => btPad + (i / Math.max(s.length - 1, 1)) * (btW - btPad * 2);
            const by = (v: number) => btH - btPad - ((v - minN) / Math.max(maxN - minN, 1)) * (btH - btPad * 2);
            const pOpt = s.map((x, i) => `${i === 0 ? "M" : "L"}${bx(i).toFixed(1)},${by(x.optimal_nav).toFixed(1)}`).join(" ");
            const pCur = s.map((x, i) => `${i === 0 ? "M" : "L"}${bx(i).toFixed(1)},${by(x.current_nav).toFixed(1)}`).join(" ");
            const pBm = s.map((x, i) => `${i === 0 ? "M" : "L"}${bx(i).toFixed(1)},${by(x.benchmark_nav).toFixed(1)}`).join(" ");
            return (
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-4 text-[11px] font-semibold">
                  <span className="text-emerald-700">● {t3("Carteira Ótima", "Optimal", "Optimal")} ({backtest.series[s.length - 1]?.optimal_nav.toFixed(1)})</span>
                  <span className="text-amber-700">● {t3("Carteira Atual", "Current", "Actuel")} ({backtest.series[s.length - 1]?.current_nav.toFixed(1)})</span>
                  <span className="text-slate-500">--- {backtest.benchmark_label} ({backtest.series[s.length - 1]?.benchmark_nav.toFixed(1)})</span>
                  <span className="ml-auto font-mono text-[#0B2265]">
                    {t3("Taxa de Sucesso:", "Win Rate:", "Taux Réussite:")} {backtest.summary.monthly_win_rate_pct}%
                  </span>
                </div>
                <svg viewBox={`0 0 ${btW} ${btH}`} className="h-44 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl">
                  <line x1={btPad} y1={by(100)} x2={btW - btPad} y2={by(100)} stroke="#cbd5e1" strokeDasharray="3 3" />
                  <g className="va-chart-draw">
                    <path d={pBm} fill="none" stroke="#64748b" strokeWidth="1.6" strokeDasharray="4 3" />
                    <path d={pCur} fill="none" stroke="#d97706" strokeWidth="2" />
                    <path d={pOpt} fill="none" stroke="#059669" strokeWidth="2.5" strokeLinecap="round" />
                  </g>
                  <circle
                    cx={bx(s.length - 1)}
                    cy={by(s[s.length - 1]!.optimal_nav)}
                    r="5"
                    fill="#059669"
                    opacity="0.45"
                    className="va-beacon-ring"
                  />
                  <circle
                    cx={bx(s.length - 1)}
                    cy={by(s[s.length - 1]!.optimal_nav)}
                    r="3.8"
                    fill="#059669"
                    stroke="#ffffff"
                    strokeWidth="1.5"
                  />
                </svg>
              </div>
            );
          })()}
        </Card>
      ) : null}
    </div>
  );
}
