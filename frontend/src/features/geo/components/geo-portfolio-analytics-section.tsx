"use client";

import Link from "next/link";
import { Activity, Anchor, Factory, Layers, Navigation, Route } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import { localizeCountry, localizeProjectSector } from "@/lib/i18n/project-labels";
import type { GeoPortfolioProject, GeoPortfolioResponse } from "@/lib/types/geo";
import { formatGeoUsd } from "@/features/geo/lib/geo-format";

export interface GeoPortfolioAnalyticsSectionProps {
  locale: AppLocale;
  portfolio: GeoPortfolioResponse | null;
  filteredProjects: GeoPortfolioProject[];
  onCenterProject: (proj: GeoPortfolioProject) => void;
}

export function GeoPortfolioAnalyticsSection({
  locale,
  portfolio,
  filteredProjects,
  onCenterProject,
}: GeoPortfolioAnalyticsSectionProps) {
  return (
    <>
      <section className="grid gap-6 lg:grid-cols-2">
        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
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
              <thead className="border-b border-zinc-200 text-zinc-500 dark:border-zinc-800">
                <tr>
                  <th className="py-2 pr-3 font-medium">{tri(locale, "Corredor", "Corridor", "Corridor")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Projectos", "Projects", "Projets")}</th>
                  <th className="py-2 pl-2 text-right font-medium">CAPEX (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800/80">
                {(portfolio?.by_corridor ?? []).map((row) => (
                  <tr key={row.corridor_code} className="hover:bg-zinc-50 dark:hover:bg-zinc-900/50">
                    <td className="py-2 pr-3 font-medium text-zinc-800 dark:text-zinc-200">{row.corridor_name}</td>
                    <td className="py-2 px-2 text-right text-zinc-700 dark:text-zinc-300">
                      {row.projects_within_150km}
                    </td>
                    <td className="py-2 pl-2 text-right font-mono text-zinc-800 dark:text-zinc-200">
                      {formatGeoUsd(row.total_investment_usd)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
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
              <thead className="border-b border-zinc-200 text-zinc-500 dark:border-zinc-800">
                <tr>
                  <th className="py-2 pr-3 font-medium">{tri(locale, "País", "Country", "Pays")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Mapeados", "Mapped", "Géolocalisés")}</th>
                  <th className="py-2 px-2 text-right font-medium">{tri(locale, "Totais", "Total", "Total")}</th>
                  <th className="py-2 pl-2 text-right font-medium">CAPEX (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800/80">
                {(portfolio?.by_country ?? []).map((row) => (
                  <tr key={row.country} className="hover:bg-zinc-50 dark:hover:bg-zinc-900/50">
                    <td className="py-2 pr-3 font-medium text-zinc-800 dark:text-zinc-200">
                      {localizeCountry(row.country, portfolio?.countries_catalog[row.country]?.name_pt ?? row.country, locale)} ({row.country})
                    </td>
                    <td className="py-2 px-2 text-right font-semibold text-teal-700 dark:text-emerald-400">
                      {row.mapped_count}
                    </td>
                    <td className="py-2 px-2 text-right text-zinc-600 dark:text-zinc-400">{row.projects_count}</td>
                    <td className="py-2 pl-2 text-right font-mono text-zinc-800 dark:text-zinc-200">
                      {formatGeoUsd(row.total_investment_usd)}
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
          <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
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
          <p className="rounded-xl border border-dashed border-zinc-200 p-6 text-center text-xs text-zinc-500 dark:border-zinc-800">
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
                className="flex flex-col justify-between rounded-xl border border-zinc-200 bg-white/90 p-3.5 text-xs backdrop-blur-xl transition hover:border-emerald-600 dark:border-zinc-800 dark:bg-zinc-900/70"
              >
                <div className="space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      href={`/projects/${proj.id}`}
                      className="font-semibold text-zinc-900 hover:text-teal-700 dark:text-zinc-100 dark:hover:text-emerald-400"
                    >
                      {proj.name}
                    </Link>
                    <Badge variant="info">{localizeCountry(proj.country, proj.country, locale)}</Badge>
                  </div>
                  <p className="text-zinc-500">
                    {proj.company_name} · {localizeProjectSector(proj.sector, proj.sector, locale)}
                  </p>
                  <p className="font-mono text-[11px] text-zinc-600 dark:text-zinc-400">
                    {proj.latitude.toFixed(4)}, {proj.longitude.toFixed(4)} · {formatGeoUsd(proj.investment_usd)}
                  </p>
                  <p className="text-[11px] text-teal-700 dark:text-emerald-400">
                    {tri(
                      locale,
                      proj.nearest_corridor?.name_pt ?? "—",
                      proj.nearest_corridor?.name_en ?? proj.nearest_corridor?.name_pt ?? "—",
                      proj.nearest_corridor?.name_fr ?? proj.nearest_corridor?.name_en ?? proj.nearest_corridor?.name_pt ?? "—",
                    )}{" "}
                    ({proj.nearest_corridor?.distance_km ?? "—"} km)
                  </p>
                </div>
                <div className="mt-3 flex items-center justify-between gap-2 border-t border-zinc-100 pt-2 dark:border-zinc-800">
                  <button
                    type="button"
                    onClick={() => onCenterProject(proj)}
                    className="inline-flex items-center gap-1 font-medium text-teal-700 hover:underline dark:text-emerald-400"
                  >
                    <Navigation className="h-3 w-3" />
                    {tri(locale, "Centrar no Mapa", "Center on Map", "Centrer sur la Carte")}
                  </button>
                  <Link href={`/projects/${proj.id}`} className="font-medium text-zinc-600 hover:underline dark:text-zinc-400">
                    {tri(locale, "Detalhes →", "Details →", "Détails →")}
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </>
  );
}
