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
        self.lang = (data.report_language or "pt").lower()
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

    def _sector_label(self) -> str:
        code = (self.data.project.sector or "").lower()
        return ReportDocxGenerator.SECTOR_PT.get(code, code.title())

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

        # Cabeçalho & Rodapé nas páginas seguintes
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hdr.add_run(
            f"VIABILIZA+ ÁFRICA · {self.data.project.name} ({self.report_type.label()})"
        )
        hr.font.size = Pt(8)
        hr.font.color.rgb = self.text_muted_rgb

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = ftr.add_run(
            f"Documento Confidencial · Gerado em {datetime.now().strftime('%d/%m/%Y')} · Verificação: {self.verification_url}"
        )
        fr.font.size = Pt(8)
        fr.font.color.rgb = self.text_muted_rgb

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
            "Conformidade BDA (EVTEF · FSC · Garantias · Modelo 501)",
            "Regras Oficiais do Banco de Desenvolvimento de Angola (Recursos Próprios >= 10%, AOA, Bens Novos)",
        )
        bda_rows = [
            [("Financiamento Solicitado ao BDA", True), f"{self._money(loan_amt)} ({debt_ratio:.1f}%)", "Crédito contratado em Kwanzas (AOA)"],
            [("Recursos Próprios do Promotor", True), f"{self._money(eq_amt)} ({eq_ratio:.1f}%)", "Cumpre (>= 10%)" if eq_ok else "Não Cumpre (< 10%)"],
            [("Rácio Net Debt / EBITDA (Ano 1)", True), nd_ebitda, "Referência <= 4.00x"],
            [("Rácio Net Debt / Capitais Próprios", True), nd_cp, "Equilíbrio Financeiro"],
            [("Elegibilidade de Activos BDA", True), "Bens / Equipamentos Novos", "Exige factura pró-forma (proibido usados)"],
        ]
        self._add_styled_table(
            ["PARÂMETRO REGULAMENTAR BDA", "VALOR APURADO", "CONFORMIDADE / NOTA"],
            bda_rows,
            col_widths_cm=[6.2, 5.4, 6.4],
        )

        self._add_subhead("Checklist Oficial de Documentos BDA (MODELO 501)")
        chk_rows = [
            ["I. Candidatura & Análise", "Carta Solicitação + Formulário BDA + EVTEF (8 Capítulos) + Facturas Pró-Forma (Bens Novos)", "Obrigatório / Incluído"],
            ["I. Candidatura & Análise", "Estatutos (DR), Registo Comercial, NIF, Alvará, Certidões Fiscais AGT & INSS, Acta Sócios", "Anexar Cópia Autenticada"],
            ["I. Candidatura & Análise", "BI/NIF/Registo Criminal Sócios & Gestores + CVs + Beneficiário Efectivo + Decl. Ambiental DP 117/20", "Anexar ao Dossiê"],
            ["II. Pré-Desembolso (Pós-Aprovação)", "Alvará Sectorial + Avaliação Independente Garantias + Registo Hipoteca/Penhor + Conta Consignada", "Exigível antes do desembolso"],
        ]
        self._add_styled_table(
            ["FASE MODELO 501", "DOCUMENTOS OFICIAIS EXIGIDOS", "ESTADO"],
            chk_rows,
            col_widths_cm=[4.8, 9.4, 3.8],
        )

    def _build_cover(self) -> None:
        p = self.data.project
        rep_name = p.rep_full_name or p.owner_name or "Promotor Responsável"
        rep_role = p.rep_role or "Sócio-Gerente / Director Geral"

        # Top institutional bar
        bar = self.doc.add_table(rows=1, cols=1)
        bar.alignment = WD_TABLE_ALIGNMENT.CENTER
        bar.columns[0].width = Cm(18.0)
        bc = bar.cell(0, 0)
        bc.width = Cm(18.0)
        self._set_cell_bg(bc, self.primary_hex)
        self._set_cell_margins(bc, top=140, bottom=140, left=180, right=180)
        bp = bc.paragraphs[0]
        r_brand = bp.add_run("VIABILIZA+ ÁFRICA\n")
        r_brand.bold = True
        r_brand.font.size = Pt(18)
        r_brand.font.color.rgb = self.white_rgb
        r_tag = bp.add_run(f"ESTUDO DE VIABILIDADE ECONÓMICO-FINANCEIRA · {self.report_type.label().upper()}")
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
        rs = sp.add_run(f"Entidade Promotora: {p.company_name or p.name}\nSector: {self._sector_label()} · Horizonte: {p.horizon_years} Anos")
        rs.font.size = Pt(11.5)
        rs.font.color.rgb = self.accent_rgb

        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        capex_amt = self._num(cf.get("capex_initial") or self.data.capex_total or p.investment_amount, 0.0)
        nfm0_amt = self._num(cf.get("nfm_initial") or s.get("nfm_initial"), 0.0)
        inv_total = self._num(cf.get("global_investment_i0") or s.get("initial_investment"), capex_amt + nfm0_amt)
        inv_desc = f"{self._money(inv_total)} (CAPEX {self._money(capex_amt)} + NFM₀ {self._money(nfm0_amt)})" if nfm0_amt > 0 else self._money(inv_total)
        cover_rows = [
            [("Entidade Promotora", True), p.company_name or p.name],
            [("NIF / Registo Fiscal", True), p.company_tax_id or "Em tramitação"],
            [("Localização", True), f"{p.company_province or 'Luanda'}, {p.company_municipality or 'Angola'}"],
            [("Representante Legal", True), f"{rep_name} ({rep_role})"],
            [("Investimento Global (I₀)", True), (inv_desc, True)],
            [("Moeda / Horizonte Previsional", True), f"{self.currency} · {p.horizon_years} Anos"],
            [("Conformidade Normativa", True), "Normas IFC / Banco Mundial · PGC Angolano · Aviso BNA 10/2020"],
            [("Data de Emissão", True), datetime.now().strftime("%d/%m/%Y %H:%M")],
        ]
        self._add_styled_table(
            ["ELEMENTO DE IDENTIFICAÇÃO", "DADOS OFICIAIS DO PROJECTO"],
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
        tir_display = f"{float(tir_raw):.2f}%" if tir_raw is not None else "Inviável (< 0%)"
        payback_raw = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback_display = f"{float(payback_raw):.2f} Anos" if payback_raw is not None else f"> {p.horizon_years} Anos"
        il_val = float(s["pi"]) if s.get("pi") is not None else ((vpl_val + inv_amt) / inv_amt if inv_amt > 0 else 0.0)
        ebitda_margin = self._num(s.get("ebitda_margin"), 0.0)
        roi_val = self._num(s.get("roi"), 0.0)
        dscr_min = s.get("dscr_min")
        dscr_display = f"{float(dscr_min):.2f}x" if dscr_min is not None else "N/A (Sem Dívida)"
        is_viable = bool(s.get("is_viable", vpl_val > 0))
        hurdle = float(s.get("discount_rate") or p.discount_rate or 12.0)

        self._add_chapter_banner(
            "I",
            "Sumário Executivo & Painel de Viabilidade",
            "Síntese Estratégica, Indicadores-Chave (FCFF) e Parecer Técnico",
        )
        self._add_body(
            f"O presente Estudo de Viabilidade Económico-Financeira fundamenta o projecto «{p.name}», "
            f"promovido pela empresa «{p.company_name or p.name}» no sector de {self._sector_label()}, "
            f"localizado em {p.company_province or 'Angola'}. O investimento global (I₀) é de "
            f"{self._money(inv_amt)} (CAPEX {self._money(capex_amt)} + NFM₀ {self._money(nfm0_amt)}) para um horizonte de {p.horizon_years} anos a WACC de {hurdle:.1f}%."
        )

        kpi_rows = [
            [("Valor Actual Líquido (VPL)", True), (self._money(vpl_val), True), "> 0,00 " + self.currency, "Viável" if vpl_val > 0 else "Não Viável"],
            [("Taxa Interna de Retorno (TIR)", True), (tir_display, True), f"> {hurdle:.1f}% (WACC)", "Viável" if (tir_raw is not None and float(tir_raw) > hurdle) else "Inviável"],
            [("Índice de Lucratividade (IL)", True), (f"{il_val:.2f}x", True), "> 1,00x", "Cria Valor" if il_val > 1 else "Destrói Valor"],
            [("Payback Descontado", True), (payback_display, True), f"<= {p.horizon_years} Anos", "Recuperável" if payback_raw is not None else "Fora do Horizonte"],
            [("DSCR Mínimo / Margem EBITDA", True), (f"{dscr_display} / {ebitda_margin:.1f}%", True), ">= 1,20x / > 0%", "Adequado" if is_viable else "Insuficiente"],
        ]
        self._add_styled_table(
            ["INDICADOR FINANCEIRO", "VALOR APURADO", "CRITÉRIO REFERÊNCIA", "DIAGNÓSTICO"],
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
            "PARECER TÉCNICO CONCLUSIVO: PROJECTO ECONOMICAMENTE VIÁVEL"
            if is_viable
            else "PARECER TÉCNICO: PROJECTO REQUER REESTRUTURAÇÃO FINANCEIRA / OPERACIONAL"
        )
        r_vt = vp.add_run(vtitle + "\n")
        r_vt.bold = True
        r_vt.font.size = Pt(9.5)
        r_vt.font.color.rgb = self.primary_rgb
        vbody = (
            "Os fluxos operacionais descontados superam o investimento inicial e asseguram cobertura do serviço da dívida, recomendando-se a aprovação do financiamento."
            if is_viable
            else f"Nas premissas actuais, o VPL apurado ({self._money(vpl_val)}) é negativo. Recomenda-se rever a estrutura de receitas, prazos de carência ou optimização do CAPEX/OPEX antes da submissão bancária."
        )
        r_vb = vp.add_run(vbody)
        r_vb.font.size = Pt(9.0)
        r_vb.font.color.rgb = self.text_dark_rgb
        self.doc.add_page_break()

    def _build_business_and_strategy(self) -> None:
        p = self.data.project
        self._add_chapter_banner(
            "II",
            "Caracterização, Análise Estratégica & Fomento",
            "Enquadramento Operacional, Matriz SWOT e Políticas Públicas",
        )
        self._add_body(
            p.description
            or f"A sociedade {p.company_name or p.name} actua no segmento de {self._sector_label()}, orientada para substituição de importações, eficiência técnica e criação de valor regional."
        )
        from app.infrastructure.pdf.sector_photos import resolve_sector_photo_path

        sec_photo = resolve_sector_photo_path(p.sector, report_kind=self.report_type.value)
        if sec_photo is not None and sec_photo.exists():
            try:
                self._add_chart_image(
                    sec_photo.read_bytes(),
                    f"Gravura 1 — Contexto Operacional Sectorial ({self._sector_label()} · {p.country}).",
                )
            except Exception:
                pass
        swot = p.swot_analysis or {}
        s_str = "; ".join(swot.get("strengths", [])) or "Conhecimento técnico local; posicionamento estratégico."
        w_str = "; ".join(swot.get("weaknesses", [])) or "Necessidade inicial de capital intensivo."
        o_str = "; ".join(swot.get("opportunities", [])) or "Crédito bonificado BNA 10/2020 e procura interna crescente."
        t_str = "; ".join(swot.get("threats", [])) or "Volatilidade cambial e custos logísticos."
        self._add_styled_table(
            ["FORÇAS (INTERNO +)", "OPORTUNIDADES (EXTERNO +)"],
            [
                [s_str, o_str],
                [("FRAQUEZAS (INTERNO -)", True), ("AMEAÇAS (EXTERNO -)", True)],
                [w_str, t_str],
            ],
            col_widths_cm=[9.0, 9.0],
            font_pt=8.5,
        )
        benchmarks = self.data.benchmarks or []
        if benchmarks:
            b_rows = [
                [b.get("label", "Indicador"), str(b.get("value", "—")), b.get("unit", "—")]
                for b in benchmarks
            ]
            self._add_subhead("Benchmarks Setoriais de Referência")
            self._add_styled_table(
                ["INDICADOR SETORIAL", "VALOR REFERÊNCIA", "UNIDADE"],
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
            "Plano de Investimento (CAPEX) & Custos Operacionais (OPEX)",
            "Discriminação Orçamental e Fontes de Financiamento",
        )

        if capex_items:
            rows = []
            for item in capex_items:
                val = self._num(item.get("total"))
                pct = (val / capex_val * 100.0) if capex_val else 0.0
                rows.append([
                    item.get("category") or "CAPEX",
                    item.get("description") or "Item",
                    item.get("supplier") or "Fornecedor Local",
                    self._money(val),
                    f"{pct:.1f}%",
                ])
            rows.append([
                ("TOTAL CAPEX", True),
                (f"{len(capex_items)} itens", True),
                "",
                (self._money(capex_val), True),
                ("100.0%", True),
            ])
            self._add_styled_table(
                ["CATEGORIA", "DESCRIÇÃO DO ACTIVO", "FORNECEDOR", "VALOR", "PESO (%)"],
                rows,
                col_widths_cm=[3.0, 5.8, 3.6, 3.8, 1.8],
                right_align_cols={3, 4},
                font_pt=8.0,
            )

        if opex_items:
            self._add_subhead("Estrutura Detalhada de Custos Operacionais (OPEX Anual)")
            op_rows = []
            for item in opex_items:
                val = self._num(item.get("total"))
                pct = (val / opex_val * 100.0) if opex_val else 0.0
                op_rows.append([
                    item.get("category") or "OPEX",
                    item.get("description") or "Custo",
                    item.get("supplier") or "Fornecedor",
                    self._money(val),
                    f"{pct:.1f}%",
                ])
            op_rows.append([
                ("TOTAL OPEX", True),
                (f"{len(opex_items)} itens", True),
                "",
                (self._money(opex_val), True),
                ("100.0%", True),
            ])
            self._add_styled_table(
                ["CATEGORIA", "DESCRIÇÃO OPERACIONAL", "FORNECEDOR", "VALOR ANUAL", "PESO (%)"],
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
            self._add_subhead(f"Modelo Operacional Sectorial ({spec.label_pt})")
            self._add_body(
                f"Fórmula de Proveitos: {spec.revenue_formula_pt}. "
                f"Enquadramento: {', '.join(spec.regulatory_frameworks[:3])}."
            )
            drv_rows = []
            for fspec in spec.operational_fields:
                raw_v = op_drivers.get(fspec.key)
                if raw_v is None:
                    continue
                val_str = self._money(raw_v) if fspec.field_type == "currency" else f"{raw_v} {fspec.unit}"
                drv_rows.append([fspec.label_pt, val_str, fspec.unit])
            if drv_rows:
                self._add_styled_table(
                    ["PARÂMETRO OPERACIONAL", "VALOR BASE", "UNIDADE"],
                    drv_rows,
                    col_widths_cm=[9.0, 5.0, 4.0],
                    right_align_cols={1},
                    font_pt=8.0,
                )
        self.doc.add_page_break()

    def _build_dre(self) -> None:
        cf = self.data.cash_flows or {}
        years = [y for y in cf.get("years", [0, 1, 2, 3, 4, 5]) if y > 0]
        if not years:
            years = list(range(1, (self.data.project.horizon_years or 5) + 1))

        self._add_chapter_banner(
            "IV",
            f"Demonstração de Resultados Previsional (DRE {len(years)} Anos)",
            "Projecção de Proveitos, OPEX, EBITDA, Amortizações, Juros e Resultado Líquido",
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

        yr_slices = [list(range(len(years)))[i : i + 6] for i in range(0, len(years), 6)] if len(years) > 7 else [list(range(len(years)))]
        for blk_i, idxs in enumerate(yr_slices):
            if blk_i > 0:
                self._add_subhead(f"DRE Previsional — Continuação (Anos {years[idxs[0]]} a {years[idxs[-1]]})")
            rows = [
                ["Receitas Brutas Operacionais", *[self._money(rev[i]) for i in idxs]],
                ["(-) Custos Operacionais (OPEX)", *[self._money(opx[i]) for i in idxs]],
                [("(=) EBITDA", True), *[(self._money(ebitda[i]), True) for i in idxs]],
                ["Margem EBITDA (%)", *[f"{(ebitda[i] / rev[i] * 100):.1f}%" if rev[i] else "0.0%" for i in idxs]],
                ["(-) Amortizações e Depreciações", *[self._money(depr[i]) for i in idxs]],
                [("(=) EBIT (Resultado Operacional)", True), *[(self._money(ebit[i]), True) for i in idxs]],
                ["(-) Juros Financeiros", *[self._money(interest[i]) for i in idxs]],
                ["(=) Resultado Antes de Impostos (EBT)", *[self._money(ebt[i]) for i in idxs]],
                ["(-) Imposto Industrial", *[self._money(tax[i]) for i in idxs]],
                [("(=) RESULTADO LÍQUIDO", True), *[(self._money(net[i]), True) for i in idxs]],
            ]
            c_len = len(idxs)
            label_w = 5.0
            col_w = round((18.0 - label_w) / max(1, c_len), 2)
            self._add_styled_table(
                [f"RUBRICA ({self.currency})", *[f"ANO {years[i]}" for i in idxs]],
                rows,
                col_widths_cm=[label_w, *[col_w] * c_len],
                right_align_cols=set(range(1, c_len + 1)),
                font_pt=7.5 if c_len <= 5 else 7.0,
            )
        from app.infrastructure.docx.docx_charts import render_dre_chart_png

        tot_rev = sum(rev)
        tot_eb = sum(ebitda)
        tot_ni = sum(net)
        m_eb_avg = (tot_eb / tot_rev * 100.0) if tot_rev > 0 else 0.0
        m_ni_last = (net[-1] / rev[-1] * 100.0) if rev and rev[-1] else 0.0
        self._add_insight_box(
            "Leitura Analítica da DRE Previsional",
            f"Ao longo dos {len(years)} exercícios, o projecto acumula {self._money(tot_rev)} de receitas e "
            f"{self._money(tot_eb)} de EBITDA (margem média de {m_eb_avg:.1f}%), gerando Lucro Líquido acumulado de "
            f"{self._money(tot_ni)} (margem líquida de {m_ni_last:.1f}% no Ano {years[-1]}).",
        )
        dre_png = render_dre_chart_png(
            years=[int(y) for y in years],
            revenue=[v * float(self.data.exchange_rate or 1.0) for v in rev],
            opex=[v * float(self.data.exchange_rate or 1.0) for v in opx],
            ebitda=[v * float(self.data.exchange_rate or 1.0) for v in ebitda],
            currency=self.currency,
            primary_hex=self.primary_hex,
            accent_hex=self.accent_hex,
        )
        self._add_chart_image(dre_png, "Gráfico 1 — Evolução anual de Receita, OPEX e EBITDA.")

    def _build_cashflow_and_dscr(self) -> None:
        cf = self.data.cash_flows or {}
        years = cf.get("years") or list(range(0, (self.data.project.horizon_years or 5) + 1))
        n_cols = len(years)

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
            "Fluxos de Caixa (FCFF/FCFE), DSCR & Balanço PGC",
            "Mapa de Tesouraria, Cobertura Bancária e Equilíbrio Patrimonial",
        )
        cf_slices = [list(range(n_cols))[i : i + 6] for i in range(0, n_cols, 6)] if n_cols > 7 else [list(range(n_cols))]
        for blk_i, idxs in enumerate(cf_slices):
            if blk_i > 0:
                self._add_subhead(f"Fluxos de Caixa (FCFF/FCFE) — Anos {years[idxs[0]]} a {years[idxs[-1]]}")
            rows = [
                ["(=) CFADS Operacional", *[self._money(cfads[i]) for i in idxs]],
                ["(-) Serviço da Dívida", *[self._money(ds[i]) for i in idxs]],
                [("(=) Fluxo Livre (FCFF)", True), *[(self._money(fcf[i]), True) for i in idxs]],
                ["(=) Fluxo Accionista (FCFE)", *[self._money(fcfe[i]) for i in idxs]],
                [("(=) FCFF Acumulado", True), *[(self._money(cum[i]), True) for i in idxs]],
                [("DSCR Anual (>= 1,20x)", True), *[(dscr_cells[i], True) for i in idxs]],
            ]
            c_len = len(idxs)
            label_w = 4.0 if c_len <= 6 else 3.4
            col_w = round((18.0 - label_w) / max(1, c_len), 2)
            self._add_styled_table(
                ["FLUXO", *[f"ANO {years[i]}" for i in idxs]],
                rows,
                col_widths_cm=[label_w, *[col_w] * c_len],
                right_align_cols=set(range(1, c_len + 1)),
                font_pt=7.0 if c_len <= 6 else 6.0,
            )
        from app.infrastructure.docx.docx_charts import render_cashflow_dscr_png

        valid_d = [float(x) for x in dscr_raw if x is not None]
        d_txt = f"DSCR mínimo de {min(valid_d):.2f}x (média {sum(valid_d)/len(valid_d):.2f}x)" if valid_d else "sem encargos de dívida"
        self._add_insight_box(
            "Leitura da Tesouraria (FCFF / CFADS / DSCR)",
            f"O saldo acumulado de FCFF encerra em {self._money(cum[-1] if cum else 0.0)}, com {d_txt} face ao serviço da dívida.",
        )
        cf_png = render_cashflow_dscr_png(
            years=[int(y) for y in years],
            fcf=[v * float(self.data.exchange_rate or 1.0) for v in fcf],
            cumulative=[v * float(self.data.exchange_rate or 1.0) for v in cum],
            dscr_vals=[float(dscr_raw[i]) if (i < len(dscr_raw) and dscr_raw[i] is not None) else None for i in range(n_cols)],
            currency=self.currency,
            primary_hex=self.primary_hex,
            accent_hex=self.accent_hex,
        )
        self._add_chart_image(cf_png, "Gráfico 2 — Fluxo de Caixa Livre (FCFF) anual e curva acumulada de Payback.")

        # Balanço Previsional PGC
        bs_list = cf.get("balance_sheet") or []
        if bs_list:
            self._add_subhead("Balanço Previsional Consolidado (Modelo PGC Angolano)")
            bs_cols = len(bs_list)
            bs_slices = [list(range(bs_cols))[i : i + 6] for i in range(0, bs_cols, 6)] if bs_cols > 7 else [list(range(bs_cols))]
            for blk_i, idxs in enumerate(bs_slices):
                if blk_i > 0:
                    self._add_subhead(f"Balanço PGC — Continuação (Anos {bs_list[idxs[0]].get('year', idxs[0])} a {bs_list[idxs[-1]].get('year', idxs[-1])})")
                bs_rows = [
                    ["Ativo Não Corrente Líquido", *[self._money(bs_list[i].get("non_current_net", 0)) for i in idxs]],
                    ["Ativo Corrente (Stock/Cli/Caixa)", *[self._money(bs_list[i].get("current_assets", 0)) for i in idxs]],
                    [("TOTAL DO ATIVO", True), *[(self._money(bs_list[i].get("total_assets", 0)), True) for i in idxs]],
                    ["Capital Próprio Total", *[self._money(bs_list[i].get("total_equity", 0)) for i in idxs]],
                    ["Passivo L/P (Dívida Bancária)", *[self._money(bs_list[i].get("debt_long_term", 0)) for i in idxs]],
                    ["Passivo Corrente", *[self._money(bs_list[i].get("current_liabilities", 0)) for i in idxs]],
                    [("TOTAL CAP. PRÓPRIO + PASSIVO", True), *[(self._money(bs_list[i].get("total_equity_and_liabilities", 0)), True) for i in idxs]],
                ]
                c_len = len(idxs)
                bs_lw = 4.2 if c_len <= 6 else 3.5
                bs_cw = round((18.0 - bs_lw) / max(1, c_len), 2)
                self._add_styled_table(
                    ["BALANÇO PGC", *[f"ANO {bs_list[i].get('year', i)}" for i in idxs]],
                    bs_rows,
                    col_widths_cm=[bs_lw, *[bs_cw] * c_len],
                    right_align_cols=set(range(1, c_len + 1)),
                    font_pt=7.0 if c_len <= 6 else 6.0,
                )

    def _build_risk_analysis(self) -> None:
        mc = (self.data.monte_carlo or {}).get("results", {}) if isinstance(self.data.monte_carlo, dict) else {}
        sens = (self.data.sensitivity or {}).get("results", {}) if isinstance(self.data.sensitivity, dict) else {}
        if not mc and not sens:
            return
        self._add_chapter_banner(
            "VI",
            "Análise de Risco (Monte Carlo & Sensibilidade)",
            "Resultados Estocásticos e Impacto de Variáveis Críticas",
        )
        if mc:
            stats = mc.get("statistics", {})
            pct = mc.get("percentiles", {})
            prob = mc.get("probability_npv_positive", 0.0)
            self._add_styled_table(
                ["MÉTRICA MONTE CARLO", "VALOR APURADO"],
                [
                    ["Probabilidade de VPL > 0", f"{self._num(prob):.1f}%"],
                    ["VPL Médio", self._money(stats.get("mean"))],
                    ["Mediana (P50)", self._money(pct.get("p50"))],
                    ["Percentil 5% (P5)", self._money(pct.get("p5"))],
                    ["Percentil 95% (P95)", self._money(pct.get("p95"))],
                ],
                col_widths_cm=[9.0, 9.0],
                right_align_cols={1},
            )
        tornado = sens.get("tornado_npv", []) if isinstance(sens, dict) else []
        if tornado:
            self._add_subhead("Análise de Sensibilidade Tornado (Impacto no VPL)")
            t_rows = [
                [
                    row.get("label", row.get("key", "Variável")),
                    self._money(row.get("low_npv")),
                    self._money(row.get("high_npv")),
                    self._money(row.get("impact")),
                ]
                for row in tornado[:6]
            ]
            self._add_styled_table(
                ["VARIÁVEL DE CHOQUE", "VPL CENÁRIO BAIXO", "VPL CENÁRIO ALTO", "AMPLITUDE IMPACTO"],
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
        skpis = self.data.sector_kpis or compute_sector_specific_kpis(
            self.data.project.sector,
            op_drivers,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            currency=self.currency,
        )
        deliv = ReportDeliverable.resolve(getattr(self.data, "deliverable_format", None)).meta()

        self._add_chapter_banner(
            "VIII",
            "Diagnóstico Bancável (A–F), ESG & KPIs do Sector",
            f"Padrão IFC / AfDB / BDA — {deliv['label_pt']}",
        )

        comm = diag.get("commercial") or {}
        tech = diag.get("technical") or {}
        oper = diag.get("operational") or {}
        gov = diag.get("governance") or {}
        esg = diag.get("esg") or {}
        fin = diag.get("financial") or {}
        diag_rows = [
            ["A. Viabilidade Comercial", f"TAM/SAM/SOM: {self._money(comm.get('tam_aoa'))} / {self._money(comm.get('sam_aoa'))} / {self._money(comm.get('som_aoa'))} · Quota: {float(comm.get('market_share_pct', 0)):.2f}% · CAGR: {float(comm.get('cagr_pct', 0)):.2f}%"],
            ["B. Viabilidade Técnica", f"Utilização Capacidade: {float(tech.get('utilization_pct', 0)):.1f}% · Prontidão Infraestrutura: {float(tech.get('infra_readiness_pct', 100)):.0f}% · Distância: {float(tech.get('distance_to_market_km', 0)):.1f} km"],
            ["C. Viabilidade Operacional", f"Trabalhadores: {int(oper.get('workers_count', 12))} · Produtividade: {float(oper.get('productivity_per_worker', 0)):,.1f} un/trab · Lead Time: {float(oper.get('lead_time_days', 5)):.1f} dias"],
            ["D. Bancabilidade DSCR", f"Meta DSCR Bancável > {float(fin.get('dscr_bankable_target', 1.25)):.2f}x · Conformidade: {'Cumpre' if fin.get('dscr_bankable_compliant') else 'Requer Ajuste'}"],
            ["E. Governação Corporativa", f"Conselho: {'Sim' if gov.get('has_board') else 'Não'} ({int(gov.get('directors_count', 3))} adm.) · Auditoria: {'Sim' if gov.get('has_audit') else 'Não'} · Score: {float(gov.get('governance_score_pct', 100)):.0f}%"],
            ["F. ESG (Ambiente/Social/Gov)", f"CO2: {float(esg.get('co2_tons_year', 0)):,.0f} t/ano · Água: {float(esg.get('water_consumption_m3_year', 0)):,.0f} m3 · Empregos: {int(esg.get('jobs_created', 12))} (Mulheres {float(esg.get('women_pct', 0)):.0f}% · Jovens {float(esg.get('youth_pct', 0)):.0f}%) · Score ESG: {float(esg.get('esg_score_pct', 0)):.0f}%"],
        ]
        self._add_styled_table(["DOMÍNIO BANCÁVEL (A–F)", "INDICADORES CALCULADOS & PRONTIDÃO"], diag_rows, col_widths_cm=[5.5, 12.5])

        if skpis:
            self._add_subhead("KPIs Específicos do Sector (Manual Profissional)")
            sk_rows = [
                [
                    str(item.get("label_pt") or item.get("key")),
                    f"{item.get('value'):,.2f} {item.get('unit')}" if isinstance(item.get("value"), (int, float)) else str(item.get("value") or "—"),
                    str(item.get("formula") or ""),
                ]
                for item in skpis
            ]
            self._add_styled_table(["KPI SECTORIAL", "VALOR", "FÓRMULA / CRITÉRIO"], sk_rows, col_widths_cm=[5.5, 5.0, 7.5])

        ppp_ctx = extract_ppp_cba_context(
            indicators_summary=self.data.indicators_summary,
            cash_flows=self.data.cash_flows,
            assumptions=self.data.assumptions,
            sector=self.data.project.sector,
            promoter_type=getattr(self.data.project, "promoter_type", None),
        )
        if ppp_ctx:
            self._add_subhead("Análise Custo-Benefício Económico-Social (CBA) & Estrutura PPP")
            eirr_txt = f"{ppp_ctx['eirr']:.2f}%" if ppp_ctx.get("eirr") is not None else "N/A"
            vfm_txt = (
                f"{ppp_ctx['vfm_savings_pct']:+.2f}% vs PSC"
                if ppp_ctx.get("vfm_savings_pct") is not None
                else "N/A (Não PPP)"
            )
            cba_rows = [
                ["Tipologia do Promotor", ppp_ctx["promoter_label_pt"], "Enquadramento Institucional"],
                ["ENPV (VAL Social 10%)", self._money(ppp_ctx.get("enpv") or 0.0), "AfDB / Banco Mundial: > 0"],
                ["EIRR & Rácio BCR", f"{eirr_txt} · {float(ppp_ctx.get('bcr') or 0.0):.2f}x", "EIRR >= 10,0% · BCR >= 1,00x"],
                ["Value for Money (VfM)", vfm_txt, "Eficiência PPP vs Comparador PSC"],
                ["Subvenção VGF / Cap. Priv. Líq.", f"{self._money(ppp_ctx['vgf_grant_amount'])} / {self._money(ppp_ctx['net_private_investment'])}", "Viability Gap Funding + Invest. Líquido"],
                ["Faseamento Construção (EPC)", f"{int(ppp_ctx['construction_years'])} Ano(s)", "Período de carência até operação"],
            ]
            self._add_styled_table(
                ["INDICADOR ECONÓMICO / PPP", "VALOR APURADO", "CRITÉRIO AfDB / BANCO MUNDIAL"],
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
        )
        v_idx = vu["vuiff_index"]
        v_bnk = vu["banking"]
        v_inv = vu["investment"]
        st = vu["strategic_alignment"]

        self._add_chapter_banner(
            "VUIFF",
            "Metodologia Universal VUIFF v1.0 (22 Capítulos · Score 0–100)",
            "PESTEL, Governança, Legal/PPPs, Bancos (MIRR/LLCR/ICR), Doadores & Índice Universal de Viabilidade",
        )

        self._add_subhead("Enquadramento Estratégico (ODS / Agenda 2063 / SADC) & Análise PESTEL")
        p_rows = [[dim, txt] for dim, txt in vu["pestel"]]
        p_rows.append(["ODS / Agenda 2063 / SADC", f"{st['national_strategy']} · {', '.join(st['sdgs'])}"])
        self._add_styled_table(["DIMENSÃO", "ANÁLISE CONTEXTUAL VUIFF"], p_rows, col_widths_cm=[4.8, 13.2], font_pt=8.2)

        self._add_subhead("Estudo Institucional, Governança (Anti-Corrupção) & Enquadramento Legal")
        gl_rows = [[f"Governança · {k}", v] for k, v in vu["institutional_governance"]]
        gl_rows += [[f"Legal · {k}", v] for k, v in vu["legal_regulatory"]]
        self._add_styled_table(["PILAR INSTITUCIONAL / LEGAL", "ESPECIFICAÇÃO E CONFORMIDADE"], gl_rows, col_widths_cm=[5.2, 12.8], font_pt=8.2)

        self._add_subhead("Avaliação para Bancos & Investimento (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Garantias)")
        mirr_s = f"{v_inv['mirr']:.2f}%" if v_inv.get("mirr") is not None else "N/A"
        llcr_s = f"{v_bnk['llcr']:.2f}x" if v_bnk.get("llcr") is not None else "N/A"
        icr_s = f"{v_bnk['icr_min']:.2f}x" if v_bnk.get("icr_min") is not None else "N/A"
        coll_s = f"{v_bnk['collateral_coverage']:.2f}x" if v_bnk.get("collateral_coverage") is not None else "N/A"
        bnk_rows = [
            ["MIRR (TIR Modificada) & EVA Médio", f"MIRR {mirr_s} · EVA {self._money(v_inv.get('eva_avg') or 0.0)}", "MIT / UNIDO: MIRR > WACC"],
            ["DSCR Mínimo / Médio", f"{v_bnk.get('dscr_min') or 'N/A'}x / {v_bnk.get('dscr_avg') or 'N/A'}x", ">= 1.25x (IFC/AfDB)"],
            ["LLCR (Loan Life Coverage Ratio)", llcr_s, ">= 1.25x"],
            ["ICR Mínimo (EBIT / Juros)", icr_s, ">= 2.00x"],
            ["Debt Capacity & Collateral Coverage", f"{self._money(v_bnk.get('debt_capacity') or 0.0)} · {coll_s}", "Garantias >= 1.20x"],
        ]
        self._add_styled_table(["INDICADOR BANCÁRIO VUIFF", "VALOR APURADO", "REFERÊNCIA"], bnk_rows, col_widths_cm=[5.8, 6.4, 5.8], font_pt=8.2)

        self._add_subhead("Matriz de 9 Riscos, Sensibilidade (±10/20%/Inflação/Câmbio) & 4 Cenários IFC (incl. Stress)")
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
        self._add_styled_table(["CENÁRIO IFC", "PREMISSAS", "NPV", "IRR", "PARECER"], sc_rows, col_widths_cm=[3.4, 6.0, 3.6, 2.2, 2.8], font_pt=8.0)

        self._add_subhead("Avaliação Social & Doadores / Cooperação Internacional")
        don_rows = [[k, v, e] for k, v, e in vu["donor_cooperation"]]
        self._add_styled_table(["PILAR DE COOPERAÇÃO", "EVIDÊNCIA", "SUSTENTABILIDADE & SADC"], don_rows, col_widths_cm=[4.4, 6.8, 6.8], font_pt=8.0)

        self._add_subhead(f"Índice Universal de Viabilidade VUIFF v1.0: {v_idx['overall_score']:.1f} / 100 ({v_idx['rating']}) — {v_idx['decision']}")
        idx_rows = [
            [pr["label"], f"{pr['weight_pct']}%", f"{pr['score']:.1f} / 100", f"{pr['weighted_points']:.2f} pts"]
            for pr in v_idx["pillars"]
        ]
        idx_rows.append([("SCORE UNIVERSAL VUIFF TOTAL", True), "100%", f"{v_idx['overall_score']:.1f} / 100", f"{v_idx['rating']} · {v_idx['decision']}"])
        self._add_styled_table(["PILAR VUIFF", "PESO", "NOTA", "CONTRIBUIÇÃO / DECISÃO"], idx_rows, col_widths_cm=[6.2, 2.2, 3.4, 6.2], font_pt=8.5)
        from app.infrastructure.docx.docx_charts import render_vuiff_pillars_png

        p_list = v_idx["pillars"]
        if p_list:
            best_p = max(p_list, key=lambda x: float(x.get("score") or 0.0))
            low_p = min(p_list, key=lambda x: float(x.get("score") or 0.0))
            self._add_insight_box(
                "Interpretação do Score VUIFF v1.0",
                f"Pontuação consolidada de {v_idx['overall_score']:.1f}/100 ({v_idx['rating']} — {v_idx['decision']}). "
                f"Destaque máximo em {best_p['label']} ({best_p['score']:.1f}/100) e maior espaço de mitigação em {low_p['label']} ({low_p['score']:.1f}/100).",
            )
            vuiff_png = render_vuiff_pillars_png(
                pillars=p_list,
                overall_score=float(v_idx["overall_score"]),
                decision=str(v_idx["decision"]),
                primary_hex=self.primary_hex,
                accent_hex=self.accent_hex,
            )
            self._add_chart_image(vuiff_png, "Gráfico 3 — Desempenho ponderado nos 8 Pilares Universais VUIFF v1.0.")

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
            )
            eq_doc = compute_equity_valuation_metrics(
                cash_flows=self.data.cash_flows,
                indicators_summary=self.data.indicators_summary,
                assumptions=self.data.assumptions,
                exchange_rate=float(self.data.exchange_rate or 1.0),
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
                    f"Análise Especializada — {sp_inst['short_name']} (Score {inst_doc['institutional_score']:.1f}/100 · {inst_doc['decision']})",
                    inst_doc["commentary"].replace("<b>", "").replace("</b>", ""),
                )
                unido_d = inst_doc.get("unido_dossier")
                if unido_d:
                    self._add_subhead(f"Pacote de Investimento Inicial COMFAR ({unido_d['project_mode']})")
                    self._add_styled_table(
                        ["COMPONENTE UNIDO", f"VALOR ({self.currency})", "PESO", "COMPOSIÇÃO & OBSERVAÇÃO"],
                        unido_d["investment_package_rows"],
                        col_widths_cm=[5.6, 3.4, 1.5, 7.5],
                        font_pt=8.0,
                    )
                    self._add_subhead("Programa de Produção & Curva de Ramp-Up Industrial (Capacidade, OEE & Break-Even)")
                    self._add_styled_table(
                        ["EXERCÍCIO", "CAPAC.", "OEE", "RECEITA", "OPEX / COGS", "EBITDA %", "VS BREAK-EVEN"],
                        unido_d["rampup_rows"],
                        col_widths_cm=[1.7, 1.5, 1.5, 3.6, 3.6, 1.9, 4.2],
                        font_pt=7.8,
                    )
                    self._add_subhead(unido_d["module6_title"])
                    self._add_styled_table(
                        ["DIMENSÃO UNIDO MÓDULO 6", "VALOR / PARÂMETRO APURADO", "LEITURA TÉCNICA"],
                        unido_d["module6_rows"],
                        col_widths_cm=[5.4, 4.4, 8.2],
                        font_pt=8.0,
                    )
                    self._add_insight_box(
                        "Parecer UNIDO — Greenfield vs Expansão",
                        unido_d["module6_comment"].replace("<b>", "").replace("</b>", ""),
                    )
                    self._add_subhead("Matriz de Preocupações dos 5 Participantes (UNIDO Módulo 7: 1=Muito Imp. · 2=Imp. · 3=Sec.)")
                    self._add_styled_table(
                        ["CRITÉRIO", "INVESTIDOR", "FINANCIADOR", "REGULADOR", "GARANTE", "FORNECEDOR", "EVIDÊNCIA"],
                        unido_d["participants_rows"],
                        col_widths_cm=[2.7, 2.0, 2.0, 2.0, 1.9, 2.0, 5.4],
                        font_pt=7.5,
                    )
                    self._add_subhead("Estrutura WBS, Caminho Crítico CPM & Matriz de Responsabilidades UNIDO (A–G)")
                    self._add_styled_table(
                        ["ACTIVIDADE WBS", "PRECED.", "DURAÇÃO", "JANELA ES → EF", "CRÍTICO / FOLGA", "MATRIZ UNIDO (A–G)"],
                        unido_d["cpm_wbs_rows"],
                        col_widths_cm=[4.4, 1.5, 1.8, 2.8, 2.7, 4.8],
                        font_pt=7.5,
                    )
                    self._add_subhead("Auditoria Automática dos 12 Alertas Clássicos do Avaliador UNIDO (Caveats)")
                    self._add_styled_table(
                        ["ALERTA CLÁSSICO UNIDO", "EVIDÊNCIA QUANTITATIVA", "ESTADO", "ACÇÃO PREVENTIVA"],
                        unido_d["caveats_12_rows"],
                        col_widths_cm=[4.7, 4.1, 1.9, 7.3],
                        font_pt=7.8,
                    )

    def _build_budgets_and_certification(self) -> None:
        self._build_bankable_manual_summary()
        p = self.data.project
        rep_name = p.rep_full_name or p.owner_name or "Promotor Responsável"
        rep_role = p.rep_role or "Sócio-Gerente / Director Geral"
        self._add_chapter_banner(
            "VII",
            "Orçamentos, Auditoria & Certificação Digital",
            "Rastreabilidade Criptográfica e Termo de Responsabilidade",
        )
        budgets = self.data.budgets or []
        if budgets:
            b_rows = [
                [
                    b.get("number") or "ORC",
                    b.get("title") or "Orçamento Técnico",
                    self._money(b.get("total")),
                    str(b.get("status") or "Aprovado").upper(),
                ]
                for b in budgets
            ]
            self._add_styled_table(
                ["N.º ORÇAMENTO", "DESCRIÇÃO", "TOTAL", "ESTADO"],
                b_rows,
                col_widths_cm=[3.5, 7.5, 4.2, 2.8],
                right_align_cols={2},
                center_align_cols={3},
            )

        self._add_body(
            f"O promotor «{p.company_name or p.name}», representado por {rep_name} ({rep_role}), "
            f"declara sob compromisso de honra a veracidade dos dados financeiros e orçamentais apresentados. "
            f"Registos de auditoria no sistema: {self.data.audit_trail_count}."
        )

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
            f"Autenticação Digital Oficial: {self.verification_url}\n"
            f"Hash Criptográfico SHA-256: {v_hash}"
        )
        vr.font.size = Pt(8.5)
        vr.font.color.rgb = self.text_muted_rgb

    def _build_academic_pedagogy_section(self) -> None:
        from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack

        include_guide = bool(getattr(self.data, "include_teacher_guide", True))
        pack = build_academic_pedagogical_pack(self.data, include_teacher_guide=include_guide)
        is_en = pack.get("language") == "en"

        # PED-I: Memória de Cálculo & Tabela de Actualização
        self._add_chapter_banner(
            "PED-I",
            "Step-by-Step Calculation Proof, CAPM & Discounting Table" if is_en else "Memória de Cálculo Passo-a-Passo, CAPM & Actualização",
            f"Open-Box Valuation · WACC {pack['wacc_pct']:.2f}% · Sovereign CAPM Ke={pack['capm_breakdown']['ke_usd_pct']:.2f}%"
            if is_en
            else f"Caixa Aberta Académica · WACC {pack['wacc_pct']:.2f}% · CAPM Soberano Ke={pack['capm_breakdown']['ke_usd_pct']:.2f}%",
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
            ["METRIC", "FORMULA", "REAL CASE SUBSTITUTION", "PEDAGOGICAL NOTE"]
            if is_en
            else ["INDICADOR", "FÓRMULA GERAL", "SUBSTITUIÇÃO REAL DO CASO", "ALERTA PEDAGÓGICO"],
            formula_rows,
            col_widths_cm=[3.5, 4.0, 5.2, 5.3],
            font_pt=8.0,
        )

        self._add_subhead(
            "Annual Proof — Free Cash Flow (FCFF) & Discount Factor (1 + WACC)^-t"
            if is_en
            else "Prova Matemática Anual — Fluxo Livre (FCFF) e Factor de Actualização (1 + WACC)^-t"
        )
        sched_rows = []
        yr_lbl = "Year" if is_en else "Ano"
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
            ["YEAR", "FCFF", "FACTOR (1+r)^-t", "PV", "CUMULATIVE PV", "CALCULATION"]
            if is_en
            else ["EXERCÍCIO", "FCFF", "FACTOR (1+r)^-t", "VA", "VA ACUMULADO", "MEMÓRIA DE CÁLCULO"],
            sched_rows,
            col_widths_cm=[2.0, 3.3, 2.5, 3.3, 3.4, 3.5],
            right_align_cols={1, 2, 3, 4},
            font_pt=8.0,
        )

        # PED-II: Conceitos-Chave & Glossário Bilingue
        self._add_chapter_banner(
            "PED-II",
            "Classroom Concepts & Bilingual Technical Glossary (EN / PT)" if is_en else "Conceitos-Chave de Aula & Glossário Técnico Bilingue (PT / EN)",
            "Methodological Foundations for University Seminars" if is_en else "Fundamentação Metodológica para Discussão em Seminário Universitário",
        )
        for callout in pack["didactic_callouts"]:
            self._add_subhead(callout["title"])
            self._add_body(callout["body"])

        self._add_subhead("Bilingual Technical Glossary (EN / PT)" if is_en else "Glossário Técnico Bilingue (Português / Inglês)")
        gloss_rows = [[(g[0], True), g[1], g[2]] for g in pack["glossary"]]
        self._add_styled_table(
            ["TERM / ACRONYM", "ENGLISH TERMINOLOGY", "DIDACTIC DEFINITION"]
            if is_en
            else ["SIGLA / TERMO", "TERMINOLOGIA INGLESA", "DEFINIÇÃO DIDÁCTICA"],
            gloss_rows,
            col_widths_cm=[3.4, 4.8, 9.8],
            font_pt=8.0,
        )

        # PED-III: Guião de Caso de Estudo & Gabarito
        self._add_chapter_banner(
            "PED-III",
            "University Case Study & Seminar / Exam Questions (6 Questions)" if is_en else "Caso de Estudo Universitário & Questões de Seminário / Exame",
            (
                "6 Practical Questions Derived from Real Project Numbers" + (" · Includes Instructor Key" if include_guide else " · Student Edition (No Key)")
                if is_en
                else "6 Questões Práticas Baseadas nos Números Reais do Projecto" + (" · Inclui Gabarito do Docente" if include_guide else " · Edição do Estudante (Sem Gabarito)")
            ),
        )
        q_rows = [
            [(f"Q{q['num']}", True), q["question"], q["objective"]]
            for q in pack["case_study_questions"]
        ]
        self._add_styled_table(
            ["#", "QUESTION PROMPT", "LEARNING OBJECTIVE"]
            if is_en
            else ["#", "ENUNCIADO DA QUESTÃO", "OBJECTIVO DE APRENDIZAGEM"],
            q_rows,
            col_widths_cm=[1.1, 11.4, 5.5],
            center_align_cols={0},
            font_pt=8.2,
        )

        if include_guide:
            self._add_subhead(
                "INSTRUCTOR GUIDE — Annotated Solution Key & Grading Notes"
                if is_en
                else "MÓDULO DO DOCENTE — Gabarito Comentado & Notas de Correcção"
            )
            g_rows = [
                [(f"Q{q['num']}", True), q["teacher_answer"]]
                for q in pack["case_study_questions"]
            ]
            self._add_styled_table(
                ["#", "MODEL SOLUTION & GRADING PARAMETERS"]
                if is_en
                else ["#", "SOLUÇÃO REFERÊNCIA & PARÂMETROS DE AVALIAÇÃO"],
                g_rows,
                col_widths_cm=[1.2, 16.8],
                center_align_cols={0},
                font_pt=8.2,
            )

        # REF: Bibliografia Académica & Normativa
        self._add_chapter_banner(
            "REF",
            "Academic Bibliography & Regulatory Standards (IFRS / AfDB / Host Country)"
            if is_en
            else "Bibliografia Académica & Referencial Normativo (África / IFRS / BNA)",
            "Core Corporate Finance Textbooks & Applied Continental Standards"
            if is_en
            else "Fontes Clássicas de Finanças Corporativas e Regulamentação Bancária Aplicada",
        )
        bib_rows = [[(b[0], True), b[1], b[2], b[3]] for b in pack["bibliography"]]
        self._add_styled_table(
            ["REF", "AUTHOR / INSTITUTION", "WORK / STANDARD", "CASE APPLICATION"]
            if is_en
            else ["REF", "AUTOR(ES) / INSTITUIÇÃO", "OBRA / DIPLOMA LEGAL", "APLICAÇÃO NO CASO"],
            bib_rows,
            col_widths_cm=[1.1, 4.6, 5.8, 6.5],
            center_align_cols={0},
            font_pt=8.0,
        )
