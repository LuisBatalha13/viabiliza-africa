"use client";

import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { tri } from "@/i18n/tri";
import type { ScrapingJob, ScrapingSource } from "@/lib/types/ingestion";

export function IngestionScrapingCard({
  canEdit,
  scrapeQuery,
  setScrapeQuery,
  selectedSource,
  setSelectedSource,
  scrapingSources,
  scraping,
  scrapingAllowed,
  onStartScraping,
  scrapingJobs,
  onOpenJob,
}: {
  canEdit: boolean;
  scrapeQuery: string;
  setScrapeQuery: (v: string) => void;
  selectedSource: string;
  setSelectedSource: (v: string) => void;
  scrapingSources: ScrapingSource[];
  scraping: boolean;
  scrapingAllowed: boolean;
  onStartScraping: () => void;
  scrapingJobs: ScrapingJob[];
  onOpenJob: (jobId: string) => void;
}) {
  const { t, locale, intlLocale } = useI18n();

  return (
    <Card variant="panel" className={canEdit ? "" : "xl:col-span-2"}>
      <CardHeader compact title={t("ingestion.scrapingTitle")} description={t("ingestion.scrapingDesc")} />
      <div className="space-y-3">
        {canEdit ? (
          <>
            <Input
              placeholder={tri(
                locale,
                "Pesquisar (ex: cimento 50kg)",
                "Search (e.g. cement 50kg)",
                "Rechercher (ex : ciment 50 kg)",
              )}
              value={scrapeQuery}
              onChange={(e) => setScrapeQuery(e.target.value)}
            />
            <Select
              label={tri(locale, "Fonte", "Source", "Source")}
              value={selectedSource}
              onChange={(e) => setSelectedSource(e.target.value)}
            >
              <option value="">
                {tri(locale, "Todas as fontes activas", "All active sources", "Toutes les sources actives")}
              </option>
              {scrapingSources
                .slice()
                .sort((a, b) => a.name.localeCompare(b.name, intlLocale))
                .map((s) => (
                  <option key={s.code} value={s.code}>
                    {s.name}
                    {s.categories?.length ? ` · ${s.categories[0]}` : ""}
                  </option>
                ))}
            </Select>
            <Button
              size="sm"
              onClick={onStartScraping}
              loading={scraping}
              disabled={!scrapingAllowed}
            >
              {tri(locale, "Iniciar scraping", "Start scraping", "Lancer la collecte")}
            </Button>
            {!scrapingAllowed ? (
              <p className="text-xs text-amber-700">
                {tri(
                  locale,
                  "Requer plano Starter ou superior.",
                  "Requires Starter plan or higher.",
                  "Nécessite un forfait Starter ou supérieur.",
                )}{" "}
                <a href="/planos" className="underline">
                  /planos
                </a>
              </p>
            ) : null}
          </>
        ) : null}

        {scrapingJobs.length > 0 ? (
          <ProjectScrollPanel maxHeight="max-h-[min(36vh,320px)]">
            <ul className="divide-y divide-zinc-100">
              {scrapingJobs.map((job) => (
                <li key={job.id} className="flex items-center justify-between gap-2 px-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{job.search_query}</p>
                    <p className="text-xs text-zinc-500">
                      {job.status} · {job.results_count ?? 0}{" "}
                      {tri(locale, "resultado(s)", "result(s)", "résultat(s)")}
                    </p>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => onOpenJob(job.id)}>
                    {tri(locale, "Ver", "View", "Voir")}
                  </Button>
                </li>
              ))}
            </ul>
          </ProjectScrollPanel>
        ) : (
          <EmptyState
            compact
            title={tri(locale, "Sem jobs de scraping", "No scraping jobs", "Aucune collecte lancée")}
            description={
              canEdit
                ? tri(locale, "Pesquise um produto para iniciar.", "Search a product to start.", "Recherchez un produit pour commencer.")
                : undefined
            }
          />
        )}
      </div>
    </Card>
  );
}
