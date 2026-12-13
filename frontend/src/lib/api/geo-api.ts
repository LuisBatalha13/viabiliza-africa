import { apiRequest } from "@/lib/api/http-client";
import type {
  AfricaCorridor,
  AfricaCountryHub,
  AfricaPort,
  GeoPortfolioResponse,
  GeoSiteTelemetry,
  GeoSynergyMatch,
  GeoSynergySimulationResponse,
} from "@/lib/types/geo";

export const geoApi = {
  getCatalog() {
    return apiRequest<{
      countries: Record<string, AfricaCountryHub>;
      ports: AfricaPort[];
      corridors: AfricaCorridor[];
    }>("/geo/catalog", "GET");
  },

  measureTelemetry(payload: {
    latitude: number;
    longitude: number;
    country: string;
    sector?: string;
    radius_km?: number;
    include_live_osm?: boolean;
  }) {
    return apiRequest<GeoSiteTelemetry & { synergies: GeoSynergyMatch[] }>(
      "/geo/telemetry",
      "POST",
      payload,
    );
  },

  getPortfolio() {
    return apiRequest<GeoPortfolioResponse>("/geo/portfolio", "GET");
  },

  simulateSynergies(payload: {
    latitude: number;
    longitude: number;
    country: string;
    sector: string;
    radius_km?: number;
    include_live_osm?: boolean;
  }) {
    return apiRequest<GeoSynergySimulationResponse>("/geo/synergies", "POST", payload);
  },
};
