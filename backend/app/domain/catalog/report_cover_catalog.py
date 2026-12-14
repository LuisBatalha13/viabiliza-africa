"""Catálogo de Modelos de Capa (Standard vs Premium) e Páginas Intercalares (Parte I–IV)."""

from __future__ import annotations

from typing import Any

COVER_MODELS: list[dict[str, Any]] = [
    {
        "id": "sector_flag_white",
        "tier": "standard",
        "label_pt": "Institucional Clara (Bandeira + Foto Sectorial)",
        "label_en": "Institutional White (Flag + Sector Hero Photo)",
        "label_fr": "Institutionnelle Claire (Drapeau + Photo Sectorielle)",
        "description_pt": "Capa editorial limpa em branco com bandeira nacional no topo esquerdo, título ampliado e fotografia HD do sector.",
        "description_en": "Crisp white editorial cover featuring top-left national flag, enlarged typography and sector HD hero photography.",
        "description_fr": "Couverture éditoriale blanche avec drapeau national en haut à gauche, typographie élargie et photo HD sectorielle.",
        "preview": {"bg": "#FFFFFF", "primary": "#0B2265", "accent": "#C6973F", "layout": "flag_hero"},
    },
    {
        "id": "navy_duotone_editorial",
        "tier": "standard",
        "label_pt": "Editorial Azul-Marinho Duotónico",
        "label_en": "Royal Navy Duotone Editorial",
        "label_fr": "Éditorial Bleu Marine Duotone",
        "description_pt": "Tela azul-marinho real texturizada com bandeira em duotónico, gráfico financeiro subtil e tipografia serif/executiva branca.",
        "description_en": "Textured Royal Navy canvas with monochrome national flag, subtle market grid and crisp white executive typography.",
        "description_fr": "Toile bleu marine texturée avec drapeau monochrome, grille financière et typographie exécutive blanche.",
        "preview": {"bg": "#0B2265", "primary": "#FFFFFF", "accent": "#93C5FD", "layout": "navy_duotone"},
    },
    {
        "id": "geometric_diagonal",
        "tier": "standard",
        "label_pt": "Geométrica Diagonal Vanguardista",
        "label_en": "Avant-Garde Diagonal Geometric",
        "label_fr": "Géométrique Diagonale Avant-Garde",
        "description_pt": "Blocos diagonais de alto contraste nas cores nacionais, bandeira estilizada e leitura executiva contemporânea.",
        "description_en": "High-contrast diagonal panels in national colors, stylized flag contour and contemporary executive layout.",
        "description_fr": "Panneaux diagonaux contrastés aux couleurs nationales, contour du drapeau et mise en page contemporaine.",
        "preview": {"bg": "#FAF7F2", "primary": "#0F172A", "accent": "#DC2626", "layout": "diagonal_split"},
    },
    {
        "id": "candlestick_flag_premium",
        "tier": "premium",
        "label_pt": "Soberana Mercados & Candlestick (Premium)",
        "label_en": "Sovereign Markets & Candlestick (Premium)",
        "label_fr": "Souveraine Marchés & Chandeliers (Premium)",
        "description_pt": "Bandeira nacional em tela cheia texturizada com gráfico candlestick dourado e contraste bancário de alta gama.",
        "description_en": "Full-bleed textured national flag overlaid with golden financial candlestick telemetry and banking contrast.",
        "description_fr": "Drapeau national pleine page texturé avec graphique financier doré en chandeliers et contraste bancaire.",
        "preview": {"bg": "#1F1209", "primary": "#FFFFFF", "accent": "#F5A623", "layout": "candlestick_flag"},
    },
    {
        "id": "sovereign_heritage_premium",
        "tier": "premium",
        "label_pt": "Património Soberano Africano & Sona Ouro (Premium)",
        "label_en": "African Sovereign Heritage & Gold Sona (Premium)",
        "label_fr": "Patrimoine Souverain Africain & Sona Or (Premium)",
        "description_pt": "Edição de topo: bandeira completa do país, cercadura tecida tradicional africana, candlestick e ornamento Sona Tchokwe em ouro.",
        "description_en": "Flagship edition: full national flag, traditional woven African border, financial candlestick & golden Tchokwe Sona art.",
        "description_fr": "Édition prestige : drapeau national, bordure traditionnelle africaine, chandeliers financiers et art Sona Tchokwe en or.",
        "preview": {"bg": "#111827", "primary": "#FFFFFF", "accent": "#D97706", "layout": "sovereign_heritage"},
    },
    {
        "id": "sovereign_map_executive_premium",
        "tier": "premium",
        "label_pt": "Mapa Soberano, Geometria & Candlestick (Premium)",
        "label_en": "Sovereign Map, Geometry & Candlestick (Premium)",
        "label_fr": "Carte Souveraine, Géométrie & Chandeliers (Premium)",
        "description_pt": "Tela azul-marinho facetada com coluna tradicional, mapa em ouro, candlestick financeiro e bandeira nacional na base.",
        "description_en": "Faceted royal-navy canvas featuring traditional woven column, golden map glow, candlestick telemetry & bottom flag.",
        "description_fr": "Toile bleu marine à facettes avec colonne traditionnelle, carte dorée, chandeliers financiers et drapeau en pied.",
        "preview": {"bg": "#0B2C52", "primary": "#FFFFFF", "accent": "#F59E0B", "layout": "sovereign_map_executive"},
    },
]

DIVIDER_PRESETS: list[dict[str, Any]] = [
    {
        "id": "thinker_angola",
        "tier": "standard",
        "filename": "divider_part1_thinker.jpg",
        "source_dir": "dividers",
        "recommended_parts": ["I"],
        "label_pt": "O Pensador · Mercados & Visão",
        "label_en": "The Thinker · Markets & Vision",
        "label_fr": "Le Penseur · Marchés & Vision",
        "dark_bg": None,
    },
    {
        "id": "africa_skyline",
        "tier": "standard",
        "filename": "divider_part1_africa_market.jpg",
        "source_dir": "dividers",
        "recommended_parts": ["I", "II"],
        "label_pt": "Horizonte Urbano & Mercados SADC",
        "label_en": "Urban Skyline & SADC Markets",
        "label_fr": "Horizon Urbain & Marchés SADC",
        "dark_bg": None,
    },
    {
        "id": "serra_da_leba",
        "tier": "standard",
        "filename": "divider_part3_finance_leba.jpg",
        "source_dir": "dividers",
        "recommended_parts": ["III"],
        "label_pt": "Serra da Leba · Fluxos & Project Finance",
        "label_en": "Serra da Leba · Flows & Project Finance",
        "label_fr": "Serra da Leba · Flux & Financement de Projet",
        "dark_bg": None,
    },
    {
        "id": "esg_nature",
        "tier": "standard",
        "filename": "divider_part4_esg_nature.jpg",
        "source_dir": "dividers",
        "recommended_parts": ["IV"],
        "label_pt": "Capital Natural & Resiliência IFC ESG",
        "label_en": "Natural Capital & IFC ESG Resilience",
        "label_fr": "Capital Naturel & Résilience ESG SFI",
        "dark_bg": None,
    },
    {
        "id": "tundavala_horizon",
        "tier": "standard",
        "filename": "place_fenda_tundavala.jpg",
        "source_dir": "photos",
        "recommended_parts": ["I", "IV"],
        "label_pt": "Fenda da Tundavala · Território & Risco",
        "label_en": "Tundavala Rift · Territory & Risk",
        "label_fr": "Faille de Tundavala · Territoire & Risque",
        "dark_bg": None,
    },
    {
        "id": "njinga_dark_navy",
        "tier": "premium",
        "filename": "divider_part2_governance_njinga.jpg",
        "source_dir": "dividers",
        "recommended_parts": ["II"],
        "label_pt": "Rainha Njinga Mbandi · Azul Soberano (Premium)",
        "label_en": "Queen Njinga Mbandi · Sovereign Navy (Premium)",
        "label_fr": "Reine Njinga Mbandi · Bleu Souverain (Premium)",
        "dark_bg": "#003E5F",
    },
    {
        "id": "lobito_corridor",
        "tier": "premium",
        "filename": "place_corredor_lobito.jpg",
        "source_dir": "photos",
        "recommended_parts": ["II", "III"],
        "label_pt": "Corredor Ferroviário & Logística (Premium)",
        "label_en": "Lobito Rail Corridor & Logistics (Premium)",
        "label_fr": "Corridor Ferroviaire de Lobito & Logistique (Premium)",
        "dark_bg": None,
    },
    {
        "id": "sona_heritage_gold",
        "tier": "premium",
        "filename": "sona_candlestick_overlay.jpg",
        "source_dir": "textures",
        "recommended_parts": ["III", "IV"],
        "label_pt": "Geometria Sona & Candlestick Ouro (Premium)",
        "label_en": "Sona Geometry & Gold Candlestick (Premium)",
        "label_fr": "Géométrie Sona & Chandeliers Or (Premium)",
        "dark_bg": "#0F172A",
    },
]

_COVER_MAP = {c["id"]: c for c in COVER_MODELS}
_DIVIDER_MAP = {d["id"]: d for d in DIVIDER_PRESETS}


def get_cover_model(cover_id: str | None) -> dict[str, Any]:
    key = (cover_id or "sector_flag_white").strip().lower()
    return _COVER_MAP.get(key, COVER_MODELS[0])


def get_divider_preset(preset_id: str | None) -> dict[str, Any] | None:
    if not preset_id:
        return None
    return _DIVIDER_MAP.get(preset_id.strip().lower())


def is_valid_cover_model(cover_id: str | None) -> bool:
    return bool(cover_id and cover_id.strip().lower() in _COVER_MAP)


def is_valid_divider_preset(preset_id: str | None) -> bool:
    return bool(preset_id and preset_id.strip().lower() in _DIVIDER_MAP)


def list_premium_cover_ids() -> set[str]:
    return {c["id"] for c in COVER_MODELS if c["tier"] == "premium"}


def list_premium_divider_ids() -> set[str]:
    return {d["id"] for d in DIVIDER_PRESETS if d["tier"] == "premium"}
