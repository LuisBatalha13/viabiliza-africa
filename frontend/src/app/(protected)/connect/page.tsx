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

type ConnectTab = "standardizer" | "cost_db" | "costing" | "gateway" | "vmico";

const COUNTRIES = [
  { code: "AO", label: "Angola (AOA)" },
  { code: "ZA", label: "África do Sul (ZAR)" },
  { code: "MZ", label: "Moçambique (MZN)" },
  { code: "NA", label: "Namíbia (NAD)" },
  { code: "BW", label: "Botswana (BWP)" },
  { code: "ZM", label: "Zâmbia (ZMW)" },
  { code: "NG", label: "Nigéria (NGN)" },
  { code: "CV", label: "Cabo Verde (CVE)" },
];

export default function ConnectPage() {
  const { locale, intlLocale } = useI18n();
  const isEn = locale === "en";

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
      const targetItem = bmQuery || selectedProduct;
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
  }, [bmQuery, selectedProduct, costCountry, costProvince, costCurrency]);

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
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar ViabilizA+ Connect");
    } finally {
      setLoading(false);
    }
  }, [costCountry, costProvince, costCategory, costCurrency, selectedProduct, loadVmicoBenchmarks]);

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
        `Dados ${erpSystem.toUpperCase()} normalizados (${res.canonical.mapping_confidence_pct}% confiança)`,
      );
      const cf = await connectApi.getCompanyFinancials();
      setConnectData(cf);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Falha na normalização ERP");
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
      toast.success(`Exemplo ${res.canonical.source_system.toUpperCase()} normalizado para Schema Canónico`);
      setConnectData(await connectApi.getCompanyFinancials());
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro na normalização");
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
        `Extracto ${bankCode.toUpperCase()} normalizado (${res.canonical.transactionsCount} movimentos)`,
      );
      setConnectData(await connectApi.getCompanyFinancials());
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Falha na normalização bancária");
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
            ? "Crie primeiro um mandato em /ipo para importar estes dados."
            : "A injecção em mandatos IPO requer o módulo IPO Advisory / Enterprise.",
        );
        return;
      }
      setMandates(res.items);
      setTargetMandateId(res.items[0].id);
      setShowIpoModal(true);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar mandatos IPO");
    }
  }

  async function handleApplyIpo() {
    if (!targetMandateId) return;
    setApplyingIpo(true);
    try {
      const res = await connectApi.applyFeedToIpo(targetMandateId, selectedFeedId);
      toast.success(`Exercício ${res.imported_period} (${res.source_system}) injectado em ${res.mandate.company_name}`);
      setShowIpoModal(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao aplicar no IPO");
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
      toast.error(err instanceof ApiError ? err.message : "Erro ao calcular orçamento paramétrico");
    } finally {
      setEstimatingCost(false);
    }
  }

  async function handleGenerateDynamicBudget(injectToProject = false) {
    if (injectToProject && !injectProjectId) {
      toast.error("Seleccione um projecto de destino primeiro.");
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
          `Orçamento V-MICO injectado: ${res.injected_to_project.created} itens adicionados ao projecto (${res.injected_to_project.skipped_duplicates} duplicados ignorados).`,
        );
      } else {
        toast.success(`Orçamento V-MICO gerado por fórmulas (${res.capex_items.length} CAPEX · ${res.opex_items.length} OPEX).`);
      }
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro no gerador dinâmico V-MICO");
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
        supplier_name: newPxSupplier || "Fornecedor Local Verificado",
        price: parseFloat(newPxVal) || 0,
        currency: costCurrency,
      });
      toast.success("Preço registado e histórico mensal actualizado na Cost DB");
      setShowContributeModal(false);
      await loadInitial();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao registar preço");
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
      toast.success("Chave API criada! Copie o segredo agora.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar chave API");
    } finally {
      setCreatingKey(false);
    }
  }

  async function handleRevokeKey(id: string) {
    try {
      await connectApi.revokeApiKey(id);
      setApiKeys((prev) => prev.map((k) => (k.id === id ? { ...k, is_active: false } : k)));
      toast.success("Chave revogada");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao revogar chave");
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
      toast.error(err instanceof ApiError ? err.message : "Erro na previsão de vendas V-MICO");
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
      toast.success("Relatório PDF V-MICO exportado com sucesso");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar relatório PDF V-MICO");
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
        `World Bank ICP sincronizado (${res.icp.synced_countries} países)${res.numbeo.configured ? ` · Numbeo (${res.numbeo.synced_items} itens)` : " · Numbeo em modo cidade"}.`,
      );
      await loadVmicoBenchmarks();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao sincronizar ICP Banco Mundial");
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
        supplier: invSupplier.trim() || "Fornecedor ERP",
        country: costCountry,
        province: costProvince === "ALL" ? "Luanda" : costProvince,
        currency: costCurrency,
        items: parsedItems,
      });
      setLastInvoiceResult(res);
      toast.success(
        `Fatura ${res.invoice_number} processada: ${res.mapped_lines}/${res.total_lines} linhas mapeadas (${res.outliers_flagged} outliers filtrados).`,
      );
      await loadVmicoBenchmarks();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Verifique o JSON das linhas ou a migração 058.");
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
              {isEn
                ? "Normalize multi-ERP data (SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks, SAF-T AO) and bank feeds into one canonical format, query live African market cost intelligence across provinces, and estimate full project CAPEX via API."
                : "Camada intermédia que normaliza SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks, SAF-T AO e extractos bancários (BAI, BFA, Standard Bank) para um único padrão interno — alimentada pela base histórica de custos multi-província Africa Cost DB."}
            </p>
          </div>
          <div className="flex gap-2">
            <Link href="/mercados">
              <Button size="sm" variant="secondary" className="bg-white/15 text-white hover:bg-white/25">
                Abrir Markets & AEO
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Main Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(
          [
            ["standardizer", "1. Connect Data Standardizer (ERP & Bancos)"],
            ["cost_db", "2. Africa Cost Intelligence DB (Preços & Histórico)"],
            ["costing", "3. Orçamentador Paramétrico (/project/costing)"],
            ["gateway", "4. API Gateway & Chaves B2B"],
            ["vmico", "5. Observatório V-MICO (Benchmarks & Faturas ERP)"],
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

      {/* TAB 1: ERP & BANKING DATA STANDARDIZER */}
      {tab === "standardizer" ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            {/* ERP Connector Card */}
            <Card variant="panel" className="space-y-3">
              <CardHeader
                eyebrow="ERP Connector Service"
                title="Normalizador Multi-ERP & SAF-T AO (XML / Excel / CSV)"
                description="SAP · Primavera · Sage · Dynamics · Odoo · QuickBooks · Oracle · SAF-T AO"
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div className="flex flex-col gap-1 text-xs">
                  <label className="font-semibold text-slate-700">Sistema ERP de Origem</label>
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
                <Input label="Empresa" value={erpCompany} onChange={(e) => setErpCompany(e.target.value)} />
                <Input label="Período (Ano / AAAA-MM)" value={erpPeriod} onChange={(e) => setErpPeriod(e.target.value)} />
                <Input label="Moeda" value={erpCurrency} onChange={(e) => setErpCurrency(e.target.value)} />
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
                  <Upload className="h-3.5 w-3.5" /> Importar Balancete / SAF-T AO
                </Button>
                <Button size="sm" variant="outline" loading={uploadingErp} onClick={() => void handleQuickDemoErp()}>
                  Testar Payload Normalizado ({erpSystem.toUpperCase()})
                </Button>
              </div>
            </Card>

            {/* Banking Connector Card */}
            <Card variant="panel" className="space-y-3">
              <CardHeader
                eyebrow="Banking Connector Service"
                title="Normalizador de Extractos & Open Banking"
                description="BAI · BFA · Standard Bank · Access Bank · Millennium Atlântico"
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div className="flex flex-col gap-1 text-xs">
                  <label className="font-semibold text-slate-700">Banco / Provedor</label>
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
                <Input label="IBAN / Conta" value={bankAccount} onChange={(e) => setBankAccount(e.target.value)} />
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
                  <Landmark className="h-3.5 w-3.5" /> Normalizar Extracto (.csv / .xlsx)
                </Button>
                {latestBank ? (
                  <div className="text-xs text-slate-700">
                    Saldo Canónico: <strong>{latestBank.balance.toLocaleString(intlLocale)} {latestBank.currency}</strong>
                  </div>
                ) : null}
              </div>
            </Card>
          </div>

          {/* Canonical Output Preview */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-6">
              <div className="mb-2 flex items-center justify-between">
                <CardHeader title="Último Output Canónico ERP (`GET /api/v1/connect/company/financials`)" />
                {latestErp ? (
                  <Button size="sm" className="bg-amber-400 text-slate-950 hover:bg-amber-300" onClick={() => void openApplyIpo()}>
                    <Send className="h-3.5 w-3.5" /> Injectar no /ipo
                  </Button>
                ) : null}
              </div>
              {latestErp ? (
                <pre className="max-h-72 overflow-auto rounded-xl bg-slate-950 p-3.5 text-[11px] text-emerald-300">
                  {JSON.stringify(latestErp, null, 2)}
                </pre>
              ) : (
                <p className="py-8 text-center text-xs text-slate-500">
                  Carregue um balancete ERP/SAF-T ou clique em &ldquo;Testar Payload Normalizado&rdquo; para ver o formato canónico.
                </p>
              )}
            </Card>

            <Card variant="panel" className="lg:col-span-6">
              <CardHeader title={`Histórico de Feeds Normalizados (${connectData?.feeds.length ?? 0})`} />
              <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
                {(connectData?.feeds ?? []).map((f) => (
                  <div key={f.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge variant={f.feed_kind === "erp" ? "info" : "success"}>{f.source_system.toUpperCase()}</Badge>
                        <span className="font-semibold text-slate-900">{f.company_name}</span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        Período {f.period_label} · Moeda {f.currency}
                      </p>
                    </div>
                    {f.feed_kind === "erp" ? (
                      <Button size="sm" variant="outline" onClick={() => void openApplyIpo(f.id)}>
                        Enviar p/ IPO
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
                  <label className="mb-1 block font-semibold text-slate-700">País</label>
                  <select
                    value={costCountry}
                    onChange={(e) => {
                      setCostCountry(e.target.value);
                      setCostProvince("ALL");
                    }}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    {COUNTRIES.map((c) => (
                      <option key={c.code} value={c.code}>{c.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Província / Praça</label>
                  <select
                    value={costProvince}
                    onChange={(e) => setCostProvince(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    <option value="ALL">Todas as Províncias</option>
                    {availableProvinces.map((p) => (
                      <option key={p} value={p}>{p}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Categoria</label>
                  <select
                    value={costCategory}
                    onChange={(e) => setCostCategory(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    <option value="all">Todas ({pricesData?.products?.length ?? 700})</option>
                    {(pricesData?.categories ?? []).map((cat) => (
                      <option key={cat.code} value={cat.code}>
                        {cat.label_pt}
                        {pricesData?.categoryCounts?.[cat.code] != null
                          ? ` (${pricesData.categoryCounts[cat.code]})`
                          : ""}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Pesquisar Item</label>
                  <input
                    type="text"
                    value={costSearch}
                    onChange={(e) => setCostSearch(e.target.value)}
                    placeholder="Cimento, solar, tractor, CFO..."
                    className="h-9 w-48 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Moeda</label>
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
                <Plus className="h-3.5 w-3.5" /> Registar Cotação Real
              </Button>
            </div>
          </Card>

          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="lg:col-span-8">
              <CardHeader
                title={`Preços de Mercado Verificados (${pricesData?.total ?? 0} referências)`}
                description="Clique num produto para inspeccionar a série histórica de inflação sectorial à direita."
              />
              <div className="max-h-[420px] overflow-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">Produto</th>
                      <th className="p-2 text-left">Praça</th>
                      <th className="p-2 text-right">Médio ({costCurrency})</th>
                      <th className="p-2 text-right">Mín – Máx</th>
                      <th className="p-2 text-center">Fontes</th>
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
                title={`Histórico: ${priceHistory?.product ?? selectedProduct}`}
                description={`Variação 6 meses (${priceHistory?.currency ?? costCurrency}): ${priceHistory?.periodChangePct ?? 0}%`}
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
                title="Gerador Dinâmico de Orçamento V-MICO"
                description="Calcula linhas WBS CAPEX/OPEX por fórmulas de capacidade usando os preços vivos validados do V-MICO e injecta directamente num projecto."
              />
              <div className="space-y-3 text-xs">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Template / Tipologia de Projecto</label>
                  <select value={cType} onChange={(e) => setCType(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
                    {budgetTemplates.map((t) => (
                      <option key={t.template_code} value={t.template_code}>
                        {t.name_pt} ({t.template_code})
                      </option>
                    ))}
                    {!budgetTemplates.some((t) => t.template_code === "water_factory") ? (
                      <option value="water_factory">Fábrica de Água & Dessalinização (water_factory)</option>
                    ) : null}
                    <option value="warehouse">Armazém Logístico & Cadeia de Frio</option>
                    <option value="clinic">Clínica Médica / Centro Diagnóstico</option>
                    <option value="hotel">Hotel & Complexo Turístico</option>
                    <option value="retail_store">Supermercado / Centro Comercial</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block font-semibold text-slate-700">País</label>
                    <select value={cCountry} onChange={(e) => setCCountry(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
                      {COUNTRIES.map((c) => <option key={c.code} value={c.code}>{c.label}</option>)}
                    </select>
                  </div>
                  <Input label="Província / Cidade" value={cProvince} onChange={(e) => setCProvince(e.target.value)} />
                </div>
                <div className="grid grid-cols-4 gap-2">
                  <Input label="Capacidade" type="number" value={cCapacity} onChange={(e) => setCCapacity(e.target.value)} />
                  <Input label="Área (m²)" type="number" value={cArea} onChange={(e) => setCArea(e.target.value)} />
                  <Input label="Equipa (nº)" type="number" value={cEmployees} onChange={(e) => setCEmployees(e.target.value)} />
                  <div>
                    <label className="mb-1 block font-semibold text-slate-700">Moeda</label>
                    <select value={cCurrency} onChange={(e) => setCCurrency(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2">
                      {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <Button className="w-full" loading={generatingDynamic} onClick={() => void handleGenerateDynamicBudget(false)}>
                    <Calculator className="h-4 w-4" /> Gerar WBS V-MICO
                  </Button>
                  <Button variant="outline" className="w-full" loading={estimatingCost} onClick={() => void handleEstimateCosting()}>
                    Estimar /costing
                  </Button>
                </div>

                {userProjects.length > 0 ? (
                  <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <label className="block font-semibold text-slate-700">
                      Injectar Itens Directamente num Projecto do Estúdio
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
                      <Send className="h-3.5 w-3.5" /> Gerar & Injectar no Projecto Seleccionado
                    </Button>
                  </div>
                ) : null}
              </div>
            </Card>

            <Card variant="panel" className="lg:col-span-7">
              <CardHeader
                title={
                  dynamicBudget
                    ? `${dynamicBudget.template_name} · Cap. ${dynamicBudget.capacity.toLocaleString(intlLocale)} ${dynamicBudget.capacity_unit}`
                    : costingResult
                      ? `${costingResult.projectTypeLabel} · ${costingResult.province} (${costingResult.country})`
                      : "Resultado do Gerador Dinâmico V-MICO"
                }
                description={
                  dynamicBudget
                    ? `Praça: ${dynamicBudget.province} (${dynamicBudget.country}) · Factor Regional: ${dynamicBudget.regional_logistics_factor}x · Preços vivos V-MICO`
                    : costingResult
                      ? `Factor Logístico Regional: ${costingResult.regionalLogisticsFactor}x · Potência Solar Ref.: ${costingResult.estimatedPowerKw} kW`
                      : "Seleccione um template (ex.: water_factory) e clique em Gerar WBS V-MICO"
                }
              />

              {dynamicBudget ? (
                <div className="space-y-3">
                  <div className="grid gap-2.5 sm:grid-cols-3">
                    <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-amber-300">CAPEX Dinâmico V-MICO</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {dynamicBudget.capex_total.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                      </p>
                      <p className="text-[10px] text-slate-200">{dynamicBudget.capex_items.length} linhas WBS CAP-*</p>
                    </div>
                    <div className="rounded-xl bg-emerald-800 p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-emerald-200">OPEX Anual (Ano 1)</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {dynamicBudget.opex_annual_total.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {dynamicBudget.currency}
                      </p>
                      <p className="text-[10px] text-emerald-100">{dynamicBudget.opex_items.length} linhas WBS OPE-*</p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="font-semibold uppercase text-slate-500">Orçamento Ano 1 Total</p>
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
                        Criar Novo Projecto com Este Orçamento <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </div>
                </div>
              ) : !costingResult ? (
                <div className="flex h-52 flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-500">
                  <Building2 className="mb-2 h-8 w-8 text-[#0B2265]/40" />
                  Gere aqui um orçamento paramétrico auditável por fórmulas (`/budget/generate`) e lance ou injecte num projecto.
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="grid gap-2.5 sm:grid-cols-4">
                    <div className="rounded-xl bg-[#0B2265] p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-amber-300">CAPEX Total Estimado</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {(costingResult.capexTotal ?? costingResult.totalCost).toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                      <p className="text-[10px] text-slate-200">{costingResult.costPerM2.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} / m²</p>
                    </div>
                    <div className="rounded-xl bg-emerald-800 p-3 text-white">
                      <p className="text-[10px] font-semibold uppercase text-emerald-200">OPEX Anual (Ano 1)</p>
                      <p className="mt-1 text-lg font-bold tabular-nums">
                        {(costingResult.opexTotalAnnual ?? costingResult.laborCost).toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                      <p className="text-[10px] text-emerald-100">Pessoal · Energia · Insumos</p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">Construção Civil</p>
                      <p className="mt-1 font-bold text-slate-900 tabular-nums">
                        {costingResult.constructionCost.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {costingResult.currency}
                      </p>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <p className="text-slate-500">Equipamentos & Linhas</p>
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
                        Criar Projecto com Este Orçamento <ArrowRight className="h-3.5 w-3.5" />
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
              title="Chaves de API (`X-Viabiliza-Api-Key`) & Metering"
              description="Integre ERPs, sistemas bancários e dashboards BI directamente no Gateway ViabilizA+."
            />
            <div className="flex gap-2">
              <Input label="" placeholder="Nome da integração (ex.: Core Bancário BAI / ERP Primavera)" value={newKeyName} onChange={(e) => setNewKeyName(e.target.value)} />
              <Button size="sm" loading={creatingKey} onClick={() => void handleCreateApiKey()} className="mt-1 shrink-0">
                <KeyRound className="h-3.5 w-3.5" /> Gerar Chave
              </Button>
            </div>
            {plainKeyOnce ? (
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs">
                <p className="font-bold text-amber-950">Copie esta chave agora (exibida apenas uma vez):</p>
                <div className="mt-1 flex items-center justify-between gap-2 rounded bg-white px-2.5 py-1.5 font-mono text-[11px]">
                  <span className="truncate">{plainKeyOnce}</span>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard.writeText(plainKeyOnce);
                      toast.success("Chave copiada");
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
                      <Badge variant={k.is_active ? "success" : "danger"}>{k.is_active ? "Activa" : "Revogada"}</Badge>
                    </div>
                    <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                      {k.key_prefix}... · {k.requests_count} chamadas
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
              eyebrow="Documentação Rápida (cURL)"
              title="Endpoints Públicos Autenticados"
              description="Pronto para consumir Cost DB, Orçamentador e Financials Canónicos"
            />
            <pre className="overflow-x-auto rounded-xl bg-slate-950 p-4 text-[11px] leading-relaxed text-slate-200">
{`# 1. Consultar Preços Regionais (Africa Cost DB)
curl -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
  "https://api.viabiliza-africa.com/api/v1/prices?country=AO&product=cimento_50kg&province=Luanda"

# 2. Consultar Histórico de Preços (6 Meses)
curl -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
  "https://api.viabiliza-africa.com/api/v1/prices/history?product=cimento_50kg&country=AO"

# 3. Orçamentação Paramétrica de Projecto
curl -X POST -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
  -H "Content-Type: application/json" \\
  -d '{"projectType":"factory","country":"AO","location":"Huambo","area":5000,"employees":120}' \\
  "https://api.viabiliza-africa.com/api/v1/project/costing"

# 4. Financials Canónicos Normalizados (ERP Connect)
curl -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
  "https://api.viabiliza-africa.com/api/v1/connect/company/financials"

# 5. V-MICO: Ingestão de Linhas de Fatura ERP (Mapeamento + Z-Score/IQR)
curl -X POST -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
  -H "Content-Type: application/json" \\
  -d '{"invoice_number":"FA-101","country":"AO","province":"Luanda","currency":"AOA","items":[{"description":"Cimento CEM II","quantity":100,"unit_price":6200}]}' \\
  "https://api.viabiliza-africa.com/api/v1/erp/import"

# 6. V-MICO: Benchmark Cruzado (ERP vs Numbeo vs World Bank ICP)
curl -H "X-Viabiliza-Api-Key: SUA_CHAVE" \\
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
                  <label className="mb-1 block font-semibold text-slate-700">Item / Termo Livre (Mapping Engine)</label>
                  <input
                    type="text"
                    value={bmQuery}
                    onChange={(e) => setBmQuery(e.target.value)}
                    placeholder="Ex.: cimento_50kg, cement, diesel, solar..."
                    className="h-9 w-64 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">País</label>
                  <select
                    value={costCountry}
                    onChange={(e) => {
                      setCostCountry(e.target.value);
                      setCostProvince("ALL");
                    }}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-2.5"
                  >
                    {COUNTRIES.map((c) => <option key={c.code} value={c.code}>{c.label}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Cidade / Província</label>
                  <select value={costProvince} onChange={(e) => setCostProvince(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5">
                    <option value="ALL">Todas</option>
                    {availableProvinces.map((p) => <option key={p} value={p}>{p}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Moeda</label>
                  <select value={costCurrency} onChange={(e) => setCostCurrency(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5">
                    {["AOA", "USD", "ZAR", "EUR", "MZN"].map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <Button size="sm" onClick={() => void loadVmicoBenchmarks()}>
                  <Activity className="h-3.5 w-3.5" /> Consultar Benchmark
                </Button>
                <Button size="sm" variant="outline" loading={exportingPdf} onClick={() => void handleExportVmicoPdf()}>
                  <Download className="h-3.5 w-3.5" /> PDF Mercado V-MICO
                </Button>
                <Button size="sm" variant="outline" loading={syncingExternal} onClick={() => void handleSyncExternalBenchmarks()}>
                  <RefreshCw className="h-3.5 w-3.5" /> Sincronizar WB ICP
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
                      <p className="text-[11px] font-semibold uppercase text-slate-500">{idx.label_pt}</p>
                      <Badge variant={idx.cumulative_change_pct >= 0 ? "warning" : "success"}>
                        {idx.cumulative_change_pct >= 0 ? "+" : ""}
                        {idx.cumulative_change_pct}%
                      </Badge>
                    </div>
                    <p className="mt-1 text-xl font-extrabold text-[#0B2265] tabular-nums">
                      {idx.current_index.toFixed(2)} <span className="text-xs font-normal text-slate-500">pts (Base 100)</span>
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      Janela: {sectorIndices.base_month ?? "—"} → {sectorIndices.latest_month ?? "—"} · {sectorIndices.country} ({sectorIndices.currency})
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
                <p className="text-[11px] font-semibold uppercase text-slate-500">Média ERP Real</p>
                <p className="mt-1 text-lg font-extrabold text-[#0B2265] tabular-nums">
                  {bmDetail.erp_average != null
                    ? `${bmDetail.erp_average.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${bmDetail.currency}`
                    : "Sem faturas ERP"}
                </p>
                <p className="text-[11px] text-slate-500">
                  {bmDetail.erp_min != null ? `Min ${bmDetail.erp_min} · Max ${bmDetail.erp_max}` : bmDetail.product_name}
                </p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Mercado Validado</p>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.market_average.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">Mediana: {bmDetail.market_median.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Referência Numbeo</p>
                  <Badge variant={bmDetail.numbeo_source === "numbeo_live_api" ? "success" : "default"}>
                    {bmDetail.numbeo_source === "numbeo_live_api" ? "API Live" : "Modelo Cidade"}
                  </Badge>
                </div>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.numbeo.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">Desvio: {bmDetail.deviation_numbeo != null ? `${bmDetail.deviation_numbeo > 0 ? "+" : ""}${bmDetail.deviation_numbeo}%` : "—"}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Equivalente World Bank ICP</p>
                  <Badge variant={bmDetail.icp_source === "wb_icp_live" ? "success" : "default"}>
                    {bmDetail.icp_source === "wb_icp_live" ? `WB Live ${bmDetail.icp_year ?? ""}` : "Paramétrico"}
                  </Badge>
                </div>
                <p className="mt-1 text-lg font-extrabold text-slate-900 tabular-nums">
                  {bmDetail.icp.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {bmDetail.currency}
                </p>
                <p className="text-[11px] text-slate-500">Desvio ICP: {bmDetail.deviation_icp != null ? `${bmDetail.deviation_icp > 0 ? "+" : ""}${bmDetail.deviation_icp}%` : "—"}</p>
              </Card>
              <Card variant="panel" className="p-3.5">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Score de Confiança & Qualidade</p>
                <p className="mt-1 text-lg font-extrabold text-emerald-700 tabular-nums">
                  {Math.round(bmDetail.confidence_score * 100)}%
                </p>
                <p className="text-[11px] text-slate-500">
                  {bmDetail.valid_count} válidas · {bmDetail.suspect_count} suspeitas · {bmDetail.outlier_count} outliers
                </p>
              </Card>
            </div>
          ) : null}

          {/* Grid Importação ERP + Tabela Benchmark Âncora */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card variant="panel" className="space-y-3 lg:col-span-6">
              <CardHeader
                eyebrow="POST /api/v1/erp/import"
                title="Ingestão de Linhas de Faturas ERP"
                description="Mapeamento semântico de descrições, anonimização de fornecedor e filtro automático Z-Score + IQR."
              />
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Input label="Nº Fatura" value={invNumber} onChange={(e) => setInvNumber(e.target.value)} />
                <Input label="Fornecedor (privado do tenant)" value={invSupplier} onChange={(e) => setInvSupplier(e.target.value)} />
              </div>
              <div className="text-xs">
                <label className="mb-1 block font-semibold text-slate-700">Linhas da Fatura (`items[]` JSON)</label>
                <textarea
                  rows={7}
                  value={invLinesJson}
                  onChange={(e) => setInvLinesJson(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300"
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Button size="sm" loading={importingInvoice} onClick={() => void handleImportErpInvoice()}>
                  <FileSpreadsheet className="h-3.5 w-3.5" /> Processar Fatura & Alimentar V-MICO
                </Button>
                <span className="text-[11px] text-slate-500">Histórico privado: {erpInvoices.length} faturas</span>
              </div>

              {lastInvoiceResult ? (
                <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                  <div className="flex items-center justify-between font-semibold text-[#0B2265]">
                    <span>Resultado {lastInvoiceResult.invoice_number}</span>
                    <span>
                      {lastInvoiceResult.mapped_lines}/{lastInvoiceResult.total_lines} mapeadas · {lastInvoiceResult.outliers_flagged} outliers
                    </span>
                  </div>
                  <div className="max-h-48 space-y-1.5 overflow-y-auto">
                    {lastInvoiceResult.lines.map((ln, idx) => (
                      <div key={`${ln.description}-${idx}`} className="flex items-center justify-between rounded bg-white px-2.5 py-1.5">
                        <div>
                          <p className="font-semibold text-slate-900">{ln.description}</p>
                          <p className="text-[10px] text-slate-500">
                            → {ln.product_code ?? "Não mapeado"} ({Math.round(ln.mapping_confidence * 100)}%) · Z={ln.z_score}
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
                title={`Matriz Benchmark ${costCountry} (${costCurrency})`}
                description="Clique num item para inspeccionar desvios ERP vs ICP/Numbeo e anomalias detectadas."
              />
              <div className="max-h-[420px] overflow-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">Item Mestre</th>
                      <th className="p-2 text-right">Mercado</th>
                      <th className="p-2 text-right">Numbeo</th>
                      <th className="p-2 text-right">ICP</th>
                      <th className="p-2 text-center">Confiança</th>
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
                    <ShieldAlert className="h-3.5 w-3.5" /> Anomalias Filtradas ({bmDetail.anomalies.length})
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
                title={`Previsão de Preço 6M — ${priceForecast?.product_name ?? bmQuery}`}
                description={
                  priceForecast
                    ? `Variação projectada: ${priceForecast.expected_change_pct >= 0 ? "+" : ""}${priceForecast.expected_change_pct}% · Volatilidade residual: ${priceForecast.residual_volatility_pct}%`
                    : "Banda de confiança 85% calculada em NumPy + âncora inflacionária AEO"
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
                        Banda: {pt.lower_bound.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} – {pt.upper_bound.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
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
                title="Simulador de Previsão de Vendas (12 Meses)"
                description="Cruza previsão de preço, rampa comercial, sazonalidade regional e crescimento do PIB AEO."
              />
              <div className="flex flex-wrap items-end gap-2 text-xs">
                <Input
                  label={`Volume Base Mensal (${bmDetail?.unit ?? "un"})`}
                  type="number"
                  value={salesVolume}
                  onChange={(e) => setSalesVolume(e.target.value)}
                />
                <Button size="sm" loading={loadingSales} onClick={() => void handleSimulateSalesForecast()}>
                  <TrendingUp className="h-3.5 w-3.5" /> Projectar Receita 12M
                </Button>
              </div>
              {salesForecast ? (
                <div className="space-y-2.5 text-xs">
                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded-lg bg-slate-100 p-2.5">
                      <p className="text-[10px] font-semibold uppercase text-slate-500">Volume Anual Previsto</p>
                      <p className="text-base font-extrabold text-[#0B2265] tabular-nums">
                        {salesForecast.total_predicted_volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}
                      </p>
                    </div>
                    <div className="rounded-lg bg-emerald-50 p-2.5">
                      <p className="text-[10px] font-semibold uppercase text-emerald-700">Receita Anual Prevista</p>
                      <p className="text-base font-extrabold text-emerald-900 tabular-nums">
                        {salesForecast.total_predicted_revenue.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} {salesForecast.currency}
                      </p>
                    </div>
                  </div>
                  <div className="max-h-44 space-y-1 overflow-y-auto">
                    {salesForecast.forecast.slice(0, 6).map((sf) => (
                      <div key={sf.forecast_ym} className="flex items-center justify-between rounded border border-slate-100 px-2.5 py-1.5">
                        <span className="font-mono font-semibold text-slate-700">
                          {sf.forecast_ym} <span className="text-[10px] text-slate-400">({sf.predicted_volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })} un)</span>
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
                  Indique o volume mensal estimado e clique em &ldquo;Projectar Receita 12M&rdquo; para gerar o SalesForecast.
                </p>
              )}
            </Card>
          </div>
        </div>
      ) : null}

      {/* Modal Aplicar Feed Connect ao /ipo */}
      <Modal open={showIpoModal} onClose={() => setShowIpoModal(false)} title="Injectar Financials Canónicos no Módulo /ipo">
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">Seleccione o mandato IPO de destino para importar este exercício normalizado e recalcular o DCF & Múltiplos:</p>
          <select value={targetMandateId} onChange={(e) => setTargetMandateId(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5">
            {mandates.map((m) => (
              <option key={m.id} value={m.id}>{m.company_name} ({m.exchange_code} · {m.currency})</option>
            ))}
          </select>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowIpoModal(false)}>Cancelar</Button>
            <Button size="sm" loading={applyingIpo} onClick={() => void handleApplyIpo()}>Importar & Recalcular</Button>
          </div>
        </div>
      </Modal>

      {/* Modal Registar Preço Real */}
      <Modal open={showContributeModal} onClose={() => setShowContributeModal(false)} title="Registar Nova Cotação na Africa Cost DB">
        <div className="space-y-3 text-xs">
          <Input label="Produto" value={selectedProduct} disabled />
          <div className="grid grid-cols-2 gap-2">
            <Input label="Província" value={newPxProv} onChange={(e) => setNewPxProv(e.target.value)} />
            <Input label={`Preço (${costCurrency})`} type="number" value={newPxVal} onChange={(e) => setNewPxVal(e.target.value)} />
          </div>
          <Input label="Fornecedor / Fonte" value={newPxSupplier} onChange={(e) => setNewPxSupplier(e.target.value)} placeholder="Ex.: Bricomat / Pró-forma verificada" />
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowContributeModal(false)}>Cancelar</Button>
            <Button size="sm" loading={savingPrice} onClick={() => void handleContributePrice()}>Guardar na Cost DB</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
