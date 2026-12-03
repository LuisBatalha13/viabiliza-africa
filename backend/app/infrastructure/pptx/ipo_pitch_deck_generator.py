"""Gerador de Investor Roadshow Pitch Deck (.pptx 16:9) para IPO em Bolsas Africanas."""

from __future__ import annotations

import io
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

_NAVY = RGBColor(11, 34, 101)     # #0B2265
_GOLD = RGBColor(245, 166, 35)    # #F5A623
_CREAM = RGBColor(250, 245, 238)  # #FAF5EE
_DARK = RGBColor(15, 23, 42)
_MUTED = RGBColor(100, 116, 139)
_WHITE = RGBColor(255, 255, 255)


def _fmt_m(val: Any, ccy: str) -> str:
    try:
        v = float(val or 0.0)
    except (TypeError, ValueError):
        v = 0.0
    av = abs(v)
    sign = "-" if v < 0 else ""
    if av >= 1_000_000_000:
        return f"{sign}{av / 1_000_000_000:.2f}B {ccy}"
    if av >= 1_000_000:
        return f"{sign}{av / 1_000_000:.1f}M {ccy}"
    return f"{sign}{av:,.0f} {ccy}"


class IpoPitchDeckGenerator:
    """Apresentação institucional (10 slides) para Roadshow e Comités de Admissão à Bolsa."""

    SLIDE_W = Inches(13.333)
    SLIDE_H = Inches(7.5)

    def _add_chrome(self, slide, title: str, tag: str, page_no: int) -> None:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), self.SLIDE_W, Inches(0.12))
        bar.fill.solid()
        bar.fill.fore_color.rgb = _NAVY
        bar.line.fill.background()

        gold_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.15), Inches(12.1), Inches(0.03))
        gold_line.fill.solid()
        gold_line.fill.fore_color.rgb = _GOLD
        gold_line.line.fill.background()

        tb_tag = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(10), Inches(0.3))
        p_tag = tb_tag.text_frame.paragraphs[0]
        p_tag.text = tag.upper()
        p_tag.font.size = Pt(10)
        p_tag.font.bold = True
        p_tag.font.color.rgb = _GOLD

        tb_t = slide.shapes.add_textbox(Inches(0.6), Inches(0.55), Inches(11.5), Inches(0.55))
        p_t = tb_t.text_frame.paragraphs[0]
        p_t.text = title
        p_t.font.size = Pt(24)
        p_t.font.bold = True
        p_t.font.color.rgb = _NAVY

        tb_f = slide.shapes.add_textbox(Inches(0.6), Inches(7.08), Inches(12.1), Inches(0.3))
        pf = tb_f.text_frame.paragraphs[0]
        pf.text = f"ViabilizA+ África · ECM & IPO Advisory   |   Slide {page_no}"
        pf.font.size = Pt(9)
        pf.font.color.rgb = _MUTED

    def _kpi_card(self, slide, left: float, top: float, w: float, h: float, label: str, val: str, sub: str = "") -> None:
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h))
        box.fill.solid()
        box.fill.fore_color.rgb = _CREAM
        box.line.color.rgb = _GOLD
        box.line.width = Pt(1)

        tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(w - 0.36), Inches(h - 0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = label.upper()
        p1.font.size = Pt(10)
        p1.font.bold = True
        p1.font.color.rgb = _MUTED

        p2 = tf.add_paragraph()
        p2.text = val
        p2.font.size = Pt(20)
        p2.font.bold = True
        p2.font.color.rgb = _NAVY

        if sub:
            p3 = tf.add_paragraph()
            p3.text = sub
            p3.font.size = Pt(10)
            p3.font.color.rgb = _DARK

    def generate(self, mandate: Any, val: dict[str, Any], *, language: str = "pt") -> bytes:
        prs = Presentation()
        prs.slide_width = self.SLIDE_W
        prs.slide_height = self.SLIDE_H
        blank = prs.slide_layouts[6]

        ccy = val.get("currency") or "AOA"
        ex = val.get("exchange") or {}
        ex_code = ex.get("code") or "BODIVA"
        company = val.get("company_name") or getattr(mandate, "company_name", "Empresa")
        hist = val.get("historical") or {}
        latest_h = hist.get("latest") or {}
        ratios = latest_h.get("ratios") or {}
        dcf = val.get("dcf") or {}
        mult = val.get("multiples") or {}
        ipo = val.get("ipo_offer") or {}
        mkt = val.get("market") or {}
        ft = val.get("fintech") or {}
        esg = val.get("esg") or {}
        readiness = val.get("readiness") or {}
        proj_years = (val.get("projections") or {}).get("years") or []

        # Slide 1: Cover
        s1 = prs.slides.add_slide(blank)
        bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), self.SLIDE_W, self.SLIDE_H)
        bg.fill.solid()
        bg.fill.fore_color.rgb = _NAVY
        bg.line.fill.background()
        accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.1), Inches(1.4), Inches(0.08))
        accent.fill.solid()
        accent.fill.fore_color.rgb = _GOLD
        accent.line.fill.background()

        tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(2.35), Inches(11.5), Inches(3.2))
        tf1 = tb1.text_frame
        tf1.word_wrap = True
        p = tf1.paragraphs[0]
        p.text = f"INVESTOR ROADSHOW & IPO OFFERING — {ex_code}"
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = _GOLD

        p2 = tf1.add_paragraph()
        p2.text = company
        p2.font.size = Pt(42)
        p2.font.bold = True
        p2.font.color.rgb = _WHITE

        p3 = tf1.add_paragraph()
        p3.text = f"{ex.get('name_pt', ex_code)} · {ex.get('regulator', '')}\nCoordenador Líder: {getattr(mandate, 'lead_coordinator', None) or 'Sindicato ECM / Corporate Finance'}"
        p3.font.size = Pt(16)
        p3.font.color.rgb = _CREAM

        # Slide 2: Executive Highlights & Equity Story
        s2 = prs.slides.add_slide(blank)
        self._add_chrome(s2, "Resumo da Oferta & Equity Story", "Capítulo 1 · Executive Summary", 2)
        self._kpi_card(s2, 0.6, 1.5, 2.85, 1.55, "Valuation Pré-Money", _fmt_m(ipo.get("valuation_pre_money"), ccy), "Blend DCF/Múltiplos/SOTP/NAV")
        self._kpi_card(s2, 3.65, 1.5, 2.85, 1.55, "Captação Alvo IPO", _fmt_m(ipo.get("capital_to_raise"), ccy), f"Free Float: {ipo.get('actual_free_float_pct', 0):.1f}%")
        self._kpi_card(s2, 6.7, 1.5, 2.85, 1.55, "Preço Indicativo / Acção", f"{ipo.get('share_price_mid', 0):,.2f} {ccy}", f"Faixa: {ipo.get('share_price_low', 0):,.2f}–{ipo.get('share_price_high', 0):,.2f}")
        self._kpi_card(s2, 9.75, 1.5, 2.85, 1.55, "Prontidão Bolsa", f"{readiness.get('score_pct', 0):.1f}%", f"{readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} requisitos")

        self._kpi_card(s2, 0.6, 3.35, 3.85, 1.55, "Receita Último Exercício Auditado", _fmt_m(latest_h.get("revenue"), ccy), f"CAGR Histórico: {hist.get('historical_revenue_cagr_pct', 0):.1f}%")
        self._kpi_card(s2, 4.7, 3.35, 3.85, 1.55, "EBITDA & Margem Auditada", _fmt_m(latest_h.get("ebitda"), ccy), f"Margem: {ratios.get('ebitda_margin_pct', 0):.1f}% | ROE: {ratios.get('roe_pct', 0):.1f}%")
        self._kpi_card(s2, 8.8, 3.35, 3.85, 1.55, "WACC / CAPM Referência", f"{(val.get('macro_wacc_capm') or {}).get('wacc_pct', 0):.2f}%", f"Ke: {(val.get('macro_wacc_capm') or {}).get('cost_of_equity_ke_pct', 0):.2f}%")

        # Slide 3: Market TAM/SAM/SOM & Unit Economics (Fintech/Commercial)
        s3 = prs.slides.add_slide(blank)
        self._add_chrome(s3, "Mercado (TAM/SAM/SOM) & Unit Economics", "Capítulos 4–5 · Market & Business Model", 3)
        self._kpi_card(s3, 0.6, 1.5, 3.85, 1.6, "TAM (Mercado Total)", _fmt_m(mkt.get("tam"), ccy), f"CAGR Sectorial: {mkt.get('market_cagr_pct', 0):.1f}%")
        self._kpi_card(s3, 4.7, 1.5, 3.85, 1.6, "SAM (Mercado Servido)", _fmt_m(mkt.get("sam"), ccy), f"Quota Actual: {mkt.get('market_share_pct', 0):.2f}%")
        self._kpi_card(s3, 8.8, 1.5, 3.85, 1.6, "SOM (Mercado Alvo)", _fmt_m(mkt.get("som"), ccy), "Meta de captura pós-IPO")
        if ft.get("enabled"):
            self._kpi_card(s3, 0.6, 3.5, 2.85, 1.6, "MAU / DAU", f"{ft.get('mau', 0):,} / {ft.get('dau', 0):,}", f"Stickiness: {ft.get('stickiness_dau_mau_pct', 0):.1f}%")
            self._kpi_card(s3, 3.65, 3.5, 2.85, 1.6, "ARPU Mensal", f"{ft.get('arpu_monthly', 0):,.2f} {ccy}", f"Churn: {ft.get('churn_rate_monthly_pct', 0):.1f}%/mês")
            self._kpi_card(s3, 6.7, 3.5, 2.85, 1.6, "LTV / CAC", f"{ft.get('ltv_cac_ratio', 0):.2f}x", f"Payback: {ft.get('cac_payback_months', 0):.1f} meses")
            self._kpi_card(s3, 9.75, 3.5, 2.85, 1.6, "Utilizadores Registados", f"{ft.get('registered_users', 0):,}", f"Activos: {ft.get('active_users', 0):,}")

        # Slide 4: Historical & Projected Revenue / EBITDA Chart
        s4 = prs.slides.add_slide(blank)
        self._add_chrome(s4, "Performance Histórica Auditada & Projecções", "Capítulos 7–9 · Financial Trajectory", 4)
        all_y = (hist.get("years") or []) + proj_years
        cdata = CategoryChartData()
        cdata.categories = [str(y.get("year")) for y in all_y]
        cdata.add_series(f"Receita ({ccy})", [float(y.get("revenue", 0.0)) for y in all_y])
        cdata.add_series(f"EBITDA ({ccy})", [float(y.get("ebitda", 0.0)) for y in all_y])
        s4.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.45), Inches(12.0), Inches(5.2), cdata)

        # Slide 5: Valuation Football Field & Multiple Summary
        s5 = prs.slides.add_slide(blank)
        self._add_chrome(s5, "Valuation Multimetodologia (Football Field)", "Capítulo 10 · DCF, Múltiplos, NAV & SOTP", 5)
        ff_data = CategoryChartData()
        ff_items = val.get("football_field") or []
        ff_data.categories = [it["method"] for it in ff_items]
        ff_data.add_series("Mínimo", [float(it["low"]) for it in ff_items])
        ff_data.add_series("Base (Mid)", [float(it["mid"]) for it in ff_items])
        ff_data.add_series("Máximo", [float(it["high"]) for it in ff_items])
        s5.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.45), Inches(12.0), Inches(5.2), ff_data)

        # Slide 6: Use of Proceeds, ESG & Governance
        s6 = prs.slides.add_slide(blank)
        self._add_chrome(s6, "Utilização dos Recursos, ESG & Governação", "Capítulos 6, 11–13 · Governance & Capital Allocation", 6)
        uop = ipo.get("use_of_proceeds") or {}
        self._kpi_card(s6, 0.6, 1.5, 3.85, 1.55, "Expansão & Tecnologia", _fmt_m(float(uop.get("expansion_amount", 0)) + float(uop.get("technology_amount", 0)), ccy), f"{uop.get('expansion_pct', 40) + uop.get('technology_pct', 20):.0f}% dos fundos captados")
        self._kpi_card(s6, 4.7, 1.5, 3.85, 1.55, "Capital Circulante & Desendividamento", _fmt_m(float(uop.get("working_capital_amount", 0)) + float(uop.get("debt_reduction_amount", 0)), ccy), "Reforço de balanço e liquidez")
        self._kpi_card(s6, 8.8, 1.5, 3.85, 1.55, "Score ESG & Liderança Feminina", f"{esg.get('esg_compliance_score', 78):.0f}/100", f"{esg.get('female_leadership_pct', 35):.0f}% liderança | {esg.get('renewable_energy_pct', 34):.0f}% renováveis")
        self._kpi_card(s6, 0.6, 3.35, 12.05, 1.6, "Estrutura Pós-IPO & Recomendação ECM", f"Pós-Money: {_fmt_m(ipo.get('valuation_post_money'), ccy)} | Acções Pós-IPO: {ipo.get('post_money_shares', 0):,}", readiness.get("recommendation_pt", ""))

        buf = io.BytesIO()
        prs.save(buf)
        return buf.getvalue()
