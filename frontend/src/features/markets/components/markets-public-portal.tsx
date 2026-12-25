"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ArrowDownRight, ArrowRight, ArrowUpRight, BarChart3, Building2, CheckCircle2, Clock, Globe2, Landmark, Lock, ShieldCheck, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { MarketingShell } from "@/features/marketing/components/marketing-shell";
import { LiveMarketsTickerBar } from "@/features/markets/components/live-ticker-bar";
import { ProprietaryIndicesExplorer } from "@/features/markets/components/proprietary-indices-explorer";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import { getPlanDescription, getPlanDisplayName } from "@/lib/data/pricing-plans";
import { periodLabel, periodSuffix, resolveDisplayAoa } from "@/lib/pricing/plan-price";
import type { PublicMarketsSnapshotResponse } from "@/lib/types/markets";
import type { BillingPeriod, SubscriptionPlan } from "@/lib/types/subscription";

const SUB_PERIODS: BillingPeriod[] = ["monthly", "semiannual", "yearly"];
const PASS_CYCLES: BillingPeriod[] = ["pass_24h", "pass_48h", "pass_72h", "pass_7d"];
const DISPLAY_CCYS = ["AOA", "USD", "ZAR", "EUR"] as const;

function fmtCompact(val: number | null | undefined, ccy: string, intlLocale: string): string {
  if (val == null || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${ccy}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${ccy}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${ccy}`;
  return `${val.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${ccy}`;
}

export function MarketsPublicPortal({ defaultExchange = "ALL" }: { defaultExchange?: string }) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [snapshot, setSnapshot] = useState<PublicMarketsSnapshotResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [currency, setCurrency] = useState<string>("AOA");
  const [exchange, setExchange] = useState<string>(defaultExchange);
  const [billingPeriod, setBillingPeriod] = useState<BillingPeriod>("monthly");
  const [passPlanCode, setPassPlanCode] = useState<"markets_investor" | "markets_institutional">("markets_investor");

  const loadSnapshot = useCallback(async () => {
    setLoading(true);
    try {
      const res = await marketsApi.getPublicSnapshot(currency, exchange);
      setSnapshot(res);
    } catch {
      // Fallback UI stays stable
    } finally {
      setLoading(false);
    }
  }, [currency, exchange]);

  useEffect(() => {
    void loadSnapshot();
  }, [loadSnapshot]);

  const bodivaCompanies = snapshot?.bodiva_companies ?? [];
  const listedCompanies = (snapshot?.companies ?? []).slice(0, 14);
  const angolaYields = (snapshot?.sovereign_yields ?? []).filter((y) => y.country === "AO");
  const sadcYields = (snapshot?.sovereign_yields ?? []).filter((y) => y.country !== "AO");
  const standalonePlans: SubscriptionPlan[] = snapshot?.standalone_plans ?? [];

  const passTargetPlan =
    standalonePlans.find((p) => p.code === passPlanCode) ?? standalonePlans[0] ?? null;

  return (
    <MarketingShell
      topTicker={
        <LiveMarketsTickerBar
          variant="public"
          companies={snapshot?.companies ?? bodivaCompanies}
          indices={snapshot?.indices ?? []}
          yields={snapshot?.sovereign_yields ?? []}
          fxRates={snapshot?.fx_snapshot?.rates}
          displayCurrency={snapshot?.display_currency || currency}
        />
      }
    >
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-[#111715]/95 backdrop-blur-2xl py-14 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-col gap-8 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-3xl space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-semibold text-[#6EE7B7]">
                <SlidersHorizontal className="h-3.5 w-3.5" />
                {t3(
                  "Módulo Independente · Subscrição Mensal & Passes 24h–7d",
                  "Standalone Terminal · Monthly Plans & 24h–7d Passes",
                  "Terminal Indépendant · Abonnements Mensuels & Pass 24h–7j",
                )}
              </div>
              <h1 className="font-display tracking-[-0.02em] text-3xl font-extrabold tracking-tight sm:text-5xl">
                ViabilizA+ <span className="text-[#B45309]">Markets</span>
              </h1>
              <p className="text-base leading-relaxed text-white/80 sm:text-lg">
                {t3(
                  "O terminal independente de dados bolsistas, dívida pública e macroeconomia de Angola (todas as 7 cotadas BODIVA + curva OT-NR) e mais 9 bolsas africanas (JSE, BVM, BSE, LuSE, NSX, SEM, NGX, CSE, BVC).",
                  "Independent capital markets terminal covering Angola (all 7 BODIVA equities + OT-NR yield curve) and 9 African exchanges (JSE, BVM, BSE, LuSE, NSX, SEM, NGX, CSE, BVC).",
                  "Le terminal indépendant des marchés de capitaux d'Angola (les 7 actions BODIVA + courbe OT-NR) et de 9 autres bourses africaines.",
                )}
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <a
                  href="#precos"
                  className="inline-flex items-center gap-2 rounded-xl bg-[#B45309] px-5 py-3 text-sm font-bold text-[#07162c] shadow-lg transition hover:bg-[#fbbf24]"
                >
                  {t3("Subscrever Mensalidade ou Passe", "Subscribe Monthly or Pass", "S'abonner ou Prendre un Pass")}
                  <ArrowRight className="h-4 w-4" />
                </a>
                <Link
                  href="/mercados"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-5 py-3 text-sm font-bold text-white transition hover:bg-white/20"
                >
                  <BarChart3 className="h-4 w-4 text-[#6EE7B7]" />
                  {t3("Entrar no Terminal Completo", "Open Full Terminal", "Ouvrir le Terminal Complet")}
                </Link>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:w-96">
              <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur">
                <p className="text-[11px] uppercase tracking-wider text-white/60">BODIVA MBA</p>
                <p className="mt-1 text-2xl font-extrabold text-white">
                  {bodivaCompanies.length || 7} {t3("Acções", "Equities", "Actions")}
                </p>
                <p className="text-xs text-[#6EE7B7]">BAI · BFA · SBA · BCGA · UNITEL · ENSA · BODIVA</p>
              </div>
              <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur">
                <p className="text-[11px] uppercase tracking-wider text-white/60">
                  {t3("SADC & África", "SADC & Africa", "SADC & Afrique")}
                </p>
                <p className="mt-1 text-2xl font-extrabold text-[#B45309]">
                  {snapshot?.exchanges?.length || 10} {t3("Bolsas", "Exchanges", "Bourses")}
                </p>
                <p className="text-xs text-white/75">AOA · USD · ZAR · EUR</p>
              </div>
              <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur">
                <p className="text-[11px] uppercase tracking-wider text-white/60">
                  {t3("Dívida Soberana", "Sovereign Debt", "Dette Souveraine")}
                </p>
                <p className="mt-1 text-2xl font-extrabold text-white">
                  {angolaYields.length || 10} {t3("Prazos", "Tenors", "Échéances")}
                </p>
                <p className="text-xs text-white/75">
                  {t3("BT 91D–364D · OT-NR 2A–10A", "BT 91D–364D · OT-NR 2Y–10Y", "BT 91J–364J · OT-NR 2A–10A")}
                </p>
              </div>
              <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur">
                <p className="text-[11px] uppercase tracking-wider text-white/60">
                  {t3("Acesso Rápido", "Quick Access", "Accès Rapide")}
                </p>
                <p className="mt-1 text-2xl font-extrabold text-[#6EE7B7]">
                  {t3("24h – 7d", "24h – 7d", "24h – 7j")}
                </p>
                <p className="text-xs text-white/75">Multicaixa Express · Ref.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Live Preview Board + Yield Curve */}
      <section className="mx-auto max-w-7xl space-y-8 px-4 py-12 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-display tracking-[-0.02em] text-2xl font-bold text-[#0a1a2e]">
              {t3("Painel Público de Cotações (BODIVA & SADC)", "Public Market Board (BODIVA & SADC)", "Tableau Public des Cotations (BODIVA & SADC)")}
            </h2>
            <p className="text-sm text-zinc-600">
              {t3(
                "Clique em qualquer ticker para abrir a ficha pública SEO do emitente ou filtre por bolsa africana.",
                "Click any ticker for the public issuer profile or filter by African exchange.",
                "Cliquez sur un ticker pour ouvrir la fiche publique de l'émetteur ou filtrez par bourse africaine.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={exchange}
              onChange={(e) => setExchange(e.target.value)}
              className="h-9 rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold text-zinc-800"
            >
              <option value="ALL">{t3("Todas as 10 Bolsas", "All 10 Exchanges", "Les 10 Bourses")}</option>
              {(snapshot?.exchanges ?? []).map((ex) => (
                <option key={ex.code} value={ex.code}>
                  {ex.code} ({ex.listed_count})
                </option>
              ))}
            </select>
            <div className="flex rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-0.5">
              {DISPLAY_CCYS.map((ccy) => (
                <button
                  key={ccy}
                  type="button"
                  onClick={() => setCurrency(ccy)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-bold transition ${
                    currency === ccy ? "bg-[#047857] text-white" : "text-zinc-600 hover:bg-zinc-100"
                  }`}
                >
                  {ccy}
                </button>
              ))}
            </div>
          </div>
        </div>

        {loading && !snapshot ? (
          <PageLoader layout="section" />
        ) : (
          <div className="space-y-6">
            {snapshot?.indices && snapshot.indices.length > 0 ? (
              <ProprietaryIndicesExplorer indices={snapshot.indices} isPublic />
            ) : null}

            <div className="grid gap-6 lg:grid-cols-3">
            <Card className="overflow-hidden border-zinc-200 bg-white p-0 lg:col-span-2">
              <div className="border-b border-zinc-200 bg-zinc-50 px-4 py-3 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-zinc-700">
                  {t3("Acções Admitidas & Múltiplos", "Listed Equities & Multiples", "Actions Cotées & Multiples")}
                </span>
                <Badge variant="info">{currency}</Badge>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[600px] border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-zinc-200 bg-zinc-50/70 text-[11px] font-semibold uppercase text-zinc-500">
                      <th className="px-2.5 py-2.5 text-left">{t3("Ticker / Emitente", "Ticker / Issuer", "Ticker / Émetteur")}</th>
                      <th className="px-2 py-2.5 text-left">{t3("Bolsa", "Exch.", "Bourse")}</th>
                      <th className="px-2 py-2.5 text-right">{t3("Fecho", "Close", "Clôture")}</th>
                      <th className="px-2 py-2.5 text-right">{t3("Var. %", "Chg %", "Var. %")}</th>
                      <th className="px-2 py-2.5 text-right">P/E · EV</th>
                      <th className="px-2.5 py-2.5 text-right">Market Cap</th>
                    </tr>
                  </thead>
                  <tbody>
                    {listedCompanies.map((c) => {
                      const isPos = c.change_pct >= 0;
                      return (
                        <tr key={c.ticker} className="border-b border-zinc-100 hover:bg-zinc-50">
                          <td className="px-2.5 py-2.5">
                            <Link href={`/bolsa/${c.ticker}`} className="font-bold text-[#0B2265] hover:underline">
                              {c.ticker}
                            </Link>
                            <p className="max-w-[165px] truncate text-[11px] text-zinc-500">{c.company_name}</p>
                          </td>
                          <td className="px-2 py-2.5">
                            <Badge variant={c.exchange_code === "BODIVA" ? "warning" : "default"}>
                              {c.exchange_code}
                            </Badge>
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono font-semibold text-zinc-900 whitespace-nowrap">
                            {c.price_display.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {currency}
                            <span className="block text-[10px] font-normal text-zinc-400">
                              {c.latest_price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {c.currency}
                            </span>
                          </td>
                          <td className={`px-2 py-2.5 text-right font-semibold tabular-nums whitespace-nowrap ${isPos ? "text-emerald-700" : "text-rose-600"}`}>
                            <span className="inline-flex items-center gap-0.5">
                              {isPos ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
                              {isPos ? "+" : ""}
                              {c.change_pct.toFixed(2)}%
                            </span>
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-zinc-700 whitespace-nowrap">
                            {c.pe_ratio ? `${c.pe_ratio.toFixed(1)}x` : "—"} · {c.ev_ebitda ? `${c.ev_ebitda.toFixed(1)}x` : "—"}
                          </td>
                          <td className="px-2.5 py-2.5 text-right font-mono text-zinc-800 whitespace-nowrap">
                            {fmtCompact(c.market_cap_display, currency, intlLocale)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Card>

            {/* Sovereign Debt Curve Card */}
            <Card className="border-zinc-200 bg-white p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Landmark className="h-4 w-4 text-[#0B2265]" />
                  <h3 className="text-sm font-bold text-[#0a1a2e]">
                    {t3("Curva Soberana BODIVA (OT-NR & BT)", "BODIVA Sovereign Curve (OT-NR & BT)", "Courbe Souveraine BODIVA")}
                  </h3>
                </div>
                <Badge variant="warning">AOA · USD</Badge>
              </div>
              <div className="space-y-1.5 max-h-[410px] overflow-y-auto pr-1">
                {angolaYields.map((y) => (
                  <div key={y.instrument_code} className="flex items-center justify-between rounded-lg border border-zinc-100 bg-zinc-50 px-3 py-2 text-xs">
                    <div>
                      <p className="font-bold text-[#0B2265]">{y.instrument_code}</p>
                      <p className="text-[11px] text-zinc-500">
                        {y.maturity_years < 1
                          ? `${Math.round(y.maturity_years * 365)}${t3("d", "d", "j")}`
                          : `${y.maturity_years}${t3("A", "Y", "A")}`} · {y.currency}
                      </p>
                    </div>
                    <div className="text-right font-mono">
                      <p className="font-bold text-emerald-700">{y.yield_pct.toFixed(2)}%</p>
                      <p className="text-[10px] text-zinc-500">
                        {t3("Cupão", "Coupon", "Coupon")} {y.coupon_pct ? `${y.coupon_pct.toFixed(2)}%` : t3("Zero", "Zero", "Zéro")}
                      </p>
                    </div>
                  </div>
                ))}
                {sadcYields.slice(0, 4).map((y) => (
                  <div key={y.instrument_code} className="flex items-center justify-between rounded-lg border border-zinc-100 px-3 py-2 text-xs">
                    <div>
                      <p className="font-semibold text-zinc-800">{y.instrument_code}</p>
                      <p className="text-[11px] text-zinc-500">{y.exchange_code} · {y.country}</p>
                    </div>
                    <p className="font-mono font-bold text-zinc-800">{y.yield_pct.toFixed(2)}%</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
          </div>
        )}
      </section>

      {/* Arquitectura 2 Motores & Capacidades Institucionais */}
      <section className="mx-auto max-w-7xl px-4 pb-10 sm:px-6">
        <div className="rounded-3xl border border-slate-200 bg-gradient-to-br from-slate-50 via-white to-emerald-50/40 p-6 sm:p-8 space-y-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-widest text-[#047857]">
                {t3("Arquitectura Dual · Terminal Completo", "Dual-Engine Architecture · Full Terminal", "Architecture Duale · Terminal Complet")}
              </p>
              <h2 className="mt-1 font-display tracking-[-0.02em] text-2xl font-bold text-[#0a1a2e]">
                {t3(
                  "Da Bolsa à Economia Real: Inteligência Quantitativa & Viabilidade",
                  "Capital Markets to Real Economy: Quant Analytics & Feasibility",
                  "Des Marchés à l'Économie Réelle : Quant & Faisabilité",
                )}
              </h2>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link href="/mercados">
                <Button size="sm" variant="primary">
                  {t3("Abrir Terminal Completo", "Open Full Terminal", "Ouvrir Terminal")}
                  <ArrowRight className="ml-1.5 h-3.5 w-3.5" />
                </Button>
              </Link>
              <Link href="/academia">
                <Button size="sm" variant="outline">
                  {t3("Academia & Validation Lab", "Academy & Validation Lab", "Académie & Validation Lab")}
                </Button>
              </Link>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4 text-xs space-y-1.5">
              <Badge variant="info">Motor 1 · Carteiras</Badge>
              <p className="font-bold text-sm text-[#0B2265]">
                {t3("Markowitz + IAC Lei 14/25", "Markowitz + Law 14/25 Tax", "Markowitz + Fiscalité")}
              </p>
              <p className="text-slate-600 leading-relaxed">
                {t3(
                  "Fronteira eficiente (20 pontos), Bootstrap (100 simulações), taxa livre de risco Nelson-Siegel/BNA, liquidez (dias p/ sair) e limite de exposição ao Estado.",
                  "20-point efficient frontier, 100-run bootstrap, Nelson-Siegel/BNA risk-free bridge, exit liquidity days, and sovereign concentration caps.",
                  "Frontière efficiente, bootstrap 100 simulations, taux sans risque Nelson-Siegel/BNA et liquidité.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4 text-xs space-y-1.5">
              <Badge variant="warning">Motor 1 · Risco</Badge>
              <p className="font-bold text-sm text-[#0B2265]">
                {t3("VaR 99% · CVaR · Stress FX", "VaR 99% · CVaR · FX Stress", "VaR 99% · CVaR · Stress FX")}
              </p>
              <p className="text-slate-600 leading-relaxed">
                {t3(
                  "Value-at-Risk 1d/10d, Expected Shortfall, choque cambial USD/AOA (±15%/±30%), HHI por bolsa e curva soberana Nelson-Siegel com spreads em p.b.",
                  "1d/10d VaR, Expected Shortfall, USD/AOA stress testing (±15%/±30%), exchange HHI, and Nelson-Siegel yield curve spreads in bps.",
                  "VaR 1j/10j, Expected Shortfall, stress de change et courbe souveraine Nelson-Siegel.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4 text-xs space-y-1.5">
              <Badge variant="success">Motor 1 · Macro & Research</Badge>
              <p className="font-bold text-sm text-[#0B2265]">
                {t3("Research Hub & AEO 29 Países", "Research Hub & 29-Country AEO", "Research Hub & AEO 29 Pays")}
              </p>
              <p className="text-slate-600 leading-relaxed">
                {t3(
                  "Fichas institucionais BODIVA/SADC, notas analíticas com preço-alvo, alertas BNA/CMC e scorecard macroeconómico pan-africano exportável em PDF.",
                  "Institutional BODIVA/SADC research briefs, analyst thesis notes, regulatory alerts, and 29-country macro outlook PDF.",
                  "Notes de recherche BODIVA/SADC, veille réglementaire et scores macroéconomiques 29 pays.",
                )}
              </p>
            </div>
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs space-y-1.5">
              <Badge variant="success">Motor 2 · Economia Real</Badge>
              <p className="font-bold text-sm text-[#047857]">
                {t3("Ponte Viabilidade & V-MICO", "Feasibility & V-MICO Bridge", "Pont Faisabilité & V-MICO")}
              </p>
              <p className="text-slate-700 leading-relaxed">
                {t3(
                  "Compare a rentabilidade esperada em Bolsa vs TIR/VAL de projectos reais, injecte WACC no IPO & Valuation e receba alertas V-MICO no InvestControl 360.",
                  "Benchmark listed equity returns directly against real-economy project IRR/NPV, IPO WACC, and InvestControl 360 cost execution.",
                  "Comparez rendements boursiers et TRI/VAN de projets réels via ViabilizA+ et InvestControl 360.",
                )}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Standalone Commercial Plans & 24h-7d Passes */}
      <section id="precos" className="border-t border-zinc-200 bg-white py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-10">
          <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <p className="text-xs font-bold uppercase tracking-widest text-[#047857]">
                {t3("Acesso Independente · AppyPay / Multicaixa Express", "Standalone Access · AppyPay / Multicaixa Express", "Accès Indépendant · AppyPay / Multicaixa Express")}
              </p>
              <h2 className="mt-1 font-display tracking-[-0.02em] text-3xl font-bold text-[#0a1a2e]">
                {t3("Subscrições Mensais & Passes Rápidos", "Monthly Subscriptions & Short Passes", "Abonnements Mensuels & Pass Courts")}
              </h2>
              <p className="mt-1 text-sm text-zinc-600">
                {t3(
                  "Utilize o ViabilizA+ Markets sem precisar de contratar o módulo de Estudos de Viabilidade. Subscrições renováveis ou passes de 24h, 48h, 72h e 7 dias.",
                  "Use ViabilizA+ Markets standalone without subscribing to Feasibility Studies. Recurring monthly/annual plans or 24h, 48h, 72h, and 7-day passes.",
                  "Utilisez ViabilizA+ Markets en autonomie avec abonnements mensuels ou pass 24h, 48h, 72h et 7 jours.",
                )}
              </p>
            </div>
            <div className="inline-flex rounded-xl border border-zinc-200 bg-zinc-100 p-1">
              {SUB_PERIODS.map((per) => (
                <button
                  key={per}
                  type="button"
                  onClick={() => setBillingPeriod(per)}
                  className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
                    billingPeriod === per ? "bg-[#047857] text-white shadow-sm" : "text-zinc-600 hover:text-zinc-900"
                  }`}
                >
                  {periodLabel(per, locale)}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {standalonePlans.map((plan) => {
              const { pay } = resolveDisplayAoa(plan, billingPeriod, null);
              const isInst = plan.code === "markets_institutional";
              return (
                <Card
                  key={plan.code}
                  className={`flex flex-col justify-between rounded-3xl border p-6 ${
                    isInst
                      ? "border-[#047857]/30 bg-[#111715]/95 backdrop-blur-2xl text-white shadow-xl"
                      : "border-zinc-200 bg-[#f8faf9] text-zinc-900"
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant={isInst ? "warning" : "info"}>
                        {isInst
                          ? t3("Bancos · Corretoras · Fundos", "Banks · Brokers · Funds", "Banques · Courtiers · Fonds")
                          : t3("Investidor Individual", "Individual Investor", "Investisseur Individuel")}
                      </Badge>
                      <span className={`text-xs font-semibold ${isInst ? "text-[#6EE7B7]" : "text-[#047857]"}`}>
                        {plan.max_users === 1
                          ? t3("1 utilizador", "1 user", "1 utilisateur")
                          : t3(`Até ${plan.max_users} utilizadores`, `Up to ${plan.max_users} users`, `Jusqu'à ${plan.max_users} utilisateurs`)}
                      </span>
                    </div>
                    <h3 className="mt-3 font-display tracking-[-0.02em] text-2xl font-bold">
                      {getPlanDisplayName(plan, locale)}
                    </h3>
                    <p className={`mt-1.5 text-sm ${isInst ? "text-white/75" : "text-zinc-600"}`}>
                      {getPlanDescription(plan as never, locale)}
                    </p>

                    <div className="mt-5 flex items-baseline gap-1.5">
                      <span className="font-display tracking-[-0.02em] text-4xl font-extrabold tabular-nums">
                        {pay.toLocaleString(intlLocale)}
                      </span>
                      <span className={`text-sm font-medium ${isInst ? "text-white/75" : "text-zinc-500"}`}>
                        {periodSuffix(billingPeriod, locale)}
                      </span>
                    </div>

                    <ul className={`mt-5 space-y-2 text-xs ${isInst ? "text-white/85" : "text-zinc-700"}`}>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                        {t3("Todas as 7 cotadas BODIVA + 9 bolsas africanas (10 bolsas)", "All 7 BODIVA equities + 9 African exchanges", "Les 7 actions BODIVA + 9 bourses africaines")}
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                        {t3("Curva de dívida pública BT / OT-NR / OT-ME + Screener de múltiplos", "BT / OT-NR / OT-ME yield curve + multiples screener", "Courbe souveraine BT / OT-NR + screener")}
                      </li>
                      <li className="flex items-center gap-2">
                        {isInst ? <CheckCircle2 className="h-4 w-4 text-emerald-600" /> : <Lock className="h-4 w-4 text-zinc-400" />}
                        {t3(
                          "Observatório AEO, simulador macro/fiscal, importação CSV BODIVA & PDF",
                          "AEO Observatory, fiscal/macro simulator, BODIVA CSV ingest & PDF",
                          "Observatoire AEO, simulateur macro, import BODIVA & PDF",
                        )}
                      </li>
                    </ul>
                  </div>

                  <div className="mt-6 pt-4 border-t border-current/10">
                    <Link href={`/planos/checkout?plan=${plan.code}&cycle=${billingPeriod}&currency=AOA`}>
                      <Button className="w-full justify-center" variant={isInst ? "secondary" : "primary"}>
                        {t3("Activar via Multicaixa Express / Ref.", "Activate via Multicaixa Express / Ref.", "Activer via Multicaixa / Réf.")}
                        <ArrowRight className="ml-2 h-4 w-4" />
                      </Button>
                    </Link>
                  </div>
                </Card>
              );
            })}
          </div>

          {/* Short Passes 24h / 48h / 72h / 7 dias */}
          <div className="rounded-3xl border border-zinc-200 bg-[#f8faf9] p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-2.5">
                <Clock className="h-5 w-5 text-[#0B2265]" />
                <div>
                  <h3 className="text-base font-bold text-[#0a1a2e]">
                    {t3("Passes de Acesso Temporário (24h · 48h · 72h · 7 Dias)", "Short Access Passes (24h · 48h · 72h · 7 Days)", "Pass d'Accès Rapide (24h · 48h · 72h · 7 Jours)")}
                  </h3>
                  <p className="text-xs text-zinc-600">
                    {t3("Ideal para reuniões de conselho, análises pontuais de emitentes ou tomada de decisão rápida.", "Ideal for committee sessions, issuer due diligence, or fast research.", "Idéal pour comités ou analyses ponctuelles d'émetteurs.")}
                  </p>
                </div>
              </div>
              <div className="inline-flex rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-1">
                <button
                  type="button"
                  onClick={() => setPassPlanCode("markets_investor")}
                  className={`rounded-lg px-3 py-1 text-xs font-bold ${passPlanCode === "markets_investor" ? "bg-[#047857] text-white" : "text-zinc-600"}`}
                >
                  {t3("Passes Investidor", "Investor Passes", "Pass Investisseur")}
                </button>
                <button
                  type="button"
                  onClick={() => setPassPlanCode("markets_institutional")}
                  className={`rounded-lg px-3 py-1 text-xs font-bold ${passPlanCode === "markets_institutional" ? "bg-[#047857] text-white" : "text-zinc-600"}`}
                >
                  {t3("Passes Institucional", "Institutional Passes", "Pass Institutionnel")}
                </button>
              </div>
            </div>

            {passTargetPlan ? (
              <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {PASS_CYCLES.map((cycle) => {
                  const { pay } = resolveDisplayAoa(passTargetPlan, cycle, null);
                  return (
                    <Link
                      key={cycle}
                      href={`/planos/checkout?plan=${passTargetPlan.code}&cycle=${cycle}&currency=AOA`}
                      className="group rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 transition hover:border-[#047857]/30 hover:shadow-md"
                    >
                      <p className="text-xs font-bold uppercase tracking-wider text-zinc-500">
                        {periodLabel(cycle, locale)}
                      </p>
                      <p className="mt-1.5 font-display tracking-[-0.02em] text-2xl font-extrabold text-[#0B2265]">
                        {pay.toLocaleString(intlLocale)} <span className="text-sm font-semibold text-zinc-500">AOA</span>
                      </p>
                      <p className="mt-2 inline-flex items-center gap-1 text-xs font-bold text-[#047857] group-hover:underline">
                        {t3("Comprar Passe", "Buy Pass", "Acheter Pass")}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </p>
                    </Link>
                  );
                })}
              </div>
            ) : null}
          </div>

          {snapshot?.disclaimer ? (
            <div className="flex items-start gap-2.5 rounded-2xl border border-zinc-200 bg-zinc-50 p-4 text-xs text-zinc-600">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#047857]" />
              <p>
                {locale === "pt"
                  ? snapshot.disclaimer
                  : t3(
                      snapshot.disclaimer,
                      "Post-close market data consolidated from official exchange bulletins (BODIVA / Central Banks) and delayed 15m/EOD regional feeds for corporate valuation & research.",
                      "Données post-clôture consolidées à partir des bulletins officiels (BODIVA / Banques Centrales) et des flux régionaux pour l'analyse et l'évaluation d'entreprise.",
                    )}
              </p>
            </div>
          ) : null}
        </div>
      </section>
    </MarketingShell>
  );
}
