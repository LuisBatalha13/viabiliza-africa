"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { toast } from "sonner";
import {
  Activity,
  Briefcase,
  CheckCircle2,
  FileSignature,
  Globe2,
  Landmark,
  Lock,
  ShieldCheck,
  Users,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  investorApi,
  type DealRoomListing,
  type InvestorCategory,
  type InvestorInstrument,
  type InvestorProfile,
  type MyInvestmentItem,
} from "@/lib/api/investor-outreach-api";
import { ApiError } from "@/lib/api/http-client";

const CATEGORY_OPTIONS: Array<{ id: InvestorCategory; label: string }> = [
  { id: "institutional_bank", label: "Banco Comercial / Fomento" },
  { id: "institutional_fund_dfi", label: "Fundo PE/VC, DFI, Seguradora ou Fundo de Pensão" },
  { id: "institutional_corporate", label: "Grupo Empresarial / OEM Estratégico" },
  { id: "individual_accredited_national", label: "Investidor Individual Qualificado (Nacional)" },
  { id: "individual_international_diaspora", label: "Investidor Internacional / Diáspora" },
];

export function InvestorDealRoomPage() {
  const [tab, setTab] = useState<"deal_room" | "portfolio" | "profile">("deal_room");
  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);

  const [profile, setProfile] = useState<InvestorProfile | null>(null);
  const [listings, setListings] = useState<DealRoomListing[]>([]);
  const [myInvestments, setMyInvestments] = useState<MyInvestmentItem[]>([]);

  // Form perfil
  const [category, setCategory] = useState<InvestorCategory>("institutional_fund_dfi");
  const [entityName, setEntityName] = useState("");
  const [countryCode, setCountryCode] = useState("AO");
  const [taxId, setTaxId] = useState("");
  const [minTicket, setMinTicket] = useState("25000");
  const [maxTicket, setMaxTicket] = useState("5000000");
  const [accredited, setAccredited] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);

  // Modal/inline funding
  const [fundingTarget, setFundingTarget] = useState<DealRoomListing | null>(null);
  const [fundAmount, setFundAmount] = useState("");
  const [fundInstrument, setFundInstrument] = useState<InvestorInstrument>("equity");
  const [fundNotes, setFundNotes] = useState("");
  const [submittingFund, setSubmittingFund] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [pRes, dRes, mRes] = await Promise.all([
        investorApi.getProfile(),
        investorApi.listDealRoom(),
        investorApi.listMyInvestments(),
      ]);
      setMigrationRequired(Boolean(pRes.migration_required || dRes.migration_required));
      if (pRes.profile) {
        setProfile(pRes.profile);
        setCategory(pRes.profile.investor_category);
        setEntityName(pRes.profile.entity_name);
        setCountryCode(pRes.profile.country_code);
        setTaxId(pRes.profile.tax_or_reg_id || "");
        setMinTicket(String(pRes.profile.min_ticket_usd || 25000));
        setMaxTicket(String(pRes.profile.max_ticket_usd || 5000000));
        setAccredited(Boolean(pRes.profile.accredited_declared));
      }
      setListings(dRes.items || []);
      setMyInvestments(mRes.items || []);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar Portal Viabiliza+ Investor.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const res = await investorApi.upsertProfile({
        investor_category: category,
        entity_name: entityName,
        country_code: countryCode.toUpperCase(),
        is_international: countryCode.toUpperCase() !== "AO",
        tax_or_reg_id: taxId || null,
        min_ticket_usd: Number(minTicket) || 25000,
        max_ticket_usd: Number(maxTicket) || 5000000,
        accredited_declared: accredited,
      });
      setProfile(res.profile);
      toast.success("Perfil de investidor guardado com sucesso.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao guardar perfil.");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleSignNda(listing: DealRoomListing) {
    try {
      await investorApi.signNda(listing.id);
      toast.success("NDA assinado digitalmente. Data Room e estudo completo desbloqueados.");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao assinar NDA.");
    }
  }

  async function handleConfirmFunding(e: FormEvent) {
    e.preventDefault();
    if (!fundingTarget) return;
    setSubmittingFund(true);
    try {
      const res = await investorApi.fundProject(fundingTarget.id, {
        instrument_type: fundInstrument,
        commitment_amount: Number(fundAmount),
        currency: fundingTarget.currency,
        notes: fundNotes,
      });
      toast.success(
        res.investcontrol_unlocked
          ? "Financiamento registado! Acesso automático ao InvestControl 360 activado."
          : "Compromisso registado."
      );
      setFundingTarget(null);
      setFundAmount("");
      setFundNotes("");
      await loadAll();
      setTab("portfolio");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao confirmar financiamento.");
    } finally {
      setSubmittingFund(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      {/* Cabeçalho Institucional */}
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white/90 p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/90">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <Badge variant="success">
              Viabiliza+ Investor · Banco de Projectos
            </Badge>
            <Badge variant="info">
              Acesso Automático InvestControl 360
            </Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Banco de Projectos Bancáveis &amp; Controlo Pós-Investimento
          </h1>
          <p className="max-w-3xl text-sm text-slate-600 dark:text-slate-300">
            Captação curada para investidores institucionais e individuais (nacionais e internacionais). Projectos
            auditados pelo motor VDI, com política de <strong>80%–95% de talento nacional qualificado</strong> e
            provisionamento imediato do <strong>InvestControl 360</strong> assim que o projecto é financiado.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link href="/talento">
            <Button variant="outline" size="sm">
              <Users className="mr-1.5 h-4 w-4" /> Talento 80–95%
            </Button>
          </Link>
          <Link href="/ponte-industrial">
            <Button variant="outline" size="sm">
              Ponte Industrial
            </Button>
          </Link>
          <Link href="/financiador">
            <Button variant="outline" size="sm">
              <Landmark className="mr-1.5 h-4 w-4" /> Portal Bancário
            </Button>
          </Link>
          <Link href="/investcontrol">
            <Button size="sm" className="bg-emerald-700 text-white hover:bg-emerald-800">
              <Activity className="mr-1.5 h-4 w-4" /> InvestControl 360
            </Button>
          </Link>
        </div>
      </div>

      {migrationRequired && (
        <Card className="border-amber-300 bg-amber-50/80 p-4 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-200">
          Execute a migração <code>085_investor_deal_room_and_outreach.sql</code> no Supabase para activar a persistência do Banco de Projectos e Perfis de Investidor.
        </Card>
      )}

      {/* Abas */}
      <div className="flex flex-wrap gap-2">
        <Button variant={tab === "deal_room" ? "primary" : "outline"} size="sm" onClick={() => setTab("deal_room")}>
          <Briefcase className="mr-1.5 h-4 w-4" /> Banco de Projectos ({listings.length})
        </Button>
        <Button variant={tab === "portfolio" ? "primary" : "outline"} size="sm" onClick={() => setTab("portfolio")}>
          <Activity className="mr-1.5 h-4 w-4" /> Meus Investimentos &amp; InvestControl ({myInvestments.length})
        </Button>
        <Button variant={tab === "profile" ? "primary" : "outline"} size="sm" onClick={() => setTab("profile")}>
          <ShieldCheck className="mr-1.5 h-4 w-4" /> Perfil &amp; KYC ({profile?.kyc_status === "verified" ? "Verificado" : "Configurar"})
        </Button>
      </div>

      {/* TAB 1: Deal Room */}
      {tab === "deal_room" && (
        <div className="space-y-4">
          {loading ? (
            <Card className="p-8 text-center text-sm text-slate-500">A carregar oportunidades bancáveis...</Card>
          ) : listings.length === 0 ? (
            <Card className="p-8 text-center text-sm text-slate-500">
              Ainda não existem projectos publicados no Banco de Projectos. Promotores com estudos <strong>VDI GO</strong> podem publicar directamente a partir do seu projecto.
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {listings.map((item) => (
                <Card key={item.id} className="flex flex-col justify-between space-y-4 p-5">
                  <div className="space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <Badge className="bg-emerald-600 text-white">{item.vdi_decision}</Badge>
                      <span className="text-xs font-medium text-slate-500">
                        {item.country_code} · {item.sector}
                      </span>
                    </div>
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{item.anonymized_title}</h3>
                    {item.teaser_summary && (
                      <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300">{item.teaser_summary}</p>
                    )}
                    <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
                      <div>
                        <span className="block text-slate-500">Alvo</span>
                        <strong className="text-slate-900 dark:text-white">
                          {Number(item.target_funding_amount).toLocaleString()} {item.currency}
                        </strong>
                      </div>
                      <div>
                        <span className="block text-slate-500">VIRI / Bankab.</span>
                        <strong className="text-emerald-700 dark:text-emerald-400">
                          {item.viri_score ?? "—"} / {item.bankability_score ?? "—"}
                        </strong>
                      </div>
                      <div>
                        <span className="block text-slate-500">Talento Nac.</span>
                        <strong className="text-slate-900 dark:text-white">
                          <Users className="mr-1 inline h-3.5 w-3.5 text-emerald-600" />
                          {item.national_talent_target_pct}%
                        </strong>
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                    {!item.nda_signed ? (
                      <Button size="sm" variant="outline" onClick={() => void handleSignNda(item)}>
                        <FileSignature className="mr-1.5 h-4 w-4" /> Assinar NDA &amp; Abrir Data Room
                      </Button>
                    ) : (
                      <>
                        {item.project_id && (
                          <Link href={`/projects/${item.project_id}`}>
                            <Button size="sm" variant="outline">
                              <Lock className="mr-1.5 h-3.5 w-3.5 text-emerald-600" /> Ver Estudo &amp; Data Room
                            </Button>
                          </Link>
                        )}
                        {item.investcontrol_unlocked ? (
                          <Link href="/investcontrol">
                            <Button size="sm" className="bg-emerald-700 text-white hover:bg-emerald-800">
                              <Activity className="mr-1.5 h-4 w-4" /> Abrir InvestControl 360
                            </Button>
                          </Link>
                        ) : (
                          <Button
                            size="sm"
                            className="bg-slate-900 text-white hover:bg-slate-800 dark:bg-emerald-700"
                            onClick={() => {
                              setFundingTarget(item);
                              setFundAmount(String(item.min_investor_ticket || 25000));
                            }}
                          >
                            <CheckCircle2 className="mr-1.5 h-4 w-4" /> Financiar &amp; Activar 360°
                          </Button>
                        )}
                      </>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          )}

          {fundingTarget && (
            <Card className="border-emerald-500/40 p-5 shadow-md">
              <h3 className="mb-3 text-base font-semibold">
                Confirmar Financiamento — {fundingTarget.anonymized_title}
              </h3>
              <form onSubmit={handleConfirmFunding} className="grid gap-3 md:grid-cols-3">
                <div>
                  <label className="mb-1 block text-xs font-medium">Instrumento</label>
                  <select
                    value={fundInstrument}
                    onChange={(e) => setFundInstrument(e.target.value as InvestorInstrument)}
                    className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm dark:border-slate-700 dark:bg-slate-900"
                  >
                    <option value="equity">Equity / Participação</option>
                    <option value="debt">Dívida / Crédito</option>
                    <option value="mezzanine">Mezzanine</option>
                    <option value="leasing">Leasing Industrial Tripartido</option>
                    <option value="co_investment">Co-Investimento</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Montante ({fundingTarget.currency})</label>
                  <Input
                    type="number"
                    min="1"
                    step="any"
                    required
                    value={fundAmount}
                    onChange={(e) => setFundAmount(e.target.value)}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">Notas / Condições</label>
                  <Input
                    placeholder="Ex.: Tranche 1 condicionada a entrega de máquinas"
                    value={fundNotes}
                    onChange={(e) => setFundNotes(e.target.value)}
                  />
                </div>
                <div className="flex items-center gap-2 md:col-span-3">
                  <Button type="submit" disabled={submittingFund} className="bg-emerald-700 text-white hover:bg-emerald-800">
                    {submittingFund ? "A activar InvestControl 360..." : "Confirmar Financiamento & Activar InvestControl 360"}
                  </Button>
                  <Button type="button" variant="ghost" onClick={() => setFundingTarget(null)}>
                    Cancelar
                  </Button>
                </div>
              </form>
            </Card>
          )}
        </div>
      )}

      {/* TAB 2: Meus Investimentos */}
      {tab === "portfolio" && (
        <div className="space-y-3">
          {myInvestments.length === 0 ? (
            <Card className="p-8 text-center text-sm text-slate-500">
              Ainda não possui compromissos ou financiamentos activos. Explore o Banco de Projectos para começar.
            </Card>
          ) : (
            myInvestments.map((inv) => (
              <Card key={inv.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="default">{inv.status.toUpperCase()}</Badge>
                    <Badge variant="success">
                      {inv.instrument_type}
                    </Badge>
                  </div>
                  <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                    {inv.project_deal_room_listings?.anonymized_title || `Projecto ${inv.project_id.slice(0, 8)}`}
                  </p>
                  <p className="text-xs text-slate-500">
                    Compromisso: {Number(inv.commitment_amount).toLocaleString()} {inv.currency} · Meta Talento Nacional:{" "}
                    {inv.project_deal_room_listings?.national_talent_target_pct ?? 85}%
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Link href={`/projects/${inv.project_id}`}>
                    <Button size="sm" variant="outline">Estudo &amp; Data Room</Button>
                  </Link>
                  {inv.investcontrol_granted && (
                    <Link href="/investcontrol">
                      <Button size="sm" className="bg-emerald-700 text-white hover:bg-emerald-800">
                        <Activity className="mr-1.5 h-4 w-4" /> InvestControl 360
                      </Button>
                    </Link>
                  )}
                </div>
              </Card>
            ))
          )}
        </div>
      )}

      {/* TAB 3: Perfil & KYC */}
      {tab === "profile" && (
        <Card className="p-6">
          <div className="mb-4 flex items-center gap-2">
            <Globe2 className="h-5 w-5 text-emerald-600" />
            <h2 className="text-lg font-semibold">Perfil de Investidor (Institucional ou Individual · Nacional / Internacional)</h2>
          </div>
          <form onSubmit={handleSaveProfile} className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Categoria de Investidor</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as InvestorCategory)}
                className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              >
                {CATEGORY_OPTIONS.map((o) => (
                  <option key={o.id} value={o.id}>{o.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Nome da Instituição / Investidor</label>
              <Input required value={entityName} onChange={(e) => setEntityName(e.target.value)} placeholder="Ex.: Fundo Atlântico / João Silva" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">País (ISO-2)</label>
              <Input maxLength={2} value={countryCode} onChange={(e) => setCountryCode(e.target.value.toUpperCase())} placeholder="AO, ZA, PT, GB..." />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">NIF / Registo Comercial / Passaporte (KYC)</label>
              <Input value={taxId} onChange={(e) => setTaxId(e.target.value)} placeholder="Necessário para verificação KYC" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Ticket Mínimo (USD)</label>
              <Input type="number" value={minTicket} onChange={(e) => setMinTicket(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Ticket Máximo (USD)</label>
              <Input type="number" value={maxTicket} onChange={(e) => setMaxTicket(e.target.value)} />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 md:col-span-2">
              <input type="checkbox" checked={accredited} onChange={(e) => setAccredited(e.target.checked)} />
              Declaro cumprir os critérios de investidor qualificado / institucional e aceito a política não-custodial do Viabiliza+Africa.
            </label>
            <div className="md:col-span-2">
              <Button type="submit" disabled={savingProfile} className="bg-emerald-700 text-white hover:bg-emerald-800">
                {savingProfile ? "A guardar..." : "Guardar Perfil & Validar KYC"}
              </Button>
            </div>
          </form>
        </Card>
      )}
    </div>
  );
}
