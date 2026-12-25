"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { officeApi } from "@/lib/api/office-api";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { AdminOfficeSummary } from "@/lib/types/office";
import { PageLoader } from "@/components/ui/spinner";

export default function AdminOfficesPage() {
  const { t, locale } = useI18n();
  const [items, setItems] = useState<AdminOfficeSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void officeApi.adminListOffices().then((r) => setItems(r.items)).finally(() => setLoading(false));
  }, []);

  if (loading) return <PageLoader layout="section" message={t("common.loading")} />;

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <h1 className="font-display tracking-[-0.02em] text-2xl font-bold text-[#011636]">
        {t("office.adminTitle")}
      </h1>
      <p className="text-sm text-zinc-600">{t("office.adminHint")}</p>
      {items.length === 0 ? (
        <div className="rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-8 text-center">
          <p className="text-sm font-semibold text-zinc-800">
            {tri(
              locale,
              "Nenhum escritório de analista activo encontrado",
              "No active analyst office found",
              "Aucun cabinet d'analyste actif trouvé",
            )}
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            {tri(
              locale,
              "Consultores financeiros e administradores com empresas promotoras, equipa ou projectos aparecerão aqui.",
              "Financial advisors and administrators with promoter companies, teams, or projects will appear here.",
              "Les conseillers financiers et administrateurs disposant d'entreprises promotrices, d'équipes ou de projets apparaîtront ici.",
            )}
          </p>
          <Link
            href="/escritorio"
            className="mt-4 inline-flex items-center rounded-lg bg-[#0B1F3A] px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
          >
            {tri(locale, "Abrir o meu Escritório", "Open My Office", "Ouvrir Mon Cabinet")}
          </Link>
        </div>
      ) : (
        <ul className="divide-y divide-zinc-100 rounded-xl border border-zinc-100 bg-white">
          {items.map((row) => (
            <li key={row.owner_id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <div>
                <p className="font-semibold text-zinc-900">{row.owner_name}</p>
                <p className="text-sm text-zinc-500">{row.owner_email}</p>
                <p className="text-xs text-zinc-500">
                  {row.projects_count} {t("office.statProjects")} · {row.active_members} {t("office.statTeam")}
                </p>
              </div>
              <Link
                href={`/escritorio?owner_id=${row.owner_id}`}
                className="text-sm font-semibold text-[#00777f] hover:underline"
              >
                {t("office.inspectOffice")}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
