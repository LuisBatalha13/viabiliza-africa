"""Motor Geoespacial Pan-Africano ViabilizA+ (Telemetria Real, Corredores, Portos & Sinergias).

Calcula:
1. Distância exacta Haversine e distância real por estrada (OSRM, com fallback tortuosidade 1.28x)
   até ao Mercado Urbano e Porto Marítimo mais próximos em qualquer país de África.
2. Proximidade real a Infraestruturas (Rede Eléctrica/Subestações, Água/Rios, Estradas Principais,
   Ferrovias) via OpenStreetMap Overpass API.
3. Distância exacta ao eixo dos 12 Corredores Logísticos Pan-Africanos (ex.: Corredor do Lobito
   50–100 km zona industrial óptima, Maputo, Beira, Nacala, Trans-Kalahari, Mombasa, Abidjan-Lagos).
4. Motor de Sinergias & Complementaridade Espacial entre projectos implantados/aprovados num raio
   de 25–150 km (Energia <-> Indústria <-> Agricultura <-> Logística) + Estatísticas Geográficas.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any

import requests

from app.application.services import fx_service
from app.domain.catalog.africa_geo_catalog import (
    AFRICA_CORRIDORS,
    AFRICA_COUNTRY_HUBS,
    AFRICA_MARITIME_PORTS,
)

_EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * (math.sin(dlng / 2.0) ** 2)
    return 2.0 * _EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def _point_to_segment_km(lat: float, lng: float, a_lat: float, a_lng: float, b_lat: float, b_lng: float) -> float:
    """Projecção tangente local precisa em km até um segmento geográfico AB."""
    mid_lat_rad = math.radians((lat + a_lat + b_lat) / 3.0)
    kx = 111.320 * max(0.2, math.cos(mid_lat_rad))
    ky = 110.574

    px, py = lng * kx, lat * ky
    ax, ay = a_lng * kx, a_lat * ky
    bx, by = b_lng * kx, b_lat * ky

    abx, aby = bx - ax, by - ay
    ab_len_sq = abx * abx + aby * aby
    if ab_len_sq <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab_len_sq))
    cx, cy = ax + t * abx, ay + t * aby
    return math.hypot(px - cx, py - cy)


def point_to_polyline_km(lat: float, lng: float, points: list[tuple[float, float]]) -> float:
    if not points:
        return 9999.0
    if len(points) == 1:
        return haversine_km(lat, lng, points[0][0], points[0][1])
    best = 99999.0
    for i in range(len(points) - 1):
        d = _point_to_segment_km(lat, lng, points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])
        if d < best:
            best = d
    return best


def compute_nearest_corridor(lat: float, lng: float) -> dict[str, Any]:
    best_corridor: dict[str, Any] | None = None
    best_dist = 99999.0
    for cor in AFRICA_CORRIDORS:
        d = point_to_polyline_km(lat, lng, list(cor["points"]))
        if d < best_dist:
            best_dist = d
            best_corridor = cor

    if best_corridor is None:
        return {"code": "none", "name_pt": "Sem corredor mapeado", "distance_km": None, "band": "unknown"}

    dist_r = round(best_dist, 1)
    if dist_r <= 25.0:
        band = "direct_axis_0_25km"
        band_label = "Eixo Directo (< 25 km)"
        score = 98
    elif dist_r <= 100.0:
        band = "optimal_industrial_25_100km"
        band_label = "Faixa Industrial Óptima (25–100 km)"
        score = 88
    elif dist_r <= 250.0:
        band = "regional_catchment_100_250km"
        band_label = "Área de Influência Regional (100–250 km)"
        score = 68
    else:
        band = "hinterland_gt_250km"
        band_label = "Interior (> 250 km do corredor)"
        score = 42

    return {
        "code": best_corridor["code"],
        "name_pt": best_corridor["name_pt"],
        "name_en": best_corridor["name_en"],
        "mode": best_corridor["mode"],
        "distance_km": dist_r,
        "band": band,
        "band_label_pt": band_label,
        "corridor_score": score,
    }


def compute_nearest_market_and_port(lat: float, lng: float, country_code: str) -> tuple[dict[str, Any], dict[str, Any]]:
    cc = (country_code or "AO").upper().strip()
    hub = AFRICA_COUNTRY_HUBS.get(cc)
    markets = list((hub or {}).get("markets") or [])
    if not markets:
        # Procurar mercado mais próximo em toda a África se país não tiver lista local
        markets = [m for h in AFRICA_COUNTRY_HUBS.values() for m in (h.get("markets") or [])]

    best_m = markets[0]
    best_m_dist = 99999.0
    for m_name, m_lat, m_lng in markets:
        d = haversine_km(lat, lng, float(m_lat), float(m_lng))
        if d < best_m_dist:
            best_m_dist = d
            best_m = (m_name, m_lat, m_lng)

    # Porto marítimo mais próximo (prioridade nacional se o país tiver costa; senão melhor corredor oceânico SADC/África)
    country_ports = [p for p in AFRICA_MARITIME_PORTS if p["country"] == cc]
    port_pool = country_ports if country_ports else list(AFRICA_MARITIME_PORTS)
    best_p = min(port_pool, key=lambda p: haversine_km(lat, lng, float(p["lat"]), float(p["lng"])))
    best_p_global = min(AFRICA_MARITIME_PORTS, key=lambda p: haversine_km(lat, lng, float(p["lat"]), float(p["lng"])))
    chosen_port = (
        best_p_global
        if haversine_km(lat, lng, float(best_p_global["lat"]), float(best_p_global["lng"]))
        < haversine_km(lat, lng, float(best_p["lat"]), float(best_p["lng"])) * 0.75
        else best_p
    )
    port_dist = haversine_km(lat, lng, float(chosen_port["lat"]), float(chosen_port["lng"]))

    market_out = {
        "name": best_m[0],
        "lat": float(best_m[1]),
        "lng": float(best_m[2]),
        "geodesic_km": round(best_m_dist, 2),
    }
    port_out = {
        "code": chosen_port["code"],
        "name": chosen_port["name"],
        "country": chosen_port["country"],
        "lat": float(chosen_port["lat"]),
        "lng": float(chosen_port["lng"]),
        "geodesic_km": round(port_dist, 2),
    }
    return market_out, port_out


def _query_osrm_road_route(lat1: float, lng1: float, lat2: float, lng2: float, *, timeout: float = 3.5) -> tuple[float, float] | None:
    """Consulta rota rodoviária real OSRM (distância km, duração horas)."""
    if haversine_km(lat1, lng1, lat2, lng2) < 0.3:
        return 0.5, 0.05
    try:
        url = f"https://router.project-osrm.org/route/v1/driving/{lng1},{lat1};{lng2},{lat2}?overview=false"
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "ViabilizaAfrica-Geo/1.0"})
        if resp.status_code != 200:
            return None
        data = resp.json() or {}
        routes = data.get("routes") or []
        if not routes:
            return None
        dist_km = float(routes[0]["distance"]) / 1000.0
        dur_h = float(routes[0]["duration"]) / 3600.0
        return round(dist_km, 2), round(dur_h, 2)
    except Exception:
        return None


def _query_osm_overpass_facilities(lat: float, lng: float, *, radius_m: int = 25000, timeout: float = 5.0) -> dict[str, Any] | None:
    """Consulta ao vivo OpenStreetMap Overpass API por subestações/linhas de energia, rios, estradas e ferrovia."""
    query = (
        f"[out:json][timeout:4];("
        f"node(around:{radius_m},{lat},{lng})[\"power\"~\"substation|plant|generator\"];"
        f"way(around:{radius_m},{lat},{lng})[\"power\"~\"line|substation\"];"
        f"way(around:{radius_m},{lat},{lng})[\"waterway\"~\"river|canal\"];"
        f"node(around:{radius_m},{lat},{lng})[\"waterway\"=\"dam\"];"
        f"way(around:{radius_m},{lat},{lng})[\"highway\"~\"trunk|primary|secondary\"];"
        f"way(around:{radius_m},{lat},{lng})[\"railway\"=\"rail\"];"
        f");out center qt 80;"
    )
    try:
        resp = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            timeout=timeout,
            headers={"User-Agent": "ViabilizaAfrica-Geo/1.0"},
        )
        if resp.status_code != 200:
            return None
        elements = (resp.json() or {}).get("elements") or []
        nearest: dict[str, tuple[float, str | None]] = {}

        def _update(bucket: str, el: dict[str, Any], el_lat: float, el_lng: float) -> None:
            d = haversine_km(lat, lng, el_lat, el_lng)
            name = (el.get("tags") or {}).get("name")
            if bucket not in nearest or d < nearest[bucket][0]:
                nearest[bucket] = (round(d, 2), str(name) if name else None)

        for el in elements:
            tags = el.get("tags") or {}
            center = el.get("center") or {}
            el_lat = el.get("lat") if el.get("lat") is not None else center.get("lat")
            el_lng = el.get("lon") if el.get("lon") is not None else center.get("lon")
            if el_lat is None or el_lng is None:
                continue
            f_lat, f_lng = float(el_lat), float(el_lng)
            if "power" in tags:
                _update("power", el, f_lat, f_lng)
            if "waterway" in tags:
                _update("water", el, f_lat, f_lng)
            if "highway" in tags:
                _update("road", el, f_lat, f_lng)
            if "railway" in tags:
                _update("railway", el, f_lat, f_lng)

        return {
            "elements_scanned": len(elements),
            "power": nearest.get("power"),
            "water": nearest.get("water"),
            "road": nearest.get("road"),
            "railway": nearest.get("railway"),
        }
    except Exception:
        return None


def compute_site_telemetry(
    *,
    latitude: float,
    longitude: float,
    country_code: str = "AO",
    query_live_apis: bool = True,
) -> dict[str, Any]:
    """Calcula telemetria geoespacial real e auditável para qualquer coordenada em África."""
    lat = float(latitude)
    lng = float(longitude)
    cc = (country_code or "AO").upper().strip()

    market_hub, port_hub = compute_nearest_market_and_port(lat, lng, cc)
    corridor = compute_nearest_corridor(lat, lng)

    source_flags: list[str] = ["africa_geo_catalog"]

    # 1. Distância rodoviária real ao mercado & porto via OSRM (fallback geodésico × 1.28)
    osrm_market = _query_osrm_road_route(lat, lng, market_hub["lat"], market_hub["lng"]) if query_live_apis else None
    if osrm_market is not None:
        market_road_km, market_hours = osrm_market
        source_flags.append("osrm_routing")
    else:
        market_road_km = round(max(1.2, market_hub["geodesic_km"] * 1.28), 1)
        market_hours = round(max(0.15, market_road_km / 52.0), 2)

    osrm_port = _query_osrm_road_route(lat, lng, port_hub["lat"], port_hub["lng"]) if query_live_apis else None
    if osrm_port is not None:
        port_road_km, port_hours = osrm_port
    else:
        port_road_km = round(max(1.5, port_hub["geodesic_km"] * 1.28), 1)
        port_hours = round(max(0.2, port_road_km / 55.0), 2)

    # 2. Facilities reais via OpenStreetMap Overpass (Energia, Água, Estrada, Ferrovia)
    osm = _query_osm_overpass_facilities(lat, lng) if query_live_apis else None
    power_name: str | None = None
    water_name: str | None = None
    if osm is not None:
        source_flags.append("osm_overpass")
        dist_power = osm["power"][0] if osm.get("power") else None
        power_name = osm["power"][1] if osm.get("power") else None
        dist_water = osm["water"][0] if osm.get("water") else None
        water_name = osm["water"][1] if osm.get("water") else None
        dist_road = osm["road"][0] if osm.get("road") else None
        dist_rail = osm["railway"][0] if osm.get("railway") else corridor.get("distance_km")
    else:
        dist_power = None
        dist_water = None
        dist_road = None
        dist_rail = corridor.get("distance_km")

    has_power_near = (dist_power is not None and dist_power <= 15.0) or (market_road_km <= 20.0)
    has_water_near = (dist_water is not None and dist_water <= 12.0) or (market_road_km <= 25.0)
    has_road_near = (dist_road is not None and dist_road <= 8.0) or (market_road_km <= 30.0)

    recommendations: list[str] = []
    if dist_power is not None and dist_power > 12.0:
        recommendations.append(
            f"Rede eléctrica pública a {dist_power:.1f} km — incluir CAPEX solar híbrido / posto de transformação dedicado."
        )
    elif dist_power is not None:
        recommendations.append(f"Infraestrutura eléctrica detectada a {dist_power:.1f} km{f' ({power_name})' if power_name else ''}.")

    if corridor.get("distance_km") is not None and float(corridor["distance_km"]) <= 100.0:
        recommendations.append(
            f"Localização estratégica a {corridor['distance_km']:.1f} km do {corridor['name_pt']} ({corridor['band_label_pt']}) até ao {port_hub['name']}."
        )

    return {
        "latitude": round(lat, 6),
        "longitude": round(lng, 6),
        "country": cc,
        "nearest_market": market_hub["name"],
        "distance_to_market_km": market_road_km,
        "avg_transport_time_hours": market_hours,
        "nearest_port": {
            **port_hub,
            "road_distance_km": port_road_km,
            "road_hours": port_hours,
        },
        "nearest_corridor": corridor,
        "distance_to_power_grid_km": dist_power,
        "power_facility_name": power_name,
        "distance_to_water_km": dist_water,
        "water_source_name": water_name,
        "distance_to_road_km": dist_road,
        "distance_to_railway_km": dist_rail,
        "has_power_near": has_power_near,
        "has_water_near": has_water_near,
        "has_road_near": has_road_near,
        "telemetry_sources": source_flags,
        "osm_live_verified": osm is not None,
        "osrm_live_verified": osrm_market is not None,
        "recommendations": recommendations,
        "measured_at": datetime.now(timezone.utc).isoformat(),
    }


# Grafo de complementaridade industrial pan-africano
_COMPLEMENTARY_MATRIX: dict[str, dict[str, str]] = {
    "energy": {
        "manufacturing": "Fornecimento directo de energia (PPA / Mini-Rede) para redução de OPEX fabril",
        "agroindustry": "Energia firme para processamento agro-industrial e frio",
        "mining": "Energia firme para extracção e processamento mineral",
        "agriculture": "Energia para sistemas de irrigação e câmaras frias agrícolas",
        "transport": "Alimentação de centros logísticos e cadeia de frio",
        "logistics": "Alimentação de centros logísticos e cadeia de frio",
        "technology": "Energia redundante para datacenters / infraestruturas cloud",
        "water_sanitation": "Alimentação energética para estações de bombagem e dessalinização",
    },
    "agriculture": {
        "manufacturing": "Abastecimento de matéria-prima agro-alimentar (moagem, processamento, embalamento)",
        "agroindustry": "Fornecimento contínuo de produção agrícola para transformação industrial",
        "transport": "Consolidação de carga agrícola e armazenagem refrigerada para exportação",
        "logistics": "Consolidação de carga agrícola e armazenagem refrigerada para exportação",
        "retail": "Fornecimento directo para distribuição grossista e retalho",
    },
    "agroindustry": {
        "energy": "Âncora industrial consumidora de energia eléctrica e vapor",
        "agriculture": "Compra garantida (offtaker) da produção agrícola regional",
        "transport": "Carga agro-processada regular para corredores logísticos e portos",
    },
    "manufacturing": {
        "energy": "Âncora industrial consumidora de energia eléctrica estável",
        "agriculture": "Transformação e agregação de valor à produção agrícola local",
        "transport": "Carga industrial regular para escoamento ferroviário/portuário",
        "logistics": "Carga industrial regular para escoamento ferroviário/portuário",
        "construction": "Fornecimento de materiais e insumos construtivos locais",
        "water_sanitation": "Consumo técnico de água tratada industrial",
    },
    "transport": {
        "manufacturing": "Escoamento eficiente rumo ao corredor e porto marítimo",
        "agroindustry": "Escoamento refrigerado e intermodal de produtos transformados",
        "agriculture": "Cadeia de frio e transporte interprovincial/transfronteiriço",
        "mining": "Logística pesada de exportação de concentrados e insumos",
    },
    "logistics": {
        "manufacturing": "Escoamento eficiente rumo ao corredor e porto marítimo",
        "agriculture": "Cadeia de frio e transporte interprovincial/transfronteiriço",
        "mining": "Logística pesada de exportação de concentrados e insumos",
    },
    "mining": {
        "energy": "Grande consumidor âncora para projectos solares/híbridos",
        "transport": "Complementaridade de carga no corredor ferroviário até ao porto",
        "logistics": "Complementaridade de carga no corredor ferroviário até ao porto",
    },
    "water_sanitation": {
        "manufacturing": "Fornecimento de água industrial tratada e reutilização",
        "agriculture": "Abastecimento hídrico tratado para irrigação e processamento",
        "energy": "Cliente âncora para geração fotovoltaica dedicada",
    },
    "construction": {
        "manufacturing": "Sinergia com fábricas de cimento, blocos e estruturas metálicas",
        "real_estate": "Fornecimento de obra e materiais estruturais",
    },
}


def analyze_spatial_synergies_and_clusters(
    *,
    projects: list[Any],
    target_lat: float | None = None,
    target_lng: float | None = None,
    target_sector: str = "manufacturing",
    radius_km: float = 120.0,
) -> dict[str, Any]:
    """Calcula estatísticas espaciais em tempo real sobre os projectos e detecta sinergias por raio."""
    mapped: list[dict[str, Any]] = []
    by_country: dict[str, dict[str, Any]] = {}
    by_sector: dict[str, int] = {}
    by_corridor: dict[str, dict[str, Any]] = {}
    total_usd = 0.0

    for p in projects:
        raw_lat = getattr(p, "company_latitude", None)
        raw_lng = getattr(p, "company_longitude", None)
        cc = p.country.value if hasattr(p.country, "value") else str(p.country)
        sec = p.sector.value if hasattr(p.sector, "value") else str(p.sector)
        ccy = p.currency.value if hasattr(p.currency, "value") else str(p.currency)
        status_val = p.status.value if hasattr(p.status, "value") else str(p.status)
        inv_local = float(getattr(p, "investment_amount", 0) or 0)
        inv_usd = round(fx_service.convert_amount(inv_local, ccy, "USD"), 2)
        total_usd += inv_usd

        by_sector[sec] = by_sector.get(sec, 0) + 1
        c_bucket = by_country.setdefault(
            cc,
            {"country": cc, "projects_count": 0, "mapped_count": 0, "total_investment_usd": 0.0},
        )
        c_bucket["projects_count"] += 1
        c_bucket["total_investment_usd"] = round(c_bucket["total_investment_usd"] + inv_usd, 2)

        if raw_lat is None or raw_lng is None:
            continue
        lat, lng = float(raw_lat), float(raw_lng)
        c_bucket["mapped_count"] += 1

        corridor = compute_nearest_corridor(lat, lng)
        cor_code = str(corridor.get("code") or "none")
        if corridor.get("distance_km") is not None and float(corridor["distance_km"]) <= 150.0:
            cb = by_corridor.setdefault(
                cor_code,
                {
                    "corridor_code": cor_code,
                    "corridor_name": corridor["name_pt"],
                    "projects_within_150km": 0,
                    "total_investment_usd": 0.0,
                },
            )
            cb["projects_within_150km"] += 1
            cb["total_investment_usd"] = round(cb["total_investment_usd"] + inv_usd, 2)

        mapped.append(
            {
                "id": str(p.id),
                "name": p.name,
                "company_name": p.company_name,
                "country": cc,
                "province": p.company_province,
                "municipality": p.company_municipality,
                "sector": sec,
                "status": status_val,
                "vim_stage": getattr(p, "vim_stage", "analisar"),
                "currency": ccy,
                "investment_amount": inv_local,
                "investment_usd": inv_usd,
                "latitude": lat,
                "longitude": lng,
                "geocode_source": getattr(p, "geocode_source", None),
                "nearest_corridor": corridor,
                "geo_telemetry": (p.bankable_dossier or {}).get("geo_telemetry") if isinstance(getattr(p, "bankable_dossier", None), dict) else None,
            }
        )

    synergies: list[dict[str, Any]] = []
    if target_lat is not None and target_lng is not None:
        sec_clean = (target_sector or "manufacturing").lower().strip()
        comp_rules = _COMPLEMENTARY_MATRIX.get(sec_clean, {})
        for mp in mapped:
            d_km = round(haversine_km(float(target_lat), float(target_lng), mp["latitude"], mp["longitude"]), 1)
            if d_km <= float(radius_km):
                m_sec = mp["sector"]
                reason = comp_rules.get(m_sec) or _COMPLEMENTARY_MATRIX.get(m_sec, {}).get(sec_clean)
                if reason or m_sec == sec_clean:
                    synergies.append(
                        {
                            "project_id": mp["id"],
                            "project_name": mp["name"],
                            "sector": m_sec,
                            "country": mp["country"],
                            "status": mp["status"],
                            "investment_usd": mp["investment_usd"],
                            "distance_km": d_km,
                            "synergy_type": "complementary_value_chain" if reason else "same_sector_cluster",
                            "synergy_reason": reason or f"Cluster sectorial próximo ({m_sec}) para partilha de fornecedores e escala.",
                        }
                    )
        synergies.sort(key=lambda x: (0 if x["synergy_type"] == "complementary_value_chain" else 1, x["distance_km"]))

    return {
        "summary": {
            "total_projects": len(projects),
            "mapped_projects": len(mapped),
            "countries_active": len(by_country),
            "total_investment_usd": round(total_usd, 2),
        },
        "by_country": sorted(by_country.values(), key=lambda x: -x["total_investment_usd"]),
        "by_sector": by_sector,
        "by_corridor": sorted(by_corridor.values(), key=lambda x: -x["projects_within_150km"]),
        "projects": mapped,
        "synergies": synergies[:20],
    }
