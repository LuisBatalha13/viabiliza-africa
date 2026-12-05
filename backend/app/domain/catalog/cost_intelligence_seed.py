"""Africa Cost Intelligence Platform (ACIP) — Catálogo SSoT, Histórico Multi-Província e Orçamentador Paramétrico."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.application.services import fx_service
from app.domain.catalog.cost_products_700 import build_700_cost_products

COST_CATEGORIES: tuple[dict[str, str], ...] = (
    {"code": "construction", "label_pt": "Construção & Materiais", "label_en": "Construction & Materials"},
    {"code": "energy", "label_pt": "Energia & Solar", "label_en": "Energy & Solar"},
    {"code": "equipment", "label_pt": "Equipamentos Industriais", "label_en": "Industrial Equipment"},
    {"code": "agriculture", "label_pt": "Agricultura & Agro-Insumos", "label_en": "Agriculture & Inputs"},
    {"code": "labor", "label_pt": "Salários & Mão-de-Obra", "label_en": "Labor & Wages"},
    {"code": "logistics", "label_pt": "Logística & Combustíveis", "label_en": "Logistics & Fuel"},
    {"code": "technology", "label_pt": "Tecnologia & POS", "label_en": "Technology & IT"},
)

# Multiplicadores regionais de custo logístico / interioridade (referência base Luanda = 1.00)
PROVINCE_LOGISTICS_FACTORS: dict[str, dict[str, Any]] = {
    "AO:Luanda": {"country": "AO", "province": "Luanda", "factor": 1.00, "wage_factor": 1.15},
    "AO:Benguela": {"country": "AO", "province": "Benguela", "factor": 1.06, "wage_factor": 0.94},
    "AO:Huambo": {"country": "AO", "province": "Huambo", "factor": 1.11, "wage_factor": 0.88},
    "AO:Huíla": {"country": "AO", "province": "Huíla", "factor": 1.13, "wage_factor": 0.87},
    "AO:Cabinda": {"country": "AO", "province": "Cabinda", "factor": 1.18, "wage_factor": 1.05},
    "ZA:Johannesburg": {"country": "ZA", "province": "Johannesburg", "factor": 0.88, "wage_factor": 1.25},
    "MZ:Maputo": {"country": "MZ", "province": "Maputo", "factor": 0.96, "wage_factor": 0.86},
    "NA:Windhoek": {"country": "NA", "province": "Windhoek", "factor": 0.95, "wage_factor": 1.10},
    "BW:Gaborone": {"country": "BW", "province": "Gaborone", "factor": 0.94, "wage_factor": 1.08},
    "ZM:Lusaka": {"country": "ZM", "province": "Lusaka", "factor": 1.03, "wage_factor": 0.82},
    "NG:Lagos": {"country": "NG", "province": "Lagos", "factor": 0.92, "wage_factor": 0.90},
    "CV:Praia": {"country": "CV", "province": "Praia", "factor": 1.08, "wage_factor": 1.04},
}


def get_seed_cost_products() -> list[dict[str, Any]]:
    """Devolve o catálogo completo SSoT ACIP (700 produtos curados: 100 por setor)."""
    return build_700_cost_products()


_ANCHOR_CODES = frozenset({
    "cimento_50kg", "aco_varao_ton", "bloco_betao", "estrutura_metalica_m2",
    "painel_solar_550w", "gerador_60kva", "gasoleo_litro", "camara_fria_mod",
    "linha_industrial_base", "tractor_4x4", "fertilizante_npk_50kg",
    "salario_operario_mes", "salario_engenheiro_mes", "frete_ton_km", "pos_agt_terminal",
})


def get_seed_market_prices() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Gera cotações multi-província/país e série histórica de 6 meses para ACIP."""
    today = datetime.now(timezone.utc).date().isoformat()
    products = get_seed_cost_products()
    prices: list[dict[str, Any]] = []
    history: list[dict[str, Any]] = []

    supplier_by_cat = {
        "construction": ("Bricomat / Cimangola Distribuição", "Fábrica / Grossista Materiais"),
        "energy": ("Siluz Energia & Solar", "Enertech SADC"),
        "equipment": ("Ovarmat Equipamentos", "SADC Machinery Hub"),
        "agriculture": ("Agrolider / Agroshop", "Coop Agro Regional"),
        "labor": ("Inquérito Salarial INEFOP / Mercado", "Benchmark Sectorial RH"),
        "logistics": ("Corredor Logístico / Sonangol Ref.", "Operador Rodoviário SADC"),
        "technology": ("NCR / Sistec Angola", "Integrador Certificado"),
    }

    periods = [
        ("2026-07", 0.90),
        ("2026-08", 0.92),
        ("2026-09", 0.94),
        ("2026-10", 0.97),
        ("2026-11", 0.99),
        ("2026-12", 1.00),
    ]

    for prod in products:
        code = prod["product_code"]
        cat = prod["category"]
        base_aoa = float(prod["base_price_aoa"])
        sup_primary, sup_secondary = supplier_by_cat.get(cat, ("Fornecedor Verificado", "Grossista Regional"))

        target_regions = (
            PROVINCE_LOGISTICS_FACTORS.items()
            if code in _ANCHOR_CODES
            else [("AO:Luanda", PROVINCE_LOGISTICS_FACTORS["AO:Luanda"])]
        )
        for reg_key, reg_meta in target_regions:
            cc = reg_meta["country"]
            prov = reg_meta["province"]
            target_ccy = "AOA" if cc == "AO" else ("ZAR" if cc == "ZA" else ("MZN" if cc == "MZ" else ("NAD" if cc == "NA" else ("BWP" if cc == "BW" else ("ZMW" if cc == "ZM" else ("NGN" if cc == "NG" else "CVE"))))))
            mult = reg_meta["wage_factor"] if cat == "labor" else reg_meta["factor"]

            px_aoa = base_aoa * mult
            px_local = fx_service.convert_amount(px_aoa, "AOA", target_ccy)
            # Duas fontes por produto nas praças principais AO/SADC para suportar min/avg/max reais
            prices.append(
                {
                    "product_code": code,
                    "product_name": prod["name_pt"],
                    "country_code": cc,
                    "province": prov,
                    "supplier_name": sup_primary,
                    "price": round(px_local, 2),
                    "currency": target_ccy,
                    "unit": prod["unit"],
                    "source_type": "retail_board",
                    "verified": True,
                    "collected_at": today,
                }
            )
            if cc in ("AO", "ZA", "MZ"):
                prices.append(
                    {
                        "product_code": code,
                        "product_name": prod["name_pt"],
                        "country_code": cc,
                        "province": prov,
                        "supplier_name": sup_secondary,
                        "price": round(px_local * 1.055, 2),
                        "currency": target_ccy,
                        "unit": prod["unit"],
                        "source_type": "partner_erp",
                        "verified": True,
                        "collected_at": today,
                    }
                )

            avg_now = px_local * (1.0275 if cc in ("AO", "ZA", "MZ") else 1.0)
            for ym, factor in periods:
                h_avg = round(avg_now * factor, 2)
                history.append(
                    {
                        "product_code": code,
                        "country_code": cc,
                        "province": prov,
                        "period_ym": ym,
                        "average_price": h_avg,
                        "minimum_price": round(h_avg * 0.94, 2),
                        "maximum_price": round(h_avg * 1.07, 2),
                        "currency": target_ccy,
                        "sample_count": 4 if cc in ("AO", "ZA") else 2,
                    }
                )

    return prices, history


PROJECT_ARCHETYPES: dict[str, dict[str, Any]] = {
    "factory": {
        "label_pt": "Unidade Industrial / Fábrica",
        "label_en": "Industrial Factory",
        "civil_factor": 1.00,
        "equip_per_m2_aoa": 78000.0,
        "kw_per_m2": 0.08,
        "sector_code": "manufacturing",
    },
    "warehouse": {
        "label_pt": "Armazém Logístico & Cadeia de Frio",
        "label_en": "Logistics Warehouse & Cold Chain",
        "civil_factor": 0.82,
        "equip_per_m2_aoa": 52000.0,
        "kw_per_m2": 0.05,
        "sector_code": "transport",
    },
    "agro_farm": {
        "label_pt": "Agro-Indústria & Processamento",
        "label_en": "Agro-Industrial Processing",
        "civil_factor": 0.72,
        "equip_per_m2_aoa": 65000.0,
        "kw_per_m2": 0.06,
        "sector_code": "agroindustry",
    },
    "clinic": {
        "label_pt": "Clínica Médica / Centro Diagnóstico",
        "label_en": "Medical Clinic / Diagnostic Center",
        "civil_factor": 1.35,
        "equip_per_m2_aoa": 145000.0,
        "kw_per_m2": 0.10,
        "sector_code": "health",
    },
    "hotel": {
        "label_pt": "Hotel & Complexo Turístico",
        "label_en": "Hotel & Hospitality",
        "civil_factor": 1.45,
        "equip_per_m2_aoa": 92000.0,
        "kw_per_m2": 0.09,
        "sector_code": "tourism",
    },
    "solar_plant": {
        "label_pt": "Central Solar / Mini-Rede Híbrida",
        "label_en": "Solar Power Plant / Hybrid Mini-Grid",
        "civil_factor": 0.35,
        "equip_per_m2_aoa": 135000.0,
        "kw_per_m2": 0.18,
        "sector_code": "energy",
    },
    "retail_store": {
        "label_pt": "Supermercado / Centro Comercial",
        "label_en": "Retail & Commercial Center",
        "civil_factor": 0.95,
        "equip_per_m2_aoa": 58000.0,
        "kw_per_m2": 0.07,
        "sector_code": "retail",
    },
}


def compute_parametric_project_costing(
    *,
    project_type: str,
    country_code: str,
    province: str,
    area_m2: float,
    employees: int,
    target_currency: str,
    live_prices: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calcula orçamento paramétrico separado de CAPEX (investimento) e OPEX (Ano 1) via Africa Cost DB."""
    p_type = (project_type or "factory").strip().lower()
    arch = PROJECT_ARCHETYPES.get(p_type, PROJECT_ARCHETYPES["factory"])
    cc = (country_code or "AO").strip().upper()
    prov = (province or "Luanda").strip()

    area = max(50.0, float(area_m2 or 1000.0))
    staff = max(1, int(employees or 10))
    tgt_ccy = fx_service.normalize_currency(target_currency, default="AOA")

    # Extrair multiplicador regional e preços vivos da Cost DB
    reg_key = f"{cc}:{prov}"
    reg = PROVINCE_LOGISTICS_FACTORS.get(reg_key)
    if reg is None:
        reg = next((v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == cc), {"factor": 1.0, "wage_factor": 1.0})

    def _avg_aoa(code: str, default_aoa: float, *, is_labor: bool = False) -> float:
        matches = [
            fx_service.convert_amount(float(r["price"]), str(r.get("currency") or "AOA"), "AOA")
            for r in live_prices
            if r.get("product_code") == code and str(r.get("country_code") or "").upper() == cc
        ]
        if matches:
            return sum(matches) / len(matches)
        m = float(reg["wage_factor"] if is_labor else reg["factor"])
        return default_aoa * m

    nave_m2_aoa = _avg_aoa("estrutura_metalica_m2", 145000.0)
    cement_aoa = _avg_aoa("cimento_50kg", 5800.0)
    worker_m_aoa = _avg_aoa("salario_operario_mes", 195000.0, is_labor=True)
    eng_m_aoa = _avg_aoa("salario_engenheiro_mes", 680000.0, is_labor=True)
    solar_panel_aoa = _avg_aoa("painel_solar_550w", 240000.0)
    diesel_aoa = _avg_aoa("gasoleo_litro", 300.0)
    ferti_aoa = _avg_aoa("fertilizante_npk_50kg", 38000.0)
    freight_aoa = _avg_aoa("frete_ton_km", 280.0)

    # ── CAPEX (Investimento Inicial) ───────────────────────────────────────────
    construction_aoa = area * nave_m2_aoa * float(arch["civil_factor"]) + (area * 0.85) * cement_aoa
    equipment_aoa = area * float(arch["equip_per_m2_aoa"]) * float(reg["factor"])
    kw_needed = area * float(arch["kw_per_m2"])
    panels_needed = max(4, round((kw_needed * 1000.0) / 550.0))
    utilities_aoa = panels_needed * solar_panel_aoa * 1.45  # inclui inversor + instalação
    capex_sub_aoa = construction_aoa + equipment_aoa + utilities_aoa
    contingency_aoa = capex_sub_aoa * 0.10

    # ── OPEX Anual (Ano 1 — Pessoal, Energia, Insumos & Manutenção) ────────────
    mgmnt_count = max(1, round(staff * 0.15))
    ops_count = max(0, staff - mgmnt_count)
    labor_annual_aoa = 12.0 * (mgmnt_count * eng_m_aoa + ops_count * worker_m_aoa)
    energy_opex_aoa = max(1200.0, kw_needed * 850.0) * diesel_aoa
    if p_type == "agro_farm":
        materials_opex_aoa = max(10.0, area / 100.0) * ferti_aoa * 12.0 + area * 6500.0
    elif p_type == "factory":
        materials_opex_aoa = equipment_aoa * 0.42
    elif p_type in ("warehouse", "retail_store"):
        materials_opex_aoa = area * 4200.0 + max(1000.0, area * 0.5) * freight_aoa
    elif p_type == "clinic":
        materials_opex_aoa = equipment_aoa * 0.28
    elif p_type == "hotel":
        materials_opex_aoa = area * 14500.0
    else:
        materials_opex_aoa = equipment_aoa * 0.04
    maintenance_opex_aoa = equipment_aoa * 0.03 + construction_aoa * 0.01

    def _conv(v_aoa: float) -> float:
        return round(fx_service.convert_amount(v_aoa, "AOA", tgt_ccy), 2)

    construction_c = _conv(construction_aoa)
    equipment_c = _conv(equipment_aoa)
    utilities_c = _conv(utilities_aoa)
    contingency_c = _conv(contingency_aoa)
    capex_total_c = round(construction_c + equipment_c + utilities_c + contingency_c, 2)

    labor_c = _conv(labor_annual_aoa)
    energy_opex_c = _conv(energy_opex_aoa)
    materials_opex_c = _conv(materials_opex_aoa)
    maintenance_opex_c = _conv(maintenance_opex_aoa)
    opex_total_c = round(labor_c + energy_opex_c + materials_opex_c + maintenance_opex_c, 2)

    capex_items = [
        {
            "item_type": "capex",
            "category": "Construção & Obras Civis",
            "description": f"Infraestrutura civil e nave ({int(area)} m², {prov})",
            "quantity": int(area),
            "unit": "m²",
            "unit_price": round(construction_c / area, 2),
            "amount": construction_c,
            "cost_center": "CC-06",
            "asset_class": "buildings_industrial",
        },
        {
            "item_type": "capex",
            "category": "Equipamentos & Linhas",
            "description": f"Equipamentos produtivos ({arch['label_pt']})",
            "quantity": 1,
            "unit": "Sistema",
            "unit_price": equipment_c,
            "amount": equipment_c,
            "cost_center": "CC-01",
            "asset_class": "machinery_industrial",
        },
        {
            "item_type": "capex",
            "category": "Energia Solar & Utilities",
            "description": f"Sistema solar fotovoltaico + inversores ({round(kw_needed, 1)} kW)",
            "quantity": panels_needed,
            "unit": "Painel/Kit",
            "unit_price": round(utilities_c / panels_needed, 2),
            "amount": utilities_c,
            "cost_center": "CC-05",
            "asset_class": "machinery_industrial",
        },
        {
            "item_type": "capex",
            "category": "Contingência & Engenharia",
            "description": f"Contingência técnica e logística regional (10% · {prov})",
            "quantity": 1,
            "unit": "Lote",
            "unit_price": contingency_c,
            "amount": contingency_c,
            "cost_center": "CC-06",
            "asset_class": "intangibles",
        },
    ]

    opex_items = [
        {
            "item_type": "opex",
            "category": "Custos com Pessoal",
            "description": f"Folha salarial anual e encargos ({staff} colaboradores)",
            "quantity": 12,
            "unit": "mês",
            "unit_price": round(labor_c / 12.0, 2),
            "amount": labor_c,
            "cost_center": "CC-04",
        },
        {
            "item_type": "opex",
            "category": "Matéria-Prima e Insumos",
            "description": f"Matérias-primas, consumíveis e operações ({arch['label_pt']})",
            "quantity": 12,
            "unit": "mês",
            "unit_price": round(materials_opex_c / 12.0, 2),
            "amount": materials_opex_c,
            "cost_center": "CC-01",
        },
        {
            "item_type": "opex",
            "category": "Energia e Combustível",
            "description": f"Consumo anual de energia e combustível backup ({round(kw_needed, 1)} kW)",
            "quantity": 12,
            "unit": "mês",
            "unit_price": round(energy_opex_c / 12.0, 2),
            "amount": energy_opex_c,
            "cost_center": "CC-05",
        },
        {
            "item_type": "opex",
            "category": "Manutenção e Seguros",
            "description": "Manutenção preventiva de activos e seguros operacionais (3% eq. / 1% civil)",
            "quantity": 12,
            "unit": "mês",
            "unit_price": round(maintenance_opex_c / 12.0, 2),
            "amount": maintenance_opex_c,
            "cost_center": "CC-05",
        },
    ]

    return {
        "projectType": p_type,
        "projectTypeLabel": arch["label_pt"],
        "sectorCode": arch["sector_code"],
        "country": cc,
        "province": prov,
        "area_m2": area,
        "employees": staff,
        "estimatedPowerKw": round(kw_needed, 1),
        "currency": tgt_ccy,
        "regionalLogisticsFactor": reg["factor"],
        "constructionCost": construction_c,
        "equipmentCost": equipment_c,
        "laborCost": labor_c,
        "utilitiesCost": utilities_c,
        "contingencyCost": contingency_c,
        "energyOpexCost": energy_opex_c,
        "materialsOpexCost": materials_opex_c,
        "maintenanceOpexCost": maintenance_opex_c,
        "capexTotal": capex_total_c,
        "opexTotalAnnual": opex_total_c,
        "totalCost": capex_total_c,
        "costPerM2": round(capex_total_c / area, 2),
        "referenceUnitPrices": {
            "cement50kg": _conv(cement_aoa),
            "steelStructureM2": _conv(nave_m2_aoa),
            "solarPanel550W": _conv(solar_panel_aoa),
            "monthlyWorkerWage": _conv(worker_m_aoa),
            "dieselLiter": _conv(diesel_aoa),
        },
        "capexItems": capex_items,
        "opexItems": opex_items,
        "suggestedProjectItems": [
            {"category": "CAPEX · Construção & Obras Civis", "amount": construction_c, "unit": f"{int(area)} m²"},
            {"category": "CAPEX · Equipamentos & Linha Operacional", "amount": equipment_c, "unit": "Sistema"},
            {"category": "CAPEX · Sistema Energético & Solar/Backup", "amount": utilities_c, "unit": f"{round(kw_needed, 1)} kW"},
            {"category": "CAPEX · Contingência & Logística (10%)", "amount": contingency_c, "unit": prov},
            {"category": "OPEX (Ano 1) · Pessoal, Insumos, Energia & Manut.", "amount": opex_total_c, "unit": f"{staff} colab. / ano"},
        ],
    }
