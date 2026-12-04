"""Motor do Plano de Implementação de Projectos (PIP): WBS, Matriz RACI e Caminho Crítico CPM/PERT.

Alinhado ao UNIDO IPPA (Módulo 1 & Módulo 3: Project Implementation Plan — Conceptual vs Detailed PIP).
Opera directamente sobre as entidades existentes KanbanTask e TaskDependency (zero duplicação).
"""

from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Any


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def compute_pert_metrics(
    *,
    duration_days: float = 14.0,
    optimistic_days: float | None = None,
    most_likely_days: float | None = None,
    pessimistic_days: float | None = None,
) -> tuple[float, float, float, bool]:
    """Calcula (Te, desvio_padrao, variancia, is_pert) pelas equações clássicas PERT."""
    if (
        optimistic_days is not None
        and most_likely_days is not None
        and pessimistic_days is not None
    ):
        o = max(0.5, float(optimistic_days))
        m = max(o, float(most_likely_days))
        p = max(m, float(pessimistic_days))
        te = (o + 4.0 * m + p) / 6.0
        sigma = (p - o) / 6.0
        return round(te, 2), round(sigma, 2), round(sigma * sigma, 4), True
    base = max(1.0, float(duration_days or 14.0))
    return round(base, 2), 0.0, 0.0, False


def compute_pip_cpm_schedule(
    tasks: list[Any],
    dependencies: list[Any],
    *,
    language: str = "pt",
) -> dict[str, Any]:
    """Executa Forward Pass, Backward Pass, Folgas (Float) e Caminho Crítico CPM/PERT."""
    is_en = (language or "pt").strip().lower().startswith("en")
    if not tasks:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "progress_pct": 0.0,
            "project_duration_days": 0.0,
            "project_duration_months": 0.0,
            "critical_path_std_dev_days": 0.0,
            "p90_duration_days": 0.0,
            "peak_parallel_tasks": 0,
            "pip_maturity": "conceptual_pip",
            "pip_maturity_label": "Conceptual PIP (Sem WBS)" if not is_en else "Conceptual PIP (Empty WBS)",
            "critical_path_task_ids": [],
            "critical_path_titles": [],
            "items": [],
            "raci_matrix": [],
        }

    nodes: dict[str, dict[str, Any]] = {}
    order_keys: list[str] = []
    for idx, t in enumerate(tasks):
        tid = str(t.id)
        te, sigma, var, is_pert = compute_pert_metrics(
            duration_days=_f(getattr(t, "duration_days", 14.0), 14.0),
            optimistic_days=_f(getattr(t, "optimistic_days", None)) if getattr(t, "optimistic_days", None) is not None else None,
            most_likely_days=_f(getattr(t, "most_likely_days", None)) if getattr(t, "most_likely_days", None) is not None else None,
            pessimistic_days=_f(getattr(t, "pessimistic_days", None)) if getattr(t, "pessimistic_days", None) is not None else None,
        )
        wbs = getattr(t, "wbs_code", None) or f"WBS.{idx + 1}"
        status_val = t.status.value if hasattr(t.status, "value") else str(t.status)
        nodes[tid] = {
            "id": tid,
            "wbs_code": wbs,
            "title": t.title,
            "status": status_val,
            "phase_gate": getattr(t, "phase_gate", None) or "execution",
            "budget_allocation": round(_f(getattr(t, "budget_allocation", 0.0), 0.0), 2),
            "expected_days": te,
            "std_dev_days": sigma,
            "variance_days": var,
            "is_pert": is_pert,
            "optimistic_days": getattr(t, "optimistic_days", None),
            "most_likely_days": getattr(t, "most_likely_days", None),
            "pessimistic_days": getattr(t, "pessimistic_days", None),
            "raci_responsible": getattr(t, "raci_responsible", None),
            "raci_accountable": getattr(t, "raci_accountable", None),
            "raci_consulted": getattr(t, "raci_consulted", None),
            "raci_informed": getattr(t, "raci_informed", None),
            "predecessors": [],
            "successors": [],
            "early_start": 0.0,
            "early_finish": te,
            "late_start": 0.0,
            "late_finish": te,
            "slack_days": 0.0,
            "is_critical": False,
        }
        order_keys.append(tid)

    in_degree: dict[str, int] = {tid: 0 for tid in order_keys}
    for dep in dependencies:
        pred = str(dep.predecessor_task_id)
        succ = str(dep.successor_task_id)
        if pred in nodes and succ in nodes and pred != succ:
            if succ not in nodes[pred]["successors"]:
                nodes[pred]["successors"].append(succ)
                nodes[succ]["predecessors"].append(pred)
                in_degree[succ] += 1

    # Topological Order (Kahn)
    queue: deque[str] = deque(tid for tid in order_keys if in_degree[tid] == 0)
    topo: list[str] = []
    while queue:
        u = queue.popleft()
        topo.append(u)
        for v in nodes[u]["successors"]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                queue.append(v)

    if len(topo) < len(order_keys):
        # Fallback defensivo caso exista alguma aresta inconsistente
        seen = set(topo)
        topo.extend(tid for tid in order_keys if tid not in seen)

    # Forward Pass
    for u in topo:
        preds = nodes[u]["predecessors"]
        es = max((nodes[p]["early_finish"] for p in preds), default=0.0)
        ef = es + nodes[u]["expected_days"]
        nodes[u]["early_start"] = round(es, 2)
        nodes[u]["early_finish"] = round(ef, 2)

    project_duration = max((n["early_finish"] for n in nodes.values()), default=0.0)

    # Backward Pass
    for u in reversed(topo):
        succs = nodes[u]["successors"]
        lf = min((nodes[s]["late_start"] for s in succs), default=project_duration)
        ls = lf - nodes[u]["expected_days"]
        slack = ls - nodes[u]["early_start"]
        nodes[u]["late_finish"] = round(lf, 2)
        nodes[u]["late_start"] = round(ls, 2)
        nodes[u]["slack_days"] = round(max(0.0, slack), 2)
        nodes[u]["is_critical"] = abs(slack) < 0.05

    critical_items = [nodes[u] for u in topo if nodes[u]["is_critical"]]
    critical_var = sum(n["variance_days"] for n in critical_items)
    critical_sigma = round(math.sqrt(critical_var), 2) if critical_var > 0 else 0.0
    p90_days = round(project_duration + 1.2816 * critical_sigma, 2)

    # Resource Smoothing: máximo de tarefas em paralelo por dia discreto
    horizon_int = max(1, int(math.ceil(project_duration)))
    day_loads: dict[int, int] = defaultdict(int)
    for n in nodes.values():
        start_d = int(math.floor(n["early_start"]))
        end_d = max(start_d + 1, int(math.ceil(n["early_finish"])))
        for d in range(start_d, min(horizon_int + 1, end_d)):
            day_loads[d] += 1
    peak_parallel = max(day_loads.values(), default=0)

    completed_count = sum(1 for n in nodes.values() if n["status"] == "done")
    progress_pct = round((completed_count / len(nodes)) * 100.0, 1)

    has_raci = any(n["raci_responsible"] or n["raci_accountable"] for n in nodes.values())
    has_pert = any(n["is_pert"] for n in nodes.values())
    has_deps = any(len(n["predecessors"]) > 0 for n in nodes.values())
    if has_raci and has_pert and has_deps and len(nodes) >= 4:
        pip_maturity = "detailed_pip"
        pip_label = "Detailed PIP (UNIDO Ready)" if is_en else "Detailed PIP (WBS + CPM/PERT + RACI Completo)"
    else:
        pip_maturity = "conceptual_pip"
        pip_label = "Conceptual PIP (Needs PERT/RACI)" if is_en else "Conceptual PIP (Em Estruturação)"

    ordered_items = [nodes[u] for u in sorted(topo, key=lambda k: (nodes[k]["early_start"], nodes[k]["wbs_code"]))]
    raci_matrix = [
        {
            "task_id": item["id"],
            "wbs_code": item["wbs_code"],
            "title": item["title"],
            "responsible": item["raci_responsible"] or "—",
            "accountable": item["raci_accountable"] or "—",
            "consulted": item["raci_consulted"] or "—",
            "informed": item["raci_informed"] or "—",
            "is_critical": item["is_critical"],
        }
        for item in ordered_items
    ]

    return {
        "total_tasks": len(nodes),
        "completed_tasks": completed_count,
        "progress_pct": progress_pct,
        "project_duration_days": round(project_duration, 1),
        "project_duration_months": round(project_duration / 30.0, 1),
        "critical_path_std_dev_days": critical_sigma,
        "p90_duration_days": p90_days,
        "peak_parallel_tasks": peak_parallel,
        "total_pip_budget": round(sum(n["budget_allocation"] for n in nodes.values()), 2),
        "pip_maturity": pip_maturity,
        "pip_maturity_label": pip_label,
        "critical_path_task_ids": [c["id"] for c in critical_items],
        "critical_path_titles": [c["title"] for c in critical_items],
        "items": ordered_items,
        "raci_matrix": raci_matrix,
    }


def build_default_pip_wbs_template(
    *,
    total_investment: float = 0.0,
    language: str = "pt",
) -> tuple[list[dict[str, Any]], list[tuple[int, int]]]:
    """Devolve 8 pacotes WBS UNIDO IPPA com PERT (O/M/P), RACI e arestas DAG."""
    is_en = (language or "pt").strip().lower().startswith("en")
    inv = max(0.0, float(total_investment or 0.0))

    packages = [
        {
            "wbs_code": "1.1",
            "title": "Licensing, Legal & ESIA/EIA Permits" if is_en else "Licenciamento Legal, Fundiário & AIA/ESG",
            "description": "Statutory licenses, land titles and IFC PS1–PS8 environmental clearance.",
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 52.0,
            "phase_gate": "conceptual_pip",
            "budget_allocation": round(inv * 0.03, 2),
            "raci_responsible": "Director Jurídico / Ambiental",
            "raci_accountable": "Promotor / CEO",
            "raci_consulted": "Regulador Sectorial / AIPEX",
            "raci_informed": "Financiador / Banco",
        },
        {
            "wbs_code": "1.2",
            "title": "Detailed Engineering & Detailed PIP" if is_en else "Engenharia de Detalhe & Detailed PIP",
            "description": "Basic/detailed engineering drawings, BoQ and EPC tender documents.",
            "optimistic_days": 25.0,
            "most_likely_days": 40.0,
            "pessimistic_days": 65.0,
            "phase_gate": "detailed_pip",
            "budget_allocation": round(inv * 0.04, 2),
            "raci_responsible": "Engenheiro-Chefe",
            "raci_accountable": "Director Técnico",
            "raci_consulted": "Consultor Independente",
            "raci_informed": "Promotor / CEO",
        },
        {
            "wbs_code": "2.1",
            "title": "Financial Close & Debt Escrow" if is_en else "Fecho Financeiro, Term Sheet & Escrow/DSRA",
            "description": "Binding facility agreements, equity injection and DSRA funding.",
            "optimistic_days": 30.0,
            "most_likely_days": 45.0,
            "pessimistic_days": 75.0,
            "phase_gate": "detailed_pip",
            "budget_allocation": round(inv * 0.02, 2),
            "raci_responsible": "CFO / Consultor Financeiro",
            "raci_accountable": "Promotor / CEO",
            "raci_consulted": "Banco / DFI (BAI/BFA/BDA/AfDB)",
            "raci_informed": "Conselho de Administração",
        },
        {
            "wbs_code": "2.2",
            "title": "Civil Works & Site Utilities" if is_en else "Obras Civis, Terraplanagem & Infraestrutura",
            "description": "Site preparation, foundations, industrial warehouse and utility hookups.",
            "optimistic_days": 45.0,
            "most_likely_days": 65.0,
            "pessimistic_days": 100.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.34, 2),
            "raci_responsible": "Empreiteiro EPC Civil",
            "raci_accountable": "Director Técnico",
            "raci_consulted": "Fiscalização de Obra",
            "raci_informed": "Financiador / Banco",
        },
        {
            "wbs_code": "2.3",
            "title": "Equipment Procurement & Importation" if is_en else "Procurement & Importação de Equipamentos",
            "description": "Machinery OEM contracting, letters of credit, freight and customs.",
            "optimistic_days": 40.0,
            "most_likely_days": 60.0,
            "pessimistic_days": 95.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.42, 2),
            "raci_responsible": "Gestor Procurement / Logística",
            "raci_accountable": "CFO / Director Operações",
            "raci_consulted": "Fornecedor OEM & Despachante",
            "raci_informed": "Banco / Seguradora",
        },
        {
            "wbs_code": "2.4",
            "title": "Installation & Electromechanical Assembly" if is_en else "Montagem Electromecânica & Utilidades",
            "description": "Machinery installation, transformers, solar/power backup and automation.",
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 50.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.10, 2),
            "raci_responsible": "Equipa Engenharia OEM",
            "raci_accountable": "Director Técnico",
            "raci_consulted": "Engenheiro Segurança HSE",
            "raci_informed": "Promotor / CEO",
        },
        {
            "wbs_code": "3.1",
            "title": "Staff Recruitment & Technical Training" if is_en else "Recrutamento, Formação & SOPs Operacionais",
            "description": "Hiring plant operators, safety protocols and ERP/SOP onboarding.",
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 45.0,
            "phase_gate": "commissioning",
            "budget_allocation": round(inv * 0.02, 2),
            "raci_responsible": "Director Recursos Humanos",
            "raci_accountable": "Director Operações",
            "raci_consulted": "Equipa Técnica OEM",
            "raci_informed": "Promotor / CEO",
        },
        {
            "wbs_code": "3.2",
            "title": "Commissioning & Commercial Start-Up (COD)" if is_en else "Comissionamento, Testes & Arranque Comercial (COD)",
            "description": "Performance tests, trial production batches and commercial operation date.",
            "optimistic_days": 14.0,
            "most_likely_days": 21.0,
            "pessimistic_days": 35.0,
            "phase_gate": "commissioning",
            "budget_allocation": round(inv * 0.03, 2),
            "raci_responsible": "Director Operações",
            "raci_accountable": "Promotor / CEO",
            "raci_consulted": "Auditor Independente / DFI",
            "raci_informed": "Comité de Crédito & Clientes",
        },
    ]
    for pkg in packages:
        te, _, _, _ = compute_pert_metrics(
            optimistic_days=pkg["optimistic_days"],
            most_likely_days=pkg["most_likely_days"],
            pessimistic_days=pkg["pessimistic_days"],
        )
        pkg["duration_days"] = te

    # Arestas (predecessor_index, successor_index)
    edges = [
        (0, 1),  # 1.1 Licenciamento -> 1.2 Engenharia
        (0, 2),  # 1.1 Licenciamento -> 2.1 Fecho Financeiro
        (1, 3),  # 1.2 Engenharia -> 2.2 Obras Civis
        (2, 3),  # 2.1 Fecho Financeiro -> 2.2 Obras Civis
        (2, 4),  # 2.1 Fecho Financeiro -> 2.3 Procurement
        (3, 5),  # 2.2 Obras Civis -> 2.4 Montagem
        (4, 5),  # 2.3 Procurement -> 2.4 Montagem
        (3, 6),  # 2.2 Obras Civis -> 3.1 Recrutamento/Formação
        (5, 7),  # 2.4 Montagem -> 3.2 Comissionamento
        (6, 7),  # 3.1 Formação -> 3.2 Comissionamento
    ]
    return packages, edges
