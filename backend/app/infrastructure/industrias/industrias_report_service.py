"""Publicações automáticas 08h47 WAT — Índice Viabiliza+Indústrias (DST 001/2026).

Gera:
- Texto estruturado para WhatsApp / TikTok (``build_social_brief_text``).
- Boletim PDF 1 página institucional (``generate_industrias_one_page_pdf``) usando
  ``reportlab`` (já instalado no backend).
- Marcação obrigatória ``D5 · SIMULATED`` quando gerado em Sandbox (VFTA-DQ-001).
"""

from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

SIGNATORY_NAME = "Luis José João Batalha"
SIGNATORY_TITLE = "Economista — Ordem dos Economistas de Angola | Contabilista Certificado | Responsável Técnico"


def _fmt_num(val: Any, decimals: int = 2, suffix: str = "") -> str:
    if val is None:
        return "—"
    try:
        return f"{float(val):.{decimals}f}{suffix}"
    except (TypeError, ValueError):
        return "—"


def _fmt_pct_signed(val: Any) -> str:
    if val is None:
        return "—"
    try:
        num = float(val)
        return f"{num:+.2f}%"
    except (TypeError, ValueError):
        return "—"


def build_social_brief_text(result: dict[str, Any]) -> str:
    """Gera legenda curta pronta para WhatsApp / TikTok (publicação 08h47 WAT)."""
    series = result.get("series") or []
    latest = series[-1] if series else {}
    is_sandbox = result.get("dataset_env") == "sandbox" or result.get("quality_class") == "D5"

    lines = [
        "VIABILIZA+MARKETS | ÍNDICE VIABILIZA+INDÚSTRIAS (DST 001/2026)",
    ]
    if is_sandbox:
        lines.append("⚠️ SANDBOX · D5 SIMULATED — NÃO É ÍNDICE OFICIAL PUBLICADO")

    lines.extend(
        [
            f"📅 Data: {latest.get('data', '—')} · Vintage: {result.get('vintage', 'provisorio')} · Base {result.get('base_label', '2027-01')} = 100",
            f"📊 Índice Geral: {_fmt_num(latest.get('indice_geral'))} pts ({_fmt_pct_signed(latest.get('var_diaria_pct'))} dia)",
            f"   • Primário (45%): {_fmt_num(latest.get('indice_primario'))} ({_fmt_pct_signed(latest.get('var_primario_pct'))})",
            f"   • Secundário (30%): {_fmt_num(latest.get('indice_secundario'))} ({_fmt_pct_signed(latest.get('var_secundario_pct'))})",
            f"   • Terciário (25%): {_fmt_num(latest.get('indice_terciario'))} ({_fmt_pct_signed(latest.get('var_terciario_pct'))})",
            f"🏭 Capacidade média: {_fmt_num(latest.get('capacidade_media'), 1, '%')} · Taxa resposta: {_fmt_num(latest.get('taxa_resposta'), 1, '%')}",
        ]
    )

    stoppages = latest.get("stoppage_reasons") or {}
    if stoppages:
        parts = ", ".join(f"{k}: {v}" for k, v in stoppages.items())
        lines.append(f"⛔ Paragens reportadas: {parts}")

    lines.extend(
        [
            "",
            "📺 Em directo: Morning Call Original (08h00–09h15 WAT)",
            "🌐 www.viabiliza-africa.com/bolsa/industrias",
            f"✍️ {SIGNATORY_NAME} · Responsável Técnico",
        ]
    )
    return "\n".join(lines)


def generate_industrias_one_page_pdf(result: dict[str, Any]) -> bytes:
    """Gera boletim PDF institucional de 1 página (08h47 WAT) com ReportLab."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    navy = colors.HexColor("#0F2B46")
    gold = colors.HexColor("#C6A43F")
    emerald = colors.HexColor("#059669")
    amber = colors.HexColor("#B45309")
    slate = colors.HexColor("#475569")
    light_bg = colors.HexColor("#F4F6F8")
    border_c = colors.HexColor("#E2E8F0")

    series = result.get("series") or []
    latest = series[-1] if series else {}
    is_sandbox = result.get("dataset_env") == "sandbox" or result.get("quality_class") == "D5"

    # Faixa superior institucional
    c.setFillColor(navy)
    c.rect(0, height - 3.1 * cm, width, 3.1 * cm, fill=1, stroke=0)
    c.setFillColor(gold)
    c.rect(0, height - 3.22 * cm, width, 0.12 * cm, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(1.6 * cm, height - 1.3 * cm, "VIABILIZA+MARKETS  |  Índice Viabiliza+Indústrias")
    c.setFont("Helvetica", 9.5)
    c.drawString(
        1.6 * cm,
        height - 2.0 * cm,
        f"DST 001/2026  ·  Metodologia v{result.get('methodology_version', '1.0.0')}  ·  Base {result.get('base_label', '2027-01')} = 100  ·  Publicação 08h47 WAT",
    )
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(gold)
    c.drawRightString(
        width - 1.6 * cm,
        height - 2.0 * cm,
        f"Vintage: {str(result.get('vintage', 'provisorio')).upper()}  ·  {latest.get('data', '—')}",
    )

    y = height - 4.1 * cm

    # Banner Sandbox obrigatório (VFTA-DQ-001)
    if is_sandbox:
        c.setFillColor(colors.HexColor("#FEF3C7"))
        c.setStrokeColor(gold)
        c.roundRect(1.6 * cm, y - 0.8 * cm, width - 3.2 * cm, 0.9 * cm, 4, fill=1, stroke=1)
        c.setFillColor(amber)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(
            2.0 * cm,
            y - 0.48 * cm,
            "SANDBOX · D5 SIMULATED — Dados sintéticos para validação. Não constitui índice oficial publicado.",
        )
        y -= 1.5 * cm

    # 4 Cartões KPI
    card_w = (width - 3.2 * cm - 0.9 * cm) / 4.0
    card_h = 2.2 * cm
    kpis = [
        ("ÍNDICE GERAL", _fmt_num(latest.get("indice_geral")), _fmt_pct_signed(latest.get("var_diaria_pct")) + " dia", navy),
        ("PRIMÁRIO (45%)", _fmt_num(latest.get("indice_primario")), _fmt_pct_signed(latest.get("var_primario_pct")), emerald),
        ("SECUNDÁRIO (30%)", _fmt_num(latest.get("indice_secundario")), _fmt_pct_signed(latest.get("var_secundario_pct")), amber),
        ("TERCIÁRIO (25%)", _fmt_num(latest.get("indice_terciario")), _fmt_pct_signed(latest.get("var_terciario_pct")), slate),
    ]
    for i, (label, val, sub, acc) in enumerate(kpis):
        x = 1.6 * cm + i * (card_w + 0.3 * cm)
        c.setFillColor(light_bg)
        c.setStrokeColor(border_c)
        c.roundRect(x, y - card_h, card_w, card_h, 5, fill=1, stroke=1)
        c.setFillColor(acc)
        c.rect(x, y - 0.14 * cm, card_w, 0.14 * cm, fill=1, stroke=0)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawString(x + 0.3 * cm, y - 0.65 * cm, label)
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont("Helvetica-Bold", 15)
        c.drawString(x + 0.3 * cm, y - 1.38 * cm, val)
        c.setFillColor(slate)
        c.setFont("Helvetica", 8)
        c.drawString(x + 0.3 * cm, y - 1.9 * cm, sub)

    y -= card_h + 0.9 * cm

    # Indicadores operacionais & governação
    drift = result.get("chain_drift_diagnostic") or {}
    drift_txt = (
        f"{float(drift['chain_drift_points']):+.2f} pts"
        if drift.get("available") and drift.get("chain_drift_points") is not None
        else "N/D"
    )
    alerts = result.get("alert_summary") or {}
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(1.6 * cm, y, "Indicadores de Qualidade & Governação (VFTA-DQ-001)")
    y -= 0.55 * cm
    c.setFont("Helvetica", 9)
    c.setFillColor(slate)
    c.drawString(
        1.6 * cm,
        y,
        f"Capacidade média: {_fmt_num(latest.get('capacidade_media'), 1, '%')}   |   "
        f"Taxa resposta: {_fmt_num(latest.get('taxa_resposta'), 1, '%')}   |   "
        f"Empresas incluídas: {latest.get('n_empresas_incluidas', latest.get('n_empresas_respondentes', 0))}   |   "
        f"Chain drift: {drift_txt}",
    )
    if alerts:
        y -= 0.45 * cm
        c.drawString(
            1.6 * cm,
            y,
            f"Semáforo acumulado — Verde: {alerts.get('verde', 0)}  ·  Amarelo: {alerts.get('amarelo', 0)}  ·  "
            f"Vermelho: {alerts.get('vermelho', 0)}  ·  Outliers >20%: {alerts.get('outliers', 0)}  ·  "
            f"Retomas Q=0: {alerts.get('retomas_pos_paragem', 0)}",
        )
    y -= 0.9 * cm

    # Tabela dos últimos 12 dias úteis
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(1.6 * cm, y, "Série Diária Recente (até 12 dias úteis)")
    y -= 0.6 * cm

    col_x = [1.6, 4.1, 6.4, 8.6, 10.9, 13.2, 15.5, 17.6]
    headers = ["Data", "Geral", "Var.%", "Prim.", "Sec.", "Terc.", "Cap.%", "Resp."]
    c.setFillColor(navy)
    c.rect(1.6 * cm, y - 0.15 * cm, width - 3.2 * cm, 0.58 * cm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 7.8)
    for hx, htxt in zip(col_x, headers):
        c.drawString(hx * cm, y + 0.04 * cm, htxt)
    y -= 0.58 * cm

    recent = series[-12:]
    c.setFont("Helvetica", 7.8)
    for idx, row in enumerate(reversed(recent)):
        if idx % 2 == 0:
            c.setFillColor(light_bg)
            c.rect(1.6 * cm, y - 0.12 * cm, width - 3.2 * cm, 0.48 * cm, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#0F172A"))
        vals = [
            str(row.get("data", "—")),
            _fmt_num(row.get("indice_geral")),
            _fmt_pct_signed(row.get("var_diaria_pct")),
            _fmt_num(row.get("indice_primario")),
            _fmt_num(row.get("indice_secundario")),
            _fmt_num(row.get("indice_terciario")),
            _fmt_num(row.get("capacidade_media"), 1, "%"),
            f"{row.get('n_empresas_respondentes', 0)}/{row.get('n_empresas_activas', 0)}",
        ]
        for vx, vtxt in zip(col_x, vals):
            c.drawString(vx * cm, y + 0.04 * cm, vtxt)
        y -= 0.48 * cm

    # Rodapé & Assinatura institucional
    c.setStrokeColor(border_c)
    c.line(1.6 * cm, 2.8 * cm, width - 1.6 * cm, 2.8 * cm)
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(1.6 * cm, 2.25 * cm, SIGNATORY_NAME)
    c.setFillColor(slate)
    c.setFont("Helvetica", 7.5)
    c.drawString(1.6 * cm, 1.8 * cm, SIGNATORY_TITLE)
    c.drawString(
        1.6 * cm,
        1.3 * cm,
        "Viabiliza+Africa · Conformidade Lei n.º 22/11 (APD Angola) · Regra de supressão k ≥ 5 · www.viabiliza-africa.com/bolsa/industrias",
    )

    c.showPage()
    c.save()
    return buf.getvalue()
