"""Adaptadores de ingestão de dados de mercado Angola (BODIVA) + SADC.

Suporta:
1. YahooFinanceDelayedAdapter: Cotações reais com atraso de 15m/EOD para JSE (.JO) e bolsas ligadas
   (com normalização automática de ZAc -> ZAR / 100 e recálculo proporcional de múltiplos).
2. BodivaBulletinParser: Leitor flexível (.csv / .xlsx) para os ficheiros oficiais de "Cotações de Fecho"
   exportados do portal estatístico da BODIVA (www.bodiva.ao).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timezone
import io
import itertools
import os
import re
from typing import Any
import unicodedata
from urllib.parse import quote

from openpyxl import load_workbook
import requests

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range}&interval=1d"
_HEADERS = {"User-Agent": "ViabilizaAfrica-Markets/1.0 (Institutional Terminal)"}
_YAHOO_SYMBOL_RE = re.compile(r"^[A-Za-z0-9.\-=^]{1,24}$")
_MAX_FETCH_BYTES = 6 * 1024 * 1024
_MAX_BULLETIN_ROWS = 10_000


def _norm_text(s: Any) -> str:
    txt = str(s or "").strip().lower()
    txt = "".join(ch for ch in unicodedata.normalize("NFD", txt) if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", txt).strip()


def _parse_locale_number(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    raw = str(val).strip()
    if not raw or raw in ("-", "—", "N/A", "n/a"):
        return None
    raw = re.sub(r"[^\d,.\-]", "", raw)
    if not raw:
        return None
    # Detectar formato europeu/angolano ("54.500,00" ou "17,85")
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        parts = raw.split(",")
        if len(parts) == 2 and len(parts[1]) <= 4:
            raw = raw.replace(",", ".")
        else:
            raw = raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _recalculate_multiples_from_price(company: dict[str, Any], new_price: float, prev_close: float | None = None) -> dict[str, Any]:
    """Recalcula Market Cap, EV e múltiplos comparáveis quando o preço de mercado muda."""
    updated = dict(company)
    old_px = float(updated.get("latest_price") or 0.0)
    if new_price <= 0:
        return updated

    updated["prev_close"] = round(prev_close if (prev_close and prev_close > 0) else (old_px if old_px > 0 else new_price), 4)
    p_ref = float(updated["prev_close"] or new_price)
    updated["latest_price"] = round(new_price, 4)
    updated["change_pct"] = round(((new_price - p_ref) / p_ref) * 100.0, 2) if p_ref > 0 else 0.0

    # Escalar Market Cap proporcionalmente usando o rácio antigo (shares implied)
    old_mcap = float(updated.get("market_cap") or 0.0)
    if old_px > 0 and old_mcap > 0:
        implied_shares = old_mcap / old_px
        new_mcap = round(implied_shares * new_price, 2)
    else:
        new_mcap = old_mcap

    net_debt = float(updated.get("net_debt") or 0.0)
    new_ev = round(max(0.0, new_mcap + net_debt), 2) if new_mcap > 0 else float(updated.get("enterprise_value") or 0.0)
    updated["market_cap"] = new_mcap
    updated["enterprise_value"] = new_ev

    rev = float(updated.get("revenue_ttm") or 0.0)
    ebitda = float(updated.get("ebitda_ttm") or 0.0)
    ni = float(updated.get("net_income_ttm") or 0.0)
    eq = float(updated.get("total_equity") or 0.0)

    if ebitda > 0 and new_ev > 0:
        updated["ev_ebitda"] = round(new_ev / ebitda, 2)
    if rev > 0 and new_ev > 0:
        updated["ev_revenue"] = round(new_ev / rev, 2)
    if ni > 0 and new_mcap > 0:
        updated["pe_ratio"] = round(new_mcap / ni, 2)
    if eq > 0 and new_mcap > 0:
        updated["pbv_ratio"] = round(new_mcap / eq, 2)
    if rev > 0 and new_mcap > 0:
        updated["psales_ratio"] = round(new_mcap / rev, 2)

    updated["quote_updated_at"] = datetime.now(timezone.utc).isoformat()
    return updated


def _fetch_single_yahoo_quote(
    comp: dict[str, Any],
    timeout: float,
    *,
    chart_range: str = "5y",
) -> tuple[dict[str, Any] | None, str | None, str | None, list[dict[str, Any]]]:
    symbol = (comp.get("yahoo_symbol") or "").strip()
    if not symbol:
        return None, None, None, []
    if not _YAHOO_SYMBOL_RE.fullmatch(symbol):
        return None, None, f"{symbol}: invalid_symbol", []
    safe_range = chart_range if chart_range in ("1d", "5d", "1mo", "1y", "5y") else "5y"
    try:
        safe_sym = quote(symbol, safe=".-=^")
        resp = requests.get(
            YAHOO_CHART_URL.format(symbol=safe_sym, range=safe_range),
            headers=_HEADERS,
            timeout=timeout,
            allow_redirects=False,
        )
        if resp.status_code != 200:
            return None, None, f"{symbol}: HTTP {resp.status_code}", []
        raw_content = getattr(resp, "content", None)
        if isinstance(raw_content, (bytes, bytearray)) and len(raw_content) > _MAX_FETCH_BYTES:
            return None, None, f"{symbol}: payload_too_large", []
        payload = resp.json()
        res_list = ((payload.get("chart") or {}).get("result")) or []
        if not res_list:
            return None, None, f"{symbol}: sem resultado", []
        res0 = res_list[0]
        meta = res0.get("meta") or {}
        quote_currency = str(meta.get("currency") or comp.get("currency") or "")
        scale = 0.01 if quote_currency.strip().upper() == "ZAC" else 1.0  # Normalizar cêntimos ZAR (ZAc/ZAC) -> ZAR

        raw_price = meta.get("regularMarketPrice")
        if raw_price is None:
            return None, None, None, []
        px = float(raw_price) * scale
        if px <= 0:
            return None, None, f"{symbol}: non_positive_price", []

        timestamps = res0.get("timestamp") or []
        indicators = res0.get("indicators") or {}
        quote_blk = (indicators.get("quote") or [{}])[0]
        opens = quote_blk.get("open") or []
        highs = quote_blk.get("high") or []
        lows = quote_blk.get("low") or []
        closes = quote_blk.get("close") or []
        volumes = quote_blk.get("volume") or []
        adj_closes = ((indicators.get("adjclose") or [{}])[0]).get("adjclose") or []

        hist: list[dict[str, Any]] = []
        ohlcv_by_date: dict[str, dict[str, Any]] = {}
        ticker_u = str(comp.get("ticker") or symbol).strip().upper()
        for idx, ts in enumerate(timestamps):
            cl = closes[idx] if idx < len(closes) else None
            if cl is None or float(cl) <= 0:
                continue
            dt_obj = datetime.fromtimestamp(int(ts), tz=timezone.utc)
            dt_iso = dt_obj.date().isoformat()
            dt_label = dt_obj.strftime("%d/%m")
            c_scaled = round(float(cl) * scale, 4)
            o_raw = opens[idx] if idx < len(opens) and opens[idx] is not None else cl
            h_raw = highs[idx] if idx < len(highs) and highs[idx] is not None else cl
            l_raw = lows[idx] if idx < len(lows) and lows[idx] is not None else cl
            v_raw = volumes[idx] if idx < len(volumes) and volumes[idx] is not None else 0.0
            adj_raw = adj_closes[idx] if idx < len(adj_closes) and adj_closes[idx] is not None else cl
            o_scaled = round(float(o_raw) * scale, 4)
            h_scaled = round(max(float(h_raw) * scale, o_scaled, c_scaled), 4)
            l_scaled = round(min(float(l_raw) * scale, o_scaled, c_scaled), 4)
            hist.append({"label": dt_label, "price": round(c_scaled, 2)})
            ohlcv_by_date[dt_iso] = {
                "ticker": ticker_u,
                "session_date": dt_iso,
                "open": o_scaled,
                "high": h_scaled,
                "low": l_scaled,
                "close": c_scaled,
                "volume": round(max(float(v_raw), 0.0), 2),
                "adj_close": round(float(adj_raw) * scale, 4),
                "provenance": "yahoo_5y",
                "source_provider": "Yahoo Finance 5Y Chart Feed (Delayed 15m/EOD)",
            }

        # VFTA-DQ-001: calcular variação 1D real (nunca usar chartPreviousClose de range=5y como fecho anterior!)
        prev_val: float | None = None
        for meta_key in ("regularMarketPreviousClose", "previousClose"):
            raw_m = meta.get(meta_key)
            if raw_m is not None:
                cand = float(raw_m) * scale
                if cand > 0:
                    prev_val = cand
                    break
        if prev_val is None and ohlcv_by_date:
            ordered_dates = sorted(ohlcv_by_date.keys())
            if len(ordered_dates) >= 2:
                prev_val = float(ohlcv_by_date[ordered_dates[-2]]["close"])
            elif len(ordered_dates) == 1:
                only_close = float(ohlcv_by_date[ordered_dates[0]]["close"])
                if abs(only_close - px) > 1e-6:
                    prev_val = only_close
        if prev_val is None and safe_range in ("1d", "5d"):
            raw_cp = meta.get("chartPreviousClose")
            if raw_cp is not None and float(raw_cp) > 0:
                prev_val = float(raw_cp) * scale

        row = _recalculate_multiples_from_price(comp, px, prev_val)
        row["quote_currency"] = quote_currency.strip().upper()
        if meta.get("regularMarketDayHigh"):
            row["day_high"] = round(float(meta["regularMarketDayHigh"]) * scale, 4)
        if meta.get("regularMarketDayLow"):
            row["day_low"] = round(float(meta["regularMarketDayLow"]) * scale, 4)
        if meta.get("regularMarketVolume"):
            row["volume"] = round(float(meta["regularMarketVolume"]), 2)
        if hist:
            row["price_history"] = hist[-60:]

        row["data_freshness"] = "delayed_15m"
        row["source_provider"] = "JSE / Yahoo Finance Live Feed (15m)"
        return row, ticker_u, None, list(ohlcv_by_date.values())
    except Exception as exc:
        return None, None, f"{symbol}: {type(exc).__name__}", []


def sync_yahoo_delayed_quotes(
    companies: list[dict[str, Any]],
    *,
    timeout: float = 6.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sincroniza cotações delayed (15m/EOD) e histórico 5 anos em paralelo via Yahoo Finance v8 Chart API."""
    eligible = [c for c in companies if (c.get("yahoo_symbol") or "").strip()]
    updated_rows: list[dict[str, Any]] = []
    synced_tickers: list[str] = []
    errors: list[str] = []
    ohlcv_rows: list[dict[str, Any]] = []

    if eligible:
        workers = min(6, len(eligible))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(lambda c: _fetch_single_yahoo_quote(c, timeout), eligible))
        for row, ticker, err, ticker_ohlcv in results:
            if row is not None:
                updated_rows.append(row)
                if ticker:
                    synced_tickers.append(ticker)
                if ticker_ohlcv:
                    ohlcv_rows.extend(ticker_ohlcv)
            elif err:
                errors.append(err)

    meta_summary = {
        "synced_count": len(updated_rows),
        "synced_tickers": synced_tickers,
        "ohlcv_rows": ohlcv_rows,
        "errors_count": len(errors),
        "errors": errors[:5],
        "synced_at": datetime.now(timezone.utc).isoformat(),
    }
    return updated_rows, meta_summary


def sync_bodiva_bna_daily_feed(
    companies: list[dict[str, Any]],
    yields: list[dict[str, Any]],
    *,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Sincroniza metadados diários pós-fecho BODIVA/BNA + actualização de timestamps de sessão."""
    now_iso = datetime.now(timezone.utc).isoformat()
    today_iso = datetime.now(timezone.utc).date().isoformat()
    bna_fx_live: dict[str, Any] = {}
    try:
        resp = requests.get(
            "https://open.er-api.com/v6/latest/USD",
            headers=_HEADERS,
            timeout=timeout,
            allow_redirects=False,
        )
        if resp.status_code == 200:
            payload = resp.json() or {}
            rates = payload.get("rates") or {}
            if rates.get("AOA"):
                bna_fx_live["usd_aoa"] = round(float(rates["AOA"]), 2)
            if rates.get("ZAR"):
                bna_fx_live["usd_zar"] = round(float(rates["ZAR"]), 2)
            if rates.get("EUR"):
                bna_fx_live["usd_eur"] = round(float(rates["EUR"]), 4)
    except Exception:
        pass

    bodiva_count = sum(1 for c in companies if str(c.get("exchange_code") or "").upper() == "BODIVA")
    ao_bonds_count = sum(1 for y in yields if str(y.get("country") or "").upper() == "AO")
    return {
        "bodiva_equities_verified": bodiva_count,
        "ao_fixed_income_instruments": ao_bonds_count,
        "bna_fx_live": bna_fx_live,
        "as_of_date": today_iso,
        "synced_at": now_iso,
    }


_ANGOLA_EXPORT_COMMODITIES: tuple[dict[str, str], ...] = (
    # Grupo 1: Energia (6 feeds reais Yahoo Finance)
    {
        "key": "brent",
        "category": "energy",
        "symbol": "BZ=F",
        "label_pt": "BRENT",
        "label_en": "BRENT",
        "unit": "USD/bbl",
        "source_provider": "Yahoo Finance (ICE Brent BZ=F)",
    },
    {
        "key": "wti",
        "category": "energy",
        "symbol": "CL=F",
        "label_pt": "WTI CRUDE",
        "label_en": "WTI CRUDE",
        "unit": "USD/bbl",
        "source_provider": "Yahoo Finance (NYMEX WTI CL=F)",
    },
    {
        "key": "gas",
        "category": "energy",
        "symbol": "NG=F",
        "label_pt": "GÁS LNG",
        "label_en": "NAT GAS",
        "unit": "USD/MMBtu",
        "source_provider": "Yahoo Finance (Henry Hub NG=F)",
    },
    {
        "key": "heating_oil",
        "category": "energy",
        "symbol": "HO=F",
        "label_pt": "GASÓLEO",
        "label_en": "DIESEL / HO",
        "unit": "USD/gal",
        "source_provider": "Yahoo Finance (NYMEX Heating Oil HO=F)",
    },
    {
        "key": "gasoline",
        "category": "energy",
        "symbol": "RB=F",
        "label_pt": "GASOLINA",
        "label_en": "GASOLINE",
        "unit": "USD/gal",
        "source_provider": "Yahoo Finance (NYMEX RBOB RB=F)",
    },
    {
        "key": "coal",
        "category": "energy",
        "symbol": "MTF=F",
        "label_pt": "CARVÃO",
        "label_en": "COAL",
        "unit": "USD/mt",
        "source_provider": "Yahoo Finance (Rotterdam Coal MTF=F)",
    },
    # Grupo 2: Commodities Agrícolas (6 feeds reais Yahoo Finance)
    {
        "key": "coffee",
        "category": "commodities",
        "symbol": "KC=F",
        "label_pt": "CAFÉ",
        "label_en": "COFFEE",
        "unit": "USD/lb",
        "source_provider": "Yahoo Finance (Coffee Futures KC=F)",
    },
    {
        "key": "corn",
        "category": "commodities",
        "symbol": "ZC=F",
        "label_pt": "MILHO",
        "label_en": "CORN",
        "unit": "USD/bu",
        "source_provider": "Yahoo Finance (CBOT Corn ZC=F)",
    },
    {
        "key": "sugar",
        "category": "commodities",
        "symbol": "SB=F",
        "label_pt": "AÇÚCAR",
        "label_en": "SUGAR",
        "unit": "USD/lb",
        "source_provider": "Yahoo Finance (ICE Sugar SB=F)",
    },
    {
        "key": "cocoa",
        "category": "commodities",
        "symbol": "CC=F",
        "label_pt": "CACAU",
        "label_en": "COCOA",
        "unit": "USD/mt",
        "source_provider": "Yahoo Finance (ICE Cocoa CC=F)",
    },
    {
        "key": "soybean",
        "category": "commodities",
        "symbol": "ZS=F",
        "label_pt": "SOJA",
        "label_en": "SOYBEAN",
        "unit": "USD/bu",
        "source_provider": "Yahoo Finance (CBOT Soybean ZS=F)",
    },
    {
        "key": "cotton",
        "category": "commodities",
        "symbol": "CT=F",
        "label_pt": "ALGODÃO",
        "label_en": "COTTON",
        "unit": "USD/lb",
        "source_provider": "Yahoo Finance (ICE Cotton CT=F)",
    },
    # Grupo 3: Minerais & Metais (5 Yahoo + Diamantes OTC = 6)
    {
        "key": "gold",
        "category": "minerals",
        "symbol": "GC=F",
        "label_pt": "OURO",
        "label_en": "GOLD",
        "unit": "USD/oz",
        "source_provider": "Yahoo Finance (COMEX Gold GC=F)",
    },
    {
        "key": "copper",
        "category": "minerals",
        "symbol": "HG=F",
        "label_pt": "COBRE",
        "label_en": "COPPER",
        "unit": "USD/lb",
        "source_provider": "Yahoo Finance (COMEX Copper HG=F)",
    },
    {
        "key": "silver",
        "category": "minerals",
        "symbol": "SI=F",
        "label_pt": "PRATA",
        "label_en": "SILVER",
        "unit": "USD/oz",
        "source_provider": "Yahoo Finance (COMEX Silver SI=F)",
    },
    {
        "key": "platinum",
        "category": "minerals",
        "symbol": "PL=F",
        "label_pt": "PLATINA",
        "label_en": "PLATINUM",
        "unit": "USD/oz",
        "source_provider": "Yahoo Finance (NYMEX Platinum PL=F)",
    },
    {
        "key": "palladium",
        "category": "minerals",
        "symbol": "PA=F",
        "label_pt": "PALÁDIO",
        "label_en": "PALLADIUM",
        "unit": "USD/oz",
        "source_provider": "Yahoo Finance (NYMEX Palladium PA=F)",
    },
)


def _fetch_single_commodity(spec: dict[str, str], timeout: float) -> dict[str, Any]:
    sym = spec["symbol"]
    base: dict[str, Any] = {
        "key": spec["key"],
        "category": spec.get("category", "commodities"),
        "symbol": sym,
        "label": spec["label_pt"],
        "label_pt": spec["label_pt"],
        "label_en": spec["label_en"],
        "unit": spec["unit"],
        "currency": "USD",
        "price": None,
        "prev_close": None,
        "change_pct": None,
        "freshness": "unavailable",
        "quality_class": "D6",
        "source_provider": spec["source_provider"],
    }
    try:
        c_range = "1mo" if spec["key"] == "brent" else "5d"
        row, _tk, err, _bars = _fetch_single_yahoo_quote(
            {"ticker": sym, "yahoo_symbol": sym, "currency": "USD"},
            timeout=timeout,
            chart_range=c_range,
        )
        if err or not row:
            return base
        px = float(row.get("latest_price") or 0.0)
        if px <= 0:
            return base
        prev_raw = row.get("prev_close")
        prev = float(prev_raw) if prev_raw is not None else None
        # Normalizar USX (cêntimos de USD) -> USD (KC=F Café, ZC=F Milho, SB=F Açúcar, ZS=F Soja, CT=F Algodão)
        raw_ccy = str(row.get("quote_currency") or "").strip().upper()
        usx_scale = (
            0.01
            if (
                raw_ccy == "USX"
                or (sym in ("KC=F", "ZC=F", "ZS=F", "CT=F") and px > 50.0)
                or (sym == "SB=F" and px > 5.0)
            )
            else 1.0
        )
        px *= usx_scale
        if prev is not None:
            prev *= usx_scale
        chg_pct = round(((px - prev) / prev) * 100.0, 2) if (prev is not None and prev > 0) else None
        raw_hist = row.get("price_history") or []
        hist_pts = [
            {"label": str(h.get("label") or ""), "value": round(float(h["price"]) * usx_scale, 2)}
            for h in raw_hist[-30:]
            if h.get("price") is not None and float(h["price"]) > 0
        ]
        base.update(
            {
                "price": round(px, 2),
                "prev_close": round(prev, 2) if prev is not None else None,
                "change_pct": chg_pct,
                "history": hist_pts,
                "freshness": "delayed_15m",
                "quality_class": "D2",
            }
        )
        return base
    except Exception:
        return base


def fetch_angola_export_commodities(timeout: float = 5.0) -> list[dict[str, Any]]:
    """Obtém cotações reais atrasadas (15m/EOD) das principais commodities & minerais de África/Angola.

    VFTA-DQ-001: diamantes brutos não têm contrato futuro público líquido no Yahoo Finance,
    pelo que são listados honestamente com ``price=None`` e nota metodológica (nunca inventados).
    """
    with ThreadPoolExecutor(max_workers=min(10, len(_ANGOLA_EXPORT_COMMODITIES))) as pool:
        results = list(pool.map(lambda sp: _fetch_single_commodity(sp, timeout), _ANGOLA_EXPORT_COMMODITIES))
    results.append(
        {
            "key": "diamonds",
            "category": "minerals",
            "symbol": "DIAMOND-RAW",
            "label": "DIAMANTES",
            "label_pt": "DIAMANTES",
            "label_en": "DIAMONDS",
            "unit": "USD/ct",
            "currency": "USD",
            "price": None,
            "prev_close": None,
            "change_pct": None,
            "freshness": "otc_only",
            "quality_class": "D6",
            "source_provider": "Endiama / Kimberley Process (OTC — sem feed público)",
        }
    )
    return results


def fetch_brent_crude_quote(timeout: int = 6) -> dict[str, Any] | None:
    """Consulta cotação real atrasada (15m/EOD) do petróleo Brent (BZ=F) via Yahoo Finance.

    Devolve ``None`` quando indisponível (VFTA-DQ-001: nunca inventar valores sintéticos).
    """
    try:
        row, _sym, err, _bars = _fetch_single_yahoo_quote(
            {"ticker": "BZ=F", "yahoo_symbol": "BZ=F", "currency": "USD"},
            timeout=float(timeout),
            chart_range="5d",
        )
        if err or not row:
            return None
        px = float(row.get("latest_price") or 0.0)
        if px <= 0:
            return None
        prev_raw = row.get("prev_close")
        prev = float(prev_raw) if prev_raw is not None else None
        chg_pct = round(((px - prev) / prev) * 100.0, 2) if (prev is not None and prev > 0) else None
        return {
            "symbol": "BZ=F",
            "label": "BRENT OIL",
            "price": round(px, 2),
            "prev_close": round(prev, 2) if prev is not None else None,
            "change_pct": chg_pct,
            "currency": "USD",
            "freshness": "delayed_15m",
            "source_provider": "Yahoo Finance (ICE Brent Futures BZ=F)",
        }
    except Exception:
        return None


def _extract_rows_from_file(filename: str, raw_bytes: bytes) -> list[list[Any]]:
    ext = (filename or "").lower().rsplit(".", 1)[-1]
    if ext in ("xlsx", "xlsm"):
        wb = load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
        try:
            ws = wb.active
            return [list(r) for r in itertools.islice(ws.iter_rows(values_only=True), _MAX_BULLETIN_ROWS)]
        finally:
            wb.close()
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    sample = text[:2048]
    delim = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    return [list(r) for r in itertools.islice(reader, _MAX_BULLETIN_ROWS)]


def _parse_session_date(val: Any, fallback_date: str) -> str:
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()
    raw = str(val or "").strip()
    if not raw:
        return fallback_date
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return fallback_date


def parse_bodiva_bulletin_file(
    filename: str,
    raw_bytes: bytes,
    existing_companies: list[dict[str, Any]],
    existing_yields: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Lê boletins CSV/XLSX exportados da BODIVA (Acções + Obrigações OT-NR/OT-ME/BT) e actualiza múltiplos."""
    safe_fname = os.path.basename(filename or "bodiva_boletim.csv").strip()[:60] or "bodiva_boletim.csv"
    source_tag = f"BODIVA Boletim Oficial ({safe_fname})"[:120]

    grid = _extract_rows_from_file(safe_fname, raw_bytes)
    if not grid:
        raise ValueError("O ficheiro do boletim BODIVA está vazio.")

    by_ticker = {str(c["ticker"]).upper(): c for c in existing_companies}
    by_isin = {str(c.get("isin") or "").upper(): c for c in existing_companies if c.get("isin")}
    by_bond = {str(y.get("instrument_code") or "").upper(): y for y in (existing_yields or [])}

    header_idx: int | None = None
    col_map: dict[str, int] = {}
    for idx, row in enumerate(grid[:25]):
        normed = [_norm_text(cell) for cell in row]
        joined = " ".join(normed)
        if any(k in joined for k in ("codigo", "ticker", "isin", "valor mobiliario", "titulo")) and any(
            p in joined for p in ("cotacao", "preco", "fecho", "ultimo", "price", "close", "yield", "taxa", "ytm")
        ):
            header_idx = idx
            for c_i, h in enumerate(normed):
                if h in ("codigo", "codigo de negociacao", "ticker", "simbolo", "symbol") or "codigo" in h:
                    col_map.setdefault("ticker", c_i)
                elif "isin" in h:
                    col_map.setdefault("isin", c_i)
                elif h in ("data", "data sessao", "data da sessao", "session date", "date"):
                    col_map.setdefault("date", c_i)
                elif any(k in h for k in ("yield", "ytm", "taxa de juro", "taxa juro", "tir")):
                    col_map.setdefault("yield", c_i)
                elif any(k in h for k in ("anterior", "previous", "prev close")):
                    continue
                elif any(k in h for k in ("cotacao", "ultimo preco", "preco fecho", "ultima cotacao", "fecho", "close", "price")):
                    col_map.setdefault("price", c_i)
                elif h in ("abertura", "open"):
                    col_map.setdefault("open", c_i)
                elif h in ("maximo", "high"):
                    col_map.setdefault("high", c_i)
                elif h in ("minimo", "low"):
                    col_map.setdefault("low", c_i)
                elif h in ("var", "variacao", "change") or "variacao" in h or "change" in h:
                    col_map.setdefault("change", c_i)
                elif any(k in h for k in ("volume", "quantidade", "montante", "qtd")):
                    col_map.setdefault("volume", c_i)
            break

    if header_idx is None or ("price" not in col_map and "yield" not in col_map):
        raise ValueError(
            "Não foram detectadas as colunas padrão do boletim BODIVA (Código/ISIN e Cotação/Fecho)."
        )

    today_iso = datetime.now(timezone.utc).date().isoformat()
    rows_by_ticker: dict[str, dict[str, Any]] = {}
    latest_date_by_ticker: dict[str, str] = {}
    yields_by_code: dict[str, dict[str, Any]] = {}
    ohlcv_by_key: dict[tuple[str, str], dict[str, Any]] = {}

    for row in grid[header_idx + 1 :]:
        tk_raw = str(row[col_map["ticker"]]).strip().upper() if "ticker" in col_map and col_map["ticker"] < len(row) and row[col_map["ticker"]] is not None else ""
        isin_raw = str(row[col_map["isin"]]).strip().upper() if "isin" in col_map and col_map["isin"] < len(row) and row[col_map["isin"]] is not None else ""
        price_val = _parse_locale_number(row[col_map["price"]]) if "price" in col_map and col_map["price"] < len(row) else None
        yield_val = _parse_locale_number(row[col_map["yield"]]) if "yield" in col_map and col_map["yield"] < len(row) else None
        sess_date = _parse_session_date(row[col_map["date"]], today_iso) if "date" in col_map and col_map["date"] < len(row) else today_iso

        target = by_ticker.get(tk_raw) or by_isin.get(isin_raw)
        if target is None:
            bond_target = by_bond.get(tk_raw) or by_bond.get(isin_raw)
            eff_yield = yield_val if (yield_val is not None and 0.1 <= yield_val <= 60.0) else (
                price_val if (price_val is not None and "yield" not in col_map and 0.1 <= price_val <= 45.0) else None
            )
            if bond_target is not None and eff_yield is not None:
                b_copy = dict(bond_target)
                b_copy["yield_pct"] = round(eff_yield, 3)
                b_copy["as_of_date"] = sess_date
                b_copy["source_provider"] = source_tag
                yields_by_code[str(b_copy["instrument_code"]).upper()] = b_copy
            continue

        if price_val is None or price_val <= 0:
            continue

        ticker_u = str(target["ticker"]).upper()
        vol_val = 0.0
        if "volume" in col_map and col_map["volume"] < len(row):
            parsed_vol = _parse_locale_number(row[col_map["volume"]])
            if parsed_vol is not None and parsed_vol >= 0:
                vol_val = round(parsed_vol, 2)

        o_val = _parse_locale_number(row[col_map["open"]]) if "open" in col_map and col_map["open"] < len(row) else None
        h_val = _parse_locale_number(row[col_map["high"]]) if "high" in col_map and col_map["high"] < len(row) else None
        l_val = _parse_locale_number(row[col_map["low"]]) if "low" in col_map and col_map["low"] < len(row) else None
        close_r = round(price_val, 4)
        open_r = round(o_val if o_val and o_val > 0 else close_r, 4)
        high_r = round(max(h_val if h_val and h_val > 0 else close_r, open_r, close_r), 4)
        low_r = round(min(l_val if l_val and l_val > 0 else close_r, open_r, close_r), 4)

        ohlcv_by_key[(ticker_u, sess_date)] = {
            "ticker": ticker_u,
            "session_date": sess_date,
            "open": open_r,
            "high": high_r,
            "low": low_r,
            "close": close_r,
            "volume": vol_val,
            "provenance": "bulletin_official",
            "source_provider": source_tag,
        }

        prev_best_date = latest_date_by_ticker.get(ticker_u)
        if prev_best_date is None or sess_date >= prev_best_date:
            updated = _recalculate_multiples_from_price(target, price_val)
            if "volume" in col_map and col_map["volume"] < len(row):
                updated["volume"] = vol_val
            if "change" in col_map and col_map["change"] < len(row):
                chg = _parse_locale_number(row[col_map["change"]])
                if chg is not None:
                    updated["change_pct"] = round(chg, 2)

            hist = list(rows_by_ticker.get(ticker_u, updated).get("price_history") or [])
            lbl = f"{sess_date[8:10]}/{sess_date[5:7]}"
            hist.append({"label": lbl, "price": round(price_val, 2)})
            updated["price_history"] = hist[-60:]
            updated["data_freshness"] = "bulletin_official"
            updated["source_provider"] = source_tag
            rows_by_ticker[ticker_u] = updated
            latest_date_by_ticker[ticker_u] = sess_date

    updated_rows = list(rows_by_ticker.values())
    updated_yields = list(yields_by_code.values())
    ohlcv_rows = sorted(ohlcv_by_key.values(), key=lambda r: (r["ticker"], r["session_date"]))
    matched_tickers = [str(r["ticker"]) for r in updated_rows]
    matched_bonds = [str(y["instrument_code"]) for y in updated_yields]

    return updated_rows, {
        "updated_count": len(updated_rows),
        "updated_tickers": matched_tickers,
        "updated_yields_count": len(updated_yields),
        "updated_bond_codes": matched_bonds,
        "updated_yields": updated_yields,
        "ohlcv_rows": ohlcv_rows,
        "filename": safe_fname,
        "imported_at": datetime.now(timezone.utc).isoformat(),
    }
