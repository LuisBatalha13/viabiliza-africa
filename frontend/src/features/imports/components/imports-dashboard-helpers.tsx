"use client";

import { Badge } from "@/components/ui/badge";
import { tri } from "@/i18n/tri";
import type { ImportCategoryMetric } from "@/lib/types/imports";

export function fmtCompactMoney(
  val: number | null | undefined,
  ccy: "AOA" | "USD",
  intlLocale = "en-US",
): string {
  if (val == null || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  const unit = ccy === "USD" ? "USD" : "Kz";
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${unit}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${unit}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${unit}`;
  if (abs >= 1_000) return `${(val / 1_000).toFixed(1)}K ${unit}`;
  return `${val.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} ${unit}`;
}

export function alertTypeLabel(t: string, locale: string): string {
  switch (t) {
    case "high_imi":
      return tri(locale, "Lacuna Crítica (IMI)", "Critical Gap (IMI)", "Déficit Critique (IMI)");
    case "yoy_surge":
      return tri(locale, "Aceleração de Importação", "Import Surge", "Accélération des Importations");
    case "origin_concentration":
      return tri(locale, "Concentração de Origem", "Origin Concentration", "Concentration d'Origine");
    case "agro_industrial_gap":
      return tri(locale, "Ponto Cego Agro-Indústria", "Agro-Industrial Blind Spot", "Angle Mort Agro-Industriel");
    default:
      return t;
  }
}

export function severityVariant(sev: string): "danger" | "warning" | "info" {
  if (sev === "critical") return "danger";
  if (sev === "high") return "warning";
  return "info";
}

export function scrBadge(row: ImportCategoryMetric, locale: string) {
  if (row.scr_band === "sufficient") {
    return (
      <Badge variant="success">
        SCR {row.scr_net_pct.toFixed(1)}% · {tri(locale, "Cobertura Boa", "Good Coverage", "Bonne Couverture")}
      </Badge>
    );
  }
  if (row.scr_band === "in_progress") {
    return (
      <Badge variant="warning">
        SCR {row.scr_net_pct.toFixed(1)}% · {tri(locale, "Em Progresso", "In Progress", "En Cours")}
      </Badge>
    );
  }
  return (
    <Badge variant="danger">
      SCR {row.scr_net_pct.toFixed(1)}% · {tri(locale, "Insuficiente", "Insufficient", "Insuffisant")}
    </Badge>
  );
}
