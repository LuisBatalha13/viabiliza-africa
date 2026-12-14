export interface ChapterOutlineItem {
  number: string;
  title: string;
  focus: string;
}

export interface ReportChapterOutline {
  reportType: string;
  deliverableFormat: string;
  estimatedPages: string;
  complianceTag: string;
  chapters: ChapterOutlineItem[];
}

function tr(locale: string, pt: string, en: string, fr: string): string {
  const norm = (locale || "pt").toLowerCase();
  if (norm.startsWith("en")) return en;
  if (norm.startsWith("fr")) return fr;
  return pt;
}

function trArr<T>(locale: string, pt: T[], en: T[], fr: T[]): T[] {
  const norm = (locale || "pt").toLowerCase();
  if (norm.startsWith("en")) return en;
  if (norm.startsWith("fr")) return fr;
  return pt;
}

export function getReportChapterOutline(
  reportType: string,
  deliverableFormat: string = "feasibility_study",
  locale: string = "pt",
  sector?: string | null,
): ReportChapterOutline {
  const rt = (reportType || "international").toLowerCase();
  const fmt = (deliverableFormat || "feasibility_study").toLowerCase();
  const isFintech = (sector || "").toLowerCase() === "fintech";

  if (fmt === "executive_summary_2p") {
    return {
      reportType: rt,
      deliverableFormat: fmt,
      estimatedPages: "2",
      complianceTag: tr(
        locale,
        "Teaser Executivo (2 Págs.) · SSoT + QR",
        "2-Page Bank/Investor Teaser · SSoT + QR",
        "Teaser Exécutif (2 Pages) · SSoT + QR",
      ),
      chapters: trArr(
        locale,
        [
          { number: "01", title: "Promotor, Tese Estratégica & Investimento (I₀)", focus: "Perfil do promotor, CAPEX + NFM₀, estrutura de financiamento" },
          { number: "02", title: "Scorecard de Viabilidade & Conformidade QR", focus: "VPL, TIR, Payback, DSCR Mínimo, Score VUIFF & Selo SHA-256" },
        ],
        [
          { number: "01", title: "Sponsor, Thesis & Investment Envelope (I₀)", focus: "Promoter profile, CAPEX + Initial NWC, capital structure" },
          { number: "02", title: "Financial Decision Scorecard & Bankability", focus: "NPV, IRR, Payback, Min DSCR, VUIFF Score & QR seal" },
        ],
        [
          { number: "01", title: "Promoteur, Thèse Stratégique & Investissement (I₀)", focus: "Profil du promoteur, CAPEX + BFR initial, structure financière" },
          { number: "02", title: "Scorecard de Décision & Bancabilité QR", focus: "VAN, TRI, Payback, DSCR minimum, Score VUIFF & Sceau SHA-256" },
        ],
      ),
    };
  }

  if (rt === "bfa") {
    return {
      reportType: rt,
      deliverableFormat: fmt,
      estimatedPages: "8–9",
      complianceTag: isFintech
        ? "BFA · BNA 10/2020 & Aviso 4/25"
        : tr(
            locale,
            "Anexo Oficial BFA · Aviso BNA 10/2020",
            "BFA Official Annex · BNA Notice 10/2020",
            "Annexe Officielle BFA · Avis BNA 10/2020",
          ),
      chapters: trArr(
        locale,
        [
          { number: "Form.", title: "Formulário Oficial BFA & Checklist 40 Itens", focus: "Conformidade Aviso BNA 10/2020, NIF, BI & valores em AOA" },
          { number: "I", title: "Enquadramento do Promotor & Matriz SWOT", focus: "Equipa de gestão, localização & justificação sectorial" },
          { number: "II", title: "Plano de Investimento (CAPEX) & Garantias", focus: "Mapa I₀ SSoT, capitais próprios vs BFA & cobertura de garantias" },
          { number: "III", title: "Modelo Operacional (3.1.B) & DRE Previsional", focus: "Fontes de receita, OPEX funcional em 2 níveis & DRE" },
          { number: "IV–VI", title: "CFADS, Serviço Dívida (DSCR), Sensibilidade & Parecer", focus: "Cobertura bancária, cenários de stress & selo QR SHA-256" },
        ],
        [
          { number: "Form", title: "Official BFA Application & 40-Item Checklist", focus: "BNA Notice 10/2020 compliance, NIF, Legal Rep ID & AOA figures" },
          { number: "I", title: "Promoter Profile, Sector Fit & SWOT", focus: "Dynamic management team, location & sector rationale" },
          { number: "II", title: "CAPEX Investment Plan & Financing Collateral", focus: "SSoT I₀ breakdown, equity vs debt & guarantee coverage" },
          { number: "III", title: "Operational Financial Model & 5-Year Income Statement", focus: "Revenue streams, 2-level functional OPEX & regulatory rules" },
          { number: "IV–VI", title: "CFADS Cash Flows, DSCR, Sensitivity & Credit Opinion", focus: "Debt service coverage, scenario stress & QR verification" },
        ],
        [
          { number: "Form.", title: "Formulaire Officiel BFA & Checklist 40 Points", focus: "Conformité Avis BNA 10/2020, NIF, PI & montants en AOA" },
          { number: "I", title: "Profil du Promoteur, Secteur & Matrice SWOT", focus: "Équipe dirigeante, implantation & justification sectorielle" },
          { number: "II", title: "Plan d'Investissement (CAPEX) & Sûretés", focus: "Détail I₀ SSoT, fonds propres vs dette BFA & couverture des garanties" },
          { number: "III", title: "Modèle Opérationnel (3.1.B) & Compte de Résultat", focus: "Revenus, OPEX fonctionnel à 2 niveaux & règles prudentielles" },
          { number: "IV–VI", title: "Flux CFADS, DSCR, Sensibilité & Avis de Crédit", focus: "Couverture du service de la dette, stress tests & sceau QR SHA-256" },
        ],
      ),
    };
  }

  if (rt === "bda") {
    return {
      reportType: rt,
      deliverableFormat: fmt,
      estimatedPages: "14–18",
      complianceTag: tr(
        locale,
        "EVTEF Oficial BDA · FSC + Modelo 501",
        "BDA EVTEF · FSC + Model 501",
        "EVTEF Officiel BDA · FSC + Modèle 501",
      ),
      chapters: trArr(
        locale,
        [
          { number: "FSC", title: "Formulário de Solicitação de Crédito & Conformidade", focus: "Capital próprio >= 10%, cumprimento serviço dívida & garantias" },
          { number: "01–04", title: "Promotor, Engenharia Técnica, Mercado & SADC", focus: "Drivers sectoriais, capacidade instalada & posicionamento" },
          { number: "05", title: "Matriz Estratégica SWOT", focus: "Forças, fraquezas, oportunidades & mitigação de riscos" },
          { number: "06", title: "Modelo Operacional (6.1.B/C), Mapas EP, CF & BP", focus: "Receitas, OPEX em 2 níveis, Balanço PGC & Net Debt/EBITDA" },
          { number: "07–08", title: "ESG, Impacto Socioeconómico & Checklist Modelo 501", focus: "Documentos de candidatura/pré-desembolso & selo QR SHA-256" },
        ],
        [
          { number: "FSC", title: "Credit Application & Prudential Gates", focus: "Equity >= 10%, DSCR compliance & bankable checklist" },
          { number: "01–04", title: "Promoter, Technical Engineering & Market", focus: "Sector drivers, capacity utilization & SADC demand" },
          { number: "05", title: "SWOT Strategic Matrix", focus: "Strengths, weaknesses, opportunities & mitigation matrix" },
          { number: "06", title: "6.1.B–C Operational Model, Mapas EP, CF & BP", focus: "Revenue streams, 2-level OPEX, PGC Balance Sheet & Net Debt/EBITDA" },
          { number: "07–08", title: "ESG Compliance & Model 501 Checklist", focus: "Environmental safeguards, pre-disbursement documents & QR" },
        ],
        [
          { number: "FSC", title: "Formulaire de Demande de Crédit & Règles Prudentielles", focus: "Fonds propres >= 10 %, couverture DSCR & garanties" },
          { number: "01–04", title: "Promoteur, Ingénierie Technique, Marché & SADC", focus: "Moteurs sectoriels, capacité installée & demande SADC" },
          { number: "05", title: "Matrice Stratégique SWOT", focus: "Forces, faiblesses, opportunités & plan d'atténuation" },
          { number: "06", title: "Modèle Opérationnel (6.1.B/C), États EP, Flux & Bilan", focus: "Revenus, OPEX à 2 niveaux, Bilan PGC & Dette Nette/EBITDA" },
          { number: "07–08", title: "Conformité ESG, Impact & Checklist Modèle 501", focus: "Sauvegardes E&S, pièces de décaissement & sceau QR SHA-256" },
        ],
      ),
    };
  }

  if (rt === "fada") {
    return {
      reportType: rt,
      deliverableFormat: fmt,
      estimatedPages: "11",
      complianceTag: tr(
        locale,
        "Modelo Oficial FADA · 11 Páginas (AOA)",
        "FADA Official 11-Page Form (AOA)",
        "Formulaire Officiel FADA · 11 Pages (AOA)",
      ),
      chapters: trArr(
        locale,
        [
          { number: "1–2", title: "Identificação do Promotor & Estratégia Comercial", focus: "Corpos sociais, NIF/BI & escoamento no mercado" },
          { number: "3.1–3.3", title: "Mapa de Investimento, Origem dos Fundos & Pessoal", focus: "CAPEX I₀ SSoT, recursos próprios vs FADA & quadro técnico" },
          { number: "3.4–3.5", title: "Custos/Proveitos Reais (OPEX/Receitas) & DR Previsional", focus: "Blocos funcionais de OPEX, fontes de receita & EBITDA" },
          { number: "3.6–4", title: "Cronograma 12 Meses, Declaração de Honra & QR", focus: "Fases físicas/financeiras, TIR/Payback & selo SHA-256" },
        ],
        [
          { number: "1–2", title: "Promoter Identification & Commercial Strategy", focus: "Shareholding, legal ID & market offtake plan" },
          { number: "3.1–3.3", title: "CAPEX Investment, Funding Mix & Staffing", focus: "SSoT I₀, Own Funds vs FADA & personnel structure" },
          { number: "3.4–3.5", title: "Structured Costs/Revenues & 3-Year Income Statement", focus: "Functional OPEX groups, enabled revenue streams & EBITDA" },
          { number: "3.6–4", title: "12-Month Execution Schedule & Sworn Declaration", focus: "Physical/financial milestones, payback/IRR & QR seal" },
        ],
        [
          { number: "1–2", title: "Identification du Promoteur & Stratégie Commerciale", focus: "Actionnariat, pièces légales & débouchés commerciaux" },
          { number: "3.1–3.3", title: "Plan CAPEX, Origine des Fonds & Effectifs", focus: "I₀ SSoT, fonds propres vs FADA & structure du personnel" },
          { number: "3.4–3.5", title: "Charges/Produits Structurés & Compte de Résultat 3 Ans", focus: "Blocs fonctionnels d'OPEX, sources de revenus & EBITDA" },
          { number: "3.6–4", title: "Calendrier 12 Mois, Déclaration sur l'Honneur & QR", focus: "Jalons physiques/financiers, TRI/Payback & sceau SHA-256" },
        ],
      ),
    };
  }

  if (rt === "academic") {
    return {
      reportType: rt,
      deliverableFormat: fmt,
      estimatedPages: "14–18",
      complianceTag: tr(
        locale,
        "Modelo Académico · 10 Capítulos + Memória de Cálculo",
        "Academic Lab · 10 Chapters + Audit Workbook",
        "Modèle Académique · 10 Chapitres + Note de Calcul",
      ),
      chapters: trArr(
        locale,
        [
          { number: "01–03", title: "Enquadramento Pedagógico, Tese & Plano CAPEX", focus: "Metodologia, I₀ SSoT & dedução explícita de WACC/CAPM" },
          { number: "04–06", title: "Fluxos de Caixa, VPL/TIR & Depreciações Fiscais", focus: "Memória de cálculo, reporte de prejuízos & sensibilidade" },
          { number: "07–08", title: "Simulação Monte Carlo & Cenários de Stress", focus: "Estatísticas P5–P95, VaR/CVaR & intervalos de confiança" },
          { number: "09–10", title: "Score VUIFF, Ética/ESG & Guia Docente", focus: "Critérios de avaliação académica, questões & selo QR" },
        ],
        [
          { number: "01–03", title: "Executive Framing, Economic Rationale & CAPEX", focus: "Methodology, I₀ breakdown & WACC/CAPM formulation" },
          { number: "04–06", title: "Cash Flow Derivation, NPV/IRR & Tax Depreciation", focus: "Step-by-step equations, NOL carryforward & sensitivity" },
          { number: "07–08", title: "Monte Carlo Simulation & Stress Scenarios", focus: "Distributions, VaR/CVaR & conservative/optimistic runs" },
          { number: "09–10", title: "VUIFF Assessment, Ethics & Teaching Guide", focus: "Rubrics, seminar discussion prompts & QR traceability" },
        ],
        [
          { number: "01–03", title: "Cadrage Pédagogique, Thèse & Plan CAPEX", focus: "Méthodologie, décomposition I₀ & formulation WACC/MEDAF" },
          { number: "04–06", title: "Flux de Trésorerie, VAN/TRI & Amortissements Fiscaux", focus: "Détail des équations, report déficitaire & sensibilité" },
          { number: "07–08", title: "Simulation Monte Carlo & Scénarios de Stress", focus: "Distributions P5–P95, VaR/CVaR & intervalles de confiance" },
          { number: "09–10", title: "Score VUIFF, Éthique/ESG & Guide Pédagogique", focus: "Grilles d'évaluation, questions de séminaire & traçabilité QR" },
        ],
      ),
    };
  }

  return {
    reportType: rt,
    deliverableFormat: fmt,
    estimatedPages: "26–38",
    complianceTag: isFintech
      ? "VUIFF v1.0 · 22 Caps · FinTech & BNA 4/25"
      : tr(
          locale,
          "VUIFF v1.0 · 22 Capítulos · Norma IFC/AfDB/UNIDO",
          "VUIFF v1.0 · 22 Chapters · IFC/AfDB/UNIDO Compliant",
          "VUIFF v1.0 · 22 Chapitres · Conforme IFC/BAD/ONUDI",
        ),
    chapters: trArr(
      locale,
      [
        { number: "01–04", title: "Sumário Executivo, Promotor, Inteligência SADC & Engenharia", focus: "Tese de investimento, drivers sectoriais & substituição importações" },
        { number: "05–08", title: "Modelo Operacional (5.0), DRE, Cash Flow, M1–M12 & Balanço PGC", focus: "Fontes de receita, OPEX em 2 níveis, VPL Accionista (Ke) & 24 controlos" },
        { number: "09–13", title: "Amortizações Fiscais, Centros de Custo, Valuation & Bancabilidade", focus: "Tabela SADC/AO, DCF/Opções Reais, MIRR, DSCR & LLCR" },
        { number: "14–18", title: "Monte Carlo, Tornado, Cenários & Salvaguardas ESG/IFC", focus: "Distribuições P5–P95, VaR/CVaR & conformidade ambiental/social" },
        { number: "19–22", title: "Cronograma WBS, Scorecard VUIFF (8 Pilares) & Selo Criptográfico", focus: "Plano de execução, nota VUIFF 0–100 & validação QR SHA-256" },
      ],
      [
        { number: "01–04", title: "Executive Synthesis, Sponsor, SADC Market & Engineering", focus: "Investment thesis, sector blueprint & import substitution" },
        { number: "05–08", title: "Operational Model (Revenue & 2-Level OPEX), P&L, CF & Balance Sheet", focus: "Year-1 M1–M12 trough, Ke/Equity NPV, 24 reconciliation checks" },
        { number: "09–13", title: "Tax Schedule, Cost Centers, Valuation & Bankability", focus: "Country accelerated depreciation, DCF/Real Options & DSCR/LLCR" },
        { number: "14–18", title: "Monte Carlo Risk, Sensitivity, Scenarios & ESG/IFC", focus: "Cholesky stochastic percentiles, tornado & E&S action plan" },
        { number: "19–22", title: "Implementation Roadmap, VUIFF 8 Pillars & Integrity Annex", focus: "WBS/CPM schedule, VUIFF 0–100 verdict & QR SHA-256" },
      ],
      [
        { number: "01–04", title: "Synthèse Exécutive, Promoteur, Marché SADC & Ingénierie", focus: "Thèse d'investissement, moteurs sectoriels & substitution aux importations" },
        { number: "05–08", title: "Modèle Opérationnel (5.0), Résultat, Flux, M1–M12 & Bilan", focus: "Point bas M1–M12, VAN Actionnaire (Ke) & 24 contrôles de cohérence" },
        { number: "09–13", title: "Amortissements Fiscaux, Centres de Coûts, Valorisation & Bancabilité", focus: "Amortissement accéléré, DCF/Options Réelles, TRIM, DSCR & LLCR" },
        { number: "14–18", title: "Risque Monte Carlo, Tornado, Scénarios & Sauvegardes ESG/IFC", focus: "Percentiles stochastiques de Cholesky & plan d'action E&S" },
        { number: "19–22", title: "Feuille de Route WBS, Scorecard VUIFF (8 Piliers) & Annexe Intégrité", focus: "Calendrier WBS/CPM, verdict VUIFF 0–100 & sceau QR SHA-256" },
      ],
    ),
  };
}
