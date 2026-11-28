"""Gráficos vetoriais nativos ReportLab harmonizados por tema editorial (V2.0)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String, Wedge
from reportlab.lib import colors

if TYPE_CHECKING:
    from app.infrastructure.pdf.report_themes import ReportTheme

NAVY = colors.HexColor("#0B1E3D")
EMERALD = colors.HexColor("#0D9488")
EMERALD_SOFT = colors.HexColor("#CCFBF1")
SLATE = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#94A3B8")
GRID_COLOR = colors.HexColor("#E2E8F0")
GOLD = colors.HexColor("#D97706")
ROSE = colors.HexColor("#DC2626")
ROSE_SOFT = colors.HexColor("#FEE2E2")
BG_CARD = colors.HexColor("#F8FAFC")

PALETTE = [
    colors.HexColor("#0B1E3D"),
    colors.HexColor("#0D9488"),
    colors.HexColor("#2563EB"),
    colors.HexColor("#D97706"),
    colors.HexColor("#64748B"),
    colors.HexColor("#7C3AED"),
]


def _resolve_chart_colors(theme: ReportTheme | None) -> dict:
    if theme is None:
        return {
            "primary": NAVY,
            "accent": EMERALD,
            "accent_soft": EMERALD_SOFT,
            "secondary": GOLD,
            "muted": SLATE,
            "muted_light": SLATE_LIGHT,
            "grid": GRID_COLOR,
            "danger": ROSE,
            "danger_soft": ROSE_SOFT,
            "bg": BG_CARD,
            "palette": PALETTE,
        }
    return {
        "primary": theme.primary,
        "accent": theme.accent_secondary if theme.key == "classic" else theme.accent,
        "accent_soft": theme.soft_positive,
        "secondary": theme.accent if theme.key == "classic" else theme.accent_secondary,
        "muted": theme.text_muted,
        "muted_light": theme.border,
        "grid": theme.border_light,
        "danger": theme.danger,
        "danger_soft": theme.soft_danger,
        "bg": theme.bg_card,
        "palette": theme.chart_palette,
    }


def _fmt_compact(val: float) -> str:
    abs_v = abs(val)
    sign = "-" if val < 0 else ""
    if abs_v >= 1_000_000_000:
        return f"{sign}{abs_v / 1_000_000_000:.1f}B"
    if abs_v >= 1_000_000:
        return f"{sign}{abs_v / 1_000_000:.1f}M"
    if abs_v >= 1_000:
        return f"{sign}{abs_v / 1_000:.0f}k"
    return f"{val:.0f}"


def build_revenue_opex_ebitda_chart(
    years: list[int],
    revenues: list[float],
    opex: list[float],
    ebitda: list[float],
    currency: str = "AOA",
    width: float = 490,
    height: float = 165,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 1: Evolução de Receitas, OPEX e EBITDA (Barras Agrupadas + Margem %)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(12, height - 16, f"Evolução Operacional: Receitas, OPEX e EBITDA ({currency})", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    leg_items = [("Receitas", c["primary"]), ("OPEX", c["muted_light"]), ("EBITDA", c["accent"]), ("Margem %", c["secondary"])]
    lx = width - 220
    for lbl, col in leg_items:
        d.add(Rect(lx, height - 15, 7, 7, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(lx + 10, height - 14.5, lbl, fontName="Helvetica", fontSize=6.8, fillColor=c["muted"]))
        lx += 54

    n = min(len(years), len(revenues), len(opex), len(ebitda))
    if n <= 0:
        d.add(String(width / 2 - 45, height / 2, "Sem dados operacionais", fontName="Helvetica", fontSize=8, fillColor=c["muted"]))
        return d

    px0, py0, pw, ph = 46, 26, width - 86, height - 52
    all_vals = list(revenues[:n]) + list(opex[:n]) + list(ebitda[:n]) + [0.0]
    vmin, vmax = min(all_vals), max(all_vals)
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin

    def y_map(v: float) -> float:
        return py0 + ((v - vmin) / span) * ph

    y_zero = y_map(0.0)
    for i in range(5):
        frac = i / 4.0
        yv = vmin + frac * span
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.5))
        d.add(String(px0 - 4, yp - 2.5, _fmt_compact(yv), fontName="Helvetica", fontSize=6.5, fillColor=c["muted"], textAnchor="end"))
    d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=c["muted"], strokeWidth=0.8))

    group_w = pw / n
    bar_w = max(5.0, min(14.0, (group_w * 0.72) / 3.0))
    margin_pts: list[tuple[float, float, float]] = []

    for i in range(n):
        cx = px0 + (i + 0.5) * group_w
        series_vals = [(revenues[i], c["primary"]), (opex[i], c["muted_light"]), (ebitda[i], c["accent"] if ebitda[i] >= 0 else c["danger"])]
        start_bx = cx - 1.5 * bar_w - 1.5
        for j, (val, col) in enumerate(series_vals):
            bx = start_bx + j * (bar_w + 1.5)
            yv = y_map(val)
            by = min(y_zero, yv)
            bh = max(0.5, abs(yv - y_zero))
            d.add(Rect(bx, by, bar_w, bh, fillColor=col, strokeColor=col, strokeWidth=0))
        d.add(String(cx, py0 - 11, f"Ano {years[i]}", fontName="Helvetica", fontSize=6.8, fillColor=c["primary"], textAnchor="middle"))

        margin = (ebitda[i] / revenues[i] * 100.0) if revenues[i] > 0 else 0.0
        clamped_m = max(-50.0, min(100.0, margin))
        my = py0 + ((clamped_m + 50.0) / 150.0) * ph
        margin_pts.append((cx, my, margin))

    for i in range(len(margin_pts) - 1):
        d.add(Line(margin_pts[i][0], margin_pts[i][1], margin_pts[i + 1][0], margin_pts[i + 1][1], strokeColor=c["secondary"], strokeWidth=1.4))
    for cx, my, mval in margin_pts:
        d.add(Circle(cx, my, 2.3, fillColor=c["secondary"], strokeColor=colors.white, strokeWidth=0.5))
        d.add(String(cx, my + 5, f"{mval:.0f}%", fontName="Helvetica-Bold", fontSize=6, fillColor=c["secondary"], textAnchor="middle"))

    return d


def build_capex_donut_chart(
    slices: list[tuple[str, float]],
    currency: str = "AOA",
    width: float = 235,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 2: Composição do CAPEX por Categoria (Gráfico de Rosca/Donut)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Composição do CAPEX", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    valid = [(lbl[:18], max(0.0, float(v))) for lbl, v in slices if float(v) > 0]
    total = sum(v for _, v in valid)
    if total <= 0:
        d.add(String(width / 2, height / 2, "Sem CAPEX registado", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    cx, cy, r_out, r_in = 62, height / 2 - 6, 44, 24
    start_ang = 90.0
    palette = c["palette"]
    for idx, (lbl, val) in enumerate(valid[:6]):
        sweep = (val / total) * 360.0
        col = palette[idx % len(palette)]
        d.add(Wedge(cx, cy, r_out, start_ang - sweep, start_ang, fillColor=col, strokeColor=colors.white, strokeWidth=0.8))
        ly = height - 34 - idx * 18
        d.add(Rect(120, ly, 7, 7, fillColor=col, strokeColor=col, strokeWidth=0))
        pct = (val / total) * 100.0
        d.add(String(131, ly + 1, f"{lbl}", fontName="Helvetica", fontSize=6.5, fillColor=c["primary"]))
        d.add(String(131, ly - 7, f"{pct:.1f}% ({_fmt_compact(val)})", fontName="Helvetica-Bold", fontSize=6.0, fillColor=c["muted"]))
        start_ang -= sweep

    d.add(Circle(cx, cy, r_in, fillColor=c["bg"], strokeColor=c["bg"], strokeWidth=0))
    d.add(String(cx, cy + 2, _fmt_compact(total), fontName="Helvetica-Bold", fontSize=7.5, fillColor=c["primary"], textAnchor="middle"))
    d.add(String(cx, cy - 7, currency, fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="middle"))
    return d


def build_cumulative_cashflow_chart(
    years: list[int],
    cum_fcf: list[float],
    currency: str = "AOA",
    width: float = 245,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 3: Fluxo de Caixa Acumulado & Cruzamento no Eixo Zero (Payback)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Fluxo de Caixa Acumulado ({currency})", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    n = min(len(years), len(cum_fcf))
    if n < 2:
        d.add(String(width / 2, height / 2, "Série insuficiente", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    px0, py0, pw, ph = 42, 24, width - 54, height - 48
    vals = [float(v) for v in cum_fcf[:n]]
    vmin, vmax = min(vals + [0.0]), max(vals + [0.0])
    if vmax <= vmin:
        vmax = vmin + 1.0
    span = vmax - vmin

    def x_map(i: int) -> float:
        return px0 + (i / max(1, n - 1)) * pw

    def y_map(v: float) -> float:
        return py0 + ((v - vmin) / span) * ph

    y_zero = y_map(0.0)
    for frac in (0.0, 0.5, 1.0):
        yv = vmin + frac * span
        yp = py0 + frac * ph
        d.add(Line(px0, yp, px0 + pw, yp, strokeColor=c["grid"], strokeWidth=0.5))
        d.add(String(px0 - 4, yp - 2.5, _fmt_compact(yv), fontName="Helvetica", fontSize=6.2, fillColor=c["muted"], textAnchor="end"))
    d.add(Line(px0, y_zero, px0 + pw, y_zero, strokeColor=c["muted"], strokeWidth=0.9))

    for i in range(n - 1):
        x1, y1 = x_map(i), y_map(vals[i])
        x2, y2 = x_map(i + 1), y_map(vals[i + 1])
        avg = (vals[i] + vals[i + 1]) / 2.0
        fill = c["accent_soft"] if avg >= 0 else c["danger_soft"]
        d.add(Polygon([x1, y_zero, x1, y1, x2, y2, x2, y_zero], fillColor=fill, strokeColor=None, strokeWidth=0))

    for i in range(n - 1):
        x1, y1 = x_map(i), y_map(vals[i])
        x2, y2 = x_map(i + 1), y_map(vals[i + 1])
        col = c["accent"] if vals[i + 1] >= 0 else c["danger"]
        d.add(Line(x1, y1, x2, y2, strokeColor=col, strokeWidth=1.8))

    for i in range(n):
        xp, yp = x_map(i), y_map(vals[i])
        col = c["accent"] if vals[i] >= 0 else c["danger"]
        d.add(Circle(xp, yp, 2.4, fillColor=col, strokeColor=colors.white, strokeWidth=0.6))
        d.add(String(xp, py0 - 11, f"A{years[i]}", fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))

    return d


def build_tornado_sensitivity_chart(
    tornado_items: list[dict],
    base_npv: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 4: Gráfico Tornado da Análise de Sensibilidade (Impacto no VPL)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, "Diagrama Tornado — Impacto no VPL", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    items = tornado_items[:5]
    if not items:
        d.add(String(width / 2, height / 2, "Sem análise de sensibilidade", fontName="Helvetica", fontSize=7.5, fillColor=c["muted"], textAnchor="middle"))
        return d

    px0, py0, pw, ph = 85, 22, width - 98, height - 44
    deltas = []
    for it in items:
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv
        deltas.extend([low_d, high_d, 0.0])

    dmin, dmax = min(deltas), max(deltas)
    if dmax <= dmin:
        dmax = dmin + 1.0
    span = dmax - dmin

    def x_map(v: float) -> float:
        return px0 + ((v - dmin) / span) * pw

    x_zero = x_map(0.0)
    d.add(Line(x_zero, py0, x_zero, py0 + ph, strokeColor=c["primary"], strokeWidth=0.9))

    row_h = ph / len(items)
    bar_h = min(13.0, row_h * 0.58)
    for idx, it in enumerate(items):
        cy = py0 + ph - (idx + 0.5) * row_h
        lbl = str(it.get("label") or it.get("key") or "Variável")[:16]
        low_d = float(it.get("low_npv", base_npv)) - base_npv
        high_d = float(it.get("high_npv", base_npv)) - base_npv

        d.add(String(px0 - 4, cy - 2.5, lbl, fontName="Helvetica", fontSize=6.2, fillColor=c["primary"], textAnchor="end"))
        for delta in (low_d, high_d):
            col = c["accent"] if delta >= 0 else c["danger"]
            x_d = x_map(delta)
            bx = min(x_zero, x_d)
            bw = max(1.0, abs(x_d - x_zero))
            d.add(Rect(bx, cy - bar_h / 2.0, bw, bar_h, fillColor=col, strokeColor=col, strokeWidth=0))

    d.add(String(x_zero, py0 - 11, f"Base: {_fmt_compact(base_npv)} {currency}", fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))
    return d


def build_monte_carlo_histogram_chart(
    distribution: list[float],
    prob_positive: float,
    currency: str = "AOA",
    width: float = 240,
    height: float = 155,
    theme: ReportTheme | None = None,
) -> Drawing:
    """Gráfico 5: Histograma da Simulação de Monte Carlo (Distribuição do VPL)."""
    c = _resolve_chart_colors(theme)
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=c["bg"], strokeColor=c["grid"], strokeWidth=0.75, rx=4, ry=4))
    d.add(String(10, height - 15, f"Monte Carlo VPL — P(VPL>0): {prob_positive:.1f}%", fontName="Helvetica-Bold", fontSize=8.5, fillColor=c["primary"]))

    vals = [float(v) for v in (distribution or [])]
    if len(vals) < 5:
        d.add(String(width / 2, height / 2, "Execute Monte Carlo (1.000+ iterações)", fontName="Helvetica", fontSize=7.2, fillColor=c["muted"], textAnchor="middle"))
        return d

    vmin, vmax = min(vals), max(vals)
    if vmax <= vmin:
        vmax = vmin + 1.0

    bins = 12
    step = (vmax - vmin) / bins
    counts = [0] * bins
    for v in vals:
        b = min(bins - 1, max(0, int((v - vmin) / step)))
        counts[b] += 1

    max_c = max(counts) or 1
    px0, py0, pw, ph = 24, 24, width - 36, height - 48
    bw = pw / bins

    for b in range(bins):
        b_mid = vmin + (b + 0.5) * step
        col = c["accent"] if b_mid >= 0 else c["danger"]
        bh = (counts[b] / max_c) * ph
        d.add(Rect(px0 + b * bw + 1, py0, max(2.0, bw - 2), bh, fillColor=col, strokeColor=col, strokeWidth=0))

    d.add(Line(px0, py0, px0 + pw, py0, strokeColor=c["muted"], strokeWidth=0.8))
    if vmin < 0 < vmax:
        xz = px0 + ((0.0 - vmin) / (vmax - vmin)) * pw
        d.add(Line(xz, py0, xz, py0 + ph, strokeColor=c["primary"], strokeWidth=1.0, strokeDashArray=[2, 2]))
        d.add(String(xz, py0 + ph + 3, "0", fontName="Helvetica-Bold", fontSize=6.2, fillColor=c["primary"], textAnchor="middle"))

    d.add(String(px0, py0 - 11, _fmt_compact(vmin), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="start"))
    d.add(String(px0 + pw, py0 - 11, _fmt_compact(vmax), fontName="Helvetica", fontSize=6.0, fillColor=c["muted"], textAnchor="end"))
    return d
