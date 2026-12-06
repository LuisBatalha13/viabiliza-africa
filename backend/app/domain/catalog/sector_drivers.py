"""Motor de ingestão operacional multissetorial V3.0 (Primário, Secundário, Terciário & Infraestrutura Pública/PPP)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


SECTOR_TIER_MAP: dict[str, str] = {
    "agriculture": "primary",
    "livestock": "primary",
    "fisheries": "primary",
    "mining": "primary",
    "agroindustry": "secondary",
    "manufacturing": "secondary",
    "energy": "secondary",
    "construction": "secondary",
    "roads_bridges": "secondary",
    "ports_maritime": "secondary",
    "airports": "tertiary",
    "water_sanitation": "secondary",
    "retail": "tertiary",
    "transport": "tertiary",
    "tourism": "tertiary",
    "health": "tertiary",
    "education": "tertiary",
    "services": "tertiary",
    "technology": "quaternary",
    "real_estate": "tertiary",
    "other": "tertiary",
}


@dataclass(frozen=True)
class OperationalProjection:
    sector_tier: str
    annual_revenue_year1: Decimal
    opex_annual: Decimal
    regulatory_notes: tuple[str, ...]


def resolve_sector_tier(sector: str) -> str:
    return SECTOR_TIER_MAP.get((sector or "").lower(), "tertiary")


def _num(data: dict, key: str, default: float) -> float:
    raw = data.get(key)
    if raw in (None, ""):
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


def compute_operational_projections(
    sector: str, drivers: dict | None
) -> OperationalProjection | None:
    """Converte inputs físicos/operacionais setoriais em Receita Ano 1 e OPEX Anual."""
    if not isinstance(drivers, dict) or not drivers:
        return None

    sec = (sector or "").lower().strip()
    tier = resolve_sector_tier(sec)

    # Infraestrutura Viária (Estradas, Pontes & Auto-estradas PPP)
    if sec == "roads_bridges":
        length_km = max(0.1, _num(drivers, "length_km", 45.0))
        aadt = max(0.0, _num(drivers, "aadt_vehicles", 4500.0))
        toll_aoa = max(0.0, _num(drivers, "toll_tariff_aoa", 1200.0))
        avail_fee = max(0.0, _num(drivers, "availability_fee_annual", 0.0))
        maint_per_km = max(0.0, _num(drivers, "maint_cost_per_km_annual", 28000000.0))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 85000000.0))
        rev = round(aadt * 365.0 * toll_aoa + avail_fee, 2)
        opex = round(length_km * maint_per_km + fixed_opex, 2)
        notes = (
            "Modelo Concessão Viária/PPP: receita por tráfego TMDA (AADT) + disponibilidade.",
            "Recomendado activar Fase de Construção Plurianual e CBA Económica (ENPV/EIRR).",
        )
        return OperationalProjection("secondary", Decimal(str(rev)), Decimal(str(opex)), notes)

    # Portos & Terminais Marítimos
    if sec == "ports_maritime":
        teu = max(0.0, _num(drivers, "teu_annual", 85000.0))
        tariff_teu = max(0.0, _num(drivers, "tariff_per_teu_aoa", 145000.0))
        bulk_tons = max(0.0, _num(drivers, "bulk_tons_annual", 350000.0))
        bulk_tariff = max(0.0, _num(drivers, "bulk_tariff_aoa", 9500.0))
        dir_pct = max(0.0, min(90.0, _num(drivers, "direct_cost_pct", 28.0)))
        royalty_pct = max(0.0, min(40.0, _num(drivers, "concession_royalty_pct", 8.0)))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 950000000.0))
        gross_rev = teu * tariff_teu + bulk_tons * bulk_tariff
        opex = round(gross_rev * ((dir_pct + royalty_pct) / 100.0) + fixed_opex, 2)
        notes = (
            "Concessão Portuária: receitas por movimentação TEU + carga granel.",
            "Inclui royalty portuário para Autoridade Marítima / Concedente.",
        )
        return OperationalProjection("secondary", Decimal(str(round(gross_rev, 2))), Decimal(str(opex)), notes)

    # Aeroportos & Terminais Aéreos
    if sec == "airports":
        pax = max(0.0, _num(drivers, "annual_passengers_pax", 650000.0))
        aero_fee = max(0.0, _num(drivers, "aero_fee_per_pax_aoa", 24000.0))
        non_aero_fee = max(0.0, _num(drivers, "non_aero_rev_per_pax_aoa", 11000.0))
        dir_pct = max(0.0, min(90.0, _num(drivers, "direct_cost_pct", 32.0)))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 850000000.0))
        gross_rev = pax * (aero_fee + non_aero_fee)
        opex = round(gross_rev * (dir_pct / 100.0) + fixed_opex, 2)
        notes = (
            "Modelo ICAO Aeroportuário: separação de taxas aeronáuticas vs receitas comerciais.",
            "Monitorizar carga terminal, segurança AVSEC e ciclo de repavimentação de pista.",
        )
        return OperationalProjection("tertiary", Decimal(str(round(gross_rev, 2))), Decimal(str(opex)), notes)

    # Água, Saneamento & Utilities
    if sec == "water_sanitation":
        conns = max(0.0, _num(drivers, "connections_count", 25000.0))
        daily_m3 = max(0.0, _num(drivers, "daily_m3_per_conn", 0.65))
        nrw_pct = max(0.0, min(80.0, _num(drivers, "non_revenue_water_pct", 24.0)))
        tariff_m3 = max(0.0, _num(drivers, "tariff_per_m3_aoa", 620.0))
        unit_opex_m3 = max(0.0, _num(drivers, "unit_opex_m3_aoa", 210.0))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 180000000.0))
        produced_m3 = conns * daily_m3 * 365.0
        billed_m3 = produced_m3 * (1.0 - nrw_pct / 100.0)
        rev = round(billed_m3 * tariff_m3, 2)
        opex = round(produced_m3 * unit_opex_m3 + fixed_opex, 2)
        notes = (
            "Utilities de Água/Saneamento: descontam perdas não-facturadas (NRW%).",
            "Elevada externalidade sanitária elegível a financiamento concessional AfDB/IFC.",
        )
        return OperationalProjection("secondary", Decimal(str(rev)), Decimal(str(opex)), notes)

    if tier == "primary":
        units = max(0.0, _num(drivers, "units", 50.0))
        yield_per_unit = max(0.0, _num(drivers, "yield_per_unit", 4.0))
        cycles = max(1.0, _num(drivers, "cycles_per_year", 1.5))
        loss_pct = max(0.0, min(90.0, _num(drivers, "loss_rate_pct", 8.0)))
        price_unit = max(0.0, _num(drivers, "unit_price_aoa", 250000.0))
        direct_cost_unit = max(0.0, _num(drivers, "unit_cost_aoa", 120000.0))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 0.0))

        gross_qty = units * yield_per_unit * cycles
        sellable_qty = gross_qty * (1.0 - loss_pct / 100.0)
        rev = round(sellable_qty * price_unit, 2)
        opex = round(gross_qty * direct_cost_unit + fixed_opex, 2)
        notes = (
            "IAS 41 (Activos Biológicos): separação de activos consumíveis vs. produção.",
            "Elegível a crédito bonificado BNA 10/2020 e linhas agrícolas DFIs.",
        )
        return OperationalProjection("primary", Decimal(str(rev)), Decimal(str(opex)), notes)

    if tier == "secondary":
        capacity = max(0.0, _num(drivers, "capacity_units", 100000.0))
        util_pct = max(0.0, min(100.0, _num(drivers, "utilization_pct", 65.0)))
        unit_price = max(0.0, _num(drivers, "unit_price_aoa", 1500.0))
        bom_cost = max(0.0, _num(drivers, "bom_unit_cost_aoa", 750.0))
        waste_pct = max(0.0, min(50.0, _num(drivers, "waste_rate_pct", 4.0)))
        fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 12000000.0))

        produced_qty = capacity * (util_pct / 100.0)
        rev = round(produced_qty * unit_price, 2)
        var_cost = produced_qty * bom_cost * (1.0 + waste_pct / 100.0)
        opex = round(var_cost + fixed_opex, 2)
        notes = (
            "CMVMC Industrial: separação de custo variável BOM e custos fixos fabris.",
            "Conformidade de amortizações IFRS / Decreto Presidencial 207/15.",
        )
        return OperationalProjection("secondary", Decimal(str(rev)), Decimal(str(opex)), notes)

    # Terciário: Saúde (com exames/repasse), Educação (com bolsas/grants), Comércio, Tech, Serviços
    volume = max(0.0, _num(drivers, "volume_units", 500.0))
    freq_or_occ = max(0.0, _num(drivers, "occupancy_or_freq", 12.0))
    avg_ticket = max(0.0, _num(drivers, "avg_ticket_aoa", 45000.0))
    direct_cost_pct = max(0.0, min(95.0, _num(drivers, "direct_cost_pct", 35.0)))
    fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 8000000.0))
    withholding_pct = max(
        0.0,
        min(20.0, _num(drivers, "withholding_tax_pct", 6.5 if sec in ("services", "technology") else 0.0)),
    )

    gross_rev = volume * freq_or_occ * avg_ticket
    extra_opex = 0.0
    if sec == "health":
        lab_exams = max(0.0, _num(drivers, "lab_exams_per_month", 0.0))
        lab_ticket = max(0.0, _num(drivers, "avg_exam_ticket_aoa", 0.0))
        doctor_share_pct = max(0.0, min(80.0, _num(drivers, "doctor_share_pct", 0.0)))
        gross_rev += lab_exams * freq_or_occ * lab_ticket
        extra_opex += gross_rev * (doctor_share_pct / 100.0)
    elif sec == "education":
        scholarship_pct = max(0.0, min(80.0, _num(drivers, "scholarship_discount_pct", 0.0)))
        research_grants = max(0.0, _num(drivers, "research_grants_annual", 0.0))
        gross_rev = gross_rev * (1.0 - scholarship_pct / 100.0) + research_grants

    net_rev = round(gross_rev * (1.0 - withholding_pct / 100.0), 2)
    opex = round(gross_rev * (direct_cost_pct / 100.0) + extra_opex + fixed_opex, 2)
    tier_out = "quaternary" if tier == "quaternary" else "tertiary"
    notes = (
        (
            "Sector Quaternário (Fintech/SaaS): conformidade regulatória (ex.: Aviso BNA n.º 4/25) & retenção 6,5% quando aplicável.",
            "Separação estruturada de OPEX (Tecnológicos, Regulatórios, Comerciais e Operacionais).",
        )
        if tier_out == "quaternary"
        else (
            "Fiscalidade & Retenções (IVA / Retenção B2B quando aplicável).",
            "Fundo de Maneio (NFM) parametrizado pelos PMR (incluindo convênios/seguros) e PMP.",
        )
    )
    return OperationalProjection(tier_out, Decimal(str(net_rev)), Decimal(str(opex)), notes)
