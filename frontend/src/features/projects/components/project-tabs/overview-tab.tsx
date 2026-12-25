"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  Briefcase,
  CalendarDays,
  CheckCircle2,
  Globe2,
  Landmark,
  MapPin,
  Percent,
  Phone,
  Share2,
  User,
  Wallet,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ProjectInfoTile } from "@/features/projects/components/project-info-tile";
import { ProjectWizard } from "@/features/projects/components/project-wizard";
import { SectorProfilePanel } from "@/features/projects/components/sector-profile-panel";
import { ViabilityBentoShowcase } from "@/features/projects/components/viability-bento-showcase";
import { VimMethodologyPanel } from "@/features/projects/components/vim-methodology-panel";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  localizeCountry,
  localizeProjectSector,
  localizeProjectStatus,
} from "@/lib/i18n/project-labels";
import { analysisApi } from "@/lib/api/analysis-api";
import { ingestionApi } from "@/lib/api/ingestion-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import type { CostItem } from "@/lib/types/ingestion";
import type { MetadataOption, Project } from "@/lib/types/project";

const TILE_ACCENTS = ["#2dd4bf", "#059669", "#4ade80", "#14b8a6", "#22d3ee", "#a3e635"];

export function OverviewTab({
  project,
  onUpdate,
}: {
  project: Project;
  onUpdate: (p: Project) => void;
}) {
  const { user } = useAuth();
  const { t, locale, intlLocale, formatMoney } = useI18n();
  const [editing, setEditing] = useState(false);
  const [banks, setBanks] = useState<MetadataOption[]>([]);
  const [latestAnalysis, setLatestAnalysis] = useState<FinancialAnalysis | null>(null);
  const [costItems, setCostItems] = useState<CostItem[]>([]);

  const canEdit = user?.role === "admin" || (user?.role === "financial" && project.is_owner);

  const selectedBank = useMemo(
    () => banks.find((bank) => bank.value === project.bank_code) ?? null,
    [banks, project.bank_code],
  );

  const autoCalcRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    let cancelled = false;
    async function loadSummaryCharts() {
      const [aRes, cRes] = await Promise.all([
        analysisApi.listAnalyses(project.id, 1).catch(() => ({ items: [] })),
        ingestionApi.listCostItems(project.id).catch(() => ({ items: [] })),
      ]);
      if (cancelled) return;
      let latest: FinancialAnalysis | null = aRes.items[0] ?? null;
      if (!latest && canEdit && !autoCalcRef.current.has(project.id)) {
        autoCalcRef.current.add(project.id);
        try {
          latest = await analysisApi.calculateIndicators(project.id);
        } catch {
          latest = null;
        }
      }
      if (!cancelled) {
        setLatestAnalysis(latest);
        setCostItems(cRes.items ?? []);
      }
    }
    void loadSummaryCharts();
    return () => {
      cancelled = true;
    };
  }, [project.id, canEdit]);

  useEffect(() => {
    void projectsApi
      .metadata()
      .then((meta) => setBanks(meta.banks ?? []))
      .catch(() => setBanks([]));
  }, []);

  if (editing) {
    return (
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-teal-700">
              {t("overview.editProject")}
            </p>
            <h2 className="text-xl font-bold tracking-tight text-zinc-900">{project.name}</h2>
          </div>
          <Button variant="outline" size="sm" onClick={() => setEditing(false)}>
            {t("common.cancel")}
          </Button>
        </div>
        <div className="va-project-panel rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 sm:p-6">
          <ProjectWizard
            project={project}
            onSuccess={(p) => {
              onUpdate(p);
              setEditing(false);
            }}
          />
        </div>
      </div>
    );
  }

  const infoTiles = [
    {
      label: t("common.status"),
      value: <Badge variant="success">{localizeProjectStatus(project.status, project.status_label, locale)}</Badge>,
      icon: <CheckCircle2 className="h-4 w-4" />,
    },
    {
      label: tri(locale, "Sector", "Sector", "Secteur"),
      value: localizeProjectSector(project.sector, project.sector_label, locale),
      icon: <Briefcase className="h-4 w-4" />,
    },
    {
      label: tri(locale, "País", "Country", "Pays"),
      value: localizeCountry(project.country, project.country_label, locale),
      icon: <Globe2 className="h-4 w-4" />,
    },
    {
      label: t("overview.investment"),
      value: formatMoney(project.investment_amount, project.currency),
      icon: <Wallet className="h-4 w-4" />,
    },
    {
      label: t("overview.horizon"),
      value: `${project.project_horizon_years} ${t("common.years")}`,
      icon: <CalendarDays className="h-4 w-4" />,
    },
    {
      label: t("overview.discountRate"),
      value: project.discount_rate ? `${project.discount_rate}%` : "—",
      icon: <Percent className="h-4 w-4" />,
    },
    {
      label: tri(locale, "Orçamento aprovado", "Approved budget", "Budget approuvé"),
      value: project.has_approved_budget ? t("common.yes") : t("common.no"),
      icon: <CheckCircle2 className="h-4 w-4" />,
    },
    ...(project.owner
      ? [
          {
            label: tri(locale, "Proprietário", "Owner", "Propriétaire"),
            value: project.owner.full_name,
            icon: <User className="h-4 w-4" />,
          },
        ]
      : []),
    ...(project.rep_full_name
      ? [
          {
            label: tri(locale, "Representante", "Representative", "Représentant"),
            value: project.rep_full_name,
            icon: <User className="h-4 w-4" />,
          },
        ]
      : []),
    ...(project.company_province_label
      ? [
          {
            label: tri(locale, "Localização", "Location", "Localisation"),
            value: `${project.company_municipality_label ?? ""}, ${project.company_province_label}`,
            icon: <MapPin className="h-4 w-4" />,
          },
        ]
      : []),
    ...(project.company_phone
      ? [
          {
            label: tri(locale, "Tel. empresa", "Company phone", "Tél. entreprise"),
            value: project.company_phone,
            icon: <Phone className="h-4 w-4" />,
          },
        ]
      : []),
  ];

  return (
    <div className="space-y-6">
      <VimMethodologyPanel project={project} canEdit={canEdit} onUpdate={onUpdate} />

      {latestAnalysis ? (
        <ViabilityBentoShowcase
          analysis={latestAnalysis}
          costItems={costItems}
          currency={project.currency}
          horizonYears={project.project_horizon_years}
          discountRate={project.discount_rate}
          fallbackInvestment={project.investment_amount}
          locale={locale}
          intlLocale={intlLocale}
        />
      ) : null}

      {project.is_shared && !project.is_owner ? (
        <div className="flex items-start gap-3 rounded-xl border border-teal-200/80 bg-gradient-to-r from-teal-50 to-emerald-50/60 px-4 py-3.5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-teal-700 shadow-sm">
            <Share2 className="h-4 w-4" />
          </span>
          <p className="text-sm leading-relaxed text-teal-950">
            {t("overview.sharedBanner")}
            {project.owner ? (
              <>
                {" "}
                — <strong>{project.owner.full_name}</strong> ({project.owner.email})
              </>
            ) : null}
          </p>
        </div>
      ) : null}

      <Card variant="panel">
        <CardHeader
          eyebrow={t("projectTabs.overview")}
          title={project.name}
          description={project.company_name}
          action={
            canEdit ? (
              <Button variant="outline" size="sm" onClick={() => setEditing(true)}>
                {t("common.edit")}
              </Button>
            ) : null
          }
        />

        {project.bank_code || selectedBank ? (
          <div className="va-project-bank-card mb-6 overflow-hidden rounded-xl border border-teal-100/80 bg-gradient-to-br from-teal-50/90 via-white to-emerald-50/50 p-4 sm:p-5">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-teal-100 bg-white text-teal-700 shadow-sm">
                  <Landmark className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-teal-700">
                    {t("overview.bank")}
                  </p>
                  <p className="mt-1 text-base font-bold text-zinc-900">
                    {selectedBank?.label ?? project.bank_code?.toUpperCase() ?? "—"}
                  </p>
                  {project.bank_branch ? (
                    <p className="mt-0.5 text-xs text-zinc-500">{project.bank_branch}</p>
                  ) : null}
                  {project.financing_type_label ? (
                    <p className="mt-0.5 text-xs text-zinc-500">{project.financing_type_label}</p>
                  ) : null}
                </div>
              </div>
              {selectedBank?.logo ? (
                <div className="flex h-16 w-full items-center justify-center rounded-xl border border-white bg-white px-5 shadow-sm sm:w-44">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={selectedBank.logo}
                    alt={selectedBank.label}
                    className="max-h-12 max-w-full object-contain"
                    onError={(event) => {
                      event.currentTarget.style.display = "none";
                    }}
                  />
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {infoTiles.map((tile, index) => (
            <ProjectInfoTile
              key={tile.label}
              label={tile.label}
              value={tile.value}
              icon={tile.icon}
              accent={TILE_ACCENTS[index % TILE_ACCENTS.length]}
            />
          ))}
        </div>

        {project.description ? (
          <div className="mt-6 rounded-xl border border-zinc-100 bg-zinc-50/60 px-4 py-3.5">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-zinc-500">
              {tri(locale, "Descrição", "Description", "Description")}
            </p>
            <p className="mt-2 text-sm leading-relaxed text-zinc-700">{project.description}</p>
          </div>
        ) : null}
      </Card>

      <SectorProfilePanel projectId={project.id} />

      <Card variant="panel">
        <CardHeader
          eyebrow={tri(locale, "Radar INE / PRODESI", "INE / PRODESI Radar", "Radar INE / PRODESI")}
          title={tri(
            locale,
            "Enquadramento de Substituição de Importações",
            "Import Substitution Framing",
            "Cadre de Substitution aux Importations",
          )}
          description={tri(
            locale,
            "Classificação automática do projecto face às categorias oficiais de importação e cadeias agroindustriais.",
            "Automatic project classification against official import categories and agro-industrial value chains.",
            "Classification automatique du projet selon les catégories officielles d'importation et chaînes agro-industrielles.",
          )}
          action={
            <Link
              href="/importacoes"
              className="inline-flex items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100 transition"
            >
              <Globe2 className="h-3.5 w-3.5" />
              {tri(locale, "Abrir Radar de Importações", "Open Import Radar", "Ouvrir le Radar des Importations")}
            </Link>
          }
        />
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {(project.matched_import_categories ?? []).length > 0 ? (
            (project.matched_import_categories ?? []).map((cat) => (
              <Badge key={cat} variant={cat === "not_applicable" ? "default" : "info"}>
                {cat === "not_applicable"
                  ? tri(locale, "Serviços (Não aplicável a importações)", "Services (Not applicable to imports)", "Services (Non applicable aux importations)")
                  : `INE: ${cat}`}
              </Badge>
            ))
          ) : (
            <Badge variant="default">
              {tri(
                locale,
                "Classificação automática pendente de atualização",
                "Automatic classification pending update",
                "Classification automatique en attente de mise à jour",
              )}
            </Badge>
          )}
          {(project.commodity_tags ?? []).map((tag) => (
            <Badge key={tag} variant="success">
              {tri(locale, "Cadeia:", "Chain:", "Filière :")} {tag.replace(/_/g, " ")}
            </Badge>
          ))}
        </div>
      </Card>
    </div>
  );
}
