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


def escape_xml_amps(text: object) -> str:
    """Escapa '&' soltos antes do parser XML do ReportLab Paragraph, preservando tags e entidades válidas."""
    return _RE_BARE_AMP.sub("&amp;", str(text if text is not None else ""))


class Paragraph(_RLParagraph):
    """Wrapper seguro que escapa '&' soltos para evitar erros XML no ReportLab."""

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
    name_pt="Executive Banking (Azul Imperial & Ouro)",
    name_en="Executive Banking (Imperial Navy & Gold)",
    cover_layout="split_left",
    font_heading="Times-Bold",
    font_body="Helvetica",
    primary_hex="#0F172A",
    primary_dark_hex="#1E3A8A",
    accent_hex="#B48A3E",
    accent_secondary_hex="#1D4ED8",
    bg_page_hex="#FCFBF7",
    bg_card_hex="#F6F3EA",
    row_alt_hex="#F9F7F1",
    text_dark_hex="#111827",
    text_muted_hex="#52525B",
    border_hex="#D4C7A9",
    border_light_hex="#EAE4D3",
    soft_positive_hex="#ECFDF5",
    soft_warning_hex="#FEF3C7",
    soft_danger_hex="#FEE2E2",
    danger_hex="#B91C1C",
    margin_bar_pt=5.5,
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
        draw_hex_company_emblem,
        resolve_sector_photo_path,
    )

    W, H = A4
    photo_path = resolve_sector_photo_path(sector, report_kind=report_kind)

    def _paint() -> None:
        c.saveState()
        if theme.bg_page_hex != "#FFFFFF":
            c.setFillColor(theme.bg_page)
            c.rect(0, 0, W, H, fill=1, stroke=0)

        nif_text = f"NIF {company_tax_id}" if company_tax_id else "ÁFRICA · SADC"
        ctx_key = report_kind if report_kind in COVER_TAG_BY_CONTEXT else (promoter_type or "")
        ctx_badge = COVER_TAG_BY_CONTEXT.get(ctx_key, ("ESTUDO VUIFF v1.0", "VUIFF v1.0 STUDY"))[0]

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
            c.drawString(pill_x + 0.35 * cm, H - 2.95 * cm, nif_text[:20])

            # Cartão inferior de normas & contexto sobre a foto
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.95))
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(pill_x + 0.35 * cm, 2.95 * cm, ctx_badge[:26])
            c.setFont("Helvetica", 6.6)
            c.setFillColor(colors.Color(1, 1, 1, alpha=0.85))
            c.drawString(pill_x + 0.35 * cm, 2.40 * cm, normative_label[:28])
            c.setFillColor(theme.accent_secondary)
            c.rect(pill_x + 0.35 * cm, 2.00 * cm, 1.4 * cm, 2.0, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawString(pill_x + 0.35 * cm, 1.40 * cm, f"Moeda: {currency}")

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
            c.setFont("Helvetica-Bold", 7.0)
            c.drawRightString(W - 0.65 * cm, 0.55 * cm, f"{year_label} · {currency} · {ctx_badge[:22]}")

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
) -> None:
    """Desenha fundo (sob o conteúdo), barra lateral, cabeçalho com badge de página e rodapé com citações."""
    W, H = A4
    margin_x = 1.5 * cm

    def _paint_bg() -> None:
        if theme.bg_page_hex != "#FFFFFF" or theme.margin_bar_pt > 0:
            c.saveState()
            if theme.bg_page_hex != "#FFFFFF":
                c.setFillColor(theme.bg_page)
                c.rect(0, 0, W, H, fill=1, stroke=0)
            if theme.margin_bar_pt > 0:
                c.setFillColor(theme.primary)
                c.rect(0, 0, theme.margin_bar_pt, H, fill=1, stroke=0)
            c.restoreState()

    _prepend_canvas_ops(c, _paint_bg)

    c.saveState()
    # Cabeçalho superior: título discreto + badge quadrado com número da página (skill Contabiliza)
    c.setFont("Helvetica-Bold", 7.2)
    c.setFillColor(theme.text_muted)
    c.drawString(margin_x, H - 0.92 * cm, left_doc_label.upper()[:58])

    badge_size = 0.56 * cm
    badge_x = W - margin_x - badge_size
    badge_y = H - 1.04 * cm
    c.setFillColor(theme.primary)
    c.roundRect(badge_x, badge_y, badge_size, badge_size, 3.0, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.0)
    c.drawCentredString(badge_x + badge_size / 2.0, badge_y + 0.17 * cm, str(page_number))

    c.setStrokeColor(theme.border_light if theme.open_table_grid else theme.border)
    c.setLineWidth(0.75)
    c.line(margin_x, H - 1.18 * cm, W - margin_x, H - 1.18 * cm)

    if page_footnotes:
        c.setStrokeColor(theme.border_light)
        c.setLineWidth(0.5)
        c.line(margin_x, 1.88 * cm, margin_x + 4.2 * cm, 1.88 * cm)
        c.setFont("Helvetica", 5.8)
        c.setFillColor(theme.text_muted)
        fy = 1.66 * cm
        for note in page_footnotes[:3]:
            c.drawString(margin_x, fy, note[:125])
            fy -= 0.22 * cm

    c.setStrokeColor(theme.border_light)
    c.setLineWidth(0.6)
    c.line(margin_x, 1.05 * cm, W - margin_x, 1.05 * cm)

    c.setFont("Helvetica", 7.2)
    c.setFillColor(theme.text_muted)
    footer_left = f"{header_title[:48]} — {company_name[:34]}" if company_name else header_title[:75]
    c.drawString(margin_x, 0.72 * cm, footer_left)

    c.setFont("Helvetica-Bold", 7.2)
    c.setFillColor(theme.primary)
    pg_lbl = "Page" if (language or "pt").lower().startswith("en") else "Pág."
    c.drawRightString(W - margin_x, 0.72 * cm, f"{footer_brand} · {pg_lbl} {page_number}/{page_count}")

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
    """Faixa de capítulo editorial adaptada ao tema (inspirada no PDF Contabiliza + modernizações)."""
    if theme.open_table_grid:
        # Minimalista Suíço: número em destaque + título limpo + linha inferior fina
        sub_html = f"<br/><font size='7.2' color='{theme.text_muted_hex}'>{subtitle}</font>" if subtitle else ""
        content = [[
            Paragraph(
                f"<font size='13' color='{theme.accent_hex}'><b>{chapter_num}</b></font>",
                ParagraphStyle("MinNum", fontName=theme.font_heading, fontSize=13, leading=15, alignment=TA_LEFT),
            ),
            Paragraph(
                f"<font color='{theme.primary_hex}'><b>{title.upper()}</b></font>{sub_html}",
                ParagraphStyle("MinTitle", fontName=theme.font_heading, fontSize=10, leading=13),
            ),
        ]]
        t = Table(content, colWidths=[2.15 * cm, width - 2.15 * cm])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 1.0, theme.primary),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ]))
        return t

    sub_html = f"<br/><font size='7' color='#E5DDD5'>{subtitle}</font>" if subtitle else ""
    content = [[
        Paragraph(
            f"<b>{chapter_num}. {title.upper()}</b>{sub_html}",
            ParagraphStyle(
                f"ChapBanner_{theme.key}",
                fontName="Helvetica-Bold",
                fontSize=10.0,
                leading=13,
                textColor=colors.white,
            ),
        )
    ]]
    t = Table(content, colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
        ("LINEBEFORE", (0, 0), (0, -1), 4.0, theme.accent_secondary),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    return t


def build_section_accent_heading(theme: ReportTheme, text: str, width: float = 18.0 * cm) -> Table:
    """Sub-título com barra vertical esquerda (igual a 'Sobre A Empresa' / '3.1' do PDF Contabiliza)."""
    t = Table(
        [[Paragraph(f"<b>{text}</b>", ParagraphStyle(f"SecAcc_{theme.key}", fontName=theme.font_heading, fontSize=9.5, leading=12, textColor=theme.primary))]],
        colWidths=[width],
    )
    t.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, theme.accent_secondary),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def build_currency_table_banner(theme: ReportTheme, title: str, currency: str, width: float = 18.0 * cm) -> Table:
    """Faixa de cabeçalho de quadro contabilístico (título à esquerda, MOEDA <CUR> à direita)."""
    left_p = Paragraph(
        f"<b>{title}</b>",
        ParagraphStyle(f"TBLeft_{theme.key}", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, textColor=colors.white),
    )
    right_p = Paragraph(
        f"<b>MOEDA {currency}</b>",
        ParagraphStyle(f"TBRight_{theme.key}", fontName="Helvetica", fontSize=7.5, leading=10.5, textColor=colors.Color(1, 1, 1, alpha=0.85), alignment=TA_RIGHT),
    )
    t = Table([[left_p, right_p]], colWidths=[width - 3.6 * cm, 3.6 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), theme.primary),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t
