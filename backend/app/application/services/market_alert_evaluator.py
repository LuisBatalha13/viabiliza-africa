"""Avaliador de Alertas Pós-Fecho (16h30 WAT) do Terminal ViabilizA+ Markets."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from app.application.services import fx_service


def evaluate_market_alerts_for_container(
    container: Any,
    *,
    user_id: UUID | None = None,
) -> dict[str, Any]:
    """Avalia alertas activos de mercado (preço, % sessão, yield OT-NR, câmbio USD/AOA) e dispara notificações."""
    alerts_res = container.market_repository.list_price_alerts(
        user_id=user_id,
        active_only=True,
    )
    if alerts_res.get("migration_required"):
        return {"migration_required": True, "checked_count": 0, "triggered_count": 0, "triggered": []}

    alerts = alerts_res.get("items") or []
    if not alerts:
        return {"migration_required": False, "checked_count": 0, "triggered_count": 0, "triggered": []}

    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    fx_rates = fx_service.get_fx_snapshot().get("rates") or {}
    usd_aoa = float(fx_rates.get("AOA") or 915.0)

    companies = {
        str(c.get("ticker") or "").upper(): c
        for c in (container.market_repository.list_companies() or [])
    }
    yields = {
        str(y.get("instrument_code") or "").upper(): y
        for y in (container.market_repository.list_sovereign_yields() or [])
    }

    now_utc = datetime.now(timezone.utc)
    triggered: list[dict[str, Any]] = []
    for al in alerts:
        last_trig_raw = al.get("last_triggered_at")
        if isinstance(last_trig_raw, str) and last_trig_raw:
            try:
                last_dt = datetime.fromisoformat(last_trig_raw.replace("Z", "+00:00"))
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                if (now_utc - last_dt) < timedelta(hours=12):
                    continue
            except ValueError:
                pass
        t_code = str(al.get("target_code") or "").upper()
        a_type = str(al.get("alert_type") or "")
        thresh = float(al.get("threshold_value") or 0.0)
        matched = False
        observed_val: float | None = None
        msg = ""

        if a_type in ("price_above", "price_below", "change_pct_abs_gte"):
            comp = companies.get(t_code)
            if comp:
                px = float(comp.get("latest_price") or 0.0)
                chg = float(comp.get("change_pct") or 0.0)
                ccy = str(comp.get("currency") or "AOA")
                if a_type == "price_above" and px >= thresh:
                    matched, observed_val = True, px
                    msg = f"{t_code} atingiu {px:,.2f} {ccy} (≥ alvo {thresh:,.2f})."
                elif a_type == "price_below" and 0 < px <= thresh:
                    matched, observed_val = True, px
                    msg = f"{t_code} recuou para {px:,.2f} {ccy} (≤ alvo {thresh:,.2f})."
                elif a_type == "change_pct_abs_gte" and abs(chg) >= thresh:
                    matched, observed_val = True, chg
                    msg = f"{t_code} registou variação de {chg:+.2f}% na sessão (≥ ±{thresh:.2f}%)."
        elif a_type == "yield_above":
            yld = yields.get(t_code)
            if yld:
                yv = float(yld.get("yield_pct") or 0.0)
                if yv >= thresh:
                    matched, observed_val = True, yv
                    msg = f"Título soberano {t_code} com yield de {yv:.2f}% (≥ {thresh:.2f}%)."
        elif a_type == "fx_usd_aoa_above":
            if usd_aoa >= thresh:
                matched, observed_val = True, usd_aoa
                msg = f"Câmbio de referência USD/AOA em {usd_aoa:,.2f} Kz (≥ {thresh:,.2f} Kz)."

        if matched:
            alert_id = al.get("id")
            if alert_id:
                container.market_repository.mark_alert_triggered(
                    alert_id,
                    prev_count=int(al.get("trigger_count") or 0),
                )
            try:
                container.notification_repository.create(
                    user_id=UUID(str(al["user_id"])),
                    type="market_alert",
                    title=f"Alerta ViabilizA+ Markets · {t_code}",
                    body=msg,
                    href="/mercados",
                    metadata={"target_code": t_code, "alert_type": a_type, "observed_value": observed_val},
                )
            except Exception:
                pass
            triggered.append(
                {
                    "alert_id": str(alert_id or ""),
                    "target_code": t_code,
                    "alert_type": a_type,
                    "threshold_value": thresh,
                    "observed_value": observed_val,
                    "message": msg,
                }
            )

    return {
        "migration_required": False,
        "checked_count": len(alerts),
        "triggered_count": len(triggered),
        "triggered": triggered,
    }
