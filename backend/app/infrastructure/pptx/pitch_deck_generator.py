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
from app.domain.catalog.report_i18n_fr import (
    normalize_report_lang,
    translate_en_to_fr_report_text,
    trilingue,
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
        lecture_mode: bool = False,
        institutional_model: str | None = None,
    ) -> bytes:
        style = template_style or getattr(data, "template_style", "modern") or "modern"
        theme: ReportTheme = get_report_theme(style)
        lang = normalize_report_lang(getattr(data, "report_language", "pt"))
        currency = getattr(data, "report_currency", "AOA") or "AOA"
        fx = float(getattr(data, "exchange_rate", 1.0) or 1.0)
        p = data.project
        s = data.indicators_summary or {}
        cf = data.cash_flows or {}
        assump = data.assumptions or {}

        def _money(base_amount: Any) -> str:
            val = _num(base_amount, 0.0) * fx
            return ReportDataAggregator.format_money(val, currency, lang)

        def _compact_raw(converted_amount: Any) -> str:
            v = _num(converted_amount, 0.0)
            av = abs(v)
            sign = "-" if v < 0 else ""
            if av >= 1_000_000_000:
                return f"{sign}{av / 1_000_000_000:.2f}B {currency}"
            if av >= 1_000_000:
                return f"{sign}{av / 1_000_000:.1f}M {currency}"
            if av >= 1_000:
                return f"{sign}{av / 1_000:.1f}K {currency}"
            return f"{sign}{av:,.0f} {currency}"

        def _compact(base_amount: Any) -> str:
            return _compact_raw(_num(base_amount, 0.0) * fx)

        from app.application.services.fx_service import fx_rate as _fx_rate

        aoa_to_report_fx = _fx_rate("AOA", currency)

        def _aoa_compact(aoa_amount: Any) -> str:
            return _compact_raw(_num(aoa_amount, 0.0) * aoa_to_report_fx)

        def _t(pt: str, en: str, fr: str | None = None) -> str:
            return trilingue(lang, pt, en, fr)

        from app.domain.catalog.vuiff_framework import compute_vuiff_assessment, get_country_institutional_profile

        cp = get_country_institutional_profile(getattr(p, "country", None))
        c_name = _t(cp["name"], cp["name_en"], cp.get("name_fr"))
        c_strat = _t(cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        c_acc = _t(cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        c_labor = _t(cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))

        diag = data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
            sector=p.sector,
            dossier=getattr(p, "bankable_dossier", None),
            cash_flows=cf,
            indicators_summary=s,
            assumptions=assump,
            cost_items=data.cost_items,
            province=getattr(p, "company_province", None),
        )
        cat_lang = "en" if lang in ("en", "fr") else "pt"
        eco = compute_economic_impact_metrics(
            sector=p.sector,
            product_name=getattr(p, "company_activity", None) or p.name,
            cash_flows=cf,
            indicators_summary=s,
            cost_items=data.cost_items,
            bankable_diagnostics=diag,
            exchange_rate=fx,
            language=cat_lang,
        )
        eq = compute_equity_valuation_metrics(
            cash_flows=cf,
            indicators_summary=s,
            assumptions=assump,
            exchange_rate=fx,
            language=cat_lang,
        )
        if lang == "fr":
            for ek in ("sector_label", "international_economy_pt", "world_product_pt", "national_economy_pt"):
                if eco.get(ek):
                    eco[ek] = translate_en_to_fr_report_text(eco[ek])
            for m_row in eq.get("multiples_table") or []:
                if isinstance(m_row, dict):
                    for mk, mv in list(m_row.items()):
                        if isinstance(mv, str):
                            m_row[mk] = translate_en_to_fr_report_text(mv)
            for ex_row in eq.get("exit_options") or []:
                if isinstance(ex_row, dict):
                    for xk, xv in list(ex_row.items()):
                        if isinstance(xv, str):
                            ex_row[xk] = translate_en_to_fr_report_text(xv)

        deliv_meta = ReportDeliverable.resolve(getattr(data, "deliverable_format", None)).meta(lang)

        vuiff = compute_vuiff_assessment(
            project=p,
            assumptions=assump,
            indicators_summary=s,
            cash_flows=cf,
            cost_items=data.cost_items,
            bankable_diagnostics=diag,
            economic_impact=eco,
            equity_valuation=eq,
            monte_carlo=data.monte_carlo,
            ine_import_context=getattr(data, "ine_import_context", None),
            language=cat_lang,
        )
        if lang == "fr":
            vuiff["vuiff_index"]["decision"] = translate_en_to_fr_report_text(vuiff["vuiff_index"].get("decision"))
            vuiff["vuiff_index"]["rating"] = translate_en_to_fr_report_text(vuiff["vuiff_index"].get("rating"))
            for pr in vuiff["vuiff_index"].get("pillars") or []:
                if pr.get("label"):
                    pr["label"] = translate_en_to_fr_report_text(pr["label"])

        from app.domain.catalog.institutional_models import compute_institutional_dossier

        inst_info = (
            compute_institutional_dossier(
                model_code=institutional_model,
                project=p,
                assumptions=assump,
                indicators_summary=s,
                cash_flows=cf,
                vuiff_data=vuiff,
                economic_impact=eco,
                equity_valuation=eq,
                cost_items=data.cost_items,
                language=cat_lang,
            )
            if institutional_model
            else {}
        )
        vu_idx = vuiff["vuiff_index"]
        vu_bnk = vuiff["banking"]
        vu_inv = vuiff["investment"]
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
        yr_u = _t("Anos", "Years", "Ans")
        pb_str = f"{_num(payback):.1f} {yr_u}" if payback is not None else f"> {horizon} {yr_u}"
        dscr_min = s.get("dscr_min")
        dscr_str = f"{_num(dscr_min):.2f}x" if dscr_min is not None else _t("N/A (0% Dívida)", "N/A (0% Debt)", "N/A (0% Dette)")
        il_val = _num(s.get("pi") or s.get("profitability_index"), 0.0)
        b_idx = diag.get("bankability_index") or {}
        bank_score = _num(b_idx.get("overall_score_pct"), 0.0)
        viable = vpl > 0 and (dscr_min is None or _num(dscr_min) >= 1.2)
        verdict = (
            _t("PROJECTO VIÁVEL · BANCÁVEL", "VIABLE · BANKABLE PROJECT", "PROJET VIABLE · FINANÇABLE")
            if viable
            else _t("ANÁLISE RECOMENDADA / REESTRUTURAÇÃO", "REVIEW / RESTRUCTURING ADVISED", "RÉVISION / RESTRUCTURATION RECOMMANDÉE")
        )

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
            p1.font.name = "Calibri"
            p1.font.bold = True
            p1.font.size = Pt(20)
            p1.font.color.rgb = c_white
            p2 = tf.add_paragraph()
            p2.text = subtitle
            p2.font.name = "Calibri"
            p2.font.size = Pt(11)
            p2.font.color.rgb = RGBColor(220, 232, 245)

            ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.3))
            ftf = ft.text_frame
            fp = ftf.paragraphs[0]
            fp.text = f"ViabilizA+ {_t('África', 'Africa', 'Afrique')}  ·  {p.name} ({p.company_name or _t('Promotor', 'Sponsor', 'Promoteur')})  ·  {_t('Moeda', 'Currency', 'Devise')}: {currency}  ·  {_t('Slide', 'Slide', 'Diapo')} {num_label}/__TOTAL_SLIDES__"
            fp.font.name = "Calibri"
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

        if lecture_mode:
            from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack

            include_guide = bool(getattr(data, "include_teacher_guide", True))
            pack = build_academic_pedagogical_pack(data, include_teacher_guide=include_guide)
            plang = normalize_report_lang(pack.get("language") or lang)
            capm = pack["capm_breakdown"]
            yr_lbl = trilingue(plang, "Ano", "Yr", "An")
            revs_op = [_num(cf.get("revenue")[i]) for i in op_idx] if cf.get("revenue") else [0.0] * len(op_idx)
            ebits_op = [_num(cf.get("ebitda")[i]) for i in op_idx] if cf.get("ebitda") else [0.0] * len(op_idx)
            nets_op = [_num(cf.get("net_income")[i]) for i in op_idx] if cf.get("net_income") else [0.0] * len(op_idx)
            cfads_src = cf.get("cfads") or cf.get("ebitda") or []
            ds_src = cf.get("debt_service") or []
            cfads_op = [_num(cfads_src[i]) for i in op_idx] if cfads_src else [0.0] * len(op_idx)
            ds_op = [_num(ds_src[i]) for i in op_idx] if ds_src else [0.0] * len(op_idx)

            # Slide 1: Capa da Aula
            ls1 = prs.slides.add_slide(blank)
            _set_slide_bg(ls1, c_primary_dark)
            bar_l = ls1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), self.SLIDE_H)
            bar_l.fill.solid()
            bar_l.fill.fore_color.rgb = c_accent
            bar_l.line.fill.background()

            b_l = ls1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(0.72), Inches(8.8), Inches(0.46))
            b_l.fill.solid()
            b_l.fill.fore_color.rgb = c_accent
            b_l.line.fill.background()
            bp_l = b_l.text_frame.paragraphs[0]
            if include_guide:
                bp_l.text = trilingue(
                    plang,
                    "  AULA DIDÁCTICA UNIVERSITÁRIA · EDIÇÃO DOCENTE (COM GABARITO)",
                    "  UNIVERSITY LECTURE DECK · INSTRUCTOR EDITION (WITH KEY)",
                    "  SUPPORT DE COURS UNIVERSITAIRE · ÉDITION ENSEIGNANT (AVEC CORRIGÉ)",
                )
            else:
                bp_l.text = trilingue(
                    plang,
                    "  AULA DIDÁCTICA UNIVERSITÁRIA · CADERNO DO ESTUDANTE",
                    "  UNIVERSITY LECTURE DECK · STUDENT WORKBOOK",
                    "  SUPPORT DE COURS UNIVERSITAIRE · CAHIER ÉTUDIANT",
                )
            bp_l.font.bold = True
            bp_l.font.size = Pt(11)
            bp_l.font.color.rgb = c_white

            tb_l = ls1.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(11.6), Inches(2.3))
            ttf_l = tb_l.text_frame
            ttf_l.word_wrap = True
            lp1 = ttf_l.paragraphs[0]
            lp1.text = f"{trilingue(plang, 'Estudo de Caso', 'Case Study', 'Étude de Cas')}: {p.name}"
            lp1.font.bold = True
            lp1.font.size = Pt(34)
            lp1.font.color.rgb = c_white
            lp2 = ttf_l.add_paragraph()
            lp2.text = f"{p.company_name or trilingue(plang, 'Entidade Promotora', 'Sponsor Entity', 'Entité Promotrice')} · {eco.get('sector_label') or eco['sector_label_pt']}"
            lp2.font.size = Pt(18)
            lp2.font.color.rgb = RGBColor(200, 230, 225)
            lp2.space_before = Pt(10)
            lp3 = ttf_l.add_paragraph()
            lp3.text = trilingue(
                plang,
                f"{p.company_province or ''}, {capm['country_label']} · Horizonte {horizon} Anos · WACC {pack['wacc_pct']:.2f}% (Real {capm['wacc_real_pct']:.2f}%) · IFC / BNA / AfDB",
                f"{p.company_province or ''}, {capm['country_label']} · {horizon}-Year Horizon · Nominal WACC {pack['wacc_pct']:.2f}% (Real {capm['wacc_real_pct']:.2f}%) · IFRS / AfDB",
                f"{p.company_province or ''}, {capm['country_label']} · Horizon {horizon} Ans · CMPC Nominal {pack['wacc_pct']:.2f}% (Réel {capm['wacc_real_pct']:.2f}%) · IFRS / BAD",
            )
            lp3.font.size = Pt(13)
            lp3.font.color.rgb = RGBColor(180, 200, 215)
            lp3.space_before = Pt(8)

            lcover_metrics = [
                (trilingue(plang, "INVESTIMENTO (I0 = CAPEX + NFM0)", "GLOBAL OUTLAY (I0 = CAPEX+NWC0)", "INVESTISSEMENT (I0 = CAPEX + BFR0)"), _compact(i0_val), f"CAPEX {_compact(capex_val)} · {trilingue(plang, 'NFM0', 'NWC0', 'BFR0')} {_compact(nfm0_val)}"),
                (trilingue(plang, "CRIAÇÃO DE VALOR (VAL)", "NET PRESENT VALUE (NPV)", "CRÉATION DE VALEUR (VAN)"), _compact(vpl), f"WACC {pack['wacc_pct']:.2f}% | Ke {capm['ke_usd_pct']:.1f}%"),
                (trilingue(plang, "RETORNO (TIR / PAYBACK)", "RETURN (IRR / PAYBACK)", "RENTABILITÉ (TRI / PAYBACK)"), tir_str, f"Payback {pb_str}"),
                (trilingue(plang, "IMPACTO NACIONAL (VAB)", "ECONOMIC VALUE (GVA)", "VALEUR AJOUTÉE (VAB)"), _compact(eco["vab_total"]), f"Min DSCR {dscr_str}"),
            ]
            for idx, (m_t, m_v, m_s) in enumerate(lcover_metrics):
                _card(ls1, 0.75 + idx * 3.02, 4.45, 2.85, 1.55, m_t, m_v, m_s, accent=c_accent if idx % 2 else c_sec)

            lf1 = ls1.shapes.add_textbox(Inches(0.75), Inches(6.55), Inches(11.8), Inches(0.5))
            lf1p = lf1.text_frame.paragraphs[0]
            lf1p.text = f"ViabilizA+ Academia · {datetime.now().strftime('%d/%m/%Y')} · SHA-256 {(data.verification_hash or '')[:22]}..."
            lf1p.font.size = Pt(11)
            lf1p.font.color.rgb = RGBColor(210, 225, 235)

            # Slide 2: Objectivos Pedagógicos & Mapa da Aula
            ls2 = prs.slides.add_slide(blank)
            _header_footer(
                ls2, "02",
                trilingue(plang, "OBJECTIVOS PEDAGÓGICOS & ROTEIRO DO SEMINÁRIO", "LEARNING OBJECTIVES & SEMINAR ROADMAP", "OBJECTIFS PÉDAGOGIQUES & FEUILLE DE ROUTE"),
                trilingue(plang, "Competências Analíticas Trabalhadas a Partir dos Dados SSoT do Projecto", "Analytical Competencies Built on Live SSoT Project Actuals", "Compétences Analytiques Développées à Partir des Données SSoT du Projet"),
            )
            roadmap = trilingue(
                plang,
                [
                    ["Módulo 1 (Slides 3–4)", "Estrutura de Investimento I0 & DRE", "Separar CAPEX vs NFM0 e EBITDA vs Lucro Líquido Contabilístico"],
                    ["Módulo 2 (Slides 5–6)", "CAPM Soberano, (1+WACC)^-t, VAL & TIR", "Provar manualmente cada fluxo FCFF descontado e a taxa real de Fisher"],
                    ["Módulo 3 (Slides 7–8)", "Bancabilidade DSCR & Análise de Risco", "Avaliar solvabilidade BNA/IFC (>= 1.20x–1.25x) e stress +4 p.p. no WACC"],
                    ["Módulo 4 (Slides 9–10)", "Macroeconomia VAB/INE & Conceitos-Chave", "Ligar rentabilidade privada ao impacto nacional, divisas e IFC PS1–PS8"],
                    ["Módulo 5 (Slides 11–12)", "Caso de Estudo, Questões & Gabarito", "6 perguntas quantitativas/qualitativas para debate ou exame universitário"],
                ],
                [
                    ["Module 1 (Slides 3–4)", "Global Outlay I0 & P&L Structure", "Separate CAPEX vs NWC0 and EBITDA vs Accounting Net Income"],
                    ["Module 2 (Slides 5–6)", "CAPM Sovereign Risk, (1+r)^-t & NPV/IRR", "Audit manual FCFF discounting, Fisher real WACC and capital budgeting criteria"],
                    ["Module 3 (Slides 7–8)", "Bankability (DSCR) & Risk Stress Test", "Test debt service coverage (>= 1.25x), +4 pp WACC shock and Monte Carlo"],
                    ["Module 4 (Slides 9–10)", "Macro Impact (GVA / FX) & Bilingual Glossary", "Bridge corporate finance to AfDB economic impact and IFC PS1–PS8"],
                    ["Module 5 (Slides 11–12)", "Case Study Questions & Instructor Key", "6 quantitative/policy seminar questions + verified solution key"],
                ],
                [
                    ["Module 1 (Diapos 3–4)", "Investissement Initial I0 & Compte de Résultat", "Distinguer CAPEX vs BFR0 et EBE/EBITDA vs Résultat Net Comptable"],
                    ["Module 2 (Diapos 5–6)", "MEDAF/CAPM Souverain, (1+r)^-t, VAN & TRI", "Vérifier l'actualisation des FCFF, le CMPC réel de Fisher et les critères"],
                    ["Module 3 (Diapos 7–8)", "Bancabilité (DSCR) & Test de Résistance", "Tester la couverture de dette (>= 1,25x), choc +4 p.p. CMPC et Monte-Carlo"],
                    ["Module 4 (Diapos 9–10)", "Impact Macro (VAB / Devises) & Glossaire", "Relier finance d'entreprise à l'impact économique BAD et normes IFC PS1–PS8"],
                    ["Module 5 (Diapos 11–12)", "Étude de Cas, Questions & Corrigé", "6 questions quantitatives et de politique financière + corrigé détaillé"],
                ],
            )
            _table(
                ls2, 0.55, 1.3, 12.22, 5.45,
                trilingue(
                    plang,
                    ["ETAPA DA AULA", "TEMA CENTRAL", "COMPETÊNCIA / RESULTADO ESPERADO"],
                    ["SESSION MODULE", "CORE TOPIC", "COMPETENCY / LEARNING OUTCOME"],
                    ["MODULE DU COURS", "THÈME CENTRAL", "COMPÉTENCE / ACQUIS VISÉ"],
                ),
                roadmap, [2.7, 3.8, 5.72],
            )

            # Slide 3: Passo 1 — I0 = CAPEX + NFM0
            ls3 = prs.slides.add_slide(blank)
            _header_footer(
                ls3, "03",
                trilingue(plang, "PASSO 1 — INVESTIMENTO GLOBAL (I0 = CAPEX + NFM0)", "STEP 1 — GLOBAL INVESTMENT (I0 = CAPEX + NWC0)", "ÉTAPE 1 — INVESTISSEMENT GLOBAL (I0 = CAPEX + BFR0)"),
                trilingue(plang, "Porque o Capital Circulante Inicial Integra a Saída do Ano 0", "Why Initial Net Working Capital Integrates into Year-0 Outlay", "Pourquoi le BFR Initial s'Intègre dans la Sortie de Trésorerie An 0"),
            )
            f0 = pack["formulas_walkthrough"][0]
            _card(ls3, 0.55, 1.25, 3.9, 1.5, trilingue(plang, "CAPEX INICIAL", "INITIAL CAPEX", "CAPEX INITIAL"), _compact(capex_val), trilingue(plang, "Imobilizado tangível e intangível", "Fixed & intangible assets", "Immobilisations corporelles et incorporelles"))
            _card(ls3, 4.7, 1.25, 3.9, 1.5, trilingue(plang, "NFM INICIAL (ANO 0)", "INITIAL NWC (NWC0)", "BFR INITIAL (BFR0)"), _compact(nfm0_val), trilingue(plang, "Existências + clientes líquidos de fornecedores", "Inventory + receivables net of payables", "Stocks + créances clients nets des fournisseurs"))
            _card(ls3, 8.85, 1.25, 3.9, 1.5, trilingue(plang, "INVESTIMENTO TOTAL (I0)", "GLOBAL OUTLAY (I0)", "INVESTISSEMENT TOTAL (I0)"), _compact(i0_val), f0["formula"])
            _table(
                ls3, 0.55, 3.0, 12.22, 3.7,
                trilingue(plang, ["COMPONENTE DE DECISÃO", "DEFINIÇÃO & SUBSTITUIÇÃO NO CASO"], ["DECISION COMPONENT", "DEFINITION & CASE APPLICATION"], ["COMPOSANTE DE DÉCISION", "DÉFINITION & APPLICATION AU CAS"]),
                [
                    [trilingue(plang, "Fórmula Geral", "General Formula", "Formule Générale"), f0["formula"]],
                    [trilingue(plang, "Variáveis", "Variables", "Variables"), f0["variables"]],
                    [trilingue(plang, "Aplicação Numérica Real", "Live Case Substitution", "Application Numérique Réelle"), f0["substitution"]],
                    [trilingue(plang, "Erro Comum em Aula", "Classroom Pitfall", "Erreur Fréquente"), f0["pedagogical_note"]],
                ],
                [3.4, 8.82],
            )

            # Slide 4: Passo 2 — DRE & EBITDA vs Lucro Líquido
            ls4 = prs.slides.add_slide(blank)
            _header_footer(
                ls4, "04",
                trilingue(plang, "PASSO 2 — DEMONSTRAÇÃO DE RESULTADOS (EBITDA VS. LUCRO LÍQUIDO)", "STEP 2 — INCOME STATEMENT (EBITDA VS. NET INCOME)", "ÉTAPE 2 — COMPTE DE RÉSULTAT (EBITDA VS. RÉSULTAT NET)"),
                trilingue(plang, "Porque Partimos do EBITDA e Não do Lucro Líquido para Medir Caixa", "Why Cash Valuation Starts from EBITDA Rather than Accounting Profit", "Pourquoi l'Évaluation des Flux Part de l'EBITDA et Non du Résultat Net"),
            )
            cd_dre = CategoryChartData()
            cd_dre.categories = [f"{yr_lbl} {y}" for y in op_years]
            cd_dre.add_series(trilingue(plang, "Receita", "Revenue", "Chiffre d'affaires"), [round(v * fx, 2) for v in revs_op])
            cd_dre.add_series("EBITDA", [round(v * fx, 2) for v in ebits_op])
            cd_dre.add_series(trilingue(plang, "Lucro Líquido", "Net Income", "Résultat Net"), [round(v * fx, 2) for v in nets_op])
            ch_dre = ls4.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.55), Inches(1.25), Inches(7.1), Inches(5.5), cd_dre).chart
            ch_dre.has_legend = True
            ch_dre.legend.position = XL_LEGEND_POSITION.BOTTOM
            _card(ls4, 7.85, 1.25, 4.9, 1.7, trilingue(plang, "CONCEITO DE AULA: DEPRECIAÇÃO", "CLASSROOM RULE: DEPRECIATION", "RÈGLE CLÉ : AMORTISSEMENT"), trilingue(plang, "Custo Não-Caixa", "Non-Cash Charge", "Charge Non Décaissée"), trilingue(plang, "Reduz o lucro contabilístico e gera poupança fiscal, mas não sai do banco no exercício.", "Lowers accounting EBT & tax shield without leaving the bank account.", "Réduit le résultat comptable et l'impôt sans sortie réelle de trésorerie."))
            _card(ls4, 7.85, 3.15, 4.9, 1.7, trilingue(plang, "EBITDA ACUMULADO", "CUMULATIVE EBITDA", "EBITDA CUMULÉ"), _compact(sum(ebits_op)), f"{trilingue(plang, 'Margem média', 'Avg margin', 'Marge moyenne')}: {(sum(ebits_op) / sum(revs_op) * 100.0 if sum(revs_op) else 0):.1f}%")
            _card(ls4, 7.85, 5.05, 4.9, 1.7, trilingue(plang, "LUCRO LÍQUIDO ACUMULADO", "CUMULATIVE NET INCOME", "RÉSULTAT NET CUMULÉ"), _compact(sum(nets_op)), trilingue(plang, "Após amortizações, juros e Imposto Industrial", "After D&A, debt interest & corporate tax", "Après dotations, intérêts financiers et impôt"))

            # Slide 5: Passo 3 — FCFF & Tabela de Actualização
            ls5 = prs.slides.add_slide(blank)
            _header_footer(
                ls5, "05",
                f"{trilingue(plang, 'PASSO 3 — TABELA DE ACTUALIZAÇÃO', 'STEP 3 — DISCOUNTING PROOF', 'ÉTAPE 3 — PREUVE D\'ACTUALISATION')} (1 + {pack['wacc_pct']:.2f}%)^-t",
                trilingue(plang, "Prova Matemática Anual do Fluxo Livre (FCFF) e Saldo Actualizado", "Year-by-Year Proof of Free Cash Flow to the Firm (FCFF) & Cumulative PV", "Preuve Mathématique Annuelle du Flux Disponible (FCFF) & VA Cumulée"),
            )
            sched_rows = [
                [
                    f"{yr_lbl} {r['year']}",
                    _compact(r["fcff"]),
                    f"{r['discount_factor']:.4f}",
                    _compact(r["pv"]),
                    _compact(r["cum_pv"]),
                    r["formula_note"],
                ]
                for r in pack["discounting_schedule"][:8]
            ]
            _table(
                ls5, 0.55, 1.25, 12.22, 5.5,
                trilingue(
                    plang,
                    ["ANO", "FCFF", "FACTOR (1+r)^-t", "VA (PV)", "VA ACUMULADO", "FÓRMULA DE DESCONTO"],
                    ["YEAR", "FCFF", "FACTOR (1+r)^-t", "PV", "CUMULATIVE PV", "DISCOUNT FORMULA"],
                    ["ANNÉE", "FCFF", "FACTEUR (1+r)^-t", "VA", "VA CUMULÉE", "FORMULE D'ACTUALISATION"],
                ),
                sched_rows, [1.0, 2.2, 1.7, 2.2, 2.3, 2.82],
            )

            # Slide 6: Passo 4 — Critérios de Decisão & CAPM Soberano
            ls6 = prs.slides.add_slide(blank)
            _header_footer(
                ls6, "06",
                trilingue(plang, "PASSO 4 — CRITÉRIOS DE DECISÃO & CAPM SOBERANO", "STEP 4 — CAPITAL BUDGETING CRITERIA & SOVEREIGN CAPM", "ÉTAPE 4 — CRITÈRES DE DÉCISION & MEDAF SOUVERAIN"),
                trilingue(plang, "VAL > 0, TIR > WACC, IL > 1.0x, CAPM (Ke = Rf + β·ERP + CRP) & Fisher", "NPV > 0, IRR > WACC, PI > 1.0x, CAPM (Ke = Rf + β·ERP + CRP) & Fisher", "VAN > 0, TRI > CMPC, IP > 1,0x, MEDAF (Ke = Rf + β·ERP + CRP) & Fisher"),
            )
            _card(ls6, 0.55, 1.25, 2.9, 1.55, trilingue(plang, "VAL (VPL)", "NPV (VAL)", "VAN (NPV)"), _compact(vpl), trilingue(plang, "Aceitar se VAL > 0", "Accept if NPV > 0", "Accepter si VAN > 0"))
            _card(ls6, 3.65, 1.25, 2.9, 1.55, trilingue(plang, "TIR vs WACC", "IRR vs WACC", "TRI vs CMPC"), tir_str, f"Nom {pack['wacc_pct']:.2f}% | {trilingue(plang, 'Real', 'Real', 'Réel')} {capm['wacc_real_pct']:.2f}%")
            _card(ls6, 6.75, 1.25, 2.9, 1.55, "CAPM Ke (USD)", f"{capm['ke_usd_pct']:.2f}%", f"Rf {capm['rf_pct']}% + CRP {capm['crp_pct']}%")
            _card(ls6, 9.85, 1.25, 2.9, 1.55, trilingue(plang, "PAYBACK DESCONTADO", "DISCOUNTED PAYBACK", "PAYBACK ACTUALISÉ"), pb_str, f"PI/IL = {il_val:.2f}x")
            f_val = pack["formulas_walkthrough"][1]
            f_capm = pack["formulas_walkthrough"][3]
            _table(
                ls6, 0.55, 3.05, 12.22, 3.7,
                trilingue(plang, ["CRITÉRIO", "FÓRMULA", "APLICAÇÃO NO CASO", "REGRA DE DECISÃO"], ["CRITERION", "FORMULA", "CASE SUBSTITUTION", "RULE"], ["CRITÈRE", "FORMULE", "APPLICATION AU CAS", "RÈGLE DE DÉCISION"]),
                [
                    [trilingue(plang, "VAL", "NPV", "VAN"), f_val["formula"], f_val["substitution"], f_val["pedagogical_note"]],
                    ["CAPM & Fisher", f_capm["formula"], f_capm["substitution"], f_capm["pedagogical_note"]],
                ],
                [1.8, 3.3, 3.6, 3.52],
            )

            # Slide 7: Passo 5 — DSCR & Bancabilidade
            ls7 = prs.slides.add_slide(blank)
            _header_footer(
                ls7, "07",
                trilingue(plang, "PASSO 5 — FINANCIAMENTO & COBERTURA DA DÍVIDA (DSCR)", "STEP 5 — DEBT STRUCTURE & COVERAGE RATIO (DSCR)", "ÉTAPE 5 — FINANCEMENT & COUVERTURE DE LA DETTE (DSCR)"),
                trilingue(plang, "Solvabilidade Bancária Anual vs. Rentabilidade de Longo Prazo", "Annual Bank Solvency vs. Long-Run NPV (IFC / BNA Prudential Floors)", "Solvabilité Bancaire Annuelle vs. Rentabilité à Long Terme (Seuils IFC / BAD)"),
            )
            cd_dscr = CategoryChartData()
            cd_dscr.categories = [f"{yr_lbl} {y}" for y in op_years]
            cd_dscr.add_series("CFADS", [round(v * fx, 2) for v in cfads_op])
            cd_dscr.add_series(trilingue(plang, "Serviço da Dívida", "Debt Service", "Service de la Dette"), [round(v * fx, 2) for v in ds_op])
            ch_dscr = ls7.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.55), Inches(1.25), Inches(7.1), Inches(5.5), cd_dscr).chart
            ch_dscr.has_legend = True
            ch_dscr.legend.position = XL_LEGEND_POSITION.BOTTOM
            f_dscr = pack["formulas_walkthrough"][4]
            _card(ls7, 7.85, 1.25, 4.9, 1.65, trilingue(plang, "DSCR MÍNIMO APURADO", "MINIMUM DSCR", "DSCR MINIMUM CALCULÉ"), dscr_str, "BNA >= 1.20x | IFC / DFI > 1.25x")
            _card(ls7, 7.85, 3.1, 4.9, 1.75, trilingue(plang, "FÓRMULA DE COBERTURA", "COVERAGE FORMULA", "FORMULE DE COUVERTURE"), trilingue(plang, "CFADS / Serviço Dívida", "CFADS / Debt Service", "CFADS / Service Dette"), f_dscr["substitution"])
            _card(ls7, 7.85, 5.05, 4.9, 1.7, trilingue(plang, "LIÇÃO PRÁTICA DE CRÉDITO", "BANKING INSIGHT", "ENSEIGNEMENT CRÉDIT"), trilingue(plang, "Carência & Maturidade", "Grace Period & Tenor", "Différé & Maturité"), f_dscr["pedagogical_note"])

            # Slide 8: Passo 6 — Análise de Risco & Teste de Stress WACC
            ls8 = prs.slides.add_slide(blank)
            _header_footer(
                ls8, "08",
                trilingue(plang, "PASSO 6 — RISCO DETERMINÍSTICO VS. ESTOCÁSTICO (MONTE CARLO)", "STEP 6 — DETERMINISTIC VS. STOCHASTIC RISK (MONTE CARLO)", "ÉTAPE 6 — RISQUE DÉTERMINISTE VS. STOCHASTIQUE (MONTE-CARLO)"),
                f"{trilingue(plang, 'Impacto de Choque Monetário (+4 p.p. no WACC', 'Monetary Stress Shock (+4.0 pp WACC', 'Choc Monétaire (+4,0 p.p. sur le CMPC')} → {(pack['wacc_pct'] + 4.0):.2f}%)",
            )
            mc = data.monte_carlo or {}
            mc_res = mc.get("results") or {} if isinstance(mc, dict) else {}
            prob_raw = mc_res.get("probability_npv_positive") or mc_res.get("probability_viable") or 0.0
            prob_pct = float(prob_raw) * 100.0 if float(prob_raw) <= 1.0 else float(prob_raw)
            _card(ls8, 0.55, 1.25, 3.9, 1.55, trilingue(plang, "VAL CENÁRIO BASE", "BASE CASE NPV", "VAN SCÉNARIO DE BASE"), _compact(vpl), f"WACC Base {pack['wacc_pct']:.2f}%")
            _card(ls8, 4.7, 1.25, 3.9, 1.55, trilingue(plang, "VAL STRESS (+4 p.p. WACC)", "STRESS NPV (+4 pp WACC)", "VAN STRESS (+4 p.p. CMPC)"), _compact(pack["vpl_stress_4pp"]), f"Stress WACC {(pack['wacc_pct'] + 4.0):.2f}%")
            _card(ls8, 8.85, 1.25, 3.9, 1.55, trilingue(plang, "MONTE CARLO P(VAL > 0)", "MONTE CARLO P(NPV > 0)", "MONTE-CARLO P(VAN > 0)"), f"{prob_pct:.1f}%" if mc_res else trilingue(plang, "Disponível no Painel", "Run in Analysis", "Disponible en Analyse"), f"{int(mc.get('iterations') or 0):,} {trilingue(plang, 'ensaios', 'trials', 'essais')}")
            c3 = pack["didactic_callouts"][3]
            _table(
                ls8, 0.55, 3.05, 12.22, 3.65,
                trilingue(plang, ["DIMENSÃO DE RISCO", "EXPOSIÇÃO DIDÁCTICA"], ["RISK DIMENSION", "DIDACTIC EVIDENCE"], ["DIMENSION DE RISQUE", "ÉVIDENCE PÉDAGOGIQUE"]),
                [
                    [c3["title"], c3["body"]],
                    [
                        trilingue(plang, "Elasticidade ao Custo do Capital", "Rate Elasticity", "Élasticité au Coût du Capital"),
                        trilingue(
                            plang,
                            f"Subir o WACC em +4,0 p.p. reduz o VAL de {_compact(vpl)} para {_compact(pack['vpl_stress_4pp'])}.",
                            f"+4.0 pp WACC shock shifts NPV from {_compact(vpl)} to {_compact(pack['vpl_stress_4pp'])}.",
                            f"Un choc de +4,0 p.p. sur le CMPC fait passer la VAN de {_compact(vpl)} à {_compact(pack['vpl_stress_4pp'])}.",
                        ),
                    ],
                    [
                        "IFC PS1–PS8 Bankability",
                        f"A–F Readiness Score: {bank_score:.1f}% ({b_idx.get('tier_fr') if (plang == 'fr' and b_idx.get('tier_fr')) else trilingue(plang, b_idx.get('tier_pt') or 'Bancável', b_idx.get('tier_en') or 'Bankable', 'Finançable')}).",
                    ],
                ],
                [3.8, 8.42],
            )

            # Slide 9: Passo 7 — Macroeconomia (VAB, PRODESI/INE) & ESG
            ls9 = prs.slides.add_slide(blank)
            _header_footer(
                ls9, "09",
                trilingue(plang, "PASSO 7 — IMPACTO MACROECONÓMICO (VAB · DIVISAS · PRODESI)", "STEP 7 — MACRO IMPACT (GVA · NET FX · CONTINENTAL DEVELOPMENT)", "ÉTAPE 7 — IMPACT MACROÉCONOMIQUE (VAB · DEVISES · DÉVELOPPEMENT)"),
                trilingue(plang, "Da Rentabilidade Privada para o Desenvolvimento Económico Nacional", "From Private Profitability to National Economic Development (AfDB / IFC)", "De la Rentabilité Privée au Développement Économique National (BAD / IFC)"),
            )
            _card(ls9, 0.55, 1.25, 2.9, 1.55, trilingue(plang, "VAB TOTAL", "TOTAL GVA", "VAB TOTALE"), _compact(eco["vab_total"]), f"{eco['vab_over_rev_pct']:.1f}% {trilingue(plang, 'das receitas', 'of revenue', 'des revenus')}")
            _card(ls9, 3.65, 1.25, 2.9, 1.55, trilingue(plang, "POUPANÇA LÍQ. FX", "NET FX SAVINGS", "ÉCONOMIE NETTE DE DEVISES"), _compact(eco["net_fx_savings"]), f"{trilingue(plang, 'Retenção', 'Retention', 'Rétention')} {eco['fx_savings_pct']:.1f}%")
            _card(ls9, 6.75, 1.25, 2.9, 1.55, trilingue(plang, "EMPREGOS TOTAIS", "TOTAL JOBS", "EMPLOIS TOTAUX"), f"{eco['total_jobs']} {trilingue(plang, 'Postos', 'Jobs', 'Postes')}", f"{eco['direct_jobs']} Dir. + {eco['indirect_jobs']} Indir.")
            _card(ls9, 9.85, 1.25, 2.9, 1.55, trilingue(plang, "CONTRIBUIÇÃO FISCAL", "FISCAL CONTRIBUTION", "CONTRIBUTION FISCALE"), _compact(eco["fiscal_contribution_total"]), trilingue(plang, "Imposto Ind. + Seg. Social", "Corporate Tax + Soc. Sec.", "Impôt Sociétés + Séc. Soc."))
            f_vab = pack["formulas_walkthrough"][5]
            ls9_rows = [
                [trilingue(plang, "Valor Acrescentado Bruto (VAB)", "Gross Value Added (GVA)", "Valeur Ajoutée Brute (VAB)"), f_vab["substitution"]],
                [trilingue(plang, "CRP Soberano & Nominal/Real", "Sovereign CRP & Nominal/Real", "Prime Pays & Nominal/Réel"), pack["didactic_callouts"][2]["body"]],
                [trilingue(plang, "Nota Crítica", "Key Takeaway", "Point Clé"), f_vab["pedagogical_note"]],
            ]
            from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
            ppp_ctx_ac = extract_ppp_cba_context(
                indicators_summary=s,
                cash_flows=cf,
                assumptions=data.assumptions,
                sector=p.sector,
                promoter_type=getattr(p, "promoter_type", None),
            )
            if ppp_ctx_ac:
                eirr_ac = f"{ppp_ctx_ac['eirr']:.1f}%" if ppp_ctx_ac.get("eirr") is not None else "N/A"
                vfm_ac = f"{ppp_ctx_ac['vfm_savings_pct']:+.1f}%" if ppp_ctx_ac.get("vfm_savings_pct") is not None else "N/A"
                ls9_rows.append([
                    trilingue(plang, "CBA Económico-Social & PPP", "Economic CBA & PPP (AfDB)", "ACA Économique & PPP (BAD)"),
                    f"ENPV {_compact(ppp_ctx_ac.get('enpv') or 0)} · EIRR {eirr_ac} · BCR {float(ppp_ctx_ac.get('bcr') or 0):.2f}x · VfM {vfm_ac} · EPC {ppp_ctx_ac['construction_years']}{trilingue(plang, 'a', 'y', 'ans')}",
                ])
            _table(
                ls9, 0.55, 3.05, 12.22, 3.65,
                trilingue(plang, ["CONCEITO MACROECONÓMICO", "EVIDÊNCIA & INTERPRETAÇÃO EM AULA"], ["MACROECONOMIC CONCEPT", "EVIDENCE & CLASSROOM INTERPRETATION"], ["CONCEPT MACROÉCONOMIQUE", "ÉVIDENCE & INTERPRÉTATION"]),
                ls9_rows,
                [3.8, 8.42],
            )

            # Slide 10: Conceitos-Chave & Glossário Essencial
            ls10 = prs.slides.add_slide(blank)
            _header_footer(
                ls10, "10",
                trilingue(plang, "CONCEITOS-CHAVE & GLOSSÁRIO TÉCNICO BILINGUE (PT / EN)", "CORE CONCEPTS & BILINGUAL GLOSSARY (EN / PT)", "CONCEPTS CLÉS & GLOSSAIRE TECHNIQUE (FR / EN)"),
                trilingue(plang, "Vocabulário Obrigatório para Relatórios Corporativos e Comités Bancários", "Essential Finance & Bankability Vocabulary", "Vocabulaire Essentiel de Finance & Bancabilité"),
            )
            g_rows = [[g[0], g[1], g[2]] for g in pack["glossary"][:10]]
            _table(
                ls10, 0.55, 1.25, 12.22, 5.55,
                trilingue(plang, ["TERMO", "INGLÊS (FINANCE)", "DEFINIÇÃO DIDÁCTICA"], ["ACRONYM", "FINANCE TERM", "DIDACTIC DEFINITION"], ["SIGLE / TERME", "TERME FINANCIER", "DÉFINITION PÉDAGOGIQUE"]),
                g_rows, [2.2, 3.4, 6.62],
            )

            # Slide 11: Caso de Estudo — 6 Questões
            ls11 = prs.slides.add_slide(blank)
            _header_footer(
                ls11, "11",
                trilingue(plang, "CASO DE ESTUDO EM SALA — 6 QUESTÕES DE SEMINÁRIO / EXAME", "CLASSROOM CASE STUDY — 6 SEMINAR / EXAM QUESTIONS", "ÉTUDE DE CAS EN COURS — 6 QUESTIONS DE SÉMINAIRE / EXAMEN"),
                trilingue(plang, "Exercícios Aplicados Baseados nos Números Reais Deste Projecto", "Applied Questions Computed on Live Project Figures", "Exercices Appliqués sur les Chiffres Réels du Projet"),
            )
            q_rows = [[f"Q{q['num']}", q["question"], q["objective"]] for q in pack["case_study_questions"]]
            _table(
                ls11, 0.55, 1.25, 12.22, 5.55,
                trilingue(plang, ["#", "ENUNCIADO DA QUESTÃO", "OBJECTIVO PEDAGÓGICO"], ["#", "QUESTION PROMPT", "LEARNING OBJECTIVE"], ["#", "ÉNONCÉ DE LA QUESTION", "OBJECTIF PÉDAGOGIQUE"]),
                q_rows, [0.7, 7.82, 3.7],
            )

            # Slide 12: Gabarito do Docente / Bibliografia & QR Code
            ls12 = prs.slides.add_slide(blank)
            if include_guide:
                _header_footer(
                    ls12, "12",
                    trilingue(plang, "MÓDULO DO DOCENTE — GABARITO & BIBLIOGRAFIA + QR SHA-256", "INSTRUCTOR GUIDE — SOLUTION KEY & QR SHA-256", "MODULE ENSEIGNANT — CORRIGÉ & SCEAU QR SHA-256"),
                    trilingue(plang, "Respostas de Referência para Correcção em Aula e Verificação Oficial", "Model Solutions & Cryptographic Authentication", "Corrigés de Référence & Authentification Cryptographique"),
                )
                ans_rows = [[f"Q{q['num']}", q["teacher_answer"]] for q in pack["case_study_questions"]]
                _table(
                    ls12, 0.55, 1.25, 8.55, 5.5,
                    trilingue(plang, ["#", "SOLUÇÃO COMENTADA (DOCENTE)"], ["#", "INSTRUCTOR SOLUTION KEY"], ["#", "CORRIGÉ ENSEIGNANT"]),
                    ans_rows, [0.65, 7.9],
                )
            else:
                _header_footer(
                    ls12, "12",
                    trilingue(plang, "BIBLIOGRAFIA ACADÉMICA & CERTIFICAÇÃO DIGITAL SHA-256", "ACADEMIC BIBLIOGRAPHY & SHA-256 AUTHENTICATION", "BIBLIOGRAPHIE ACADÉMIQUE & AUTHENTIFICATION SHA-256"),
                    trilingue(plang, "Edição do Estudante (Gabarito Oculto) · Fontes Normativas & QR Code", "Student Workbook (Solutions Hidden) · Textbooks & QR Seal", "Cahier Étudiant (Corrigé Masqué) · Références & Code QR"),
                )
                bib_rows = [[b[0], b[1], b[2]] for b in pack["bibliography"]]
                _table(
                    ls12, 0.55, 1.25, 8.55, 5.5,
                    trilingue(plang, ["REF", "AUTOR / ENTIDADE", "OBRA / DIPLOMA"], ["REF", "AUTHOR / INSTITUTION", "WORK / STANDARD"], ["RÉF", "AUTEUR / INSTITUTION", "OUVRAGE / NORME"]),
                    bib_rows, [0.65, 3.1, 4.8],
                )

            qr_box_l = ls12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.35), Inches(1.25), Inches(3.42), Inches(5.5))
            qr_box_l.fill.solid()
            qr_box_l.fill.fore_color.rgb = c_white
            qr_box_l.line.color.rgb = c_border
            qtl = qr_box_l.text_frame
            qtl.word_wrap = True
            qpl = qtl.paragraphs[0]
            qpl.text = trilingue(plang, "VERIFICAÇÃO OFICIAL (QR)", "OFFICIAL VERIFICATION (QR)", "VÉRIFICATION OFFICIELLE (QR)")
            qpl.font.bold = True
            qpl.font.size = Pt(11)
            qpl.font.color.rgb = c_primary
            qpl.alignment = PP_ALIGN.CENTER
            if qr_image_b64:
                try:
                    raw_b64 = qr_image_b64.split(",")[-1] if "," in qr_image_b64 else qr_image_b64
                    ls12.shapes.add_picture(io.BytesIO(base64.b64decode(raw_b64)), Inches(9.86), Inches(2.0), width=Inches(2.4), height=Inches(2.4))
                except Exception:
                    pass
            qfoot = ls12.shapes.add_textbox(Inches(9.5), Inches(4.7), Inches(3.12), Inches(1.8))
            qfoot.text_frame.word_wrap = True
            qp2 = qfoot.text_frame.paragraphs[0]
            qp2.text = f"SHA-256: {(data.verification_hash or '')[:22]}...\n{verification_url}"
            qp2.font.size = Pt(9)
            qp2.font.color.rgb = c_muted
            qp2.alignment = PP_ALIGN.CENTER

            out_lecture = io.BytesIO()
            prs.save(out_lecture)
            return out_lecture.getvalue()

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
        if inst_info:
            sp_p = inst_info["spec"]
            sp_foc = _t(sp_p["focus_pt"], sp_p.get("focus_en") or sp_p["focus_pt"], sp_p.get("focus_fr"))
            bp.text = f"  {sp_p['short_name'].upper()} PITCH DECK  ·  {sp_foc.upper()} ({inst_info['institutional_score']:.1f}/100 · {inst_info['decision'].upper()})"
        else:
            bp.text = f"  {_t('PITCH DECK INVESTIDORES', 'INVESTOR PITCH DECK', 'PITCH DECK INVESTISSEURS')}  ·  VUIFF v1.0 ({vu_idx['overall_score']:.1f}/100 · {vu_idx['decision'].upper()})"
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
        tp2.text = f"{p.company_name or _t('Entidade Promotora', 'Project Sponsor')}  ·  {_t('Sector', 'Sector')}: {eco.get('sector_label') or eco['sector_label_pt']}"
        tp2.font.size = Pt(18)
        tp2.font.color.rgb = RGBColor(200, 230, 225)
        tp2.space_before = Pt(10)
        tp3 = ttf.add_paragraph()
        tp3.text = f"{p.company_province or c_name}, {c_name}  ·  {_t('Horizonte', 'Horizon')}: {horizon} {yr_u}  ·  IFC / {c_acc} / {cp['central_bank']}"
        tp3.font.size = Pt(13)
        tp3.font.color.rgb = RGBColor(180, 200, 215)
        tp3.space_before = Pt(8)

        cover_metrics = [
            (_t("INVESTIMENTO GLOBAL (I0)", "TOTAL INVESTMENT (I0)", "INVESTISSEMENT GLOBAL (I0)"), _compact(i0_val), f"CAPEX {_compact(capex_val)}"),
            (_t("VALOR ACTUAL LÍQUIDO (VAL)", "NET PRESENT VALUE (NPV)", "VALEUR ACTUELLE NETTE (VAN)"), _compact(vpl), f"WACC {_num(assump.get('discount_rate'), 12):.1f}%"),
            (_t("RENTABILIDADE (TIR FCFF)", "RETURN (FCFF IRR)", "RENTABILITÉ (TRI FCFF)"), tir_str, f"Payback {pb_str}"),
            (_t("VAB & PRONTIDÃO BANCÁVEL", "GVA & BANKABILITY SCORE", "VAB & SCORE DE BANCABILITÉ"), _compact(eco["vab_total"]), f"Score IFC {bank_score:.0f}/100"),
        ]
        for idx, (m_t, m_v, m_s) in enumerate(cover_metrics):
            _card(s1, 0.75 + idx * 3.02, 4.45, 2.85, 1.55, m_t, m_v, m_s, accent=c_accent if idx % 2 else c_sec)

        f1 = s1.shapes.add_textbox(Inches(0.75), Inches(6.55), Inches(11.8), Inches(0.5))
        f1p = f1.text_frame.paragraphs[0]
        f1p.text = f"{_t('Emissão', 'Issued', 'Émis le')}: {datetime.now().strftime('%d/%m/%Y')}  ·  {_t('Selo SHA-256', 'SHA-256 Seal', 'Sceau SHA-256')}: {(data.verification_hash or '')[:24]}...  ·  {verdict}"
        f1p.font.size = Pt(11)
        f1p.font.color.rgb = RGBColor(210, 225, 235)

        # ── SLIDE 2: SUMÁRIO EXECUTIVO & SCORE DE VIABILIDADE ────────────
        s2 = prs.slides.add_slide(blank)
        _header_footer(
            s2, "02",
            _t("SUMÁRIO EXECUTIVO & PAINEL DE VIABILIDADE", "EXECUTIVE SUMMARY & FEASIBILITY SCORECARD", "RÉSUMÉ EXÉCUTIF & TABLEAU DE BORD DE FAISABILITÉ"),
            _t("Síntese de Decisão Bancária (FCFF / WACC), DSCR e Prontidão Bancável 0–100", "Banking Decision Synthesis (FCFF / WACC), DSCR & Bankability Readiness 0–100", "Synthèse Décisionnelle Bancaire (FCFF / CMPC), DSCR & Préparation Bancable 0–100"),
        )
        tier_lbl = (
            b_idx.get("tier_fr")
            if (lang == "fr" and b_idx.get("tier_fr"))
            else _t(b_idx.get("tier_pt") or verdict, b_idx.get("tier_en") or b_idx.get("tier_pt") or verdict)
        )
        kpis_s2 = [
            (_t("VALOR ACTUAL LÍQUIDO", "NET PRESENT VALUE (NPV)", "VALEUR ACTUELLE NETTE (VAN)"), _compact(vpl), _t("Criação líquida acima do WACC", "Net value creation above WACC", "Création nette de valeur au-delà du CMPC")),
            (_t("TIR UNLEVERED (FCFF)", "UNLEVERED IRR (FCFF)", "TRI NON ENDETTÉ (FCFF)"), tir_str, _t("Retorno anual composto", "Compound annual return", "Rendement annuel composé")),
            (_t("PAYBACK DESCONTADO", "DISCOUNTED PAYBACK", "PAYBACK ACTUALISÉ"), pb_str, _t(f"Horizonte de {horizon} anos", f"{horizon}-year horizon", f"Horizon de {horizon} ans")),
            (_t("COBERTURA DSCR MÍN.", "MIN. DSCR COVERAGE", "COUVERTURE DSCR MIN."), dscr_str, _t("Meta IFC > 1.25x / Min. 1.20x", "IFC Target > 1.25x / Min. 1.20x", "Cible IFC > 1,25x / Min. 1,20x")),
            (_t("ÍNDICE LUCRATIVIDADE", "PROFITABILITY INDEX (PI)", "INDICE DE PROFITABILITÉ (IP)"), f"{il_val:.2f}x", _t("Benefício actualizado / I0", "PV of cash flows / I0", "VA des flux / I0")),
            (_t("SCORE BANCÁVEL (A–F)", "BANKABILITY SCORE (A–F)", "SCORE DE BANCABILITÉ (A–F)"), f"{bank_score:.1f}/100", tier_lbl),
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
        tp.text = f"{_t('PARECER CONCLUSIVO', 'EXECUTIVE OPINION', 'AVIS TECHNIQUE CONCLUSIF')}: {verdict}"
        tp.font.bold = True
        tp.font.size = Pt(13)
        tp.font.color.rgb = c_accent
        tp_b = ttf2.add_paragraph()
        cum_eb_s2 = _money(sum(_num(cf.get("ebitda")[i]) for i in op_idx) if cf.get("ebitda") else 0.0)
        tp_b.text = _t(
            f"O projecto «{p.name}» requer I0 de {_money(i0_val)} e projecta EBITDA acumulado de {cum_eb_s2} "
            f"em {horizon} anos. Gera {eco['total_jobs']} empregos totais ({eco['direct_jobs']} directos + {eco['indirect_jobs']} indirectos) "
            f"e VAB nacional de {_compact(eco['vab_total'])}.",
            f"«{p.name}» requires I0 of {_money(i0_val)} and projects cumulative EBITDA of {cum_eb_s2} "
            f"over {horizon} years. It creates {eco['total_jobs']} total jobs ({eco['direct_jobs']} direct + {eco['indirect_jobs']} indirect) "
            f"and national GVA of {_compact(eco['vab_total'])}.",
            f"Le projet « {p.name} » requiert un investissement I0 de {_money(i0_val)} et projette un EBITDA cumulé de {cum_eb_s2} "
            f"sur {horizon} ans. Il génère {eco['total_jobs']} emplois totaux ({eco['direct_jobs']} directs + {eco['indirect_jobs']} indirects) "
            f"et une valeur ajoutée nationale de {_compact(eco['vab_total'])}.",
        )
        tp_b.font.size = Pt(11.5)
        tp_b.font.color.rgb = c_dark
        tp_b.space_before = Pt(6)

        # ── SLIDE 3: MERCADO & VIABILIDADE COMERCIAL ─────────────────────
        s3 = prs.slides.add_slide(blank)
        _header_footer(
            s3, "03",
            _t("OPORTUNIDADE DE MERCADO & ESTRATÉGIA COMERCIAL", "MARKET OPPORTUNITY & COMMERCIAL STRATEGY"),
            _t("Dimensionamento TAM / SAM / SOM, CAGR e Proposta de Valor Competitiva", "TAM / SAM / SOM Market Sizing, CAGR & Competitive Value Proposition"),
        )
        comm = diag.get("commercial") or {}
        _card(s3, 0.55, 1.25, 2.9, 1.6, _t("TAM (MERCADO TOTAL)", "TAM (TOTAL MARKET)"), _aoa_compact(comm.get("tam_aoa")), _t("Procura total endereçável", "Total addressable demand"))
        _card(s3, 3.65, 1.25, 2.9, 1.6, _t("SAM (SERVÍVEL)", "SAM (SERVICEABLE)"), _aoa_compact(comm.get("sam_aoa")), f"{_t('Segmento geográfico', 'Geographic focus')}: {c_name}")
        _card(s3, 6.75, 1.25, 2.9, 1.6, _t("SOM (OBJECTIVO)", "SOM (TARGET SHARE)"), _aoa_compact(comm.get("som_aoa")), f"{_t('Quota alvo', 'Target share')}: {_num(comm.get('market_share_pct')):.2f}%")
        _card(s3, 9.85, 1.25, 2.9, 1.6, _t("CAGR DO MERCADO", "MARKET CAGR"), f"{_num(comm.get('cagr_pct')):.1f}%/{_t('ano', 'yr')}", f"{_t('LTV Cliente', 'Client LTV')}: {_aoa_compact(comm.get('client_ltv_aoa'))}")

        mkt_rows = [
            [_t("Compradores Alvo", "Target Buyers"), str(comm.get("target_buyers") or _t("Distribuidores regionais e clientes institucionais B2B/B2C", "Regional distributors & B2B/B2C institutional off-takers")), f"{int(_num(comm.get('buyers_count'), 1200)):,} {_t('clientes potenciais', 'target customers')}"],
            [_t("Frequência & Ticket Médio", "Purchase Freq. & Ticket"), f"Ticket: {_aoa_compact(comm.get('avg_ticket_aoa'))} · Freq.: {_num(comm.get('purchase_frequency_annual'), 12):.0f}x/{_t('ano', 'yr')}", f"{_t('Retenção média', 'Avg. retention')}: {_num(comm.get('customer_lifetime_years'), 3):.1f} {yr_u.lower()}"],
            [_t("Risco de Substitutos", "Substitute Threat"), _t("Importados expostos a câmbio/frete", "Imports exposed to FX & freight") if comm.get("has_substitutes") else _t("Baixa concorrência", "Low competition"), str(comm.get("substitutes_note") or _t("Vantagem de fornecimento local", "Local supply cost advantage"))[:70]],
            [_t(f"Enquadramento {c_name}", f"{c_name} Policy Fit"), _t(f"Elegível a fomento ({c_strat[:34]})", f"Aligned with {c_strat[:34]}"), f"{cp['central_bank']} & {cp['investment_agency']}"],
        ]
        _table(s3, 0.55, 3.15, 12.22, 3.6, [_t("DIMENSÃO COMERCIAL", "COMMERCIAL DIMENSION"), _t("CARACTERIZAÇÃO NO PROJECTO", "PROJECT PROFILE"), _t("MÉTRICA / VANTAGEM COMPETITIVA", "METRIC / COMPETITIVE EDGE")], mkt_rows, [3.0, 5.4, 3.82])

        # ── SLIDE 4: AMBIENTE ECONÓMICO ──
        s4 = prs.slides.add_slide(blank)
        _header_footer(
            s4, "04",
            _t("AMBIENTE ECONÓMICO (INTERNACIONAL · MUNDIAL · NACIONAL)", "ECONOMIC ENVIRONMENT (GLOBAL · SECTOR · NATIONAL)"),
            _t(f"Enquadramento Macroeconómico Contextualizado ao Produto: {eco['product_focus']}", f"Macroeconomic Context Tailored to Product: {eco['product_focus']}"),
        )
        ine_ctx = getattr(data, "ine_import_context", None) or {}
        ine_cat = ine_ctx.get("primary_category") if isinstance(ine_ctx, dict) else None
        national_eco_text = (
            eco["national_economy_pt"]
            if (getattr(p, "country", "AO") or "AO").upper() == "AO"
            else f"{c_name} ({cp['investment_agency']}): {c_strat}. {cp['gdp']} · {cp['inflation']} · {cp['fx_env']}."
        )
        if isinstance(ine_cat, dict):
            ine_nm = (
                ine_cat.get("name_fr")
                if (lang == "fr" and ine_cat.get("name_fr"))
                else _t(ine_cat.get("name_pt") or "", ine_cat.get("name_en") or ine_cat.get("name_pt") or "")
            )
            national_eco_text += (
                f"\n\nRadar {cp['stats_agency']} ({ine_cat.get('latest_period', '')}): "
                f"{ine_nm} ({float(ine_cat.get('ics_pct', 0)):.1f}% {_t('das importações', 'import share')}, "
                f"+{float(ine_cat.get('yoy_growth_pct', 0)):.1f}% YoY, IMI {float(ine_cat.get('imi_pct', 0)):.1f}%)."
            )
        eco_cards = [
            (_t("ECONOMIA INTERNACIONAL", "GLOBAL ECONOMY"), _t("Macro & Capital DFI", "Macro & DFI Capital"), eco["international_economy_pt"], c_primary),
            (_t("PRODUTO MUNDIAL", "WORLD SECTOR MARKET"), eco["product_focus"][:28], eco["world_product_pt"], c_sec),
            (f"{_t('ECONOMIA NACIONAL', 'NATIONAL ECONOMY')} ({c_name.upper()})", f"{cp['investment_agency']} · SADC", national_eco_text, c_accent),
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
        _header_footer(
            s5, "05",
            _t("LOCALIZAÇÃO ESTRATÉGICA & ARQUITECTURA TÉCNICA", "STRATEGIC LOCATION & TECHNICAL ARCHITECTURE"),
            _t("Infraestruturas, Capacidade Produtiva e Fluxo Operacional de Engenharia", "Utilities, Installed Capacity & Engineering Operating Flow"),
        )
        tech = diag.get("technical") or {}
        oper = diag.get("operational") or {}
        _card(s5, 0.55, 1.25, 2.9, 1.55, _t("LOCALIZAÇÃO ACTIVA", "PROJECT LOCATION"), f"{p.company_province or c_name}", f"{_t('Município', 'City')}: {p.company_municipality or _t('Sede', 'HQ')} · Dist. {_num(tech.get('distance_to_market_km')):.0f} km")
        _card(s5, 3.65, 1.25, 2.9, 1.55, _t("PRONTIDÃO INFRA", "INFRA READINESS"), f"{_num(tech.get('infra_readiness_pct'), 100):.0f}%", _t("Energia, Água & Acessos", "Power, Water & Road Access"))
        _card(s5, 6.75, 1.25, 2.9, 1.55, _t("CAPACIDADE UTILIZADA", "CAPACITY UTILIZATION"), f"{_num(tech.get('utilization_pct'), 70):.1f}%", f"{_t('Instalada', 'Installed')}: {_num(tech.get('installed_capacity')):,.0f}/{_t('ano', 'yr')}")
        _card(s5, 9.85, 1.25, 2.9, 1.55, _t("EQUIPA & PRODUTIVIDADE", "WORKFORCE & OUTPUT"), f"{int(_num(oper.get('workers_count'), 12))} {_t('Colabs.', 'Staff')}", f"{_t('Output/Trab.', 'Output/Worker')}: {_num(oper.get('productivity_per_worker')):,.0f}")

        stages = [
            (_t("1. INSUMOS & CAPEX", "1. INPUTS & CAPEX"), _t("Fornecimento Local + Equipamentos", "Domestic + Equipment CAPEX"), _t("Controlo de origem e facturas pró-forma", "Origin tracking & vendor quotes")),
            (_t("2. UNIDADE CORE", "2. CORE OPERATIONS"), _t(f"Operação a {_num(tech.get('utilization_pct'), 70):.0f}% da capacidade", f"Operating at {_num(tech.get('utilization_pct'), 70):.0f}% capacity"), f"{int(_num(oper.get('workers_count'), 12))} {_t('trabalhadores', 'employees')} ({c_labor[:18]})"),
            (_t("3. QUALIDADE & HSE", "3. QUALITY & HSE"), f"IFC · {c_acc}", f"Lead Time: {_num(oper.get('lead_time_days'), 5):.1f} {_t('dias', 'days')} · {_t('Efic.', 'Eff.')} {_num(oper.get('operational_efficiency_pct'), 85):.0f}%"),
            (_t("4. MERCADO & SUBST.", "4. MARKET & SADC"), _t("Escoamento Nacional / SADC", "Domestic / SADC Off-take"), _t("Substituição de importações e receitas", "Import substitution & FX retention")),
        ]
        for idx, (st_t, st_m, st_b) in enumerate(stages):
            _card(s5, 0.55 + idx * 3.1, 3.25, 2.92, 3.35, st_t, st_m, st_b, accent=c_primary if idx % 2 == 0 else c_accent)

        # ── SLIDE 6: CRONOGRAMA DE IMPLEMENTAÇÃO ─────────────────────────
        s6 = prs.slides.add_slide(blank)
        _header_footer(
            s6, "06",
            _t("CRONOGRAMA VISUAL DE IMPLEMENTAÇÃO (M1–M24+)", "IMPLEMENTATION SCHEDULE (M1–M24+)"),
            _t("Fases de Licenciamento, Obras, CAPEX, Montagem e Arranque Operacional", "Permitting, Civil Works, CAPEX Procurement, Commissioning & Launch"),
        )
        gantt_rows = [
            [_t(f"Fase 1: Licenciamento, {cp['investment_agency']} & Fecho Bancário", f"Phase 1: Licensing, {cp['investment_agency']} & Financial Close"), _t("Meses 1 a 4", "Months 1–4"), _t("100% Marcos Legais", "100% Permits"), _t("Contrato de financiamento e licenças", "Credit facility & regulatory approvals")],
            [_t("Fase 2: Obras Civis & Adequação Infraestrutural", "Phase 2: Civil Works & Site Infrastructure"), _t("Meses 3 a 9", "Months 3–9"), _t("Engenharia Civil", "Civil Engineering"), _t("Energia, água, acessos e armazéns", "Power, water tie-ins, roads & plant")],
            [_t("Fase 3: Aquisição & Importação de Equipamentos", "Phase 3: Equipment Procurement & Logistics"), _t("Meses 4 a 11", "Months 4–11"), _t("Execução CAPEX", "CAPEX Delivery"), _t("Desalfandegamento e recepção técnica", "Customs clearance & OEM inspection")],
            [_t("Fase 4: Montagem, Testes, RH & Treinamento", "Phase 4: Installation, Staffing & Commissioning"), _t("Meses 9 a 14", "Months 9–14"), _t("Comissionamento", "Commissioning"), _t("Contratação formal e certificação HSE", "Formal hiring & HSE certification")],
            [_t("Fase 5: Operação Comercial Plena & Serviço Dívida", "Phase 5: Full Commercial Operations & Debt Service"), _t(f"M12 a Ano {horizon}", f"M12 to Year {horizon}"), _t(f"Carência {int(_num(assump.get('grace_years'), 1))} ano(s)", f"Grace {int(_num(assump.get('grace_years'), 1))} yr(s)"), _t("Facturação recorrente e CFADS", "Recurring revenue & CFADS generation")],
        ]
        _table(s6, 0.55, 1.35, 12.22, 5.2, [_t("ETAPA DO CRONOGRAMA", "SCHEDULE PHASE"), _t("JANELA TEMPORAL", "TIMEFRAME"), _t("MARCO CRÍTICO", "MILESTONE"), _t("ENTREGÁVEL DE CONTROLO", "KEY DELIVERABLE")], gantt_rows, [4.2, 2.0, 2.2, 3.82])

        # ── SLIDE 7: INVESTIMENTO GLOBAL (I0) & FINANCIAMENTO ────────────
        s7 = prs.slides.add_slide(blank)
        _header_footer(
            s7, "07",
            _t("PLANO DE INVESTIMENTO (I0 = CAPEX + NFM0) & FINANCIAMENTO", "INVESTMENT PLAN (I0 = CAPEX + NWC0) & FINANCING"),
            _t("Aplicações de Capital, Estrutura de Financiamento e Custo de Capital", "Capital Uses, Debt/Equity Structure & Cost of Capital"),
        )
        debt_val = _num(eq["debt_initial"])
        eq_val = _num(eq["equity_invested"])
        inv_rows = [
            [_t("CAPEX (Imobilizações & Activos Produtivos)", "CAPEX (Fixed Assets & Equipment)"), _money(capex_val), f"{(capex_val / i0_val * 100.0 if i0_val else 0):.1f}%", _t("Base física instalada (100%)", "Installed physical asset base (100%)")],
            [_t("NFM0 (Capital Circulante / Fundo de Maneio Inicial)", "NWC0 (Initial Permanent Working Capital)"), _money(nfm0_val), f"{(nfm0_val / i0_val * 100.0 if i0_val else 0):.1f}%", _t("Reserva operacional de arranque", "Start-up operating cash buffer")],
            [_t("INVESTIMENTO GLOBAL UNIFICADO (I0)", "UNIFIED INITIAL INVESTMENT (I0)"), _money(i0_val), "100.0%", _t("Single Source of Truth Ano 0", "Single Source of Truth Year 0")],
            [_t("(-) Financiamento Bancário / Terceiros", "(-) Senior Bank Debt / DFIs"), _money(debt_val), f"{(debt_val / i0_val * 100.0 if i0_val else 0):.1f}%", f"{str(assump.get('amortization_system') or 'PRICE').upper()} · {_num(assump.get('interest_rate'), 15):.1f}%/{_t('ano', 'yr')}"],
            [_t("(-) Capitais Próprios (Promotor / Sócios)", "(-) Shareholders' Equity (Sponsors)"), _money(eq_val), f"{(eq_val / i0_val * 100.0 if i0_val else 0):.1f}%", _t("Realização directa sem encargos", "Direct upfront equity injection")],
        ]
        _table(s7, 0.55, 1.3, 12.22, 5.3, [_t("RUBRICA DE INVESTIMENTO & ORIGEM DE FUNDOS", "INVESTMENT ITEM & FUNDING SOURCE"), f"{_t('MONTANTE', 'AMOUNT')} ({currency})", _t("PESO (%)", "SHARE (%)"), _t("NOTAS TÉCNICAS", "TECHNICAL NOTES")], inv_rows, [4.8, 2.8, 1.4, 3.22])

        # ── SLIDE 8: PROJECÇÕES FINANCEIRAS (DRE + GRÁFICO NATIVO) ───────
        s8 = prs.slides.add_slide(blank)
        _header_footer(
            s8, "08",
            _t(f"PROJECÇÕES FINANCEIRAS & DESEMPENHO ({horizon} ANOS)", f"FINANCIAL FORECAST & PERFORMANCE ({horizon} YEARS)"),
            _t("Evolução de Receitas, OPEX, EBITDA e Fluxo Operacional Livre (FCFF)", "Revenue, OPEX, EBITDA & Unlevered Free Cash Flow (FCFF) Trajectory"),
        )
        chart_data = CategoryChartData()
        chart_data.categories = [f"{_t('Ano', 'Year')} {y}" for y in op_years]
        chart_data.add_series(_t("Receitas", "Revenue"), [round(_num(cf.get("revenue")[i]) * fx, 2) for i in op_idx] if cf.get("revenue") else [0.0] * len(op_idx))
        chart_data.add_series("OPEX", [round(_num(cf.get("opex")[i]) * fx, 2) for i in op_idx] if cf.get("opex") else [0.0] * len(op_idx))
        chart_data.add_series("EBITDA", [round(_num(cf.get("ebitda")[i]) * fx, 2) for i in op_idx] if cf.get("ebitda") else [0.0] * len(op_idx))
        chart_frame = s8.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.55), Inches(1.25), Inches(6.6), Inches(5.55), chart_data)
        ch = chart_frame.chart
        ch.has_legend = True
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM

        revs_op = [_num(cf.get("revenue")[i]) for i in op_idx] if cf.get("revenue") else [0.0] * len(op_idx)
        ebits_op = [_num(cf.get("ebitda")[i]) for i in op_idx] if cf.get("ebitda") else [0.0] * len(op_idx)
        nets_op = [_num(cf.get("net_income")[i]) for i in op_idx] if cf.get("net_income") else [0.0] * len(op_idx)
        fcff_src = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf")
        fcff_op = [_num(fcff_src[i]) for i in op_idx] if fcff_src else [0.0] * len(op_idx)
        fin_sum_rows = [
            [_t("Receitas Brutas (Ano 1 / Último)", "Gross Revenue (Yr 1 / Final Yr)"), f"{_compact(revs_op[0])} / {_compact(revs_op[-1])}"],
            [_t("Receitas Acumuladas", "Cumulative Revenue"), _compact(sum(revs_op))],
            [_t("EBITDA Acumulado", "Cumulative EBITDA"), _compact(sum(ebits_op))],
            [_t("Margem EBITDA Média", "Average EBITDA Margin"), f"{(sum(ebits_op) / sum(revs_op) * 100.0 if sum(revs_op) else 0):.1f}%"],
            [_t("Resultado Líquido Acumulado", "Cumulative Net Income"), _compact(sum(nets_op))],
            [_t("FCFF Operacional Acumulado", "Cumulative Operating FCFF"), _compact(sum(fcff_op))],
            [_t("DSCR Mínimo", "Minimum DSCR"), dscr_str],
        ]
        _table(s8, 7.35, 1.25, 5.42, 5.55, [_t("INDICADOR ACUMULADO / SÍNTESE", "CUMULATIVE METRIC / SUMMARY"), f"{_t('VALOR', 'VALUE')} ({currency})"], fin_sum_rows, [3.1, 2.32])

        # ── SLIDE 8B: MODELO OPERACIONAL GRANULAR (RECEITAS & 4 BLOCOS DE CUSTO) ──
        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        op_mod = build_operational_model_summary(
            sector=p.sector,
            country=getattr(p, "country", "AO") or "AO",
            currency=currency,
            language=lang,
            assumptions=assump,
            cost_items=data.cost_items,
            cash_flows=cf,
        )
        has_custom_taxonomy = bool(assump.get("revenue_streams") or assump.get("opex_breakdown"))
        if has_custom_taxonomy and op_mod and (op_mod.get("revenue_streams") or op_mod.get("cost_groups")):
            s8b = prs.slides.add_slide(blank)
            _header_footer(
                s8b, "08B",
                _t("MODELO OPERACIONAL: FONTES DE RECEITA & ESTRUTURA DE CUSTOS", "OPERATIONAL MODEL: REVENUE STREAMS & COST BLOCKS"),
                _t("Taxonomia Sectorial Granular (Receitas + Custos Tecnológicos, Regulatórios, Comerciais & Operacionais)", "Granular Sector Taxonomy (Revenue Drivers + Tech, Regulatory, Commercial & Operating Cost Blocks)"),
            )
            rev_rows_p = [
                [
                    str(st.get("label") or st.get("code") or "—"),
                    f"{_num(st.get('share_pct')):.1f}%",
                    _compact(st.get("annual_amount_base") or 0.0),
                ]
                for st in (op_mod.get("revenue_streams") or [])[:7]
            ]
            cost_rows_p = [
                [
                    str(grp.get("label") or grp.get("code") or "—"),
                    f"{_num(grp.get('share_pct')):.1f}%",
                    _compact(grp.get("annual_amount_base") or 0.0),
                ]
                for grp in (op_mod.get("cost_groups") or [])[:7]
            ]
            if rev_rows_p:
                _table(s8b, 0.55, 1.25, 5.95, 5.55, [_t("FONTE DE RECEITA", "REVENUE STREAM"), _t("PESO", "SHARE"), f"{_t('ANO 1', 'YEAR 1')} ({currency})"], rev_rows_p, [3.2, 1.0, 1.75])
            if cost_rows_p:
                _table(s8b, 6.80, 1.25, 5.95, 5.55, [_t("BLOCO / TIPO DE CUSTO", "COST BLOCK / GROUP"), _t("PESO", "SHARE"), f"{_t('ANO 1', 'YEAR 1')} ({currency})"], cost_rows_p, [3.2, 1.0, 1.75])

        # ── SLIDE 8C: EXPANSÃO EMPRESARIAL (BROWNFIELD) QUANDO APLICÁVEL ──
        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=cf,
            indicators_summary=s,
            assumptions=assump,
            exchange_rate=1.0,
            language=lang,
        )
        if exp_ctx:
            s8c = prs.slides.add_slide(blank)
            _header_footer(
                s8c, "08C",
                _t("EXPANSÃO EMPRESARIAL (BROWNFIELD) & VIABILIDADE INCREMENTAL", "BROWNFIELD EXPANSION & INCREMENTAL APPRAISAL"),
                _t("Activos Pré-Existentes, Fluxos Com vs Sem Projecto & DSCR Consolidado", "Pre-Existing Balance, With-vs-Without Revenue Uplift & Consolidated DSCR"),
            )
            _card(s8c, 0.55, 1.25, 2.9, 1.55, _t("ACTIVOS EXISTENTES", "EXISTING ASSETS"), _compact(exp_ctx["existing_assets"]), _t("Balanço Inicial", "Opening Balance"))
            _card(s8c, 3.65, 1.25, 2.9, 1.55, _t("INCREMENTO ANO 1", "YEAR 1 UPLIFT"), f"+{_compact(exp_ctx['incremental_rev_y1'])}", _t("Com vs Sem Projecto", "With vs Without"))
            _card(s8c, 6.75, 1.25, 2.9, 1.55, _t("VAL INCREMENTAL", "INCREMENTAL NPV"), _compact(exp_ctx["incremental_npv"]) if exp_ctx.get("incremental_npv") is not None else "—", f"TIR: {exp_ctx.get('incremental_irr') or '—'}%")
            _card(s8c, 9.85, 1.25, 2.9, 1.55, _t("DSCR CONSOLIDADO", "CONSOLIDATED DSCR"), f"{exp_ctx['consolidated_min_dscr']:.2f}x" if exp_ctx.get("consolidated_min_dscr") is not None else "—", _t("Dívida Antiga + Nova", "Old + New Debt"))
            exp_tbl_rows = [[lbl, _compact(val), note] for lbl, val, note in exp_ctx["summary_rows"]]
            _table(s8c, 0.55, 3.05, 12.22, 3.7, [_t("RUBRICA BROWNFIELD", "BROWNFIELD METRIC"), f"{_t('VALOR', 'AMOUNT')} ({currency})", _t("OBSERVAÇÃO TÉCNICA", "NOTE")], exp_tbl_rows, [4.6, 2.8, 4.82])

        # ── SLIDE 9: VAB, IMPACTO SOCIAL & SUBSTITUIÇÃO DE IMPORTAÇÕES ──
        s9 = prs.slides.add_slide(blank)
        _header_footer(
            s9, "09",
            _t("VAB, IMPACTO ECONÓMICO-SOCIAL & SUBSTITUIÇÃO DE IMPORTAÇÕES", "GVA, SOCIO-ECONOMIC IMPACT & IMPORT SUBSTITUTION"),
            _t("Criação de Riqueza Nacional, Emprego Formal e Poupança de Divisas", "Domestic Value Creation, Formal Jobs & Foreign Exchange Savings"),
        )
        _card(s9, 0.55, 1.25, 2.9, 1.55, _t("VAB ACUMULADO", "CUMULATIVE GVA"), _compact(eco["vab_total"]), f"{eco['vab_over_rev_pct']:.1f}% {_t('das receitas', 'of rev.')} · {eco['vab_over_i0']:.2f}x I0")
        _card(s9, 3.65, 1.25, 2.9, 1.55, _t("EMPREGOS TOTAIS", "TOTAL JOBS"), f"{eco['total_jobs']} {_t('Postos', 'Jobs')}", f"{eco['direct_jobs']} Dir. + {eco['indirect_jobs']} Indir. ({eco['jobs_multiplier']:.1f}x)")
        _card(s9, 6.75, 1.25, 2.9, 1.55, _t("CONTRIBUIÇÃO FISCAL", "FISCAL TAX IMPACT"), _compact(eco["fiscal_contribution_total"]), _t("Imposto + Seg. Social", "Corporate Tax + Soc. Sec."))
        _card(s9, 9.85, 1.25, 2.9, 1.55, _t("POUPANÇA DIVISAS (FX)", "NET FX SAVINGS"), _compact(eco["net_fx_savings"]), f"{_t('Retenção líquida', 'Net retention')} {eco['fx_savings_pct']:.1f}%")

        from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
        ppp_ctx = extract_ppp_cba_context(
            indicators_summary=s,
            cash_flows=cf,
            assumptions=data.assumptions,
            sector=p.sector,
            promoter_type=getattr(p, "promoter_type", None),
        )
        cd9 = CategoryChartData()
        cd9.categories = [_t("VAB Gerado", "Gross Value Added"), _t("Poupança Divisas", "FX Savings"), _t("Contribuição Fiscal", "Fiscal Tax"), _t("Massa Salarial", "Total Payroll")]
        cd9.add_series(
            f"{_t('Impacto', 'Impact')} ({currency})",
            [
                round(_num(eco["vab_total"]) * fx, 2),
                round(_num(eco["net_fx_savings"]) * fx, 2),
                round(_num(eco["fiscal_contribution_total"]) * fx, 2),
                round(_num(eco["payroll_total"]) * fx, 2),
            ],
        )
        ch9_h = 3.05 if ppp_ctx else 3.85
        ch9_shape = s9.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.55), Inches(3.0), Inches(12.22), Inches(ch9_h), cd9)
        ch9_shape.chart.has_legend = False
        if ppp_ctx:
            eirr_s9 = f"{ppp_ctx['eirr']:.1f}%" if ppp_ctx.get("eirr") is not None else "N/A"
            vfm_s9 = f"{ppp_ctx['vfm_savings_pct']:+.1f}% vs PSC" if ppp_ctx.get("vfm_savings_pct") is not None else "N/A"
            _table(
                s9,
                0.55,
                6.15,
                12.22,
                0.82,
                [_t("ENPV (VAL SOCIAL 10%)", "ENPV (10% SOCIAL RATE)"), _t("EIRR (TIR ECON.)", "EIRR (ECON. IRR)"), _t("RÁCIO BCR", "BCR RATIO"), "VfM vs PSC", _t("SUBVENÇÃO VGF / EPC", "VGF GRANT / EPC")],
                [[
                    _compact(ppp_ctx.get("enpv") or 0.0),
                    eirr_s9,
                    f"{float(ppp_ctx.get('bcr') or 0.0):.2f}x",
                    vfm_s9,
                    f"{_compact(ppp_ctx['vgf_grant_amount'])} · {int(ppp_ctx['construction_years'])}{_t('a', 'y')}",
                ]],
                [2.6, 2.1, 1.8, 2.3, 3.42],
            )

        # ── SLIDE 10: EQUITY VALUATION, MOIC, CAP TABLE & EXIT (FUNDOS) ──
        s10 = prs.slides.add_slide(blank)
        _header_footer(
            s10, "10",
            _t("AVALIAÇÃO PARA FUNDOS (EQUITY VALUATION · MOIC · EXIT)", "INVESTMENT FUNDS VALUATION (DCF · MOIC · EXIT)"),
            _t("Enterprise Value (DCF & EV/EBITDA), Retorno do Accionista, Cap Table e Saída", "Enterprise Value (DCF & EV/EBITDA), Equity IRR, Cap Table & Exit"),
        )
        irr_eq_str = f"{_num(eq['irr_equity_with_exit_pct']):.1f}%" if eq.get("irr_equity_with_exit_pct") is not None else tir_str
        _card(s10, 0.55, 1.25, 2.9, 1.5, "EV (DCF FCFF)", _compact(eq["dcf_enterprise_value"]), f"Equity Value DCF: {_compact(eq['dcf_equity_value'])}")
        _card(s10, 3.65, 1.25, 2.9, 1.5, _t("EV SAÍDA (5.0x EBITDA)", "EXIT EV (5.0x EBITDA)"), _compact(eq["base_ev_5x"]), f"{_t('EBITDA Estabilizado', 'Steady EBITDA')}: {_compact(eq['ebitda_final'])}")
        _card(s10, 6.75, 1.25, 2.9, 1.5, "MOIC BASE (5.0x)", f"{eq['base_moic_5x']:.2f}x", _t("Sobre Capital Próprio I0", "On Paid-in Equity I0"))
        _card(s10, 9.85, 1.25, 2.9, 1.5, _t("TIR ACCIONISTA (C/ EXIT)", "EQUITY IRR (WITH EXIT)"), irr_eq_str, f"{_t('FCFE Operac.', 'Operating FCFE')}: {_compact(eq['fcfe_total_operational'])}")

        mult_rows = [
            [
                f"{m['multiple']:.1f}x EV/EBITDA",
                _compact(m["enterprise_value"]),
                _compact(m["equity_value_exit"]),
                f"{m['moic']:.2f}x",
                f"{m['avg_annual_return_pct']:.1f}%/{_t('ano', 'yr')}",
            ]
            for m in eq["multiples_table"]
        ]
        _table(s10, 0.55, 2.95, 6.5, 3.85, [_t("MÚLTIPLO", "MULTIPLE"), _t("EV SAÍDA", "EXIT EV"), "EQUITY EXIT", "MOIC", _t("RETORNO/ANO", "RETURN/YR")], mult_rows, [1.3, 1.55, 1.55, 0.9, 1.2])

        exit_rows = [[ex["strategy"], ex["target_year"], ex["estimated_moic"]] for ex in eq["exit_options"]]
        _table(s10, 7.25, 2.95, 5.52, 3.85, [_t("ESTRATÉGIA DE SAÍDA (EXIT)", "EXIT STRATEGY"), _t("HORIZONTE", "HORIZON"), _t("MOIC ESTIMADO", "EST. MOIC")], exit_rows, [2.7, 1.15, 1.67])

        # ── SLIDE 11: RISCO (MONTE CARLO) & ÍNDICE VUIFF v1.0 ─────────
        s11 = prs.slides.add_slide(blank)
        _header_footer(
            s11, "11",
            _t("ANÁLISE DE RISCO, CENÁRIO STRESS & ÍNDICE VUIFF v1.0", "RISK ANALYSIS, STRESS TESTING & VUIFF v1.0 INDEX"),
            _t("Monte Carlo, Bancabilidade (MIRR/LLCR/ICR) e Score nos 8 Pilares VUIFF (0–100)", "Monte Carlo, Bankability (MIRR/LLCR/ICR) & 8-Pillar VUIFF Score (0–100)"),
        )
        mc = data.monte_carlo or {}
        mc_res = mc.get("results") or {} if isinstance(mc, dict) else {}
        prob_raw = mc_res.get("probability_npv_positive") or mc_res.get("probability_viable") or 0.0
        prob_pct = float(prob_raw) * 100.0 if float(prob_raw) <= 1.0 else float(prob_raw)

        mirr_s = f"{vu_inv['mirr']:.1f}%" if vu_inv.get("mirr") is not None else "N/A"
        llcr_s = f"{vu_bnk['llcr']:.2f}x" if vu_bnk.get("llcr") is not None else "N/A"
        _card(s11, 0.55, 1.25, 3.9, 1.55, _t("MONTE CARLO P(VPL > 0)", "MONTE CARLO P(NPV > 0)"), f"{prob_pct:.1f}%" if mc_res else f"{vuiff['monte_carlo_summary']['prob_npv_positive_pct']:.1f}%", f"{int(mc.get('iterations') or 0):,} {_t('cenários simulados', 'simulated trials')}")
        _card(s11, 4.7, 1.25, 3.9, 1.55, _t("BANCABILIDADE (MIRR / LLCR)", "BANKABILITY (MIRR / LLCR)"), f"{mirr_s} / {llcr_s}", f"{_t('DSCR Mín', 'Min DSCR')}: {dscr_str} · IFC PS1–PS8")
        _card(s11, 8.85, 1.25, 3.9, 1.55, _t("ÍNDICE VUIFF v1.0 (0–100)", "VUIFF v1.0 INDEX (0–100)"), f"{vu_idx['overall_score']:.1f} / 100", f"{vu_idx['rating']} · {vu_idx['decision']}")

        esg_rows = [
            [pr["label"], f"{pr['weight_pct']}%", f"{pr['score']:.1f}/100 ({pr['weighted_points']:.1f} pts)"]
            for pr in vu_idx["pillars"]
        ]
        _table(s11, 0.55, 3.05, 12.22, 3.85, [_t("PILAR UNIVERSAL VUIFF (8 PILARES)", "UNIVERSAL VUIFF PILLAR (8 PILLARS)"), _t("PESO", "WEIGHT"), _t("PONTUAÇÃO & CONTRIBUIÇÃO", "SCORE & CONTRIBUTION")], esg_rows, [6.4, 1.8, 4.02])

        # ── SLIDE 12: TESE FINAL, VEREDICTO & CERTIFICAÇÃO SHA-256 ───────
        s12 = prs.slides.add_slide(blank)
        _header_footer(
            s12, "12",
            _t("RECOMENDAÇÃO FINAL VUIFF v1.0 & CERTIFICAÇÃO SHA-256", "FINAL VUIFF v1.0 RECOMMENDATION & SHA-256 SEAL", "RECOMMANDATION FINALE VUIFF v1.0 & SCEAU SHA-256"),
            _t("Decisão de Investimento, Condições Precedentes e Validação Online via QR Code", "Investment Decision, Conditions Precedent & Online QR Verification", "Décision d'Investissement, Conditions Suspensives & Vérification QR"),
        )
        _card(s12, 0.55, 1.35, 8.2, 2.35, f"{_t('DECISÃO FINAL VUIFF', 'FINAL VUIFF DECISION', 'DÉCISION FINALE VUIFF')}: {vu_idx['decision'].upper()}", f"{vu_idx['overall_score']:.1f}/100 ({vu_idx['rating']}) — {verdict}", f"{_t('VAL', 'NPV', 'VAN')}: {_money(vpl)} | {_t('TIR', 'IRR', 'TRI')}: {tir_str} | MIRR: {mirr_s} | LLCR: {llcr_s} | MOIC: {eq['base_moic_5x']:.2f}x", accent=c_accent)
        _card(s12, 0.55, 3.95, 8.2, 2.8, _t("RASTREABILIDADE CRIPTOGRÁFICA (IMUTÁVEL)", "CRYPTOGRAPHIC TRACEABILITY (IMMUTABLE)", "TRAÇABILITÉ CRYPTOGRAPHIQUE (IMMUABLE)"), f"SHA-256: {(data.verification_hash or '')[:32]}...", f"{_t('Verificação pública', 'Public verification', 'Vérification publique')}: {verification_url}", accent=c_primary)

        qr_box = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.05), Inches(1.35), Inches(3.72), Inches(5.4))
        qr_box.fill.solid()
        qr_box.fill.fore_color.rgb = c_white
        qr_box.line.color.rgb = c_border
        qt = qr_box.text_frame
        qt.word_wrap = True
        qp = qt.paragraphs[0]
        qp.text = _t("AUTENTICAÇÃO QR CODE OFICIAL", "OFFICIAL QR AUTHENTICATION", "AUTHENTIFICATION QR OFFICIELLE")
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
            qnp.text = _t("QR Code gerado no portal ViabilizA+ África", "QR Code generated on ViabilizA+ Africa portal", "Code QR généré sur le portail ViabilizA+ Afrique")
            qnp.alignment = PP_ALIGN.CENTER
            qnp.font.size = Pt(11)
            qnp.font.color.rgb = c_muted

        total_slides = str(len(prs.slides))
        for _sl in prs.slides:
            for _sh in _sl.shapes:
                if _sh.has_text_frame:
                    for _p in _sh.text_frame.paragraphs:
                        if "__TOTAL_SLIDES__" in _p.text:
                            _p.text = _p.text.replace("__TOTAL_SLIDES__", total_slides)
                            _p.font.name = "Calibri"
                            _p.font.size = Pt(9.5)
                            _p.font.color.rgb = c_muted

        out = io.BytesIO()
        prs.save(out)
        return out.getvalue()
