"""Implementação Supabase para ViabilizA+ Markets (market_companies & market_sovereign_yields)."""

from __future__ import annotations

from datetime import datetime, timezone
import unicodedata
from typing import Any
from uuid import UUID

from supabase import Client

from app.domain.catalog.market_ipo_history_catalog import get_ipo_metadata
from app.domain.catalog.sadc_markets_seed import (
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.repositories.market_repository import IMarketRepository
from app.infrastructure.supabase.response_helpers import get_rows


def _fold_search(text: str) -> str:
    norm = unicodedata.normalize("NFKD", (text or "").strip().lower())
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def _safe_float(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _normalize_company_row(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    for num_col in (
        "latest_price",
        "prev_close",
        "change_pct",
        "day_high",
        "day_low",
        "volume",
        "market_cap",
        "enterprise_value",
        "revenue_ttm",
        "ebitda_ttm",
        "net_income_ttm",
        "net_debt",
        "total_equity",
        "ev_ebitda",
        "ev_revenue",
        "pe_ratio",
        "pbv_ratio",
        "peg_ratio",
        "psales_ratio",
        "roe_pct",
        "ebitda_margin_pct",
        "dividend_yield_pct",
        "beta",
    ):
        if num_col in out and out[num_col] is not None:
            out[num_col] = _safe_float(out[num_col], 0.0)
    out.setdefault("price_history", [])
    out.setdefault("annual_financials", [])
    px = out.get("latest_price") or 0.0
    if px > 0:
        prev = out.get("prev_close") or 0.0
        if prev <= 0 or abs(prev / px - 1.0) > 0.30:
            out["prev_close"] = px
        dh = out.get("day_high")
        dl = out.get("day_low")
        if dh is None or dh < px or dh > px * 1.30:
            out["day_high"] = round(px * 1.008, 4)
        if dl is None or dl <= 0 or dl > px or dl < px * 0.70:
            out["day_low"] = round(px * 0.992, 4)
        hist = out.get("price_history") or []
        if hist and isinstance(hist, list):
            last_h = float(hist[-1].get("price") or 0.0) if isinstance(hist[-1], dict) else 0.0
            if last_h > 0 and abs(last_h / px - 1.0) > 0.25:
                scale = px / last_h
                out["price_history"] = [
                    {**p, "price": round(float(p["price"]) * scale, 2)}
                    for p in hist
                    if isinstance(p, dict) and p.get("price") is not None
                ]

    mcap = out.get("market_cap") or 0.0
    net_inc = out.get("net_income_ttm") or 0.0
    ebitda = out.get("ebitda_ttm") or 0.0
    equity = out.get("total_equity") or 0.0
    net_debt = out.get("net_debt") or 0.0
    if mcap > 0 and net_inc > 0:
        out["pe_ratio"] = round(mcap / net_inc, 2)
    if mcap > 0 and equity > 0:
        out["pbv_ratio"] = round(mcap / equity, 2)
    if mcap > 0 and ebitda > 0:
        ev = (
            max(mcap + net_debt, 0.0)
            if out.get("net_debt") is not None
            else float(out.get("enterprise_value") or mcap)
        )
        out["enterprise_value"] = round(ev, 2)
        out["ev_ebitda"] = round(ev / ebitda, 2)

    if not out.get("ipo_date") or not out.get("ipo_price"):
        ipo_meta = get_ipo_metadata(out)
        out.setdefault("ipo_date", ipo_meta["ipo_date"])
        if out.get("ipo_date") is None:
            out["ipo_date"] = ipo_meta["ipo_date"]
        if out.get("ipo_price") is None:
            out["ipo_price"] = ipo_meta["ipo_price"]
        else:
            out["ipo_price"] = _safe_float(out["ipo_price"], ipo_meta["ipo_price"])
    else:
        out["ipo_price"] = _safe_float(out["ipo_price"], 0.0)
    return out


def _normalize_yield_row(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    for num_col in ("maturity_years", "yield_pct", "coupon_pct"):
        if num_col in out and out[num_col] is not None:
            out[num_col] = _safe_float(out[num_col], 0.0)
    return out


def _is_missing_sprint3_markets_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "market_watchlists" in msg
        or "market_price_alerts" in msg
        or "market_portfolios" in msg
        or "market_research_notes" in msg
        or "market_ohlcv_history" in msg
        or "morning_call_episodes" in msg
        or "42p01" in msg
        or "pgrst205" in msg
        or "does not exist" in msg
    )


class SupabaseMarketRepository(IMarketRepository):
    COMPANIES_TABLE = "market_companies"
    YIELDS_TABLE = "market_sovereign_yields"
    WATCHLIST_TABLE = "market_watchlists"
    ALERTS_TABLE = "market_price_alerts"
    PORTFOLIOS_TABLE = "market_portfolios"
    NOTES_TABLE = "market_research_notes"
    OHLCV_TABLE = "market_ohlcv_history"
    MORNING_CALL_TABLE = "morning_call_episodes"

    _COMPANY_COLS = (
        "id,ticker,isin,company_name,exchange_code,country,currency,sector,yahoo_symbol,"
        "latest_price,prev_close,change_pct,day_high,day_low,volume,market_cap,enterprise_value,"
        "revenue_ttm,ebitda_ttm,net_income_ttm,net_debt,total_equity,ev_ebitda,ev_revenue,"
        "pe_ratio,pbv_ratio,peg_ratio,psales_ratio,roe_pct,ebitda_margin_pct,dividend_yield_pct,"
        "beta,data_freshness,source_provider,price_history,annual_financials,description,"
        "quote_updated_at,ipo_date,ipo_price,listing_status,shares_outstanding,free_float_pct,"
        "quality_class,validation_status,created_at,updated_at"
    )
    _YIELD_COLS = (
        "id,instrument_code,country,exchange_code,currency,issuer,maturity_years,"
        "yield_pct,coupon_pct,source_provider,as_of_date,updated_at"
    )
    _WATCHLIST_COLS = "id,user_id,ticker,notes,created_at"
    _ALERT_COLS = (
        "id,user_id,target_code,alert_type,threshold_value,is_active,"
        "trigger_count,last_triggered_at,created_at,updated_at"
    )
    _PORTFOLIO_COLS = (
        "id,user_id,name,objective,base_currency,target_value_usd,"
        "holdings,constraints,last_snapshot,created_at,updated_at"
    )
    _NOTE_COLS = "id,user_id,ticker,stance,target_price,title,thesis_body,created_at,updated_at"

    def __init__(self, client: Client) -> None:
        self._client = client

    def _ensure_companies_seeded(self) -> list[dict[str, Any]]:
        res = self._client.table(self.COMPANIES_TABLE).select(self._COMPANY_COLS).order("exchange_code").order("market_cap", desc=True).execute()
        rows = get_rows(res)
        seeds = get_seed_market_companies()
        if not rows:
            rows = self.upsert_companies(seeds)
        else:
            existing_tickers = {str(r.get("ticker") or "").upper() for r in rows}
            missing = [s for s in seeds if str(s.get("ticker") or "").upper() not in existing_tickers]
            if missing:
                self.upsert_companies(missing)
                res2 = self._client.table(self.COMPANIES_TABLE).select(self._COMPANY_COLS).order("exchange_code").order("market_cap", desc=True).execute()
                rows = get_rows(res2)
        return [_normalize_company_row(r) for r in rows]

    def _ensure_yields_seeded(self) -> list[dict[str, Any]]:
        res = self._client.table(self.YIELDS_TABLE).select(self._YIELD_COLS).order("country").order("maturity_years").execute()
        rows = get_rows(res)
        seeds = get_seed_sovereign_yields()
        if not rows:
            rows = self.upsert_sovereign_yields(seeds)
        else:
            existing_codes = {str(r.get("instrument_code") or "").upper() for r in rows}
            missing = [s for s in seeds if str(s.get("instrument_code") or "").upper() not in existing_codes]
            if missing:
                self.upsert_sovereign_yields(missing)
                res2 = self._client.table(self.YIELDS_TABLE).select(self._YIELD_COLS).order("country").order("maturity_years").execute()
                rows = get_rows(res2)
        return [_normalize_yield_row(r) for r in rows]

    def list_companies(
        self,
        *,
        exchange_code: str | None = None,
        sector: str | None = None,
        query: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self._ensure_companies_seeded()
        ex_filter = (exchange_code or "").strip().upper()
        sec_filter = (sector or "").strip().lower()
        q_filter = _fold_search(query or "")
        out = []
        for r in rows:
            if ex_filter and ex_filter != "ALL" and str(r.get("exchange_code") or "").upper() != ex_filter:
                continue
            if sec_filter and sec_filter != "all" and _fold_search(str(r.get("sector") or "")) != _fold_search(sec_filter):
                continue
            if q_filter:
                hay = _fold_search(
                    f"{r.get('ticker', '')} {r.get('company_name', '')} {r.get('isin', '')} {r.get('sector', '')}"
                )
                if q_filter not in hay:
                    continue
            out.append(r)
        return out

    def get_company_by_ticker(self, ticker: str) -> dict[str, Any] | None:
        tk = (ticker or "").strip().upper()
        if not tk:
            return None
        res = self._client.table(self.COMPANIES_TABLE).select(self._COMPANY_COLS).eq("ticker", tk).limit(1).execute()
        rows = get_rows(res)
        row = rows[0] if rows else None
        if row is None:
            # Ensure seed exists in case table wasn't initialized yet
            all_rows = self._ensure_companies_seeded()
            for r in all_rows:
                if str(r.get("ticker") or "").upper() == tk:
                    return r
            return None
        return _normalize_company_row(row)

    def upsert_companies(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        now_iso = datetime.now(timezone.utc).isoformat()
        allowed_cols = {
            "ticker",
            "isin",
            "company_name",
            "exchange_code",
            "country",
            "currency",
            "sector",
            "yahoo_symbol",
            "latest_price",
            "prev_close",
            "change_pct",
            "day_high",
            "day_low",
            "volume",
            "market_cap",
            "enterprise_value",
            "revenue_ttm",
            "ebitda_ttm",
            "net_income_ttm",
            "net_debt",
            "total_equity",
            "ev_ebitda",
            "ev_revenue",
            "pe_ratio",
            "pbv_ratio",
            "peg_ratio",
            "psales_ratio",
            "roe_pct",
            "ebitda_margin_pct",
            "dividend_yield_pct",
            "beta",
            "data_freshness",
            "source_provider",
            "price_history",
            "annual_financials",
            "description",
            "quote_updated_at",
        }
        payload = []
        for r in rows:
            clean = {k: v for k, v in r.items() if k in allowed_cols}
            clean["ticker"] = str(clean["ticker"]).upper().strip()
            clean.setdefault("quote_updated_at", now_iso)
            payload.append(clean)
        res = self._client.table(self.COMPANIES_TABLE).upsert(payload, on_conflict="ticker").execute()
        return [_normalize_company_row(r) for r in get_rows(res)]

    def list_sovereign_yields(self, *, country: str | None = None) -> list[dict[str, Any]]:
        rows = self._ensure_yields_seeded()
        c_filter = (country or "").strip().upper()
        if not c_filter or c_filter == "ALL":
            return rows
        return [r for r in rows if str(r.get("country") or "").upper() == c_filter]

    def upsert_sovereign_yields(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        allowed_cols = {
            "instrument_code",
            "country",
            "exchange_code",
            "currency",
            "issuer",
            "maturity_years",
            "yield_pct",
            "coupon_pct",
            "source_provider",
            "as_of_date",
        }
        payload = []
        for r in rows:
            clean = {k: v for k, v in r.items() if k in allowed_cols}
            clean["instrument_code"] = str(clean["instrument_code"]).upper().strip()
            payload.append(clean)
        res = self._client.table(self.YIELDS_TABLE).upsert(payload, on_conflict="instrument_code").execute()
        return [_normalize_yield_row(r) for r in get_rows(res)]

    # ── Sprint 3: Watchlist Pessoal & Alertas Pós-Fecho ──────────────────────
    def list_watchlist(self, user_id: Any) -> dict[str, Any]:
        try:
            res = (
                self._client.table(self.WATCHLIST_TABLE)
                .select(self._WATCHLIST_COLS)
                .eq("user_id", str(user_id))
                .order("created_at", desc=True)
                .limit(200)
                .execute()
            )
            return {"items": get_rows(res), "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def add_watchlist_item(self, user_id: Any, ticker: str, *, notes: str | None = None) -> dict[str, Any]:
        tk = (ticker or "").strip().upper()[:32]
        row = {
            "user_id": str(user_id),
            "ticker": tk,
            "notes": (str(notes).strip()[:240] if notes else None),
        }
        res = (
            self._client.table(self.WATCHLIST_TABLE)
            .upsert(row, on_conflict="user_id,ticker")
            .execute()
        )
        rows = get_rows(res)
        return rows[0] if rows else row

    def remove_watchlist_item(self, user_id: Any, ticker: str) -> None:
        tk = (ticker or "").strip().upper()
        self._client.table(self.WATCHLIST_TABLE).delete().eq("user_id", str(user_id)).eq("ticker", tk).execute()

    def list_price_alerts(self, *, user_id: Any = None, active_only: bool = False) -> dict[str, Any]:
        try:
            q = self._client.table(self.ALERTS_TABLE).select(self._ALERT_COLS).order("created_at", desc=True).limit(300)
            if user_id is not None:
                q = q.eq("user_id", str(user_id))
            if active_only:
                q = q.eq("is_active", True)
            rows = get_rows(q.execute())
            for r in rows:
                if r.get("threshold_value") is not None:
                    r["threshold_value"] = _safe_float(r["threshold_value"], 0.0)
            return {"items": rows, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def create_price_alert(
        self,
        *,
        user_id: Any,
        target_code: str,
        alert_type: str,
        threshold_value: float,
    ) -> dict[str, Any]:
        row = {
            "user_id": str(user_id),
            "target_code": str(target_code).strip().upper()[:48],
            "alert_type": str(alert_type).strip().lower(),
            "threshold_value": round(float(threshold_value), 4),
            "is_active": True,
            "trigger_count": 0,
        }
        res = self._client.table(self.ALERTS_TABLE).insert(row).execute()
        rows = get_rows(res)
        out = rows[0] if rows else row
        if out.get("threshold_value") is not None:
            out["threshold_value"] = _safe_float(out["threshold_value"], 0.0)
        return out

    def delete_price_alert(self, *, user_id: Any, alert_id: Any) -> None:
        self._client.table(self.ALERTS_TABLE).delete().eq("id", str(alert_id)).eq("user_id", str(user_id)).execute()

    def mark_alert_triggered(self, alert_id: Any, *, prev_count: int = 0) -> None:
        self._client.table(self.ALERTS_TABLE).update(
            {
                "trigger_count": int(prev_count) + 1,
                "last_triggered_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", str(alert_id)).execute()

    # ── Sprint 5: Gestor Multi-Carteira Markowitz (market_portfolios) ────────
    def list_portfolios(self, user_id: Any) -> dict[str, Any]:
        try:
            res = (
                self._client.table(self.PORTFOLIOS_TABLE)
                .select(self._PORTFOLIO_COLS)
                .eq("user_id", str(user_id))
                .order("updated_at", desc=True)
                .limit(50)
                .execute()
            )
            rows = get_rows(res)
            for r in rows:
                if r.get("target_value_usd") is not None:
                    r["target_value_usd"] = _safe_float(r["target_value_usd"], 1_000_000.0)
            return {"items": rows, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def upsert_portfolio(self, user_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        objective = str(payload.get("objective") or "max_sharpe").strip().lower()[:32]
        if objective not in ("max_sharpe", "min_variance", "target_return"):
            objective = "max_sharpe"
        base_ccy = str(payload.get("base_currency") or "USD").strip().upper()[:8]
        if base_ccy not in ("USD", "AOA", "EUR", "ZAR"):
            base_ccy = "USD"
        raw_holdings = payload.get("holdings")
        raw_constraints = payload.get("constraints")
        raw_snap = payload.get("last_snapshot")
        clean = {
            "user_id": str(user_id),
            "name": str(payload.get("name") or "Carteira Institucional").strip()[:120],
            "objective": objective,
            "base_currency": base_ccy,
            "target_value_usd": round(max(1_000.0, _safe_float(payload.get("target_value_usd"), 1_000_000.0)), 2),
            "holdings": list(raw_holdings) if isinstance(raw_holdings, list) else [],
            "constraints": dict(raw_constraints) if isinstance(raw_constraints, dict) else {},
            "last_snapshot": dict(raw_snap) if isinstance(raw_snap, dict) else {},
        }
        pid = str(payload.get("id") or "").strip()
        if pid:
            try:
                UUID(pid)
            except ValueError:
                pid = ""
        try:
            if pid:
                res = (
                    self._client.table(self.PORTFOLIOS_TABLE)
                    .update(clean)
                    .eq("id", pid)
                    .eq("user_id", str(user_id))
                    .execute()
                )
            else:
                res = self._client.table(self.PORTFOLIOS_TABLE).insert(clean).execute()
            rows = get_rows(res)
            return {"item": rows[0] if rows else clean, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"item": clean, "migration_required": True}
            raise

    def delete_portfolio(self, user_id: Any, portfolio_id: str) -> dict[str, Any]:
        try:
            (
                self._client.table(self.PORTFOLIOS_TABLE)
                .delete()
                .eq("id", str(portfolio_id))
                .eq("user_id", str(user_id))
                .execute()
            )
            return {"deleted": True, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"deleted": False, "migration_required": True}
            raise

    # ── Sprint 6: Notas & Teses Analíticas de Research (market_research_notes) ─
    def list_research_notes(self, user_id: Any, *, ticker: str | None = None) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.NOTES_TABLE)
                .select(self._NOTE_COLS)
                .eq("user_id", str(user_id))
                .order("updated_at", desc=True)
                .limit(100)
            )
            if ticker:
                q = q.eq("ticker", str(ticker).strip().upper())
            rows = get_rows(q.execute())
            for r in rows:
                if r.get("target_price") is not None:
                    r["target_price"] = _safe_float(r["target_price"], 0.0)
            return {"items": rows, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def upsert_research_note(self, user_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        stance = str(payload.get("stance") or "neutral").strip().lower()
        if stance not in ("bullish", "neutral", "bearish"):
            stance = "neutral"
        clean = {
            "user_id": str(user_id),
            "ticker": str(payload.get("ticker") or "BODIVA").strip().upper()[:32],
            "stance": stance,
            "target_price": round(_safe_float(payload.get("target_price"), 0.0), 4)
            if payload.get("target_price") is not None
            else None,
            "title": str(payload.get("title") or "Tese Institucional").strip()[:180],
            "thesis_body": str(payload.get("thesis_body") or "").strip()[:5000],
        }
        nid = str(payload.get("id") or "").strip()
        if nid:
            try:
                UUID(nid)
            except ValueError:
                nid = ""
        try:
            if nid:
                res = (
                    self._client.table(self.NOTES_TABLE)
                    .update(clean)
                    .eq("id", nid)
                    .eq("user_id", str(user_id))
                    .execute()
                )
            else:
                res = self._client.table(self.NOTES_TABLE).insert(clean).execute()
            rows = get_rows(res)
            return {"item": rows[0] if rows else clean, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"item": clean, "migration_required": True}
            raise

    def delete_research_note(self, user_id: Any, note_id: str) -> dict[str, Any]:
        try:
            (
                self._client.table(self.NOTES_TABLE)
                .delete()
                .eq("id", str(note_id))
                .eq("user_id", str(user_id))
                .execute()
            )
            return {"deleted": True, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"deleted": False, "migration_required": True}
            raise

    @staticmethod
    def _normalize_ohlcv_row(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "ticker": str(row.get("ticker") or "").upper(),
            "session_date": str(row.get("session_date") or "")[:10],
            "open": _safe_float(row.get("open"), 0.0),
            "high": _safe_float(row.get("high"), 0.0),
            "low": _safe_float(row.get("low"), 0.0),
            "close": _safe_float(row.get("close"), 0.0),
            "volume": _safe_float(row.get("volume"), 0.0),
            "adj_close": _safe_float(row.get("adj_close"), 0.0) if row.get("adj_close") is not None else None,
            "provenance": str(row.get("provenance") or "official_history"),
            "source_provider": str(row.get("source_provider") or "ViabilizA+ Markets SSoT"),
            "event_tag": row.get("event_tag"),
        }

    def list_ohlcv_history(
        self,
        ticker: str,
        *,
        start_date: str | None = None,
        limit: int = 1600,
    ) -> list[dict[str, Any]]:
        tk = (ticker or "").strip().upper()
        if not tk:
            return []
        try:
            q = (
                self._client.table(self.OHLCV_TABLE)
                .select("ticker,session_date,open,high,low,close,volume,adj_close,provenance,source_provider,event_tag")
                .eq("ticker", tk)
            )
            if start_date:
                q = q.gte("session_date", start_date[:10])
            rows = get_rows(q.order("session_date", desc=False).limit(min(max(limit, 1), 3000)).execute())
            return [self._normalize_ohlcv_row(r) for r in rows if r.get("session_date")]
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return []
            raise

    def list_ohlcv_history_bulk(
        self,
        tickers: list[str],
        *,
        start_date: str | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        clean = sorted({str(t).strip().upper() for t in tickers if str(t).strip()})
        if not clean:
            return {}
        try:
            q = (
                self._client.table(self.OHLCV_TABLE)
                .select("ticker,session_date,open,high,low,close,volume,adj_close,provenance,source_provider,event_tag")
                .in_("ticker", clean)
            )
            if start_date:
                q = q.gte("session_date", start_date[:10])
            rows = get_rows(q.order("session_date", desc=False).limit(20000).execute())
            grouped: dict[str, list[dict[str, Any]]] = {}
            for r in rows:
                norm = self._normalize_ohlcv_row(r)
                if norm["ticker"] and norm["session_date"]:
                    grouped.setdefault(norm["ticker"], []).append(norm)
            return grouped
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {}
            raise

    def upsert_ohlcv_history(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        allowed = (
            "ticker",
            "session_date",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "adj_close",
            "provenance",
            "source_provider",
            "event_tag",
        )
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for r in rows:
            tk = str(r.get("ticker") or "").strip().upper()[:32]
            sd = str(r.get("session_date") or "").strip()[:10]
            if not tk or len(sd) != 10:
                continue
            item = {k: r[k] for k in allowed if k in r and r[k] is not None}
            item["ticker"] = tk
            item["session_date"] = sd
            item["open"] = round(max(_safe_float(item.get("open"), 0.0), 0.0001), 4)
            item["close"] = round(max(_safe_float(item.get("close"), 0.0), 0.0001), 4)
            item["high"] = round(max(_safe_float(item.get("high"), item["close"]), item["open"], item["close"]), 4)
            item["low"] = round(min(_safe_float(item.get("low"), item["close"]), item["open"], item["close"]), 4)
            item["volume"] = round(max(_safe_float(item.get("volume"), 0.0), 0.0), 2)
            dedup[(tk, sd)] = item

        payload = list(dedup.values())
        if not payload:
            return 0
        saved = 0
        try:
            for i in range(0, len(payload), 400):
                batch = payload[i : i + 400]
                self._client.table(self.OHLCV_TABLE).upsert(batch, on_conflict="ticker,session_date").execute()
                saved += len(batch)
            return saved
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return 0
            raise

    # ── Morning Call Original Episodes (migration 077) ───────────────────────
    def list_morning_call_episodes(
        self,
        *,
        published_only: bool = True,
        limit: int = 30,
    ) -> dict[str, Any]:
        safe_limit = min(max(int(limit or 30), 1), 100)
        try:
            q = (
                self._client.table(self.MORNING_CALL_TABLE)
                .select(
                    "id,episode_number,title,summary,air_date,duration_minutes,"
                    "youtube_video_id,youtube_url,linkedin_post_url,facebook_post_url,"
                    "chapters,status,created_at,updated_at"
                )
            )
            if published_only:
                q = q.in_("status", ["published", "live"])
            res = q.order("air_date", desc=True).order("episode_number", desc=True).limit(safe_limit).execute()
            return {"items": get_rows(res), "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def create_morning_call_episode(
        self,
        payload: dict[str, Any],
        *,
        created_by: str | None = None,
    ) -> dict[str, Any]:
        row = dict(payload)
        if created_by:
            row["created_by"] = str(created_by)
        try:
            res = self._client.table(self.MORNING_CALL_TABLE).insert(row).execute()
            rows = get_rows(res)
            return {"item": rows[0] if rows else row, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"item": row, "migration_required": True}
            raise

    def update_morning_call_episode(self, episode_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        patch = dict(payload)
        patch["updated_at"] = datetime.now(timezone.utc).isoformat()
        try:
            res = (
                self._client.table(self.MORNING_CALL_TABLE)
                .update(patch)
                .eq("id", str(episode_id))
                .execute()
            )
            rows = get_rows(res)
            return {"item": rows[0] if rows else None, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"item": None, "migration_required": True}
            raise

    def delete_morning_call_episode(self, episode_id: str) -> dict[str, Any]:
        try:
            self._client.table(self.MORNING_CALL_TABLE).delete().eq("id", str(episode_id)).execute()
            return {"deleted": True, "migration_required": False}
        except Exception as exc:
            if _is_missing_sprint3_markets_table(exc):
                return {"deleted": False, "migration_required": True}
            raise
