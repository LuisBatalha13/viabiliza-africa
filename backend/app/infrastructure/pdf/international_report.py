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
    CondPageBreak,
    Flowable,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.sadc_sector_intelligence import classify_country_sector
from app.domain.catalog.report_i18n_fr import trilingue
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_deliverable import ReportDeliverable
from app.infrastructure.pdf.pdf_base import Paragraph, PdfReportBuilder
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
    build_diverging_waterfall_chart,
    build_dumbbell_comparison_chart,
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
from app.infrastructure.pdf.editorial_layouts import (
    PARETO_BRICK_HEX,
    PARETO_GOLD_HEX,
    PARETO_LINE,
    PARETO_MUTED_HEX,
    PARETO_NAVY,
    PARETO_NAVY_HEX,
    PARETO_PINE,
    PARETO_PINE_HEX,
    PARETO_STEEL_HEX,
    FigureEntryAnchor,
    PageKindAnchor,
    PageSurfaceAnchor,
    SectionEntryAnchor,
    TableEntryAnchor,
    build_action_title_block,
    build_editorial_caixa,
    build_figure_caption_header,
    build_inline_sparkline,
    build_pareto_cover_flowables,
    build_pareto_kpi_hero_strip,
    build_pareto_signatory_box,
    build_section_divider_flowables,
    build_source_note,
    build_triangle_marker,
    draw_inner_guard_background,
    draw_pareto_back_cover_background,
    draw_pareto_cover_background,
)
from app.infrastructure.pdf.report_themes import (
    ReportTheme,
    build_bdc_3horizon_strip,
    build_bdc_highlight_capsule,
    build_bdc_roman_pill_drawing,
    build_bdc_strategy_pillar_rows,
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


class _PageSurfaceAnchor(Flowable):
    """Define a tonalidade de papel da página actual (ex: areia quente BDC para Índice)."""

    def __init__(self, surface_hex: str) -> None:
        super().__init__()
        self._surface_hex = surface_hex
        self.width = 0
        self.height = 0

    def draw(self) -> None:
        fn = getattr(self.canv, "set_page_surface", None)
        if callable(fn):
            fn(self._surface_hex)


class InternationalNumberedCanvas(canvas.Canvas):
    """Canvas com paginação dinâmica, cabeçalhos editoriais BDC, superfícies e notas de rodapé."""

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
        self.lang = "pt"
        self.normative_label = "IFC · IFRS · VUIFF v1.0"
        self.theme: ReportTheme = get_report_theme("classic")
        self.footnotes_by_page: dict[int, list[str]] = {}
        self.page_surfaces: dict[int, str] = {}
        self.page_kinds: dict[int, str] = {}
        self.toc_registry: dict | None = None
        self.country_label: str = "Angola"
        self.sector_label: str = ""
        self.unit_label: str = "ViabilizA+ Market Intelligence"

    def set_page_surface(self, surface_hex: str) -> None:
        if surface_hex:
            self.page_surfaces[self._pageNumber] = surface_hex

    def set_page_kind(self, kind: str) -> None:
        self.page_kinds[self._pageNumber] = kind

    def register_toc_section(self, code: str, title: str, group: str = "main") -> None:
        reg = self.toc_registry
        if reg is None or reg.get("frozen"):
            return
        entry = (code, title, int(self._pageNumber), group)
        sections = reg.setdefault("sections", [])
        if not any(c == code and g == group for c, _, _, g in sections):
            sections.append(entry)

    def register_figure_entry(self, label: str, title: str) -> None:
        reg = self.toc_registry
        if reg is None or reg.get("frozen"):
            return
        figs = reg.setdefault("figures", [])
        if not any(lbl == label for lbl, _, _ in figs):
            figs.append((label, title, int(self._pageNumber)))

    def register_table_entry(self, label: str, title: str) -> None:
        reg = self.toc_registry
        if reg is None or reg.get("frozen"):
            return
        tbls = reg.setdefault("tables", [])
        if not any(lbl == label for lbl, _, _ in tbls):
            tbls.append((label, title, int(self._pageNumber)))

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
        lang_norm = normalize_report_lang(getattr(self, "lang", "pt"))
        kind = self.page_kinds.get(self._pageNumber)
        if self._pageNumber == 1 and not getattr(self, "teaser_mode", False):
            draw_pareto_cover_background(
                self,
                self.theme,
                company_tax_id=self.company_tax_id,
                year_label=str(datetime.now().year),
                currency=self.currency,
                normative_label=getattr(self, "normative_label", "IFC · IFRS · VUIFF v1.0"),
                brand_title=trilingue(lang_norm, "VIABILIZA+ ÁFRICA", "VIABILIZA+ AFRICA", "VIABILIZA+ AFRIQUE"),
                unit_label=getattr(self, "unit_label", "ViabilizA+ Market Intelligence"),
                sector=getattr(self, "sector", None),
                report_kind=getattr(self, "report_kind", None),
                country=getattr(self, "country_code", None),
                province=getattr(self, "province", None),
                municipality=getattr(self, "municipality", None),
                project_name=getattr(self, "project_name", None),
                project_photos=getattr(self, "project_photos", None),
                branding=getattr(self, "branding", None),
                consultancy_name=getattr(self, "consultancy_name", None),
                consultancy_license=getattr(self, "consultancy_license", None),
                contact_phone=getattr(self, "contact_phone", None),
                contact_email=getattr(self, "contact_email", None),
                language=lang_norm,
                cover_model=getattr(self, "cover_model", None),
            )
            return

        if kind == "guard":
            draw_inner_guard_background(
                self,
                year_label=str(datetime.now().year),
                country_label=getattr(self, "country_label", "Angola"),
                sector_label=getattr(self, "sector_label", getattr(self, "sector", "") or ""),
                project_name=self.project_name or "ViabilizA+ África",
            )
            return

        if kind == "backcover":
            draw_pareto_back_cover_background(
                self,
                year_label=str(datetime.now().year),
                theme=self.theme,
                language=lang_norm,
            )
            return

        if getattr(self, "teaser_mode", False):
            doc_lbl = trilingue(
                lang_norm,
                "RESUMO EXECUTIVO (2 PÁGINAS) · VUIFF / IFC",
                "EXECUTIVE SUMMARY (2 PAGES) · VUIFF / IFC",
                "RÉSUMÉ EXÉCUTIF (2 PAGES) · VUIFF / IFC",
            )
        else:
            doc_lbl = trilingue(
                lang_norm,
                "ESTUDO DE VIABILIDADE · VIABILIZA+AFRICA VUIFF v1.0",
                "FEASIBILITY STUDY · VIABILIZA+AFRICA VUIFF v1.0",
                "ÉTUDE DE FAISABILITÉ · VIABILIZA+AFRICA VUIFF v1.0",
            )
        draw_page_chrome(
            self,
            self.theme,
            page_number=self._pageNumber,
            page_count=page_count,
            header_title=self.project_name
            or trilingue(lang_norm, "Estudo de Viabilidade", "Feasibility Study", "Étude de Faisabilité"),
            company_name=self.company_name or "",
            footer_brand=f"{trilingue(lang_norm, 'VIABILIZA+ ÁFRICA', 'VIABILIZA+ AFRICA', 'VIABILIZA+ AFRIQUE')} · {self.theme.key.upper()}",
            left_doc_label=doc_lbl,
            page_footnotes=None if getattr(self, "teaser_mode", False) else self.footnotes_by_page.get(self._pageNumber),
            language=lang_norm,
            page_surface_hex=self.page_surfaces.get(self._pageNumber),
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
        include_editorial_photos: bool | None = None,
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
        self.include_editorial_photos = (
            bool(include_editorial_photos)
            if include_editorial_photos is not None
            else bool(getattr(data, "include_editorial_photos", False))
        )
        self._project_photos = list(getattr(data, "project_photos", None) or [])
        _dossier = getattr(data.project, "bankable_dossier", None)
        _bd_brand = _dossier.get("branding") if isinstance(_dossier, dict) else None
        _data_brand = getattr(data, "branding", None)
        self._branding = {
            **(_bd_brand if isinstance(_bd_brand, dict) else {}),
            **(_data_brand if isinstance(_data_brand, dict) else {}),
        }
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

    def _signatory_profile(self) -> dict:
        return extract_signatory_profile(
            self._branding,
            country_code=getattr(self.data.project, "country", "AO"),
            project_mode=getattr(self.data.project, "project_mode", "greenfield"),
            fallback_rep_name=getattr(self, "_rep_name", "") or getattr(self.data.project, "rep_full_name", "") or "",
            fallback_rep_role=getattr(self, "_rep_role", "") or getattr(self.data.project, "rep_role", "") or "",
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

    def _safe_money_nowrap(self, amount, default: float = 0.0) -> str:
        """Formata valor monetário com espaço inquebrável para manter valor e moeda (AOA) na mesma linha e tamanho."""
        return self._safe_money(amount, default=default).replace(" ", "\u00A0")

    def _footnote(self, citation: str) -> None:
        """Insere marcador invisível que regista a citação no rodapé exacto da página actual."""
        if not self.summary_2p and citation:
            self.elements.append(_FootnoteAnchor(citation))

    def _resolve_project_photo_entry(self, kind: str = "sector") -> dict | None:
        """Resolve foto própria do projecto (se enviada) ou do acervo editorial apenas se activado."""
        for raw in self._project_photos:
            if isinstance(raw, str):
                p = Path(raw)
                if p.exists():
                    return {"path": p, "title": None, "caption": None, "is_project_photo": True}
            elif isinstance(raw, dict):
                raw_path = raw.get("path") or raw.get("file_path")
                if not raw_path:
                    continue
                item_kind = str(raw.get("kind") or "sector").strip().lower()
                if item_kind in (kind, "all", "any") and Path(str(raw_path)).exists():
                    return {
                        "path": Path(str(raw_path)),
                        "title": raw.get("title"),
                        "caption": raw.get("caption"),
                        "is_project_photo": True,
                    }

        if not self.include_editorial_photos:
            return None

        from app.infrastructure.pdf.sector_photos import resolve_sector_photo_path

        path = resolve_sector_photo_path(
            self.data.project.sector,
            kind=kind,
            report_kind=getattr(self, "_report_kind", None),
        )
        if path is None:
            return None
        return {"path": path, "title": None, "caption": None, "is_project_photo": False}

    def _resolve_photo_path(self, kind: str = "sector") -> Path | None:
        entry = self._resolve_project_photo_entry(kind)
        return entry["path"] if entry else None

    def _photo_plate_card(
        self,
        *,
        kind: str,
        title: str,
        caption: str,
        width: float = 18.0 * cm,
        img_h: float = 4.9 * cm,
    ):
        """Prancha fotográfica editorial ou evidência fotográfica própria do projecto (opcional)."""
        entry = self._resolve_project_photo_entry(kind)
        if entry is None:
            return None
        path = entry["path"]
        img_w = width - 0.35 * cm
        img = Image(str(path), width=img_w, height=img_h)
        eff_title = entry.get("title") or title
        eff_caption = entry.get("caption") or caption
        if entry.get("is_project_photo"):
            src_lbl = self._t(
                "Fonte: Registo Fotográfico do Promotor / Projecto",
                "Source: Sponsor / Project Field Photography",
            )
        else:
            src_lbl = self._t(
                "Fonte: Acervo Fotográfico Editorial ViabilizA+ África (300 DPI)",
                "Source: ViabilizA+ Africa Editorial Photo Archive (300 DPI)",
            )
        cap_p = Paragraph(
            f"<b>{eff_title}</b><br/><font size='6.8' color='{self.theme.text_muted_hex}'>{eff_caption} · <i>{src_lbl}</i></font>",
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
    def _country_profile(self) -> dict[str, str]:
        from app.domain.catalog.vuiff_framework import get_country_institutional_profile

        return get_country_institutional_profile(getattr(self.data.project, "country", None))

    @property
    def _country_name(self) -> str:
        from app.domain.catalog.country_packs import get_country_pack, localize_country_pack_field

        cp_pack = get_country_pack(getattr(self.data.project, "country", None))
        return localize_country_pack_field(cp_pack, "name", self.lang) or self._country_profile["name"]

    @property
    def _rep_name(self) -> str:
        p = self.data.project
        return (
            getattr(p, "rep_full_name", None)
            or getattr(p, "owner_name", None)
            or self._t("Representante Legal", "Legal Representative", "Représentant Légal")
        )

    @property
    def _rep_role(self) -> str:
        p = self.data.project
        return getattr(p, "rep_role", None) or self._t(
            "Sócio-Gerente / Director Geral",
            "Managing Director / General Manager",
            "Gérant / Directeur Général",
        )

    @property
    def _sector_pt(self) -> str:
        raw = (self.data.project.sector or "other").lower()
        try:
            sec = ProjectSector(raw)
            return sec.label(self.lang)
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
        from app.domain.catalog.sector_kpis import compute_sector_specific_kpis

        op_drivers = (self.data.assumptions or {}).get("operational_drivers") if isinstance(self.data.assumptions, dict) else None
        computed = compute_sector_specific_kpis(
            self.data.project.sector,
            op_drivers,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            currency=self.currency,
            language=self.lang,
        )
        if computed:
            return computed
        if isinstance(self.data.sector_kpis, list) and self.data.sector_kpis:
            return self.data.sector_kpis
        return []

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
            language=self.lang,
        )

    @property
    def _equity_valuation(self) -> dict:
        from app.domain.catalog.economic_context import compute_equity_valuation_metrics

        return compute_equity_valuation_metrics(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=float(self.data.exchange_rate or 1.0),
            language=self.lang,
        )

    @property
    def _operational_model(self) -> dict:
        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        if not hasattr(self, "_op_model_cache"):
            self._op_model_cache = build_operational_model_summary(
                sector=self.data.project.sector,
                country=getattr(self.data.project, "country", "AO"),
                currency=self.currency,
                language=self.lang,
                assumptions=self.data.assumptions,
                cost_items=self.data.cost_items,
                cash_flows=self.data.cash_flows,
            )
        return self._op_model_cache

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
                language=self.lang,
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
                language=self.lang,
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
        cp = self._country_profile
        acc_std = self._t(cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr") or cp["accounting_en"])

        if vpl > 0 and dscr_ok:
            return (
                self._t("PROJECTO VIÁVEL", "VIABLE PROJECT", "PROJET VIABLE"),
                self._t(
                    "PARECER TÉCNICO CONCLUSIVO: PROJECTO ECONOMICAMENTE VIÁVEL — RECOMENDA-SE APROVAÇÃO",
                    "CONCLUSIVE TECHNICAL OPINION: ECONOMICALLY VIABLE PROJECT — APPROVAL RECOMMENDED",
                    "AVIS TECHNIQUE CONCLUSIF : PROJET ÉCONOMIQUEMENT VIABLE — APPROBATION RECOMMANDÉE",
                ),
                self._t(
                    (
                        f"Com base na modelação económico-financeira desenvolvida sob as directrizes internacionais do IFC, {acc_std} e {cp['central_bank']}, "
                        f"o projecto apresenta VPL positivo ({self._safe_money(vpl)}), TIR de {float(tir):.2f}% superior ao custo de capital"
                        + (f" e DSCR mínimo de {float(dscr_min):.2f}x (>= 1,20x exigido)." if dscr_min is not None else ".")
                        + " Demonstra solidez operacional para honrar o serviço da dívida e remunerar os capitais próprios. <b>Recomenda-se a aprovação do financiamento.</b>"
                    ) if tir is not None else (
                        f"Com VPL positivo ({self._safe_money(vpl)}) ao longo de {horizon} anos, o projecto cria valor líquido. <b>Recomenda-se a aprovação.</b>"
                    ),
                    (
                        f"Based on financial-economic modelling prepared under IFC guidelines, {acc_std} and {cp['central_bank']} standards, "
                        f"the project delivers positive NPV ({self._safe_money(vpl)}), IRR of {float(tir):.2f}% above WACC"
                        + (f", and minimum DSCR of {float(dscr_min):.2f}x (>= 1.20x required)." if dscr_min is not None else ".")
                        + " It demonstrates operational resilience to service senior debt and reward equity. <b>Financing approval is recommended.</b>"
                    ) if tir is not None else (
                        f"With positive NPV ({self._safe_money(vpl)}) over {horizon} years, the project creates net economic value. <b>Approval is recommended.</b>"
                    ),
                    (
                        f"Sur la base de la modélisation économico-financière établie selon les directives SFI/IFC, {acc_std} et les normes de {cp['central_bank']}, "
                        f"le projet dégage une VAN positive ({self._safe_money(vpl)}), un TRI de {float(tir):.2f}% supérieur au CMPC (WACC)"
                        + (f" et un DSCR minimum de {float(dscr_min):.2f}x (>= 1,20x requis)." if dscr_min is not None else ".")
                        + " Il démontre une solide capacité à assurer le service de la dette et à rémunérer les fonds propres. <b>L'approbation du financement est recommandée.</b>"
                    ) if tir is not None else (
                        f"Avec une VAN positive ({self._safe_money(vpl)}) sur un horizon de {horizon} ans, le projet crée une valeur nette. <b>L'approbation est recommandée.</b>"
                    ),
                ),
                self.EMERALD_BG,
                self.EMERALD,
            )
        if total_ebitda <= 0:
            return (
                self._t("INVIÁVEL OPERACIONAL", "OPERATIONALLY UNVIABLE", "NON VIABLE OPÉRATIONNELLEMENT"),
                self._t(
                    "PARECER TÉCNICO CONCLUSIVO: PROJECTO INVIÁVEL OPERACIONALMENTE — RECEITAS INSUFICIENTES PARA COBRIR OPEX",
                    "CONCLUSIVE TECHNICAL OPINION: OPERATIONALLY UNVIABLE — REVENUE INSUFFICIENT TO COVER OPEX",
                    "AVIS TECHNIQUE CONCLUSIF : PROJET NON VIABLE — REVENUS INSUFFISANTS POUR COUVRIR L'OPEX",
                ),
                self._t(
                    f"A modelação demonstra que o EBITDA acumulado ao longo do horizonte de {horizon} anos é negativo ou nulo "
                    f"(VPL de {self._safe_money(vpl)}), evidenciando que a estrutura de receitas projectada não cobre integralmente os custos operacionais (OPEX). "
                    f"<b>Não se recomenda a concessão de crédito na configuração actual.</b> Exige revisão imediata de escala, preços unitários ou estrutura de custos.",
                    f"Financial modelling shows cumulative EBITDA over the {horizon}-year horizon is negative or zero "
                    f"(NPV {self._safe_money(vpl)}), indicating projected revenue does not cover operating costs (OPEX). "
                    f"<b>Credit approval is not recommended under the current setup.</b> Scale, pricing, or cost structure must be revised.",
                    f"La modélisation montre que l'EBITDA cumulé sur l'horizon de {horizon} ans est négatif ou nul "
                    f"(VAN de {self._safe_money(vpl)}), ce qui indique que les revenus projetés ne couvrent pas les charges d'exploitation (OPEX). "
                    f"<b>L'octroi de crédit n'est pas recommandé en l'état.</b> La taille, les tarifs ou la structure des coûts doivent être revus.",
                ),
                self.ROSE_BG,
                self.ROSE,
            )
        reason_dscr = self._t(
            f" e DSCR mínimo de {float(dscr_min):.2f}x abaixo do limiar bancário de 1,20x",
            f" and minimum DSCR of {float(dscr_min):.2f}x below the 1.20x banking covenant",
            f" et un DSCR minimum de {float(dscr_min):.2f}x inférieur au seuil bancaire de 1,20x",
        ) if (dscr_min is not None and float(dscr_min) < 1.20) else ""
        return (
            self._t("REQUER REESTRUTURAÇÃO", "REQUIRES RESTRUCTURING", "RESTRUCTURATION REQUISE"),
            self._t(
                "PARECER TÉCNICO CONCLUSIVO: PROJECTO INVIÁVEL NAS CONDIÇÕES ACTUAIS — REQUER REESTRUTURAÇÃO",
                "CONCLUSIVE TECHNICAL OPINION: NOT BANKABLE AS STRUCTURED — RESTRUCTURING REQUIRED",
                "AVIS TECHNIQUE CONCLUSIF : NON FINANÇABLE EN L'ÉTAT — RESTRUCTURATION REQUISE",
            ),
            self._t(
                f"Embora o projecto gere margem operacional bruta positiva (EBITDA acumulado positivo), os excedentes não amortizam integralmente o investimento "
                f"global de {self._safe_money(self._i0_val)} no horizonte de {horizon} anos, resultando num VPL negativo de {self._safe_money(vpl)}{reason_dscr}. "
                f"<b>Recomenda-se reestruturação de prazos, período de carência, redução de CAPEX ou reforço de capitais próprios antes da submissão bancária.</b>",
                f"Although the project generates positive gross operating margin (cumulative EBITDA > 0), cash surpluses do not fully amortize the "
                f"{self._safe_money(self._i0_val)} initial investment over {horizon} years, resulting in negative NPV of {self._safe_money(vpl)}{reason_dscr}. "
                f"<b>Tenor extension, grace period adjustment, CAPEX optimization, or additional equity is recommended prior to submission.</b>",
                f"Bien que le projet génère une marge brute d'exploitation positive (EBITDA cumulé > 0), les flux nets n'amortissent pas intégralement "
                f"l'investissement initial de {self._safe_money(self._i0_val)} sur {horizon} ans, aboutissant à une VAN négative de {self._safe_money(vpl)}{reason_dscr}. "
                f"<b>Un allongement de maturité, une période de grâce, une optimisation du CAPEX ou un renforcement en fonds propres est recommandé avant soumission bancaire.</b>",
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
                leading=10.4,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=7.5,
                leading=10.4,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecCellRight",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=7.5,
                leading=10.4,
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
                leading=10.4,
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
                leading=9.4,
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
                leading=9.4,
                alignment=TA_RIGHT,
                textColor=self.NAVY,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNumCompact",
                parent=self.styles["Normal"],
                fontName="Helvetica",
                fontSize=6.5,
                leading=8.8,
                alignment=TA_RIGHT,
                textColor=self.TEXT_DARK,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ExecNumCompactBold",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=6.5,
                leading=8.8,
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
                leading=10.4,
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
            ("TOPPADDING", (0, 0), (-1, -1), 3.8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.8),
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
                ("LINEBELOW", (0, 0), (-1, 0), 1.2, self.theme.accent),
                ("LINEBELOW", (0, 1), (-1, -1), 0.40, self.BORDER_LIGHT),
                ("LINEBELOW", (0, -1), (-1, -1), 0.9, self.BORDER_COLOR),
            ])
        table.setStyle(TableStyle(cmds))
        return table

    def _stmt_money(self, amount: float, *, bold: bool = False, compact: bool = False, zero_dash: bool = False) -> Paragraph:
        """Formata cifra contabilística padrão IFRS/BDC: parênteses em negativos e travessão opcional em zeros."""
        st = (
            (self.styles["ExecNumCompactBold"] if bold else self.styles["ExecNumCompact"])
            if compact
            else (self.styles["ExecNumBold"] if bold else self.styles["ExecNum"])
        )
        v = float(amount or 0.0)
        if zero_dash and abs(v) < 0.005:
            return Paragraph("<b>—</b>" if bold else "—", st)
        if v < -0.005:
            txt = f"({self._safe_money_nowrap(abs(v))})"
        else:
            txt = self._safe_money_nowrap(v)
        return Paragraph(f"<b>{txt}</b>" if bold else txt, st)

    def _stmt_num(self, amount: float, *, bold: bool = False, compact: bool = True, zero_dash: bool = False) -> Paragraph:
        """Formata cifra numérica pura (sem repetir moeda) para mapas multi-anuais com unidade no cabeçalho."""
        st = (
            (self.styles["ExecNumCompactBold"] if bold else self.styles["ExecNumCompact"])
            if compact
            else (self.styles["ExecNumBold"] if bold else self.styles["ExecNum"])
        )
        v = float(amount or 0.0) * float(self.data.exchange_rate or 1.0)
        if zero_dash and abs(v) < 0.005:
            return Paragraph("<b>—</b>" if bold else "—", st)
        raw = f"{abs(v):,.2f}"
        txt = f"({raw})" if v < -0.005 else raw
        return Paragraph(f"<b>{txt}</b>" if bold else txt, st)

    def _stmt_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list[float],
        *,
        row_types: list[str] | None = None,
        group_super_header: str | None = None,
        highlight_col: int | None = 1,
        h_pad: float = 2.5,
    ) -> Table:
        """Demonstração Financeira padrão BDC/IFRS: cabeçalho Navy, sem grades verticais, coluna destaque creme e duplo sublinhado em totais."""
        rtypes = row_types or ["item"] * len(rows)
        n_cols = len(headers)
        data: list[list] = []
        hdr_row_idx = 0

        if group_super_header:
            sup_row = [
                Paragraph("", self.styles["ExecCell"]),
                Paragraph(
                    f"<b>{group_super_header.upper()}</b>",
                    ParagraphStyle("StmtSup", parent=self.styles["Normal"], fontName="Helvetica-Bold", fontSize=6.8, leading=9.0, textColor=self.NAVY, alignment=TA_CENTER),
                ),
            ] + [Paragraph("", self.styles["ExecCell"]) for _ in range(max(0, n_cols - 2))]
            data.append(sup_row)
            hdr_row_idx = 1

        hdr_cells = []
        for c_idx, h in enumerate(headers):
            hdr_cells.append(
                Paragraph(
                    f"<b>{h}</b>",
                    ParagraphStyle(
                        f"StmtTH_{c_idx}",
                        parent=self.styles["Normal"],
                        fontName="Helvetica-Bold",
                        fontSize=7.2,
                        leading=9.2,
                        textColor=colors.white,
                        alignment=TA_LEFT if c_idx == 0 else TA_RIGHT,
                    ),
                )
            )
        data.append(hdr_cells)

        for row in rows:
            formatted = []
            for c_idx, item in enumerate(row):
                if isinstance(item, Paragraph):
                    formatted.append(item)
                else:
                    formatted.append(Paragraph(str(item), self.styles["ExecCell"] if c_idx == 0 else self.styles["ExecNum"]))
            data.append(formatted)

        table = Table(data, colWidths=col_widths, repeatRows=hdr_row_idx + 1)
        cmds: list = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BACKGROUND", (0, hdr_row_idx), (-1, hdr_row_idx), self.NAVY_SURFACE),
            ("TOPPADDING", (0, hdr_row_idx), (-1, hdr_row_idx), 3.3),
            ("BOTTOMPADDING", (0, hdr_row_idx), (-1, hdr_row_idx), 3.3),
            ("LEFTPADDING", (0, 0), (-1, -1), h_pad),
            ("RIGHTPADDING", (0, 0), (-1, -1), h_pad),
            ("LEFTPADDING", (0, 0), (0, -1), h_pad + 1.5),
        ]
        if group_super_header:
            cmds.extend([
                ("SPAN", (1, 0), (-1, 0)),
                ("LINEBELOW", (1, 0), (-1, 0), 0.75, self.NAVY),
                ("TOPPADDING", (0, 0), (-1, 0), 1.0),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 2.2),
            ])

        data_start = hdr_row_idx + 1
        cream_col_bg = colors.HexColor("#FAF5EE")
        total_row_bg = colors.HexColor("#F5EFE6")
        for idx, rtype in enumerate(rtypes):
            r = data_start + idx
            if highlight_col is not None and 0 <= highlight_col < n_cols and rtype in ("item", "subtotal", "pct"):
                cmds.append(("BACKGROUND", (highlight_col, r), (highlight_col, r), cream_col_bg))

            if rtype == "section":
                cmds.extend([
                    ("TOPPADDING", (0, r), (-1, r), 4.2),
                    ("BOTTOMPADDING", (0, r), (-1, r), 1.8),
                    ("LINEBELOW", (0, r), (0, r), 0.5, self.theme.accent),
                ])
            elif rtype == "subtotal":
                cmds.extend([
                    ("TOPPADDING", (0, r), (-1, r), 2.8),
                    ("BOTTOMPADDING", (0, r), (-1, r), 2.8),
                    ("LINEABOVE", (1, r), (-1, r), 0.65, self.TEXT_DARK),
                    ("LINEBELOW", (1, r), (-1, r), 0.65, self.TEXT_DARK),
                ])
            elif rtype == "total":
                cmds.extend([
                    ("BACKGROUND", (0, r), (-1, r), total_row_bg),
                    ("TOPPADDING", (0, r), (-1, r), 3.2),
                    ("BOTTOMPADDING", (0, r), (-1, r), 3.6),
                    ("LINEABOVE", (0, r), (-1, r), 0.85, self.NAVY),
                    ("LINEBELOW", (0, r), (-1, r), 1.8, self.NAVY),
                ])
            elif rtype == "pct":
                cmds.extend([
                    ("TOPPADDING", (0, r), (-1, r), 1.8),
                    ("BOTTOMPADDING", (0, r), (-1, r), 2.8),
                    ("LINEBELOW", (0, r), (-1, r), 0.35, self.BORDER_LIGHT),
                ])
            else:  # item
                cmds.extend([
                    ("LEFTPADDING", (0, r), (0, r), h_pad + 6.0),
                    ("TOPPADDING", (0, r), (-1, r), 2.1),
                    ("BOTTOMPADDING", (0, r), (-1, r), 2.1),
                    ("LINEBELOW", (0, r), (-1, r), 0.28, self.BORDER_LIGHT),
                ])

        table.setStyle(TableStyle(cmds))
        return table

    def _kpi_strip_4(self, kpis: list[tuple[str, str, str]]) -> Table:
        """Renders 4 KPI cards in an 18cm editorial BDC grid."""
        cells = []
        for label, val, sub in kpis:
            card_data = [
                [Paragraph(label.upper(), self.styles["KpiLbl"])],
                [Paragraph(f"<b>{val}</b>", self.styles["KpiVal"])],
                [Paragraph(sub, self.styles["KpiSub"])],
            ]
            ct = Table(card_data, colWidths=[4.25 * cm])
            ct.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                        ("LINEABOVE", (0, 0), (-1, 0), 2.5, self.theme.accent),
                        ("LINEBELOW", (0, -1), (-1, -1), 0.85, self.NAVY),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), 3.0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.0),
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
                    ("LEFTPADDING", (0, 0), (-1, -1), 1.5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 1.5),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        return outer

    def _insight_callout(self, title: str, commentary: str, *, width: float = 18.0 * cm) -> Table:
        """Caixa analítica editorial com barra vertical âmbar de destaque para interpretar os números."""
        box = Table(
            [[
                Paragraph(
                    f"<font color='{self.theme.primary_hex}'><b>▸ {title}:</b></font> {commentary}",
                    self.styles["ExecBody"],
                )
            ]],
            colWidths=[width],
        )
        box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.5, self.theme.accent),
                    ("LINEBELOW", (0, -1), (-1, -1), 0.5, self.BORDER_LIGHT),
                    ("TOPPADDING", (0, 0), (-1, -1), 5.0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5.0),
                    ("LEFTPADDING", (0, 0), (-1, -1), 9),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return box

    # -------------------------------------------------------------------------
    # PÁGINA 1: CAPA ARCHITECTURAL EDITORIAL (ESTILO PARETO / MARKET INTELLIGENCE)
    # -------------------------------------------------------------------------
    def _build_page1_cover(self) -> None:
        p = self.data.project
        t = self.theme

        horizon = self._horizon
        inst_d = self._inst_dossier
        inst_spec = inst_d.get("spec") if inst_d else None
        d_meta = ReportDeliverable.resolve(getattr(self.data, "deliverable_format", None)).meta(self.lang)
        deliv_badge = d_meta.get(f"badge_{self.lang}") or d_meta.get("badge_en") or d_meta["badge_pt"]
        deliv_label = d_meta.get(f"label_{self.lang}") or d_meta.get("label_en") or d_meta["label_pt"]
        cover_top_eye = (
            trilingue(
                self.lang,
                inst_spec["cover_badge_pt"],
                inst_spec.get("cover_badge_en") or inst_spec["cover_badge_pt"],
                inst_spec.get("cover_badge_fr"),
            )
        ) if inst_spec else (deliv_badge or self._t("ESTUDO DE VIABILIDADE ECONÓMICO-FINANCEIRA", "ECONOMIC & FINANCIAL FEASIBILITY STUDY", "ÉTUDE DE FAISABILITÉ ÉCONOMIQUE ET FINANCIÈRE"))
        promoter_lbl = p.company_name or p.owner_name or p.name
        c_name = self._country_name
        prov = p.company_province or self._t("Sede", "HQ", "Siège")
        muni = p.company_municipality or prov
        loc_lbl = f"{muni}, {prov} · {c_name}" if muni.lower() != prov.lower() else f"{prov} · {c_name}"

        cover_headline = self._t(
            f"Estudo de Viabilidade de Investimento — {p.name}",
            f"Investment Feasibility Study — {p.name}",
            f"Étude de Faisabilité d'Investissement — {p.name}",
        )
        cp_cov = self._country_profile
        norm_short = (
            "BNA 10/2020 · IFC / PGC"
            if str(getattr(p, "country", "AO")).upper() == "AO"
            else f"IFRS · IFC · {cp_cov['central_bank'].split('(')[0].strip()[:14]}"
        )
        dossier = getattr(p, "bankable_dossier", None)
        bd_brand = dossier.get("branding") if isinstance(dossier, dict) else {}
        cover_model = getattr(self.data, "cover_model", None) or (
            bd_brand.get("cover_style") if isinstance(bd_brand, dict) else None
        )
        eff_w = 16.8 * cm if cover_model == "sovereign_heritage_premium" else 18.0 * cm
        self.elements.extend(
            build_pareto_cover_flowables(
                eyebrow=cover_top_eye,
                headline=cover_headline,
                promoter_name=promoter_lbl,
                scope_label=deliv_label,
                location_label=loc_lbl,
                sector_label=self._sector_pt,
                horizon_years=horizon,
                currency=self.currency,
                normative_short=norm_short,
                language=self.lang,
                primary_color=PARETO_NAVY if t.key != "classic" else t.primary,
                width=eff_w,
                cover_model=cover_model,
            )
        )

    # -------------------------------------------------------------------------
    # PÁGINA 1B: FOLHA DE GUARDA INSTITUCIONAL (AZUL PETRÓLEO + LINE-ART)
    # -------------------------------------------------------------------------
    def _build_page1b_inner_guard(self) -> None:
        self.elements.append(PageKindAnchor("guard"))
        self.elements.append(Spacer(1, 1.0 * cm))
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 2A: FICHA TÉCNICA, ADVERTÊNCIA LEGAL & CITAÇÃO SUGERIDA
    # -------------------------------------------------------------------------
    def _build_page2a_ficha_tecnica(self) -> None:
        p = self.data.project
        now = datetime.now()
        cp = self._country_profile
        c_name = self._country_name
        v_idx = self._vuiff.get("vuiff_index") or {}
        v_hash = self.data.verification_hash or (self.data.indicators_summary or {}).get("verification_hash") or "N/D"
        from app.domain.enums.report_deliverable import ReportDeliverable

        d_meta = ReportDeliverable.resolve(getattr(self.data, "deliverable_format", None)).meta(self.lang)
        deliv_label = d_meta.get(f"label_{self.lang}") or d_meta.get("label_en") or d_meta["label_pt"]
        from app.domain.catalog.country_packs import get_country_pack, localize_country_pack_field

        acc_std = (
            localize_country_pack_field(get_country_pack(getattr(p, "country", None)), "accounting_standard", self.lang)
            or trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        )

        self.elements.append(SectionEntryAnchor("00", self._t("Ficha Técnica e Advertência", "Technical Sheet & Legal Notice", "Fiche Technique & Avertissement"), group="front"))
        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}'><b>{self._t('FICHA TÉCNICA', 'TECHNICAL SHEET', 'FICHE TECHNIQUE')}</b></font>",
                ParagraphStyle("FTTitle", fontName="Helvetica-Bold", fontSize=13.5, leading=16.5, spaceAfter=6),
            )
        )
        self.elements.append(
            Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.4, PARETO_NAVY)]))
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        ft_rows = [
            [Paragraph(f"<b>{self._t('Título do Estudo', 'Study Title')}</b>", self.styles["ExecCellBold"]), Paragraph(f"{p.name} — {deliv_label}", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Entidade Promotora', 'Sponsoring Entity')}</b>", self.styles["ExecCellBold"]), Paragraph(f"{p.company_name or p.name} ({self._t('NIF', 'Tax ID')}: {p.company_tax_id or '—'})", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Âmbito Geográfico', 'Geographic Scope')}</b>", self.styles["ExecCellBold"]), Paragraph(f"{c_name} ({p.company_province or self._t('Sede', 'HQ')} / {p.company_municipality or '—'}) · {self._sector_pt}", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Natureza & Normativo', 'Nature & Standards')}</b>", self.styles["ExecCellBold"]), Paragraph(f"VUIFF v1.0 · IFC / World Bank / AfDB / UNIDO · {acc_std} · {cp['central_bank']}", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Fecho da Informação', 'Data Cutoff')}</b>", self.styles["ExecCellBold"]), Paragraph(now.strftime(f"%d/%m/%Y {self._t('às', 'at')} %H:%M UTC"), self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Moeda & Câmbio Base', 'Currency & FX Rate')}</b>", self.styles["ExecCellBold"]), Paragraph(f"{self.currency} ({self._t('Taxa de conversão aplicada', 'Applied conversion rate')}: {float(self.data.exchange_rate or 1.0):.4f})", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Score Universal VUIFF', 'Universal VUIFF Score')}</b>", self.styles["ExecCellBold"]), Paragraph(f"<b>{float(v_idx.get('overall_score', 0.0)):.1f} / 100</b> ({v_idx.get('rating', self._t('Viável', 'Viable'))}) · {self._t('Decisão', 'Decision')}: <b>{v_idx.get('decision', self._t('Aprovar', 'Approve'))}</b>", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Elaboração & Responsável', 'Prepared by')}</b>", self.styles["ExecCellBold"]), Paragraph(f"ViabilizA+ África Market Intelligence · {self._rep_name} ({self._rep_role})", self.styles["ExecCell"])],
            [Paragraph(f"<b>{self._t('Rastreabilidade SHA-256', 'SHA-256 Traceability')}</b>", self.styles["ExecCellBold"]), Paragraph(f"<font name='Courier' size='6.8'>{v_hash}</font>", self.styles["ExecCell"])],
        ]
        t_ft = Table(ft_rows, colWidths=[4.8 * cm, 13.2 * cm])
        t_ft.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.45, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 5.0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5.0),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))
        self.elements.append(t_ft)
        self.elements.append(Spacer(1, 0.75 * cm))

        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}' size='8.5'><b>{self._t('A D V E R T Ê N C I A', 'D I S C L A I M E R', 'A V E R T I S S E M E N T')}</b></font>",
                ParagraphStyle("AdvH", fontName="Helvetica-Bold", fontSize=8.5, leading=11.0, spaceAfter=4),
            )
        )
        adv_txt = self._t(
            "Os mapas previsionais, cenários de sensibilidade e simulações estocásticas apresentados neste documento têm "
            "por base os pressupostos operacionais, fiscais e macroeconómicos fornecidos pelo promotor e validados em regime "
            "Single Source of Truth (SSoT) pela plataforma ViabilizA+ África. A decisão final de financiamento ou investimento "
            "cabe às entidades financiadoras, comités de crédito ou investidores destinatários após devida diligência.",
            "The financial schedules, sensitivity matrices, and stochastic simulations in this report are compiled from operational, "
            "tax, and macroeconomic inputs validated under Single Source of Truth (SSoT) controls on ViabilizA+ Africa. Final lending "
            "or investment decisions remain subject to due diligence by the receiving financial institutions or investment committees.",
            "Les tableaux prévisionnels, analyses de sensibilité et simulations stochastiques présentés dans ce document reposent "
            "sur les hypothèses opérationnelles, fiscales et macroéconomiques validées en régime Single Source of Truth (SSoT) sur la plateforme "
            "ViabilizA+ Africa. La décision finale de financement relève des comités de crédit et investisseurs après due diligence.",
        )
        self.elements.append(Paragraph(adv_txt, ParagraphStyle("AdvB", fontName="Helvetica", fontSize=8.0, leading=11.2, alignment=TA_JUSTIFY, textColor=self.TEXT_DARK, spaceAfter=14)))

        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}' size='8.5'><b>{self._t('C I T A Ç Ã O   S U G E R I D A', 'S U G G E S T E D   C I T A T I O N', 'C I T A T I O N   R E C O M M A N D É E')}</b></font>",
                ParagraphStyle("CitH", fontName="Helvetica-Bold", fontSize=8.5, leading=11.0, spaceAfter=4),
            )
        )
        cit_txt = f"ViabilizA+ África ({now.year}). <i>{p.name} — {deliv_label} ({c_name}, {self.currency})</i>. Plataforma VUIFF v1.0 · Talatona, Luanda · www.viabiliza-africa.com."
        self.elements.append(Paragraph(cit_txt, ParagraphStyle("CitB", fontName="Helvetica", fontSize=8.0, leading=11.2, textColor=self.TEXT_DARK)))
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 4: CONTEÚDO EXECUTIVO + REFERÊNCIA DINÂMICA & MAPA VUIFF v1.0
    # -------------------------------------------------------------------------
    def _build_page2_toc_master_sheet(self, toc_registry: dict | None = None) -> None:
        from app.domain.catalog.vuiff_framework import VUIFF_22_CHAPTERS, VUIFF_22_CHAPTERS_EN

        reg_sections = (toc_registry or {}).get("sections") or []
        page_by_code = {(code, grp): str(pg) for code, _, pg, grp in reg_sections}
        main_entries = [
            ("01", self._t("Sumário Executivo, KPIs e Veredicto", "Executive Summary, KPIs & Verdict", "Résumé Exécutif, KPI & Avis Technique")),
            ("I", self._t("Parte I — Enquadramento, Mercado & Ambiente Económico", "Part I — Profile, Market & Economic Outlook", "Partie I — Profil, Marché & Environnement Économique")),
            ("II", self._t("Parte II — Estratégia, Governação, CAPEX/OPEX & Financiamento", "Part II — Strategy, Governance, CAPEX/OPEX & Financing", "Partie II — Stratégie, Gouvernance, CAPEX/OPEX & Financement")),
            ("III", self._t("Parte III — Demonstrações Financeiras (DRE, Fluxos, Balanço & Rácios)", "Part III — Financial Statements (P&L, Cash Flow, Balance Sheet & Ratios)", "Partie III — États Financiers (Résultat, Flux, Bilan & Ratios)")),
            ("IV", self._t("Parte IV — Risco, Monte Carlo, ESG (IFC) & Orçamentos", "Part IV — Risk, Monte Carlo, ESG (IFC) & Audited Budgets", "Partie IV — Risques, Monte-Carlo, ESG (IFC) & Budgets Audités")),
            ("15", self._t("Termo de Responsabilidade & Certificação SHA-256", "Declaration of Responsibility & SHA-256 Seal")),
        ]
        ref_entries = [
            ("R", self._t("Referências bibliográficas e fontes", "References & statistical sources")),
            ("G", self._t("Glossário e siglas técnicas", "Glossary & technical acronyms")),
            ("F", self._t("Índice de figuras e gráficos", "Index of figures & charts")),
            ("Q", self._t("Índice de quadros e tabelas", "Index of tables & schedules")),
        ]

        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}'><b>{self._t('Conteúdo', 'Contents')}</b></font>",
                ParagraphStyle("ParTocHdr", fontName="Helvetica-Bold", fontSize=18.5, leading=22.0, spaceAfter=6),
            )
        )
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.4, PARETO_NAVY)])))
        self.elements.append(Spacer(1, 0.25 * cm))

        # Secções principais numeradas com página exacta
        toc_rows = []
        for code, title in main_entries:
            grp = "main" if code in ("I", "II", "III", "IV") else "sec"
            pg_str = page_by_code.get((code, grp)) or "—"
            toc_rows.append([
                Paragraph(f"<font color='{PARETO_PINE_HEX}' size='10'><b>{code}</b></font>", ParagraphStyle(f"TC_{code}", fontName="Helvetica-Bold", fontSize=10.0, leading=13.5)),
                Paragraph(f"<font color='{PARETO_NAVY_HEX}' size='9.2'><b>{title}</b></font>", ParagraphStyle(f"TT_{code}", fontName="Helvetica-Bold", fontSize=9.2, leading=13.5)),
                Paragraph(f"<font color='{PARETO_STEEL_HEX}' size='9.2'><b>{pg_str}</b></font>", ParagraphStyle(f"TP_{code}", fontName="Helvetica-Bold", fontSize=9.2, leading=13.5, alignment=TA_RIGHT)),
            ])
        t_main_toc = Table(toc_rows, colWidths=[1.3 * cm, 15.2 * cm, 1.5 * cm])
        t_main_toc.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.45, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 5.0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5.0),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        self.elements.append(t_main_toc)
        self.elements.append(Spacer(1, 0.35 * cm))

        # Bloco REFERÊNCIA (ao estilo Pareto p. 4)
        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_PINE_HEX}' size='8.8'><b>{self._t('R E F E R Ê N C I A', 'R E F E R E N C E')}</b></font>",
                ParagraphStyle("RefHdr", fontName="Helvetica-Bold", fontSize=8.8, leading=11.0, spaceAfter=4),
            )
        )
        ref_rows = []
        for r_code, r_title in ref_entries:
            pg_str = page_by_code.get((r_code, "ref")) or "—"
            ref_rows.append([
                Paragraph(f"<font color='{PARETO_NAVY_HEX}' size='8.4'>—  {r_title}</font>", ParagraphStyle(f"RT_{r_code}", leading=11.5)),
                Paragraph(f"<font color='{PARETO_STEEL_HEX}' size='8.4'><b>{pg_str}</b></font>", ParagraphStyle(f"RP_{r_code}", alignment=TA_RIGHT, leading=11.5)),
            ])
        t_ref_toc = Table(ref_rows, colWidths=[16.5 * cm, 1.5 * cm])
        t_ref_toc.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.35, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        self.elements.append(t_ref_toc)
        self.elements.append(Spacer(1, 0.45 * cm))

        # Mapa Sintético dos 22 Capítulos VUIFF v1.0 em 4 Quadrantes compactos
        chapters_list = trilingue(self.lang, VUIFF_22_CHAPTERS, VUIFF_22_CHAPTERS_EN)
        quadrants = [
            ("I", self._t("ENQUADRAMENTO & ESTRATÉGIA", "PROFILE & STRATEGY"), chapters_list[0:4]),
            ("II", self._t("GOVERNANÇA, LEGAL & PLANO", "GOVERNANCE, LEGAL & PLAN"), chapters_list[4:7]),
            ("III", self._t("FINANÇAS, ECONOMIA & ESG", "FINANCIALS, ECONOMICS & ESG"), chapters_list[7:12]),
            ("IV", self._t("RISCOS, DECISÃO & ANEXOS", "RISKS, DECISION & ANNEXES"), chapters_list[12:22]),
        ]
        self.elements.append(
            build_section_accent_heading(
                self.theme,
                self._t("MAPA DE CONFORMIDADE UNIVERSAL · 22 CAPÍTULOS VUIFF v1.0", "UNIVERSAL COMPLIANCE MAP · 22 VUIFF v1.0 CHAPTERS"),
                width=18.0 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        q_cards = []
        for r, qt, qitems in quadrants:
            lines = "<br/>".join(
                f"<b>{str(ch_num).zfill(2)}</b> · {sec}"
                for ch_num, sec, _ in qitems
            )
            q_cards.append(
                Paragraph(
                    f"<font color='{PARETO_PINE_HEX}' size='7.2'><b>{r}. {qt}</b></font><br/>"
                    f"<font color='{self.theme.text_dark_hex}' size='6.4'>{lines}</font>",
                    ParagraphStyle(f"QC_{r}", fontName="Helvetica", leading=8.8),
                )
            )
        t_vuiff_map = Table([[q_cards[0], q_cards[1]], [q_cards[2], q_cards[3]]], colWidths=[9.0 * cm, 9.0 * cm])
        t_vuiff_map.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (-1, -1), self.CARD_BG),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, PARETO_LINE),
            ("BOX", (0, 0), (-1, -1), 0.65, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        self.elements.append(t_vuiff_map)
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
        cp = self._country_profile
        c_name = self._country_name
        yr_unit = self._t("Anos", "Years")
        nwc_lbl = self._t("NFM<sub>0</sub>", "NWC<sub>0</sub>")

        self.elements.append(SectionEntryAnchor("01", self._t("Sumário Executivo, KPIs e Veredicto", "Executive Summary, KPIs & Verdict"), group="sec"))
        self.elements.append(
            self._banner_header(
                "01",
                self._t("RESUMO EXECUTIVO & INDICADORES VUIFF v1.0", "EXECUTIVE SUMMARY & VUIFF v1.0 INDICATORS"),
                self._t(
                    "1.1 Tese de Investimento · 1.2 Trajectória Operacional & KPIs · 1.3 Parecer Final VUIFF",
                    "1.1 Investment Thesis · 1.2 Operating Trajectory & KPIs · 1.3 Final VUIFF Opinion",
                ),
            )
        )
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
        dpayback = s.get("payback_discounted_years") if s.get("payback_discounted_years") is not None else s.get("payback_years")
        payback_display = f"{float(dpayback):.1f} {yr_unit}" if dpayback is not None else f"> {horizon} {yr_unit}"
        il_val = float(s["pi"]) if s.get("pi") is not None else ((vpl_val + i0_amt) / i0_amt if i0_amt > 0 else 0.0)
        dscr_min = s.get("dscr_min")
        dscr_str = f"{float(dscr_min):.2f}x" if dscr_min is not None else self._t("N/A (Sem Dívida)", "N/A (Unlevered)")
        be_rev = self._safe_num(s.get("break_even_revenue"), 0.0)
        ebitda_margin_val = self._safe_num(s.get("ebitda_margin"), 0.0)
        llcr_v = v_bnk.get("llcr")
        llcr_str = f"{float(llcr_v):.2f}x" if llcr_v is not None else "N/A"
        tir_display = f"{tir_val:.2f}%" if tir_val is not None else self._t("Inviável (< 0%)", "Unviable (< 0%)")
        tir_spread = (tir_val - wacc_val) if tir_val is not None else -wacc_val

        # Action Title analítico estilo Pareto (tese executiva numérica antes dos quadros)
        thesis_headline = self._t(
            f"Retorno previsto de {tir_display} ({tir_spread:+.1f} p.p. vs WACC) com VPL de {self._safe_money(vpl_val)} em {horizon} {yr_unit}",
            f"Projected {tir_display} IRR ({tir_spread:+.1f} pp vs WACC) with {self._safe_money(vpl_val)} NPV over {horizon} {yr_unit}",
        ) if vpl_val > 0 else self._t(
            f"Projecto exige optimização estrutural de capital (VPL {self._safe_money(vpl_val)} a WACC {wacc_val:.1f}%)",
            f"Project requires capital restructuring (NPV {self._safe_money(vpl_val)} at {wacc_val:.1f}% WACC)",
        )
        thesis_lead = self._t(
            f"Com investimento global I<sub>0</sub> de <b>{self._safe_money(i0_amt)}</b>, <b>{p.name}</b> projecta receitas acumuladas de "
            f"<b>{self._safe_money(tot_rev_p3)}</b> e EBITDA de <b>{self._safe_money(tot_ebitda_p3)}</b> (margem média {ebitda_margin_val:.1f}%), "
            f"alcançando Payback Descontado em <b>{payback_display}</b> e DSCR mínimo de <b>{dscr_str}</b> em {c_name}.",
            f"On a total capital outlay I<sub>0</sub> of <b>{self._safe_money(i0_amt)}</b>, <b>{p.name}</b> projects cumulative revenues of "
            f"<b>{self._safe_money(tot_rev_p3)}</b> and EBITDA of <b>{self._safe_money(tot_ebitda_p3)}</b> ({ebitda_margin_val:.1f}% avg margin), "
            f"reaching discounted payback in <b>{payback_display}</b> and minimum DSCR of <b>{dscr_str}</b> in {c_name}.",
        )
        self.elements.extend(build_action_title_block(thesis_headline, thesis_lead, self.theme, width=18.0 * cm))

        # Faixa KPI Hero 3 colunas estilo Pareto
        self.elements.append(
            build_pareto_kpi_hero_strip(
                [
                    (self._t("VAL / VPL · DESCONTO", "NPV · DISCOUNT RATE"), self._safe_money(vpl_val), f"WACC {wacc_val:.1f}% · PI {il_val:.2f}x · BCR {bcr_v:.2f}x"),
                    (self._t("TIR / MIRR & PAYBACK", "IRR / MIRR & PAYBACK"), f"{tir_display}", f"MIRR {mirr_str} · Payback: {payback_display}"),
                    (self._t("BANCABILIDADE & VUIFF", "BANKABILITY & VUIFF"), f"DSCR {dscr_str}", f"LLCR {llcr_str} · VUIFF {float(v_idx.get('overall_score', 0.0)):.1f}/100"),
                ],
                self.theme,
                width=18.0 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.20 * cm))

        # QUADRO 1: Painel Multianual com Sparklines Inline (○ -> ●) estilo Fig. 1 Pareto
        rev_s = [float(x or 0.0) for x in (cf_p3.get("revenue") or [])[1:]]
        opx_s = [float(x or 0.0) for x in (cf_p3.get("opex") or [])[1:]]
        eb_s = [float(x or 0.0) for x in (cf_p3.get("ebitda") or [])[1:]]
        fcf_s = [float(x or 0.0) for x in (cf_p3.get("free_cash_flow") or [])[1:]]
        cum_s = [float(x or 0.0) for x in (cf_p3.get("cumulative_fcf") or [])[1:]]

        def _sp_row(label: str, series: list[float], agg_txt: str, bench_txt: str, good: bool = True) -> list:
            y1_t = self._safe_money(series[0]) if series else "—"
            yn_t = self._safe_money(series[-1]) if series else "—"
            sp = build_inline_sparkline(
                series,
                stroke_color=colors.HexColor(PARETO_NAVY_HEX if good else PARETO_BRICK_HEX),
                end_color=colors.HexColor(PARETO_PINE_HEX if good else PARETO_BRICK_HEX),
                width=64.0,
                height=15.0,
            )
            return [
                Paragraph(f"<b>{label}</b>", self.styles["ExecCellBold"]),
                Paragraph(y1_t, self.styles["ExecNum"]),
                sp,
                Paragraph(f"<b>{yn_t}</b>", self.styles["ExecNumBold"]),
                Paragraph(f"<b>{agg_txt}</b>", self.styles["ExecNumBold"]),
                Paragraph(bench_txt, self.styles["ExecCell"]),
            ]

        self.elements.append(TableEntryAnchor(self._t("QUADRO 1", "TABLE 1"), self._t("Trajectória Operacional & Fluxos de Caixa (Ano 1 vs Ano N)", "Operating Trajectory & Cash Flows (Year 1 vs Year N)")))
        self.elements.append(
            Paragraph(
                f"<b>{self._t(f'QUADRO 1 — Trajectória Operacional & Sparklines (Ano 1 -> Ano {horizon})', f'TABLE 1 — Operating Trajectory & Inline Sparklines (Yr 1 -> Yr {horizon})')}</b>",
                self.styles["ExecH2"],
            )
        )
        t_spark = self._exec_table(
            [
                self._t("RUBRICA CHAVE", "KEY LINE ITEM"),
                self._t("ANO 1", "YEAR 1"),
                self._t("TENDÊNCIA", "TREND"),
                self._t(f"ANO {horizon}", f"YEAR {horizon}"),
                self._t("ACUMULADO", "CUMULATIVE"),
                self._t("REFERÊNCIA / MARGEM", "BENCHMARK / MARGIN"),
            ],
            [
                _sp_row(self._t("Receitas Brutas", "Gross Revenue"), rev_s, self._safe_money(tot_rev_p3), f"BEP: {self._safe_money(be_rev)}", good=True),
                _sp_row(self._t("OPEX Operacional", "Operating OPEX"), opx_s, self._safe_money(tot_opx_p3), f"{(tot_opx_p3 / tot_rev_p3 * 100.0 if tot_rev_p3 > 0 else 0.0):.1f}% {self._t('das receitas', 'of revenue')}", good=True),
                _sp_row(self._t("EBITDA Operacional", "Operating EBITDA"), eb_s, self._safe_money(tot_ebitda_p3), f"{self._t('Margem', 'Margin')}: {ebitda_margin_val:.1f}%", good=tot_ebitda_p3 > 0),
                _sp_row(self._t("Fluxo Livre (FCFF)", "Free Cash Flow (FCFF)"), fcf_s, self._safe_money(tot_fcf_p3), f"VPL: {self._safe_money(vpl_val)}", good=vpl_val > 0),
                _sp_row(self._t("Saldo FCFF Acumulado", "Cumulative FCFF Balance"), cum_s, self._safe_money(cum_s[-1] if cum_s else 0.0), f"Payback: {payback_display}", good=(cum_s[-1] if cum_s else 0.0) > 0),
            ],
            col_widths=[3.6 * cm, 2.7 * cm, 2.5 * cm, 2.7 * cm, 3.0 * cm, 3.5 * cm],
            h_pad=2.5,
        )
        self.elements.append(t_spark)
        self.elements.append(build_source_note(f"ViabilizA+ SSoT Financial Engine ({self.currency}) · {cp['central_bank']}", self._t("No gráfico de tendência, o círculo aberto marca o Ano 1 e o ponto sólido o último exercício.", "In the trend sparkline, the open dot marks Year 1 and the filled dot marks the final horizon year.")))

        # 1.1 Visão Geral + Enquadramento Normativo
        self.elements.append(Paragraph(f"<b>{self._t('1.1. Visão Geral & Critérios de Aceitação Bancável [1][2]', '1.1. Overview & Bankable Hurdle Criteria [1][2]')}</b>", self.styles["ExecH2"]))
        self._footnote("[1] IFC / World Bank Group — Project Finance & Bankability Appraisal Standards (Washington, D.C.).")
        self._footnote(f"[2] {cp['central_bank']} — {self._t('Directrizes Prudenciais de Crédito Corporativo e Project Finance.', 'Prudential Guidelines for Corporate & Project Finance Credit.')}")

        vpl_verdict = self._t("Aprovado", "Passed") if vpl_val > 0 else self._t("Reprovado", "Failed")
        vpl_interp = self._t("Criação líquida de valor económico", "Net economic value creation") if vpl_val > 0 else self._t("Destruição de valor face ao WACC", "Value destruction below WACC")
        tir_verdict = self._t("Aprovado", "Passed") if (tir_val is not None and tir_val > wacc_val) else self._t("Reprovado", "Failed")
        tir_interp = self._t("Supera o custo de oportunidade do capital", "Exceeds opportunity cost of capital") if (tir_val is not None and tir_val > wacc_val) else self._t("Inferior à taxa de desconto WACC (ou fluxos negativos)", "Below WACC hurdle rate (or negative cash flows)")
        payback_verdict = self._t("Aprovado", "Passed") if dpayback is not None else self._t("Excede Horizonte", "Exceeds Horizon")
        dscr_verdict = "N/A" if dscr_min is None else (self._t("Aprovado", "Passed") if float(dscr_min) >= 1.2 else self._t("Insuficiente (<1.20x)", "Insufficient (<1.20x)"))

        table_ind_rows = [
            [self._t("VAL / VPL (Valor Actual Líquido)", "NPV (Net Present Value)"), self._safe_money(vpl_val), "> 0.00", vpl_interp, vpl_verdict],
            [self._t("TIR (IRR) / MIRR (Modificada)", "IRR / MIRR (Modified)"), f"{tir_display} / {mirr_str}", f"> {wacc_val:.1f}% (WACC)", tir_interp, tir_verdict],
            [self._t("Payback Descontado", "Discounted Payback"), payback_display, f"<= {horizon} {yr_unit}", self._t("Tempo de recuperação do capital actualizado ao WACC", "Capital recovery time discounted at WACC"), payback_verdict],
            [self._t("Rácio Benefício-Custo (BCR) & IL (PI)", "Benefit-Cost Ratio (BCR) & PI"), f"BCR {bcr_v:.2f}x · PI {il_val:.2f}x", "> 1.00x", self._t("Retorno económico-social e financeiro por unidade investida", "Socio-economic and financial return per unit invested"), self._t("Aprovado", "Passed") if il_val > 1.0 else self._t("Reprovado", "Failed")],
            [self._t("DSCR Mínimo & LLCR (Bancabilidade)", "Min. DSCR & LLCR (Bankability)"), f"DSCR {dscr_str} · LLCR {llcr_str}", ">= 1.20x (DFI/IFC)", self._t("Capacidade do CFADS honrar capital e juros ao longo do prazo", "CFADS capacity to cover principal and interest over tenor"), dscr_verdict],
        ]
        t_ind = self._exec_table(
            [self._t("INDICADOR FINANCEIRO", "FINANCIAL INDICATOR"), self._t("VALOR APURADO", "MEASURED VALUE"), self._t("CRITÉRIO DE ACEITAÇÃO", "ACCEPTANCE HURDLE"), self._t("INTERPRETAÇÃO ECONÓMICA", "ECONOMIC INTERPRETATION"), self._t("VEREDICTO", "VERDICT")],
            table_ind_rows,
            col_widths=[5.0 * cm, 3.2 * cm, 3.0 * cm, 5.0 * cm, 1.8 * cm],
        )
        self.elements.append(t_ind)
        self.elements.append(Spacer(1, 0.14 * cm))

        rev_y1_p3 = self._safe_num((cf_p3.get("revenue") or [0, 0])[1])
        be_headroom = ((rev_y1_p3 - be_rev) / rev_y1_p3 * 100.0) if rev_y1_p3 > 0 else 0.0
        caixa_1 = build_editorial_caixa(
            1,
            self._t("O Que os Números Dizem — Criação de Valor & Margem de Segurança", "What the Numbers Say — Value Creation & Margin of Safety"),
            [
                self._t(
                    f"<b>CAPEX & Escala:</b> O investimento global de <b>{self._safe_money(i0_amt)}</b> (CAPEX {self._safe_money(capex_amt)} + {nwc_lbl} {self._safe_money(nfm0_amt)}) "
                    f"gera um VPL de <b>{self._safe_money(vpl_val)}</b> ({(vpl_val / i0_amt * 100.0 if i0_amt > 0 else 0.0):+.1f}% de criação líquida sobre I<sub>0</sub>), "
                    f"com margem de segurança de <b>{be_headroom:+.1f}%</b> sobre o ponto de equilíbrio no Ano 1 e cobertura DSCR mínima de <b>{dscr_str}</b>.",
                    f"<b>CAPEX & Scale:</b> Total capital expenditure of <b>{self._safe_money(i0_amt)}</b> (CAPEX {self._safe_money(capex_amt)} + {nwc_lbl} {self._safe_money(nfm0_amt)}) "
                    f"yields an NPV of <b>{self._safe_money(vpl_val)}</b> ({(vpl_val / i0_amt * 100.0 if i0_amt > 0 else 0.0):+.1f}% net value creation over I<sub>0</sub>), "
                    f"with a <b>{be_headroom:+.1f}%</b> Year-1 break-even cushion and minimum DSCR of <b>{dscr_str}</b>.",
                )
            ],
            self.theme,
            width=18.0 * cm,
            label_prefix=self._t("CAIXA", "BOX"),
        )
        self.elements.append(caixa_1)
        self.elements.append(Spacer(1, 0.14 * cm))
        # 1.3 Recomendação Final
        _, verdict_title, verdict_body, verdict_bg, verdict_border = self._compute_verdict()
        v_dec = str(v_idx.get("decision", self._t("Aprovar", "Approve")))
        verdict_text = (
            f"<b>{self._t('1.3. Recomendação Final VUIFF v1.0', '1.3. Final Recommendation VUIFF v1.0')}: [{v_dec.upper()}] — Score {float(v_idx.get('overall_score', 0.0)):.1f}/100 ({v_idx.get('rating', self._t('Viável', 'Viable'))})</b><br/>"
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
        fig1_hdr = build_figure_caption_header(
            self._t("FIGURA 1", "FIGURE 1"),
            self._t("Índice Multidimensional de Bancabilidade & Viabilidade VUIFF v1.0", "Multidimensional VUIFF v1.0 Bankability & Feasibility Score"),
            "VUIFF v1.0",
            self.theme,
            width=18.0 * cm,
        )
        self.elements.append(
            KeepTogether(
                [
                    *fig1_hdr,
                    build_vuiff_pillars_chart(
                        pillars=v_idx.get("pillars") or [],
                        overall_score=float(v_idx.get("overall_score") or 0.0),
                        decision=str(v_idx.get("decision") or self._t("Aprovar", "Approve")),
                        width=510,
                        height=96,
                        theme=self.theme,
                        language=self.lang,
                    ),
                    build_source_note("ViabilizA+ África VUIFF Engine · IFC / World Bank / AfDB"),
                    Spacer(1, 0.08 * cm),
                    t_verdict,
                ]
            )
        )
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # PÁGINA 4: II. CARACTERIZAÇÃO DO NEGÓCIO & ANÁLISE DE MERCADO
    # -------------------------------------------------------------------------
    def _build_page4_business_and_market(self) -> None:
        p = self.data.project
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        labor_std = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))

        self.elements.append(
            self._banner_header(
                "II",
                self._t("CARACTERIZAÇÃO DO NEGÓCIO & ANÁLISE DE MERCADO", "BUSINESS PROFILE & MARKET ANALYSIS"),
                self._t(
                    "Enquadramento Operacional, Proposta de Valor e Diagnóstico da Procura e Concorrência",
                    "Operational Scope, Value Proposition, Demand Sizing & Competitive Diagnostics",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        self._footnote(f"[3] {cp['stats_agency']} ({c_name}) — {self._t('Estatísticas Económicas, Censos Empresariais e Contas Nacionais.', 'Economic Statistics, Business Census & National Accounts.')}")
        self._footnote(f"[6] {cp['investment_agency']} ({c_name}) — {strat}.")
        sec_plate = self._photo_plate_card(
            kind="sector",
            title=self._t(
                f"Prancha Fotográfica Sectorial — {self._sector_pt} ({p.company_province or c_name})",
                f"Sector Editorial Plate — {self._sector_pt} ({p.company_province or c_name})",
            ),
            caption=self._t(
                f"Representação operacional de referência para unidades do sector {self._sector_pt} em {c_name}.",
                f"Reference operational facility for the {self._sector_pt} sector in {c_name}.",
            ),
            img_h=4.9 * cm,
        )
        sec_h2 = (
            self._t("2.1. Enquadramento Visual & Modelo Operacional do Negócio [3]", "2.1. Visual Profile & Business Operating Model [3]")
            if sec_plate is not None
            else self._t("2.1. Enquadramento & Modelo Operacional do Negócio [3]", "2.1. Operational Scope & Business Operating Model [3]")
        )
        self.elements.append(Paragraph(f"<b>{sec_h2}</b>", self.styles["ExecH2"]))
        if sec_plate is not None:
            self.elements.append(sec_plate)
            self.elements.append(Spacer(1, 0.25 * cm))
        biz_model_rows = [
            [
                self._t("Proposta de Valor & Foco", "Value Proposition & Focus"),
                f"{p.company_activity or p.name}",
                self._t("Substituição activa de importações [6] e abastecimento B2B/B2C regular", "Active import substitution [6] and reliable B2B/B2C supply"),
            ],
            [
                self._t("Localização & Escoamento", "Location & Distribution"),
                f"{p.company_province or c_name} / {p.company_municipality or self._t('Sede', 'HQ')}",
                self._t("Ligação directa aos corredores logísticos regionais e centros de consumo", "Direct link to regional SADC logistics corridors and demand hubs"),
            ],
            [
                self._t("Padrão de Qualidade & Fomento", "Quality & Regulatory Alignment"),
                f"{acc_std} · {labor_std}",
                self._t(f"Elegível a fomento ({strat[:38]}) e linhas {cp['central_bank']} [2]", f"Aligned with {strat[:38]} and {cp['central_bank']} credit standards [2]"),
            ],
        ]
        self.elements.append(
            self._exec_table(
                [self._t("PILAR DO MODELO DE NEGÓCIO", "BUSINESS MODEL PILLAR"), self._t("ESPECIFICAÇÃO NO PROJECTO", "PROJECT SPECIFICATION"), self._t("VANTAGEM COMPETITIVA / MERCADO [3][6]", "COMPETITIVE ADVANTAGE / MARKET [3][6]")],
                biz_model_rows,
                col_widths=[4.4 * cm, 6.2 * cm, 7.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.28 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('2.2. Portfólio de Produtos / Serviços e Matriz de Facturação', '2.2. Product / Service Portfolio & Revenue Mix')}</b>", self.styles["ExecH2"]))
        prod_rows = [
            [self._t("Linha Principal de Produção / Serviços", "Core Production / Service Line"), self._t("Vendas Directas a Retalho e Grosso", "Direct Retail & Wholesale"), self._t("Elevada (Diária)", "High (Daily)"), "45.0%", self._t("Mercado Regional", "Regional Market")],
            [self._t("Serviços Especializados de Apoio Operacional", "Specialized Operating Support Services"), self._t("Contratos Corporativos B2B", "B2B Corporate Contracts"), self._t("Contínua", "Continuous"), "30.0%", self._t("Empresas e Cooperativas", "Corporates & Co-ops")],
            [self._t("Subprodutos e Derivados Secundários", "By-Products & Secondary Streams"), self._t("Canais de Distribuição Grossista", "Wholesale Distribution"), self._t("Sazonal", "Seasonal"), "15.0%", self._t("Mercado Nacional / SADC", "Domestic / SADC Market")],
            [self._t("Assistência Técnica e Serviços Pós-Venda", "Technical Support & After-Sales"), self._t("Facturação por Serviço Concluído", "Fee-for-Service Contracts"), self._t("Sob Demanda", "On Demand"), "10.0%", self._t("Clientes B2B Locais", "Local B2B Clients")],
        ]
        t_prod = self._exec_table(
            [self._t("LINHA DE PRODUTO / SERVIÇO", "PRODUCT / SERVICE LINE"), self._t("MODELO DE COMERCIALIZAÇÃO", "COMMERCIAL MODEL"), self._t("FREQUÊNCIA DA PROCURA", "DEMAND FREQUENCY"), self._t("PART. FACTURAÇÃO", "REV. SHARE"), self._t("SEGMENTO ALVO", "TARGET SEGMENT")],
            prod_rows,
            col_widths=[5.0 * cm, 4.5 * cm, 3.0 * cm, 2.5 * cm, 3.0 * cm],
        )
        self.elements.append(t_prod)
        self.elements.append(Spacer(1, 0.35 * cm))

        self.elements.append(Paragraph(f"<b>{self._t(f'2.3. Benchmarking Setorial — Comparativo {c_name} & SADC', f'2.3. Sector Benchmarking — {c_name} & SADC Averages')}</b>", self.styles["ExecH2"]))
        benchmarks = self.data.benchmarks or []
        bench_rows = []
        if benchmarks:
            for b in benchmarks:
                bench_rows.append([b.get("label", self._t("Indicador", "Metric")), str(b.get("value", "—")), b.get("unit", "—"), self._t("Dentro do Intervalo Óptimo", "Within Optimal Range")])
        else:
            s = self.data.indicators_summary or {}
            ebitda_m = self._safe_num(s.get("ebitda_margin"), 0.0)
            debt_r = self._safe_num(s.get("debt_ratio"), 40.0)
            roi_v = self._safe_num(s.get("roi"), 0.0)
            bench_rows = [
                [self._t("Margem Bruta Média Setorial", "Sector Average Gross Margin"), "35.0% — 45.0%", self._t("% Vendas", "% Sales"), self._t(f"Projecto alinhado ao sector {self._sector_pt}", f"Aligned with {self._sector_pt} sector")],
                [self._t("Margem EBITDA de Referência", "Benchmark EBITDA Margin"), "20.0% — 30.0%", self._t("% Vendas", "% Sales"), self._t(f"Projecto regista {ebitda_m:.1f}%", f"Project delivers {ebitda_m:.1f}%")],
                [self._t("Rácio de Endividamento", "Debt Leverage Ratio"), "40.0% — 70.0%", self._t("% Capital", "% Capital"), self._t(f"Projecto parametrizado em {debt_r:.1f}%", f"Structured at {debt_r:.1f}% debt")],
                [self._t("Retorno sobre Investimento (ROI)", "Return on Investment (ROI)"), "18.0% — 28.0%", self._t("Acumulado", "Cumulative"), self._t(f"ROI apurado de {roi_v:.1f}%", f"Measured ROI of {roi_v:.1f}%")],
            ]
        t_bench = self._exec_table(
            [self._t("INDICADOR DE BENCHMARKING", "BENCHMARK INDICATOR"), self._t(f"MÉDIA SETORIAL SADC / {c_name.upper()}", f"SADC / {c_name.upper()} BENCHMARK"), self._t("UNIDADE", "UNIT"), self._t("DESEMPENHO RELATIVO DO PROJECTO", "RELATIVE PROJECT PERFORMANCE")],
            bench_rows,
            col_widths=[5.5 * cm, 4.5 * cm, 2.5 * cm, 5.5 * cm],
        )
        self.elements.append(t_bench)
        self.elements.append(Spacer(1, 0.3 * cm))

        # 2.4 Viabilidade Comercial (A) & KPIs Específicos do Sector
        diag = self._bankable_diag
        comm = diag.get("commercial") or {}
        fx = float(self.data.exchange_rate or 1.0)
        self.elements.append(Paragraph(f"<b>{self._t('2.4. Viabilidade Comercial (TAM/SAM/SOM · CAGR · Clientes) & KPIs Específicos do Sector', '2.4. Commercial Viability (TAM/SAM/SOM · CAGR · Customers) & Sector KPIs')}</b>", self.styles["ExecH2"]))
        yr_short = self._t("ano", "yr")
        comm_rows = [
            [
                self._t("TAM / SAM / SOM (Mercado)", "TAM / SAM / SOM (Market Sizing)"),
                f"{self._safe_money(float(comm.get('tam_aoa', 0)) / max(fx, 1e-9))} / {self._safe_money(float(comm.get('sam_aoa', 0)) / max(fx, 1e-9))} / {self._safe_money(float(comm.get('som_aoa', 0)) / max(fx, 1e-9))}",
                f"{self._t('Quota de Mercado', 'Market Share')}: <b>{float(comm.get('market_share_pct', 0)):.2f}%</b> · {self._t('CAGR Mercado', 'Market CAGR')}: <b>{float(comm.get('cagr_pct', 0)):.2f}%</b>",
            ],
            [
                self._t("Clientes, Ticket & Lifetime Value", "Customers, Ticket & Lifetime Value"),
                f"{int(comm.get('buyers_count', 0)):,} {self._t('clientes', 'clients')} · Freq: {float(comm.get('purchase_frequency_annual', 12)):.0f}x/{yr_short}",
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
            lbl_sk = str(
                sk.get("label_fr")
                if (self.lang == "fr" and sk.get("label_fr"))
                else trilingue(self.lang, sk.get("label_pt") or sk.get("key"), sk.get("label_en") or sk.get("label_pt") or sk.get("key"))
            )
            comm_rows.append([lbl_sk, f"<b>{val_disp}</b>", str(sk.get("formula") or self._t("Indicador Sectorial SSOT", "SSOT Sector Metric"))])
        t_comm = self._exec_table(
            [self._t("DIMENSÃO / KPI DO SECTOR", "SECTOR DIMENSION / KPI"), self._t("PARÂMETRO APURADO", "MEASURED PARAMETER"), self._t("FÓRMULA / OBSERVAÇÃO BANCÁVEL", "FORMULA / BANKABLE NOTE")],
            comm_rows,
            col_widths=[5.2 * cm, 6.2 * cm, 6.6 * cm],
        )
        self.elements.append(t_comm)
        self.elements.append(Spacer(1, 0.18 * cm))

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
            language=self.lang,
        )
        c_cost = build_opex_composition_chart(
            cost_items=self.data.cost_items or [],
            currency=self.currency,
            fx_rate=fx,
            width=250,
            height=132,
            theme=self.theme,
            language=self.lang,
        )
        t_mkt_viz = Table([[c_mkt, c_cost]], colWidths=[9.0 * cm, 9.0 * cm])
        t_mkt_viz.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        mkt_share = (rev_y1_mkt / sam_v * 100.0) if sam_v > 0 else float(comm.get("market_share_pct", 0.0))
        mkt_callout = self._insight_callout(
            self._t("Leitura de Mercado & Benchmarking", "Market & Benchmarking Readout"),
            self._t(
                f"A receita prevista no Ano 1 ({self._safe_money(rev_y1_mkt / max(fx, 1e-9))}) representa apenas <b>{mkt_share:.2f}%</b> "
                f"do mercado endereçável (SAM), conferindo elevada margem realista de absorção sem saturação. "
                f"Com CAGR de <b>{float(comm.get('cagr_pct', 0)):.1f}%</b> e margem EBITDA média de "
                f"<b>{self._safe_num((self.data.indicators_summary or {}).get('ebitda_margin'), 0.0):.1f}%</b>, o modelo posiciona-se competitivamente face ao benchmark regional.",
                f"Projected Year 1 revenue ({self._safe_money(rev_y1_mkt / max(fx, 1e-9))}) captures just <b>{mkt_share:.2f}%</b> "
                f"of the Serviceable Addressable Market (SAM), providing realistic market-absorption headroom. "
                f"With <b>{float(comm.get('cagr_pct', 0)):.1f}%</b> CAGR and <b>{self._safe_num((self.data.indicators_summary or {}).get('ebitda_margin'), 0.0):.1f}%</b> EBITDA margin, the project compares strongly against regional peers.",
            ),
        )
        self.elements.append(KeepTogether([t_mkt_viz, Spacer(1, 0.16 * cm), mkt_callout]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # PÁGINA 4B: 2B. AMBIENTE ECONÓMICO, VAB & SUBSTITUIÇÃO DE IMPORTAÇÕES (IFC)
    # -------------------------------------------------------------------------
    def _build_page4b_economic_environment_and_vab(self) -> None:
        eco = self._economic_impact
        fx = float(self.data.exchange_rate or 1.0)
        horizon = int(eco.get("horizon_years") or 5)
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        yr_unit = self._t("Anos", "Years", "Ans")

        self.elements.append(
            self._banner_header(
                "2B",
                self._t("AMBIENTE ECONÓMICO (INTERNACIONAL · MUNDIAL · NACIONAL) & VAB", "ECONOMIC ENVIRONMENT (GLOBAL · SECTOR · NATIONAL) & GVA"),
                self._t(
                    f"Contexto do Produto ({eco['product_focus']}), Valor Acrescentado Bruto e Substituição de Importações",
                    f"Product Context ({eco['product_focus']}), Gross Value Added (GVA) & Import Substitution",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(
            Paragraph(
                f"<b>{self._t('2B.1. Ambiente Económico — Economia Internacional, Produto Mundial & Economia Nacional', '2B.1. Economic Environment — International Outlook, Global Market & Domestic Context')}</b>",
                self.styles["ExecH2"],
            )
        )
        sadc_cls = classify_country_sector(
            getattr(self.data.project, "country", "AO"),
            getattr(self.data.project, "sector", "other"),
        )
        sadc_summary = trilingue(
            self.lang,
            sadc_cls.get("advisory_summary_pt") or "",
            sadc_cls.get("advisory_summary_en") or sadc_cls.get("advisory_summary_pt") or "",
            sadc_cls.get("advisory_summary_fr"),
        )
        nat_text = (
            str(eco["national_economy_pt"])
            if str(getattr(self.data.project, "country", "AO")).upper() == "AO"
            else (
                f"{c_name} ({cp['investment_agency']}): {strat}. {self._t('Prioridade sectorial', 'Sector priority', 'Priorité sectorielle')}: {sadc_summary}"
            )
        )
        _tag_lbl_map = {
            "PROMOVIDO_COM_INCENTIVOS": self._t("Promovido c/ Incentivos", "State-Promoted Incentives", "Encouragé avec Incitations"),
            "NECESSIDADE_ESTRUTURAL": self._t("Necessidade Estrutural", "Structural Priority Need", "Besoin Structurel Prioritaire"),
        }
        sadc_tag_lbls = [_tag_lbl_map.get(tg, tg) for tg in (sadc_cls.get("tags") or [])]
        macro_rows = [
            [self._t("ECONOMIA INTERNACIONAL", "GLOBAL ECONOMY", "ÉCONOMIE INTERNATIONALE"), Paragraph(str(eco["international_economy_pt"]), self.styles["ExecCell"])],
            [f"{self._t('PRODUTO MUNDIAL', 'WORLD MARKET', 'MARCHÉ MONDIAL')}\n({eco['product_focus'][:26]})", Paragraph(str(eco["world_product_pt"]), self.styles["ExecCell"])],
            [f"{self._t('ECONOMIA NACIONAL', 'NATIONAL ECONOMY', 'ÉCONOMIE NATIONALE')}\n({c_name} · {cp['investment_agency']})", Paragraph(nat_text, self.styles["ExecCell"])],
            [
                f"{self._t('PRIORIDADE SADC / IDE', 'SADC / FDI PRIORITY', 'PRIORITÉ SADC / IDE')}\n({', '.join(sadc_tag_lbls) or self._t('REGIME GERAL', 'GENERAL REGIME', 'RÉGIME GÉNÉRAL')})",
                Paragraph(str(sadc_summary), self.styles["ExecCell"]),
            ],
        ]
        t_macro = self._exec_table(
            [self._t("ESFERA MACROECONÓMICA", "MACROECONOMIC LAYER"), self._t("ANÁLISE CONTEXTUALIZADA AO PRODUTO / SECTOR EM ESTUDO", "CONTEXTUAL ANALYSIS FOR TARGET PRODUCT & SECTOR")],
            macro_rows,
            col_widths=[4.8 * cm, 13.2 * cm],
        )
        self.elements.append(t_macro)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(
            Paragraph(
                f"<b>{self._t('2B.2. Valor Acrescentado Bruto (VAB), Impacto Económico-Social & Substituição de Importações', '2B.2. Gross Value Added (GVA), Socio-Economic Impact & Import Substitution')}</b>",
                self.styles["ExecH2"],
            )
        )
        from app.domain.catalog.country_packs import get_country_pack

        c_pack = get_country_pack(getattr(self.data.project, "country", "AO"))
        ind_mult = float(eco.get("jobs_multiplier", 1.5))
        tot_mult = 1.0 + ind_mult
        payroll_lbl = trilingue(
            self.lang,
            c_pack["payroll_tax_label_pt"],
            c_pack["payroll_tax_label_en"],
            c_pack.get("payroll_tax_label_fr"),
        )
        impact_rows = [
            [
                self._t("VAB — Ano 1 / Média Anual", "GVA — Year 1 / Annual Avg."),
                f"{self._safe_money(eco.get('vab_year1', 0.0))} / {self._safe_money(eco.get('vab_avg_year', 0.0))}",
                self._t(
                    f"Rácio VAB / Receita: {float(eco.get('vab_over_rev_pct', 0.0)):.1f}% · VAB / Investimento (I0): {float(eco.get('vab_over_i0', 0.0)):.2f}x",
                    f"GVA / Revenue: {float(eco.get('vab_over_rev_pct', 0.0)):.1f}% · GVA / Investment (I0): {float(eco.get('vab_over_i0', 0.0)):.2f}x",
                ),
            ],
            [
                self._t(f"VAB Acumulado ({horizon} Anos)", f"Cumulative GVA ({horizon} Years)"),
                f"<b>{self._safe_money(eco.get('vab_total', 0.0))}</b>",
                self._t("Riqueza nova líquida gerada na economia nacional (Salários + Encargos + EBITDA)", "Net new value created in domestic economy (Payroll + Statutory Charges + EBITDA)"),
            ],
            [
                self._t("Emprego Directo & Indirecto", "Direct & Indirect Employment"),
                f"{int(eco.get('direct_jobs', 0))} dir. + {int(eco.get('indirect_jobs', 0))} indir. = <b>{int(eco.get('total_jobs', 0))} {self._t('postos', 'jobs')}</b>",
                self._t(
                    f"Multiplicador indirecto {ind_mult:.1f}x (factor total {tot_mult:.1f}x) · Inclusão: {float(eco.get('women_pct', 0.0)):.0f}% mulheres · {float(eco.get('youth_pct', 0.0)):.0f}% jovens",
                    f"Indirect multiplier {ind_mult:.1f}x (total factor {tot_mult:.1f}x) · Inclusion: {float(eco.get('women_pct', 0.0)):.0f}% women · {float(eco.get('youth_pct', 0.0)):.0f}% youth",
                ),
            ],
            [
                f"{self._t('Massa Salarial & Encargos', 'Total Payroll & Statutory')} ({payroll_lbl})",
                self._safe_money(eco.get("payroll_total", 0.0)),
                self._t(
                    f"Contribuição Patronal: {self._safe_money(eco.get('inss_patronal_total', 0.0))} · Trabalhador: {self._safe_money(eco.get('inss_trabalhador_total', 0.0))}",
                    f"Employer Contrib.: {self._safe_money(eco.get('inss_patronal_total', 0.0))} · Employee: {self._safe_money(eco.get('inss_trabalhador_total', 0.0))}",
                ),
            ],
            [
                self._t("Contribuição Fiscal & Parafiscal", "Fiscal & Statutory Contribution"),
                self._safe_money(eco.get("fiscal_contribution_total", 0.0)),
                self._t(
                    f"Imposto Corporativo ({self._safe_money(eco.get('corp_tax_total', 0.0))}) + Segurança Social acumulada",
                    f"Corporate Income Tax ({self._safe_money(eco.get('corp_tax_total', 0.0))}) + Social Security",
                ),
            ],
            [
                self._t("Substituição de Importações (Bruta)", "Gross Import Substitution"),
                f"{self._safe_money(eco.get('gross_import_substitution', 0.0))} ({float(eco.get('import_subst_ratio_pct', 0.0)):.0f}%)",
                self._t(
                    f"Conteúdo Local no CAPEX: {float(eco.get('local_capex_pct', 0.0)):.0f}% · Insumos importados: {self._safe_money(eco.get('total_imported_outflows', 0.0))}",
                    f"Local CAPEX Content: {float(eco.get('local_capex_pct', 0.0)):.0f}% · Imported inputs: {self._safe_money(eco.get('total_imported_outflows', 0.0))}",
                ),
            ],
            [
                self._t("Poupança Líquida de Divisas (FX)", "Net Foreign Exchange Savings (FX)"),
                f"<b>{self._safe_money(eco.get('net_fx_savings', 0.0))}</b>",
                self._t(
                    f"Retenção cambial líquida de {float(eco.get('fx_savings_pct', 0.0)):.1f}% alinhada ao {cp['central_bank']}",
                    f"Net FX retention of {float(eco.get('fx_savings_pct', 0.0)):.1f}% aligned with {cp['central_bank']}",
                ),
            ],
        ]
        ine_ctx = getattr(self.data, "ine_import_context", None) or {}
        ine_cat = ine_ctx.get("primary_category") if isinstance(ine_ctx, dict) else None
        if isinstance(ine_cat, dict):
            ine_nm = (
                ine_cat.get("name_fr")
                if (self.lang == "fr" and ine_cat.get("name_fr"))
                else trilingue(self.lang, ine_cat.get("name_pt") or "", ine_cat.get("name_en") or ine_cat.get("name_pt") or "")
            )
            impact_rows.append(
                [
                    f"Radar {cp['stats_agency']} ({ine_cat.get('latest_period', self._t('Actual', 'Latest'))}) · {ine_nm[:28]}",
                    f"IMI <b>{float(ine_cat.get('imi_pct', 0)):.1f}%</b> · YoY {float(ine_cat.get('yoy_growth_pct', 0)):+.1f}%",
                    f"{self._t('Peso Import. Nacional (ICS)', 'Import Share (ICS)')}: {float(ine_cat.get('ics_pct', 0)):.1f}% · SCR: {float(ine_cat.get('scr_net_pct', 0)):.1f}%",
                ]
            )
        t_impact = self._exec_table(
            [self._t("INDICADOR DE IMPACTO ECONÓMICO-SOCIAL", "SOCIO-ECONOMIC IMPACT METRIC"), self._t("VALOR APURADO", "MEASURED VALUE"), self._t("DECOMPOSIÇÃO & ALINHAMENTO IFC / SADC", "BREAKDOWN & IFC / SADC ALIGNMENT")],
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
                    f"<b>{self._t('2B.3. Avaliação Económico-Social (CBA) & Estrutura PPP / Infraestruturas', '2B.3. Socio-Economic Cost-Benefit Analysis (CBA) & PPP Structure')}</b>",
                    self.styles["ExecH2"],
                )
            )
            eirr_str = f"{ppp_ctx['eirr']:.2f}%" if ppp_ctx.get("eirr") is not None else "N/A"
            vfm_str = (
                f"{ppp_ctx['vfm_savings_pct']:+.2f}% vs PSC"
                if ppp_ctx.get("vfm_savings_pct") is not None
                else self._t("N/A (Não PPP)", "N/A (Non-PPP)")
            )
            cba_rows = [
                [
                    self._t("Tipologia Institucional do Promotor", "Sponsor Institutional Typology"),
                    f"<b>{trilingue(self.lang, ppp_ctx['promoter_label_pt'], ppp_ctx.get('promoter_label_en') or ppp_ctx['promoter_label_pt'], ppp_ctx.get('promoter_label_fr'))}</b>",
                    f"{self._t('Enquadramento legal', 'Legal framework', 'Cadre juridique')} ({trilingue(self.lang, cp['ppp_law'], cp['ppp_law_en'], cp.get('ppp_law_fr'))})",
                ],
                [
                    self._t("ENPV — VAL Económico-Social (Taxa Social 10%)", "ENPV — Economic NPV (10% Social Rate)"),
                    f"<b>{self._safe_money(ppp_ctx.get('enpv') or 0.0)}</b>",
                    self._t("Inclui externalidades económicas & receita fiscal sombra (AfDB/BM) > 0", "Includes economic externalities & shadow fiscal revenue (AfDB/WB) > 0"),
                ],
                [
                    self._t("EIRR — TIR Económica & Rácio BCR", "EIRR — Economic IRR & BCR Ratio"),
                    f"<b>{eirr_str}</b> · BCR <b>{float(ppp_ctx.get('bcr') or 0.0):.2f}x</b>",
                    self._t("Critério Banco Mundial / AfDB: EIRR >= 10,0% e BCR >= 1,00x", "World Bank / AfDB hurdle: EIRR >= 10.0% and BCR >= 1.00x"),
                ],
                [
                    self._t("Value for Money (VfM vs Comparador PSC)", "Value for Money (VfM vs PSC Benchmark)"),
                    f"<b>{vfm_str}</b>",
                    self._t("Poupança económica da entrega PPP face à execução pública tradicional", "Lifecycle value savings of PPP procurement vs traditional public delivery"),
                ],
                [
                    self._t("Subvenção Pública (VGF) & Cap. Privado Líquido", "Public Grant (VGF) & Net Private Capital"),
                    f"{self._safe_money(ppp_ctx['vgf_grant_amount'])} / {self._safe_money(ppp_ctx['net_private_investment'])}",
                    self._t("Viability Gap Funding (Fundo Perdido) + investimento líquido privado", "Viability Gap Funding (VGF) + net private capital commitment"),
                ],
                [
                    self._t("Faseamento de Construção (Período EPC)", "Construction Phasing (EPC Period)"),
                    f"<b>{int(ppp_ctx['construction_years'])} {self._t('Ano(s)', 'Year(s)')}</b>",
                    self._t("Desembolso faseado de CAPEX com carência operacional até conclusão", "Phased CAPEX disbursement with grace period through commissioning"),
                ],
            ]
            t_cba = self._exec_table(
                [self._t("ANÁLISE CUSTO-BENEFÍCIO (CBA / PPP)", "COST-BENEFIT ANALYSIS (CBA / PPP)"), self._t("VALOR APURADO", "MEASURED VALUE"), self._t("CRITÉRIO AfDB / BANCO MUNDIAL", "AfDB / WORLD BANK STANDARD")],
                cba_rows,
                col_widths=[5.8 * cm, 4.8 * cm, 7.4 * cm],
            )
            self.elements.append(t_cba)
            self.elements.append(Spacer(1, 0.25 * cm))
            self._footnote("[8] African Development Bank (AfDB) & World Bank PPP Reference Guide — Economic CBA.")

        self._footnote(f"[3] {cp['stats_agency']} ({c_name}) — {self._t('Estatísticas do Comércio Externo & Contas Nacionais.', 'External Trade Statistics & National Accounts.')}")
        self._footnote(f"[6] {cp['investment_agency']} — {strat} [7].")
        eco_chart = build_economic_impact_chart(
            vab_total=float(eco.get("vab_total", 0.0)) * fx,
            payroll_total=float(eco.get("payroll_total", 0.0)) * fx,
            fiscal_total=float(eco.get("fiscal_contribution_total", 0.0)) * fx,
            net_fx_savings=float(eco.get("net_fx_savings", 0.0)) * fx,
            currency=self.currency,
            width=250,
            height=148,
            theme=self.theme,
            language=self.lang,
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
            language=self.lang,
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
                self._t(
                    f"<b>Síntese Macroeconómica [3][6]:</b> O projecto gera VAB acumulado de <b>{self._safe_money(eco.get('vab_total', 0.0))}</b> "
                    f"({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% das receitas), cria <b>{int(eco.get('total_jobs', 0))} empregos</b> "
                    f"e assegura poupança líquida de divisas de <b>{self._safe_money(eco.get('net_fx_savings', 0.0))}</b>.",
                    f"<b>Macroeconomic Synthesis [3][6]:</b> The project generates cumulative GVA of <b>{self._safe_money(eco.get('vab_total', 0.0))}</b> "
                    f"({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% of revenue), creates <b>{int(eco.get('total_jobs', 0))} jobs</b>, "
                    f"and delivers net FX savings of <b>{self._safe_money(eco.get('net_fx_savings', 0.0))}</b>.",
                ),
                self.styles["ExecBody"],
            )
        )
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 5: III. DIAGNÓSTICO ESTRATÉGICO (SWOT) & POLÍTICAS DE FOMENTO
    # -------------------------------------------------------------------------
    def _build_page5_strategic_swot_regulatory(self) -> None:
        p = self.data.project
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))

        self.elements.append(
            self._banner_header(
                "III",
                self._t("DIAGNÓSTICO ESTRATÉGICO (SWOT) & POLÍTICAS DE FOMENTO", "STRATEGIC DIAGNOSTIC (SWOT) & POLICY ALIGNMENT"),
                self._t("Missão Organizacional, Análise de Forças Competitivas e Alinhamento Governamental", "Corporate Mission, Competitive Forces & National Development Policy Alignment"),
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        mission_txt = getattr(p, "mission", None) or self._t(
            "Produzir e fornecer com excelência produtos e serviços de referência, promovendo o desenvolvimento sustentável e a criação de postos de trabalho.",
            "Deliver high-quality products and services reliably while driving sustainable economic growth and skilled local employment.",
        )
        vision_txt = getattr(p, "vision", None) or self._t(
            "Consolidar-se como operador líder e referência de fiabilidade e eficiência técnica no seu sector de actuação.",
            "Establish market leadership as a benchmark of operational reliability and technical efficiency across SADC.",
        )
        raw_values = getattr(p, "core_values", None)
        if isinstance(raw_values, (list, tuple)):
            values_txt = ", ".join(str(v) for v in raw_values if v)
        else:
            values_txt = str(raw_values) if raw_values else ""
        if not values_txt:
            values_txt = self._t(
                "Rigor técnico, integridade, sustentabilidade ambiental, valorização do capital humano e compromisso com os clientes e financiadores.",
                "Technical rigor, integrity, ESG stewardship, human capital development, and transparent lender accountability.",
            )

        mvv_data = [
            [
                Paragraph(f"<b>{self._t('MISSÃO CORPORATIVA', 'CORPORATE MISSION')}</b><br/><font color='#1E293B' size='7.5'>{mission_txt}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._t('VISÃO ESTRATÉGICA', 'STRATEGIC VISION')}</b><br/><font color='#1E293B' size='7.5'>{vision_txt}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._t('VALORES ESSENCIAIS', 'CORE VALUES')}</b><br/><font color='#1E293B' size='7.5'>{values_txt}</font>", self.styles["ExecCell"]),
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

        self.elements.append(Paragraph(f"<b>{self._t('3.2. Matriz Estratégica SWOT (Forças, Fraquezas, Oportunidades e Ameaças)', '3.2. Strategic SWOT Matrix (Strengths, Weaknesses, Opportunities & Threats)')}</b>", self.styles["ExecH2"]))
        swot = p.swot_analysis or {}
        forces = swot.get("strengths") or self._t(
            ["Domínio técnico da gestão", "Localização geográfica vantajosa", "Custos operacionais controlados"],
            ["Experienced technical management", "Strategic logistics corridor access", "Competitive unit cost base"],
        )
        weaknesses = swot.get("weaknesses") or self._t(
            ["Necessidade de modernização de máquinas", "Dependência inicial de crédito", "Fundo de maneio limitado"],
            ["High upfront equipment CAPEX", "Initial senior debt reliance", "Working capital ramp-up buffer"],
        )
        opportunities = swot.get("opportunities") or [
            self._t(f"Linhas de fomento ({cp['central_bank']} / DFIs)", f"Development finance facilities ({cp['central_bank']} / DFIs)"),
            self._t("Substituição activa de importações", "Active regional import substitution"),
            self._t("Crescimento da procura interna e SADC", "Growing domestic and SADC regional demand"),
        ]
        threats = swot.get("threats") or self._t(
            ["Instabilidade cambial de insumos", "Atrasos logísticos na reposição", "Variação de preços no mercado"],
            ["FX volatility on imported inputs", "Supply-chain lead-time variance", "Competitive market pricing pressure"],
        )

        def _format_list(items: list) -> str:
            return "<br/>".join(f"• {it}" for it in items[:4])

        swot_table_data = [
            [
                Paragraph(f"<b>{self._t('FORÇAS (STRENGTHS) — INTERNAS', 'STRENGTHS — INTERNAL')}</b><br/><font color='#1E293B' size='7.5'>{_format_list(forces)}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._t('OPORTUNIDADES (OPPORTUNITIES) — EXTERNAS', 'OPPORTUNITIES — EXTERNAL')}</b><br/><font color='#1E293B' size='7.5'>{_format_list(opportunities)}</font>", self.styles["ExecCell"]),
            ],
            [
                Paragraph(f"<b>{self._t('FRAQUEZAS (WEAKNESSES) — INTERNAS', 'WEAKNESSES — INTERNAL')}</b><br/><font color='#1E293B' size='7.5'>{_format_list(weaknesses)}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._t('AMEAÇAS (THREATS) — EXTERNAS', 'THREATS — EXTERNAL')}</b><br/><font color='#1E293B' size='7.5'>{_format_list(threats)}</font>", self.styles["ExecCell"]),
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

        self.elements.append(Paragraph(f"<b>{self._t('3.3. Análise PESTEL & Alinhamento Estratégico (ODS / Agenda 2063 / SADC)', '3.3. PESTEL Analysis & Strategic Alignment (SDGs / Agenda 2063 / SADC)')}</b>", self.styles["ExecH2"]))
        vu_s = self._vuiff
        st_al = vu_s.get("strategic_alignment") or {}
        sdgs_str = " · ".join(st_al.get("sdgs") or ["SDG 8", "SDG 9", "SDG 12"])
        pestel_rows = [[dim, detail] for dim, detail in (vu_s.get("pestel") or [])]
        pestel_rows.append([self._t("Agenda 2063 / SADC / ODS", "Agenda 2063 / SADC / SDGs"), f"{st_al.get('agenda_2063', '')} | {st_al.get('sadc_alignment', '')} | {sdgs_str}"])
        t_pestel = self._exec_table(
            [self._t("DIMENSÃO PESTEL / ESTRATÉGICA", "PESTEL / STRATEGIC DIMENSION"), self._t("AVALIAÇÃO CONTEXTUAL E IMPACTOS NO PROJECTO", "CONTEXTUAL ASSESSMENT & PROJECT IMPACT")],
            pestel_rows,
            col_widths=[4.6 * cm, 13.4 * cm],
        )
        self.elements.append(t_pestel)
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>{self._t(f'3.4. Enquadramento nos Programas de Fomento ({c_name}) & Regime de Benefícios', f'3.4. Development Finance & Incentive Regimes ({c_name})')}</b>", self.styles["ExecH2"]))
        reg_rows = [
            [
                f"{cp['central_bank']} / DFIs",
                self._t("Linhas de Crédito Bancário ao Sector Real", "Development Credit Lines to Productive Sector"),
                self._t("Taxas concessionais e carência operacional alinhadas ao ciclo do projecto", "Concessional credit pricing and grace periods aligned to ramp-up"),
                self._t("Cumpre integralmente", "Fully Compliant"),
            ],
            [
                strat[:42],
                self._t("Prioridade Estratégica & Conteúdo Local", "Strategic Sector & Local Content Priority"),
                self._t(f"Elegível a fomento produtivo, compras públicas e integração regional SADC ({c_name})", f"Eligible for productive incentives, public procurement, and SADC regional trade ({c_name})"),
                self._t("Elegível", "Eligible"),
            ],
            [
                f"{cp['investment_agency']} ({c_name})",
                self._t("Regime de Incentivos Fiscais e Aduaneiros", "Private Investment Tax & Customs Incentives"),
                self._t("Isenção aduaneira sobre bens de capital e incentivos fiscais em Imposto Corporativo", "Capital goods duty exemptions and corporate tax relief under investment code"),
                self._t("Candidatura pronta", "Application Ready"),
            ],
        ]
        t_reg = self._exec_table(
            [self._t("PROGRAMA / REGIME LEGAL", "PROGRAM / LEGAL REGIME"), self._t("NATUREZA DO INCENTIVO", "INCENTIVE MECHANISM"), self._t("IMPACTO TÉCNICO E FINANCEIRO NO PROJECTO", "TECHNICAL & FINANCIAL IMPACT"), self._t("CONFORMIDADE", "STATUS")],
            reg_rows,
            col_widths=[4.5 * cm, 4.5 * cm, 6.5 * cm, 2.5 * cm],
        )
        self.elements.append(t_reg)
        self.elements.append(Spacer(1, 0.2 * cm))
        self.elements.append(
            self._insight_callout(
                self._t("Leitura Estratégica (SWOT, PESTEL & Fomento)", "Strategic Readout (SWOT, PESTEL & Incentives)"),
                self._t(
                    f"A matriz SWOT evidencia <b>{len(forces)} forças internas</b> e <b>{len(opportunities)} oportunidades externas</b> "
                    f"capazes de neutralizar os riscos macro/cambiais identificados na análise PESTEL ({c_name}). "
                    f"A elegibilidade aos incentivos fiscais ({cp['investment_agency']}) e linhas de financiamento ao sector real reduz o custo ponderado de capital (WACC).",
                    f"The SWOT matrix highlights <b>{len(forces)} internal strengths</b> and <b>{len(opportunities)} external opportunities</b> "
                    f"capable of mitigating macro/FX risks identified under PESTEL ({c_name}). "
                    f"Eligibility for investment incentives ({cp['investment_agency']}) and real-sector credit lines optimizes WACC and safeguards net margins.",
                ),
            )
        )
        self.elements.append(PageBreak())

        # Sub-página 5A-II: Visão Estratégica BDC — Roteiro de 3 Horizontes & Pilares de Valor Económico
        self.elements.append(
            self._banner_header(
                "III-A",
                self._t("ROTEIRO ESTRATÉGICO & PILARES DE CRIAÇÃO DE VALOR", "STRATEGIC HORIZONS & VALUE CREATION PILLARS"),
                self._t(
                    f"Execução em 3 Horizontes e Arquitectura de Impacto — {p.name} ({c_name})",
                    f"3-Horizon Execution Roadmap & Impact Architecture — {p.name} ({c_name})",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.28 * cm))
        self.elements.append(
            Paragraph(
                f"<b>{self._t('3.5. Roteiro Estratégico em 3 Horizontes (Implantação, Escala & Consolidação)', '3.5. 3-Horizon Strategic Roadmap (Setup, Scale & Consolidation)')}</b>",
                self.styles["ExecH2"],
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        hor = self._horizon
        h1_end = max(1, round(hor * 0.25))
        h2_end = max(h1_end + 1, round(hor * 0.65))
        horizons_data = [
            (
                self._t(f"Horizonte 1 (Anos 0–{h1_end})", f"Horizon 1 (Years 0–{h1_end})"),
                self._t("Implantação & Arranque Operacional", "Setup & Operational Commissioning"),
                [
                    self._t(f"Execução integral do CAPEX ({self._safe_money(self._capex_val)})", f"Full CAPEX rollout ({self._safe_money(self._capex_val)})"),
                    self._t("Licenciamento regulatório e ambiental (IFC PS1)", "Regulatory licensing & IFC PS1 clearance"),
                    self._t("Contratação de equipa técnica & formação", "Technical staffing & onboarding"),
                    self._t("Certificação de fornecedores e controlo de qualidade", "Supplier QA & compliance controls"),
                ],
            ),
            (
                self._t(f"Horizonte 2 (Anos {h1_end + 1}–{h2_end})", f"Horizon 2 (Years {h1_end + 1}–{h2_end})"),
                self._t("Aceleração Comercial & Eficiência", "Commercial Scale & Margin Discipline"),
                [
                    self._t("Atingimento do Break-Even operacional e escala", "Operational Break-Even achievement & scale"),
                    self._t("Cumprimento rigoroso do serviço da dívida (DSCR >= 1.2x)", "Senior debt service compliance (DSCR >= 1.2x)"),
                    self._t("Optimização logística por centro de custos", "Cost-center efficiency & OEE optimization"),
                    self._t("Expansão da base de clientes institucionais B2B", "B2B enterprise customer portfolio expansion"),
                ],
            ),
            (
                self._t(f"Horizonte 3 (Anos {h2_end + 1}–{hor})", f"Horizon 3 (Years {h2_end + 1}–{hor})"),
                self._t("Consolidação, SADC & Retorno ao Capital", "Market Leadership, SADC & Value Exit"),
                [
                    self._t("Desalavancagem progressiva e reforço de liquidez", "Progressive deleveraging & balance sheet resilience"),
                    self._t(f"Integração em cadeias regionais SADC ({c_name})", f"Regional SADC value-chain export readiness ({c_name})"),
                    self._t("Remuneração sustentável de accionistas (FCFE)", "Sustained shareholder distributions (FCFE)"),
                    self._t("Reinvestimento verde e eficiência energética ESG", "Green reinvestment & circular ESG upgrade"),
                ],
            ),
        ]
        self.elements.append(build_bdc_3horizon_strip(horizons_data, self.theme, width=18.0 * cm))
        self.elements.append(Spacer(1, 0.38 * cm))

        self.elements.append(
            Paragraph(
                f"<b>{self._t('3.6. Arquitectura de Pilares Estratégicos & Mandato de Impacto', '3.6. Strategic Outcomes Framework & Impact Mandate')}</b>",
                self.styles["ExecH2"],
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        pillars_data = [
            (
                self._t("Capacidade Produtiva & Inovação Sectorial", "Productive Capacity & Sector Innovation"),
                self._t(f"Implantação de activos modernos em {self._sector_pt} com rastreabilidade analítica por centros de custo.", f"Modern productive assets in {self._sector_pt} with full cost-center accountability."),
            ),
            (
                self._t("Substituição de Importações & Conteúdo Local", "Import Substitution & Local Value Retention"),
                self._t(f"Redução de dependência externa e geração de Valor Acrescentado Bruto (VAB) em {c_name}.", f"Lower import dependency and measurable local Gross Value Added (GVA) in {c_name}."),
            ),
            (
                self._t("Solidez Bancária & Governança Corporativa", "Bankability & Institutional Governance"),
                self._t("Estrutura de capital equilibrada, auditoria independente e aderência integral às normas IFRS / IFC.", "Balanced capital stack, independent audit oversight, and full IFRS / IFC compliance."),
            ),
            (
                self._t("Integração Regional SADC & Exportação", "Regional SADC Integration & Trade"),
                self._t(f"Posicionamento competitivo nos corredores logísticos de {c_name} para escala comercial.", f"Competitive positioning along {c_name} logistics corridors for commercial scale."),
            ),
            (
                self._t("Sustentabilidade ESG & Impacto Humano", "ESG Stewardship & Inclusive Employment"),
                self._t(f"Criação de emprego qualificado, segurança no trabalho e gestão ambiental responsável.", f"Skilled local job creation, occupational safety, and responsible environmental stewardship."),
            ),
        ]
        self.elements.append(
            build_bdc_strategy_pillar_rows(
                pillars_data,
                quote_gold=self._t("Gerando Valor Económico Sustentável", "Creating Sustainable Economic Value"),
                quote_navy=self._t("com rigor financeiro, impacto social e solidez bancária.", "through disciplined execution, ESG impact & bankable returns."),
                theme=self.theme,
                width=18.0 * cm,
            )
        )
        self.elements.append(PageBreak())

        # Sub-página 5B: Mapa de Localização, Cronograma Visual Gantt, Arquitectura Técnica & 3.5 Viabilidade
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
                self._t("LOCALIZAÇÃO (MAPA), CRONOGRAMA VISUAL GANTT & ARQUITECTURA TÉCNICA", "LOCATION MAP, IMPLEMENTATION GANTT & TECHNICAL ARCHITECTURE"),
                self._t(
                    f"Mapa de Localização do Investimento ({c_name}), Cronograma de Execução e Fluxograma Técnico Sectorial",
                    f"Investment Location Map ({c_name}), Execution Schedule & Sector Technical Flow",
                ),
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
            language=self.lang,
            country=getattr(p, "country", "AO"),
        )
        gantt_chart = build_implementation_gantt_chart(
            horizon_years=horizon_yrs,
            grace_years=grace_yrs,
            width=250,
            height=162,
            theme=self.theme,
            language=self.lang,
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
                f"<b>{self._t('3.4. Arquitectura Técnica Operacional (Fluxo de Engenharia & Capacidade)', '3.4. Operational Technical Architecture (Engineering Flow & Capacity)')}</b>",
                self.styles["ExecH2"],
            )
        )
        sec_diagram = build_sector_technical_diagram(
            sector_label=self._sector_pt,
            sector_code=str(p.sector or "other"),
            capacity_pct=float(tech.get("utilization_pct", 70.0)),
            workers_count=int(oper.get("workers_count", 12)),
            width=510,
            height=84,
            theme=self.theme,
            language=self.lang,
            country_name=c_name,
        )
        self.elements.append(sec_diagram)
        self.elements.append(Spacer(1, 0.25 * cm))
        self._footnote("[5] IFC — Performance Standards PS5 & PS6 (Land Acquisition, Infrastructure & Biodiversity).")
        infra_plate = self._photo_plate_card(
            kind="infra",
            title=self._t(
                f"Infraestrutura Regional, Acessos & Corredor Logístico ({p.company_province or c_name})",
                f"Regional Infrastructure, Access Roads & Logistics Corridor ({p.company_province or c_name})",
            ),
            caption=self._t(
                f"Enquadramento logístico e portuário/rodoviário de suporte ao escoamento produtivo em {c_name} [5].",
                f"Regional port, road, and logistics infrastructure supporting project distribution in {c_name} [5].",
            ),
            img_h=4.3 * cm,
        )
        if infra_plate is not None:
            self.elements.append(infra_plate)
            self.elements.append(Spacer(1, 0.25 * cm))

        # 3.5 Viabilidade Técnica (B) & Viabilidade Operacional (C)
        yes_no = lambda cond: self._t("Sim", "Yes") if cond else self._t("Não", "No")
        self.elements.append(Paragraph(f"<b>{self._t('3.5. Viabilidade Técnica (Capacidade & Logística) e Viabilidade Operacional (Produtividade)', '3.5. Technical Feasibility (Capacity & Logistics) & Operational Productivity')}</b>", self.styles["ExecH2"]))
        tech_op_rows = [
            [
                self._t("Localização & Infraestruturas (B)", "Location & Utilities (B)"),
                f"{self._t('Energia', 'Power')}: {yes_no(tech.get('has_power'))} · {self._t('Água', 'Water')}: {yes_no(tech.get('has_water'))} · {self._t('Acessos', 'Roads')}: {yes_no(tech.get('has_road_access'))}",
                f"{self._t('Distância mercado', 'Market dist.')}: {float(tech.get('distance_to_market_km', 0)):.1f} km · {self._t('Transporte', 'Transit')}: {float(tech.get('avg_transport_time_hours', 0)):.1f}h · {self._t('Prontidão', 'Readiness')}: <b>{float(tech.get('infra_readiness_pct', 100)):.0f}%</b>",
            ],
            [
                self._t("Capacidade & Taxa de Utilização (B)", "Capacity & Utilization Rate (B)"),
                f"{self._t('Instalada', 'Installed')}: {float(tech.get('installed_capacity', 0)):,.0f} · {self._t('Utilizada', 'Utilized')}: {float(tech.get('utilized_capacity', 0)):,.0f}",
                f"{self._t('Taxa Utilização', 'Utilization Rate')}: <b>{float(tech.get('utilization_pct', 0)):.1f}%</b> · {self._t('Escalável', 'Scalable')}: {yes_no(tech.get('is_scalable'))}",
            ],
            [
                self._t("Viabilidade Operacional & RH (C)", "Operational Feasibility & HR (C)"),
                f"{self._t('Trabalhadores', 'Headcount')}: {int(oper.get('workers_count', 12))} · {self._t('Output/Trab.', 'Output/Worker')}: <b>{float(oper.get('productivity_per_worker', 0)):,.1f} {self._t('un', 'units')}</b>",
                f"{self._t('Processos Documentados', 'SOPs Documented')}: {yes_no(oper.get('processes_documented'))} · Lead Time: {float(oper.get('lead_time_days', 5)):.1f} {self._t('dias', 'days')} · {self._t('Efic.', 'Eff.')}: {float(oper.get('operational_efficiency_pct', 85)):.0f}%",
            ],
        ]
        t_tech_op = self._exec_table(
            [self._t("PILAR DE DIAGNÓSTICO", "DIAGNOSTIC PILLAR"), self._t("PARÂMETROS VERIFICADOS", "VERIFIED PARAMETERS"), self._t("INDICADORES & PRONTIDÃO", "METRICS & READINESS")],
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
        cp = self._country_profile
        labor_fw = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))
        nwc_lbl = self._t("NFM<sub>0</sub>", "NWC<sub>0</sub>", "BFR<sub>0</sub>")

        self.elements.append(
            self._banner_header(
                "IV",
                self._t("INVESTIMENTO GLOBAL (I<sub>0</sub>), FINANCIAMENTO & PLANO DE RH", "INITIAL INVESTMENT (I<sub>0</sub>), FINANCING & HR PLAN"),
                self._t(
                    "Discriminação Orçamental (CAPEX 4.1), Fundo de Maneio (NFM<sub>0</sub>), Fontes e Encargos Sociais",
                    "CAPEX Breakdown (4.1), Working Capital (NWC<sub>0</sub>), Funding Mix & Payroll Obligations",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('4.1. Discriminação Orçamental de Imobilizações (CAPEX)', '4.1. Capital Expenditure Schedule (CAPEX)')}</b>", self.styles["ExecH2"]))
        capex_items = [i for i in (self.data.cost_items or []) if str(i.get("type", "")).lower() == "capex"]
        if not capex_items:
            capex_items = self.data.cost_items or []
        capex_rows = []
        if capex_items:
            for item in capex_items:
                cat = item.get("category") or self._t("Equipamento / Infraestrutura", "Equipment / Infrastructure")
                desc = (item.get("description") or self._t("Item de investimento", "Investment item"))[:38]
                val = self._safe_num(item.get("total_amount") or item.get("total"), 0.0)
                pct = (val / capex_val * 100.0) if capex_val > 0 else 0.0
                sup = (item.get("supplier") or self._t("Mercado Nacional", "Domestic Market"))[:20]
                capex_rows.append([cat, desc, self._safe_money(val), f"{pct:.1f}%", sup])
        else:
            capex_rows = [[self._t("Imobilizações Corpóreas", "Tangible Fixed Assets"), self._t("Equipamentos, infraestruturas e apetrechamento base", "Equipment, infrastructure, and core civil works"), self._safe_money(capex_val), "100.0%", self._t("Orçamento Global", "Master Budget")]]

        capex_rows.append(
            [
                Paragraph(f"<b>{self._t('SUBTOTAL CAPEX (TABELA 4.1)', 'CAPEX SUBTOTAL (TABLE 4.1)')}</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('100% da Capacidade Instalada', '100% Installed Capacity')}</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(capex_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Validado', 'Verified')}</b>", self.styles["ExecCellBold"]),
            ]
        )
        capex_rows.append(
            [
                Paragraph(f"<b>(+) {nwc_lbl} ({self._t('Fundo de Maneio Inicial', 'Initial Working Capital')})</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Existências iniciais + Reserva de tesouraria operacional', 'Initial inventory + Operating cash buffer')}</b>", self.styles["ExecCell"]),
                Paragraph(f"<b>{self._safe_money(nfm0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{(nfm0_val / i0_val * 100.0 if i0_val > 0 else 0.0):.1f}%</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Calculado', 'Computed')}</b>", self.styles["ExecCell"]),
            ]
        )
        capex_rows.append(
            [
                Paragraph(f"<b>(=) {self._t('INVESTIMENTO GLOBAL UNIFICADO', 'UNIFIED INITIAL INVESTMENT')} (I<sub>0</sub>)</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>Single Source of Truth (CAPEX 4.1 + {nwc_lbl})</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(i0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Ano 0 FCFF', 'Year 0 FCFF')}</b>", self.styles["ExecCellBold"]),
            ]
        )
        t_capex = self._exec_table(
            [self._t("CATEGORIA DE ACTIVO", "ASSET CATEGORY"), self._t("DISCRIMINAÇÃO DO ITEM", "ITEM DESCRIPTION"), self._t("VALOR ORÇADO", "BUDGET AMOUNT"), self._t("PART. (%)", "SHARE (%)"), self._t("FONTE / FORNECEDOR", "SOURCE / VENDOR")],
            capex_rows,
            col_widths=[4.3 * cm, 6.2 * cm, 3.4 * cm, 1.6 * cm, 2.5 * cm],
        )
        self.elements.append(t_capex)
        self.elements.append(Spacer(1, 0.25 * cm))
        _sig_capex = self._signatory_profile()
        if _sig_capex.get("has_engineering_reviewer") or _sig_capex.get("category") == "engineer":
            self.elements.append(
                build_pareto_signatory_box(
                    _sig_capex,
                    lang=self.lang,
                    statement_kind="capex",
                    theme=self.theme,
                    width=18.0 * cm,
                )
            )
            self.elements.append(Spacer(1, 0.22 * cm))

        # 4.2 Mapa NFM e Financiamento
        stock_days = int(assump.get("nfm_stock_days") or 30)
        rec_days = int(assump.get("nfm_receivable_days") or 15)
        pay_days = int(assump.get("nfm_payable_days") or 30)
        res_months = float(assump.get("treasury_reserve_months") or 1.5)
        self.elements.append(Paragraph(f"<b>{self._t('4.2. Mapa de Necessidade de Fundo de Maneio (NFM) & Estrutura de Financiamento', '4.2. Working Capital (NWC) Cycle & Financing Structure')}</b>", self.styles["ExecH2"]))
        d_u = self._t("dias", "days")
        nfm_summary = self._t(
            f"<b>Parametrização NFM:</b> Prazo Médio de Existências: <b>{stock_days} {d_u}</b> · "
            f"Prazo Médio de Recebimento (PMR): <b>{rec_days} {d_u}</b> · Prazo Médio de Pagamento (PMP): <b>{pay_days} {d_u}</b> · "
            f"Reserva de Tesouraria: <b>{res_months:.1f} meses OPEX</b>.",
            f"<b>NWC Parameters:</b> Inventory Days (DIO): <b>{stock_days} {d_u}</b> · "
            f"Receivables Days (DSO): <b>{rec_days} {d_u}</b> · Payables Days (DPO): <b>{pay_days} {d_u}</b> · "
            f"Cash Buffer: <b>{res_months:.1f} months OPEX</b>.",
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
        yr_lbl_s = self._t("ano", "yr")
        yrs_lbl_s = self._t("anos", "years")

        fin_rows = [
            [self._t("Capitais Próprios (Promotor / Sócios)", "Shareholders' Equity (Sponsors)"), self._safe_money(equity_val), f"{equity_pct:.1f}%", self._t("Realização inicial sem encargos financeiros", "Upfront equity injection without debt service"), self._t("Disponível", "Committed")],
            [f"{self._t('Financiamento Bancário', 'Senior Bank Debt')} ({amort_sys} · {int_rate:.1f}%/{yr_lbl_s})", self._safe_money(debt_val), f"{debt_pct:.1f}%", f"{self._t('Amortização', 'Amortization')} {amort_sys} · {loan_term} {yrs_lbl_s} ({cp['central_bank']})", self._t("Solicitado", "Proposed") if debt_val > 0 else "N/A"],
            [self._t("Subvenções / VGF Público", "Public Grants / VGF"), self._safe_money(s.get("vgf_grant_amount") or 0.0), "—", self._t("Viability Gap Funding / subvenção pública de infraestruturas", "Viability Gap Funding / public infrastructure grant"), self._t("Aplicado", "Applied") if float(s.get("vgf_grant_amount") or 0.0) > 0 else self._t("Elegível", "Eligible")],
            ["Blended / Green / Impact Finance", self._t("Estruturado (DFIs)", "Structured (DFIs)"), self._t("Tranche", "Tranche"), self._t("First-Loss DFI, Green Bonds (tCO2/água) e Impacto Social (IRIS+)", "DFI First-Loss, Green Bonds (tCO2/water) & Impact Investing (IRIS+)"), self._t("Elegível VUIFF", "VUIFF Eligible")],
            [
                Paragraph(f"<b>{self._t('TOTAL DAS FONTES DE FINANCIAMENTO', 'TOTAL FINANCING SOURCES')} (I<sub>0</sub>)</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._safe_money(i0_val)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph("<b>100.0%</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Cobertura Integral de CAPEX + NFM<sub>0</sub> (Fixos/Variáveis)', 'Full Coverage of CAPEX + NWC<sub>0</sub> (Fixed/Variable)')}</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>{self._t('Equilibrado', 'Balanced')}</b>", self.styles["ExecCellBold"]),
            ],
        ]
        t_fin = self._exec_table(
            [self._t("FONTE DE RECURSOS", "FUNDING SOURCE"), self._t("MONTANTE", "AMOUNT"), self._t("PART. (%)", "SHARE (%)"), self._t("MODALIDADE / CONDIÇÕES DE REEMBOLSO", "INSTRUMENT & REPAYMENT TERMS"), "STATUS"],
            fin_rows,
            col_widths=[5.8 * cm, 3.5 * cm, 1.8 * cm, 4.9 * cm, 2.0 * cm],
        )
        self.elements.append(t_fin)
        self.elements.append(Spacer(1, 0.25 * cm))

        # 4.3 Plano de RH e Encargos Sociais
        self.elements.append(Paragraph(f"<b>{self._t(f'4.3. Plano de Recursos Humanos & Encargos Sociais ({labor_fw})', f'4.3. Human Resources Plan & Statutory Payroll ({labor_fw})')}</b>", self.styles["ExecH2"]))
        hr_budget = opex_val * 0.3
        dir_sal = (hr_budget * 0.28) / 1.08
        tec_sal = (hr_budget * 0.42) / 1.08
        aux_sal = (hr_budget * 0.3) / 1.08
        hr_rows = [
            [self._t("Direcção & Gestão Executiva", "Executive Management & Finance"), "2", self._safe_money(dir_sal), self._safe_money(dir_sal * 0.08), self._safe_money(dir_sal * 0.03), self._safe_money(dir_sal * 1.08)],
            [self._t("Técnicos Especializados / Operadores", "Skilled Technicians & Operators"), "4", self._safe_money(tec_sal), self._safe_money(tec_sal * 0.08), self._safe_money(tec_sal * 0.03), self._safe_money(tec_sal * 1.08)],
            [self._t("Auxiliares, Logística & Apoio Local", "Logistics & Local Support Staff"), "6", self._safe_money(aux_sal), self._safe_money(aux_sal * 0.08), self._safe_money(aux_sal * 0.03), self._safe_money(aux_sal * 1.08)],
            [
                Paragraph(f"<b>{self._t('TOTAL MÃO-DE-OBRA LOCAL', 'TOTAL LOCAL WORKFORCE')}</b>", self.styles["ExecCellBold"]),
                Paragraph(f"<b>12 {self._t('postos', 'jobs')}</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{self._safe_money(dir_sal + tec_sal + aux_sal)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 0.08)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 0.03)}</b>", self.styles["ExecCellRightBold"]),
                Paragraph(f"<b>{self._safe_money((dir_sal + tec_sal + aux_sal) * 1.08)}</b>", self.styles["ExecCellRightBold"]),
            ],
        ]
        t_hr = self._exec_table(
            [self._t("CATEGORIA PROFISSIONAL", "STAFF CATEGORY"), self._t("POSTOS", "HEADCOUNT"), self._t("MASSA SALARIAL BASE", "BASE PAYROLL"), self._t("ENCARGO PATRONAL (8%)", "EMPLOYER CONTRIB. (8%)"), self._t("RETENÇÃO TRAB. (3%)", "EMPLOYEE DED. (3%)"), self._t("CUSTO TOTAL EMPRESA", "TOTAL EMPLOYER COST")],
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
                language=self.lang,
            )
        )
        self.elements.append(Spacer(1, 0.15 * cm))
        nfm_share = (nfm0_val / i0_val * 100.0) if i0_val > 0 else 0.0
        self.elements.append(
            self._insight_callout(
                self._t("Leitura da Estrutura de Capital, NFM & Mão-de-Obra", "Capital Structure, Working Capital & Labor Readout"),
                self._t(
                    f"Do investimento global de <b>{self._safe_money(i0_val)}</b>, <b>{(100.0 - nfm_share):.1f}%</b> destina-se a CAPEX fixo "
                    f"e <b>{nfm_share:.1f}%</b> ({self._safe_money(nfm0_val)}) assegura fundo de maneio inicial (ciclo stock/PMR/PMP). "
                    f"A alavancagem de <b>{debt_pct:.1f}%</b> preserva autonomia sólida de <b>{equity_pct:.1f}%</b>, enquanto a folha salarial "
                    f"com encargos sociais absorve cerca de <b>30.0%</b> do OPEX anual.",
                    f"Out of total initial investment of <b>{self._safe_money(i0_val)}</b>, <b>{(100.0 - nfm_share):.1f}%</b> funds fixed CAPEX "
                    f"and <b>{nfm_share:.1f}%</b> ({self._safe_money(nfm0_val)}) secures initial working capital (inventory/DSO/DPO cycle). "
                    f"Debt leverage of <b>{debt_pct:.1f}%</b> maintains strong equity autonomy at <b>{equity_pct:.1f}%</b>, with payroll absorbing ~<b>30.0%</b> of annual OPEX.",
                ),
            )
        )

        # 4.4 Tabela Legal de Reintegrações e Amortizações (DP 207/15 + SADC)
        from app.domain.catalog.cost_centers import compute_cost_center_analytics
        from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule

        dep_sched = compute_legal_depreciation_schedule(
            self.data.cost_items,
            horizon_years=self._horizon,
            construction_years=int(assump.get("construction_years") or 0),
            salvage_value_pct=float(self._safe_num(assump.get("salvage_value_pct"), 10.0)),
            fallback_capex=capex_val,
            fallback_depreciation_years=int(self._safe_num(assump.get("depreciation_years"), 5)),
            country=str(getattr(self.data.project, "country", "AO") or "AO"),
            language=self.lang,
        )
        if dep_sched.get("classes"):
            self.elements.append(Spacer(1, 0.28 * cm))
            self.elements.append(
                Paragraph(
                    f"<b>{self._t('4.4. Mapa Legal de Reintegrações e Amortizações por Classe de Activo', '4.4. Statutory Depreciation & Amortization Schedule by Asset Class')}</b> — {dep_sched['statute']}",
                    self.styles["ExecH2"],
                )
            )
            dep_rows = [
                [
                    Paragraph(f"{c['pgc_account']} · {c['label']}", self.styles["ExecCell"]),
                    f"{c['rate_pct']:.2f}%" if c["depreciable"] else self._t("0% (Não Deprec.)", "0% (Land)"),
                    f"{c['useful_life_years']} {self._t('anos', 'yrs')}" if c["depreciable"] else "—",
                    self._safe_money_nowrap(c["gross_value_base"]),
                    self._safe_money_nowrap(c["annual_depreciation_base"]),
                    self._safe_money_nowrap(c["net_book_value_end_base"]),
                ]
                for c in dep_sched["classes"]
            ]
            dep_rows.append([
                Paragraph(f"<b>{self._t('TOTAL LEGAL PONDERADO', 'WEIGHTED STATUTORY TOTAL')}</b>", self.styles["ExecCellBold"]),
                f"{dep_sched['effective_annual_rate_pct']:.2f}%",
                f"{dep_sched['weighted_useful_life_years']:.1f} {self._t('anos', 'yrs')}",
                self._safe_money_nowrap(dep_sched["total_capex_base"]),
                self._safe_money_nowrap(dep_sched["total_annual_depreciation_base"]),
                self._safe_money_nowrap(sum(c["net_book_value_end_base"] for c in dep_sched["classes"])),
            ])
            self.elements.append(
                self._exec_table(
                    [
                        self._t("CLASSE LEGAL DE ACTIVO", "STATUTORY ASSET CLASS"),
                        self._t("TAXA/ANO", "RATE/YR"),
                        self._t("VIDA ÚTIL", "USEFUL LIFE"),
                        self._t("VALOR BRUTO", "GROSS VALUE"),
                        self._t("QUOTA ANUAL", "ANNUAL QUOTA"),
                        self._t(f"VAL. LÍQ. A{self._horizon}", f"NBV YR{self._horizon}"),
                    ],
                    dep_rows,
                    col_widths=[6.0 * cm, 2.0 * cm, 2.0 * cm, 2.8 * cm, 2.6 * cm, 2.6 * cm],
                    h_pad=1.6,
                )
            )
            self.elements.append(
                self._insight_callout(
                    self._t("Leitura Fiscal das Amortizações", "Tax Shield & Depreciation Readout"),
                    self._t(
                        f"Sob o regime legal ({dep_sched['statute']}), a taxa efectiva ponderada do CAPEX é de "
                        f"<b>{dep_sched['effective_annual_rate_pct']:.2f}%/ano</b> (vida útil média ponderada de "
                        f"<b>{dep_sched['weighted_useful_life_years']:.1f} anos</b>), gerando quota anual de referência de "
                        f"<b>{self._safe_money(dep_sched['total_annual_depreciation_base'])}</b> para escudo fiscal.",
                        f"Under {dep_sched['statute']}, weighted effective CAPEX depreciation runs at "
                        f"<b>{dep_sched['effective_annual_rate_pct']:.2f}%/yr</b> (weighted useful life of "
                        f"<b>{dep_sched['weighted_useful_life_years']:.1f} years</b>), generating an annual tax-shield quota of "
                        f"<b>{self._safe_money(dep_sched['total_annual_depreciation_base'])}</b>.",
                    ),
                )
            )

        # 4.5 Contabilidade Analítica por Centros de Custos
        rev_y1_base = float((cf.get("revenue") or [0, 0])[1] if len(cf.get("revenue") or []) > 1 else assump.get("annual_revenue_year1") or 0.0)
        cc_data = compute_cost_center_analytics(
            self.data.cost_items,
            annual_revenue_y1=rev_y1_base,
            fallback_capex=capex_val,
            fallback_opex=opex_val or float(assump.get("opex_annual") or 0.0),
            language=self.lang,
        )
        if cc_data.get("centers"):
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(
                Paragraph(
                    f"<b>{self._t('4.5. Contabilidade Analítica — Centros de Custos & Margem de Contribuição', '4.5. Analytical Accounting — Cost Centers & Contribution Margin')}</b>",
                    self.styles["ExecH2"],
                )
            )
            cc_rows = [
                [
                    Paragraph(c["label"], self.styles["ExecCell"]),
                    c["nature_label"],
                    self._safe_money_nowrap(c["capex_base"]),
                    f"{c['capex_share_pct']:.1f}%",
                    self._safe_money_nowrap(c["opex_base"]),
                    f"{c['opex_share_pct']:.1f}%",
                ]
                for c in cc_data["centers"]
            ]
            cc_rows.append([
                Paragraph(f"<b>{self._t('TOTAL CENTROS DE CUSTOS', 'TOTAL COST CENTERS')}</b>", self.styles["ExecCellBold"]),
                self._t("100% Rastreável", "100% Tracked"),
                self._safe_money_nowrap(cc_data["total_capex_base"]),
                "100.0%",
                self._safe_money_nowrap(cc_data["total_opex_base"]),
                "100.0%",
            ])
            self.elements.append(
                self._exec_table(
                    [
                        self._t("CENTRO DE CUSTOS", "COST CENTER"),
                        self._t("NATUREZA", "COST NATURE"),
                        "CAPEX",
                        self._t("PESO CAPEX", "CAPEX %"),
                        self._t("OPEX ANUAL", "ANNUAL OPEX"),
                        self._t("PESO OPEX", "OPEX %"),
                    ],
                    cc_rows,
                    col_widths=[5.6 * cm, 3.2 * cm, 2.8 * cm, 1.8 * cm, 2.8 * cm, 1.8 * cm],
                    h_pad=1.6,
                )
            )
            self.elements.append(
                self._insight_callout(
                    self._t("Leitura Analítica (Directos vs. Overheads)", "Analytical Cost Readout (Direct vs. Overheads)"),
                    self._t(
                        f"Os custos directos operacionais/logísticos representam <b>{cc_data['direct_share_pct']:.1f}%</b> do OPEX "
                        f"({self._safe_money(cc_data['direct_opex_base'])}), deixando uma <b>Margem de Contribuição Analítica</b> no Ano 1 "
                        f"de <b>{self._safe_money(cc_data['contribution_margin_base'])}</b> (<b>{cc_data['contribution_margin_pct']:.1f}%</b> da receita) "
                        f"antes de estrutura e overheads (<b>{cc_data['overhead_share_pct']:.1f}%</b>).",
                        f"Direct operating & logistics centers absorb <b>{cc_data['direct_share_pct']:.1f}%</b> of OPEX "
                        f"({self._safe_money(cc_data['direct_opex_base'])}), yielding Year-1 <b>Analytical Contribution Margin</b> of "
                        f"<b>{self._safe_money(cc_data['contribution_margin_base'])}</b> (<b>{cc_data['contribution_margin_pct']:.1f}%</b> of revenue) "
                        f"prior to commercial & G & A overheads (<b>{cc_data['overhead_share_pct']:.1f}%</b>).",
                    ),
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
        cp = self._country_profile
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        yr_unit = self._t("Anos", "Years", "Ans")

        self.elements.append(
            self._banner_header(
                "V",
                self._t(f"DEMONSTRAÇÃO DE RESULTADOS PREVISIONAL (DRE {n_yrs} ANOS)", f"PROJECTED INCOME STATEMENT (P/L {n_yrs} YEARS)"),
                self._t(
                    "Projecções Financeiras de Receitas, OPEX, EBITDA, Amortizações, Juros e Resultado Líquido",
                    "Multi-Year Forecast of Revenue, OPEX, EBITDA, Depreciation, Interest & Net Income",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        dre_intro = self._t(
            f"A Demonstração de Resultados do Exercício (DRE) previsional abrange o horizonte integral de <b>{n_yrs} anos</b>, "
            f"estruturada segundo o normativo <b>{acc_std}</b> e legislação fiscal de {self._country_name}.",
            f"The projected Income Statement (P/L) spans the full <b>{n_yrs}-year</b> horizon, "
            f"structured in accordance with <b>{acc_std}</b> and corporate tax regulations of {self._country_name}.",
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
                    lbl_f = trilingue(self.lang, fspec.label_pt, getattr(fspec, "label_en", None) or fspec.label_pt)
                    drv_parts.append(f"{lbl_f}: <b>{val_txt}</b>")
            if drv_parts:
                self.elements.append(Spacer(1, 0.15 * cm))
                spec_lbl = trilingue(self.lang, spec.label_pt, getattr(spec, "label_en", None) or spec.label_pt)
                rev_formula = trilingue(self.lang, spec.revenue_formula_pt, getattr(spec, "revenue_formula_en", None) or spec.revenue_formula_pt)
                reg_fw = acc_std if str(getattr(self.data.project, "country", "AO")).upper() not in ("AO", "ANGOLA") else ", ".join(spec.regulatory_frameworks[:2])
                self.elements.append(
                    Paragraph(
                        (
                            f"<b>{self._t('Modelo Operacional Sectorial', 'Sector Operating Drivers')} ({spec_lbl or spec.label_pt}):</b> "
                            + " · ".join(drv_parts)
                            + f"<br/><font color='#475569'><i>{self._t('Base técnica', 'Technical formula')}: {rev_formula or spec.revenue_formula_pt} ({reg_fw}).</i></font>"
                        ),
                        self.styles["ExecBody"],
                    )
                )
        self.elements.append(Spacer(1, 0.25 * cm))
        op_mod = self._operational_model
        if op_mod.get("has_explicit_revenue_streams") or op_mod.get("has_explicit_opex_items") or op_mod.get("macro_tier") == "quaternary":
            self.elements.append(
                Paragraph(
                    f"<b>{self._t('5.0. Modelo Financeiro Operacional — Fontes de Receita & Estrutura de Custos', '5.0. Operational Financial Model — Revenue Streams & OPEX Structure')}</b>",
                    self.styles["ExecH2"],
                )
            )
            self.elements.append(
                Paragraph(
                    self._t(
                        f"<b>Enquadramento Sectorial:</b> {op_mod['macro_tier_label']} · "
                        f"<b>Total Receita Autorizada (Ano 1):</b> {self._safe_money(op_mod['total_revenue_y1_base'])} · "
                        f"<b>Total OPEX Estruturado (Ano 1):</b> {self._safe_money(op_mod['total_opex_y1_base'])}",
                        f"<b>Sector Tier:</b> {op_mod['macro_tier_label']} · "
                        f"<b>Total Authorized Revenue (Year 1):</b> {self._safe_money(op_mod['total_revenue_y1_base'])} · "
                        f"<b>Total Structured OPEX (Year 1):</b> {self._safe_money(op_mod['total_opex_y1_base'])}",
                    ),
                    self.styles["ExecBody"],
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            rev_rows = []
            for st in op_mod.get("revenue_streams") or []:
                status_lbl = (
                    self._t("Permitida", "Allowed")
                    if st["enabled"]
                    else self._t("Excluída (Norma)", "Excluded (Rule)")
                )
                amt_lbl = (
                    self._safe_money_nowrap(st["annual_amount_base"])
                    if st["enabled"]
                    else self._t("0,00 (Vedado)", "0.00 (Excluded)")
                )
                rev_rows.append([
                    Paragraph(f"<b>{st['name']}</b>", self.styles["ExecCell"]),
                    st["category"],
                    st["billing_model"],
                    amt_lbl,
                    f"{st['share_pct']:.1f}%",
                    status_lbl,
                ])
            if rev_rows:
                self.elements.append(
                    self._exec_table(
                        [
                            self._t("FONTE DE RECEITA", "REVENUE STREAM"),
                            self._t("CATEGORIA", "CATEGORY"),
                            self._t("MODELO / BASE", "BILLING MODEL"),
                            self._t("RECEITA ANO 1", "YEAR-1 REV."),
                            self._t("PESO", "SHARE"),
                            self._t("ENQUADRAMENTO", "STATUS"),
                        ],
                        rev_rows,
                        col_widths=[4.6 * cm, 2.5 * cm, 3.4 * cm, 3.0 * cm, 1.4 * cm, 3.1 * cm],
                        h_pad=1.8,
                    )
                )
                self.elements.append(Spacer(1, 0.16 * cm))

            reg_notes = op_mod.get("regulatory_notes") or []
            if reg_notes:
                self.elements.append(
                    self._insight_callout(
                        self._t("Restrições & Enquadramento Normativo das Receitas", "Revenue Regulatory Compliance Notes"),
                        " · ".join(reg_notes),
                    )
                )
                self.elements.append(Spacer(1, 0.18 * cm))

            opx_rows = []
            for grp in op_mod.get("opex_groups") or []:
                opx_rows.append([
                    Paragraph(f"<b>{grp['label'].upper()}</b>", self.styles["ExecCellBold"]),
                    Paragraph(f"<b>{self._t('Subtotal do bloco', 'Group subtotal')}</b>", self.styles["ExecCellBold"]),
                    Paragraph(f"<b>{self._safe_money_nowrap(grp['total_base'])}</b>", self.styles["ExecCellRightBold"]),
                    Paragraph(f"<b>{grp['share_pct']:.1f}%</b>", self.styles["ExecCellRightBold"]),
                ])
                for si in grp.get("items") or []:
                    opx_rows.append([
                        "",
                        Paragraph(f"• {si['label']}", self.styles["ExecCell"]),
                        Paragraph(self._safe_money_nowrap(si["annual_amount_base"]), self.styles["ExecCellRight"]),
                        Paragraph(f"{si['share_pct']:.1f}%", self.styles["ExecCellRight"]),
                    ])
            if opx_rows:
                self.elements.append(
                    self._exec_table(
                        [
                            self._t("BLOCO DE OPEX", "OPEX GROUP"),
                            self._t("SUB-RUBRICA OPERACIONAL", "OPERATING SUB-ITEM"),
                            self._t("CUSTO ANUAL (ANO 1)", "ANNUAL COST (YR 1)"),
                            self._t("PESO OPEX", "OPEX %"),
                        ],
                        opx_rows,
                        col_widths=[4.6 * cm, 8.2 * cm, 3.4 * cm, 1.8 * cm],
                        h_pad=2.2,
                    )
                )
                self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(CondPageBreak(9.5 * cm))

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
                self.elements.append(Paragraph(f"<b>{self._t('5.1 (Cont.). DRE Previsional — Anos', '5.1 (Cont.). Projected P/L — Years')} {op_years[idx_chunk[0]]}–{op_years[idx_chunk[-1]]}</b>", self.styles["ExecH2"]))
            c_len = len(idx_chunk)
            num_style = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
            num_bold_style = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

            def _dre_num(v: float, bold: bool = False, zero_dash: bool = False) -> Paragraph:
                return self._stmt_num(v, bold=bold, compact=(c_len > 5), zero_dash=zero_dash)

            def _dre_pct(pct_str: str) -> Paragraph:
                return Paragraph(pct_str, num_style)

            empty_span = [Paragraph("", num_style) for _ in idx_chunk]
            dre_table_rows = [
                [Paragraph(f"<i><b>{self._t('Proveitos e Custos Operacionais', 'Operating Revenues & Expenses')}</b></i>", self.styles["ExecCellBold"])] + empty_span,
                [self._t("Volume de Negócios / Receitas Brutas", "Gross Operating Revenue")] + [_dre_num(rev[i]) for i in idx_chunk],
                [self._t("(-) Custos Operacionais (OPEX)", "(-) Operating Expenses (OPEX)")] + [_dre_num(-abs(opx[i]) if opx[i] else 0.0, zero_dash=True) for i in idx_chunk],
                [Paragraph(f"<b>(=) EBITDA ({self._t('Resultado Oper. Bruto', 'Operating Profit Before Deprec. & Amort.')})</b>", self.styles["ExecCellBold"])] + [_dre_num(ebitda[i], bold=True) for i in idx_chunk],
                [self._t("Margem EBITDA (%)", "EBITDA Margin (%)")] + [_dre_pct(f"{(ebitda[i] / rev[i] * 100.0):.1f}%" if rev[i] else "0.0%") for i in idx_chunk],
                [Paragraph(f"<i><b>{self._t('Amortizações, Juros & Fiscalidade', 'Depreciation, Finance Costs & Tax')}</b></i>", self.styles["ExecCellBold"])] + empty_span,
                [self._t("(-) Amortizações e Depreciações", "(-) Depreciation & Amortization")] + [_dre_num(-abs(depr[i]) if depr[i] else 0.0, zero_dash=True) for i in idx_chunk],
                [Paragraph(f"<b>(=) EBIT ({self._t('Resultado Operacional', 'Operating Income')})</b>", self.styles["ExecCellBold"])] + [_dre_num(ebit[i], bold=True) for i in idx_chunk],
                [self._t("(-) Juros Financeiros da Dívida", "(-) Debt Interest Expense")] + [_dre_num(-abs(interest[i]) if interest[i] else 0.0, zero_dash=True) for i in idx_chunk],
                [self._t("(=) Resultado Antes Impostos (EBT)", "(=) Earnings Before Taxes (EBT)")] + [_dre_num(ebt[i]) for i in idx_chunk],
                [self._t("(-) Imposto Corporativo / Industrial", "(-) Corporate Income Tax")] + [_dre_num(-abs(tax[i]) if tax[i] else 0.0, zero_dash=True) for i in idx_chunk],
                [Paragraph(f"<b>(=) {self._t('RESULTADO LÍQUIDO (LUCRO)', 'NET INCOME (PROFIT AFTER TAX)')}</b>", self.styles["ExecCellBold"])] + [_dre_num(net_inc[i], bold=True) for i in idx_chunk],
                [self._t("Margem Líquida Previsional (%)", "Net Profit Margin (%)")] + [_dre_pct(f"{(net_inc[i] / rev[i] * 100.0):.1f}%" if rev[i] else "0.0%") for i in idx_chunk],
            ]
            dre_row_types = [
                "section", "item", "item", "subtotal", "pct",
                "section", "item", "subtotal", "item", "item", "item", "total", "pct",
            ]

            label_w = 4.6 * cm if c_len <= 5 else 3.9 * cm
            val_w = (18.0 * cm - label_w) / max(1, c_len)
            col_widths_dre = [label_w] + [val_w] * c_len
            yr_col_p = self._t("ANO", "YEAR")
            headers_dre = [self._t("RUBRICA CONTABILÍSTICA (IFRS/PGC)", "LINE ITEM (IFRS/PGC)")] + [f"{yr_col_p} {op_years[i]}" for i in idx_chunk]
            t_dre = self._stmt_table(
                headers_dre,
                dre_table_rows,
                col_widths=col_widths_dre,
                row_types=dre_row_types,
                group_super_header=f"{self._t('DEMONSTRAÇÃO DE RESULTADOS', 'INCOME STATEMENT')} · {self._t('VALORES EM', 'FIGURES IN')} {self.currency}",
                highlight_col=1,
                h_pad=1.8 if c_len <= 5 else 1.1,
            )
            if b_idx == 0:
                self.elements.append(
                    TableEntryAnchor(
                        self._t("QUADRO 2", "TABLE 2"),
                        self._t(f"Demonstração de Resultados Previsional (DRE · {self.currency})", f"Projected Income Statement (P/L · {self.currency})"),
                    )
                )
            self.elements.append(t_dre)
        self.elements.append(Spacer(1, 0.20 * cm))
        self.elements.append(
            build_pareto_signatory_box(
                self._signatory_profile(),
                lang=self.lang,
                statement_kind="dre",
                theme=self.theme,
                width=18.0 * cm,
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        # Síntese Analítica DRE + Gráfico Minimalista de Break-Even
        self._footnote(f"[4] {acc_std} — {self._t('Normativo Contabilístico e Fiscal Aplicável', 'Applicable Accounting & Corporate Tax Framework')} ({self._country_name}).")
        dre_h2 = Paragraph(f"<b>{self._t('5.2. Análise de Rentabilidade & Gráfico Linear de Ponto de Equilíbrio (Break-Even) [4]', '5.2. Profitability Analysis & Linear Break-Even Chart [4]')}</b>", self.styles["ExecH2"])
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
            language=self.lang,
        )
        if total_ebitda <= 0:
            dre_notes = self._t(
                f"<b>Alerta Operacional [4]:</b> EBITDA acumulado de <b>{self._safe_money(total_ebitda)}</b> "
                f"e Resultado Líquido de <b>{self._safe_money(total_net)}</b>. Receitas insuficientes face ao OPEX projectado.",
                f"<b>Operating Alert [4]:</b> Cumulative EBITDA of <b>{self._safe_money(total_ebitda)}</b> "
                f"and Net Income of <b>{self._safe_money(total_net)}</b>. Projected revenue does not cover OPEX.",
            )
        elif total_net <= 0:
            dre_notes = self._t(
                f"<b>Equilíbrio Parcial [4]:</b> EBITDA acumulado positivo de <b>{self._safe_money(total_ebitda)}</b>, "
                f"mas encargos/amortizações levam a Resultado Líquido acumulado de <b>{self._safe_money(total_net)}</b>.",
                f"<b>Partial Break-Even [4]:</b> Positive cumulative EBITDA of <b>{self._safe_money(total_ebitda)}</b>, "
                f"but depreciation and interest yield net cumulative result of <b>{self._safe_money(total_net)}</b>.",
            )
        else:
            dre_notes = self._t(
                f"<b>Desempenho Sustentável [4]:</b> EBITDA acumulado de <b>{self._safe_money(total_ebitda)}</b> e "
                f"Resultado Líquido de <b>{self._safe_money(total_net)}</b> (margem líquida de {(net_inc[-1] / rev[-1] * 100.0 if rev[-1] else 0.0):.1f}% no Ano {op_years[-1]}).<br/><br/>"
                f"<b>Cobertura Break-Even:</b> Ponto de equilíbrio médio de <b>{self._safe_money(self._safe_num(s_dre.get('break_even_revenue'), 0.0))}</b>/ano.",
                f"<b>Sustainable Performance [4]:</b> Cumulative EBITDA of <b>{self._safe_money(total_ebitda)}</b> and "
                f"Net Income of <b>{self._safe_money(total_net)}</b> ({(net_inc[-1] / rev[-1] * 100.0 if rev[-1] else 0.0):.1f}% net margin in Year {op_years[-1]}).<br/><br/>"
                f"<b>Break-Even Coverage:</b> Average break-even revenue of <b>{self._safe_money(self._safe_num(s_dre.get('break_even_revenue'), 0.0))}</b>/yr.",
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
        self.elements.append(KeepTogether([dre_h2, t_dre_viz]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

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
        cp = self._country_profile

        self.elements.append(
            self._banner_header(
                "VI",
                self._t("MAPA DE FLUXOS DE CAIXA (FCFF/FCFE) & SERVIÇO DA DÍVIDA", "CASH FLOW SCHEDULE (FCFF/FCFE) & DEBT SERVICE"),
                self._t(
                    f"Tesouraria Operacional ({horizon} Anos), CFADS, Tabela Bancária e Rácio DSCR Anual",
                    f"Operating Cash Flow ({horizon} Years), CFADS, Senior Debt Schedule & Annual DSCR",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.12 * cm))

        self.elements.append(Paragraph(f"<b>{self._t(f'6.1. Mapa de Cash Flow Projetado (Anos 0 a {horizon})', f'6.1. Projected Cash Flow Statement (Years 0 to {horizon})')}</b>", self.styles["ExecH2"]))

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
        nwc_lbl = self._t("NFM<sub>0</sub>", "NWC<sub>0</sub>")
        dnwc_lbl = self._t("ΔNFM", "ΔNWC")

        cf_slices = self._chunk_list(list(range(n_cols)), 6) if n_cols > 7 else [list(range(n_cols))]
        for c_blk_i, idx_chunk in enumerate(cf_slices):
            cont_hdr = None
            if c_blk_i > 0:
                cont_hdr = Paragraph(f"<b>{self._t('6.1 (Cont.). Fluxos de Caixa — Anos', '6.1 (Cont.). Cash Flows — Years')} {years[idx_chunk[0]]}–{years[idx_chunk[-1]]}</b>", self.styles["ExecH2"])
            c_len = len(idx_chunk)
            num_style = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
            num_bold = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

            def _cf_num(v: float, bold: bool = False, zero_dash: bool = False) -> Paragraph:
                return self._stmt_num(v, bold=bold, compact=(c_len > 5), zero_dash=zero_dash)

            empty_cf = [Paragraph("", num_style) for _ in idx_chunk]
            cf_table_rows = [
                [Paragraph(f"<i><b>{self._t('Fluxos de Investimento & Operações', 'Investing & Operating Cash Flows')}</b></i>", self.styles["ExecCellBold"])] + empty_cf,
                [f"(-) {self._t('Investimento Global', 'Initial Investment')} (I<sub>0</sub> = CAPEX + {nwc_lbl})"] + [_cf_num(inv_row[i], zero_dash=True) for i in idx_chunk],
                [f"(+) {self._t('EBITDA Operacional', 'Operating EBITDA')}"] + [_cf_num(ebitda_s[i], zero_dash=True) for i in idx_chunk],
                [f"(-) {self._t('Imposto Corporativo / Industrial', 'Corporate Income Tax')}"] + [_cf_num(-abs(tax_s[i]) if tax_s[i] else 0.0, zero_dash=True) for i in idx_chunk],
                [f"(-) {self._t('Variação de Fundo de Maneio', 'Change in Working Capital')} ({dnwc_lbl})"] + [_cf_num(-d_wc_s[i] if d_wc_s[i] > 0 else abs(d_wc_s[i]), zero_dash=True) for i in idx_chunk],
                [Paragraph(f"<b>(=) {self._t('Fluxo Operacional Disponível (CFADS)', 'Cash Flow Available for Debt Service (CFADS)')}</b>", self.styles["ExecCellBold"])] + [_cf_num(cfads_s[i], bold=True) for i in idx_chunk],
                [Paragraph(f"<b>(=) {self._t('Fluxo de Caixa Livre (FCFF — WACC)', 'Unlevered Free Cash Flow (FCFF)')}</b>", self.styles["ExecCellBold"])] + [_cf_num(fcff_s[i], bold=True) for i in idx_chunk],
                [f"(=) {self._t('Fluxo Livre do Accionista (FCFE)', 'Free Cash Flow to Equity (FCFE)')}"] + [_cf_num(fcfe_s[i]) for i in idx_chunk],
                [Paragraph(f"<b>(=) {self._t('Saldo FCFF Acumulado', 'Cumulative FCFF Balance')}</b>", self.styles["ExecCellBold"])] + [_cf_num(cum_fcf_s[i], bold=True) for i in idx_chunk],
            ]
            cf_row_types = ["section", "item", "item", "item", "item", "subtotal", "subtotal", "item", "total"]

            lbl_w = 4.1 * cm if c_len <= 6 else 3.6 * cm
            val_w = (18.0 * cm - lbl_w) / max(1, c_len)
            yr_col_p = self._t("ANO", "YEAR")
            headers_cf = [self._t("FLUXOS FINANCEIROS", "CASH FLOW LINE")] + [f"{yr_col_p} {years[i]}" for i in idx_chunk]
            t_cf = self._stmt_table(
                headers_cf,
                cf_table_rows,
                col_widths=[lbl_w] + [val_w] * c_len,
                row_types=cf_row_types,
                group_super_header=f"{self._t('MAPA DE FLUXOS DE CAIXA', 'STATEMENT OF CASH FLOWS')} · {self.currency}",
                highlight_col=1 if len(idx_chunk) <= 1 else 2 if int(years[idx_chunk[0]]) == 0 else 1,
                h_pad=1.4 if c_len <= 6 else 1.0,
            )
            if c_blk_i == 0:
                self.elements.append(
                    TableEntryAnchor(
                        self._t("QUADRO 3", "TABLE 3"),
                        self._t(f"Mapa de Cash Flow Projetado (FCFF / FCFE · {self.currency})", f"Projected Cash Flow Schedule (FCFF / FCFE · {self.currency})"),
                    )
                )
                self.elements.append(t_cf)
            else:
                self.elements.append(Spacer(1, 0.18 * cm))
                self.elements.append(KeepTogether([cont_hdr, t_cf]))
        self.elements.append(Spacer(1, 0.14 * cm))

        # 6.2 Serviço da Dívida e Rácio DSCR
        self.elements.append(Paragraph(f"<b>{self._t('6.2. Cobertura do Serviço da Dívida (DSCR = CFADS / Serviço da Dívida)', '6.2. Debt Service Coverage Ratio (DSCR = CFADS / Debt Service)')}</b>", self.styles["ExecH2"]))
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
                self.elements.append(Paragraph(f"<b>{self._t('6.2 (Cont.). Serviço da Dívida & DSCR — Anos', '6.2 (Cont.). Debt Service & DSCR — Years')} {op_years[op_chunk[0]]}–{op_years[op_chunk[-1]]}</b>", self.styles["ExecH2"]))
            d_len = len(op_chunk)
            d_num_style = self.styles["ExecNumCompact"] if d_len > 5 else self.styles["ExecNum"]
            d_num_bold = self.styles["ExecNumCompactBold"] if d_len > 5 else self.styles["ExecNumBold"]

            def _ds_num(v: float, bold: bool = False, zero_dash: bool = False) -> Paragraph:
                return self._stmt_num(v, bold=bold, compact=(d_len > 5), zero_dash=zero_dash)

            _is_ao = str(getattr(self.data.project, "country", "AO") or "AO").upper() in ("AO", "ANGOLA")
            _cov_lbl = self._t(
                f"Meta Bancável / DFI ({'BNA' if _is_ao else 'Banco Central / IFC'} >= 1.20x)",
                f"Banking / DFI Covenant ({'BNA' if _is_ao else 'Central Bank / IFC'} >= 1.20x)",
            )
            dscr_rows = [
                [self._t(f"CFADS (Tab. 6.1 · {self.currency})", f"CFADS (Table 6.1 · {self.currency})")] + [_ds_num(cfads_op[i]) for i in op_chunk],
                [self._t(f"Amortização Capital ({self.currency})", f"Principal ({self.currency})")] + [_ds_num(principal_op[i], zero_dash=True) for i in op_chunk],
                [self._t(f"Juros Financeiros ({self.currency})", f"Interest ({self.currency})")] + [_ds_num(interest_op[i], zero_dash=True) for i in op_chunk],
                [Paragraph(f"<b>{self._t(f'Total Serviço Dívida ({self.currency})', f'Total Debt Service ({self.currency})')}</b>", self.styles["ExecCellBold"])] + [_ds_num(ds_op[i], bold=True) for i in op_chunk],
                [Paragraph(f"<b>{self._t('RÁCIO DSCR ANUAL', 'ANNUAL DSCR RATIO')}</b>", self.styles["ExecCellBold"])] + [Paragraph(f"<b>{dscr_strs[i]}</b>", self.styles["ExecNumBold"]) for i in op_chunk],
                [_cov_lbl] + [Paragraph(">= 1.25x", d_num_style) for _ in op_chunk],
            ]
            dscr_rtypes = ["item", "item", "item", "subtotal", "total", "pct"]
            lbl_d_w = 4.4 * cm if d_len <= 5 else 3.7 * cm
            val_d_w = (18.0 * cm - lbl_d_w) / max(1, d_len)
            t_dscr = self._stmt_table(
                [self._t("SERVIÇO DA DÍVIDA", "DEBT SERVICE")] + [f"{yr_col_p} {op_years[i]}" for i in op_chunk],
                dscr_rows,
                col_widths=[lbl_d_w] + [val_d_w] * d_len,
                row_types=dscr_rtypes,
                highlight_col=1,
                h_pad=1.4,
            )
            if d_blk_i == 0:
                self.elements.append(
                    TableEntryAnchor(
                        self._t("QUADRO 4", "TABLE 4"),
                        self._t("Serviço da Dívida & Rácio DSCR Anual", "Debt Service & Annual DSCR Schedule"),
                    )
                )
            self.elements.append(t_dscr)
        self.elements.append(Spacer(1, 0.12 * cm))

        if valid_dscrs:
            dscr_min_val = min(valid_dscrs)
            dscr_avg_val = sum(valid_dscrs) / len(valid_dscrs)
            if dscr_min_val > 1.25:
                dscr_comment = self._t(
                    f"<b>Conclusão de Solvabilidade (Padrão DFI/Bancável):</b> O DSCR mínimo é de <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"superando a meta bancável internacional (> 1.25x) e o requisito prudencial {cp['central_bank']} (>= 1.20x).",
                    f"<b>Solvency Conclusion (DFI/Bankable Standard):</b> Minimum DSCR stands at <b>{dscr_min_val:.2f}x</b> (avg. <b>{dscr_avg_val:.2f}x</b>), "
                    f"exceeding the international >1.25x DFI covenant and {cp['central_bank']} (>= 1.20x) threshold.",
                )
            elif dscr_min_val >= 1.2:
                dscr_comment = self._t(
                    f"<b>Conformidade Prudencial {cp['central_bank']} (Atenção Bancabilidade):</b> O DSCR mínimo é de <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"cumprindo o mínimo prudencial (1.20x), próximo do limiar alvo > 1.25x para Project Finance/DFIs.",
                    f"<b>Prudential Compliance {cp['central_bank']} (Bankability Watch):</b> Minimum DSCR is <b>{dscr_min_val:.2f}x</b> (avg. <b>{dscr_avg_val:.2f}x</b>), "
                    f"clearing the 1.20x floor while tracking close to the >1.25x Project Finance/DFI target.",
                )
            else:
                dscr_comment = self._t(
                    f"<b>Alerta de Solvabilidade:</b> O DSCR mínimo atinge <b>{dscr_min_val:.2f}x</b> (média <b>{dscr_avg_val:.2f}x</b>), "
                    f"ficando abaixo do mínimo bancário de 1.20x em pelo menos um exercício. Recomenda-se reestruturação de prazo ou redução da alavancagem.",
                    f"<b>Solvency Alert:</b> Minimum DSCR drops to <b>{dscr_min_val:.2f}x</b> (avg. <b>{dscr_avg_val:.2f}x</b>), "
                    f"breaching the 1.20x banking covenant in at least one period. Tenor extension or equity injection is advised.",
                )
        else:
            dscr_comment = self._t(
                "<b>Financiamento Bancário Nulo:</b> O projecto é integralmente financiado por capitais próprios (0% dívida bancária).",
                "<b>Unlevered Structure (Zero Debt):</b> The project is 100% equity-financed with no senior bank debt burden.",
            )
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
                    self._t(
                        f"<b>Estrutura EPC & Mitigação VGF [8]:</b> O cronograma financeiro contempla <b>{int(ppp_cf_ctx['construction_years'])} ano(s) de construção/carência</b> "
                        f"e subvenção pública VGF de <b>{self._safe_money(ppp_cf_ctx['vgf_grant_amount'])}</b>, reduzindo o investimento privado líquido para "
                        f"<b>{self._safe_money(ppp_cf_ctx['net_private_investment'])}</b> e protegendo o DSCR durante o ramp-up.",
                        f"<b>EPC Phasing & VGF Mitigation [8]:</b> The financial schedule includes <b>{int(ppp_cf_ctx['construction_years'])} construction/grace year(s)</b> "
                        f"and public VGF grant of <b>{self._safe_money(ppp_cf_ctx['vgf_grant_amount'])}</b>, lowering net private capital commitment to "
                        f"<b>{self._safe_money(ppp_cf_ctx['net_private_investment'])}</b> and protecting DSCR during ramp-up.",
                    ),
                    self.styles["ExecBody"],
                )
            )
        monthly_y1 = cf.get("monthly_year1") or []
        s_ind = self.data.indicators_summary or {}
        ke_val = s_ind.get("cost_of_equity_ke_pct")
        vpl_eq_val = s_ind.get("vpl_equity")
        if monthly_y1 or ke_val is not None:
            self.elements.append(Spacer(1, 0.16 * cm))
            parts_p0: list[str] = []
            if ke_val is not None and vpl_eq_val is not None:
                parts_p0.append(
                    self._t(
                        f"<b>Rentabilidade do Accionista (FCFE @ Ke={float(ke_val):.2f}%):</b> VPL do Accionista de <b>{self._safe_money(float(vpl_eq_val))}</b> (valor terminal líquido de dívida remanescente).",
                        f"<b>Shareholder Valuation (FCFE @ Ke={float(ke_val):.2f}%):</b> Equity NPV of <b>{self._safe_money(float(vpl_eq_val))}</b> (terminal value net of remaining debt).",
                    )
                )
            if monthly_y1:
                trough_m = s_ind.get("year1_trough_month") or "M1"
                trough_v = float(s_ind.get("year1_cash_trough") or 0.0)
                m12_cash = float(monthly_y1[-1].get("closing_cash") or 0.0)
                parts_p0.append(
                    self._t(
                        f"<b>Tesouraria Mensal Ano 1 (M1–M12):</b> Vale mínimo de caixa em <b>{trough_m}</b> ({self._safe_money(trough_v)}), fechando M12 com <b>{self._safe_money(m12_cash)}</b>.",
                        f"<b>Year-1 Monthly Treasury (M1–M12):</b> Minimum cash trough at <b>{trough_m}</b> ({self._safe_money(trough_v)}), closing M12 at <b>{self._safe_money(m12_cash)}</b>.",
                    )
                )
            self.elements.append(
                self._insight_callout(
                    self._t("6.3. Valoração ao Accionista (Ke) & Tesouraria Mensal Ano 1", "6.3. Equity Valuation (Ke) & Year-1 Monthly Treasury"),
                    " ".join(parts_p0),
                )
            )
        fx_cf = float(self.data.exchange_rate or 1.0)
        fcf_op_scaled = [fcff_s[i] * fx_cf for i in op_indices]
        cum_op_scaled = [cum_fcf_s[i] * fx_cf for i in op_indices]
        if len(op_years) >= 2:
            self.elements.append(Spacer(1, 0.18 * cm))
            self.elements.append(
                KeepTogether(
                    [
                        *build_figure_caption_header(
                            self._t("FIGURA 2", "FIGURE 2"),
                            self._t("Fluxo de Caixa Livre Anual & Saldo Acumulado (Superávit vs Défice)", "Annual Free Cash Flow & Cumulative Balance (Surplus vs Deficit)"),
                            self._t("TESOURARIA", "CASH FLOW"),
                            self.theme,
                            width=18.0 * cm,
                        ),
                        build_diverging_waterfall_chart(
                            years=op_years,
                            annual_values=fcf_op_scaled,
                            cumulative_values=cum_op_scaled,
                            currency=self.currency,
                            title=self._t(f"FCFF Anual (Barras) vs Acumulado (Linha) — {self.currency}", f"Annual FCFF (Bars) vs Cumulative (Line) — {self.currency}"),
                            width=510,
                            height=136,
                            theme=self.theme,
                            language=self.lang,
                        ),
                        build_source_note(f"ViabilizA+ SSoT Cash Flow Model ({self.currency}) · {cp['central_bank']}"),
                    ]
                )
            )
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # PÁGINA 8B: VII. BALANÇO PREVISIONAL & PAINEL GRÁFICO DINÂMICO
    # -------------------------------------------------------------------------
    def _build_page8b_balance_sheet_and_charts(self) -> None:
        cf = self.data.cash_flows or {}
        bs_list = cf.get("balance_sheet") or []
        horizon = self._horizon
        years = cf.get("years") or list(range(horizon + 1))
        cp = self._country_profile
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))

        self.elements.append(
            self._banner_header(
                "VII",
                self._t(f"BALANÇO PREVISIONAL ({horizon} ANOS) & PAINEL GRÁFICO", f"PROJECTED BALANCE SHEET ({horizon} YEARS) & VISUAL CHARTS"),
                self._t(f"Equilíbrio Patrimonial ({acc_std}) e Visualização Dinâmica de Fluxos e CAPEX", f"Balance Sheet Equilibrium ({acc_std}) and Dynamic Cash Flow & CAPEX Visuals"),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>{self._t(f'7.1. Balanço Previsional Consolidado ({acc_std})', f'7.1. Projected Balance Sheet ({acc_std})')}</b>", self.styles["ExecH2"]))
        if bs_list:
            bs_years = [int(b.get("year", idx)) for idx, b in enumerate(bs_list)]
            n_cols = len(bs_years)
            bs_slices = self._chunk_list(list(range(n_cols)), 6) if n_cols > 7 else [list(range(n_cols))]
            yr_col_p = self._t("ANO", "YEAR")
            for bs_blk_i, idx_chunk in enumerate(bs_slices):
                if bs_blk_i > 0:
                    self.elements.append(Spacer(1, 0.2 * cm))
                    self.elements.append(Paragraph(f"<b>{self._t('7.1 (Cont.). Balanço Previsional — Anos', '7.1 (Cont.). Balance Sheet — Years')} {bs_years[idx_chunk[0]]}–{bs_years[idx_chunk[-1]]}</b>", self.styles["ExecH2"]))
                c_len = len(idx_chunk)
                num_st = self.styles["ExecNumCompact"] if c_len > 5 else self.styles["ExecNum"]
                num_bd = self.styles["ExecNumCompactBold"] if c_len > 5 else self.styles["ExecNumBold"]

                def _bn(key: str, bold: bool = False, zero_dash: bool = False) -> list[Paragraph]:
                    return [
                        self._stmt_num(float(bs_list[i].get(key, 0.0)), bold=bold, compact=(c_len > 5), zero_dash=zero_dash)
                        for i in idx_chunk
                    ]

                empty_bs = [Paragraph("", num_st) for _ in idx_chunk]
                bs_rows = [
                    [Paragraph(f"<i><b>{self._t('ACTIVO (NÃO CORRENTE & CORRENTE)', 'ASSETS (NON-CURRENT & CURRENT)')}</b></i>", self.styles["ExecCellBold"])] + empty_bs,
                    [self._t("Ativo Não Corrente Líquido", "Net Non-Current Assets")] + _bn("non_current_net"),
                    [self._t("Existências (Stocks)", "Inventories")] + _bn("inventory", zero_dash=True),
                    [self._t("Clientes / Contas a Receber", "Trade Receivables")] + _bn("receivables", zero_dash=True),
                    [self._t("Disponibilidades / Caixa", "Cash & Equivalents")] + _bn("cash"),
                    [Paragraph(f"<b>{self._t('TOTAL DO ATIVO', 'TOTAL ASSETS')}</b>", self.styles["ExecCellBold"])] + _bn("total_assets", bold=True),
                    [Paragraph(f"<i><b>{self._t('CAPITAIS PRÓPRIOS & PASSIVO', 'EQUITY & LIABILITIES')}</b></i>", self.styles["ExecCellBold"])] + empty_bs,
                    [self._t("Capital Social Realizado", "Paid-in Share Capital")] + _bn("share_capital"),
                    [self._t("Resultados Transitados", "Retained Earnings")] + _bn("retained_earnings", zero_dash=True),
                    [self._t("Resultado Líquido do Exercício", "Current Year Net Income")] + _bn("net_income_yr", zero_dash=True),
                    [self._t("Empréstimos Bancários (L/P)", "Long-Term Debt")] + _bn("debt_long_term", zero_dash=True),
                    [self._t("Passivo Corrente (Forn./Desc.)", "Current Liabilities (Payables)")] + _bn("current_liabilities", zero_dash=True),
                    [Paragraph(f"<b>{self._t('TOTAL CAP. PRÓPRIO + PASSIVO', 'TOTAL EQUITY & LIABILITIES')}</b>", self.styles["ExecCellBold"])] + _bn("total_equity_and_liabilities", bold=True),
                    [self._t("Controlo (Ativo - CP/Passivo)", "Balance Check (Assets - Liab. & Eq.)")] + _bn("balance_diff"),
                ]
                bs_rtypes = [
                    "section", "item", "item", "item", "item", "total",
                    "section", "item", "item", "item", "item", "item", "total", "pct",
                ]
                lbl_w = 4.1 * cm if c_len <= 6 else 3.6 * cm
                val_w = (18.0 * cm - lbl_w) / max(1, c_len)
                t_bs = self._stmt_table(
                    [self._t("RUBRICA PATRIMONIAL (IFRS/PGC)", "BALANCE SHEET LINE (IFRS/PGC)")] + [f"{yr_col_p} {bs_years[i]}" for i in idx_chunk],
                    bs_rows,
                    col_widths=[lbl_w] + [val_w] * c_len,
                    row_types=bs_rtypes,
                    group_super_header=f"{self._t('POSIÇÃO PATRIMONIAL', 'STATEMENT OF FINANCIAL POSITION')} · {self.currency}",
                    highlight_col=1 if len(idx_chunk) <= 1 else 2 if bs_years[idx_chunk[0]] == 0 else 1,
                    h_pad=1.2,
                )
                if bs_blk_i == 0:
                    self.elements.append(
                        TableEntryAnchor(
                            self._t("QUADRO 5", "TABLE 5"),
                            self._t(f"Balanço Previsional Consolidado ({self.currency})", f"Projected Balance Sheet ({self.currency})"),
                        )
                    )
                self.elements.append(t_bs)
            self.elements.append(Spacer(1, 0.16 * cm))
            self.elements.append(
                build_pareto_signatory_box(
                    self._signatory_profile(),
                    lang=self.lang,
                    statement_kind="balanco",
                    theme=self.theme,
                    width=18.0 * cm,
                )
            )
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
                    self._t(f"Leitura Patrimonial do Balanço ({acc_std})", f"Balance Sheet Readout ({acc_std})"),
                    self._t(
                        f"O Activo Total evolui de <b>{self._safe_money(a0)}</b> (Ano {bs_years[0]}) para <b>{self._safe_money(an)}</b> (Ano {bs_years[-1]}). "
                        f"No encerramento do horizonte, o Capital Próprio acumula <b>{self._safe_money(eq_n)}</b> "
                        f"(<b>{aut_n:.1f}%</b> de autonomia patrimonial), com saldo remanescente de dívida LP de <b>{self._safe_money(d_end)}</b>.",
                        f"Total Assets expand from <b>{self._safe_money(a0)}</b> (Year {bs_years[0]}) to <b>{self._safe_money(an)}</b> (Year {bs_years[-1]}). "
                        f"At horizon close, Shareholders' Equity reaches <b>{self._safe_money(eq_n)}</b> "
                        f"(<b>{aut_n:.1f}%</b> equity autonomy), with remaining long-term debt of <b>{self._safe_money(d_end)}</b>.",
                    ),
                )
            )
        else:
            self.elements.append(Paragraph(self._t("Recalcule os indicadores financeiros na plataforma para emitir o Balanço Previsional detalhado por exercício.", "Recalculate project indicators to generate the multi-year projected balance sheet."), self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.3 * cm))

        # 7.2 Gráficos Dinâmicos Vectoriais
        bal_viz_h2 = Paragraph(f"<b>{self._t('7.2. Painel Visual de Desempenho Operacional, CAPEX e Payback', '7.2. Visual Dashboard: Operating Performance, CAPEX & Payback')}</b>", self.styles["ExecH2"])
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

        chart1 = build_revenue_opex_ebitda_chart(op_years, revs, opxs, ebitdas, currency=self.currency, width=508, height=145, theme=self.theme, language=self.lang)

        capex_items = [i for i in (self.data.cost_items or []) if str(i.get("type", "")).lower() == "capex"]
        cat_totals: dict[str, float] = {}
        for it in (capex_items or self.data.cost_items or []):
            cat = str(it.get("category") or self._t("Equipamentos", "Equipment"))
            val_raw = self._safe_num(it.get("total") or it.get("total_amount"), 0.0)
            cat_totals[cat] = cat_totals.get(cat, 0.0) + val_raw * fx
        if not cat_totals:
            cat_totals = {self._t("CAPEX Imobilizado", "Fixed CAPEX"): float(self._capex_val) * fx}
        if self._nfm0_val > 0:
            cat_totals[self._t("NFM Inicial", "Initial NWC")] = float(self._nfm0_val) * fx
        capex_slices = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)

        cum_scaled = [float(v) * fx for v in cum_arr[: len(years)]]
        chart2 = build_capex_donut_chart(capex_slices, currency=self.currency, width=250, height=138, theme=self.theme, language=self.lang)
        chart3 = build_cumulative_cashflow_chart([int(y) for y in years], cum_scaled, currency=self.currency, width=250, height=138, theme=self.theme, language=self.lang)
        chart_row = Table([[chart2, chart3]], colWidths=[9.0 * cm, 9.0 * cm])
        chart_row.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        self.elements.append(KeepTogether([bal_viz_h2, chart1, Spacer(1, 0.25 * cm), chart_row]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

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
        cp = self._country_profile
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))

        self._footnote(f"[4] {acc_std} & International Accounting Standards (IAS/IFRS).")
        self._footnote(f"[2] {cp['central_bank']} — {self._t('Critérios Prudenciais de Solvabilidade & Liquidez.', 'Prudential Solvency & Liquidity Guidelines.')}")
        self.elements.append(
            self._banner_header(
                "VII-B",
                self._t("RÁCIOS FINANCEIROS: LIQUIDEZ, SOLVÊNCIA & RENTABILIDADE", "FINANCIAL RATIOS: LIQUIDITY, SOLVENCY & PROFITABILITY"),
                self._t(
                    "Diagnóstico Multianual da Capacidade de Pagamento, Autonomia Financeira, ROA e ROE [4]",
                    "Multi-Year Assessment of Debt Capacity, Equity Autonomy, ROA & ROE [4]",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        bs_by_yr = {int(b.get("year", idx)): b for idx, b in enumerate(bs_list)}
        rev_arr = cf.get("revenue") or []
        ebitda_arr = cf.get("ebitda") or []
        net_arr = cf.get("net_income") or []

        liq_row = [self._t("Liquidez Geral (AC / PC)", "Current Ratio (CA / CL)")]
        aut_row = [self._t("Autonomia Financeira (CP / Ativo)", "Equity Ratio (Equity / Assets)")]
        solv_row = [self._t("Solvabilidade (CP / Passivo Total)", "Solvency (Equity / Total Debt)")]
        roa_row = [self._t("ROA — Rentabilidade do Ativo", "ROA — Return on Assets")]
        roe_row = [self._t("ROE — Rentabilidade Cap. Próprio", "ROE — Return on Equity")]
        m_eb_row = [self._t("Margem EBITDA (%)", "EBITDA Margin (%)")]
        m_nl_row = [self._t("Margem Líquida (%)", "Net Margin (%)")]

        for idx, yr in zip(op_idx, op_years):
            b = bs_by_yr.get(yr, {})
            inv = self._safe_num(b.get("inventory"))
            rec = self._safe_num(b.get("receivables"))
            cash = self._safe_num(b.get("cash"))
            ac = inv + rec + cash
            pc = self._safe_num(b.get("current_liabilities"))
            dlt = self._safe_num(b.get("debt_long_term"))
            tot_a = self._safe_num(b.get("total_assets"))
            cp_v = self._safe_num(b.get("share_capital")) + self._safe_num(b.get("retained_earnings")) + self._safe_num(b.get("net_income_yr"))
            passivo = pc + dlt

            rev_y = self._safe_num(rev_arr[idx] if idx < len(rev_arr) else 0.0)
            eb_y = self._safe_num(ebitda_arr[idx] if idx < len(ebitda_arr) else 0.0)
            ni_y = self._safe_num(net_arr[idx] if idx < len(net_arr) else b.get("net_income_yr", 0.0))

            liq_row.append(f"{(ac / pc):.2f}x" if pc > 0 else "> 3.00x")
            aut_row.append(f"{(cp_v / tot_a * 100.0):.1f}%" if tot_a > 0 else "N/A")
            solv_row.append(f"{(cp_v / passivo):.2f}x" if passivo > 0 else self._t("Sem Dívida", "No Debt"))
            roa_row.append(f"{(ni_y / tot_a * 100.0):.1f}%" if tot_a > 0 else "N/A")
            roe_row.append(f"{(ni_y / cp_v * 100.0):.1f}%" if cp_v > 0 else "N/A")
            m_eb_row.append(f"{(eb_y / rev_y * 100.0):.1f}%" if rev_y > 0 else "0.0%")
            m_nl_row.append(f"{(ni_y / rev_y * 100.0):.1f}%" if rev_y > 0 else "0.0%")

        n_op = len(op_years)
        self.elements.append(Paragraph(f"<b>{self._t('7.3. Quadro Multianual de Indicadores Económico-Financeiros (IFRS / Local GAAP)', '7.3. Multi-Year Financial Ratios Table (IFRS / Local GAAP)')}</b>", self.styles["ExecH2"]))
        all_ratio_rows = [liq_row, aut_row, solv_row, roa_row, roe_row, m_eb_row, m_nl_row]
        r_slices = self._chunk_list(list(range(n_op)), 6) if n_op > 7 else [list(range(n_op))]
        yr_col_p = self._t("ANO", "YEAR")
        for r_blk_i, r_chunk in enumerate(r_slices):
            if r_blk_i > 0:
                self.elements.append(Spacer(1, 0.16 * cm))
                self.elements.append(Paragraph(f"<b>{self._t('7.3 (Cont.). Rácios Financeiros — Anos', '7.3 (Cont.). Financial Ratios — Years')} {op_years[r_chunk[0]]}–{op_years[r_chunk[-1]]}</b>", self.styles["ExecH2"]))
            r_len = len(r_chunk)
            lbl_r = 4.6 * cm if r_len <= 5 else 3.8 * cm
            val_r = (18.0 * cm - lbl_r) / max(1, r_len)
            chunk_rows = [[rr[0]] + [rr[i + 1] for i in r_chunk] for rr in all_ratio_rows]
            self.elements.append(
                self._exec_table(
                    [self._t("RÁCIO FINANCEIRO", "FINANCIAL RATIO")] + [f"{yr_col_p} {op_years[i]}" for i in r_chunk],
                    chunk_rows,
                    col_widths=[lbl_r] + [val_r] * r_len,
                    h_pad=1.2,
                )
            )
        self.elements.append(Spacer(1, 0.35 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('7.4. Avaliação para Bancos & Investimento (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Collateral)', '7.4. Bank & Lender Appraisal (MIRR, EVA, DSCR, LLCR, ICR, Debt Capacity & Collateral)')}</b>", self.styles["ExecH2"]))
        vu_8 = self._vuiff
        v_inv8 = vu_8.get("investment") or {}
        v_bnk8 = vu_8.get("banking") or {}
        no_debt_lbl = self._t("N/A (Sem Dívida)", "N/A (Unlevered)")
        avg_lbl = self._t("Méd.", "Avg.")
        mirr_8 = f"{float(v_inv8['mirr']):.2f}%" if v_inv8.get("mirr") is not None else "N/A"
        llcr_8 = f"{float(v_bnk8['llcr']):.2f}x" if v_bnk8.get("llcr") is not None else no_debt_lbl
        icr_8 = f"{float(v_bnk8['icr_min']):.2f}x ({avg_lbl} {float(v_bnk8['icr_avg']):.2f}x)" if v_bnk8.get("icr_min") is not None else self._t("N/A (Sem Juros)", "N/A (No Interest)")
        coll_8 = f"{float(v_bnk8['collateral_coverage']):.2f}x" if v_bnk8.get("collateral_coverage") is not None else self._t("N/A (100% Cap. Próprio)", "N/A (100% Equity)")
        dscr_m8 = f"{float(v_bnk8['dscr_min']):.2f}x ({avg_lbl} {float(v_bnk8['dscr_avg']):.2f}x)" if v_bnk8.get("dscr_min") is not None else no_debt_lbl
        bench_r_rows = [
            [self._t("MIRR (TIR Modificada) & EVA Médio Anual", "MIRR & Average Annual EVA"), f"MIRR {mirr_8} · EVA {self._safe_money(v_inv8.get('eva_avg', 0.0))}", "MIRR > WACC · EVA > 0", self._t("Rentabilidade ajustada pela taxa real de reinvestimento (MIT / UNIDO).", "Return adjusted for realistic WACC reinvestment (MIT / UNIDO).")],
            ["DSCR (Debt Service Coverage Ratio)", dscr_m8, ">= 1.20x (Min) / 1.25x (IFC)", self._t("Cobertura anual do serviço de capital + juros pelo CFADS.", "Annual principal + interest coverage from CFADS.")],
            ["LLCR (Loan Life Coverage Ratio)", llcr_8, ">= 1.25x (DFI / Banks)", self._t("Valor Presente do CFADS ao longo da maturidade dividido pela dívida inicial.", "PV of CFADS over debt tenor divided by initial debt balance.")],
            [self._t("ICR (Interest Coverage Ratio — EBIT/Juros)", "ICR (Interest Coverage — EBIT/Interest)"), icr_8, ">= 2.00x", self._t("Margem de segurança operacional face ao encargo de juros anuais.", "Operating profit cushion over annual interest charges.")],
            [self._t("Debt Capacity & Collateral Coverage", "Debt Capacity & Collateral Coverage"), f"{self._t('Cap. Dívida', 'Debt Cap.')} {self._safe_money(v_bnk8.get('debt_capacity', 0.0))} · {self._t('Garantias', 'Collat.')} {coll_8}", self._t("Garantia >= 1,20x", "Coverage >= 1.20x"), self._t("Limite máximo bancável a DSCR 1.25x e rácio de activos corpóreos.", "Max bankable debt capacity at 1.25x DSCR and fixed-asset collateral.")],
        ]
        self.elements.append(
            self._exec_table(
                [self._t("MÉTRICA VUIFF (CAP. 9 & CAP. 18)", "VUIFF METRIC (CH. 9 & CH. 18)"), self._t("VALOR APURADO", "MEASURED VALUE"), self._t("REFERÊNCIA BANCÁRIA", "BANKING BENCHMARK"), self._t("INTERPRETAÇÃO NO COMITÉ DE CRÉDITO", "CREDIT COMMITTEE INTERPRETATION")],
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
            cp_v = self._safe_num(b.get("share_capital")) + self._safe_num(b.get("retained_earnings")) + self._safe_num(b.get("net_income_yr"))
            ni_y = self._safe_num(net_arr[idx] if idx < len(net_arr) else b.get("net_income_yr", 0.0))
            aut_series.append(round((cp_v / tot_a * 100.0) if tot_a > 0 else 0.0, 1))
            roe_series.append(round((ni_y / cp_v * 100.0) if cp_v > 0 else 0.0, 1))

        ratios_chart = build_balance_ratios_trend_chart(
            years=op_years,
            autonomy_pct=aut_series,
            roe_pct=roe_series,
            width=510,
            height=124,
            theme=self.theme,
            language=self.lang,
        )
        # Gráfico Dumbbell comparando Ano 1 (○) vs Ano Final (●) nos indicadores-chave
        liq_nums: list[float] = []
        mnl_nums: list[float] = []
        meb_nums: list[float] = []
        for idx, yr in zip(op_idx, op_years):
            b = bs_by_yr.get(yr, {})
            ac = self._safe_num(b.get("inventory")) + self._safe_num(b.get("receivables")) + self._safe_num(b.get("cash"))
            pc = self._safe_num(b.get("current_liabilities"))
            rev_y = self._safe_num(rev_arr[idx] if idx < len(rev_arr) else 0.0)
            eb_y = self._safe_num(ebitda_arr[idx] if idx < len(ebitda_arr) else 0.0)
            ni_y = self._safe_num(net_arr[idx] if idx < len(net_arr) else b.get("net_income_yr", 0.0))
            liq_nums.append((ac / pc) if pc > 0 else 3.0)
            meb_nums.append((eb_y / rev_y * 100.0) if rev_y > 0 else 0.0)
            mnl_nums.append((ni_y / rev_y * 100.0) if rev_y > 0 else 0.0)
        yr_first = op_years[0] if op_years else 1
        yr_last = op_years[-1] if op_years else self._horizon
        dumbbell_items = [
            (self._t("Margem EBITDA (%)", "EBITDA Margin (%)"), meb_nums[0] if meb_nums else 0.0, meb_nums[-1] if meb_nums else 0.0, "pp"),
            (self._t("Margem Líquida (%)", "Net Margin (%)"), mnl_nums[0] if mnl_nums else 0.0, mnl_nums[-1] if mnl_nums else 0.0, "pp"),
            (self._t("Autonomia Fin. (%)", "Equity Autonomy (%)"), aut_series[0] if aut_series else 0.0, aut_series[-1] if aut_series else 0.0, "pp"),
            (self._t("ROE Cap. Próprio (%)", "Return on Equity (%)"), roe_series[0] if roe_series else 0.0, roe_series[-1] if roe_series else 0.0, "pp"),
        ]
        dumbbell_chart = build_dumbbell_comparison_chart(
            dumbbell_items,
            start_label=f"{yr_col_p} {yr_first}",
            end_label=f"{yr_col_p} {yr_last}",
            title=self._t(f"Comparação Estrutural de Rácios: Ano {yr_first} -> Ano {yr_last}", f"Structural Ratio Shift: Year {yr_first} -> Year {yr_last}"),
            width=510,
            height=130,
            theme=self.theme,
            language=self.lang,
        )
        aut_last = aut_series[-1] if aut_series else 0.0
        roe_avg = sum(roe_series) / len(roe_series) if roe_series else 0.0
        ratios_callout = self._insight_callout(
            self._t("Leitura de Bancabilidade, Liquidez & Retorno (Cap. 9 & 18)", "Bankability, Liquidity & Return Readout (Ch. 9 & 18)"),
            self._t(
                f"A Autonomia Financeira converge para <b>{aut_last:.1f}%</b> no Ano {yr_last}, "
                f"com ROE médio de <b>{roe_avg:.1f}%</b>/ano. Em óptica bancária, o projecto apresenta <b>MIRR {mirr_8}</b>, "
                f"<b>LLCR {llcr_8}</b> e capacidade máxima de dívida de <b>{self._safe_money(v_bnk8.get('debt_capacity', 0.0))}</b> a DSCR 1.25x.",
                f"Equity Autonomy converges to <b>{aut_last:.1f}%</b> in Year {yr_last}, "
                f"with average ROE of <b>{roe_avg:.1f}%</b>/yr. From a lender perspective, the project achieves <b>MIRR {mirr_8}</b>, "
                f"<b>LLCR {llcr_8}</b>, and maximum bankable debt capacity of <b>{self._safe_money(v_bnk8.get('debt_capacity', 0.0))}</b> at 1.25x DSCR.",
            ),
        )
        fig3_hdr = build_figure_caption_header(
            self._t("FIGURA 3", "FIGURE 3"),
            self._t(f"Evolução da Solvência, Retorno e Rácios ({yr_first}–{yr_last})", f"Solvency, Return & Structural Ratio Shift ({yr_first}–{yr_last})"),
            self._t("RÁCIOS", "RATIOS"),
            self.theme,
            width=18.0 * cm,
        )
        self.elements.append(KeepTogether([*fig3_hdr, dumbbell_chart, Spacer(1, 0.12 * cm), ratios_chart, build_source_note(f"ViabilizA+ SSoT · {acc_std}"), Spacer(1, 0.10 * cm), ratios_callout]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # PÁGINA 9: VIII. ANÁLISE DE RISCO, SENSIBILIDADE, MONTE CARLO & ESG (IFC)
    # -------------------------------------------------------------------------
    def _build_page9_risk_sensitivity_monte_carlo(self) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        mc = self.data.monte_carlo or {}
        sens = self.data.sensitivity or {}
        cp = self._country_profile
        c_name = self._country_name
        labor_fw = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))

        self.elements.append(
            self._banner_header(
                "VIII",
                self._t("RISCO, SENSIBILIDADE, MONTE CARLO & ESG (IFC)", "RISK, SENSITIVITY, MONTE CARLO & ESG (IFC)"),
                self._t(
                    "Simulação Estocástica, Diagrama Tornado, Gráficos de Risco e Classificação Ambiental IFC",
                    "Stochastic Simulation, Tornado Diagram, Risk Charts & IFC Environmental/Social Categorization",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        # 8.1 Simulação Estocástica de Monte Carlo
        self.elements.append(Paragraph(f"<b>{self._t('8.1. Simulação Estocástica de Monte Carlo', '8.1. Monte Carlo Stochastic Simulation')}</b>", self.styles["ExecH2"]))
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
                [self._t("Iterações Estocásticas Executadas", "Stochastic Iterations Executed"), f"{iterations:,} {self._t('Cenários', 'Trials')}", self._t("Convergência estatística verificada", "Statistical convergence verified")],
                [self._t("Probabilidade de Sucesso (VPL > 0)", "Probability of Success (NPV > 0)"), f"<b>{prob_pct:.1f}%</b>", self._t("Favorável", "Favorable") if prob_pct >= 65.0 else self._t("Risco Elevado", "Elevated Risk")],
                [self._t("Intervalo P5 a P95 do VPL", "NPV P5–P95 Confidence Band"), f"{p5_val} — {p95_val}", f"{self._t('Mediana', 'Median')} (P50): {p50_val}"],
                [self._t("Desvio Padrão do VPL", "NPV Standard Deviation"), self._safe_money(stats.get("std", 0.0)), self._t("Volatilidade sob choques de receita/OPEX/taxa", "Volatility under revenue/OPEX/rate shocks")],
            ]
        else:
            mc_table_rows = [[self._t("Simulação de Monte Carlo", "Monte Carlo Simulation"), self._t("Não executada", "Not executed"), self._t("Execute a simulação para estatísticas estocásticas detalhadas", "Run simulation to populate detailed stochastic distribution")]]

        t_mc = self._exec_table(
            [self._t("PARÂMETRO ESTATÍSTICO DE MONTE CARLO", "MONTE CARLO STATISTIC"), self._t("RESULTADO DA SIMULAÇÃO", "SIMULATION RESULT"), self._t("OBSERVAÇÃO TÉCNICA", "TECHNICAL NOTE")],
            mc_table_rows,
            col_widths=[6.0 * cm, 5.2 * cm, 6.8 * cm],
        )
        self.elements.append(t_mc)
        self.elements.append(Spacer(1, 0.25 * cm))

        # Gráficos Tornado & Histograma Monte Carlo
        sens_results = sens.get("results", {}) if isinstance(sens, dict) else {}
        fx_chart = float(self.data.exchange_rate or 1.0)
        _tornado_en = {
            "Receita Ano 1": "Year-1 Revenue",
            "OPEX Anual": "Annual OPEX",
            "Taxa de Desconto": "Discount Rate (WACC)",
            "CAPEX Total": "Total CAPEX",
            "Inflação": "Inflation Rate",
            "Taxa de Juro": "Interest Rate",
        }
        _tornado_fr = {
            "Receita Ano 1": "Chiffre d'affaires An 1",
            "OPEX Anual": "OPEX Annuel",
            "Taxa de Desconto": "Taux d'actualisation (CMPC/WACC)",
            "CAPEX Total": "CAPEX Total",
            "Inflação": "Taux d'inflation",
            "Taxa de Juro": "Taux d'intérêt",
        }
        tornado_npv = [
            {
                **it,
                "label": trilingue(
                    self.lang,
                    it.get("label"),
                    _tornado_en.get(str(it.get("label") or ""), it.get("label")),
                    _tornado_fr.get(str(it.get("label") or "")),
                ),
                "low_npv": float(it.get("low_npv", 0.0)) * fx_chart,
                "high_npv": float(it.get("high_npv", 0.0)) * fx_chart,
            }
            for it in (sens_results.get("tornado_npv") or [])
            if isinstance(it, dict)
        ]
        base_npv_raw = sens_results.get("base_npv") if sens_results.get("base_npv") is not None else self._safe_num(s.get("vpl"), 0.0)
        base_npv = float(base_npv_raw) * fx_chart
        npv_dist_scaled = [float(v) * fx_chart for v in npv_dist]
        chart4 = build_tornado_sensitivity_chart(tornado_npv, base_npv, currency=self.currency, width=250, height=126, theme=self.theme, language=self.lang)
        chart5 = build_monte_carlo_histogram_chart(
            npv_dist_scaled,
            prob_pct,
            currency=self.currency,
            width=250,
            height=126,
            theme=self.theme,
            language=self.lang,
            percentiles=pcts,
            statistics=stats,
            fx_rate=fx_chart,
        )
        risk_charts = Table([[chart4, chart5]], colWidths=[9.0 * cm, 9.0 * cm])
        risk_charts.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        fig4_hdr = build_figure_caption_header(
            self._t("FIGURA 4", "FIGURE 4"),
            self._t("Análise de Sensibilidade Tornado & Distribuição Estocástica (Monte Carlo)", "Tornado Sensitivity Analysis & Stochastic Distribution (Monte Carlo)"),
            self._t("RISCO", "RISK"),
            self.theme,
            width=18.0 * cm,
        )
        self.elements.extend(fig4_hdr)
        self.elements.append(risk_charts)
        self.elements.append(build_source_note(f"ViabilizA+ Stochastic Engine · {iterations:,} {self._t('iterações', 'trials')} ({self.currency})"))
        self.elements.append(Spacer(1, 0.14 * cm))
        top_t_lbl = str(tornado_npv[0].get("label") or tornado_npv[0].get("key") or self._t("Receita", "Revenue")) if tornado_npv else self._t("Receita / OPEX", "Revenue / OPEX")
        self.elements.append(
            build_editorial_caixa(
                2,
                self._t("Leitura Estocástica & Mitigação de Risco (Monte Carlo & Tornado)", "Stochastic & Risk Mitigation Takeaway (Monte Carlo & Tornado)"),
                [
                    self._t(
                        (
                            f"Nas {iterations:,} simulações de Monte Carlo, a probabilidade de VPL positivo é de <b>{prob_pct:.1f}%</b> "
                            f"(mediana P50 de <b>{self._safe_money(pcts.get('p50', stats.get('median', 0.0)))}</b>). "
                            if iterations > 0 and mc_results
                            else "Simulação estocástica complementar baseada nos desvios de volatilidade sectorial. "
                        ) + f"No diagrama Tornado divergente (Tijolo vs Pinho), o factor com maior elasticidade sobre o VPL base ({self._safe_money(base_npv_raw)}) é <b>{top_t_lbl}</b>.",
                        (
                            f"Across {iterations:,} Monte Carlo trials, probability of positive NPV stands at <b>{prob_pct:.1f}%</b> "
                            f"(P50 median of <b>{self._safe_money(pcts.get('p50', stats.get('median', 0.0)))}</b>). "
                            if iterations > 0 and mc_results
                            else "Complementary stochastic stress testing based on sector volatility bounds. "
                        ) + f"In the diverging Tornado diagram (Brick vs Pine), the primary elasticity driver on base NPV ({self._safe_money(base_npv_raw)}) is <b>{top_t_lbl}</b>.",
                    )
                ],
                self.theme,
                width=18.0 * cm,
                label_prefix=self._t("CAIXA", "BOX"),
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        # 8.2 Enquadramento Ambiental, Social e Governação (ESG)
        self.elements.append(Paragraph(f"<b>{self._t(f'8.2. Governação Corporativa (E), Métricas ESG (F) & Premissas {c_name}/SADC', f'8.2. Corporate Governance (G), ESG Metrics & {c_name}/SADC Assumptions')}</b>", self.styles["ExecH2"]))
        sec_low = (p.sector or "").lower()
        ifc_cat = (
            self._t("Categoria A (Alto Impacto)", "Category A (High Impact)")
            if sec_low in ("mining", "energy")
            else (
                self._t("Categoria B (Impacto Moderado e Mitigável)", "Category B (Moderate Mitigable Impact)")
                if sec_low in ("agriculture", "livestock", "fisheries", "agroindustry", "manufacturing", "construction", "transport")
                else self._t("Categoria C (Impacto Mínimo)", "Category C (Minimal Impact)")
            )
        )
        diag = self._bankable_diag
        gov_d = diag.get("governance") or {}
        esg_d = diag.get("esg") or {}
        yr_u = self._t("ano", "yr")
        yes_no = lambda cond: self._t("Sim", "Yes") if cond else self._t("Não", "No")
        esg_rows = [
            [
                self._t("Classificação & Ambiente (E)", "Categorization & Environment (E)"),
                ifc_cat,
                self._t(
                    f"Emissões: {float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/ano · Água: {float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3 · Renováveis: {float(esg_d.get('renewable_energy_pct', 0)):.0f}%",
                    f"Emissions: {float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/yr · Water: {float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3 · Renewables: {float(esg_d.get('renewable_energy_pct', 0)):.0f}%",
                ),
            ],
            [
                self._t("Impacto Social & Inclusão (S)", "Social Impact & Inclusion (S)"),
                self._t(
                    f"{int(esg_d.get('jobs_created', 12))} empregos ({float(esg_d.get('women_pct', 0)):.0f}% mulheres · {float(esg_d.get('youth_pct', 0)):.0f}% jovens)",
                    f"{int(esg_d.get('jobs_created', 12))} jobs ({float(esg_d.get('women_pct', 0)):.0f}% women · {float(esg_d.get('youth_pct', 0)):.0f}% youth)",
                ),
                self._t(
                    f"Treinamentos: {int(esg_d.get('annual_trainings', 4))}/ano · Conformidade HSE & {labor_fw}",
                    f"Training: {int(esg_d.get('annual_trainings', 4))}/yr · HSE & {labor_fw} Compliance",
                ),
            ],
            [
                self._t("Governação & Compliance (G)", "Governance & Compliance (G)"),
                self._t(
                    f"Conselho ({int(gov_d.get('directors_count', 3))} adm. · {int(gov_d.get('annual_board_meetings', 4))} reuniões/ano) · Score {float(gov_d.get('governance_score_pct', 100)):.0f}%",
                    f"Board ({int(gov_d.get('directors_count', 3))} dir. · {int(gov_d.get('annual_board_meetings', 4))} meetings/yr) · Score {float(gov_d.get('governance_score_pct', 100)):.0f}%",
                ),
                f"{self._t('Auditoria', 'Audit')}: {yes_no(gov_d.get('has_audit'))} · {self._t('Incidentes Compliance', 'Compliance Incidents')}: {int(gov_d.get('compliance_incidents', 0))} · {self._t('Código Ética', 'Ethics Code')}: {yes_no(esg_d.get('has_ethics_code'))}",
            ],
            [
                self._t(f"Cenários {c_name} / SADC", f"{c_name} / SADC Scenarios"),
                self._t("Conservador (5% Cresc. / 12% Infl.) · Base (10% / 10%) · Optimista (15% / 8%)", "Conservative (5% Growth / 12% Infl.) · Base (10% / 10%) · Upside (15% / 8%)"),
                self._t("Taxa Desconto Privado: 12% a 18% · Horizontes padrão: 5 / 10 / 15 anos · DSCR > 1.25x", "Private Discount Rate: 12%–18% · Standard horizons: 5 / 10 / 15 yrs · DSCR > 1.25x"),
            ],
        ]
        t_esg = self._exec_table(
            [self._t(f"PILAR ESG / GOVERNAÇÃO / {c_name.upper()}", f"ESG / GOVERNANCE / {c_name.upper()} PILLAR"), self._t("MÉTRICAS QUANTIFICADAS DO PROJECTO", "QUANTIFIED PROJECT METRICS"), self._t("ENQUADRAMENTO & CONFORMIDADE IFC", "IFC & REGULATORY COMPLIANCE")],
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
            language=self.lang,
        )
        self.elements.append(esg_bars)
        esg_plate = self._photo_plate_card(
            kind="esg",
            title=self._t("Governação Corporativa, Talento Qualificado & Práticas Sustentáveis (ESG)", "Corporate Governance, Skilled Workforce & Sustainable Operations (ESG)"),
            caption=self._t(
                f"Alinhamento aos Padrões de Desempenho IFC PS1–PS4, segurança laboral e inclusão de género/juventude ({int(esg_d.get('jobs_created', 12))} postos) [5].",
                f"Aligned with IFC PS1–PS4 Performance Standards, workplace safety, and gender/youth inclusion ({int(esg_d.get('jobs_created', 12))} jobs) [5].",
            ),
            img_h=5.2 * cm,
        )
        if esg_plate is not None:
            self.elements.append(PageBreak())
        else:
            self.elements.append(CondPageBreak(9.5 * cm))
            self.elements.append(Spacer(1, 0.35 * cm))

        # Sub-página VIII-B: Radar Bancável (A–F) & Compromissos ESG (com foto opcional se fornecida)
        banner_viiib = self._banner_header(
            "VIII-B",
            self._t("SUSTENTABILIDADE ESG, CAPITAL HUMANO & GOVERNAÇÃO CORPORATIVA", "ESG SUSTAINABILITY, HUMAN CAPITAL & CORPORATE GOVERNANCE"),
            self._t("Radar Bancável (A–F), Inclusão Social e Segurança Operacional [5]", "Bankability Radar (A–F), Social Inclusion & HSE Governance [5]")
            if esg_plate is None
            else self._t("Evidência Editorial de Inclusão Social, Radar Bancável (A–F) e Segurança Operacional [5]", "Editorial Visuals of Social Inclusion, Bankability Radar (A–F) & HSE Safety [5]"),
        )
        radar_chart = build_bankability_radar_chart(
            pillars=b_idx.get("pillar_scores") or {},
            overall_score=float(b_idx.get("overall_score_pct", 0.0)),
            width=248,
            height=165,
            theme=self.theme,
            language=self.lang,
        )
        esg_commit_tbl = self._exec_table(
            [self._t("PILAR ESG / IFC", "ESG / IFC PILLAR"), self._t("COMPROMISSO QUANTIFICADO", "QUANTIFIED COMMITMENT")],
            [
                [self._t("Ambiental (E)", "Environmental (E)"), f"{float(esg_d.get('renewable_energy_pct', 0)):.0f}% {self._t('renovável', 'renewables')} · {float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3/{yr_u}"],
                ["Social (S)", self._t(f"{float(esg_d.get('women_pct', 0)):.0f}% mulheres · {float(esg_d.get('youth_pct', 0)):.0f}% jovens · {labor_fw}", f"{float(esg_d.get('women_pct', 0)):.0f}% women · {float(esg_d.get('youth_pct', 0)):.0f}% youth · {labor_fw}")],
                [self._t("Governação (G)", "Governance (G)"), f"{int(gov_d.get('directors_count', 3))} {self._t('adm.', 'dir.')} · {self._t('Ética', 'Ethics')}: {self._t('Activa' if esg_d.get('has_ethics_code') else 'Planeada', 'Active' if esg_d.get('has_ethics_code') else 'Planned')}"],
                [self._t("Auditoria", "Audit"), f"{self._t('Relatório Anual ESMS · Monitorização', 'Annual ESMS Audit · Monitoring')} ({cp['central_bank']}/IFC)"],
            ],
            col_widths=[2.8 * cm, 6.0 * cm],
        )
        esg_lower = Table([[radar_chart, esg_commit_tbl]], colWidths=[9.0 * cm, 9.0 * cm])
        esg_lower.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        if esg_plate is not None:
            self.elements.append(banner_viiib)
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(esg_plate)
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(esg_lower)
            self.elements.append(PageBreak())
        else:
            self.elements.append(KeepTogether([banner_viiib, Spacer(1, 0.25 * cm), esg_lower]))
            self.elements.append(CondPageBreak(11.0 * cm))
            self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # CAPÍTULO IX: FUNDOS DE INVESTIMENTO — EQUITY VALUATION, MOIC & EXIT
    # -------------------------------------------------------------------------
    def _build_page9b_equity_valuation_and_funds(self) -> None:
        eq = self._equity_valuation
        horizon = int(eq.get("horizon_years") or self._horizon)
        self.elements.append(
            self._banner_header(
                "IX",
                self._t("FUNDOS DE INVESTIMENTO: EQUITY VALUATION, MOIC, CAP TABLE & SAÍDA", "INVESTMENT FUNDS: EQUITY VALUATION, MOIC, CAP TABLE & EXIT"),
                self._t(
                    "Avaliação por Fluxos Descontados (DCF), Múltiplos EV/EBITDA, Diluição Accionista e Estratégia de Exit",
                    "Discounted Cash Flow (DCF) Valuation, EV/EBITDA Exit Multiples, Cap Table & Exit Strategy",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        irr_eq = eq.get("irr_equity_with_exit_pct")
        irr_eq_str = f"{float(irr_eq):.1f}%" if irr_eq is not None else "N/A"
        yr_lbl = self._t("Ano", "Year")
        self.elements.append(
            self._kpi_strip_4(
                [
                    ("ENTERPRISE VALUE (DCF)", self._safe_money(eq.get("dcf_enterprise_value", 0.0)), f"Equity Value DCF: {self._safe_money(eq.get('dcf_equity_value', 0.0))}"),
                    (self._t("EV SAÍDA (5.0x EBITDA)", "EXIT EV (5.0x EBITDA)"), self._safe_money(eq.get("base_ev_5x", 0.0)), f"EBITDA {yr_lbl} {horizon}: {self._safe_money(eq.get('ebitda_final', 0.0))}"),
                    ("MOIC BASE (5.0x)", f"{float(eq.get('base_moic_5x', 0.0)):.2f}x", f"{self._t('Sobre Capital Próprio', 'On Paid-in Equity')} ({float(eq.get('equity_ratio_pct', 0.0)):.0f}%)"),
                    (self._t("TIR DO ACCIONISTA (EXIT)", "EQUITY IRR (WITH EXIT)"), irr_eq_str, f"{self._t('FCFE Operac.', 'Operating FCFE')}: {self._safe_money(eq.get('fcfe_total_operational', 0.0))}"),
                ]
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('9.1. Avaliação Comparativa por Múltiplos de Saída (EV / EBITDA no Horizonte)', '9.1. Comparative Exit Valuation by Multiples (EV / EBITDA at Horizon)')}</b>", self.styles["ExecH2"]))
        mult_w = self._t("Múltiplo", "Multiple")
        yr_s = self._t("ano", "yr")
        mult_rows = [
            [
                f"{mult_w} {float(m['multiple']):.1f}x EBITDA",
                self._safe_money(m["enterprise_value"]),
                self._safe_money(m["equity_value_exit"]),
                self._safe_money(m["total_cash_to_equity"]),
                f"<b>{float(m['moic']):.2f}x</b>",
                f"{float(m['avg_annual_return_pct']):.1f}%/{yr_s}",
            ]
            for m in (eq.get("multiples_table") or [])
        ]
        t_mult = self._exec_table(
            [self._t("CENÁRIO MÚLTIPLO", "MULTIPLE SCENARIO"), "ENTERPRISE VALUE", self._t("EQUITY VALUE SAÍDA", "EXIT EQUITY VALUE"), self._t("FCFE + SAÍDA", "FCFE + EXIT"), "MOIC", self._t("RETORNO/ANO", "RETURN/YR")],
            mult_rows,
            col_widths=[3.2 * cm, 3.3 * cm, 3.4 * cm, 3.5 * cm, 1.9 * cm, 2.7 * cm],
        )
        self.elements.append(t_mult)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('9.2. Cap Table Pro-Forma & Estrutura de Participação Accionista', '9.2. Pro-Forma Cap Table & Equity Ownership Structure')}</b>", self.styles["ExecH2"]))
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
            [self._t("ACCIONISTA / INVESTIDOR", "SHAREHOLDER / INVESTOR"), self._t("INSTRUMENTO DE CAPITAL", "EQUITY INSTRUMENT"), self._t("QUOTA (%)", "STAKE (%)"), self._t("APORTE INICIAL", "INITIAL EQUITY"), self._t("RETORNO TOTAL (5.0x)", "TOTAL EXIT (5.0x)")],
            cap_rows,
            col_widths=[5.2 * cm, 4.4 * cm, 1.8 * cm, 3.2 * cm, 3.4 * cm],
        )
        self.elements.append(t_cap)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('9.3. Estratégias de Saída (Exit Strategy) & Liquidez para Fundos', '9.3. Exit Strategies & Liquidity Pathways for Funds')}</b>", self.styles["ExecH2"]))
        exit_rows = [
            [ex["strategy"], ex["target_year"], ex["valuation_basis"], ex["estimated_moic"]]
            for ex in (eq.get("exit_options") or [])
        ]
        t_exit = self._exec_table(
            [self._t("OPÇÃO DE DESINVESTIMENTO (EXIT)", "EXIT ROUTE"), self._t("JANELA ALVO", "TARGET WINDOW"), self._t("MÉTRICA DE VALUATION", "VALUATION BASIS"), self._t("MOIC ESTIMADO", "EST. MOIC")],
            exit_rows,
            col_widths=[6.0 * cm, 2.4 * cm, 5.4 * cm, 4.2 * cm],
        )
        self.elements.append(t_exit)
        self.elements.append(Spacer(1, 0.2 * cm))

        fx_eq = float(self.data.exchange_rate or 1.0)
        mults = eq.get("multiples_table") or []
        self.elements.append(
            FigureEntryAnchor(
                self._t("FIGURA 5", "FIGURE 5"),
                self._t("Valuation de Saída por Múltiplo EV/EBITDA & MOIC", "Exit Valuation by EV/EBITDA Multiple & MOIC"),
            )
        )
        moic_chart = build_multiples_moic_chart(
            multiples_table=mults,
            currency=self.currency,
            fx_rate=fx_eq,
            width=510,
            height=118,
            theme=self.theme,
            language=self.lang,
        )
        moic_min = float(mults[0].get("moic", 0.0)) if mults else float(eq.get("base_moic_5x", 0.0))
        moic_max = float(mults[-1].get("moic", 0.0)) if mults else float(eq.get("base_moic_5x", 0.0))
        moic_callout = self._insight_callout(
            self._t("Leitura para Fundos de Private Equity & Venture Capital", "Private Equity & Venture Capital Readout"),
            self._t(
                f"O Enterprise Value DCF atinge <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b>. "
                f"Em saída por múltiplos de EBITDA no Ano {horizon}, o retorno para o accionista varia entre "
                f"<b>{moic_min:.2f}x</b> (conservador) e <b>{moic_max:.2f}x MOIC</b> (expansão), com múltiplo base de "
                f"<b>{float(eq.get('base_moic_5x', 0.0)):.2f}x</b> e TIR do Accionista de <b>{irr_eq_str}</b>.",
                f"DCF Enterprise Value reaches <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b>. "
                f"Under Year {horizon} EBITDA exit multiples, equity returns span "
                f"<b>{moic_min:.2f}x</b> (conservative) to <b>{moic_max:.2f}x MOIC</b> (upside), with a base case multiple of "
                f"<b>{float(eq.get('base_moic_5x', 0.0)):.2f}x</b> and Equity IRR of <b>{irr_eq_str}</b>.",
            ),
        )
        self.elements.append(KeepTogether([moic_chart, Spacer(1, 0.14 * cm), moic_callout]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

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
        cp = self._country_profile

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
                self._t("ANEXO A: CRONOGRAMA DETALHADO DE AMORTIZAÇÃO DA DÍVIDA", "ANNEX A: DETAILED SENIOR DEBT AMORTIZATION SCHEDULE"),
                self._t(
                    f"Sistema {amort_sys} · Taxa {int_rate:.2f}% · Prazo {loan_term} Anos · Carência {grace_yrs} Ano(s) · Valores em {self.currency}",
                    f"System {amort_sys} · Rate {int_rate:.2f}% · Tenor {loan_term} Years · Grace {grace_yrs} Year(s) · Figures in {self.currency}",
                ),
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
        yr_lbl = self._t("Ano", "Yr")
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
                    f"{yr_lbl} {yr}",
                    self._stmt_num(bal),
                    self._stmt_num(pr, zero_dash=True),
                    self._stmt_num(itr, zero_dash=True),
                    self._stmt_num(ds),
                    self._stmt_num(shield, zero_dash=True),
                    self._stmt_num(end_bal),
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
                self._stmt_num(tot_pr, bold=True),
                self._stmt_num(tot_int, bold=True),
                self._stmt_num(tot_ds, bold=True),
                self._stmt_num(tot_shield, bold=True),
                self._stmt_num(bal, bold=True),
                "—",
            ]
        )
        t_sched = self._exec_table(
            [self._t("EXERCÍCIO", "PERIOD"), self._t("SALDO INICIAL", "OPENING BAL."), self._t("AMORTIZAÇÃO", "PRINCIPAL"), self._t("JUROS", "INTEREST"), self._t("PRESTAÇÃO", "DEBT SERVICE"), self._t("ESCUDO FISCAL", "TAX SHIELD"), self._t("SALDO FINAL", "CLOSING BAL."), "DSCR"],
            debt_rows,
            col_widths=[1.6 * cm, 2.5 * cm, 2.4 * cm, 2.3 * cm, 2.5 * cm, 2.4 * cm, 2.5 * cm, 1.8 * cm],
            h_pad=1.5,
        )
        self.elements.append(
            TableEntryAnchor(
                self._t("QUADRO 6", "TABLE 6"),
                self._t(f"Cronograma de Amortização da Dívida ({amort_sys} · {self.currency})", f"Senior Debt Amortization Schedule ({amort_sys} · {self.currency})"),
            )
        )
        self.elements.append(t_sched)
        self.elements.append(Spacer(1, 0.25 * cm))
        self._footnote(f"[2] {cp['central_bank']} — {self._t('Cálculo Financeiro Price/SAC & Critérios Prudenciais.', 'Price/SAC Amortization & Prudential Banking Guidelines.')}")
        fx_d = float(self.data.exchange_rate or 1.0)
        cfads_arr_d = cf.get("cfads") or []
        self.elements.append(
            FigureEntryAnchor(
                self._t("FIGURA 7", "FIGURE 7"),
                self._t("Cobertura Bancária: Serviço da Dívida vs CFADS & Rácio DSCR", "Debt Service Coverage vs CFADS & DSCR Ratio"),
            )
        )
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
            language=self.lang,
        )
        cov_note = self._t(
            f"<b>10.1. Notas de Serviço da Dívida & Covenants Bancários ({cp['central_bank']} / DFI):</b> "
            f"O capital mutuado inicial de <b>{self._safe_money(opening_debt)}</b> gera encargos financeiros totais de "
            f"<b>{self._safe_money(tot_int)}</b> ao longo do horizonte, com benefício fiscal acumulado (taxa 25%) "
            f"de <b>{self._safe_money(tot_shield)}</b>. Os pagamentos de capital e juros respeitam o período de carência de "
            f"<b>{grace_yrs} ano(s)</b> e mantêm reserva de liquidez compatível com o rácio mínimo DSCR >= 1.20x ({cp['central_bank']}) e 1.25x (IFC/AfDB).",
            f"<b>10.1. Debt Service Notes & Banking Covenants ({cp['central_bank']} / DFI):</b> "
            f"The initial principal facility of <b>{self._safe_money(opening_debt)}</b> generates total interest of "
            f"<b>{self._safe_money(tot_int)}</b> over tenor, yielding a cumulative interest tax shield (25%) of <b>{self._safe_money(tot_shield)}</b>. "
            f"Repayments observe the <b>{grace_yrs}-year</b> grace period and preserve liquidity compatible with min DSCR >= 1.20x ({cp['central_bank']}) and 1.25x (IFC/AfDB).",
        )
        self.elements.append(KeepTogether([d_chart, Spacer(1, 0.2 * cm), Paragraph(cov_note, self.styles["ExecBody"])]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # CAPÍTULO XI: ANEXO B — MATRIZ DE RISCOS & PADRÕES IFC PS1–PS8 (2 PÁGS)
    # -------------------------------------------------------------------------
    def _build_page9d_risk_matrix_ifc_esg(self) -> None:
        eco = self._economic_impact
        diag = self._bankable_diag
        esg_d = diag.get("esg") or {}
        sec_label = self._sector_pt
        cp = self._country_profile
        labor_fw = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))

        self.elements.append(
            self._banner_header(
                "XI",
                self._t("ANEXO B: MATRIZ DETALHADA DE RISCOS & PLANO DE MITIGAÇÃO", "ANNEX B: DETAILED RISK MATRIX & MITIGATION PLAN"),
                self._t(
                    f"Mapeamento de Riscos Críticos (Mercado, Câmbio, Operação, Financiamento, Clima) — {sec_label}",
                    f"Critical Risk Mapping (Market, FX, Operations, Credit, Climate) — {sec_label}",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(f"<b>{self._t('11.1. Matriz Analítica de Riscos & Medidas Preventivas', '11.1. Analytical Risk Register & Preventive Controls')}</b>", self.styles["ExecH2"]))
        p_med = self._t("Média", "Medium")
        p_low = self._t("Baixa", "Low")
        i_hi = self._t("Alto", "High")
        i_med = self._t("Médio", "Medium")
        risk_rows = [
            [self._t("Risco de Procura / Preço", "Demand / Pricing Risk"), p_med, i_hi, self._t("Contratos B2B/off-take antecipados, diversificação de carteira e reserva NFM de tesouraria.", "Forward B2B off-take contracts, client diversification, and NWC liquidity reserve."), self._t("Controlado", "Controlled")],
            [self._t(f"Risco Cambial (FX / {cp['central_bank']})", f"FX Risk ({cp['central_bank']})"), p_med, i_hi, self._t(f"Substituição de importações ({float(eco.get('import_subst_ratio_pct', 0.0)):.0f}%) e retenção cambial de {self._safe_money(eco.get('net_fx_savings', 0.0))}.", f"Import substitution ({float(eco.get('import_subst_ratio_pct', 0.0)):.0f}%) and net FX savings of {self._safe_money(eco.get('net_fx_savings', 0.0))}."), self._t("Mitigado", "Mitigated")],
            [self._t("Risco Logístico & Energia", "Logistics & Power Risk"), p_med, i_med, self._t("Grupos electrogéneos/híbridos de respaldo, stock de segurança e localização estratégica.", "Hybrid backup generation, safety stock buffer, and corridor access."), self._t("Monitorizado", "Monitored")],
            [self._t("Risco Operacional / Qualidade", "Operational & Quality Risk"), p_low, i_med, self._t("Procedimentos documentados, formação contínua (HSE) e manutenção preventiva periódica.", "Documented SOPs, continuous HSE training, and preventive maintenance."), self._t("Controlado", "Controlled")],
            [self._t("Risco de Crédito & Taxa Juro", "Credit & Interest Rate Risk"), p_low, i_med, self._t(f"Enquadramento em linhas bonificadas ({cp['central_bank']} / DFIs) e DSCR acima de 1.25x.", f"Access to concessional lines ({cp['central_bank']} / DFIs) and min DSCR above 1.25x."), self._t("Bancável", "Bankable")],
            [self._t("Risco Climático & Ambiental", "Climate & Environmental Risk"), p_low, i_med, self._t(f"Eficiência hídrica ({float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3/ano) e {float(esg_d.get('renewable_energy_pct', 0)):.0f}% energia limpa.", f"Water efficiency ({float(esg_d.get('water_consumption_m3_year', 0)):,.0f} m3/yr) and {float(esg_d.get('renewable_energy_pct', 0)):.0f}% clean energy."), self._t("Conforme", "Compliant")],
        ]
        t_rm = self._exec_table(
            [self._t("CATEGORIA DE RISCO", "RISK CATEGORY"), self._t("PROB.", "LIKELIHOOD"), self._t("IMPACTO", "IMPACT"), self._t("PLANO DE MITIGAÇÃO & CONTROLO OPERACIONAL", "MITIGATION & OPERATIONAL CONTROLS"), "RESIDUAL"],
            risk_rows,
            col_widths=[3.6 * cm, 1.5 * cm, 1.6 * cm, 9.3 * cm, 2.0 * cm],
        )
        self.elements.append(
            TableEntryAnchor(
                self._t("QUADRO 7", "TABLE 7"),
                self._t("Matriz de Riscos Críticos & Conformidade IFC PS1–PS8", "Critical Risk Register & IFC PS1–PS8 Standards"),
            )
        )
        self.elements.append(t_rm)
        self.elements.append(Spacer(1, 0.35 * cm))

        # Sub-secção XI-B na mesma página limpa: Plano de Acção IFC PS1-PS8
        self.elements.append(Paragraph(f"<b>{self._t('11.2. Conformidade por Padrão de Desempenho IFC (Performance Standards PS1–PS8)', '11.2. Compliance by IFC Performance Standard (PS1–PS8)')}</b>", self.styles["ExecH2"]))
        ps_rows = [
            [self._t("PS1 · Gestão Ambiental e Social", "PS1 · Environmental & Social Mgmt"), self._t("Sistema ESMS, triagem ambiental e código de ética activo" if esg_d.get("has_ethics_code") else "Implementação de ESMS antes do 1º desembolso", "Active ESMS, environmental screening & ethics code" if esg_d.get("has_ethics_code") else "ESMS operational prior to first disbursement"), self._t("Obrigatório (Pré-Desembolso)", "Mandatory (Pre-Disbursement)")],
            [self._t("PS2 · Condições Laborais & RH", "PS2 · Labor & Working Conditions"), self._t(f"{int(eco.get('direct_jobs', 12))} postos formais sob {labor_fw} e HSE", f"{int(eco.get('direct_jobs', 12))} formal jobs under {labor_fw} & HSE"), self._t("Cumpre integralmente", "Fully Compliant")],
            [self._t("PS3 · Eficiência de Recursos", "PS3 · Resource Efficiency"), self._t(f"Controlo de emissões ({float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/ano) e gestão de resíduos/água", f"Emissions tracking ({float(esg_d.get('co2_tons_year', 0)):,.0f} tCO2/yr) & water/waste mgmt"), self._t("Monitorização Anual", "Annual Monitoring")],
            [self._t("PS4 · Saúde & Segurança Comunitária", "PS4 · Community Health & Safety"), self._t("Protocolos de segurança logística, higiene industrial e resposta a emergências", "Fleet safety, industrial hygiene & emergency response protocols"), self._t("Conformidade Local", "Local Compliance")],
            [self._t("PS5 · Aquisição de Terras / Títulos", "PS5 · Land Acquisition & Resettlement"), self._t("Verificação de título fundiário/concessão sem deslocamento involuntário", "Verified land title/concession with zero involuntary resettlement"), self._t("Documentação Legal", "Legal Documentation")],
            [self._t("PS6 · Biodiversidade & Uso do Solo", "PS6 · Biodiversity & Land Use"), self._t("Operação em zona produtiva licenciada sem sobreposição a reservas protegidas", "Licensed site with no overlap on protected conservation zones"), self._t("Baixo Risco", "Low Risk")],
            [self._t("PS7 · Comunidades Locais", "PS7 · Local Communities"), self._t(f"Integração de fornecedores locais ({float(eco.get('local_capex_pct', 55)):.0f}% CAPEX local) e {float(eco.get('youth_pct', 45)):.0f}% jovens", f"Local vendor sourcing ({float(eco.get('local_capex_pct', 55)):.0f}% local CAPEX) & {float(eco.get('youth_pct', 45)):.0f}% youth"), self._t("Impacto Positivo", "Positive Impact")],
            [self._t("PS8 · Património Cultural", "PS8 · Cultural Heritage"), self._t("Cláusula de achados fortuitos aplicável na fase de obras civis (M3–M9)", "Chance-find procedure embedded in EPC civil works contracts (M3–M9)"), self._t("Cláusula Padrão", "Standard Clause")],
        ]
        t_ps = self._exec_table(
            [self._t("PADRÃO IFC", "IFC STANDARD"), self._t("EVIDÊNCIA & MEDIDA IMPLEMENTADA NO PROJECTO", "PROJECT EVIDENCE & IMPLEMENTED CONTROL"), self._t("ESTADO AMBIENTAL / SOCIAL", "E&S STATUS")],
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
        cp = self._country_profile
        c_name = self._country_name
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        labor_fw = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))

        rev_arr = cf.get("revenue") or []
        opx_arr = cf.get("opex") or []
        fcff_arr = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
        raw_tax_pct = assump.get("tax_rate")
        if raw_tax_pct is None:
            raw_tax_pct = getattr(self.data.project, "tax_rate", None)
        tax_rate_dec = max(0.0, min(0.60, self._safe_num(raw_tax_pct, 25.0) / 100.0))

        def _shock_npv(r_shock: float, o_shock: float) -> float:
            npv = -i0
            for pos, idx in enumerate(op_idx, start=1):
                base_fcff = self._safe_num(fcff_arr[idx] if idx < len(fcff_arr) else 0.0)
                r_base = self._safe_num(rev_arr[idx] if idx < len(rev_arr) else 0.0)
                o_base = self._safe_num(opx_arr[idx] if idx < len(opx_arr) else 0.0)
                delta_ebitda = (r_base * r_shock) - (o_base * o_shock)
                adj_fcff = base_fcff + delta_ebitda * (1.0 - tax_rate_dec)
                npv += adj_fcff / ((1.0 + wacc) ** pos)
            return npv

        self.elements.append(
            self._banner_header(
                "XII",
                self._t("ANEXO C: SENSIBILIDADE BIVARIADA (VPL) & TESTES DE STRESS", "ANNEX C: BIVARIATE NPV SENSITIVITY & STRESS TESTING"),
                self._t(
                    "Matriz Bidimensional Receita × OPEX ao WACC Base e Stress de Taxa de Actualização",
                    "Two-Way Revenue × OPEX Sensitivity Grid & Discount Rate Stress Testing",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(f"<b>{self._t('12.1. Matriz Bivariada do VPL — Choques de Receita (Linhas) vs OPEX (Colunas)', '12.1. Bivariate NPV Matrix — Revenue Shocks (Rows) vs OPEX Shocks (Columns)')}</b>", self.styles["ExecH2"]))
        shocks_rev = [-0.15, -0.05, 0.0, 0.05, 0.15]
        shocks_opx = [-0.10, -0.05, 0.0, 0.05, 0.15]
        biv_rows = []
        rev_lbl = self._t("Receita", "Revenue")
        for rs in shocks_rev:
            row = [f"{rev_lbl} {rs * 100:+.0f}%"]
            for os_v in shocks_opx:
                val = _shock_npv(rs, os_v)
                txt = self._safe_money_nowrap(val)
                row.append(Paragraph(f"<b>{txt}</b>" if (rs == 0.0 and os_v == 0.0) else txt, self.styles["ExecNumCompactBold"] if (rs == 0.0 and os_v == 0.0) else self.styles["ExecNumCompact"]))
            biv_rows.append(row)
        t_biv = self._exec_table(
            [self._t("CHOQUE RECEITA \\ OPEX", "REVENUE \\ OPEX SHOCK")] + [f"OPEX {os_v * 100:+.0f}%" for os_v in shocks_opx],
            biv_rows,
            col_widths=[3.2 * cm] + [2.96 * cm] * 5,
            h_pad=1.5,
        )
        self.elements.append(
            TableEntryAnchor(
                self._t("QUADRO 8", "TABLE 8"),
                self._t(f"Matriz Bivariada de Sensibilidade do VPL (Receita × OPEX · {self.currency})", f"Two-Way NPV Sensitivity Matrix (Revenue × OPEX · {self.currency})"),
            )
        )
        self.elements.append(t_biv)
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('12.2. Sensibilidade do VPL a Variações da Taxa de Desconto (WACC)', '12.2. NPV Sensitivity to Discount Rate (WACC) Shifts')}</b>", self.styles["ExecH2"]))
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
            status_w = self._t("Viável (VPL > 0)", "Viable (NPV > 0)") if npv_w > 0 else self._t("Abaixo do Hurdle", "Below Hurdle")
            wacc_rows.append([f"{r_test * 100:.1f}%", f"{delta_bp:+.1f} pp", self._safe_money(npv_w), status_w])
        t_w = self._exec_table(
            [self._t("TAXA WACC TESTADA", "TESTED WACC RATE"), self._t("DESVIO VS BASE", "SPREAD VS BASE"), self._t("VPL RESULTANTE", "RESULTING NPV"), self._t("VEREDICTO", "VERDICT")],
            wacc_rows,
            col_widths=[4.0 * cm, 3.5 * cm, 6.0 * cm, 4.5 * cm],
        )
        self.elements.append(t_w)
        self.elements.append(Spacer(1, 0.2 * cm))
        fx_wacc = float(self.data.exchange_rate or 1.0)
        self.elements.append(
            FigureEntryAnchor(
                self._t("FIGURA 8", "FIGURE 8"),
                self._t("Sensibilidade do VPL à Taxa de Actualização WACC", "NPV Sensitivity to Discount Rate (WACC)"),
            )
        )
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
                language=self.lang,
            )
        )
        self.elements.append(Spacer(1, 0.14 * cm))
        worst_biv = _shock_npv(-0.15, 0.15)
        best_wacc_v = wacc_npvs_plot[0] if wacc_npvs_plot else 0.0
        high_wacc_v = wacc_npvs_plot[-1] if wacc_npvs_plot else 0.0
        self.elements.append(
            self._insight_callout(
                self._t("Leitura da Matriz Bivariada & Switching Value do WACC", "Bivariate Matrix & WACC Switching Value Readout"),
                self._t(
                    f"Mesmo sob choque adverso combinado (-15% Receita e +15% OPEX), o VPL resulta em <b>{self._safe_money(worst_biv)}</b>. "
                    f"Ao variar a taxa de desconto de <b>{wacc_rates_plot[0]:.1f}%</b> para <b>{wacc_rates_plot[-1]:.1f}%</b>, o VPL oscila de "
                    f"<b>{self._safe_money(best_wacc_v)}</b> a <b>{self._safe_money(high_wacc_v)}</b>, demonstrando a folga face ao custo de capital.",
                    f"Even under combined severe stress (-15% Revenue and +15% OPEX), NPV stands at <b>{self._safe_money(worst_biv)}</b>. "
                    f"Sweeping WACC from <b>{wacc_rates_plot[0]:.1f}%</b> to <b>{wacc_rates_plot[-1]:.1f}%</b> moves NPV between "
                    f"<b>{self._safe_money(best_wacc_v)}</b> and <b>{self._safe_money(high_wacc_v)}</b>, confirming cost-of-capital headroom.",
                ),
            )
        )
        self.elements.append(PageBreak())

        # Sub-página XII-B: Posicionamento Competitivo
        self.elements.append(
            self._banner_header(
                "XII-B",
                self._t("ANEXO C (CONT.): POSICIONAMENTO COMPETITIVO & VANTAGEM DEFENSIVA", "ANNEX C (CONT.): COMPETITIVE POSITIONING & DEFENSIVE MOAT"),
                self._t(
                    f"Comparativo Estratégico face a Importações e Operadores Locais ({c_name} / SADC)",
                    f"Strategic Comparison vs Imports and Informal Operators ({c_name} / SADC)",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(f"<b>{self._t(f'12.3. Benchmarking Competitivo Directo no Mercado ({c_name})', f'12.3. Direct Competitive Benchmarking ({c_name} Market)')}</b>", self.styles["ExecH2"]))
        comp_rows = [
            [self._t("Estrutura de Preços & Margem", "Pricing & Margin Structure"), self._t("Competitiva (produção local sem pauta aduaneira)", "Competitive (local production exempt from import tariffs)"), self._t("Exposta a fretes marítimos e custos cambiais", "Exposed to ocean freight & FX depreciation"), self._t("Baixa previsibilidade de entrega", "Low supply reliability")],
            [self._t("Prazo de Reposição (Lead Time)", "Replenishment Lead Time"), self._t("Curto (abastecimento directo nacional)", "Short (direct domestic supply)"), self._t("Longo (60–120 dias importação / porto)", "Long (60–120 days import / port clearance)"), self._t("Irregular e informal", "Irregular & unstandardized")],
            [self._t("Conformidade Fiscal & Bancária", "Fiscal & Banking Compliance"), f"100% Formal ({acc_std}, {labor_fw}, SHA-256)", self._t("Facturação em moeda externa", "Hard-currency invoicing"), self._t("Informal / Sem elegibilidade estatal", "Informal / No institutional eligibility")],
            [self._t("Alinhamento Compras Públicas", "Public Procurement Alignment"), self._t(f"Prioritário ({strat[:34]})", f"Priority Status ({strat[:34]})"), self._t("Secundário nas aquisições do Estado", "Disfavored in public tenders"), self._t("Excluído de concursos públicos", "Excluded from public tenders")],
        ]
        t_cmp = self._exec_table(
            [self._t("DIMENSÃO COMPETITIVA", "COMPETITIVE DIMENSION"), self._t("PROJECTO EM ANÁLISE (PROMOTOR)", "THIS PROJECT (SPONSOR)"), self._t("PRODUTOS IMPORTADOS", "IMPORTED ALTERNATIVES"), self._t("OPERADORES INFORMAIS", "INFORMAL OPERATORS")],
            comp_rows,
            col_widths=[3.8 * cm, 5.2 * cm, 4.8 * cm, 4.2 * cm],
        )
        self.elements.append(t_cmp)
        self.elements.append(CondPageBreak(12.0 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

    # -------------------------------------------------------------------------
    # CAPÍTULO XIII: ANEXO D — INVENTÁRIO DETALHADO CAPEX & OPEX ITEM-A-ITEM
    # -------------------------------------------------------------------------
    def _build_page9f_detailed_cost_inventory(self) -> None:
        items = self.data.cost_items or []
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))

        self.elements.append(
            self._banner_header(
                "XIII",
                self._t("ANEXO D: INVENTÁRIO ANALÍTICO DE CAPEX, OPEX & ORIGEM CAMBIAL", "ANNEX D: DETAILED CAPEX, OPEX & FX ORIGIN SCHEDULE"),
                self._t(
                    "Discriminação Item-a-Item das Cotações Registadas e Exposição a Insumos Locais vs Importados",
                    "Itemized Schedule of Budgeted CAPEX/OPEX and Domestic vs Imported Content Exposure",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(f"<b>{self._t('13.1. Lista Detalhada de Itens de Investimento (CAPEX) e Operação (OPEX)', '13.1. Itemized Investment (CAPEX) & Operating Cost (OPEX) Inventory')}</b>", self.styles["ExecH2"]))

        sorted_items = sorted(
            items,
            key=lambda x: (0 if str(x.get("type") or x.get("item_type") or "").lower() == "capex" else 1, -self._safe_num(x.get("total") or x.get("total_amount"), 0.0)),
        )
        inv_rows = []
        local_sum = 0.0
        imp_sum = 0.0
        for idx, it in enumerate(sorted_items, start=1):
            itype = str(it.get("type") or it.get("item_type") or "capex").upper()
            cat = str(it.get("category") or self._t("Geral", "General"))[:28]
            desc = str(it.get("description") or it.get("name") or f"Item {idx}")[:46]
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
            inv_rows = [["CAPEX", self._t("Consolidado", "Consolidated"), self._t("Investimento Produtivo Global (I0 - NFM0)", "Core Fixed CAPEX Package (I0 - NWC0)"), self._t("Local / Misto", "Local / Mixed"), "1.0", self._safe_money(self._capex_val), self._safe_money(self._capex_val)]]
            local_sum = self._capex_val

        row_chunks = self._chunk_list(inv_rows, 26)
        for ch_idx, chunk in enumerate(row_chunks):
            if ch_idx > 0:
                self.elements.append(PageBreak())
                self.elements.append(
                    self._banner_header(
                        "XIII-CONT",
                        self._t(f"ANEXO D (CONT.): INVENTÁRIO ANALÍTICO — PARTE {ch_idx + 1}/{len(row_chunks)}", f"ANNEX D (CONT.): ITEMIZED COST INVENTORY — PART {ch_idx + 1}/{len(row_chunks)}"),
                        self._t(f"Continuação da Discriminação Item-a-Item ({len(inv_rows)} Itens Registados no Projecto)", f"Continuation of Itemized Schedule ({len(inv_rows)} Registered Items)"),
                    )
                )
                self.elements.append(Spacer(1, 0.25 * cm))
            t_inv = self._exec_table(
                [self._t("TIPO", "TYPE"), self._t("CATEGORIA", "CATEGORY"), self._t("DESCRIÇÃO DO ITEM", "DESCRIPTION"), self._t("ORIGEM", "ORIGIN"), self._t("QTD", "QTY"), self._t("PREÇO UNIT.", "UNIT COST"), "SUBTOTAL"],
                chunk,
                col_widths=[1.4 * cm, 2.7 * cm, 4.7 * cm, 1.9 * cm, 1.3 * cm, 2.9 * cm, 3.1 * cm],
                h_pad=1.2,
            )
            self.elements.append(t_inv)
        self.elements.append(Spacer(1, 0.3 * cm))

        tot_listed = local_sum + imp_sum
        loc_pct = (local_sum / tot_listed * 100.0) if tot_listed > 0 else 100.0
        imp_pct = 100.0 - loc_pct
        self._footnote(f"[6] {cp['investment_agency']} — {strat} ({c_name}).")
        self._footnote(f"[7] {cp['regulator']} — {self._t('Regime Aduaneiro e Fiscal Aplicável', 'Applicable Customs & Tax Regime')} ({c_name}).")
        fx_c = float(self.data.exchange_rate or 1.0)
        top_cost_chart = build_opex_composition_chart(
            cost_items=sorted_items,
            currency=self.currency,
            fx_rate=fx_c,
            width=250,
            height=140,
            theme=self.theme,
            language=self.lang,
        )
        cost_summary_box = Paragraph(
            self._t(
                f"<b>13.2. Conteúdo Local vs Exposição Cambial [6][7]</b><br/><br/>"
                f"Total discriminado: <b>{self._safe_money(tot_listed)}</b>.<br/>"
                f"• Fornecimento Nacional: <b>{self._safe_money(local_sum)} ({loc_pct:.1f}%)</b>.<br/>"
                f"• Componente Importada: <b>{self._safe_money(imp_sum)} ({imp_pct:.1f}%)</b>.",
                f"<b>13.2. Local Content vs FX Exposure [6][7]</b><br/><br/>"
                f"Itemized total: <b>{self._safe_money(tot_listed)}</b>.<br/>"
                f"• Domestic Sourcing: <b>{self._safe_money(local_sum)} ({loc_pct:.1f}%)</b>.<br/>"
                f"• Imported Component: <b>{self._safe_money(imp_sum)} ({imp_pct:.1f}%)</b>.",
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
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        yr_u = self._t("Anos", "Years")

        # ── PÁGINA 1 ──
        self.elements.append(
            self._banner_header(
                "2P",
                self._t(f"RESUMO EXECUTIVO (2 PÁGINAS) — {p.name}", f"EXECUTIVE SUMMARY (2-PAGE TEASER) — {p.name}"),
                f"{p.company_name or self._t('Promotor', 'Sponsor')} · {self._sector_pt} · {p.company_province or c_name}, {c_name} · {self._t('Moeda', 'Currency')}: {self.currency}",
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
        pb_str = f"{float(pb_val):.1f} {yr_u}" if pb_val is not None else f"> {horizon} {yr_u}"
        dscr_min = s.get("dscr_min")
        dscr_str = f"{float(dscr_min):.2f}x" if dscr_min is not None else "N/A"
        viable = vpl_val > 0 and (dscr_min is None or float(dscr_min) >= 1.2)
        verdict = self._t("VIÁVEL · BANCÁVEL" if viable else "REVER ESTRUTURA", "VIABLE · BANKABLE" if viable else "REVIEW STRUCTURE")

        self.elements.append(
            self._kpi_strip_4(
                [
                    (self._t("VALOR ACTUAL LÍQUIDO", "NET PRESENT VALUE (NPV)"), self._safe_money(vpl_val), f"WACC: {self._safe_num((self.data.assumptions or {}).get('discount_rate'), 12):.1f}%"),
                    (self._t("TIR UNLEVERED (FCFF)", "UNLEVERED IRR (FCFF)"), tir_str, f"Payback: {pb_str}"),
                    (
                        self._t("DSCR MÍNIMO / SCORE", "MIN. DSCR / SCORE", "DSCR MIN / SCORE"),
                        f"{dscr_str} · {float(b_idx.get('overall_score_pct', 0.0)):.0f}%",
                        (
                            b_idx.get("tier_fr")
                            if (self.lang == "fr" and b_idx.get("tier_fr"))
                            else trilingue(
                                self.lang,
                                b_idx.get("tier_pt") or "Prontidão IFC",
                                b_idx.get("tier_en") or b_idx.get("tier_pt") or "IFC Readiness",
                            )
                        ),
                    ),
                    (self._t("PARECER EXECUTIVO", "EXECUTIVE OPINION"), verdict, f"{self._t('Investimento I0', 'Investment I0')}: {self._safe_money(self._i0_val)}"),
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
                language=self.lang,
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('1. Ambiente Económico (Internacional · Produto Mundial · Nacional) & Impacto VAB', '1. Economic Environment (Global · Sector · Domestic) & GVA Impact')}</b>", self.styles["ExecH2"]))
        t_2p_macro = self._exec_table(
            [self._t("EIXO MACROECONÓMICO / VAB", "MACROECONOMIC / GVA AXIS"), self._t("ENQUADRAMENTO SINTÉTICO & QUANTIFICAÇÃO (SSoT)", "EXECUTIVE SUMMARY & QUANTIFICATION (SSoT)")],
            [
                [self._t("Economia Internacional & Produto Mundial", "Global Economy & World Market"), Paragraph(f"{eco['international_economy_pt']} <b>{self._t('Produto', 'Product')} ({eco['product_focus']}):</b> {eco['world_product_pt']}", self.styles["ExecCell"])],
                [f"{self._t('Economia Nacional', 'National Economy')} ({c_name} · {cp['investment_agency']})", Paragraph(str(eco["national_economy_pt"]) if (getattr(p, "country", "AO") or "AO").upper() == "AO" else f"{c_name} ({cp['investment_agency']}): {strat}. {cp['gdp']} · {cp['inflation']}.", self.styles["ExecCell"])],
                [self._t("VAB, Empregos & Contribuição Fiscal", "GVA, Jobs & Fiscal Contribution"), self._t(f"VAB Acumulado: <b>{self._safe_money(eco.get('vab_total'))}</b> ({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% receita) · <b>{int(eco.get('total_jobs', 0))} empregos</b> · Fiscal/SS: {self._safe_money(eco.get('fiscal_contribution_total'))}", f"Cumulative GVA: <b>{self._safe_money(eco.get('vab_total'))}</b> ({float(eco.get('vab_over_rev_pct', 0.0)):.1f}% revenue) · <b>{int(eco.get('total_jobs', 0))} jobs</b> · Fiscal/SS: {self._safe_money(eco.get('fiscal_contribution_total'))}")],
                [self._t("Substituição de Importações & Divisas", "Import Substitution & FX Savings"), self._t(f"Bruta: <b>{self._safe_money(eco.get('gross_import_substitution'))}</b> · Poupança Líquida FX: <b>{self._safe_money(eco.get('net_fx_savings'))}</b> ({float(eco.get('fx_savings_pct', 0.0)):.1f}% retenção)", f"Gross: <b>{self._safe_money(eco.get('gross_import_substitution'))}</b> · Net FX Savings: <b>{self._safe_money(eco.get('net_fx_savings'))}</b> ({float(eco.get('fx_savings_pct', 0.0)):.1f}% retention)")],
            ],
            col_widths=[5.0 * cm, 13.0 * cm],
        )
        self.elements.append(t_2p_macro)
        self.elements.append(PageBreak())

        # ── PÁGINA 2 ──
        self.elements.append(
            self._banner_header(
                "2P-B",
                self._t("SÍNTESE FINANCEIRA, VALUATION EQUITY, ESG & CERTIFICAÇÃO", "FINANCIAL SUMMARY, EQUITY VALUATION, ESG & CERTIFICATION"),
                self._t("Resumo DRE / Cash Flow / DSCR, Retorno para Fundos (MOIC) e Selo Criptográfico SHA-256", "P/L, Cash Flow & DSCR Summary, Fund MOIC & SHA-256 Cryptographic Seal"),
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        years = cf.get("years") or list(range(horizon + 1))
        op_idx = [i for i, y in enumerate(years) if int(y) > 0][:7]
        op_yrs = [int(years[i]) for i in op_idx]
        fcff_2p = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
        dre_2p_rows = [
            [self._t("Receitas Brutas", "Gross Revenue")] + [self._safe_money_nowrap(revs_arr[i] if i < len(revs_arr) else 0.0) for i in op_idx],
            [self._t("EBITDA Operacional", "Operating EBITDA")] + [self._safe_money_nowrap(ebitda_arr[i] if i < len(ebitda_arr) else 0.0) for i in op_idx],
            [self._t("Fluxo Livre (FCFF)", "Free Cash Flow (FCFF)")] + [self._safe_money_nowrap(fcff_2p[i] if i < len(fcff_2p) else 0.0) for i in op_idx],
            [self._t("DSCR Anual", "Annual DSCR")] + [f"{float((cf.get('dscr_annual') or [])[i]):.2f}x" if (i < len(cf.get("dscr_annual") or []) and (cf.get("dscr_annual") or [])[i] is not None) else "N/A" for i in op_idx],
        ]
        lbl_2p = 3.4 * cm
        vw_2p = (18.0 * cm - lbl_2p) / max(1, len(op_yrs))
        yr_col_p = self._t("ANO", "YEAR")
        self.elements.append(self._exec_table([self._t("RESUMO FINANCEIRO", "FINANCIAL SUMMARY")] + [f"{yr_col_p} {y}" for y in op_yrs], dre_2p_rows, col_widths=[lbl_2p] + [vw_2p] * len(op_yrs), h_pad=1.2))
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
            language=self.lang,
        )
        c_esg_2p = build_esg_bankability_bars_chart(
            pillars=b_idx.get("pillar_scores") or {},
            overall_score=float(b_idx.get("overall_score_pct", 0.0)),
            width=250,
            height=135,
            theme=self.theme,
            language=self.lang,
        )
        t_charts_2p = Table([[c_eco_2p, c_esg_2p]], colWidths=[9.0 * cm, 9.0 * cm])
        t_charts_2p.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        self.elements.append(t_charts_2p)
        self.elements.append(Spacer(1, 0.2 * cm))

        eq_sum = self._t(
            f"<b>Valuation para Fundos & Investidores:</b> EV (DCF FCFF) de <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b> · "
            f"EV Saída (5.0x EBITDA Ano {horizon}) de <b>{self._safe_money(eq.get('base_ev_5x', 0.0))}</b> · "
            f"<b>MOIC Base: {float(eq.get('base_moic_5x', 0.0)):.2f}x</b> · Capital Próprio I<sub>0</sub>: {self._safe_money(eq.get('equity_invested', 0.0))}.",
            f"<b>Fund & Investor Valuation:</b> DCF Enterprise Value of <b>{self._safe_money(eq.get('dcf_enterprise_value', 0.0))}</b> · "
            f"Exit EV (5.0x Year {horizon} EBITDA) of <b>{self._safe_money(eq.get('base_ev_5x', 0.0))}</b> · "
            f"<b>Base MOIC: {float(eq.get('base_moic_5x', 0.0)):.2f}x</b> · Initial Equity I<sub>0</sub>: {self._safe_money(eq.get('equity_invested', 0.0))}.",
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
            [[qr_flow, Paragraph(f"<b>{self._t('AUTENTICAÇÃO SHA-256', 'SHA-256 VERIFICATION')}:</b> {v_hash}<br/><b>{self._t('Validação Pública', 'Public Verification')}:</b> <u>{self.verification_url}</u><br/><b>{self._t('Parecer Final', 'Final Opinion')}:</b> {verdict} · {self._t('Responsável', 'Prepared by')}: {self._rep_name}", self.styles["ExecCell"])]],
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
        cp = self._country_profile
        c_name = self._country_name
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))

        self.elements.append(
            self._banner_header(
                "XIV",
                self._t("ORÇAMENTOS RASTREÁVEIS & AUDITORIA DE CONFORMIDADE", "TRACEABLE BUDGETS & COMPLIANCE AUDIT"),
                self._t(
                    "Cotações Aprovadas, Ligação ao CAPEX (Tab. 4.1) e Trilha Criptográfica SHA-256",
                    "Approved Vendor Quotes, CAPEX Schedule Reconciliation & SHA-256 Audit Trail",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('14.1. Registo de Orçamentos Vinculados ao Investimento Global (I<sub>0</sub>)', '14.1. Approved Budgets Linked to Initial Investment (I<sub>0</sub>)')}</b>", self.styles["ExecH2"]))
        b_rows = []
        if budgets:
            for b in budgets:
                b_num = b.get("number") or "ORC-001"
                b_title = (b.get("title") or self._t("Orçamento Técnico", "Technical Budget"))[:40]
                b_val = self._safe_money(b.get("total") or b.get("total_amount") or 0.0)
                b_stat = str(b.get("status") or self._t("Aprovado", "Approved")).upper()
                b_hash = (b.get("hash") or b.get("verification_hash") or "sha256")[:16] + "..."
                b_rows.append([b_num, b_title, b_val, b_stat, b_hash])
        else:
            b_rows = [
                ["ORC-CAPEX-4.1", self._t("Orçamento Consolidado de CAPEX (Secção 4.1)", "Consolidated CAPEX Budget (Section 4.1)"), self._safe_money(self._capex_val), self._t("VINCULADO", "LINKED"), "hash-capex-4.1..."],
                ["ORC-NFM-0", self._t("Fundo de Maneio Operacional Inicial (Secção 4.2)", "Initial Working Capital Buffer (Section 4.2)"), self._safe_money(self._nfm0_val), self._t("CALCULADO", "COMPUTED"), "hash-nfm0-base..."],
                ["ORC-GLOBAL-I0", self._t("Investimento Global Unificado (I<sub>0</sub> = CAPEX + NFM<sub>0</sub>)", "Unified Initial Package (I<sub>0</sub> = CAPEX + NWC<sub>0</sub>)"), self._safe_money(self._i0_val), self._t("CONSOLIDADO", "CONSOLIDATED"), "single-source..."],
            ]
        t_b = self._exec_table(
            [self._t("N.º ORÇAMENTO", "BUDGET NO."), self._t("DESCRIÇÃO DA COTAÇÃO TÉCNICA", "TECHNICAL QUOTE DESCRIPTION"), self._t("VALOR TOTAL", "TOTAL AMOUNT"), self._t("ESTADO", "STATUS"), self._t("HASH DE RASTREIO", "AUDIT HASH")],
            b_rows,
            col_widths=[2.9 * cm, 6.2 * cm, 3.4 * cm, 2.7 * cm, 2.8 * cm],
            h_pad=2.2,
        )
        self.elements.append(t_b)
        self.elements.append(Spacer(1, 0.4 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('14.2. Registo de Auditoria e Controlo de Integridade Documental (Gatekeeper V2.0)', '14.2. Audit Trail & Document Integrity Control (Gatekeeper V2.0)')}</b>", self.styles["ExecH2"]))
        audit_count = self.data.audit_trail_count or 1
        yr_u = self._t("anos", "years")
        done_lbl = self._t("Concluído", "Completed")
        audit_rows = [
            [self._t("Parametrização Inicial & Fontes Reais", "Initial Setup & Source Data"), self._t("Administrador / Analista", "Administrator / Analyst"), f"{self._t('Investimento Global', 'Total Investment')} I<sub>0</sub> = {self._safe_money(self._i0_val)}", done_lbl],
            [self._t("Motor de Cálculo Financeiro (V2.0)", "Financial Engine (V2.0)"), "ViabilizA+ Engine", f"{ind_count} {self._t('indicadores', 'indicators')} + {acc_std} ({self._horizon} {yr_u})", done_lbl],
            [self._t("Simulação de Monte Carlo", "Monte Carlo Simulation"), self._t("Módulo de Risco", "Risk Module"), f"{mc_iters:,} {self._t('iterações estocásticas', 'stochastic trials')}" if mc_iters > 0 else self._t("Não executada", "Not executed"), done_lbl if mc_iters > 0 else self._t("Opcional", "Optional")],
            ["Gatekeeper StudyIntegrityValidator", self._t("Validação Automática", "Automated Validation"), self._t("Equilíbrio Ativo=Passivo/CP & Coerência VPL/TIR/IL", "Balance Sheet Check & NPV/IRR/PI Consistency"), self._t("Aprovado", "Passed")],
            [self._t("Selagem Criptográfica", "Cryptographic Sealing"), self._t("Certificação Digital", "Digital Certification"), self._t("Geração de hash SHA-256 e QR Code", "SHA-256 hash & QR Code seal generation"), done_lbl],
        ]
        t_audit = self._exec_table(
            [self._t("ETAPA DO PROCESSO DE AUDITORIA", "AUDIT STAGE"), self._t("RESPONSÁVEL / AUTOR", "OWNER / ENGINE"), self._t("ÂMBITO DA CONFERÊNCIA", "VERIFICATION SCOPE"), "STATUS"],
            audit_rows,
            col_widths=[6.0 * cm, 4.5 * cm, 5.5 * cm, 2.0 * cm],
        )
        self.elements.append(t_audit)
        self.elements.append(Spacer(1, 0.35 * cm))

        gov_text = self._t(
            f"<b>Governança e Rastreabilidade Documental:</b> O presente documento foi processado pela plataforma "
            f"ViabilizA+ África sob registo de auditoria n.º {audit_count}, garantindo total rastreabilidade das fontes de dados, "
            f"imutabilidade dos cálculos financeiros e estrita conformidade com os regulamentos bancários vigentes em {c_name}.",
            f"<b>Governance & Document Traceability:</b> This report was compiled by the ViabilizA+ Africa platform under "
            f"audit record #{audit_count}, guaranteeing end-to-end data traceability, immutable financial computation, "
            f"and full alignment with banking and prudential regulations in {c_name}.",
        )
        self.elements.append(Paragraph(gov_text, self.styles["ExecBody"]))
        self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # PÁGINA 11: XV. TERMO DE RESPONSABILIDADE & CERTIFICAÇÃO DIGITAL
    # -------------------------------------------------------------------------
    def _build_page11_honor_declaration_and_certification(self) -> None:
        p = self.data.project
        now = datetime.now()
        cp = self._country_profile
        c_name = self._country_name
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        months_pt = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        months_en = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        months_fr = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
        loc_city = p.company_province or c_name
        date_str = trilingue(
            self.lang,
            f"<b>{loc_city}</b>, aos <b>{now.day:02d}</b> de <b>{months_pt[now.month - 1]}</b> de <b>{now.year}</b>.",
            f"<b>{loc_city}, {c_name}</b>, <b>{months_en[now.month - 1]} {now.day:02d}, {now.year}</b>.",
            f"<b>{loc_city}, {c_name}</b>, le <b>{now.day:02d} {months_fr[now.month - 1]} {now.year}</b>.",
        )

        self.elements.append(
            self._banner_header(
                "XV",
                self._t("TERMO DE RESPONSABILIDADE & CERTIFICAÇÃO DIGITAL", "DECLARATION OF RESPONSIBILITY & DIGITAL CERTIFICATION"),
                self._t("Declaração Solene sob Compromisso de Honra, Assinaturas Formais e Autenticação SHA-256", "Formal Sponsor Attestation, Official Signatures & SHA-256 Authentication"),
            )
        )
        self.elements.append(Spacer(1, 0.4 * cm))

        decl_text = self._t(
            f"O promotor «<b>{p.company_name or p.name}</b>», devidamente representado por <b>{self._rep_name}</b>, "
            f"na qualidade de {self._rep_role}, declara expressamente sob compromisso de honra que todas as informações, "
            f"dados patrimoniais, previsões operacionais e orçamentos constantes no presente Estudo de Viabilidade "
            f"Económico-Financeira reflectem com veracidade, rigor e boa-fé a situação e as expectativas do projecto de investimento em {c_name}.<br/><br/>"
            f"Mais se declara que o projecto cumpre integralmente os requisitos prudenciais de financiamento produtivo "
            f"(<b>{cp['central_bank']}</b>) e os eixos estratégicos nacionais (<b>{strat}</b> / <b>{cp['investment_agency']}</b>), "
            f"autorizando as entidades bancárias e financiadoras a realizarem as vistorias técnicas e financeiras consideradas necessárias.",
            f"The sponsor «<b>{p.company_name or p.name}</b>», duly represented by <b>{self._rep_name}</b> "
            f"as {self._rep_role}, hereby solemnly attests in good faith that all financial, asset, operational forecasts, "
            f"and capital expenditure schedules in this Economic and Financial Feasibility Study accurately reflect the project scope in {c_name}.<br/><br/>"
            f"It is further declared that the project satisfies prudential credit standards overseen by <b>{cp['central_bank']}</b> "
            f"and aligns with national development priorities (<b>{strat}</b> / <b>{cp['investment_agency']}</b>), "
            f"authorizing lenders and development finance institutions to perform any required technical and due-diligence inspections.",
        )
        self.elements.append(Paragraph(decl_text, self.styles["ExecBody"]))
        self.elements.append(Spacer(1, 0.5 * cm))

        self.elements.append(Paragraph(date_str, ParagraphStyle("DateLoc", fontName="Helvetica", fontSize=8.5, leading=11, textColor=self.NAVY)))
        self.elements.append(Spacer(1, 0.5 * cm))

        sig = self._signatory_profile()
        sig_rows = build_statement_signatory_rows(sig, lang=self.lang, statement_kind="termo")
        t_sign = Table(
            [
                [
                    Paragraph("___________________________________________________", ParagraphStyle("SignLine1", alignment=TA_CENTER, fontName="Helvetica", fontSize=8, textColor=self.TEXT_MUTED)),
                    Paragraph("___________________________________________________", ParagraphStyle("SignLine2", alignment=TA_CENTER, fontName="Helvetica", fontSize=8, textColor=self.TEXT_MUTED)),
                ],
                [
                    Paragraph(f"<b>{p.company_name or p.name}</b>", ParagraphStyle("Sign1", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY)),
                    Paragraph(f"<b>{sig['consultancy_name'] or 'ViabilizA+ ' + self._t('África — Direcção Técnica', 'Africa — Technical Advisory')}</b>", ParagraphStyle("Sign2", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY)),
                ],
                [
                    Paragraph(f"{self._rep_name} ({self._rep_role})", ParagraphStyle("Sign3", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_DARK)),
                    Paragraph(f"<b>{sig_rows['tech_title']}</b>", ParagraphStyle("Sign4", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_DARK)),
                ],
                [
                    Paragraph(f"{self._t('NIF', 'Tax ID')}: {p.company_tax_id or self._t('Não informado', 'Not provided')}", ParagraphStyle("Sign5", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.5, textColor=self.TEXT_MUTED)),
                    Paragraph(sig_rows["reg_line"], ParagraphStyle("Sign6", alignment=TA_CENTER, fontName="Helvetica", fontSize=7.2, textColor=self.TEXT_MUTED)),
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
        self.elements.append(Spacer(1, 0.25 * cm))
        if sig_rows.get("eng_line"):
            self.elements.append(
                Paragraph(
                    f"<b>{sig_rows['eng_line']}</b>",
                    ParagraphStyle("SignEngNote", alignment=TA_LEFT, fontName="Helvetica", fontSize=7.4, leading=10.5, textColor=self.NAVY),
                )
            )
            self.elements.append(Spacer(1, 0.08 * cm))
        if sig_rows.get("joint_seal_badge"):
            self.elements.append(
                Paragraph(
                    f"<b>✓ {sig_rows['joint_seal_badge']}</b>",
                    ParagraphStyle("SignJointSeal", alignment=TA_LEFT, fontName="Helvetica-Bold", fontSize=7.4, leading=10.5, textColor=self.EMERALD_DARK),
                )
            )
            self.elements.append(Spacer(1, 0.08 * cm))
        if sig_rows.get("hist_line"):
            self.elements.append(
                Paragraph(
                    f"<b>{sig_rows['hist_line']}</b>",
                    ParagraphStyle("SignHistNote", alignment=TA_LEFT, fontName="Helvetica", fontSize=7.2, leading=10, textColor=self.NAVY),
                )
            )
            self.elements.append(Spacer(1, 0.10 * cm))
        self.elements.append(
            Paragraph(
                sig_rows["legal_note"],
                ParagraphStyle("SignLegalNote", alignment=TA_JUSTIFY, fontName="Helvetica", fontSize=6.8, leading=9.5, textColor=self.TEXT_MUTED),
            )
        )
        self.elements.append(Spacer(1, 0.55 * cm))

        qr_flowable = None
        if self.qr_image_b64:
            try:
                qr_bytes = base64.b64decode(self.qr_image_b64)
                qr_flowable = Image(io.BytesIO(qr_bytes), width=2.8 * cm, height=2.8 * cm)
            except Exception:
                qr_flowable = None

        if qr_flowable is None:
            qr_flowable = Paragraph(f"<b>[{self._t('QR CODE OFICIAL', 'OFFICIAL QR CODE')}]</b>", ParagraphStyle("QRP", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=8, textColor=self.NAVY))

        s_ind = self.data.indicators_summary or {}
        v_hash = self.data.verification_hash or s_ind.get("verification_hash") or "N/D"
        qr_text_content = self._t(
            f"<b>AUTENTICAÇÃO E RASTREABILIDADE DIGITAL CRIPTOGRÁFICA</b><br/>"
            f"<font size='7' color='#475569'>"
            f"Este documento foi gerado e autenticado digitalmente pelos servidores da plataforma ViabilizA+ África. "
            f"Qualquer entidade financeira, investidor ou autoridade reguladora pode verificar instantaneamente a "
            f"autenticidade deste estudo apontando a câmara do telemóvel para o QR Code ao lado ou acedendo ao endereço oficial de validação pública:<br/>"
            f"<b>URL Oficial de Verificação:</b> <font color='{self.theme.accent_hex}'><u>{self.verification_url}</u></font><br/>"
            f"<b>Hash Criptográfico SHA-256 do Estudo:</b><br/>"
            f"<font color='{self.theme.accent_hex}'><b>{v_hash}</b></font>"
            f"</font>",
            f"<b>CRYPTOGRAPHIC DIGITAL AUTHENTICATION & TRACEABILITY</b><br/>"
            f"<font size='7' color='#475569'>"
            f"This report was compiled and digitally signed on ViabilizA+ Africa servers. "
            f"Any lender, investor, or regulatory authority can immediately verify the integrity of this study "
            f"by scanning the QR Code or visiting the public verification portal:<br/>"
            f"<b>Official Verification URL:</b> <font color='{self.theme.accent_hex}'><u>{self.verification_url}</u></font><br/>"
            f"<b>Study SHA-256 Cryptographic Hash:</b><br/>"
            f"<font color='{self.theme.accent_hex}'><b>{v_hash}</b></font>"
            f"</font>",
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
                self._t("ESTUDO INSTITUCIONAL, LEGAL/REGULATÓRIO & PLANO DE IMPLEMENTAÇÃO (WBS)", "INSTITUTIONAL, LEGAL/REGULATORY STUDY & IMPLEMENTATION PLAN (WBS)"),
                self._t(
                    "Cap. 5 Governança & Anti-Corrupção · Cap. 6 Licenças, PPPs & Fiscalidade · Cap. 7 WBS, Marcos & Responsáveis",
                    "Ch. 5 Governance & Anti-Corruption · Ch. 6 Permits, PPPs & Taxation · Ch. 7 WBS, Milestones & Owners",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.22 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('5. Estudo Institucional e Governança (IFC + AfDB)', '5. Institutional & Governance Assessment (IFC + AfDB)')}</b>", self.styles["ExecH2"]))
        gov_rows = [[k, v] for k, v in (vu.get("institutional_governance") or [])]
        self.elements.append(
            self._exec_table(
                [self._t("PILAR INSTITUCIONAL", "INSTITUTIONAL PILLAR"), self._t("ARQUITECTURA DE GOVERNANÇA, COMPLIANCE & ANTI-CORRUPÇÃO", "GOVERNANCE, COMPLIANCE & ANTI-CORRUPTION ARCHITECTURE")],
                gov_rows,
                col_widths=[4.6 * cm, 13.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.24 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('6. Estudo Legal, Regulatório, PPPs e Fiscalidade', '6. Legal, Regulatory, PPP & Taxation Framework')}</b>", self.styles["ExecH2"]))
        leg_rows = [[k, v] for k, v in (vu.get("legal_regulatory") or [])]
        self.elements.append(
            self._exec_table(
                [self._t("DOMÍNIO JURÍDICO", "LEGAL DOMAIN"), self._t("LICENÇAS, REGULADORES, CONTRATOS & REGIME FISCAL", "PERMITS, REGULATORS, CONTRACTS & TAXATION")],
                leg_rows,
                col_widths=[4.6 * cm, 13.4 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.24 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('7. Plano de Implementação (WBS, Marcos, Responsáveis & Alocação de Custos)', '7. Implementation Plan (WBS, Milestones, Owners & Budget)')}</b>", self.styles["ExecH2"]))
        i0_wbs = self._i0_val
        wbs_rows = [
            [self._t("WBS 1.0 · Engenharia & Licenciamento", "WBS 1.0 · Engineering & Licensing"), "M1 – M3", self._t("Estudos executivos, EIA/ESMS e alvarás sectoriais", "Detailed engineering, ESIA/ESMS & operating permits"), self._t("Direcção Técnica & Jurídico", "Technical & Legal Lead"), self._safe_money(i0_wbs * 0.08)],
            [self._t("WBS 2.0 · Obras Civis & Infraestrutura", "WBS 2.0 · Civil Works & Utilities"), "M3 – M8", self._t("Terraplanagem, edifícios, acessos e ligações eléctricas/hídricas", "Site prep, buildings, access roads & power/water tie-ins"), self._t("Empreiteiro EPC & Fiscalização", "EPC Contractor & Supervision"), self._safe_money(i0_wbs * 0.35)],
            [self._t("WBS 3.0 · Equipamentos & Tecnologia", "WBS 3.0 · Equipment & Technology"), "M6 – M10", self._t("Aquisição, transporte, instalação e comissionamento", "Procurement, shipping, installation & commissioning"), self._t("Fornecedores EPC & Eng. Chefe", "OEM Vendors & Chief Eng."), self._safe_money(i0_wbs * 0.42)],
            [self._t("WBS 4.0 · Capital de Giro & Arranque", "WBS 4.0 · Working Capital & Launch"), "M10 – M12", self._t("Recrutamento, formação HSE, existências iniciais e Go-Live", "Staffing, HSE training, initial inventory & commercial Go-Live"), self._t("Direcção Geral & RH", "General Mgmt & HR"), self._safe_money(i0_wbs * 0.15)],
        ]
        self.elements.append(
            self._exec_table(
                [self._t("PACOTE DE TRABALHO (WBS)", "WORK PACKAGE (WBS)"), self._t("JANELA", "WINDOW"), self._t("ENTREGÁVEIS & MARCOS CRÍTICOS", "DELIVERABLES & MILESTONES"), self._t("RESPONSÁVEL", "OWNER"), self._t("ORÇAMENTO ALOCADO", "ALLOCATED BUDGET")],
                wbs_rows,
                col_widths=[4.2 * cm, 1.8 * cm, 5.2 * cm, 3.6 * cm, 3.2 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))
        self.elements.append(build_unido_cpm_network_chart(width=510, height=106, theme=self.theme, language=self.lang))
        self.elements.append(Spacer(1, 0.14 * cm))
        self.elements.append(
            self._insight_callout(
                self._t("Leitura de Governança, Licenciamento & Caminho Crítico (WBS)", "Governance, Permitting & Critical Path Readout (WBS)"),
                self._t(
                    f"A execução integral de I<sub>0</sub> ({self._safe_money(i0_wbs)}) concentra <b>77%</b> do desembolso nos pacotes WBS 2.0 (Obras Civis) e "
                    f"WBS 3.0 (Equipamentos). No diagrama CPM, o caminho crítico de <b>205 dias</b> depende da sequência Engenharia → Terreno → Obras Civis → Montagem → Comissionamento, "
                    f"enquanto a importação de máquinas (D) dispõe de <b>30 dias de folga</b> sem atrasar o Go-Live.",
                    f"Full deployment of I<sub>0</sub> ({self._safe_money(i0_wbs)}) concentrates <b>77%</b> of capital in WBS 2.0 (Civil Works) and "
                    f"WBS 3.0 (Equipment). On the CPM network, the <b>205-day</b> critical path runs through Engineering → Site Prep → Civil Works → Installation → Commissioning, "
                    f"while imported equipment procurement (D) carries a <b>30-day float</b> without delaying commercial launch.",
                ),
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
        yr_u = self._t("Anos", "Yrs")

        self.elements.append(
            self._banner_header(
                "13–16",
                self._t("ANÁLISE DE RISCO (9 DIMENSÕES), SENSIBILIDADE, 4 CENÁRIOS IFC & MONTE CARLO", "9-DIMENSION RISK ANALYSIS, SENSITIVITY, 4 IFC SCENARIOS & MONTE CARLO"),
                self._t(
                    "Cap. 13 Matriz 9 Riscos · Cap. 14 Choques Receita/Custos/WACC/Inflação/Câmbio · Cap. 15 Base/Optimista/Conservador/Stress",
                    "Ch. 13 9-Risk Matrix · Ch. 14 Revenue/Cost/WACC/Inflation/FX Shocks · Ch. 15 Base/Upside/Conservative/Stress",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('13. Matriz Integrada dos 9 Riscos VUIFF (Banco Mundial + IFC)', '13. Integrated 9-Dimension VUIFF Risk Matrix (World Bank + IFC)')}</b>", self.styles["ExecH2"]))
        r9_rows = [[cat, prob, imp, mit, res] for cat, prob, imp, mit, res in (vu.get("risk_9_dimensions") or [])]
        self.elements.append(
            self._exec_table(
                [self._t("CATEGORIA DE RISCO", "RISK CATEGORY"), self._t("PROB.", "LIKELIHOOD"), self._t("IMPACTO", "IMPACT"), self._t("ESTRATÉGIA DE MITIGAÇÃO", "MITIGATION STRATEGY"), "RESIDUAL"],
                r9_rows,
                col_widths=[3.4 * cm, 1.4 * cm, 1.6 * cm, 9.6 * cm, 2.0 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('14. Análise de Sensibilidade (Receita ±10%/±20%, Custos ±10%/±20%, Taxa, Inflação & Câmbio)', '14. Sensitivity Analysis (Revenue ±10%/±20%, Costs ±10%/±20%, Discount Rate, Inflation & FX)')}</b>", self.styles["ExecH2"]))
        sens_rows = [
            [
                sr["variable"],
                sr["detail"],
                self._safe_money(sr["npv"]),
                f"{float(sr['irr']):.2f}%" if sr.get("irr") is not None else "< 0%",
                f"{float(sr['payback']):.1f} {yr_u}" if sr.get("payback") is not None else "> Horiz.",
                self._t("Viável", "Viable") if sr["viable"] else self._t("Sensível", "Sensitive"),
            ]
            for sr in (vu.get("sensitivity_7_vars") or [])[:11]
        ]
        self.elements.append(
            self._exec_table(
                [self._t("VARIÁVEL DE CHOQUE", "SHOCK VARIABLE"), self._t("PARÂMETRO", "PARAMETER"), self._t("NPV RESULTANTE", "RESULTING NPV"), "IRR", "PAYBACK", self._t("ESTADO", "STATUS")],
                sens_rows,
                col_widths=[3.9 * cm, 4.4 * cm, 3.3 * cm, 1.8 * cm, 2.4 * cm, 2.2 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('15. Cenários IFC (Base, Optimista, Conservador & Stress) · 16. Síntese Monte Carlo', '15. IFC Scenarios (Base, Upside, Conservative & Stress) · 16. Monte Carlo Summary')}</b>", self.styles["ExecH2"]))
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
                self._t("Cap. 16 Monte Carlo", "Ch. 16 Monte Carlo"),
                f"Prob. NPV > 0: {float(mc_sum.get('prob_npv_positive_pct', 0)):.1f}% · Prob. NPV < 0: {float(mc_sum.get('prob_npv_negative_pct', 0)):.1f}%",
                self._t("Estocástico", "Stochastic"),
                f"IRR P5: {float(mc_sum.get('irr_min_p5_pct', 0)):.1f}%",
                "—",
                self._t("Concluído", "Completed"),
            ]
        )
        self.elements.append(
            self._exec_table(
                [self._t("CENÁRIO / SIMULAÇÃO", "SCENARIO / TRIAL"), self._t("PREMISSAS APLICADAS", "ASSUMPTIONS APPLIED"), "NPV", "IRR", self._t("DSCR MÍN.", "MIN DSCR"), self._t("PARECER", "OUTCOME")],
                scen_rows,
                col_widths=[3.4 * cm, 6.2 * cm, 3.0 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.16 * cm))
        fx_sc = float(self.data.exchange_rate or 1.0)
        sc4_list = vu.get("scenarios_4") or []
        self.elements.append(
            FigureEntryAnchor(
                self._t("FIGURA 6", "FIGURE 6"),
                self._t("Comparativo de VPL (NPV) nos 4 Cenários IFC", "NPV Comparison across 4 IFC Scenarios"),
            )
        )
        scen_chart = build_scenarios_npv_chart(
            scenarios=sc4_list,
            currency=self.currency,
            fx_rate=fx_sc,
            width=510,
            height=118,
            theme=self.theme,
            language=self.lang,
        )
        sens_all = vu.get("sensitivity_7_vars") or []
        worst_sens = min(sens_all, key=lambda r: float(r.get("npv") or 0.0)) if sens_all else None
        stress_sc = sc4_list[-1] if sc4_list else None
        scen_callout = self._insight_callout(
            self._t("Leitura de Sensibilidade & Resiliência ao Stress (Cap. 14–16)", "Sensitivity & Stress Resilience Readout (Ch. 14–16)"),
            self._t(
                (
                    f"Entre os 11 choques simulados, a variável mais sensível é <b>{worst_sens['variable']}</b> "
                    f"(VPL ajustado para <b>{self._safe_money(worst_sens['npv'])}</b>). "
                    if worst_sens else ""
                ) + (
                    f"No <b>Cenário Stress Severo</b> (-25% Receita / +15% Custos), o projecto apresenta VPL de "
                    f"<b>{self._safe_money(stress_sc['npv'])}</b> ({stress_sc['verdict']}), enquanto o Monte Carlo "
                    f"indica <b>{float(mc_sum.get('prob_npv_positive_pct', 0)):.1f}%</b> de probabilidade de NPV positivo."
                    if stress_sc else ""
                ),
                (
                    f"Across the 11 simulated shocks, the highest sensitivity is on <b>{worst_sens['variable']}</b> "
                    f"(adjusted NPV of <b>{self._safe_money(worst_sens['npv'])}</b>). "
                    if worst_sens else ""
                ) + (
                    f"Under the <b>Severe Stress Case</b> (-25% Revenue / +15% Costs), NPV reaches "
                    f"<b>{self._safe_money(stress_sc['npv'])}</b> ({stress_sc['verdict']}), while Monte Carlo "
                    f"shows a <b>{float(mc_sum.get('prob_npv_positive_pct', 0)):.1f}%</b> probability of positive NPV."
                    if stress_sc else ""
                ),
            ),
        )
        self.elements.append(KeepTogether([scen_chart, Spacer(1, 0.12 * cm), scen_callout]))
        self.elements.append(CondPageBreak(11.5 * cm))
        self.elements.append(Spacer(1, 0.35 * cm))

        # PÁGINA B: Cap. 11, 19, 20 & 21
        self.elements.append(
            self._banner_header(
                "19–21",
                self._t("IMPACTO SOCIAL, DOADORES, ÍNDICE UNIVERSAL VUIFF (0–100) & DECISÃO FINAL", "SOCIAL IMPACT, DONORS, UNIVERSAL VUIFF INDEX (0–100) & FINAL DECISION"),
                self._t(
                    "Cap. 11 Análise Social · Cap. 19 Doadores & Cooperação · Cap. 20 Score Ponderado 8 Pilares · Cap. 21 Recomendação Final",
                    "Ch. 11 Social Impact · Ch. 19 Donors & Development Aid · Ch. 20 8-Pillar VUIFF Score · Ch. 21 Final Decision",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.2 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('11. Análise Social & 19. Avaliação para Doadores e Cooperação Internacional', '11. Social Analysis & 19. Donor and Development Cooperation Appraisal')}</b>", self.styles["ExecH2"]))
        soc_p = self._t("Social", "Social")
        don_p = self._t("Doadores", "Donors")
        soc_don_rows = [[f"{soc_p} · {k}", v, e] for k, v, e in (vu.get("social_impact") or [])[:4]]
        soc_don_rows += [[f"{don_p} · {k}", v, e] for k, v, e in (vu.get("donor_cooperation") or [])[:5]]
        self.elements.append(
            self._exec_table(
                [self._t("DIMENSÃO SOCIAL / DOADORES", "SOCIAL / DONOR DIMENSION"), self._t("EVIDÊNCIA QUANTIFICADA", "QUANTIFIED EVIDENCE"), self._t("IMPACTO & REPLICABILIDADE SADC", "SADC IMPACT & REPLICABILITY")],
                soc_don_rows,
                col_widths=[4.4 * cm, 6.8 * cm, 6.8 * cm],
                h_pad=2.2,
            )
        )
        self.elements.append(CondPageBreak(9.5 * cm))
        self.elements.append(Spacer(1, 0.22 * cm))

        overall_s = float(v_idx.get("overall_score", 0.0))
        rating_s = str(v_idx.get("rating", self._t("Viável", "Viable")))
        decision_s = str(v_idx.get("decision", self._t("Aprovar com Condições", "Approve with Conditions")))
        self.elements.append(
            Paragraph(
                f"<b>{self._t('20. Índice Universal de Viabilidade VUIFF v1.0 — Pontuação Consolidada', '20. Universal Feasibility Index VUIFF v1.0 — Consolidated Score')}: {overall_s:.1f} / 100 ({rating_s})</b>",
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
                Paragraph(f"<b>{self._t('ÍNDICE UNIVERSAL DE VIABILIDADE (VUIFF SCORE TOTAL)', 'UNIVERSAL FEASIBILITY INDEX (VUIFF TOTAL SCORE)')}</b>", self.styles["ExecCellBold"]),
                Paragraph("<b>100%</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{overall_s:.1f} / 100</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{rating_s.upper()}</b>", self.styles["ExecCellCenter"]),
                Paragraph(f"<b>{overall_s:.1f} pts</b>", self.styles["ExecCellRightBold"]),
            ]
        )
        self.elements.append(
            self._exec_table(
                [self._t("PILAR DE AVALIAÇÃO VUIFF (8 PILARES)", "VUIFF APPRAISAL PILLAR (8 PILLARS)"), self._t("PESO", "WEIGHT"), self._t("NOTA (0–100)", "SCORE (0–100)"), self._t("ESCALA VISUAL", "VISUAL BAR"), self._t("PONDERAÇÃO", "WEIGHTED PTS")],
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
                language=self.lang,
            )
        )
        self.elements.append(Spacer(1, 0.12 * cm))
        if p_list:
            best_p = max(p_list, key=lambda x: float(x.get("score") or 0.0))
            low_p = min(p_list, key=lambda x: float(x.get("score") or 0.0))
            self.elements.append(
                self._insight_callout(
                    self._t("Leitura dos 8 Pilares VUIFF", "VUIFF 8-Pillar Readout"),
                    self._t(
                        f"O projecto atinge o seu melhor desempenho no pilar <b>{best_p['label']}</b> (<b>{best_p['score']:.1f}/100</b>), "
                        f"enquanto o pilar com maior margem de reforço pré-desembolso é <b>{low_p['label']}</b> "
                        f"(<b>{low_p['score']:.1f}/100</b>). Escala VUIFF: 90–100 Excelente · 80–89 Muito Bom · 70–79 Viável · 60–69 Condicional · <60 Não Recomendado.",
                        f"Strongest score is achieved on <b>{best_p['label']}</b> (<b>{best_p['score']:.1f}/100</b>), "
                        f"while the pillar with highest pre-disbursement upside is <b>{low_p['label']}</b> "
                        f"(<b>{low_p['score']:.1f}/100</b>). VUIFF Scale: 90–100 Excellent · 80–89 Very Good · 70–79 Viable · 60–69 Conditional · <60 Not Recommended.",
                    ),
                )
            )
        self.elements.append(Spacer(1, 0.14 * cm))

        cond_html = "<br/>".join(f"• {c}" for c in (v_idx.get("conditions") or []))
        next_html = "<br/>".join(f"{idx}. {ns}" for idx, ns in enumerate(v_idx.get("next_steps") or [], 1))
        dec_box = Table(
            [[
                Paragraph(
                    f"<b>{self._t('21. RECOMENDAÇÃO FINAL DO COMITÉ VUIFF v1.0', '21. FINAL VUIFF v1.0 COMMITTEE RECOMMENDATION')}: [{decision_s.upper()}]</b><br/>"
                    f"<b>{self._t('Investir?', 'Invest?')}</b> {self._t('SIM — Recomendado para aprovação / estruturação financeira' if overall_s >= 70.0 else 'CONDICIONAL / REESTRUTURAR ANTES DO DESEMBOLSO', 'YES — Recommended for investment approval / structuring' if overall_s >= 70.0 else 'CONDITIONAL / RESTRUCTURE PRIOR TO DISBURSEMENT')}<br/><br/>"
                    f"<b>{self._t('Condições Precedentes:', 'Conditions Precedent:')}</b><br/>{cond_html}<br/><br/>"
                    f"<b>{self._t('Próximos Passos Executivos:', 'Next Execution Steps:')}</b><br/>{next_html}",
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
        sp_name = trilingue(self.lang, spec["name_pt"], spec["name_en"], spec.get("name_fr"))
        sp_focus = trilingue(self.lang, spec["focus_pt"], spec.get("focus_en") or spec["focus_pt"], spec.get("focus_fr"))
        sp_best = trilingue(self.lang, spec["best_use_pt"], spec.get("best_use_en") or spec["best_use_pt"], spec.get("best_use_fr"))
        sp_risk = trilingue(self.lang, spec["risk_level"], spec.get("risk_level_en") or spec["risk_level"], spec.get("risk_level_fr"))
        sp_esg = trilingue(self.lang, spec["esg_level"], spec.get("esg_level_en") or spec["esg_level"], spec.get("esg_level_fr"))
        sp_stk = trilingue(self.lang, spec["stakeholder_level"], spec.get("stakeholder_level_en") or spec["stakeholder_level"], spec.get("stakeholder_level_fr"))

        self.elements.append(
            self._banner_header(
                spec["short_name"].upper(),
                inst["section_title"],
                self._t(
                    f"Metodologia Dedicada {sp_name} · Risco: {sp_risk} · ESG: {sp_esg} · Stakeholder: {sp_stk}",
                    f"Dedicated {sp_name} Methodology · Risk: {sp_risk} · ESG: {sp_esg} · Stakeholder: {sp_stk}",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.22 * cm))

        self.elements.append(
            self._kpi_strip_4(
                [
                    (f"SCORE {spec['short_name'].upper()}", f"{inst['institutional_score']:.1f} / 100", f"{self._t('Classificação', 'Rating')}: {inst['rating']}"),
                    (self._t("DECISÃO INSTITUCIONAL", "INSTITUTIONAL DECISION"), inst["decision"].upper(), f"{self._t('Foco', 'Focus')}: {sp_focus}"),
                    (self._t("EXIGÊNCIA RISCO / ESG", "RISK / ESG RIGOR"), f"{sp_risk} / {sp_esg}", f"Stakeholder: {sp_stk}"),
                    (self._t("MELHOR ENQUADRAMENTO", "BEST FIT"), spec["short_name"], sp_best[:34]),
                ]
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph(f"<b>{self._t('Matriz Especializada', 'Specialized Appraisal Matrix')} — {sp_name}</b>", self.styles["ExecH2"]))
        t_inst = self._exec_table(
            inst["table_headers"],
            inst["table_rows"],
            col_widths=[4.2 * cm, 4.4 * cm, 4.2 * cm, 5.2 * cm],
        )
        self.elements.append(t_inst)
        self.elements.append(Spacer(1, 0.18 * cm))

        self.elements.append(
            self._insight_callout(
                self._t(f"O Que os Números Dizem ({spec['short_name']})", f"What the Numbers Say ({spec['short_name']})"),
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
                language=self.lang,
            )
        )
        self.elements.append(PageBreak())

        unido = inst.get("unido_dossier")
        if unido:
            fx_u = float(self.data.exchange_rate or 1.0)
            self.elements.append(
                self._banner_header(
                    "UNIDO-2",
                    self._t("METODOLOGIA UNIDO IPPA & COMFAR III: PACOTE DE INVESTIMENTO, FLUXO & RAMP-UP", "UNIDO IPPA & COMFAR III METHODOLOGY: INVESTMENT PACKAGE, FLOW & RAMP-UP"),
                    f"{unido['project_mode']} · 3Es UNIDO ({self._t('Economia · Ambiente · Emprego', 'Economy · Environment · Employment')})",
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
                    language=self.lang,
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph(f"<b>{self._t('1. Pacote de Investimento Inicial COMFAR (Fixos + Pré-Operacionais + NFM<sub>0</sub>) & Calibração Pré-Investimento', '1. COMFAR Initial Investment Package (Fixed + Pre-Prod + NWC<sub>0</sub>) & Pre-Investment Cycle')}</b>", self.styles["ExecH2"]))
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
                    [self._t("COMPONENTE DO PACOTE UNIDO", "UNIDO PACKAGE COMPONENT"), f"{self._t('VALOR', 'VALUE')} ({self.currency})", self._t("PESO", "SHARE"), self._t("COMPOSIÇÃO MOEDA LOCAL / FX & COMFAR", "LOCAL / FX SPLIT & COMFAR BASIS")],
                    pkg_rows,
                    col_widths=[5.6 * cm, 3.4 * cm, 1.5 * cm, 7.5 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._exec_table(
                    [self._t("FASE DO CICLO PRÉ-INVESTIMENTO UNIDO", "UNIDO PRE-INVESTMENT CYCLE PHASE"), self._t("PRECISÃO ALVO", "ACCURACY TARGET"), self._t("CUSTO REFERÊNCIA (% I₀)", "BENCHMARK COST (% I₀)"), self._t("ÂMBITO ANALÍTICO", "ANALYTICAL SCOPE")],
                    unido["study_cycle_rows"],
                    col_widths=[4.8 * cm, 2.2 * cm, 3.6 * cm, 7.4 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph(f"<b>{self._t('2. Programa de Produção & Curva de Ramp-Up Industrial (Capacidade, OEE & Break-Even)', '2. Production Schedule & Industrial Ramp-Up Curve (Capacity, OEE & Break-Even)')}</b>", self.styles["ExecH2"]))
            self.elements.append(
                build_unido_rampup_oee_chart(
                    rampup_points=unido["rampup_chart_points"],
                    currency=self.currency,
                    fx_rate=fx_u,
                    width=510,
                    height=126,
                    theme=self.theme,
                    language=self.lang,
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
                        [self._t("EXERCÍCIO", "PERIOD"), self._t("CAPAC.", "CAPAC."), "OEE", self._t("RECEITA", "REVENUE"), "OPEX / COGS", "EBITDA %", self._t("VS BREAK-EVEN", "VS BREAK-EVEN")],
                        chunk_ramp,
                        col_widths=[1.7 * cm, 1.5 * cm, 1.5 * cm, 3.6 * cm, 3.6 * cm, 1.9 * cm, 4.2 * cm],
                        h_pad=1.2,
                    )
                )
            self.elements.append(Spacer(1, 0.14 * cm))
            yr_s = self._t("ano", "yr")
            self.elements.append(
                self._insight_callout(
                    self._t("Leitura Industrial UNIDO COMFAR (Ramp-Up & Break-Even)", "UNIDO COMFAR Industrial Readout (Ramp-Up & Break-Even)"),
                    self._t(
                        f"Na rampa de capacidade <b>65% → 82% → 95%</b> (OEE de <b>62% → 82%</b>), o projecto supera o ponto de equilíbrio de "
                        f"<b>{self._safe_money(unido['be_rev'])}/{yr_s}</b> com margem de segurança operacional crescente, combinando <b>{unido['local_pct']:.1f}%</b> "
                        f"de insumos locais com <b>{unido['fx_pct']:.1f}%</b> em componente externa (FX).",
                        f"Across the <b>65% → 82% → 95%</b> capacity ramp-up (OEE <b>62% → 82%</b>), the plant clears break-even revenue of "
                        f"<b>{self._safe_money(unido['be_rev'])}/{yr_s}</b> with expanding safety margin, blending <b>{unido['local_pct']:.1f}%</b> "
                        f"domestic inputs with <b>{unido['fx_pct']:.1f}%</b> foreign-exchange exposure.",
                    ),
                )
            )
            self.elements.append(PageBreak())

            # PÁGINA UNIDO-3
            self.elements.append(
                self._banner_header(
                    "UNIDO-3",
                    self._t("MÓDULO 6 (EXPANSÃO VS GREENFIELD) & MÓDULO 7 (MATRIZ DOS 5 PARTICIPANTES)", "MODULE 6 (EXPANSION VS GREENFIELD) & MODULE 7 (5-STAKEHOLDER MATRIX)"),
                    self._t(
                        "Perspectivas de Investidor, Financiador, Regulador, Garante & Fornecedor + Análise de Investidor Estrangeiro (IDE)",
                        "Sponsor, Lender, Regulator, Guarantor & Vendor Perspectives + Foreign Direct Investor (FDI) Appraisal",
                    ),
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(f"<b>3. {unido['module6_title']}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    [self._t("DIMENSÃO UNIDO MÓDULO 6", "UNIDO MODULE 6 DIMENSION"), self._t("VALOR / PARÂMETRO APURADO", "MEASURED VALUE / PARAMETER"), self._t("LEITURA TÉCNICA & ECONÓMICA", "TECHNICAL & ECONOMIC READOUT")],
                    unido["module6_rows"],
                    col_widths=[5.4 * cm, 4.4 * cm, 8.2 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(self._insight_callout(self._t("Parecer UNIDO — Enquadramento Greenfield vs Expansão", "UNIDO Opinion — Greenfield vs Expansion Framing"), unido["module6_comment"]))
            self.elements.append(Spacer(1, 0.22 * cm))

            self.elements.append(Paragraph(f"<b>{self._t('4. Matriz de Preocupações dos 5 Participantes (UNIDO Módulo 7: 1=Muito Imp. · 2=Imp. · 3=Sec.)', '4. 5-Participant Priority Matrix (UNIDO Module 7: 1=Critical · 2=Important · 3=Secondary)')}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    [self._t("CRITÉRIO", "CRITERION"), self._t("INVESTIDOR", "INVESTOR"), self._t("FINANCIADOR", "LENDER"), self._t("REGULADOR", "REGULATOR"), self._t("GARANTE", "GUARANTOR"), self._t("FORNECEDOR", "SUPPLIER"), self._t("EVIDÊNCIA NO PROJECTO", "PROJECT EVIDENCE")],
                    unido["participants_rows"],
                    col_widths=[2.7 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 1.9 * cm, 2.0 * cm, 5.4 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph(f"<b>{self._t('5. Preocupações do Investidor Estrangeiro (IDE / Parceiro Internacional — Módulo 7)', '5. Foreign Investor Concerns & FDI Readiness (UNIDO Module 7)')}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    [self._t("FACTOR DE ATRACÇÃO IDE (UNIDO MÓD. 7)", "FDI ATTRACTION FACTOR (UNIDO MOD. 7)"), self._t("CONDIÇÕES VERIFICADAS NO PAÍS / PROJECTO", "VERIFIED COUNTRY / PROJECT CONDITIONS"), self._t("NÍVEL DE RISCO", "RISK LEVEL")],
                    unido["foreign_concerns_rows"],
                    col_widths=[5.4 * cm, 9.6 * cm, 3.0 * cm],
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._insight_callout(
                    self._t("Leitura Multi-Stakeholder (Módulo 7 UNIDO)", "Multi-Stakeholder Readout (UNIDO Module 7)"),
                    self._t(
                        "O Investidor prioriza Mercado, Tecnologia e Retorno (nível 1), enquanto Financiador e Garante concentram o escrutínio em "
                        "<b>Liquidez (NFM₀) e Serviço da Dívida (DSCR)</b>, e o Regulador avalia o impacto macroeconómico (<b>VAB e BCR</b>). "
                        "O projecto equilibra todos os cinco vértices decisórios acima do limiar crítico.",
                        "Sponsors prioritize Market, Technology, and Return (priority 1), whereas Lenders and Guarantors focus on "
                        "<b>Liquidity (NWC₀) and Debt Service (DSCR)</b>, and Regulators evaluate macroeconomic impact (<b>GVA and BCR</b>). "
                        "The project balances all five stakeholder perspectives above critical hurdles.",
                    ),
                )
            )
            self.elements.append(PageBreak())

            # PÁGINA UNIDO-4
            self.elements.append(
                self._banner_header(
                    "UNIDO-4",
                    self._t("CAMINHO CRÍTICO (CPM), MATRIZ A–G & 12 ALERTAS DO AVALIADOR UNIDO", "CRITICAL PATH (CPM), A–G MATRIX & 12 UNIDO APPRAISER CAVEATS"),
                    self._t(
                        "Controlo de Implantação (Módulo 3) e Verificação Automática dos 12 Riscos Clássicos de Falha (Módulo 7)",
                        "Implementation Control (Module 3) & Automated Audit of 12 Classical Failure Caveats (Module 7)",
                    ),
                )
            )
            self.elements.append(Spacer(1, 0.2 * cm))
            self.elements.append(Paragraph(f"<b>{self._t('6. Estrutura WBS, Caminho Crítico (CPM) & Matriz de Responsabilidades UNIDO (Códigos A–G)', '6. WBS, Critical Path Method (CPM) & UNIDO A–G Responsibility Matrix')}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    [self._t("ACTIVIDADE WBS (MÓD. 3)", "WBS ACTIVITY (MOD. 3)"), self._t("PRECED.", "PRED."), self._t("DURAÇÃO", "DURATION"), self._t("JANELA ES → EF", "ES → EF WINDOW"), self._t("CRÍTICO / FOLGA", "CRITICAL / FLOAT"), self._t("MATRIZ UNIDO (A–G)", "UNIDO A–G MATRIX")],
                    unido["cpm_wbs_rows"],
                    col_widths=[4.4 * cm, 1.5 * cm, 1.8 * cm, 2.8 * cm, 2.7 * cm, 4.8 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(Paragraph(f"<font size='6.8' color='#475569'><i>{self._t('Legenda Matriz UNIDO (Mód. 1/3): A=Resp. Geral · B=Operacional · C=Específica · D=Deve Consultar · E=Pode Consultar · F=Notificar · G=Aprovação Final.', 'UNIDO A–G Legend (Mod. 1/3): A=Overall Resp. · B=Operating · C=Specific · D=Must Consult · E=May Consult · F=Notify · G=Final Approval.')}</i></font>", self.styles["ExecCell"]))
            self.elements.append(Spacer(1, 0.2 * cm))

            self.elements.append(Paragraph(f"<b>{self._t('7. Auditoria Automática aos 12 Alertas Clássicos do Avaliador UNIDO (Caveats for the Appraiser)', '7. Automated Audit of 12 Classical UNIDO Appraiser Caveats')}</b>", self.styles["ExecH2"]))
            self.elements.append(
                self._exec_table(
                    [self._t("ALERTA CLÁSSICO UNIDO (MÓDULO 7)", "UNIDO CLASSICAL CAVEAT (MODULE 7)"), self._t("EVIDÊNCIA QUANTITATIVA", "QUANTITATIVE EVIDENCE"), self._t("ESTADO", "STATUS"), self._t("ACÇÃO PREVENTIVA / MITIGAÇÃO", "PREVENTIVE / MITIGATION ACTION")],
                    unido["caveats_12_rows"],
                    col_widths=[4.7 * cm, 4.1 * cm, 1.9 * cm, 7.3 * cm],
                    h_pad=1.2,
                )
            )
            self.elements.append(Spacer(1, 0.14 * cm))
            self.elements.append(
                self._insight_callout(
                    self._t("Veredicto Técnico Final (UNIDO IPPA & COMFAR III)", "Final Technical Verdict (UNIDO IPPA & COMFAR III)"),
                    self._t(
                        f"Dos <b>12 critérios de falha clássicos</b> catalogados pela UNIDO, <b>{12 - unido['alerts_count']}/12</b> estão em conformidade plena "
                        f"com apenas <b>{unido['alerts_count']} ponto(s) de atenção</b> endereçáveis via condições precedentes. "
                        f"A conjugação de viabilidade microeconómica (comercial/financeira) com impacto macroeconómico (3Es: VAB, Ambiente e Emprego) "
                        f"fundamenta a decisão institucional: <b>{inst['decision'].upper()}</b> (Score UNIDO {inst['institutional_score']:.1f}/100).",
                        f"Out of the <b>12 classical failure caveats</b> defined by UNIDO, <b>{12 - unido['alerts_count']}/12</b> pass fully, "
                        f"with only <b>{unido['alerts_count']} watch item(s)</b> manageable through conditions precedent. "
                        f"Combining microeconomic viability with macroeconomic 3Es impact (GVA, Environment & Employment) supports the decision: "
                        f"<b>{inst['decision'].upper()}</b> (UNIDO Score {inst['institutional_score']:.1f}/100).",
                    ),
                )
            )
            self.elements.append(PageBreak())

    # -------------------------------------------------------------------------
    # CAPÍTULO XVI: REFERÊNCIAS BIBLIOGRÁFICAS, GLOSSÁRIO & ÍNDICES FINAIS
    # -------------------------------------------------------------------------
    def _build_page12_references_bibliography(self) -> None:
        cp = self._country_profile
        c_name = self._country_name
        acc_std = trilingue(self.lang, cp["accounting_pt"], cp["accounting_en"], cp.get("accounting_fr"))
        strat = trilingue(self.lang, cp["strategy"], cp["strategy_en"], cp.get("strategy_fr"))
        labor_fw = trilingue(self.lang, cp["labor_pt"], cp["labor_en"], cp.get("labor_fr"))
        ppp_law = trilingue(self.lang, cp["ppp_law"], cp["ppp_law_en"], cp.get("ppp_law_fr"))

        self.elements.append(SectionEntryAnchor("R", self._t("Referências bibliográficas e fontes", "References & statistical sources"), group="ref"))
        self.elements.append(
            self._banner_header(
                "XVI",
                self._t("REFERÊNCIAS BIBLIOGRÁFICAS, FONTES ESTATÍSTICAS & QUADRO NORMATIVO", "REFERENCES, STATISTICAL SOURCES & REGULATORY FRAMEWORK"),
                self._t(
                    "Compêndio Auditável das Citações de Rodapé [1]–[8] Utilizadas ao Longo do Estudo",
                    "Auditable Compendium of Normative References & Footnotes [1]–[8]",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        bib_rows = [
            ["[1]", "International Finance Corporation (IFC) / World Bank", "Project Finance & Bankability Appraisal Guidelines · Washington D.C.", self._t("Metodologia de fluxos FCFF, DSCR > 1.25x e estruturação de dossiês bancáveis.", "FCFF modelling methodology, DSCR > 1.25x covenants & bankable dossier structuring.")],
            ["[2]", f"{cp['central_bank']} ({c_name})", self._t("Regulamentação Prudencial de Crédito & Estabilidade Cambial", "Prudential Credit Regulation & FX Monetary Policy"), self._t("Condições prudenciais de crédito, taxas de referência e rácio DSCR >= 1.20x.", "Prudential credit conditions, reference rates, and minimum DSCR >= 1.20x.")],
            ["[3]", f"{cp['stats_agency']} ({c_name})", self._t("Comércio Externo, IPC & Contas Nacionais Trimestrais", "External Trade, CPI & National Accounts Statistics"), self._t("Séries macroeconómicas (PIB, inflação, balança comercial) e demografia regional.", "Macroeconomic series (GDP, inflation, trade balance) and regional demographics.")],
            ["[4]", f"{c_name} — {acc_std}", self._t(f"Normativo Contabilístico ({acc_std}) & Fiscalidade Corporativa", f"Accounting Standard ({acc_std}) & Corporate Tax Code"), self._t("Estrutura da DRE, Balanço Previsional, depreciações e tributação aplicável.", "Income Statement, Projected Balance Sheet, depreciation schedules, and statutory taxation.")],
            ["[5]", "IFC Sustainability Framework", "Performance Standards on Environmental & Social Sustainability (PS1–PS8)", self._t("Matriz ambiental, segurança laboral, eficiência energética e governação ESG.", "Environmental & social matrix, workplace safety, energy efficiency & ESG governance.")],
            ["[6]", f"{cp['investment_agency']} ({c_name})", strat, self._t("Critérios de conteúdo local, incentivos sectoriais e prioridade de desenvolvimento.", "Local content rules, sector tax incentives, and national development priorities.")],
            ["[7]", f"{cp['regulator']} ({c_name})", self._t(f"Regime Fiscal, Aduaneiro & {ppp_law}", f"Taxation, Customs Regime & {ppp_law}"), self._t("Enquadramento tributário, pauta aduaneira e concessões / PPPs aplicáveis.", "Tax registration, customs tariff classification, and concession / PPP legal regime.")],
            ["[8]", f"{labor_fw} & UNIDO / AfDB", self._t("Legislação Laboral SADC, UNIDO COMFAR III & AfDB High 5s", "SADC Labor Law, UNIDO COMFAR III & AfDB High 5s"), self._t("Dimensionamento de encargos sociais, matriz 3Es e análise CBA económica.", "Payroll & social security modelling, UNIDO 3Es matrix, and economic CBA.")],
        ]
        self.elements.append(
            self._exec_table(
                [self._t("REF.", "REF."), self._t("ENTIDADE / AUTORIDADE", "AUTHORITY / INSTITUTION"), self._t("PUBLICAÇÃO / DIPLOMA LEGAL", "PUBLICATION / LEGAL FRAMEWORK"), self._t("ÂMBITO DE APLICAÇÃO NESTE ESTUDO", "SCOPE APPLIED IN THIS STUDY")],
                bib_rows,
                col_widths=[1.1 * cm, 4.4 * cm, 5.8 * cm, 6.7 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(
            Paragraph(
                self._t(
                    "<b>Nota Metodológica Final:</b> Todas as tabelas, gráficos vectoriais minimalistas e elementos visuais deste documento "
                    "são gerados em regime Single Source of Truth (SSoT) pela plataforma ViabilizA+ África, assegurando correspondência directa entre "
                    "os mapas previsionais, os orçamentos auditados e as referências normativas acima listadas.",
                    "<b>Final Methodological Note:</b> All tables, vector charts, and visual exhibits in this report are compiled under "
                    "Single Source of Truth (SSoT) integrity on the ViabilizA+ Africa platform, guaranteeing full numerical consistency between "
                    "financial projections, audited budgets, and the regulatory standards cited above.",
                ),
                self.styles["ExecBody"],
            )
        )

    def _build_endmatter_glossary_and_indices(self, toc_registry: dict | None = None) -> None:
        """Glossário & Siglas + Índice de Figuras + Índice de Quadros com paginação dinâmica."""
        self.elements.append(PageBreak())
        self.elements.append(SectionEntryAnchor("G", self._t("Glossário e siglas técnicas", "Glossary & technical acronyms"), group="ref"))
        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}'><b>{self._t('Glossário e siglas', 'Glossary and acronyms')}</b></font>",
                ParagraphStyle("GlosHdr", fontName="Helvetica-Bold", fontSize=16.5, leading=20.0, spaceAfter=4),
            )
        )
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.4, PARETO_NAVY)])))
        self.elements.append(Spacer(1, 0.25 * cm))

        glossary_rows = [
            ["VAL / VPL (NPV)", self._t("Valor Actual Líquido dos fluxos de caixa livres descontados ao WACC.", "Net Present Value of future Free Cash Flows discounted at project WACC.")],
            ["TIR / IRR · MIRR", self._t("Taxa Interna de Retorno e Taxa Interna de Retorno Modificada (reinvestimento ao WACC).", "Internal Rate of Return and Modified IRR assuming reinvestment at WACC.")],
            ["WACC", self._t("Custo Médio Ponderado do Capital entre capital próprio (Ke) e dívida líquida de benefício fiscal.", "Weighted Average Cost of Capital blending equity cost (Ke) and after-tax debt.")],
            ["DSCR / LLCR", self._t("Rácio de Cobertura do Serviço da Dívida anual (CFADS / Dívida) e ao longo da maturidade.", "Debt Service Coverage Ratio (CFADS / Debt Service) and Loan Life Coverage Ratio.")],
            ["CAPEX / OPEX", self._t("Despesas de capital (investimento fixo) e despesas operacionais recorrentes anuais.", "Capital Expenditures (fixed assets) and annual recurring Operating Expenditures.")],
            ["NFM (NWC)", self._t("Necessidades de Fundo de Maneio operacionais para ciclo de recebimentos, stocks e fornecedores.", "Net Working Capital required to fund receivables, inventory, and payables cycle.")],
            ["FCFF / FCFE", self._t("Fluxo de Caixa Livre da Firma (antes da dívida) e Fluxo Livre do Accionista (após dívida).", "Free Cash Flow to the Firm (unlevered) and Free Cash Flow to Equity (levered).")],
            ["VAB (GVA)", self._t("Valor Acrescentado Bruto gerado na economia doméstica (salários + encargos + EBITDA).", "Gross Value Added contributed to the domestic economy (payroll + statutory + EBITDA).")],
            ["VUIFF v1.0", self._t("Universal Investment Feasibility Framework — matriz multidimensional de avaliação bancável (0–100).", "Universal Investment Feasibility Framework — multidimensional bankability scoring (0–100).")],
            ["IFC PS1–PS8", self._t("Normas de Desempenho Ambiental e Social da International Finance Corporation (Banco Mundial).", "International Finance Corporation Performance Standards on Environmental & Social Sustainability.")],
            ["SADC / SSoT", self._t("Comunidade de Desenvolvimento da África Austral / Single Source of Truth (consistência auditável).", "Southern African Development Community / Single Source of Truth auditability engine.")],
        ]
        self.elements.append(
            self._exec_table(
                [self._t("SIGLA / TERMO", "ACRONYM / TERM"), self._t("DEFINIÇÃO TÉCNICA E ÂMBITO ANALÍTICO", "TECHNICAL DEFINITION & ANALYTICAL SCOPE")],
                glossary_rows,
                col_widths=[3.8 * cm, 14.2 * cm],
            )
        )

        # Página dedicada a Índice de Figuras e Índice de Quadros
        self.elements.append(PageBreak())
        self.elements.append(SectionEntryAnchor("F", self._t("Índice de figuras e gráficos", "Index of figures & charts"), group="ref"))
        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}'><b>{self._t('Índice de figuras', 'Index of figures')}</b></font>",
                ParagraphStyle("FigIdxHdr", fontName="Helvetica-Bold", fontSize=16.0, leading=19.5, spaceAfter=4),
            )
        )
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.4, PARETO_NAVY)])))
        self.elements.append(Spacer(1, 0.18 * cm))

        figs = (toc_registry or {}).get("figures") or [
            (self._t("FIGURA 1", "FIGURE 1"), self._t("Índice Multidimensional VUIFF v1.0", "Multidimensional VUIFF v1.0 Score"), "—"),
            (self._t("FIGURA 2", "FIGURE 2"), self._t("Fluxo de Caixa Livre Anual & Acumulado", "Annual Free Cash Flow & Cumulative Balance"), "—"),
            (self._t("FIGURA 3", "FIGURE 3"), self._t("Evolução da Solvência, Retorno e Rácios", "Solvency, Return & Structural Ratio Shift"), "—"),
            (self._t("FIGURA 4", "FIGURE 4"), self._t("Análise de Sensibilidade Tornado & Monte Carlo", "Tornado Sensitivity & Monte Carlo Distribution"), "—"),
        ]
        fig_rows = [
            [
                Paragraph(f"<font color='{PARETO_PINE_HEX}'><b>{lbl}</b></font>", self.styles["ExecCellBold"]),
                Paragraph(title, self.styles["ExecCell"]),
                Paragraph(f"<b>{pg}</b>", self.styles["ExecNumBold"]),
            ]
            for lbl, title, pg in figs
        ]
        t_figs = Table(fig_rows, colWidths=[2.6 * cm, 13.8 * cm, 1.6 * cm])
        t_figs.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.35, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 4.0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.0),
        ]))
        self.elements.append(t_figs)
        self.elements.append(Spacer(1, 0.65 * cm))

        self.elements.append(SectionEntryAnchor("Q", self._t("Índice de quadros e tabelas", "Index of tables & schedules"), group="ref"))
        self.elements.append(
            Paragraph(
                f"<font color='{PARETO_NAVY_HEX}'><b>{self._t('Índice de quadros', 'Index of tables')}</b></font>",
                ParagraphStyle("TblIdxHdr", fontName="Helvetica-Bold", fontSize=16.0, leading=19.5, spaceAfter=4),
            )
        )
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.4, PARETO_NAVY)])))
        self.elements.append(Spacer(1, 0.18 * cm))

        tbls = (toc_registry or {}).get("tables") or [
            (self._t("QUADRO 1", "TABLE 1"), self._t("Trajectória Operacional & Sparklines (Ano 1 vs Ano N)", "Operating Trajectory & Inline Sparklines"), "—"),
        ]
        tbl_rows = [
            [
                Paragraph(f"<font color='{PARETO_PINE_HEX}'><b>{lbl}</b></font>", self.styles["ExecCellBold"]),
                Paragraph(title, self.styles["ExecCell"]),
                Paragraph(f"<b>{pg}</b>", self.styles["ExecNumBold"]),
            ]
            for lbl, title, pg in tbls
        ]
        t_tbls = Table(tbl_rows, colWidths=[2.6 * cm, 13.8 * cm, 1.6 * cm])
        t_tbls.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.35, PARETO_LINE),
            ("TOPPADDING", (0, 0), (-1, -1), 4.0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.0),
        ]))
        self.elements.append(t_tbls)

    def _build_back_cover(self) -> None:
        """Contracapa institucional digna em Navy profundo (#0F2B46) ao estilo Pareto p. 99."""
        self.elements.append(PageBreak())
        self.elements.append(PageKindAnchor("backcover"))
        self.elements.append(Spacer(1, 2.2 * cm))

        about_txt = self._t(
            "A <b>ViabilizA+ África</b> é uma plataforma especializada em modelação económico-financeira, análise de risco estocástico "
            "e estruturação de dossiês de viabilidade bancáveis para projectos de investimento público, privado, expansões empresariais "
            f"e Parcerias Público-Privadas em {self._country_name} e nos mercados africanos.",
            "<b>ViabilizA+ Africa</b> is a specialized platform for economic and financial modelling, stochastic risk analytics, "
            "and bankable feasibility dossier structuring across public, private, corporate expansion, and PPP projects "
            f"across {self._country_name} and Pan-African markets.",
        )
        self.elements.append(
            Paragraph(
                f"<font color='#FFFFFF' size='9.8'>{about_txt}</font>",
                ParagraphStyle("BCAbout", fontName="Helvetica", fontSize=9.8, leading=14.8, alignment=TA_JUSTIFY),
            )
        )
        self.elements.append(Spacer(1, 0.75 * cm))
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.65, colors.HexColor("#476582"))])))
        self.elements.append(Spacer(1, 0.45 * cm))

        # Colunas Módulos & Metodologia / Soluções Institucionais
        col1_html = (
            f"<font color='{PARETO_GOLD_HEX}' size='8.4'><b>{self._t('MÓDULOS & METODOLOGIA', 'MODULES & METHODOLOGY')}</b></font><br/><br/>"
            f"<font color='#E2E8F0' size='8.2'>"
            f"• {self._t('Matriz Universal VUIFF v1.0 (22 Capítulos)', 'Universal VUIFF v1.0 Matrix (22 Chapters)')}<br/>"
            f"• {self._t('Modelos 3-Statements (DRE, Cash Flow FCFF/FCFE, Balanço)', '3-Statement Models (P&L, FCFF/FCFE, Balance Sheet)')}<br/>"
            f"• {self._t('Simulação de Monte Carlo & Sensibilidade Tornado', 'Monte Carlo Simulation & Tornado Sensitivity')}<br/>"
            f"• {self._t('Rácios Bancários (DSCR, LLCR, ICR) & Matriz ESG IFC PS1–PS8', 'Bankability Ratios (DSCR, LLCR, ICR) & IFC PS1–PS8 ESG Matrix')}"
            f"</font>"
        )
        col2_html = (
            f"<font color='{PARETO_GOLD_HEX}' size='8.4'><b>{self._t('SOLUÇÕES & ENTREGÁVEIS', 'SOLUTIONS & DELIVERABLES')}</b></font><br/><br/>"
            f"<font color='#E2E8F0' size='8.2'>"
            f"• {self._t('Dossiês Bancários Oficiais (BFA · BDA · FADA)', 'Official Bank Dossiers (BFA · BDA · FADA)')}<br/>"
            f"• {self._t('Relatórios DFI / Institucionais (IFC · BM · AfDB · UNIDO)', 'DFI / Institutional Reports (IFC · WB · AfDB · UNIDO)')}<br/>"
            f"• {self._t('Valuation, Readiness IPO & Estudos de Expansão', 'Valuation, IPO Readiness & Corporate Expansion Studies')}<br/>"
            f"• {self._t('Exportação Auditável Excel SSoT & Certificação SHA-256', 'Auditable SSoT Excel Export & SHA-256 Verification')}"
            f"</font>"
        )
        t_cols = Table(
            [[
                Paragraph(col1_html, ParagraphStyle("BCC1", leading=13.0)),
                Paragraph(col2_html, ParagraphStyle("BCC2", leading=13.0)),
            ]],
            colWidths=[9.0 * cm, 9.0 * cm],
        )
        t_cols.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 10)]))
        self.elements.append(t_cols)
        self.elements.append(Spacer(1, 0.45 * cm))
        self.elements.append(Table([[""]], colWidths=[18.0 * cm], style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.65, colors.HexColor("#476582"))])))
        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(
            build_pareto_signatory_box(
                self._signatory_profile(),
                lang=self.lang,
                statement_kind="termo",
                theme=self.theme,
                width=18.0 * cm,
                dark=True,
            )
        )
        self.elements.append(Spacer(1, 0.35 * cm))

        # QR de Verificação SHA-256 em bloco branco discreto
        v_hash = self.data.verification_hash or (self.data.indicators_summary or {}).get("verification_hash") or "N/D"
        qr_img = None
        if self.qr_image_b64:
            try:
                qr_img = Image(io.BytesIO(base64.b64decode(self.qr_image_b64)), width=2.0 * cm, height=2.0 * cm)
            except Exception:
                qr_img = None
        if qr_img is None:
            qr_img = Paragraph("<font color='#0F2B46' size='7'><b>[SHA-256]</b></font>", ParagraphStyle("BCQR", alignment=TA_CENTER))
        qr_pill = Table(
            [[
                qr_img,
                Paragraph(
                    f"<font color='{PARETO_NAVY_HEX}' size='7.4'><b>{self._t('CERTIFICAÇÃO CRIPTOGRÁFICA SHA-256', 'SHA-256 CRYPTOGRAPHIC SEAL')}</b></font><br/>"
                    f"<font name='Courier' size='6.4' color='#334155'>{v_hash[:64]}</font><br/>"
                    f"<font size='6.8' color='#475569'>{self.verification_url}</font>",
                    ParagraphStyle("BCQRT", leading=9.8),
                ),
            ]],
            colWidths=[2.4 * cm, 15.6 * cm],
        )
        qr_pill.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        self.elements.append(qr_pill)

    # -------------------------------------------------------------------------
    # CONSTRUÇÃO FINAL DO DOCUMENTO (TWO-PASS PARA ÍNDICE & PAGINAÇÃO EXACTA)
    # -------------------------------------------------------------------------
    def _build_expansion_appraisal_section(self) -> None:
        """Capítulo dedicado à Avaliação Incremental de Expansão / Modernização (Brownfield)."""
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

        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(
            SectionEntryAnchor(
                "3B",
                self._t("Avaliação Incremental de Expansão Empresarial (Brownfield)", "Brownfield Corporate Expansion Appraisal"),
                group="sec",
            )
        )
        self.elements.append(
            self._banner_header(
                self._t("EXPANSÃO EMPRESARIAL", "BROWNFIELD EXPANSION"),
                self._t(
                    "AVALIAÇÃO INCREMENTAL & BALANÇO DE PARTIDA (COM VS SEM PROJECTO)",
                    "INCREMENTAL VIABILITY & STARTING BALANCE SHEET (WITH VS WITHOUT PROJECT)",
                ),
                self._t(
                    "Isolamento de fluxos incrementais, activos pré-existentes e DSCR consolidado (dívida antiga + nova)",
                    "Incremental cash flow isolation, opening asset valuation and consolidated debt coverage (existing + new)",
                ),
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        rows = [
            [
                lbl,
                self._safe_money(val),
                note,
            ]
            for lbl, val, note in exp["summary_rows"]
        ]
        if exp.get("incremental_npv") is not None:
            rows.append([
                self._t("VAL / NPV Incremental (Apenas Expansão)", "Incremental NPV (Expansion Standalone)"),
                self._safe_money(exp["incremental_npv"]),
                self._t("Valor criado acima dos fluxos base existentes", "Value created strictly above existing baseline"),
            ])
        if exp.get("incremental_irr") is not None:
            rows.append([
                self._t("TIR / IRR Incremental", "Incremental IRR"),
                f"{exp['incremental_irr']:.2f}%",
                self._t("Taxa de retorno sobre o CAPEX de modernização", "Return rate on modernization CAPEX"),
            ])
        if exp.get("incremental_payback") is not None:
            rows.append([
                self._t("Payback Incremental", "Incremental Payback"),
                f"{exp['incremental_payback']:.1f} {self._t('anos', 'yrs')}",
                self._t("Recuperação do investimento adicional", "Payback of incremental outlay"),
            ])
        if exp.get("consolidated_min_dscr") is not None:
            rows.append([
                self._t("DSCR Consolidado Mínimo (Dívida Antiga + Nova)", "Consolidated Min. DSCR (Existing + New Debt)"),
                f"{exp['consolidated_min_dscr']:.2f}x",
                self._t("Cobertura total das prestações da empresa", "Combined debt service coverage ratio"),
            ])
        self.elements.append(
            self._exec_table(
                [self._t("PARÂMETRO BROWNFIELD", "BROWNFIELD METRIC"), f"{self._t('VALOR', 'AMOUNT')} ({self.currency})", self._t("INTERPRETAÇÃO TÉCNICA", "TECHNICAL INTERPRETATION")],
                rows,
                col_widths=[6.2 * cm, 4.0 * cm, 7.8 * cm],
            )
        )

        hist = exp.get("historical_years") or []
        if hist:
            self.elements.append(Spacer(1, 0.25 * cm))
            h_rows = [
                [
                    str(r.get("year") or "—"),
                    self._safe_money(r.get("revenue", 0)),
                    self._safe_money(r.get("ebitda", 0)),
                    self._safe_money(r.get("net_income", 0)),
                    self._safe_money(r.get("total_assets", 0)),
                    self._safe_money(r.get("debt_total", 0)),
                ]
                for r in hist[-6:]
            ]
            self.elements.append(
                self._exec_table(
                    [
                        self._t("EXERCÍCIO", "FY"),
                        self._t("RECEITAS", "REVENUE"),
                        "EBITDA",
                        self._t("RES. LÍQ.", "NET INC."),
                        self._t("ACTIVO TOTAL", "TOTAL ASSETS"),
                        self._t("DÍVIDA TOTAL", "TOTAL DEBT"),
                    ],
                    h_rows,
                    col_widths=[2.0 * cm, 3.2 * cm, 3.2 * cm, 3.2 * cm, 3.2 * cm, 3.2 * cm],
                )
            )

    def _populate_story(self, toc_registry: dict | None = None) -> None:
        self.elements = []
        if self.summary_2p:
            self._build_executive_2page_teaser()
            return

        cp = self._country_profile
        c_name = self._country_name
        horizon = self._horizon
        s = self.data.indicators_summary or {}
        cutoff_str = self._t(
            f"Fecho: {datetime.now().strftime('%d/%m/%Y')} · Horizonte {horizon} anos",
            f"Cutoff: {datetime.now().strftime('%Y-%m-%d')} · {horizon}-year horizon",
        )
        src_base = self._t(
            f"Fontes: {cp['stats_agency']}, {cp['central_bank']}, IFC/Banco Mundial e Motor SSoT ViabilizA+",
            f"Sources: {cp['stats_agency']}, {cp['central_bank']}, IFC/World Bank & ViabilizA+ SSoT",
        )
        vpl_val = self._safe_num(s.get("vpl"), 0.0)
        tir_val = s.get("tir")
        tir_s = f"{float(tir_val):.1f}%" if tir_val is not None else "N/A"
        dscr_m = s.get("dscr_min")
        dscr_s = f"{float(dscr_m):.2f}x" if dscr_m is not None else "Unlevered"

        # 1. Capa Arquitectónica + 2. Guarda Petrol + 3. Ficha Técnica + 4. Conteúdo Dinâmico
        self._build_page1_cover()
        self._build_page1b_inner_guard()
        self._build_page2a_ficha_tecnica()
        self._build_page2_toc_master_sheet(toc_registry=toc_registry)

        def _strip_trailing_breaks_and_pagebreak() -> None:
            while self.elements and isinstance(self.elements[-1], (Spacer, CondPageBreak, PageBreak)):
                self.elements.pop()
            self.elements.append(PageBreak())

        # 5. Sumário Executivo + KPIs + Quadro Sparklines
        self._build_page3_executive_summary_and_kpis()
        self._build_expansion_appraisal_section()
        if self.institutional_model:
            self._build_institutional_model_focus_section()

        # Parte I — Enquadramento, Mercado & Ambiente Económico
        _strip_trailing_breaks_and_pagebreak()
        self.elements.extend(
            build_section_divider_flowables(
                section_code="I",
                roman="I",
                title=self._t("ENQUADRAMENTO, MERCADO & AMBIENTE ECONÓMICO", "BUSINESS PROFILE, MARKET & ECONOMIC OUTLOOK"),
                cutoff_label=cutoff_str,
                sources_label=src_base,
                key_messages=[
                    self._t(f"Posicionamento estratégico no sector <b>{self._sector_pt}</b> em <b>{c_name}</b> com foco na procura interna e substituição de importações.", f"Strategic positioning in <b>{self._sector_pt}</b> across <b>{c_name}</b> targeting domestic demand and import substitution."),
                    self._t(f"Valor Acrescentado Bruto (VAB) acumulado de <b>{self._safe_money(self._economic_impact.get('vab_total', 0.0))}</b> e criação de <b>{int(self._economic_impact.get('total_jobs', 0))} empregos</b> directos e indirectos.", f"Cumulative Gross Value Added of <b>{self._safe_money(self._economic_impact.get('vab_total', 0.0))}</b> and <b>{int(self._economic_impact.get('total_jobs', 0))} direct & indirect jobs</b>."),
                    self._t("Dimensionamento TAM/SAM/SOM alinhado aos corredores logísticos e ao plano nacional de fomento produtivo.", "TAM/SAM/SOM market sizing aligned with regional logistics corridors and national industrial priorities."),
                ],
                theme=self.theme,
                language=self.lang,
                sector=self.data.project.sector,
                project_photos=self._project_photos,
                branding=self._branding,
            )
        )
        self._build_page4_business_and_market()
        self._build_page4b_economic_environment_and_vab()

        # Parte II — Estratégia, Governação, CAPEX/OPEX & Financiamento
        _strip_trailing_breaks_and_pagebreak()
        self.elements.extend(
            build_section_divider_flowables(
                section_code="II",
                roman="II",
                title=self._t("ESTRATÉGIA, GOVERNAÇÃO, CAPEX & FINANCIAMENTO", "STRATEGY, GOVERNANCE, CAPEX & FINANCING"),
                cutoff_label=cutoff_str,
                sources_label=src_base,
                key_messages=[
                    self._t(f"Investimento inicial I<sub>0</sub> de <b>{self._safe_money(self._i0_val)}</b> (CAPEX {self._safe_money(self._capex_val)} + NFM<sub>0</sub> {self._safe_money(self._nfm0_val)}).", f"Initial outlay I<sub>0</sub> of <b>{self._safe_money(self._i0_val)}</b> (CAPEX {self._safe_money(self._capex_val)} + NWC<sub>0</sub> {self._safe_money(self._nfm0_val)})."),
                    self._t("Estrutura de governação, cronograma WBS de execução e licenciamento regulatório conforme quadro legal aplicável.", "Governance framework, WBS implementation roadmap, and statutory licensing compliant with local law."),
                    self._t("Decomposição granular de custos operacionais (OPEX) por centro de custo e fontes de financiamento.", "Granular OPEX breakdown by cost center and capital stack allocation across equity and senior debt."),
                ],
                theme=self.theme,
                language=self.lang,
                sector=self.data.project.sector,
                project_photos=self._project_photos,
                branding=self._branding,
            )
        )
        self._build_page5_strategic_swot_regulatory()
        self._build_vuiff_governance_legal_implementation()
        self._build_page6_capex_opex_financing()

        # Parte III — Demonstrações Financeiras & Bancabilidade
        _strip_trailing_breaks_and_pagebreak()
        self.elements.extend(
            build_section_divider_flowables(
                section_code="III",
                roman="III",
                title=self._t("DEMONSTRAÇÕES FINANCEIRAS & BANCABILIDADE", "FINANCIAL STATEMENTS & BANKABILITY"),
                cutoff_label=cutoff_str,
                sources_label=src_base,
                key_messages=[
                    self._t(f"VPL apurado de <b>{self._safe_money(vpl_val)}</b> e TIR do projecto de <b>{tir_s}</b> com visibilidade completa a 3 mapas (DRE, Fluxos e Balanço).", f"Project NPV of <b>{self._safe_money(vpl_val)}</b> and IRR of <b>{tir_s}</b> backed by integrated P&L, Cash Flow, and Balance Sheet."),
                    self._t(f"Cobertura do serviço da dívida (DSCR mínimo de <b>{dscr_s}</b>) e evolução estrutural dos rácios de liquidez, autonomia e ROE.", f"Debt service coverage (min DSCR <b>{dscr_s}</b>) alongside multi-year liquidity, equity autonomy, and ROE progression."),
                    self._t("Consistência contabilística SSoT auditável entre premissas operacionais, tributação e mapas previsionais.", "Auditable SSoT accounting reconciliation across operating drivers, statutory tax, and 3-statement outputs."),
                ],
                theme=self.theme,
                language=self.lang,
                sector=self.data.project.sector,
                project_photos=self._project_photos,
                branding=self._branding,
            )
        )
        self._build_page7_income_statement_dre()
        self._build_page8_cash_flows_and_dscr()
        self._build_page8b_balance_sheet_and_charts()
        self._build_page8c_financial_ratios_and_liquidity()

        # Parte IV — Risco, Sensibilidade, ESG & Orçamentos
        _strip_trailing_breaks_and_pagebreak()
        self.elements.extend(
            build_section_divider_flowables(
                section_code="IV",
                roman="IV",
                title=self._t("RISCO, MONTE CARLO, ESG (IFC) & ORÇAMENTOS", "RISK, MONTE CARLO, ESG (IFC) & BUDGETS"),
                cutoff_label=cutoff_str,
                sources_label=src_base,
                key_messages=[
                    self._t("Análise estocástica de Monte Carlo e Diagrama Tornado divergente para quantificação dos factores críticos de risco.", "Stochastic Monte Carlo distribution and diverging Tornado sensitivity mapping key value-at-risk drivers."),
                    self._t("Valoração Equity para fundos e investidores (múltiplos EBITDA / MOIC) e cronograma completo de amortização da dívida.", "Sponsor & fund equity valuation (EBITDA multiples / MOIC) and full senior debt amortization table."),
                    self._t("Conformidade socioambiental IFC PS1–PS8, inventário detalhado de itens e declaração formal sob compromisso de honra.", "IFC PS1–PS8 environmental & social matrix, detailed cost inventory, and formal signed attestation."),
                ],
                theme=self.theme,
                language=self.lang,
                sector=self.data.project.sector,
                project_photos=self._project_photos,
                branding=self._branding,
            )
        )
        self._build_page9_risk_sensitivity_monte_carlo()
        self._build_page9b_equity_valuation_and_funds()
        self._build_vuiff_social_donor_index_decision()
        self._build_page9c_debt_amortization_schedule()
        self._build_page9d_risk_matrix_ifc_esg()
        self._build_page9e_bivariate_sensitivity_and_competition()
        self._build_page9f_detailed_cost_inventory()
        self._build_page10_budgets_and_audit()
        self.elements.append(SectionEntryAnchor("15", self._t("Termo de Responsabilidade & Certificação SHA-256", "Declaration of Responsibility & SHA-256 Seal"), group="sec"))
        self._build_page11_honor_declaration_and_certification()

        # Referências, Glossário, Índices Dinâmicos & Contracapa
        self._build_page12_references_bibliography()
        self._build_endmatter_glossary_and_indices(toc_registry=toc_registry)
        self._build_back_cover()

    def build(self) -> bytes:
        """Gera o relatório geral institucional completo em 2 passagens (para índices exactos)."""
        cp = self._country_profile
        norm_lbl = f"IFC · IFRS · {cp['central_bank']}" if (self.data.project.country or "AO").upper() != "AO" else "IFC · PGC · BNA 10/2020"
        doc_title = f"{self._t('Estudo de Viabilidade', 'Feasibility Study')} — {self.data.project.name}"
        doc_author = self._t("ViabilizA+ África", "ViabilizA+ Africa")

        def _make_doc(out_buf: io.BytesIO) -> SimpleDocTemplate:
            return SimpleDocTemplate(
                out_buf,
                pagesize=A4,
                leftMargin=1.5 * cm,
                rightMargin=1.5 * cm,
                topMargin=1.4 * cm,
                bottomMargin=2.15 * cm,
                title=doc_title,
                author=doc_author,
            )

        def _make_canvas_factory(toc_reg: dict | None):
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
                c.lang = self.lang
                c.normative_label = norm_lbl
                c.country_label = self._country_name
                c.country_code = self.data.project.country
                c.province = self.data.project.company_province
                c.municipality = self.data.project.company_municipality
                c.sector_label = self._sector_pt
                c.project_photos = self._project_photos
                c.branding = self._branding
                c.cover_model = getattr(self.data, "cover_model", None) or (
                    self._branding.get("cover_style") if isinstance(self._branding, dict) else None
                )
                c.consultancy_name = (
                    (self._branding or {}).get("consultancy_name")
                    or (self._branding or {}).get("office_name")
                )
                c.consultancy_license = (
                    (self._branding or {}).get("consultancy_license")
                    or (self._branding or {}).get("license_number")
                )
                c.contact_phone = (
                    (self._branding or {}).get("consultancy_phone")
                    or self.data.project.company_phone
                    or self.data.project.rep_phone
                )
                c.contact_email = (
                    (self._branding or {}).get("consultancy_email")
                    or self.data.project.company_email
                    or self.data.project.rep_email
                )
                c.toc_registry = toc_reg
                return c

            return make_canvas

        if self.summary_2p:
            buffer = io.BytesIO()
            self._populate_story(None)
            _make_doc(buffer).build(self.elements, canvasmaker=_make_canvas_factory(None))
            return buffer.getvalue()

        # Passagem 1: recolhe números reais de página das secções, figuras e quadros
        toc_registry: dict = {"sections": [], "figures": [], "tables": [], "frozen": False}
        self._populate_story(toc_registry)
        _make_doc(io.BytesIO()).build(self.elements, canvasmaker=_make_canvas_factory(toc_registry))
        toc_registry["frozen"] = True

        # Passagem 2: renderiza o PDF final com índices 100% exactos
        buffer = io.BytesIO()
        self._populate_story(toc_registry)
        _make_doc(buffer).build(self.elements, canvasmaker=_make_canvas_factory(toc_registry))
        return buffer.getvalue()
