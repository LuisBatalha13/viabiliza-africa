"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import {
  Check,
  Code2,
  Copy,
  Database,
  KeyRound,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/components/providers/auth-provider";
import { MarketingShell } from "@/features/marketing/components/marketing-shell";
import { apiRequest } from "@/lib/api/http-client";
import { ApiError } from "@/lib/api/http-client";
import { WHATSAPP_COMMERCIAL_URL } from "@/lib/constants/community-links";

interface DaasPlan {
  tier: string;
  name: string;
  price_aoa_month: number | null;
  monthly_quota: number;
  scopes: string[];
  sla: string;
}

interface DaasFeed {
  id: string;
  endpoint: string;
  title: string;
  description: string;
}

interface DaasKeyItem {
  id: string;
  organization_name: string;
  label: string;
  key_prefix: string;
  tier: string;
  monthly_quota: number;
  requests_this_month: number;
  allowed_scopes: string[];
  is_active: boolean;
  last_used_at?: string | null;
  created_at?: string;
}

export default function DaasCommercialPortalPage() {
  const { isAuthenticated } = useAuth();
  const [plans, setPlans] = useState<DaasPlan[]>([]);
  const [feeds, setFeeds] = useState<DaasFeed[]>([]);
  const [keys, setKeys] = useState<DaasKeyItem[]>([]);
  const [orgName, setOrgName] = useState("");
  const [label, setLabel] = useState("Chave Produção");
  const [creating, setCreating] = useState(false);
  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState(false);

  const loadCatalog = useCallback(async () => {
    try {
      const res = await apiRequest<{ plans: DaasPlan[]; feeds: DaasFeed[] }>("/daas/catalog", "GET");
      setPlans(res.plans ?? []);
      setFeeds(res.feeds ?? []);
    } catch {
      // ignore
    }
  }, []);

  const loadKeys = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const res = await apiRequest<{ keys: DaasKeyItem[] }>("/daas/keys", "GET");
      setKeys(res.keys ?? []);
    } catch {
      // ignore
    }
  }, [isAuthenticated]);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  useEffect(() => {
    void loadKeys();
  }, [loadKeys]);

  async function handleCreateKey() {
    setCreating(true);
    try {
      const res = await apiRequest<{ api_key: string; warning: string }>("/daas/keys", "POST", {
        organization_name: orgName.trim() || undefined,
        label: label.trim() || "Chave DaaS",
      });
      setNewRawKey(res.api_key);
      toast.success("Chave API DaaS gerada! Copie-a agora — não voltará a ser exibida.");
      setOrgName("");
      await loadKeys();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar chave API.");
    } finally {
      setCreating(false);
    }
  }

  async function handleRevoke(id: string) {
    try {
      await apiRequest(`/daas/keys/${id}`, "DELETE");
      toast.success("Chave revogada.");
      await loadKeys();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao revogar chave.");
    }
  }

  async function handleCopyRawKey() {
    if (!newRawKey) return;
    await navigator.clipboard.writeText(newRawKey);
    setCopiedKey(true);
    setTimeout(() => setCopiedKey(false), 2000);
  }

  const curlExample = `curl -H "X-API-Key: va_live_SUA_CHAVE_AQUI" \\
  "https://api.viabiliza-africa.com/api/v1/daas/prices/forecasts?country=AO&horizon_years=5"`;

  return (
    <MarketingShell>
      <div className="bg-[#f8faf9] pb-20 pt-10 text-zinc-900">
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="rounded-3xl border border-zinc-200 bg-[#0a1a2e] p-8 text-white shadow-xl sm:p-12">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/30 bg-emerald-950/60 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-300">
              <Database className="h-3.5 w-3.5" />
              Viabiliza+Africa Data-as-a-Service (DaaS)
            </span>
            <h1 className="mt-5 max-w-3xl text-3xl font-bold leading-tight sm:text-4xl">
              API Comercial de Dados Económicos, Preços & Previsões de África (30 Países)
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-200">
              Integre nos seus modelos bancários, ERPs e plataformas de research <strong>11.633+ observações reais</strong>,
              previsões 2026–2030 (P10–P90 + Backtest MAPE), índices proprietários (iVAB / DST) e impacto macro —
              <strong> 100% agregados (k ≥ 5), zero dados individuais expostos</strong>.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <a
                href="#consola-chaves"
                className="rounded-lg bg-[#047857] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#065f46]"
              >
                Gerar Chave Sandbox Grátis (500 req/mês)
              </a>
              <a
                href={WHATSAPP_COMMERCIAL_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-lg border border-white/25 bg-white/10 px-5 py-2.5 text-xs font-semibold text-white hover:bg-white/20"
              >
                Licença Institucional / Banco / Governo
              </a>
            </div>
          </div>
        </section>

        {/* 4 Feeds Comerciais */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <h2 className="text-xl font-bold text-zinc-900">4 Feeds de Dados Prontos para Integração</h2>
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            {feeds.map((f) => (
              <Card key={f.id} className="space-y-2 border-zinc-200 bg-white p-5">
                <span className="inline-block rounded bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-800">
                  GET {f.endpoint}
                </span>
                <h3 className="text-base font-bold text-zinc-900">{f.title}</h3>
                <p className="text-xs leading-relaxed text-zinc-600">{f.description}</p>
              </Card>
            ))}
          </div>
        </section>

        {/* Exemplo de Chamada */}
        <section className="mx-auto mt-8 max-w-6xl px-4 sm:px-6">
          <Card className="border-zinc-200 bg-[#0f172a] p-5 text-slate-100">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-400">
              <Code2 className="h-4 w-4" />
              Exemplo Rápido (cURL · Header X-API-Key)
            </p>
            <pre className="mt-3 overflow-x-auto font-mono text-xs text-emerald-200">{curlExample}</pre>
          </Card>
        </section>

        {/* Planos Comerciais DaaS */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <h2 className="text-xl font-bold text-zinc-900">Planos Comerciais Data-as-a-Service</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {plans.map((p) => (
              <Card key={p.tier} className="flex flex-col justify-between border-zinc-200 bg-white p-5">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">{p.tier}</p>
                  <h3 className="mt-1 text-base font-bold text-zinc-900">{p.name}</h3>
                  <p className="mt-3 font-mono text-2xl font-extrabold text-zinc-900">
                    {p.price_aoa_month === 0
                      ? "Grátis"
                      : p.price_aoa_month
                        ? `${p.price_aoa_month.toLocaleString("pt-PT")} AOA`
                        : "Sob Contrato"}
                  </p>
                  <p className="mt-1 text-xs text-zinc-500">
                    {p.monthly_quota.toLocaleString("pt-PT")} pedidos/mês · {p.sla}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1">
                    {p.scopes.map((s) => (
                      <span key={s} className="rounded bg-zinc-100 px-2 py-0.5 font-mono text-[10px] font-semibold text-zinc-700">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </section>

        {/* Consola de Chaves API */}
        <section id="consola-chaves" className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <Card className="space-y-4 border-zinc-200 bg-white p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-700">
                  <KeyRound className="h-4 w-4" />
                  Consola de Chaves API (SHA-256)
                </p>
                <h2 className="mt-0.5 text-lg font-bold text-zinc-900">Gerir as Suas Chaves DaaS</h2>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                <ShieldCheck className="h-3.5 w-3.5" />
                Zero dados individuais · k ≥ 5
              </span>
            </div>

            {!isAuthenticated ? (
              <div className="rounded-xl border border-dashed border-zinc-300 bg-zinc-50 p-6 text-center text-xs text-zinc-600">
                <p>Inicie sessão ou crie uma conta gratuita para gerar a sua chave API Sandbox (500 pedidos/mês).</p>
                <div className="mt-3 flex justify-center gap-2">
                  <Link href="/login?redirect=/dados-api" className="rounded-lg bg-emerald-700 px-4 py-2 font-semibold text-white">
                    Entrar
                  </Link>
                  <Link href="/signup?redirect=/dados-api" className="rounded-lg border border-zinc-300 bg-white px-4 py-2 font-semibold text-zinc-800">
                    Criar Conta Grátis
                  </Link>
                </div>
              </div>
            ) : (
              <>
                <div className="grid gap-2.5 sm:grid-cols-3">
                  <input
                    type="text"
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Nome da Organização / Banco / Consultora"
                    className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                  />
                  <input
                    type="text"
                    value={label}
                    onChange={(e) => setLabel(e.target.value)}
                    placeholder="Etiqueta da Chave (ex.: Integração ERP)"
                    className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs"
                  />
                  <Button size="sm" loading={creating} onClick={() => void handleCreateKey()} className="bg-emerald-700 text-white hover:bg-emerald-800">
                    <Plus className="mr-1.5 h-3.5 w-3.5" />
                    Gerar Nova Chave API
                  </Button>
                </div>

                {newRawKey ? (
                  <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
                    <p className="font-bold">Chave gerada com sucesso (exibida apenas 1 vez):</p>
                    <div className="mt-2 flex items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 font-mono text-xs border border-amber-200">
                      <span className="break-all">{newRawKey}</span>
                      <button type="button" onClick={() => void handleCopyRawKey()} className="shrink-0 text-emerald-700">
                        {copiedKey ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>
                ) : null}

                <div className="divide-y divide-zinc-100 rounded-xl border border-zinc-200">
                  {keys.length === 0 ? (
                    <p className="p-4 text-center text-xs text-zinc-500">Ainda não criou nenhuma chave DaaS.</p>
                  ) : (
                    keys.map((k) => (
                      <div key={k.id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-xs">
                        <div>
                          <p className="font-bold text-zinc-900">
                            {k.label} · <span className="font-mono text-emerald-700">{k.key_prefix}…</span>
                          </p>
                          <p className="text-[11px] text-zinc-500">
                            {k.organization_name} · Plano <strong>{k.tier.toUpperCase()}</strong> · Uso:{" "}
                            <strong>{k.requests_this_month} / {k.monthly_quota}</strong> ·{" "}
                            {k.is_active ? "Activa" : "Revogada"}
                          </p>
                        </div>
                        {k.is_active ? (
                          <Button size="sm" variant="outline" onClick={() => void handleRevoke(k.id)}>
                            <Trash2 className="mr-1 h-3.5 w-3.5 text-rose-600" />
                            Revogar
                          </Button>
                        ) : null}
                      </div>
                    ))
                  )}
                </div>
              </>
            )}
          </Card>
        </section>
      </div>
    </MarketingShell>
  );
}
