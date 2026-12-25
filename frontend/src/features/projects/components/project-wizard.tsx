"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { useForm, useWatch, type Resolver, type FieldErrors } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowLeft, ArrowRight, Building2, FileText, Landmark, SlidersHorizontal, UserRound, Activity } from "lucide-react";

import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { Button } from "@/components/ui/button";
import { FormStepper, type FormStep } from "@/components/ui/form-stepper";
import { PageLoader } from "@/components/ui/spinner";
import type { SearchableSelectOption } from "@/components/ui/searchable-select";
import { ProjectReviewModal } from "@/features/projects/components/project-review-modal";
import { ProformaGeneratorModal } from "@/features/projects/components/proforma-generator-modal";
import { QuickProjectForm } from "@/features/projects/components/wizard/quick-project-form";
import { WizardBankStep } from "@/features/projects/components/wizard/wizard-bank-step";
import { WizardCompanyStep } from "@/features/projects/components/wizard/wizard-company-step";
import { WizardProjectStep } from "@/features/projects/components/wizard/wizard-project-step";
import { WizardRepresentativeStep } from "@/features/projects/components/wizard/wizard-representative-step";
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
    icon: <SlidersHorizontal className="h-5 w-5" />,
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
              <Activity className="h-3.5 w-3.5" />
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
              <SlidersHorizontal className="h-3.5 w-3.5" />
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
            <WizardRepresentativeStep
              form={form}
              values={w}
              metadata={metadata}
              project={project}
              officeClients={officeClients}
              showOfficeClientPicker={showOfficeClientPicker}
              onSetShowOfficeClientPicker={setShowOfficeClientPicker}
              selectedClientId={selectedClientId}
              onSelectClientId={setSelectedClientId}
              hasClientPrefill={Boolean(prefill?.clientId)}
              onApplyClientCompany={applyClientCompany}
              validatingBi={validatingBi}
              biVerified={biVerified}
              onBiVerifiedChange={setBiVerified}
              onValidateBi={() => void handleValidateBi()}
              phoneOperator={phoneOperator}
              onPhoneOperatorReset={() => setPhoneOperator(null)}
            />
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
            <WizardCompanyStep
              form={form}
              values={w}
              province={province}
              provinceOptions={provinceOptions}
              municipalityOptions={municipalityOptions}
              loadingMunicipalities={loadingMunicipalities}
              lookingUpNif={lookingUpNif}
              lastSearchedNif={lastSearchedNif}
              onLookupNif={(val) => void handleLookupNif(val)}
              extractingDoc={extractingDoc}
              documentFileRef={documentFileRef}
              onExtractDocument={(file) => void handleExtractDocument(file)}
              geocoding={geocoding}
              measuringTelemetry={measuringTelemetry}
              onGeocode={() => void handleGeocode()}
              geoInfo={geoInfo}
              onClearGeoInfo={() => setGeoInfo(null)}
              geoCatalog={geoCatalog}
              geoTelemetry={geoTelemetry}
              onMapPick={(lat, lng) => void handleMapPick(lat, lng)}
            />
          ) : null}

          {step === 3 ? (
            <WizardProjectStep
              form={form}
              values={w}
              metadata={metadata}
              project={project}
              sectorFilter={sectorFilter}
              onSectorFilterChange={setSectorFilter}
              watchedHorizonYears={watchedHorizonYears}
              onBankChange={(bank) => void handleBankChange(bank)}
            />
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
