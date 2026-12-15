import type { AppLocale } from "@/i18n";
import { localizeCountry, localizeProjectSector, localizeProjectStatus } from "@/lib/i18n/project-labels";
import type { Project } from "@/lib/types/project";

export function exportProjectsCsv(projects: Project[], locale: AppLocale = "pt", filename?: string) {
  const defaultName =
    locale === "en" ? "projects.csv" : locale === "fr" ? "projets.csv" : "projectos.csv";
  const headers =
    locale === "en"
      ? ["id", "name", "company", "sector", "country", "currency", "investment", "status", "shared", "collaborators", "updated_at"]
      : locale === "fr"
        ? ["id", "nom", "entreprise", "secteur", "pays", "devise", "investissement", "statut", "partage", "collaborateurs", "mis_a_jour"]
        : ["id", "nome", "empresa", "sector", "pais", "moeda", "investimento", "estado", "partilhado", "colaboradores", "actualizado"];

  const yesVal = locale === "en" ? "yes" : locale === "fr" ? "oui" : "sim";
  const noVal = locale === "en" ? "no" : locale === "fr" ? "non" : "nao";

  const rows = projects.map((p) =>
    [
      p.id,
      p.name,
      p.company_name,
      localizeProjectSector(p.sector, p.sector_label ?? p.sector, locale),
      localizeCountry(p.country, p.country, locale),
      p.currency,
      p.investment_amount,
      localizeProjectStatus(p.status, p.status_label ?? p.status, locale),
      p.is_shared ? yesVal : noVal,
      String(p.shares_count),
      p.updated_at,
    ]
      .map((v) => `"${String(v).replace(/"/g, '""')}"`)
      .join(","),
  );

  const csv = [headers.join(","), ...rows].join("\n");
  const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename || defaultName;
  a.click();
  URL.revokeObjectURL(url);
}
