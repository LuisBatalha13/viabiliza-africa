"use client";

import Link from "next/link";
import { Plus } from "@phosphor-icons/react";

import { EditorialPageHeader } from "@/components/ui/editorial-page-header";
import { ProjectsList } from "@/features/projects/components/projects-list";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

export default function ProjectsPage() {
  const { user } = useAuth();
  const { t, locale } = useI18n();
  const canCreate = user?.role !== "bank";

  return (
    <div className="mx-auto max-w-[1280px] space-y-5 pb-8">
      <div className="va-bento-shell space-y-5 p-4 sm:p-6">
        <EditorialPageHeader
          eyebrow={tri(locale, "CARTEIRA DE ESTUDOS", "STUDY PORTFOLIO", "PORTEFEUILLE D'ÉTUDES")}
          title={t("projects.title")}
          subtitle={canCreate ? t("projects.subtitleAnalyst") : t("projects.subtitleCollaborator")}
          actions={
            canCreate ? (
              <Link
                href="/projects/new"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#047857] px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-[#065f46]"
              >
                <Plus className="h-4 w-4" weight="bold" />
                <span>{t("projects.newProject")}</span>
              </Link>
            ) : null
          }
        />
        <ProjectsList canCreate={canCreate} />
      </div>
    </div>
  );
}
