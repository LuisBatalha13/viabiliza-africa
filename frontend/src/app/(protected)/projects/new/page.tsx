"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ArrowLeft, Globe2 } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { PageLoader } from "@/components/ui/spinner";
import { ProjectWizard } from "@/features/projects/components/project-wizard";
import { tri } from "@/i18n/tri";

function NewProjectContent() {
  const { locale } = useI18n();
  const sp = useSearchParams();
  const sector = sp.get("sector") || undefined;
  const province = sp.get("province") || undefined;
  const commodity = sp.get("commodity") || undefined;
  const importCategory = sp.get("import_category") || undefined;
  const clientId = sp.get("client_id") || undefined;
  const country = sp.get("country") || undefined;
  const currency = sp.get("currency") || undefined;
  const investmentAmount = sp.get("investment_amount") || undefined;
  const projectName = sp.get("name") || undefined;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center gap-3">
        <Link
          href={clientId ? "/escritorio" : "/projects"}
          className="rounded-lg p-1.5 text-zinc-500 transition hover:bg-zinc-100 hover:text-zinc-700"
        >
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-900">
            {tri(locale, "Novo projecto", "New project", "Nouveau projet")}
          </h1>
          <p className="text-sm text-zinc-500">
            {tri(
              locale,
              "Registo profissional em 5 passos — representante, dossier, empresa promotora, projecto e banco",
              "5-step professional onboarding — representative, dossier, promoter company, project & banking",
              "Inscription professionnelle en 5 étapes — représentant, dossier, société promotrice, projet et banque",
            )}
          </p>
        </div>
      </div>

      {clientId ? (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-2.5 text-xs text-[#0B1F3A]">
          <span>
            {tri(
              locale,
              "Estudo associado a uma Empresa Cliente do Escritório.",
              "Study linked to an Office Client Company.",
              "Étude associée à une entreprise cliente du cabinet.",
            )}
          </span>
          <Link href="/escritorio?tab=clients" className="font-semibold text-teal-800 hover:underline">
            {tri(locale, "Voltar ao Escritório", "Back to Office", "Retour au cabinet")}
          </Link>
        </div>
      ) : null}

      {(sector || province || commodity || importCategory) ? (
        <div className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50/80 px-4 py-2.5 text-xs text-teal-900">
          <Globe2 className="h-4 w-4 text-teal-700 shrink-0" />
          <span>
            {tri(
              locale,
              "Pré-preenchido a partir do Radar de Importações",
              "Pre-filled from Import Radar",
              "Pré-rempli depuis le Radar des Importations",
            )}
            {commodity ? ` · ${tri(locale, "Cadeia", "Chain", "Filière")}: ${commodity}` : ""}
            {province ? ` · ${tri(locale, "Província", "Province", "Province")}: ${province}` : ""}
            {importCategory ? ` · ${tri(locale, "Categoria", "Category", "Catégorie")}: ${importCategory}` : ""}
          </span>
        </div>
      ) : null}

      <ProjectWizard
        prefill={{
          sector,
          province,
          commodity,
          importCategory,
          clientId,
          country,
          currency,
          investmentAmount,
          name: projectName,
        }}
      />
    </div>
  );
}

export default function NewProjectPage() {
  return (
    <Suspense fallback={<PageLoader layout="section" />}>
      <NewProjectContent />
    </Suspense>
  );
}
