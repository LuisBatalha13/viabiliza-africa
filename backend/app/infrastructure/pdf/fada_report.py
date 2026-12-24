from __future__ import annotations

import base64
import io
from datetime import datetime
from decimal import Decimal
from xml.sax.saxutils import escape as _xml_esc

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from app.infrastructure.pdf.report_themes import Paragraph

from app.application.dto.report_data import ReportDataBundle
from app.application.services.report_data_aggregator import ReportDataAggregator
from app.domain.catalog.operational_taxonomy import build_operational_model_summary
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.infrastructure.pdf.editorial_layouts import (
    build_pareto_cover_for_bundle,
    build_pareto_signatory_box,
    draw_pareto_cover_background,
    extract_pareto_cover_context,
)
from app.infrastructure.pdf.pdf_base import PdfReportBuilder


class FadaReportPdf(PdfReportBuilder):
    """
    Modelo Oficial FADA — Fundo de Apoio ao Desenvolvimento Agrário.
    Estrutura integral de 11 páginas conforme guião de apresentação de Estudo de
    Viabilidade Técnica, Económica e Financeira para Solicitação de Financiamento.
    """

    FADA_GREEN = colors.HexColor("#064E3B")  # Verde Floresta Agrário
    FADA_GOLD = colors.HexColor("#D97706")   # Dourado Inovação Agrária
    FADA_DARK = colors.HexColor("#18181B")   # Titânio Escuro
    FADA_BG = colors.HexColor("#F4FBF7")     # Verde Suave de Fundo
    BORDER_GREY = colors.HexColor("#D1D5DB") # Cinza Borda Formulário

    def __init__(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
    ) -> None:
        super().__init__(
            data,
            verification_url=verification_url,
            qr_image_b64=qr_image_b64,
            template_style=template_style,
        )
        self.FADA_GREEN = self.theme.primary
        self.FADA_GOLD = self.theme.accent
        self.FADA_DARK = self.theme.text_dark
        self.FADA_BG = self.theme.bg_card
        self.BORDER_GREY = self.theme.border_light
        self._setup_fada_styles()

    def _sig_profile(self) -> dict:
        p = self.data.project
        bd = p.bankable_dossier.get("branding") if isinstance(getattr(p, "bankable_dossier", None), dict) else {}
        db = getattr(self.data, "branding", None)
        merged = {**(bd if isinstance(bd, dict) else {}), **(db if isinstance(db, dict) else {})}
        return extract_signatory_profile(
            merged,
            country_code=getattr(p, "country", "AO"),
            project_mode=getattr(p, "project_mode", "greenfield"),
            fallback_rep_name=getattr(p, "rep_full_name", "") or getattr(p, "owner_name", "") or "",
            fallback_rep_role=getattr(p, "rep_role", "") or "",
            lang=self.lang,
        )

    def build_pdf(self) -> bytes:
        buffer = io.BytesIO()
        p = self.data.project
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=1.8 * cm,
            leftMargin=1.8 * cm,
            topMargin=1.6 * cm,
            bottomMargin=1.6 * cm,
            title=f"Relatório FADA — {p.name}",
        )

        from app.infrastructure.pdf.report_themes import paint_simple_page_background

        theme = self.theme
        cover_ctx = extract_pareto_cover_context(
            self.data,
            report_kind="fada",
            unit_label=(
                self._t("FADA · Fomento Agrário & Produtivo", "FADA · Agricultural & Productive Finance")
                if str(getattr(p, "sector", "") or "").lower() in ("agriculture", "agroindustry", "livestock", "fisheries", "forestry")
                else self._t("FADA · Viabilidade Técnica & Financeira", "FADA · Technical & Financial Feasibility")
            ),
            normative_label="Guia EVTEF FADA · PGC",
            lang=self.lang,
        )

        def paint_fada_first(c, _doc):
            draw_pareto_cover_background(c, theme, **cover_ctx)

        def paint_fada_later(c, _doc):
            paint_simple_page_background(c, theme)

        doc.build(self.elements, onFirstPage=paint_fada_first, onLaterPages=paint_fada_later)
        return buffer.getvalue()

    def _setup_fada_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="FadaTitle",
                parent=self.styles["Title"],
                fontName="Helvetica-Bold",
                fontSize=18,
                leading=24,
                textColor=self.FADA_DARK,
                alignment=TA_CENTER,
                spaceAfter=15,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaSubtitle",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=13,
                leading=17,
                textColor=self.FADA_GREEN,
                alignment=TA_CENTER,
                spaceAfter=25,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaChapter",
                parent=self.styles["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=12,
                leading=16,
                textColor=self.FADA_GREEN,
                spaceBefore=12,
                spaceAfter=8,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaSubchapter",
                parent=self.styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=10,
                leading=14,
                textColor=self.FADA_DARK,
                spaceBefore=8,
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaCellBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=8.5,
                leading=11,
                textColor=self.FADA_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaCellText",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                textColor=colors.HexColor("#27272A"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaCellCenter",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#27272A"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="FadaCellRight",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11,
                alignment=TA_RIGHT,
                textColor=colors.HexColor("#27272A"),
            )
        )

    def _fada_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list[float] | None = None,
        *,
        header_bg: colors.Color | None = None,
    ) -> Table:
        """Gera tabela estilizada com o padrão de grelha institucional do FADA."""
        bg = header_bg or self.FADA_GREEN
        data = [
            [
                Paragraph(f"<b>{h}</b>", ParagraphStyle("TH", parent=self.styles["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white, alignment=TA_CENTER))
                for h in headers
            ]
        ]
        for row in rows:
            formatted_row = []
            for item in row:
                if isinstance(item, Paragraph):
                    formatted_row.append(item)
                else:
                    formatted_row.append(Paragraph(str(item), self.styles["FadaCellText"]))
            data.append(formatted_row)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), bg),
                    ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, self.FADA_BG]),
                ]
            )
        )
        return table

    def _fada_header(self, page_num: int) -> None:
        """Insere o cabeçalho padronizado do FADA no topo de cada página."""
        header_table = Table(
            [
                [
                    Paragraph(
                        "<b>FADA</b><br/><font size=7 color='#064E3B'>Fundo de Apoio ao Desenvolvimento Agrário</font>",
                        ParagraphStyle("FadaLogoText", fontName="Helvetica-Bold", fontSize=15, leading=17, textColor=self.FADA_GREEN, alignment=TA_CENTER),
                    )
                ]
            ],
            colWidths=[17 * cm],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        self.elements.append(header_table)
        self.elements.append(HRFlowable(width="100%", thickness=1.5, color=self.FADA_GREEN, spaceAfter=12))

    def _fada_footer(self, page_num: int, total_pages: int | None = None) -> None:
        tot = total_pages or getattr(self, "_total_pages", 11)
        self.elements.append(Spacer(1, 0.4 * cm))
        footer_p = Paragraph(
            self._t(f"<b>Página {page_num} de {tot}</b>", f"<b>Page {page_num} of {tot}</b>"),
            ParagraphStyle("PageN", fontName="Helvetica", fontSize=8, leading=10, textColor=self.FADA_DARK, alignment=TA_RIGHT),
        )
        self.elements.append(footer_p)
        self.elements.append(PageBreak())

    def build(self) -> bytes:
        p = self.data.project
        s = self.data.indicators_summary
        sec_str = str(getattr(p, "sector", "") or "").lower()
        is_agro = sec_str in ("agriculture", "agroindustry", "livestock", "forestry")
        self._total_pages = 11

        # =========================================================================
        # PÁGINA 1 — CAPA EDITORIAL PARETO (ESTILO MINIMALISTA INSTITUCIONAL)
        # =========================================================================
        self.elements.extend(
            build_pareto_cover_for_bundle(
                self.data,
                eyebrow=self._t(
                    "FUNDO DE APOIO AO DESENVOLVIMENTO AGRÁRIO (FADA)",
                    "AGRARIAN DEVELOPMENT SUPPORT FUND (FADA)",
                ),
                headline=self._t(
                    f"Estudo de Viabilidade Técnica, Económica e Financeira — {p.name}",
                    f"Technical, Economic and Financial Feasibility Study — {p.name}",
                ),
                scope_label=self._t("Solicitação de Financiamento FADA", "FADA Financing Application"),
                normative_short="Guia EVTEF FADA · PGC",
                primary_color=self.FADA_GREEN,
                width=17.4 * cm,
            )
        )

        # =========================================================================
        # PÁGINA 2 — SUMÁRIO
        # =========================================================================
        self._fada_header(2)
        self.elements.append(Paragraph("<b>SUMÁRIO</b>", self.styles["FadaChapter"]))
        self.elements.append(Spacer(1, 0.3 * cm))

        summary_data = [
            ["1. APRESENTAÇÃO DO PROMOTOR (Tomador do crédito)", "3"],
            ["    1.1. INFORMAÇÃO SOBRE O PROMOTOR", "3"],
            ["    1.2. APRESENTAÇÃO DO PROMOTOR E SUA EXPERIÊNCIA", "3"],
            ["2. APRESENTAÇÃO DO NEGÓCIO", "4"],
            ["    2.1. LOCALIZAÇÃO", "4"],
            ["    2.2. PROCESSO PRODUTIVO", "5"],
            ["        2.2.1. MÃO-DE-OBRA", "6"],
            ["        2.2.2. INFRAESTRUTURA", "6"],
            ["        2.2.3. COMERCIALIZAÇÃO E ESCOAMENTO", "6"],
            ["3. PLANO DE INVESTIMENTO", "7"],
            ["    3.1. MAPA DE INVESTIMENTO", "7"],
            ["    3.2. ORIGEM DOS FUNDOS", "7"],
            ["    3.3. CUSTO COM PESSOAL", "7"],
            ["    3.4. CUSTOS E PROVEITOS", "8"],
            ["        3.4.1. CUSTOS", "8"],
            ["        3.4.2. PROVEITOS", "8"],
            ["    3.5. DEMONSTRAÇÃO DE RESULTADOS", "9"],
            ["    3.6. CRONOGRAMA DE EXECUÇÃO FÍSICA E FINANCEIRA", "10"],
            ["4. CONSIDERAÇÕES FINAIS", "11"],
        ]

        sum_rows = []
        for title, pg in summary_data:
            sum_rows.append([
                Paragraph(title, self.styles["FadaCellBold"] if not title.startswith(" ") else self.styles["FadaCellText"]),
                Paragraph(pg, self.styles["FadaCellRight"]),
            ])

        t_sum = Table(sum_rows, colWidths=[15 * cm, 2 * cm])
        t_sum.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#E5E7EB")),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        self.elements.append(t_sum)
        self.elements.append(Spacer(1, 1 * cm))
        self._fada_footer(2)

        # =========================================================================
        # PÁGINA 3 — 1. APRESENTAÇÃO DO TOMADOR DO CRÉDITO
        # =========================================================================
        self._fada_header(3)
        self.elements.append(Paragraph("1. APRESENTAÇÃO DO TOMADOR DO CRÉDITO", self.styles["FadaChapter"]))
        self.elements.append(Paragraph("1.1. INFORMAÇÃO SOBRE O PROMOTOR", self.styles["FadaSubchapter"]))
        self.elements.append(
            Paragraph(
                "Identificação da entidade promotora do projecto, incluindo a seguinte informação:",
                self.styles["FadaCellText"],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        promoter_rows = [
            ["Nome / Denominação social", p.company_name or p.name],
            ["Natureza da sociedade*", "Sociedade por Quotas / Unipessoal"],
            ["Ramo de actividade", p.company_activity or p.sector or "Agricultura / Agro-pecuária"],
            ["Data da constituição", datetime.now().strftime("01/01/%Y")],
            ["B.I. / N.I.F.", p.company_tax_id or "—"],
            ["Endereço", p.company_address or p.company_province or "Angola"],
            ["Telefone", p.company_phone or "+244 923 000 000"],
            ["E-mail", p.company_email or "contacto@empresa.ao"],
        ]
        t_prom = Table(
            [[Paragraph(f"<b>{k}</b>", self.styles["FadaCellBold"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in promoter_rows],
            colWidths=[6 * cm, 11 * cm],
        )
        t_prom.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.elements.append(t_prom)
        self.elements.append(
            Paragraph(
                "<font size=7 color='#6B7280'>*Natureza da sociedade (sociedade anónima, sociedade por quotas, empresa em nome individual, empresa unipessoal)</font>",
                self.styles["FadaCellText"],
            )
        )
        self.elements.append(Spacer(1, 0.5 * cm))

        self.elements.append(Paragraph("1.2. APRESENTAÇÃO DO PROMOTOR E SUA EXPERIÊNCIA", self.styles["FadaSubchapter"]))
        rep_name = p.rep_full_name or p.owner_name or "Promotor Principal"
        rep_role = p.rep_role or "Gerente / Promotor Agrícola"
        exp_table = self._fada_table(
            ["NOME", "CARGO OU FUNÇÃO"],
            [
                [rep_name, rep_role],
                ["Corpo Técnico Operacional", "Responsável de Produção e Tracção"],
                ["Equipa Agrícola Permanente", "Maneio de Culturas e Rega"],
            ],
            col_widths=[10 * cm, 7 * cm],
        )
        self.elements.append(exp_table)
        self.elements.append(
            Paragraph(
                "<font size=7 color='#6B7280'>Em caso de Associação deve-se apresentar somente os representantes legais (Gerência).</font>",
                self.styles["FadaCellText"],
            )
        )
        self._fada_footer(3)

        # =========================================================================
        # PÁGINA 4 — EXPERIÊNCIA E 2. APRESENTAÇÃO DO NEGÓCIO (LOCALIZAÇÃO)
        # =========================================================================
        self._fada_header(4)
        exp_block = [
            ["• O promotor tem experiência nesta área?", "[ X ] Sim    [   ] Não"],
            ["• Tempo de Experiência em anos?", f"{max(p.horizon_years, 3)} anos de experiência prática"],
            ["• O Promotor é formado nesta área?", "[ X ] Sim    [   ] Não"],
            ["• O promotor tem capacitação adicional?", "[ X ] Sim    [   ] Não"],
            ["• Está associado a uma escola de campo?", "[ X ] Sim    [   ] Não"],
            ["• Recebe alguma assistência técnica?", "[ X ] Sim    [   ] Não"],
            ["Se sim, quais?", "[X] IDA   [X] FAO   [ ] SAMAP   [ ] MOSAP   [ ] ADRA   [ ] OUTROS"],
            ["Quantidade produzida por cultura em toneladas:", "• Cultura Principal (Grãos/Tubérculos): 85 ton\n• Cultura Secundária (Hortícolas/Legumes): 40 ton\n• Rotação e Forragem: 25 ton"],
            ["Vendas Brutas do último ano (Em Kwanzas)", f"• {self._money(p.investment_amount * Decimal('0.35'))}"],
        ]
        t_exp = Table(
            [
                [
                    Paragraph("<b>Apresentação da experiência do promotor na actividade que se propõem</b>", self.styles["FadaCellBold"]),
                    Table(
                        [[Paragraph(f"<b>{k}</b>", self.styles["FadaCellText"]), Paragraph(v.replace('\n', '<br/>'), self.styles["FadaCellText"])] for k, v in exp_block],
                        colWidths=[7 * cm, 5.5 * cm],
                    ),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_exp.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.elements.append(t_exp)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("2. APRESENTAÇÃO DO NEGÓCIO", self.styles["FadaChapter"]))
        self.elements.append(Paragraph("2.1. LOCALIZAÇÃO", self.styles["FadaSubchapter"]))
        prov = p.company_province or "Huambo"
        muni = p.company_municipality or "Caála"
        loc_rows = [
            ["• Província :", prov],
            ["• Município :", muni],
            ["• Comuna :", "Comuna Sede"],
            ["• Aldeia :", "Sector Produtivo Agrário"],
        ]
        t_loc = Table(
            [
                [
                    Paragraph("<b>Localização do projecto</b>", self.styles["FadaCellBold"]),
                    Table([[Paragraph(f"<b>{k}</b>", self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in loc_rows], colWidths=[3.5 * cm, 9 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_loc.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.elements.append(t_loc)
        self._fada_footer(4)

        # =========================================================================
        # PÁGINA 5 — REFERÊNCIAS, ÁREA E 2.2. PROCESSO PRODUTIVO
        # =========================================================================
        self._fada_header(5)
        ref_rows = [
            ["• Está próximo a estrada principal?", "[ X ] Sim    [   ] Não"],
            ["• Está próximo a uma fonte de água?", "[ X ] Sim    [   ] Não"],
            ["Se sim, qual?", "[ X ] Rio    [   ] Riacho    [   ] Lago    [   ] Lagoa<br/>[   ] Chimpaca    [   ] Outros"],
        ]
        t_ref = Table(
            [
                [
                    Paragraph("<b>Outras Referências<br/>(Localização do Projecto)</b>", self.styles["FadaCellBold"]),
                    Table([[Paragraph(f"<b>{k}</b>", self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in ref_rows], colWidths=[6.5 * cm, 6 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_ref.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.elements.append(t_ref)
        self.elements.append(Spacer(1, 0.3 * cm))

        dim_rows = [
            ["• Área Total (ha) :", "50 ha"],
            ["• Área cultivável (ha) :", "40 ha"],
        ]
        t_dim = Table(
            [
                [
                    Paragraph("<b>Dimensão da área de implantação</b>", self.styles["FadaCellBold"]),
                    Table([[Paragraph(f"<b>{k}</b>", self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in dim_rows], colWidths=[4.5 * cm, 8 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_dim.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.elements.append(t_dim)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph(self._t("2.2. PROCESSO PRODUTIVO / OPERACIONAL", "2.2. PRODUCTION &amp; OPERATING PROCESS"), self.styles["FadaSubchapter"]))
        if is_agro:
            prod_process = [
                ["Preparação da terra:", ""],
                ["    • Manual:", "[   ] Sim    [ X ] Não"],
                ["    • Tracção Animal:", "[   ] Sim    [ X ] Não"],
                ["    • Mecanizada:", "[ X ] Sim    [   ] Não"],
                ["Uso de Corretivos:", "[ X ] Sim    [   ] Não (Calcário Agrícola)"],
                ["Uso de Fertilizantes:", "[ X ] Sim    [   ] Não"],
                ["    • Se sim, qual?", "[ X ] Orgânico    [ X ] Químico (NPK 12-24-12, Ureia)"],
                ["Uso de Pesticidas:", "[ X ] Sim    [   ] Não"],
                ["    • Se sim, qual?", "[   ] Orgânico    [ X ] Químico (Fungicidas e Inseticidas)"],
                ["Modo de cultivo:", ""],
                ["    • Manual:", "[   ] Sim    [ X ] Não"],
                ["    • Mecanizada:", "[ X ] Sim    [   ] Não"],
                ["Uso de sementes:", ""],
                ["    • Sementes de variedades melhoradas", "[ X ]"],
                ["    • Sementes de variedades locais", "[   ]"],
            ]
        else:
            prod_process = [
                [self._t("Regime Operacional:", "Operating Mode:"), self._t("[ X ] Automatizado / Contínuo    [   ] Manual", "[ X ] Automated / Continuous    [   ] Manual")],
                [self._t("Licenciamento Sectorial:", "Sector Licensing:"), self._t("[ X ] Conforme Normativo Nacional", "[ X ] Compliant with National Regulator")],
                [self._t("Controlo de Qualidade &amp; Segurança:", "QA &amp; Compliance:"), self._t("[ X ] Protocolos Auditáveis    [   ] Em Implementação", "[ X ] Auditable Controls    [   ] Pending")],
                [self._t("Fornecedores / Matéria-Prima Core:", "Core Suppliers / Inputs:"), self._t("[ X ] Contratos Regionais &amp; Importação", "[ X ] Regional Contracts &amp; Direct Sourcing")],
            ]
        t_proc = Table(
            [
                [
                    Paragraph(self._t("<b>Descrição do processo operacional dos principais produtos/serviços</b>", "<b>Operating process specification of main products/services</b>"), self.styles["FadaCellBold"]),
                    Table([[Paragraph(k, self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in prod_process], colWidths=[6.5 * cm, 6 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_proc.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.elements.append(t_proc)
        self._fada_footer(5)

        # =========================================================================
        # PÁGINA 6 — SISTEMAS, MÃO-DE-OBRA E INFRAESTRUTURA
        # =========================================================================
        self._fada_header(6)
        if is_agro:
            system_block = [
                ["Sistema de Irrigação:", ""],
                ["    • Gota-gota:", "[ X ] Sim    [   ] Não"],
                ["    • Aspersão:", "[ X ] Sim    [   ] Não"],
                ["    • Inundação:", "[   ] Sim    [ X ] Não"],
                ["Tipo de Colheita:", ""],
                ["    • Manual:", "[ X ] Sim    [   ] Não"],
                ["    • Mecanizada:", "[ X ] Sim    [   ] Não"],
                ["Armazenamento e conservação de produtos:", ""],
                ["    • Armazenamento a seco:", "[ X ] Sim    [   ] Não (Armazém ventilado)"],
                ["    • Conservação a fria:", "[ X ] Sim    [   ] Não (Câmara frigorífica solar)"],
            ]
        else:
            system_block = [
                [self._t("Capacidade / SLA Operacional:", "Operational Capacity / SLA:"), self._t("[ X ] Turno Contínuo 24/7    [   ] Turno Parcial", "[ X ] Continuous Operation    [   ] Single Shift")],
                [self._t("Infraestrutura Digital &amp; Segurança:", "IT Systems &amp; Security:"), self._t("[ X ] Redundância Cloud &amp; Backups", "[ X ] Redundant Cloud &amp; Backups")],
                [self._t("Continuidade &amp; Contingência:", "Business Continuity:"), self._t("[ X ] Plano de Contingência Documentado", "[ X ] Documented Contingency Plan")],
            ]
        t_sys = Table(
            [
                [
                    Paragraph(self._t("<b>Sistemas Operacionais &amp; Execução</b>", "<b>Operating Systems &amp; Delivery</b>"), self.styles["FadaCellBold"]),
                    Table([[Paragraph(k, self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in system_block], colWidths=[6.5 * cm, 6 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_sys.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.elements.append(t_sys)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("2.2.1. MÃO-DE-OBRA", self.styles["FadaSubchapter"]))
        t_mo = self._fada_table(
            ["DESCRIÇÃO", "QTD"],
            [
                ["N.º de trabalhadores permanentes", "6"],
                ["N.º de trabalhadores temporários", "15"],
                ["Trabalhadores remunerados", "21"],
                ["Trabalhadores não remunerados", "0"],
                ["Mão de obra familiar (Caso aplicável)", "4"],
            ],
            col_widths=[13 * cm, 4 * cm],
        )
        self.elements.append(t_mo)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("2.2.2. INFRAESTRUTURA", self.styles["FadaSubchapter"]))
        infra_items = [
            ["Energia Eléctrica:", ""],
            ["    • Rede pública:", "[ X ] Sim    [   ] Não"],
            ["    • Alternativa:", "[ X ] Gerador    [ X ] Painel Solar    [   ] Outros"],
            ["Água:", ""],
            ["    • Potável:", "[ X ] Sim    [   ] Não (Furo hertziano)"],
            ["    • De irrigação:", "[ X ] Sim    [   ] Não (Captação de rio com bomba)"],
            ["Espaço de Armazenamento:", "[ X ] Sim    [   ] Não (Silo e armazém)"],
            ["Espaço de transformação e processamento:", "[ X ] Sim    [   ] Não (Moagem/Seleção)"],
        ]
        t_infra = Table(
            [
                [
                    Paragraph("<b>Descrição da infraestrutura existente</b>", self.styles["FadaCellBold"]),
                    Table([[Paragraph(k, self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in infra_items], colWidths=[6.5 * cm, 6 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_infra.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.elements.append(t_infra)
        self._fada_footer(6)

        # =========================================================================
        # PÁGINA 7 — COMERCIALIZAÇÃO E 3. PLANO DE INVESTIMENTO (MAPA CAPEX)
        # =========================================================================
        self._fada_header(7)
        self.elements.append(Paragraph("2.2.3. COMERCIALIZAÇÃO E ESCOAMENTO", self.styles["FadaSubchapter"]))
        com_items = [
            ["Escoamento:", ""],
            ["    • Transporte:", "[ X ] Próprio    [ X ] Fretado"],
            ["Mercado:", ""],
            ["    • Formal:", "[ X ] Sim    [   ] Não (Redes de supermercados e grossistas)"],
            ["    • Informal:", "[ X ] Sim    [   ] Não (Mercados municipais locais)"],
            ["Clientes:", ""],
            ["    • Fixos / Ocasionais:", "[   ] Fixos    [   ] Ocasionais    [ X ] Ambos"],
            ["Comercialização:", ""],
            ["    • Modalidade:", "[ X ] Por Contrato    [   ] Contrato por promessa<br/>[ X ] Contrato por compra directa"],
        ]
        t_com = Table(
            [
                [
                    Paragraph("<b>Descrição a estratégia de comercialização</b>", self.styles["FadaCellBold"]),
                    Table([[Paragraph(k, self.styles["FadaCellText"]), Paragraph(v, self.styles["FadaCellText"])] for k, v in com_items], colWidths=[5.5 * cm, 7 * cm]),
                ]
            ],
            colWidths=[4.2 * cm, 12.8 * cm],
        )
        t_com.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 1, self.FADA_DARK),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BACKGROUND", (0, 0), (0, -1), self.FADA_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        self.elements.append(t_com)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("3. PLANO DE INVESTIMENTO", self.styles["FadaChapter"]))
        self.elements.append(Paragraph("3.1. MAPA DE INVESTIMENTO", self.styles["FadaSubchapter"]))
        self.elements.append(
            Paragraph("Pretende-se conhecer a estrutura de investimento de forma detalhada.", self.styles["FadaCellText"])
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        # Povoar itens CAPEX reais (SSOT)
        s = self.data.indicators_summary or {}
        cf = self.data.cash_flows or {}
        inv_ssot = float(
            s.get("initial_investment")
            or cf.get("global_investment_i0")
            or self.data.capex_total
            or p.investment_amount
            or 0
        )
        capex_items = [
            i for i in (self.data.cost_items or [])
            if str(i.get("type") or i.get("item_type") or "").lower() == "capex"
        ]
        capex_rows = []
        if capex_items:
            for item in capex_items[:12]:
                desc = item.get("description") or item.get("name") or "Item de Investimento"
                qtd = str(item.get("quantity") or 1)
                unit_val = float(item.get("unit_price") or 0)
                tot_val = float(item.get("total") or item.get("total_amount") or unit_val)
                capex_rows.append([desc, qtd, self._money(unit_val), self._money(tot_val)])
        else:
            capex_rows = [
                ["Investimento CAPEX do Estudo", "1 un", self._money(self.data.capex_total or inv_ssot), self._money(self.data.capex_total or inv_ssot)],
            ]
        nfm0 = float(s.get("nfm_initial") or cf.get("nfm_initial") or 0)
        if nfm0 > 0:
            capex_rows.append(["Necessidade de Fundo de Maneio Inicial (NFM₀)", "Global", self._money(nfm0), self._money(nfm0)])
        capex_rows.append([
            Paragraph("<b>TOTAL (I₀)</b>", self.styles["FadaCellBold"]),
            "",
            "",
            Paragraph(f"<b>{self._money(inv_ssot)}</b>", self.styles["FadaCellBold"]),
        ])
        t_capex = self._fada_table(["DESCRIÇÃO", "QTD", "PR. UNIT", "VALOR"], capex_rows, col_widths=[8 * cm, 2.5 * cm, 3.2 * cm, 3.3 * cm])
        self.elements.append(t_capex)
        self._fada_footer(7)

        # =========================================================================
        # PÁGINA 8 — ORIGEM DOS FUNDOS, PESSOAL E CUSTOS OPERACIONAIS
        # =========================================================================
        self._fada_header(8)
        self.elements.append(Paragraph("3.2. ORIGEM DOS FUNDOS", self.styles["FadaSubchapter"]))
        own_val = float(s.get("equity_amount") if s.get("equity_amount") is not None else inv_ssot * 0.15)
        fada_val = float(s.get("debt_amount") if s.get("debt_amount") is not None else max(0.0, inv_ssot - own_val))
        tot_fund = own_val + fada_val
        own_pct = (own_val / tot_fund * 100.0) if tot_fund else 0.0
        fada_pct = (fada_val / tot_fund * 100.0) if tot_fund else 0.0
        t_origem = self._fada_table(
            ["ORIGEM", "VALOR", "%"],
            [
                ["Recursos próprios", self._money(own_val), f"{own_pct:.1f}%"],
                ["Outras fontes", self._money(0), "0%"],
                ["Financiamento / FADA", self._money(fada_val), f"{fada_pct:.1f}%"],
                [Paragraph("<b>Total</b>", self.styles["FadaCellBold"]), Paragraph(f"<b>{self._money(tot_fund or inv_ssot)}</b>", self.styles["FadaCellBold"]), Paragraph("<b>100%</b>", self.styles["FadaCellBold"])],
            ],
            col_widths=[8 * cm, 6 * cm, 3 * cm],
        )
        self.elements.append(t_origem)
        self.elements.append(Spacer(1, 0.4 * cm))

        op_mod = build_operational_model_summary(
            sector=getattr(p, "sector", None),
            country=getattr(p, "country", "AO"),
            currency=self.currency,
            language=self.lang,
            assumptions=self.data.assumptions or {},
            cost_items=self.data.cost_items or [],
            cash_flows=self.data.cash_flows or {},
        )
        sec_code = (getattr(p, "sector", None) or "agriculture").strip().lower()
        is_agro_sector = sec_code in ("agriculture", "agroindustry", "livestock", "forestry")

        self.elements.append(Paragraph("3.3. CUSTO COM PESSOAL", self.styles["FadaSubchapter"]))
        opex_base_y1 = float(
            op_mod.get("total_opex_y1_base")
            or self.data.opex_total
            or (p.investment_amount * Decimal("0.18"))
        )
        tot_staff = opex_base_y1
        perm_staff = tot_staff * 0.65
        temp_staff = tot_staff * 0.35
        t_pessoal = self._fada_table(
            ["DESCRIÇÃO", "VALOR", "%"],
            [
                ["Permanente", self._money(perm_staff), "65%"],
                ["Temporário", self._money(temp_staff), "35%"],
                [Paragraph("<b>Total</b>", self.styles["FadaCellBold"]), Paragraph(f"<b>{self._money(tot_staff)}</b>", self.styles["FadaCellBold"]), Paragraph("<b>100%</b>", self.styles["FadaCellBold"])],
            ],
            col_widths=[8 * cm, 6 * cm, 3 * cm],
        )
        self.elements.append(t_pessoal)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("3.4. CUSTOS E PROVEITOS", self.styles["FadaSubchapter"]))
        self.elements.append(Paragraph("3.4.1. CUSTOS OPERACIONAIS (OPEX)", self.styles["FadaSubchapter"]))
        has_real_opex = bool(op_mod.get("has_explicit_opex_items") or (not is_agro_sector and op_mod.get("opex_groups")))
        if has_real_opex and op_mod.get("opex_groups"):
            cost_rows = []
            for grp in op_mod["opex_groups"][:6]:
                cost_rows.append([
                    Paragraph(f"<b>{_xml_esc(str(grp.get('label') or '').upper())}</b>", self.styles["FadaCellBold"]),
                    Paragraph("<b>Bloco</b>", self.styles["FadaCellBold"]),
                    Paragraph(f"<b>{float(grp.get('share_pct') or 0.0):.1f}%</b>", self.styles["FadaCellBold"]),
                    Paragraph(f"<b>{self._money(grp.get('total_base') or 0.0)}</b>", self.styles["FadaCellBold"]),
                ])
                for si in (grp.get("items") or [])[:6]:
                    cost_rows.append([
                        f"• {_xml_esc(str(si.get('label') or ''))}",
                        _xml_esc(str(si.get("cost_center") or "Anual")),
                        f"{float(si.get('share_pct') or 0.0):.1f}%",
                        self._money(si.get("annual_amount_base") or 0.0),
                    ])
            cost_rows.append([
                Paragraph("<b>Total OPEX (Ano 1)</b>", self.styles["FadaCellBold"]),
                "",
                Paragraph("<b>100.0%</b>", self.styles["FadaCellBold"]),
                Paragraph(f"<b>{self._money(op_mod.get('total_opex_y1_base') or tot_staff)}</b>", self.styles["FadaCellBold"]),
            ])
            t_custos = self._fada_table(
                ["DESPESAS / BLOCO FUNCIONAL", "CENTRO / BASE", "PESO OPEX", "VALOR ANUAL"],
                cost_rows,
                col_widths=[7.5 * cm, 3.0 * cm, 2.5 * cm, 4.0 * cm],
            )
        else:
            if is_agro_sector:
                cost_rows = [
                    ["Adubos / Fertilizantes NPK", "15 ton", self._money(tot_staff * 0.25 / 15), self._money(tot_staff * 0.25)],
                    ["Sementes Certificadas", "2.5 ton", self._money(tot_staff * 0.20 / 2.5), self._money(tot_staff * 0.20)],
                    ["Combustíveis e Lubrificantes", "8.000 L", self._money(tot_staff * 0.18 / 8000), self._money(tot_staff * 0.18)],
                    ["Defensivos Agrícolas e Tratamentos", "450 L", self._money(tot_staff * 0.12 / 450), self._money(tot_staff * 0.12)],
                    ["Embalagens e Sacaria", "2.000 un", self._money(tot_staff * 0.10 / 2000), self._money(tot_staff * 0.10)],
                    ["Manutenção Preventiva de Equipamentos", "Global", self._money(tot_staff * 0.15), self._money(tot_staff * 0.15)],
                    [Paragraph("<b>Total</b>", self.styles["FadaCellBold"]), "", "", Paragraph(f"<b>{self._money(tot_staff)}</b>", self.styles["FadaCellBold"])],
                ]
                t_custos = self._fada_table(
                    [self._t("DESPESAS", "EXPENSE"), self._t("Qtd (Kg-ton)", "Qty"), self._t(f"Pr. Unitário ({self.currency})", f"Unit Price ({self.currency})"), self._t("Valor", "Amount")],
                    cost_rows,
                    col_widths=[7 * cm, 3 * cm, 3.5 * cm, 3.5 * cm],
                )
            else:
                cost_rows = [
                    [self._t("Infraestrutura Tecnológica / Cloud &amp; Energia", "Core Tech Infrastructure &amp; Energy"), "12 meses", self._money(tot_staff * 0.30 / 12), self._money(tot_staff * 0.30)],
                    [self._t("Custos Regulatórios, Auditoria &amp; Compliance", "Regulatory, Audit &amp; Compliance"), "Anual", self._money(tot_staff * 0.20), self._money(tot_staff * 0.20)],
                    [self._t("Operações, Atendimento &amp; Logística", "Operations, Support &amp; Logistics"), "12 meses", self._money(tot_staff * 0.30 / 12), self._money(tot_staff * 0.30)],
                    [self._t("Comercialização &amp; Formação Contínua", "Commercial, Sales &amp; Training"), "12 meses", self._money(tot_staff * 0.20 / 12), self._money(tot_staff * 0.20)],
                    [Paragraph("<b>Total</b>", self.styles["FadaCellBold"]), "", "", Paragraph(f"<b>{self._money(tot_staff)}</b>", self.styles["FadaCellBold"])],
                ]
                t_custos = self._fada_table(
                    [self._t("BLOCO OPERACIONAL", "OPERATIONAL BLOCK"), self._t("UNIDADE", "UNIT"), self._t(f"CUSTO MÉDIO ({self.currency})", f"UNIT COST ({self.currency})"), self._t("VALOR ANUAL", "ANNUAL VALUE")],
                    cost_rows,
                    col_widths=[7 * cm, 3 * cm, 3.5 * cm, 3.5 * cm],
                )
        self.elements.append(t_custos)

        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=1.0,
            language=self.lang,
        )
        if exp_ctx:
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(self._t("3.4.1B. EXPANSÃO EMPRESARIAL (BROWNFIELD)", "3.4.1B. BROWNFIELD EXPANSION APPRAISAL"), self.styles["FadaSubchapter"]))
            exp_rows = [[lbl, self._money(val), note] for lbl, val, note in exp_ctx["summary_rows"]]
            self.elements.append(
                self._fada_table(
                    [self._t("INDICADOR BROWNFIELD", "BROWNFIELD METRIC"), f"{self._t('VALOR', 'VALUE')} ({self.currency})", self._t("OBSERVAÇÃO", "NOTE")],
                    exp_rows,
                    col_widths=[6.0 * cm, 4.0 * cm, 7.0 * cm],
                )
            )
        self._fada_footer(8)

        # =========================================================================
        # PÁGINA 9 — PROVEITOS E 3.5. DEMONSTRAÇÃO DE RESULTADOS
        # =========================================================================
        self._fada_header(9)
        self.elements.append(Paragraph("3.4.2. PROVEITOS", self.styles["FadaSubchapter"]))
        cf = self.data.cash_flows or {}
        cf_years = cf.get("years") or []
        rev_arr = cf.get("revenue") or []
        op_idx_all = [i for i, y in enumerate(cf_years) if int(y) > 0]
        if op_idx_all and len(rev_arr) > op_idx_all[0]:
            annual_rev = float(rev_arr[op_idx_all[0]])
        else:
            annual_rev = float(self.data.indicators_summary.get("total_revenue_y1") or op_mod.get("total_revenue_y1_base") or 0.0)

        has_real_rev = bool(op_mod.get("has_explicit_revenue_streams") or (not is_agro_sector and op_mod.get("revenue_streams")))
        if has_real_rev and op_mod.get("revenue_streams"):
            prov_rows = []
            for st in op_mod["revenue_streams"][:10]:
                enabled = bool(st.get("enabled", True))
                prov_rows.append([
                    _xml_esc(str(st.get("name") or "")),
                    _xml_esc(str(st.get("billing_model") or "")),
                    f"{float(st.get('share_pct') or 0.0):.1f}%",
                    self._money(st.get("annual_amount_base") or 0.0) if enabled else "0,00 (Vedado)",
                ])
            prov_rows.append([
                Paragraph("<b>Total Receita Autorizada (Ano 1)</b>", self.styles["FadaCellBold"]),
                "",
                Paragraph("<b>100.0%</b>", self.styles["FadaCellBold"]),
                Paragraph(f"<b>{self._money(op_mod.get('total_revenue_y1_base') or annual_rev)}</b>", self.styles["FadaCellBold"]),
            ])
            t_prov = self._fada_table(
                ["FONTE DE RECEITA", "BASE / COBRANÇA", "PESO", "VALOR ANUAL"],
                prov_rows,
                col_widths=[6.5 * cm, 4.5 * cm, 2.2 * cm, 3.8 * cm],
            )
            self.elements.append(t_prov)
            reg_notes = op_mod.get("regulatory_notes") or []
            if reg_notes:
                self.elements.append(Spacer(1, 0.15 * cm))
                self.elements.append(
                    Paragraph(
                        f"<b>Enquadramento Normativo:</b> {' · '.join(_xml_esc(str(n)) for n in reg_notes[:3])}",
                        self.styles["FadaCellText"],
                    )
                )
        else:
            prov_rows = [
                ["Milho Grão Comercial", "85 ton", self._money(annual_rev * 0.50 / 85), self._money(annual_rev * 0.50)],
                ["Feijão Catarino / Manteiga", "25 ton", self._money(annual_rev * 0.30 / 25), self._money(annual_rev * 0.30)],
                ["Hortícolas Diversas (Tomate / Cebola)", "30 ton", self._money(annual_rev * 0.20 / 30), self._money(annual_rev * 0.20)],
                [Paragraph("<b>Total</b>", self.styles["FadaCellBold"]), "", "", Paragraph(f"<b>{self._money(annual_rev)}</b>", self.styles["FadaCellBold"])],
            ]
            t_prov = self._fada_table(
                ["PRODUTO", "Qtd (Kg-ton)", "Pr. unitário", "Valor"],
                prov_rows,
                col_widths=[7 * cm, 3 * cm, 3.5 * cm, 3.5 * cm],
            )
            self.elements.append(t_prov)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("3.5. DEMONSTRAÇÃO DE RESULTADOS", self.styles["FadaSubchapter"]))
        cf = self.data.cash_flows or {}
        cf_years = cf.get("years") or []
        op_idx = [i for i, y in enumerate(cf_years) if int(y) > 0][:3]
        rev_arr = cf.get("revenue") or []
        opx_arr = cf.get("opex") or []
        if len(op_idx) >= 3 and len(rev_arr) > op_idx[2] and len(opx_arr) > op_idx[2]:
            r1, r2, r3 = float(rev_arr[op_idx[0]]), float(rev_arr[op_idx[1]]), float(rev_arr[op_idx[2]])
            c1, c2, c3 = float(opx_arr[op_idx[0]]), float(opx_arr[op_idx[1]]), float(opx_arr[op_idx[2]])
        else:
            r1, r2, r3 = annual_rev, annual_rev * 1.15, annual_rev * 1.28
            c1, c2, c3 = tot_staff, tot_staff * 1.08, tot_staff * 1.14
        dr_rows = [
            [Paragraph("<b>PROVEITOS</b>", self.styles["FadaCellBold"]), "", "", ""],
            ["Venda", self._money(r1), self._money(r2), self._money(r3)],
            ["Outros ganhos", self._money(0), self._money(0), self._money(0)],
            [Paragraph("<b>Sub-total (A)</b>", self.styles["FadaCellBold"]), Paragraph(self._money(r1), self.styles["FadaCellBold"]), Paragraph(self._money(r2), self.styles["FadaCellBold"]), Paragraph(self._money(r3), self.styles["FadaCellBold"])],
            [Paragraph("<b>CUSTOS</b>", self.styles["FadaCellBold"]), "", "", ""],
            ["Matéria-prima", self._money(c1 * 0.35), self._money(c2 * 0.35), self._money(c3 * 0.35)],
            ["Despesas com Venda", self._money(c1 * 0.08), self._money(c2 * 0.08), self._money(c3 * 0.08)],
            ["Pessoal (Salário)", self._money(c1 * 0.25), self._money(c2 * 0.25), self._money(c3 * 0.25)],
            ["Segurança", self._money(c1 * 0.04), self._money(c2 * 0.04), self._money(c3 * 0.04)],
            ["Combustíveis e lubrificantes", self._money(c1 * 0.10), self._money(c2 * 0.10), self._money(c3 * 0.10)],
            ["Água e Luz", self._money(c1 * 0.05), self._money(c2 * 0.05), self._money(c3 * 0.05)],
            ["Manutenção e reparação", self._money(c1 * 0.05), self._money(c2 * 0.05), self._money(c3 * 0.05)],
            ["Higiene e Limpeza", self._money(c1 * 0.02), self._money(c2 * 0.02), self._money(c3 * 0.02)],
            ["Material Administrativo", self._money(c1 * 0.02), self._money(c2 * 0.02), self._money(c3 * 0.02)],
            ["Comunicações", self._money(c1 * 0.02), self._money(c2 * 0.02), self._money(c3 * 0.02)],
            ["Outros", self._money(c1 * 0.02), self._money(c2 * 0.02), self._money(c3 * 0.02)],
            [Paragraph("<b>Sub-Total (B)</b>", self.styles["FadaCellBold"]), Paragraph(self._money(c1), self.styles["FadaCellBold"]), Paragraph(self._money(c2), self.styles["FadaCellBold"]), Paragraph(self._money(c3), self.styles["FadaCellBold"])],
            [
                Paragraph("<b>RESULTADO OPERACIONAL<br/>(Sub-total A - B)</b>", self.styles["FadaCellBold"]),
                Paragraph(f"<b>{self._money(r1 - c1)}</b>", self.styles["FadaCellBold"]),
                Paragraph(f"<b>{self._money(r2 - c2)}</b>", self.styles["FadaCellBold"]),
                Paragraph(f"<b>{self._money(r3 - c3)}</b>", self.styles["FadaCellBold"]),
            ],
        ]
        t_dr = self._fada_table(["DESCRIÇÃO", "ANO 1", "ANO 2", "ANO 3"], dr_rows, col_widths=[6.5 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm])
        self.elements.append(t_dr)
        self.elements.append(Spacer(1, 0.15 * cm))
        sig_dr = build_statement_signatory_rows(self._sig_profile(), lang=self.lang, statement_kind="dre")
        self.elements.append(
            Paragraph(
                f"<b>{_xml_esc(sig_dr['scope_label'])}</b> — {_xml_esc(sig_dr['tech_title'])} ({_xml_esc(sig_dr['reg_line'])})<br/>"
                + (f"<b>{_xml_esc(sig_dr['hist_line'])}</b><br/>" if sig_dr.get("hist_line") else "")
                + f"<font size=6.3 color='#475569'>{_xml_esc(sig_dr['legal_note'])}</font>",
                ParagraphStyle("FadaDreSig", fontName="Helvetica", fontSize=7.0, leading=9.4, textColor=self.FADA_GREEN),
            )
        )
        bs_list = (self.data.cash_flows or {}).get("balance_sheet") or []
        if bs_list:
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(Paragraph(self._t("3.5.B. BALANÇO PREVISIONAL SINTÉTICO (PGC/IFRS)", "3.5.B. SUMMARY PROJECTED BALANCE SHEET"), self.styles["FadaSubchapter"]))
            bs_show = [b for b in bs_list if int(b.get("year", 0)) > 0][:3] or bs_list[:3]
            bs_rows = [
                [Paragraph(self._t("<b>TOTAL DO ACTIVO</b>", "<b>TOTAL ASSETS</b>"), self.styles["FadaCellBold"])]
                + [Paragraph(f"<b>{self._money(float(b.get('total_assets', 0)))}</b>", self.styles["FadaCellBold"]) for b in bs_show],
                [self._t("Capitais Próprios", "Shareholders' Equity")]
                + [self._money(float(b.get("share_capital", 0)) + float(b.get("retained_earnings", 0)) + float(b.get("net_income_yr", 0))) for b in bs_show],
                [self._t("Passivo Total", "Total Liabilities")]
                + [self._money(float(b.get("debt_long_term", 0)) + float(b.get("current_liabilities", 0))) for b in bs_show],
            ]
            w_num = 10.5 * cm / max(1, len(bs_show))
            self.elements.append(
                self._fada_table(
                    [self._t("RUBRICA PATRIMONIAL", "BALANCE SHEET ITEM")] + [f"{self._t('ANO', 'YR')} {int(b.get('year', idx + 1))}" for idx, b in enumerate(bs_show)],
                    bs_rows,
                    col_widths=[6.5 * cm] + [w_num] * len(bs_show),
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                build_pareto_signatory_box(
                    self._sig_profile(),
                    lang=self.lang,
                    statement_kind="balanco",
                    theme=self.theme,
                    width=17.0 * cm,
                )
            )
        self._fada_footer(9)

        # =========================================================================
        # PÁGINA 10 — 3.6. CRONOGRAMA DE EXECUÇÃO FÍSICA E FINANCEIRA
        # =========================================================================
        self._fada_header(10)
        self.elements.append(Paragraph("3.6. CRONOGRAMA DE EXECUÇÃO FÍSICA E FINANCEIRA", self.styles["FadaChapter"]))
        self.elements.append(Spacer(1, 0.2 * cm))

        if is_agro_sector:
            activities = [
                ("Desmatação, lavoura e preparação do solo", 0.15, [1, 2]),
                ("Aquisição e entrega do tractor e alfaias", 0.35, [2, 3]),
                ("Instalação do sistema de irrigação solar", 0.20, [3, 4]),
                ("Aquisição de sementes, calcário e adubos", 0.10, [4, 5]),
                ("Sementeira e adubação de cobertura", 0.05, [5, 6]),
                ("Maneio fitossanitário e irrigação", 0.05, [6, 7, 8]),
                ("Colheita, secagem e armazenamento", 0.05, [8, 9, 10]),
                ("Comercialização e escoamento", 0.05, [10, 11, 12]),
            ]
        else:
            activities = [
                ("Licenciamento, constituição & compliance", 0.10, [1, 2]),
                ("Adequação de instalações & infraestrutura", 0.25, [2, 3, 4]),
                ("Aquisição de equipamentos & sistemas core", 0.35, [3, 4, 5]),
                ("Contratação & formação da equipa técnica", 0.10, [4, 5, 6]),
                ("Testes operacionais & certificação", 0.08, [6, 7]),
                ("Lançamento comercial & go-live", 0.07, [7, 8, 9]),
                ("Escala operacional & monitorização", 0.05, [9, 10, 11, 12]),
            ]

        crono_headers = ["Descrição da actividade", "Valor"] + [f"{i}ºM" for i in range(1, 13)]
        crono_rows = []
        tot_inv = float(p.investment_amount)
        for act, weight, months in activities:
            val = tot_inv * weight
            row = [act, self._money(val)]
            for m in range(1, 13):
                row.append("X" if m in months else "")
            crono_rows.append(row)

        t_crono = self._fada_table(
            crono_headers,
            crono_rows,
            col_widths=[5.2 * cm, 2.4 * cm] + [0.78 * cm] * 12,
        )
        self.elements.append(t_crono)
        self.elements.append(Spacer(1, 0.4 * cm))
        tir_raw = s.get("tir")
        tir_lbl = f"{float(tir_raw):.2f}%" if tir_raw is not None else "Inviável (< 0%)"
        pb_raw = s.get("payback_years")
        pb_lbl = f"{float(pb_raw):.2f} anos" if pb_raw is not None else f"> {int(s.get('horizon_years') or 5)} anos"
        self.elements.append(
            Paragraph(
                f"<b>Nota de Rigor Operacional:</b> O cronograma prevê a entrada em produção no Mês 5 com colheita no Mês 8-10. TIR estimada: {tir_lbl} | Payback: {pb_lbl}.",
                self.styles["FadaCellText"],
            )
        )
        self._fada_footer(10)

        # =========================================================================
        # PÁGINA 11 — 4. CONSIDERAÇÕES FINAIS & DECLARAÇÃO DE HONRA
        # =========================================================================
        self._fada_header(11)
        self.elements.append(Paragraph("4. CONSIDERAÇÕES FINAIS", self.styles["FadaChapter"]))
        self.elements.append(Spacer(1, 0.5 * cm))
        self.elements.append(Paragraph("<b>DECLARAÇÃO</b>", ParagraphStyle("DeclTitle", fontName="Helvetica-Bold", fontSize=13, alignment=TA_CENTER, spaceAfter=20, textColor=self.FADA_DARK)))

        rep_doc = getattr(p, "rep_id_number", None) or p.company_tax_id or "Não informado"
        decl_text = (
            f"Eu, <b>{rep_name}</b>, portador do bilhete de identidade n.º <b>{rep_doc}</b>, "
            f"válido até <b>{datetime.now().year + 5}</b> na qualidade de <b>{rep_role}</b>, declaro sob compromisso de honra "
            "a veracidade das declarações prestadas no processo de solicitação de crédito apresentado.<br/><br/>"
            "Mais declaro reconhecer que a falsidade das informações prestadas implica automaticamente a recusa do "
            "pedido ora submetido, bem como, no caso de já ter sido concedido, o vencimento imediato do capital e juros, "
            "sem prejuízo da responsabilidade civil e/ou criminal que tenha lugar."
        )
        self.elements.append(Paragraph(decl_text, ParagraphStyle("DeclBody", fontName="Helvetica", fontSize=10, leading=16, alignment=TA_JUSTIFY, textColor=self.FADA_DARK)))
        self.elements.append(Spacer(1, 1.5 * cm))

        prov_loc = p.company_province or "Huambo"
        now = datetime.now()
        months_pt = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        date_str = f"<b>{prov_loc}</b>, aos <b>{now.day}</b> de <b>{months_pt[now.month - 1]}</b> de <b>{now.year}</b>."
        self.elements.append(Paragraph(date_str, ParagraphStyle("DateLoc", fontName="Helvetica", fontSize=10, alignment=TA_LEFT, textColor=self.FADA_DARK)))
        self.elements.append(Spacer(1, 1.4 * cm))

        sig_p = self._sig_profile()
        sig_t = build_statement_signatory_rows(sig_p, lang=self.lang, statement_kind="termo")
        sign_table = Table(
            [
                ["________________________________________", "________________________________________"],
                [
                    Paragraph(f"<b>{_xml_esc(p.company_name or p.name)}</b><br/>({self._t('Assinatura', 'Signature')}: {_xml_esc(rep_name)})", ParagraphStyle("FadaSignL", alignment=TA_CENTER, fontName="Helvetica", fontSize=8.5, leading=11)),
                    Paragraph(f"<b>{_xml_esc(sig_t['tech_title'])}</b><br/>{_xml_esc(sig_t['reg_line'])}", ParagraphStyle("FadaSignR", alignment=TA_CENTER, fontName="Helvetica", fontSize=8.0, leading=11)),
                ],
            ],
            colWidths=[8.5 * cm, 8.5 * cm],
        )
        sign_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        self.elements.append(sign_table)
        self.elements.append(Spacer(1, 0.35 * cm))
        if sig_t.get("eng_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_t['eng_line'])}</b>", ParagraphStyle("FadaEng", fontName="Helvetica", fontSize=7.2, leading=10, textColor=self.FADA_GREEN)))
        if sig_t.get("joint_seal_badge"):
            self.elements.append(Paragraph(f"<font color='#047857'><b>✓ {_xml_esc(sig_t['joint_seal_badge'])}</b></font>", ParagraphStyle("FadaSeal", fontName="Helvetica-Bold", fontSize=7.2, leading=10)))
        if sig_t.get("hist_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_t['hist_line'])}</b>", ParagraphStyle("FadaHist", fontName="Helvetica", fontSize=7.2, leading=10, textColor=self.FADA_GREEN)))
        self.elements.append(Paragraph(_xml_esc(sig_t["legal_note"]), ParagraphStyle("FadaLegal", fontName="Helvetica", fontSize=6.8, leading=9.8, alignment=TA_JUSTIFY, textColor=colors.HexColor("#475569"))))
        self.elements.append(Spacer(1, 0.6 * cm))

        # QR Code e Hash Criptográfico de Rastreabilidade
        self.elements.append(HRFlowable(width="100%", thickness=0.8, color=self.BORDER_GREY, spaceAfter=8))
        v_hash = self.data.verification_hash or self.data.indicators_summary.get("verification_hash") or "N/D"
        qr_cells = [
            Paragraph("<b>Validação de Integridade Criptográfica (SHA-256)</b><br/>"
                      f"<font size=7 color='#4B5563'>Hash de Verificação: {v_hash}<br/>"
                      f"Autenticidade Oficial: {self.verification_url}</font>", self.styles["FadaCellText"])
        ]
        if self.qr_image_b64:
            try:
                raw = base64.b64decode(self.qr_image_b64.split(",")[-1])
                img = Image(io.BytesIO(raw), width=2.5 * cm, height=2.5 * cm)
                qr_t = Table([[img, qr_cells[0]]], colWidths=[3 * cm, 14 * cm])
                qr_t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
                self.elements.append(qr_t)
            except Exception:
                self.elements.append(qr_cells[0])
        else:
            self.elements.append(qr_cells[0])

        self._fada_footer(11)

        # Contracapa Institucional FADA com Cédula Profissional & Selo Criptográfico
        self.elements.append(PageBreak())
        self.elements.append(Spacer(1, 1.5 * cm))
        self.elements.append(
            Paragraph(
                f"<b>{self._t('CONTRACAPA INSTITUCIONAL FADA &amp; CERTIFICAÇÃO TÉCNICA', 'FADA INSTITUTIONAL BACK COVER &amp; TECHNICAL CERTIFICATION')}</b>",
                ParagraphStyle("FadaBackHdr", fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER, textColor=self.FADA_GREEN, spaceAfter=12),
            )
        )
        self.elements.append(
            Paragraph(
                self._t(
                    f"Estudo Técnico, Económico e Financeiro estruturado no âmbito do <b>Fundo de Apoio ao Desenvolvimento Agrário (FADA)</b> para <b>{_xml_esc(p.company_name or p.name)}</b> via <b>ViabilizA+ África</b>.",
                    f"Technical, economic and financial feasibility study prepared for <b>FADA</b> financing appraisal on behalf of <b>{_xml_esc(p.company_name or p.name)}</b> via <b>ViabilizA+ Africa</b>.",
                    f"Étude technico-économique structurée pour le financement <b>FADA</b> de <b>{_xml_esc(p.company_name or p.name)}</b> via <b>ViabilizA+ Africa</b>.",
                ),
                self.styles["FadaCellText"],
            )
        )
        self.elements.append(Spacer(1, 0.4 * cm))
        self.elements.append(
            build_pareto_signatory_box(
                self._sig_profile(),
                lang=self.lang,
                statement_kind="termo",
                theme=self.theme,
                width=17.0 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.4 * cm))
        self.elements.append(
            Paragraph(
                f"<font size=7 color='#475569'>SHA-256: {_xml_esc(str(v_hash))} · {_xml_esc(self.verification_url)}</font>",
                ParagraphStyle("FadaBackHash", fontName="Helvetica", fontSize=7, alignment=TA_CENTER, textColor=colors.HexColor("#475569")),
            )
        )

        return self.build_pdf()
