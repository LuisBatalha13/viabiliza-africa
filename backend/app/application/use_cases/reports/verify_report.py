from app.application.use_cases.reports.mappers import to_report_output
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.report_repository import IReportRepository


class VerifyReportUseCase:
    """Verificação pública de relatório via QR Code."""

    def __init__(self, report_repository: IReportRepository) -> None:
        self._reports = report_repository

    def execute(self, verification_hash: str) -> dict:
        report = self._reports.find_by_verification_hash(verification_hash)
        if report is None:
            raise EntityNotFoundError("Relatório", verification_hash)
        data = to_report_output(report)
        raw_meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        public_meta = {
            k: raw_meta[k]
            for k in ("signatory", "currency", "report_language", "cover_model", "kpis")
            if k in raw_meta
        }
        return {
            "valid": True,
            "message": "Relatório autêntico — ViabilizA+ África",
            "title": data.get("title"),
            "report_type": data.get("report_type"),
            "report_type_label": data.get("report_type_label"),
            "language": data.get("language"),
            "currency": data.get("currency"),
            "verification_hash": data.get("verification_hash"),
            "generated_at": data.get("generated_at"),
            "metadata": public_meta,
        }
