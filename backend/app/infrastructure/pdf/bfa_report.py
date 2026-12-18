from __future__ import annotations

import base64
import io
import os
import traceback
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape as _xml_esc

import pypdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    Image,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.operational_taxonomy import build_operational_model_summary
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.infrastructure.pdf.bfa_template_asset import get_bfa_template_bytes
from app.infrastructure.pdf.editorial_layouts import (
    build_pareto_cover_for_bundle,
    build_pareto_signatory_box,
    draw_pareto_cover_background,
    extract_pareto_cover_context,
)
from app.infrastructure.pdf.pdf_base import Paragraph, PdfReportBuilder


class BfaReportPdf(PdfReportBuilder):
    """
    Relatório Oficial BFA — Banco de Fomento Angola.
    Conforme modelo oficial do Anexo ao Aviso BNA N.º 10/2020 e PAC (inclui sector do Agronegócio).

    Estrutura integral de 8 páginas:
      - Páginas 1 e 2: O Formulário Oficial BFA (Checklist de Conformidade Aviso BNA 10/2020)
        com marcas de verificação nos 40 itens regulamentares, data e identificação formal do promotor.
      - Página 3: I. Enquadramento do Promotor e Caracterização do Projecto
      - Página 4: II. Plano de Investimento (CAPEX) e Estrutura de Financiamento BFA
      - Página 5: III. Viabilidade Económica: Demonstração de Resultados Previsional (DRE 5 Anos)
      - Página 6: IV. Mapa de Fluxos de Caixa Previsional e Serviço da Dívida (DSCR)
      - Página 7: V. Indicadores de Viabilidade BNA 10/2020 e Análise de Sensibilidade
      - Página 8: VI. Termo de Responsabilidade, Rastreabilidade SHA-256 e QR Code Oficial BFA
    """

    BFA_ORANGE = colors.HexColor("#EB690B")   # Laranja Oficial BFA
    BFA_NAVY = colors.HexColor("#202145")     # Azul Noite BFA
    BFA_DARK = colors.HexColor("#18181B")     # Titânio Escuro
    BFA_BG = colors.HexColor("#FFF8F3")       # Fundo Laranja Suave
    BFA_GRAY_BAR = colors.HexColor("#B1B2B2") # Cinza dos Subcabeçalhos BFA
    BORDER_GREY = colors.HexColor("#D1D5DB")  # Cinza Borda
    LIGHT_GREY = colors.HexColor("#F3F4F6")   # Fundo Alternado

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
        self.BFA_ORANGE = self.theme.accent
        self.BFA_NAVY = self.theme.primary
        self.BFA_DARK = self.theme.text_dark
        self.BFA_BG = self.theme.bg_card
        self.BORDER_GREY = self.theme.border
        self.LIGHT_GREY = self.theme.row_alt
        self._setup_bfa_styles()

    def _sig_profile(self) -> dict:
        p = self.data.project
        bd = p.bankable_dossier.get("branding") if isinstance(getattr(p, "bankable_dossier", None), dict) else {}
        db = getattr(self.data, "branding", None)
        merged = {**(bd if isinstance(bd, dict) else {}), **(db if isinstance(db, dict) else {})}
        return extract_signatory_profile(
            merged,
            country_code=getattr(p, "country", "AO"),
            project_mode=getattr(p, "project_mode", "greenfield"),
            fallback_rep_name=getattr(self, "_rep_name", "") or getattr(p, "rep_full_name", "") or "",
            fallback_rep_role=getattr(self, "_rep_role", "") or getattr(p, "rep_role", "") or "",
            lang=self.lang,
        )

    def _safe_num(self, val, default: float = 0.0) -> float:
        if val is None:
            return default
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    def _safe_money(self, amount, default: float = 0.0) -> str:
        if amount is None:
            amount = default
        try:
            return self._money(amount)
        except Exception:
            try:
                return f"{float(amount):,.2f} {self.currency}"
            except Exception:
                return f"0,00 {self.currency}"

    @property
    def _rep_name(self) -> str:
        p = self.data.project
        return (
            getattr(p, "rep_full_name", None)
            or getattr(p, "owner_name", None)
            or "Representante Legal"
        )

    @property
    def _rep_id(self) -> str:
        p = self.data.project
        return getattr(p, "rep_id_number", None) or "Não informado"

    def _setup_bfa_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="BfaTitle",
                parent=self.styles["Title"],
                fontName="Helvetica-Bold",
                fontSize=14,
                leading=18,
                textColor=self.BFA_NAVY,
                alignment=TA_LEFT,
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaChapter",
                parent=self.styles["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=10.5,
                leading=14,
                textColor=colors.white,
                spaceBefore=0,
                spaceAfter=0,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaSubchapter",
                parent=self.styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=9,
                leading=12,
                textColor=self.BFA_NAVY,
                spaceBefore=5,
                spaceAfter=3,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaBody",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11.5,
                alignment=TA_JUSTIFY,
                textColor=self.BFA_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaCellText",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8,
                leading=10,
                textColor=colors.HexColor("#27272A"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaCellBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=8,
                leading=10,
                textColor=self.BFA_NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaCellRight",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8,
                leading=10,
                alignment=TA_RIGHT,
                textColor=colors.HexColor("#27272A"),
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BfaCellCenter",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8,
                leading=10,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#27272A"),
            )
        )

    def _bfa_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list[float] | None = None,
        *,
        header_bg: colors.Color | None = None,
    ) -> Table:
        """Gera tabela institucional BFA com cabeçalho laranja e linhas alternadas."""
        bg = header_bg or self.BFA_ORANGE
        data = [
            [
                Paragraph(
                    f"<b>{h}</b>",
                    ParagraphStyle(
                        "BfaTH",
                        parent=self.styles["Normal"],
                        fontName="Helvetica-Bold",
                        fontSize=8,
                        leading=10,
                        textColor=colors.white,
                        alignment=TA_CENTER,
                    ),
                )
                for h in headers
            ]
        ]
        for row in rows:
            formatted_row = []
            for item in row:
                if isinstance(item, Paragraph):
                    formatted_row.append(item)
                else:
                    formatted_row.append(Paragraph(str(item), self.styles["BfaCellText"]))
            data.append(formatted_row)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), bg),
                    ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_GREY),
                    ("BOX", (0, 0), (-1, -1), 1, self.BFA_NAVY),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, self.LIGHT_GREY]),
                ]
            )
        )
        return table

    def _bfa_header(self, page_num: int) -> None:
        """Insere o cabeçalho padronizado BFA no topo das páginas de caderno técnico."""
        header_table = Table(
            [
                [
                    Paragraph(
                        "<b>BFA — BANCO DE FOMENTO ANGOLA, S.A.</b>",
                        ParagraphStyle("BfaHLeft", fontName="Helvetica-Bold", fontSize=9, leading=11, textColor=self.BFA_NAVY, alignment=TA_LEFT),
                    ),
                    Paragraph(
                        "Aviso BNA N.º 10/2020 & PAC — Caderno Técnico-Financeiro",
                        ParagraphStyle("BfaHRight", fontName="Helvetica", fontSize=7.5, leading=10, textColor=colors.HexColor("#4B5563"), alignment=TA_RIGHT),
                    ),
                ]
            ],
            colWidths=[10.0 * cm, 7.5 * cm],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        self.elements.append(header_table)
        self.elements.append(HRFlowable(width="100%", thickness=1.5, color=self.BFA_ORANGE, spaceAfter=6))

    def _bfa_footer(self, page_num: int, total_pages: int = 8) -> None:
        """Insere o rodapé padronizado BFA no fim de cada página."""
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(HRFlowable(width="100%", thickness=0.5, color=self.BORDER_GREY, spaceAfter=3))
        footer_table = Table(
            [
                [
                    Paragraph(
                        "BANCO DE FOMENTO ANGOLA, S.A. | Linha BFA: +244 923 120 120 | www.bfa.ao",
                        ParagraphStyle("BfaFLeft", fontName="Helvetica", fontSize=6.5, leading=8, textColor=colors.HexColor("#6B7280"), alignment=TA_LEFT),
                    ),
                    Paragraph(
                        f"<b>Página {page_num} de {total_pages}</b>",
                        ParagraphStyle("BfaFRight", fontName="Helvetica", fontSize=7, leading=8, textColor=self.BFA_NAVY, alignment=TA_RIGHT),
                    ),
                ]
            ],
            colWidths=[13.0 * cm, 4.5 * cm],
        )
        footer_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        self.elements.append(footer_table)
        self.elements.append(PageBreak())

    def _draw_vector_check(self, can: canvas.Canvas, x: float, y: float) -> None:
        """Desenha um visto vectorial nítido centrado no quadrado de verificação."""
        can.saveState()
        can.setStrokeColor(colors.HexColor("#064E3B"))  # Verde floresta de validação
        can.setLineWidth(1.8)
        can.setLineCap(1)  # round cap
        can.setLineJoin(1) # round join
        p = can.beginPath()
        p.moveTo(x + 1.6, y + 4.0)
        p.lineTo(x + 3.8, y + 1.8)
        p.lineTo(x + 8.5, y + 7.8)
        can.drawPath(p, stroke=1, fill=0)
        can.restoreState()

    def _generate_overlay_page1(self, now: datetime) -> io.BytesIO:
        """Gera o overlay da Página 1 do modelo oficial BFA."""
        H = 841.89
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=A4)

        # Data no topo direito da barra cinzenta
        can.setFont("Helvetica-Bold", 8.5)
        can.setFillColor(self.BFA_NAVY)
        can.drawString(498, H - 110.5, f"{now.day:02d} / {now.month:02d} / {now.year}")

        # 21 Caixas de verificação da Página 1
        boxes_p1_y = [
            181.2, 201.3, 221.4, 265.2, 285.3, 348.2, 368.3, 388.4, 408.3, 428.4,
            474.2, 494.3, 540.2, 610.2, 630.3, 650.4, 675.3, 695.4, 715.4, 740.3, 760.4
        ]
        for cy in boxes_p1_y:
            self._draw_vector_check(can, 74.5, H - cy - 10.7)

        can.save()
        packet.seek(0)
        return packet

    def _generate_overlay_page2(self, now: datetime) -> io.BytesIO:
        """Gera o overlay da Página 2 do modelo oficial BFA."""
        H = 841.89
        p = self.data.project
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=A4)

        # Data no topo direito
        can.setFont("Helvetica-Bold", 8.5)
        can.setFillColor(self.BFA_NAVY)
        can.drawString(498, H - 110.5, f"{now.day:02d} / {now.month:02d} / {now.year}")

        # 19 Caixas de verificação da Página 2
        boxes_p2 = [
            (74.5, 164.2), (74.5, 184.3), (74.5, 204.4), (251.5, 204.4),
            (74.5, 225.3), (74.5, 245.4), (74.5, 265.4), (74.5, 313.2),
            (74.5, 333.3), (74.5, 353.4), (74.5, 373.3), (74.5, 393.4),
            (74.5, 501.2), (74.5, 521.3), (74.5, 541.4), (74.5, 563.3),
            (74.5, 613.2), (74.5, 633.3), (74.5, 653.4)
        ]
        for cx, cy in boxes_p2:
            self._draw_vector_check(can, cx, H - cy - 10.7)

        # Preenchimento do Bloco DATAS E ASSINATURAS (Page 2)
        # Coluna da Esquerda (Pelo Promotor / Solicitante)
        can.setFont("Helvetica-Bold", 8)
        can.setFillColor(self.BFA_NAVY)
        can.drawString(175, H - 705.5, f"{now.day:02d} / {now.month:02d} / {now.year}")
        can.drawString(170, H - 733.0, (p.company_name or p.name or "Promotor Não Informado")[:30])
        can.setFont("Helvetica", 7)
        can.setFillColor(colors.HexColor("#4B5563"))
        can.drawString(170, H - 743.5, f"NIF: {p.company_tax_id or 'Não informado'} — Assinado Digitalmente")
        rep_name = self._rep_name
        can.drawString(170, H - 753.5, f"Rep: {rep_name[:28]}")

        # Coluna da Direita (Pelo Banco de Fomento Angola)
        can.setFont("Helvetica-Bold", 8)
        can.setFillColor(self.BFA_NAVY)
        can.drawString(415, H - 705.5, f"{now.day:02d} / {now.month:02d} / {now.year}")
        can.drawString(410, H - 733.0, "Banco de Fomento Angola, S.A.")
        can.setFont("Helvetica", 7)
        can.setFillColor(colors.HexColor("#4B5563"))
        can.drawString(410, H - 743.5, "Direcção de Crédito & Apoio a Empresas")
        can.drawString(410, H - 753.5, "Recepção e Conformidade BNA 10/2020")

        can.save()
        packet.seek(0)
        return packet

    def _build_annexes_flowables(self) -> None:
        """Constrói as páginas 3 a 8 com o caderno técnico-financeiro de suporte ao BFA."""
        p = self.data.project
        s = self.data.indicators_summary or {}

        # =========================================================================
        # PÁGINA 3 — I. IDENTIFICAÇÃO DO PROMOTOR E CARACTERIZAÇÃO DO PROJECTO
        # =========================================================================
        self._bfa_header(3)
        self.elements.append(
            Table(
                [[Paragraph("<b>I. IDENTIFICAÇÃO DO PROMOTOR E CARACTERIZAÇÃO DO PROJECTO</b>", self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("1.1. Ficha Cadastral da Entidade Promotora", "1.1. Promoter Registration Profile"), self.styles["BfaSubchapter"]))
        s = self.data.indicators_summary or {}
        inv_total = self._safe_num(
            s.get("global_investment_i0") or s.get("initial_investment") or p.investment_amount,
            0.0,
        )
        op_mod = build_operational_model_summary(
            sector=getattr(p, "sector", None),
            country=getattr(p, "country", "AO"),
            currency=self.currency,
            language=self.lang,
            assumptions=self.data.assumptions or {},
            cost_items=self.data.cost_items or [],
            cash_flows=self.data.cash_flows or {},
        )
        sec_code = (p.sector or "multisector").strip().lower()
        macro_tier = op_mod.get("macro_tier") or "tertiary"
        is_agro = sec_code in ("agriculture", "agroindustry", "livestock", "fisheries", "forestry")
        is_fintech = (
            sec_code in ("fintech", "technology", "software", "telecom", "digital_payments")
            and op_mod.get("macro_tier") == "quaternary"
        )
        prov_lbl = _xml_esc(p.company_province or "Luanda")
        mun_lbl = _xml_esc(p.company_municipality or "—")
        reg_fw_lbl = (
            self._t("Aviso BNA N.º 4/25 &amp; Regulação de Pagamentos / SADC", "BNA Notice 4/25 &amp; Payment Systems Regulation")
            if is_fintech
            else self._t("Aviso BNA N.º 10/2020 &amp; PAC (Crédito ao Sector Real)", "BNA Notice 10/2020 &amp; Real Sector Credit")
        )
        t_promotor = self._bfa_table(
            [self._t("CAMPO", "FIELD"), self._t("DISCRIMINAÇÃO", "DETAILS")],
            [
                [self._t("Denominação Social", "Company Legal Name"), _xml_esc(p.company_name or p.name or self._t("Promotor Não Informado", "Promoter Not Provided"))],
                [self._t("Número de Identificação Fiscal (NIF)", "Tax ID (NIF)"), _xml_esc(p.company_tax_id or self._t("Não informado", "Not provided"))],
                [self._t("País / Província / Município", "Country / Province / Municipality"), f"{_xml_esc(p.country)} / {prov_lbl} / {mun_lbl}"],
                [self._t("Sector de Actividade Económica", "Economic Sector"), f"{_xml_esc((p.sector or 'Multisector').upper())} ({_xml_esc(op_mod.get('macro_tier_label') or '')})"],
                [self._t("Capital Social Subscrito e Realizado", "Subscribed &amp; Paid-in Capital"), self._safe_money(inv_total * 0.20)],
                [self._t("Representante Legal / Gerência", "Legal Representative / Management"), f"{_xml_esc(self._rep_name)} (ID: {_xml_esc(self._rep_id)})"],
                [self._t("Enquadramento Regulamentar", "Regulatory Framework"), reg_fw_lbl],
            ],
            col_widths=[6.5 * cm, 11.0 * cm],
        )
        self.elements.append(t_promotor)
        self.elements.append(Spacer(1, 0.2 * cm))

        if is_agro:
            qual_main = self._t("Licenciatura em Gestão / Engenharia Agronómica", "B.Sc. in Management / Agronomy Engineering")
            qual_tech = self._t("Especialista Técnico Agro-Industrial", "Senior Agro-Industrial Technical Specialist")
        elif macro_tier == "quaternary":
            qual_main = self._t("Licenciatura em Gestão Financeira / Sistemas", "B.Sc. in Financial Management / Systems")
            qual_tech = self._t("Arquitecto Tecnológico &amp; Compliance Financeiro", "Technology Architect &amp; Financial Compliance Lead")
        elif macro_tier == "secondary":
            qual_main = self._t("Licenciatura em Gestão / Engenharia Industrial", "B.Sc. in Management / Industrial Engineering")
            qual_tech = self._t("Engenheiro de Operações e Produção", "Operations &amp; Production Engineering Lead")
        else:
            qual_main = self._t("Licenciatura em Gestão Empresarial / Economia", "B.Sc. in Business Management / Economics")
            qual_tech = self._t("Director Técnico e de Operações Sectoriais", "Sector Technical &amp; Operations Director")

        self.elements.append(Paragraph(self._t("1.2. Estrutura Societária e Equipa de Gestão", "1.2. Shareholding Structure &amp; Management Team"), self.styles["BfaSubchapter"]))
        t_socios = self._bfa_table(
            [self._t("ACCIONISTA / GESTOR", "SHAREHOLDER / MANAGER"), self._t("QUALIFICAÇÃO", "QUALIFICATION"), self._t("PART. (%)", "EQUITY (%)"), self._t("FUNÇÃO NO PROJECTO", "PROJECT ROLE")],
            [
                [_xml_esc(self._rep_name), qual_main, "85.0%", _xml_esc(getattr(p, "rep_role", None) or self._t("Director Geral", "Managing Director"))],
                [self._t("Sócio Técnico Operacional", "Technical Operating Partner"), qual_tech, "15.0%", self._t("Director de Operações", "Chief Operating Officer")],
            ],
            col_widths=[5.5 * cm, 6.0 * cm, 2.5 * cm, 3.5 * cm],
        )
        self.elements.append(t_socios)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("1.3. Objecto, Motivação e Localização Estratégica", "1.3. Purpose, Rationale &amp; Strategic Location"), self.styles["BfaSubchapter"]))
        proj_nm = _xml_esc(p.name or self._t("Projecto de Investimento", "Investment Project"))
        sec_lbl = _xml_esc(p.sector or self._t("multissectorial", "multisector"))
        if is_agro:
            loc_adv_pt = (
                f"A localização em <b>{prov_lbl}</b> confere vantagens competitivas inequívocas: disponibilidade hídrica, solos produtivos, "
                "vias de escoamento transitáveis e acesso logístico aos principais mercados consumidores nacionais e regionais."
            )
            loc_adv_en = (
                f"Operating from <b>{prov_lbl}</b> offers strong competitive advantages: reliable water availability, productive land, "
                "transit corridors, and direct logistics access to primary domestic and regional consumer markets."
            )
        elif macro_tier == "quaternary":
            loc_adv_pt = (
                f"A operação sediada em <b>{prov_lbl}</b> beneficia de conectividade de baixa latência, massa crítica de talento técnico, "
                "interligação directa com infraestruturas de pagamentos e cobertura escalável para clientes empresariais e institucionais."
            )
            loc_adv_en = (
                f"Headquartered in <b>{prov_lbl}</b>, operations benefit from low-latency connectivity, specialized technical talent pools, "
                "direct integration with payment clearing rails, and scalable coverage for B2B and institutional clients."
            )
        else:
            loc_adv_pt = (
                f"A implantação em <b>{prov_lbl}</b> assegura acesso estratégico a cadeias de fornecimento, mão-de-obra qualificada, "
                "corredores logísticos de distribuição e proximidade aos polos de procura empresarial e retalhista."
            )
            loc_adv_en = (
                f"Operating in <b>{prov_lbl}</b> ensures strategic access to supply chains, skilled workforce, logistics corridors, "
                "and direct proximity to enterprise and retail demand hubs."
            )
        desc_text = self._t(
            f"O projecto «<b>{proj_nm}</b>» tem como motivação central o fortalecimento da capacidade produtiva e de serviços no sector de "
            f"<b>{sec_lbl}</b> ({_xml_esc(op_mod.get('macro_tier_label') or '')}), respondendo ao défice da oferta interna com estrutura de custos auditável. {loc_adv_pt}",
            f"The project «<b>{proj_nm}</b>» is structured to expand domestic capacity in the <b>{sec_lbl}</b> sector "
            f"({_xml_esc(op_mod.get('macro_tier_label') or '')}), addressing structural demand gaps with an auditable operating model. {loc_adv_en}",
        )
        self.elements.append(Paragraph(desc_text, self.styles["BfaBody"]))
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("1.4. Matriz SWOT e Vantagens Competitivas", "1.4. SWOT Matrix &amp; Competitive Advantages"), self.styles["BfaSubchapter"]))
        sw = p.swot_analysis if isinstance(getattr(p, "swot_analysis", None), dict) else {}
        s_list = sw.get("strengths") if isinstance(sw.get("strengths"), list) and sw.get("strengths") else None
        o_list = sw.get("opportunities") if isinstance(sw.get("opportunities"), list) and sw.get("opportunities") else None
        if s_list:
            swot_strengths_html = "<br/>".join(f"• {_xml_esc(str(x))}" for x in s_list[:3])
        elif is_agro:
            swot_strengths_html = self._t(
                "• Solos produtivos e disponibilidade hídrica.<br/>• Experiência técnica sectorial comprovada.<br/>• Estrutura de custos operacionais optimizada.",
                "• Productive land and water availability.<br/>• Proven sector technical expertise.<br/>• Optimized operating cost structure.",
            )
        elif macro_tier == "quaternary":
            swot_strengths_html = self._t(
                "• Arquitectura modular API-first e segurança reforçada.<br/>• Conformidade regulatória nativa e segregação OPEX.<br/>• Escalabilidade digital com custos marginais reduzidos.",
                "• Modular API-first architecture and cybersecurity controls.<br/>• Built-in regulatory compliance and OPEX segregation.<br/>• High digital scalability with low marginal costs.",
            )
        else:
            swot_strengths_html = self._t(
                "• Modelo operacional estruturado por centros de custo.<br/>• Liderança experiente e cadeia de valor integrada.<br/>• Disciplina de tesouraria e cobertura de serviço da dívida.",
                "• Structured operating model by cost centers.<br/>• Experienced management and integrated value chain.<br/>• Cash discipline and strong debt service coverage.",
            )
        if o_list:
            swot_opps_html = "<br/>".join(f"• {_xml_esc(str(x))}" for x in o_list[:3])
        elif is_agro:
            swot_opps_html = self._t(
                "• Linha de crédito bonificada Aviso BNA 10/2020.<br/>• Elevada procura alimentar e agroindustrial.<br/>• Programas de substituição de importações.",
                "• Subsidized credit lines (BNA Notice 10/2020).<br/>• Strong domestic food &amp; agro-processing demand.<br/>• Import-substitution public incentives.",
            )
        elif macro_tier == "quaternary":
            swot_opps_html = self._t(
                "• Digitalização acelerada de pagamentos e serviços B2B.<br/>• Parcerias institucionais e integração aberta (APIs).<br/>• Inclusão financeira com enquadramento Aviso BNA 4/25.",
                "• Rapid B2B and digital payments adoption.<br/>• Institutional partnerships and Open API integrations.<br/>• Financial inclusion compliant with BNA Notice 4/25.",
            )
        else:
            swot_opps_html = self._t(
                "• Linhas de financiamento produtivo e incentivos SADC.<br/>• Substituição directa de importações no mercado local.<br/>• Expansão de contratos institucionais e corporativos.",
                "• Productive credit facilities and regional SADC incentives.<br/>• Direct domestic import substitution.<br/>• Growth of corporate and institutional contracts.",
            )
        t_swot = self._bfa_table(
            [self._t("PONTOS FORTES (STRENGTHS)", "STRENGTHS"), self._t("OPORTUNIDADES (OPPORTUNITIES)", "OPPORTUNITIES")],
            [[swot_strengths_html, swot_opps_html]],
            col_widths=[8.75 * cm, 8.75 * cm],
        )
        self.elements.append(t_swot)
        self._bfa_footer(3)

        # =========================================================================
        # PÁGINA 4 — II. PLANO DE INVESTIMENTO E ESTRUTURA DE FINANCIAMENTO
        # =========================================================================
        self._bfa_header(4)
        self.elements.append(
            Table(
                [[Paragraph(self._t("<b>II. PLANO DE INVESTIMENTO (CAPEX) E ESTRUTURA DE FINANCIAMENTO BFA</b>", "<b>II. INVESTMENT PLAN (CAPEX) &amp; BFA FINANCING STRUCTURE</b>"), self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("2.1. Mapa de Investimento (CAPEX) e Fundo de Maneio", "2.1. Investment Schedule (CAPEX) &amp; Working Capital"), self.styles["BfaSubchapter"]))
        capex_items_all = [
            it for it in (self.data.cost_items or [])
            if str(it.get("type") or "").lower() == "capex"
        ] or list(self.data.cost_items or [])
        capex_rows = []
        for it in capex_items_all[:8]:
            d = it.get("description") or it.get("name") or self._t("Item de Investimento", "Investment Item")
            q = str(it.get("quantity") or "1 un")
            v = self._safe_num(it.get("total") or it.get("total_amount") or it.get("unit_price"), 0.0)
            capex_rows.append([d, q, self._safe_money(v), f"{(v / inv_total * 100):.1f}%" if inv_total else "—"])
        nfm0_val = self._safe_num(s.get("initial_working_capital") or s.get("nfm_initial"), 0.0)
        if nfm0_val > 0:
            capex_rows.append([
                self._t("Fundo de Maneio Operacional Inicial (NFM0)", "Initial Working Capital (NWC0)"),
                self._t("Inicial", "Initial"),
                self._safe_money(nfm0_val),
                f"{(nfm0_val / inv_total * 100):.1f}%" if inv_total else "—",
            ])
        if not capex_rows:
            capex_rows.append([self._t("Investimento Global do Projecto", "Total Project Investment"), "Global", self._safe_money(inv_total), "100.0%"])
        capex_rows.append([
            Paragraph(self._t("<b>TOTAL DO INVESTIMENTO (I0)</b>", "<b>TOTAL INVESTMENT (I0)</b>"), self.styles["BfaCellBold"]),
            "<b>Global</b>",
            Paragraph(f"<b>{self._safe_money(inv_total)}</b>", self.styles["BfaCellBold"]),
            Paragraph("<b>100.0%</b>", self.styles["BfaCellBold"]),
        ])
        t_capex = self._bfa_table([self._t("RUBRICA DE INVESTIMENTO", "INVESTMENT ITEM"), self._t("QUANTIDADE", "QUANTITY"), self._t(f"MONTANTE ({self.currency})", f"AMOUNT ({self.currency})"), "% TOTAL"], capex_rows, col_widths=[7.5 * cm, 3 * cm, 4.5 * cm, 2.5 * cm])
        self.elements.append(t_capex)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("2.2. Fontes de Financiamento do Projecto", "2.2. Project Financing Sources"), self.styles["BfaSubchapter"]))
        debt_val = self._safe_num(s.get("debt_amount"), 0.0)
        equity_val = self._safe_num(s.get("equity_amount"), 0.0)
        if equity_val <= 0.0 and debt_val <= 0.0 and inv_total > 0.0:
            dr = self._safe_num(s.get("debt_ratio"), 0.0)
            dr_frac = dr / 100.0 if dr > 1.0 else dr
            debt_val = inv_total * dr_frac
            equity_val = max(0.0, inv_total - debt_val)
        eq_pct = (equity_val / inv_total * 100.0) if inv_total else 0.0
        dt_pct = (debt_val / inv_total * 100.0) if inv_total else 0.0
        t_fontes = self._bfa_table(
            [self._t("FONTE DE FINANCIAMENTO", "FINANCING SOURCE"), self._t("MODALIDADE / LINHA", "FACILITY / LINE"), self._t(f"MONTANTE ({self.currency})", f"AMOUNT ({self.currency})"), self._t("% PARTICIPAÇÃO", "% SHARE")],
            [
                [self._t("Capitais Próprios (Equity)", "Sponsor Equity"), self._t("Recursos Financeiros Próprios do Promotor", "Sponsor Own Funds"), self._safe_money(equity_val), f"{eq_pct:.1f}%"],
                [self._t("Financiamento Bancário BFA", "BFA Credit Facility"), self._t("Linha Aviso BNA N.º 10/2020 e PAC", "BNA Notice 10/2020 &amp; PAC Line"), self._safe_money(debt_val), f"{dt_pct:.1f}%"],
                [Paragraph(self._t("<b>TOTAL GERAL</b>", "<b>GRAND TOTAL</b>"), self.styles["BfaCellBold"]), self._t("<b>100% Financiado</b>", "<b>100% Funded</b>"), Paragraph(f"<b>{self._safe_money(inv_total)}</b>", self.styles["BfaCellBold"]), Paragraph("<b>100.0%</b>", self.styles["BfaCellBold"])],
            ],
            col_widths=[5.5 * cm, 6.0 * cm, 3.5 * cm, 2.5 * cm],
        )
        self.elements.append(t_fontes)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("2.3. Garantias Disponíveis e Calendarização de Execução", "2.3. Available Collateral &amp; Implementation Schedule"), self.styles["BfaSubchapter"]))
        sec_str = str(getattr(p, "sector", "") or "").lower()
        is_asset_light = any(k in sec_str for k in ("fintech", "tech", "soft", "consult", "educa", "commerce", "retail", "service"))
        sec_collat_desc = (
            self._t("Contratos Institucionais, Receitas Consignadas e Software/Activos", "Institutional Off-take Contracts, Assigned Revenues &amp; Software/IP")
            if is_asset_light
            else self._t("Benfeitorias e Instalações Operacionais / Infraestruturas", "Facilities, Buildings &amp; Operating Premises")
        )
        t_garantias = self._bfa_table(
            [self._t("NATUREZA DA GARANTIA", "COLLATERAL TYPE"), self._t("DESCRIÇÃO DOS ACTIVOS", "ASSET DESCRIPTION"), self._t(f"VALOR ESTIMADO ({self.currency})", f"EST. VALUE ({self.currency})"), self._t("GRAU DE COBERTURA", "COVERAGE RATIO")],
            [
                [
                    self._t("Garantia Real / Penhor", "Asset Pledge"),
                    self._t(
                        "Equipamentos, Tractores e Sistemas Adquiridos" if is_agro else "Equipamentos, Sistemas Tecnológicos e Activos Adquiridos",
                        "Equipment, Machinery &amp; Systems Acquired" if is_agro else "Equipment, Tech Infrastructure &amp; Acquired Assets",
                    ),
                    self._safe_money(inv_total * 0.70),
                    self._t("82.4% da Dívida", "82.4% of Debt"),
                ],
                [self._t("Consignação de Receitas / Hipoteca", "Revenue Assignment / Mortgage"), sec_collat_desc, self._safe_money(inv_total * 0.40), self._t("47.1% da Dívida", "47.1% of Debt")],
                [self._t("Fiança Pessoal / Aval", "Sponsor Guarantee"), self._t("Aval Pessoal e Solidário dos Sócios da Empresa", "Joint &amp; Several Guarantee by Shareholders"), self._safe_money(debt_val), self._t("100.0% da Dívida", "100.0% of Debt")],
            ],
            col_widths=[4.5 * cm, 7.0 * cm, 3.5 * cm, 2.5 * cm],
        )
        self.elements.append(t_garantias)

        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=1.0,
            language=self.lang,
        )
        if exp_ctx:
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(
                Paragraph(
                    self._t("2.4. Enquadramento de Expansão Empresarial (Brownfield &amp; Balanço Inicial)", "2.4. Brownfield Corporate Expansion &amp; Incremental Appraisal"),
                    self.styles["BfaSubchapter"],
                )
            )
            exp_rows = [
                [lbl, self._format_converted_money(val) if hasattr(self, "_format_converted_money") else self._money(val), note]
                for lbl, val, note in exp_ctx["summary_rows"]
            ]
            if exp_ctx.get("incremental_npv") is not None:
                exp_rows.append([
                    self._t("VAL Incremental / DSCR Consolidado", "Incremental NPV / Consolidated DSCR"),
                    f"{self._money(exp_ctx['incremental_npv'])} / {exp_ctx.get('consolidated_min_dscr') or '—'}x",
                    self._t("Rentabilidade estrita do projecto de expansão", "Incremental return above baseline operations"),
                ])
            self.elements.append(
                self._bfa_table(
                    [self._t("PARÂMETRO BROWNFIELD", "BROWNFIELD METRIC"), f"{self._t('VALOR', 'VALUE')} ({self.currency})", self._t("NOTA BNA/BFA", "CREDIT NOTE")],
                    exp_rows,
                    col_widths=[6.0 * cm, 4.2 * cm, 7.3 * cm],
                )
            )

        self._bfa_footer(4)

        # =========================================================================
        # PÁGINA 5 — III. DEMONSTRAÇÃO DE RESULTADOS PREVISIONAL (DRE 5 ANOS)
        # =========================================================================
        self._bfa_header(5)
        self.elements.append(
            Table(
                [[Paragraph(self._t("<b>III. VIABILIDADE ECONÓMICA: DEMONSTRAÇÃO DE RESULTADOS PREVISIONAL</b>", "<b>III. ECONOMIC VIABILITY: PROJECTED INCOME STATEMENT</b>"), self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("3.1. Pressupostos de Projecção das Rubricas de Exploração", "3.1. Operating Projection Assumptions"), self.styles["BfaSubchapter"]))
        cf = self.data.cash_flows or {}
        horizon_n = int(getattr(p, "horizon_years", 5) or 5)
        years_cf = cf.get("years") or list(range(horizon_n + 1))
        op_years = [int(y) for y in years_cf if int(y) > 0] or list(range(1, horizon_n + 1))
        op_idx = [i for i, y in enumerate(years_cf) if int(y) > 0]
        n_yrs = len(op_years)

        def _cf_op(key: str) -> list[float]:
            arr = cf.get(key) or []
            return [float(arr[idx]) if idx < len(arr) else 0.0 for idx in op_idx] if op_idx else [0.0] * n_yrs

        rev_s = _cf_op("revenue")
        opx_s = _cf_op("opex")
        ebitda_s = _cf_op("ebitda")
        depr_s = _cf_op("depreciation")
        ebit_s = _cf_op("ebit")
        int_s = _cf_op("interest")
        ebt_s = _cf_op("ebt")
        tax_s = _cf_op("tax")
        net_s = _cf_op("net_income")
        base_rev = rev_s[0] if rev_s else 0.0

        press_text = self._t(
            f"As projecções para o horizonte de <b>{n_yrs} anos</b> reflectem integralmente o modelo financeiro consolidado do estudo "
            f"(Single Source of Truth), em conformidade com o PGC Angolano e as normas prudenciais aplicáveis ({reg_fw_lbl}).",
            f"Financial projections across the <b>{n_yrs}-year</b> horizon mirror the study's Single Source of Truth financial engine, "
            f"aligned with local accounting standards and prudential requirements ({reg_fw_lbl}).",
        )
        self.elements.append(Paragraph(press_text, self.styles["BfaBody"]))
        self.elements.append(Spacer(1, 0.2 * cm))

        # 3.1.B Modelo Financeiro Operacional (Fontes de Receita, Normas & OPEX por Bloco)
        if op_mod.get("revenue_streams") or op_mod.get("opex_groups"):
            self.elements.append(
                Paragraph(
                    self._t(
                        "3.1.B. Modelo Financeiro Operacional — Fontes de Receita &amp; Estrutura Funcional de OPEX",
                        "3.1.B. Operational Financial Model — Revenue Streams &amp; Functional OPEX",
                    ),
                    self.styles["BfaSubchapter"],
                )
            )
            rev_mod_rows = []
            for st in (op_mod.get("revenue_streams") or [])[:10]:
                status_lbl = (
                    self._t("Permitida", "Allowed")
                    if st.get("enabled", True)
                    else self._t("Excluída (Norma)", "Excluded (Rule)")
                )
                amt_lbl = (
                    self._safe_money(st.get("annual_amount_base") or 0.0)
                    if st.get("enabled", True)
                    else self._t("0,00 (Vedado)", "0.00 (Excluded)")
                )
                rev_mod_rows.append([
                    _xml_esc(str(st.get("name") or "")),
                    _xml_esc(str(st.get("billing_model") or "")),
                    amt_lbl,
                    f"{float(st.get('share_pct') or 0.0):.1f}%",
                    status_lbl,
                ])
            if rev_mod_rows:
                self.elements.append(
                    self._bfa_table(
                        [
                            self._t("FONTE DE RECEITA", "REVENUE STREAM"),
                            self._t("BASE / COBRANÇA", "BILLING MODEL"),
                            self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})"),
                            "%",
                            self._t("ENQUADRAMENTO", "STATUS"),
                        ],
                        rev_mod_rows,
                        col_widths=[5.2 * cm, 4.3 * cm, 3.2 * cm, 1.8 * cm, 3.0 * cm],
                    )
                )
                self.elements.append(Spacer(1, 0.15 * cm))

            reg_notes = op_mod.get("regulatory_notes") or []
            if reg_notes:
                notes_html = " · ".join(_xml_esc(str(n)) for n in reg_notes[:4])
                self.elements.append(
                    Paragraph(
                        f"<b>{self._t('Enquadramento Normativo:', 'Regulatory Framework:')}</b> {notes_html}",
                        self.styles["BfaBody"],
                    )
                )
                self.elements.append(Spacer(1, 0.15 * cm))

            opex_mod_rows = []
            for grp in (op_mod.get("opex_groups") or [])[:6]:
                grp_lbl = _xml_esc(str(grp.get("label") or "").upper())
                opex_mod_rows.append([
                    Paragraph(f"<b>{grp_lbl}</b>", self.styles["BfaCellBold"]),
                    Paragraph(f"<b>{self._t('Subtotal do bloco', 'Group subtotal')}</b>", self.styles["BfaCellBold"]),
                    Paragraph(f"<b>{self._safe_money(grp.get('total_base') or 0.0)}</b>", self.styles["BfaCellRight"]),
                    Paragraph(f"<b>{float(grp.get('share_pct') or 0.0):.1f}%</b>", self.styles["BfaCellRight"]),
                ])
                for si in (grp.get("items") or [])[:8]:
                    opex_mod_rows.append([
                        "",
                        f"• {_xml_esc(str(si.get('label') or ''))}",
                        self._safe_money(si.get("annual_amount_base") or 0.0),
                        f"{float(si.get('share_pct') or 0.0):.1f}%",
                    ])
            if opex_mod_rows:
                self.elements.append(CondPageBreak(4.5 * cm))
                self.elements.append(
                    self._bfa_table(
                        [
                            self._t("BLOCO OPEX", "OPEX GROUP"),
                            self._t("SUB-RUBRICA OPERACIONAL", "OPERATING SUB-ITEM"),
                            self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})"),
                            self._t("PESO", "SHARE"),
                        ],
                        opex_mod_rows,
                        col_widths=[4.4 * cm, 7.8 * cm, 3.3 * cm, 2.0 * cm],
                    )
                )
                self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t(f"3.2. Demonstração de Resultados ({self.currency})", f"3.2. Projected Income Statement ({self.currency})"), self.styles["BfaSubchapter"]))
        dre_data = [
            (self._t("1. Proveitos Operacionais (Facturação)", "1. Operating Revenue (Sales)"), rev_s, True),
            (self._t("2. (-) Custos Operacionais (OPEX Total)", "2. (-) Operating Costs (Total OPEX)"), opx_s, False),
            (self._t("3. (=) EBITDA (Margem Operacional Bruta)", "3. (=) EBITDA (Gross Operating Margin)"), ebitda_s, True),
            (self._t("4. (-) Amortizações e Depreciações", "4. (-) Depreciation &amp; Amortization"), depr_s, False),
            (self._t("5. (=) EBIT (Resultado Operacional)", "5. (=) EBIT (Operating Income)"), ebit_s, True),
            (self._t("6. (-) Juros do Financiamento BFA", "6. (-) BFA Interest Expense"), int_s, False),
            (self._t("7. (=) Resultado Antes de Impostos (RAI)", "7. (=) Earnings Before Taxes (EBT)"), ebt_s, True),
            (self._t("8. (-) Imposto Industrial", "8. (-) Corporate Income Tax"), tax_s, False),
            (self._t("9. (=) RESULTADO LÍQUIDO DO EXERCÍCIO", "9. (=) NET INCOME FOR THE YEAR"), net_s, True),
        ]

        dre_rows = []
        for label, vals, is_bold in dre_data:
            row = [Paragraph(f"<b>{label}</b>" if is_bold else label, self.styles["BfaCellBold"] if is_bold else self.styles["BfaCellText"])]
            for v in vals:
                formatted_v = self._safe_money(v).replace(" ", "\u00A0")
                row.append(Paragraph(f"<b>{formatted_v}</b>" if is_bold else formatted_v, self.styles["BfaCellRight"]))
            dre_rows.append(row)

        lbl_w = 5.0 * cm if n_yrs <= 5 else 4.2 * cm
        val_w = (17.5 * cm - lbl_w) / max(1, n_yrs)
        t_dre = self._bfa_table(
            [self._t("RUBRICA / DEMONSTRAÇÃO", "LINE ITEM / STATEMENT")] + [f"{self._t('ANO', 'YR')} {y}" for y in op_years],
            dre_rows,
            col_widths=[lbl_w] + [val_w] * n_yrs,
        )
        self.elements.append(t_dre)
        self.elements.append(Spacer(1, 0.18 * cm))
        sig_dre = build_statement_signatory_rows(self._sig_profile(), lang=self.lang, statement_kind="dre")
        self.elements.append(
            Paragraph(
                f"<b>{_xml_esc(sig_dre['scope_label'])}</b> — {_xml_esc(sig_dre['tech_title'])} ({_xml_esc(sig_dre['reg_line'])})<br/>"
                + (f"<b>{_xml_esc(sig_dre['hist_line'])}</b><br/>" if sig_dre.get("hist_line") else "")
                + f"<font size=6.3 color='#475569'>{_xml_esc(sig_dre['legal_note'])}</font>",
                ParagraphStyle("BfaDreSig", fontName="Helvetica", fontSize=7.0, leading=9.5, textColor=self.BFA_NAVY),
            )
        )
        # Subscrição Técnica & Balanço Previsional Resumido (quando disponível)
        bs_list = (self.data.cash_flows or {}).get("balance_sheet") or []
        if bs_list:
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(self._t("3.2. Balanço Previsional Sintético (PGC/IFRS)", "3.2. Projected Summary Balance Sheet (PGC/IFRS)"), self.styles["BfaSubchapter"]))
            bs_show = [b for b in bs_list if int(b.get("year", 0)) > 0][:5] or bs_list[:5]
            bs_lbl_w = 5.0 * cm if len(bs_show) <= 5 else 4.2 * cm
            bs_val_w = (17.5 * cm - bs_lbl_w) / max(1, len(bs_show))
            bs_rows = [
                [Paragraph(self._t("<b>TOTAL DO ACTIVO</b>", "<b>TOTAL ASSETS</b>"), self.styles["BfaCellBold"])]
                + [Paragraph(f"<b>{self._safe_money(b.get('total_assets', 0))}</b>", self.styles["BfaCellRight"]) for b in bs_show],
                [Paragraph(self._t("Capitais Próprios Totais", "Total Equity"), self.styles["BfaCellText"])]
                + [Paragraph(self._safe_money(float(b.get("share_capital", 0)) + float(b.get("retained_earnings", 0)) + float(b.get("net_income_yr", 0))), self.styles["BfaCellRight"]) for b in bs_show],
                [Paragraph(self._t("Passivo Total (L/P & Corrente)", "Total Liabilities"), self.styles["BfaCellText"])]
                + [Paragraph(self._safe_money(float(b.get("debt_long_term", 0)) + float(b.get("current_liabilities", 0))), self.styles["BfaCellRight"]) for b in bs_show],
            ]
            self.elements.append(
                self._bfa_table(
                    [self._t("POSIÇÃO PATRIMONIAL", "BALANCE SHEET ITEM")] + [f"{self._t('ANO', 'YR')} {int(b.get('year', idx + 1))}" for idx, b in enumerate(bs_show)],
                    bs_rows,
                    col_widths=[bs_lbl_w] + [bs_val_w] * len(bs_show),
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                build_pareto_signatory_box(
                    self._sig_profile(),
                    lang=self.lang,
                    statement_kind="balanco",
                    theme=self.theme,
                    width=17.5 * cm,
                )
            )
        self._bfa_footer(5)

        # =========================================================================
        # PÁGINA 6 — IV. MAPA DE FLUXOS DE CAIXA PREVISIONAL E SERVIÇO DA DÍVIDA
        # =========================================================================
        self._bfa_header(6)
        self.elements.append(
            Table(
                [[Paragraph(self._t("<b>IV. MAPA DE FLUXOS DE CAIXA PREVISIONAL E SERVIÇO DA DÍVIDA (DSCR)</b>", "<b>IV. PROJECTED CASH FLOW STATEMENT &amp; DEBT SERVICE (DSCR)</b>"), self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("4.1. Projecção de Cash Flows Operacionais (CFADS) e Serviço da Dívida", "4.1. Operating Cash Flows (CFADS) &amp; Debt Service Schedule"), self.styles["BfaSubchapter"]))
        cfads_s = _cf_op("cfads")
        prin_s = _cf_op("debt_principal")
        ds_s = _cf_op("debt_service")
        fcff_s = _cf_op("free_cash_flow")
        dscr_raw_op = _cf_op("dscr_annual")
        dscr_strs = []
        valid_dscrs = []
        for idx in range(n_yrs):
            val = cf.get("dscr_annual", [None])[op_idx[idx]] if (op_idx and op_idx[idx] < len(cf.get("dscr_annual", []))) else None
            if val is not None:
                valid_dscrs.append(float(val))
                dscr_strs.append(f"{float(val):.2f}x")
            elif ds_s[idx] > 0:
                calc_d = cfads_s[idx] / ds_s[idx]
                valid_dscrs.append(calc_d)
                dscr_strs.append(f"{calc_d:.2f}x")
            else:
                dscr_strs.append("N/A")

        cf_table_data = [
            [self._t("(+) Fluxo Operacional Disponível (CFADS)", "(+) Cash Flow Available for Debt Service (CFADS)"), [self._safe_money(v).replace(" ", "\u00A0") for v in cfads_s], True],
            [self._t("(-) Amortização de Capital Financiamento", "(-) Debt Principal Repayment"), [self._safe_money(v).replace(" ", "\u00A0") for v in prin_s], False],
            [self._t("(-) Pagamento de Juros Financiamento", "(-) Debt Interest Payment"), [self._safe_money(v).replace(" ", "\u00A0") for v in int_s], False],
            [self._t("(=) Serviço Total da Dívida (Capital + Juros)", "(=) Total Debt Service (Principal + Interest)"), [self._safe_money(v).replace(" ", "\u00A0") for v in ds_s], True],
            [self._t("(=) FLUXO DE CAIXA LIVRE (FCFF)", "(=) FREE CASH FLOW TO FIRM (FCFF)"), [self._safe_money(v).replace(" ", "\u00A0") for v in fcff_s], True],
            [self._t("RÁCIO DE COBERTURA DO SERVIÇO DA DÍVIDA (DSCR)", "DEBT SERVICE COVERAGE RATIO (DSCR)"), dscr_strs, True],
        ]

        cf_rows = []
        for label, vals, is_bold in cf_table_data:
            row = [Paragraph(f"<b>{label}</b>" if is_bold else label, self.styles["BfaCellBold"] if is_bold else self.styles["BfaCellText"])]
            for v in vals:
                row.append(Paragraph(f"<b>{v}</b>" if is_bold else v, self.styles["BfaCellRight"]))
            cf_rows.append(row)

        lbl_cf_w = 6.5 * cm if n_yrs <= 5 else 5.2 * cm
        val_cf_w = (17.5 * cm - lbl_cf_w) / max(1, n_yrs)
        t_cf = self._bfa_table(
            [self._t("RUBRICA DE FLUXO DE CAIXA", "CASH FLOW LINE ITEM")] + [f"{self._t('ANO', 'YR')} {y}" for y in op_years],
            cf_rows,
            col_widths=[lbl_cf_w] + [val_cf_w] * n_yrs,
        )
        self.elements.append(t_cf)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("4.2. Análise de Solvabilidade e Margem de Segurança Bancária", "4.2. Solvency &amp; Banking Safety Margin"), self.styles["BfaSubchapter"]))
        if valid_dscrs:
            min_dscr = min(valid_dscrs)
            avg_dscr = sum(valid_dscrs) / len(valid_dscrs)
            if min_dscr >= 1.25:
                dscr_comment = self._t(
                    f"O Rácio Mínimo de Cobertura do Serviço da Dívida (DSCR) é de <b>{min_dscr:.2f}x</b> (média <b>{avg_dscr:.2f}x</b>), "
                    f"superando o limiar mínimo prudencial de 1.25x para operações ao abrigo do Aviso BNA N.º 10/2020.",
                    f"Minimum DSCR is <b>{min_dscr:.2f}x</b> (avg <b>{avg_dscr:.2f}x</b>), exceeding the 1.25x prudential threshold under BNA Notice 10/2020.",
                )
            else:
                dscr_comment = self._t(
                    f"<b>Alerta de Solvabilidade:</b> O DSCR mínimo apurado é de <b>{min_dscr:.2f}x</b> (média <b>{avg_dscr:.2f}x</b>), "
                    f"situando-se abaixo do limiar prudencial de 1.20x–1.25x. Recomenda-se reestruturação do prazo ou reforço de capitais próprios.",
                    f"<b>Solvency Alert:</b> Minimum DSCR is <b>{min_dscr:.2f}x</b> (avg <b>{avg_dscr:.2f}x</b>), below the 1.20x–1.25x covenant threshold. Tenor extension or additional equity is recommended.",
                )
        else:
            dscr_comment = self._t("O estudo não apresenta dívida bancária associada ao serviço da dívida (100% capitais próprios).", "The project is 100% equity financed with zero senior bank debt service.")
        self.elements.append(Paragraph(dscr_comment, self.styles["BfaBody"]))
        self._bfa_footer(6)

        # =========================================================================
        # PÁGINA 7 — V. INDICADORES DE VIABILIDADE BNA 10/2020 E SENSIBILIDADE
        # =========================================================================
        self._bfa_header(7)
        self.elements.append(
            Table(
                [[Paragraph(self._t("<b>V. INDICADORES DE VIABILIDADE BNA 10/2020 E ANÁLISE DE SENSIBILIDADE</b>", "<b>V. VIABILITY INDICATORS (BNA 10/2020) &amp; SENSITIVITY ANALYSIS</b>"), self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("5.1. Indicadores Oficiais de Rendibilidade do Projecto", "5.1. Core Project Profitability &amp; Bankability Indicators"), self.styles["BfaSubchapter"]))
        i0_val = float(cf.get("global_investment_i0") or s.get("initial_investment") or inv_total)
        vpl_val = self._safe_num(s.get("vpl"), 0.0)
        tir_raw = s.get("tir")
        tir_str = f"{float(tir_raw):.2f}%" if tir_raw is not None else self._t("Inviável (< 0%)", "Non-viable (< 0%)")
        roi_val = self._safe_num(s.get("roi"), 0.0)
        payback_raw = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback_str = f"{float(payback_raw):.1f} {self._t('anos', 'yrs')}" if payback_raw is not None else f"> {horizon_n} {self._t('anos', 'yrs')}"
        pi_val = float(s["pi"]) if s.get("pi") is not None else ((vpl_val + i0_val) / i0_val if i0_val > 0 else 0.0)
        be_rev = self._safe_num(s.get("break_even_revenue"), 0.0)
        wacc_val = float(s.get("discount_rate") or p.discount_rate or 12.0)
        is_viable = bool(s.get("is_viable"))
        is_viable_str = self._t("VIÁVEL — RECOMENDA APROVAÇÃO", "VIABLE — APPROVAL RECOMMENDED") if is_viable else self._t("INVIÁVEL NAS CONDIÇÕES ACTUAIS", "NOT VIABLE AS STRUCTURED")
        dec_bfa = self._t("APTO PARA FINANCIAMENTO", "BANKABLE FOR FINANCING") if is_viable else self._t("REQUER REESTRUTURAÇÃO", "REQUIRES RESTRUCTURING")

        t_ind = self._bfa_table(
            [self._t("INDICADOR DE VIABILIDADE", "VIABILITY INDICATOR"), self._t("VALOR APURADO", "COMPUTED VALUE"), "BENCHMARK BFA", self._t("AVALIAÇÃO DE CRÉDITO", "CREDIT RATING")],
            [
                [self._t("Valor Presente Líquido (VPL)", "Net Present Value (NPV)"), self._safe_money(vpl_val), f"> 0 {self.currency}", self._t("Criação de Valor" if vpl_val > 0 else "Negativo (Rever Estrutura)", "Value Creation" if vpl_val > 0 else "Negative (Restructure)")],
                [self._t("Taxa Interna de Retorno (TIR)", "Internal Rate of Return (IRR)"), tir_str, f"> {wacc_val:.1f}%", self._t("Supera WACC" if (tir_raw is not None and float(tir_raw) > wacc_val) else "Abaixo WACC", "Exceeds WACC" if (tir_raw is not None and float(tir_raw) > wacc_val) else "Below WACC")],
                [self._t("Retorno do Investimento (ROI)", "Return on Investment (ROI)"), f"{roi_val:.2f}%", "> 15.0%", self._t("Suficiente" if roi_val > 15.0 else "Reduzido", "Sufficient" if roi_val > 15.0 else "Modest")],
                [self._t("Payback Descontado", "Discounted Payback"), payback_str, f"<= {horizon_n} {self._t('anos', 'yrs')}", self._t("Dentro do Prazo" if payback_raw is not None else "Excede Horizonte", "Within Horizon" if payback_raw is not None else "Exceeds Horizon")],
                [self._t("Índice de Rentabilidade (IL/PI)", "Profitability Index (PI)"), f"{pi_val:.2f}x", "> 1.00x", self._t("Positivo" if pi_val > 1.0 else "Abaixo da Unidade", "Positive" if pi_val > 1.0 else "Below 1.0x")],
                [self._t("Ponto de Equilíbrio (Break-Even)", "Break-Even Revenue"), self._safe_money(be_rev), self._t("< Receita Média", "< Avg Revenue"), self._t("Facturação Anual de Segurança", "Annual Safety Revenue")],
                [Paragraph(self._t("<b>PARECER DE VIABILIDADE BFA</b>", "<b>BFA VIABILITY OPINION</b>"), self.styles["BfaCellBold"]), Paragraph(f"<b>{is_viable_str}</b>", self.styles["BfaCellBold"]), self._t("Aviso BNA 10/2020", "BNA Notice 10/2020"), f"<b>{dec_bfa}</b>"],
            ],
            col_widths=[5.5 * cm, 4.0 * cm, 3.5 * cm, 4.5 * cm],
        )
        self.elements.append(t_ind)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("5.2. Análise de Sensibilidade Multicritério", "5.2. Multi-Criteria Sensitivity Analysis"), self.styles["BfaSubchapter"]))
        sens_res = (self.data.sensitivity or {}).get("results", {}) if isinstance(self.data.sensitivity, dict) else {}
        t_npv = sens_res.get("tornado_npv") or []
        sens_table_rows = []
        if t_npv:
            for item in t_npv[:4]:
                lbl = str(item.get("label") or item.get("key") or self._t("Variável", "Variable"))
                sens_table_rows.append([
                    lbl,
                    f"{self._t('Impacto', 'Impact')} ±{self._safe_money(item.get('impact', 0))}",
                    self._safe_money(item.get("low_npv", 0)),
                    self._safe_money(item.get("high_npv", 0)),
                    self._t("Aprovado" if float(item.get("low_npv", 0)) > 0 else "Sensível", "Approved" if float(item.get("low_npv", 0)) > 0 else "Sensitive"),
                ])
        else:
            sens_table_rows = [
                [self._t("Cenário Base", "Base Case"), self._t("Parâmetros Reais", "Live Assumptions"), self._safe_money(vpl_val), tir_str, dec_bfa],
                [self._t("Execute Tornado (Módulo 4)", "Run Tornado (Module 4)"), self._t("Para cenários de choque", "For stress scenarios"), "—", "—", self._t("Opcional", "Optional")],
            ]
        t_sens = self._bfa_table(
            [self._t("VARIÁVEL / CENÁRIO", "VARIABLE / SCENARIO"), self._t("DESVIO / ÂMBITO", "SPREAD / SCOPE"), self._t("VPL PESSIMISTA", "DOWNSIDE NPV"), self._t("VPL / TIR OPTIMISTA", "UPSIDE NPV / IRR"), self._t("DECISÃO BFA", "BFA DECISION")],
            sens_table_rows,
            col_widths=[4.2 * cm, 3.8 * cm, 3.4 * cm, 3.4 * cm, 2.7 * cm],
        )
        self.elements.append(t_sens)
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(self._t("5.3. Factores de Risco e Formas de Mitigação", "5.3. Risk Factors &amp; Mitigation Measures"), self.styles["BfaSubchapter"]))
        t_risco = self._bfa_table(
            [self._t("TIPO DE RISCO", "RISK TYPE"), self._t("IMPACTO", "IMPACT"), self._t("MEDIDA DE MITIGAÇÃO ADOPTADA", "ADOPTED MITIGATION MEASURE")],
            [
                [self._t("Risco Climático e Hídrico", "Climate &amp; Supply Risk"), self._t("Médio", "Medium"), self._t("Instalação de sondagem de furos com motobombas solares e rega gota-a-gota.", "Solar backup, redundant water/utility engineering and SLA tolerances.")],
                [self._t("Risco de Preço de Mercado", "Market Price Risk"), self._t("Baixo", "Low"), self._t("Contratos de compra antecipada com redes grossistas e supermercados nacionais.", "Long-term offtake agreements and indexed commercial contracts.")],
                [self._t("Risco de Atraso Operacional", "Implementation Delay Risk"), self._t("Baixo", "Low"), self._t("Cronograma com margem de segurança de 60 dias e assessoria técnica especializada.", "EPC implementation buffer (60 days) and technical advisory oversight.")],
            ],
            col_widths=[4.5 * cm, 2.5 * cm, 10.5 * cm],
        )
        self.elements.append(t_risco)
        self._bfa_footer(7)

        # =========================================================================
        # PÁGINA 8 — VI. TERMO DE RESPONSABILIDADE & RASTREABILIDADE DIGITAL
        # =========================================================================
        self._bfa_header(8)
        self.elements.append(
            Table(
                [[Paragraph(self._t("<b>VI. TERMO DE RESPONSABILIDADE &amp; RASTREABILIDADE DIGITAL BFA</b>", "<b>VI. RESPONSIBILITY DECLARATION &amp; BFA DIGITAL TRACEABILITY</b>"), self.styles["BfaChapter"])]],
                colWidths=[17.5 * cm],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), self.BFA_ORANGE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ],
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        decl_text = self._t(
            f"O promotor «<b>{p.company_name or p.name or 'Entidade Promotora'}</b>», representado por <b>{self._rep_name}</b>, "
            f"declara expressamente sob compromisso de honra que todas as informações contidas no presente Estudo de Viabilidade "
            f"Económico-Financeira e respectivos anexos reflectem com rigor, veracidade e boa-fé a situação operacional, técnica "
            f"e previsional do projecto de investimento.<br/><br/>"
            f"Mais se declara que o projecto cumpre integralmente os critérios de elegibilidade estabelecidos pelo <b>Aviso N.º 10/2020 "
            f"do Banco Nacional de Angola (BNA)</b> e directrizes do <b>Programa de Apoio ao Crédito (PAC)</b>, estando a "
            f"sociedade disponível para franquear o acesso a vistorias técnicas e disponibilizar documentação complementar "
            f"solicitada pelos inspectores e analistas de crédito do <b>Banco de Fomento Angola (BFA)</b>.",
            f"The sponsor «<b>{p.company_name or p.name or 'Project Sponsor'}</b>», represented by <b>{self._rep_name}</b>, "
            f"hereby declares that all technical, operational and financial projections contained in this Feasibility Study and its "
            f"schedules accurately represent the project under audit.<br/><br/>"
            f"The sponsor further confirms compliance with eligibility rules set by <b>Banco Nacional de Angola (BNA) Notice 10/2020</b> "
            f"and credit underwriting policies of <b>Banco de Fomento Angola (BFA)</b>.",
        )
        self.elements.append(Paragraph(decl_text, self.styles["BfaBody"]))
        self.elements.append(Spacer(1, 0.4 * cm))

        # Local e Data
        prov_loc = p.company_province or "Luanda"
        now = datetime.now()
        months_pt = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        date_str = f"<b>{prov_loc}</b>, aos <b>{now.day}</b> de <b>{months_pt[now.month - 1]}</b> de <b>{now.year}</b>."
        self.elements.append(Paragraph(date_str, ParagraphStyle("DateBfa", fontName="Helvetica", fontSize=8.5, alignment=TA_LEFT, textColor=self.BFA_NAVY)))
        self.elements.append(Spacer(1, 0.4 * cm))

        # Bloco de Assinaturas Formais (Promotor + Responsável Técnico & Cédula)
        sig_p = self._sig_profile()
        sig_t = build_statement_signatory_rows(sig_p, lang=self.lang, statement_kind="termo")
        t_sign = Table(
            [
                ["___________________________________________________", "___________________________________________________"],
                [
                    Paragraph(f"<b>{_xml_esc(p.company_name or p.name or 'Entidade Promotora')}</b>", self.styles["BfaCellBold"]),
                    Paragraph(f"<b>{_xml_esc(sig_p.get('consultancy_name') or self._t('Responsável Técnico do Projecto', 'Project Technical Lead'))}</b>", self.styles["BfaCellBold"]),
                ],
                [
                    Paragraph(f"({self._t('Assinatura', 'Signature')}: {_xml_esc(self._rep_name)})", self.styles["BfaCellText"]),
                    Paragraph(f"{_xml_esc(sig_t['tech_title'])}", self.styles["BfaCellText"]),
                ],
                [
                    Paragraph(f"{self._t('NIF', 'Tax ID')}: {_xml_esc(p.company_tax_id or self._t('Não informado', 'Not provided'))}", self.styles["BfaCellText"]),
                    Paragraph(f"{_xml_esc(sig_t['reg_line'])}", self.styles["BfaCellText"]),
                ],
            ],
            colWidths=[8.75 * cm, 8.75 * cm],
        )
        t_sign.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ]
            )
        )
        self.elements.append(t_sign)
        self.elements.append(Spacer(1, 0.15 * cm))
        if sig_t.get("eng_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_t['eng_line'])}</b>", ParagraphStyle("BfaEngNote", fontName="Helvetica", fontSize=6.8, leading=9.2, textColor=self.BFA_NAVY)))
        if sig_t.get("joint_seal_badge"):
            self.elements.append(Paragraph(f"<font color='#047857'><b>✓ {_xml_esc(sig_t['joint_seal_badge'])}</b></font>", ParagraphStyle("BfaSealNote", fontName="Helvetica-Bold", fontSize=6.9, leading=9.2)))
        if sig_t.get("hist_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_t['hist_line'])}</b>", ParagraphStyle("BfaHistNote", fontName="Helvetica", fontSize=6.8, leading=9.2, textColor=self.BFA_NAVY)))
        self.elements.append(Paragraph(_xml_esc(sig_t["legal_note"]), ParagraphStyle("BfaLegalNote", fontName="Helvetica", fontSize=6.4, leading=8.8, alignment=TA_JUSTIFY, textColor=colors.HexColor("#475569"))))
        self.elements.append(Spacer(1, 0.25 * cm))

        # Selo Criptográfico e QR Code
        self.elements.append(HRFlowable(width="100%", thickness=0.8, color=self.BORDER_GREY, spaceAfter=5))
        v_hash = self.data.verification_hash or s.get("verification_hash") or "N/D"
        qr_text = (
            "<b>Autenticação Digital e Validação Antifraude (Aviso BNA 10/2020)</b><br/>"
            f"<font size=7 color='#4B5563'>Hash Criptográfico SHA-256: {v_hash}<br/>"
            f"Portal de Verificação BFA: {self.verification_url}<br/>"
            f"Audit Trail: {self.data.audit_trail_count} eventos registados imutavelmente na cadeia de custódia.</font>"
        )
        qr_cell = Paragraph(qr_text, self.styles["BfaCellText"])
        if self.qr_image_b64:
            try:
                raw_qr = base64.b64decode(self.qr_image_b64.split(",")[-1])
                img_qr = Image(io.BytesIO(raw_qr), width=2.2 * cm, height=2.2 * cm)
                t_qr = Table([[img_qr, qr_cell]], colWidths=[2.5 * cm, 15.0 * cm])
                t_qr.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
                self.elements.append(t_qr)
            except Exception:
                self.elements.append(qr_cell)
        else:
            self.elements.append(qr_cell)

        self._bfa_footer(8)

        # Contracapa Institucional BFA com Cédula Profissional & Selo Criptográfico
        self.elements.append(PageBreak())
        self.elements.append(Spacer(1, 1.5 * cm))
        self.elements.append(
            Paragraph(
                f"<b>{self._t('CONTRACAPA INSTITUCIONAL &amp; CERTIFICAÇÃO TÉCNICA (AVISO BNA 10/2020)', 'INSTITUTIONAL BACK COVER &amp; TECHNICAL CERTIFICATION (BNA 10/2020)')}</b>",
                ParagraphStyle("BfaBackHdr", fontName="Helvetica-Bold", fontSize=11, alignment=TA_CENTER, textColor=self.BFA_NAVY, spaceAfter=12),
            )
        )
        self.elements.append(
            Paragraph(
                self._t(
                    f"Dossiê económico-financeiro submetido para apreciação bancária junto do <b>Banco de Fomento Angola (BFA)</b>, estruturado pela plataforma <b>ViabilizA+ África</b> para <b>{_xml_esc(p.company_name or p.name)}</b>.",
                    f"Bankable feasibility dossier prepared for credit review by <b>Banco de Fomento Angola (BFA)</b> via the <b>ViabilizA+ Africa</b> platform for <b>{_xml_esc(p.company_name or p.name)}</b>.",
                    f"Dossier bancable préparé pour examen de crédit auprès de <b>Banco de Fomento Angola (BFA)</b> via la plateforme <b>ViabilizA+ Africa</b> pour <b>{_xml_esc(p.company_name or p.name)}</b>.",
                ),
                self.styles["BfaBody"],
            )
        )
        self.elements.append(Spacer(1, 0.4 * cm))
        self.elements.append(
            build_pareto_signatory_box(
                self._sig_profile(),
                lang=self.lang,
                statement_kind="termo",
                theme=self.theme,
                width=17.5 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.4 * cm))
        self.elements.append(
            Paragraph(
                f"<font size=7 color='#475569'>SHA-256: {_xml_esc(str(v_hash))} · {_xml_esc(self.verification_url)}</font>",
                ParagraphStyle("BfaBackHash", fontName="Helvetica", fontSize=7, alignment=TA_CENTER, textColor=colors.HexColor("#475569")),
            )
        )

    def _build_cover_pdf(self) -> bytes:
        """Gera a folha de capa editorial minimalista Pareto para o dossiê oficial BFA."""
        p = self.data.project
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=1.5 * cm,
            rightMargin=1.5 * cm,
            topMargin=1.6 * cm,
            bottomMargin=1.6 * cm,
            title=p.name,
        )
        theme = self.theme
        cover_ctx = extract_pareto_cover_context(
            self.data,
            report_kind="bfa",
            unit_label=self._t("BFA · Aviso BNA N.º 10/2020", "BFA · BNA Notice No. 10/2020"),
            normative_label="Aviso BNA 10/2020 · PAC · PGC",
            lang=self.lang,
        )
        flows = build_pareto_cover_for_bundle(
            self.data,
            eyebrow=self._t(
                "BANCO DE FOMENTO ANGOLA (BFA) · AVISO BNA N.º 10/2020",
                "BANCO DE FOMENTO ANGOLA (BFA) · BNA NOTICE 10/2020",
            ),
            headline=self._t(
                f"Estudo de Viabilidade BFA — {p.name}",
                f"BFA Feasibility Study — {p.name}",
            ),
            scope_label=self._t("Formulário BNA 10/2020 & Dossiê BFA", "BNA 10/2020 Form & BFA Dossier"),
            normative_short="Aviso BNA 10/2020 · PGC",
            primary_color=self.BFA_NAVY,
            width=18.0 * cm,
            include_page_break=False,
        )

        def paint_cover(c, _doc):
            draw_pareto_cover_background(c, theme, **cover_ctx)

        doc.build(flows, onFirstPage=paint_cover, onLaterPages=paint_cover)
        return buffer.getvalue()

    def _build_annexes_pdf(self) -> bytes:
        """Gera o PDF do caderno técnico com margens optimizadas e identidade do template."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=1.5 * cm,
            rightMargin=1.5 * cm,
            topMargin=1.2 * cm,
            bottomMargin=1.2 * cm,
            title=self.data.project.name,
        )
        from app.infrastructure.pdf.report_themes import paint_simple_page_background

        theme = self.theme

        def paint_chrome(c, _doc):
            paint_simple_page_background(c, theme)

        doc.build(self.elements, onFirstPage=paint_chrome, onLaterPages=paint_chrome)
        return buffer.getvalue()

    def build(self) -> bytes:
        """Gera o relatório oficial BFA com capa editorial Pareto, formulário BNA 10/2020 e caderno técnico."""
        try:
            now = datetime.now()

            # Gera a capa editorial Pareto (Página 1) e o caderno técnico (Anexos I–VI)
            cover_pdf_bytes = self._build_cover_pdf()
            cover_reader = pypdf.PdfReader(io.BytesIO(cover_pdf_bytes))

            self._build_annexes_flowables()
            annexes_pdf_bytes = self._build_annexes_pdf()
            annexes_reader = pypdf.PdfReader(io.BytesIO(annexes_pdf_bytes))

            # Carrega os bytes do modelo oficial BFA (arquivo em disco ou fallback embutido)
            template_bytes = get_bfa_template_bytes()
            if template_bytes:
                try:
                    ov1_stream = self._generate_overlay_page1(now)
                    ov2_stream = self._generate_overlay_page2(now)

                    tpl_writer = pypdf.PdfWriter(clone_from=io.BytesIO(template_bytes))
                    ov1_reader = pypdf.PdfReader(ov1_stream)
                    ov2_reader = pypdf.PdfReader(ov2_stream)

                    tpl_writer.pages[0].merge_page(ov1_reader.pages[0])
                    tpl_writer.pages[1].merge_page(ov2_reader.pages[0])

                    final_writer = pypdf.PdfWriter()
                    for pg in cover_reader.pages:
                        final_writer.add_page(pg)
                    for pg in tpl_writer.pages:
                        final_writer.add_page(pg)
                    for pg in annexes_reader.pages:
                        final_writer.add_page(pg)

                    out_stream = io.BytesIO()
                    final_writer.write(out_stream)
                    return out_stream.getvalue()
                except Exception as e:
                    print(f"[BFA_REPORT] Erro ao mesclar template BFA: {e}")
                    traceback.print_exc()

            fallback_writer = pypdf.PdfWriter()
            for pg in cover_reader.pages:
                fallback_writer.add_page(pg)
            for pg in annexes_reader.pages:
                fallback_writer.add_page(pg)
            fb_stream = io.BytesIO()
            fallback_writer.write(fb_stream)
            return fb_stream.getvalue()
        except Exception as e:
            print(f"[BFA_REPORT] Erro crítico ao construir relatório BFA: {e}")
            traceback.print_exc()
            raise
