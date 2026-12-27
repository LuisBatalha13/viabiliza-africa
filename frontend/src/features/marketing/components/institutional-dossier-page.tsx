"use client";

import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import {
  ArrowRight,
  Building2,
  Check,
  CheckCircle2,
  Copy,
  Cpu,
  Database,
  FileCheck2,
  GraduationCap,
  Landmark,
  MessageCircle,
  Printer,
  Scale,
  ShieldCheck,
} from "lucide-react";

import { MarketingShell } from "@/features/marketing/components/marketing-shell";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  WHATSAPP_COMMERCIAL_PHONE,
  WHATSAPP_COMMERCIAL_URL,
} from "@/lib/constants/community-links";

const PROOF_METRICS = [
  {
    value: "11.633",
    labelPt: "Observações Reais D1/E4",
    labelEn: "Real D1/E4 Observations",
    labelFr: "Observations Réelles D1/E4",
    subPt: "30 países africanos · 4 sectores · 0% dados sintéticos",
    subEn: "30 African countries · 4 sectors · 0% synthetic data",
    subFr: "30 pays africains · 4 secteurs · 0% données synthétiques",
  },
  {
    value: "5",
    labelPt: "Pareceres Independentes VDI",
    labelEn: "VDI Independent Verdicts",
    labelFr: "Avis Indépendants VDI",
    subPt: "GO · CONDITIONAL GO · REDESIGN · DEFER · NO-GO",
    subEn: "GO · CONDITIONAL GO · REDESIGN · DEFER · NO-GO",
    subFr: "GO · CONDITIONAL GO · REDESIGN · DEFER · NO-GO",
  },
  {
    value: "6",
    labelPt: "Cenários de Resistência",
    labelEn: "Stress Test Scenarios",
    labelFr: "Scénarios de Résistance",
    subPt: "Inclui choque cambial +25%, receitas -20% e custos +20%",
    subEn: "Includes +25% FX shock, -20% revenue & +20% cost stress",
    subFr: "Inclut choc de change +25%, ventes -20% et coûts +20%",
  },
  {
    value: "SHA-256",
    labelPt: "Rastreabilidade Integral",
    labelEn: "Full Cryptographic Lineage",
    labelFr: "Traçabilité Intégrale",
    subPt: "Calculation Lineage, QR Code & anonimização k ≥ 5 (APD)",
    subEn: "Calculation Lineage, QR Code & k ≥ 5 anonymization",
    subFr: "Calculation Lineage, QR Code & anonymisation k ≥ 5",
  },
] as const;

const PARTNERSHIP_TRACKS = [
  {
    id: "banks",
    icon: Landmark,
    badgePt: "BFA · BAI · BIC · Atlântico · Standard Bank · BDA · FADA",
    badgeEn: "Commercial Banks & DFIs (Angola & SADC)",
    badgeFr: "Banques Commerciales & IFI (Angola & SADC)",
    titlePt: "Bancos Comerciais & Instituições de Desenvolvimento",
    titleEn: "Commercial Banks & Development Finance Institutions",
    titleFr: "Banques Commerciales & Institutions de Développement",
    needPt: "Reduzir risco de crédito e tempo de análise de dossiers sem stress test cambial nem Data Room organizado.",
    needEn: "Reduce credit risk and appraisal time on dossiers lacking FX stress tests or structured Data Rooms.",
    needFr: "Réduire le risque de crédit et le temps d'analyse des dossiers sans stress test ni Data Room.",
    offerPt: "Portal Financiador + Parecer VDI + Bankability Readiness Score + Lineage SHA-256 + InvestControl 360 pós-desembolso.",
    offerEn: "Lender Portal + VDI Opinion + Bankability Readiness Score + SHA-256 Lineage + InvestControl 360 post-disbursement.",
    offerFr: "Portail Financeur + Avis VDI + Bankability Readiness + Lineage SHA-256 + InvestControl 360.",
    modelPt: "Piloto gratuito de 60 dias (5 a 10 dossiers) → Licença Institucional anual.",
    modelEn: "Free 60-day pilot (5–10 dossiers) → Annual Institutional License.",
    modelFr: "Pilote gratuit de 60 jours (5–10 dossiers) → Licence Institutionnelle annuelle.",
  },
  {
    id: "aipex",
    icon: Building2,
    badgePt: "AIPEX · Agências de Promoção · Governos SADC",
    badgeEn: "AIPEX · Investment Agencies · SADC Governments",
    badgeFr: "AIPEX · Agences d'Investissement · Gouvernements SADC",
    titlePt: "Agências de Investimento & Sector Público",
    titleEn: "Investment Promotion Agencies & Public Sector",
    titleFr: "Agences de Promotion des Investissements & Secteur Public",
    needPt: "Receber projectos de investimento privado melhor estruturados, comparáveis e com menores taxas de rejeição.",
    needEn: "Receive better-structured private investment dossiers with higher bankability and lower rejection rates.",
    needFr: "Recevoir des projets d'investissement privé mieux structurés et plus bancables.",
    offerPt: "Triagem prévia em 2 minutos (/screening) + Parecer VDI + Portfolio Capital Rationing sob restrição orçamental.",
    offerEn: "2-minute pre-screening (/screening) + VDI Opinion + Portfolio Capital Rationing under budget caps.",
    offerFr: "Pré-tri en 2 minutes (/screening) + Avis VDI + Optimisation de Portefeuille sous contrainte budgétaire.",
    modelPt: "Protocolo de Cooperação + Piloto controlado de 60 dias (20 projectos).",
    modelEn: "Cooperation Protocol + 60-day controlled pilot (20 projects).",
    modelFr: "Protocole de Coopération + Pilote contrôlé de 60 jours (20 projets).",
  },
  {
    id: "orders",
    icon: Scale,
    badgePt: "OEA · OCPCA · OEAng",
    badgeEn: "OEA · OCPCA · OEAng",
    badgeFr: "OEA · OCPCA · OEAng",
    titlePt: "Ordens Profissionais (Economistas, Contabilistas & Engenheiros)",
    titleEn: "Professional Orders (Economists, Accountants & Engineers)",
    titleFr: "Ordres Professionnels (Économistes, Comptables & Ingénieurs)",
    needPt: "Modernizar a prática técnica dos membros com modelação determinística auditável e formação certificada.",
    needEn: "Modernize member practice with auditable deterministic modelling and certified continuous training.",
    needFr: "Moderniser la pratique des membres avec une modélisation déterministe auditable.",
    offerPt: "Condições preferenciais + Escritório Digital + Workshops de Modelação Financeira & VDI + Selo Metodológico.",
    offerEn: "Member preferred terms + Digital Practice + Financial Modelling & VDI Workshops + Methodological Seal.",
    offerFr: "Tarifs préférentiels membres + Bureau Digital + Ateliers Modélisation & VDI + Label Méthodologique.",
    modelPt: "Protocolo Institucional 3 anos + Certificação Conjunta (EAC / CCI).",
    modelEn: "3-year Institutional Protocol + Joint Certification (EAC / CCI).",
    modelFr: "Protocole Institutionnel 3 ans + Certification Conjointe (EAC / CCI).",
  },
  {
    id: "industry",
    icon: Database,
    badgePt: "AIA · INE · BODIVA · Despachantes & Indústria",
    badgeEn: "AIA · INE · BODIVA · Industry & Customs",
    badgeFr: "AIA · INE · BODIVA · Industrie & Douanes",
    titlePt: "Associações Industriais, Estatística Oficial & Comércio Externo",
    titleEn: "Industrial Associations, Official Statistics & External Trade",
    titleFr: "Associations Industrielles, Statistiques Officielles & Douanes",
    needPt: "Indicadores tempestivos de produção industrial (DST 001/2026) e previsibilidade real de custos aduaneiros.",
    needEn: "Timely industrial production indices (DST 001/2026) and real import landed-cost predictability.",
    needFr: "Indicateurs industriels rapides (DST 001/2026) et prévisibilité réelle des coûts douaniers.",
    offerPt: "Índice Viabiliza+Indústrias com supressão k ≥ 5 (Lei 22/11 APD) + Viabiliza Customs Intelligence (VCI).",
    offerEn: "Viabiliza+Industries Index with k ≥ 5 privacy suppression + Viabiliza Customs Intelligence (VCI).",
    offerFr: "Indice Viabiliza+Industries (confidentialité k ≥ 5) + Viabiliza Customs Intelligence (VCI).",
    modelPt: "Acordo Técnico de Painel Estatístico & Boletim Trimestral.",
    modelEn: "Statistical Panel Technical Agreement & Quarterly Bulletin.",
    modelFr: "Accord Technique de Panel Statistique & Bulletin Trimestriel.",
  },
  {
    id: "academia",
    icon: GraduationCap,
    badgePt: "UAN · UCAN · ISPTEC · ULA · UMA · UPRA",
    badgeEn: "UAN · UCAN · ISPTEC · ULA · UMA · UPRA",
    badgeFr: "UAN · UCAN · ISPTEC · ULA · UMA · UPRA",
    titlePt: "Universidades & Centros de Investigação (Summit 2028)",
    titleEn: "Universities & Research Centers (Summit 2028)",
    titleFr: "Universités & Centres de Recherche (Summit 2028)",
    needPt: "Laboratório prático de avaliação de investimentos com dados reais de Angola, BODIVA e SADC.",
    needEn: "Hands-on investment appraisal laboratory using live Angola, BODIVA & SADC market data.",
    needFr: "Laboratoire pratique d'évaluation d'investissements avec des données réelles Angola, BODIVA et SADC.",
    offerPt: "Edição Académica + Validation Lab (Excel/R/Stata) + Casos Reais + Bolsas de Investigação.",
    offerEn: "Academic Edition + Validation Lab (Excel/R/Stata) + Real Cases + Research Fellowships.",
    offerFr: "Édition Académique + Validation Lab (Excel/R/Stata) + Cas Réels + Bourses de Recherche.",
    modelPt: "Protocolo Académico + Piloto 90 Dias + Integração Viabiliza Summit 2028.",
    modelEn: "Academic Protocol + 90-Day Pilot + Viabiliza Summit 2028 Integration.",
    modelFr: "Protocole Académique + Pilote 90 Jours + Intégration Summit 2028.",
  },
] as const;

const OUTREACH_LETTER_PT = `Assunto: Proposta de Piloto Técnico (60 dias, sem custos) — Avaliação Independente e Prontidão Bancária de Projectos (Viabiliza+Africa)

Exmo.(a) Director(a) de Crédito / Investimentos,

Desenvolvemos o Viabiliza+Africa, uma plataforma africana de inteligência financeira e avaliação independente de investimentos concebida sob o princípio de que "não fazemos os números justificar decisões — fazemos as evidências orientar decisões".

A plataforma integra num único ambiente auditável:
1. Motor financeiro determinístico com 3 mapas reconciliados (PGC/IFRS) e fórmulas vivas;
2. Viabiliza+ Decision Intelligence (VDI) com testes de resistência cambial (+25%) e operacional, 5 pareceres (GO a NO-GO) e índice VIRI;
3. Bankability Readiness Score & Data Room estruturado com referências reais D1/E4 (11.633 observações em 30 países);
4. Calculation Lineage com hash criptográfico SHA-256 de cada indicador;
5. InvestControl 360 para monitorização físico-financeira e reavaliação contínua pós-desembolso.

Propomos uma demonstração técnica de 15 minutos e um piloto controlado de 60 dias (sem custos) sobre 5 a 10 processos reais (anonimizados ou internos) para a vossa equipa validar o ganho de velocidade e rigor na triagem de crédito.

Dossier online: https://www.viabiliza-africa.com/institucional

Com os melhores cumprimentos,
Luís José João Batalha
Economista (OEA) · Contabilista Certificado · Fundador, Viabiliza+Africa
www.viabiliza-africa.com · +244 944 199 133 · comercial@viabiliza.africa`;

export function InstitutionalDossierPage() {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const [copied, setCopied] = useState(false);

  async function handleCopyLetter() {
    try {
      await navigator.clipboard.writeText(OUTREACH_LETTER_PT);
      setCopied(true);
      toast.success(
        t3(
          "Minuta de carta institucional copiada!",
          "Institutional outreach letter copied!",
          "Modèle de lettre institutionnelle copié !",
        ),
      );
      setTimeout(() => setCopied(false), 2500);
    } catch {
      toast.error(t3("Não foi possível copiar automaticamente.", "Could not copy automatically.", "Copie impossible."));
    }
  }

  function handlePrintPdf() {
    window.print();
  }

  return (
    <MarketingShell>
      <div className="bg-[#f8faf9] pb-20 pt-10 text-zinc-900 print:bg-white print:py-0">
        {/* HERO INSTITUCIONAL */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="rounded-3xl border border-zinc-200 bg-[#0a1a2e] p-8 text-white shadow-xl sm:p-12 print:rounded-none print:border-zinc-300 print:bg-white print:text-zinc-900 print:shadow-none">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <span className="inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-950/60 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-300 print:border-emerald-700 print:bg-emerald-50 print:text-emerald-900">
                <ShieldCheck className="h-3.5 w-3.5" />
                {t3(
                  "Dossier Institucional · Angola & SADC 2027",
                  "Institutional Dossier · Angola & SADC 2027",
                  "Dossier Institutionnel · Angola & SADC 2027",
                )}
              </span>

              <div className="flex flex-wrap gap-2 print:hidden">
                <button
                  type="button"
                  onClick={handlePrintPdf}
                  className="inline-flex items-center gap-2 rounded-lg border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/20"
                >
                  <Printer className="h-3.5 w-3.5" />
                  {t3("Imprimir / Guardar PDF", "Print / Save PDF", "Imprimer / Enregistrer PDF")}
                </button>
                <a
                  href={WHATSAPP_COMMERCIAL_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-lg bg-[#047857] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#065f46]"
                >
                  <MessageCircle className="h-3.5 w-3.5" />
                  {t3("Agendar Demo 15 min", "Book 15-min Demo", "Réserver Démo 15 min")}
                </a>
              </div>
            </div>

            <h1 className="mt-6 max-w-4xl text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-[2.65rem]">
              {t3(
                "Viabiliza+Africa: não fazemos os números justificar decisões. Fazemos as evidências orientar decisões.",
                "Viabiliza+Africa: we don't make numbers justify decisions. We let evidence guide decisions.",
                "Viabiliza+Africa : nous ne faisons pas les chiffres justifier des décisions. Nous laissons les preuves guider les décisions.",
              )}
            </h1>

            <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-200 sm:text-base print:text-zinc-700">
              {t3(
                "Infraestrutura africana de avaliação independente de investimentos, prontidão bancária, inteligência aduaneira (VCI) e controlo pós-desembolso — desenhada para Bancos Comerciais, DFIs, AIPEX, Ordens Profissionais e Universidades.",
                "African infrastructure for independent investment appraisal, bankability readiness, customs intelligence (VCI), and post-disbursement control — engineered for Commercial Banks, DFIs, Investment Agencies, Professional Orders, and Universities.",
                "Infrastructure africaine d'évaluation indépendante d'investissements, de bancabilité, d'intelligence douanière (VCI) et de suivi post-décaissement — conçue pour Banques, IFI, Agences, Ordres et Universités.",
              )}
            </p>

            <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {PROOF_METRICS.map((m) => (
                <div
                  key={m.value}
                  className="rounded-2xl border border-white/15 bg-white/5 p-4 print:border-zinc-200 print:bg-zinc-50"
                >
                  <p className="text-2xl font-extrabold tracking-tight text-emerald-300 print:text-[#047857]">
                    {m.value}
                  </p>
                  <p className="mt-1 text-xs font-bold text-white print:text-zinc-900">
                    {t3(m.labelPt, m.labelEn, m.labelFr)}
                  </p>
                  <p className="mt-1 text-[11px] leading-snug text-slate-300 print:text-zinc-600">
                    {t3(m.subPt, m.subEn, m.subFr)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ARQUITECTURA DE CONFIANÇA (SEPARAÇÃO DE RESPONSABILIDADES) */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <div className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-[#047857]">
              <Cpu className="h-4 w-4" />
              {t3(
                "Arquitectura Auditável · Separação Estrita de Responsabilidades",
                "Auditable Architecture · Strict Separation of Responsibilities",
                "Architecture Auditable · Séparation Stricte des Responsabilités",
              )}
            </div>
            <h2 className="mt-2 text-2xl font-bold text-zinc-900">
              {t3(
                "Por que os Comités de Crédito confiam no Viabiliza+Africa",
                "Why Credit Committees trust Viabiliza+Africa",
                "Pourquoi les Comités de Crédit font confiance à Viabiliza+Africa",
              )}
            </h2>

            <div className="mt-6 grid gap-4 md:grid-cols-3">
              <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-5">
                <p className="text-xs font-bold uppercase tracking-wider text-[#047857]">
                  01 · {t3("Motor Determinístico (Python)", "Deterministic Engine (Python)", "Moteur Déterministe (Python)")}
                </p>
                <p className="mt-2 text-sm font-semibold text-zinc-900">
                  {t3("Calcula com 100% de reprodutibilidade", "Computes with 100% reproducibility", "Calcule avec 100% de reproductibilité")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "VAL, TIR, MTIR, WACC, DSCR, LLCR, Balanço PGC/IFRS (Activo = Passivo + CP), Monte Carlo correlacionado e fórmulas vivas no Excel — validados por 500+ testes automatizados em CI.",
                    "NPV, IRR, MIRR, WACC, DSCR, LLCR, PGC/IFRS Balance Sheet reconciliation, correlated Monte Carlo & live Excel formulas — guarded by 500+ automated CI tests.",
                    "VAN, TRI, TRIM, WACC, DSCR, LLCR, Bilan PGC/IFRS réconcilié, Monte Carlo corrélé et formules Excel vivantes.",
                  )}
                </p>
              </div>

              <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-5">
                <p className="text-xs font-bold uppercase tracking-wider text-[#0B2265]">
                  02 · {t3("Regras Auditáveis (VDI)", "Auditable Rules (VDI)", "Règles Auditables (VDI)")}
                </p>
                <p className="mt-2 text-sm font-semibold text-zinc-900">
                  {t3("Decide por critérios explícitos e hard-gates", "Decides via explicit criteria & hard-gates", "Décide via critères explicites et hard-gates")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "Emite parecer independente (GO, CONDITIONAL GO, REDESIGN, DEFER, NO-GO), testa 6 choques de stress, audita pressupostos contra 11.633 referências D1/E4 e compara 5 alternativas (incluindo Não Investir).",
                    "Issues independent verdicts (GO to NO-GO), runs 6 stress shocks, audits assumptions against 11,633 D1/E4 benchmarks, and compares 5 alternatives (including Do Not Invest).",
                    "Émet un avis indépendant (GO à NO-GO), exécute 6 tests de résistance et compare 5 alternatives.",
                  )}
                </p>
              </div>

              <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-5">
                <p className="text-xs font-bold uppercase tracking-wider text-amber-700">
                  03 · {t3("Camada Explicativa (IA)", "Explanatory Layer (AI)", "Couche Explicative (IA)")}
                </p>
                <p className="mt-2 text-sm font-semibold text-zinc-900">
                  {t3("Explica sem nunca alterar um único número", "Explains without ever altering a single number", "Explique sans jamais altérer un seul chiffre")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "A IA redige a síntese executiva vinculada ao parecer determinístico e ao selo SHA-256 — zero alucinação financeira, cumprimento integral de VFTA-DQ-001 e Lei 22/11 (APD k ≥ 5).",
                    "AI drafts executive explanations strictly bound to deterministic outputs and SHA-256 hashes — zero financial hallucination and full k ≥ 5 privacy compliance.",
                    "L'IA rédige la synthèse exécutive strictement liée aux résultats déterministes et au sceau SHA-256.",
                  )}
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* PROGRAMAS DE PARCERIA INSTITUCIONAL */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <div className="mb-5">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#047857]">
              {t3("Mapa de Parcerias Estratégicas", "Strategic Partnership Tracks", "Programmes de Partenariat Stratégique")}
            </p>
            <h2 className="mt-1 text-2xl font-bold text-zinc-900">
              {t3(
                "Modelos de Cooperação para Angola e Expansão SADC",
                "Cooperation Models for Angola & SADC Expansion",
                "Modèles de Coopération pour l'Angola et la SADC",
              )}
            </h2>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {PARTNERSHIP_TRACKS.map((track) => {
              const Icon = track.icon;
              return (
                <div
                  key={track.id}
                  className="flex flex-col justify-between rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-[#047857]">
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="rounded-full border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-[10px] font-bold text-zinc-600">
                        {t3(track.badgePt, track.badgeEn, track.badgeFr)}
                      </span>
                    </div>
                    <h3 className="mt-4 text-lg font-bold text-zinc-900">
                      {t3(track.titlePt, track.titleEn, track.titleFr)}
                    </h3>
                    <div className="mt-3 space-y-2 text-xs leading-relaxed text-zinc-600">
                      <p>
                        <strong className="text-zinc-800">{t3("Desafio:", "Challenge:", "Défi :")}</strong>{" "}
                        {t3(track.needPt, track.needEn, track.needFr)}
                      </p>
                      <p>
                        <strong className="text-zinc-800">{t3("Solução Viabiliza+:", "Viabiliza+ Solution:", "Solution Viabiliza+ :")}</strong>{" "}
                        {t3(track.offerPt, track.offerEn, track.offerFr)}
                      </p>
                    </div>
                  </div>
                  <div className="mt-4 border-t border-zinc-100 pt-3">
                    <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#047857]">
                      <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                      <span>{t3(track.modelPt, track.modelEn, track.modelFr)}</span>
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* PROPOSTA DE PILOTO CONTROLADO DE 60 DIAS */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-6 sm:p-8 print:border-zinc-300 print:bg-white">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#047857]">
                  {t3("Sem Custos · Baixo Risco · Resultados Mensuráveis", "Zero Cost · Low Risk · Measurable Outcomes", "Sans Frais · Risque Maîtrisé · Résultats Mesurables")}
                </p>
                <h2 className="mt-1 text-2xl font-bold text-zinc-900">
                  {t3(
                    "Piloto Técnico Controlado de 60 Dias",
                    "60-Day Controlled Technical Pilot",
                    "Pilote Technique Contrôlé de 60 Jours",
                  )}
                </h2>
              </div>
              <Link
                href="/screening"
                className="inline-flex items-center gap-2 rounded-lg bg-[#047857] px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-[#065f46] print:hidden"
              >
                {t3("Experimentar /screening agora", "Try /screening now", "Essayer /screening")}
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-3">
              <div className="rounded-xl border border-emerald-200/80 bg-white p-4">
                <p className="text-xs font-bold text-[#047857]">
                  {t3("Semanas 1–2 · Onboarding & Critérios", "Weeks 1–2 · Onboarding & Criteria", "Semaines 1–2 · Intégration")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "Sessão técnica de 15 minutos, activação de contas da equipa de crédito/análise e parametrização da política de risco (DSCR mínimo, TMA, limites sectoriais).",
                    "15-minute technical walkthrough, credit/appraisal team onboarding, and risk-policy calibration (min DSCR, hurdle rate, sector caps).",
                    "Session technique de 15 minutes, activation des comptes et paramétrage de la politique de risque.",
                  )}
                </p>
              </div>
              <div className="rounded-xl border border-emerald-200/80 bg-white p-4">
                <p className="text-xs font-bold text-[#047857]">
                  {t3("Semanas 3–6 · Avaliação de 5–10 Dossiers", "Weeks 3–6 · 5–10 Dossiers Appraisal", "Semaines 3–6 · Évaluation de 5–10 Dossiers")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "Execução sobre processos reais ou anonimizados com Parecer VDI, 6 testes de stress, Calculation Lineage SHA-256 e Bankability Readiness Score.",
                    "Run on real or anonymized cases with VDI Opinion, 6 stress tests, SHA-256 Calculation Lineage, and Bankability Readiness Score.",
                    "Exécution sur 5 à 10 dossiers réels ou anonymisés avec Avis VDI, 6 tests de stress et Lineage SHA-256.",
                  )}
                </p>
              </div>
              <div className="rounded-xl border border-emerald-200/80 bg-white p-4">
                <p className="text-xs font-bold text-[#047857]">
                  {t3("Semanas 7–8 · Relatório de Impacto", "Weeks 7–8 · Impact Report", "Semaines 7–8 · Rapport d'Impact")}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-600">
                  {t3(
                    "Entrega de relatório comparativo de ganho de tempo, detecção precoce de pressupostos inconsistentes e proposta de licença institucional ou protocolo.",
                    "Delivery of comparative appraisal-speed report, early detection of inconsistent assumptions, and institutional licensing proposal.",
                    "Remise du rapport comparatif de gain de temps et de détection des incohérences avant décision de licence.",
                  )}
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* MINUTA DE CARTA + COMPLIANCE + CONTACTOS */}
        <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <FileCheck2 className="h-4 w-4 text-[#047857]" />
                  <h2 className="text-base font-bold text-zinc-900">
                    {t3(
                      "Minuta-Base de Ofício / E-mail Institucional",
                      "Institutional Outreach Letter Template",
                      "Modèle de Courrier Institutionnel",
                    )}
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={() => void handleCopyLetter()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-1.5 text-xs font-semibold text-zinc-700 transition hover:border-emerald-300 hover:bg-emerald-50 hover:text-[#047857] print:hidden"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-[#047857]" /> : <Copy className="h-3.5 w-3.5" />}
                  {copied
                    ? t3("Copiado!", "Copied!", "Copié !")
                    : t3("Copiar Minuta", "Copy Template", "Copier le modèle")}
                </button>
              </div>
              <pre className="mt-4 whitespace-pre-wrap rounded-xl border border-zinc-200 bg-zinc-50 p-4 font-sans text-xs leading-relaxed text-zinc-700">
                {OUTREACH_LETTER_PT}
              </pre>
            </div>

            <div className="flex flex-col justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#047857]">
                  {t3("Contacto Institucional Directo", "Direct Institutional Contact", "Contact Institutionnel Direct")}
                </p>
                <h3 className="mt-2 text-lg font-bold text-zinc-900">Luís José João Batalha</h3>
                <p className="mt-0.5 text-xs font-medium text-zinc-500">
                  {t3(
                    "Economista (OEA) · Contabilista Certificado · Fundador",
                    "Economist (OEA) · Certified Accountant · Founder",
                    "Économiste (OEA) · Comptable Certifié · Fondateur",
                  )}
                </p>

                <div className="mt-5 space-y-2.5 text-xs text-zinc-700">
                  <p>
                    <strong>Website:</strong> www.viabiliza-africa.com
                  </p>
                  <p>
                    <strong>E-mail:</strong>{" "}
                    <a href="mailto:comercial@viabiliza.africa" className="text-[#047857] hover:underline">
                      comercial@viabiliza.africa
                    </a>
                  </p>
                  <p>
                    <strong>WhatsApp / Telefone:</strong>{" "}
                    <a
                      href={WHATSAPP_COMMERCIAL_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[#047857] hover:underline"
                    >
                      {WHATSAPP_COMMERCIAL_PHONE}
                    </a>
                  </p>
                </div>

                <div className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-[11px] leading-relaxed text-emerald-950">
                  <p className="font-bold">
                    {t3(
                      "Carta de Políticas Institucionais (2027–2028)",
                      "Institutional Policy Charter (2027–2028)",
                      "Charte des Politiques Institutionnelles (2027–2028)",
                    )}
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-4">
                    <li>
                      <strong>{t3("POL-01 · Independência VDI:", "POL-01 · VDI Independence:", "POL-01 · Indépendance VDI:")}</strong>{" "}
                      {t3("Não fazemos os números justificar decisões; fazemos as evidências orientar decisões.", "Evidence drives decisions — never convenience.", "Les preuves guident les décisions.")}
                    </li>
                    <li>
                      <strong>{t3("POL-02 · Viabiliza+ Investor & InvestControl 360:", "POL-02 · Viabiliza+ Investor & InvestControl 360:", "POL-02 · Viabiliza+ Investor & InvestControl 360:")}</strong>{" "}
                      {t3("Investidores institucionais e individuais (nacionais/internacionais) recebem acesso automático ao InvestControl 360 após financiamento.", "Institutional and individual investors get automatic InvestControl 360 access upon funding.", "Accès automatique à InvestControl 360 dès le financement.")}
                    </li>
                    <li>
                      <strong>{t3("POL-03 · Pacto Talento Nacional (80%–95%) & Ponte Prática:", "POL-03 · National Talent Pact (80%–95%):", "POL-03 · Pacte Talent National (80%–95%):")}</strong>{" "}
                      {t3("Projectos financiados dotados com 80%–95% de engenheiros e quadros nacionais com prática prévia via Ordens (OEAng, OEA, OCPCA), Universidades e Centros Técnicos sob consentimento Opt-In (Lei 22/11 e 30 países).", "Funded projects staffed 80%–95% with qualified national engineers/managers via Professional Orders & Universities under strict Opt-In DPA compliance.", "80%–95% de talents nationaux qualifiés via Ordres Professionnels et Universités (Opt-In).")}
                    </li>
                    <li>
                      <strong>{t3("POL-04 · Ponte Industrial & Leasing Tripartido (China → Angola/SADC):", "POL-04 · Industrial Bridge & Tripartite Leasing:", "POL-04 · Pont Industriel & Leasing Tripartite:")}</strong>{" "}
                      {t3("Equipamentos OEM verificados (SGS/BV, kit peças 24 meses) para os 4 sectores produtivos, com cálculo aduaneiro VCI, formação local e Leasing Tripartido com bancos/DFIs.", "Verified OEM machinery (SGS/BV, 24-month spare parts) for all 4 productive sectors with VCI customs modeling and Tripartite Bank/DFI Leasing.", "Équipements OEM vérifiés (SGS/BV) avec calcul douanier VCI et Leasing Tripartite.")}
                    </li>
                  </ul>
                  <div className="mt-3 print:hidden">
                    <Link
                      href="/investidor"
                      className="inline-flex items-center gap-1.5 font-bold text-emerald-800 underline underline-offset-2 hover:text-emerald-950"
                    >
                      {t3("Aceder ao Banco de Projectos (Viabiliza+ Investor)", "Open Deal Room (Viabiliza+ Investor)", "Ouvrir la Banque de Projets (Viabiliza+ Investor)")}
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </div>

                <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-[11px] leading-relaxed text-amber-950">
                  <p className="font-bold">
                    {t3("Nota de Governança & Compliance", "Governance & Compliance Notice", "Note de Gouvernance & Conformité")}
                  </p>
                  <p className="mt-1">
                    {t3(
                      "O Parecer Independente VDI e o Bankability Readiness Score são instrumentos técnicos de rigor, preparação e auditoria. Não constituem garantia de aprovação bancária nem substituem a decisão soberana do comité de crédito ou classificação vinculativa da autoridade aduaneira.",
                      "The VDI Independent Opinion and Bankability Readiness Score are technical preparation and audit instruments. They do not guarantee bank credit approval nor replace sovereign credit committee or official customs rulings.",
                      "L'Avis VDI et le Bankability Readiness Score sont des outils d'audit et de préparation technique. Ils ne garantissent pas l'approbation bancaire.",
                    )}
                  </p>
                </div>
              </div>

              <div className="flex flex-col gap-2 pt-2 print:hidden">
                <a
                  href={WHATSAPP_COMMERCIAL_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#047857] px-4 py-2.5 text-xs font-bold text-white transition hover:bg-[#065f46]"
                >
                  <MessageCircle className="h-4 w-4" />
                  {t3("Falar no WhatsApp Institucional", "Message on WhatsApp", "Contacter sur WhatsApp")}
                </a>
                <button
                  type="button"
                  onClick={handlePrintPdf}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-zinc-300 bg-white px-4 py-2.5 text-xs font-semibold text-zinc-800 transition hover:bg-zinc-50"
                >
                  <Printer className="h-4 w-4" />
                  {t3("Guardar Dossier em PDF", "Save Dossier as PDF", "Enregistrer Dossier en PDF")}
                </button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </MarketingShell>
  );
}
