"use client";

import { useEffect, useMemo, useState } from "react";
import { ChevronDown, ChevronUp, RotateCcw, Search, SlidersHorizontal } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { OwnershipFilter } from "@/features/projects/hooks/use-projects-table";
import { projectsApi } from "@/lib/api/projects-api";
import type { MetadataOption } from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";

interface ProjectFiltersProps {
  search: string;
  status: string;
  country: string;
  sector: string;
  currency: string;
  ownership: OwnershipFilter;
  onSearchChange: (value: string) => void;
  onStatusChange: (value: string) => void;
  onCountryChange: (value: string) => void;
  onSectorChange: (value: string) => void;
  onCurrencyChange: (value: string) => void;
  onOwnershipChange: (value: OwnershipFilter) => void;
  onClear: () => void;
  hasFilters: boolean;
}

export function ProjectFilters({
  search,
  status,
  country,
  sector,
  currency,
  ownership,
  onSearchChange,
  onStatusChange,
  onCountryChange,
  onSectorChange,
  onCurrencyChange,
  onOwnershipChange,
  onClear,
  hasFilters,
}: ProjectFiltersProps) {
  const { t, locale } = useI18n();
  const [statuses, setStatuses] = useState<MetadataOption[]>([]);
  const [countries, setCountries] = useState<MetadataOption[]>([]);
  const [sectors, setSectors] = useState<MetadataOption[]>([]);
  const [expandedMobile, setExpandedMobile] = useState(false);

  useEffect(() => {
    void projectsApi.metadata(locale).then((meta) => {
      setStatuses(meta.statuses);
      setCountries(meta.countries);
      setSectors(meta.sectors);
    });
  }, [locale]);

  const currencies = useMemo(
    () => [
      { value: "AOA", label: "AOA — Kwanza" },
      { value: "USD", label: tri(locale, "USD — Dólar", "USD — US Dollar", "USD — Dollar") },
      { value: "EUR", label: "EUR — Euro" },
      { value: "ZAR", label: "ZAR — Rand" },
    ],
    [locale],
  );

  return (
    <div className="va-glass-card va-dash-enter p-3 sm:p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[var(--muted-subtle)]">
          <SlidersHorizontal className="h-3.5 w-3.5" />
          {t("filters.title")}
          {hasFilters ? (
            <span className="rounded-full bg-[var(--accent-soft)] px-2 py-0.5 text-[10px] font-bold text-[#115e59]">
              {t("filters.active")}
            </span>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setExpandedMobile((v) => !v)}
            className="inline-flex items-center gap-1 text-xs text-teal-700 font-medium hover:text-teal-900 sm:hidden"
          >
            {expandedMobile ? (
              <>
                <span>{tri(locale, "Ocultar filtros", "Hide filters", "Masquer les filtres")}</span>
                <ChevronUp className="h-3.5 w-3.5" />
              </>
            ) : (
              <>
                <span>{tri(locale, "Mais filtros", "More filters", "Plus de filtres")}</span>
                <ChevronDown className="h-3.5 w-3.5" />
              </>
            )}
          </button>
          {hasFilters ? (
            <Button variant="ghost" size="sm" className="h-8 text-xs" onClick={onClear}>
              <RotateCcw className="h-3.5 w-3.5" />
              {tri(locale, "Limpar", "Clear", "Effacer")}
            </Button>
          ) : null}
        </div>
      </div>

      <div className="space-y-2">
        <div className="relative">
          <Search className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-[var(--muted-subtle)]" />
          <Input
            placeholder={t("filters.searchPlaceholder")}
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            className="border-[var(--border)] pl-9"
          />
        </div>

        <div
          className={cn(
            "grid gap-2 sm:grid-cols-2 lg:grid-cols-5",
            expandedMobile ? "grid" : "hidden sm:grid",
          )}
        >
          <Select
            value={status}
            onChange={(e) => onStatusChange(e.target.value)}
          >
            <option value="">{t("filters.allStatuses")}</option>
            {statuses.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </Select>
          <Select
            value={sector}
            onChange={(e) => onSectorChange(e.target.value)}
          >
            <option value="">{t("filters.allSectors")}</option>
            {sectors.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </Select>
          <Select
            value={country}
            onChange={(e) => onCountryChange(e.target.value)}
          >
            <option value="">{t("filters.allCountries")}</option>
            {countries.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </Select>
          <Select
            value={currency}
            onChange={(e) => onCurrencyChange(e.target.value)}
          >
            <option value="">{tri(locale, "Moeda", "Currency", "Devise")}</option>
            {currencies.map((c) => (
              <option key={c.value} value={c.value}>
                {c.value}
              </option>
            ))}
          </Select>
          <Select
            value={ownership}
            onChange={(e) => onOwnershipChange(e.target.value as OwnershipFilter)}
          >
            <option value="all">{tri(locale, "Todo acesso", "All access", "Tous les accès")}</option>
            <option value="owned">{tri(locale, "Meus", "Mine", "Mes projets")}</option>
            <option value="shared">{tri(locale, "Partilhados", "Shared", "Partagés")}</option>
          </Select>
        </div>
      </div>
    </div>
  );
}
