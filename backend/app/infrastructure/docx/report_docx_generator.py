from __future__ import annotations

import base64
import io
from datetime import datetime
from decimal import Decimal

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.domain.enums.report_type import ReportType
from app.infrastructure.pdf.report_themes import get_report_theme


def _rgb(hex_color: str) -> RGBColor:
    clean = hex_color.lstrip("#")
    return RGBColor(int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


class ReportDocxGenerator:
    """Gerador institucional de relatórios de viabilidade em formato Word (.docx)."""

    NAVY_HEX = "0A2540"
    NAVY_SURFACE_HEX = "0F2942"
    EMERALD_HEX = "0D9488"
    EMERALD_LIGHT_HEX = "F0FDF4"
    GOLD_HEX = "D97706"
    GOLD_LIGHT_HEX = "FEF3C7"
    ROW_ALT_HEX = "F8FAFC"
    BORDER_HEX = "CBD5E1"

    NAVY = RGBColor(0x0A, 0x25, 0x40)
    EMERALD = RGBColor(0x0D, 0x94, 0x88)
    GOLD = RGBColor(0xD9, 0x77, 0x06)
    TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)
    TEXT_MUTED = RGBColor(0x64, 0x74, 0x8B)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    SECTOR_PT = {
        "agriculture": "Agricultura / Agronegócio",
        "livestock": "Pecuária & Avicultura",
        "fisheries": "Pescas & Aquacultura",
        "mining": "Mineração & Recursos Naturais",
        "agroindustry": "Agroindústria & Transformação Alimentar",
        "manufacturing": "Indústria Transformadora",
        "services": "Serviços Corporativos",
        "energy": "Energia & Renováveis",
        "construction": "Construção Civil & Infraestrutura",
        "tourism": "Turismo & Hotelaria",
        "technology": "Tecnologia / Fintech & SaaS",
        "health": "Saúde & Clínicas",
        "education": "Educação & Formação",
        "retail": "Comércio & Retalho",
        "transport": "Aviação, Transportes & Logística",
        "real_estate": "Imobiliário",
        "other": "Outros Sectores",
    }

    SECTOR_EN = {
        "agriculture": "Agriculture & Agribusiness",
        "livestock": "Livestock & Poultry",
        "fisheries": "Fisheries & Aquaculture",
        "mining": "Mining & Natural Resources",
        "agroindustry": "Agro-industry & Food Processing",
        "manufacturing": "Manufacturing Industry",
        "services": "Corporate Services",
        "energy": "Energy & Renewables",
        "construction": "Civil Construction & Infrastructure",
        "tourism": "Tourism & Hospitality",
        "technology": "Technology, Fintech & SaaS",
        "health": "Healthcare & Clinics",
        "education": "Education & Training",
        "retail": "Retail & Commerce",
        "transport": "Aviation, Transport & Logistics",
        "real_estate": "Real Estate",
        "other": "Other Sectors",
    }

    SECTOR_FR = {
        "agriculture": "Agriculture & Agroalimentaire",
        "livestock": "Élevage & Aviculture",
        "fisheries": "Pêche & Aquaculture",
        "mining": "Mines & Ressources Naturelles",
        "agroindustry": "Agro-industrie & Transformation Alimentaire",
        "manufacturing": "Industrie Manufacturière",
        "services": "Services aux Entreprises",
        "energy": "Énergie & Renouvelables",
        "construction": "BTP & Infrastructures",
        "tourism": "Tourisme & Hôtellerie",
        "technology": "Technologie, Fintech & SaaS",
        "health": "Santé & Cliniques",
        "education": "Éducation & Formation",
        "retail": "Commerce & Distribution",
        "transport": "Aviation, Transports & Logistique",
        "real_estate": "Immobilier",
        "other": "Autres Secteurs",
    }

    def generate(
        self,
        report_type: ReportType,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None = None,
        template_style: str | None = None,
    ) -> bytes:
        style = template_style or getattr(data, "template_style", "classic") or "classic"
        data.template_style = style
        builder = _InstitutionalDocxBuilder(
            report_type=report_type,
            data=data,
            verification_url=verification_url,
            qr_image_b64=qr_image_b64,
            template_style=style,
        )
        return builder.build()


class _InstitutionalDocxBuilder:
    def __init__(
        self,
        *,
        report_type: ReportType,
        data: ReportDataBundle,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
    ) -> None:
        self.report_type = report_type
        self.data = data
        self.verification_url = verification_url
        self.qr_image_b64 = qr_image_b64
        self.currency = data.report_currency or data.project.currency or "AOA"
        from app.domain.catalog.country_packs import get_country_pack, localize_country_pack_field

        self.lang = normalize_report_lang(data.report_language)
        from app.domain.catalog.vuiff_framework import get_country_institutional_profile

        self._country_profile = get_country_institutional_profile(getattr(data.project, "country", None))
        cp_pack = get_country_pack(getattr(data.project, "country", None))
        self._country_name = (
            localize_country_pack_field(cp_pack, "name", self.lang)
            or self._country_profile["name"]
        )
        self.fx = float(data.exchange_rate or 1.0)
        self.theme = get_report_theme(template_style or getattr(data, "template_style", "classic"))
        self.primary_hex = self.theme.primary_hex.lstrip("#")
        self.surface_hex = self.theme.primary_hex.lstrip("#")
        self.accent_hex = self.theme.accent_hex.lstrip("#")
        self.accent_light_hex = self.theme.soft_positive_hex.lstrip("#")
        self.warn_hex = self.theme.accent_secondary_hex.lstrip("#")
        self.warn_light_hex = self.theme.soft_warning_hex.lstrip("#")
        self.row_alt_hex = self.theme.row_alt_hex.lstrip("#")
        self.border_hex = self.theme.border_hex.lstrip("#")
        self.primary_rgb = _rgb(self.theme.primary_hex)
        self.accent_rgb = _rgb(self.theme.accent_hex)
        self.text_dark_rgb = _rgb(self.theme.text_dark_hex)
        self.text_muted_rgb = _rgb(self.theme.text_muted_hex)
        self.white_rgb = RGBColor(0xFF, 0xFF, 0xFF)
        self.doc = Document()

    def _money(self, amount, default: float = 0.0) -> str:
        try:
            val = float(amount if amount is not None else default) * self.fx
        except (TypeError, ValueError):
            val = default
        return f"{val:,.2f}\u00A0{self.currency}"

    def _num(self, val, default: float = 0.0) -> float:
        if val is None:
            return default
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _t(self, pt: str, en: str, fr: str | None = None) -> str:
        return trilingue(self.lang, pt, en, fr)

    def _sector_label(self) -> str:
        from app.domain.enums.project_sector import ProjectSector

        code = (self.data.project.sector or "").lower()
        try:
            return ProjectSector(code).label(self.lang)
        except ValueError:
            mapping = {
                "en": ReportDocxGenerator.SECTOR_EN,
                "fr": ReportDocxGenerator.SECTOR_FR,
            }.get(self.lang, ReportDocxGenerator.SECTOR_PT)
            return mapping.get(code, code.title())

    def _configure_page(self) -> None:
        sec = self.doc.sections[0]
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(1.7)
        sec.bottom_margin = Cm(1.7)
        sec.left_margin = Cm(1.5)
        sec.right_margin = Cm(1.5)
        sec.different_first_page_header_footer = True

        # Estilo Normal
        normal = self.doc.styles["Normal"]
        normal.font.name = "Georgia" if self.theme.font_heading.startswith("Times") else "Calibri"
        normal.font.size = Pt(10)
        normal.font.color.rgb = self.text_dark_rgb

        # Cabeçalho & Rodapé nas páginas seguintes (suporta white-label + campos XML PAGE/NUMPAGES)
        _branding = getattr(self.data, "branding", None) or {}
        _brand_name = (
            (_branding.get("company_name") or _branding.get("name"))
            if isinstance(_branding, dict)
            else (getattr(_branding, "company_name", None) or getattr(_branding, "name", None))
        ) or "VIABILIZA+ ÁFRICA"
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run(
            f"{str(_brand_name).upper()} · {self.data.project.name} ({self.report_type.label(self.lang)})"
        )
        hr.font.size = Pt(8)
        hr.font.color.rgb = self.text_muted_rgb

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = ftr.add_run(
            self._t(
                f"Documento Confidencial · Gerado em {datetime.now().strftime('%d/%m/%Y')} · Verificação: {self.verification_url}  |  Pág. ",
                f"Confidential Document · Generated on {datetime.now().strftime('%Y-%m-%d')} · Verification: {self.verification_url}  |  Page ",
                f"Document Confidentiel · Généré le {datetime.now().strftime('%d/%m/%Y')} · Vérification : {self.verification_url}  |  Page ",
            )
        )
        fr.font.size = Pt(8)
        fr.font.color.rgb = self.text_muted_rgb
        for _fld in ("PAGE", " / ", "NUMPAGES"):
            if _fld == " / ":
                _sep = ftr.add_run(" / ")
                _sep.font.size = Pt(8)
                _sep.font.color.rgb = self.text_muted_rgb
            else:
                _r = ftr.add_run()
                _r.font.size = Pt(8)
                _r.font.color.rgb = self.text_muted_rgb
                _r._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))
                _r._r.append(parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {_fld} </w:instrText>'))
                _r._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))

    @staticmethod
    def _set_cell_bg(cell, hex_color: str) -> None:
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    @staticmethod
    def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_mar = OxmlElement("w:tcMar")
        for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
            node = OxmlElement(f"w:{side}")
            node.set(qn("w:w"), str(val))
            node.set(qn("w:type"), "dxa")
            tc_mar.append(node)
        tc_pr.append(tc_mar)

    @staticmethod
    def _set_table_borders(table, color: str = "CBD5E1") -> None:
        tbl_pr = table._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            f"</w:tblBorders>"
        )
        tbl_pr.append(borders)

    def _add_chapter_banner(self, roman: str, title: str, subtitle: str) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tbl.columns[0].width = Cm(18.0)
        cell = tbl.cell(0, 0)
        cell.width = Cm(18.0)
        self._set_cell_bg(cell, self.surface_hex)
        self._set_cell_margins(cell, top=120, bottom=120, left=160, right=140)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        r1 = p.add_run(f"{roman}. {title.upper()}")
        r1.bold = True
        r1.font.size = Pt(11.5)
        r1.font.color.rgb = self.white_rgb
        p2 = cell.add_paragraph()
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(0)
        r2 = p2.add_run(subtitle)
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(2)
        sp.paragraph_format.space_after = Pt(4)

    def _add_subhead(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(10.5)
        r.font.color.rgb = self.primary_rgb

    def _add_body(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        r.font.size = Pt(9.5)
        r.font.color.rgb = self.text_dark_rgb

    def _add_styled_table(
        self,
        headers: list[str],
        rows: list[list[str | tuple[str, bool]]],
        *,
        col_widths_cm: list[float] | None = None,
        right_align_cols: set[int] | None = None,
        center_align_cols: set[int] | None = None,
        font_pt: float = 8.5,
    ) -> None:
        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        self._set_table_borders(tbl)
        right_cols = right_align_cols or set()
        center_cols = center_align_cols or set()

        # Header
        hdr_cells = tbl.rows[0].cells
        tr_pr = tbl.rows[0]._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:tblHeader"))
        for idx, h in enumerate(headers):
            c = hdr_cells[idx]
            if col_widths_cm and idx < len(col_widths_cm):
                c.width = Cm(col_widths_cm[idx])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            self._set_cell_bg(c, self.surface_hex)
            self._set_cell_margins(c, top=75, bottom=75, left=80, right=80)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(h)
            run.bold = True
            run.font.size = Pt(font_pt)
            run.font.color.rgb = self.white_rgb

        for r_idx, row_vals in enumerate(rows):
            row_obj = tbl.rows[r_idx + 1]
            tr_pr_row = row_obj._tr.get_or_add_trPr()
            tr_pr_row.append(OxmlElement("w:cantSplit"))
            cells = row_obj.cells
            bg = self.row_alt_hex if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, raw_val in enumerate(row_vals):
                is_bold = False
                text_val = raw_val
                if isinstance(raw_val, tuple):
                    text_val, is_bold = raw_val
                c = cells[c_idx]
                if col_widths_cm and c_idx < len(col_widths_cm):
                    c.width = Cm(col_widths_cm[c_idx])
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                self._set_cell_bg(c, bg)
                self._set_cell_margins(c, top=60, bottom=60, left=80, right=80)
                p = c.paragraphs[0]
                if c_idx in right_cols:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                elif c_idx in center_cols:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                run = p.add_run(str(text_val))
                run.bold = is_bold
                run.font.size = Pt(font_pt)
                run.font.color.rgb = self.primary_rgb if is_bold else self.text_dark_rgb

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    def _add_insight_box(self, title: str, commentary: str) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.columns[0].width = Cm(18.0)
        cell = tbl.cell(0, 0)
        cell.width = Cm(18.0)
        self._set_cell_bg(cell, self.row_alt_hex)
        self._set_cell_margins(cell, top=85, bottom=85, left=120, right=120)
        self._set_table_borders(tbl, color=self.accent_hex)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r1 = p.add_run(f"▸ {title}: ")
        r1.bold = True
        r1.font.size = Pt(8.8)
        r1.font.color.rgb = self.accent_rgb
        r2 = p.add_run(commentary)
        r2.font.size = Pt(8.6)
        r2.font.color.rgb = self.text_dark_rgb
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def _add_chart_image(self, png_bytes: bytes, caption: str = "") -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run()
        run.add_picture(io.BytesIO(png_bytes), width=Cm(17.4))
        if caption:
            cp = self.doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(6)
            cr = cp.add_run(caption)
            cr.italic = True
            cr.font.size = Pt(7.8)
            cr.font.color.rgb = self.text_muted_rgb

    def build(self) -> bytes:
        self._configure_page()
        self._build_cover()
        self._build_executive_summary()
        self._build_expansion_section()
        self._build_business_and_strategy()
        self._build_capex_opex()
        self._build_dre()
        self._build_cashflow_and_dscr()
        if self.report_type == ReportType.BDA:
            self._build_bda_compliance_section()
        self._build_risk_analysis()
        if self.report_type == ReportType.INTERNATIONAL or self.report_type.is_institutional_model():
            self._build_vuiff_framework_sections()
        if self.report_type == ReportType.ACADEMIC:
            self._build_academic_pedagogy_section()
        self._build_budgets_and_certification()

        buf = io.BytesIO()
        self.doc.save(buf)
        return buf.getvalue()

    def _build_expansion_section(self) -> None:
        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp = build_expansion_report_context(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=1.0,
            language=self.lang,
        )
        if not exp:
            return

        self._add_chapter_banner(
            "EXP",
            self._t(
                "Avaliação Incremental de Expansão Empresarial (Brownfield)",
                "Brownfield Corporate Expansion & Incremental Appraisal",
            ),
            self._t(
                "Balanço de partida, receitas com/sem projecto, histórico e DSCR consolidado",
                "Opening balance, with-vs-without-project revenue, historical baseline & consolidated DSCR",
            ),
        )
        rows = [
            [(lbl, True), self._money(val), note]
            for lbl, val, note in exp["summary_rows"]
        ]
        if exp.get("incremental_npv") is not None:
            rows.append([
                (self._t("VAL Incremental (Standalone Expansão)", "Incremental NPV (Expansion Only)"), True),
                self._money(exp["incremental_npv"]),
                self._t("Valor criado estritamente pela expansão", "Value added strictly by the expansion"),
            ])
        if exp.get("incremental_irr") is not None:
            rows.append([
                (self._t("TIR Incremental", "Incremental IRR"), True),
                f"{exp['incremental_irr']:.2f}%",
                self._t("Rentabilidade sobre o CAPEX incremental", "IRR on incremental capital outlay"),
            ])
        if exp.get("consolidated_min_dscr") is not None:
            rows.append([
                (self._t("DSCR Consolidado Mínimo (Dívida Antiga + Nova)", "Consolidated Min. DSCR (Existing + New)"), True),
                f"{exp['consolidated_min_dscr']:.2f}x",
                self._t("Cobertura global dos encargos de dívida", "Consolidated debt coverage ratio"),
            ])
        self._add_styled_table(
            [self._t("RUBRICA BROWNFIELD", "BROWNFIELD METRIC"), f"{self._t('VALOR', 'VALUE')} ({self.currency})", self._t("ENQUADRAMENTO", "CONTEXT")],
            rows,
            col_widths_cm=[6.4, 4.0, 7.6],
            right_align_cols={1},
        )
        hist = exp.get("historical_years") or []
        if hist:
            self._add_subhead(self._t("Série Histórica Auditada da Empresa (Pré-Expansão)", "Audited Historical Financial Track Record (Pre-Expansion)"))
            h_rows = [
                [
                    (str(r.get("year") or "—"), True),
                    self._money(r.get("revenue", 0)),
                    self._money(r.get("ebitda", 0)),
                    self._money(r.get("net_income", 0)),
                    self._money(r.get("total_assets", 0)),
                    self._money(r.get("debt_total", 0)),
                ]
                for r in hist[-6:]
            ]
            self._add_styled_table(
                [self._t("ANO", "YEAR"), self._t("RECEITAS", "REVENUE"), "EBITDA", self._t("RES. LÍQ.", "NET INC."), self._t("ACTIVO TOTAL", "TOTAL ASSETS"), self._t("DÍVIDA TOTAL", "TOTAL DEBT")],
                h_rows,
                col_widths_cm=[2.0, 3.2, 3.2, 3.2, 3.2, 3.2],
                right_align_cols={1, 2, 3, 4, 5},
                font_pt=8.0,
            )

    def _build_bda_compliance_section(self) -> None:
        a = self.data.assumptions or {}
        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        total_i0 = self._num(cf.get("global_investment_i0") or s.get("initial_investment") or self.data.project.investment_amount, 0.0)
        debt_ratio = max(0.0, min(100.0, self._num(a.get("debt_ratio"), 40.0)))
        eq_ratio = max(0.0, 100.0 - debt_ratio)
        loan_amt = round(total_i0 * (debt_ratio / 100.0), 2)
        eq_amt = round(total_i0 - loan_amt, 2)
        eq_ok = eq_ratio >= 10.0 - 1e-6

        ebitda_arr = cf.get("ebitda") or []
        ebitda_vals = ebitda_arr[1:] if len(ebitda_arr) > self.data.project.horizon_years else ebitda_arr
        ebitda_y1 = self._num(ebitda_vals[0], 0.0) if ebitda_vals else 0.0
        nd_ebitda = f"{(loan_amt / ebitda_y1):.2f}x" if ebitda_y1 > 0 else "—"
        nd_cp = f"{(loan_amt / eq_amt):.2f}x" if eq_amt > 0 else "—"

        self._add_chapter_banner(
            "BDA",
            self._t("Conformidade BDA (EVTEF · FSC · Garantias · Modelo 501)", "BDA Compliance (EVTEF · FSC · Collateral · Model 501)"),
            self._t(
                "Regras Oficiais do Banco de Desenvolvimento de Angola (Recursos Próprios >= 10%, AOA, Bens Novos)",
                "Official Development Bank of Angola Rules (Own Equity >= 10%, AOA, New Capital Goods)",
            ),
        )
        bda_rows = [
            [(self._t("Financiamento Solicitado ao BDA", "Financing Requested from BDA"), True), f"{self._money(loan_amt)} ({debt_ratio:.1f}%)", self._t("Crédito contratado em Kwanzas (AOA)", "Facility contracted in Angolan Kwanzas (AOA)")],
            [(self._t("Recursos Próprios do Promotor", "Promoter Equity Contribution"), True), f"{self._money(eq_amt)} ({eq_ratio:.1f}%)", self._t("Cumpre (>= 10%)" if eq_ok else "Não Cumpre (< 10%)", "Compliant (>= 10%)" if eq_ok else "Non-Compliant (< 10%)")],
            [(self._t("Rácio Net Debt / EBITDA (Ano 1)", "Net Debt / EBITDA Ratio (Year 1)"), True), nd_ebitda, self._t("Referência <= 4.00x", "Benchmark <= 4.00x")],
            [(self._t("Rácio Net Debt / Capitais Próprios", "Net Debt / Equity Ratio"), True), nd_cp, self._t("Equilíbrio Financeiro", "Capital Structure Balance")],
            [(self._t("Elegibilidade de Activos BDA", "BDA Asset Eligibility"), True), self._t("Bens / Equipamentos Novos", "New Equipment / Capital Assets"), self._t("Exige factura pró-forma (proibido usados)", "Pro-forma invoice required (used equipment excluded)")],
        ]
        self._add_styled_table(
            [self._t("PARÂMETRO REGULAMENTAR BDA", "BDA REGULATORY PARAMETER"), self._t("VALOR APURADO", "COMPUTED VALUE"), self._t("CONFORMIDADE / NOTA", "COMPLIANCE / NOTE")],
            bda_rows,
            col_widths_cm=[6.2, 5.4, 6.4],
        )

        self._add_subhead(self._t("Checklist Oficial de Documentos BDA (MODELO 501)", "Official BDA Document Checklist (MODEL 501)"))
        chk_rows = [
            [self._t("I. Candidatura & Análise", "I. Application & Appraisal"), self._t("Carta Solicitação + Formulário BDA + EVTEF (8 Capítulos) + Facturas Pró-Forma (Bens Novos)", "Application Letter + BDA Form + EVTEF (8 Chapters) + Pro-Forma Invoices (New Assets)"), self._t("Obrigatório / Incluído", "Mandatory / Included")],
            [self._t("I. Candidatura & Análise", "I. Application & Appraisal"), self._t("Estatutos (DR), Registo Comercial, NIF, Alvará, Certidões Fiscais AGT & INSS, Acta Sócios", "Articles (Gazette), Commercial Reg., Tax ID, Trade License, AGT & INSS Clearance, Board Resolution"), self._t("Anexar Cópia Autenticada", "Attach Certified Copy")],
            [self._t("I. Candidatura & Análise", "I. Application & Appraisal"), self._t("BI/NIF/Registo Criminal Sócios & Gestores + CVs + Beneficiário Efectivo + Decl. Ambiental DP 117/20", "ID/Tax ID/Criminal Records + CVs + Ultimate Beneficial Owner + Environmental Decl. PD 117/20"), self._t("Anexar ao Dossiê", "Attach to Dossier")],
            [self._t("II. Pré-Desembolso (Pós-Aprovação)", "II. Pre-Disbursement (Post-Approval)"), self._t("Alvará Sectorial + Avaliação Independente Garantias + Registo Hipoteca/Penhor + Conta Consignada", "Sector License + Independent Collateral Valuation + Mortgage/Pledge Reg. + Escrow Account"), self._t("Exigível antes do desembolso", "Required prior to disbursement")],
        ]
        self._add_styled_table(
            [self._t("FASE MODELO 501", "MODEL 501 STAGE"), self._t("DOCUMENTOS OFICIAIS EXIGIDOS", "REQUIRED OFFICIAL DOCUMENTS"), self._t("ESTADO", "STATUS")],
            chk_rows,
            col_widths_cm=[4.8, 9.4, 3.8],
        )

    def _build_cover(self) -> None:
        p = self.data.project
        rep_name = p.rep_full_name or p.owner_name or self._t("Promotor Responsável", "Project Sponsor", "Promoteur Responsable")
        rep_role = p.rep_role or self._t("Sócio-Gerente / Director Geral", "Managing Partner / CEO", "Gérant / Directeur Général")
        cp = self._country_profile
        accounting_std = self._t(cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))

        # Top institutional bar
        bar = self.doc.add_table(rows=1, cols=1)
        bar.alignment = WD_TABLE_ALIGNMENT.CENTER
        bar.columns[0].width = Cm(18.0)
        bc = bar.cell(0, 0)
        bc.width = Cm(18.0)
        self._set_cell_bg(bc, self.primary_hex)
        self._set_cell_margins(bc, top=140, bottom=140, left=180, right=180)
        bp = bc.paragraphs[0]
        r_brand = bp.add_run(f"{self._t('VIABILIZA+ ÁFRICA', 'VIABILIZA+ AFRICA', 'VIABILIZA+ AFRIQUE')}\n")
        r_brand.bold = True
        r_brand.font.size = Pt(18)
        r_brand.font.color.rgb = self.white_rgb
        r_tag = bp.add_run(
            f"{self._t('ESTUDO DE VIABILIDADE ECONÓMICO-FINANCEIRA', 'ECONOMIC & FINANCIAL FEASIBILITY STUDY', 'ÉTUDE DE FAISABILITÉ ÉCONOMIQUE ET FINANCIÈRE')} · {self.report_type.label(self.lang).upper()}"
        )
        r_tag.bold = True
        r_tag.font.size = Pt(9.5)
        r_tag.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

        self.doc.add_paragraph().paragraph_format.space_after = Pt(16)

        tp = self.doc.add_paragraph()
        tp.paragraph_format.space_after = Pt(6)
        rt = tp.add_run(p.name)
        rt.bold = True
        rt.font.size = Pt(22)
        rt.font.color.rgb = self.primary_rgb

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(14)
        rs = sp.add_run(
            self._t(
                f"Entidade Promotora: {p.company_name or p.name}\nSector: {self._sector_label()} · País: {self._country_name} · Horizonte: {p.horizon_years} Anos",
                f"Sponsoring Entity: {p.company_name or p.name}\nSector: {self._sector_label()} · Country: {self._country_name} · Horizon: {p.horizon_years} Years",
                f"Entité Promotrice : {p.company_name or p.name}\nSecteur : {self._sector_label()} · Pays : {self._country_name} · Horizon : {p.horizon_years} Ans",
            )
        )
        rs.font.size = Pt(11.5)
        rs.font.color.rgb = self.accent_rgb

        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        capex_amt = self._num(cf.get("capex_initial") or self.data.capex_total or p.investment_amount, 0.0)
        nfm0_amt = self._num(cf.get("nfm_initial") or s.get("nfm_initial"), 0.0)
        inv_total = self._num(cf.get("global_investment_i0") or s.get("initial_investment"), capex_amt + nfm0_amt)
        nwc_lbl = self._t("NFM₀", "NWC₀", "BFR₀")
        inv_desc = f"{self._money(inv_total)} (CAPEX {self._money(capex_amt)} + {nwc_lbl} {self._money(nfm0_amt)})" if nfm0_amt > 0 else self._money(inv_total)
        loc_parts = [x for x in (p.company_province, p.company_municipality) if x]
        loc_str = f"{', '.join(loc_parts)} ({self._country_name})" if loc_parts else self._country_name
        cover_rows = [
            [(self._t("Entidade Promotora", "Sponsoring Entity", "Entité Promotrice"), True), p.company_name or p.name],
            [(self._t("NIF / Registo Fiscal", "Tax ID / Fiscal Registration", "NIF / Immatriculation Fiscale"), True), p.company_tax_id or self._t("Em tramitação", "In registration", "En cours d'enregistrement")],
            [(self._t("Localização / Jurisdição", "Location / Jurisdiction", "Localisation / Juridiction"), True), loc_str],
            [(self._t("Representante Legal", "Legal Representative", "Représentant Légal"), True), f"{rep_name} ({rep_role})"],
            [(self._t("Investimento Global (I₀)", "Total Initial Investment (I₀)", "Investissement Initial Global (I₀)"), True), (inv_desc, True)],
            [(self._t("Moeda / Horizonte Previsional", "Currency / Forecast Horizon", "Devise / Horizon Prévisionnel"), True), f"{self.currency} · {p.horizon_years} {self._t('Anos', 'Years', 'Ans')}"],
            [(self._t("Conformidade Normativa", "Regulatory Compliance", "Conformité Réglementaire"), True), f"IFC / World Bank Standards · {accounting_std} · {cp['central_bank']}"],
            [(self._t("Data de Emissão", "Issue Date", "Date d'Émission"), True), datetime.now().strftime("%Y-%m-%d %H:%M" if self.lang == "en" else "%d/%m/%Y %H:%M")],
        ]
        self._add_styled_table(
            [self._t("ELEMENTO DE IDENTIFICAÇÃO", "IDENTIFICATION ITEM", "ÉLÉMENT D'IDENTIFICATION"), self._t("DADOS OFICIAIS DO PROJECTO", "OFFICIAL PROJECT DATA", "DONNÉES OFFICIELLES DU PROJET")],
            cover_rows,
            col_widths_cm=[6.5, 11.5],
            font_pt=9.5,
        )
        self.doc.add_page_break()

    def _build_executive_summary(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        cf = self.data.cash_flows or {}
        capex_amt = self._num(cf.get("capex_initial") or self.data.capex_total or p.investment_amount, 0.0)
        nfm0_amt = self._num(cf.get("nfm_initial") or s.get("nfm_initial"), 0.0)
        inv_amt = self._num(cf.get("global_investment_i0") or s.get("initial_investment"), capex_amt + nfm0_amt)
        vpl_val = self._num(s.get("vpl"), 0.0)
        tir_raw = s.get("tir")
        tir_display = f"{float(tir_raw):.2f}%" if tir_raw is not None else self._t("Inviável (< 0%)", "Non-Viable (< 0%)")
        payback_raw = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        yr_unit = self._t("Anos", "Years")
        payback_display = f"{float(payback_raw):.2f} {yr_unit}" if payback_raw is not None else f"> {p.horizon_years} {yr_unit}"
        il_val = float(s["pi"]) if s.get("pi") is not None else ((vpl_val + inv_amt) / inv_amt if inv_amt > 0 else 0.0)
        ebitda_margin = self._num(s.get("ebitda_margin"), 0.0)
        roi_val = self._num(s.get("roi"), 0.0)
        dscr_min = s.get("dscr_min")
        dscr_display = f"{float(dscr_min):.2f}x" if dscr_min is not None else self._t("N/A (Sem Dívida)", "N/A (No Debt)")
        is_viable = bool(s.get("is_viable", vpl_val > 0))
        hurdle = float(s.get("discount_rate") or p.discount_rate or 12.0)

        self._add_chapter_banner(
            "I",
            self._t("Sumário Executivo & Painel de Viabilidade", "Executive Summary & Feasibility Dashboard"),
            self._t("Síntese Estratégica, Indicadores-Chave (FCFF) e Parecer Técnico", "Strategic Synthesis, Key Indicators (FCFF) and Technical Opinion"),
        )
        loc_display = p.company_province or self._country_name
        self._add_body(
            self._t(
                f"O presente Estudo de Viabilidade Económico-Financeira fundamenta o projecto «{p.name}», "
                f"promovido pela empresa «{p.company_name or p.name}» no sector de {self._sector_label()}, "
                f"localizado em {loc_display} ({self._country_name}). O investimento global (I₀) é de "
                f"{self._money(inv_amt)} (CAPEX {self._money(capex_amt)} + NFM₀ {self._money(nfm0_amt)}) para um horizonte de {p.horizon_years} anos a WACC de {hurdle:.1f}%.",
                f"This Economic and Financial Feasibility Study substantiates «{p.name}», "
                f"promoted by «{p.company_name or p.name}» in the {self._sector_label()} sector, "
                f"located in {loc_display} ({self._country_name}). Total initial investment (I₀) is "
                f"{self._money(inv_amt)} (CAPEX {self._money(capex_amt)} + NFM₀ {self._money(nfm0_amt)}) over a {p.horizon_years}-year horizon at {hurdle:.1f}% WACC.",
            )
        )

        kpi_rows = [
            [(self._t("Valor Actual Líquido (VPL)", "Net Present Value (NPV)"), True), (self._money(vpl_val), True), "> 0.00 " + self.currency, self._t("Viável" if vpl_val > 0 else "Não Viável", "Viable" if vpl_val > 0 else "Not Viable")],
            [(self._t("Taxa Interna de Retorno (TIR)", "Internal Rate of Return (IRR)"), True), (tir_display, True), f"> {hurdle:.1f}% (WACC)", self._t("Viável" if (tir_raw is not None and float(tir_raw) > hurdle) else "Inviável", "Viable" if (tir_raw is not None and float(tir_raw) > hurdle) else "Sub-Hurdle")],
            [(self._t("Índice de Lucratividade (IL)", "Profitability Index (PI)"), True), (f"{il_val:.2f}x", True), "> 1.00x", self._t("Cria Valor" if il_val > 1 else "Destrói Valor", "Value Accretive" if il_val > 1 else "Value Dilutive")],
            [(self._t("Payback Descontado", "Discounted Payback"), True), (payback_display, True), f"<= {p.horizon_years} {yr_unit}", self._t("Recuperável" if payback_raw is not None else "Fora do Horizonte", "Recoverable" if payback_raw is not None else "Beyond Horizon")],
            [(self._t("DSCR Mínimo / Margem EBITDA", "Minimum DSCR / EBITDA Margin"), True), (f"{dscr_display} / {ebitda_margin:.1f}%", True), ">= 1.20x / > 0%", self._t("Adequado" if is_viable else "Insuficiente", "Adequate" if is_viable else "Insufficient")],
        ]
        self._add_styled_table(
            [self._t("INDICADOR FINANCEIRO", "FINANCIAL INDICATOR"), self._t("VALOR APURADO", "COMPUTED VALUE"), self._t("CRITÉRIO REFERÊNCIA", "BENCHMARK CRITERION"), self._t("DIAGNÓSTICO", "DIAGNOSIS")],
            kpi_rows,
            col_widths_cm=[5.8, 4.4, 4.2, 3.6],
            right_align_cols={1},
            center_align_cols={2, 3},
            font_pt=8.5,
        )

        # Parecer box
        verdict_tbl = self.doc.add_table(rows=1, cols=1)
        verdict_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        verdict_tbl.columns[0].width = Cm(18.0)
        vc = verdict_tbl.cell(0, 0)
        vc.width = Cm(18.0)
        self._set_cell_bg(
            vc,
            self.accent_light_hex if is_viable else self.warn_light_hex,
        )
        self._set_cell_margins(vc, top=110, bottom=110, left=140, right=140)
        self._set_table_borders(
            verdict_tbl,
            color=self.accent_hex if is_viable else self.warn_hex,
        )
        vp = vc.paragraphs[0]
        vtitle = (
            self._t("PARECER TÉCNICO CONCLUSIVO: PROJECTO ECONOMICAMENTE VIÁVEL", "CONCLUSIVE TECHNICAL OPINION: ECONOMICALLY VIABLE PROJECT")
            if is_viable
            else self._t("PARECER TÉCNICO: PROJECTO REQUER REESTRUTURAÇÃO FINANCEIRA / OPERACIONAL", "TECHNICAL OPINION: PROJECT REQUIRES FINANCIAL / OPERATIONAL RESTRUCTURING")
        )
        r_vt = vp.add_run(vtitle + "\n")
        r_vt.bold = True
        r_vt.font.size = Pt(9.5)
        r_vt.font.color.rgb = self.primary_rgb
        vbody = (
            self._t(
                "Os fluxos operacionais descontados superam o investimento inicial e asseguram cobertura do serviço da dívida, recomendando-se a aprovação do financiamento.",
                "Discounted operating cash flows exceed initial capital outlay and ensure robust debt service coverage, supporting financing approval.",
            )
            if is_viable
            else self._t(
                f"Nas premissas actuais, o VPL apurado ({self._money(vpl_val)}) é negativo. Recomenda-se rever a estrutura de receitas, prazos de carência ou optimização do CAPEX/OPEX antes da submissão bancária.",
                f"Under current assumptions, the computed NPV ({self._money(vpl_val)}) is negative. Revenue structure, grace period terms, or CAPEX/OPEX optimisation is recommended prior to credit submission.",
            )
        )
        r_vb = vp.add_run(vbody)
        r_vb.font.size = Pt(9.0)
        r_vb.font.color.rgb = self.text_dark_rgb
        self.doc.add_page_break()

    def _build_business_and_strategy(self) -> None:
        p = self.data.project
        cp = self._country_profile
        strat_ref = self._t(cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        self._add_chapter_banner(
            "II",
            self._t("Caracterização, Análise Estratégica & Fomento", "Business Profile, Strategic Analysis & Development Policy"),
            self._t("Enquadramento Operacional, Matriz SWOT e Políticas Públicas", "Operational Context, SWOT Matrix and Public Policy Alignment"),
        )
        self._add_body(
            p.description
            or self._t(
                f"A sociedade {p.company_name or p.name} actua no segmento de {self._sector_label()} ({self._country_name}), orientada para substituição de importações, eficiência técnica e criação de valor regional.",
                f"{p.company_name or p.name} operates in the {self._sector_label()} sector ({self._country_name}), focused on import substitution, technical efficiency and regional value creation.",
            )
        )
        from app.infrastructure.pdf.sector_photos import resolve_sector_photo_path

        sec_photo = resolve_sector_photo_path(p.sector, report_kind=self.report_type.value)
        if sec_photo is not None and sec_photo.exists():
            try:
                self._add_chart_image(
                    sec_photo.read_bytes(),
                    self._t(
                        f"Gravura 1 — Contexto Operacional Sectorial ({self._sector_label()} · {self._country_name}).",
                        f"Figure 1 — Sectoral Operational Context ({self._sector_label()} · {self._country_name}).",
                    ),
                )
            except Exception:
                pass
        swot = p.swot_analysis or {}
        s_str = "; ".join(swot.get("strengths", [])) or self._t("Conhecimento técnico local; posicionamento estratégico.", "Local technical expertise and strategic market positioning.")
        w_str = "; ".join(swot.get("weaknesses", [])) or self._t("Necessidade inicial de capital intensivo.", "High initial capital intensity requirement.")
        o_str = "; ".join(swot.get("opportunities", [])) or self._t(
            f"Alinhamento com {strat_ref} e procura regional SADC crescente.",
            f"Alignment with {strat_ref} and expanding regional SADC demand.",
        )
        t_str = "; ".join(swot.get("threats", [])) or self._t("Volatilidade cambial e custos logísticos.", "FX volatility and logistics costs.")
        self._add_styled_table(
            [self._t("FORÇAS (INTERNO +)", "STRENGTHS (INTERNAL +)"), self._t("OPORTUNIDADES (EXTERNO +)", "OPPORTUNITIES (EXTERNAL +)")],
            [
                [s_str, o_str],
                [(self._t("FRAQUEZAS (INTERNO -)", "WEAKNESSES (INTERNAL -)"), True), (self._t("AMEAÇAS (EXTERNO -)", "THREATS (EXTERNAL -)"), True)],
                [w_str, t_str],
            ],
            col_widths_cm=[9.0, 9.0],
            font_pt=8.5,
        )
        benchmarks = self.data.benchmarks or []
        if benchmarks:
            b_rows = [
                [b.get("label", self._t("Indicador", "Indicator")), str(b.get("value", "—")), b.get("unit", "—")]
                for b in benchmarks
            ]
            self._add_subhead(self._t("Benchmarks Setoriais de Referência", "Sector Reference Benchmarks"))
            self._add_styled_table(
                [self._t("INDICADOR SETORIAL", "SECTOR INDICATOR"), self._t("VALOR REFERÊNCIA", "BENCHMARK VALUE"), self._t("UNIDADE", "UNIT")],
                b_rows,
                col_widths_cm=[9.5, 4.5, 4.0],
                right_align_cols={1},
                center_align_cols={2},
            )

    def _build_capex_opex(self) -> None:
        p = self.data.project
        items = self.data.cost_items or []
        capex_items = [i for i in items if (i.get("type") or "").lower() == "capex"]
        opex_items = [i for i in items if (i.get("type") or "").lower() == "opex"]
        capex_val = self._num(self.data.capex_total, sum(self._num(i.get("total")) for i in capex_items) or self._num(p.investment_amount))
        opex_val = self._num(self.data.opex_total, sum(self._num(i.get("total")) for i in opex_items))

        self._add_chapter_banner(
            "III",
            self._t("Plano de Investimento (CAPEX) & Custos Operacionais (OPEX)", "Capital Expenditure Plan (CAPEX) & Operating Costs (OPEX)"),
            self._t("Discriminação Orçamental e Fontes de Financiamento", "Budgetary Breakdown and Financing Structure"),
        )

        if capex_items:
            rows = []
            for item in capex_items:
                val = self._num(item.get("total"))
                pct = (val / capex_val * 100.0) if capex_val else 0.0
                rows.append([
                    item.get("category") or "CAPEX",
                    item.get("description") or self._t("Item", "Asset Item"),
                    item.get("supplier") or self._t("Fornecedor Local", "Local Supplier"),
                    self._money(val),
                    f"{pct:.1f}%",
                ])
            rows.append([
                ("TOTAL CAPEX", True),
                (f"{len(capex_items)} {self._t('itens', 'items')}", True),
                "",
                (self._money(capex_val), True),
                ("100.0%", True),
            ])
            self._add_styled_table(
                [self._t("CATEGORIA", "CATEGORY"), self._t("DESCRIÇÃO DO ACTIVO", "ASSET DESCRIPTION"), self._t("FORNECEDOR", "SUPPLIER"), self._t("VALOR", "AMOUNT"), self._t("PESO (%)", "SHARE (%)")],
                rows,
                col_widths_cm=[3.0, 5.8, 3.6, 3.8, 1.8],
                right_align_cols={3, 4},
                font_pt=8.0,
            )

        if opex_items:
            self._add_subhead(self._t("Estrutura Detalhada de Custos Operacionais (OPEX Anual)", "Detailed Operating Cost Structure (Annual OPEX)"))
            op_rows = []
            for item in opex_items:
                val = self._num(item.get("total"))
                pct = (val / opex_val * 100.0) if opex_val else 0.0
                op_rows.append([
                    item.get("category") or "OPEX",
                    item.get("description") or self._t("Custo", "Cost Item"),
                    item.get("supplier") or self._t("Fornecedor", "Supplier"),
                    self._money(val),
                    f"{pct:.1f}%",
                ])
            op_rows.append([
                ("TOTAL OPEX", True),
                (f"{len(opex_items)} {self._t('itens', 'items')}", True),
                "",
                (self._money(opex_val), True),
                ("100.0%", True),
            ])
            self._add_styled_table(
                [self._t("CATEGORIA", "CATEGORY"), self._t("DESCRIÇÃO OPERACIONAL", "OPERATING DESCRIPTION"), self._t("FORNECEDOR", "SUPPLIER"), self._t("VALOR ANUAL", "ANNUAL AMOUNT"), self._t("PESO (%)", "SHARE (%)")],
                op_rows,
                col_widths_cm=[3.0, 5.8, 3.6, 3.8, 1.8],
                right_align_cols={3, 4},
                font_pt=8.0,
            )

        assump = self.data.assumptions or {}
        op_drivers = assump.get("operational_drivers")
        if isinstance(op_drivers, dict) and op_drivers:
            from app.domain.catalog.sector_templates import SectorTemplateRegistry

            spec = SectorTemplateRegistry.resolve(str(assump.get("sector") or p.sector or "other"))
            spec_label = self._t(spec.label_pt, spec.label_en, getattr(spec, "label_fr", None))
            rev_formula = self._t(spec.revenue_formula_pt, spec.revenue_formula_en, getattr(spec, "revenue_formula_fr", None))
            acc_fw = self._t(self._country_profile["accounting_pt"], self._country_profile["accounting_en"], self._country_profile.get("accounting_fr"))
            fw_str = ", ".join(spec.regulatory_frameworks[:3]) if str(getattr(p, "country", "AO") or "AO").upper() in ("AO", "ANGOLA") else acc_fw
            self._add_subhead(self._t(f"Modelo Operacional Sectorial ({spec_label})", f"Sector Operational Model ({spec_label})", f"Modèle Opérationnel Sectoriel ({spec_label})"))
            self._add_body(
                self._t(
                    f"Fórmula de Proveitos: {rev_formula}. Enquadramento: {fw_str}.",
                    f"Revenue Formula: {rev_formula}. Framework: {fw_str}.",
                    f"Formule de Revenus : {rev_formula}. Référentiel : {fw_str}.",
                )
            )
            drv_rows = []
            for fspec in spec.operational_fields:
                raw_v = op_drivers.get(fspec.key)
                if raw_v is None:
                    continue
                val_str = self._money(raw_v) if fspec.field_type == "currency" else f"{raw_v} {fspec.unit}"
                drv_rows.append([self._t(fspec.label_pt, fspec.label_en, getattr(fspec, "label_fr", None)), val_str, fspec.unit])
            if drv_rows:
                self._add_styled_table(
                    [self._t("PARÂMETRO OPERACIONAL", "OPERATIONAL DRIVER"), self._t("VALOR BASE", "BASE VALUE"), self._t("UNIDADE", "UNIT")],
                    drv_rows,
                    col_widths_cm=[9.0, 5.0, 4.0],
                    right_align_cols={1},
                    font_pt=8.0,
                )

        # Tabela Legal de Reintegrações & Amortizações + Contabilidade Analítica
        from app.domain.catalog.cost_centers import compute_cost_center_analytics
        from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule

        dep_sched = compute_legal_depreciation_schedule(
            self.data.cost_items,
            horizon_years=int(p.horizon_years or 5),
            construction_years=int(assump.get("construction_years") or 0),
            salvage_value_pct=self._num(assump.get("salvage_value_pct"), 10.0),
            fallback_capex=capex_val,
            fallback_depreciation_years=int(self._num(assump.get("depreciation_years"), 5)),
            country=str(getattr(p, "country", "AO") or "AO"),
            language=self.lang,
        )
        if dep_sched.get("classes"):
            self._add_subhead(
                self._t(
                    f"Tabela Legal de Reintegrações e Amortizações ({dep_sched['country']})",
                    f"Statutory Depreciation & Amortization Schedule ({dep_sched['country']})",
                )
            )
            self._add_body(dep_sched["statute"])
            dep_rows = [
                [
                    f"{c['pgc_account']} · {c['label']}",
                    f"{c['rate_pct']:.2f}%" if c["depreciable"] else "0.00%",
                    f"{c['useful_life_years']} {self._t('anos', 'yrs')}" if c["depreciable"] else "—",
                    self._money(c["gross_value_base"]),
                    self._money(c["annual_depreciation_base"]),
                ]
                for c in dep_sched["classes"]
            ]
            dep_rows.append([
                (self._t("TOTAL PONDERADO LEGAL", "WEIGHTED STATUTORY TOTAL"), True),
                (f"{dep_sched['effective_annual_rate_pct']:.2f}%", True),
                (f"{dep_sched['weighted_useful_life_years']:.1f} {self._t('anos', 'yrs')}", True),
                (self._money(dep_sched["total_capex_base"]), True),
                (self._money(dep_sched["total_annual_depreciation_base"]), True),
            ])
            self._add_styled_table(
                [self._t("CLASSE LEGAL", "STATUTORY CLASS"), self._t("TAXA", "RATE"), self._t("VIDA ÚTIL", "USEFUL LIFE"), self._t("VALOR BRUTO", "GROSS VALUE"), self._t("QUOTA ANUAL", "ANNUAL DEP.")],
                dep_rows,
                col_widths_cm=[6.2, 2.0, 2.4, 3.7, 3.7],
                right_align_cols={1, 3, 4},
                font_pt=8.0,
            )

        cf_doc = self.data.cash_flows or {}
        rev_y1_doc = self._num((cf_doc.get("revenue") or [0, 0])[1] if len(cf_doc.get("revenue") or []) > 1 else assump.get("annual_revenue_year1"), 0.0)
        cc_doc = compute_cost_center_analytics(
            self.data.cost_items,
            annual_revenue_y1=rev_y1_doc,
            fallback_capex=capex_val,
            fallback_opex=opex_val or self._num(assump.get("opex_annual"), 0.0),
            language=self.lang,
        )
        if cc_doc.get("centers"):
            self._add_subhead(self._t("Contabilidade Analítica por Centros de Custos", "Analytical Accounting by Cost Center"))
            cc_rows = [
                [
                    c["label"],
                    c["nature_label"],
                    self._money(c["capex_base"]),
                    f"{c['capex_share_pct']:.1f}%",
                    self._money(c["opex_base"]),
                    f"{c['opex_share_pct']:.1f}%",
                ]
                for c in cc_doc["centers"]
            ]
            self._add_styled_table(
                [self._t("CENTRO DE CUSTOS", "COST CENTER"), self._t("NATUREZA", "NATURE"), "CAPEX", "CAPEX %", "OPEX", "OPEX %"],
                cc_rows,
                col_widths_cm=[5.6, 3.4, 3.0, 1.5, 3.0, 1.5],
                right_align_cols={2, 3, 4, 5},
                font_pt=7.8,
            )
            self._add_insight_box(
                self._t("Margem de Contribuição Analítica (Ano 1)", "Year-1 Analytical Contribution Margin"),
                self._t(
                    f"Custos directos absorvem {cc_doc['direct_share_pct']:.1f}% do OPEX ({self._money(cc_doc['direct_opex_base'])}), apurando Margem de Contribuição de {self._money(cc_doc['contribution_margin_base'])} ({cc_doc['contribution_margin_pct']:.1f}% das vendas).",
                    f"Direct operating costs absorb {cc_doc['direct_share_pct']:.1f}% of OPEX ({self._money(cc_doc['direct_opex_base'])}), leaving a Contribution Margin of {self._money(cc_doc['contribution_margin_base'])} ({cc_doc['contribution_margin_pct']:.1f}% of sales).",
                ),
            )
        self.doc.add_page_break()

    def _build_dre(self) -> None:
        cf = self.data.cash_flows or {}
        years = [y for y in cf.get("years", [0, 1, 2, 3, 4, 5]) if y > 0]
        if not years:
            years = list(range(1, (self.data.project.horizon_years or 5) + 1))

        self._add_chapter_banner(
            "IV",
            self._t(f"Demonstração de Resultados Previsional (DRE {len(years)} Anos)", f"Projected Income Statement ({len(years)}-Year P&L)"),
            self._t("Projecção de Proveitos, OPEX, EBITDA, Amortizações, Juros e Resultado Líquido", "Revenue, OPEX, EBITDA, Depreciation, Interest and Net Income Forecast"),
        )

        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        op_mod_doc = build_operational_model_summary(
            sector=self.data.project.sector,
            country=getattr(self.data.project, "country", "AO"),
            currency=self.currency,
            language=self.lang,
            assumptions=self.data.assumptions,
            cost_items=self.data.cost_items,
            cash_flows=cf,
        )
        if op_mod_doc.get("has_explicit_revenue_streams") or op_mod_doc.get("has_explicit_opex_items") or op_mod_doc.get("macro_tier") == "quaternary":
            self._add_subhead(
                self._t(
                    "Modelo Financeiro Operacional — Fontes de Receita & OPEX Estruturado",
                    "Operational Financial Model — Revenue Streams & Structured OPEX",
                )
            )
            rev_doc_rows = [
                [
                    st["name"],
                    st["billing_model"],
                    self._money(st["annual_amount_base"]) if st["enabled"] else self._t("Excluída por Norma", "Excluded"),
                    f"{st['share_pct']:.1f}%",
                ]
                for st in (op_mod_doc.get("revenue_streams") or [])
            ]
            if rev_doc_rows:
                self._add_styled_table(
                    [self._t("FONTE DE RECEITA", "REVENUE STREAM"), self._t("MODELO", "BILLING"), self._t("ANO 1", "YR 1"), "PESO %"],
                    rev_doc_rows,
                    col_widths_cm=[6.5, 5.5, 4.0, 2.0],
                    right_align_cols={2, 3},
                    font_pt=7.8,
                )
            if op_mod_doc.get("regulatory_notes"):
                self._add_insight_box(
                    self._t("Enquadramento Normativo das Receitas", "Revenue Regulatory Compliance"),
                    " · ".join(op_mod_doc["regulatory_notes"]),
                )
            opx_doc_rows = []
            for grp in op_mod_doc.get("opex_groups") or []:
                opx_doc_rows.append([
                    (grp["label"].upper(), True),
                    (self._t("Subtotal do bloco", "Group subtotal"), True),
                    (self._money(grp["total_base"]), True),
                    (f"{grp['share_pct']:.1f}%", True),
                ])
                for si in grp.get("items") or []:
                    opx_doc_rows.append(["", f"• {si['label']}", self._money(si["annual_amount_base"]), f"{si['share_pct']:.1f}%"])
            if opx_doc_rows:
                self._add_styled_table(
                    [self._t("BLOCO OPEX", "OPEX GROUP"), self._t("SUB-RUBRICA", "SUB-ITEM"), self._t("ANO 1", "YR 1"), "OPEX %"],
                    opx_doc_rows,
                    col_widths_cm=[4.8, 7.6, 3.8, 1.8],
                    right_align_cols={2, 3},
                    font_pt=7.8,
                )

        def _series(key: str) -> list[float]:
            raw = cf.get(key, [])
            full_years = cf.get("years", [])
            out = []
            for y in years:
                idx = full_years.index(y) if y in full_years else y
                out.append(float(raw[idx]) if idx < len(raw) else 0.0)
            return out

        rev = _series("revenue")
        opx = _series("opex")
        ebitda = _series("ebitda")
        depr = _series("depreciation")
        ebit = _series("ebit")
        interest = _series("interest")
        ebt = _series("ebt")
        tax = _series("tax")
        net = _series("net_income")

        yr_lbl = self._t("ANO", "YR")
        yr_slices = [list(range(len(years)))[i : i + 6] for i in range(0, len(years), 6)] if len(years) > 7 else [list(range(len(years)))]
        for blk_i, idxs in enumerate(yr_slices):
            if blk_i > 0:
                self._add_subhead(
                    self._t(
                        f"DRE Previsional — Continuação (Anos {years[idxs[0]]} a {years[idxs[-1]]})",
                        f"Projected Income Statement — Continued (Years {years[idxs[0]]} to {years[idxs[-1]]})",
                    )
                )
            rows = [
                [self._t("Receitas Brutas Operacionais", "Gross Operating Revenue"), *[self._money(rev[i]) for i in idxs]],
                [self._t("(-) Custos Operacionais (OPEX)", "(-) Operating Costs (OPEX)"), *[self._money(opx[i]) for i in idxs]],
                [("(=) EBITDA", True), *[(self._money(ebitda[i]), True) for i in idxs]],
                [self._t("Margem EBITDA (%)", "EBITDA Margin (%)"), *[f"{(ebitda[i] / rev[i] * 100):.1f}%" if rev[i] else "0.0%" for i in idxs]],
                [self._t("(-) Amortizações e Depreciações", "(-) Depreciation & Amortization"), *[self._money(depr[i]) for i in idxs]],
                [(self._t("(=) EBIT (Resultado Operacional)", "(=) EBIT (Operating Profit)"), True), *[(self._money(ebit[i]), True) for i in idxs]],
                [self._t("(-) Juros Financeiros", "(-) Financial Interest"), *[self._money(interest[i]) for i in idxs]],
                [self._t("(=) Resultado Antes de Impostos (EBT)", "(=) Earnings Before Taxes (EBT)"), *[self._money(ebt[i]) for i in idxs]],
                [self._t("(-) Imposto sobre Rendimentos", "(-) Corporate Income Tax"), *[self._money(tax[i]) for i in idxs]],
                [(self._t("(=) RESULTADO LÍQUIDO", "(=) NET INCOME"), True), *[(self._money(net[i]), True) for i in idxs]],
            ]
            c_len = len(idxs)
            label_w = 5.0
            col_w = round((18.0 - label_w) / max(1, c_len), 2)
            self._add_styled_table(
                [self._t(f"RUBRICA ({self.currency})", f"LINE ITEM ({self.currency})"), *[f"{yr_lbl} {years[i]}" for i in idxs]],
                rows,
                col_widths_cm=[label_w, *[col_w] * c_len],
                right_align_cols=set(range(1, c_len + 1)),
                font_pt=7.5 if c_len <= 5 else 7.0,
            )
        self._add_signatory_compliance_box("dre")
        from app.infrastructure.docx.docx_charts import render_dre_chart_png

        tot_rev = sum(rev)
        tot_eb = sum(ebitda)
        tot_ni = sum(net)
        m_eb_avg = (tot_eb / tot_rev * 100.0) if tot_rev > 0 else 0.0
        m_ni_last = (net[-1] / rev[-1] * 100.0) if rev and rev[-1] else 0.0
        self._add_insight_box(
            self._t("Leitura Analítica da DRE Previsional", "Income Statement Analytical Reading"),
            self._t(
                f"Ao longo dos {len(years)} exercícios, o projecto acumula {self._money(tot_rev)} de receitas e "
                f"{self._money(tot_eb)} de EBITDA (margem média de {m_eb_avg:.1f}%), gerando Lucro Líquido acumulado de "
                f"{self._money(tot_ni)} (margem líquida de {m_ni_last:.1f}% no Ano {years[-1]}).",
                f"Over {len(years)} fiscal years, cumulative revenue reaches {self._money(tot_rev)} and cumulative EBITDA reaches "
                f"{self._money(tot_eb)} (average margin {m_eb_avg:.1f}%), generating cumulative Net Income of "
                f"{self._money(tot_ni)} ({m_ni_last:.1f}% net margin in Year {years[-1]}).",
            ),
        )
        dre_png = render_dre_chart_png(
            years=[int(y) for y in years],
            revenue=[v * float(self.data.exchange_rate or 1.0) for v in rev],
            opex=[v * float(self.data.exchange_rate or 1.0) for v in opx],
            ebitda=[v * float(self.data.exchange_rate or 1.0) for v in ebitda],
            currency=self.currency,
            primary_hex=self.primary_hex,
            accent_hex=self.accent_hex,
            language=self.lang,
        )
        self._add_chart_image(
            dre_png,
            self._t("Gráfico 1 — Evolução anual de Receita, OPEX e EBITDA.", "Chart 1 — Annual Revenue, OPEX and EBITDA Evolution."),
        )

    def _build_cashflow_and_dscr(self) -> None:
        cf = self.data.cash_flows or {}
        years = cf.get("years") or list(range(0, (self.data.project.horizon_years or 5) + 1))
        n_cols = len(years)
        accounting_std = self._t(self._country_profile["accounting_pt"], self._country_profile["accounting_en"], self._country_profile.get("accounting_fr"))

        def _series(key: str) -> list[float]:
            raw = cf.get(key, [])
            return [self._num(raw[i]) if i < len(raw) and raw[i] is not None else 0.0 for i in range(n_cols)]

        cfads = _series("cfads")
        fcf = _series("free_cash_flow")
        fcfe = _series("fcfe")
        ds = _series("debt_service")
        cum = _series("cumulative_fcf")
        dscr_raw = cf.get("dscr_annual") or []
        dscr_cells = [f"{float(dscr_raw[i]):.2f}x" if (i < len(dscr_raw) and dscr_raw[i] is not None) else ("—" if i == 0 else "N/A") for i in range(n_cols)]

        self._add_chapter_banner(
            "V",
            self._t(f"Fluxos de Caixa (FCFF/FCFE), DSCR & Balanço ({accounting_std})", f"Cash Flows (FCFF/FCFE), DSCR & Balance Sheet ({accounting_std})"),
            self._t("Mapa de Tesouraria, Cobertura Bancária e Equilíbrio Patrimonial", "Treasury Schedule, Debt Service Coverage and Financial Position"),
        )
        yr_lbl = self._t("ANO", "YR")
        cf_slices = [list(range(n_cols))[i : i + 6] for i in range(0, n_cols, 6)] if n_cols > 7 else [list(range(n_cols))]
        for blk_i, idxs in enumerate(cf_slices):
            if blk_i > 0:
                self._add_subhead(
                    self._t(
                        f"Fluxos de Caixa (FCFF/FCFE) — Anos {years[idxs[0]]} a {years[idxs[-1]]}",
                        f"Cash Flows (FCFF/FCFE) — Years {years[idxs[0]]} to {years[idxs[-1]]}",
                    )
                )
            rows = [
                [self._t("(=) CFADS Operacional", "(=) Operating CFADS"), *[self._money(cfads[i]) for i in idxs]],
                [self._t("(-) Serviço da Dívida", "(-) Debt Service"), *[self._money(ds[i]) for i in idxs]],
                [(self._t("(=) Fluxo Livre (FCFF)", "(=) Free Cash Flow (FCFF)"), True), *[(self._money(fcf[i]), True) for i in idxs]],
                [self._t("(=) Fluxo Accionista (FCFE)", "(=) Equity Cash Flow (FCFE)"), *[self._money(fcfe[i]) for i in idxs]],
                [(self._t("(=) FCFF Acumulado", "(=) Cumulative FCFF"), True), *[(self._money(cum[i]), True) for i in idxs]],
                [(self._t("DSCR Anual (>= 1,20x)", "Annual DSCR (>= 1.20x)"), True), *[(dscr_cells[i], True) for i in idxs]],
            ]
            c_len = len(idxs)
            label_w = 4.0 if c_len <= 6 else 3.4
            col_w = round((18.0 - label_w) / max(1, c_len), 2)
            self._add_styled_table(
                [self._t("FLUXO", "CASH FLOW"), *[f"{yr_lbl} {years[i]}" for i in idxs]],
                rows,
                col_widths_cm=[label_w, *[col_w] * c_len],
                right_align_cols=set(range(1, c_len + 1)),
                font_pt=7.0 if c_len <= 6 else 6.0,
            )
        from app.infrastructure.docx.docx_charts import render_cashflow_dscr_png

        valid_d = [float(x) for x in dscr_raw if x is not None]
        d_txt = (
            self._t(
                f"DSCR mínimo de {min(valid_d):.2f}x (média {sum(valid_d)/len(valid_d):.2f}x)",
                f"minimum DSCR of {min(valid_d):.2f}x (average {sum(valid_d)/len(valid_d):.2f}x)",
            )
            if valid_d
            else self._t("sem encargos de dívida", "no debt service obligations")
        )
        self._add_insight_box(
            self._t("Leitura da Tesouraria (FCFF / CFADS / DSCR)", "Treasury Analytical Reading (FCFF / CFADS / DSCR)"),
            self._t(
                f"O saldo acumulado de FCFF encerra em {self._money(cum[-1] if cum else 0.0)}, com {d_txt} face ao serviço da dívida.",
                f"Cumulative FCFF closes at {self._money(cum[-1] if cum else 0.0)}, recording {d_txt} against total debt service.",
            ),
        )
        cf_png = render_cashflow_dscr_png(
            years=[int(y) for y in years],
            fcf=[v * float(self.data.exchange_rate or 1.0) for v in fcf],
            cumulative=[v * float(self.data.exchange_rate or 1.0) for v in cum],
            dscr_vals=[float(dscr_raw[i]) if (i < len(dscr_raw) and dscr_raw[i] is not None) else None for i in range(n_cols)],
            currency=self.currency,
            primary_hex=self.primary_hex,
            accent_hex=self.accent_hex,
            language=self.lang,
        )
        self._add_chart_image(
            cf_png,
            self._t(
                "Gráfico 2 — Fluxo de Caixa Livre (FCFF) anual e curva acumulada de Payback.",
                "Chart 2 — Annual Free Cash Flow (FCFF) and Cumulative Payback Curve.",
            ),
        )

        # Balanço Previsional
        bs_list = cf.get("balance_sheet") or []
        if bs_list:
            self._add_subhead(self._t(f"Balanço Previsional Consolidado ({accounting_std})", f"Projected Balance Sheet ({accounting_std})"))
            bs_cols = len(bs_list)
            bs_slices = [list(range(bs_cols))[i : i + 6] for i in range(0, bs_cols, 6)] if bs_cols > 7 else [list(range(bs_cols))]
            for blk_i, idxs in enumerate(bs_slices):
                if blk_i > 0:
                    self._add_subhead(
                        self._t(
                            f"Balanço Previsional — Continuação (Anos {bs_list[idxs[0]].get('year', idxs[0])} a {bs_list[idxs[-1]].get('year', idxs[-1])})",
                            f"Balance Sheet — Continued (Years {bs_list[idxs[0]].get('year', idxs[0])} to {bs_list[idxs[-1]].get('year', idxs[-1])})",
                        )
                    )
                bs_rows = [
                    [self._t("Ativo Não Corrente Líquido", "Net Non-Current Assets"), *[self._money(bs_list[i].get("non_current_net", 0)) for i in idxs]],
                    [self._t("Ativo Corrente (Stock/Cli/Caixa)", "Current Assets (Inventory/AR/Cash)"), *[self._money(bs_list[i].get("current_assets", 0)) for i in idxs]],
                    [(self._t("TOTAL DO ATIVO", "TOTAL ASSETS"), True), *[(self._money(bs_list[i].get("total_assets", 0)), True) for i in idxs]],
                    [self._t("Capital Próprio Total", "Total Equity"), *[self._money(bs_list[i].get("total_equity", 0)) for i in idxs]],
                    [self._t("Passivo L/P (Dívida Bancária)", "Long-Term Debt"), *[self._money(bs_list[i].get("debt_long_term", 0)) for i in idxs]],
                    [self._t("Passivo Corrente", "Current Liabilities"), *[self._money(bs_list[i].get("current_liabilities", 0)) for i in idxs]],
                    [(self._t("TOTAL CAP. PRÓPRIO + PASSIVO", "TOTAL EQUITY & LIABILITIES"), True), *[(self._money(bs_list[i].get("total_equity_and_liabilities", 0)), True) for i in idxs]],
                ]
                c_len = len(idxs)
                bs_lw = 4.2 if c_len <= 6 else 3.5
                bs_cw = round((18.0 - bs_lw) / max(1, c_len), 2)
                self._add_styled_table(
                    [self._t("BALANÇO", "BALANCE SHEET"), *[f"{yr_lbl} {bs_list[i].get('year', i)}" for i in idxs]],
                    bs_rows,
                    col_widths_cm=[bs_lw, *[bs_cw] * c_len],
                    right_align_cols=set(range(1, c_len + 1)),
                    font_pt=7.0 if c_len <= 6 else 6.0,
                )
        self._add_signatory_compliance_box("balanco")

    def _build_risk_analysis(self) -> None:
        mc = (self.data.monte_carlo or {}).get("results", {}) if isinstance(self.data.monte_carlo, dict) else {}
        sens = (self.data.sensitivity or {}).get("results", {}) if isinstance(self.data.sensitivity, dict) else {}
        if not mc and not sens:
            return
        self._add_chapter_banner(
            "VI",
            self._t("Análise de Risco (Monte Carlo & Sensibilidade)", "Risk Analysis (Monte Carlo & Sensitivity)"),
            self._t("Resultados Estocásticos e Impacto de Variáveis Críticas", "Stochastic Outcomes and Critical Variable Stress Testing"),
        )
        if mc:
            stats = mc.get("statistics", {})
            pct = mc.get("percentiles", {})
            prob = mc.get("probability_npv_positive", 0.0)
            self._add_styled_table(
                [self._t("MÉTRICA MONTE CARLO", "MONTE CARLO METRIC"), self._t("VALOR APURADO", "COMPUTED VALUE")],
                [
                    [self._t("Probabilidade de VPL > 0", "Probability of NPV > 0"), f"{self._num(prob):.1f}%"],
                    [self._t("VPL Médio", "Mean NPV"), self._money(stats.get("mean"))],
                    [self._t("Mediana (P50)", "Median (P50)"), self._money(pct.get("p50"))],
                    [self._t("Percentil 5% (P5)", "5th Percentile (P5)"), self._money(pct.get("p5"))],
                    [self._t("Percentil 95% (P95)", "95th Percentile (P95)"), self._money(pct.get("p95"))],
                ],
                col_widths_cm=[9.0, 9.0],
                right_align_cols={1},
            )
        tornado = sens.get("tornado_npv", []) if isinstance(sens, dict) else []
        if tornado:
            self._add_subhead(self._t("Análise de Sensibilidade Tornado (Impacto no VPL)", "Tornado Sensitivity Analysis (NPV Impact)"))
            t_rows = [
                [
                    row.get("label", row.get("key", self._t("Variável", "Variable"))),
                    self._money(row.get("low_npv")),
                    self._money(row.get("high_npv")),
                    self._money(row.get("impact")),
                ]
                for row in tornado[:6]
            ]
            self._add_styled_table(
                [self._t("VARIÁVEL DE CHOQUE", "SHOCK VARIABLE"), self._t("VPL CENÁRIO BAIXO", "DOWNSIDE NPV"), self._t("VPL CENÁRIO ALTO", "UPSIDE NPV"), self._t("AMPLITUDE IMPACTO", "IMPACT SPREAD")],
                t_rows,
                col_widths_cm=[6.0, 4.0, 4.0, 4.0],
                right_align_cols={1, 2, 3},
            )

    def _build_bankable_manual_summary(self) -> None:
        from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics
        from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
        from app.domain.enums.report_deliverable import ReportDeliverable

        diag = self.data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
            sector=self.data.project.sector,
            dossier=getattr(self.data.project, "bankable_dossier", None),
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            cost_items=self.data.cost_items,
            province=getattr(self.data.project, "company_province", None),
        )
        op_drivers = (self.data.assumptions or {}).get("operational_drivers") if isinstance(self.data.assumptions, dict) else None
        skpis = compute_sector_specific_kpis(
            self.data.project.sector,
            op_drivers,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            currency=self.currency,
            language=self.lang,
        ) or self.data.sector_kpis or []
        deliv = ReportDeliverable.resolve(getattr(self.data, "deliverable_format", None)).meta(self.lang)
        deliv_lbl = deliv.get(f"label_{self.lang}") or self._t(deliv["label_pt"], deliv["label_en"], deliv.get("label_fr"))

        self._add_chapter_banner(
            "VIII",
            self._t("Diagnóstico Bancável (A–F), ESG & KPIs do Sector", "Bankable Diagnostic (A–F), ESG & Sector KPIs"),
            self._t(f"Padrão IFC / AfDB / {self._country_name} — {deliv_lbl}", f"IFC / AfDB / {self._country_name} Standard — {deliv_lbl}"),
        )

        comm = diag.get("commercial") or {}
        tech = diag.get("technical") or {}
        oper = diag.get("operational") or {}
        gov = diag.get("governance") or {}
        esg = diag.get("esg") or {}
        fin = diag.get("financial") or {}
        diag_rows = [
            [
                self._t("A. Viabilidade Comercial", "A. Commercial Viability"),
                self._t(
                    f"TAM/SAM/SOM: {self._money(comm.get('tam_aoa'))} / {self._money(comm.get('sam_aoa'))} / {self._money(comm.get('som_aoa'))} · Quota: {float(comm.get('market_share_pct', 0)):.2f}% · CAGR: {float(comm.get('cagr_pct', 0)):.2f}%",
                    f"TAM/SAM/SOM: {self._money(comm.get('tam_aoa'))} / {self._money(comm.get('sam_aoa'))} / {self._money(comm.get('som_aoa'))} · Share: {float(comm.get('market_share_pct', 0)):.2f}% · CAGR: {float(comm.get('cagr_pct', 0)):.2f}%",
                ),
            ],
            [
                self._t("B. Viabilidade Técnica", "B. Technical Viability"),
                self._t(
                    f"Utilização Capacidade: {float(tech.get('utilization_pct', 0)):.1f}% · Prontidão Infraestrutura: {float(tech.get('infra_readiness_pct', 100)):.0f}% · Distância: {float(tech.get('distance_to_market_km', 0)):.1f} km",
                    f"Capacity Utilization: {float(tech.get('utilization_pct', 0)):.1f}% · Infra Readiness: {float(tech.get('infra_readiness_pct', 100)):.0f}% · Market Distance: {float(tech.get('distance_to_market_km', 0)):.1f} km",
                ),
            ],
            [
                self._t("C. Viabilidade Operacional", "C. Operational Viability"),
                self._t(
                    f"Trabalhadores: {int(oper.get('workers_count', 12))} · Produtividade: {float(oper.get('productivity_per_worker', 0)):,.1f} un/trab · Lead Time: {float(oper.get('lead_time_days', 5)):.1f} dias",
                    f"Headcount: {int(oper.get('workers_count', 12))} · Productivity: {float(oper.get('productivity_per_worker', 0)):,.1f} u/worker · Lead Time: {float(oper.get('lead_time_days', 5)):.1f} days",
                ),
            ],
            [
                self._t("D. Bancabilidade DSCR", "D. DSCR Bankability"),
                self._t(
                    f"Meta DSCR Bancável > {float(fin.get('dscr_bankable_target', 1.25)):.2f}x · Conformidade: {'Cumpre' if fin.get('dscr_bankable_compliant') else 'Requer Ajuste'}",
                    f"Bankable DSCR Target > {float(fin.get('dscr_bankable_target', 1.25)):.2f}x · Compliance: {'Compliant' if fin.get('dscr_bankable_compliant') else 'Adjustment Required'}",
                ),
            ],
            [
                self._t("E. Governação Corporativa", "E. Corporate Governance"),
                self._t(
                    f"Conselho: {'Sim' if gov.get('has_board') else 'Não'} ({int(gov.get('directors_count', 3))} adm.) · Auditoria: {'Sim' if gov.get('has_audit') else 'Não'} · Score: {float(gov.get('governance_score_pct', 100)):.0f}%",
                    f"Board: {'Yes' if gov.get('has_board') else 'No'} ({int(gov.get('directors_count', 3))} directors) · Audit: {'Yes' if gov.get('has_audit') else 'No'} · Score: {float(gov.get('governance_score_pct', 100)):.0f}%",
                ),
            ],
            [
                self._t("F. ESG (Ambiente/Social/Gov)", "F. ESG (Environment/Social/Gov)"),
                self._t(
                    f"CO2: {float(esg.get('co2_tons_year', 0)):,.0f} t/ano · Água: {float(esg.get('water_consumption_m3_year', 0)):,.0f} m3 · Empregos: {int(esg.get('jobs_created', 12))} (Mulheres {float(esg.get('women_pct', 0)):.0f}% · Jovens {float(esg.get('youth_pct', 0)):.0f}%) · Score ESG: {float(esg.get('esg_score_pct', 0)):.0f}%",
                    f"CO2: {float(esg.get('co2_tons_year', 0)):,.0f} t/yr · Water: {float(esg.get('water_consumption_m3_year', 0)):,.0f} m3 · Jobs: {int(esg.get('jobs_created', 12))} (Women {float(esg.get('women_pct', 0)):.0f}% · Youth {float(esg.get('youth_pct', 0)):.0f}%) · ESG Score: {float(esg.get('esg_score_pct', 0)):.0f}%",
                ),
            ],
        ]
        self._add_styled_table(
            [self._t("DOMÍNIO BANCÁVEL (A–F)", "BANKABLE DOMAIN (A–F)"), self._t("INDICADORES CALCULADOS & PRONTIDÃO", "COMPUTED INDICATORS & READINESS")],
            diag_rows,
            col_widths_cm=[5.5, 12.5],
        )

        if skpis:
            self._add_subhead(self._t("KPIs Específicos do Sector (Manual Profissional)", "Sector-Specific KPIs (Professional Standard)", "KPI Sectoriels Spécifiques (Standard Professionnel)"))
            sk_rows = [
                [
                    str(item.get("label_fr") if (self.lang == "fr" and item.get("label_fr")) else self._t(item.get("label_pt") or item.get("key"), item.get("label_en") or item.get("label_pt") or item.get("key"))),
                    f"{item.get('value'):,.2f} {item.get('unit')}" if isinstance(item.get("value"), (int, float)) else str(item.get("value") or "—"),
                    str(item.get("formula") or ""),
                ]
                for item in skpis
            ]
            self._add_styled_table(
                [self._t("KPI SECTORIAL", "SECTOR KPI", "KPI SECTORIEL"), self._t("VALOR", "VALUE", "VALEUR"), self._t("FÓRMULA / CRITÉRIO", "FORMULA / CRITERION", "FORMULE / CRITÈRE")],
                sk_rows,
                col_widths_cm=[5.5, 5.0, 7.5],
            )

        ppp_ctx = extract_ppp_cba_context(
            indicators_summary=self.data.indicators_summary,
            cash_flows=self.data.cash_flows,
            assumptions=self.data.assumptions,
            sector=self.data.project.sector,
            promoter_type=getattr(self.data.project, "promoter_type", None),
        )
        if ppp_ctx:
            self._add_subhead(self._t("Análise Custo-Benefício Económico-Social (CBA) & Estrutura PPP", "Economic & Social Cost-Benefit Analysis (CBA) & PPP Structure", "Analyse Coûts-Avantages Économique et Sociale (ACA) & Structure PPP"))
            eirr_txt = f"{ppp_ctx['eirr']:.2f}%" if ppp_ctx.get("eirr") is not None else "N/A"
            vfm_txt = (
                f"{ppp_ctx['vfm_savings_pct']:+.2f}% vs PSC"
                if ppp_ctx.get("vfm_savings_pct") is not None
                else self._t("N/A (Não PPP)", "N/A (Non-PPP)", "N/A (Hors PPP)")
            )
            prom_lbl = self._t(ppp_ctx["promoter_label_pt"], ppp_ctx["promoter_label_en"], ppp_ctx.get("promoter_label_fr"))
            cba_rows = [
                [self._t("Tipologia do Promotor", "Sponsor Type"), prom_lbl, self._t("Enquadramento Institucional", "Institutional Classification")],
                [self._t("ENPV (VAL Social 10%)", "ENPV (Social NPV @ 10%)"), self._money(ppp_ctx.get("enpv") or 0.0), "AfDB / World Bank: > 0"],
                [self._t("EIRR & Rácio BCR", "EIRR & BCR Ratio"), f"{eirr_txt} · {float(ppp_ctx.get('bcr') or 0.0):.2f}x", "EIRR >= 10.0% · BCR >= 1.00x"],
                ["Value for Money (VfM)", vfm_txt, self._t("Eficiência PPP vs Comparador PSC", "PPP Efficiency vs Public Sector Comparator (PSC)")],
                [self._t("Subvenção VGF / Cap. Priv. Líq.", "VGF Grant / Net Private Capex"), f"{self._money(ppp_ctx['vgf_grant_amount'])} / {self._money(ppp_ctx['net_private_investment'])}", self._t("Viability Gap Funding + Invest. Líquido", "Viability Gap Funding + Net Private Investment")],
                [self._t("Faseamento Construção (EPC)", "Construction Phase (EPC)"), f"{int(ppp_ctx['construction_years'])} {self._t('Ano(s)', 'Year(s)')}", self._t("Período de carência até operação", "Construction grace period prior to COD")],
            ]
            self._add_styled_table(
                [self._t("INDICADOR ECONÓMICO / PPP", "ECONOMIC / PPP INDICATOR"), self._t("VALOR APURADO", "COMPUTED VALUE"), self._t("CRITÉRIO AfDB / BANCO MUNDIAL", "AfDB / WORLD BANK CRITERION")],
                cba_rows,
                col_widths_cm=[5.8, 5.2, 7.0],
                font_pt=8.5,
            )

    def _build_vuiff_framework_sections(self) -> None:
        from app.domain.catalog.vuiff_framework import compute_vuiff_assessment

        vu = compute_vuiff_assessment(
            project=self.data.project,
            assumptions=self.data.assumptions,
            indicators_summary=self.data.indicators_summary,
            cash_flows=self.data.cash_flows,
            cost_items=self.data.cost_items,
            bankable_diagnostics=self.data.bankable_diagnostics,
            monte_carlo=self.data.monte_carlo,
            ine_import_context=self.data.ine_import_context,
            language=self.lang,
        )
        v_idx = vu["vuiff_index"]
        v_bnk = vu["banking"]
        v_inv = vu["investment"]
        st = vu["strategic_alignment"]

        self._add_chapter_banner(
            "VUIFF",
            self._t("Metodologia Universal VUIFF v1.0 (22 Capítulos · Score 0–100)", "Universal VUIFF v1.0 Methodology (22 Chapters · Score 0–100)"),
            self._t(
                "PESTEL, Governança, Legal/PPPs, Bancos (MIRR/LLCR/ICR), Doadores & Índice Universal de Viabilidade",
                "PESTEL, Governance, Legal/PPPs, Banking (MIRR/LLCR/ICR), Donors & Universal Feasibility Index",
            ),
        )

        self._add_subhead(self._t("Enquadramento Estratégico (ODS / Agenda 2063 / SADC) & Análise PESTEL", "Strategic Alignment (SDGs / Agenda 2063 / SADC) & PESTEL Analysis"))
        p_rows = [[dim, txt] for dim, txt in vu["pestel"]]
        p_rows.append([self._t("ODS / Agenda 2063 / SADC", "SDGs / Agenda 2063 / SADC"), f"{st['national_strategy']} · {', '.join(st['sdgs'])}"])
        self._add_styled_table(
            [self._t("DIMENSÃO", "DIMENSION"), self._t("ANÁLISE CONTEXTUAL VUIFF", "VUIFF CONTEXTUAL ANALYSIS")],
            p_rows,
            col_widths_cm=[4.8, 13.2],
            font_pt=8.2,
        )

        self._add_subhead(self._t("Estudo Institucional, Governança (Anti-Corrupção) & Enquadramento Legal", "Institutional Study, Governance (Anti-Corruption) & Legal Framework"))
        gov_p = self._t("Governança", "Governance")
        gl_rows = [[f"{gov_p} · {k}", v] for k, v in vu["institutional_governance"]]
        gl_rows += [[f"Legal · {k}", v] for k, v in vu["legal_regulatory"]]
        self._add_styled_table(
            [self._t("PILAR INSTITUCIONAL / LEGAL", "INSTITUTIONAL / LEGAL PILLAR"), self._t("ESPECIFICAÇÃO E CONFORMIDADE", "SPECIFICATION & COMPLIANCE")],
            gl_rows,
            col_widths_cm=[5.2, 12.8],
            font_pt=8.2,
        )

        self._add_subhead(self._t("Avaliação para Bancos & Investimento (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Garantias)", "Banking & Investment Appraisal (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Collateral)"))
        mirr_s = f"{v_inv['mirr']:.2f}%" if v_inv.get("mirr") is not None else "N/A"
        llcr_s = f"{v_bnk['llcr']:.2f}x" if v_bnk.get("llcr") is not None else "N/A"
        icr_s = f"{v_bnk['icr_min']:.2f}x" if v_bnk.get("icr_min") is not None else "N/A"
        coll_s = f"{v_bnk['collateral_coverage']:.2f}x" if v_bnk.get("collateral_coverage") is not None else "N/A"
        bnk_rows = [
            [self._t("MIRR (TIR Modificada) & EVA Médio", "MIRR (Modified IRR) & Avg EVA"), f"MIRR {mirr_s} · EVA {self._money(v_inv.get('eva_avg') or 0.0)}", "MIT / UNIDO: MIRR > WACC"],
            [self._t("DSCR Mínimo / Médio", "Min / Avg DSCR"), f"{v_bnk.get('dscr_min') or 'N/A'}x / {v_bnk.get('dscr_avg') or 'N/A'}x", ">= 1.25x (IFC/AfDB)"],
            ["LLCR (Loan Life Coverage Ratio)", llcr_s, ">= 1.25x"],
            [self._t("ICR Mínimo (EBIT / Juros)", "Min ICR (EBIT / Interest)"), icr_s, ">= 2.00x"],
            [self._t("Debt Capacity & Collateral Coverage", "Debt Capacity & Collateral Coverage"), f"{self._money(v_bnk.get('debt_capacity') or 0.0)} · {coll_s}", self._t("Garantias >= 1.20x", "Collateral >= 1.20x")],
        ]
        self._add_styled_table(
            [self._t("INDICADOR BANCÁRIO VUIFF", "VUIFF BANKING INDICATOR"), self._t("VALOR APURADO", "COMPUTED VALUE"), self._t("REFERÊNCIA", "BENCHMARK")],
            bnk_rows,
            col_widths_cm=[5.8, 6.4, 5.8],
            font_pt=8.2,
        )

        self._add_subhead(self._t("Matriz de 9 Riscos, Sensibilidade (±10/20%/Inflação/Câmbio) & 4 Cenários IFC (incl. Stress)", "9-Risk Matrix, Sensitivity (±10/20%/Inflation/FX) & 4 IFC Scenarios (incl. Stress)"))
        sc_rows = [
            [
                sc["name"],
                sc["assumptions"],
                self._money(sc["npv"]),
                f"{sc['irr']:.2f}%" if sc.get("irr") is not None else "< 0%",
                sc["verdict"],
            ]
            for sc in vu["scenarios_4"]
        ]
        self._add_styled_table(
            [self._t("CENÁRIO IFC", "IFC SCENARIO"), self._t("PREMISSAS", "ASSUMPTIONS"), "NPV", "IRR", self._t("PARECER", "OPINION")],
            sc_rows,
            col_widths_cm=[3.4, 6.0, 3.6, 2.2, 2.8],
            font_pt=8.0,
        )

        self._add_subhead(self._t("Avaliação Social & Doadores / Cooperação Internacional", "Social Appraisal & Donors / International Cooperation"))
        don_rows = [[k, v, e] for k, v, e in vu["donor_cooperation"]]
        self._add_styled_table(
            [self._t("PILAR DE COOPERAÇÃO", "COOPERATION PILLAR"), self._t("EVIDÊNCIA", "EVIDENCE"), self._t("SUSTENTABILIDADE & SADC", "SUSTAINABILITY & SADC")],
            don_rows,
            col_widths_cm=[4.4, 6.8, 6.8],
            font_pt=8.0,
        )

        self._add_subhead(self._t(
            f"Índice Universal de Viabilidade VUIFF v1.0: {v_idx['overall_score']:.1f} / 100 ({v_idx['rating']}) — {v_idx['decision']}",
            f"VUIFF v1.0 Universal Feasibility Index: {v_idx['overall_score']:.1f} / 100 ({v_idx['rating']}) — {v_idx['decision']}",
        ))
        idx_rows = [
            [pr["label"], f"{pr['weight_pct']}%", f"{pr['score']:.1f} / 100", f"{pr['weighted_points']:.2f} pts"]
            for pr in v_idx["pillars"]
        ]
        idx_rows.append([(self._t("SCORE UNIVERSAL VUIFF TOTAL", "TOTAL UNIVERSAL VUIFF SCORE"), True), "100%", f"{v_idx['overall_score']:.1f} / 100", f"{v_idx['rating']} · {v_idx['decision']}"])
        self._add_styled_table(
            [self._t("PILAR VUIFF", "VUIFF PILLAR"), self._t("PESO", "WEIGHT"), self._t("NOTA", "SCORE"), self._t("CONTRIBUIÇÃO / DECISÃO", "CONTRIBUTION / DECISION")],
            idx_rows,
            col_widths_cm=[6.2, 2.2, 3.4, 6.2],
            font_pt=8.5,
        )
        from app.infrastructure.docx.docx_charts import render_vuiff_pillars_png

        p_list = v_idx["pillars"]
        if p_list:
            best_p = max(p_list, key=lambda x: float(x.get("score") or 0.0))
            low_p = min(p_list, key=lambda x: float(x.get("score") or 0.0))
            self._add_insight_box(
                self._t("Interpretação do Score VUIFF v1.0", "VUIFF v1.0 Score Interpretation"),
                self._t(
                    f"Pontuação consolidada de {v_idx['overall_score']:.1f}/100 ({v_idx['rating']} — {v_idx['decision']}). "
                    f"Destaque máximo em {best_p['label']} ({best_p['score']:.1f}/100) e maior espaço de mitigação em {low_p['label']} ({low_p['score']:.1f}/100).",
                    f"Consolidated rating of {v_idx['overall_score']:.1f}/100 ({v_idx['rating']} — {v_idx['decision']}). "
                    f"Peak performance in {best_p['label']} ({best_p['score']:.1f}/100) and primary risk mitigation room in {low_p['label']} ({low_p['score']:.1f}/100).",
                ),
            )
            vuiff_png = render_vuiff_pillars_png(
                pillars=p_list,
                overall_score=float(v_idx["overall_score"]),
                decision=str(v_idx["decision"]),
                primary_hex=self.primary_hex,
                accent_hex=self.accent_hex,
                language=self.lang,
            )
            self._add_chart_image(
                vuiff_png,
                self._t(
                    "Gráfico 3 — Desempenho ponderado nos 8 Pilares Universais VUIFF v1.0.",
                    "Chart 3 — Weighted Performance Across the 8 VUIFF v1.0 Universal Pillars.",
                ),
            )

        if self.report_type.is_institutional_model():
            from app.domain.catalog.economic_context import (
                compute_economic_impact_metrics,
                compute_equity_valuation_metrics,
            )
            from app.domain.catalog.institutional_models import compute_institutional_dossier

            eco_doc = compute_economic_impact_metrics(
                sector=self.data.project.sector,
                product_name=getattr(self.data.project, "company_activity", None) or self.data.project.name,
                cash_flows=self.data.cash_flows,
                indicators_summary=self.data.indicators_summary,
                cost_items=self.data.cost_items,
                bankable_diagnostics=self.data.bankable_diagnostics,
                exchange_rate=float(self.data.exchange_rate or 1.0),
                language=self.lang,
            )
            eq_doc = compute_equity_valuation_metrics(
                cash_flows=self.data.cash_flows,
                indicators_summary=self.data.indicators_summary,
                assumptions=self.data.assumptions,
                exchange_rate=float(self.data.exchange_rate or 1.0),
                language=self.lang,
            )
            inst_doc = compute_institutional_dossier(
                model_code=self.report_type.value,
                project=self.data.project,
                assumptions=self.data.assumptions,
                indicators_summary=self.data.indicators_summary,
                cash_flows=self.data.cash_flows,
                vuiff_data=vu,
                economic_impact=eco_doc,
                equity_valuation=eq_doc,
                cost_items=self.data.cost_items,
                language=self.lang,
            )
            if inst_doc:
                sp_inst = inst_doc["spec"]
                self._add_subhead(inst_doc["section_title"])
                self._add_styled_table(
                    inst_doc["table_headers"],
                    inst_doc["table_rows"],
                    col_widths_cm=[4.2, 4.4, 4.2, 5.2],
                    font_pt=8.2,
                )
                self._add_insight_box(
                    self._t(
                        f"Análise Especializada — {sp_inst['short_name']} (Score {inst_doc['institutional_score']:.1f}/100 · {inst_doc['decision']})",
                        f"Specialized Institutional Appraisal — {sp_inst['short_name']} (Score {inst_doc['institutional_score']:.1f}/100 · {inst_doc['decision']})",
                    ),
                    inst_doc["commentary"].replace("<b>", "").replace("</b>", ""),
                )
                unido_d = inst_doc.get("unido_dossier")
                if unido_d:
                    self._add_subhead(self._t(f"Pacote de Investimento Inicial COMFAR ({unido_d['project_mode']})", f"COMFAR Initial Investment Package ({unido_d['project_mode']})"))
                    self._add_styled_table(
                        [self._t("COMPONENTE UNIDO", "UNIDO COMPONENT"), f"{self._t('VALOR', 'VALUE')} ({self.currency})", self._t("PESO", "WEIGHT"), self._t("COMPOSIÇÃO & OBSERVAÇÃO", "COMPOSITION & NOTES")],
                        unido_d["investment_package_rows"],
                        col_widths_cm=[5.6, 3.4, 1.5, 7.5],
                        font_pt=8.0,
                    )
                    self._add_subhead(self._t("Programa de Produção & Curva de Ramp-Up Industrial (Capacidade, OEE & Break-Even)", "Production Programme & Industrial Ramp-Up Curve (Capacity, OEE & Break-Even)"))
                    self._add_styled_table(
                        [self._t("EXERCÍCIO", "YEAR"), self._t("CAPAC.", "CAPAC."), "OEE", self._t("RECEITA", "REVENUE"), "OPEX / COGS", "EBITDA %", self._t("VS BREAK-EVEN", "VS BREAK-EVEN")],
                        unido_d["rampup_rows"],
                        col_widths_cm=[1.7, 1.5, 1.5, 3.6, 3.6, 1.9, 4.2],
                        font_pt=7.8,
                    )
                    self._add_subhead(unido_d["module6_title"])
                    self._add_styled_table(
                        [self._t("DIMENSÃO UNIDO MÓDULO 6", "UNIDO MODULE 6 DIMENSION"), self._t("VALOR / PARÂMETRO APURADO", "COMPUTED VALUE / PARAMETER"), self._t("LEITURA TÉCNICA", "TECHNICAL INTERPRETATION")],
                        unido_d["module6_rows"],
                        col_widths_cm=[5.4, 4.4, 8.2],
                        font_pt=8.0,
                    )
                    self._add_insight_box(
                        self._t("Parecer UNIDO — Greenfield vs Expansão", "UNIDO Opinion — Greenfield vs Expansion"),
                        unido_d["module6_comment"].replace("<b>", "").replace("</b>", ""),
                    )
                    self._add_subhead(self._t(
                        "Matriz de Preocupações dos 5 Participantes (UNIDO Módulo 7: 1=Muito Imp. · 2=Imp. · 3=Sec.)",
                        "5-Participant Concerns Matrix (UNIDO Module 7: 1=Very Imp. · 2=Imp. · 3=Sec.)",
                    ))
                    self._add_styled_table(
                        [self._t("CRITÉRIO", "CRITERION"), self._t("INVESTIDOR", "INVESTOR"), self._t("FINANCIADOR", "LENDER"), self._t("REGULADOR", "REGULATOR"), self._t("GARANTE", "GUARANTOR"), self._t("FORNECEDOR", "SUPPLIER"), self._t("EVIDÊNCIA", "EVIDENCE")],
                        unido_d["participants_rows"],
                        col_widths_cm=[2.7, 2.0, 2.0, 2.0, 1.9, 2.0, 5.4],
                        font_pt=7.5,
                    )
                    self._add_subhead(self._t("Estrutura WBS, Caminho Crítico CPM & Matriz de Responsabilidades UNIDO (A–G)", "WBS Structure, CPM Critical Path & UNIDO Responsibility Matrix (A–G)"))
                    self._add_styled_table(
                        [self._t("ACTIVIDADE WBS", "WBS ACTIVITY"), self._t("PRECED.", "PRED."), self._t("DURAÇÃO", "DURATION"), self._t("JANELA ES → EF", "ES → EF WINDOW"), self._t("CRÍTICO / FOLGA", "CRITICAL / SLACK"), self._t("MATRIZ UNIDO (A–G)", "UNIDO MATRIX (A–G)")],
                        unido_d["cpm_wbs_rows"],
                        col_widths_cm=[4.4, 1.5, 1.8, 2.8, 2.7, 4.8],
                        font_pt=7.5,
                    )
                    self._add_subhead(self._t("Auditoria Automática dos 12 Alertas Clássicos do Avaliador UNIDO (Caveats)", "Automated Audit of the 12 Classic UNIDO Appraiser Alerts (Caveats)"))
                    self._add_styled_table(
                        [self._t("ALERTA CLÁSSICO UNIDO", "CLASSIC UNIDO ALERT"), self._t("EVIDÊNCIA QUANTITATIVA", "QUANTITATIVE EVIDENCE"), self._t("ESTADO", "STATUS"), self._t("ACÇÃO PREVENTIVA", "PREVENTIVE ACTION")],
                        unido_d["caveats_12_rows"],
                        col_widths_cm=[4.7, 4.1, 1.9, 7.3],
                        font_pt=7.8,
                    )

    def _add_signatory_compliance_box(self, statement_kind: str = "dre") -> None:
        p = self.data.project
        bd = p.bankable_dossier.get("branding") if isinstance(getattr(p, "bankable_dossier", None), dict) else {}
        db = getattr(self.data, "branding", None)
        merged = {**(bd if isinstance(bd, dict) else {}), **(db if isinstance(db, dict) else {})}
        sig = extract_signatory_profile(
            merged,
            country_code=getattr(p, "country", "AO"),
            project_mode=getattr(p, "project_mode", "greenfield"),
            fallback_rep_name=getattr(p, "rep_full_name", "") or getattr(p, "owner_name", "") or "",
            fallback_rep_role=getattr(p, "rep_role", "") or "",
            lang=self.lang,
        )
        rows = build_statement_signatory_rows(sig, lang=self.lang, statement_kind=statement_kind)
        body_parts = [f"{rows['tech_title']} · {rows['reg_line']}"]
        if rows.get("eng_line"):
            body_parts.append(rows["eng_line"])
        if rows.get("joint_seal_badge"):
            body_parts.append(f"✓ {rows['joint_seal_badge']}")
        if rows.get("hist_line"):
            body_parts.append(rows["hist_line"])
        body_parts.append(rows["legal_note"])
        self._add_insight_box(rows["scope_label"], "\n".join(body_parts))

    def _build_budgets_and_certification(self) -> None:
        self._build_bankable_manual_summary()
        p = self.data.project
        rep_name = p.rep_full_name or p.owner_name or self._t("Promotor Responsável", "Project Sponsor")
        rep_role = p.rep_role or self._t("Sócio-Gerente / Director Geral", "Managing Partner / CEO")
        self._add_chapter_banner(
            "VII",
            self._t("Orçamentos, Auditoria & Certificação Digital", "Budgets, Audit Trail & Digital Certification"),
            self._t("Rastreabilidade Criptográfica e Termo de Responsabilidade", "Cryptographic Traceability and Declaration of Accuracy"),
        )
        budgets = self.data.budgets or []
        if budgets:
            b_rows = [
                [
                    b.get("number") or "ORC",
                    b.get("title") or self._t("Orçamento Técnico", "Technical Budget"),
                    self._money(b.get("total")),
                    str(b.get("status") or self._t("Aprovado", "Approved")).upper(),
                ]
                for b in budgets
            ]
            self._add_styled_table(
                [self._t("N.º ORÇAMENTO", "BUDGET NO."), self._t("DESCRIÇÃO", "DESCRIPTION"), "TOTAL", self._t("ESTADO", "STATUS")],
                b_rows,
                col_widths_cm=[3.5, 7.5, 4.2, 2.8],
                right_align_cols={2},
                center_align_cols={3},
            )

        self._add_body(
            self._t(
                f"O promotor «{p.company_name or p.name}», representado por {rep_name} ({rep_role}), "
                f"declara sob compromisso de honra a veracidade dos dados financeiros e orçamentais apresentados. "
                f"Registos de auditoria no sistema: {self.data.audit_trail_count}.",
                f"The promoter «{p.company_name or p.name}», represented by {rep_name} ({rep_role}), "
                f"formally certifies the accuracy and completeness of the financial projections and technical budgets presented herein. "
                f"System audit trail entries: {self.data.audit_trail_count}.",
            )
        )
        self._add_signatory_compliance_box("termo")

        # QR Code + Verificação
        if self.qr_image_b64:
            try:
                raw_b64 = self.qr_image_b64.split(",")[-1]
                qr_bytes = base64.b64decode(raw_b64)
                qr_p = self.doc.add_paragraph()
                qr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                qr_p.add_run().add_picture(io.BytesIO(qr_bytes), width=Cm(3.0))
            except Exception:
                pass
        vp = self.doc.add_paragraph()
        vp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s_ind = self.data.indicators_summary or {}
        v_hash = self.data.verification_hash or s_ind.get("verification_hash") or "N/D"
        vr = vp.add_run(
            self._t(
                f"Autenticação Digital Oficial: {self.verification_url}\nHash Criptográfico SHA-256: {v_hash}",
                f"Official Digital Authentication: {self.verification_url}\nCryptographic SHA-256 Hash: {v_hash}",
            )
        )
        vr.font.size = Pt(8.5)
        vr.font.color.rgb = self.text_muted_rgb

    def _build_academic_pedagogy_section(self) -> None:
        from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack

        include_guide = bool(getattr(self.data, "include_teacher_guide", True))
        pack = build_academic_pedagogical_pack(self.data, include_teacher_guide=include_guide)
        plang = normalize_report_lang(pack.get("language") or self.lang)
        ke_val = pack["capm_breakdown"]["ke_usd_pct"]

        # PED-I: Memória de Cálculo & Tabela de Actualização
        self._add_chapter_banner(
            "PED-I",
            trilingue(
                plang,
                "Memória de Cálculo Passo-a-Passo, CAPM & Actualização",
                "Step-by-Step Calculation Proof, CAPM & Discounting Table",
                "Note de Calcul Détaillée, MEDAF/CAPM & Tableau d'Actualisation",
            ),
            trilingue(
                plang,
                f"Caixa Aberta Académica · WACC {pack['wacc_pct']:.2f}% · CAPM Soberano Ke={ke_val:.2f}%",
                f"Open-Box Valuation · WACC {pack['wacc_pct']:.2f}% · Sovereign CAPM Ke={ke_val:.2f}%",
                f"Évaluation Transparente · CMPC {pack['wacc_pct']:.2f}% · MEDAF Souverain Ke={ke_val:.2f}%",
            ),
        )
        formula_rows = [
            [
                (f["topic"], True),
                f["formula"],
                f["substitution"],
                f["pedagogical_note"],
            ]
            for f in pack["formulas_walkthrough"]
        ]
        self._add_styled_table(
            trilingue(
                plang,
                ["INDICADOR", "FÓRMULA GERAL", "SUBSTITUIÇÃO REAL DO CASO", "ALERTA PEDAGÓGICO"],
                ["METRIC", "FORMULA", "REAL CASE SUBSTITUTION", "PEDAGOGICAL NOTE"],
                ["INDICATEUR", "FORMULE GÉNÉRALE", "APPLICATION AU CAS RÉEL", "NOTE PÉDAGOGIQUE"],
            ),
            formula_rows,
            col_widths_cm=[3.5, 4.0, 5.2, 5.3],
            font_pt=8.0,
        )

        self._add_subhead(
            trilingue(
                plang,
                "Prova Matemática Anual — Fluxo Livre (FCFF) e Factor de Actualização (1 + WACC)^-t",
                "Annual Proof — Free Cash Flow (FCFF) & Discount Factor (1 + WACC)^-t",
                "Preuve Mathématique Annuelle — Flux Disponible (FCFF) & Facteur d'Actualisation (1 + CMPC)^-t",
            )
        )
        sched_rows = []
        yr_lbl = trilingue(plang, "Ano", "Year", "An")
        for row in pack["discounting_schedule"]:
            sched_rows.append(
                [
                    (f"{yr_lbl} {row['year']}", True),
                    self._money(row["fcff"]),
                    f"{row['discount_factor']:.4f}",
                    self._money(row["pv"]),
                    (self._money(row["cum_pv"]), row["cum_pv"] >= 0),
                    row["formula_note"],
                ]
            )
        self._add_styled_table(
            trilingue(
                plang,
                ["EXERCÍCIO", "FCFF", "FACTOR (1+r)^-t", "VA", "VA ACUMULADO", "MEMÓRIA DE CÁLCULO"],
                ["YEAR", "FCFF", "FACTOR (1+r)^-t", "PV", "CUMULATIVE PV", "CALCULATION"],
                ["EXERCICE", "FCFF", "FACTEUR (1+r)^-t", "VA", "VA CUMULÉE", "MÉTHODE DE CALCUL"],
            ),
            sched_rows,
            col_widths_cm=[2.0, 3.3, 2.5, 3.3, 3.4, 3.5],
            right_align_cols={1, 2, 3, 4},
            font_pt=8.0,
        )

        # PED-II: Conceitos-Chave & Glossário
        self._add_chapter_banner(
            "PED-II",
            trilingue(
                plang,
                "Conceitos-Chave de Aula & Glossário Técnico Bilingue (PT / EN)",
                "Classroom Concepts & Bilingual Technical Glossary (EN / PT)",
                "Concepts Clés de Cours & Glossaire Technique (FR / EN)",
            ),
            trilingue(
                plang,
                "Fundamentação Metodológica para Discussão em Seminário Universitário",
                "Methodological Foundations for University Seminars",
                "Fondements Méthodologiques pour Séminaires Universitaires",
            ),
        )
        for callout in pack["didactic_callouts"]:
            self._add_subhead(callout["title"])
            self._add_body(callout["body"])

        self._add_subhead(
            trilingue(
                plang,
                "Glossário Técnico Bilingue (Português / Inglês)",
                "Bilingual Technical Glossary (EN / PT)",
                "Glossaire Technique Financier (FR / EN)",
            )
        )
        gloss_rows = [[(g[0], True), g[1], g[2]] for g in pack["glossary"]]
        self._add_styled_table(
            trilingue(
                plang,
                ["SIGLA / TERMO", "TERMINOLOGIA INGLESA", "DEFINIÇÃO DIDÁCTICA"],
                ["TERM / ACRONYM", "ENGLISH TERMINOLOGY", "DIDACTIC DEFINITION"],
                ["SIGLE / TERME", "TERMINOLOGIE ANGLAISE", "DÉFINITION PÉDAGOGIQUE"],
            ),
            gloss_rows,
            col_widths_cm=[3.4, 4.8, 9.8],
            font_pt=8.0,
        )

        # PED-III: Guião de Caso de Estudo & Gabarito
        self._add_chapter_banner(
            "PED-III",
            trilingue(
                plang,
                "Caso de Estudo Universitário & Questões de Seminário / Exame",
                "University Case Study & Seminar / Exam Questions (6 Questions)",
                "Étude de Cas Universitaire & Questions de Séminaire / Examen (6 Questions)",
            ),
            trilingue(
                plang,
                "6 Questões Práticas Baseadas nos Números Reais do Projecto" + (" · Inclui Gabarito do Docente" if include_guide else " · Edição do Estudante (Sem Gabarito)"),
                "6 Practical Questions Derived from Real Project Numbers" + (" · Includes Instructor Key" if include_guide else " · Student Edition (No Key)"),
                "6 Questions Pratiques Basées sur les Chiffres Réels du Projet" + (" · Corrigé Enseignant Inclus" if include_guide else " · Édition Étudiant (Sans Corrigé)"),
            ),
        )
        q_rows = [
            [(f"Q{q['num']}", True), q["question"], q["objective"]]
            for q in pack["case_study_questions"]
        ]
        self._add_styled_table(
            trilingue(
                plang,
                ["#", "ENUNCIADO DA QUESTÃO", "OBJECTIVO DE APRENDIZAGEM"],
                ["#", "QUESTION PROMPT", "LEARNING OBJECTIVE"],
                ["#", "ÉNONCÉ DE LA QUESTION", "OBJECTIF PÉDAGOGIQUE"],
            ),
            q_rows,
            col_widths_cm=[1.1, 11.4, 5.5],
            center_align_cols={0},
            font_pt=8.2,
        )

        if include_guide:
            self._add_subhead(
                trilingue(
                    plang,
                    "MÓDULO DO DOCENTE — Gabarito Comentado & Notas de Correcção",
                    "INSTRUCTOR GUIDE — Annotated Solution Key & Grading Notes",
                    "MODULE ENSEIGNANT — Corrigé Commenté & Barème d'Évaluation",
                )
            )
            g_rows = [
                [(f"Q{q['num']}", True), q["teacher_answer"]]
                for q in pack["case_study_questions"]
            ]
            self._add_styled_table(
                trilingue(
                    plang,
                    ["#", "SOLUÇÃO REFERÊNCIA & PARÂMETROS DE AVALIAÇÃO"],
                    ["#", "MODEL SOLUTION & GRADING PARAMETERS"],
                    ["#", "SOLUTION DE RÉFÉRENCE & CRITÈRES DE NOTATION"],
                ),
                g_rows,
                col_widths_cm=[1.2, 16.8],
                center_align_cols={0},
                font_pt=8.2,
            )

        # REF: Bibliografia Académica & Normativa
        self._add_chapter_banner(
            "REF",
            trilingue(
                plang,
                "Bibliografia Académica & Referencial Normativo (África / IFRS / BNA)",
                "Academic Bibliography & Regulatory Standards (IFRS / AfDB / Host Country)",
                "Bibliographie Académique & Référentiel Normatif (Afrique / IFRS / BAD)",
            ),
            trilingue(
                plang,
                "Fontes Clássicas de Finanças Corporativas e Regulamentação Bancária Aplicada",
                "Core Corporate Finance Textbooks & Applied Continental Standards",
                "Ouvrages de Référence en Finance d'Entreprise et Normes Bancaires Appliquées",
            ),
        )
        bib_rows = [[(b[0], True), b[1], b[2], b[3]] for b in pack["bibliography"]]
        self._add_styled_table(
            trilingue(
                plang,
                ["REF", "AUTOR(ES) / INSTITUIÇÃO", "OBRA / DIPLOMA LEGAL", "APLICAÇÃO NO CASO"],
                ["REF", "AUTHOR / INSTITUTION", "WORK / STANDARD", "CASE APPLICATION"],
                ["RÉF", "AUTEUR(S) / INSTITUTION", "OUVRAGE / NORME", "APPLICATION AU CAS"],
            ),
            bib_rows,
            col_widths_cm=[1.1, 4.6, 5.8, 6.5],
            center_align_cols={0},
            font_pt=8.0,
        )
