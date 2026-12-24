"use client";

import type { UseFormReturn } from "react-hook-form";
import { CheckCircle2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PhoneInput } from "@/components/ui/phone-input";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { useI18n } from "@/components/providers/locale-provider";
import {
  DEFAULT_CURRENCY_BY_COUNTRY,
  toSelectOptions,
  type WizardValues,
} from "@/features/projects/components/wizard/wizard-schema";
import { tri } from "@/i18n/tri";
import type { OfficeClientCompany } from "@/lib/types/office";
import type { Project, ProjectMetadata } from "@/lib/types/project";
import { formatBiInput } from "@/lib/utils/angola-validation";

export function WizardRepresentativeStep({
  form,
  values: w,
  metadata,
  project,
  officeClients,
  showOfficeClientPicker,
  onSetShowOfficeClientPicker,
  selectedClientId,
  onSelectClientId,
  hasClientPrefill,
  onApplyClientCompany,
  validatingBi,
  biVerified,
  onBiVerifiedChange,
  onValidateBi,
  phoneOperator,
  onPhoneOperatorReset,
}: {
  form: UseFormReturn<WizardValues>;
  values: Partial<WizardValues>;
  metadata: ProjectMetadata;
  project?: Project;
  officeClients: OfficeClientCompany[];
  showOfficeClientPicker: boolean;
  onSetShowOfficeClientPicker: (v: boolean) => void;
  selectedClientId: string;
  onSelectClientId: (v: string) => void;
  hasClientPrefill: boolean;
  onApplyClientCompany: (match: OfficeClientCompany) => void;
  validatingBi: boolean;
  biVerified: boolean;
  onBiVerifiedChange: (v: boolean) => void;
  onValidateBi: () => void;
  phoneOperator: string | null;
  onPhoneOperatorReset: () => void;
}) {
  const { locale } = useI18n();

  return (
    <section className="space-y-6">
      <header className="space-y-1">
        <h2 className="text-xl font-semibold text-zinc-900">
          {tri(
            locale,
            "Dados do representante & Jurisdição",
            "Representative & Jurisdiction",
            "Représentant & Juridiction",
          )}
        </h2>
        <p className="text-sm text-zinc-500">
          {tri(
            locale,
            "Identificação do responsável legal perante investidores, Governos, Universidades e bancos africanos.",
            "Legal sponsor identification for investors, Governments, Universities and African DFIs/banks.",
            "Identification du représentant légal auprès des investisseurs, gouvernements, universités et banques africaines.",
          )}
        </p>
      </header>
      {officeClients.length > 0 ? (
        showOfficeClientPicker ? (
          <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-[#0B1F3A]">
                  {tri(
                    locale,
                    "Empresa Promotora do Escritório",
                    "Office Client / Promoter Company",
                    "Entreprise Promotrice du Cabinet",
                  )}
                </p>
                <p className="text-[11px] text-zinc-600">
                  {tri(
                    locale,
                    "Seleccione um cliente cadastrado no escritório para pré-preencher empresa, NIF, morada e representante.",
                    "Select a registered client company to auto-fill entity and representative details.",
                    "Sélectionnez un client enregistré pour pré-remplir l'entité et son représentant.",
                  )}
                </p>
              </div>
              {!hasClientPrefill ? (
                <button
                  type="button"
                  onClick={() => onSetShowOfficeClientPicker(false)}
                  className="text-[11px] font-semibold text-zinc-500 hover:text-zinc-800"
                >
                  {tri(locale, "Ocultar", "Hide", "Masquer")}
                </button>
              ) : null}
            </div>
            <div className="mt-2.5">
              <select
                value={selectedClientId}
                onChange={(e) => {
                  const cid = e.target.value;
                  onSelectClientId(cid);
                  const match = officeClients.find((c) => c.id === cid);
                  if (match) {
                    onApplyClientCompany(match);
                    toast.success(
                      tri(
                        locale,
                        `Empresa promotora "${match.company_name}" pré-preenchida`,
                        `Client "${match.company_name}" loaded`,
                        `Client « ${match.company_name} » chargé`,
                      ),
                    );
                  }
                }}
                className="w-full rounded-lg border border-teal-300 bg-white px-3 py-2 text-xs font-medium text-zinc-900 focus:border-[#0B1F3A] focus:outline-none"
              >
                <option value="">
                  {tri(
                    locale,
                    "— Preencher manualmente ou escolher empresa promotora —",
                    "— Fill manually or select a registered promoter company —",
                    "— Remplir manuellement ou choisir une entreprise promotrice —",
                  )}
                </option>
                {officeClients.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.company_name}
                    {c.company_tax_id ? ` · NIF ${c.company_tax_id}` : ""}
                    {c.company_province ? ` (${c.company_province})` : ""}
                  </option>
                ))}
              </select>
            </div>
          </div>
        ) : (
          <div className="flex items-center justify-between rounded-xl border border-dashed border-zinc-200 bg-zinc-50/60 px-3.5 py-2 text-xs">
            <span className="text-zinc-600">
              {tri(
                locale,
                "Este estudo pertence a uma empresa cliente do seu Escritório?",
                "Preparing this study for an office client company?",
                "Cette étude est-elle destinée à un client de votre cabinet ?",
              )}
            </span>
            <button
              type="button"
              onClick={() => onSetShowOfficeClientPicker(true)}
              className="font-semibold text-teal-700 hover:underline"
            >
              {tri(locale, "Associar cliente", "Link office client", "Associer un client")}
            </button>
          </div>
        )
      ) : null}
      <div className="grid gap-4 rounded-xl border border-zinc-200 bg-zinc-50/70 p-4 md:grid-cols-2">
        <SearchableSelect
          label={tri(locale, "País do Projecto *", "Project Country *", "Pays du Projet *")}
          value={w.country || "AO"}
          onChange={(value) => {
            const upper = value.toUpperCase();
            form.setValue("country", upper, { shouldValidate: true });
            if (!project && DEFAULT_CURRENCY_BY_COUNTRY[upper]) {
              form.setValue("currency", DEFAULT_CURRENCY_BY_COUNTRY[upper], {
                shouldValidate: true,
              });
            }
            if (upper !== "AO") {
              form.setValue("company_province", "", { shouldValidate: false });
              form.setValue("company_municipality", "", { shouldValidate: false });
            }
          }}
          options={toSelectOptions(metadata.countries)}
          error={form.formState.errors.country?.message}
        />
        <SearchableSelect
          label={tri(
            locale,
            "Perfil Institucional do Promotor",
            "Sponsor Institutional Profile",
            "Profil Institutionnel du Promoteur",
          )}
          value={w.promoter_type || "private_corporate"}
          onChange={(value) => form.setValue("promoter_type", value, { shouldValidate: true })}
          options={(
            metadata.promoter_types ?? [
              {
                value: "private_corporate",
                label: tri(
                  locale,
                  "Empresa Privada / Sociedade Comercial",
                  "Private Corporate / SME",
                  "Entreprise Privée / PME",
                ),
                label_en: "Private Corporate / SME",
              },
              {
                value: "government_public",
                label: tri(
                  locale,
                  "Governo / Ministério / Município",
                  "Government / Ministry / Municipality",
                  "Gouvernement / Ministère / Commune",
                ),
                label_en: "Government / Ministry / Municipality",
              },
              {
                value: "ppp_concession",
                label: tri(
                  locale,
                  "Parceria Público-Privada (PPP) / SPV",
                  "Public-Private Partnership (PPP) / SPV",
                  "Partenariat Public-Privé (PPP) / SPV",
                ),
                label_en: "Public-Private Partnership (PPP) / SPV",
              },
              {
                value: "university_academic",
                label: tri(
                  locale,
                  "Universidade / Ensino Superior",
                  "University / Academic Research",
                  "Université / Recherche Académique",
                ),
                label_en: "University / Academic Research",
              },
              {
                value: "ngo_dfi",
                label: tri(
                  locale,
                  "ONG / Cooperativa / Agência DFI",
                  "NGO / Cooperative / DFI Agency",
                  "ONG / Coopérative / Agence IFD",
                ),
                label_en: "NGO / Cooperative / DFI Agency",
              },
            ]
          ).map((p) => {
            const row = p as { value: string; label: string; label_en?: string; label_fr?: string };
            return {
              value: row.value,
              label:
                locale === "pt"
                  ? row.label
                  : locale === "fr"
                    ? row.label_fr || row.label_en || row.label
                    : row.label_en || row.label,
            };
          })}
        />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Input
          label={tri(locale, "Nome completo *", "Full name *", "Nom complet *")}
          placeholder={tri(locale, "Ex: Maria João da Silva", "e.g. Maria João da Silva", "Ex : Jean Dupont")}
          {...form.register("rep_full_name")}
          error={form.formState.errors.rep_full_name?.message}
        />
        <Input
          label={tri(locale, "Email *", "Email *", "E-mail *")}
          type="email"
          placeholder="representante@entidade.africa"
          {...form.register("rep_email")}
          error={form.formState.errors.rep_email?.message}
        />
        {(w.country || "AO").toUpperCase() === "AO" ? (
          <div>
            <Input
              label={tri(locale, "Número do BI *", "National ID (BI) *", "Numéro d'Identité (BI) *")}
              placeholder="Ex: 006151112LA041"
              maxLength={14}
              value={w.rep_id_number || ""}
              onChange={(e) => {
                form.setValue("rep_id_number", formatBiInput(e.target.value), {
                  shouldValidate: true,
                });
                onBiVerifiedChange(false);
              }}
              error={form.formState.errors.rep_id_number?.message}
            />
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                loading={validatingBi}
                onClick={onValidateBi}
              >
                {tri(locale, "Validar BI (Angola API)", "Validate ID (Angola API)", "Valider BI (API Angola)")}
              </Button>
              {biVerified ? (
                <Badge className="gap-1 bg-emerald-100 text-emerald-800">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {tri(locale, "BI confirmado", "ID confirmed", "Identité confirmée")}
                </Badge>
              ) : null}
            </div>
            <p className="mt-1 text-xs text-zinc-500">
              {tri(
                locale,
                "Formato: 9 dígitos + 2 letras + 3 dígitos",
                "Format: 9 digits + 2 letters + 3 digits",
                "Format : 9 chiffres + 2 lettres + 3 chiffres",
              )}
            </p>
          </div>
        ) : (
          <Input
            label={tri(
              locale,
              "Documento de Identificação / Passaporte *",
              "ID Document / Passport *",
              "Pièce d'Identité / Passeport *",
            )}
            placeholder={tri(
              locale,
              "Ex: SA ID, Nigerian NIN ou Passaporte",
              "e.g. SA ID, Nigerian NIN or Passport",
              "Ex : CNI, Passeport",
            )}
            maxLength={40}
            value={w.rep_id_number || ""}
            onChange={(e) =>
              form.setValue("rep_id_number", e.target.value, { shouldValidate: true })
            }
            error={form.formState.errors.rep_id_number?.message}
          />
        )}
        {(w.country || "AO").toUpperCase() === "AO" ? (
          <PhoneInput
            label={tri(locale, "Contacto telefónico *", "Phone number *", "Numéro de téléphone *")}
            value={w.rep_phone || ""}
            onValueChange={(raw) => {
              form.setValue("rep_phone", raw, { shouldValidate: true });
              onPhoneOperatorReset();
            }}
            error={form.formState.errors.rep_phone?.message}
            hint={
              phoneOperator
                ? tri(
                    locale,
                    `Operadora: ${phoneOperator} · 9 dígitos começando por 9`,
                    `Carrier: ${phoneOperator} · 9 digits starting with 9`,
                    `Opérateur : ${phoneOperator} · 9 chiffres commençant par 9`,
                  )
                : tri(
                    locale,
                    "9 dígitos numéricos começando por 9",
                    "9 digits starting with 9",
                    "9 chiffres commençant par 9",
                  )
            }
          />
        ) : (
          <Input
            label={tri(
              locale,
              "Contacto Telefónico Internacional *",
              "International Phone Number *",
              "Téléphone International *",
            )}
            placeholder="Ex: +27 11 000 1234 / +234 800 000 0000"
            value={w.rep_phone || ""}
            onChange={(e) =>
              form.setValue("rep_phone", e.target.value, { shouldValidate: true })
            }
            error={form.formState.errors.rep_phone?.message}
          />
        )}
        <div className="md:col-span-2">
          <Input
            label={tri(locale, "Cargo / função", "Role / Title", "Poste / Fonction")}
            placeholder={tri(
              locale,
              "Ex: Director Geral, Gerente, Sócio-gerente",
              "e.g. Managing Director, Partner",
              "Ex : Directeur Général, Gérant",
            )}
            {...form.register("rep_role")}
          />
        </div>
      </div>
    </section>
  );
}
