"""Sistema centralizado de temas e primitivas editoriais para relatórios PDF (ReportLab)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph as _RLParagraph, Table, TableStyle

_RE_BARE_AMP = re.compile(r"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[0-9a-fA-F]+;)")
_RE_SAFE_RL_TAG = re.compile(
    r"</?(?:b|i|u|strong|em|br\s*/?|font(?:\s+[^<>]*)?|para(?:\s+[^<>]*)?|sub|super|sup|strike|link(?:\s+[^<>]*)?|a(?:\s+[^<>]*)?|img(?:\s+[^<>]*)?)/?>",
    re.IGNORECASE,
)


def escape_xml_amps(text: object) -> str:
    """Escapa '&', '<' e '>' soltos ou tags inválidas no ReportLab, preservando markup seguro."""
    raw = str(text if text is not None else "")
    parts: list[str] = []
    pos = 0
    for m in _RE_SAFE_RL_TAG.finditer(raw):
        plain = raw[pos : m.start()]
        if plain:
            parts.append(
                _RE_BARE_AMP.sub("&amp;", plain).replace("<", "&lt;").replace(">", "&gt;")
            )
        parts.append(_RE_BARE_AMP.sub("&amp;", m.group(0)))
        pos = m.end()
    tail = raw[pos:]
    if tail:
        parts.append(
            _RE_BARE_AMP.sub("&amp;", tail).replace("<", "&lt;").replace(">", "&gt;")
        )
    return "".join(parts)


class Paragraph(_RLParagraph):
    """Wrapper seguro que escapa '&', '<' e '>' inválidos para evitar erros XML no ReportLab."""

    def __init__(self, text: object, style: ParagraphStyle | None = None, *args, **kwargs) -> None:
        super().__init__(escape_xml_amps(text), style, *args, **kwargs)


@dataclass(frozen=True)
class ReportTheme:
    """Identidade visual completa aplicada aos relatórios PDF e gráficos."""

    key: str
    name_pt: str
    name_en: str
    cover_layout: str  # "split_right" | "hero_banner" | "swiss_minimal" | "split_left"
    font_heading: str
    font_body: str
    primary_hex: str
    primary_dark_hex: str
    accent_hex: str
    accent_secondary_hex: str
    bg_page_hex: str
    bg_card_hex: str
    row_alt_hex: str
    text_dark_hex: str
    text_muted_hex: str
    border_hex: str
    border_light_hex: str
    soft_positive_hex: str
    soft_warning_hex: str
    soft_danger_hex: str
    danger_hex: str
    margin_bar_pt: float
    open_table_grid: bool  # True no Minimalista (apenas linhas horizontais)

    @property
    def primary(self) -> colors.Color:
        return colors.HexColor(self.primary_hex)

    @property
    def primary_dark(self) -> colors.Color:
        return colors.HexColor(self.primary_dark_hex)

    @property
    def accent(self) -> colors.Color:
        return colors.HexColor(self.accent_hex)

    @property
    def accent_secondary(self) -> colors.Color:
        return colors.HexColor(self.accent_secondary_hex)

    @property
    def bg_page(self) -> colors.Color:
        return colors.HexColor(self.bg_page_hex)

    @property
    def bg_card(self) -> colors.Color:
        return colors.HexColor(self.bg_card_hex)

    @property
    def row_alt(self) -> colors.Color:
        return colors.HexColor(self.row_alt_hex)

    @property
    def text_dark(self) -> colors.Color:
        return colors.HexColor(self.text_dark_hex)

    @property
    def text_muted(self) -> colors.Color:
        return colors.HexColor(self.text_muted_hex)

    @property
    def border(self) -> colors.Color:
        return colors.HexColor(self.border_hex)

    @property
    def border_light(self) -> colors.Color:
        return colors.HexColor(self.border_light_hex)

    @property
    def soft_positive(self) -> colors.Color:
        return colors.HexColor(self.soft_positive_hex)

    @property
    def soft_warning(self) -> colors.Color:
        return colors.HexColor(self.soft_warning_hex)

    @property
    def soft_danger(self) -> colors.Color:
        return colors.HexColor(self.soft_danger_hex)

    @property
    def danger(self) -> colors.Color:
        return colors.HexColor(self.danger_hex)

    @property
    def chart_palette(self) -> list[colors.Color]:
        return [
            self.primary,
            self.accent,
            self.accent_secondary,
            self.primary_dark,
            self.text_muted,
            colors.HexColor("#64748B"),
        ]


CLASSIC_THEME = ReportTheme(
    key="classic",
    name_pt="Clássico Editorial (Terracota & Marfim)",
    name_en="Editorial Classic (Terracotta & Ivory)",
    cover_layout="split_right",
    font_heading="Times-Bold",
    font_body="Helvetica",
    primary_hex="#4D2011",
    primary_dark_hex="#2D160D",
    accent_hex="#9A3412",
    accent_secondary_hex="#2F6B3B",
    bg_page_hex="#FAF7F2",
    bg_card_hex="#F5EFE6",
    row_alt_hex="#FBF8F3",
    text_dark_hex="#1F1612",
    text_muted_hex="#6B5B53",
    border_hex="#CBB8A6",
    border_light_hex="#E6DDD3",
    soft_positive_hex="#E9F3EB",
    soft_warning_hex="#FEF3C7",
    soft_danger_hex="#FEE2E2",
    danger_hex="#B91C1C",
    margin_bar_pt=6.0,
    open_table_grid=False,
)

MODERN_THEME = ReportTheme(
    key="modern",
    name_pt="Moderno Executivo (Azul Noite & Esmeralda)",
    name_en="Modern Executive (Midnight Navy & Emerald)",
    cover_layout="hero_banner",
    font_heading="Helvetica-Bold",
    font_body="Helvetica",
    primary_hex="#0A2540",
    primary_dark_hex="#0F2942",
    accent_hex="#0D9488",
    accent_secondary_hex="#C5A572",
    bg_page_hex="#FFFFFF",
    bg_card_hex="#F8FAFC",
    row_alt_hex="#F8FAFC",
    text_dark_hex="#1E293B",
    text_muted_hex="#64748B",
    border_hex="#CBD5E1",
    border_light_hex="#E2E8F0",
    soft_positive_hex="#F0FDF4",
    soft_warning_hex="#FEF3C7",
    soft_danger_hex="#FEE2E2",
    danger_hex="#DC2626",
    margin_bar_pt=4.0,
    open_table_grid=False,
)

MINIMAL_THEME = ReportTheme(
    key="minimal",
    name_pt="Minimalista Suíço (Carvão & Papel Puro)",
    name_en="Swiss Minimalist (Charcoal & Pure Paper)",
    cover_layout="swiss_minimal",
    font_heading="Helvetica-Bold",
    font_body="Helvetica",
    primary_hex="#18181B",
    primary_dark_hex="#27272A",
    accent_hex="#0F766E",
    accent_secondary_hex="#71717A",
    bg_page_hex="#FFFFFF",
    bg_card_hex="#FAFAFA",
    row_alt_hex="#FAFAFA",
    text_dark_hex="#18181B",
    text_muted_hex="#71717A",
    border_hex="#D4D4D8",
    border_light_hex="#E4E4E7",
    soft_positive_hex="#F0FDF4",
    soft_warning_hex="#FEF9C3",
    soft_danger_hex="#FEE2E2",
    danger_hex="#DC2626",
    margin_bar_pt=1.5,
    open_table_grid=True,
)

EXECUTIVE_THEME = ReportTheme(
    key="executive",
    name_pt="Executive Banking & Editorial BDC (Azul Real & Ouro)",
    name_en="Executive Banking & BDC Editorial (Royal Navy & Gold)",
    cover_layout="split_left",
    font_heading="Helvetica-Bold",
    font_body="Helvetica",
    primary_hex="#0B2265",
    primary_dark_hex="#061442",
    accent_hex="#F5A623",
    accent_secondary_hex="#D98218",
    bg_page_hex="#FFFFFF",
    bg_card_hex="#FAF5EE",
    row_alt_hex="#F7F1E8",
    text_dark_hex="#1E293B",
    text_muted_hex="#5A6678",
    border_hex="#CBD5E1",
    border_light_hex="#E5DDD3",
    soft_positive_hex="#ECFDF5",
    soft_warning_hex="#FEF3C7",
    soft_danger_hex="#FEE2E2",
    danger_hex="#B91C1C",
    margin_bar_pt=0.0,
    open_table_grid=False,
)

CORPORATE_THEME = ReportTheme(
    key="corporate",
    name_pt="Corporativo Agro & ESG (Verde Floresta & Âmbar)",
    name_en="Corporate ESG & Agro (Forest Green & Amber)",
    cover_layout="split_right",
    font_heading="Helvetica-Bold",
    font_body="Helvetica",
    primary_hex="#064E3B",
    primary_dark_hex="#022C22",
    accent_hex="#047857",
    accent_secondary_hex="#D97706",
    bg_page_hex="#F7FBF9",
    bg_card_hex="#ECFDF5",
    row_alt_hex="#F4FBF7",
    text_dark_hex="#142921",
    text_muted_hex="#4B6358",
    border_hex="#B7D7C8",
    border_light_hex="#DCEEE5",
    soft_positive_hex="#ECFDF5",
    soft_warning_hex="#FEF3C7",
    soft_danger_hex="#FEE2E2",
    danger_hex="#DC2626",
    margin_bar_pt=5.5,
    open_table_grid=False,
)

THEME_REGISTRY: dict[str, ReportTheme] = {
    "classic": CLASSIC_THEME,
    "modern": MODERN_THEME,
    "minimal": MINIMAL_THEME,
    "executive": EXECUTIVE_THEME,
    "corporate": CORPORATE_THEME,
}


def get_report_theme(style: str | None = None) -> ReportTheme:
    normalized = (style or "classic").strip().lower()
    return THEME_REGISTRY.get(normalized, CLASSIC_THEME)


def draw_gradient_rule(c, x: float, y: float, width: float, c_start: colors.Color, c_end: colors.Color, height: float = 2.0) -> None:
    """Desenha barra horizontal com transição de cor (inspirada na linha gradiente da capa Contabiliza)."""
    steps = 28
    seg_w = width / steps
    for i in range(steps):
        t = i / max(1, steps - 1)
        r = c_start.red + (c_end.red - c_start.red) * t
        g = c_start.green + (c_end.green - c_start.green) * t
        b = c_start.blue + (c_end.blue - c_start.blue) * t
        c.setFillColorRGB(r, g, b)
        c.rect(x + i * seg_w, y, seg_w + 0.3, height, fill=1, stroke=0)


def draw_cover_medallion(c, cx: float, cy: float, theme: ReportTheme, radius: float = 1.6 * cm) -> None:
    """Desenha medalhão circular institucional com emblema geométrico de camadas financeiras."""
    c.saveState()
    # Anel externo translúcido
    c.setStrokeColor(colors.Color(1, 1, 1, alpha=0.28))
    c.setLineWidth(1.0)
    c.circle(cx, cy, radius + 0.35 * cm, fill=0, stroke=1)
    # Disco principal claro
    c.setFillColor(colors.HexColor("#FAF7F2"))
    c.setStrokeColor(theme.accent_secondary)
    c.setLineWidth(1.6)
    c.circle(cx, cy, radius, fill=1, stroke=1)
    # Emblema isométrico em camadas (equivalente vetorial ao ícone do relato PGC)
    c.setStrokeColor(theme.accent)
    c.setLineWidth(1.8)
    for dy in (0.36 * cm, 0.0, -0.36 * cm):
        w = 0.58 * cm
        h = 0.22 * cm
        p = c.beginPath()
        p.moveTo(cx, cy + dy + h)
        p.lineTo(cx + w, cy + dy)
        p.lineTo(cx, cy + dy - h)
        p.lineTo(cx - w, cy + dy)
        p.close()
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def _prepend_canvas_ops(c, draw_fn) -> None:
    """Executa draw_fn e move os comandos PDF gerados para trás do conteúdo da página."""
    cx0 = len(c._code)
    draw_fn()
    bg_ops = c._code[cx0:]
    del c._code[cx0:]
    c._code[0:0] = bg_ops


def _wrap_canvas_text(c, text: str, font_name: str, font_size: float, max_width: float, max_lines: int = 2) -> list[str]:
    """Quebra texto em até `max_lines` linhas para caber em `max_width` sem cortar palavras a meio."""
    words = (text or "").split()
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if c.stringWidth(cand, font_name, font_size) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                continue
    lines.append(cur)
    if len(lines) > max_lines:
        tail = " ".join(lines[max_lines - 1 :])
        lines = lines[: max_lines - 1] + [tail]
    last = lines[-1]
    if c.stringWidth(last, font_name, font_size) > max_width:
        while len(last) > 3 and c.stringWidth(last + "…", font_name, font_size) > max_width:
            last = last[:-1].rstrip()
        lines[-1] = last + "…"
    return lines


def _draw_fitted_string(c, x: float, y: float, text: str, font_name: str, base_size: float, max_width: float, *, align: str = "left", min_size: float = 5.4) -> None:
    """Ajusta ligeiramente o tamanho de fonte se necessário para evitar truncar rótulos institucionais."""
    size = base_size
    while size > min_size and c.stringWidth(text, font_name, size) > max_width:
        size -= 0.3
    out = text
    if c.stringWidth(out, font_name, size) > max_width:
        while len(out) > 3 and c.stringWidth(out + "…", font_name, size) > max_width:
            out = out[:-1].rstrip()
        out += "…"
    c.setFont(font_name, size)
    if align == "right":
        c.drawRightString(x, y, out)
    else:
        c.drawString(x, y, out)


def draw_themed_cover_background(
    c,
    theme: ReportTheme,
    *,
    company_tax_id: str | None,
    year_label: str,
    currency: str,
    normative_label: str,
    brand_title: str = "VIABILIZA+ ÁFRICA",
    sector: str | None = None,
    promoter_type: str | None = None,
    report_kind: str | None = None,
) -> None:
    """Desenha capa arquitectónica personalizada com fotografia sectorial mascarada geometricamente."""
    from app.infrastructure.pdf.sector_photos import (
        COVER_TAG_BY_CONTEXT,
        draw_clipped_sector_photo,
        draw_faded_cover_photo,
        draw_hex_company_emblem,
        draw_segmented_hex_emblem,
        resolve_sector_photo_path,
    )

    W, H = A4
    photo_path = resolve_sector_photo_path(sector, report_kind=report_kind)

    def _paint() -> None:
        c.saveState()
        nif_text = f"NIF {company_tax_id}" if company_tax_id else "ÁFRICA · SADC"
        ctx_key = report_kind if report_kind in COVER_TAG_BY_CONTEXT else (promoter_type or "")
        ctx_badge = COVER_TAG_BY_CONTEXT.get(ctx_key, ("ESTUDO VUIFF v1.0", "VUIFF v1.0 STUDY"))[0]

        if theme.key == "executive":
            # Capa Editorial BDC: Canvas Areia Quente (#EFE6DC) -> Foto Sectorial Faded na metade inferior + "'YY" Dourado Contornado
            sand_hex = "#EFE6DC"
            sand_c = colors.HexColor(sand_hex)
            c.setFillColor(sand_c)
            c.rect(0, 0, W, H, fill=1, stroke=0)

            # Fotografia sectorial com fusão vertical suave a partir do centro até à base
            draw_faded_cover_photo(
                c,
                photo_path=photo_path,
                x=0,
                y=0,
                width=W,
                height=H * 0.56,
                top_bg_hex=sand_hex,
                tint_hex=theme.primary_hex,
                tint_strength=0.22,
            )

            # Película discreta no rodapé extremo para contraste absoluto da faixa de dados
            c.setFillColor(colors.Color(0.043, 0.133, 0.396, alpha=0.88))
            c.rect(0, 0, W, 1.05 * cm, fill=1, stroke=0)
            c.setFillColor(theme.accent)
            c.rect(0, 1.05 * cm, W, 2.2, fill=1, stroke=0)

            # Dígitos do ano em contorno dourado no topo esquerdo (ex: '26)
            short_yr = f"'{str(year_label)[-2:]}"
            c.saveState()
            txt = c.beginText(1.55 * cm, H - 3.35 * cm)
            txt.setFont("Helvetica-Bold", 56)
            txt.setTextRenderMode(1)  # stroke outline
            c.setStrokeColor(theme.accent)
            c.setLineWidth(2.1)
            txt.textOut(short_yr)
            c.drawText(txt)
            c.restoreState()

            c.setFillColor(theme.primary)
            _draw_fitted_string(
                c,
                1.62 * cm,
                H - 3.92 * cm,
                f"{ctx_badge} · {year_label}",
                "Helvetica-Bold",
                7.8,
                W - 5.8 * cm,
            )

            # Marca hexagonal segmentada Navy + Ouro no topo direito
            draw_segmented_hex_emblem(
                c,
                cx=W - 2.35 * cm,
                cy=H - 2.20 * cm,
                radius=0.88 * cm,
                navy_color=theme.primary,
                gold_color=theme.accent,
                bg_color=sand_c,
            )
            c.setFillColor(theme.primary)
            c.setFont("Helvetica-Bold", 8.2)
            c.drawCentredString(W - 2.35 * cm, H - 3.48 * cm, "VIABILIZA+")

            # Rodapé inferior da capa
            norm_clean = normative_label.replace("Banco Nacional de Angola (BNA — Aviso N.º 10/2020)", "BNA 10/2020")
            c.setFillColor(colors.white)
            _draw_fitted_string(
                c,
                1.55 * cm,
                0.42 * cm,
                f"{brand_title} · {norm_clean}",
                "Helvetica-Bold",
                7.0,
                W - 7.5 * cm,
            )
            c.setFillColor(theme.accent)
            c.setFont("Helvetica-Bold", 7.0)
            c.drawRightString(W - 1.55 * cm, 0.42 * cm, f"{nif_text} · {currency}")
            c.restoreState()
            return

        if theme.bg_page_hex != "#FFFFFF":
            c.setFillColor(theme.bg_page)
            c.rect(0, 0, W, H, fill=1, stroke=0)

        if theme.cover_layout == "split_right":
            # Exemplo 1: Chevron Lateral Direito com Fotografia Sectorial Tonalizada + Chanfro Arquitectónico
            chevron_x_top = 14.35 * cm
            chevron_x_tip = 13.45 * cm
            draw_clipped_sector_photo(
                c,
                photo_path=photo_path,
                polygon_pts=[
                    (chevron_x_top, H),
                    (W, H),
                    (W, 0),
                    (chevron_x_top, 0),
                    (chevron_x_tip, H * 0.50),
                ],
                bbox=(chevron_x_tip, 0, W - chevron_x_tip, H),
                fallback_fill=theme.primary,
                tint_hex=theme.accent_hex if theme.key == "corporate" else theme.accent_secondary_hex if theme.key != "classic" else "#D97706",
                tint_strength=0.44,
                border_bevel_color=colors.HexColor("#CBD5E1"),
                border_bevel_pts=[(chevron_x_top, H), (chevron_x_tip, H * 0.50), (chevron_x_top, 0)],
                border_width=7.5,
            )

            # Película escura subtil no topo/base do chevron para leitura nítida sobre a foto
            pill_x = 15.0 * cm
            pill_w = W - pill_x - 0.55 * cm
            c.setFillColor(colors.Color(theme.primary.red, theme.primary.green, theme.primary.blue, alpha=0.82))
            c.roundRect(pill_x, H - 3.35 * cm, pill_w, 2.35 * cm, 6, fill=1, stroke=0)
            c.roundRect(pill_x, 1.05 * cm, pill_w, 2.35 * cm, 6, fill=1, stroke=0)

            draw_hex_company_emblem(
                c,
                cx=pill_x + pill_w - 0.72 * cm,
                cy=H - 1.95 * cm,
                radius=0.45 * cm,
                outer_color=theme.accent_secondary,
                inner_color=colors.white,
            )
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.80))
            c.setFont("Helvetica-Bold", 7.0)
            c.drawString(pill_x + 0.35 * cm, H - 1.55 * cm, "EXERCÍCIO")
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 19)
            c.drawString(pill_x + 0.35 * cm, H - 2.35 * cm, year_label)
            c.setFont("Helvetica-Bold", 6.8)
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.92))
            pill_inner_w = pill_w - 0.70 * cm
            _draw_fitted_string(
                c,
                pill_x + 0.35 * cm,
                H - 2.95 * cm,
                nif_text,
                "Helvetica-Bold",
                6.8,
                pill_inner_w,
            )

            # Cartão inferior de normas & contexto sobre a foto (com ajuste automático sem cortar palavras)
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.95))
            _draw_fitted_string(
                c,
                pill_x + 0.35 * cm,
                3.02 * cm,
                ctx_badge,
                "Helvetica-Bold",
                6.4,
                pill_inner_w,
                min_size=5.2,
            )
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.88))
            norm_lines = _wrap_canvas_text(c, normative_label, "Helvetica", 6.2, pill_inner_w, max_lines=2)
            c.setFont("Helvetica", 6.2)
            ny = 2.60 * cm if len(norm_lines) > 1 else 2.45 * cm
            for line in norm_lines:
                c.drawString(pill_x + 0.35 * cm, ny, line)
                ny -= 0.27 * cm
            c.setFillColor(theme.accent_secondary)
            c.rect(pill_x + 0.35 * cm, 1.92 * cm, 1.4 * cm, 2.0, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawString(pill_x + 0.35 * cm, 1.38 * cm, f"Moeda: {currency}")

        elif theme.cover_layout == "split_left":
            # Lombada Imperial + Faixa Panorâmica Fotográfica Diagonal na Base
            spine_w = 2.45 * cm
            c.setFillColor(theme.primary)
            c.rect(0, 0, spine_w, H, fill=1, stroke=0)
            c.setFillColor(theme.accent)
            c.rect(spine_w, 0, 3.0, H, fill=1, stroke=0)

            draw_hex_company_emblem(
                c,
                cx=spine_w / 2.0,
                cy=H - 2.55 * cm,
                radius=0.68 * cm,
                outer_color=theme.accent,
                inner_color=colors.white,
            )
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawCentredString(spine_w / 2.0, H - 3.75 * cm, year_label)
            c.setFillColor(theme.accent)
            c.drawCentredString(spine_w / 2.0, 2.0 * cm, currency)

            # Fotografia panorâmica sectorial na base direita com corte diagonal dourado
            draw_clipped_sector_photo(
                c,
                photo_path=photo_path,
                polygon_pts=[(spine_w + 3.0, 0), (W, 0), (W, 4.7 * cm), (spine_w + 3.0, 3.1 * cm)],
                bbox=(spine_w + 3.0, 0, W - spine_w - 3.0, 4.7 * cm),
                fallback_fill=theme.primary_dark,
                tint_hex=theme.primary_dark_hex,
                tint_strength=0.38,
                border_bevel_color=theme.accent,
                border_bevel_pts=[(spine_w + 3.0, 3.1 * cm), (W, 4.7 * cm)],
                border_width=3.5,
            )
            # Tag discreto no rodapé sobre a foto
            c.setFillColor(colors.Color(theme.primary.red, theme.primary.green, theme.primary.blue, alpha=0.78))
            c.rect(spine_w + 3.0, 0, W - spine_w - 3.0, 0.95 * cm, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.0)
            c.drawString(spine_w + 0.7 * cm, 0.38 * cm, f"{brand_title} · {ctx_badge} · {normative_label}")
            c.drawRightString(W - 0.8 * cm, 0.38 * cm, f"{nif_text} · {currency}")

        elif theme.cover_layout == "swiss_minimal":
            # Minimalista Suíço / Campus & Clínicas: Quadro Fotográfico Editorial no Canto Superior Direito
            c.setFillColor(theme.primary)
            c.rect(1.5 * cm, H - 1.05 * cm, 2.4 * cm, 2.6, fill=1, stroke=0)

            ph_w, ph_h = 5.4 * cm, 6.2 * cm
            ph_x = W - 1.5 * cm - ph_w
            ph_y = H - 1.45 * cm - ph_h
            # Sombra geométrica deslocada (Swiss offset frame)
            c.setFillColor(theme.accent)
            c.rect(ph_x + 0.18 * cm, ph_y - 0.18 * cm, ph_w, ph_h, fill=1, stroke=0)
            draw_clipped_sector_photo(
                c,
                photo_path=photo_path,
                polygon_pts=[(ph_x, ph_y), (ph_x + ph_w, ph_y), (ph_x + ph_w, ph_y + ph_h), (ph_x, ph_y + ph_h)],
                bbox=(ph_x, ph_y, ph_w, ph_h),
                fallback_fill=theme.primary_dark,
                tint_hex=theme.accent_hex,
                tint_strength=0.18,
                border_bevel_color=theme.primary,
                border_bevel_pts=[(ph_x, ph_y), (ph_x + ph_w, ph_y), (ph_x + ph_w, ph_y + ph_h), (ph_x, ph_y + ph_h), (ph_x, ph_y)],
                border_width=1.2,
            )
            c.setFillColor(theme.border_light)
            c.rect(1.5 * cm, 1.3 * cm, W - 3.0 * cm, 0.75, fill=1, stroke=0)

        else:  # hero_banner — Exemplo 2: Diagonal Dinâmica Superior-Esquerda + Fotografia Triangular Inferior-Direita
            # Canto cinzento-ardósia superior esquerdo com triângulo geométrico e hexágono corporativo
            c.setFillColor(colors.HexColor("#D8DCE2"))
            p_tl = c.beginPath()
            p_tl.moveTo(0, H)
            p_tl.lineTo(6.4 * cm, H)
            p_tl.lineTo(0, H - 5.2 * cm)
            p_tl.close()
            c.drawPath(p_tl, stroke=0, fill=1)

            # Quadro branco subtil e triângulo geométrico superior (exacto ao Exemplo 2)
            tri_top = c.beginPath()
            tri_top.moveTo(5.3 * cm, H - 1.45 * cm)
            tri_top.lineTo(7.1 * cm, H - 1.45 * cm)
            tri_top.lineTo(5.3 * cm, H - 3.25 * cm)
            tri_top.close()
            c.setFillColor(theme.accent)
            c.drawPath(tri_top, stroke=0, fill=1)

            draw_hex_company_emblem(
                c,
                cx=1.95 * cm,
                cy=H - 1.65 * cm,
                radius=0.52 * cm,
                outer_color=theme.accent,
                inner_color=theme.primary,
            )

            # Fotografia sectorial diagonal no canto inferior direito + chanfro prateado + triângulo de destaque
            diag_x_bot = 10.6 * cm
            diag_y_top = 8.4 * cm
            draw_clipped_sector_photo(
                c,
                photo_path=photo_path,
                polygon_pts=[(diag_x_bot, 0), (W, 0), (W, diag_y_top)],
                bbox=(diag_x_bot, 0, W - diag_x_bot, diag_y_top),
                fallback_fill=theme.primary,
                tint_hex=theme.accent_hex,
                tint_strength=0.46,
                border_bevel_color=colors.HexColor("#CBD5E1"),
                border_bevel_pts=[(diag_x_bot - 0.35 * cm, 0), (W, diag_y_top + 0.35 * cm)],
                border_width=7.5,
            )

            # Moldura branca L-invertida e triângulo inferior (exacto ao Exemplo 2)
            tri_bot = c.beginPath()
            tri_bot.moveTo(11.65 * cm, 2.25 * cm)
            tri_bot.lineTo(13.45 * cm, 2.25 * cm)
            tri_bot.lineTo(13.45 * cm, 4.05 * cm)
            tri_bot.close()
            c.setFillColor(theme.accent)
            c.drawPath(tri_bot, stroke=0, fill=1)

            c.setFillColor(colors.Color(1, 1, 1, alpha=0.92))
            _draw_fitted_string(
                c,
                W - 0.65 * cm,
                0.55 * cm,
                f"{year_label} · {currency} · {ctx_badge}",
                "Helvetica-Bold",
                7.0,
                8.8 * cm,
                align="right",
            )

        c.restoreState()

    _prepend_canvas_ops(c, _paint)


def draw_page_chrome(
    c,
    theme: ReportTheme,
    *,
    page_number: int,
    page_count: int,
    header_title: str,
    company_name: str,
    footer_brand: str = "VIABILIZA+ ÁFRICA",
    left_doc_label: str = "ESTUDO DE VIABILIDADE",
    page_footnotes: list[str] | None = None,
    language: str = "pt",
    page_surface_hex: str | None = None,
) -> None:
    """Desenha fundo editorial, cabeçalho executivo discreto e rodapé BDC (fio âmbar/navy + fólio em destaque)."""
    from app.infrastructure.pdf.sector_photos import draw_segmented_hex_emblem

    W, H = A4
    margin_x = 1.5 * cm
    bg_hex = page_surface_hex or theme.bg_page_hex
    _h_clean = bg_hex.lstrip("#")
    _r, _g, _b = int(_h_clean[0:2], 16), int(_h_clean[2:4], 16), int(_h_clean[4:6], 16)
    is_dark_surface = (_r * 0.299 + _g * 0.587 + _b * 0.114) < 128

    def _paint_bg() -> None:
        if bg_hex != "#FFFFFF" or theme.margin_bar_pt > 0:
            c.saveState()
            if bg_hex != "#FFFFFF":
                c.setFillColor(colors.HexColor(bg_hex))
                c.rect(0, 0, W, H, fill=1, stroke=0)
            if theme.margin_bar_pt > 0 and not is_dark_surface:
                c.setFillColor(theme.primary)
                c.rect(0, 0, theme.margin_bar_pt, H, fill=1, stroke=0)
            c.restoreState()

    _prepend_canvas_ops(c, _paint_bg)

    fg_main = colors.Color(0.95, 0.97, 0.99, alpha=0.92) if is_dark_surface else theme.primary
    fg_sub = colors.HexColor("#E2C07D") if is_dark_surface else theme.accent_secondary
    fg_muted = colors.Color(0.80, 0.86, 0.92, alpha=0.80) if is_dark_surface else theme.text_muted
    fg_rule_accent = colors.HexColor("#C6973F") if is_dark_surface else theme.accent
    fg_rule_main = colors.Color(0.85, 0.90, 0.95, alpha=0.65) if is_dark_surface else theme.primary

    c.saveState()
    # Cabeçalho superior editorial BDC: título da empresa/projecto + subtítulo âmbar à esquerda; hexágono + filete à direita
    proj_lbl = (company_name or header_title or "VIABILIZA+ ÁFRICA").upper()[:46]
    c.setFont("Helvetica-Bold", 6.6)
    c.setFillColor(fg_main)
    c.drawString(margin_x, H - 0.80 * cm, proj_lbl)

    c.setFont("Helvetica-Bold", 5.8)
    c.setFillColor(fg_sub)
    c.drawString(margin_x, H - 1.03 * cm, left_doc_label.upper()[:64])

    # Pequeno emblema hexagonal segmentado no topo direito + traço de canto
    draw_segmented_hex_emblem(
        c,
        cx=W - margin_x - 2.35 * cm,
        cy=H - 0.88 * cm,
        radius=0.22 * cm,
        navy_color=fg_main,
        gold_color=fg_rule_accent,
        bg_color=colors.HexColor(bg_hex),
    )
    c.setStrokeColor(fg_rule_main)
    c.setLineWidth(1.4)
    c.line(W - margin_x - 1.85 * cm, H - 0.88 * cm, W - margin_x, H - 0.88 * cm)

    # Notas de rodapé por página (acima da linha de base)
    if page_footnotes:
        c.setStrokeColor(fg_rule_main if is_dark_surface else theme.border_light)
        c.setLineWidth(0.5)
        c.line(margin_x, 1.88 * cm, margin_x + 4.4 * cm, 1.88 * cm)
        c.setFont("Helvetica", 5.6)
        c.setFillColor(fg_muted)
        fy = 1.68 * cm
        for note in page_footnotes[:3]:
            c.drawString(margin_x, fy, note[:122])
            fy -= 0.21 * cm

    # Rodapé assinatura BDC: filete dourado à esquerda, fólio grande bold no respiro superior, identificação limpa na base
    rule_y = 1.06 * cm
    num_cx = W - margin_x - 3.65 * cm
    c.setStrokeColor(fg_rule_accent)
    c.setLineWidth(1.1)
    c.line(margin_x, rule_y, num_cx - 0.85 * cm, rule_y)

    c.setStrokeColor(fg_rule_main)
    c.setLineWidth(1.1)
    c.line(num_cx + 0.85 * cm, rule_y, W - margin_x, rule_y)

    # Número da página em destaque tipográfico centrado no vão da régua (sem tocar no texto inferior)
    c.setFont("Helvetica-Bold", 14.0)
    c.setFillColor(fg_main)
    c.drawCentredString(num_cx, 0.90 * cm, str(page_number))

    # Identificação institucional em duas cores bem abaixo da régua
    c.setFont("Helvetica-Bold", 6.2)
    c.setFillColor(fg_main)
    left_foot = f"{(header_title or 'ESTUDO DE VIABILIDADE')[:42].upper()}"
    c.drawString(margin_x, 0.44 * cm, left_foot)

    pg_lbl = "PG" if (language or "pt").lower().startswith("en") else "PÁG"
    c.setFont("Helvetica-Bold", 6.2)
    c.setFillColor(fg_sub)
    c.drawRightString(W - margin_x, 0.44 * cm, f"VIABILIZA+ · {theme.key.upper()} · {pg_lbl} {page_number}/{page_count}")

    c.restoreState()


def paint_simple_page_background(c, theme: ReportTheme) -> None:
    """Pinta fundo e barra lateral atrás do conteúdo para templates que usam onFirstPage/onLaterPages."""
    W, H = A4

    def _paint() -> None:
        if theme.bg_page_hex != "#FFFFFF" or theme.margin_bar_pt > 0:
            c.saveState()
            if theme.bg_page_hex != "#FFFFFF":
                c.setFillColor(theme.bg_page)
                c.rect(0, 0, W, H, fill=1, stroke=0)
            if theme.margin_bar_pt > 0:
                c.setFillColor(theme.primary)
                c.rect(0, 0, theme.margin_bar_pt, H, fill=1, stroke=0)
            c.restoreState()

    _prepend_canvas_ops(c, _paint)


def build_chapter_banner(
    theme: ReportTheme,
    chapter_num: str,
    title: str,
    subtitle: str | None = None,
    width: float = 18.0 * cm,
) -> Table:
    """Faixa de capítulo editorial BDC: bloco âmbar à esquerda + fita azul-marinho com título em ouro/branco."""
    ch_str = str(chapter_num or "").strip()
    if len(ch_str) <= 5:
        badge_w = 1.60 * cm
        badge_fs = 11.0 if len(ch_str) <= 3 else 8.8
    else:
        badge_w = min(4.50 * cm, max(2.85 * cm, (0.20 * len(ch_str) + 0.55) * cm))
        badge_fs = 7.6

    if theme.open_table_grid or theme.key == "modern":
        sub_html = f"<br/><font size='7.2' color='{theme.text_muted_hex}'>{subtitle}</font>" if subtitle else ""
        badge_bg = colors.HexColor("#F1F5F9") if theme.open_table_grid else theme.primary
        badge_txt = theme.primary_hex if theme.open_table_grid else "#FFFFFF"
        content = [[
            Paragraph(
                f"<font size='{badge_fs}' color='{badge_txt}'><b>{ch_str}</b></font>",
                ParagraphStyle("MinNum", fontName=theme.font_heading, fontSize=badge_fs, leading=badge_fs + 2.0, alignment=TA_CENTER),
            ),
            Paragraph(
                f"<font color='{theme.primary_hex}'><b>{title.upper()}</b></font>{sub_html}",
                ParagraphStyle("MinTitle", fontName=theme.font_heading, fontSize=10.2, leading=13.2),
            ),
        ]]
        t = Table(content, colWidths=[badge_w, width - badge_w])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), badge_bg),
            ("BACKGROUND", (1, 0), (1, 0), colors.white),
            ("LINEABOVE", (0, 0), (-1, 0), 1.4, theme.primary),
            ("LINEBELOW", (0, 0), (-1, -1), 0.75, theme.accent if theme.key == "modern" else theme.primary),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
            ("LEFTPADDING", (0, 0), (0, 0), 4),
            ("RIGHTPADDING", (0, 0), (0, 0), 4),
            ("LEFTPADDING", (1, 0), (1, 0), 9),
        ]))
        return t

    title_hex = "#FBBF24" if theme.key in ("executive", "modern") else "#FDE68A"
    sub_html = f"<br/><font size='7.0' color='#E2E8F0'>{subtitle}</font>" if subtitle else ""
    left_badge = Paragraph(
        f"<b>{ch_str}</b>",
        ParagraphStyle(
            f"ChapBadge_{theme.key}",
            fontName="Helvetica-Bold",
            fontSize=badge_fs,
            leading=badge_fs + 2.0,
            textColor=theme.primary_dark if theme.key == "executive" else colors.white,
            alignment=TA_CENTER,
        ),
    )
    right_title = Paragraph(
        f"<font color='{title_hex}'><b>{title.upper()}</b></font>{sub_html}",
        ParagraphStyle(
            f"ChapBanner_{theme.key}",
            fontName="Helvetica-Bold",
            fontSize=10.0 if len(ch_str) <= 6 else 9.4,
            leading=12.5,
            textColor=colors.white,
        ),
    )
    gap_w = 0.15 * cm
    t = Table([[left_badge, "", right_title]], colWidths=[badge_w, gap_w, width - badge_w - gap_w])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), theme.accent),
        ("BACKGROUND", (2, 0), (2, 0), theme.primary),
        ("LINEBELOW", (2, 0), (2, 0), 1.2, theme.accent),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ("LEFTPADDING", (0, 0), (0, 0), 4),
        ("RIGHTPADDING", (0, 0), (0, 0), 4),
        ("LEFTPADDING", (1, 0), (1, 0), 0),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("LEFTPADDING", (2, 0), (2, 0), 10),
        ("RIGHTPADDING", (2, 0), (2, 0), 10),
    ]))
    return t


def build_section_accent_heading(theme: ReportTheme, text: str, width: float = 18.0 * cm) -> Table:
    """Sub-título editorial com filete dourado lateral esquerdo e linha de base discreta."""
    t = Table(
        [[Paragraph(f"<b>{text}</b>", ParagraphStyle(f"SecAcc_{theme.key}", fontName=theme.font_heading, fontSize=9.5, leading=12, textColor=theme.primary))]],
        colWidths=[width],
    )
    t.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, -1), 4.0, theme.accent),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, theme.border_light),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def build_currency_table_banner(theme: ReportTheme, title: str, currency: str, width: float = 18.0 * cm) -> Table:
    """Faixa de cabeçalho de quadro contabilístico (título à esquerda, MOEDA <CUR> à direita)."""
    title_hex = "#FBBF24" if theme.key == "executive" else "#FFFFFF"
    left_p = Paragraph(
        f"<font color='{title_hex}'><b>{title}</b></font>",
        ParagraphStyle(f"TBLeft_{theme.key}", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, textColor=colors.white),
    )
    right_p = Paragraph(
        f"<b>{currency}</b>",
        ParagraphStyle(f"TBRight_{theme.key}", fontName="Helvetica-Bold", fontSize=7.8, leading=10.5, textColor=colors.HexColor("#FDE68A"), alignment=TA_RIGHT),
    )
    t = Table([[left_p, right_p]], colWidths=[width - 3.6 * cm, 3.6 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
        ("LINEBEFORE", (0, 0), (0, -1), 4.0, theme.accent),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def build_bdc_roman_pill_drawing(
    roman: str,
    theme: ReportTheme,
    width: float = 64.0,
    height: float = 34.0,
):
    """Emblema vetorial estilo Índice BDC: algarismo romano em pílula azul-marinho com contorno espesso âmbar."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String

    d = Drawing(width, height)
    gold = theme.accent
    navy = theme.primary

    def _pill(x: float, y: float, w: float, h: float) -> None:
        r = w / 2.0
        d.add(Rect(x, y, w, h, rx=r, ry=r, fillColor=gold, strokeColor=gold, strokeWidth=0))
        d.add(Rect(x + 2.4, y + 2.4, w - 4.8, h - 4.8, rx=(w - 4.8) / 2.0, ry=(w - 4.8) / 2.0, fillColor=navy, strokeColor=navy, strokeWidth=0))

    token = roman.strip().upper()
    if token == "I":
        _pill(4, 2, 12.5, height - 4)
    elif token == "II":
        _pill(4, 2, 12.0, height - 4)
        _pill(18.5, 2, 12.0, height - 4)
    elif token == "III":
        _pill(4, 2, 11.2, height - 4)
        _pill(17.2, 2, 11.2, height - 4)
        _pill(30.4, 2, 11.2, height - 4)
    else:
        # IV / geral: bloco I + pílula larga com V estilizado em contorno âmbar + miolo marinho
        _pill(4, 2, 11.5, height - 4)
        # V espesso formado por dois polígonos sobrepostos (externo âmbar, interno marinho)
        d.add(Polygon([18.5, height - 2, 27.5, height - 2, 33.0, 12, 38.5, height - 2, 47.5, height - 2, 37.0, 2, 29.0, 2], fillColor=gold, strokeColor=gold, strokeWidth=0))
        d.add(Polygon([21.2, height - 4.5, 25.8, height - 4.5, 33.0, 15.5, 40.2, height - 4.5, 44.8, height - 4.5, 35.6, 4.5, 30.4, 4.5], fillColor=navy, strokeColor=navy, strokeWidth=0))
    return d


def build_bdc_highlight_capsule(
    *,
    title: str,
    left_label: str,
    left_value: str,
    right_label: str,
    right_value: str,
    delta_badge: str,
    positive: bool,
    theme: ReportTheme,
    width: float = 166.0,
    height: float = 42.0,
):
    """Cartão cápsula comparativa estilo Financial Highlights do BDC Annual Report."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String

    d = Drawing(width, height)
    # Título superior discreto em Primary
    d.add(String(2, height - 9, title[:32], fontName="Helvetica-Bold", fontSize=6.8, fillColor=theme.primary))

    bar_y = 14.5
    bar_h = 13.0
    left_w = (width - 26.0) * 0.50
    right_w = (width - 26.0) * 0.50

    # Pílula esquerda (Ouro / Valor Actual Projecto) + canto esquerdo arredondado
    d.add(Rect(1, bar_y, left_w, bar_h, rx=5.5, ry=5.5, fillColor=theme.accent, strokeColor=theme.accent, strokeWidth=0))
    d.add(Rect(left_w - 5, bar_y, 6, bar_h, fillColor=theme.accent, strokeColor=theme.accent, strokeWidth=0))
    # Pílula direita (Azul-Marinho / Benchmark ou Ano 1) + canto direito arredondado
    rx0 = left_w + 1.5
    d.add(Rect(rx0, bar_y, right_w, bar_h, rx=5.5, ry=5.5, fillColor=theme.primary, strokeColor=theme.primary, strokeWidth=0))
    d.add(Rect(rx0, bar_y, 6, bar_h, fillColor=theme.primary, strokeColor=theme.primary, strokeWidth=0))

    d.add(String(1 + left_w / 2.0, bar_y + 3.8, left_label[:16], fontName="Helvetica-Bold", fontSize=6.2, fillColor=theme.primary_dark if theme.key == "executive" else colors.white, textAnchor="middle"))
    d.add(String(rx0 + right_w / 2.0, bar_y + 3.8, right_label[:16], fontName="Helvetica-Bold", fontSize=6.2, fillColor=colors.white, textAnchor="middle"))

    # Círculo indicador com seta ↑ / ↓ ao lado direito
    cx = width - 11.0
    cy = bar_y + bar_h / 2.0
    badge_col = theme.accent if positive else theme.danger
    d.add(Circle(cx, cy, 5.8, fillColor=badge_col, strokeColor=badge_col, strokeWidth=0))
    d.add(String(cx, cy - 2.3, "^" if positive else "v", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white, textAnchor="middle"))

    # Valores alinhados sob cada cápsula e variação % à direita
    d.add(String(1 + left_w / 2.0, 3.0, left_value[:16], fontName="Helvetica-Bold", fontSize=6.8, fillColor=theme.primary, textAnchor="middle"))
    d.add(String(rx0 + right_w / 2.0, 3.0, right_value[:16], fontName="Helvetica", fontSize=6.6, fillColor=theme.text_muted, textAnchor="middle"))
    d.add(String(width - 2.0, 3.0, delta_badge[:10], fontName="Helvetica-Bold", fontSize=6.5, fillColor=theme.primary if positive else theme.danger, textAnchor="end"))
    return d


def build_bdc_3horizon_strip(
    horizons: list[tuple[str, str, list[str]]],
    theme: ReportTheme,
    width: float = 18.0 * cm,
) -> Table:
    """Faixa estratégica de 3 Horizontes (estilo Strategic Overview BDC: cards Navy + barras Ouro)."""
    cards = []
    n = max(1, min(3, len(horizons)))
    gap_w = 0.25 * cm
    card_w = (width - (n - 1) * gap_w) / n
    title_bg = theme.accent
    body_bg = theme.primary

    for h_title, h_sub, bullets in horizons[:n]:
        b_html = "<br/>".join(f"• {b}" for b in bullets[:5])
        inner = Table(
            [
                [
                    Paragraph(
                        f"<b>{h_title}</b><br/><font size='6.8'>{h_sub}</font>",
                        ParagraphStyle(f"H3T_{theme.key}", fontName="Helvetica-Bold", fontSize=8.0, leading=10.5, textColor=theme.primary_dark if theme.key == "executive" else colors.white),
                    )
                ],
                [
                    Paragraph(
                        f"<font size='6.9' color='#F8FAFC'>{b_html}</font>",
                        ParagraphStyle(f"H3B_{theme.key}", fontName="Helvetica", fontSize=6.9, leading=9.5, textColor=colors.HexColor("#F8FAFC")),
                    )
                ],
            ],
            colWidths=[card_w],
        )
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), title_bg),
            ("BACKGROUND", (0, 1), (0, 1), body_bg),
            ("TOPPADDING", (0, 0), (-1, -1), 5.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6.0),
            ("LEFTPADDING", (0, 0), (-1, -1), 7.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        cards.append(inner)

    row_cells: list = []
    col_widths: list[float] = []
    for idx, card in enumerate(cards):
        row_cells.append(card)
        col_widths.append(card_w)
        if idx < len(cards) - 1:
            row_cells.append("")
            col_widths.append(gap_w)

    outer = Table([row_cells], colWidths=col_widths)
    outer.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return outer


def build_bdc_strategy_pillar_rows(
    pillars: list[tuple[str, str]],
    quote_navy: str,
    quote_gold: str,
    theme: ReportTheme,
    width: float = 18.0 * cm,
) -> Table:
    """Diagrama de Pilares Estratégicos encadeados (Ouro + Marinho) com citação executiva lateral (BDC p.10-11)."""
    left_w = width * 0.68
    right_w = width * 0.32
    pill_w = left_w * 0.38
    desc_w = left_w * 0.62

    rows = []
    for p_title, p_desc in pillars[:5]:
        rows.append([
            Paragraph(
                f"<b>{p_title.upper()}</b>",
                ParagraphStyle(f"PStL_{theme.key}", fontName="Helvetica-Bold", fontSize=6.8, leading=8.8, textColor=theme.primary_dark if theme.key == "executive" else colors.white, alignment=TA_LEFT),
            ),
            Paragraph(
                f"<font color='#F8FAFC'>● {p_desc}</font>",
                ParagraphStyle(f"PStR_{theme.key}", fontName="Helvetica", fontSize=6.8, leading=9.2, textColor=colors.HexColor("#F8FAFC")),
            ),
        ])

    t_pillars = Table(rows, colWidths=[pill_w, desc_w])
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (0, -1), theme.accent),
        ("BACKGROUND", (1, 0), (1, -1), theme.primary),
        ("LINEBELOW", (0, 0), (-1, -2), 1.8, colors.white),
        ("LINEBEFORE", (1, 0), (1, -1), 2.0, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 5.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.0),
        ("LEFTPADDING", (0, 0), (-1, -1), 6.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6.5),
    ]
    t_pillars.setStyle(TableStyle(cmds))

    quote_p = Paragraph(
        f"<font color='{theme.accent_hex}'><b>“{quote_gold}</b></font><br/><font color='{theme.primary_hex}'><b>{quote_navy}”</b></font>",
        ParagraphStyle(f"PQuote_{theme.key}", fontName="Helvetica-Bold", fontSize=11.0, leading=14.5, alignment=TA_LEFT),
    )
    outer = Table([[t_pillars, quote_p]], colWidths=[left_w, right_w])
    outer.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 8),
        ("LEFTPADDING", (1, 0), (1, 0), 8),
        ("RIGHTPADDING", (1, 0), (1, 0), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return outer
