import { z } from "zod";

import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import type { MetadataOption } from "@/lib/types/project";
import {
  isValidBiFormat,
  isValidLocalPhone,
  normalizeLocalPhone,
} from "@/lib/utils/angola-validation";
import { parseMoneyInput } from "@/lib/utils/format";
import { QUICK_DEFAULT_CURRENCY_BY_COUNTRY } from "./quick-payload";

export const DEFAULT_CURRENCY_BY_COUNTRY = QUICK_DEFAULT_CURRENCY_BY_COUNTRY;

export type SadcSectorFilter =
  | "all"
  | "PROMOVIDO_COM_INCENTIVOS"
  | "NECESSIDADE_ESTRUTURAL"
  | "DUAL";

export function toSelectOptions(items: MetadataOption[]) {
  return items.map((item) => ({ value: item.value, label: item.label }));
}

export function createWizardSchema(locale: AppLocale = "pt") {
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  return z
    .object({
      rep_full_name: z.string().min(2, t3("Mínimo 2 caracteres no nome do representante", "Minimum 2 characters for representative name", "Minimum 2 caractères pour le nom du représentant")),
      rep_email: z.string().email(t3("Email do representante inválido", "Invalid representative email", "E-mail du représentant invalide")),
      rep_id_number: z
        .string()
        .min(4, t3("Documento de identificação obrigatório (mín. 4 caracteres)", "ID document required (min. 4 characters)", "Pièce d'identité requise (min. 4 caractères)"))
        .max(40, t3("Máximo 40 caracteres", "Maximum 40 characters", "Maximum 40 caractères")),
      rep_phone: z
        .string()
        .min(7, t3("Contacto obrigatório (mín. 7 dígitos)", "Phone number required (min. 7 digits)", "Téléphone requis (min. 7 chiffres)"))
        .max(20, t3("Máximo 20 caracteres", "Maximum 20 characters", "Maximum 20 caractères")),
      rep_role: z.string().optional(),
      company_tax_id: z.string().optional(),
      company_name: z.string().min(2, t3("Mínimo 2 caracteres no nome da empresa", "Minimum 2 characters for company name", "Minimum 2 caractères pour la raison sociale")),
      company_province: z.string().min(2, t3("Indique a província / estado da entidade", "Enter company province / state", "Indiquez la province / région de l'entreprise")),
      company_municipality: z.string().min(2, t3("Indique o município / cidade da entidade", "Enter company municipality / city", "Indiquez la ville / municipalité")),
      company_address: z.string().optional(),
      company_activity: z.string().optional(),
      company_phone: z.string().optional(),
      company_email: z
        .string()
        .optional()
        .refine((v) => !v || v.trim().length === 0 || z.string().email().safeParse(v.trim()).success, {
          message: t3("Email da empresa inválido", "Invalid company email", "E-mail d'entreprise invalide"),
        }),
      company_website: z
        .string()
        .optional()
        .refine(
          (v) => {
            if (!v || v.trim().length === 0) return true;
            const normalized = /^https?:\/\//i.test(v.trim()) ? v.trim() : `https://${v.trim()}`;
            return z.string().url().safeParse(normalized).success;
          },
          {
            message: t3(
              "URL de website inválida (ex: https://empresa.co.ao ou empresa.com)",
              "Invalid website URL (e.g. https://company.com)",
              "URL de site invalide (ex. : https://entreprise.com)",
            ),
          },
        ),
      company_latitude: z.string().optional(),
      company_longitude: z.string().optional(),
      geocode_verified: z.boolean(),
      geocode_source: z.string().optional(),
      name: z.string().min(2, t3("Mínimo 2 caracteres no nome do projecto", "Minimum 2 characters for project name", "Minimum 2 caractères pour le nom du projet")),
      description: z.string().optional(),
      sector: z.string().min(1, t3("Seleccione um sector de actividade", "Select an activity sector", "Sélectionnez un secteur d'activité")),
      country: z.string().min(1, t3("Seleccione um país", "Select a country", "Sélectionnez un pays")),
      currency: z.string().min(1, t3("Seleccione uma moeda", "Select a currency", "Sélectionnez une devise")),
      promoter_type: z.string().optional(),
      study_tier: z.string().optional(),
      project_mode: z.string().optional(),
      investment_amount: z
        .string()
        .min(1, t3("Investimento total é obrigatório", "Total investment is required", "L'investissement total est obligatoire"))
        .refine(
          (v) => {
            const parsed = parseFloat(parseMoneyInput(v) || v);
            return !isNaN(parsed) && parsed > 0;
          },
          {
            message: t3("O montante de investimento deve ser superior a zero", "Investment amount must be greater than zero", "Le montant d'investissement doit être supérieur à zéro"),
          },
        ),
      project_horizon_years: z
        .number()
        .min(1, t3("Mínimo 1 ano", "Minimum 1 year", "Minimum 1 an"))
        .max(50, t3("Máximo 50 anos", "Maximum 50 years", "Maximum 50 ans")),
      bank_code: z.string().optional(),
      financing_type: z.string().optional(),
      discount_rate: z.string().optional(),
      loan_term_months: z.preprocess((value) => {
        if (value === "" || value === null || value === undefined) return undefined;
        if (typeof value === "number" && (!Number.isFinite(value) || value <= 0)) return undefined;
        const parsed = typeof value === "number" ? value : Number(value);
        if (!Number.isFinite(parsed) || parsed <= 0) return undefined;
        return parsed;
      }, z.number().int().min(1).max(360).optional()),
      bank_branch: z.string().optional(),
      bank_rate_label: z.string().optional(),
      bank_rate_source_url: z.string().optional(),
    })
    .superRefine((val, ctx) => {
      const isAo = (val.country || "AO").toUpperCase() === "AO";
      if (isAo) {
        if (val.rep_id_number.length !== 14 || !isValidBiFormat(val.rep_id_number)) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["rep_id_number"],
            message: t3(
              "BI angolano inválido: 9 dígitos + 2 letras + 3 dígitos (ex: 006151112LA041)",
              "Invalid Angolan ID: 9 digits + 2 letters + 3 digits (e.g. 006151112LA041)",
              "Carte d'identité angolaise invalide : 9 chiffres + 2 lettres + 3 chiffres",
            ),
          });
        }
        if (!isValidLocalPhone(normalizeLocalPhone(val.rep_phone))) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["rep_phone"],
            message: t3(
              "Contacto angolano inválido: 9 dígitos começando por 9",
              "Invalid Angolan phone: 9 digits starting with 9",
              "Téléphone angolais invalide : 9 chiffres commençant par 9",
            ),
          });
        }
        if (
          val.company_phone &&
          val.company_phone.trim().length > 0 &&
          !isValidLocalPhone(normalizeLocalPhone(val.company_phone))
        ) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["company_phone"],
            message: t3(
              "Telefone da empresa inválido: 9 dígitos começando por 9",
              "Invalid company phone: 9 digits starting with 9",
              "Téléphone d'entreprise invalide : 9 chiffres commençant par 9",
            ),
          });
        }
      } else {
        const digits = val.rep_phone.replace(/\D/g, "");
        if (digits.length < 7) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["rep_phone"],
            message: t3(
              "Indique um contacto internacional válido (ex: +27110001234)",
              "Enter a valid international phone number (e.g. +27110001234)",
              "Indiquez un numéro international valide (ex. : +27110001234)",
            ),
          });
        }
      }
    });
}

export const wizardSchema = createWizardSchema("pt");

export type WizardValues = z.infer<typeof wizardSchema>;

export const STEP_FIELDS: (keyof WizardValues)[][] = [
  ["rep_full_name", "rep_email", "rep_id_number", "rep_phone"],
  [],
  [
    "company_name",
    "company_province",
    "company_municipality",
    "company_phone",
    "company_email",
    "company_website",
  ],
  ["name", "sector", "country", "currency", "investment_amount", "project_horizon_years"],
  ["bank_code", "financing_type", "discount_rate", "loan_term_months", "bank_branch"],
];
