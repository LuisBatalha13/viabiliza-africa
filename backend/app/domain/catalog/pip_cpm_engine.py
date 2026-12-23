"""Motor do Plano de Implementação de Projectos (PIP): WBS, Matriz RACI e Caminho Crítico CPM/PERT.

Alinhado ao UNIDO IPPA (Módulo 1 & Módulo 3: Project Implementation Plan — Conceptual vs Detailed PIP).
Opera directamente sobre as entidades existentes KanbanTask e TaskDependency (zero duplicação).
"""

from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue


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
    lang = normalize_report_lang(language)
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
            "pip_maturity_label": trilingue(lang, "Conceptual PIP (Sem WBS)", "Conceptual PIP (Empty WBS)", "PIP Conceptuel (WBS Vide)"),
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

    # Delegar forward/backward pass determinístico ao SSoT project_finance_math.critical_path_method
    from app.domain.financial.project_finance_math import critical_path_method

    cpm_payload = [
        {
            "id": tid,
            "duration": nodes[tid]["expected_days"],
            "depends_on": nodes[tid]["predecessors"],
        }
        for tid in order_keys
    ]
    try:
        cpm_res = critical_path_method(cpm_payload)
        project_duration = float(cpm_res["project_duration"])
        topo = list(cpm_res["tasks"].keys())
        for tid, info in cpm_res["tasks"].items():
            nodes[tid]["early_start"] = round(float(info["es"]), 2)
            nodes[tid]["early_finish"] = round(float(info["ef"]), 2)
            nodes[tid]["late_start"] = round(float(info["ls"]), 2)
            nodes[tid]["late_finish"] = round(float(info["lf"]), 2)
            slack = float(info["total_float"])
            nodes[tid]["slack_days"] = round(max(0.0, slack), 2)
            nodes[tid]["is_critical"] = abs(slack) < 0.05
    except ValueError:
        # Fallback defensivo caso exista ciclo em dados legados
        queue: deque[str] = deque(tid for tid in order_keys if in_degree[tid] == 0)
        topo = []
        while queue:
            u = queue.popleft()
            topo.append(u)
            for v in nodes[u]["successors"]:
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    queue.append(v)
        if len(topo) < len(order_keys):
            seen = set(topo)
            topo.extend(tid for tid in order_keys if tid not in seen)
        for u in topo:
            preds = nodes[u]["predecessors"]
            es = max((nodes[p]["early_finish"] for p in preds), default=0.0)
            ef = es + nodes[u]["expected_days"]
            nodes[u]["early_start"] = round(es, 2)
            nodes[u]["early_finish"] = round(ef, 2)
        project_duration = max((n["early_finish"] for n in nodes.values()), default=0.0)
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
        pip_label = trilingue(
            lang,
            "Detailed PIP (WBS + CPM/PERT + RACI Completo)",
            "Detailed PIP (UNIDO Ready)",
            "PIP Détaillé (WBS + CPM/PERT + RACI Complet)",
        )
    else:
        pip_maturity = "conceptual_pip"
        pip_label = trilingue(
            lang,
            "Conceptual PIP (Em Estruturação)",
            "Conceptual PIP (Needs PERT/RACI)",
            "PIP Conceptuel (Nécessite PERT/RACI)",
        )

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
    lang = normalize_report_lang(language)
    inv = max(0.0, float(total_investment or 0.0))

    def _t(pt: str, en: str, fr: str) -> str:
        return trilingue(lang, pt, en, fr)

    packages = [
        {
            "wbs_code": "1.1",
            "title": _t(
                "Licenciamento Legal, Fundiário & AIA/ESG",
                "Licensing, Legal & ESIA/EIA Permits",
                "Licences Légales, Foncier & EIES/ESG",
            ),
            "description": _t(
                "Licenças estatutárias, títulos fundiários e aprovação ambiental IFC PS1–PS8.",
                "Statutory licenses, land titles and IFC PS1–PS8 environmental clearance.",
                "Licences réglementaires, titres fonciers et autorisation environnementale SFI PS1–PS8.",
            ),
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 52.0,
            "phase_gate": "conceptual_pip",
            "budget_allocation": round(inv * 0.03, 2),
            "raci_responsible": _t("Director Jurídico / Ambiental", "Legal / Environmental Director", "Directeur Juridique / Environnemental"),
            "raci_accountable": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
            "raci_consulted": _t("Regulador Sectorial / AIPEX", "Sector Regulator / Investment Agency", "Régulateur Sectoriel / Agence d'Investissement"),
            "raci_informed": _t("Financiador / Banco", "Lender / Bank", "Bailleur / Banque"),
        },
        {
            "wbs_code": "1.2",
            "title": _t(
                "Engenharia de Detalhe & Detailed PIP",
                "Detailed Engineering & Detailed PIP",
                "Ingénierie Détaillée & PIP Détaillé",
            ),
            "description": _t(
                "Projectos de engenharia básica/detalhe, mapa de quantidades (BoQ) e caderno de encargos EPC.",
                "Basic/detailed engineering drawings, BoQ and EPC tender documents.",
                "Plans d'ingénierie de base/détaillée, bordereau de quantités (BoQ) et dossier d'appel d'offres EPC.",
            ),
            "optimistic_days": 25.0,
            "most_likely_days": 40.0,
            "pessimistic_days": 65.0,
            "phase_gate": "detailed_pip",
            "budget_allocation": round(inv * 0.04, 2),
            "raci_responsible": _t("Engenheiro-Chefe", "Chief Engineer", "Ingénieur en Chef"),
            "raci_accountable": _t("Director Técnico", "Technical Director", "Directeur Technique"),
            "raci_consulted": _t("Consultor Independente", "Independent Advisor", "Consultant Indépendant"),
            "raci_informed": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
        },
        {
            "wbs_code": "2.1",
            "title": _t(
                "Fecho Financeiro, Term Sheet & Escrow/DSRA",
                "Financial Close & Debt Escrow",
                "Clôture Financière, Term Sheet & Escrow/DSRA",
            ),
            "description": _t(
                "Contratos de financiamento vinculativos, aporte de capital próprio e conta reserva DSRA.",
                "Binding facility agreements, equity injection and DSRA funding.",
                "Contrats de financement fermes, injection de fonds propres et provisionnement DSRA.",
            ),
            "optimistic_days": 30.0,
            "most_likely_days": 45.0,
            "pessimistic_days": 75.0,
            "phase_gate": "detailed_pip",
            "budget_allocation": round(inv * 0.02, 2),
            "raci_responsible": _t("CFO / Consultor Financeiro", "CFO / Financial Advisor", "Directeur Financier / Conseiller"),
            "raci_accountable": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
            "raci_consulted": _t("Banco / DFI (BAI/BFA/BDA/AfDB)", "Bank / DFI (Commercial / AfDB)", "Banque / IFD (Banque Commerciale / BAD)"),
            "raci_informed": _t("Conselho de Administração", "Board of Directors", "Conseil d'Administration"),
        },
        {
            "wbs_code": "2.2",
            "title": _t(
                "Obras Civis, Terraplanagem & Infraestrutura",
                "Civil Works & Site Utilities",
                "Génie Civil, Terrassement & VRD",
            ),
            "description": _t(
                "Preparação do terreno, fundações, nave industrial e ligação às redes de utilidades.",
                "Site preparation, foundations, industrial warehouse and utility hookups.",
                "Préparation du terrain, fondations, hangar industriel et raccordements aux réseaux.",
            ),
            "optimistic_days": 45.0,
            "most_likely_days": 65.0,
            "pessimistic_days": 100.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.34, 2),
            "raci_responsible": _t("Empreiteiro EPC Civil", "Civil EPC Contractor", "Entreprise EPC Génie Civil"),
            "raci_accountable": _t("Director Técnico", "Technical Director", "Directeur Technique"),
            "raci_consulted": _t("Fiscalização de Obra", "Owner's Engineer / Supervision", "Maîtrise d'Œuvre / Contrôle"),
            "raci_informed": _t("Financiador / Banco", "Lender / Bank", "Bailleur / Banque"),
        },
        {
            "wbs_code": "2.3",
            "title": _t(
                "Procurement & Importação de Equipamentos",
                "Equipment Procurement & Importation",
                "Achats & Importation des Équipements",
            ),
            "description": _t(
                "Contratação OEM de maquinaria, cartas de crédito, frete marítimo e desalfandegamento.",
                "Machinery OEM contracting, letters of credit, freight and customs.",
                "Contrats OEM d'équipements, crédits documentaires, fret et dédouanement.",
            ),
            "optimistic_days": 40.0,
            "most_likely_days": 60.0,
            "pessimistic_days": 95.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.42, 2),
            "raci_responsible": _t("Gestor Procurement / Logística", "Procurement / Logistics Manager", "Responsable Achats / Logistique"),
            "raci_accountable": _t("CFO / Director Operações", "CFO / COO", "DAF / Directeur des Opérations"),
            "raci_consulted": _t("Fornecedor OEM & Despachante", "OEM Supplier & Customs Broker", "Fournisseur OEM & Transitaire"),
            "raci_informed": _t("Banco / Seguradora", "Bank / Insurer", "Banque / Assureur"),
        },
        {
            "wbs_code": "2.4",
            "title": _t(
                "Montagem Electromecânica & Utilidades",
                "Installation & Electromechanical Assembly",
                "Montage Électromécanique & Utilités",
            ),
            "description": _t(
                "Instalação de linhas industriais, postos de transformação, solar/energia de reserva e automação.",
                "Machinery installation, transformers, solar/power backup and automation.",
                "Installation des équipements, transformateurs, énergie solaire/secours et automatisation.",
            ),
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 50.0,
            "phase_gate": "execution",
            "budget_allocation": round(inv * 0.10, 2),
            "raci_responsible": _t("Equipa Engenharia OEM", "OEM Engineering Team", "Équipe Ingénierie OEM"),
            "raci_accountable": _t("Director Técnico", "Technical Director", "Directeur Technique"),
            "raci_consulted": _t("Engenheiro Segurança HSE", "HSE Safety Engineer", "Ingénieur Sécurité HSE"),
            "raci_informed": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
        },
        {
            "wbs_code": "3.1",
            "title": _t(
                "Recrutamento, Formação & SOPs Operacionais",
                "Staff Recruitment & Technical Training",
                "Recrutement, Formation & Procédures SOP",
            ),
            "description": _t(
                "Contratação de operadores, protocolos de segurança HSE e formação ERP/SOP.",
                "Hiring plant operators, safety protocols and ERP/SOP onboarding.",
                "Recrutement des opérateurs, protocoles HSE et prise en main ERP/SOP.",
            ),
            "optimistic_days": 20.0,
            "most_likely_days": 30.0,
            "pessimistic_days": 45.0,
            "phase_gate": "commissioning",
            "budget_allocation": round(inv * 0.02, 2),
            "raci_responsible": _t("Director Recursos Humanos", "HR Director", "Directeur des Ressources Humaines"),
            "raci_accountable": _t("Director Operações", "Operations Director (COO)", "Directeur des Opérations"),
            "raci_consulted": _t("Equipa Técnica OEM", "OEM Technical Team", "Équipe Technique OEM"),
            "raci_informed": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
        },
        {
            "wbs_code": "3.2",
            "title": _t(
                "Comissionamento, Testes & Arranque Comercial (COD)",
                "Commissioning & Commercial Start-Up (COD)",
                "Mise en Service, Tests & Démarrage Commercial (COD)",
            ),
            "description": _t(
                "Testes de desempenho, lotes-piloto de produção e data de entrada em operação comercial.",
                "Performance tests, trial production batches and commercial operation date.",
                "Tests de performance, lots pilotes et date de mise en exploitation commerciale.",
            ),
            "optimistic_days": 14.0,
            "most_likely_days": 21.0,
            "pessimistic_days": 35.0,
            "phase_gate": "commissioning",
            "budget_allocation": round(inv * 0.03, 2),
            "raci_responsible": _t("Director Operações", "Operations Director", "Directeur des Opérations"),
            "raci_accountable": _t("Promotor / CEO", "Sponsor / CEO", "Promoteur / PDG"),
            "raci_consulted": _t("Auditor Independente / DFI", "Independent Engineer / DFI", "Auditeur Indépendant / IFD"),
            "raci_informed": _t("Comité de Crédito & Clientes", "Credit Committee & Off-takers", "Comité de Crédit & Clients"),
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
