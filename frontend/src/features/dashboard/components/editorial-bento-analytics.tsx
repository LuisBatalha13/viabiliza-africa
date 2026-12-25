"use client";

import { CheckCircle, Clock, ShieldCheck, TrendUp } from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { DashboardMetrics } from "@/features/dashboard/lib/dashboard-analytics";
import type { Project } from "@/lib/types/project";

interface EditorialBentoAnalyticsProps {
  projects: Project[];
  metrics: DashboardMetrics;
  counts: {
    bankReady: number;
    analyzed: number;
    budgeted: number;
    draft: number;
  };
}

function MiniDonut({
  segments,
}: {
  segments: Array<{ pct: number; color: string }>;
}) {
  const r = 26;
  const c = 2 * Math.PI * r;
  let acc = 0;

  return (
    <svg viewBox="0 0 72 72" className="h-[68px] w-[68px] shrink-0 -rotate-90" aria-hidden>
      <circle cx="36" cy="36" r={r} fill="none" stroke="var(--bento-track)" strokeWidth="10" />
      {segments.map((seg, i) => {
        const dash = (Math.max(0, seg.pct) / 100) * c;
        const offset = -acc;
        acc += dash;
        if (dash <= 0.1) return null;
        return (
          <circle
            key={i}
            cx="36"
            cy="36"
            r={r}
            fill="none"
            stroke={seg.color}
            strokeWidth="10"
            strokeDasharray={`${dash} ${c - dash}`}
            strokeDashoffset={offset}
          />
        );
      })}
    </svg>
  );
}

export function EditorialBentoAnalytics({
  projects,
  metrics,
  counts,
}: EditorialBentoAnalyticsProps) {
  const { locale } = useI18n();
  const total = Math.max(1, counts.bankReady + counts.analyzed + counts.budgeted + counts.draft);
  const pctReady = Math.round((counts.bankReady / total) * 100);
  const pctAnalyzed = Math.round((counts.analyzed / total) * 100);
  const pctBudgeted = Math.round((counts.budgeted / total) * 100);
  const pctDraft = Math.max(0, 100 - pctReady - pctAnalyzed - pctBudgeted);

  const barProjects = projects.slice(0, 7);
  const maxCapex = Math.max(
    1,
    ...barProjects.map((p) => parseFloat(p.investment_amount || "0") || 0),
  );

  const trendPoints = metrics.monthlyTrend.slice(-6);
  const maxTrend = Math.max(1, ...trendPoints.map((m) => m.projects || 0), 4);
  const polylinePts = trendPoints
    .map((m, idx) => {
      const x = 12 + (idx / Math.max(1, trendPoints.length - 1)) * 136;
      const y = 52 - ((m.projects || 0) / maxTrend) * 38;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const sectors = metrics.sectorBreakdown.slice(0, 4);
  const sectorTotal = Math.max(1, sectors.reduce((s, x) => s + x.count, 0));
  const sectorPalette = ["var(--bento-ink)", "#047857", "#6B7570", "#94A39B"];

  return (
    <div className="space-y-3">
      <div className="va-bento-card p-4">
        <div className="mb-3 flex items-center justify-between">
          <p className="font-display text-[11px] font-bold uppercase tracking-[0.12em] text-[#111312]">
            {tri(locale, "Analítica do Portfólio", "Portfolio Analytics", "Analytique du Portefeuille")}
          </p>
          <span className="font-mono text-[10px] font-medium text-[#6B7570] tabular-nums">
            {metrics.totalProjects} {tri(locale, "estudos", "studies", "études")}
          </span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {/* 1. Status Donut */}
          <div className="space-y-2">
            <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
              {tri(locale, "Estado dos Estudos", "Studies Overview", "État des Études")}
            </p>
            <div className="flex items-center gap-3">
              <MiniDonut
                segments={[
                  { pct: pctReady, color: "var(--bento-ink)" },
                  { pct: pctAnalyzed, color: "#047857" },
                  { pct: pctBudgeted, color: "#6B7570" },
                  { pct: pctDraft, color: "var(--bento-track)" },
                ]}
              />
              <div className="min-w-0 flex-1 space-y-1 text-[11px]">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-[#111312]">
                    <span className="h-2 w-2 rounded-full bg-[#0F1312] dark:bg-[#F3F6F4]" />
                    {tri(locale, "Prontos", "Bank Ready", "Prêts")}
                  </span>
                  <span className="font-mono font-semibold tabular-nums text-[#111312]">
                    {counts.bankReady} ({pctReady}%)
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-[#525B56]">
                    <span className="h-2 w-2 rounded-full bg-[#047857]" />
                    {tri(locale, "Orçament.", "Budgeted", "Budgétés")}
                  </span>
                  <span className="font-mono font-semibold tabular-nums text-[#525B56]">
                    {counts.budgeted + counts.analyzed} ({pctBudgeted + pctAnalyzed}%)
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-[#6B7570]">
                    <span className="h-2 w-2 rounded-full bg-[#CBD5D0]" />
                    {tri(locale, "Rascunho", "Draft", "Brouillon")}
                  </span>
                  <span className="font-mono font-semibold tabular-nums text-[#6B7570]">
                    {counts.draft} ({pctDraft}%)
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* 2. CAPEX Mini Bars */}
          <div className="space-y-2">
            <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
              {tri(locale, "Escala CAPEX (Recentes)", "CAPEX Scale (Recent)", "Échelle CAPEX")}
            </p>
            <div className="flex h-[68px] items-end gap-1.5 rounded-lg border border-black/[0.06] bg-white/80 px-2.5 pb-2 pt-3">
              {barProjects.length > 0 ? (
                barProjects.map((p, idx) => {
                  const val = parseFloat(p.investment_amount || "0") || 0;
                  const h = Math.max(16, Math.round((val / maxCapex) * 100));
                  return (
                    <div key={p.id} className="flex flex-1 flex-col items-center gap-1" title={p.name}>
                      <div className="flex h-[42px] w-full items-end">
                        <div
                          className={`w-full rounded-t-sm ${idx % 2 === 0 ? "bg-[#0F1312] dark:bg-[#E2E8E5]" : "bg-[#047857] dark:bg-[#059669]"}`}
                          style={{ height: `${h}%` }}
                        />
                      </div>
                      <span className="font-mono text-[8px] text-[#6B7570]">P{idx + 1}</span>
                    </div>
                  );
                })
              ) : (
                <div className="flex h-full w-full items-center justify-center text-[11px] text-[#6B7570]">—</div>
              )}
            </div>
          </div>

          {/* 3. Trend Line */}
          <div className="space-y-2">
            <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
              {tri(locale, "Ritmo de Produção", "Study Velocity Trend", "Tendance de Production")}
            </p>
            <div className="flex h-[68px] items-center justify-center rounded-lg border border-black/[0.06] bg-white/80 px-2">
              <svg viewBox="0 0 160 64" className="h-full w-full" aria-hidden>
                <line x1="12" y1="52" x2="148" y2="52" stroke="var(--bento-track)" strokeWidth="1" />
                <line x1="12" y1="32" x2="148" y2="32" stroke="var(--bento-grid)" strokeDasharray="2 3" strokeWidth="1" />
                {polylinePts ? (
                  <polyline
                    fill="none"
                    stroke="#059669"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={polylinePts}
                  />
                ) : null}
                {trendPoints.map((m, idx) => {
                  const x = 12 + (idx / Math.max(1, trendPoints.length - 1)) * 136;
                  const y = 52 - ((m.projects || 0) / maxTrend) * 38;
                  return <circle key={idx} cx={x} cy={y} r="2.8" fill="var(--bento-ink)" />;
                })}
              </svg>
            </div>
          </div>

          {/* 4. Sector Distribution Donut */}
          <div className="space-y-2">
            <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[#6B7570]">
              {tri(locale, "Distribuição Sectorial", "Sector Distribution", "Répartition Sectorielle")}
            </p>
            <div className="flex items-center gap-3">
              <MiniDonut
                segments={sectors.map((s, idx) => ({
                  pct: Math.round((s.count / sectorTotal) * 100),
                  color: sectorPalette[idx % sectorPalette.length],
                }))}
              />
              <div className="min-w-0 flex-1 space-y-1 text-[11px]">
                {sectors.length > 0 ? (
                  sectors.map((s, idx) => {
                    const pct = Math.round((s.count / sectorTotal) * 100);
                    return (
                      <div key={`${s.label}-${idx}`} className="flex items-center justify-between gap-1.5">
                        <span className="inline-flex min-w-0 items-center gap-1.5 text-[#525B56]">
                          <span
                            className="h-2 w-2 shrink-0 rounded-full"
                            style={{ backgroundColor: sectorPalette[idx % sectorPalette.length] }}
                          />
                          <span className="truncate">{s.label}</span>
                        </span>
                        <span className="font-mono font-semibold tabular-nums text-[#111312]">{pct}%</span>
                      </div>
                    );
                  })
                ) : (
                  <span className="text-[#6B7570]">—</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom 4-Pillar Editorial Reminder Strip */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: ShieldCheck,
            title: tri(locale, "Rigor Bancário", "Bankable Rigor", "Rigueur Bancaire"),
            sub: tri(locale, "Padrão BNA, UNIDO & IFRS", "BNA, UNIDO & IFRS standard", "Norme BNA, ONUDI & IFRS"),
          },
          {
            icon: CheckCircle,
            title: tri(locale, "Auditabilidade", "Auditability", "Auditabilité"),
            sub: tri(locale, "Selo SHA-256 & Validation Lab", "SHA-256 seal & Validation Lab", "Sceau SHA-256 & Lab"),
          },
          {
            icon: TrendUp,
            title: tri(locale, "Dados Reais SADC", "Live SADC Data", "Données Réelles SADC"),
            sub: tri(locale, "BODIVA, FX & Observatório", "BODIVA, FX & Price Observatory", "BODIVA, FX & Observatoire"),
          },
          {
            icon: Clock,
            title: tri(locale, "Decisão Rápida", "Fast Decisions", "Décision Rapide"),
            sub: tri(locale, "Do perfil ao dossier em minutos", "From profile to dossier in mins", "Du profil au dossier"),
          },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              className="flex items-center gap-2.5 rounded-xl border border-black/[0.07] bg-white/85 px-3 py-2.5 backdrop-blur-md"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-black/[0.08] bg-[#F4F6F5] text-[#111312]">
                <Icon className="h-3.5 w-3.5" weight="duotone" />
              </span>
              <div className="min-w-0">
                <p className="truncate font-display text-[11px] font-semibold text-[#111312]">{item.title}</p>
                <p className="truncate text-[10px] text-[#6B7570]">{item.sub}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
