"""Dynamic Sector Template Registry (Phase 4).

Provides declarative, sector-specific operational templates across all 14 ProjectSector
domains while preserving canonical driver keys expected by compute_operational_projections
in sector_drivers.py.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from app.domain.catalog.sector_drivers import SECTOR_TIER_MAP, resolve_sector_tier

FieldType = Literal["number", "percentage", "integer", "currency"]
SectorTier = Literal["primary", "secondary", "tertiary", "quaternary"]


@dataclass(frozen=True)
class SectorFieldSpec:
    """Typed specification for one operational driver input in a sector template."""

    key: str
    label_pt: str
    label_en: str
    field_type: FieldType
    unit: str
    default: float
    min_value: float = 0.0
    max_value: float | None = None
    required: bool = True
    help_pt: str = ""
    help_en: str = ""


@dataclass(frozen=True)
class SectorTemplateSpec:
    """Declarative template contract binding a sector to operational drivers & SSOT rules."""

    template_id: str
    sector: str
    sector_tier: SectorTier
    label_pt: str
    label_en: str
    supported_sectors: tuple[str, ...]
    default_horizon_years: int
    regulatory_frameworks: tuple[str, ...]
    operational_fields: tuple[SectorFieldSpec, ...]
    revenue_formula_pt: str = ""
    revenue_formula_en: str = ""
    opex_formula_pt: str = ""
    opex_formula_en: str = ""
    capex_categories: tuple[str, ...] = ()
    opex_categories: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


def _primary_fields(
    *,
    units_pt: str,
    units_en: str,
    units_unit: str,
    units_def: float,
    yield_pt: str,
    yield_en: str,
    yield_unit: str,
    yield_def: float,
    cycles_pt: str,
    cycles_en: str,
    cycles_def: float,
    loss_pt: str,
    loss_en: str,
    loss_def: float,
    price_pt: str,
    price_en: str,
    price_unit: str,
    price_def: float,
    cost_pt: str,
    cost_en: str,
    cost_unit: str,
    cost_def: float,
) -> tuple[SectorFieldSpec, ...]:
    return (
        SectorFieldSpec("units", units_pt, units_en, "number", units_unit, units_def, 0.0),
        SectorFieldSpec("yield_per_unit", yield_pt, yield_en, "number", yield_unit, yield_def, 0.0),
        SectorFieldSpec("cycles_per_year", cycles_pt, cycles_en, "number", "ciclos/ano", cycles_def, 1.0, 12.0),
        SectorFieldSpec("loss_rate_pct", loss_pt, loss_en, "percentage", "%", loss_def, 0.0, 90.0),
        SectorFieldSpec("unit_price_aoa", price_pt, price_en, "currency", price_unit, price_def, 0.0),
        SectorFieldSpec("unit_cost_aoa", cost_pt, cost_en, "currency", cost_unit, cost_def, 0.0),
        SectorFieldSpec("fixed_opex_annual", "OPEX Fixo Anual Adicional", "Additional Annual Fixed OPEX", "currency", "AOA/ano", 0.0, 0.0, required=False),
    )


def _secondary_fields(
    *,
    cap_pt: str,
    cap_en: str,
    cap_unit: str,
    cap_def: float,
    util_def: float,
    price_pt: str,
    price_en: str,
    price_unit: str,
    price_def: float,
    bom_pt: str,
    bom_en: str,
    bom_unit: str,
    bom_def: float,
    waste_def: float,
    fixed_def: float,
) -> tuple[SectorFieldSpec, ...]:
    return (
        SectorFieldSpec("capacity_units", cap_pt, cap_en, "number", cap_unit, cap_def, 0.0),
        SectorFieldSpec("utilization_pct", "Taxa de Utilização Ano 1", "Year-1 Utilization Rate", "percentage", "%", util_def, 0.0, 100.0),
        SectorFieldSpec("unit_price_aoa", price_pt, price_en, "currency", price_unit, price_def, 0.0),
        SectorFieldSpec("bom_unit_cost_aoa", bom_pt, bom_en, "currency", bom_unit, bom_def, 0.0),
        SectorFieldSpec("waste_rate_pct", "Quebras / Desperdício Técnico", "Technical Waste Rate", "percentage", "%", waste_def, 0.0, 50.0),
        SectorFieldSpec("fixed_opex_annual", "Custos Fixos Operacionais Anuais", "Annual Fixed Costs", "currency", "AOA/ano", fixed_def, 0.0),
    )


def _tertiary_fields(
    *,
    vol_pt: str,
    vol_en: str,
    vol_unit: str,
    vol_def: float,
    freq_pt: str,
    freq_en: str,
    freq_unit: str,
    freq_def: float,
    ticket_pt: str,
    ticket_en: str,
    ticket_def: float,
    direct_pt: str,
    direct_en: str,
    direct_def: float,
    fixed_def: float,
    wht_def: float = 0.0,
) -> tuple[SectorFieldSpec, ...]:
    return (
        SectorFieldSpec("volume_units", vol_pt, vol_en, "number", vol_unit, vol_def, 0.0),
        SectorFieldSpec("occupancy_or_freq", freq_pt, freq_en, "number", freq_unit, freq_def, 0.0),
        SectorFieldSpec("avg_ticket_aoa", ticket_pt, ticket_en, "currency", "AOA", ticket_def, 0.0),
        SectorFieldSpec("direct_cost_pct", direct_pt, direct_en, "percentage", "%", direct_def, 0.0, 95.0),
        SectorFieldSpec("fixed_opex_annual", "OPEX Fixo Anual (Equipa, Renda, TI)", "Annual Fixed OPEX", "currency", "AOA/ano", fixed_def, 0.0),
        SectorFieldSpec("withholding_tax_pct", "Retenção na Fonte / Encargo Receita", "Withholding Tax Rate", "percentage", "%", wht_def, 0.0, 20.0, required=False),
    )


_SECTOR_TEMPLATES: dict[str, SectorTemplateSpec] = {
    "agriculture": SectorTemplateSpec(
        template_id="agriculture_v1",
        sector="agriculture",
        sector_tier="primary",
        label_pt="Agricultura & Culturas Vegetais",
        label_en="Agriculture & Crop Production",
        supported_sectors=("agriculture",),
        default_horizon_years=7,
        regulatory_frameworks=("IAS 41 (Activos Biológicos)", "Aviso BNA 10/2020", "FADA / PAC", "PGC Angolano"),
        revenue_formula_pt="Hectares × Produção/ha × Safras × (1 − Perdas%) × Preço/Ton (Toneladas × Preço/Tonelada)",
        revenue_formula_en="Hectares × Yield/ha × Cycles × (1 − Loss%) × Price/Ton",
        opex_formula_pt="Produção bruta × Custo directo/ton + OPEX fixo anual",
        opex_formula_en="Gross production × Direct cost/ton + Annual fixed OPEX",
        operational_fields=_primary_fields(
            units_pt="Hectares Cultivados", units_en="Cultivated Hectares", units_unit="ha", units_def=50.0,
            yield_pt="Produção por Hectare", yield_en="Yield per Hectare", yield_unit="ton/ha", yield_def=4.0,
            cycles_pt="Safras / Ciclos por Ano", cycles_en="Harvests per Year", cycles_def=1.5,
            loss_pt="Perdas Pós-Colheita", loss_en="Post-Harvest Loss Rate", loss_def=8.0,
            price_pt="Preço por Tonelada", price_en="Price per Ton", price_unit="AOA/ton", price_def=250000.0,
            cost_pt="Custo Directo Agrícola", cost_en="Direct Farming Cost", cost_unit="AOA/ton", cost_def=120000.0,
        ),
        capex_categories=("Terreno e Desmatação", "Tractores e Alfaias", "Irrigação Solar / Bombagem", "Armazém / Silo"),
        opex_categories=("Sementes e Fertilizantes", "Mão-de-obra Rural", "Combustível", "Assistência Agronómica"),
    ),
    "livestock": SectorTemplateSpec(
        template_id="livestock_v1",
        sector="livestock",
        sector_tier="primary",
        label_pt="Pecuária, Bovinicultura & Avicultura",
        label_en="Livestock & Animal Farming",
        supported_sectors=("livestock",),
        default_horizon_years=7,
        regulatory_frameworks=("IAS 41 (Activos Biológicos)", "FADA / PAC", "Inspecção Veterinária", "PGC Angolano"),
        revenue_formula_pt="Cabeças × Peso Médio × Ciclos × (1 − Taxa Mortalidade%) × Receita/Unidade",
        revenue_formula_en="Heads × Avg Weight × Cycles × (1 − Mortality%) × Unit Price",
        opex_formula_pt="Efectivo bruto × Custo Alimentação/Maneio + OPEX Fixo Pecuário",
        opex_formula_en="Herd × Feed/Vet Cost + Fixed Ranch OPEX",
        operational_fields=_primary_fields(
            units_pt="Efectivo (Cabeças)", units_en="Herd Size (Heads)", units_unit="cabeças", units_def=300.0,
            yield_pt="Peso Médio / Rendimento", yield_en="Average Weight / Yield", yield_unit="un/kg", yield_def=1.0,
            cycles_pt="Ciclos de Venda / Ano", cycles_en="Sales Cycles / Year", cycles_def=1.0,
            loss_pt="Taxa de Mortalidade", loss_en="Mortality Rate", loss_def=5.0,
            price_pt="Receita por Animal", price_en="Revenue per Animal", price_unit="AOA/cabeça", price_def=180000.0,
            cost_pt="Custo Maneio/Ração por Animal", cost_en="Feed & Vet Cost per Animal", cost_unit="AOA/cabeça", cost_def=92000.0,
        ) + (
            SectorFieldSpec("reproduction_rate_pct", "Taxa de Reprodução (%)", "Reproduction Rate (%)", "percentage", "%", 82.0, 0.0, 200.0, required=False),
        ),
        capex_categories=("Currais e Instalações", "Efectivo Reprodutor", "Furo / Bebedouros", "Sala de Ordenha / Frio"),
        opex_categories=("Ração Animal", "Sanidade & Vacinas", "Tratadores", "Energia & Água"),
    ),
    "fisheries": SectorTemplateSpec(
        template_id="fisheries_v1",
        sector="fisheries",
        sector_tier="primary",
        label_pt="Pescas Marítimas & Aquacultura",
        label_en="Fisheries & Aquaculture",
        supported_sectors=("fisheries",),
        default_horizon_years=7,
        regulatory_frameworks=("MINPERMAR / Quotas Pesca", "Cadeia de Frio HACCP", "FADA / BDA", "PGC Angolano"),
        revenue_formula_pt="Embarcações/Tanques × Toneladas/Ciclo × Ciclos × (1 − Quebra Frio%) × Receita/Tonelada",
        revenue_formula_en="Vessels/Ponds × Tons/Cycle × Cycles × (1 − ColdLoss%) × Price/Ton",
        opex_formula_pt="Captura total × Custo Frota/Ração + OPEX Fixo Porto/Frio",
        opex_formula_en="Total catch × Vessel/Feed Cost + Port/Cold Chain OPEX",
        operational_fields=_primary_fields(
            units_pt="Embarcações / Tanques", units_en="Vessels / Aquaculture Ponds", units_unit="unidades", units_def=6.0,
            yield_pt="Produção por Unidade/Ciclo", yield_en="Yield per Unit/Cycle", yield_unit="ton/ciclo", yield_def=4.5,
            cycles_pt="Marés / Ciclos por Ano", cycles_en="Trips / Cycles per Year", cycles_def=10.0,
            loss_pt="Quebra Pós-Captura (%)", loss_en="Post-Catch Loss (%)", loss_def=4.0,
            price_pt="Receita por Tonelada", price_en="Revenue per Ton", price_unit="AOA/ton", price_def=850000.0,
            cost_pt="Custo Captura/Ração por Tonelada", cost_en="Harvest/Feed Cost per Ton", cost_unit="AOA/ton", cost_def=420000.0,
        ) + (
            SectorFieldSpec("annual_catch_ton", "Captura Anual (ton)", "Annual Wild Catch (ton)", "number", "ton/ano", 180.0, 0.0, required=False),
            SectorFieldSpec("aquaculture_ton", "Produção Aquacultura (ton)", "Aquaculture Production (ton)", "number", "ton/ano", 80.0, 0.0, required=False),
        ),
        capex_categories=("Embarcações / Tanques", "Túnel de Frio & Gelo", "Redes & Sonar", "Entreposto Pesqueiro"),
        opex_categories=("Combustível & Gelo", "Alevinos / Ração Peixe", "Tripulação & Técnicos", "Manutenção Frota"),
    ),
    "mining": SectorTemplateSpec(
        template_id="mining_v1",
        sector="mining",
        sector_tier="primary",
        label_pt="Mineração, Pedreiras & Recursos Minerais",
        label_en="Mining, Quarries & Mineral Resources",
        supported_sectors=("mining",),
        default_horizon_years=10,
        regulatory_frameworks=("Código Mineiro de Angola", "Royalties Minerais AGT", "IFC EHS Mining", "PGC Angolano"),
        revenue_formula_pt="Frentes × Extracção/frente (ton) × Campanhas/ano × (1 − Refugo%) × Preço/ton",
        revenue_formula_en="Faces × Yield/face (ton) × Campaigns/yr × (1 − Reject%) × Price/ton",
        opex_formula_pt="Extracção bruta × Cash Cost/ton + OPEX fixo mina (AISC)",
        opex_formula_en="Gross extraction × Cash Cost/ton + Fixed mine OPEX",
        operational_fields=_primary_fields(
            units_pt="Frentes / Blocos de Extracção", units_en="Extraction Faces / Blocks", units_unit="frentes", units_def=4.0,
            yield_pt="Volume Extraído por Frente", yield_en="Volume per Face", yield_unit="ton/ciclo", yield_def=250.0,
            cycles_pt="Campanhas por Ano", cycles_en="Campaigns per Year", cycles_def=10.0,
            loss_pt="Refugo / Perda de Britagem", loss_en="Crushing Loss / Reject Rate", loss_def=5.0,
            price_pt="Preço Médio por Tonelada", price_en="Average Price per Ton", price_unit="AOA/ton", price_def=18000.0,
            cost_pt="Cash Cost por Tonelada", cost_en="Cash Cost per Ton", cost_unit="AOA/ton", cost_def=8500.0,
        ) + (
            SectorFieldSpec("reserves_ton", "Reservas Provadas (ton)", "Proven Reserves (ton)", "number", "ton", 120000.0, 0.0, required=False),
            SectorFieldSpec("resources_ton", "Recursos Totais (ton)", "Mineral Resources (ton)", "number", "ton", 180000.0, 0.0, required=False),
            SectorFieldSpec("ore_grade", "Grade / Teor Médio", "Ore Grade", "number", "g/t ou %", 2.8, 0.0, required=False),
            SectorFieldSpec("cash_cost_aoa", "Cash Cost C1 (AOA/ton)", "Cash Cost C1", "currency", "AOA/ton", 8500.0, 0.0, required=False),
            SectorFieldSpec("aisc_aoa", "AISC (All-In Sustaining Cost)", "AISC", "currency", "AOA/ton", 10900.0, 0.0, required=False),
        ),
        capex_categories=("Perfuração e Britagem", "Maquinaria Pesada", "Geradores Industriais", "Licenciamento Mineiro"),
        opex_categories=("Explosivos e Insumos", "Combustível / Energia", "Geologia e Operadores", "Manutenção Frota"),
    ),
    "agroindustry": SectorTemplateSpec(
        template_id="agroindustry_v1",
        sector="agroindustry",
        sector_tier="secondary",
        label_pt="Agroindústria & Transformação Alimentar",
        label_en="Agro-Industry & Food Processing",
        supported_sectors=("agroindustry",),
        default_horizon_years=7,
        regulatory_frameworks=("PRODESI / AIPEX", "Aviso BNA 10/2020", "ISO 22000 / HACCP", "PGC Angolano"),
        revenue_formula_pt="Capacidade Instalada × Taxa Utilização (%) × Preço Produto Final",
        revenue_formula_en="Installed Capacity × Utilization (%) × Final Product Price",
        opex_formula_pt="Matéria-Prima × (1 + Quebra%) + Custos Fixos Agroindustriais",
        opex_formula_en="Raw Material × (1 + Waste%) + Fixed Processing OPEX",
        operational_fields=_secondary_fields(
            cap_pt="Capacidade Instalada (Produção Final)", cap_en="Installed Processing Capacity", cap_unit="un/ano", cap_def=120000.0,
            util_def=70.0,
            price_pt="Preço Médio Produção Final", price_en="Final Output Price", price_unit="AOA/un", price_def=1250.0,
            bom_pt="Custo Matéria-Prima Agrícola", bom_en="Agricultural Raw Material Cost", bom_unit="AOA/un", bom_def=620.0,
            waste_def=5.0, fixed_def=11000000.0,
        ),
        capex_categories=("Linhas de Transformação", "Silos e Câmaras Frias", "Embalamento & Laboratório", "Nave Agroindustrial"),
        opex_categories=("Matéria-Prima Agrícola", "Embalagens Alimentares", "Energia & Vapor", "Operadores e Qualidade"),
    ),
    "manufacturing": SectorTemplateSpec(
        template_id="manufacturing_v1",
        sector="manufacturing",
        sector_tier="secondary",
        label_pt="Indústria Transformadora & Fabril",
        label_en="Manufacturing & Industrial Processing",
        supported_sectors=("manufacturing",),
        default_horizon_years=7,
        regulatory_frameworks=("CMVMC Industrial", "Dec. Pres. 207/15", "Aviso BNA 10/2020", "PRODESI / AIPEX"),
        revenue_formula_pt="Capacidade Instalada × Utilização (%) × Preço Ex-Fábrica (OEE = Disp. × Perf. × Qual.)",
        revenue_formula_en="Installed Capacity × Utilization (%) × Ex-Factory Price",
        opex_formula_pt="Throughput × Custo BOM × (1 + Desperdício%) + Custos Fixos Fabris",
        opex_formula_en="Produced Volume × BOM Cost × (1 + Waste%) + Fixed Factory Costs",
        operational_fields=_secondary_fields(
            cap_pt="Capacidade Instalada Anual", cap_en="Annual Installed Capacity", cap_unit="un/ano", cap_def=100000.0,
            util_def=65.0,
            price_pt="Preço Ex-Fábrica Unitário", price_en="Ex-Factory Unit Price", price_unit="AOA/un", price_def=1500.0,
            bom_pt="Custo Matéria-Prima (BOM)", bom_en="BOM Raw Material Cost", bom_unit="AOA/un", bom_def=750.0,
            waste_def=4.0, fixed_def=12000000.0,
        ) + (
            SectorFieldSpec("availability_pct", "Disponibilidade (OEE %)", "Availability (OEE %)", "percentage", "%", 90.0, 0.0, 100.0, required=False),
            SectorFieldSpec("performance_pct", "Performance (OEE %)", "Performance (OEE %)", "percentage", "%", 88.0, 0.0, 100.0, required=False),
            SectorFieldSpec("quality_pct", "Qualidade (OEE %)", "Quality (OEE %)", "percentage", "%", 96.0, 0.0, 100.0, required=False),
        ),
        capex_categories=("Linhas de Produção", "Nave Industrial", "Subestação / Geradores", "Qualidade / Laboratório"),
        opex_categories=("Matérias-Primas (BOM)", "Energia Industrial", "Pessoal Fabril", "Manutenção Preventiva"),
    ),
    "energy": SectorTemplateSpec(
        template_id="energy_v1",
        sector="energy",
        sector_tier="secondary",
        label_pt="Energia, Solar Fotovoltaica & Renováveis",
        label_en="Energy, Solar PV & Renewables",
        supported_sectors=("energy",),
        default_horizon_years=10,
        regulatory_frameworks=("IRSEA Angola", "Dec. Pres. 207/15", "IFC Performance Standards", "PGC Angolano"),
        revenue_formula_pt="Energia (kWh/MWh) × Capacity Factor (%) × Tarifa (LCOE = Custos Totais / Energia)",
        revenue_formula_en="Annual Gross Energy (kWh) × Availability Factor (%) × Tariff/kWh",
        opex_formula_pt="Energia gerada × Custo O&M variável + OPEX fixo O&M",
        opex_formula_en="Generated energy × Variable O&M + Fixed O&M OPEX",
        operational_fields=_secondary_fields(
            cap_pt="Capacidade Nominal de Geração", cap_en="Nominal Annual Generation", cap_unit="kWh/ano", cap_def=500000.0,
            util_def=82.0,
            price_pt="Tarifa Média de Venda", price_en="Average Power Tariff", price_unit="AOA/kWh", price_def=95.0,
            bom_pt="Custo O&M Variável / Back-up", bom_en="Variable O&M / Backup Cost", bom_unit="AOA/kWh", bom_def=15.0,
            waste_def=3.0, fixed_def=6000000.0,
        ) + (
            SectorFieldSpec("capacity_mw", "Potência Instalada (MW)", "Installed Power (MW)", "number", "MW", 0.5, 0.01, required=False),
            SectorFieldSpec("capacity_factor_pct", "Capacity Factor (%)", "Capacity Factor (%)", "percentage", "%", 24.0, 0.0, 100.0, required=False),
        ),
        capex_categories=("Painéis / Turbinas", "Inversores e Baterias", "Rede Média Tensão", "Engenharia / Licenças"),
        opex_categories=("O&M Técnico", "Seguros Energia", "Equipa Operacional", "Substituição Componentes"),
    ),
    "construction": SectorTemplateSpec(
        template_id="construction_v1",
        sector="construction",
        sector_tier="secondary",
        label_pt="Construção Civil & Obras Públicas",
        label_en="Civil Construction & Infrastructure",
        supported_sectors=("construction",),
        default_horizon_years=5,
        regulatory_frameworks=("INOPOP / Alvarás", "PGC Empreitadas (IAS 11)", "AGT Imposto Industrial", "IFC EHS"),
        revenue_formula_pt="Capacidade de Execução (m²) × Taxa Execução (%) × Preço/m²",
        revenue_formula_en="Execution Capacity (sqm) × Execution Rate (%) × Price/sqm",
        opex_formula_pt="Área executada × Custo Materiais/m² × (1 + Desperdício%) + Estrutura Obra",
        opex_formula_en="Executed sqm × Materials Cost/sqm × (1 + Waste%) + Fixed Site OPEX",
        operational_fields=_secondary_fields(
            cap_pt="Capacidade Máxima de Obra", cap_en="Annual Construction Capacity", cap_unit="m²/ano", cap_def=8000.0,
            util_def=70.0,
            price_pt="Receita Média por m²", price_en="Average Revenue per sqm", price_unit="AOA/m²", price_def=180000.0,
            bom_pt="Custo Materiais & Subempreitadas/m²", bom_en="Materials & Subcontract/sqm", bom_unit="AOA/m²", bom_def=105000.0,
            waste_def=5.0, fixed_def=15000000.0,
        ),
        capex_categories=("Engenharia Civil", "Betoneiras e Gruas", "Frota de Obra", "Estaleiro / Alvarás"),
        opex_categories=("Cimento, Aço e Inertes", "Engenheiros e Mestres", "Combustível Máquinas", "Seguros de Obra"),
    ),
    "roads_bridges": SectorTemplateSpec(
        template_id="roads_bridges_v1",
        sector="roads_bridges",
        sector_tier="secondary",
        label_pt="Estradas, Pontes & Obras Viárias (PPP / Público)",
        label_en="Roads, Bridges & Highways (PPP / Public)",
        supported_sectors=("roads_bridges",),
        default_horizon_years=25,
        regulatory_frameworks=("PPP Framework / Concessões", "AfDB CBA Guidelines (ENPV/EIRR)", "IFC PS1–PS8", "PGC / IFRS"),
        revenue_formula_pt="TMDA (AADT) × 365 × Tarifa Portagem + Pagamento Disponibilidade PPP",
        revenue_formula_en="AADT × 365 × Toll Tariff + Annual Availability Payment",
        opex_formula_pt="Extensão (km) × Custo Manutenção/km + OPEX Fixo Operação/Portagem",
        opex_formula_en="Length (km) × Maintenance Cost/km + Fixed Toll/Operations OPEX",
        operational_fields=(
            SectorFieldSpec("length_km", "Extensão da Via / Ponte (km)", "Corridor Length (km)", "number", "km", 45.0, 0.1),
            SectorFieldSpec("aadt_vehicles", "TMDA — Tráfego Diário Médio", "AADT (Annual Avg Daily Traffic)", "number", "veíc/dia", 4500.0, 0.0),
            SectorFieldSpec("toll_tariff_aoa", "Tarifa Média Ponderada / Veículo", "Weighted Avg Toll / Vehicle", "currency", "AOA", 1200.0, 0.0),
            SectorFieldSpec("availability_fee_annual", "Pagamento Disponibilidade Anual (PPP)", "Annual Availability Payment (PPP)", "currency", "AOA/ano", 0.0, 0.0, required=False),
            SectorFieldSpec("maint_cost_per_km_annual", "Manutenção Rotineira por km/ano", "Annual Routine Maint. per km", "currency", "AOA/km", 28000000.0, 0.0),
            SectorFieldSpec("fixed_opex_annual", "OPEX Fixo Portagens & Fiscalização", "Fixed Tolling & O&M OPEX", "currency", "AOA/ano", 85000000.0, 0.0),
        ),
        capex_categories=("Terraplanagem e Pavimento", "Obras de Arte (Pontes/Viadutos)", "Praças de Portagem & ITS", "Reassentamento e EIA"),
        opex_categories=("Conservação Rodoviária", "Equipa Portagens & SOS", "Iluminação e Sinalização", "Seguros Concessão"),
    ),
    "ports_maritime": SectorTemplateSpec(
        template_id="ports_maritime_v1",
        sector="ports_maritime",
        sector_tier="secondary",
        label_pt="Portos, Terminais Contentores & Logística Marítima",
        label_en="Ports, Container Terminals & Maritime Logistics",
        supported_sectors=("ports_maritime",),
        default_horizon_years=25,
        regulatory_frameworks=("ISPS Code / IMO", "Concessão Portuária", "AfDB CBA & IFC EHS Ports", "IFRS"),
        revenue_formula_pt="(TEUs × Tarifa/TEU) + (Granel Ton × Tarifa Granel)",
        revenue_formula_en="(TEUs × Tariff/TEU) + (Bulk Tons × Bulk Tariff)",
        opex_formula_pt="Receita Bruta × (Custo Operacional% + Royalty Concedente%) + OPEX Fixo Terminal",
        opex_formula_en="Gross Revenue × (Direct O&M% + Concession Royalty%) + Fixed Terminal OPEX",
        operational_fields=(
            SectorFieldSpec("teu_annual", "Movimentação Contentores (TEU/ano)", "Container Throughput (TEU/yr)", "number", "TEU/ano", 85000.0, 0.0),
            SectorFieldSpec("tariff_per_teu_aoa", "Tarifa Média por TEU", "Average Tariff per TEU", "currency", "AOA/TEU", 145000.0, 0.0),
            SectorFieldSpec("bulk_tons_annual", "Carga Geral & Granel (ton/ano)", "Bulk & General Cargo (ton/yr)", "number", "ton/ano", 350000.0, 0.0),
            SectorFieldSpec("bulk_tariff_aoa", "Tarifa Média Carga Granel", "Bulk Cargo Tariff", "currency", "AOA/ton", 9500.0, 0.0),
            SectorFieldSpec("direct_cost_pct", "Custo Directo Terminal (%)", "Direct Terminal O&M (%)", "percentage", "%", 28.0, 0.0, 90.0),
            SectorFieldSpec("concession_royalty_pct", "Royalty Autoridade Portuária (%)", "Port Authority Royalty (%)", "percentage", "%", 8.0, 0.0, 40.0),
            SectorFieldSpec("fixed_opex_annual", "OPEX Fixo Pórticos & Equipa", "Fixed Port OPEX", "currency", "AOA/ano", 950000000.0, 0.0),
            SectorFieldSpec("berth_occupancy_pct", "Ocupação Média de Cais (%)", "Berth Occupancy (%)", "percentage", "%", 68.0, 0.0, 100.0, required=False),
        ),
        capex_categories=("Dragagem e Cais Acostável", "Pórticos STS & RTG", "Pátio Contentores & Alfândega", "Sistemas TOS & Segurança ISPS"),
        opex_categories=("Energia Pórticos", "Estiva e Operadores", "Royalties Concessão", "Dragagem de Manutenção"),
    ),
    "airports": SectorTemplateSpec(
        template_id="airports_v1",
        sector="airports",
        sector_tier="tertiary",
        label_pt="Aeroportos & Infraestrutura Aeronáutica",
        label_en="Airports & Aviation Infrastructure",
        supported_sectors=("airports",),
        default_horizon_years=25,
        regulatory_frameworks=("ICAO Annex 14 & AVSEC", "Concessão Aeroportuária", "IFC EHS Airports", "IFRS"),
        revenue_formula_pt="PAX/ano × (Taxa Aeronáutica/PAX + Receita Comercial Não-Aeronáutica/PAX)",
        revenue_formula_en="Annual PAX × (Aeronautical Fee/PAX + Commercial Non-Aero Rev/PAX)",
        opex_formula_pt="Receita Bruta × Custo Operacional Terminal (%) + OPEX Fixo Pista/AVSEC",
        opex_formula_en="Gross Revenue × Direct Terminal O&M (%) + Fixed Runway/AVSEC OPEX",
        operational_fields=(
            SectorFieldSpec("annual_passengers_pax", "Passageiros Anuais (PAX)", "Annual Passengers (PAX)", "number", "PAX/ano", 650000.0, 0.0),
            SectorFieldSpec("aero_fee_per_pax_aoa", "Taxa Aeronáutica Média / PAX", "Aeronautical Fee / PAX", "currency", "AOA/PAX", 24000.0, 0.0),
            SectorFieldSpec("non_aero_rev_per_pax_aoa", "Receita Comercial (Duty-Free/Parking) / PAX", "Non-Aero Commercial Rev / PAX", "currency", "AOA/PAX", 11000.0, 0.0),
            SectorFieldSpec("direct_cost_pct", "Custo Operacional Direto (%)", "Direct Operations Cost (%)", "percentage", "%", 32.0, 0.0, 90.0),
            SectorFieldSpec("fixed_opex_annual", "OPEX Fixo AVSEC, Torre & Pista", "Fixed Airport O&M OPEX", "currency", "AOA/ano", 850000000.0, 0.0),
            SectorFieldSpec("atm_movements", "Movimentos de Aeronaves / Ano (ATM)", "Annual Aircraft Movements (ATM)", "number", "voos/ano", 5650.0, 0.0, required=False),
        ),
        capex_categories=("Pista, Taxiway & Placa", "Terminal Passageiros & Mangas", "Navegação Aérea & Raio-X", "Terminal Carga & Frio"),
        opex_categories=("Segurança AVSEC & Bombeiros", "Manutenção Pista & ILS", "Energia Climatização", "Equipa Aeroportuária"),
    ),
    "water_sanitation": SectorTemplateSpec(
        template_id="water_sanitation_v1",
        sector="water_sanitation",
        sector_tier="secondary",
        label_pt="Água Potável, Saneamento & Utilities",
        label_en="Water Supply, Sanitation & Utilities",
        supported_sectors=("water_sanitation",),
        default_horizon_years=20,
        regulatory_frameworks=("IRSEA / Entidade Reguladora Águas", "OMS Padrões Água Potável", "AfDB CBA Social", "IFC PS3"),
        revenue_formula_pt="Ligações × m³/dia × 365 × (1 − Perdas NRW%) × Tarifa/m³",
        revenue_formula_en="Connections × m³/day × 365 × (1 − NRW%) × Tariff/m³",
        opex_formula_pt="Volume Produzido (m³) × Custo Químico/Bombagem/m³ + OPEX Fixo Rede",
        opex_formula_en="Produced Volume (m³) × Treatment/Pumping Cost/m³ + Fixed Utility OPEX",
        operational_fields=(
            SectorFieldSpec("connections_count", "Ligações Activas / Ramais", "Active Connections", "number", "ligações", 25000.0, 1.0),
            SectorFieldSpec("daily_m3_per_conn", "Consumo Médio por Ligação (m³/dia)", "Avg Daily Demand / Conn (m³/d)", "number", "m³/dia", 0.65, 0.0),
            SectorFieldSpec("non_revenue_water_pct", "Perdas Técnicas & Comerciais (NRW %)", "Non-Revenue Water (NRW %)", "percentage", "%", 24.0, 0.0, 80.0),
            SectorFieldSpec("tariff_per_m3_aoa", "Tarifa Média Facturada / m³", "Average Billed Tariff / m³", "currency", "AOA/m³", 620.0, 0.0),
            SectorFieldSpec("unit_opex_m3_aoa", "Custo Tratamento & Energia / m³", "Treatment & Energy Cost / m³", "currency", "AOA/m³", 210.0, 0.0),
            SectorFieldSpec("fixed_opex_annual", "OPEX Fixo ETA/ETAR & Manutenção Rede", "Fixed Treatment & Network OPEX", "currency", "AOA/ano", 180000000.0, 0.0),
        ),
        capex_categories=("Captação & Estação Tratamento (ETA)", "Condutas Adutoras & Reservatórios", "Rede Distribuição & Contadores", "ETAR Saneamento"),
        opex_categories=("Energia Bombagem", "Reagentes Químicos", "Brigadas de Fugas", "Laboratório Qualidade Água"),
    ),
    "retail": SectorTemplateSpec(
        template_id="retail_v1",
        sector="retail",
        sector_tier="tertiary",
        label_pt="Comércio, Distribuição & Retalho",
        label_en="Retail, Wholesale & Distribution",
        supported_sectors=("retail",),
        default_horizon_years=5,
        regulatory_frameworks=("IVA Regime Geral 14%", "Código Comercial / AGT", "PGC Inventários"),
        revenue_formula_pt="Clientes/mês × Frequência (12 meses) × Ticket Médio",
        revenue_formula_en="Monthly Customers × Frequency (12 mos) × Avg Ticket",
        opex_formula_pt="Receita Bruta × CMV (%) + OPEX Fixo Loja/Armazém",
        opex_formula_en="Gross Revenue × COGS (%) + Store Fixed OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Transacções / Clientes Médios", vol_en="Avg Customers per Period", vol_unit="clientes/mês", vol_def=1200.0,
            freq_pt="Meses Activos / Giro Anual", freq_en="Active Months / Turns per Year", freq_unit="meses/ano", freq_def=12.0,
            ticket_pt="Ticket Médio de Compra", ticket_en="Average Purchase Ticket", ticket_def=18000.0,
            direct_pt="CMV (Custo da Mercadoria Vendida %)", direct_en="Cost of Goods Sold (COGS %)", direct_def=62.0,
            fixed_def=9000000.0, wht_def=0.0,
        ),
        capex_categories=("Prateleiras e Expositores", "Refrigeração / Frio", "POS e Software ERP", "Adequação Loja"),
        opex_categories=("Mercadoria (CMV)", "Pessoal de Loja", "Arrendamento", "Energia e Logística"),
    ),
    "transport": SectorTemplateSpec(
        template_id="transport_v1",
        sector="transport",
        sector_tier="tertiary",
        label_pt="Aviação, Transportes, Frota & Logística",
        label_en="Aviation, Transport, Fleet & Logistics",
        supported_sectors=("transport",),
        default_horizon_years=5,
        regulatory_frameworks=("INAVIC / ANTT / Licenças Transporte", "IVA 14%", "PGC Angolano", "Dec. Pres. 207/15"),
        revenue_formula_pt="Frota/Assentos × Rotas/Ano × Tarifa Média (Load Factor = RPK / ASK; RASK / CASK)",
        revenue_formula_en="Vehicles/Aircraft × Trips/yr × Average Fare (Load Factor = RPK / ASK)",
        opex_formula_pt="Receita Bruta × Combustível/Manut (%) + OPEX Fixo Frota (CASK)",
        opex_formula_en="Gross Revenue × Fuel/Maint (%) + Fixed Fleet OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Viaturas / Aeronaves na Frota", vol_en="Operational Vehicles / Aircraft", vol_unit="unidades", vol_def=6.0,
            freq_pt="Viagens / Voos por Unidade/Ano", freq_en="Trips / Flights per Unit/Year", freq_unit="ciclos/ano", freq_def=120.0,
            ticket_pt="Receita Média por Frete / Rota", ticket_en="Average Revenue per Trip", ticket_def=150000.0,
            direct_pt="Combustível, Portagens & Manut. (%)", direct_en="Fuel, Tolls & Maint (%)", direct_def=42.0,
            fixed_def=10000000.0, wht_def=0.0,
        ) + (
            SectorFieldSpec("ask_km", "ASK (Assentos-Km Disponíveis)", "ASK (Available Seat Km)", "number", "ASK", 3600000.0, 0.0, required=False),
            SectorFieldSpec("rpk_km", "RPK (Passageiros-Km)", "RPK (Revenue Passenger Km)", "number", "RPK", 2800000.0, 0.0, required=False),
        ),
        capex_categories=("Frota Comercial", "Rastreio GPS & Telemetria", "Oficina / Ferramentas", "Seguros e Licenças"),
        opex_categories=("Gasóleo / Combustível", "Motoristas", "Pneus e Manutenção", "Seguros Frota"),
    ),
    "tourism": SectorTemplateSpec(
        template_id="tourism_v1",
        sector="tourism",
        sector_tier="tertiary",
        label_pt="Turismo, Hotelaria, Restauração & Eventos",
        label_en="Tourism, Hospitality & Events",
        supported_sectors=("tourism",),
        default_horizon_years=7,
        regulatory_frameworks=("MINHOTUR Licenciamento", "IVA 14% / Taxa Turismo", "PGC Angolano", "IFC PS1-PS2"),
        revenue_formula_pt="Quartos × Diárias Ocupadas/Ano × ADR (RevPAR = Receita Quartos / Quartos Disponíveis)",
        revenue_formula_en="Rooms × Occupied Nights/Year × ADR (RevPAR = Room Rev / Available Rooms)",
        opex_formula_pt="Receita Bruta × Custo F&B/Comissões (%) + OPEX Fixo Unidade",
        opex_formula_en="Gross Revenue × F&B/Channel Cost (%) + Fixed Facility OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Quartos / Unidades / Mesas", vol_en="Rooms / Units / Tables", vol_unit="quartos/un", vol_def=25.0,
            freq_pt="Diárias Ocupadas por Unidade/Ano", freq_en="Occupied Nights per Unit/Year", freq_unit="diárias/ano", freq_def=210.0,
            ticket_pt="Diária Média / Tarifa ADR", ticket_en="Average Daily Rate (ADR)", ticket_def=45000.0,
            direct_pt="Custo Directo F&B / Amenities (%)", direct_en="Direct F&B / Amenities Cost (%)", direct_def=28.0,
            fixed_def=18000000.0, wht_def=0.0,
        ),
        capex_categories=("Mobiliário Hoteleiro", "Cozinha & Lavandaria", "Áudio / Eventos", "Reabilitação Edifício"),
        opex_categories=("Alimentos e Bebidas", "Staff Hoteleiro", "Energia & Água", "Marketing & OTAs"),
    ),
    "health": SectorTemplateSpec(
        template_id="health_v1",
        sector="health",
        sector_tier="tertiary",
        label_pt="Saúde, Clínicas & Diagnóstico",
        label_en="Healthcare, Clinics & Diagnostics",
        supported_sectors=("health",),
        default_horizon_years=7,
        regulatory_frameworks=("MINSA Licenciamento Sanitário", "Gestão Resíduos Hospitalares", "PGC Angolano", "IFC EHS Healthcare"),
        revenue_formula_pt="Pacientes/mês × Meses (12) × Receita por Paciente",
        revenue_formula_en="Monthly Patients × Months (12) × Revenue per Patient",
        opex_formula_pt="Receita Bruta × Insumos Médicos/Honorários (%) + OPEX Fixo Clínica",
        opex_formula_en="Gross Revenue × Clinical Consumables/Fees (%) + Clinic Fixed OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Atendimentos / Pacientes por Mês", vol_en="Patient Visits per Month", vol_unit="pacientes/mês", vol_def=450.0,
            freq_pt="Meses de Operação no Ano", freq_en="Operating Months per Year", freq_unit="meses/ano", freq_def=12.0,
            ticket_pt="Receita Média por Paciente", ticket_en="Average Revenue per Patient", ticket_def=22000.0,
            direct_pt="Consumíveis Clínicos & Reagentes (%)", direct_en="Clinical Consumables & Lab (%)", direct_def=30.0,
            fixed_def=24000000.0, wht_def=0.0,
        ) + (
            SectorFieldSpec("clinic_occupancy_pct", "Taxa Ocupação Leitos/Salas (%)", "Occupancy Rate (%)", "percentage", "%", 74.0, 0.0, 100.0, required=False),
            SectorFieldSpec("wait_time_minutes", "Tempo Médio de Espera (min)", "Average Wait Time (min)", "number", "min", 18.0, 1.0, 240.0, required=False),
            SectorFieldSpec("lab_exams_per_month", "Exames & Análises Lab / Mês", "Diagnostic & Lab Exams / Month", "number", "exames/mês", 280.0, 0.0, required=False),
            SectorFieldSpec("avg_exam_ticket_aoa", "Tarifa Média por Exame", "Avg Diagnostic Exam Fee", "currency", "AOA", 14500.0, 0.0, required=False),
            SectorFieldSpec("doctor_share_pct", "Repasse Honorários Médicos (%)", "Physician Revenue Share (%)", "percentage", "%", 22.0, 0.0, 80.0, required=False),
        ),
        capex_categories=("Equipamento Médico", "Laboratório & Diagnóstico", "Mobiliário Clínico", "Câmara Fria / Farmácia"),
        opex_categories=("Consumíveis Hospitalares", "Corpo Clínico & Enfermagem", "Resíduos Biomédicos", "Energia / Back-up"),
    ),
    "education": SectorTemplateSpec(
        template_id="education_v1",
        sector="education",
        sector_tier="tertiary",
        label_pt="Educação, Ensino & Formação Profissional",
        label_en="Education, Schools & Vocational Training",
        supported_sectors=("education",),
        default_horizon_years=7,
        regulatory_frameworks=("MED / MESCTI Licenciamento", "Isenção IVA Ensino (AGT)", "PGC Angolano", "IFC Social"),
        revenue_formula_pt="Alunos × Meses Lectivos × Receita por Estudante",
        revenue_formula_en="Enrolled Students × Academic Months × Tuition per Student",
        opex_formula_pt="Receita Bruta × Material Didáctico (%) + Docentes e Estrutura Fixa",
        opex_formula_en="Gross Revenue × Learning Materials (%) + Faculty & Fixed OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Alunos / Formandos Matriculados", vol_en="Enrolled Students / Trainees", vol_unit="alunos", vol_def=300.0,
            freq_pt="Propinas / Mensalidades por Ano", freq_en="Tuition Months per Year", freq_unit="meses/ano", freq_def=11.0,
            ticket_pt="Propina Média Mensal", ticket_en="Average Monthly Tuition", ticket_def=35000.0,
            direct_pt="Material Didáctico & Avaliações (%)", direct_en="Materials & Lab Cost (%)", direct_def=15.0,
            fixed_def=18000000.0, wht_def=0.0,
        ) + (
            SectorFieldSpec("retention_rate_pct", "Taxa de Retenção (%)", "Retention Rate (%)", "percentage", "%", 91.0, 0.0, 100.0, required=False),
            SectorFieldSpec("employability_rate_pct", "Taxa Empregabilidade (%)", "Employability Rate (%)", "percentage", "%", 78.0, 0.0, 100.0, required=False),
            SectorFieldSpec("scholarship_discount_pct", "Bolsas / Isenções (% Receita)", "Scholarships & Waivers (%)", "percentage", "%", 5.0, 0.0, 80.0, required=False),
            SectorFieldSpec("research_grants_annual", "Subvenções & Investigação / Ano", "Annual Research Grants & Subsidies", "currency", "AOA/ano", 0.0, 0.0, required=False),
        ),
        capex_categories=("Salas de Aula & Mobiliário", "Laboratório IT", "Biblioteca & Projectores", "Adequação Pedagógica"),
        opex_categories=("Corpo Docente", "Administração Escolar", "Material Didáctico", "Manutenção & Energia"),
    ),
    "services": SectorTemplateSpec(
        template_id="services_v1",
        sector="services",
        sector_tier="tertiary",
        label_pt="Prestação de Serviços Corporativos & B2B",
        label_en="Corporate & B2B Services",
        supported_sectors=("services",),
        default_horizon_years=5,
        regulatory_frameworks=("Retenção na Fonte 6,5% (AGT)", "IVA 14%", "PGC Angolano"),
        revenue_formula_pt="Contratos/Clientes × Meses/Ciclos × Honorário Médio × (1 − Retenção%)",
        revenue_formula_en="Contracts/Clients × Cycles × Avg Fee × (1 − Withholding%)",
        opex_formula_pt="Receita Bruta × Subcontratação (%) + OPEX Fixo Equipa/Escritório",
        opex_formula_en="Gross Revenue × Subcontracting (%) + Fixed Staff/Office OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Clientes / Contratos Activos", vol_en="Active Clients / Contracts", vol_unit="contratos", vol_def=30.0,
            freq_pt="Ciclos de Facturação por Ano", freq_en="Billing Cycles per Year", freq_unit="ciclos/ano", freq_def=12.0,
            ticket_pt="Honorário / Factura Média", ticket_en="Average Invoice / Fee", ticket_def=250000.0,
            direct_pt="Custo Directo / Subcontratação (%)", direct_en="Direct Delivery / Subcontract (%)", direct_def=25.0,
            fixed_def=12000000.0, wht_def=6.5,
        ),
        capex_categories=("Postos de Trabalho & IT", "Software Gestão", "Mobiliário Escritório", "Licenciamento"),
        opex_categories=("Equipa Técnica", "Subcontratação B2B", "Arrendamento & Telecom", "Contabilidade / Legal"),
    ),
    "technology": SectorTemplateSpec(
        template_id="technology_v1",
        sector="technology",
        sector_tier="quaternary",
        label_pt="Quaternário · Tecnologia, Fintech & SaaS Digital",
        label_en="Quaternary · Technology, Fintech & Digital SaaS",
        supported_sectors=("technology",),
        default_horizon_years=5,
        regulatory_frameworks=("Aviso BNA n.º 4/25 (Moeda Electrónica / Pagamentos)", "BNA Aviso 10/2020", "Retenção 6,5% Serviços TI (AGT)", "Protecção Dados Pessoais"),
        revenue_formula_pt="Soma das Fontes Autorizadas (Pagamentos, Comerciais, Facturas, APIs, Contratos, VAS) — excl. comissão conta moeda electrónica (Aviso 4/25)",
        revenue_formula_en="Sum of Authorized Revenue Streams (Payments, Merchant, Bills, APIs, Enterprise, VAS) — excl. e-money account fees (Aviso 4/25)",
        opex_formula_pt="Custos Tecnológicos + Custos Regulatórios + Custos Comerciais + Custos Operacionais",
        opex_formula_en="Technology Costs + Regulatory Costs + Commercial Costs + Operating Costs",
        operational_fields=_tertiary_fields(
            vol_pt="Clientes / Subscritores Activos", vol_en="Active Customers / Subscribers", vol_unit="clientes", vol_def=200.0,
            freq_pt="Meses de Subscrição por Ano", freq_en="Subscription Months per Year", freq_unit="meses/ano", freq_def=12.0,
            ticket_pt="ARPU Mensal / Licença", ticket_en="Monthly ARPU / License", ticket_def=45000.0,
            direct_pt="Custo Cloud / Gateways / API (%)", direct_en="Cloud Hosting & Payment Fees (%)", direct_def=18.0,
            fixed_def=18000000.0, wht_def=6.5,
        ) + (
            SectorFieldSpec("marketing_spend_aoa", "Orçamento Marketing Anual (CAC)", "Annual Marketing Spend", "currency", "AOA/ano", 19000000.0, 0.0, required=False),
            SectorFieldSpec("acquired_customers", "Novos Clientes Adquiridos/Ano", "New Acquired Customers/Yr", "number", "clientes", 70.0, 1.0, required=False),
            SectorFieldSpec("churn_rate_pct", "Churn Mensal (%)", "Monthly Churn (%)", "percentage", "%", 3.5, 0.1, 95.0, required=False),
            SectorFieldSpec("customer_lifetime_months", "Vida Média Cliente (meses)", "Customer Lifetime (mos)", "number", "meses", 28.0, 1.0, 240.0, required=False),
        ),
        capex_categories=("Servidores & Cloud Setup", "Equipamento Dev", "Licenças & Segurança", "Propriedade Intelectual"),
        opex_categories=("Custos Tecnológicos", "Custos Regulatórios", "Custos Comerciais", "Custos Operacionais"),
    ),
    "real_estate": SectorTemplateSpec(
        template_id="real_estate_v1",
        sector="real_estate",
        sector_tier="tertiary",
        label_pt="Imobiliário, Promoção & Arrendamento",
        label_en="Real Estate, Development & Leasing",
        supported_sectors=("real_estate",),
        default_horizon_years=7,
        regulatory_frameworks=("Imposto Predial (IPU / AGT)", "Direito de Superfície / Registo Predial", "PGC Angolano"),
        revenue_formula_pt="Fracções / Unidades × Ocupação/Rendas Ano × Valor Médio Renda/Venda",
        revenue_formula_en="Units × Lease Months or Sales/Yr × Average Rent/Price",
        opex_formula_pt="Receita Bruta × Manutenção/Mediação (%) + OPEX Fixo Condomínio/Gestão",
        opex_formula_en="Gross Revenue × Maint/Brokerage (%) + Fixed Property Management OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Fracções / Unidades Disponíveis", vol_en="Available Units / Properties", vol_unit="fracções", vol_def=20.0,
            freq_pt="Meses Ocupados por Ano", freq_en="Occupied Months per Year", freq_unit="meses/ano", freq_def=11.0,
            ticket_pt="Renda Mensal / Valor Médio Unidade", ticket_en="Monthly Rent / Unit Realization", ticket_def=350000.0,
            direct_pt="Manutenção Predial & Mediação (%)", direct_en="Property Maint & Brokerage (%)", direct_def=20.0,
            fixed_def=8000000.0, wht_def=0.0,
        ),
        capex_categories=("Aquisição Terreno", "Projecto Arquitectónico", "Construção / Acabamentos", "Registo Predial"),
        opex_categories=("Conservação Predial", "Gestão Imobiliária", "Seguros & IPU", "Serviços Comuns"),
    ),
    "other": SectorTemplateSpec(
        template_id="other_v1",
        sector="other",
        sector_tier="tertiary",
        label_pt="Projectos Multissetoriais & Outros",
        label_en="Cross-Sector & General Projects",
        supported_sectors=("other",),
        default_horizon_years=5,
        regulatory_frameworks=("PGC Angolano", "Código Comercial / AGT", "IFC PS1-PS2"),
        revenue_formula_pt="Unidades de Volume × Frequência Anual × Preço/Ticket Médio",
        revenue_formula_en="Volume Units × Annual Frequency × Average Ticket",
        opex_formula_pt="Receita Bruta × Custo Directo (%) + OPEX Fixo Anual",
        opex_formula_en="Gross Revenue × Direct Cost (%) + Annual Fixed OPEX",
        operational_fields=_tertiary_fields(
            vol_pt="Base Operacional / Clientes", vol_en="Operational Base / Clients", vol_unit="un", vol_def=500.0,
            freq_pt="Frequência Anual", freq_en="Annual Frequency", freq_unit="ciclos/ano", freq_def=12.0,
            ticket_pt="Ticket / Valor Médio", ticket_en="Average Ticket / Price", ticket_def=45000.0,
            direct_pt="Custo Directo Variável (%)", direct_en="Direct Variable Cost (%)", direct_def=35.0,
            fixed_def=8000000.0, wht_def=0.0,
        ),
        capex_categories=("Equipamento", "IT / Software", "Mobiliário", "Documentação"),
        opex_categories=("Custos Directos", "Pessoal", "Infraestrutura", "Serviços"),
    ),
}


class SectorTemplateRegistry:
    """Central registry resolving dynamic sector templates across all 14 ProjectSector domains."""

    @classmethod
    def resolve(cls, sector: str) -> SectorTemplateSpec:
        key = (sector or "").lower().strip()
        if key in _SECTOR_TEMPLATES:
            return _SECTOR_TEMPLATES[key]
        tier = resolve_sector_tier(key)
        if tier == "primary":
            return _SECTOR_TEMPLATES["agriculture"]
        if tier == "secondary":
            return _SECTOR_TEMPLATES["manufacturing"]
        return _SECTOR_TEMPLATES["other"]

    @classmethod
    def list_templates(cls) -> list[SectorTemplateSpec]:
        return [_SECTOR_TEMPLATES[k] for k in SECTOR_TIER_MAP if k in _SECTOR_TEMPLATES]

    @classmethod
    def serialize(
        cls,
        sector: str,
        *,
        currency: str = "AOA",
        language: str = "pt",
        country: str = "AO",
    ) -> dict[str, Any]:
        from app.domain.catalog.operational_taxonomy import get_operational_taxonomy
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis

        spec = cls.resolve(sector)
        data = asdict(spec)
        ccy = (currency or "AOA").strip().upper()
        if ccy != "AOA":
            for fld in data.get("operational_fields") or []:
                unit_str = str(fld.get("unit") or "")
                if "AOA" in unit_str:
                    fld["unit"] = unit_str.replace("AOA", ccy)
        defaults = {f.key: f.default for f in spec.operational_fields}
        data["currency"] = ccy
        data["sector_kpis"] = compute_sector_specific_kpis(
            spec.sector, defaults, currency=ccy, language=language
        )
        data["operational_taxonomy"] = get_operational_taxonomy(
            spec.sector, country=country, currency=ccy, language=language
        )
        return data

    @classmethod
    def validate_drivers(cls, sector: str, drivers: dict[str, Any] | None) -> list[str]:
        """Validate operational inputs against template bounds (returns error messages, empty if valid)."""
        if not isinstance(drivers, dict) or not drivers:
            return []
        spec = cls.resolve(sector)
        errors: list[str] = []
        for field_spec in spec.operational_fields:
            raw = drivers.get(field_spec.key)
            if raw in (None, ""):
                if field_spec.required:
                    errors.append(f"Campo operacional '{field_spec.key}' em falta no template '{spec.template_id}'.")
                continue
            try:
                val = float(raw)
            except (TypeError, ValueError):
                errors.append(f"Campo operacional '{field_spec.key}' deve ser numérico (recebido: {raw!r}).")
                continue
            if val < field_spec.min_value:
                errors.append(f"Campo '{field_spec.key}'={val} inferior ao mínimo ({field_spec.min_value}).")
            if field_spec.max_value is not None and val > field_spec.max_value:
                errors.append(f"Campo '{field_spec.key}'={val} superior ao máximo ({field_spec.max_value}).")
        return errors
