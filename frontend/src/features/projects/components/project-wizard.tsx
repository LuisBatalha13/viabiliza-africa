"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { useForm, useWatch, type Resolver, type FieldErrors } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  ArrowLeft,
  ArrowRight,
  Building2,
  CheckCircle2,
  Coins,
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  FileUp,
  Landmark,
  MapPin,
  Search,
  Sparkles,
  TrendingUp,
  UserRound,
} from "lucide-react";

import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { FormStepper, type FormStep } from "@/components/ui/form-stepper";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { PageLoader } from "@/components/ui/spinner";
import type { SearchableSelectOption } from "@/components/ui/searchable-select";
import { SearchableSelect } from "@/components/ui/searchable-select";
import { Textarea } from "@/components/ui/textarea";
import { PhoneInput } from "@/components/ui/phone-input";
import { ProjectReviewModal } from "@/features/projects/components/project-review-modal";
import { ProformaGeneratorModal } from "@/features/projects/components/proforma-generator-modal";
import { ApiError } from "@/lib/api/http-client";
import { officeApi } from "@/lib/api/office-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { OfficeClientCompany } from "@/lib/types/office";
import type { ExtractedCompanyFields, MetadataOption, Project, ProjectMetadata } from "@/lib/types/project";
import {
  formatBiInput,
  isValidBiFormat,
  isValidLocalPhone,
  normalizeBi,
  normalizeLocalPhone,
} from "@/lib/utils/angola-validation";
import { parseMoneyInput } from "@/lib/utils/format";

const wizardSchema = z
  .object({
    rep_full_name: z.string().min(2, "Mínimo 2 caracteres no nome do representante"),
    rep_email: z.string().email("Email do representante inválido"),
    rep_id_number: z.string().min(4, "Documento de identificação obrigatório (mín. 4 caracteres)").max(40, "Máximo 40 caracteres"),
    rep_phone: z.string().min(7, "Contacto obrigatório (mín. 7 dígitos)").max(20, "Máximo 20 caracteres"),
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

type WizardValues = z.infer<typeof wizardSchema>;

const STEP_FIELDS: (keyof WizardValues)[][] = [
  ["rep_full_name", "rep_email", "rep_id_number", "rep_phone"],
  [], // Passo 1: Dossier Documental (suporte opcional de aceleração com IA)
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

const WIZARD_STEPS: FormStep[] = [
  {
    id: "representative",
    title: "Representante",
    description: "Dados do responsável",
    icon: <UserRound className="h-5 w-5" />,
  },
  {
    id: "dossier",
    title: "Dossier",
    description: "Certidão e Pró-formas",
    icon: <FileText className="h-5 w-5" />,
  },
  {
    id: "company",
    title: "Empresa",
    description: "AGT, sede e contactos",
    icon: <Building2 className="h-5 w-5" />,
  },
  {
    id: "project",
    title: "Projecto",
    description: "Investimento e sector",
    icon: <Sparkles className="h-5 w-5" />,
  },
  {
    id: "bank",
    title: "Banco",
    description: "Financiamento e taxas",
    icon: <Landmark className="h-5 w-5" />,
  },
];

function toSelectOptions(items: MetadataOption[]) {
  return items.map((item) => ({ value: item.value, label: item.label }));
}

const DEFAULT_CURRENCY_BY_COUNTRY: Record<string, string> = {
  AO: "AOA",
  ZA: "ZAR",
  NG: "NGN",
  KE: "KES",
  GH: "GHS",
  MZ: "MZN",
  TZ: "TZS",
  SN: "XOF",
  CI: "XOF",
  CM: "XAF",
  GA: "XAF",
  EG: "EGP",
  MA: "MAD",
  ET: "ETB",
  BW: "BWP",
  NA: "NAD",
  RW: "RWF",
  UG: "UGX",
  ZM: "ZMW",
  CD: "CDF",
  ZW: "ZWG",
  MG: "MGA",
  MW: "MWK",
  MU: "MUR",
  SZ: "SZL",
  LS: "LSL",
  SC: "SCR",
  KM: "KMF",
};

type SadcSectorFilter = "all" | "PROMOVIDO_COM_INCENTIVOS" | "NECESSIDADE_ESTRUTURAL" | "DUAL";

interface ProjectWizardProps {
  project?: Project;
  prefill?: {
    sector?: string;
    province?: string;
    commodity?: string;
    importCategory?: string;
    clientId?: string;
    country?: string;
    currency?: string;
    investmentAmount?: string;
    name?: string;
  };
  onSuccess?: (project: Project) => void;
}

export function ProjectWizard({ project, prefill, onSuccess }: ProjectWizardProps) {
  const router = useRouter();
  const { user } = useAuth();
  const { locale } = useI18n();
  const isEn = locale === "en";
  const [step, setStep] = useState(0);
  const [metadata, setMetadata] = useState<ProjectMetadata | null>(null);
  const [municipalities, setMunicipalities] = useState<MetadataOption[]>([]);
  const [loadingMunicipalities, setLoadingMunicipalities] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [lookingUpNif, setLookingUpNif] = useState(false);
  const [loadingRate, setLoadingRate] = useState(false);
  const [loadingBranches, setLoadingBranches] = useState(false);
  const [bankBranches, setBankBranches] = useState<SearchableSelectOption[]>([]);
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [reviewValues, setReviewValues] = useState<WizardValues | null>(null);
  const [geocoding, setGeocoding] = useState(false);
  const [validatingBi, setValidatingBi] = useState(false);
  const [biVerified, setBiVerified] = useState(!!project?.rep_id_number);
  const [phoneOperator, setPhoneOperator] = useState<string | null>(null);
  const [officeClients, setOfficeClients] = useState<OfficeClientCompany[]>([]);
  const [selectedClientId, setSelectedClientId] = useState<string>(
    project?.client_company_id ?? prefill?.clientId ?? "",
  );
  const [sectorFilter, setSectorFilter] = useState<SadcSectorFilter>("all");
  const [rateInfo, setRateInfo] = useState<string | null>(
    project?.bank_rate_label
      ? `${project.bank_rate_label}${project.bank_rate_source_url ? ` · ${project.bank_rate_source_url}` : ""}`
      : null,
  );
  const [geoInfo, setGeoInfo] = useState<string | null>(
    project?.geocode_verified
      ? `Localização validada (${project.geocode_source === "google_maps" ? "Google Maps" : "INE"})`
      : null,
  );
  const documentFileRef = useRef<HTMLInputElement>(null);
  const certidaoFileRef = useRef<HTMLInputElement>(null);
  const proformaFileRef = useRef<HTMLInputElement>(null);
  const balancoFileRef = useRef<HTMLInputElement>(null);
  const [extractingDoc, setExtractingDoc] = useState(false);
  const [dossierFiles, setDossierFiles] = useState<
    Record<
      string,
      {
        filename: string;
        category: string;
        extracted: import("@/lib/types/project").ExtractedCompanyFields;
        uploadedAt: Date;
      }
    >
  >({});
  const [showProformaModal, setShowProformaModal] = useState(false);
  const [proformaHtml, setProformaHtml] = useState<string | null>(null);
  const [downloadingProformaPdf, setDownloadingProformaPdf] = useState(false);
  const lastSearchedNif = useRef<string | null>(project?.company_tax_id ?? null);

  const form = useForm<WizardValues>({
    resolver: zodResolver(wizardSchema) as Resolver<WizardValues>,
    defaultValues: {
      rep_full_name: project?.rep_full_name ?? user?.full_name ?? "",
      rep_email: project?.rep_email ?? user?.email ?? "",
      rep_id_number: project?.rep_id_number ?? "",
      rep_phone: project?.rep_phone ?? "",
      rep_role: project?.rep_role ?? "",
      company_tax_id: project?.company_tax_id ?? "",
      company_name: project?.company_name ?? "",
      company_province: project?.company_province ?? prefill?.province ?? "",
      company_municipality: project?.company_municipality ?? "",
      company_address: project?.company_address ?? "",
      company_activity:
        project?.company_activity ??
        (prefill?.commodity ? `Processamento / Substituição de importações (${prefill.commodity})` : ""),
      company_phone: project?.company_phone ?? "",
      company_email: project?.company_email ?? "",
      company_website: project?.company_website ?? "",
      company_latitude: project?.company_latitude ?? "",
      company_longitude: project?.company_longitude ?? "",
      geocode_verified: project?.geocode_verified ?? false,
      geocode_source: project?.geocode_source ?? "",
      name:
        project?.name ??
        prefill?.name ??
        (prefill?.commodity
          ? `Unidade de Industrialização (${prefill.commodity.replace(/_/g, " ")})`
          : ""),
      description: project?.description ?? "",
      sector: project?.sector ?? prefill?.sector ?? "",
      country: project?.country ?? prefill?.country ?? "AO",
      currency: project?.currency ?? prefill?.currency ?? "AOA",
      promoter_type: project?.promoter_type ?? "private_corporate",
      study_tier: project?.study_tier ?? "full_feasibility",
      project_mode: project?.project_mode ?? "greenfield",
      investment_amount: project?.investment_amount ?? prefill?.investmentAmount ?? "",
      project_horizon_years: project?.project_horizon_years ?? 5,
      bank_code: project?.bank_code ?? "",
      financing_type: project?.financing_type ?? "",
      discount_rate: project?.discount_rate ?? "",
      loan_term_months: project?.loan_term_months ?? undefined,
      bank_branch: project?.bank_branch ?? "",
      bank_rate_label: project?.bank_rate_label ?? "",
      bank_rate_source_url: project?.bank_rate_source_url ?? "",
    },
    mode: "onTouched",
  });

  const w = useWatch({ control: form.control });
  const province = w.company_province;
  const selectedBankCode = w.bank_code || "";
  const bankBranchRaw = w.bank_branch || "";
  const watchedHorizonYears = w.project_horizon_years;
  const watchedDiscountRate = w.discount_rate;
  const watchedSector = w.sector;
  const branchesRequestRef = useRef(0);

  useEffect(() => {
    void projectsApi.metadata().then(setMetadata);
  }, []);

  const applyClientCompany = useCallback(
    (client: OfficeClientCompany) => {
      setSelectedClientId(client.id);
      if (client.country) form.setValue("country", client.country.toUpperCase(), { shouldValidate: true });
      if (client.currency) form.setValue("currency", client.currency.toUpperCase(), { shouldValidate: true });
      if (client.promoter_type) form.setValue("promoter_type", client.promoter_type);
      if (client.sector) form.setValue("sector", client.sector);
      form.setValue("company_name", client.company_name, { shouldValidate: true });
      if (client.company_tax_id) form.setValue("company_tax_id", client.company_tax_id);
      if (client.company_province) form.setValue("company_province", client.company_province);
      if (client.company_municipality) form.setValue("company_municipality", client.company_municipality);
      if (client.company_address) form.setValue("company_address", client.company_address);
      if (client.company_activity) form.setValue("company_activity", client.company_activity);
      if (client.company_phone) form.setValue("company_phone", client.company_phone);
      if (client.company_email) form.setValue("company_email", client.company_email);
      if (client.company_website) form.setValue("company_website", client.company_website);
      if (client.rep_full_name) form.setValue("rep_full_name", client.rep_full_name, { shouldValidate: true });
      if (client.rep_email) form.setValue("rep_email", client.rep_email, { shouldValidate: true });
      if (client.rep_id_number) form.setValue("rep_id_number", client.rep_id_number, { shouldValidate: true });
      if (client.rep_phone) form.setValue("rep_phone", client.rep_phone, { shouldValidate: true });
      if (client.rep_role) form.setValue("rep_role", client.rep_role);
    },
    [form],
  );

  useEffect(() => {
    if (!user || (user.role !== "admin" && user.role !== "financial")) return;
    void officeApi
      .listClients()
      .then((res) => {
        setOfficeClients(res.items);
        if (prefill?.clientId && !project) {
          const found = res.items.find((c) => c.id === prefill.clientId);
          if (found) applyClientCompany(found);
        }
      })
      .catch(() => {});
  }, [applyClientCompany, prefill?.clientId, project, user]);

  useEffect(() => {
    if (!selectedBankCode || !province) {
      setBankBranches([]);
      setLoadingBranches(false);
      return;
    }

    const requestId = ++branchesRequestRef.current;
    setLoadingBranches(true);

    void projectsApi
      .getBankBranches(selectedBankCode, province)
      .then((result) => {
        if (requestId !== branchesRequestRef.current) return;

        const options: SearchableSelectOption[] = result.items.map((item) => ({
          value: item.value,
          label: item.label,
          description: item.description,
        }));

        const current = form.getValues("bank_branch");
        if (current && !options.some((o) => o.value === current || o.label === current)) {
          form.setValue("bank_branch", "");
        }

        setBankBranches(options);
      })
      .catch(() => {
        if (requestId === branchesRequestRef.current) setBankBranches([]);
      })
      .finally(() => {
        if (requestId === branchesRequestRef.current) setLoadingBranches(false);
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- reload when bank or company province changes
  }, [selectedBankCode, province]);

  useEffect(() => {
    const isAo = (w.country || "AO").toUpperCase() === "AO";
    if (!province || !isAo) {
      setMunicipalities([]);
      return;
    }
    setLoadingMunicipalities(true);
    void projectsApi
      .municipalities(province)
      .then((res) => setMunicipalities(res.municipalities))
      .catch(() => setMunicipalities([]))
      .finally(() => setLoadingMunicipalities(false));
  }, [province, w.country]);

  const banks = metadata?.banks ?? [];
  const selectedBank = banks.find((b) => b.value === selectedBankCode) ?? null;

  const handleLookupNif = useCallback(
    async (nifOverride?: string) => {
      const nif = (nifOverride ?? form.getValues("company_tax_id"))?.trim();
      if (!nif) {
        toast.error("Indique o NIF da empresa");
        return;
      }
      setLookingUpNif(true);
      try {
        const result = await projectsApi.lookupNif(nif);
        if (result.company_name) {
          form.setValue("company_name", result.company_name, { shouldValidate: true });
        }
        if (result.address) {
          form.setValue("company_address", result.address);
        }
        if (result.activity) {
          form.setValue("company_activity", result.activity);
        }
        if (result.province) {
          form.setValue("company_province", result.province, { shouldValidate: true });
        }
        if (result.municipality) {
          form.setValue("company_municipality", result.municipality, { shouldValidate: true });
        }
        if (result.phone) {
          form.setValue("company_phone", result.phone);
        }
        if (result.email) {
          form.setValue("company_email", result.email);
        }
        if (!form.getValues("name")?.trim() && result.company_name) {
          form.setValue("name", `Viabilidade — ${result.company_name}`, { shouldValidate: true });
        }
        toast.success(`Empresa encontrada: ${result.company_name}`);
      } catch (error) {
        toast.error(error instanceof ApiError ? error.message : "Não foi possível consultar o NIF");
      } finally {
        setLookingUpNif(false);
      }
    },
    [form],
  );

  const handleExtractDossierDocument = useCallback(
    async (file: File, category: "certidao" | "proforma" | "balanco" | "outro" = "certidao") => {
      setExtractingDoc(true);
      try {
        const result = await projectsApi.extractCompanyDocument(file);
        const extracted = result.extracted;

        setDossierFiles((prev) => ({
          ...prev,
          [category]: {
            filename: file.name,
            category,
            extracted,
            uploadedAt: new Date(),
          },
        }));

        if (extracted.nif) {
          form.setValue("company_tax_id", extracted.nif);
          lastSearchedNif.current = extracted.nif;
          void handleLookupNif(extracted.nif);
        }
        if (extracted.company_name) {
          form.setValue("company_name", extracted.company_name, { shouldValidate: true });
        }
        if (extracted.province) {
          form.setValue("company_province", extracted.province, { shouldValidate: true });
        }
        if (extracted.municipality) {
          form.setValue("company_municipality", extracted.municipality, { shouldValidate: true });
        }
        if (extracted.address) form.setValue("company_address", extracted.address);
        if (extracted.activity) form.setValue("company_activity", extracted.activity);
        if (extracted.email) form.setValue("company_email", extracted.email);
        if (extracted.phone) form.setValue("company_phone", extracted.phone);

        if (category === "proforma" && extracted.total_budget && extracted.total_budget > 0) {
          form.setValue("investment_amount", String(extracted.total_budget), { shouldValidate: true });
        }

        if (extracted.partners && extracted.partners.length > 0 && !form.getValues("rep_full_name")?.trim()) {
          form.setValue("rep_full_name", extracted.partners[0]);
        }

        const categoryLabels: Record<string, string> = {
          certidao: "Certidão Comercial",
          proforma: "Factura Pró-Forma",
          balanco: "Demonstrações Financeiras",
          outro: "Documento de suporte",
        };

        toast.success(
          `${categoryLabels[category]} analisada com sucesso! ${extracted.fields_found ?? 0} campo(s) integrados.`,
        );
      } catch (error) {
        toast.error(error instanceof ApiError ? error.message : "Erro ao ler documento");
      } finally {
        setExtractingDoc(false);
      }
    },
    [form, handleLookupNif],
  );

  const handleApplyGeneratedProforma = useCallback(
    (data: {
      filename: string;
      extracted: ExtractedCompanyFields;
      html: string;
      rawText: string;
      totalAmount: number;
      invoiceNumber: string;
    }) => {
      setDossierFiles((prev) => ({
        ...prev,
        proforma: {
          filename: data.filename,
          category: "proforma",
          extracted: data.extracted,
          uploadedAt: new Date(),
        },
      }));
      setProformaHtml(data.html);

      if (data.totalAmount && data.totalAmount > 0) {
        form.setValue("investment_amount", String(data.totalAmount), { shouldValidate: true });
      }
    },
    [form],
  );

  const handleDownloadProformaPdf = useCallback(async () => {
    if (!proformaHtml) return;
    setDownloadingProformaPdf(true);
    try {
      const { blob, filename } = await projectsApi.downloadProformaPdf({
        html: proformaHtml,
        invoice_number: dossierFiles["proforma"]?.filename?.includes("FP-")
          ? dossierFiles["proforma"].filename.replace(".pdf", "")
          : "FP-2026",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "Factura_ProForma_Oficial.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success("Factura Pró-Forma descarregada com sucesso em PDF!");
    } catch {
      toast.error("Erro ao descarregar PDF da Factura Pró-Forma");
    } finally {
      setDownloadingProformaPdf(false);
    }
  }, [proformaHtml, dossierFiles]);

  const handleExtractDocument = useCallback(
    (file: File) => handleExtractDossierDocument(file, "certidao"),
    [handleExtractDossierDocument],
  );

  const handleGeocode = useCallback(async () => {
    const prov = form.getValues("company_province");
    const mun = form.getValues("company_municipality");
    if (!prov || !mun) {
      toast.error("Seleccione província e município");
      return;
    }
    setGeocoding(true);
    try {
      const result = await projectsApi.geocode({
        province: prov,
        municipality: mun,
        address: form.getValues("company_address") || undefined,
      });
      form.setValue("company_latitude", result.latitude);
      form.setValue("company_longitude", result.longitude);
      form.setValue("geocode_verified", result.verified);
      form.setValue("geocode_source", result.source);
      if (result.formatted_address && !form.getValues("company_address")?.trim()) {
        form.setValue("company_address", result.formatted_address);
      }
      const sourceLabel = result.source === "google_maps" ? "Google Maps" : "Catálogo INE";
      setGeoInfo(`${result.formatted_address} · ${sourceLabel}`);
      toast.success(`Localização validada via ${sourceLabel}`);
    } catch (error) {
      setGeoInfo(null);
      form.setValue("geocode_verified", false);
      toast.error(error instanceof ApiError ? error.message : "Falha na geocodificação");
    } finally {
      setGeocoding(false);
    }
  }, [form]);

  const handleBankChange = useCallback(
    async (bankCode: string) => {
      form.setValue("bank_code", bankCode);
      form.setValue("bank_branch", "");
      if (!bankCode) {
        setRateInfo(null);
        setBankBranches([]);
        form.setValue("bank_rate_label", "");
        form.setValue("bank_rate_source_url", "");
        return;
      }
      setLoadingRate(true);
      try {
        const sector = form.getValues("sector") || undefined;
        const quote = await projectsApi.getBankDiscountRate(bankCode, sector);
        form.setValue("discount_rate", quote.discount_rate, { shouldValidate: true });
        form.setValue("bank_rate_label", quote.product_label);
        form.setValue("bank_rate_source_url", quote.source_url);
        setRateInfo(`${quote.product_label} · ${quote.source_url}`);
        toast.success(`Taxa ${quote.discount_rate}% obtida de ${quote.bank_name}`);
      } catch (error) {
        setRateInfo(null);
        toast.error(error instanceof ApiError ? error.message : "Não foi possível obter a taxa");
      } finally {
        setLoadingRate(false);
      }
    },
    [form],
  );

  const handleValidateBi = useCallback(async () => {
    const bi = normalizeBi(form.getValues("rep_id_number") || "");
    form.setValue("rep_id_number", formatBiInput(bi), { shouldValidate: true });
    if (!isValidBiFormat(bi)) {
      setBiVerified(false);
      toast.error("Formato de BI inválido");
      return false;
    }
    setValidatingBi(true);
    try {
      const result = await projectsApi.validateBi(bi);
      setBiVerified(true);
      if (result.normalized_value) {
        form.setValue("rep_id_number", result.normalized_value, { shouldValidate: true });
      }
      toast.success(result.message);
      return true;
    } catch (error) {
      setBiVerified(false);
      toast.error(error instanceof ApiError ? error.message : "BI inválido");
      return false;
    } finally {
      setValidatingBi(false);
    }
  }, [form]);

  const handleValidatePhone = useCallback(
    async (field: "rep_phone" | "company_phone", optional = false) => {
      const raw = form.getValues(field) || "";
      const phone = normalizeLocalPhone(raw);
      form.setValue(field, phone, { shouldValidate: true });
      if (!phone) {
        if (optional) return true;
        toast.error("Contacto é obrigatório");
        return false;
      }
      if (!isValidLocalPhone(phone)) {
        toast.error("Contacto inválido: 9 dígitos numéricos começando por 9");
        return false;
      }
      try {
        const result = await projectsApi.validatePhone(phone, optional);
        if (field === "rep_phone" && result.operator) {
          setPhoneOperator(result.operator);
        }
        return true;
      } catch (error) {
        toast.error(error instanceof ApiError ? error.message : "Telefone inválido");
        return false;
      }
    },
    [form],
  );

  async function goNext() {
    const fields = STEP_FIELDS[step];
    const valid = await form.trigger(fields);
    if (!valid) {
      const formErrors = form.formState.errors;
      const firstField = fields.find((f) => formErrors[f]);
      if (firstField && formErrors[firstField]?.message) {
        toast.error(formErrors[firstField]?.message);
      } else {
        toast.error("Preencha todos os campos obrigatórios deste passo");
      }
      return;
    }

    if (step === 0) {
      const phoneOk = await handleValidatePhone("rep_phone");
      if (!phoneOk) return;
      if (!biVerified) {
        const biOk = await handleValidateBi();
        if (!biOk) return;
      }
    }

    if (step === 2 && !form.getValues("geocode_verified")) {
      try {
        await handleGeocode();
      } catch {
        // Fallback silencioso — se a geocodificação remota falhar, o backend resolve pelo catálogo INE
      }
    }

    // Avançar de passo
    setStep((s) => Math.min(s + 1, WIZARD_STEPS.length - 1));
  }

  function goBack() {
    setStep((s) => Math.max(s - 1, 0));
  }

  const lastStepIndex = WIZARD_STEPS.length - 1;

  const onValidSubmit = async (values: WizardValues) => {
    // Só cria/actualiza no passo final (Dados bancários), nunca ao avançar
    if (step !== lastStepIndex) {
      return;
    }

    setSubmitting(true);
    try {
      const optionalText = (value?: string) => {
        const trimmed = value?.trim();
        return trimmed ? trimmed : undefined;
      };
      const loanTerm =
        typeof values.loan_term_months === "number" &&
        Number.isFinite(values.loan_term_months) &&
        values.loan_term_months > 0
          ? values.loan_term_months
          : undefined;
      const branchCode = values.bank_branch?.trim();
      const branchLabel = branchCode
        ? bankBranches.find((b) => b.value === branchCode)?.label ?? branchCode
        : undefined;

      let formattedWebsite = optionalText(values.company_website);
      if (formattedWebsite && !/^https?:\/\//i.test(formattedWebsite)) {
        formattedWebsite = `https://${formattedWebsite}`;
      }

      const payload = {
        name: values.name.trim(),
        description: optionalText(values.description),
        company_name: values.company_name.trim(),
        company_tax_id: optionalText(values.company_tax_id),
        sector: values.sector,
        country: values.country,
        currency: values.currency,
        promoter_type: values.promoter_type || "private_corporate",
        client_company_id: selectedClientId || undefined,
        investment_amount: parseMoneyInput(values.investment_amount) || values.investment_amount,
        project_horizon_years: values.project_horizon_years,
        discount_rate: optionalText(values.discount_rate),
        bank_code: optionalText(values.bank_code),
        bank_rate_label: optionalText(values.bank_rate_label),
        bank_rate_source_url: optionalText(values.bank_rate_source_url),
        rep_full_name: values.rep_full_name.trim(),
        rep_email: values.rep_email.trim(),
        rep_id_number: values.rep_id_number.trim(),
        rep_phone: values.rep_phone.trim(),
        rep_role: optionalText(values.rep_role),
        company_province: values.company_province,
        company_municipality: values.company_municipality,
        company_address: optionalText(values.company_address),
        company_activity: optionalText(values.company_activity),
        company_phone: optionalText(values.company_phone),
        company_email: optionalText(values.company_email),
        company_website: formattedWebsite,
        company_latitude: optionalText(values.company_latitude),
        company_longitude: optionalText(values.company_longitude),
        geocode_verified: values.geocode_verified,
        geocode_source: optionalText(values.geocode_source),
        financing_type: optionalText(values.financing_type),
        loan_term_months: loanTerm,
        bank_branch: branchLabel,
        study_tier: values.study_tier || "full_feasibility",
        project_mode: values.project_mode || "greenfield",
      };

      const result = project
        ? await projectsApi.update(project.id, payload)
        : await projectsApi.create(payload);

      toast.success(project ? "Projeto actualizado" : "Projeto criado com sucesso");
      onSuccess?.(result);
      if (!project) router.push(`/projects/${result.id}`);
    } catch (error) {
      if (error instanceof ApiError) {
        const detailText = error.details
          ? Object.entries(error.details)
              .map(([field, messages]) => `${field}: ${messages.join(", ")}`)
              .join(" · ")
          : "";
        toast.error(detailText || error.message || "Erro ao guardar projeto");
      } else {
        toast.error("Erro ao guardar projeto");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const onInvalidSubmit = (errors: FieldErrors<WizardValues>) => {
    const errorKeys = Object.keys(errors) as (keyof WizardValues)[];
    if (errorKeys.length === 0) return;

    const firstKey = errorKeys[0];
    const firstError = errors[firstKey];
    const message = firstError?.message || `Erro no campo: ${firstKey}`;
    toast.error(message);

    // Identificar em qual passo o campo pertence e navegar até lá
    const targetStep = STEP_FIELDS.findIndex((fields) => fields.includes(firstKey));
    if (targetStep !== -1 && targetStep !== step) {
      setStep(targetStep);
      toast.info(`A redirecionar para o Passo ${targetStep + 1} para correcção.`);
    }
  };

  function submitProject() {
    void form.handleSubmit(onValidSubmit, onInvalidSubmit)();
  }

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (step !== lastStepIndex) return;
    submitProject();
  }

  function handleFormKeyDown(event: KeyboardEvent<HTMLFormElement>) {
    if (event.key !== "Enter") return;
    if (step === lastStepIndex) return;
    const target = event.target as HTMLElement;
    if (target.tagName === "TEXTAREA") return;
    // Impede Enter de submeter o formulário nos passos intermédios
    event.preventDefault();
  }

  const provinceOptions = useMemo(
    () => toSelectOptions(metadata?.provinces ?? []),
    [metadata?.provinces],
  );
  const municipalityOptions = useMemo(
    () => toSelectOptions(municipalities),
    [municipalities],
  );

  const resolvedBankBranchValue = useMemo(() => {
    if (!bankBranchRaw) return "";
    const byValue = bankBranches.find((b) => b.value === bankBranchRaw);
    if (byValue) return bankBranchRaw;
    const byLabel = bankBranches.find((b) => b.label === bankBranchRaw);
    return byLabel?.value ?? bankBranchRaw;
  }, [bankBranchRaw, bankBranches]);

  function openReviewModal() {
    setReviewValues(form.getValues());
    setShowReviewModal(true);
  }

  if (!metadata) return <PageLoader message={isEn ? "Preparing project wizard..." : "A preparar formulário..."} />;

  const localizedSteps: FormStep[] = [
    { ...WIZARD_STEPS[0], title: isEn ? "Representative" : "Representante", description: isEn ? "Sponsor rep & country" : "Dados do responsável" },
    { ...WIZARD_STEPS[1], title: "Dossier", description: isEn ? "Incorporation & Pro-forma" : "Certidão e Pró-formas" },
    { ...WIZARD_STEPS[2], title: isEn ? "Company" : "Empresa", description: isEn ? "Tax ID & headquarters" : ((w.country || "AO").toUpperCase() === "AO" ? "AGT, sede e contactos" : "Registo fiscal e sede") },
    { ...WIZARD_STEPS[3], title: isEn ? "Project" : "Projecto", description: isEn ? "Investment & sector" : "Investimento e sector" },
    { ...WIZARD_STEPS[4], title: isEn ? "Banking" : "Banco", description: isEn ? "Financing & rates" : "Financiamento e taxas" },
  ];

  const isLastStep = step === localizedSteps.length - 1;

  return (
    <div className="project-wizard-shell rounded-2xl border border-zinc-200/80 p-6 shadow-sm md:p-8">
      <FormStepper steps={localizedSteps} currentStep={step} />

      <form onSubmit={handleFormSubmit} onKeyDown={handleFormKeyDown}>
        <div key={step} className="wizard-step-enter min-h-[420px]">
          {step === 0 ? (
            <section className="space-y-6">
              <header className="space-y-1">
                <h2 className="text-xl font-semibold text-zinc-900">
                  {isEn ? "Representative & Jurisdiction" : "Dados do representante & Jurisdição"}
                </h2>
                <p className="text-sm text-zinc-500">
                  {isEn
                    ? "Legal sponsor identification for investors, Governments, Universities and African DFIs/banks."
                    : "Identificação do responsável legal perante investidores, Governos, Universidades e bancos africanos."}
                </p>
              </header>
              {officeClients.length > 0 ? (
                <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-xs font-bold uppercase tracking-wide text-[#0B1F3A]">
                        {isEn
                          ? "Office Client / Promoter Company Registry"
                          : "Empresa Promotora Cadastrada no Escritório"}
                      </p>
                      <p className="text-[11px] text-zinc-600">
                        {isEn
                          ? "Select a registered client company to auto-fill entity and representative details."
                          : "Seleccione um cliente cadastrado no seu escritório para preencher automaticamente empresa, NIF, morada e representante."}
                      </p>
                    </div>
                  </div>
                  <div className="mt-2.5">
                    <select
                      value={selectedClientId}
                      onChange={(e) => {
                        const cid = e.target.value;
                        setSelectedClientId(cid);
                        const match = officeClients.find((c) => c.id === cid);
                        if (match) {
                          applyClientCompany(match);
                          toast.success(
                            isEn
                              ? `Client "${match.company_name}" loaded`
                              : `Empresa promotora "${match.company_name}" pré-preenchida`,
                          );
                        }
                      }}
                      className="w-full rounded-lg border border-teal-300 bg-white px-3 py-2 text-xs font-medium text-zinc-900 focus:border-[#0B1F3A] focus:outline-none"
                    >
                      <option value="">
                        {isEn
                          ? "— Fill manually or select a registered promoter company —"
                          : "— Preencher manualmente ou escolher empresa promotora do escritório —"}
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
              ) : null}
              <div className="grid gap-4 rounded-xl border border-zinc-200 bg-zinc-50/70 p-4 md:grid-cols-2">
                <SearchableSelect
                  label={isEn ? "Project Country *" : "País do Projecto *"}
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
                  label={isEn ? "Sponsor Institutional Profile" : "Perfil Institucional do Promotor"}
                  value={w.promoter_type || "private_corporate"}
                  onChange={(value) => form.setValue("promoter_type", value, { shouldValidate: true })}
                  options={(
                    metadata.promoter_types ?? [
                      { value: "private_corporate", label: "Empresa Privada / Sociedade Comercial", label_en: "Private Corporate / SME" },
                      { value: "government_public", label: "Governo / Ministério / Município", label_en: "Government / Ministry / Municipality" },
                      { value: "ppp_concession", label: "Parceria Público-Privada (PPP) / SPV", label_en: "Public-Private Partnership (PPP) / SPV" },
                      { value: "university_academic", label: "Universidade / Ensino Superior", label_en: "University / Academic Research" },
                      { value: "ngo_dfi", label: "ONG / Cooperativa / Agência DFI", label_en: "NGO / Cooperative / DFI Agency" },
                    ]
                  ).map((p) => ({ value: p.value, label: (isEn ? p.label_en : undefined) || p.label }))}
                />
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <Input
                  label="Nome completo *"
                  placeholder="Ex: Maria João da Silva"
                  {...form.register("rep_full_name")}
                  error={form.formState.errors.rep_full_name?.message}
                />
                <Input
                  label="Email *"
                  type="email"
                  placeholder="representante@entidade.africa"
                  {...form.register("rep_email")}
                  error={form.formState.errors.rep_email?.message}
                />
                {(w.country || "AO").toUpperCase() === "AO" ? (
                  <div>
                    <Input
                      label="Número do BI *"
                      placeholder="Ex: 006151112LA041"
                      maxLength={14}
                      value={w.rep_id_number || ""}
                      onChange={(e) => {
                        form.setValue("rep_id_number", formatBiInput(e.target.value), {
                          shouldValidate: true,
                        });
                        setBiVerified(false);
                      }}
                      error={form.formState.errors.rep_id_number?.message}
                    />
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        loading={validatingBi}
                        onClick={() => void handleValidateBi()}
                      >
                        Validar BI (Angola API)
                      </Button>
                      {biVerified ? (
                        <Badge className="gap-1 bg-emerald-100 text-emerald-800">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          BI confirmado
                        </Badge>
                      ) : null}
                    </div>
                    <p className="mt-1 text-xs text-zinc-500">
                      Formato: 9 dígitos + 2 letras + 3 dígitos
                    </p>
                  </div>
                ) : (
                  <Input
                    label="Documento de Identificação / Passaporte *"
                    placeholder="Ex: SA ID, Nigerian NIN ou Passaporte"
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
                    label="Contacto telefónico *"
                    value={w.rep_phone || ""}
                    onValueChange={(raw) => {
                      form.setValue("rep_phone", raw, { shouldValidate: true });
                      setPhoneOperator(null);
                    }}
                    error={form.formState.errors.rep_phone?.message}
                    hint={
                      phoneOperator
                        ? `Operadora: ${phoneOperator} · 9 dígitos começando por 9`
                        : "9 dígitos numéricos começando por 9"
                    }
                  />
                ) : (
                  <Input
                    label="Contacto Telefónico Internacional *"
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
                    label="Cargo / função"
                    placeholder="Ex: Director Geral, Gerente, Sócio-gerente"
                    {...form.register("rep_role")}
                  />
                </div>
              </div>
            </section>
          ) : null}

          {step === 1 ? (
            <section className="space-y-6">
              <header className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant="success" className="px-2.5 py-0.5 text-xs">
                    Inteligência Documental Bancária
                  </Badge>
                  <span className="text-xs text-zinc-500">Aviso 10/2022 BNA · AIPEX</span>
                </div>
                <h2 className="text-xl font-semibold text-zinc-900">Dossier Documental da Empresa</h2>
                <p className="text-sm text-zinc-600">
                  Carregue os documentos oficiais da empresa. A inteligência do ViabilizA+ extrai automaticamente NIF,
                  Capital Social, Sócios, Equipamentos/CAPEX e Faturação para preencher os formulários e enriquecer
                  as 23 secções do estudo de viabilidade.
                </p>
              </header>

              <div className="grid gap-4 md:grid-cols-3">
                {/* Card 1: Certidão Comercial / Pacto Social */}
                <div className="flex flex-col justify-between rounded-xl border border-emerald-100 bg-white p-5 shadow-sm transition-all hover:border-emerald-300">
                  <div className="space-y-3">
                    <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                      <Building2 className="h-6 w-6" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-zinc-900">Certidão Comercial / Pacto Social</h3>
                      <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                        Extrai NIF, Razão Social, Sede, Objecto Social, Capital Social e Sócios-Gerentes.
                      </p>
                    </div>
                    {dossierFiles["certidao"] ? (
                      <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5 text-xs text-emerald-800 space-y-1">
                        <div className="flex items-center gap-1.5 font-semibold text-emerald-900">
                          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                          <span className="truncate">{dossierFiles["certidao"].filename}</span>
                        </div>
                        {dossierFiles["certidao"].extracted.nif ? (
                          <p>NIF: <strong>{dossierFiles["certidao"].extracted.nif}</strong></p>
                        ) : null}
                        {dossierFiles["certidao"].extracted.share_capital ? (
                          <p>Capital: <strong>{dossierFiles["certidao"].extracted.share_capital}</strong></p>
                        ) : null}
                        {dossierFiles["certidao"].extracted.partners && dossierFiles["certidao"].extracted.partners.length > 0 ? (
                          <p className="truncate">Sócios: <strong>{dossierFiles["certidao"].extracted.partners.join(", ")}</strong></p>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                  <div className="mt-4 pt-3 border-t border-zinc-100">
                    <input
                      type="file"
                      ref={certidaoFileRef}
                      className="hidden"
                      accept=".pdf,.txt"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) void handleExtractDossierDocument(file, "certidao");
                      }}
                    />
                    <Button
                      type="button"
                      variant={dossierFiles["certidao"] ? "outline" : "primary"}
                      className="w-full text-xs"
                      loading={extractingDoc}
                      onClick={() => certidaoFileRef.current?.click()}
                    >
                      <FileUp className="h-3.5 w-3.5" />
                      {dossierFiles["certidao"] ? "Substituir Certidão" : "Carregar Certidão (PDF)"}
                    </Button>
                  </div>
                </div>

                {/* Card 2: Facturas Pró-Forma / Orçamentos CAPEX */}
                <div className="flex flex-col justify-between rounded-xl border border-teal-100 bg-white p-5 shadow-sm transition-all hover:border-teal-300">
                  <div className="space-y-3">
                    <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
                      <Coins className="h-6 w-6" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-zinc-900">Factura Pró-Forma / Cotações CAPEX</h3>
                      <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                        Cotações de máquinas, equipamentos e obras para justificar o montante de investimento.
                      </p>
                    </div>
                    {dossierFiles["proforma"] ? (
                      <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-2.5 text-xs text-teal-800 space-y-1">
                        <div className="flex items-center gap-1.5 font-semibold text-teal-900">
                          <CheckCircle2 className="h-4 w-4 text-teal-600 shrink-0" />
                          <span className="truncate">{dossierFiles["proforma"].filename}</span>
                        </div>
                        {dossierFiles["proforma"].extracted.total_budget ? (
                          <p>Orçamento: <strong>{Number(dossierFiles["proforma"].extracted.total_budget).toLocaleString()} AOA</strong></p>
                        ) : null}
                        {dossierFiles["proforma"].extracted.capex_items && dossierFiles["proforma"].extracted.capex_items.length > 0 ? (
                          <p>Itens identificados: <strong>{dossierFiles["proforma"].extracted.capex_items.length} equipamentos</strong></p>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                  <div className="mt-4 pt-3 border-t border-zinc-100 space-y-2">
                    <Button
                      type="button"
                      variant="primary"
                      className="w-full text-xs bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-medium shadow-sm"
                      onClick={() => setShowProformaModal(true)}
                    >
                      <Sparkles className="h-3.5 w-3.5 text-amber-300 mr-1" />
                      {dossierFiles["proforma"] ? "Regerar / Personalizar Pró-Forma" : "Gerar Pró-Forma Automática"}
                    </Button>

                    <div className="flex gap-2">
                      <input
                        type="file"
                        ref={proformaFileRef}
                        className="hidden"
                        accept=".pdf,.txt"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) void handleExtractDossierDocument(file, "proforma");
                        }}
                      />
                      <Button
                        type="button"
                        variant="outline"
                        className="w-full text-xs"
                        loading={extractingDoc}
                        onClick={() => proformaFileRef.current?.click()}
                      >
                        <FileSpreadsheet className="h-3.5 w-3.5 mr-1" />
                        {dossierFiles["proforma"] ? "Carregar Outro" : "Carregar Ficheiro (PDF)"}
                      </Button>

                      {proformaHtml ? (
                        <Button
                          type="button"
                          variant="outline"
                          className="text-xs shrink-0 px-2.5 text-teal-700 hover:bg-teal-50"
                          onClick={() => void handleDownloadProformaPdf()}
                          loading={downloadingProformaPdf}
                          title="Descarregar PDF Oficial da Factura Pró-Forma"
                        >
                          <Download className="h-3.5 w-3.5" />
                        </Button>
                      ) : null}
                    </div>
                  </div>
                </div>

                {/* Card 3: Demonstrações / Balanço / Modelo 1 */}
                <div className="flex flex-col justify-between rounded-xl border border-sky-100 bg-white p-5 shadow-sm transition-all hover:border-sky-300">
                  <div className="space-y-3">
                    <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-sky-50 text-sky-700">
                      <TrendingUp className="h-6 w-6" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-zinc-900">Balanço / Modelo 1 AGT</h3>
                      <p className="mt-1 text-xs text-zinc-500 leading-relaxed">
                        Demonstrações financeiras de exercícios anteriores (opcional para empresas em constituição).
                      </p>
                    </div>
                    {dossierFiles["balanco"] ? (
                      <div className="rounded-lg border border-sky-200 bg-sky-50/70 p-2.5 text-xs text-sky-800 space-y-1">
                        <div className="flex items-center gap-1.5 font-semibold text-sky-900">
                          <CheckCircle2 className="h-4 w-4 text-sky-600 shrink-0" />
                          <span className="truncate">{dossierFiles["balanco"].filename}</span>
                        </div>
                        <p>Métricas fiscais extraídas com sucesso.</p>
                      </div>
                    ) : null}
                  </div>
                  <div className="mt-4 pt-3 border-t border-zinc-100">
                    <input
                      type="file"
                      ref={balancoFileRef}
                      className="hidden"
                      accept=".pdf,.txt"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) void handleExtractDossierDocument(file, "balanco");
                      }}
                    />
                    <Button
                      type="button"
                      variant={dossierFiles["balanco"] ? "outline" : "secondary"}
                      className="w-full text-xs"
                      loading={extractingDoc}
                      onClick={() => balancoFileRef.current?.click()}
                    >
                      <FileText className="h-3.5 w-3.5" />
                      {dossierFiles["balanco"] ? "Substituir Balanço" : "Carregar Balanço (PDF)"}
                    </Button>
                  </div>
                </div>
              </div>

              {/* Informação contextual de apoio */}
              <div className="rounded-xl border border-amber-200/80 bg-amber-50/60 p-4 text-xs text-amber-900 flex items-start gap-3">
                <Sparkles className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <p className="font-medium text-amber-950">Avançar com inserção manual ou documentos existentes:</p>
                  <p className="mt-0.5 text-amber-800">
                    Se não tiver os ficheiros agora, pode clicar directamente em <strong>«Seguinte»</strong> para preencher ou validar os dados da empresa e do investimento manualmente. Poderá anexar o dossier documental a qualquer momento.
                  </p>
                </div>
              </div>
            </section>
          ) : null}

          {step === 2 ? (
            <section className="space-y-6">
              <header className="space-y-1">
                <h2 className="text-xl font-semibold text-zinc-900">
                  {isEn ? "Company & Legal Profile" : "Dados da empresa"}
                </h2>
                <p className="text-sm text-zinc-500">
                  {(w.country || "AO").toUpperCase() === "AO"
                    ? (isEn
                        ? "AGT tax lookup, administrative location (province/municipality), and official contacts."
                        : "Consulta AGT, localização administrativa (província/município) e contactos oficiais.")
                    : (isEn
                        ? `Tax registration, headquarters location (${w.country || "SADC"}), and corporate contacts.`
                        : `Registo fiscal, localização da sede (${w.country || "SADC"}) e contactos oficiais.`)}
                </p>
              </header>

              <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-4 space-y-3">
                <div className="grid gap-4 md:grid-cols-[1fr_auto]">
                  <div className="space-y-1">
                    <Input
                      label={
                        (w.country || "AO").toUpperCase() === "AO"
                          ? (isEn ? "Company NIF (Tax ID)" : "NIF da empresa")
                          : (isEn ? `Company Tax ID / Reg. No. (${w.country || "SADC"})` : `Identificador Fiscal / NUIT (${w.country || "SADC"})`)
                      }
                      placeholder={(w.country || "AO").toUpperCase() === "AO" ? "Ex: 5000450030" : "Ex: 400123456 / Reg. No."}
                      value={w.company_tax_id || ""}
                      onChange={(e) => {
                        const raw = e.target.value;
                        form.setValue("company_tax_id", raw, {
                          shouldDirty: true,
                          shouldValidate: true,
                        });
                        if ((w.country || "AO").toUpperCase() === "AO") {
                          const val = raw.replace(/\s+/g, "");
                          if (val.length === 10 && val !== lastSearchedNif.current) {
                            lastSearchedNif.current = val;
                            void handleLookupNif(val);
                          }
                        }
                      }}
                      onBlur={(e) => {
                        if ((w.country || "AO").toUpperCase() !== "AO") return;
                        const val = (e.target.value ?? "").replace(/\s+/g, "");
                        if (val.length >= 8 && val !== lastSearchedNif.current) {
                          lastSearchedNif.current = val;
                          void handleLookupNif(val);
                        }
                      }}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && (w.country || "AO").toUpperCase() === "AO") {
                          e.preventDefault();
                          const val = (form.getValues("company_tax_id") ?? "").replace(/\s+/g, "");
                          if (val) {
                            lastSearchedNif.current = val;
                            void handleLookupNif(val);
                          }
                        }
                      }}
                    />
                    <p className="text-xs text-zinc-500">
                      {(w.country || "AO").toUpperCase() === "AO"
                        ? (isEn
                            ? "Auto-lookup triggers on 10-digit NIF entry or blur."
                            : "A busca é automática ao digitar os 10 dígitos do NIF ou ao mudar de campo.")
                        : (isEn
                            ? "Enter company registration / Tax ID for reporting."
                            : "Introduza o identificador fiscal ou matrícula comercial para os relatórios.")}
                    </p>
                  </div>
                  {(w.country || "AO").toUpperCase() === "AO" ? (
                    <div className="flex items-start md:items-end">
                      <Button
                        type="button"
                        variant="outline"
                        loading={lookingUpNif}
                        onClick={() => {
                          const val = form.getValues("company_tax_id")?.trim();
                          lastSearchedNif.current = val || null;
                          void handleLookupNif(val);
                        }}
                      >
                        <Search className="h-4 w-4" />
                        {isEn ? "AGT Lookup" : "Buscar na AGT"}
                      </Button>
                    </div>
                  ) : null}
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="secondary"
                    loading={extractingDoc}
                    onClick={() => documentFileRef.current?.click()}
                  >
                    <FileUp className="h-4 w-4" />
                    Importar documento (PDF)
                  </Button>
                  <p className="text-xs text-zinc-600">
                    Carregue certidão ou alvará para preencher NIF, nome e contactos automaticamente.
                  </p>
                  <input
                    ref={documentFileRef}
                    type="file"
                    accept=".pdf,.txt"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) void handleExtractDocument(file);
                      e.target.value = "";
                    }}
                  />
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="md:col-span-2">
                  <Input
                    label="Nome da empresa *"
                    {...form.register("company_name")}
                    error={form.formState.errors.company_name?.message}
                  />
                </div>
                {w.company_activity ? (
                  <div className="md:col-span-2 rounded-lg bg-zinc-50 px-3 py-2 text-sm text-zinc-600">
                    <span className="font-medium text-zinc-700">Actividade (AGT): </span>
                    {w.company_activity}
                  </div>
                ) : null}
                {(w.country || "AO").toUpperCase() === "AO" ? (
                  <>
                    <SearchableSelect
                      label="Província *"
                      placeholder="Seleccionar província..."
                      searchPlaceholder="Pesquisar província..."
                      value={w.company_province || ""}
                      onChange={(value) => {
                        form.setValue("company_province", value, { shouldValidate: true });
                        form.setValue("company_municipality", "");
                        form.setValue("bank_branch", "");
                        form.setValue("geocode_verified", false);
                        setGeoInfo(null);
                      }}
                      options={provinceOptions}
                      error={form.formState.errors.company_province?.message}
                    />
                    <SearchableSelect
                      label="Município *"
                      placeholder={
                        loadingMunicipalities
                          ? "A carregar municípios..."
                          : province
                            ? "Seleccionar município..."
                            : "Seleccione primeiro a província"
                      }
                      searchPlaceholder="Pesquisar município..."
                      value={w.company_municipality || ""}
                      onChange={(value) => {
                        form.setValue("company_municipality", value, { shouldValidate: true });
                        form.setValue("geocode_verified", false);
                        setGeoInfo(null);
                      }}
                      options={municipalityOptions}
                      disabled={!province || loadingMunicipalities}
                      error={form.formState.errors.company_municipality?.message}
                    />
                  </>
                ) : (
                  <>
                    <Input
                      label="Província / Estado *"
                      placeholder="Ex: Gauteng, Lagos, Nairobi, Maputo..."
                      value={w.company_province || ""}
                      onChange={(e) =>
                        form.setValue("company_province", e.target.value, { shouldValidate: true })
                      }
                      error={form.formState.errors.company_province?.message}
                    />
                    <Input
                      label="Cidade / Município *"
                      placeholder="Ex: Johannesburg, Victoria Island, Nairobi..."
                      value={w.company_municipality || ""}
                      onChange={(e) =>
                        form.setValue("company_municipality", e.target.value, { shouldValidate: true })
                      }
                      error={form.formState.errors.company_municipality?.message}
                    />
                  </>
                )}
                <div className="md:col-span-2">
                  <Textarea
                    label="Morada / endereço"
                    rows={2}
                    placeholder="Rua, bairro, número..."
                    {...form.register("company_address")}
                  />
                </div>
                <div className="md:col-span-2 flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    loading={geocoding}
                    onClick={() => void handleGeocode()}
                    disabled={!province || !w.company_municipality}
                  >
                    <MapPin className="h-4 w-4" />
                    Validar localização
                  </Button>
                  {w.geocode_verified ? (
                    <Badge className="gap-1 bg-emerald-100 text-emerald-800">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Geocodificação confirmada
                    </Badge>
                  ) : null}
                </div>
                {geoInfo ? (
                  <p className="md:col-span-2 text-xs text-emerald-700">{geoInfo}</p>
                ) : null}
                {(w.country || "AO").toUpperCase() === "AO" ? (
                  <PhoneInput
                    label="Telefone da empresa"
                    value={w.company_phone || ""}
                    onValueChange={(raw) =>
                      form.setValue("company_phone", raw, { shouldValidate: true })
                    }
                    error={form.formState.errors.company_phone?.message}
                    hint="Opcional · 9 dígitos começando por 9"
                  />
                ) : (
                  <Input
                    label="Telefone da entidade (Opcional)"
                    placeholder="Ex: +27 11 000 0000 / +234 1 000 0000"
                    value={w.company_phone || ""}
                    onChange={(e) =>
                      form.setValue("company_phone", e.target.value, { shouldValidate: true })
                    }
                    error={form.formState.errors.company_phone?.message}
                  />
                )}
                <Input
                  label="Email da empresa"
                  type="email"
                  placeholder="contacto@empresa.co.ao"
                  {...form.register("company_email")}
                  error={form.formState.errors.company_email?.message}
                />
                <div className="md:col-span-2">
                  <Input
                    label="Website"
                    placeholder="https://www.empresa.co.ao"
                    {...form.register("company_website")}
                    error={form.formState.errors.company_website?.message}
                  />
                </div>
              </div>
            </section>
          ) : null}

          {step === 3 ? (
            <section className="space-y-6">
              <header className="space-y-1">
                <h2 className="text-xl font-semibold text-zinc-900">Dados do projecto</h2>
                <p className="text-sm text-zinc-500">
                  Defina o investimento, sector de actividade e horizonte temporal do estudo.
                </p>
              </header>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="md:col-span-2">
                  <Input
                    label="Nome do projecto *"
                    {...form.register("name")}
                    error={form.formState.errors.name?.message}
                  />
                </div>
                <div className="space-y-2 md:col-span-2">
                  {(() => {
                    const activeCountry = (w.country || "AO").toUpperCase();
                    const sadcIntel = metadata.sadc_intelligence;
                    const countryMatrix = sadcIntel?.country_sector_matrix?.[activeCountry] ?? {};
                    const agencyInfo = sadcIntel?.agencies?.[activeCountry];
                    const hasMatrix = Object.keys(countryMatrix).length > 0;
                    const filteredSectors = metadata.sectors.filter((sec) => {
                      if (sectorFilter === "all" || !hasMatrix) return true;
                      const info = countryMatrix[sec.value];
                      if (!info) return false;
                      if (sectorFilter === "DUAL") return info.tags.length === 2;
                      return info.tags.includes(sectorFilter);
                    });
                    const selectedSectorInfo = w.sector ? countryMatrix[w.sector] : undefined;

                    return (
                      <>
                        {hasMatrix ? (
                          <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-100 bg-teal-50/50 px-3 py-2">
                            <span className="mr-1 text-[11px] font-semibold text-teal-900">
                              Filtro SADC ({agencyInfo?.agency_name ?? activeCountry}):
                            </span>
                            {(
                              [
                                { id: "all", label: "Todos" },
                                { id: "PROMOVIDO_COM_INCENTIVOS", label: "Promovido c/ Incentivos" },
                                { id: "NECESSIDADE_ESTRUTURAL", label: "Défice Estrutural" },
                                { id: "DUAL", label: "Dupla Prioridade" },
                              ] as const
                            ).map((chip) => (
                              <button
                                key={chip.id}
                                type="button"
                                onClick={() => setSectorFilter(chip.id)}
                                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                                  sectorFilter === chip.id
                                    ? "bg-teal-700 text-white shadow-sm"
                                    : "bg-white text-zinc-700 ring-1 ring-zinc-200 hover:bg-teal-50"
                                }`}
                              >
                                {chip.label}
                              </button>
                            ))}
                          </div>
                        ) : null}

                        <SearchableSelect
                          label="Sector *"
                          placeholder="Seleccionar sector..."
                          searchPlaceholder="Pesquisar sector..."
                          value={w.sector || ""}
                          onChange={(value) => {
                            form.setValue("sector", value, { shouldValidate: true });
                            const bank = form.getValues("bank_code");
                            if (bank) void handleBankChange(bank);
                          }}
                          options={toSelectOptions(
                            filteredSectors.length > 0 ? filteredSectors : metadata.sectors,
                          )}
                          error={form.formState.errors.sector?.message}
                        />

                        {agencyInfo && selectedSectorInfo ? (
                          <div className="rounded-xl border border-zinc-200 bg-zinc-50/80 p-3 text-xs">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-semibold text-zinc-900">
                                {agencyInfo.country_name_pt} · Agência {agencyInfo.agency_name}
                              </span>
                              <div className="flex flex-wrap gap-1.5">
                                {selectedSectorInfo.tags.includes("PROMOVIDO_COM_INCENTIVOS") ? (
                                  <Badge variant="success">PROMOVIDO_COM_INCENTIVOS</Badge>
                                ) : null}
                                {selectedSectorInfo.tags.includes("NECESSIDADE_ESTRUTURAL") ? (
                                  <Badge variant="warning">NECESSIDADE_ESTRUTURAL</Badge>
                                ) : null}
                              </div>
                            </div>
                            {selectedSectorInfo.promoted_note_pt ? (
                              <p className="mt-1 text-zinc-700">
                                <strong>Incentivos / Foco IDE:</strong> {selectedSectorInfo.promoted_note_pt}
                              </p>
                            ) : null}
                            {selectedSectorInfo.deficit_note_pt ? (
                              <p className="mt-0.5 text-zinc-700">
                                <strong>Procura / Défice Estrutural:</strong> {selectedSectorInfo.deficit_note_pt}
                              </p>
                            ) : null}
                          </div>
                        ) : null}
                      </>
                    );
                  })()}
                </div>
                <SearchableSelect
                  label="País *"
                  value={w.country || ""}
                  onChange={(value) => {
                    const upper = value.toUpperCase();
                    form.setValue("country", upper, { shouldValidate: true });
                    if (!project && DEFAULT_CURRENCY_BY_COUNTRY[upper]) {
                      form.setValue("currency", DEFAULT_CURRENCY_BY_COUNTRY[upper], {
                        shouldValidate: true,
                      });
                    }
                  }}
                  options={toSelectOptions(metadata.countries)}
                  error={form.formState.errors.country?.message}
                />
                <SearchableSelect
                  label="Moeda *"
                  value={w.currency || ""}
                  onChange={(value) => form.setValue("currency", value, { shouldValidate: true })}
                  options={toSelectOptions(metadata.currencies)}
                  error={form.formState.errors.currency?.message}
                />
                <MoneyInput
                  label="Investimento total *"
                  placeholder="Ex: 1.500.000"
                  value={w.investment_amount || ""}
                  onValueChange={(raw) =>
                    form.setValue("investment_amount", raw, { shouldValidate: true, shouldDirty: true })
                  }
                  error={form.formState.errors.investment_amount?.message}
                />
                <div className="space-y-1.5">
                  <Input
                    label="Horizonte (anos) *"
                    type="number"
                    {...form.register("project_horizon_years", { valueAsNumber: true })}
                    error={form.formState.errors.project_horizon_years?.message}
                  />
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] text-zinc-500">Padrão Angola/SADC:</span>
                    {(metadata.standard_horizons ?? [5, 10, 15]).map((yr) => {
                      const active = Number(watchedHorizonYears) === yr;
                      return (
                        <button
                          key={yr}
                          type="button"
                          onClick={() =>
                            form.setValue("project_horizon_years", yr, {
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
                          {yr} anos
                        </button>
                      );
                    })}
                  </div>
                </div>
                <div className="md:col-span-2 grid gap-4 md:grid-cols-2">
                  <SearchableSelect
                    label={isEn ? "UNIDO / VIM® Study Precision Gate" : "Grau do Estudo VIM® (Precisão UNIDO)"}
                    value={w.study_tier || "full_feasibility"}
                    onChange={(value) => form.setValue("study_tier", value, { shouldValidate: true })}
                    options={(
                      metadata.vim?.study_tiers ?? [
                        { value: "opportunity", label: "Estudo de Oportunidade (±30%)" },
                        { value: "pre_feasibility", label: "Pré-Viabilidade (±20%)" },
                        { value: "full_feasibility", label: "Viabilidade Completa (±10%)" },
                        { value: "bankable_appraisal", label: "Appraisal Bancável / DFI (±5%)" },
                      ]
                    ).map((st) => ({ value: st.value, label: st.label }))}
                  />
                  <SearchableSelect
                    label={isEn ? "Project Mode (IPPA Module 6)" : "Modo de Implantação (IPPA Mód. 6)"}
                    value={w.project_mode || "greenfield"}
                    onChange={(value) => form.setValue("project_mode", value, { shouldValidate: true })}
                    options={(
                      metadata.vim?.project_modes ?? [
                        { value: "greenfield", label: "Novo Empreendimento (Greenfield)" },
                        { value: "expansion_modernization", label: "Expansão / Modernização (Brownfield)" },
                      ]
                    ).map((m) => ({ value: m.value, label: m.label }))}
                  />
                </div>
                <div className="md:col-span-2">
                  <Textarea
                    label="Descrição do projecto"
                    rows={4}
                    placeholder="Descreva brevemente o objecto do investimento, mercado-alvo e diferenciais..."
                    {...form.register("description")}
                  />
                </div>
              </div>
            </section>
          ) : null}

          {step === 4 ? (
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
                        onChange={(value) => void handleBankChange(value)}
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
                  value={w.financing_type || ""}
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
                  value={
                    Number.isFinite(w.loan_term_months)
                      ? String(w.loan_term_months)
                      : ""
                  }
                  onChange={(event) => {
                    const raw = event.target.value.trim();
                    if (!raw) {
                      form.setValue("loan_term_months", undefined, { shouldValidate: true });
                      return;
                    }
                    const parsed = Number(raw);
                    form.setValue(
                      "loan_term_months",
                      Number.isFinite(parsed) ? parsed : undefined,
                      { shouldValidate: true },
                    );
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
                        <strong>Empresa:</strong> {w.company_name || "—"}
                      </li>
                      <li>
                        <strong>Projecto:</strong> {w.name || "—"} ·{" "}
                        {metadata.sectors.find((s) => s.value === watchedSector)?.label ??
                          "—"}
                      </li>
                      <li>
                        <strong>Investimento:</strong> {w.investment_amount || "—"}{" "}
                        {w.currency}
                      </li>
                    </ul>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    className="shrink-0 border-emerald-300 bg-white/90 text-emerald-800 hover:border-emerald-400 hover:bg-emerald-50"
                    onClick={openReviewModal}
                  >
                    <Eye className="h-4 w-4" />
                    Ver resumo completo
                  </Button>
                </div>
              </div>
            </section>
          ) : null}
        </div>

        <div className="mt-8 flex flex-col-reverse gap-3 border-t border-zinc-100 pt-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            {step > 0 ? (
              <Button type="button" variant="outline" onClick={goBack} className="w-full sm:w-auto">
                <ArrowLeft className="h-4 w-4" />
                {isEn ? "Previous" : "Anterior"}
              </Button>
            ) : project ? (
              <Button type="button" variant="outline" onClick={() => router.back()} className="w-full sm:w-auto">
                {isEn ? "Cancel" : "Cancelar"}
              </Button>
            ) : null}
          </div>
          <div className="flex w-full gap-3 sm:w-auto">
            {!isLastStep ? (
              <Button type="button" onClick={() => void goNext()} className="w-full sm:w-auto">
                {isEn ? "Next" : "Seguinte"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : (
              <Button
                type="button"
                loading={submitting}
                className="w-full sm:w-auto shadow-md"
                onClick={() => {
                  if (step !== lastStepIndex) return;
                  void submitProject();
                }}
              >
                {project
                  ? (isEn ? "Save changes" : "Guardar alterações")
                  : (isEn ? "Create project" : "Criar projecto")}
              </Button>
            )}
          </div>
        </div>
      </form>

      <ProjectReviewModal
        open={showReviewModal}
        onClose={() => setShowReviewModal(false)}
        values={reviewValues ?? form.getValues()}
        metadata={metadata}
        municipalities={municipalities}
        bankBranches={bankBranches}
        biVerified={biVerified}
        geoInfo={geoInfo}
        phoneOperator={phoneOperator}
        rateInfo={rateInfo}
        onEditStep={setStep}
      />

      <ProformaGeneratorModal
        open={showProformaModal}
        onClose={() => setShowProformaModal(false)}
        defaultSector={form.getValues("company_activity") || "agricultura"}
        defaultCompany={form.getValues("company_name") || form.getValues("rep_full_name") || ""}
        defaultNif={form.getValues("company_tax_id") || form.getValues("rep_id_number") || ""}
        defaultBudget={Number(form.getValues("investment_amount")) || 50_000_000}
        onApplyProforma={handleApplyGeneratedProforma}
      />
    </div>
  );
}
