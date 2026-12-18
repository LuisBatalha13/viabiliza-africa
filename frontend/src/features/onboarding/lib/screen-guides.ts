import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";

export interface ScreenGuideLocaleContent {
  title: string;
  subtitle: string;
  highlights: [string, string, string];
  steps: [string, string, string];
}

export interface ScreenGuideDefinition {
  id: string;
  match: (pathname: string) => boolean;
  priority: number;
  pt: ScreenGuideLocaleContent;
  en: ScreenGuideLocaleContent;
  fr: ScreenGuideLocaleContent;
}

export interface GlossaryEntry {
  term: string;
  pt: string;
  en: string;
  fr: string;
}

export const VIABILIZA_GLOSSARY: GlossaryEntry[] = [
  {
    term: "VAL / NPV",
    pt: "Valor Actual Líquido: soma dos cash flows futuros descontados ao WACC menos o CAPEX inicial. VAL > 0 indica criação de valor.",
    en: "Net Present Value: sum of future cash flows discounted at WACC minus initial CAPEX. NPV > 0 indicates value creation.",
    fr: "Valeur Actuelle Nette : somme des flux de trésorerie actualisés au CMPC moins le CAPEX initial. VAN > 0 crée de la valeur.",
  },
  {
    term: "TIR / IRR",
    pt: "Taxa Interna de Retorno: taxa que anula o VAL. Projectos bancáveis requerem TIR confortavelmente acima do WACC.",
    en: "Internal Rate of Return: discount rate setting NPV to zero. Bankable projects require IRR well above WACC.",
    fr: "Taux de Rentabilité Interne : taux annulant la VAN. Les projets bancables exigent un TRI nettement supérieur au CMPC.",
  },
  {
    term: "DSCR",
    pt: "Debt Service Coverage Ratio: relação entre EBITDA / cash flow operacional e o serviço anual da dívida. Bancos exigem >= 1,25x.",
    en: "Debt Service Coverage Ratio: operating cash flow divided by annual debt service. Banks normally require >= 1.25x.",
    fr: "Ratio de Couverture du Service de la Dette : flux opérationnel divisé par le service annuel de la dette (seuil bancaire >= 1,25x).",
  },
  {
    term: "EAC / WBS",
    pt: "Estrutura Analítica de Custos (Work Breakdown Structure): codifica investimentos (CAP-xxxx), operação (OPE-xxxx) e produtos (PRD-xxxx).",
    en: "Work Breakdown Structure: standardized coding for CAPEX (CAP-xxxx), OPEX (OPE-xxxx), and revenue lines (PRD-xxxx).",
    fr: "Structure de Découpage (WBS) : codification normalisée pour le CAPEX (CAP-xxxx), l'OPEX (OPE-xxxx) et les produits (PRD-xxxx).",
  },
  {
    term: "CPI & SPI (EVM)",
    pt: "Earned Value Management no InvestControl 360: CPI < 1 indica derrapagem de custos; SPI < 1 indica atraso de cronograma.",
    en: "Earned Value Management in InvestControl 360: CPI < 1 signals cost overrun; SPI < 1 signals schedule delay.",
    fr: "Gestion de la Valeur Acquise (InvestControl 360) : IPC < 1 indique un dépassement des coûts ; IPD < 1 un retard de calendrier.",
  },
  {
    term: "V-MICO / ICP / Numbeo",
    pt: "Observatório Africano de Custos: cruza preços reais de facturas ERP com benchmarks ICP (Banco Mundial) e Numbeo em 29 países.",
    en: "African Cost Observatory: cross-checks real ERP invoice prices with World Bank ICP and Numbeo benchmarks across 29 countries.",
    fr: "Observatoire Africain des Coûts : croise les prix réels ERP avec les indices PCI (Banque Mondiale) et Numbeo sur 29 pays.",
  },
];

export const SCREEN_GUIDES: ScreenGuideDefinition[] = [
  {
    id: "dashboard",
    priority: 10,
    match: (p) => p === "/dashboard",
    pt: {
      title: "Painel Executivo COMFAR / ViabilizA+",
      subtitle: "Visão consolidada do portfólio de estudos, indicadores macro e acessos rápidos em 29 países africanos.",
      highlights: [
        "Portfólio de estudos activos, KPIs financeiros (VAL, TIR, Payback) e estado de bancabilidade.",
        "Troca rápida de tema visual, moeda de apresentação (AOA, USD, ZAR, EUR…) e idioma (PT/EN/FR).",
        "Atalhos directos para criar estudo, abrir Geo-Intelligence, InvestControl 360 e Observatório.",
      ],
      steps: [
        "Clique em '+ Novo projecto' para lançar um estudo do zero ou em modo Expansão.",
        "Seleccione qualquer projecto listado para aceder à ingestão, análise WBS e relatórios.",
        "Use a barra lateral esquerda ou os módulos do Ecossistema para cruzar dados regionais.",
      ],
    },
    en: {
      title: "Executive COMFAR / ViabilizA+ Workspace",
      subtitle: "Consolidated view of feasibility studies, macro KPIs, and shortcuts across 29 African markets.",
      highlights: [
        "Active feasibility portfolio, bankability metrics (NPV, IRR, Payback), and execution status.",
        "Instant switcher for visual theme, reporting currency (AOA, USD, ZAR, EUR…), and language.",
        "One-click launch into Geo-Intelligence, InvestControl 360, and Price Observatory.",
      ],
      steps: [
        "Click '+ New project' to start a greenfield study or an existing business Expansion study.",
        "Open any study card to access traceable ingestion, WBS analysis, and bankable reports.",
        "Navigate the left sidebar to explore Ecosystem & Markets intelligence modules.",
      ],
    },
    fr: {
      title: "Tableau de Bord Exécutif ViabilizA+",
      subtitle: "Vue consolidée de vos études de faisabilité, indicateurs macro et raccourcis sur 29 pays africains.",
      highlights: [
        "Portefeuille d'études actives, indicateurs de bancabilité (VAN, TRI, Payback) et alertes.",
        "Changement instantané de thème visuel, de devise (AOA, USD, XOF, EUR…) et de langue.",
        "Accès direct à Geo-Intelligence, InvestControl 360 et l'Observatoire des Prix V-MICO.",
      ],
      steps: [
        "Cliquez sur '+ Nouveau projet' pour démarrer une création ou une étude d'Expansion.",
        "Ouvrez une étude existante pour l'ingestion traçable, l'analyse WBS et les rapports PDF.",
        "Utilisez la barre latérale pour explorer les modules Écosystème & Marchés.",
      ],
    },
  },
  {
    id: "projects-new",
    priority: 30,
    match: (p) => p === "/projects/new",
    pt: {
      title: "Assistente de Novo Estudo & Expansão",
      subtitle: "Configure o país africano, sector (Primário a Quaternário), horizonte e natureza do investimento.",
      highlights: [
        "Blueprints sectoriais dedicados com fontes de receita, CAPEX e OPEX específicos (incluindo Fintech e Agroindústria).",
        "Modo Expansão / Brownfield para empresas já em operação com balanço e receitas históricas.",
        "Parâmetros macroeconómicos e fiscais automáticos por país da SADC e mercados estratégicos.",
      ],
      steps: [
        "Escolha o país de implantação, a moeda base do estudo e o sector económico exacto.",
        "Indique se se trata de Projecto Novo (Greenfield) ou Expansão de empresa existente.",
        "Guarde para abrir a sala de trabalho completa e inventariar o WBS / CAPEX / OPEX.",
      ],
    },
    en: {
      title: "New Feasibility & Expansion Wizard",
      subtitle: "Configure African country, sector blueprint (Primary to Quaternary), horizon, and capital structure.",
      highlights: [
        "Dedicated sector blueprints with granular revenue streams, CAPEX, and OPEX breakdowns.",
        "Expansion / Brownfield mode for operating companies importing historical performance.",
        "Automated macro, tax, and central-bank parameters across 29 SADC & African countries.",
      ],
      steps: [
        "Select deployment country, study base currency, and specific economic sector.",
        "Choose Greenfield or Existing Enterprise Expansion and fill core promoter details.",
        "Create the project to open the full workspace and populate the WBS cost ledger.",
      ],
    },
    fr: {
      title: "Assistant Nouvelle Étude & Expansion",
      subtitle: "Configurez le pays africain, le secteur (Primaire à Quaternaire), l'horizon et la nature du projet.",
      highlights: [
        "Modèles sectoriels dédiés avec revenus, CAPEX et OPEX détaillés (Fintech, Agro-industrie…).",
        "Mode Expansion pour entreprises en activité intégrant l'historique financier.",
        "Paramètres macroéconomiques et fiscaux automatiques sur 29 pays africains.",
      ],
      steps: [
        "Sélectionnez le pays, la devise du modèle et le secteur économique cible.",
        "Précisez s'il s'agit d'un projet Greenfield ou d'une Expansion d'entreprise.",
        "Validez pour accéder à l'espace complet d'ingestion et d'analyse WBS.",
      ],
    },
  },
  {
    id: "project-detail",
    priority: 25,
    match: (p) => p.startsWith("/projects/") && p !== "/projects/new",
    pt: {
      title: "Sala de Trabalho do Estudo de Viabilidade",
      subtitle: "Da inventariação analítica WBS à simulação Monte Carlo e relatórios bancáveis com capa personalizada.",
      highlights: [
        "Ingestão rastreável (Excel, APIs, Chat Inventariação CAPEX/OPEX/PRD com códigos EAC e precificação).",
        "Motor financeiro com 60+ KPIs, cenários, sensibilidade, VAL, TIR, DSCR e Valuation.",
        "Estúdio de Capas Premium multilingues (PT/EN/FR) por país + exportação PDF / DOCX / Excel.",
      ],
      steps: [
        "No separador 'Ingestão', importe folhas de cálculo ou gere a lista analítica CAP/OPE/PRD.",
        "Reveja 'Análise & Cenários' para validar fluxos de caixa, DSCR mínimo e ponto de equilíbrio.",
        "No separador 'Relatórios', escolha o modelo de capa do país e gere o PDF bancável.",
      ],
    },
    en: {
      title: "Feasibility Study Workbench",
      subtitle: "From WBS analytical cost inventory to Monte Carlo simulation and branded bankable reports.",
      highlights: [
        "Traceable ingestion (Excel, ERP APIs, and CAPEX/OPEX/PRD WBS Assistant with live market pricing).",
        "Financial engine computing 60+ KPIs, NPV, IRR, DSCR, sensitivity matrices, and Valuation.",
        "Premium multilingual Country Cover Studio + verifiable PDF, DOCX, and Excel exports.",
      ],
      steps: [
        "Open 'Ingestion' to import templates or generate the standardized CAP/OPE/PRD WBS schedule.",
        "Inspect 'Analysis & Scenarios' to validate cash flows, DSCR covenants, and break-even.",
        "Go to 'Reports' to pick your country cover template and download the verified PDF.",
      ],
    },
    fr: {
      title: "Espace de Travail de l'Étude",
      subtitle: "De l'inventaire analytique WBS à la simulation Monte Carlo et aux rapports bancables.",
      highlights: [
        "Ingestion traçable (Excel, APIs ERP et Assistant d'inventaire WBS CAPEX/OPEX/PRD).",
        "Moteur financier calculant 60+ KPIs, VAN, TRI, DSCR, sensibilité et valorisation.",
        "Studio de Couvertures Pays multilingues + exportation PDF, DOCX et Excel vérifiés.",
      ],
      steps: [
        "Dans 'Ingestion', importez vos données ou générez l'inventaire structuré CAP/OPE/PRD.",
        "Vérifiez 'Analyse & Scénarios' pour valider les flux de trésorerie et les ratios DSCR.",
        "Dans 'Rapports', choisissez le modèle de couverture et générez le PDF institutionnel.",
      ],
    },
  },
  {
    id: "projects-list",
    priority: 20,
    match: (p) => p === "/projects",
    pt: {
      title: "Portfólio de Projectos & Estudos",
      subtitle: "Organize, filtre por país ou sector e acompanhe a maturidade de cada estudo da sua organização.",
      highlights: [
        "Filtros por país (SADC + África), estado de revisão, categoria e sector económico.",
        "Indicadores instantâneos de viabilidade e partilha com equipa técnica ou instituições financiadoras.",
        "Acesso directo à duplicação de cenários ou emissão de relatórios verificados por QR.",
      ],
      steps: [
        "Use a barra de pesquisa para localizar rapidamente qualquer empresa promotora ou código.",
        "Clique no título do projecto para continuar a edição ou gerar novos relatórios.",
        "Consulte a equipa e clientes atribuídos na secção 'O Meu Escritório'.",
      ],
    },
    en: {
      title: "Projects & Feasibility Portfolio",
      subtitle: "Filter by country or sector and track maturity across every feasibility study.",
      highlights: [
        "Filters by African country, review stage, economic sector, and approval status.",
        "Instant bankability indicators and collaboration with analysts or financial institutions.",
        "Direct entry into scenario modeling and QR-verified institutional deliverables.",
      ],
      steps: [
        "Use search and country/sector filters to locate a study immediately.",
        "Click any study to resume data ingestion, financial modeling, or report export.",
        "Manage team assignments and client access in 'My Office'.",
      ],
    },
    fr: {
      title: "Portefeuille d'Études & Projets",
      subtitle: "Filtrez par pays ou secteur et suivez la maturité de chaque étude de faisabilité.",
      highlights: [
        "Filtres par pays africain, statut de revue et secteur économique.",
        "Indicateurs rapides de bancabilité et partage avec analystes ou bailleurs.",
        "Accès direct aux scénarios financiers et aux livrables vérifiés par QR.",
      ],
      steps: [
        "Utilisez la recherche pour retrouver rapidement un promoteur ou un projet.",
        "Cliquez sur une étude pour poursuivre l'ingestion ou l'exportation PDF.",
        "Gérez les affectations d'équipe dans 'Mon Bureau'.",
      ],
    },
  },
  {
    id: "escritorio",
    priority: 20,
    match: (p) => p === "/escritorio",
    pt: {
      title: "O Meu Escritório de Consultoria",
      subtitle: "Centralize colaboradores, técnicos, convites à equipa e atribuição exclusiva de projectos.",
      highlights: [
        "Gestão de membros da consultora com convites por e-mail e definição de perfis de acesso.",
        "Atribuição granular de projectos específicos para cada técnico acompanhar ou editar.",
        "Dados institucionais da consultora (logotipo, licença e contactos) reflectidos nas capas dos relatórios.",
      ],
      steps: [
        "Convide novos analistas ou técnicos na secção de Equipa.",
        "Associe cada projecto aos técnicos responsáveis para controlo de carteira.",
        "Actualize o perfil da consultora para personalizar automaticamente todas as capas PDF.",
      ],
    },
    en: {
      title: "My Advisory Office",
      subtitle: "Centralize team members, analyst invitations, and project-level permissions.",
      highlights: [
        "Invite consultants and technical analysts with role-based permissions.",
        "Assign specific feasibility projects to each team member.",
        "Office branding (logo, consultancy license, contacts) synced automatically to report covers.",
      ],
      steps: [
        "Invite analysts or collaborators under the Team section.",
        "Assign specific studies to responsible analysts for clean portfolio governance.",
        "Keep office contact and license details updated for official PDF cover footers.",
      ],
    },
    fr: {
      title: "Mon Bureau de Conseil",
      subtitle: "Centralisez collaborateurs, invitations d'analystes et affectation des études.",
      highlights: [
        "Gestion des membres avec invitations par e-mail et contrôle des rôles.",
        "Attribution ciblée des projets à chaque analyste technique.",
        "Identité du cabinet (logo, licence, contacts) synchronisée sur les couvertures PDF.",
      ],
      steps: [
        "Invitez de nouveaux analystes dans la section Équipe.",
        "Attribuez chaque projet aux analystes responsables.",
        "Mettez à jour la licence et les coordonnées du cabinet pour vos rapports.",
      ],
    },
  },
  {
    id: "geo",
    priority: 20,
    match: (p) => p.startsWith("/geo"),
    pt: {
      title: "Geo-Intelligence Pan-Africano & Corredores",
      subtitle: "Mapeamento georreferenciado em tempo real de projectos, energia, água, estradas e corredores logísticos.",
      highlights: [
        "Mapa interactivo com coordenadas reais dos projectos em toda a África (SADC + hubs continentais).",
        "Análise de proximidade a redes eléctricas, portos, fronteiras e corredores (Lobito, Walvis Bay, Nacala).",
        "Identificação de sinergias industriais entre projectos complementares na mesma zona.",
      ],
      steps: [
        "Filtre o mapa por país, corredor económico ou sector produtivo.",
        "Clique num marcador para ver distâncias reais a infraestruturas e indicadores do projecto.",
        "Use os clusters espaciais para planear novas indústrias complementares a 50–100 km.",
      ],
    },
    en: {
      title: "Pan-African Geo-Intelligence & Corridors",
      subtitle: "Real-time spatial mapping of projects, power, water, ports, and regional logistics corridors.",
      highlights: [
        "Interactive African map plotting real project coordinates across SADC and strategic hubs.",
        "Proximity intelligence to power grids, ports, and Lobito / Walvis Bay / Nacala corridors.",
        "Industrial synergy detection for complementary upstream/downstream investments.",
      ],
      steps: [
        "Filter the map by country, economic corridor, or industrial sector.",
        "Click any pin to inspect real infrastructure distances and study KPIs.",
        "Explore spatial clusters to site complementary factories 50–100 km from rail or power.",
      ],
    },
    fr: {
      title: "Geo-Intelligence Panafricaine & Corridors",
      subtitle: "Cartographie géoréférencée des projets, énergie, eau, ports et corridors logistiques régionaux.",
      highlights: [
        "Carte interactive des projets géolocalisés à travers la SADC et l'Afrique.",
        "Calcul des distances réelles aux réseaux électriques, ports et corridors (Lobito, Walvis Bay, Nacala).",
        "Identification des synergies industrielles complémentaires par zone géographique.",
      ],
      steps: [
        "Filtrez la carte par pays, corridor économique ou secteur.",
        "Cliquez sur un marqueur pour consulter les distances aux infrastructures.",
        "Repérez les pôles pour implanter des projets complémentaires à 50–100 km des axes.",
      ],
    },
  },
  {
    id: "investcontrol",
    priority: 20,
    match: (p) => p.startsWith("/investcontrol"),
    pt: {
      title: "InvestControl 360 — Terminal de Execução (PIPM)",
      subtitle: "Controlo pós-aprovação com Earned Value Management (PV, EV, AC, CPI, SPI), pedidos de alteração e covenants.",
      highlights: [
        "Linha de base (Baseline) vinculada directamente ao CAPEX e cronograma aprovado do estudo.",
        "Cálculo automático de CPI (custo) e SPI (prazo) em tempo real a partir dos registos de progresso.",
        "Monitorização de covenants bancários (DSCR, alavancagem) e fluxo de pedidos de alteração.",
      ],
      steps: [
        "Seleccione o projecto aprovado para carregar ou criar a linha de base de execução.",
        "Registe avanços físicos e custos realizados para actualizar automaticamente CPI e SPI.",
        "Acompanhe alertas de covenants e aprove alterações orçamentais antes de desvios críticos.",
      ],
    },
    en: {
      title: "InvestControl 360 — Execution Terminal (PIPM)",
      subtitle: "Post-approval implementation monitoring with Earned Value Management (CPI, SPI), change orders, and covenants.",
      highlights: [
        "Execution baseline locked directly to approved study CAPEX and schedule.",
        "Live CPI (Cost) and SPI (Schedule) tracking from periodic physical & financial logs.",
        "Banking covenant watchdog (DSCR, leverage) and formal change-request governance.",
      ],
      steps: [
        "Select an approved project to inspect or initialize its execution baseline.",
        "Log physical progress and actual spend to refresh EVM performance indices.",
        "Monitor covenant thresholds and log change requests for full auditability.",
      ],
    },
    fr: {
      title: "InvestControl 360 — Pilotage d'Exécution (PIPM)",
      subtitle: "Suivi post-approbation par Valeur Acquise (CPI, SPI), demandes de modification et covenants bancaires.",
      highlights: [
        "Référentiel d'exécution (Baseline) aligné sur le CAPEX et le planning approuvés.",
        "Calcul en temps réel des indices CPI (coût) et SPI (délai) selon l'avancement.",
        "Surveillance des covenants bancaires et traçabilité des avenants budgétaires.",
      ],
      steps: [
        "Sélectionnez le projet approuvé pour ouvrir son tableau d'exécution.",
        "Enregistrez l'avancement physique et financier pour actualiser CPI et SPI.",
        "Contrôlez les seuils de covenants et validez les demandes de modification.",
      ],
    },
  },
  {
    id: "mercados",
    priority: 20,
    match: (p) => p.startsWith("/mercados") || p.startsWith("/connect") || p.startsWith("/importacoes"),
    pt: {
      title: "Observatório V-MICO, Preços & Integrações",
      subtitle: "Cruze preços de facturas reais ERP/Contabiliza com ICP (Banco Mundial), Numbeo e fluxos de importação.",
      highlights: [
        "Base de observações de preços normalizada por país africano e cidade com detecção de outliers.",
        "Comparação instantânea entre média de mercado local, equivalente ICP e referência Numbeo.",
        "Integração directa via API para ERPs alimentarem orçamentos inteligentes nos estudos.",
      ],
      steps: [
        "Pesquise um produto, serviço ou cargo técnico e seleccione o país de referência.",
        "Compare desvios face ao benchmark ICP/Numbeo e consulte a série prevista.",
        "Exporte ou sincronize referências validadas para o orçamento dos seus projectos.",
      ],
    },
    en: {
      title: "V-MICO Cost Observatory & Market Integrations",
      subtitle: "Cross-check live ERP/Contabiliza invoice prices against World Bank ICP, Numbeo, and trade flows.",
      highlights: [
        "Normalized price observations across African cities with statistical outlier detection.",
        "Direct deviation comparison between ERP averages, ICP equivalents, and Numbeo indices.",
        "REST ingestion connectors allowing ERPs to feed smart project budgets continuously.",
      ],
      steps: [
        "Search any material, equipment, or labor role and filter by African market.",
        "Inspect ERP vs. ICP / Numbeo spreads and forward price projections.",
        "Apply validated benchmark costs directly into your project WBS schedules.",
      ],
    },
    fr: {
      title: "Observatoire V-MICO, Prix & Connecteurs",
      subtitle: "Croisez les factures ERP réelles avec les indices PCI (Banque Mondiale), Numbeo et flux commerciaux.",
      highlights: [
        "Observations de prix normalisées par pays et ville avec détection des valeurs aberrantes.",
        "Comparatif direct entre moyennes ERP, équivalents PCI et indices Numbeo.",
        "Connecteurs API permettant aux ERP d'alimenter les budgets de faisabilité.",
      ],
      steps: [
        "Recherchez un intrant, équipement ou poste RH et filtrez par pays.",
        "Analysez les écarts face aux indices PCI et Numbeo ainsi que les prévisions.",
        "Utilisez ces prix validés pour chiffrer vos études de viabilité.",
      ],
    },
  },
  {
    id: "preferencias",
    priority: 30,
    match: (p) => p.startsWith("/preferencias"),
    pt: {
      title: "Preferências do Sistema",
      subtitle: "Personalize aparência (8 temas), voz interactiva em português/inglês/francês, auto-guias e backups.",
      highlights: [
        "8 temas visuais adaptativos — incluindo Modo Claro, Escuro, Aurora Glass, COMFAR 4 e Ubuntu.",
        "Controlo de leitura por voz, velocidade da narração, sons de notificação e auto-abertura dos guias.",
        "Exportação e restauro imediato da Cópia de Segurança das suas preferências em JSON.",
      ],
      steps: [
        "Escolha o tema visual mais confortável para longas sessões de modelação financeira.",
        "Teste e ajuste a voz, velocidade e comportamento dos guias práticos por ecrã.",
        "Exporte um backup das suas configurações com um clique sempre que precisar.",
      ],
    },
    en: {
      title: "System Preferences",
      subtitle: "Customize appearance across 8 themes, interactive voice narration, screen guides, and backups.",
      highlights: [
        "8 adaptive visual themes including Light, Dark, Aurora Glass, COMFAR 4, and Ubuntu Yaru.",
        "Voice narration controls, speech speed, notification sound effects, and guide automation.",
        "One-click JSON backup export and restore of your workspace preferences.",
      ],
      steps: [
        "Pick the visual theme that provides the best comfort for financial analysis.",
        "Test and customize voice narration speed and per-screen guide behavior.",
        "Export a local JSON backup anytime to transfer your setup across devices.",
      ],
    },
    fr: {
      title: "Préférences du Système",
      subtitle: "Personnalisez l'apparence (8 thèmes), la voix interactive, les guides et la sauvegarde JSON.",
      highlights: [
        "8 thèmes visuels adaptatifs dont Clair, Sombre, Aurora Glass, COMFAR 4 et Ubuntu.",
        "Contrôle de la lecture vocale, vitesse de narration, sons et ouverture auto des guides.",
        "Exportation et restauration instantanées de vos préférences au format JSON.",
      ],
      steps: [
        "Sélectionnez le thème visuel le plus confortable pour vos sessions d'analyse.",
        "Testez la synthèse vocale et ajustez le déclenchement des guides pratiques.",
        "Sauvegardez vos paramètres en un clic grâce à l'exportation JSON.",
      ],
    },
  },
  {
    id: "admin-marketing",
    priority: 35,
    match: (p) => p.startsWith("/admin/marketing"),
    pt: {
      title: "Marketing, CRM & Summit 2028",
      subtitle: "Gira contactos institucionais, campanhas por e-mail multilingues e o funil do Viabiliza+Africa Summit 2028.",
      highlights: [
        "Métricas globais em tempo real de utilizadores, estudos georreferenciados e relatórios emitidos.",
        "Rastreador de metas do piloto Summit 2028 (500 delegados, 15 países, 50 investidores, 200 empresas).",
        "Compositor de campanhas por segmento (Governos, Bancos, DFIs, Universidades) e acesso ao Portal /summit.",
      ],
      steps: [
        "Sincronize ou adicione novos contactos institucionais na base CRM.",
        "Segmente por país ou categoria e utilize os modelos rápidos de e-mail em PT, EN ou FR.",
        "Abra o Portal Independente Summit 2028 para atribuir senhas de equipa e avaliar projectos.",
      ],
    },
    en: {
      title: "Marketing, CRM & Summit 2028",
      subtitle: "Manage institutional outreach, segmented email campaigns, and Viabiliza+Africa Summit 2028 targets.",
      highlights: [
        "Real-time platform metrics across active analysts, geo-located studies, and generated reports.",
        "Pilot target tracker for Summit 2028 (500 delegates, 15 countries, 50 investors, 200 SMEs).",
        "Segmented email campaign studio + direct link to the independent /summit team workspace.",
      ],
      steps: [
        "Sync platform leads or register institutional contacts into the CRM.",
        "Target specific categories or African markets and launch trilingual email campaigns.",
        "Open the Summit 2028 Portal to issue manager credentials and score submissions.",
      ],
    },
    fr: {
      title: "Marketing, CRM & Summit 2028",
      subtitle: "Pilotez le CRM institutionnel, les campagnes e-mail et les objectifs du Viabiliza+Africa Summit 2028.",
      highlights: [
        "Indicateurs temps réel des utilisateurs, études géolocalisées et rapports produits.",
        "Suivi des objectifs pilotes Summit 2028 (500 participants, 15 pays, 50 investisseurs).",
        "Campagnes e-mail segmentées et accès direct au portail indépendant /summit.",
      ],
      steps: [
        "Synchronisez vos contacts ou ajoutez des partenaires institutionnels au CRM.",
        "Ciblez par catégorie et envoyez vos campagnes en PT, EN ou FR.",
        "Ouvrez le Portail Summit 2028 pour gérer les équipes et noter les projets.",
      ],
    },
  },
  {
    id: "admin-parcerias-agenda",
    priority: 30,
    match: (p) => p.startsWith("/admin/parcerias-agenda"),
    pt: {
      title: "Relações Institucionais, Agenda & Gantt",
      subtitle: "Gira parcerias estratégicas (OCPCA, OEA, CCIA, AIPEX), cronograma Gantt e confirmações em 29 países.",
      highlights: [
        "Gráfico de Gantt visual, lista cronológica e cartões estratégicos de parceiros por país.",
        "Confirmação ou desconfirmação de encontros em 1 clique + alertas automáticos de proximidade.",
        "Importação/exportação de agenda em Excel (.xlsx) e gestão do Feed Público de parceiros.",
      ],
      steps: [
        "Filtre pelo país de operação no topo ou mantenha a visão continental Pan-África.",
        "Use 'Importar Excel' ou 'Sincronizar Lista 2027' para carregar o plano institucional.",
        "Confirme ou desconfirme cada reunião para manter os alertas automáticos actualizados.",
      ],
    },
    en: {
      title: "Institutional Relations, Agenda & Gantt",
      subtitle: "Manage strategic institutions, Gantt timelines, and meeting confirmations across 29 countries.",
      highlights: [
        "Interactive Gantt timeline, meetings list, and prioritized partner pipeline by country.",
        "One-click meeting confirm/unconfirm workflow with proactive early-warning alerts.",
        "Excel (.xlsx) schedule import/export and Public Feed visibility controls.",
      ],
      steps: [
        "Select a target African country at the top or keep the Continental view.",
        "Upload an .xlsx calendar template or sync the 2027 institutional roadmap.",
        "Confirm or reschedule meetings in one click to trigger team readiness notifications.",
      ],
    },
    fr: {
      title: "Relations Institutionnelles, Agenda & Gantt",
      subtitle: "Pilotez vos partenaires stratégiques, le diagramme de Gantt et les confirmations dans 29 pays.",
      highlights: [
        "Chronologie Gantt interactive, calendrier des réunions et pipeline institutionnel.",
        "Confirmation ou report en 1 clic avec alertes automatiques d'échéance.",
        "Import/export Excel (.xlsx) et publication sur le fil public des partenaires.",
      ],
      steps: [
        "Sélectionnez un pays ou conservez la vue continentale Pan-Afrique.",
        "Importez votre calendrier Excel (.xlsx) ou synchronisez la feuille de route 2027.",
        "Confirmez chaque rencontre pour maintenir vos alertes à jour.",
      ],
    },
  },
  {
    id: "admin-financas",
    priority: 30,
    match: (p) => p.startsWith("/admin/financas"),
    pt: {
      title: "Direcção de Finanças Internas (OPEX)",
      subtitle: "Controle despesas de hospedagem, licenças AI/APIs, telecomunicações, energia e pagamentos multi-país.",
      highlights: [
        "Contabilidade analítica por 10 rubricas operacionais com conversão automática em equivalente USD.",
        "Fluxo de governação: Registo (Operador) -> Aprovação (Director) -> Liquidação Bancária.",
        "Segmentação imediata por país africano para controlo financeiro local.",
      ],
      steps: [
        "Seleccione o país no cabeçalho e clique em '+ Novo Pagamento / Custo' para lançar uma despesa.",
        "Use os filtros de rubrica (Cloud, Licenças IA, Internet, Água/Energia) para auditar custos.",
        "Aprove despesas pendentes e registe a data/referência quando forem liquidadas.",
      ],
    },
    en: {
      title: "Internal Finance Directorate (OPEX)",
      subtitle: "Track cloud hosting, AI/API licenses, telecom, utilities, and multi-country operational spend.",
      highlights: [
        "Analytical spend ledger across 10 operational categories normalized to USD equivalents.",
        "Role-governed workflow: Record (Operator) -> Approve (Director) -> Mark Paid.",
        "Instant country filtering to isolate local office expenditure across Africa.",
      ],
      steps: [
        "Pick the target country at the top and click '+ New Payment / Expense' to record an item.",
        "Click any category pill (Cloud, AI Licenses, Internet, Energy) to inspect spend breakdown.",
        "Directors approve pending bills before logging final payment date and reference.",
      ],
    },
    fr: {
      title: "Direction des Finances Internes (OPEX)",
      subtitle: "Suivez hébergement cloud, licences IA/API, télécoms, énergie et paiements multi-pays.",
      highlights: [
        "Comptabilité analytique sur 10 rubriques opérationnelles converties en équivalent USD.",
        "Circuit de validation : Saisie (Opérateur) -> Approbation (Directeur) -> Règlement.",
        "Filtrage instantané par pays pour piloter les charges de chaque filiale.",
      ],
      steps: [
        "Choisissez le pays en haut puis cliquez sur '+ Nouveau Paiement' pour saisir une dépense.",
        "Filtrez par rubrique (Cloud, Licences IA, Internet, Énergie) pour analyser les coûts.",
        "Validez les factures en attente et enregistrez la référence bancaire au règlement.",
      ],
    },
  },
  {
    id: "admin-rh",
    priority: 30,
    match: (p) => p.startsWith("/admin/rh"),
    pt: {
      title: "Recursos Humanos Multi-País",
      subtitle: "Gira equipas nacionais, consultores, folha salarial e membros do Comité Executivo Summit 2028.",
      highlights: [
        "Indicadores de efectivo activo, massa salarial mensal (USD) e distribuição por país.",
        "Organização por Direcção e tipo de vínculo (Tempo Inteiro, Consultor, Comité Summit).",
        "Fichas centralizadas com contactos directos e historial por filial.",
      ],
      steps: [
        "Filtre por país, Direcção ou estado contratual para localizar qualquer colaborador.",
        "Clique em '+ Novo Colaborador' para registar equipa local em Angola, Namíbia, África do Sul, etc.",
        "Actualize remunerações ou estado sempre que houver promoções ou transições.",
      ],
    },
    en: {
      title: "Multi-Country Human Resources",
      subtitle: "Manage local teams, specialists, monthly payroll, and Summit 2028 Committee members.",
      highlights: [
        "Live metrics for active headcount, monthly USD payroll equivalent, and country footprint.",
        "Filter by Directorate and contract type (Full-time, Consultant, Internship, Summit).",
        "Centralized directory with direct contact details per country office.",
      ],
      steps: [
        "Filter by country, department, or status to review your operational team.",
        "Click '+ Add Staff Member' to onboard personnel across African hubs.",
        "Update compensation or status as contracts evolve.",
      ],
    },
    fr: {
      title: "Ressources Humaines Multi-Pays",
      subtitle: "Gérez équipes nationales, consultants, masse salariale et Comité Sommet 2028.",
      highlights: [
        "Indicateurs en temps réel d'effectif actif, masse salariale (USD) et répartition géographique.",
        "Classement par Direction et contrat (Temps plein, Consultant, Stage, Comité Sommet).",
        "Annuaire centralisé avec coordonnées directes par bureau pays.",
      ],
      steps: [
        "Filtrez par pays, direction ou statut pour consulter les équipes.",
        "Cliquez sur '+ Nouveau Collaborateur' pour intégrer un profil dans un pays cible.",
        "Mettez à jour salaires et statuts contractuels à tout moment.",
      ],
    },
  },
  {
    id: "admin-delegacoes",
    priority: 30,
    match: (p) => p.startsWith("/admin/delegacoes"),
    pt: {
      title: "Direcções & Delegações por País (RBAC)",
      subtitle: "Delegue competências por Direcção e limite o acesso geográfico de cada gestor ao seu país.",
      highlights: [
        "8 Direcções operacionais (Executiva, Relações, Finanças, RH, Comercial, Marketing/Summit, Tech/AI, Academia).",
        "3 níveis de mandato: Leitura (Viewer), Operador (Registo) e Director (Aprovação e Remoção).",
        "Âmbito geográfico flexível: selecção de 1 país, vários países ou acesso Continental (ALL).",
      ],
      steps: [
        "Clique numa Direcção ou em '+ Atribuir Direcção / Função' para criar um mandato.",
        "Escolha o utilizador, o nível de acesso e os países autorizados.",
        "A barra lateral e os separadores do gestor serão adaptados automaticamente ao entrar.",
      ],
    },
    en: {
      title: "Directorates & Country Delegations (RBAC)",
      subtitle: "Delegate departmental powers with strict per-country access isolation.",
      highlights: [
        "8 operational Directorates (Executive, Partnerships, Finance, HR, Commercial, Marketing/Summit, Tech/AI, Academy).",
        "3 permission tiers: Viewer, Operator, and Director (with approval & delete rights).",
        "Flexible country scope: single country, multi-country group, or Continental (ALL).",
      ],
      steps: [
        "Click any Directorate card or '+ Assign Department Role' to create a delegation.",
        "Pick the user account, permission tier, and authorized African countries.",
        "The user's sidebar and Admin tabs adjust automatically upon login.",
      ],
    },
    fr: {
      title: "Directions & Délégations par Pays (RBAC)",
      subtitle: "Déléguez chaque Direction avec isolation géographique stricte par pays.",
      highlights: [
        "8 Directions opérationnelles (Exécutive, Partenariats, Finances, RH, Commercial, Marketing/Sommet, Tech/IA, Académie).",
        "3 niveaux d'accès : Lecteur, Opérateur et Directeur (approbation et suppression).",
        "Périmètre pays modulable : un pays, plusieurs pays ou accès Continental (ALL).",
      ],
      steps: [
        "Cliquez sur une Direction ou '+ Déléguer une Direction' pour configurer un mandat.",
        "Sélectionnez l'utilisateur, le niveau d'accès et les pays autorisés.",
        "Le menu et les onglets du collaborateur s'ajustent automatiquement.",
      ],
    },
  },
  {
    id: "admin",
    priority: 15,
    match: (p) => p.startsWith("/admin"),
    pt: {
      title: "Consola Administrativa Global",
      subtitle: "Governança da plataforma, utilizadores, escritórios, promoções SADC, bancos e registos de acesso.",
      highlights: [
        "Aprovação de contas, gestão de subscrições e atribuição de instituições financiadoras.",
        "Promoções comerciais, campanhas de marketing institucional e auditoria completa de acessos.",
        "Configuração central da plataforma multilingue (PT/EN/FR) e cobertura dos 29 países.",
      ],
      steps: [
        "Use os sub-itens de Administração no menu lateral para aceder a cada área de controlo.",
        "Monitorize o 'Log de acessos' para rastrear actividade e integridade da plataforma.",
        "Configure parceiros financeiros em 'Instituições financiadoras' para ligação ao Portal Bancário.",
      ],
    },
    en: {
      title: "Global Administration Console",
      subtitle: "Platform governance, user approvals, advisory offices, promotions, banks, and access logs.",
      highlights: [
        "Account verification, subscription tiers, and partner bank onboarding.",
        "Commercial promotions, institutional CRM campaigns, and full audit trails.",
        "Multi-country SADC + Africa configuration across 29 markets.",
      ],
      steps: [
        "Switch between Administration sub-modules from the left navigation rail.",
        "Audit platform activity and sessions under 'Access logs'.",
        "Manage banking & DFI institutions to power the Financier Portal.",
      ],
    },
    fr: {
      title: "Console d'Administration Globale",
      subtitle: "Gouvernance de la plateforme, utilisateurs, cabinets, promotions, banques et journaux d'accès.",
      highlights: [
        "Validation des comptes, gestion des abonnements et banques partenaires.",
        "Promotions commerciales, CRM institutionnel et pistes d'audit complètes.",
        "Supervision de la plateforme sur 29 pays africains (PT/EN/FR).",
      ],
      steps: [
        "Naviguez entre les sous-modules d'administration dans la barre latérale.",
        "Consultez les journaux d'accès pour suivre l'activité et la sécurité.",
        "Configurez les institutions financières connectées au Portail Financeur.",
      ],
    },
  },
  {
    id: "financiador",
    priority: 20,
    match: (p) => p.startsWith("/financiador"),
    pt: {
      title: "Portal do Financiador (Bancos & DFIs)",
      subtitle: "Avalie projectos submetidos, verifique relatórios por hash/QR e acompanhe desembolsos e alertas.",
      highlights: [
        "Pipeline de projectos estruturados com scoring bancário, DSCR e VAL/TIR auditáveis.",
        "Controlo de desembolsos, covenants contratuais e sala documental (Data Room).",
        "Verificação criptográfica de autenticidade de estudos e orçamentos WBS.",
      ],
      steps: [
        "Explore os projectos submetidos à sua instituição na secção de Projectos.",
        "Valide rácios de cobertura de dívida e documentos comprovativos antes do comité de crédito.",
        "Acompanhe a execução pós-aprovação através dos alertas e desembolsos.",
      ],
    },
    en: {
      title: "Financier Portal (Banks & DFIs)",
      subtitle: "Review submitted bankable studies, verify QR-signed deliverables, and track disbursements.",
      highlights: [
        "Pipeline of structured studies with credit scoring, DSCR covenants, and auditable IRR.",
        "Disbursement schedules, compliance alerts, and organized Data Room documents.",
        "Cryptographic hash verification for every PDF report and WBS cost budget.",
      ],
      steps: [
        "Inspect submitted feasibility studies assigned to your institution.",
        "Validate debt-coverage ratios and supporting evidence ahead of credit committee.",
        "Track post-approval disbursements and early-warning alerts.",
      ],
    },
    fr: {
      title: "Portail Financeur (Banques & IFI)",
      subtitle: "Évaluez les projets soumis, vérifiez les rapports signés par QR et suivez les décaissements.",
      highlights: [
        "Pipeline de projets bancables avec scoring, DSCR et TRI auditables.",
        "Calendrier des décaissements, alertes de covenants et Data Room documentaire.",
        "Vérification cryptographique de l'authenticité des rapports et budgets WBS.",
      ],
      steps: [
        "Consultez les études soumises à votre institution.",
        "Validez les ratios de couverture de dette avant le comité de crédit.",
        "Suivez l'exécution post-approbation via les alertes et décaissements.",
      ],
    },
  },
  {
    id: "academia",
    priority: 10,
    match: (p) => p.startsWith("/academia"),
    pt: {
      title: "ViabilizA+ Academia & Validation Lab",
      subtitle: "Manual oficial trilingue, programas OEA/OCPCA/OEAng, certificações e auditoria em Stata, R, EViews e Gretl.",
      highlights: [
        "Manual académico de modelação financeira, WACC, valuation e risco descarregável em PDF/DOCX.",
        "Programas de certificação EAC (OEA), CCI (OCPCA) e Selo Técnico-Económico (OEAng).",
        "Validation Lab integrado para exportar pacotes reproduzíveis Stata/R/EViews de estudos e IPOs.",
      ],
      steps: [
        "Alterne entre 'Manual Académico Oficial' e 'Validation Lab' conforme o objectivo.",
        "Pesquise fórmulas e notas de exame ou exporte o caderno académico completo no idioma pretendido.",
        "No Validation Lab, escolha um projecto ou mandato IPO para gerar scripts estatísticos auditáveis.",
      ],
    },
    en: {
      title: "ViabilizA+ Academy & Validation Lab",
      subtitle: "Official trilingual reference manual, OEA/OCPCA/OEAng programs, and Stata/R/EViews/Gretl audit lab.",
      highlights: [
        "Academic manual covering financial modeling, WACC, valuation and risk in PDF/DOCX.",
        "Certification tracks with professional orders (EAC, CCI, Joint Technical-Economic Seal).",
        "Built-in Validation Lab to export reproducible Stata, R, and EViews audit packages.",
      ],
      steps: [
        "Switch between 'Academic Reference Manual' and 'Validation Lab' using the top tabs.",
        "Search any formula or export the full reference manual in PT, EN, or FR.",
        "Select a live study or IPO mandate in Validation Lab to run statistical cross-verification.",
      ],
    },
    fr: {
      title: "ViabilizA+ Académie & Validation Lab",
      subtitle: "Manuel officiel trilingue, programmes OEA/OCPCA/OEAng et laboratoire d'audit Stata/R/EViews.",
      highlights: [
        "Manuel académique couvrant modélisation financière, CMPC, valorisation et risques en PDF/DOCX.",
        "Parcours de certification professionnelle avec les ordres et universités partenaires.",
        "Validation Lab intégré pour exporter des scripts reproductibles Stata, R et EViews.",
      ],
      steps: [
        "Basculez entre le Manuel Académique et le Validation Lab en haut de l'écran.",
        "Recherchez une formule ou téléchargez le manuel complet en PT, EN ou FR.",
        "Sélectionnez un projet ou mandat IPO dans Validation Lab pour auditer les calculs.",
      ],
    },
  },
  {
    id: "fallback",
    priority: 0,
    match: () => true,
    pt: {
      title: "Guia Rápido da Plataforma ViabilizA+",
      subtitle: "Estruture estudos de viabilidade bancáveis, georreferencie projectos e monitore a execução em 29 países africanos.",
      highlights: [
        "Módulos integrados de Ingestão Analítica WBS, Análise Financeira e Relatórios Bancáveis.",
        "Observatório V-MICO de preços reais e Geo-Intelligence sobre corredores africanos.",
        "8 temas visuais adaptativos, suporte trilingue (PT/EN/FR) e narração por voz integrada.",
      ],
      steps: [
        "Use a barra lateral à esquerda para alternar entre Projectos, Escritório e Ecossistema.",
        "Clique em '?' no topo a qualquer momento para ouvir ou ler o guia do ecrã actual.",
        "Visite 'Preferências' no menu de utilizador para personalizar temas, voz e backups.",
      ],
    },
    en: {
      title: "ViabilizA+ Platform Quick Guide",
      subtitle: "Build bankable feasibility studies, map spatial corridors, and monitor execution across 29 African markets.",
      highlights: [
        "Integrated Analytical WBS Ingestion, Financial Modeling, and Institutional Report Studio.",
        "V-MICO Cost Observatory and Geo-Intelligence along African logistics corridors.",
        "8 visual themes, trilingual UI (PT/EN/FR), and built-in voice guide narration.",
      ],
      steps: [
        "Use the left sidebar to switch between Projects, Advisory Office, and Ecosystem tools.",
        "Click '?' in the top bar anytime to read or listen to the current screen guide.",
        "Open 'Preferences' from the user menu to customize themes, voice speed, and backups.",
      ],
    },
    fr: {
      title: "Guide Rapide ViabilizA+ Africa",
      subtitle: "Structurez des études bancables, cartographiez les corridors et pilotez l'exécution dans 29 pays.",
      highlights: [
        "Modules intégrés d'Ingestion WBS, Modélisation Financière et Studio de Rapports.",
        "Observatoire des coûts V-MICO et Geo-Intelligence sur les corridors africains.",
        "8 thèmes visuels, interface trilingue (PT/EN/FR) et guide vocal intégré.",
      ],
      steps: [
        "Utilisez la barre latérale pour naviguer entre Projets, Bureau et Écosystème.",
        "Cliquez sur '?' dans l'en-tête à tout moment pour ouvrir le guide vocal de l'écran.",
        "Ouvrez 'Préférences' depuis votre profil pour personnaliser thèmes, voix et sauvegardes.",
      ],
    },
  },
];

export function resolveScreenGuide(pathname: string): ScreenGuideDefinition {
  const matches = SCREEN_GUIDES.filter((g) => g.match(pathname)).sort((a, b) => b.priority - a.priority);
  return matches[0] ?? SCREEN_GUIDES[SCREEN_GUIDES.length - 1];
}

export function getLocalizedGuideContent(guide: ScreenGuideDefinition, locale: AppLocale): ScreenGuideLocaleContent {
  const map: Record<AppLocale, ScreenGuideLocaleContent> = {
    pt: guide.pt,
    en: guide.en,
    fr: guide.fr,
  };
  return map[locale] ?? guide.pt;
}

export function buildSpeechScript(content: ScreenGuideLocaleContent, locale: AppLocale): string {
  const stepIntro = tri(locale, "Passo", "Step", "Étape");
  const highlightsIntro = tri(
    locale,
    "O que encontra neste ecrã:",
    "What you will find on this screen:",
    "Ce que vous trouverez sur cet écran :",
  );
  const howToIntro = tri(
    locale,
    "Como usar passo a passo:",
    "How to use step by step:",
    "Comment utiliser étape par étape :",
  );

  return [
    `${content.title}. ${content.subtitle}`,
    highlightsIntro,
    ...content.highlights,
    howToIntro,
    ...content.steps.map((s, idx) => `${stepIntro} ${idx + 1}: ${s}`),
  ].join(" ");
}
