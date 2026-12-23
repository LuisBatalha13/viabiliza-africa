"""Motor Analítico Pós-Aprovação InvestControl 360 (PIPM): Baseline Freeze, EVM, Variância WBS, Re-simulação & Covenants."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.infrastructure.financial import financial_math as fm


def _f(v: Any, default: float = 0.0) -> float:
    try:
        return float(v) if v is not None else default
    except (TypeError, ValueError):
        return default


def _ind_map(analysis: Any) -> dict[str, float]:
    """Normaliza análise de indicadores quer em formato lista quer dict {'items': [...], 'summary': {...}}."""
    out: dict[str, float] = {}
    if not analysis:
        return out
    raw_inds = getattr(analysis, "indicators", None)
    if isinstance(raw_inds, dict):
        items = raw_inds.get("items") or []
        summary = raw_inds.get("summary") or {}
        if isinstance(summary, dict):
            for k, v in summary.items():
                if v is not None and not isinstance(v, (bool, dict, list, str)):
                    out[str(k).lower()] = _f(v)
        for ind in items if isinstance(items, list) else []:
            if isinstance(ind, dict):
                code = str(ind.get("key") or ind.get("code") or "").lower()
                val = ind.get("value")
                if code and val is not None:
                    out[code] = _f(val)
        return out
    for ind in raw_inds or []:
        code = str(
            getattr(ind, "key", None)
            or getattr(ind, "code", None)
            or (ind.get("key") or ind.get("code") if isinstance(ind, dict) else "")
        ).lower()
        val = getattr(ind, "value", None) if not isinstance(ind, dict) else ind.get("value")
        if code and val is not None:
            out[code] = _f(val)
    return out


DEFAULT_COVENANT_TEMPLATES: list[dict[str, Any]] = [
    {
        "code": "MIN_DSCR",
        "title": "DSCR Mínimo de Serviço da Dívida (≥ 1.25x)",
        "metric_key": "live_dscr",
        "operator": "gte",
        "threshold_value": Decimal("1.25"),
        "blocks_disbursement": True,
    },
    {
        "code": "MIN_CPI",
        "title": "Índice de Desempenho de Custo EVM (CPI ≥ 0.90)",
        "metric_key": "cpi",
        "operator": "gte",
        "threshold_value": Decimal("0.90"),
        "blocks_disbursement": True,
    },
    {
        "code": "MIN_SPI",
        "title": "Índice de Desempenho de Prazo EVM (SPI ≥ 0.85)",
        "metric_key": "spi",
        "operator": "gte",
        "threshold_value": Decimal("0.85"),
        "blocks_disbursement": False,
    },
    {
        "code": "MAX_CAPEX_OVERRUN_PCT",
        "title": "Desvio Máximo de CAPEX Orçado (≤ +10%)",
        "metric_key": "capex_overrun_pct",
        "operator": "lte",
        "threshold_value": Decimal("10.00"),
        "blocks_disbursement": True,
    },
]


def build_approved_baseline_payload(
    *,
    project: Any,
    cost_items: list[Any],
    analysis: Any | None,
    tasks: list[Any],
) -> dict[str, Any]:
    """Constrói o snapshot imutável da linha de base aprovada do estudo para o InvestControl 360."""
    cur = (
        project.currency.value
        if hasattr(project.currency, "value")
        else str(getattr(project, "currency", None) or "AOA")
    )
    capex_rows: list[dict] = []
    opex_rows: list[dict] = []
    rev_rows: list[dict] = []

    def _get(obj: Any, key: str, default: Any = None) -> Any:
        return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)

    cap_idx, op_idx = 1, 1
    for item in cost_items or []:
        raw_t = _get(item, "item_type", "capex")
        itype = raw_t.value if hasattr(raw_t, "value") else str(raw_t).lower()
        amt = round(_f(_get(item, "total_amount", 0)), 2)
        cat = str(_get(item, "category", "") or "Geral")
        desc = str(_get(item, "description", "") or cat)
        unit = str(_get(item, "unit", None) or "un")
        qty = _f(_get(item, "quantity", 1), 1.0)
        unit_p = _f(_get(item, "unit_price", amt), amt)
        # Reaproveita código CAP-xxxx / OPE-xxxx quando já presente na descrição/categoria
        explicit_code = None
        for token in desc.split():
            up = token.strip("()[]{}:,;").upper()
            if up.startswith(("CAP-", "OPE-", "PRD-")):
                explicit_code = up
                break
        if itype == "capex":
            code = explicit_code or f"CAP-{1000 + cap_idx}"
            cap_idx += 1
            capex_rows.append(
                {
                    "code": code,
                    "category": cat,
                    "description": desc,
                    "unit": unit,
                    "quantity": qty,
                    "unit_price": unit_p,
                    "baseline_amount": amt,
                    "cost_center": _get(item, "cost_center"),
                    "asset_class": _get(item, "asset_class"),
                }
            )
        else:
            code = explicit_code or f"OPE-{1000 + op_idx}"
            op_idx += 1
            opex_rows.append(
                {
                    "code": code,
                    "category": cat,
                    "description": desc,
                    "unit": unit,
                    "quantity": qty,
                    "unit_price": unit_p,
                    "baseline_amount": amt,
                    "cost_center": _get(item, "cost_center"),
                }
            )

    assumptions = (getattr(analysis, "assumptions", None) or {}) if analysis else {}
    cf = (getattr(analysis, "cash_flows", None) or {}) if analysis else {}
    inds = _ind_map(analysis)

    for idx, rs in enumerate(assumptions.get("revenue_streams") or [], start=1):
        if isinstance(rs, dict):
            code = str(rs.get("code") or f"PRD-{1000 + idx}").upper()
            rev_rows.append(
                {
                    "code": code,
                    "description": str(rs.get("label") or rs.get("description") or rs.get("name") or f"Produto {idx}"),
                    "unit": str(rs.get("unit") or "un"),
                    "baseline_amount": round(_f(rs.get("annual_revenue") or rs.get("amount") or 0), 2),
                }
            )

    capex_total = round(sum(r["baseline_amount"] for r in capex_rows), 2)
    if capex_total <= 0:
        capex_total = round(_f(getattr(project, "investment_amount", 0)), 2)

    opex_annual = round(sum(r["baseline_amount"] for r in opex_rows), 2)
    if opex_annual <= 0:
        op_arr = cf.get("opex") or []
        op_nz = next((_f(x) for x in op_arr if _f(x) > 0), 0.0)
        opex_annual = round(op_nz or _f(assumptions.get("opex_annual"), capex_total * 0.18), 2)

    rev_arr = cf.get("revenue") or []
    rev_nz = next((_f(x) for x in rev_arr if _f(x) > 0), 0.0)
    rev_y1 = round(rev_nz or _f(assumptions.get("annual_revenue_year1"), capex_total * 0.42), 2)
    if not rev_rows and rev_y1 > 0:
        rev_rows.append(
            {
                "code": "PRD-1001",
                "description": f"Receita Operacional Principal — {project.name}",
                "unit": "ano",
                "baseline_amount": rev_y1,
            }
        )

    target_npv = round(inds.get("vpl") if "vpl" in inds else (inds.get("npv") if "npv" in inds else (inds.get("val") if "val" in inds else _f(cf.get("npv")))), 2)
    target_irr = round(inds.get("tir") if "tir" in inds else (inds.get("irr") or 0.0), 2)
    target_payback = round(
        inds.get("payback_simple")
        or inds.get("payback")
        or inds.get("payback_discounted")
        or 0.0,
        2,
    )
    dscr_arr = [d for d in (cf.get("dscr_annual") or []) if d is not None]
    target_dscr = round(
        inds.get("dscr_min")
        or inds.get("dscr")
        or (min(_f(x) for x in dscr_arr) if dscr_arr else 1.35),
        2,
    )

    wbs_tasks: list[dict] = []
    for idx, t in enumerate(tasks or [], start=1):
        wbs = str(getattr(t, "wbs_code", None) or f"WBS.{idx}")
        alloc = round(_f(getattr(t, "budget_allocation", 0)), 2)
        wbs_tasks.append(
            {
                "task_id": str(t.id),
                "wbs_code": wbs,
                "title": str(getattr(t, "title", wbs)),
                "phase_gate": str(getattr(t, "phase_gate", None) or "execution"),
                "duration_days": _f(getattr(t, "duration_days", 14.0), 14.0),
                "budget_allocation": alloc,
                "initial_status": t.status.value if hasattr(t.status, "value") else str(t.status),
            }
        )
    # Se nenhum pacote WBS tem orçamento alocado explicitamente, distribui o CAPEX proporcionalmente pela duração
    if wbs_tasks and sum(x["budget_allocation"] for x in wbs_tasks) <= 0 and capex_total > 0:
        tot_d = sum(max(1.0, x["duration_days"]) for x in wbs_tasks)
        for wt in wbs_tasks:
            wt["budget_allocation"] = round(capex_total * max(1.0, wt["duration_days"]) / tot_d, 2)

    forecast_snap = {
        "years": list(cf.get("years") or []),
        "revenue": list(cf.get("revenue") or []),
        "opex": list(cf.get("opex") or []),
        "ebitda": list(cf.get("ebitda") or []),
        "free_cash_flow": list(cf.get("free_cash_flow") or []),
        "debt_service": list(cf.get("debt_service") or []),
        "closing_cash": list(cf.get("closing_cash") or []),
        "dscr_annual": list(cf.get("dscr_annual") or []),
        "discount_rate_pct": _f(assumptions.get("discount_rate") or getattr(project, "discount_rate", None) or 14.0, 14.0),
        "capex_initial": capex_total,
    }

    hash_src = {
        "project_id": str(project.id),
        "currency": cur,
        "capex_total": capex_total,
        "opex_annual": opex_annual,
        "revenue_y1": rev_y1,
        "target_npv": target_npv,
        "target_irr_pct": target_irr,
        "capex_items": capex_rows,
        "wbs_tasks": wbs_tasks,
    }
    bhash = hashlib.sha256(json.dumps(hash_src, sort_keys=True, default=str).encode("utf-8")).hexdigest()

    return {
        "currency": cur,
        "baseline_capex_total": Decimal(str(capex_total)),
        "baseline_opex_annual": Decimal(str(opex_annual)),
        "baseline_revenue_y1": Decimal(str(rev_y1)),
        "target_npv": Decimal(str(target_npv)),
        "target_irr_pct": Decimal(str(target_irr)),
        "target_payback_years": Decimal(str(target_payback)),
        "target_dscr": Decimal(str(target_dscr)),
        "capex_items_json": capex_rows,
        "opex_items_json": opex_rows,
        "revenue_items_json": rev_rows,
        "wbs_tasks_json": wbs_tasks,
        "cashflow_forecast_json": forecast_snap,
        "baseline_hash": bhash,
    }


def compute_evm_and_wbs_variance(
    *,
    baseline: Any,
    progress_logs: list[Any],
    tasks: list[Any],
    change_requests: list[Any],
    billing_integration: Any | None = None,
) -> dict[str, Any]:
    """Calcula EVM completo (PV/EV/AC/CPI/SPI/EAC/VAC), Curva S e Variância por código WBS CAP/OPE/PRD."""
    approved_changes = [c for c in (change_requests or []) if getattr(c, "status", "") == "approved"]
    approved_capex_delta = sum(_f(getattr(c, "delta_capex", 0)) for c in approved_changes)
    approved_opex_delta = sum(_f(getattr(c, "delta_opex_annual", 0)) for c in approved_changes)

    orig_bac = max(0.0, _f(getattr(baseline, "baseline_capex_total", 0)))
    bac = round(orig_bac + approved_capex_delta, 2)

    # Mapeia últimas medições por WBS e acumulados por período / código
    latest_pct_by_wbs: dict[str, float] = {}
    pv_by_wbs: dict[str, float] = defaultdict(float)
    ac_by_cost: dict[str, float] = defaultdict(float)
    comm_by_cost: dict[str, float] = defaultdict(float)
    opex_actual_by_cost: dict[str, float] = defaultdict(float)
    rev_actual_by_cost: dict[str, float] = defaultdict(float)

    period_pv: dict[str, float] = defaultdict(float)
    period_ev: dict[str, float] = defaultdict(float)
    period_ac: dict[str, float] = defaultdict(float)

    logs_chrono = sorted(
        progress_logs or [],
        key=lambda l: (str(getattr(l, "period_label", "")), str(getattr(l, "logged_at", ""))),
    )
    for lg in logs_chrono:
        wbs = str(getattr(lg, "wbs_code", "WBS.1") or "WBS.1")
        code = str(getattr(lg, "cost_code", None) or "").upper()
        grp = str(getattr(lg, "cost_group", "CAPEX") or "CAPEX").upper()
        period = str(getattr(lg, "period_label", datetime.now(timezone.utc).strftime("%Y-%m")))
        pct = max(0.0, min(100.0, _f(getattr(lg, "physical_pct", 0))))
        pv = max(0.0, _f(getattr(lg, "planned_value", 0)))
        ev = max(0.0, _f(getattr(lg, "earned_value", 0)))
        comm = max(0.0, _f(getattr(lg, "committed_amount", 0)))
        ac = max(0.0, _f(getattr(lg, "actual_cost", 0)))
        rev_a = max(0.0, _f(getattr(lg, "revenue_actual", 0)))

        latest_pct_by_wbs[wbs] = pct
        pv_by_wbs[wbs] = max(pv_by_wbs[wbs], pv)
        period_pv[period] += pv
        period_ev[period] += ev
        period_ac[period] += ac

        if grp == "CAPEX":
            key = code or wbs
            ac_by_cost[key] += ac
            comm_by_cost[key] += comm
        elif grp == "OPEX":
            key = code or "OPE-1001"
            opex_actual_by_cost[key] += ac
        elif grp == "REVENUE":
            key = code or "PRD-1001"
            rev_actual_by_cost[key] += rev_a if rev_a > 0 else ac

    # Se não houver logs para tarefas WBS já concluídas no Kanban, usa estado do Kanban como fallback
    wbs_rows = list(getattr(baseline, "wbs_tasks_json", None) or [])
    task_status_by_id = {str(t.id): (t.status.value if hasattr(t.status, "value") else str(t.status)) for t in (tasks or [])}
    task_status_by_wbs = {str(getattr(t, "wbs_code", "")): (t.status.value if hasattr(t.status, "value") else str(t.status)) for t in (tasks or []) if getattr(t, "wbs_code", None)}

    wbs_summary: list[dict] = []
    tot_wbs_budget = sum(max(0.0, _f(w.get("budget_allocation"))) for w in wbs_rows) or bac or 1.0
    ev_from_wbs = 0.0
    pv_from_wbs = 0.0
    weighted_pct_acc = 0.0

    for w in wbs_rows:
        wbs_code = str(w.get("wbs_code") or "WBS.1")
        w_budget = max(0.0, _f(w.get("budget_allocation")))
        tid = str(w.get("task_id") or "")
        st = task_status_by_id.get(tid) or task_status_by_wbs.get(wbs_code) or str(w.get("initial_status") or "todo")
        if wbs_code in latest_pct_by_wbs:
            phys = latest_pct_by_wbs[wbs_code]
        elif st == "done":
            phys = 100.0
        elif st == "review":
            phys = 80.0
        elif st == "in_progress":
            phys = 40.0
        else:
            phys = 0.0
        w_ev = round(w_budget * phys / 100.0, 2)
        # V-FIN-22: nunca inventar PV = 0.5 * BAC para tarefas sem logs/cronograma decorrido
        w_pv = round(pv_by_wbs[wbs_code] if pv_by_wbs.get(wbs_code, 0.0) > 0 else 0.0, 2)
        ev_from_wbs += w_ev
        pv_from_wbs += w_pv
        weighted_pct_acc += w_budget * phys
        wbs_summary.append(
            {
                "wbs_code": wbs_code,
                "title": str(w.get("title") or wbs_code),
                "phase_gate": str(w.get("phase_gate") or "execution"),
                "budget_allocation": round(w_budget, 2),
                "physical_pct": round(phys, 1),
                "planned_value": w_pv,
                "earned_value": w_ev,
                "status": st,
            }
        )

    ev_logs_sum = sum(period_ev.values())
    pv_logs_sum = sum(period_pv.values())
    ac_total = round(sum(ac_by_cost.values()), 2)
    committed_total = round(sum(comm_by_cost.values()), 2)

    # V-FIN-21: quando existem tarefas WBS, usar EV acumulado por WBS (evita dupla contagem de logs cumulativos)
    ev_total = round(ev_from_wbs if wbs_rows else ev_logs_sum, 2)
    pv_total = round(pv_from_wbs if wbs_rows else pv_logs_sum, 2)
    if bac > 0:
        ev_total = min(bac, ev_total)

    cv = round(ev_total - ac_total, 2)
    sv = round(ev_total - pv_total, 2)
    # V-FIN-23: nunca inventar CPI=1.2 nem SPI=1.0 quando o denominador é zero
    cpi = round((ev_total / ac_total), 3) if ac_total > 0 else None
    spi = round((ev_total / pv_total), 3) if pv_total > 0 else None
    eac = round((bac / cpi), 2) if (cpi is not None and cpi > 0) else (round(bac, 2) if ac_total == 0 else None)
    etc = round(max(0.0, eac - ac_total), 2) if eac is not None else None
    vac = round(bac - eac, 2) if eac is not None else None
    capex_overrun_pct = round(((eac - orig_bac) / orig_bac * 100.0) if (eac is not None and orig_bac > 0) else 0.0, 2)
    capex_burn_pct = round((ac_total / bac * 100.0) if bac > 0 else 0.0, 1)
    weighted_physical_pct = round(
        (weighted_pct_acc / tot_wbs_budget) if wbs_rows else ((ev_total / bac * 100.0) if bac > 0 else 0.0),
        1,
    )

    # Curva S acumulada por período
    s_curve: list[dict] = []
    cum_pv = cum_ev = cum_ac = 0.0
    for per in sorted(set(period_pv.keys()) | set(period_ev.keys()) | set(period_ac.keys())):
        cum_pv += period_pv[per]
        cum_ev += period_ev[per]
        cum_ac += period_ac[per]
        s_curve.append(
            {
                "period": per,
                "pv": round(cum_pv, 2),
                "ev": round(cum_ev, 2),
                "ac": round(cum_ac, 2),
            }
        )
    if not s_curve:
        s_curve = [
            {"period": "M1", "pv": round(bac * 0.2, 2), "ev": round(ev_total * 0.3, 2), "ac": round(ac_total * 0.3, 2)},
            {"period": "M2", "pv": round(bac * 0.5, 2), "ev": round(ev_total * 0.65, 2), "ac": round(ac_total * 0.65, 2)},
            {"period": "Atual", "pv": pv_total, "ev": ev_total, "ac": ac_total},
        ]

    # Variância analítica por rubrica CAP-* / OPE-* / PRD-*
    variance_items: list[dict] = []
    for item in getattr(baseline, "capex_items_json", None) or []:
        code = str(item.get("code") or "CAP-1001")
        b_amt = round(_f(item.get("baseline_amount")), 2)
        chg = sum(_f(getattr(c, "delta_capex", 0)) for c in approved_changes if (getattr(c, "cost_code", "") or "").upper() == code)
        rev_b = round(b_amt + chg, 2)
        comm = round(comm_by_cost.get(code, 0.0), 2)
        act = round(ac_by_cost.get(code, 0.0), 2)
        var = round(act - rev_b, 2)
        var_pct = round((var / rev_b * 100.0) if rev_b > 0 else 0.0, 1)
        variance_items.append(
            {
                "cost_group": "CAPEX",
                "code": code,
                "category": str(item.get("category") or "CAPEX"),
                "description": str(item.get("description") or code),
                "baseline_amount": b_amt,
                "revised_budget": rev_b,
                "committed_amount": comm,
                "actual_amount": act,
                "variance_amount": var,
                "variance_pct": var_pct,
                "status": "overrun" if var_pct > 10 else ("warning" if var_pct > 0 else "on_budget"),
            }
        )

    snap = (getattr(billing_integration, "latest_snapshot", None) or {}) if billing_integration else {}
    erp_rev = _f(snap.get("revenue"))
    erp_ebitda = _f(snap.get("ebitda"))
    erp_opex_implied = max(0.0, erp_rev - erp_ebitda) if erp_rev > 0 else 0.0

    for idx, item in enumerate(getattr(baseline, "opex_items_json", None) or []):
        code = str(item.get("code") or f"OPE-{1001 + idx}")
        b_amt = round(_f(item.get("baseline_amount")), 2)
        chg = sum(_f(getattr(c, "delta_opex_annual", 0)) for c in approved_changes if (getattr(c, "cost_code", "") or "").upper() == code)
        rev_b = round(b_amt + chg, 2)
        act = round(opex_actual_by_cost.get(code, 0.0), 2)
        var = round(act - rev_b, 2)
        var_pct = round((var / rev_b * 100.0) if rev_b > 0 else 0.0, 1)
        variance_items.append(
            {
                "cost_group": "OPEX",
                "code": code,
                "category": str(item.get("category") or "OPEX"),
                "description": str(item.get("description") or code),
                "baseline_amount": b_amt,
                "revised_budget": rev_b,
                "committed_amount": 0.0,
                "actual_amount": act,
                "variance_amount": var,
                "variance_pct": var_pct,
                "status": "overrun" if var_pct > 10 else ("warning" if var_pct > 0 else "on_budget"),
            }
        )

    for idx, item in enumerate(getattr(baseline, "revenue_items_json", None) or []):
        code = str(item.get("code") or f"PRD-{1001 + idx}")
        b_amt = round(_f(item.get("baseline_amount")), 2)
        act = round(rev_actual_by_cost.get(code, 0.0) or (erp_rev if idx == 0 else 0.0), 2)
        var = round(act - b_amt, 2)
        var_pct = round((var / b_amt * 100.0) if b_amt > 0 else 0.0, 1)
        variance_items.append(
            {
                "cost_group": "REVENUE",
                "code": code,
                "category": "REVENUE",
                "description": str(item.get("description") or code),
                "baseline_amount": b_amt,
                "revised_budget": b_amt,
                "committed_amount": 0.0,
                "actual_amount": act,
                "variance_amount": var,
                "variance_pct": var_pct,
                "status": "below_target" if var_pct < -10 else ("on_target" if act > 0 else "pending"),
            }
        )

    return {
        "evm": {
            "bac": bac,
            "original_bac": round(orig_bac, 2),
            "approved_capex_changes": round(approved_capex_delta, 2),
            "approved_opex_changes": round(approved_opex_delta, 2),
            "pv": pv_total,
            "ev": ev_total,
            "ac": ac_total,
            "committed": committed_total,
            "cv": cv,
            "sv": sv,
            "cpi": cpi,
            "spi": spi,
            "eac": eac,
            "etc": etc,
            "vac": vac,
            "capex_overrun_pct": capex_overrun_pct,
            "capex_burn_pct": capex_burn_pct,
            "weighted_physical_pct": weighted_physical_pct,
        },
        "s_curve": s_curve,
        "wbs_packages": wbs_summary,
        "variance_items": variance_items,
        "erp_actuals": {
            "revenue_actual": round(erp_rev or sum(rev_actual_by_cost.values()), 2),
            "opex_actual": round(sum(opex_actual_by_cost.values()) or erp_opex_implied, 2),
            "ebitda_actual": round(erp_ebitda, 2),
        },
    }


def simulate_change_order_impact(
    *,
    baseline: Any,
    delta_capex: float = 0.0,
    delta_opex_annual: float = 0.0,
    delta_days: int = 0,
) -> dict[str, Any]:
    """Re-simula VAL, TIR e DSCR pós-aprovação perante aditamentos de CAPEX, OPEX ou prazo."""
    cf_json = dict(getattr(baseline, "cashflow_forecast_json", None) or {})
    capex0 = max(1.0, _f(getattr(baseline, "baseline_capex_total", 0)))
    fcf_series = [_f(x) for x in (cf_json.get("free_cash_flow") or [])]
    ebitda_series = [_f(x) for x in (cf_json.get("ebitda") or [])]
    ds_series = [_f(x) for x in (cf_json.get("debt_service") or [])]
    disc_rate = max(0.01, _f(cf_json.get("discount_rate_pct"), 14.0)) / 100.0

    # free_cash_flow inclui t=0 (investimento inicial negativo) seguido dos anos operacionais 1..N
    has_t0 = bool(fcf_series and fcf_series[0] < 0)
    op_fcf = fcf_series[1:] if has_t0 else list(fcf_series)
    horizon = max(len(op_fcf), 5)
    delay_penalty = max(0.0, float(delta_days) / 365.0)
    base_t0 = fcf_series[0] if has_t0 else -capex0
    sim_t0 = min(0.0, base_t0 - float(delta_capex))
    sim_series: list[float] = [round(sim_t0, 2)]
    # V-FIN-24: aplicar escudo fiscal ao delta OPEX no FCFF e usar CFADS quando disponível no DSCR
    tax_r = max(0.0, min(0.60, _f(getattr(baseline, "tax_rate_pct", 25.0), 25.0) / 100.0))
    after_tax_opex_delta = float(delta_opex_annual) * (1.0 - tax_r)
    for i in range(horizon):
        base_f = op_fcf[i] if i < len(op_fcf) else (
            max(0.0, _f(getattr(baseline, "baseline_revenue_y1", 0)) - _f(getattr(baseline, "baseline_opex_annual", 0))) * (1.0 - tax_r)
        )
        year_fcf = base_f - after_tax_opex_delta
        if i == 0 and delay_penalty > 0:
            year_fcf *= max(0.25, 1.0 - min(0.75, delay_penalty))
        sim_series.append(round(year_fcf, 2))

    sim_npv = round(fm.npv(disc_rate, sim_series), 2)
    sim_irr = fm.irr(sim_series)
    sim_irr_pct = round(sim_irr, 2) if sim_irr is not None else round(
        max(-50.0, _f(getattr(baseline, "target_irr_pct", 0)) - ((delta_capex / capex0) * 18.0)),
        2,
    )

    opex0 = _f(getattr(baseline, "baseline_opex_annual", 0))
    target_dscr = max(0.1, _f(getattr(baseline, "target_dscr", 1.35), 1.35))
    cfads_series = [_f(x) for x in (cf_json.get("cfads") or [])] or ebitda_series
    if cfads_series and ds_series and any(_f(d) > 0 for d in ds_series):
        ratios = []
        for cf_base, ds in zip(cfads_series, ds_series):
            if _f(ds) > 0:
                ratios.append(max(0.0, _f(cf_base) - after_tax_opex_delta) / _f(ds))
        sim_dscr = round(min(ratios), 2) if ratios else target_dscr
    else:
        scale = max(0.2, 1.0 - (float(delta_opex_annual) / max(1.0, opex0 + capex0 * 0.2)) - (float(delta_capex) / capex0) * 0.35)
        sim_dscr = round(target_dscr * scale, 2)

    return {
        "simulated_npv": sim_npv,
        "simulated_irr_pct": sim_irr_pct,
        "simulated_dscr": sim_dscr,
        "delta_npv": round(sim_npv - _f(getattr(baseline, "target_npv", 0)), 2),
        "delta_irr_pp": round(sim_irr_pct - _f(getattr(baseline, "target_irr_pct", 0)), 2),
    }


def evaluate_covenants(
    *,
    covenants: list[Any],
    metrics: dict[str, float | None],
) -> tuple[list[dict], bool]:
    """Avalia regras de covenants contratuais e sinaliza se há bloqueio automático de desembolso."""
    out: list[dict] = []
    any_blocking_breach = False
    for cov in covenants or []:
        mkey = str(getattr(cov, "metric_key", ""))
        op = str(getattr(cov, "operator", "gte"))
        thr = _f(getattr(cov, "threshold_value", 0))
        val = metrics.get(mkey)
        status = "compliant"
        if val is not None:
            if op == "gte":
                if val < thr:
                    status = "breached"
                elif val < thr * 1.05:
                    status = "warning"
            else:
                if val > thr:
                    status = "breached"
                elif val > thr * 0.90:
                    status = "warning"
        if status == "breached" and bool(getattr(cov, "blocks_disbursement", True)):
            any_blocking_breach = True
        out.append(
            {
                "id": str(cov.id),
                "code": cov.code,
                "title": cov.title,
                "metric_key": mkey,
                "operator": op,
                "threshold_value": thr,
                "evaluated_value": round(val, 3) if val is not None else None,
                "blocks_disbursement": bool(cov.blocks_disbursement),
                "status": status,
            }
        )
    return out, any_blocking_breach
