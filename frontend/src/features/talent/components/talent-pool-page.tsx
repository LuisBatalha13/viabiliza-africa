"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Award, Briefcase, CheckCircle2, GraduationCap, ShieldCheck, UserPlus, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/http-client";
import {
  talentApi,
  type EducationOrigin,
  type ProfessionalOrder,
  type ReadinessLevel,
  type TalentProfile,
} from "@/lib/api/talent-industrial-api";

const LEVEL_LABELS: Record<ReadinessLevel, string> = {
  L1_junior_residency: "Nível 1 · Ponte Prática (3–6m)",
  L2_certified_operational: "Nível 2 · Operacional Certificado",
  L3_senior_director: "Nível 3 · Sénior / Perito Ordem",
};

export function TalentPoolPage() {
  const [tab, setTab] = useState<"pool" | "opt_in" | "policy">("pool");
  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [items, setItems] = useState<TalentProfile[]>([]);
  const [filterOrder, setFilterOrder] = useState("ALL");
  const [filterLevel, setFilterLevel] = useState("ALL");

  // Formulário Opt-In
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [institution, setInstitution] = useState("ISPTEC");
  const [eduOrigin, setEduOrigin] = useState<EducationOrigin>("national_university");
  const [order, setOrder] = useState<ProfessionalOrder>("OEAng");
  const [licenseNumber, setLicenseNumber] = useState("");
  const [sector, setSector] = useState("manufacturing");
  const [level, setLevel] = useState<ReadinessLevel>("L2_certified_operational");
  const [yearsExp, setYearsExp] = useState("3");
  const [bio, setBio] = useState("");
  const [consent, setConsent] = useState(false);
  const [saving, setSaving] = useState(false);

  const loadPool = useCallback(async () => {
    setLoading(true);
    try {
      const res = await talentApi.listPool({
        order: filterOrder === "ALL" ? undefined : filterOrder,
        level: filterLevel === "ALL" ? undefined : filterLevel,
      });
      setItems(res.items || []);
      setMigrationRequired(Boolean(res.migration_required));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar Bolsa de Talento.");
    } finally {
      setLoading(false);
    }
  }, [filterOrder, filterLevel]);

  useEffect(() => {
    void loadPool();
  }, [loadPool]);

  async function handleOptInSubmit(e: FormEvent) {
    e.preventDefault();
    if (!consent) {
      toast.error("Consentimento Opt-In obrigatório (Lei 22/11 e Protecção de Dados dos 30 Países).");
      return;
    }
    setSaving(true);
    try {
      await talentApi.registerOptIn({
        full_name: fullName,
        email,
        phone: phone || undefined,
        country_code: "AO",
        nationality_code: "AO",
        education_origin: eduOrigin,
        institution_name: institution,
        professional_order: order,
        order_license_number: licenseNumber || undefined,
        specialty_sector: sector,
        readiness_level: level,
        years_practical_experience: Number(yearsExp) || 0,
        opt_in_consent_granted: true,
        bio_summary: bio || undefined,
      });
      toast.success("Adesão Opt-In registada na Bolsa de Talento Certificado!");
      setTab("pool");
      await loadPool();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao registar na Bolsa de Talento.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white/90 p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/90">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success">POL-03 · Meta 80%–95% Talento Nacional</Badge>
            <Badge variant="info">Opt-In Verificado · Lei 22/11 &amp; 30 Países</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Bolsa de Talento Nacional &amp; Ponte Prática
          </h1>
          <p className="max-w-3xl text-sm text-slate-600 dark:text-slate-300">
            Nenhum projecto financiado via <strong>Viabiliza+ Investor</strong> fica sem engenheiros, economistas,
            contabilistas e técnicos qualificados. Articulação legal <em>Opt-In</em> com Ordens Profissionais
            (<strong>OEAng, OEA, OCPCA</strong>), Universidades e Centros Técnicos (ISPTEC, UAN, INEFOP, CINFOTEC).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/investidor">
            <Button variant="outline" size="sm">
              <Briefcase className="mr-1.5 h-4 w-4" /> Viabiliza+ Investor
            </Button>
          </Link>
          <Link href="/ponte-industrial">
            <Button size="sm" variant="primary">
              Ponte Industrial OEM
            </Button>
          </Link>
        </div>
      </div>

      {migrationRequired && (
        <Card className="border-amber-300 bg-amber-50/80 p-4 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-200">
          Execute a migração <code>086_talent_pool_and_industrial_bridge.sql</code> no Supabase para activar a Bolsa de Talento e a Ponte Industrial.
        </Card>
      )}

      <div className="flex flex-wrap gap-2">
        <Button variant={tab === "pool" ? "primary" : "outline"} size="sm" onClick={() => setTab("pool")}>
          <Users className="mr-1.5 h-4 w-4" /> Bolsa Verificada ({items.length})
        </Button>
        <Button variant={tab === "opt_in" ? "primary" : "outline"} size="sm" onClick={() => setTab("opt_in")}>
          <UserPlus className="mr-1.5 h-4 w-4" /> Adesão Voluntária Opt-In
        </Button>
        <Button variant={tab === "policy" ? "primary" : "outline"} size="sm" onClick={() => setTab("policy")}>
          <ShieldCheck className="mr-1.5 h-4 w-4" /> Programa Ponte Prática &amp; DPA
        </Button>
      </div>

      {tab === "pool" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={filterOrder}
              onChange={(e) => setFilterOrder(e.target.value)}
              className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="ALL">Todas as Ordens</option>
              <option value="OEAng">OEAng (Engenheiros)</option>
              <option value="OEA">OEA (Economistas)</option>
              <option value="OCPCA">OCPCA (Contabilistas)</option>
              <option value="NONE">Formação Técnica / Universitária</option>
            </select>
            <select
              value={filterLevel}
              onChange={(e) => setFilterLevel(e.target.value)}
              className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="ALL">Todos os Níveis de Prontidão</option>
              <option value="L1_junior_residency">Nível 1 · Ponte Prática (3–6m)</option>
              <option value="L2_certified_operational">Nível 2 · Operacional Certificado</option>
              <option value="L3_senior_director">Nível 3 · Sénior / Perito Ordem</option>
            </select>
          </div>

          {loading ? (
            <Card className="p-8 text-center text-sm text-slate-500">A carregar Bolsa de Talento...</Card>
          ) : items.length === 0 ? (
            <Card className="p-8 text-center text-sm text-slate-500">
              Ainda sem profissionais registados com este filtro. Use o separador <strong>Adesão Voluntária Opt-In</strong> para cadastrar o primeiro talento certificado.
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {items.map((p) => (
                <Card key={p.id} className="space-y-2.5 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="success">{LEVEL_LABELS[p.readiness_level] || p.readiness_level}</Badge>
                    <Badge variant="info">{p.professional_order !== "NONE" ? p.professional_order : "Técnico/Univ."}</Badge>
                  </div>
                  <h3 className="font-semibold text-slate-900 dark:text-white">{p.full_name}</h3>
                  <p className="text-xs text-slate-600 dark:text-slate-300">
                    <GraduationCap className="mr-1 inline h-3.5 w-3.5 text-emerald-600" />
                    {p.institution_name} · {p.specialty_sector} · {p.years_practical_experience} anos prática
                  </p>
                  {p.order_license_number && (
                    <p className="text-xs text-slate-500">
                      <Award className="mr-1 inline h-3.5 w-3.5 text-amber-600" />
                      Cédula: {p.order_license_number} ({p.verification_status})
                    </p>
                  )}
                  <div className="flex items-center justify-between border-t border-slate-100 pt-2 text-[11px] text-slate-500 dark:border-slate-800">
                    <span>Nacionalidade: {p.nationality_code} · Consentimento Opt-In Activo</span>
                    <span className="font-semibold text-emerald-700 dark:text-emerald-400">{p.availability_status}</span>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "opt_in" && (
        <Card className="p-6">
          <h2 className="mb-4 text-lg font-semibold">Registo Voluntário (Opt-In) · Bolsa de Talento Certificado</h2>
          <form onSubmit={handleOptInSubmit} className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium">Nome Completo</label>
              <Input required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Eng.ª Maria António" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Email</label>
              <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="maria@exemplo.ao" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Telefone / WhatsApp</label>
              <Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+244 9XX XXX XXX" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Universidade / Centro Técnico / Ordem</label>
              <Input required value={institution} onChange={(e) => setInstitution(e.target.value)} placeholder="ISPTEC, UAN, CINFOTEC, INEFOP..." />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Origem Académica</label>
              <select
                value={eduOrigin}
                onChange={(e) => setEduOrigin(e.target.value as EducationOrigin)}
                className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="national_university">Universidade Nacional (Angola / SADC)</option>
                <option value="technical_center">Instituto Médio / Centro de Formação Técnica</option>
                <option value="foreign_university">Universidade Estrangeira (Diáspora / Bolseiro)</option>
                <option value="professional_order">Membro de Ordem Profissional</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Ordem Profissional</label>
              <select
                value={order}
                onChange={(e) => setOrder(e.target.value as ProfessionalOrder)}
                className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="OEAng">OEAng — Ordem dos Engenheiros de Angola</option>
                <option value="OEA">OEA — Ordem dos Economistas de Angola</option>
                <option value="OCPCA">OCPCA — Ordem dos Contabilistas</option>
                <option value="OTHER">Outra Ordem</option>
                <option value="NONE">Sem Ordem (Técnico / Recém-Formado)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">N.º Cédula Profissional (se aplicável)</label>
              <Input value={licenseNumber} onChange={(e) => setLicenseNumber(e.target.value)} placeholder="Ex.: OEAng-12345" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Sector de Especialidade</label>
              <select
                value={sector}
                onChange={(e) => setSector(e.target.value)}
                className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="manufacturing">Indústria &amp; Manutenção OEM</option>
                <option value="agroindustry">Agroindústria &amp; Agronomia</option>
                <option value="energy">Energia, Electricidade &amp; Solar</option>
                <option value="construction">Construção Civil &amp; Obras Públicas</option>
                <option value="finance_accounting">Finanças, Contabilidade &amp; Auditoria</option>
                <option value="economics_management">Economia, Gestão &amp; Project Finance</option>
                <option value="logistics">Logística, Portos &amp; Despacho</option>
                <option value="it_telecom">TI, Automação &amp; Telecomunicações</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Nível de Prontidão</label>
              <select
                value={level}
                onChange={(e) => setLevel(e.target.value as ReadinessLevel)}
                className="h-10 w-full rounded-md border border-slate-300 bg-white px-3 text-sm dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="L1_junior_residency">Nível 1 · Júnior (Candidato a Ponte Prática 3–6 meses)</option>
                <option value="L2_certified_operational">Nível 2 · Operacional Certificado (com prática)</option>
                <option value="L3_senior_director">Nível 3 · Sénior / Director de Obra / Mentor da Ordem</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Anos de Experiência Prática</label>
              <Input type="number" min="0" step="0.5" value={yearsExp} onChange={(e) => setYearsExp(e.target.value)} />
            </div>
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-medium">Resumo Técnico / Competências</label>
              <Input value={bio} onChange={(e) => setBio(e.target.value)} placeholder="Ex.: Comissionamento de linhas agroindustriais, PLC Siemens, manutenção preventiva..." />
            </div>
            <label className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-950 md:col-span-2">
              <input type="checkbox" className="mt-0.5" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>
                <strong>Consentimento Explícito Opt-In (Lei 22/11 AO &amp; Protecção de Dados 30 Países):</strong> Autorizo
                o Viabiliza+Africa a validar a minha formação/cédula junto da instituição indicada e a partilhar o meu
                perfil profissional com promotores e investidores de projectos financiados para efeitos de estágio prático ou contratação.
              </span>
            </label>
            <div className="md:col-span-2">
              <Button type="submit" disabled={saving} variant="primary">
                <CheckCircle2 className="mr-1.5 h-4 w-4" />
                {saving ? "A registar..." : "Confirmar Adesão Opt-In à Bolsa"}
              </Button>
            </div>
          </form>
        </Card>
      )}

      {tab === "policy" && (
        <Card className="space-y-4 p-6 text-sm text-slate-700 dark:text-slate-300">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
            Como Funciona o Pacto de Talento Nacional (80%–95%) &amp; Ponte Prática
          </h2>
          <ol className="list-decimal space-y-2 pl-5">
            <li>
              <strong>DPA &amp; Convite Oficial:</strong> Cada Ordem (OEAng, OEA, OCPCA), Universidade ou Centro Técnico assina um Acordo de Protecção de Dados (DPA) e divulga o convite oficial aos seus membros/finalistas.
            </li>
            <li>
              <strong>Adesão 100% Opt-In:</strong> Nenhum dado pessoal é importado sem consentimento expresso do titular (gravado também em <code>user_privacy_consents</code>).
            </li>
            <li>
              <strong>Ponte Prática (3–6 meses):</strong> Recém-formados (Nível 1) concluem residência prática supervisionada por membros seniores (Nível 3) antes de integrarem novas fábricas financiadas.
            </li>
            <li>
              <strong>Auditoria Contínua:</strong> A taxa de conteúdo local (meta 80%–95%) é medida no projecto e reflectida no <strong>Relatório de Impacto Governamental</strong>.
            </li>
          </ol>
        </Card>
      )}
    </div>
  );
}
