from uuid import UUID

from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.sector_profile_service import SectorProfileService
from app.domain.catalog.sadc_sector_intelligence import classify_country_sector


class GetSectorProfileUseCase:
    """Perfil setorial do projecto (módulo, UCs, catálogo, benchmarks)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        sector_profile_service: SectorProfileService,
    ) -> None:
        self._ctx = context_resolver
        self._profiles = sector_profile_service

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        language: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        lang = language or "pt"
        profile = self._profiles.build(
            sector=ctx.project.sector.value,
            language=lang,
            currency=ctx.project.currency.value,
            country=ctx.project.country.value,
        )
        profile["project_id"] = str(project_id)
        profile["project_name"] = ctx.project.name
        profile["country"] = ctx.project.country.value
        profile["sadc_classification"] = classify_country_sector(
            ctx.project.country.value, ctx.project.sector.value
        )
        return profile
