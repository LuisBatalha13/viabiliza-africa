"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowLeft, ArrowRight, CheckCircle, Lightning, Scales, WarningCircle } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { MarketingShell } from "@/features/marketing/components/marketing-shell";
import { tri } from "@/i18n/tri";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type { QuickScreeningResponse } from "@/lib/types/decision";
import { cn } from "@/lib/utils/cn";

export default function InvestmentScreeningPage() {
  const { isAuthenticated } = useAuth();
  const { locale, intlLocale } = useI18n();
  const [projectName, setProjectName] = useState("");
  const [sector, setSector] = useState("industry");
  const [country, setCountry] = useState("AO");
  const [currency, setCurrency] = useState("USD");
  const [capex, setCapex] = useState("1500000");
  const [revenue, setRevenue] = useState("1800000");
  const [opex, setOpex] = useState("1150000");
  const [debtRatio, setDebtRatio] = useState("40");
  const [discountRate, setDiscountRate] = useState("14");
  const [horizonYears, setHorizonYears] = useState("5");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<QuickScreeningResponse | null>(null);

  async function handleRun(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await decisionApi.runScreening({
        project_name: projectName.trim() || "Nova Ideia de Investimento",
        sector,
        country,
        currency,
        initial_investment: Number(capex),
        annual_revenue_year1: Number(revenue),
        annual_opex_year1: Number(opex),
        debt_ratio: Number(debtRatio),
        discount_rate: Number(discountRate),
        horizon_years: Number(horizonYears),
      });
      setResult(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Verifique os valores numéricos informados.");
    } finally {
      setLoading(false);
    }
  }

  const fmt = (v: number, ccy: string) =>
    `${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)} ${ccy}`;

  const content = (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      {isAuthenticated ? (
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-zinc-600 transition hover:text-[#047857]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          {tri(locale, "Voltar ao Painel", "Back to Dashboard", "Retour au Tableau de bord")}
        </Link>
      ) : null}

      <div className="space-y-1.5">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-700">
          <Lightning className="h-4 w-4" weight="fill" />
          <span>
            {tri(
              locale,
              "Nível 1 · Triagem Gratuita PSAT (2 Minutos · Sem Registo)",
              "Level 1 · Free PSAT Screening (2 Minutes · No Sign-up)",
              "Niveau 1 · Tri Gratuit (2 Minutes · Sans Inscription)",
            )}
          </span>
        </div>
        <h1 className="font-display text-2xl font-bold text-zinc-900 sm:text-3xl">
          {tri(
            locale,
            "Investment Screening — Testar Ideia em 2 Minutos",
            "Investment Screening — Test an Idea in 2 Minutes",
            "Test d'Idée d'Investissement en 2 Minutes",
          )}
        </h1>
        <p className="text-sm text-zinc-600">
          {tri(
            locale,
            "Não fazemos os números justificar decisões — fazemos as evidências orientar decisões. Valide em 2 minutos VAL, TIR, DSCR, resistência a choques e pressupostos VDI.",
            "We don't make numbers justify decisions — we let evidence guide decisions. Test NPV, IRR, DSCR, stress resilience and VDI assumptions in 2 minutes.",
            "Testez en 2 minutes la VAN, le TRI, le DSCR et la résistance aux chocs avant d'investir.",
          )}
        </p>
      </div>

      <form onSubmit={(e) => void handleRun(e)}>
        <Card className="space-y-4 border-zinc-200 bg-white p-5 shadow-sm">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Nome do Projecto / Ideia</span>
              <input
                type="text"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="Ex.: Fábrica de Moagem no Huambo"
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs text-zinc-900"
              />
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Sector</span>
              <select
                value={sector}
                onChange={(e) => setSector(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs text-zinc-900"
              >
                <option value="industry">Indústria / Transformação</option>
                <option value="agroindustry">Agroindústria</option>
                <option value="agriculture">Agricultura</option>
                <option value="energy">Energia / Solar</option>
                <option value="logistics">Logística & Transportes</option>
                <option value="construction">Construção & Imobiliário</option>
                <option value="commerce">Comércio</option>
                <option value="technology">Tecnologia / Fintech</option>
                <option value="tourism">Turismo & Hotelaria</option>
                <option value="services">Serviços</option>
              </select>
            </label>
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1 text-xs">
                <span className="font-semibold text-zinc-700">País</span>
                <select
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-2 text-xs text-zinc-900"
                >
                  <option value="AO">Angola (AO)</option>
                  <option value="ZA">África do Sul (ZA)</option>
                  <option value="MZ">Moçambique (MZ)</option>
                  <option value="NA">Namíbia (NA)</option>
                  <option value="BW">Botswana (BW)</option>
                  <option value="ZM">Zâmbia (ZM)</option>
                  <option value="NG">Nigéria (NG)</option>
                  <option value="KE">Quénia (KE)</option>
                </select>
              </label>
              <label className="space-y-1 text-xs">
                <span className="font-semibold text-zinc-700">Moeda</span>
                <select
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                  className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-2 text-xs text-zinc-900"
                >
                  <option value="USD">USD</option>
                  <option value="AOA">AOA</option>
                  <option value="EUR">EUR</option>
                  <option value="ZAR">ZAR</option>
                  <option value="MZN">MZN</option>
                </select>
              </label>
            </div>

            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Investimento Inicial (CAPEX)</span>
              <input
                type="number"
                min="1"
                required
                value={capex}
                onChange={(e) => setCapex(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Receita Anual Estimada (Ano 1)</span>
              <input
                type="number"
                min="1"
                required
                value={revenue}
                onChange={(e) => setRevenue(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Custos Operacionais Anuais (OPEX)</span>
              <input
                type="number"
                min="0"
                required
                value={opex}
                onChange={(e) => setOpex(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>

            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Dívida Bancária (% CAPEX)</span>
              <input
                type="number"
                min="0"
                max="95"
                value={debtRatio}
                onChange={(e) => setDebtRatio(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Taxa Mínima / WACC (%)</span>
              <input
                type="number"
                min="1"
                max="60"
                value={discountRate}
                onChange={(e) => setDiscountRate(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>
            <label className="space-y-1 text-xs">
              <span className="font-semibold text-zinc-700">Horizonte (Anos)</span>
              <input
                type="number"
                min="3"
                max="15"
                value={horizonYears}
                onChange={(e) => setHorizonYears(e.target.value)}
                className="w-full rounded-lg border border-zinc-300 bg-white px-3 py-2 font-mono text-xs text-zinc-900"
              />
            </label>
          </div>

          <div className="flex justify-end pt-2">
            <Button type="submit" loading={loading} className="bg-emerald-700 text-white hover:bg-emerald-800">
              <Scales className="h-4 w-4" weight="bold" />
              {tri(locale, "Executar Triagem Independente", "Run Independent Screening", "Lancer le Tri")}
            </Button>
          </div>
        </Card>
      </form>

      {result ? (
        <Card className="space-y-4 border-zinc-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-zinc-200 pb-4">
            <div className="space-y-1">
              <span className="inline-flex items-center gap-1.5 rounded-md bg-emerald-700 px-2.5 py-0.5 font-mono text-xs font-bold text-white">
                {result.preliminary_decision}
              </span>
              <h2 className="text-base font-bold text-zinc-900">{result.decision_label}</h2>
              <p className="text-xs text-zinc-600">{result.next_stage_recommendation}</p>
            </div>
            <Link href={isAuthenticated ? "/projects/new" : "/signup?redirect=/projects/new"}>
              <Button size="sm" className="bg-zinc-900 text-white hover:bg-zinc-800">
                {isAuthenticated
                  ? tri(locale, "Converter em Estudo Completo", "Convert to Full Feasibility Study", "Convertir en Étude Complète")
                  : tri(locale, "Criar Conta Grátis & Exportar PDF Bancável", "Create Free Account & Export Bankable PDF", "Créer un Compte & Exporter PDF")}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {[
              ["VAL / VPL", fmt(result.key_metrics.vpl, result.currency)],
              ["TIR", result.key_metrics.tir_pct !== null ? `${result.key_metrics.tir_pct.toFixed(1)}%` : "N/D"],
              ["DSCR Mín.", result.key_metrics.dscr_min !== null ? `${result.key_metrics.dscr_min.toFixed(2)}x` : "—"],
              ["Payback", result.key_metrics.payback_years !== null ? `${result.key_metrics.payback_years.toFixed(1)} anos` : "N/D"],
              ["VIRI (Exp.)", `${result.viri_score.toFixed(1)} / 100`],
            ].map(([lbl, val]) => (
              <div key={lbl} className="rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3">
                <p className="text-[10px] font-semibold uppercase text-zinc-500">{lbl}</p>
                <p className="mt-0.5 font-mono text-sm font-bold text-zinc-900">{val}</p>
              </div>
            ))}
          </div>

          {result.red_flags.length > 0 ? (
            <div className="space-y-1.5 rounded-lg border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-950">
              <p className="flex items-center gap-1.5 font-bold">
                <WarningCircle className="h-4 w-4" weight="fill" />
                Alertas Detectados na Triagem ({result.red_flags.length})
              </p>
              <ul className="list-disc space-y-1 pl-5">
                {result.red_flags.map((rf, i) => (
                  <li key={i}>{rf}</li>
                ))}
              </ul>
            </div>
          ) : (
            <div className={cn("flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-900")}>
              <CheckCircle className="h-4 w-4 shrink-0" weight="fill" />
              <span>Nenhum critério eliminatório ou pressuposto inconsistente detectado nesta triagem preliminar.</span>
            </div>
          )}

          <p className="text-[11px] text-zinc-500">{result.disclaimer}</p>
        </Card>
      ) : null}
    </div>
  );

  return <MarketingShell>{content}</MarketingShell>;
}
