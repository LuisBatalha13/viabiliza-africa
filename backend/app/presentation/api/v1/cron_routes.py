"""Rotas agendadas (Vercel Cron Jobs) para actualização periódica de Mercados e AEO."""

from __future__ import annotations

import os
import secrets
from typing import Any

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.application.services.market_alert_evaluator import evaluate_market_alerts_for_container
from app.infrastructure.market_data.market_feed_adapter import sync_yahoo_delayed_quotes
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
        companies = container.market_repository.list_companies()
        updated_m, meta_m = sync_yahoo_delayed_quotes(companies)
        if updated_m:
            container.market_repository.upsert_companies(updated_m)
        results["markets_sync"] = meta_m
    except Exception as exc:
        results["markets_sync"] = {"error": f"{type(exc).__name__}: {exc}"}

    try:
        countries = container.aeo_repository.list_countries()
        updated_a, meta_a = sync_world_bank_indicators(countries)
        if updated_a:
            container.aeo_repository.upsert_countries(updated_a)
        results["aeo_sync"] = meta_a
    except Exception as exc:
        results["aeo_sync"] = {"error": f"{type(exc).__name__}: {exc}"}

    try:
        icp_rows, meta_icp = sync_world_bank_icp()
        if icp_rows:
            container.connect_cost_repository.upsert_external_icp_cache(icp_rows)
        results["vmico_icp_sync"] = meta_icp
    except Exception as exc:
        results["vmico_icp_sync"] = {"error": f"{type(exc).__name__}: {exc}"}

    try:
        results["markets_alerts_eval"] = evaluate_market_alerts_for_container(container)
    except Exception as exc:
        results["markets_alerts_eval"] = {"error": f"{type(exc).__name__}: {exc}"}

    try:
        results["payments_reconcile"] = container.reconcile_pending_appypay_payments_use_case.execute(limit=40)
    except Exception as exc:
        results["payments_reconcile"] = {"error": f"{type(exc).__name__}: {exc}"}

    return jsonify({"status": "ok", **results}), 200
