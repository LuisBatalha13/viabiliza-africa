"""V-MICO Dynamic Budget Generator & InvestControl 360 Market Risk Engine.

Implementa:
1. Parser matemático seguro baseado em AST (`safe_eval_formula`) sem `eval()`.
2. Biblioteca curada de `BudgetTemplate` + `BudgetLine` com fórmulas paramétricas
   ligadas em tempo real aos preços validados do V-MICO (`cost_market_prices` / `cost_products`).
3. Motor de detecção de risco inflacionário V-MICO -> Impacto no `CPI / EAC` de
   projectos activos no `InvestControl 360`.
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Any

from app.application.services import fx_service
from app.domain.catalog.cost_intelligence_seed import PROVINCE_LOGISTICS_FACTORS

_BINARY_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCS: dict[str, Any] = {
    "min": min,
    "max": max,
    "round": round,
    "abs": abs,
    "sqrt": math.sqrt,
    "ceil": math.ceil,
    "floor": math.floor,
}


def safe_eval_formula(expression: str, variables: dict[str, float]) -> float:
    """Avalia fórmula aritmética parametrizada usando AST estrito (zero exec/eval arbitrário)."""
    expr = str(expression or "0").strip()
    if not expr:
        return 0.0
    tree = ast.parse(expr, mode="eval")

    def _visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in variables:
                raise ValueError(f"Variável desconhecida na fórmula: {node.id}")
            return float(variables[node.id])
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
            left = _visit(node.left)
            right = _visit(node.right)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                return 0.0
            if isinstance(node.op, ast.Pow) and abs(right) > 6:
                raise ValueError("Expoente excessivo na fórmula.")
            return float(_BINARY_OPS[type(node.op)](left, right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return float(_UNARY_OPS[type(node.op)](_visit(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            if node.keywords:
                raise ValueError("Keyword args não permitidos em fórmulas.")
            args = [_visit(a) for a in node.args]
            return float(_SAFE_FUNCS[node.func.id](*args))
        raise ValueError(f"Expressão não autorizada na fórmula: {ast.dump(node)}")

    val = _visit(tree)
    return 0.0 if (math.isnan(val) or math.isinf(val)) else float(val)


def get_seed_budget_templates() -> list[dict[str, Any]]:
    """Templates paramétricos padrão (incluindo water_factory da especificação V-MICO)."""
    return [
        {
            "template_code": "water_factory",
            "name_pt": "Fábrica de Água & Dessalinização / Engarrafamento",
            "name_en": "Water & Desalination Bottling Plant",
            "sector": "manufacturing",
            "project_type": "water_factory",
            "project_size": "medium",
            "default_capacity": 10000.0,
            "capacity_unit": "m³/mês",
            "default_area_m2": 1800.0,
            "default_employees": 38,
            "lines": [
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-1000",
                    "category": "Terreno & Obras Civis",
                    "description": "Edifício industrial, laboratório de qualidade & fundações",
                    "product_code": "estrutura_metalica_m2",
                    "quantity_formula": "area",
                    "unit_cost_formula": "live_price * 1.15",
                    "unit": "m²",
                    "cost_center": "CC-06",
                    "asset_class": "buildings_industrial",
                    "sort_order": 1,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-2000",
                    "category": "Cimento & Reservatórios",
                    "description": "Reservatórios de água bruta/permeada e alvenaria técnica",
                    "product_code": "cimento_50kg",
                    "quantity_formula": "max(400, capacity * 0.14)",
                    "unit_cost_formula": "live_price",
                    "unit": "Saco 50kg",
                    "cost_center": "CC-06",
                    "asset_class": "buildings_industrial",
                    "sort_order": 2,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-5000",
                    "category": "Equipamentos RO & Engarrafamento",
                    "description": "Skid de osmose inversa, pré/pós-tratamento e linha de envase",
                    "product_code": "linha_industrial_base",
                    "quantity_formula": "max(1, ceil(capacity / 10000))",
                    "unit_cost_formula": "live_price * 0.85 * regional_factor",
                    "unit": "Sistema",
                    "cost_center": "CC-01",
                    "asset_class": "machinery_industrial",
                    "sort_order": 3,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-9000",
                    "category": "Energia Solar & Autonomia",
                    "description": "Campo fotovoltaico de apoio à bombagem",
                    "product_code": "painel_solar_550w",
                    "quantity_formula": "max(16, ceil(capacity * 0.008))",
                    "unit_cost_formula": "live_price * 1.40",
                    "unit": "Kit Painel",
                    "cost_center": "CC-05",
                    "asset_class": "machinery_industrial",
                    "sort_order": 4,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-1000",
                    "category": "Recursos Humanos Técnicos",
                    "description": "Equipa operacional de planta, qualidade & engarrafamento (12 meses)",
                    "product_code": "salario_operario_mes",
                    "quantity_formula": "employees * 12",
                    "unit_cost_formula": "live_price * 1.25",
                    "unit": "homem-mês",
                    "cost_center": "CC-02",
                    "asset_class": "opex",
                    "sort_order": 5,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-2000",
                    "category": "Energia & Bombagem",
                    "description": "Consumo energético de backup e logística anual",
                    "product_code": "gasoleo_litro",
                    "quantity_formula": "max(6000, capacity * 1.8)",
                    "unit_cost_formula": "live_price",
                    "unit": "Litro",
                    "cost_center": "CC-05",
                    "asset_class": "opex",
                    "sort_order": 6,
                },
            ],
        },
        {
            "template_code": "factory",
            "name_pt": "Unidade Fabril / Transformadora",
            "name_en": "Industrial Manufacturing Plant",
            "sector": "manufacturing",
            "project_type": "factory",
            "project_size": "medium",
            "default_capacity": 5000.0,
            "capacity_unit": "ton/ano",
            "default_area_m2": 3000.0,
            "default_employees": 75,
            "lines": [
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-1001",
                    "category": "Nave Industrial & Infraestrutura",
                    "description": "Nave metálica industrial e pavimento reforçado",
                    "product_code": "estrutura_metalica_m2",
                    "quantity_formula": "area",
                    "unit_cost_formula": "live_price * 1.20",
                    "unit": "m²",
                    "cost_center": "CC-06",
                    "asset_class": "buildings_industrial",
                    "sort_order": 1,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-1002",
                    "category": "Obras Civis & Betão",
                    "description": "Cimento e estruturas de betão armado",
                    "product_code": "cimento_50kg",
                    "quantity_formula": "max(500, area * 0.85)",
                    "unit_cost_formula": "live_price",
                    "unit": "Saco 50kg",
                    "cost_center": "CC-06",
                    "asset_class": "buildings_industrial",
                    "sort_order": 2,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-2001",
                    "category": "Linhas de Produção",
                    "description": "Maquinaria e linhas de processamento industrial",
                    "product_code": "linha_industrial_base",
                    "quantity_formula": "max(1, ceil(capacity / 4000))",
                    "unit_cost_formula": "live_price * regional_factor",
                    "unit": "Linha",
                    "cost_center": "CC-01",
                    "asset_class": "machinery_industrial",
                    "sort_order": 3,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-1001",
                    "category": "Pessoal Fabril",
                    "description": "Equipa fabril e engenharia (12 meses)",
                    "product_code": "salario_operario_mes",
                    "quantity_formula": "employees * 12",
                    "unit_cost_formula": "live_price * 1.30",
                    "unit": "homem-mês",
                    "cost_center": "CC-02",
                    "asset_class": "opex",
                    "sort_order": 4,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-2001",
                    "category": "Energia & Combustível",
                    "description": "Diesel e energia térmica anual",
                    "product_code": "gasoleo_litro",
                    "quantity_formula": "max(10000, capacity * 3.2)",
                    "unit_cost_formula": "live_price",
                    "unit": "Litro",
                    "cost_center": "CC-05",
                    "asset_class": "opex",
                    "sort_order": 5,
                },
            ],
        },
        {
            "template_code": "agro_farm",
            "name_pt": "Complexo Agro-Industrial & Irrigação",
            "name_en": "Commercial Agro-Processing Farm",
            "sector": "agriculture",
            "project_type": "agro_farm",
            "project_size": "medium",
            "default_capacity": 2500.0,
            "capacity_unit": "ton/colheita",
            "default_area_m2": 4000.0,
            "default_employees": 45,
            "lines": [
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-3001",
                    "category": "Mecanização Agrícola",
                    "description": "Tractores 4x4 e alfaias pesadas",
                    "product_code": "tractor_4x4",
                    "quantity_formula": "max(1, ceil(capacity / 1200))",
                    "unit_cost_formula": "live_price * regional_factor",
                    "unit": "Unidade",
                    "cost_center": "CC-01",
                    "asset_class": "machinery_industrial",
                    "sort_order": 1,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-3002",
                    "category": "Cadeia de Frio & Pós-Colheita",
                    "description": "Câmaras frias modulares de conservação",
                    "product_code": "camara_fria_mod",
                    "quantity_formula": "max(1, ceil(capacity / 1500))",
                    "unit_cost_formula": "live_price * regional_factor",
                    "unit": "Módulo",
                    "cost_center": "CC-01",
                    "asset_class": "machinery_industrial",
                    "sort_order": 2,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-3001",
                    "category": "Fertilizantes & Insumos",
                    "description": "Fertilizante NPK 50kg por campanha anual",
                    "product_code": "fertilizante_npk_50kg",
                    "quantity_formula": "max(120, capacity * 0.35)",
                    "unit_cost_formula": "live_price",
                    "unit": "Saco 50kg",
                    "cost_center": "CC-03",
                    "asset_class": "opex",
                    "sort_order": 3,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-1002",
                    "category": "Mão-de-Obra Agrícola",
                    "description": "Equipa agronómica e campo (12 meses)",
                    "product_code": "salario_operario_mes",
                    "quantity_formula": "employees * 12",
                    "unit_cost_formula": "live_price",
                    "unit": "homem-mês",
                    "cost_center": "CC-02",
                    "asset_class": "opex",
                    "sort_order": 4,
                },
            ],
        },
        {
            "template_code": "solar_plant",
            "name_pt": "Central Solar Fotovoltaica / Mini-Rede",
            "name_en": "Solar PV Generation / Mini-Grid",
            "sector": "energy",
            "project_type": "solar_plant",
            "project_size": "medium",
            "default_capacity": 1000.0,
            "capacity_unit": "kWp",
            "default_area_m2": 6000.0,
            "default_employees": 18,
            "lines": [
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-9001",
                    "category": "Módulos Fotovoltaicos & Inversores",
                    "description": "Painéis solares 550W, inversores e estrutura de montagem",
                    "product_code": "painel_solar_550w",
                    "quantity_formula": "max(100, ceil((capacity * 1000) / 550))",
                    "unit_cost_formula": "live_price * 1.48",
                    "unit": "Kit Painel 550W",
                    "cost_center": "CC-05",
                    "asset_class": "machinery_industrial",
                    "sort_order": 1,
                },
                {
                    "item_type": "capex",
                    "wbs_code": "CAP-1005",
                    "category": "Obras Civis & Subestação",
                    "description": "Fundações, vedação e casa de controlo",
                    "product_code": "cimento_50kg",
                    "quantity_formula": "max(250, capacity * 0.45)",
                    "unit_cost_formula": "live_price",
                    "unit": "Saco 50kg",
                    "cost_center": "CC-06",
                    "asset_class": "buildings_industrial",
                    "sort_order": 2,
                },
                {
                    "item_type": "opex",
                    "wbs_code": "OPE-1003",
                    "category": "O&M Engenharia",
                    "description": "Equipa técnica O&M solar (12 meses)",
                    "product_code": "salario_engenheiro_mes",
                    "quantity_formula": "max(2, round(employees * 0.25)) * 12",
                    "unit_cost_formula": "live_price",
                    "unit": "homem-mês",
                    "cost_center": "CC-02",
                    "asset_class": "opex",
                    "sort_order": 3,
                },
            ],
        },
    ]


def generate_dynamic_budget(
    *,
    template: dict[str, Any],
    products: list[dict[str, Any]],
    live_prices: list[dict[str, Any]],
    country_code: str,
    province: str,
    display_currency: str,
    capacity: float | None = None,
    area_m2: float | None = None,
    employees: int | None = None,
) -> dict[str, Any]:
    """Avalia `BudgetTemplate` + `BudgetLine` usando preços V-MICO válidos em tempo real."""
    cc = (country_code or "AO").upper().strip()
    prov = (province or "Luanda").strip()
    tgt_ccy = fx_service.normalize_currency(display_currency, default="AOA")

    reg = PROVINCE_LOGISTICS_FACTORS.get(f"{cc}:{prov}")
    if reg is None:
        reg = next((v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == cc), PROVINCE_LOGISTICS_FACTORS["AO:Luanda"])

    reg_factor = float(reg.get("factor") or 1.0)
    wage_factor = float(reg.get("wage_factor") or 1.0)

    cap_val = float(capacity) if capacity and float(capacity) > 0 else float(template.get("default_capacity") or 10000.0)
    area_val = float(area_m2) if area_m2 and float(area_m2) > 0 else float(template.get("default_area_m2") or 2000.0)
    emp_val = int(employees) if employees and int(employees) > 0 else int(template.get("default_employees") or 40)

    prod_by_code = {str(p["product_code"]).lower(): p for p in products if p.get("product_code")}

    # Mapear melhor preço válido V-MICO por product_code (província -> país -> catálogo)
    live_by_code: dict[str, tuple[float, str]] = {}
    for code, prod in prod_by_code.items():
        prov_vals = [
            fx_service.convert_amount(float(o["price"]), str(o.get("currency") or "AOA"), tgt_ccy)
            for o in live_prices
            if str(o.get("product_code") or "").lower() == code
            and str(o.get("province") or "").lower() == prov.lower()
            and str(o.get("quality_status") or "VALID").upper() != "OUTLIER"
            and float(o.get("price") or 0) > 0
        ]
        if prov_vals:
            live_by_code[code] = (sum(prov_vals) / len(prov_vals), "vmico_province_valid")
            continue
        country_vals = [
            fx_service.convert_amount(float(o["price"]), str(o.get("currency") or "AOA"), tgt_ccy)
            for o in live_prices
            if str(o.get("product_code") or "").lower() == code
            and str(o.get("quality_status") or "VALID").upper() != "OUTLIER"
            and float(o.get("price") or 0) > 0
        ]
        if country_vals:
            live_by_code[code] = (sum(country_vals) / len(country_vals), "vmico_country_valid")
            continue
        base_aoa = float(prod.get("base_price_aoa") or 0.0)
        mult = wage_factor if prod.get("category") == "labor" else reg_factor
        live_by_code[code] = (fx_service.convert_amount(base_aoa * mult, "AOA", tgt_ccy), "acip_parametric_base")

    capex_items: list[dict[str, Any]] = []
    opex_items: list[dict[str, Any]] = []

    for ln in sorted(template.get("lines") or [], key=lambda x: int(x.get("sort_order") or 0)):
        pcode = str(ln.get("product_code") or "").strip().lower()
        live_px, px_source = live_by_code.get(pcode, (fx_service.convert_amount(50000.0, "AOA", tgt_ccy), "fallback"))
        vars_ctx = {
            "capacity": cap_val,
            "area": area_val,
            "employees": float(emp_val),
            "kw": area_val * 0.08,
            "regional_factor": reg_factor,
            "wage_factor": wage_factor,
            "live_price": live_px,
        }
        qty = max(1.0, round(safe_eval_formula(str(ln["quantity_formula"]), vars_ctx), 2))
        unit_cost = max(0.01, round(safe_eval_formula(str(ln["unit_cost_formula"]), vars_ctx), 2))
        amount = round(qty * unit_cost, 2)

        row_out = {
            "item_type": str(ln["item_type"]).lower(),
            "wbs_code": ln.get("wbs_code") or "",
            "category": str(ln["category"]),
            "description": str(ln["description"]),
            "product_code": pcode or None,
            "quantity": qty,
            "unit": str(ln.get("unit") or "un"),
            "unit_price": unit_cost,
            "amount": amount,
            "cost_center": str(ln.get("cost_center") or "CC-01"),
            "asset_class": str(ln.get("asset_class") or "machinery_industrial"),
            "price_source": px_source,
        }
        if row_out["item_type"] == "opex":
            opex_items.append(row_out)
        else:
            capex_items.append(row_out)

    capex_sub = sum(i["amount"] for i in capex_items)
    contingency = round(capex_sub * 0.08, 2)
    capex_items.append(
        {
            "item_type": "capex",
            "wbs_code": "CAP-9900",
            "category": "Contingência & Engenharia",
            "description": f"Reserva técnica V-MICO (8% · {prov})",
            "product_code": None,
            "quantity": 1.0,
            "unit": "Lote",
            "unit_price": contingency,
            "amount": contingency,
            "cost_center": "CC-06",
            "asset_class": "intangibles",
            "price_source": "parametric_8pct",
        }
    )

    capex_total = round(sum(i["amount"] for i in capex_items), 2)
    opex_total = round(sum(i["amount"] for i in opex_items), 2)

    return {
        "template_code": template["template_code"],
        "template_name": template["name_pt"],
        "sector": template["sector"],
        "country": cc,
        "province": prov,
        "currency": tgt_ccy,
        "capacity": cap_val,
        "capacity_unit": template.get("capacity_unit") or "un/ano",
        "area_m2": area_val,
        "employees": emp_val,
        "regional_logistics_factor": reg_factor,
        "capex_total": capex_total,
        "opex_annual_total": opex_total,
        "total_first_year_budget": round(capex_total + opex_total, 2),
        "capex_items": capex_items,
        "opex_items": opex_items,
    }


def compute_vmico_investcontrol_risk_alerts(
    *,
    sector: str,
    country_code: str,
    currency: str,
    baseline_capex_total: float,
    baseline_opex_annual: float,
    current_evm: dict[str, Any],
    products: list[dict[str, Any]],
    live_prices: list[dict[str, Any]],
) -> dict[str, Any]:
    """Cruza cotações vivas V-MICO vs âncora de base para alertar risco no CPI / EAC do InvestControl 360."""
    cc = (country_code or "AO").upper().strip()
    ccy = fx_service.normalize_currency(currency, default="AOA")
    sec = (sector or "manufacturing").lower().strip()

    watch_codes_by_sector: dict[str, tuple[str, ...]] = {
        "agriculture": ("fertilizante_npk_50kg", "tractor_4x4", "gasoleo_litro", "camara_fria_mod"),
        "energy": ("painel_solar_550w", "gerador_60kva", "cimento_50kg", "aco_varao_ton"),
        "construction": ("cimento_50kg", "aco_varao_ton", "bloco_betao", "estrutura_metalica_m2"),
        "logistics": ("gasoleo_litro", "frete_ton_km", "camara_fria_mod", "estrutura_metalica_m2"),
    }
    watch = watch_codes_by_sector.get(sec, ("cimento_50kg", "aco_varao_ton", "painel_solar_550w", "gasoleo_litro"))
    by_code = {str(p["product_code"]).lower(): p for p in products if p.get("product_code")}

    alerts: list[dict[str, Any]] = []
    max_drift_pct = 0.0
    total_eac_exposure = 0.0
    bac = float(current_evm.get("bac") or baseline_capex_total or 0.0)
    current_eac = float(current_evm.get("eac") or bac)
    remaining_ratio = max(0.20, min(1.0, (100.0 - float(current_evm.get("weighted_physical_pct") or 0.0)) / 100.0))

    for code in watch:
        prod = by_code.get(code)
        if not prod:
            continue
        base_aoa = float(prod.get("base_price_aoa") or 0.0)
        if base_aoa <= 0:
            continue
        base_ccy = fx_service.convert_amount(base_aoa, "AOA", ccy)

        obs_vals = [
            fx_service.convert_amount(float(o["price"]), str(o.get("currency") or "AOA"), ccy)
            for o in live_prices
            if str(o.get("product_code") or "").lower() == code
            and str(o.get("quality_status") or "VALID").upper() != "OUTLIER"
            and float(o.get("price") or 0) > 0
        ]
        if not obs_vals:
            continue
        live_avg = sum(obs_vals) / len(obs_vals)
        drift_pct = round(((live_avg - base_ccy) / base_ccy) * 100.0, 2)
        if abs(drift_pct) >= 4.5:
            # Peso conservador de exposição do insumo no saldo a executar (BAC * remaining_ratio * 0.12)
            exposure = round(max(0.0, bac * remaining_ratio * 0.12 * (drift_pct / 100.0)), 2)
            total_eac_exposure += max(0.0, exposure)
            max_drift_pct = max(max_drift_pct, drift_pct)
            sev = "HIGH" if drift_pct >= 10.0 else ("MEDIUM" if drift_pct >= 4.5 else "OPPORTUNITY")
            alerts.append(
                {
                    "product_code": code,
                    "product_name": prod.get("name_pt") or code,
                    "currency": ccy,
                    "baseline_unit_price": round(base_ccy, 2),
                    "live_market_price": round(live_avg, 2),
                    "drift_pct": drift_pct,
                    "severity": sev,
                    "estimated_eac_impact": exposure,
                    "recommendation": (
                        f"Fixar contrato/procurement antecipado ou rever Change Order ({drift_pct:+.1f}% vs base)."
                        if drift_pct > 0
                        else f"Poupança potencial de mercado detectada ({drift_pct:+.1f}%)."
                    ),
                }
            )

    projected_eac = round(current_eac + total_eac_exposure, 2)
    projected_cpi = round((bac / projected_eac), 2) if projected_eac > 0 else float(current_evm.get("cpi") or 1.0)
    return {
        "country": cc,
        "sector": sec,
        "currency": ccy,
        "alerts_count": len(alerts),
        "max_positive_drift_pct": round(max_drift_pct, 2),
        "estimated_eac_exposure_delta": round(total_eac_exposure, 2),
        "projected_eac_with_market_drift": projected_eac,
        "projected_cpi_with_market_drift": projected_cpi,
        "alerts": alerts,
    }
