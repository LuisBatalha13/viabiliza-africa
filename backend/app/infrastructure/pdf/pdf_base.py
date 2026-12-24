import base64
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.dto.report_data import ReportDataBundle
from app.infrastructure.pdf.report_themes import (
    Paragraph,
    ReportTheme,
    build_currency_table_banner,
    build_section_accent_heading,
    draw_page_chrome,
    draw_themed_cover_background,
    escape_xml_amps,
    get_report_theme,
)


class _ThemedNumberedCanvas(canvas.Canvas):
    """Canvas numerado com estética editorial (barra lateral, badge de página, capa tematizada)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self.theme: ReportTheme = get_report_theme("classic")
        self.project_name: str = ""
        self.company_name: str = ""
        self.company_tax_id: str | None = None
        self.currency: str = "AOA"
        self.sector: str | None = None
        self.promoter_type: str | None = None
        self.report_kind: str | None = None
        self.normative_label: str = "PGC ANGOLA · IFC" if str(getattr(self, "country", "AO") or "AO").upper() in ("AO", "ANGOLA") else "IFRS · SADC"
        self.left_doc_label: str = "VIABILIZA+ ÁFRICA · RELATO OFICIAL"
        self.footnotes_by_page: dict[int, list[str]] = {}
        self.pareto_cover_kwargs: dict | None = None

    def add_page_footnote(self, text: str) -> None:
        notes = self.footnotes_by_page.setdefault(self._pageNumber, [])
        if text not in notes:
            notes.append(text)

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, page_count: int) -> None:
        if self._pageNumber == 1:
            if isinstance(getattr(self, "pareto_cover_kwargs", None), dict):
                from app.infrastructure.pdf.editorial_layouts import draw_pareto_cover_background

                draw_pareto_cover_background(self, self.theme, **self.pareto_cover_kwargs)
                return
            draw_themed_cover_background(
                self,
                self.theme,
                company_tax_id=self.company_tax_id,
                year_label=str(datetime.now().year),
                currency=self.currency,
                normative_label=self.normative_label,
                sector=self.sector,
                promoter_type=self.promoter_type,
                report_kind=self.report_kind,
            )
            return
        draw_page_chrome(
            self,
            self.theme,
            page_number=self._pageNumber,
            page_count=page_count,
            header_title=self.project_name or "Estudo de Viabilidade",
            company_name=self.company_name or "",
            footer_brand=f"VIABILIZA+ · {self.theme.key.upper()}",
            left_doc_label=self.left_doc_label,
            page_footnotes=self.footnotes_by_page.get(self._pageNumber),
        )


class PdfReportBuilder:
    """Base para relatórios PDF institucionais com suporte multi-modelo editorial."""

    def __init__(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
    ):
        self.data = data
        self.verification_url = verification_url
        self.qr_image_b64 = qr_image_b64
        self.lang = data.report_language
        self.currency = data.report_currency
        self.theme: ReportTheme = get_report_theme(
            template_style or getattr(data, "template_style", "classic")
        )
        # Mantém atributos de cor de instância para compatibilidade com subclasses
        self.INSTITUTIONAL_BLUE = self.theme.primary
        self.INSTITUTIONAL_GOLD = self.theme.accent_secondary
        self.LIGHT_GREY = self.theme.row_alt
        self.styles = getSampleStyleSheet()
        self._setup_styles()
        self.elements: list = []
        _ctry = str(getattr(data.project, "country", "AO") or "AO").strip().upper()
        self._cover_normative = "PGC Angola · IFC" if _ctry in ("AO", "ANGOLA") else f"IFRS · SADC ({_ctry})"

    def _setup_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="CoverTitle",
                parent=self.styles["Title"],
                fontName=self.theme.font_heading,
                fontSize=22,
                leading=26,
                textColor=self.theme.primary,
                alignment=TA_LEFT if self.theme.cover_layout != "hero_banner" else TA_CENTER,
                spaceAfter=14,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="SectionHeader",
                parent=self.styles["Heading1"],
                fontName=self.theme.font_heading,
                fontSize=13,
                leading=16,
                textColor=self.theme.primary,
                spaceBefore=12,
                spaceAfter=8,
                borderPadding=4,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BodyJustify",
                parent=self.styles["Normal"],
                fontName=self.theme.font_body,
                fontSize=9.5,
                alignment=TA_JUSTIFY,
                leading=13.5,
                textColor=self.theme.text_dark,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="Footer",
                parent=self.styles["Normal"],
                fontSize=8,
                textColor=self.theme.text_muted,
                alignment=TA_CENTER,
            )
        )

    def _t(self, pt: str, en: str, fr: str | None = None) -> str:
        from app.domain.catalog.report_i18n_fr import trilingue

        return trilingue(self.lang, pt, en, fr)

    def _money(self, amount) -> str:
        from app.application.services.report_data_aggregator import ReportDataAggregator

        val = float(amount) * self.data.exchange_rate
        return ReportDataAggregator.format_money(val, self.currency, self.lang)

    def add_cover(self, title: str, subtitle: str, normative: str) -> None:
        p = self.data.project
        self._cover_normative = normative
        if self.theme.cover_layout == "split_right":
            # Reserva espaço livre à direita para a faixa lateral editorial (5.4 cm)
            text_w = 11.6 * cm
            self.elements.append(Spacer(1, 1.4 * cm))
            eyebrow = Paragraph(
                f"<font color='{self.theme.accent_secondary_hex}'>●</font> <b>VIABILIZA+ ÁFRICA · {normative.upper()}</b>",
                ParagraphStyle("CovEye", fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=self.theme.text_muted),
            )
            self.elements.append(Table([[eyebrow]], colWidths=[text_w]))
            self.elements.append(Spacer(1, 1.8 * cm))
            comp_tag = Table(
                [[Paragraph(f"<b>{(p.company_name or p.name).upper()}</b>", ParagraphStyle("CovComp", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=self.theme.text_dark))]],
                colWidths=[text_w],
            )
            comp_tag.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, -1), 3.0, self.theme.accent_secondary), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
            self.elements.append(Table([[comp_tag]], colWidths=[text_w]))
            self.elements.append(Spacer(1, 0.35 * cm))
            t_title = Table(
                [[Paragraph(f"<b>{title}</b>", ParagraphStyle("CovSplitT", fontName=self.theme.font_heading, fontSize=23, leading=27, textColor=self.theme.text_dark))]],
                colWidths=[text_w],
            )
            self.elements.append(t_title)
            self.elements.append(Spacer(1, 0.25 * cm))
            t_year = Table(
                [[Paragraph(f"<font color='{self.theme.accent_hex}'><b>{datetime.now().year}</b></font>  <font size='10' color='{self.theme.text_muted_hex}'>{subtitle}</font>", ParagraphStyle("CovSplitY", fontName="Helvetica-Bold", fontSize=20, leading=24))]],
                colWidths=[text_w],
            )
            self.elements.append(t_year)
            self.elements.append(Spacer(1, 0.7 * cm))
        else:
            top_sp = 3.8 * cm if self.theme.key == "executive" else 2.2 * cm
            self.elements.append(Spacer(1, top_sp))
            self.elements.append(Paragraph("VIABILIZA+ ÁFRICA", ParagraphStyle("CovBrand", fontName="Helvetica-Bold", fontSize=9, textColor=self.theme.accent_secondary, alignment=TA_LEFT if self.theme.cover_layout != "hero_banner" else TA_CENTER)))
            self.elements.append(Paragraph(title, self.styles["CoverTitle"]))
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(subtitle, ParagraphStyle("CovSub", fontName=self.theme.font_body, fontSize=11, textColor=self.theme.text_muted, alignment=TA_LEFT if self.theme.cover_layout != "hero_banner" else TA_CENTER)))
            self.elements.append(Spacer(1, 0.65 * cm))

        info = [
            [self._t("Projecto:", "Project:"), p.name],
            [self._t("Empresa:", "Company:"), p.company_name],
            [self._t("NIF:", "Tax ID:"), p.company_tax_id or "—"],
            [self._t("País:", "Country:"), p.country],
            [self._t("Sector:", "Sector:"), p.sector],
            [self._t("Moeda:", "Currency:"), self.currency],
            [self._t("Data:", "Date:"), datetime.now().strftime("%d/%m/%Y")],
            [self._t("Normativa:", "Regulation:"), normative],
        ]
        col_w = [3.6 * cm, 8.0 * cm] if self.theme.cover_layout == "split_right" else [4.5 * cm, 12.5 * cm]
        t = Table(info, colWidths=col_w)
        table_cmds = [
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, 0), (0, -1), self.theme.primary),
            ("TEXTCOLOR", (1, 0), (1, -1), self.theme.text_dark),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5),
            ("BACKGROUND", (0, 0), (-1, -1), self.theme.bg_card),
            ("LINEBELOW", (0, 0), (-1, -2), 0.4, self.theme.border_light),
        ]
        if not self.theme.open_table_grid:
            table_cmds.append(("BOX", (0, 0), (-1, -1), 0.75, self.theme.border))
        else:
            table_cmds.append(("LINEABOVE", (0, 0), (-1, 0), 1.0, self.theme.primary))
            table_cmds.append(("LINEBELOW", (0, -1), (-1, -1), 1.0, self.theme.primary))
        t.setStyle(TableStyle(table_cmds))
        if self.theme.cover_layout == "split_right":
            wrap = Table([[t]], colWidths=[11.6 * cm])
            self.elements.append(wrap)
        else:
            self.elements.append(t)
        self.elements.append(PageBreak())

    def add_section(self, number: int, title: str, body: str) -> None:
        self.elements.append(build_section_accent_heading(self.theme, f"{number:02d}. {title}", width=17.0 * cm))
        self.elements.append(Spacer(1, 0.15 * cm))
        self.elements.append(Paragraph(body, self.styles["BodyJustify"]))
        self.elements.append(Spacer(1, 0.35 * cm))

    def add_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list | None = None,
        *,
        table_title: str | None = None,
    ) -> None:
        if table_title:
            total_w = sum(col_widths) if col_widths else 17.0 * cm
            self.elements.append(build_currency_table_banner(self.theme, table_title, self.currency, width=total_w))

        th_style = ParagraphStyle(
            f"BaseTH_{self.theme.key}",
            parent=self.styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white if not self.theme.open_table_grid else self.theme.primary,
            alignment=TA_LEFT,
        )
        td_style = ParagraphStyle(
            f"BaseTD_{self.theme.key}",
            parent=self.styles["Normal"],
            fontName=self.theme.font_body,
            fontSize=8,
            leading=10,
            textColor=self.theme.text_dark,
        )
        formatted_headers = [Paragraph(str(h), th_style) for h in headers]
        formatted_rows = [
            [item if isinstance(item, Paragraph) else Paragraph(str(item), td_style) for item in r]
            for r in rows
        ]
        t = Table([formatted_headers] + formatted_rows, colWidths=col_widths, repeatRows=1)
        cmds = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, self.theme.row_alt]),
        ]
        if self.theme.open_table_grid:
            cmds.extend([
                ("BACKGROUND", (0, 0), (-1, 0), self.theme.bg_card),
                ("LINEABOVE", (0, 0), (-1, 0), 1.2, self.theme.primary),
                ("LINEBELOW", (0, 0), (-1, 0), 1.0, self.theme.primary),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, self.theme.border_light),
            ])
        else:
            cmds.extend([
                ("BACKGROUND", (0, 0), (-1, 0), self.theme.primary),
                ("LINEBELOW", (0, 0), (-1, 0), 1.3, self.theme.accent),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, self.theme.border_light),
                ("LINEBELOW", (0, -1), (-1, -1), 0.9, self.theme.border),
            ])
        t.setStyle(TableStyle(cmds))
        self.elements.append(t)
        self.elements.append(Spacer(1, 0.4 * cm))

    def add_qr_verification_page(self) -> None:
        self.elements.append(PageBreak())
        self.elements.append(
            build_section_accent_heading(
                self.theme,
                self._t("Verificação de Autenticidade", "Authenticity Verification"),
                width=17.0 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(
            Paragraph(
                self._t(
                    "Este relatório foi gerado pela plataforma ViabilizA+ África com rastreabilidade "
                    "total dos dados. Utilize o QR Code ou o link abaixo para verificar a integridade.",
                    "This report was generated by ViabilizA+ África with full data traceability. "
                    "Use the QR Code or link below to verify integrity.",
                ),
                self.styles["BodyJustify"],
            )
        )
        if self.qr_image_b64:
            try:
                raw = base64.b64decode(self.qr_image_b64.split(",")[-1])
                img = Image(io.BytesIO(raw), width=4 * cm, height=4 * cm)
                self.elements.append(Spacer(1, 0.5 * cm))
                self.elements.append(img)
            except Exception:
                pass
        self.elements.append(Spacer(1, 0.3 * cm))
        self.elements.append(Paragraph(self.verification_url, self.styles["Normal"]))

    def build_pdf(self) -> bytes:
        buffer = io.BytesIO()
        p = self.data.project
        left_m = 1.8 * cm if (self.theme.cover_layout != "split_left" or self.theme.key == "executive") else 2.6 * cm
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=1.8 * cm,
            leftMargin=left_m,
            topMargin=1.6 * cm,
            bottomMargin=1.6 * cm,
            title=p.name,
        )

        def make_canvas(*args, **kwargs):
            c = _ThemedNumberedCanvas(*args, **kwargs)
            c.theme = self.theme
            c.project_name = p.name
            c.company_name = p.company_name or ""
            c.company_tax_id = p.company_tax_id
            c.currency = self.currency
            c.country = (p.country or "AO").upper()
            c.sector = p.sector
            c.promoter_type = getattr(p, "promoter_type", None)
            c.normative_label = self._cover_normative
            c.pareto_cover_kwargs = getattr(self, "_pareto_cover_kwargs", None)
            return c

        doc.build(self.elements, canvasmaker=make_canvas)
        return buffer.getvalue()
