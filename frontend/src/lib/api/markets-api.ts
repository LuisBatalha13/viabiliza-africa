import { apiBlob, apiBlobPost, apiRequest, apiUpload } from "@/lib/api/http-client";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  AeoOverviewResponse,
  AeoPolicySimulationResponse,
  AeoRegulatoryAlert,
  BodivaTradingCostResult,
  CompanyOhlcSeries,
  MarketAlertType,
  MarketChartHorizon,
  MarketCompanyDetailResponse,
  MarketPriceAlert,
  MarketResearchHubResponse,
  MarketResearchNote,
  MarketSessionSummaryResponse,
  MarketWatchlistItem,
  MarketsOverviewResponse,
  MorningCallEpisode,
  MorningCallEpisodeInput,
  MorningCallEpisodesResponse,
  NelsonSiegelYieldResponse,
  OrderBookDepthResponse,
  PortfolioBacktestResult,
  PortfolioHoldingInput,
  PortfolioOptimizationResult,
  PortfolioTemplateResponse,
  ProprietaryMarketIndex,
  PublicMarketCompanyProfileResponse,
  PublicMarketsSnapshotResponse,
  SavedMarketPortfolio,
  SectorBenchmarksResponse,
  SovereignCompareResponse,
} from "@/lib/types/markets";

export const marketsApi = {
  getPublicSnapshot(currency = "AOA", exchange = "ALL") {
    const qs = new URLSearchParams({ currency });
    if (exchange && exchange !== "ALL") qs.set("exchange", exchange);
    return apiRequest<PublicMarketsSnapshotResponse>(`/public/markets/snapshot?${qs.toString()}`, "GET");
  },

  getPublicCompany(ticker: string, currency = "AOA", horizon: MarketChartHorizon = "60S") {
    return apiRequest<PublicMarketCompanyProfileResponse>(
      `/public/markets/companies/${encodeURIComponent(ticker)}?currency=${encodeURIComponent(currency)}&horizon=${encodeURIComponent(horizon)}`,
      "GET",
    );
  },

  getPublicCompanyOhlcv(ticker: string, horizon: MarketChartHorizon = "MAX_IPO", currency = "AOA") {
    return apiRequest<{ ticker: string; ohlc_series: CompanyOhlcSeries }>(
      `/public/markets/companies/${encodeURIComponent(ticker)}/ohlcv?horizon=${encodeURIComponent(horizon)}&currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  getPublicIndices(horizon: MarketChartHorizon = "60S") {
    return apiRequest<{ horizon: string; indices: ProprietaryMarketIndex[] }>(
      `/public/markets/indices?horizon=${encodeURIComponent(horizon)}`,
      "GET",
    );
  },

  getPublicMethodology() {
    return apiRequest<import("@/lib/types/markets").IvabMethodologySpec>(
      "/public/markets/methodology",
      "GET",
    );
  },

  getMorningCallSnapshot() {
    return apiRequest<import("@/lib/types/markets").MorningCallSnapshot>(
      "/public/markets/morning-call",
      "GET",
    );
  },

  getCompanyOhlcv(ticker: string, horizon: MarketChartHorizon = "MAX_IPO", currency = "AOA") {
    return apiRequest<{ ticker: string; ohlc_series: CompanyOhlcSeries }>(
      `/markets/companies/${encodeURIComponent(ticker)}/ohlcv?horizon=${encodeURIComponent(horizon)}&currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  getIndices(horizon: MarketChartHorizon = "60S") {
    return apiRequest<{ horizon: string; indices: ProprietaryMarketIndex[] }>(
      `/markets/indices?horizon=${encodeURIComponent(horizon)}`,
      "GET",
    );
  },

  getOverview(params?: {
    exchange?: string;
    sector?: string;
    q?: string;
    currency?: string;
  }) {
    const qs = new URLSearchParams();
    if (params?.exchange && params.exchange !== "ALL") qs.set("exchange", params.exchange);
    if (params?.sector && params.sector !== "all") qs.set("sector", params.sector);
    if (params?.q) qs.set("q", params.q);
    if (params?.currency) qs.set("currency", params.currency);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<MarketsOverviewResponse>(`/markets/overview${suffix}`, "GET");
  },

  getCompanyDetail(ticker: string, currency = "USD") {
    return apiRequest<MarketCompanyDetailResponse>(
      `/markets/companies/${encodeURIComponent(ticker)}?currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  getSectorBenchmarks(sector?: string) {
    const q = sector ? `?sector=${encodeURIComponent(sector)}` : "";
    return apiRequest<SectorBenchmarksResponse>(`/markets/sector-benchmarks${q}`, "GET");
  },

  syncLiveQuotes() {
    return apiRequest<{
      synced_count: number;
      synced_tickers: string[];
      errors_count: number;
      message: string;
    }>("/markets/sync", "POST");
  },

  importBodivaBulletin(file: File) {
    const fd = new FormData();
    fd.append("file", file);
    return apiUpload<{
      updated_count: number;
      updated_tickers: string[];
      filename: string;
    }>("/markets/import-bodiva-bulletin", fd);
  },

  applyPeersToIpoMandate(
    mandateId: string,
    payload: {
      tickers: string[];
      sovereign_instrument_code?: string;
      apply_sector_beta?: boolean;
    },
  ) {
    return apiRequest<{
      mandate: IpoMandate;
      imported_peers_count: number;
      applied_risk_free_pct: number | null;
      applied_beta: number | null;
    }>(`/markets/ipo-mandates/${mandateId}/apply-peers`, "POST", payload);
  },

  getAeoOverview(country = "AO", region?: string) {
    const qs = new URLSearchParams({ country });
    if (region && region !== "ALL") qs.set("region", region);
    return apiRequest<AeoOverviewResponse>(`/markets/aeo/overview?${qs.toString()}`, "GET");
  },

  syncAeoWorldBank() {
    return apiRequest<{
      synced_countries: number;
      indicators_updated: number;
      message: string;
    }>("/markets/aeo/sync", "POST");
  },

  simulateAeoPolicy(payload: {
    country_code: string;
    new_vat_rate_pct?: number;
    new_cit_rate_pct?: number;
    policy_rate_delta_bps?: number;
    fx_depreciation_pct?: number;
    import_tariff_delta_pct?: number;
  }) {
    return apiRequest<AeoPolicySimulationResponse>("/markets/aeo/simulate", "POST", payload);
  },

  createAeoAlert(payload: {
    country_code: string;
    category: string;
    impact_level: "high" | "medium" | "low";
    title_pt: string;
    summary_pt: string;
    source_name: string;
    source_url?: string;
  }) {
    return apiRequest<AeoRegulatoryAlert>("/markets/aeo/alerts", "POST", payload);
  },

  downloadAeoOutlookPdf(country = "AO", language = "pt") {
    return apiBlob(`/markets/aeo/outlook-pdf?country=${encodeURIComponent(country)}&language=${encodeURIComponent(language)}`);
  },

  applyAeoMacroToIpo(mandateId: string, countryCode: string) {
    return apiRequest<{
      mandate: IpoMandate;
      applied_country: string;
      applied_crp_pct: number;
      applied_inflation_pct: number;
      applied_gdp_growth_pct: number;
    }>(`/markets/aeo/apply-to-ipo/${mandateId}`, "POST", { country_code: countryCode });
  },

  // Sprint 3: Watchlist, Alertas Pós-Fecho, Comparador OT-NR & Calculadora BODIVA
  getWatchlist() {
    return apiRequest<{ items: MarketWatchlistItem[]; migration_required?: boolean }>("/markets/watchlist", "GET");
  },

  addToWatchlist(ticker: string, notes?: string) {
    return apiRequest<{ item: MarketWatchlistItem }>("/markets/watchlist", "POST", { ticker, notes });
  },

  removeFromWatchlist(ticker: string) {
    return apiRequest<{ deleted: boolean; ticker: string }>(
      `/markets/watchlist/${encodeURIComponent(ticker)}`,
      "DELETE",
    );
  },

  listAlerts() {
    return apiRequest<{ items: MarketPriceAlert[]; quota_limit: number; migration_required?: boolean }>(
      "/markets/alerts",
      "GET",
    );
  },

  createAlert(payload: { target_code: string; alert_type: MarketAlertType; threshold_value: number }) {
    return apiRequest<{ item: MarketPriceAlert; quota_limit: number }>("/markets/alerts", "POST", payload);
  },

  deleteAlert(alertId: string) {
    return apiRequest<{ deleted: boolean }>(`/markets/alerts/${alertId}`, "DELETE");
  },

  evaluateAlerts() {
    return apiRequest<{
      migration_required?: boolean;
      checked_count: number;
      triggered_count: number;
      triggered: Array<{
        alert_id: string;
        target_code: string;
        alert_type: string;
        threshold_value: number;
        observed_value: number | null;
        message: string;
      }>;
    }>("/markets/alerts/evaluate", "POST");
  },

  compareSovereign(codes: string[], aoaInflationPct = 18.5) {
    return apiRequest<SovereignCompareResponse>("/markets/sovereign/compare", "POST", {
      codes,
      aoa_inflation_pct: aoaInflationPct,
    });
  },

  exportSovereignComparePdf(codes: string[], aoaInflationPct = 18.5, language = "pt") {
    return apiBlobPost("/markets/sovereign/compare-pdf", {
      codes,
      aoa_inflation_pct: aoaInflationPct,
      language,
    });
  },

  calculateBodivaCosts(payload: {
    gross_amount_aoa: number;
    instrument_type: "equities" | "bonds" | "treasury_bills";
    brokerage_fee_pct?: number;
    hold_bond_years?: number;
  }) {
    return apiRequest<BodivaTradingCostResult>("/markets/bodiva-cost-calculator", "POST", payload);
  },

  // Sprint 4: Curva Nelson-Siegel, Resumo da Sessão, Profundidade EOD & CSV
  getNelsonSiegelCurve(country = "AO", currency = "AOA") {
    return apiRequest<NelsonSiegelYieldResponse>(
      `/markets/yield-curve/nelson-siegel?country=${encodeURIComponent(country)}&currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  getSessionSummary(exchange = "ALL", currency = "AOA") {
    return apiRequest<MarketSessionSummaryResponse>(
      `/markets/session-summary?exchange=${encodeURIComponent(exchange)}&currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  getOrderBook(ticker: string, currency = "AOA") {
    return apiRequest<OrderBookDepthResponse>(
      `/markets/order-book/${encodeURIComponent(ticker)}?currency=${encodeURIComponent(currency)}`,
      "GET",
    );
  },

  exportCompanyOhlcvCsv(ticker: string, currency = "AOA", horizon: MarketChartHorizon = "MAX_IPO") {
    return apiBlob(
      `/markets/export/ohlcv/${encodeURIComponent(ticker)}.csv?currency=${encodeURIComponent(currency)}&horizon=${encodeURIComponent(horizon)}`,
    );
  },

  exportSessionCsv(exchange = "ALL", currency = "AOA") {
    return apiBlob(
      `/markets/export/session.csv?exchange=${encodeURIComponent(exchange)}&currency=${encodeURIComponent(currency)}`,
    );
  },

  // Sprint 5: Multi-Carteira, Optimizador Markowitz, IAC Lei 14/25 & Stress FX
  getPortfolioTemplate() {
    return apiRequest<PortfolioTemplateResponse>("/markets/portfolio/template", "GET");
  },

  optimizePortfolio(payload: {
    holdings?: PortfolioHoldingInput[];
    objective?: "max_sharpe" | "min_variance" | "target_return";
    target_return_pct?: number;
    portfolio_value_usd?: number;
    rf_pct?: number;
    max_weight_pct?: number;
    max_state_exposure_pct?: number;
    max_exit_days?: number;
    fx_usd_aoa?: number;
  }) {
    return apiRequest<PortfolioOptimizationResult>("/markets/portfolio/optimize", "POST", payload);
  },

  listPortfolios() {
    return apiRequest<{ items: SavedMarketPortfolio[]; migration_required: boolean }>("/markets/portfolios", "GET");
  },

  savePortfolio(payload: {
    id?: string;
    name: string;
    objective: "max_sharpe" | "min_variance" | "target_return";
    base_currency?: string;
    target_value_usd: number;
    holdings: PortfolioHoldingInput[];
    constraints?: Record<string, unknown>;
    last_snapshot?: Record<string, unknown>;
  }) {
    return apiRequest<{ item: SavedMarketPortfolio; migration_required: boolean }>("/markets/portfolios", "POST", payload);
  },

  deletePortfolio(id: string) {
    return apiRequest<{ deleted: boolean; migration_required: boolean }>(
      `/markets/portfolios/${encodeURIComponent(id)}`,
      "DELETE",
    );
  },

  // Sprint 6: Backtest 12M, Relatório PDF Markowitz & Centro de Research
  backtestPortfolio(payload: {
    holdings: PortfolioHoldingInput[];
    optimal_weights_pct?: number[];
    months?: number;
  }) {
    return apiRequest<PortfolioBacktestResult>("/markets/portfolio/backtest", "POST", payload);
  },

  exportPortfolioReportPdf(payload: {
    holdings: PortfolioHoldingInput[];
    portfolio_name: string;
    objective: "max_sharpe" | "min_variance" | "target_return";
    target_return_pct?: number;
    portfolio_value_usd: number;
    rf_pct: number;
    max_weight_pct: number;
    max_state_exposure_pct: number;
    max_exit_days: number;
    fx_usd_aoa: number;
    language?: string;
  }) {
    return apiBlobPost("/markets/portfolio/report-pdf", payload);
  },

  getResearchHub(params?: { category?: string; exchange?: string; ticker?: string; q?: string }) {
    const qs = new URLSearchParams();
    if (params?.category && params.category !== "all") qs.set("category", params.category);
    if (params?.exchange && params.exchange !== "ALL") qs.set("exchange", params.exchange);
    if (params?.ticker) qs.set("ticker", params.ticker);
    if (params?.q) qs.set("q", params.q);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<MarketResearchHubResponse>(`/markets/research/hub${suffix}`, "GET");
  },

  saveResearchNote(payload: {
    id?: string;
    ticker: string;
    stance: "bullish" | "neutral" | "bearish";
    target_price?: number | null;
    title: string;
    thesis_body: string;
  }) {
    return apiRequest<{ item: MarketResearchNote; migration_required: boolean }>("/markets/research/notes", "POST", payload);
  },

  deleteResearchNote(id: string) {
    return apiRequest<{ deleted: boolean; migration_required: boolean }>(
      `/markets/research/notes/${encodeURIComponent(id)}`,
      "DELETE",
    );
  },

  // Morning Call Original — Episódios Gravados (migração 077)
  getMorningCallEpisodes(limit = 24) {
    return apiRequest<MorningCallEpisodesResponse>(
      `/public/markets/morning-call/episodes?limit=${encodeURIComponent(String(limit))}`,
      "GET",
    );
  },

  adminListMorningCallEpisodes() {
    return apiRequest<MorningCallEpisodesResponse>(
      "/markets/admin/morning-call/episodes",
      "GET",
    );
  },

  adminCreateMorningCallEpisode(payload: MorningCallEpisodeInput) {
    return apiRequest<{ item: MorningCallEpisode; migration_required: boolean }>(
      "/markets/admin/morning-call/episodes",
      "POST",
      payload,
    );
  },

  adminUpdateMorningCallEpisode(id: string, payload: Partial<MorningCallEpisodeInput>) {
    return apiRequest<{ item: MorningCallEpisode; migration_required: boolean }>(
      `/markets/admin/morning-call/episodes/${encodeURIComponent(id)}`,
      "PATCH",
      payload,
    );
  },

  adminDeleteMorningCallEpisode(id: string) {
    return apiRequest<{ deleted: boolean; migration_required: boolean }>(
      `/markets/admin/morning-call/episodes/${encodeURIComponent(id)}`,
      "DELETE",
    );
  },
};
