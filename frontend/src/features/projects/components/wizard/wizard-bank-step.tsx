"use client";

import type { UseFormReturn } from "react-hook-form";
import { Eye } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { SearchableSelect, type SearchableSelectOption } from "@/components/ui/searchable-select";
import type { MetadataOption, ProjectMetadata } from "@/lib/types/project";
import { toSelectOptions, type WizardValues } from "./wizard-schema";

interface WizardBankStepProps {
  form: UseFormReturn<WizardValues>;
  values: Partial<WizardValues>;
  metadata: ProjectMetadata;
  banks: MetadataOption[];
  selectedBank?: MetadataOption;
  selectedBankCode: string;
  watchedSector?: string;
  watchedDiscountRate?: string;
  province: string;
  bankBranches: SearchableSelectOption[];
  resolvedBankBranchValue: string;
  loadingRate: boolean;
  loadingBranches: boolean;
  rateInfo: string | null;
  onBankChange: (bankCode: string) => void;
  onOpenReviewModal: () => void;
}

export function WizardBankStep({
  form,
  values,
  metadata,
  banks,
  selectedBank,
  selectedBankCode,
  watchedSector,
  watchedDiscountRate,
  province,
  bankBranches,
  resolvedBankBranchValue,
  loadingRate,
  loadingBranches,
  rateInfo,
  onBankChange,
  onOpenReviewModal,
}: WizardBankStepProps) {
  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <h2 className="text-xl font-semibold text-zinc-900">Dados bancários</h2>
        <p className="text-sm text-zinc-500">
          Instituição financiadora, tipo de crédito e taxa de referência para análise de viabilidade.
        </p>
      </header>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-1.5 md:col-span-2">
          <div className="flex flex-col gap-3 md:flex-row md:items-end">
            <div className="min-w-0 flex-1">
              <SearchableSelect
                label="Banco financiador"
                placeholder="Seleccionar banco..."
                searchPlaceholder="Pesquisar banco..."
                value={selectedBankCode}
                onChange={onBankChange}
                options={toSelectOptions(banks)}
              />
            </div>
            {selectedBank?.logo ? (
              <div className="flex h-[46px] w-full shrink-0 items-center justify-center rounded-xl border border-zinc-200 bg-white px-4 md:w-[140px]">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={selectedBank.logo}
                  alt={selectedBank.label}
                  className="max-h-9 max-w-full object-contain"
                  onError={(e) => {
                    e.currentTarget.style.display = "none";
                  }}
                />
              </div>
            ) : null}
          </div>
          {selectedBank?.website ? (
            <a
              href={selectedBank.website}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-emerald-700 hover:underline"
            >
              Portal oficial: {selectedBank.website.replace(/^https?:\/\//, "")}
            </a>
          ) : null}
        </div>
        <SearchableSelect
          label="Tipo de financiamento"
          placeholder="Seleccionar tipo..."
          searchPlaceholder="Pesquisar..."
          value={values.financing_type || ""}
          onChange={(value) => form.setValue("financing_type", value)}
          options={toSelectOptions(metadata.financing_types ?? [])}
        />
        <div className="space-y-1.5">
          <Input
            label="Taxa de desconto / juro (%)"
            type="number"
            step="0.001"
            {...form.register("discount_rate")}
            disabled={loadingRate}
          />
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] text-zinc-500">WACC Privado (12%–18%):</span>
            {[12, 14, 16, 18].map((rate) => {
              const active = Number(watchedDiscountRate) === rate;
              return (
                <button
                  key={rate}
                  type="button"
                  onClick={() =>
                    form.setValue("discount_rate", String(rate), {
                      shouldValidate: true,
                      shouldDirty: true,
                    })
                  }
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                    active
                      ? "border-teal-700 bg-teal-50 text-teal-800"
                      : "border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50"
                  }`}
                >
                  {rate}%
                </button>
              );
            })}
          </div>
        </div>
        <Input
          label="Prazo do financiamento (meses)"
          type="number"
          min={1}
          max={360}
          placeholder="Opcional (1–360)"
          value={Number.isFinite(values.loan_term_months) ? String(values.loan_term_months) : ""}
          onChange={(event) => {
            const raw = event.target.value.trim();
            if (!raw) {
              form.setValue("loan_term_months", undefined, { shouldValidate: true });
              return;
            }
            const parsed = Number(raw);
            form.setValue("loan_term_months", Number.isFinite(parsed) ? parsed : undefined, {
              shouldValidate: true,
            });
          }}
          error={form.formState.errors.loan_term_months?.message}
        />
        <SearchableSelect
          label="Agência bancária"
          placeholder={
            !province
              ? "Seleccione primeiro a província da empresa"
              : !selectedBankCode
                ? "Seleccione primeiro o banco"
                : loadingBranches
                  ? "A carregar agências..."
                  : "Seleccionar agência..."
          }
          searchPlaceholder="Pesquisar agência ou morada..."
          value={resolvedBankBranchValue}
          onChange={(value) => form.setValue("bank_branch", value, { shouldValidate: true })}
          options={bankBranches}
          disabled={!province || !selectedBankCode || loadingBranches}
          emptyMessage={
            !province
              ? "Seleccione a província da empresa"
              : selectedBankCode
                ? "Este banco não possui agência disponível na província seleccionada"
                : "Seleccione um banco"
          }
          error={form.formState.errors.bank_branch?.message}
        />
        {selectedBankCode && bankBranches.length > 0 && province ? (
          <p className="text-xs text-emerald-700 md:col-span-2">
            A mostrar exclusivamente agências disponíveis na província seleccionada.
          </p>
        ) : null}
      </div>
      {loadingRate ? (
        <p className="text-xs text-zinc-500">A obter taxa real do site do banco...</p>
      ) : null}
      {rateInfo ? <p className="text-xs text-emerald-700">Fonte: {rateInfo}</p> : null}

      <div className="rounded-xl border border-dashed border-emerald-200 bg-gradient-to-br from-emerald-50/80 via-white to-teal-50/50 p-4 text-sm text-emerald-900 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="font-semibold">Resumo antes de criar</p>
            <ul className="mt-2 space-y-1 text-emerald-800/90">
              <li>
                <strong>Empresa:</strong> {values.company_name || "—"}
              </li>
              <li>
                <strong>Projecto:</strong> {values.name || "—"} ·{" "}
                {metadata.sectors.find((s) => s.value === watchedSector)?.label ?? "—"}
              </li>
              <li>
                <strong>Investimento:</strong> {values.investment_amount || "—"} {values.currency}
              </li>
            </ul>
          </div>
          <Button
            type="button"
            variant="outline"
            className="shrink-0 border-emerald-300 bg-white/90 text-emerald-800 hover:border-emerald-400 hover:bg-emerald-50"
            onClick={onOpenReviewModal}
          >
            <Eye className="h-4 w-4" />
            Ver resumo completo
          </Button>
        </div>
      </div>
    </section>
  );
}
