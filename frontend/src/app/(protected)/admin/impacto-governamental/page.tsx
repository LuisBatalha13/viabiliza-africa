"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Briefcase, Download, FileSpreadsheet, Landmark, RefreshCw, ShieldCheck, Users } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  institutionalFrontsApi,
  type GovImpactGroupRow,
  type GovImpactSummaryResponse,
} from "@/lib/api/institutional-fronts-api";
import { ApiError } from "@/lib/api/http-client";

export default function AdminGovernmentImpactPage() {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [country, setCountry] = useState("ALL");
  const [sector, setSector] = useState("all");
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<"pdf" | "xlsx" | null>(null);
  const [data, setData] = useState<GovImpactSummaryResponse | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await institutionalFrontsApi.getGovImpactSummary({ country, sector });
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar impacto governamental.", "Failed to load impact.", "Erreur."));
    } finally {
      setLoading(false);
    }
  }, [country, sector, t3]);

  useEffect(() => {
    void load();
  }, [load]);

  const fmtInt = (v: number) => new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v);
  const fmtUsd = (v: number) => `$${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)}`;

  async function handleExport(fmt: "pdf" | "xlsx") {
    setExporting(fmt);
    try {
      await institutionalFrontsApi.downloadGovImpact(fmt, { country, sector });
      toast.success(t3(`Boletim ${fmt.toUpperCase()} exportado com selo SHA-256!`, `${fmt.toUpperCase()} bulletin exported!`, `Bulletin ${fmt.toUpperCase()} exporté !`));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao exportar boletim.");
    } finally {
      setExporting(null);
    }
  }

  function renderTable(title: string, rows: GovImpactGroupRow[]) {
    return (
      <Card className="overflow-hidden p-5">
        <h3 className="text-sm font-bold text-zinc-900">{title}</h3>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-xs">
            <thead className="border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
              <tr>
                <th className="px-3 py-2">Recorte</th>
                <th className="px-3 py-2 text-right">Projectos</th>
                <th className="px-3 py-2 text-right">Empregos Directos (A Gerar)</th>
                <th className="px-3 py-2 text-right">Indirectos</th>
                <th className="px-3 py-2 text-right">Em Execução (Gerados)</th>
                <th className="px-3 py-2 text-right">CAPEX (USD)</th>
                <th className="px-3 py-2 text-right">Impostos/Ano (USD)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-3 py-5 text-center text-zinc-500">
                    Sem projectos neste filtro.
                  </td>
                </tr>
              ) : (
                rows.map((r) => (
                  <tr key={r.group} className={r.k_suppressed ? "bg-amber-50/50 text-amber-950" : "hover:bg-zinc-50"}>
                    <td className="px-3 py-2 font-semibold">{r.group}</td>
                    <td className="px-3 py-2 text-right font-mono">{fmtInt(r.projects_count)}</td>
                    <td className="px-3 py-2 text-right font-mono font-bold text-emerald-700">{fmtInt(r.direct_jobs_planned)}</td>
                    <td className="px-3 py-2 text-right font-mono">{fmtInt(r.indirect_jobs_planned)}</td>
                    <td className="px-3 py-2 text-right font-mono font-semibold">{fmtInt(r.direct_jobs_realized)}</td>
                    <td className="px-3 py-2 text-right font-mono">{fmtUsd(r.capex_usd)}</td>
                    <td className="px-3 py-2 text-right font-mono">{fmtUsd(r.estimated_annual_tax_usd)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-4 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">
            <Landmark className="h-4 w-4" />
            {t3("Colaboração com Governos & Estado · k ≥ 5 APD/POPIA", "Government & State Impact Intelligence · k ≥ 5", "Impact Économique & Emploi · k ≥ 5")}
          </p>
          <h1 className="mt-1 text-2xl font-bold text-zinc-900">
            {t3("Observatório de Impacto Económico & Empregos Gerados", "Economic Impact & Employment Observatory", "Observatoire d'Impact Économique & Emplois")}
          </h1>
          <p className="mt-1 max-w-3xl text-xs text-zinc-600">
            {t3(
              "Estatísticas agregadas e anonimizadas (supressão obrigatória k ≥ 5) de empregos a gerar, empregos em execução, CAPEX mobilizado e receita fiscal para entrega a Ministérios, AIPEX, INE e Governos SADC.",
              "Aggregated and anonymized statistics (mandatory k ≥ 5 suppression) of planned vs. realized jobs, mobilized CAPEX and fiscal revenue for Ministries, AIPEX and SADC Governments.",
              "Statistiques agrégées et anonymisées (k ≥ 5) des emplois créés et à créer pour les Gouvernements.",
            )}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="rounded-lg border border-zinc-300 bg-white px-3 py-2 text-xs font-semibold"
          >
            <option value="ALL">Todos os 30 Países (África)</option>
            <option value="AO">Angola (AO)</option>
            <option value="ZA">África do Sul (ZA)</option>
            <option value="MZ">Moçambique (MZ)</option>
            <option value="NA">Namíbia (NA)</option>
            <option value="BW">Botswana (BW)</option>
            <option value="NG">Nigéria (NG)</option>
            <option value="KE">Quénia (KE)</option>
          </select>
          <Button size="sm" variant="outline" loading={exporting === "xlsx"} onClick={() => void handleExport("xlsx")}>
            <FileSpreadsheet className="mr-1.5 h-3.5 w-3.5 text-emerald-700" />
            Excel (.xlsx)
          </Button>
          <Button size="sm" loading={exporting === "pdf"} onClick={() => void handleExport("pdf")} className="bg-emerald-700 text-white hover:bg-emerald-800">
            <Download className="mr-1.5 h-3.5 w-3.5" />
            Boletim PDF
          </Button>
          <Button size="sm" variant="outline" onClick={() => void load()}>
            <RefreshCw className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {loading || !data ? (
        <PageLoader />
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="p-4">
              <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-zinc-500">
                <Users className="h-3.5 w-3.5 text-emerald-700" />
                Total Empregos a Gerar
              </p>
              <p className="mt-1 font-mono text-2xl font-extrabold text-emerald-700">
                {fmtInt(data.headline.total_jobs_planned)}
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {fmtInt(data.headline.direct_jobs_planned)} directos + {fmtInt(data.headline.indirect_jobs_planned)} indirectos
              </p>
            </Card>
            <Card className="p-4">
              <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-zinc-500">
                <Briefcase className="h-3.5 w-3.5 text-sky-700" />
                Empregos em Execução (Gerados)
              </p>
              <p className="mt-1 font-mono text-2xl font-extrabold text-zinc-900">
                {fmtInt(data.headline.total_jobs_realized)}
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {fmtInt(data.headline.executing_projects)} projectos em execução / financiados
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-[11px] font-bold uppercase text-zinc-500">CAPEX Privado Mobilizado</p>
              <p className="mt-1 font-mono text-2xl font-extrabold text-zinc-900">
                {fmtUsd(data.headline.capex_mobilized_usd)}
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">
                {fmtInt(data.headline.total_projects)} estudos na amostra
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-[11px] font-bold uppercase text-zinc-500">Receita Fiscal Estimada / Ano</p>
              <p className="mt-1 font-mono text-2xl font-extrabold text-zinc-900">
                {fmtUsd(data.headline.estimated_annual_tax_usd)}
              </p>
              <p className="mt-1 text-[11px] text-zinc-500">II + IVA + IRT em operação plena</p>
            </Card>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50/60 px-4 py-2.5 text-xs text-emerald-950">
            <span className="inline-flex items-center gap-1.5 font-semibold">
              <ShieldCheck className="h-4 w-4 text-emerald-700" />
              Anonimização Activa k ≥ {data.privacy_governance.k_anonymity_threshold} · {data.privacy_governance.standard}
            </span>
            <span className="font-mono text-[10px] text-emerald-800">SHA-256: {data.audit_sha256.slice(0, 24)}…</span>
          </div>

          {renderTable("Distribuição por Província (Supressão k ≥ 5)", data.by_province)}
          {renderTable("Distribuição por Sector Económico (Supressão k ≥ 5)", data.by_sector)}
          {country === "ALL" ? renderTable("Distribuição por País (Supressão k ≥ 5)", data.by_country) : null}
        </>
      )}
    </div>
  );
}
