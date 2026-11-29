"""Gerador automático de Pitch Deck em PowerPoint (.pptx) para investidores e bancos."""

from __future__ import annotations

import base64
import io
from datetime import datetime
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from app.application.dto.report_data import ReportDataBundle
from app.application.services.report_data_aggregator import ReportDataAggregator
from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics
from app.domain.catalog.economic_context import (
    compute_economic_impact_metrics,
    compute_equity_valuation_metrics,
)
from app.domain.enums.report_deliverable import ReportDeliverable
from app.infrastructure.pdf.report_themes import ReportTheme, get_report_theme


def _rgb(hex_str: str) -> RGBColor:
    clean = (hex_str or "#0A2540").strip().lstrip("#")
    if len(clean) != 6:
        clean = "0A2540"
    return RGBColor(int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def _num(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


class PitchDeckPptxGenerator:
    """Gera apresentações executivas (.pptx) em 16:9 com dados Single Source of Truth."""

    SLIDE_W = Inches(13.333)
    SLIDE_H = Inches(7.5)

    def generate(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None = None,
        template_style: str | None = None,
    ) -> bytes:
        style = template_style or getattr(data, "template_style", "modern") or "modern"
        theme: ReportTheme = get_report_theme(style)
        lang = getattr(data, "report_language", "pt") or "pt"
        currency = getattr(data, "report_currency", "AOA") or "AOA"
        fx = float(getattr(data, "exchange_rate", 1.0) or 1.0)
        p = data.project
        s = data.indicators_summary or {}
        cf = data.cash_flows or {}
        assump = data.assumptions or {}

        def _money(base_amount: Any) -> str:
            val = _num(base_amount, 0.0) * fx
            return ReportDataAggregator.format_money(val, currency, lang)

        def _compact(base_amount: Any) -> str:
            v = _num(base_amount, 0.0) * fx
            av = abs(v)
            sign = "-" if v < 0 else ""
            if av >= 1_000_000_000:
                return f"{sign}{av / 1_000_000_000:.2f}B {currency}"
            if av >= 1_000_000:
                return f"{sign}{av / 1_000_000:.1f}M {currency}"
            if av >= 1_000:
                return f"{sign}{av / 1_000:.1f}K {currency}"
            return f"{sign}{av:,.0f} {currency}"

        diag = data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
            sector=p.sector,
            dossier=getattr(p, "bankable_dossier", None),
            cash_flows=cf,
            indicators_summary=s,
            assumptions=assump,
            cost_items=data.cost_items,
            province=getattr(p, "company_province", None),
        )
        eco = compute_economic_impact_metrics(
            sector=p.sector,
            product_name=getattr(p, "company_activity", None) or p.name,
            cash_flows=cf,
            indicators_summary=s,
            cost_items=data.cost_items,
            bankable_diagnostics=diag,
            exchange_rate=fx,
        )
        eq = compute_equity_valuation_metrics(
            cash_flows=cf,
            indicators_summary=s,
            assumptions=assump,
            exchange_rate=fx,
        )
        deliv_meta = ReportDeliverable.resolve(getattr(data, "deliverable_format", None)).meta()

        prs = Presentation()
        prs.slide_width = self.SLIDE_W
        prs.slide_height = self.SLIDE_H
        blank = prs.slide_layouts[6]

        c_primary = _rgb(theme.primary_hex)
        c_primary_dark = _rgb(theme.primary_dark_hex)
        c_accent = _rgb(theme.accent_hex)
        c_sec = _rgb(theme.accent_secondary_hex)
        c_surface = _rgb(theme.bg_page_hex)
        c_card = _rgb(theme.bg_card_hex)
        c_row_alt = _rgb(theme.row_alt_hex)
        c_dark = _rgb(theme.text_dark_hex)
        c_muted = _rgb(theme.text_muted_hex)
        c_border = _rgb(theme.border_hex)
        c_white = RGBColor(255, 255, 255)

        years = cf.get("years") or list(range(int(eco["horizon_years"]) + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0]
        op_years = [int(years[i]) for i in op_idx]
        horizon = len(op_years) or int(eco["horizon_years"])
        i0_val = _num(cf.get("global_investment_i0") or s.get("initial_investment"), _num(p.investment_amount))
        capex_val = _num(cf.get("capex_initial"), i0_val)
        nfm0_val = max(0.0, i0_val - capex_val)
        vpl = _num(s.get("vpl"))
        tir = s.get("tir")
        tir_str = f"{_num(tir):.2f}%" if tir is not None else "N/A"
        payback = (
            s.get("payback_discounted_years")
            if s.get("payback_discounted_years") is not None
            else (s.get("payback_discounted") or s.get("payback_years") or s.get("payback_simple"))
        )
        pb_str = f"{_num(payback):.1f} Anos" if payback is not None else f"> {horizon} Anos"
        dscr_min = s.get("dscr_min")
        dscr_str = f"{_num(dscr_min):.2f}x" if dscr_min is not None else "N/A (0% Dívida)"
        il_val = _num(s.get("pi") or s.get("profitability_index"), 0.0)
        b_idx = diag.get("bankability_index") or {}
        bank_score = _num(b_idx.get("overall_score_pct"), 0.0)
        viable = vpl > 0 and (dscr_min is None or _num(dscr_min) >= 1.2)
        verdict = "PROJECTO VIÁVEL · BANCÁVEL" if viable else "ANÁLISE RECOMENDADA / REESTRUTURAÇÃO"

        def _set_slide_bg(slide, color: RGBColor) -> None:
            fill = slide.background.fill
            fill.solid()
            fill.fore_color.rgb = color

        def _header_footer(slide, num_label: str, title: str, subtitle: str) -> None:
            _set_slide_bg(slide, c_surface)
            top = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), self.SLIDE_W, Inches(0.95))
            top.fill.solid()
            top.fill.fore_color.rgb = c_primary
            top.line.fill.background()

            stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), self.SLIDE_W, Inches(0.05))
            stripe.fill.solid()
            stripe.fill.fore_color.rgb = c_accent
            stripe.line.fill.background()

            tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.1), Inches(11.4), Inches(0.8))
            tf = tb.text_frame
            tf.word_wrap = True
            p1 = tf.paragraphs[0]
            p1.text = f"{num_label}  |  {title}"
            p1.font.bold = True
            p1.font.size = Pt(20)
            p1.font.color.rgb = c_white
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.size = Pt(11)
            p2.font.color.rgb = RGBColor(220, 232, 245)

            ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.3))
            ftf = ft.text_frame
            fp = ftf.paragraphs[0]
            fp.text = f"ViabilizA+ África  ·  {p.name} ({p.company_name or 'Promotor'})  ·  Moeda: {currency}  ·  Slide {num_label}/12"
            fp.font.size = Pt(9.5)
            fp.font.color.rgb = c_muted

        def _card(slide, left: float, top: float, w: float, h: float, title: str, value: str, note: str, accent: RGBColor | None = None) -> None:
            box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
            box.fill.solid()
            box.fill.fore_color.rgb = c_white
            box.line.color.rgb = c_border
            box.line.width = Pt(1)

            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(0.08))
            bar.fill.solid()
            bar.fill.fore_color.rgb = accent or c_accent
            bar.line.fill.background()

            tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.14), Inches(w - 0.28), Inches(h - 0.2))
            tf = tb.text_frame
            tf.word_wrap = True
            p1 = tf.paragraphs[0]
            p1.text = title
            p1.font.bold = True
            p1.font.size = Pt(10)
            p1.font.color.rgb = c_muted
            p2 = tf.add_paragraph()
            p2.text = value
            p2.font.bold = True
            p2.font.size = Pt(19 if len(value) < 16 else 14.5)
            p2.font.color.rgb = c_primary
            p2.space_before = Pt(4)
            p3 = tf.add_paragraph()
            p3.text = note
            p3.font.size = Pt(9.5)
            p3.font.color.rgb = c_muted
            p3.space_before = Pt(3)

        def _table(slide, left: float, top: float, w: float, h: float, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
            n_rows = 1 + len(rows)
            n_cols = len(headers)
            shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(w), Inches(h))
            tbl = shape.table
            if col_widths:
                for ci, cw in enumerate(col_widths):
                    tbl.columns[ci].width = Inches(cw)
            for ci, h_txt in enumerate(headers):
                cell = tbl.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = c_primary
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf = cell.text_frame
                tf.word_wrap = True
                para = tf.paragraphs[0]
                para.text = str(h_txt)
                para.font.bold = True
                para.font.size = Pt(10)
                para.font.color.rgb = c_white
            for ri, row in enumerate(rows, start=1):
                bg = c_white if ri % 2 == 1 else c_row_alt
                for ci, val in enumerate(row):
                    cell = tbl.cell(ri, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = bg
                    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                    tf = cell.text_frame
                    tf.word_wrap = True
                    para = tf.paragraphs[0]
                    para.text = str(val)
                    para.font.size = Pt(9.5)
                    para.font.color.rgb = c_dark
                    if ci > 0 and any(ch.isdigit() for ch in str(val)) and len(str(val)) < 26:
                        para.alignment = PP_ALIGN.RIGHT

        # ── SLIDE 1: CAPA EXECUTIVA ──────────────────────────────────────
        s1 = prs.slides.add_slide(blank)
        _set_slide_bg(s1, c_primary_dark)
        accent_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), self.SLIDE_H)
        accent_bar.fill.solid()
        accent_bar.fill.fore_color.rgb = c_accent
        accent_bar.line.fill.background()

        badge_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.75), Inches(7.8), Inches(0.45))
        badge_box.fill.solid()
        badge_box.fill.fore_color.rgb = c_accent
        badge_box.line.fill.background()
        btf = badge_box.text_frame
        bp = btf.paragraphs[0]
        bp.text = f"  PITCH DECK INVESTIDORES  ·  {deliv_meta['label_pt'].upper()}"
        bp.font.bold = True
        bp.font.size = Pt(11)
        bp.font.color.rgb = c_white

        tbox = s1.shapes.add_textbox(Inches(0.75), Inches(1.45), Inches(11.6), Inches(2.2))
        ttf = tbox.text_frame
        ttf.word_wrap = True
        tp1 = ttf.paragraphs[0]
        tp1.text = p.name
        tp1.font.bold = True
        tp1.font.size = Pt(36)
        tp1.font.color.rgb = c_white
        tp2 = ttf.add_paragraph()
        tp2.text = f"{p.company_name or 'Entidade Promotora'}  ·  Sector: {eco['sector_label_pt']}"
        tp2.font.size = Pt(18)
        tp2.font.color.rgb = RGBColor(200, 230, 225)
        tp2.space_before = Pt(10)
        tp3 = ttf.add_paragraph()
        tp3.text = f"{p.company_province or 'Luanda'}, {p.country}  ·  Horizonte: {horizon} Anos  ·  Normas IFC / PGC / Aviso BNA 10/2020"
        tp3.font.size = Pt(13)
        tp3.font.color.rgb = RGBColor(180, 200, 215)
        tp3.space_before = Pt(8)

        # Strip inferior de 4 métricas na capa
        cover_metrics = [
            ("INVESTIMENTO GLOBAL (I0)", _compact(i0_val), f"CAPEX {_compact(capex_val)}"),
            ("VALOR ACTUAL LÍQUIDO (VAL)", _compact(vpl), f"WACC {_num(assump.get('discount_rate'), 12):.1f}%"),
            ("RENTABILIDADE (TIR FCFF)", tir_str, f"Payback {pb_str}"),
            ("VAB & PRONTIDÃO BANCÁVEL", _compact(eco["vab_total"]), f"Score IFC {bank_score:.0f}/100"),
        ]
        for idx, (m_t, m_v, m_s) in enumerate(cover_metrics):
            _card(s1, 0.75 + idx * 3.02, 4.45, 2.85, 1.55, m_t, m_v, m_s, accent=c_accent if idx % 2 else c_sec)

        f1 = s1.shapes.add_textbox(Inches(0.75), Inches(6.55), Inches(11.8), Inches(0.5))
        f1p = f1.text_frame.paragraphs[0]
        f1p.text = f"Emissão: {datetime.now().strftime('%d/%m/%Y')}  ·  Selo SHA-256: {(data.verification_hash or '')[:24]}...  ·  {verdict}"
        f1p.font.size = Pt(11)
        f1p.font.color.rgb = RGBColor(210, 225, 235)

        # ── SLIDE 2: SUMÁRIO EXECUTIVO & SCORE DE VIABILIDADE ────────────
        s2 = prs.slides.add_slide(blank)
        _header_footer(s2, "02", "SUMÁRIO EXECUTIVO & PAINEL DE VIABILIDADE", "Síntese de Decisão Bancária (FCFF / WACC), DSCR e Prontidão Bancável 0–100")
        kpis_s2 = [
            ("VALOR ACTUAL LÍQUIDO", _compact(vpl), "Criação líquida acima do WACC"),
            ("TIR UNLEVERED (FCFF)", tir_str, "Retorno anual composto"),
            ("PAYBACK DESCONTADO", pb_str, f"Horizonte de {horizon} anos"),
            ("COBERTURA DSCR MÍN.", dscr_str, "Meta IFC > 1.25x / BNA 1.20x"),
            ("ÍNDICE LUCRATIVIDADE", f"{il_val:.2f}x", "Benefício actualizado / I0"),
            ("SCORE BANCÁVEL (A–F)", f"{bank_score:.1f}/100", b_idx.get("tier_pt") or verdict),
        ]
        for idx, (kt, kv, kn) in enumerate(kpis_s2):
            row, col = divmod(idx, 3)
            _card(s2, 0.55 + col * 4.15, 1.25 + row * 1.85, 3.92, 1.62, kt, kv, kn)

        thesis_box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.15), Inches(12.22), Inches(1.72))
        thesis_box.fill.solid()
        thesis_box.fill.fore_color.rgb = c_card
        thesis_box.line.color.rgb = c_accent
        ttf2 = thesis_box.text_frame
        ttf2.word_wrap = True
        tp = ttf2.paragraphs[0]
        tp.text = f"PARECER CONCLUSIVO: {verdict}"
        tp.font.bold = True
        tp.font.size = Pt(13)
        tp.font.color.rgb = c_accent
        tp_b = ttf2.add_paragraph()
        tp_b.text = (
            f"O projecto «{p.name}» requer I0 de {_money(i0_val)} e projecta EBITDA acumulado de {_money(sum(_num(cf.get('ebitda')[i]) for i in op_idx) if cf.get('ebitda') else 0.0)} "
            f"em {horizon} anos. Gera {eco['total_jobs']} empregos totais ({eco['direct_jobs']} directos + {eco['indirect_jobs']} indirectos) "
            f"e VAB nacional de {_compact(eco['vab_total'])}."
        )
        tp_b.font.size = Pt(11.5)
        tp_b.font.color.rgb = c_dark
        tp_b.space_before = Pt(6)

        # ── SLIDE 3: MERCADO & VIABILIDADE COMERCIAL ─────────────────────
        s3 = prs.slides.add_slide(blank)
        _header_footer(s3, "03", "OPORTUNIDADE DE MERCADO & ESTRATÉGIA COMERCIAL", "Dimensionamento TAM / SAM / SOM, CAGR e Proposta de Valor Competitiva")
        comm = diag.get("commercial") or {}
        _card(s3, 0.55, 1.25, 2.9, 1.6, "TAM (MERCADO TOTAL)", _compact(_num(comm.get("tam_aoa")) / fx), "Procura total endereçável")
        _card(s3, 3.65, 1.25, 2.9, 1.6, "SAM (SERVÍVEL)", _compact(_num(comm.get("sam_aoa")) / fx), "Segmento geográfico Angola")
        _card(s3, 6.75, 1.25, 2.9, 1.6, "SOM (OBJECTIVO)", _compact(_num(comm.get("som_aoa")) / fx), f"Quota alvo: {_num(comm.get('market_share_pct')):.2f}%")
        _card(s3, 9.85, 1.25, 2.9, 1.6, "CAGR DO MERCADO", f"{_num(comm.get('cagr_pct')):.1f}%/ano", f"LTV Cliente: {_compact(_num(comm.get('client_ltv_aoa')) / fx)}")

        mkt_rows = [
            ["Compradores Alvo", str(comm.get("target_buyers") or "Distribuidores regionais e clientes institucionais B2B/B2C"), f"{int(_num(comm.get('buyers_count'), 1200)):,} clientes potenciais"],
            ["Frequência & Ticket Médio", f"Ticket: {_compact(_num(comm.get('avg_ticket_aoa')) / fx)} · Freq.: {_num(comm.get('purchase_frequency_annual'), 12):.0f}x/ano", f"Retenção média: {_num(comm.get('customer_lifetime_years'), 3):.1f} anos"],
            ["Risco de Substitutos", "Importados expostos a câmbio/frete" if comm.get("has_substitutes") else "Baixa concorrência", str(comm.get("substitutes_note") or "Vantagem de fornecimento local")[:70]],
            ["Enquadramento PRODESI / PAC", "Elegível a compras públicas e crédito bonificado", "Aviso BNA N.º 10/2020 & AIPEX"],
        ]
        _table(s3, 0.55, 3.15, 12.22, 3.6, ["DIMENSÃO COMERCIAL", "CARACTERIZAÇÃO NO PROJECTO", "MÉTRICA / VANTAGEM COMPETITIVA"], mkt_rows, [3.0, 5.4, 3.82])

        # ── SLIDE 4: AMBIENTE ECONÓMICO (INTERNACIONAL · MUNDIAL · NACIONAL)
        s4 = prs.slides.add_slide(blank)
        _header_footer(s4, "04", "AMBIENTE ECONÓMICO (INTERNACIONAL · MUNDIAL · NACIONAL)", f"Enquadramento Macroeconómico Contextualizado ao Produto: {eco['product_focus']}")
        ine_ctx = getattr(data, "ine_import_context", None) or {}
        ine_cat = ine_ctx.get("primary_category") if isinstance(ine_ctx, dict) else None
        national_eco_text = eco["national_economy_pt"]
        if isinstance(ine_cat, dict):
            national_eco_text += (
                f"\n\nRadar INE ({ine_cat.get('latest_period', '')}): "
                f"{ine_cat.get('name_pt', '')} representa {float(ine_cat.get('ics_pct', 0)):.1f}% das importações "
                f"(+{float(ine_cat.get('yoy_growth_pct', 0)):.1f}% homólogo) com lacuna IMI de {float(ine_cat.get('imi_pct', 0)):.1f}%."
            )
        eco_cards = [
            ("ECONOMIA INTERNACIONAL", "Macro & Capital DFI", eco["international_economy_pt"], c_primary),
            ("PRODUTO MUNDIAL", eco["product_focus"][:28], eco["world_product_pt"], c_sec),
            ("ECONOMIA NACIONAL (ANGOLA)", "PDN · PRODESI · SADC", national_eco_text, c_accent),
        ]
        for idx, (et, es, eb, ecol) in enumerate(eco_cards):
            x = 0.55 + idx * 4.15
            card = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.25), Inches(3.92), Inches(5.45))
            card.fill.solid()
            card.fill.fore_color.rgb = c_white
            card.line.color.rgb = c_border
            hdr = s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.25), Inches(3.92), Inches(0.65))
            hdr.fill.solid()
            hdr.fill.fore_color.rgb = ecol
            hdr.line.fill.background()
            htf = hdr.text_frame
            hp = htf.paragraphs[0]
            hp.text = f"  {et}"
            hp.font.bold = True
            hp.font.size = Pt(12)
            hp.font.color.rgb = c_white

            bt = s4.shapes.add_textbox(Inches(x + 0.18), Inches(2.05), Inches(3.56), Inches(4.4))
            btf = bt.text_frame
            btf.word_wrap = True
            bp0 = btf.paragraphs[0]
            bp0.text = es
            bp0.font.bold = True
            bp0.font.size = Pt(12)
            bp0.font.color.rgb = ecol
            bp1 = btf.add_paragraph()
            bp1.text = eb
            bp1.font.size = Pt(12.5)
            bp1.font.color.rgb = c_dark
            bp1.space_before = Pt(10)

        # ── SLIDE 5: LOCALIZAÇÃO, PRONTIDÃO & ARQUITECTURA TÉCNICA ────────
        s5 = prs.slides.add_slide(blank)
        _header_footer(s5, "05", "LOCALIZAÇÃO ESTRATÉGICA & ARQUITECTURA TÉCNICA", "Infraestruturas, Capacidade Produtiva e Fluxo Operacional de Engenharia")
        tech = diag.get("technical") or {}
        oper = diag.get("operational") or {}
        _card(s5, 0.55, 1.25, 2.9, 1.55, "LOCALIZAÇÃO ACTIVA", f"{p.company_province or 'Luanda'}", f"Município: {p.company_municipality or 'Sede'} · Dist. {_num(tech.get('distance_to_market_km')):.0f} km")
        _card(s5, 3.65, 1.25, 2.9, 1.55, "PRONTIDÃO INFRA", f"{_num(tech.get('infra_readiness_pct'), 100):.0f}%", "Energia, Água & Acessos")
        _card(s5, 6.75, 1.25, 2.9, 1.55, "CAPACIDADE UTILIZADA", f"{_num(tech.get('utilization_pct'), 70):.1f}%", f"Instalada: {_num(tech.get('installed_capacity')):,.0f} un/ano")
        _card(s5, 9.85, 1.25, 2.9, 1.55, "EQUIPA & PRODUTIVIDADE", f"{int(_num(oper.get('workers_count'), 12))} Colabs.", f"Output/Trab.: {_num(oper.get('productivity_per_worker')):,.0f} un")

        stages = [
            ("1. INSUMOS & CAPEX", "Fornecimento Local + Equipamentos", "Controlo de origem e facturas pró-forma"),
            ("2. UNIDADE CORE", f"Operação a {_num(tech.get('utilization_pct'), 70):.0f}% da capacidade", f"{int(_num(oper.get('workers_count'), 12))} trabalhadores (INSS)"),
            ("3. QUALIDADE & HSE", "Normas IFC · AGT · PGC", f"Lead Time: {_num(oper.get('lead_time_days'), 5):.1f} dias · Efic. {_num(oper.get('operational_efficiency_pct'), 85):.0f}%"),
            ("4. MERCADO & SUBST.", "Escoamento Nacional / SADC", "Redução de importações e entrada de receita"),
        ]
        for idx, (st_t, st_m, st_b) in enumerate(stages):
            _card(s5, 0.55 + idx * 3.1, 3.25, 2.92, 3.35, st_t, st_m, st_b, accent=c_primary if idx % 2 == 0 else c_accent)

        # ── SLIDE 6: CRONOGRAMA DE IMPLEMENTAÇÃO ─────────────────────────
        s6 = prs.slides.add_slide(blank)
        _header_footer(s6, "06", "CRONOGRAMA VISUAL DE IMPLEMENTAÇÃO (M1–M24+)", "Fases de Licenciamento, Obras, CAPEX, Montagem e Arranque Operacional")
        gantt_rows = [
            ["Fase 1: Licenciamento, AIPEX & Fecho Bancário", "Meses 1 a 4", "100% Marcos Legais", "Contrato de financiamento e licenças"],
            ["Fase 2: Obras Civis & Adequação Infraestrutural", "Meses 3 a 9", "Engenharia Civil", "Energia, água, acessos e armazéns"],
            ["Fase 3: Aquisição & Importação de Equipamentos", "Meses 4 a 11", "Execução CAPEX", "Desalfandegamento e recepção técnica"],
            ["Fase 4: Montagem, Testes, RH & Treinamento", "Meses 9 a 14", "Comissionamento", "Contratação INSS e certificação HSE"],
            [f"Fase 5: Operação Comercial Plena & Serviço Dívida", f"M12 a Ano {horizon}", f"Carência {int(_num(assump.get('grace_years'), 1))} ano(s)", "Facturação recorrente e CFADS"],
        ]
        _table(s6, 0.55, 1.35, 12.22, 5.2, ["ETAPA DO CRONOGRAMA", "JANELA TEMPORAL", "MARCO CRÍTICO", "ENTREGÁVEL DE CONTROLO"], gantt_rows, [4.2, 2.0, 2.2, 3.82])

        # ── SLIDE 7: INVESTIMENTO GLOBAL (I0) & FINANCIAMENTO ────────────
        s7 = prs.slides.add_slide(blank)
        _header_footer(s7, "07", "PLANO DE INVESTIMENTO (I0 = CAPEX + NFM0) & FINANCIAMENTO", "Aplicações de Capital, Estrutura de Financiamento e Custo de Capital")
        debt_val = _num(eq["debt_initial"])
        eq_val = _num(eq["equity_invested"])
        inv_rows = [
            ["CAPEX (Imobilizações & Activos Produtivos)", _money(capex_val), f"{(capex_val / i0_val * 100.0 if i0_val else 0):.1f}%", "Base física instalada (100%)"],
            ["NFM0 (Capital Circulante / Fundo de Maneio Inicial)", _money(nfm0_val), f"{(nfm0_val / i0_val * 100.0 if i0_val else 0):.1f}%", "Reserva operacional de arranque"],
            ["INVESTIMENTO GLOBAL UNIFICADO (I0)", _money(i0_val), "100.0%", "Single Source of Truth Ano 0"],
            ["(-) Financiamento Bancário / Terceiros", _money(debt_val), f"{(debt_val / i0_val * 100.0 if i0_val else 0):.1f}%", f"{str(assump.get('amortization_system') or 'PRICE').upper()} · Juros {_num(assump.get('interest_rate'), 15):.1f}%/ano"],
            ["(-) Capitais Próprios (Promotor / Sócios)", _money(eq_val), f"{(eq_val / i0_val * 100.0 if i0_val else 0):.1f}%", "Realização directa sem encargos"],
        ]
        _table(s7, 0.55, 1.3, 12.22, 5.3, ["RUBRICA DE INVESTIMENTO & ORIGEM DE FUNDOS", f"MONTANTE ({currency})", "PESO (%)", "NOTAS TÉCNICAS"], inv_rows, [4.8, 2.8, 1.4, 3.22])

        # ── SLIDE 8: PROJECÇÕES FINANCEIRAS (DRE + GRÁFICO NATIVO) ───────
        s8 = prs.slides.add_slide(blank)
        _header_footer(s8, "08", f"PROJECÇÕES FINANCEIRAS & DESEMPENHO ({horizon} ANOS)", "Evolução de Receitas, OPEX, EBITDA e Fluxo Operacional Livre (FCFF)")
        chart_data = CategoryChartData()
        chart_data.categories = [f"Ano {y}" for y in op_years]
        chart_data.add_series("Receitas", [round(_num(cf.get("revenue")[i]) * fx, 2) for i in op_idx] if cf.get("revenue") else [0.0] * len(op_idx))
        chart_data.add_series("OPEX", [round(_num(cf.get("opex")[i]) * fx, 2) for i in op_idx] if cf.get("opex") else [0.0] * len(op_idx))
        chart_data.add_series("EBITDA", [round(_num(cf.get("ebitda")[i]) * fx, 2) for i in op_idx] if cf.get("ebitda") else [0.0] * len(op_idx))
        chart_frame = s8.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.55), Inches(1.25), Inches(6.6), Inches(5.55), chart_data)
        ch = chart_frame.chart
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM

        # Tabela resumo ao lado direito
        revs_op = [_num(cf.get("revenue")[i]) for i in op_idx] if cf.get("revenue") else [0.0] * len(op_idx)
        ebits_op = [_num(cf.get("ebitda")[i]) for i in op_idx] if cf.get("ebitda") else [0.0] * len(op_idx)
        nets_op = [_num(cf.get("net_income")[i]) for i in op_idx] if cf.get("net_income") else [0.0] * len(op_idx)
        fcff_src = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf")
        fcff_op = [_num(fcff_src[i]) for i in op_idx] if fcff_src else [0.0] * len(op_idx)
        fin_sum_rows = [
            ["Receitas Brutas (Ano 1 / Último)", f"{_compact(revs_op[0])} / {_compact(revs_op[-1])}"],
            ["Receitas Acumuladas", _compact(sum(revs_op))],
            ["EBITDA Acumulado", _compact(sum(ebits_op))],
            ["Margem EBITDA Média", f"{(sum(ebits_op) / sum(revs_op) * 100.0 if sum(revs_op) else 0):.1f}%"],
            ["Resultado Líquido Acumulado", _compact(sum(nets_op))],
            ["FCFF Operacional Acumulado", _compact(sum(fcff_op))],
            ["DSCR Mínimo", dscr_str],
        ]
        _table(s8, 7.35, 1.25, 5.42, 5.55, ["INDICADOR ACUMULADO / SÍNTESE", f"VALOR ({currency})"], fin_sum_rows, [3.1, 2.32])

        # ── SLIDE 9: VAB, IMPACTO SOCIAL & SUBSTITUIÇÃO DE IMPORTAÇÕES ──
        s9 = prs.slides.add_slide(blank)
        _header_footer(s9, "09", "VAB, IMPACTO ECONÓMICO-SOCIAL & SUBSTITUIÇÃO DE IMPORTAÇÕES", "Criação de Riqueza Nacional, Emprego Formal (INSS) e Poupança de Divisas")
        _card(s9, 0.55, 1.25, 2.9, 1.55, "VAB ACUMULADO", _compact(eco["vab_total"]), f"{eco['vab_over_rev_pct']:.1f}% das receitas · {eco['vab_over_i0']:.2f}x I0")
        _card(s9, 3.65, 1.25, 2.9, 1.55, "EMPREGOS TOTAIS", f"{eco['total_jobs']} Postos", f"{eco['direct_jobs']} Dir. + {eco['indirect_jobs']} Indir. ({eco['jobs_multiplier']:.1f}x)")
        _card(s9, 6.75, 1.25, 2.9, 1.55, "CONTRIBUIÇÃO FISCAL", _compact(eco["fiscal_contribution_total"]), "Imposto Industrial + INSS")
        _card(s9, 9.85, 1.25, 2.9, 1.55, "POUPANÇA DIVISAS (FX)", _compact(eco["net_fx_savings"]), f"Retenção líquida {eco['fx_savings_pct']:.1f}%")

        cd9 = CategoryChartData()
        cd9.categories = ["VAB Gerado", "Poupança Divisas", "Contribuição Fiscal", "Massa Salarial"]
        cd9.add_series(
            f"Impacto ({currency})",
            [
                round(_num(eco["vab_total"]) * fx, 2),
                round(_num(eco["net_fx_savings"]) * fx, 2),
                round(_num(eco["fiscal_contribution_total"]) * fx, 2),
                round(_num(eco["payroll_total"]) * fx, 2),
            ],
        )
        ch9_shape = s9.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.55), Inches(3.05), Inches(12.22), Inches(3.85), cd9)
        ch9_shape.chart.has_legend = False

        # ── SLIDE 10: EQUITY VALUATION, MOIC, CAP TABLE & EXIT (FUNDOS) ──
        s10 = prs.slides.add_slide(blank)
        _header_footer(s10, "10", "AVALIAÇÃO PARA FUNDOS (EQUITY VALUATION · MOIC · EXIT)", "Enterprise Value (DCF & EV/EBITDA), Retorno do Accionista, Cap Table e Saída")
        irr_eq_str = f"{_num(eq['irr_equity_with_exit_pct']):.1f}%" if eq.get("irr_equity_with_exit_pct") is not None else tir_str
        _card(s10, 0.55, 1.25, 2.9, 1.5, "EV (DCF FCFF)", _compact(eq["dcf_enterprise_value"]), f"Equity Value DCF: {_compact(eq['dcf_equity_value'])}")
        _card(s10, 3.65, 1.25, 2.9, 1.5, "EV SAÍDA (5.0x EBITDA)", _compact(eq["base_ev_5x"]), f"EBITDA Estabilizado: {_compact(eq['ebitda_final'])}")
        _card(s10, 6.75, 1.25, 2.9, 1.5, "MOIC BASE (5.0x)", f"{eq['base_moic_5x']:.2f}x", "Sobre Capital Próprio I0")
        _card(s10, 9.85, 1.25, 2.9, 1.5, "TIR ACCIONISTA (C/ EXIT)", irr_eq_str, f"FCFE Operac.: {_compact(eq['fcfe_total_operational'])}")

        mult_rows = [
            [
                f"{m['multiple']:.1f}x EV/EBITDA",
                _compact(m["enterprise_value"]),
                _compact(m["equity_value_exit"]),
                f"{m['moic']:.2f}x",
                f"{m['avg_annual_return_pct']:.1f}%/ano",
            ]
            for m in eq["multiples_table"]
        ]
        _table(s10, 0.55, 2.95, 6.5, 3.85, ["MÚLTIPLO", "EV SAÍDA", "EQUITY EXIT", "MOIC", "RETORNO/ANO"], mult_rows, [1.3, 1.55, 1.55, 0.9, 1.2])

        exit_rows = [[ex["strategy"], ex["target_year"], ex["estimated_moic"]] for ex in eq["exit_options"]]
        _table(s10, 7.25, 2.95, 5.52, 3.85, ["ESTRATÉGIA DE SAÍDA (EXIT)", "HORIZONTE", "MOIC ESTIMADO"], exit_rows, [2.7, 1.15, 1.67])

        # ── SLIDE 11: RISCO (MONTE CARLO) & ESG QUANTITATIVO IFC ─────────
        s11 = prs.slides.add_slide(blank)
        _header_footer(s11, "11", "ANÁLISE DE RISCO (MONTE CARLO) & ESG QUANTITATIVO (IFC)", "Probabilidade Estocástica de Sucesso e Desempenho nos 6 Pilares A–F")
        mc = data.monte_carlo or {}
        mc_res = mc.get("results") or {} if isinstance(mc, dict) else {}
        prob_raw = mc_res.get("probability_npv_positive") or mc_res.get("probability_viable") or 0.0
        prob_pct = float(prob_raw) * 100.0 if float(prob_raw) <= 1.0 else float(prob_raw)
        pillars = b_idx.get("pillar_scores") or {}

        _card(s11, 0.55, 1.25, 3.9, 1.55, "MONTE CARLO P(VPL > 0)", f"{prob_pct:.1f}%" if mc_res else "Disponível no Painel", f"{int(mc.get('iterations') or 0):,} cenários simulados")
        _card(s11, 4.7, 1.25, 3.9, 1.55, "CLASSIFICAÇÃO IFC", "Categoria B" if (p.sector or "").lower() not in ("mining", "energy") else "Categoria A", "Conformidade PS1–PS8 & HSE")
        _card(s11, 8.85, 1.25, 3.9, 1.55, "ÍNDICE PRONTIDÃO A–F", f"{bank_score:.1f}%", b_idx.get("tier_pt") or "Bancável")

        esg_rows = [
            ["A. Viabilidade Comercial (TAM/SAM/CAGR)", f"{_num(pillars.get('commercial')):.0f}%", "Mercado validado e procura recorrente"],
            ["B. Viabilidade Técnica & Localização", f"{_num(pillars.get('technical')):.0f}%", f"Infraestrutura {_num(tech.get('infra_readiness_pct'), 100):.0f}%"],
            ["C. Viabilidade Operacional & RH", f"{_num(pillars.get('operational')):.0f}%", f"Eficiência {_num(oper.get('operational_efficiency_pct'), 85):.0f}%"],
            ["D. Solvabilidade Financeira (DSCR)", f"{_num(pillars.get('financial')):.0f}%", f"DSCR Mínimo {dscr_str}"],
            ["E. Governação Corporativa (G)", f"{_num(pillars.get('governance')):.0f}%", "Conselho, auditoria e compliance"],
            ["F. Ambiental & Social (E+S)", f"{_num(pillars.get('esg')):.0f}%", f"Inclusão: {eco['women_pct']:.0f}% mulheres, {eco['youth_pct']:.0f}% jovens"],
        ]
        _table(s11, 0.55, 3.05, 12.22, 3.85, ["PILAR DE BANCABILIDADE IFC / BNA", "SCORE", "RESUMO DE EVIDÊNCIA"], esg_rows, [4.6, 1.4, 6.22])

        # ── SLIDE 12: TESE FINAL, VEREDICTO & CERTIFICAÇÃO SHA-256 ───────
        s12 = prs.slides.add_slide(blank)
        _header_footer(s12, "12", "DELIBERAÇÃO EXECUTIVA & CERTIFICAÇÃO DIGITAL SHA-256", "Conclusão de Bancabilidade, Próximos Passos e Validação Online via QR Code")
        _card(s12, 0.55, 1.35, 8.2, 2.35, "PARECER FINAL DE INVESTIMENTO", verdict, f"VAL: {_money(vpl)}  |  TIR: {tir_str}  |  Payback: {pb_str}  |  VAB: {_compact(eco['vab_total'])}  |  MOIC (5x): {eq['base_moic_5x']:.2f}x", accent=c_accent)
        _card(s12, 0.55, 3.95, 8.2, 2.8, "RASTREABILIDADE CRIPTOGRÁFICA (IMUTÁVEL)", f"SHA-256: {(data.verification_hash or '')[:32]}...", f"Verificação pública: {verification_url}", accent=c_primary)

        qr_box = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.05), Inches(1.35), Inches(3.72), Inches(5.4))
        qr_box.fill.solid()
        qr_box.fill.fore_color.rgb = c_white
        qr_box.line.color.rgb = c_border
        qt = qr_box.text_frame
        qt.word_wrap = True
        qp = qt.paragraphs[0]
        qp.text = "AUTENTICAÇÃO QR CODE OFICIAL"
        qp.font.bold = True
        qp.font.size = Pt(11)
        qp.font.color.rgb = c_primary
        qp.alignment = PP_ALIGN.CENTER

        if qr_image_b64:
            try:
                raw_b64 = qr_image_b64.split(",")[-1] if "," in qr_image_b64 else qr_image_b64
                img_bytes = base64.b64decode(raw_b64)
                s12.shapes.add_picture(io.BytesIO(img_bytes), Inches(9.65), Inches(2.15), width=Inches(2.5), height=Inches(2.5))
            except Exception:
                pass
        else:
            q_note = s12.shapes.add_textbox(Inches(9.35), Inches(3.0), Inches(3.1), Inches(1.2))
            q_note.text_frame.word_wrap = True
            qnp = q_note.text_frame.paragraphs[0]
            qnp.text = "QR Code gerado no portal ViabilizA+ África"
            qnp.alignment = PP_ALIGN.CENTER
            qnp.font.size = Pt(11)
            qnp.font.color.rgb = c_muted

        out = io.BytesIO()
        prs.save(out)
        return out.getvalue()
