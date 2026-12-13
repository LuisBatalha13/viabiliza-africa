"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  Anchor,
  Compass,
  Factory,
  Globe2,
  Layers,
  MapPin,
  Navigation,
  RefreshCw,
  Route,
  Sparkles,
  Zap,
} from "lucide-react";

import { AfricaInteractiveMap } from "@/components/geo/africa-interactive-map";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { geoApi } from "@/lib/api/geo-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  GeoPortfolioProject,
  GeoPortfolioResponse,
  GeoSynergySimulationResponse,
} from "@/lib/types/geo";

const SECTOR_OPTIONS = [
  { value: "energy", label: "Central Eléctrica / Energia Solar" },
  { value: "manufacturing", label: "Indústria Transformadora" },
  { value: "agriculture", label: "Agricultura / Agro-Indústria" },
  { value: "agroindustry", label: "Agroindústria & Transformação" },
  { value: "transport", label: "Logística, Transportes & Porto Seco" },
  { value: "mining", label: "Mineração & Minerais Críticos" },
  { value: "water_sanitation", label: "Água & Saneamento" },
  { value: "technology", label: "Fintech / Infraestrutura Digital" },
  { value: "tourism", label: "Turismo & Hotelaria" },
  { value: "services", label: "Serviços Empresariais" },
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
      toast.error(error instanceof ApiError ? error.message : "Erro ao carregar Geo-Intelligence");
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
      a[1].name_pt.localeCompare(b[1].name_pt, "pt"),
    );
  }, [portfolio]);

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
        toast.error(error instanceof ApiError ? error.message : "Erro ao simular localização");
      } finally {
        setSimulating(false);
      }
    },
    [],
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
    return <PageLoader message="A carregar mapa continental e corredores logísticos africanos..." />;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-5 shadow-xs">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-2 rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <Globe2 className="h-3.5 w-3.5" />
            ViabilizA+ Geo-Intelligence · Pan-African Spatial Hub
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-zinc-900">
            Georreferenciamento, Corredores & Clusters em África
          </h1>
          <p className="max-w-3xl text-sm text-zinc-600">
            Mapeamento em tempo real de projectos nos 29 países cobertos pela plataforma, telemetria real de infraestruturas (OSRM + OpenStreetMap) e análise de sinergias complementares (Central Eléctrica, Indústria, Agronegócio e Logística) ao longo dos 12 corredores estratégicos africanos.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Seleccionar país africano"
            value={selectedCountry}
            onChange={(e) => handleCountryChange(e.target.value)}
            className="h-10 rounded-lg border border-zinc-200 bg-white px-3 text-sm font-medium text-zinc-800 focus:border-teal-600 focus:outline-none"
          >
            <option value="ALL">Toda a África (29 Países)</option>
            {sortedCountries.map(([code, hub]) => (
              <option key={code} value={code}>
                {hub.name_pt} ({code}) · {hub.region}
              </option>
            ))}
          </select>
          <Button variant="outline" onClick={() => void loadPortfolio()} loading={loading}>
            <RefreshCw className="h-4 w-4" />
            Actualizar
          </Button>
        </div>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>Projectos Mapeados</span>
            <MapPin className="h-4 w-4 text-teal-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {filteredProjects.length}{" "}
            <span className="text-xs font-normal text-zinc-500">
              / {portfolio?.summary.total_projects ?? 0} totais
            </span>
          </p>
          <p className="mt-1 text-xs text-zinc-500">Com coordenadas latitude/longitude validadas</p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>Países Activos</span>
            <Globe2 className="h-4 w-4 text-indigo-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {portfolio?.summary.countries_active ?? 0}{" "}
            <span className="text-xs font-normal text-zinc-500">/ 29 mercados</span>
          </p>
          <p className="mt-1 text-xs text-zinc-500">Angola, SADC, África Ocidental, Oriental e Norte</p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>Capital Georreferenciado</span>
            <Activity className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">
            {formatUsd(
              filteredProjects.reduce((acc, item) => acc + (item.investment_usd || 0), 0),
            )}
          </p>
          <p className="mt-1 text-xs text-zinc-500">CAPEX acumulado equivalente em USD</p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-zinc-500">
            <span>Em Corredores (≤ 100 km)</span>
            <Route className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-zinc-900">{optimalCorridorCount}</p>
          <p className="mt-1 text-xs text-zinc-500">Faixa óptima de escoamento logístico & portuário</p>
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-3 p-4 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-zinc-900">
                Mapa Continental · Corredores, Portos & Projectos
              </h2>
              <p className="text-xs text-zinc-500">
                Clique em qualquer ponto de África para medir telemetria real (estradas, energia, água, porto, corredor) e detectar projectos complementares no raio escolhido.
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-[11px] text-zinc-600">
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-teal-600" /> Projectos
              </span>
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-amber-500" /> Portos
              </span>
              <span className="inline-flex items-center gap-1 rounded bg-zinc-100 px-2 py-0.5">
                <span className="h-2 w-2 rounded-full bg-red-600" /> Simulação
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
                    label: "Ponto Candidato de Implantação",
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
                  {focusedProject.country} · {focusedProject.sector} · {formatUsd(focusedProject.investment_usd)} ·{" "}
                  {focusedProject.nearest_corridor?.name_pt} ({focusedProject.nearest_corridor?.distance_km ?? "—"} km)
                </p>
              </div>
              <Link
                href={`/projects/${focusedProject.id}`}
                className="rounded-lg bg-teal-700 px-3 py-1.5 font-semibold text-white hover:bg-teal-800"
              >
                Abrir Estudo
              </Link>
            </div>
          ) : null}
        </Card>

        <Card className="space-y-4 p-4 lg:col-span-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
              <Sparkles className="h-4 w-4 text-teal-600" />
              Simulador de Implantação & Complementaridade
            </div>
            <p className="text-xs text-zinc-500">
              Avalie onde implantar um novo projecto complementar (ex: central eléctrica próxima de indústrias ou fábrica a 50–100 km do Corredor do Lobito / Maputo / Abidjan-Lagos).
            </p>
          </div>

          <div className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-700">
                Sector do Novo Investimento
              </label>
              <select
                value={targetSector}
                onChange={(e) => setTargetSector(e.target.value)}
                className="h-9 w-full rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800"
              >
                {SECTOR_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-zinc-700">
                  Raio de Sinergias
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
                  Coordenadas GPS
                </label>
                <div className="flex h-9 items-center rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 font-mono text-[11px] text-zinc-700">
                  {candidatePoint
                    ? `${candidatePoint.lat.toFixed(3)}, ${candidatePoint.lng.toFixed(3)}`
                    : "Clique no mapa"}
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
              Analisar Viabilidade Espacial
            </Button>
          </div>

          {simulation ? (
            <div className="space-y-3 border-t border-zinc-100 pt-3 text-xs">
              <div className="flex items-center justify-between rounded-xl bg-zinc-900 px-3.5 py-2.5 text-white">
                <span className="font-medium">Índice de Adequação Espacial</span>
                <span className="text-lg font-bold text-emerald-400">
                  {simulation.suitability_score}/100
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">Mercado / Tempo</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.nearest_market} ({simulation.telemetry.distance_to_market_km} km)
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">Porto Marítimo</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.nearest_port?.name} ({simulation.telemetry.nearest_port?.road_distance_km} km)
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">Rede Eléctrica</span>
                  <p className="font-semibold text-zinc-900">
                    {simulation.telemetry.distance_to_power_grid_km != null
                      ? `${simulation.telemetry.distance_to_power_grid_km} km`
                      : "N/D (OSM)"}
                  </p>
                </div>
                <div className="rounded-lg border border-zinc-200 p-2">
                  <span className="text-[11px] text-zinc-500">Água / Estrada</span>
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
                  {simulation.telemetry.nearest_corridor?.name_pt} ·{" "}
                  {simulation.telemetry.nearest_corridor?.distance_km ?? "—"} km
                </p>
                <p className="text-[11px] text-teal-800">
                  {simulation.telemetry.nearest_corridor?.band_label_pt}
                </p>
              </div>

              {simulation.telemetry.recommendations.length > 0 ? (
                <div className="space-y-1">
                  <p className="font-semibold text-zinc-800">Recomendações Técnicas:</p>
                  <ul className="list-disc space-y-1 pl-4 text-[11px] text-zinc-600">
                    {simulation.telemetry.recommendations.map((rec, idx) => (
                      <li key={idx}>{rec}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              <div className="space-y-1.5">
                <p className="font-semibold text-zinc-800">
                  Sinergias & Clusters num raio de {simulation.radius_km} km ({simulation.synergies.length})
                </p>
                {simulation.synergies.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-zinc-200 p-2.5 text-[11px] text-zinc-500">
                    Nenhum projecto mapeado neste raio ainda. À medida que mais projectos são registados, o sistema identifica automaticamente offtakers e fornecedores complementares.
                  </p>
                ) : (
                  <div className="max-h-48 space-y-1.5 overflow-y-auto pr-1">
                    {simulation.synergies.map((syn) => (
                      <Link
                        key={syn.project_id}
                        href={`/projects/${syn.project_id}`}
                        className="block rounded-lg border border-zinc-200 p-2 hover:border-teal-400 hover:bg-teal-50/40"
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
              Clique no mapa ou carregue em <strong>Analisar Viabilidade Espacial</strong> para calcular distâncias a infraestruturas reais e projectos complementares.
            </div>
          )}
        </Card>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900">
              <Route className="h-4 w-4 text-teal-600" />
              Estatísticas por Corredor Logístico Africano (≤ 150 km)
            </h2>
            <Badge variant="default">{portfolio?.by_corridor.length ?? 0} corredores</Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 text-zinc-500">
                <tr>
                  <th className="py-2 pr-3 font-medium">Corredor</th>
                  <th className="py-2 px-2 text-right font-medium">Projectos</th>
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
              <Layers className="h-4 w-4 text-indigo-600" />
              Distribuição Geográfica por País Africano
            </h2>
            <Badge variant="default">{portfolio?.by_country.length ?? 0} países</Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 text-zinc-500">
                <tr>
                  <th className="py-2 pr-3 font-medium">País</th>
                  <th className="py-2 px-2 text-right font-medium">Mapeados</th>
                  <th className="py-2 px-2 text-right font-medium">Totais</th>
                  <th className="py-2 pl-2 text-right font-medium">CAPEX (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {(portfolio?.by_country ?? []).map((row) => (
                  <tr key={row.country} className="hover:bg-zinc-50">
                    <td className="py-2 pr-3 font-medium text-zinc-800">
                      {portfolio?.countries_catalog[row.country]?.name_pt ?? row.country} ({row.country})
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
            Carteira Georreferenciada ({filteredProjects.length})
          </h2>
          <div className="flex items-center gap-3 text-xs text-zinc-500">
            <span className="inline-flex items-center gap-1">
              <Anchor className="h-3.5 w-3.5 text-amber-500" />
              {portfolio?.ports.length ?? 0} portos marítimos monitorizados
            </span>
            <span className="inline-flex items-center gap-1">
              <Zap className="h-3.5 w-3.5 text-emerald-600" />
              Rede eléctrica & água via Overpass OSM
            </span>
          </div>
        </div>
        {filteredProjects.length === 0 ? (
          <p className="rounded-xl border border-dashed border-zinc-200 p-6 text-center text-xs text-zinc-500">
            Nenhum projecto com coordenadas GPS neste filtro. Abra um projecto ou crie um novo no Passo 2 (Empresa) para capturar coordenadas e telemetria real.
          </p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {filteredProjects.map((proj) => (
              <div
                key={proj.id}
                className="flex flex-col justify-between rounded-xl border border-zinc-200 bg-white p-3.5 text-xs transition hover:border-teal-400"
              >
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      href={`/projects/${proj.id}`}
                      className="font-semibold text-zinc-900 hover:text-teal-700"
                    >
                      {proj.name}
                    </Link>
                    <Badge variant="info">{proj.country}</Badge>
                  </div>
                  <p className="text-zinc-500">
                    {proj.company_name} · {proj.sector}
                  </p>
                  <p className="font-mono text-[11px] text-zinc-600">
                    {proj.latitude.toFixed(4)}, {proj.longitude.toFixed(4)} · {formatUsd(proj.investment_usd)}
                  </p>
                  <p className="text-[11px] text-teal-700">
                    {proj.nearest_corridor?.name_pt} ({proj.nearest_corridor?.distance_km ?? "—"} km)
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
                    Centrar no Mapa
                  </button>
                  <Link href={`/projects/${proj.id}`} className="font-medium text-zinc-600 hover:underline">
                    Detalhes →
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
