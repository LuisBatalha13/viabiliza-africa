"""KPIs Setoriais Específicos & Fórmulas Bancáveis (12+ Sectores do Manual Profissional)."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue


def _n(data: dict[str, Any] | None, key: str, default: float = 0.0) -> float:
    if not isinstance(data, dict):
        return default
    raw = data.get(key)
    if raw in (None, ""):
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


_FORMULA_EN_MAP: dict[str, str] = {
    "Área produtiva (ha)": "Productive area (ha)",
    "Produtividade agronómica por ciclo": "Agronomic yield per cycle",
    "Hectares × Produtividade × Ciclos × (1 − Perdas%)": "Hectares × Yield × Cycles × (1 − Loss%)",
    "Quebra técnica entre colheita e escoamento": "Technical loss between harvest and delivery",
    "Receita Anual / Hectares": "Annual Revenue / Hectares",
    "Toneladas × Preço/Tonelada": "Tonnes × Price/Tonne",
    "Número de animais em produção": "Producing herd headcount",
    "Perda biológica anual do efectivo": "Annual biological mortality loss",
    "Taxa anual de nascimentos viáveis": "Annual viable birth rate",
    "Peso vivo/carcaça médio por animal": "Average live/carcass weight per animal",
    "Receita Total / Cabeças": "Total Revenue / Herd Size",
    "Embarcações × Captura Média × Saídas": "Vessels × Avg Catch × Trips",
    "Tanques/Gaiolas × Densidade × Ciclos": "Ponds/Cages × Density × Cycles",
    "(Captura + Aquacultura) × (1 − Quebra%)": "(Wild Catch + Aquaculture) × (1 − Loss%)",
    "Receita Total / Toneladas": "Total Revenue / Tonnes",
    "Reservas economicamente lavráveis": "Economically mineable reserves",
    "Recursos medidos + indicados": "Measured + indicated mineral resources",
    "Concentração mineral útil por tonelada": "Payable ore concentration per tonne",
    "Frentes × Volume × Campanhas × (1 − Refugo%)": "Faces × Volume × Campaigns × (1 − Waste%)",
    "Custo operacional directo de extracção e tratamento": "Direct mining & processing cash operating cost",
    "Cash Cost + CAPEX sustentação + G&A + Royalties": "Cash Cost + Sustaining CAPEX + G&A + Royalties",
    "Produção Final × (1 + Quebra Técnica%)": "Final Output × (1 + Process Loss%)",
    "Capacidade nominal da linha agroindustrial": "Nominal agro-industrial line capacity",
    "Capacidade Utilizada / Capacidade Instalada": "Utilized Capacity / Installed Capacity",
    "Capacidade Instalada × Taxa Utilização": "Installed Capacity × Utilization Rate",
    "Produção Anual / 300 dias úteis": "Annual Output / 300 operating days",
    "Capacidade nominal fabril": "Nominal plant capacity",
    "BOM + Desperdício Técnico + Custos Fixos": "BOM + Technical Scrap + Fixed Overheads",
    "Receita de Alojamento / Diárias Vendidas": "Room Revenue / Occupied Room-Nights",
    "ADR × Taxa de Ocupação": "ADR × Occupancy Rate",
    "Diárias Ocupadas / 365 dias": "Occupied Nights / 365 days",
    "Receita Total / Número Estimado de Hóspedes": "Total Revenue / Estimated Guests",
    "Capacidade utilizada / Capacidade instalada": "Utilized Capacity / Installed Capacity",
    "Pacientes/mês × Meses de operação": "Patients/mo × Operating months",
    "Receita Total / Pacientes Anuais": "Total Revenue / Annual Patients",
    "SLA médio entre triagem e atendimento": "Avg SLA from triage to consultation",
    "Capacidade lectiva preenchida": "Enrolled academic capacity",
    "Alunos renovados / Alunos matriculados": "Retained students / Total enrolled",
    "Diplomados colocados em 6 meses": "Graduates placed within 6 months",
    "Propina Mensal × Meses Lectivos": "Monthly Tuition × Academic Months",
    "Capacidade nominal da central": "Nominal plant capacity",
    "MW × 8.760h × Capacity Factor": "MW × 8,760h × Capacity Factor",
    "Energia Real / Energia Máxima Teórica": "Actual Generation / Theoretical Max Output",
    "(CAPEX + OPEX Vida Útil) / Total kWh": "(CAPEX + Lifetime OPEX) / Total kWh",
    "CFADS / Serviço da Dívida (Meta > 1.25x)": "CFADS / Debt Service (Target > 1.25x)",
    "Passageiros-Km / Assentos-Km Disponíveis": "Revenue Passenger-Km / Available Seat-Km",
    "Capacidade × Distância Total": "Capacity × Total Distance",
    "Tráfego Pago × Distância": "Paid Traffic × Distance",
    "Receita / RPK": "Revenue / RPK",
    "Custos Operacionais / ASK": "Operating Costs / ASK",
    "Receita Operacional / ASK": "Operating Revenue / ASK",
    "Clientes Activos × ARPU Mensal": "Active Customers × Monthly ARPU",
    "Despesa Marketing / Novos Clientes": "Marketing Spend / New Customers",
    "Cancelamentos / Base Inicial": "Cancellations / Starting Base",
    "Saídas mensais de tesouraria (OPEX + Infra)": "Monthly cash burn (OPEX + Infra)",
    "Extensão total pavimentada / obra de arte": "Total paved / bridge length",
    "Contagem diária ponderada ligeiros + pesados": "Weighted daily count (light + heavy)",
    "Investimento Global I0 / Extensão (km)": "Total Investment I0 / Length (km)",
    "Receita Portagens + Disponibilidade / km": "Tolls + Availability Payment / km",
    "Volume anual movimentado no terminal": "Annual terminal container volume",
    "Tonelagem anual não contentorizada": "Annual non-containerized tonnage",
    "Horas navio atracado / Disponibilidade de cais": "Vessel berth hours / Total berth availability",
    "Receita Operacional / TEUs": "Operating Revenue / TEUs",
    "% sobre receita bruta de concessão": "% of gross concession revenue",
    "Embarques + desembarques totais": "Total arrivals + departures",
    "Aterragens e descolagens anuais": "Annual aircraft takeoffs & landings",
    "Retalho/Duty-Free/Estacionamento / Receita Total": "Retail/Duty-Free/Parking / Total Revenue",
    "Taxa Aeronáutica + Receita Comercial / PAX": "Aero Fee + Commercial Revenue / PAX",
    "Contadores / ligações servidas pela rede": "Active metered network connections",
    "Volume Produzido × (1 − Perdas NRW%)": "Produced Volume × (1 − NRW Loss%)",
    "(Produzido − Facturado) / Produzido": "(Produced − Billed) / Produced",
    "Investimento Global / N.º Ligações": "Total Investment / Connections",
    "Capacidade de Obra × Taxa Execução": "Contract Capacity × Execution Rate",
    "Facturação Média por m² construído": "Avg Billing per sqm built",
    "(Preço/m² − Materiais/Subemp.) / Preço/m²": "(Price/sqm − Materials/Subcontr.) / Price/sqm",
    "CAPEX Estaleiro & Frota / Área Anual": "Yard & Fleet CAPEX / Annual Area",
    "Clientes/mês × 12 meses": "Customers/mo × 12 months",
    "Receita Bruta / Transacções": "Gross Revenue / Transactions",
    "100% − Custo Mercadorias Vendidas%": "100% − Cost of Goods Sold%",
    "CFADS / Serviço da Dívida": "CFADS / Debt Service",
    "Inventário imobiliário total": "Total real estate inventory",
    "Receita Operacional − OPEX Predial": "Operating Revenue − Property OPEX",
    "NOI Anual / Investimento Total I0": "Annual NOI / Total Investment I0",
    "Renda Bruta Anual / Investimento I0": "Annual Gross Rent / Total Investment I0",
    "Derivada dos drivers operacionais SSOT": "Derived from SSOT operating drivers",
    "Custos Variáveis + Custos Fixos": "Variable Costs + Fixed Overheads",
    "EBITDA / Receita": "EBITDA / Revenue",
}

_FORMULA_FR_MAP: dict[str, str] = {
    "Área produtiva (ha)": "Surface productive (ha)",
    "Produtividade agronómica por ciclo": "Rendement agronomique par cycle",
    "Hectares × Produtividade × Ciclos × (1 − Perdas%)": "Hectares × Rendement × Cycles × (1 − Pertes%)",
    "Quebra técnica entre colheita e escoamento": "Pertes techniques entre récolte et commercialisation",
    "Receita Anual / Hectares": "Chiffre d'affaires annuel / Hectares",
    "Toneladas × Preço/Tonelada": "Tonnes × Prix/Tonne",
    "Número de animais em produção": "Effectif du cheptel en production",
    "Perda biológica anual do efectivo": "Taux de mortalité biologique annuel du cheptel",
    "Taxa anual de nascimentos viáveis": "Taux annuel de naissances viables",
    "Peso vivo/carcaça médio por animal": "Poids vif/carcasse moyen par animal",
    "Receita Total / Cabeças": "Chiffre d'affaires total / Têtes",
    "Embarcações × Captura Média × Saídas": "Navires × Capture moyenne × Sorties",
    "Tanques/Gaiolas × Densidade × Ciclos": "Bassins/Cages × Densité × Cycles",
    "(Captura + Aquacultura) × (1 − Quebra%)": "(Capture + Aquaculture) × (1 − Pertes%)",
    "Receita Total / Toneladas": "Chiffre d'affaires total / Tonnes",
    "Reservas economicamente lavráveis": "Réserves économiquement exploitables",
    "Recursos medidos + indicados": "Ressources mesurées + indiquées",
    "Concentração mineral útil por tonelada": "Teneur en minerai utile par tonne",
    "Frentes × Volume × Campanhas × (1 − Refugo%)": "Fronts × Volume × Campagnes × (1 − Rejets%)",
    "Custo operacional directo de extracção e tratamento": "Coût opérationnel direct d'extraction et de traitement",
    "Cash Cost + CAPEX sustentação + G&A + Royalties": "Cash Cost + CAPEX de maintien + G&A + Redevances",
    "Produção Final × (1 + Quebra Técnica%)": "Production finale × (1 + Pertes techniques%)",
    "Capacidade nominal da linha agroindustrial": "Capacité nominale de la ligne agro-industrielle",
    "Capacidade Utilizada / Capacidade Instalada": "Capacité utilisée / Capacité installée",
    "Capacidade Instalada × Taxa Utilização": "Capacité installée × Taux d'utilisation",
    "Produção Anual / 300 dias úteis": "Production annuelle / 300 jours ouvrés",
    "Capacidade nominal fabril": "Capacité nominale d'usine",
    "BOM + Desperdício Técnico + Custos Fixos": "Nomenclature (BOM) + Rebuts techniques + Coûts fixes",
    "Receita de Alojamento / Diárias Vendidas": "Revenus d'hébergement / Nuitées vendues",
    "ADR × Taxa de Ocupação": "ADR × Taux d'occupation",
    "Diárias Ocupadas / 365 dias": "Nuitées occupées / 365 jours",
    "Receita Total / Número Estimado de Hóspedes": "Chiffre d'affaires total / Nombre estimé de clients",
    "Capacidade utilizada / Capacidade instalada": "Capacité utilisée / Capacité installée",
    "Pacientes/mês × Meses de operação": "Patients/mois × Mois d'activité",
    "Receita Total / Pacientes Anuais": "Chiffre d'affaires total / Patients annuels",
    "SLA médio entre triagem e atendimento": "Délai moyen (SLA) entre triage et consultation",
    "Capacidade lectiva preenchida": "Capacité d'accueil inscrite",
    "Alunos renovados / Alunos matriculados": "Étudiants réinscrits / Étudiants inscrits",
    "Diplomados colocados em 6 meses": "Diplômés insérés sous 6 mois",
    "Propina Mensal × Meses Lectivos": "Frais mensuels × Mois académiques",
    "Capacidade nominal da central": "Puissance nominale de la centrale",
    "MW × 8.760h × Capacity Factor": "MW × 8 760 h × Facteur de charge",
    "Energia Real / Energia Máxima Teórica": "Production réelle / Production maximale théorique",
    "(CAPEX + OPEX Vida Útil) / Total kWh": "(CAPEX + OPEX durée de vie) / Total kWh",
    "CFADS / Serviço da Dívida (Meta > 1.25x)": "CFADS / Service de la dette (Cible > 1,25x)",
    "Passageiros-Km / Assentos-Km Disponíveis": "Passagers-Km / Sièges-Km disponibles",
    "Capacidade × Distância Total": "Capacité × Distance totale",
    "Tráfego Pago × Distância": "Trafic payant × Distance",
    "Receita / RPK": "Chiffre d'affaires / RPK",
    "Custos Operacionais / ASK": "Coûts opérationnels / ASK",
    "Receita Operacional / ASK": "Chiffre d'affaires opérationnel / ASK",
    "Clientes Activos × ARPU Mensal": "Clients actifs × ARPU mensuel",
    "MRR × 12": "MRR × 12",
    "Despesa Marketing / Novos Clientes": "Dépenses marketing / Nouveaux clients",
    "Cancelamentos / Base Inicial": "Désabonnements / Base initiale",
    "Saídas mensais de tesouraria (OPEX + Infra)": "Décaissements mensuels (OPEX + Infra)",
    "Extensão total pavimentada / obra de arte": "Longueur totale revêtue / ouvrage d'art",
    "Contagem diária ponderada ligeiros + pesados": "Comptage journalier pondéré véhicules légers + lourds",
    "Investimento Global I0 / Extensão (km)": "Investissement global I0 / Longueur (km)",
    "Receita Portagens + Disponibilidade / km": "Péages + Paiement de disponibilité / km",
    "Volume anual movimentado no terminal": "Volume annuel manutentionné au terminal",
    "Tonelagem anual não contentorizada": "Tonnage annuel non conteneurisé",
    "Horas navio atracado / Disponibilidade de cais": "Heures d'accostage / Disponibilité totale du quai",
    "Receita Operacional / TEUs": "Revenus opérationnels / EVP",
    "% sobre receita bruta de concessão": "% du chiffre d'affaires brut de concession",
    "Embarques + desembarques totais": "Total embarquements + débarquements",
    "Aterragens e descolagens anuais": "Mouvements annuels d'aéronefs (décollages & atterrissages)",
    "Retalho/Duty-Free/Estacionamento / Receita Total": "Commerce/Duty-Free/Parking / Revenus totaux",
    "Taxa Aeronáutica + Receita Comercial / PAX": "Redevance aéronautique + Revenus commerciaux / PAX",
    "Contadores / ligações servidas pela rede": "Branchements actifs équipés de compteurs",
    "Volume Produzido × (1 − Perdas NRW%)": "Volume produit × (1 − Pertes eau non facturée%)",
    "(Produzido − Facturado) / Produzido": "(Produit − Facturé) / Produit",
    "Investimento Global / N.º Ligações": "Investissement global / Nombre de branchements",
    "Capacidade de Obra × Taxa Execução": "Capacité de chantier × Taux d'exécution",
    "Facturação Média por m² construído": "Facturation moyenne par m² construit",
    "(Preço/m² − Materiais/Subemp.) / Preço/m²": "(Prix/m² − Matériaux/Sous-trait.) / Prix/m²",
    "CAPEX Estaleiro & Frota / Área Anual": "CAPEX chantier & flotte / Surface annuelle",
    "Clientes/mês × 12 meses": "Clients/mois × 12 mois",
    "Receita Bruta / Transacções": "Chiffre d'affaires brut / Transactions",
    "100% − Custo Mercadorias Vendidas%": "100% − Coût des marchandises vendues%",
    "CFADS / Serviço da Dívida": "CFADS / Service de la dette",
    "Inventário imobiliário total": "Parc immobilier locatif total",
    "Receita Operacional − OPEX Predial": "Revenus locatifs − OPEX immobilier",
    "NOI Anual / Investimento Total I0": "NOI annuel / Investissement total I0",
    "Renda Bruta Anual / Investimento I0": "Loyer brut annuel / Investissement I0",
    "Derivada dos drivers operacionais SSOT": "Dérivé des moteurs opérationnels SSOT",
    "Custos Variáveis + Custos Fixos": "Coûts variables + Coûts fixes",
    "EBITDA / Receita": "EBITDA / Chiffre d'affaires",
}

_LABEL_FR_MAP: dict[str, str] = {
    "Hectares Cultivados": "Hectares Cultivés",
    "Produção por Hectare": "Rendement par Hectare",
    "Toneladas Vendáveis": "Tonnage Commercialisable",
    "Perdas Pós-Colheita": "Pertes Post-Récolte",
    "Receita por Hectare": "Revenu par Hectare",
    "Receita = Toneladas × Preço/Ton": "Revenu = Tonnes × Prix/Tonne",
    "Efectivo (Cabeças)": "Effectif du Cheptel (Têtes)",
    "Taxa de Mortalidade": "Taux de Mortalité",
    "Taxa de Reprodução / Natalidade": "Taux de Reproduction / Natalité",
    "Peso Médio de Abate/Saída": "Poids Moyen à l'Abattage",
    "Receita por Animal": "Revenu par Animal",
    "Captura Anual": "Capture Annuelle",
    "Produção em Aquacultura": "Production Aquacole",
    "Toneladas Totais Vendáveis": "Tonnage Total Commercialisable",
    "Receita por Tonelada": "Revenu par Tonne",
    "Reservas Provadas": "Réserves Prouvées",
    "Recursos Minerais Totais": "Ressources Minérales Totales",
    "Grade / Teor Médio": "Teneur Moyenne du Minerai",
    "Produção Anual Vendável": "Production Annuelle Commercialisable",
    "Cash Cost (C1)": "Cash Cost (C1)",
    "AISC (All-In Sustaining Cost)": "Coût Tout Compris (AISC)",
    "Matéria-Prima Agrícola Processada": "Matière Première Agricole Transformée",
    "Capacidade Instalada": "Capacité Installée",
    "Taxa de Utilização": "Taux d'Utilisation",
    "Produção Final Acabada": "Production Finale Transformée",
    "OEE (Disponibilidade × Performance × Qualidade)": "TRS / OEE (Disponibilité × Performance × Qualité)",
    "Throughput Médio Diário": "Débit Moyen Journalier",
    "Capacidade Instalada Anual": "Capacité Installée Annuelle",
    "Custos Industriais Anuais": "Coûts Industriels Annuels",
    "ADR (Tarifa Média Diária)": "Tarif Journalier Moyen (ADR)",
    "RevPAR = Receita Quartos / Quartos Disponíveis": "RevPAR = Revenu Chambres / Chambres Disponibles",
    "Taxa de Ocupação Hoteleira": "Taux d'Occupation Hôtelière",
    "Receita por Hóspede": "Revenu par Client",
    "Taxa de Ocupação Clínica / Camas": "Taux d'Occupation Clinique / Lits",
    "Pacientes Atendidos / Ano": "Patients Pris en Charge / An",
    "Receita Média por Paciente": "Revenu Moyen par Patient",
    "Tempo Médio de Espera": "Temps Moyen d'Attente",
    "Alunos Matriculados": "Étudiants Inscrits",
    "Taxa de Retenção Escolar": "Taux de Rétention Scolaire",
    "Taxa de Empregabilidade": "Taux d'Employabilité",
    "Receita Anual por Estudante": "Revenu Annuel par Étudiant",
    "Potência Instalada": "Puissance Installée",
    "Energia Produzida Anual": "Production Électrique Annuelle",
    "Capacity Factor": "Facteur de Charge",
    "LCOE = Custos Totais / Energia Produzida": "LCOE = Coûts Totaux / Énergie Produite",
    "DSCR Mínimo Energia": "DSCR Minimum Énergie",
    "Load Factor = RPK / ASK": "Coefficient de Remplissage (Load Factor)",
    "ASK (Assentos-Km Disponíveis)": "ASK (Sièges-Km Disponibles)",
    "RPK (Passageiros/Carga-Km)": "RPK (Passagers/Fret-Km)",
    "Yield Médio": "Yield Moyen",
    "CASK (Custo por ASK)": "CASK (Coût par ASK)",
    "RASK (Receita por ASK)": "RASK (Revenu par ASK)",
    "MRR (Receita Mensal Recorrente)": "Revenu Mensuel Récurrent (MRR)",
    "ARR (Receita Anual Recorrente)": "Revenu Annuel Récurrent (ARR)",
    "CAC = Marketing / Clientes Adquiridos": "Coût d'Acquisition Client (CAC)",
    "LTV = Receita Média × Vida Cliente": "Valeur Vie Client (LTV)",
    "Taxa de Churn Mensal": "Taux d'Attrition Mensuel (Churn)",
    "Burn Rate Operacional Mensal": "Burn Rate Opérationnel Mensuel",
    "Extensão da Via / Ponte": "Longueur de la Route / du Pont",
    "TMDA (Tráfego Médio Diário Anual)": "TMJA (Trafic Moyen Journalier Annuel)",
    "CAPEX Médio por Quilómetro": "CAPEX Moyen par Kilomètre",
    "Receita Anual por km": "Revenu Annuel par km",
    "Movimentação Contentores (TEU)": "Trafic Conteneurs Annuel (EVP/TEU)",
    "Carga Geral & Granel": "Fret Général & Vrac",
    "Taxa de Ocupação de Cais": "Taux d'Occupation des Quais",
    "Receita Média por TEU": "Revenu Moyen par EVP/TEU",
    "Royalty Autoridade Portuária": "Redevance Autorité Portuaire",
    "Passageiros Anuais (PAX)": "Passagers Annuels (PAX)",
    "Movimentos de Aeronaves (ATM)": "Mouvements d'Aéronefs (ATM)",
    "Quota Receita Não-Aeronáutica": "Part des Revenus Non Aéronautiques",
    "Receita Total por Passageiro": "Revenu Total par Passager",
    "Ligações Domiciliárias Activas": "Branchements Domestiques Actifs",
    "Água Facturada Anual": "Volume d'Eau Facturé Annuel",
    "Perdas Técnicas & Comerciais (NRW)": "Eau Non Facturée (NRW)",
    "CAPEX por Ligação": "CAPEX par Branchement",
    "Área Executada Ano 1": "Surface Exécutée Année 1",
    "Preço Médio Empreitada / m²": "Prix Moyen de Chantier / m²",
    "Margem Directa de Obra": "Marge Directe de Chantier",
    "Intensidade CAPEX Equipamento / m²": "Intensité CAPEX Équipements / m²",
    "Transacções Anuais": "Transactions Annuelles",
    "Ticket Médio de Compra": "Panier Moyen d'Achat",
    "Margem Bruta Comercial (1 − CMV%)": "Marge Brute Commerciale (1 − CMV%)",
    "DSCR Mínimo": "DSCR Minimum",
    "Fracções / Unidades": "Lots / Unités Locatives",
    "NOI (Net Operating Income Ano 1)": "Revenu Net d'Exploitation (NOI Année 1)",
    "Cap Rate = NOI / I0": "Taux de Capitalisation (Cap Rate)",
    "Rental Yield Bruto": "Rendement Locatif Brut",
    "Receita Operacional Ano 1": "Chiffre d'Affaires Opérationnel Année 1",
    "OPEX Operacional Ano 1": "OPEX Opérationnel Année 1",
    "Margem EBITDA Média": "Marge EBITDA Moyenne",
    "DSCR Mínimo (Meta > 1.25x)": "DSCR Minimum (Cible > 1,25x)",
}


def compute_sector_specific_kpis(
    sector: str,
    drivers: dict[str, Any] | None,
    *,
    cash_flows: dict[str, Any] | None = None,
    indicators_summary: dict[str, Any] | None = None,
    currency: str = "AOA",
    language: str = "pt",
) -> list[dict[str, Any]]:
    """Devolve os KPIs específicos calculados e respectivas fórmulas para qualquer dos 12+ sectores."""
    sec = (sector or "other").lower().strip()
    lang = normalize_report_lang(language)
    d = drivers or {}
    cf = cash_flows or {}
    ind = indicators_summary or {}

    revs = cf.get("revenue") or []
    opxs = cf.get("opex") or []
    rev_y1 = _n({"v": revs[1] if len(revs) > 1 else None}, "v", _n(ind, "vpl", 0.0))
    opex_y1 = _n({"v": opxs[1] if len(opxs) > 1 else None}, "v", 0.0)
    i0 = _n(ind, "initial_investment", _n(cf, "global_investment_i0", 0.0))
    dscr_min = ind.get("dscr_min")

    def item(key: str, label_pt: str, label_en: str, val: float | str, unit: str, formula: str) -> dict[str, Any]:
        resolved_val = trilingue(lang, "Sem Dívida", "No Debt", "Sans Dette") if val == "Sem Dívida" else val
        label_fr = _LABEL_FR_MAP.get(label_pt, translate_en_to_fr_report_text(label_en))
        f_en = _FORMULA_EN_MAP.get(formula, formula.replace(" meses", " months") if "meses" in formula else formula)
        f_fr = _FORMULA_FR_MAP.get(formula, formula.replace(" meses", " mois") if "meses" in formula else translate_en_to_fr_report_text(f_en))
        unit_en = unit.replace("/ano", "/yr").replace("/mês", "/mo").replace("/cabeça", "/head").replace("/aluno", "/student").replace("/hóspede", "/guest").replace("/ligação", "/conn").replace("/dia", "/day").replace("/noite", "/night").replace("veículos/dia", "veh/day").replace("cabeças", "heads").replace("voos/ano", "flights/yr").replace("pacientes/ano", "patients/yr").replace("alunos", "students").replace("minutos", "min").replace("ligações", "connections").replace("fracções", "units").replace("vendas/ano", "sales/yr")
        unit_fr = unit.replace("/ano", "/an").replace("/mês", "/mois").replace("/cabeça", "/tête").replace("/aluno", "/étudiant").replace("/hóspede", "/client").replace("/ligação", "/branchement").replace("/dia", "/jour").replace("/noite", "/nuit").replace("veículos/dia", "véh./jour").replace("cabeças", "têtes").replace("voos/ano", "vols/an").replace("pacientes/ano", "patients/an").replace("alunos", "étudiants").replace("minutos", "min").replace("ligações", "branchements").replace("fracções", "unités").replace("vendas/ano", "ventes/an").replace("g/t ou %", "g/t ou %").replace("un/ano", "u/an").replace("un/dia", "u/jour")
        return {
            "key": key,
            "label": trilingue(lang, label_pt, label_en, label_fr),
            "label_pt": label_pt,
            "label_en": label_en,
            "label_fr": label_fr,
            "value": round(resolved_val, 2) if isinstance(resolved_val, (int, float)) else resolved_val,
            "unit": trilingue(lang, unit, unit_en, unit_fr),
            "formula": trilingue(lang, formula, f_en, f_fr),
        }

    # 1. Agricultura
    if sec == "agriculture":
        ha = max(0.0, _n(d, "units", 50.0))
        y_ha = max(0.0, _n(d, "yield_per_unit", 4.0))
        cyc = max(1.0, _n(d, "cycles_per_year", 1.5))
        loss = max(0.0, min(90.0, _n(d, "loss_rate_pct", 8.0)))
        price = max(0.0, _n(d, "unit_price_aoa", 250000.0))
        tons_gross = ha * y_ha * cyc
        tons_net = tons_gross * (1.0 - loss / 100.0)
        rec = rev_y1 if rev_y1 > 0 else tons_net * price
        rec_ha = rec / ha if ha > 0 else 0.0
        return [
            item("hectares", "Hectares Cultivados", "Cultivated Hectares", ha, "ha", "Área produtiva (ha)"),
            item("yield_per_ha", "Produção por Hectare", "Yield per Hectare", y_ha, "ton/ha", "Produtividade agronómica por ciclo"),
            item("tons_total", "Toneladas Vendáveis", "Sellable Tonnage", tons_net, "ton/ano", "Hectares × Produtividade × Ciclos × (1 − Perdas%)"),
            item("post_harvest_loss", "Perdas Pós-Colheita", "Post-Harvest Losses", loss, "%", "Quebra técnica entre colheita e escoamento"),
            item("revenue_per_ha", "Receita por Hectare", "Revenue per Hectare", rec_ha, f"{currency}/ha", "Receita Anual / Hectares"),
            item("agri_revenue", "Receita = Toneladas × Preço/Ton", "Revenue = Tons × Price/Ton", rec, currency, "Toneladas × Preço/Tonelada"),
        ]

    # 2. Pecuária
    if sec == "livestock":
        heads = max(0.0, _n(d, "units", 300.0))
        avg_wt = max(0.0, _n(d, "yield_per_unit", 220.0))
        cyc = max(1.0, _n(d, "cycles_per_year", 1.0))
        mort = max(0.0, min(90.0, _n(d, "loss_rate_pct", 5.0)))
        repro = max(0.0, _n(d, "reproduction_rate_pct", 82.0))
        price_animal = max(0.0, _n(d, "unit_price_aoa", 180000.0))
        rec_total = rev_y1 if rev_y1 > 0 else heads * avg_wt * cyc * (1.0 - mort / 100.0) * price_animal
        rec_animal = rec_total / heads if heads > 0 else price_animal
        return [
            item("heads", "Efectivo (Cabeças)", "Herd Size (Heads)", heads, "cabeças", "Número de animais em produção"),
            item("mortality_rate", "Taxa de Mortalidade", "Mortality Rate", mort, "%", "Perda biológica anual do efectivo"),
            item("reproduction_rate", "Taxa de Reprodução / Natalidade", "Reproduction Rate", repro, "%", "Taxa anual de nascimentos viáveis"),
            item("avg_weight", "Peso Médio de Abate/Saída", "Average Weight", avg_wt, "kg/un", "Peso vivo/carcaça médio por animal"),
            item("revenue_per_animal", "Receita por Animal", "Revenue per Animal", rec_animal, f"{currency}/cabeça", "Receita Total / Cabeças"),
        ]

    # 3. Pescas & Aquacultura
    if sec == "fisheries":
        boats = max(0.0, _n(d, "units", 6.0))
        y_unit = max(0.0, _n(d, "yield_per_unit", 45.0))
        cyc = max(1.0, _n(d, "cycles_per_year", 10.0))
        loss = max(0.0, min(90.0, _n(d, "loss_rate_pct", 4.0)))
        price_ton = max(0.0, _n(d, "unit_price_aoa", 850000.0))
        cap_anual = _n(d, "annual_catch_ton", boats * y_unit * cyc * 0.7)
        aqua_anual = _n(d, "aquaculture_ton", boats * y_unit * cyc * 0.3)
        tons = (cap_anual + aqua_anual) * (1.0 - loss / 100.0)
        rec_total = rev_y1 if rev_y1 > 0 else tons * price_ton
        rec_ton = rec_total / tons if tons > 0 else price_ton
        return [
            item("annual_catch", "Captura Anual", "Annual Wild Catch", cap_anual, "ton/ano", "Embarcações × Captura Média × Saídas"),
            item("aquaculture_prod", "Produção em Aquacultura", "Aquaculture Output", aqua_anual, "ton/ano", "Tanques/Gaiolas × Densidade × Ciclos"),
            item("total_tons", "Toneladas Totais Vendáveis", "Total Sellable Tonnage", tons, "ton/ano", "(Captura + Aquacultura) × (1 − Quebra%)"),
            item("revenue_per_ton", "Receita por Tonelada", "Revenue per Ton", rec_ton, f"{currency}/ton", "Receita Total / Toneladas"),
        ]

    # 4. Mineração
    if sec == "mining":
        fronts = max(0.0, _n(d, "units", 4.0))
        y_f = max(0.0, _n(d, "yield_per_unit", 250.0))
        camp = max(1.0, _n(d, "cycles_per_year", 10.0))
        loss = max(0.0, min(90.0, _n(d, "loss_rate_pct", 5.0)))
        prod = fronts * y_f * camp * (1.0 - loss / 100.0)
        reserves = max(prod, _n(d, "reserves_ton", prod * 12.0))
        resources = max(reserves, _n(d, "resources_ton", reserves * 1.45))
        grade = _n(d, "ore_grade", 2.8)
        cash_cost = _n(d, "cash_cost_aoa", _n(d, "unit_cost_aoa", 8500.0))
        aisc = _n(d, "aisc_aoa", round(cash_cost * 1.28, 2))
        return [
            item("reserves", "Reservas Provadas", "Proven Reserves", reserves, "ton", "Reservas economicamente lavráveis"),
            item("resources", "Recursos Minerais Totais", "Mineral Resources", resources, "ton", "Recursos medidos + indicados"),
            item("grade", "Grade / Teor Médio", "Average Ore Grade", grade, "g/t ou %", "Concentração mineral útil por tonelada"),
            item("production", "Produção Anual Vendável", "Annual Production", prod, "ton/ano", "Frentes × Volume × Campanhas × (1 − Refugo%)"),
            item("cash_cost", "Cash Cost (C1)", "Cash Cost (C1)", cash_cost, f"{currency}/ton", "Custo operacional directo de extracção e tratamento"),
            item("aisc", "AISC (All-In Sustaining Cost)", "AISC", aisc, f"{currency}/ton", "Cash Cost + CAPEX sustentação + G&A + Royalties"),
        ]

    # 5. Agroindústria & 6. Indústria
    if sec in ("agroindustry", "manufacturing"):
        cap = max(0.0, _n(d, "capacity_units", 100000.0))
        util = max(0.0, min(100.0, _n(d, "utilization_pct", 65.0)))
        bom = max(0.0, _n(d, "bom_unit_cost_aoa", 750.0))
        waste = max(0.0, min(50.0, _n(d, "waste_rate_pct", 4.0)))
        fixed = max(0.0, _n(d, "fixed_opex_annual", 12000000.0))
        output_final = cap * (util / 100.0)
        ind_costs = opex_y1 if opex_y1 > 0 else (output_final * bom * (1.0 + waste / 100.0) + fixed)
        if sec == "agroindustry":
            raw_req = output_final * (1.0 + waste / 100.0)
            return [
                item("raw_material", "Matéria-Prima Agrícola Processada", "Raw Material Input", raw_req, "un/ano", "Produção Final × (1 + Quebra Técnica%)"),
                item("installed_capacity", "Capacidade Instalada", "Installed Capacity", cap, "un/ano", "Capacidade nominal da linha agroindustrial"),
                item("utilization_rate", "Taxa de Utilização", "Utilization Rate", util, "%", "Capacidade Utilizada / Capacidade Instalada"),
                item("final_production", "Produção Final Acabada", "Final Processed Output", output_final, "un/ano", "Capacidade Instalada × Taxa Utilização"),
            ]
        avail = max(0.0, min(100.0, _n(d, "availability_pct", 90.0)))
        perf = max(0.0, min(100.0, _n(d, "performance_pct", 88.0)))
        qual = max(0.0, min(100.0, _n(d, "quality_pct", 96.0)))
        oee = (avail / 100.0) * (perf / 100.0) * (qual / 100.0) * 100.0
        throughput = output_final / 300.0
        return [
            item("oee", "OEE (Disponibilidade × Performance × Qualidade)", "OEE", oee, "%", f"{avail:.0f}% × {perf:.0f}% × {qual:.0f}%"),
            item("throughput", "Throughput Médio Diário", "Daily Throughput", throughput, "un/dia", "Produção Anual / 300 dias úteis"),
            item("capacity", "Capacidade Instalada Anual", "Installed Capacity", cap, "un/ano", "Capacidade nominal fabril"),
            item("industrial_costs", "Custos Industriais Anuais", "Industrial Costs", ind_costs, f"{currency}/ano", "BOM + Desperdício Técnico + Custos Fixos"),
        ]

    # 7. Turismo e Hotelaria
    if sec == "tourism":
        rooms = max(1.0, _n(d, "volume_units", 25.0))
        occ_nights = max(0.0, _n(d, "occupancy_or_freq", 210.0))
        adr = max(0.0, _n(d, "avg_ticket_aoa", 45000.0))
        occ_rate = min(100.0, (occ_nights / 365.0) * 100.0)
        room_rev = rev_y1 if rev_y1 > 0 else (rooms * occ_nights * adr)
        revpar = room_rev / (rooms * 365.0)
        guests = rooms * occ_nights * 1.4
        rev_guest = room_rev / guests if guests > 0 else adr
        return [
            item("adr", "ADR (Tarifa Média Diária)", "Average Daily Rate (ADR)", adr, currency, "Receita de Alojamento / Diárias Vendidas"),
            item("revpar", "RevPAR = Receita Quartos / Quartos Disponíveis", "RevPAR", revpar, f"{currency}/noite", "ADR × Taxa de Ocupação"),
            item("occupancy_rate", "Taxa de Ocupação Hoteleira", "Occupancy Rate", occ_rate, "%", "Diárias Ocupadas / 365 dias"),
            item("revenue_per_guest", "Receita por Hóspede", "Revenue per Guest", rev_guest, f"{currency}/hóspede", "Receita Total / Número Estimado de Hóspedes"),
        ]

    # 8. Saúde
    if sec == "health":
        patients_mo = max(0.0, _n(d, "volume_units", 450.0))
        months = max(1.0, _n(d, "occupancy_or_freq", 12.0))
        ticket = max(0.0, _n(d, "avg_ticket_aoa", 22000.0))
        occ_pct = max(0.0, min(100.0, _n(d, "clinic_occupancy_pct", 74.0)))
        wait_min = max(1.0, _n(d, "wait_time_minutes", 18.0))
        patients_yr = patients_mo * months
        return [
            item("occupancy_rate", "Taxa de Ocupação Clínica / Camas", "Clinical Occupancy Rate", occ_pct, "%", "Capacidade utilizada / Capacidade instalada"),
            item("patients_year", "Pacientes Atendidos / Ano", "Annual Patients", patients_yr, "pacientes/ano", "Pacientes/mês × Meses de operação"),
            item("revenue_per_patient", "Receita Média por Paciente", "Revenue per Patient", ticket, currency, "Receita Total / Pacientes Anuais"),
            item("wait_time", "Tempo Médio de Espera", "Average Wait Time", wait_min, "minutos", "SLA médio entre triagem e atendimento"),
        ]

    # 9. Educação
    if sec == "education":
        students = max(1.0, _n(d, "volume_units", 300.0))
        months = max(1.0, _n(d, "occupancy_or_freq", 11.0))
        tuition = max(0.0, _n(d, "avg_ticket_aoa", 35000.0))
        retention = max(0.0, min(100.0, _n(d, "retention_rate_pct", 91.0)))
        employability = max(0.0, min(100.0, _n(d, "employability_rate_pct", 78.0)))
        rev_student = (rev_y1 / students) if rev_y1 > 0 else (months * tuition)
        return [
            item("students", "Alunos Matriculados", "Enrolled Students", students, "alunos", "Capacidade lectiva preenchida"),
            item("retention_rate", "Taxa de Retenção Escolar", "Retention Rate", retention, "%", "Alunos renovados / Alunos matriculados"),
            item("employability", "Taxa de Empregabilidade", "Employability Rate", employability, "%", "Diplomados colocados em 6 meses"),
            item("revenue_per_student", "Receita Anual por Estudante", "Revenue per Student", rev_student, f"{currency}/aluno", "Propina Mensal × Meses Lectivos"),
        ]

    # 10. Energia
    if sec == "energy":
        kwh_yr = max(1.0, _n(d, "capacity_units", 500000.0) * (max(0.0, min(100.0, _n(d, "utilization_pct", 82.0))) / 100.0))
        mwh_yr = kwh_yr / 1000.0
        cap_factor = max(0.0, min(100.0, _n(d, "capacity_factor_pct", _n(d, "utilization_pct", 24.0))))
        mw = max(0.05, _n(d, "capacity_mw", round(mwh_yr / (8760.0 * max(0.01, cap_factor / 100.0)), 3)))
        horizon = max(1, len(revs) - 1 if len(revs) > 1 else 10)
        tot_opex_life = sum(float(x) for x in opxs[1:]) if len(opxs) > 1 else (opex_y1 * horizon)
        tot_costs = i0 + tot_opex_life
        lcoe = tot_costs / (kwh_yr * horizon) if kwh_yr > 0 else 0.0
        return [
            item("capacity_mw", "Potência Instalada", "Installed Power", mw, "MW", "Capacidade nominal da central"),
            item("annual_mwh", "Energia Produzida Anual", "Annual Generation", mwh_yr, "MWh/ano", "MW × 8.760h × Capacity Factor"),
            item("capacity_factor", "Capacity Factor", "Capacity Factor", cap_factor, "%", "Energia Real / Energia Máxima Teórica"),
            item("lcoe", "LCOE = Custos Totais / Energia Produzida", "LCOE", lcoe, f"{currency}/kWh", "(CAPEX + OPEX Vida Útil) / Total kWh"),
            item("dscr", "DSCR Mínimo Energia", "Minimum DSCR", float(dscr_min) if dscr_min is not None else "Sem Dívida", "x", "CFADS / Serviço da Dívida (Meta > 1.25x)"),
        ]

    # 11. Aviação e Transportes
    if sec == "transport":
        vehicles = max(1.0, _n(d, "volume_units", 6.0))
        trips = max(1.0, _n(d, "occupancy_or_freq", 120.0))
        fare = max(0.0, _n(d, "avg_ticket_aoa", 150000.0))
        ask = max(1.0, _n(d, "ask_km", vehicles * trips * 450.0 * 40.0))
        rpk = max(0.0, _n(d, "rpk_km", ask * 0.78))
        load_factor = min(100.0, (rpk / ask) * 100.0) if ask > 0 else 0.0
        rec = rev_y1 if rev_y1 > 0 else (vehicles * trips * fare)
        tot_opex = opex_y1 if opex_y1 > 0 else (rec * 0.45)
        yield_val = rec / rpk if rpk > 0 else 0.0
        cask = tot_opex / ask if ask > 0 else 0.0
        rask = rec / ask if ask > 0 else 0.0
        return [
            item("load_factor", "Load Factor = RPK / ASK", "Load Factor", load_factor, "%", "Passageiros-Km / Assentos-Km Disponíveis"),
            item("ask", "ASK (Assentos-Km Disponíveis)", "ASK", ask, "ASK", "Capacidade × Distância Total"),
            item("rpk", "RPK (Passageiros/Carga-Km)", "RPK", rpk, "RPK", "Tráfego Pago × Distância"),
            item("yield", "Yield Médio", "Passenger/Freight Yield", yield_val, f"{currency}/RPK", "Receita / RPK"),
            item("cask", "CASK (Custo por ASK)", "CASK", cask, f"{currency}/ASK", "Custos Operacionais / ASK"),
            item("rask", "RASK (Receita por ASK)", "RASK", rask, f"{currency}/ASK", "Receita Operacional / ASK"),
        ]

    # 12. Tecnologia / Fintech
    if sec == "technology":
        subs = max(1.0, _n(d, "volume_units", 200.0))
        arpu = max(0.0, _n(d, "avg_ticket_aoa", 45000.0))
        mrr = subs * arpu
        arr = mrr * 12.0
        churn_pct = max(0.5, min(95.0, _n(d, "churn_rate_pct", 3.5)))
        life_months = _n(d, "customer_lifetime_months", round(100.0 / churn_pct, 1))
        ltv = arpu * life_months
        mkt_spend = max(0.0, _n(d, "marketing_spend_aoa", arr * 0.18))
        acquired = max(1.0, _n(d, "acquired_customers", subs * 0.35))
        cac = mkt_spend / acquired
        fixed_mo = max(0.0, _n(d, "fixed_opex_annual", 18000000.0)) / 12.0
        dir_pct = max(0.0, min(95.0, _n(d, "direct_cost_pct", 18.0))) / 100.0
        gross_burn = (mrr * dir_pct) + fixed_mo
        return [
            item("mrr", "MRR (Receita Mensal Recorrente)", "Monthly Recurring Revenue", mrr, currency, "Clientes Activos × ARPU Mensal"),
            item("arr", "ARR (Receita Anual Recorrente)", "Annual Recurring Revenue", arr, currency, "MRR × 12"),
            item("cac", "CAC = Marketing / Clientes Adquiridos", "Customer Acquisition Cost", cac, currency, "Despesa Marketing / Novos Clientes"),
            item("ltv", "LTV = Receita Média × Vida Cliente", "Customer Lifetime Value", ltv, currency, f"ARPU × {life_months:.1f} meses"),
            item("churn", "Taxa de Churn Mensal", "Monthly Churn Rate", churn_pct, "%/mês", "Cancelamentos / Base Inicial"),
            item("burn_rate", "Burn Rate Operacional Mensal", "Monthly Burn Rate", gross_burn, f"{currency}/mês", "Saídas mensais de tesouraria (OPEX + Infra)"),
        ]

    # 13. Estradas & Pontes
    if sec == "roads_bridges":
        km = max(0.1, _n(d, "length_km", 45.0))
        aadt = max(0.0, _n(d, "aadt_vehicles", 4500.0))
        toll = max(0.0, _n(d, "toll_tariff_aoa", 1200.0))
        capex_km = i0 / km if km > 0 else i0
        annual_traffic = aadt * 365.0
        rec = rev_y1 if rev_y1 > 0 else annual_traffic * toll
        return [
            item("length_km", "Extensão da Via / Ponte", "Corridor Length", km, "km", "Extensão total pavimentada / obra de arte"),
            item("aadt", "TMDA (Tráfego Médio Diário Anual)", "AADT (Daily Traffic)", aadt, "veículos/dia", "Contagem diária ponderada ligeiros + pesados"),
            item("capex_per_km", "CAPEX Médio por Quilómetro", "CAPEX per km", capex_km, f"{currency}/km", "Investimento Global I0 / Extensão (km)"),
            item("revenue_per_km", "Receita Anual por km", "Annual Revenue per km", rec / km, f"{currency}/km/ano", "Receita Portagens + Disponibilidade / km"),
        ]

    # 14. Portos & Terminais Marítimos
    if sec == "ports_maritime":
        teu = max(0.0, _n(d, "teu_annual", 85000.0))
        bulk = max(0.0, _n(d, "bulk_tons_annual", 350000.0))
        berth_occ = max(0.0, min(100.0, _n(d, "berth_occupancy_pct", 68.0)))
        royalty_pct = max(0.0, _n(d, "concession_royalty_pct", 8.0))
        rev_teu = rev_y1 / teu if teu > 0 else _n(d, "tariff_per_teu_aoa", 145000.0)
        return [
            item("teu_annual", "Movimentação Contentores (TEU)", "Annual Container Throughput", teu, "TEU/ano", "Volume anual movimentado no terminal"),
            item("bulk_tons", "Carga Geral & Granel", "Bulk & General Cargo", bulk, "ton/ano", "Tonelagem anual não contentorizada"),
            item("berth_occupancy", "Taxa de Ocupação de Cais", "Berth Occupancy Rate", berth_occ, "%", "Horas navio atracado / Disponibilidade de cais"),
            item("revenue_per_teu", "Receita Média por TEU", "Revenue per TEU", rev_teu, f"{currency}/TEU", "Receita Operacional / TEUs"),
            item("royalty", "Royalty Autoridade Portuária", "Concession Royalty", royalty_pct, "%", "% sobre receita bruta de concessão"),
        ]

    # 15. Aeroportos
    if sec == "airports":
        pax = max(1.0, _n(d, "annual_passengers_pax", 650000.0))
        aero = max(0.0, _n(d, "aero_fee_per_pax_aoa", 24000.0))
        non_aero = max(0.0, _n(d, "non_aero_rev_per_pax_aoa", 11000.0))
        non_aero_share = (non_aero / (aero + non_aero) * 100.0) if (aero + non_aero) > 0 else 0.0
        atm = max(1.0, _n(d, "atm_movements", round(pax / 115.0)))
        return [
            item("annual_pax", "Passageiros Anuais (PAX)", "Annual Passengers (PAX)", pax, "PAX/ano", "Embarques + desembarques totais"),
            item("atm", "Movimentos de Aeronaves (ATM)", "Air Traffic Movements (ATM)", atm, "voos/ano", "Aterragens e descolagens anuais"),
            item("non_aero_share", "Quota Receita Não-Aeronáutica", "Non-Aeronautical Share", non_aero_share, "%", "Retalho/Duty-Free/Estacionamento / Receita Total"),
            item("rev_per_pax", "Receita Total por Passageiro", "Total Revenue per PAX", aero + non_aero, f"{currency}/PAX", "Taxa Aeronáutica + Receita Comercial / PAX"),
        ]

    # 16. Água & Saneamento
    if sec == "water_sanitation":
        conns = max(1.0, _n(d, "connections_count", 25000.0))
        m3_day = max(0.0, _n(d, "daily_m3_per_conn", 0.65))
        nrw = max(0.0, min(80.0, _n(d, "non_revenue_water_pct", 24.0)))
        prod_m3 = conns * m3_day * 365.0
        billed_m3 = prod_m3 * (1.0 - nrw / 100.0)
        return [
            item("connections", "Ligações Domiciliárias Activas", "Active Connections", conns, "ligações", "Contadores / ligações servidas pela rede"),
            item("billed_m3", "Água Facturada Anual", "Annual Billed Water", billed_m3, "m³/ano", "Volume Produzido × (1 − Perdas NRW%)"),
            item("nrw_pct", "Perdas Técnicas & Comerciais (NRW)", "Non-Revenue Water (NRW)", nrw, "%", "(Produzido − Facturado) / Produzido"),
            item("capex_conn", "CAPEX por Ligação", "CAPEX per Connection", i0 / conns, f"{currency}/ligação", "Investimento Global / N.º Ligações"),
        ]

    # 17. Construção Civil & Obras Públicas
    if sec == "construction":
        cap_sqm = max(1.0, _n(d, "capacity_units", 8000.0))
        util = max(0.0, min(100.0, _n(d, "utilization_pct", 70.0)))
        exec_sqm = cap_sqm * (util / 100.0)
        price_sqm = max(0.0, _n(d, "unit_price_aoa", 180000.0))
        cost_sqm = max(0.0, _n(d, "bom_unit_cost_aoa", 105000.0))
        gross_m = ((price_sqm - cost_sqm) / price_sqm * 100.0) if price_sqm > 0 else 0.0
        return [
            item("exec_sqm", "Área Executada Ano 1", "Executed Area Y1", exec_sqm, "m²/ano", "Capacidade de Obra × Taxa Execução"),
            item("price_sqm", "Preço Médio Empreitada / m²", "Contract Price / sqm", price_sqm, f"{currency}/m²", "Facturação Média por m² construído"),
            item("gross_margin_obra", "Margem Directa de Obra", "Project Gross Margin", gross_m, "%", "(Preço/m² − Materiais/Subemp.) / Preço/m²"),
            item("capex_sqm", "Intensidade CAPEX Equipamento / m²", "Equipment CAPEX / sqm", i0 / exec_sqm if exec_sqm > 0 else 0.0, f"{currency}/m²", "CAPEX Estaleiro & Frota / Área Anual"),
        ]

    # 18. Retalho & Comércio
    if sec == "retail":
        cmv = max(0.0, _n(d, "direct_cost_pct", 62.0))
        ticket = max(0.0, _n(d, "avg_ticket_aoa", 18000.0))
        tx_mo = max(1.0, _n(d, "volume_units", 1200.0))
        gross_margin = max(0.0, 100.0 - cmv)
        return [
            item("tx_annual", "Transacções Anuais", "Annual Transactions", tx_mo * 12.0, "vendas/ano", "Clientes/mês × 12 meses"),
            item("avg_ticket", "Ticket Médio de Compra", "Average Basket Size", ticket, currency, "Receita Bruta / Transacções"),
            item("gross_margin", "Margem Bruta Comercial (1 − CMV%)", "Commercial Gross Margin", gross_margin, "%", "100% − Custo Mercadorias Vendidas%"),
            item("dscr_min", "DSCR Mínimo", "Minimum DSCR", float(dscr_min) if dscr_min is not None else "Sem Dívida", "x", "CFADS / Serviço da Dívida"),
        ]

    # 19. Imobiliário
    if sec == "real_estate":
        units = max(1.0, _n(d, "volume_units", 20.0))
        noi = max(0.0, rev_y1 - opex_y1)
        cap_rate = (noi / i0 * 100.0) if i0 > 0 else 0.0
        gross_yield = (rev_y1 / i0 * 100.0) if i0 > 0 else 0.0
        return [
            item("units", "Fracções / Unidades", "Leasable Units", units, "fracções", "Inventário imobiliário total"),
            item("noi", "NOI (Net Operating Income Ano 1)", "Net Operating Income", noi, currency, "Receita Operacional − OPEX Predial"),
            item("cap_rate", "Cap Rate = NOI / I0", "Capitalisation Rate", cap_rate, "%", "NOI Anual / Investimento Total I0"),
            item("gross_yield", "Rental Yield Bruto", "Gross Rental Yield", gross_yield, "%", "Renda Bruta Anual / Investimento I0"),
        ]

    # 20. Serviços B2B & Outros
    return [
        item("year1_revenue", "Receita Operacional Ano 1", "Year-1 Operating Revenue", rev_y1, currency, "Derivada dos drivers operacionais SSOT"),
        item("year1_opex", "OPEX Operacional Ano 1", "Year-1 OPEX", opex_y1, currency, "Custos Variáveis + Custos Fixos"),
        item("ebitda_margin", "Margem EBITDA Média", "Average EBITDA Margin", _n(ind, "ebitda_margin", 0.0), "%", "EBITDA / Receita"),
        item("dscr_min", "DSCR Mínimo (Meta > 1.25x)", "Minimum DSCR", float(dscr_min) if dscr_min is not None else "Sem Dívida", "x", "CFADS / Serviço da Dívida"),
    ]
