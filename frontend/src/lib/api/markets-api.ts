import { apiRequest, apiUpload } from "@/lib/api/http-client";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  MarketCompanyDetailResponse,
  MarketsOverviewResponse,
  SectorBenchmarksResponse,
} from "@/lib/types/markets";

export const marketsApi = {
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
};
