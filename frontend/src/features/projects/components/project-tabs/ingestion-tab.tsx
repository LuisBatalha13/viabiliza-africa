"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Calculator, Database, ExternalLink, FileSpreadsheet, FileText, Pencil, Plus, QrCode, Search, Sparkles, Trash2, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { Select } from "@/components/ui/select";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { AutoIngestionPreviewModal } from "@/features/projects/components/auto-ingestion-preview-modal";
import { ProjectCallout } from "@/features/projects/components/project-callout";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import {
  ProjectSectionNav,
  type ProjectSection,
} from "@/features/projects/components/project-section-nav";
import type { AppLocale } from "@/i18n";
import { ApiError } from "@/lib/api/http-client";
import { connectApi } from "@/lib/api/connect-api";
import { ingestionApi } from "@/lib/api/ingestion-api";
import { projectsApi } from "@/lib/api/projects-api";
import { subscriptionApi } from "@/lib/api/subscription-api";
import { parseMoneyInput } from "@/lib/utils/format";
import type { CostPriceSummaryItem, ProjectCostingResponse } from "@/lib/types/connect";
import type {
  AuditTrailEntry,
  AutoIngestionPreview,
  Budget,
  CostItem,
  ProformaInvoice,
  ScrapingJob,
  ScrapingResult,
  ScrapingSource,
  TransparencyDocument,
} from "@/lib/types/ingestion";
import type { CompanyNifLookup, Project } from "@/lib/types/project";
import type { MySubscriptionResponse } from "@/lib/types/subscription";

const LEGAL_ASSET_CLASS_OPTIONS = [
  { code: "land", pt: "Terrenos & Solos (0% · Não Deprec.)", en: "Land & Sites (0% · Non-Deprec.)", rate: "0%", life: "—", pgc: "11.1" },
  { code: "buildings_commercial", pt: "Edifícios Comerciais / Escritórios (2% · 50 anos)", en: "Commercial / Office Buildings (2% · 50 yrs)", rate: "2.0%", life: "50", pgc: "11.2.1" },
  { code: "buildings_industrial", pt: "Edifícios Industriais & Armazéns (4% · 25 anos)", en: "Industrial Buildings & Warehouses (4% · 25 yrs)", rate: "4.0%", life: "25", pgc: "11.2.2" },
  { code: "heavy_infrastructure", pt: "Infraestruturas & Obras Civis (5% · 20 anos)", en: "Civil Works & Infrastructure (5% · 20 yrs)", rate: "5.0%", life: "20", pgc: "11.2.5" },
  { code: "machinery_industrial", pt: "Máquinas & Equip. Industriais (12,5% · 8 anos)", en: "Industrial Machinery & Plant (12.5% · 8 yrs)", rate: "12.5%", life: "8", pgc: "11.3.1" },
  { code: "equipment_general", pt: "Equipamentos Operacionais & Frio (20% · 5 anos)", en: "Operating Equipment & Cold-Chain (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "11.3.4" },
  { code: "vehicles_heavy", pt: "Viaturas Pesadas & Tractores (20% · 5 anos)", en: "Heavy Trucks & Tractors (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "11.4.1" },
  { code: "vehicles_light", pt: "Viaturas Ligeiras de Serviço (25% · 4 anos)", en: "Light Commercial Vehicles (25% · 4 yrs)", rate: "25.0%", life: "4", pgc: "11.4.2" },
  { code: "furniture", pt: "Mobiliário & Equip. Administrativo (10% · 10 anos)", en: "Office Furniture & Fixtures (10% · 10 yrs)", rate: "10.0%", life: "10", pgc: "11.5.1" },
  { code: "it_software", pt: "Informática, POS & Software (33,3% · 3 anos)", en: "IT Hardware, POS & Software (33.3% · 3 yrs)", rate: "33.33%", life: "3", pgc: "11.5.3 / 12.2" },
  { code: "intangibles", pt: "Despesas Instalação & Intangíveis (20% · 5 anos)", en: "Pre-Operating & Intangibles (20% · 5 yrs)", rate: "20.0%", life: "5", pgc: "12.1" },
] as const;

const COST_CENTER_OPTIONS = [
  { code: "CC-01", pt: "CC-01 · Produção & Operações Directas", en: "CC-01 · Production & Direct Operations" },
  { code: "CC-02", pt: "CC-02 · Logística, Frota & Abastecimento", en: "CC-02 · Logistics, Fleet & Supply Chain" },
  { code: "CC-03", pt: "CC-03 · Comercial, Vendas & Marketing", en: "CC-03 · Commercial, Sales & Marketing" },
  { code: "CC-04", pt: "CC-04 · Administração, Finanças & Estrutura Geral", en: "CC-04 · Administration, Finance & General Overhead" },
  { code: "CC-05", pt: "CC-05 · Manutenção, Engenharia, Qualidade & HSE", en: "CC-05 · Maintenance, Engineering, QA & HSE" },
  { code: "CC-06", pt: "CC-06 · Infraestrutura, Obras Civis & Expansão", en: "CC-06 · Infrastructure, Civil Works & Expansion" },
  { code: "CC-07", pt: "CC-07 · Tecnologia, Cloud, Segurança & Telecom", en: "CC-07 · Technology, Cloud, Cybersecurity & Telecom" },
  { code: "CC-08", pt: "CC-08 · Regulatório, Licenciamento, Auditoria & Compliance", en: "CC-08 · Regulatory, Licensing, Audit & Compliance" },
] as const;

function formatMoney(
  amount: string | number | undefined,
  currency = "AOA",
  intlLocale = "pt-AO",
) {
  const value = typeof amount === "number" ? amount : parseFloat(String(amount ?? "0"));
  try {
    return new Intl.NumberFormat(intlLocale, {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(Number.isFinite(value) ? value : 0);
  } catch {
    return `${amount ?? "0"} ${currency}`;
  }
}

async function copyVerifyLink(url: string, locale: AppLocale) {
  try {
    await navigator.clipboard.writeText(url);
    toast.success(
      locale === "en"
        ? "Link copied — paste in Chrome on your phone"
        : "Link copiado — cole no Chrome do telemóvel",
    );
  } catch {
    toast.error(
      locale === "en"
        ? "Could not copy. Select the link manually."
        : "Não foi possível copiar. Seleccione o link manualmente.",
    );
  }
}

function downloadQrPng(base64: string, filename: string, locale: AppLocale) {
  const a = document.createElement("a");
  a.href = `data:image/png;base64,${base64}`;
  a.download = filename;
  a.click();
  toast.success(
    locale === "en"
      ? "QR image saved — open on your phone and use Google Lens"
      : "Imagem QR guardada — abra no telemóvel e use o Google Lens",
  );
}

function QrScanTips({ url }: { url: string | null }) {
  const { locale } = useI18n();
  if (!url) return null;
  const isLan = /192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\./.test(url);
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-950">
      <p className="font-semibold">
        {locale === "en" ? "Android tips" : "Dicas para Android"}
      </p>
      <ul className="mt-2 list-disc space-y-1 pl-4">
        <li>
          {locale === "en" ? (
            <>Phone and PC on the <strong>same Wi‑Fi</strong> (no VPN).</>
          ) : (
            <>Telemóvel e PC na <strong>mesma Wi‑Fi</strong> (sem VPN).</>
          )}
        </li>
        <li>
          {locale === "en" ? (
            <>If the camera does not detect: use <strong>Copy link</strong> and open in Chrome.</>
          ) : (
            <>Se a câmara não detectar: use <strong>Copiar link</strong> e abra no Chrome.</>
          )}
        </li>
        <li>
          {locale === "en" ? (
            <>Or download the PNG and open with <strong>Google Lens</strong>.</>
          ) : (
            <>Ou descarregue o PNG e abra com <strong>Google Lens</strong>.</>
          )}
        </li>
        <li>
          {locale === "en"
            ? "Screen brightness at maximum; large QR (not too close)."
            : "Brilho do ecrã ao máximo; QR grande (não demasiado perto)."}
        </li>
        {isLan ? (
          <li>
            {locale === "en" ? "Link uses local IP — confirm on phone: " : "O link usa IP local — confirme no telemóvel: "}
            <span className="font-mono">{url.split("/verify")[0]}</span>
          </li>
        ) : null}
      </ul>
    </div>
  );
}

export function IngestionTab({
  project,
  onCostsChanged,
  onProjectUpdated,
}: {
  project: Project;
  onCostsChanged?: () => void;
  onProjectUpdated?: () => void;
}) {
  const { user } = useAuth();
  const { t, locale, intlLocale } = useI18n();
  const fileRef = useRef<HTMLInputElement>(null);

  function budgetStatusLabel(status: string): string {
    if (status === "draft") return t("ingestion.draft");
    if (status === "approved") return t("ingestion.approved");
    if (status === "superseded") return t("ingestion.superseded");
    return status;
  }

  const fmtMoney = (amount: string | number | undefined, currency?: string) =>
    formatMoney(amount, currency || project.currency, intlLocale);
  const [items, setItems] = useState<CostItem[]>([]);
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [proformas, setProformas] = useState<ProformaInvoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [generatingBudget, setGeneratingBudget] = useState(false);
  const [approvingBudgetId, setApprovingBudgetId] = useState<string | null>(null);
  const [scraping, setScraping] = useState(false);
  const [addModal, setAddModal] = useState(false);
  const [lookingUpNif, setLookingUpNif] = useState(false);
  const [supplierInfo, setSupplierInfo] = useState<CompanyNifLookup | null>(null);
  const [newItem, setNewItem] = useState({
    item_type: "capex",
    category: "",
    description: "",
    quantity: "1",
    unit: "un",
    unit_price: "",
    supplier_nif: "",
    asset_class: "",
    cost_center: "",
    cost_group: "",
  });
  const [costDbItems, setCostDbItems] = useState<CostPriceSummaryItem[]>([]);
  const [costDbLoading, setCostDbLoading] = useState(false);
  const [costDbSearch, setCostDbSearch] = useState("");
  const [costDbSupplierName, setCostDbSupplierName] = useState("");
  const [costingModal, setCostingModal] = useState(false);
  const [costingType, setCostingType] = useState("agro_farm");
  const [costingArea, setCostingArea] = useState("1500");
  const [costingEmployees, setCostingEmployees] = useState("25");
  const [costingLoading, setCostingLoading] = useState(false);
  const [costingImporting, setCostingImporting] = useState(false);
  const [costingPreview, setCostingPreview] = useState<ProjectCostingResponse | null>(null);
  const [legalTableModal, setLegalTableModal] = useState(false);

  const [scrapingSources, setScrapingSources] = useState<ScrapingSource[]>([]);
  const [scrapeQuery, setScrapeQuery] = useState("");
  const [selectedSource, setSelectedSource] = useState("");
  const [scrapingJobs, setScrapingJobs] = useState<ScrapingJob[]>([]);
  const [jobModal, setJobModal] = useState<{
    job: ScrapingJob;
    results: ScrapingResult[];
  } | null>(null);
  const [selectingId, setSelectingId] = useState<string | null>(null);
  const [auditModal, setAuditModal] = useState(false);
  const [auditEntries, setAuditEntries] = useState<AuditTrailEntry[]>([]);
  const [autoRunning, setAutoRunning] = useState(false);
  const [autoPreview, setAutoPreview] = useState<AutoIngestionPreview | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [transparency, setTransparency] = useState<TransparencyDocument | null>(null);
  const [autoSelections, setAutoSelections] = useState<
    Record<string, { quantity: string; include: boolean }>
  >({});
  const [editItem, setEditItem] = useState<CostItem | null>(null);
  const [editForm, setEditForm] = useState({
    category: "",
    description: "",
    quantity: "",
    unit_price: "",
    asset_class: "",
    cost_center: "",
    cost_group: "",
  });
  const [savingEdit, setSavingEdit] = useState(false);
  const [qrBudget, setQrBudget] = useState<Budget | null>(null);
  const [qrProforma, setQrProforma] = useState<ProformaInvoice | null>(null);
  const [generatingProformaId, setGeneratingProformaId] = useState<string | null>(null);
  const [generatingInsights, setGeneratingInsights] = useState(false);
  const [mySubscription, setMySubscription] = useState<MySubscriptionResponse | null>(null);
  const [section, setSection] = useState("items");
  const [opexGroupTemplates, setOpexGroupTemplates] = useState<
    Array<{ key: string; label: string; cost_center: string; sub_items: Array<{ label: string }> }>
  >([]);

  const canEdit = user?.role === "admin" || (user?.role === "financial" && project.is_owner);
  const autoIngestionAllowed =
    user?.role === "admin" || mySubscription?.capabilities?.auto_ingestion_enabled === true;
  const scrapingAllowed =
    user?.role === "admin" || mySubscription?.capabilities?.scraping_enabled === true;

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [costRes, budgetRes, proformaRes] = await Promise.all([
        ingestionApi.listCostItems(project.id),
        ingestionApi.listBudgets(project.id),
        ingestionApi.listProformas(project.id).catch(() => ({ items: [], total: 0 })),
      ]);
      setItems(Array.isArray(costRes.items) ? costRes.items : []);
      setBudgets(Array.isArray(budgetRes.items) ? budgetRes.items : []);
      setProformas(Array.isArray(proformaRes.items) ? proformaRes.items : []);
      try {
        const res = await ingestionApi.listScrapingSources();
        setScrapingSources(Array.isArray(res.items) ? res.items : []);
      } catch {
        setScrapingSources([]);
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.loadError"));
    } finally {
      setLoading(false);
    }
  }, [project.id, t]);

  function notifyBalance() {
    onCostsChanged?.();
  }

  async function reloadAfterMutation() {
    await load();
    notifyBalance();
  }

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!project.sector) return;
    let cancelled = false;
    void projectsApi
      .getSectorTemplate(project.sector, {
        currency: project.currency,
        lang: locale === "en" ? "en" : "pt",
        country: project.country,
      })
      .then((tpl) => {
        if (!cancelled && tpl?.operational_taxonomy?.opex_group_templates) {
          setOpexGroupTemplates(tpl.operational_taxonomy.opex_group_templates);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [project.sector, project.currency, project.country, locale]);

  useEffect(() => {
    if (user?.role === "admin") return;
    void subscriptionApi
      .getMySubscription()
      .then(setMySubscription)
      .catch(() => setMySubscription(null));
  }, [user?.role]);

  async function handleUpload(file: File) {
    setUploading(true);
    try {
      const result = await ingestionApi.importExcel(project.id, file);
      toast.success(
        locale === "en"
          ? `${result.imported} item(s) imported`
          : `${result.imported} item(ns) importado(s)`,
      );
      void reloadAfterMutation();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.importError"));
    } finally {
      setUploading(false);
    }
  }

  async function handleLookupSupplierNif() {
    const nif = newItem.supplier_nif.trim();
    if (!nif) {
      toast.error(t("ingestion.nifRequired"));
      return;
    }
    setLookingUpNif(true);
    try {
      const result = await projectsApi.lookupNif(nif);
      setSupplierInfo(result);
      setNewItem((p) => ({ ...p, supplier_nif: result.nif }));
      toast.success(
        locale === "en"
          ? `Supplier found: ${result.company_name}`
          : `Fornecedor encontrado: ${result.company_name}`,
      );
    } catch (error) {
      setSupplierInfo(null);
      toast.error(
        error instanceof ApiError ? error.message : t("ingestion.nifLookupFail"),
      );
    } finally {
      setLookingUpNif(false);
    }
  }

  function resetAddForm() {
    setNewItem({
      item_type: "capex",
      category: "",
      description: "",
      quantity: "1",
      unit: "un",
      unit_price: "",
      supplier_nif: "",
      asset_class: "",
      cost_center: "",
      cost_group: "",
    });
    setSupplierInfo(null);
    setCostDbSearch("");
    setCostDbSupplierName("");
  }

  async function loadCostDbPrices() {
    if (costDbItems.length > 0 || costDbLoading) return;
    setCostDbLoading(true);
    try {
      const res = await connectApi.getPrices({
        country: project.country || "AO",
        currency: project.currency,
      });
      setCostDbItems(res.items ?? []);
    } catch {
      toast.error(locale === "en" ? "Unable to load Cost Connect catalog" : "Erro ao carregar catálogo Cost Connect");
    } finally {
      setCostDbLoading(false);
    }
  }

  function applyCostDbSelection(picked: CostPriceSummaryItem) {
    const catMap: Record<string, string> = {
      construction: locale === "en" ? "Civil Works & Construction" : "Construção & Obras",
      equipment: locale === "en" ? "Industrial Equipment" : "Equipamentos",
      energy: locale === "en" ? "Energy & Solar" : "Energia & Solar",
      agriculture: locale === "en" ? "Agro Inputs & Feed" : "Insumos Agrícolas",
      labor: locale === "en" ? "Payroll & Labor" : "Pessoal & Salários",
      logistics: locale === "en" ? "Fuel & Logistics" : "Logística & Combustível",
      technology: locale === "en" ? "IT & Software" : "Tecnologia & TI",
    };
    const ccMap: Record<string, string> = {
      construction: "CC-06",
      equipment: "CC-01",
      energy: "CC-05",
      agriculture: "CC-01",
      labor: "CC-04",
      logistics: "CC-02",
      technology: "CC-04",
    };
    const isOpexCat = picked.category === "labor" || picked.category === "logistics" || picked.category === "agriculture";
    setNewItem((prev) => ({
      ...prev,
      item_type: costDbSearch.trim() ? (isOpexCat ? "opex" : "capex") : prev.item_type,
      category: catMap[picked.category ?? ""] || prev.category || "ACIP",
      description: picked.product,
      unit: picked.unit || "un",
      unit_price: String(picked.averagePrice),
      cost_center: ccMap[picked.category ?? ""] || prev.cost_center,
    }));
    setCostDbSupplierName(picked.suppliers?.[0] || "Africa Cost DB (ACIP)");
  }

  async function handlePreviewConnectCosting() {
    setCostingLoading(true);
    try {
      const res = await connectApi.estimateCosting({
        projectType: costingType,
        country: project.country || "AO",
        province: project.company_province || (project.country === "ZA" ? "Johannesburg" : "Luanda"),
        area: parseFloat(costingArea) || 1500,
        employees: parseInt(costingEmployees, 10) || 25,
        currency: project.currency,
      });
      setCostingPreview(res);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro ao estimar CAPEX/OPEX via Cost Connect");
    } finally {
      setCostingLoading(false);
    }
  }

  async function handleImportConnectCosting() {
    if (!costingPreview) return;
    const rowsToImport = [
      ...(costingPreview.capexItems ?? []),
      ...(costingPreview.opexItems ?? []),
    ];
    if (rowsToImport.length === 0) return;
    setCostingImporting(true);
    try {
      for (const row of rowsToImport) {
        await ingestionApi.createCostItem(project.id, {
          item_type: row.item_type,
          category: row.category,
          description: row.description,
          quantity: String(row.quantity || 1),
          unit: row.unit || "un",
          unit_price: String(row.unit_price),
          supplier_name: "Africa Cost DB (ACIP)",
          asset_class: row.item_type === "capex" ? row.asset_class || null : null,
          cost_center: row.cost_center || null,
        });
      }
      toast.success(
        locale === "en"
          ? `${rowsToImport.length} CAPEX & OPEX items imported from Cost Connect`
          : `${rowsToImport.length} itens CAPEX & OPEX importados do Cost Connect`,
      );
      setCostingModal(false);
      void reloadAfterMutation();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro ao importar itens Cost Connect");
    } finally {
      setCostingImporting(false);
    }
  }

  async function handleAddItem() {
    const unitPrice = parseMoneyInput(newItem.unit_price);
    const quantity = parseMoneyInput(newItem.quantity) || "1";
    const nif = newItem.supplier_nif.trim();
    const isAngola = (project.country || "AO").toUpperCase() === "AO";
    if (!newItem.category.trim() || !newItem.description.trim() || !unitPrice) {
      toast.error(t("ingestion.fillRequired"));
      return;
    }
    if (isAngola && !nif && !costDbSupplierName) {
      toast.error(t("ingestion.nifConsultRequired"));
      return;
    }
    if (isAngola && !supplierInfo && !costDbSupplierName) {
      toast.error(t("ingestion.nifBeforeAdd"));
      return;
    }
    try {
      await ingestionApi.createCostItem(project.id, {
        item_type: newItem.item_type,
        category: newItem.category,
        description: newItem.description,
        quantity,
        unit: newItem.unit || "un",
        unit_price: unitPrice,
        supplier_nif: nif || undefined,
        supplier_name: supplierInfo?.company_name || costDbSupplierName || undefined,
        asset_class: newItem.item_type === "capex" ? newItem.asset_class || null : null,
        cost_center: newItem.cost_center || null,
        cost_group: newItem.item_type === "opex" ? newItem.cost_group || newItem.category || null : null,
      });
      toast.success(t("ingestion.itemAdded"));
      setAddModal(false);
      resetAddForm();
      void reloadAfterMutation();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.addError"));
    }
  }

  async function handleDelete(itemId: string) {
    try {
      await ingestionApi.deleteCostItem(project.id, itemId);
      toast.success(t("ingestion.itemRemoved"));
      setItems((prev) => prev.filter((i) => i.id !== itemId));
      notifyBalance();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.removeError"));
    }
  }

  function openEditItem(item: CostItem) {
    const meta = (item.metadata ?? {}) as Record<string, unknown>;
    setEditItem(item);
    setEditForm({
      category: item.category,
      description: item.description,
      quantity: item.quantity,
      unit_price: item.unit_price,
      asset_class: typeof meta.asset_class === "string" ? meta.asset_class : "",
      cost_center: typeof meta.cost_center === "string" ? meta.cost_center : "",
      cost_group: typeof meta.cost_group === "string" ? meta.cost_group : "",
    });
  }

  async function handleSaveEdit() {
    if (!editItem) return;
    const unitPrice = parseMoneyInput(editForm.unit_price);
    const quantity = parseMoneyInput(editForm.quantity);
    if (!editForm.category.trim() || !editForm.description.trim() || !unitPrice || !quantity) {
      toast.error(t("ingestion.fillEdit"));
      return;
    }
    setSavingEdit(true);
    try {
      await ingestionApi.updateCostItem(project.id, editItem.id, {
        category: editForm.category,
        description: editForm.description,
        quantity,
        unit_price: unitPrice,
        asset_class: editItem.item_type === "capex" ? editForm.asset_class : undefined,
        cost_center: editForm.cost_center,
        cost_group: editItem.item_type === "opex" ? editForm.cost_group || editForm.category : undefined,
      });
      toast.success(t("ingestion.itemUpdated"));
      setEditItem(null);
      void reloadAfterMutation();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.updateError"));
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleGenerateInsights() {
    setGeneratingInsights(true);
    try {
      await projectsApi.generateStrategicInsights(project.id);
      toast.success(t("ingestion.insightsGenerated"));
      onProjectUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.insightsError"));
    } finally {
      setGeneratingInsights(false);
    }
  }

  async function handleGenerateBudget() {
    if (items.length === 0) {
      toast.error(t("ingestion.needItemsBudget"));
      return;
    }
    setGeneratingBudget(true);
    try {
      await ingestionApi.generateBudget(project.id);
      toast.success(t("ingestion.budgetGenerated"));
      setSection("documents");
      await load();
      onProjectUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.budgetError"));
    } finally {
      setGeneratingBudget(false);
    }
  }

  async function handleApprove(budgetId: string) {
    setApprovingBudgetId(budgetId);
    try {
      await ingestionApi.approveBudget(project.id, budgetId);
      toast.success(t("ingestion.budgetApproved"));
      setSection("documents");
      await load();
      onProjectUpdated?.();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.approveError"));
    } finally {
      setApprovingBudgetId(null);
    }
  }

  async function handleGenerateProforma(budgetId: string) {
    setGeneratingProformaId(budgetId);
    try {
      const result = await ingestionApi.generateProforma(project.id, budgetId, {
        client_name: project.company_name ?? undefined,
        client_tax_id: project.company_tax_id ?? undefined,
      });
      toast.success(
        locale === "en"
          ? `Proforma invoice ${result.invoice_number} generated`
          : `Fatura proforma ${result.invoice_number} gerada`,
      );
      void load();
      setQrProforma(result);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.proformaError"));
    } finally {
      setGeneratingProformaId(null);
    }
  }

  async function handleStartScraping() {
    if (!scrapeQuery.trim()) {
      toast.error(t("ingestion.searchRequired"));
      return;
    }
    setScraping(true);
    try {
      const sources = selectedSource ? [selectedSource] : undefined;
      const res = await ingestionApi.startScraping(project.id, scrapeQuery.trim(), sources);
      const job = res.job;
      const results = Array.isArray(res.results) ? res.results : [];
      toast.success(
        results.length > 0
          ? locale === "en"
            ? `Scraping complete: ${results.length} result(s)`
            : `Scraping concluído: ${results.length} resultado(s)`
          : t("ingestion.scrapingEmpty"),
      );
      setScrapingJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
      setJobModal({ job, results });
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.scrapingError"));
    } finally {
      setScraping(false);
    }
  }

  async function openJob(jobId: string) {
    try {
      const res = await ingestionApi.getScrapingJob(project.id, jobId);
      setJobModal({
        job: res.job,
        results: Array.isArray(res.results) ? res.results : [],
      });
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.jobError"));
    }
  }

  async function handleSelectResult(result: ScrapingResult) {
    setSelectingId(result.id);
    try {
      await ingestionApi.selectScrapingResult(project.id, result.id, {
        item_type: "capex",
        category: locale === "en" ? "Supplier (scraping)" : "Fornecedor (scraping)",
        quantity: "1",
      });
      toast.success(t("ingestion.supplierSelected"));
      setJobModal((prev) =>
        prev
          ? {
              ...prev,
              results: prev.results.map((r) =>
                r.id === result.id ? { ...r, is_selected: true } : r,
              ),
            }
          : prev,
      );
      void reloadAfterMutation();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.selectSupplierError"));
    } finally {
      setSelectingId(null);
    }
  }

  async function handleOpenAudit() {
    try {
      const res = await ingestionApi.getAuditTrail(project.id);
      setAuditEntries(Array.isArray(res.items) ? res.items : []);
      setAuditModal(true);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : locale === "en"
            ? "Failed to fetch audit trail"
            : "Erro ao obter audit trail",
      );
    }
  }

  async function handlePreviewAuto() {
    try {
      const preview = await ingestionApi.previewAutoIngestion(project.id);
      setAutoPreview(preview);
      const initial: Record<string, { quantity: string; include: boolean }> = {};
      for (const item of preview.items) {
        initial[item.key] = { quantity: item.quantity || "1", include: true };
      }
      setAutoSelections(initial);
      setPreviewOpen(true);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : locale === "en"
            ? "Failed to preview catalogue"
            : "Erro ao pré-visualizar catálogo",
      );
    }
  }

  async function handleRunAuto(replaceExisting: boolean) {
    if (!autoPreview) return;
    const payloadItems = autoPreview.items.map((item) => {
      const sel = autoSelections[item.key];
      return {
        key: item.key,
        quantity: sel?.quantity || item.quantity || "1",
        include: sel?.include !== false,
      };
    });
    if (!payloadItems.some((i) => i.include)) {
      toast.error(
        locale === "en"
          ? "Select at least one item with quantity"
          : "Seleccione pelo menos um item com quantidade",
      );
      return;
    }
    setAutoRunning(true);
    try {
      const result = await ingestionApi.runAutoIngestion(project.id, {
        replace_existing: replaceExisting,
        generate_proforma: true,
        items: payloadItems,
      });
      setTransparency(result.transparency_document);
      setPreviewOpen(false);
      toast.success(
        locale === "en"
          ? `Auto ingestion: ${result.items_count} items, budget and proforma generated`
          : `Ingestão automática: ${result.items_count} itens, orçamento e proforma gerados`,
      );
      void reloadAfterMutation();
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : locale === "en"
            ? "Auto ingestion failed"
            : "Erro na ingestão automática";
      if (message.toLowerCase().includes("já tem itens") || message.toLowerCase().includes("already has items")) {
        const ok = window.confirm(
          locale === "en"
            ? "This project already has items. Replace them with auto-ingestion items?"
            : "O projecto já tem itens. Substituir pelos itens da ingestão automática?",
        );
        if (ok) {
          setAutoRunning(false);
          await handleRunAuto(true);
          return;
        }
      }
      toast.error(message);
    } finally {
      setAutoRunning(false);
    }
  }

  if (loading) return <PageLoader />;

  const ingestionSections: ProjectSection[] = [
    { id: "items", label: t("ingestion.costItems"), count: items.length || undefined },
    {
      id: "sources",
      label: locale === "en" ? "Sources" : "Fontes",
      count: scrapingJobs.length || undefined,
    },
    {
      id: "documents",
      label: locale === "en" ? "Documents" : "Documentos",
      count: budgets.length + proformas.length || undefined,
    },
    { id: "insights", label: t("ingestion.insights") },
  ];

  const toolbar = canEdit ? (
    <Card variant="panel" className="!p-3">
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          onClick={() => {
            setAddModal(true);
            void loadCostDbPrices();
          }}
        >
          <Plus className="h-4 w-4" /> {locale === "en" ? "Add item" : "Adicionar item"}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={() => {
            setCostingModal(true);
            if (!costingPreview) void handlePreviewConnectCosting();
          }}
        >
          <Calculator className="h-4 w-4 text-teal-700" />{" "}
          {locale === "en" ? "Cost Connect (CAPEX + OPEX)" : "Cost Connect (CAPEX + OPEX)"}
        </Button>
        <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()} loading={uploading}>
          <Upload className="h-4 w-4" /> {locale === "en" ? "Import Excel" : "Importar Excel"}
        </Button>
        <input
          ref={fileRef}
          type="file"
          accept=".xlsx,.xls"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void handleUpload(file);
            e.target.value = "";
          }}
        />
        <Button
          variant="secondary"
          size="sm"
          loading={generatingBudget}
          onClick={() => void handleGenerateBudget()}
        >
          <FileSpreadsheet className="h-4 w-4" /> {locale === "en" ? "Generate budget" : "Gerar orçamento"}
        </Button>
        <Button
          size="sm"
          onClick={() => {
            setSection("sources");
            void handlePreviewAuto();
          }}
          loading={autoRunning}
          disabled={!autoIngestionAllowed}
        >
          <Sparkles className="h-4 w-4" /> {locale === "en" ? "Auto ingestion" : "Ingestão automática"}
        </Button>
        {canEdit ? (
          <Button variant="ghost" size="sm" onClick={() => void handleOpenAudit()}>
            {locale === "en" ? "Audit trail" : "Audit trail"}
          </Button>
        ) : null}
        <Button variant="outline" size="sm" onClick={() => setLegalTableModal(true)}>
          <FileText className="h-4 w-4 text-teal-700" />
          {(project.country || "AO").toUpperCase() === "AO"
            ? (locale === "en" ? "Legal Depreciation Table (DP 207/15)" : "Tabela Legal (DP 207/15)")
            : (locale === "en" ? `Statutory Depreciation Table (${project.country || "SADC"})` : `Tabela Legal Amortizações (${project.country || "SADC"})`)}
        </Button>
      </div>
    </Card>
  ) : (
    <ProjectCallout variant="info">
      {locale === "en"
        ? "You have view-only access. Data ingestion is done by the project owner."
        : "Tem acesso de visualização. A ingestão de dados é feita pelo proprietário."}
    </ProjectCallout>
  );

  const pendingBudget = budgets.find((b) => b.status === "draft") ?? budgets.find((b) => b.status !== "approved") ?? null;

  return (
    <div className="space-y-3">
      {toolbar}

      {canEdit && pendingBudget ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm">
          <div className="min-w-0">
            <p className="font-semibold text-amber-950">
              {locale === "en"
                ? `Traceable budget pending approval: ${pendingBudget.budget_number || pendingBudget.title}`
                : `Orçamento rastreável pendente de aprovação: ${pendingBudget.budget_number || pendingBudget.title}`}
            </p>
            <p className="text-xs text-amber-800">
              {formatMoney(pendingBudget.total_amount, pendingBudget.currency || project.currency, intlLocale)} ·{" "}
              {locale === "en"
                ? "Approve to unlock institutional reports and proforma invoice."
                : "Aprove para desbloquear relatórios institucionais e fatura pró-forma."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              loading={approvingBudgetId === pendingBudget.id}
              onClick={() => void handleApprove(pendingBudget.id)}
            >
              {locale === "en" ? "Approve budget" : "Aprovar orçamento"}
            </Button>
            {section !== "documents" ? (
              <Button size="sm" variant="outline" onClick={() => setSection("documents")}>
                {locale === "en" ? "View in Documents" : "Ver em Documentos"}
              </Button>
            ) : null}
          </div>
        </div>
      ) : null}

      {canEdit && !autoIngestionAllowed ? (
        <ProjectCallout variant="warning" title={locale === "en" ? "Plan limitation" : "Limitação do plano"}>
          {locale === "en" ? (
            <>
              Automatic ingestion is not included in your plan. Starter includes 50 scraping items/month.{" "}
              <a href="/planos" className="font-semibold text-teal-800 underline">
                Upgrade at /planos
              </a>
            </>
          ) : (
            <>
              Ingestão automática não incluída no plano Starter (50 itens scraping/mês).{" "}
              <a href="/planos" className="font-semibold text-teal-800 underline">
                Actualize em /planos
              </a>
            </>
          )}
        </ProjectCallout>
      ) : null}

      <ProjectSectionNav sections={ingestionSections} active={section} onChange={setSection} dense />

      {section === "items" ? (
        <Card variant="panel">
          <CardHeader
            compact
            title={t("ingestion.costItems")}
            description={t("ingestion.costItemsDesc", { count: items.length })}
          />
          {items.length === 0 ? (
            <EmptyState
              compact
              title={t("ingestion.noCostItems")}
              description={t("ingestion.noCostItemsDesc")}
              action={
                canEdit ? (
                  <Button size="sm" onClick={() => setAddModal(true)}>
                    <Plus className="h-4 w-4" /> {locale === "en" ? "Add item" : "Adicionar item"}
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <ProjectScrollPanel maxHeight="max-h-[min(56vh,540px)]">
              <table className="min-w-[760px] w-full text-sm">
                <thead className="sticky top-0 bg-zinc-50 text-left text-xs uppercase text-zinc-500">
                  <tr>
                    <th className="p-2">{locale === "en" ? "Type" : "Tipo"}</th>
                    <th className="p-2">{t("ingestion.category")}</th>
                    <th className="p-2">{t("ingestion.description")}</th>
                    <th className="p-2">{t("ingestion.quantity")}</th>
                    <th className="p-2">{t("ingestion.unitPrice")}</th>
                    <th className="p-2">{locale === "en" ? "Total" : "Total"}</th>
                    <th className="p-2">{locale === "en" ? "Supplier" : "Fornecedor"}</th>
                    {canEdit ? <th className="p-2" /> : null}
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id} className="border-t border-zinc-100 hover:bg-zinc-50/60">
                      <td className="p-2">
                        <Badge variant={item.item_type === "capex" ? "info" : "default"}>
                          {item.item_type.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="p-2">
                        <p className="font-medium text-zinc-900">{item.category}</p>
                        {typeof (item.metadata as Record<string, unknown> | undefined)?.cost_center === "string" ||
                        typeof (item.metadata as Record<string, unknown> | undefined)?.asset_class === "string" ? (
                          <div className="mt-1 flex flex-wrap gap-1">
                            {typeof (item.metadata as Record<string, unknown> | undefined)?.cost_center === "string" ? (() => {
                              const ccCode = String((item.metadata as Record<string, unknown>).cost_center);
                              const ccObj = COST_CENTER_OPTIONS.find((c) => c.code === ccCode);
                              const ccLbl = ccObj ? (locale === "en" ? ccObj.en : ccObj.pt) : ccCode;
                              return (
                                <span className="inline-block rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-700">
                                  {ccLbl}
                                </span>
                              );
                            })() : null}
                            {typeof (item.metadata as Record<string, unknown> | undefined)?.asset_class === "string" ? (() => {
                              const acCode = String((item.metadata as Record<string, unknown>).asset_class);
                              const acObj = LEGAL_ASSET_CLASS_OPTIONS.find((a) => a.code === acCode);
                              const acLbl = acObj ? (locale === "en" ? acObj.en : acObj.pt) : acCode;
                              return (
                                <span className="inline-block rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-medium text-teal-800">
                                  {acLbl}
                                </span>
                              );
                            })() : null}
                          </div>
                        ) : null}
                      </td>
                      <td className="max-w-xs truncate p-2">{item.description}</td>
                      <td className="p-2 tabular-nums">{item.quantity}</td>
                      <td className="p-2 tabular-nums">
                        {formatMoney(item.unit_price, item.currency || project.currency, intlLocale)}
                      </td>
                      <td className="p-2 font-semibold tabular-nums">
                        {formatMoney(item.total_amount, item.currency || project.currency, intlLocale)}
                      </td>
                      <td className="max-w-[10rem] p-2">
                        {item.supplier_name ? (
                          <div className="leading-tight">
                            <p className="truncate font-medium">{item.supplier_name}</p>
                            {item.supplier_nif ? (
                              <p className="text-xs text-zinc-500">NIF {item.supplier_nif}</p>
                            ) : null}
                          </div>
                        ) : (
                          <span className="text-zinc-400">—</span>
                        )}
                      </td>
                      {canEdit ? (
                        <td className="p-2">
                          <div className="flex gap-1">
                            <Button variant="ghost" size="sm" onClick={() => openEditItem(item)}>
                              <Pencil className="h-4 w-4 text-zinc-600" />
                            </Button>
                            <Button variant="ghost" size="sm" onClick={() => void handleDelete(item.id)}>
                              <Trash2 className="h-4 w-4 text-red-500" />
                            </Button>
                          </div>
                        </td>
                      ) : null}
                    </tr>
                  ))}
                </tbody>
              </table>
            </ProjectScrollPanel>
          )}
        </Card>
      ) : null}

      {section === "sources" ? (
        <div className="grid gap-4 xl:grid-cols-2">
          {canEdit ? (
            <Card variant="panel">
              <CardHeader
                compact
                title={t("ingestion.autoIngestTitle")}
                description={
                  locale === "en"
                    ? "Sector catalogue → market prices → budget + proforma"
                    : "Catálogo setorial → preços de mercado → orçamento + proforma"
                }
              />
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  onClick={() => void handlePreviewAuto()}
                  loading={autoRunning}
                  disabled={!autoIngestionAllowed}
                >
                  <Sparkles className="h-4 w-4" />{" "}
                  {locale === "en" ? "View catalogue" : "Ver catálogo"}
                </Button>
                {transparency ? (
                  <Button variant="outline" size="sm" onClick={() => setTransparency({ ...transparency })}>
                    {locale === "en" ? "Transparency doc" : "Doc. transparência"}
                  </Button>
                ) : null}
              </div>
            </Card>
          ) : null}

          <Card variant="panel" className={canEdit ? "" : "xl:col-span-2"}>
            <CardHeader compact title={t("ingestion.scrapingTitle")} description={t("ingestion.scrapingDesc")} />
            <div className="space-y-3">
              {canEdit ? (
                <>
                  <Input
                    placeholder={
                      locale === "en" ? "Search (e.g. cement 50kg)" : "Pesquisar (ex: cimento 50kg)"
                    }
                    value={scrapeQuery}
                    onChange={(e) => setScrapeQuery(e.target.value)}
                  />
                  <Select
                    label={locale === "en" ? "Source" : "Fonte"}
                    value={selectedSource}
                    onChange={(e) => setSelectedSource(e.target.value)}
                  >
                    <option value="">
                      {locale === "en" ? "All active sources" : "Todas as fontes activas"}
                    </option>
                    {scrapingSources
                      .slice()
                      .sort((a, b) => a.name.localeCompare(b.name, locale === "en" ? "en" : "pt"))
                      .map((s) => (
                        <option key={s.code} value={s.code}>
                          {s.name}
                          {s.categories?.length ? ` · ${s.categories[0]}` : ""}
                        </option>
                      ))}
                  </Select>
                  <Button
                    size="sm"
                    onClick={() => void handleStartScraping()}
                    loading={scraping}
                    disabled={!scrapingAllowed}
                  >
                    {locale === "en" ? "Start scraping" : "Iniciar scraping"}
                  </Button>
                  {!scrapingAllowed ? (
                    <p className="text-xs text-amber-700">
                      {locale === "en" ? "Requires Starter plan or higher." : "Requer plano Starter ou superior."}{" "}
                      <a href="/planos" className="underline">
                        /planos
                      </a>
                    </p>
                  ) : null}
                </>
              ) : null}

              {scrapingJobs.length > 0 ? (
                <ProjectScrollPanel maxHeight="max-h-[min(36vh,320px)]">
                  <ul className="divide-y divide-zinc-100">
                    {scrapingJobs.map((job) => (
                      <li key={job.id} className="flex items-center justify-between gap-2 px-3 py-2.5">
                        <div className="min-w-0">
                          <p className="truncate font-medium">{job.search_query}</p>
                          <p className="text-xs text-zinc-500">
                            {job.status} · {job.results_count ?? 0}{" "}
                            {locale === "en" ? "result(s)" : "resultado(s)"}
                          </p>
                        </div>
                        <Button size="sm" variant="outline" onClick={() => void openJob(job.id)}>
                          {locale === "en" ? "View" : "Ver"}
                        </Button>
                      </li>
                    ))}
                  </ul>
                </ProjectScrollPanel>
              ) : (
                <EmptyState
                  compact
                  title={
                    locale === "en" ? "No scraping jobs" : "Sem jobs de scraping"
                  }
                  description={
                    canEdit
                      ? locale === "en"
                        ? "Search a product to start."
                        : "Pesquise um produto para iniciar."
                      : undefined
                  }
                />
              )}
            </div>
          </Card>
        </div>
      ) : null}

      {section === "documents" ? (
        <div className="grid gap-4 xl:grid-cols-2">
          <Card variant="panel">
            <CardHeader
              compact
              title={t("ingestion.budgets")}
              description={t("ingestion.budgetsDesc", { count: budgets.length })}
            />
            {budgets.length === 0 ? (
              <EmptyState compact title={t("ingestion.noBudgets")} description={t("ingestion.noBudgetsDesc")} />
            ) : (
              <ul className="space-y-2">
                {budgets.map((budget) => (
                  <li
                    key={budget.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-100 bg-zinc-50/50 px-3 py-2.5 text-sm"
                  >
                    <div className="min-w-0">
                      <p className="font-semibold">
                        {budget.budget_number || budget.title} —{" "}
                        {formatMoney(budget.total_amount, budget.currency || project.currency, intlLocale)}
                      </p>
                      <p className="text-xs text-zinc-500">{budgetStatusLabel(budget.status)}</p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant={budget.status === "approved" ? "success" : "default"}>
                        {budgetStatusLabel(budget.status)}
                      </Badge>
                      {budget.qr_code_image ? (
                        <Button size="sm" variant="outline" onClick={() => setQrBudget(budget)}>
                          <QrCode className="h-4 w-4" />
                        </Button>
                      ) : null}
                      {canEdit && budget.status === "approved" ? (
                        <Button
                          size="sm"
                          variant="secondary"
                          loading={generatingProformaId === budget.id}
                          onClick={() => void handleGenerateProforma(budget.id)}
                        >
                          <FileText className="h-4 w-4" />
                        </Button>
                      ) : null}
                      {canEdit && budget.status !== "approved" ? (
                        <Button
                          size="sm"
                          loading={approvingBudgetId === budget.id}
                          onClick={() => void handleApprove(budget.id)}
                        >
                          {locale === "en" ? "Approve" : "Aprovar"}
                        </Button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card variant="panel">
            <CardHeader
              compact
              title={t("ingestion.proformas")}
              description={
                locale === "en"
                  ? `${proformas.length} invoice(s) · UC17`
                  : `${proformas.length} fatura(s) · UC17`
              }
            />
            {proformas.length === 0 ? (
              <EmptyState compact title={t("ingestion.noProformas")} description={t("ingestion.noProformasDesc")} />
            ) : (
              <ul className="space-y-2">
                {proformas.map((invoice) => (
                  <li
                    key={invoice.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-zinc-100 px-3 py-2.5 text-sm"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-semibold">
                        {invoice.invoice_number} — {invoice.client_name}
                      </p>
                      <p className="text-xs text-zinc-500">
                        {fmtMoney(invoice.total_amount, invoice.currency || project.currency)} ·{" "}
                        {new Date(invoice.issued_at).toLocaleDateString(intlLocale)}
                      </p>
                    </div>
                    {invoice.qr_code_image ? (
                      <Button size="sm" variant="outline" onClick={() => setQrProforma(invoice)}>
                        <QrCode className="h-4 w-4" />
                      </Button>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      ) : null}

      {section === "insights" ? (
        <Card variant="panel">
          <CardHeader compact title={t("ingestion.insights")} description={t("ingestion.insightsDesc")} />
          <div className="space-y-4">
            {canEdit ? (
              <Button loading={generatingInsights} size="sm" onClick={() => void handleGenerateInsights()}>
                <Sparkles className="h-4 w-4" /> {t("common.generate")}
              </Button>
            ) : null}
            {project.mission || project.vision ? (
              <div className="grid gap-3 md:grid-cols-2">
                {project.mission ? (
                  <div className="rounded-xl border border-teal-100 bg-teal-50/40 p-4">
                    <p className="text-[10px] font-bold uppercase text-teal-800">
                      {locale === "en" ? "Mission" : "Missão"}
                    </p>
                    <p className="mt-2 text-sm leading-relaxed">{project.mission}</p>
                  </div>
                ) : null}
                {project.vision ? (
                  <div className="rounded-xl border border-teal-100 bg-teal-50/40 p-4">
                    <p className="text-[10px] font-bold uppercase text-teal-800">
                      {locale === "en" ? "Vision" : "Visão"}
                    </p>
                    <p className="mt-2 text-sm leading-relaxed">{project.vision}</p>
                  </div>
                ) : null}
              </div>
            ) : (
              <EmptyState
                compact
                title={locale === "en" ? "No insights yet" : "Sem insights ainda"}
                description={
                  locale === "en"
                    ? "Generate Mission, Vision, SWOT and risks automatically."
                    : "Gere Missão, Visão, SWOT e riscos automaticamente."
                }
              />
            )}
            {(project.core_values?.length ?? 0) > 0 ? (
              <ul className="grid gap-2 sm:grid-cols-2">
                {project.core_values!.map((value) => (
                  <li key={value} className="rounded-lg border bg-zinc-50/80 px-3 py-2 text-sm">
                    {value}
                  </li>
                ))}
              </ul>
            ) : null}
            {project.swot_analysis && Object.keys(project.swot_analysis).length > 0 ? (
              <div className="grid gap-3 sm:grid-cols-2">
                {(["strengths", "weaknesses", "opportunities", "threats"] as const).map((key) => {
                  const labels =
                    locale === "en"
                      ? {
                          strengths: "Strengths",
                          weaknesses: "Weaknesses",
                          opportunities: "Opportunities",
                          threats: "Threats",
                        }
                      : {
                          strengths: "Forças",
                          weaknesses: "Fraquezas",
                          opportunities: "Oportunidades",
                          threats: "Ameaças",
                        };
                  const swotItems = project.swot_analysis?.[key] ?? [];
                  if (!swotItems.length) return null;
                  return (
                    <div key={key} className="rounded-xl border bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-bold uppercase text-zinc-600">{labels[key]}</p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-sm">
                        {swotItems.map((entry) => (
                          <li key={entry}>{entry}</li>
                        ))}
                      </ul>
                    </div>
                  );
                })}
              </div>
            ) : null}
            {(project.risk_register?.length ?? 0) > 0 ? (
              <ProjectScrollPanel maxHeight="max-h-[240px]">
                <ul className="space-y-2 p-2">
                  {project.risk_register!.map((risk) => (
                    <li key={risk.code} className="rounded-lg border bg-white p-3 text-sm">
                      <p className="font-semibold">{risk.title}</p>
                      <p className="text-xs text-zinc-500">{risk.severity}</p>
                      <p className="mt-1 text-zinc-700">{risk.mitigation}</p>
                    </li>
                  ))}
                </ul>
              </ProjectScrollPanel>
            ) : null}
            {(project.aipex_incentives?.length ?? 0) > 0 ? (
              <ul className="grid gap-2 sm:grid-cols-2">
                {project.aipex_incentives!.map((inc) => (
                  <li
                    key={inc.code}
                    className="rounded-xl border border-teal-100 bg-teal-50/40 p-3 text-sm"
                  >
                    <p className="font-semibold">{inc.title}</p>
                    <p className="mt-1 text-zinc-700">{inc.description}</p>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        </Card>
      ) : null}

      <Modal
        open={editItem !== null}
        onClose={() => setEditItem(null)}
        title={t("ingestion.editCostItem")}
        size="md"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setEditItem(null)}>
              {t("common.cancel")}
            </Button>
            <Button loading={savingEdit} onClick={() => void handleSaveEdit()}>
              {t("common.save")}
            </Button>
          </div>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Input
            label={t("ingestion.category")}
            value={editForm.category}
            onChange={(e) => setEditForm((p) => ({ ...p, category: e.target.value }))}
            className="sm:col-span-2"
          />
          <Input
            label={t("ingestion.description")}
            value={editForm.description}
            onChange={(e) => setEditForm((p) => ({ ...p, description: e.target.value }))}
            className="sm:col-span-2"
          />
          <MoneyInput
            label={t("ingestion.quantity")}
            value={editForm.quantity}
            maxDecimals={4}
            onValueChange={(raw) => setEditForm((p) => ({ ...p, quantity: raw || "1" }))}
          />
          <MoneyInput
            label={t("ingestion.unitPrice")}
            value={editForm.unit_price}
            onValueChange={(raw) => setEditForm((p) => ({ ...p, unit_price: raw }))}
          />
          <Select
            label={locale === "en" ? "Cost Center (Analytical)" : "Centro de Custos (Analítica)"}
            value={editForm.cost_center}
            onChange={(e) => setEditForm((p) => ({ ...p, cost_center: e.target.value }))}
          >
            <option value="">{locale === "en" ? "Auto-classify by category" : "Automático por categoria"}</option>
            {COST_CENTER_OPTIONS.map((cc) => (
              <option key={cc.code} value={cc.code}>
                {locale === "en" ? cc.en : cc.pt}
              </option>
            ))}
          </Select>
          {editItem?.item_type === "capex" ? (
            <Select
              label={
                (project.country || "AO").toUpperCase() === "AO"
                  ? (locale === "en" ? "Statutory Asset Class (DP 207/15)" : "Classe Legal Amortização (DP 207/15)")
                  : (locale === "en" ? `Statutory Asset Class (${project.country || "SADC"} / IAS 16)` : `Classe Legal Amortização (${project.country || "SADC"})`)
              }
              value={editForm.asset_class}
              onChange={(e) => setEditForm((p) => ({ ...p, asset_class: e.target.value }))}
            >
              <option value="">{locale === "en" ? "Auto-infer from asset" : "Automático por activo"}</option>
              {LEGAL_ASSET_CLASS_OPTIONS.map((ac) => (
                <option key={ac.code} value={ac.code}>
                  {locale === "en" ? ac.en : ac.pt}
                </option>
              ))}
            </Select>
          ) : null}
        </div>
      </Modal>

      <Modal
        open={qrBudget !== null}
        onClose={() => setQrBudget(null)}
        title={locale === "en" ? "Traceable budget" : "Orçamento rastreável"}
      >
        {qrBudget ? (
          <div className="space-y-4 text-sm">
            <p>
              <span className="font-medium">{qrBudget.budget_number}</span> ·{" "}
              {fmtMoney(qrBudget.total_amount, qrBudget.currency || project.currency)}
            </p>
            {qrBudget.qr_code_image ? (
              <div className="rounded-xl border bg-white p-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`data:image/png;base64,${qrBudget.qr_code_image}`}
                  alt={locale === "en" ? "Verification QR Code" : "QR Code de verificação"}
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrBudget.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => void copyVerifyLink(qrBudget.qr_code_data!, locale)}
                >
                  {locale === "en" ? "Copy link" : "Copiar link"}
                </Button>
                {qrBudget.qr_code_image ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      downloadQrPng(
                        qrBudget.qr_code_image!,
                        `orcamento-${qrBudget.budget_number || "qr"}.png`,
                        locale,
                      )
                    }
                  >
                    {t("common.download")} QR (PNG)
                  </Button>
                ) : null}
              </div>
            ) : null}
            {qrBudget.qr_code_data ? (
              <a
                href={qrBudget.qr_code_data}
                target="_blank"
                rel="noopener noreferrer"
                className="block break-all text-emerald-700 underline"
              >
                {qrBudget.qr_code_data}
              </a>
            ) : null}
            <QrScanTips url={qrBudget.qr_code_data} />
            {qrBudget.verification_hash ? (
              <p className="font-mono text-xs text-zinc-500 break-all">
                Hash: {qrBudget.verification_hash}
              </p>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <Modal
        open={qrProforma !== null}
        onClose={() => setQrProforma(null)}
        title={t("ingestion.proformas")}
      >
        {qrProforma ? (
          <div className="space-y-4 text-sm">
            <p>
              <span className="font-medium">{qrProforma.invoice_number}</span> ·{" "}
              {qrProforma.client_name} ·{" "}
              {fmtMoney(qrProforma.total_amount, qrProforma.currency || project.currency)}
            </p>
            {qrProforma.qr_code_image ? (
              <div className="rounded-xl border bg-white p-4">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`data:image/png;base64,${qrProforma.qr_code_image}`}
                  alt={
                    locale === "en"
                      ? "Proforma invoice QR Code"
                      : "QR Code da fatura proforma"
                  }
                  className="mx-auto h-72 w-72 max-w-full object-contain"
                />
              </div>
            ) : null}
            {qrProforma.qr_code_data ? (
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => void copyVerifyLink(qrProforma.qr_code_data!, locale)}
                >
                  {locale === "en" ? "Copy link" : "Copiar link"}
                </Button>
                {qrProforma.qr_code_image ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() =>
                      downloadQrPng(
                        qrProforma.qr_code_image!,
                        `proforma-${qrProforma.invoice_number}.png`,
                        locale,
                      )
                    }
                  >
                    {t("common.download")} QR (PNG)
                  </Button>
                ) : null}
              </div>
            ) : null}
            {qrProforma.qr_code_data ? (
              <a
                href={qrProforma.qr_code_data}
                target="_blank"
                rel="noopener noreferrer"
                className="block break-all text-emerald-700 underline"
              >
                {qrProforma.qr_code_data}
              </a>
            ) : null}
            <QrScanTips url={qrProforma.qr_code_data} />
            {qrProforma.verification_hash ? (
              <p className="font-mono text-xs text-zinc-500 break-all">
                Hash: {qrProforma.verification_hash}
              </p>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <Modal
        open={addModal}
        onClose={() => {
          setAddModal(false);
          resetAddForm();
        }}
        title={locale === "en" ? "Add cost item" : "Adicionar item de custo"}
        description={
          locale === "en"
            ? "Consult supplier NIF on AGT before adding."
            : "Consulte o NIF do fornecedor na AGT antes de adicionar."
        }
        size="lg"
        footer={
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => {
                setAddModal(false);
                resetAddForm();
              }}
            >
              {t("common.cancel")}
            </Button>
            <Button onClick={() => void handleAddItem()}>
              {locale === "en" ? "Add" : "Adicionar"}
            </Button>
          </div>
        }
      >
        <div className="mb-3 rounded-xl border border-teal-200 bg-teal-50/40 p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="flex items-center gap-1.5 text-xs font-semibold text-teal-900">
              <Database className="h-3.5 w-3.5" />
              {locale === "en"
                ? `Africa Cost DB (${project.country || "AO"} · ${project.currency})`
                : `Preencher com Cost Connect (${project.country || "AO"} · ${project.currency})`}
            </span>
            <span className="text-[11px] text-teal-700">
              {costDbLoading
                ? locale === "en"
                  ? "Loading catalog…"
                  : "A carregar…"
                : `${costDbItems.length} ${locale === "en" ? "items" : "referências"}`}
            </span>
          </div>
          <Input
            label=""
            placeholder={
              locale === "en"
                ? "Search Cost DB (e.g. cement, solar, salary, diesel, tractor…)"
                : "Pesquisar na Cost DB (ex.: cimento, solar, salário, gasóleo, tractor…)"
            }
            value={costDbSearch}
            onChange={(e) => setCostDbSearch(e.target.value)}
            className="mt-2"
          />
          {costDbItems.length > 0 ? (
            <div className="mt-2 max-h-36 overflow-y-auto rounded-lg border border-zinc-200 bg-white divide-y divide-zinc-100">
              {costDbItems
                .filter((it) => {
                  const q = costDbSearch.trim().toLowerCase();
                  if (!q) {
                    return newItem.item_type === "opex"
                      ? it.category === "labor" || it.category === "agriculture" || it.category === "logistics"
                      : it.category === "construction" || it.category === "equipment" || it.category === "energy";
                  }
                  return (
                    it.product.toLowerCase().includes(q) ||
                    it.product_code.toLowerCase().includes(q)
                  );
                })
                .slice(0, 10)
                .map((it) => (
                  <button
                    key={`${it.product_code}-${it.province}`}
                    type="button"
                    onClick={() => applyCostDbSelection(it)}
                    className="flex w-full items-center justify-between gap-2 px-2.5 py-1.5 text-left text-xs hover:bg-teal-50"
                  >
                    <span className="truncate font-medium text-zinc-800">
                      {it.product} <span className="text-zinc-400">({it.unit})</span>
                    </span>
                    <span className="shrink-0 font-mono font-semibold text-teal-700">
                      {fmtMoney(it.averagePrice, it.currency)}
                    </span>
                  </button>
                ))}
            </div>
          ) : null}
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {newItem.item_type === "opex" && opexGroupTemplates.length > 0 ? (
            <div className="sm:col-span-2 rounded-lg border border-indigo-100 bg-indigo-50/40 p-2.5 text-xs">
              <p className="mb-1.5 font-semibold text-indigo-950">
                {locale === "en"
                  ? "Functional OPEX Group & Sub-items (Click to pre-fill)"
                  : "Bloco Funcional OPEX & Sub-rubricas (Clique para preencher)"}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {opexGroupTemplates.map((grp) => (
                  <button
                    key={grp.key}
                    type="button"
                    onClick={() =>
                      setNewItem((p) => ({
                        ...p,
                        category: grp.label,
                        cost_group: grp.key,
                        cost_center: grp.cost_center,
                      }))
                    }
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                      newItem.cost_group === grp.key || newItem.category === grp.label
                        ? "border-indigo-700 bg-indigo-100 text-indigo-900"
                        : "border-zinc-200 bg-white text-zinc-700 hover:bg-indigo-50"
                    }`}
                  >
                    {grp.label}
                  </button>
                ))}
              </div>
              {(() => {
                const activeGrp = opexGroupTemplates.find(
                  (g) => g.key === newItem.cost_group || g.label === newItem.category,
                );
                if (!activeGrp || !activeGrp.sub_items.length) return null;
                return (
                  <div className="mt-2 flex flex-wrap items-center gap-1">
                    <span className="text-[10px] text-zinc-500">
                      {locale === "en" ? "Sub-items:" : "Sub-rubricas:"}
                    </span>
                    {activeGrp.sub_items.map((si) => (
                      <button
                        key={si.label}
                        type="button"
                        onClick={() => setNewItem((p) => ({ ...p, description: si.label }))}
                        className="rounded border border-zinc-200 bg-white px-2 py-0.5 text-[10px] text-zinc-700 hover:border-teal-500 hover:text-teal-800"
                      >
                        + {si.label}
                      </button>
                    ))}
                  </div>
                );
              })()}
            </div>
          ) : null}
          <Select
            label={locale === "en" ? "Type" : "Tipo"}
            value={newItem.item_type}
            onChange={(e) => setNewItem((p) => ({ ...p, item_type: e.target.value }))}
          >
            <option value="capex">CAPEX</option>
            <option value="opex">OPEX</option>
          </Select>
          <Input
            label={t("ingestion.category")}
            value={newItem.category}
            onChange={(e) => setNewItem((p) => ({ ...p, category: e.target.value }))}
          />
          <Input
            label={t("ingestion.description")}
            value={newItem.description}
            onChange={(e) => setNewItem((p) => ({ ...p, description: e.target.value }))}
            className="sm:col-span-2"
          />
          <MoneyInput
            label={t("ingestion.quantity")}
            value={newItem.quantity}
            maxDecimals={4}
            onValueChange={(raw) => setNewItem((p) => ({ ...p, quantity: raw || "1" }))}
          />
          <MoneyInput
            label={t("ingestion.unitPrice")}
            placeholder="Ex: 250.000"
            value={newItem.unit_price}
            onValueChange={(raw) => setNewItem((p) => ({ ...p, unit_price: raw }))}
          />
          <Select
            label={locale === "en" ? "Cost Center (Analytical)" : "Centro de Custos (Analítica)"}
            value={newItem.cost_center}
            onChange={(e) => setNewItem((p) => ({ ...p, cost_center: e.target.value }))}
          >
            <option value="">{locale === "en" ? "Auto-classify by category" : "Automático por categoria"}</option>
            {COST_CENTER_OPTIONS.map((cc) => (
              <option key={cc.code} value={cc.code}>
                {locale === "en" ? cc.en : cc.pt}
              </option>
            ))}
          </Select>
          {newItem.item_type === "capex" ? (
            <Select
              label={
                (project.country || "AO").toUpperCase() === "AO"
                  ? (locale === "en" ? "Statutory Asset Class (DP 207/15)" : "Classe Legal Amortização (DP 207/15)")
                  : (locale === "en" ? `Statutory Asset Class (${project.country || "SADC"} / IAS 16)` : `Classe Legal Amortização (${project.country || "SADC"})`)
              }
              value={newItem.asset_class}
              onChange={(e) => setNewItem((p) => ({ ...p, asset_class: e.target.value }))}
            >
              <option value="">{locale === "en" ? "Auto-infer from asset" : "Automático por activo"}</option>
              {LEGAL_ASSET_CLASS_OPTIONS.map((ac) => (
                <option key={ac.code} value={ac.code}>
                  {locale === "en" ? ac.en : ac.pt}
                </option>
              ))}
            </Select>
          ) : null}
          <Input
            label={
              (project.country || "AO").toUpperCase() === "AO"
                ? (locale === "en" ? "Supplier NIF *" : "NIF do fornecedor *")
                : (locale === "en" ? "Supplier Tax ID (optional)" : "NIF / NUIT do fornecedor (opcional)")
            }
            placeholder={(project.country || "AO").toUpperCase() === "AO" ? "Ex: 5410003284" : "Optional Tax ID"}
            value={newItem.supplier_nif}
            onChange={(e) => {
              setSupplierInfo(null);
              setNewItem((p) => ({ ...p, supplier_nif: e.target.value }));
            }}
          />
          <div className="flex items-end">
            <Button
              type="button"
              variant="outline"
              className="w-full"
              loading={lookingUpNif}
              onClick={() => void handleLookupSupplierNif()}
            >
              <Search className="h-4 w-4" />
              {(project.country || "AO").toUpperCase() === "AO"
                ? (locale === "en" ? "AGT lookup" : "Buscar AGT")
                : (locale === "en" ? "Lookup Tax ID" : "Consultar NIF")}
            </Button>
          </div>
          {supplierInfo ? (
            <div className="sm:col-span-2 rounded-xl border border-teal-200 bg-teal-50/60 p-3 text-sm text-teal-950">
              <p className="font-semibold">{supplierInfo.company_name}</p>
              <p className="mt-1 text-xs">NIF {supplierInfo.nif}</p>
            </div>
          ) : (
            <p className="sm:col-span-2 text-xs text-zinc-500">
              {(project.country || "AO").toUpperCase() === "AO"
                ? (locale === "en"
                    ? "Look up the NIF on the AGT/MINFIN portal to auto-fill supplier details."
                    : "Consulte o NIF no portal AGT/MINFIN para preencher automaticamente os dados do fornecedor.")
                : (locale === "en"
                    ? "For non-Angola SADC projects, supplier Tax ID lookup is optional."
                    : "Para projectos SADC fora de Angola, a consulta fiscal do fornecedor é opcional.")}
            </p>
          )}
        </div>
      </Modal>

      <Modal
        open={costingModal}
        onClose={() => setCostingModal(false)}
        title={
          locale === "en"
            ? "Cost Connect Parametric Estimator (CAPEX + OPEX)"
            : "Orçamentador Cost Connect (CAPEX + OPEX)"
        }
        description={
          locale === "en"
            ? `Generates live CAPEX & Year-1 OPEX lines from Africa Cost DB in ${project.currency}.`
            : `Estima rubricas reais de CAPEX e OPEX (Ano 1) a partir da Africa Cost DB em ${project.currency}.`
        }
        size="lg"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setCostingModal(false)}>
              {t("common.cancel")}
            </Button>
            {costingPreview ? (
              <Button loading={costingImporting} onClick={() => void handleImportConnectCosting()}>
                {locale === "en"
                  ? "Import CAPEX + OPEX items"
                  : "Importar CAPEX + OPEX para o Projecto"}
              </Button>
            ) : null}
          </div>
        }
      >
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="sm:col-span-2">
              <Select
                label={locale === "en" ? "Project Archetype" : "Tipologia"}
                value={costingType}
                onChange={(e) => setCostingType(e.target.value)}
              >
                <option value="agro_farm">Agro-Indústria & Processamento</option>
                <option value="factory">Unidade Industrial / Fábrica</option>
                <option value="warehouse">Armazém & Cadeia de Frio</option>
                <option value="clinic">Clínica Médica / Diagnóstico</option>
                <option value="hotel">Hotel & Complexo Turístico</option>
                <option value="solar_plant">Central Solar / Mini-Rede</option>
                <option value="retail_store">Supermercado / Retalho</option>
              </Select>
            </div>
            <Input
              label={locale === "en" ? "Area (m²)" : "Área (m²)"}
              type="number"
              value={costingArea}
              onChange={(e) => setCostingArea(e.target.value)}
            />
            <Input
              label={locale === "en" ? "Staff" : "Equipa"}
              type="number"
              value={costingEmployees}
              onChange={(e) => setCostingEmployees(e.target.value)}
            />
          </div>
          <Button size="sm" variant="secondary" loading={costingLoading} onClick={() => void handlePreviewConnectCosting()}>
            <Calculator className="h-4 w-4" />{" "}
            {locale === "en" ? "Calculate CAPEX & OPEX" : "Calcular CAPEX + OPEX"}
          </Button>
          {costingPreview ? (
            <div className="space-y-3 text-xs">
              <div className="grid gap-2 sm:grid-cols-2">
                <div className="rounded-lg border border-blue-200 bg-blue-50/70 p-2.5">
                  <p className="font-semibold text-blue-900">
                    CAPEX Total: {fmtMoney(costingPreview.capexTotal ?? costingPreview.totalCost, costingPreview.currency)}
                  </p>
                </div>
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5">
                  <p className="font-semibold text-emerald-900">
                    OPEX Ano 1: {fmtMoney(costingPreview.opexTotalAnnual ?? costingPreview.laborCost, costingPreview.currency)}
                  </p>
                </div>
              </div>
              <div className="max-h-52 overflow-y-auto rounded-lg border divide-y">
                {[...(costingPreview.capexItems ?? []), ...(costingPreview.opexItems ?? [])].map((row, idx) => (
                  <div key={`${row.category}-${idx}`} className="flex items-center justify-between gap-2 px-3 py-2">
                    <div className="min-w-0">
                      <Badge variant={row.item_type === "capex" ? "info" : "default"} className="mr-1.5">
                        {row.item_type.toUpperCase()}
                      </Badge>
                      <span className="font-medium text-zinc-900">{row.description}</span>
                    </div>
                    <span className="shrink-0 font-mono font-semibold text-zinc-900">
                      {fmtMoney(row.amount, costingPreview.currency)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      </Modal>

      <Modal
        open={jobModal !== null}
        onClose={() => setJobModal(null)}
        title={locale === "en" ? "Scraping results" : "Resultados do scraping"}
      >
        {jobModal ? (
          <div className="space-y-4 text-sm">
            <div>
              <p>
                <span className="font-medium">
                  {locale === "en" ? "Search:" : "Pesquisa:"}
                </span>{" "}
                {jobModal.job.search_query}
              </p>
              <p>
                <span className="font-medium">{t("common.status")}:</span> {jobModal.job.status}
              </p>
              <p>
                <span className="font-medium">
                  {locale === "en" ? "Results:" : "Resultados:"}
                </span>{" "}
                {jobModal.results.length}
              </p>
            </div>

            {jobModal.results.length === 0 ? (
              <p className="text-zinc-500">
                {locale === "en"
                  ? "No products found. Try another term or source."
                  : "Nenhum produto encontrado. Tente outro termo ou outra fonte."}
              </p>
            ) : (
              <ul className="max-h-80 space-y-2 overflow-y-auto">
                {jobModal.results.map((result) => (
                  <li key={result.id} className="rounded-lg border p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="font-medium">{result.product_name}</p>
                        <p className="text-zinc-500">
                          {result.supplier_name} · {result.source}
                        </p>
                        <p className="mt-1 font-semibold text-emerald-700">
                          {fmtMoney(result.price, result.currency || project.currency)}
                        </p>
                        {result.product_url ? (
                          <a
                            href={result.product_url}
                            target="_blank"
                            rel="noreferrer"
                            className="mt-1 inline-flex items-center gap-1 text-xs text-emerald-700 hover:underline"
                          >
                            {locale === "en" ? "View on site" : "Ver no site"}{" "}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : null}
                      </div>
                      {canEdit ? (
                        <Button
                          size="sm"
                          disabled={result.is_selected}
                          loading={selectingId === result.id}
                          onClick={() => void handleSelectResult(result)}
                        >
                          {result.is_selected
                            ? locale === "en"
                              ? "Selected"
                              : "Seleccionado"
                            : locale === "en"
                              ? "Use"
                              : "Usar"}
                        </Button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
      </Modal>

      <Modal
        open={auditModal}
        onClose={() => setAuditModal(false)}
        title={locale === "en" ? "Audit trail" : "Audit trail"}
      >
        {auditEntries.length === 0 ? (
          <p className="text-sm text-zinc-500">
            {locale === "en" ? "No records found." : "Nenhum registo encontrado."}
          </p>
        ) : (
          <ul className="max-h-80 space-y-2 overflow-y-auto text-sm">
            {auditEntries.map((entry) => (
              <li key={entry.id} className="rounded-lg border p-3">
                <p className="font-medium">{entry.action}</p>
                <p className="text-zinc-500">
                  {entry.entity_type} · {new Date(entry.created_at).toLocaleString(intlLocale)}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Modal>

      <AutoIngestionPreviewModal
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        preview={autoPreview}
        selections={autoSelections}
        onSelectionsChange={setAutoSelections}
        running={autoRunning}
        locale={locale}
        t={t}
        onRun={() => void handleRunAuto(false)}
      />

      <Modal
        open={transparency !== null}
        onClose={() => setTransparency(null)}
        title={
          locale === "en"
            ? "Price transparency document"
            : "Documento de transparência de preços"
        }
      >
        {transparency ? (
          <div className="space-y-4 text-sm">
            <p className="text-xs text-zinc-600">{transparency.methodology}</p>
            <p className="text-xs">
              {locale === "en" ? "Sources consulted" : "Fontes consultadas"}:{" "}
              {transparency.sources_consulted.join(", ")}
            </p>
            <div className="max-h-72 overflow-auto">
              <table className="min-w-full text-xs">
                <thead className="bg-zinc-50 text-left">
                  <tr>
                    <th className="p-2">{locale === "en" ? "Item" : "Item"}</th>
                    <th className="p-2">{locale === "en" ? "Price" : "Preço"}</th>
                    <th className="p-2">{locale === "en" ? "Source" : "Fonte"}</th>
                  </tr>
                </thead>
                <tbody>
                  {transparency.lines.map((line, index) => (
                    <tr
                      key={line.item_id ?? `${line.item_type}-${line.description}-${index}`}
                      className="border-t"
                    >
                      <td className="p-2">
                        <p className="font-medium">{line.description}</p>
                        <p className="text-zinc-500">
                          {line.item_type.toUpperCase()} · {line.quantity} {line.unit}
                        </p>
                      </td>
                      <td className="p-2 whitespace-nowrap">
                        {fmtMoney(line.unit_price, line.currency)}
                      </td>
                      <td className="p-2">
                        <p>{line.source}</p>
                        {line.source_url ? (
                          <a
                            href={line.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-emerald-700 hover:underline"
                          >
                            {locale === "en" ? "Open" : "Abrir"}{" "}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="rounded-lg bg-emerald-50 p-3 text-emerald-900">
              <p>CAPEX: {fmtMoney(transparency.totals.capex, transparency.currency)}</p>
              <p>OPEX: {fmtMoney(transparency.totals.opex, transparency.currency)}</p>
              <p className="font-semibold">
                {locale === "en" ? "Total" : "Total"}:{" "}
                {fmtMoney(transparency.totals.grand_total, transparency.currency)}
              </p>
            </div>
            <ol className="list-decimal space-y-1 pl-4 text-xs text-zinc-600">
              {transparency.next_steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </div>
        ) : null}
      </Modal>

      <Modal
        open={legalTableModal}
        onClose={() => setLegalTableModal(false)}
        title={
          (project.country || "AO").toUpperCase() === "AO"
            ? (locale === "en"
                ? "Statutory Depreciation & Amortization Schedule (DP 207/15 Angola)"
                : "Tabela Legal Oficial de Reintegrações e Amortizações (DP 207/15 Angola)")
            : (locale === "en"
                ? `Statutory Depreciation & Amortization Schedule (${project.country || "SADC"} / IAS 16)`
                : `Tabela Legal de Reintegrações e Amortizações (${project.country || "SADC"} / IAS 16)`)
        }
        description={
          (project.country || "AO").toUpperCase() === "AO"
            ? (locale === "en"
                ? "Presidential Decree No. 207/15 tax rates per fixed-asset class, PGC account codes, and useful life years."
                : "Taxas anuais oficiais do Decreto Presidencial n.º 207/15 por classe de imobilizado, conta PGC e vida útil fiscal.")
            : (locale === "en"
                ? `Statutory straight-line rates & IAS 16 benchmarks aligned with ${project.country || "SADC"} national tax law.`
                : `Taxas anuais lineares de referência fiscal alinhadas à norma IAS 16 e regime nacional (${project.country || "SADC"}).`)
        }
      >
        <div className="max-h-[60vh] overflow-auto">
          <table className="w-full text-xs">
            <thead className="bg-zinc-50 text-left text-[11px] uppercase text-zinc-500">
              <tr>
                <th className="p-2">{(project.country || "AO").toUpperCase() === "AO" ? (locale === "en" ? "PGC" : "Conta") : "IAS 16"}</th>
                <th className="p-2">{locale === "en" ? "Asset Class" : "Classe de Activo"}</th>
                <th className="p-2 text-right">{locale === "en" ? "Rate/Yr" : "Taxa/Ano"}</th>
                <th className="p-2 text-right">{locale === "en" ? "Life (Yrs)" : "Vida Útil"}</th>
              </tr>
            </thead>
            <tbody>
              {LEGAL_ASSET_CLASS_OPTIONS.map((row) => (
                <tr key={row.code} className="border-t border-zinc-100">
                  <td className="p-2 font-mono text-zinc-500">{row.pgc}</td>
                  <td className="p-2 font-medium text-zinc-800">{locale === "en" ? row.en : row.pt}</td>
                  <td className="p-2 text-right font-semibold tabular-nums text-teal-800">{row.rate}</td>
                  <td className="p-2 text-right tabular-nums text-zinc-600">{row.life}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </div>
  );
}
