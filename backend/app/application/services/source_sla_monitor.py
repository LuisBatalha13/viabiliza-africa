"""Monitor de SLA & Observabilidade de Fontes de Dados (Rec #6 / VFTA-DQ-001).

Verifica ``last_successful_sync`` vs ``failure_sla_hours`` (migração 072 ``data_sources``)
e opcionalmente cria um cartão de alerta no **Trello** quando configurado
(``TRELLO_API_KEY``, ``TRELLO_API_TOKEN``, ``TRELLO_ALERT_LIST_ID``).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

import requests


def evaluate_source_slas(
    sources: list[dict[str, Any]],
    *,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Avalia quais fontes ultrapassaram o ``failure_sla_hours`` definido."""
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    breaches: list[dict[str, Any]] = []
    healthy = 0
    never_synced = 0

    for src in sources or []:
        sid = str(src.get("source_id") or "unknown")
        sla_h = max(1, int(src.get("failure_sla_hours") or 24))
        last_raw = src.get("last_successful_sync")
        if not last_raw:
            never_synced += 1
            breaches.append(
                {
                    "source_id": sid,
                    "source_name": src.get("source_name") or sid,
                    "status": "never_synced",
                    "sla_hours": sla_h,
                    "hours_since_sync": None,
                }
            )
            continue

        try:
            last_dt = datetime.fromisoformat(str(last_raw).replace("Z", "+00:00"))
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            age_h = (now - last_dt).total_seconds() / 3600.0
        except ValueError:
            age_h = float("inf")

        if age_h > sla_h:
            breaches.append(
                {
                    "source_id": sid,
                    "source_name": src.get("source_name") or sid,
                    "status": "sla_breached",
                    "sla_hours": sla_h,
                    "hours_since_sync": round(age_h, 2) if age_h != float("inf") else None,
                }
            )
        else:
            healthy += 1

    return {
        "checked_at": now.isoformat(),
        "total_sources": len(sources or []),
        "healthy_count": healthy,
        "never_synced_count": never_synced,
        "breached_count": len(breaches),
        "breaches": breaches,
    }


def dispatch_trello_sla_alert(
    report: dict[str, Any],
    *,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Cria cartão de alerta no Trello se configurado (fail-closed caso contrário)."""
    key = (os.getenv("TRELLO_API_KEY") or "").strip()
    token = (os.getenv("TRELLO_API_TOKEN") or "").strip()
    list_id = (os.getenv("TRELLO_ALERT_LIST_ID") or "").strip()
    if not (key and token and list_id):
        return {"sent": False, "configured": False, "reason": "trello_alert_env_missing"}
    if not report.get("breaches"):
        return {"sent": False, "configured": True, "reason": "no_breaches"}

    lines = [f"- **{b['source_id']}**: {b['status']} (SLA {b['sla_hours']}h)" for b in report["breaches"][:15]]
    resp = requests.post(
        "https://api.trello.com/1/cards",
        params={"key": key, "token": token},
        json={
            "idList": list_id,
            "name": f"[VFTA SLA] {len(report['breaches'])} fonte(s) fora do SLA",
            "desc": "\n".join(lines),
        },
        timeout=timeout,
        verify=True,
    )
    return {"sent": resp.status_code < 400, "configured": True, "status": resp.status_code}
