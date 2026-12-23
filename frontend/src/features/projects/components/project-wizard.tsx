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
  FileText,
  FileUp,
  Landmark,
  MapPin,
  Search,
  Sparkles,
  UserRound,
  Zap,
} from "lucide-react";

import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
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
import { QuickProjectForm } from "@/features/projects/components/wizard/quick-project-form";
import { WizardBankStep } from "@/features/projects/components/wizard/wizard-bank-step";
import {
  WizardDossierStep,
  type DossierFileEntry,
} from "@/features/projects/components/wizard/wizard-dossier-step";
import {
  createWizardSchema,
  DEFAULT_CURRENCY_BY_COUNTRY,
  STEP_FIELDS,
  toSelectOptions,
  type SadcSectorFilter,
  type WizardValues,
} from "@/features/projects/components/wizard/wizard-schema";
import { ApiError } from "@/lib/api/http-client";
import { geoApi } from "@/lib/api/geo-api";
import { officeApi } from "@/lib/api/office-api";
import { projectsApi } from "@/lib/api/projects-api";
import { AfricaInteractiveMap } from "@/components/geo/africa-interactive-map";
import type { AfricaCorridor, AfricaCountryHub, AfricaPort, GeoSiteTelemetry } from "@/lib/types/geo";
import type { OfficeClientCompany } from "@/lib/types/office";
import type { ExtractedCompanyFields, MetadataOption, Project, ProjectMetadata } from "@/lib/types/project";
import {
  formatBiInput,
  isValidBiFormat,
  isValidLocalPhone,
  normalizeBi,
  normalizeLocalPhone,
} from "@/lib/utils/angola-validation";
import { localizeCountry, localizeProjectSector } from "@/lib/i18n/project-labels";
import { parseMoneyInput } from "@/lib/utils/format";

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
  const [step, setStep] = useState(0);
  const [creationMode, setCreationMode] = useState<"quick" | "full">(project ? "full" : "quick");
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
  const [showOfficeClientPicker, setShowOfficeClientPicker] = useState<boolean>(
    Boolean(prefill?.clientId),
  );
  const [sectorFilter, setSectorFilter] = useState<SadcSectorFilter>("all");
  const [rateInfo, setRateInfo] = useState<string | null>(
    project?.bank_rate_label
      ? `${project.bank_rate_label}${project.bank_rate_source_url ? ` · ${project.bank_rate_source_url}` : ""}`
      : null,
  );
  const [geoInfo, setGeoInfo] = useState<string | null>(
    project?.geocode_verified
      ? `${tri(locale, "Localização validada", "Location validated", "Localisation validée")} (${
          project.geocode_source === "google_maps"
            ? "Google Maps"
            : project.geocode_source === "osm_nominatim"
              ? "OpenStreetMap"
              : project.geocode_source === "interactive_map"
                ? tri(locale, "Mapa Interactivo", "Interactive Map", "Carte Interactive")
                : tri(locale, "INE / África", "INE / Africa", "INE / Afrique")
        })`
      : null,
  );
  const [geoTelemetry, setGeoTelemetry] = useState<GeoSiteTelemetry | null>(
    (project?.bankable_dossier?.geo_telemetry as GeoSiteTelemetry | undefined) ?? null,
  );
  const [measuringTelemetry, setMeasuringTelemetry] = useState(false);
  const [geoCatalog, setGeoCatalog] = useState<{
    countries: Record<string, AfricaCountryHub>;
    ports: AfricaPort[];
    corridors: AfricaCorridor[];
  } | null>(null);
  const documentFileRef = useRef<HTMLInputElement>(null);
  const certidaoFileRef = useRef<HTMLInputElement>(null);
  const proformaFileRef = useRef<HTMLInputElement>(null);
  const balancoFileRef = useRef<HTMLInputElement>(null);
  const [extractingDoc, setExtractingDoc] = useState(false);
  const [dossierFiles, setDossierFiles] = useState<Record<string, DossierFileEntry>>({});
  const [showProformaModal, setShowProformaModal] = useState(false);
  const [proformaHtml, setProformaHtml] = useState<string | null>(null);
  const [proformaPayload, setProformaPayload] = useState<Record<string, unknown> | null>(null);
  const [downloadingProformaPdf, setDownloadingProformaPdf] = useState(false);
  const lastSearchedNif = useRef<string | null>(project?.company_tax_id ?? null);

  const activeSchema = useMemo(() => createWizardSchema(locale), [locale]);

  const form = useForm<WizardValues>({
    resolver: zodResolver(activeSchema) as Resolver<WizardValues>,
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
        (prefill?.commodity
          ? tri(
              locale,
              `Processamento / Substituição de importações (${prefill.commodity})`,
              `Processing / Import substitution (${prefill.commodity})`,
              `Transformation / Substitution d'importations (${prefill.commodity})`,
            )
          : ""),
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
          ? tri(
              locale,
              `Unidade de Industrialização (${prefill.commodity.replace(/_/g, " ")})`,
              `Industrialization Unit (${prefill.commodity.replace(/_/g, " ")})`,
              `Unité d'Industrialisation (${prefill.commodity.replace(/_/g, " ")})`,
            )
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
    void projectsApi.metadata(locale).then(setMetadata);
    void geoApi.getCatalog().then(setGeoCatalog).catch(() => undefined);
  }, [locale]);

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
        toast.error(
          tri(locale, "Indique o NIF da empresa", "Enter the company Tax ID", "Indiquez le NIF de l'entreprise"),
        );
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
          form.setValue(
            "name",
            tri(
              locale,
              `Viabilidade — ${result.company_name}`,
              `Feasibility — ${result.company_name}`,
              `Faisabilité — ${result.company_name}`,
            ),
            { shouldValidate: true },
          );
        }
        toast.success(
          tri(
            locale,
            `Empresa encontrada: ${result.company_name}`,
            `Company found: ${result.company_name}`,
            `Entreprise trouvée : ${result.company_name}`,
          ),
        );
      } catch (error) {
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(
                locale,
                "Não foi possível consultar o NIF",
                "Could not look up Tax ID",
                "Impossible de consulter le NIF",
              ),
        );
      } finally {
        setLookingUpNif(false);
      }
    },
    [form, locale],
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

        if (category === "balanco") {
          form.setValue("project_mode", "expansion_modernization", { shouldValidate: true });
        }

        if (extracted.partners && extracted.partners.length > 0 && !form.getValues("rep_full_name")?.trim()) {
          form.setValue("rep_full_name", extracted.partners[0]);
        }

        const categoryLabels: Record<string, string> = {
          certidao: tri(locale, "Certidão Comercial", "Commercial Certificate", "Extrait Commercial"),
          proforma: tri(locale, "Factura Pró-Forma", "Pro-Forma Invoice", "Facture Pro-Forma"),
          balanco: tri(locale, "Demonstrações Financeiras", "Financial Statements", "États Financiers"),
          outro: tri(locale, "Documento de suporte", "Supporting document", "Document justificatif"),
        };

        toast.success(
          tri(
            locale,
            `${categoryLabels[category]} analisada com sucesso! ${extracted.fields_found ?? 0} campo(s) integrados.`,
            `${categoryLabels[category]} analyzed successfully! ${extracted.fields_found ?? 0} field(s) imported.`,
            `${categoryLabels[category]} analysé avec succès ! ${extracted.fields_found ?? 0} champ(s) importé(s).`,
          ),
        );
      } catch (error) {
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(locale, "Erro ao ler documento", "Error reading document", "Erreur lors de la lecture du document"),
        );
      } finally {
        setExtractingDoc(false);
      }
    },
    [form, handleLookupNif, locale],
  );

  const handleApplyGeneratedProforma = useCallback(
    (data: {
      filename: string;
      extracted: ExtractedCompanyFields;
      html: string;
      rawText: string;
      totalAmount: number;
      invoiceNumber: string;
      proformaData: Record<string, unknown>;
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
      setProformaPayload(data.proformaData);

      if (data.totalAmount && data.totalAmount > 0) {
        form.setValue("investment_amount", String(data.totalAmount), { shouldValidate: true });
      }
    },
    [form],
  );

  const handleDownloadProformaPdf = useCallback(async () => {
    if (!proformaPayload && !proformaHtml) return;
    setDownloadingProformaPdf(true);
    try {
      const { blob, filename } = await projectsApi.downloadProformaPdf(
        proformaPayload
          ? {
              proforma_data: proformaPayload,
              invoice_number: dossierFiles["proforma"]?.filename?.includes("FP-")
                ? dossierFiles["proforma"].filename.replace(".pdf", "")
                : "FP-2026",
            }
          : {
              target_budget: Number(form.getValues("investment_amount")) || undefined,
              client_name: form.getValues("company_name") || undefined,
              client_tax_id: form.getValues("company_tax_id") || undefined,
            },
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "Factura_ProForma_Oficial.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(
        tri(
          locale,
          "Factura Pró-Forma descarregada com sucesso em PDF!",
          "Pro-Forma Invoice PDF downloaded successfully!",
          "Facture Pro-Forma téléchargée en PDF avec succès !",
        ),
      );
    } catch {
      toast.error(
        tri(
          locale,
          "Erro ao descarregar PDF da Factura Pró-Forma",
          "Error downloading Pro-Forma Invoice PDF",
          "Erreur lors du téléchargement du PDF Pro-Forma",
        ),
      );
    } finally {
      setDownloadingProformaPdf(false);
    }
  }, [proformaHtml, dossierFiles, locale]);

  const handleExtractDocument = useCallback(
    (file: File) => handleExtractDossierDocument(file, "certidao"),
    [handleExtractDossierDocument],
  );

  const handleGeocode = useCallback(async () => {
    const country = (form.getValues("country") || "AO").toUpperCase();
    const prov = form.getValues("company_province") || "";
    const mun = form.getValues("company_municipality") || "";
    const address = form.getValues("company_address") || "";
    if (country === "AO" && (!prov || !mun)) {
      toast.error(
        tri(
          locale,
          "Seleccione província e município em Angola",
          "Select province and municipality in Angola",
          "Sélectionnez la province et la municipalité en Angola",
        ),
      );
      return;
    }
    if (country !== "AO" && !prov.trim() && !mun.trim() && !address.trim()) {
      toast.error(
        tri(
          locale,
          "Indique província, cidade ou endereço para localizar no mapa",
          "Enter province, city or address to locate on map",
          "Indiquez la province, ville ou adresse pour localiser sur la carte",
        ),
      );
      return;
    }
    setGeocoding(true);
    try {
      const result = await projectsApi.geocode({
        country,
        province: prov || undefined,
        municipality: mun || undefined,
        address: address || undefined,
        include_telemetry: true,
      });
      form.setValue("company_latitude", result.latitude);
      form.setValue("company_longitude", result.longitude);
      form.setValue("geocode_verified", result.verified);
      form.setValue("geocode_source", result.source);
      if (result.formatted_address && !form.getValues("company_address")?.trim()) {
        form.setValue("company_address", result.formatted_address);
      }
      if (result.telemetry) {
        setGeoTelemetry(result.telemetry);
      }
      const sourceLabel =
        result.source === "google_maps"
          ? "Google Maps"
          : result.source === "osm_nominatim"
            ? "OpenStreetMap"
            : result.source === "ine_angola"
              ? tri(locale, "Catálogo INE", "INE Catalog", "Catalogue INE")
              : tri(locale, "Hub Regional África", "Africa Regional Hub", "Hub Régional Afrique");
      setGeoInfo(`${result.formatted_address} · ${sourceLabel}`);
      toast.success(
        tri(
          locale,
          `Localização validada via ${sourceLabel}`,
          `Location validated via ${sourceLabel}`,
          `Localisation validée via ${sourceLabel}`,
        ),
      );
    } catch (error) {
      setGeoInfo(null);
      form.setValue("geocode_verified", false);
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Falha na geocodificação", "Geocoding failed", "Échec du géocodage"),
      );
    } finally {
      setGeocoding(false);
    }
  }, [form, locale]);

  const handleMapPick = useCallback(
    async (lat: number, lng: number) => {
      const country = (form.getValues("country") || "AO").toUpperCase();
      const sector = form.getValues("sector") || undefined;
      form.setValue("company_latitude", lat.toFixed(6));
      form.setValue("company_longitude", lng.toFixed(6));
      form.setValue("geocode_verified", true);
      form.setValue("geocode_source", "interactive_map");
      setMeasuringTelemetry(true);
      try {
        const t = await geoApi.measureTelemetry({
          latitude: lat,
          longitude: lng,
          country,
          sector,
          include_live_osm: true,
        });
        setGeoTelemetry(t);
        setGeoInfo(
          `${tri(locale, "Ponto GPS", "GPS Point", "Point GPS")} (${lat.toFixed(4)}, ${lng.toFixed(4)}) · ${tri(locale, "Mercado", "Market", "Marché")} ${t.nearest_market} (${t.distance_to_market_km} km) · ${t.nearest_corridor?.name_pt ?? tri(locale, "Corredor", "Corridor", "Corridor")}`,
        );
        toast.success(
          tri(
            locale,
            `Telemetria medida via ${t.osrm_live_verified ? "OSRM + OSM" : "Geodésica"}`,
            `Telemetry measured via ${t.osrm_live_verified ? "OSRM + OSM" : "Geodesic"}`,
            `Télémétrie mesurée via ${t.osrm_live_verified ? "OSRM + OSM" : "Géodésique"}`,
          ),
        );
      } catch (error) {
        setGeoInfo(`${tri(locale, "Ponto GPS seleccionado", "Selected GPS point", "Point GPS sélectionné")} (${lat.toFixed(4)}, ${lng.toFixed(4)})`);
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(
                locale,
                "Telemetria indisponível; coordenadas guardadas",
                "Telemetry unavailable; coordinates saved",
                "Télémétrie indisponible ; coordonnées enregistrées",
              ),
        );
      } finally {
        setMeasuringTelemetry(false);
      }
    },
    [form, locale],
  );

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
        toast.success(
          tri(
            locale,
            `Taxa ${quote.discount_rate}% obtida de ${quote.bank_name}`,
            `Rate ${quote.discount_rate}% fetched from ${quote.bank_name}`,
            `Taux ${quote.discount_rate}% obtenu de ${quote.bank_name}`,
          ),
        );
      } catch (error) {
        setRateInfo(null);
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(
                locale,
                "Não foi possível obter a taxa",
                "Could not fetch discount rate",
                "Impossible d'obtenir le taux",
              ),
        );
      } finally {
        setLoadingRate(false);
      }
    },
    [form, locale],
  );

  const handleValidateBi = useCallback(async () => {
    const bi = normalizeBi(form.getValues("rep_id_number") || "");
    form.setValue("rep_id_number", formatBiInput(bi), { shouldValidate: true });
    if (!isValidBiFormat(bi)) {
      setBiVerified(false);
      toast.error(tri(locale, "Formato de BI inválido", "Invalid ID format", "Format de pièce d'identité invalide"));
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
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "BI inválido", "Invalid ID", "Pièce d'identité invalide"),
      );
      return false;
    } finally {
      setValidatingBi(false);
    }
  }, [form, locale]);

  const handleValidatePhone = useCallback(
    async (field: "rep_phone" | "company_phone", optional = false) => {
      const raw = form.getValues(field) || "";
      const phone = normalizeLocalPhone(raw);
      form.setValue(field, phone, { shouldValidate: true });
      if (!phone) {
        if (optional) return true;
        toast.error(tri(locale, "Contacto é obrigatório", "Phone number is required", "Le téléphone est obligatoire"));
        return false;
      }
      if (!isValidLocalPhone(phone)) {
        toast.error(
          tri(
            locale,
            "Contacto inválido: 9 dígitos numéricos começando por 9",
            "Invalid phone: 9 digits starting with 9",
            "Téléphone invalide : 9 chiffres commençant par 9",
          ),
        );
        return false;
      }
      try {
        const result = await projectsApi.validatePhone(phone, optional);
        if (field === "rep_phone" && result.operator) {
          setPhoneOperator(result.operator);
        }
        return true;
      } catch (error) {
        toast.error(
          error instanceof ApiError
            ? error.message
            : tri(locale, "Telefone inválido", "Invalid phone", "Téléphone invalide"),
        );
        return false;
      }
    },
    [form, locale],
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
        toast.error(
          tri(
            locale,
            "Preencha todos os campos obrigatórios deste passo",
            "Fill in all required fields in this step",
            "Remplissez tous les champs obligatoires de cette étape",
          ),
        );
      }
      return;
    }

    if (step === 0) {
      const isAngola = (form.getValues("country") || "AO").toUpperCase() === "AO";
      if (isAngola) {
        const phoneOk = await handleValidatePhone("rep_phone");
        if (!phoneOk) return;
        if (!biVerified) {
          const biOk = await handleValidateBi();
          if (!biOk) return;
        }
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

      const balancoNum = dossierFiles["balanco"]?.extracted?.financial_metrics?.numeric;
      if (!project && balancoNum && typeof window !== "undefined") {
        try {
          sessionStorage.setItem(
            `va-expansion-prefill-${result.id}`,
            JSON.stringify(balancoNum),
          );
        } catch {
          /* ignore storage quota errors */
        }
      }

      toast.success(
        project
          ? tri(locale, "Projeto actualizado", "Project updated", "Projet mis à jour")
          : tri(locale, "Projeto criado com sucesso", "Project created successfully", "Projet créé avec succès"),
      );
      onSuccess?.(result);
      if (!project) router.push(`/projects/${result.id}`);
    } catch (error) {
      if (error instanceof ApiError) {
        const detailText = error.details
          ? Object.entries(error.details)
              .map(([field, messages]) => `${field}: ${messages.join(", ")}`)
              .join(" · ")
          : "";
        toast.error(
          detailText ||
            error.message ||
            tri(locale, "Erro ao guardar projeto", "Error saving project", "Erreur lors de l'enregistrement du projet"),
        );
      } else {
        toast.error(
          tri(locale, "Erro ao guardar projeto", "Error saving project", "Erreur lors de l'enregistrement du projet"),
        );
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
    const message =
      firstError?.message ||
      tri(locale, `Erro no campo: ${firstKey}`, `Error in field: ${firstKey}`, `Erreur dans le champ : ${firstKey}`);
    toast.error(message);

    // Identificar em qual passo o campo pertence e navegar até lá
    const targetStep = STEP_FIELDS.findIndex((fields) => fields.includes(firstKey));
    if (targetStep !== -1 && targetStep !== step) {
      setStep(targetStep);
      toast.info(
        tri(
          locale,
          `A redirecionar para o Passo ${targetStep + 1} para correcção.`,
          `Redirecting to Step ${targetStep + 1} to fix.`,
          `Redirection vers l'étape ${targetStep + 1} pour correction.`,
        ),
      );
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

  if (!metadata) return <PageLoader message={tri(locale, "A preparar formulário...", "Preparing project wizard...", "Préparation du formulaire...")} />;

  const localizedSteps: FormStep[] = [
    { ...WIZARD_STEPS[0], title: tri(locale, "Representante", "Representative", "Représentant"), description: tri(locale, "Dados do responsável", "Sponsor rep & country", "Responsable & pays") },
    { ...WIZARD_STEPS[1], title: tri(locale, "Dossier", "Dossier", "Dossier"), description: tri(locale, "Certidão e Pró-formas", "Incorporation & Pro-forma", "Statuts & Pro-forma") },
    { ...WIZARD_STEPS[2], title: tri(locale, "Empresa", "Company", "Entreprise"), description: tri(locale, (w.country || "AO").toUpperCase() === "AO" ? "AGT, sede e contactos" : "Registo fiscal e sede", "Tax ID & headquarters", "Fiscalité & siège") },
    { ...WIZARD_STEPS[3], title: tri(locale, "Projecto", "Project", "Projet"), description: tri(locale, "Investimento e sector", "Investment & sector", "Investissement & secteur") },
    { ...WIZARD_STEPS[4], title: tri(locale, "Banco", "Banking", "Banque"), description: tri(locale, "Financiamento e taxas", "Financing & rates", "Financement & taux") },
  ];

  const isLastStep = step === localizedSteps.length - 1;

  return (
    <div className="project-wizard-shell rounded-2xl border border-zinc-200/80 p-6 shadow-sm md:p-8">
      {!project ? (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-zinc-100 pb-4">
          <div className="inline-flex rounded-xl border border-zinc-200 bg-zinc-50 p-1">
            <button
              type="button"
              onClick={() => setCreationMode("quick")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                creationMode === "quick"
                  ? "bg-teal-700 text-white shadow-xs"
                  : "text-zinc-600 hover:text-zinc-900"
              }`}
            >
              <Zap className="h-3.5 w-3.5" />
              {tri(locale, "Criação Rápida (30s)", "Quick Study (30s)", "Création Rapide (30s)")}
            </button>
            <button
              type="button"
              onClick={() => setCreationMode("full")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                creationMode === "full"
                  ? "bg-zinc-900 text-white shadow-xs"
                  : "text-zinc-600 hover:text-zinc-900"
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" />
              {tri(locale, "Dossiê Bancário Completo (5 Passos)", "Full Bankable Dossier (5 Steps)", "Dossier Bancable Complet (5 Étapes)")}
            </button>
          </div>
          <span className="text-[11px] text-zinc-500">
            {creationMode === "quick"
              ? tri(
                  locale,
                  "Comece já a simular; complete BI/NIF antes de submeter a bancos.",
                  "Start modeling immediately; complete Tax/ID before bank filing.",
                  "Commencez à modéliser dès maintenant ; complétez NIF/ID avant dépôt bancaire.",
                )
              : tri(
                  locale,
                  "Inclui validação de representante, registo fiscal e OCR de pró-formas.",
                  "Includes legal rep verification, tax ID lookup & pro-forma OCR.",
                  "Inclut vérification du représentant, identifiant fiscal et OCR pro-forma.",
                )}
          </span>
        </div>
      ) : null}

      {!project && creationMode === "quick" ? (
        <QuickProjectForm
          metadata={metadata}
          isEn={locale.startsWith("en")}
          locale={locale}
          initialCountry={prefill?.country || w.country || "AO"}
          initialCurrency={prefill?.currency || w.currency}
          initialSector={prefill?.sector || w.sector || ""}
          initialName={prefill?.name || w.name || ""}
          initialInvestment={prefill?.investmentAmount || w.investment_amount || "50000000"}
          selectedClientId={selectedClientId}
          onSuccess={onSuccess}
          onSwitchToFullWizard={(draft) => {
            if (draft.name) form.setValue("name", draft.name);
            if (draft.country) form.setValue("country", draft.country);
            if (draft.currency) form.setValue("currency", draft.currency);
            if (draft.sector) form.setValue("sector", draft.sector);
            if (draft.investment_amount) form.setValue("investment_amount", draft.investment_amount);
            if (draft.project_horizon_years) form.setValue("project_horizon_years", draft.project_horizon_years);
            if (draft.company_name) form.setValue("company_name", draft.company_name);
            if (draft.description) form.setValue("description", draft.description);
            if (draft.project_mode) form.setValue("project_mode", draft.project_mode);
            setCreationMode("full");
          }}
        />
      ) : (
        <>
          <FormStepper steps={localizedSteps} currentStep={step} />

          <form onSubmit={handleFormSubmit} onKeyDown={handleFormKeyDown}>
        <div key={step} className="wizard-step-enter min-h-[420px]">
          {step === 0 ? (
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
                      {!prefill?.clientId ? (
                        <button
                          type="button"
                          onClick={() => setShowOfficeClientPicker(false)}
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
                          setSelectedClientId(cid);
                          const match = officeClients.find((c) => c.id === cid);
                          if (match) {
                            applyClientCompany(match);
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
                      onClick={() => setShowOfficeClientPicker(true)}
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
                      setPhoneOperator(null);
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
          ) : null}

          {step === 1 ? (
            <WizardDossierStep
              certidaoFileRef={certidaoFileRef}
              proformaFileRef={proformaFileRef}
              balancoFileRef={balancoFileRef}
              dossierFiles={dossierFiles}
              extractingDoc={extractingDoc}
              proformaHtml={proformaHtml}
              downloadingProformaPdf={downloadingProformaPdf}
              onExtractDocument={(file, cat) => void handleExtractDossierDocument(file, cat)}
              onOpenProformaModal={() => setShowProformaModal(true)}
              onDownloadProformaPdf={() => void handleDownloadProformaPdf()}
            />
          ) : null}

          {step === 2 ? (
            <section className="space-y-6">
              <header className="space-y-1">
                <h2 className="text-xl font-semibold text-zinc-900">
                  {tri(locale, "Dados da empresa", "Company & Legal Profile", "Données de l'entreprise")}
                </h2>
                <p className="text-sm text-zinc-500">
                  {(w.country || "AO").toUpperCase() === "AO"
                    ? tri(
                        locale,
                        "Consulta AGT, localização administrativa (província/município) e contactos oficiais.",
                        "AGT tax lookup, administrative location (province/municipality), and official contacts.",
                        "Consultation AGT, localisation administrative (province/municipalité) et contacts officiels.",
                      )
                    : tri(
                        locale,
                        `Registo fiscal, localização da sede (${w.country || "SADC"}) e contactos oficiais.`,
                        `Tax registration, headquarters location (${w.country || "SADC"}), and corporate contacts.`,
                        `Immatriculation fiscale, siège social (${w.country || "SADC"}) et contacts officiels.`,
                      )}
                </p>
              </header>

              <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-4 space-y-3">
                <div className="grid gap-4 md:grid-cols-[1fr_auto]">
                  <div className="space-y-1">
                    <Input
                      label={
                        (w.country || "AO").toUpperCase() === "AO"
                          ? tri(locale, "NIF da empresa", "Company NIF (Tax ID)", "NIF de l'entreprise")
                          : tri(
                              locale,
                              `Identificador Fiscal / NUIT (${w.country || "SADC"})`,
                              `Company Tax ID / Reg. No. (${w.country || "SADC"})`,
                              `Identifiant Fiscal / RCCM (${w.country || "SADC"})`,
                            )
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
                        ? tri(
                            locale,
                            "A busca é automática ao digitar os 10 dígitos do NIF ou ao mudar de campo.",
                            "Auto-lookup triggers on 10-digit NIF entry or blur.",
                            "La recherche automatique se déclenche à la saisie des 10 chiffres du NIF.",
                          )
                        : tri(
                            locale,
                            "Introduza o identificador fiscal ou matrícula comercial para os relatórios.",
                            "Enter company registration / Tax ID for reporting.",
                            "Entrez l'identifiant fiscal ou le numéro d'immatriculation pour les rapports.",
                          )}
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
                        {tri(locale, "Buscar na AGT", "AGT Lookup", "Rechercher AGT")}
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
                    {tri(locale, "Importar documento (PDF)", "Import document (PDF)", "Importer un document (PDF)")}
                  </Button>
                  <p className="text-xs text-zinc-600">
                    {tri(
                      locale,
                      "Carregue certidão ou alvará para preencher NIF, nome e contactos automaticamente.",
                      "Upload incorporation certificate or license to auto-fill Tax ID, name and contacts.",
                      "Téléversez les statuts ou la licence pour pré-remplir NIF, nom et contacts.",
                    )}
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
                    label={tri(locale, "Nome da empresa *", "Company name *", "Nom de l'entreprise *")}
                    {...form.register("company_name")}
                    error={form.formState.errors.company_name?.message}
                  />
                </div>
                {w.company_activity ? (
                  <div className="md:col-span-2 rounded-lg bg-zinc-50 px-3 py-2 text-sm text-zinc-600">
                    <span className="font-medium text-zinc-700">
                      {tri(locale, "Actividade (AGT): ", "Activity (AGT): ", "Activité (AGT) : ")}
                    </span>
                    {w.company_activity}
                  </div>
                ) : null}
                {(w.country || "AO").toUpperCase() === "AO" ? (
                  <>
                    <SearchableSelect
                      label={tri(locale, "Província *", "Province *", "Province *")}
                      placeholder={tri(locale, "Seleccionar província...", "Select province...", "Sélectionner une province...")}
                      searchPlaceholder={tri(locale, "Pesquisar província...", "Search province...", "Rechercher une province...")}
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
                      label={tri(locale, "Município *", "Municipality *", "Municipalité *")}
                      placeholder={
                        loadingMunicipalities
                          ? tri(locale, "A carregar municípios...", "Loading municipalities...", "Chargement des municipalités...")
                          : province
                            ? tri(locale, "Seleccionar município...", "Select municipality...", "Sélectionner une municipalité...")
                            : tri(locale, "Seleccione primeiro a província", "Select province first", "Sélectionnez d'abord la province")
                      }
                      searchPlaceholder={tri(locale, "Pesquisar município...", "Search municipality...", "Rechercher une municipalité...")}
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
                      label={tri(locale, "Província / Estado *", "Province / State *", "Province / État *")}
                      placeholder="Ex: Gauteng, Lagos, Nairobi, Maputo..."
                      value={w.company_province || ""}
                      onChange={(e) =>
                        form.setValue("company_province", e.target.value, { shouldValidate: true })
                      }
                      error={form.formState.errors.company_province?.message}
                    />
                    <Input
                      label={tri(locale, "Cidade / Município *", "City / Municipality *", "Ville / Commune *")}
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
                    label={tri(locale, "Morada / endereço", "Address", "Adresse")}
                    rows={2}
                    placeholder={tri(locale, "Rua, bairro, número...", "Street, district, number...", "Rue, quartier, numéro...")}
                    {...form.register("company_address")}
                  />
                </div>
                <div className="md:col-span-2 flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    loading={geocoding || measuringTelemetry}
                    onClick={() => void handleGeocode()}
                    disabled={
                      (w.country || "AO").toUpperCase() === "AO"
                        ? !province || !w.company_municipality
                        : !w.company_province && !w.company_municipality && !w.company_address
                    }
                  >
                    <MapPin className="h-4 w-4" />
                    {tri(
                      locale,
                      "Validar localização & Medir infraestruturas",
                      "Validate location & Measure utilities",
                      "Valider la localisation & Mesurer les infrastructures",
                    )}
                  </Button>
                  {w.geocode_verified ? (
                    <Badge className="gap-1 bg-emerald-100 text-emerald-800">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {tri(locale, "Geocodificação confirmada", "Geocoding confirmed", "Géocodage confirmé")}
                    </Badge>
                  ) : null}
                  {w.company_latitude && w.company_longitude ? (
                    <span className="font-mono text-xs text-zinc-500">
                      GPS: {Number(w.company_latitude).toFixed(4)}, {Number(w.company_longitude).toFixed(4)}
                    </span>
                  ) : null}
                </div>
                {geoInfo ? (
                  <p className="md:col-span-2 text-xs text-emerald-700">{geoInfo}</p>
                ) : null}
                <div className="md:col-span-2 space-y-3 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold text-zinc-800">
                        {tri(
                          locale,
                          "Mapa Interactivo Pan-Africano (Clique no mapa para marcar o local exacto do projecto)",
                          "Interactive Pan-African Map (Click on the map to pin the exact project site)",
                          "Carte Interactive Panafricaine (Cliquez pour localiser précisément le site)",
                        )}
                      </p>
                      <p className="text-[11px] text-zinc-500">
                        {tri(
                          locale,
                          "Mede distâncias reais a mercados, portos, rede eléctrica, água, estradas e corredores logísticos em toda a África.",
                          "Measures real distances to markets, ports, power grid, water, roads and logistics corridors across Africa.",
                          "Mesure les distances réelles aux marchés, ports, réseau électrique, eau, routes et corridors en Afrique.",
                        )}
                      </p>
                    </div>
                  </div>
                  <AfricaInteractiveMap
                    heightClassName="h-[260px]"
                    interactiveSelect
                    center={(() => {
                      const lat = Number(w.company_latitude);
                      const lng = Number(w.company_longitude);
                      if (Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0)) {
                        return [lat, lng];
                      }
                      const hub = geoCatalog?.countries[(w.country || "AO").toUpperCase()];
                      return hub?.center ?? [-8.8383, 13.2344];
                    })()}
                    zoom={(() => {
                      const lat = Number(w.company_latitude);
                      const lng = Number(w.company_longitude);
                      if (Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0)) {
                        return 12;
                      }
                      const hub = geoCatalog?.countries[(w.country || "AO").toUpperCase()];
                      return hub?.zoom ?? 6;
                    })()}
                    selectedPoint={(() => {
                      const lat = Number(w.company_latitude);
                      const lng = Number(w.company_longitude);
                      if (!Number.isFinite(lat) || !Number.isFinite(lng) || (lat === 0 && lng === 0)) {
                        return null;
                      }
                      return { lat, lng, label: w.name || w.company_name || tri(locale, "Local do Projecto", "Project Site", "Site du Projet") };
                    })()}
                    corridors={geoCatalog?.corridors ?? []}
                    ports={geoCatalog?.ports ?? []}
                    onSelectPoint={(lat, lng) => void handleMapPick(lat, lng)}
                  />
                  {geoTelemetry ? (
                    <div className="grid gap-2 pt-1 sm:grid-cols-2 lg:grid-cols-3">
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Mercado principal:", "Main market:", "Marché principal :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {geoTelemetry.nearest_market} · {geoTelemetry.distance_to_market_km} km ({geoTelemetry.avg_transport_time_hours} h)
                        </p>
                      </div>
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Corredor logístico:", "Logistics corridor:", "Corridor logistique :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {tri(
                            locale,
                            geoTelemetry.nearest_corridor?.name_pt ?? "—",
                            geoTelemetry.nearest_corridor?.name_en ?? geoTelemetry.nearest_corridor?.name_pt ?? "—",
                            geoTelemetry.nearest_corridor?.name_fr ?? geoTelemetry.nearest_corridor?.name_en ?? geoTelemetry.nearest_corridor?.name_pt ?? "—",
                          )}{" "}
                          · {geoTelemetry.nearest_corridor?.distance_km ?? "—"} km
                        </p>
                        <p className="text-[11px] text-teal-700">
                          {tri(
                            locale,
                            geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                            geoTelemetry.nearest_corridor?.band_label_en ?? geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                            geoTelemetry.nearest_corridor?.band_label_fr ?? geoTelemetry.nearest_corridor?.band_label_en ?? geoTelemetry.nearest_corridor?.band_label_pt ?? "",
                          )}
                        </p>
                      </div>
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Porto marítimo:", "Seaport:", "Port maritime :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {geoTelemetry.nearest_port?.name} · {geoTelemetry.nearest_port?.road_distance_km} km
                        </p>
                      </div>
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Rede Eléctrica:", "Power Grid:", "Réseau Électrique :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {geoTelemetry.distance_to_power_grid_km != null
                            ? `${geoTelemetry.distance_to_power_grid_km} km${geoTelemetry.power_facility_name ? ` (${geoTelemetry.power_facility_name})` : ""}`
                            : tri(
                                locale,
                                "Sem registo OSM próximo (considerar geração solar/off-grid)",
                                "No nearby OSM grid node (consider solar/off-grid)",
                                "Aucun nœud électrique OSM proche (envisager solaire/hors-réseau)",
                              )}
                        </p>
                      </div>
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Recurso Hídrico (Água):", "Water Resource:", "Ressource Hydrique (Eau) :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {geoTelemetry.distance_to_water_km != null
                            ? `${geoTelemetry.distance_to_water_km} km${geoTelemetry.water_source_name ? ` (${geoTelemetry.water_source_name})` : ""}`
                            : tri(locale, "Sem fonte superficial OSM próxima", "No nearby OSM surface water", "Aucune source d'eau OSM proche")}
                        </p>
                      </div>
                      <div className="rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs">
                        <span className="text-zinc-500">{tri(locale, "Estrada / Ferrovia:", "Road / Rail:", "Route / Rail :")}</span>
                        <p className="font-semibold text-zinc-900">
                          {tri(locale, "Estrada", "Road", "Route")}: {geoTelemetry.distance_to_road_km != null ? `${geoTelemetry.distance_to_road_km} km` : "N/D"} · {tri(locale, "Ferrovia", "Rail", "Rail")}:{" "}
                          {geoTelemetry.distance_to_railway_km != null ? `${geoTelemetry.distance_to_railway_km} km` : "N/D"}
                        </p>
                      </div>
                    </div>
                  ) : null}
                </div>
                {(w.country || "AO").toUpperCase() === "AO" ? (
                  <PhoneInput
                    label={tri(locale, "Telefone da empresa", "Company phone", "Téléphone de l'entreprise")}
                    value={w.company_phone || ""}
                    onValueChange={(raw) =>
                      form.setValue("company_phone", raw, { shouldValidate: true })
                    }
                    error={form.formState.errors.company_phone?.message}
                    hint={tri(locale, "Opcional · 9 dígitos começando por 9", "Optional · 9 digits starting with 9", "Optionnel · 9 chiffres commençant par 9")}
                  />
                ) : (
                  <Input
                    label={tri(locale, "Telefone da entidade (Opcional)", "Entity phone (Optional)", "Téléphone de l'entité (Optionnel)")}
                    placeholder="Ex: +27 11 000 0000 / +234 1 000 0000"
                    value={w.company_phone || ""}
                    onChange={(e) =>
                      form.setValue("company_phone", e.target.value, { shouldValidate: true })
                    }
                    error={form.formState.errors.company_phone?.message}
                  />
                )}
                <Input
                  label={tri(locale, "Email da empresa", "Company email", "E-mail de l'entreprise")}
                  type="email"
                  placeholder="contacto@empresa.co.ao"
                  {...form.register("company_email")}
                  error={form.formState.errors.company_email?.message}
                />
                <div className="md:col-span-2">
                  <Input
                    label={tri(locale, "Website", "Website", "Site web")}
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
                <h2 className="text-xl font-semibold text-zinc-900">
                  {tri(locale, "Dados do projecto", "Project Details", "Données du projet")}
                </h2>
                <p className="text-sm text-zinc-500">
                  {tri(
                    locale,
                    "Defina o investimento, sector de actividade e horizonte temporal do estudo.",
                    "Define total capital investment, business sector and study horizon.",
                    "Définissez l'investissement, le secteur d'activité et l'horizon temporel de l'étude.",
                  )}
                </p>
              </header>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="md:col-span-2">
                  <Input
                    label={tri(locale, "Nome do projecto *", "Project name *", "Nom du projet *")}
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
                              {tri(locale, "Filtro SADC", "SADC Filter", "Filtre SADC")} ({agencyInfo?.agency_name ?? activeCountry}):
                            </span>
                            {(
                              [
                                { id: "all", label: tri(locale, "Todos", "All", "Tous") },
                                {
                                  id: "PROMOVIDO_COM_INCENTIVOS",
                                  label: tri(locale, "Promovido c/ Incentivos", "Promoted w/ Incentives", "Encouragé avec Incitations"),
                                },
                                {
                                  id: "NECESSIDADE_ESTRUTURAL",
                                  label: tri(locale, "Défice Estrutural", "Structural Deficit", "Déficit Structurel"),
                                },
                                {
                                  id: "DUAL",
                                  label: tri(locale, "Dupla Prioridade", "Dual Priority", "Double Priorité"),
                                },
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
                          label={tri(locale, "Sector *", "Sector *", "Secteur *")}
                          placeholder={tri(locale, "Seleccionar sector...", "Select sector...", "Sélectionner un secteur...")}
                          searchPlaceholder={tri(locale, "Pesquisar sector...", "Search sector...", "Rechercher un secteur...")}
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
                                {localizeCountry(agencyInfo.country, agencyInfo.country_name_pt, locale)} · {tri(locale, "Agência", "Agency", "Agence")} {agencyInfo.agency_name}
                              </span>
                              <div className="flex flex-wrap gap-1.5">
                                {selectedSectorInfo.tags.includes("PROMOVIDO_COM_INCENTIVOS") ? (
                                  <Badge variant="success">
                                    {tri(locale, "PROMOVIDO_COM_INCENTIVOS", "PROMOTED_WITH_INCENTIVES", "ENCOURAGÉ_AVEC_INCITATIONS")}
                                  </Badge>
                                ) : null}
                                {selectedSectorInfo.tags.includes("NECESSIDADE_ESTRUTURAL") ? (
                                  <Badge variant="warning">
                                    {tri(locale, "NECESSIDADE_ESTRUTURAL", "STRUCTURAL_NEED", "BESOIN_STRUCTUREL")}
                                  </Badge>
                                ) : null}
                              </div>
                            </div>
                            {(selectedSectorInfo.promoted_note_pt || selectedSectorInfo.promoted_note_en) ? (
                              <p className="mt-1 text-zinc-700">
                                <strong>{tri(locale, "Incentivos / Foco IDE:", "Incentives / FDI Focus:", "Incitations / Focus IDE :")}</strong>{" "}
                                {tri(
                                  locale,
                                  selectedSectorInfo.promoted_note_pt ?? "",
                                  selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                                  selectedSectorInfo.promoted_note_fr ?? selectedSectorInfo.promoted_note_en ?? selectedSectorInfo.promoted_note_pt ?? "",
                                )}
                              </p>
                            ) : null}
                            {(selectedSectorInfo.deficit_note_pt || selectedSectorInfo.deficit_note_en) ? (
                              <p className="mt-0.5 text-zinc-700">
                                <strong>{tri(locale, "Procura / Défice Estrutural:", "Demand / Structural Deficit:", "Demande / Déficit Structurel :")}</strong>{" "}
                                {tri(
                                  locale,
                                  selectedSectorInfo.deficit_note_pt ?? "",
                                  selectedSectorInfo.deficit_note_en ?? selectedSectorInfo.deficit_note_pt ?? "",
                                  selectedSectorInfo.deficit_note_fr ?? selectedSectorInfo.deficit_note_en ?? selectedSectorInfo.deficit_note_pt ?? "",
                                )}
                              </p>
                            ) : null}
                          </div>
                        ) : null}
                      </>
                    );
                  })()}
                </div>
                <SearchableSelect
                  label={tri(locale, "País *", "Country *", "Pays *")}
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
                  label={tri(locale, "Moeda *", "Currency *", "Devise *")}
                  value={w.currency || ""}
                  onChange={(value) => form.setValue("currency", value, { shouldValidate: true })}
                  options={toSelectOptions(metadata.currencies)}
                  error={form.formState.errors.currency?.message}
                />
                <MoneyInput
                  label={tri(locale, "Investimento total *", "Total investment *", "Investissement total *")}
                  placeholder="Ex: 1.500.000"
                  value={w.investment_amount || ""}
                  onValueChange={(raw) =>
                    form.setValue("investment_amount", raw, { shouldValidate: true, shouldDirty: true })
                  }
                  error={form.formState.errors.investment_amount?.message}
                />
                <div className="space-y-1.5">
                  <Input
                    label={tri(locale, "Horizonte (anos) *", "Horizon (years) *", "Horizon (années) *")}
                    type="number"
                    {...form.register("project_horizon_years", { valueAsNumber: true })}
                    error={form.formState.errors.project_horizon_years?.message}
                  />
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] text-zinc-500">
                      {tri(locale, "Padrão Angola/SADC:", "Angola/SADC standard:", "Standard Angola/SADC :")}
                    </span>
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
                          {yr} {tri(locale, "anos", "years", "ans")}
                        </button>
                      );
                    })}
                  </div>
                </div>
                <div className="md:col-span-2 grid gap-4 md:grid-cols-2">
                  <SearchableSelect
                    label={tri(
                      locale,
                      "Grau do Estudo VIM® (Precisão UNIDO)",
                      "UNIDO / VIM® Study Precision Gate",
                      "Niveau d'Étude VIM® (Précision ONUDI)",
                    )}
                    value={w.study_tier || "full_feasibility"}
                    onChange={(value) => form.setValue("study_tier", value, { shouldValidate: true })}
                    options={(
                      metadata.vim?.study_tiers ?? [
                        {
                          value: "opportunity",
                          label: tri(locale, "Estudo de Oportunidade (±30%)", "Opportunity Study (±30%)", "Étude d'Opportunité (±30%)"),
                        },
                        {
                          value: "pre_feasibility",
                          label: tri(locale, "Pré-Viabilidade (±20%)", "Pre-Feasibility (±20%)", "Pré-Faisabilité (±20%)"),
                        },
                        {
                          value: "full_feasibility",
                          label: tri(locale, "Viabilidade Completa (±10%)", "Full Feasibility (±10%)", "Faisabilité Complète (±10%)"),
                        },
                        {
                          value: "bankable_appraisal",
                          label: tri(locale, "Appraisal Bancável / DFI (±5%)", "Bankable / DFI Appraisal (±5%)", "Évaluation Bancable / IFD (±5%)"),
                        },
                      ]
                    ).map((st) => ({ value: st.value, label: st.label }))}
                  />
                  <SearchableSelect
                    label={tri(
                      locale,
                      "Modo de Implantação (IPPA Mód. 6)",
                      "Project Mode (IPPA Module 6)",
                      "Mode d'Implantation (IPPA Mod. 6)",
                    )}
                    value={w.project_mode || "greenfield"}
                    onChange={(value) => form.setValue("project_mode", value, { shouldValidate: true })}
                    options={(
                      metadata.vim?.project_modes ?? [
                        {
                          value: "greenfield",
                          label: tri(locale, "Novo Empreendimento (Greenfield)", "New Venture (Greenfield)", "Nouveau Projet (Greenfield)"),
                        },
                        {
                          value: "expansion_modernization",
                          label: tri(locale, "Expansão / Modernização (Brownfield)", "Expansion / Modernization (Brownfield)", "Expansion / Modernisation (Brownfield)"),
                        },
                      ]
                    ).map((m) => ({ value: m.value, label: m.label }))}
                  />
                </div>
                <div className="md:col-span-2">
                  <Textarea
                    label={tri(locale, "Descrição do projecto", "Project description", "Description du projet")}
                    rows={4}
                    placeholder={tri(
                      locale,
                      "Descreva brevemente o objecto do investimento, mercado-alvo e diferenciais...",
                      "Briefly describe the investment scope, target market and competitive edge...",
                      "Décrivez brièvement l'objet de l'investissement, le marché cible et les avantages...",
                    )}
                    {...form.register("description")}
                  />
                </div>
              </div>
            </section>
          ) : null}

          {step === 4 ? (
            <WizardBankStep
              form={form}
              values={w}
              metadata={metadata}
              banks={banks}
              selectedBank={selectedBank ?? undefined}
              selectedBankCode={selectedBankCode}
              watchedSector={watchedSector}
              watchedDiscountRate={watchedDiscountRate}
              province={province ?? ""}
              bankBranches={bankBranches}
              resolvedBankBranchValue={resolvedBankBranchValue}
              loadingRate={loadingRate}
              loadingBranches={loadingBranches}
              rateInfo={rateInfo}
              onBankChange={(value) => void handleBankChange(value)}
              onOpenReviewModal={openReviewModal}
            />
          ) : null}
        </div>

        <div className="mt-8 flex flex-col-reverse gap-3 border-t border-zinc-100 pt-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            {step > 0 ? (
              <Button type="button" variant="outline" onClick={goBack} className="w-full sm:w-auto">
                <ArrowLeft className="h-4 w-4" />
                {tri(locale, "Anterior", "Previous", "Précédent")}
              </Button>
            ) : project ? (
              <Button type="button" variant="outline" onClick={() => router.back()} className="w-full sm:w-auto">
                {tri(locale, "Cancelar", "Cancel", "Annuler")}
              </Button>
            ) : null}
          </div>
          <div className="flex w-full gap-3 sm:w-auto">
            {!isLastStep ? (
              <Button type="button" onClick={() => void goNext()} className="w-full sm:w-auto">
                {tri(locale, "Seguinte", "Next", "Suivant")}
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
                  ? tri(locale, "Guardar alterações", "Save changes", "Enregistrer les modifications")
                  : tri(locale, "Criar projecto", "Create project", "Créer le projet")}
              </Button>
            )}
          </div>
        </div>
      </form>
        </>
      )}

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
