"""Gerador de Relatório Executivo PDF — ViabilizA+ InvestControl 360 (Performance Pós-Aprovação)."""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any

from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.catalog.country_packs import get_country_official_language
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.infrastructure.pdf.editorial_layouts import (
    PARETO_LINE,
    PARETO_NAVY,
    PARETO_PINE_HEX,
    build_pareto_cover_flowables,
    draw_pareto_cover_background,
)
from app.infrastructure.pdf.report_themes import Paragraph, get_report_theme


def _build_scurve_drawing(
    s_curve: list[dict],
    *,
    currency: str,
    en: bool = False,
    language: str | None = None,
) -> Drawing:
    """Desenha gráfico vectorial Curva S EVM (PV vs EV vs AC) directamente em ReportLab."""
    lang = normalize_report_lang(language if language is not None else ("en" if en else "pt"))
    w, h = 17.8 * cm, 6.4 * cm
    d = Drawing(w, h)
    cur_lbl = trilingue(lang, "Atual", "Actual", "Actuel")
    pts = s_curve if s_curve else [{"period": "M1", "pv": 0, "ev": 0, "ac": 0}, {"period": cur_lbl, "pv": 0, "ev": 0, "ac": 0}]
    if len(pts) == 1:
        pts = [{"period": "T0", "pv": 0, "ev": 0, "ac": 0}, pts[0]]

    title = trilingue(
        lang,
        f"Curva S (EVM) — Desempenho Acumulado ({currency})",
        f"S-Curve EVM — Cumulative Performance ({currency})",
        f"Courbe en S (EVM) — Performance Cumulée ({currency})",
    )
    d.add(String(0, h - 12, title, fontName="Helvetica-Bold", fontSize=9.5, fillColor=PARETO_NAVY))

    pv_pts = [(i, float(p.get("pv") or 0)) for i, p in enumerate(pts)]
    ev_pts = [(i, float(p.get("ev") or 0)) for i, p in enumerate(pts)]
    ac_pts = [(i, float(p.get("ac") or 0)) for i, p in enumerate(pts)]
    max_y = max([v for _, v in pv_pts + ev_pts + ac_pts] + [1.0])

    lp = LinePlot()
    lp.x = 1.4 * cm
    lp.y = 1.0 * cm
    lp.width = w - 2.0 * cm
    lp.height = h - 2.3 * cm
    lp.data = [pv_pts, ev_pts, ac_pts]
    lp.lines[0].strokeColor = colors.HexColor("#64748B")
    lp.lines[0].strokeWidth = 1.8
    lp.lines[0].strokeDashArray = [4, 2]
    lp.lines[1].strokeColor = colors.HexColor("#0B2265")
    lp.lines[1].strokeWidth = 2.4
    lp.lines[2].strokeColor = colors.HexColor("#D97706")
    lp.lines[2].strokeWidth = 2.0
    lp.xValueAxis.valueMin = 0
    lp.xValueAxis.valueMax = max(1, len(pts) - 1)
    lp.xValueAxis.valueStep = max(1, (len(pts) + 9) // 10)
    lp.xValueAxis.labelTextFormat = lambda idx: str(pts[int(round(idx))].get("period") or "") if 0 <= int(round(idx)) < len(pts) else ""
    lp.xValueAxis.labels.fontSize = 7.2
    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.valueMax = max_y * 1.12
    lp.yValueAxis.labels.fontSize = 7.2
    lp.yValueAxis.labelTextFormat = "%0.0f"
    d.add(lp)

    leg = Legend()
    leg.x = 1.4 * cm
    leg.y = 0.35 * cm
    leg.fontName = "Helvetica"
    leg.fontSize = 7.5
    leg.alignment = "right"
    leg.columnMaximum = 1
    leg.colorNamePairs = [
        (colors.HexColor("#64748B"), trilingue(lang, "PV (Planeado)", "PV (Planned)", "VP (Valeur Planifiée)")),
        (colors.HexColor("#0B2265"), trilingue(lang, "EV (Valor Agregado)", "EV (Earned Value)", "VA (Valeur Acquise)")),
        (colors.HexColor("#D97706"), trilingue(lang, "AC (Custo Real)", "AC (Actual Cost)", "CR (Coût Réel)")),
    ]
    d.add(leg)
    return d


def build_investcontrol_executive_pdf(
    *,
    project: Any,
    dashboard: dict[str, Any],
    language: str | None = None,
) -> bytes:
    """Constrói PDF Executivo Pós-Aprovação (Capa Oficial + EVM + Curva S + Variância CAP/OPE/PRD + Covenants)."""
    country_code = (
        project.country.value if hasattr(project.country, "value") else str(getattr(project, "country", "AO") or "AO")
    )
    lang = normalize_report_lang(language or get_country_official_language(country_code) or "pt")
    theme = get_report_theme("executive")
    cur = str(dashboard.get("currency") or "AOA")
    baseline = dashboard.get("baseline") or {}
    evm = dashboard.get("evm") or {}
    s_curve = dashboard.get("s_curve") or []
    variance_items = dashboard.get("variance_items") or []
    covenants = dashboard.get("covenants") or []
    changes = dashboard.get("change_requests") or []
    impact = dashboard.get("live_impact") or {}

    dossier = getattr(project, "bankable_dossier", None)
    bd_brand = dossier.get("branding") if isinstance(dossier, dict) else {}
    cover_model = (bd_brand.get("cover_style") if isinstance(bd_brand, dict) else None) or "navy_duotone_editorial"
    prov = getattr(project, "company_province", None) or trilingue(lang, "Sede", "HQ", "Siège")
    promoter_lbl = getattr(project, "company_name", None) or project.name

    def _on_cover(c, doc):
        if doc.page == 1:
            draw_pareto_cover_background(
                c,
                theme,
                company_tax_id=getattr(project, "company_tax_id", None),
                year_label=str(datetime.now().year),
                currency=cur,
                normative_label="PIPM · EVM · IFC",
                brand_title="VIABILIZA+ INVESTCONTROL 360",
                unit_label="Terminal ViabilizA+ InvestControl 360",
                sector=project.sector.value if hasattr(project.sector, "value") else str(project.sector),
                country=country_code,
                province=prov,
                project_name=project.name,
                branding=bd_brand if isinstance(bd_brand, dict) else None,
                language=lang,
                cover_model=cover_model,
            )
        else:
            c.saveState()
            c.setFont("Helvetica", 7.2)
            c.setFillColor(colors.HexColor("#64748B"))
            c.drawString(1.5 * cm, A4[1] - 1.0 * cm, f"ViabilizA+ InvestControl 360  ·  {project.name[:45]}")
            c.drawRightString(A4[0] - 1.5 * cm, A4[1] - 1.0 * cm, f"{trilingue(lang, 'Linha de Base', 'Baseline', 'Référentiel')} v{baseline.get('version', 1)} · {cur}")
            c.line(1.5 * cm, A4[1] - 1.15 * cm, A4[0] - 1.5 * cm, A4[1] - 1.15 * cm)
            c.drawString(1.5 * cm, 1.0 * cm, f"{trilingue(lang, 'Hash Linha de Base', 'Baseline Hash', 'Hash Référentiel')}: {str(baseline.get('baseline_hash') or '')[:18]}...")
            c.drawRightString(A4[0] - 1.5 * cm, 1.0 * cm, f"{trilingue(lang, 'Página', 'Page', 'Page')} {doc.page}")
            c.restoreState()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.6 * cm,
        title=f"InvestControl 360 — {project.name}",
    )

    flows: list = []
    flows.extend(
        build_pareto_cover_flowables(
            eyebrow=trilingue(
                lang,
                "RELATÓRIO DE EXECUÇÃO & PERFORMANCE PÓS-APROVAÇÃO (PIPM / EVM)",
                "POST-APPROVAL EXECUTION & PERFORMANCE REPORT (PIPM / EVM)",
                "RAPPORT D'EXÉCUTION ET DE PERFORMANCE POST-APPROBATION (PIPM / EVM)",
            ),
            headline=f"InvestControl 360 — {project.name}",
            promoter_name=promoter_lbl,
            scope_label=trilingue(
                lang,
                "Terminal ViabilizA+ InvestControl 360",
                "Terminal ViabilizA+ Execute",
                "Terminal ViabilizA+ InvestControl 360",
            ),
            location_label=f"{prov} · {country_code}",
            sector_label=str(project.sector.value if hasattr(project.sector, "value") else project.sector).replace("_", " ").title(),
            horizon_years=int(getattr(project, "project_horizon_years", 5) or 5),
            currency=cur,
            normative_short="EVM · PMI · UNIDO PIP",
            language=lang,
            width=16.8 * cm if cover_model == "sovereign_heritage_premium" else 18.0 * cm,
            cover_model=cover_model,
        )
    )

    h_style = ParagraphStyle("IC_H2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=PARETO_NAVY, spaceAfter=6)
    p_style = ParagraphStyle("IC_Body", fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#334155"))

    # Secção 1: Sumário EVM
    flows.append(
        Paragraph(
            trilingue(
                lang,
                "1. Painel EVM (Valor Agregado) & Estado da Linha de Base",
                "1. Earned Value Management (EVM) & Baseline Health",
                "1. Tableau de Bord EVM (Valeur Acquise) & État du Référentiel",
            ),
            h_style,
        )
    )
    kpi_rows = [
        [trilingue(lang, "BAC (Orçamento Aprovado)", "BAC (Approved Budget)", "BAC (Budget Approuvé)"), f"{float(evm.get('bac', 0)):,.2f} {cur}",
         trilingue(lang, "AC (Custo Real)", "AC (Actual Cost)", "CR (Coût Réel)"), f"{float(evm.get('ac', 0)):,.2f} {cur}"],
        [trilingue(lang, "EV (Valor Agregado)", "EV (Earned Value)", "VA (Valeur Acquise)"), f"{float(evm.get('ev', 0)):,.2f} {cur}",
         trilingue(lang, "EAC (Estimativa Término)", "EAC (Est. at Completion)", "EAC (Coût Est. à l'Achèvement)"), f"{float(evm.get('eac', 0)):,.2f} {cur}"],
        [trilingue(lang, "CPI (Desempenho Custo)", "CPI (Cost Performance)", "IPC (Performance Coût)"), f"{evm.get('cpi', 1.0):.2f}x",
         trilingue(lang, "SPI (Desempenho Prazo)", "SPI (Schedule Performance)", "IPD (Performance Délai)"), f"{evm.get('spi', 1.0):.2f}x"],
        [trilingue(lang, "Avanço Físico Ponderado", "Weighted Physical Progress", "Avancement Physique Pondéré"), f"{evm.get('weighted_physical_pct', 0):.1f}%",
         trilingue(lang, "TIR Simulada Pós-Desvios", "Live Post-Deviation IRR", "TRI Simulé Post-Écarts"), f"{float(impact.get('simulated_irr_pct', baseline.get('target_irr_pct', 0))):.2f}%"],
    ]
    t_kpi = Table(kpi_rows, colWidths=[4.7 * cm, 4.3 * cm, 4.7 * cm, 4.3 * cm])
    t_kpi.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.5, PARETO_LINE),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("TEXTCOLOR", (0, 0), (-1, -1), PARETO_NAVY),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    flows.extend([t_kpi, Spacer(1, 0.45 * cm)])

    # Secção 2: Curva S vectorial ReportLab
    flows.append(_build_scurve_drawing(s_curve, currency=cur, language=lang))
    flows.append(Spacer(1, 0.4 * cm))

    # Secção 3: Variância Analítica CAPEX/OPEX/PRD
    flows.append(
        Paragraph(
            trilingue(
                lang,
                "2. Controlo Analítico Previsto vs Realizado (CAPEX / OPEX / PRD)",
                "2. Analytical Cost & Revenue Control (CAPEX / OPEX / PRD)",
                "2. Contrôle Analytique Prévu vs Réalisé (CAPEX / OPEX / PRD)",
            ),
            h_style,
        )
    )
    var_hdr = [
        trilingue(lang, "Grupo", "Group", "Groupe"),
        trilingue(lang, "Código", "Code", "Code"),
        trilingue(lang, "Descrição", "Description", "Description"),
        trilingue(lang, "Orçado", "Baseline", "Budget"),
        trilingue(lang, "Realizado", "Actual", "Réalisé"),
        trilingue(lang, "Desvio %", "Variance %", "Écart %"),
    ]
    var_data = [var_hdr]
    for r in variance_items[:28]:
        var_data.append(
            [
                str(r.get("cost_group") or ""),
                str(r.get("code") or ""),
                Paragraph(str(r.get("description") or "")[:44], p_style),
                f"{float(r.get('revised_budget', 0)):,.0f}",
                f"{float(r.get('actual_amount', 0)):,.0f}",
                f"{float(r.get('variance_pct', 0)):+.1f}%",
            ]
        )
    t_var = Table(var_data, colWidths=[1.8 * cm, 2.3 * cm, 6.4 * cm, 2.6 * cm, 2.6 * cm, 2.3 * cm], repeatRows=1)
    t_var.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PARETO_NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    flows.extend([t_var, Spacer(1, 0.45 * cm)])

    # Secção 4: Covenants & Change Orders
    flows.append(
        Paragraph(
            trilingue(
                lang,
                "3. Monitorização de Covenants & Pedidos de Alteração",
                "3. Covenants Monitoring & Change Requests",
                "3. Suivi des Covenants & Demandes de Modification",
            ),
            h_style,
        )
    )
    cov_data = [[
        trilingue(lang, "Código", "Code", "Code"),
        trilingue(lang, "Regra / Covenant", "Rule / Covenant", "Règle / Covenant"),
        trilingue(lang, "Limite", "Threshold", "Seuil"),
        trilingue(lang, "Valor Actual", "Actual Value", "Valeur Actuelle"),
        trilingue(lang, "Estado", "Status", "Statut"),
    ]]
    for c_row in covenants:
        cov_data.append(
            [
                str(c_row.get("code") or ""),
                Paragraph(str(c_row.get("title") or ""), p_style),
                f"{c_row.get('operator')} {c_row.get('threshold_value')}",
                str(c_row.get("evaluated_value") if c_row.get("evaluated_value") is not None else "—"),
                str(c_row.get("status") or "compliant").upper(),
            ]
        )
    t_cov = Table(cov_data, colWidths=[3.4 * cm, 6.8 * cm, 2.5 * cm, 2.6 * cm, 2.7 * cm], repeatRows=1)
    t_cov.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PARETO_PINE_HEX)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("GRID", (0, 0), (-1, -1), 0.4, PARETO_LINE),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    flows.append(t_cov)

    if changes:
        approved_cnt = sum(1 for x in changes if x.get("status") == "approved")
        flows.append(Spacer(1, 0.35 * cm))
        flows.append(
            Paragraph(
                trilingue(
                    lang,
                    f"Change Orders registados: {len(changes)} (aprovados: {approved_cnt})",
                    f"Registered Change Orders: {len(changes)} (approved: {approved_cnt})",
                    f"Ordres de modification enregistrés : {len(changes)} (approuvés : {approved_cnt})",
                ),
                p_style,
            )
        )

    seal_hash = hashlib.sha256(
        json.dumps({"project_id": str(project.id), "evm": evm, "baseline": baseline.get("baseline_hash")}, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    flows.append(Spacer(1, 0.4 * cm))
    flows.append(
        Paragraph(
            f"<b>{trilingue(lang, 'Selo de Integridade (SHA-256)', 'Integrity Seal (SHA-256)', 'Sceau d\'Intégrité (SHA-256)')}:</b> {seal_hash} · {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            ParagraphStyle("IC_Seal", fontName="Helvetica", fontSize=7.3, textColor=colors.HexColor("#475569")),
        )
    )

    doc.build(flows, onFirstPage=_on_cover, onLaterPages=_on_cover)
    return buf.getvalue()
