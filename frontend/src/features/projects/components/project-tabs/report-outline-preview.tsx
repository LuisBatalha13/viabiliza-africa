"use client";

import { useMemo, useState } from "react";
import { BookOpen, ChevronDown, ChevronRight, ShieldCheck } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { tri } from "@/i18n/tri";
import { getReportChapterOutline } from "./report-chapter-outline";

interface ReportOutlinePreviewProps {
  reportType: string;
  deliverableFormat?: string;
  locale: string;
  sector?: string | null;
  defaultOpen?: boolean;
}

export function ReportOutlinePreview({
  reportType,
  deliverableFormat = "feasibility_study",
  locale,
  sector,
  defaultOpen = false,
}: ReportOutlinePreviewProps) {
  const [open, setOpen] = useState(defaultOpen);
  const outline = useMemo(
    () => getReportChapterOutline(reportType, deliverableFormat, locale, sector),
    [reportType, deliverableFormat, locale, sector],
  );

  return (
    <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 text-left"
      >
        <div className="flex flex-wrap items-center gap-2">
          <BookOpen className="h-4 w-4 text-teal-700" />
          <span className="text-xs font-semibold text-zinc-900">
            {tri(
              locale,
              "Pré-visualização do Dossiê: Capítulos Incluídos",
              "Inline Preview: Chapters & Audit Scope",
              "Aperçu du Dossier : Chapitres & Périmètre d'Audit",
            )}
          </span>
          <Badge variant="info">
            {outline.estimatedPages} {tri(locale, "págs.", "pp.", "pages")}
          </Badge>
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-medium text-emerald-800">
            <ShieldCheck className="h-3 w-3" /> {outline.complianceTag}
          </span>
        </div>
        {open ? (
          <ChevronDown className="h-4 w-4 shrink-0 text-zinc-500" />
        ) : (
          <ChevronRight className="h-4 w-4 shrink-0 text-zinc-500" />
        )}
      </button>

      {open ? (
        <div className="mt-3 grid gap-2 border-t border-zinc-200/80 pt-3 sm:grid-cols-2">
          {outline.chapters.map((ch) => (
            <div
              key={ch.number}
              className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs"
            >
              <div className="flex items-center gap-1.5">
                <span className="rounded bg-teal-700/10 px-1.5 py-0.5 font-mono text-[10px] font-bold text-teal-800">
                  {ch.number}
                </span>
                <span className="font-semibold text-zinc-900">{ch.title}</span>
              </div>
              <p className="mt-1 text-[11px] leading-snug text-zinc-500">{ch.focus}</p>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
