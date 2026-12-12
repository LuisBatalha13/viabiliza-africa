"""Estrutura Analítica de Custos & Receitas (EAC / WBS) normalizada para ERP e Viabilidade."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
import re
import unicodedata
from typing import Any

from app.domain.catalog.sector_item_catalog import SectorItemCatalog


@dataclass(frozen=True)
class WbsBlueprintLine:
    code: str
    section_code: str
    section_title: str
    item_kind: str  # capex | opex | product
    category: str
    description: str
    unit: str
    quantity: float
    search_query: str
    pricing_mode: str = "hybrid"  # scrape | hybrid | reference
    reference_price_aoa: float = 0.0
    cost_center: str = "CC-01"
    asset_class: str | None = None
    reference_note: str | None = None

    def to_dict(self, *, selected: bool = True) -> dict[str, Any]:
        d = asdict(self)
        d["selected"] = selected
        d["unit_price"] = None
        d["total_price"] = None
        d["price_source"] = None
        d["price_source_label"] = None
        d["source_url"] = None
        d["confidence"] = None
        d["supplier_name"] = None
        return d


def _norm(txt: str | None) -> str:
    s = str(txt or "").strip().lower()
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


def _c(
    code: str,
    sec_code: str,
    sec_title: str,
    description: str,
    unit: str,
    qty: float,
    query: str,
    ref_aoa: float,
    *,
    category: str = "Equipamento",
    pricing_mode: str = "hybrid",
    cc: str = "CC-01",
    asset_class: str = "equipment_general",
    note: str | None = None,
) -> WbsBlueprintLine:
    return WbsBlueprintLine(
        code=code,
        section_code=sec_code,
        section_title=sec_title,
        item_kind="capex",
        category=category,
        description=description,
        unit=unit,
        quantity=qty,
        search_query=query,
        pricing_mode=pricing_mode,
        reference_price_aoa=ref_aoa,
        cost_center=cc,
        asset_class=asset_class,
        reference_note=note,
    )


def _o(
    code: str,
    sec_code: str,
    sec_title: str,
    description: str,
    unit: str,
    qty: float,
    query: str,
    ref_aoa: float,
    *,
    category: str = "Operacional",
    pricing_mode: str = "hybrid",
    cc: str = "CC-01",
    note: str | None = None,
) -> WbsBlueprintLine:
    return WbsBlueprintLine(
        code=code,
        section_code=sec_code,
        section_title=sec_title,
        item_kind="opex",
        category=category,
        description=description,
        unit=unit,
        quantity=qty,
        search_query=query,
        pricing_mode=pricing_mode,
        reference_price_aoa=ref_aoa,
        cost_center=cc,
        asset_class=None,
        reference_note=note,
    )


def _p(
    code: str,
    sec_code: str,
    sec_title: str,
    description: str,
    unit: str,
    annual_qty: float,
    query: str,
    ref_aoa: float,
    *,
    category: str = "Receita Comercial",
    note: str | None = None,
) -> WbsBlueprintLine:
    return WbsBlueprintLine(
        code=code,
        section_code=sec_code,
        section_title=sec_title,
        item_kind="product",
        category=category,
        description=description,
        unit=unit,
        quantity=annual_qty,
        search_query=query,
        pricing_mode="reference",
        reference_price_aoa=ref_aoa,
        cost_center="CC-03",
        asset_class=None,
        reference_note=note,
    )


# ── Blueprint 1: Dessalinização SWRO & Centro Universitário de Engenharia ─────
_DESALINATION_SWRO: list[WbsBlueprintLine] = [
    # 1000 - Terreno e Infraestrutura
    _c("CAP-1001", "1000", "Terreno e Infraestrutura", "Terreno", "m²", 5000, "terreno industrial", 12500, category="Terreno", pricing_mode="reference", cc="CC-06", asset_class="land"),
    _c("CAP-1002", "1000", "Terreno e Infraestrutura", "Levantamento topográfico", "ha", 1, "levantamento topografico", 1800000, category="Estudos Técnicos", pricing_mode="reference", cc="CC-06", asset_class="intangibles"),
    _c("CAP-1003", "1000", "Terreno e Infraestrutura", "Estudo geotécnico", "lote", 1, "estudo geotecnico sondagem", 4500000, category="Estudos Técnicos", pricing_mode="reference", cc="CC-06", asset_class="intangibles"),
    _c("CAP-1004", "1000", "Terreno e Infraestrutura", "Terraplanagem", "m³", 2500, "terraplanagem escavacao", 6500, category="Obras Civis", pricing_mode="reference", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-1005", "1000", "Terreno e Infraestrutura", "Muros e vedação", "m", 280, "bloco cimento vedacao muro", 65000, category="Obras Civis", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-1006", "1000", "Terreno e Infraestrutura", "Arruamentos internos", "m²", 800, "pavimentacao asfalto lancil", 28000, category="Obras Civis", pricing_mode="reference", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-1007", "1000", "Terreno e Infraestrutura", "Sistema de drenagem", "m", 220, "tubo pvc drenagem", 24000, category="Obras Civis", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-1008", "1000", "Terreno e Infraestrutura", "Portaria", "un", 1, "construcao portaria guarita", 5500000, category="Obras Civis", pricing_mode="reference", cc="CC-06", asset_class="buildings_industrial"),
    _c("CAP-1009", "1000", "Terreno e Infraestrutura", "Parque de estacionamento", "m²", 450, "pave estacionamento", 22000, category="Obras Civis", cc="CC-06", asset_class="heavy_infrastructure"),
    # 2000 - Construção Civil
    _c("CAP-2001", "2000", "Construção Civil", "Edifício principal da planta", "m²", 600, "armazem estrutura metalica construcao", 320000, category="Construção Civil", pricing_mode="reference", cc="CC-06", asset_class="buildings_industrial"),
    _c("CAP-2002", "2000", "Construção Civil", "Laboratório químico", "m²", 80, "laboratorio construcao civil", 380000, category="Construção Civil", pricing_mode="reference", cc="CC-05", asset_class="buildings_industrial"),
    _c("CAP-2003", "2000", "Construção Civil", "Laboratório microbiológico", "m²", 70, "sala limpa laboratorio", 410000, category="Construção Civil", pricing_mode="reference", cc="CC-05", asset_class="buildings_industrial"),
    _c("CAP-2004", "2000", "Construção Civil", "Sala de controlo", "m²", 45, "sala controlo climatizada", 340000, category="Construção Civil", pricing_mode="reference", cc="CC-07", asset_class="buildings_commercial"),
    _c("CAP-2005", "2000", "Construção Civil", "Oficina manutenção", "m²", 90, "oficina industrial", 240000, category="Construção Civil", pricing_mode="reference", cc="CC-05", asset_class="buildings_industrial"),
    _c("CAP-2006", "2000", "Construção Civil", "Armazém", "m²", 180, "armazem pre fabricado", 220000, category="Construção Civil", pricing_mode="reference", cc="CC-02", asset_class="buildings_industrial"),
    _c("CAP-2007", "2000", "Construção Civil", "Escritórios", "m²", 120, "escritorio modular", 290000, category="Construção Civil", pricing_mode="reference", cc="CC-04", asset_class="buildings_commercial"),
    _c("CAP-2008", "2000", "Construção Civil", "Sanitários", "m²", 40, "louca sanitaria construcao", 260000, category="Construção Civil", pricing_mode="reference", cc="CC-06", asset_class="buildings_commercial"),
    # 3000 - Captação de Água Marinha
    _c("CAP-3001", "3000", "Captação de Água Marinha", "Estrutura de captação", "un", 1, "estrutura captacao agua mar", 28000000, category="Infraestrutura Hídrica", pricing_mode="reference", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-3002", "3000", "Captação de Água Marinha", "Bomba captação água do mar", "un", 2, "bomba agua submersivel inox", 4200000, category="Bombagem", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3003", "3000", "Captação de Água Marinha", "Tubagem HDPE DN160", "m", 350, "tubo pead hdpe 160", 48000, category="Tubagem", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-3004", "3000", "Captação de Água Marinha", "Válvula borboleta", "un", 6, "valvula borboleta industrial", 420000, category="Tubagem", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3005", "3000", "Captação de Água Marinha", "Filtro grosseiro", "un", 2, "filtro industrial agua", 1650000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3006", "3000", "Captação de Água Marinha", "Medidor de caudal", "un", 2, "caudalimetro digital industrial", 980000, category="Instrumentação", cc="CC-01", asset_class="equipment_general"),
    # 4000 - Pré-Tratamento
    _c("CAP-4001", "4000", "Pré-Tratamento", "Filtro multicamada areia", "un", 2, "filtro areia industrial agua", 4800000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4002", "4000", "Pré-Tratamento", "Areia sílica", "kg", 2500, "areia silica filtro", 450, category="Meios Filtrantes", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-4003", "4000", "Pré-Tratamento", "Carvão ativado", "kg", 1200, "carvao ativado granular", 3200, category="Meios Filtrantes", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-4004", "4000", "Pré-Tratamento", "Filtro carvão ativado", "un", 2, "filtro carvao ativado industrial", 4400000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4005", "4000", "Pré-Tratamento", "Sistema dosagem química", "un", 2, "estacao dosagem quimica", 1900000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4006", "4000", "Pré-Tratamento", "Bomba dosadora", "un", 4, "bomba dosadora cloro", 650000, category="Bombagem", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-4007", "4000", "Pré-Tratamento", "Filtro cartucho housing", "un", 2, "housing filtro cartucho inox", 1450000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4008", "4000", "Pré-Tratamento", "Cartucho 5 micra inicial", "un", 24, "filtro cartucho 5 micra", 18500, category="Consumíveis Iniciais", cc="CC-01", asset_class="equipment_general"),
    # 5000 - Osmose Inversa
    _c("CAP-5001", "5000", "Osmose Inversa", "Membrana SWRO 8\"", "un", 24, "membrana osmose inversa 8040", 920000, category="Osmose Inversa", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-5002", "5000", "Osmose Inversa", "Vaso de pressão", "un", 6, "vaso pressao osmose 8 polegadas", 2100000, category="Osmose Inversa", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-5003", "5000", "Osmose Inversa", "Bomba alta pressão", "un", 2, "bomba alta pressao osmose", 14500000, category="Bombagem", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-5004", "5000", "Osmose Inversa", "Energy Recovery Device", "un", 1, "energy recovery device swro", 19500000, category="Osmose Inversa", pricing_mode="reference", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-5005", "5000", "Osmose Inversa", "Tubagem inox alta pressão", "m", 85, "tubo aco inox industrial", 145000, category="Tubagem", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-5006", "5000", "Osmose Inversa", "Sensor pressão", "un", 8, "transmissor pressao industrial", 320000, category="Instrumentação", cc="CC-07", asset_class="equipment_general"),
    _c("CAP-5007", "5000", "Osmose Inversa", "Sensor condutividade", "un", 4, "sensor condutividade agua", 480000, category="Instrumentação", cc="CC-07", asset_class="equipment_general"),
    _c("CAP-5008", "5000", "Osmose Inversa", "Medidor caudal", "un", 3, "caudalimetro eletromagnetico", 1100000, category="Instrumentação", cc="CC-07", asset_class="equipment_general"),
    _c("CAP-5009", "5000", "Osmose Inversa", "Estrutura skid", "un", 1, "skid estrutura aco inox", 7800000, category="Osmose Inversa", pricing_mode="reference", cc="CC-01", asset_class="machinery_industrial"),
    # 6000 - Pós-Tratamento
    _c("CAP-6001", "6000", "Pós-Tratamento", "Sistema UV", "un", 1, "esterilizador uv agua industrial", 4900000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-6002", "6000", "Pós-Tratamento", "Sistema cloração", "un", 1, "sistema cloracao agua", 2300000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-6003", "6000", "Pós-Tratamento", "Sistema remineralização", "un", 1, "filtro remineralizacao agua", 3800000, category="Tratamento Água", pricing_mode="reference", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-6004", "6000", "Pós-Tratamento", "Tanque calcite", "un", 1, "tanque frp agua", 2200000, category="Tratamento Água", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-6005", "6000", "Pós-Tratamento", "Sistema ajuste pH", "un", 1, "controlador ph automatico", 1750000, category="Instrumentação", cc="CC-01", asset_class="equipment_general"),
    # 7000 - Reservatórios
    _c("CAP-7001", "7000", "Reservatórios", "Reservatório água bruta", "m³", 250, "reservatorio agua industrial", 95000, category="Armazenamento", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-7002", "7000", "Reservatórios", "Reservatório água permeada", "m³", 500, "tanque reservatorio agua potavel", 110000, category="Armazenamento", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-7003", "7000", "Reservatórios", "Reservatório salmoura", "m³", 100, "tanque polietileno industrial", 85000, category="Armazenamento", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-7004", "7000", "Reservatórios", "Reservatório lavagem", "m³", 50, "deposito agua", 80000, category="Armazenamento", cc="CC-01", asset_class="heavy_infrastructure"),
    # 8000 - Sistema Elétrico
    _c("CAP-8001", "8000", "Sistema Elétrico", "Transformador", "kVA", 400, "transformador eletrico kva", 48000, category="Energia", cc="CC-06", asset_class="machinery_industrial"),
    _c("CAP-8002", "8000", "Sistema Elétrico", "Quadro geral BT", "un", 1, "quadro eletrico industrial", 5600000, category="Energia", cc="CC-06", asset_class="equipment_general"),
    _c("CAP-8003", "8000", "Sistema Elétrico", "Cablagem elétrica", "m", 900, "cabo eletrico potencia", 14500, category="Energia", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-8004", "8000", "Sistema Elétrico", "UPS", "kVA", 30, "ups industrial online", 310000, category="Energia", cc="CC-07", asset_class="equipment_general"),
    _c("CAP-8005", "8000", "Sistema Elétrico", "Gerador emergência", "kVA", 250, "gerador diesel industrial", 125000, category="Energia", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-8006", "8000", "Sistema Elétrico", "Iluminação industrial", "un", 45, "projetor led industrial", 65000, category="Energia", cc="CC-06", asset_class="equipment_general"),
    # 9000 - Energia Solar
    _c("CAP-9001", "9000", "Energia Solar", "Painel solar", "un", 220, "painel solar 550w", 145000, category="Energia Solar", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-9002", "9000", "Energia Solar", "Inversor solar", "un", 3, "inversor solar trifasico", 4800000, category="Energia Solar", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-9003", "9000", "Energia Solar", "Estrutura metálica", "m²", 600, "estrutura aluminio painel solar", 26000, category="Energia Solar", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-9004", "9000", "Energia Solar", "Sistema monitorização solar", "un", 1, "monitorizacao solar inversor", 1250000, category="Energia Solar", cc="CC-07", asset_class="it_software"),
    _c("CAP-9005", "9000", "Energia Solar", "Cabos DC", "m", 1200, "cabo solar dc 6mm", 2800, category="Energia Solar", cc="CC-01", asset_class="heavy_infrastructure"),
    # 10000 - Automação e SCADA
    _c("CAP-10001", "10000", "Automação e SCADA", "PLC", "un", 2, "plc industrial siemens", 3400000, category="Automação", cc="CC-07", asset_class="it_software"),
    _c("CAP-10002", "10000", "Automação e SCADA", "HMI", "un", 2, "ecra hmi industrial", 1450000, category="Automação", cc="CC-07", asset_class="it_software"),
    _c("CAP-10003", "10000", "Automação e SCADA", "Servidor SCADA", "un", 1, "servidor rack computador", 4900000, category="IT & SCADA", cc="CC-07", asset_class="it_software"),
    _c("CAP-10004", "10000", "Automação e SCADA", "Switch industrial", "un", 3, "switch rede industrial", 480000, category="IT & SCADA", cc="CC-07", asset_class="it_software"),
    _c("CAP-10005", "10000", "Automação e SCADA", "Sensor IoT", "un", 12, "sensor iot industrial", 185000, category="Automação", cc="CC-07", asset_class="equipment_general"),
    _c("CAP-10006", "10000", "Automação e SCADA", "Licença SCADA", "licença", 1, "software scada licenca", 6500000, category="Software", pricing_mode="reference", cc="CC-07", asset_class="it_software"),
    # 11000 - Laboratório
    _c("CAP-11001", "11000", "Laboratório", "pHmetro", "un", 2, "medidor ph bancada", 680000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11002", "11000", "Laboratório", "Condutivímetro", "un", 2, "condutivimetro laboratorio", 740000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11003", "11000", "Laboratório", "TDS Meter", "un", 2, "medidor tds agua", 290000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11004", "11000", "Laboratório", "Turbidímetro", "un", 1, "turbidimetro agua", 1650000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11005", "11000", "Laboratório", "Espectrofotómetro", "un", 1, "espectrofotometro laboratorio", 6900000, category="Laboratório", cc="CC-05", asset_class="machinery_industrial"),
    _c("CAP-11006", "11000", "Laboratório", "Microscópio", "un", 2, "microscopio laboratorio", 1350000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11007", "11000", "Laboratório", "Incubadora microbiológica", "un", 1, "incubadora laboratorio", 3100000, category="Laboratório", cc="CC-05", asset_class="equipment_general"),
    _c("CAP-11008", "11000", "Laboratório", "Bancada laboratorial", "m", 12, "bancada laboratorio quimico", 420000, category="Mobiliário Técnico", cc="CC-05", asset_class="furniture"),
    # OPEX - OPE-1000 Recursos Humanos (quantidades em homem-mês/ano = 12 * efetivo)
    _o("OPE-1001", "OPE-1000", "Recursos Humanos", "Diretor técnico", "homem-mês", 12, "salario diretor tecnico engenharia", 1450000, category="Recursos Humanos", pricing_mode="reference", cc="CC-04"),
    _o("OPE-1002", "OPE-1000", "Recursos Humanos", "Engenheiro processo", "homem-mês", 24, "salario engenheiro processos", 850000, category="Recursos Humanos", pricing_mode="reference", cc="CC-01"),
    _o("OPE-1003", "OPE-1000", "Recursos Humanos", "Operador planta", "homem-mês", 48, "salario operador planta industrial", 280000, category="Recursos Humanos", pricing_mode="reference", cc="CC-01"),
    _o("OPE-1004", "OPE-1000", "Recursos Humanos", "Laboratorista", "homem-mês", 24, "salario tecnico laboratorio", 360000, category="Recursos Humanos", pricing_mode="reference", cc="CC-05"),
    _o("OPE-1005", "OPE-1000", "Recursos Humanos", "Comercial", "homem-mês", 24, "salario gestor comercial", 420000, category="Recursos Humanos", pricing_mode="reference", cc="CC-03"),
    _o("OPE-1006", "OPE-1000", "Recursos Humanos", "Segurança", "homem-mês", 48, "servico seguranca vigilancia", 165000, category="Recursos Humanos", pricing_mode="reference", cc="CC-04"),
    # OPE-2000 Energia
    _o("OPE-2001", "OPE-2000", "Energia", "Energia consumida RO", "kWh", 180000, "tarifa energia eletrica industrial", 68, category="Energia", pricing_mode="reference", cc="CC-01"),
    _o("OPE-2002", "OPE-2000", "Energia", "Energia laboratório", "kWh", 14000, "tarifa energia eletrica", 68, category="Energia", pricing_mode="reference", cc="CC-05"),
    _o("OPE-2003", "OPE-2000", "Energia", "Energia bombagem", "kWh", 65000, "tarifa energia eletrica", 68, category="Energia", pricing_mode="reference", cc="CC-01"),
    _o("OPE-2004", "OPE-2000", "Energia", "Combustível gerador", "litro", 12000, "gasoleo combustivel", 250, category="Energia", cc="CC-01"),
    # OPE-3000 Produtos Químicos
    _o("OPE-3001", "OPE-3000", "Produtos Químicos", "Hipoclorito sódio", "kg", 2400, "hipoclorito sodio agua", 1600, category="Químicos", cc="CC-01"),
    _o("OPE-3002", "OPE-3000", "Produtos Químicos", "Antincrustante", "litro", 1800, "antincrustante osmose inversa", 4800, category="Químicos", cc="CC-01"),
    _o("OPE-3003", "OPE-3000", "Produtos Químicos", "Soda cáustica", "kg", 1500, "soda caustica industrial", 2200, category="Químicos", cc="CC-01"),
    _o("OPE-3004", "OPE-3000", "Produtos Químicos", "Ácido cítrico", "kg", 1200, "acido citrico industrial", 2900, category="Químicos", cc="CC-01"),
    _o("OPE-3005", "OPE-3000", "Produtos Químicos", "Coagulante", "kg", 2000, "coagulante sulfato aluminio", 1950, category="Químicos", cc="CC-01"),
    _o("OPE-3006", "OPE-3000", "Produtos Químicos", "Floculante", "kg", 800, "floculante tratamento agua", 4100, category="Químicos", cc="CC-01"),
    # OPE-4000 Consumíveis
    _o("OPE-4001", "OPE-4000", "Consumíveis", "Cartucho filtro", "un", 180, "filtro cartucho 5 micra", 18500, category="Consumíveis", cc="CC-01"),
    _o("OPE-4002", "OPE-4000", "Consumíveis", "Material laboratório", "lote", 12, "reagentes material laboratorio", 450000, category="Consumíveis", cc="CC-05"),
    _o("OPE-4003", "OPE-4000", "Consumíveis", "EPI", "kit", 24, "kit epi seguranca industrial", 48000, category="Segurança / EPI", cc="CC-05"),
    _o("OPE-4004", "OPE-4000", "Consumíveis", "Material limpeza", "lote", 12, "material limpeza industrial", 120000, category="Consumíveis", cc="CC-04"),
    # OPE-5000 Manutenção
    _o("OPE-5001", "OPE-5000", "Manutenção", "Membranas substituição", "un", 6, "membrana osmose inversa", 920000, category="Manutenção", cc="CC-05"),
    _o("OPE-5002", "OPE-5000", "Manutenção", "Bomba manutenção", "intervenção", 4, "manutencao bomba industrial", 650000, category="Manutenção", pricing_mode="reference", cc="CC-05"),
    _o("OPE-5003", "OPE-5000", "Manutenção", "Válvulas manutenção", "intervenção", 4, "manutencao valvulas industriais", 280000, category="Manutenção", pricing_mode="reference", cc="CC-05"),
    _o("OPE-5004", "OPE-5000", "Manutenção", "Instrumentação calibração", "intervenção", 2, "calibracao instrumentos laboratorio", 750000, category="Manutenção", pricing_mode="reference", cc="CC-05"),
    _o("OPE-5005", "OPE-5000", "Manutenção", "Sistema solar manutenção", "intervenção", 2, "manutencao painel solar", 420000, category="Manutenção", pricing_mode="reference", cc="CC-05"),
    # OPE-6000 Serviços
    _o("OPE-6001", "OPE-6000", "Serviços", "Internet", "mês", 12, "internet fibra empresarial", 120000, category="Telecom", cc="CC-07"),
    _o("OPE-6002", "OPE-6000", "Serviços", "Software", "licença", 4, "licenca software erp scada", 650000, category="Software", pricing_mode="reference", cc="CC-07"),
    _o("OPE-6003", "OPE-6000", "Serviços", "Seguro industrial", "ano", 1, "seguro multirriscos industrial", 4800000, category="Seguros", pricing_mode="reference", cc="CC-08"),
    _o("OPE-6004", "OPE-6000", "Serviços", "Certificação qualidade", "ano", 1, "certificacao iso 9001 agua", 3200000, category="Qualidade & Regulatório", pricing_mode="reference", cc="CC-08"),
    _o("OPE-6005", "OPE-6000", "Serviços", "Auditoria externa", "ano", 1, "auditoria financeira externa", 2800000, category="Regulatório", pricing_mode="reference", cc="CC-08"),
    # PRODUTOS COMERCIAIS (PRD-1001..PRD-1013)
    _p("PRD-1001", "PRD-1000", "Produtos Comerciais", "Água dessalinizada granel", "m³", 90000, "agua potavel granel m3", 1250),
    _p("PRD-1002", "PRD-1000", "Produtos Comerciais", "Água técnica industrial", "m³", 25000, "agua desmineralizada industrial", 2100),
    _p("PRD-1003", "PRD-1000", "Produtos Comerciais", "Água laboratorial", "litro", 30000, "agua destilada laboratorial", 450),
    _p("PRD-1004", "PRD-1000", "Produtos Comerciais", "Garrafão 20 L", "un", 45000, "garrafao agua 20l", 950),
    _p("PRD-1005", "PRD-1000", "Produtos Comerciais", "Garrafão 10 L", "un", 30000, "garrafao agua 10l", 650),
    _p("PRD-1006", "PRD-1000", "Produtos Comerciais", "Garrafa 5 L", "un", 40000, "garrafa agua 5l", 450),
    _p("PRD-1007", "PRD-1000", "Produtos Comerciais", "Garrafa 1,5 L", "un", 120000, "agua mineral 1.5l", 180),
    _p("PRD-1008", "PRD-1000", "Produtos Comerciais", "Garrafa 500 ml", "un", 200000, "agua mineral 500ml", 110),
    _p("PRD-1009", "PRD-1000", "Produtos Comerciais", "Análise físico-química", "ensaio", 350, "analise fisico quimica agua", 45000, category="Serviços Laboratoriais"),
    _p("PRD-1010", "PRD-1000", "Produtos Comerciais", "Análise microbiológica", "ensaio", 300, "analise microbiologica agua", 55000, category="Serviços Laboratoriais"),
    _p("PRD-1011", "PRD-1000", "Produtos Comerciais", "Formação em dessalinização", "formando", 120, "curso formacao engenharia agua", 180000, category="Academia & Formação"),
    _p("PRD-1012", "PRD-1000", "Produtos Comerciais", "Consultoria técnica", "hora", 400, "consultoria engenharia hidrica", 45000, category="Consultoria Especializada"),
    _p("PRD-1013", "PRD-1000", "Produtos Comerciais", "Projeto de tratamento de água", "projeto", 8, "projeto engenharia tratamento agua", 6500000, category="Engenharia & Projetos"),
]

# ── Blueprint 2: Indústria Agroalimentar / Moagem & Farinhas ────────────────
_AGRO_MILLING: list[WbsBlueprintLine] = [
    _c("CAP-1001", "1000", "Terreno e Infraestrutura", "Terreno industrial agro-processamento", "m²", 4000, "terreno industrial", 9000, category="Terreno", pricing_mode="reference", cc="CC-06", asset_class="land"),
    _c("CAP-1002", "1000", "Terreno e Infraestrutura", "Terraplanagem e drenagem", "m²", 2000, "terraplanagem construcao", 7500, category="Obras Civis", pricing_mode="reference", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-1003", "1000", "Terreno e Infraestrutura", "Muros e vedação periférica", "m", 250, "bloco cimento vedacao", 55000, category="Obras Civis", cc="CC-06", asset_class="heavy_infrastructure"),
    _c("CAP-2001", "2000", "Construção Civil & Silos", "Nave industrial e linha de moagem", "m²", 550, "armazem estrutura metalica", 280000, category="Construção Civil", pricing_mode="reference", cc="CC-06", asset_class="buildings_industrial"),
    _c("CAP-2002", "2000", "Construção Civil & Silos", "Armazém matéria-prima e produto acabado", "m²", 300, "armazem pre fabricado", 210000, category="Armazenamento", pricing_mode="reference", cc="CC-02", asset_class="buildings_industrial"),
    _c("CAP-2003", "2000", "Construção Civil & Silos", "Laboratório de controlo de qualidade alimentar", "m²", 45, "laboratorio alimentos", 320000, category="Qualidade", pricing_mode="reference", cc="CC-05", asset_class="buildings_industrial"),
    _c("CAP-3001", "3000", "Linha Industrial de Processamento", "Descascador e lavador rotativo inox", "un", 1, "maquina lavar descascar mandioca milho", 9800000, category="Maquinaria", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3002", "3000", "Linha Industrial de Processamento", "Prensa hidráulica e ralador industrial", "un", 2, "prensa industrial alimentos", 6200000, category="Maquinaria", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3003", "3000", "Linha Industrial de Processamento", "Secador térmico / flash dryer", "un", 1, "secador industrial farinha", 24500000, category="Maquinaria", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3004", "3000", "Linha Industrial de Processamento", "Moinho de martelos e peneira vibratória", "un", 2, "moinho industrial farinha fuba", 8900000, category="Maquinaria", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3005", "3000", "Linha Industrial de Processamento", "Linha automática de pesagem e empacotamento", "un", 1, "empacotadeira automatica farinha", 11200000, category="Embalamento", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4001", "4000", "Energia, Frio & Logística", "Gerador diesel trifásico 150 kVA", "un", 1, "gerador diesel 150 kva", 19500000, category="Energia", cc="CC-01", asset_class="equipment_general"),
    _c("CAP-4002", "4000", "Energia, Frio & Logística", "Kit solar híbrido 60 kWp", "un", 1, "painel solar inversor", 22000000, category="Energia Solar", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4003", "4000", "Energia, Frio & Logística", "Empilhador e viatura de distribuição", "un", 1, "empilhador industrial camiao", 24000000, category="Logística", cc="CC-02", asset_class="vehicles_heavy"),
    _o("OPE-1001", "OPE-1000", "Recursos Humanos", "Gestor industrial e controlo de qualidade", "homem-mês", 24, "salario engenheiro alimentar", 750000, category="Recursos Humanos", pricing_mode="reference", cc="CC-01"),
    _o("OPE-1002", "OPE-1000", "Recursos Humanos", "Operadores de linha e armazém", "homem-mês", 96, "salario operador fabrica", 210000, category="Recursos Humanos", pricing_mode="reference", cc="CC-01"),
    _o("OPE-2001", "OPE-2000", "Matérias-Primas & Embalagens", "Matéria-prima agrícola bruta (mandioca / milho)", "ton", 2400, "mandioca milho granel", 145000, category="Matérias-Primas", cc="CC-01"),
    _o("OPE-2002", "OPE-2000", "Matérias-Primas & Embalagens", "Sacos 25kg/50kg e película embalagem 1kg", "lote", 12, "sacos rafia embalagem alimentos", 850000, category="Embalagens", cc="CC-01"),
    _o("OPE-3001", "OPE-3000", "Energia & Utilidades", "Combustível gerador, secagem e água industrial", "mês", 12, "gasoleo energia industrial", 1850000, category="Energia", cc="CC-01"),
    _o("OPE-4001", "OPE-4000", "Manutenção, Certificação & G&A", "Manutenção preventiva e certificação sanitária", "ano", 1, "manutencao industrial certificacao", 5400000, category="Manutenção & Qualidade", pricing_mode="reference", cc="CC-05"),
    _p("PRD-1001", "PRD-1000", "Produtos Comerciais", "Farinha refinada sacos 25 kg", "saco", 48000, "farinha mandioca milho 25kg", 11500),
    _p("PRD-1002", "PRD-1000", "Produtos Comerciais", "Farinha embalada retalho 1 kg", "un", 240000, "farinha embalada 1kg", 620),
    _p("PRD-1003", "PRD-1000", "Produtos Comerciais", "Subproduto farelo para ração animal", "ton", 360, "farelo racao animal", 185000),
]

# ── Blueprint 3: Fintech & Pagamentos Digitais (Aviso BNA n.º 4/25) ─────────
_FINTECH_PAYMENTS: list[WbsBlueprintLine] = [
    _c("CAP-1001", "1000", "Tecnologia Core & Desenvolvimento", "Desenvolvimento plataforma core pagamentos & APIs", "projeto", 1, "desenvolvimento software fintech", 45000000, category="Desenvolvimento Tech", pricing_mode="reference", cc="CC-07", asset_class="it_software"),
    _c("CAP-1002", "1000", "Tecnologia Core & Desenvolvimento", "Infraestrutura cloud redundante & HSM criptográfico", "lote", 1, "servidor cloud hsm seguranca", 28000000, category="Infraestrutura Cloud", pricing_mode="reference", cc="CC-07", asset_class="it_software"),
    _c("CAP-2001", "2000", "Segurança & Conformidade PCI-DSS", "Auditoria PCI-DSS, pentest & certificação ISO 27001", "lote", 1, "auditoria ciberseguranca pci", 18000000, category="Segurança", pricing_mode="reference", cc="CC-08", asset_class="intangibles"),
    _c("CAP-3001", "3000", "Regulatório & Licenciamento", "Constituição, assessoria jurídica & processo licença BNA", "lote", 1, "licenciamento regulatorio fintech", 22000000, category="Regulatório", pricing_mode="reference", cc="CC-08", asset_class="intangibles"),
    _c("CAP-4001", "4000", "Rede Comercial, Terminais & Escritório", "Terminais POS Android e postos de trabalho", "un", 250, "terminal pos computador", 185000, category="Equipamento IT", cc="CC-03", asset_class="it_software"),
    _o("OPE-1001", "OPE-1000", "Custos Tecnológicos", "Engenharia software, cloud, segurança e monitorização NOC", "mês", 12, "infraestrutura cloud devops", 4800000, category="Tecnologia", pricing_mode="reference", cc="CC-07"),
    _o("OPE-2001", "OPE-2000", "Custos Regulatórios", "Compliance AML/KYC, auditoria externa e taxas supervisão", "ano", 1, "compliance aml auditoria", 24000000, category="Regulatório", pricing_mode="reference", cc="CC-08"),
    _o("OPE-3001", "OPE-3000", "Custos Comerciais", "Aquisição de agentes, comerciantes, marketing e formação", "mês", 12, "marketing distribuicao agentes", 3200000, category="Comercial", pricing_mode="reference", cc="CC-03"),
    _o("OPE-4001", "OPE-4000", "Custos Operacionais", "Atendimento, tesouraria, reconciliação e incidentes", "mês", 12, "operacoes reconciliacao suporte", 2900000, category="Operações", pricing_mode="reference", cc="CC-01"),
    _p("PRD-1001", "PRD-1000", "Receitas Comerciais (Sem Comissão de Conta Aviso 4/25)", "Serviços de aceitação de pagamentos & merchant acquiring", "transação/tx", 1200000, "aceitacao pagamentos digitais", 220),
    _p("PRD-1002", "PRD-1000", "Receitas Comerciais (Sem Comissão de Conta Aviso 4/25)", "Pagamentos de facturas, APIs & integração B2B", "contrato/mês", 1800, "api integracao faturacao", 95000),
    _p("PRD-1003", "PRD-1000", "Receitas Comerciais (Sem Comissão de Conta Aviso 4/25)", "Contratos institucionais & valor acrescentado legal", "contrato/ano", 24, "servicos empresariais fintech", 4800000),
]

# ── Blueprint 4: Energia Solar & Minirrede Híbrida ──────────────────────────
_SOLAR_ENERGY: list[WbsBlueprintLine] = [
    _c("CAP-1001", "1000", "Terreno & Estudos", "Terreno vedado, estudo geotécnico e topografia", "m²", 12000, "terreno solar estudos", 4500, category="Terreno", pricing_mode="reference", cc="CC-06", asset_class="land"),
    _c("CAP-2001", "2000", "Campo Fotovoltaico", "Painéis solares monocristalinos 550W", "un", 1800, "painel solar 550w", 145000, category="Energia Solar", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-2002", "2000", "Campo Fotovoltaico", "Inversores string / centrais e estrutura metálica", "un", 12, "inversor solar trifasico", 6800000, category="Energia Solar", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-3001", "3000", "Armazenamento BESS & Subestação", "Baterias LFP armazenamento energia & posto transformação", "kWh", 1000, "bateria litio solar industrial", 210000, category="Armazenamento Energia", cc="CC-01", asset_class="machinery_industrial"),
    _c("CAP-4001", "4000", "SCADA & Telemetria", "Sistema SCADA monitorização e protecções elétricas", "un", 1, "scada solar monitorizacao", 7500000, category="Automação", cc="CC-07", asset_class="it_software"),
    _o("OPE-1001", "OPE-1000", "O&M Parque Solar", "Equipa técnica O&M, limpeza módulos e manutenção preventiva", "mês", 12, "manutencao parque solar", 2400000, category="Manutenção", pricing_mode="reference", cc="CC-05"),
    _o("OPE-2001", "OPE-2000", "Seguros, Terreno & Compliance", "Seguro ativo fotovoltaico, segurança e taxas regulatórias", "ano", 1, "seguro industrial energia", 8500000, category="Seguros & Regulatório", pricing_mode="reference", cc="CC-08"),
    _p("PRD-1001", "PRD-1000", "Venda de Energia PPA / Minirrede", "Energia elétrica fornecida (contrato PPA B2B / rede)", "MWh", 1850, "tarifa energia mwh", 98000),
]

# ── Blueprint 5: Agricultura Mecanizada & Regadio por Pivô ──────────────────
_AGRICULTURE_PIVOT: list[WbsBlueprintLine] = [
    _c("CAP-1001", "1000", "Terra & Preparação Solos", "Direito de superfície, desmatamento e gradagem", "ha", 250, "preparacao terreno agricola", 320000, category="Terreno & Solos", pricing_mode="reference", cc="CC-06", asset_class="land"),
    _c("CAP-2001", "2000", "Sistema de Irrigação", "Pivô central irrigação, bombas e condutas adutoras", "un", 3, "pivo irrigacao bomba agua", 42000000, category="Irrigação", cc="CC-01", asset_class="heavy_infrastructure"),
    _c("CAP-3001", "3000", "Mecanização Agrícola", "Tractores 90–120CV, semeadora e pulverizador", "un", 2, "tractor agricola implementos", 38000000, category="Maquinaria", cc="CC-01", asset_class="vehicles_heavy"),
    _c("CAP-4001", "4000", "Silos & Armazéns", "Armazém insumos, secagem e silo metálico grãos", "un", 1, "silo metalico armazem", 28000000, category="Armazenamento", cc="CC-02", asset_class="buildings_industrial"),
    _o("OPE-1001", "OPE-1000", "Mão-de-Obra Rural & Agronomia", "Engenheiro agrónomo, operadores e trabalhadores rurais", "mês", 12, "salario agronomo operador", 2600000, category="Recursos Humanos", pricing_mode="reference", cc="CC-01"),
    _o("OPE-2001", "OPE-2000", "Insumos Agrícolas", "Sementes certificadas, fertilizantes NPK/Ureia e fitofármacos", "ha", 250, "adubo sementes fertilizante", 480000, category="Insumos", cc="CC-01"),
    _o("OPE-3001", "OPE-3000", "Combustível & Energia Irrigação", "Gasóleo maquinaria e energia bombagem regadio", "mês", 12, "gasoleo energia", 1900000, category="Energia", cc="CC-01"),
    _p("PRD-1001", "PRD-1000", "Produção Agrícola Comercial", "Milho grão seco comercializado a grosso", "ton", 1350, "milho grao tonelada", 295000),
    _p("PRD-1002", "PRD-1000", "Produção Agrícola Comercial", "Soja / feijão comercial em campanha rotativa", "ton", 420, "soja feijao tonelada", 520000),
]

_ARCHETYPE_REGISTRY: list[tuple[tuple[str, ...], str, str, list[WbsBlueprintLine]]] = [
    (
        ("dessalin", "desalin", "swro", "osmose", "agua marinha", "faculdade", "tratamento de agua", "agua potavel"),
        "desalination_swro",
        "Planta de Dessalinização SWRO & Centro Universitário (EAC 1000–11000)",
        _DESALINATION_SWRO,
    ),
    (
        ("farinha", "bombom", "mandioca", "moagem", "agroindustria", "agro-industria", "alimento", "processamento", "fabrica", "fabril", "manufacturing"),
        "agroindustry_milling",
        "Unidade Agroindustrial & Moagem (EAC 1000–4000)",
        _AGRO_MILLING,
    ),
    (
        ("fintech", "pagamento", "moeda electronica", "carteira digital", "angopay", "api", "software", "digital_payments", "technology"),
        "fintech_digital_payments",
        "Fintech & Pagamentos Digitais — Aviso BNA 4/25 (EAC 1000–4000)",
        _FINTECH_PAYMENTS,
    ),
    (
        ("solar", "fotovolta", "energia", "minirrede", "subestacao", "renewable_energy", "energy"),
        "solar_energy",
        "Central Solar Fotovoltaica & Armazenamento BESS (EAC 1000–4000)",
        _SOLAR_ENERGY,
    ),
    (
        ("agricult", "milho", "soja", "pivo", "irrigac", "fazenda", "livestock", "forestry", "agritech"),
        "agriculture_pivot",
        "Exploração Agrícola Mecanizada & Regadio (EAC 1000–4000)",
        _AGRICULTURE_PIVOT,
    ),
]


def _build_generic_wbs_from_sector(sector: str, country: str = "AO") -> tuple[str, str, list[WbsBlueprintLine]]:
    cat = SectorItemCatalog()
    items = cat.list_for_sector(sector, country=country)
    lines: list[WbsBlueprintLine] = []
    cap_idx = 1
    ope_idx = 1
    for ci in items:
        ref = float(ci.reference_price or Decimal("500000"))
        if ci.item_type == "capex":
            sec_code = "1000" if ci.category in ("Documentação", "Terreno", "Infraestrutura") else "2000"
            sec_title = "Implantação, Terreno & Documentação" if sec_code == "1000" else "Equipamentos, Sistemas & Instalações"
            lines.append(
                _c(
                    f"CAP-{int(sec_code) + cap_idx}",
                    sec_code,
                    sec_title,
                    ci.description,
                    ci.unit,
                    float(ci.quantity),
                    ci.search_query,
                    ref,
                    category=ci.category,
                    pricing_mode=ci.pricing_mode,
                    cc="CC-06" if sec_code == "1000" else "CC-01",
                    asset_class="intangibles" if "licen" in ci.description.lower() or "estudo" in ci.description.lower() else "equipment_general",
                    note=ci.reference_note,
                )
            )
            cap_idx += 1
        else:
            sec_code = "OPE-1000" if ci.category == "Pessoal" else "OPE-2000"
            sec_title = "Recursos Humanos" if sec_code == "OPE-1000" else "Operações, Energia & Serviços"
            lines.append(
                _o(
                    f"OPE-{1000 + ope_idx if sec_code == 'OPE-1000' else 2000 + ope_idx}",
                    sec_code,
                    sec_title,
                    ci.description,
                    ci.unit,
                    float(ci.quantity),
                    ci.search_query,
                    ref,
                    category=ci.category,
                    pricing_mode=ci.pricing_mode,
                    cc="CC-01" if sec_code == "OPE-1000" else "CC-04",
                    note=ci.reference_note,
                )
            )
            ope_idx += 1
    lines.extend(
        [
            _p("PRD-1001", "PRD-1000", "Produtos & Serviços Comerciais", f"Produto / Serviço Principal ({sector})", "un/mês", 1200, sector, 65000),
            _p("PRD-1002", "PRD-1000", "Produtos & Serviços Comerciais", "Contratos Corporativos / Recorrência", "contrato/ano", 12, f"servico {sector}", 4500000),
        ]
    )
    return f"sector_{sector}", f"Estrutura Analítica Setorial — {sector.replace('_', ' ').title()}", lines


def list_wbs_archetypes() -> list[dict[str, Any]]:
    return [
        {
            "key": key,
            "title": title,
            "capex_count": sum(1 for x in rows if x.item_kind == "capex"),
            "opex_count": sum(1 for x in rows if x.item_kind == "opex"),
            "product_count": sum(1 for x in rows if x.item_kind == "product"),
        }
        for _, key, title, rows in _ARCHETYPE_REGISTRY
    ]


def resolve_wbs_blueprint(
    *,
    prompt: str | None = None,
    sector: str = "other",
    project_name: str = "",
    country: str = "AO",
) -> tuple[str, str, list[dict[str, Any]]]:
    """Selecciona o blueprint analítico EAC/WBS mais aderente ao pedido e sector."""
    blob = _norm(f"{prompt or ''} {project_name} {sector}")
    for keywords, key, title, rows in _ARCHETYPE_REGISTRY:
        if any(_norm(kw) in blob for kw in keywords):
            return key, title, [r.to_dict() for r in rows]

    key, title, rows = _build_generic_wbs_from_sector(sector or "other", country=country)
    return key, title, [r.to_dict() for r in rows]
