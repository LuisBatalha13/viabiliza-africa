"""Fórmulas puras de Project Finance, CPM e Curva de Juros Nelson-Siegel (VFTA-FIN-001).

Implementações determinísticas e auditáveis:
- LLCR (Loan Life Coverage Ratio)
- PLCR (Project Life Coverage Ratio)
- Debt Capacity (esculpida por DSCR alvo e/ou LLCR alvo)
- CPM (Critical Path Method com detecção de ciclos)
- Nelson-Siegel (1987) curva de rendimentos zero-cupão
"""

from __future__ import annotations

from collections import deque
import math
from typing import Any


def _pv_series(series: list[float], discount_rate: float, periods: int | None = None) -> float:
    if discount_rate <= -1.0:
        raise ValueError(f"Taxa de desconto inválida (r <= -100%): {discount_rate}")
    limit = len(series) if periods is None else max(0, min(len(series), int(periods)))
    total = 0.0
    for idx in range(limit):
        t = idx + 1
        total += float(series[idx]) / ((1.0 + discount_rate) ** t)
    return total


def llcr(
    cfads_series: list[float],
    debt_balance: float,
    discount_rate: float,
    maturity_years: int | None = None,
) -> float | None:
    """Loan Life Coverage Ratio: PV(CFADS_1..M, r_d) / Dívida Remanescente.

    Retorna None quando debt_balance <= 0 (nunca substitui indefinido por constante arbitrária).
    """
    debt = float(debt_balance)
    if debt <= 0.0:
        return None
    if not cfads_series:
        return 0.0
    m = len(cfads_series) if maturity_years is None else int(maturity_years)
    if m <= 0:
        return 0.0
    return _pv_series(cfads_series, float(discount_rate), periods=m) / debt


def plcr(
    cfads_series: list[float],
    debt_balance: float,
    discount_rate: float,
) -> float | None:
    """Project Life Coverage Ratio: PV(CFADS_1..N, r_d) / Dívida Remanescente.

    Retorna None quando debt_balance <= 0.
    """
    return llcr(cfads_series, debt_balance, discount_rate, maturity_years=None)


def debt_capacity(
    cfads_series: list[float],
    interest_rate: float,
    maturity_years: int,
    *,
    target_dscr: float = 1.20,
    target_llcr: float | None = None,
) -> dict[str, Any]:
    """Capacidade máxima de dívida bancável sob covenants de DSCR e/ou LLCR.

    Retorna o montante máximo financiável, o limite DSCR, o limite LLCR (se informado)
    e qual covenant é vinculativo (``binding_constraint``).
    """
    r = float(interest_rate)
    if r <= -1.0:
        raise ValueError(f"Taxa de juro inválida (r <= -100%): {interest_rate}")
    m = max(0, int(maturity_years))
    dscr_min = float(target_dscr)
    if dscr_min <= 0.0:
        raise ValueError(f"DSCR alvo deve ser > 0: {target_dscr}")
    if m == 0 or not cfads_series:
        return {
            "max_debt": 0.0,
            "dscr_sculpted_capacity": 0.0,
            "llcr_capacity": None if target_llcr is None else 0.0,
            "binding_constraint": "none",
            "pv_cfads_loan_life": 0.0,
        }

    eff_m = min(m, len(cfads_series))
    sculpted_cap = sum(
        max(0.0, float(cfads_series[idx]) / dscr_min) / ((1.0 + r) ** (idx + 1))
        for idx in range(eff_m)
    )
    pv_cfads = _pv_series(cfads_series, r, periods=eff_m)

    llcr_cap: float | None = None
    if target_llcr is not None:
        llcr_min = float(target_llcr)
        if llcr_min <= 0.0:
            raise ValueError(f"LLCR alvo deve ser > 0: {target_llcr}")
        llcr_cap = pv_cfads / llcr_min

    if llcr_cap is not None and llcr_cap < sculpted_cap:
        max_debt = llcr_cap
        binding = "llcr"
    else:
        max_debt = sculpted_cap
        binding = "dscr"

    return {
        "max_debt": round(max_debt, 2),
        "dscr_sculpted_capacity": round(sculpted_cap, 2),
        "llcr_capacity": None if llcr_cap is None else round(llcr_cap, 2),
        "binding_constraint": binding,
        "pv_cfads_loan_life": round(pv_cfads, 2),
    }


def critical_path_method(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Critical Path Method (CPM) determinístico sobre grafo DAG de actividades.

    Cada tarefa deve conter ``id`` (str), ``duration`` (>= 0) e opcionalmente
    ``depends_on`` (lista de IDs predecessores). Levanta ``ValueError`` em caso de
    ciclo, ID duplicado ou dependência inexistente.
    """
    if not tasks:
        return {"project_duration": 0.0, "critical_path": [], "tasks": {}}

    task_map: dict[str, dict[str, Any]] = {}
    for raw in tasks:
        tid = str(raw.get("id") or "").strip()
        if not tid:
            raise ValueError("Tarefa CPM sem identificador 'id'.")
        if tid in task_map:
            raise ValueError(f"Identificador de tarefa CPM duplicado: '{tid}'.")
        dur = float(raw.get("duration", 0.0))
        if dur < 0.0:
            raise ValueError(f"Duração negativa inválida para tarefa '{tid}': {dur}")
        deps = [str(d).strip() for d in (raw.get("depends_on") or []) if str(d).strip()]
        task_map[tid] = {"duration": dur, "depends_on": list(dict.fromkeys(deps))}

    succ: dict[str, list[str]] = {tid: [] for tid in task_map}
    in_deg: dict[str, int] = {tid: 0 for tid in task_map}
    for tid, info in task_map.items():
        for dep in info["depends_on"]:
            if dep not in task_map:
                raise ValueError(f"Dependência inexistente '{dep}' referenciada por '{tid}'.")
            succ[dep].append(tid)
            in_deg[tid] += 1

    # Ordenação topológica (Kahn) para detectar ciclos
    q: deque[str] = deque(tid for tid, deg in in_deg.items() if deg == 0)
    topo: list[str] = []
    while q:
        node = q.popleft()
        topo.append(node)
        for nxt in succ[node]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                q.append(nxt)

    if len(topo) != len(task_map):
        raise ValueError("Ciclo detectado no cronograma CPM.")

    # Forward pass (ES / EF)
    es: dict[str, float] = {}
    ef: dict[str, float] = {}
    for tid in topo:
        deps = task_map[tid]["depends_on"]
        es[tid] = max((ef[d] for d in deps), default=0.0)
        ef[tid] = es[tid] + task_map[tid]["duration"]

    project_duration = max(ef.values(), default=0.0)

    # Backward pass (LS / LF)
    ls: dict[str, float] = {}
    lf: dict[str, float] = {}
    for tid in reversed(topo):
        nxts = succ[tid]
        lf[tid] = min((ls[n] for n in nxts), default=project_duration)
        ls[tid] = lf[tid] - task_map[tid]["duration"]

    results: dict[str, dict[str, Any]] = {}
    critical_path: list[str] = []
    for tid in topo:
        total_float = ls[tid] - es[tid]
        is_crit = abs(total_float) <= 1e-9
        if is_crit:
            critical_path.append(tid)
        results[tid] = {
            "duration": round(task_map[tid]["duration"], 6),
            "es": round(es[tid], 6),
            "ef": round(ef[tid], 6),
            "ls": round(ls[tid], 6),
            "lf": round(lf[tid], 6),
            "total_float": round(total_float, 6),
            "is_critical": is_crit,
        }

    return {
        "project_duration": round(project_duration, 6),
        "critical_path": critical_path,
        "tasks": results,
    }


def nelson_siegel_yield(
    maturity_years: float,
    beta0: float,
    beta1: float,
    beta2: float,
    tau: float,
) -> float:
    """Curva de rendimentos zero-cupão de Nelson-Siegel (1987).

    y(t) = b0 + b1 * ((1 - e^(-t/tau)) / (t/tau))
              + b2 * (((1 - e^(-t/tau)) / (t/tau)) - e^(-t/tau))
    """
    t = float(maturity_years)
    t_scale = float(tau)
    if t < 0.0:
        raise ValueError(f"Maturidade inválida (t < 0): {maturity_years}")
    if t_scale <= 0.0:
        raise ValueError(f"Parâmetro tau deve ser > 0: {tau}")
    b0, b1, b2 = float(beta0), float(beta1), float(beta2)
    if t <= 1e-12:
        # Limite analítico quando t -> 0+: fator1 -> 1, fator2 -> 0
        return b0 + b1
    x = t / t_scale
    exp_neg_x = math.exp(-x)
    factor1 = (1.0 - exp_neg_x) / x
    factor2 = factor1 - exp_neg_x
    return b0 + b1 * factor1 + b2 * factor2


def nelson_siegel_curve(
    maturities_years: list[float],
    beta0: float,
    beta1: float,
    beta2: float,
    tau: float,
) -> list[dict[str, float]]:
    """Calcula a curva Nelson-Siegel para uma lista de maturidades (anos)."""
    return [
        {
            "maturity_years": float(m),
            "yield_value": nelson_siegel_yield(m, beta0, beta1, beta2, tau),
        }
        for m in maturities_years
    ]
