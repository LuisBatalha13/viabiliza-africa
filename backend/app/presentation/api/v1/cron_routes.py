"""Rotas agendadas (Vercel Cron Jobs) para actualização periódica de Mercados e AEO."""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, g, jsonify, request

from app.application.services import fx_service
from app.application.services.market_alert_evaluator import evaluate_market_alerts_for_container
from app.application.services.price_observatory_service import (
    get_integrations_status,
    persist_price_batch_to_observatory,
    run_source_sla_check,
)
from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.infrastructure.prices.apify_jumia_adapter import fetch_jumia_prices_via_apify
from app.infrastructure.prices.reef_api_adapter import fetch_reef_prices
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


def _run_fx_job(container: Container) -> dict[str, Any]:
    try:
        return {"fx_refresh": fx_service.refresh_live_fx_rates(container.fx_rate_repository)}
    except Exception as exc:
        current_app.logger.warning("Cron FX refresh failed: %s", exc)
        return {"fx_refresh": {"error": "fx_refresh_failed"}}


def _run_markets_job(container: Container) -> dict[str, Any]:
    try:
        companies = container.market_repository.list_companies()
        updated_m, meta_m = sync_yahoo_delayed_quotes(companies)
        if updated_m:
            container.market_repository.upsert_companies(updated_m)
        bodiva_sync = sync_bodiva_bna_daily_feed(
            companies,
            container.market_repository.list_sovereign_yields(),
        )
        return {"markets_sync": meta_m, "bodiva_bna_sync": bodiva_sync}
    except Exception as exc:
        current_app.logger.warning("Cron markets sync failed: %s", exc)
        return {"markets_sync": {"error": "markets_sync_failed"}}


def _run_macro_job(container: Container) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        countries = container.aeo_repository.list_countries()
        updated_a, meta_a = sync_world_bank_indicators(countries)
        if updated_a:
            container.aeo_repository.upsert_countries(updated_a)
        out["aeo_sync"] = meta_a
    except Exception as exc:
        current_app.logger.warning("Cron AEO sync failed: %s", exc)
        out["aeo_sync"] = {"error": "aeo_sync_failed"}
    try:
        icp_rows, meta_icp = sync_world_bank_icp()
        if icp_rows:
            container.connect_cost_repository.upsert_external_icp_cache(icp_rows)
        out["vmico_icp_sync"] = meta_icp
    except Exception as exc:
        current_app.logger.warning("Cron V-MICO ICP sync failed: %s", exc)
        out["vmico_icp_sync"] = {"error": "vmico_icp_sync_failed"}
    return out


def _run_alerts_job(container: Container) -> dict[str, Any]:
    try:
        return {"markets_alerts_eval": evaluate_market_alerts_for_container(container)}
    except Exception as exc:
        current_app.logger.warning("Cron alerts eval failed: %s", exc)
        return {"markets_alerts_eval": {"error": "markets_alerts_eval_failed"}}


def _run_payments_job(container: Container) -> dict[str, Any]:
    try:
        return {"payments_reconcile": container.reconcile_pending_appypay_payments_use_case.execute(limit=40)}
    except Exception as exc:
        current_app.logger.warning("Cron payments reconcile failed: %s", exc)
        return {"payments_reconcile": {"error": "payments_reconcile_failed"}}


def _run_agenda_job(container: Container) -> dict[str, Any]:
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
        return {"agenda_alerts": {"checked": len(alerts), "notified": notified_events}}
    except Exception as exc:
        current_app.logger.warning("Cron agenda alerts failed: %s", exc)
        return {"agenda_alerts": {"error": "agenda_alerts_failed"}}


def _get_sb_client(container: Container) -> Any:
    return getattr(getattr(container, "market_repository", None), "_client", None)


def _run_sla_job(container: Container) -> dict[str, Any]:
    try:
        return {"source_sla": run_source_sla_check(_get_sb_client(container), send_trello=True)}
    except Exception as exc:
        current_app.logger.warning("Cron source SLA check failed: %s", exc)
        return {"source_sla": {"error": "source_sla_failed"}}


def _run_prices_job(container: Container) -> dict[str, Any]:
    """Recolhe preços Apify/ReefAPI apenas quando as respectivas chaves existem (fail-closed)."""
    sb = _get_sb_client(container)
    out: dict[str, Any] = {}
    if (os.getenv("APIFY_API_TOKEN") or "").strip():
        try:
            batch = fetch_jumia_prices_via_apify(country="NG", search_query="arroz 5kg", max_items=15)
            if batch.get("ok"):
                out["apify_jumia"] = {
                    **batch.get("stats", {}),
                    **persist_price_batch_to_observatory(sb, batch),
                }
            else:
                out["apify_jumia"] = {"ok": False, "error": batch.get("error")}
        except Exception as exc:
            current_app.logger.warning("Cron Apify price sync failed: %s", exc)
            out["apify_jumia"] = {"error": "apify_price_sync_failed"}
    else:
        out["apify_jumia"] = {"skipped": True, "reason": "APIFY_API_TOKEN não configurada"}

    if (os.getenv("REEF_API_KEY") or "").strip():
        try:
            batch = fetch_reef_prices(engine="jumia", query="rice 5kg", country="NG", max_items=25)
            if batch.get("ok"):
                out["reef_api"] = {
                    **batch.get("stats", {}),
                    **persist_price_batch_to_observatory(sb, batch),
                }
            else:
                out["reef_api"] = {"ok": False, "error": batch.get("error"), "detail": batch.get("detail")}
        except Exception as exc:
            current_app.logger.warning("Cron ReefAPI price sync failed: %s", exc)
            out["reef_api"] = {"error": "reef_price_sync_failed"}
    else:
        out["reef_api"] = {"skipped": True, "reason": "REEF_API_KEY não configurada"}

    return {"price_observatory": out}


def _run_price_observatory_weekly_job(container: Container) -> dict[str, Any]:
    """Job semanal: sincroniza World Bank ICP D1 (29 países, $0) + 1 lote rotativo ReefAPI (4 sectores)."""
    from datetime import datetime, timezone
    from app.application.services.price_observatory_service import run_price_basket_batch
    from app.infrastructure.prices.world_bank_icp_adapter import fetch_world_bank_icp_29_countries

    sb = _get_sb_client(container)
    out: dict[str, Any] = {}

    # 1. World Bank ICP D1 (29 países africanos, oficial E4, $0)
    try:
        wb_batch = fetch_world_bank_icp_29_countries(timeout=14.0)
        if wb_batch.get("ok"):
            out["world_bank_icp_d1"] = {
                "countries_covered": wb_batch.get("countries_covered", 0),
                **wb_batch.get("stats", {}),
                **persist_price_batch_to_observatory(sb, wb_batch),
            }
        else:
            out["world_bank_icp_d1"] = {"ok": False, "error": "wb_empty"}
    except Exception as exc:
        current_app.logger.warning("Cron WB ICP D1 sync failed: %s", exc)
        out["world_bank_icp_d1"] = {"error": "wb_icp_failed"}

    # 2. Lote rotativo ReefAPI (roda entre primary -> secondary -> tertiary -> quaternary por semana ISO)
    if (os.getenv("REEF_API_KEY") or "").strip():
        sectors = ("primary", "secondary", "tertiary", "quaternary")
        week_num = datetime.now(timezone.utc).isocalendar()[1]
        chosen_sector = sectors[week_num % len(sectors)]
        try:
            out["reef_weekly_basket"] = run_price_basket_batch(
                sb,
                macro_sector=chosen_sector,
                max_queries=4,
                offset=0,
                max_items_per_query=20,
            )
        except Exception as exc:
            current_app.logger.warning("Cron ReefAPI weekly basket failed: %s", exc)
            out["reef_weekly_basket"] = {"error": "reef_weekly_basket_failed"}
    else:
        out["reef_weekly_basket"] = {"skipped": True, "reason": "REEF_API_KEY não configurada"}

    return {"price_observatory_weekly": out}


def _run_scheduled_outreach_job(container: Container) -> dict[str, Any]:
    try:
        from app.domain.services.partnership_outreach_service import dispatch_due_scheduled_outreach

        return {"partner_outreach": dispatch_due_scheduled_outreach(container, limit=25)}
    except Exception as exc:
        current_app.logger.warning("Cron scheduled partner outreach failed: %s", exc)
        return {"partner_outreach": {"error": "partner_outreach_failed"}}


_CRON_JOB_RUNNERS = {
    "fx": _run_fx_job,
    "markets": _run_markets_job,
    "macro": _run_macro_job,
    "alerts": _run_alerts_job,
    "payments": _run_payments_job,
    "agenda": _run_agenda_job,
    "outreach": _run_scheduled_outreach_job,
    "sla": _run_sla_job,
    "prices": _run_prices_job,
    "prices_weekly": _run_price_observatory_weekly_job,
}


def _dispatch_cron_jobs(job_keys: list[str]):
    if not _is_cron_authorized():
        return jsonify({"error": "Unauthorized cron trigger"}), 401
    container: Container = cron_bp.container  # type: ignore[attr-defined]
    results: dict[str, Any] = {}
    for key in job_keys:
        runner = _CRON_JOB_RUNNERS.get(key)
        if runner is not None:
            results.update(runner(container))
    return jsonify({"status": "ok", "jobs": job_keys, **results}), 200


@cron_bp.route("/sync-fx", methods=["GET", "POST"])
def cron_sync_fx():
    return _dispatch_cron_jobs(["fx"])


@cron_bp.route("/sync-markets", methods=["GET", "POST"])
def cron_sync_markets():
    return _dispatch_cron_jobs(["markets", "alerts"])


@cron_bp.route("/sync-macro", methods=["GET", "POST"])
def cron_sync_macro():
    return _dispatch_cron_jobs(["macro"])


@cron_bp.route("/reconcile-payments", methods=["GET", "POST"])
def cron_reconcile_payments():
    return _dispatch_cron_jobs(["payments"])


@cron_bp.route("/agenda-alerts", methods=["GET", "POST"])
def cron_agenda_alerts():
    return _dispatch_cron_jobs(["agenda", "outreach"])


@cron_bp.route("/partner-outreach", methods=["GET", "POST"])
def cron_partner_outreach():
    return _dispatch_cron_jobs(["outreach"])


@cron_bp.route("/check-sla", methods=["GET", "POST"])
def cron_check_sla():
    return _dispatch_cron_jobs(["sla"])


@cron_bp.route("/sync-prices", methods=["GET", "POST"])
def cron_sync_prices():
    return _dispatch_cron_jobs(["prices"])


@cron_bp.route("/price-observatory-weekly", methods=["GET", "POST"])
def cron_price_observatory_weekly():
    return _dispatch_cron_jobs(["prices_weekly"])


@cron_bp.route("/integrations-status", methods=["GET"])
def cron_integrations_status():
    if not _is_cron_authorized():
        return jsonify({"error": "Unauthorized cron trigger"}), 401
    return jsonify(get_integrations_status()), 200


@cron_bp.route("/sync-all", methods=["GET", "POST"])
def cron_sync_all():
    """Executa todos os jobs (ou subconjunto via ?jobs=fx,markets,...) mantendo retrocompatibilidade."""
    raw_jobs = (request.args.get("jobs") or "").strip()
    if raw_jobs:
        selected = [j.strip().lower() for j in raw_jobs.split(",") if j.strip().lower() in _CRON_JOB_RUNNERS]
        if not selected:
            return jsonify({"error": "Nenhum job cron válido informado."}), 400
        return _dispatch_cron_jobs(selected)
    return _dispatch_cron_jobs(list(_CRON_JOB_RUNNERS.keys()))
