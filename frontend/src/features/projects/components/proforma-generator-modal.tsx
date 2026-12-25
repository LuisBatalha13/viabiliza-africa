"use client";

import { useState, useEffect, useCallback } from "react";
import { SlidersHorizontal, Download, Plus, Trash2, CheckCircle2, FileText, RefreshCw } from "lucide-react";
import { toast } from "sonner";

import { Modal } from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { projectsApi } from "@/lib/api/projects-api";
import { ExtractedCompanyFields } from "@/lib/types/project";

interface ProformaItem {
  ref: string;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  total_price: number;
}

interface GeneratedProformaData {
  invoice_number: string;
  issue_date: string;
  due_date: string;
  validity_days: number;
  supplier: {
    name: string;
    nif: string;
    address: string;
    phone: string;
    email: string;
    bank_name: string;
    iban: string;
    swift: string;
  };
  client: {
    name: string;
    tax_id: string;
    address: string;
  };
  items: ProformaItem[];
  subtotal: number;
  tax_rate: number;
  tax_amount: number;
  total_amount: number;
  tax_note: string;
  commercial_terms: string[];
  raw_text: string;
  html: string;
  extracted: ExtractedCompanyFields;
}

interface ProformaGeneratorModalProps {
  open: boolean;
  onClose: () => void;
  defaultSector?: string;
  defaultCompany?: string;
  defaultNif?: string;
  defaultBudget?: number;
  onApplyProforma: (data: {
    filename: string;
    extracted: ExtractedCompanyFields;
    html: string;
    rawText: string;
    totalAmount: number;
    invoiceNumber: string;
    proformaData: Record<string, unknown>;
  }) => void;
}

const SECTOR_OPTIONS = [
  {
    value: "agricultura",
    pt: "Agricultura, Pecuária & Agro-Processamento",
    en: "Agriculture, Livestock & Agro-Processing",
    fr: "Agriculture, Élevage & Agro-transformation",
  },
  {
    value: "industria",
    pt: "Indústria & Transformação Fabril",
    en: "Industry & Manufacturing",
    fr: "Industrie & Transformation",
  },
  {
    value: "lavandaria",
    pt: "Lavandaria & Higiene Industrial",
    en: "Industrial Laundry & Hygiene",
    fr: "Blanchisserie & Hygiène Industrielle",
  },
  {
    value: "comercio",
    pt: "Comércio Geral, Supermercado & Cadeia de Frio",
    en: "Retail, Supermarket & Cold Chain",
    fr: "Commerce, Supermarché & Chaîne du Froid",
  },
  {
    value: "restauracao",
    pt: "Restauração, Pastelaria & Panificação",
    en: "Food Service, Bakery & Pastry",
    fr: "Restauration, Boulangerie & Pâtisserie",
  },
  {
    value: "logistica",
    pt: "Logística, Armazém & Transporte de Carga",
    en: "Logistics, Warehousing & Freight",
    fr: "Logistique, Entrepôt & Transport de Fret",
  },
  {
    value: "servicos",
    pt: "Serviços, Escritórios & Infraestrutura TI",
    en: "Services, Offices & IT Infrastructure",
    fr: "Services, Bureaux & Infrastructure IT",
  },
];

const BUDGET_PRESETS = [
  { label: "15M Kz", value: 15_000_000 },
  { label: "30M Kz", value: 30_000_000 },
  { label: "50M Kz", value: 50_000_000 },
  { label: "100M Kz", value: 100_000_000 },
];

export function ProformaGeneratorModal({
  open,
  onClose,
  defaultSector = "agricultura",
  defaultCompany = "",
  defaultNif = "",
  defaultBudget = 50_000_000,
  onApplyProforma,
}: ProformaGeneratorModalProps) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [sector, setSector] = useState(defaultSector || "agricultura");
  const [targetBudget, setTargetBudget] = useState<number>(defaultBudget || 50_000_000);
  const [clientName] = useState(defaultCompany || "");
  const [clientNif] = useState(defaultNif || "");
  const [supplierName, setSupplierName] = useState("AngoEquip Máquinas & Equipamentos Industriais, Lda");
  const [supplierNif] = useState("5418002931");
  const isTaxExempt = true;

  const [loading, setLoading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [proformaData, setProformaData] = useState<GeneratedProformaData | null>(null);

  const handleGenerate = useCallback(async (customBudget?: number) => {
    setLoading(true);
    try {
      const budgetToUse = customBudget ?? targetBudget;
      const res = await projectsApi.generateProforma({
        sector,
        target_budget: budgetToUse,
        client_name: clientName.trim() || undefined,
        client_tax_id: clientNif.trim() || undefined,
        supplier_name: supplierName.trim() || undefined,
        supplier_nif: supplierNif.trim() || undefined,
        tax_exempt: isTaxExempt,
      });
      setProformaData(res);
      setTargetBudget(res.total_amount);
    } catch (err: unknown) {
      const msg =
        err instanceof Error
          ? err.message
          : tri(locale, "Erro ao gerar Factura Pró-Forma", "Error generating Proforma Invoice", "Erreur lors de la génération de la proforma");
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }, [sector, targetBudget, clientName, clientNif, supplierName, supplierNif, isTaxExempt, locale]);

  // Auto-generate on open or sector change
  useEffect(() => {
    if (open) {
      void handleGenerate();
    }
  }, [open, sector, handleGenerate]);

  const handleItemChange = (index: number, field: keyof ProformaItem, value: string | number) => {
    if (!proformaData) return;
    const newItems = [...proformaData.items];
    const current = { ...newItems[index], [field]: value };
    if (field === "quantity" || field === "unit_price") {
      current.total_price = Number(current.quantity) * Number(current.unit_price);
    }
    newItems[index] = current;

    const subtotal = newItems.reduce((acc, it) => acc + (it.total_price || 0), 0);
    const taxRate = isTaxExempt ? 0 : 0.14;
    const taxAmount = subtotal * taxRate;
    const totalAmount = subtotal + taxAmount;

    setProformaData({
      ...proformaData,
      items: newItems,
      subtotal,
      tax_amount: taxAmount,
      total_amount: totalAmount,
      extracted: {
        ...proformaData.extracted,
        total_budget: totalAmount,
        capex_items: newItems.map((it) => ({
          name: it.description,
          description: it.description,
          quantity: it.quantity,
          unit_price: it.unit_price,
          total: it.total_price,
          category: t3("Equipamentos e Máquinas", "Machinery & Equipment", "Machines et Équipements"),
        })),
      },
    });
    setTargetBudget(totalAmount);
  };

  const handleAddItem = () => {
    if (!proformaData) return;
    const newItem: ProformaItem = {
      ref: `EQP-${String(proformaData.items.length + 1).padStart(2, "0")}`,
      description: t3("Equipamento Adicional Personalizado", "Custom Additional Equipment", "Équipement Supplémentaire Personnalisé"),
      quantity: 1,
      unit: t3("unidade", "unit", "unité"),
      unit_price: 2_500_000,
      total_price: 2_500_000,
    };
    const newItems = [...proformaData.items, newItem];
    const subtotal = newItems.reduce((acc, it) => acc + it.total_price, 0);
    const taxRate = isTaxExempt ? 0 : 0.14;
    const taxAmount = subtotal * taxRate;
    const totalAmount = subtotal + taxAmount;

    setProformaData({
      ...proformaData,
      items: newItems,
      subtotal,
      tax_amount: taxAmount,
      total_amount: totalAmount,
      extracted: {
        ...proformaData.extracted,
        total_budget: totalAmount,
        capex_items: newItems.map((it) => ({
          name: it.description,
          description: it.description,
          quantity: it.quantity,
          unit_price: it.unit_price,
          total: it.total_price,
          category: t3("Equipamentos e Máquinas", "Machinery & Equipment", "Machines et Équipements"),
        })),
      },
    });
    setTargetBudget(totalAmount);
  };

  const handleRemoveItem = (index: number) => {
    if (!proformaData || proformaData.items.length <= 1) {
      toast.error(
        t3(
          "A factura pró-forma deve conter pelo menos 1 equipamento.",
          "The proforma invoice must contain at least 1 equipment line.",
          "La facture proforma doit contenir au moins 1 équipement.",
        ),
      );
      return;
    }
    const newItems = proformaData.items.filter((_, i) => i !== index);
    const subtotal = newItems.reduce((acc, it) => acc + it.total_price, 0);
    const taxRate = isTaxExempt ? 0 : 0.14;
    const taxAmount = subtotal * taxRate;
    const totalAmount = subtotal + taxAmount;

    setProformaData({
      ...proformaData,
      items: newItems,
      subtotal,
      tax_amount: taxAmount,
      total_amount: totalAmount,
      extracted: {
        ...proformaData.extracted,
        total_budget: totalAmount,
        capex_items: newItems.map((it) => ({
          name: it.description,
          description: it.description,
          quantity: it.quantity,
          unit_price: it.unit_price,
          total: it.total_price,
          category: t3("Equipamentos e Máquinas", "Machinery & Equipment", "Machines et Équipements"),
        })),
      },
    });
    setTargetBudget(totalAmount);
  };

  const handleDownloadPdf = async () => {
    if (!proformaData) return;
    setDownloadingPdf(true);
    try {
      const { html: _omitHtml, ...structuredProforma } = proformaData;
      const { blob, filename } = await projectsApi.downloadProformaPdf({
        proforma_data: structuredProforma,
        invoice_number: proformaData.invoice_number,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || `Factura_ProForma_${proformaData.invoice_number.replace("/", "_")}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(
        t3(
          "Factura Pró-Forma descarregada com sucesso em PDF!",
          "Proforma invoice PDF downloaded!",
          "Facture proforma téléchargée en PDF !",
        ),
      );
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : t3("Erro ao gerar PDF", "Error generating PDF", "Erreur de génération PDF");
      toast.error(msg);
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleApply = () => {
    if (!proformaData) return;
    const { html: _omitHtml, ...structuredProforma } = proformaData;
    onApplyProforma({
      filename: `Factura_ProForma_${proformaData.invoice_number.replace("/", "_")}.pdf`,
      extracted: proformaData.extracted,
      html: proformaData.html,
      rawText: proformaData.raw_text,
      totalAmount: proformaData.total_amount,
      invoiceNumber: proformaData.invoice_number,
      proformaData: structuredProforma as Record<string, unknown>,
    });
    toast.success(
      t3(
        `Factura Pró-Forma ${proformaData.invoice_number} (${proformaData.total_amount.toLocaleString(intlLocale)} AOA) integrada ao Dossier!`,
        `Proforma Invoice ${proformaData.invoice_number} (${proformaData.total_amount.toLocaleString(intlLocale)} AOA) added to Dossier!`,
        `Facture Proforma ${proformaData.invoice_number} (${proformaData.total_amount.toLocaleString(intlLocale)} AOA) ajoutée au dossier !`,
      ),
    );
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={t3(
        "Gerador Inteligente de Factura Pró-Forma (CAPEX Bancário)",
        "Smart Proforma Invoice Generator (Bank CAPEX)",
        "Générateur Intelligent de Facture Proforma (CAPEX Bancaire)",
      )}
      description={t3(
        "Crie automaticamente uma Factura Pró-Forma oficial, itemizada e calibrada para apresentação junto aos bancos angolanos (Aviso 10/2022 BNA, BDA, BFA, BAI).",
        "Automatically generate an itemized official proforma invoice calibrated for commercial and development bank submissions.",
        "Générez automatiquement une facture proforma officielle détaillée et calibrée pour les dossiers bancaires et DFI.",
      )}
      size="full"
      footer={
        <div className="flex flex-col sm:flex-row items-center justify-between w-full gap-3">
          <div className="text-xs text-zinc-500 flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
            <span>
              {t3(
                "Validade bancária de 90 dias com garantia de assistência técnica de 24 meses.",
                "90-day banking validity with 24-month technical service warranty.",
                "Validité bancaire de 90 jours avec garantie de maintenance technique de 24 mois.",
              )}
            </span>
          </div>
          <div className="flex items-center gap-2 w-full sm:w-auto">
            <Button type="button" variant="outline" onClick={handleDownloadPdf} loading={downloadingPdf} disabled={!proformaData}>
              <Download className="h-4 w-4" />
              {t3("Descarregar PDF Oficial", "Download Official PDF", "Télécharger PDF Officiel")}
            </Button>
            <Button
              type="button"
              variant="primary"
              className="bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-medium shadow-sm"
              onClick={handleApply}
              disabled={!proformaData}
            >
              <SlidersHorizontal className="h-4 w-4 text-amber-300" />
              {t3("Confirmar e Anexar ao Dossier", "Confirm & Attach to Dossier", "Confirmer et joindre au dossier")}
            </Button>
          </div>
        </div>
      }
    >
      <div className="space-y-6">
        {/* Controls Bar */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 rounded-xl border border-teal-100 bg-teal-50/40 p-4">
          <div>
            <label className="block text-xs font-semibold text-zinc-700 mb-1">
              {t3("Sector de Actividade", "Activity Sector", "Secteur d'Activité")}
            </label>
            <select
              value={sector}
              onChange={(e) => setSector(e.target.value)}
              className="w-full rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs font-medium text-zinc-800 shadow-sm focus:border-teal-500 focus:outline-none"
            >
              {SECTOR_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {t3(opt.pt, opt.en, opt.fr)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700 mb-1">
              {t3("Orçamento Alvo em Equipamentos (Kz)", "Target Equipment Budget (AOA)", "Budget Cible Équipements (AOA)")}
            </label>
            <div className="flex gap-2 items-center">
              <Input
                type="number"
                value={targetBudget}
                onChange={(e) => setTargetBudget(Number(e.target.value))}
                className="text-xs h-9 font-semibold"
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void handleGenerate(targetBudget)}
                loading={loading}
                title={t3("Recalcular itens para este montante", "Recalculate items for this amount", "Recalculer les postes pour ce montant")}
              >
                <RefreshCw className="h-3.5 w-3.5" />
              </Button>
            </div>
            <div className="flex gap-1.5 mt-1.5 flex-wrap">
              {BUDGET_PRESETS.map((p) => (
                <button
                  key={p.value}
                  type="button"
                  onClick={() => {
                    setTargetBudget(p.value);
                    void handleGenerate(p.value);
                  }}
                  className={`text-[10px] px-2 py-0.5 rounded-full border transition-colors ${
                    Math.abs(targetBudget - p.value) < 1000
                      ? "bg-teal-700 text-white border-teal-700 font-semibold"
                      : "bg-white text-zinc-600 border-zinc-200 hover:border-emerald-600"
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-700 mb-1">
              {t3("Fornecedor Credenciado", "Accredited Supplier", "Fournisseur Agréé")}
            </label>
            <Input
              value={supplierName}
              onChange={(e) => setSupplierName(e.target.value)}
              placeholder={t3("Nome do Fornecedor de Máquinas", "Machinery supplier name", "Nom du fournisseur")}
              className="text-xs h-9 mb-1"
            />
            <div className="text-[11px] text-zinc-500">
              {t3("NIF Fornecedor:", "Supplier Tax ID:", "NIF Fournisseur :")} <strong>{supplierNif}</strong> &bull;{" "}
              {t3("Pólo Industrial Viana", "Industrial Zone", "Zone Industrielle")}
            </div>
          </div>
        </div>

        {/* Live Proforma Preview Table */}
        <div className="rounded-xl border border-zinc-200 bg-white overflow-hidden shadow-sm">
          <div className="bg-zinc-900 text-white px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-emerald-600" />
              <span className="font-semibold text-xs tracking-wider uppercase">
                {proformaData?.invoice_number
                  ? `${t3("Factura Pró-Forma Nº", "Proforma Invoice No.", "Facture Proforma N°")} ${proformaData.invoice_number}`
                  : t3("A carregar proposta...", "Loading quote...", "Chargement du devis...")}
              </span>
            </div>
            <div className="text-xs text-zinc-300">
              {t3("Data:", "Date:", "Date :")} <strong>{proformaData?.issue_date || t3("Hoje", "Today", "Aujourd'hui")}</strong> &bull;{" "}
              {t3("Validade:", "Valid until:", "Validité :")} <strong>{proformaData?.due_date}</strong>
            </div>
          </div>

          <div className="p-4 space-y-4">
            <div className="flex justify-between items-center">
              <h4 className="text-xs font-bold text-zinc-800 uppercase tracking-wide">
                {t3("Discriminação dos Equipamentos (CAPEX Elegível)", "Equipment Breakdown (Eligible CAPEX)", "Détail des Équipements (CAPEX Éligible)")}
              </h4>
              <Button type="button" variant="outline" size="sm" onClick={handleAddItem} className="text-xs h-7">
                <Plus className="h-3 w-3 mr-1" />
                {t3("Adicionar Equipamento", "Add Equipment", "Ajouter un Équipement")}
              </Button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-zinc-200 bg-zinc-50 text-zinc-600 font-semibold">
                    <th className="py-2.5 px-3 w-20">Ref</th>
                    <th className="py-2.5 px-3">{t3("Especificação Técnica do Equipamento", "Technical Equipment Specification", "Spécification Technique")}</th>
                    <th className="py-2.5 px-3 w-24 text-center">{t3("Qtd", "Qty", "Qté")}</th>
                    <th className="py-2.5 px-3 w-36 text-right">{t3("Preço Unit. (Kz)", "Unit Price (AOA)", "Prix Unit. (AOA)")}</th>
                    <th className="py-2.5 px-3 w-36 text-right">{t3("Total Líquido (Kz)", "Net Total (AOA)", "Total Net (AOA)")}</th>
                    <th className="py-2.5 px-2 w-10 text-center"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100">
                  {proformaData?.items.map((item, idx) => (
                    <tr key={idx} className="hover:bg-zinc-50/70 transition-colors">
                      <td className="py-2.5 px-3 font-mono text-[11px] text-zinc-500">{item.ref}</td>
                      <td className="py-2.5 px-3">
                        <input
                          type="text"
                          value={item.description}
                          onChange={(e) => handleItemChange(idx, "description", e.target.value)}
                          className="w-full bg-transparent border-b border-transparent hover:border-zinc-300 focus:border-teal-500 focus:outline-none font-medium text-zinc-900"
                        />
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        <input
                          type="number"
                          min="1"
                          value={item.quantity}
                          onChange={(e) => handleItemChange(idx, "quantity", Number(e.target.value))}
                          className="w-14 text-center rounded border border-zinc-200 py-1 text-xs font-semibold focus:border-teal-500 focus:outline-none"
                        />
                      </td>
                      <td className="py-2.5 px-3 text-right">
                        <input
                          type="number"
                          step="50000"
                          value={item.unit_price}
                          onChange={(e) => handleItemChange(idx, "unit_price", Number(e.target.value))}
                          className="w-28 text-right font-mono rounded border border-zinc-200 py-1 px-1.5 text-xs font-semibold focus:border-teal-500 focus:outline-none"
                        />
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono font-bold text-zinc-900">
                        {item.total_price.toLocaleString(intlLocale)} Kz
                      </td>
                      <td className="py-2.5 px-2 text-center">
                        <button
                          type="button"
                          onClick={() => handleRemoveItem(idx)}
                          className="text-zinc-400 hover:text-red-600 transition-colors p-1"
                          title={t3("Remover equipamento", "Remove equipment", "Supprimer l'équipement")}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Totals Summary */}
            <div className="flex justify-end pt-3 border-t border-zinc-200">
              <div className="w-80 space-y-2 text-xs">
                <div className="flex justify-between text-zinc-600">
                  <span>{t3("Subtotal Ilíquido:", "Gross Subtotal:", "Sous-total Brut :")}</span>
                  <span className="font-mono font-semibold">{proformaData?.subtotal.toLocaleString(intlLocale)} Kz</span>
                </div>
                <div className="flex justify-between text-zinc-600">
                  <span>
                    {t3("IVA", "VAT", "TVA")} ({isTaxExempt ? t3("Isento Regime de Investimento", "Investment Regime Exempt", "Exonéré Régime d'Investissement") : "14%"}):
                  </span>
                  <span className="font-mono font-semibold">{proformaData?.tax_amount.toLocaleString(intlLocale)} Kz</span>
                </div>
                <div className="flex justify-between items-center rounded-lg bg-teal-600 text-white p-3 font-bold text-sm shadow-sm">
                  <span>{t3("TOTAL ORÇADO (AOA):", "TOTAL QUOTED (AOA):", "TOTAL DEVISÉ (AOA) :")}</span>
                  <span className="font-mono">{proformaData?.total_amount.toLocaleString(intlLocale)} Kz</span>
                </div>
              </div>
            </div>

            {/* Commercial terms footer */}
            <div className="rounded-lg bg-zinc-50 border border-zinc-200 p-3 text-[11px] text-zinc-600 space-y-1">
              <div className="font-semibold text-zinc-800">
                {t3("Termos Comerciais e de Elegibilidade Bancária:", "Commercial & Banking Eligibility Terms:", "Conditions Commerciales et Éligibilité Bancaire :")}
              </div>
              <ul className="list-disc pl-4 space-y-0.5 text-zinc-500">
                {proformaData?.commercial_terms.map((term, tIdx) => (
                  <li key={tIdx}>{term}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </Modal>
  );
}
