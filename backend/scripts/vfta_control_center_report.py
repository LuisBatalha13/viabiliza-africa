"""Colector automático JSON dos 8 pilares do VFTA Control Center (Sprint 17).

Recolhe evidências objectivas locais (sem segredos, sem pontuações fabricadas).
Uso:
    python scripts/vfta_control_center_report.py
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.domain.financial.formula_registry import list_formula_specs  # noqa: E402
from app.domain.financial.market_analytics import build_ivab_methodology_spec  # noqa: E402


def _git_info() -> dict[str, str]:
    try:
        sha = subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
        branch = subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
        dirty = bool(subprocess.check_output(["git", "-C", str(REPO_ROOT), "status", "--porcelain"], text=True).strip())
        return {"head_sha": sha, "branch": branch, "working_tree_dirty": str(dirty).lower()}
    except Exception as exc:
        return {"error": str(exc)}


def collect_vfta_report() -> dict:
    # 1. Financial Validation pillar
    formulas = list_formula_specs()
    by_status: dict[str, int] = {}
    for f in formulas:
        st = f["validation_status"]
        by_status[st] = by_status.get(st, 0) + 1

    # 2. Security pillar (exact pins in requirements.txt)
    req_lines = [
        ln.strip()
        for ln in (BACKEND_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    unpinned_deps = [ln for ln in req_lines if ">=" in ln or "~=" in ln]

    # 3. Database pillar (declarative migrations inventory)
    mig_dir = BACKEND_ROOT / "migrations" / "supabase"
    sql_files = sorted(p.name for p in mig_dir.glob("*.sql")) if mig_dir.exists() else []
    has_072 = "072_vfta_data_quality_and_ivab_governance.sql" in sql_files

    # 4. Data Quality docs pillar
    vfta_docs_dir = REPO_ROOT / "docs" / "vfta"
    vfta_docs = sorted(p.name for p in vfta_docs_dir.glob("*.md")) if vfta_docs_dir.exists() else []

    # 5. Markets pillar
    meth = build_ivab_methodology_spec()

    # 6. Code Quality / CI pillar
    ci_exists = (REPO_ROOT / ".github" / "workflows" / "vfta-ci.yml").exists()

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "schema": "vfta-control-center/v1",
        "pillars": {
            "data_quality": {
                "governance_docs_count": len(vfta_docs),
                "has_dq_policy": "VFTA-DQ-001_DATA_QUALITY_POLICY.md" in vfta_docs,
                "migration_072_present": has_072,
            },
            "financial_validation": {
                "formulas_total": len(formulas),
                "formulas_by_status": by_status,
                "all_validated_or_approved": by_status.get("Suspended", 0) == 0,
            },
            "security": {
                "requirements_total": len(req_lines),
                "unpinned_dependencies_count": len(unpinned_deps),
                "unpinned_dependencies": unpinned_deps,
                "ci_workflow_present": ci_exists,
            },
            "code_quality": {
                "backend_tests_count": len(list((BACKEND_ROOT / "tests").glob("test_*.py"))),
                "frontend_proxy_test_present": (REPO_ROOT / "frontend" / "tests" / "proxy-auth.test.mjs").exists(),
            },
            "database": {
                "sql_migrations_count": len(sql_files),
                "latest_migration": sql_files[-1] if sql_files else None,
            },
            "markets": {
                "ivab_methodology_version": meth.get("version"),
                "ivab_document_code": meth.get("document_code"),
                "ivab_base_value": meth.get("base_value"),
            },
            "operations": {
                "status": "local_evidence_only",
                "note": "Métricas live de latência/5xx exigem telemetria Render/Vercel.",
            },
            "releases": _git_info(),
        },
    }


if __name__ == "__main__":
    print(json.dumps(collect_vfta_report(), indent=2, ensure_ascii=False))
