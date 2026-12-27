"""Portfolio Capital Rationing Optimizer (Sprint C4 — Oracle Capital Planning-style).

Maximiza a criação total de valor (SUM VAL/VPL) de uma carteira de projectos sob uma
restrição rígida de orçamento de capital (CAPEX máximo), filtrando automaticamente
projectos que destroem valor (VAL <= 0) ou violam critérios mínimos de DSCR.

Algoritmo 100% determinístico:
- Para até 22 candidatos elegíveis: busca exacta 0-1 Branch-and-Bound (óptimo global garantido).
- Para > 22 candidatos: heurística determinística por Índice de Rentabilidade (VAL / CAPEX).
"""

from __future__ import annotations

from typing import Any


def optimize_portfolio_capital_rationing(
    projects: list[dict[str, Any]],
    *,
    budget_limit: float,
    min_dscr: float | None = None,
    currency: str = "USD",
) -> dict[str, Any]:
    """Selecciona a combinação óptima de projectos que maximiza VAL total dentro do orçamento."""
    budget = max(0.0, float(budget_limit or 0.0))
    eligible: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, raw in enumerate(projects or []):
        pid = str(raw.get("id") or f"proj_{idx + 1}")
        name = str(raw.get("name") or pid)[:140]
        capex = float(raw.get("capex") or raw.get("investment_amount") or 0.0)
        vpl = float(raw.get("vpl") if raw.get("vpl") is not None else (raw.get("val") or 0.0))
        dscr_raw = raw.get("dscr_min")
        dscr_val = float(dscr_raw) if dscr_raw is not None else None
        decision = str(raw.get("decision") or "").strip().upper()

        item = {
            "id": pid,
            "name": name,
            "capex": round(capex, 2),
            "vpl": round(vpl, 2),
            "dscr_min": round(dscr_val, 3) if dscr_val is not None else None,
            "profitability_index": round(1.0 + (vpl / capex), 3) if capex > 0 else 0.0,
            "vpl_per_capex": round(vpl / capex, 4) if capex > 0 else 0.0,
        }

        if decision == "NO_GO":
            rejected.append({**item, "reason": "Excluído por parecer VDI = NO_GO"})
        elif capex <= 0:
            rejected.append({**item, "reason": "CAPEX inválido (<= 0)"})
        elif vpl <= 0:
            rejected.append({**item, "reason": "Excluído por VAL/VPL não positivo"})
        elif min_dscr is not None and dscr_val is not None and dscr_val < min_dscr:
            rejected.append({**item, "reason": f"DSCR mínimo ({dscr_val:.2f}x) abaixo do corte ({min_dscr:.2f}x)"})
        elif capex > budget:
            rejected.append({**item, "reason": "CAPEX individual excede o orçamento total disponível"})
        else:
            eligible.append(item)

    # Ordenar por eficiência de capital (VAL / CAPEX desc)
    eligible.sort(key=lambda x: (x["vpl_per_capex"], x["vpl"]), reverse=True)

    selected_indices: list[int] = []
    if len(eligible) <= 22:
        method = "EXACT_01_BRANCH_AND_BOUND"
        best_vpl = -1.0
        best_pick: list[int] = []
        n = len(eligible)

        def _upper_bound(pos: int, rem_budget: float, cur_vpl: float) -> float:
            ub = cur_vpl
            rem = rem_budget
            for j in range(pos, n):
                c = eligible[j]["capex"]
                v = eligible[j]["vpl"]
                if c <= rem:
                    ub += v
                    rem -= c
                else:
                    ub += v * (rem / c) if c > 0 else 0.0
                    break
            return ub

        def _dfs(pos: int, rem_budget: float, cur_vpl: float, chosen: list[int]) -> None:
            nonlocal best_vpl, best_pick
            if cur_vpl > best_vpl + 1e-6:
                best_vpl = cur_vpl
                best_pick = list(chosen)
            if pos >= n:
                return
            if _upper_bound(pos, rem_budget, cur_vpl) <= best_vpl + 1e-6:
                return
            c = eligible[pos]["capex"]
            v = eligible[pos]["vpl"]
            if c <= rem_budget + 1e-6:
                chosen.append(pos)
                _dfs(pos + 1, rem_budget - c, cur_vpl + v, chosen)
                chosen.pop()
            _dfs(pos + 1, rem_budget, cur_vpl, chosen)

        _dfs(0, budget, 0.0, [])
        selected_indices = best_pick
    else:
        method = "PI_GREEDY_RANKING"
        rem = budget
        for i, it in enumerate(eligible):
            if it["capex"] <= rem + 1e-6:
                selected_indices.append(i)
                rem -= it["capex"]

    selected_set = set(selected_indices)
    selected = [eligible[i] for i in selected_indices]
    deferred = [
        {**eligible[i], "reason": "Adiado por restrição de orçamento (combinação óptima maximiza VAL global)"}
        for i in range(len(eligible))
        if i not in selected_set
    ] + rejected

    total_capex = round(sum(s["capex"] for s in selected), 2)
    total_vpl = round(sum(s["vpl"] for s in selected), 2)
    util_pct = round((total_capex / budget) * 100.0, 2) if budget > 0 else 0.0
    port_pi = round(1.0 + (total_vpl / total_capex), 3) if total_capex > 0 else 0.0

    return {
        "currency": currency,
        "budget_limit": round(budget, 2),
        "method_used": method,
        "total_candidates": len(projects or []),
        "selected_count": len(selected),
        "deferred_count": len(deferred),
        "total_capex_allocated": total_capex,
        "unallocated_budget": round(max(0.0, budget - total_capex), 2),
        "budget_utilization_pct": util_pct,
        "total_portfolio_vpl": total_vpl,
        "portfolio_profitability_index": port_pi,
        "selected_projects": selected,
        "deferred_projects": deferred,
    }
