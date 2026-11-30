"""Registo centralizado de fotografias editoriais sectoriais africanas e máscaras geométricas de capa."""

from __future__ import annotations

from functools import lru_cache
import io
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader

PHOTOS_DIR = Path(__file__).resolve().parent / "assets" / "photos"

# Mapeamento exaustivo dos 21 sectores do ProjectSector para fotografias dedicadas
SECTOR_PHOTO_FILE: dict[str, str] = {
    "agriculture": "sector_agriculture.jpg",
    "livestock": "sector_agriculture.jpg",
    "fisheries": "sector_agriculture.jpg",
    "agroindustry": "sector_industry.jpg",
    "manufacturing": "sector_industry.jpg",
    "energy": "sector_energy.jpg",
    "mining": "sector_mining.jpg",
    "ports_maritime": "sector_ports.jpg",
    "water_sanitation": "sector_ports.jpg",
    "airports": "sector_aviation.jpg",
    "transport": "sector_aviation.jpg",
    "construction": "sector_infrastructure.jpg",
    "roads_bridges": "sector_infrastructure.jpg",
    "real_estate": "sector_infrastructure.jpg",
    "education": "sector_education.jpg",
    "health": "sector_health.jpg",
    "tourism": "sector_tourism.jpg",
    "technology": "sector_technology.jpg",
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
