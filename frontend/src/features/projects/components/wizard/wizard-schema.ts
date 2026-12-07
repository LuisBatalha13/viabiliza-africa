import { z } from "zod";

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

export const wizardSchema = z
  .object({
    rep_full_name: z.string().min(2, "Mínimo 2 caracteres no nome do representante"),
    rep_email: z.string().email("Email do representante inválido"),
    rep_id_number: z
      .string()
      .min(4, "Documento de identificação obrigatório (mín. 4 caracteres)")
      .max(40, "Máximo 40 caracteres"),
    rep_phone: z
      .string()
      .min(7, "Contacto obrigatório (mín. 7 dígitos)")
      .max(20, "Máximo 20 caracteres"),
    rep_role: z.string().optional(),
    company_tax_id: z.string().optional(),
    company_name: z.string().min(2, "Mínimo 2 caracteres no nome da empresa"),
    company_province: z.string().min(2, "Indique a província / estado da entidade"),
    company_municipality: z.string().min(2, "Indique o município / cidade da entidade"),
    company_address: z.string().optional(),
    company_activity: z.string().optional(),
    company_phone: z.string().optional(),
    company_email: z
      .string()
      .optional()
      .refine((v) => !v || v.trim().length === 0 || z.string().email().safeParse(v.trim()).success, {
        message: "Email da empresa inválido",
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
          message: "URL de website inválida (ex: https://empresa.co.ao ou empresa.com)",
        },
      ),
    company_latitude: z.string().optional(),
    company_longitude: z.string().optional(),
    geocode_verified: z.boolean(),
    geocode_source: z.string().optional(),
    name: z.string().min(2, "Mínimo 2 caracteres no nome do projecto"),
    description: z.string().optional(),
    sector: z.string().min(1, "Seleccione um sector de actividade"),
    country: z.string().min(1, "Seleccione um país"),
    currency: z.string().min(1, "Seleccione uma moeda"),
    promoter_type: z.string().optional(),
    study_tier: z.string().optional(),
    project_mode: z.string().optional(),
    investment_amount: z
      .string()
      .min(1, "Investimento total é obrigatório")
      .refine(
        (v) => {
          const parsed = parseFloat(parseMoneyInput(v) || v);
          return !isNaN(parsed) && parsed > 0;
        },
        {
          message: "O montante de investimento deve ser superior a zero",
        },
      ),
    project_horizon_years: z.number().min(1, "Mínimo 1 ano").max(50, "Máximo 50 anos"),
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
          message: "BI angolano inválido: 9 dígitos + 2 letras + 3 dígitos (ex: 006151112LA041)",
        });
      }
      if (!isValidLocalPhone(normalizeLocalPhone(val.rep_phone))) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["rep_phone"],
          message: "Contacto angolano inválido: 9 dígitos começando por 9",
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
          message: "Telefone da empresa inválido: 9 dígitos começando por 9",
        });
      }
    } else {
      const digits = val.rep_phone.replace(/\D/g, "");
      if (digits.length < 7) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ["rep_phone"],
          message: "Indique um contacto internacional válido (ex: +27110001234)",
        });
      }
    }
  });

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
