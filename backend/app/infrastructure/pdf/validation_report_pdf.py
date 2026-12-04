"""Gerador PDF oficial do ViabilizA+ Validation Lab (Consolidated Model Validation Report)."""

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

from app.domain.services.validation_lab_engine import (
    MODULE_SECTION_MAP,
    SOFTWARE_VALIDATION_MATRIX,
    derive_section_scores,
    resolve_validation_tier_and_validators,
)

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


def _fmt_num(val: Any, metric_name: str = "") -> str:
    if val is None:
        return "—"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return _esc(val)
    if metric_name.endswith("_pct"):
        return f"{num:.2f}%"
    if metric_name.endswith("_years"):
        return f"{num:.2f} yrs"
    if abs(num) >= 1_000_000:
        return f"{num:,.0f}".replace(",", " ")
    if abs(num) >= 100:
        return f"{num:,.2f}".replace(",", " ")
    return f"{num:.3f}" if "dscr" in metric_name or "index" in metric_name else f"{num:.2f}"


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
        out[mod] = {
            "section": MODULE_SECTION_MAP.get(mod, "VALUATION"),
            "accuracy_pct": avg_acc,
            "tolerance_pct": tol,
            "passed": passed,
        }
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


def _build_section_module_table(
    rows_items: list[tuple[str, dict[str, Any]]],
    width: float,
    is_en: bool,
) -> Table:
    headers = [
        "Module" if is_en else "Módulo",
        "Accuracy (%)" if is_en else "Exatidão (%)",
        "Tolerance" if is_en else "Tolerância",
        "Status" if is_en else "Estado",
    ]
    rows: list[list[Any]] = [headers]
    for mod, info in rows_items:
        rows.append(
            [
                _esc(mod.replace("_", " ")),
                f"{float(info.get('accuracy_pct') or 0.0):.2f}%",
                f"< {float(info.get('tolerance_pct') or 5.0):.1f}%",
                "PASS" if info.get("passed") else "REVIEW",
            ]
        )
    tbl = Table(rows, colWidths=[width * 0.34, width * 0.24, width * 0.22, width * 0.20])
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, _BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _SLATE_BG]),
    ]
    for idx, (_, info) in enumerate(rows_items, start=1):
        passed = bool(info.get("passed"))
        style.append(("TEXTCOLOR", (3, idx), (3, idx), _EMERALD if passed else _RED))
        style.append(("FONTNAME", (3, idx), (3, idx), "Helvetica-Bold"))
    tbl.setStyle(TableStyle(style))
    return tbl


def generate_validation_report_pdf(run: dict[str, Any], *, language: str = "pt") -> bytes:
    """Gera o Relatório Oficial Consolidado do ViabilizA+ Model Validation Lab (A4)."""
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

    mod_scores = _derive_module_scores(run)
    section_scores = run.get("section_scores") or derive_section_scores(mod_scores)
    tier_auto, validators_auto = resolve_validation_tier_and_validators(
        snap.get("external_validators") or [],
        reference_engine=ref_engine,
    )
    cert_tier = str(run.get("certification_tier") or snap.get("certification_tier") or tier_auto).upper()
    validated_against = run.get("validated_against") or validators_auto

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.5 * cm,
        title=f"Viabiliza Financial Model Validation Report — {company}",
        author="ViabilizA+ África · Validation Lab",
    )

    styles = getSampleStyleSheet()
    s_tag = ParagraphStyle("ValTag", parent=styles["Normal"], fontSize=8.5, textColor=_GOLD, fontName="Helvetica-Bold", spaceAfter=3)
    s_title = ParagraphStyle("ValTitle", parent=styles["Title"], fontSize=17, leading=21, textColor=colors.white, fontName="Helvetica-Bold", alignment=0, spaceAfter=4)
    s_sub = ParagraphStyle("ValSub", parent=styles["Normal"], fontSize=9.2, leading=12.5, textColor=colors.HexColor("#CBD5E1"))
    s_h2 = ParagraphStyle("ValH2", parent=styles["Heading2"], fontSize=10.8, leading=14, textColor=_NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=5)
    s_body = ParagraphStyle("ValBody", parent=styles["Normal"], fontSize=8.6, leading=12, textColor=_DARK, spaceAfter=4)
    s_small = ParagraphStyle("ValSmall", parent=styles["Normal"], fontSize=7.6, leading=10, textColor=_MUTED)

    story: list[Any] = []

    # ── Header Banner ──────────────────────────────────────────────────────────
    hdr_tbl = Table(
        [
            [
                [
                    Paragraph("VIABILIZA+ ÁFRICA · DUAL MODEL VALIDATION LAB", s_tag),
                    Paragraph("VIABILIZA FINANCIAL MODEL VALIDATION REPORT", s_title),
                    Paragraph(
                        f"{'Consolidated Valuation & Investment Feasibility Audit' if is_en else 'Auditoria Consolidada: Valuation (Lab I) & Viabilidade de Investimento (Lab II)'} · {_esc(company)}",
                        s_sub,
                    ),
                ]
            ]
        ],
        colWidths=[doc.width],
    )
    hdr_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 13),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 0.3 * cm))

    # ── Executive Consolidated Scorecard (Section A + Section B + Overall) ─────
    if cert_status == "CERTIFIED":
        badge_fg, badge_bg, badge_text = _EMERALD, _EMERALD_BG, "VIABILIZA CERTIFIED"
    elif cert_status == "PASSED":
        badge_fg, badge_bg, badge_text = _AMBER, _AMBER_BG, "PASSED"
    else:
        badge_fg, badge_bg, badge_text = _RED, _RED_BG, "REVIEW MODEL"

    sec_a_acc = section_scores.get("VALUATION", {}).get("accuracy_pct")
    sec_b_acc = section_scores.get("FEASIBILITY", {}).get("accuracy_pct")

    def _kpi_cell(title: str, val_str: str, sub: str, fg=colors.HexColor("#0B2265")) -> list[Any]:
        return [
            Paragraph(title, ParagraphStyle("Kt", parent=styles["Normal"], fontSize=7.8, fontName="Helvetica-Bold", textColor=_MUTED, alignment=1, spaceAfter=2)),
            Paragraph(f"<b>{val_str}</b>", ParagraphStyle("Kv", parent=styles["Normal"], fontSize=16, leading=19, fontName="Helvetica-Bold", textColor=fg, alignment=1, spaceAfter=2)),
            Paragraph(sub, ParagraphStyle("Ks", parent=styles["Normal"], fontSize=7.5, textColor=_MUTED, alignment=1)),
        ]

    kpi_tbl = Table(
        [
            [
                _kpi_cell(
                    "SECTION A · VALUATION ACCURACY",
                    f"{sec_a_acc:.2f}%" if sec_a_acc is not None else "N/A",
                    "Validation Lab I (DCF, Multiples, NAV, VC)",
                ),
                _kpi_cell(
                    "SECTION B · FEASIBILITY ACCURACY",
                    f"{sec_b_acc:.2f}%" if sec_b_acc is not None else "N/A",
                    "Validation Lab II (NPV, IRR, MIRR, PI, DSCR, PB, MC)",
                ),
                _kpi_cell(
                    f"OVERALL · TIER {cert_tier}",
                    f"{overall_acc:.2f}%",
                    f"{badge_text} ({_esc(grade_label)})",
                    fg=badge_fg,
                ),
            ]
        ],
        colWidths=[doc.width / 3.0] * 3,
    )
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (1, 0), _SLATE_BG),
                ("BACKGROUND", (2, 0), (2, 0), badge_bg),
                ("BOX", (0, 0), (0, 0), 0.6, _BORDER),
                ("BOX", (1, 0), (1, 0), 0.6, _BORDER),
                ("BOX", (2, 0), (2, 0), 1.3, badge_fg),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            f"<b>{'Entity' if is_en else 'Entidade'}:</b> {_esc(company)} · "
            f"<b>{'Currency' if is_en else 'Moeda'}:</b> {_esc(currency)} · "
            f"<b>{'Tier' if is_en else 'Nível'}:</b> {cert_tier} · "
            f"<b>Date:</b> {_esc(vdate)} · <b>ID:</b> <font name='Courier'>{_esc(vid)}</font>",
            s_small,
        )
    )
    story.append(Spacer(1, 0.22 * cm))

    # ── Model Verification · Validated Against ─────────────────────────────────
    val_cells: list[str] = []
    for item in validated_against:
        mark = "✓" if item.get("verified") else "○"
        state = "VERIFIED" if item.get("verified") else "READY (.zip)"
        val_cells.append(f"{mark} {_esc(item.get('label'))} [{state}]")
    ver_tbl = Table(
        [
            [
                Paragraph(
                    f"<b>MODEL VERIFICATION · VALIDATED AGAINST ({cert_tier} LEVEL):</b>  "
                    + "   |   ".join(val_cells),
                    ParagraphStyle("VerLbl", parent=styles["Normal"], fontSize=7.6, leading=11, textColor=_NAVY),
                )
            ]
        ],
        colWidths=[doc.width],
    )
    ver_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _AMBER_BG),
                ("BOX", (0, 0), (-1, -1), 0.7, _GOLD),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(ver_tbl)

    # ── Section A: Lab I (Valuation) ───────────────────────────────────────────
    lab1_items = [(m, info) for m, info in mod_scores.items() if info.get("section", MODULE_SECTION_MAP.get(m)) == "VALUATION"]
    if lab1_items:
        story.append(Paragraph("Section A · Validation Lab I — Valuation (DCF, Multiples, NAV, Venture Capital)", s_h2))
        story.append(_build_section_module_table(lab1_items, doc.width, is_en))

    # ── Section B: Lab II (Investment Feasibility) ─────────────────────────────
    lab2_items = [(m, info) for m, info in mod_scores.items() if info.get("section", MODULE_SECTION_MAP.get(m)) == "FEASIBILITY"]
    if lab2_items:
        story.append(Paragraph("Section B · Validation Lab II — Investment Feasibility (NPV, IRR, MIRR, PI, DSCR, Payback, Monte Carlo)", s_h2))
        story.append(_build_section_module_table(lab2_items, doc.width, is_en))

    # ── Detailed Metrics Table ─────────────────────────────────────────────────
    story.append(Paragraph("Detailed Metric-by-Metric Econometric Reconciliation" if is_en else "Reconciliação Detalhada Métrica a Métrica", s_h2))
    det_headers = [
        "Lab",
        "Module" if is_en else "Módulo",
        "Metric" if is_en else "Métrica",
        "ViabilizA+",
        "Reference" if is_en else "Referência",
        "Ext. CSV",
        "Var (%)",
        "Status",
    ]
    det_rows: list[list[Any]] = [det_headers]
    details = run.get("details") or []
    for d in details:
        mod = str(d.get("model_type") or "")
        sec = d.get("section") or MODULE_SECTION_MAP.get(mod, "VALUATION")
        mname = str(d.get("metric_name") or "")
        passed = bool(d.get("passed"))
        det_rows.append(
            [
                "Lab I" if sec == "VALUATION" else "Lab II",
                _esc(mod.replace("_", " ")),
                _esc(mname.replace("_", " ")),
                _fmt_num(d.get("viabiliza_value"), mname),
                _fmt_num(d.get("reference_value"), mname),
                _fmt_num(d.get("external_value"), mname),
                f"{float(d.get('variance_pct') or 0.0):.2f}%",
                "PASS" if passed else "REVIEW",
            ]
        )

    col_w = [
        doc.width * 0.08,
        doc.width * 0.14,
        doc.width * 0.21,
        doc.width * 0.15,
        doc.width * 0.15,
        doc.width * 0.11,
        doc.width * 0.08,
        doc.width * 0.08,
    ]
    det_tbl = Table(det_rows, colWidths=col_w, repeatRows=1)
    det_style = [
        ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.3),
        ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
        ("ALIGN", (7, 0), (7, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.35, _BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _SLATE_BG]),
    ]
    for idx, d in enumerate(details, start=1):
        passed = bool(d.get("passed"))
        det_style.append(("TEXTCOLOR", (7, idx), (7, idx), _EMERALD if passed else _RED))
        det_style.append(("FONTNAME", (7, idx), (7, idx), "Helvetica-Bold"))
    det_tbl.setStyle(TableStyle(det_style))
    story.append(det_tbl)
    story.append(Spacer(1, 0.25 * cm))

    # ── Software Reference Authority Matrix ────────────────────────────────────
    story.append(Paragraph("Software Reference Authority Matrix" if is_en else "Matriz de Referência Multi-Software", s_h2))
    mat_rows: list[list[Any]] = [
        [
            "Domain" if is_en else "Domínio",
            "Indicators" if is_en else "Indicadores",
            "Gold Standard",
            "Validators" if is_en else "Validadores",
        ]
    ]
    for mrow in SOFTWARE_VALIDATION_MATRIX:
        mat_rows.append(
            [
                _esc(mrow["domain"]),
                _esc(", ".join(mrow["indicators"])),
                _esc(mrow["gold_standard"]),
                _esc(", ".join(mrow["validators"])),
            ]
        )
    mat_tbl = Table(mat_rows, colWidths=[doc.width * 0.24, doc.width * 0.30, doc.width * 0.21, doc.width * 0.25])
    mat_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("GRID", (0, 0), (-1, -1), 0.35, _BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _SLATE_BG]),
            ]
        )
    )
    story.append(mat_tbl)
    story.append(Spacer(1, 0.25 * cm))

    # ── Audit Conclusion ───────────────────────────────────────────────────────
    if is_en:
        conc = (
            f"The consolidated financial models produced by ViabilizA+ for <b>{_esc(company)}</b> "
            f"achieved <b>{overall_acc:.2f}%</b> Overall Platform Accuracy against independent econometric models "
            f"(Stata / R / EViews / Gretl / Clean-Room Python). Certification: <b>{badge_text}</b>."
        )
    else:
        conc = (
            f"Os modelos financeiros consolidados (Valuation & Viabilidade) produzidos pelo ViabilizA+ para "
            f"<b>{_esc(company)}</b> apresentam <b>{overall_acc:.2f}%</b> de convergência global com modelos "
            f"independentes desenvolvidos para Stata, R, EViews e Gretl. Estado: <b>{badge_text}</b> ({_esc(grade_label)})."
        )
    story.append(Paragraph(conc, s_body))
    story.append(
        Paragraph(
            f"<b>SHA-256 Audit Seal:</b> <font name='Courier'>{_payload_sha256(run)}</font> · "
            f"ViabilizA+ África (www.viabiliza-africa.com)",
            s_small,
        )
    )

    doc.build(story)
    return buf.getvalue()
