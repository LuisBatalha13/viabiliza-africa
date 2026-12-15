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

from app.domain.catalog.report_i18n_fr import (
    normalize_report_lang,
    translate_en_to_fr_report_text,
    trilingue,
)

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

    def _add_chrome(self, slide, title: str, tag: str, page_no: int, *, lang: str = "pt") -> None:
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
        slide_lbl = trilingue(lang, "Diapositivo", "Slide", "Diapositive")
        adv_lbl = trilingue(lang, "ECM & Assessoria IPO", "ECM & IPO Advisory", "ECM & Conseil IPO")
        pf.text = f"ViabilizA+ África · {adv_lbl}   |   {slide_lbl} {page_no}"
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
        lang = normalize_report_lang(language)

        def _tr(pt: str, en: str, fr: str) -> str:
            return trilingue(lang, pt, en, fr)

        prs = Presentation()
        prs.slide_width = self.SLIDE_W
        prs.slide_height = self.SLIDE_H
        blank = prs.slide_layouts[6]

        ccy = val.get("currency") or "AOA"
        ex = val.get("exchange") or {}
        ex_code = ex.get("code") or "BODIVA"
        ex_name = (
            ex.get("name_fr") if lang == "fr" else (ex.get("name_en") if lang == "en" else None)
        ) or ex.get("name_en" if lang != "pt" else "name_pt") or ex.get("name_pt", ex_code)
        if lang == "fr" and not ex.get("name_fr"):
            ex_name = translate_en_to_fr_report_text(str(ex_name))
        company = val.get("company_name") or getattr(mandate, "company_name", _tr("Empresa", "Company", "Société"))
        hist = val.get("historical") or {}
        latest_h = hist.get("latest") or {}
        ratios = latest_h.get("ratios") or {}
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
        p.text = _tr(
            f"ROADSHOW DE INVESTIDORES & OFERTA IPO — {ex_code}",
            f"INVESTOR ROADSHOW & IPO OFFERING — {ex_code}",
            f"ROADSHOW INVESTISSEURS & OFFRE IPO — {ex_code}",
        )
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = _GOLD

        p2 = tf1.add_paragraph()
        p2.text = company
        p2.font.size = Pt(42)
        p2.font.bold = True
        p2.font.color.rgb = _WHITE

        p3 = tf1.add_paragraph()
        coord_lbl = _tr("Coordenador Líder", "Lead Coordinator", "Chef de File")
        syndicate_lbl = _tr("Sindicato ECM / Finanças Corporativas", "ECM Syndicate / Corporate Finance", "Syndicat ECM / Finance d'Entreprise")
        p3.text = f"{ex_name} · {ex.get('regulator', '')}\n{coord_lbl}: {getattr(mandate, 'lead_coordinator', None) or syndicate_lbl}"
        p3.font.size = Pt(16)
        p3.font.color.rgb = _CREAM

        # Slide 2: Executive Highlights & Equity Story
        s2 = prs.slides.add_slide(blank)
        self._add_chrome(
            s2,
            _tr("Resumo da Oferta & Equity Story", "Offering Summary & Equity Story", "Résumé de l'Offre & Equity Story"),
            _tr("Capítulo 1 · Sumário Executivo", "Chapter 1 · Executive Summary", "Chapitre 1 · Résumé Exécutif"),
            2,
            lang=lang,
        )
        self._kpi_card(
            s2, 0.6, 1.5, 2.85, 1.55,
            _tr("Valuation Pré-Money", "Pre-Money Valuation", "Valorisation Pré-Money"),
            _fmt_m(ipo.get("valuation_pre_money"), ccy),
            _tr("Blend DCF/Múltiplos/SOTP/NAV", "DCF/Multiples/SOTP/NAV Blend", "Mix DCF/Multiples/SOTP/ANR"),
        )
        self._kpi_card(
            s2, 3.65, 1.5, 2.85, 1.55,
            _tr("Captação Alvo IPO", "Target IPO Capital Raise", "Levée Cible IPO"),
            _fmt_m(ipo.get("capital_to_raise"), ccy),
            _tr(f"Free Float: {ipo.get('actual_free_float_pct', 0):.1f}%", f"Free Float: {ipo.get('actual_free_float_pct', 0):.1f}%", f"Flottant : {ipo.get('actual_free_float_pct', 0):.1f}%"),
        )
        self._kpi_card(
            s2, 6.7, 1.5, 2.85, 1.55,
            _tr("Preço Indicativo / Acção", "Indicative Price / Share", "Prix Indicatif / Action"),
            f"{ipo.get('share_price_mid', 0):,.2f} {ccy}",
            _tr(
                f"Faixa: {ipo.get('share_price_low', 0):,.2f}–{ipo.get('share_price_high', 0):,.2f}",
                f"Range: {ipo.get('share_price_low', 0):,.2f}–{ipo.get('share_price_high', 0):,.2f}",
                f"Fourchette : {ipo.get('share_price_low', 0):,.2f}–{ipo.get('share_price_high', 0):,.2f}",
            ),
        )
        self._kpi_card(
            s2, 9.75, 1.5, 2.85, 1.55,
            _tr("Prontidão Bolsa", "Listing Readiness", "Maturation Boursière"),
            f"{readiness.get('score_pct', 0):.1f}%",
            _tr(
                f"{readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} requisitos",
                f"{readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} items",
                f"{readiness.get('completed_items', 0)}/{readiness.get('total_items', 0)} critères",
            ),
        )

        self._kpi_card(
            s2, 0.6, 3.35, 3.85, 1.55,
            _tr("Receita Último Exercício Auditado", "Latest Audited Revenue", "CA Dernier Exercice Audité"),
            _fmt_m(latest_h.get("revenue"), ccy),
            _tr(f"CAGR Histórico: {hist.get('historical_revenue_cagr_pct', 0):.1f}%", f"Historical CAGR: {hist.get('historical_revenue_cagr_pct', 0):.1f}%", f"TCAM Historique : {hist.get('historical_revenue_cagr_pct', 0):.1f}%"),
        )
        self._kpi_card(
            s2, 4.7, 3.35, 3.85, 1.55,
            _tr("EBITDA & Margem Auditada", "Audited EBITDA & Margin", "EBITDA & Marge Auditée"),
            _fmt_m(latest_h.get("ebitda"), ccy),
            _tr(
                f"Margem: {ratios.get('ebitda_margin_pct', 0):.1f}% | ROE: {ratios.get('roe_pct', 0):.1f}%",
                f"Margin: {ratios.get('ebitda_margin_pct', 0):.1f}% | ROE: {ratios.get('roe_pct', 0):.1f}%",
                f"Marge : {ratios.get('ebitda_margin_pct', 0):.1f}% | ROE : {ratios.get('roe_pct', 0):.1f}%",
            ),
        )
        self._kpi_card(
            s2, 8.8, 3.35, 3.85, 1.55,
            _tr("WACC / CAPM Referência", "Benchmark WACC / CAPM", "CMPC (WACC) / MEDAF Réf."),
            f"{(val.get('macro_wacc_capm') or {}).get('wacc_pct', 0):.2f}%",
            f"Ke: {(val.get('macro_wacc_capm') or {}).get('cost_of_equity_ke_pct', 0):.2f}%",
        )

        # Slide 3: Market TAM/SAM/SOM & Unit Economics (Fintech/Commercial)
        s3 = prs.slides.add_slide(blank)
        self._add_chrome(
            s3,
            _tr("Mercado (TAM/SAM/SOM) & Unit Economics", "Market (TAM/SAM/SOM) & Unit Economics", "Marché (TAM/SAM/SOM) & Unit Economics"),
            _tr("Capítulos 4–5 · Mercado & Modelo de Negócio", "Chapters 4–5 · Market & Business Model", "Chapitres 4–5 · Marché & Modèle d'Affaires"),
            3,
            lang=lang,
        )
        self._kpi_card(
            s3, 0.6, 1.5, 3.85, 1.6,
            _tr("TAM (Mercado Total)", "TAM (Total Addressable Market)", "TAM (Marché Total)"),
            _fmt_m(mkt.get("tam"), ccy),
            _tr(f"CAGR Sectorial: {mkt.get('market_cagr_pct', 0):.1f}%", f"Sector CAGR: {mkt.get('market_cagr_pct', 0):.1f}%", f"TCAM Sectoriel : {mkt.get('market_cagr_pct', 0):.1f}%"),
        )
        self._kpi_card(
            s3, 4.7, 1.5, 3.85, 1.6,
            _tr("SAM (Mercado Servido)", "SAM (Serviceable Market)", "SAM (Marché Adressable)"),
            _fmt_m(mkt.get("sam"), ccy),
            _tr(f"Quota Actual: {mkt.get('market_share_pct', 0):.2f}%", f"Current Share: {mkt.get('market_share_pct', 0):.2f}%", f"Part Actuelle : {mkt.get('market_share_pct', 0):.2f}%"),
        )
        self._kpi_card(
            s3, 8.8, 1.5, 3.85, 1.6,
            _tr("SOM (Mercado Alvo)", "SOM (Target Obtainable Market)", "SOM (Marché Cible)"),
            _fmt_m(mkt.get("som"), ccy),
            _tr("Meta de captura pós-IPO", "Post-IPO capture target", "Objectif de part post-IPO"),
        )
        if ft.get("enabled"):
            self._kpi_card(s3, 0.6, 3.5, 2.85, 1.6, "MAU / DAU", f"{ft.get('mau', 0):,} / {ft.get('dau', 0):,}", f"Stickiness: {ft.get('stickiness_dau_mau_pct', 0):.1f}%")
            mo_u = _tr("mês", "mo", "mois")
            mos_u = _tr("meses", "months", "mois")
            self._kpi_card(
                s3, 3.65, 3.5, 2.85, 1.6,
                _tr("ARPU Mensal", "Monthly ARPU", "ARPU Mensuel"),
                f"{ft.get('arpu_monthly', 0):,.2f} {ccy}",
                f"Churn: {ft.get('churn_rate_monthly_pct', 0):.1f}%/{mo_u}",
            )
            self._kpi_card(s3, 6.7, 3.5, 2.85, 1.6, "LTV / CAC", f"{ft.get('ltv_cac_ratio', 0):.2f}x", f"Payback: {ft.get('cac_payback_months', 0):.1f} {mos_u}")
            self._kpi_card(
                s3, 9.75, 3.5, 2.85, 1.6,
                _tr("Utilizadores Registados", "Registered Users", "Utilisateurs Inscrits"),
                f"{ft.get('registered_users', 0):,}",
                _tr(f"Activos: {ft.get('active_users', 0):,}", f"Active: {ft.get('active_users', 0):,}", f"Actifs : {ft.get('active_users', 0):,}"),
            )

        # Slide 4: Historical & Projected Revenue / EBITDA Chart
        s4 = prs.slides.add_slide(blank)
        self._add_chrome(
            s4,
            _tr("Performance Histórica Auditada & Projecções", "Audited Historical Performance & Projections", "Performance Historique Auditée & Projections"),
            _tr("Capítulos 7–9 · Trajectória Financeira", "Chapters 7–9 · Financial Trajectory", "Chapitres 7–9 · Trajectoire Financière"),
            4,
            lang=lang,
        )
        all_y = (hist.get("years") or []) + proj_years
        cdata = CategoryChartData()
        cdata.categories = [str(y.get("year")) for y in all_y]
        cdata.add_series(_tr(f"Receita ({ccy})", f"Revenue ({ccy})", f"Chiffre d'Affaires ({ccy})"), [float(y.get("revenue", 0.0)) for y in all_y])
        cdata.add_series(f"EBITDA ({ccy})", [float(y.get("ebitda", 0.0)) for y in all_y])
        s4.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.45), Inches(12.0), Inches(5.2), cdata)

        # Slide 5: Valuation Football Field & Multiple Summary
        s5 = prs.slides.add_slide(blank)
        self._add_chrome(
            s5,
            _tr("Valuation Multimetodologia (Football Field)", "Multi-Methodology Valuation (Football Field)", "Évaluation Multi-Méthodes (Football Field)"),
            _tr("Capítulo 10 · DCF, Múltiplos, NAV & SOTP", "Chapter 10 · DCF, Multiples, NAV & SOTP", "Chapitre 10 · DCF, Multiples, ANR & SOTP"),
            5,
            lang=lang,
        )
        ff_data = CategoryChartData()
        ff_items = val.get("football_field") or []
        ff_data.categories = [it["method"] for it in ff_items]
        ff_data.add_series(_tr("Mínimo", "Low", "Minimum"), [float(it["low"]) for it in ff_items])
        ff_data.add_series(_tr("Base (Mid)", "Base (Mid)", "Base (Médian)"), [float(it["mid"]) for it in ff_items])
        ff_data.add_series(_tr("Máximo", "High", "Maximum"), [float(it["high"]) for it in ff_items])
        s5.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.45), Inches(12.0), Inches(5.2), ff_data)

        # Slide 6: Use of Proceeds, ESG & Governance
        s6 = prs.slides.add_slide(blank)
        self._add_chrome(
            s6,
            _tr("Utilização dos Recursos, ESG & Governação", "Use of Proceeds, ESG & Governance", "Utilisation des Fonds, ESG & Gouvernance"),
            _tr("Capítulos 6, 11–13 · Governação & Alocação de Capital", "Chapters 6, 11–13 · Governance & Capital Allocation", "Chapitres 6, 11–13 · Gouvernance & Allocation du Capital"),
            6,
            lang=lang,
        )
        uop = ipo.get("use_of_proceeds") or {}
        self._kpi_card(
            s6, 0.6, 1.5, 3.85, 1.55,
            _tr("Expansão & Tecnologia", "Expansion & Technology", "Expansion & Technologie"),
            _fmt_m(float(uop.get("expansion_amount", 0)) + float(uop.get("technology_amount", 0)), ccy),
            _tr(
                f"{uop.get('expansion_pct', 40) + uop.get('technology_pct', 20):.0f}% dos fundos captados",
                f"{uop.get('expansion_pct', 40) + uop.get('technology_pct', 20):.0f}% of proceeds raised",
                f"{uop.get('expansion_pct', 40) + uop.get('technology_pct', 20):.0f}% des fonds levés",
            ),
        )
        self._kpi_card(
            s6, 4.7, 1.5, 3.85, 1.55,
            _tr("Capital Circulante & Desendividamento", "Working Capital & Deleveraging", "BFR & Désendettement"),
            _fmt_m(float(uop.get("working_capital_amount", 0)) + float(uop.get("debt_reduction_amount", 0)), ccy),
            _tr("Reforço de balanço e liquidez", "Balance sheet & liquidity reinforcement", "Renforcement du bilan et de la liquidité"),
        )
        self._kpi_card(
            s6, 8.8, 1.5, 3.85, 1.55,
            _tr("Score ESG & Liderança Feminina", "ESG Score & Female Leadership", "Score ESG & Leadership Féminin"),
            f"{esg.get('esg_compliance_score', 78):.0f}/100",
            _tr(
                f"{esg.get('female_leadership_pct', 35):.0f}% liderança | {esg.get('renewable_energy_pct', 34):.0f}% renováveis",
                f"{esg.get('female_leadership_pct', 35):.0f}% leadership | {esg.get('renewable_energy_pct', 34):.0f}% renewables",
                f"{esg.get('female_leadership_pct', 35):.0f}% direction | {esg.get('renewable_energy_pct', 34):.0f}% renouvelables",
            ),
        )
        rec_raw = (
            (readiness.get("recommendation_fr") if lang == "fr" else None)
            or (readiness.get("recommendation_en") if lang != "pt" else None)
            or readiness.get("recommendation_pt", "")
        )
        if lang == "fr" and rec_raw:
            rec_raw = translate_en_to_fr_report_text(str(rec_raw))
        self._kpi_card(
            s6, 0.6, 3.35, 12.05, 1.6,
            _tr("Estrutura Pós-IPO & Recomendação ECM", "Post-IPO Structure & ECM Recommendation", "Structure Post-IPO & Recommandation ECM"),
            _tr(
                f"Pós-Money: {_fmt_m(ipo.get('valuation_post_money'), ccy)} | Acções Pós-IPO: {ipo.get('post_money_shares', 0):,}",
                f"Post-Money: {_fmt_m(ipo.get('valuation_post_money'), ccy)} | Post-IPO Shares: {ipo.get('post_money_shares', 0):,}",
                f"Post-Money : {_fmt_m(ipo.get('valuation_post_money'), ccy)} | Actions Post-IPO : {ipo.get('post_money_shares', 0):,}",
            ),
            rec_raw,
        )

        buf = io.BytesIO()
        prs.save(buf)
        return buf.getvalue()
