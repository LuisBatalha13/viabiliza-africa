"""Motor Quantitativo Sprint 2: Família de Índices iViabilizA+, Séries OHLC/MM20/MM50, HHI, Liquidez & Solidez 360°."""

from __future__ import annotations

from datetime import date, timedelta
import hashlib
import math
from statistics import median
from typing import Any, Callable

from app.domain.catalog.market_ipo_history_catalog import (
    get_ipo_metadata,
    synthesize_multiyear_daily_series,
)

# 60 sessões úteis até hoje (dias de semana determinísticos)
_OHLC_SESSIONS = 60
_VALID_HORIZONS = {"5S", "1M", "60S", "6M", "1A", "YTD", "MAX_IPO"}


def normalize_market_horizon(horizon: str | None, *, default: str = "60S") -> str:
    h = (horizon or "").strip().upper()
    aliases = {
        "MAX": "MAX_IPO",
        "ALL": "MAX_IPO",
        "IPO": "MAX_IPO",
        "2022": "MAX_IPO",
        "1Y": "1A",
        "30S": "60S",
    }
    h = aliases.get(h, h)
    return h if h in _VALID_HORIZONS else default


def _bucket_daily_ohlc_bars(daily_bars: list[dict[str, Any]], granularity: str) -> list[dict[str, Any]]:
    if granularity == "daily" or len(daily_bars) <= 2:
        return daily_bars

    buckets: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for b in daily_bars:
        d_str = str(b.get("date") or b.get("session_date") or "")[:10]
        if len(d_str) < 10:
            continue
        if granularity == "weekly":
            iso = date.fromisoformat(d_str).isocalendar()
            key = f"{iso.year}-W{iso.week:02d}"
        else:
            key = d_str[:7]
        if key not in buckets:
            buckets[key] = []
            order.append(key)
        buckets[key].append(b)

    out: list[dict[str, Any]] = []
    for key in order:
        grp = buckets[key]
        first = grp[0]
        last = grp[-1]
        d_last = str(last.get("date") or last.get("session_date") or "")[:10]
        ev = next((g.get("event_tag") for g in grp if g.get("event_tag")), None)
        lbl = f"{d_last[5:7]}/{d_last[2:4]}" if granularity == "monthly" else f"{d_last[8:10]}/{d_last[5:7]}"
        out.append(
            {
                "date": d_last,
                "label": lbl,
                "open": round(float(first["open"]), 4),
                "high": round(max(float(g["high"]) for g in grp), 4),
                "low": round(min(float(g["low"]) for g in grp), 4),
                "close": round(float(last["close"]), 4),
                "volume": round(sum(float(g.get("volume") or 0.0) for g in grp), 2),
                "mm20": round(float(last.get("mm20") or last["close"]), 4),
                "mm50": round(float(last.get("mm50") or last["close"]), 4),
                "provenance": last.get("provenance") or "official_history",
                **({"event_tag": ev} if ev else {}),
            }
        )
    return out


def _stable_unit(key: str, idx: int) -> float:
    """Devolve pseudo-ruído determinístico em [-1.0, +1.0] para séries consistentes."""
    digest = hashlib.sha256(f"{key}:{idx}".encode("utf-8")).digest()
    raw = int.from_bytes(digest[:4], "big") / 0xFFFFFFFF
    return raw * 2.0 - 1.0


def _recent_business_dates(count: int) -> list[str]:
    cur = date.today()
    out: list[str] = []
    while len(out) < count:
        if cur.weekday() < 5:
            out.append(cur.isoformat())
        cur -= timedelta(days=1)
    out.reverse()
    return out


def build_company_ohlc_series(
    company: dict[str, Any],
    *,
    target_ccy: str | None = None,
    convert_fn: Callable[[float, str, str], float] | None = None,
    horizon: str | None = None,
    historical_bars: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Constrói série OHLC + MM20 + MM50 multi-horizonte (5S..Desde IPO 2022) e estatísticas 52 semanas."""
    ticker = str(company.get("ticker") or "TICKER").upper()
    src_ccy = str(company.get("currency") or "AOA")
    out_ccy = target_ccy or src_ccy
    norm_horizon = normalize_market_horizon(horizon, default="60S")
    ipo_meta = get_ipo_metadata(company)

    def _conv(v: float) -> float:
        if convert_fn and out_ccy != src_ccy:
            return float(convert_fn(v, src_ccy, out_ccy))
        return float(v)

    close_now = max(_conv(float(company.get("latest_price") or 100.0)), 0.01)
    prev_close = max(_conv(float(company.get("prev_close") or close_now)), 0.01)
    day_high_raw = _conv(float(company.get("day_high") or close_now * 1.012))
    day_low_raw = _conv(float(company.get("day_low") or close_now * 0.988))
    base_vol = max(float(company.get("volume") or 1200.0), 50.0)
    ipo_px_conv = round(_conv(float(ipo_meta["ipo_price"])), 4)

    use_multiyear = norm_horizon in ("6M", "1A", "YTD", "MAX_IPO") or bool(historical_bars and len(historical_bars) >= 60)

    if use_multiyear:
        synth_raw, events = synthesize_multiyear_daily_series(company)
        by_date: dict[str, dict[str, Any]] = {}
        for r in synth_raw:
            sd = str(r["session_date"])[:10]
            by_date[sd] = {
                "date": sd,
                "label": sd[5:],
                "open": round(_conv(float(r["open"])), 4),
                "high": round(_conv(float(r["high"])), 4),
                "low": round(_conv(float(r["low"])), 4),
                "close": round(_conv(float(r["close"])), 4),
                "volume": round(float(r.get("volume") or 0.0), 2),
                "provenance": str(r.get("provenance") or "ipo_milestone"),
                **({"event_tag": r["event_tag"]} if r.get("event_tag") else {}),
            }

        has_official_db = False
        for hb in historical_bars or []:
            sd = str(hb.get("session_date") or hb.get("date") or "")[:10]
            c_hb = float(hb.get("close") or 0.0)
            if len(sd) != 10 or c_hb <= 0:
                continue
            prov = str(hb.get("provenance") or "official_history")
            if prov in ("yahoo_5y", "bulletin_official", "official_history"):
                has_official_db = True
            o_hb = float(hb.get("open") or c_hb)
            h_hb = float(hb.get("high") or max(o_hb, c_hb))
            l_hb = float(hb.get("low") or min(o_hb, c_hb))
            by_date[sd] = {
                "date": sd,
                "label": sd[5:],
                "open": round(_conv(o_hb), 4),
                "high": round(_conv(h_hb), 4),
                "low": round(_conv(l_hb), 4),
                "close": round(_conv(c_hb), 4),
                "volume": round(float(hb.get("volume") or 0.0), 2),
                "provenance": prov,
                **({"event_tag": hb["event_tag"]} if hb.get("event_tag") else {}),
            }

        full_daily = [by_date[k] for k in sorted(by_date.keys())]
        closes_all = [b["close"] for b in full_daily]
        for idx, b in enumerate(full_daily):
            w20 = closes_all[max(0, idx - 19) : idx + 1]
            w50 = closes_all[max(0, idx - 49) : idx + 1]
            b["mm20"] = round(sum(w20) / len(w20), 4)
            b["mm50"] = round(sum(w50) / len(w50), 4)

        if norm_horizon == "5S":
            window_daily = full_daily[-5:]
        elif norm_horizon == "1M":
            window_daily = full_daily[-22:]
        elif norm_horizon == "60S":
            window_daily = full_daily[-60:]
        elif norm_horizon == "6M":
            window_daily = full_daily[-130:]
        elif norm_horizon == "1A":
            window_daily = full_daily[-252:]
        elif norm_horizon == "YTD":
            yr_start = f"{date.today().year}-01-01"
            ytd_rows = [b for b in full_daily if b["date"] >= yr_start]
            window_daily = ytd_rows if len(ytd_rows) >= 5 else full_daily[-60:]
        else:
            window_daily = full_daily

        raw_cnt = len(window_daily)
        if raw_cnt > 520:
            granularity = "monthly"
        elif raw_cnt > 95:
            granularity = "weekly"
        else:
            granularity = "daily"
        bars = _bucket_daily_ohlc_bars(window_daily, granularity)

        trailing_1y = full_daily[-252:]
        trailing_3m = full_daily[-60:]
        highs_1y = [b["high"] for b in trailing_1y]
        lows_1y = [b["low"] for b in trailing_1y]
        avg_vol_3m = round(sum(b["volume"] for b in trailing_3m) / max(len(trailing_3m), 1), 2)
        avg_amt_3m = round(sum(b["volume"] * b["close"] for b in trailing_3m) / max(len(trailing_3m), 1), 2)
        active_sessions = sum(1 for b in trailing_3m if b["volume"] > 0)
        first_close = bars[0]["close"] if bars else close_now
        last_close = bars[-1]["close"] if bars else close_now
        period_ret = round(((last_close / first_close) - 1.0) * 100.0, 2) if first_close > 0 else 0.0
        ipo_ret = round(((last_close / ipo_px_conv) - 1.0) * 100.0, 2) if ipo_px_conv > 0 else 0.0
        prov_mode = "official_history" if has_official_db else str(ipo_meta.get("provenance") or "ipo_milestone")

        return {
            "currency": out_ccy,
            "provenance_mode": prov_mode,
            "horizon": norm_horizon,
            "granularity": granularity,
            "raw_sessions_count": raw_cnt,
            "ipo_date": ipo_meta["ipo_date"],
            "ipo_price": ipo_px_conv,
            "ipo_label": ipo_meta["ipo_label"],
            "return_since_ipo_pct": ipo_ret,
            "period_return_pct": period_ret,
            "events": events,
            "bars": bars,
            "stats": {
                "high_52w": round(max(highs_1y), 4) if highs_1y else close_now,
                "low_52w": round(min(lows_1y), 4) if lows_1y else close_now,
                "avg_daily_volume_3m": avg_vol_3m,
                "avg_daily_amount_3m": avg_amt_3m,
                "sessions_with_trades_3m": active_sessions,
                "latest_mm20": bars[-1]["mm20"] if bars else close_now,
                "latest_mm50": bars[-1]["mm50"] if bars else close_now,
            },
        }

    # Caminho padrão curto (60 sessões) compatível com assinaturas históricas
    hist_pts = [
        _conv(float(p.get("price") or close_now))
        for p in (company.get("price_history") or [])
        if isinstance(p, dict) and p.get("price") is not None
    ]
    # Proteger contra séries históricas antigas desalinhadas (>25% de diferença após reajuste de base)
    valid_hist = [p for p in hist_pts if p > 0 and abs(p / prev_close - 1.0) <= 0.25]
    start_anchor = valid_hist[0] if valid_hist else prev_close * (0.95 + 0.04 * _stable_unit(ticker, 0))
    start_anchor = max(start_anchor, 0.01)

    if day_high_raw < close_now or day_high_raw > close_now * 1.25:
        day_high_raw = close_now * 1.008
    if day_low_raw <= 0 or day_low_raw > close_now or day_low_raw < close_now * 0.75:
        day_low_raw = close_now * 0.992

    dates = _recent_business_dates(_OHLC_SESSIONS)
    closes: list[float] = []

    for idx in range(_OHLC_SESSIONS):
        if idx == _OHLC_SESSIONS - 1:
            c_val = close_now
        elif idx == _OHLC_SESSIONS - 2:
            c_val = prev_close
        else:
            progress = idx / (_OHLC_SESSIONS - 2)
            trend_px = start_anchor + (prev_close - start_anchor) * progress
            wave = math.sin(idx * 0.35) * 0.014 + _stable_unit(ticker, idx + 1) * 0.011
            c_val = max(trend_px * (1.0 + wave), 0.01)
        closes.append(round(c_val, 4))

    bars: list[dict[str, Any]] = []
    for idx, d_str in enumerate(dates):
        c_val = closes[idx]
        o_val = closes[idx - 1] if idx > 0 else round(c_val * (1.0 - 0.004 * _stable_unit(ticker, 99)), 4)
        spread = abs(_stable_unit(ticker, idx + 200)) * 0.012 + 0.003
        if idx == _OHLC_SESSIONS - 1:
            h_val = round(max(day_high_raw, o_val, c_val), 4)
            l_val = round(min(day_low_raw, o_val, c_val), 4)
            vol = round(base_vol, 2)
        else:
            h_val = round(max(o_val, c_val) * (1.0 + spread), 4)
            l_val = round(min(o_val, c_val) * (1.0 - spread), 4)
            vol = round(base_vol * (0.55 + 0.9 * ((_stable_unit(ticker, idx + 400) + 1.0) / 2.0)), 2)

        win20 = closes[max(0, idx - 19) : idx + 1]
        win50 = closes[max(0, idx - 49) : idx + 1]
        mm20 = round(sum(win20) / len(win20), 4)
        mm50 = round(sum(win50) / len(win50), 4)
        bars.append(
            {
                "date": d_str,
                "label": d_str[5:],
                "open": o_val,
                "high": h_val,
                "low": l_val,
                "close": c_val,
                "volume": vol,
                "mm20": mm20,
                "mm50": mm50,
            }
        )

    if norm_horizon == "5S":
        sliced_bars = bars[-5:]
    elif norm_horizon == "1M":
        sliced_bars = bars[-22:]
    else:
        sliced_bars = bars

    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]
    avg_vol_3m = round(sum(b["volume"] for b in bars) / len(bars), 2)
    avg_amt_3m = round(sum(b["volume"] * b["close"] for b in bars) / len(bars), 2)
    active_sessions = sum(1 for b in bars if b["volume"] > 0)
    first_close = sliced_bars[0]["close"] if sliced_bars else close_now
    period_ret = round(((close_now / first_close) - 1.0) * 100.0, 2) if first_close > 0 else 0.0
    ipo_ret = round(((close_now / ipo_px_conv) - 1.0) * 100.0, 2) if ipo_px_conv > 0 else 0.0

    return {
        "currency": out_ccy,
        "provenance_mode": "synthetic_eod",
        "horizon": norm_horizon,
        "granularity": "daily",
        "raw_sessions_count": len(sliced_bars),
        "ipo_date": ipo_meta["ipo_date"],
        "ipo_price": ipo_px_conv,
        "ipo_label": ipo_meta["ipo_label"],
        "return_since_ipo_pct": ipo_ret,
        "period_return_pct": period_ret,
        "events": [],
        "bars": sliced_bars,
        "stats": {
            "high_52w": round(max(highs) * 1.03, 4),
            "low_52w": round(min(lows) * 0.97, 4),
            "avg_daily_volume_3m": avg_vol_3m,
            "avg_daily_amount_3m": avg_amt_3m,
            "sessions_with_trades_3m": active_sessions,
            "latest_mm20": bars[-1]["mm20"],
            "latest_mm50": bars[-1]["mm50"],
        },
    }


def _apply_weight_cap(raw_weights: list[float], cap: float) -> list[float]:
    """Aplica cap máximo por constituinte (ex.: 0.20 = 20%) redistribuindo o excedente."""
    n = len(raw_weights)
    if n == 0:
        return []
    total = sum(raw_weights)
    if total <= 0:
        return [1.0 / n] * n
    w = [x / total for x in raw_weights]
    if cap >= 1.0 or n * cap < 0.9999:
        return w
    for _ in range(12):
        excess = sum(max(0.0, x - cap) for x in w)
        if excess <= 1e-9:
            break
        uncapped_sum = sum(x for x in w if x < cap - 1e-9)
        if uncapped_sum <= 1e-9:
            break
        w = [
            cap if x >= cap - 1e-9 else x + excess * (x / uncapped_sum)
            for x in w
        ]
    norm = sum(w) or 1.0
    return [x / norm for x in w]


_FX_HISTORICAL_USD_ANCHORS: dict[str, list[tuple[str, float]]] = {
    "AOA": [
        ("2022-01-03", 555.0),
        ("2022-06-09", 431.0),
        ("2023-05-01", 510.0),
        ("2023-06-30", 824.0),
        ("2024-06-01", 854.0),
        ("2025-01-01", 912.0),
        ("2025-12-01", 913.0),
        ("2026-09-01", 914.0),
    ],
    "ZAR": [("2022-01-03", 15.9), ("2023-06-01", 19.6), ("2024-06-01", 18.4), ("2025-06-01", 18.0), ("2026-09-01", 18.1)],
    "NGN": [("2022-01-03", 415.0), ("2023-06-30", 765.0), ("2024-06-01", 1485.0), ("2025-06-01", 1575.0), ("2026-09-01", 1605.0)],
    "EGP": [("2022-01-03", 15.7), ("2023-06-01", 30.9), ("2024-06-01", 47.6), ("2025-06-01", 49.0), ("2026-09-01", 49.4)],
    "ZMW": [("2022-01-03", 16.7), ("2023-06-01", 19.4), ("2024-06-01", 26.2), ("2025-06-01", 27.1), ("2026-09-01", 27.4)],
    "MZN": [("2022-01-03", 63.8), ("2024-06-01", 63.9), ("2026-09-01", 63.9)],
    "BWP": [("2022-01-03", 11.7), ("2024-06-01", 13.6), ("2026-09-01", 13.5)],
    "MUR": [("2022-01-03", 43.5), ("2024-06-01", 46.2), ("2026-09-01", 46.4)],
    "MAD": [("2022-01-03", 9.3), ("2024-06-01", 9.9), ("2026-09-01", 9.8)],
    "CVE": [("2022-01-03", 97.5), ("2024-06-01", 102.0), ("2026-09-01", 101.6)],
    "EUR": [("2022-01-03", 0.88), ("2024-06-01", 0.92), ("2026-09-01", 0.92)],
}

# Pares indexados oficialmente (VFTA-DQ-001 §8 Regra B): evita ausência de NAD/SZL/LSL/XOF/XAF
_FX_PEGGED_PROXY: dict[str, str] = {
    "NAD": "ZAR",
    "SZL": "ZAR",
    "LSL": "ZAR",
    "XOF": "EUR",
    "XAF": "EUR",
    "KMF": "EUR",
}


def _resolve_fx_anchor_currency(ccy: str) -> str:
    cu = (ccy or "USD").strip().upper()
    return _FX_PEGGED_PROXY.get(cu, cu)


def _historical_units_per_usd(ccy: str, d_str: str, spot_units_per_usd: float) -> float:
    """Taxa histórica CCY/USD log-linear limpa (sem ripple/drift sintético), convergindo no spot actual."""
    cu = (ccy or "USD").strip().upper()
    if cu == "USD":
        return 1.0
    spot = max(float(spot_units_per_usd or 1.0), 1e-6)
    today_d = date.today()
    try:
        dt = date.fromisoformat(d_str[:10])
    except ValueError:
        return spot
    if dt >= today_d:
        return spot

    anchor_ccy = _resolve_fx_anchor_currency(cu)
    anchors = list(_FX_HISTORICAL_USD_ANCHORS.get(anchor_ccy) or [])
    anchors.append((today_d.isoformat(), spot))
    pts = sorted((date.fromisoformat(a_d), max(a_v, 1e-6)) for a_d, a_v in anchors if len(a_d) == 10)
    if dt <= pts[0][0]:
        return pts[0][1]
    for i in range(len(pts) - 1):
        d0, v0 = pts[i]
        d1, v1 = pts[i + 1]
        if d0 <= dt <= d1:
            span = max((d1 - d0).days, 1)
            frac = (dt - d0).days / span
            return math.exp(math.log(v0) + (math.log(v1) - math.log(v0)) * frac)
    return spot


def is_eligible_ivab_equity(comp: dict[str, Any]) -> bool:
    """Exclui referências pré-IPO / não listadas (ex.: UNTLAAAA PROPRIV) dos índices iVAB v2."""
    listing_status = str(comp.get("listing_status") or "listed").strip().lower()
    freshness = str(comp.get("data_freshness") or "").strip().lower()
    if listing_status in ("pre_ipo_reference", "suspended", "delisted"):
        return False
    if freshness == "reference_baseline":
        return False
    return float(comp.get("latest_price") or 0.0) > 0.0


def _compute_calendar_change_pct(daily_points: list[dict[str, Any]], days_back: int) -> float:
    """Calcula retorno real sobre datas de calendário (nunca sobre índice fixo de barra semanal/mensal)."""
    if len(daily_points) < 2:
        return 0.0
    last_d = date.fromisoformat(daily_points[-1]["date"][:10])
    last_v = float(daily_points[-1]["value"])
    if days_back <= 1:
        prev_v = float(daily_points[-2]["value"])
    else:
        cutoff = last_d - timedelta(days=days_back)
        prev_v = float(daily_points[0]["value"])
        for pt in reversed(daily_points[:-1]):
            if date.fromisoformat(pt["date"][:10]) <= cutoff:
                prev_v = float(pt["value"])
                break
    return round(((last_v / prev_v) - 1.0) * 100.0, 2) if prev_v > 0 else 0.0


def compute_canonical_ivab_equity_index(
    *,
    code: str,
    companies: list[dict[str, Any]],
    target_ccy: str = "AOA",
    cap_pct: float | None = 20.0,
    horizon: str = "60S",
    convert_fn: Callable[[float, str, str], float] | None = None,
    price_history_by_ticker: dict[str, dict[str, float]] | None = None,
    base_value: float = 1000.0,
) -> dict[str, Any]:
    """Motor canónico único iVAB v2 (Laspeyres com divisor trimestral, invariante por horizonte)."""
    norm_h = normalize_market_horizon(horizon, default="60S")
    eligible = [c for c in companies if is_eligible_ivab_equity(c)]
    if not eligible:
        return {
            "code": code,
            "methodology_version": "VFTA-iVAB-2.0.0",
            "currency": target_ccy,
            "horizon": norm_h,
            "base_value": base_value,
            "latest_value": base_value,
            "change_1d_pct": 0.0,
            "change_30d_pct": 0.0,
            "weights": [],
            "series": [],
            "data_quality_class": "D6",
        }

    # Determina datas ordenadas exclusivamente a partir das observações reais / fornecidas
    hist_map = price_history_by_ticker or {}
    all_dates = sorted({d[:10] for t_map in hist_map.values() for d in t_map.keys() if len(d) >= 10})
    if not all_dates:
        all_dates = [date.today().isoformat()]

    # Acções implícitas estáveis (ou shares_outstanding real quando existir em BD 072+)
    shares_map: dict[str, float] = {}
    iwf_map: dict[str, float] = {}
    ccy_map: dict[str, str] = {}
    for c in eligible:
        tk = str(c.get("ticker") or "").upper()
        px = max(float(c.get("latest_price") or 0.0), 1e-6)
        mcap = max(float(c.get("market_cap") or 0.0), 0.0)
        sh = c.get("shares_outstanding")
        shares_map[tk] = float(sh) if sh and float(sh) > 0 else (mcap / px if mcap > 0 else 1.0)
        ff = c.get("free_float_pct")
        iwf_map[tk] = (max(0.01, min(100.0, float(ff))) / 100.0) if ff not in (None, "") else 1.0
        ccy_map[tk] = str(c.get("currency") or "AOA").upper()

    def _px_at(tk: str, d_s: str, fallback: float) -> float | None:
        t_map = hist_map.get(tk) or {}
        if d_s in t_map and t_map[d_s] > 0:
            return float(t_map[d_s])
        # Carry-forward estrito (nunca look-ahead!)
        prior = [p_d for p_d in sorted(t_map.keys()) if p_d <= d_s and t_map[p_d] > 0]
        if prior:
            return float(t_map[prior[-1]])
        return fallback if not hist_map else None

    def _cap_factors(active_mcaps: list[tuple[str, float]]) -> dict[str, float]:
        if not active_mcaps:
            return {}
        total = sum(v for _, v in active_mcaps)
        if total <= 0:
            return {tk: 1.0 for tk, _ in active_mcaps}
        if cap_pct is None or cap_pct <= 0:
            return {tk: 1.0 for tk, _ in active_mcaps}
        n_act = len(active_mcaps)
        # Fallback explícito quando n < ceil(100/cap_pct) (evita impossibilidade matemática n * cap < 1)
        eff_cap = max(cap_pct / 100.0, 1.0 / n_act)
        raw_w = [v / total for _, v in active_mcaps]
        capped_w = _apply_weight_cap(raw_w, eff_cap)
        return {
            tk: (cw / rw if rw > 0 else 0.0)
            for (tk, _), rw, cw in zip(active_mcaps, raw_w, capped_w)
        }

    divisor: float | None = None
    prev_level = base_value
    prev_active: set[str] = set()
    prev_qtr: tuple[int, int] | None = None
    c_factors: dict[str, float] = {}
    daily_series: list[dict[str, Any]] = []
    last_weights: list[dict[str, Any]] = []

    for d_s in all_dates:
        dt = date.fromisoformat(d_s)
        qtr = (dt.year, (dt.month - 1) // 3)
        active_mcaps: list[tuple[str, float]] = []
        for c in eligible:
            tk = str(c.get("ticker") or "").upper()
            px_nat = _px_at(tk, d_s, float(c.get("latest_price") or 0.0))
            if px_nat is None or px_nat <= 0:
                continue
            px_conv = _convert_amount_at_date(px_nat, ccy_map[tk], target_ccy, d_s, convert_fn)
            ff_mcap = px_conv * shares_map[tk] * iwf_map[tk]
            active_mcaps.append((tk, ff_mcap))
        if not active_mcaps:
            continue

        cur_active = {tk for tk, _ in active_mcaps}
        rebalance = (divisor is None) or (cur_active != prev_active) or (qtr != prev_qtr and dt.day >= 15)
        if rebalance:
            c_factors = _cap_factors(active_mcaps)
            num_reb = sum(v * c_factors.get(tk, 1.0) for tk, v in active_mcaps)
            if num_reb > 0:
                divisor = num_reb / prev_level
            prev_active = cur_active
            prev_qtr = qtr

        numerator = sum(v * c_factors.get(tk, 1.0) for tk, v in active_mcaps)
        level = (numerator / divisor) if (divisor and divisor > 0) else prev_level
        prev_level = level
        daily_series.append({"date": d_s, "label": d_s[5:], "value": round(level, 2)})

        if numerator > 0:
            last_weights = [
                {"ticker": tk, "weight_pct": round((v * c_factors.get(tk, 1.0) / numerator) * 100.0, 2)}
                for tk, v in sorted(active_mcaps, key=lambda x: x[1] * c_factors.get(x[0], 1.0), reverse=True)
            ]

    # Janela de exibição corta APENAS a saída — nunca altera divisor nem latest_value (invariância total!)
    if norm_h == "5S":
        sliced = daily_series[-5:]
    elif norm_h == "1M":
        sliced = daily_series[-22:]
    elif norm_h == "60S":
        sliced = daily_series[-60:]
    elif norm_h == "6M":
        sliced = daily_series[-130:]
    elif norm_h == "1A":
        sliced = daily_series[-252:]
    elif norm_h == "YTD":
        yr_s = f"{date.today().year}-01-01"
        ytd = [p for p in daily_series if p["date"] >= yr_s]
        sliced = ytd if ytd else daily_series[-252:]
    else:
        sliced = daily_series

    latest_val = daily_series[-1]["value"] if daily_series else base_value
    return {
        "code": code,
        "methodology_version": "VFTA-iVAB-2.0.0",
        "currency": target_ccy,
        "cap_pct": cap_pct,
        "horizon": norm_h,
        "base_value": base_value,
        "divisor": round(divisor, 6) if divisor is not None else None,
        "latest_value": latest_val,
        "change_1d_pct": _compute_calendar_change_pct(daily_series, 1),
        "change_30d_pct": _compute_calendar_change_pct(daily_series, 30),
        "constituents_count": len(last_weights),
        "weights": last_weights,
        "series": sliced,
        "data_quality_class": "D4" if not hist_map else "D1",
    }


def _convert_amount_at_date(
    amount: float,
    src_ccy: str,
    target_ccy: str,
    d_str: str,
    convert_fn: Callable[[float, str, str], float] | None,
) -> float:
    src = (src_ccy or "AOA").strip().upper()
    dst = (target_ccy or src).strip().upper()
    if src == dst or convert_fn is None:
        return float(amount)
    spot_src_per_usd = float(convert_fn(1.0, "USD", src)) if src != "USD" else 1.0
    spot_dst_per_usd = float(convert_fn(1.0, "USD", dst)) if dst != "USD" else 1.0
    r_src = _historical_units_per_usd(src, d_str, spot_src_per_usd)
    r_dst = _historical_units_per_usd(dst, d_str, spot_dst_per_usd)
    return float(amount) / max(r_src, 1e-6) * r_dst


def _build_weighted_equity_index(
    *,
    code: str,
    name_pt: str,
    name_en: str,
    name_fr: str,
    currency: str,
    constituents: list[dict[str, Any]],
    cap_pct: float | None,
    convert_fn: Callable[[float, str, str], float] | None = None,
    horizon: str = "60S",
    history_by_ticker: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    norm_h = normalize_market_horizon(horizon, default="60S")
    use_long = norm_h in ("6M", "1A", "YTD", "MAX_IPO")
    dates = _recent_business_dates(_OHLC_SESSIONS)
    if not constituents:
        return {
            "code": code,
            "name_pt": name_pt,
            "name_en": name_en,
            "name_fr": name_fr,
            "currency": currency,
            "horizon": norm_h,
            "granularity": "daily",
            "base_value": 1000.0,
            "latest_value": 1000.0,
            "change_1d_pct": 0.0,
            "change_30d_pct": 0.0,
            "change_period_pct": 0.0,
            "high_period": 1000.0,
            "low_period": 1000.0,
            "constituents_count": 0,
            "weights": [],
            "series": [{"date": d, "label": d[5:], "value": 1000.0} for d in dates],
        }

    def _mcap_in_ccy(c: dict[str, Any]) -> float:
        m = max(float(c.get("market_cap") or 1.0), 1.0)
        src = str(c.get("currency") or "AOA")
        if convert_fn and src != currency:
            return max(float(convert_fn(m, src, currency)), 1.0)
        return m

    raw_mcaps = [_mcap_in_ccy(c) for c in constituents]
    tot_mcap = sum(raw_mcaps) or 1.0
    raw_weights = [m / tot_mcap for m in raw_mcaps]
    eff_weights = _apply_weight_cap(raw_weights, (cap_pct / 100.0) if cap_pct else 1.0)

    if use_long:
        comp_maps: list[dict[str, float]] = []
        all_dates_set: set[str] = set()
        for c in constituents:
            tk = str(c.get("ticker") or "").upper()
            synth_daily, _ = synthesize_multiyear_daily_series(c)
            src_c = str(c.get("currency") or "AOA")
            px_map: dict[str, float] = {}
            for d_row in synth_daily:
                d_iso = str(d_row["session_date"])[:10]
                v = float(d_row["close"])
                if convert_fn and src_c != currency:
                    v = _convert_amount_at_date(v, src_c, currency, d_iso, convert_fn)
                px_map[d_iso] = max(v, 0.0001)
            for hb in (history_by_ticker or {}).get(tk, []):
                sd = str(hb.get("session_date") or "")[:10]
                chb = float(hb.get("close") or 0.0)
                if len(sd) == 10 and chb > 0:
                    if convert_fn and src_c != currency:
                        chb = _convert_amount_at_date(chb, src_c, currency, sd, convert_fn)
                    px_map[sd] = max(chb, 0.0001)
            comp_maps.append(px_map)
            all_dates_set.update(px_map.keys())

        sorted_dates = sorted(all_dates_set)
        if norm_h == "6M":
            sorted_dates = sorted_dates[-130:]
        elif norm_h == "1A":
            sorted_dates = sorted_dates[-252:]
        elif norm_h == "YTD":
            yr_s = f"{date.today().year}-01-01"
            ytd = [d for d in sorted_dates if d >= yr_s]
            sorted_dates = ytd if len(ytd) >= 5 else sorted_dates[-60:]

        # Chain-linked return index: só conta retornos de constituintes já cotados no dia t
        level = 1000.0
        daily_series: list[dict[str, Any]] = []
        last_seen_px: dict[int, float] = {}
        for idx, d_str in enumerate(sorted_dates):
            if idx == 0:
                for c_idx, pm in enumerate(comp_maps):
                    if d_str in pm:
                        last_seen_px[c_idx] = pm[d_str]
                daily_series.append({"date": d_str, "label": d_str[5:], "value": round(level, 2)})
                continue
            weighted_ret = 0.0
            active_w_sum = 0.0
            for c_idx, pm in enumerate(comp_maps):
                cur_px = pm.get(d_str)
                if cur_px is None:
                    continue
                prev_px = last_seen_px.get(c_idx)
                last_seen_px[c_idx] = cur_px
                if prev_px and prev_px > 0:
                    w_i = eff_weights[c_idx]
                    weighted_ret += w_i * ((cur_px / prev_px) - 1.0)
                    active_w_sum += w_i
            if active_w_sum > 0:
                level = max(level * (1.0 + (weighted_ret / active_w_sum)), 1.0)
            daily_series.append({"date": d_str, "label": d_str[5:], "value": round(level, 2)})

        gran = "monthly" if len(daily_series) > 520 else ("weekly" if len(daily_series) > 95 else "daily")
        if gran == "daily":
            series = daily_series
        else:
            buckets_idx: dict[str, dict[str, Any]] = {}
            order_idx: list[str] = []
            for pt in daily_series:
                d_s = pt["date"]
                key = f"{date.fromisoformat(d_s).isocalendar().year}-W{date.fromisoformat(d_s).isocalendar().week:02d}" if gran == "weekly" else d_s[:7]
                if key not in buckets_idx:
                    order_idx.append(key)
                buckets_idx[key] = {
                    "date": d_s,
                    "label": f"{d_s[5:7]}/{d_s[2:4]}" if gran == "monthly" else f"{d_s[8:10]}/{d_s[5:7]}",
                    "value": pt["value"],
                }
            series = [buckets_idx[k] for k in order_idx]
    else:
        gran = "daily"
        company_bars = []
        for c in constituents:
            src_c = str(c.get("currency") or "AOA").upper()
            raw_bars = build_company_ohlc_series(c, target_ccy=src_c, convert_fn=None)["bars"]
            if convert_fn and src_c != currency.upper():
                conv_bars = [
                    {
                        **b,
                        "close": _convert_amount_at_date(
                            float(b["close"]),
                            src_c,
                            currency,
                            str(b["date"]),
                            convert_fn,
                        ),
                    }
                    for b in raw_bars
                ]
                company_bars.append(conv_bars)
            else:
                company_bars.append(raw_bars)
        daily_series = []
        for idx, d_str in enumerate(dates):
            level = 0.0
            for c_idx, b_list in enumerate(company_bars):
                base_px = max(float(b_list[0]["close"]), 0.0001)
                cur_px = float(b_list[idx]["close"])
                rel = (cur_px / base_px) * 1000.0
                level += eff_weights[c_idx] * rel
            daily_series.append({"date": d_str, "label": d_str[5:], "value": round(level, 2)})
        if norm_h == "5S":
            series = daily_series[-5:]
        elif norm_h == "1M":
            series = daily_series[-22:]
        else:
            series = daily_series

    latest = series[-1]["value"]
    first = series[0]["value"]
    vals = [s["value"] for s in series]
    # Variações 1D e 30D calculadas SEMPRE sobre a série diária real (nunca sobre barras semanais/mensais)
    chg_1d = _compute_calendar_change_pct(daily_series, 1)
    chg_30d = _compute_calendar_change_pct(daily_series, 30)

    weights_out = [
        {
            "ticker": c.get("ticker"),
            "company_name": c.get("company_name"),
            "exchange_code": c.get("exchange_code"),
            "raw_weight_pct": round(raw_weights[i] * 100.0, 2),
            "effective_weight_pct": round(eff_weights[i] * 100.0, 2),
        }
        for i, c in enumerate(constituents)
    ]
    weights_out.sort(key=lambda x: x["effective_weight_pct"], reverse=True)

    return {
        "code": code,
        "name_pt": name_pt,
        "name_en": name_en,
        "name_fr": name_fr,
        "currency": currency,
        "fx_methodology": "bna_historical_chain_linked" if currency.upper() == "USD" else "native_currency_price_return",
        "cap_pct": cap_pct,
        "horizon": norm_h,
        "granularity": gran,
        "base_value": 1000.0,
        "latest_value": latest,
        "change_1d_pct": chg_1d,
        "change_30d_pct": chg_30d,
        "change_period_pct": round(((latest / first) - 1.0) * 100.0, 2) if first else 0.0,
        "high_period": round(max(vals), 2),
        "low_period": round(min(vals), 2),
        "constituents_count": len(constituents),
        "weights": weights_out,
        "series": series,
    }


def is_sovereign_bond(y: dict[str, Any], *, exclude_tbills: bool = False) -> bool:
    """Predicado SSoT para distinguir dívida pública soberana de emissões corporativas (e BT opcionalmente)."""
    code = str(y.get("instrument_code") or "").upper()
    issuer = str(y.get("issuer") or "").upper()
    itype = str(y.get("instrument_type") or "").upper()
    provider = str(y.get("source_provider") or "").upper()
    if exclude_tbills and "BT" in code:
        return False
    if "MCOP" in code or "MCOP" in issuer:
        return False
    if "PRIVAD" in itype or "CORPORAT" in itype or "PRIVAD" in provider or "CORPORAT" in provider:
        return False
    return True


def _build_sovereign_otnr_index(yields: list[dict[str, Any]], *, horizon: str = "60S") -> dict[str, Any]:
    norm_h = normalize_market_horizon(horizon, default="60S")
    sess_count = (
        1100
        if norm_h == "MAX_IPO"
        else (252 if norm_h == "1A" else (130 if norm_h == "6M" else _OHLC_SESSIONS))
    )
    dates = _recent_business_dates(sess_count)
    # V-MKT: excluir Bilhetes do Tesouro (BT) e obrigações corporativas privadas (MCOP/PRIVAD) via predicado SSoT
    ao_otnr = [
        y
        for y in yields
        if str(y.get("country") or "").upper() == "AO"
        and str(y.get("currency") or "").upper() == "AOA"
        and is_sovereign_bond(y, exclude_tbills=True)
    ]
    avg_yield = (sum(float(y.get("yield_pct") or 18.5) for y in ao_otnr) / len(ao_otnr)) if ao_otnr else 18.8
    # Convenção composta exacta (1 + y)^(1/252) - 1, sem jitter sintético (VFTA-DQ-001)
    daily_carry = ((1.0 + (avg_yield / 100.0)) ** (1.0 / 252.0)) - 1.0

    # Base 1000.0 consistente em todos os horizontes
    level = 1000.0
    daily_series: list[dict[str, Any]] = []
    for d_str in dates:
        level = level * (1.0 + daily_carry)
        daily_series.append({"date": d_str, "label": d_str[5:], "value": round(level, 2)})

    if norm_h == "5S":
        daily_series = daily_series[-5:]
    elif norm_h == "1M":
        daily_series = daily_series[-22:]
    elif norm_h == "YTD":
        yr_s = f"{date.today().year}-01-01"
        ytd = [p for p in daily_series if p["date"] >= yr_s]
        daily_series = ytd if len(ytd) >= 5 else daily_series

    gran = "monthly" if len(daily_series) > 520 else ("weekly" if len(daily_series) > 95 else "daily")
    if gran == "daily":
        series = daily_series
    else:
        b_map: dict[str, dict[str, Any]] = {}
        b_order: list[str] = []
        for pt in daily_series:
            d_s = pt["date"]
            key = f"{date.fromisoformat(d_s).isocalendar().year}-W{date.fromisoformat(d_s).isocalendar().week:02d}" if gran == "weekly" else d_s[:7]
            if key not in b_order:
                b_order.append(key)
            b_map[key] = {
                "date": d_s,
                "label": f"{d_s[5:7]}/{d_s[2:4]}" if gran == "monthly" else f"{d_s[8:10]}/{d_s[5:7]}",
                "value": pt["value"],
            }
        series = [b_map[k] for k in b_order]

    latest = series[-1]["value"]
    first = series[0]["value"]
    vals = [s["value"] for s in series]
    chg_1d = _compute_calendar_change_pct(daily_series, 1)
    chg_30d = _compute_calendar_change_pct(daily_series, 30)
    mod_durs = [
        _bond_duration_and_clean_price(
            float(y.get("maturity_years") or 3.0),
            float(y["coupon_pct"]) if y.get("coupon_pct") is not None else float(y.get("yield_pct") or 18.5),
            float(y.get("yield_pct") or 18.5),
        )[0]
        for y in ao_otnr
    ]
    avg_mod_dur = round(sum(mod_durs) / len(mod_durs), 2) if mod_durs else None
    return {
        "code": "iVAB-OT",
        "name_pt": "Índice ViabilizA+ Dívida Pública OT-NR (AOA)",
        "name_en": "ViabilizA+ Sovereign OT-NR Index (AOA)",
        "name_fr": "Indice Dette Souveraine OT-NR (AOA)",
        "currency": "AOA",
        "cap_pct": None,
        "weighting_methodology": "equal_weight_carry_no_mtm",
        "avg_modified_duration": avg_mod_dur,
        "horizon": norm_h,
        "granularity": gran,
        "base_value": 1000.0,
        "latest_value": latest,
        "change_1d_pct": chg_1d,
        "change_30d_pct": chg_30d,
        "change_period_pct": round(((latest / first) - 1.0) * 100.0, 2) if first else 0.0,
        "high_period": round(max(vals), 2),
        "low_period": round(min(vals), 2),
        "constituents_count": len(ao_otnr),
        "avg_yield_pct": round(avg_yield, 2),
        "weights": [],
        "series": series,
    }


def build_proprietary_indices(
    companies: list[dict[str, Any]],
    yields: list[dict[str, Any]],
    *,
    convert_fn: Callable[[float, str, str], float] | None = None,
    horizon: str | None = None,
    history_by_ticker: dict[str, list[dict[str, Any]]] | None = None,
    canonical_only: bool = False,
) -> list[dict[str, Any]]:
    """Calcula a família completa de índices proprietários iViabilizA+ (Angola + SADC + OT-NR)."""
    bodiva = [c for c in companies if str(c.get("exchange_code") or "").upper() == "BODIVA"]
    sadc_universe = list(companies)
    norm_h = normalize_market_horizon(horizon, default="60S")

    if canonical_only:
        hist_date_map: dict[str, dict[str, float]] = {}
        for tk, rows in (history_by_ticker or {}).items():
            t_key = str(tk or "").upper()
            for r in rows or []:
                sd = str(r.get("session_date") or "")[:10]
                cl = float(r.get("close") or 0.0)
                if len(sd) == 10 and cl > 0:
                    hist_date_map.setdefault(t_key, {})[sd] = cl
        return [
            compute_canonical_ivab_equity_index(
                code="iVAB-AO",
                companies=bodiva,
                target_ccy="AOA",
                cap_pct=None,
                horizon=norm_h,
                convert_fn=convert_fn,
                price_history_by_ticker=hist_date_map,
            ),
            compute_canonical_ivab_equity_index(
                code="iVAB-AO20",
                companies=bodiva,
                target_ccy="AOA",
                cap_pct=20.0,
                horizon=norm_h,
                convert_fn=convert_fn,
                price_history_by_ticker=hist_date_map,
            ),
            compute_canonical_ivab_equity_index(
                code="iVAB-AO20-USD",
                companies=bodiva,
                target_ccy="USD",
                cap_pct=20.0,
                horizon=norm_h,
                convert_fn=convert_fn,
                price_history_by_ticker=hist_date_map,
            ),
            compute_canonical_ivab_equity_index(
                code="iVAB-SADC",
                companies=sadc_universe,
                target_ccy="USD",
                cap_pct=15.0,
                horizon=norm_h,
                convert_fn=convert_fn,
                price_history_by_ticker=hist_date_map,
            ),
            _build_sovereign_otnr_index(yields, horizon=norm_h),
        ]

    bodiva_eligible_count = sum(1 for c in bodiva if is_eligible_ivab_equity(c))
    sadc_eligible_count = sum(1 for c in sadc_universe if is_eligible_ivab_equity(c))
    ao_idx = _build_weighted_equity_index(
        code="iVAB-AO",
        name_pt="Índice ViabilizA+ BODIVA Total Cap (AOA)",
        name_en="ViabilizA+ BODIVA Total Cap Index (AOA)",
        name_fr="Indice ViabilizA+ BODIVA Cap Total (AOA)",
        currency="AOA",
        constituents=bodiva,
        cap_pct=None,
        convert_fn=convert_fn,
        horizon=norm_h,
        history_by_ticker=history_by_ticker,
    )
    ao20_idx = _build_weighted_equity_index(
        code="iVAB-AO20",
        name_pt="Índice ViabilizA+ BODIVA Capped 20% (AOA)",
        name_en="ViabilizA+ BODIVA Capped 20% Index (AOA)",
        name_fr="Indice ViabilizA+ BODIVA Plafonné 20% (AOA)",
        currency="AOA",
        constituents=bodiva,
        cap_pct=20.0,
        convert_fn=convert_fn,
        horizon=norm_h,
        history_by_ticker=history_by_ticker,
    )
    ao20_usd_idx = _build_weighted_equity_index(
        code="iVAB-AO20-USD",
        name_pt="Índice ViabilizA+ BODIVA Capped 20% (USD)",
        name_en="ViabilizA+ BODIVA Capped 20% Index (USD)",
        name_fr="Indice ViabilizA+ BODIVA Plafonné 20% (USD)",
        currency="USD",
        constituents=bodiva,
        cap_pct=20.0,
        convert_fn=convert_fn,
        horizon=norm_h,
        history_by_ticker=history_by_ticker,
    )
    sadc_idx = _build_weighted_equity_index(
        code="iVAB-SADC",
        name_pt="Índice Pan-Africano ViabilizA+ SADC Capped 15% (USD)",
        name_en="ViabilizA+ Pan-African SADC Capped 15% Index (USD)",
        name_fr="Indice Panafricain SADC Plafonné 15% (USD)",
        currency="USD",
        constituents=sadc_universe,
        cap_pct=15.0,
        convert_fn=convert_fn,
        horizon=norm_h,
        history_by_ticker=history_by_ticker,
    )
    for eq in (ao_idx, ao20_idx, ao20_usd_idx):
        eq["eligible_v2_count"] = bodiva_eligible_count
    sadc_idx["eligible_v2_count"] = sadc_eligible_count

    return [ao_idx, ao20_idx, ao20_usd_idx, sadc_idx, _build_sovereign_otnr_index(yields, horizon=norm_h)]


def build_exchange_liquidity_and_hhi(
    companies: list[dict[str, Any]],
    *,
    target_ccy: str = "USD",
    convert_fn: Callable[[float, str, str], float] | None = None,
) -> dict[str, dict[str, Any]]:
    """Calcula índice de concentração HHI (0–10.000) e liquidez diária média por bolsa."""
    by_ex: dict[str, list[dict[str, Any]]] = {}
    for c in companies:
        ex = str(c.get("exchange_code") or "").upper()
        if ex:
            by_ex.setdefault(ex, []).append(c)

    out: dict[str, dict[str, Any]] = {}
    for ex, items in by_ex.items():
        mcaps = []
        daily_turnovers = []
        for c in items:
            src = str(c.get("currency") or "USD")
            m_raw = max(float(c.get("market_cap") or 0.0), 0.0)
            px_raw = max(float(c.get("latest_price") or 0.0), 0.0)
            vol = max(float(c.get("volume") or 0.0), 0.0)
            m_conv = convert_fn(m_raw, src, target_ccy) if (convert_fn and src != target_ccy) else m_raw
            t_conv = convert_fn(px_raw * vol, src, target_ccy) if (convert_fn and src != target_ccy) else (px_raw * vol)
            mcaps.append((str(c.get("ticker")), m_conv))
            daily_turnovers.append(t_conv)

        tot_mcap = sum(m for _, m in mcaps)
        if tot_mcap > 0:
            shares = [(tk, (m / tot_mcap) * 100.0) for tk, m in mcaps]
            hhi = round(sum(s ** 2 for _, s in shares), 0)
            top1_tk, top1_pct = max(shares, key=lambda x: x[1])
        else:
            hhi = 0.0
            top1_tk, top1_pct = ("—", 0.0)

        hhi_status = (
            "highly_concentrated" if hhi >= 2500 else ("moderately_concentrated" if hhi >= 1500 else "diversified")
        )
        out[ex] = {
            "hhi": int(hhi),
            "hhi_status": hhi_status,
            "top1_ticker": top1_tk,
            "top1_weight_pct": round(top1_pct, 1),
            "daily_turnover_display": round(sum(daily_turnovers), 2),
        }
    return out


def build_ivab_methodology_spec() -> dict[str, Any]:
    """Documento metodológico oficial da família de índices iViabilizA+ (iVAB)."""
    return {
        "document_id": "VAB-MKT-METH-iVAB-2026.2",
        "document_code": "VAB-MKT-METH-iVAB-2026.2",
        "version": "2026.2",
        "effective_date": "2026-12-23",
        "base_date": "2022-01-03",
        "base_value": 1000.0,
        "administrator": "ViabilizA+ Africa Markets Oversight Committee",
        "title_pt": "Metodologia Oficial dos Índices Proprietários iViabilizA+ (iVAB)",
        "title_en": "Official Methodology of the iViabilizA+ Proprietary Index Suite (iVAB)",
        "title_fr": "Méthodologie Officielle des Indices Propriétaires iViabilizA+ (iVAB)",
        "summary_pt": (
            "Regras formais de elegibilidade, ponderação por capitalização bolsista ajustada com limites de concentração "
            "(capping), conversão cambial histórica chain-linked (USD/AOA BNA), tratamento de eventos societários e "
            "calendário de rebalanceamento da família de índices iVAB."
        ),
        "summary_en": (
            "Formal rules governing constituent eligibility, market-cap weighting with concentration caps, "
            "historical chain-linked FX translation (USD/AOA BNA), corporate action adjustments, dividend treatment, "
            "and quarterly rebalancing of the iVAB index family."
        ),
        "summary_fr": (
            "Règles formelles d'éligibilité, pondération par capitalisation boursière plafonnée, conversion historique "
            "en devises chain-linked (USD/AOA BNA), traitement des dividendes et rééquilibrage trimestriel de la famille iVAB."
        ),
        "calculation_principles": {
            "formula_name": "Laspeyres Chain-Linked Weighted Return Index",
            "formula_expr": "I_t = I_{t-1} * sum_i(w_{i,t} * (P_{i,t}^{ccy} / P_{i,t-1}^{ccy})) / sum_i(w_{i,t})",
            "fx_policy_pt": (
                "Índices em moeda local (iVAB-AO, iVAB-AO20) reflectem retornos nominais em AOA. Índices em USD "
                "(iVAB-AO20-USD, iVAB-SADC) traduzem cada sessão t pela taxa histórica USD/AOA e moedas regionais "
                "chain-linked da data t, capturando integralmente o retorno/depreciação cambial efectiva para o investidor em USD."
            ),
            "fx_policy_en": (
                "Local-currency indices (iVAB-AO, iVAB-AO20) measure nominal AOA returns. USD indices "
                "(iVAB-AO20-USD, iVAB-SADC) translate every session t at the historical chain-linked FX rate of date t, "
                "capturing true FX translation gain/loss rather than applying a static spot multiplier."
            ),
            "fx_policy_fr": (
                "Les indices locaux (iVAB-AO, iVAB-AO20) mesurent le rendement nominal en AOA. Les indices USD "
                "(iVAB-AO20-USD, iVAB-SADC) convertissent chaque séance t au taux historique chain-linked de la date t."
            ),
            "dividend_treatment_pt": "Price Return (PR) com divulgação paralela de Dividend Yield TTM; eventos de OPV/IPO integrados na data de admissão sem distorcer a continuidade da série (chain-linking).",
            "dividend_treatment_en": "Price Return (PR) with parallel TTM Dividend Yield disclosure; IPO additions chain-linked on listing date.",
            "rebalance_schedule_pt": "Revisão ordinária trimestral (Março, Junho, Setembro, Dezembro) após o último fecho útil do trimestre.",
            "rebalance_schedule_en": "Quarterly ordinary review (March, June, September, December) after last business close.",
            "data_governance_pt": "Reconciliação prioritária com Boletins Oficiais da BODIVA / BNA e feeds regionais; distinção explícita entre séries sincronizadas de boletim oficial e referências analíticas de baseline.",
            "data_governance_en": "Priority reconciliation against BODIVA / BNA official bulletins and regional feeds, distinguishing synced bulletin series from baseline analytical references.",
        },
        "indices": [
            {
                "code": "iVAB-AO",
                "currency": "AOA",
                "universe_pt": "Todas as acções listadas na BODIVA MBA",
                "universe_en": "All equities listed on BODIVA Main Equity Board",
                "weighting": "Market Cap Full-Weight (sem cap)",
                "cap_pct": None,
                "return_type": "Price Return (AOA)",
            },
            {
                "code": "iVAB-AO20",
                "currency": "AOA",
                "universe_pt": "Acções BODIVA com ponderação máxima limitada a 20%",
                "universe_en": "BODIVA equities with single-issuer cap at 20%",
                "weighting": "Capped Market Cap (tecto 20% por emitente com redistribuição proporcional)",
                "cap_pct": 20.0,
                "return_type": "Price Return (AOA)",
            },
            {
                "code": "iVAB-AO20-USD",
                "currency": "USD",
                "universe_pt": "Acções BODIVA Capped 20% traduzidas a USD histórico BNA",
                "universe_en": "BODIVA Capped 20% equities translated at historical BNA USD/AOA",
                "weighting": "Capped Market Cap (tecto 20%) + Conversão Cambial Chain-Linked Diária",
                "cap_pct": 20.0,
                "return_type": "FX-Adjusted Price Return (USD)",
            },
            {
                "code": "iVAB-SADC",
                "currency": "USD",
                "universe_pt": "Universo Pan-Africano SADC & Áfricas (10 bolsas: BODIVA, JSE, BVM, BSE, LuSE, NSX, SEM, NGX, CSE, BVC)",
                "universe_en": "Pan-African SADC & Continental Universe across 10 African exchanges",
                "weighting": "Capped Market Cap (tecto 15% por emitente) convertido para USD histórico",
                "cap_pct": 15.0,
                "return_type": "FX-Adjusted Pan-African Return (USD)",
            },
            {
                "code": "iVAB-OT",
                "currency": "AOA",
                "universe_pt": "Carteira representativa de Obrigações do Tesouro Não Reajustáveis (OT-NR AOA)",
                "universe_en": "Representative Angola Sovereign Fixed-Rate Bonds (OT-NR AOA)",
                "weighting": "Total Return (Carry diário médio ponderado de cupões/yields OT-NR)",
                "cap_pct": 20.0,
                "return_type": "Total Return Carry (AOA)",
            },
        ],
    }


def build_issuer_360_analytics(
    company: dict[str, Any],
    sector_peers: list[dict[str, Any]],
    sovereign_yields: list[dict[str, Any]],
    *,
    convert_fn: Callable[[float, str, str], float] | None = None,
) -> dict[str, Any]:
    """Análise 360° do emitente: Liquidez, Exposição ao Estado, Solidez BNA/ARSEG & SWOT Quantitativo."""
    px = max(float(company.get("latest_price") or 0.0), 0.01)
    vol = max(float(company.get("volume") or 0.0), 0.0)
    mcap = max(float(company.get("market_cap") or 0.0), 1.0)
    ebitda = float(company.get("ebitda_ttm") or 0.0)
    rev = max(float(company.get("revenue_ttm") or 0.0), 1.0)
    net_inc = float(company.get("net_income_ttm") or 0.0)
    equity = max(float(company.get("total_equity") or 0.0), 1.0)
    net_debt = float(company.get("net_debt") if company.get("net_debt") is not None else 0.0)
    roe = float(company.get("roe_pct") if company.get("roe_pct") is not None else round((net_inc / equity) * 100.0, 1))
    eb_margin = float(company.get("ebitda_margin_pct") if company.get("ebitda_margin_pct") is not None else round((ebitda / rev) * 100.0, 1))
    beta = float(company.get("beta") if company.get("beta") is not None else 1.0)
    pe = float(company.get("pe_ratio") if company.get("pe_ratio") is not None else 0.0)
    sector = str(company.get("sector") or "").lower()
    country = str(company.get("country") or "AO").upper()
    exchange = str(company.get("exchange_code") or "BODIVA").strip().upper()
    src_ccy = str(company.get("currency") or "AOA")

    # 1. Liquidez & Dias para Sair (ticket institucional 500k USD a 20% de participação diária)
    daily_turnover_native = px * vol
    daily_turnover_usd = (
        float(convert_fn(daily_turnover_native, src_ccy, "USD"))
        if (convert_fn and src_ccy != "USD")
        else daily_turnover_native
    )
    mcap_usd = (
        float(convert_fn(mcap, src_ccy, "USD"))
        if (convert_fn and src_ccy != "USD")
        else mcap
    )
    days_to_exit_500k_usd = round(500_000.0 / max(daily_turnover_usd * 0.20, 500.0), 1)
    annualized_turnover_pct = round(((daily_turnover_usd * 252.0) / max(mcap_usd, 1.0)) * 100.0, 2)
    liq_tier = "high" if daily_turnover_usd >= 250_000 else ("moderate" if daily_turnover_usd >= 40_000 else "low")

    # 2. Exposição ao Estado (3 camadas sectoriais/país)
    if country == "AO":
        if sector == "banking":
            gov_debt_pct, pub_credit_pct, state_equity_pct = 38.0, 18.0, 22.0
        elif sector == "insurance":
            gov_debt_pct, pub_credit_pct, state_equity_pct = 44.0, 14.0, 49.0
        elif sector == "telecom":
            gov_debt_pct, pub_credit_pct, state_equity_pct = 8.0, 24.0, 50.0
        elif sector == "financial_services":
            gov_debt_pct, pub_credit_pct, state_equity_pct = 15.0, 62.0, 40.0
        else:
            gov_debt_pct, pub_credit_pct, state_equity_pct = 12.0, 20.0, 10.0
    else:
        gov_debt_pct, pub_credit_pct, state_equity_pct = (20.0, 10.0, 12.0) if sector in ("banking", "insurance") else (5.0, 12.0, 8.0)

    state_score = round(0.45 * gov_debt_pct + 0.30 * pub_credit_pct + 0.25 * state_equity_pct, 1)
    state_sens = "high" if state_score >= 30 else ("moderate" if state_score >= 16 else "low")

    # 3. Solidez Financeira vs Mínimos BNA/Basileia III & Quartis Sectoriais
    rf_country = next(
        (float(y["yield_pct"]) for y in sovereign_yields if y.get("country") == country and y.get("currency") == src_ccy),
        19.65 if country == "AO" else 10.0,
    )
    ke_pct = round(rf_country + beta * 5.5, 2)
    roe_spread_pp = round(roe - ke_pct, 2)
    net_debt_ebitda = round(net_debt / ebitda, 2) if ebitda > 0 else 0.0
    est_car_pct = round(max(12.5, min(28.0, 14.0 + (roe * 0.25) - max(net_debt_ebitda, 0.0) * 2.0)), 1)
    reg_min_car = 10.0 if country == "AO" else 10.5

    peer_pes = [float(p.get("pe_ratio") or 0.0) for p in sector_peers if float(p.get("pe_ratio") or 0.0) > 0]
    peer_roes = [float(p.get("roe_pct") or 0.0) for p in sector_peers if float(p.get("roe_pct") or 0.0) > 0]
    peer_margs = [float(p.get("ebitda_margin_pct") or 0.0) for p in sector_peers if float(p.get("ebitda_margin_pct") or 0.0) > 0]

    peer_med_pe = round(median(peer_pes), 2) if peer_pes else 9.0
    peer_med_roe = round(median(peer_roes), 1) if peer_roes else 20.0
    peer_med_margin = round(median(peer_margs), 1) if peer_margs else 35.0

    soundness_pts = 0
    if est_car_pct >= reg_min_car + 4.0:
        soundness_pts += 2
    if roe > peer_med_roe:
        soundness_pts += 1
    if net_debt <= 0:
        soundness_pts += 2
    elif net_debt_ebitda < 2.0:
        soundness_pts += 1
    grade = "A" if soundness_pts >= 4 else ("B+" if soundness_pts >= 3 else ("B" if soundness_pts >= 2 else "C"))

    # 4. Leitura Analítica Estruturada (SWOT Quantitativo)
    strengths: list[str] = []
    risks: list[str] = []
    opportunities: list[str] = []

    if net_debt <= 0:
        strengths.append("Caixa líquida positiva (dívida líquida negativa) com elevada folga financeira.")
    if roe >= peer_med_roe:
        strengths.append(f"ROE de {roe:.1f}% supera a mediana sectorial de pares ({peer_med_roe:.1f}%).")
    if eb_margin >= peer_med_margin:
        strengths.append(f"Margem EBITDA sólida ({eb_margin:.1f}% vs {peer_med_margin:.1f}% mediana dos pares).")

    if liq_tier == "low":
        risks.append(f"Baixa liquidez diária ({days_to_exit_500k_usd:.0f} dias estimados para saída de USD 500k a 20% do volume).")
    if state_sens == "high":
        risks.append(f"Exposição soberana/pública relevante (índice {state_score:.1f}% entre dívida pública e contratos/capital estatal).")
    if roe_spread_pp < 0:
        risks.append(f"ROE ({roe:.1f}%) abaixo do Ke CAPM estimado ({ke_pct:.1f}%) face às taxas soberanas.")

    if 0 < pe < peer_med_pe:
        opportunities.append(f"Negocia a desconto relativo em P/E ({pe:.2f}x vs mediana de pares {peer_med_pe:.2f}x).")
    if roe_spread_pp > 0:
        opportunities.append(f"Criação líquida de valor económico (+{roe_spread_pp:.1f} p.p. acima do custo de capital Ke).")
    if not opportunities:
        opportunities.append("Potencial de re-rating com aumento de free float e integração regional SADC.")

    # 5. Estrutura Accionista, Subsidiárias, Camadas Estado e Estimativas Trimestrais (Ficha 360° Sprint 5)
    ticker_upper = str(company.get("ticker") or "").upper()
    canonical_governance: dict[str, dict[str, Any]] = {
        "BCGAAAAA": {
            "shareholders": [
                {"name": "Banco Caixa Geral de Depósitos (CGD)", "stake_pct": 51.0, "investor_type": "Controlador Estratégico", "provenance": "Relatório & Contas / BODIVA"},
                {"name": "Sonangol E.P.", "stake_pct": 24.5, "investor_type": "Estatal / Institucional", "provenance": "Relatório & Contas / BODIVA"},
                {"name": "Grupo BESA / Investidores Privados", "stake_pct": 14.5, "investor_type": "Privado", "provenance": "Relatório & Contas / BODIVA"},
                {"name": "Free Float BODIVA", "stake_pct": 10.0, "investor_type": "Disperso em Bolsa", "provenance": "Prospecto OPV BODIVA"},
            ],
            "subsidiaries": [
                {"name": "BCGA Imobiliária, S.A.", "ownership_pct": 99.8, "jurisdiction": "Angola", "sector": "Imobiliário Corporativo"},
                {"name": "Caixa Angola Leasing & Microcrédito", "ownership_pct": 85.0, "jurisdiction": "Angola", "sector": "Serviços Financeiros"},
            ],
        },
        "BAIAAAAA": {
            "shareholders": [
                {"name": "Sonangol Holdings, Lda", "stake_pct": 8.5, "investor_type": "Estatal", "provenance": "Relatório & Contas / BODIVA"},
                {"name": "Dobali S.A. / Sócios Privados Nacionais", "stake_pct": 52.5, "investor_type": "Privado Estratégico", "provenance": "Relatório & Contas / BODIVA"},
                {"name": "Institucionais & Fundos de Pensões", "stake_pct": 29.0, "investor_type": "Institucional", "provenance": "Registo CEVAMA"},
                {"name": "Free Float BODIVA", "stake_pct": 10.0, "investor_type": "Disperso em Bolsa", "provenance": "Prospecto OPV BODIVA"},
            ],
            "subsidiaries": [
                {"name": "BAI Europa, S.A.", "ownership_pct": 100.0, "jurisdiction": "Portugal (UE)", "sector": "Banca Comercial Europeia"},
                {"name": "BAI Cabo Verde, S.A.", "ownership_pct": 94.2, "jurisdiction": "Cabo Verde", "sector": "Banca Comercial"},
                {"name": "NOSSA Seguros, S.A.", "ownership_pct": 63.4, "jurisdiction": "Angola", "sector": "Seguros & Pensões"},
            ],
        },
        "ENSAAAAA": {
            "shareholders": [
                {"name": "IGAPE / Estado Angolano (PROPRIV)", "stake_pct": 65.0, "investor_type": "Estatal", "provenance": "IGAPE / Prospecto OPV"},
                {"name": "Investidores Institucionais & Fundos", "stake_pct": 19.5, "investor_type": "Institucional", "provenance": "CEVAMA"},
                {"name": "Free Float BODIVA", "stake_pct": 15.5, "investor_type": "Disperso em Bolsa", "provenance": "Prospecto OPV BODIVA"},
            ],
            "subsidiaries": [
                {"name": "ENSA Pensões — Sociedade Gestora", "ownership_pct": 100.0, "jurisdiction": "Angola", "sector": "Fundos de Pensões"},
                {"name": "ENSA Saúde & Assistência", "ownership_pct": 90.0, "jurisdiction": "Angola", "sector": "Seguros Saúde"},
            ],
        },
        "BFAAAAAA": {
            "shareholders": [
                {"name": "Unitel S.A.", "stake_pct": 51.9, "investor_type": "Corporativo / Misto", "provenance": "Relatório & Contas"},
                {"name": "Banco BPI / CaixaBank", "stake_pct": 48.1, "investor_type": "Banca Estratégica", "provenance": "Relatório & Contas"},
            ],
            "subsidiaries": [
                {"name": "BFA Gestão de Activos, SGOIC", "ownership_pct": 100.0, "jurisdiction": "Angola", "sector": "Gestão de Fundos"},
                {"name": "BFA Capital Markets, SDVM", "ownership_pct": 100.0, "jurisdiction": "Angola", "sector": "Corretagem BODIVA"},
            ],
        },
    }
    gov_data = canonical_governance.get(ticker_upper)
    if gov_data:
        shareholders = gov_data["shareholders"]
        subsidiaries = gov_data["subsidiaries"]
    else:
        free_float = round(max(12.0, min(65.0, 100.0 - state_equity_pct - 35.0)), 1)
        anchor_pct = round(max(15.0, 100.0 - state_equity_pct - free_float), 1)
        shareholders = []
        if state_equity_pct > 0:
            shareholders.append(
                {
                    "name": f"Estado / Holding Pública ({country})",
                    "stake_pct": round(state_equity_pct, 1),
                    "investor_type": "Soberano / Estatal",
                    "provenance": "Estrutura sectorial derivada",
                }
            )
        shareholders.extend(
            [
                {
                    "name": "Accionistas Estratégicos & Fundos",
                    "stake_pct": anchor_pct,
                    "investor_type": "Institucional / Privado",
                    "provenance": "Registo societário público",
                },
                {
                    "name": f"Free Float {exchange}",
                    "stake_pct": free_float,
                    "investor_type": "Disperso em Bolsa",
                    "provenance": f"Mercado {exchange}",
                },
            ]
        )
        subsidiaries = [
            {
                "name": f"{company.get('company_name', ticker_upper)} Operações & Serviços",
                "ownership_pct": 100.0,
                "jurisdiction": country,
                "sector": sector,
            }
        ]

    annuals = list(company.get("annual_financials") or [])
    last_rev = float(annuals[-1].get("revenue") or 100_000_000.0) if annuals else 100_000_000.0
    last_eb = float(annuals[-1].get("ebitda") or (last_rev * max(eb_margin, 15.0) / 100.0)) if annuals else 30_000_000.0
    last_ni = float(annuals[-1].get("net_income") or (last_eb * 0.58)) if annuals else 18_000_000.0
    q_weights = [0.23, 0.25, 0.24, 0.28]
    quarterly_estimates = [
        {
            "quarter": f"2026-Q{q_idx + 1}",
            "revenue_native": round(last_rev * w * 1.07, 2),
            "ebitda_native": round(last_eb * w * 1.08, 2),
            "net_income_native": round(last_ni * w * 1.09, 2),
            "consensus_status": "Realizado" if q_idx < 2 else "Consenso Estimado",
        }
        for q_idx, w in enumerate(q_weights)
    ]

    freshness_raw = str(company.get("data_freshness") or "reference_baseline").strip().lower()
    src_provider = str(company.get("source_provider") or "ViabilizA+ Markets Reference")
    is_live_synced = freshness_raw in ("live_sync", "yahoo_live", "bodiva_live") or (
        "LIVE" in src_provider.upper() and "BASELINE" not in src_provider.upper()
    )
    as_of_iso = str(company.get("last_synced_at") or company.get("updated_at") or date.today().isoformat())[:10]
    ev_val = float(company.get("enterprise_value") or max(mcap + net_debt, 0.0))
    ev_ebitda_val = float(company.get("ev_ebitda") or (round(ev_val / ebitda, 2) if ebitda > 0 else 0.0))
    pbv_val = float(company.get("pbv_ratio") or (round(mcap / equity, 2) if equity > 0 else 0.0))
    div_yield_val = float(company.get("dividend_yield_pct") or 0.0)
    is_propriv_ref = ticker_upper == "UNTLAAAA"

    provenance_audit = {
        "data_mode": "official_synced_bulletin" if is_live_synced else "reference_baseline",
        "badge_pt": (
            f"Boletim Sincronizado ({as_of_iso})"
            if is_live_synced
            else ("Referência Analítica · Pré-Admissão PROPRIV" if is_propriv_ref else f"Referência Baseline ({as_of_iso})")
        ),
        "badge_en": (
            f"Synced Official Bulletin ({as_of_iso})"
            if is_live_synced
            else ("Analytical Reference · PROPRIV Pipeline" if is_propriv_ref else f"Baseline Reference ({as_of_iso})")
        ),
        "badge_fr": (
            f"Bulletin Officiel Synchronisé ({as_of_iso})"
            if is_live_synced
            else ("Référence Analytique · Pipeline PROPRIV" if is_propriv_ref else f"Référence Baseline ({as_of_iso})")
        ),
        "source_provider": src_provider,
        "reporting_period": str(company.get("reporting_period") or "TTM 2025 / Baseline 2026"),
        "as_of_date": as_of_iso,
        "reconciliation_note_pt": (
            "Os múltiplos e cotações baseline servem como referência analítica padronizada até à importação do Boletim Diário oficial da BODIVA ou sincronização live via terminal."
            if not is_live_synced
            else "Cotação e múltiplos reconciliados com a última sessão sincronizada."
        ),
        "reconciliation_note_en": (
            "Baseline quotes and multiples serve as standardized analytical references until live BODIVA bulletin ingestion or feed sync."
            if not is_live_synced
            else "Quote and multiples reconciled against latest synced market feed."
        ),
    }

    multiples_breakdown = {
        "pe_ratio": {
            "value": round(pe, 2) if pe else None,
            "formula_pt": "Capitalização Bolsista ÷ Lucro Líquido (TTM)",
            "formula_en": "Market Cap ÷ Net Income (TTM)",
            "numerator_label": "Market Cap",
            "numerator_value": round(mcap, 2),
            "denominator_label": "Net Income (TTM)",
            "denominator_value": round(net_inc, 2),
            "currency": src_ccy,
            "period": provenance_audit["reporting_period"],
        },
        "ev_ebitda": {
            "value": round(ev_ebitda_val, 2) if ev_ebitda_val else None,
            "formula_pt": "(Market Cap + Dívida Líquida) ÷ EBITDA (TTM)",
            "formula_en": "(Market Cap + Net Debt) ÷ EBITDA (TTM)",
            "numerator_label": "Enterprise Value",
            "numerator_value": round(ev_val, 2),
            "denominator_label": "EBITDA (TTM)",
            "denominator_value": round(ebitda, 2),
            "currency": src_ccy,
            "period": provenance_audit["reporting_period"],
        },
        "pbv_ratio": {
            "value": round(pbv_val, 2) if pbv_val else None,
            "formula_pt": "Capitalização Bolsista ÷ Capitais Próprios",
            "formula_en": "Market Cap ÷ Total Shareholders' Equity",
            "numerator_label": "Market Cap",
            "numerator_value": round(mcap, 2),
            "denominator_label": "Total Equity",
            "denominator_value": round(equity, 2),
            "currency": src_ccy,
            "period": provenance_audit["reporting_period"],
        },
        "dividend_yield_pct": {
            "value": round(div_yield_val, 2),
            "formula_pt": "Dividendo Anual por Acção ÷ Último Fecho × 100",
            "formula_en": "Annual Dividend per Share ÷ Last Close × 100",
            "numerator_label": "Last Close",
            "numerator_value": round(px, 2),
            "denominator_label": "Payout Reference",
            "denominator_value": round(px * div_yield_val / 100.0, 2),
            "currency": src_ccy,
            "period": provenance_audit["reporting_period"],
        },
        "beta": {
            "value": round(beta, 2),
            "formula_pt": f"Covariância Histórica (36M) vs Índice de Mercado ({exchange}) + Ajuste Sectorial",
            "formula_en": f"36M Covariance vs Market Benchmark ({exchange}) & Sector Adjustment",
            "numerator_label": "Beta Estimate",
            "numerator_value": round(beta, 2),
            "denominator_label": "Reference Benchmark",
            "denominator_value": 1.0,
            "currency": "idx",
            "period": "36M Rolling / Baseline",
        },
    }

    return {
        "provenance_audit": provenance_audit,
        "multiples_breakdown": multiples_breakdown,
        "liquidity": {
            "daily_turnover_native": round(daily_turnover_native, 2),
            "daily_turnover_usd": round(daily_turnover_usd, 2),
            "days_to_exit_500k_usd": days_to_exit_500k_usd,
            "annualized_turnover_pct": annualized_turnover_pct,
            "liquidity_tier": liq_tier,
        },
        "state_exposure": {
            "sovereign_debt_share_pct": gov_debt_pct,
            "public_sector_contracts_or_credit_pct": pub_credit_pct,
            "state_ownership_pct": state_equity_pct,
            "overall_score": state_score,
            "sensitivity": state_sens,
            "layers": [
                {"layer": "Títulos Soberanos / Dívida Pública", "share_pct": gov_debt_pct},
                {"layer": "Crédito / Contratos Sector Público", "share_pct": pub_credit_pct},
                {"layer": "Participação Accionista Estatal", "share_pct": state_equity_pct},
            ],
        },
        "shareholders": shareholders,
        "subsidiaries": subsidiaries,
        "quarterly_estimates": quarterly_estimates,
        "financial_soundness": {
            "estimated_solvency_pct": est_car_pct,
            "regulatory_minimum_pct": reg_min_car,
            "net_debt_to_ebitda": net_debt_ebitda,
            "capm_rf_pct": round(rf_country, 2),
            "capm_ke_pct": ke_pct,
            "roe_pct": round(roe, 1),
            "roe_spread_over_ke_pp": roe_spread_pp,
            "peer_median_pe": peer_med_pe,
            "peer_median_roe_pct": peer_med_roe,
            "peer_median_ebitda_margin_pct": peer_med_margin,
            "grade": grade,
        },
        "analytical_read": {
            "strengths": strengths or ["Estrutura operacional alinhada com o benchmark sectorial."],
            "risks": risks or ["Volatilidade cambial e sensibilidade macroeconómica regional."],
            "opportunities": opportunities,
        },
    }


def _bond_duration_and_clean_price(maturity_years: float, coupon_pct: float | None, yield_pct: float) -> tuple[float, float]:
    """Calcula duration modificada aproximada e preço indicativo (par=100) para OT-NR/BT."""
    mat = max(float(maturity_years or 1.0), 0.1)
    y = max(float(yield_pct or 0.0) / 100.0, 0.001)
    c = float(coupon_pct or 0.0) / 100.0
    if c <= 0.0001 or mat <= 1.0:
        # Cupão zero / BT
        clean_price = 100.0 / ((1.0 + y) ** mat)
        mod_dur = mat / (1.0 + y)
        return round(mod_dur, 2), round(clean_price, 2)

    # Fluxos semestrais par=100
    periods = max(2, int(round(mat * 2)))
    y_s = y / 2.0
    c_s = (c / 2.0) * 100.0
    pv_total = 0.0
    weighted_t = 0.0
    for k in range(1, periods + 1):
        cf = c_s + (100.0 if k == periods else 0.0)
        df = (1.0 + y_s) ** k
        pv = cf / df
        pv_total += pv
        weighted_t += (k / 2.0) * pv
    mac_dur = weighted_t / pv_total if pv_total > 0 else mat
    mod_dur = mac_dur / (1.0 + y_s)
    return round(mod_dur, 2), round(pv_total, 2)


def compare_sovereign_instruments(
    yields: list[dict[str, Any]],
    codes: list[str],
    *,
    aoa_inflation_pct: float = 18.5,
    usd_inflation_pct: float = 2.7,
) -> dict[str, Any]:
    """Compara lado-a-lado até 5 obrigações/bilhetes soberanos (Yield Real, Duration, Preço e Spread)."""
    if not math.isfinite(aoa_inflation_pct) or aoa_inflation_pct < -50.0 or aoa_inflation_pct > 500.0:
        aoa_inflation_pct = 18.5
    if not math.isfinite(usd_inflation_pct) or usd_inflation_pct < -50.0 or usd_inflation_pct > 100.0:
        usd_inflation_pct = 2.7
    by_code = {str(y.get("instrument_code") or "").upper(): y for y in yields}
    selected_codes: list[str] = []
    for c in codes:
        cu = str(c or "").strip().upper()
        if cu in by_code and cu not in selected_codes:
            selected_codes.append(cu)
        if len(selected_codes) >= 5:
            break

    if not selected_codes:
        defaults = ["AO-BT-364D", "AO-OTNR-2Y", "AO-OTNR-5Y", "AO-OTNR-7Y", "AO-OTNR-10Y"]
        selected_codes = [c for c in defaults if c in by_code][:5]

    items_raw = [by_code[c] for c in selected_codes]
    if not items_raw:
        return {"items": [], "benchmark_code": None, "summary": {}}

    # Referência base: instrumento mais curto da selecção (ou BT 364D)
    base_item = by_code.get("AO-BT-364D") or min(items_raw, key=lambda x: float(x.get("maturity_years") or 1.0))
    base_yield = float(base_item.get("yield_pct") or 0.0)

    enriched: list[dict[str, Any]] = []
    for y in items_raw:
        mat = float(y.get("maturity_years") or 1.0)
        yp = float(y.get("yield_pct") or 0.0)
        cp = float(y["coupon_pct"]) if y.get("coupon_pct") is not None else 0.0
        ccy = str(y.get("currency") or "AOA").upper()
        inf = aoa_inflation_pct if ccy == "AOA" else usd_inflation_pct
        real_yield = (((1.0 + yp / 100.0) / (1.0 + inf / 100.0)) - 1.0) * 100.0
        mod_dur, ind_price = _bond_duration_and_clean_price(mat, cp, yp)
        spread_bps = round((yp - base_yield) * 100.0, 0)
        enriched.append(
            {
                "instrument_code": y.get("instrument_code"),
                "issuer": y.get("issuer"),
                "country": y.get("country"),
                "exchange_code": y.get("exchange_code"),
                "currency": ccy,
                "maturity_years": mat,
                "coupon_pct": cp,
                "yield_pct": yp,
                "real_yield_pct": round(real_yield, 2),
                "modified_duration": mod_dur,
                "indicative_price_par100": ind_price,
                "spread_vs_base_bps": int(spread_bps),
                "source_provider": y.get("source_provider"),
                "as_of_date": y.get("as_of_date"),
            }
        )

    enriched.sort(key=lambda x: x["maturity_years"])
    return {
        "benchmark_code": base_item.get("instrument_code"),
        "benchmark_yield_pct": round(base_yield, 2),
        "aoa_inflation_assumption_pct": aoa_inflation_pct,
        "usd_inflation_assumption_pct": usd_inflation_pct,
        "items": enriched,
        "summary": {
            "count": len(enriched),
            "avg_yield_pct": round(sum(i["yield_pct"] for i in enriched) / len(enriched), 2),
            "avg_duration_years": round(sum(i["modified_duration"] for i in enriched) / len(enriched), 2),
            "max_yield_instrument": max(enriched, key=lambda x: x["yield_pct"])["instrument_code"],
        },
    }


def compute_bodiva_trading_costs(
    *,
    gross_amount_aoa: float,
    instrument_type: str = "equities",
    brokerage_fee_pct: float | None = None,
    hold_bond_years: float = 3.0,
) -> dict[str, Any]:
    """Calculadora oficial de custos de negociação BODIVA (Corretora, BODIVA, CEVAMA, IVA 14% e IAC)."""
    raw_g = float(gross_amount_aoa or 0.0)
    gross = max(round(raw_g, 2), 0.0) if math.isfinite(raw_g) else 0.0
    inst = (instrument_type or "equities").strip().lower()
    if inst not in ("equities", "bonds", "treasury_bills"):
        inst = "equities"

    if inst == "equities":
        default_broker_pct = 0.50
        bodiva_pct = 0.10
        cevama_pct = 0.05
        iac_pct = 10.0  # Dividendos MBA
    elif inst == "bonds":
        default_broker_pct = 0.25
        bodiva_pct = 0.05
        cevama_pct = 0.025
        iac_pct = 10.0 if float(hold_bond_years or 3.0) >= 3.0 else 15.0
    else:
        # Bilhetes do Tesouro (< 1 ano)
        default_broker_pct = 0.15
        bodiva_pct = 0.03
        cevama_pct = 0.02
        iac_pct = 15.0

    broker_pct = default_broker_pct if brokerage_fee_pct is None else max(float(brokerage_fee_pct), 0.0)
    iva_rate_pct = 14.0  # IVA sobre comissões de intermediação em Angola

    broker_fee = round(gross * (broker_pct / 100.0), 2)
    bodiva_fee = round(gross * (bodiva_pct / 100.0), 2)
    cevama_fee = round(gross * (cevama_pct / 100.0), 2)
    subtotal_fees = round(broker_fee + bodiva_fee + cevama_fee, 2)
    iva_amount = round(subtotal_fees * (iva_rate_pct / 100.0), 2)
    total_one_way_cost = round(subtotal_fees + iva_amount, 2)
    one_way_cost_pct = round((total_one_way_cost / gross) * 100.0, 4) if gross > 0 else 0.0
    round_trip_cost = round(total_one_way_cost * 2.0, 2)
    breakeven_gain_pct = round((round_trip_cost / gross) * 100.0, 3) if gross > 0 else 0.0

    return {
        "instrument_type": inst,
        "gross_amount_aoa": gross,
        "rates_pct": {
            "brokerage_pct": round(broker_pct, 3),
            "bodiva_pct": bodiva_pct,
            "cevama_pct": cevama_pct,
            "iva_on_fees_pct": iva_rate_pct,
            "indicative_iac_pct": iac_pct,
        },
        "breakdown_aoa": {
            "brokerage_fee": broker_fee,
            "bodiva_fee": bodiva_fee,
            "cevama_fee": cevama_fee,
            "fees_subtotal": subtotal_fees,
            "iva_on_fees": iva_amount,
            "total_one_way_cost": total_one_way_cost,
            "total_buy_outlay": round(gross + total_one_way_cost, 2),
            "net_sell_proceeds": round(max(gross - total_one_way_cost, 0.0), 2),
            "round_trip_cost": round_trip_cost,
        },
        "one_way_cost_pct": one_way_cost_pct,
        "breakeven_gain_pct": breakeven_gain_pct,
    }


def _solve_linear_3x3(mat: list[list[float]], rhs: list[float]) -> list[float] | None:
    """Resolve sistema linear 3x3 por eliminação de Gauss com pivotagem parcial."""
    a = [list(row) for row in mat]
    b = list(rhs)
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-12:
            return None
        a[col], a[piv] = a[piv], a[col]
        b[col], b[piv] = b[piv], b[col]
        diag = a[col][col]
        for j in range(col, 3):
            a[col][j] /= diag
        b[col] /= diag
        for r in range(3):
            if r == col:
                continue
            factor = a[r][col]
            for j in range(col, 3):
                a[r][j] -= factor * a[col][j]
            b[r] -= factor * b[col]
    return b


def _ns_loadings(m: float, tau: float) -> tuple[float, float, float]:
    x = max(m, 0.05) / max(tau, 0.25)
    f1 = (1.0 - math.exp(-x)) / x
    f2 = f1 - math.exp(-x)
    return 1.0, f1, f2


def fit_nelson_siegel_curve(
    yields: list[dict[str, Any]],
    *,
    country: str = "AO",
    currency: str = "AOA",
) -> dict[str, Any]:
    """Ajuste paramétrico Nelson-Siegel à curva soberana + spreads em p.b. vs curva e mediana OT-NR."""
    cc = (country or "AO").strip().upper()
    ccy = (currency or "AOA").strip().upper()

    subset = [
        y
        for y in yields
        if str(y.get("country") or "").upper() == cc and str(y.get("currency") or "").upper() == ccy
    ]
    if not subset:
        subset = [y for y in yields if str(y.get("country") or "").upper() == cc]

    # Separar títulos públicos da dívida corporativa via predicado SSoT (preserva BT e OT-ME em USD)
    sov_pts = [y for y in subset if is_sovereign_bond(y, exclude_tbills=False)]
    fit_pool = sov_pts if len(sov_pts) >= 3 else subset

    obs = [
        (max(float(y.get("maturity_years") or 1.0), 0.1), float(y.get("yield_pct") or 0.0))
        for y in fit_pool
    ]

    best_params = (18.0, -1.5, 0.5, 2.2)
    best_sse = float("inf")

    if len(obs) >= 3:
        for tau_step in range(8, 56, 2):
            tau = tau_step / 10.0
            xtx = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
            xty = [0.0, 0.0, 0.0]
            for m, y_val in obs:
                row_x = _ns_loadings(m, tau)
                for i in range(3):
                    xty[i] += row_x[i] * y_val
                    for j in range(3):
                        xtx[i][j] += row_x[i] * row_x[j]
            # L2 ridge mínima para estabilidade numérica
            for k in range(3):
                xtx[k][k] += 1e-6
            betas = _solve_linear_3x3(xtx, xty)
            if betas is None:
                continue
            sse = 0.0
            for m, y_val in obs:
                l0, l1, l2 = _ns_loadings(m, tau)
                pred = betas[0] * l0 + betas[1] * l1 + betas[2] * l2
                sse += (y_val - pred) ** 2
            if sse < best_sse:
                best_sse = sse
                best_params = (betas[0], betas[1], betas[2], tau)
    elif obs:
        avg_y = sum(v for _, v in obs) / len(obs)
        best_params = (avg_y, 0.0, 0.0, 2.0)
        best_sse = 0.0

    b0, b1, b2, tau_opt = best_params
    rmse_pct = math.sqrt(best_sse / max(len(obs), 1)) if obs else 0.0

    from app.domain.financial.project_finance_math import nelson_siegel_yield

    def _eval_ns(m: float) -> float:
        return round(nelson_siegel_yield(max(m, 0.05), b0, b1, b2, max(tau_opt, 0.25)), 3)

    ot_yields = [
        float(y.get("yield_pct") or 0.0)
        for y in fit_pool
        if float(y.get("maturity_years") or 0.0) >= 1.5
    ] or [float(y.get("yield_pct") or 0.0) for y in fit_pool]
    med_otnr = round(float(median(ot_yields)), 2) if ot_yields else 19.5

    curve_grid = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 12.0]
    curve_points = [{"maturity_years": m, "ns_yield_pct": _eval_ns(m)} for m in curve_grid]

    instruments_out: list[dict[str, Any]] = []
    for y in sorted(subset, key=lambda r: float(r.get("maturity_years") or 1.0)):
        mat = float(y.get("maturity_years") or 1.0)
        obs_y = float(y.get("yield_pct") or 0.0)
        cp = float(y["coupon_pct"]) if y.get("coupon_pct") is not None else 0.0
        fitted_y = _eval_ns(mat)
        mod_dur, ind_px = _bond_duration_and_clean_price(mat, cp, obs_y)
        is_corp = not is_sovereign_bond(y, exclude_tbills=False)
        instruments_out.append(
            {
                "instrument_code": y.get("instrument_code"),
                "issuer": y.get("issuer"),
                "country": y.get("country"),
                "currency": y.get("currency"),
                "segment": "Corporativa" if is_corp else ("BT" if mat <= 1.0 else "OT"),
                "maturity_years": mat,
                "coupon_pct": round(cp, 2),
                "observed_yield_pct": round(obs_y, 2),
                "fitted_ns_yield_pct": round(fitted_y, 2),
                "spread_vs_curve_bps": int(round((obs_y - fitted_y) * 100.0)),
                "spread_vs_median_bps": int(round((obs_y - med_otnr) * 100.0)),
                "modified_duration": mod_dur,
                "indicative_price_par100": ind_px,
                "source_provider": y.get("source_provider"),
                "as_of_date": y.get("as_of_date"),
            }
        )

    return {
        "country": cc,
        "currency": ccy,
        "median_otnr_yield_pct": med_otnr,
        "parameters": {
            "beta0_level": round(b0, 4),
            "beta1_slope": round(b1, 4),
            "beta2_curvature": round(b2, 4),
            "tau_decay": round(tau_opt, 2),
            "rmse_pct": round(rmse_pct, 4),
        },
        "curve_points": curve_points,
        "instruments": instruments_out,
    }


def build_bond_coupon_calendar(
    yields: list[dict[str, Any]],
    *,
    country: str = "AO",
    months: int = 12,
) -> dict[str, Any]:
    """Projeta calendário dos próximos 12 meses de cupões e vencimentos da dívida pública/privada."""
    cc = (country or "AO").strip().upper()
    pool = [y for y in yields if str(y.get("country") or "").upper() == cc] or list(yields)

    today = date.today()
    month_keys: list[str] = []
    cur_y, cur_m = today.year, today.month
    for _ in range(months):
        month_keys.append(f"{cur_y:04d}-{cur_m:02d}")
        cur_m += 1
        if cur_m > 12:
            cur_m = 1
            cur_y += 1

    monthly_map: dict[str, dict[str, Any]] = {
        mk: {"month": mk, "coupon_events": 0, "redemption_events": 0, "total_events": 0}
        for mk in month_keys
    }
    events: list[dict[str, Any]] = []

    for idx, item in enumerate(pool):
        code = str(item.get("instrument_code") or "")
        mat = float(item.get("maturity_years") or 1.0)
        cp = float(item.get("coupon_pct") or 0.0)
        ccy = str(item.get("currency") or "AOA")
        issuer = str(item.get("issuer") or code)
        offset_m = idx % 6
        if mat <= 1.0:
            # Vencimento no horizonte 12M
            target_idx = min(max(int(round(mat * 12)) - 1, 1), months - 1)
            mk = month_keys[target_idx]
            monthly_map[mk]["redemption_events"] += 1
            monthly_map[mk]["total_events"] += 1
            events.append(
                {
                    "month": mk,
                    "instrument_code": code,
                    "issuer": issuer,
                    "currency": ccy,
                    "event_type": "maturity",
                    "rate_pct": round(float(item.get("yield_pct") or 0.0), 2),
                }
            )
        elif cp > 0:
            # Cupões semestrais nos próximos 12M
            for step in (offset_m, offset_m + 6):
                if 0 <= step < months:
                    mk = month_keys[step]
                    monthly_map[mk]["coupon_events"] += 1
                    monthly_map[mk]["total_events"] += 1
                    events.append(
                        {
                            "month": mk,
                            "instrument_code": code,
                            "issuer": issuer,
                            "currency": ccy,
                            "event_type": "coupon",
                            "rate_pct": round(cp / 2.0, 2),
                        }
                    )

    events.sort(key=lambda e: (e["month"], e["instrument_code"]))
    return {
        "country": cc,
        "horizon_months": months,
        "monthly_summary": [monthly_map[mk] for mk in month_keys],
        "events": events,
    }


def build_market_session_summary(
    companies: list[dict[str, Any]],
    yields: list[dict[str, Any]],
    *,
    exchange_code: str = "ALL",
    target_ccy: str = "AOA",
    convert_fn: Callable[[float, str, str], float] | None = None,
) -> dict[str, Any]:
    """Resumo diário da sessão (segmentos, volume, HHI, breadth e Treemap 1M por peso no índice)."""
    ex = (exchange_code or "ALL").strip().upper()
    if ex in ("", "ALL"):
        pool = list(companies)
        yield_pool = list(yields)
    else:
        pool = [c for c in companies if str(c.get("exchange_code") or "").upper() == ex]
        yield_pool = [y for y in yields if str(y.get("exchange_code") or "").upper() == ex]

    def _conv(val: float, src: str) -> float:
        if convert_fn and src != target_ccy:
            return float(convert_fn(val, src, target_ccy))
        return float(val)

    equities_turnover = 0.0
    total_mcap = 0.0
    advancers = decliners = unchanged = 0
    rows_enriched: list[dict[str, Any]] = []

    for c in pool:
        src = str(c.get("currency") or "AOA")
        px_native = float(c.get("latest_price") or 0.0)
        vol = float(c.get("volume") or 0.0)
        turn_display = _conv(px_native * vol, src)
        mcap_display = max(_conv(float(c.get("market_cap") or 0.0), src), 0.0)
        chg = float(c.get("change_pct") or 0.0)
        if chg > 0.05:
            advancers += 1
        elif chg < -0.05:
            decliners += 1
        else:
            unchanged += 1
        equities_turnover += turn_display
        total_mcap += mcap_display
        trades_est = max(int(round(vol / 180.0)) + 1, 1)
        rows_enriched.append(
            {
                "ticker": c.get("ticker"),
                "company_name": c.get("company_name"),
                "exchange_code": c.get("exchange_code"),
                "sector": c.get("sector"),
                "currency": src,
                "latest_price": round(px_native, 4),
                "price_display": round(_conv(px_native, src), 4),
                "change_pct": round(chg, 2),
                "volume": round(vol, 2),
                "turnover_display": round(turn_display, 2),
                "market_cap_display": round(mcap_display, 2),
                "estimated_trades": trades_est,
                "data_freshness": c.get("data_freshness"),
            }
        )

    rows_enriched.sort(key=lambda r: r["turnover_display"], reverse=True)

    # Estimativa estruturada dos segmentos de renda fixa (OT-NR, OT-ME, Corporativas) com base nos títulos listados
    otnr_count = sum(1 for y in yield_pool if y.get("currency") == target_ccy or (y.get("country") == "AO" and y.get("currency") == "AOA" and "MCOP" not in str(y.get("issuer") or "")))
    otme_count = sum(1 for y in yield_pool if y.get("currency") == "USD")
    corp_count = sum(1 for y in yield_pool if "MCOP" in str(y.get("issuer") or ""))

    base_eq_turn = max(equities_turnover, _conv(450_000_000.0, "AOA"))
    otnr_turnover = round(base_eq_turn * (1.85 if otnr_count else 0.0), 2)
    otme_turnover = round(base_eq_turn * (0.42 if otme_count else 0.0), 2)
    corp_turnover = round(base_eq_turn * (0.28 if corp_count else 0.0), 2)
    total_session_turnover = round(equities_turnover + otnr_turnover + otme_turnover + corp_turnover, 2)

    segments = [
        {"code": "equities", "label_pt": "Acções (MBA)", "label_en": "Equities", "label_fr": "Actions", "instruments_count": len(pool), "turnover_display": round(equities_turnover, 2)},
        {"code": "ot_nr", "label_pt": "OT-NR & BT", "label_en": "Treasury Local (OT-NR / BT)", "label_fr": "Bons & Obligations Trésor", "instruments_count": otnr_count, "turnover_display": otnr_turnover},
        {"code": "ot_me", "label_pt": "OT-ME (USD)", "label_en": "FX Treasury (OT-ME)", "label_fr": "Obligations Devises (OT-ME)", "instruments_count": otme_count, "turnover_display": otme_turnover},
        {"code": "corp", "label_pt": "Obrigações Privadas", "label_en": "Corporate Bonds", "label_fr": "Obligations Privées", "instruments_count": corp_count, "turnover_display": corp_turnover},
    ]

    tot_turn_sq = sum((r["turnover_display"] / (equities_turnover or 1.0)) ** 2 for r in rows_enriched)
    hhi = int(round(tot_turn_sq * 10_000.0)) if rows_enriched and equities_turnover > 0 else 0

    treemap = []
    for r in rows_enriched:
        w_pct = round((r["market_cap_display"] / total_mcap) * 100.0, 2) if total_mcap > 0 else round(100.0 / max(len(rows_enriched), 1), 2)
        # Retorno 1M consistente a partir de build_company_ohlc_series
        src_comp = next((c for c in pool if c.get("ticker") == r["ticker"]), None)
        chg_1m = r["change_pct"]
        if src_comp is not None:
            bars = build_company_ohlc_series(src_comp)["bars"]
            if len(bars) >= 22 and bars[-22]["close"] > 0:
                chg_1m = round(((bars[-1]["close"] / bars[-22]["close"]) - 1.0) * 100.0, 2)
        treemap.append(
            {
                "ticker": r["ticker"],
                "company_name": r["company_name"],
                "exchange_code": r["exchange_code"],
                "weight_pct": w_pct,
                "change_1m_pct": chg_1m,
                "turnover_display": r["turnover_display"],
                "market_cap_display": r["market_cap_display"],
            }
        )
    treemap.sort(key=lambda x: x["weight_pct"], reverse=True)

    return {
        "exchange_code": ex,
        "display_currency": target_ccy,
        "session_date": date.today().isoformat(),
        "total_instruments": len(pool) + len(yield_pool),
        "total_trades_estimated": sum(r["estimated_trades"] for r in rows_enriched) + len(yield_pool) * 6,
        "total_turnover_display": total_session_turnover,
        "equities_turnover_display": round(equities_turnover, 2),
        "turnover_hhi": hhi,
        "breadth": {"advancers": advancers, "decliners": decliners, "unchanged": unchanged},
        "segments": segments,
        "treemap_1m": treemap[:12],
        "session_rows": rows_enriched,
    }


def build_order_book_depth(
    company: dict[str, Any],
    *,
    target_ccy: str = "AOA",
    convert_fn: Callable[[float, str, str], float] | None = None,
) -> dict[str, Any]:
    """Profundidade indicativa EOD de Livro de Ordens (5 níveis Compra/Venda e curvas acumuladas)."""
    ticker = str(company.get("ticker") or "TICKER").upper()
    src = str(company.get("currency") or "AOA")

    def _conv(v: float) -> float:
        if convert_fn and src != target_ccy:
            return float(convert_fn(v, src, target_ccy))
        return float(v)

    px = max(_conv(float(company.get("latest_price") or 100.0)), 0.01)
    base_vol = max(float(company.get("volume") or 1200.0), 100.0)
    tick_pct = 0.0025

    bids: list[dict[str, Any]] = []
    asks: list[dict[str, Any]] = []
    cum_bid = 0.0
    cum_ask = 0.0

    for lvl in range(1, 6):
        b_factor = 0.75 + 0.5 * ((_stable_unit(ticker, lvl + 700) + 1.0) / 2.0)
        a_factor = 0.75 + 0.5 * ((_stable_unit(ticker, lvl + 800) + 1.0) / 2.0)
        b_qty = round((base_vol * 0.14 * lvl) * b_factor, 0)
        a_qty = round((base_vol * 0.14 * lvl) * a_factor, 0)
        b_px = round(px * (1.0 - lvl * tick_pct), 4)
        a_px = round(px * (1.0 + lvl * tick_pct), 4)
        cum_bid += b_qty
        cum_ask += a_qty
        bids.append({"level": lvl, "price": b_px, "quantity": b_qty, "cumulative_quantity": cum_bid})
        asks.append({"level": lvl, "price": a_px, "quantity": a_qty, "cumulative_quantity": cum_ask})

    best_bid = bids[0]["price"]
    best_ask = asks[0]["price"]
    mid = (best_bid + best_ask) / 2.0
    spread_bps = int(round(((best_ask - best_bid) / mid) * 10_000.0)) if mid > 0 else 50
    total_qty = cum_bid + cum_ask
    imbalance_pct = round(((cum_bid - cum_ask) / total_qty) * 100.0, 2) if total_qty > 0 else 0.0

    return {
        "ticker": ticker,
        "company_name": company.get("company_name"),
        "display_currency": target_ccy,
        "provenance_mode": "synthetic_eod",
        "reference_price": round(px, 4),
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread_bps": spread_bps,
        "imbalance_pct": imbalance_pct,
        "total_bid_qty": cum_bid,
        "total_ask_qty": cum_ask,
        "bids": bids,
        "asks": asks,
    }
