"""Motor de ingestão operacional multissetorial V2.0 (Fase 3: Primário, Secundário, Terciário)."""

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
    "retail": "tertiary",
    "transport": "tertiary",
    "tourism": "tertiary",
    "health": "tertiary",
    "education": "tertiary",
    "services": "tertiary",
    "technology": "tertiary",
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

    tier = resolve_sector_tier(sector)

    if tier == "primary":
        units = max(0.0, _num(drivers, "units", 50.0))             # ha / cabeças / embarcações
        yield_per_unit = max(0.0, _num(drivers, "yield_per_unit", 4.0))  # ton/ha ou kg/un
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
            "Elegível a crédito bonificado BNA 10/2020 e benefícios fiscais AIPEX.",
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
            "Amortizações ao abrigo do Decreto Presidencial 207/15.",
        )
        return OperationalProjection("secondary", Decimal(str(rev)), Decimal(str(opex)), notes)

    # Terciário: Comércio, Transporte, Turismo, Saúde, Educação, Serviços/Tech
    volume = max(0.0, _num(drivers, "volume_units", 500.0))
    freq_or_occ = max(0.0, _num(drivers, "occupancy_or_freq", 12.0))
    avg_ticket = max(0.0, _num(drivers, "avg_ticket_aoa", 45000.0))
    direct_cost_pct = max(0.0, min(95.0, _num(drivers, "direct_cost_pct", 35.0)))
    fixed_opex = max(0.0, _num(drivers, "fixed_opex_annual", 8000000.0))
    withholding_pct = max(0.0, min(20.0, _num(drivers, "withholding_tax_pct", 6.5 if (sector or "").lower() in ("services", "technology") else 0.0)))

    gross_rev = volume * freq_or_occ * avg_ticket
    net_rev = round(gross_rev * (1.0 - withholding_pct / 100.0), 2)
    opex = round(gross_rev * (direct_cost_pct / 100.0) + fixed_opex, 2)
    notes = (
        "Fiscalidade Angola: IVA regime geral 14% / retenção na fonte 6,5% em serviços B2B.",
        "Fundo de Maneio (NFM) parametrizado pelos PMR e PMP operacionais.",
    )
    return OperationalProjection("tertiary", Decimal(str(net_rev)), Decimal(str(opex)), notes)
