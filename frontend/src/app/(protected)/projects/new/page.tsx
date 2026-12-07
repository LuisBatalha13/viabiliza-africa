"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ArrowLeft, Globe2 } from "lucide-react";

import { PageLoader } from "@/components/ui/spinner";
import { ProjectWizard } from "@/features/projects/components/project-wizard";

function NewProjectContent() {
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
          <h1 className="text-2xl font-semibold tracking-tight text-zinc-900">Novo projecto</h1>
          <p className="text-sm text-zinc-500">
            Registo profissional em 5 passos — representante, dossier, empresa promotora, projecto e banco
          </p>
        </div>
      </div>

      {clientId ? (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-2.5 text-xs text-[#0B1F3A]">
          <span>
            Estudo associado a uma <strong>Empresa Cliente do Escritório</strong>.
          </span>
          <Link href="/escritorio?tab=clients" className="font-semibold text-teal-800 hover:underline">
            Voltar ao Escritório
          </Link>
        </div>
      ) : null}

      {(sector || province || commodity || importCategory) ? (
        <div className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50/80 px-4 py-2.5 text-xs text-teal-900">
          <Globe2 className="h-4 w-4 text-teal-700 shrink-0" />
          <span>
            Pré-preenchido a partir do <strong>Radar de Importações</strong>
            {commodity ? ` · Cadeia: ${commodity}` : ""}
            {province ? ` · Província: ${province}` : ""}
            {importCategory ? ` · Categoria INE: ${importCategory}` : ""}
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
