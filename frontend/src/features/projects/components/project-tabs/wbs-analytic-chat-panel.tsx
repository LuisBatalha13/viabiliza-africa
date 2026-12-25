"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { MessageSquare, CheckCircle2, Coins, Download, ExternalLink, Layers, Send, SlidersHorizontal, User } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { useConfirmDialog } from "@/components/ui/confirm-modal";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ingestionApi } from "@/lib/api/ingestion-api";
import { ApiError } from "@/lib/api/http-client";
import type {
  WbsInventoryItem,
  WbsItemKind,
} from "@/lib/types/ingestion";
import type { Project } from "@/lib/types/project";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
}

interface WbsAnalyticChatPanelProps {
  project: Project;
  canEdit: boolean;
  existingCostItemsCount: number;
  onCommitted: () => Promise<void> | void;
}

const QUICK_ARCHETYPES: Array<{ key: string; labelPt: string; labelEn: string; labelFr: string }> = [
  {
    key: "desalination_swro",
    labelPt: "Dessalinização SWRO + Universidade",
    labelEn: "Desalination SWRO + University",
    labelFr: "Dessalement SWRO + Université",
  },
  {
    key: "agroindustry_milling",
    labelPt: "Agroindústria / Moagem",
    labelEn: "Agro-Milling Plant",
    labelFr: "Agro-industrie / Minoterie",
  },
  {
    key: "fintech_digital_payments",
    labelPt: "Fintech (Aviso BNA 4/25)",
    labelEn: "Fintech & Digital Payments",
    labelFr: "Fintech & Paiements Numériques",
  },
  {
    key: "solar_energy",
    labelPt: "Energia Solar + BESS",
    labelEn: "Solar PV + BESS Storage",
    labelFr: "Énergie Solaire + BESS",
  },
  {
    key: "agriculture_pivot",
    labelPt: "Agricultura Irrigada / Pivô",
    labelEn: "Mechanized Pivot Farming",
    labelFr: "Agriculture Irriguée / Pivot",
  },
];

function computeSummary(items: WbsInventoryItem[]) {
  const active = items.filter((i) => i.selected !== false);
  const byKind = (k: WbsItemKind) => active.filter((i) => i.item_kind === k);
  const sumKind = (k: WbsItemKind) =>
    byKind(k).reduce((acc, row) => acc + Number(row.total_price ?? 0), 0);

  return {
    selectedCount: active.length,
    capexCount: byKind("capex").length,
    opexCount: byKind("opex").length,
    productCount: byKind("product").length,
    pricedCount: active.filter((i) => i.unit_price !== null && i.unit_price !== undefined).length,
    capexTotal: sumKind("capex"),
    opexTotal: sumKind("opex"),
    revenueTotal: sumKind("product"),
  };
}

export function WbsAnalyticChatPanel({
  project,
  canEdit,
  existingCostItemsCount,
  onCommitted,
}: WbsAnalyticChatPanelProps) {
  const { locale, intlLocale } = useI18n();
  const { confirmAction, confirmModalElement } = useConfirmDialog();
  const lang: "pt" | "en" | "fr" =
    locale === "en" ? "en" : locale === "fr" ? "fr" : "pt";

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [wbsItems, setWbsItems] = useState<WbsInventoryItem[]>([]);
  const [blueprintTitle, setBlueprintTitle] = useState("");
  const [activeKind, setActiveKind] = useState<WbsItemKind>("capex");
  const [loadingChat, setLoadingChat] = useState(false);
  const [pricing, setPricing] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [sourcesConsulted, setSourcesConsulted] = useState<string[]>([]);
  const initCalledRef = useRef(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const fmtMoney = (val: number | null | undefined) => {
    const n = Number(val ?? 0);
    try {
      return new Intl.NumberFormat(intlLocale, {
        style: "currency",
        currency: project.currency || "AOA",
        maximumFractionDigits: 2,
      }).format(Number.isFinite(n) ? n : 0);
    } catch {
      return `${n.toFixed(2)} ${project.currency}`;
    }
  };

  useEffect(() => {
    if (initCalledRef.current) return;
    initCalledRef.current = true;
    void handleLoadBlueprint(null, `${project.name} ${project.sector}`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [project.id]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleLoadBlueprint(blueprintKey: string | null, initialMsg?: string) {
    setLoadingChat(true);
    try {
      const res = await ingestionApi.converseWbsInventory(project.id, {
        message: initialMsg || "",
        blueprint_key: blueprintKey,
        language: lang,
      });
      setWbsItems(res.items);
      setBlueprintTitle(res.blueprint_title);
      setSourcesConsulted([]);
      setMessages((prev) => [
        ...prev,
        ...(blueprintKey
          ? [
              {
                id: `u-${Date.now()}`,
                role: "user" as const,
                text: tri(
                  locale,
                  `Carregar blueprint EAC/WBS: ${blueprintKey}`,
                  `Load WBS blueprint: ${blueprintKey}`,
                  `Charger le modèle WBS : ${blueprintKey}`,
                ),
              },
            ]
          : []),
        {
          id: `a-${Date.now() + 1}`,
          role: "assistant",
          text: res.reply,
        },
      ]);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao iniciar inventariação EAC/WBS",
              "Error initializing WBS inventory",
              "Erreur lors du chargement de l'inventaire WBS",
            ),
      );
    } finally {
      setLoadingChat(false);
    }
  }

  async function handleSendPrompt(e?: React.FormEvent) {
    if (e) e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loadingChat) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoadingChat(true);

    try {
      const res = await ingestionApi.converseWbsInventory(project.id, {
        message: trimmed,
        current_items: wbsItems,
        language: lang,
      });
      setWbsItems(res.items);
      setBlueprintTitle(res.blueprint_title);
      setMessages((prev) => [
        ...prev,
        { id: `a-${Date.now() + 1}`, role: "assistant", text: res.reply },
      ]);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro no chat analítico",
              "Analytical chat error",
              "Erreur du chat analytique",
            ),
      );
    } finally {
      setLoadingChat(false);
    }
  }

  async function handlePriceViaScraping() {
    if (!wbsItems.length || pricing) return;
    setPricing(true);
    try {
      const res = await ingestionApi.priceWbsInventory(project.id, {
        items: wbsItems,
        use_live_scraping: true,
      });
      setWbsItems(res.items);
      setSourcesConsulted(res.sources_consulted);
      const pricedSummary = computeSummary(res.items);
      setMessages((prev) => [
        ...prev,
        {
          id: `p-${Date.now()}`,
          role: "assistant",
          text: tri(
            locale,
            `Precificação concluída para **${pricedSummary.pricedCount} itens** via Scraping, Africa Cost DB & referências (${res.sources_consulted.slice(0, 6).join(", ")}):\n• **CAPEX Total:** ${fmtMoney(pricedSummary.capexTotal)}\n• **OPEX Anual:** ${fmtMoney(pricedSummary.opexTotal)}\n• **Receita Produtos Ano 1:** ${fmtMoney(pricedSummary.revenueTotal)}\n\nReveja ou ajuste qualquer preço na grelha e clique em **2. Transferir para Orçamento & Viabilidade**.`,
            `Pricing completed across **${pricedSummary.pricedCount}** lines using ${res.sources_consulted.join(", ") || "market references"}.\n• CAPEX: ${fmtMoney(pricedSummary.capexTotal)}\n• OPEX (yr): ${fmtMoney(pricedSummary.opexTotal)}\n• Products Revenue (Yr 1): ${fmtMoney(pricedSummary.revenueTotal)}`,
            `Chiffrage terminé pour **${pricedSummary.pricedCount} postes** via ${res.sources_consulted.slice(0, 6).join(", ") || "références de marché"} :\n• **CAPEX Total :** ${fmtMoney(pricedSummary.capexTotal)}\n• **OPEX Annuel :** ${fmtMoney(pricedSummary.opexTotal)}\n• **Recettes Produits (An 1) :** ${fmtMoney(pricedSummary.revenueTotal)}\n\nVérifiez les prix dans le tableau puis cliquez sur **2. Transférer vers Budget & Viabilité**.`,
          ),
        },
      ]);
      toast.success(
        tri(
          locale,
          "Listagem EAC/WBS precificada com sucesso!",
          "Analytical WBS priced successfully",
          "Structure WBS chiffrée avec succès !",
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Falha ao precificar EAC/WBS",
              "Failed to price WBS inventory",
              "Échec du chiffrage WBS",
            ),
      );
    } finally {
      setPricing(false);
    }
  }

  async function handleCommitToViability() {
    const active = wbsItems.filter((i) => i.selected !== false);
    if (!active.length || committing) return;
    const unpriced = active.some((i) => i.unit_price === null || i.unit_price === undefined);
    if (unpriced) {
      toast.error(
        tri(
          locale,
          "Execute primeiro o passo «1. Precificar via Scraping & APIs» antes de transferir.",
          "Please run step 1 (Price via Scraping & APIs) before committing.",
          "Veuillez d'abord exécuter l'étape « 1. Chiffrer via Scraping & APIs » avant de transférer.",
        ),
      );
      return;
    }

    let replaceExisting = false;
    if (existingCostItemsCount > 0) {
      replaceExisting = await confirmAction({
        message: tri(
          locale,
          `O projecto já possui ${existingCostItemsCount} itens de custo. Substituí-los por esta EAC/WBS (${active.length} itens)?`,
          `Project currently has ${existingCostItemsCount} cost items. Replace them with this analytical WBS (${active.length} items)?`,
          `Le projet contient déjà ${existingCostItemsCount} postes de coûts. Les remplacer par ce WBS analytique (${active.length} postes) ?`,
        ),
        confirmLabel: tri(locale, "Substituir", "Replace", "Remplacer"),
        danger: true,
      });
    }

    setCommitting(true);
    try {
      const res = await ingestionApi.commitWbsInventory(project.id, {
        items: wbsItems,
        replace_existing: replaceExisting || existingCostItemsCount === 0,
        generate_budget: true,
      });
      toast.success(
        tri(
          locale,
          `Transferidos ${res.committed_cost_items} itens CAPEX/OPEX + ${res.committed_products} produtos para Orçamento & Viabilidade!`,
          `Committed ${res.committed_cost_items} CAPEX/OPEX items & ${res.committed_products} revenue products!`,
          `${res.committed_cost_items} postes CAPEX/OPEX et ${res.committed_products} produits transférés vers Budget & Viabilité !`,
        ),
      );
      setMessages((prev) => [
        ...prev,
        {
          id: `c-${Date.now()}`,
          role: "assistant",
          text: tri(
            locale,
            `Integração concluída: **${res.committed_cost_items} itens CAPEX/OPEX** gravados (com Orçamento rastreável) e **${res.committed_products} Produtos Comerciais** injectados como fluxos de receita do Estudo de Viabilidade. Já pode calcular os indicadores na aba **Análise**.`,
            `Committed **${res.committed_cost_items}** CAPEX/OPEX cost items and **${res.committed_products}** commercial revenue lines. Open the **Analysis** tab to calculate IRR/NPV.`,
            `Intégration terminée : **${res.committed_cost_items} postes CAPEX/OPEX** enregistrés et **${res.committed_products} produits commerciaux** injectés en recettes. Ouvrez l'onglet **Analyse** pour calculer le TRI/VAN.`,
          ),
        },
      ]);
      await onCommitted();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao transferir para o orçamento",
              "Error committing to budget",
              "Erreur lors du transfert au budget",
            ),
      );
    } finally {
      setCommitting(false);
    }
  }

  async function handleExportXlsx() {
    if (!wbsItems.length || exporting) return;
    setExporting(true);
    try {
      const { blob, filename } = await ingestionApi.exportWbsInventoryXlsx(project.id, wbsItems);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || "eac_wbs_viabiliza.xlsx";
      a.click();
      URL.revokeObjectURL(url);
      toast.success(
        tri(
          locale,
          "Estrutura EAC/WBS exportada para Excel (.xlsx)",
          "ERP Excel exported",
          "Structure WBS exportée en Excel (.xlsx)",
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao exportar Excel EAC/WBS",
              "Error exporting WBS Excel",
              "Erreur d'export Excel WBS",
            ),
      );
    } finally {
      setExporting(false);
    }
  }

  function updateItemField(
    code: string,
    patch: Partial<Pick<WbsInventoryItem, "selected" | "quantity" | "unit_price" | "unit">>,
  ) {
    setWbsItems((prev) =>
      prev.map((row) => {
        if (row.code !== code) return row;
        const next = { ...row, ...patch };
        if (next.unit_price !== null && next.unit_price !== undefined) {
          next.total_price = Number((Number(next.quantity || 0) * Number(next.unit_price || 0)).toFixed(2));
          if (patch.unit_price !== undefined) {
            next.price_source = "manual";
            next.price_source_label = tri(locale, "Ajuste manual", "Manual adjustment", "Ajustement manuel");
          }
        }
        return next;
      }),
    );
  }

  const summary = useMemo(() => computeSummary(wbsItems), [wbsItems]);

  const groupedActiveItems = useMemo(() => {
    const filtered = wbsItems.filter((i) => i.item_kind === activeKind);
    const groups: Array<{ sectionCode: string; sectionTitle: string; rows: WbsInventoryItem[] }> = [];
    const map = new Map<string, { sectionCode: string; sectionTitle: string; rows: WbsInventoryItem[] }>();
    for (const row of filtered) {
      const k = `${row.section_code}::${row.section_title}`;
      let grp = map.get(k);
      if (!grp) {
        grp = { sectionCode: row.section_code, sectionTitle: row.section_title, rows: [] };
        map.set(k, grp);
        groups.push(grp);
      }
      grp.rows.push(row);
    }
    return groups;
  }, [wbsItems, activeKind]);

  return (
    <Card variant="panel" className="space-y-4">
      <CardHeader
        compact
        eyebrow="EAC / WBS · SAP · ODOO · DYNAMICS 365"
        title={tri(
          locale,
          "Inventariação dos OPEX e CAPEX analítica",
          "Analytical OPEX, CAPEX & Products Inventory Chat",
          "Inventaire Analytique OPEX, CAPEX & Produits",
        )}
        description={
          blueprintTitle ||
          tri(
            locale,
            "Gere códigos normalizados (CAP-*, OPE-*, PRD-*), precifique via Scraping & APIs e alimente diretamente o orçamento e o estudo de viabilidade.",
            "Generate normalized WBS codes (CAP-*, OPE-*, PRD-*), price via Scraping & APIs, and feed your feasibility study.",
            "Générez des codes WBS normalisés (CAP-*, OPE-*, PRD-*), chiffrez via Scraping & APIs et alimentez votre étude de viabilité.",
          )
        }
        action={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              loading={exporting}
              disabled={!wbsItems.length}
              onClick={() => void handleExportXlsx()}
            >
              <Download className="h-4 w-4" />{" "}
              {tri(locale, "Exportar EAC .xlsx", "Export WBS .xlsx", "Exporter WBS .xlsx")}
            </Button>
            {canEdit ? (
              <>
                <Button
                  variant="secondary"
                  size="sm"
                  loading={pricing}
                  disabled={!wbsItems.length}
                  onClick={() => void handlePriceViaScraping()}
                >
                  <Coins className="h-4 w-4" />{" "}
                  {tri(
                    locale,
                    "1. Precificar via Scraping & APIs",
                    "1. Price via Scraping & APIs",
                    "1. Chiffrer via Scraping & APIs",
                  )}
                </Button>
                <Button
                  size="sm"
                  loading={committing}
                  disabled={!wbsItems.length || summary.pricedCount === 0}
                  onClick={() => void handleCommitToViability()}
                >
                  <CheckCircle2 className="h-4 w-4" />{" "}
                  {tri(
                    locale,
                    "2. Transferir para Orçamento & Viabilidade",
                    "2. Send to Budget & Viability",
                    "2. Transférer vers Budget & Viabilité",
                  )}
                </Button>
              </>
            ) : null}
          </div>
        }
      />

      {/* Sumário executivo ao vivo */}
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        <div className="rounded-lg border border-slate-200 bg-slate-50/80 p-2.5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            CAPEX (CAP-*)
          </p>
          <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
            {summary.pricedCount > 0
              ? fmtMoney(summary.capexTotal)
              : `${summary.capexCount} ${tri(locale, "itens", "items", "postes")}`}
          </p>
          <p className="text-[11px] text-slate-500">
            {summary.capexCount} {tri(locale, "rubricas ativas", "active lines", "lignes actives")}
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50/80 p-2.5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            {tri(locale, "OPEX Anual (OPE-*)", "Annual OPEX (OPE-*)", "OPEX Annuel (OPE-*)")}
          </p>
          <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
            {summary.pricedCount > 0
              ? fmtMoney(summary.opexTotal)
              : `${summary.opexCount} ${tri(locale, "itens", "items", "postes")}`}
          </p>
          <p className="text-[11px] text-slate-500">
            {summary.opexCount} {tri(locale, "rubricas ativas", "active lines", "lignes actives")}
          </p>
        </div>
        <div className="rounded-lg border border-teal-200 bg-teal-50/60 p-2.5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-teal-800">
            {tri(locale, "Produtos Comerciais (PRD-*)", "Commercial Products (PRD-*)", "Produits Commerciaux (PRD-*)")}
          </p>
          <p className="mt-0.5 text-sm font-bold text-teal-900 tabular-nums">
            {summary.pricedCount > 0
              ? fmtMoney(summary.revenueTotal)
              : `${summary.productCount} ${tri(locale, "produtos", "products", "produits")}`}
          </p>
          <p className="text-[11px] text-teal-700">
            {summary.productCount} {tri(locale, "linhas de receita", "revenue lines", "lignes de recettes")}
          </p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50/80 p-2.5">
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            {tri(locale, "Cobertura de Cotações", "Pricing Coverage", "Couverture des Prix")}
          </p>
          <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
            {summary.pricedCount} / {summary.selectedCount}
          </p>
          <p className="truncate text-[11px] text-slate-500">
            {sourcesConsulted.length
              ? `${sourcesConsulted.length} ${tri(locale, "fonte(s)", "source(s)", "source(s)")}`
              : tri(locale, "Pronto para precificar", "Ready for step 1", "Prêt pour l'étape 1")}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Coluna Esquerda — Chat Conversacional */}
        <div className="flex flex-col rounded-xl border border-[var(--border-subtle)] bg-white lg:col-span-5">
          <div className="border-b border-slate-100 px-3.5 py-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
                <SlidersHorizontal className="h-4 w-4 text-teal-600" />
                {tri(locale, "Assistente Analítico EAC/WBS", "WBS Engineering Assistant", "Assistant Analytique WBS")}
              </div>
              <Badge variant="info">{project.currency}</Badge>
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {QUICK_ARCHETYPES.map((arch) => (
                <button
                  key={arch.key}
                  type="button"
                  disabled={loadingChat}
                  onClick={() => void handleLoadBlueprint(arch.key)}
                  className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-700 transition hover:border-emerald-600 hover:bg-teal-50 hover:text-teal-900"
                >
                  {tri(locale, arch.labelPt, arch.labelEn, arch.labelFr)}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-[380px] min-h-[260px] flex-1 space-y-3 overflow-y-auto p-3.5 text-xs">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex items-start gap-2 ${
                  m.role === "user" ? "flex-row-reverse" : ""
                }`}
              >
                <div
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${
                    m.role === "user"
                      ? "bg-[#0B2265] text-white"
                      : "bg-teal-100 text-teal-800"
                  }`}
                >
                  {m.role === "user" ? (
                    <User className="h-3.5 w-3.5" />
                  ) : (
                    <MessageSquare className="h-3.5 w-3.5" />
                  )}
                </div>
                <div
                  className={`max-w-[85%] whitespace-pre-line rounded-xl px-3 py-2 leading-relaxed ${
                    m.role === "user"
                      ? "bg-[#0B2265] text-white"
                      : "border border-slate-200 bg-slate-50 text-slate-800"
                  }`}
                >
                  {m.text}
                </div>
              </div>
            ))}
            {loadingChat ? (
              <div className="text-[11px] italic text-slate-400">
                {tri(
                  locale,
                  "A estruturar EAC/WBS analítica...",
                  "Structuring analytical WBS...",
                  "Structuration du WBS analytique...",
                )}
              </div>
            ) : null}
            <div ref={chatEndRef} />
          </div>

          <form
            onSubmit={handleSendPrompt}
            className="border-t border-slate-100 p-2.5"
          >
            <div className="flex gap-2">
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={tri(
                  locale,
                  "Ex.: «escalar 2x», «adicionar bomba 2 un capex», «remover CAP-9001»",
                  "e.g. 'scale 2x', 'add solar pump 2 un capex', 'remove CAP-9001'",
                  "Ex. : « doubler », « ajouter pompe 2 un capex », « supprimer CAP-9001 »",
                )}
                disabled={loadingChat}
                className="text-xs"
              />
              <Button type="submit" size="sm" loading={loadingChat} disabled={!input.trim()}>
                <Send className="h-3.5 w-3.5" />
              </Button>
            </div>
          </form>
        </div>

        {/* Coluna Direita — Tabela Hierárquica EAC/WBS */}
        <div className="flex flex-col rounded-xl border border-[var(--border-subtle)] bg-white lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-3.5 py-2.5">
            <div className="flex gap-1.5">
              {(
                [
                  {
                    id: "capex" as const,
                    label: `CAPEX (${summary.capexCount})`,
                  },
                  {
                    id: "opex" as const,
                    label: `OPEX (${summary.opexCount})`,
                  },
                  {
                    id: "product" as const,
                    label: `${tri(locale, "Produtos", "Products", "Produits")} (${summary.productCount})`,
                  },
                ]
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveKind(tab.id)}
                  className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                    activeKind === tab.id
                      ? "bg-[#0B2265] text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
              <Layers className="h-3.5 w-3.5" />
              {groupedActiveItems.length}{" "}
              {tri(locale, "grupos analíticos", "WBS packages", "lots analytiques")}
            </div>
          </div>

          <div className="max-h-[460px] overflow-auto">
            {groupedActiveItems.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">
                {tri(
                  locale,
                  "Sem linhas neste bloco. Utilize o chat ao lado para gerar ou adicionar rubricas.",
                  "No lines in this block yet. Ask the chat assistant on the left to generate or add items.",
                  "Aucune ligne dans ce bloc. Utilisez l'assistant ci-contre pour générer ou ajouter des postes.",
                )}
              </div>
            ) : (
              <table className="min-w-[680px] w-full text-xs">
                <thead className="sticky top-0 z-10 bg-slate-50 text-left text-[10px] uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="w-8 p-2 text-center">Inc.</th>
                    <th className="p-2">{tri(locale, "Código", "Code", "Code")}</th>
                    <th className="p-2">{tri(locale, "Descrição", "Description", "Description")}</th>
                    <th className="w-20 p-2">{tri(locale, "Qtd", "Qty", "Qté")}</th>
                    <th className="w-16 p-2">{tri(locale, "Unid.", "Unit", "Unité")}</th>
                    <th className="w-28 p-2 text-right">{tri(locale, "Preço Unit.", "Unit Price", "Prix Unit.")}</th>
                    <th className="w-28 p-2 text-right">{tri(locale, "Subtotal", "Subtotal", "Sous-total")}</th>
                    <th className="p-2">{tri(locale, "Fonte", "Source", "Source")}</th>
                  </tr>
                </thead>
                <tbody>
                  {groupedActiveItems.map((grp) => (
                    <FragmentGroup
                      key={`${grp.sectionCode}-${grp.sectionTitle}`}
                      group={grp}
                      canEdit={canEdit}
                      fmtMoney={fmtMoney}
                      onUpdate={updateItemField}
                    />
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
      {confirmModalElement}
    </Card>
  );
}

function FragmentGroup({
  group,
  canEdit,
  fmtMoney,
  onUpdate,
}: {
  group: { sectionCode: string; sectionTitle: string; rows: WbsInventoryItem[] };
  canEdit: boolean;
  fmtMoney: (val: number | null | undefined) => string;
  onUpdate: (
    code: string,
    patch: Partial<Pick<WbsInventoryItem, "selected" | "quantity" | "unit_price" | "unit">>,
  ) => void;
}) {
  const groupSubtotal = group.rows
    .filter((r) => r.selected !== false)
    .reduce((acc, r) => acc + Number(r.total_price ?? 0), 0);

  return (
    <>
      <tr className="border-y border-slate-200 bg-slate-100/80 font-semibold text-slate-800">
        <td colSpan={6} className="px-2.5 py-1.5 text-[11px]">
          {group.sectionCode} — {group.sectionTitle} ({group.rows.length})
        </td>
        <td className="px-2 py-1.5 text-right text-[11px] tabular-nums">
          {groupSubtotal > 0 ? fmtMoney(groupSubtotal) : "—"}
        </td>
        <td />
      </tr>
      {group.rows.map((row) => (
        <tr
          key={row.code}
          className={`border-t border-slate-100 ${
            row.selected === false ? "opacity-45" : "hover:bg-slate-50/70"
          }`}
        >
          <td className="p-2 text-center">
            <input
              type="checkbox"
              checked={row.selected !== false}
              disabled={!canEdit}
              onChange={(e) => onUpdate(row.code, { selected: e.target.checked })}
              className="h-3.5 w-3.5 rounded border-slate-300 text-teal-600"
            />
          </td>
          <td className="whitespace-nowrap p-2 font-mono text-[11px] font-semibold text-[#0B2265]">
            {row.code}
          </td>
          <td className="max-w-[200px] p-2">
            <p className="truncate font-medium text-slate-900" title={row.description}>
              {row.description}
            </p>
            <p className="truncate text-[10px] text-slate-400">{row.category}</p>
          </td>
          <td className="p-1.5">
            <input
              type="number"
              min={0.001}
              step="any"
              disabled={!canEdit}
              value={row.quantity}
              onChange={(e) =>
                onUpdate(row.code, {
                  quantity: Math.max(0.001, parseFloat(e.target.value) || 0),
                })
              }
              className="w-16 rounded border border-slate-200 px-1.5 py-1 text-right text-xs tabular-nums"
            />
          </td>
          <td className="whitespace-nowrap p-2 text-slate-600">{row.unit}</td>
          <td className="p-1.5 text-right">
            <input
              type="number"
              min={0}
              step="any"
              disabled={!canEdit}
              placeholder="—"
              value={row.unit_price ?? ""}
              onChange={(e) => {
                const raw = e.target.value.trim();
                onUpdate(row.code, {
                  unit_price: raw === "" ? null : Math.max(0, parseFloat(raw) || 0),
                });
              }}
              className="w-24 rounded border border-slate-200 px-1.5 py-1 text-right text-xs tabular-nums"
            />
          </td>
          <td className="whitespace-nowrap p-2 text-right font-semibold tabular-nums text-slate-900">
            {row.total_price !== null && row.total_price !== undefined
              ? fmtMoney(row.total_price)
              : "—"}
          </td>
          <td className="max-w-[140px] p-2">
            {row.price_source_label ? (
              <div className="flex items-center gap-1">
                <span
                  className={`truncate rounded px-1.5 py-0.5 text-[10px] font-medium ${
                    row.confidence === "high"
                      ? "bg-emerald-50 text-emerald-800"
                      : row.confidence === "medium"
                        ? "bg-blue-50 text-blue-800"
                        : "bg-amber-50 text-amber-800"
                  }`}
                  title={row.price_source_label}
                >
                  {row.price_source_label}
                </span>
                {row.source_url ? (
                  <a
                    href={row.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-slate-400 hover:text-teal-700"
                  >
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ) : null}
              </div>
            ) : (
              <span className="text-[10px] text-slate-400">—</span>
            )}
          </td>
        </tr>
      ))}
    </>
  );
}
