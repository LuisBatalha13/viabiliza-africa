"""Catálogo SSoT da Ponte Industrial OEM (China -> Angola/SADC · 4 Sectores Produtivos)
e Motor Determinístico de Simulação VCI Landed Cost + Leasing Industrial Tripartido.
"""

from __future__ import annotations

from typing import Any

INDUSTRIAL_SECTORS: tuple[dict[str, str], ...] = (
    {"id": "primary_agro_mining", "label_pt": "Sector Primário · Agroindústria, Rega & Mineração"},
    {"id": "secondary_manufacturing", "label_pt": "Sector Secundário · Indústria Transformadora & Construção"},
    {"id": "tertiary_energy_logistics", "label_pt": "Sector Terciário · Energia Solar Industrial & Logística Frio"},
    {"id": "quaternary_tech_telecom", "label_pt": "Sector Quaternário · Telemetria IoT, Telecom & Data Center"},
)

OEM_REFERENCE_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "oem_code": "OEM-CN-AGRO-01",
        "manufacturer_name": "Henan Jinrui / Buhler-Tier Agro Machinery (CN)",
        "origin_country": "CN",
        "sector_code": "primary_agro_mining",
        "equipment_name": "Linha Completa de Moagem de Milho & Fuba (50 Ton/Dia · Turnkey)",
        "hs_code_suggested": "8437.80.00",
        "fob_price_usd": 245000.0,
        "estimated_freight_sadc_usd": 18500.0,
        "lead_time_days": 65,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 24,
        "leasing_eligible": True,
        "specs_summary": "Limpeza, desgerminação, moagem pneumática, ensacamento automático 25/50kg + painel PLC.",
    },
    {
        "oem_code": "OEM-CN-AGRO-02",
        "manufacturer_name": "Shandong ColdChain Systems (CN)",
        "origin_country": "CN",
        "sector_code": "primary_agro_mining",
        "equipment_name": "Complexo Frigorífico Modular Agroalimentar (500 m³ · -18°C / +4°C)",
        "hs_code_suggested": "8418.69.00",
        "fob_price_usd": 132000.0,
        "estimated_freight_sadc_usd": 12400.0,
        "lead_time_days": 50,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 24,
        "leasing_eligible": True,
        "specs_summary": "Painéis PIR 150mm, compressores Bitzer/Copeland, monitorização IoT de temperatura e backup gerador.",
    },
    {
        "oem_code": "OEM-CN-IND-01",
        "manufacturer_name": "QGM Zenith Industrial Machinery (CN)",
        "origin_country": "CN",
        "sector_code": "secondary_manufacturing",
        "equipment_name": "Fábrica Automática de Blocos & Pavês de Betão (12.000 blocos/turno)",
        "hs_code_suggested": "8474.80.00",
        "fob_price_usd": 185000.0,
        "estimated_freight_sadc_usd": 16000.0,
        "lead_time_days": 60,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 24,
        "leasing_eligible": True,
        "specs_summary": "Central dosadora, misturador planetário, prensa vibro-hidráulica, empilhador automático e moldes.",
    },
    {
        "oem_code": "OEM-CN-IND-02",
        "manufacturer_name": "Jiangsu Newamstar Packaging (CN)",
        "origin_country": "CN",
        "sector_code": "secondary_manufacturing",
        "equipment_name": "Linha Automática de Engarrafamento de Água & Sumos (6.000 BPH)",
        "hs_code_suggested": "8422.30.00",
        "fob_price_usd": 290000.0,
        "estimated_freight_sadc_usd": 21000.0,
        "lead_time_days": 75,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 24,
        "leasing_eligible": True,
        "specs_summary": "Sopradora PET, monobloco lavagem/enchimento/capsulagem, rotuladora e embaladora termo-retráctil.",
    },
    {
        "oem_code": "OEM-CN-ENE-01",
        "manufacturer_name": "Sungrow / CATL Industrial Microgrid Partner (CN)",
        "origin_country": "CN",
        "sector_code": "tertiary_energy_logistics",
        "equipment_name": "Central Solar Fotovoltaica Híbrida Industrial (500 kWp + 1 MWh BESS LFP)",
        "hs_code_suggested": "8501.72.00",
        "fob_price_usd": 310000.0,
        "estimated_freight_sadc_usd": 22000.0,
        "lead_time_days": 55,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 36,
        "leasing_eligible": True,
        "specs_summary": "Reduz dependência de diesel em 70%+, com baterias LFP em contentor 20ft e inversores híbridos.",
    },
    {
        "oem_code": "OEM-CN-TECH-01",
        "manufacturer_name": "Huawei / ZTE Industrial Edge Partner (CN)",
        "origin_country": "CN",
        "sector_code": "quaternary_tech_telecom",
        "equipment_name": "Micro Data Center Modular & Kit Telemetria Industrial IoT (4 Racks · 40 kW)",
        "hs_code_suggested": "8471.50.00",
        "fob_price_usd": 148000.0,
        "estimated_freight_sadc_usd": 9500.0,
        "lead_time_days": 45,
        "sgs_bv_inspection_included": True,
        "spare_parts_24m_included": True,
        "local_engineer_training_included": True,
        "warranty_months": 24,
        "leasing_eligible": True,
        "specs_summary": "Refrigeração in-row, UPS redundante, controlo biométrico e sensores IoT para telemetria InvestControl 360.",
    },
)

# Parâmetros fiscais indicativos por país SADC para bens de capital industriais (com benefício de investimento / regime geral)
SADC_CAPITAL_GOODS_TAX_PROFILE: dict[str, dict[str, float | str]] = {
    "AO": {"duty_rate": 0.02, "vat_rate": 0.14, "port_logistics_rate": 0.045, "port_name": "Porto de Luanda / Lobito"},
    "MZ": {"duty_rate": 0.025, "vat_rate": 0.16, "port_logistics_rate": 0.04, "port_name": "Porto de Maputo / Beira"},
    "NA": {"duty_rate": 0.0, "vat_rate": 0.15, "port_logistics_rate": 0.035, "port_name": "Port of Walvis Bay"},
    "ZA": {"duty_rate": 0.0, "vat_rate": 0.15, "port_logistics_rate": 0.03, "port_name": "Port of Durban / Cape Town"},
    "ZM": {"duty_rate": 0.0, "vat_rate": 0.16, "port_logistics_rate": 0.055, "port_name": "Corredor Lobito / Walvis Bay"},
}

FINANCING_PARTNER_RATES_USD: dict[str, dict[str, Any]] = {
    "local_bank": {
        "label_pt": "Banco Comercial / Locadora Financeira Local",
        "annual_rate_usd": 0.115,
        "min_down_payment_pct": 15.0,
    },
    "dfi_bda_afrexim": {
        "label_pt": "Banco de Fomento / DFI (BDA · Afreximbank · BAD)",
        "annual_rate_usd": 0.085,
        "min_down_payment_pct": 10.0,
    },
    "sinosure_vendor_credit": {
        "label_pt": "Linha OEM / Crédito Fornecedor com Seguro Sinosure",
        "annual_rate_usd": 0.075,
        "min_down_payment_pct": 15.0,
    },
}


def simulate_tripartite_leasing(
    *,
    oem_item: dict[str, Any],
    destination_country: str = "AO",
    quantity: int = 1,
    financing_partner_type: str = "local_bank",
    lease_term_months: int = 60,
    down_payment_pct: float = 15.0,
    apply_investment_incentive: bool = False,
) -> dict[str, Any]:
    """Cálculo determinístico de Landed Cost (VCI) + Prestação de Leasing Industrial Tripartido."""
    qty = max(1, int(quantity))
    cc = destination_country.strip().upper()[:2]
    tax_cfg = SADC_CAPITAL_GOODS_TAX_PROFILE.get(cc, SADC_CAPITAL_GOODS_TAX_PROFILE["AO"])
    fin_cfg = FINANCING_PARTNER_RATES_USD.get(financing_partner_type, FINANCING_PARTNER_RATES_USD["local_bank"])

    fob_total = round(float(oem_item["fob_price_usd"]) * qty, 2)
    freight_total = round(float(oem_item.get("estimated_freight_sadc_usd") or 0.0) * qty, 2)
    insurance_total = round((fob_total + freight_total) * 0.012, 2)
    cif_total = round(fob_total + freight_total + insurance_total, 2)

    duty_rate = 0.0 if apply_investment_incentive else float(tax_cfg["duty_rate"])
    vat_rate = float(tax_cfg["vat_rate"])
    port_rate = float(tax_cfg["port_logistics_rate"])

    customs_duty = round(cif_total * duty_rate, 2)
    vat_amount = round((cif_total + customs_duty) * vat_rate, 2)
    port_and_clearance = round(cif_total * port_rate, 2)
    sgs_inspection_fee = round(max(1200.0, fob_total * 0.005), 2)

    total_duties_and_taxes = round(customs_duty + vat_amount, 2)
    landed_cost_total = round(cif_total + total_duties_and_taxes + port_and_clearance + sgs_inspection_fee, 2)

    dp_pct = max(float(fin_cfg["min_down_payment_pct"]), min(50.0, float(down_payment_pct)))
    down_payment_usd = round(landed_cost_total * (dp_pct / 100.0), 2)
    financed_principal_usd = round(landed_cost_total - down_payment_usd, 2)

    term = max(12, min(120, int(lease_term_months)))
    monthly_rate = float(fin_cfg["annual_rate_usd"]) / 12.0
    if monthly_rate > 0:
        pmt = financed_principal_usd * (monthly_rate * (1 + monthly_rate) ** term) / (((1 + monthly_rate) ** term) - 1)
    else:
        pmt = financed_principal_usd / term
    monthly_lease_usd = round(pmt, 2)
    total_lease_payments = round(monthly_lease_usd * term + down_payment_usd, 2)

    return {
        "oem_code": oem_item["oem_code"],
        "equipment_name": oem_item["equipment_name"],
        "manufacturer_name": oem_item["manufacturer_name"],
        "hs_code_suggested": oem_item["hs_code_suggested"],
        "destination_country": cc,
        "destination_port": tax_cfg["port_name"],
        "quantity": qty,
        "vci_breakdown": {
            "fob_total_usd": fob_total,
            "freight_total_usd": freight_total,
            "insurance_total_usd": insurance_total,
            "cif_total_usd": cif_total,
            "customs_duty_usd": customs_duty,
            "vat_usd": vat_amount,
            "total_duties_and_taxes_usd": total_duties_and_taxes,
            "port_and_clearance_usd": port_and_clearance,
            "sgs_bv_inspection_usd": sgs_inspection_fee,
            "vci_landed_cost_total_usd": landed_cost_total,
            "investment_incentive_applied": apply_investment_incentive,
        },
        "tripartite_leasing": {
            "financing_partner_type": financing_partner_type,
            "financing_partner_label": fin_cfg["label_pt"],
            "annual_rate_usd_pct": round(float(fin_cfg["annual_rate_usd"]) * 100.0, 2),
            "lease_term_months": term,
            "down_payment_pct": dp_pct,
            "down_payment_usd": down_payment_usd,
            "financed_principal_usd": financed_principal_usd,
            "estimated_monthly_lease_usd": monthly_lease_usd,
            "total_cost_over_lease_usd": total_lease_payments,
            "regulatory_model": (
                "Leasing Tripartido Não-Custodial: OEM fornece com inspecção SGS/BV + kit peças 24m; "
                "Banco/DFI/Sinosure financia o activo; Viabiliza+Africa garante viabilidade VDI, cálculo VCI, "
                "engenheiros nacionais (80–95%) e monitorização contínua via InvestControl 360."
            ),
        },
        "quality_and_talent_safeguards": {
            "sgs_bv_inspection_mandatory": bool(oem_item.get("sgs_bv_inspection_included", True)),
            "spare_parts_24m_mandatory": bool(oem_item.get("spare_parts_24m_included", True)),
            "local_engineer_training_mandatory": bool(oem_item.get("local_engineer_training_included", True)),
            "warranty_months": int(oem_item.get("warranty_months", 24)),
        },
    }
