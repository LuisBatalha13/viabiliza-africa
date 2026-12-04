"""Gerador PDF oficial do ViabilizA+ Validation Lab (Model Validation Report)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import io
import json
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_NAVY = colors.HexColor("#0B2265")
_GOLD = colors.HexColor("#F5A623")
_EMERALD = colors.HexColor("#047857")
_EMERALD_BG = colors.HexColor("#ECFDF5")
_AMBER = colors.HexColor("#B45309")
_AMBER_BG = colors.HexColor("#FFFBEB")
_RED = colors.HexColor("#B91C1C")
_RED_BG = colors.HexColor("#FEF2F2")
_SLATE_BG = colors.HexColor("#F8FAFC")
_BORDER = colors.HexColor("#CBD5E1")
_DARK = colors.HexColor("#0F172A")
_MUTED = colors.HexColor("#475569")


def _esc(val: Any) -> str:
    return escape(str(val or ""))


def _fmt_num(val: Any, suffix: str = "") -> str:
    if val is None:
        return "—"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return _esc(val)
    if abs(num) >= 1_000_000:
        return f"{num:,.0f}{suffix}".replace(",", " ")
    if abs(num) >= 100:
        return f"{num:,.2f}{suffix}".replace(",", " ")
    return f"{num:.2f}{suffix}"


def _derive_module_scores(run: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Deriva métricas agregadas por módulo caso o registo venha apenas da BD."""
    existing = run.get("module_scores")
    if isinstance(existing, dict) and existing:
        return existing

    grouped: dict[str, list[dict[str, Any]]] = {}
    for d in run.get("details") or []:
        mod = str(d.get("model_type") or "OTHER")
        grouped.setdefault(mod, []).append(d)

    out: dict[str, dict[str, Any]] = {}
    for mod, rows in grouped.items():
        avg_acc = round(sum(float(r.get("accuracy_pct") or 0.0) for r in rows) / max(1, len(rows)), 2)
        tol = float(rows[0].get("tolerance_pct") or 5.0)
        passed = all(bool(r.get("passed")) for r in rows)
        out[mod] = {"accuracy_pct": avg_acc, "tolerance_pct": tol, "passed": passed}
    return out


def _payload_sha256(run: dict[str, Any]) -> str:
    canonical = {
        "validation_id": str(run.get("validation_id") or ""),
        "company_name": run.get("company_name"),
        "overall_accuracy": run.get("overall_accuracy"),
        "certification_status": run.get("certification_status"),
        "details": [
            {
                "m": d.get("model_type"),
                "k": d.get("metric_name"),
                "v": d.get("viabiliza_value"),
                "r": d.get("reference_value"),
                "e": d.get("external_value"),
            }
            for d in (run.get("details") or [])
        ],
    }
    raw = json.dumps(canonical, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:24].upper()


def generate_validation_report_pdf(run: dict[str, Any], *, language: str = "pt") -> bytes:
    """Gera o Relatório Oficial do ViabilizA+ Model Validation Lab em PDF (A4)."""
    is_en = (language or "pt").lower().startswith("en")
    company = str(run.get("company_name") or "Empresa")
    snap = run.get("input_snapshot") or {}
    currency = str(snap.get("currency") or "AOA")
    cert_status = str(run.get("certification_status") or "PASSED").upper()
    overall_acc = float(run.get("overall_accuracy") or 0.0)
    grade_label = str(run.get("grade_label") or "Excelente")
    ref_engine = str(run.get("reference_engine") or "clean_room_python")
    vid = str(run.get("validation_id") or "N/A")
    vdate = str(run.get("validation_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))[:19].replace("T", " ")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.6 * cm,
        title=f"ViabilizA+ Validation Report — {company}",
        author="ViabilizA+ África · Validation Lab",
    )

    styles = getSampleStyleSheet()
    s_tag = ParagraphStyle("ValTag", parent=styles["Normal"], fontSize=8.5, textColor=_GOLD, fontName="Helvetica-Bold", spaceAfter=3)
    s_title = ParagraphStyle("ValTitle", parent=styles["Title"], fontSize=18, leading=22, textColor=colors.white, fontName="Helvetica-Bold", alignment=0, spaceAfter=4)
    s_sub = ParagraphStyle("ValSub", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#CBD5E1"))
    s_h2 = ParagraphStyle("ValH2", parent=styles["Heading2"], fontSize=11, leading=14, textColor=_NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=5)
    s_body = ParagraphStyle("ValBody", parent=styles["Normal"], fontSize=8.8, leading=12.5, textColor=_DARK, spaceAfter=4)
    s_small = ParagraphStyle("ValSmall", parent=styles["Normal"], fontSize=7.8, leading=10.5, textColor=_MUTED)

    story: list[Any] = []

    # ── Header Banner ──────────────────────────────────────────────────────────
    hdr_rows = [
        [
            [
                Paragraph("VIABILIZA+ ÁFRICA · MODEL VALIDATION LAB", s_tag),
                Paragraph("MODEL VALIDATION REPORT" if is_en else "RELATÓRIO DE VALIDAÇÃO ECONOMÉTRICA", s_title),
                Paragraph(
                    f"{'Independent & Reproducible Audit Benchmark' if is_en else 'Auditoria Independente e Reprodutibilidade Econométrica'} · { _esc(company) }",
                    s_sub,
                ),
            ]
        ]
    ]
    hdr_tbl = Table(hdr_rows, colWidths=[doc.width])
    hdr_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 14),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # ── Metadata + Certification Stamp ─────────────────────────────────────────
    if cert_status == "CERTIFIED":
        badge_fg, badge_bg = _EMERALD, _EMERALD_BG
        badge_text = "VIABILIZA CERTIFIED"
    elif cert_status == "PASSED":
        badge_fg, badge_bg = _AMBER, _AMBER_BG
        badge_text = "PASSED"
    else:
        badge_fg, badge_bg = _RED, _RED_BG
        badge_text = "REVIEW MODEL"

    meta_left = [
        Paragraph(f"<b>{'Entity / Project' if is_en else 'Empresa / Projeto'}:</b> {_esc(company)}", s_body),
        Paragraph(f"<b>{'Validation Date' if is_en else 'Data da Auditoria'}:</b> {_esc(vdate)}", s_body),
        Paragraph(f"<b>{'Reference Engine' if is_en else 'Motor de Referência'}:</b> {_esc(ref_engine)} · {'Currency' if is_en else 'Moeda'}: {_esc(currency)}", s_body),
        Paragraph(f"<b>Audit ID:</b> <font name='Courier'>{_esc(vid)}</font>", s_small),
    ]
    cert_right = [
        Paragraph(
            f"<font color='{badge_fg.hexval()}'><b>{badge_text}</b></font>",
            ParagraphStyle("CertLbl", parent=styles["Normal"], fontSize=11, fontName="Helvetica-Bold", alignment=1, spaceAfter=4),
        ),
        Paragraph(
            f"<b>{overall_acc:.2f}%</b>",
            ParagraphStyle("CertPct", parent=styles["Normal"], fontSize=20, leading=24, textColor=_NAVY, fontName="Helvetica-Bold", alignment=1, spaceAfter=2),
        ),
        Paragraph(
            f"{'Overall Accuracy' if is_en else 'Convergência Global'} · {_esc(grade_label)}",
            ParagraphStyle("CertGr", parent=styles["Normal"], fontSize=8.2, textColor=_MUTED, alignment=1),
        ),
    ]

    top_tbl = Table([[meta_left, cert_right]], colWidths=[doc.width * 0.65, doc.width * 0.35])
    top_tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (0, 0), _SLATE_BG),
                ("BACKGROUND", (1, 0), (1, 0), badge_bg),
                ("BOX", (0, 0), (0, 0), 0.6, _BORDER),
                ("BOX", (1, 0), (1, 0), 1.2, badge_fg),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(top_tbl)
    story.append(Spacer(1, 0.3 * cm))

    # ── Module Scorecard ───────────────────────────────────────────────────────
    story.append(Paragraph("1. Module Validation Summary" if is_en else "1. Resumo de Convergência por Módulo", s_h2))
    mod_scores = _derive_module_scores(run)
    mod_headers = [
        "Module" if is_en else "Módulo",
        "Accuracy (%)" if is_en else "Exatidão (%)",
        "Tolerance" if is_en else "Tolerância",
        "Status" if is_en else "Estado",
    ]
    mod_rows: list[list[Any]] = [mod_headers]
    for mod, info in mod_scores.items():
        passed = bool(info.get("passed"))
        mod_rows.append(
            [
                _esc(mod),
                f"{float(info.get('accuracy_pct') or 0.0):.2f}%",
                f"< {float(info.get('tolerance_pct') or 5.0):.1f}%",
                "PASS" if passed else "REVIEW",
            ]
        )

    mod_tbl = Table(mod_rows, colWidths=[doc.width * 0.30, doc.width * 0.24, doc.width * 0.24, doc.width * 0.22])
    mod_style = [
        ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.6),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _SLATE_BG]),
    ]
    for idx, (_, info) in enumerate(mod_scores.items(), start=1):
        passed = bool(info.get("passed"))
        mod_style.append(("TEXTCOLOR", (3, idx), (3, idx), _EMERALD if passed else _RED))
        mod_style.append(("FONTNAME", (3, idx), (3, idx), "Helvetica-Bold"))
    mod_tbl.setStyle(TableStyle(mod_style))
    story.append(mod_tbl)

    # ── Detailed Metrics Table ─────────────────────────────────────────────────
    story.append(Paragraph("2. Metric-by-Metric Reconciliation" if is_en else "2. Reconciliação Detalhada de Métricas", s_h2))
    det_headers = [
        "Module" if is_en else "Módulo",
        "Metric" if is_en else "Métrica",
        "ViabilizA+",
        "Reference" if is_en else "Referência",
        "External CSV" if is_en else "CSV Externo",
        "Var (%)" if is_en else "Desvio",
        "Status" if is_en else "Estado",
    ]
    det_rows: list[list[Any]] = [det_headers]
    details = run.get("details") or []
    for d in details:
        is_pct = str(d.get("metric_name") or "").endswith("_pct")
        suf = "%" if is_pct else ""
        passed = bool(d.get("passed"))
        det_rows.append(
            [
                _esc(d.get("model_type")),
                _esc(str(d.get("metric_name") or "").replace("_", " ")),
                _fmt_num(d.get("viabiliza_value"), suf),
                _fmt_num(d.get("reference_value"), suf),
                _fmt_num(d.get("external_value"), suf),
                f"{float(d.get('variance_pct') or 0.0):.2f}%",
                "PASS" if passed else "REVIEW",
            ]
        )

    col_w = [
        doc.width * 0.12,
        doc.width * 0.24,
        doc.width * 0.16,
        doc.width * 0.16,
        doc.width * 0.14,
        doc.width * 0.09,
        doc.width * 0.09,
    ]
    det_tbl = Table(det_rows, colWidths=col_w, repeatRows=1)
    det_style = [
        ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.6),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("ALIGN", (6, 0), (6, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.35, _BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _SLATE_BG]),
    ]
    for idx, d in enumerate(details, start=1):
        passed = bool(d.get("passed"))
        det_style.append(("TEXTCOLOR", (6, idx), (6, idx), _EMERALD if passed else _RED))
        det_style.append(("FONTNAME", (6, idx), (6, idx), "Helvetica-Bold"))
    det_tbl.setStyle(TableStyle(det_style))
    story.append(det_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # ── Conclusion & Reproducibility Audit Trail ───────────────────────────────
    story.append(Paragraph("3. Audit Conclusion & Reproducibility Seal" if is_en else "3. Conclusão de Auditoria & Selo de Reprodutibilidade", s_h2))
    if is_en:
        conclusion = (
            f"The financial models generated by ViabilizA+ for <b>{_esc(company)}</b> achieved "
            f"<b>{overall_acc:.2f}%</b> convergence against independent econometric reference scripts "
            f"(Clean-Room Python / Stata .do / R / EViews / Gretl). Status: <b>{badge_text}</b> ({_esc(grade_label)})."
        )
    else:
        conclusion = (
            f"Os resultados produzidos pelo motor ViabilizA+ para <b>{_esc(company)}</b> apresentam "
            f"<b>{overall_acc:.2f}%</b> de convergência com modelos econométricos independentes "
            f"(Clean-Room Python / Stata .do / R / EViews / Gretl). Classificação: <b>{badge_text}</b> ({_esc(grade_label)})."
        )
    story.append(Paragraph(conclusion, s_body))
    story.append(
        Paragraph(
            f"<b>SHA-256 Audit Seal:</b> <font name='Courier'>{_payload_sha256(run)}</font> · "
            f"ViabilizA+ África (www.viabiliza-africa.com)",
            s_small,
        )
    )

    doc.build(story)
    return buf.getvalue()
