"""Gerador de Boletim Estatístico de Impacto Económico (PDF & Excel) para Governos / Estado."""

from __future__ import annotations

import io
from typing import Any
from xml.sax.saxutils import escape as _esc

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _fmt_int(v: Any) -> str:
    return f"{int(round(float(v or 0))):,}".replace(",", " ")


def _fmt_usd(v: Any) -> str:
    return f"${float(v or 0):,.0f}".replace(",", " ")


def build_gov_impact_pdf(summary: dict[str, Any]) -> bytes:
    """Gera PDF institucional auditável (Boletim de Impacto Económico & Emprego · k ≥ 5)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Viabiliza+Africa — Boletim de Impacto Económico e Emprego",
    )

    navy = colors.HexColor("#0A1A2E")
    emerald = colors.HexColor("#047857")
    muted = colors.HexColor("#4B5563")
    border = colors.HexColor("#D1D5DB")

    st_kicker = ParagraphStyle("gk", fontName="Helvetica-Bold", fontSize=8, textColor=emerald, spaceAfter=4)
    st_title = ParagraphStyle("gt", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=navy, spaceAfter=6)
    st_sub = ParagraphStyle("gs", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=navy, spaceBefore=10, spaceAfter=4)
    st_body = ParagraphStyle("gb", fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#111827"))
    st_small = ParagraphStyle("gsm", fontName="Helvetica", fontSize=7.2, leading=9.8, textColor=muted)
    st_th = ParagraphStyle("gth", fontName="Helvetica-Bold", fontSize=7.5, textColor=colors.white)
    st_td = ParagraphStyle("gtd", fontName="Helvetica", fontSize=7.5, textColor=colors.HexColor("#111827"))

    hl = summary.get("headline") or {}
    flt = summary.get("filters") or {}
    priv = summary.get("privacy_governance") or {}

    flow: list[Any] = [
        Paragraph("VIABILIZA+AFRICA · OBSERVATÓRIO DE IMPACTO ECONÓMICO & EMPREGO", st_kicker),
        Paragraph(
            _esc(f"Boletim Estatístico de Impacto — Âmbito: {flt.get('country', 'ALL')} · Sector: {flt.get('sector', 'ALL')}"),
            st_title,
        ),
        Paragraph(
            _esc(
                f"Gerado em {str(summary.get('generated_at', ''))[:19]} UTC · "
                f"Anonimização obrigatória k ≥ {priv.get('k_anonymity_threshold', 5)} ({priv.get('standard', '')}) · "
                f"Selo SHA-256: {summary.get('audit_sha256', '')}"
            ),
            st_small,
        ),
        Spacer(1, 0.35 * cm),
    ]

    # KPI Summary Table
    kpi_rows = [
        [
            Paragraph("INDICADOR MACRO", st_th),
            Paragraph("PLANEADO (A GERAR)", st_th),
            Paragraph("EM EXECUÇÃO (GERADO)", st_th),
        ],
        [
            Paragraph("Projectos Analisados", st_td),
            Paragraph(_fmt_int(hl.get("total_projects")), st_td),
            Paragraph(_fmt_int(hl.get("executing_projects")), st_td),
        ],
        [
            Paragraph("Empregos Directos", st_td),
            Paragraph(_fmt_int(hl.get("direct_jobs_planned")), st_td),
            Paragraph(_fmt_int(hl.get("direct_jobs_realized")), st_td),
        ],
        [
            Paragraph("Empregos Indirectos (Multiplicadores Sectoriais)", st_td),
            Paragraph(_fmt_int(hl.get("indirect_jobs_planned")), st_td),
            Paragraph(_fmt_int(hl.get("indirect_jobs_realized")), st_td),
        ],
        [
            Paragraph("<b>TOTAL DE EMPREGOS (DIRECTOS + INDIRECTOS)</b>", st_td),
            Paragraph(f"<b>{_fmt_int(hl.get('total_jobs_planned'))}</b>", st_td),
            Paragraph(f"<b>{_fmt_int(hl.get('total_jobs_realized'))}</b>", st_td),
        ],
        [
            Paragraph("Investimento Privado Mobilizado (CAPEX USD)", st_td),
            Paragraph(_fmt_usd(hl.get("capex_mobilized_usd")), st_td),
            Paragraph("—", st_td),
        ],
        [
            Paragraph("Arrecadação Fiscal Anual Estimada (II + IVA + IRT)", st_td),
            Paragraph(_fmt_usd(hl.get("estimated_annual_tax_usd")), st_td),
            Paragraph("—", st_td),
        ],
    ]
    t_kpi = Table(kpi_rows, colWidths=[9.6 * cm, 4.1 * cm, 4.1 * cm])
    t_kpi.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, border),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    flow.append(t_kpi)

    def _add_breakdown(title: str, rows: list[dict[str, Any]]) -> None:
        flow.append(Paragraph(_esc(title), st_sub))
        tbl_rows = [
            [
                Paragraph("Recorte", st_th),
                Paragraph("Proj.", st_th),
                Paragraph("Empregos Directos", st_th),
                Paragraph("Empregos Indirectos", st_th),
                Paragraph("CAPEX (USD)", st_th),
            ]
        ]
        for r in rows or []:
            tbl_rows.append(
                [
                    Paragraph(_esc(r.get("group")), st_td),
                    Paragraph(_fmt_int(r.get("projects_count")), st_td),
                    Paragraph(_fmt_int(r.get("direct_jobs_planned")), st_td),
                    Paragraph(_fmt_int(r.get("indirect_jobs_planned")), st_td),
                    Paragraph(_fmt_usd(r.get("capex_usd")), st_td),
                ]
            )
        tbl = Table(tbl_rows, colWidths=[7.4 * cm, 1.6 * cm, 2.8 * cm, 3.0 * cm, 3.0 * cm])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), emerald),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, border),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        flow.append(tbl)

    _add_breakdown("1. Distribuição por Província (Supressão Estatística k ≥ 5)", summary.get("by_province") or [])
    _add_breakdown("2. Distribuição por Sector Económico (Supressão Estatística k ≥ 5)", summary.get("by_sector") or [])

    flow.append(Spacer(1, 0.4 * cm))
    flow.append(
        Paragraph(
            "<b>Nota de Privacidade & Governação:</b> Este boletim contém exclusivamente estatísticas agregadas e anonimizadas. "
            "Nenhum dado individual de empresa ou promotor é exposto (supressão k ≥ 5 conforme Lei n.º 22/11 APD Angola e POPIA).",
            st_small,
        )
    )
    doc.build(flow)
    return buf.getvalue()


def build_gov_impact_excel(summary: dict[str, Any]) -> bytes:
    """Gera ficheiro Excel (.xlsx) institucional com 3 abas (Resumo, Província, Sector)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumo_Macro"

    hdr_fill = PatternFill(start_color="0A1A2E", end_color="0A1A2E", fill_type="solid")
    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")

    ws.append(["Viabiliza+Africa — Boletim de Impacto Económico & Emprego (k >= 5)"])
    ws["A1"].font = Font(name="Calibri", size=13, bold=True, color="0A1A2E")
    ws.append(["SHA-256 Auditoria", summary.get("audit_sha256", "")])
    ws.append([])

    hl = summary.get("headline") or {}
    ws.append(["Indicador", "Planeado (A Gerar)", "Em Execução (Gerado)"])
    for col in range(1, 4):
        c = ws.cell(row=4, column=col)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="left")

    ws.append(["Projectos", hl.get("total_projects", 0), hl.get("executing_projects", 0)])
    ws.append(["Empregos Directos", hl.get("direct_jobs_planned", 0), hl.get("direct_jobs_realized", 0)])
    ws.append(["Empregos Indirectos", hl.get("indirect_jobs_planned", 0), hl.get("indirect_jobs_realized", 0)])
    ws.append(["Total de Empregos", hl.get("total_jobs_planned", 0), hl.get("total_jobs_realized", 0)])
    ws.append(["CAPEX Mobilizado (USD)", hl.get("capex_mobilized_usd", 0), 0])
    ws.append(["Arrecadação Fiscal Anual Estimada (USD)", hl.get("estimated_annual_tax_usd", 0), 0])

    for title, key in [("Por_Provincia", "by_province"), ("Por_Sector", "by_sector"), ("Por_Pais", "by_country")]:
        sh = wb.create_sheet(title=title)
        sh.append(["Recorte", "Projectos", "Directos (Plan)", "Indirectos (Plan)", "Directos (Real)", "CAPEX (USD)", "Impostos/Ano (USD)", "Protegido k<5"])
        for col in range(1, 9):
            c = sh.cell(row=1, column=col)
            c.fill = hdr_fill
            c.font = hdr_font
        for r in summary.get(key) or []:
            sh.append([
                r.get("group"),
                r.get("projects_count"),
                r.get("direct_jobs_planned"),
                r.get("indirect_jobs_planned"),
                r.get("direct_jobs_realized"),
                r.get("capex_usd"),
                r.get("estimated_annual_tax_usd"),
                "SIM" if r.get("k_suppressed") else "NÃO",
            ])

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
