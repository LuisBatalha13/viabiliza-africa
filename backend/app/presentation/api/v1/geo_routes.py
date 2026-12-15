"""Rotas REST do ViabilizA+ Geo-Intelligence Hub Pan-Africano (Telemetria, Corredores & Sinergias)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.catalog.africa_geo_catalog import (
    AFRICA_CORRIDORS,
    AFRICA_COUNTRY_HUBS,
    AFRICA_MARITIME_PORTS,
)
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.repositories.project_repository import ProjectFilters
from app.domain.services.africa_geo_engine import (
    analyze_spatial_synergies_and_clusters,
    compute_site_telemetry,
)
from app.presentation.api.input_parsers import parse_float_param
from app.presentation.decorators.rbac import require_auth

geo_bp = Blueprint("geo", __name__, url_prefix="/api/v1/geo")


def _load_accessible_projects(container: Container, *, user_id: UUID, role: UserRole) -> list[Any]:
    if role == UserRole.ADMIN:
        return container.project_repository.find_all(ProjectFilters(), limit=400, offset=0)

    owned = container.project_repository.find_all(ProjectFilters(owner_id=user_id), limit=250, offset=0)
    by_id = {p.id: p for p in owned}
    for sh in container.project_share_repository.find_shares_for_user(user_id):
        if sh.project_id not in by_id:
            proj = container.project_repository.find_by_id(sh.project_id)
            if proj and not proj.is_deleted:
                by_id[proj.id] = proj
    return list(by_id.values())


@geo_bp.get("/catalog")
@require_auth
def get_africa_geo_catalog():
    """Catálogo pan-africano de 29 países, 24 portos marítimos e 12 corredores logísticos."""
    return jsonify(
        {
            "countries": AFRICA_COUNTRY_HUBS,
            "ports": list(AFRICA_MARITIME_PORTS),
            "corridors": [
                {**c, "points": [list(pt) for pt in c["points"]]}
                for c in AFRICA_CORRIDORS
            ],
        }
    ), 200


@geo_bp.post("/telemetry")
@require_auth
def measure_site_telemetry():
    """Mede distâncias reais ao Mercado, Rede Eléctrica, Água, Estrada, Porto & Corredor + sinergias."""
    body = request.get_json(silent=True) or {}
    raw_lat = body["latitude"] if "latitude" in body else body.get("lat")
    raw_lng = body["longitude"] if "longitude" in body else body.get("lng")
    if raw_lat is None or raw_lng is None:
        raise ValidationError("Informe `latitude` e `longitude` numéricas válidas.")
    lat = parse_float_param(raw_lat, "latitude", min_val=-90.0, max_val=90.0)
    lng = parse_float_param(raw_lng, "longitude", min_val=-180.0, max_val=180.0)
    assert lat is not None and lng is not None

    cc = str(body.get("country") or "AO").upper().strip()
    live = bool(body.get("include_live_osm", True))
    radius_km = parse_float_param(body.get("radius_km"), "radius_km", default=120.0, min_val=5.0, max_val=500.0) or 120.0
    target_sector = str(body.get("sector") or body.get("target_sector") or "manufacturing")

    telemetry = compute_site_telemetry(
        latitude=lat,
        longitude=lng,
        country_code=cc,
        query_live_osm=live,
    )

    container: Container = geo_bp.container  # type: ignore[attr-defined]
    projects = _load_accessible_projects(container, user_id=g.current_user.id, role=g.current_user.role)
    clusters = analyze_spatial_synergies_and_clusters(
        projects=projects,
        target_lat=lat,
        target_lng=lng,
        target_sector=target_sector,
        radius_km=radius_km,
    )
    return jsonify({**telemetry, "synergies": clusters["synergies"]}), 200


@geo_bp.get("/portfolio")
@require_auth
def get_geo_portfolio():
    """Mapa e estatísticas geográficas em tempo real de todos os projectos em África."""
    container: Container = geo_bp.container  # type: ignore[attr-defined]
    projects = _load_accessible_projects(container, user_id=g.current_user.id, role=g.current_user.role)
    data = analyze_spatial_synergies_and_clusters(projects=projects)
    return jsonify(
        {
            **data,
            "countries_catalog": AFRICA_COUNTRY_HUBS,
            "ports": list(AFRICA_MARITIME_PORTS),
            "corridors": [
                {**c, "points": [list(pt) for pt in c["points"]]}
                for c in AFRICA_CORRIDORS
            ],
        }
    ), 200


@geo_bp.post("/synergies")
@require_auth
def analyze_site_synergies():
    """Simulador de complementaridade espacial ('E se implantar Central/Indústria/Fazenda aqui?')."""
    body = request.get_json(silent=True) or {}
    raw_lat = body["latitude"] if "latitude" in body else body.get("lat")
    raw_lng = body["longitude"] if "longitude" in body else body.get("lng")
    if raw_lat is None or raw_lng is None:
        raise ValidationError("Informe `latitude` e `longitude` numéricas válidas.")
    lat = parse_float_param(raw_lat, "latitude", min_val=-90.0, max_val=90.0)
    lng = parse_float_param(raw_lng, "longitude", min_val=-180.0, max_val=180.0)
    assert lat is not None and lng is not None

    cc = str(body.get("country") or "AO").upper().strip()
    target_sector = str(body.get("sector") or body.get("target_sector") or "manufacturing")
    radius_km = parse_float_param(body.get("radius_km"), "radius_km", default=120.0, min_val=10.0, max_val=500.0) or 120.0
    live = bool(body.get("include_live_osm", True))

    telemetry = compute_site_telemetry(latitude=lat, longitude=lng, country_code=cc, query_live_osm=live)
    container: Container = geo_bp.container  # type: ignore[attr-defined]
    projects = _load_accessible_projects(container, user_id=g.current_user.id, role=g.current_user.role)
    clusters = analyze_spatial_synergies_and_clusters(
        projects=projects,
        target_lat=lat,
        target_lng=lng,
        target_sector=target_sector,
        radius_km=radius_km,
    )
    syns = clusters["synergies"]
    comp_count = sum(1 for s in syns if s["synergy_type"] == "complementary_value_chain")
    corridor_score = int((telemetry.get("nearest_corridor") or {}).get("corridor_score") or 50)
    infra_bonus = (12 if telemetry.get("has_power_near") else 0) + (8 if telemetry.get("has_road_near") else 0) + (5 if telemetry.get("has_water_near") else 0)
    suitability_score = min(99, round(0.45 * corridor_score + min(30, comp_count * 12) + infra_bonus))

    return jsonify(
        {
            "suitability_score": suitability_score,
            "target_sector": target_sector,
            "radius_km": radius_km,
            "telemetry": telemetry,
            "synergies": syns,
            "summary": clusters["summary"],
        }
    ), 200
