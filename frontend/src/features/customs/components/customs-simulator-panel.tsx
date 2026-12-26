"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Download, FileUp, FolderPlus } from "lucide-react";
import { Calculator, Scales } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { GlassIcon } from "@/components/ui/glass-icon";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  customsApi,
  type CustomsCountryProfile,
  type CustomsEstimatePayload,
  type CustomsEstimateResult,
  type CustomsVarianceResult,
} from "@/lib/api/customs-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { Project } from "@/lib/types/project";

export function CustomsSimulatorPanel() {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [profiles, setProfiles] = useState<CustomsCountryProfile[]>([]);
  const [destCountry, setDestCountry] = useState("AO");
  const [exportCountry, setExportCountry] = useState("AE");
  const [originCountry, setOriginCountry] = useState("JP");
  const [incoterm, setIncoterm] = useState<CustomsEstimatePayload["incoterm"]>("FOB");
  const [productDesc, setProductDesc] = useState("Toyota Hilux usada (2023)");
  const [hsCode, setHsCode] = useState("8704.21");
  const [currency, setCurrency] = useState("USD");
  const [qty, setQty] = useState("1");
  const [unitPrice, setUnitPrice] = useState("5000");
  const [freight, setFreight] = useState("800");
  const [insurance, setInsurance] = useState("100");
  const [localLog, setLocalLog] = useState("350");
  const [otherExp, setOtherExp] = useState("150");
  const [dutyPct, setDutyPct] = useState("0");
  const [iecPct, setIecPct] = useState("0");
  const [vatPct, setVatPct] = useState("14");
  const [otherFeesPct, setOtherFeesPct] = useState("0");
  const [vatRecoverable, setVatRecoverable] = useState(true);

  const [calculating, setCalculating] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [result, setResult] = useState<CustomsEstimateResult | null>(null);

  const [actualTotalInput, setActualTotalInput] = useState("");
  const [evidenceLevel, setEvidenceLevel] = useState("E1");
  const [documentRef, setDocumentRef] = useState("");
  const [publishObservatory, setPublishObservatory] = useState(true);
  const [extractingDoc, setExtractingDoc] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [variance, setVariance] = useState<CustomsVarianceResult | null>(null);
  const [observatoryNotice, setObservatoryNotice] = useState<string | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [targetProjectId, setTargetProjectId] = useState("");
  const [injectItemType, setInjectItemType] = useState<"capex" | "opex">("capex");
  const [injectCostBasis, setInjectCostBasis] = useState<"economic" | "cash">("economic");
  const [injecting, setInjecting] = useState(false);

  useEffect(() => {
    void customsApi
      .listProfiles()
      .then((res) => setProfiles(res.profiles ?? []))
      .catch(() => {
        /* fallback gracefully */
      });
    void projectsApi
      .list({ limit: 30, offset: 0 })
      .then((res) => {
        const items = res.items ?? [];
        setProjects(items);
        if (items.length > 0 && !targetProjectId) {
          setTargetProjectId(items[0].id);
        }
      })
      .catch(() => {
        /* ignore */
      });
  }, []);

  function buildPayload(): CustomsEstimatePayload {
    const n = (v: string, d = 0) => {
      const p = Number(v);
      return Number.isFinite(p) && p >= 0 ? p : d;
    };
    return {
      destination_country: destCountry,
      export_country: exportCountry,
      origin_country: originCountry,
      incoterm,
      currency,
      quantity: Math.max(0.01, n(qty, 1)),
      purchase_price_per_unit: n(unitPrice, 0),
      freight: n(freight, 0),
      insurance: n(insurance, 0),
      local_logistics: n(localLog, 0),
      other_expenses: n(otherExp, 0),
      vat_recoverable: vatRecoverable,
      product_description: productDesc.trim(),
      hs_code: hsCode.trim() || undefined,
      tariff_rule: {
        import_duty_pct: n(dutyPct, 0),
        iec_excise_pct: n(iecPct, 0),
        vat_pct: n(vatPct, 0),
        other_fees_pct: n(otherFeesPct, 0),
        validation_status: "pending_official_validation",
      },
    };
  }

  async function handleEstimate() {
    setCalculating(true);
    setVariance(null);
    try {
      const res = await customsApi.estimate(buildPayload());
      setResult(res);
      setActualTotalInput(String(res.values.cash_outlay_total));
    } catch {
      toast.error(t3("Falha ao calcular estimativa aduaneira", "Failed to calculate customs estimate", "Échec du calcul douanier"));
    } finally {
      setCalculating(false);
    }
  }

  async function handleDownloadPdf() {
    setDownloading(true);
    try {
      const { blob, filename } = await customsApi.downloadPdf(buildPayload());
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(t3("Relatório PDF VCI-08 gerado", "VCI-08 PDF report generated", "Rapport PDF VCI-08 généré"));
    } catch {
      toast.error(t3("Falha ao gerar PDF", "Failed to generate PDF", "Échec de génération du PDF"));
    } finally {
      setDownloading(false);
    }
  }

  async function handleExtractDocument(file: File | null) {
    if (!file) return;
    setExtractingDoc(true);
    try {
      const res = await customsApi.extractDocument(file);
      const ex = res.extracted || {};
      if (ex.total_landed_cost != null && Number.isFinite(ex.total_landed_cost)) {
        setActualTotalInput(String(ex.total_landed_cost));
      }
      if (ex.document_ref) setDocumentRef(ex.document_ref);
      if (ex.hs_code) setHsCode(ex.hs_code);
      setEvidenceLevel("E2");
      toast.success(t3("Valores extraídos via Gemini (E2). Confirme antes de registar.", "Values extracted via Gemini (E2). Confirm before saving.", "Valeurs extraites (E2)."));
    } catch {
      toast.error(t3("Não foi possível extrair o documento.", "Could not extract document.", "Échec d'extraction."));
    } finally {
      setExtractingDoc(false);
    }
  }

  async function handleCompareActual() {
    if (!result) return;
    const act = Number(actualTotalInput);
    if (!Number.isFinite(act) || act < 0) return;
    setVerifying(true);
    setObservatoryNotice(null);
    try {
      const res = await customsApi.verifyActual({
        estimate_input: buildPayload(),
        actual_lines: { total_landed_cost: act },
        evidence_level: evidenceLevel,
        document_ref: documentRef.trim() || undefined,
        publish_to_observatory: publishObservatory,
      });
      setVariance(res.variance);
      if (res.observatory?.published) {
        setObservatoryNotice(
          t3(
            `VCI-10 publicado no Observatório (${res.observatory.normalized_key ?? "actual_landed_cost"} · ${res.observatory.macro_sector ?? "secondary"}).`,
            `VCI-10 published to Price Observatory (${res.observatory.normalized_key ?? "actual_landed_cost"}).`,
            `VCI-10 publié dans l'Observatoire.`,
          ),
        );
      }
      toast.success(t3("Verificação VCI-09 gravada com sucesso.", "VCI-09 verification saved.", "Vérification VCI-09 enregistrée."));
    } catch {
      toast.error(t3("Falha ao gravar verificação real", "Failed to save actual verification", "Échec de la vérification"));
    } finally {
      setVerifying(false);
    }
  }

  async function handleInjectIntoProject() {
    if (!result || !targetProjectId) return;
    setInjecting(true);
    try {
      const res = await customsApi.injectIntoProject({
        project_id: targetProjectId,
        estimate_input: buildPayload(),
        item_type: injectItemType,
        cost_basis: injectCostBasis,
      });
      toast.success(
        t3(
          `VCI-12 injectado no estudo (${res.item_type.toUpperCase()}): ${res.cost_item.total_amount.toLocaleString()} ${res.cost_item.currency}`,
          `VCI-12 injected into study (${res.item_type.toUpperCase()}): ${res.cost_item.total_amount.toLocaleString()} ${res.cost_item.currency}`,
          `VCI-12 injecté dans l'étude.`,
        ),
      );
    } catch {
      toast.error(t3("Falha ao injectar custo no estudo de viabilidade.", "Failed to inject cost into project.", "Échec de l'injection."));
    } finally {
      setInjecting(false);
    }
  }

  return (
    <Card className="space-y-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2.5 text-base font-semibold tracking-[-0.02em] text-[#111312]">
            <GlassIcon icon={Calculator} tone="emerald" size="sm" />
            {t3(
              "Viabiliza Customs Intelligence (VCI) — Simulador Multi-País",
              "Viabiliza Customs Intelligence (VCI) — Multi-Country Simulator",
              "Viabiliza Customs Intelligence (VCI) — Simulateur Multi-Pays",
            )}
          </h2>
          <p className="text-xs text-zinc-500">
            {t3(
              "29 países (Angola, SACU, SADC & África) · Incoterms sem dupla contagem · Caixa vs Custo Económico · PDF auditável VCI-08.",
              "29 countries (Angola, SACU, SADC & Africa) · Double-count-safe Incoterms · Cash vs Economic cost · Auditable PDF.",
              "29 pays (Angola, SACU, SADC & Afrique) · Incoterms · Trésorerie vs Coût économique · PDF auditable.",
            )}
          </p>
        </div>
        <Badge variant="warning">VFTA-DQ-001 · {t3("Regras pendentes de validação oficial", "Rules pending official validation", "Règles en attente de validation")}</Badge>
      </div>

      <div className="grid gap-2.5 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <Input label={t3("Descrição da mercadoria", "Product description", "Description")} value={productDesc} onChange={(e) => setProductDesc(e.target.value)} />
        </div>
        <Input label={t3("Código HS (candidato)", "HS Code (candidate)", "Code SH (candidat)")} value={hsCode} onChange={(e) => setHsCode(e.target.value)} placeholder="8704.21" />
        <label className="block space-y-1 text-xs font-medium text-zinc-700">
          <span>{t3("País de Destino", "Destination Country", "Pays de Destination")}</span>
          <select value={destCountry} onChange={(e) => setDestCountry(e.target.value)} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
            {(profiles.length ? profiles : [{ country: "AO", name: "Angola", customs_union: "SADC" }]).map((p) => (
              <option key={p.country} value={p.country}>
                {p.country} — {p.name} ({p.customs_union})
              </option>
            ))}
          </select>
        </label>
        <Input label={t3("País Exportação (ISO)", "Export Country", "Pays Export")} value={exportCountry} onChange={(e) => setExportCountry(e.target.value.toUpperCase())} maxLength={2} />
        <Input label={t3("País Origem (ISO)", "Origin Country", "Pays Origine")} value={originCountry} onChange={(e) => setOriginCountry(e.target.value.toUpperCase())} maxLength={2} />
        <label className="block space-y-1 text-xs font-medium text-zinc-700">
          <span>Incoterm</span>
          <select value={incoterm} onChange={(e) => setIncoterm(e.target.value as CustomsEstimatePayload["incoterm"])} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
            {["EXW", "FOB", "CFR", "CIF", "DDP"].map((ic) => (
              <option key={ic} value={ic}>{ic}</option>
            ))}
          </select>
        </label>
        <Input label={t3("Moeda", "Currency", "Devise")} value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())} maxLength={3} />
        <Input label={t3("Quantidade", "Quantity", "Quantité")} type="number" min={0.01} value={qty} onChange={(e) => setQty(e.target.value)} />
        <Input label={t3("Preço unitário", "Unit price", "Prix unitaire")} type="number" min={0} value={unitPrice} onChange={(e) => setUnitPrice(e.target.value)} />
        <Input label={t3("Frete", "Freight", "Fret")} type="number" min={0} value={freight} onChange={(e) => setFreight(e.target.value)} />
        <Input label={t3("Seguro", "Insurance", "Assurance")} type="number" min={0} value={insurance} onChange={(e) => setInsurance(e.target.value)} />
        <Input label={t3("Logística local / Porto", "Local logistics / Port", "Logistique locale")} type="number" min={0} value={localLog} onChange={(e) => setLocalLog(e.target.value)} />
        <Input label={t3("Outras despesas", "Other expenses", "Autres frais")} type="number" min={0} value={otherExp} onChange={(e) => setOtherExp(e.target.value)} />
        <Input label={t3("Direitos (%) *", "Import duty (%) *", "Droits (%) *")} type="number" min={0} step="0.5" value={dutyPct} onChange={(e) => setDutyPct(e.target.value)} />
        <Input label={t3("IEC (%) *", "Excise IEC (%) *", "Accise (%) *")} type="number" min={0} step="0.5" value={iecPct} onChange={(e) => setIecPct(e.target.value)} />
        <Input label={t3("IVA (%) *", "VAT (%) *", "TVA (%) *")} type="number" min={0} step="0.5" value={vatPct} onChange={(e) => setVatPct(e.target.value)} />
        <Input label={t3("Emolumentos (%)", "Other fees (%)", "Autres taxes (%)")} type="number" min={0} step="0.5" value={otherFeesPct} onChange={(e) => setOtherFeesPct(e.target.value)} />
        <label className="flex items-center gap-2 pt-5 text-xs font-medium text-zinc-700 cursor-pointer sm:col-span-2">
          <input type="checkbox" checked={vatRecoverable} onChange={(e) => setVatRecoverable(e.target.checked)} className="h-3.5 w-3.5 rounded border-zinc-400 text-emerald-700" />
          {t3("IVA recuperável (separa desembolso de caixa vs custo económico)", "Recoverable VAT (separates cash outlay vs economic cost)", "TVA récupérable")}
        </label>
      </div>

      <div className="flex flex-wrap items-center justify-end gap-2">
        <Button size="sm" variant="outline" onClick={() => void handleDownloadPdf()} loading={downloading}>
          <Download className="h-3.5 w-3.5" />
          {t3("Baixar PDF VCI-08", "Download PDF VCI-08", "Télécharger PDF VCI-08")}
        </Button>
        <Button size="sm" onClick={() => void handleEstimate()} loading={calculating}>
          <Calculator className="h-3.5 w-3.5" />
          {t3("Calcular Landed Cost", "Calculate Landed Cost", "Calculer Landed Cost")}
        </Button>
      </div>

      {result ? (
        <div className="space-y-3 border-t border-zinc-200 pt-3">
          <div className="grid gap-2 sm:grid-cols-4">
            {[
              [t3("Valor CIF / Aduaneiro", "CIF / Customs Value", "Valeur CAF / Douane"), `${result.values.cif_value.toLocaleString()} ${result.currency}`, "text-zinc-900"],
              [t3("Total Impostos", "Total Taxes", "Total Taxes"), `${(result.values.import_duty + result.values.iec + result.values.vat + result.values.other_fees).toLocaleString(undefined, { maximumFractionDigits: 2 })} ${result.currency}`, "text-amber-700"],
              [t3("Desembolso de Caixa", "Cash Outlay", "Décaissement"), `${result.values.cash_outlay_total.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${result.currency}`, "text-teal-800"],
              [t3("Custo Económico", "Economic Cost", "Coût Économique"), `${result.values.economic_cost_total.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${result.currency}`, "text-emerald-700"],
            ].map(([lbl, val, cls]) => (
              <div key={String(lbl)} className="rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2">
                <p className="text-[11px] text-zinc-500">{lbl}</p>
                <p className={`text-base font-bold tabular-nums ${cls}`}>{val}</p>
              </div>
            ))}
          </div>

          {result.warnings.length > 0 ? (
            <div className="rounded-md border border-amber-200 bg-amber-50/70 px-3 py-2 text-[11px] text-amber-950">
              {result.warnings.map((w, i) => (
                <p key={i} className="flex items-start gap-1.5">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                  <span>{w}</span>
                </p>
              ))}
            </div>
          ) : null}

          {/* VCI-09 + VCI-10: Estimado vs Real + Extracção Gemini + Publicação no Observatório */}
          <div className="rounded-lg border border-zinc-200 bg-white p-3 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="flex items-center gap-2 text-xs font-semibold text-zinc-800">
                <GlassIcon icon={Scales} tone="slate" size="sm" />
                {t3("VCI-09 / VCI-10 — Verificação Real (DU / AGT) & Publicação no Observatório", "VCI-09 / VCI-10 — Actual Settlement & Price Observatory Publish", "VCI-09 / VCI-10 — Réel & Observatoire")}
              </p>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-zinc-300 bg-zinc-50 px-2.5 py-1 text-[11px] font-semibold text-zinc-700 hover:bg-zinc-100">
                <FileUp className="h-3.5 w-3.5 text-emerald-700" />
                {extractingDoc
                  ? t3("A extrair via Gemini...", "Extracting via Gemini...", "Extraction...")
                  : t3("Extrair DU / Nota AGT (IA · E2)", "Extract DU / Invoice (AI · E2)", "Extraire document (IA)")}
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.csv"
                  className="hidden"
                  disabled={extractingDoc}
                  onChange={(e) => {
                    const f = e.target.files?.[0] ?? null;
                    void handleExtractDocument(f);
                    e.target.value = "";
                  }}
                />
              </label>
            </div>
            <div className="grid gap-2 sm:grid-cols-4">
              <Input label={t3(`Custo Real Total (${result.currency})`, `Actual Total (${result.currency})`, `Coût Réel (${result.currency})`)} type="number" min={0} value={actualTotalInput} onChange={(e) => setActualTotalInput(e.target.value)} />
              <Input label={t3("N.º DU / Nota Liquidação", "DU / Settlement Ref.", "Réf. Document")} value={documentRef} onChange={(e) => setDocumentRef(e.target.value)} placeholder="DU-2026-AO-..." />
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{t3("Evidência", "Evidence", "Preuve")}</span>
                <select value={evidenceLevel} onChange={(e) => setEvidenceLevel(e.target.value)} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
                  <option value="E0">E0 — Declarado</option>
                  <option value="E1">E1 — Doc. carregado</option>
                  <option value="E2">E2 — IA extraído</option>
                  <option value="E3">E3 — Revisto perito</option>
                  <option value="E4">E4 — Oficial AGT/SADC</option>
                </select>
              </label>
              <div className="flex items-end">
                <Button size="sm" variant="secondary" className="w-full" onClick={() => void handleCompareActual()} loading={verifying}>
                  {t3("Registar & Publicar", "Save & Publish", "Enregistrer")}
                </Button>
              </div>
            </div>
            <label className="flex items-center gap-2 text-[11px] text-zinc-600 cursor-pointer">
              <input type="checkbox" checked={publishObservatory} onChange={(e) => setPublishObservatory(e.target.checked)} className="h-3.5 w-3.5 rounded border-zinc-400 text-emerald-700" />
              {t3("VCI-10: Publicar actual_landed_cost anónimo (zero PII) no Connect & Cost DB / Observatório de Preços", "VCI-10: Publish anonymous actual_landed_cost (zero PII) to Price Observatory", "VCI-10 : Publier dans l'Observatoire")}
            </label>
            {variance ? (
              <p className="text-xs text-zinc-700">
                {t3("Desvio:", "Variance:", "Écart :")}{" "}
                <strong className="tabular-nums">
                  {variance.abs_delta >= 0 ? "+" : ""}
                  {variance.abs_delta.toLocaleString()} {variance.currency} ({variance.pct_delta ?? 0}%)
                </strong>{" "}
                · MAPE: <strong className="tabular-nums">{variance.mape_pct ?? 0}%</strong> ·{" "}
                <Badge variant="info">{variance.evidence_level}</Badge>
              </p>
            ) : null}
            {observatoryNotice ? <p className="text-[11px] font-medium text-emerald-700">{observatoryNotice}</p> : null}
          </div>

          {/* VCI-12: Injecção Directa no Estudo de Viabilidade */}
          <div className="rounded-lg border border-zinc-200 bg-white p-3 space-y-2">
            <p className="flex items-center gap-2 text-xs font-semibold text-zinc-800">
              <FolderPlus className="h-4 w-4 text-emerald-700" />
              {t3("VCI-12 — Injectar Custo Posto no Destino num Estudo de Viabilidade", "VCI-12 — Inject Landed Cost into Feasibility Study", "VCI-12 — Injecter dans une Étude")}
            </p>
            <div className="grid gap-2 sm:grid-cols-4">
              <label className="block space-y-1 text-xs font-medium text-zinc-700 sm:col-span-2">
                <span>{t3("Estudo de Viabilidade", "Feasibility Study", "Étude de Faisabilité")}</span>
                <select value={targetProjectId} onChange={(e) => setTargetProjectId(e.target.value)} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
                  {projects.length === 0 ? (
                    <option value="">{t3("Sem projectos disponíveis", "No projects available", "Aucun projet")}</option>
                  ) : (
                    projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.currency})
                      </option>
                    ))
                  )}
                </select>
              </label>
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{t3("Destino no Estudo", "Study Target", "Cible")}</span>
                <select value={injectItemType} onChange={(e) => setInjectItemType(e.target.value as "capex" | "opex")} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
                  <option value="capex">CAPEX · Equipamentos</option>
                  <option value="opex">OPEX · Mercadorias / CMV</option>
                </select>
              </label>
              <label className="block space-y-1 text-xs font-medium text-zinc-700">
                <span>{t3("Base de Custo", "Cost Basis", "Base")}</span>
                <select value={injectCostBasis} onChange={(e) => setInjectCostBasis(e.target.value as "economic" | "cash")} className="h-9 w-full rounded-md border border-zinc-300 bg-white px-2 text-xs text-zinc-900">
                  <option value="economic">{t3("Custo Económico", "Economic Cost", "Coût Économique")}</option>
                  <option value="cash">{t3("Desembolso Caixa", "Cash Outlay", "Trésorerie")}</option>
                </select>
              </label>
            </div>
            <div className="flex items-center justify-between gap-2 pt-1">
              <span className="text-[11px] text-zinc-500">
                {t3("Guarda snapshot imutável da simulação VCI — alterações futuras de taxas não alteram o estudo.", "Saves immutable VCI snapshot — future tariff changes never silently mutate the study.", "Instantané VCI immuable.")}
              </span>
              <Button size="sm" onClick={() => void handleInjectIntoProject()} loading={injecting} disabled={!targetProjectId}>
                <FolderPlus className="h-3.5 w-3.5" />
                {t3("Injectar no Estudo", "Inject into Study", "Injecter")}
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
