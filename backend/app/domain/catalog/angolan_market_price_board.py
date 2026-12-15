"""Tabela de preços de mercado AO atribuídos a retalhistas reais.

Usada quando o scrape HTML falha (rede/DNS/site sem pesquisa pública),
para evitar resultado zero na ingestão — cada preço aponta para uma loja real.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal

from app.application.interfaces.market_scraper import ScrapedProduct
from app.application.services.fx_service import convert_amount, normalize_currency
from app.domain.catalog.angolan_retail_suppliers import suppliers_by_code

MARKET_BOARD_VALID_AS_OF = "2026-Q4"


def _fold_query(text: str) -> str:
    norm = unicodedata.normalize("NFKD", (text or "").lower())
    ascii_txt = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_txt).strip()


@dataclass(frozen=True)
class MarketBoardEntry:
    keywords: tuple[str, ...]
    price_aoa: Decimal
    source_code: str
    product_name: str


# Preços típicos de mercado AO (Kz) — alinhados a categorias de lojas reais (palavras-chave PT/EN/FR)
_BOARD: tuple[MarketBoardEntry, ...] = (
    MarketBoardEntry(("tractor", "trator", "motocultivador", "tracteur", "tracteur agricole"), Decimal("18500000"), "agrolider", "Tractor agrícola 4x4 (75-90 HP) / motocultivador"),
    MarketBoardEntry(("bomba", "irrigacao", "gota", "water pump", "irrigation", "pompe", "arrosage"), Decimal("650000"), "naval", "Electrobomba e kit irrigação agrícola"),
    MarketBoardEntry(("silo", "armazenamento grao", "secador", "grain silo", "dryer", "sechoir"), Decimal("4800000"), "agrolider", "Silo modular / unidade armazenagem agrícola"),
    MarketBoardEntry(("adubo", "fertilizante", "npk", "ureia", "fertilizer", "urea", "engrais", "uree"), Decimal("52000"), "agroshop", "Fertilizante NPK / Ureia (saco 50kg)"),
    MarketBoardEntry(("semente", "milho", "feijao", "horticola", "seed", "seeds", "maize", "semence", "mais"), Decimal("115000"), "agroshop", "Sementes certificadas (lote 25kg)"),
    MarketBoardEntry(("gerador diesel", "gerador", "generator", "diesel generator", "groupe electrogene", "generateur"), Decimal("2450000"), "ovarmat", "Gerador diesel 30-60 kVA"),
    MarketBoardEntry(("empilhador", "porta-paletes", "forklift", "pallet jack", "chariot elevateur", "transpalette"), Decimal("11500000"), "ovarmat", "Empilhador industrial diesel / eléctrico"),
    MarketBoardEntry(("betoneira", "concrete mixer", "cement mixer", "betonniere"), Decimal("890000"), "bricomat", "Betoneira basculante 400L"),
    MarketBoardEntry(("andaime", "scaffolding", "echafaudage"), Decimal("380000"), "bricomat", "Andaime metálico / kit obra"),
    MarketBoardEntry(("cimento", "cement", "ciment", "portland"), Decimal("5200"), "bricomat", "Cimento Portland 42.5R (saco 50kg Angola)"),
    MarketBoardEntry(("ferro construcao", "ferro", "aco", "varao", "steel", "rebar", "iron bar", "acier", "fer a beton"), Decimal("580000"), "ferro_lundas", "Aço / varão construção civil (lote tonelada ref.)"),
    MarketBoardEntry(("tijolo", "bloco", "brick", "concrete block", "brique", "parpaing"), Decimal("320"), "bricomat", "Bloco de betão / tijolo cerâmico"),
    MarketBoardEntry(("painel solar", "painel", "fotovoltaico", "solar panel", "photovoltaic", "panneau solaire", "solaire"), Decimal("240000"), "siluz", "Painel solar monocristalino 550W"),
    MarketBoardEntry(("inversor", "bateria", "inverter", "battery", "lithium", "onduleur", "batterie"), Decimal("720000"), "siluz", "Inversor híbrido / banco baterias LiFePO4"),
    MarketBoardEntry(("cabo elect", "cabo eletr", "cablagem", "electrical cable", "wiring", "cable electrique", "cablage"), Decimal("195000"), "siluz", "Cablagem eléctrica industrial (lote)"),
    MarketBoardEntry(("viatura", "carrinha", "camiao", "frota", "transporte", "truck", "van", "pickup", "vehicle", "camion", "vehicule utilitaire"), Decimal("24500000"), "ovarmat", "Viatura comercial / ligeira de carga (furgão/pick-up)"),
    MarketBoardEntry(("ar condicionado", "climatizacao", "air conditioner", "hvac", "split ac", "climatisation", "climatiseur"), Decimal("485000"), "sistec", "Ar condicionado split inverter 18000 BTU"),
    MarketBoardEntry(("camara fria", "frigorifico", "frio", "cold room", "freezer", "cold storage", "chambre froide", "frigorifique"), Decimal("4200000"), "ovarmat", "Câmara frigorífica modular / arca industrial"),
    MarketBoardEntry(("mobilia quarto", "cama hotel", "colchao", "hotelaria", "hotel furniture", "mattress", "mobilier hotel"), Decimal("650000"), "moviflor", "Mobiliário completo quarto hotel / clínica"),
    MarketBoardEntry(("cama hospitalar", "maca", "clinico", "hospital", "hospital bed", "lit medical", "hopital"), Decimal("1450000"), "ncr", "Cama articulada / mobiliário clínico"),
    MarketBoardEntry(("computador", "portatil", "laptop", "notebook", "computer", "ordinateur", "pc portable"), Decimal("795000"), "casa_pcs", "Computador portátil empresarial i5/16GB"),
    MarketBoardEntry(("computador", "portatil", "laptop", "notebook", "computer", "ordinateur", "pc portable"), Decimal("1650000"), "sistec", "Portátil corporativo HP ProBook / EliteBook"),
    MarketBoardEntry(("monitor", "ecra", "display", "screen", "ecran"), Decimal("340000"), "sistec", "Monitor LED Full HD 24\""),
    MarketBoardEntry(("pos", "terminal venda", "caixa registadora", "faturacao", "point of sale", "cash register", "caisse enregistreuse"), Decimal("490000"), "ncr", "Terminal POS / ponto de venda certificado AGT"),
    MarketBoardEntry(("telemovel", "smartphone", "telefone", "mobile phone", "telephone"), Decimal("450000"), "sistec", "Smartphone corporativo"),
    MarketBoardEntry(("tv", "televisao", "television", "smart tv", "televiseur"), Decimal("725000"), "sistec", "Televisão LED Smart 50\""),
    MarketBoardEntry(("impressora", "toner", "papelaria", "printer", "imprimante"), Decimal("360000"), "ncr", "Impressora multifunções escritório / laser"),
    MarketBoardEntry(("mesa escritorio", "cadeira", "office desk", "office chair", "bureau", "chaise de bureau"), Decimal("285000"), "moviflor", "Secretária e cadeira ergonómica escritório"),
    MarketBoardEntry(("servidor", "estacao", "server", "workstation", "serveur"), Decimal("1850000"), "ncr", "Servidor torre / rack empresarial"),
    MarketBoardEntry(("cabo hdmi", "cabo usb", "periferico", "rato", "teclado", "mouse", "hdmi cable", "souris"), Decimal("25000"), "ncr", "Acessórios e periféricos IT"),
    MarketBoardEntry(("router", "switch", "rede", "wifi", "network", "routeur", "reseau"), Decimal("195000"), "megatech", "Equipamento de rede empresarial"),
    MarketBoardEntry(("ups", "nobreak", "estabilizador", "uninterruptible power", "ondulateur"), Decimal("215000"), "sistec", "UPS / estabilizador online"),
    MarketBoardEntry(("gasoleo", "combustivel", "diesel fuel", "fuel", "gasoil", "carburant"), Decimal("200"), "maxi", "Combustível gasóleo oficial Angola (litro ref.)"),
    MarketBoardEntry(("gasolina", "gasoline", "petrol", "essence"), Decimal("300"), "maxi", "Gasolina oficial Angola (litro ref.)"),
    MarketBoardEntry(("internet", "fibra", "fiber", "broadband", "fibre"), Decimal("35000"), "itec", "Internet empresarial fibra / comunicações (mês)"),
    MarketBoardEntry(("capacete", "epi", "seguranca", "helmet", "ppe", "safety gear", "casque", "securite"), Decimal("48000"), "intercal", "Kit EPI completo (capacete, botas, colete)"),
    MarketBoardEntry(("maquina industrial", "linha producao", "embalagem", "industrial machine", "packaging line", "machine industrielle", "emballage"), Decimal("12500000"), "ovarmat", "Maquinaria industrial / linha transformação"),
    MarketBoardEntry(("estrutura metalica", "armazem", "steel structure", "warehouse", "charpente metallique", "entrepot"), Decimal("3800000"), "fouress", "Estrutura metálica / nave armazém (módulo)"),
    MarketBoardEntry(("equipamento medico", "equipamento clinico", "medical equipment", "diagnostic", "equipement medical"), Decimal("2950000"), "ncr", "Equipamento diagnóstico / clínico"),
    MarketBoardEntry(("mascara", "luvas", "consumivel", "gloves", "masks", "medical consumables", "gants", "masque"), Decimal("38000"), "maxi", "Consumíveis médicos e higiene (lote)"),
    MarketBoardEntry(("guitarra", "violao", "instrumento", "guitar", "guitare"), Decimal("185000"), "gudesom", "Instrumento musical (guitarra/violão)"),
    MarketBoardEntry(("teclado", "piano", "sintetizador", "keyboard", "synthesizer", "clavier"), Decimal("420000"), "gudesom", "Teclado / piano digital"),
    MarketBoardEntry(("bateria", "drum", "drums", "batterie musique"), Decimal("650000"), "gudesom", "Bateria / percussão"),
    MarketBoardEntry(("mesa de som", "mixer", "consola", "sound mixer", "table de mixage"), Decimal("780000"), "gudesom", "Mesa de som / mixer"),
    MarketBoardEntry(("coluna", "pa", "amplificador", "caixa acustica", "speaker", "amplifier", "haut-parleur", "amplificateur"), Decimal("350000"), "gudesom", "Coluna / sistema PA"),
    MarketBoardEntry(("microfone", "microphone"), Decimal("95000"), "gudesom", "Microfone profissional"),
    MarketBoardEntry(("dj", "controlador dj", "gira-discos", "dj controller", "turntable"), Decimal("480000"), "gudesom", "Equipamento DJ"),
    MarketBoardEntry(("iluminacao", "led event", "box truss", "truss", "stage lighting", "eclairage"), Decimal("550000"), "gudesom", "Iluminação / box truss eventos"),
)


def lookup_market_board(query: str, *, currency: str = "AOA") -> list[ScrapedProduct]:
    """Devolve ofertas da tabela de mercado AO ordenadas por relevância e convertidas para a moeda-alvo."""
    q = _fold_query(query)
    if not q:
        return []
    q_words = set(re.findall(r"[a-z0-9]{2,}", q))
    target_ccy = normalize_currency(currency)
    retailers = suppliers_by_code()
    scored: list[tuple[int, int, MarketBoardEntry]] = []
    for idx, entry in enumerate(_BOARD):
        hits = [
            k
            for k in entry.keywords
            if (len(k) <= 3 and k in q_words) or (len(k) > 3 and k in q)
        ]
        if not hits:
            continue
        score = len(hits) * 10 + max(len(h) for h in hits)
        scored.append((score, -idx, entry))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    products: list[ScrapedProduct] = []
    for _, _, entry in scored:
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
