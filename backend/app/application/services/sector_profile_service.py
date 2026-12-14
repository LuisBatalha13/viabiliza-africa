"""Perfil setorial do projecto — combina módulo, catálogo, benchmarks e estado de implementação."""

from __future__ import annotations

from app.domain.catalog.bankable_manual import (
    ANGOLA_SADC_SCENARIOS,
    DIAGNOSTIC_QUESTIONS,
    DSCR_BANKABLE_TARGET,
    PRIVATE_DISCOUNT_RATE_RANGE,
    STANDARD_13_CHAPTERS,
    STANDARD_HORIZONS,
)
from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue
from app.domain.catalog.sector_item_catalog import SectorItemCatalog
from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
from app.domain.catalog.sector_modules import SectorModule, SectorModuleRegistry, SectorUseCase
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.repositories.analysis_repository import ISectorBenchmarkRepository


_MODULE_FR_MAP: dict[str, tuple[str, str]] = {
    "agri_tech": (
        "Agriculture Intelligente (AgriTech)",
        "Projets agricoles intégrant IoT, analyse des sols, modèles culturaux, irrigation et viabilité par campagne.",
    ),
    "industry_40": (
        "Industrie 4.0 (Manufacture)",
        "Capacité de production, coût unitaire, arbitrage faire ou faire-faire, maintenance et ESG industriel.",
    ),
    "infrastructure": (
        "Infrastructures (Énergie & Services Publics)",
        "Solaire, hydroélectricité, eau/assainissement, routes et télécommunications.",
    ),
    "mobility": (
        "Mobilité Urbaine & Logistique",
        "Flottes, VTC, logistique, terminaux et protection sociale des conducteurs.",
    ),
    "tourism": (
        "Tourisme & Hôtellerie",
        "Hôtels, parcs thématiques, écotourisme, événementiel et tourisme communautaire.",
    ),
    "healthcare": (
        "Santé, Cliniques & Diagnostic",
        "Cliniques, cabinets spécialisés, diagnostic, gestion hospitalière et gouvernance clinique.",
    ),
    "education": (
        "Éducation, Universités & Formation Professionnelle",
        "Universités, écoles, laboratoires de recherche, modèles de frais de scolarité et KPI d'employabilité.",
    ),
    "esg": (
        "ESG & Durabilité",
        "Couche transversale : carbone, SROI, gouvernance et certifications pour tous les secteurs.",
    ),
    "cross_sector": (
        "Transversal (Intégration Multisectorielle)",
        "Intégration inter-modules pour les projets multidisciplinaires.",
    ),
}


class SectorProfileService:
    def __init__(
        self,
        catalog: SectorItemCatalog,
        benchmark_repository: ISectorBenchmarkRepository,
    ) -> None:
        self._catalog = catalog
        self._benchmarks = benchmark_repository

    def build(self, *, sector: str, language: str = "pt", currency: str = "AOA", country: str = "AO") -> dict:
        lang = normalize_report_lang(language)
        primary, esg, related = SectorModuleRegistry.resolve(sector)

        catalog_items = self._catalog.to_preview(sector, country=country)
        benchmarks = self._benchmarks.find_by_sector(sector)
        bench_out = [
            {
                "key": b.metric_key,
                "label": b.metric_label,
                "value": float(b.average_value),
                "unit": b.unit,
            }
            for b in benchmarks
        ]

        automated = sum(1 for uc in primary.use_cases if uc.status == "automated")
        partial = sum(1 for uc in primary.use_cases if uc.status == "partial")
        planned = sum(1 for uc in primary.use_cases if uc.status == "planned")

        return {
            "sector": sector,
            "primary_module": self._module_dict(primary, lang),
            "esg_module": self._module_dict(esg, lang, include_all_sectors=True),
            "related_modules": [self._module_dict(m, lang) for m in related],
            "catalog": {
                "items_count": len(catalog_items),
                "items": catalog_items[:30],
                "has_more": len(catalog_items) > 30,
            },
            "benchmarks": bench_out,
            "coverage": {
                "automated": automated,
                "partial": partial,
                "planned": planned,
                "total_use_cases": len(primary.use_cases),
                "catalog_items": len(catalog_items),
                "benchmarks": len(bench_out),
            },
            "business_rules_summary": self._collect_rules(primary, esg, lang),
            "recommended_certifications": list(
                dict.fromkeys(
                    [*primary.certifications, *esg.certifications]
                )
            ),
            "operational_template": SectorTemplateRegistry.serialize(
                sector,
                currency=currency,
                language=lang,
                country=country,
            ),
            "sector_kpis": compute_sector_specific_kpis(sector, None, currency=currency, language=lang),
            "manual_architecture": {
                "chapters": list(STANDARD_13_CHAPTERS),
                "diagnostic_sections": DIAGNOSTIC_QUESTIONS,
                "angola_sadc_scenarios": list(ANGOLA_SADC_SCENARIOS.values()),
                "discount_rate_range_pct": list(PRIVATE_DISCOUNT_RATE_RANGE),
                "standard_horizons": list(STANDARD_HORIZONS),
                "dscr_bankable_target": DSCR_BANKABLE_TARGET,
            },
        }

    def _module_dict(
        self,
        module: SectorModule,
        lang: str,
        *,
        include_all_sectors: bool = False,
    ) -> dict:
        fr_name, fr_desc = _MODULE_FR_MAP.get(module.code, (None, None))
        return {
            "code": module.code,
            "name": trilingue(lang, module.name_pt, module.name_en, getattr(module, "name_fr", fr_name)),
            "description": trilingue(lang, module.description_pt, module.description_en, getattr(module, "description_fr", fr_desc)),
            "priority": module.priority,
            "sectors": list(module.sectors) if include_all_sectors or module.sectors else [],
            "kpis": list(trilingue(lang, module.kpis_pt, module.kpis_en, getattr(module, "kpis_fr", None))),
            "certifications": list(module.certifications),
            "use_cases": [self._uc_dict(uc, lang) for uc in module.use_cases],
        }

    def _uc_dict(self, uc: SectorUseCase, lang: str) -> dict:
        return {
            "code": uc.code,
            "title": trilingue(lang, uc.title_pt, uc.title_en, getattr(uc, "title_fr", None)),
            "status": uc.status,
            "business_rules": list(uc.business_rules),
            "outputs": list(trilingue(lang, uc.outputs_pt, uc.outputs_en, getattr(uc, "outputs_fr", None))),
        }

    def _collect_rules(
        self, primary: SectorModule, esg: SectorModule, lang: str
    ) -> list[str]:
        rules: list[str] = []
        for uc in (*primary.use_cases, *esg.use_cases):
            if uc.status in ("automated", "partial"):
                rules.extend(uc.business_rules)
        # dedupe preserving order
        seen: set[str] = set()
        out: list[str] = []
        for r in rules:
            if r not in seen:
                seen.add(r)
                out.append(r)
        return out[:12]
