"""Taxonomia canónica de commodities/produtos PRODESI e auto-classificador INE/AGT."""

from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class CommoditySpec:
    tag: str
    label_pt: str
    label_en: str
    category_code: str
    downstream_sector: str
    recommended_plant_pt: str
    recommended_plant_en: str
    keywords: tuple[str, ...]
    default_hs_prefix: str | None = None


COMMODITY_TAXONOMY: tuple[CommoditySpec, ...] = (
    CommoditySpec(
        tag="arroz",
        label_pt="Arroz",
        label_en="Rice",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Unidade de descasque, polimento, calibração e embalagem de arroz",
        recommended_plant_en="Rice husking, polishing, grading & packaging mill",
        keywords=("arroz", "oriza", "paddy", "rice", "descasque de arroz"),
        default_hs_prefix="1006",
    ),
    CommoditySpec(
        tag="milho",
        label_pt="Milho & Fuba",
        label_en="Maize & Cornmeal",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Moagem industrial de milho, silos de secagem e produção de fuba/ração",
        recommended_plant_en="Industrial maize mill, drying silos & meal/feed plant",
        keywords=("milho", "fuba", "maize", "corn", "moagem de milho"),
        default_hs_prefix="1005",
    ),
    CommoditySpec(
        tag="mandioca",
        label_pt="Mandioca & Fécula",
        label_en="Cassava & Starch",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Unidade de processamento de mandioca em fuba, amido industrial e farinha",
        recommended_plant_en="Cassava processing into meal, industrial starch & flour",
        keywords=("mandioca", "cassava", "tapioca", "fecula", "bombo"),
        default_hs_prefix="0714",
    ),
    CommoditySpec(
        tag="oleo_palma",
        label_pt="Óleo de Palma & Refinação",
        label_en="Palm Oil & Refining",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Refinaria e unidade de extração de óleo alimentar e derivados de palma",
        recommended_plant_en="Palm oil extraction & edible oil refinery",
        keywords=("palma", "dendem", "oleo alimentar", "oleo vegetal", "palm oil", "refinaria de oleo"),
        default_hs_prefix="1511",
    ),
    CommoditySpec(
        tag="feijao_soja",
        label_pt="Feijão, Soja & Oleaginosas",
        label_en="Beans, Soy & Oilseeds",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Beneficiamento de leguminosas, extração de óleo de soja e farelo proteico",
        recommended_plant_en="Legume cleaning, soy oil extraction & protein meal plant",
        keywords=("feijao", "soja", "amendoim", "ginguba", "soy", "bean"),
        default_hs_prefix="1201",
    ),
    CommoditySpec(
        tag="frutas_horticolas",
        label_pt="Frutas, Tomate & Hortícolas",
        label_en="Fruits, Tomato & Horticulture",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Unidade de concentrado de tomate, polpas, sumos e cadeia de frio",
        recommended_plant_en="Tomato paste, fruit pulp, juice & cold-chain processing",
        keywords=("tomate", "manga", "ananas", "banana", "citrinos", "horticola", "sumo", "polpa", "fruta"),
        default_hs_prefix="2002",
    ),
    CommoditySpec(
        tag="cafe_cacau",
        label_pt="Café & Cacau",
        label_en="Coffee & Cocoa",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Torrefacção, moagem e empacotamento comercial de café/cacau",
        recommended_plant_en="Coffee/cocoa roasting, grinding & retail packaging unit",
        keywords=("cafe", "coffee", "cacau", "cocoa", "torrefaccao"),
        default_hs_prefix="0901",
    ),
    CommoditySpec(
        tag="acucar_cana",
        label_pt="Açúcar & Cana-de-Açúcar",
        label_en="Sugar & Sugarcane",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Engenho e refinação de açúcar e etanol agroindustrial",
        recommended_plant_en="Sugar mill, refinery & bioethanol processing unit",
        keywords=("acucar", "cana", "sugar", "sugarcane"),
        default_hs_prefix="1701",
    ),
    CommoditySpec(
        tag="avicultura",
        label_pt="Avicultura (Frango & Ovos)",
        label_en="Poultry (Chicken & Eggs)",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Matadouro avícola certificado, câmara frigorífica e fábrica de ração",
        recommended_plant_en="Certified poultry abattoir, cold storage & feed mill",
        keywords=("frango", "avicult", "galinha", "ovos", "poultry", "abate", "matadouro"),
        default_hs_prefix="0207",
    ),
    CommoditySpec(
        tag="pecuaria_carne",
        label_pt="Pecuária & Lacticínios",
        label_en="Livestock, Meat & Dairy",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Matadouro industrial bovino/caprino, lacticínios e conservação em frio",
        recommended_plant_en="Livestock abattoir, dairy processing & cold-chain unit",
        keywords=("bovino", "gado", "carne", "leite", "laticinio", "queijo", "suino", "caprino", "pecuaria"),
        default_hs_prefix="0201",
    ),
    CommoditySpec(
        tag="pescas_aquacultura",
        label_pt="Pescado & Aquacultura",
        label_en="Fisheries & Aquaculture",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Unidade de filetagem, secagem, salga, conserva e gelo/frigorífico",
        recommended_plant_en="Fish filleting, drying, canning & cold-storage processing",
        keywords=("peixe", "pesca", "tilapia", "aquacultura", "camarao", "carapau", "conserva", "marisco"),
        default_hs_prefix="0303",
    ),
    CommoditySpec(
        tag="farinha_panificacao",
        label_pt="Trigo, Massas & Panificação",
        label_en="Wheat Flour, Pasta & Bakery",
        category_code="alimentares",
        downstream_sector="agroindustry",
        recommended_plant_pt="Moagem de trigo e linha industrial de massas e biscoitos",
        recommended_plant_en="Wheat flour mill and pasta/biscuit industrial line",
        keywords=("trigo", "farinha", "padaria", "pao", "massa", "biscoito", "panificacao"),
        default_hs_prefix="1101",
    ),
    CommoditySpec(
        tag="embalagens",
        label_pt="Embalagens, Papel & Plástico",
        label_en="Packaging, Paper & Plastics",
        category_code="madeira_papel",
        downstream_sector="manufacturing",
        recommended_plant_pt="Fábrica de sacos ráfia, cartão canelado e embalagens alimentares",
        recommended_plant_en="PP woven sacks, corrugated carton & food-grade packaging plant",
        keywords=("embalag", "cartao", "saco", "plastico", "papel", "madeira", "serracao"),
        default_hs_prefix="4819",
    ),
    CommoditySpec(
        tag="materiais_construcao",
        label_pt="Cimento, Tijolo & Construção",
        label_en="Cement, Bricks & Construction",
        category_code="materiais_construcao",
        downstream_sector="manufacturing",
        recommended_plant_pt="Fábrica de pré-fabricados, tijolos, cimento-cola ou cerâmica",
        recommended_plant_en="Precast concrete, bricks, mortar or ceramics factory",
        keywords=("cimento", "tijolo", "bloco", "ceramica", "argamassa", "construcao", "brita", "beton"),
        default_hs_prefix="2523",
    ),
    CommoditySpec(
        tag="quimicos_farmaceuticos",
        label_pt="Químicos, Fertilizantes & Fármacos",
        label_en="Chemicals, Fertilizers & Pharma",
        category_code="quimicos_farmaceuticos",
        downstream_sector="manufacturing",
        recommended_plant_pt="Formulação de fertilizantes, detergentes ou produtos farmacêuticos",
        recommended_plant_en="Fertilizer blending, hygiene chemicals or pharma formulation",
        keywords=("farmac", "medicament", "quimic", "fertilizant", "adubo", "detergente", "sabao", "higiene"),
        default_hs_prefix="3004",
    ),
    CommoditySpec(
        tag="metalurgia",
        label_pt="Metalurgia & Estruturas Metálicas",
        label_en="Metallurgy & Steel Structures",
        category_code="metais_comuns",
        downstream_sector="manufacturing",
        recommended_plant_pt="Laminagem, varão de aço, chapas e estruturas metálicas",
        recommended_plant_en="Steel rolling, rebar, roofing sheets & structural fabrication",
        keywords=("aco", "ferro", "metal", "chapa", "varao", "aluminio", "serralharia", "metalurg"),
        default_hs_prefix="7214",
    ),
    CommoditySpec(
        tag="maquinas_equipamentos",
        label_pt="Máquinas, Bombas & Montagem",
        label_en="Machinery, Pumps & Assembly",
        category_code="maquinas",
        downstream_sector="manufacturing",
        recommended_plant_pt="Linha de montagem electromecânica, bombas agrícolas e manutenção",
        recommended_plant_en="Electromechanical assembly, agro-pumps & equipment servicing",
        keywords=("maquina", "equipamento", "bomba", "trator", "gerador", "solar", "eletric", "montagem"),
        default_hs_prefix="8413",
    ),
    CommoditySpec(
        tag="texteis",
        label_pt="Têxteis, Algodão & Vestuário",
        label_en="Textiles, Cotton & Apparel",
        category_code="texteis_vestuario",
        downstream_sector="manufacturing",
        recommended_plant_pt="Descaroçamento de algodão, fiação e confecção industrial",
        recommended_plant_en="Cotton ginning, spinning & garment manufacturing unit",
        keywords=("algodao", "textil", "vestuario", "confeccao", "fardo", "tecelagem", "calcado"),
        default_hs_prefix="5201",
    ),
)

_COMMODITY_BY_TAG = {c.tag: c for c in COMMODITY_TAXONOMY}

# Setores cujo objecto principal é serviços puros (não substituem importação directa de bens físicos)
NON_APPLICABLE_IMPORT_SECTORS: frozenset[str] = frozenset(
    {"services", "health", "education", "real_estate", "tourism", "technology"}
)

DEFAULT_SECTOR_CATEGORIES: dict[str, tuple[str, ...]] = {
    "agriculture": ("alimentares",),
    "livestock": ("alimentares",),
    "fisheries": ("alimentares",),
    "agroindustry": ("alimentares", "madeira_papel"),
    "manufacturing": ("maquinas", "quimicos_farmaceuticos", "metais_comuns"),
    "mining": ("metais_comuns", "materiais_construcao", "combustiveis"),
    "energy": ("combustiveis", "maquinas"),
    "construction": ("materiais_construcao", "metais_comuns"),
    "retail": ("outros_consumo", "alimentares"),
    "transport": ("veiculos_transporte",),
    "other": ("outros_consumo",),
}


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    norm = unicodedata.normalize("NFKD", str(value))
    stripped = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped.lower()).strip()


def get_commodity_spec(tag: str | None) -> CommoditySpec | None:
    if not tag:
        return None
    return _COMMODITY_BY_TAG.get(tag.strip().lower())


def is_import_substitution_applicable(sector: str | None) -> bool:
    return (sector or "").strip().lower() not in NON_APPLICABLE_IMPORT_SECTORS


def classify_project_import_alignment(
    *,
    sector: str,
    name: str | None = None,
    description: str | None = None,
    company_activity: str | None = None,
    explicit_categories: list[str] | None = None,
    explicit_commodities: list[str] | None = None,
) -> dict:
    """Classifica automaticamente o projeto para categorias INE e commodities PRODESI."""
    sec = (sector or "other").strip().lower()
    applicable = is_import_substitution_applicable(sec)
    if not applicable and not explicit_categories and not explicit_commodities:
        return {
            "is_applicable": False,
            "matched_import_categories": ["not_applicable"],
            "commodity_tags": [],
            "chain_stage": "tertiary",
        }

    text_blob = normalize_text(
        " ".join(part for part in (name, company_activity, description) if part)
    )

    detected_tags: list[str] = []
    if explicit_commodities:
        for raw_tag in explicit_commodities:
            cleaned = normalize_text(raw_tag).replace(" ", "_")
            if cleaned and cleaned not in detected_tags:
                detected_tags.append(cleaned)

    for spec in COMMODITY_TAXONOMY:
        if any(kw in text_blob for kw in spec.keywords):
            if spec.tag not in detected_tags:
                detected_tags.append(spec.tag)

    categories: list[str] = []
    if explicit_categories:
        for cat in explicit_categories:
            c = cat.strip().lower()
            if c and c not in categories:
                categories.append(c)

    for tag in detected_tags:
        spec = _COMMODITY_BY_TAG.get(tag)
        if spec and spec.category_code not in categories:
            categories.append(spec.category_code)

    if not categories:
        for cat in DEFAULT_SECTOR_CATEGORIES.get(sec, ("outros_consumo",)):
            if cat not in categories:
                categories.append(cat)

    # Um projeto de agroindústria ou manufatura frequentemente também demanda máquinas/embalagens
    if sec in {"agroindustry", "manufacturing"} and "maquinas" not in categories and (
        "process" in text_blob or "fabrica" in text_blob or "industr" in text_blob or "moagem" in text_blob
    ):
        categories.append("maquinas")

    if sec in {"agriculture", "livestock", "fisheries", "mining"}:
        chain_stage = "primary"
    elif sec in {"agroindustry", "manufacturing", "energy", "construction"}:
        chain_stage = "secondary"
    else:
        chain_stage = "tertiary"

    return {
        "is_applicable": applicable,
        "matched_import_categories": categories,
        "commodity_tags": detected_tags,
        "chain_stage": chain_stage,
    }
