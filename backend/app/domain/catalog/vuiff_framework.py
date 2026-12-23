"""Motor unificado do Viabiliza+ Africa Universal Investment Feasibility Framework (VUIFF v1.0)."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.economic_context import (
    compute_economic_impact_metrics,
    compute_equity_valuation_metrics,
)
from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue
from app.infrastructure.financial import financial_math as fm

VUIFF_VERSION = "1.0"
VUIFF_NAME = "Viabiliza+ Africa Universal Investment Feasibility Framework (VUIFF)"
VUIFF_MOTTO = (
    "Um único modelo para decidir investimentos públicos, privados, PPPs, "
    "startups, infraestruturas, fundos de investimento e projetos de desenvolvimento."
)
VUIFF_MOTTO_EN = (
    "One unified framework to evaluate public, private, PPP, startup, "
    "infrastructure, investment fund and development projects across Africa."
)
VUIFF_MOTTO_FR = (
    "Un modèle unique pour évaluer les investissements publics, privés, PPP, "
    "startups, infrastructures, fonds d'investissement et projets de développement en Afrique."
)

# 8 Pilares exactos do Índice Universal de Viabilidade (soma = 100%)
VUIFF_PILLARS_WEIGHTS: tuple[tuple[str, str, float], ...] = (
    ("market", "Mercado & Procura", 0.10),
    ("technical", "Técnico & Operacional", 0.15),
    ("financial", "Financeiro & Bancabilidade", 0.20),
    ("economic", "Económico & Macro", 0.10),
    ("social", "Impacto Social & Inclusão", 0.10),
    ("esg", "Ambiental & ESG (IFC)", 0.10),
    ("risk", "Gestão de Risco & Resiliência", 0.15),
    ("implementation", "Implementação & Governança", 0.10),
)

PILLAR_LABELS_EN: dict[str, str] = {
    "market": "Market & Demand",
    "technical": "Technical & Operational",
    "financial": "Financial & Bankability",
    "economic": "Economic & Macro Impact",
    "social": "Social Impact & Inclusion",
    "esg": "Environmental & ESG (IFC)",
    "risk": "Risk & Resilience",
    "implementation": "Implementation & Governance",
}

PILLAR_LABELS_FR: dict[str, str] = {
    "market": "Marché & Demande",
    "technical": "Technique & Opérationnel",
    "financial": "Financier & Bancabilité",
    "economic": "Impact Économique & Macro",
    "social": "Impact Social & Inclusion",
    "esg": "Environnement & ESG (SFI)",
    "risk": "Gestion des Risques & Résilience",
    "implementation": "Mise en Œuvre & Gouvernance",
}

VUIFF_22_CHAPTERS: tuple[tuple[str, str, str], ...] = (
    ("1", "1. Resumo Executivo", "Visão Geral, Indicadores Principais & Recomendação Final"),
    ("2", "2. Enquadramento Estratégico", "Contexto Económico, SDGs / Agenda 2063 / SADC & Justificação"),
    ("3", "3. Análise de Mercado", "Definição, Procura, Oferta, Análise SWOT & Análise PESTEL"),
    ("4", "4. Análise Técnica", "Alternativas Tecnológicas, Processo, Layout, Recursos & Cronograma"),
    ("5", "5. Estudo Institucional e Governança", "Estrutura, Governance, Compliance, Auditoria, Controlo Interno & Anti-Corrupção"),
    ("6", "6. Estudo Legal e Regulatório", "Licenças, Autorizações, Reguladores, Contratos, PPPs & Fiscalidade"),
    ("7", "7. Plano de Implementação", "WBS, Gantt, Marcos, Responsáveis & Orçamento de Implantação"),
    ("8", "8. Análise Financeira", "CAPEX/Giro, Financiamento (Equity/Dívida/Blended/Green), DRE, Balanço & Fluxo de Caixa"),
    ("9", "9. Análise de Investimento", "NPV, IRR, MIRR, Profitability Index, Payback Simples/Descontado, EVA & FCF"),
    ("10", "10. Análise Económica", "Economic NPV, Economic IRR, Shadow Pricing, Externalidades, Emprego & Cadeia de Valor"),
    ("11", "11. Análise Social", "Beneficiários, Inclusão, Género, Juventude, Comunidades & Desenvolvimento Humano"),
    ("12", "12. Análise Ambiental e ESG", "IFC PS1–PS8, Pegada Carbónica, Água, Biodiversidade, Resíduos & Ética"),
    ("13", "13. Análise de Risco", "9 Riscos: Técnico, Financeiro, Operacional, Jurídico, Ambiental, Político, Cambial, Crédito & Mercado"),
    ("14", "14. Análise de Sensibilidade", "Choques em Receita ±10%/±20%, Custos ±10%/±20%, Desconto, Inflação & Câmbio"),
    ("15", "15. Cenários (IFC)", "Cenário Base, Optimista, Conservador & Stress"),
    ("16", "16. Análise Monte Carlo", "Probabilidade de NPV > 0, NPV < 0 & Distribuição de IRR"),
    ("17", "17. Avaliação para Fundos de Investimento", "Investment Readiness Score, Exit Strategy, Valuation, Fundability & Multiplicadores"),
    ("18", "18. Avaliação para Bancos", "DSCR, LLCR, ICR, Debt Capacity & Collateral Coverage"),
    ("19", "19. Avaliação para Doadores e Cooperação", "Impacto, Sustentabilidade, Escalabilidade, Replicabilidade & Transformação Social"),
    ("20", "20. Índice Universal de Viabilidade VUIFF (0–100)", "Ponderação dos 8 Pilares & Classificação Institucional"),
    ("21", "21. Recomendação Final", "Decisão de Investimento, Condições Precedentes & Próximos Passos"),
    ("22", "22. Anexos & Certificação", "Cronograma Dívida, Riscos IFC, Bivariada, CAPEX, Orçamentos, SHA-256 & Referências"),
)

VUIFF_22_CHAPTERS_EN: tuple[tuple[str, str, str], ...] = (
    ("1", "1. Executive Summary", "Project Overview, Core KPIs & Investment Recommendation"),
    ("2", "2. Strategic Alignment", "Macroeconomic Context, SDGs / Agenda 2063 / SADC & Rationale"),
    ("3", "3. Market Analysis", "Market Definition, Demand, Supply, SWOT & PESTEL Analysis"),
    ("4", "4. Technical Appraisal", "Technology Alternatives, Process Flow, Layout, Resources & Schedule"),
    ("5", "5. Institutional & Governance Study", "Org Structure, Governance, Compliance, Audit, Controls & Anti-Corruption"),
    ("6", "6. Legal & Regulatory Study", "Licenses, Permits, Regulators, Contracts, PPPs & Tax Regime"),
    ("7", "7. Implementation Plan", "WBS, Gantt, CPM Critical Path, Responsibilities & Capex Schedule"),
    ("8", "8. Financial Analysis", "CAPEX/WC, Financing (Equity/Debt/Blended/Green), P/L, Balance Sheet & Cash Flow"),
    ("9", "9. Investment Appraisal", "NPV, IRR, MIRR, Profitability Index, Simple/Discounted Payback, EVA & FCF"),
    ("10", "10. Economic Analysis", "Economic NPV, Economic IRR, Shadow Pricing, Externalities, Jobs & Value Chain"),
    ("11", "11. Social Analysis", "Beneficiaries, Inclusion, Gender, Youth, Communities & Human Development"),
    ("12", "12. Environmental & ESG Appraisal", "IFC PS1–PS8, Carbon Footprint, Water, Biodiversity, Waste & Ethics"),
    ("13", "13. Risk Analysis", "9 Risk Dimensions: Technical, Financial, Operational, Legal, ESG, Political, FX, Credit & Market"),
    ("14", "14. Sensitivity Analysis", "Revenue ±10%/±20%, Costs ±10%/±20%, Discount Rate, Inflation & FX Shocks"),
    ("15", "15. Scenario Analysis (IFC)", "Base, Optimistic, Conservative & Severe Stress Scenarios"),
    ("16", "16. Monte Carlo Simulation", "Probability of NPV > 0, NPV < 0 & IRR Tail Distribution"),
    ("17", "17. Investment Fund Appraisal", "Investment Readiness Score, Exit Strategy, DCF/EV Valuation & MOIC"),
    ("18", "18. Banking & Debt Appraisal", "DSCR, LLCR, ICR, Debt Capacity & Collateral Coverage"),
    ("19", "19. Donor & Cooperation Appraisal", "Development Impact, Sustainability, Scalability, Replicability & Social Transformation"),
    ("20", "20. Universal VUIFF Index (0–100)", "Weighted 8-Pillar Scoring & Institutional Rating"),
    ("21", "21. Final Recommendation", "Go/No-Go Decision, Conditions Precedent & Execution Next Steps"),
    ("22", "22. Annexes & Certification", "Debt Schedule, IFC PS1–PS8, Bivariate Stress, Cost Inventory, Audits, SHA-256 & Sources"),
)

VUIFF_22_CHAPTERS_FR: tuple[tuple[str, str, str], ...] = (
    ("1", "1. Résumé Exécutif", "Vue d'Ensemble, Indicateurs Clés & Recommandation Finale"),
    ("2", "2. Alignement Stratégique", "Contexte Macroéconomique, ODD / Agenda 2063 / SADC & Justification"),
    ("3", "3. Analyse de Marché", "Définition du Marché, Demande, Offre, Analyse SWOT & PESTEL"),
    ("4", "4. Analyse Technique", "Choix Technologiques, Processus, Implantation, Ressources & Calendrier"),
    ("5", "5. Étude Institutionnelle & Gouvernance", "Organisation, Gouvernance, Conformité, Audit, Contrôle Interne & Anti-Corruption"),
    ("6", "6. Étude Juridique & Réglementaire", "Licences, Autorisations, Régulateurs, Contrats, PPP & Fiscalité"),
    ("7", "7. Plan de Mise en Œuvre", "WBS, Gantt, Chemin Critique CPM, Responsabilités & Budget d'Exécution"),
    ("8", "8. Analyse Financière", "CAPEX/BFR, Financement (Fonds Propres/Dette/Blended/Vert), Compte de Résultat, Bilan & Flux"),
    ("9", "9. Évaluation de l'Investissement", "VAN, TRI, TRIM, Indice de Profitabilité, Payback Simple/Actualisé, EVA & FCF"),
    ("10", "10. Analyse Économique", "VAN Économique, TRI Économique, Prix Fictifs, Externalités, Emploi & Chaîne de Valeur"),
    ("11", "11. Analyse Sociale", "Bénéficiaires, Inclusion, Genre, Jeunesse, Communautés & Développement Humain"),
    ("12", "12. Analyse Environnementale & ESG", "SFI PS1–PS8, Empreinte Carbone, Eau, Biodiversité, Déchets & Éthique"),
    ("13", "13. Analyse des Risques", "9 Dimensions : Technique, Financier, Opérationnel, Juridique, ESG, Politique, Change, Crédit & Marché"),
    ("14", "14. Analyse de Sensibilité", "Chocs Chiffre d'Affaires ±10%/±20%, Coûts ±10%/±20%, Taux d'Actualisation, Inflation & Change"),
    ("15", "15. Analyse de Scénarios (SFI)", "Scénarios de Base, Optimiste, Conservateur & Stress Sévère"),
    ("16", "16. Simulation Monte-Carlo", "Probabilité de VAN > 0, VAN < 0 & Distribution Extrême du TRI"),
    ("17", "17. Évaluation pour Fonds d'Investissement", "Score de Maturité d'Investissement, Stratégie de Sortie, Valorisation DCF/EV & MOIC"),
    ("18", "18. Évaluation Bancaire & Dette", "DSCR, LLCR, ICR, Capacité d'Endettement & Couverture des Garanties"),
    ("19", "19. Évaluation Bailleurs & Coopération", "Impact de Développement, Durabilité, Évolutivité, Réplicabilité & Transformation Sociale"),
    ("20", "20. Indice Universel VUIFF (0–100)", "Notation Pondérée sur 8 Piliers & Classification Institutionnelle"),
    ("21", "21. Recommandation Finale", "Décision Go/No-Go, Conditions Préalables & Prochaines Étapes"),
    ("22", "22. Annexes & Certification", "Échéancier Dette, SFI PS1–PS8, Stress Bivarié, Inventaire Coûts, Audits, SHA-256 & Sources"),
)

_COUNTRY_PROFILES: dict[str, dict[str, str]] = {
    "AO": {
        "name": "Angola",
        "name_en": "Angola",
        "name_fr": "Angola",
        "strategy": "PDN 2023–2027 · PRODESI · Plano de Desenvolvimento Económico",
        "strategy_en": "NDP 2023–2027 · PRODESI · Economic Diversification Plan",
        "strategy_fr": "PND 2023–2027 · PRODESI · Plan de Diversification Économique",
        "regulator": "AIPEX, AGT, BNA, INACOM/ANE/MINAGRIF/MIREMPET",
        "central_bank": "Banco Nacional de Angola (BNA — Aviso N.º 10/2020)",
        "accounting_pt": "PGC Angolano (Decreto N.º 82/01) & Código Imposto Industrial",
        "accounting_en": "Angolan PGC (Decree 82/01) & Corporate Income Tax Code",
        "accounting_fr": "PGC Angolais (Décret 82/01) & Code de l'Impôt Industriel",
        "labor_pt": "INSS & Lei Geral do Trabalho (Lei N.º 12/23 · 8% + 3%)",
        "labor_en": "INSS Social Security & General Labor Law (8% + 3%)",
        "labor_fr": "Sécurité Sociale INSS & Loi Générale du Travail (8% + 3%)",
        "investment_agency": "AIPEX & PRODESI (Lei N.º 10/18)",
        "stats_agency": "INE Angola",
        "ppp_law": "Lei das Parcerias Público-Privadas (Lei n.º 11/19) & Lei da Contratação Pública (Lei n.º 41/20)",
        "ppp_law_en": "Public-Private Partnership Law (Law 11/19) & Public Procurement Law (Law 41/20)",
        "ppp_law_fr": "Loi sur les PPP (Loi 11/19) & Loi sur les Marchés Publics (Loi 41/20)",
        "gdp": "2.6%–3.5% (non-oil growth > 4.2%)",
        "inflation": "~18%–24% (gradual disinflation)",
        "fx_env": "AOA / BNA Interbank FX Market & PRODESI Regimes",
    },
    "MZ": {
        "name": "Moçambique",
        "name_en": "Mozambique",
        "name_fr": "Mozambique",
        "strategy": "ENDE 2025–2044 · Programa Quinquenal do Governo · Corredores SADC",
        "strategy_en": "ENDE 2025–2044 · Five-Year Government Plan · SADC Corridors",
        "strategy_fr": "ENDE 2025–2044 · Plan Quinquennal · Corridors SADC",
        "regulator": "APIEX, Autoridade Tributária (AT), Banco de Moçambique, MITADER",
        "central_bank": "Banco de Moçambique (BM)",
        "accounting_pt": "PGC-NIRF Moçambique (Decreto N.º 70/2009) & Código IRPC",
        "accounting_en": "PGC-NIRF Mozambique (IFRS-aligned) & Corporate Tax Code (IRPC)",
        "accounting_fr": "PGC-NIRF Mozambique (aligné IFRS) & Code IRPC",
        "labor_pt": "INSS Moçambique & Lei do Trabalho (Lei N.º 13/2023 · 4% + 3%)",
        "labor_en": "INSS Mozambique & Labor Law (Law 13/2023)",
        "labor_fr": "INSS Mozambique & Code du Travail (Loi 13/2023)",
        "investment_agency": "APIEX Moçambique & ZEE Nacala / Beluluane",
        "stats_agency": "INE Moçambique",
        "ppp_law": "Lei n.º 15/2011 (PPPs, Projectos de Grande Dimensão e Concessões Empresariais)",
        "ppp_law_en": "PPP, Mega-Projects & Business Concessions Law (Law 15/2011)",
        "ppp_law_fr": "Loi sur les PPP, Mégaprojets & Concessions (Loi 15/2011)",
        "gdp": "4.5%–5.5% (energy, logistics corridors & agribusiness)",
        "inflation": "~5.0%–7.5% (relative MZN stability)",
        "fx_env": "MZN / Banco de Moçambique & Nacala-Beluluane SEZ",
    },
    "ZA": {
        "name": "África do Sul",
        "name_en": "South Africa",
        "name_fr": "Afrique du Sud",
        "strategy": "NDP Vision 2030 · Operation Vulindlela · Just Energy Transition (JET-IP)",
        "strategy_en": "NDP Vision 2030 · Operation Vulindlela · Just Energy Transition (JET-IP)",
        "strategy_fr": "NDP Vision 2030 · Operation Vulindlela · Transition Énergétique Juste (JET-IP)",
        "regulator": "InvestSA (dtic), SARS, SARB, NERSA / DFFE / CIPC",
        "central_bank": "South African Reserve Bank (SARB)",
        "accounting_pt": "IFRS Pleno (Companies Act 71 of 2008) & Imposto Corporativo SARS",
        "accounting_en": "Full IFRS (Companies Act 71 of 2008) & SARS Corporate Tax",
        "accounting_fr": "IFRS Complets (Companies Act 71/2008) & Impôt des Sociétés SARS",
        "labor_pt": "BCEA / UIF / Skills Levy (SDL) & Conformidade B-BBEE",
        "labor_en": "BCEA / UIF / Skills Development Levy & B-BBEE Compliance",
        "labor_fr": "BCEA / UIF / Taxe de Formation (SDL) & Conformité B-BBEE",
        "investment_agency": "InvestSA (dtic) & Industrial Development Corporation (IDC)",
        "stats_agency": "Stats SA",
        "ppp_law": "Treasury Regulation 16 (PFMA) & Municipal PPP Regulations",
        "ppp_law_en": "Treasury Regulation 16 (PFMA) & Municipal PPP Regulations",
        "ppp_law_fr": "Règlement du Trésor 16 (PFMA) & Réglementation PPP Municipale",
        "gdp": "1.6%–2.4% (logistics, clean energy & GBS recovery)",
        "inflation": "~4.5%–5.5% (SARB target band 3%–6%)",
        "fx_env": "ZAR / Liquid JSE Capital Markets & Green Finance Instruments",
    },
    "NA": {
        "name": "Namíbia",
        "name_en": "Namibia",
        "name_fr": "Namibie",
        "strategy": "Vision 2030 · Harambee Prosperity Plan · Green Hydrogen Strategy",
        "strategy_en": "Vision 2030 · Harambee Prosperity Plan · Green Hydrogen Strategy",
        "strategy_fr": "Vision 2030 · Plan Harambee · Stratégie Hydrogène Vert",
        "regulator": "NIPDB, NamRA, Bank of Namibia (BoN), ECB / MME / MEFT",
        "central_bank": "Bank of Namibia (BoN)",
        "accounting_pt": "IFRS / Namibian GAAP & Regime Fiscal NamRA",
        "accounting_en": "IFRS / Namibian GAAP & NamRA Tax Regime",
        "accounting_fr": "IFRS / Namibian GAAP & Régime Fiscal NamRA",
        "labor_pt": "Namibia Labour Act (2007) & Social Security Commission (SSC)",
        "labor_en": "Namibia Labour Act (2007) & Social Security Commission (SSC)",
        "labor_fr": "Loi du Travail de Namibie (2007) & Commission de Sécurité Sociale (SSC)",
        "investment_agency": "NIPDB (Namibia Investment Promotion and Development Board)",
        "stats_agency": "Namibia Statistics Agency (NSA)",
        "ppp_law": "Public Private Partnership Act No. 4 of 2017",
        "ppp_law_en": "Public Private Partnership Act No. 4 of 2017",
        "ppp_law_fr": "Loi sur les Partenariats Public-Privé n° 4 de 2017",
        "gdp": "3.4%–4.2% (critical minerals, green hydrogen & Walvis Bay)",
        "inflation": "~4.5%–5.5% (CMA 1:1 peg with ZAR)",
        "fx_env": "NAD (Common Monetary Area 1:1 ZAR) & EPZ/SEZ Export Incentives",
    },
    "BW": {
        "name": "Botswana",
        "name_en": "Botswana",
        "name_fr": "Botswana",
        "strategy": "Vision 2036 · National Transformation Strategy · Reset Agenda & BITC/SEZA",
        "strategy_en": "Vision 2036 · National Transformation Strategy · BITC / SEZA Diversification",
        "strategy_fr": "Vision 2036 · Stratégie de Transformation Nationale · Diversification BITC/SEZA",
        "regulator": "BITC, BURS, Bank of Botswana (BoB), NBFIRA / DEA",
        "central_bank": "Bank of Botswana (BoB)",
        "accounting_pt": "IFRS Pleno (Companies Act Cap 42:01) & Regime Fiscal BURS (15% Manufatura)",
        "accounting_en": "Full IFRS (Companies Act Cap 42:01) & BURS Tax Regime (15% Mfg.)",
        "accounting_fr": "IFRS Complets (Companies Act Cap 42:01) & Régime BURS (15% Ind.)",
        "labor_pt": "Botswana Employment Act & Formação Cidadã (Citizen Economic Empowerment)",
        "labor_en": "Botswana Employment Act & Citizen Economic Empowerment Policy",
        "labor_fr": "Loi sur l'Emploi du Botswana & Politique d'Autonomisation Économique",
        "investment_agency": "BITC (Botswana Investment & Trade Centre) & BDC",
        "stats_agency": "Statistics Botswana",
        "ppp_law": "Botswana PPP Policy & Implementation Framework (PPAD)",
        "ppp_law_en": "Botswana PPP Policy & Public Procurement Act",
        "ppp_law_fr": "Politique PPP du Botswana & Loi sur les Marchés Publics",
        "gdp": "3.5%–4.6% (diamond beneficiation, IFSC finance, solar & beef agro-processing)",
        "inflation": "~3.5%–4.8% (Bank of Botswana target band 3%–6%)",
        "fx_env": "BWP (Crawling Peg Basket) & IFSC Botswana Tax Incentives",
    },
    "ZM": {
        "name": "Zâmbia",
        "name_en": "Zambia",
        "name_fr": "Zambie",
        "strategy": "8th National Development Plan (8NDP) · ZDA MFEZ Industrialisation",
        "strategy_en": "8th National Development Plan (8NDP) · ZDA MFEZ Industrialisation",
        "strategy_fr": "8e Plan National de Développement (8NDP) · Industrialisation ZDA MFEZ",
        "regulator": "ZDA, ZRA, Bank of Zambia (BoZ), ZEMA / PACRA / ERB",
        "central_bank": "Bank of Zambia (BoZ)",
        "accounting_pt": "IFRS / IFRS for SMEs (ZiCA) & Código Fiscal ZRA",
        "accounting_en": "IFRS / IFRS for SMEs (ZiCA) & ZRA Corporate Tax Act",
        "accounting_fr": "IFRS / IFRS PME (ZiCA) & Code Fiscal des Sociétés ZRA",
        "labor_pt": "Employment Code Act (2019), NAPSA & NHIMA",
        "labor_en": "Employment Code Act (2019), NAPSA Pension & NHIMA",
        "labor_fr": "Code du Travail (2019), Retraite NAPSA & NHIMA",
        "investment_agency": "ZDA (Zambia Development Agency — MFEZ & Farm Blocks)",
        "stats_agency": "Zambia Statistics Agency (ZamStats)",
        "ppp_law": "Public-Private Partnership Act No. 18 of 2023 (Zambia)",
        "ppp_law_en": "Public-Private Partnership Act No. 18 of 2023 (Zambia)",
        "ppp_law_fr": "Loi sur les Partenariats Public-Privé n° 18 de 2023 (Zambie)",
        "gdp": "4.2%–5.4% (copper/cobalt beneficiation, commercial farming & solar)",
        "inflation": "~9.5%–13.0% (BoZ monetary stabilisation & debt restructuring)",
        "fx_env": "ZMW / Lusaka Securities Exchange (LuSE) & SADC-COMESA Trade Corridors",
    },
    "CV": {
        "name": "Cabo Verde",
        "name_en": "Cabo Verde",
        "name_fr": "Cap-Vert",
        "strategy": "PEDS II · Cabo Verde Digital & Economia Azul (Blue Economy Hub)",
        "strategy_en": "PEDS II · Cabo Verde Digital & Blue Economy Strategy",
        "strategy_fr": "PEDS II · Cap-Vert Numérique & Stratégie Économie Bleue",
        "regulator": "AGMVM, Banco de Cabo Verde (BCV), BVC, DNRE",
        "central_bank": "Banco de Cabo Verde (BCV)",
        "accounting_pt": "SNCRF Cabo Verde / IFRS Pleno & Código do IRPC",
        "accounting_en": "SNCRF Cabo Verde / Full IFRS & Corporate Tax Code",
        "accounting_fr": "SNCRF Cap-Vert / IFRS Complets & Code IRPC",
        "labor_pt": "INPS Cabo Verde & Código Laboral Cabo-Verdiano",
        "labor_en": "INPS Cabo Verde & Cabo Verde Labor Code",
        "labor_fr": "INPS Cap-Vert & Code du Travail Cap-Verdien",
        "investment_agency": "Cabo Verde TradeInvest & BVC",
        "stats_agency": "INE Cabo Verde",
        "ppp_law": "Regime Jurídico das Parcerias Público-Privadas (Cabo Verde)",
        "ppp_law_en": "Cabo Verde Public-Private Partnership Legal Framework",
        "ppp_law_fr": "Cadre Juridique des Partenariats Public-Privé (Cap-Vert)",
        "gdp": "4.0%–5.2% (blue economy, renewables & tourism services)",
        "inflation": "~2.0%–3.5% (CVE fixed parity with EUR)",
        "fx_env": "CVE (EUR peg 110.265) & Bolsa de Valores de Cabo Verde (BVC)",
    },
    "MA": {
        "name": "Marrocos",
        "name_en": "Morocco",
        "name_fr": "Maroc",
        "strategy": "Nouveau Modèle de Développement · Plan Maroc Industriel & CFC",
        "strategy_en": "New Development Model · Morocco Industrial & CFC Strategy",
        "strategy_fr": "Nouveau Modèle de Développement · Plan Maroc Industriel & CFC",
        "regulator": "AMMC, Bank Al-Maghrib, Casablanca Stock Exchange (CSE), DGI",
        "central_bank": "Bank Al-Maghrib (BAM)",
        "accounting_pt": "CGNC Marrocos / IFRS & Código Geral dos Impostos (CGI)",
        "accounting_en": "CGNC Morocco / IFRS & General Tax Code",
        "accounting_fr": "CGNC Maroc / IFRS & Code Général des Impôts (CGI)",
        "labor_pt": "CNSS Marrocos & Code du Travail",
        "labor_en": "CNSS Morocco & Moroccan Labor Code",
        "labor_fr": "CNSS Maroc & Code du Travail Marocain",
        "investment_agency": "AMDIE (Invest Morocco) & Casablanca Finance City (CFC)",
        "stats_agency": "Haut-Commissariat au Plan (HCP)",
        "ppp_law": "Loi n° 86-12 relative aux Contrats de Partenariat Public-Privé",
        "ppp_law_en": "Law No. 86-12 on Public-Private Partnerships (Morocco)",
        "ppp_law_fr": "Loi n° 86-12 relative aux Contrats de Partenariat Public-Privé",
        "gdp": "3.4%–4.5% (automotive, phosphates, renewables & CFC finance)",
        "inflation": "~2.2%–3.5% (Bank Al-Maghrib anchor)",
        "fx_env": "MAD / Casablanca Stock Exchange (CSE) & CFC Hub",
    },
    "EG": {
        "name": "Egipto",
        "name_en": "Egypt",
        "name_fr": "Égypte",
        "strategy": "Egypt Vision 2030 · SCZone & EGX Privatisation / IPO Programme",
        "strategy_en": "Egypt Vision 2030 · SCZone & EGX Capital Market Reform",
        "strategy_fr": "Egypt Vision 2030 · SCZone & Programme de Réforme EGX",
        "regulator": "FRA (Financial Regulatory Authority), CBE, EGX, GAFI",
        "central_bank": "Central Bank of Egypt (CBE)",
        "accounting_pt": "Egyptian Accounting Standards (EAS / IFRS) & Lei Fiscal",
        "accounting_en": "Egyptian Accounting Standards (EAS / IFRS) & Tax Law",
        "accounting_fr": "Normes Comptables Égyptiennes (EAS / IFRS) & Loi Fiscale",
        "labor_pt": "Social Insurance & Egyptian Labor Law",
        "labor_en": "Social Insurance & Egyptian Labor Law",
        "labor_fr": "Assurance Sociale & Code du Travail Égyptien",
        "investment_agency": "GAFI (General Authority for Investment & Free Zones)",
        "stats_agency": "CAPMAS Egypt",
        "ppp_law": "PPP Law No. 67 of 2010 (amended Law 153/2021)",
        "ppp_law_en": "PPP Law No. 67 of 2010 (amended Law 153/2021)",
        "ppp_law_fr": "Loi PPP n° 67 de 2010 (amendée Loi 153/2021)",
        "gdp": "3.8%–5.0% (logistics Suez, fintech, energy & industrial)",
        "inflation": "~15.0%–24.0% (CBE inflation targeting transition)",
        "fx_env": "EGP / The Egyptian Exchange (EGX)",
    },
}


_COUNTRY_ALIASES: dict[str, str] = {
    "AO": "AO",
    "ANGOLA": "AO",
    "MZ": "MZ",
    "MOCAMBIQUE": "MZ",
    "MOÇAMBIQUE": "MZ",
    "MOZAMBIQUE": "MZ",
    "ZA": "ZA",
    "AFRICA DO SUL": "ZA",
    "ÁFRICA DO SUL": "ZA",
    "SOUTH AFRICA": "ZA",
    "NA": "NA",
    "NAMIBIA": "NA",
    "NAMÍBIA": "NA",
    "BW": "BW",
    "BOTSWANA": "BW",
    "ZM": "ZM",
    "ZAMBIA": "ZM",
    "ZÂMBIA": "ZM",
}


def get_country_institutional_profile(country_code: str | None) -> dict[str, str]:
    raw = (country_code or "AO").strip().upper()
    code = _COUNTRY_ALIASES.get(raw, raw)
    if code in _COUNTRY_PROFILES:
        return _COUNTRY_PROFILES[code]
    from app.domain.catalog.sadc_sector_intelligence import (
        PAN_AFRICAN_AGENCIES,
        SADC_COUNTRY_SECTOR_CATALOG,
    )

    if code in SADC_COUNTRY_SECTOR_CATALOG:
        info = SADC_COUNTRY_SECTOR_CATALOG[code]
        cname = info.get("country_name_pt") or code
        cname_en = info.get("country_name_en") or cname
        cname_fr = info.get("country_name_fr") or cname_en
        agency = info.get("agency_name") or "National Investment Agency"
        curr = info.get("default_currency") or "USD"
    else:
        agency, _, curr = PAN_AFRICAN_AGENCIES.get(
            code, ("National Investment Agency (AfCFTA)", "https://au-afcfta.org/", "USD")
        )
        cname = code
        cname_en = code
        cname_fr = code
    return {
        "name": cname,
        "name_en": cname_en,
        "name_fr": cname_fr,
        "strategy": f"Estratégia Nacional de Industrialização & SADC Vision 2050 ({cname})",
        "strategy_en": f"National Industrialization Strategy & SADC Vision 2050 ({cname_en})",
        "strategy_fr": f"Stratégie Nationale d'Industrialisation & Vision SADC 2050 ({cname_fr})",
        "regulator": f"{agency}, Banco Central, Autoridade Tributária & Regulador Ambiental",
        "central_bank": f"Banco Central de {cname} / SADC Prudential Standards",
        "accounting_pt": f"Normas Internacionais IFRS / Contabilidade Nacional ({cname})",
        "accounting_en": f"International Financial Reporting Standards (IFRS — {cname_en})",
        "accounting_fr": f"Normes Comptables Internationales IFRS ({cname_fr})",
        "labor_pt": f"Segurança Social & Código do Trabalho ({cname})",
        "labor_en": f"National Social Security & Labor Code ({cname_en})",
        "labor_fr": f"Sécurité Sociale Nationale & Code du Travail ({cname_fr})",
        "investment_agency": f"{agency} & Protocolo SADC FIP",
        "stats_agency": f"Instituto Nacional de Estatística ({cname}) & SADC Statistics",
        "ppp_law": f"Quadro Legal de PPPs e Concessões Públicas ({cname} / SADC)",
        "ppp_law_en": f"Public-Private Partnership & Concession Legal Framework ({cname_en} / SADC)",
        "ppp_law_fr": f"Cadre Juridique des PPP et Concessions Publiques ({cname_fr} / SADC)",
        "gdp": "3.5%–5.0% (SADC regional integration & real sector diversification)",
        "inflation": "5.0%–10.0% (central bank monetary policy band)",
        "fx_env": f"{curr} / SADC Banking & AfCFTA Trade Framework",
    }

_SECTOR_SDGS: dict[str, list[str]] = {
    "agriculture": ["ODS 2 (Fome Zero)", "ODS 8 (Emprego Digno)", "ODS 12 (Produção Sustentável)", "ODS 13 (Acção Climática)"],
    "agroindustry": ["ODS 2 (Segurança Alimentar)", "ODS 9 (Industrialização)", "ODS 8 (Emprego)", "ODS 12 (Cadeias Sustentáveis)"],
    "energy": ["ODS 7 (Energia Limpa)", "ODS 9 (Infraestrutura)", "ODS 13 (Descarbonização)", "ODS 8 (Crescimento)"],
    "roads_bridges": ["ODS 9 (Infraestrutura Resiliente)", "ODS 11 (Cidades Conectadas)", "ODS 8 (Comércio Regional SADC)"],
    "ports_maritime": ["ODS 9 (Infraestrutura Portuária)", "ODS 14 (Economia Azul)", "ODS 8 (Exportações SADC)"],
    "airports": ["ODS 9 (Conectividade Aérea)", "ODS 8 (Turismo & Negócios)", "ODS 11 (Infraestrutura)"],
    "water_sanitation": ["ODS 6 (Água Potável e Saneamento)", "ODS 3 (Saúde Pública)", "ODS 11 (Resiliência Urbana)"],
    "health": ["ODS 3 (Saúde de Qualidade)", "ODS 9 (Infraestrutura Hospitalar)", "ODS 10 (Redução de Desigualdades)"],
    "education": ["ODS 4 (Educação de Qualidade)", "ODS 8 (Capital Humano)", "ODS 5 (Igualdade de Género)"],
    "technology": ["ODS 9 (Inovação Digital)", "ODS 8 (Economia Digital)", "ODS 4 (Capacitação Tech)"],
    "mining": ["ODS 9 (Beneficiação Mineral)", "ODS 8 (Valor Acrescentado)", "ODS 12 (Mineração Responsável)"],
    "tourism": ["ODS 8 (Turismo Sustentável)", "ODS 15 (Biodiversidade)", "ODS 11 (Património Local)"],
}


def _f(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(val)))


def _vuiff_rating_and_decision(score: float, *, language: str = "pt") -> tuple[str, str]:
    lang = normalize_report_lang(language)
    if score >= 90.0:
        return trilingue(lang, ("Excelente", "Aprovar"), ("Excellent", "Approve"), ("Excellent", "Approuver"))
    if score >= 80.0:
        return trilingue(lang, ("Muito Bom", "Aprovar"), ("Very Good", "Approve"), ("Très Bon", "Approuver"))
    if score >= 70.0:
        return trilingue(lang, ("Viável", "Aprovar com Condições"), ("Viable", "Approve with Conditions"), ("Viable", "Approuver sous Conditions"))
    if score >= 60.0:
        return trilingue(lang, ("Condicional", "Reestruturar"), ("Conditional", "Restructure"), ("Conditionnel", "Restructurer"))
    return trilingue(lang, ("Não Recomendado", "Rejeitar"), ("Not Recommended", "Reject"), ("Non Recommandé", "Rejeter"))


def compute_institutional_banking_and_investment_metrics(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    ebitda: list[float],
    ebit: list[float],
    tax: list[float],
    interest: list[float],
    cfads: list[float],
    debt_balance: list[float],
    discount_rate_pct: float,
    debt_interest_rate_pct: float,
    tax_rate_pct: float,
    debt_term_years: int,
    initial_investment: float,
    capex_total: float,
    debt_amount: float,
) -> dict[str, Any]:
    """Calcula métricas avançadas VUIFF para Financiamento Bancário e Análise de Investimento."""
    wacc = max(0.001, float(discount_rate_pct if discount_rate_pct is not None else 12.0) / 100.0)
    kd = max(0.0, float(debt_interest_rate_pct if debt_interest_rate_pct is not None else 10.0) / 100.0)
    tax_dec = max(0.0, min(0.50, float(tax_rate_pct if tax_rate_pct is not None else 25.0) / 100.0))

    mirr_val = fm.mirr(free_cash_flow, finance_rate=wacc, reinvest_rate=wacc) if len(free_cash_flow) >= 2 else None

    # EVA médio anual: NOPAT - Capital Investido × WACC
    nopat_list = [
        _f(ebit[i]) * (1.0 - tax_dec)
        for i in range(1, min(len(ebit), len(free_cash_flow)))
    ]
    cap_charge = initial_investment * wacc
    eva_series = [round(nopat - cap_charge, 2) for nopat in nopat_list]
    eva_avg = round(sum(eva_series) / len(eva_series), 2) if eva_series else 0.0

    # LLCR e Capacidade de Dívida delegados ao SSoT project_finance_math (VFTA-FIN-001)
    from app.domain.financial import project_finance_math as pfm

    cfads_tail = [_f(x) for x in cfads[1:]] if len(cfads) > 1 else []
    loan_n = max(1, min(int(debt_term_years if debt_term_years is not None else 5), max(1, len(cfads_tail))))
    llcr_raw = pfm.llcr(cfads_tail, debt_amount, kd, maturity_years=loan_n)
    llcr = round(llcr_raw, 2) if llcr_raw is not None else None
    plcr_raw = pfm.plcr(cfads_tail, debt_amount, kd)
    plcr = round(plcr_raw, 2) if plcr_raw is not None else None
    cap_res = pfm.debt_capacity(
        cfads_tail,
        kd,
        loan_n if debt_amount > 0 else len(cfads_tail),
        target_dscr=1.25,
    )
    debt_capacity = round(max(0.0, float(cap_res["max_debt"])), 2)

    # ICR = EBIT / Juros (mínimo e médio nos anos com juros > 0)
    icr_vals = [
        _f(ebit[t]) / _f(interest[t])
        for t in range(1, min(len(ebit), len(interest)))
        if _f(interest[t]) > 0.01
    ]
    icr_avg = round(sum(icr_vals) / len(icr_vals), 2) if icr_vals else None
    icr_min = round(min(icr_vals), 2) if icr_vals else None

    # Collateral Coverage = Activo Fixo / Dívida Inicial (com haircut bancário conservador de 15%)
    eligible_collateral = max(0.0, (capex_total or initial_investment * 0.85) * 0.85)
    collateral_coverage = round(eligible_collateral / debt_amount, 2) if debt_amount > 0 else None

    ebitda_total = round(sum(_f(x) for x in ebitda[1:]), 2) if len(ebitda) > 1 else 0.0
    fcf_total = round(sum(_f(x) for x in free_cash_flow[1:]), 2) if len(free_cash_flow) > 1 else 0.0

    return {
        "mirr": round(mirr_val, 2) if mirr_val is not None else None,
        "eva_avg": eva_avg,
        "eva_series": eva_series,
        "llcr": llcr,
        "plcr": plcr,
        "icr_avg": icr_avg,
        "icr_min": icr_min,
        "debt_capacity": debt_capacity,
        "collateral_coverage": collateral_coverage,
        "ebitda_total": ebitda_total,
        "fcf_total": fcf_total,
    }


def _build_sensitivity_7_vars(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    tax: list[float],
    discount_rate_pct: float,
    initial_investment: float,
    language: str = "pt",
) -> list[dict[str, Any]]:
    """Simula os 7+ choques solicitados no Cap. 14 VUIFF directamente sobre a série FCFF."""
    if len(free_cash_flow) < 2:
        return []

    lang = normalize_report_lang(language)
    wacc = max(0.01, discount_rate_pct / 100.0)
    tax_eff = 0.25

    def _eval(cf_mod: list[float], rate_dec: float) -> dict[str, Any]:
        npv_v = round(fm.npv(rate_dec, cf_mod), 2)
        irr_v = fm.irr(cf_mod)
        pb_v = fm.payback_period(cf_mod)
        return {
            "npv": npv_v,
            "irr": round(irr_v, 2) if irr_v is not None else None,
            "payback": round(pb_v, 1) if pb_v is not None else None,
            "viable": bool(npv_v > 0 and (irr_v is None or irr_v > rate_dec * 100.0)),
        }

    def _shock_rev(pct: float) -> list[float]:
        out = [-initial_investment]
        for t in range(1, len(free_cash_flow)):
            rev_t = _f(revenue[t]) if t < len(revenue) else 0.0
            delta = rev_t * pct * (1.0 - tax_eff)
            out.append(round(_f(free_cash_flow[t]) + delta, 2))
        return out

    def _shock_cost(pct: float) -> list[float]:
        out = [-initial_investment]
        for t in range(1, len(free_cash_flow)):
            opex_t = _f(opex[t]) if t < len(opex) else 0.0
            delta = -opex_t * pct * (1.0 - tax_eff)
            out.append(round(_f(free_cash_flow[t]) + delta, 2))
        return out

    cases: list[tuple[str, str, list[float], float]] = [
        (
            trilingue(lang, "Receita +10%", "Revenue +10%", "Chiffre d'affaires +10%"),
            trilingue(lang, "+10% Preço / Volume", "+10% Price / Volume", "+10% Prix / Volume"),
            _shock_rev(0.10),
            wacc,
        ),
        (
            trilingue(lang, "Receita -10%", "Revenue -10%", "Chiffre d'affaires -10%"),
            trilingue(lang, "-10% Preço / Volume", "-10% Price / Volume", "-10% Prix / Volume"),
            _shock_rev(-0.10),
            wacc,
        ),
        (
            trilingue(lang, "Receita +20%", "Revenue +20%", "Chiffre d'affaires +20%"),
            trilingue(lang, "+20% Expansão Procura", "+20% Demand Expansion", "+20% Expansion Demande"),
            _shock_rev(0.20),
            wacc,
        ),
        (
            trilingue(lang, "Receita -20%", "Revenue -20%", "Chiffre d'affaires -20%"),
            trilingue(lang, "-20% Quebra Procura", "-20% Demand Drop", "-20% Chute Demande"),
            _shock_rev(-0.20),
            wacc,
        ),
        (
            trilingue(lang, "Custos +10%", "Costs +10%", "Coûts +10%"),
            trilingue(lang, "+10% OPEX / Insumos", "+10% OPEX / Inputs", "+10% OPEX / Intrants"),
            _shock_cost(0.10),
            wacc,
        ),
        (
            trilingue(lang, "Custos -10%", "Costs -10%", "Coûts -10%"),
            trilingue(lang, "-10% Eficiência OPEX", "-10% OPEX Efficiency", "-10% Efficacité OPEX"),
            _shock_cost(-0.10),
            wacc,
        ),
        (
            trilingue(lang, "Custos +20%", "Costs +20%", "Coûts +20%"),
            trilingue(lang, "+20% Inflação Custos", "+20% Cost Inflation", "+20% Inflation des Coûts"),
            _shock_cost(0.20),
            wacc,
        ),
        (
            trilingue(lang, "Custos -20%", "Costs -20%", "Coûts -20%"),
            trilingue(lang, "-20% Otimização OPEX", "-20% OPEX Optimization", "-20% Optimisation OPEX"),
            _shock_cost(-0.20),
            wacc,
        ),
        (
            trilingue(lang, "Taxa de Desconto (+3 pp)", "Discount Rate (+3 pp)", "Taux d'Actualisation (+3 pp)"),
            f"{trilingue(lang, 'WACC', 'WACC', 'CMPC')} {discount_rate_pct + 3.0:.1f}%",
            list(free_cash_flow),
            wacc + 0.03,
        ),
        (
            trilingue(lang, "Inflação (+4 pp nos Custos)", "Inflation (+4 pp on Costs)", "Inflation (+4 pp sur Coûts)"),
            trilingue(lang, "Pressão de custos sem repasse total", "Cost pressure without full pass-through", "Pression sur les coûts sans répercussion totale"),
            _shock_cost(0.08),
            wacc + 0.015,
        ),
        (
            trilingue(lang, "Câmbio (+15% Desvalorização)", "FX (+15% Depreciation)", "Change (+15% Dépréciation)"),
            trilingue(lang, "Impacto em insumos importados (+12% OPEX / +5% CAPEX)", "Imported input shock (+12% OPEX / +5% CAPEX)", "Choc sur intrants importés (+12% OPEX / +5% CAPEX)"),
            [-initial_investment * 1.05] + _shock_cost(0.12)[1:],
            wacc + 0.01,
        ),
    ]
    rows: list[dict[str, Any]] = []
    for label, detail, cf_mod, r_dec in cases:
        res = _eval(cf_mod, r_dec)
        rows.append({"variable": label, "detail": detail, **res})
    return rows


def _build_scenarios_4(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    debt_service: list[float],
    cfads: list[float],
    discount_rate_pct: float,
    initial_investment: float,
    language: str = "pt",
) -> list[dict[str, Any]]:
    """Calcula os 4 cenários IFC: Base, Optimista, Conservador e Stress."""
    if len(free_cash_flow) < 2:
        return []
    lang = normalize_report_lang(language)
    wacc = max(0.01, discount_rate_pct / 100.0)
    tax_eff = 0.25

    defs = [
        (
            trilingue(lang, "Cenário Base", "Base Scenario", "Scénario de Base"),
            0.0,
            0.0,
            0.0,
            trilingue(lang, "Premissas aprovadas do modelo", "Approved model baseline assumptions", "Hypothèses de base approuvées"),
        ),
        (
            trilingue(lang, "Cenário Optimista", "Optimistic Scenario", "Scénario Optimiste"),
            0.15,
            -0.05,
            0.0,
            trilingue(lang, "Receita +15%, OPEX -5%", "Revenue +15%, OPEX -5%", "Chiffre d'affaires +15%, OPEX -5%"),
        ),
        (
            trilingue(lang, "Cenário Conservador", "Conservative Scenario", "Scénario Conservateur"),
            -0.12,
            0.08,
            0.01,
            trilingue(lang, "Receita -12%, OPEX +8%, WACC +1pp", "Revenue -12%, OPEX +8%, WACC +1pp", "Chiffre d'affaires -12%, OPEX +8%, CMPC +1pp"),
        ),
        (
            trilingue(lang, "Cenário Stress (Severo)", "Severe Stress Scenario", "Scénario de Stress Sévère"),
            -0.25,
            0.15,
            0.025,
            trilingue(lang, "Receita -25%, OPEX +15%, WACC +2.5pp", "Revenue -25%, OPEX +15%, WACC +2.5pp", "Chiffre d'affaires -25%, OPEX +15%, CMPC +2,5pp"),
        ),
    ]
    out: list[dict[str, Any]] = []
    for name, rev_s, opex_s, w_s, note in defs:
        cf_s = [-initial_investment]
        dscr_list: list[float] = []
        for t in range(1, len(free_cash_flow)):
            rev_t = _f(revenue[t]) if t < len(revenue) else 0.0
            opex_t = _f(opex[t]) if t < len(opex) else 0.0
            delta = (rev_t * rev_s - opex_t * opex_s) * (1.0 - tax_eff)
            cf_s.append(round(_f(free_cash_flow[t]) + delta, 2))
            ds_t = _f(debt_service[t]) if t < len(debt_service) else 0.0
            cfads_t = (_f(cfads[t]) if t < len(cfads) else _f(free_cash_flow[t])) + delta
            if ds_t > 0.01:
                dscr_list.append(cfads_t / ds_t)
        r_dec = wacc + w_s
        npv_v = round(fm.npv(r_dec, cf_s), 2)
        irr_v = fm.irr(cf_s)
        pb_v = fm.payback_period(cf_s)
        dscr_min = round(min(dscr_list), 2) if dscr_list else None
        if npv_v > 0 and (dscr_min is None or dscr_min >= 1.15):
            verdict = trilingue(lang, "Viável", "Viable", "Viable")
        elif npv_v > 0:
            verdict = trilingue(lang, "Margem Apertada", "Tight Margin", "Marge Serrée")
        else:
            verdict = trilingue(lang, "Vulnerável", "Vulnerable", "Vulnérable")
        out.append(
            {
                "name": name,
                "assumptions": note,
                "npv": npv_v,
                "irr": round(irr_v, 2) if irr_v is not None else None,
                "payback": round(pb_v, 1) if pb_v is not None else None,
                "dscr_min": dscr_min,
                "verdict": verdict,
            }
        )
    return out


def compute_dynamic_vuiff_pillars(
    *,
    vpl: float,
    tir: float | None,
    discount_rate_pct: float,
    pi: float | None = None,
    ebitda_margin_pct: float = 0.0,
    dscr_min: float | None = None,
    llcr: float | None = None,
    is_unlevered: bool = False,
    enpv: float = 0.0,
    bcr: float = 1.0,
    vab_avg: float = 0.0,
    initial_investment: float = 0.0,
    revenue_growth_pct: float = 0.0,
    inflation_pct: float = 0.0,
    revenue_streams_count: int = 0,
    opex_groups_count: int = 0,
    cost_items_count: int = 0,
    has_operational_drivers: bool = False,
    uses_legal_depreciation: bool = False,
    capacity_exceeded: bool = False,
    capacity_max_util_pct: float | None = None,
    margin_of_safety_pct: float | None = None,
    fx_coverage_ratio: float | None = None,
    sens_rev_minus_10_pct_of_vpl: float | None = None,
    construction_years: int = 0,
    mc_prob_pos_pct: float | None = None,
    total_jobs: int | None = None,
    women_pct: float | None = None,
    youth_pct: float | None = None,
    sector: str = "other",
    bankable_diagnostics: dict[str, Any] | None = None,
    language: str = "pt",
) -> dict[str, Any]:
    """Calcula os 8 pilares dinâmicos VUIFF v1.0 (SSoT partilhada entre API/Dashboard e Relatórios)."""
    lang = normalize_report_lang(language)
    diag = bankable_diagnostics or {}
    esg_d = diag.get("esg") or {}
    gov_d = diag.get("governance") or {}
    comm_d = diag.get("commercial") or {}
    tech_d = diag.get("technical") or {}
    bank_idx = diag.get("bankability_index") or {}
    pillar_raw = bank_idx.get("pillar_scores") or {}

    tir_f = float(tir) if tir is not None else 0.0
    pi_f = float(pi) if pi is not None else (1.0 + vpl / initial_investment if initial_investment > 0 else 0.0)

    # 1. Mercado & Procura (10%) — diversificação de receitas, crescimento real, drivers & diagnóstico comercial
    real_rev_g = float(revenue_growth_pct) - float(inflation_pct)
    mkt_base = 52.0
    if revenue_streams_count >= 4:
        mkt_base += 18.0
    elif revenue_streams_count >= 2:
        mkt_base += 11.0
    elif has_operational_drivers:
        mkt_base += 9.0
    mkt_base += max(-12.0, min(14.0, real_rev_g * 1.4 + 4.0))
    if margin_of_safety_pct is not None and margin_of_safety_pct > 0:
        mkt_base += min(12.0, margin_of_safety_pct * 0.25)
    p_market = _clamp(
        _f(pillar_raw.get("comercial"), mkt_base if not comm_d else max(mkt_base, 72.0))
    )

    # 2. Técnico & Operacional (15%) — capacidade instalada, drivers técnicos, depreciação legal & itens CAPEX
    tech_base = 56.0
    if has_operational_drivers:
        tech_base += 12.0
    if uses_legal_depreciation or cost_items_count >= 3:
        tech_base += 10.0
    if capacity_exceeded:
        tech_base -= 22.0
    elif capacity_max_util_pct is not None:
        if 45.0 <= capacity_max_util_pct <= 92.0:
            tech_base += 14.0
        elif capacity_max_util_pct <= 100.0:
            tech_base += 8.0
    elif not capacity_exceeded:
        tech_base += 6.0
    p_technical = _clamp(
        _f(pillar_raw.get("tecnico"), tech_base if not tech_d else max(tech_base, 74.0))
    )

    # 3. Financeiro & Bancabilidade (20%) — curva contínua sem piso artificial de 50 pts para inviáveis
    fin_pts = 18.0
    if vpl > 0:
        fin_pts += 32.0
    elif pi_f > 0.7:
        fin_pts += 12.0
    if tir is not None and tir_f > discount_rate_pct:
        fin_pts += min(20.0, max(4.0, (tir_f - discount_rate_pct) * 1.1))
    if pi_f > 1.0:
        fin_pts += min(10.0, (pi_f - 1.0) * 12.0)
    fin_pts += min(8.0, max(0.0, ebitda_margin_pct * 0.25))
    if is_unlevered:
        fin_pts += 7.0
    else:
        if dscr_min is not None and _f(dscr_min) >= 1.25:
            fin_pts += 8.0
        elif dscr_min is not None and _f(dscr_min) >= 1.10:
            fin_pts += 4.0
        if llcr is not None and _f(llcr) >= 1.25:
            fin_pts += 4.0
    p_financial = _clamp(fin_pts)

    # 4. Económico & Macro (10%) — ENPV, BCR, produtividade VAB/I0 e cobertura cambial
    vab_prod = (vab_avg * 5.0 / initial_investment) if initial_investment > 0 else 0.5
    econ_pts = 32.0 + (26.0 if enpv > 0 else 0.0) + min(22.0, max(0.0, (bcr - 0.8) * 28.0)) + min(12.0, vab_prod * 6.0)
    if fx_coverage_ratio is not None and fx_coverage_ratio >= 1.0:
        econ_pts += 8.0
    p_economic = _clamp(econ_pts)

    # 5. Impacto Social & Inclusão (10%) — emprego gerado + género + juventude (sem inflação de base)
    jobs_v = max(0, int(total_jobs if total_jobs is not None else (6 + cost_items_count // 2)))
    w_pct = _f(women_pct if women_pct is not None else esg_d.get("women_pct"), 25.0)
    y_pct = _f(youth_pct if youth_pct is not None else esg_d.get("youth_pct"), 35.0)
    p_social = _clamp(44.0 + min(22.0, jobs_v * 0.55) + min(14.0, w_pct * 0.30) + min(12.0, y_pct * 0.22))

    # 6. Ambiental & ESG (10%) — diagnóstico ESG + perfil sectorial limpo/transversal
    green_bonus = 10.0 if sector in ("energy", "water_sanitation", "agriculture", "education", "health") else 4.0
    esg_default = 52.0 + green_bonus + (14.0 if esg_d.get("has_ethics_code") else 0.0) + (6.0 if cost_items_count >= 5 else 0.0)
    p_esg = _clamp(_f(pillar_raw.get("esg"), esg_default))

    # 7. Gestão de Risco & Resiliência (15%) — Monte Carlo real OU proxy quantitativo contínuo (zero 82/52 binário)
    if mc_prob_pos_pct is not None:
        risk_pts = 30.0 + _clamp(mc_prob_pos_pct) * 0.58 + (10.0 if (dscr_min is None or _f(dscr_min) >= 1.20) else 0.0)
    else:
        mos = max(0.0, min(60.0, _f(margin_of_safety_pct, 25.0 if vpl > 0 else 5.0)))
        dscr_r = 14.0 if (dscr_min is not None and _f(dscr_min) >= 1.25) else (7.0 if is_unlevered else 2.0)
        fx_r = 8.0 if (fx_coverage_ratio is None or fx_coverage_ratio >= 1.0) else 2.0
        sens_pen = 0.0 if (sens_rev_minus_10_pct_of_vpl is None or sens_rev_minus_10_pct_of_vpl > -0.35) else -10.0
        risk_pts = 36.0 + (18.0 if vpl > 0 else 0.0) + mos * 0.45 + dscr_r + fx_r + sens_pen
    p_risk = _clamp(risk_pts)

    # 8. Implementação & Governança (10%) — estrutura OPEX/centros de custo, prazo EPC & governação
    impl_default = 50.0 + (12.0 if opex_groups_count >= 3 else (6.0 if opex_groups_count >= 1 else 0.0))
    impl_default += 10.0 if cost_items_count >= 4 else 0.0
    impl_default += 8.0 if construction_years <= 2 else 4.0
    if gov_d:
        impl_default = max(impl_default, 76.0)
    p_impl = _clamp(_f(pillar_raw.get("governanca"), impl_default))

    raw_scores = {
        "market": round(p_market, 1),
        "technical": round(p_technical, 1),
        "financial": round(p_financial, 1),
        "economic": round(p_economic, 1),
        "social": round(p_social, 1),
        "esg": round(p_esg, 1),
        "risk": round(p_risk, 1),
        "implementation": round(p_impl, 1),
    }

    pillar_rows: list[dict[str, Any]] = []
    overall_score = 0.0
    for key, label, weight in VUIFF_PILLARS_WEIGHTS:
        sc = raw_scores[key]
        contrib = round(sc * weight, 2)
        overall_score += contrib
        pillar_rows.append(
            {
                "key": key,
                "label": trilingue(lang, label, PILLAR_LABELS_EN.get(key, label), PILLAR_LABELS_FR.get(key, label)),
                "weight_pct": int(round(weight * 100)),
                "score": sc,
                "weighted_points": contrib,
            }
        )
    overall_score = round(_clamp(overall_score), 1)
    rating, decision = _vuiff_rating_and_decision(overall_score, language=language)
    return {
        "overall_score": overall_score,
        "rating": rating,
        "decision": decision,
        "raw_scores": raw_scores,
        "pillars": pillar_rows,
    }


def compute_vuiff_assessment(
    *,
    project: Any,
    assumptions: dict | None = None,
    indicators_summary: dict | None = None,
    cash_flows: dict | None = None,
    cost_items: list[dict] | None = None,
    bankable_diagnostics: dict | None = None,
    economic_impact: dict | None = None,
    equity_valuation: dict | None = None,
    monte_carlo: dict | None = None,
    ine_import_context: dict | None = None,
    language: str = "pt",
) -> dict[str, Any]:
    """Constrói o pacote analítico completo VUIFF v1.0 (22 capítulos + Índice Universal 0–100)."""
    lang = normalize_report_lang(language)
    s = indicators_summary or {}
    cf = cash_flows or {}
    assump = assumptions or {}
    country = str(getattr(project, "country", "AO") or "AO").upper()
    sector = str(getattr(project, "sector", "other") or "other").lower()
    promoter_type = str(getattr(project, "promoter_type", "private_corporate") or "private_corporate")
    c_prof = get_country_institutional_profile(country)

    diag = bankable_diagnostics or {}
    eco = economic_impact or compute_economic_impact_metrics(
        sector=sector,
        product_name=getattr(project, "company_activity", None) or getattr(project, "name", trilingue(lang, "Projeto", "Project", "Projet")),
        cash_flows=cf,
        indicators_summary=s,
        cost_items=cost_items,
        bankable_diagnostics=diag,
        language=lang,
        country=country,
    )
    eq = equity_valuation or compute_equity_valuation_metrics(
        cash_flows=cf,
        indicators_summary=s,
        assumptions=assump,
        language=language,
    )

    fcff = [_f(x) for x in (cf.get("free_cash_flow") or [])]
    revenue = [_f(x) for x in (cf.get("revenue") or [])]
    opex = [_f(x) for x in (cf.get("opex") or [])]
    ebitda = [_f(x) for x in (cf.get("ebitda") or [])]
    ebit = [_f(x) for x in (cf.get("ebit") or [])]
    tax = [_f(x) for x in (cf.get("tax") or [])]
    interest = [_f(x) for x in (cf.get("interest") or [])]
    cfads = [_f(x) for x in (cf.get("cfads") or [])]
    debt_service = [_f(x) for x in (cf.get("debt_service") or [])]
    debt_balance = [_f(x) for x in (cf.get("debt_balance") or [])]

    i0 = _f(s.get("initial_investment"), _f(cf.get("global_investment_i0"), _f(getattr(project, "investment_amount", 0.0))))
    capex_t = _f(s.get("capex_total"), _f(cf.get("capex_initial"), i0 * 0.85))
    debt_amt = _f(s.get("debt_amount"), _f(debt_balance[0] if debt_balance else 0.0))
    equity_amt = _f(s.get("equity_amount"), max(0.0, i0 - debt_amt))
    vgf_amt = _f(s.get("vgf_grant_amount"), _f(cf.get("vgf_grant_amount"), 0.0))
    disc_rate = _f(s.get("discount_rate"), _f(getattr(project, "discount_rate", 12.0), 12.0))
    kd_pct = _f(assump.get("interest_rate") or assump.get("debt_interest_rate"), 10.0)
    tax_pct = _f(assump.get("tax_rate"), 25.0)
    term_y = int(_f(assump.get("loan_term_years") or assump.get("debt_term_years"), 5) or 5)

    adv_metrics = compute_institutional_banking_and_investment_metrics(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        ebitda=ebitda,
        ebit=ebit,
        tax=tax,
        interest=interest,
        cfads=cfads,
        debt_balance=debt_balance,
        discount_rate_pct=disc_rate,
        debt_interest_rate_pct=kd_pct,
        tax_rate_pct=tax_pct,
        debt_term_years=term_y,
        initial_investment=i0,
        capex_total=capex_t,
        debt_amount=debt_amt,
    )

    vpl = _f(s.get("vpl"), 0.0)
    tir = s.get("tir")
    tir_f = _f(tir, 0.0) if tir is not None else 0.0
    debt_ratio_pct = _f(s.get("debt_ratio"), (debt_amt / i0 * 100.0) if i0 > 0 else 0.0)
    is_unlevered = bool(s.get("is_unlevered")) or (debt_amt <= 0.0) or (debt_ratio_pct < 5.0)
    dscr_min = None if is_unlevered else s.get("dscr_min")
    dscr_avg = None if is_unlevered else s.get("dscr_avg")
    llcr_val = None if is_unlevered else adv_metrics["llcr"]
    if is_unlevered:
        adv_metrics["llcr"] = None
        adv_metrics["icr_avg"] = None
        adv_metrics["icr_min"] = None
        adv_metrics["collateral_coverage"] = None
    enpv = _f(s.get("enpv"), _f(eco.get("vab_total"), 0.0))
    bcr = _f(s.get("bcr"), 1.25 if enpv > 0 else 0.95)
    ebitda_margin = _f(s.get("ebitda_margin"), 20.0)
    pb_disc = s.get("payback_discounted_years") or s.get("payback_years")

    mc_stats = (monte_carlo or {}).get("statistics") or monte_carlo or {}
    mc_prob_pos = mc_stats.get("prob_positive_vpl")
    if mc_prob_pos is None:
        mc_prob_pos = 82.0 if vpl > 0 else 35.0
    else:
        mc_prob_pos = _f(mc_prob_pos, 75.0)
        if mc_prob_pos <= 1.0:
            mc_prob_pos *= 100.0
    mc_prob_neg = round(max(0.0, 100.0 - mc_prob_pos), 1)
    mc_irr_min = _f(mc_stats.get("p5_irr") or mc_stats.get("min_irr"), max(0.0, tir_f * 0.65))

    esg_d = diag.get("esg") or {}
    gov_d = diag.get("governance") or {}
    comm_d = diag.get("commercial") or {}
    tech_d = diag.get("technical") or {}
    bank_idx = diag.get("bankability_index") or {}
    pillar_raw = bank_idx.get("pillar_scores") or {}

    # 8 Pilares dinâmicos SSoT (partilhados com ViabilityCalculator)
    ebitda_margin_val = ebitda_margin
    women_pct = _f(esg_d.get("women_pct"), 38.0)
    youth_pct = _f(esg_d.get("youth_pct"), 48.0)
    total_jobs = int(_f(eco.get("total_jobs"), 18))
    rev_streams = assump.get("revenue_streams") or []
    active_streams = [
        st for st in rev_streams
        if isinstance(st, dict)
        and st.get("enabled", True) is not False
        and str(st.get("regulatory_status") or "allowed").lower() != "excluded_by_regulation"
    ]
    opex_bd = assump.get("opex_breakdown") or []
    dyn_vuiff = compute_dynamic_vuiff_pillars(
        vpl=vpl,
        tir=tir if tir is None else tir_f,
        discount_rate_pct=disc_rate,
        pi=s.get("pi"),
        ebitda_margin_pct=ebitda_margin_val,
        dscr_min=dscr_min,
        llcr=llcr_val,
        is_unlevered=is_unlevered,
        enpv=enpv,
        bcr=bcr,
        vab_avg=_f(eco.get("vab_avg_year"), _f(s.get("ecba_value_added_avg"), 0.0)),
        initial_investment=i0,
        revenue_growth_pct=_f(assump.get("revenue_growth_rate"), 8.0),
        inflation_pct=_f(assump.get("inflation_rate"), 10.0),
        revenue_streams_count=len(active_streams),
        opex_groups_count=len(opex_bd),
        cost_items_count=len(cost_items or []),
        has_operational_drivers=bool(assump.get("operational_drivers")),
        uses_legal_depreciation=bool(assump.get("use_legal_depreciation_table")),
        capacity_exceeded=bool(s.get("capacity_exceeded", False)),
        capacity_max_util_pct=s.get("capacity_max_utilization_pct"),
        margin_of_safety_pct=s.get("margin_of_safety"),
        fx_coverage_ratio=s.get("fx_coverage_ratio"),
        construction_years=int(_f(s.get("construction_years") or assump.get("construction_years"), 0)),
        mc_prob_pos_pct=mc_prob_pos if monte_carlo else None,
        total_jobs=total_jobs,
        women_pct=women_pct,
        youth_pct=youth_pct,
        sector=sector,
        bankable_diagnostics=diag,
        language=language,
    )
    pillar_rows = dyn_vuiff["pillars"]
    overall_score = dyn_vuiff["overall_score"]
    rating = dyn_vuiff["rating"]
    decision = dyn_vuiff["decision"]

    if lang == "en":
        conditions = [
            "Pre-disbursement audit of sector licenses, environmental permits (EIA/ESMS) and land titles.",
            f"Maintain covenant DSCR >= 1.25x (actual min: {float(dscr_min):.2f}x) and 6-month Debt Service Reserve Account (DSRA)."
            if dscr_min is not None
            else "Maintain minimum operating liquidity buffer equivalent to 3 months of OPEX.",
            "Binding off-take / PPA supply agreements covering >= 60% of projected Year 1–3 capacity.",
        ]
        if decision == "Restructure":
            conditions.insert(0, "Increase equity / VGF grant or extend debt tenor to raise VUIFF score >= 70.")
        elif decision == "Reject":
            conditions = [
                "Project fails to meet minimum bankability threshold (VUIFF < 60). Revise revenue model, CAPEX and capital structure."
            ]
        next_steps = [
            "Submit VUIFF v1.0 Executive Dossier to Credit Committee / Investment Board.",
            "Execute Debt / Blended Finance Term Sheet and EPC Turnkey Contract.",
            "Fund Escrow / DSRA reserve and activate Environmental & Social Management System (ESMS).",
            "Launch WBS implementation schedule (Milestones M1–M12) with quarterly platform KPI tracking.",
        ]
    elif lang == "fr":
        conditions = [
            "Audit préalable au décaissement des licences sectorielles, permis environnementaux (EIES/SGES) et titres fonciers.",
            f"Maintien du covenant DSCR >= 1,25x (min. actuel : {float(dscr_min):.2f}x) et compte de réserve du service de la dette (DSRA 6 mois)."
            if dscr_min is not None
            else "Maintien d'un matelas de liquidité opérationnelle minimal équivalent à 3 mois d'OPEX.",
            "Contrats d'achat fermes (off-take / PPA) couvrant >= 60% de la capacité projetée des années 1 à 3.",
        ]
        if decision == "Restructurer":
            conditions.insert(0, "Renforcer les fonds propres / subvention VGF ou allonger la maturité de la dette pour porter le score VUIFF >= 70.")
        elif decision == "Rejeter":
            conditions = [
                "Le projet n'atteint pas le seuil minimal de bancabilité (VUIFF < 60). Revoir le modèle de revenus, le CAPEX et la structure financière."
            ]
        next_steps = [
            "Soumettre le Dossier Exécutif VUIFF v1.0 au Comité de Crédit / Conseil d'Investissement.",
            "Signer le Term Sheet de Dette / Finance Mixte et le contrat EPC clé en main.",
            "Alimenter le compte séquestre / DSRA et activer le Système de Gestion Environnementale et Sociale (SGES).",
            "Lancer le calendrier d'exécution WBS (Jalons M1–M12) avec suivi trimestriel des KPI sur la plateforme.",
        ]
    else:
        conditions = [
            "Auditoria de pré-desembolso aos licenciamentos sectoriais, ambientais (AIA/ESMS) e títulos fundiários.",
            f"Manutenção de covenant DSCR >= 1.25x (actual mín.: {float(dscr_min):.2f}x) e conta reserva de serviço da dívida (DSRA 6 meses)."
            if dscr_min is not None
            else "Manutenção de cobertura de liquidez operacional mínima equivalente a 3 meses de OPEX.",
            "Contratos vinculativos de fornecimento (off-take / PPA) cobrindo >= 60% da capacidade projectada do Ano 1–3.",
        ]
        if decision == "Reestruturar":
            conditions.insert(0, "Reforçar capital próprio / subvenção VGF ou alongar maturidade da dívida para elevar VUIFF >= 70.")
        elif decision == "Rejeitar":
            conditions = [
                "O projecto não atinge limiar mínimo bancável (VUIFF < 60). Rever modelo de receitas, CAPEX e estrutura de financiamento."
            ]
        next_steps = [
            "Submissão do Dossiê Executivo VUIFF v1.0 ao Comité de Crédito / Investidores.",
            "Formalização do Term Sheet de Dívida / Blended Finance e Termos de Contratação EPC.",
            "Constituição da conta escrow / DSRA e activação do Plano de Gestão Ambiental e Social (ESMS).",
            "Arranque do cronograma WBS (Marcos M1–M12) com monitorização trimestral de KPIs na plataforma.",
        ]

    sensitivity_rows = _build_sensitivity_7_vars(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        tax=tax,
        discount_rate_pct=disc_rate,
        initial_investment=i0,
        language=language,
    )
    scenarios_4 = _build_scenarios_4(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        debt_service=debt_service,
        cfads=cfads,
        discount_rate_pct=disc_rate,
        initial_investment=i0,
        language=language,
    )

    sdgs = _SECTOR_SDGS.get(sector, ["ODS 8 (Crescimento Económico)", "ODS 9 (Infraestrutura & Indústria)", "ODS 12 (Sustentabilidade)"])
    if lang == "en":
        sdgs = [
            s_it.replace("ODS ", "SDG ")
            .replace("(Fome Zero)", "(Zero Hunger)")
            .replace("(Emprego Digno)", "(Decent Work)")
            .replace("(Produção Sustentável)", "(Responsible Production)")
            .replace("(Acção Climática)", "(Climate Action)")
            .replace("(Segurança Alimentar)", "(Food Security)")
            .replace("(Industrialização)", "(Industry & Innovation)")
            .replace("(Emprego)", "(Jobs)")
            .replace("(Cadeias Sustentáveis)", "(Sustainable Value Chains)")
            .replace("(Energia Limpa)", "(Clean Energy)")
            .replace("(Infraestrutura)", "(Infrastructure)")
            .replace("(Infraestrutura Resiliente)", "(Resilient Infrastructure)")
            .replace("(Cidades Conectadas)", "(Connected Cities)")
            .replace("(Comércio Regional SADC)", "(SADC Regional Trade)")
            .replace("(Infraestrutura Portuária)", "(Port Infrastructure)")
            .replace("(Economia Azul)", "(Blue Economy)")
            .replace("(Exportações SADC)", "(SADC Exports)")
            .replace("(Conectividade Aérea)", "(Air Connectivity)")
            .replace("(Turismo & Negócios)", "(Tourism & Business)")
            .replace("(Água Potável e Saneamento)", "(Clean Water & Sanitation)")
            .replace("(Saúde Pública)", "(Public Health)")
            .replace("(Resiliência Urbana)", "(Urban Resilience)")
            .replace("(Saúde de Qualidade)", "(Quality Healthcare)")
            .replace("(Infraestrutura Hospitalar)", "(Hospital Infrastructure)")
            .replace("(Redução de Desigualdades)", "(Reduced Inequalities)")
            .replace("(Educação de Qualidade)", "(Quality Education)")
            .replace("(Capital Humano)", "(Human Capital)")
            .replace("(Igualdade de Género)", "(Gender Equality)")
            .replace("(Inovação Digital)", "(Digital Innovation)")
            .replace("(Economia Digital)", "(Digital Economy)")
            .replace("(Capacitação Tech)", "(Tech Skills)")
            .replace("(Beneficiação Mineral)", "(Mineral Beneficiation)")
            .replace("(Valor Acrescentado)", "(Value Addition)")
            .replace("(Mineração Responsável)", "(Responsible Mining)")
            .replace("(Turismo Sustentável)", "(Sustainable Tourism)")
            .replace("(Biodiversidade)", "(Biodiversity)")
            .replace("(Património Local)", "(Local Heritage)")
            .replace("(Descarbonização)", "(Climate Action)")
            .replace("(Crescimento)", "(Economic Growth)")
            .replace("(Crescimento Económico)", "(Economic Growth)")
            .replace("(Infraestrutura & Indústria)", "(Infrastructure & Industry)")
            .replace("(Sustentabilidade)", "(Sustainability)")
            for s_it in sdgs
        ]
    elif lang == "fr":
        sdgs = [
            s_it.replace("ODS ", "ODD ")
            .replace("(Fome Zero)", "(Faim Zéro)")
            .replace("(Emprego Digno)", "(Travail Décent)")
            .replace("(Produção Sustentável)", "(Production Responsable)")
            .replace("(Acção Climática)", "(Action Climatique)")
            .replace("(Segurança Alimentar)", "(Sécurité Alimentaire)")
            .replace("(Industrialização)", "(Industrie & Innovation)")
            .replace("(Emprego)", "(Emploi)")
            .replace("(Cadeias Sustentáveis)", "(Chaînes Durables)")
            .replace("(Energia Limpa)", "(Énergie Propre)")
            .replace("(Infraestrutura)", "(Infrastructure)")
            .replace("(Infraestrutura Resiliente)", "(Infrastructure Résiliente)")
            .replace("(Cidades Conectadas)", "(Villes Connectées)")
            .replace("(Comércio Regional SADC)", "(Commerce Régional SADC)")
            .replace("(Infraestrutura Portuária)", "(Infrastructure Portuaire)")
            .replace("(Economia Azul)", "(Économie Bleue)")
            .replace("(Exportações SADC)", "(Exportations SADC)")
            .replace("(Conectividade Aérea)", "(Connectivité Aérienne)")
            .replace("(Turismo & Negócios)", "(Tourisme & Affaires)")
            .replace("(Água Potável e Saneamento)", "(Eau Propre & Assainissement)")
            .replace("(Saúde Pública)", "(Santé Publique)")
            .replace("(Resiliência Urbana)", "(Résilience Urbaine)")
            .replace("(Saúde de Qualidade)", "(Santé de Qualité)")
            .replace("(Infraestrutura Hospitalar)", "(Infrastructure Hospitalière)")
            .replace("(Redução de Desigualdades)", "(Réduction des Inégalités)")
            .replace("(Educação de Qualidade)", "(Éducation de Qualité)")
            .replace("(Capital Humano)", "(Capital Humain)")
            .replace("(Igualdade de Género)", "(Égalité des Genres)")
            .replace("(Inovação Digital)", "(Innovation Numérique)")
            .replace("(Economia Digital)", "(Économie Numérique)")
            .replace("(Capacitação Tech)", "(Compétences Tech)")
            .replace("(Beneficiação Mineral)", "(Valorisation Minérale)")
            .replace("(Valor Acrescentado)", "(Valeur Ajoutée)")
            .replace("(Mineração Responsável)", "(Exploitation Minière Responsable)")
            .replace("(Turismo Sustentável)", "(Tourisme Durable)")
            .replace("(Biodiversidade)", "(Biodiversité)")
            .replace("(Património Local)", "(Patrimoine Local)")
            .replace("(Descarbonização)", "(Décarbonation)")
            .replace("(Crescimento)", "(Croissance Économique)")
            .replace("(Crescimento Económico)", "(Croissance Économique)")
            .replace("(Infraestrutura & Indústria)", "(Infrastructure & Industrie)")
            .replace("(Sustentabilidade)", "(Durabilité)")
            for s_it in sdgs
        ]

    strat_lbl = trilingue(lang, c_prof["strategy"], c_prof["strategy_en"], c_prof.get("strategy_fr", c_prof["strategy_en"]))
    ppp_lbl = trilingue(lang, c_prof["ppp_law"], c_prof["ppp_law_en"], c_prof.get("ppp_law_fr", c_prof["ppp_law_en"]))
    c_name = trilingue(lang, c_prof["name"], c_prof["name_en"], c_prof.get("name_fr", c_prof["name_en"]))
    labor_lbl = trilingue(lang, c_prof["labor_pt"], c_prof["labor_en"], c_prof.get("labor_fr", c_prof["labor_en"]))

    if lang == "en":
        pestel = [
            ("Political (P)", f"Institutional stability and government priority under {strat_lbl}. Regulatory risk mitigated by official sector framework."),
            ("Economic (E)", f"GDP: {c_prof['gdp']} · Inflation: {c_prof['inflation']} · FX regime: {c_prof['fx_env']}."),
            ("Social (S)", f"Creation of {total_jobs} total jobs, inclusion ({women_pct:.0f}% women, {youth_pct:.0f}% youth) and local skills transfer."),
            ("Technological (T)", "Deployment of modern energy-efficient equipment, digital traceability and preventive maintenance."),
            ("Environmental (E)", f"IFC PS1–PS8 compliance, estimated footprint of {_f(esg_d.get('co2_tons_year'), 180):,.0f} tCO2/year and water/waste stewardship."),
            ("Legal (L)", f"Supervised under {c_prof['regulator']}; contracts and fiscal regime verified."),
        ]
        institutional_gov = [
            ("Organizational Structure", f"General Assembly, Board of Directors ({int(_f(gov_d.get('directors_count'), 3))} directors) and Executive Management across technical & finance functions."),
            ("Governance Framework", "Clear separation between ownership, executive management and internal audit aligned with OECD / King IV / IFC principles."),
            ("Compliance & Regulation", f"Full KYC/AML, social security ({c_prof['labor_en']}), tax filings and regulatory reporting to {c_prof['regulator']}."),
            ("Audit", "Annual independent statutory financial audit + annual technical/ESMS audit for lenders and DFIs."),
            ("Internal Control", "20 automated Single Source of Truth (SSoT) controls reconciling CAPEX, P/L, Balance Sheet and Cash Flows with segregation of duties."),
            ("Anti-Corruption Policy", "Zero tolerance (ISO 37001 / African Union Convention), confidential whistleblower channel and related-party register."),
        ]
        legal_reg = [
            ("Licenses & Permits", "Commercial/industrial sector license, operating permits and valid tax clearance certificates."),
            ("Environmental Approvals", "Environmental License / EIA clearance and land/water usage authorizations."),
            ("Regulators", c_prof["regulator"]),
            ("Core Contracts", "EPC Turnkey Contract, B2B Off-take / PPA, O & M SLA and Shareholders' Agreement."),
            ("PPPs & Concessions", ppp_lbl if ("ppp" in promoter_type or "public" in promoter_type) else "Applicable if structured as public concession; full private-law regime."),
            ("Taxation & Incentives", f"Corporate income tax ({tax_pct:.1f}%), VAT/indirect taxes and Investment Agency incentives ({c_prof['investment_agency']})."),
        ]
        financing_instruments = [
            ("Sponsor Equity", f"{round((equity_amt / i0) * 100, 1) if i0 > 0 else 100.0:.1f}% ({equity_amt:,.2f})", "Capital contributed by sponsors and private co-investors / PE funds."),
            ("Senior Bank Debt", f"{round((debt_amt / i0) * 100, 1) if i0 > 0 else 0.0:.1f}% ({debt_amt:,.2f})", f"Tenor {term_y}Y at {kd_pct:.2f}%/yr · Min DSCR {float(dscr_min):.2f}x" if dscr_min is not None else f"Zero bank debt contracted (Est. Debt Capacity: {adv_metrics['debt_capacity']:,.2f})."),
            ("Public Grants / VGF", f"{vgf_amt:,.2f}" if vgf_amt > 0 else "Eligible / Not Applied", "Viability Gap Funding or public capital grant supporting economic viability."),
            ("Blended Finance (DFIs)", "Concessional Layer (First-Loss / Guarantees)", "Risk-mitigation tranche mobilizing commercial capital (AfDB, IFC, DBSA, BDA, FADA)."),
            ("Green Finance", f"{_f(esg_d.get('renewable_energy_pct'), 25):.0f}% clean component", "Eligible for Green Bonds / climate credit lines tied to tCO2 abatement & water efficiency."),
            ("Impact Investing", f"{total_jobs} jobs · BCR {bcr:.2f}x", "Verifiable gender, youth employment and community outcomes (IRIS+ / GIIN)."),
        ]
        risk_9 = [
            ("1. Technical Risk", "Medium", "High", "Detailed front-end engineering, EPC performance bonds and independent commissioning.", "Controlled"),
            ("2. Financial Risk", "Medium", "High", f"6-month DSRA liquidity buffer, covenant monitoring and NPV cushion ({vpl:,.0f}).", "Monitored"),
            ("3. Operational Risk", "Low", "Medium", "Continuous technical training, sector KPI tracking and preventive O & M schedule.", "Controlled"),
            ("4. Legal Risk", "Low", "Medium", "Land title due diligence, pre-disbursement licensing and international arbitration clauses.", "Low"),
            ("5. Environmental Risk", "Low", "Medium", "IFC PS1–PS8 ESMS management system, water efficiency and emissions control.", "Compliant"),
            ("6. Political / Regulatory", "Low", "High", f"Alignment with {strat_lbl}, bilateral investment treaties and MIGA cover.", "Mitigated"),
            ("7. FX Currency Risk", "Medium", "High", f"Import substitution ({_f(eco.get('import_subst_ratio_pct'), 0):.0f}%) and partial hard-currency revenue indexing.", "Mitigated"),
            ("8. Credit Risk", "Low", "Medium", f"Min DSCR {float(dscr_min):.2f}x and LLCR {adv_metrics['llcr']}x ensure robust debt service coverage." if dscr_min else "Low leverage with strong balance-sheet asset coverage.", "Bankable"),
            ("9. Market Risk", "Medium", "High", "Pre-signed off-take contracts, commercial diversification and competitive unit pricing.", "Controlled"),
        ]
        social_impact = [
            ("Direct & Indirect Beneficiaries", f"{total_jobs} direct/indirect workers and ~{total_jobs * 5} household dependents.", "Direct household income creation and poverty reduction."),
            ("Economic Inclusion", f"Local SME supply-chain integration ({_f(eco.get('local_capex_pct'), 55):.0f}% local content).", "Strengthening domestic industrial & supplier ecosystem."),
            ("Gender Equality", f"{women_pct:.0f}% female participation target across workforce and management.", "Aligned with SADC & AfDB Gender Policy."),
            ("Youth Employment", f"{youth_pct:.0f}% youth workforce with structured apprenticeships & skills transfer.", "Addressing structural youth unemployment."),
            ("Local Communities", "Community engagement, road/industrial safety and CSR initiatives (IFC PS4/PS7).", "Strengthened social license to operate."),
            ("Human Capital Development", "Annual technical training, HSE protocols and vocational certification.", "Permanent uplift in workforce productivity."),
        ]
        donor_cooperation = [
            ("Measurable Impact", f"Cumulative VAB {eco.get('vab_total', 0.0):,.0f}, Economic BCR {bcr:.2f}x & {total_jobs} jobs.", "Socioeconomic return above AfDB / World Bank hurdle rates."),
            ("Post-Support Sustainability", f"{ebitda_margin:.1f}% EBITDA margin ensures full self-sustainability without subsidies.", "Financially self-sustaining post commissioning."),
            ("Scalability", "Modular capacity expansion architecture for Phases II/III.", "Phased scaling funded by operating cash generation."),
            ("SADC Replicability", f"Structured blueprint replicable across 16 SADC member states ({c_name} anchor).", "Transferable across regional investment agencies & DFIs."),
            ("Social Transformation", f"Direct contribution to {', '.join(sdgs[:3])} and AU Agenda 2063.", "Structural value-chain upgrading."),
        ]
    elif lang == "fr":
        pestel = [
            ("Politique (P)", f"Stabilité institutionnelle et priorité gouvernementale sous {strat_lbl}. Risque atténué par le cadre sectoriel officiel."),
            ("Économique (E)", f"PIB : {c_prof['gdp']} · Inflation : {c_prof['inflation']} · Régime de change : {c_prof['fx_env']}."),
            ("Social (S)", f"Création de {total_jobs} emplois totaux, inclusion ({women_pct:.0f}% femmes, {youth_pct:.0f}% jeunes) et transfert de compétences locales."),
            ("Technologique (T)", "Déploiement d'équipements modernes à haute efficacité énergétique, traçabilité numérique et maintenance préventive."),
            ("Environnemental (E)", f"Conformité SFI PS1–PS8, empreinte estimée à {_f(esg_d.get('co2_tons_year'), 180):,.0f} tCO2/an et gestion durable de l'eau/déchets."),
            ("Légal (L)", f"Supervision sous {c_prof['regulator']} ; contrats et régime fiscal vérifiés."),
        ]
        institutional_gov = [
            ("Structure Organisationnelle", f"Assemblée Générale, Conseil d'Administration ({int(_f(gov_d.get('directors_count'), 3))} membres) et Direction Exécutive couvrant technique & finance."),
            ("Cadre de Gouvernance", "Séparation claire entre actionnariat, direction exécutive et audit interne selon les principes OCDE / King IV / SFI."),
            ("Conformité & Réglementation", f"Conformité intégrale KYC/LAB, sécurité sociale ({labor_lbl}), déclarations fiscales et reporting auprès de {c_prof['regulator']}."),
            ("Audit", "Audit financier légal annuel indépendant + audit technique/SGES annuel pour prêteurs et IFD."),
            ("Contrôle Interne", "20 contrôles automatisés Single Source of Truth (SSoT) réconciliant CAPEX, Compte de Résultat, Bilan et Flux avec séparation des tâches."),
            ("Politique Anti-Corruption", "Tolérance zéro (ISO 37001 / Convention Union Africaine), canal d'alerte confidentiel et registre des parties liées."),
        ]
        legal_reg = [
            ("Licences & Autorisations", "Licence commerciale/industrielle sectorielle, autorisations d'exploitation et attestation de régularité fiscale."),
            ("Agréments Environnementaux", "Certificat de conformité environnementale / EIES et autorisations d'usage foncier et hydrique."),
            ("Autorités de Régulation", c_prof["regulator"]),
            ("Contrats Clés", "Contrat EPC clé en main, contrat d'achat B2B / PPA, SLA d'exploitation-maintenance et pacte d'actionnaires."),
            ("PPP & Concessions", ppp_lbl if ("ppp" in promoter_type or "public" in promoter_type) else "Applicable si structuré en concession publique ; régime de droit privé complet."),
            ("Fiscalité & Incitations", f"Impôt sur les sociétés ({tax_pct:.1f}%), TVA/taxes indirectes et incitations via {c_prof['investment_agency']}."),
        ]
        financing_instruments = [
            ("Fonds Propres Promoteurs", f"{round((equity_amt / i0) * 100, 1) if i0 > 0 else 100.0:.1f}% ({equity_amt:,.2f})", "Capital apporté par les promoteurs et co-investisseurs privés / fonds de Private Equity."),
            ("Dette Bancaire Senior", f"{round((debt_amt / i0) * 100, 1) if i0 > 0 else 0.0:.1f}% ({debt_amt:,.2f})", f"Maturité {term_y} ans à {kd_pct:.2f}%/an · DSCR min. {float(dscr_min):.2f}x" if dscr_min is not None else f"Aucune dette bancaire contractée (Capacité estimée : {adv_metrics['debt_capacity']:,.2f})."),
            ("Subventions / VGF Public", f"{vgf_amt:,.2f}" if vgf_amt > 0 else "Éligible / Non appliqué", "Fonds de viabilité (VGF) ou subvention publique en capital soutenant l'intérêt général."),
            ("Finance Mixte (IFD)", "Tranche Concessionnelle (First-Loss / Garanties)", "Mécanisme d'atténuation des risques mobilisant le capital commercial (BAD, SFI, DBSA, BDA, FADA)."),
            ("Finance Verte", f"{_f(esg_d.get('renewable_energy_pct'), 25):.0f}% composante propre", "Éligible aux Obligations Vertes / lignes climatiques liées à la réduction de tCO2 et à l'efficience hydrique."),
            ("Investissement d'Impact", f"{total_jobs} emplois · BCR {bcr:.2f}x", "Résultats vérifiables en matière de genre, emploi des jeunes et communautés (IRIS+ / GIIN)."),
        ]
        risk_9 = [
            ("1. Risque Technique", "Moyen", "Élevé", "Ingénierie détaillée préalable, garanties de performance EPC et mise en service indépendante.", "Maîtrisé"),
            ("2. Risque Financier", "Moyen", "Élevé", f"Réserve de liquidité DSRA de 6 mois, suivi des covenants et coussin de VAN ({vpl:,.0f}).", "Surveillé"),
            ("3. Risque Opérationnel", "Faible", "Moyen", "Formation technique continue, suivi des KPI sectoriels et plan de maintenance préventive.", "Maîtrisé"),
            ("4. Risque Juridique", "Faible", "Moyen", "Due diligence foncière, licences préalables au décaissement et clauses d'arbitrage international.", "Faible"),
            ("5. Risque Environnemental", "Faible", "Moyen", "Système SGES aligné sur SFI PS1–PS8, gestion de l'eau et maîtrise des émissions.", "Conforme"),
            ("6. Risque Politique / Réglementaire", "Faible", "Élevé", f"Alignement avec {strat_lbl}, traités bilatéraux d'investissement et garantie MIGA.", "Atténué"),
            ("7. Risque de Change (FX)", "Moyen", "Élevé", f"Substitution aux importations ({_f(eco.get('import_subst_ratio_pct'), 0):.0f}%) et indexation partielle des revenus en devises.", "Atténué"),
            ("8. Risque de Crédit", "Faible", "Moyen", f"DSCR min. {float(dscr_min):.2f}x et LLCR {adv_metrics['llcr']}x garantissant une couverture solide de la dette." if dscr_min else "Faible levier avec forte couverture patrimoniale au bilan.", "Bancable"),
            ("9. Risque de Marché", "Moyen", "Élevé", "Contrats d'achat pré-signés, diversification commerciale et tarification unitaire compétitive.", "Maîtrisé"),
        ]
        social_impact = [
            ("Bénéficiaires Directs & Indirects", f"{total_jobs} travailleurs directs/indirects et ~{total_jobs * 5} personnes à charge.", "Création directe de revenus familiaux et réduction de la pauvreté."),
            ("Inclusion Économique", f"Intégration des PME locales dans la chaîne d'approvisionnement ({_f(eco.get('local_capex_pct'), 55):.0f}% contenu local).", "Renforcement du tissu industriel et des fournisseurs nationaux."),
            ("Égalité des Genres", f"Objectif de {women_pct:.0f}% de participation féminine dans les effectifs et l'encadrement.", "Aligné sur la politique genre de la SADC et de la BAD."),
            ("Emploi des Jeunes", f"{youth_pct:.0f}% de main-d'œuvre jeune avec programmes d'apprentissage et transfert de compétences.", "Lutte contre le chômage structurel des jeunes."),
            ("Communautés Locales", "Engagement communautaire, sécurité routière/industrielle et initiatives RSE (SFI PS4/PS7).", "Licence sociale d'exploitation renforcée."),
            ("Développement du Capital Humain", "Formation technique annuelle, protocoles HSE et certification professionnelle.", "Hausse durable de la productivité de la main-d'œuvre."),
        ]
        donor_cooperation = [
            ("Impact Mesurable", f"VAB cumulée {eco.get('vab_total', 0.0):,.0f}, BCR économique {bcr:.2f}x et {total_jobs} emplois.", "Rendement socio-économique supérieur aux seuils BAD / Banque Mondiale."),
            ("Durabilité Post-Appui", f"Marge EBITDA de {ebitda_margin:.1f}% assurant l'autonomie financière sans subventions récurrentes.", "Autonomie financière après la mise en service."),
            ("Évolutivité (Scalabilité)", "Architecture modulaire d'extension de capacité pour les Phases II/III.", "Croissance phasée financée par les flux opérationnels."),
            ("Réplicabilité SADC", f"Modèle structuré réplicable dans les 16 États membres de la SADC ({c_name} comme ancre).", "Transférable entre agences de promotion des investissements et IFD."),
            ("Transformation Sociale", f"Contribution directe à {', '.join(sdgs[:3])} et à l'Agenda 2063 de l'UA.", "Montée en gamme structurelle de la chaîne de valeur."),
        ]
    else:
        pestel = [
            ("Político (P)", f"Estabilidade institucional e prioridade governamental sob {strat_lbl}. Risco mitigado por enquadramento sectorial oficial."),
            ("Económico (E)", f"PIB: {c_prof['gdp']} · Inflação: {c_prof['inflation']} · Ambiente cambial: {c_prof['fx_env']}."),
            ("Social (S)", f"Geração de {total_jobs} empregos totais, inclusão ({women_pct:.0f}% mulheres, {youth_pct:.0f}% jovens) e capacitação local."),
            ("Tecnológico (T)", "Adopção de equipamentos modernos com eficiência energética, rastreabilidade digital e manutenção preventiva."),
            ("Ambiental (A)", f"Conformidade IFC PS1–PS8, pegada estimada de {_f(esg_d.get('co2_tons_year'), 180):,.0f} tCO2/ano e gestão hídrica/resíduos."),
            ("Legal (L)", f"Regulação sob {c_prof['regulator']}; enquadramento contratual e fiscal auditado."),
        ]
        institutional_gov = [
            ("Estrutura Organizacional", f"Assembleia Geral, Conselho de Administração ({int(_f(gov_d.get('directors_count'), 3))} membros) e Direcção Executiva por área técnica/financeira."),
            ("Governance Framework", "Separação clara entre propriedade, gestão executiva e fiscalização em linha com princípios OCDE / King IV / IFC."),
            ("Compliance & Regulação", f"Cumprimento integral de KYC/AML, segurança social ({c_prof['labor_pt']}), normas fiscais e obrigações de reporte perante {c_prof['regulator']}."),
            ("Auditoria", "Auditoria financeira anual independente + Auditoria técnica/ESMS anual para financiadores e cooperantes."),
            ("Controlo Interno", "20 controlos automáticos Single Source of Truth (reconciliação CAPEX-DRE-Balanço-Fluxos) e segregação de funções."),
            ("Política Anti-Corrupção", "Tolerância zero (ISO 37001 / Convenção UA), canal de denúncia confidencial e registo de partes relacionadas."),
        ]
        legal_reg = [
            ("Licenças & Alvarás", "Alvará comercial/industrial sectorial, licença de operação técnica e certidão fiscal regularizada."),
            ("Autorizações Ambientais", "Licença Ambiental / Estudo de Impacto Ambiental (EIA) e autorização de uso de solo/água."),
            ("Entidades Reguladoras", c_prof["regulator"]),
            ("Contratos Críticos", "Contratos EPC / Chave-na-Mão, Off-take B2B / PPA, SLA de manutenção e Acordo Parassocial."),
            ("PPPs & Concessões", ppp_lbl if ("ppp" in promoter_type or "public" in promoter_type) else "Aplicável se estruturado em concessão pública; regime privado pleno."),
            ("Fiscalidade & Incentivos", f"Imposto sobre o rendimento ({tax_pct:.1f}%), IVA/Impostos indirectos e benefícios via {c_prof['investment_agency']}."),
        ]
        financing_instruments = [
            ("Capital Próprio (Equity)", f"{round((equity_amt / i0) * 100, 1) if i0 > 0 else 100.0:.1f}% ({equity_amt:,.2f})", "Aporte de accionistas promotores e co-investidores privados / fundos PE."),
            ("Dívida Bancária Sénior", f"{round((debt_amt / i0) * 100, 1) if i0 > 0 else 0.0:.1f}% ({debt_amt:,.2f})", f"Prazo {term_y} anos a {kd_pct:.2f}%/ano · DSCR mín. {float(dscr_min):.2f}x" if dscr_min is not None else f"Sem dívida bancária contratada (Capacidade estimada: {adv_metrics['debt_capacity']:,.2f})."),
            ("Subvenções / VGF Público", f"{vgf_amt:,.2f}" if vgf_amt > 0 else "Elegível / Não aplicado", "Viability Gap Funding ou subvenção a fundo perdido para componente de interesse público."),
            ("Blended Finance (DFIs)", "Camada concessional (First-Loss / Garantias)", "Redução do risco para mobilizar capital comercial (AfDB, IFC, DBSA, BDA, FADA)."),
            ("Green Finance", f"{_f(esg_d.get('renewable_energy_pct'), 25):.0f}% componente sustentável", "Elegível para linhas verdes / Green Bonds mediante metas de redução de tCO2 e eficiência hídrica."),
            ("Impact Investing", f"{total_jobs} empregos · BCR {bcr:.2f}x", "Métricas verificáveis de género, juventude e desenvolvimento comunitário (IRIS+ / GIIN)."),
        ]
        risk_9 = [
            ("1. Risco Técnico", "Média", "Alto", "Engenharia detalhada pré-obra, contratos EPC com garantias de desempenho e comissionamento independente.", "Controlado"),
            ("2. Risco Financeiro", "Média", "Alto", f"Reserva DSRA (6 meses), controlo de liquidez e margem de VPL ({vpl:,.0f}).", "Monitorizado"),
            ("3. Risco Operacional", "Baixa", "Médio", "Formação técnica contínua, KPIs de produtividade sectorial e manutenção preventiva.", "Controlado"),
            ("4. Risco Jurídico", "Baixa", "Médio", "Due diligence fundiária, licenciamento integral pré-desembolso e cláusulas arbitrais.", "Baixo"),
            ("5. Risco Ambiental", "Baixa", "Médio", "Sistema ESMS alinhado ao IFC PS1–PS8, gestão hídrica e eficiência energética.", "Conforme"),
            ("6. Risco Político / Regulatório", "Baixa", "Alto", f"Alinhamento com {strat_lbl} e protecção de acordos bilaterais/garantias MIGA.", "Mitigado"),
            ("7. Risco Cambial (FX)", "Média", "Alto", f"Substituição de importações ({_f(eco.get('import_subst_ratio_pct'), 0):.0f}%) e indexação parcial de receitas a divisas.", "Mitigado"),
            ("8. Risco de Crédito", "Baixa", "Médio", f"DSCR mín. {float(dscr_min):.2f}x e LLCR {adv_metrics['llcr']}x asseguram cobertura robusta." if dscr_min else "Baixo endividamento e elevada cobertura patrimonial.", "Bancável"),
            ("9. Risco de Mercado", "Média", "Alto", "Contratos off-take antecipados, diversificação comercial e política de preços competitiva.", "Controlado"),
        ]
        social_impact = [
            ("Beneficiários Directos & Indirectos", f"{total_jobs} trabalhadores directos/indirectos e ~{total_jobs * 5} dependentes familiares.", "Impacto directo no rendimento familiar e redução da pobreza."),
            ("Inclusão Económica", f"Integração de PMEs locais na cadeia de fornecimento ({_f(eco.get('local_capex_pct'), 55):.0f}% conteúdo local).", "Fomento da rede empresarial doméstica."),
            ("Igualdade de Género", f"{women_pct:.0f}% de participação feminina meta na força de trabalho e gestão.", "Alinhado à Política de Género da SADC e AfDB."),
            ("Emprego Jovem", f"{youth_pct:.0f}% de jovens capacitados com programas de estágio e transferência tecnológica.", "Combate ao desemprego jovem estrutural."),
            ("Comunidades Locais", "Programas de responsabilidade social, segurança rodoviária/comunitária (IFC PS4/PS7).", "Licença social para operar fortalecida."),
            ("Desenvolvimento Humano", "Plano anual de formação técnica, HSE e certificação profissional.", "Elevação permanente da produtividade do capital humano."),
        ]
        donor_cooperation = [
            ("Impacto Mensurável", f"VAB acumulado de {eco.get('vab_total', 0.0):,.0f}, BCR Económico de {bcr:.2f}x e {total_jobs} empregos.", "Retorno económico-social acima do limiar AfDB/Banco Mundial."),
            ("Sustentabilidade Pós-Apoio", f"Margem EBITDA operacional de {ebitda_margin:.1f}% assegura autonomia sem subsídios recorrentes.", "Auto-sustentação após fase de implantação."),
            ("Escalabilidade", "Arquitectura modular replicável para fases II/III com ganhos de escala.", "Expansão faseada suportada por fluxos gerados."),
            ("Replicabilidade SADC", f"Modelo estruturado para replicação transfronteiriça nos 16 países da SADC ({c_name} como âncora).", "Transferível entre agências de investimento e DFIs."),
            ("Transformação Social", f"Contribuição directa para {', '.join(sdgs[:3])} e Agenda 2063 da União Africana.", "Mudança estrutural na cadeia de valor."),
        ]

    chapters_active = (
        VUIFF_22_CHAPTERS_EN
        if lang == "en"
        else (VUIFF_22_CHAPTERS_FR if lang == "fr" else VUIFF_22_CHAPTERS)
    )
    return {
        "framework": {
            "name": VUIFF_NAME,
            "version": VUIFF_VERSION,
            "motto": trilingue(lang, VUIFF_MOTTO, VUIFF_MOTTO_EN, VUIFF_MOTTO_FR),
            "chapters_count": len(chapters_active),
            "chapters": chapters_active,
        },
        "banking": {
            "dscr_avg": round(_f(dscr_avg), 2) if dscr_avg is not None else None,
            "dscr_min": round(_f(dscr_min), 2) if dscr_min is not None else None,
            "llcr": adv_metrics["llcr"],
            "icr_avg": adv_metrics["icr_avg"],
            "icr_min": adv_metrics["icr_min"],
            "debt_capacity": adv_metrics["debt_capacity"],
            "collateral_coverage": adv_metrics["collateral_coverage"],
        },
        "investment": {
            "vpl": round(vpl, 2),
            "tir": round(tir_f, 2) if tir is not None else None,
            "mirr": adv_metrics["mirr"],
            "pi": round(_f(s.get("pi"), 0.0), 2) if s.get("pi") is not None else None,
            "payback_years": s.get("payback_years"),
            "payback_discounted_years": pb_disc,
            "eva_avg": adv_metrics["eva_avg"],
            "ebitda_total": adv_metrics["ebitda_total"],
            "fcf_total": adv_metrics["fcf_total"],
        },
        "strategic_alignment": {
            "country_name": c_name,
            "gdp": c_prof["gdp"],
            "inflation": c_prof["inflation"],
            "fx_env": c_prof["fx_env"],
            "national_strategy": strat_lbl,
            "country_profile": c_prof,
            "agenda_2063": trilingue(
                lang,
                "Aspiração 1 (África Próspera) · Aspiração 4 (Paz & Estabilidade) · Aspiração 6 (Desenvolvimento Centrado nas Pessoas)",
                "Aspiration 1 (Prosperous Africa) · Aspiration 4 (Peace & Security) · Aspiration 6 (People-Driven Development)",
                "Aspiration 1 (Afrique Prospère) · Aspiration 4 (Paix & Sécurité) · Aspiration 6 (Développement Centré sur les Populations)",
            ),
            "sadc_alignment": trilingue(
                lang,
                "Protocolo SADC de Finanças e Investimento (FIP) & Estratégia de Industrialização SADC (2015–2063)",
                "SADC Finance & Investment Protocol (FIP) & SADC Industrialization Strategy (2015–2063)",
                "Protocole SADC sur la Finance et l'Investissement (FIP) & Stratégie d'Industrialisation SADC (2015–2063)",
            ),
            "sdgs": sdgs,
        },
        "pestel": pestel,
        "institutional_governance": institutional_gov,
        "legal_regulatory": legal_reg,
        "financing_instruments": financing_instruments,
        "risk_9_dimensions": risk_9,
        "sensitivity_7_vars": sensitivity_rows,
        "scenarios_4": scenarios_4,
        "monte_carlo_summary": {
            "prob_npv_positive_pct": round(mc_prob_pos, 1),
            "prob_npv_negative_pct": mc_prob_neg,
            "irr_min_p5_pct": round(mc_irr_min, 2),
        },
        "social_impact": social_impact,
        "donor_cooperation": donor_cooperation,
        "funds": eq,
        "vuiff_index": {
            "overall_score": overall_score,
            "rating": rating,
            "decision": decision,
            "pillars": pillar_rows,
            "conditions": conditions,
            "next_steps": next_steps,
        },
    }
