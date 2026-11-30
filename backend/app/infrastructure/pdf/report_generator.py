from app.application.dto.report_data import ReportDataBundle
from app.domain.enums.report_type import ReportType
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf


class ReportPdfGenerator:
    """Fachada para geração de PDFs institucionais (Strategy + Multi-Template)."""

    def generate(
        self,
        report_type: ReportType,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        print_optimized: bool = False,
        template_style: str | None = None,
    ) -> bytes:
        style = template_style or getattr(data, "template_style", "classic") or "classic"
        data.template_style = style
        kwargs = {
            "data": data,
            "verification_url": verification_url,
            "qr_image_b64": qr_image_b64,
            "template_style": style,
        }
        if report_type == ReportType.INTERNATIONAL:
            return InternationalReportPdf(**kwargs).build()
        if report_type.is_institutional_model():
            return InternationalReportPdf(**kwargs, institutional_model=report_type.value).build()
        if report_type == ReportType.ACADEMIC:
            return AcademicReportPdf(**kwargs).build()
        if report_type == ReportType.BFA:
            return BfaReportPdf(**kwargs).build()
        if report_type == ReportType.BDA:
            return BdaReportPdf(**kwargs).build()
        if report_type == ReportType.FADA:
            return FadaReportPdf(**kwargs).build()
        raise ValueError(f"Tipo de relatório não suportado: {report_type}")
