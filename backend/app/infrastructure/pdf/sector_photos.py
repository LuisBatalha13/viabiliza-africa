"""Registo centralizado de fotografias editoriais sectoriais africanas e máscaras geométricas de capa."""

from __future__ import annotations

import base64
from functools import lru_cache
import io
from pathlib import Path
import re
from typing import Any

from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
COVERS_DIR = ASSETS_DIR / "covers"
PHOTOS_DIR = ASSETS_DIR / "photos"
DIVIDERS_DIR = ASSETS_DIR / "dividers"
FLAGS_DIR = ASSETS_DIR / "flags"
TEXTURES_DIR = ASSETS_DIR / "textures"

DIVIDER_PHOTO_BY_SECTION: dict[str, str] = {
    "I": "divider_part1_thinker.jpg",
    "II": "divider_part2_governance_njinga.jpg",
    "III": "divider_part3_finance_leba.jpg",
    "IV": "divider_part4_esg_nature.jpg",
}

DIVIDER_DARK_BG_BY_SECTION: dict[str, str] = {
    "II": "#003E5F",
}

DIVIDER_CAPTION_BY_SECTION: dict[str, tuple[str, str, str]] = {
    "I": ("O Pensador de Angola · Mercados & Visão", "The Thinker of Angola · Markets & Vision", "Le Penseur · Marchés & Vision Stratégique"),
    "II": ("Rainha Njinga Mbandi · Liderança & Estratégia", "Queen Njinga Mbandi · Leadership & Strategy", "Reine Njinga Mbandi · Gouvernance & Stratégie"),
    "III": ("Serra da Leba · Corredores & Fluxos Financeiros", "Serra da Leba · Capital Corridors & Flows", "Serra da Leba · Corridors & Flux Financiers"),
    "IV": ("Capital Natural, Resiliência & IFC ESG", "Natural Capital, Resilience & IFC ESG", "Capital Naturel, Résilience & Normes IFC ESG"),
}

PLACE_PHOTO_BY_TOKEN: tuple[tuple[tuple[str, ...], str], ...] = (
    (("tundavala",), "place_fenda_tundavala.jpg"),
    (("lubango", "huila", "huíla", "leba"), "place_serra_da_leba.jpg"),
    (("namibe", "mocamedes", "moçâmedes", "tombwa", "tômbwa"), "place_serra_da_leba_dusk.jpg"),
    (("huambo", "caala", "caála", "bailundo", "bie", "bié", "kuito", "cuito", "planalto", "moco"), "place_huambo_peak.jpg"),
    (("pungo andongo", "pedras negras", "cacuso"), "place_pungo_andongo.jpg"),
    (("malanje", "cangandala", "luando", "palanca", "kalandula"), "place_palanca_negra.jpg"),
    (("cazengo", "ndalatando", "kwanza norte", "cuanza norte", "ecoturismo", "floresta", "gruta"), "place_eco_cave.jpg"),
    (("cambambe", "dondo", "capanda", "lauca", "laúca", "caculo", "barragem", "hidro"), "place_hydro_dam.jpg"),
    (("waku", "celes", "farinha", "bombom", "bombóm", "mandioca", "agropecuaria"), "place_green_baobab.jpg"),
    (("cana", "acucar", "açúcar", "acucareira", "açucareira", "biocom", "etanol", "bioenergia"), "agro_sugarcane_harvest.jpg"),
    (("milho", "trigo", "cereais", "cereal", "soja", "sorgo", "arroz", "moagem", "fuba", "fubá", "silagem"), "agro_grain_harvest.jpg"),
    (("sementeira", "plantio", "algodao", "algodão", "feijao", "feijão", "girassol", "sesamo", "sésamo", "mecanizacao", "mecanização", "fazenda", "lavoura"), "agro_tractor_planting.jpg"),
    (("vinha", "vinho", "uva", "citrinos", "laranja", "manga", "abacate", "banana", "pomar", "fruticultura", "horticultura", "café", "cafe"), "agro_orchard_vineyard.jpg"),
    (("moxico", "luena", "cuando", "kwando", "cubango", "okavango", "cuanza", "kwanza sul", "cuanza sul", "sumbe"), "place_cuanza_valley.jpg"),
    (("uige", "uíge", "negage", "zaire", "mbanza", "soyo", "cabinda"), "place_baobab_sunset.jpg"),
    (("cunene", "kunene", "ondjiva", "baobab", "embondeiro", "madagascar"), "place_baobab_savanna.jpg"),
    (("lunda", "saurimo", "dundo", "tchokwe", "tshokwe", "chokwe", "sona"), "place_tchokwe_sona.jpg"),
    (("porto do lobito", "porto comercial do lobito"), "place_porto_lobito.jpg"),
    (("corredor do lobito", "caminho de ferro", "ferrovia", "ferroviario", "ferroviário", "cfb", "luau"), "place_corredor_lobito.jpg"),
    (("corredor logistico", "corredor logístico", "plataforma logistica", "plataforma logística", "transitario", "transitário"), "sector_logistics_corridor.jpg"),
    (("agritech", "hidroponia", "hidropónica", "hidroponica", "estufa", "agricultura 4.0"), "sector_agritech.jpg"),
    (("ceifeira", "colheita mecanizada", "graos", "grãos"), "agro_combine_wheat.jpg"),
    (("irrigacao", "irrigação", "regadio", "pivo", "pivô", "pivot", "aspersao", "aspersão"), "agro_pivot_sunset.jpg"),
    (("regadio verde", "irrigacao verde", "pivô verde"), "agro_pivot_green.jpg"),
    (("imobiliario", "imobiliário", "design de interiores", "interiores", "condominio", "condomínio", "residencial"), "sector_real_estate_interiors.jpg"),
    (("miradouro", "cabo ledo", "belas", "talatona", "benfica", "mussulo", "baia azul", "baía azul", "benguela", "lobito"), "place_miradouro_lua.jpg"),
    (("maianga", "viana", "kilamba", "cazenga", "rangel", "sambizanga", "praca", "praça", "independencia", "independência"), "place_luanda_plaza.jpg"),
    (("luanda", "ingombota", "marginal", "baia de luanda", "baía de luanda", "maculusso", "kinaxixi"), "place_luanda_bay.jpg"),
)

# Mapeamento exaustivo dos 21 sectores do ProjectSector para fotografias dedicadas
SECTOR_PHOTO_FILE: dict[str, str] = {
    "agriculture": "sector_agriculture.jpg",
    "livestock": "sector_agriculture.jpg",
    "fisheries": "sector_agriculture.jpg",
    "forestry": "sector_agriculture.jpg",
    "agroindustry": "sector_industry.jpg",
    "manufacturing": "sector_industry.jpg",
    "oil_gas": "sector_industry.jpg",
    "energy": "sector_energy.jpg",
    "renewable_energy": "sector_energy.jpg",
    "mining": "sector_mining.jpg",
    "ports_maritime": "sector_ports.jpg",
    "logistics": "sector_logistics_corridor.jpg",
    "water_sanitation": "place_hydro_dam.jpg",
    "airports": "sector_aviation.jpg",
    "transport": "sector_aviation.jpg",
    "construction": "sector_infrastructure.jpg",
    "roads_bridges": "sector_infrastructure.jpg",
    "real_estate": "sector_real_estate_interiors.jpg",
    "agritech": "sector_agritech.jpg",
    "education": "sector_education.jpg",
    "health": "sector_health.jpg",
    "tourism": "sector_tourism.jpg",
    "technology": "sector_technology.jpg",
    "fintech": "sector_technology.jpg",
    "software": "sector_technology.jpg",
    "telecom": "sector_technology.jpg",
    "digital_payments": "sector_technology.jpg",
    "services": "sector_esg_corporate.jpg",
    "retail": "sector_esg_corporate.jpg",
    "other": "sector_esg_corporate.jpg",
}

COVER_TAG_BY_CONTEXT: dict[str, tuple[str, str]] = {
    "academic": ("EDIÇÃO ACADÉMICA & UNIVERSITÁRIA", "ACADEMIC & UNIVERSITY EDITION"),
    "world_bank": ("BANCO MUNDIAL · PPP & INFRAESTRUTURAS", "WORLD BANK · PPP & INFRASTRUCTURE"),
    "ifc": ("IFC · PROJECT FINANCE & PRIVATE EQUITY", "IFC · PROJECT FINANCE & PRIVATE EQUITY"),
    "afdb": ("AfDB · DESENVOLVIMENTO ÁFRICA (HIGH 5s)", "AfDB · AFRICAN DEVELOPMENT (HIGH 5s)"),
    "adb": ("ADB · ANÁLISE ECONÓMICA & SHADOW PRICING", "ADB · ECONOMIC CBA & SHADOW PRICING"),
    "unido": ("UNIDO · COMFAR INDUSTRIAL & PME", "UNIDO · COMFAR INDUSTRIAL & SME"),
    "mit": ("MIT · MODELAGEM & OPÇÕES REAIS", "MIT · QUANTITATIVE & REAL OPTIONS"),
    "fada": ("DESENVOLVIMENTO AGRÁRIO (FADA)", "AGRARIAN DEVELOPMENT (FADA)"),
    "bda": ("DOSSIÊ OFICIAL BDA · EVTEF", "OFFICIAL BDA DOSSIER · EVTEF"),
    "bfa": ("CRÉDITO AO SECTOR REAL (BFA / BNA 10/20)", "REAL SECTOR CREDIT (BFA / BNA 10/20)"),
    "government_public": ("INVESTIMENTO PÚBLICO & INFRAESTRUTURA", "PUBLIC INVESTMENT & INFRASTRUCTURE"),
    "ppp_concession": ("PARCERIA PÚBLICO-PRIVADA (PPP / CONCESSÃO)", "PUBLIC-PRIVATE PARTNERSHIP (PPP)"),
    "startup_innovation": ("STARTUP & INOVAÇÃO TECNOLÓGICA", "STARTUP & TECH INNOVATION"),
    "ngo_donor": ("COOPERAÇÃO & IMPACTO SOCIAL", "DEVELOPMENT & DONOR IMPACT"),
}


def resolve_sector_photo_path(sector: str | None, *, kind: str | None = None, report_kind: str | None = None) -> Path | None:
    """Resolve a fotografia africana contextual mais adequada para o sector e tipo de relatório."""
    if kind == "infra":
        p = PHOTOS_DIR / "sector_infrastructure.jpg"
        if p.exists():
            return p
    if kind == "esg":
        p = PHOTOS_DIR / "sector_esg_corporate.jpg"
        if p.exists():
            return p

    sec = (sector or "other").strip().lower()
    if report_kind == "fada" and sec in ("other", "services"):
        sec = "agriculture"
    elif report_kind in ("academic", "mit") and sec in ("other", "services"):
        sec = "education"
    elif report_kind == "unido" and sec in ("other", "services"):
        sec = "agroindustry"
    elif report_kind in ("world_bank", "adb", "afdb") and sec in ("other", "services"):
        sec = "construction"

    filename = SECTOR_PHOTO_FILE.get(sec, "sector_esg_corporate.jpg")
    candidate = PHOTOS_DIR / filename
    if candidate.exists():
        return candidate
    fallback = PHOTOS_DIR / "sector_esg_corporate.jpg"
    return fallback if fallback.exists() else None


@lru_cache(maxsize=32)
def _load_toned_image_bytes(photo_path_str: str, tint_hex: str, tint_strength: float) -> bytes:
    """Carrega fotografia e aplica gradação tonal subtil da paleta institucional (em memória)."""
    from PIL import Image, ImageEnhance, ImageOps

    im = Image.open(photo_path_str).convert("RGB")
    if tint_strength > 0.01:
        # Gradação duotónica / multiplicação ligeira preserva contraste e profundidade fotográfica
        h = tint_hex.lstrip("#")
        tr, tg, tb = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        gray = ImageOps.grayscale(im)
        colorized = ImageOps.colorize(
            gray,
            black=(max(0, int(tr * 0.22)), max(0, int(tg * 0.22)), max(0, int(tb * 0.22))),
            white=(min(255, int(tr * 0.65 + 115)), min(255, int(tg * 0.65 + 115)), min(255, int(tb * 0.65 + 115))),
        ).convert("RGB")
        blended = Image.blend(im, colorized, max(0.0, min(1.0, tint_strength)))
        blended = ImageEnhance.Contrast(blended).enhance(1.12)
        im = blended

    out = io.BytesIO()
    im.save(out, format="JPEG", quality=85)
    return out.getvalue()


def draw_clipped_sector_photo(
    c,
    *,
    photo_path: Path | None,
    polygon_pts: list[tuple[float, float]],
    bbox: tuple[float, float, float, float],
    fallback_fill: colors.Color,
    tint_hex: str = "#9A3412",
    tint_strength: float = 0.42,
    border_bevel_color: colors.Color | None = None,
    border_bevel_pts: list[tuple[float, float]] | None = None,
    border_width: float = 6.0,
) -> None:
    """Desenha fotografia sectorial recortada num polígono vectorial ReportLab com máscara tonal."""
    bx, by, bw, bh = bbox
    c.saveState()

    p = c.beginPath()
    for idx, (px, py) in enumerate(polygon_pts):
        if idx == 0:
            p.moveTo(px, py)
        else:
            p.lineTo(px, py)
    p.close()

    # Fundo sólido sempre garantido antes do recorte da foto
    c.setFillColor(fallback_fill)
    c.drawPath(p, stroke=0, fill=1)

    if photo_path is not None and photo_path.exists():
        c.saveState()
        c.clipPath(p, stroke=0, fill=0)
        try:
            raw_bytes = _load_toned_image_bytes(str(photo_path), tint_hex, tint_strength)
            img_reader = ImageReader(io.BytesIO(raw_bytes))
            iw, ih = img_reader.getSize()
            if iw > 0 and ih > 0:
                scale = max(bw / float(iw), bh / float(ih))
                dw = iw * scale
                dh = ih * scale
                dx = bx + (bw - dw) / 2.0
                dy = by + (bh - dh) / 2.0
                c.drawImage(img_reader, dx, dy, width=dw, height=dh, mask="auto")
        except Exception:
            pass
        c.restoreState()

    c.restoreState()

    # Chanfro / filete arquitectónico ao longo do recorte diagonal ou chevron
    if border_bevel_color is not None and border_bevel_pts and len(border_bevel_pts) >= 2:
        c.saveState()
        c.setStrokeColor(border_bevel_color)
        c.setLineWidth(border_width)
        c.setLineJoin(0)  # miter join crisp
        c.setLineCap(2)
        bp = c.beginPath()
        for idx, (px, py) in enumerate(border_bevel_pts):
            if idx == 0:
                bp.moveTo(px, py)
            else:
                bp.lineTo(px, py)
        c.drawPath(bp, stroke=1, fill=0)
        c.restoreState()


def draw_hex_company_emblem(
    c,
    *,
    cx: float,
    cy: float,
    radius: float,
    outer_color: colors.Color,
    inner_color: colors.Color | None = None,
) -> None:
    """Desenha emblema hexagonal corporativo (como nos modelos de capa em anexo)."""
    import math

    def _hex_path(r: float):
        pth = c.beginPath()
        for i in range(6):
            ang = math.radians(60 * i + 30)
            px = cx + r * math.cos(ang)
            py = cy + r * math.sin(ang)
            if i == 0:
                pth.moveTo(px, py)
            else:
                pth.lineTo(px, py)
        pth.close()
        return pth

    c.saveState()
    c.setStrokeColor(outer_color)
    c.setLineWidth(max(2.0, radius * 0.24))
    c.setLineJoin(1)
    c.drawPath(_hex_path(radius), stroke=1, fill=0)
    c.setStrokeColor(inner_color or outer_color)
    c.setLineWidth(max(1.2, radius * 0.14))
    c.drawPath(_hex_path(radius * 0.44), stroke=1, fill=0)
    c.restoreState()


@lru_cache(maxsize=24)
def _load_faded_cover_image_bytes(
    photo_path_str: str,
    top_bg_hex: str = "#EFE6DC",
    tint_hex: str = "#0B2265",
    tint_strength: float = 0.24,
    max_alpha: int = 255,
    fade_top_start: float = 0.14,
    fade_top_end: float = 0.56,
) -> bytes:
    """Funde fotografia sectorial num degradê atmosférico vertical estilo editorial sobre fundo especificado."""
    from PIL import Image, ImageEnhance, ImageOps

    im = Image.open(photo_path_str).convert("RGB")
    w, h = im.size
    if tint_strength > 0.01:
        th = tint_hex.lstrip("#")
        tr, tg, tb = int(th[0:2], 16), int(th[2:4], 16), int(th[4:6], 16)
        gray = ImageOps.grayscale(im)
        duotone = ImageOps.colorize(
            gray,
            black=(max(0, int(tr * 0.20)), max(0, int(tg * 0.20)), max(0, int(tb * 0.20))),
            white=(244, 232, 218),
        ).convert("RGB")
        im = Image.blend(im, duotone, max(0.0, min(1.0, tint_strength)))
        im = ImageEnhance.Contrast(im).enhance(1.16)

    bh = top_bg_hex.lstrip("#")
    br, bg, bb = int(bh[0:2], 16), int(bh[2:4], 16), int(bh[4:6], 16)
    bg_layer = Image.new("RGB", (w, h), (br, bg, bb))

    capped = max(0, min(255, int(max_alpha)))
    f0 = max(0.0, min(0.9, float(fade_top_start)))
    f1 = max(f0 + 0.04, min(1.0, float(fade_top_end)))
    span = max(0.01, f1 - f0)
    alpha_band = Image.new("L", (1, h))
    band_px = []
    for y in range(h):
        frac = y / max(1, h - 1)
        if frac < f0:
            a = 0
        elif frac < f1:
            t = (frac - f0) / span
            t_smooth = t * t * (3.0 - 2.0 * t)
            a = int(round(capped * t_smooth))
        else:
            a = capped
        band_px.append(a)
    alpha_band.putdata(band_px)
    mask = alpha_band.resize((w, h))

    composited = Image.composite(im, bg_layer, mask)
    out = io.BytesIO()
    composited.save(out, format="JPEG", quality=88)
    return out.getvalue()


def draw_faded_cover_photo(
    c,
    *,
    photo_path: Path | None,
    x: float,
    y: float,
    width: float,
    height: float,
    top_bg_hex: str = "#EFE6DC",
    tint_hex: str = "#0B2265",
    tint_strength: float = 0.24,
    max_alpha: int = 255,
    fade_top_start: float = 0.14,
    fade_top_end: float = 0.56,
) -> None:
    """Desenha fotografia sectorial de capa com fusão atmosférica superior limpa."""
    if photo_path is None or not photo_path.exists():
        return
    c.saveState()
    try:
        raw_bytes = _load_faded_cover_image_bytes(
            str(photo_path),
            top_bg_hex=top_bg_hex,
            tint_hex=tint_hex,
            tint_strength=tint_strength,
            max_alpha=max_alpha,
            fade_top_start=fade_top_start,
            fade_top_end=fade_top_end,
        )
        img_reader = ImageReader(io.BytesIO(raw_bytes))
        iw, ih = img_reader.getSize()
        if iw > 0 and ih > 0:
            p = c.beginPath()
            p.rect(x, y, width, height)
            c.clipPath(p, stroke=0, fill=0)
            scale = max(width / float(iw), height / float(ih))
            dw = iw * scale
            dh = ih * scale
            dx = x + (width - dw) / 2.0
            dy = y + (height - dh) / 2.0
            c.drawImage(img_reader, dx, dy, width=dw, height=dh)
    except Exception:
        pass
    c.restoreState()


def draw_segmented_hex_emblem(
    c,
    *,
    cx: float,
    cy: float,
    radius: float,
    navy_color: colors.Color,
    gold_color: colors.Color,
    bg_color: colors.Color | None = None,
) -> None:
    """Desenha emblema hexagonal segmentado em azul-marinho e âmbar-ouro (inspiração BDC Annual Report)."""
    import math

    c.saveState()
    r_outer = radius
    r_inner = radius * 0.50
    bg_c = bg_color or colors.HexColor("#EFE6DC")

    # 6 trapézios facetados alternando Ouro e Azul-Marinho
    for i in range(6):
        a0 = math.radians(60 * i - 30)
        a1 = math.radians(60 * (i + 1) - 30)
        # Pequeno recuo angular para criar costura nítida entre facetas
        pad = math.radians(3.5)
        b0 = a0 + pad
        b1 = a1 - pad
        col = gold_color if i in (1, 2, 4, 5) else navy_color
        # Alternância BDC: topo/base ouro, laterais navy (i=0 direita, i=3 esquerda)
        col = navy_color if i in (0, 3) else gold_color
        pth = c.beginPath()
        pth.moveTo(cx + r_outer * math.cos(b0), cy + r_outer * math.sin(b0))
        pth.lineTo(cx + r_outer * math.cos(b1), cy + r_outer * math.sin(b1))
        pth.lineTo(cx + r_inner * math.cos(b1), cy + r_inner * math.sin(b1))
        pth.lineTo(cx + r_inner * math.cos(b0), cy + r_inner * math.sin(b0))
        pth.close()
        c.setFillColor(col)
        c.drawPath(pth, stroke=0, fill=1)

    # Núcleo interior limpo
    core = c.beginPath()
    for i in range(6):
        ang = math.radians(60 * i - 30)
        px = cx + (r_inner * 0.88) * math.cos(ang)
        py = cy + (r_inner * 0.88) * math.sin(ang)
        if i == 0:
            core.moveTo(px, py)
        else:
            core.lineTo(px, py)
    core.close()
    c.setFillColor(bg_c)
    c.drawPath(core, stroke=0, fill=1)
    c.restoreState()


def decode_branding_image_bytes(raw: Any) -> bytes | None:
    """Converte data-URI/base64 ou caminho local existente em bytes de imagem validados."""
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s:
        return None
    if s.startswith("data:image/"):
        try:
            _, b64_part = s.split(",", 1)
            return base64.b64decode(b64_part)
        except Exception:
            return None
    p = Path(s)
    if p.exists() and p.is_file():
        try:
            return p.read_bytes()
        except OSError:
            return None
    return None


@lru_cache(maxsize=24)
def _load_optimized_image_bytes(path_or_hash_key: str, raw_bytes: bytes | None, max_w: int, quality: int) -> bytes:
    from PIL import Image

    src = io.BytesIO(raw_bytes) if raw_bytes is not None else path_or_hash_key
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w > max_w > 0:
        im = im.resize((max_w, int(round(h * max_w / w))), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    im.save(out, format="JPEG", quality=quality, optimize=True)
    return out.getvalue()


def resolve_cover_photo_source(
    *,
    sector: str | None,
    country: str | None = None,
    province: str | None = None,
    municipality: str | None = None,
    project_name: str | None = None,
    report_kind: str | None = None,
    project_photos: list | None = None,
    branding: dict[str, Any] | None = None,
) -> Path | bytes | None:
    """Resolve imagem HD para capa: upload dedicado > cidade/província/marco > foto do sector."""
    if isinstance(branding, dict):
        b_bytes = decode_branding_image_bytes(branding.get("cover_image") or branding.get("cover_photo"))
        if b_bytes:
            return b_bytes

    for raw in project_photos or []:
        if isinstance(raw, dict):
            k = str(raw.get("kind") or "").strip().lower()
            p = raw.get("path") or raw.get("file_path")
            if k in ("cover", "hero", "sector", "infra") and p and Path(str(p)).exists():
                return Path(str(p))

    for candidate in (municipality, project_name, province, country):
        blob = str(candidate or "").strip().lower()
        if not blob:
            continue
        for tokens, filename in PLACE_PHOTO_BY_TOKEN:
            if any(re.search(rf"(?<!\w){re.escape(tok)}(?!\w)", blob) for tok in tokens):
                cand = PHOTOS_DIR / filename
                if cand.exists():
                    return cand

    return resolve_sector_photo_path(sector, report_kind=report_kind)


def resolve_part_divider_photo_source(
    section_code: str,
    *,
    project_photos: list | None = None,
    branding: dict[str, Any] | None = None,
) -> Path | bytes | None:
    """Resolve ilustração editorial dedicada para os divisores de Parte (I, II, III, IV)."""
    code = (section_code or "").strip().upper()
    if isinstance(branding, dict):
        custom = (
            branding.get(f"divider_{code.lower()}_image")
            or branding.get(f"part_{code.lower()}_image")
        )
        c_bytes = decode_branding_image_bytes(custom)
        if c_bytes:
            return c_bytes

    for raw in project_photos or []:
        if isinstance(raw, dict):
            k = str(raw.get("kind") or "").strip().lower()
            p = raw.get("path") or raw.get("file_path")
            if k in (f"divider_{code.lower()}", f"part_{code.lower()}") and p and Path(str(p)).exists():
                return Path(str(p))

    if isinstance(branding, dict):
        preset_id = branding.get(f"divider_{code.lower()}_preset")
        if preset_id:
            from app.domain.catalog.report_cover_catalog import get_divider_preset

            preset = get_divider_preset(str(preset_id))
            if preset:
                base_dir = (
                    PHOTOS_DIR
                    if preset["source_dir"] == "photos"
                    else (TEXTURES_DIR if preset["source_dir"] == "textures" else DIVIDERS_DIR)
                )
                cand = base_dir / preset["filename"]
                if cand.exists():
                    return cand

    fname = DIVIDER_PHOTO_BY_SECTION.get(code)
    if fname:
        cand = DIVIDERS_DIR / fname
        if cand.exists():
            return cand
    return None


def resolve_cover_logo_bytes(
    *,
    project_photos: list | None = None,
    branding: dict[str, Any] | None = None,
) -> bytes | None:
    """Prioridade de logótipo na capa: Empresa Promotora > Consultoria > None (emblema padrão)."""
    if isinstance(branding, dict):
        for key in ("promoter_logo", "company_logo", "consultancy_logo", "office_logo"):
            raw = decode_branding_image_bytes(branding.get(key))
            if raw:
                return raw

    for target_kinds in (("promoter_logo", "company_logo", "logo"), ("consultancy_logo", "office_logo")):
        for raw in project_photos or []:
            if isinstance(raw, dict):
                k = str(raw.get("kind") or "").strip().lower()
                p = raw.get("path") or raw.get("file_path")
                if k in target_kinds and p and Path(str(p)).exists():
                    try:
                        return Path(str(p)).read_bytes()
                    except OSError:
                        continue
    return None


def draw_header_logo(
    c,
    *,
    logo_bytes: bytes | None,
    x: float,
    y: float,
    max_w: float,
    max_h: float,
) -> bool:
    """Desenha logótipo preservando proporção e fundo transparente; devolve True se desenhado."""
    if not logo_bytes:
        return False
    try:
        from PIL import Image

        im = Image.open(io.BytesIO(logo_bytes))
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        out = io.BytesIO()
        im.save(out, format="PNG")
        img_reader = ImageReader(io.BytesIO(out.getvalue()))
        iw, ih = img_reader.getSize()
        if iw <= 0 or ih <= 0:
            return False
        scale = min(max_w / float(iw), max_h / float(ih))
        dw = iw * scale
        dh = ih * scale
        c.drawImage(img_reader, x, y + (max_h - dh) / 2.0, width=dw, height=dh, mask="auto")
        return True
    except Exception:
        return False


def draw_hd_cover_photo(
    c,
    *,
    source: Path | bytes | None,
    x: float,
    y: float,
    width: float,
    height: float,
    border_color: colors.Color | None = None,
    corner_radius: float = 6.0,
) -> None:
    """Desenha fotografia nítida de alta resolução na capa em moldura arquitectónica limpa."""
    if source is None:
        return
    c.saveState()
    try:
        if isinstance(source, Path):
            if not source.exists():
                c.restoreState()
                return
            img_bytes = _load_optimized_image_bytes(str(source), None, 1050, 80)
        else:
            img_bytes = _load_optimized_image_bytes("mem-cover", source, 1050, 80)
        img_reader = ImageReader(io.BytesIO(img_bytes))
        iw, ih = img_reader.getSize()
        if iw > 0 and ih > 0:
            p = c.beginPath()
            p.roundRect(x, y, width, height, corner_radius)
            c.clipPath(p, stroke=0, fill=0)
            scale = max(width / float(iw), height / float(ih))
            dw = iw * scale
            dh = ih * scale
            dx = x + (width - dw) / 2.0
            dy = y + (height - dh) / 2.0
            c.drawImage(img_reader, dx, dy, width=dw, height=dh)
    except Exception:
        pass
    c.restoreState()

    if border_color is not None:
        c.saveState()
        c.setStrokeColor(border_color)
        c.setLineWidth(0.7)
        c.roundRect(x, y, width, height, corner_radius, stroke=1, fill=0)
        c.restoreState()


@lru_cache(maxsize=24)
def _load_soft_divider_image_bytes(
    photo_path_str: str,
    bg_hex: str = "#FFFFFF",
    fade_top_frac: float = 0.20,
    fade_bottom_frac: float = 0.08,
    fade_side_frac: float = 0.05,
) -> bytes:
    """Funde suavemente as bordas de uma imagem editorial no fundo da página para evitar aspecto de caixa colada."""
    from PIL import Image

    im = Image.open(photo_path_str).convert("RGB")
    w, h = im.size
    if w > 1100:
        nh = int(round(h * 1100 / w))
        im = im.resize((1100, nh), Image.Resampling.LANCZOS)
        w, h = im.size

    bh = bg_hex.lstrip("#")
    bg_rgb = (int(bh[0:2], 16), int(bh[2:4], 16), int(bh[4:6], 16))
    bg_layer = Image.new("RGB", (w, h), bg_rgb)

    y_alpha = Image.new("L", (1, h))
    y_px = []
    for y in range(h):
        yf = y / max(1, h - 1)
        a = 255
        if fade_top_frac > 0 and yf < fade_top_frac:
            t = yf / fade_top_frac
            a = int(round(255 * (t * t * (3.0 - 2.0 * t))))
        elif fade_bottom_frac > 0 and yf > (1.0 - fade_bottom_frac):
            t = (1.0 - yf) / fade_bottom_frac
            a = int(round(255 * (t * t * (3.0 - 2.0 * t))))
        y_px.append(a)
    y_alpha.putdata(y_px)
    mask = y_alpha.resize((w, h))

    if fade_side_frac > 0:
        x_alpha = Image.new("L", (w, 1))
        x_px = []
        for x in range(w):
            xf = x / max(1, w - 1)
            a = 255
            if xf < fade_side_frac:
                t = xf / fade_side_frac
                a = int(round(255 * (t * t * (3.0 - 2.0 * t))))
            elif xf > (1.0 - fade_side_frac):
                t = (1.0 - xf) / fade_side_frac
                a = int(round(255 * (t * t * (3.0 - 2.0 * t))))
            x_px.append(a)
        x_alpha.putdata(x_px)
        from PIL import ImageChops

        mask = ImageChops.multiply(mask, x_alpha.resize((w, h)))

    composited = Image.composite(im, bg_layer, mask)
    out = io.BytesIO()
    composited.save(out, format="JPEG", quality=88, optimize=True)
    return out.getvalue()


def draw_divider_editorial_illustration(
    c,
    *,
    source: Path | bytes | None,
    x: float,
    y: float,
    width: float,
    height: float,
    section_code: str = "",
    caption: str | None = None,
    dark_surface_hex: str | None = None,
    accent_color: colors.Color = colors.HexColor("#2F5D50"),
    muted_color: colors.Color = colors.HexColor("#64748B"),
) -> None:
    """Desenha ilustração editorial integrada ao fundo da página divisora (sem caixas ou bordas duras)."""
    if source is None:
        return
    c.saveState()
    code = (section_code or "").strip().upper()
    try:
        if dark_surface_hex and isinstance(source, Path) and source.exists():
            # Ilustração de página inteira escura (ex.: Rainha Njinga Mbandi em Azul Petróleo #003E5F)
            img_bytes = _load_soft_divider_image_bytes(
                str(source),
                bg_hex=dark_surface_hex,
                fade_top_frac=0.14,
                fade_bottom_frac=0.06,
                fade_side_frac=0.05,
            )
            img_reader = ImageReader(io.BytesIO(img_bytes))
            iw, ih = img_reader.getSize()
            if iw > 0 and ih > 0:
                target_h = height + 0.6 * cm
                scale = min((width * 0.96) / float(iw), target_h / float(ih))
                dw = iw * scale
                dh = ih * scale
                dx = x + (width - dw) * 0.42
                dy = y - 0.95 * cm
                c.drawImage(img_reader, dx, dy, width=dw, height=dh)
                c.restoreState()
                if caption:
                    c.saveState()
                    c.setFillColor(colors.Color(0.82, 0.88, 0.94, alpha=0.82))
                    c.setFont("Helvetica", 6.8)
                    c.drawRightString(x + width - 0.3 * cm, y + 0.05 * cm, caption)
                    c.restoreState()
                return

        if code == "I" and isinstance(source, Path) and source.exists():
            # O Pensador de Angola em gravura sobre branco puro — ancorado na base sem bordas
            img_bytes = _load_optimized_image_bytes(str(source), None, 900, 88)
            img_reader = ImageReader(io.BytesIO(img_bytes))
            iw, ih = img_reader.getSize()
            if iw > 0 and ih > 0:
                scale = min((width * 0.66) / float(iw), (height + 0.9 * cm) / float(ih))
                dw = iw * scale
                dh = ih * scale
                dx = x + (width - dw) * 0.32
                dy = y - 0.35 * cm
                c.drawImage(img_reader, dx, dy, width=dw, height=dh)
                c.restoreState()
                if caption:
                    c.saveState()
                    cap_x = min(x + width - 4.8 * cm, dx + dw + 0.45 * cm)
                    cap_y = dy + dh * 0.62
                    tri = c.beginPath()
                    tri.moveTo(cap_x, cap_y + 11.0)
                    tri.lineTo(cap_x + 5.5, cap_y + 11.0)
                    tri.lineTo(cap_x + 2.75, cap_y + 6.0)
                    tri.close()
                    c.setFillColor(accent_color)
                    c.drawPath(tri, stroke=0, fill=1)
                    c.setFillColor(muted_color)
                    c.setFont("Helvetica-Bold", 8.0)
                    parts = [p.strip() for p in caption.split("·", 1)]
                    c.drawString(cap_x, cap_y - 4.0, parts[0])
                    if len(parts) > 1:
                        c.setFont("Helvetica-Oblique", 7.2)
                        c.drawString(cap_x, cap_y - 15.0, parts[1])
                    c.restoreState()
                return

        # Divisores fotográficos em página clara (Parte III, IV): fusão degradê suave em branco, sem rectângulos duros
        if isinstance(source, Path):
            if not source.exists():
                c.restoreState()
                return
            img_bytes = _load_soft_divider_image_bytes(
                str(source),
                bg_hex="#FFFFFF",
                fade_top_frac=0.18,
                fade_bottom_frac=0.06,
                fade_side_frac=0.04,
            )
        else:
            img_bytes = _load_optimized_image_bytes("mem-div", source, 950, 80)

        img_reader = ImageReader(io.BytesIO(img_bytes))
        iw, ih = img_reader.getSize()
        if iw > 0 and ih > 0:
            cap_h = 14.0 if caption else 0.0
            avail_h = max(height - cap_h, 20.0)
            scale = min(width / float(iw), avail_h / float(ih))
            dw = iw * scale
            dh = ih * scale
            dx = x + (width - dw) / 2.0
            dy = y + cap_h + (avail_h - dh) / 2.0
            c.drawImage(img_reader, dx, dy, width=dw, height=dh)
            c.restoreState()

            if caption:
                c.saveState()
                cx = dx + 0.15 * cm
                cy = y + 2.0
                tri = c.beginPath()
                tri.moveTo(cx, cy + 5.0)
                tri.lineTo(cx + 5.5, cy + 2.5)
                tri.lineTo(cx, cy)
                tri.close()
                c.setFillColor(accent_color)
                c.drawPath(tri, stroke=0, fill=1)
                c.setFillColor(muted_color)
                c.setFont("Helvetica-Oblique", 7.4)
                c.drawString(cx + 9.0, cy + 0.5, caption)
                c.restoreState()
            return
    except Exception:
        pass
    c.restoreState()


# ---------------------------------------------------------------------------
# BANDEIRA DE PAÍS ONDULANTE NO TOPO DA CAPA (ANGOLA, ÁFRICA DO SUL, SADC/ÁFRICA)
# ---------------------------------------------------------------------------

_COUNTRY_FLAG_PALETTES: dict[str, dict[str, Any]] = {
    "MZ": {"kind": "horiz_tri", "bands": ["#007168", "#FFFFFF", "#111827", "#FFFFFF", "#FCE100"], "weights": [0.31, 0.035, 0.31, 0.035, 0.31], "tri": "#D21034"},
    "BW": {"kind": "horiz", "bands": ["#6DA9D2", "#FFFFFF", "#111827", "#FFFFFF", "#6DA9D2"], "weights": [0.375, 0.04, 0.17, 0.04, 0.375]},
    "NA": {"kind": "diag", "tl": "#003580", "br": "#009543", "slash": "#D21034", "edge": "#FFFFFF"},
    "CD": {"kind": "diag", "tl": "#007FFF", "br": "#007FFF", "slash": "#CE1021", "edge": "#F7D618"},
    "TZ": {"kind": "diag", "tl": "#1EB53A", "br": "#00A3DD", "slash": "#111827", "edge": "#FCD116"},
    "ZM": {"kind": "horiz", "bands": ["#198A00", "#198A00", "#DE2010", "#111827", "#EF7D00"], "weights": [0.55, 0.01, 0.14, 0.15, 0.15]},
    "ZW": {"kind": "horiz_tri", "bands": ["#319208", "#FFD200", "#DE2010", "#111827", "#DE2010", "#FFD200", "#319208"], "weights": [1, 1, 1, 1, 1, 1, 1], "tri": "#FFFFFF"},
    "MW": {"kind": "horiz", "bands": ["#111827", "#CE1126", "#339E35"], "weights": [1, 1, 1]},
    "KE": {"kind": "horiz", "bands": ["#111827", "#FFFFFF", "#BB0000", "#FFFFFF", "#006600"], "weights": [0.3, 0.05, 0.3, 0.05, 0.3]},
    "NG": {"kind": "vert", "bands": ["#008751", "#FFFFFF", "#008751"]},
    "GH": {"kind": "horiz", "bands": ["#CF0921", "#FCD20F", "#006B3F"], "weights": [1, 1, 1], "star": "#111827"},
    "CV": {"kind": "horiz", "bands": ["#003893", "#FFFFFF", "#CF2027", "#FFFFFF", "#003893"], "weights": [0.5, 0.08, 0.09, 0.08, 0.25]},
    "SN": {"kind": "vert", "bands": ["#00853F", "#FDEF42", "#E31B23"], "star": "#00853F"},
    "CI": {"kind": "vert", "bands": ["#F77F00", "#FFFFFF", "#009E60"]},
    "CM": {"kind": "vert", "bands": ["#007A5E", "#CE1126", "#FCD116"], "star": "#FCD116"},
    "ET": {"kind": "horiz", "bands": ["#078930", "#FCDD09", "#DA121A"], "weights": [1, 1, 1]},
    "EG": {"kind": "horiz", "bands": ["#CE1126", "#FFFFFF", "#111827"], "weights": [1, 1, 1]},
    "MA": {"kind": "horiz", "bands": ["#C1272D"], "weights": [1], "star": "#006233"},
    "RW": {"kind": "horiz", "bands": ["#20603D", "#FAD201", "#00A1DE"], "weights": [0.25, 0.25, 0.5]},
    "UG": {"kind": "horiz", "bands": ["#111827", "#FCDC04", "#D90000", "#111827", "#FCDC04", "#D90000"], "weights": [1, 1, 1, 1, 1, 1]},
    "GA": {"kind": "horiz", "bands": ["#009E60", "#FCD116", "#3A75C4"], "weights": [1, 1, 1]},
    "MG": {"kind": "vert", "bands": ["#FFFFFF", "#FC3D32", "#007E3A"]},
    "MU": {"kind": "horiz", "bands": ["#EA2839", "#1A206D", "#FFD500", "#00A551"], "weights": [1, 1, 1, 1]},
    "SZ": {"kind": "horiz", "bands": ["#3E5EB9", "#FFD900", "#B10C0C", "#FFD900", "#3E5EB9"], "weights": [0.22, 0.07, 0.42, 0.07, 0.22]},
    "LS": {"kind": "horiz", "bands": ["#00209F", "#FFFFFF", "#009543"], "weights": [0.3, 0.4, 0.3]},
    "SC": {"kind": "diag", "tl": "#003F87", "br": "#007A3D", "slash": "#D62828", "edge": "#FCD856"},
    "KM": {"kind": "horiz_tri", "bands": ["#FFC61E", "#FFFFFF", "#CE1126", "#3A75C4"], "weights": [1, 1, 1, 1], "tri": "#3D8E33"},
}


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    s = hx.lstrip("#")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _render_procedural_waving_flag(code: str, w: int = 760, h: int = 298):
    """Gera bandeira ondulante contra céu azul-claro para qualquer país africano/SADC sem asset fotográfico estático."""
    import numpy as np
    from PIL import Image, ImageDraw

    spec = _COUNTRY_FLAG_PALETTES.get(
        code,
        {"kind": "horiz", "bands": ["#006B3F", "#FCD116", "#CE1126"], "weights": [1, 1, 1]},
    )

    # Desenha textura plana oficial (fw x fh)
    fw, fh = 520, 320
    flat = Image.new("RGB", (fw, fh), (255, 255, 255))
    draw = ImageDraw.Draw(flat)
    kind = spec.get("kind", "horiz")

    if kind in ("horiz", "horiz_tri"):
        bands = spec["bands"]
        weights = spec.get("weights", [1] * len(bands))
        tot = float(sum(weights))
        y_acc = 0.0
        for b_hex, wt in zip(bands, weights):
            y0 = int(round(y_acc * fh / tot))
            y_acc += wt
            y1 = int(round(y_acc * fh / tot))
            draw.rectangle([0, y0, fw, y1], fill=_hex_to_rgb(b_hex))
        if kind == "horiz_tri" and spec.get("tri"):
            draw.polygon([(0, 0), (int(fw * 0.44), fh // 2), (0, fh)], fill=_hex_to_rgb(spec["tri"]))
    elif kind == "vert":
        bands = spec["bands"]
        n = len(bands)
        for idx, b_hex in enumerate(bands):
            x0 = int(round(idx * fw / n))
            x1 = int(round((idx + 1) * fw / n))
            draw.rectangle([x0, 0, x1, fh], fill=_hex_to_rgb(b_hex))
    elif kind == "diag":
        draw.polygon([(0, 0), (fw, 0), (0, fh)], fill=_hex_to_rgb(spec["tl"]))
        draw.polygon([(fw, 0), (fw, fh), (0, fh)], fill=_hex_to_rgb(spec["br"]))
        draw.line([(0, fh), (fw, 0)], fill=_hex_to_rgb(spec["edge"]), width=78)
        draw.line([(0, fh), (fw, 0)], fill=_hex_to_rgb(spec["slash"]), width=54)

    if spec.get("star"):
        cx, cy, r_out, r_in = fw // 2, fh // 2, 34, 13
        import math
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            r = r_out if k % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, fill=_hex_to_rgb(spec["star"]))

    flat_arr = np.asarray(flat, dtype=np.float32)

    # Céu azul pálido -> branco (igual às imagens de capa de Angola / África do Sul)
    yy, xx = np.mgrid[0:h, 0:w]
    sky_t = np.clip(yy / max(1, h - 1), 0.0, 1.0)
    sky_r = (206 + (248 - 206) * sky_t)[..., None]
    sky_g = (224 + (251 - 224) * sky_t)[..., None]
    sky_b = (242 + (254 - 242) * sky_t)[..., None]
    canvas_arr = np.concatenate([sky_r, sky_g, sky_b], axis=2)

    # Mapeamento ondulante 3D para canto superior esquerdo (aprox. 64% da largura)
    u = xx / float(fw * 0.92)
    wave_y = 14.0 * np.sin(xx / 62.0) + 6.0 * np.cos(xx / 31.0)
    tilt_y = -0.14 * xx
    v = (yy - wave_y - tilt_y + 18.0) / float(fh * 0.84)

    right_edge = 0.98 + 0.04 * np.sin(yy / 42.0)
    inside = (u >= 0.0) & (u <= right_edge) & (v >= 0.0) & (v <= 0.96)

    sx = np.clip((u * (fw - 1)).astype(np.int32), 0, fw - 1)
    sy = np.clip((v * (fh - 1)).astype(np.int32), 0, fh - 1)
    sampled = flat_arr[sy, sx]

    # Sombreado das dobras do tecido
    shade = (0.90 + 0.14 * np.cos(xx / 62.0 - 0.5) - 0.06 * np.sin(xx / 31.0))[..., None]
    lit = np.clip(sampled * np.clip(shade, 0.72, 1.12), 0.0, 255.0)

    canvas_arr[inside] = lit[inside]
    return Image.fromarray(canvas_arr.astype(np.uint8), mode="RGB")


@lru_cache(maxsize=32)
def _load_waving_flag_corner_bytes(country_code: str, bg_hex: str = "#FFFFFF") -> bytes:
    """Carrega ou renderiza bandeira ondulante com fusão suave à direita e na base para a cor de fundo da capa."""
    import numpy as np
    from PIL import Image

    code = (country_code or "AO").strip().upper()
    if len(code) > 2:
        alias = {
            "ANGOLA": "AO",
            "SOUTH AFRICA": "ZA",
            "AFRICA DO SUL": "ZA",
            "ÁFRICA DO SUL": "ZA",
            "MOZAMBIQUE": "MZ",
            "MOÇAMBIQUE": "MZ",
            "EGYPT": "EG",
            "EGIPTO": "EG",
            "ZIMBABWE": "ZW",
            "ZIMBABUÉ": "ZW",
        }
        code = alias.get(code, code[:2])

    photo_cand = FLAGS_DIR / f"flag_{code.lower()}.jpg"
    if photo_cand.exists():
        im = Image.open(photo_cand).convert("RGB")
    else:
        im = _render_procedural_waving_flag(code)

    arr = np.asarray(im, dtype=np.float32)
    h, w, _ = arr.shape
    bh = bg_hex.lstrip("#")
    bg_rgb = np.array([int(bh[0:2], 16), int(bh[2:4], 16), int(bh[4:6], 16)], dtype=np.float32)

    # Máscara suave na base (bottom 26%) e na margem direita (right 34%) para deixar o bloco da marca nítido
    y_frac = np.linspace(0.0, 1.0, h)[:, None]
    x_frac = np.linspace(0.0, 1.0, w)[None, :]

    t_y = np.clip((y_frac - 0.72) / 0.26, 0.0, 1.0)
    a_y = 1.0 - (t_y * t_y * (3.0 - 2.0 * t_y))

    t_x = np.clip((x_frac - 0.58) / 0.36, 0.0, 1.0)
    a_x = 1.0 - (t_x * t_x * (3.0 - 2.0 * t_x))

    alpha = (a_y * a_x)[..., None]
    blended = arr * alpha + bg_rgb[None, None, :] * (1.0 - alpha)
    out_im = Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), mode="RGB")
    out = io.BytesIO()
    out_im.save(out, format="JPEG", quality=90)
    return out.getvalue()


def draw_cover_country_flag(
    c,
    *,
    country: str | None,
    x: float,
    y: float,
    width: float,
    height: float,
    bg_hex: str = "#FFFFFF",
) -> None:
    """Desenha bandeira ondulante do país do projecto no canto superior esquerdo com fusão limpa."""
    c.saveState()
    try:
        raw_bytes = _load_waving_flag_corner_bytes(str(country or "AO"), bg_hex=bg_hex)
        img_reader = ImageReader(io.BytesIO(raw_bytes))
        iw, ih = img_reader.getSize()
        if iw > 0 and ih > 0:
            p = c.beginPath()
            p.rect(x, y, width, height)
            c.clipPath(p, stroke=0, fill=0)
            scale = max(width / float(iw), height / float(ih))
            dw = iw * scale
            dh = ih * scale
            c.drawImage(img_reader, x, y + height - dh, width=dw, height=dh)
    except Exception:
        pass
    c.restoreState()


def _normalize_country_iso(country: str | None) -> str:
    code = (country or "AO").strip().upper()
    if len(code) > 2:
        alias = {
            "ANGOLA": "AO",
            "SOUTH AFRICA": "ZA",
            "AFRICA DO SUL": "ZA",
            "ÁFRICA DO SUL": "ZA",
            "MOZAMBIQUE": "MZ",
            "MOÇAMBIQUE": "MZ",
            "BOTSWANA": "BW",
            "NAMIBIA": "NA",
            "NAMÍBIA": "NA",
            "ZAMBIA": "ZM",
            "ZÂMBIA": "ZM",
            "ZIMBABWE": "ZW",
            "ZIMBABUÉ": "ZW",
            "RWANDA": "RW",
            "RUANDA": "RW",
            "KENYA": "KE",
            "QUENIA": "KE",
            "QUÉNIA": "KE",
            "NIGERIA": "NG",
            "NIGÉRIA": "NG",
            "EGYPT": "EG",
            "EGIPTO": "EG",
        }
        code = alias.get(code, code[:2])
    return code


def _draw_flat_country_flag(code: str, fw: int = 800, fh: int = 560):
    """Desenha bandeira plana de alta resolução com emblemas nacionais fidedignos."""
    import math
    from PIL import Image, ImageDraw

    flat = Image.new("RGB", (fw, fh), (255, 255, 255))
    draw = ImageDraw.Draw(flat)

    if code == "AO":
        draw.rectangle([0, 0, fw, fh // 2], fill=_hex_to_rgb("#CC092F"))
        draw.rectangle([0, fh // 2, fw, fh], fill=_hex_to_rgb("#111111"))
        cx, cy = int(fw * 0.50), int(fh * 0.50)
        gold = _hex_to_rgb("#F7C927")
        r_out, r_in = int(fh * 0.24), int(fh * 0.175)
        draw.arc([cx - r_out, cy - r_out, cx + r_out, cy + r_out], start=-85, end=125, fill=gold, width=22)
        for deg in range(-75, 120, 20):
            rad = math.radians(deg)
            x1, y1 = cx + (r_out - 2) * math.cos(rad), cy + (r_out - 2) * math.sin(rad)
            x2, y2 = cx + (r_out + 18) * math.cos(rad), cy + (r_out + 18) * math.sin(rad)
            draw.line([(x1, y1), (x2, y2)], fill=gold, width=18)
        draw.polygon(
            [(cx - 95, cy - 30), (cx + 125, cy + 125), (cx + 100, cy + 145), (cx - 110, cy - 10)],
            fill=gold,
        )
        # Estrela de 5 pontas
        sx, sy = cx - 42, cy - 58
        pts = [
            (sx + (34 if k % 2 == 0 else 13) * math.cos(-math.pi / 2 + k * math.pi / 5),
             sy + (34 if k % 2 == 0 else 13) * math.sin(-math.pi / 2 + k * math.pi / 5))
            for k in range(10)
        ]
        draw.polygon(pts, fill=gold)
        return flat

    if code == "ZA":
        draw.rectangle([0, 0, fw, int(fh * 0.40)], fill=_hex_to_rgb("#DE3831"))
        draw.rectangle([0, int(fh * 0.60), fw, fh], fill=_hex_to_rgb("#002395"))
        # Fimbriação branca do Y
        draw.polygon([(0, 0), (int(fw * 0.42), fh // 2), (0, fh)], fill=(255, 255, 255))
        draw.rectangle([int(fw * 0.36), int(fh * 0.36), fw, int(fh * 0.64)], fill=(255, 255, 255))
        # Y verde
        draw.polygon([(0, int(fh * 0.08)), (int(fw * 0.38), fh // 2), (0, int(fh * 0.92))], fill=_hex_to_rgb("#007A4D"))
        draw.rectangle([int(fw * 0.35), int(fh * 0.41), fw, int(fh * 0.59)], fill=_hex_to_rgb("#007A4D"))
        # Ouro e triângulo preto
        draw.polygon([(0, int(fh * 0.14)), (int(fw * 0.30), fh // 2), (0, int(fh * 0.86))], fill=_hex_to_rgb("#FFB612"))
        draw.polygon([(0, int(fh * 0.21)), (int(fw * 0.24), fh // 2), (0, int(fh * 0.79))], fill=_hex_to_rgb("#111111"))
        return flat

    if code == "KE":
        for y0, y1, hx in ((0, 0.30, "#111111"), (0.30, 0.35, "#FFFFFF"), (0.35, 0.65, "#BB0000"), (0.65, 0.70, "#FFFFFF"), (0.70, 1.0, "#006600")):
            draw.rectangle([0, int(fh * y0), fw, int(fh * y1)], fill=_hex_to_rgb(hx))
        cx, cy = fw // 2, fh // 2
        draw.line([(cx - 95, cy + 125), (cx + 95, cy - 125)], fill=(255, 255, 255), width=12)
        draw.line([(cx + 95, cy + 125), (cx - 95, cy - 125)], fill=(255, 255, 255), width=12)
        draw.ellipse([cx - 64, cy - 115, cx + 64, cy + 115], fill=_hex_to_rgb("#BB0000"), outline=(255, 255, 255), width=5)
        draw.ellipse([cx - 38, cy - 82, cx + 38, cy + 82], fill=_hex_to_rgb("#111111"))
        draw.ellipse([cx - 12, cy - 22, cx + 12, cy + 22], fill=(255, 255, 255))
        return flat

    if code == "NA":
        draw.polygon([(0, 0), (fw, 0), (0, fh)], fill=_hex_to_rgb("#003580"))
        draw.polygon([(fw, 0), (fw, fh), (0, fh)], fill=_hex_to_rgb("#009543"))
        draw.line([(0, fh), (fw, 0)], fill=(255, 255, 255), width=156)
        draw.line([(0, fh), (fw, 0)], fill=_hex_to_rgb("#D21034"), width=116)
        sx, sy = int(fw * 0.20), int(fh * 0.24)
        sun_c = _hex_to_rgb("#FFCE00")
        for k in range(12):
            ang = k * (2 * math.pi / 12)
            p1 = (sx + 66 * math.cos(ang), sy + 66 * math.sin(ang))
            p2 = (sx + 38 * math.cos(ang - 0.16), sy + 38 * math.sin(ang - 0.16))
            p3 = (sx + 38 * math.cos(ang + 0.16), sy + 38 * math.sin(ang + 0.16))
            draw.polygon([p1, p2, p3], fill=sun_c)
        draw.ellipse([sx - 34, sy - 34, sx + 34, sy + 34], fill=sun_c, outline=_hex_to_rgb("#003580"), width=5)
        return flat

    if code == "RW":
        draw.rectangle([0, 0, fw, int(fh * 0.50)], fill=_hex_to_rgb("#00A1DE"))
        draw.rectangle([0, int(fh * 0.50), fw, int(fh * 0.75)], fill=_hex_to_rgb("#FAD201"))
        draw.rectangle([0, int(fh * 0.75), fw, fh], fill=_hex_to_rgb("#20603D"))
        sx, sy = int(fw * 0.79), int(fh * 0.23)
        sun_c = _hex_to_rgb("#E5BE01")
        for k in range(24):
            ang = k * (2 * math.pi / 24)
            p1 = (sx + 74 * math.cos(ang), sy + 74 * math.sin(ang))
            p2 = (sx + 30 * math.cos(ang - 0.08), sy + 30 * math.sin(ang - 0.08))
            p3 = (sx + 30 * math.cos(ang + 0.08), sy + 30 * math.sin(ang + 0.08))
            draw.polygon([p1, p2, p3], fill=sun_c)
        draw.ellipse([sx - 28, sy - 28, sx + 28, sy + 28], fill=sun_c, outline=_hex_to_rgb("#00A1DE"), width=4)
        return flat

    if code == "ZM":
        draw.rectangle([0, 0, fw, fh], fill=_hex_to_rgb("#198A00"))
        bx0 = int(fw * 0.65)
        bw = (fw - bx0) // 3
        for idx, hx in enumerate(("#DE2010", "#111111", "#EF7D00")):
            draw.rectangle([bx0 + idx * bw, int(fh * 0.38), bx0 + (idx + 1) * bw + 2, fh], fill=_hex_to_rgb(hx))
        ex, ey = bx0 + int((fw - bx0) * 0.5), int(fh * 0.24)
        eagle = _hex_to_rgb("#EF7D00")
        draw.polygon([(ex - 78, ey - 18), (ex, ey + 14), (ex + 78, ey - 24), (ex + 22, ey + 28), (ex - 22, ey + 28)], fill=eagle)
        draw.ellipse([ex - 16, ey - 6, ex + 16, ey + 34], fill=eagle)
        return flat

    spec = _COUNTRY_FLAG_PALETTES.get(
        code,
        {"kind": "horiz", "bands": ["#006B3F", "#FCD116", "#CE1126"], "weights": [1, 1, 1]},
    )
    kind = spec.get("kind", "horiz")
    if kind in ("horiz", "horiz_tri"):
        bands = spec["bands"]
        weights = spec.get("weights", [1] * len(bands))
        tot = float(sum(weights))
        y_acc = 0.0
        for b_hex, wt in zip(bands, weights):
            y0 = int(round(y_acc * fh / tot))
            y_acc += wt
            y1 = int(round(y_acc * fh / tot))
            draw.rectangle([0, y0, fw, y1], fill=_hex_to_rgb(b_hex))
        if kind == "horiz_tri" and spec.get("tri"):
            draw.polygon([(0, 0), (int(fw * 0.44), fh // 2), (0, fh)], fill=_hex_to_rgb(spec["tri"]))
        if code == "MZ":
            sx, sy = int(fw * 0.16), fh // 2
            pts = [
                (sx + (48 if k % 2 == 0 else 19) * math.cos(-math.pi / 2 + k * math.pi / 5),
                 sy + (48 if k % 2 == 0 else 19) * math.sin(-math.pi / 2 + k * math.pi / 5))
                for k in range(10)
            ]
            draw.polygon(pts, fill=_hex_to_rgb("#FCE100"))
            draw.rectangle([sx - 22, sy - 10, sx + 22, sy + 18], fill=(255, 255, 255))
        elif code == "ZW":
            sx, sy = int(fw * 0.16), fh // 2
            pts = [
                (sx + (50 if k % 2 == 0 else 20) * math.cos(-math.pi / 2 + k * math.pi / 5),
                 sy + (50 if k % 2 == 0 else 20) * math.sin(-math.pi / 2 + k * math.pi / 5))
                for k in range(10)
            ]
            draw.polygon(pts, fill=_hex_to_rgb("#DE2010"))
            draw.polygon([(sx - 20, sy + 28), (sx - 8, sy - 22), (sx + 18, sy - 4), (sx + 14, sy + 28)], fill=_hex_to_rgb("#FFD200"))
    elif kind == "vert":
        bands = spec["bands"]
        n = len(bands)
        for idx, b_hex in enumerate(bands):
            draw.rectangle([int(round(idx * fw / n)), 0, int(round((idx + 1) * fw / n)), fh], fill=_hex_to_rgb(b_hex))
    elif kind == "diag":
        draw.polygon([(0, 0), (fw, 0), (0, fh)], fill=_hex_to_rgb(spec["tl"]))
        draw.polygon([(fw, 0), (fw, fh), (0, fh)], fill=_hex_to_rgb(spec["br"]))
        draw.line([(0, fh), (fw, 0)], fill=_hex_to_rgb(spec["edge"]), width=110)
        draw.line([(0, fh), (fw, 0)], fill=_hex_to_rgb(spec["slash"]), width=76)

    if spec.get("star"):
        cx, cy = fw // 2, fh // 2
        pts = [
            (cx + (46 if k % 2 == 0 else 18) * math.cos(-math.pi / 2 + k * math.pi / 5),
             cy + (46 if k % 2 == 0 else 18) * math.sin(-math.pi / 2 + k * math.pi / 5))
            for k in range(10)
        ]
        draw.polygon(pts, fill=_hex_to_rgb(spec["star"]))
    return flat


@lru_cache(maxsize=48)
def _load_full_bleed_cover_backdrop_bytes(country: str, cover_model: str) -> bytes:
    """Compõe tela de capa em alta resolução por país e modelo (Standard ou Premium)."""
    import numpy as np
    from PIL import Image

    code = _normalize_country_iso(country)
    model = (cover_model or "sector_flag_white").strip().lower()
    W, H = 800, 1080

    flat = _draw_flat_country_flag(code, fw=W, fh=H)
    flat_arr = np.asarray(flat, dtype=np.float32)

    # Dobras realistas de tecido ondulante sobre a página
    yy, xx = np.mgrid[0:H, 0:W]
    disp_x = np.clip((xx + 12.0 * np.sin(yy / 95.0)).astype(np.int32), 0, W - 1)
    disp_y = np.clip((yy + 18.0 * np.sin(xx / 110.0) + 7.0 * np.cos(yy / 85.0)).astype(np.int32), 0, H - 1)
    waved = flat_arr[disp_y, disp_x]
    fold_light = (0.86 + 0.16 * np.sin(xx / 105.0 - yy / 210.0) + 0.08 * np.cos(xx / 48.0))[..., None]
    waved = np.clip(waved * np.clip(fold_light, 0.62, 1.12), 0.0, 255.0)

    y_frac = yy / float(max(1, H - 1))

    if model == "navy_duotone_editorial":
        # Duotónico Azul-Marinho Real sobre bandeira do país + textura candlestick subtil
        lum = (0.299 * waved[..., 0] + 0.587 * waved[..., 1] + 0.114 * waved[..., 2]) / 255.0
        navy_dark = np.array([10.0, 28.0, 74.0], dtype=np.float32)
        navy_mid = np.array([34.0, 82.0, 148.0], dtype=np.float32)
        duo = navy_dark[None, None, :] * (1.0 - 0.55 * lum[..., None]) + navy_mid[None, None, :] * (0.55 * lum[..., None])
        # Sobrepõe textura financeira subtil na metade inferior
        ov_path = TEXTURES_DIR / "financial_candlestick_overlay.jpg"
        if ov_path.exists():
            ov = Image.open(ov_path).convert("RGB").resize((W, 560), Image.Resampling.LANCZOS)
            ov_arr = np.asarray(ov, dtype=np.float32)
            ov_lum = (0.3 * ov_arr[..., 0] + 0.55 * ov_arr[..., 1] + 0.15 * ov_arr[..., 2]) / 255.0
            blend_y = np.clip((np.linspace(0, 1, 560)[:, None] - 0.05) / 0.35, 0.0, 1.0) * 0.45
            duo[H - 560 :, :, :] = duo[H - 560 :, :, :] + (ov_lum * blend_y)[..., None] * 95.0
        out_arr = np.clip(duo, 0, 255).astype(np.uint8)
    elif model in ("candlestick_flag_premium", "sovereign_heritage_premium"):
        # Scrim escuro gradual para leitura perfeita de títulos brancos + gráfico financeiro inferior
        scrim = (0.34 + 0.44 * np.clip(y_frac, 0.0, 1.0))[..., None]
        dark_base = waved * (1.0 - scrim) + np.array([14.0, 12.0, 10.0], dtype=np.float32) * scrim

        ov_name = (
            "sona_candlestick_overlay.jpg"
            if model == "sovereign_heritage_premium"
            else "financial_candlestick_overlay.jpg"
        )
        ov_path = TEXTURES_DIR / ov_name
        if ov_path.exists():
            ov_h = 520
            ov = Image.open(ov_path).convert("RGB").resize((W, ov_h), Image.Resampling.LANCZOS)
            ov_arr = np.asarray(ov, dtype=np.float32)
            mask_y = np.clip(np.linspace(0.0, 1.0, ov_h)[:, None] / 0.32, 0.0, 1.0)[..., None] * 0.78
            # Soma aditiva controlada das linhas douradas/vermelhas sobre o fundo escuro
            bot_region = dark_base[H - ov_h :, :, :]
            mixed = bot_region * (1.0 - mask_y * 0.55) + ov_arr * (mask_y * 0.85)
            dark_base[H - ov_h :, :, :] = np.clip(mixed, 0, 255)

        if model == "sovereign_heritage_premium":
            border_path = TEXTURES_DIR / "african_woven_border.jpg"
            if border_path.exists():
                bw = 46
                b_im = Image.open(border_path).convert("RGB").resize((bw, H), Image.Resampling.LANCZOS)
                dark_base[:, :bw, :] = np.asarray(b_im, dtype=np.float32)

        out_arr = np.clip(dark_base, 0, 255).astype(np.uint8)
    elif model == "sovereign_map_executive_premium":
        master_path = COVERS_DIR / "angola_sovereign_map_cover.jpg"
        if code == "AO" and master_path.exists():
            master = Image.open(master_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
            arr = np.asarray(master, dtype=np.float32)
            # Véu escuro sutil apenas na zona de leitura do título dinâmico (mantém mapa ouro e gráficos intactos)
            y_band = np.exp(-((y_frac - 0.56) ** 2) / (2.0 * (0.14 ** 2)))
            x_band = np.clip(1.0 - (xx / float(W) - 0.62) / 0.28, 0.0, 1.0)
            read_veil = (0.28 * y_band * x_band)[..., None]
            arr = arr * (1.0 - read_veil) + np.array([8.0, 28.0, 58.0], dtype=np.float32) * read_veil
            out_arr = np.clip(arr, 0, 255).astype(np.uint8)
        else:
            # Versão adaptada fiel ao layout azul-marinho para os demais 28 países africanos
            base = np.zeros((H, W, 3), dtype=np.float32)
            base[:, :] = np.array([11.0, 44.0, 82.0], dtype=np.float32)
            grad = (1.0 - 0.25 * y_frac)[..., None]
            base = base * grad
            if master_path.exists():
                m_im = Image.open(master_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
                m_arr = np.asarray(m_im, dtype=np.float32)
                # Preserva coluna geométrica esquerda do acervo
                base[:, :170, :] = m_arr[:, :170, :]
            ov_path = TEXTURES_DIR / "financial_candlestick_overlay.jpg"
            if ov_path.exists():
                ov_h = 500
                ov = Image.open(ov_path).convert("RGB").resize((W, ov_h), Image.Resampling.LANCZOS)
                ov_arr = np.asarray(ov, dtype=np.float32)
                mask_y = np.clip(np.linspace(0.0, 1.0, ov_h)[:, None] / 0.35, 0.0, 1.0)[..., None] * 0.72
                base[H - ov_h :, :, :] = np.clip(
                    base[H - ov_h :, :, :] * (1.0 - mask_y * 0.45) + ov_arr * (mask_y * 0.8),
                    0,
                    255,
                )
            # Faixa diagonal na base com a bandeira do país do estudo
            flag_mask = (yy > (H * 0.96 - (xx - W * 0.18) * 0.22)) & (xx > W * 0.16) & (xx < W * 0.62)
            base[flag_mask] = waved[flag_mask]
            out_arr = np.clip(base, 0, 255).astype(np.uint8)
    else:
        out_arr = np.clip(waved, 0, 255).astype(np.uint8)

    out_im = Image.fromarray(out_arr, mode="RGB")
    buf = io.BytesIO()
    out_im.save(buf, format="JPEG", quality=88, optimize=True)
    return buf.getvalue()


def draw_full_bleed_cover_backdrop(
    c,
    *,
    country: str | None,
    cover_model: str,
    x: float,
    y: float,
    width: float,
    height: float,
) -> None:
    """Desenha capa completa (Navy Duotone / Candlestick Flag / Sovereign Heritage) sem texto fixo."""
    c.saveState()
    try:
        raw_bytes = _load_full_bleed_cover_backdrop_bytes(_normalize_country_iso(country), cover_model)
        img_reader = ImageReader(io.BytesIO(raw_bytes))
        c.drawImage(img_reader, x, y, width=width, height=height)
    except Exception:
        pass
    c.restoreState()
