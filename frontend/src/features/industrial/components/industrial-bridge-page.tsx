"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Calculator, CheckCircle2, Factory, ShieldCheck, Ship, Users, Wrench } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/http-client";
import {
  industrialBridgeApi,
  type IndustrialOemItem,
  type LeasingSimulationResult,
  type TripartiteLeasingRequestItem,
} from "@/lib/api/talent-industrial-api";

export function IndustrialBridgePage() {
  const [tab, setTab] = useState<"catalog" | "simulator" | "requests">("catalog");
  const [items, setItems] = useState<IndustrialOemItem[]>([]);
  const [sectors, setSectors] = useState<Array<{ id: string; label_pt: string }>>([]);
  const [partners, setPartners] = useState<Array<{ id: string; label_pt: string; annual_rate_usd_pct: number }>>([]);
  const [requests, setRequests] = useState<TripartiteLeasingRequestItem[]>([]);
  const [sectorFilter, setSectorFilter] = useState("all");
  const [migrationRequired, setMigrationRequired] = useState(false);

  // Simulador VCI + Leasing Tripartido
  const [selectedOem, setSelectedOem] = useState("OEM-CN-AGRO-01");
  const [destCountry, setDestCountry] = useState("AO");
  const [quantity, setQuantity] = useState("1");
  const [partnerType, setPartnerType] = useState("dfi_bda_afrexim");
  const [termMonths, setTermMonths] = useState("60");
  const [downPct, setDownPct] = useState("15");
  const [applyIncentive, setApplyIncentive] = useState(true);
  const [notes, setNotes] = useState("");
  const [simResult, setSimResult] = useState<LeasingSimulationResult | null>(null);
  const [simulating, setSimulating] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [catRes, reqRes] = await Promise.all([
        industrialBridgeApi.listOemCatalog(sectorFilter === "all" ? undefined : sectorFilter),
        industrialBridgeApi.listLeasingRequests(),
      ]);
      setItems(catRes.items || []);
      setSectors(catRes.sectors || []);
      setPartners(catRes.financing_partners || []);
      setRequests(reqRes.items || []);
      setMigrationRequired(Boolean(catRes.migration_required || reqRes.migration_required));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar Ponte Industrial.");
    }
  }, [sectorFilter]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function runSimulation(oemOverride?: string) {
    const code = oemOverride || selectedOem;
    setSimulating(true);
    try {
      const res = await industrialBridgeApi.simulateLeasing({
        oem_code: code,
        destination_country: destCountry,
        quantity: Number(quantity) || 1,
        financing_partner_type: partnerType,
        lease_term_months: Number(termMonths) || 60,
        down_payment_pct: Number(downPct) || 15,
        apply_investment_incentive: applyIncentive,
      });
      setSimResult(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao simular Leasing Tripartido.");
    } finally {
      setSimulating(false);
    }
  }

  async function submitLeasingRequest() {
    setSubmitting(true);
    try {
      await industrialBridgeApi.createLeasingRequest({
        oem_code: selectedOem,
        destination_country: destCountry,
        quantity: Number(quantity) || 1,
        financing_partner_type: partnerType,
        lease_term_months: Number(termMonths) || 60,
        down_payment_pct: Number(downPct) || 15,
        apply_investment_incentive: applyIncentive,
        local_engineers_assigned: true,
        notes: notes || undefined,
      });
      toast.success("Pedido de Leasing Industrial Tripartido registado com sucesso!");
      setTab("requests");
      await loadData();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao submeter pedido de leasing.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white/90 p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/90">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success">POL-04 · Ponte Industrial China → Angola / SADC</Badge>
            <Badge variant="info">Leasing Tripartido + VCI Landed Cost</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Ponte Industrial OEM &amp; Leasing Tripartido (4 Sectores)
          </h1>
          <p className="max-w-3xl text-sm text-slate-600 dark:text-slate-300">
            Equipamentos industriais verificados com <strong>inspecção pré-embarque SGS/Bureau Veritas</strong>,{" "}
            <strong>kit de peças 24 meses</strong>, formação obrigatória de engenheiros nacionais e cálculo aduaneiro{" "}
            <strong>VCI</strong> integrado a linhas de Leasing Tripartido (Bancos/DFIs/Sinosure).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/talento">
            <Button variant="outline" size="sm">
              <Users className="mr-1.5 h-4 w-4" /> Bolsa de Talento 80–95%
            </Button>
          </Link>
          <Link href="/importacoes">
            <Button variant="primary" size="sm">
              <Ship className="mr-1.5 h-4 w-4" /> Motor Aduaneiro VCI
            </Button>
          </Link>
        </div>
      </div>

      {migrationRequired && (
        <Card className="border-amber-300 bg-amber-50/80 p-4 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-200">
          O catálogo de referência OEM e o simulador já estão operacionais. Execute a migração <code>086_talent_pool_and_industrial_bridge.sql</code> no Supabase para gravar pedidos de Leasing Tripartido.
        </Card>
      )}

      <div className="flex flex-wrap gap-2">
        <Button variant={tab === "catalog" ? "primary" : "outline"} size="sm" onClick={() => setTab("catalog")}>
          <Factory className="mr-1.5 h-4 w-4" /> Catálogo OEM ({items.length})
        </Button>
        <Button variant={tab === "simulator" ? "primary" : "outline"} size="sm" onClick={() => setTab("simulator")}>
          <Calculator className="mr-1.5 h-4 w-4" /> Simulador VCI + Leasing Tripartido
        </Button>
        <Button variant={tab === "requests" ? "primary" : "outline"} size="sm" onClick={() => setTab("requests")}>
          <CheckCircle2 className="mr-1.5 h-4 w-4" /> Meus Pedidos ({requests.length})
        </Button>
      </div>

      {tab === "catalog" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant={sectorFilter === "all" ? "primary" : "outline"} onClick={() => setSectorFilter("all")}>
              Todos os 4 Sectores
            </Button>
            {sectors.map((s) => (
              <Button key={s.id} size="sm" variant={sectorFilter === s.id ? "primary" : "outline"} onClick={() => setSectorFilter(s.id)}>
                {s.label_pt.split("·")[0]}
              </Button>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {items.map((eq) => (
              <Card key={eq.oem_code} className="flex flex-col justify-between space-y-4 p-5">
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="default">{eq.oem_code}</Badge>
                    <span className="text-xs font-mono text-slate-500">HS {eq.hs_code_suggested}</span>
                  </div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">{eq.equipment_name}</h3>
                  <p className="text-xs text-slate-500">{eq.manufacturer_name} · Prazo fabrico: {eq.lead_time_days} dias</p>
                  {eq.specs_summary && <p className="text-xs text-slate-600 dark:text-slate-300">{eq.specs_summary}</p>}
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {eq.sgs_bv_inspection_included && <Badge variant="success"><ShieldCheck className="mr-1 h-3 w-3" /> SGS/BV</Badge>}
                    {eq.spare_parts_24m_included && <Badge variant="info"><Wrench className="mr-1 h-3 w-3" /> Peças 24m</Badge>}
                    {eq.local_engineer_training_included && <Badge variant="success"><Users className="mr-1 h-3 w-3" /> Formação Local</Badge>}
                  </div>
                </div>
                <div className="flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <div>
                    <span className="block text-[11px] text-slate-500">Preço FOB China</span>
                    <strong className="text-base text-slate-900 dark:text-white">
                      USD {Number(eq.fob_price_usd).toLocaleString()}
                    </strong>
                  </div>
                  <Button
                    size="sm"
                    variant="primary"
                    onClick={() => {
                      setSelectedOem(eq.oem_code);
                      setTab("simulator");
                      void runSimulation(eq.oem_code);
                    }}
                  >
                    <Calculator className="mr-1.5 h-3.5 w-3.5" /> Simular VCI + Leasing
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "simulator" && (
        <div className="grid gap-6 lg:grid-cols-5">
          <Card className="space-y-4 p-5 lg:col-span-2">
            <h2 className="text-base font-semibold">Parâmetros VCI &amp; Leasing Tripartido</h2>
            <div className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium">Equipamento OEM</label>
                <select
                  value={selectedOem}
                  onChange={(e) => setSelectedOem(e.target.value)}
                  className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  {items.map((eq) => (
                    <option key={eq.oem_code} value={eq.oem_code}>
                      {eq.oem_code} — {eq.equipment_name.slice(0, 48)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium">País Destino (SADC)</label>
                  <select
                    value={destCountry}
                    onChange={(e) => setDestCountry(e.target.value)}
                    className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  >
                    <option value="AO">Angola (Luanda/Lobito)</option>
                    <option value="MZ">Moçambique (Maputo/Beira)</option>
                    <option value="NA">Namíbia (Walvis Bay)</option>
                    <option value="ZA">África do Sul (Durban)</option>
                    <option value="ZM">Zâmbia (Corredor Lobito)</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Quantidade</label>
                  <Input type="number" min="1" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Parceiro Financeiro (Leasing Tripartido)</label>
                <select
                  value={partnerType}
                  onChange={(e) => setPartnerType(e.target.value)}
                  className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                >
                  {partners.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label_pt} (~{p.annual_rate_usd_pct}% USD)
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium">Prazo (Meses)</label>
                  <Input type="number" min="12" max="120" value={termMonths} onChange={(e) => setTermMonths(e.target.value)} />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Entrada (%)</label>
                  <Input type="number" min="10" max="50" value={downPct} onChange={(e) => setDownPct(e.target.value)} />
                </div>
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
                <input type="checkbox" checked={applyIncentive} onChange={(e) => setApplyIncentive(e.target.checked)} />
                Aplicar benefício fiscal industrial (Lei 10/18 AIPEX / Isenção Direitos Bens de Capital)
              </label>
              <Input placeholder="Notas (ex.: nome do projecto / província)" value={notes} onChange={(e) => setNotes(e.target.value)} />
              <div className="flex flex-wrap gap-2 pt-1">
                <Button variant="primary" size="sm" disabled={simulating} onClick={() => void runSimulation()}>
                  {simulating ? "A calcular..." : "Calcular VCI + Prestação"}
                </Button>
                <Button variant="outline" size="sm" disabled={submitting || !simResult} onClick={() => void submitLeasingRequest()}>
                  {submitting ? "A submeter..." : "Submeter Pedido Tripartido"}
                </Button>
              </div>
            </div>
          </Card>

          <Card className="space-y-4 p-5 lg:col-span-3">
            {!simResult ? (
              <div className="py-12 text-center text-sm text-slate-500">
                Seleccione um equipamento e clique em <strong>Calcular VCI + Prestação</strong> para ver o custo posto no destino (Landed Cost) e a prestação mensal do Leasing Tripartido.
              </div>
            ) : (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">{simResult.equipment_name}</h3>
                    <p className="text-xs text-slate-500">
                      {simResult.destination_port} · HS {simResult.hs_code_suggested} · Qtd: {simResult.quantity}
                    </p>
                  </div>
                  <Badge variant="success">Leasing Tripartido Elegível</Badge>
                </div>

                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                    <span className="block text-[11px] text-slate-500">Valor CIF</span>
                    <strong className="text-sm">USD {simResult.vci_breakdown.cif_total_usd.toLocaleString()}</strong>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                    <span className="block text-[11px] text-slate-500">Custo Posto (VCI Landed)</span>
                    <strong className="text-sm text-emerald-700 dark:text-emerald-400">
                      USD {simResult.vci_breakdown.vci_landed_cost_total_usd.toLocaleString()}
                    </strong>
                  </div>
                  <div className="rounded-xl bg-emerald-50 p-3 dark:bg-emerald-950/40">
                    <span className="block text-[11px] text-emerald-700 dark:text-emerald-300">Prestação Mensal Estimada</span>
                    <strong className="text-base text-emerald-800 dark:text-emerald-200">
                      USD {simResult.tripartite_leasing.estimated_monthly_lease_usd.toLocaleString()}/mês
                    </strong>
                  </div>
                </div>

                <div className="space-y-1.5 rounded-xl border border-slate-200 p-3.5 text-xs dark:border-slate-800">
                  <div className="flex justify-between"><span>FOB China</span><strong>USD {simResult.vci_breakdown.fob_total_usd.toLocaleString()}</strong></div>
                  <div className="flex justify-between"><span>Frete Marítimo + Seguro</span><span>USD {(simResult.vci_breakdown.freight_total_usd + simResult.vci_breakdown.insurance_total_usd).toLocaleString()}</span></div>
                  <div className="flex justify-between"><span>Direitos + IVA ({simResult.destination_country})</span><span>USD {simResult.vci_breakdown.total_duties_and_taxes_usd.toLocaleString()}</span></div>
                  <div className="flex justify-between"><span>Porto, Despacho &amp; Inspecção SGS/BV</span><span>USD {(simResult.vci_breakdown.port_and_clearance_usd + simResult.vci_breakdown.sgs_bv_inspection_usd).toLocaleString()}</span></div>
                  <div className="flex justify-between border-t border-slate-200 pt-1.5 dark:border-slate-700">
                    <span>Entrada ({simResult.tripartite_leasing.down_payment_pct}%) / Financiado ({simResult.tripartite_leasing.lease_term_months}m @ {simResult.tripartite_leasing.annual_rate_usd_pct}%)</span>
                    <strong>USD {simResult.tripartite_leasing.down_payment_usd.toLocaleString()} / {simResult.tripartite_leasing.financed_principal_usd.toLocaleString()}</strong>
                  </div>
                </div>

                <p className="rounded-lg bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-600 dark:bg-slate-800/50 dark:text-slate-300">
                  {simResult.tripartite_leasing.regulatory_model}
                </p>
              </>
            )}
          </Card>
        </div>
      )}

      {tab === "requests" && (
        <div className="space-y-3">
          {requests.length === 0 ? (
            <Card className="p-8 text-center text-sm text-slate-500">
              Ainda não submeteu pedidos de Leasing Industrial Tripartido. Utilize o simulador para estruturar o primeiro equipamento.
            </Card>
          ) : (
            requests.map((r) => (
              <Card key={r.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="info">{r.status}</Badge>
                    <Badge variant="default">{r.oem_code}</Badge>
                  </div>
                  <p className="mt-1 font-semibold">{r.equipment_name} (x{r.quantity}) · {r.destination_country}</p>
                  <p className="text-xs text-slate-500">
                    VCI Landed Cost: USD {Number(r.estimated_vci_landed_cost_usd).toLocaleString()} · Prestação: USD{" "}
                    {Number(r.estimated_monthly_lease_usd).toLocaleString()}/mês ({r.lease_term_months}m)
                  </p>
                </div>
                <span className="text-xs text-slate-400">{new Date(r.created_at).toLocaleDateString()}</span>
              </Card>
            ))
          )}
        </div>
      )}
    </div>
  );
}
