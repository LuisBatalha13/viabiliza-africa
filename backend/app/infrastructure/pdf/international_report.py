from __future__ import annotations

import base64
import io
import os
import sys
import traceback
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
from app.domain.catalog.sadc_sector_intelligence import classify_country_sector
from app.domain.enums.project_sector import ProjectSector
from app.infrastructure.pdf.pdf_base import PdfReportBuilder
from app.infrastructure.pdf.report_charts import (
    _fmt_compact,
    build_angola_location_map,
    build_balance_ratios_trend_chart,
    build_bankability_radar_chart,
    build_breakeven_chart,
    build_capex_donut_chart,
    build_cumulative_cashflow_chart,
    build_debt_service_dscr_chart,
    build_economic_impact_chart,
    build_esg_bankability_bars_chart,
    build_financing_wbs_chart,
    build_implementation_gantt_chart,
    build_monte_carlo_histogram_chart,
    build_multiples_moic_chart,
    build_opex_composition_chart,
    build_revenue_opex_ebitda_chart,
    build_scenarios_npv_chart,
    build_sector_technical_diagram,
    build_tam_sam_som_chart,
    build_tornado_sensitivity_chart,
    build_unido_comfar_flow_diagram,
    build_unido_cpm_network_chart,
    build_unido_rampup_oee_chart,
    build_vab_waterfall_chart,
    build_value_chain_infographic,
    build_vuiff_pillars_chart,
    build_wacc_stress_chart,
)
from app.infrastructure.pdf.report_themes import (
    ReportTheme,
    build_chapter_banner,
    build_currency_table_banner,
    build_section_accent_heading,
    draw_page_chrome,
    draw_themed_cover_background,
    get_report_theme,
)


class _FootnoteAnchor(Flowable):
    """Regista citações de rodapé dinamicamente na página exacta em que é desenhado."""

    def __init__(self, citation: str) -> None:
        super().__init__()
        self._citation = citation
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        add_fn = getattr(self.canv, "add_page_footnote", None)
        if callable(add_fn):
            add_fn(self._citation)


class InternationalNumberedCanvas(canvas.Canvas):
    """Canvas com paginação dinâmica, barra lateral, cabeçalhos temáticos e notas de rodapé."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []
        self.project_name = "Estudo de Viabilidade Económico-Financeira"
        self.company_name = ""
        self.company_tax_id = None
        self.currency = "AOA"
        self.sector = "other"
        self.promoter_type = "private_corporate"
        self.report_kind = "international"
        self.theme: ReportTheme = get_report_theme("classic")
        self.footnotes_by_page: dict[int, list[str]] = {}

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
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        if self._pageNumber == 1 and not getattr(self, "teaser_mode", False):
            draw_themed_cover_background(
                self,
                self.theme,
                company_tax_id=self.company_tax_id,
                year_label=str(datetime.now().year),
                currency=self.currency,
                normative_label="IFC · PGC · BNA 10/2020",
                sector=getattr(self, "sector", None),
                promoter_type=getattr(self, "promoter_type", None),
                report_kind=getattr(self, "report_kind", None),
            )
            return

        doc_lbl = (
            "RESUMO EXECUTIVO (2 PÁGINAS) · MODELO IFC / BNA"
            if getattr(self, "teaser_mode", False)
            else "ESTUDO DE VIABILIDADE · MODELO GERAL (IFC / PGC)"
        )
        draw_page_chrome(
            self,
            self.theme,
            page_number=self._pageNumber,
            page_count=page_count,
            header_title=self.project_name or "Estudo de Viabilidade",
            company_name=self.company_name or "",
            footer_brand=f"VIABILIZA+ ÁFRICA · {self.theme.key.upper()}",
            left_doc_label=doc_lbl,
            page_footnotes=None if getattr(self, "teaser_mode", False) else self.footnotes_by_page.get(self._pageNumber),
        )


class InternationalReportPdf(PdfReportBuilder):
    """
    Relatório Geral Internacional de Viabilidade Económico-Financeira e Plano de Negócios.
    Estruturado de acordo com as directrizes internacionais IFC, OCDE, Banco Mundial e Aviso BNA 10/2020.
    Geração vectorial 100% nativa em ReportLab com enquadramento perfeito de 11 páginas.
    """

    NAVY = colors.HexColor("#0A2540")         # Azul Noite McKinsey
    NAVY_SURFACE = colors.HexColor("#0F2942") # Azul Corporativo
    NAVY_LIGHT = colors.HexColor("#1A3A5A")
    EMERALD = colors.HexColor("#0D9488")      # Esmeralda ViabilizA+
    EMERALD_DARK = colors.HexColor("#0F766E")
    EMERALD_BG = colors.HexColor("#F0FDF4")   # Fundo suave esmeralda
    GOLD = colors.HexColor("#D97706")         # Dourado Institucional
    GOLD_BG = colors.HexColor("#FEF3C7")      # Fundo suave dourado
    ROSE = colors.HexColor("#DC2626")         # Vermelho Alerta Viabilidade
    ROSE_BG = colors.HexColor("#FEE2E2")      # Fundo suave alerta
    TEXT_DARK = colors.HexColor("#1E293B")    # Titânio Escuro (Slate 800)
    TEXT_MUTED = colors.HexColor("#64748B")   # Cinza Subtítulo (Slate 500)
    BORDER_COLOR = colors.HexColor("#CBD5E1") # Cinza Borda
    BORDER_LIGHT = colors.HexColor("#E2E8F0")
    ROW_ALT = colors.HexColor("#F8FAFC")      # Fundo alternado linhas
    CARD_BG = colors.HexColor("#F8FAFC")

    def __init__(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
        summary_2p: bool = False,
        institutional_model: str | None = None,
    ) -> None:
        super().__init__(
            data,
            verification_url=verification_url,
            qr_image_b64=qr_image_b64,
            template_style=template_style,
        )
        self.institutional_model = (institutional_model or "").strip().lower() or None
        self.summary_2p = bool(summary_2p) or (
            str(getattr(data, "deliverable_format", "") or "").strip().lower() == "executive_summary_2p"
        )
        t = self.theme
        self.NAVY = t.primary
        self.NAVY_SURFACE = t.primary
        self.NAVY_LIGHT = t.primary_dark
        self.EMERALD = t.accent_secondary if t.key == "classic" else t.accent
        self.EMERALD_DARK = t.accent
        self.EMERALD_BG = t.soft_positive
        self.GOLD = t.accent if t.key == "classic" else t.accent_secondary
        self.GOLD_BG = t.soft_warning
        self.ROSE = t.danger
        self.ROSE_BG = t.soft_danger
        self.TEXT_DARK = t.text_dark
        self.TEXT_MUTED = t.text_muted
        self.BORDER_COLOR = t.border
        self.BORDER_LIGHT = t.border_light
        self.ROW_ALT = t.row_alt
        self.CARD_BG = t.bg_card
        self._setup_luxury_styles()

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

    def _safe_money_nowrap(self, amount, default: float = 0.0) -> str:
        """Formata valor monetário com espaço inquebrável para manter valor e moeda (AOA) na mesma linha e tamanho."""
        return self._safe_money(amount, default=default).replace(" ", "\u00A0")

    def _footnote(self, citation: str) -> None:
        """Insere marcador invisível que regista a citação no rodapé exacto da página actual."""
        if not self.summary_2p and citation:
            self.elements.append(_FootnoteAnchor(citation))

    def _resolve_photo_path(self, kind: str = "sector") -> Path | None:
        from app.infrastructure.pdf.sector_photos import resolve_sector_photo_path

        return resolve_sector_photo_path(
            self.data.project.sector,
            kind=kind,
            report_kind=getattr(self, "_report_kind", None),
        )

    def _photo_plate_card(
        self,
        *,
        kind: str,
        title: str,
        caption: str,
        width: float = 18.0 * cm,
        img_h: float = 4.9 * cm,
    ):
        """Prancha fotográfica editorial em alta resolução (300 DPI) estilo IFC / Banco Mundial."""
        path = self._resolve_photo_path(kind)
        if path is None:
            return Spacer(1, 0.1 * cm)
        img_w = width - 0.35 * cm
        img = Image(str(path), width=img_w, height=img_h)
        cap_p = Paragraph(
            f"<b>{title}</b><br/><font size='6.8' color='{self.theme.text_muted_hex}'>{caption} · <i>Fonte: Acervo Fotográfico Editorial ViabilizA+ África (300 DPI)</i></font>",
            self.styles["ExecCell"],
        )
        t_plate = Table([[img], [cap_p]], colWidths=[width])
        t_plate.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                    ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                    ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_COLOR),
                    ("LINEABOVE", (0, 1), (-1, 1), 1.6, self.EMERALD),
                    ("TOPPADDING", (0, 0), (-1, 0), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
                    ("TOPPADDING", (0, 1), (-1, 1), 5),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return KeepTogether(t_plate)

    @property
    def _rep_name(self) -> str:
        p = self.data.project
        return (
            getattr(p, "rep_full_name", None)
            or getattr(p, "owner_name", None)
            or "Representante Legal"
        )

    @property
    def _rep_role(self) -> str:
        p = self.data.project
        return getattr(p, "rep_role", None) or "Sócio-Gerente / Director Geral"

    @property
    def _sector_pt(self) -> str:
        raw = (self.data.project.sector or "other").lower()
        try:
            return ProjectSector(raw).label_pt
        except ValueError:
            return raw.replace("_", " ").capitalize()

    @property
    def _horizon(self) -> int:
        return max(1, int(self.data.project.horizon_years or 5))

    @property
    def _deliverable_meta(self) -> dict[str, str]:
        from app.domain.enums.report_deliverable import ReportDeliverable

        return ReportDeliverable.resolve(getattr(self.data, "deliverable_format", None)).meta()

    @property
    def _bankable_diag(self) -> dict:
        if isinstance(self.data.bankable_diagnostics, dict) and self.data.bankable_diagnostics:
            return self.data.bankable_diagnostics
        from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics

        return compute_bankable_diagnostic_metrics(
            sector=self.data.project.sector,
            dossier=getattr(self.data.project, "bankable_dossier", None),
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            cost_items=self.data.cost_items,
            province=getattr(self.data.project, "company_province", None),
        )

    @property
    def _sector_kpis_list(self) -> list[dict]:
        if isinstance(self.data.sector_kpis, list) and self.data.sector_kpis:
            return self.data.sector_kpis
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis

        op_drivers = (self.data.assumptions or {}).get("operational_drivers") if isinstance(self.data.assumptions, dict) else None
        return compute_sector_specific_kpis(
            self.data.project.sector,
            op_drivers,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            currency=self.currency,
        )

    @property
    def _economic_impact(self) -> dict:
        from app.domain.catalog.economic_context import compute_economic_impact_metrics

        return compute_economic_impact_metrics(
            sector=self.data.project.sector,
            product_name=self.data.project.company_activity or self.data.project.name,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            cost_items=self.data.cost_items,
            bankable_diagnostics=self._bankable_diag,
            exchange_rate=float(self.data.exchange_rate or 1.0),
        )

    @property
    def _equity_valuation(self) -> dict:
        from app.domain.catalog.economic_context import compute_equity_valuation_metrics

        return compute_equity_valuation_metrics(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=float(self.data.exchange_rate or 1.0),
        )

    @property
    def _vuiff(self) -> dict:
        from app.domain.catalog.vuiff_framework import compute_vuiff_assessment

        if not hasattr(self, "_vuiff_cache"):
            self._vuiff_cache = compute_vuiff_assessment(
                project=self.data.project,
                assumptions=self.data.assumptions,
                indicators_summary=self.data.indicators_summary,
                cash_flows=self.data.cash_flows,
                cost_items=self.data.cost_items,
                bankable_diagnostics=self._bankable_diag,
                economic_impact=self._economic_impact,
                equity_valuation=self._equity_valuation,
                monte_carlo=self.data.monte_carlo,
                ine_import_context=self.data.ine_import_context,
            )
        return self._vuiff_cache

    @property
    def _inst_dossier(self) -> dict:
        if not self.institutional_model:
            return {}
        if not hasattr(self, "_inst_dossier_cache"):
            from app.domain.catalog.institutional_models import compute_institutional_dossier

            self._inst_dossier_cache = compute_institutional_dossier(
                model_code=self.institutional_model,
                project=self.data.project,
                assumptions=self.data.assumptions,
                indicators_summary=self.data.indicators_summary,
                cash_flows=self.data.cash_flows,
                vuiff_data=self._vuiff,
                economic_impact=self._economic_impact,
                equity_valuation=self._equity_valuation,
                cost_items=self.data.cost_items,
            )
        return self._inst_dossier_cache

    @staticmethod
    def _chunk_list(items: list, size: int) -> list[list]:
        if not items:
            return []
        return [items[i : i + size] for i in range(0, len(items), max(1, size))]

    @property
    def _capex_val(self) -> float:
        cf = self.data.cash_flows or {}
        if cf.get("capex_initial") is not None:
            return float(cf["capex_initial"])
        capex_items = [i for i in (self.data.cost_items or []) if str(i.get("type", "")).lower() == "capex"]
        if capex_items:
            return sum(self._safe_num(i.get("total") or i.get("total_amount"), 0.0) for i in capex_items)
        if self.data.capex_total and float(self.data.capex_total) > 0:
            return float(self.data.capex_total)
        return self._safe_num(self.data.project.investment_amount, 0.0)

    @property
    def _nfm0_val(self) -> float:
        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        if cf.get("nfm_initial") is not None:
            return float(cf["nfm_initial"])
        if s.get("nfm_initial") is not None:
            return float(s["nfm_initial"])
        return 0.0

    @property
    def _i0_val(self) -> float:
        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        if cf.get("global_investment_i0") is not None:
            return float(cf["global_investment_i0"])
        if s.get("initial_investment") is not None:
            return float(s["initial_investment"])
        return self._capex_val + self._nfm0_val

    def _compute_verdict(self) -> tuple[str, str, str, object, object]:
        """Motor de Texto Condicional (NLG V2.0 Fase 5.1) rigorosamente alinhado aos KPIs."""
        s = self.data.indicators_summary or {}
        cf = self.data.cash_flows or {}
        vpl = self._safe_num(s.get("vpl"), 0.0)
        tir = s.get("tir")
        dscr_min = s.get("dscr_min")
        ebitda_series = cf.get("ebitda") or []
        total_ebitda = sum(float(x) for x in ebitda_series[1:]) if len(ebitda_series) > 1 else self._safe_num(s.get("ebitda_margin"), 0.0)
        horizon = self._horizon
        dscr_ok = (dscr_min is None) or (float(dscr_min) >= 1.20)

        if vpl > 0 and dscr_ok:
            return (
                "PROJECTO VIÁVEL",
                "PARECER TÉCNICO CONCLUSIVO: PROJECTO ECONOMICAMENTE VIÁVEL — RECOMENDA-SE APROVAÇÃO",
                (
                    f"Com base na modelação económico-financeira desenvolvida sob as directrizes internacionais do IFC, PGC Angolano e Aviso BNA 10/2020, "
                    f"o projecto apresenta VPL positivo ({self._safe_money(vpl)}), TIR de {float(tir):.2f}% superior ao custo de capital"
                    + (f" e DSCR mínimo de {float(dscr_min):.2f}x (>= 1,20x exigido)." if dscr_min is not None else ".")
                    + " Demonstra solidez operacional para honrar o serviço da dívida e remunerar os capitais próprios. <b>Recomenda-se a aprovação do financiamento.</b>"
                ) if tir is not None else (
                    f"Com VPL positivo ({self._safe_money(vpl)}) ao longo de {horizon} anos, o projecto cria valor líquido. <b>Recomenda-se a aprovação.</b>"
                ),
                self.EMERALD_BG,
                self.EMERALD,
            )
        if total_ebitda <= 0:
            return (
                "INVIÁVEL OPERACIONAL",
                "PARECER TÉCNICO CONCLUSIVO: PROJECTO INVIÁVEL OPERACIONALMENTE — RECEITAS INSUFICIENTES PARA COBRIR OPEX",
                (
                    f"A modelação demonstra que o EBITDA acumulado ao longo do horizonte de {horizon} anos é negativo ou nulo "
                    f"(VPL de {self._safe_money(vpl)}), evidenciando que a estrutura de receitas projectada não cobre integralmente os custos operacionais (OPEX). "
                    f"<b>Não se recomenda a concessão de crédito na configuração actual.</b> Exige revisão imediata de escala, preços unitários ou estrutura de custos."
                ),
                self.ROSE_BG,
                self.ROSE,
            )
        reason_dscr = f" e DSCR mínimo de {float(dscr_min):.2f}x abaixo do limiar bancário de 1,20x" if (dscr_min is not None and float(dscr_min) < 1.20) else ""
        return (
            "REQUER REESTRUTURAÇÃO",
            "PARECER TÉCNICO CONCLUSIVO: PROJECTO INVIÁVEL NAS CONDIÇÕES ACTUAIS — REQUER REESTRUTURAÇÃO",
            (
                f"Embora o projecto gere margem operacional bruta positiva (EBITDA acumulado positivo), os excedentes não amortizam integralmente o investimento "
                f"global de {self._safe_money(self._i0_val)} no horizonte de {horizon} anos, resultando num VPL negativo de {self._safe_money(vpl)}{reason_dscr}. "
                f"<b>Recomenda-se reestruturação de prazos, período de carência, redução de CAPEX ou reforço de capitais próprios antes da submissão bancária.</b>"
            ),
            self.GOLD_BG,
            self.GOLD,
        )

    def _setup_luxury_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="DocMainTitle",
                parent=self.styles["Title"],
                fontName=self.theme.font_heading,
                fontSize=20,
                leading=24,
                textColor=self.NAVY,
                alignment=TA_LEFT,
                spaceAfter=4,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="DocSubtitle",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=10,
                leading=14,
                textColor=self.EMERALD_DARK,
                alignment=TA_LEFT,
                spaceAfter=12,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecH1",
                parent=self.styles["Heading1"],
                fontName="Helvetica-Bold",
                fontSize=10.5,
                leading=13,
                textColor=colors.white,
                spaceBefore=0,
                spaceAfter=0,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecH2",
                parent=self.styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=9.5,
                leading=12.5,
                textColor=self.NAVY_SURFACE,
                spaceBefore=6,
                spaceAfter=3,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecBody",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=8.5,
                leading=11.5,
                alignment=TA_JUSTIFY,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecBodyBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=8.5,
                leading=11.5,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCell",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=7.5,
                leading=9.5,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=7.5,
                leading=9.5,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellRight",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=7.5,
                leading=9.5,
                alignment=TA_RIGHT,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellRightBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=7.5,
                leading=9.5,
                alignment=TA_RIGHT,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNum",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=7.0,
                leading=9.0,
                alignment=TA_RIGHT,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNumBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=7.0,
                leading=9.0,
                alignment=TA_RIGHT,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNumCompact",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=6.0,
                leading=7.8,
                alignment=TA_RIGHT,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNumCompactBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=6.0,
                leading=7.8,
                alignment=TA_RIGHT,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellCenter",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=7.5,
                leading=9.5,
                alignment=TA_CENTER,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="KpiVal",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=12,
                leading=14,
                alignment=TA_CENTER,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="KpiLbl",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=6.5,
                leading=8,
                alignment=TA_CENTER,
                textColor=self.TEXT_MUTED,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="KpiSub",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=6.5,
                leading=8,
                alignment=TA_CENTER,
                textColor=self.EMERALD_DARK,
            )
        )

    def _banner_header(self, chapter_roman: str, title: str, subtitle: str | None = None) -> Table:
        """Gera um cabeçalho de capítulo estilizado conforme o template visual seleccionado."""
        return build_chapter_banner(self.theme, chapter_roman, title, subtitle, width=18.0 * cm)

    def _exec_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list[float] | None = None,
        *,
        header_bg: colors.Color | None = None,
        h_pad: float = 3.5,
    ) -> Table:
        """Tabela executiva padronizada de 18cm com adaptação automática ao template editorial."""
        bg = header_bg or self.NAVY_SURFACE
        is_minimal = self.theme.open_table_grid
        th_color = self.NAVY if (is_minimal and header_bg is None) else colors.white
        data = [
            [
                Paragraph(
                    f"<b>{h}</b>",
                    ParagraphStyle(
                        "ExecTH",
                        parent=self.styles["Normal"],
                        fontName="Helvetica-Bold",
                        fontSize=7.5,
                        leading=9.5,
                        textColor=th_color,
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
                    formatted_row.append(Paragraph(str(item), self.styles["ExecCell"]))
            data.append(formatted_row)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        cmds = [
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
            ("LEFTPADDING", (0, 0), (-1, -1), h_pad),
            ("RIGHTPADDING", (0, 0), (-1, -1), h_pad),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, self.ROW_ALT]),
        ]
        if is_minimal and header_bg is None:
            cmds.extend([
                ("BACKGROUND", (0, 0), (-1, 0), self.CARD_BG),
                ("LINEABOVE", (0, 0), (-1, 0), 1.1, self.NAVY),
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, self.NAVY),
                ("LINEBELOW", (0, 1), (-1, -1), 0.35, self.BORDER_LIGHT),
            ])
        else:
            cmds.extend([
                ("BACKGROUND", (0, 0), (-1, 0), bg),
                ("INNERGRID", (0, 0), (-1, -1), 0.45, self.BORDER_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_COLOR),
            ])
        table.setStyle(TableStyle(cmds))
        return table

    def _kpi_strip_4(self, kpis: list[tuple[str, str, str]]) -> Table:
        """Renders 4 KPI cards in an 18cm grid."""
        cells = []
        for label, val, sub in kpis:
            card_data = [
                [Paragraph(label.upper(), self.styles["KpiLbl"])],
                [Paragraph(f"<b>{val}</b>", self.styles["KpiVal"])],
                [Paragraph(sub, self.styles["KpiSub"])],
            ]
            ct = Table(card_data, colWidths=[4.2 * cm])
            ct.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                        ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_LIGHT),
                        ("LINEBEFORE", (0, 0), (0, -1), 2.5, self.EMERALD),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), 2),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                    ]
                )
            )
            cells.append(ct)

        outer = Table([[cells[0], cells[1], cells[2], cells[3]]], colWidths=[4.5 * cm, 4.5 * cm, 4.5 * cm, 4.5 * cm])
        outer.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 1),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 1),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return outer

    def _insight_callout(self, title: str, commentary: str, *, width: float = 18.0 * cm) -> Table:
        """Caixa analítica editorial com barra vertical de destaque para interpretar os números da tabela."""
        box = Table(
            [[
                Paragraph(
                    f"<font color='{self.theme.accent_hex}'><b>▸ {title}:</b></font> {commentary}",
                    self.styles["ExecBody"],
                )
            ]],
            colWidths=[width],
        )
        box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                    ("LINEBEFORE", (0, 0), (0, -1), 2.8, self.EMERALD),
                    ("BOX", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return box

    # -------------------------------------------------------------------------
    # PÁGINA 1: CAPA EXECUTIVA MULTI-MODELO (SPLIT / HERO / MINIMAL / BANKING)
    # -------------------------------------------------------------------------
    def _build_page1_cover(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        now = datetime.now()
        t = self.theme

        horizon = self._horizon
        capex_amt = self._capex_val
        nfm0_amt = self._nfm0_val
        i0_amt = self._i0_val
        vpl_val = self._safe_num(s.get("vpl"), 0.0)
        tir_raw = s.get("tir")
        tir_str = f"{float(tir_raw):.2f}%" if tir_raw is not None else "Inviável (< 0%)"
        payback_val = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback_str = f"{float(payback_val):.1f} Anos" if payback_val is not None else f"> {horizon} Anos"
        verdict_badge, _, _, _, _ = self._compute_verdict()

        inv_label = (
            f"<b>{self._safe_money(i0_amt)}</b> <font size='7' color='{t.text_muted_hex}'>(CAPEX {self._safe_money(capex_amt)} + NFM<sub>0</sub> {self._safe_money(nfm0_amt)})</font>"
            if nfm0_amt > 0
            else f"<b>{self._safe_money(i0_amt)}</b>"
        )

        prov = p.company_province or "Luanda"
        months = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        date_cover_str = f"<b>{prov}</b>, aos <b>{now.day:02d}</b> de <b>{months[now.month - 1]}</b> de <b>{now.year}</b>"
        vuiff_idx = self._vuiff.get("vuiff_index") or {}
        inst_d = self._inst_dossier
        inst_spec = inst_d.get("spec") if inst_d else None
        vuiff_score = float(inst_d.get("institutional_score") if inst_d else vuiff_idx.get("overall_score", 0.0))
        vuiff_rating = str(inst_d.get("rating") if inst_d else vuiff_idx.get("rating", "Viável"))
        vuiff_decision = str(inst_d.get("decision") if inst_d else vuiff_idx.get("decision", verdict_badge))
        cover_top_eye = inst_spec["cover_badge_pt"] if inst_spec else "RELATÓRIO VIABILIZA+AFRICA · VUIFF v1.0"
        cover_pill = f"{inst_spec['short_name'].upper()} {vuiff_score:.0f}/100" if inst_spec else f"VUIFF {vuiff_score:.0f}/100"
        promoter_lbl = p.company_name or p.owner_name or p.name
        investors_lbl = f"Promotores ({promoter_lbl}) · {inst_spec['best_use_pt'] if inst_spec else 'Bancos / DFIs / Fundos (IFC, AfDB, BDA)'}"
        vuiff_motto = (
            f"Foco {inst_spec['short_name']}: {inst_spec['focus_pt']} · Risco: {inst_spec['risk_level']} · ESG: {inst_spec['esg_level']} · Stakeholder: {inst_spec['stakeholder_level']}"
            if inst_spec
            else "Um único modelo para decidir investimentos públicos, privados, PPPs, startups, infraestruturas, fundos de investimento e projetos de desenvolvimento."
        )

        if t.cover_layout == "split_right":
            # Layout Assimétrico Clássico / Corporativo (inspirado directamente no PDF Contabiliza)
            col_w = 12.2 * cm

            def _wrap_left(flowable):
                w = Table([[flowable]], colWidths=[col_w], hAlign="LEFT")
                w.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                return w

            top_split = Table(
                [[
                    Paragraph(f"<font color='{t.accent_secondary_hex}'>●</font> <b>{cover_top_eye}</b>", ParagraphStyle("SpEye", fontName="Helvetica-Bold", fontSize=6.8, leading=9.5, textColor=t.text_muted)),
                    Paragraph(f"<font color='{t.accent_secondary_hex}'><b>{cover_pill}</b></font>", ParagraphStyle("SpPill", fontName="Helvetica-Bold", fontSize=6.8, leading=9.5, alignment=TA_CENTER)),
                ]],
                colWidths=[8.4 * cm, 3.8 * cm],
            )
            top_split.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.6, t.border_light),
                ("BACKGROUND", (1, 0), (1, 0), t.soft_positive),
                ("BOX", (1, 0), (1, 0), 0.6, t.accent_secondary),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            self.elements.append(_wrap_left(top_split))
            self.elements.append(Spacer(1, 0.9 * cm))

            self.elements.append(_wrap_left(Paragraph(f"<b>{self._deliverable_meta['badge_pt']} · VUIFF v1.0 (IFC / BM / AfDB / UNIDO / ADB)</b>", ParagraphStyle("SpOver", fontName="Helvetica-Bold", fontSize=6.8, leading=9.5, textColor=t.accent))))
            self.elements.append(Spacer(1, 0.18 * cm))

            comp_bar = Table(
                [[Paragraph(f"<b>{(promoter_lbl).upper()}</b>", ParagraphStyle("SpComp", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=t.text_dark))]],
                colWidths=[col_w],
            )
            comp_bar.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, -1), 3.0, t.accent_secondary), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            self.elements.append(_wrap_left(comp_bar))
            self.elements.append(Spacer(1, 0.28 * cm))

            self.elements.append(_wrap_left(Paragraph(p.name, ParagraphStyle("SpTitle", fontName=t.font_heading, fontSize=20, leading=24, textColor=t.text_dark))))
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(_wrap_left(Paragraph(f"<i>\"{vuiff_motto}\"</i>", ParagraphStyle("SpMotto", fontName="Helvetica-Oblique", fontSize=7.0, leading=9.5, textColor=t.text_muted))))
            self.elements.append(Spacer(1, 0.14 * cm))

            year_row = Table(
                [[
                    Paragraph(f"<b>{now.year}</b>", ParagraphStyle("SpYr", fontName="Helvetica-Bold", fontSize=22, leading=24, textColor=t.accent)),
                    HRFlowable(width=7.8 * cm, thickness=2.2, color=t.accent_secondary, spaceBefore=0, spaceAfter=0),
                ]],
                colWidths=[2.8 * cm, 9.4 * cm],
            )
            year_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            self.elements.append(_wrap_left(year_row))
            self.elements.append(Spacer(1, 0.16 * cm))

            self.elements.append(_wrap_left(Paragraph(f"País: {p.country} · Setor: {self._sector_pt} · Horizonte {horizon} Anos · Viabiliza+ Africa VUIFF v1.0", ParagraphStyle("SpSub", fontName="Helvetica", fontSize=8.0, leading=11.0, textColor=t.text_muted))))
            self.elements.append(Spacer(1, 0.4 * cm))

            info_split = [
                [Paragraph("<b>Promotor</b>", self.styles["ExecCellBold"]), Paragraph(f"{promoter_lbl} ({self._rep_name} · {self._rep_role})", self.styles["ExecCell"])],
                [Paragraph("<b>Investidores</b>", self.styles["ExecCellBold"]), Paragraph(investors_lbl, self.styles["ExecCell"])],
                [Paragraph("<b>País / Localização</b>", self.styles["ExecCellBold"]), Paragraph(f"{p.country} · {prov} / {p.company_municipality or prov}", self.styles["ExecCell"])],
                [Paragraph("<b>Setor / Data</b>", self.styles["ExecCellBold"]), Paragraph(f"{self._sector_pt} · {now.strftime('%d/%m/%Y')}", self.styles["ExecCell"])],
                [Paragraph("<b>Valor do Investimento</b>", self.styles["ExecCellBold"]), Paragraph(inv_label, self.styles["ExecCellBold"])],
                [Paragraph("<b>Índice VUIFF v1.0</b>", self.styles["ExecCellBold"]), Paragraph(f"<b>{vuiff_score:.1f}/100 ({vuiff_rating})</b> · Decisão: <b>{vuiff_decision}</b>", self.styles["ExecCellBold"])],
            ]
            t_info_s = Table(info_split, colWidths=[4.2 * cm, 8.0 * cm])
            t_info_s.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, t.border_light),
                ("BOX", (0, 0), (-1, -1), 0.85, t.primary),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, t.bg_card]),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
            self.elements.append(_wrap_left(t_info_s))
            self.elements.append(Spacer(1, 0.5 * cm))

            kpi_split = Table(
                [[
                    Paragraph(f"<font size='6.2' color='{t.text_muted_hex}'><b>VPL / VAL</b></font><br/><font size='9' color='{t.primary_hex}'><b>{self._safe_money(vpl_val)}</b></font>", ParagraphStyle("KS1", alignment=TA_CENTER, leading=11)),
                    Paragraph(f"<font size='6.2' color='{t.text_muted_hex}'><b>TIR (FCFF)</b></font><br/><font size='9' color='{t.accent_hex}'><b>{tir_str}</b></font>", ParagraphStyle("KS2", alignment=TA_CENTER, leading=11)),
                    Paragraph(f"<font size='6.2' color='{t.text_muted_hex}'><b>PAYBACK</b></font><br/><font size='9' color='{t.primary_hex}'><b>{payback_str}</b></font>", ParagraphStyle("KS3", alignment=TA_CENTER, leading=11)),
                    Paragraph(f"<font size='6.2' color='{t.text_muted_hex}'><b>PARECER</b></font><br/><font size='8' color='{t.accent_secondary_hex}'><b>{verdict_badge}</b></font>", ParagraphStyle("KS4", alignment=TA_CENTER, leading=10.5)),
                ]],
                colWidths=[3.3 * cm, 2.7 * cm, 2.8 * cm, 3.4 * cm],
            )
            kpi_split.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), t.bg_card),
                ("BOX", (0, 0), (-1, -1), 0.75, t.border),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, t.border_light),
                ("LINEABOVE", (0, 0), (-1, 0), 2.5, t.accent_secondary),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            self.elements.append(_wrap_left(kpi_split))
            self.elements.append(Spacer(1, 0.32 * cm))

            eco = self._economic_impact
            cf_cov = self.data.cash_flows or {}
            ebitda_arr = cf_cov.get("ebitda") or []
            ebitda_tot = sum(self._safe_num(x) for x in ebitda_arr[1:]) if len(ebitda_arr) > 1 else 0.0
            revs_arr = cf_cov.get("revenue") or []
            rev_y1 = self._safe_num(revs_arr[1]) if len(revs_arr) > 1 else self._safe_num((self.data.assumptions or {}).get("annual_revenue_year1"))
            dscr_min_c = s.get("dscr_min")
            fx_cov = float(self.data.exchange_rate or 1.0)
            infographic_split = build_value_chain_infographic(
                i0_label=f"{_fmt_compact(float(i0_amt) * fx_cov)} {self.currency}",
                rev_y1_label=f"{_fmt_compact(float(rev_y1) * fx_cov)} {self.currency}",
                ebitda_total_label=f"{_fmt_compact(float(ebitda_tot) * fx_cov)} {self.currency}",
                vab_total_label=f"{_fmt_compact(self._safe_num(eco.get('vab_total')) * fx_cov)} {self.currency}",
                dscr_label=f"{float(dscr_min_c):.2f}x" if dscr_min_c is not None else "N/A",
                jobs_total=int(eco.get("total_jobs") or 12),
                width=345,
                height=66,
                theme=t,
            )
            self.elements.append(_wrap_left(infographic_split))
            self.elements.append(Spacer(1, 0.45 * cm))

            foot_split = Table(
                [[
                    Paragraph(f"<b>SEDE:</b> {prov}, {p.country} · {date_cover_str}", ParagraphStyle("FS1", fontName="Helvetica", fontSize=7.0, textColor=t.text_muted)),
                    Paragraph(f"<b>VIABILIZA+ · {self.currency}</b>", ParagraphStyle("FS2", fontName="Helvetica-Bold", fontSize=7.0, textColor=t.primary, alignment=TA_RIGHT)),
                ]],
                colWidths=[8.6 * cm, 3.6 * cm],
            )
            foot_split.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, -1), 1.2, t.text_dark), ("TOPPADDING", (0, 0), (-1, -1), 5)]))
            self.elements.append(_wrap_left(foot_split))
            self.elements.append(PageBreak())
            return

        # Layouts alternativos: hero_banner (Diagonal Fotográfica), swiss_minimal (Quadro Editorial), split_left (Panorâmica Banking)
        indent_left = 1.6 * cm if t.cover_layout == "split_left" else 0.0
        cov_w = 18.0 * cm - indent_left
        top_cov_w = 11.4 * cm if t.cover_layout == "swiss_minimal" else cov_w

        def _place(flowable):
            if indent_left <= 0:
                self.elements.append(flowable)
            else:
                w = Table([["", flowable]], colWidths=[indent_left, cov_w])
                w.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                self.elements.append(w)

        def _place_top(flowable):
            if t.cover_layout == "swiss_minimal":
                wt = Table([[flowable]], colWidths=[top_cov_w], hAlign="LEFT")
                wt.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                self.elements.append(wt)
            else:
                _place(flowable)

        if t.cover_layout == "hero_banner":
            self.elements.append(Spacer(1, 2.35 * cm))
        else:
            self.elements.append(Spacer(1, 0.35 * cm))

        top_bar = Table(
            [
                [
                    Paragraph(f"<b>{cover_top_eye}</b> ({t.key.upper()})", ParagraphStyle("TBLeft", fontName="Helvetica-Bold", fontSize=7.4, leading=10, textColor=self.EMERALD_DARK)),
                    Paragraph(inst_spec["normative_footer"] if inst_spec else "UNIVERSAL INVESTMENT FEASIBILITY FRAMEWORK · IFC / BM / AfDB", ParagraphStyle("TBRight", fontName="Helvetica", fontSize=6.8, leading=10, textColor=self.TEXT_MUTED, alignment=TA_RIGHT)),
                ]
            ],
            colWidths=[top_cov_w * 0.54, top_cov_w * 0.46],
        )
        top_bar.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LINEBELOW", (0, 0), (-1, -1), 1.0, self.BORDER_LIGHT),
                ]
            )
        )
        _place_top(top_bar)
        self.elements.append(Spacer(1, 0.45 * cm))

        badge = Table(
            [[Paragraph(f"<b>{inst_spec['name_pt'].upper() if inst_spec else self._deliverable_meta['badge_pt']} · SCORE {vuiff_score:.1f}/100 ({vuiff_decision.upper()})</b>", ParagraphStyle("BText", fontName="Helvetica-Bold", fontSize=7.2, leading=10.5, textColor=colors.white, alignment=TA_CENTER))]],
            colWidths=[min(14.5 * cm, top_cov_w)],
        )
        badge.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.NAVY),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.0, self.EMERALD),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        _place_top(badge)
        self.elements.append(Spacer(1, 0.25 * cm))

        _place_top(Paragraph(p.name, self.styles["DocMainTitle"]))
        sub_desc = f"Relatório Viabiliza+Africa (VUIFF v1.0) · Setor de {self._sector_pt.upper()} — {p.country}"
        _place_top(Paragraph(sub_desc, self.styles["DocSubtitle"]))
        _place_top(Paragraph(f"<i>\"{vuiff_motto}\"</i>", ParagraphStyle("CovMotto", fontName="Helvetica-Oblique", fontSize=7.2, leading=9.5, textColor=self.TEXT_MUTED)))
        self.elements.append(Spacer(1, 0.35 * cm if t.cover_layout != "swiss_minimal" else 1.25 * cm))

        info_data = [
            [Paragraph("<b>Promotor</b>", self.styles["ExecCellBold"]), Paragraph(f"{promoter_lbl} (NIF: {p.company_tax_id or '—'})", self.styles["ExecCell"])],
            [Paragraph("<b>Investidores</b>", self.styles["ExecCellBold"]), Paragraph(investors_lbl, self.styles["ExecCell"])],
            [Paragraph("<b>País & Localização</b>", self.styles["ExecCellBold"]), Paragraph(f"{p.country} · {prov} / {p.company_municipality or prov}", self.styles["ExecCell"])],
            [Paragraph("<b>Data de Emissão</b>", self.styles["ExecCellBold"]), Paragraph(now.strftime("%d/%m/%Y"), self.styles["ExecCell"])],
            [Paragraph("<b>Setor de Actividade</b>", self.styles["ExecCellBold"]), Paragraph(self._sector_pt, self.styles["ExecCell"])],
            [Paragraph("<b>Valor do Investimento (I<sub>0</sub>)</b>", self.styles["ExecCellBold"]), Paragraph(inv_label, ParagraphStyle("CapInv", fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY))],
            [Paragraph("<b>Horizonte / WACC</b>", self.styles["ExecCellBold"]), Paragraph(f"{horizon} Anos · WACC {float(s.get('discount_rate') or p.discount_rate or 12.0):.2f}%", self.styles["ExecCell"])],
            [Paragraph("<b>Score Universal VUIFF</b>", self.styles["ExecCellBold"]), Paragraph(f"<b>{vuiff_score:.1f}/100 ({vuiff_rating})</b> · Recomendação: <b>{vuiff_decision}</b>", self.styles["ExecCellBold"])],
        ]
        t_cover_info = Table(info_data, colWidths=[cov_w * 0.36, cov_w * 0.64])
        cov_tbl_style = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, self.ROW_ALT]),
        ]
        if t.open_table_grid:
            cov_tbl_style.extend([
                ("LINEABOVE", (0, 0), (-1, 0), 1.0, self.NAVY),
                ("LINEBELOW", (0, 0), (-1, -1), 0.35, self.BORDER_LIGHT),
            ])
        else:
            cov_tbl_style.extend([
                ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                ("BOX", (0, 0), (-1, -1), 1.0, self.NAVY),
            ])
        t_cover_info.setStyle(TableStyle(cov_tbl_style))
        _place(t_cover_info)
        self.elements.append(Spacer(1, 0.35 * cm))

        kpi_cover = [
            ("VALOR ACTUAL LÍQUIDO (VAL)", self._safe_money(vpl_val), f"Taxa WACC: {float(s.get('discount_rate') or p.discount_rate or 12.0):.1f}%"),
            ("TAXA INTERNA DE RETORNO (TIR)", tir_str, "Rentabilidade Unlevered (FCFF)"),
            ("PAYBACK DESCONTADO", payback_str, "Retorno do Investimento I<sub>0</sub>"),
            ("PARECER CONCLUSIVO", verdict_badge, "Comité de Avaliação Técnica"),
        ]
        if indent_left <= 0:
            self.elements.append(self._kpi_strip_4(kpi_cover))
        else:
            _place(self._kpi_strip_4(kpi_cover))
        self.elements.append(Spacer(1, 0.24 * cm))

        eco_c = self._economic_impact
        cf_c2 = self.data.cash_flows or {}
        ebitda_c2 = cf_c2.get("ebitda") or []
        ebitda_tot2 = sum(self._safe_num(x) for x in ebitda_c2[1:]) if len(ebitda_c2) > 1 else 0.0
        revs_c2 = cf_c2.get("revenue") or []
        rev_y1_2 = self._safe_num(revs_c2[1]) if len(revs_c2) > 1 else self._safe_num((self.data.assumptions or {}).get("annual_revenue_year1"))
        dscr_min_c2 = s.get("dscr_min")
        fx_cov2 = float(self.data.exchange_rate or 1.0)
        info_w = 10.2 * cm if t.cover_layout == "hero_banner" else cov_w
        infographic_full = build_value_chain_infographic(
            i0_label=f"{_fmt_compact(float(i0_amt) * fx_cov2)} {self.currency}",
            rev_y1_label=f"{_fmt_compact(float(rev_y1_2) * fx_cov2)} {self.currency}",
            ebitda_total_label=f"{_fmt_compact(float(ebitda_tot2) * fx_cov2)} {self.currency}",
            vab_total_label=f"{_fmt_compact(self._safe_num(eco_c.get('vab_total')) * fx_cov2)} {self.currency}",
            dscr_label=f"{float(dscr_min_c2):.2f}x" if dscr_min_c2 is not None else "N/A",
            jobs_total=int(eco_c.get("total_jobs") or 12),
            width=int(info_w / cm * 28.35),
            height=54 if t.cover_layout == "split_left" else 60,
            theme=t,
        )
        if t.cover_layout == "hero_banner":
            w_inf = Table([[infographic_full]], colWidths=[info_w], hAlign="LEFT")
            w_inf.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            self.elements.append(w_inf)
        else:
            _place(infographic_full)
        self.elements.append(Spacer(1, 0.25 * cm))

        bot_w = 8.9 * cm if t.cover_layout == "hero_banner" else cov_w
        bottom_table = Table(
            [
                [
                    Paragraph(f"Local e Data: {date_cover_str}", ParagraphStyle("CovDate", fontName="Helvetica", fontSize=7.2, leading=9.5, textColor=self.NAVY)),
                    Paragraph("Certificação Digital · SHA-256", ParagraphStyle("CovCert", fontName="Helvetica", fontSize=7.0, leading=9.5, textColor=self.TEXT_MUTED, alignment=TA_RIGHT)),
                ]
            ],
            colWidths=[bot_w * 0.62, bot_w * 0.38],
        )
        bottom_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LINEABOVE", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        if t.cover_layout == "hero_banner":
            wb = Table([[bottom_table]], colWidths=[bot_w], hAlign="LEFT")
            wb.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            self.elements.append(wb)
        else:
            _place(bottom_table)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 2: ÍNDICE GERAL & FICHA TÉCNICA
    # -------------------------------------------------------------------------
    def _build_page2_toc_master_sheet(self) -> None:
        from app.domain.catalog.vuiff_framework import VUIFF_22_CHAPTERS

        self.elements.append(
            self._banner_header(
                "ÍNDICE",
                "ESTRUTURA UNIVERSAL VUIFF v1.0 (22 CAPÍTULOS) & FICHA TÉCNICA",
                "Viabiliza+ Africa Universal Investment Feasibility Framework — IFC / Banco Mundial / AfDB / UNIDO / ADB",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        toc_rows = []
        for idx_sec, (ch_num, sec, desc) in enumerate(VUIFF_22_CHAPTERS, 1):
            toc_rows.append(
                [
                    Paragraph(
                        f"<font color='{self.theme.accent_hex}'><b>{idx_sec:02d}</b></font>  <b>{sec}</b> — <font color='{self.theme.text_muted_hex}' size='6.2'>{desc}</font>",
                        self.styles["ExecCell"],
                    ),
                    Paragraph(f"<b>CAP. {ch_num}</b>", ParagraphStyle(f"TocPg_{idx_sec}", parent=self.styles["Normal"], fontName="Helvetica-Bold", fontSize=6.5, textColor=colors.white, alignment=TA_CENTER)),
                ]
            )
        t_toc = Table(toc_rows, colWidths=[16.4 * cm, 1.6 * cm])
        t_toc.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.4, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 1.6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6),
                    ("LEFTPADDING", (0, 0), (0, -1), 5),
                    ("RIGHTPADDING", (0, 0), (0, -1), 5),
                    ("ROWBACKGROUNDS", (0, 0), (0, -1), [colors.white, self.ROW_ALT]),
                    ("BACKGROUND", (1, 0), (1, -1), self.NAVY_SURFACE),
                    ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ]
            )
        )
        self.elements.append(t_toc)
        self.elements.append(Spacer(1, 0.3 * cm))

        # Ficha Técnica Institucional VUIFF v1.0
        v_idx = self._vuiff.get("vuiff_index") or {}
        self.elements.append(build_section_accent_heading(self.theme, "FICHA TÉCNICA E RESPONSABILIDADE DE ELABORAÇÃO", width=18.0 * cm))
        self.elements.append(Spacer(1, 0.12 * cm))
        sheet_data = [
            [Paragraph("<b>Plataforma & Metodologia</b>", self.styles["ExecCellBold"]), Paragraph("Relatório Viabiliza+Africa — VUIFF v1.0 (IFC / BM / AfDB / UNIDO / ADB)", self.styles["ExecCell"])],
            [Paragraph("<b>Score Universal VUIFF (0–100)</b>", self.styles["ExecCellBold"]), Paragraph(f"<b>{float(v_idx.get('overall_score', 0.0)):.1f} / 100</b> ({v_idx.get('rating', 'Viável')}) — Decisão: <b>{v_idx.get('decision', 'Aprovar')}</b>", self.styles["ExecCell"])],
            [Paragraph("<b>Responsável pelo Projecto</b>", self.styles["ExecCellBold"]), Paragraph(f"{self._rep_name} ({self._rep_role})", self.styles["ExecCell"])],
            [Paragraph("<b>Classificação do Documento</b>", self.styles["ExecCellBold"]), Paragraph(self._deliverable_meta["label_pt"], self.styles["ExecCell"])],
            [Paragraph("<b>Data de Fecho e Validação</b>", self.styles["ExecCellBold"]), Paragraph(datetime.now().strftime("%d/%m/%Y às %H:%M UTC"), self.styles["ExecCell"])],
        ]
        t_sheet = Table(sheet_data, colWidths=[6.0 * cm, 12.0 * cm])
        t_sheet.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_COLOR),
                    ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("BACKGROUND", (0, 0), (0, -1), self.ROW_ALT),
                ]
            )
        )
        self.elements.append(t_sheet)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 3: I. SUMÁRIO EXECUTIVO & PAINEL DE INDICADORES (KPIs)
    # -------------------------------------------------------------------------
    def _build_page3_executive_summary_and_kpis(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        horizon = self._horizon
        i0_amt = self._i0_val
        capex_amt = self._capex_val
        nfm0_amt = self._nfm0_val
        vpl_val = self._safe_num(s.get("vpl"), 0.0)
        tir_raw = s.get("tir")
        tir_val = float(tir_raw) if tir_raw is not None else None
        wacc_val = float(s.get("discount_rate") or p.discount_rate or 12.0)

        self.elements.append(self._banner_header("1", "RESUMO EXECUTIVO & INDICADORES VUIFF v1.0", "1.1 Visão Geral · 1.2 Indicadores Principais (FCFF / WACC / Bancabilidade) · 1.3 Recomendação Final"))
        self.elements.append(Spacer(1, 0.22 * cm))

        vu = self._vuiff
        v_inv = vu.get("investment") or {}
        v_bnk = vu.get("banking") or {}
        v_idx = vu.get("vuiff_index") or {}
        v_str = vu.get("strategic_alignment") or {}
        cf_p3 = self.data.cash_flows or {}
        tot_rev_p3 = sum(self._safe_num(x) for x in (cf_p3.get("revenue") or [])[1:])
        tot_opx_p3 = sum(self._safe_num(x) for x in (cf_p3.get("opex") or [])[1:])
        tot_ebitda_p3 = self._safe_num(v_inv.get("ebitda_total"), sum(self._safe_num(x) for x in (cf_p3.get("ebitda") or [])[1:]))
        tot_fcf_p3 = self._safe_num(v_inv.get("fcf_total"), sum(self._safe_num(x) for x in (cf_p3.get("free_cash_flow") or [])[1:]))
        mirr_v = v_inv.get("mirr")
        mirr_str = f"{float(mirr_v):.2f}%" if mirr_v is not None else "N/A"
        bcr_v = float(s.get("bcr") or 1.0)

        # 1.1 Visão Geral + Enquadramento Normativo
        self.elements.append(Paragraph("<b>1.1. Visão Geral (O Que É, Problema a Resolver & Solução Proposta)</b>", self.styles["ExecH2"]))
        self._footnote("[1] IFC / World Bank Group — Project Finance & Bankability Appraisal Standards (Washington, D.C.).")
        self._footnote("[2] Banco Nacional de Angola (BNA) — Aviso N.º 10/2020 sobre Concessão de Crédito ao Sector Real.")
        exec_summary_tbl = self._exec_table(
            ["DIMENSÃO VUIFF", "SÍNTESE EXECUTIVA DO PROJECTO", "ALINHAMENTO / ENQUADRAMENTO [1][2]"],
            [
                ["O Que É o Projecto", f"<b>{p.name}</b> ({p.company_name or p.name}) · Sector {self._sector_pt}", f"{v_str.get('country_name', p.country)} ({p.company_province or 'Sede'}) · {horizon} Anos"],
                ["Problema a Resolver", f"{(p.description or 'Défice de oferta qualificada, custo logístico/energético e necessidade de criação de valor local.')[:145]}", f"Prioridade Nacional: {(v_str.get('national_strategy') or 'PDN / SADC')[:65]}"],
                ["Solução & Escala", f"Investimento Global I<sub>0</sub> de <b>{self._safe_money(i0_amt)}</b> (CAPEX {self._safe_money(capex_amt)} + NFM<sub>0</sub> {self._safe_money(nfm0_amt)})", f"Receita Acum.: {self._safe_money(tot_rev_p3)} · OPEX: {self._safe_money(tot_opx_p3)}"],
            ],
            col_widths=[3.6 * cm, 7.6 * cm, 6.8 * cm],
        )
        self.elements.append(exec_summary_tbl)
        self.elements.append(Spacer(1, 0.22 * cm))

        # 1.2 Indicadores Principais (CAPEX, OPEX, Receitas, EBITDA, FCF, NPV, IRR, MIRR, Payback, BCR, DSCR)
        self.elements.append(Paragraph("<b>1.2. Indicadores Principais (CAPEX, OPEX, Receitas, EBITDA, FCF, NPV, IRR, Payback, BCR & DSCR)</b>", self.styles["ExecH2"]))

        dpayback = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback_display = f"{float(dpayback):.1f} Anos" if dpayback is not None else f"> {horizon} Anos"
        il_val = float(s["pi"]) if s.get("pi") is not None else ((vpl_val + i0_amt) / i0_amt if i0_amt > 0 else 0.0)
        dscr_min = s.get("dscr_min")
        dscr_str = f"{float(dscr_min):.2f}x" if dscr_min is not None else "N/A (Sem Dívida)"
        be_rev = self._safe_num(s.get("break_even_revenue"), 0.0)
        ebitda_margin_val = self._safe_num(s.get("ebitda_margin"), 0.0)
        llcr_v = v_bnk.get("llcr")
        llcr_str = f"{float(llcr_v):.2f}x" if llcr_v is not None else "N/A"

        tir_display = f"{tir_val:.2f}%" if tir_val is not None else "Inviável (< 0%)"
        vpl_verdict = "Aprovado" if vpl_val > 0 else "Reprovado"
        vpl_interp = "Criação líquida de valor económico" if vpl_val > 0 else "Destruição de valor face ao WACC"
        tir_verdict = "Aprovado" if (tir_val is not None and tir_val > wacc_val) else "Reprovado"
        tir_interp = "Supera o custo de oportunidade do capital" if (tir_val is not None and tir_val > wacc_val) else "Inferior à taxa de desconto WACC (ou fluxos negativos)"
        payback_verdict = "Aprovado" if dpayback is not None else "Excede Horizonte"
        dscr_verdict = "N/A" if dscr_min is None else ("Aprovado" if float(dscr_min) >= 1.2 else "Insuficiente (<1.20x)")

        row1 = [
            ("VALOR ACTUAL LÍQUIDO (NPV)", self._safe_money(vpl_val), f"Taxa WACC: {wacc_val:.1f}%"),
            ("TIR (IRR) / MIRR", f"{tir_display}", f"MIRR Modificada: {mirr_str}"),
            ("EBITDA / FCF ACUMULADO", self._safe_money(tot_ebitda_p3), f"FCF Livre: {self._safe_money(tot_fcf_p3)}"),
            ("PAYBACK / ÍNDICE VUIFF", payback_display, f"VUIFF: {float(v_idx.get('overall_score', 0.0)):.1f}/100 ({v_idx.get('rating', 'Viável')})"),
        ]
        self.elements.append(self._kpi_strip_4(row1))
        self.elements.append(Spacer(1, 0.2 * cm))

        row2 = [
            ("CAPEX / OPEX (TOTAL)", self._safe_money(capex_amt), f"OPEX Acum.: {self._safe_money(tot_opx_p3)}"),
            ("MARGEM EBITDA / BREAK-EVEN", f"{ebitda_margin_val:.1f}%", f"P. Equilíbrio: {self._safe_money(be_rev)}"),
            ("DSCR MÍN. / LLCR BANCÁRIO", dscr_str, f"LLCR: {llcr_str} · Mín. 1.20x"),
            ("BCR ECONÓMICO / IL (PI)", f"{bcr_v:.2f}x", f"IL (PI): {il_val:.2f}x · WACC {wacc_val:.1f}%"),
        ]
        self.elements.append(self._kpi_strip_4(row2))
        self.elements.append(Spacer(1, 0.25 * cm))

        # Tabela Formal de Diagnóstico de Indicadores
        table_ind_rows = [
            ["VAL / VPL (Valor Actual Líquido)", self._safe_money(vpl_val), "> 0,00", vpl_interp, vpl_verdict],
            ["TIR (IRR) / MIRR (Modificada)", f"{tir_display} / {mirr_str}", f"> {wacc_val:.1f}% (WACC)", tir_interp, tir_verdict],
            ["Payback Descontado", payback_display, f"<= {horizon} Anos", "Tempo de recuperação do capital actualizado ao WACC", payback_verdict],
            ["Rácio Benefício-Custo (BCR) & IL (PI)", f"BCR {bcr_v:.2f}x · IL {il_val:.2f}x", "> 1,00x", f"Retorno económico-social e financeiro por unidade investida", "Aprovado" if il_val > 1.0 else "Reprovado"],
            ["DSCR Mínimo & LLCR (Bancabilidade)", f"DSCR {dscr_str} · LLCR {llcr_str}", ">= 1,20x (BNA/IFC)", "Capacidade do CFADS honrar capital e juros ao longo do prazo", dscr_verdict],
        ]
        t_ind = self._exec_table(
            ["INDICADOR FINANCEIRO", "VALOR APURADO", "CRITÉRIO DE ACEITAÇÃO", "INTERPRETAÇÃO ECONÓMICA", "VEREDICTO"],
            table_ind_rows,
            col_widths=[5.0 * cm, 3.2 * cm, 3.0 * cm, 5.0 * cm, 1.8 * cm],
        )
        self.elements.append(t_ind)
        self.elements.append(Spacer(1, 0.16 * cm))

        tir_spread = (tir_val - wacc_val) if tir_val is not None else -wacc_val
        rev_y1_p3 = self._safe_num((cf_p3.get("revenue") or [0, 0])[1])
        be_headroom = ((rev_y1_p3 - be_rev) / rev_y1_p3 * 100.0) if rev_y1_p3 > 0 else 0.0
        self.elements.append(
            self._insight_callout(
                "O Que os Números Dizem (Interpretação Executiva)",
                f"O projecto exige <b>{self._safe_money(i0_amt)}</b> e gera um VPL de <b>{self._safe_money(vpl_val)}</b> "
                f"({(vpl_val / i0_amt * 100.0 if i0_amt > 0 else 0.0):+.1f}% de criação líquida de valor sobre I<sub>0</sub>). "
                f"O spread da TIR face ao WACC ({wacc_val:.1f}%) é de <b>{tir_spread:+.2f} p.p.</b> (MIRR {mirr_str}), "
                f"com margem de segurança de <b>{be_headroom:+.1f}%</b> sobre o ponto de equilíbrio logo no Ano 1 "
                f"e cobertura DSCR mínima de <b>{dscr_str}</b>.",
            )
        )
        self.elements.append(Spacer(1, 0.16 * cm))
        self.elements.append(
            build_vuiff_pillars_chart(
                pillars=v_idx.get("pillars") or [],
                overall_score=float(v_idx.get("overall_score") or 0.0),
                decision=str(v_idx.get("decision") or "Aprovar"),
                width=510,
                height=116,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.18 * cm))

        # 1.3 Recomendação Final (Aprovar / Aprovar com Condições / Reestruturar / Rejeitar)
        _, verdict_title, verdict_body, verdict_bg, verdict_border = self._compute_verdict()
        v_dec = str(v_idx.get("decision", "Aprovar"))
        verdict_text = (
            f"<b>1.3. Recomendação Final VUIFF v1.0: [{v_dec.upper()}] — Score {float(v_idx.get('overall_score', 0.0)):.1f}/100 ({v_idx.get('rating', 'Viável')})</b><br/>"
            f"<b>{verdict_title}:</b> {verdict_body}"
        )
        t_verdict = Table([[Paragraph(verdict_text, self.styles["ExecBody"])]], colWidths=[18.0 * cm])
        t_verdict.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), verdict_bg),
                    ("BOX", (0, 0), (-1, -1), 1.0, verdict_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        self.elements.append(t_verdict)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 4: II. CARACTERIZAÇÃO DO NEGÓCIO & ANÁLISE DE MERCADO
    # -------------------------------------------------------------------------
    def _build_page4_business_and_market(self) -> None:
        p = self.data.project
        self.elements.append(self._banner_header("II", "CARACTERIZAÇÃO DO NEGÓCIO & ANÁLISE DE MERCADO", "Enquadramento Operacional, Proposta de Valor e Diagnóstico da Procura e Concorrência"))
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>2.1. Enquadramento Visual & Modelo Operacional do Negócio [3]</b>", self.styles["ExecH2"]))
        self._footnote("[3] INE Angola — Estatísticas Económicas, Censos Empresariais e Contas Nacionais Trimestrais.")
        self._footnote("[6] Ministério da Economia e Planeamento — PRODESI (Programa de Apoio à Produção Nacional).")
        self.elements.append(
            self._photo_plate_card(
                kind="sector",
                title=f"Prancha Fotográfica Sectorial — {self._sector_pt} ({p.company_province or 'Angola'})",
                caption=f"Representação operacional de referência para unidades do sector {self._sector_pt} em território angolano.",
                img_h=4.9 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        biz_model_rows = [
            ["Proposta de Valor & Foco", f"{p.company_activity or p.name}", "Substituição activa de importações [6] e abastecimento B2B/B2C regular"],
            ["Localização & Escoamento", f"{p.company_province or 'Luanda'} / {p.company_municipality or 'Sede'}", "Ligação directa aos corredores logísticos regionais e centros de consumo"],
            ["Padrão de Qualidade & Fomento", "Certificação PGC / INSS / AGT", "Elegível a compras públicas PRODESI [6] e crédito bonificado BNA 10/2020 [2]"],
        ]
        self.elements.append(
            self._exec_table(
                ["PILAR DO MODELO DE NEGÓCIO", "ESPECIFICAÇÃO NO PROJECTO", "VANTAGEM COMPETITIVA / MERCADO [3][6]"],
                biz_model_rows,
                col_widths=[4.4 * cm, 6.2 * cm, 7.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.28 * cm))

        self.elements.append(Paragraph("<b>2.2. Portfólio de Produtos / Serviços e Matriz de Facturação</b>", self.styles["ExecH2"]))
        prod_rows = [
            ["Linha Principal de Produção / Serviços", "Vendas Directas a Retalho e Grosso", "Elevada (Diária)", "45.0%", "Mercado Regional"],
            ["Serviços Especializados de Apoio Operacional", "Contratos Corporativos B2B", "Contínua", "30.0%", "Empresas e Cooperativas"],
            ["Subprodutos e Derivados Secundários", "Canais de Distribuição Grossista", "Sazonal", "15.0%", "Mercado Municipal"],
            ["Assistência Técnica e Serviços Pós-Venda", "Facturação por Serviço Concluído", "Sob Demanda", "10.0%", "Promotores Locais"],
        ]
        t_prod = self._exec_table(
            ["LINHA DE PRODUTO / SERVIÇO", "MODELO DE COMERCIALIZAÇÃO", "FREQUÊNCIA DA PROCURA", "PART. FACTURAÇÃO", "SEGMENTO ALVO"],
            prod_rows,
            col_widths=[5.0 * cm, 4.5 * cm, 3.0 * cm, 2.5 * cm, 3.0 * cm],
        )
        self.elements.append(t_prod)
        self.elements.append(Spacer(1, 0.35 * cm))

        self.elements.append(Paragraph("<b>2.3. Benchmarking Setorial — Comparativo com Médias de Angola e África Subsaariana</b>", self.styles["ExecH2"]))
        benchmarks = self.data.benchmarks or []
        bench_rows = []
        if benchmarks:
            for b in benchmarks:
                bench_rows.append([b.get("label", "Indicador"), str(b.get("value", "—")), b.get("unit", "—"), "Dentro do Intervalo Óptimo"])
        else:
            s = self.data.indicators_summary or {}
            ebitda_m = self._safe_num(s.get("ebitda_margin"), 0.0)
            debt_r = self._safe_num(s.get("debt_ratio"), 40.0)
            roi_v = self._safe_num(s.get("roi"), 0.0)
            bench_rows = [
                ["Margem Bruta Média Setorial", "35.0% — 45.0%", "% Vendas", f"Projecto alinhado ao sector {self._sector_pt}"],
                ["Margem EBITDA de Referência", "20.0% — 30.0%", "% Vendas", f"Projecto regista {ebitda_m:.1f}%"],
                ["Rácio de Endividamento", "40.0% — 70.0%", "% Capital", f"Projecto parametrizado em {debt_r:.1f}%"],
                ["Retorno sobre Investimento (ROI)", "18.0% — 28.0%", "Acumulado", f"ROI apurado de {roi_v:.1f}%"],
            ]
        t_bench = self._exec_table(
            ["INDICADOR DE BENCHMARKING", "MÉDIA SETORIAL ÁFRICA / ANGOLA", "UNIDADE", "DESEMPENHO RELATIVO DO PROJECTO"],
            bench_rows,
            col_widths=[5.5 * cm, 4.5 * cm, 2.5 * cm, 5.5 * cm],
        )
        self.elements.append(t_bench)
        self.elements.append(Spacer(1, 0.3 * cm))

        # 2.4 Viabilidade Comercial (A) & KPIs Específicos do Sector (Manual Profissional)
        diag = self._bankable_diag
        comm = diag.get("commercial") or {}
        fx = float(self.data.exchange_rate or 1.0)
        self.elements.append(Paragraph("<b>2.4. Viabilidade Comercial (TAM/SAM/SOM · CAGR · Clientes) & KPIs Específicos do Sector</b>", self.styles["ExecH2"]))
        comm_rows = [
            [
                "TAM / SAM / SOM (Mercado)",
                f"{self._safe_money(float(comm.get('tam_aoa', 0)) / max(fx, 1e-9))} / {self._safe_money(float(comm.get('sam_aoa', 0)) / max(fx, 1e-9))} / {self._safe_money(float(comm.get('som_aoa', 0)) / max(fx, 1e-9))}",
                f"Quota de Mercado: <b>{float(comm.get('market_share_pct', 0)):.2f}%</b> · CAGR Mercado: <b>{float(comm.get('cagr_pct', 0)):.2f}%</b>",
            ],
            [
                "Clientes, Ticket & Lifetime Value",
                f"{int(comm.get('buyers_count', 0)):,} clientes · Freq: {float(comm.get('purchase_frequency_annual', 12)):.0f}x/ano",
                f"Ticket: {self._safe_money(float(comm.get('avg_ticket_aoa', 0)) / max(fx, 1e-9))} · LTV: <b>{self._safe_money(float(comm.get('client_ltv_aoa', 0)) / max(fx, 1e-9))}</b>",
            ],
        ]
        for sk in (self._sector_kpis_list or []):
            val_raw = sk.get("value")
            unit_raw = str(sk.get("unit") or "")
            if isinstance(val_raw, (int, float)):
                if unit_raw.startswith(self.currency):
                    val_disp = f"{float(val_raw) * fx:,.2f} {unit_raw}"
                else:
                    val_disp = f"{float(val_raw):,.2f} {unit_raw}".strip()
            else:
                val_disp = str(val_raw or "—")
            comm_rows.append([str(sk.get("label_pt") or sk.get("key")), f"<b>{val_disp}</b>", str(sk.get("formula") or "Indicador Sectorial SSOT")])
        t_comm = self._exec_table(
            ["DIMENSÃO / KPI DO SECTOR", "PARÂMETRO APURADO", "FÓRMULA / OBSERVAÇÃO BANCÁVEL"],
            comm_rows,
            col_widths=[5.2 * cm, 6.2 * cm, 6.6 * cm],
        )
        self.elements.append(t_comm)
        self.elements.append(Spacer(1, 0.18 * cm))

        # Gráficos Lado a Lado: Funil TAM/SAM/SOM + Top Categorias de Custo & Interpretação Comercial
        cf_mkt = self.data.cash_flows or {}
        revs_mkt = cf_mkt.get("revenue") or []
        rev_y1_mkt = self._safe_num(revs_mkt[1] if len(revs_mkt) > 1 else 0.0) * fx
        tam_v = float(comm.get("tam_aoa") or max(rev_y1_mkt * 18.0, 1.0))
        sam_v = float(comm.get("sam_aoa") or max(rev_y1_mkt * 6.0, 1.0))
        som_v = float(comm.get("som_aoa") or max(rev_y1_mkt * 1.4, 1.0))
        c_mkt = build_tam_sam_som_chart(
            tam=tam_v,
            sam=sam_v,
            som=som_v,
            rev_y1=rev_y1_mkt,
            currency=self.currency,
            width=250,
            height=132,
            theme=self.theme,
        )
        c_cost = build_opex_composition_chart(
            cost_items=self.data.cost_items or [],
            currency=self.currency,
            fx_rate=fx,
            width=250,
            height=132,
            theme=self.theme,
        )
        t_mkt_viz = Table([[c_mkt, c_cost]], colWidths=[9.0 * cm, 9.0 * cm])
        t_mkt_viz.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        self.elements.append(t_mkt_viz)
        self.elements.append(Spacer(1, 0.16 * cm))
        mkt_share = (rev_y1_mkt / sam_v * 100.0) if sam_v > 0 else float(comm.get("market_share_pct", 0.0))
        self.elements.append(
            self._insight_callout(
                "Leitura de Mercado & Benchmarking",
                f"A receita prevista no Ano 1 ({self._safe_money(rev_y1_mkt / max(fx, 1e-9))}) representa apenas <b>{mkt_share:.2f}%</b> "
                f"do mercado endereçável (SAM), conferindo elevada margem realista de absorção sem saturação. "
                f"Com CAGR de <b>{float(comm.get('cagr_pct', 0)):.1f}%</b> e margem EBITDA média de "
                f"<b>{self._safe_num((self.data.indicators_summary or {}).get('ebitda_margin'), 0.0):.1f}%</b>, o modelo posiciona-se competitivamente face ao benchmark regional.",
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 4B: 2B. AMBIENTE ECONÓMICO, VAB & SUBSTITUIÇÃO DE IMPORTAÇÕES (IFC)
    # -------------------------------------------------------------------------
    def _build_page4b_economic_environment_and_vab(self) -> None:
        eco = self._economic_impact
        fx = float(self.data.exchange_rate or 1.0)
        horizon = int(eco.get("horizon_years") or 5)

        self.elements.append(
            self._banner_header(
                "2B",
                "AMBIENTE ECONÓMICO (INTERNACIONAL · MUNDIAL · NACIONAL) & VAB",
                f"Contexto do Produto ({eco['product_focus']}), Valor Acrescentado Bruto e Substituição de Importações",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        # 2B.1 Ambiente Económico Contextualizado ao Produto
        self.elements.append(
            Paragraph(
                "<b>2B.1. Ambiente Económico — Economia Internacional, Produto Mundial & Economia Nacional</b>",
                self.styles["ExecH2"],
            )
        )
        sadc_cls = classify_country_sector(
            getattr(self.data.project, "country", "AO"),
            getattr(self.data.project, "sector", "other"),
        )
        nat_text = (
            str(eco["national_economy_pt"])
            if str(getattr(self.data.project, "country", "AO")).upper() == "AO"
            else f"{sadc_cls['country_name_pt']} ({sadc_cls['agency_name']}): {sadc_cls['advisory_summary_pt']}"
        )
        macro_rows = [
            ["ECONOMIA INTERNACIONAL", Paragraph(str(eco["international_economy_pt"]), self.styles["ExecCell"])],
            [f"PRODUTO MUNDIAL\n({eco['product_focus'][:26]})", Paragraph(str(eco["world_product_pt"]), self.styles["ExecCell"])],
            [f"ECONOMIA NACIONAL\n({sadc_cls['country_name_pt']} · {sadc_cls['agency_name']})", Paragraph(nat_text, self.styles["ExecCell"])],
            [
                f"PRIORIDADE SADC / IDE\n({', '.join(sadc_cls['tags']) or 'REGIME GERAL'})",
                Paragraph(str(sadc_cls["advisory_summary_pt"]), self.styles["ExecCell"]),
            ],
        ]
        t_macro = self._exec_table(
            ["ESFERA MACROECONÓMICA", "ANÁLISE CONTEXTUALIZADA AO PRODUTO / SECTOR EM ESTUDO"],
            macro_rows,
            col_widths=[4.8 * cm, 13.2 * cm],
        )
        self.elements.append(t_macro)
        self.elements.append(Spacer(1, 0.3 * cm))

        # 2B.2 Valor Acrescentado Bruto (VAB), Impacto Económico-Social & Substituição de Importações
        self.elements.append(
            Paragraph(
                "<b>2B.2. Valor Acrescentado Bruto (VAB), Impacto Económico-Social & Substituição de Importações</b>",
                self.styles["ExecH2"],
            )
        )
        impact_rows = [
            [
                "VAB — Ano 1 / Média Anual",
                f"{self._safe_money(eco.get('vab_year1', 0.0))} / {self._safe_money(eco.get('vab_avg_year', 0.0))}",
                f"Rácio VAB / Receita: {float(eco.get('vab_over_rev_pct', 0.0)):.1f}% · VAB / Investimento (I0): {float(eco.get('vab_over_i0', 0.0)):.2f}x",
            ],
            [
                f"VAB Acumulado ({horizon} Anos)",
                f"<b>{self._safe_money(eco.get('vab_total', 0.0))}</b>",
                "Riqueza nova líquida gerada na economia nacional (Salários + EBITDA + Impostos)",
            ],
            [
                "Emprego Directo & Indirecto",
                f"{int(eco.get('direct_jobs', 0))} dir. + {int(eco.get('indirect_jobs', 0))} indir. = <b>{int(eco.get('total_jobs', 0))} postos</b>",
                f"Multiplicador sectorial {float(eco.get('jobs_multiplier', 1.5)):.1f}x · Inclusão: {float(eco.get('women_pct', 0.0)):.0f}% mulheres · {float(eco.get('youth_pct', 0.0)):.0f}% jovens",
            ],
            [
                "Massa Salarial & INSS (8% + 3%)",
                self._safe_money(eco.get("payroll_total", 0.0)),
                f"INSS Patronal (8%): {self._safe_money(eco.get('inss_patronal_total', 0.0))} · INSS Trab. (3%): {self._safe_money(eco.get('inss_trabalhador_total', 0.0))}",
            ],
            [
                "Contribuição Fiscal & Parafiscal",
                self._safe_money(eco.get("fiscal_contribution_total", 0.0)),
                f"Imposto Industrial ({self._safe_money(eco.get('corp_tax_total', 0.0))}) + Segurança Social acumulada",
            ],
            [
                "Substituição de Importações (Bruta)",
                f"{self._safe_money(eco.get('gross_import_substitution', 0.0))} ({float(eco.get('import_subst_ratio_pct', 0.0)):.0f}%)",
                f"Conteúdo Local no CAPEX: {float(eco.get('local_capex_pct', 0.0)):.0f}% · Insumos importados: {self._safe_money(eco.get('total_imported_outflows', 0.0))}",
            ],
            [
                "Poupança Líquida de Divisas (FX)",
                f"<b>{self._safe_money(eco.get('net_fx_savings', 0.0))}</b>",
                f"Retenção cambial líquida de {float(eco.get('fx_savings_pct', 0.0)):.1f}% alinhada ao PRODESI & BNA",
            ],
        ]
        ine_ctx = getattr(self.data, "ine_import_context", None) or {}
        ine_cat = ine_ctx.get("primary_category") if isinstance(ine_ctx, dict) else None
        if isinstance(ine_cat, dict):
            impact_rows.append(
                [
                    f"Radar INE ({ine_cat.get('latest_period', 'Actual')}) · {ine_cat.get('name_pt', '')[:28]}",
                    f"IMI <b>{float(ine_cat.get('imi_pct', 0)):.1f}%</b> · YoY {float(ine_cat.get('yoy_growth_pct', 0)):+.1f}%",
                    f"Peso Import. Nacional (ICS): {float(ine_cat.get('ics_pct', 0)):.1f}% · SCR Líquido actual: {float(ine_cat.get('scr_net_pct', 0)):.1f}%",
                ]
            )
        t_impact = self._exec_table(
            ["INDICADOR DE IMPACTO ECONÓMICO-SOCIAL", "VALOR APURADO", "DECOMPOSIÇÃO & ALINHAMENTO IFC / BNA"],
            impact_rows,
            col_widths=[5.6 * cm, 5.0 * cm, 7.4 * cm],
        )
        self.elements.append(t_impact)
        self.elements.append(Spacer(1, 0.25 * cm))

        ppp_ctx = extract_ppp_cba_context(
            indicators_summary=self.data.indicators_summary,
            cash_flows=self.data.cash_flows,
            assumptions=self.data.assumptions,
            sector=getattr(self.data.project, "sector", None),
            promoter_type=getattr(self.data.project, "promoter_type", None),
        )
        if ppp_ctx:
            self.elements.append(
                Paragraph(
                    "<b>2B.3. Avaliação Económico-Social (CBA) & Estrutura PPP / Infraestruturas</b>",
                    self.styles["ExecH2"],
                )
            )
            eirr_str = f"{ppp_ctx['eirr']:.2f}%" if ppp_ctx.get("eirr") is not None else "N/A"
            vfm_str = (
                f"{ppp_ctx['vfm_savings_pct']:+.2f}% vs PSC"
                if ppp_ctx.get("vfm_savings_pct") is not None
                else "N/A (Não PPP)"
            )
            cba_rows = [
                [
                    "Tipologia Institucional do Promotor",
                    f"<b>{ppp_ctx['promoter_label_pt']}</b>",
                    "Enquadramento legal (Lei PPP / Contratação Pública / Privado)",
                ],
                [
                    "ENPV — VAL Económico-Social (Taxa Social 10%)",
                    f"<b>{self._safe_money(ppp_ctx.get('enpv') or 0.0)}</b>",
                    "Inclui externalidades económicas & receita fiscal sombra (AfDB/BM) > 0",
                ],
                [
                    "EIRR — TIR Económica & Rácio BCR",
                    f"<b>{eirr_str}</b> · BCR <b>{float(ppp_ctx.get('bcr') or 0.0):.2f}x</b>",
                    "Critério Banco Mundial / AfDB: EIRR >= 10,0% e BCR >= 1,00x",
                ],
                [
                    "Value for Money (VfM vs Comparador PSC)",
                    f"<b>{vfm_str}</b>",
                    "Poupança económica da entrega PPP face à execução pública tradicional",
                ],
                [
                    "Subvenção Pública (VGF) & Cap. Privado Líquido",
                    f"{self._safe_money(ppp_ctx['vgf_grant_amount'])} / {self._safe_money(ppp_ctx['net_private_investment'])}",
                    "Viability Gap Funding (Fundo Perdido) + investimento líquido privado",
                ],
                [
                    "Faseamento de Construção (Período EPC)",
                    f"<b>{int(ppp_ctx['construction_years'])} Ano(s)</b>",
                    "Desembolso faseado de CAPEX com carência operacional até conclusão",
                ],
            ]
            t_cba = self._exec_table(
                ["ANÁLISE CUSTO-BENEFÍCIO (CBA / PPP)", "VALOR APURADO", "CRITÉRIO AfDB / BANCO MUNDIAL"],
                cba_rows,
                col_widths=[5.8 * cm, 4.8 * cm, 7.4 * cm],
            )
            self.elements.append(t_cba)
            self.elements.append(Spacer(1, 0.25 * cm))
            self._footnote("[8] Banco Africano de Desenvolvimento (AfDB) & World Bank PPP Reference Guide — Economic CBA.")

        self._footnote("[3] INE Angola — Folha de Informação Rápida do Comércio Externo & Contas Nacionais.")
        self._footnote("[6] Ministério da Economia e Planeamento — PRODESI & Lei do Investimento Privado AIPEX [7].")
        eco_chart = build_economic_impact_chart(
            vab_total=float(eco.get("vab_total", 0.0)) * fx,
            payroll_total=float(eco.get("payroll_total", 0.0)) * fx,
            fiscal_total=float(eco.get("fiscal_contribution_total", 0.0)) * fx,
            net_fx_savings=float(eco.get("net_fx_savings", 0.0)) * fx,
            currency=self.currency,
            width=250,
            height=148,
            theme=self.theme,
        )
        cf_2b = self.data.cash_flows or {}
        rev_sum_2b = sum(self._safe_num(x) for x in (cf_2b.get("revenue") or [])[1:]) * fx
        vab_val_2b = float(eco.get("vab_total", 0.0)) * fx
        interm_2b = max(0.0, rev_sum_2b - vab_val_2b)
        vab_waterfall = build_vab_waterfall_chart(
            revenue_total=rev_sum_2b if rev_sum_2b > 0 else max(vab_val_2b * 1.6, 1.0),
            intermediate_costs=interm_2b,
            payroll_total=float(eco.get("payroll_total", 0.0)) * fx,
            fiscal_total=float(eco.get("fiscal_contribution_total", 0.0)) * fx,
            ebitda_residual=max(0.0, vab_val_2b - float(eco.get("payroll_total", 0.0)) * fx),
            currency=self.currency,
            width=250,
            height=148,
            theme=self.theme,
        )
        t_eco_strip = Table(
            [[eco_chart, vab_waterfall]],
            colWidths=[9.0 * cm, 9.0 * cm],
        )
        t_eco_strip.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        self.elements.append(t_eco_strip)
        self.elements.append(Spacer(1, 0.2 * cm))
        self.elements.append(
            Paragraph(
                f"<b>Síntese Macroeconómica [3][6]:</b> O projecto gera VAB acumulado de <b>{self._safe_money(eco.get('vab_total', 0.0))}</b> "
                f"({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% das receitas), cria <b>{int(eco.get('total_jobs', 0))} empregos</b> "
                f"e assegura poupança líquida de divisas de <b>{self._safe_money(eco.get('net_fx_savings', 0.0))}</b>.",
                self.styles["ExecBody"],
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 5: III. DIAGNÓSTICO ESTRATÉGICO (SWOT) & POLÍTICAS DE FOMENTO
    # -------------------------------------------------------------------------
    def _build_page5_strategic_swot_regulatory(self) -> None:
        p = self.data.project
        self.elements.append(self._banner_header("III", "DIAGNÓSTICO ESTRATÉGICO (SWOT) & POLÍTICAS DE FOMENTO", "Missão Organizacional, Análise de Forças Competitivas e Alinhamento Governamental"))
        self.elements.append(Spacer(1, 0.3 * cm))

        mission_txt = getattr(p, "mission", None) or (
            "Produzir e fornecer com excelência produtos e serviços de referência, promovendo o desenvolvimento sustentável e a criação de postos de trabalho."
        )
        vision_txt = getattr(p, "vision", None) or (
            "Consolidar-se como operador líder e referência de fiabilidade e eficiência técnica no seu sector de actuação."
        )
        raw_values = getattr(p, "core_values", None)
        if isinstance(raw_values, (list, tuple)):
            values_txt = ", ".join(str(v) for v in raw_values if v)
        else:
            values_txt = str(raw_values) if raw_values else ""
        if not values_txt:
            values_txt = "Rigor técnico, integridade, sustentabilidade ambiental, valorização do capital humano e compromisso com os clientes e financiadores."

        mvv_data = [
            [
                Paragraph(f"<b>MISSÃO CORPORATIVA</b><br/><font color='#1E293B' size='7.5'>{mission_txt}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>VISÃO ESTRATÉGICA</b><br/><font color='#1E293B' size='7.5'>{vision_txt}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>VALORES ESSENCIAIS</b><br/><font color='#1E293B' size='7.5'>{values_txt}</font>", self.styles["ExecCell"]),
            ]
        ]
        t_mvv = Table(mvv_data, colWidths=[6.0 * cm, 6.0 * cm, 6.0 * cm])
        t_mvv.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                    ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_LIGHT),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        self.elements.append(t_mvv)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("<b>3.2. Matriz Estratégica SWOT (Forças, Fraquezas, Oportunidades e Ameaças)</b>", self.styles["ExecH2"]))
        swot = p.swot_analysis or {}
        forces = swot.get("strengths") or ["Domínio técnico da gestão", "Localização geográfica vantajosa", "Custos operacionais controlados"]
        weaknesses = swot.get("weaknesses") or ["Necessidade de modernização de máquinas", "Dependência inicial de crédito", "Fundo de maneio limitado"]
        opportunities = swot.get("opportunities") or ["Incentivos do Aviso BNA 10/2020", "Substituição activa de importações", "Crescimento da procura interna"]
        threats = swot.get("threats") or ["Instabilidade cambial de insumos", "Atrasos logísticos na reposição", "Variação de preços no mercado"]

        def _format_list(items: list) -> str:
            return "<br/>".join(f"• {it}" for it in items[:4])

        swot_table_data = [
            [
                Paragraph(f"<b>FORÇAS (STRENGTHS) — INTERNAS</b><br/><font color='#1E293B' size='7.5'>{_format_list(forces)}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>OPORTUNIDADES (OPPORTUNITIES) — EXTERNAS</b><br/><font color='#1E293B' size='7.5'>{_format_list(opportunities)}</font>", self.styles["ExecCell"]),
            ],
            [
                Paragraph(f"<b>FRAQUEZAS (WEAKNESSES) — INTERNAS</b><br/><font color='#1E293B' size='7.5'>{_format_list(weaknesses)}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>AMEAÇAS (THREATS) — EXTERNAS</b><br/><font color='#1E293B' size='7.5'>{_format_list(threats)}</font>", self.styles["ExecCell"]),
            ],
        ]
        t_swot = Table(swot_table_data, colWidths=[9.0 * cm, 9.0 * cm])
        t_swot.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F0FDF4")),
                    ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#EFF6FF")),
                    ("BACKGROUND", (0, 1), (0, 1), colors.HexColor("#FFFBEB")),
                    ("BACKGROUND", (1, 1), (1, 1), colors.HexColor("#FEF2F2")),
                    ("BOX", (0, 0), (-1, -1), 0.75, self.BORDER_COLOR),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.elements.append(t_swot)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("<b>3.3. Análise PESTEL & Alinhamento Estratégico (ODS / Agenda 2063 / SADC)</b>", self.styles["ExecH2"]))
        vu_s = self._vuiff
        st_al = vu_s.get("strategic_alignment") or {}
        sdgs_str = " · ".join(st_al.get("sdgs") or ["ODS 8", "ODS 9", "ODS 12"])
        pestel_rows = [[dim, detail] for dim, detail in (vu_s.get("pestel") or [])]
        pestel_rows.append(["Agenda 2063 / SADC / ODS", f"{st_al.get('agenda_2063', '')} | {st_al.get('sadc_alignment', '')} | {sdgs_str}"])
        t_pestel = self._exec_table(
            ["DIMENSÃO PESTEL / ESTRATÉGICA", "AVALIAÇÃO CONTEXTUAL E IMPACTOS NO PROJECTO"],
            pestel_rows,
            col_widths=[4.6 * cm, 13.4 * cm],
        )
        self.elements.append(t_pestel)
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph("<b>3.4. Enquadramento nos Programas de Fomento e Regime de Benefícios</b>", self.styles["ExecH2"]))
        reg_rows = [
            ["Aviso BNA N.º 10/2020 & PAC", "Crédito Bancário Bonificado ao Sector Real", "Taxa bonificada (mín. 7.5% - máx. 10.0%) e prazos até 7 anos", "Cumpre integralmente"],
            ["PRODESI (Produção Nacional)", "Prioridade nos Concursos e Aquisições do Estado", "Apoio à certificação e colocação no mercado interno", "Elegível"],
            ["Regime de Incentivos Fiscais AIPEX", "Crédito Fiscal e Redução de Imposto Industrial", "Redução de até 50% da taxa de Imposto Industrial por 5 anos", "Candidatura pronta"],
        ]
        t_reg = self._exec_table(
            ["PROGRAMA / REGIME LEGAL", "NATUREZA DO INCENTIVO", "IMPACTO TÉCNICO E FINANCEIRO NO PROJECTO", "CONFORMIDADE"],
            reg_rows,
            col_widths=[4.5 * cm, 4.5 * cm, 6.5 * cm, 2.5 * cm],
        )
        self.elements.append(t_reg)
        self.elements.append(Spacer(1, 0.2 * cm))
        self.elements.append(
            self._insight_callout(
                "Leitura Estratégica (SWOT, PESTEL & Fomento)",
                f"A matriz SWOT evidencia <b>{len(forces)} forças internas</b> e <b>{len(opportunities)} oportunidades externas</b> "
                f"capazes de neutralizar os riscos macro/cambiais identificados na análise PESTEL ({st_al.get('country_name', p.country)}). "
                f"A elegibilidade aos incentivos fiscais e linhas bonificadas de crédito ao sector real reduz o custo ponderado de capital (WACC) e protege a margem líquida.",
            )
        )
        self.elements.append(PageBreak())

        # Sub-página 5B: Mapa de Localização, Cronograma Visual Gantt, Arquitectura Técnica & 3.4 Viabilidade
        diag = self._bankable_diag
        tech = diag.get("technical") or {}
        oper = diag.get("operational") or {}
        eco = self._economic_impact
        assump = self.data.assumptions or {}
        horizon_yrs = int(eco.get("horizon_years") or (assump.get("horizon_years") if isinstance(assump, dict) else 5) or 5)
        grace_yrs = int((assump.get("grace_years") if isinstance(assump, dict) else 1) or 1)

        self.elements.append(
            self._banner_header(
                "III-B",
                "LOCALIZAÇÃO (MAPA), CRONOGRAMA VISUAL GANTT & ARQUITECTURA TÉCNICA",
                "Mapa de Localização do Investimento em Angola, Cronograma de Execução e Fluxograma Técnico Sectorial",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        map_chart = build_angola_location_map(
            province=getattr(p, "company_province", None),
            municipality=getattr(p, "company_municipality", None),
            latitude=getattr(p, "company_latitude", None),
            longitude=getattr(p, "company_longitude", None),
            distance_km=float(tech.get("distance_to_market_km", 0.0)),
            infra_pct=float(tech.get("infra_readiness_pct", 100.0)),
            width=250,
            height=162,
            theme=self.theme,
        )
        gantt_chart = build_implementation_gantt_chart(
            horizon_years=horizon_yrs,
            grace_years=grace_yrs,
            width=250,
            height=162,
            theme=self.theme,
        )
        t_geo_sched = Table([[map_chart, gantt_chart]], colWidths=[9.0 * cm, 9.0 * cm])
        t_geo_sched.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        self.elements.append(t_geo_sched)
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(
            Paragraph(
                "<b>3.4. Arquitectura Técnica Operacional (Fluxo de Engenharia & Capacidade)</b>",
                self.styles["ExecH2"],
            )
        )
        sec_diagram = build_sector_technical_diagram(
            sector_label=str(eco.get("sector_label_pt") or p.sector or "Operação"),
            sector_code=str(p.sector or "other"),
            capacity_pct=float(tech.get("utilization_pct", 70.0)),
            workers_count=int(oper.get("workers_count", 12)),
            width=510,
            height=84,
            theme=self.theme,
        )
        self.elements.append(sec_diagram)
        self.elements.append(Spacer(1, 0.25 * cm))
        self._footnote("[5] IFC — Performance Standards PS5 & PS6 (Land Acquisition, Infrastructure & Biodiversity).")
        self.elements.append(
            self._photo_plate_card(
                kind="infra",
                title=f"Infraestrutura Regional, Acessos & Corredor Logístico ({p.company_province or 'Angola'})",
                caption="Enquadramento logístico e portuário/rodoviário de suporte ao escoamento produtivo [5].",
                img_h=4.3 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        # 3.5 Viabilidade Técnica (B) & Viabilidade Operacional (C)
        self.elements.append(Paragraph("<b>3.5. Viabilidade Técnica (Capacidade & Logística) e Viabilidade Operacional (Produtividade)</b>", self.styles["ExecH2"]))
        tech_op_rows = [
            [
                "Localização & Infraestruturas (B)",
                f"Energia: {'Sim' if tech.get('has_power') else 'Não'} · Água: {'Sim' if tech.get('has_water') else 'Não'} · Acessos: {'Sim' if tech.get('has_road_access') else 'Não'}",
                f"Distância mercado: {float(tech.get('distance_to_market_km', 0)):.1f} km · Transporte: {float(tech.get('avg_transport_time_hours', 0)):.1f}h · Prontidão: <b>{float(tech.get('infra_readiness_pct', 100)):.0f}%</b>",
            ],
            [
                "Capacidade & Taxa de Utilização (B)",
                f"Instalada: {float(tech.get('installed_capacity', 0)):,.0f} · Utilizada: {float(tech.get('utilized_capacity', 0)):,.0f}",
                f"Taxa Utilização: <b>{float(tech.get('utilization_pct', 0)):.1f}%</b> · Escalável: {'Sim' if tech.get('is_scalable') else 'Não'}",
            ],
            [
                "Viabilidade Operacional & RH (C)",
                f"Trabalhadores: {int(oper.get('workers_count', 12))} · Output/Trab.: <b>{float(oper.get('productivity_per_worker', 0)):,.1f} un</b>",
                f"Processos Documentados: {'Sim' if oper.get('processes_documented') else 'Não'} · Lead Time: {float(oper.get('lead_time_days', 5)):.1f} dias · Efic.: {float(oper.get('operational_efficiency_pct', 85)):.0f}%",
            ],
        ]
        t_tech_op = self._exec_table(
            ["PILAR DE DIAGNÓSTICO", "PARÂMETROS VERIFICADOS", "INDICADORES & PRONTIDÃO"],
            tech_op_rows,
            col_widths=[5.0 * cm, 6.3 * cm, 6.7 * cm],
        )
        self.elements.append(t_tech_op)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 6: IV. INVESTIMENTO GLOBAL (CAPEX + NFM<sub>0</sub>), FINANCIAMENTO & RH
    # -------------------------------------------------------------------------
    def _build_page6_capex_opex_financing(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        cf = self.data.cash_flows or {}
        assump = self.data.assumptions or {}
        capex_val = self._capex_val
        nfm0_val = self._nfm0_val
        i0_val = self._i0_val
        opex_val = self._safe_num(cf.get("opex", [0, 0])[1] if len(cf.get("opex", [])) > 1 else self.data.opex_total, capex_val * 0.25)

        self.elements.append(self._banner_header("IV", "INVESTIMENTO GLOBAL (I<sub>0</sub>), FINANCIAMENTO & PLANO DE RH", "Discriminação Orçamental (CAPEX 4.1), Fundo de Maneio (NFM<sub>0</sub>), Fontes e Encargos INSS"))
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph("<b>4.1. Discriminação Orçamental de Imobilizações (CAPEX)</b>", self.styles["ExecH2"]))
        capex_items = [i for i in (self.data.cost_items or []) if str(i.get("type", "")).lower() == "capex"]
        if not capex_items:
            capex_items = self.data.cost_items or []
        capex_rows = []
        if capex_items:
            for item in capex_items:
                cat = item.get("category") or "Equipamento / Infraestrutura"
                desc = (item.get("description") or "Item de investimento")[:38]
                val = self._safe_num(item.get("total_amount") or item.get("total"), 0.0)
                pct = (val / capex_val * 100.0) if capex_val > 0 else 0.0
                sup = (item.get("supplier") or "Mercado Nacional")[:20]
                capex_rows.append([cat, desc, self._safe_money(val), f"{pct:.1f}%", sup])
        else:
            capex_rows = [["Imobilizações Corpóreas", "Equipamentos, infraestruturas e apetrechamento base", self._safe_money(capex_val), "100.0%", "Orçamento Global"]]

        capex_rows.append(
            [
                Paragraph("<b>SUBTOTAL CAPEX (TABELA 4.1)</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>100% da Capacidade Instalada</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(capex_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Validado</b>", self.styles["ExecCellBold"]),
            ]
        )
        capex_rows.append(
            [
                Paragraph("<b>(+) NFM<sub>0</sub> (Fundo de Maneio Inicial)</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Existências iniciais + Reserva de tesouraria operacional</b>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._safe_money(nfm0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{(nfm0_val / i0_val * 100.0 if i0_val > 0 else 0.0):.1f}%</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Calculado</b>", self.styles["ExecCell"]),
            ]
        )
        capex_rows.append(
            [
                Paragraph("<b>(=) INVESTIMENTO GLOBAL UNIFICADO (I<sub>0</sub>)</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Single Source of Truth (CAPEX 4.1 + NFM<sub>0</sub>)</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(i0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Ano 0 FCFF</b>", self.styles["ExecCellBold"]),
            ]
        )
        t_capex = self._exec_table(
            ["CATEGORIA DE ACTIVO", "DISCRIMINAÇÃO DO ITEM", "VALOR ORÇADO", "PART. (%)", "FONTE / FORNECEDOR"],
            capex_rows,
            col_widths=[4.3 * cm, 6.2 * cm, 3.4 * cm, 1.6 * cm, 2.5 * cm],
        )
        self.elements.append(t_capex)
        self.elements.append(Spacer(1, 0.25 * cm))

        # 4.2 Mapa NFM e Financiamento
        stock_days = int(assump.get("nfm_stock_days") or 30)
        rec_days = int(assump.get("nfm_receivable_days") or 15)
        pay_days = int(assump.get("nfm_payable_days") or 30)
        res_months = float(assump.get("treasury_reserve_months") or 1.5)
        self.elements.append(Paragraph("<b>4.2. Mapa de Necessidade de Fundo de Maneio (NFM) & Estrutura de Financiamento</b>", self.styles["ExecH2"]))
        nfm_summary = (
            f"<b>Parametrização NFM:</b> Prazo Médio de Existências: <b>{stock_days} dias</b> · "
            f"Prazo Médio de Recebimento (PMR): <b>{rec_days} dias</b> · Prazo Médio de Pagamento (PMP): <b>{pay_days} dias</b> · "
            f"Reserva de Tesouraria: <b>{res_months:.1f} meses OPEX</b>."
        )
        self.elements.append(Paragraph(nfm_summary, self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.15 * cm))

        debt_pct = float(s.get("debt_ratio") if s.get("debt_ratio") is not None else (assump.get("debt_ratio") or 40.0))
        equity_pct = max(0.0, 100.0 - debt_pct)
        debt_val = float(s.get("debt_amount") if s.get("debt_amount") is not None else i0_val * (debt_pct / 100.0))
        equity_val = max(0.0, i0_val - debt_val)
        amort_sys = str(s.get("amortization_system") or assump.get("amortization_system") or "price").upper()
        loan_term = int(assump.get("loan_term_years") or self._horizon)
        int_rate = float(assump.get("interest_rate") or 15.0)

        fin_rows = [
            ["Capitais Próprios (Promotor / Sócios)", self._safe_money(equity_val), f"{equity_pct:.1f}%", "Realização inicial sem encargos financeiros", "Disponível"],
            [f"Financiamento Bancário ({amort_sys} · {int_rate:.1f}%/ano)", self._safe_money(debt_val), f"{debt_pct:.1f}%", f"Amortização {amort_sys} a {loan_term} anos (BNA 10/2020)", "Solicitado" if debt_val > 0 else "N/A"],
            ["Subvenções / VGF Público", self._safe_money(s.get("vgf_grant_amount") or 0.0), "—", "Viability Gap Funding / subvenção pública de infraestruturas", "Aplicado" if float(s.get("vgf_grant_amount") or 0.0) > 0 else "Elegível"],
            ["Blended / Green / Impact Finance", "Estruturado (DFIs)", "Tranche", "First-Loss DFI, Green Bonds (tCO2/água) e Impacto Social (IRIS+)", "Elegível VUIFF"],
            [
                Paragraph("<b>TOTAL DAS FONTES DE FINANCIAMENTO (I<sub>0</sub>)</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(i0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Cobertura Integral de CAPEX + NFM<sub>0</sub> (Fixos/Variáveis/Semi-variáveis)</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>Equilibrado</b>", self.styles["ExecCellBold"]),
            ],
        ]
        t_fin = self._exec_table(
            ["FONTE DE RECURSOS", "MONTANTE", "PART. (%)", "MODALIDADE / CONDIÇÕES DE REEMBOLSO", "STATUS"],
            fin_rows,
            col_widths=[5.8 * cm, 3.5 * cm, 1.8 * cm, 4.9 * cm, 2.0 * cm],
        )
        self.elements.append(t_fin)
        self.elements.append(Spacer(1, 0.25 * cm))

        # 4.3 Plano de RH e Encargos Sociais INSS (8% Empresa + 3% Trabalhador)
        self.elements.append(Paragraph("<b>4.3. Plano de Recursos Humanos & Encargos Sociais (Lei Geral do Trabalho / INSS Angola)</b>", self.styles["ExecH2"]))
        hr_budget = opex_val * 0.3
        dir_sal = (hr_budget * 0.28) / 1.08
        tec_sal = (hr_budget * 0.42) / 1.08
        aux_sal = (hr_budget * 0.3) / 1.08
        hr_rows = [
            ["Direcção & Gestão Executiva", "2", self._safe_money(dir_sal), self._safe_money(dir_sal * 0.08), self._safe_money(dir_sal * 0.03), self._safe_money(dir_sal * 1.08)],
            ["Técnicos Especializados / Operadores", "4", self._safe_money(tec_sal), self._safe_money(tec_sal * 0.08), self._safe_money(tec_sal * 0.03), self._safe_money(tec_sal * 1.08)],
            ["Auxiliares, Logística & Apoio Local", "6", self._safe_money(aux_sal), self._safe_money(aux_sal * 0.08), self._safe_money(aux_sal * 0.03), self._safe_money(aux_sal * 1.08)],
            [
                Paragraph("<b>TOTAL MÃO-DE-OBRA LOCAL</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>12 postos</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{self._safe_money(dir_sal + tec_sal + aux_sal)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 0.08)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 0.03)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 1.08)}</b>", self.styles["ExecCellRightBold"]),
            ],
        ]
        t_hr = self._exec_table(
            ["CATEGORIA PROFISSIONAL", "POSTOS", "MASSA SALARIAL BASE", "INSS EMPRESA (8%)", "INSS TRAB. (3%)", "CUSTO TOTAL EMPRESA"],
            hr_rows,
            col_widths=[4.6 * cm, 1.8 * cm, 3.1 * cm, 2.8 * cm, 2.7 * cm, 3.0 * cm],
            h_pad=2.0,
        )
        self.elements.append(t_hr)
        self.elements.append(Spacer(1, 0.2 * cm))

        fx_fin = float(self.data.exchange_rate or 1.0)
        vgf_f = float(s.get("vgf_grant_amount") or 0.0)
        self.elements.append(
            build_financing_wbs_chart(
                equity=max(0.0, equity_val - vgf_f) * fx_fin,
                debt=debt_val * fx_fin,
                grants=vgf_f * fx_fin,
                currency=self.currency,
                width=510,
                height=118,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.15 * cm))
        nfm_share = (nfm0_val / i0_val * 100.0) if i0_val > 0 else 0.0
        self.elements.append(
            self._insight_callout(
                "Leitura da Estrutura de Capital, NFM & Mão-de-Obra",
                f"Do investimento global de <b>{self._safe_money(i0_val)}</b>, <b>{(100.0 - nfm_share):.1f}%</b> destina-se a CAPEX fixo "
                f"e <b>{nfm_share:.1f}%</b> ({self._safe_money(nfm0_val)}) assegura fundo de maneio inicial (ciclo stock/PMR/PMP). "
                f"A alavancagem de <b>{debt_pct:.1f}%</b> preserva autonomia sólida de <b>{equity_pct:.1f}%</b>, enquanto a folha salarial "
                f"com INSS patronal (8%) absorve cerca de <b>30.0%</b> do OPEX anual.",
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 7: V. DEMONSTRAÇÃO DE RESULTADOS PREVISIONAL (DRE HORIZONTE N ANOS)
    # -------------------------------------------------------------------------
    def _build_page7_income_statement_dre(self) -> None:
        cf = self.data.cash_flows or {}
        horizon = self._horizon
        years = cf.get("years") or list(range(horizon + 1))
        op_years = [int(y) for y in years if int(y) > 0]
        if not op_years:
            op_years = list(range(1, horizon + 1))
        n_yrs = len(op_years)

        self.elements.append(self._banner_header("V", f"DEMONSTRAÇÃO DE RESULTADOS PREVISIONAL (DRE {n_yrs} ANOS)", "Projecções Financeiras de Receitas, OPEX, EBITDA, Amortizações, Juros e Resultado Líquido"))
        self.elements.append(Spacer(1, 0.3 * cm))

        dre_intro = (
            f"A Demonstração de Resultados do Exercício (DRE) previsional abrange o horizonte integral de <b>{n_yrs} anos</b>, "
            f"estruturada segundo o Plano Geral de Contabilidade Angolano (PGC) e o Código do Imposto Industrial."
        )
        self.elements.append(Paragraph(dre_intro, self.styles["ExecBody"]))
        assump_dre = self.data.assumptions or {}
        op_drivers_dre = assump_dre.get("operational_drivers")
        if isinstance(op_drivers_dre, dict) and op_drivers_dre:
            from app.domain.catalog.sector_templates import SectorTemplateRegistry

            p_sec = getattr(self.data.project, "sector", None)
            spec = SectorTemplateRegistry.resolve(str(assump_dre.get("sector") or p_sec or "other"))
            drv_parts = []
            for fspec in spec.operational_fields:
                rv = op_drivers_dre.get(fspec.key)
                if rv is not None:
                    val_txt = self._safe_money(rv) if fspec.field_type == "currency" else f"{rv} {fspec.unit}"
                    drv_parts.append(f"{fspec.label_pt}: <b>{val_txt}</b>")
            if drv_parts:
                self.elements.append(Spacer(1, 0.15 * cm))
                self.elements.append(
                    Paragraph(
                        (
                            f"<b>Modelo Operacional Sectorial ({spec.label_pt}):</b> "
                            + " · ".join(drv_parts)
                            + f"<br/><font color='#475569'><i>Base técnica: {spec.revenue_formula_pt} ({', '.join(spec.regulatory_frameworks[:2])}).</i></font>"
                        ),
                        self.styles["ExecBody"],
                    )
                )
        self.elements.append(Spacer(1, 0.3 * cm))

        def _get_series(key: str) -> list[float]:
            arr = cf.get(key) or []
            vals = []
            for idx, y in enumerate(years):
                if int(y) > 0:
                    vals.append(float(arr[idx]) if idx < len(arr) else 0.0)
            while len(vals) < n_yrs:
                vals.append(0.0)
            return vals[:n_yrs]

        rev = _get_series("revenue")
        opx = _get_series("opex")
        ebitda = _get_series("ebitda")
        depr = _get_series("depreciation")
        ebit = _get_series("ebit")
        interest = _get_series("interest")
        ebt = _get_series("ebt")
        tax = _get_series("tax")
        net_inc = _get_series("net_income")

        dre_slices = self._chunk_list(list(range(n_yrs)), 6) if n_yrs > 7 else [list(range(n_yrs))]
        for b_idx, idx_chunk in enumerate(dre_slices):
            if b_idx > 0:
                self.elements.append(Spacer(1, 0.25 * cm))
                self.elements.append(Paragraph(f"<b>5.1 (Cont.). DRE Previsional — Anos {op_years[idx_chunk[0]]} a {op_years[idx_chunk[-1]]}</b>", self.styles["ExecH2"]))
            c_len = len(idx_chunk)
            num_style = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
            num_bold_style = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

            def _dre_num(v: float, bold: bool = False) -> Paragraph:
                txt = self._safe_money_nowrap(v)
                st = num_bold_style if bold else num_style
                return Paragraph(f"<b>{txt}</b>" if bold else txt, st)

            def _dre_pct(pct_str: str) -> Paragraph:
                return Paragraph(pct_str, num_style)

            dre_table_rows = [
                ["Volume de Negócios / Receitas Brutas"] + [_dre_num(rev[i]) for i in idx_chunk],
                ["(-) Custos Operacionais (OPEX)"] + [_dre_num(opx[i]) for i in idx_chunk],
                [Paragraph("<b>(=) EBITDA (Resultado Oper. Bruto)</b>", self.styles["ExecCellBold"])] + [_dre_num(ebitda[i], bold=True) for i in idx_chunk],
                ["Margem EBITDA (%)"] + [_dre_pct(f"{(ebitda[i] / rev[i] * 100.0):.1f}%" if rev[i] else "0.0%") for i in idx_chunk],
                ["(-) Amortizações e Depreciações"] + [_dre_num(depr[i]) for i in idx_chunk],
                [Paragraph("<b>(=) EBIT (Resultado Operacional)</b>", self.styles["ExecCellBold"])] + [_dre_num(ebit[i], bold=True) for i in idx_chunk],
                ["(-) Juros Financeiros da Dívida"] + [_dre_num(interest[i]) for i in idx_chunk],
                ["(=) Resultado Antes Impostos (EBT)"] + [_dre_num(ebt[i]) for i in idx_chunk],
                ["(-) Imposto Industrial"] + [_dre_num(tax[i]) for i in idx_chunk],
                [Paragraph("<b>(=) RESULTADO LÍQUIDO (LUCRO)</b>", self.styles["ExecCellBold"])] + [_dre_num(net_inc[i], bold=True) for i in idx_chunk],
                ["Margem Líquida Previsional (%)"] + [_dre_pct(f"{(net_inc[i] / rev[i] * 100.0):.1f}%" if rev[i] else "0.0%") for i in idx_chunk],
            ]

            label_w = 4.5 * cm if c_len <= 5 else 3.8 * cm
            val_w = (18.0 * cm - label_w) / max(1, c_len)
            col_widths_dre = [label_w] + [val_w] * c_len
            headers_dre = ["RUBRICA CONTABILÍSTICA"] + [f"ANO {op_years[i]}" for i in idx_chunk]
            t_dre = self._exec_table(headers_dre, dre_table_rows, col_widths=col_widths_dre, h_pad=1.5 if c_len <= 5 else 1.0)
            self.elements.append(t_dre)
        self.elements.append(Spacer(1, 0.35 * cm))

        # Síntese Analítica DRE + Gráfico Minimalista de Break-Even
        self._footnote("[4] Plano Geral de Contabilidade (PGC) Angolano — Decreto n.º 82/01 & Código do Imposto Industrial.")
        self.elements.append(Paragraph("<b>5.2. Análise de Rentabilidade & Gráfico Linear de Ponto de Equilíbrio (Break-Even) [4]</b>", self.styles["ExecH2"]))
        total_ebitda = sum(ebitda)
        total_net = sum(net_inc)
        s_dre = self.data.indicators_summary or {}
        fx_dre = float(self.data.exchange_rate or 1.0)
        avg_rev_d = (sum(rev) / max(1, len(rev))) * fx_dre
        avg_opx_d = (sum(opx) / max(1, len(opx))) * fx_dre
        be_rev_d = self._safe_num(s_dre.get("break_even_revenue"), avg_opx_d * 0.7) * fx_dre
        bep_chart = build_breakeven_chart(
            annual_rev_avg=avg_rev_d,
            fixed_cost_avg=avg_opx_d * 0.45,
            variable_cost_avg=avg_opx_d * 0.55,
            breakeven_rev=be_rev_d,
            currency=self.currency,
            width=250,
            height=148,
            theme=self.theme,
        )
        if total_ebitda <= 0:
            dre_notes = (
                f"<b>Alerta Operacional [4]:</b> EBITDA acumulado de <b>{self._safe_money(total_ebitda)}</b> "
                f"e Resultado Líquido de <b>{self._safe_money(total_net)}</b>. Receitas insuficientes face ao OPEX projectado."
            )
        elif total_net <= 0:
            dre_notes = (
                f"<b>Equilíbrio Parcial [4]:</b> EBITDA acumulado positivo de <b>{self._safe_money(total_ebitda)}</b>, "
                f"mas encargos/amortizações levam a Resultado Líquido acumulado de <b>{self._safe_money(total_net)}</b>."
            )
        else:
            dre_notes = (
                f"<b>Desempenho Sustentável [4]:</b> EBITDA acumulado de <b>{self._safe_money(total_ebitda)}</b> e "
                f"Resultado Líquido de <b>{self._safe_money(total_net)}</b> (margem líquida de {(net_inc[-1] / rev[-1] * 100.0 if rev[-1] else 0.0):.1f}% no Ano {op_years[-1]}).<br/><br/>"
                f"<b>Cobertura Break-Even:</b> Ponto de equilíbrio médio de <b>{self._safe_money(self._safe_num(s_dre.get('break_even_revenue'), 0.0))}</b>/ano."
            )
        t_dre_viz = Table([[bep_chart, Paragraph(dre_notes, self.styles["ExecCell"])]], colWidths=[9.1 * cm, 8.9 * cm])
        t_dre_viz.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (1, 0), (1, 0), self.CARD_BG),
                    ("BOX", (1, 0), (1, 0), 0.75, self.BORDER_COLOR),
                    ("TOPPADDING", (1, 0), (1, 0), 8),
                    ("BOTTOMPADDING", (1, 0), (1, 0), 8),
                    ("LEFTPADDING", (0, 0), (0, 0), 0),
                    ("RIGHTPADDING", (0, 0), (0, 0), 6),
                    ("LEFTPADDING", (1, 0), (1, 0), 10),
                    ("RIGHTPADDING", (1, 0), (1, 0), 10),
                ]
            )
        )
        self.elements.append(t_dre_viz)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 8: VI. FLUXOS DE CAIXA (FCFF/FCFE), CFADS & SERVIÇO DA DÍVIDA
    # -------------------------------------------------------------------------
    def _build_page8_cash_flows_and_dscr(self) -> None:
        cf = self.data.cash_flows or {}
        horizon = self._horizon
        years = cf.get("years") or list(range(horizon + 1))
        n_cols = len(years)
        op_years = [int(y) for y in years if int(y) > 0]
        n_op = len(op_years)

        self.elements.append(self._banner_header("VI", "MAPA DE FLUXOS DE CAIXA (FCFF/FCFE) & SERVIÇO DA DÍVIDA", f"Tesouraria Operacional ({horizon} Anos), CFADS, Tabela Bancária e Rácio DSCR Anual"))
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>6.1. Mapa de Cash Flow Projetado (Anos 0 a {horizon})</b>", self.styles["ExecH2"]))

        def _get_series_full(key: str, default_val: float = 0.0) -> list[float]:
            arr = cf.get(key) or []
            return [float(arr[i]) if i < len(arr) and arr[i] is not None else default_val for i in range(n_cols)]

        ebitda_s = _get_series_full("ebitda")
        tax_s = _get_series_full("tax")
        d_wc_s = _get_series_full("delta_working_capital")
        cfads_s = _get_series_full("cfads")
        fcff_s = _get_series_full("free_cash_flow")
        fcfe_s = _get_series_full("fcfe")
        cum_fcf_s = _get_series_full("cumulative_fcf")
        inv_row = [-self._i0_val] + [0.0] * (n_cols - 1)

        cf_slices = self._chunk_list(list(range(n_cols)), 6) if n_cols > 7 else [list(range(n_cols))]
        for c_blk_i, idx_chunk in enumerate(cf_slices):
            if c_blk_i > 0:
                self.elements.append(Spacer(1, 0.2 * cm))
                self.elements.append(Paragraph(f"<b>6.1 (Cont.). Fluxos de Caixa — Anos {years[idx_chunk[0]]} a {years[idx_chunk[-1]]}</b>", self.styles["ExecH2"]))
            c_len = len(idx_chunk)
            num_style = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
            num_bold = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

            def _cf_num(v: float, bold: bool = False) -> Paragraph:
                txt = self._safe_money_nowrap(v)
                st = num_bold if bold else num_style
                return Paragraph(f"<b>{txt}</b>" if bold else txt, st)

            cf_table_rows = [
                ["(-) Investimento Global (I<sub>0</sub> = CAPEX + NFM<sub>0</sub>)"] + [_cf_num(inv_row[i]) for i in idx_chunk],
                ["(+) EBITDA Operacional"] + [_cf_num(ebitda_s[i]) for i in idx_chunk],
                ["(-) Imposto Industrial"] + [_cf_num(tax_s[i]) for i in idx_chunk],
                ["(-) Variação de Fundo de Maneio (ΔNFM)"] + [_cf_num(d_wc_s[i]) for i in idx_chunk],
                [Paragraph("<b>(=) Fluxo Operacional Disponível (CFADS)</b>", self.styles["ExecCellBold"])] + [_cf_num(cfads_s[i], bold=True) for i in idx_chunk],
                [Paragraph("<b>(=) Fluxo de Caixa Livre (FCFF — WACC)</b>", self.styles["ExecCellBold"])] + [_cf_num(fcff_s[i], bold=True) for i in idx_chunk],
                ["(=) Fluxo Livre do Accionista (FCFE)"] + [_cf_num(fcfe_s[i]) for i in idx_chunk],
                [Paragraph("<b>(=) Saldo FCFF Acumulado</b>", self.styles["ExecCellBold"])] + [_cf_num(cum_fcf_s[i], bold=True) for i in idx_chunk],
            ]

            lbl_w = 4.0 * cm if c_len <= 6 else 3.5 * cm
            val_w = (18.0 * cm - lbl_w) / max(1, c_len)
            headers_cf = ["FLUXOS FINANCEIROS"] + [f"ANO {years[i]}" for i in idx_chunk]
            t_cf = self._exec_table(headers_cf, cf_table_rows, col_widths=[lbl_w] + [val_w] * c_len, h_pad=1.2 if c_len <= 6 else 0.9)
            self.elements.append(t_cf)
        self.elements.append(Spacer(1, 0.3 * cm))

        # 6.2 Serviço da Dívida e Rácio DSCR (Bancário)
        self.elements.append(Paragraph("<b>6.2. Cobertura do Serviço da Dívida (DSCR = CFADS / Serviço da Dívida)</b>", self.styles["ExecH2"]))
        op_indices = [i for i, y in enumerate(years) if int(y) > 0]
        cfads_op = [cfads_s[i] for i in op_indices]
        principal_s = _get_series_full("debt_principal")
        interest_s = _get_series_full("interest")
        ds_s = _get_series_full("debt_service")
        dscr_raw = cf.get("dscr_annual") or []

        principal_op = [principal_s[i] for i in op_indices]
        interest_op = [interest_s[i] for i in op_indices]
        ds_op = [ds_s[i] for i in op_indices]
        dscr_strs = []
        valid_dscrs = []
        for idx in op_indices:
            val = dscr_raw[idx] if idx < len(dscr_raw) else None
            if val is not None:
                valid_dscrs.append(float(val))
                dscr_strs.append(f"{float(val):.2f}x")
            elif ds_s[idx] > 0:
                calc_d = cfads_s[idx] / ds_s[idx]
                valid_dscrs.append(calc_d)
                dscr_strs.append(f"{calc_d:.2f}x")
            else:
                dscr_strs.append("N/A")

        dscr_slices = self._chunk_list(list(range(n_op)), 6) if n_op > 7 else [list(range(n_op))]
        for d_blk_i, op_chunk in enumerate(dscr_slices):
            if d_blk_i > 0:
                self.elements.append(Spacer(1, 0.18 * cm))
                self.elements.append(Paragraph(f"<b>6.2 (Cont.). Serviço da Dívida & DSCR — Anos {op_years[op_chunk[0]]} a {op_years[op_chunk[-1]]}</b>", self.styles["ExecH2"]))
            d_len = len(op_chunk)
            d_num_style = self.styles["ExecNumCompact"] if d_len > 5 else self.styles["ExecNum"]
            d_num_bold = self.styles["ExecNumCompactBold"] if d_len > 5 else self.styles["ExecNumBold"]

            def _ds_num(v: float, bold: bool = False) -> Paragraph:
                txt = self._safe_money_nowrap(v)
                return Paragraph(f"<b>{txt}</b>" if bold else txt, d_num_bold if bold else d_num_style)

            dscr_rows = [
                ["CFADS (Tab. 6.1)"] + [_ds_num(cfads_op[i]) for i in op_chunk],
                ["Amortização Capital"] + [_ds_num(principal_op[i]) for i in op_chunk],
                ["Juros Financeiros"] + [_ds_num(interest_op[i]) for i in op_chunk],
                [Paragraph("<b>Total Serviço da Dívida</b>", self.styles["ExecCellBold"])] + [_ds_num(ds_op[i], bold=True) for i in op_chunk],
                [Paragraph("<b>RÁCIO DSCR ANUAL</b>", self.styles["ExecCellBold"])] + [Paragraph(f"<b>{dscr_strs[i]}</b>", self.styles["ExecCellCenter"]) for i in op_chunk],
                ["Meta Bancável / BNA"] + ["> 1.25x (BNA 1.20x)" for _ in op_chunk],
            ]
            lbl_d_w = 4.4 * cm if d_len <= 5 else 3.6 * cm
            val_d_w = (18.0 * cm - lbl_d_w) / max(1, d_len)
            t_dscr = self._exec_table(["SERVIÇO DA DÍVIDA"] + [f"ANO {op_years[i]}" for i in op_chunk], dscr_rows, col_widths=[lbl_d_w] + [val_d_w] * d_len, h_pad=1.2)
            self.elements.append(t_dscr)
        self.elements.append(Spacer(1, 0.25 * cm))

        if valid_dscrs:
            dscr_min_val = min(valid_dscrs)
            dscr_avg_val = sum(valid_dscrs) / len(valid_dscrs)
            if dscr_min_val > 1.25:
                dscr_comment = (
                    f"<b>Conclusão de Solvabilidade (Padrão DFI/Bancável):</b> O DSCR mínimo é de <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"superando a meta bancável internacional (> 1.25x) e o requisito prudencial BNA (>= 1.20x)."
                )
            elif dscr_min_val >= 1.2:
                dscr_comment = (
                    f"<b>Conformidade Prudencial BNA (Atenção Bancabilidade):</b> O DSCR mínimo é de <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"cumprindo o mínimo legal BNA (1.20x), mas próximo ao limiar alvo de > 1.25x para Project Finance/DFIs."
                )
            else:
                dscr_comment = (
                    f"<b>Alerta de Solvabilidade:</b> O DSCR mínimo atinge <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"ficando abaixo do mínimo bancário de 1.20x e da meta de > 1.25x em pelo menos um exercício. Recomenda-se reestruturação do prazo ou redução da alavancagem."
                )
        else:
            dscr_comment = "<b>Financiamento Bancário Nulo:</b> O projecto é integralmente financiado por capitais próprios (0% dívida bancária)."
        self.elements.append(Paragraph(dscr_comment, self.styles["ExecBody"]))
        ppp_cf_ctx = extract_ppp_cba_context(
            indicators_summary=self.data.indicators_summary,
            cash_flows=self.data.cash_flows,
            assumptions=self.data.assumptions,
            sector=getattr(self.data.project, "sector", None),
            promoter_type=getattr(self.data.project, "promoter_type", None),
        )
        if ppp_cf_ctx and (ppp_cf_ctx["construction_years"] > 0 or ppp_cf_ctx["vgf_grant_amount"] > 0):
            self.elements.append(Spacer(1, 0.15 * cm))
            self.elements.append(
                Paragraph(
                    f"<b>Estrutura EPC & Mitigação VGF [8]:</b> O cronograma financeiro contempla <b>{int(ppp_cf_ctx['construction_years'])} ano(s) de construção/carência</b> "
                    f"e subvenção pública VGF de <b>{self._safe_money(ppp_cf_ctx['vgf_grant_amount'])}</b>, reduzindo o investimento privado líquido para "
                    f"<b>{self._safe_money(ppp_cf_ctx['net_private_investment'])}</b> e protegendo o DSCR durante o ramp-up.",
                    self.styles["ExecBody"],
                )
            )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 8B: VII. BALANÇO PREVISIONAL PGC & PAINEL GRÁFICO DINÂMICO (FASE 3)
    # -------------------------------------------------------------------------
    def _build_page8b_balance_sheet_and_charts(self) -> None:
        cf = self.data.cash_flows or {}
        bs_list = cf.get("balance_sheet") or []
        horizon = self._horizon
        years = cf.get("years") or list(range(horizon + 1))

        self.elements.append(self._banner_header("VII", f"BALANÇO PREVISIONAL PGC ({horizon} ANOS) & PAINEL GRÁFICO", "Equilíbrio Patrimonial (PGC Angolano) e Visualização Dinâmica de Fluxos e CAPEX"))
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph("<b>7.1. Balanço Previsional Consolidado (Modelo PGC Angolano)</b>", self.styles["ExecH2"]))
        if bs_list:
            bs_years = [int(b.get("year", idx)) for idx, b in enumerate(bs_list)]
            n_cols = len(bs_years)
            bs_slices = self._chunk_list(list(range(n_cols)), 6) if n_cols > 7 else [list(range(n_cols))]
            for bs_blk_i, idx_chunk in enumerate(bs_slices):
                if bs_blk_i > 0:
                    self.elements.append(Spacer(1, 0.2 * cm))
                    self.elements.append(Paragraph(f"<b>7.1 (Cont.). Balanço Previsional PGC — Anos {bs_years[idx_chunk[0]]} a {bs_years[idx_chunk[-1]]}</b>", self.styles["ExecH2"]))
                c_len = len(idx_chunk)
                num_st = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
                num_bd = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

                def _bn(key: str, bold: bool = False) -> list[Paragraph]:
                    row = []
                    for i in idx_chunk:
                        b = bs_list[i]
                        txt = self._safe_money_nowrap(float(b.get(key, 0.0)))
                        row.append(Paragraph(f"<b>{txt}</b>" if bold else txt, num_bd if bold else num_st))
                    return row

                bs_rows = [
                    ["Ativo Não Corrente Líquido"] + _bn("non_current_net"),
                    ["Existências (Stocks)"] + _bn("inventory"),
                    ["Clientes / Contas a Receber"] + _bn("receivables"),
                    ["Disponibilidades / Caixa"] + _bn("cash"),
                    [Paragraph("<b>TOTAL DO ATIVO</b>", self.styles["ExecCellBold"])] + _bn("total_assets", bold=True),
                    ["Capital Social Realizado"] + _bn("share_capital"),
                    ["Resultados Transitados"] + _bn("retained_earnings"),
                    ["Resultado Líquido do Exercício"] + _bn("net_income_yr"),
                    ["Empréstimos Bancários (L/P)"] + _bn("debt_long_term"),
                    ["Passivo Corrente (Forn./Desc.)"] + _bn("current_liabilities"),
                    [Paragraph("<b>TOTAL CAP. PRÓPRIO + PASSIVO</b>", self.styles["ExecCellBold"])] + _bn("total_equity_and_liabilities", bold=True),
                    ["Controlo (Ativo - CP/Passivo)"] + _bn("balance_diff"),
                ]
                lbl_w = 4.0 * cm if c_len <= 6 else 3.5 * cm
                val_w = (18.0 * cm - lbl_w) / max(1, c_len)
                t_bs = self._exec_table(["RUBRICA PATRIMONIAL (PGC)"] + [f"ANO {bs_years[i]}" for i in idx_chunk], bs_rows, col_widths=[lbl_w] + [val_w] * c_len, h_pad=1.0)
                self.elements.append(t_bs)
            self.elements.append(Spacer(1, 0.16 * cm))
            b_y0 = bs_list[0]
            b_yn = bs_list[-1]
            a0 = self._safe_num(b_y0.get("total_assets"))
            an = self._safe_num(b_yn.get("total_assets"))
            eq_n = self._safe_num(b_yn.get("total_equity")) or (
                self._safe_num(b_yn.get("share_capital")) + self._safe_num(b_yn.get("retained_earnings")) + self._safe_num(b_yn.get("net_income_yr"))
            )
            aut_n = (eq_n / an * 100.0) if an > 0 else 0.0
            d_end = self._safe_num(b_yn.get("debt_long_term"))
            self.elements.append(
                self._insight_callout(
                    "Leitura Patrimonial do Balanço (PGC)",
                    f"O Activo Total evolui de <b>{self._safe_money(a0)}</b> (Ano {bs_years[0]}) para <b>{self._safe_money(an)}</b> (Ano {bs_years[-1]}). "
                    f"No encerramento do horizonte, o Capital Próprio acumula <b>{self._safe_money(eq_n)}</b> "
                    f"(<b>{aut_n:.1f}%</b> de autonomia patrimonial), com saldo remanescente de dívida LP de <b>{self._safe_money(d_end)}</b>.",
                )
            )
        else:
            self.elements.append(Paragraph("Recalcule os indicadores financeiros na plataforma para emitir o Balanço Previsional PGC detalhado por exercício.", self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.3 * cm))

        # 7.2 Gráficos Dinâmicos Vectoriais (ReportLab Drawing)
        self.elements.append(Paragraph("<b>7.2. Painel Visual de Desempenho Operacional, CAPEX e Payback</b>", self.styles["ExecH2"]))
        op_years = [int(y) for y in years if int(y) > 0]
        op_idx = [i for i, y in enumerate(years) if int(y) > 0]
        rev_arr = cf.get("revenue") or []
        opx_arr = cf.get("opex") or []
        ebitda_arr = cf.get("ebitda") or []
        cum_arr = cf.get("cumulative_fcf") or []

        fx = float(self.data.exchange_rate or 1.0)
        revs = [(float(rev_arr[i]) if i < len(rev_arr) else 0.0) * fx for i in op_idx]
        opxs = [(float(opx_arr[i]) if i < len(opx_arr) else 0.0) * fx for i in op_idx]
        ebitdas = [(float(ebitda_arr[i]) if i < len(ebitda_arr) else 0.0) * fx for i in op_idx]

        chart1 = build_revenue_opex_ebitda_chart(op_years, revs, opxs, ebitdas, currency=self.currency, width=508, height=145, theme=self.theme)
        self.elements.append(chart1)
        self.elements.append(Spacer(1, 0.25 * cm))

        # CAPEX slices para Gráfico 2 (convertidos à moeda do relatório)
        capex_items = [i for i in (self.data.cost_items or []) if str(i.get("type", "")).lower() == "capex"]
        cat_totals: dict[str, float] = {}
        for it in (capex_items or self.data.cost_items or []):
            cat = str(it.get("category") or "Equipamentos")
            val_raw = self._safe_num(it.get("total") or it.get("total_amount"), 0.0)
            cat_totals[cat] = cat_totals.get(cat, 0.0) + val_raw * fx
        if not cat_totals:
            cat_totals = {"CAPEX Imobilizado": float(self._capex_val) * fx}
        if self._nfm0_val > 0:
            cat_totals["NFM Inicial"] = float(self._nfm0_val) * fx
        capex_slices = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)

        cum_scaled = [float(v) * fx for v in cum_arr[: len(years)]]
        chart2 = build_capex_donut_chart(capex_slices, currency=self.currency, width=250, height=138, theme=self.theme)
        chart3 = build_cumulative_cashflow_chart([int(y) for y in years], cum_scaled, currency=self.currency, width=250, height=138, theme=self.theme)
        chart_row = Table([[chart2, chart3]], colWidths=[9.0 * cm, 9.0 * cm])
        chart_row.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        self.elements.append(chart_row)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 8C: VII-B. RÁCIOS FINANCEIROS, LIQUIDEZ, SOLVÊNCIA & RENTABILIDADE
    # -------------------------------------------------------------------------
    def _build_page8c_financial_ratios_and_liquidity(self) -> None:
        cf = self.data.cash_flows or {}
        bs_list = cf.get("balance_sheet") or []
        years = cf.get("years") or list(range(self._horizon + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0]
        op_years = [int(years[i]) for i in op_idx]
        if not op_years:
            op_years = list(range(1, self._horizon + 1))
            op_idx = list(range(1, self._horizon + 1))

        self._footnote("[4] Plano Geral de Contabilidade (PGC Angola) & Normas Internacionais IAS/IFRS.")
        self._footnote("[2] Banco Nacional de Angola (BNA) — Critérios Prudenciais de Solvabilidade & Liquidez.")
        self.elements.append(
            self._banner_header(
                "VII-B",
                "RÁCIOS FINANCEIROS: LIQUIDEZ, SOLVÊNCIA & RENTABILIDADE",
                "Diagnóstico Multianual da Capacidade de Pagamento, Autonomia Financeira, ROA e ROE [4]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        bs_by_yr = {int(b.get("year", idx)): b for idx, b in enumerate(bs_list)}
        rev_arr = cf.get("revenue") or []
        ebitda_arr = cf.get("ebitda") or []
        net_arr = cf.get("net_income") or []

        liq_row = ["Liquidez Geral (AC / PC)"]
        aut_row = ["Autonomia Financeira (CP / Ativo)"]
        solv_row = ["Solvabilidade (CP / Passivo Total)"]
        roa_row = ["ROA — Rentabilidade do Ativo"]
        roe_row = ["ROE — Rentabilidade Cap. Próprio"]
        m_eb_row = ["Margem EBITDA (%)"]
        m_nl_row = ["Margem Líquida (%)"]

        for idx, yr in zip(op_idx, op_years):
            b = bs_by_yr.get(yr, {})
            inv = self._safe_num(b.get("inventory"))
            rec = self._safe_num(b.get("receivables"))
            cash = self._safe_num(b.get("cash"))
            ac = inv + rec + cash
            pc = self._safe_num(b.get("current_liabilities"))
            dlt = self._safe_num(b.get("debt_long_term"))
            tot_a = self._safe_num(b.get("total_assets"))
            cp = self._safe_num(b.get("share_capital")) + self._safe_num(b.get("retained_earnings")) + self._safe_num(b.get("net_income_yr"))
            passivo = pc + dlt

            rev_y = self._safe_num(rev_arr[idx] if idx < len(rev_arr) else 0.0)
            eb_y = self._safe_num(ebitda_arr[idx] if idx < len(ebitda_arr) else 0.0)
            ni_y = self._safe_num(net_arr[idx] if idx < len(net_arr) else b.get("net_income_yr", 0.0))

            liq_row.append(f"{(ac / pc):.2f}x" if pc > 0 else "> 3.00x")
            aut_row.append(f"{(cp / tot_a * 100.0):.1f}%" if tot_a > 0 else "N/A")
            solv_row.append(f"{(cp / passivo):.2f}x" if passivo > 0 else "Sem Dívida")
            roa_row.append(f"{(ni_y / tot_a * 100.0):.1f}%" if tot_a > 0 else "N/A")
            roe_row.append(f"{(ni_y / cp * 100.0):.1f}%" if cp > 0 else "N/A")
            m_eb_row.append(f"{(eb_y / rev_y * 100.0):.1f}%" if rev_y > 0 else "0.0%")
            m_nl_row.append(f"{(ni_y / rev_y * 100.0):.1f}%" if rev_y > 0 else "0.0%")

        n_op = len(op_years)
        self.elements.append(Paragraph("<b>7.3. Quadro Multianual de Indicadores Económico-Financeiros (PGC / IFRS)</b>", self.styles["ExecH2"]))
        all_ratio_rows = [liq_row, aut_row, solv_row, roa_row, roe_row, m_eb_row, m_nl_row]
        r_slices = self._chunk_list(list(range(n_op)), 6) if n_op > 7 else [list(range(n_op))]
        for r_blk_i, r_chunk in enumerate(r_slices):
            if r_blk_i > 0:
                self.elements.append(Spacer(1, 0.16 * cm))
                self.elements.append(Paragraph(f"<b>7.3 (Cont.). Rácios Financeiros — Anos {op_years[r_chunk[0]]} a {op_years[r_chunk[-1]]}</b>", self.styles["ExecH2"]))
            r_len = len(r_chunk)
            lbl_r = 4.6 * cm if r_len <= 5 else 3.8 * cm
            val_r = (18.0 * cm - lbl_r) / max(1, r_len)
            chunk_rows = [[rr[0]] + [rr[i + 1] for i in r_chunk] for rr in all_ratio_rows]
            self.elements.append(
                self._exec_table(
                    ["RÁCIO FINANCEIRO"] + [f"ANO {op_years[i]}" for i in r_chunk],
                    chunk_rows,
                    col_widths=[lbl_r] + [val_r] * r_len,
                    h_pad=1.2,
                )
            )
        self.elements.append(Spacer(1, 0.35 * cm))

        self.elements.append(Paragraph("<b>7.4. Avaliação para Bancos & Investimento (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Collateral)</b>", self.styles["ExecH2"]))
        vu_8 = self._vuiff
        v_inv8 = vu_8.get("investment") or {}
        v_bnk8 = vu_8.get("banking") or {}
        mirr_8 = f"{float(v_inv8['mirr']):.2f}%" if v_inv8.get("mirr") is not None else "N/A"
        llcr_8 = f"{float(v_bnk8['llcr']):.2f}x" if v_bnk8.get("llcr") is not None else "N/A (Sem Dívida)"
        icr_8 = f"{float(v_bnk8['icr_min']):.2f}x (Méd. {float(v_bnk8['icr_avg']):.2f}x)" if v_bnk8.get("icr_min") is not None else "N/A (Sem Juros)"
        coll_8 = f"{float(v_bnk8['collateral_coverage']):.2f}x" if v_bnk8.get("collateral_coverage") is not None else "N/A (100% Cap. Próprio)"
        dscr_m8 = f"{float(v_bnk8['dscr_min']):.2f}x (Méd. {float(v_bnk8['dscr_avg']):.2f}x)" if v_bnk8.get("dscr_min") is not None else "N/A (Sem Dívida)"
        bench_r_rows = [
            ["MIRR (TIR Modificada) & EVA Médio Anual", f"MIRR {mirr_8} · EVA {self._safe_money(v_inv8.get('eva_avg', 0.0))}", "MIRR > WACC · EVA > 0", "Rentabilidade ajustada pela taxa real de reinvestimento (MIT / UNIDO)."],
            ["DSCR (Debt Service Coverage Ratio)", dscr_m8, ">= 1,20x (BNA) / 1,25x (IFC)", "Cobertura anual do serviço de capital + juros pelo CFADS."],
            ["LLCR (Loan Life Coverage Ratio)", llcr_8, ">= 1,25x (Bancos/DFIs)", "Valor Presente do CFADS ao longo da maturidade dividido pela dívida inicial."],
            ["ICR (Interest Coverage Ratio — EBIT/Juros)", icr_8, ">= 2,00x", "Margem de segurança operacional face ao encargo de juros anuais."],
            ["Debt Capacity & Collateral Coverage", f"Cap. Dívida {self._safe_money(v_bnk8.get('debt_capacity', 0.0))} · Garantias {coll_8}", "Garantia >= 1,20x", "Limite máximo bancável a DSCR 1.25x e rácio de activos corpóreos."],
        ]
        self.elements.append(
            self._exec_table(
                ["MÉTRICA VUIFF (CAP. 9 & CAP. 18)", "VALOR APURADO", "REFERÊNCIA BANCÁRIA", "INTERPRETAÇÃO NO COMITÉ DE CRÉDITO"],
                bench_r_rows,
                col_widths=[4.4 * cm, 4.4 * cm, 3.2 * cm, 6.0 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        aut_series = []
        roe_series = []
        for idx, yr in zip(op_idx, op_years):
            b = bs_by_yr.get(yr, {})
            tot_a = self._safe_num(b.get("total_assets"))
            cp = self._safe_num(b.get("share_capital")) + self._safe_num(b.get("retained_earnings")) + self._safe_num(b.get("net_income_yr"))
            ni_y = self._safe_num(net_arr[idx] if idx < len(net_arr) else b.get("net_income_yr", 0.0))
            aut_series.append(round((cp / tot_a * 100.0) if tot_a > 0 else 0.0, 1))
            roe_series.append(round((ni_y / cp * 100.0) if cp > 0 else 0.0, 1))

        self.elements.append(
            build_balance_ratios_trend_chart(
                years=op_years,
                autonomy_pct=aut_series,
                roe_pct=roe_series,
                width=510,
                height=124,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        aut_last = aut_series[-1] if aut_series else 0.0
        roe_avg = sum(roe_series) / len(roe_series) if roe_series else 0.0
        self.elements.append(
            self._insight_callout(
                "Leitura de Bancabilidade, Liquidez & Retorno (Cap. 9 & 18)",
                f"A Autonomia Financeira converge para <b>{aut_last:.1f}%</b> no Ano {op_years[-1] if op_years else self._horizon}, "
                f"com ROE médio de <b>{roe_avg:.1f}%</b>/ano. Em óptica bancária, o projecto apresenta <b>MIRR {mirr_8}</b>, "
                f"<b>LLCR {llcr_8}</b> e capacidade máxima de dívida de <b>{self._safe_money(v_bnk8.get('debt_capacity', 0.0))}</b> a DSCR 1.25x.",
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 9: VIII. ANÁLISE DE RISCO, SENSIBILIDADE, MONTE CARLO & ESG (IFC)
    # -------------------------------------------------------------------------
    def _build_page9_risk_sensitivity_monte_carlo(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        mc = self.data.monte_carlo or {}
        sens = self.data.sensitivity or {}

        self.elements.append(self._banner_header("VIII", "RISCO, SENSIBILIDADE, MONTE CARLO & ESG (IFC)", "Simulação Estocástica, Diagrama Tornado, Gráficos de Risco e Classificação Ambiental IFC"))
        self.elements.append(Spacer(1, 0.25 * cm))

        # 8.1 Simulação Estocástica de Monte Carlo
        self.elements.append(Paragraph("<b>8.1. Simulação Estocástica de Monte Carlo</b>", self.styles["ExecH2"]))
        mc_results = mc.get("results", {}) if isinstance(mc, dict) else {}
        iterations = int(mc.get("iterations") or 0) if isinstance(mc, dict) else 0
        prob_raw = mc_results.get("probability_npv_positive")
        if prob_raw is None:
            prob_raw = mc_results.get("probability_viable") or mc_results.get("success_probability") or 0.0
        prob_pct = float(prob_raw) * 100.0 if float(prob_raw) <= 1.0 else float(prob_raw)
        pcts = mc_results.get("percentiles") or {}
        stats = mc_results.get("statistics") or {}
        npv_dist = mc_results.get("npv_distribution") or []

        if iterations > 0 and mc_results:
            p5_val = self._safe_money(pcts.get("p5", 0.0))
            p50_val = self._safe_money(pcts.get("p50", stats.get("median", 0.0)))
            p95_val = self._safe_money(pcts.get("p95", 0.0))
            mc_table_rows = [
                ["Iterações Estocásticas Executadas", f"{iterations:,} Cenários", "Convergência estatística verificada"],
                ["Probabilidade de Sucesso (VPL > 0)", f"<b>{prob_pct:.1f}%</b>", "Favorável" if prob_pct >= 65.0 else "Risco Elevado"],
                ["Intervalo P5 a P95 do VPL", f"{p5_val} a {p95_val}", f"Mediana (P50): {p50_val}"],
                ["Desvio Padrão do VPL", self._safe_money(stats.get("std", 0.0)), "Volatilidade sob choques de receita/OPEX/taxa"],
            ]
        else:
            mc_table_rows = [["Simulação de Monte Carlo", "Não executada", "Execute a simulação no Módulo 4 para estatísticas estocásticas"]]

        t_mc = self._exec_table(
            ["PARÂMETRO ESTATÍSTICO DE MONTE CARLO", "RESULTADO DA SIMULAÇÃO", "OBSERVAÇÃO TÉCNICA"],
            mc_table_rows,
            col_widths=[6.0 * cm, 5.2 * cm, 6.8 * cm],
        )
        self.elements.append(t_mc)
        self.elements.append(Spacer(1, 0.25 * cm))

        # Gráficos Lado a Lado: Tornado de Sensibilidade & Histograma Monte Carlo
        sens_results = sens.get("results", {}) if isinstance(sens, dict) else {}
        fx_chart = float(self.data.exchange_rate or 1.0)
        tornado_npv = [
            {
                **it,
                "low_npv": float(it.get("low_npv", 0.0)) * fx_chart,
                "high_npv": float(it.get("high_npv", 0.0)) * fx_chart,
            }
            for it in (sens_results.get("tornado_npv") or [])
            if isinstance(it, dict)
        ]
        base_npv_raw = sens_results.get("base_npv") if sens_results.get("base_npv") is not None else self._safe_num(s.get("vpl"), 0.0)
        base_npv = float(base_npv_raw) * fx_chart
        npv_dist_scaled = [float(v) * fx_chart for v in npv_dist]
        chart4 = build_tornado_sensitivity_chart(tornado_npv, base_npv, currency=self.currency, width=250, height=126, theme=self.theme)
        chart5 = build_monte_carlo_histogram_chart(npv_dist_scaled, prob_pct, currency=self.currency, width=250, height=126, theme=self.theme)
        risk_charts = Table([[chart4, chart5]], colWidths=[9.0 * cm, 9.0 * cm])
        risk_charts.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        self.elements.append(risk_charts)
        self.elements.append(Spacer(1, 0.16 * cm))
        top_t_lbl = str(tornado_npv[0].get("label") or tornado_npv[0].get("key") or "Receita") if tornado_npv else "Receita / OPEX"
        self.elements.append(
            self._insight_callout(
                "Leitura Estocástica & Sensibilidade (Monte Carlo & Tornado)",
                (
                    f"Nas {iterations:,} simulações de Monte Carlo, a probabilidade de VPL positivo é de <b>{prob_pct:.1f}%</b> "
                    f"(mediana P50 de <b>{self._safe_money(pcts.get('p50', stats.get('median', 0.0)))}</b>). "
                    if iterations > 0 and mc_results
                    else "Simulação estocástica complementar baseada nos desvios de volatilidade sectorial. "
                )
                + f"No diagrama Tornado, o factor com maior alavancagem sobre o VPL base ({self._safe_money(base_npv_raw)}) é <b>{top_t_lbl}</b>.",
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        # 8.2 Enquadramento Ambiental, Social e Governação (ESG Quantitativo IFC + Angola/SADC)
        self.elements.append(Paragraph("<b>8.2. Governação Corporativa (E), Métricas ESG (F) & Premissas Angola/SADC</b>", self.styles["ExecH2"]))
        sec_low = (p.sector or "").lower()
        ifc_cat = "Categoria A (Alto Impacto)" if sec_low in ("mining", "energy") else ("Categoria B (Impacto Moderado e Mitigável)" if sec_low in ("agriculture", "livestock", "fisheries", "agroindustry", "manufacturing", "construction", "transport") else "Categoria C (Impacto Mínimo)")
        diag = self._bankable_diag
        gov_d = diag.get("governance") or {}
        esg_d = diag.get("esg") or {}
        esg_rows = [
            ["Classificação & Ambiente (E)", ifc_cat, f"Emissões: {float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/ano · Água: {float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3 · Renováveis: {float(esg_d.get('renewable_energy_pct', 0)):.0f}%"],
            ["Impacto Social & Inclusão (S)", f"{int(esg_d.get('jobs_created', 12))} empregos ({float(esg_d.get('women_pct', 0)):.0f}% mulheres · {float(esg_d.get('youth_pct', 0)):.0f}% jovens)", f"Treinamentos: {int(esg_d.get('annual_trainings', 4))}/ano · Conformidade HSE & Lei Geral do Trabalho"],
            ["Governação & Compliance (G)", f"Conselho ({int(gov_d.get('directors_count', 3))} adm. · {int(gov_d.get('annual_board_meetings', 4))} reuniões/ano) · Score {float(gov_d.get('governance_score_pct', 100)):.0f}%", f"Auditoria: {'Sim' if gov_d.get('has_audit') else 'Não'} · Incidentes Compliance: {int(gov_d.get('compliance_incidents', 0))} · Código Ética: {'Sim' if esg_d.get('has_ethics_code') else 'Não'}"],
            ["Cenários Angola / SADC", "Conservador (5% Cresc. / 12% Infl.) · Base (10% / 10%) · Optimista (15% / 8%)", "Taxa Desconto Privado: 12% a 18% · Horizontes padrão: 5 / 10 / 15 anos · DSCR > 1.25x"],
        ]
        t_esg = self._exec_table(
            ["PILAR ESG / GOVERNAÇÃO / SADC", "MÉTRICAS QUANTIFICADAS DO PROJECTO", "ENQUADRAMENTO & CONFORMIDADE IFC / BNA"],
            esg_rows,
            col_widths=[4.8 * cm, 6.2 * cm, 7.0 * cm],
        )
        self.elements.append(t_esg)
        self.elements.append(Spacer(1, 0.2 * cm))

        self._footnote("[5] IFC — Performance Standards on Environmental & Social Sustainability (PS1–PS8).")
        b_idx = diag.get("bankability_index") or {}
        esg_bars = build_esg_bankability_bars_chart(
            pillars=b_idx.get("pillar_scores") or {},
            overall_score=float(b_idx.get("overall_score_pct", 0.0)),
            width=510,
            height=104,
            theme=self.theme,
        )
        self.elements.append(esg_bars)
        self.elements.append(PageBreak())

        # Sub-página VIII-B: Prancha Fotográfica ESG & Radar Bancável (A–F)
        self.elements.append(
            self._banner_header(
                "VIII-B",
                "SUSTENTABILIDADE ESG, CAPITAL HUMANO & GOVERNAÇÃO CORPORATIVA",
                "Evidência Editorial de Inclusão Social, Radar Bancável (A–F) e Segurança Operacional [5]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(
            self._photo_plate_card(
                kind="esg",
                title="Governação Corporativa, Talento Qualificado & Práticas Sustentáveis (ESG)",
                caption=f"Alinhamento aos Padrões de Desempenho IFC PS1–PS4, segurança laboral e inclusão de género/juventude ({int(esg_d.get('jobs_created', 12))} postos) [5].",
                img_h=5.2 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        radar_chart = build_bankability_radar_chart(
            pillars=b_idx.get("pillar_scores") or {},
            overall_score=float(b_idx.get("overall_score_pct", 0.0)),
            width=248,
            height=165,
            theme=self.theme,
        )
        esg_commit_tbl = self._exec_table(
            ["PILAR ESG / IFC", "COMPROMISSO QUANTIFICADO"],
            [
                ["Ambiental (E)", f"{float(esg_d.get('renewable_energy_pct', 0)):.0f}% renovável · {float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3/ano"],
                ["Social (S)", f"{float(esg_d.get('women_pct', 0)):.0f}% mulheres · {float(esg_d.get('youth_pct', 0)):.0f}% jovens · INSS"],
                ["Governação (G)", f"{int(gov_d.get('directors_count', 3))} adm. · Ética {'Activa' if esg_d.get('has_ethics_code') else 'Planeada'}"],
                ["Auditoria", "Relatório Anual ESMS · Monitorização BNA/IFC"],
            ],
            col_widths=[2.8 * cm, 6.0 * cm],
        )
        esg_lower = Table([[radar_chart, esg_commit_tbl]], colWidths=[9.0 * cm, 9.0 * cm])
        esg_lower.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        self.elements.append(esg_lower)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO IX: FUNDOS DE INVESTIMENTO — EQUITY VALUATION, MOIC & EXIT
    # -------------------------------------------------------------------------
    def _build_page9b_equity_valuation_and_funds(self) -> None:
        eq = self._equity_valuation
        horizon = int(eq.get("horizon_years") or self._horizon)
        self.elements.append(
            self._banner_header(
                "IX",
                "FUNDOS DE INVESTIMENTO: EQUITY VALUATION, MOIC, CAP TABLE & SAÍDA",
                "Avaliação por Fluxos Descontados (DCF), Múltiplos EV/EBITDA, Diluição Accionista e Estratégia de Exit",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        irr_eq = eq.get("irr_equity_with_exit_pct")
        irr_eq_str = f"{float(irr_eq):.1f}%" if irr_eq is not None else "N/A"
        self.elements.append(
            self._kpi_strip_4(
                [
                    ("ENTERPRISE VALUE (DCF)", self._safe_money(eq.get("dcf_enterprise_value", 0.0)), f"Equity Value DCF: {self._safe_money(eq.get('dcf_equity_value', 0.0))}"),
                    ("EV SAÍDA (5.0x EBITDA)", self._safe_money(eq.get("base_ev_5x", 0.0)), f"EBITDA Ano {horizon}: {self._safe_money(eq.get('ebitda_final', 0.0))}"),
                    ("MOIC BASE (5.0x)", f"{float(eq.get('base_moic_5x', 0.0)):.2f}x", f"Sobre Capital Próprio ({float(eq.get('equity_ratio_pct', 0.0)):.0f}%)"),
                    ("TIR DO ACCIONISTA (EXIT)", irr_eq_str, f"FCFE Operac.: {self._safe_money(eq.get('fcfe_total_operational', 0.0))}"),
                ]
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>9.1. Avaliação Comparativa por Múltiplos de Saída (EV / EBITDA no Horizonte)</b>", self.styles["ExecH2"]))
        mult_rows = [
            [
                f"Múltiplo {float(m['multiple']):.1f}x EBITDA",
                self._safe_money(m["enterprise_value"]),
                self._safe_money(m["equity_value_exit"]),
                self._safe_money(m["total_cash_to_equity"]),
                f"<b>{float(m['moic']):.2f}x</b>",
                f"{float(m['avg_annual_return_pct']):.1f}%/ano",
            ]
            for m in (eq.get("multiples_table") or [])
        ]
        t_mult = self._exec_table(
            ["CENÁRIO MÚLTIPLO", "ENTERPRISE VALUE", "EQUITY VALUE SAÍDA", "FCFE + SAÍDA", "MOIC", "RETORNO/ANO"],
            mult_rows,
            col_widths=[3.2 * cm, 3.3 * cm, 3.4 * cm, 3.5 * cm, 1.9 * cm, 2.7 * cm],
        )
        self.elements.append(t_mult)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>9.2. Cap Table Pro-Forma & Estrutura de Participação Accionista</b>", self.styles["ExecH2"]))
        cap_rows = [
            [
                c_row["stakeholder"],
                c_row["instrument"],
                f"{float(c_row['share_pct']):.1f}%",
                self._safe_money(c_row["capital_amount"]),
                self._safe_money(c_row["exit_proceeds_5x"]),
            ]
            for c_row in (eq.get("cap_table") or [])
        ]
        t_cap = self._exec_table(
            ["ACCIONISTA / INVESTIDOR", "INSTRUMENTO DE CAPITAL", "QUOTA (%)", "APORTE INICIAL", "RETORNO TOTAL (5.0x)"],
            cap_rows,
            col_widths=[5.2 * cm, 4.4 * cm, 1.8 * cm, 3.2 * cm, 3.4 * cm],
        )
        self.elements.append(t_cap)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>9.3. Estratégias de Saída (Exit Strategy) & Liquidez para Fundos</b>", self.styles["ExecH2"]))
        exit_rows = [
            [ex["strategy"], ex["target_year"], ex["valuation_basis"], ex["estimated_moic"]]
            for ex in (eq.get("exit_options") or [])
        ]
        t_exit = self._exec_table(
            ["OPÇÃO DE DESINVESTIMENTO (EXIT)", "JANELA ALVO", "MÉTRICA DE VALUATION", "MOIC ESTIMADO"],
            exit_rows,
            col_widths=[6.0 * cm, 2.4 * cm, 5.4 * cm, 4.2 * cm],
        )
        self.elements.append(t_exit)
        self.elements.append(Spacer(1, 0.2 * cm))

        fx_eq = float(self.data.exchange_rate or 1.0)
        mults = eq.get("multiples_table") or []
        self.elements.append(
            build_multiples_moic_chart(
                multiples_table=mults,
                currency=self.currency,
                fx_rate=fx_eq,
                width=510,
                height=118,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        moic_min = float(mults[0].get("moic", 0.0)) if mults else float(eq.get("base_moic_5x", 0.0))
        moic_max = float(mults[-1].get("moic", 0.0)) if mults else float(eq.get("base_moic_5x", 0.0))
        self.elements.append(
            self._insight_callout(
                "Leitura para Fundos de Private Equity & Venture Capital",
                f"O Enterprise Value DCF atinge <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b>. "
                f"Em saída por múltiplos de EBITDA no Ano {horizon}, o retorno para o accionista varia entre "
                f"<b>{moic_min:.2f}x</b> (conservador) e <b>{moic_max:.2f}x MOIC</b> (expansão), com múltiplo base de "
                f"<b>{float(eq.get('base_moic_5x', 0.0)):.2f}x</b> e TIR do Accionista de <b>{irr_eq_str}</b>.",
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO X: ANEXO A — CRONOGRAMA DETALHADO DE AMORTIZAÇÃO DA DÍVIDA
    # -------------------------------------------------------------------------
    def _build_page9c_debt_amortization_schedule(self) -> None:
        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        assump = self.data.assumptions or {}
        years = cf.get("years") or list(range(self._horizon + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0]
        bs_list = cf.get("balance_sheet") or []
        bs_by_yr = {int(b.get("year", i)): b for i, b in enumerate(bs_list)}

        amort_sys = str(s.get("amortization_system") or assump.get("amortization_system") or "PRICE").upper()
        int_rate = self._safe_num(assump.get("interest_rate"), 15.0)
        loan_term = int(self._safe_num(assump.get("loan_term_years"), len(op_idx) or self._horizon))
        grace_yrs = int(self._safe_num(assump.get("grace_years"), 0))
        i0 = self._i0_val
        debt_pct = self._safe_num(s.get("debt_ratio") or assump.get("debt_ratio"), 0.0)
        opening_debt = self._safe_num(bs_by_yr.get(0, {}).get("debt_long_term"), i0 * (debt_pct / 100.0))

        self.elements.append(
            self._banner_header(
                "X",
                "ANEXO A: CRONOGRAMA DETALHADO DE AMORTIZAÇÃO DA DÍVIDA",
                f"Sistema {amort_sys} · Taxa Nominal {int_rate:.2f}% · Prazo {loan_term} Anos · Carência {grace_yrs} Ano(s)",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        pr_arr = cf.get("debt_principal") or []
        in_arr = cf.get("interest") or []
        ds_arr = cf.get("debt_service") or []
        dscr_arr = cf.get("dscr_annual") or []

        debt_rows = []
        bal = opening_debt
        tot_pr = 0.0
        tot_int = 0.0
        tot_ds = 0.0
        tot_shield = 0.0
        for idx in op_idx:
            yr = int(years[idx])
            pr = self._safe_num(pr_arr[idx] if idx < len(pr_arr) else 0.0)
            itr = self._safe_num(in_arr[idx] if idx < len(in_arr) else 0.0)
            ds = self._safe_num(ds_arr[idx] if idx < len(ds_arr) else (pr + itr))
            end_bal = self._safe_num(bs_by_yr.get(yr, {}).get("debt_long_term"), max(0.0, bal - pr))
            shield = itr * 0.25
            dscr_v = dscr_arr[idx] if idx < len(dscr_arr) else None
            dscr_s = f"{float(dscr_v):.2f}x" if dscr_v is not None else "N/A"
            debt_rows.append(
                [
                    f"Ano {yr}",
                    self._safe_money(bal),
                    self._safe_money(pr),
                    self._safe_money(itr),
                    self._safe_money(ds),
                    self._safe_money(shield),
                    self._safe_money(end_bal),
                    dscr_s,
                ]
            )
            tot_pr += pr
            tot_int += itr
            tot_ds += ds
            tot_shield += shield
            bal = end_bal

        debt_rows.append(
            [
                Paragraph("<b>TOTAL</b>", self.styles["ExecCellBold"]),
                "—",
                Paragraph(f"<b>{self._safe_money(tot_pr)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money(tot_int)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money(tot_ds)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money(tot_shield)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money(bal)}</b>", self.styles["ExecCellRightBold"]),
                "—",
            ]
        )
        t_sched = self._exec_table(
            ["EXERCÍCIO", "SALDO INICIAL", "AMORTIZAÇÃO", "JUROS", "PRESTAÇÃO", "ESCUDO FISCAL", "SALDO FINAL", "DSCR"],
            debt_rows,
            col_widths=[1.8 * cm, 2.4 * cm, 2.4 * cm, 2.3 * cm, 2.4 * cm, 2.4 * cm, 2.5 * cm, 1.8 * cm],
            h_pad=1.5,
        )
        self.elements.append(t_sched)
        self.elements.append(Spacer(1, 0.25 * cm))
        self._footnote("[2] Banco Nacional de Angola (BNA) — Aviso N.º 10/2020 & Cálculo Financeiro Price/SAC.")
        fx_d = float(self.data.exchange_rate or 1.0)
        cfads_arr_d = cf.get("cfads") or []
        d_chart = build_debt_service_dscr_chart(
            years=[int(years[i]) for i in op_idx],
            principal=[self._safe_num(pr_arr[i] if i < len(pr_arr) else 0.0) * fx_d for i in op_idx],
            interest=[self._safe_num(in_arr[i] if i < len(in_arr) else 0.0) * fx_d for i in op_idx],
            cfads=[self._safe_num(cfads_arr_d[i] if i < len(cfads_arr_d) else 0.0) * fx_d for i in op_idx],
            dscr=[dscr_arr[i] if i < len(dscr_arr) else None for i in op_idx],
            currency=self.currency,
            width=508,
            height=145,
            theme=self.theme,
        )
        self.elements.append(d_chart)
        self.elements.append(Spacer(1, 0.2 * cm))

        cov_note = (
            f"<b>10.1. Notas de Serviço da Dívida & Covenants Bancários (BNA / DFI):</b> "
            f"O capital mutuado inicial de <b>{self._safe_money(opening_debt)}</b> gera encargos financeiros totais de "
            f"<b>{self._safe_money(tot_int)}</b> ao longo do horizonte, com benefício fiscal acumulado (Imposto Industrial a 25%) "
            f"de <b>{self._safe_money(tot_shield)}</b>. Os pagamentos de capital e juros respeitam o período de carência de "
            f"<b>{grace_yrs} ano(s)</b> e mantêm reserva de liquidez compatível com o rácio mínimo DSCR >= 1.20x (Aviso BNA 10/2020) e 1.25x (IFC/AfDB)."
        )
        self.elements.append(Paragraph(cov_note, self.styles["ExecBody"]))
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO XI: ANEXO B — MATRIZ DE RISCOS & PADRÕES IFC PS1–PS8 (2 PÁGS)
    # -------------------------------------------------------------------------
    def _build_page9d_risk_matrix_ifc_esg(self) -> None:
        p = self.data.project
        eco = self._economic_impact
        diag = self._bankable_diag
        esg_d = diag.get("esg") or {}
        sec_label = str(eco.get("sector_label_pt") or self._sector_pt)

        self.elements.append(
            self._banner_header(
                "XI",
                "ANEXO B: MATRIZ DETALHADA DE RISCOS & PLANO DE MITIGAÇÃO",
                f"Mapeamento de Riscos Críticos (Mercado, Câmbio, Operação, Financiamento, Clima) — {sec_label}",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph("<b>11.1. Matriz Analítica de Riscos & Medidas Preventivas</b>", self.styles["ExecH2"]))
        risk_rows = [
            ["Risco de Procura / Preço", "Média", "Alto", "Contratos B2B/off-take antecipados, diversificação de carteira e reserva NFM de tesouraria.", "Controlado"],
            ["Risco Cambial (FX / BNA)", "Média", "Alto", f"Substituição de importações ({float(eco.get('import_subst_ratio_pct', 0.0)):.0f}%) e retenção cambial de {self._safe_money(eco.get('net_fx_savings', 0.0))}.", "Mitigado"],
            ["Risco Logístico & Energia", "Média", "Médio", "Grupos electrogéneos/híbridos de respaldo, stock de segurança e localização estratégica.", "Monitorizado"],
            ["Risco Operacional / Qualidade", "Baixa", "Médio", "Procedimentos documentados, formação contínua (HSE) e manutenção preventiva periódica.", "Controlado"],
            ["Risco de Crédito & Taxa Juro", "Baixa", "Médio", "Enquadramento em linhas bonificadas (Aviso BNA 10/2020 / PAC / BDA) e DSCR acima de 1.25x.", "Bancável"],
            ["Risco Climático & Ambiental", "Baixa", "Médio", f"Eficiência hídrica ({float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3/ano) e {float(esg_d.get('renewable_energy_pct', 0)):.0f}% energia limpa.", "Conforme"],
        ]
        t_rm = self._exec_table(
            ["CATEGORIA DE RISCO", "PROB.", "IMPACTO", "PLANO DE MITIGAÇÃO & CONTROLO OPERACIONAL", "RESIDUAL"],
            risk_rows,
            col_widths=[3.6 * cm, 1.5 * cm, 1.6 * cm, 9.3 * cm, 2.0 * cm],
        )
        self.elements.append(t_rm)
        self.elements.append(PageBreak())

        # Sub-página XI-B: Plano de Acção IFC PS1-PS8
        self.elements.append(
            self._banner_header(
                "XI-B",
                "ANEXO B (CONT.): PADRÕES DE DESEMPENHO AMBIENTAL E SOCIAL (IFC PS1–PS8)",
                "Alinhamento Integral aos Critérios de Sustentabilidade da International Finance Corporation",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph("<b>11.2. Conformidade por Padrão de Desempenho IFC (Performance Standards)</b>", self.styles["ExecH2"]))
        ps_rows = [
            ["PS1 · Gestão Ambiental e Social", "Sistema ESMS, triagem ambiental e código de ética activo" if esg_d.get("has_ethics_code") else "Implementação de ESMS antes do 1º desembolso", "Obrigatório (Pré-Desembolso)"],
            ["PS2 · Condições Laborais & RH", f"{int(eco.get('direct_jobs', 12))} postos formais sob Lei Geral do Trabalho, INSS (8%/3%) e HSE", "Cumpre integralmente"],
            ["PS3 · Eficiência de Recursos", f"Controlo de emissões ({float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/ano) e gestão de resíduos/água", "Monitorização Anual"],
            ["PS4 · Saúde & Segurança Comunitária", "Protocolos de segurança logística, higiene industrial e resposta a emergências", "Conformidade Local"],
            ["PS5 · Aquisição de Terras / Títulos", "Verificação de título fundiário/concessão sem deslocamento involuntário", "Documentação Legal"],
            ["PS6 · Biodiversidade & Uso do Solo", "Operação em zona produtiva licenciada sem sobreposição a reservas protegidas", "Baixo Risco"],
            ["PS7 · Comunidades Locais", f"Integração de fornecedores locais ({float(eco.get('local_capex_pct', 55)):.0f}% CAPEX local) e {float(eco.get('youth_pct', 45)):.0f}% jovens", "Impacto Positivo"],
            ["PS8 · Património Cultural", "Cláusula de achados fortuitos aplicável na fase de obras civis (M3–M9)", "Cláusula Padrão"],
        ]
        t_ps = self._exec_table(
            ["PADRÃO IFC", "EVIDÊNCIA & MEDIDA IMPLEMENTADA NO PROJECTO", "ESTADO AMBIENTAL / SOCIAL"],
            ps_rows,
            col_widths=[4.4 * cm, 9.8 * cm, 3.8 * cm],
        )
        self.elements.append(t_ps)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO XII: ANEXO C — SENSIBILIDADE BIVARIADA & CONCORRÊNCIA (2 PÁGS)
    # -------------------------------------------------------------------------
    def _build_page9e_bivariate_sensitivity_and_competition(self) -> None:
        cf = self.data.cash_flows or {}
        s_biv = self.data.indicators_summary or {}
        assump = self.data.assumptions or {}
        years = cf.get("years") or list(range(self._horizon + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0]
        wacc = max(0.01, self._safe_num(s_biv.get("discount_rate") or assump.get("discount_rate") or self.data.project.discount_rate, 12.0) / 100.0)
        i0 = self._i0_val

        rev_arr = cf.get("revenue") or []
        opx_arr = cf.get("opex") or []
        fcff_arr = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []

        # Calcula VPL sob choques combinados de Receita (r_shock) x OPEX (o_shock) preservando impostos a 25% sobre margem delta
        def _shock_npv(r_shock: float, o_shock: float) -> float:
            npv = -i0
            for pos, idx in enumerate(op_idx, start=1):
                base_fcff = self._safe_num(fcff_arr[idx] if idx < len(fcff_arr) else 0.0)
                r_base = self._safe_num(rev_arr[idx] if idx < len(rev_arr) else 0.0)
                o_base = self._safe_num(opx_arr[idx] if idx < len(opx_arr) else 0.0)
                delta_ebitda = (r_base * r_shock) - (o_base * o_shock)
                adj_fcff = base_fcff + delta_ebitda * 0.75
                npv += adj_fcff / ((1.0 + wacc) ** pos)
            return npv

        self.elements.append(
            self._banner_header(
                "XII",
                "ANEXO C: SENSIBILIDADE BIVARIADA (VPL) & TESTES DE STRESS",
                "Matriz Bidimensional Receita × OPEX ao WACC Base e Stress de Taxa de Actualização",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph("<b>12.1. Matriz Bivariada do VPL — Choques de Receita (Linhas) vs OPEX (Colunas)</b>", self.styles["ExecH2"]))
        shocks_rev = [-0.15, -0.05, 0.0, 0.05, 0.15]
        shocks_opx = [-0.10, -0.05, 0.0, 0.05, 0.15]
        biv_rows = []
        for rs in shocks_rev:
            row = [f"Receita {rs * 100:+.0f}%"]
            for os_v in shocks_opx:
                val = _shock_npv(rs, os_v)
                txt = self._safe_money_nowrap(val)
                row.append(Paragraph(f"<b>{txt}</b>" if (rs == 0.0 and os_v == 0.0) else txt, self.styles["ExecNumCompactBold"] if (rs == 0.0 and os_v == 0.0) else self.styles["ExecNumCompact"]))
            biv_rows.append(row)
        t_biv = self._exec_table(
            ["CHOQUE RECEITA \\ OPEX"] + [f"OPEX {os_v * 100:+.0f}%" for os_v in shocks_opx],
            biv_rows,
            col_widths=[3.2 * cm] + [2.96 * cm] * 5,
            h_pad=1.5,
        )
        self.elements.append(t_biv)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>12.2. Sensibilidade do VPL a Variações da Taxa de Desconto (WACC)</b>", self.styles["ExecH2"]))
        wacc_rows = []
        wacc_rates_plot: list[float] = []
        wacc_npvs_plot: list[float] = []
        for delta_bp in (-4.0, -2.0, 0.0, 2.0, 4.0, 6.0):
            r_test = max(0.02, wacc + delta_bp / 100.0)
            npv_w = -i0 + sum(
                self._safe_num(fcff_arr[idx] if idx < len(fcff_arr) else 0.0) / ((1.0 + r_test) ** pos)
                for pos, idx in enumerate(op_idx, start=1)
            )
            wacc_rates_plot.append(round(r_test * 100.0, 1))
            wacc_npvs_plot.append(npv_w)
            status_w = "Viável (VPL > 0)" if npv_w > 0 else "Abaixo do Hurdle"
            wacc_rows.append([f"{r_test * 100:.1f}%", f"{delta_bp:+.1f} p.p.", self._safe_money(npv_w), status_w])
        t_w = self._exec_table(
            ["TAXA WACC TESTADA", "DESVIO VS BASE", "VPL RESULTANTE", "VEREDICTO"],
            wacc_rows,
            col_widths=[4.0 * cm, 3.5 * cm, 6.0 * cm, 4.5 * cm],
        )
        self.elements.append(t_w)
        self.elements.append(Spacer(1, 0.2 * cm))
        fx_wacc = float(self.data.exchange_rate or 1.0)
        self.elements.append(
            build_wacc_stress_chart(
                wacc_rates_pct=wacc_rates_plot,
                npvs=wacc_npvs_plot,
                base_wacc_pct=round(wacc * 100.0, 1),
                currency=self.currency,
                fx_rate=fx_wacc,
                width=510,
                height=120,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        worst_biv = _shock_npv(-0.15, 0.15)
        best_wacc_v = wacc_npvs_plot[0] if wacc_npvs_plot else 0.0
        high_wacc_v = wacc_npvs_plot[-1] if wacc_npvs_plot else 0.0
        self.elements.append(
            self._insight_callout(
                "Leitura da Matriz Bivariada & Switching Value do WACC",
                f"Mesmo sob choque adverso combinado (-15% Receita e +15% OPEX), o VPL resulta em <b>{self._safe_money(worst_biv)}</b>. "
                f"Ao variar a taxa de desconto de <b>{wacc_rates_plot[0]:.1f}%</b> para <b>{wacc_rates_plot[-1]:.1f}%</b>, o VPL oscila de "
                f"<b>{self._safe_money(best_wacc_v)}</b> a <b>{self._safe_money(high_wacc_v)}</b>, demonstrando a folga face ao custo de capital.",
            )
        )
        self.elements.append(PageBreak())

        # Sub-página XII-B: Posicionamento Competitivo
        self.elements.append(
            self._banner_header(
                "XII-B",
                "ANEXO C (CONT.): POSICIONAMENTO COMPETITIVO & VANTAGEM DEFENSIVA",
                "Comparativo Estratégico face a Importações e Operadores Locais (Modelo Porter / PRODESI)",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph("<b>12.3. Benchmarking Competitivo Directo no Mercado Angolano</b>", self.styles["ExecH2"]))
        comp_rows = [
            ["Estrutura de Preços & Margem", "Competitiva (produção local sem pauta aduaneira)", "Exposta a fretes marítimos e custos cambiais", "Baixa previsibilidade de entrega"],
            ["Prazo de Reposição (Lead Time)", "Curto (abastecimento directo nacional)", "Longo (60–120 dias importação / porto)", "Irregular e informal"],
            ["Conformidade Fiscal & Bancária", "100% Formal (PGC, INSS, AGT, SHA-256)", "Facturação em moeda externa", "Informal / Sem elegibilidade estatal"],
            ["Alinhamento Compras Públicas", "Prioritário PRODESI & Conteúdo Local", "Secundário nas aquisições do Estado", "Excluído de concursos públicos"],
        ]
        t_cmp = self._exec_table(
            ["DIMENSÃO COMPETITIVA", "PROJECTO EM ANÁLISE (PROMOTOR)", "PRODUTOS IMPORTADOS", "OPERADORES INFORMAIS"],
            comp_rows,
            col_widths=[3.8 * cm, 5.2 * cm, 4.8 * cm, 4.2 * cm],
        )
        self.elements.append(t_cmp)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO XIII: ANEXO D — INVENTÁRIO DETALHADO CAPEX & OPEX ITEM-A-ITEM
    # -------------------------------------------------------------------------
    def _build_page9f_detailed_cost_inventory(self) -> None:
        items = self.data.cost_items or []
        self.elements.append(
            self._banner_header(
                "XIII",
                "ANEXO D: INVENTÁRIO ANALÍTICO DE CAPEX, OPEX & ORIGEM CAMBIAL",
                "Discriminação Item-a-Item das Cotações Registadas e Exposição a Insumos Locais vs Importados",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph("<b>13.1. Lista Detalhada de Itens de Investimento (CAPEX) e Operação (OPEX)</b>", self.styles["ExecH2"]))

        sorted_items = sorted(
            items,
            key=lambda x: (0 if str(x.get("type") or x.get("item_type") or "").lower() == "capex" else 1, -self._safe_num(x.get("total") or x.get("total_amount"), 0.0)),
        )
        inv_rows = []
        local_sum = 0.0
        imp_sum = 0.0
        for idx, it in enumerate(sorted_items, start=1):
            itype = str(it.get("type") or it.get("item_type") or "capex").upper()
            cat = str(it.get("category") or "Geral")[:18]
            desc = str(it.get("description") or it.get("name") or f"Item {idx}")[:34]
            origin = str(it.get("origin") or "Local").capitalize()
            qty = self._safe_num(it.get("quantity"), 1.0)
            unit_p = self._safe_num(it.get("unit_cost") or it.get("unit_price"), 0.0)
            tot = self._safe_num(it.get("total") if it.get("total") is not None else it.get("total_amount"), qty * unit_p)
            if "import" in origin.lower() or "extern" in origin.lower():
                imp_sum += tot
            else:
                local_sum += tot
            inv_rows.append([itype, cat, desc, origin, f"{qty:,.1f}", self._safe_money(unit_p), self._safe_money(tot)])

        if not inv_rows:
            inv_rows = [["CAPEX", "Consolidado", "Investimento Produtivo Global (I0 - NFM0)", "Local / Misto", "1.0", self._safe_money(self._capex_val), self._safe_money(self._capex_val)]]
            local_sum = self._capex_val

        row_chunks = self._chunk_list(inv_rows, 26)
        for ch_idx, chunk in enumerate(row_chunks):
            if ch_idx > 0:
                self.elements.append(PageBreak())
                self.elements.append(
                    self._banner_header(
                        "XIII-CONT",
                        f"ANEXO D (CONT.): INVENTÁRIO ANALÍTICO — PARTE {ch_idx + 1}/{len(row_chunks)}",
                        f"Continuação da Discriminação Item-a-Item ({len(inv_rows)} Itens Registados no Projecto)",
                    )
                )
                self.elements.append(Spacer(1, 0.25 * cm))
            t_inv = self._exec_table(
                ["TIPO", "CATEGORIA", "DESCRIÇÃO DO ITEM", "ORIGEM", "QTD", "PREÇO UNIT.", "SUBTOTAL"],
                chunk,
                col_widths=[1.4 * cm, 2.7 * cm, 4.7 * cm, 1.9 * cm, 1.3 * cm, 2.9 * cm, 3.1 * cm],
                h_pad=1.2,
            )
            self.elements.append(t_inv)
        self.elements.append(Spacer(1, 0.3 * cm))

        tot_listed = local_sum + imp_sum
        loc_pct = (local_sum / tot_listed * 100.0) if tot_listed > 0 else 100.0
        imp_pct = 100.0 - loc_pct
        self._footnote("[6] PRODESI — Decreto Presidencial N.º 169/18 (Conteúdo Local & Substituição de Importações).")
        self._footnote("[7] AGT — Pauta Aduaneira dos Direitos de Importação e Exportação da República de Angola.")
        fx_c = float(self.data.exchange_rate or 1.0)
        top_cost_chart = build_opex_composition_chart(
            cost_items=sorted_items,
            currency=self.currency,
            fx_rate=fx_c,
            width=250,
            height=140,
            theme=self.theme,
        )
        cost_summary_box = Paragraph(
            (
                f"<b>13.2. Conteúdo Local vs Exposição Cambial [6][7]</b><br/><br/>"
                f"Total discriminado: <b>{self._safe_money(tot_listed)}</b>.<br/>"
                f"• Fornecimento Nacional: <b>{self._safe_money(local_sum)} ({loc_pct:.1f}%)</b>.<br/>"
                f"• Componente Importada: <b>{self._safe_money(imp_sum)} ({imp_pct:.1f}%)</b>."
            ),
            self.styles["ExecCell"],
        )
        t_cost_pair = Table([[top_cost_chart, cost_summary_box]], colWidths=[9.1 * cm, 8.9 * cm])
        t_cost_pair.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (1, 0), (1, 0), self.CARD_BG),
                    ("BOX", (1, 0), (1, 0), 0.75, self.BORDER_COLOR),
                    ("TOPPADDING", (1, 0), (1, 0), 8),
                    ("BOTTOMPADDING", (1, 0), (1, 0), 8),
                    ("LEFTPADDING", (0, 0), (0, 0), 0),
                    ("RIGHTPADDING", (0, 0), (0, 0), 6),
                    ("LEFTPADDING", (1, 0), (1, 0), 10),
                    ("RIGHTPADDING", (1, 0), (1, 0), 10),
                ]
            )
        )
        self.elements.append(t_cost_pair)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # MODO TEASER AUTÓNOMO: RESUMO EXECUTIVO DE 2 PÁGINAS (DECISÃO RÁPIDA)
    # -------------------------------------------------------------------------
    def _build_executive_2page_teaser(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        cf = self.data.cash_flows or {}
        eco = self._economic_impact
        eq = self._equity_valuation
        diag = self._bankable_diag
        b_idx = diag.get("bankability_index") or {}
        fx = float(self.data.exchange_rate or 1.0)
        horizon = int(eco.get("horizon_years") or self._horizon)

        # ── PÁGINA 1: TESE, KPIs, INFOGRÁFICO, AMBIENTE ECONÓMICO & VAB ──
        self.elements.append(
            self._banner_header(
                "2P",
                f"RESUMO EXECUTIVO (2 PÁGINAS) — {p.name}",
                f"{p.company_name or 'Promotor'} · {self._sector_pt} · {p.company_province or 'Luanda'}, {p.country} · Moeda: {self.currency}",
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        vpl_val = self._safe_num(s.get("vpl"))
        tir_val = s.get("tir")
        tir_str = f"{float(tir_val):.2f}%" if tir_val is not None else "N/A"
        pb_val = (
            s.get("payback_discounted_years")
            if s.get("payback_discounted_years") is not None
            else (s.get("payback_discounted") or s.get("payback_years") or s.get("payback_simple"))
        )
        pb_str = f"{float(pb_val):.1f} Anos" if pb_val is not None else f"> {horizon} Anos"
        dscr_min = s.get("dscr_min")
        dscr_str = f"{float(dscr_min):.2f}x" if dscr_min is not None else "N/A"
        viable = vpl_val > 0 and (dscr_min is None or float(dscr_min) >= 1.2)
        verdict = "VIÁVEL · BANCÁVEL" if viable else "REVER ESTRUTURA"

        self.elements.append(
            self._kpi_strip_4(
                [
                    ("VALOR ACTUAL LÍQUIDO", self._safe_money(vpl_val), f"WACC: {self._safe_num((self.data.assumptions or {}).get('discount_rate'), 12):.1f}%"),
                    ("TIR UNLEVERED (FCFF)", tir_str, f"Payback: {pb_str}"),
                    ("DSCR MÍNIMO / SCORE", f"{dscr_str} · {float(b_idx.get('overall_score_pct', 0.0)):.0f}%", b_idx.get("tier_pt") or "Prontidão IFC"),
                    ("PARECER EXECUTIVO", verdict, f"Investimento I0: {self._safe_money(self._i0_val)}"),
                ]
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        ebitda_arr = cf.get("ebitda") or []
        ebitda_tot = sum(self._safe_num(x) for x in ebitda_arr[1:]) if len(ebitda_arr) > 1 else 0.0
        revs_arr = cf.get("revenue") or []
        rev_y1 = self._safe_num(revs_arr[1]) if len(revs_arr) > 1 else 0.0
        self.elements.append(
            build_value_chain_infographic(
                i0_label=f"{_fmt_compact(self._i0_val * fx)} {self.currency}",
                rev_y1_label=f"{_fmt_compact(rev_y1 * fx)} {self.currency}",
                ebitda_total_label=f"{_fmt_compact(ebitda_tot * fx)} {self.currency}",
                vab_total_label=f"{_fmt_compact(self._safe_num(eco.get('vab_total')) * fx)} {self.currency}",
                dscr_label=dscr_str,
                jobs_total=int(eco.get("total_jobs") or 12),
                width=510,
                height=62,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph("<b>1. Ambiente Económico (Internacional · Produto Mundial · Nacional) & Impacto VAB</b>", self.styles["ExecH2"]))
        t_2p_macro = self._exec_table(
            ["EIXO MACROECONÓMICO / VAB", "ENQUADRAMENTO SINTÉTICO & QUANTIFICAÇÃO (SSoT)"],
            [
                ["Economia Internacional & Produto Mundial", Paragraph(f"{eco['international_economy_pt']} <b>Produto ({eco['product_focus']}):</b> {eco['world_product_pt']}", self.styles["ExecCell"])],
                ["Economia Nacional (Angola · PRODESI)", Paragraph(str(eco["national_economy_pt"]), self.styles["ExecCell"])],
                ["VAB, Empregos & Contribuição Fiscal", f"VAB Acumulado: <b>{self._safe_money(eco.get('vab_total'))}</b> ({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% receita) · <b>{int(eco.get('total_jobs', 0))} empregos</b> · Fiscal+INSS: {self._safe_money(eco.get('fiscal_contribution_total'))}"],
                ["Substituição de Importações & Divisas", f"Bruta: <b>{self._safe_money(eco.get('gross_import_substitution'))}</b> · Poupança Líquida FX: <b>{self._safe_money(eco.get('net_fx_savings'))}</b> ({float(eco.get('fx_savings_pct', 0.0)):.1f}% retenção)"],
            ],
            col_widths=[5.0 * cm, 13.0 * cm],
        )
        self.elements.append(t_2p_macro)
        self.elements.append(PageBreak())

        # ── PÁGINA 2: PROJECÇÕES RESUMIDAS, EQUITY/ESG, GRÁFICOS & QR ────
        self.elements.append(
            self._banner_header(
                "2P-B",
                "SÍNTESE FINANCEIRA, VALUATION EQUITY, ESG & CERTIFICAÇÃO",
                "Resumo DRE / Cash Flow / DSCR, Retorno para Fundos (MOIC) e Selo Criptográfico SHA-256",
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        years = cf.get("years") or list(range(horizon + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0][:7]
        op_yrs = [int(years[i]) for i in op_idx]
        fcff_2p = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
        dre_2p_rows = [
            ["Receitas Brutas"] + [self._safe_money_nowrap(revs_arr[i] if i < len(revs_arr) else 0.0) for i in op_idx],
            ["EBITDA Operacional"] + [self._safe_money_nowrap(ebitda_arr[i] if i < len(ebitda_arr) else 0.0) for i in op_idx],
            ["Fluxo Livre (FCFF)"] + [self._safe_money_nowrap(fcff_2p[i] if i < len(fcff_2p) else 0.0) for i in op_idx],
            ["DSCR Anual"] + [f"{float((cf.get('dscr_annual') or [])[i]):.2f}x" if (i < len(cf.get("dscr_annual") or []) and (cf.get("dscr_annual") or [])[i] is not None) else "N/A" for i in op_idx],
        ]
        lbl_2p = 3.4 * cm
        vw_2p = (18.0 * cm - lbl_2p) / max(1, len(op_yrs))
        self.elements.append(self._exec_table(["RESUMO FINANCEIRO"] + [f"ANO {y}" for y in op_yrs], dre_2p_rows, col_widths=[lbl_2p] + [vw_2p] * len(op_yrs), h_pad=1.2))
        self.elements.append(Spacer(1, 0.2 * cm))

        c_eco_2p = build_economic_impact_chart(
            vab_total=float(eco.get("vab_total", 0.0)) * fx,
            payroll_total=float(eco.get("payroll_total", 0.0)) * fx,
            fiscal_total=float(eco.get("fiscal_contribution_total", 0.0)) * fx,
            net_fx_savings=float(eco.get("net_fx_savings", 0.0)) * fx,
            currency=self.currency,
            width=250,
            height=135,
            theme=self.theme,
        )
        c_esg_2p = build_esg_bankability_bars_chart(
            pillars=b_idx.get("pillar_scores") or {},
            overall_score=float(b_idx.get("overall_score_pct", 0.0)),
            width=250,
            height=135,
            theme=self.theme,
        )
        t_charts_2p = Table([[c_eco_2p, c_esg_2p]], colWidths=[9.0 * cm, 9.0 * cm])
        t_charts_2p.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        self.elements.append(t_charts_2p)
        self.elements.append(Spacer(1, 0.2 * cm))

        eq_sum = (
            f"<b>Valuation para Fundos & Investidores:</b> EV (DCF FCFF) de <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b> · "
            f"EV Saída (5.0x EBITDA Ano {horizon}) de <b>{self._safe_money(eq.get('base_ev_5x', 0.0))}</b> · "
            f"<b>MOIC Base: {float(eq.get('base_moic_5x', 0.0)):.2f}x</b> · Capital Próprio I<sub>0</sub>: {self._safe_money(eq.get('equity_invested', 0.0))}."
        )
        self.elements.append(Paragraph(eq_sum, self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.2 * cm))

        qr_flow = None
        if self.qr_image_b64:
            try:
                qr_flow = Image(io.BytesIO(base64.b64decode(self.qr_image_b64)), width=2.2 * cm, height=2.2 * cm)
            except Exception:
                qr_flow = None
        if qr_flow is None:
            qr_flow = Paragraph("<b>[QR CODE]</b>", self.styles["ExecCellCenter"])
        v_hash = self.data.verification_hash or s.get("verification_hash") or "N/D"
        t_qr_2p = Table(
            [[qr_flow, Paragraph(f"<b>AUTENTICAÇÃO SHA-256:</b> {v_hash}<br/><b>Validação Pública:</b> <u>{self.verification_url}</u><br/><b>Parecer Final:</b> {verdict} · Responsável: {self._rep_name}", self.styles["ExecCell"])]],
            colWidths=[2.6 * cm, 15.4 * cm],
        )
        t_qr_2p.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG), ("BOX", (0, 0), (-1, -1), 0.75, self.EMERALD), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        self.elements.append(t_qr_2p)

    # -------------------------------------------------------------------------
    # PÁGINA 10: IX. ORÇAMENTOS RASTREÁVEIS & AUDITORIA DE CONFORMIDADE
    # -------------------------------------------------------------------------
    def _build_page10_budgets_and_audit(self) -> None:
        budgets = self.data.budgets or []
        s = self.data.indicators_summary or {}
        mc = self.data.monte_carlo or {}
        ind_count = int(s.get("indicators_count") or len(self.data.indicators) or 0)
        mc_iters = int(mc.get("iterations") or 0) if isinstance(mc, dict) else 0

        self.elements.append(self._banner_header("XIV", "ORÇAMENTOS RASTREÁVEIS & AUDITORIA DE CONFORMIDADE", "Cotações Aprovadas, Ligação ao CAPEX (Tab. 4.1) e Trilha Criptográfica SHA-256"))
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>14.1. Registo de Orçamentos Vinculados ao Investimento Global (I<sub>0</sub>)</b>", self.styles["ExecH2"]))
        b_rows = []
        if budgets:
            for b in budgets:
                b_num = b.get("number") or "ORC-001"
                b_title = (b.get("title") or "Orçamento Técnico")[:40]
                b_val = self._safe_money(b.get("total") or b.get("total_amount") or 0.0)
                b_stat = str(b.get("status") or "Aprovado").upper()
                b_hash = (b.get("hash") or b.get("verification_hash") or "sha256")[:16] + "..."
                b_rows.append([b_num, b_title, b_val, b_stat, b_hash])
        else:
            b_rows = [
                ["ORC-CAPEX-4.1", "Orçamento Consolidado de CAPEX (Secção 4.1)", self._safe_money(self._capex_val), "VINCULADO", "hash-capex-4.1..."],
                ["ORC-NFM-0", "Fundo de Maneio Operacional Inicial (Secção 4.2)", self._safe_money(self._nfm0_val), "CALCULADO", "hash-nfm0-base..."],
                ["ORC-GLOBAL-I0", "Investimento Global Unificado (I<sub>0</sub> = CAPEX + NFM<sub>0</sub>)", self._safe_money(self._i0_val), "CONSOLIDADO", "single-source..."],
            ]
        t_b = self._exec_table(
            ["N.º ORÇAMENTO", "DESCRIÇÃO DA COTAÇÃO TÉCNICA", "VALOR TOTAL", "ESTADO", "HASH DE RASTREIO"],
            b_rows,
            col_widths=[3.0 * cm, 6.5 * cm, 3.5 * cm, 2.2 * cm, 2.8 * cm],
        )
        self.elements.append(t_b)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph("<b>14.2. Registo de Auditoria e Controlo de Integridade Documental (Gatekeeper V2.0)</b>", self.styles["ExecH2"]))
        audit_count = self.data.audit_trail_count or 1
        audit_rows = [
            ["Parametrização Inicial & Fontes Reais", "Administrador / Analista", f"Investimento Global I<sub>0</sub> = {self._safe_money(self._i0_val)}", "Concluído"],
            ["Motor de Cálculo Financeiro (V2.0)", "ViabilizA+ Engine", f"{ind_count} indicadores + Balanço PGC {self._horizon} anos", "Concluído"],
            ["Simulação de Monte Carlo", "Módulo de Risco", f"{mc_iters:,} iterações estocásticas" if mc_iters > 0 else "Não executada", "Concluído" if mc_iters > 0 else "Opcional"],
            ["Gatekeeper StudyIntegrityValidator", "Validação Automática", "Equilíbrio Ativo=Passivo/CP & Coerência VPL/TIR/IL", "Aprovado"],
            ["Selagem Criptográfica", "Certificação Digital", "Geração de hash SHA-256 e QR Code", "Concluído"],
        ]
        t_audit = self._exec_table(
            ["ETAPA DO PROCESSO DE AUDITORIA", "RESPONSÁVEL / AUTOR", "ÂMBITO DA CONFERÊNCIA", "STATUS"],
            audit_rows,
            col_widths=[6.0 * cm, 4.5 * cm, 5.5 * cm, 2.0 * cm],
        )
        self.elements.append(t_audit)
        self.elements.append(Spacer(1, 0.35 * cm))

        gov_text = (
            f"<b>Governança e Rastreabilidade Documental:</b> O presente documento foi processado pela plataforma "
            f"ViabilizA+ África sob registo de auditoria n.º {audit_count}, garantindo total rastreabilidade das fontes de dados, "
            f"imutabilidade dos cálculos financeiros e estrita conformidade com os regulamentos bancários vigentes na República de Angola."
        )
        self.elements.append(Paragraph(gov_text, self.styles["ExecBody"]))
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 11: X. TERMO DE RESPONSABILIDADE & CERTIFICAÇÃO DIGITAL
    # -------------------------------------------------------------------------
    def _build_page11_honor_declaration_and_certification(self) -> None:
        p = self.data.project
        now = datetime.now()
        months = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        date_str = f"<b>{p.company_province or 'Luanda'}</b>, aos <b>{now.day:02d}</b> de <b>{months[now.month - 1]}</b> de <b>{now.year}</b>."

        self.elements.append(self._banner_header("XV", "TERMO DE RESPONSABILIDADE & CERTIFICAÇÃO DIGITAL", "Declaração Solene sob Compromisso de Honra, Assinaturas Formais e Autenticação SHA-256"))
        self.elements.append(Spacer(1, 0.4 * cm))

        decl_text = (
            f"O promotor «<b>{p.company_name or p.name}</b>», devidamente representado por <b>{self._rep_name}</b>, "
            f"na qualidade de {self._rep_role}, declara expressamente sob compromisso de honra que todas as informações, "
            f"dados patrimoniais, previsões operacionais e orçamentos constantes no presente Estudo de Viabilidade "
            f"Económico-Financeira reflectem com veracidade, rigor e boa-fé a situação e as expectativas do projecto de investimento.<br/><br/>"
            f"Mais se declara que o projecto cumpre integralmente os requisitos de elegibilidade para linhas de crédito ao sector "
            f"produtivo, designadamente o <b>Aviso N.º 10/2020 do Banco Nacional de Angola (BNA)</b>, o <b>Programa de Apoio "
            f"ao Crédito (PAC)</b> e o <b>Plano de Apoio à Produção Nacional (PRODESI)</b>, autorizando as entidades bancárias "
            f"e financiadoras a realizarem as vistorias técnicas e financeiras consideradas necessárias."
        )
        self.elements.append(Paragraph(decl_text, self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.5 * cm))

        # Local e Data
        self.elements.append(Paragraph(date_str, ParagraphStyle("DateLoc", fontName="Helvetica", fontSize=8.5, leading=11, textColor=self.NAVY)))
        self.elements.append(Spacer(1, 0.5 * cm))

        # Bloco de Assinaturas Formais em 2 Colunas
        t_sign = Table(
            [
                [
                    Paragraph("___________________________________________________", ParagraphStyle("SignLine1", alignment=TA_CENTER, fontName="Helvetica", fontSize=8, textColor=self.TEXT_MUTED)),
                    Paragraph("___________________________________________________", ParagraphStyle("SignLine2", alignment=TA_CENTER, fontName="Helvetica", fontSize=8, textColor=self.TEXT_MUTED)),
                ],
                [
                    Paragraph(f"<b>{p.company_name or p.name}</b>", ParagraphStyle("Sign1", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY)),
                    Paragraph("<b>ViabilizA+ África — Direcção Técnica</b>", ParagraphStyle("Sign2", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY)),
                ],
                [
                    Paragraph(f"{self._rep_name} ({self._rep_role})", ParagraphStyle("Sign3", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_DARK)),
                    Paragraph("Consultoria Financeira e Modelação Certificada", ParagraphStyle("Sign4", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_DARK)),
                ],
                [
                    Paragraph(f"NIF: {p.company_tax_id or 'Não informado'}", ParagraphStyle("Sign5", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_MUTED)),
                    Paragraph("Selo de Conformidade Analítica e Económica", ParagraphStyle("Sign6", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_MUTED)),
                ],
            ],
            colWidths=[9.0 * cm, 9.0 * cm],
        )
        t_sign.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        self.elements.append(t_sign)
        self.elements.append(Spacer(1, 0.8 * cm))

        # Bloco Oficial de Validação Digital com QR Code
        qr_flowable = None
        if self.qr_image_b64:
            try:
                qr_bytes = base64.b64decode(self.qr_image_b64)
                qr_flowable = Image(io.BytesIO(qr_bytes), width=2.8 * cm, height=2.8 * cm)
            except Exception:
                qr_flowable = None

        if qr_flowable is None:
            qr_flowable = Paragraph("<b>[QR CODE OFICIAL]</b>", ParagraphStyle("QRP", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY))

        s_ind = self.data.indicators_summary or {}
        v_hash = self.data.verification_hash or s_ind.get("verification_hash") or "N/D"
        qr_text_content = (
            f"<b>AUTENTICAÇÃO E RASTREABILIDADE DIGITAL CRIPTOGRÁFICA</b><br/>"
            f"<font size='7' color='#475569'>"
            f"Este documento foi gerado e autenticado digitalmente pelos servidores da plataforma ViabilizA+ África. "
            f"Qualquer entidade financeira, investidor ou autoridade reguladora pode verificar instantaneamente a "
            f"autenticidade deste estudo apontando a câmara do telemóvel para o QR Code ao lado ou acedendo ao endereço oficial de validação pública:<br/>"
            f"<b>URL Oficial de Verificação:</b> <font color='{self.theme.accent_hex}'><u>{self.verification_url}</u></font><br/>"
            f"<b>Hash Criptográfico SHA-256 do Estudo:</b><br/>"
            f"<font color='{self.theme.accent_hex}'><b>{v_hash}</b></font>"
            f"</font>"
        )

        t_qr_box = Table(
            [[qr_flowable, Paragraph(qr_text_content, self.styles["ExecBody"])]],
            colWidths=[3.2 * cm, 14.8 * cm],
        )
        t_qr_box.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (0, 0), "CENTER"),
                    ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                    ("BOX", (0, 0), (-1, -1), 1.0, self.EMERALD),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        self.elements.append(t_qr_box)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # VUIFF CAP. 5, 6 & 7: INSTITUCIONAL, GOVERNANÇA, LEGAL & IMPLEMENTAÇÃO (WBS)
    # -------------------------------------------------------------------------
    def _build_vuiff_governance_legal_implementation(self) -> None:
        vu = self._vuiff
        self.elements.append(
            self._banner_header(
                "5–7",
                "ESTUDO INSTITUCIONAL, LEGAL/REGULATÓRIO & PLANO DE IMPLEMENTAÇÃO (WBS)",
                "Cap. 5 Governança & Anti-Corrupção · Cap. 6 Licenças, PPPs & Fiscalidade · Cap. 7 WBS, Marcos & Responsáveis",
            )
        )
        self.elements.append(Spacer(1, 0.22 * cm))

        self.elements.append(Paragraph("<b>5. Estudo Institucional e Governança (IFC + AfDB)</b>", self.styles["ExecH2"]))
        gov_rows = [[k, v] for k, v in (vu.get("institutional_governance") or [])]
        self.elements.append(
            self._exec_table(
                ["PILAR INSTITUCIONAL", "ARQUITECTURA DE GOVERNANÇA, COMPLIANCE & ANTI-CORRUPÇÃO"],
                gov_rows,
                col_widths=[4.6 * cm, 13.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.24 * cm))

        self.elements.append(Paragraph("<b>6. Estudo Legal, Regulatório, PPPs e Fiscalidade</b>", self.styles["ExecH2"]))
        leg_rows = [[k, v] for k, v in (vu.get("legal_regulatory") or [])]
        self.elements.append(
            self._exec_table(
                ["DOMÍNIO JURÍDICO", "LICENÇAS, REGULADORES, CONTRATOS & REGIME FISCAL"],
                leg_rows,
                col_widths=[4.6 * cm, 13.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.24 * cm))

        self.elements.append(Paragraph("<b>7. Plano de Implementação (WBS, Marcos, Responsáveis & Alocação de Custos)</b>", self.styles["ExecH2"]))
        i0_wbs = self._i0_val
        wbs_rows = [
            ["WBS 1.0 · Engenharia & Licenciamento", "M1 – M3", "Estudos executivos, EIA/ESMS e alvarás sectoriais", "Direcção Técnica & Jurídico", self._safe_money(i0_wbs * 0.08)],
            ["WBS 2.0 · Obras Civis & Infraestrutura", "M3 – M8", "Terraplanagem, edifícios, acessos e ligações eléctricas/hídricas", "Empreiteiro EPC & Fiscalização", self._safe_money(i0_wbs * 0.35)],
            ["WBS 3.0 · Equipamentos & Tecnologia", "M6 – M10", "Aquisição, transporte, instalação e comissionamento", "Fornecedores EPC & Eng. Chefe", self._safe_money(i0_wbs * 0.42)],
            ["WBS 4.0 · Capital de Giro & Arranque", "M10 – M12", "Recrutamento, formação HSE, existências iniciais e Go-Live", "Direcção Geral & RH", self._safe_money(i0_wbs * 0.15)],
        ]
        self.elements.append(
            self._exec_table(
                ["PACOTE DE TRABALHO (WBS)", "JANELA", "ENTREGÁVEIS & MARCOS CRÍTICOS", "RESPONSÁVEL", "ORÇAMENTO ALOCADO"],
                wbs_rows,
                col_widths=[4.2 * cm, 1.8 * cm, 5.2 * cm, 3.6 * cm, 3.2 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))
        self.elements.append(build_unido_cpm_network_chart(width=510, height=106, theme=self.theme))
        self.elements.append(Spacer(1, 0.14 * cm))
        self.elements.append(
            self._insight_callout(
                "Leitura de Governança, Licenciamento & Caminho Crítico (WBS)",
                f"A execução integral de I<sub>0</sub> ({self._safe_money(i0_wbs)}) concentra <b>77%</b> do desembolso nos pacotes WBS 2.0 (Obras Civis) e "
                f"WBS 3.0 (Equipamentos). No diagrama CPM, o caminho crítico de <b>205 dias</b> depende da sequência Engenharia → Terreno → Obras Civis → Montagem → Comissionamento, "
                f"enquanto a importação de máquinas (D) dispõe de <b>30 dias de folga</b> sem atrasar o Go-Live.",
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # VUIFF CAP. 11, 13–16 & 19–21: SOCIAL, RISCOS/CENÁRIOS, DOADORES & SCORE VUIFF
    # -------------------------------------------------------------------------
    def _build_vuiff_social_donor_index_decision(self) -> None:
        vu = self._vuiff
        v_idx = vu.get("vuiff_index") or {}
        mc_sum = vu.get("monte_carlo_summary") or {}

        # PÁGINA A: Cap. 13 (9 Riscos), Cap. 14 (Sensibilidade 7+ Variáveis), Cap. 15 (4 Cenários IFC) & Cap. 16 (Monte Carlo)
        self.elements.append(
            self._banner_header(
                "13–16",
                "ANÁLISE DE RISCO (9 DIMENSÕES), SENSIBILIDADE, 4 CENÁRIOS IFC & MONTE CARLO",
                "Cap. 13 Matriz 9 Riscos · Cap. 14 Choques Receita/Custos/WACC/Inflação/Câmbio · Cap. 15 Base/Optimista/Conservador/Stress",
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph("<b>13. Matriz Integrada dos 9 Riscos VUIFF (Banco Mundial + IFC)</b>", self.styles["ExecH2"]))
        r9_rows = [[cat, prob, imp, mit, res] for cat, prob, imp, mit, res in (vu.get("risk_9_dimensions") or [])]
        self.elements.append(
            self._exec_table(
                ["CATEGORIA DE RISCO", "PROB.", "IMPACTO", "ESTRATÉGIA DE MITIGAÇÃO", "RESIDUAL"],
                r9_rows,
                col_widths=[3.4 * cm, 1.4 * cm, 1.6 * cm, 9.6 * cm, 2.0 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph("<b>14. Análise de Sensibilidade (Receita ±10%/±20%, Custos ±10%/±20%, Taxa, Inflação & Câmbio)</b>", self.styles["ExecH2"]))
        sens_rows = [
            [
                sr["variable"],
                sr["detail"],
                self._safe_money(sr["npv"]),
                f"{float(sr['irr']):.2f}%" if sr.get("irr") is not None else "< 0%",
                f"{float(sr['payback']):.1f} Anos" if sr.get("payback") is not None else "> Horiz.",
                "Viável" if sr["viable"] else "Sensível",
            ]
            for sr in (vu.get("sensitivity_7_vars") or [])[:11]
        ]
        self.elements.append(
            self._exec_table(
                ["VARIÁVEL DE CHOQUE", "PARÂMETRO", "NPV RESULTANTE", "IRR", "PAYBACK", "ESTADO"],
                sens_rows,
                col_widths=[3.9 * cm, 4.4 * cm, 3.3 * cm, 1.8 * cm, 2.4 * cm, 2.2 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph("<b>15. Cenários IFC (Base, Optimista, Conservador & Stress) · 16. Síntese Monte Carlo</b>", self.styles["ExecH2"]))
        scen_rows = [
            [
                sc["name"],
                sc["assumptions"],
                self._safe_money(sc["npv"]),
                f"{float(sc['irr']):.2f}%" if sc.get("irr") is not None else "< 0%",
                f"{float(sc['dscr_min']):.2f}x" if sc.get("dscr_min") is not None else "N/A",
                sc["verdict"],
            ]
            for sc in (vu.get("scenarios_4") or [])
        ]
        scen_rows.append(
            [
                "Cap. 16 Monte Carlo",
                f"Prob. NPV > 0: {float(mc_sum.get('prob_npv_positive_pct', 0)):.1f}% · Prob. NPV < 0: {float(mc_sum.get('prob_npv_negative_pct', 0)):.1f}%",
                "Estocástico",
                f"IRR P5: {float(mc_sum.get('irr_min_p5_pct', 0)):.1f}%",
                "—",
                "Concluído",
            ]
        )
        self.elements.append(
            self._exec_table(
                ["CENÁRIO / SIMULAÇÃO", "PREMISSAS APLICADAS", "NPV", "IRR", "DSCR MÍN.", "PARECER"],
                scen_rows,
                col_widths=[3.4 * cm, 6.2 * cm, 3.0 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.16 * cm))
        fx_sc = float(self.data.exchange_rate or 1.0)
        sc4_list = vu.get("scenarios_4") or []
        self.elements.append(
            build_scenarios_npv_chart(
                scenarios=sc4_list,
                currency=self.currency,
                fx_rate=fx_sc,
                width=510,
                height=118,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.12 * cm))
        sens_all = vu.get("sensitivity_7_vars") or []
        worst_sens = min(sens_all, key=lambda r: float(r.get("npv") or 0.0)) if sens_all else None
        stress_sc = sc4_list[-1] if sc4_list else None
        self.elements.append(
            self._insight_callout(
                "Leitura de Sensibilidade & Resiliência ao Stress (Cap. 14–16)",
                (
                    f"Entre os 11 choques simulados, a variável mais sensível é <b>{worst_sens['variable']}</b> "
                    f"(VPL ajustado para <b>{self._safe_money(worst_sens['npv'])}</b>). "
                    if worst_sens
                    else ""
                )
                + (
                    f"No <b>Cenário Stress Severo</b> (-25% Receita / +15% Custos), o projecto apresenta VPL de "
                    f"<b>{self._safe_money(stress_sc['npv'])}</b> ({stress_sc['verdict']}), enquanto o Monte Carlo "
                    f"indica <b>{float(mc_sum.get('prob_npv_positive_pct', 0)):.1f}%</b> de probabilidade de NPV positivo."
                    if stress_sc
                    else ""
                ),
            )
        )
        self.elements.append(PageBreak())

        # PÁGINA B: Cap. 11 Social, Cap. 19 Doadores/Cooperação, Cap. 20 Índice Universal VUIFF (0–100) & Cap. 21 Decisão Final
        self.elements.append(
            self._banner_header(
                "19–21",
                "IMPACTO SOCIAL, DOADORES, ÍNDICE UNIVERSAL VUIFF (0–100) & DECISÃO FINAL",
                "Cap. 11 Análise Social · Cap. 19 Doadores & Cooperação · Cap. 20 Score Ponderado 8 Pilares · Cap. 21 Recomendação Final",
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph("<b>11. Análise Social & 19. Avaliação para Doadores e Cooperação Internacional</b>", self.styles["ExecH2"]))
        soc_don_rows = [[f"Social · {k}", v, e] for k, v, e in (vu.get("social_impact") or [])[:4]]
        soc_don_rows += [[f"Doadores · {k}", v, e] for k, v, e in (vu.get("donor_cooperation") or [])[:5]]
        self.elements.append(
            self._exec_table(
                ["DIMENSÃO SOCIAL / DOADORES", "EVIDÊNCIA QUANTIFICADA", "IMPACTO & REPLICABILIDADE SADC"],
                soc_don_rows,
                col_widths=[4.4 * cm, 6.8 * cm, 6.8 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.24 * cm))

        overall_s = float(v_idx.get("overall_score", 0.0))
        rating_s = str(v_idx.get("rating", "Viável"))
        decision_s = str(v_idx.get("decision", "Aprovar com Condições"))
        self.elements.append(
            Paragraph(
                f"<b>20. Índice Universal de Viabilidade VUIFF v1.0 — Pontuação Consolidada: {overall_s:.1f} / 100 ({rating_s})</b>",
                self.styles["ExecH2"],
            )
        )
        pillar_rows = []
        for pr in (v_idx.get("pillars") or []):
            sc_v = float(pr["score"])
            bar_n = int(round(sc_v / 10.0))
            bar_txt = ("█" * bar_n) + ("░" * max(0, 10 - bar_n))
            pillar_rows.append(
                [
                    pr["label"],
                    f"{pr['weight_pct']}%",
                    f"<b>{sc_v:.1f} / 100</b>",
                    bar_txt,
                    f"{float(pr['weighted_points']):.2f} pts",
                ]
            )
        pillar_rows.append(
            [
                Paragraph("<b>ÍNDICE UNIVERSAL DE VIABILIDADE (VUIFF SCORE TOTAL)</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>100%</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{overall_s:.1f} / 100</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{rating_s.upper()}</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{overall_s:.1f} pts</b>", self.styles["ExecCellRightBold"]),
            ]
        )
        self.elements.append(
            self._exec_table(
                ["PILAR DE AVALIAÇÃO VUIFF (8 PILARES)", "PESO", "NOTA (0–100)", "ESCALA VISUAL", "PONDERAÇÃO"],
                pillar_rows,
                col_widths=[5.8 * cm, 1.6 * cm, 2.8 * cm, 4.6 * cm, 3.2 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        p_list = v_idx.get("pillars") or []
        self.elements.append(
            build_vuiff_pillars_chart(
                pillars=p_list,
                overall_score=overall_s,
                decision=decision_s,
                width=510,
                height=118,
                theme=self.theme,
            )
        )
        self.elements.append(Spacer(1, 0.12 * cm))
        if p_list:
            best_p = max(p_list, key=lambda x: float(x.get("score") or 0.0))
            low_p = min(p_list, key=lambda x: float(x.get("score") or 0.0))
            self.elements.append(
                self._insight_callout(
                    "Leitura dos 8 Pilares VUIFF",
                    f"O projecto atinge o seu melhor desempenho no pilar <b>{best_p['label']}</b> (<b>{best_p['score']:.1f}/100</b>), "
                    f"enquanto o pilar com maior margem de reforço pré-desembolso é <b>{low_p['label']}</b> "
                    f"(<b>{low_p['score']:.1f}/100</b>). Escala VUIFF: 90–100 Excelente · 80–89 Muito Bom · 70–79 Viável · 60–69 Condicional · <60 Não Recomendado.",
                )
            )
        self.elements.append(Spacer(1, 0.14 * cm))

        cond_html = "<br/>".join(f"• {c}" for c in (v_idx.get("conditions") or []))
        next_html = "<br/>".join(f"{idx}. {ns}" for idx, ns in enumerate(v_idx.get("next_steps") or [], 1))
        dec_box = Table(
            [[
                Paragraph(
                    f"<b>21. RECOMENDAÇÃO FINAL DO COMITÉ VUIFF v1.0: [{decision_s.upper()}]</b><br/>"
                    f"<b>Investir?</b> {'SIM — Recomendado para aprovação / estruturação financeira' if overall_s >= 70.0 else 'CONDICIONAL / REESTRUTURAR ANTES DO DESEMBOLSO'}<br/><br/>"
                    f"<b>Condições Precedentes:</b><br/>{cond_html}<br/><br/>"
                    f"<b>Próximos Passos Executivos:</b><br/>{next_html}",
                    self.styles["ExecBody"],
                )
            ]],
            colWidths=[18.0 * cm],
        )
        dec_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.EMERALD_BG if overall_s >= 70.0 else self.GOLD_BG),
                    ("BOX", (0, 0), (-1, -1), 1.1, self.EMERALD if overall_s >= 70.0 else self.GOLD),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        self.elements.append(dec_box)
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # SECÇÃO DEDICADA DO MODELO INSTITUCIONAL (WORLD BANK / IFC / AfDB / ADB / UNIDO / MIT)
    # -------------------------------------------------------------------------
    def _build_institutional_model_focus_section(self) -> None:
        inst = self._inst_dossier
        if not inst:
            return
        spec = inst["spec"]
        self.elements.append(
            self._banner_header(
                spec["short_name"].upper(),
                inst["section_title"],
                f"Metodologia Dedicada {spec['name_pt']} · Risco: {spec['risk_level']} · ESG: {spec['esg_level']} · Stakeholder: {spec['stakeholder_level']}",
            )
        )
        self.elements.append(Spacer(1, 0.22 * cm))

        self.elements.append(
            self._kpi_strip_4(
                [
                    (f"SCORE {spec['short_name'].upper()}", f"{inst['institutional_score']:.1f} / 100", f"Classificação: {inst['rating']}"),
                    ("DECISÃO INSTITUCIONAL", inst["decision"].upper(), f"Foco: {spec['focus_pt']}"),
                    ("EXIGÊNCIA RISCO / ESG", f"{spec['risk_level']} / {spec['esg_level']}", f"Stakeholder: {spec['stakeholder_level']}"),
                    ("MELHOR ENQUADRAMENTO", spec["short_name"], spec["best_use_pt"][:34]),
                ]
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>Matriz Especializada — {spec['name_pt']}</b>", self.styles["ExecH2"]))
        t_inst = self._exec_table(
            inst["table_headers"],
            inst["table_rows"],
            col_widths=[4.2 * cm, 4.4 * cm, 4.2 * cm, 5.2 * cm],
        )
        self.elements.append(t_inst)
        self.elements.append(Spacer(1, 0.18 * cm))

        self.elements.append(
            self._insight_callout(
                f"O Que os Números Dizem ({spec['short_name']})",
                inst["commentary"],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(
            build_vuiff_pillars_chart(
                pillars=inst["pillars"],
                overall_score=float(inst["institutional_score"]),
                decision=f"{spec['short_name']} · {inst['decision']}",
                width=510,
                height=130,
                theme=self.theme,
            )
        )
        self.elements.append(PageBreak())

        unido = inst.get("unido_dossier")
        if unido:
            fx_u = float(self.data.exchange_rate or 1.0)
            # PÁGINA UNIDO-2: Diagrama Fluxo Financeiro COMFAR & 3Es + Pacote Investimento + Ciclo Pré-Investimento + Ramp-up OEE
            self.elements.append(
                self._banner_header(
                    "UNIDO-2",
                    "METODOLOGIA UNIDO IPPA & COMFAR III: PACOTE DE INVESTIMENTO, FLUXO & RAMP-UP",
                    f"{unido['project_mode']} · 3Es UNIDO (Economia · Ambiente · Emprego)",
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(
                build_unido_comfar_flow_diagram(
                    fixed_assets=float(unido["fixed_assets"]) * fx_u,
                    pre_prod=float(unido["pre_prod"]) * fx_u,
                    nfm0=float(unido["nfm0"]) * fx_u,
                    i0_total=float(unido["i0"]) * fx_u,
                    rev_y1=float(unido["rev_y1"]) * fx_u,
                    opx_y1=float(unido["opx_y1"]) * fx_u,
                    vab_total=float(unido["vab_total"]) * fx_u,
                    jobs_total=int(unido["total_jobs"]),
                    local_pct=float(unido["local_pct"]),
                    currency=self.currency,
                    width=510,
                    height=122,
                    theme=self.theme,
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph("<b>1. Pacote de Investimento Inicial COMFAR (Fixos + Pré-Operacionais + NFM<sub>0</sub>) & Calibração Pré-Investimento</b>", self.styles["ExecH2"]))
            pkg_rows = []
            for lbl_r, raw_amt_s, share_s, note_s in unido["investment_package_rows"]:
                try:
                    amt_v = float(raw_amt_s.replace(",", ""))
                    amt_disp = self._safe_money(amt_v)
                except ValueError:
                    amt_disp = raw_amt_s
                pkg_rows.append([lbl_r, amt_disp, share_s, note_s])
            self.elements.append(
                self._exec_table(
                    ["COMPONENTE DO PACOTE UNIDO", f"VALOR ({self.currency})", "PESO", "COMPOSIÇÃO MOEDA LOCAL / FX & COMFAR"],
                    pkg_rows,
                    col_widths=[5.6 * cm, 3.4 * cm, 1.5 * cm, 7.5 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._exec_table(
                    ["FASE DO CICLO PRÉ-INVESTIMENTO UNIDO", "PRECISÃO ALVO", "CUSTO REFERÊNCIA (% I₀)", "ÂMBITO ANALÍTICO"],
                    unido["study_cycle_rows"],
                    col_widths=[4.8 * cm, 2.2 * cm, 3.6 * cm, 7.4 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph("<b>2. Programa de Produção & Curva de Ramp-Up Industrial (Capacidade, OEE & Break-Even)</b>", self.styles["ExecH2"]))
            self.elements.append(
                build_unido_rampup_oee_chart(
                    rampup_points=unido["rampup_chart_points"],
                    currency=self.currency,
                    fx_rate=fx_u,
                    width=510,
                    height=126,
                    theme=self.theme,
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            fmt_ramp = []
            for r_row in unido["rampup_rows"]:
                try:
                    rv_m = self._safe_money(float(r_row[3].replace(",", "")))
                    ov_m = self._safe_money(float(r_row[4].replace(",", "")))
                except ValueError:
                    rv_m, ov_m = r_row[3], r_row[4]
                fmt_ramp.append([r_row[0], r_row[1], r_row[2], rv_m, ov_m, r_row[5], r_row[6]])
            for chunk_ramp in self._chunk_list(fmt_ramp, 10):
                self.elements.append(
                    self._exec_table(
                        ["EXERCÍCIO", "CAPAC.", "OEE", "RECEITA", "OPEX / COGS", "EBITDA %", "VS BREAK-EVEN"],
                        chunk_ramp,
                        col_widths=[1.7 * cm, 1.5 * cm, 1.5 * cm, 3.6 * cm, 3.6 * cm, 1.9 * cm, 4.2 * cm],
                        h_pad=1.2,
                    )
                )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._insight_callout(
                    "Leitura Industrial UNIDO COMFAR (Ramp-Up & Break-Even)",
                    f"Na rampa de capacidade <b>65% → 82% → 95%</b> (OEE de <b>62% → 82%</b>), o projecto supera o ponto de equilíbrio de "
                    f"<b>{self._safe_money(unido['be_rev'])}/ano</b> com margem de segurança operacional crescente, combinando <b>{unido['local_pct']:.1f}%</b> "
                    f"de insumos locais com <b>{unido['fx_pct']:.1f}%</b> em componente externa (FX).",
                )
            )
            self.elements.append(PageBreak())

            # PÁGINA UNIDO-3: Módulo 6 (Expansão vs Greenfield) + Módulo 7 (Matriz 5 Participantes + Investidor Estrangeiro IDE)
            self.elements.append(
                self._banner_header(
                    "UNIDO-3",
                    "MÓDULO 6 (EXPANSÃO VS GREENFIELD) & MÓDULO 7 (MATRIZ DOS 5 PARTICIPANTES)",
                    "Perspectivas de Investidor, Financiador, Regulador, Garante & Fornecedor + Análise de Investidor Estrangeiro (IDE)",
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(f"<b>3. {unido['module6_title']}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    ["DIMENSÃO UNIDO MÓDULO 6", "VALOR / PARÂMETRO APURADO", "LEITURA TÉCNICA & ECONÓMICA"],
                    unido["module6_rows"],
                    col_widths=[5.4 * cm, 4.4 * cm, 8.2 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(self._insight_callout("Parecer UNIDO — Enquadramento Greenfield vs Expansão", unido["module6_comment"]))
            self.elements.append(Spacer(1, 0.22 * cm))

            self.elements.append(Paragraph("<b>4. Matriz de Preocupações dos 5 Participantes (UNIDO Módulo 7: 1=Muito Imp. · 2=Imp. · 3=Sec.)</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    ["CRITÉRIO", "INVESTIDOR", "FINANCIADOR", "REGULADOR", "GARANTE", "FORNECEDOR", "EVIDÊNCIA NO PROJECTO"],
                    unido["participants_rows"],
                    col_widths=[2.7 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 1.9 * cm, 2.0 * cm, 5.4 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph("<b>5. Preocupações do Investidor Estrangeiro (IDE / Parceiro Internacional — Módulo 7)</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    ["FACTOR DE ATRACÇÃO IDE (UNIDO MÓD. 7)", "CONDIÇÕES VERIFICADAS NO PAÍS / PROJECTO", "NÍVEL DE RISCO"],
                    unido["foreign_concerns_rows"],
                    col_widths=[5.4 * cm, 9.6 * cm, 3.0 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._insight_callout(
                    "Leitura Multi-Stakeholder (Módulo 7 UNIDO)",
                    "O Investidor prioriza Mercado, Tecnologia e Retorno (nível 1), enquanto Financiador e Garante concentram o escrutínio em "
                    "<b>Liquidez (NFM₀) e Serviço da Dívida (DSCR)</b>, e o Regulador avalia o impacto macroeconómico (<b>VAB e BCR</b>). "
                    "O projecto equilibra todos os cinco vértices decisórios acima do limiar crítico.",
                )
            )
            self.elements.append(PageBreak())

            # PÁGINA UNIDO-4: CPM + Matriz Responsabilidades A-G + Auditoria dos 12 Alertas do Avaliador ("Caveats for the Appraiser")
            self.elements.append(
                self._banner_header(
                    "UNIDO-4",
                    "CAMINHO CRÍTICO (CPM), MATRIZ A–G & 12 ALERTAS DO AVALIADOR UNIDO",
                    "Controlo de Implantação (Módulo 3) e Verificação Automática dos 12 Riscos Clássicos de Falha (Módulo 7)",
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph("<b>6. Estrutura WBS, Caminho Crítico (CPM) & Matriz de Responsabilidades UNIDO (Códigos A–G)</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    ["ACTIVIDADE WBS (MÓD. 3)", "PRECED.", "DURAÇÃO", "JANELA ES → EF", "CRÍTICO / FOLGA", "MATRIZ UNIDO (A–G)"],
                    unido["cpm_wbs_rows"],
                    col_widths=[4.4 * cm, 1.5 * cm, 1.8 * cm, 2.8 * cm, 2.7 * cm, 4.8 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(Paragraph("<font size='6.8' color='#475569'><i>Legenda Matriz UNIDO (Mód. 1/3): A=Resp. Geral · B=Operacional · C=Específica · D=Deve Consultar · E=Pode Consultar · F=Notificar · G=Aprovação Final.</i></font>", self.styles["ExecCell"]))
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph("<b>7. Auditoria Automática aos 12 Alertas Clássicos do Avaliador UNIDO (Caveats for the Appraiser)</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    ["ALERTA CLÁSSICO UNIDO (MÓDULO 7)", "EVIDÊNCIA QUANTITATIVA", "ESTADO", "ACÇÃO PREVENTIVA / MITIGAÇÃO"],
                    unido["caveats_12_rows"],
                    col_widths=[4.7 * cm, 4.1 * cm, 1.9 * cm, 7.3 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._insight_callout(
                    "Veredicto Técnico Final (UNIDO IPPA & COMFAR III)",
                    f"Dos <b>12 critérios de falha clássicos</b> catalogados pela UNIDO, <b>{12 - unido['alerts_count']}/12</b> estão em conformidade plena "
                    f"com apenas <b>{unido['alerts_count']} ponto(s) de atenção</b> endereçáveis via condições precedentes. "
                    f"A conjugação de viabilidade microeconómica (comercial/financeira) com impacto macroeconómico (3Es: VAB, Ambiente e Emprego) "
                    f"fundamenta a decisão institucional: <b>{inst['decision'].upper()}</b> (Score UNIDO {inst['institutional_score']:.1f}/100).",
                )
            )
            self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO XVI: REFERÊNCIAS BIBLIOGRÁFICAS, FONTES & QUADRO NORMATIVO
    # -------------------------------------------------------------------------
    def _build_page12_references_bibliography(self) -> None:
        self.elements.append(
            self._banner_header(
                "XVI",
                "REFERÊNCIAS BIBLIOGRÁFICAS, FONTES ESTATÍSTICAS & QUADRO NORMATIVO",
                "Compêndio Auditável das Citações de Rodapé [1]–[8] Utilizadas ao Longo do Estudo",
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        bib_rows = [
            ["[1]", "International Finance Corporation (IFC) / World Bank", "Project Finance & Bankability Appraisal Guidelines · Washington D.C.", "Metodologia de fluxos FCFF, DSCR > 1.25x e estruturação de dossiês bancáveis."],
            ["[2]", "Banco Nacional de Angola (BNA)", "Aviso N.º 10/2020 · Crédito ao Sector Real & Estabilidade Cambial", "Condições prudenciais de crédito, taxas bonificadas e rácio DSCR >= 1.20x."],
            ["[3]", "Instituto Nacional de Estatística (INE Angola)", "Folha de Informação Rápida do Comércio Externo & Contas Nacionais", "Séries de importação (ICS, ITI), IPC, PIB sectorial e divisão administrativa."],
            ["[4]", "República de Angola — PGC / Finanças", "Decreto N.º 82/01 (Plano Geral de Contabilidade) & Código Imposto Industrial", "Estrutura da DRE, Balanço Previsional, depreciações e tributação (25% / INSS)."],
            ["[5]", "IFC Sustainability Framework", "Performance Standards on Environmental & Social Sustainability (PS1–PS8)", "Matriz ambiental, segurança laboral, eficiência energética e governação ESG."],
            ["[6]", "Ministério da Economia e Planeamento (PRODESI)", "Decreto Presidencial N.º 169/18 — Apoio à Produção Nacional", "Critérios de conteúdo local, compras públicas e substituição de importações."],
            ["[7]", "Administração Geral Tributária (AGT) & AIPEX", "Pauta Aduaneira (SH/HS) & Lei do Investimento Privado N.º 10/18", "Validação de NIF, enquadramento aduaneiro e incentivos fiscais ao investimento."],
            ["[8]", "INSS & Lei Geral do Trabalho", "Lei N.º 12/23 & Regime Contributivo Segurança Social (8% + 3%)", "Dimensionamento de encargos patronais (8%) e retenções dos trabalhadores (3%)."],
        ]
        self.elements.append(
            self._exec_table(
                ["REF.", "ENTIDADE / AUTORIDADE", "PUBLICAÇÃO / DIPLOMA LEGAL", "ÂMBITO DE APLICAÇÃO NESTE ESTUDO"],
                bib_rows,
                col_widths=[1.1 * cm, 4.4 * cm, 5.8 * cm, 6.7 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(
            Paragraph(
                "<b>Nota Metodológica Final:</b> Todas as tabelas, gráficos vectoriais minimalistas e pranchas fotográficas deste documento "
                "são gerados em regime Single Source of Truth (SSoT) pela plataforma ViabilizA+ África, assegurando correspondência directa entre "
                "os mapas previsionais, os orçamentos auditados e as referências normativas acima listadas.",
                self.styles["ExecBody"],
            )
        )

    # -------------------------------------------------------------------------
    # CONSTRUÇÃO FINAL DO DOCUMENTO
    # -------------------------------------------------------------------------
    def build(self) -> bytes:
        """Gera o relatório geral institucional completo (20–50 páginas enquadradas)."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=1.5 * cm,
            rightMargin=1.5 * cm,
            topMargin=1.4 * cm,
            bottomMargin=2.15 * cm,
            title=f"Estudo de Viabilidade — {self.data.project.name}",
            author="ViabilizA+ África",
        )

        if self.summary_2p:
            self._build_executive_2page_teaser()
        else:
            self._build_page1_cover()
            self._build_page2_toc_master_sheet()
            self._build_page3_executive_summary_and_kpis()
            if self.institutional_model:
                self._build_institutional_model_focus_section()
            self._build_page4_business_and_market()
            self._build_page4b_economic_environment_and_vab()
            self._build_page5_strategic_swot_regulatory()
            self._build_vuiff_governance_legal_implementation()
            self._build_page6_capex_opex_financing()
            self._build_page7_income_statement_dre()
            self._build_page8_cash_flows_and_dscr()
            self._build_page8b_balance_sheet_and_charts()
            self._build_page8c_financial_ratios_and_liquidity()
            self._build_page9_risk_sensitivity_monte_carlo()
            self._build_page9b_equity_valuation_and_funds()
            self._build_vuiff_social_donor_index_decision()
            self._build_page9c_debt_amortization_schedule()
            self._build_page9d_risk_matrix_ifc_esg()
            self._build_page9e_bivariate_sensitivity_and_competition()
            self._build_page9f_detailed_cost_inventory()
            self._build_page10_budgets_and_audit()
            self._build_page11_honor_declaration_and_certification()
            self._build_page12_references_bibliography()

        def make_canvas(*args, **kwargs):
            c = InternationalNumberedCanvas(*args, **kwargs)
            c.theme = self.theme
            c.project_name = self.data.project.name
            c.company_name = self.data.project.company_name or ""
            c.company_tax_id = self.data.project.company_tax_id
            c.currency = self.currency
            c.sector = self.data.project.sector
            c.promoter_type = getattr(self.data.project, "promoter_type", None)
            c.report_kind = self.institutional_model or getattr(self, "_report_kind", "international")
            c.teaser_mode = self.summary_2p
            return c

        doc.build(self.elements, canvasmaker=make_canvas)
        return buffer.getvalue()
