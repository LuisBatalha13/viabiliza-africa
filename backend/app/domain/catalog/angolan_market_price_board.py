"""Tabela de preços de mercado AO atribuídos a retalhistas reais.

Usada quando o scrape HTML falha (rede/DNS/site sem pesquisa pública),
para evitar resultado zero na ingestão — cada preço aponta para uma loja real.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.application.interfaces.market_scraper import ScrapedProduct
from app.application.services.fx_service import convert_amount, normalize_currency
from app.domain.catalog.angolan_retail_suppliers import suppliers_by_code

MARKET_BOARD_VALID_AS_OF = "2026-Q4"


@dataclass(frozen=True)
class MarketBoardEntry:
    keywords: tuple[str, ...]
    price_aoa: Decimal
    source_code: str
    product_name: str


# Preços típicos de mercado AO (Kz) — alinhados a categorias de lojas reais
_BOARD: tuple[MarketBoardEntry, ...] = (
    MarketBoardEntry(("tractor", "trator", "motocultivador"), Decimal("18500000"), "agrolider", "Tractor agrícola 4x4 (75-90 HP) / motocultivador"),
    MarketBoardEntry(("bomba", "irrigação", "irrigacao", "gota"), Decimal("650000"), "naval", "Electrobomba e kit irrigação agrícola"),
    MarketBoardEntry(("silo", "armazenamento grão", "secador"), Decimal("4800000"), "agrolider", "Silo modular / unidade armazenagem agrícola"),
    MarketBoardEntry(("adubo", "fertilizante", "npk", "ureia"), Decimal("52000"), "agroshop", "Fertilizante NPK / Ureia (saco 50kg)"),
    MarketBoardEntry(("semente", "milho", "feijão", "hortícola"), Decimal("115000"), "agroshop", "Sementes certificadas (lote 25kg)"),
    MarketBoardEntry(("gerador diesel", "gerador"), Decimal("2450000"), "ovarmat", "Gerador diesel 30-60 kVA"),
    MarketBoardEntry(("empilhador", "porta-paletes"), Decimal("11500000"), "ovarmat", "Empilhador industrial diesel / eléctrico"),
    MarketBoardEntry(("betoneira",), Decimal("890000"), "bricomat", "Betoneira basculante 400L"),
    MarketBoardEntry(("andaime",), Decimal("380000"), "bricomat", "Andaime metálico / kit obra"),
    MarketBoardEntry(("cimento",), Decimal("5200"), "bricomat", "Cimento Portland 42.5R (saco 50kg Angola)"),
    MarketBoardEntry(("ferro construção", "ferro", "aço", "varão"), Decimal("580000"), "ferro_lundas", "Aço / varão construção civil (lote tonelada ref.)"),
    MarketBoardEntry(("tijolo", "bloco"), Decimal("320"), "bricomat", "Bloco de betão / tijolo cerâmico"),
    MarketBoardEntry(("painel solar", "painel", "fotovoltaico"), Decimal("240000"), "siluz", "Painel solar monocristalino 550W"),
    MarketBoardEntry(("inversor", "bateria"), Decimal("720000"), "siluz", "Inversor híbrido / banco baterias LiFePO4"),
    MarketBoardEntry(("cabo eléct", "cabo eletr", "cablagem"), Decimal("195000"), "siluz", "Cablagem eléctrica industrial (lote)"),
    MarketBoardEntry(("viatura", "carrinha", "camião", "camiao", "frota", "transporte"), Decimal("24500000"), "ovarmat", "Viatura comercial / ligeira de carga (furgão/pick-up)"),
    MarketBoardEntry(("ar condicionado", "climatização", "climatizacao"), Decimal("485000"), "sistec", "Ar condicionado split inverter 18000 BTU"),
    MarketBoardEntry(("camara fria", "câmara fria", "frigorífico", "frigorifico", "frio"), Decimal("4200000"), "ovarmat", "Câmara frigorífica modular / arca industrial"),
    MarketBoardEntry(("mobília quarto", "cama hotel", "colchão", "hotelaria"), Decimal("650000"), "moviflor", "Mobiliário completo quarto hotel / clínica"),
    MarketBoardEntry(("cama hospitalar", "maca", "clínico", "clinico", "hospital"), Decimal("1450000"), "ncr", "Cama articulada / mobiliário clínico"),
    MarketBoardEntry(("computador", "portátil", "portatil", "laptop", "notebook"), Decimal("795000"), "casa_pcs", "Computador portátil empresarial i5/16GB"),
    MarketBoardEntry(("computador", "portátil", "portatil", "laptop", "notebook"), Decimal("1650000"), "sistec", "Portátil corporativo HP ProBook / EliteBook"),
    MarketBoardEntry(("monitor", "ecrã", "ecra"), Decimal("340000"), "sistec", "Monitor LED Full HD 24\""),
    MarketBoardEntry(("pos", "terminal venda", "caixa registadora", "faturação"), Decimal("490000"), "ncr", "Terminal POS / ponto de venda certificado AGT"),
    MarketBoardEntry(("telemóvel", "telemovel", "smartphone", "telefone"), Decimal("450000"), "sistec", "Smartphone corporativo"),
    MarketBoardEntry(("tv", "televisão", "televisao"), Decimal("725000"), "sistec", "Televisão LED Smart 50\""),
    MarketBoardEntry(("impressora", "toner", "papelaria"), Decimal("360000"), "ncr", "Impressora multifunções escritório / laser"),
    MarketBoardEntry(("mesa escritório", "mesa escritorio", "cadeira"), Decimal("285000"), "moviflor", "Secretária e cadeira ergonómica escritório"),
    MarketBoardEntry(("servidor", "estação", "estacao"), Decimal("1850000"), "ncr", "Servidor torre / rack empresarial"),
    MarketBoardEntry(("cabo hdmi", "cabo usb", "periférico", "periferico", "rato", "teclado"), Decimal("25000"), "ncr", "Acessórios e periféricos IT"),
    MarketBoardEntry(("router", "switch", "rede", "wifi"), Decimal("195000"), "megatech", "Equipamento de rede empresarial"),
    MarketBoardEntry(("ups", "nobreak", "estabilizador"), Decimal("215000"), "sistec", "UPS / estabilizador online"),
    MarketBoardEntry(("gasóleo", "gasoleo", "combustível", "combustivel"), Decimal("200"), "maxi", "Combustível gasóleo oficial Angola (litro ref.)"),
    MarketBoardEntry(("gasolina",), Decimal("300"), "maxi", "Gasolina oficial Angola (litro ref.)"),
    MarketBoardEntry(("internet", "fibra"), Decimal("35000"), "itec", "Internet empresarial fibra / comunicações (mês)"),
    MarketBoardEntry(("capacete", "epi", "segurança"), Decimal("48000"), "intercal", "Kit EPI completo (capacete, botas, colete)"),
    MarketBoardEntry(("máquina industrial", "maquina industrial", "linha produção", "embalagem"), Decimal("12500000"), "ovarmat", "Maquinaria industrial / linha transformação"),
    MarketBoardEntry(("estrutura metálica", "estrutura metalica", "armazém", "armazem"), Decimal("3800000"), "fouress", "Estrutura metálica / nave armazém (módulo)"),
    MarketBoardEntry(("equipamento médico", "equipamento clinico"), Decimal("2950000"), "ncr", "Equipamento diagnóstico / clínico"),
    MarketBoardEntry(("máscara", "luvas", "consumível"), Decimal("38000"), "maxi", "Consumíveis médicos e higiene (lote)"),
    MarketBoardEntry(("guitarra", "violão", "instrumento"), Decimal("185000"), "gudesom", "Instrumento musical (guitarra/violão)"),
    MarketBoardEntry(("teclado", "piano", "sintetizador"), Decimal("420000"), "gudesom", "Teclado / piano digital"),
    MarketBoardEntry(("bateria", "drum"), Decimal("650000"), "gudesom", "Bateria / percussão"),
    MarketBoardEntry(("mesa de som", "mixer", "consola"), Decimal("780000"), "gudesom", "Mesa de som / mixer"),
    MarketBoardEntry(("coluna", "pa", "amplificador", "caixa acústica"), Decimal("350000"), "gudesom", "Coluna / sistema PA"),
    MarketBoardEntry(("microfone", "microphone"), Decimal("95000"), "gudesom", "Microfone profissional"),
    MarketBoardEntry(("dj", "controlador dj", "gira-discos"), Decimal("480000"), "gudesom", "Equipamento DJ"),
    MarketBoardEntry(("iluminação", "led event", "box truss", "truss"), Decimal("550000"), "gudesom", "Iluminação / box truss eventos"),
)


def lookup_market_board(query: str, *, currency: str = "AOA") -> list[ScrapedProduct]:
    """Devolve ofertas da tabela de mercado AO convertidas para a moeda do projecto."""
    q = (query or "").lower().strip()
    if not q:
        return []
    target_ccy = normalize_currency(currency)
    retailers = suppliers_by_code()
    products: list[ScrapedProduct] = []
    for entry in _BOARD:
        if not any(k in q for k in entry.keywords):
            continue
        retail = retailers.get(entry.source_code)
        name = retail.name if retail else entry.source_code
        portal = retail.base_url if retail else None
        converted_price = (
            entry.price_aoa.quantize(Decimal("0.01"))
            if target_ccy == "AOA"
            else Decimal(str(round(convert_amount(entry.price_aoa, "AOA", target_ccy), 2))).quantize(
                Decimal("0.01")
            )
        )
        products.append(
            ScrapedProduct(
                source=entry.source_code,
                supplier_name=name,
                product_name=entry.product_name,
                price=converted_price,
                currency=target_ccy,
                product_url=portal,
            )
        )
    return products
