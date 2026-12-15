"""Primitivas editoriais, ilustrações vectoriais e layouts padrão Pareto Consulting / PMI."""

from __future__ import annotations

from datetime import datetime
from xml.sax.saxutils import escape as _xml_esc
from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Flowable, KeepTogether, PageBreak, Spacer, Table, TableStyle

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.signatory_compliance import build_statement_signatory_rows
from app.infrastructure.pdf.report_themes import Paragraph, ReportTheme, _prepend_canvas_ops

# Paleta Editorial Pareto Consulting / Institucional ViabilizA+
PARETO_NAVY_HEX = "#0F2B46"
PARETO_PETROL_HEX = "#0E3A5D"
PARETO_STEEL_HEX = "#6482A0"
PARETO_GOLD_HEX = "#C6973F"
PARETO_PINE_HEX = "#2F5D50"
PARETO_OLIVE_HEX = "#8C9B6E"
PARETO_BRICK_HEX = "#B44C34"
PARETO_CREAM_HEX = "#F4F6F1"
PARETO_LINE_HEX = "#CBD5E1"
PARETO_MUTED_HEX = "#64748B"

PARETO_NAVY = colors.HexColor(PARETO_NAVY_HEX)
PARETO_PETROL = colors.HexColor(PARETO_PETROL_HEX)
PARETO_STEEL = colors.HexColor(PARETO_STEEL_HEX)
PARETO_GOLD = colors.HexColor(PARETO_GOLD_HEX)
PARETO_PINE = colors.HexColor(PARETO_PINE_HEX)
PARETO_OLIVE = colors.HexColor(PARETO_OLIVE_HEX)
PARETO_BRICK = colors.HexColor(PARETO_BRICK_HEX)
PARETO_CREAM = colors.HexColor(PARETO_CREAM_HEX)
PARETO_LINE = colors.HexColor(PARETO_LINE_HEX)
PARETO_MUTED = colors.HexColor(PARETO_MUTED_HEX)


# ---------------------------------------------------------------------------
# ÂNCORAS PARA ÍNDICE DINÂMICO (TWO-PASS MULTIBUILD)
# ---------------------------------------------------------------------------

class SectionEntryAnchor(Flowable):
    """Regista uma secção numerada (ex: 01, 02, REF) com a página exacta na Passagem 1."""

    def __init__(self, code: str, title: str, group: str = "main") -> None:
        super().__init__()
        self.code = code
        self.title = title
        self.group = group
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "register_toc_section", None)
        if callable(fn):
            fn(self.code, self.title, self.group)


class FigureEntryAnchor(Flowable):
    """Regista uma figura numerada (FIGURA N - Título) com a página exacta."""

    def __init__(self, label: str, title: str) -> None:
        super().__init__()
        self.label = label
        self.title = title
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "register_figure_entry", None)
        if callable(fn):
            fn(self.label, self.title)


class TableEntryAnchor(Flowable):
    """Regista um quadro/tabela numerada (QUADRO N - Título) com a página exacta."""

    def __init__(self, label: str, title: str) -> None:
        super().__init__()
        self.label = label
        self.title = title
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "register_table_entry", None)
        if callable(fn):
            fn(self.label, self.title)


class PageKindAnchor(Flowable):
    """Marca o tipo especial de página no canvas (cover, guard, backcover) para controlo de chrome."""

    def __init__(self, kind: str) -> None:
        super().__init__()
        self.kind = kind
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "set_page_kind", None)
        if callable(fn):
            fn(self.kind)


class PageSurfaceAnchor(Flowable):
    """Define a cor de fundo integral da página actual (ex.: #003E5F no divisor Rainha Njinga)."""

    def __init__(self, surface_hex: str) -> None:
        super().__init__()
        self.surface_hex = surface_hex
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "set_page_surface", None)
        if callable(fn):
            fn(self.surface_hex)


# ---------------------------------------------------------------------------
# ILUSTRAÇÕES VECTORIAIS (SKYLINE ARQUITECTÓNICO, DIVISOR E EMBLEMA)
# ---------------------------------------------------------------------------

def draw_architectural_skyline_vector(
    c,
    x: float,
    y: float,
    width: float,
    height: float,
    *,
    primary_color: colors.Color = PARETO_NAVY,
    gold_color: colors.Color = PARETO_GOLD,
    stroke_scale: float = 1.0,
    sector: str | None = None,
) -> None:
    """Desenha ilustração vectorial arquitectónica em linha fina (Navy + Ouro) inspirada na capa Pareto."""
    c.saveState()
    sx = width / 520.0
    sy = height / 240.0

    def _px(vx: float) -> float:
        return x + vx * sx

    def _py(vy: float) -> float:
        return y + vy * sy

    # Linhas de horizonte & textura arquitectónica subtil
    c.setStrokeColor(colors.Color(primary_color.red, primary_color.green, primary_color.blue, alpha=0.20))
    c.setLineWidth(0.55 * stroke_scale)
    c.line(_px(0), _py(22), _px(520), _py(22))
    c.line(_px(0), _py(15), _px(520), _py(15))
    c.line(_px(0), _py(9), _px(520), _py(9))

    # Torres corporativas e edifícios institucionais (contorno limpo navy + pormenores em ouro)
    buildings = [
        # (bx, bw, bh, style)
        (16, 44, 118, "step"),
        (68, 36, 92, "flat"),
        (114, 52, 162, "gable"),
        (174, 40, 110, "tower"),
        (222, 58, 198, "spire"),     # Torre principal financeira
        (288, 46, 146, "arch"),      # Edifício institucional / Banco Central
        (342, 60, 174, "modern"),    # Complexo tecnológico / industrial
        (410, 42, 128, "step"),
        (458, 46, 98, "dome"),       # Infraestrutura / sectorial
    ]

    for bx, bw, bh, bstyle in buildings:
        x0, x1 = _px(bx), _px(bx + bw)
        y0, y1 = _py(22), _py(22 + bh)
        c.setStrokeColor(primary_color)
        c.setLineWidth(0.85 * stroke_scale)
        c.rect(x0, y0, x1 - x0, y1 - y0, stroke=1, fill=0)

        # Fachadas verticais / grelha de janelas (traço fino)
        c.setLineWidth(0.42 * stroke_scale)
        cols = max(2, int(bw / 11))
        step_x = (x1 - x0) / (cols + 1)
        for ci in range(1, cols + 1):
            vx = x0 + ci * step_x
            c.line(vx, y0 + 6 * sy, vx, y1 - 6 * sy)

        # Frisos horizontais em ouro (elegância Pareto)
        c.setStrokeColor(gold_color)
        c.setLineWidth(0.75 * stroke_scale)
        rows = max(2, int(bh / 28))
        step_y = (y1 - y0) / (rows + 1)
        for ri in range(1, rows + 1):
            vy = y0 + ri * step_y
            c.line(x0 + 3 * sx, vy, x1 - 3 * sx, vy)

        # Coroamentos específicos
        c.setStrokeColor(primary_color)
        c.setLineWidth(0.85 * stroke_scale)
        xm = (x0 + x1) / 2.0
        if bstyle == "spire":
            c.line(x0 + 8 * sx, y1, xm, y1 + 26 * sy)
            c.line(xm, y1 + 26 * sy, x1 - 8 * sx, y1)
            c.setStrokeColor(gold_color)
            c.line(xm, y1 + 26 * sy, xm, y1 + 42 * sy)
            c.circle(xm, y1 + 44 * sy, 2.2 * stroke_scale, stroke=1, fill=0)
        elif bstyle == "gable":
            c.line(x0, y1, xm, y1 + 14 * sy)
            c.line(xm, y1 + 14 * sy, x1, y1)
        elif bstyle == "step":
            c.rect(x0 + 7 * sx, y1, (x1 - x0) - 14 * sx, 12 * sy, stroke=1, fill=0)
        elif bstyle == "arch":
            # Pórtico institucional com arcos dourados
            c.setStrokeColor(gold_color)
            c.arc(x0 + 6 * sx, y0, x1 - 6 * sx, y0 + 26 * sy, startAng=0, extent=180)
        elif bstyle == "dome":
            c.setStrokeColor(gold_color)
            c.arc(x0 + 4 * sx, y1 - 14 * sy, x1 - 4 * sx, y1 + 18 * sy, startAng=0, extent=180)

    # Elemento emblemático inferior direito: Ponte estaiada / corredor logístico SADC (Ouro + Navy)
    c.setStrokeColor(gold_color)
    c.setLineWidth(1.1 * stroke_scale)
    pylon_x = _px(316)
    c.line(pylon_x, _py(22), pylon_x, _py(196))
    for anchor_x in (250, 274, 296, 336, 360, 386):
        c.setLineWidth(0.55 * stroke_scale)
        c.line(pylon_x, _py(192), _px(anchor_x), _py(22))

    # Detalhe sectorial no canto esquerdo (grua portuária/industrial ou turbina eólica/solar)
    sec = (sector or "").strip().lower()
    if sec in ("energy", "water_sanitation"):
        c.setStrokeColor(gold_color)
        c.setLineWidth(0.9 * stroke_scale)
        tx, ty = _px(494), _py(158)
        c.line(tx, _py(22), tx, ty)
        for ang_dx, ang_dy in ((0, 26), (-22, -14), (22, -14)):
            c.line(tx, ty, tx + ang_dx * sx, ty + ang_dy * sy)
    elif sec in ("agriculture", "agroindustry", "livestock", "fisheries", "fada"):
        # Arcos botânicos e silos agro-industriais ao fundo
        c.setStrokeColor(gold_color)
        c.setLineWidth(0.75 * stroke_scale)
        c.circle(_px(42), _py(168), 16 * stroke_scale, stroke=1, fill=0)
        c.circle(_px(42), _py(168), 9 * stroke_scale, stroke=1, fill=0)

    c.restoreState()


def draw_pareto_cover_background(
    c,
    theme: ReportTheme,
    *,
    company_tax_id: str | None,
    year_label: str,
    currency: str,
    normative_label: str,
    brand_title: str = "VIABILIZA+ ÁFRICA",
    unit_label: str = "ViabilizA+ Market Intelligence",
    sector: str | None = None,
    report_kind: str | None = None,
    country: str | None = None,
    province: str | None = None,
    municipality: str | None = None,
    project_name: str | None = None,
    project_photos: list | None = None,
    branding: dict | None = None,
    consultancy_name: str | None = None,
    consultancy_license: str | None = None,
    contact_phone: str | None = None,
    contact_email: str | None = None,
    language: str = "pt",
    cover_model: str | None = None,
) -> None:
    """Desenha capa editorial multi-estilo (Standard e Premium) com bandeira nacional, marca e rodapé completo."""
    from app.domain.catalog.country_packs import get_country_pack
    from app.domain.catalog.report_cover_catalog import get_cover_model
    from app.infrastructure.pdf.sector_photos import (
        draw_cover_country_flag,
        draw_faded_cover_photo,
        draw_full_bleed_cover_backdrop,
        draw_header_logo,
        draw_segmented_hex_emblem,
        resolve_cover_logo_bytes,
        resolve_cover_photo_source,
    )

    W, H = A4
    raw_model = (
        cover_model
        or (branding.get("cover_style") if isinstance(branding, dict) else None)
        or "sector_flag_white"
    )
    model_id = get_cover_model(raw_model)["id"]
    is_dark_cover = model_id in (
        "navy_duotone_editorial",
        "candlestick_flag_premium",
        "sovereign_heritage_premium",
        "sovereign_map_executive_premium",
    )
    has_left_border = model_id == "sovereign_heritage_premium"
    margin_left = 2.15 * cm if model_id == "sovereign_map_executive_premium" else (1.65 * cm if not has_left_border else 1.75 * cm)
    margin_x = 1.65 * cm
    navy = PARETO_NAVY if theme.key in ("modern", "executive", "minimal") else theme.primary
    gold = PARETO_GOLD if theme.key != "corporate" else theme.accent_secondary
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    lang_norm = normalize_report_lang(language)
    en = lang_norm == "en"
    fr = lang_norm == "fr"
    cp_pack = get_country_pack(country)
    name_key = "name_fr" if fr else ("name_en" if en else "name_pt")
    country_display = str(cp_pack.get(name_key) or (country or "AO")).upper()

    c.saveState()
    bg_hex = "#FFFFFF" if theme.key != "classic" else "#FCFBF8"

    def _paint_cover() -> None:
        c.saveState()
        c.setFillColor(colors.HexColor(bg_hex))
        c.rect(0, 0, W, H, fill=1, stroke=0)

        cons_name = (consultancy_name or "").strip() or trilingue(
            lang_norm,
            "Equipa Técnica / Promotor",
            "Independent Advisory / Promoter",
            "Équipe Technique / Promoteur",
        )
        cons_lic = (consultancy_license or "").strip() or "SSoT VUIFF v1.0"
        tel_lbl = (contact_phone or "").strip() or "+244 923 605 853"
        mail_lbl = (contact_email or "").strip() or "comercial@viabiliza.africa"

        plat_pfx = trilingue(lang_norm, "Plataforma:", "Platform:", "Plateforme :")
        cons_pfx = trilingue(lang_norm, "Consultoria:", "Consultancy:", "Cabinet / Conseil :")
        lic_pfx = trilingue(lang_norm, "Licença da Consultoria:", "License:", "Licence :")
        tel_pfx = trilingue(lang_norm, "Telefone:", "Phone:", "Téléphone :")
        mail_pfx = "E-mail:"
        nif_lbl = f"NIF {company_tax_id}" if company_tax_id else normative_label
        logo_bytes = resolve_cover_logo_bytes(project_photos=project_photos, branding=branding)
        right_edge = W - margin_x

        if is_dark_cover:
            inset = 0.42 * cm if model_id == "navy_duotone_editorial" else 0.0
            draw_full_bleed_cover_backdrop(
                c,
                country=country,
                cover_model=model_id,
                x=inset,
                y=inset,
                width=W - 2 * inset,
                height=H - 2 * inset,
            )

            # Cabeçalho superior em branco + ouro (esquerda = marca + língua do país; direita = logótipo + NIF)
            drawn_custom_logo = draw_header_logo(
                c,
                logo_bytes=logo_bytes,
                x=right_edge - 2.0 * cm,
                y=H - 2.15 * cm,
                max_w=2.0 * cm,
                max_h=0.90 * cm,
            )
            if not drawn_custom_logo:
                draw_segmented_hex_emblem(
                    c,
                    cx=margin_left + 0.34 * cm,
                    cy=H - 1.56 * cm,
                    radius=0.34 * cm,
                    navy_color=colors.white,
                    gold_color=gold,
                    bg_color=colors.HexColor("#0B2265"),
                )
            brand_lx = margin_left + (0.0 if drawn_custom_logo else 0.86 * cm)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 11.5)
            c.drawString(brand_lx, H - 1.48 * cm, brand_title)
            c.setFillColor(colors.HexColor("#E2E8F0"))
            c.setFont("Helvetica", 6.5)
            c.drawString(
                brand_lx,
                H - 1.80 * cm,
                f"{plat_pfx} ViabilizA+ África  ·  {trilingue(lang_norm, 'ESTUDO DE VIABILIDADE', 'FEASIBILITY STUDY', 'ÉTUDE DE FAISABILITÉ')}",
            )

            # Selo/etiqueta oficial do país na língua oficial do país
            c.setFillColor(colors.HexColor("#FDE68A"))
            c.setFont("Helvetica-Bold", 8.2)
            report_tag = (
                f"{trilingue(lang_norm, 'RELATÓRIO DE VIABILIDADE', 'FEASIBILITY REPORT', 'RAPPORT DE FAISABILITÉ')} — {country_display}"
            )
            c.drawString(margin_left, H - 2.65 * cm, report_tag)

            # Metadados topo direito em branco / ouro
            meta_rx = right_edge - (2.15 * cm if drawn_custom_logo else 0.0)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawRightString(meta_rx, H - 1.50 * cm, unit_label)
            c.setFillColor(colors.HexColor("#FDE68A"))
            c.setFont("Helvetica-Bold", 7.3)
            c.drawRightString(meta_rx, H - 1.85 * cm, f"{year_label} · {currency} · {nif_lbl}")

            # Rodapé escuro semi-translúcido na base com todas as informações institucionais
            c.saveState()
            c.setFillColor(colors.Color(0.03, 0.06, 0.14, alpha=0.82))
            fx0 = 1.05 * cm if has_left_border else inset
            c.rect(fx0, inset, W - fx0 - inset, 2.15 * cm, fill=1, stroke=0)
            c.setStrokeColor(colors.HexColor("#D97706"))
            c.setLineWidth(0.75)
            c.line(fx0, inset + 2.15 * cm, W - inset, inset + 2.15 * cm)
            c.restoreState()

            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.4)
            c.drawString(margin_left, inset + 1.44 * cm, f"{plat_pfx} ViabilizA+ África  ·  {cons_pfx} {cons_name[:42]}")
            c.setFillColor(colors.HexColor("#FDE68A"))
            c.drawRightString(right_edge, inset + 1.44 * cm, f"{lic_pfx} {cons_lic[:36]}")

            c.setFillColor(colors.HexColor("#CBD5E1"))
            c.setFont("Helvetica", 7.2)
            c.drawString(margin_left, inset + 0.90 * cm, f"{tel_pfx} {tel_lbl[:28]}  ·  {mail_pfx} {mail_lbl[:40]}")
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 7.0)
            c.drawRightString(
                right_edge,
                inset + 0.90 * cm,
                f"© {year_label} {brand_title} · www.viabiliza-africa.com",
            )
            c.restoreState()
            return

        if model_id == "geometric_diagonal":
            # Painéis geométricos diagonais modernos na metade inferior + acento lateral dourado
            accent_hex = "#B91C1C" if str(country or "AO").upper() == "AO" else (theme.primary_hex or "#0B2265")
            c.setFillColor(colors.HexColor("#F1F5F9"))
            c.rect(0, 2.18 * cm, W, 9.6 * cm, fill=1, stroke=0)

            c.setFillColor(PARETO_NAVY)
            p_rib = c.beginPath()
            p_rib.moveTo(0, 6.2 * cm)
            p_rib.lineTo(W, 11.4 * cm)
            p_rib.lineTo(W, 9.5 * cm)
            p_rib.lineTo(0, 4.3 * cm)
            p_rib.close()
            c.drawPath(p_rib, stroke=0, fill=1)

            c.setFillColor(gold)
            p_gold = c.beginPath()
            p_gold.moveTo(0, 4.3 * cm)
            p_gold.lineTo(W, 9.5 * cm)
            p_gold.lineTo(W, 9.15 * cm)
            p_gold.lineTo(0, 3.95 * cm)
            p_gold.close()
            c.drawPath(p_gold, stroke=0, fill=1)

            c.setFillColor(colors.HexColor(accent_hex))
            p_bot = c.beginPath()
            p_bot.moveTo(W, 2.18 * cm)
            p_bot.lineTo(W, 9.15 * cm)
            p_bot.lineTo(W * 0.14, 2.18 * cm)
            p_bot.close()
            c.drawPath(p_bot, stroke=0, fill=1)

        # Topo esquerdo: Bandeira ondulante do país do projecto (AO, ZA, SADC/África)
        draw_cover_country_flag(
            c,
            country=country,
            x=0,
            y=H - 5.15 * cm,
            width=12.6 * cm,
            height=5.15 * cm,
            bg_hex=bg_hex,
        )

        # Topo direito (sobre área clara à direita da bandeira): Logótipo + Marca Institucional + NIF/Moeda
        drawn_custom_logo = draw_header_logo(
            c,
            logo_bytes=logo_bytes,
            x=right_edge - 1.90 * cm,
            y=H - 1.98 * cm,
            max_w=1.90 * cm,
            max_h=0.82 * cm,
        )
        if drawn_custom_logo:
            brand_rx = right_edge - 2.08 * cm
        else:
            draw_segmented_hex_emblem(
                c,
                cx=right_edge - 0.34 * cm,
                cy=H - 1.56 * cm,
                radius=0.34 * cm,
                navy_color=navy,
                gold_color=gold,
                bg_color=colors.HexColor(bg_hex),
            )
            brand_rx = right_edge - 0.86 * cm

        c.setFillColor(navy)
        c.setFont("Helvetica-Bold", 11.0)
        c.drawRightString(brand_rx, H - 1.48 * cm, brand_title)
        c.setFillColor(PARETO_MUTED)
        c.setFont("Helvetica", 6.2)
        c.drawRightString(
            brand_rx,
            H - 1.80 * cm,
            f"{trilingue(lang_norm, 'ESTUDOS DE VIABILIDADE', 'FEASIBILITY STUDIES', 'ÉTUDES DE FAISABILITÉ')} · {country_display}",
        )

        # Filete curto à direita e metadados editoriais (Unidade + Ano + Moeda + NIF)
        c.setStrokeColor(PARETO_LINE)
        c.setLineWidth(0.55)
        c.line(right_edge - 6.8 * cm, H - 2.15 * cm, right_edge, H - 2.15 * cm)

        c.setFillColor(navy)
        c.setFont("Helvetica-Bold", 8.6)
        c.drawRightString(right_edge, H - 2.55 * cm, unit_label)
        c.setFillColor(gold)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawRightString(right_edge, H - 2.88 * cm, f"{year_label} · {currency} · {nif_lbl}")

        if model_id == "sector_flag_white":
            # Fotografia em alta resolução contextual (Sector / Indústria / País) a toda a largura acima do rodapé
            cover_src = resolve_cover_photo_source(
                sector=sector,
                country=country,
                province=province,
                municipality=municipality,
                project_name=project_name,
                report_kind=report_kind,
                project_photos=project_photos,
                branding=branding,
            )
            if cover_src is not None and hasattr(cover_src, "exists"):
                draw_faded_cover_photo(
                    c,
                    photo_path=cover_src,
                    x=0,
                    y=2.18 * cm,
                    width=W,
                    height=11.75 * cm,
                    top_bg_hex=bg_hex,
                    tint_hex=theme.primary_hex,
                    tint_strength=0.05,
                    max_alpha=255,
                    fade_top_start=0.01,
                    fade_top_end=0.14,
                )
            elif cover_src is not None:
                from app.infrastructure.pdf.sector_photos import draw_hd_cover_photo

                draw_hd_cover_photo(
                    c,
                    source=cover_src,
                    x=0,
                    y=2.18 * cm,
                    width=W,
                    height=11.75 * cm,
                    border_color=None,
                    corner_radius=0.0,
                )
            else:
                draw_architectural_skyline_vector(
                    c,
                    x=margin_x * 0.55,
                    y=2.25 * cm,
                    width=W - margin_x * 1.1,
                    height=10.0 * cm,
                    primary_color=navy,
                    gold_color=gold,
                    stroke_scale=1.0,
                    sector=sector,
                )

        # Rodapé institucional completo em faixa branca limpa na base
        c.setFillColor(colors.HexColor(bg_hex))
        c.rect(0, 0, W, 2.18 * cm, fill=1, stroke=0)
        c.setStrokeColor(PARETO_LINE)
        c.setLineWidth(0.65)
        c.line(0, 2.18 * cm, W, 2.18 * cm)

        c.setFillColor(navy)
        c.setFont("Helvetica-Bold", 7.4)
        c.drawString(margin_x, 1.46 * cm, f"{plat_pfx} ViabilizA+ África  ·  {cons_pfx} {cons_name[:44]}")
        c.setFillColor(PARETO_PINE)
        c.drawRightString(W - margin_x, 1.46 * cm, f"{lic_pfx} {cons_lic[:36]}")

        c.setFillColor(PARETO_MUTED)
        c.setFont("Helvetica", 7.2)
        c.drawString(margin_x, 0.92 * cm, f"{tel_pfx} {tel_lbl[:28]}  ·  {mail_pfx} {mail_lbl[:42]}")
        c.setFillColor(navy)
        c.setFont("Helvetica-Bold", 7.0)
        c.drawRightString(
            W - margin_x,
            0.92 * cm,
            f"© {year_label} {brand_title} · www.viabiliza-africa.com",
        )

        # Detalhe arquitectónico subtil no canto inferior direito (linhas geométricas discretas)
        c.setStrokeColor(PARETO_LINE)
        c.setLineWidth(0.55)
        c.line(W - 0.55 * cm, 0.28 * cm, W - 0.55 * cm, 0.72 * cm)
        c.line(W - 1.25 * cm, 0.28 * cm, W - 0.55 * cm, 0.28 * cm)
        c.restoreState()

    c.restoreState()
    _prepend_canvas_ops(c, _paint_cover)


def extract_pareto_cover_context(
    data,
    *,
    report_kind: str = "international",
    unit_label: str = "ViabilizA+ Market Intelligence",
    normative_label: str = "IFC · IFRS · VUIFF v1.0",
    lang: str | None = None,
) -> dict:
    """Extrai de forma uniforme o contexto de branding, localidade e fotos para capas Pareto."""
    p = data.project
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    lang_norm = normalize_report_lang(lang or getattr(data, "report_language", "pt"))
    dossier = getattr(p, "bankable_dossier", None)
    bd_brand = dossier.get("branding") if isinstance(dossier, dict) else None
    data_brand = getattr(data, "branding", None)
    branding = {
        **(bd_brand if isinstance(bd_brand, dict) else {}),
        **(data_brand if isinstance(data_brand, dict) else {}),
    }
    cover_model = getattr(data, "cover_model", None) or branding.get("cover_style") or "sector_flag_white"
    return {
        "company_tax_id": getattr(p, "company_tax_id", None),
        "year_label": str(datetime.now().year),
        "currency": getattr(data, "report_currency", None) or getattr(p, "currency", None) or "AOA",
        "normative_label": normative_label,
        "brand_title": trilingue(lang_norm, "VIABILIZA+ ÁFRICA", "VIABILIZA+ AFRICA", "VIABILIZA+ AFRIQUE"),
        "unit_label": unit_label,
        "sector": getattr(p, "sector", None),
        "report_kind": report_kind,
        "country": getattr(p, "country", None),
        "province": getattr(p, "company_province", None),
        "municipality": getattr(p, "company_municipality", None),
        "project_name": getattr(p, "name", None),
        "project_photos": list(getattr(data, "project_photos", None) or []),
        "branding": branding,
        "consultancy_name": branding.get("consultancy_name") or branding.get("office_name"),
        "consultancy_license": branding.get("consultancy_license") or branding.get("license_number"),
        "contact_phone": (
            branding.get("consultancy_phone")
            or getattr(p, "company_phone", None)
            or getattr(p, "rep_phone", None)
        ),
        "contact_email": (
            branding.get("consultancy_email")
            or getattr(p, "company_email", None)
            or getattr(p, "rep_email", None)
        ),
        "language": lang_norm,
        "cover_model": cover_model,
    }


def build_pareto_cover_flowables(
    *,
    eyebrow: str,
    headline: str,
    promoter_name: str,
    scope_label: str,
    location_label: str,
    sector_label: str,
    horizon_years: int,
    currency: str,
    normative_short: str,
    language: str = "pt",
    primary_color: colors.Color | None = None,
    width: float = 18.0 * cm,
    top_spacer: float = 3.65 * cm,
    cover_model: str | None = None,
) -> list:
    """Constrói os elementos editoriais centrados da capa com letra ampliada (Página 1 + PageBreak)."""
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    lang_norm = normalize_report_lang(language)
    yr_unit = trilingue(lang_norm, "Anos", "Years", "Ans")
    model_id = (cover_model or "sector_flag_white").strip().lower()
    is_dark = model_id in (
        "navy_duotone_editorial",
        "candlestick_flag_premium",
        "sovereign_heritage_premium",
        "sovereign_map_executive_premium",
    )

    title_color = colors.white if is_dark else (primary_color or PARETO_NAVY)
    eye_hex = "#FDE68A" if is_dark else PARETO_PINE_HEX
    prom_hex = "#F8FAFC" if is_dark else PARETO_NAVY_HEX
    period_hex = "#CBD5E1" if is_dark else PARETO_MUTED_HEX
    meta_lbl_hex = "#FDE68A" if is_dark else PARETO_MUTED_HEX
    meta_val_hex = "#FFFFFF" if is_dark else PARETO_NAVY_HEX
    rule_col = colors.HexColor("#D97706") if is_dark else PARETO_NAVY
    grid_col = colors.Color(1, 1, 1, alpha=0.28) if is_dark else PARETO_LINE

    promoter_lbl = _xml_esc(promoter_name or trilingue(lang_norm, "Promotor", "Promoter", "Promoteur"))
    promoter_prefix = trilingue(lang_norm, "Empresa Promotora:", "Promoter Company:", "Entreprise Promotrice :")
    promoter_line = f"<b>{promoter_prefix}</b> {promoter_lbl}"
    now_year = datetime.now().year
    end_year = now_year + max(int(horizon_years or 5), 1) - 1

    eff_top_spacer = (
        9.4 * cm
        if model_id == "sovereign_map_executive_premium"
        else (4.25 * cm if is_dark else top_spacer)
    )
    flows: list = [Spacer(1, eff_top_spacer)]
    flows.append(
        Paragraph(
            f"<font color='{eye_hex}'>▸ <b>{_xml_esc(eyebrow)}</b></font>",
            ParagraphStyle(
                "ParCovEye",
                fontName="Helvetica-Bold",
                fontSize=8.4,
                leading=11.0,
                alignment=TA_CENTER,
            ),
        )
    )
    flows.append(Spacer(1, 0.26 * cm))

    h_len = len(headline or "")
    t_size = 24.0 if (h_len > 62 or width < 17.6 * cm) else 26.5
    t_lead = t_size + 4.5
    flows.append(
        Paragraph(
            f"<b>{_xml_esc(headline)}</b>",
            ParagraphStyle(
                "ParCovTitle",
                fontName="Helvetica-Bold",
                fontSize=t_size,
                leading=t_lead,
                alignment=TA_CENTER,
                textColor=title_color,
            ),
        )
    )
    flows.append(Spacer(1, 0.30 * cm))
    flows.append(
        Paragraph(
            f"<font color='{prom_hex}'>{promoter_line}</font>",
            ParagraphStyle(
                "ParCovPromoter",
                fontName="Helvetica",
                fontSize=14.0,
                leading=17.5,
                alignment=TA_CENTER,
            ),
        )
    )
    flows.append(
        Paragraph(
            f"<font color='{period_hex}'>{_xml_esc(location_label)} · {now_year}–{end_year}</font>",
            ParagraphStyle(
                "ParCovPeriod",
                fontName="Helvetica",
                fontSize=10.5,
                leading=13.5,
                alignment=TA_CENTER,
            ),
        )
    )
    flows.append(Spacer(1, 0.34 * cm))

    meta_cells = [
        Paragraph(
            f"<font size='6.8' color='{meta_lbl_hex}'><b>{trilingue(lang_norm, 'FINALIDADE / ESCOPO', 'DOCUMENT SCOPE', 'OBJET DE L\'ÉTUDE')}</b></font><br/>"
            f"<font size='8.8' color='{meta_val_hex}'><b>{_xml_esc(scope_label)}</b></font>",
            ParagraphStyle("CovM1", leading=11.5),
        ),
        Paragraph(
            f"<font size='6.8' color='{meta_lbl_hex}'><b>{trilingue(lang_norm, 'LOCALIZAÇÃO', 'LOCATION', 'LOCALISATION')}</b></font><br/>"
            f"<font size='8.8' color='{meta_val_hex}'><b>{_xml_esc(location_label)}</b></font>",
            ParagraphStyle("CovM2", leading=11.5),
        ),
        Paragraph(
            f"<font size='6.8' color='{meta_lbl_hex}'><b>{trilingue(lang_norm, 'SECTOR &amp; HORIZONTE', 'SECTOR &amp; HORIZON', 'SECTEUR &amp; HORIZON')}</b></font><br/>"
            f"<font size='8.8' color='{meta_val_hex}'><b>{_xml_esc(sector_label)} · {int(horizon_years)} {yr_unit}</b></font>",
            ParagraphStyle("CovM3", leading=11.5),
        ),
        Paragraph(
            f"<font size='6.8' color='{meta_lbl_hex}'><b>{trilingue(lang_norm, 'MOEDA &amp; NORMATIVO', 'CURRENCY &amp; STANDARD', 'DEVISE &amp; RÉFÉRENTIEL')}</b></font><br/>"
            f"<font size='8.8' color='{meta_val_hex}'><b>{_xml_esc(currency)} · {_xml_esc(normative_short[:28])}</b></font>",
            ParagraphStyle("CovM4", leading=11.5),
        ),
    ]
    w1 = round(width * 0.27, 2)
    w_rest = round((width - w1) / 3.0, 2)
    meta_strip = Table([meta_cells], colWidths=[w1, w_rest, w_rest, width - w1 - 2 * w_rest])
    tbl_styles = [
        ("LINEABOVE", (0, 0), (-1, 0), 1.15, rule_col),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, grid_col),
        ("LINEBEFORE", (1, 0), (-1, 0), 0.5, grid_col),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (0, 0), 0 if not is_dark else 6),
    ]
    if is_dark:
        tbl_styles.append(("BACKGROUND", (0, 0), (-1, -1), colors.Color(0.04, 0.08, 0.18, alpha=0.52)))
    meta_strip.setStyle(TableStyle(tbl_styles))
    flows.append(meta_strip)
    flows.append(PageBreak())
    return flows


def build_pareto_cover_for_bundle(
    data,
    *,
    eyebrow: str,
    headline: str,
    scope_label: str,
    normative_short: str,
    primary_color: colors.Color | None = None,
    width: float = 18.0 * cm,
    horizon_years: int | None = None,
    top_spacer: float = 3.65 * cm,
    include_page_break: bool = True,
) -> list:
    """Wrapper de conveniência que deriva localidade, promotor e sector directamente de ReportDataBundle."""
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    p = data.project
    lang = normalize_report_lang(getattr(data, "report_language", "pt"))
    promoter_lbl = p.company_name or getattr(p, "owner_name", None) or p.name
    prov = getattr(p, "company_province", None) or trilingue(lang, "Sede", "HQ", "Siège")
    muni = getattr(p, "company_municipality", None) or prov
    country_lbl = getattr(p, "country", None) or "AO"
    loc_lbl = f"{muni}, {prov} · {country_lbl}" if muni.lower() != prov.lower() else f"{prov} · {country_lbl}"
    sector_lbl = str(getattr(p, "sector", None) or "Multisector").replace("_", " ").title()
    horizon = horizon_years or max(int(getattr(p, "horizon_years", None) or 5), 1)
    currency = getattr(data, "report_currency", None) or getattr(p, "currency", None) or "AOA"
    dossier = getattr(p, "bankable_dossier", None)
    bd_brand = dossier.get("branding") if isinstance(dossier, dict) else {}
    cover_model = getattr(data, "cover_model", None) or (bd_brand.get("cover_style") if isinstance(bd_brand, dict) else None)
    eff_width = min(width, 16.8 * cm) if cover_model == "sovereign_heritage_premium" else width
    flows = build_pareto_cover_flowables(
        eyebrow=eyebrow,
        headline=headline,
        promoter_name=promoter_lbl,
        scope_label=scope_label,
        location_label=loc_lbl,
        sector_label=sector_lbl,
        horizon_years=horizon,
        currency=currency,
        normative_short=normative_short,
        language=lang,
        primary_color=primary_color,
        width=eff_width,
        top_spacer=top_spacer,
        cover_model=cover_model,
    )
    if not include_page_break and flows and isinstance(flows[-1], PageBreak):
        return flows[:-1]
    return flows


def draw_inner_guard_background(
    c,
    *,
    year_label: str,
    country_label: str,
    sector_label: str,
    project_name: str,
) -> None:
    """Página 2 de Guarda Institucional: Azul Petróleo profundo (#0E3A5D) com line-art em creme."""
    W, H = A4
    margin_x = 1.65 * cm

    def _paint_guard() -> None:
        c.saveState()
        c.setFillColor(PARETO_PETROL)
        c.rect(0, 0, W, H, fill=1, stroke=0)

        # Line-art estilizado ao centro-esquerda em tom creme translúcido
        draw_architectural_skyline_vector(
            c,
            x=-1.0 * cm,
            y=H * 0.16,
            width=W * 0.88,
            height=H * 0.52,
            primary_color=colors.Color(0.92, 0.95, 0.98, alpha=0.42),
            gold_color=colors.Color(0.85, 0.72, 0.44, alpha=0.58),
            stroke_scale=1.15,
        )

        # Emblema triangular minimalista + legenda discreta no terço inferior direito
        tx, ty = W - margin_x - 6.8 * cm, 3.8 * cm
        p = c.beginPath()
        p.moveTo(tx, ty + 0.35 * cm)
        p.lineTo(tx + 0.38 * cm, ty + 0.54 * cm)
        p.lineTo(tx, ty + 0.73 * cm)
        p.close()
        c.setFillColor(PARETO_PINE)
        c.drawPath(p, stroke=0, fill=1)

        c.setFillColor(colors.Color(0.94, 0.96, 0.98, alpha=0.90))
        c.setFont("Helvetica-Bold", 8.0)
        c.drawString(tx + 0.55 * cm, ty + 0.52 * cm, f"{project_name[:42]}")
        c.setFont("Helvetica", 7.4)
        c.setFillColor(colors.Color(0.82, 0.88, 0.94, alpha=0.82))
        c.drawString(tx + 0.55 * cm, ty + 0.18 * cm, f"{country_label} · {sector_label} · {year_label}")
        c.restoreState()

    _prepend_canvas_ops(c, _paint_guard)


def draw_pareto_back_cover_background(
    c,
    *,
    year_label: str,
    theme: ReportTheme,
    language: str = "pt",
) -> None:
    """Contracapa institucional em Navy profundo (#0F2B46) com emblema em pílula branca e contactos."""
    from app.infrastructure.pdf.sector_photos import draw_segmented_hex_emblem
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    W, H = A4
    margin_x = 1.65 * cm
    lang_norm = normalize_report_lang(language)

    def _paint_back() -> None:
        c.saveState()
        c.setFillColor(PARETO_NAVY)
        c.rect(0, 0, W, H, fill=1, stroke=0)

        # Marca d'água arquitectónica subtil na parte inferior direita
        draw_architectural_skyline_vector(
            c,
            x=W * 0.22,
            y=0.6 * cm,
            width=W * 0.82,
            height=7.5 * cm,
            primary_color=colors.Color(0.25, 0.42, 0.58, alpha=0.28),
            gold_color=colors.Color(0.78, 0.59, 0.25, alpha=0.22),
            stroke_scale=0.95,
        )

        # Pílula branca no topo esquerdo com logótipo ViabilizA+ África (exactamente ao estilo Pareto p.99)
        pill_w, pill_h = 5.2 * cm, 2.35 * cm
        pill_y = H - 1.8 * cm - pill_h
        c.setFillColor(colors.white)
        c.roundRect(margin_x, pill_y, pill_w, pill_h, 10, fill=1, stroke=0)

        draw_segmented_hex_emblem(
            c,
            cx=margin_x + 0.95 * cm,
            cy=pill_y + pill_h / 2.0,
            radius=0.52 * cm,
            navy_color=PARETO_NAVY,
            gold_color=PARETO_GOLD,
            bg_color=colors.white,
        )
        c.setFillColor(PARETO_NAVY)
        c.setFont("Helvetica-Bold", 11.5)
        c.drawString(margin_x + 1.72 * cm, pill_y + pill_h / 2.0 + 0.12 * cm, "VIABILIZA+")
        c.setFillColor(PARETO_GOLD)
        c.setFont("Helvetica-Bold", 9.0)
        c.drawString(margin_x + 1.72 * cm, pill_y + pill_h / 2.0 - 0.32 * cm, "ÁFRICA")

        # Rodapé de copyright + morada e contactos
        foot_y = 3.2 * cm
        c.setFillColor(colors.Color(0.75, 0.82, 0.89, alpha=0.88))
        c.setFont("Helvetica", 7.4)
        c.drawString(
            margin_x,
            foot_y + 1.35 * cm,
            f"© {year_label} ViabilizA+ África. {trilingue(lang_norm, 'Todos os direitos reservados.', 'All rights reserved.', 'Tous droits réservés.')}",
        )
        c.setStrokeColor(colors.Color(0.40, 0.53, 0.66, alpha=0.55))
        c.setLineWidth(0.55)
        c.line(margin_x, foot_y + 1.05 * cm, W - margin_x, foot_y + 1.05 * cm)

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(margin_x, foot_y + 0.62 * cm, trilingue(lang_norm, "JURISDIÇÃO & SEDE", "JURISDICTION & HQ", "JURIDICTION & SIÈGE"))
        c.drawString(margin_x + 7.2 * cm, foot_y + 0.62 * cm, trilingue(lang_norm, "CONTACTOS", "CONTACTS", "CONTACTS"))

        c.setFillColor(colors.Color(0.84, 0.89, 0.94, alpha=0.92))
        c.setFont("Helvetica", 7.5)
        country_lbl = str(getattr(c, "country_label", "") or "").strip()
        is_ao = (not country_lbl) or ("angola" in country_lbl.lower())
        hq_line = (
            "Talatona, Luanda · Angola"
            if (is_ao and lang_norm == "pt")
            else (
                f"{country_lbl} · {trilingue(lang_norm, 'Hub Regional África', 'SADC Regional Hub', 'Pôle Régional Africain')}"
                if country_lbl
                else trilingue(lang_norm, "SADC · Cobertura Pan-Africana", "SADC · Pan-African Coverage", "SADC · Couverture Panafricaine")
            )
        )
        sub_line = trilingue(
            lang_norm,
            "Comunidade SADC & Mercados Africanos",
            "SADC & Pan-African Advisory Network",
            "Réseau Panafricain de Conseil & SADC / OHADA",
        )
        c.drawString(margin_x, foot_y + 0.24 * cm, hq_line)
        c.drawString(margin_x, foot_y - 0.12 * cm, sub_line)

        c.drawString(margin_x + 7.2 * cm, foot_y + 0.24 * cm, "WhatsApp / Tel: +244 923 605 853")
        c.drawString(margin_x + 7.2 * cm, foot_y - 0.12 * cm, "comercial@viabiliza.africa · www.viabiliza-africa.com")
        c.restoreState()

    _prepend_canvas_ops(c, _paint_back)


# ---------------------------------------------------------------------------
# PRIMITIVAS DE LAYOUT EDITORIAIS (KPI STRIP, ACTION TITLE, CAIXA, DIVISOR)
# ---------------------------------------------------------------------------

def build_triangle_marker(color: colors.Color = PARETO_PINE, size: float = 10.0) -> Drawing:
    """Marcador triangular editorial usado em capas, divisores de capítulo e títulos."""
    from reportlab.graphics.shapes import Polygon

    d = Drawing(size + 2, size + 2)
    d.add(Polygon([0, 0, size, size * 0.5, 0, size], fillColor=color, strokeColor=color, strokeWidth=0))
    return d


def build_action_title_block(
    headline: str,
    lead_text: str,
    theme: ReportTheme,
    *,
    width: float = 18.0 * cm,
) -> list:
    """Título analítico (Action Title) que resume a tese + parágrafo introdutório curto."""
    navy = PARETO_NAVY if theme.key in ("modern", "executive", "minimal") else theme.primary
    h_style = ParagraphStyle(
        f"ActTitle_{theme.key}",
        fontName="Helvetica-Bold",
        fontSize=11.0,
        leading=14.0,
        textColor=navy,
        spaceBefore=2,
        spaceAfter=3,
    )
    l_style = ParagraphStyle(
        f"ActLead_{theme.key}",
        fontName="Helvetica",
        fontSize=8.3,
        leading=11.4,
        alignment=TA_JUSTIFY,
        textColor=theme.text_dark,
        spaceAfter=5,
    )
    return [Paragraph(headline, h_style), Paragraph(lead_text, l_style)]


def build_pareto_signatory_box(
    profile: dict,
    *,
    lang: str = "pt",
    statement_kind: str = "dre",
    theme: ReportTheme | None = None,
    width: float = 18.0 * cm,
    dark: bool = False,
) -> KeepTogether:
    """Bloco institucional de subscrição técnica com Cédula Profissional e enquadramento legal."""
    lang_norm = normalize_report_lang(lang)
    rows_txt = build_statement_signatory_rows(profile or {}, lang=lang_norm, statement_kind=statement_kind)
    navy = theme.primary if theme else PARETO_NAVY
    accent = theme.accent if theme else PARETO_GOLD
    bg = colors.HexColor("#0D243C") if dark else colors.HexColor("#F8FAFC")
    border_c = colors.HexColor("#2C4A68") if dark else PARETO_LINE
    title_hex = "#FDE68A" if dark else (theme.primary_hex if theme else PARETO_NAVY_HEX)
    text_hex = "#F1F5F9" if dark else "#1E293B"
    muted_hex = "#CBD5E1" if dark else "#475569"

    lines = [
        f"<font color='{title_hex}' size='7.4'><b>{_xml_esc(rows_txt['scope_label'])}</b></font>",
        f"<font color='{text_hex}' size='8.0'><b>{_xml_esc(rows_txt['tech_title'])}</b></font>  "
        f"<font color='{muted_hex}' size='7.5'>·  {_xml_esc(rows_txt['reg_line'])}</font>",
    ]
    if rows_txt.get("eng_line"):
        lines.append(f"<font color='{text_hex}' size='7.4'><b>{_xml_esc(rows_txt['eng_line'])}</b></font>")
    if rows_txt.get("joint_seal_badge"):
        seal_hex = "#FDE68A" if dark else "#047857"
        lines.append(f"<font color='{seal_hex}' size='7.3'><b>✓ {_xml_esc(rows_txt['joint_seal_badge'])}</b></font>")
    if rows_txt.get("hist_line"):
        lines.append(f"<font color='{muted_hex}' size='7.2'><b>{_xml_esc(rows_txt['hist_line'])}</b></font>")
    if not dark:
        sig_lbl = trilingue(lang_norm, "Rubrica / Assinatura:", "Signature:", "Signature :")
        lines.append(
            f"<font color='{muted_hex}' size='7.0'>{_xml_esc(sig_lbl)} ________________________________________</font>"
        )
    lines.append(f"<font color='{muted_hex}' size='6.4'>{_xml_esc(rows_txt['legal_note'])}</font>")

    tbl = Table(
        [[Paragraph("<br/>".join(lines), ParagraphStyle(f"SigBox_{statement_kind}_{'D' if dark else 'L'}", leading=9.8))]],
        colWidths=[width],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.65, border_c),
                ("LINEABOVE", (0, 0), (-1, 0), 1.8, accent if dark else navy),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5 if dark else 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5 if dark else 6),
            ]
        )
    )
    return KeepTogether([tbl])


def build_pareto_kpi_hero_strip(
    kpis: list[tuple[str, str, str]],
    theme: ReportTheme,
    *,
    width: float = 18.0 * cm,
) -> Table:
    """Faixa KPI Pareto de 3 colunas sem caixas pesadas: filete superior forte + números grandes + divisórias finas."""
    n = min(3, max(1, len(kpis)))
    col_w = width / n
    navy = PARETO_NAVY if theme.key in ("modern", "executive", "minimal") else theme.primary
    cells = []
    for label, big_val, sub_note in kpis[:n]:
        p = Paragraph(
            f"<font size='7.0' color='{PARETO_MUTED_HEX}'><b>{label.upper()}</b></font><br/>"
            f"<font size='15.5' color='{theme.primary_hex}'><b>{big_val}</b></font><br/>"
            f"<font size='6.8' color='{PARETO_STEEL_HEX}'>{sub_note}</font>",
            ParagraphStyle(f"PKpi_{theme.key}", fontName="Helvetica", leading=15.0, alignment=TA_LEFT),
        )
        cells.append(p)

    t = Table([cells], colWidths=[col_w] * n)
    cmds = [
        ("LINEABOVE", (0, 0), (-1, 0), 1.8, navy),
        ("LINEBELOW", (0, -1), (-1, -1), 0.7, PARETO_LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if n > 1:
        cmds.append(("LINEBEFORE", (1, 0), (-1, -1), 0.6, PARETO_LINE))
    t.setStyle(TableStyle(cmds))
    return t


def build_figure_caption_header(
    fig_label: str,
    title: str,
    badge_text: str,
    theme: ReportTheme,
    *,
    width: float = 18.0 * cm,
    register_as_figure: bool = True,
) -> list:
    """Cabeçalho editorial 'FIGURA N - Título' com pílula de categoria à direita e registo no índice."""
    left_p = Paragraph(
        f"<font color='{theme.primary_hex}'><b>{fig_label} - {title}</b></font>",
        ParagraphStyle(f"FigHdr_{theme.key}", fontName="Helvetica-Bold", fontSize=8.2, leading=10.5),
    )
    badge_p = Paragraph(
        f"<b>{badge_text.upper()}</b>",
        ParagraphStyle(f"FigBdg_{theme.key}", fontName="Helvetica-Bold", fontSize=6.4, leading=8.5, textColor=colors.white, alignment=TA_CENTER),
    )
    badge_tbl = Table([[badge_p]], colWidths=[2.35 * cm])
    badge_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PARETO_PINE if theme.key != "executive" else theme.primary),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    row_t = Table([[left_p, badge_tbl]], colWidths=[width - 2.45 * cm, 2.45 * cm])
    row_t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, PARETO_LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    out: list = []
    if register_as_figure:
        out.append(FigureEntryAnchor(fig_label, title))
    out.append(row_t)
    return out


def build_source_note(
    source: str,
    note: str | None = None,
    *,
    width: float = 18.0 * cm,
    language: str = "pt",
) -> Paragraph:
    """Linha de fonte e nota metodológica discreta por baixo de gráficos e quadros."""
    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    lang_norm = normalize_report_lang(language)
    src_lbl = trilingue(lang_norm, "Fonte:", "Source:", "Source :")
    note_lbl = trilingue(lang_norm, "Nota:", "Note:", "Note :")
    txt = f"<font color='{PARETO_MUTED_HEX}' size='6.6'><b>{src_lbl}</b> {source}"
    if note:
        txt += f" · <i>{note_lbl} {note}</i>"
    txt += "</font>"
    return Paragraph(txt, ParagraphStyle("SrcNote", fontName="Helvetica", fontSize=6.6, leading=8.8, spaceBefore=2, spaceAfter=4))


def build_editorial_caixa(
    caixa_num: int,
    title: str,
    paragraphs: list[str],
    theme: ReportTheme,
    *,
    width: float = 18.0 * cm,
    label_prefix: str = "CAIXA",
) -> Table:
    """Bloco 'CAIXA N' ao estilo Pareto: fundo creme (#F4F6F1), barra lateral oliva e pílula verde-pinho."""
    pill = Table(
        [[Paragraph(f"<b>{label_prefix} {caixa_num}</b>", ParagraphStyle(f"CxP_{caixa_num}", fontName="Helvetica-Bold", fontSize=6.8, leading=8.5, textColor=colors.white, alignment=TA_CENTER))]],
        colWidths=[2.0 * cm],
    )
    pill.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PARETO_PINE),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    hdr = Table(
        [[
            pill,
            Paragraph(f"<font color='{PARETO_NAVY_HEX}'><b>{title}</b></font>", ParagraphStyle(f"CxT_{caixa_num}", fontName="Helvetica-Bold", fontSize=8.6, leading=11.0)),
        ]],
        colWidths=[2.2 * cm, width - 2.8 * cm],
    )
    hdr.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    body_rows = [[hdr]]
    for body_txt in paragraphs:
        body_rows.append([
            Paragraph(body_txt, ParagraphStyle(f"CxB_{caixa_num}", fontName="Helvetica", fontSize=7.8, leading=10.8, alignment=TA_JUSTIFY, textColor=theme.text_dark))
        ])

    box = Table(body_rows, colWidths=[width])
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PARETO_CREAM),
        ("LINEBEFORE", (0, 0), (0, -1), 3.2, PARETO_OLIVE),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, PARETO_LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
    ]))
    return box


def build_section_divider_flowables(
    *,
    section_code: str,
    roman: str,
    title: str,
    cutoff_label: str,
    sources_label: str,
    key_messages: list[str],
    theme: ReportTheme,
    language: str = "pt",
    sector: str | None = None,
    project_photos: list | None = None,
    branding: dict | None = None,
    width: float = 18.0 * cm,
) -> list:
    """Constrói página divisora de Parte (I..IV) estilo Pareto com 'MENSAGENS-CHAVE' e ilustração dedicada."""
    from app.infrastructure.pdf.sector_photos import (
        DIVIDER_CAPTION_BY_SECTION,
        DIVIDER_DARK_BG_BY_SECTION,
        draw_divider_editorial_illustration,
        resolve_part_divider_photo_source,
    )

    from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

    lang_norm = normalize_report_lang(language)
    code_up = (section_code or "").strip().upper()
    dark_bg_hex = None
    if isinstance(branding, dict) and branding.get(f"divider_{code_up.lower()}_preset"):
        from app.domain.catalog.report_cover_catalog import get_divider_preset

        p_meta = get_divider_preset(str(branding.get(f"divider_{code_up.lower()}_preset")))
        if p_meta:
            dark_bg_hex = p_meta.get("dark_bg")
    elif not (isinstance(branding, dict) and branding.get(f"divider_{code_up.lower()}_image")):
        dark_bg_hex = DIVIDER_DARK_BG_BY_SECTION.get(code_up)

    msg_title = trilingue(lang_norm, "MENSAGENS-CHAVE", "KEY MESSAGES", "MESSAGES CLÉS")
    part_prefix = trilingue(lang_norm, f"PARTE {roman}", f"PART {roman}", f"PARTIE {roman}")
    bullets_html = "".join(
        f"<font color='{'#C6973F' if dark_bg_hex else PARETO_PINE_HEX}'><b>•</b></font> {m}<br/>"
        for m in key_messages[:3]
    )

    div_src = resolve_part_divider_photo_source(
        section_code,
        project_photos=project_photos,
        branding=branding,
    )
    cap_tuple = DIVIDER_CAPTION_BY_SECTION.get(code_up)
    if cap_tuple:
        idx = 2 if (lang_norm == "fr" and len(cap_tuple) >= 3) else (1 if lang_norm == "en" else 0)
        div_caption = cap_tuple[idx]
    else:
        div_caption = None

    class _DividerIllustration(Flowable):
        def __init__(self, w: float, h: float) -> None:
            super().__init__()
            self.width = w
            self.height = h

        def draw(self) -> None:
            if div_src is not None:
                draw_divider_editorial_illustration(
                    self.canv,
                    source=div_src,
                    x=0,
                    y=0,
                    width=self.width,
                    height=self.height,
                    section_code=code_up,
                    caption=div_caption,
                    dark_surface_hex=dark_bg_hex,
                    accent_color=PARETO_GOLD if dark_bg_hex else PARETO_PINE,
                    muted_color=colors.HexColor("#CBD5E1") if dark_bg_hex else PARETO_MUTED,
                )
            else:
                draw_architectural_skyline_vector(
                    self.canv,
                    0,
                    0,
                    self.width,
                    self.height,
                    primary_color=colors.white if dark_bg_hex else (PARETO_NAVY if theme.key in ("modern", "executive", "minimal") else theme.primary),
                    gold_color=PARETO_GOLD if theme.key != "corporate" else theme.accent_secondary,
                    stroke_scale=0.85,
                    sector=sector,
                )

    title_hex = "#FFFFFF" if dark_bg_hex else PARETO_NAVY_HEX
    sub_hex = "#CBD5E1" if dark_bg_hex else PARETO_MUTED_HEX
    msg_hdr_hex = "#F8FAFC" if dark_bg_hex else PARETO_NAVY_HEX
    body_clr = colors.HexColor("#F1F5F9") if dark_bg_hex else theme.text_dark
    rule_clr = colors.HexColor("#C6973F") if dark_bg_hex else PARETO_NAVY
    tri_clr = PARETO_GOLD if dark_bg_hex else PARETO_PINE

    meta_one_line = f"{cutoff_label} · {sources_label}"
    if len(meta_one_line) > 96:
        meta_one_line = meta_one_line[:93].rstrip(" ·,") + "..."

    out: list = []
    if dark_bg_hex:
        out.append(PageSurfaceAnchor(dark_bg_hex))
    out.extend([
        SectionEntryAnchor(section_code, f"{part_prefix} — {title}", group="main"),
        Spacer(1, 0.85 * cm if dark_bg_hex else 1.25 * cm),
        build_triangle_marker(tri_clr, size=10.5),
        Spacer(1, 0.25 * cm),
        Paragraph(
            f"<font color='{title_hex}'><b>{part_prefix} — {title.upper()}</b></font>",
            ParagraphStyle(f"DivTitle_{section_code}", fontName="Helvetica-Bold", fontSize=17.0, leading=21.5),
        ),
        Spacer(1, 0.32 * cm),
    ])
    rule_t = Table([[""]], colWidths=[width])
    rule_t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.3, rule_clr)]))
    out.append(rule_t)
    out.append(Spacer(1, 0.30 * cm))

    msg_box = Table(
        [
            [
                Paragraph(
                    f"<font color='{msg_hdr_hex}' size='9.8'><b>{msg_title}</b></font>"
                    f"  <font color='{sub_hex}' size='7.1'>·  {meta_one_line}</font>",
                    ParagraphStyle(f"DivMH_{section_code}", leading=12.0),
                )
            ],
            [
                Paragraph(
                    bullets_html,
                    ParagraphStyle(f"DivMB_{section_code}", fontName="Helvetica", fontSize=8.5, leading=13.8, textColor=body_clr),
                )
            ],
        ],
        colWidths=[width],
    )
    msg_box.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    out.append(msg_box)
    out.append(Spacer(1, 0.30 * cm if dark_bg_hex else 0.45 * cm))
    out.append(_DividerIllustration(width, 12.6 * cm if dark_bg_hex else 12.0 * cm))
    out.append(PageBreak())
    return out


# ---------------------------------------------------------------------------
# SPARKLINE PARA TABELAS DE INDICADORES (FIG. 1 ESTILO PARETO)
# ---------------------------------------------------------------------------

def build_inline_sparkline(
    values: list[float],
    *,
    stroke_color: colors.Color = PARETO_NAVY,
    end_color: colors.Color = PARETO_GOLD,
    width: float = 64.0,
    height: float = 16.0,
) -> Drawing:
    """Mini-gráfico de evolução temporal inline com marcador ○ no início e ● no fim."""
    d = Drawing(width, height)
    nums = [float(v) for v in (values or [])]
    if len(nums) < 2:
        d.add(Line(4, height / 2.0, width - 4, height / 2.0, strokeColor=PARETO_LINE, strokeWidth=0.8))
        return d

    vmin, vmax = min(nums), max(nums)
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin
    px0, py0, pw, ph = 5.0, 3.5, width - 10.0, height - 7.0
    pts: list[float] = []
    coords: list[tuple[float, float]] = []
    for idx, val in enumerate(nums):
        xp = px0 + (idx / max(1, len(nums) - 1)) * pw
        yp = py0 + ((val - vmin) / span) * ph
        pts.extend([xp, yp])
        coords.append((xp, yp))

    # Linha base discreta
    d.add(Line(px0, py0, px0 + pw, py0, strokeColor=PARETO_LINE, strokeWidth=0.35))
    d.add(PolyLine(pts, strokeColor=stroke_color, strokeWidth=1.15))
    x_start, y_start = coords[0]
    x_end, y_end = coords[-1]
    d.add(Circle(x_start, y_start, 2.0, fillColor=colors.white, strokeColor=stroke_color, strokeWidth=0.9))
    d.add(Circle(x_end, y_end, 2.2, fillColor=end_color, strokeColor=end_color, strokeWidth=0))
    return d
