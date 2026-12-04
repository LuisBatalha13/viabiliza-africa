"""Casos de uso do módulo ViabilizA+ Model Validation Lab."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import (
    AuthorizationError,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.repositories.analysis_repository import IFinancialAssumptionsRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.services.validation_lab_engine import (
    SOFTWARE_VALIDATION_MATRIX,
    build_reproducible_validation_bundle,
    derive_section_scores,
    execute_validation_comparison,
    parse_external_results_csv,
    resolve_tests_for_scope,
    resolve_validation_tier_and_validators,
)
from app.infrastructure.excel.validation_excel_exporter import generate_validation_audit_workbook
from app.infrastructure.pdf.validation_report_pdf import (
    _derive_module_scores,
    generate_validation_report_pdf,
)
from app.infrastructure.supabase.validation_lab_repository import SupabaseValidationLabRepository


def _get_authorized_run(
    repo: SupabaseValidationLabRepository,
    validation_id: UUID,
    user: User,
) -> dict[str, Any]:
    run = repo.get_run(validation_id)
    if not run:
        raise EntityNotFoundError("ValidationRun", str(validation_id))
    if user.role != UserRole.ADMIN and str(run.get("owner_id")) != str(user.id):
        raise AuthorizationError("Sem permissão para aceder a este relatório de validação.")
    if "module_scores" not in run:
        run["module_scores"] = _derive_module_scores(run)
    if "section_scores" not in run:
        run["section_scores"] = derive_section_scores(run["module_scores"])
    snap = run.get("input_snapshot") or {}
    tier, validators = resolve_validation_tier_and_validators(
        snap.get("external_validators") or [],
        reference_engine=str(run.get("reference_engine") or "clean_room_python"),
    )
    run.setdefault("certification_tier", snap.get("certification_tier") or tier)
    run.setdefault("validated_against", validators)
    run.setdefault("software_matrix", SOFTWARE_VALIDATION_MATRIX)
    return run


class RunValidationLabUseCase:
    """Executa a comparação ViabilizA+ Engine vs Clean-Room Reference Model e persiste na BD."""

    def __init__(
        self,
        repo: SupabaseValidationLabRepository,
        *,
        mandate_repo: IIpoMandateRepository | None = None,
        project_repo: IProjectRepository | None = None,
        assumptions_repo: IFinancialAssumptionsRepository | None = None,
    ) -> None:
        self._repo = repo
        self._mandate_repo = mandate_repo
        self._project_repo = project_repo
        self._assumptions_repo = assumptions_repo

    def _hydrate_from_source(
        self,
        *,
        user: User,
        source_type: str,
        source_id: str | None,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any], str | None]:
        merged = dict(payload)
        resolved_source_id = source_id

        if source_type == "ipo_mandate" and source_id and self._mandate_repo is not None:
            mid = UUID(str(source_id))
            m = self._mandate_repo.find_by_id(mid)
            if not m:
                raise EntityNotFoundError("Mandato IPO", str(mid))
            if user.role != UserRole.ADMIN and m.owner_id != user.id:
                raise AuthorizationError("Sem permissão para validar este mandato IPO.")
            hist = (m.historical_financials or [])[-1:]
            last_y = hist[0] if hist else {}
            drv = (m.valuation_inputs or {}).get("drivers") or {}
            merged.setdefault("company_name", m.company_name)
            merged.setdefault("country", m.country)
            merged.setdefault("currency", m.currency)
            merged.setdefault("exchange_code", m.exchange_code)
            merged.setdefault("sector", m.sector)
            merged.setdefault("readiness_checklist", m.readiness_checklist)
            for k in ("revenue", "ebitda", "net_income", "assets", "debt", "cash", "equity"):
                if k not in merged and last_y.get(k) is not None:
                    merged[k] = last_y[k]
            for dk in (
                "projection_years",
                "revenue_growth_pct",
                "ebitda_margin_pct",
                "capex_pct_revenue",
                "nwc_pct_revenue",
                "da_pct_revenue",
                "perpetuity_growth_pct",
                "exit_ev_ebitda",
            ):
                if dk not in merged and drv.get(dk) is not None:
                    merged[dk] = drv[dk]
            if "revenue" not in merged and drv.get("base_revenue") is not None:
                merged["revenue"] = drv["base_revenue"]
            resolved_source_id = str(m.id)

        elif source_type == "project" and source_id and self._project_repo is not None:
            pid = UUID(str(source_id))
            p = self._project_repo.find_by_id(pid)
            if not p:
                raise EntityNotFoundError("Projeto", str(pid))
            if user.role != UserRole.ADMIN and p.owner_id != user.id:
                raise AuthorizationError("Sem permissão para validar este projeto.")
            assump = self._assumptions_repo.find_by_project(pid) if self._assumptions_repo else None
            inv = float(p.investment_amount or 150_000_000)
            merged.setdefault("company_name", p.company_name or p.name)
            merged.setdefault("country", p.country.value)
            merged.setdefault("currency", p.currency.value)
            merged.setdefault("sector", p.sector.value)
            merged.setdefault("projection_years", max(5, min(10, int(p.project_horizon_years or 5))))
            merged.setdefault("initial_investment", round(inv, 2))
            merged.setdefault("assets", round(inv * 1.25, 2))
            merged.setdefault("debt", round(inv * 0.35, 2))
            if p.discount_rate:
                merged.setdefault("discount_rate_pct", float(p.discount_rate))
            if assump:
                rev_y1 = assump.get("year1_revenue") or assump.get("annual_revenue") or assump.get("annual_revenue_year1") or assump.get("revenue")
                if rev_y1 and "revenue" not in merged:
                    merged["revenue"] = rev_y1
                for ak, tk in (
                    ("discount_rate", "discount_rate_pct"),
                    ("debt_ratio", "debt_ratio_pct"),
                    ("interest_rate", "interest_rate_pct"),
                    ("opex_annual", "opex_annual"),
                    ("revenue_growth_rate", "revenue_growth_pct"),
                    ("tax_rate", "tax_rate_pct"),
                ):
                    if assump.get(ak) is not None and tk not in merged:
                        merged[tk] = assump[ak]
            merged.setdefault("revenue", round(inv * 0.90, 2))
            resolved_source_id = str(p.id)

        return merged, resolved_source_id

    def execute(self, *, user: User, payload: dict[str, Any]) -> dict[str, Any]:
        source_type = str(payload.get("source_type") or "manual").strip().lower()
        source_id = payload.get("source_id") or payload.get("mandate_id") or payload.get("project_id")
        if payload.get("mandate_id") and source_type == "manual":
            source_type = "ipo_mandate"
        elif payload.get("project_id") and source_type == "manual":
            source_type = "project"

        tests = payload.get("tests")
        if tests is not None and not isinstance(tests, list):
            raise ValidationError("O campo 'tests' deve ser uma lista de módulos.")
        lab_scope = str(payload.get("lab_scope") or "CONSOLIDATED").strip().upper()
        ref_engine = str(payload.get("reference_engine") or "clean_room_python").strip()

        raw_inputs = dict(payload.get("inputs") or payload)
        try:
            merged_inputs, resolved_source_id = self._hydrate_from_source(
                user=user,
                source_type=source_type,
                source_id=str(source_id) if source_id else None,
                payload=raw_inputs,
            )
        except ValueError as exc:
            raise ValidationError(f"Identificador inválido: {exc}") from exc

        result = execute_validation_comparison(
            merged_inputs,
            tests=tests,
            lab_scope=lab_scope,
            reference_engine_name=ref_engine,
        )
        resolved_tests = resolve_tests_for_scope(lab_scope, tests)

        saved = self._repo.save_run(
            {
                "owner_id": user.id,
                "company_name": result["company_name"],
                "source_type": source_type,
                "source_id": resolved_source_id,
                "model_types": resolved_tests,
                "reference_engine": result["reference_engine"],
                "input_snapshot": result["input_snapshot"],
                "viabiliza_result": result["viabiliza_result"],
                "reference_result": result["reference_result"],
                "external_result": result["external_result"],
                "overall_accuracy": result["overall_accuracy"],
                "certification_status": result["certification_status"],
                "grade_label": result["grade_label"],
            },
            result["details"],
        )
        saved["section_scores"] = result["section_scores"]
        saved["module_scores"] = result["module_scores"]
        saved["lab_scope"] = result["lab_scope"]
        saved["certification_tier"] = result["certification_tier"]
        saved["validated_against"] = result["validated_against"]
        saved["software_matrix"] = result["software_matrix"]
        saved["wacc_pct"] = result["wacc_pct"]
        saved["tax_rate_pct"] = result["tax_rate_pct"]
        return saved


class ListValidationRunsUseCase:
    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(self, *, user: User, limit: int = 30) -> list[dict[str, Any]]:
        safe_limit = max(1, min(100, int(limit)))
        return self._repo.list_runs(owner_id=user.id, limit=safe_limit)


class GetValidationRunUseCase:
    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(self, *, user: User, validation_id: UUID) -> dict[str, Any]:
        return _get_authorized_run(self._repo, validation_id, user)


class ReconcileExternalValidationCsvUseCase:
    """Validação Tripla: importa results_stata.csv / results_r.csv e recalcula desvios."""

    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(
        self,
        *,
        user: User,
        validation_id: UUID,
        csv_bytes: bytes,
        external_source: str = "stata_csv",
    ) -> dict[str, Any]:
        run = _get_authorized_run(self._repo, validation_id, user)
        ext_metrics = parse_external_results_csv(csv_bytes)
        if not ext_metrics:
            raise ValidationError(
                "Ficheiro CSV externo sem métricas válidas (esperado cabeçalho 'metric,value')."
            )

        prior_ext = list((run.get("input_snapshot") or {}).get("external_validators") or [])
        recomputed = execute_validation_comparison(
            run.get("input_snapshot") or {},
            tests=run.get("model_types") or ["DCF", "MULTIPLES", "NAV", "VENTURE_CAPITAL", "NPV", "IRR", "MIRR", "PI", "DSCR", "PAYBACK", "MONTE_CARLO"],
            external_metrics=ext_metrics,
            reference_engine_name=external_source,
            external_validators=prior_ext,
        )
        updated = self._repo.update_with_external_csv(
            validation_id,
            external_result=ext_metrics,
            overall_accuracy=recomputed["overall_accuracy"],
            certification_status=recomputed["certification_status"],
            grade_label=recomputed["grade_label"],
            details=recomputed["details"],
            input_snapshot=recomputed["input_snapshot"],
        )
        out = dict(updated or run)
        out["section_scores"] = recomputed["section_scores"]
        out["module_scores"] = recomputed["module_scores"]
        out["certification_tier"] = recomputed["certification_tier"]
        out["validated_against"] = recomputed["validated_against"]
        out["software_matrix"] = recomputed["software_matrix"]
        out["details"] = recomputed["details"]
        return out


class ExportValidationScriptBundleUseCase:
    """Exporta .zip com Excel Audit Workbook + CSVs + scripts (.do, .R, .prg, .inp)."""

    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(self, *, user: User, validation_id: UUID) -> tuple[bytes, str, str]:
        run = _get_authorized_run(self._repo, validation_id, user)
        zip_bytes, filename = build_reproducible_validation_bundle(run)
        return zip_bytes, "application/zip", filename


class ExportValidationExcelWorkbookUseCase:
    """Exporta Livro de Auditoria Excel (.xlsx) com fórmulas vivas NPV/IRR/MIRR/DCF."""

    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(self, *, user: User, validation_id: UUID) -> tuple[bytes, str, str]:
        run = _get_authorized_run(self._repo, validation_id, user)
        xlsx_bytes = generate_validation_audit_workbook(run)
        safe_company = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(run.get("company_name") or "empresa"))[:32]
        return (
            xlsx_bytes,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"Viabiliza_Audit_Workbook_{safe_company}.xlsx",
        )


class ExportValidationReportPdfUseCase:
    """Exporta o Relatório Oficial de Validação Econométrica em PDF."""

    def __init__(self, repo: SupabaseValidationLabRepository) -> None:
        self._repo = repo

    def execute(
        self,
        *,
        user: User,
        validation_id: UUID,
        language: str = "pt",
    ) -> tuple[bytes, str, str]:
        run = _get_authorized_run(self._repo, validation_id, user)
        pdf_bytes = generate_validation_report_pdf(run, language=language)
        safe_company = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(run.get("company_name") or "empresa"))[:32]
        return pdf_bytes, "application/pdf", f"Viabiliza_Validation_Report_{safe_company}.pdf"
