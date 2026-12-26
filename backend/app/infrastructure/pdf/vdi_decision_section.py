"""Bloco Visual Modular do Parecer Independente VDI para o Relatório PDF Flagship.

Renderiza em ReportLab (100% XML-safe, alinhado com a paleta do tema institucional):
1. Banner da Decisão Independente (GO / CONDITIONAL_GO / REDESIGN / DEFER / NO_GO) + VIRI Experimental + Confiança.
2. Critérios Eliminatórios (Hard-Gates) e Condições Vinculativas / Recomendações de Redesenho.
3. Matriz de Testes de Resistência (6 Cenários Padronizados).
4. Matriz de Validação de Pressupostos (VERIFIED / PLAUSIBLE / UNVERIFIED / INCONSISTENT).
5. Comparador de Alternativas de Investimento (Construir vs Arrendar vs Adquirir vs Terceirizar vs Não Investir).
6. Nota de Governação, Responsabilidade e Limitações (VFTA-DQ-001).
"""

from __future__ import annotations

from typing import Any
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from app.domain.decision import compare_investment_alternatives, evaluate_investment_decision
from app.domain.value_objects.financial_assumptions import FinancialAssumptions

_DECISION_COLORS: dict[str, tuple[str, str]] = {
    "GO": ("#047857", "#ECFDF5"),
    "CONDITIONAL_GO": ("#B45309", "#FFFBEB"),
    "REDESIGN": ("#C2410C", "#FFF7ED"),
    "DEFER": ("#0369A1", "#F0F9FF"),
    "NO_GO": ("#B91C1C", "#FEF2F2"),
}


def _esc(val: Any) -> str:
    return _xml_escape(str(val if val is not None else ""))


def _fmt_num(val: float | None, ccy: str = "") -> str:
    if val is None:
        return "N/D"
    s = f"{val:,.0f}".replace(",", " ")
    return f"{s} {ccy}".strip() if ccy else s


def compute_report_vdi_payload(
    *,
    project_name: str,
    sector: str,
    country: str,
    currency: str,
    initial_investment: float,
    horizon_years: int,
    assumptions_dict: dict[str, Any],
    summary: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Executa o motor determinístico VDI + Comparador de Alternativas para o PDF (1x por relatório)."""
    try:
        if not assumptions_dict or initial_investment <= 0:
            return None
        assump = FinancialAssumptions.from_dict(assumptions_dict)
        vdi = evaluate_investment_decision(
            project_name=project_name,
            sector=sector or "general",
            country=country or "AO",
            currency=currency or "AOA",
            initial_investment=float(initial_investment),
            horizon_years=max(1, int(horizon_years or 5)),
            assumptions=assump,
            summary=summary or {},
            risk_profile="dfi_balanced",
        )
        alts = compare_investment_alternatives(
            project_name=project_name,
            currency=currency or "AOA",
            assumptions=assump,
            initial_investment=float(initial_investment),
            horizon_years=max(1, int(horizon_years or 5)),
        )
        return vdi, alts
    except Exception:
        return None


def build_vdi_pdf_flowables(
    vdi: dict[str, Any],
    alts: dict[str, Any] | None,
    *,
    lang: str = "pt",
    currency: str = "AOA",
) -> list[Any]:
    """Gera os Flowables ReportLab do Parecer Independente VDI prontos a inserir em `self.elements`."""
    is_en = str(lang or "pt").lower().startswith("en")
    t = lambda pt, en: en if is_en else pt  # noqa: E731

    decision = str(vdi.get("decision") or "DEFER")
    accent_hex, bg_hex = _DECISION_COLORS.get(decision, ("#0F766E", "#F0FDFA"))
    accent = colors.HexColor(accent_hex)
    bg_tint = colors.HexColor(bg_hex)
    ink = colors.HexColor("#111827")
    muted = colors.HexColor("#4B5563")
    border = colors.HexColor("#D1D5DB")
    header_bg = colors.HexColor("#0C1715")

    st_kicker = ParagraphStyle(
        "vdiKicker",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10,
        textColor=accent,
    )
    st_title = ParagraphStyle(
        "vdiTitle",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=16,
        textColor=ink,
        spaceAfter=4,
    )
    st_sub = ParagraphStyle(
        "vdiSub",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=ink,
        spaceBefore=8,
        spaceAfter=3,
    )
    st_body = ParagraphStyle(
        "vdiBody",
        fontName="Helvetica",
        fontSize=8.0,
        leading=11.0,
        textColor=ink,
    )
    st_small = ParagraphStyle(
        "vdiSmall",
        fontName="Helvetica",
        fontSize=7.2,
        leading=9.6,
        textColor=muted,
    )
    st_tbl_h = ParagraphStyle(
        "vdiTblH",
        fontName="Helvetica-Bold",
        fontSize=7.2,
        leading=9.2,
        textColor=colors.white,
    )
    st_tbl_c = ParagraphStyle(
        "vdiTblC",
        fontName="Helvetica",
        fontSize=7.3,
        leading=9.4,
        textColor=ink,
    )

    flow: list[Any] = [PageBreak()]
    flow.append(Paragraph(_esc(t("VIABILIZA+ DECISION INTELLIGENCE (VDI)", "VIABILIZA+ DECISION INTELLIGENCE (VDI)")), st_kicker))
    flow.append(
        Paragraph(
            _esc(t("Parecer Independente de Decisão de Investimento", "Independent Investment Decision Opinion")),
            st_title,
        )
    )

    # 1. Banner de Decisão + VIRI + Confiança
    viri = vdi.get("viri") or {}
    conf = (vdi.get("independent_opinion") or {}).get("8_assessment_confidence") or {}
    banner_rows = [
        [
            Paragraph(
                f"<b>{_esc(t('DECISÃO RECOMENDADA', 'RECOMMENDED DECISION'))}:</b><br/>"
                f"<font size='13' color='{accent_hex}'><b>{_esc(decision)}</b></font><br/>"
                f"<font size='7.5'>{_esc(vdi.get('decision_label') or '')}</font>",
                st_body,
            ),
            Paragraph(
                f"<b>VIRI (Experimental v1.0)</b><br/>"
                f"<font size='13'><b>{float(viri.get('score') or 0.0):.1f} / 100</b></font><br/>"
                f"<font size='7.2'>{_esc(viri.get('band') or '')}</font>",
                st_body,
            ),
            Paragraph(
                f"<b>{_esc(t('CONFIANÇA DOS DADOS', 'DATA CONFIDENCE'))}</b><br/>"
                f"<font size='12'><b>{_esc(conf.get('level') or 'MODERADA')}</b></font><br/>"
                f"<font size='7.2'>{float(conf.get('score_0_100') or 0.0):.1f}/100 · {_esc(vdi.get('model_version') or '')}</font>",
                st_body,
            ),
        ]
    ]
    banner_tbl = Table(banner_rows, colWidths=[8.4 * cm, 4.8 * cm, 4.8 * cm])
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_tint),
                ("BOX", (0, 0), (-1, -1), 1.0, accent),
                ("LINEBEFORE", (1, 0), (1, -1), 0.5, border),
                ("LINEBEFORE", (2, 0), (2, -1), 0.5, border),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    flow.append(banner_tbl)
    flow.append(Spacer(1, 0.25 * cm))

    # 2. Dimensões do VIRI (linha compacta)
    dims = viri.get("dimensions") or {}
    dim_data = [
        [
            Paragraph(_esc(t("Rentabilidade (25%)", "Profitability (25%)")), st_tbl_h),
            Paragraph(_esc(t("Resistência Stress (25%)", "Stress Resilience (25%)")), st_tbl_h),
            Paragraph(_esc(t("Pressupostos (20%)", "Assumptions (20%)")), st_tbl_h),
            Paragraph(_esc(t("Financiamento (15%)", "Financing (15%)")), st_tbl_h),
            Paragraph(_esc(t("Execução/Legal (15%)", "Execution/Legal (15%)")), st_tbl_h),
        ],
        [
            Paragraph(f"<b>{float(dims.get('financial_profitability') or 0):.1f}/100</b>", st_tbl_c),
            Paragraph(f"<b>{float(dims.get('adverse_resilience') or 0):.1f}/100</b>", st_tbl_c),
            Paragraph(f"<b>{float(dims.get('assumption_quality') or 0):.1f}/100</b>", st_tbl_c),
            Paragraph(f"<b>{float(dims.get('financing_capacity') or 0):.1f}/100</b>", st_tbl_c),
            Paragraph(f"<b>{float(dims.get('operational_execution') or 0):.1f}/100</b>", st_tbl_c),
        ],
    ]
    dim_tbl = Table(dim_data, colWidths=[3.6 * cm] * 5)
    dim_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("GRID", (0, 0), (-1, -1), 0.4, border),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    flow.append(dim_tbl)

    # 3. Critérios Eliminatórios (Hard-Gates) & Condições
    hard_gates = vdi.get("hard_gates") or []
    if hard_gates:
        flow.append(Paragraph(_esc(t("1. Critérios Eliminatórios & Condições Vinculativas", "1. Hard Gates & Binding Conditions")), st_sub))
        for g in hard_gates[:6]:
            sev_lbl = t("BLOQUEIO", "BLOCKER") if g.get("severity") == "blocker" else t("CONDIÇÃO", "CONDITION")
            flow.append(
                Paragraph(
                    f"• <b>[{_esc(sev_lbl)} → {_esc(g.get('consequence'))}]</b> {_esc(g.get('detail'))}",
                    st_body,
                )
            )

    # 4. Matriz de 6 Cenários de Stress
    stress = (vdi.get("stress_tests") or {}).get("scenarios") or []
    if stress:
        flow.append(Paragraph(_esc(t("2. Testes de Resistência Padronizados (6 Cenários)", "2. Standardized Stress Matrix (6 Scenarios)")), st_sub))
        s_rows = [
            [
                Paragraph(_esc(t("Cenário", "Scenario")), st_tbl_h),
                Paragraph(_esc(t("Choque Aplicado", "Shock")), st_tbl_h),
                Paragraph("VAL / VPL", st_tbl_h),
                Paragraph("TIR", st_tbl_h),
                Paragraph("DSCR Mín.", st_tbl_h),
                Paragraph(_esc(t("Estado", "Status")), st_tbl_h),
            ]
        ]
        for sc in stress:
            tir_txt = f"{float(sc['tir_pct']):.1f}%" if sc.get("tir_pct") is not None else "N/D"
            dscr_txt = f"{float(sc['dscr_min']):.2f}x" if sc.get("dscr_min") is not None else "—"
            surv_txt = "PASS" if sc.get("survives") else t("QUEBRA", "FAIL")
            s_rows.append(
                [
                    Paragraph(_esc(sc.get("label")), st_tbl_c),
                    Paragraph(_esc(sc.get("shock_description")), st_tbl_c),
                    Paragraph(_esc(_fmt_num(sc.get("val"), currency)), st_tbl_c),
                    Paragraph(_esc(tir_txt), st_tbl_c),
                    Paragraph(_esc(dscr_txt), st_tbl_c),
                    Paragraph(f"<b>{_esc(surv_txt)}</b>", st_tbl_c),
                ]
            )
        s_tbl = Table(s_rows, colWidths=[3.3 * cm, 4.9 * cm, 3.6 * cm, 2.0 * cm, 2.2 * cm, 2.0 * cm])
        s_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, border),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        flow.append(KeepTogether([s_tbl]))

    # 5. Comparador de Alternativas (Onda 1C)
    alt_items = (alts or {}).get("alternatives") or []
    if alt_items:
        flow.append(
            Paragraph(
                _esc(t("3. Análise Comparativa de Alternativas (Inclui «Não Investir»)", "3. Investment Alternatives Comparison (Includes «Do Not Invest»)")),
                st_sub,
            )
        )
        rec_code = (alts or {}).get("recommended_code")
        a_rows = [
            [
                Paragraph(_esc(t("Alternativa", "Alternative")), st_tbl_h),
                Paragraph("CAPEX", st_tbl_h),
                Paragraph("VAL / VPL", st_tbl_h),
                Paragraph("TIR", st_tbl_h),
                Paragraph("IR (PI)", st_tbl_h),
                Paragraph(_esc(t("Risco", "Risk")), st_tbl_h),
            ]
        ]
        for it in alt_items:
            star = " ★" if it.get("code") == rec_code else ""
            tir_s = f"{float(it['tir_pct']):.1f}%" if it.get("tir_pct") is not None else "—"
            a_rows.append(
                [
                    Paragraph(f"<b>{_esc(it.get('label'))}{star}</b>" if star else _esc(it.get("label")), st_tbl_c),
                    Paragraph(_esc(_fmt_num(it.get("capital_required"), currency)), st_tbl_c),
                    Paragraph(_esc(_fmt_num(it.get("val"), currency)), st_tbl_c),
                    Paragraph(_esc(tir_s), st_tbl_c),
                    Paragraph(f"{float(it.get('profitability_index') or 1.0):.2f}x", st_tbl_c),
                    Paragraph(_esc(it.get("risk_level") or ""), st_tbl_c),
                ]
            )
        a_tbl = Table(a_rows, colWidths=[5.6 * cm, 3.2 * cm, 3.3 * cm, 1.9 * cm, 1.8 * cm, 2.2 * cm])
        a_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, border),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        flow.append(KeepTogether([a_tbl]))
        if (alts or {}).get("selection_rationale"):
            flow.append(Spacer(1, 0.12 * cm))
            flow.append(Paragraph(_esc(alts["selection_rationale"]), st_small))

    # 6. Nota de Governação & Limitações
    flow.append(Spacer(1, 0.25 * cm))
    disclaimer = (vdi.get("independent_opinion") or {}).get("disclaimer") or ""
    flow.append(
        Paragraph(
            f"<b>{_esc(t('Nota de Governação (VFTA-DQ-001):', 'Governance Note (VFTA-DQ-001):'))}</b> "
            f"{_esc(disclaimer)} {_esc(viri.get('disclaimer') or '')}",
            st_small,
        )
    )
    return flow
