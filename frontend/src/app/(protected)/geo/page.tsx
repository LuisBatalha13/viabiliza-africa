"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Activity, Anchor, Compass, Factory, Globe2, Layers, MapPin, Navigation, RefreshCw, Route, SlidersHorizontal } from "lucide-react";

import { AfricaInteractiveMap } from "@/components/geo/africa-interactive-map";
import { useI18n } from "@/components/providers/locale-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { tri } from "@/i18n/tri";
import { localizeCountry, localizeProjectSector } from "@/lib/i18n/project-labels";
import { geoApi } from "@/lib/api/geo-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  GeoPortfolioProject,
  GeoPortfolioResponse,
  GeoSynergySimulationResponse,
} from "@/lib/types/geo";

const SECTOR_OPTIONS = [
  { value: "energy", pt: "Central Eléctrica / Energia Solar", en: "Power Plant / Solar Energy", fr: "Centrale Électrique / Solaire" },
  { value: "manufacturing", pt: "Indústria Transformadora", en: "Manufacturing Industry", fr: "Industrie Manufacturière" },
  { value: "agriculture", pt: "Agricultura / Agro-Indústria", en: "Agriculture & Agribusiness", fr: "Agriculture & Agro-industrie" },
  { value: "agroindustry", pt: "Agroindústria & Transformação", en: "Agro-Processing", fr: "Agro-transformation" },
  { value: "transport", pt: "Logística, Transportes & Porto Seco", en: "Logistics, Transport & Dry Port", fr: "Logistique, Transports & Port Sec" },
  { value: "mining", pt: "Mineração & Minerais Críticos", en: "Mining & Critical Minerals", fr: "Mines & Minéraux Critiques" },
  { value: "water_sanitation", pt: "Água & Saneamento", en: "Water & Sanitation", fr: "Eau & Assainissement" },
  { value: "technology", pt: "Fintech / Infraestrutura Digital", en: "Fintech & Digital Infrastructure", fr: "Fintech & Infrastructure Numérique" },
  { value: "tourism", pt: "Turismo & Hotelaria", en: "Tourism & Hospitality", fr: "Tourisme & Hôtellerie" },
  { value: "services", pt: "Serviços Empresariais", en: "Business Services", fr: "Services aux Entreprises" },
];

const RADIUS_OPTIONS = [25, 50, 100, 150];

function formatUsd(amount: number): string {
  if (!Number.isFinite(amount)) return "$0";
  if (amount >= 1_000_000_000) return `$${(amount / 1_000_000_000).toFixed(2)}B`;
  if (amount >= 1_000_000) return `$${(amount / 1_000_000).toFixed(2)}M`;
  if (amount >= 1_000) return `$${(amount / 1_000).toFixed(0)}k`;
  return `$${amount.toFixed(0)}`;
}

export default function GeoIntelligencePage() {
  const { locale, intlLocale } = useI18n();
  const [portfolio, setPortfolio] = useState<GeoPortfolioResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedCountry, setSelectedCountry] = useState<string>("ALL");
  const [mapCenter, setMapCenter] = useState<[number, number]>([-6.5, 21.0]);
  const [mapZoom, setMapZoom] = useState<number>(4);
  const [candidatePoint, setCandidatePoint] = useState<{ lat: number; lng: number } | null>({
    lat: -12.35,
    lng: 13.55,
  });
  const [targetSector, setTargetSector] = useState<string>("manufacturing");
  const [radiusKm, setRadiusKm] = useState<number>(100);
  const [simulating, setSimulating] = useState(false);
  const [simulation, setSimulation] = useState<GeoSynergySimulationResponse | null>(null);
  const [focusedProject, setFocusedProject] = useState<GeoPortfolioProject | null>(null);

  const loadPortfolio = useCallback(async () => {
    setLoading(true);
    try {
      const data = await geoApi.getPortfolio();
      setPortfolio(data);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao carregar Geo-Intelligence", "Failed to load Geo-Intelligence", "Échec du chargement de Geo-Intelligence"),
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPortfolio();
  }, [loadPortfolio]);

  const sortedCountries = useMemo(() => {
    if (!portfolio) return [];
    return Object.entries(portfolio.countries_catalog).sort((a, b) =>
      localizeCountry(a[0], a[1].name_pt, locale).localeCompare(
        localizeCountry(b[0], b[1].name_pt, locale),
        intlLocale,
      ),
    );
  }, [portfolio, locale, intlLocale]);

  const filteredProjects = useMemo(() => {
    if (!portfolio) return [];
    if (selectedCountry === "ALL") return portfolio.projects;
    return portfolio.projects.filter((p) => p.country.toUpperCase() === selectedCountry);
  }, [portfolio, selectedCountry]);

  const optimalCorridorCount = useMemo(() => {
    return filteredProjects.filter(
      (p) =>
        p.nearest_corridor?.distance_km != null &&
        p.nearest_corridor.distance_km <= 100,
    ).length;
  }, [filteredProjects]);

  const runSimulation = useCallback(
    async (lat: number, lng: number, countryCode: string, sector: string, radius: number) => {
      setSimulating(true);
      try {
        const res = await geoApi.simulateSynergies({
          latitude: lat,
          longitude: lng,
          country: countryCode === "ALL" ? "AO" : countryCode,
          sector,
          radius_km: radius,
          include_live_osm: true,
        });
        setSimulation(res);
      } catch (error) {
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(
                locale,
                "Erro ao simular localização",
                "Error simulating location",
                "Erreur lors de la simulation géographique",
              ),
        );
      } finally {
        setSimulating(false);
      }
    },
    [locale],
  );

  function handleCountryChange(code: string) {
    setSelectedCountry(code);
    setFocusedProject(null);
    if (code === "ALL") {
      setMapCenter([-6.5, 21.0]);
      setMapZoom(4);
      return;
    }
    const hub = portfolio?.countries_catalog[code];
    if (hub) {
      setMapCenter(hub.center);
      setMapZoom(hub.zoom || 6);
      setCandidatePoint({ lat: hub.center[0], lng: hub.center[1] });
    }
  }

  function handleMapClick(lat: number, lng: number) {
    setCandidatePoint({ lat, lng });
    setFocusedProject(null);
    const activeCountry =
      selectedCountry === "ALL"
        ? simulation?.telemetry?.country || "AO"
        : selectedCountry;
    void runSimulation(lat, lng, activeCountry, targetSector, radiusKm);
  }

  if (loading && !portfolio) {
    return (
      <PageLoader
        message={tri(
          locale,
          "A carregar mapa continental e corredores logísticos africanos...",
          "Loading continental Africa map & logistics corridors...",
          "Chargement de la carte africaine et des corridors logistiques...",
        )}
      />
    );
  }

  return (
    <div className="space-y-6">
      <header className="va-obsidian-hero flex flex-wrap items-start justify-between gap-4 p-5">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-display text-lg font-extrabold tracking-[-0.03em] text-white">VIABILIZA+</span>
            <span className="inline-flex items-center gap-1.5 border-l border-white/15 pl-3 font-display text-[10px] font-semibold uppercase tracking-[0.16em] text-[#B4BEB9]">
              <Globe2 className="h-3.5 w-3.5 text-white/80" />
              GEO-INTELLIGENCE · PAN-AFRICAN SPATIAL HUB
            </span>
          </div>
          <h1 className="font-display text-2xl font-bold tracking-[-0.02em] text-white">
            {tri(
              locale,
              "Georreferenciamento, Corredores & Clusters em África",
              "Georeferencing, Corridors & Industrial Clusters in Africa",
              "Géoréférencement, Corridors & Pôles Industriels en Afrique",
            )}
          </h1>
          <p className="max-w-3xl text-xs leading-relaxed text-[#B4BEB9] sm:text-sm">
            {tri(
              locale,
              "Mapeamento em tempo real de projectos nos 29 países cobertos pela plataforma, telemetria real de infraestruturas (OSRM + OpenStreetMap) e análise de sinergias complementares (Central Eléctrica, Indústria, Agronegócio e Logística) ao longo dos 12 corredores estratégicos africanos.",
              "Real-time mapping across 29 African countries, live infrastructure telemetry (OSRM + OpenStreetMap), and complementary cluster detection (Power Plant, Industry, Agribusiness & Logistics) along 12 strategic African corridors.",
              "Cartographie en temps réel dans 29 pays africains, télémétrie d'infrastructures (OSRM + OpenStreetMap) et synergies complémentaires le long de 12 corridors stratégiques.",
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label={tri(locale, "Seleccionar país africano", "Select African country", "Sélectionner un pays africain")}
            value={selectedCountry}
            onChange={(e) => handleCountryChange(e.target.value)}
            className="h-10 rounded-xl border border-white/[0.14] bg-white/[0.08] px-3 text-xs font-semibold text-white backdrop-blur-md focus:border-[#047857] focus:outline-none [&>option]:text-[#111312]"
          >
            <option value="ALL">
              {tri(locale, "Toda a África (29 Países)", "All Africa (29 Countries)", "Toute l'Afrique (29 Pays)")}
            </option>
            {sortedCountries.map(([code, hub]) => (
              <option key={code} value={code}>
                {localizeCountry(code, hub.name_pt, locale)} ({code}) · {hub.region}
              </option>
            ))}
          </select>
          <Button
            variant="outline"
            onClick={() => void loadPortfolio()}
            loading={loading}
            className="border-white/[0.14] bg-white/[0.08] text-white hover:bg-white/[0.14]"
          >
            <RefreshCw className="h-4 w-4" />
            {tri(locale, "Actualizar", "Refresh", "Actualiser")}
          </Button>
        </div>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>{tri(locale, "Projectos Mapeados", "Mapped Projects", "Projets Géolocalisés")}</span>
            <MapPin className="h-4 w-4 text-teal-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {filteredProjects.length}{" "}
            <span className="text-xs font-normal text-zinc-500">
              / {portfolio?.summary.total_projects ?? 0} {tri(locale, "totais", "total", "total")}
            </span>
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            {tri(locale, "Com coordenadas latitude/longitude validadas", "With verified GPS coordinates", "Avec coordonnées GPS vérifiées")}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>{tri(locale, "Países Activos", "Active Countries", "Pays Actifs")}</span>
            <Globe2 className="h-4 w-4 text-emerald-700" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {portfolio?.summary.countries_active ?? 0}{" "}
            <span className="text-xs font-normal text-zinc-500">
              / 29 {tri(locale, "mercados", "markets", "marchés")}
            </span>
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            {tri(locale, "Angola, SADC, CEDEAO, EAC & Norte de África", "Angola, SADC, ECOWAS, EAC & North Africa", "Angola, SADC, CEDEAO, EAC & Afrique du Nord")}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>{tri(locale, "Capital Georreferenciado", "Mapped Capital", "Capital Géolocalisé")}</span>
            <Activity className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {formatUsd(
              filteredProjects.reduce((acc, item) => acc + (item.investment_usd || 0), 0),
            )}
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            {tri(locale, "CAPEX acumulado equivalente em USD", "Cumulative CAPEX equivalent in USD", "CAPEX cumulé équivalent USD")}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>{tri(locale, "Em Corredores (≤ 100 km)", "Along Corridors (≤ 100 km)", "Sur Corridors (≤ 100 km)")}</span>
            <Route className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">{optimalCorridorCount}</p>
          <p className="mt-1 text-xs text-zinc-500">
            {tri(locale, "Faixa óptima de escoamento logístico & portuário", "Optimal corridor logistics & port belt", "Zone optimale logistique & portuaire")}
          </p>
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-3 p-4 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-zinc-900">
                {tri(
                  locale,
                  "Mapa Continental · Corredores, Portos & Projectos",
                  "Continental Map · Corridors, Ports & Projects",
                  "Carte Continentale · Corridors, Ports & Projets",
                )}
              </h2>
              <p className="text-xs text-zinc-500">
                {tri(
                  locale,
                  "Clique em qualquer ponto de África para medir telemetria real (estradas, energia, água, porto, corredor) e detectar projectos complementares.",
                  "Click anywhere in Africa to measure live site telemetry (roads, power grid, water, maritime port, corridor) and complementary projects.",
                  "Cliquez n'importe où en Afrique pour mesurer la télémétrie réelle et détecter des projets complémentaires.",
                )}
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-[11px] text-zinc-600">
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-teal-600" /> {tri(locale, "Projectos", "Projects", "Projets")}
              </span>
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-amber-700" /> {tri(locale, "Portos", "Ports", "Ports")}
              </span>
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-red-600" /> {tri(locale, "Simulação", "Simulation", "Simulation")}
              </span>
            </div>
          </div>

          <AfricaInteractiveMap
            heightClassName="h-[460px]"
            center={mapCenter}
            zoom={mapZoom}
            interactiveSelect
            selectedPoint={
              candidatePoint
                ? {
                    lat: candidatePoint.lat,
                    lng: candidatePoint.lng,
                    label: tri(locale, "Ponto Candidato de Implantação", "Candidate Site Location", "Site Candidat d'Implantation"),
                  }
                : null
            }
            radiusKm={radiusKm}
            projects={filteredProjects}
            corridors={portfolio?.corridors ?? []}
            ports={portfolio?.ports ?? []}
            onSelectPoint={handleMapClick}
            onSelectProject={(project) => {
              setFocusedProject(project);
              setMapCenter([project.latitude, project.longitude]);
              setMapZoom(11);
            }}
          />

          {focusedProject ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200 bg-teal-50/70 p-3 text-xs">
              <div>
                <p className="font-semibold text-teal-950">
                  {focusedProject.name} · {focusedProject.company_name}
                </p>
                <p className="text-teal-800">
                  {localizeCountry(focusedProject.country, focusedProject.country, locale)} · {localizeProjectSector(focusedProject.sector, focusedProject.sector, locale)} · {formatUsd(focusedProject.investment_usd)} ·{" "}
                  {tri(
                    locale,
                    focusedProject.nearest_corridor?.name_pt ?? "—",
                    focusedProject.nearest_corridor?.name_en ?? focusedProject.nearest_corridor?.name_pt ?? "—",
                    focusedProject.nearest_corridor?.name_fr ?? focusedProject.nearest_corridor?.name_en ?? focusedProject.nearest_corridor?.name_pt ?? "—",
                  )}{" "}
                  ({focusedProject.nearest_corridor?.distance_km ?? "—"} km)
                </p>
              </div>
              <Link
                href={`/projects/${focusedProject.id}`}
                className="rounded-lg bg-teal-700 px-3 py-1.5 font-semibold text-white hover:bg-teal-800"
              >
                {tri(locale, "Abrir Estudo", "Open Study", "Ouvrir l'Étude")}
              </Link>
            </div>
          ) : null}
        </Card>

        <Card className="space-y-4 p-4 lg:col-span-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
              <SlidersHorizontal className="h-4 w-4 text-teal-600" />
              {tri(locale, "Simulador de Implantação & Complementaridade", "Site Suitability & Synergy Simulator", "Simulateur d'Implantation & Synergies")}
            </div>
            <p className="text-xs text-zinc-500">
              {tri(
                locale,
                "Avalie onde implantar um novo projecto complementar (central eléctrica, indústria ou fazenda) ao longo dos corredores africanos.",
                "Simulate siting a complementary venture (power plant, factory, agro farm) along African corridors.",
                "Évaluez l'implantation d'un projet complémentaire (centrale, usine, ferme) le long des corridors africains.",
              )}
            </p>
          </div>

          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                {tri(locale, "Sector do Novo Investimento", "New Investment Sector", "Secteur du Nouvel Investissement")}
              </label>
              <select
                value={targetSector}
                onChange={(e) => setTargetSector(e.target.value)}
                className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800"
              >
                {SECTOR_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {tri(locale, opt.pt, opt.en, opt.fr)}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {tri(locale, "Raio de Sinergias", "Synergy Radius", "Rayon de Synergie")}
                </label>
                <select
                  value={radiusKm}
                  onChange={(e) => setRadiusKm(Number(e.target.value))}
                  className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800"
                >
                  {RADIUS_OPTIONS.map((r) => (
                    <option key={r} value={r}>
                      {r} km
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  {tri(locale, "Coordenadas GPS", "GPS Coordinates", "Coordonnées GPS")}
                </label>
                <div className="flex h-9 items-center rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 font-mono text-[11px] text-zinc-700">
                  {candidatePoint
                    ? `${candidatePoint.lat.toFixed(3)}, ${candidatePoint.lng.toFixed(3)}`
                    : tri(locale, "Clique no mapa", "Click map", "Cliquez sur la carte")}
                </div>
              </div>
            </div>

            <Button
              className="w-full"
              loading={simulating}
              disabled={!candidatePoint}
              onClick={() => {
                if (!candidatePoint) return;
                const countryCode =
                  selectedCountry === "ALL"
                    ? simulation?.telemetry?.country || "AO"
                    : selectedCountry;
                void runSimulation(
                  candidatePoint.lat,
                  candidatePoint.lng,
                  countryCode,
                  targetSector,
                  radiusKm,
                );
              }}
            >
              <Compass className="h-4 w-4" />
              {tri(locale, "Analisar Viabilidade Espacial", "Analyze Spatial Suitability", "Analyser la Viabilité Spatiale")}
            </Button>
          </div>

          {simulation ? (
            <div className="space-y-3 border-t border-zinc-100 pt-3 text-xs">
              <div className="flex items-center justify-between rounded-xl bg-zinc-900 px-3.5 py-2.5 text-white">
                <span className="font-medium">
                  {tri(locale, "Índice de Adequação Espacial", "Spatial Suitability Score", "Indice d'Adéquation Spatiale")}
                </span>
                <span className="text-lg font-bold text-emerald-600">
                  {simulation.suitability_score}/100
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">{tri(locale, "Mercado / Tempo", "Market / Transit", "Marché / Trajet")}</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.nearest_market} ({simulation.telemetry.distance_to_market_km} km)
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">{tri(locale, "Porto Marítimo", "Maritime Port", "Port Maritime")}</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.nearest_port?.name} ({simulation.telemetry.nearest_port?.road_distance_km} km)
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">{tri(locale, "Rede Eléctrica", "Power Grid", "Réseau Électrique")}</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.distance_to_power_grid_km != null
                      ? `${simulation.telemetry.distance_to_power_grid_km} km`
                      : "N/D (OSM)"}
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">{tri(locale, "Água / Estrada", "Water / Road", "Eau / Route")}</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.distance_to_water_km != null
                      ? `${simulation.telemetry.distance_to_water_km} km`
                      : "N/D"}{" "}
                    /{" "}
                    {simulation.telemetry.distance_to_road_km != null
                      ? `${simulation.telemetry.distance_to_road_km} km`
                      : "N/D"}
                  </p>
                </div>
              </div>

              <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-2.5">
                <p className="font-semibold text-teal-900">
                  {tri(
                    locale,
                    simulation.telemetry.nearest_corridor?.name_pt ?? "—",
                    simulation.telemetry.nearest_corridor?.name_en ?? simulation.telemetry.nearest_corridor?.name_pt ?? "—",
                    simulation.telemetry.nearest_corridor?.name_fr ?? simulation.telemetry.nearest_corridor?.name_en ?? simulation.telemetry.nearest_corridor?.name_pt ?? "—",
                  )}{" "}
                  ·{" "}
                  {simulation.telemetry.nearest_corridor?.distance_km ?? "—"} km
                </p>
                <p className="text-[11px] text-teal-800">
                  {tri(
                    locale,
                    simulation.telemetry.nearest_corridor?.band_label_pt ?? "",
                    simulation.telemetry.nearest_corridor?.band_label_en ?? simulation.telemetry.nearest_corridor?.band_label_pt ?? "",
                    simulation.telemetry.nearest_corridor?.band_label_fr ?? simulation.telemetry.nearest_corridor?.band_label_en ?? simulation.telemetry.nearest_corridor?.band_label_pt ?? "",
                  )}
                </p>
              </div>

              {simulation.telemetry.recommendations.length > 0 ? (
                <div className="space-y-1">
                  <p className="font-semibold text-zinc-800">
                    {tri(locale, "Recomendações Técnicas:", "Technical Recommendations:", "Recommandations Techniques :")}
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-[11px] text-zinc-600">
                    {simulation.telemetry.recommendations.map((rec, idx) => (
                      <li key={idx}>{rec}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              <div className="space-y-1.5">
                <p className="font-semibold text-zinc-800">
                  {tri(
                    locale,
                    `Sinergias & Clusters num raio de ${simulation.radius_km} km (${simulation.synergies.length})`,
                    `Synergies & Clusters within ${simulation.radius_km} km (${simulation.synergies.length})`,
                    `Synergies & Clusters dans un rayon de ${simulation.radius_km} km (${simulation.synergies.length})`,
                  )}
                </p>
                {simulation.synergies.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-zinc-200 p-2.5 text-[11px] text-zinc-500">
                    {tri(
                      locale,
                      "Nenhum projecto mapeado neste raio ainda. À medida que mais projectos são registados, o sistema identifica offtakers e fornecedores complementares.",
                      "No mapped projects in this radius yet. Complementary offtakers and suppliers appear automatically as projects are mapped.",
                      "Aucun projet cartographié dans ce rayon pour l'instant. Les synergies apparaissent au fur et à mesure des enregistrements.",
                    )}
                  </p>
                ) : (
                  <div className="max-h-48 space-y-1.5 overflow-y-auto pr-1">
                    {simulation.synergies.map((syn) => (
                      <Link
                        key={syn.project_id}
                        href={`/projects/${syn.project_id}`}
                        className="block rounded-lg border border-zinc-200 p-2 hover:border-emerald-600 hover:bg-teal-50/40"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-zinc-900">{syn.project_name}</span>
                          <Badge variant="info" className="text-[10px]">
                            {syn.distance_km} km
                          </Badge>
                        </div>
                        <p className="mt-0.5 text-[11px] text-teal-700">{syn.synergy_reason}</p>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-zinc-200 bg-zinc-50 p-4 text-center text-xs text-zinc-500">
              {tri(
                locale,
                "Clique no mapa ou carregue em Analisar Viabilidade Espacial para calcular distâncias a infraestruturas e sinergias.",
                "Click on the map or press Analyze Spatial Suitability to measure real infrastructure distances and cluster synergies.",
                "Cliquez sur la carte ou sur Analyser la Viabilité Spatiale pour mesurer les infrastructures et synergies.",
              )}
            </div>
          )}
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
              <Route className="h-4 w-4 text-teal-600" />
              {tri(
                locale,
                "Estatísticas por Corredor Logístico Africano (≤ 150 km)",
                "Statistics by African Logistics Corridor (≤ 150 km)",
                "Statistiques par Corridor Logistique Africain (≤ 150 km)",
              )}
            </h2>
            <Badge variant="default">
              {portfolio?.by_corridor.length ?? 0} {tri(locale, "corredores", "corridors", "corridors")}
            </Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 text-zinc-500">
                <tr>
                  <th className="py-2 pr-3 font-medium">{tri(locale, "Corredor", "Corridor", "Corridor")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Projectos", "Projects", "Projets")}</th>
                  <th className="py-2 pl-2 text-right font-medium">CAPEX (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {(portfolio?.by_corridor ?? []).map((row) => (
                  <tr key={row.corridor_code} className="hover:bg-zinc-50">
                    <td className="py-2 pr-3 font-medium text-zinc-800">{row.corridor_name}</td>
                    <td className="py-2 px-2 text-right text-zinc-700">
                      {row.projects_within_150km}
                    </td>
                    <td className="py-2 pl-2 text-right font-mono text-zinc-800">
                      {formatUsd(row.total_investment_usd)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
              <Layers className="h-4 w-4 text-emerald-700" />
              {tri(
                locale,
                "Distribuição Geográfica por País Africano",
                "Geographic Distribution by African Country",
                "Répartition Géographique par Pays Africain",
              )}
            </h2>
            <Badge variant="default">
              {portfolio?.by_country.length ?? 0} {tri(locale, "países", "countries", "pays")}
            </Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 text-zinc-500">
                <tr>
                  <th className="py-2 pr-3 font-medium">{tri(locale, "País", "Country", "Pays")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Mapeados", "Mapped", "Géolocalisés")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Totais", "Total", "Total")}</th>
                  <th className="py-2 pl-2 text-right font-medium">CAPEX (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {(portfolio?.by_country ?? []).map((row) => (
                  <tr key={row.country} className="hover:bg-zinc-50">
                    <td className="py-2 pr-3 font-medium text-zinc-800">
                      {localizeCountry(row.country, portfolio?.countries_catalog[row.country]?.name_pt ?? row.country, locale)} ({row.country})
                    </td>
                    <td className="py-2 px-2 text-right text-teal-700 font-semibold">
                      {row.mapped_count}
                    </td>
                    <td className="py-2 px-2 text-right text-zinc-600">{row.projects_count}</td>
                    <td className="py-2 pl-2 text-right font-mono text-zinc-800">
                      {formatUsd(row.total_investment_usd)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </section>

      <Card className="p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
            <Factory className="h-4 w-4 text-teal-600" />
            {tri(locale, "Carteira Georreferenciada", "Georeferenced Portfolio", "Portefeuille Géoréférencé")} ({filteredProjects.length})
          </h2>
          <div className="flex items-center gap-3 text-xs text-zinc-500">
            <span className="inline-flex items-center gap-1">
              <Anchor className="h-3.5 w-3.5 text-amber-500" />
              {portfolio?.ports.length ?? 0} {tri(locale, "portos marítimos monitorizados", "monitored maritime ports", "ports maritimes suivis")}
            </span>
            <span className="inline-flex items-center gap-1">
              <Activity className="h-3.5 w-3.5 text-emerald-600" />
              {tri(locale, "Rede eléctrica & água via Overpass OSM", "Power & water grid via OSM Overpass", "Réseau électrique & eau via OSM Overpass")}
            </span>
          </div>
        </div>
        {filteredProjects.length === 0 ? (
          <p className="rounded-xl border border-dashed border-zinc-200 p-6 text-center text-xs text-zinc-500">
            {tri(
              locale,
              "Nenhum projecto com coordenadas GPS neste filtro. Abra um projecto ou crie um novo no Passo 2 para capturar coordenadas e telemetria real.",
              "No projects with GPS coordinates in this filter. Open or create a project (Step 2) to capture live GPS telemetry.",
              "Aucun projet géolocalisé dans ce filtre. Créez ou éditez un projet (Étape 2) pour capturer la télémétrie GPS.",
            )}
          </p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {filteredProjects.map((proj) => (
              <div
                key={proj.id}
                className="flex flex-col justify-between rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-3.5 text-xs transition hover:border-emerald-600"
              >
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      href={`/projects/${proj.id}`}
                      className="font-semibold text-zinc-900 hover:text-teal-700"
                    >
                      {proj.name}
                    </Link>
                    <Badge variant="info">{localizeCountry(proj.country, proj.country, locale)}</Badge>
                  </div>
                  <p className="text-zinc-500">
                    {proj.company_name} · {localizeProjectSector(proj.sector, proj.sector, locale)}
                  </p>
                  <p className="font-mono text-[11px] text-zinc-600">
                    {proj.latitude.toFixed(4)}, {proj.longitude.toFixed(4)} · {formatUsd(proj.investment_usd)}
                  </p>
                  <p className="text-[11px] text-teal-700">
                    {tri(
                      locale,
                      proj.nearest_corridor?.name_pt ?? "—",
                      proj.nearest_corridor?.name_en ?? proj.nearest_corridor?.name_pt ?? "—",
                      proj.nearest_corridor?.name_fr ?? proj.nearest_corridor?.name_en ?? proj.nearest_corridor?.name_pt ?? "—",
                    )}{" "}
                    ({proj.nearest_corridor?.distance_km ?? "—"} km)
                  </p>
                </div>
                <div className="mt-3 flex items-center justify-between gap-2 border-t border-zinc-100 pt-2">
                  <button
                    type="button"
                    onClick={() => {
                      setFocusedProject(proj);
                      setMapCenter([proj.latitude, proj.longitude]);
                      setMapZoom(11);
                    }}
                    className="inline-flex items-center gap-1 font-medium text-teal-700 hover:underline"
                  >
                    <Navigation className="h-3 w-3" />
                    {tri(locale, "Centrar no Mapa", "Center on Map", "Centrer sur la Carte")}
                  </button>
                  <Link href={`/projects/${proj.id}`} className="font-medium text-zinc-600 hover:underline">
                    {tri(locale, "Detalhes →", "Details →", "Détails →")}
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
