"""Africa Cost Intelligence Platform (ACIP) — Catálogo SSoT, Histórico Multi-Província e Orçamentador Paramétrico."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.application.services import fx_service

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
    return [
        {"product_code": "cimento_50kg", "name_pt": "Cimento Portland 42.5R (50kg)", "name_en": "Portland Cement 42.5R (50kg Bag)", "category": "construction", "unit": "Saco 50kg", "base_price_aoa": 5800.0, "specs": "Resistência estrutural obra civil industrial e comercial"},
        {"product_code": "aco_varao_ton", "name_pt": "Ferro / Varão de Aço Construção", "name_en": "Reinforcing Steel Rebar", "category": "construction", "unit": "Tonelada", "base_price_aoa": 620000.0, "specs": "Aço nervurado A400/A500 para betão armado"},
        {"product_code": "bloco_betao", "name_pt": "Bloco de Betão Estrutural (15cm)", "name_en": "Concrete Masonry Block (15cm)", "category": "construction", "unit": "Unidade", "base_price_aoa": 340.0, "specs": "Bloco vibro-prensado alvenaria"},
        {"product_code": "estrutura_metalica_m2", "name_pt": "Nave Industrial / Estrutura Metálica", "name_en": "Industrial Steel Structure", "category": "construction", "unit": "m²", "base_price_aoa": 145000.0, "specs": "Cobertura isotérmica, pilares e fundações"},
        {"product_code": "painel_solar_550w", "name_pt": "Painel Solar Monocristalino 550W", "name_en": "Monocrystalline Solar Panel 550W", "category": "energy", "unit": "Unidade", "base_price_aoa": 240000.0, "specs": "Eficiência > 21%, garantia 25 anos"},
        {"product_code": "gerador_60kva", "name_pt": "Gerador Diesel Insonorizado 60 kVA", "name_en": "Silent Diesel Generator 60 kVA", "category": "energy", "unit": "Unidade", "base_price_aoa": 7850000.0, "specs": "Backup trifásico industrial automático (ATS)"},
        {"product_code": "gasoleo_litro", "name_pt": "Gasóleo Industrial / Frota", "name_en": "Diesel Fuel", "category": "logistics", "unit": "Litro", "base_price_aoa": 200.0, "specs": "Referência oficial posto Angola"},
        {"product_code": "camara_fria_mod", "name_pt": "Câmara Frigorífica Modular (40m³)", "name_en": "Modular Cold Storage Room (40m³)", "category": "equipment", "unit": "Unidade", "base_price_aoa": 8900000.0, "specs": "Painéis PIR 100mm, conservação −18°C a +4°C"},
        {"product_code": "linha_industrial_base", "name_pt": "Linha de Transformação & Embalamento", "name_en": "Industrial Processing & Packaging Line", "category": "equipment", "unit": "Sistema", "base_price_aoa": 48000000.0, "specs": "Capacidade média PME agro-industrial"},
        {"product_code": "tractor_4x4", "name_pt": "Tractor Agrícola 4x4 (85 HP)", "name_en": "Agricultural Tractor 4x4 (85 HP)", "category": "agriculture", "unit": "Unidade", "base_price_aoa": 22500000.0, "specs": "Tracção integral com alfaias base"},
        {"product_code": "fertilizante_npk_50kg", "name_pt": "Fertilizante NPK 12-24-12 (50kg)", "name_en": "NPK Fertilizer (50kg Bag)", "category": "agriculture", "unit": "Saco 50kg", "base_price_aoa": 54000.0, "specs": "Adubo composto de fundo para cereais e hortícolas"},
        {"product_code": "salario_operario_mes", "name_pt": "Salário Médio Técnico / Operário", "name_en": "Skilled Industrial Worker Monthly Wage", "category": "labor", "unit": "Mês (incl. INSS)", "base_price_aoa": 195000.0, "specs": "Salário base + encargos sociais patronais (8%)"},
        {"product_code": "salario_engenheiro_mes", "name_pt": "Salário Médio Engenheiro / Gestor", "name_en": "Engineer / Plant Manager Monthly Wage", "category": "labor", "unit": "Mês (incl. INSS)", "base_price_aoa": 680000.0, "specs": "Quadro técnico superior industrial"},
        {"product_code": "frete_ton_km", "name_pt": "Frete Rodoviário de Carga (Ton/Km)", "name_en": "Road Freight Logistics (Ton/Km)", "category": "logistics", "unit": "Ton·Km", "base_price_aoa": 185.0, "specs": "Transporte inter-provincial camião 25T"},
        {"product_code": "pos_agt_terminal", "name_pt": "Terminal POS Certificado AGT + ERP", "name_en": "Fiscal Certified POS Terminal", "category": "technology", "unit": "Unidade", "base_price_aoa": 490000.0, "specs": "Inclui licença de facturação electrónica"},
    ]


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

        for reg_key, reg_meta in PROVINCE_LOGISTICS_FACTORS.items():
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
    """Calcula orçamento paramétrico de CAPEX + folha anual a partir da Africa Cost DB."""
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

    def _avg_aoa(code: str, default_aoa: float) -> float:
        matches = [
            fx_service.convert_amount(float(r["price"]), str(r.get("currency") or "AOA"), "AOA")
            for r in live_prices
            if r.get("product_code") == code and str(r.get("country_code") or "").upper() == cc
        ]
        if matches:
            return sum(matches) / len(matches)
        return default_aoa * float(reg["factor"])

    nave_m2_aoa = _avg_aoa("estrutura_metalica_m2", 145000.0)
    cement_aoa = _avg_aoa("cimento_50kg", 5800.0)
    worker_m_aoa = _avg_aoa("salario_operario_mes", 195000.0)
    eng_m_aoa = _avg_aoa("salario_engenheiro_mes", 680000.0)
    solar_panel_aoa = _avg_aoa("painel_solar_550w", 240000.0)

    # Construção civil (estrutura + fundações + cimento)
    construction_aoa = area * nave_m2_aoa * float(arch["civil_factor"]) + (area * 0.85) * cement_aoa
    # Equipamentos & Maquinaria
    equipment_aoa = area * float(arch["equip_per_m2_aoa"]) * float(reg["factor"])
    # Mão-de-obra (12 meses: 15% quadros técnicos/engenheiros + 85% operários)
    mgmnt_count = max(1, round(staff * 0.15))
    ops_count = max(0, staff - mgmnt_count)
    labor_annual_aoa = 12.0 * (mgmnt_count * eng_m_aoa + ops_count * worker_m_aoa)
    # Energia & Utilities (CAPEX energia híbrida/solar para kW requeridos + backup)
    kw_needed = area * float(arch["kw_per_m2"])
    panels_needed = max(4, round((kw_needed * 1000.0) / 550.0))
    utilities_aoa = panels_needed * solar_panel_aoa * 1.45  # inclui inversor + instalação
    # Contingência logística & engenharia (10%)
    subtotal_aoa = construction_aoa + equipment_aoa + labor_annual_aoa + utilities_aoa
    contingency_aoa = subtotal_aoa * 0.10
    total_aoa = subtotal_aoa + contingency_aoa

    def _conv(v_aoa: float) -> float:
        return round(fx_service.convert_amount(v_aoa, "AOA", tgt_ccy), 2)

    construction_c = _conv(construction_aoa)
    equipment_c = _conv(equipment_aoa)
    labor_c = _conv(labor_annual_aoa)
    utilities_c = _conv(utilities_aoa)
    contingency_c = _conv(contingency_aoa)
    total_c = round(construction_c + equipment_c + labor_c + utilities_c + contingency_c, 2)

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
        "totalCost": total_c,
        "costPerM2": round(total_c / area, 2),
        "referenceUnitPrices": {
            "cement50kg": _conv(cement_aoa),
            "steelStructureM2": _conv(nave_m2_aoa),
            "solarPanel550W": _conv(solar_panel_aoa),
            "monthlyWorkerWage": _conv(worker_m_aoa),
        },
        "suggestedProjectItems": [
            {"category": "Construção & Obras Civis", "amount": construction_c, "unit": f"{int(area)} m²"},
            {"category": "Equipamentos & Linha Operacional", "amount": equipment_c, "unit": "Sistema"},
            {"category": "Sistema Energético & Solar/Backup", "amount": utilities_c, "unit": f"{round(kw_needed, 1)} kW"},
            {"category": "Folha Salarial Anual (Ano 1)", "amount": labor_c, "unit": f"{staff} colaboradores"},
            {"category": "Contingência & Logística Regional (10%)", "amount": contingency_c, "unit": prov},
        ],
    }
