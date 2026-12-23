"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Building2, CheckCircle2, Copy, History, RefreshCw, ShieldAlert, ShieldCheck, TrendingUp, Users, Webhook, XCircle } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { SectorBenchmarksCard } from "@/features/connect/components/sector-benchmarks-card";
import { tri } from "@/i18n/tri";
import { connectApi } from "@/lib/api/connect-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  ContabilizaCompanyItem,
  ContabilizaManifestResponse,
  ContabilizaSyncResponse,
  ContabilizaWebhookStatusResponse,
  ErpPayrollBenchmarkItem,
  ErpQuarantineResponse,
  ErpSyncRunItem,
} from "@/lib/types/connect";

const PACK_OPTIONS = [
  { key: "financial_pack", pt: "Balanço / DRE / DFC", en: "Financial Pack", fr: "Pack Financier" },
  { key: "valuation_inputs", pt: "Inputs de Valuation (DCF)", en: "Valuation Inputs (DCF)", fr: "Données Valorisation (DCF)" },
  { key: "sales_pack", pt: "Preços Facturação (Anonimizado D6)", en: "Billing Prices (Anon D6)", fr: "Prix Facturation (Anon D6)" },
  { key: "hr_pack", pt: "RH & INSS (k ≥ 5 APD)", en: "HR & INSS (k ≥ 5 APD)", fr: "RH & INSS (k ≥ 5 APD)" },
] as const;

const resolveCompanyId = (c: ContabilizaCompanyItem) =>
  String(c.companyId || c.id || c._id || "").trim();

const resolveCompanyName = (c: ContabilizaCompanyItem) =>
  String(c.name || c.companyName || c.legalName || c.nome || resolveCompanyId(c) || "Empresa").trim();

export function ContabilizaErpHubTab() {
  const { locale, intlLocale } = useI18n();
  const [manifest, setManifest] = useState<ContabilizaManifestResponse | null>(null);
  const [companies, setCompanies] = useState<ContabilizaCompanyItem[]>([]);
  const [syncRuns, setSyncRuns] = useState<ErpSyncRunItem[]>([]);
  const [payroll, setPayroll] = useState<ErpPayrollBenchmarkItem[]>([]);
  const [webhookStatus, setWebhookStatus] = useState<ContabilizaWebhookStatusResponse | null>(null);
  const [quarantine, setQuarantine] = useState<ErpQuarantineResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const [selectedCompanyId, setSelectedCompanyId] = useState("");
  const [year, setYear] = useState(String(new Date().getFullYear()));
  const [selectedPacks, setSelectedPacks] = useState<string[]>(PACK_OPTIONS.map((p) => p.key));
  const [syncing, setSyncing] = useState(false);
  const [sendingIpo, setSendingIpo] = useState(false);
  const [lastSync, setLastSync] = useState<ContabilizaSyncResponse | null>(null);
  const [createdMandateId, setCreatedMandateId] = useState<string | null>(null);

  const loadHub = useCallback(async () => {
    setLoading(true);
    try {
      const [mRes, cRes, rRes, pRes, wRes, qRes] = await Promise.allSettled([
        connectApi.getContabilizaManifest(),
        connectApi.listContabilizaCompanies(),
        connectApi.listErpSyncRuns({ provider: "contabiliza", limit: 25 }),
        connectApi.listErpPayrollBenchmarks(),
        connectApi.getContabilizaWebhookStatus(),
        connectApi.listErpQuarantine(),
      ]);
      if (mRes.status === "fulfilled") setManifest(mRes.value);
      if (cRes.status === "fulfilled") {
        setCompanies(cRes.value.items);
        const firstId = cRes.value.items[0] ? resolveCompanyId(cRes.value.items[0]) : "";
        if (!selectedCompanyId && firstId) {
          setSelectedCompanyId(firstId);
        }
      }
      if (rRes.status === "fulfilled") setSyncRuns(rRes.value.items);
      if (pRes.status === "fulfilled") setPayroll(pRes.value.items);
      if (wRes.status === "fulfilled") setWebhookStatus(wRes.value);
      if (qRes.status === "fulfilled") setQuarantine(qRes.value);
    } finally {
      setLoading(false);
    }
  }, [selectedCompanyId]);

  const handleSendToIpo = async () => {
    if (!selectedCompanyId.trim()) {
      toast.error(tri(locale, "Seleccione uma empresa primeiro.", "Select a company first.", "Sélectionnez d'abord une entreprise."));
      return;
    }
    setSendingIpo(true);
    try {
      const res = await connectApi.sendContabilizaToIpo({
        company_id: selectedCompanyId.trim(),
        year: Number(year) || new Date().getFullYear(),
        exchange_code: "BODIVA",
      });
      setCreatedMandateId(res.mandate_id);
      toast.success(
        tri(
          locale,
          `Mandato IPO criado para ${res.company_name} (${res.historical_years} ano(s)).`,
          `IPO mandate created for ${res.company_name} (${res.historical_years} year(s)).`,
          `Mandat IPO créé pour ${res.company_name} (${res.historical_years} an(s)).`,
        ),
      );
      void loadHub();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Falha ao enviar para IPO.", "Failed to send to IPO.", "Échec de l'envoi vers IPO."));
    } finally {
      setSendingIpo(false);
    }
  };

  const handleReviewPrice = async (priceId: string, decision: "approve" | "reject") => {
    try {
      await connectApi.reviewErpQuarantinedPrice(priceId, decision);
      toast.success(
        decision === "approve"
          ? tri(locale, "Preço aprovado e publicado.", "Price approved and published.", "Prix approuvé et publié.")
          : tri(locale, "Preço rejeitado e removido da quarentena.", "Price rejected and removed.", "Prix rejeté et supprimé."),
      );
      void loadHub();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Falha na revisão (requer ADMIN).", "Review failed (ADMIN required).", "Échec (ADMIN requis)."));
    }
  };

  useEffect(() => {
    void loadHub();
  }, [loadHub]);

  const togglePack = (key: string) => {
    setSelectedPacks((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key],
    );
  };

  const handleSync = async () => {
    if (!selectedCompanyId.trim()) {
      toast.error(tri(locale, "Seleccione ou indique um companyId.", "Select or enter a companyId.", "Sélectionnez ou saisissez un companyId."));
      return;
    }
    if (!selectedPacks.length) {
      toast.error(tri(locale, "Seleccione pelo menos um pack.", "Select at least one pack.", "Sélectionnez au moins un pack."));
      return;
    }
    setSyncing(true);
    try {
      const res = await connectApi.syncContabilizaPacks({
        company_id: selectedCompanyId.trim(),
        year: Number(year) || new Date().getFullYear(),
        packs: selectedPacks,
        persist: true,
      });
      setLastSync(res);
      toast.success(
        tri(
          locale,
          `Sincronização concluída (${Object.keys(res.packs).length} pack(s)).`,
          `Sync complete (${Object.keys(res.packs).length} pack(s)).`,
          `Synchronisation terminée (${Object.keys(res.packs).length} pack(s)).`,
        ),
      );
      void loadHub();
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : tri(locale, "Falha ao sincronizar com Contabiliza.", "Failed to sync with Contabiliza.", "Échec de la synchronisation avec Contabiliza.");
      toast.error(msg);
    } finally {
      setSyncing(false);
    }
  };

  const fmtDate = (iso: string) => {
    try {
      return new Intl.DateTimeFormat(intlLocale, { dateStyle: "short", timeStyle: "short" }).format(new Date(iso));
    } catch {
      return iso;
    }
  };

  const fmtNum = (val: number | null | undefined) => {
    if (val === null || val === undefined || Number.isNaN(val)) return "—";
    return new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 2 }).format(val);
  };

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Ligação & Manifesto */}
        <Card variant="panel" className="space-y-3">
          <div className="flex items-start justify-between gap-2">
            <CardHeader
              eyebrow="Hub Universal ERP/CRM · Contabiliza"
              title={tri(locale, "Estado da Ligação & Manifesto", "Connection Status & Manifest", "État de la Connexion & Manifeste")}
              description={manifest?.base_url ?? "https://www.contabiliza.website"}
            />
            <Button size="sm" variant="secondary" onClick={() => void loadHub()} disabled={loading}>
              <RefreshCw className={`mr-1.5 h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              {tri(locale, "Actualizar", "Refresh", "Actualiser")}
            </Button>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Badge variant={manifest ? "success" : "warning"}>
              <ShieldCheck className="mr-1 h-3 w-3" />
              {manifest
                ? `${manifest.manifest.ecosystem ?? "Contabiliza"} v${manifest.manifest.version ?? "1.0"}`
                : tri(locale, "Manifesto pendente", "Manifest pending", "Manifeste en attente")}
            </Badge>
            <Badge variant="info">Lei 22/11 APD · k ≥ 5</Badge>
            <Badge variant="default">HMAC-SHA256</Badge>
          </div>

          {manifest?.manifest.webhookEvents?.length ? (
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              <div className="mb-1 font-semibold text-slate-800">
                {tri(locale, "Eventos Webhook anunciados", "Announced Webhook Events", "Événements Webhook annoncés")}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {manifest.manifest.webhookEvents.map((ev) => (
                  <span key={ev} className="rounded bg-white px-2 py-0.5 font-mono text-[11px] text-slate-700 ring-1 ring-slate-200">
                    {ev}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
            <div className="mb-2 flex items-center gap-1.5 font-semibold text-slate-800">
              <Building2 className="h-3.5 w-3.5 text-[#0B2265]" />
              {tri(locale, `Empresas com Opt-in (${companies.length})`, `Opt-in Companies (${companies.length})`, `Entreprises Opt-in (${companies.length})`)}
            </div>
            {companies.length === 0 ? (
              <p className="text-slate-500">
                {tri(
                  locale,
                  "Nenhuma empresa carregada (verifique CONTABILIZA_API_KEY e consentimento viabilizaEnabled no Contabiliza).",
                  "No companies loaded (check CONTABILIZA_API_KEY and viabilizaEnabled consent in Contabiliza).",
                  "Aucune entreprise chargée (vérifiez CONTABILIZA_API_KEY et le consentement viabilizaEnabled).",
                )}
              </p>
            ) : (
              <div className="max-h-48 space-y-1.5 overflow-y-auto">
                {companies.map((c, idx) => {
                  const cid = resolveCompanyId(c);
                  const cname = resolveCompanyName(c);
                  const active = Boolean(cid && selectedCompanyId === cid);
                  return (
                    <button
                      key={cid || `${cname}-${idx}`}
                      type="button"
                      onClick={() => cid && setSelectedCompanyId(cid)}
                      className={`flex w-full items-center justify-between gap-3 rounded-md border px-3 py-2 text-left transition ${
                        active
                          ? "border-[#0B2265] bg-[#0B2265]/5"
                          : "border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      <div className="min-w-0">
                        <div className="truncate font-semibold text-slate-800">{cname}</div>
                        <div className="truncate font-mono text-[10px] text-slate-500">
                          {cid || "—"}
                          {c.taxId || c.nif ? ` · NIF ${c.taxId || c.nif}` : ""}
                        </div>
                      </div>
                      <Badge variant="success">{c.currency ?? "AOA"}</Badge>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </Card>

        {/* Disparo de Sincronização */}
        <Card variant="panel" className="space-y-3">
          <CardHeader
            eyebrow="Sync Read-Only · VFTA-DQ-001"
            title={tri(locale, "Sincronizar Packs & Valuation", "Sync Packs & Valuation", "Synchroniser Packs & Valorisation")}
            description={tri(
              locale,
              "Extrai demonstrações financeiras, inputs DCF, preços anonimizados (quarentena D6) e RH agregado (k ≥ 5).",
              "Pulls financial statements, DCF inputs, anonymized prices (D6 quarantine) and aggregated HR (k ≥ 5).",
              "Extrait états financiers, données DCF, prix anonymisés (quarantaine D6) et RH agrégés (k ≥ 5).",
            )}
          />
          <div className="grid gap-2.5 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-[11px] font-semibold text-slate-600">Company ID</label>
              <Input
                value={selectedCompanyId}
                onChange={(e) => setSelectedCompanyId(e.target.value)}
                placeholder="65f1..."
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-600">
                {tri(locale, "Ano", "Year", "Année")}
              </label>
              <Input value={year} onChange={(e) => setYear(e.target.value)} type="number" min={2000} max={2100} />
            </div>
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            {PACK_OPTIONS.map((p) => {
              const active = selectedPacks.includes(p.key);
              return (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => togglePack(p.key)}
                  className={`flex items-center justify-between rounded-md border px-2.5 py-2 text-left text-xs font-medium transition ${
                    active ? "border-[#0B2265] bg-[#0B2265]/5 text-[#0B2265]" : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <span>{tri(locale, p.pt, p.en, p.fr)}</span>
                  {active ? <CheckCircle2 className="h-3.5 w-3.5 shrink-0" /> : null}
                </button>
              );
            })}
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            <Button onClick={() => void handleSync()} disabled={syncing} className="w-full">
              <RefreshCw className={`mr-1.5 h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
              {syncing
                ? tri(locale, "A sincronizar...", "Syncing...", "Synchronisation...")
                : tri(locale, "Executar Sincronização Segura", "Run Safe Sync", "Lancer la Synchronisation")}
            </Button>
            <Button variant="secondary" onClick={() => void handleSendToIpo()} disabled={sendingIpo} className="w-full">
              <TrendingUp className="mr-1.5 h-3.5 w-3.5" />
              {sendingIpo
                ? tri(locale, "A enviar...", "Sending...", "Envoi...")
                : tri(locale, "Enviar para IPO & Valuation", "Send to IPO & Valuation", "Envoyer vers IPO & Valorisation")}
            </Button>
          </div>
          {createdMandateId ? (
            <div className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-2 text-xs">
              <span className="font-mono tabular-nums text-emerald-900">
                {tri(locale, "Mandato criado:", "Mandate created:", "Mandat créé:")} {createdMandateId.slice(0, 8)}…
              </span>
              <Link href="/ipo" className="font-semibold text-emerald-800 underline underline-offset-2">
                {tri(locale, "Abrir IPO & Valuation", "Open IPO & Valuation", "Ouvrir IPO & Valorisation")}
              </Link>
            </div>
          ) : null}

          {lastSync ? (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-3 text-xs">
              <div className="mb-1.5 font-semibold text-emerald-900">
                {tri(locale, "Último resultado", "Latest result", "Dernier résultat")} ({lastSync.year})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(lastSync.packs).map(([k, v]) => (
                  <Badge key={k} variant={v.vfta_meta?.validation_status === "quarantined" ? "warning" : "success"}>
                    {k}: {v.vfta_meta?.quality_class ?? "D3"} · {v.vfta_meta?.validation_status ?? "ok"}
                  </Badge>
                ))}
              </div>
              {Object.keys(lastSync.errors).length > 0 ? (
                <div className="mt-2 text-rose-700">
                  {Object.entries(lastSync.errors).map(([k, msg]) => (
                    <div key={k}>
                      <strong>{k}:</strong> {msg}
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
        </Card>
      </div>

      {/* Webhook Push & Quarentena D6 (Wise-minimal, tabular-nums) */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card variant="panel" className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Webhook className="h-4 w-4 text-[#0B2265]" />
              <h3 className="text-sm font-semibold tracking-tight text-slate-900">
                {tri(locale, "Webhook Push HMAC-SHA256", "HMAC-SHA256 Push Webhook", "Webhook Push HMAC-SHA256")}
              </h3>
            </div>
            <Badge variant={webhookStatus?.configured ? "success" : "warning"}>
              {webhookStatus?.configured
                ? tri(locale, "Secret configurado", "Secret configured", "Secret configuré")
                : tri(locale, "Pendente", "Pending", "En attente")}
            </Badge>
          </div>
          <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
            <code className="min-w-0 flex-1 truncate font-mono text-[11px] text-slate-700">
              {webhookStatus?.webhook_url ?? "https://api.viabiliza-africa.com/api/v1/connect/webhooks/contabiliza"}
            </code>
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                const u = webhookStatus?.webhook_url ?? "https://api.viabiliza-africa.com/api/v1/connect/webhooks/contabiliza";
                void navigator.clipboard?.writeText(u);
                toast.success(tri(locale, "URL copiada.", "URL copied.", "URL copiée."));
              }}
            >
              <Copy className="h-3.5 w-3.5" />
            </Button>
          </div>
          <div className="flex items-center justify-between text-xs text-slate-600">
            <span>Header: <code className="font-mono">X-Contabiliza-Signature</code></span>
            <span className="font-mono tabular-nums font-semibold">
              {tri(locale, "Eventos recebidos:", "Events received:", "Événements reçus:")} {webhookStatus?.recent_webhook_count ?? 0}
            </span>
          </div>
        </Card>

        <Card variant="panel" className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              <h3 className="text-sm font-semibold tracking-tight text-slate-900">
                {tri(locale, "Fila de Revisão — Quarentena D6", "D6 Quarantine Review Queue", "File de Révision — Quarantaine D6")}
              </h3>
            </div>
            <Badge variant={(quarantine?.totals.prices ?? 0) > 0 ? "warning" : "default"}>
              {quarantine?.totals.prices ?? 0} {tri(locale, "preço(s)", "price(s)", "prix")}
            </Badge>
          </div>
          {!quarantine || quarantine.prices.length === 0 ? (
            <p className="text-xs text-slate-500">
              {tri(
                locale,
                `Sem preços D6 pendentes de aprovação (${quarantine?.totals.sync_runs ?? 0} registo(s) em quarentena no histórico de sync).`,
                `No pending D6 prices to review (${quarantine?.totals.sync_runs ?? 0} quarantined sync record(s)).`,
                `Aucun prix D6 en attente (${quarantine?.totals.sync_runs ?? 0} sync en quarantaine).`,
              )}
            </p>
          ) : (
            <div className="max-h-44 space-y-1.5 overflow-y-auto">
              {quarantine.prices.map((px) => (
                <div key={px.id} className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs">
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-slate-800">{px.product_name}</div>
                    <div className="font-mono tabular-nums text-[11px] text-slate-500">
                      {fmtNum(px.price)} {px.currency}/{px.unit} · {px.country_code}/{px.province}
                    </div>
                  </div>
                  <div className="flex shrink-0 gap-1.5">
                    <Button size="sm" variant="secondary" onClick={() => void handleReviewPrice(px.id, "approve")}>
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => void handleReviewPrice(px.id, "reject")}>
                      <XCircle className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Auditoria de Sincronizações & Webhooks */}
      <Card variant="panel" className="space-y-3">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-[#0B2265]" />
          <h3 className="text-sm font-bold text-slate-900">
            {tri(locale, "Auditoria de Sincronizações & Webhooks (erp_sync_runs)", "Sync & Webhook Audit Trail (erp_sync_runs)", "Journal d'Audit Sync & Webhooks (erp_sync_runs)")}
          </h3>
        </div>
        {syncRuns.length === 0 ? (
          <p className="text-xs text-slate-500">
            {tri(locale, "Ainda sem registos de sincronização ou webhooks.", "No sync or webhook runs recorded yet.", "Aucun événement enregistré pour l'instant.")}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 pr-3">{tri(locale, "Data", "Date", "Date")}</th>
                  <th className="py-2 pr-3">Pack / Evento</th>
                  <th className="py-2 pr-3">Company ID</th>
                  <th className="py-2 pr-3">{tri(locale, "Estado", "Status", "Statut")}</th>
                  <th className="py-2 pr-3">VFTA</th>
                  <th className="py-2">SHA-256</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {syncRuns.map((r) => (
                  <tr key={r.id}>
                    <td className="py-1.5 pr-3 text-slate-600">{fmtDate(r.created_at)}</td>
                    <td className="py-1.5 pr-3 font-medium text-slate-800">{r.event_name || r.pack_type}</td>
                    <td className="py-1.5 pr-3 font-mono text-[11px] text-slate-600">{r.external_company_id ?? "—"}</td>
                    <td className="py-1.5 pr-3">
                      <Badge variant={r.status === "ok" || r.status === "accepted" ? "success" : r.status === "quarantined" ? "warning" : "danger"}>
                        {r.status}
                      </Badge>
                    </td>
                    <td className="py-1.5 pr-3 font-mono text-[11px]">{r.quality_class}</td>
                    <td className="py-1.5 font-mono text-[10px] text-slate-500">{r.payload_sha256 ? `${r.payload_sha256.slice(0, 12)}…` : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Benchmarks Agregados de RH (k >= 5) */}
      <Card variant="panel" className="space-y-3">
        <div className="flex items-center gap-2">
          <Users className="h-4 w-4 text-[#0B2265]" />
          <h3 className="text-sm font-bold text-slate-900">
            {tri(locale, "Benchmarks Agregados de RH & INSS (k ≥ 5, zero PII)", "Aggregated HR & INSS Benchmarks (k ≥ 5, zero PII)", "Benchmarks RH & INSS Agrégés (k ≥ 5, zéro PII)")}
          </h3>
        </div>
        {payroll.length === 0 ? (
          <p className="text-xs text-slate-500">
            {tri(locale, "Nenhum benchmark agregado com k ≥ 5 disponível ainda.", "No k ≥ 5 aggregated benchmarks available yet.", "Aucun benchmark agrégé k ≥ 5 disponible.")}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 pr-3">{tri(locale, "Período", "Period", "Période")}</th>
                  <th className="py-2 pr-3">{tri(locale, "País / Prov.", "Country / Prov.", "Pays / Prov.")}</th>
                  <th className="py-2 pr-3">{tri(locale, "Sector", "Sector", "Secteur")}</th>
                  <th className="py-2 pr-3">n (≥5)</th>
                  <th className="py-2 pr-3">{tri(locale, "Salário Médio", "Avg Gross", "Salaire Moyen")}</th>
                  <th className="py-2">{tri(locale, "INSS Emp.", "INSS Er.", "INSS Empl.")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {payroll.map((b) => (
                  <tr key={b.id}>
                    <td className="py-1.5 pr-3 font-mono">{b.period_ym}</td>
                    <td className="py-1.5 pr-3">{b.country_code} / {b.province}</td>
                    <td className="py-1.5 pr-3">{b.sector}</td>
                    <td className="py-1.5 pr-3">{b.active_employees_count}</td>
                    <td className="py-1.5 pr-3 font-semibold">{fmtNum(b.avg_gross_salary)} {b.currency}</td>
                    <td className="py-1.5">{b.avg_inss_employer_pct !== null ? `${b.avg_inss_employer_pct}%` : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Benchmarks Sectoriais Ponderados (API Sprint E8, k >= 5, zero PII) */}
      <SectorBenchmarksCard />
    </div>
  );
}
