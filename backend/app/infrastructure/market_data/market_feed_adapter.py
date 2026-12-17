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
from datetime import datetime, timezone
import io
import itertools
import os
import re
from typing import Any
import unicodedata
from urllib.parse import quote

from openpyxl import load_workbook
import requests

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1mo&interval=1d"
_HEADERS = {"User-Agent": "ViabilizaAfrica-Markets/1.0 (Institutional Terminal)"}
_YAHOO_SYMBOL_RE = re.compile(r"^[A-Za-z0-9.\-=^]{1,24}$")
_MAX_FETCH_BYTES = 2 * 1024 * 1024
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
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    symbol = (comp.get("yahoo_symbol") or "").strip()
    if not symbol:
        return None, None, None
    if not _YAHOO_SYMBOL_RE.fullmatch(symbol):
        return None, None, f"{symbol}: invalid_symbol"
    try:
        safe_sym = quote(symbol, safe=".-=^")
        resp = requests.get(
            YAHOO_CHART_URL.format(symbol=safe_sym),
            headers=_HEADERS,
            timeout=timeout,
            allow_redirects=False,
        )
        if resp.status_code != 200:
            return None, None, f"{symbol}: HTTP {resp.status_code}"
        raw_content = getattr(resp, "content", None)
        if isinstance(raw_content, (bytes, bytearray)) and len(raw_content) > _MAX_FETCH_BYTES:
            return None, None, f"{symbol}: payload_too_large"
        payload = resp.json()
        res_list = ((payload.get("chart") or {}).get("result")) or []
        if not res_list:
            return None, None, f"{symbol}: sem resultado"
        res0 = res_list[0]
        meta = res0.get("meta") or {}
        quote_currency = str(meta.get("currency") or comp.get("currency") or "")
        scale = 0.01 if quote_currency.strip().upper() == "ZAC" else 1.0  # Normalizar cêntimos ZAR (ZAc/ZAC) -> ZAR

        raw_price = meta.get("regularMarketPrice")
        if raw_price is None:
            return None, None, None
        px = float(raw_price) * scale
        if px <= 0:
            return None, None, f"{symbol}: non_positive_price"
        prev = meta.get("chartPreviousClose") or meta.get("previousClose")
        prev_val = float(prev) * scale if prev else None

        row = _recalculate_multiples_from_price(comp, px, prev_val)
        if meta.get("regularMarketDayHigh"):
            row["day_high"] = round(float(meta["regularMarketDayHigh"]) * scale, 4)
        if meta.get("regularMarketDayLow"):
            row["day_low"] = round(float(meta["regularMarketDayLow"]) * scale, 4)
        if meta.get("regularMarketVolume"):
            row["volume"] = round(float(meta["regularMarketVolume"]), 2)

        timestamps = res0.get("timestamp") or []
        closes = (((res0.get("indicators") or {}).get("quote") or [{}])[0]).get("close") or []
        hist: list[dict[str, Any]] = []
        for ts, cl in zip(timestamps, closes):
            if cl is None:
                continue
            dt_label = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%d/%m")
            hist.append({"label": dt_label, "price": round(float(cl) * scale, 2)})
        if hist:
            row["price_history"] = hist[-14:]

        row["data_freshness"] = "delayed_15m"
        row["source_provider"] = "JSE / Yahoo Finance Live Feed (15m)"
        return row, str(row["ticker"]), None
    except Exception as exc:
        return None, None, f"{symbol}: {type(exc).__name__}"


def sync_yahoo_delayed_quotes(
    companies: list[dict[str, Any]],
    *,
    timeout: float = 6.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sincroniza cotações delayed (15m/EOD) em paralelo via Yahoo Finance v8 Chart API."""
    eligible = [c for c in companies if (c.get("yahoo_symbol") or "").strip()]
    updated_rows: list[dict[str, Any]] = []
    synced_tickers: list[str] = []
    errors: list[str] = []

    if eligible:
        workers = min(6, len(eligible))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(lambda c: _fetch_single_yahoo_quote(c, timeout), eligible))
        for row, ticker, err in results:
            if row is not None:
                updated_rows.append(row)
                if ticker:
                    synced_tickers.append(ticker)
            elif err:
                errors.append(err)

    meta_summary = {
        "synced_count": len(updated_rows),
        "synced_tickers": synced_tickers,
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
                elif any(k in h for k in ("yield", "ytm", "taxa de juro", "taxa juro", "tir")):
                    col_map.setdefault("yield", c_i)
                elif any(k in h for k in ("anterior", "previous", "prev close")):
                    continue
                elif any(k in h for k in ("cotacao", "ultimo preco", "preco fecho", "ultima cotacao", "fecho", "close", "price")):
                    col_map.setdefault("price", c_i)
                elif h in ("var", "variacao", "change") or "variacao" in h or "change" in h:
                    col_map.setdefault("change", c_i)
                elif any(k in h for k in ("volume", "quantidade", "montante", "qtd")):
                    col_map.setdefault("volume", c_i)
            break

    if header_idx is None or ("price" not in col_map and "yield" not in col_map):
        raise ValueError(
            "Não foram detectadas as colunas padrão do boletim BODIVA (Código/ISIN e Cotação/Fecho)."
        )

    now_label = datetime.now(timezone.utc).strftime("%d/%m")
    rows_by_ticker: dict[str, dict[str, Any]] = {}
    yields_by_code: dict[str, dict[str, Any]] = {}

    for row in grid[header_idx + 1 :]:
        tk_raw = str(row[col_map["ticker"]]).strip().upper() if "ticker" in col_map and col_map["ticker"] < len(row) and row[col_map["ticker"]] is not None else ""
        isin_raw = str(row[col_map["isin"]]).strip().upper() if "isin" in col_map and col_map["isin"] < len(row) and row[col_map["isin"]] is not None else ""
        price_val = _parse_locale_number(row[col_map["price"]]) if "price" in col_map and col_map["price"] < len(row) else None
        yield_val = _parse_locale_number(row[col_map["yield"]]) if "yield" in col_map and col_map["yield"] < len(row) else None

        target = by_ticker.get(tk_raw) or by_isin.get(isin_raw)
        if target is None:
            bond_target = by_bond.get(tk_raw) or by_bond.get(isin_raw)
            eff_yield = yield_val if (yield_val is not None and 0.1 <= yield_val <= 60.0) else (
                price_val if (price_val is not None and "yield" not in col_map and 0.1 <= price_val <= 45.0) else None
            )
            if bond_target is not None and eff_yield is not None:
                b_copy = dict(bond_target)
                b_copy["yield_pct"] = round(eff_yield, 3)
                b_copy["as_of_date"] = datetime.now(timezone.utc).date().isoformat()
                b_copy["source_provider"] = source_tag
                yields_by_code[str(b_copy["instrument_code"]).upper()] = b_copy
            continue

        if price_val is None or price_val <= 0:
            continue

        updated = _recalculate_multiples_from_price(target, price_val)
        if "volume" in col_map and col_map["volume"] < len(row):
            vol = _parse_locale_number(row[col_map["volume"]])
            if vol is not None and vol >= 0:
                updated["volume"] = round(vol, 2)
        if "change" in col_map and col_map["change"] < len(row):
            chg = _parse_locale_number(row[col_map["change"]])
            if chg is not None:
                updated["change_pct"] = round(chg, 2)

        hist = list(updated.get("price_history") or [])
        hist.append({"label": now_label, "price": round(price_val, 2)})
        updated["price_history"] = hist[-14:]
        updated["data_freshness"] = "bulletin_official"
        updated["source_provider"] = source_tag
        rows_by_ticker[str(updated["ticker"]).upper()] = updated

    updated_rows = list(rows_by_ticker.values())
    updated_yields = list(yields_by_code.values())
    matched_tickers = [str(r["ticker"]) for r in updated_rows]
    matched_bonds = [str(y["instrument_code"]) for y in updated_yields]

    return updated_rows, {
        "updated_count": len(updated_rows),
        "updated_tickers": matched_tickers,
        "updated_yields_count": len(updated_yields),
        "updated_bond_codes": matched_bonds,
        "updated_yields": updated_yields,
        "filename": safe_fname,
        "imported_at": datetime.now(timezone.utc).isoformat(),
    }
