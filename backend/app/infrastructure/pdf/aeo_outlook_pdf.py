"""Gerador PDF oficial de Relatório Country Economic & Policy Outlook (Africa Economic Observatory)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_NAVY = colors.HexColor("#0B2265")
_GOLD = colors.HexColor("#F5A623")
_CREAM = colors.HexColor("#F8FAFC")
_BORDER = colors.HexColor("#CBD5E1")
_DARK = colors.HexColor("#0F172A")
_MUTED = colors.HexColor("#475569")


def _esc(val: Any) -> str:
    return escape(str(val or ""))


def generate_aeo_outlook_pdf(
    *,
    country: dict[str, Any],
    alerts: list[dict[str, Any]],
    sector_opportunities: list[dict[str, Any]],
    language: str = "pt",
) -> bytes:
    """Gera relatório executivo Country Economic & Policy Intelligence Outlook em PDF."""
    is_en = (language or "pt").strip().lower().startswith("en")
    c_name = country["country_name_en" if is_en else "country_name_pt"]
    cc = country["country_code"]
    ps = country.get("policy_scores") or {}
    sc = country.get("scenarios") or {}
    reforms = country.get("top_reforms") or []

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"{c_name} Economic & Policy Outlook — ViabilizA+ AEO",
        author="Africa Economic Observatory · ViabilizA+ Markets",
    )

    styles = getSampleStyleSheet()
    s_tag = ParagraphStyle("AeoTag", parent=styles["Normal"], fontSize=9, textColor=_GOLD, fontName="Helvetica-Bold", spaceAfter=5)
    s_title = ParagraphStyle("AeoTitle", parent=styles["Title"], fontSize=21, leading=25, textColor=_NAVY, fontName="Helvetica-Bold", alignment=0, spaceAfter=6)
    s_sub = ParagraphStyle("AeoSub", parent=styles["Normal"], fontSize=10.5, leading=14, textColor=_MUTED, spaceAfter=12)
    s_h1 = ParagraphStyle("AeoH1", parent=styles["Heading1"], fontSize=13, leading=16, textColor=_NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=5)
    s_body = ParagraphStyle("AeoBody", parent=styles["Normal"], fontSize=9, leading=12.5, textColor=_DARK, spaceAfter=5)

    story: list[Any] = []
    story.append(Paragraph("AFRICA ECONOMIC OBSERVATORY (AEO) · POLICY INTELLIGENCE ENGINE", s_tag))
    story.append(
        Paragraph(
            f"{_esc(c_name)} ({_esc(cc)}): "
            + ("Economic & Policy Intelligence Outlook 2026" if is_en else "Relatório Económico & Policy Intelligence 2026"),
            s_title,
        )
    )
    story.append(
        Paragraph(
            f"{_esc(country['region_group'])} · {_esc(country['central_bank'])} · Moeda {_esc(country['currency'])} · "
            f"AEO Composite Index: <b>{ps.get('overall_aeo_index', 0)} / 100</b> ({_esc(ps.get('risk_band_pt', ''))})",
            s_sub,
        )
    )

    # Tabela Resumo Macro, Fiscal, Monetária e Dívida
    macro_rows = [
        [("Macro / Sovereign Indicator" if is_en else "Indicador Macro / Soberano"), ("Value" if is_en else "Valor Actual"), ("Benchmark / Scope" if is_en else "Âmbito")],
        ["PIB Nominal (USD)" if not is_en else "Nominal GDP (USD)", f"USD {float(country.get('gdp_usd_billions') or 0):,.1f} B", "World Bank Open Data"],
        ["Crescimento Real do PIB" if not is_en else "Real GDP Growth", f"{float(country.get('gdp_growth_pct') or 0):.2f}%", "Variação anual real"],
        ["Inflação Homóloga (CPI)" if not is_en else "Headline Inflation (CPI)", f"{float(country.get('inflation_pct') or 0):.2f}%", "Estabilidade de preços"],
        ["Taxa Directora Banco Central" if not is_en else "Central Bank Policy Rate", f"{float(country.get('policy_rate_pct') or 0):.2f}%", _esc(country["central_bank"])],
        ["Saldo Fiscal (% PIB)" if not is_en else "Fiscal Balance (% GDP)", f"{float(country.get('fiscal_balance_gdp_pct') or 0):.2f}%", "Sustentabilidade orçamental"],
        ["Dívida Pública (% PIB)" if not is_en else "Public Debt (% GDP)", f"{float(country.get('public_debt_gdp_pct') or 0):.1f}%", f"Externa: {float(country.get('external_debt_gdp_pct') or 0):.1f}% PIB"],
        ["Reservas Internacionais" if not is_en else "FX Reserves Cover", f"{float(country.get('reserves_months_imports') or 0):.1f} meses", "Cobertura de importações"],
        ["IDE Líquido (% PIB)" if not is_en else "Net FDI (% GDP)", f"{float(country.get('fdi_gdp_pct') or 0):.2f}%", f"CRP CAPM: {float(country.get('country_risk_premium_pct') or 0):.2f}%"],
    ]
    tbl_m = Table(macro_rows, colWidths=[6.2 * cm, 4.0 * cm, doc.width - 10.2 * cm])
    tbl_m.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl_m)
    story.append(Spacer(1, 0.4 * cm))

    # Os 10 Módulos / Índices de Policy Intelligence
    story.append(Paragraph("Policy Intelligence Engine — 10-Module Scorecard (0–100)" if is_en else "Policy Intelligence Engine — Scorecard dos 10 Índices (0–100)", s_h1))
    score_rows = [
        [("Intelligence Module" if is_en else "Módulo de Inteligência"), ("Index Produced" if is_en else "Índice Produzido"), ("Score" if is_en else "Pontuação")],
        ["1. Macroeconomic Intelligence", "Macroeconomic Risk Score", f"{ps.get('macroeconomic_risk_score', 0)} / 100"],
        ["2. Fiscal Intelligence", "Fiscal Sustainability Index", f"{ps.get('fiscal_sustainability_index', 0)} / 100"],
        ["3. Monetary Intelligence", "Monetary Stability Score", f"{ps.get('monetary_stability_score', 0)} / 100"],
        ["4. Debt Intelligence", "Debt Risk Index", f"{ps.get('debt_risk_index', 0)} / 100"],
        ["5. Investment Intelligence", "Investment Attractiveness Score", f"{ps.get('investment_attractiveness_score', 0)} / 100"],
        ["6. Sector Intelligence", "Sector Opportunity Index", f"{ps.get('sector_opportunity_index', 0)} / 100"],
        ["7. Competitiveness Intelligence", "National Competitiveness Index", f"{ps.get('national_competitiveness_index', 0)} / 100"],
        ["8. Trade Intelligence", "Trade Performance Index", f"{ps.get('trade_performance_index', 0)} / 100"],
        ["9. ESG Intelligence", "National ESG Index", f"{ps.get('national_esg_index', 0)} / 100"],
        ["10. Regulatory Intelligence", "Active Policy & Legal Alerts", f"{len(alerts)} " + ("alerts" if is_en else "alertas activos")],
    ]
    tbl_s = Table(score_rows, colWidths=[6.0 * cm, 6.8 * cm, doc.width - 12.8 * cm])
    tbl_s.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl_s)
    story.append(PageBreak())

    # Economic Scenario Engine
    story.append(Paragraph("Economic Scenario Engine (Base · Upside · Downside)" if is_en else "Motor de Cenários Económicos (Base · Optimista · Pessimista)", s_h1))
    sc_rows = [[("Scenario" if is_en else "Cenário"), "PIB %", ("Inflation" if is_en else "Inflação"), ("Policy Rate" if is_en else "Taxa BC"), ("Public Debt" if is_en else "Dívida/PIB")]]
    for k in ("base", "optimistic", "pessimistic"):
        item = sc.get(k) or {}
        sc_rows.append(
            [
                item.get("label_en" if is_en else "label_pt", k),
                f"{item.get('gdp_growth_pct', 0):.2f}%",
                f"{item.get('inflation_pct', 0):.2f}%",
                f"{item.get('policy_rate_pct', 0):.2f}%",
                f"{item.get('public_debt_gdp_pct', 0):.1f}%",
            ]
        )
    tbl_sc = Table(sc_rows, colWidths=[6.8 * cm, 2.3 * cm, 2.5 * cm, 2.5 * cm, doc.width - 14.1 * cm])
    tbl_sc.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl_sc)
    story.append(Spacer(1, 0.35 * cm))

    # Top 10 Reformas Prioritárias
    story.append(Paragraph("Reform Prioritization Engine — Top 10 High-Impact Reforms" if is_en else "Reform Prioritization Engine — Top 10 Reformas Económicas", s_h1))
    ref_rows = [["#", ("Reform Priority" if is_en else "Reforma Prioritária"), "PIB +pp", ("Horizon" if is_en else "Prazo"), "Score"]]
    for rf in reforms[:10]:
        ref_rows.append(
            [
                str(rf.get("rank", "")),
                Paragraph(_esc(rf.get("title_pt", "")), s_body),
                f"+{float(rf.get('gdp_impact_pp', 0)):.2f} pp",
                _esc(rf.get("horizon", "")),
                str(rf.get("priority_score", "")),
            ]
        )
    tbl_rf = Table(ref_rows, colWidths=[1.0 * cm, 9.2 * cm, 2.2 * cm, 2.8 * cm, doc.width - 15.2 * cm])
    tbl_rf.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.0),
                ("GRID", (0, 0), (-1, -1), 0.35, _BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _CREAM]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl_rf)

    if sector_opportunities:
        story.append(Spacer(1, 0.35 * cm))
        story.append(Paragraph("Sector Opportunity Highlights (SADC & National Matrix)" if is_en else "Destaques de Oportunidade Sectorial", s_h1))
        for so in sector_opportunities[:5]:
            story.append(
                Paragraph(
                    f"• <b>{_esc(so['sector'].upper())}</b> ({_esc(', '.join(so.get('tags') or []))}): {_esc(so.get('note') or '')}",
                    s_body,
                )
            )

    story.append(Spacer(1, 0.3 * cm))
    story.append(
        Paragraph(
            f"<i>Generated by ViabilizA+ Markets / Africa Economic Observatory on {datetime.now(timezone.utc).strftime('%Y-%m-%d')}. "
            f"Source: {_esc(country.get('source_provider', ''))}.</i>",
            s_body,
        )
    )

    doc.build(story)
    return buf.getvalue()
