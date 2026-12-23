"""Rotas REST do motor de câmbio dinâmico pan-africano."""

from __future__ import annotations

from flask import Blueprint, jsonify

from app.application.services.fx_service import (
    ensure_db_fx_loaded,
    get_fx_snapshot,
    refresh_live_fx_rates,
)
from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth, require_roles

fx_bp = Blueprint("fx", __name__, url_prefix="/api/v1/fx")


@fx_bp.get("/rates")
@require_auth
def get_live_fx_rates():
    container: Container = fx_bp.container  # type: ignore[attr-defined]
    ensure_db_fx_loaded(container.fx_rate_repository)
    return jsonify(get_fx_snapshot()), 200


@fx_bp.post("/refresh")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def refresh_fx_rates_endpoint():
    container: Container = fx_bp.container  # type: ignore[attr-defined]
    try:
        snapshot = refresh_live_fx_rates(container.fx_rate_repository)
        return jsonify(snapshot), 200
    except Exception as exc:
        from flask import current_app

        current_app.logger.warning("FX live refresh failed: %s", exc)
        return jsonify(
            {"error": {"code": "fx_sync_failed", "message": "Não foi possível actualizar as taxas de câmbio."}}
        ), 502
