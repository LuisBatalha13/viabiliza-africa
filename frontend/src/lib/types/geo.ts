export interface AfricaPort {
  code: string;
  name: string;
  country: string;
  lat: number;
  lng: number;
}

export interface AfricaCorridor {
  code: string;
  name_pt: string;
  name_en: string;
  countries: string[];
  mode: string;
  color: string;
  points: [number, number][];
}

export interface AfricaCountryHub {
  name_pt: string;
  region: string;
  center: [number, number];
  zoom: number;
  markets: Array<[string, number, number]>;
}

export interface GeoNearestCorridor {
  code: string;
  name_pt: string;
  name_en?: string;
  name_fr?: string;
  mode?: string;
  distance_km: number | null;
  band: string;
  band_label_pt?: string;
  band_label_en?: string;
  band_label_fr?: string;
  corridor_score?: number;
}

export interface GeoSiteTelemetry {
  latitude: number;
  longitude: number;
  country: string;
  nearest_market: string;
  distance_to_market_km: number;
  avg_transport_time_hours: number;
  nearest_port: {
    code: string;
    name: string;
    country: string;
    lat: number;
    lng: number;
    geodesic_km: number;
    road_distance_km: number;
    road_hours: number;
  };
  nearest_corridor: GeoNearestCorridor;
  distance_to_power_grid_km: number | null;
  power_facility_name?: string | null;
  distance_to_water_km: number | null;
  water_source_name?: string | null;
  distance_to_road_km: number | null;
  distance_to_railway_km: number | null;
  has_power_near: boolean;
  has_water_near: boolean;
  has_road_near: boolean;
  telemetry_sources: string[];
  osm_live_verified: boolean;
  osrm_live_verified: boolean;
  recommendations: string[];
  measured_at: string;
}

export interface GeoSynergyMatch {
  project_id: string;
  project_name: string;
  sector: string;
  country: string;
  status: string;
  investment_usd: number;
  distance_km: number;
  synergy_type: "complementary_value_chain" | "same_sector_cluster";
  synergy_reason: string;
}

export interface GeoPortfolioProject {
  id: string;
  name: string;
  company_name: string;
  country: string;
  province?: string | null;
  municipality?: string | null;
  sector: string;
  status: string;
  vim_stage: string;
  currency: string;
  investment_amount: number;
  investment_usd: number;
  latitude: number;
  longitude: number;
  geocode_source?: string | null;
  nearest_corridor: GeoNearestCorridor;
  geo_telemetry?: GeoSiteTelemetry | null;
}

export interface GeoPortfolioResponse {
  summary: {
    total_projects: number;
    mapped_projects: number;
    countries_active: number;
    total_investment_usd: number;
  };
  by_country: Array<{
    country: string;
    projects_count: number;
    mapped_count: number;
    total_investment_usd: number;
  }>;
  by_sector: Record<string, number>;
  by_corridor: Array<{
    corridor_code: string;
    corridor_name: string;
    projects_within_150km: number;
    total_investment_usd: number;
  }>;
  projects: GeoPortfolioProject[];
  countries_catalog: Record<string, AfricaCountryHub>;
  ports: AfricaPort[];
  corridors: AfricaCorridor[];
}

export interface GeoSynergySimulationResponse {
  suitability_score: number;
  target_sector: string;
  radius_km: number;
  telemetry: GeoSiteTelemetry;
  synergies: GeoSynergyMatch[];
  summary: GeoPortfolioResponse["summary"];
}
