"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Network } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiGatewayTab } from "@/features/connect/components/api-gateway-tab";
import { ContabilizaErpHubTab } from "@/features/connect/components/contabiliza-erp-hub-tab";
import { CostDbTab } from "@/features/connect/components/cost-db-tab";
import { CostingEstimatorTab } from "@/features/connect/components/costing-estimator-tab";
import { ErpStandardizerTab } from "@/features/connect/components/erp-standardizer-tab";
import { VmicoObservatoryTab } from "@/features/connect/components/vmico-observatory-tab";
import {
  buildDefaultInvoiceLinesJson,
  type ConnectTab,
} from "@/features/connect/lib/connect-defaults";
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

export default function ConnectPage() {
  const { locale } = useI18n();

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
  const [invLinesJson, setInvLinesJson] = useState(() => buildDefaultInvoiceLinesJson(locale));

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
        <ErpStandardizerTab
          erpSystem={erpSystem}
          onErpSystemChange={setErpSystem}
          erpCompany={erpCompany}
          onErpCompanyChange={setErpCompany}
          erpPeriod={erpPeriod}
          onErpPeriodChange={setErpPeriod}
          erpCurrency={erpCurrency}
          onErpCurrencyChange={setErpCurrency}
          uploadingErp={uploadingErp}
          erpFileRef={erpFileRef}
          onErpUpload={(file) => void handleErpUpload(file)}
          onQuickDemoErp={() => void handleQuickDemoErp()}
          bankCode={bankCode}
          onBankCodeChange={setBankCode}
          bankAccount={bankAccount}
          onBankAccountChange={setBankAccount}
          uploadingBank={uploadingBank}
          bankFileRef={bankFileRef}
          onBankUpload={(file) => void handleBankUpload(file)}
          latestErp={latestErp}
          latestBank={latestBank}
          connectData={connectData}
          onOpenApplyIpo={(feedId) => void openApplyIpo(feedId)}
        />
      ) : null}

      {/* TAB 2: AFRICA COST INTELLIGENCE DATABASE */}
      {tab === "cost_db" ? (
        <CostDbTab
          costCountry={costCountry}
          onCostCountryChange={setCostCountry}
          costProvince={costProvince}
          onCostProvinceChange={setCostProvince}
          availableProvinces={availableProvinces}
          costCategory={costCategory}
          onCostCategoryChange={setCostCategory}
          costSearch={costSearch}
          onCostSearchChange={setCostSearch}
          costCurrency={costCurrency}
          onCostCurrencyChange={setCostCurrency}
          pricesData={pricesData}
          selectedProduct={selectedProduct}
          onSelectProduct={setSelectedProduct}
          priceHistory={priceHistory}
          onOpenContributeModal={() => setShowContributeModal(true)}
        />
      ) : null}

      {/* TAB 3: DYNAMIC FORMULA BUDGET GENERATOR V-MICO + PARAMETRIC COSTING */}
      {tab === "costing" ? (
        <CostingEstimatorTab
          cType={cType}
          onCTypeChange={setCType}
          budgetTemplates={budgetTemplates}
          cCountry={cCountry}
          onCCountryChange={setCCountry}
          cProvince={cProvince}
          onCProvinceChange={setCProvince}
          cCapacity={cCapacity}
          onCCapacityChange={setCCapacity}
          cArea={cArea}
          onCAreaChange={setCArea}
          cEmployees={cEmployees}
          onCEmployeesChange={setCEmployees}
          cCurrency={cCurrency}
          onCCurrencyChange={setCCurrency}
          generatingDynamic={generatingDynamic}
          estimatingCost={estimatingCost}
          injectingBudget={injectingBudget}
          onGenerateDynamicBudget={(inject) => void handleGenerateDynamicBudget(inject)}
          onEstimateCosting={() => void handleEstimateCosting()}
          userProjects={userProjects}
          injectProjectId={injectProjectId}
          onInjectProjectIdChange={setInjectProjectId}
          dynamicBudget={dynamicBudget}
          costingResult={costingResult}
        />
      ) : null}

      {/* TAB 4: API GATEWAY & DEVELOPER KEYS */}
      {tab === "gateway" ? (
        <ApiGatewayTab
          apiKeys={apiKeys}
          newKeyName={newKeyName}
          onNewKeyNameChange={setNewKeyName}
          plainKeyOnce={plainKeyOnce}
          creatingKey={creatingKey}
          onCreateApiKey={() => void handleCreateApiKey()}
          onRevokeKey={(id) => void handleRevokeKey(id)}
        />
      ) : null}

      {/* TAB 5: OBSERVATÓRIO V-MICO (BENCHMARKS ERP vs NUMBEO vs ICP & FATURAS ERP) */}
      {tab === "vmico" ? (
        <VmicoObservatoryTab
          bmQuery={bmQuery}
          onBmQueryChange={setBmQuery}
          costCountry={costCountry}
          onCostCountryChange={setCostCountry}
          costProvince={costProvince}
          onCostProvinceChange={setCostProvince}
          availableProvinces={availableProvinces}
          costCurrency={costCurrency}
          onCostCurrencyChange={setCostCurrency}
          onLoadBenchmarks={() => void loadVmicoBenchmarks()}
          exportingPdf={exportingPdf}
          onExportPdf={() => void handleExportVmicoPdf()}
          syncingExternal={syncingExternal}
          onSyncExternal={() => void handleSyncExternalBenchmarks()}
          sectorIndices={sectorIndices}
          bmDetail={bmDetail}
          bmAnchorList={bmAnchorList}
          invNumber={invNumber}
          onInvNumberChange={setInvNumber}
          invSupplier={invSupplier}
          onInvSupplierChange={setInvSupplier}
          invLinesJson={invLinesJson}
          onInvLinesJsonChange={setInvLinesJson}
          importingInvoice={importingInvoice}
          onImportErpInvoice={() => void handleImportErpInvoice()}
          erpInvoices={erpInvoices}
          lastInvoiceResult={lastInvoiceResult}
          priceForecast={priceForecast}
          salesVolume={salesVolume}
          onSalesVolumeChange={setSalesVolume}
          loadingSales={loadingSales}
          onSimulateSalesForecast={() => void handleSimulateSalesForecast()}
          salesForecast={salesForecast}
        />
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
