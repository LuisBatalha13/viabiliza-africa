"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { MessageSquare, Calculator, Download, FileSpreadsheet, FileText, Pencil, Plus, SlidersHorizontal, Trash2, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { useConfirmDialog } from "@/components/ui/confirm-modal";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { MoneyInput } from "@/components/ui/money-input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { Select } from "@/components/ui/select";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { AutoIngestionPreviewModal } from "@/features/projects/components/auto-ingestion-preview-modal";
import { ProjectCallout } from "@/features/projects/components/project-callout";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import {
  ProjectSectionNav,
  type ProjectSection,
} from "@/features/projects/components/project-section-nav";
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
import {
  IngestionDocumentsSection,
  IngestionInsightsSection,
} from "./ingestion-documents-and-insights";
import { IngestionAddItemModal } from "./ingestion-add-item-modal";
import { IngestionCostingModal } from "./ingestion-costing-modal";
import { IngestionScrapingCard } from "./ingestion-scraping-card";
import { WbsAnalyticChatPanel } from "./wbs-analytic-chat-panel";
import {
  COST_CENTER_OPTIONS,
  IngestionSecondaryModals,
  LEGAL_ASSET_CLASS_OPTIONS,
} from "./ingestion-modals";

function formatMoney(
  amount: string | number | undefined,
  currency = "AOA",
  intlLocale?: string,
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
  const { confirmAction, confirmModalElement } = useConfirmDialog();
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
    currency: project.currency || "AOA",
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
    unit: "un",
    unit_price: "",
    currency: project.currency || "AOA",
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

  const canEdit =
    user?.role === "admin" ||
    Boolean(project.is_owner) ||
    (user?.role === "financial" && Boolean(project.is_shared));
  const autoIngestionAllowed =
    user?.role === "admin" || mySubscription?.capabilities?.auto_ingestion_enabled === true;
  const scrapingAllowed =
    user?.role === "admin" || mySubscription?.capabilities?.scraping_enabled === true;

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [costRes, budgetRes, proformaRes, jobsRes] = await Promise.all([
        ingestionApi.listCostItems(project.id),
        ingestionApi.listBudgets(project.id),
        ingestionApi.listProformas(project.id).catch(() => ({ items: [], total: 0 })),
        ingestionApi.listScrapingJobs(project.id).catch(() => ({ items: [], total: 0 })),
      ]);
      setItems(Array.isArray(costRes.items) ? costRes.items : []);
      setBudgets(Array.isArray(budgetRes.items) ? budgetRes.items : []);
      setProformas(Array.isArray(proformaRes.items) ? proformaRes.items : []);
      if (Array.isArray(jobsRes.items) && jobsRes.items.length > 0) {
        setScrapingJobs(jobsRes.items.map((entry) => entry.job));
      }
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
        lang: tri(locale, "pt", "en", "fr"),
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

  async function handleDownloadTemplate() {
    try {
      const { blob, filename } = await ingestionApi.downloadCostItemsTemplate(project.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "modelo_custos_viabiliza.xlsx";
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("ingestion.importError"));
    }
  }

  async function handleUpload(file: File) {
    setUploading(true);
    try {
      const result = await ingestionApi.importExcel(project.id, file);
      const skippedMsg =
        result.skipped_duplicates && result.skipped_duplicates > 0
          ? tri(
              locale,
              ` (${result.skipped_duplicates} duplicado(s) ignorado(s))`,
              ` (${result.skipped_duplicates} duplicate row(s) skipped)`,
              ` (${result.skipped_duplicates} doublon(s) ignoré(s))`,
            )
          : "";
      toast.success(
        tri(
          locale,
          `${result.imported} item(ns) importado(s)`,
          `${result.imported} item(s) imported`,
          `${result.imported} élément(s) importé(s)`,
        ) + skippedMsg,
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
        tri(
          locale,
          `Fornecedor encontrado: ${result.company_name}`,
          `Supplier found: ${result.company_name}`,
          `Fournisseur trouvé : ${result.company_name}`,
        ),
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
      currency: project.currency || "AOA",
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
      toast.error(
        tri(
          locale,
          "Erro ao carregar catálogo Cost Connect",
          "Unable to load Cost Connect catalog",
          "Impossible de charger le catalogue Cost Connect",
        ),
      );
    } finally {
      setCostDbLoading(false);
    }
  }

  function applyCostDbSelection(picked: CostPriceSummaryItem) {
    const catMap: Record<string, string> = {
      construction: tri(locale, "Construção & Obras", "Civil Works & Construction", "Génie Civil & Construction"),
      equipment: tri(locale, "Equipamentos", "Industrial Equipment", "Équipements Industriels"),
      energy: tri(locale, "Energia & Solar", "Energy & Solar", "Énergie & Solaire"),
      agriculture: tri(locale, "Insumos Agrícolas", "Agro Inputs & Feed", "Intrants Agricoles"),
      labor: tri(locale, "Pessoal & Salários", "Payroll & Labor", "Personnel & Salaires"),
      logistics: tri(locale, "Logística & Combustível", "Fuel & Logistics", "Logistique & Carburant"),
      technology: tri(locale, "Tecnologia & TI", "IT & Software", "Technologie & Informatique"),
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
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(
              locale,
              "Erro ao estimar CAPEX/OPEX via Cost Connect",
              "Failed to estimate CAPEX/OPEX via Cost Connect",
              "Erreur lors de l'estimation CAPEX/OPEX via Cost Connect",
            ),
      );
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
      const res = await ingestionApi.bulkCreateCostItems(
        project.id,
        rowsToImport.map((row) => ({
          item_type: row.item_type,
          category: row.category,
          description: row.description,
          quantity: String(row.quantity || 1),
          unit: row.unit || "un",
          unit_price: String(row.unit_price),
          currency: costingPreview.currency || project.currency,
          supplier_name: "Africa Cost DB (ACIP)",
          asset_class: row.item_type === "capex" ? row.asset_class || null : null,
          cost_center: row.cost_center || null,
        })),
      );
      toast.success(
        tri(
          locale,
          `${res.imported} itens CAPEX & OPEX importados do Cost Connect`,
          `${res.imported} CAPEX & OPEX items imported from Cost Connect`,
          `${res.imported} éléments CAPEX & OPEX importés depuis Cost Connect`,
        ),
      );
      setCostingModal(false);
      void reloadAfterMutation();
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(
              locale,
              "Erro ao importar itens Cost Connect",
              "Failed to import Cost Connect items",
              "Erreur lors de l'importation Cost Connect",
            ),
      );
    } finally {
      setCostingImporting(false);
    }
  }

  async function handleAddItem() {
    const unitPrice = parseMoneyInput(newItem.unit_price);
    const quantity = parseMoneyInput(newItem.quantity) || "1";
    const nif = newItem.supplier_nif.trim();
    if (!newItem.category.trim() || !newItem.description.trim() || !unitPrice) {
      toast.error(t("ingestion.fillRequired"));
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
        currency: newItem.currency || project.currency,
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
      unit: item.unit || "un",
      unit_price: item.unit_price,
      currency: item.currency || project.currency || "AOA",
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
        unit: editForm.unit || "un",
        unit_price: unitPrice,
        currency: editForm.currency || project.currency,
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
        tri(
          locale,
          `Fatura proforma ${result.invoice_number} gerada`,
          `Proforma invoice ${result.invoice_number} generated`,
          `Facture proforma ${result.invoice_number} générée`,
        ),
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
          ? tri(
              locale,
              `Scraping concluído: ${results.length} resultado(s)`,
              `Scraping complete: ${results.length} result(s)`,
              `Collecte terminée : ${results.length} résultat(s)`,
            )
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
        category: tri(locale, "Fornecedor (scraping)", "Supplier (scraping)", "Fournisseur (collecte)"),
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
          : tri(locale, "Erro ao obter audit trail", "Failed to fetch audit trail", "Échec du chargement de la piste d'audit"),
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
          : tri(locale, "Erro ao pré-visualizar catálogo", "Failed to preview catalogue", "Échec de l'aperçu du catalogue"),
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
        tri(
          locale,
          "Seleccione pelo menos um item com quantidade",
          "Select at least one item with quantity",
          "Sélectionnez au moins un élément avec une quantité",
        ),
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
        tri(
          locale,
          `Ingestão automática: ${result.items_count} itens, orçamento e proforma gerados`,
          `Auto ingestion: ${result.items_count} items, budget and proforma generated`,
          `Ingestion automatique : ${result.items_count} éléments, budget et proforma générés`,
        ),
      );
      void reloadAfterMutation();
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro na ingestão automática", "Auto ingestion failed", "Échec de l'ingestion automatique");
      if (message.toLowerCase().includes("já tem itens") || message.toLowerCase().includes("already has items")) {
        const ok = await confirmAction({
          message: tri(
            locale,
            "O projecto já tem itens. Substituir pelos itens da ingestão automática?",
            "This project already has items. Replace them with auto-ingestion items?",
            "Ce projet contient déjà des éléments. Les remplacer par ceux de l'ingestion automatique ?",
          ),
          danger: true,
        });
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
      id: "wbs_chat",
      label: tri(
        locale,
        "Inventariação dos OPEX e CAPEX analítica",
        "Analytical OPEX & CAPEX Inventory",
        "Inventaire Analytique OPEX & CAPEX",
      ),
    },
    {
      id: "sources",
      label: tri(locale, "Fontes", "Sources", "Sources"),
      count: scrapingJobs.length || undefined,
    },
    {
      id: "documents",
      label: tri(locale, "Documentos", "Documents", "Documents"),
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
          <Plus className="h-4 w-4" /> {tri(locale, "Adicionar item", "Add item", "Ajouter un élément")}
        </Button>
        <Button
          variant="outline"
          size="sm"
          className="border-teal-300 bg-teal-50/70 text-teal-900 hover:bg-teal-100/80"
          onClick={() => setSection("wbs_chat")}
        >
          <MessageSquare className="h-4 w-4 text-teal-700" />{" "}
          {tri(
            locale,
            "Inventariação dos OPEX e CAPEX analítica",
            "Analytical OPEX/CAPEX Chat",
            "Chat Analytique OPEX/CAPEX",
          )}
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
          Cost Connect (CAPEX + OPEX)
        </Button>
        <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()} loading={uploading}>
          <Upload className="h-4 w-4" /> {tri(locale, "Importar Excel/CSV", "Import Excel/CSV", "Importer Excel/CSV")}
        </Button>
        <Button variant="ghost" size="sm" onClick={() => void handleDownloadTemplate()}>
          <Download className="h-4 w-4" /> {tri(locale, "Modelo .xlsx", "Template .xlsx", "Modèle .xlsx")}
        </Button>
        <input
          ref={fileRef}
          type="file"
          accept=".xlsx,.xlsm,.csv"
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
          <FileSpreadsheet className="h-4 w-4" /> {tri(locale, "Gerar orçamento", "Generate budget", "Générer le budget")}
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
          <SlidersHorizontal className="h-4 w-4" /> {tri(locale, "Ingestão automática", "Auto ingestion", "Ingestion automatique")}
        </Button>
        {canEdit ? (
          <Button variant="ghost" size="sm" onClick={() => void handleOpenAudit()}>
            {tri(locale, "Trilha de auditoria", "Audit trail", "Piste d'audit")}
          </Button>
        ) : null}
        <Button variant="outline" size="sm" onClick={() => setLegalTableModal(true)}>
          <FileText className="h-4 w-4 text-teal-700" />
          {(project.country || "AO").toUpperCase() === "AO"
            ? tri(locale, "Tabela Legal (DP 207/15)", "Legal Depreciation Table (DP 207/15)", "Barème Légal (DP 207/15)")
            : tri(
                locale,
                `Tabela Legal Amortizações (${project.country || "SADC"})`,
                `Statutory Depreciation Table (${project.country || "SADC"})`,
                `Barème Légal Amortissements (${project.country || "SADC"})`,
              )}
        </Button>
      </div>
    </Card>
  ) : (
    <ProjectCallout variant="info">
      {tri(
        locale,
        "Tem acesso de visualização. A ingestão de dados é feita pelo proprietário.",
        "You have view-only access. Data ingestion is done by the project owner.",
        "Vous disposez d'un accès en lecture seule. L'ingestion des données est effectuée par le propriétaire.",
      )}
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
              {tri(
                locale,
                `Orçamento rastreável pendente de aprovação: ${pendingBudget.budget_number || pendingBudget.title}`,
                `Traceable budget pending approval: ${pendingBudget.budget_number || pendingBudget.title}`,
                `Budget traçable en attente d'approbation : ${pendingBudget.budget_number || pendingBudget.title}`,
              )}
            </p>
            <p className="text-xs text-amber-800">
              {formatMoney(pendingBudget.total_amount, pendingBudget.currency || project.currency, intlLocale)} ·{" "}
              {tri(
                locale,
                "Aprove para desbloquear relatórios institucionais e fatura pró-forma.",
                "Approve to unlock institutional reports and proforma invoice.",
                "Approuvez pour débloquer les rapports institutionnels et la facture proforma.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              size="sm"
              loading={approvingBudgetId === pendingBudget.id}
              onClick={() => void handleApprove(pendingBudget.id)}
            >
              {tri(locale, "Aprovar orçamento", "Approve budget", "Approuver le budget")}
            </Button>
            {section !== "documents" ? (
              <Button size="sm" variant="outline" onClick={() => setSection("documents")}>
                {tri(locale, "Ver em Documentos", "View in Documents", "Voir dans Documents")}
              </Button>
            ) : null}
          </div>
        </div>
      ) : null}

      {canEdit && !autoIngestionAllowed ? (
        <ProjectCallout variant="warning" title={tri(locale, "Limitação do plano", "Plan limitation", "Limite du forfait")}>
          {tri(
            locale,
            "Ingestão automática não incluída no plano Starter (50 itens scraping/mês).",
            "Automatic ingestion is not included in your plan. Starter includes 50 scraping items/month.",
            "L'ingestion automatique n'est pas incluse dans votre forfait. Starter inclut 50 articles/mois.",
          )}{" "}
          <a href="/planos" className="font-semibold text-teal-800 underline">
            {tri(locale, "Actualize em /planos", "Upgrade at /planos", "Mettre à niveau sur /planos")}
          </a>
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
                    <Plus className="h-4 w-4" /> {tri(locale, "Adicionar item", "Add item", "Ajouter un élément")}
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <ProjectScrollPanel maxHeight="max-h-[min(56vh,540px)]">
              <table className="min-w-[760px] w-full text-sm">
                <thead className="sticky top-0 bg-zinc-50 text-left text-xs uppercase text-zinc-500">
                  <tr>
                    <th className="p-2">{tri(locale, "Tipo", "Type", "Type")}</th>
                    <th className="p-2">{t("ingestion.category")}</th>
                    <th className="p-2">{t("ingestion.description")}</th>
                    <th className="p-2">{t("ingestion.quantity")}</th>
                    <th className="p-2">{t("ingestion.unitPrice")}</th>
                    <th className="p-2">Total</th>
                    <th className="p-2">{tri(locale, "Fornecedor", "Supplier", "Fournisseur")}</th>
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
                              const ccLbl = ccObj ? tri(locale, ccObj.pt, ccObj.en, ccObj.fr) : ccCode;
                              return (
                                <span className="inline-block rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-700">
                                  {ccLbl}
                                </span>
                              );
                            })() : null}
                            {typeof (item.metadata as Record<string, unknown> | undefined)?.asset_class === "string" ? (() => {
                              const acCode = String((item.metadata as Record<string, unknown>).asset_class);
                              const acObj = LEGAL_ASSET_CLASS_OPTIONS.find((a) => a.code === acCode);
                              const acLbl = acObj ? tri(locale, acObj.pt, acObj.en, acObj.fr) : acCode;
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
                description={tri(
                  locale,
                  "Catálogo setorial → preços de mercado → orçamento + proforma",
                  "Sector catalogue → market prices → budget + proforma",
                  "Catalogue sectoriel → prix du marché → budget + proforma",
                )}
              />
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  onClick={() => void handlePreviewAuto()}
                  loading={autoRunning}
                  disabled={!autoIngestionAllowed}
                >
                  <SlidersHorizontal className="h-4 w-4" />{" "}
                  {tri(locale, "Ver catálogo", "View catalogue", "Voir le catalogue")}
                </Button>
                {transparency ? (
                  <Button variant="outline" size="sm" onClick={() => setTransparency({ ...transparency })}>
                    {tri(locale, "Doc. transparência", "Transparency doc", "Doc. transparence")}
                  </Button>
                ) : null}
              </div>
            </Card>
          ) : null}

          <IngestionScrapingCard
            canEdit={canEdit}
            scrapeQuery={scrapeQuery}
            setScrapeQuery={setScrapeQuery}
            selectedSource={selectedSource}
            setSelectedSource={setSelectedSource}
            scrapingSources={scrapingSources}
            scraping={scraping}
            scrapingAllowed={scrapingAllowed}
            onStartScraping={() => void handleStartScraping()}
            scrapingJobs={scrapingJobs}
            onOpenJob={(id) => void openJob(id)}
          />
        </div>
      ) : null}

      {section === "documents" ? (
        <IngestionDocumentsSection
          project={project}
          budgets={budgets}
          proformas={proformas}
          canEdit={canEdit}
          locale={locale}
          intlLocale={intlLocale}
          approvingBudgetId={approvingBudgetId}
          generatingProformaId={generatingProformaId}
          t={t}
          fmtMoney={fmtMoney}
          budgetStatusLabel={budgetStatusLabel}
          onSelectQrBudget={setQrBudget}
          onSelectQrProforma={setQrProforma}
          onGenerateProforma={(id) => void handleGenerateProforma(id)}
          onApproveBudget={(id) => void handleApprove(id)}
        />
      ) : null}

      {section === "insights" ? (
        <IngestionInsightsSection
          project={project}
          canEdit={canEdit}
          locale={locale}
          generatingInsights={generatingInsights}
          t={t}
          onGenerateInsights={() => void handleGenerateInsights()}
        />
      ) : null}

      {section === "wbs_chat" ? (
        <WbsAnalyticChatPanel
          project={project}
          canEdit={canEdit}
          existingCostItemsCount={items.length}
          onCommitted={async () => {
            await reloadAfterMutation();
            setSection("items");
          }}
        />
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
          <Input
            label={tri(locale, "Unidade", "Unit", "Unité")}
            placeholder={tri(locale, "un / kg / L / mês", "un / kg / L / mo", "u / kg / L / mois")}
            value={editForm.unit}
            onChange={(e) => setEditForm((p) => ({ ...p, unit: e.target.value }))}
          />
          <MoneyInput
            label={t("ingestion.unitPrice")}
            value={editForm.unit_price}
            onValueChange={(raw) => setEditForm((p) => ({ ...p, unit_price: raw }))}
          />
          <Select
            label={tri(locale, "Moeda (câmbio auto.)", "Input Currency (auto-FX)", "Devise (change auto.)")}
            value={editForm.currency}
            onChange={(e) => setEditForm((p) => ({ ...p, currency: e.target.value }))}
          >
            <option value={project.currency}>{project.currency}</option>
            {["AOA", "USD", "EUR", "ZAR", "MZN", "NGN", "KES", "BWP", "NAD", "ZMW"]
              .filter((c) => c !== project.currency)
              .map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
          </Select>
          <Select
            label={tri(locale, "Centro de Custos (Analítica)", "Cost Center (Analytical)", "Centre de Coûts (Analytique)")}
            value={editForm.cost_center}
            onChange={(e) => setEditForm((p) => ({ ...p, cost_center: e.target.value }))}
          >
            <option value="">{tri(locale, "Automático por categoria", "Auto-classify by category", "Automatique par catégorie")}</option>
            {COST_CENTER_OPTIONS.map((cc) => (
              <option key={cc.code} value={cc.code}>
                {tri(locale, cc.pt, cc.en, cc.fr)}
              </option>
            ))}
          </Select>
          {editItem?.item_type === "capex" ? (
            <Select
              label={
                (project.country || "AO").toUpperCase() === "AO"
                  ? tri(locale, "Classe Legal Amortização (DP 207/15)", "Statutory Asset Class (DP 207/15)", "Classe Légale Amortissement (DP 207/15)")
                  : tri(
                      locale,
                      `Classe Legal Amortização (${project.country || "SADC"})`,
                      `Statutory Asset Class (${project.country || "SADC"} / IAS 16)`,
                      `Classe Légale Amortissement (${project.country || "SADC"} / IAS 16)`,
                    )
              }
              value={editForm.asset_class}
              onChange={(e) => setEditForm((p) => ({ ...p, asset_class: e.target.value }))}
            >
              <option value="">{tri(locale, "Automático por activo", "Auto-infer from asset", "Automatique par actif")}</option>
              {LEGAL_ASSET_CLASS_OPTIONS.map((ac) => (
                <option key={ac.code} value={ac.code}>
                  {tri(locale, ac.pt, ac.en, ac.fr)}
                </option>
              ))}
            </Select>
          ) : null}
        </div>
      </Modal>

      <IngestionAddItemModal
        open={addModal}
        onClose={() => {
          setAddModal(false);
          resetAddForm();
        }}
        onAddItem={() => void handleAddItem()}
        project={project}
        fmtMoney={fmtMoney}
        newItem={newItem}
        setNewItem={setNewItem}
        costDbItems={costDbItems}
        costDbLoading={costDbLoading}
        costDbSearch={costDbSearch}
        setCostDbSearch={setCostDbSearch}
        onApplyCostDbSelection={applyCostDbSelection}
        opexGroupTemplates={opexGroupTemplates}
        supplierInfo={supplierInfo}
        setSupplierInfo={setSupplierInfo}
        lookingUpNif={lookingUpNif}
        onLookupSupplierNif={() => void handleLookupSupplierNif()}
      />

      <IngestionCostingModal
        open={costingModal}
        onClose={() => setCostingModal(false)}
        project={project}
        fmtMoney={fmtMoney}
        costingType={costingType}
        setCostingType={setCostingType}
        costingArea={costingArea}
        setCostingArea={setCostingArea}
        costingEmployees={costingEmployees}
        setCostingEmployees={setCostingEmployees}
        costingLoading={costingLoading}
        costingImporting={costingImporting}
        costingPreview={costingPreview}
        onPreviewCosting={() => void handlePreviewConnectCosting()}
        onImportCosting={() => void handleImportConnectCosting()}
      />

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

      <IngestionSecondaryModals
        project={project}
        locale={locale}
        intlLocale={intlLocale}
        canEdit={canEdit}
        t={t}
        fmtMoney={fmtMoney}
        qrBudget={qrBudget}
        onCloseQrBudget={() => setQrBudget(null)}
        qrProforma={qrProforma}
        onCloseQrProforma={() => setQrProforma(null)}
        jobModal={jobModal}
        onCloseJobModal={() => setJobModal(null)}
        selectingId={selectingId}
        onSelectResult={(res) => void handleSelectResult(res)}
        auditModal={auditModal}
        onCloseAuditModal={() => setAuditModal(false)}
        auditEntries={auditEntries}
        transparency={transparency}
        onCloseTransparency={() => setTransparency(null)}
        legalTableModal={legalTableModal}
        onCloseLegalTable={() => setLegalTableModal(false)}
      />
      {confirmModalElement}
    </div>
  );
}
