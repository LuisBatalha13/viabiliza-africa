"""Gerador leve de gráficos PNG vector-like em Pillow para relatórios Word (.docx)."""

from __future__ import annotations

import io
from typing import Any

from PIL import Image, ImageDraw, ImageFont


def _hex_rgb(h: str, default: tuple[int, int, int] = (10, 37, 64)) -> tuple[int, int, int]:
    try:
        clean = (h or "").strip().lstrip("#")
        if len(clean) == 6:
            return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
    except Exception:
        pass
    return default


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _compact(v: float) -> str:
    av = abs(v)
    sign = "-" if v < 0 else ""
    if av >= 1_000_000_000:
        return f"{sign}{av / 1_000_000_000:.1f}B"
    if av >= 1_000_000:
        return f"{sign}{av / 1_000_000:.1f}M"
    if av >= 1_000:
        return f"{sign}{av / 1_000:.0f}k"
    return f"{v:.0f}"


def _lang_code(language: str | None) -> str:
    code = (language or "pt").strip().lower()
    if code.startswith("fr"):
        return "fr"
    if code.startswith("en"):
        return "en"
    return "pt"


def _is_en(language: str | None) -> bool:
    return _lang_code(language) == "en"


def _t(language: str | None, pt: str, en: str, fr: str | None = None) -> str:
    lang = _lang_code(language)
    if lang == "fr":
        return fr if fr is not None else en
    if lang == "en":
        return en
    return pt


def render_dre_chart_png(
    *,
    years: list[int],
    revenue: list[float],
    opex: list[float],
    ebitda: list[float],
    currency: str,
    primary_hex: str,
    accent_hex: str,
    muted_hex: str = "#64748B",
    language: str = "pt",
) -> bytes:
    """Gráfico agrupado de Receitas, OPEX e EBITDA em PNG de alta nitidez."""
    W, H = 1080, 380
    im = Image.new("RGB", (W, H), (248, 250, 252))
    draw = ImageDraw.Draw(im)
    c_pri = _hex_rgb(primary_hex)
    c_acc = _hex_rgb(accent_hex, (13, 148, 136))
    c_mut = _hex_rgb(muted_hex, (100, 116, 139))
    c_grid = (226, 232, 240)

    draw.rectangle([1, 1, W - 2, H - 2], outline=c_grid, width=2)
    draw.text(
        (28, 18),
        _t(
            language,
            f"Evolução Operacional DRE: Receita, OPEX e EBITDA ({currency})",
            f"Income Statement Trend: Revenue, OPEX & EBITDA ({currency})",
            f"Évolution Opérationnelle : Revenus, OPEX et EBITDA ({currency})",
        ),
        fill=c_pri,
        font=_font(20),
    )

    # Legenda
    for idx, (lbl, col) in enumerate([(_t(language, "Receita", "Revenue", "Revenus"), c_pri), ("OPEX", c_mut), ("EBITDA", c_acc)]):
        lx = W - 360 + idx * 115
        draw.rectangle([lx, 22, lx + 14, 36], fill=col)
        draw.text((lx + 20, 19), lbl, fill=c_pri, font=_font(16))

    n = max(1, len(years))
    vmax = max(revenue + opex + ebitda + [1.0])
    x0, y0, pw, ph = 95, 68, W - 130, H - 122
    for i in range(4):
        frac = i / 3.0
        yp = int(y0 + ph - frac * ph)
        draw.line([(x0, yp), (x0 + pw, yp)], fill=c_grid, width=1)
        draw.text((16, yp - 8), _compact(frac * vmax), fill=c_mut, font=_font(14))

    slot = pw / n
    bw = max(10, int(min(30, slot * 0.24)))
    yr_prefix = _t(language, "Ano", "Year", "An")
    for idx, yr in enumerate(years):
        cx = x0 + (idx + 0.5) * slot
        vals = [
            (revenue[idx] if idx < len(revenue) else 0.0, c_pri),
            (opex[idx] if idx < len(opex) else 0.0, c_mut),
            (ebitda[idx] if idx < len(ebitda) else 0.0, c_acc),
        ]
        for b_i, (val, col) in enumerate(vals):
            bx = int(cx + (b_i - 1.5) * (bw + 3))
            bh = max(3, int((max(0.0, val) / vmax) * ph))
            by = y0 + ph - bh
            draw.rectangle([bx, by, bx + bw, y0 + ph], fill=col)
        draw.text((int(cx - 22), y0 + ph + 10), f"{yr_prefix} {yr}", fill=c_pri, font=_font(15))

    out = io.BytesIO()
    im.save(out, format="PNG")
    return out.getvalue()


def render_cashflow_dscr_png(
    *,
    years: list[int],
    fcf: list[float],
    cumulative: list[float],
    dscr_vals: list[float | None],
    currency: str,
    primary_hex: str,
    accent_hex: str,
    language: str = "pt",
) -> bytes:
    """Gráfico de Fluxo Livre (FCFF) vs FCFF Acumulado (Payback) em PNG."""
    W, H = 1080, 360
    im = Image.new("RGB", (W, H), (248, 250, 252))
    draw = ImageDraw.Draw(im)
    c_pri = _hex_rgb(primary_hex)
    c_acc = _hex_rgb(accent_hex, (13, 148, 136))
    c_red = (220, 38, 38)
    c_grid = (226, 232, 240)

    draw.rectangle([1, 1, W - 2, H - 2], outline=c_grid, width=2)
    draw.text(
        (28, 18),
        _t(
            language,
            f"Perfil de Fluxos FCFF & Payback Acumulado ({currency})",
            f"Free Cash Flow (FCFF) & Cumulative Payback ({currency})",
            f"Profil des Flux FCFF & Payback Cumulé ({currency})",
        ),
        fill=c_pri,
        font=_font(20),
    )

    vals = fcf + cumulative + [0.0]
    vmax = max(vals)
    vmin = min(vals)
    span = max(1.0, vmax - vmin)
    x0, y0, pw, ph = 98, 66, W - 134, H - 118
    zero_y = int(y0 + ph - ((0.0 - vmin) / span) * ph)
    draw.line([(x0, zero_y), (x0 + pw, zero_y)], fill=(100, 116, 139), width=2)

    n = max(1, len(years))
    slot = pw / n
    bw = max(14, int(min(36, slot * 0.44)))
    line_pts: list[tuple[int, int]] = []
    yr_short = _t(language, "A", "Y", "A")
    for idx, yr in enumerate(years):
        cx = int(x0 + (idx + 0.5) * slot)
        v = fcf[idx] if idx < len(fcf) else 0.0
        yv = int(y0 + ph - ((v - vmin) / span) * ph)
        col = c_acc if v >= 0 else c_red
        draw.rectangle([cx - bw // 2, min(yv, zero_y), cx + bw // 2, max(yv, zero_y)], fill=col)

        cv = cumulative[idx] if idx < len(cumulative) else 0.0
        yc = int(y0 + ph - ((cv - vmin) / span) * ph)
        line_pts.append((cx, yc))
        d_s = f" ({dscr_vals[idx]:.2f}x)" if (idx < len(dscr_vals) and dscr_vals[idx] is not None) else ""
        draw.text((cx - 22, y0 + ph + 10), f"{yr_short}{yr}{d_s}", fill=c_pri, font=_font(13))

    if len(line_pts) >= 2:
        draw.line(line_pts, fill=c_pri, width=3)
    for px, py in line_pts:
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=c_pri, outline=(255, 255, 255))

    out = io.BytesIO()
    im.save(out, format="PNG")
    return out.getvalue()


def render_vuiff_pillars_png(
    *,
    pillars: list[dict[str, Any]],
    overall_score: float,
    decision: str,
    primary_hex: str,
    accent_hex: str,
    language: str = "pt",
) -> bytes:
    """Gráfico horizontal dos 8 Pilares VUIFF v1.0 (0–100) em PNG para Word (.docx)."""
    W, H = 1080, 380
    im = Image.new("RGB", (W, H), (248, 250, 252))
    draw = ImageDraw.Draw(im)
    c_pri = _hex_rgb(primary_hex)
    c_acc = _hex_rgb(accent_hex, (13, 148, 136))
    c_gold = (217, 119, 6)
    c_red = (220, 38, 38)
    c_grid = (226, 232, 240)

    draw.rectangle([1, 1, W - 2, H - 2], outline=c_grid, width=2)
    draw.text(
        (28, 16),
        _t(
            language,
            f"Índice Universal de Viabilidade VUIFF v1.0 — Score {overall_score:.1f}/100 ({decision})",
            f"Universal Feasibility Index VUIFF v1.0 — Score {overall_score:.1f}/100 ({decision})",
            f"Indice Universel de Viabilité VUIFF v1.0 — Score {overall_score:.1f}/100 ({decision})",
        ),
        fill=c_pri,
        font=_font(20),
    )

    items = pillars or []
    if items:
        px0, py0, pw, ph = 310, 58, W - 405, H - 86
        for thresh, col in [(60, c_red), (70, c_gold), (80, c_acc)]:
            tx = int(px0 + (thresh / 100.0) * pw)
            draw.line([(tx, py0), (tx, py0 + ph)], fill=col, width=1)
            draw.text((tx - 10, py0 + ph + 4), str(thresh), fill=col, font=_font(13))

        row_h = ph / len(items)
        bh = int(min(22, row_h * 0.62))
        for idx, pr in enumerate(items):
            sc = max(0.0, min(100.0, float(pr.get("score") or 0.0)))
            lbl = f"{str(pr.get('label') or '')[:26]} ({int(pr.get('weight_pct') or 10)}%)"
            cy = int(py0 + (idx + 0.5) * row_h)
            col = c_acc if sc >= 75 else (c_gold if sc >= 60 else c_red)
            draw.text((18, cy - 8), lbl, fill=c_pri, font=_font(15))
            draw.rectangle([px0, cy - bh // 2, px0 + pw, cy + bh // 2], fill=c_grid)
            bw = max(6, int((sc / 100.0) * pw))
            draw.rectangle([px0, cy - bh // 2, px0 + bw, cy + bh // 2], fill=col)
            draw.text((px0 + pw + 12, cy - 8), f"{sc:.1f}", fill=c_pri, font=_font(15))

    out = io.BytesIO()
    im.save(out, format="PNG")
    return out.getvalue()
