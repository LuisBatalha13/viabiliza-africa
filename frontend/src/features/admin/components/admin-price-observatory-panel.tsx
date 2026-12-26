"use client";

import { useCallback, useEffect, useState } from "react";
import { Download, FileUp, Play, RefreshCw, ShieldAlert } from "lucide-react";
import { Database } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { GlassIcon } from "@/components/ui/glass-icon";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { adminApi } from "@/lib/api/admin-api";
import { ApiError } from "@/lib/api/http-client";

type ObservatoryOverview = Awaited<ReturnType<typeof adminApi.priceObservatoryOverview>>;
type ObservatoryCoverage = Awaited<ReturnType<typeof adminApi.priceObservatoryCoverage>>;

export function AdminPriceObservatoryPanel() {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [data, setData] = useState<ObservatoryOverview | null>(null);
  const [coverage, setCoverage] = useState<ObservatoryCoverage | null>(null);
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [bulkCountry, setBulkCountry] = useState("AO");
  const [bulkCurrency, setBulkCurrency] = useState("AOA");
  const [bulkSector, setBulkSector] = useState("secondary");
  const [bulkQuality, setBulkQuality] = useState("D3");
  const [importingBulk, setImportingBulk] = useState(false);
  const [bulkResultMsg, setBulkResultMsg] = useState<string | null>(null);
  const [syncingWb, setSyncingWb] = useState(false);

  const [filterCountry, setFilterCountry] = useState("ALL");
  const [filterStatus, setFilterStatus] = useState("all");

  const [provider, setProvider] = useState<"apify_jumia" | "reef_api">("reef_api");
  const [reefEngine, setReefEngine] = useState<"jumia" | "takealot" | "shoprite" | "jiji" | "alibaba">("jumia");
  const [country, setCountry] = useState("NG");
  const [query, setQuery] = useState("rice 5kg");
  const [maxItems, setMaxItems] = useState("20");
  const [lastCollectMsg, setLastCollectMsg] = useState<string | null>(null);
  const [basketSector, setBasketSector] = useState("all");
  const [basketOffset, setBasketOffset] = useState(0);
  const [basketMaxQ, setBasketMaxQ] = useState("4");
  const [runningBasket, setRunningBasket] = useState(false);
  const [basketSummaryMsg, setBasketSummaryMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [res, cov] = await Promise.all([
        adminApi.priceObservatoryOverview({
          country: filterCountry,
          status: filterStatus,
          limit: 40,
        }),
        adminApi.priceObservatoryCoverage().catch(() => null),
      ]);
      setData(res);
      if (cov) setCoverage(cov);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao carregar observatório de preços", "Failed to load price observatory", "Échec du chargement de l'observatoire"),
      );
    } finally {
      setLoading(false);
    }
  }, [filterCountry, filterStatus, t3]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCollect() {
    setCollecting(true);
    setLastCollectMsg(null);
    try {
      const res = await adminApi.collectPriceObservatory({
        provider,
        engine: provider === "reef_api" ? reefEngine : undefined,
        country,
        query: query.trim(),
        max_items: Math.max(1, Math.min(50, parseInt(maxItems, 10) || 20)),
      });
      if (res.ok) {
        const msg = t3(
          `Recolha OK (${res.provider} · ${res.country}): ${res.stats?.raw_count ?? 0} raw · ${res.inserted_raw ?? 0} gravadas · ${res.stats?.quarantined_count ?? 0} quarentena · ${res.canonical_upserted ?? 0} canónicos.`,
          `Collection OK (${res.provider} · ${res.country}): ${res.stats?.raw_count ?? 0} raw · ${res.inserted_raw ?? 0} saved · ${res.stats?.quarantined_count ?? 0} quarantined · ${res.canonical_upserted ?? 0} canonical.`,
          `Collecte OK (${res.provider} · ${res.country}): ${res.stats?.raw_count ?? 0} bruts · ${res.inserted_raw ?? 0} enregistrés · ${res.stats?.quarantined_count ?? 0} quarantaine · ${res.canonical_upserted ?? 0} canoniques.`,
        );
        setLastCollectMsg(msg);
        toast.success(msg);
        await load();
      } else {
        const errTxt = res.detail ? `${res.error ?? "error"}: ${res.detail}` : (res.error ?? "collection_failed");
        setLastCollectMsg(errTxt);
        toast.error(errTxt);
      }
    } catch (error) {
      const msg = error instanceof ApiError ? error.message : t3("Falha na recolha", "Collection failed", "Échec de la collecte");
      setLastCollectMsg(msg);
      toast.error(msg);
    } finally {
      setCollecting(false);
    }
  }

  async function handleRunBasket() {
    setRunningBasket(true);
    setBasketSummaryMsg(null);
    try {
      const res = await adminApi.runPriceObservatoryBasket({
        macro_sector: basketSector,
        max_queries: Math.max(1, Math.min(8, parseInt(basketMaxQ, 10) || 4)),
        offset: basketOffset,
        max_items_per_query: 20,
      });
      if (res.ok) {
        const nextOff = res.next_offset ?? 0;
        const msg = t3(
          `Lote OK: ${res.queries_run} queries (~${res.credits_est_used} créd.) · ${res.totals?.raw_total ?? 0} raw · ${res.totals?.inserted_raw ?? 0} gravadas · ${res.totals?.quarantined_total ?? 0} quarentena · ${res.totals?.canonical_upserted ?? 0} canónicos${res.next_offset != null ? ` · próx. offset: ${res.next_offset}/${res.pool_total}` : " · fim da cesta!"}`,
          `Batch OK: ${res.queries_run} queries (~${res.credits_est_used} cr.) · ${res.totals?.raw_total ?? 0} raw · ${res.totals?.inserted_raw ?? 0} saved · ${res.totals?.quarantined_total ?? 0} quarantined · ${res.totals?.canonical_upserted ?? 0} canonical`,
          `Lot OK : ${res.queries_run} requêtes (~${res.credits_est_used} cr.) · ${res.totals?.raw_total ?? 0} bruts · ${res.totals?.inserted_raw ?? 0} enregistrés · ${res.totals?.quarantined_total ?? 0} quarantaine`,
        );
        setBasketSummaryMsg(msg);
        setBasketOffset(nextOff);
        toast.success(msg);
        await load();
      } else {
        setBasketSummaryMsg(res.error ?? "batch_failed");
        toast.error(res.error ?? "batch_failed");
      }
    } catch (error) {
      const msg = error instanceof ApiError ? error.message : "batch_failed";
      setBasketSummaryMsg(msg);
      toast.error(msg);
    } finally {
      setRunningBasket(false);
    }
  }

  async function handleDownloadTemplate() {
    try {
      const { blob, filename } = await adminApi.downloadPriceObservatoryTemplate();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "viabiliza-price-observatory-template.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error(t3("Falha ao baixar modelo CSV", "Failed to download CSV template", "Échec du téléchargement"));
    }
  }

  async function handleBulkImport(file: File | null) {
    if (!file) return;
    setImportingBulk(true);
    setBulkResultMsg(null);
    try {
      const res = await adminApi.importPriceObservatoryBulk(file, {
        country: bulkCountry,
        currency: bulkCurrency,
        macro_sector: bulkSector,
        quality_class: bulkQuality,
        evidence_level: "E1",
      });
      const msg = t3(
        `Importação OK (${res.filename}): ${res.rows_read} linhas lidas · ${res.canonical_count} canónicas · ${res.quarantined_count} quarentena IQR · ${res.canonical_upserted} séries actualizadas.`,
        `Import OK (${res.filename}): ${res.rows_read} rows · ${res.canonical_count} canonical · ${res.quarantined_count} IQR quarantined · ${res.canonical_upserted} series updated.`,
        `Import OK (${res.filename}) : ${res.rows_read} lignes · ${res.canonical_count} canoniques.`,
      );
      setBulkResultMsg(msg);
      toast.success(msg);
      await load();
    } catch (error) {
      const msg = error instanceof ApiError ? error.message : t3("Falha na importação em massa", "Bulk import failed", "Échec d'import");
      setBulkResultMsg(msg);
      toast.error(msg);
    } finally {
      setImportingBulk(false);
    }
  }

  async function handleSyncWorldBankIcp() {
    setSyncingWb(true);
    try {
      const res = await adminApi.syncWorldBankIcpD1();
      toast.success(
        t3(
          `World Bank ICP D1 OK: ${res.countries_covered ?? 0} países · ${res.inserted_raw ?? 0} observações oficiais E4 · ${res.canonical_upserted ?? 0} séries canónicas.`,
          `World Bank ICP D1 OK: ${res.countries_covered ?? 0} countries · ${res.inserted_raw ?? 0} official E4 observations · ${res.canonical_upserted ?? 0} canonical series.`,
          `World Bank ICP D1 OK : ${res.countries_covered ?? 0} pays.`,
        ),
      );
      await load();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao sincronizar World Bank ICP", "Failed to sync World Bank ICP", "Échec WB ICP"));
    } finally {
      setSyncingWb(false);
    }
  }

  const countries = Array.from(
    new Set([
      ...(data?.supported_apify_countries ?? ["AO", "CI", "EG", "GH", "KE", "MA", "NG", "SN", "UG"]),
      "ZA",
      "TZ",
      "MZ",
      "CN",
    ]),
  ).sort();
  const ints = data?.integrations ?? {};

  return (
    <Card className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-2.5 text-sm font-semibold tracking-[-0.02em] text-[#111312]">
            <GlassIcon icon={Database} tone="emerald" size="sm" />
            {t3(
              "Observatório Pan-Africano de Preços (SQL 079 · VFTA-DQ-001)",
              "Pan-African Price Observatory (SQL 079 · VFTA-DQ-001)",
              "Observatoire Pan-Africain des Prix (SQL 079 · VFTA-DQ-001)",
            )}
          </h3>
          <p className="text-xs text-zinc-500">
            {t3(
              "Pipeline append-only RAW → STAGING → Quarentena IQR → Canónicos (Mediana / P25–P75 / k ≥ 5).",
              "Append-only pipeline RAW → STAGING → IQR Quarantine → Canonical (Median / P25–P75 / k ≥ 5).",
              "Pipeline append-only RAW → STAGING → Quarantaine IQR → Canoniques (Médiane / P25–P75 / k ≥ 5).",
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="secondary" onClick={() => void handleSyncWorldBankIcp()} loading={syncingWb}>
            {t3("Sincronizar WB ICP D1 (29 Países)", "Sync WB ICP D1 (29 Countries)", "Sync WB ICP D1 (29 Pays)")}
          </Button>
          <Button size="sm" variant="outline" onClick={() => void load()} disabled={loading}>
            <RefreshCw className="h-3.5 w-3.5" />
            {t3("Actualizar", "Refresh", "Actualiser")}
          </Button>
        </div>
      </div>

      {/* Estado booleano das integrações (zero valores secretos) */}
      <div className="flex flex-wrap gap-1.5">
        {(
          [
            ["apify_jumia", "Apify Jumia"],
            ["reef_api", "ReefAPI"],
            ["google_maps", "Google Maps"],
            ["contabiliza", "Contabiliza ERP"],
            ["trello_alerts", "Trello SLA"],
            ["numbeo", "Numbeo"],
          ] as const
        ).map(([k, lbl]) => (
          <Badge key={k} variant={ints[k] ? "success" : "default"}>
            {lbl}: {ints[k] ? "ON" : "OFF"}
          </Badge>
        ))}
      </div>

      {/* KPIs */}
      <div className="grid gap-2.5 sm:grid-cols-4">
        {[
          [t3("Observações Raw", "Raw Observations", "Observations Brutes"), data?.summary?.raw_total ?? 0, "text-zinc-900"],
          [t3("Validadas", "Validated", "Validées"), data?.summary?.validated_total ?? 0, "text-emerald-700"],
          [t3("Quarentena IQR", "IQR Quarantined", "Quarantaine IQR"), data?.summary?.quarantined_total ?? 0, "text-amber-700"],
          [t3("Séries Canónicas", "Canonical Aggregates", "Agrégats Canoniques"), data?.summary?.canonical_aggregates_total ?? 0, "text-teal-800"],
        ].map(([label, val, cls]) => (
          <div key={String(label)} className="rounded-lg border border-zinc-200 bg-zinc-50/70 px-3 py-2">
            <p className="text-[11px] text-zinc-500">{label}</p>
            <p className={`text-lg font-bold tabular-nums ${cls}`}>{val}</p>
          </div>
        ))}
      </div>

      {/* Cobertura 4 Sectores (Primário -> Quaternário) & Meta 10.000+ Itens */}
      {coverage ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-3 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-zinc-800">
              {t3("Cobertura Multi-Sector (Primário → Quaternário) & Meta 10.000 Itens", "4-Sector Coverage (Primary → Quaternary) & 10,000-Item Goal", "Couverture 4 Secteurs & Objectif 10 000")}
            </span>
            <span className="font-mono text-[11px] font-semibold tabular-nums text-emerald-700">
              {coverage.total_observations.toLocaleString()} / {coverage.target_goal.toLocaleString()} ({coverage.progress_pct}%) · {coverage.countries_covered} {t3("países", "countries", "pays")}
            </span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-100">
            <div className="h-full rounded-full bg-emerald-600 transition-[width] duration-300" style={{ width: `${Math.max(2, coverage.progress_pct)}%` }} />
          </div>
          <div className="grid gap-2 sm:grid-cols-4">
            {(
              [
                [t3("Primário (Agro/Minas)", "Primary (Agro/Mining)", "Primaire"), coverage.by_macro_sector.primary],
                [t3("Secundário (Ind./Const.)", "Secondary (Ind./Const.)", "Secondaire"), coverage.by_macro_sector.secondary],
                [t3("Terciário (Com./Log.)", "Tertiary (Trade/Log.)", "Tertiaire"), coverage.by_macro_sector.tertiary],
                [t3("Quaternário (TI/Tech)", "Quaternary (IT/Tech)", "Quaternaire"), coverage.by_macro_sector.quaternary],
              ] as const
            ).map(([lbl, cnt]) => (
              <div key={lbl} className="rounded-md border border-zinc-200/80 bg-zinc-50 px-2.5 py-1.5">
                <p className="text-[10px] font-medium text-zinc-500">{lbl}</p>
                <p className="font-mono text-sm font-bold tabular-nums text-zinc-900">{cnt.toLocaleString()}</p>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* Importação em Massa Excel / CSV (até 5.000 linhas com normalização + FX + IQR) */}
      <div className="rounded-lg border border-zinc-200 bg-white p-3 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-xs font-semibold text-zinc-800">
              {t3("Importação em Massa Excel / CSV (até 5.000 linhas · Normalização kg/L/m³/un + FX + Quarentena IQR)", "Bulk Excel / CSV Import (up to 5,000 rows · Base-unit + FX + IQR Quarantine)", "Import de Masse Excel / CSV")}
            </p>
            <p className="text-[11px] text-zinc-500">
              {t3("Carregue tabelas de preços de parceiros, universidades, obras ou recolha de campo (SADC & África).", "Upload partner, university, or field-survey price sheets (SADC & Africa).", "Téléversez des relevés de prix partenaires.")}
            </p>
          </div>
          <Button size="sm" variant="outline" onClick={() => void handleDownloadTemplate()}>
            <Download className="h-3.5 w-3.5" />
            {t3("Modelo CSV (4 Sectores)", "CSV Template", "Modèle CSV")}
          </Button>
        </div>
        <div className="grid gap-2 sm:grid-cols-5">
          <Input label={t3("País Padrão", "Default Country", "Pays")} value={bulkCountry} onChange={(e) => setBulkCountry(e.target.value.toUpperCase())} maxLength={2} />
          <Input label={t3("Moeda Padrão", "Default Currency", "Devise")} value={bulkCurrency} onChange={(e) => setBulkCurrency(e.target.value.toUpperCase())} maxLength={3} />
          <label className="block space-y-1 text-xs font-medium text-zinc-700">
            <span>{t3("Sector Padrão", "Default Sector", "Secteur")}</span>
            <select value={bulkSector} onChange={(e) => setBulkSector(e.target.value)} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
              <option value="primary">Primário</option>
              <option value="secondary">Secundário</option>
              <option value="tertiary">Terciário</option>
              <option value="quaternary">Quaternário</option>
            </select>
          </label>
          <label className="block space-y-1 text-xs font-medium text-zinc-700">
            <span>{t3("Classe VFTA", "VFTA Class", "Classe")}</span>
            <select value={bulkQuality} onChange={(e) => setBulkQuality(e.target.value)} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
              <option value="D1">D1 — Oficial (INE/WB)</option>
              <option value="D3">D3 — Parceiro/Campo</option>
              <option value="D6">D6 — Mercado Externo</option>
            </select>
          </label>
          <div className="flex items-end">
            <label className="inline-flex h-9 w-full cursor-pointer items-center justify-center gap-1.5 rounded-md bg-emerald-700 px-3 text-xs font-semibold text-white hover:bg-emerald-800">
              <FileUp className="h-3.5 w-3.5" />
              {importingBulk ? t3("A importar...", "Importing...", "Import...") : t3("Carregar Excel/CSV", "Upload Excel/CSV", "Importer")}
              <input
                type="file"
                accept=".xlsx,.xlsm,.csv"
                className="hidden"
                disabled={importingBulk}
                onChange={(e) => {
                  const f = e.target.files?.[0] ?? null;
                  void handleBulkImport(f);
                  e.target.value = "";
                }}
              />
            </label>
          </div>
        </div>
        {bulkResultMsg ? <p className="text-[11px] font-medium text-emerald-800">{bulkResultMsg}</p> : null}
      </div>

      {/* Recolha Manual / Teste Live */}
      <div className="rounded-lg border border-emerald-200/80 bg-emerald-50/50 p-3">
        <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-emerald-900">
          {t3("Recolha Manual & Diagnóstico Live", "Manual Collection & Live Diagnostic", "Collecte Manuelle & Diagnostic Live")}
        </p>
        <div className="grid gap-2 sm:grid-cols-6">
          <label className="block space-y-1 text-xs font-medium text-zinc-700">
            <span>{t3("Fonte", "Provider", "Source")}</span>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value as "apify_jumia" | "reef_api")}
              className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900"
            >
              <option value="reef_api">ReefAPI (D6)</option>
              <option value="apify_jumia">Apify Jumia (D6)</option>
            </select>
          </label>
          {provider === "reef_api" ? (
            <label className="block space-y-1 text-xs font-medium text-zinc-700">
              <span>{t3("Motor", "Engine", "Moteur")}</span>
              <select
                value={reefEngine}
                onChange={(e) => {
                  const next = e.target.value as typeof reefEngine;
                  setReefEngine(next);
                  if (next === "takealot" || next === "shoprite") setCountry("ZA");
                  else if (next === "alibaba") setCountry("CN");
                  else if (next === "jiji") setCountry("TZ");
                  else setCountry("NG");
                }}
                className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900"
              >
                <option value="jumia">Jumia (8 países)</option>
                <option value="takealot">Takealot (ZA)</option>
                <option value="shoprite">Shoprite (ZA)</option>
                <option value="jiji">Jiji (5 países)</option>
                <option value="alibaba">Alibaba B2B FOB</option>
              </select>
            </label>
          ) : null}
          <label className="block space-y-1 text-xs font-medium text-zinc-700">
            <span>{t3("País", "Country", "Pays")}</span>
            <select
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900"
            >
              {countries.map((cc) => (
                <option key={cc} value={cc}>
                  {cc}
                </option>
              ))}
            </select>
          </label>
          <div className="sm:col-span-2">
            <Input
              label={t3("Termo de pesquisa", "Search query", "Terme de recherche")}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="arroz 5kg"
            />
          </div>
          <Input
            label={t3("Máx. itens", "Max items", "Max articles")}
            type="number"
            min={1}
            max={50}
            value={maxItems}
            onChange={(e) => setMaxItems(e.target.value)}
          />
        </div>
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
          <p className="text-[11px] text-zinc-600">{lastCollectMsg ?? ""}</p>
          <Button size="sm" onClick={() => void handleCollect()} loading={collecting}>
            <Play className="h-3.5 w-3.5" />
            {t3("Executar recolha & normalizar", "Run collection & normalize", "Lancer collecte & normaliser")}
          </Button>
        </div>
      </div>

      {/* Lote Multi-Sector Controlado (34 queries · 4 sectores · HS + SQL 080) */}
      <div className="rounded-lg border border-teal-200/80 bg-teal-50/40 p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wide text-teal-900">
              {t3("Lote Multi-Sector Controlado (4 Sectores · Cesta 34 queries)", "Controlled Multi-Sector Batch (4 Sectors · 34-Query Basket)", "Lot Multi-Secteurs Contrôlé (4 Secteurs · 34 requêtes)")}
            </p>
            <p className="text-[11px] text-zinc-600">
              {t3(
                "Recolhe Primário, Secundário, Terciário e Quaternário em 11 países + Alibaba B2B FOB com tags HS (SQL 080).",
                "Collects Primary, Secondary, Tertiary & Quaternary across 11 countries + Alibaba B2B FOB with HS tags.",
                "Collecte Primaire, Secondaire, Tertiaire & Quaternaire sur 11 pays + Alibaba B2B FOB.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={basketSector}
              onChange={(e) => {
                setBasketSector(e.target.value);
                setBasketOffset(0);
              }}
              className="h-8 rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-800"
            >
              <option value="all">{t3("Todos (34)", "All (34)", "Tous (34)")}</option>
              <option value="primary">{t3("Primário (10)", "Primary (10)", "Primaire (10)")}</option>
              <option value="secondary">{t3("Secundário (10)", "Secondary (10)", "Secondaire (10)")}</option>
              <option value="tertiary">{t3("Terciário (8)", "Tertiary (8)", "Tertiaire (8)")}</option>
              <option value="quaternary">{t3("Quaternário (6)", "Quaternary (6)", "Quaternaire (6)")}</option>
            </select>
            <select
              value={basketMaxQ}
              onChange={(e) => setBasketMaxQ(e.target.value)}
              className="h-8 rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-800"
            >
              <option value="2">2 queries</option>
              <option value="4">4 queries</option>
              <option value="6">6 queries</option>
              <option value="8">8 queries</option>
            </select>
            <Button size="sm" onClick={() => void handleRunBasket()} loading={runningBasket}>
              <Play className="h-3.5 w-3.5" />
              {t3(`Executar lote (offset ${basketOffset})`, `Run batch (offset ${basketOffset})`, `Lancer lot (offset ${basketOffset})`)}
            </Button>
          </div>
        </div>
        {basketSummaryMsg ? <p className="mt-2 text-[11px] font-medium text-teal-900">{basketSummaryMsg}</p> : null}
      </div>

      {/* Filtros + Tabela Raw */}
      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-semibold text-zinc-800">
            {t3("Observações Recentes (price_observations_raw)", "Recent Observations (price_observations_raw)", "Observations Récentes (price_observations_raw)")}
          </p>
          <div className="flex items-center gap-2">
            <select
              value={filterCountry}
              onChange={(e) => setFilterCountry(e.target.value)}
              className="h-8 rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-800"
            >
              <option value="ALL">{t3("Todos países", "All countries", "Tous pays")}</option>
              {countries.map((cc) => (
                <option key={cc} value={cc}>
                  {cc}
                </option>
              ))}
            </select>
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="h-8 rounded border border-zinc-300 bg-white px-2 text-xs text-zinc-800"
            >
              <option value="all">{t3("Todos estados", "All statuses", "Tous statuts")}</option>
              <option value="validated">validated</option>
              <option value="quarantined">quarantined</option>
            </select>
          </div>
        </div>

        {(data?.raw_observations ?? []).length === 0 ? (
          <div className="flex items-center gap-2 rounded-md border border-zinc-200 bg-zinc-50 px-3 py-3 text-xs text-zinc-600">
            <ShieldAlert className="h-4 w-4 text-zinc-400" />
            {t3(
              "Ainda sem observações gravadas. Clica em 'Executar recolha & normalizar' acima para testar Apify/ReefAPI ao vivo.",
              "No observations recorded yet. Click 'Run collection & normalize' above to test Apify/ReefAPI live.",
              "Aucune observation enregistrée. Cliquez sur 'Lancer collecte & normaliser' ci-dessus pour tester Apify/ReefAPI.",
            )}
          </div>
        ) : (
          <div className="overflow-x-auto rounded-md border border-zinc-200">
            <table className="min-w-full divide-y divide-zinc-200 text-xs">
              <thead className="bg-zinc-50 text-[11px] text-zinc-500">
                <tr>
                  <th className="px-2.5 py-2 text-left font-semibold">{t3("País", "Country", "Pays")}</th>
                  <th className="px-2.5 py-2 text-left font-semibold">{t3("Produto", "Product", "Produit")}</th>
                  <th className="px-2.5 py-2 text-left font-semibold">{t3("Fonte", "Source", "Source")}</th>
                  <th className="px-2.5 py-2 text-right font-semibold">{t3("Unit. Local", "Local/Unit", "Unit. Local")}</th>
                  <th className="px-2.5 py-2 text-right font-semibold">USD/Unit</th>
                  <th className="px-2.5 py-2 text-center font-semibold">{t3("Estado", "Status", "Statut")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 bg-white">
                {(data?.raw_observations ?? []).map((row) => (
                  <tr key={row.observation_hash}>
                    <td className="px-2.5 py-1.5 font-semibold text-zinc-800">{row.country}</td>
                    <td className="max-w-[260px] truncate px-2.5 py-1.5 text-zinc-800" title={row.raw_name}>
                      {row.raw_name}
                    </td>
                    <td className="px-2.5 py-1.5 text-zinc-500">
                      {row.quality_class} · {row.source_id.replace("_SCRAPER", "").replace("_AGGREGATOR", "")}
                    </td>
                    <td className="px-2.5 py-1.5 text-right tabular-nums text-zinc-800">
                      {Number(row.unit_price_local).toLocaleString(undefined, { maximumFractionDigits: 2 })} {row.currency}/{row.base_unit}
                    </td>
                    <td className="px-2.5 py-1.5 text-right tabular-nums font-medium text-teal-800">
                      ${Number(row.unit_price_usd).toFixed(2)}/{row.base_unit}
                    </td>
                    <td className="px-2.5 py-1.5 text-center">
                      <Badge variant={row.validation_status === "validated" ? "success" : "warning"}>
                        {row.validation_status}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Agregados Canónicos */}
      {(data?.canonical_aggregates ?? []).length > 0 ? (
        <div className="space-y-2 border-t border-zinc-100 pt-3">
          <p className="text-xs font-semibold text-zinc-800">
            {t3("Agregados Canónicos Mensais (Mediana & P25–P75)", "Monthly Canonical Aggregates (Median & P25–P75)", "Agrégats Canoniques Mensuels (Médiane & P25–P75)")}
          </p>
          <div className="overflow-x-auto rounded-md border border-zinc-200">
            <table className="min-w-full divide-y divide-zinc-200 text-xs">
              <thead className="bg-zinc-50 text-[11px] text-zinc-500">
                <tr>
                  <th className="px-2.5 py-2 text-left font-semibold">{t3("País", "Country", "Pays")}</th>
                  <th className="px-2.5 py-2 text-left font-semibold">{t3("Chave Normalizada", "Normalized Key", "Clé Normalisée")}</th>
                  <th className="px-2.5 py-2 text-right font-semibold">N</th>
                  <th className="px-2.5 py-2 text-right font-semibold">{t3("Mediana USD", "Median USD", "Médiane USD")}</th>
                  <th className="px-2.5 py-2 text-right font-semibold">P25–P75 USD</th>
                  <th className="px-2.5 py-2 text-center font-semibold">k ≥ 5</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 bg-white">
                {(data?.canonical_aggregates ?? []).map((agg, idx) => (
                  <tr key={`${agg.country}-${agg.normalized_key}-${idx}`}>
                    <td className="px-2.5 py-1.5 font-semibold text-zinc-800">{agg.country}</td>
                    <td className="max-w-[260px] truncate px-2.5 py-1.5 text-zinc-700">{agg.normalized_key}</td>
                    <td className="px-2.5 py-1.5 text-right tabular-nums text-zinc-600">{agg.n_obs}</td>
                    <td className="px-2.5 py-1.5 text-right tabular-nums font-semibold text-emerald-700">
                      ${Number(agg.median_price_usd).toFixed(2)}/{agg.base_unit}
                    </td>
                    <td className="px-2.5 py-1.5 text-right tabular-nums text-zinc-500">
                      ${Number(agg.p25_price_usd).toFixed(2)}–${Number(agg.p75_price_usd).toFixed(2)}
                    </td>
                    <td className="px-2.5 py-1.5 text-center">
                      <Badge variant={agg.suppressed_k5 ? "warning" : "success"}>
                        {agg.suppressed_k5 ? "masked" : "open"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
