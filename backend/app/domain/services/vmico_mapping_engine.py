"""V-MICO Mapping Engine — Normalização de descrições de faturas ERP para Master Product Codes.

Resolve variações reais entre ERPs (ex.: 'Cimento 50 kg', 'Cimento Portland', 'Cimento CEM II')
para o código mestre canónico em `cost_products`, combinando dicionário de aliases persistido,
sinónimos setoriais SADC/Angola, correspondência exacta e similaridade lexical/bigramas.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any
import unicodedata

_STOPWORDS = frozenset({
    "de", "da", "do", "das", "dos", "e", "em", "para", "com", "sem", "por",
    "of", "and", "for", "with", "the", "a", "o", "as", "os", "um", "uma",
    "ref", "cod", "art", "item", "un", "unidade", "und", "unit", "pcs", "pc",
})

# Sinónimos curados frequentes em faturas ERP / procurement (SADC / Angola)
_BUILTIN_ALIASES: dict[str, str] = {
    "cimento": "cimento_50kg",
    "cement": "cimento_50kg",
    "cimento 50kg": "cimento_50kg",
    "cimento 50 kg": "cimento_50kg",
    "cimento portland": "cimento_50kg",
    "cimento cem ii": "cimento_50kg",
    "cimento cem ii 32 5": "cimento_50kg",
    "cimento cem ii 42 5": "cimento_50kg",
    "cimento cimangola": "cimento_50kg",
    "cimento nova cimangola": "cimento_50kg",
    "saco cimento": "cimento_50kg",
    "aco varao": "aco_varao_ton",
    "varao aco": "aco_varao_ton",
    "ferro construcao": "aco_varao_ton",
    "rebar steel": "aco_varao_ton",
    "aco nervurado": "aco_varao_ton",
    "bloco betao": "bloco_betao",
    "bloco cimento": "bloco_betao",
    "bloco 15": "bloco_betao",
    "concrete block": "bloco_betao",
    "estrutura metalica": "estrutura_metalica_m2",
    "nave metalica": "estrutura_metalica_m2",
    "painel solar": "painel_solar_550w",
    "painel solar 550w": "painel_solar_550w",
    "modulo fotovoltaico": "painel_solar_550w",
    "solar panel": "painel_solar_550w",
    "gerador 60kva": "gerador_60kva",
    "grupo gerador 60": "gerador_60kva",
    "diesel generator 60kva": "gerador_60kva",
    "gasoleo": "gasoleo_litro",
    "diesel": "gasoleo_litro",
    "diesel fuel": "gasoleo_litro",
    "combustivel gasoleo": "gasoleo_litro",
    "fertilizante npk": "fertilizante_npk_50kg",
    "adubo npk": "fertilizante_npk_50kg",
    "npk 50kg": "fertilizante_npk_50kg",
    "tractor agricola": "tractor_4x4",
    "trator 4x4": "tractor_4x4",
    "camara fria": "camara_fria_mod",
    "frete rodoviario": "frete_ton_km",
    "transporte carga": "frete_ton_km",
    "terminal pos": "pos_agt_terminal",
    "pos agt": "pos_agt_terminal",
    "salario operario": "salario_operario_mes",
    "salario engenheiro": "salario_engenheiro_mes",
}


@dataclass(frozen=True)
class ProductMappingMatch:
    product_code: str | None
    product_name: str | None
    category: str | None
    canonical_unit: str | None
    confidence: float
    method: str
    normalized_query: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_code": self.product_code,
            "product_name": self.product_name,
            "category": self.category,
            "canonical_unit": self.canonical_unit,
            "confidence": self.confidence,
            "method": self.method,
            "normalized_query": self.normalized_query,
        }


def normalize_product_text(raw: str) -> str:
    txt = str(raw or "").strip().lower()
    if not txt:
        return ""
    txt = "".join(ch for ch in unicodedata.normalize("NFD", txt) if unicodedata.category(ch) != "Mn")
    txt = re.sub(r"(\d+)\s*(kg|kva|kw|w|mm|cm|m2|m3|ml|lt|l)\b", r"\1 \2", txt)
    txt = re.sub(r"[^a-z0-9]+", " ", txt).strip()
    return re.sub(r"\s+", " ", txt)


def _tokens(norm_txt: str) -> set[str]:
    return {t for t in norm_txt.split() if t and t not in _STOPWORDS}


def _bigrams(norm_txt: str) -> set[str]:
    compact = norm_txt.replace(" ", "")
    if len(compact) < 2:
        return {compact} if compact else set()
    return {compact[i : i + 2] for i in range(len(compact) - 1)}


def _dice(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return (2.0 * len(a & b)) / (len(a) + len(b))


def map_item_to_master_product(
    *,
    description: str,
    products: list[dict[str, Any]],
    custom_aliases: list[dict[str, Any]] | None = None,
    raw_sku: str | None = None,
    min_confidence: float = 0.45,
) -> ProductMappingMatch:
    """Resolve uma descrição ou SKU de ERP para o catálogo mestre `cost_products`."""
    norm_desc = normalize_product_text(description)
    norm_sku = normalize_product_text(raw_sku or "")
    by_code = {str(p.get("product_code") or "").lower(): p for p in products if p.get("product_code")}

    def _hit(code: str, conf: float, method: str) -> ProductMappingMatch:
        prod = by_code.get(code.lower())
        if not prod:
            return ProductMappingMatch(None, None, None, None, 0.0, "unmapped", norm_desc)
        return ProductMappingMatch(
            product_code=str(prod["product_code"]),
            product_name=str(prod.get("name_pt") or prod.get("name_en") or prod["product_code"]),
            category=str(prod.get("category") or "other"),
            canonical_unit=str(prod.get("unit") or "un"),
            confidence=round(float(conf), 2),
            method=method,
            normalized_query=norm_desc,
        )

    # 1. Exact product_code via raw_sku or normalized description token
    if raw_sku and raw_sku.strip().lower() in by_code:
        return _hit(raw_sku.strip().lower(), 1.0, "code_exact")
    desc_slug = norm_desc.replace(" ", "_")
    if desc_slug in by_code:
        return _hit(desc_slug, 0.99, "code_exact")

    # 2. Custom persisted aliases (from DB cost_product_aliases)
    alias_map: dict[str, tuple[str, float]] = {}
    for row in custom_aliases or []:
        key = normalize_product_text(str(row.get("alias_normalized") or row.get("raw_example") or ""))
        pcode = str(row.get("product_code") or "").strip().lower()
        if key and pcode in by_code:
            alias_map[key] = (pcode, float(row.get("confidence") or 0.96))

    if norm_desc in alias_map:
        pcode, conf = alias_map[norm_desc]
        return _hit(pcode, conf, "db_alias")
    if norm_sku and norm_sku in alias_map:
        pcode, conf = alias_map[norm_sku]
        return _hit(pcode, conf, "db_alias")

    # 3. Built-in curated aliases (exact or substring match of long alias)
    if norm_desc in _BUILTIN_ALIASES:
        return _hit(_BUILTIN_ALIASES[norm_desc], 0.95, "builtin_alias")
    if norm_sku and norm_sku in _BUILTIN_ALIASES:
        return _hit(_BUILTIN_ALIASES[norm_sku], 0.95, "builtin_alias")
    for alias_key, pcode in sorted(_BUILTIN_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if len(alias_key) >= 6 and alias_key in norm_desc:
            return _hit(pcode, 0.90, "builtin_alias_phrase")

    # 4. Lexical Token + Character Bigram similarity across the 700 master products
    q_tokens = _tokens(norm_desc)
    q_bigrams = _bigrams(norm_desc)
    if not q_tokens and not q_bigrams:
        return ProductMappingMatch(None, None, None, None, 0.0, "unmapped", norm_desc)

    best_code: str | None = None
    best_score = 0.0
    for prod in products:
        code = str(prod.get("product_code") or "")
        pt_norm = normalize_product_text(str(prod.get("name_pt") or ""))
        en_norm = normalize_product_text(str(prod.get("name_en") or ""))
        code_norm = normalize_product_text(code.replace("_", " "))

        cand_scores: list[float] = []
        for cand in (pt_norm, en_norm, code_norm):
            if not cand:
                continue
            if norm_desc == cand:
                cand_scores.append(0.98)
                continue
            t_score = _dice(q_tokens, _tokens(cand))
            b_score = _dice(q_bigrams, _bigrams(cand))
            # Substring containment boost when query contains key domain noun
            boost = 0.12 if (len(norm_desc) >= 5 and (norm_desc in cand or cand in norm_desc)) else 0.0
            cand_scores.append(min(0.97, 0.65 * t_score + 0.35 * b_score + boost))

        top = max(cand_scores) if cand_scores else 0.0
        if top > best_score:
            best_score = top
            best_code = code

    if best_code and best_score >= min_confidence:
        return _hit(best_code, best_score, "token_similarity")

    return ProductMappingMatch(None, None, None, None, round(best_score, 2), "unmapped", norm_desc)
