"""Rotas agendadas (Vercel Cron Jobs) para actualização periódica de Mercados e AEO."""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, g, jsonify, request

from app.application.services import fx_service
from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.application.services.market_alert_evaluator import evaluate_market_alerts_for_container
from app.infrastructure.market_data.market_feed_adapter import (
    sync_bodiva_bna_daily_feed,
    sync_yahoo_delayed_quotes,
)
from app.infrastructure.market_data.world_bank_adapter import (
    sync_world_bank_icp,
    sync_world_bank_indicators,
)

cron_bp = Blueprint("cron", __name__, url_prefix="/api/v1/cron")


def _is_cron_authorized() -> bool:
    expected = (os.getenv("CRON_SECRET") or "").strip()
    auth_header = request.headers.get("Authorization", "").strip()
    if expected and auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
        if token and secrets.compare_digest(token, expected):
            return True
    current_user = getattr(g, "current_user", None)
    if current_user is not None and current_user.role == UserRole.ADMIN:
        return True
    return False


@cron_bp.route("/sync-all", methods=["GET", "POST"])
def cron_sync_all():
    """Executa sincronização automática de cotações JSE/SADC (Yahoo) + indicadores macro AEO (World Bank)."""
    if not _is_cron_authorized():
        return jsonify({"error": "Unauthorized cron trigger"}), 401

    container: Container = cron_bp.container  # type: ignore[attr-defined]
    results: dict[str, Any] = {}

    try:
        results["fx_refresh"] = fx_service.refresh_live_fx_rates(container.fx_rate_repository)
    except Exception as exc:
        current_app.logger.warning("Cron FX refresh failed: %s", exc)
        results["fx_refresh"] = {"error": "fx_refresh_failed"}

    try:
        companies = container.market_repository.list_companies()
        updated_m, meta_m = sync_yahoo_delayed_quotes(companies)
        if updated_m:
            container.market_repository.upsert_companies(updated_m)
        results["markets_sync"] = meta_m
        results["bodiva_bna_sync"] = sync_bodiva_bna_daily_feed(
            companies,
            container.market_repository.list_sovereign_yields(),
        )
    except Exception as exc:
        current_app.logger.warning("Cron markets sync failed: %s", exc)
        results["markets_sync"] = {"error": "markets_sync_failed"}

    try:
        countries = container.aeo_repository.list_countries()
        updated_a, meta_a = sync_world_bank_indicators(countries)
        if updated_a:
            container.aeo_repository.upsert_countries(updated_a)
        results["aeo_sync"] = meta_a
    except Exception as exc:
        current_app.logger.warning("Cron AEO sync failed: %s", exc)
        results["aeo_sync"] = {"error": "aeo_sync_failed"}

    try:
        icp_rows, meta_icp = sync_world_bank_icp()
        if icp_rows:
            container.connect_cost_repository.upsert_external_icp_cache(icp_rows)
        results["vmico_icp_sync"] = meta_icp
    except Exception as exc:
        current_app.logger.warning("Cron V-MICO ICP sync failed: %s", exc)
        results["vmico_icp_sync"] = {"error": "vmico_icp_sync_failed"}

    try:
        results["markets_alerts_eval"] = evaluate_market_alerts_for_container(container)
    except Exception as exc:
        current_app.logger.warning("Cron alerts eval failed: %s", exc)
        results["markets_alerts_eval"] = {"error": "markets_alerts_eval_failed"}

    try:
        results["payments_reconcile"] = container.reconcile_pending_appypay_payments_use_case.execute(limit=40)
    except Exception as exc:
        current_app.logger.warning("Cron payments reconcile failed: %s", exc)
        results["payments_reconcile"] = {"error": "payments_reconcile_failed"}

    try:
        alerts = container.command_center_repository.list_upcoming_alerts(horizon_days=7)
        now_utc = datetime.now(timezone.utc)
        notified_events = 0
        admin_users = []
        offset = 0
        while offset < 2000:
            batch = container.user_repository.find_all(limit=200, offset=offset)
            if not batch:
                break
            for u in batch:
                if u.role == UserRole.ADMIN and getattr(u, "is_active", True):
                    admin_users.append(u)
            if len(batch) < 200:
                break
            offset += 200
        for ev in alerts[:20]:
            last_raw = ev.get("last_alert_sent_at")
            if last_raw:
                try:
                    last_dt = datetime.fromisoformat(str(last_raw).replace("Z", "+00:00"))
                    if (now_utc - last_dt).total_seconds() < 86400:
                        continue
                except ValueError:
                    pass
            st_lbl = "CONFIRMADO" if ev.get("confirmation_status") == "confirmed" else "AGUARDA CONFIRMAÇÃO"
            for adm in admin_users:
                container.notification_service.notify(
                    user_id=adm.id,
                    type="agenda_reminder",
                    title=f"Agenda {ev.get('country', 'AO')} ({st_lbl}): {ev.get('institution_acronym') or ev.get('institution_name')}",
                    body=f"{ev.get('title')} — {ev.get('start_date')} (em {ev.get('days_until')} dias).",
                    href="/admin?tab=partnerships_agenda",
                )
            if ev.get("id"):
                container.command_center_repository.mark_alert_sent(ev["id"])
            notified_events += 1
        results["agenda_alerts"] = {"checked": len(alerts), "notified": notified_events}
    except Exception as exc:
        current_app.logger.warning("Cron agenda alerts failed: %s", exc)
        results["agenda_alerts"] = {"error": "agenda_alerts_failed"}

    return jsonify({"status": "ok", **results}), 200
