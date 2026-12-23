"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  ArrowRight,
  Building2,
  Calculator,
  Copy,
  Download,
  FileSpreadsheet,
  KeyRound,
  Landmark,
  Network,
  Plus,
  RefreshCw,
  Send,
  ShieldAlert,
  Trash2,
  TrendingUp,
  Upload,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { ContabilizaErpHubTab } from "@/features/connect/components/contabiliza-erp-hub-tab";
import { tri } from "@/i18n/tri";
import { connectApi } from "@/lib/api/connect-api";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { Project } from "@/lib/types/project";
import type {
  ConnectApiKeyItem,
  ConnectCompanyFinancialsResponse,
  PriceHistoryResponse,
  PricesQueryResponse,
  ProjectCostingResponse,
  VmicoBenchmarkListResponse,
  VmicoBudgetTemplateItem,
  VmicoDynamicBudgetResponse,
  VmicoErpImportResponse,
  VmicoErpInvoiceRecord,
  VmicoPriceBenchmark,
  VmicoPriceForecastResponse,
  VmicoSalesForecastResponse,
  VmicoSectorIndicesResponse,
} from "@/lib/types/connect";
import type { IpoMandate } from "@/lib/types/ipo";

type ConnectTab = "standardizer" | "cost_db" | "costing" | "gateway" | "vmico" | "contabiliza";

const COUNTRIES = [
  { code: "AO", pt: "Angola (AOA)", en: "Angola (AOA)", fr: "Angola (AOA)" },
  { code: "ZA", pt: "África do Sul (ZAR)", en: "South Africa (ZAR)", fr: "Afrique du Sud (ZAR)" },
  { code: "MZ", pt: "Moçambique (MZN)", en: "Mozambique (MZN)", fr: "Mozambique (MZN)" },
  { code: "NA", pt: "Namíbia (NAD)", en: "Namibia (NAD)", fr: "Namibie (NAD)" },
  { code: "BW", pt: "Botswana (BWP)", en: "Botswana (BWP)", fr: "Botswana (BWP)" },
  { code: "ZM", pt: "Zâmbia (ZMW)", en: "Zambia (ZMW)", fr: "Zambie (ZMW)" },
  { code: "NG", pt: "Nigéria (NGN)", en: "Nigeria (NGN)", fr: "Nigeria (NGN)" },
  { code: "CV", pt: "Cabo Verde (CVE)", en: "Cape Verde (CVE)", fr: "Cap-Vert (CVE)" },
];

export default function ConnectPage() {
  const { locale, intlLocale } = useI18n();

  const [tab, setTab] = useState<ConnectTab>("standardizer");
  const [loading, setLoading] = useState(true);

  // Connect Standardizer State
  const [connectData, setConnectData] = useState<ConnectCompanyFinancialsResponse | null>(null);
  const [erpSystem, setErpSystem] = useState("primavera");
  const [erpCompany, setErpCompany] = useState("Empresa Industrial Angola SA");
  const [erpPeriod, setErpPeriod] = useState("2025");
  const [erpCurrency, setErpCurrency] = useState("AOA");
  const [uploadingErp, setUploadingErp] = useState(false);
  const erpFileRef = useRef<HTMLInputElement | null>(null);

  const [bankCode, setBankCode] = useState("bai");
  const [bankAccount, setBankAccount] = useState("AO06 0040 0000 1234 5678 9012 3");
  const [uploadingBank, setUploadingBank] = useState(false);
  const bankFileRef = useRef<HTMLInputElement | null>(null);

  // Apply Connect to IPO modal
  const [showIpoModal, setShowIpoModal] = useState(false);
  const [mandates, setMandates] = useState<IpoMandate[]>([]);
  const [targetMandateId, setTargetMandateId] = useState("");
  const [selectedFeedId, setSelectedFeedId] = useState<string | undefined>(undefined);
  const [applyingIpo, setApplyingIpo] = useState(false);

  // Cost DB State
  const [costCountry, setCostCountry] = useState("AO");
  const [costProvince, setCostProvince] = useState("ALL");
  const [costCategory, setCostCategory] = useState("all");
  const [costCurrency, setCostCurrency] = useState("AOA");
  const [costSearch, setCostSearch] = useState("");
  const [pricesData, setPricesData] = useState<PricesQueryResponse | null>(null);
  const [selectedProduct, setSelectedProduct] = useState("cimento_50kg");
  const [priceHistory, setPriceHistory] = useState<PriceHistoryResponse | null>(null);
  const [showContributeModal, setShowContributeModal] = useState(false);
  const [newPxVal, setNewPxVal] = useState("6100");
  const [newPxSupplier, setNewPxSupplier] = useState("");
  const [newPxProv, setNewPxProv] = useState("Luanda");
  const [savingPrice, setSavingPrice] = useState(false);

  // Costing & Dynamic Budget Generator State
  const [cType, setCType] = useState("water_factory");
  const [cCapacity, setCCapacity] = useState("10000");
  const [cCountry, setCCountry] = useState("AO");
  const [cProvince, setCProvince] = useState("Huambo");
  const [cArea, setCArea] = useState("2500");
  const [cEmployees, setCEmployees] = useState("45");
  const [cCurrency, setCCurrency] = useState("AOA");
  const [costingResult, setCostingResult] = useState<ProjectCostingResponse | null>(null);
  const [estimatingCost, setEstimatingCost] = useState(false);
  const [budgetTemplates, setBudgetTemplates] = useState<VmicoBudgetTemplateItem[]>([]);
  const [dynamicBudget, setDynamicBudget] = useState<VmicoDynamicBudgetResponse | null>(null);
  const [generatingDynamic, setGeneratingDynamic] = useState(false);
  const [userProjects, setUserProjects] = useState<Project[]>([]);
  const [injectProjectId, setInjectProjectId] = useState("");
  const [injectingBudget, setInjectingBudget] = useState(false);

  // API Gateway Keys State
  const [apiKeys, setApiKeys] = useState<ConnectApiKeyItem[]>([]);
  const [newKeyName, setNewKeyName] = useState("");
  const [plainKeyOnce, setPlainKeyOnce] = useState<string | null>(null);
  const [creatingKey, setCreatingKey] = useState(false);

  // V-MICO Benchmark & ERP Invoices State
  const [bmQuery, setBmQuery] = useState("cimento_50kg");
  const [debouncedBmQuery, setDebouncedBmQuery] = useState("cimento_50kg");
  useEffect(() => {
    const t = setTimeout(() => setDebouncedBmQuery(bmQuery), 350);
    return () => clearTimeout(t);
  }, [bmQuery]);
  const [bmDetail, setBmDetail] = useState<VmicoPriceBenchmark | null>(null);
  const [bmAnchorList, setBmAnchorList] = useState<VmicoPriceBenchmark[]>([]);
  const [erpInvoices, setErpInvoices] = useState<VmicoErpInvoiceRecord[]>([]);
  const [sectorIndices, setSectorIndices] = useState<VmicoSectorIndicesResponse | null>(null);
  const [priceForecast, setPriceForecast] = useState<VmicoPriceForecastResponse | null>(null);
  const [salesForecast, setSalesForecast] = useState<VmicoSalesForecastResponse | null>(null);
  const [salesVolume, setSalesVolume] = useState("15000");
  const [loadingSales, setLoadingSales] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);
  const [syncingExternal, setSyncingExternal] = useState(false);
  const [importingInvoice, setImportingInvoice] = useState(false);
  const [lastInvoiceResult, setLastInvoiceResult] = useState<VmicoErpImportResponse | null>(null);
  const [invNumber, setInvNumber] = useState("FA-2026-101");
  const [invSupplier, setInvSupplier] = useState("Armazém Construção Luanda");
  const [invLinesJson, setInvLinesJson] = useState(
    JSON.stringify(
      [
        { description: "Cimento Portland 50kg", quantity: 120, unit_price: 6200 },
        { description: "Cimento CEM II", quantity: 80, unit_price: 6350 },
        { description: "Varão de aço nervurado", quantity: 4, unit_price: 890000 },
        { description: "Gasoleo Rodoviario", quantity: 500, unit_price: 305 },
      ],
      null,
      2,
    ),
  );

  const loadVmicoBenchmarks = useCallback(async () => {
    try {
      const targetItem = debouncedBmQuery || selectedProduct;
      const [detailRes, listRes, invRes, idxRes, fcRes] = await Promise.all([
        connectApi.getPriceBenchmark({
          item: targetItem,
          country: costCountry,
          city: costProvince,
          currency: costCurrency,
        }),
        connectApi.getPriceBenchmark({
          country: costCountry,
          city: costProvince,
          currency: costCurrency,
        }),
        connectApi.listErpInvoices(),
        connectApi.getSectorIndices({ country: costCountry, currency: costCurrency }),
        connectApi.getPriceForecast({
          item: targetItem,
          country: costCountry,
          city: costProvince,
          months: 6,
          currency: costCurrency,
        }),
      ]);
      if (!("items" in detailRes)) {
        setBmDetail(detailRes);
      }
      if ("items" in listRes) {
        setBmAnchorList((listRes as VmicoBenchmarkListResponse).items ?? []);
      }
      setErpInvoices(invRes.items ?? []);
      setSectorIndices(idxRes);
      setPriceForecast(fcRes);
    } catch {
      // Silencioso no boot caso termo natural ainda esteja a ser digitado
    }
  }, [debouncedBmQuery, selectedProduct, costCountry, costProvince, costCurrency]);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [cf, pr, hist, keys, tplRes, projRes] = await Promise.all([
        connectApi.getCompanyFinancials(),
        connectApi.getPrices({ country: costCountry, province: costProvince, category: costCategory, currency: costCurrency }),
        connectApi.getPriceHistory({ product: selectedProduct, country: costCountry, province: costProvince, currency: costCurrency }),
        connectApi.listApiKeys(),
        connectApi.listBudgetTemplates().catch(() => ({ items: [], total: 0 })),
        projectsApi.list({ limit: 50 }).catch(() => ({ items: [] as Project[] })),
      ]);
      setConnectData(cf);
      setPricesData(pr);
      setPriceHistory(hist);
      setApiKeys(keys.items ?? []);
      setBudgetTemplates(tplRes.items ?? []);
      const projItems = projRes.items ?? [];
      setUserProjects(projItems);
      if (projItems.length > 0 && !injectProjectId) {
        setInjectProjectId(projItems[0].id);
      }
      await loadVmicoBenchmarks();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar ViabilizA+ Connect", "Error loading ViabilizA+ Connect", "Erreur lors du chargement de ViabilizA+ Connect"),
      );
    } finally {
      setLoading(false);
    }
  }, [costCountry, costProvince, costCategory, costCurrency, selectedProduct, loadVmicoBenchmarks, locale]);

  useEffect(() => {
    void loadInitial();
  }, [loadInitial]);

  async function handleErpUpload(file: File | undefined) {
    if (!file) return;
    setUploadingErp(true);
    try {
      const res = await connectApi.standardizeErpFile({
        file,
        source_system: erpSystem,
        company_name: erpCompany,
        period_label: erpPeriod,
        currency: erpCurrency,
      });
      toast.success(
        tri(
          locale,
          `Dados ${erpSystem.toUpperCase()} normalizados (${res.canonical.mapping_confidence_pct}% confiança)`,
          `${erpSystem.toUpperCase()} data normalized (${res.canonical.mapping_confidence_pct}% confidence)`,
          `Données ${erpSystem.toUpperCase()} normalisées (${res.canonical.mapping_confidence_pct}% confiance)`,
        ),
      );
      const cf = await connectApi.getCompanyFinancials();
      setConnectData(cf);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Falha na normalização ERP", "ERP normalization failed", "Échec de la normalisation ERP"),
      );
    } finally {
      setUploadingErp(false);
      if (erpFileRef.current) erpFileRef.current.value = "";
    }
  }

  async function handleQuickDemoErp() {
    setUploadingErp(true);
    try {
      const res = await connectApi.standardizeErpJson({
        source_system: erpSystem,
        company_name: erpCompany,
        period_label: erpPeriod,
        currency: erpCurrency,
        payload: {
          "Volume de Negocios": 185_000_000,
          "CMVMC": 98_000_000,
          "FSE": 34_000_000,
          "Resultado Liquido": 31_200_000,
          "Activo Total": 265_000_000,
          "Passivo Total": 112_000_000,
        },
      });
      toast.success(
        tri(
          locale,
          `Exemplo ${res.canonical.source_system.toUpperCase()} normalizado para Schema Canónico`,
          `Sample ${res.canonical.source_system.toUpperCase()} normalized to Canonical Schema`,
          `Exemple ${res.canonical.source_system.toUpperCase()} normalisé vers le Schéma Canonique`,
        ),
      );
      setConnectData(await connectApi.getCompanyFinancials());
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro na normalização", "Normalization error", "Erreur de normalisation"));
    } finally {
      setUploadingErp(false);
    }
  }

  async function handleBankUpload(file: File | undefined) {
    if (!file) return;
    setUploadingBank(true);
    try {
      const res = await connectApi.standardizeBankingFile({
        file,
        bank_code: bankCode,
        account_number: bankAccount,
        currency: erpCurrency,
      });
      toast.success(
        tri(
          locale,
          `Extracto ${bankCode.toUpperCase()} normalizado (${res.canonical.transactionsCount} movimentos)`,
          `${bankCode.toUpperCase()} statement normalized (${res.canonical.transactionsCount} transactions)`,
          `Relevé ${bankCode.toUpperCase()} normalisé (${res.canonical.transactionsCount} opérations)`,
        ),
      );
      setConnectData(await connectApi.getCompanyFinancials());
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Falha na normalização bancária", "Banking normalization failed", "Échec de la normalisation bancaire"),
      );
    } finally {
      setUploadingBank(false);
      if (bankFileRef.current) bankFileRef.current.value = "";
    }
  }

  async function openApplyIpo(feedId?: string) {
    setSelectedFeedId(feedId);
    try {
      const res = await ipoApi.listMandates();
      if (!res.has_access || !res.items.length) {
        toast.info(
          res.has_access
            ? tri(locale, "Crie primeiro um mandato em /ipo para importar estes dados.", "Create a mandate in /ipo first to import this data.", "Créez d'abord un mandat dans /ipo pour importer ces données.")
            : tri(locale, "A injecção em mandatos IPO requer o módulo IPO Advisory / Enterprise.", "Injection into IPO mandates requires the IPO Advisory / Enterprise module.", "L'injection dans les mandats IPO requiert le module IPO Advisory / Enterprise."),
        );
        return;
      }
      setMandates(res.items);
      setTargetMandateId(res.items[0].id);
      setShowIpoModal(true);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao carregar mandatos IPO", "Error loading IPO mandates", "Erreur lors du chargement des mandats IPO"));
    }
  }

  async function handleApplyIpo() {
    if (!targetMandateId) return;
    setApplyingIpo(true);
    try {
      const res = await connectApi.applyFeedToIpo(targetMandateId, selectedFeedId);
      toast.success(
        tri(
          locale,
          `Exercício ${res.imported_period} (${res.source_system}) injectado em ${res.mandate.company_name}`,
          `Fiscal year ${res.imported_period} (${res.source_system}) injected into ${res.mandate.company_name}`,
          `Exercice ${res.imported_period} (${res.source_system}) injecté dans ${res.mandate.company_name}`,
        ),
      );
      setShowIpoModal(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao aplicar no IPO", "Error applying to IPO", "Erreur lors de l'application à l'IPO"));
    } finally {
      setApplyingIpo(false);
    }
  }

  async function handleEstimateCosting() {
    setEstimatingCost(true);
    try {
      const res = await connectApi.estimateCosting({
        projectType: cType === "water_factory" ? "factory" : cType,
        country: cCountry,
        province: cProvince,
        area: parseFloat(cArea) || 2000,
        employees: parseInt(cEmployees, 10) || 40,
        currency: cCurrency,
      });
      setCostingResult(res);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao calcular orçamento paramétrico", "Error computing parametric costing", "Erreur lors du calcul du chiffrage paramétrique"),
      );
    } finally {
      setEstimatingCost(false);
    }
  }

  async function handleGenerateDynamicBudget(injectToProject = false) {
    if (injectToProject && !injectProjectId) {
      toast.error(tri(locale, "Seleccione um projecto de destino primeiro.", "Select a target project first.", "Sélectionnez d'abord un projet cible."));
      return;
    }
    if (injectToProject) {
      setInjectingBudget(true);
    } else {
      setGeneratingDynamic(true);
    }
    try {
      const res = await connectApi.generateDynamicBudget({
        project_type: cType,
        country: cCountry,
        province: cProvince,
        capacity: parseFloat(cCapacity) || 10000,
        area: parseFloat(cArea) || 2000,
        employees: parseInt(cEmployees, 10) || 40,
        currency: cCurrency,
        project_id: injectToProject ? injectProjectId : undefined,
      });
      setDynamicBudget(res);
      if (injectToProject && res.injected_to_project) {
        toast.success(
          tri(
            locale,
            `Orçamento V-MICO injectado: ${res.injected_to_project.created} itens adicionados ao projecto (${res.injected_to_project.skipped_duplicates} duplicados ignorados).`,
            `V-MICO budget injected: ${res.injected_to_project.created} items added to project (${res.injected_to_project.skipped_duplicates} duplicates skipped).`,
            `Budget V-MICO injecté : ${res.injected_to_project.created} lignes ajoutées au projet (${res.injected_to_project.skipped_duplicates} doublons ignorés).`,
          ),
        );
      } else {
        toast.success(
          tri(
            locale,
            `Orçamento V-MICO gerado por fórmulas (${res.capex_items.length} CAPEX · ${res.opex_items.length} OPEX).`,
            `V-MICO formula budget generated (${res.capex_items.length} CAPEX · ${res.opex_items.length} OPEX).`,
            `Budget V-MICO généré par formules (${res.capex_items.length} CAPEX · ${res.opex_items.length} OPEX).`,
          ),
        );
      }
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro no gerador dinâmico V-MICO", "V-MICO dynamic generator error", "Erreur du générateur dynamique V-MICO"),
      );
    } finally {
      setGeneratingDynamic(false);
      setInjectingBudget(false);
    }
  }

  async function handleContributePrice() {
    setSavingPrice(true);
    try {
      await connectApi.contributePrice({
        product_code: selectedProduct,
        country_code: costCountry,
        province: newPxProv,
        supplier_name: newPxSupplier || tri(locale, "Fornecedor Local Verificado", "Verified Local Supplier", "Fournisseur Local Vérifié"),
        price: parseFloat(newPxVal) || 0,
        currency: costCurrency,
      });
      toast.success(
        tri(
          locale,
          "Preço registado e histórico mensal actualizado na Cost DB",
          "Price logged and monthly history updated in Cost DB",
          "Prix enregistré et historique mensuel mis à jour dans Cost DB",
        ),
      );
      setShowContributeModal(false);
      await loadInitial();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao registar preço", "Error logging price", "Erreur lors de l'enregistrement du prix"));
    } finally {
      setSavingPrice(false);
    }
  }

  async function handleCreateApiKey() {
    if (!newKeyName.trim()) return;
    setCreatingKey(true);
    try {
      const res = await connectApi.createApiKey(newKeyName.trim());
      setPlainKeyOnce(res.plain_secret_once);
      setNewKeyName("");
      setApiKeys((prev) => [res.api_key, ...prev]);
      toast.success(tri(locale, "Chave API criada! Copie o segredo agora.", "API key created! Copy the secret now.", "Clé API créée ! Copiez le secret maintenant."));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao gerar chave API", "Error creating API key", "Erreur lors de la création de la clé API"));
    } finally {
      setCreatingKey(false);
    }
  }

  async function handleRevokeKey(id: string) {
    try {
      await connectApi.revokeApiKey(id);
      setApiKeys((prev) => prev.map((k) => (k.id === id ? { ...k, is_active: false } : k)));
      toast.success(tri(locale, "Chave revogada", "Key revoked", "Clé révoquée"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao revogar chave", "Error revoking key", "Erreur lors de la révocation de la clé"));
    }
  }

  async function handleSimulateSalesForecast() {
    setLoadingSales(true);
    try {
      const res = await connectApi.getSalesForecast({
        product: bmDetail?.product_code || bmQuery || "cimento_50kg",
        country: costCountry,
        province: costProvince === "ALL" ? undefined : costProvince,
        base_monthly_volume: parseFloat(salesVolume) || 10000,
        months: 12,
        currency: costCurrency,
      });
      setSalesForecast(res);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro na previsão de vendas V-MICO", "V-MICO sales forecast error", "Erreur de prévision des ventes V-MICO"),
      );
    } finally {
      setLoadingSales(false);
    }
  }

  async function handleExportVmicoPdf() {
    setExportingPdf(true);
    try {
      const { blob, filename } = await connectApi.exportVmicoPdf({
        item: bmDetail?.product_code || bmQuery || "cimento_50kg",
        country: costCountry,
        city: costProvince,
        currency: costCurrency,
        months: 6,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(tri(locale, "Relatório PDF V-MICO exportado com sucesso", "V-MICO PDF report exported", "Rapport PDF V-MICO exporté avec succès"));
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao gerar relatório PDF V-MICO", "Error generating V-MICO PDF report", "Erreur lors de la génération du PDF V-MICO"),
      );
    } finally {
      setExportingPdf(false);
    }
  }

  async function handleSyncExternalBenchmarks() {
    setSyncingExternal(true);
    try {
      const res = await connectApi.syncExternalBenchmarks({
        country: costCountry,
        city: costProvince === "ALL" ? "Luanda" : costProvince,
      });
      toast.success(
        tri(
          locale,
          `World Bank ICP sincronizado (${res.icp.synced_countries} países)${res.numbeo.configured ? ` · Numbeo (${res.numbeo.synced_items} itens)` : " · Numbeo em modo cidade"}.`,
          `World Bank ICP synced (${res.icp.synced_countries} countries)${res.numbeo.configured ? ` · Numbeo (${res.numbeo.synced_items} items)` : " · Numbeo city mode"}.`,
          `PCI Banque Mondiale synchronisé (${res.icp.synced_countries} pays)${res.numbeo.configured ? ` · Numbeo (${res.numbeo.synced_items} articles)` : " · Numbeo en mode ville"}.`,
        ),
      );
      await loadVmicoBenchmarks();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao sincronizar ICP Banco Mundial", "Error syncing World Bank ICP", "Erreur lors de la synchronisation PCI Banque Mondiale"),
      );
    } finally {
      setSyncingExternal(false);
    }
  }

  async function handleImportErpInvoice() {
    setImportingInvoice(true);
    try {
      const parsedItems = JSON.parse(invLinesJson) as Array<{
        description: string;
        sku?: string;
        quantity: number;
        unit?: string;
        unit_price: number;
      }>;
      const res = await connectApi.importErpInvoice({
        company_name: erpCompany,
        source_system: erpSystem,
        invoice_number: invNumber.trim() || `FA-${Date.now()}`,
        supplier: invSupplier.trim() || tri(locale, "Fornecedor ERP", "ERP Supplier", "Fournisseur ERP"),
        country: costCountry,
        province: costProvince === "ALL" ? "Luanda" : costProvince,
        currency: costCurrency,
        items: parsedItems,
      });
      setLastInvoiceResult(res);
      toast.success(
        tri(
          locale,
          `Fatura ${res.invoice_number} processada: ${res.mapped_lines}/${res.total_lines} linhas mapeadas (${res.outliers_flagged} outliers filtrados).`,
          `Invoice ${res.invoice_number} processed: ${res.mapped_lines}/${res.total_lines} lines mapped (${res.outliers_flagged} outliers flagged).`,
          `Facture ${res.invoice_number} traitée : ${res.mapped_lines}/${res.total_lines} lignes mappées (${res.outliers_flagged} valeurs aberrantes filtrées).`,
        ),
      );
      await loadVmicoBenchmarks();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Verifique o JSON das linhas ou a migração 058.", "Check the invoice lines JSON or migration 058.", "Vérifiez le JSON des lignes ou la migration 058."),
      );
    } finally {
      setImportingInvoice(false);
    }
  }

  const availableProvinces = useMemo(() => {
    const list = (pricesData?.provinces ?? []).filter((p) => p.country === costCountry).map((p) => p.province);
    return Array.from(new Set(list));
  }, [pricesData?.provinces, costCountry]);

  if (loading && !pricesData) return <PageLoader />;

  const latestErp = connectData?.latest_financials;
  const latestBank = connectData?.latest_banking;

  return (
    <div className="space-y-5">
      {/* Header Banner */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-br from-[#07163E] via-[#0B2265] to-[#0F3460] p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <Network className="h-5 w-5 text-amber-400" />
              <h1 className="text-xl font-bold tracking-tight">ViabilizA+ Connect & Africa Cost Intelligence</h1>
              <Badge variant="warning">Middleware · Cost DB · API Gateway</Badge>
            </div>
            <p className="max-w-3xl text-xs text-slate-200">
              {tri(
                locale,
                "Camada intermédia que normaliza SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks, SAF-T AO e extractos bancários (BAI, BFA, Standard Bank) para um único padrão interno — alimentada pela base histórica de custos multi-província Africa Cost DB.",
                "Normalize multi-ERP data (SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks, SAF-T AO) and bank feeds into one canonical format, query live African market cost intelligence across provinces, and estimate full project CAPEX via API.",
                "Couche intermédiaire qui normalise SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks, SAF-T AO et relevés bancaires (BAI, BFA, Standard Bank) vers un format canonique unique, alimenté par Africa Cost DB.",
              )}
            </p>
          </div>
          <div className="flex gap-2">
            <Link href="/mercados">
              <Button size="sm" variant="secondary" className="bg-white/15 text-white hover:bg-white/25">
                {tri(locale, "Abrir Markets & AEO", "Open Markets & AEO", "Ouvrir Markets & AEO")}
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Main Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(
          [
            ["standardizer", tri(locale, "1. Connect Data Standardizer (ERP & Bancos)", "1. Connect Data Standardizer (ERP & Banks)", "1. Connect Data Standardizer (ERP & Banques)")],
            ["cost_db", tri(locale, "2. Africa Cost Intelligence DB (Preços & Histórico)", "2. Africa Cost Intelligence DB (Prices & History)", "2. Africa Cost Intelligence DB (Prix & Historique)")],
            ["costing", tri(locale, "3. Orçamentador Paramétrico (/project/costing)", "3. Parametric Costing (/project/costing)", "3. Chiffrage Paramétrique (/project/costing)")],
            ["gateway", tri(locale, "4. API Gateway & Chaves B2B", "4. API Gateway & B2B Keys", "4. API Gateway & Clés B2B")],
            ["vmico", tri(locale, "5. Observatório V-MICO (Benchmarks & Faturas ERP)", "5. V-MICO Observatory (Benchmarks & ERP Invoices)", "5. Observatoire V-MICO (Benchmarks & Factures ERP)")],
            ["contabiliza", tri(locale, "6. Contabiliza ERP Hub (Sync & APD)", "6. Contabiliza ERP Hub (Sync & APD)", "6. Contabiliza ERP Hub (Sync & APD)")],
          ] as const
        ).map(([k, lbl]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              tab === k ? "bg-[#0B2265] text-white shadow-sm" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            {lbl}
          </button>
        ))}
      </div>

      {/* TAB 6: CONTABILIZA ERP HUB */}
      {tab === "contabiliza" ? <ContabilizaErpHubTab /> : null}

      {/* TAB 1: ERP & BANKING DATA STANDARDIZER */}
      {tab === "standardizer" ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            {/* ERP Connector Card */}
            <Card variant="panel" className="space-y-3">
              <CardHeader
                eyebrow="ERP Connector Service"
                title={tri(locale, "Normalizador Multi-ERP & SAF-T AO (XML / Excel / CSV)", "Multi-ERP & SAF-T AO Normalizer (XML / Excel / CSV)", "Normaliseur Multi-ERP & SAF-T AO (XML / Excel / CSV)")}
                description="SAP · Primavera · Sage · Dynamics · Odoo · QuickBooks · Oracle · SAF-T AO"
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div className="flex flex-col gap-1 text-xs">
                  <label className="font-semibold text-slate-700">{tri(locale, "Sistema ERP de Origem", "Source ERP System", "Système ERP Source")}</label>
                  <select
                    value={erpSystem}
                    onChange={(e) => setErpSystem(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  >
                    <option value="primavera">Primavera ERP (Cegid)</option>
                    <option value="sap">SAP S/4HANA / Business One</option>
                    <option value="sage">Sage / PGC Angola</option>
                    <option value="saft_ao">SAF-T AO (XML AGT)</option>
                    <option value="odoo">Odoo</option>
                    <option value="dynamics">Microsoft Dynamics 365</option>
                    <option value="quickbooks">QuickBooks</option>
                    <option value="oracle">Oracle NetSuite</option>
                  </select>
                </div>
                <Input label={tri(locale, "Empresa", "Company", "Entreprise")} value={erpCompany} onChange={(e) => setErpCompany(e.target.value)} />
                <Input label={tri(locale, "Período (Ano / AAAA-MM)", "Period (Year / YYYY-MM)", "Période (Année / AAAA-MM)")} value={erpPeriod} onChange={(e) => setErpPeriod(e.target.value)} />
                <Input label={tri(locale, "Moeda", "Currency", "Devise")} value={erpCurrency} onChange={(e) => setErpCurrency(e.target.value)} />
              </div>
              <input
                ref={erpFileRef}
                type="file"
                accept=".xml,.csv,.xlsx,.xlsm,.json"
                className="hidden"
                onChange={(e) => void handleErpUpload(e.target.files?.[0])}
              />
              <div className="flex flex-wrap gap-2 pt-1">
                <Button size="sm" loading={uploadingErp} onClick={() => erpFileRef.current?.click()}>
                  <Upload className="h-3.5 w-3.5" /> {tri(locale, "Importar Balancete / SAF-T AO", "Import Trial Balance / SAF-T AO", "Importer Balance / SAF-T AO")}
                </Button>
                <Button size="sm" variant="outline" loading={uploadingErp} onClick={() => void handleQuickDemoErp()}>
                  {tri(locale, `Testar Payload Normalizado (${erpSystem.toUpperCase()})`, `Test Normalized Payload (${erpSystem.toUpperCase()})`, `Tester Charge Normalisée (${erpSystem.toUpperCase()})`)}
                </Button>
              </div>
            </Card>

            {/* Banking Connector Card */}
            <Card variant="panel" className="space-y-3">
              <CardHeader
                eyebrow="Banking Connector Service"
                title={tri(locale, "Normalizador de Extractos & Open Banking", "Bank Statement & Open Banking Normalizer", "Normaliseur de Relevés & Open Banking")}
                description="BAI · BFA · Standard Bank · Access Bank · Millennium Atlântico"
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div className="flex flex-col gap-1 text-xs">
                  <label className="font-semibold text-slate-700">{tri(locale, "Banco / Provedor", "Bank / Provider", "Banque / Fournisseur")}</label>
                  <select
                    value={bankCode}
                    onChange={(e) => setBankCode(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  >
                    <option value="bai">BAI — Banco Angolano de Investimentos</option>
                    <option value="bfa">BFA — Banco de Fomento Angola</option>
                    <option value="standard_bank">Standard Bank Africa</option>
                    <option value="access_bank">Access Bank</option>
                    <option value="millennium_atlantico">Banco Millennium Atlântico</option>
                    <option value="open_banking">Open Banking API Feed</option>
                  </select>
                </div>
                <Input label={tri(locale, "IBAN / Conta", "IBAN / Account", "IBAN / Compte")} value={bankAccount} onChange={(e) => setBankAccount(e.target.value)} />
              </div>
              <input
                ref={bankFileRef}
                type="file"
                accept=".csv,.xlsx,.xlsm"
                className="hidden"
                onChange={(e) => void handleBankUpload(e.target.files?.[0])}
              />
              <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                <Button size="sm" loading={uploadingBank} onClick={() => bankFileRef.current?.click()}>
                  <Landmark className="h-3.5 w-3.5" /> {tri(locale, "Normalizar Extracto (.csv / .xlsx)", "Normalize Statement (.csv / .xlsx)", "Normaliser Relevé (.csv / .xlsx)")}
                </Button>
                {latestBank ? (
                  <div className="text-xs text-slate-700">
                    {tri(locale, "Saldo Canónico:", "Canonical Balance:", "Solde Canonique :")} <strong>{latestBank.balance.toLocaleString(intlLocale)} {latestBank.currency}</strong>
                  </div>
                ) : null}
              </div>
            </Card>
          </div>

          {/* Canonical Output Preview */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-6">
              <div className="mb-2 flex items-center justify-between">
                <CardHeader title={tri(locale, "Último Output Canónico ERP (`GET /api/v1/connect/company/financials`)", "Latest Canonical ERP Output (`GET /api/v1/connect/company/financials`)", "Dernière Sortie Canonique ERP (`GET /api/v1/connect/company/financials`)")} />
                {latestErp ? (
                  <Button size="sm" className="bg-amber-400 text-slate-950 hover:bg-amber-300" onClick={() => void openApplyIpo()}>
                    <Send className="h-3.5 w-3.5" /> {tri(locale, "Injectar no /ipo", "Inject into /ipo", "Injecter dans /ipo")}
                  </Button>
                ) : null}
              </div>
              {latestErp ? (
                <pre className="max-h-72 overflow-auto rounded-xl bg-slate-950 p-3.5 text-[11px] text-emerald-300">
                  {JSON.stringify(latestErp, null, 2)}
                </pre>
              ) : (
                <p className="py-8 text-center text-xs text-slate-500">
                  {tri(
                    locale,
                    'Carregue um balancete ERP/SAF-T ou clique em "Testar Payload Normalizado" para ver o formato canónico.',
                    'Upload an ERP/SAF-T file or click "Test Normalized Payload" to preview the canonical schema.',
                    'Importez un fichier ERP/SAF-T ou cliquez sur « Tester Charge Normalisée » pour voir le schéma canonique.',
                  )}
                </p>
              )}
            </Card>

            <Card variant="panel" className="lg:col-span-6">
              <CardHeader title={`${tri(locale, "Histórico de Feeds Normalizados", "Normalized Feeds History", "Historique des Flux Normalisés")} (${connectData?.feeds.length ?? 0})`} />
              <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
                {(connectData?.feeds ?? []).map((f) => (
                  <div key={f.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge variant={f.feed_kind === "erp" ? "info" : "success"}>{f.source_system.toUpperCase()}</Badge>
                        <span className="font-semibold text-slate-900">{f.company_name}</span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {tri(locale, "Período", "Period", "Période")} {f.period_label} · {tri(locale, "Moeda", "Currency", "Devise")} {f.currency}
                      </p>
                    </div>
                    {f.feed_kind === "erp" ? (
                      <Button size="sm" variant="outline" onClick={() => void openApplyIpo(f.id)}>
                        {tri(locale, "Enviar p/ IPO", "Send to IPO", "Envoyer vers IPO")}
                      </Button>
                    ) : null}
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      ) : null}

      {/* TAB 2: AFRICA COST INTELLIGENCE DATABASE */}
      {tab === "cost_db" ? (
        <div className="space-y-4">
          <Card variant="panel" className="p-3.5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div className="flex flex-wrap items-end gap-2.5 text-xs">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "País", "Country", "Pays")}</label>
                  <select
                    value={costCountry}
                    onChange={(e) => {
                      setCostCountry(e.target.value);
                      setCostProvince("ALL");
                    }}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    {COUNTRIES.map((c) => (
                      <option key={c.code} value={c.code}>{tri(locale, c.pt, c.en, c.fr)}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Província / Praça", "Province / City", "Province / Ville")}</label>
                  <select
                    value={costProvince}
                    onChange={(e) => setCostProvince(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    <option value="ALL">{tri(locale, "Todas as Províncias", "All Provinces", "Toutes les Provinces")}</option>
                    {availableProvinces.map((p) => (
                      <option key={p} value={p}>{p}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Categoria", "Category", "Catégorie")}</label>
                  <select
                    value={costCategory}
                    onChange={(e) => setCostCategory(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    <option value="all">{tri(locale, "Todas", "All", "Toutes")} ({pricesData?.products?.length ?? 700})</option>
                    {(pricesData?.categories ?? []).map((cat) => (
                      <option key={cat.code} value={cat.code}>
                        {tri(locale, cat.label_pt, cat.label_en, cat.label_fr ?? cat.label_en)}
                        {pricesData?.categoryCounts?.[cat.code] != null
                          ? ` (${pricesData.categoryCounts[cat.code]})`
                          : ""}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Pesquisar Item", "Search Item", "Rechercher Article")}</label>
                  <input
                    type="text"
                    value={costSearch}
                    onChange={(e) => setCostSearch(e.target.value)}
                    placeholder={tri(locale, "Cimento, solar, tractor, CFO...", "Cement, solar, tractor, CFO...", "Ciment, solaire, tracteur, DAF...")}
                    className="h-9 w-48 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Moeda", "Currency", "Devise")}</label>
                  <select
                    value={costCurrency}
                    onChange={(e) => setCostCurrency(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>

              <Button size="sm" onClick={() => setShowContributeModal(true)}>
                <Plus className="h-3.5 w-3.5" /> {tri(locale, "Registar Cotação Real", "Log Real Quote", "Enregistrer Cotation Réelle")}
              </Button>
            </div>
          </Card>

          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-8">
              <CardHeader
                title={tri(locale, `Preços de Mercado Verificados (${pricesData?.total ?? 0} referências)`, `Verified Market Prices (${pricesData?.total ?? 0} references)`, `Prix de Marché Vérifiés (${pricesData?.total ?? 0} références)`)}
                description={tri(locale, "Clique num produto para inspeccionar a série histórica de inflação sectorial à direita.", "Click a product to inspect its historical sector inflation series on the right.", "Cliquez sur un produit pour consulter son historique d'inflation sectorielle à droite.")}
              />
              <div className="max-h-[420px] overflow-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">{tri(locale, "Produto", "Product", "Produit")}</th>
                      <th className="p-2 text-left">{tri(locale, "Praça", "Market", "Place")}</th>
                      <th className="p-2 text-right">{tri(locale, "Médio", "Avg", "Moyen")} ({costCurrency})</th>
                      <th className="p-2 text-right">{tri(locale, "Mín – Máx", "Min – Max", "Min – Max")}</th>
                      <th className="p-2 text-center">{tri(locale, "Fontes", "Sources", "Sources")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(pricesData?.items ?? [])
                      .filter((it) => {
                        const q = costSearch.trim().toLowerCase();
                        if (!q) return true;
                        return (
                          it.product.toLowerCase().includes(q) ||
                          it.product_code.toLowerCase().includes(q) ||
                          it.province.toLowerCase().includes(q)
                        );
                      })
                      .map((it) => (
                      <tr
                        key={`${it.product_code}-${it.country}-${it.province}`}
                        onClick={() => setSelectedProduct(it.product_code)}
                        className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${
                          selectedProduct === it.product_code ? "bg-amber-50/50" : ""
                        }`}
                      >
                        <td className="p-2">
                          <p className="font-semibold text-[#0B2265]">{it.product}</p>
                          <p className="text-[10px] text-slate-500">{it.product_code} · {it.unit}</p>
                        </td>
                        <td className="p-2 font-medium">{it.country} · {it.province}</td>
                        <td className="p-2 text-right font-bold tabular-nums text-slate-900">
                          {it.averagePrice.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}
                        </td>
                        <td className="p-2 text-right text-[11px] tabular-nums text-slate-500">
                          {it.minimumPrice.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} – {it.maximumPrice.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                        </td>
                        <td className="p-2 text-center">
                          <Badge variant="info">{it.sources}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card variant="panel" className="lg:col-span-4">
              <CardHeader
                eyebrow="GET /api/v1/prices/history"
                title={`${tri(locale, "Histórico:", "History:", "Historique :")} ${priceHistory?.product ?? selectedProduct}`}
                description={`${tri(locale, "Variação 6 meses", "6-month change", "Variation 6 mois")} (${priceHistory?.currency ?? costCurrency}): ${priceHistory?.periodChangePct ?? 0}%`}
              />
              <div className="space-y-2 text-xs">
                {(priceHistory?.history ?? []).map((pt) => (
                  <div key={pt.date} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2">
                    <span className="font-mono font-semibold text-slate-700">{pt.date}</span>
                    <span className="font-bold text-[#0B2265] tabular-nums">
                      {pt.price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {priceHistory?.currency}
                    </span>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      ) : null}

      {/* TAB 3: DYNAMIC FORMULA BUDGET GENERATOR V-MICO + PARAMETRIC COSTING */}
      {tab === "costing" ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="space-y-3 lg:col-span-5">
              <CardHeader
                eyebrow="POST /api/v1/budget/generate & /project/costing"
                title={tri(locale, "Gerador Dinâmico de Orçamento V-MICO", "V-MICO Dynamic Budget Generator", "Générateur Dynamique de Budget V-MICO")}
                description={tri(locale, "Calcula linhas WBS CAPEX/OPEX por fórmulas de capacidade usando os preços vivos validados do V-MICO e injecta directamente num projecto.", "Computes CAPEX/OPEX WBS lines by capacity formulas using live validated V-MICO prices and injects them directly into a project.", "Calcule les lignes WBS CAPEX/OPEX par formules de capacité à partir des prix V-MICO validés et les injecte dans un projet.")}
              />
              <div className="space-y-3 text-xs">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Template / Tipologia de Projecto", "Project Template / Typology", "Modèle / Typologie de Projet")}</label>
                  <select value={cType} onChange={(e) => setCType(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
                    {budgetTemplates.map((t) => (
                      <option key={t.template_code} value={t.template_code}>
                        {tri(locale, t.name_pt, t.name_en, t.name_fr ?? t.name_en)} ({t.template_code})
                      </option>
                    ))}
                    {!budgetTemplates.some((t) => t.template_code === "water_factory") ? (
                      <option value="water_factory">{tri(locale, "Fábrica de Água & Dessalinização (water_factory)", "Water & Desalination Plant (water_factory)", "Usine d'Eau & Dessalement (water_factory)")}</option>
                    ) : null}
                    <option value="warehouse">{tri(locale, "Armazém Logístico & Cadeia de Frio", "Logistics Warehouse & Cold Chain", "Entrepôt Logistique & Chaîne du Froid")}</option>
                    <option value="clinic">{tri(locale, "Clínica Médica / Centro Diagnóstico", "Medical Clinic / Diagnostic Center", "Clinique Médicale / Centre de Diagnostic")}</option>
                    <option value="hotel">{tri(locale, "Hotel & Complexo Turístico", "Hotel & Hospitality Resort", "Hôtel & Complexe Touristique")}</option>
                    <option value="retail_store">{tri(locale, "Supermercado / Centro Comercial", "Supermarket / Retail Center", "Supermarché / Centre Commercial")}</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "País", "Country", "Pays")}</label>
                    <select value={cCountry} onChange={(e) => setCCountry(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
                      {COUNTRIES.map((c) => <option key={c.code} value={c.code}>{tri(locale, c.pt, c.en, c.fr)}</option>)}
                    </select>
                  </div>
                  <Input label={tri(locale, "Província / Cidade", "Province / City", "Province / Ville")} value={cProvince} onChange={(e) => setCProvince(e.target.value)} />
                </div>
                <div className="grid grid-cols-4 gap-2">
                  <Input label={tri(locale, "Capacidade", "Capacity", "Capacité")} type="number" value={cCapacity} onChange={(e) => setCCapacity(e.target.value)} />
                  <Input label={tri(locale, "Área (m²)", "Area (m²)", "Surface (m²)")} type="number" value={cArea} onChange={(e) => setCArea(e.target.value)} />
                  <Input label={tri(locale, "Equipa (nº)", "Staff (qty)", "Équipe (eff.)")} type="number" value={cEmployees} onChange={(e) => setCEmployees(e.target.value)} />
                  <div>
                    <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Moeda", "Currency", "Devise")}</label>
                    <select value={cCurrency} onChange={(e) => setCCurrency(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2">
                      {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <Button className="w-full" loading={generatingDynamic} onClick={() => void handleGenerateDynamicBudget(false)}>
                    <Calculator className="h-4 w-4" /> {tri(locale, "Gerar WBS V-MICO", "Generate V-MICO WBS", "Générer WBS V-MICO")}
                  </Button>
                  <Button variant="outline" className="w-full" loading={estimatingCost} onClick={() => void handleEstimateCosting()}>
                    {tri(locale, "Estimar /costing", "Estimate /costing", "Estimer /costing")}
                  </Button>
                </div>

                {userProjects.length > 0 ? (
                  <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <label className="block font-semibold text-slate-700">
                      {tri(locale, "Injectar Itens Directamente num Projecto do Estúdio", "Inject Items Directly into a Studio Project", "Injecter les Lignes dans un Projet du Studio")}
                    </label>
                    <select
                      value={injectProjectId}
                      onChange={(e) => setInjectProjectId(e.target.value)}
                      className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                    >
                      {userProjects.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name} ({p.currency} · {p.country})
                        </option>
                      ))}
                    </select>
                    <Button
                      size="sm"
                      className="w-full bg-emerald-700 text-white hover:bg-emerald-600"
                      loading={injectingBudget}
                      onClick={() => void handleGenerateDynamicBudget(true)}
                    >
                      <Send className="h-3.5 w-3.5" /> {tri(locale, "Gerar & Injectar no Projecto Seleccionado", "Generate & Inject into Selected Project", "Générer & Injecter dans le Projet")}
                    </Button>
                  </div>
                ) : null}
              </div>
            </Card>

            <Card variant="panel" className="lg:col-span-7">
              <CardHeader
                title={
                  dynamicBudget
                    ? `${dynamicBudget.template_name} · ${tri(locale, "Cap.", "Cap.", "Cap.")} ${dynamicBudget.capacity.toLocaleString(intlLocale)} ${dynamicBudget.capacity_unit}`
                    : costingResult
                      ? `${costingResult.projectTypeLabel} · ${costingResult.province} (${costingResult.country})`
                      : tri(locale, "Resultado do Gerador Dinâmico V-MICO", "V-MICO Dynamic Generator Output", "Résultat du Générateur Dynamique V-MICO")
                }
                description={
                  dynamicBudget
                    ? `${tri(locale, "Praça:", "Market:", "Place :")} ${dynamicBudget.province} (${dynamicBudget.country}) · ${tri(locale, "Factor Regional:", "Regional Factor:", "Facteur Régional :")} ${dynamicBudget.regional_logistics_factor}x · ${tri(locale, "Preços vivos V-MICO", "Live V-MICO prices", "Prix V-MICO en direct")}`
                    : costingResult
                      ? `${tri(locale, "Factor Logístico Regional:", "Regional Logistics Factor:", "Facteur Logistique Régional :")} ${costingResult.regionalLogisticsFactor}x · ${tri(locale, "Potência Solar Ref.:", "Ref. Solar Power:", "Puissance Solaire Réf. :")} ${costingResult.estimatedPowerKw} kW`
                      : tri(locale, "Seleccione um template (ex.: water_factory) e clique em Gerar WBS V-MICO", "Select a template (e.g. water_factory) and click Generate V-MICO WBS", "Sélectionnez un modèle (ex. : water_factory) et cliquez sur Générer WBS V-MICO")
                }
              />

              {dynamicBudget ? (
                <div className="space-y-3">
                  <div className="grid gap-2.5 sm:grid-cols-3">
                    <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-amber-300">{tri(locale, "CAPEX Dinâmico V-MICO", "V-MICO Dynamic CAPEX", "CAPEX Dynamique V-MICO")}</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {dynamicBudget.capex_total.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                      </p>
                      <p className="text-[10px] text-slate-200">{dynamicBudget.capex_items.length} {tri(locale, "linhas WBS CAP-*", "WBS CAP-* lines", "lignes WBS CAP-*")}</p>
                    </div>
                    <div className="rounded-xl bg-emerald-800 p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-emerald-200">{tri(locale, "OPEX Anual (Ano 1)", "Annual OPEX (Year 1)", "OPEX Annuel (An 1)")}</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {dynamicBudget.opex_annual_total.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                      </p>
                      <p className="text-[10px] text-emerald-100">{dynamicBudget.opex_items.length} {tri(locale, "linhas WBS OPE-*", "WBS OPE-* lines", "lignes WBS OPE-*")}</p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="font-semibold uppercase text-slate-500">{tri(locale, "Orçamento Ano 1 Total", "Total Year 1 Budget", "Budget Total An 1")}</p>
                      <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                        {dynamicBudget.total_first_year_budget.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                      </p>
                    </div>
                  </div>

                  <div className="max-h-72 space-y-1.5 overflow-y-auto text-xs">
                    {[...dynamicBudget.capex_items, ...dynamicBudget.opex_items].map((it, idx) => (
                      <div key={`${it.wbs_code}-${idx}`} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2">
                        <div>
                          <div className="flex items-center gap-1.5">
                            <Badge variant={it.item_type === "capex" ? "info" : "warning"}>{it.item_type.toUpperCase()}</Badge>
                            <span className="font-mono text-[10px] font-bold text-slate-500">{it.wbs_code}</span>
                            <strong className="text-slate-900">{it.category}</strong>
                          </div>
                          <p className="mt-0.5 text-[11px] text-slate-600">
                            {it.description} · {it.quantity.toLocaleString(intlLocale)} {it.unit} × {it.unit_price.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} ({it.price_source})
                          </p>
                        </div>
                        <span className="font-bold tabular-nums text-[#0B2265]">
                          {it.amount.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                        </span>
                      </div>
                    ))}
                  </div>

                  <div className="flex flex-wrap justify-end gap-2">
                    <Link
                      href={`/projects/new?sector=${encodeURIComponent(dynamicBudget.sector)}&country=${encodeURIComponent(dynamicBudget.country)}&province=${encodeURIComponent(dynamicBudget.province)}&currency=${encodeURIComponent(dynamicBudget.currency)}&investment_amount=${encodeURIComponent(String(Math.round(dynamicBudget.capex_total)))}&name=${encodeURIComponent(`${dynamicBudget.template_name} (${dynamicBudget.province})`)}`}
                    >
                      <Button size="sm" className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300">
                        {tri(locale, "Criar Novo Projecto com Este Orçamento", "Create New Project with This Budget", "Créer un Projet avec ce Budget")} <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </div>
                </div>
              ) : !costingResult ? (
                <div className="flex h-52 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-500">
                  <Building2 className="mb-2 h-8 w-8 text-[#0B2265]/40" />
                  {tri(locale, "Gere aqui um orçamento paramétrico auditável por fórmulas (`/budget/generate`) e lance ou injecte num projecto.", "Generate a formula-auditable parametric budget (`/budget/generate`) here and launch or inject into a project.", "Générez ici un budget paramétrique auditable (`/budget/generate`) et injectez-le dans un projet.")}
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="grid gap-2.5 sm:grid-cols-4">
                    <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-amber-300">{tri(locale, "CAPEX Total Estimado", "Estimated Total CAPEX", "CAPEX Total Estimé")}</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {(costingResult.capexTotal ?? costingResult.totalCost).toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                      <p className="text-[10px] text-slate-200">{costingResult.costPerM2.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} / m²</p>
                    </div>
                    <div className="rounded-xl bg-emerald-800 p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-emerald-200">{tri(locale, "OPEX Anual (Ano 1)", "Annual OPEX (Year 1)", "OPEX Annuel (An 1)")}</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {(costingResult.opexTotalAnnual ?? costingResult.laborCost).toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                      <p className="text-[10px] text-emerald-100">{tri(locale, "Pessoal · Energia · Insumos", "Staff · Energy · Inputs", "Personnel · Énergie · Intrants")}</p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Construção Civil", "Civil Works", "Génie Civil")}</p>
                      <p className="mt-1 font-bold text-slate-900 tabular-nums">
                        {costingResult.constructionCost.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">{tri(locale, "Equipamentos & Linhas", "Equipment & Lines", "Équipements & Lignes")}</p>
                      <p className="mt-1 font-bold text-slate-900 tabular-nums">
                        {costingResult.equipmentCost.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                    </div>
                  </div>

                  <div className="space-y-1.5 text-xs">
                    {costingResult.suggestedProjectItems.map((it) => (
                      <div key={it.category} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2">
                        <span><strong>{it.category}</strong> <span className="text-slate-400">({it.unit})</span></span>
                        <span className="font-bold tabular-nums text-[#0B2265]">
                          {it.amount.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                        </span>
                      </div>
                    ))}
                  </div>

                  <div className="flex justify-end">
                    <Link
                      href={`/projects/new?sector=${encodeURIComponent(costingResult.sectorCode)}&country=${encodeURIComponent(costingResult.country)}&province=${encodeURIComponent(costingResult.province)}&currency=${encodeURIComponent(costingResult.currency)}&investment_amount=${encodeURIComponent(String(Math.round(costingResult.totalCost)))}&name=${encodeURIComponent(`${costingResult.projectTypeLabel} (${costingResult.province})`)}`}
                    >
                      <Button size="sm" className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300">
                        {tri(locale, "Criar Projecto com Este Orçamento", "Create Project with This Budget", "Créer un Projet avec ce Budget")} <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </div>
                </div>
              )}
            </Card>
          </div>
        </div>
      ) : null}

      {/* TAB 4: API GATEWAY & DEVELOPER KEYS */}
      {tab === "gateway" ? (
        <div className="grid gap-4 lg:grid-cols-12">
          <Card variant="panel" className="space-y-3 lg:col-span-6">
            <CardHeader
              eyebrow="B2B & Banking API Gateway"
              title={tri(locale, "Chaves de API (`X-Viabiliza-Api-Key`) & Metering", "API Keys (`X-Viabiliza-Api-Key`) & Metering", "Clés API (`X-Viabiliza-Api-Key`) & Metering")}
              description={tri(locale, "Integre ERPs, sistemas bancários e dashboards BI directamente no Gateway ViabilizA+.", "Integrate ERPs, banking cores, and BI dashboards directly into the ViabilizA+ Gateway.", "Intégrez vos ERP, systèmes bancaires et tableaux BI directement dans la passerelle ViabilizA+.")}
            />
            <div className="flex gap-2">
              <Input label="" placeholder={tri(locale, "Nome da integração (ex.: Core Bancário BAI / ERP Primavera)", "Integration name (e.g. Core Banking / Primavera ERP)", "Nom de l'intégration (ex. : Core Bancaire / ERP Primavera)")} value={newKeyName} onChange={(e) => setNewKeyName(e.target.value)} />
              <Button size="sm" loading={creatingKey} onClick={() => void handleCreateApiKey()} className="mt-1 shrink-0">
                <KeyRound className="h-3.5 w-3.5" /> {tri(locale, "Gerar Chave", "Generate Key", "Générer Clé")}
              </Button>
            </div>
            {plainKeyOnce ? (
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs">
                <p className="font-bold text-amber-950">{tri(locale, "Copie esta chave agora (exibida apenas uma vez):", "Copy this key now (shown only once):", "Copiez cette clé maintenant (affichée une seule fois) :")}</p>
                <div className="mt-1 flex items-center justify-between gap-2 rounded bg-white px-2.5 py-1.5 font-mono text-[11px]">
                  <span className="truncate">{plainKeyOnce}</span>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard.writeText(plainKeyOnce);
                      toast.success(tri(locale, "Chave copiada", "Key copied", "Clé copiée"));
                    }}
                    className="text-[#0B2265] hover:underline"
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ) : null}

            <div className="space-y-2 text-xs">
              {apiKeys.map((k) => (
                <div key={k.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900">{k.key_name}</span>
                      <Badge variant={k.is_active ? "success" : "danger"}>
                        {k.is_active ? tri(locale, "Activa", "Active", "Active") : tri(locale, "Revogada", "Revoked", "Révoquée")}
                      </Badge>
                    </div>
                    <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                      {k.key_prefix}... · {k.requests_count} {tri(locale, "chamadas", "requests", "requêtes")}
                    </p>
                  </div>
                  {k.is_active ? (
                    <Button size="sm" variant="outline" onClick={() => void handleRevokeKey(k.id)}>
                      <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                    </Button>
                  ) : null}
                </div>
              ))}
            </div>
          </Card>

          <Card variant="panel" className="lg:col-span-6">
            <CardHeader
              eyebrow={tri(locale, "Documentação Rápida (cURL)", "Quick Docs (cURL)", "Documentation Rapide (cURL)")}
              title={tri(locale, "Endpoints Públicos Autenticados", "Authenticated Public Endpoints", "Points d'Accès Publics Authentifiés")}
              description={tri(locale, "Pronto para consumir Cost DB, Orçamentador e Financials Canónicos", "Ready to query Cost DB, Costing Engine, and Canonical Financials", "Prêt pour interroger Cost DB, Chiffrage et États Canoniques")}
            />
            <pre className="overflow-x-auto rounded-xl bg-slate-950 p-4 text-[11px] leading-relaxed text-slate-200">
{`# 1. ${tri(locale, "Consultar Preços Regionais (Africa Cost DB)", "Query Regional Prices (Africa Cost DB)", "Consulter les Prix Régionaux (Africa Cost DB)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices?country=AO&product=cimento_50kg&province=Luanda"

# 2. ${tri(locale, "Consultar Histórico de Preços (6 Meses)", "Query Price History (6 Months)", "Consulter l'Historique des Prix (6 Mois)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices/history?product=cimento_50kg&country=AO"

# 3. ${tri(locale, "Orçamentação Paramétrica de Projecto", "Parametric Project Costing", "Chiffrage Paramétrique de Projet")}
curl -X POST -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"projectType":"factory","country":"AO","location":"Huambo","area":5000,"employees":120}' \\
  "https://api.viabiliza-africa.com/api/v1/project/costing"

# 4. ${tri(locale, "Financials Canónicos Normalizados (ERP Connect)", "Normalized Canonical Financials (ERP Connect)", "États Financiers Canoniques (ERP Connect)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/connect/company/financials"

# 5. ${tri(locale, "V-MICO: Ingestão de Linhas de Fatura ERP (Mapeamento + Z-Score/IQR)", "V-MICO: ERP Invoice Ingestion (Mapping + Z-Score/IQR)", "V-MICO : Ingestion de Factures ERP (Mapping + Z-Score/IQR)")}
curl -X POST -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"invoice_number":"FA-101","country":"AO","province":"Luanda","currency":"AOA","items":[{"description":"Cimento CEM II","quantity":100,"unit_price":6200}]}' \\
  "https://api.viabiliza-africa.com/api/v1/erp/import"

# 6. ${tri(locale, "V-MICO: Benchmark Cruzado (ERP vs Numbeo vs World Bank ICP)", "V-MICO: Cross Benchmark (ERP vs Numbeo vs World Bank ICP)", "V-MICO : Benchmark Croisé (ERP vs Numbeo vs PCI Banque Mondiale)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices/benchmark?item=cement&country=AO&city=Luanda"`}
            </pre>
          </Card>
        </div>
      ) : null}

      {/* TAB 5: OBSERVATÓRIO V-MICO (BENCHMARKS ERP vs NUMBEO vs ICP & FATURAS ERP) */}
      {tab === "vmico" ? (
        <div className="space-y-4">
          {/* Filtro & Consulta de Benchmark */}
          <Card variant="panel" className="p-4">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div className="flex flex-wrap items-end gap-2.5 text-xs">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Item / Termo Livre (Mapping Engine)", "Item / Free Term (Mapping Engine)", "Article / Terme Libre (Moteur de Mapping)")}</label>
                  <input
                    type="text"
                    value={bmQuery}
                    onChange={(e) => setBmQuery(e.target.value)}
                    placeholder={tri(locale, "Ex.: cimento_50kg, cement, diesel, solar...", "E.g. cimento_50kg, cement, diesel, solar...", "Ex. : cimento_50kg, ciment, diesel, solaire...")}
                    className="h-9 w-64 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "País", "Country", "Pays")}</label>
                  <select
                    value={costCountry}
                    onChange={(e) => {
                      setCostCountry(e.target.value);
                      setCostProvince("ALL");
                    }}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    {COUNTRIES.map((c) => <option key={c.code} value={c.code}>{tri(locale, c.pt, c.en, c.fr)}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Cidade / Província", "City / Province", "Ville / Province")}</label>
                  <select value={costProvince} onChange={(e) => setCostProvince(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5">
                    <option value="ALL">{tri(locale, "Todas", "All", "Toutes")}</option>
                    {availableProvinces.map((p) => <option key={p} value={p}>{p}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Moeda", "Currency", "Devise")}</label>
                  <select value={costCurrency} onChange={(e) => setCostCurrency(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5">
                    {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <Button size="sm" onClick={() => void loadVmicoBenchmarks()}>
                  <Activity className="h-3.5 w-3.5" /> {tri(locale, "Consultar Benchmark", "Query Benchmark", "Consulter Benchmark")}
                </Button>
                <Button size="sm" variant="outline" loading={exportingPdf} onClick={() => void handleExportVmicoPdf()}>
                  <Download className="h-3.5 w-3.5" /> {tri(locale, "PDF Mercado V-MICO", "V-MICO Market PDF", "PDF Marché V-MICO")}
                </Button>
                <Button size="sm" variant="outline" loading={syncingExternal} onClick={() => void handleSyncExternalBenchmarks()}>
                  <RefreshCw className="h-3.5 w-3.5" /> {tri(locale, "Sincronizar WB ICP", "Sync WB ICP", "Synchro PCI BM")}
                </Button>
              </div>
              <Badge variant="info">Z-Score · IQR · ICP · Holt-Winters</Badge>
            </div>
          </Card>

          {/* Índices Sectoriais Compostos (Base 100) */}
          {sectorIndices?.indices ? (
            <div className="grid gap-3 md:grid-cols-3">
              {(["construction", "industrial", "agriculture"] as const).map((idxKey) => {
                const idx = sectorIndices.indices[idxKey];
                if (!idx) return null;
                return (
                  <Card key={idxKey} variant="panel" className="p-3.5">
                    <div className="flex items-center justify-between">
                      <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, idx.label_pt, idx.label_en, idx.label_fr ?? idx.label_en)}</p>
                      <Badge variant={idx.cumulative_change_pct >= 0 ? "warning" : "success"}>
                        {idx.cumulative_change_pct >= 0 ? "+" : ""}
                        {idx.cumulative_change_pct}%
                      </Badge>
                    </div>
                    <p className="mt-1 text-xl font-extrabold text-[#0B2265] tabular-nums">
                      {idx.current_index.toFixed(2)} <span className="text-xs font-normal text-slate-500">{tri(locale, "pts (Base 100)", "pts (Base 100)", "pts (Base 100)")}</span>
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {tri(locale, "Janela:", "Window:", "Fenêtre :")} {sectorIndices.base_month ?? "—"} → {sectorIndices.latest_month ?? "—"} · {sectorIndices.country} ({sectorIndices.currency})
                    </p>
                  </Card>
                );
              })}
            </div>
          ) : null}

          {/* Cards Comparativos do Benchmark Seleccionado */}
          {bmDetail ? (
            <div className="grid gap-3 md:grid-cols-5">
              <Card variant="panel" className="p-3.5">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Média ERP Real", "Actual ERP Avg", "Moyenne ERP Réelle")}</p>
                <p className="mt-1 text-lg font-extrabold text-[#0B2265] tabular-nums">
                  {bmDetail.erp_average != null
                    ? `${bmDetail.erp_average.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${bmDetail.currency}`
                    : tri(locale, "Sem faturas ERP", "No ERP invoices", "Aucune facture ERP")}
                </p>
                <p className="text-[11px] text-slate-500">
                  {bmDetail.erp_min != null ? `Min ${bmDetail.erp_min} · Max ${bmDetail.erp_max}` : bmDetail.product_name}
                </p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Mercado Validado", "Validated Market", "Marché Validé")}</p>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.market_average.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">{tri(locale, "Mediana:", "Median:", "Médiane :")} {bmDetail.market_median.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Referência Numbeo", "Numbeo Reference", "Référence Numbeo")}</p>
                  <Badge variant={bmDetail.numbeo_source === "numbeo_live_api" ? "success" : "default"}>
                    {bmDetail.numbeo_source === "numbeo_live_api" ? "API Live" : tri(locale, "Modelo Cidade", "City Model", "Modèle Ville")}
                  </Badge>
                </div>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.numbeo.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">{tri(locale, "Desvio:", "Deviation:", "Écart :")} {bmDetail.deviation_numbeo != null ? `${bmDetail.deviation_numbeo > 0 ? "+" : ""}${bmDetail.deviation_numbeo}%` : "—"}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Equivalente World Bank ICP", "World Bank ICP Equivalent", "Équivalent PCI Banque Mondiale")}</p>
                  <Badge variant={bmDetail.icp_source === "wb_icp_live" ? "success" : "default"}>
                    {bmDetail.icp_source === "wb_icp_live" ? `WB Live ${bmDetail.icp_year ?? ""}` : tri(locale, "Paramétrico", "Parametric", "Paramétrique")}
                  </Badge>
                </div>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.icp.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">{tri(locale, "Desvio ICP:", "ICP Deviation:", "Écart PCI :")} {bmDetail.deviation_icp != null ? `${bmDetail.deviation_icp > 0 ? "+" : ""}${bmDetail.deviation_icp}%` : "—"}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Score de Confiança & Qualidade", "Confidence & Quality Score", "Score de Confiance & Qualité")}</p>
                <p className="mt-1 text-lg font-extrabold text-emerald-700 tabular-nums">
                  {Math.round(bmDetail.confidence_score * 100)}%
                </p>
                <p className="text-[11px] text-slate-500">
                  {bmDetail.valid_count} {tri(locale, "válidas", "valid", "valides")} · {bmDetail.suspect_count} {tri(locale, "suspeitas", "suspect", "suspectes")} · {bmDetail.outlier_count} {tri(locale, "outliers", "outliers", "aberrantes")}
                </p>
              </Card>
            </div>
          ) : null}

          {/* Grid Importação ERP + Tabela Benchmark Âncora */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="space-y-3 lg:col-span-6">
              <CardHeader
                eyebrow="POST /api/v1/erp/import"
                title={tri(locale, "Ingestão de Linhas de Faturas ERP", "ERP Invoice Lines Ingestion", "Ingestion de Lignes de Factures ERP")}
                description={tri(locale, "Mapeamento semântico de descrições, anonimização de fornecedor e filtro automático Z-Score + IQR.", "Semantic description mapping, supplier anonymization, and automatic Z-Score + IQR filtering.", "Mapping sémantique des libellés, anonymisation fournisseur et filtrage automatique Z-Score + IQR.")}
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Input label={tri(locale, "Nº Fatura", "Invoice No.", "N° Facture")} value={invNumber} onChange={(e) => setInvNumber(e.target.value)} />
                <Input label={tri(locale, "Fornecedor (privado do tenant)", "Supplier (tenant-private)", "Fournisseur (privé)")} value={invSupplier} onChange={(e) => setInvSupplier(e.target.value)} />
              </div>
              <div className="text-xs">
                <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Linhas da Fatura (`items[]` JSON)", "Invoice Lines (`items[]` JSON)", "Lignes de Facture (`items[]` JSON)")}</label>
                <textarea
                  rows={7}
                  value={invLinesJson}
                  onChange={(e) => setInvLinesJson(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300"
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Button size="sm" loading={importingInvoice} onClick={() => void handleImportErpInvoice()}>
                  <FileSpreadsheet className="h-3.5 w-3.5" /> {tri(locale, "Processar Fatura & Alimentar V-MICO", "Process Invoice & Feed V-MICO", "Traiter Facture & Alimenter V-MICO")}
                </Button>
                <span className="text-[11px] text-slate-500">{tri(locale, "Histórico privado:", "Private history:", "Historique privé :")} {erpInvoices.length} {tri(locale, "faturas", "invoices", "factures")}</span>
              </div>

              {lastInvoiceResult ? (
                <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                  <div className="flex items-center justify-between font-semibold text-[#0B2265]">
                    <span>{tri(locale, "Resultado", "Result", "Résultat")} {lastInvoiceResult.invoice_number}</span>
                    <span>
                      {lastInvoiceResult.mapped_lines}/{lastInvoiceResult.total_lines} {tri(locale, "mapeadas", "mapped", "mappées")} · {lastInvoiceResult.outliers_flagged} {tri(locale, "outliers", "outliers", "aberrantes")}
                    </span>
                  </div>
                  <div className="max-h-48 space-y-1.5 overflow-y-auto">
                    {lastInvoiceResult.lines.map((ln, idx) => (
                      <div key={`${ln.description}-${idx}`} className="flex items-center justify-between rounded bg-white px-2.5 py-1.5">
                        <div>
                          <p className="font-semibold text-slate-900">{ln.description}</p>
                          <p className="text-[10px] text-slate-500">
                            → {ln.product_code ?? tri(locale, "Não mapeado", "Unmapped", "Non mappé")} ({Math.round(ln.mapping_confidence * 100)}%) · Z={ln.z_score}
                          </p>
                        </div>
                        <Badge
                          variant={
                            ln.quality_status === "VALID"
                              ? "success"
                              : ln.quality_status === "SUSPECT"
                                ? "warning"
                                : "danger"
                          }
                        >
                          {ln.quality_status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>

            <Card variant="panel" className="lg:col-span-6">
              <CardHeader
                eyebrow="GET /api/v1/prices/benchmark"
                title={`${tri(locale, "Matriz Benchmark", "Benchmark Matrix", "Matrice Benchmark")} ${costCountry} (${costCurrency})`}
                description={tri(locale, "Clique num item para inspeccionar desvios ERP vs ICP/Numbeo e anomalias detectadas.", "Click any item to inspect ERP vs ICP/Numbeo spreads and detected anomalies.", "Cliquez sur un article pour inspecter les écarts ERP vs PCI/Numbeo et les anomalies.")}
              />
              <div className="max-h-[420px] overflow-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">{tri(locale, "Item Mestre", "Master Item", "Article Maître")}</th>
                      <th className="p-2 text-right">{tri(locale, "Mercado", "Market", "Marché")}</th>
                      <th className="p-2 text-right">Numbeo</th>
                      <th className="p-2 text-right">{tri(locale, "ICP", "ICP", "PCI")}</th>
                      <th className="p-2 text-center">{tri(locale, "Confiança", "Confidence", "Confiance")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bmAnchorList.map((row) => (
                      <tr
                        key={`${row.product_code}-${row.country}`}
                        onClick={() => setBmQuery(row.product_code)}
                        className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${
                          bmDetail?.product_code === row.product_code ? "bg-amber-50/60" : ""
                        }`}
                      >
                        <td className="p-2">
                          <p className="font-semibold text-[#0B2265]">{row.product_name}</p>
                          <p className="text-[10px] text-slate-500">{row.product_code} · {row.unit}</p>
                        </td>
                        <td className="p-2 text-right font-bold tabular-nums">
                          {row.market_average.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                        </td>
                        <td className="p-2 text-right tabular-nums text-slate-600">
                          {row.numbeo.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                        </td>
                        <td className="p-2 text-right tabular-nums text-slate-600">
                          {row.icp.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                        </td>
                        <td className="p-2 text-center">
                          <Badge variant={row.outlier_count > 0 ? "warning" : "success"}>
                            {Math.round(row.confidence_score * 100)}%
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {bmDetail?.anomalies && bmDetail.anomalies.length > 0 ? (
                <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-[11px] text-rose-900">
                  <div className="flex items-center gap-1.5 font-bold">
                    <ShieldAlert className="h-3.5 w-3.5" /> {tri(locale, "Anomalias Filtradas", "Filtered Anomalies", "Anomalies Filtrées")} ({bmDetail.anomalies.length})
                  </div>
                  <p className="mt-1">
                    {bmDetail.anomalies.map((a) => `${a.quality_status}: ${a.price} ${a.currency} (Z=${a.z_score})`).join(" · ")}
                  </p>
                </div>
              ) : null}
            </Card>
          </div>

          {/* Forecast Engine (Holt-Winters NumPy PriceForecast & SalesForecast) */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="space-y-3 lg:col-span-6">
              <CardHeader
                eyebrow="GET /api/v1/forecast/price · Holt-Winters Damped"
                title={`${tri(locale, "Previsão de Preço 6M", "6M Price Forecast", "Prévision Prix 6M")} — ${priceForecast?.product_name ?? bmQuery}`}
                description={
                  priceForecast
                    ? `${tri(locale, "Variação projectada:", "Projected change:", "Variation projetée :")} ${priceForecast.expected_change_pct >= 0 ? "+" : ""}${priceForecast.expected_change_pct}% · ${tri(locale, "Volatilidade residual:", "Residual volatility:", "Volatilité résiduelle :")} ${priceForecast.residual_volatility_pct}%`
                    : tri(locale, "Banda de confiança 85% calculada em NumPy + âncora inflacionária AEO", "85% confidence band computed in NumPy + AEO inflation anchor", "Bande de confiance à 85% calculée sous NumPy + ancre inflation AEO")
                }
              />
              <div className="space-y-1.5 text-xs">
                {(priceForecast?.forecast ?? []).map((pt) => (
                  <div
                    key={pt.date}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
                  >
                    <div>
                      <span className="font-mono font-bold text-[#0B2265]">{pt.date}</span>
                      <span className="ml-2 text-[10px] text-slate-500">
                        {tri(locale, "Banda:", "Band:", "Bande :")} {pt.lower_bound.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} – {pt.upper_bound.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold tabular-nums text-slate-900">
                        {pt.predicted_price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {priceForecast?.currency}
                      </span>
                      <Badge variant="info">{Math.round(pt.confidence * 100)}%</Badge>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card variant="panel" className="space-y-3 lg:col-span-6">
              <CardHeader
                eyebrow="POST /api/v1/forecast/sales · SADC Seasonality + AEO GDP"
                title={tri(locale, "Simulador de Previsão de Vendas (12 Meses)", "Sales Forecast Simulator (12 Months)", "Simulateur de Prévision des Ventes (12 Mois)")}
                description={tri(locale, "Cruza previsão de preço, rampa comercial, sazonalidade regional e crescimento do PIB AEO.", "Combines price forecast, commercial ramp-up, regional seasonality, and AEO GDP growth.", "Croise prévision des prix, montée en charge, saisonnalité régionale et croissance du PIB AEO.")}
              />
              <div className="flex flex-wrap items-end gap-2 text-xs">
                <Input
                  label={`${tri(locale, "Volume Base Mensal", "Base Monthly Volume", "Volume Mensuel de Base")} (${bmDetail?.unit ?? tri(locale, "un", "unit", "u")})`}
                  type="number"
                  value={salesVolume}
                  onChange={(e) => setSalesVolume(e.target.value)}
                />
                <Button size="sm" loading={loadingSales} onClick={() => void handleSimulateSalesForecast()}>
                  <TrendingUp className="h-3.5 w-3.5" /> {tri(locale, "Projectar Receita 12M", "Project 12M Revenue", "Projeter Revenus 12M")}
                </Button>
              </div>
              {salesForecast ? (
                <div className="space-y-2.5 text-xs">
                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded-lg bg-slate-100 p-2.5">
                      <p className="text-[10px] font-semibold uppercase text-slate-500">{tri(locale, "Volume Anual Previsto", "Projected Annual Volume", "Volume Annuel Prévu")}</p>
                      <p className="text-base font-extrabold text-[#0B2265] tabular-nums">
                        {salesForecast.total_predicted_volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                      </p>
                    </div>
                    <div className="rounded-lg bg-emerald-50 p-2.5">
                      <p className="text-[10px] font-semibold uppercase text-emerald-700">{tri(locale, "Receita Anual Prevista", "Projected Annual Revenue", "Revenu Annuel Prévu")}</p>
                      <p className="text-base font-extrabold text-emerald-900 tabular-nums">
                        {salesForecast.total_predicted_revenue.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {salesForecast.currency}
                      </p>
                    </div>
                  </div>
                  <div className="max-h-44 space-y-1 overflow-y-auto">
                    {salesForecast.forecast.slice(0, 6).map((sf) => (
                      <div key={sf.forecast_ym} className="flex items-center justify-between rounded border border-slate-100 px-2.5 py-1.5">
                        <span className="font-mono font-semibold text-slate-700">
                          {sf.forecast_ym} <span className="text-[10px] text-slate-400">({sf.predicted_volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {tri(locale, "un", "unit", "u")})</span>
                        </span>
                        <span className="font-bold tabular-nums text-[#0B2265]">
                          {sf.predicted_revenue.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {salesForecast.currency}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="py-6 text-center text-xs text-slate-500">
                  {tri(
                    locale,
                    'Indique o volume mensal estimado e clique em "Projectar Receita 12M" para gerar o SalesForecast.',
                    'Enter estimated monthly volume and click "Project 12M Revenue" to generate SalesForecast.',
                    'Indiquez le volume mensuel estimé et cliquez sur « Projeter Revenus 12M » pour générer SalesForecast.',
                  )}
                </p>
              )}
            </Card>
          </div>
        </div>
      ) : null}

      {/* Modal Aplicar Feed Connect ao /ipo */}
      <Modal open={showIpoModal} onClose={() => setShowIpoModal(false)} title={tri(locale, "Injectar Financials Canónicos no Módulo /ipo", "Inject Canonical Financials into /ipo", "Injecter États Canoniques dans /ipo")}>
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">{tri(locale, "Seleccione o mandato IPO de destino para importar este exercício normalizado e recalcular o DCF & Múltiplos:", "Select the target IPO mandate to import this normalized fiscal year and recalculate DCF & Multiples:", "Sélectionnez le mandat IPO cible pour importer cet exercice normalisé et recalculer DCF & Multiples :")}</p>
          <select value={targetMandateId} onChange={(e) => setTargetMandateId(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
            {mandates.map((m) => (
              <option key={m.id} value={m.id}>{m.company_name} ({m.exchange_code} · {m.currency})</option>
            ))}
          </select>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowIpoModal(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button size="sm" loading={applyingIpo} onClick={() => void handleApplyIpo()}>{tri(locale, "Importar & Recalcular", "Import & Recalculate", "Importer & Recalculer")}</Button>
          </div>
        </div>
      </Modal>

      {/* Modal Registar Preço Real */}
      <Modal open={showContributeModal} onClose={() => setShowContributeModal(false)} title={tri(locale, "Registar Nova Cotação na Africa Cost DB", "Log New Quote in Africa Cost DB", "Enregistrer une Cotation dans Africa Cost DB")}>
        <div className="space-y-3 text-xs">
          <Input label={tri(locale, "Produto", "Product", "Produit")} value={selectedProduct} disabled />
          <div className="grid grid-cols-2 gap-2">
            <Input label={tri(locale, "Província", "Province", "Province")} value={newPxProv} onChange={(e) => setNewPxProv(e.target.value)} />
            <Input label={`${tri(locale, "Preço", "Price", "Prix")} (${costCurrency})`} type="number" value={newPxVal} onChange={(e) => setNewPxVal(e.target.value)} />
          </div>
          <Input
            label={tri(locale, "Fornecedor / Fonte", "Supplier / Source", "Fournisseur / Source")}
            value={newPxSupplier}
            onChange={(e) => setNewPxSupplier(e.target.value)}
            placeholder={tri(locale, "Ex.: Bricomat / Pró-forma verificada", "E.g. Bricomat / Verified proforma", "Ex. : Bricomat / Proforma vérifiée")}
          />
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowContributeModal(false)}>{tri(locale, "Cancelar", "Cancel", "Annuler")}</Button>
            <Button size="sm" loading={savingPrice} onClick={() => void handleContributePrice()}>{tri(locale, "Guardar na Cost DB", "Save to Cost DB", "Enregistrer dans Cost DB")}</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
