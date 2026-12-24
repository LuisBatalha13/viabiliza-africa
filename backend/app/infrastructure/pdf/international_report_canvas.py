"""Canvas numerado e âncoras ReportLab do Relatório Internacional VUIFF v1.0."""

from __future__ import annotations

from datetime import datetime

from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.infrastructure.pdf.editorial_layouts import (
    draw_inner_guard_background,
    draw_pareto_back_cover_background,
    draw_pareto_cover_background,
)
from app.infrastructure.pdf.report_themes import (
    ReportTheme,
    draw_page_chrome,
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
