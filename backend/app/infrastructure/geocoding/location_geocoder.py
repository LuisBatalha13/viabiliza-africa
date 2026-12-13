"""Geocodificação Pan-Africana (Google Maps + OpenStreetMap Nominatim + INE AO + Hubs SADC/África)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import unicodedata
import urllib.parse
import urllib.request

from app.domain.catalog.africa_geo_catalog import AFRICA_COUNTRY_HUBS
from app.domain.catalog.angola_admin_divisions import resolve_location

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GeocodeResult:
    latitude: float
    longitude: float
    formatted_address: str
    source: str  # google_maps | osm_nominatim | ine | africa_hub
    verified: bool


def _norm(val: str | None) -> str:
    txt = str(val or "").strip().lower()
    return "".join(ch for ch in unicodedata.normalize("NFD", txt) if unicodedata.category(ch) != "Mn")


class LocationGeocoder:
    """Valida e geocodifica localizações em toda a África (Google Maps -> OSM Nominatim -> Catálogos)."""

    def __init__(self, *, google_maps_api_key: str | None = None) -> None:
        self._api_key = (google_maps_api_key or "").strip()

    def geocode(
        self,
        *,
        country_code: str = "AO",
        province_code: str = "",
        municipality_code: str = "",
        address: str | None = None,
        allow_live_osm: bool = True,
    ) -> GeocodeResult:
        cc = (country_code or "AO").upper().strip()
        hub = AFRICA_COUNTRY_HUBS.get(cc)
        country_name = str((hub or {}).get("name_pt") or cc)

        if cc == "AO":
            resolved = resolve_location(province_code, municipality_code)
            if resolved is None:
                raise ValueError("Província ou município inválido segundo o catálogo INE")
            municipality, province = resolved
            prov_label = province.label
            mun_label = municipality.label
            fallback_lat, fallback_lng = municipality.latitude, municipality.longitude
            fallback_source = "ine"
        else:
            prov_label = (province_code or "").strip()
            mun_label = (municipality_code or "").strip()
            if not prov_label and not mun_label and not (address and address.strip()):
                raise ValueError("Informe província/estado ou cidade para localizar o projecto")
            fallback_lat, fallback_lng = self._resolve_africa_hub_coords(cc, prov_label, mun_label)
            fallback_source = "africa_hub"

        query_parts = [
            address.strip() if address and address.strip() else None,
            mun_label or None,
            prov_label or None,
            country_name,
        ]
        query = ", ".join(p for p in query_parts if p)

        # 1. Google Geocoding API (se chave configurada)
        if self._api_key:
            google = self._try_google(query, region=cc.lower())
            if google is not None:
                return google

        # 2. OpenStreetMap Nominatim gratuito (pan-africano, apenas quando endereço/cidade precisa resolução fina)
        if allow_live_osm:
            osm = self._try_nominatim(query, country_code=cc)
            if osm is not None:
                return osm

        # 3. Fallback determinístico INE (Angola) ou Catálogo de Polos Africanos
        formatted = query if address else ", ".join(p for p in (mun_label, prov_label, country_name) if p)
        return GeocodeResult(
            latitude=fallback_lat,
            longitude=fallback_lng,
            formatted_address=formatted,
            source=fallback_source,
            verified=True,
        )

    @staticmethod
    def _resolve_africa_hub_coords(cc: str, province: str, city: str) -> tuple[float, float]:
        hub = AFRICA_COUNTRY_HUBS.get(cc)
        if not hub:
            return (-1.2921, 36.8219)  # fallback central continental
        target_tokens = [_norm(city), _norm(province)]
        for m_name, lat, lng in hub.get("markets") or []:
            nm = _norm(m_name)
            if any(tok and (tok in nm or nm in tok) for tok in target_tokens):
                return float(lat), float(lng)
        markets = hub.get("markets") or []
        if markets:
            return float(markets[0][1]), float(markets[0][2])
        center = hub.get("center") or (0.0, 20.0)
        return float(center[0]), float(center[1])

    def _try_google(self, query: str, *, region: str = "ao") -> GeocodeResult | None:
        try:
            params = urllib.parse.urlencode(
                {"address": query, "key": self._api_key, "region": region}
            )
            url = f"https://maps.googleapis.com/maps/api/geocode/json?{params}"
            with urllib.request.urlopen(url, timeout=6) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("status") != "OK":
                logger.warning("Google Geocoding status: %s", payload.get("status"))
                return None
            result = payload["results"][0]
            location = result["geometry"]["location"]
            return GeocodeResult(
                latitude=float(location["lat"]),
                longitude=float(location["lng"]),
                formatted_address=result.get("formatted_address", query),
                source="google_maps",
                verified=True,
            )
        except Exception as exc:
            logger.warning("Google Geocoding falhou: %s", exc)
            return None

    def _try_nominatim(self, query: str, *, country_code: str) -> GeocodeResult | None:
        try:
            params = urllib.parse.urlencode(
                {
                    "q": query,
                    "format": "jsonv2",
                    "limit": 1,
                    "countrycodes": country_code.lower(),
                }
            )
            url = f"https://nominatim.openstreetmap.org/search?{params}"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "ViabilizaAfrica-GeoIntelligence/1.0 (contact@viabiliza-africa.com)"},
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                rows = json.loads(response.read().decode("utf-8"))
            if not isinstance(rows, list) or not rows:
                return None
            top = rows[0]
            return GeocodeResult(
                latitude=round(float(top["lat"]), 6),
                longitude=round(float(top["lon"]), 6),
                formatted_address=str(top.get("display_name") or query),
                source="osm_nominatim",
                verified=True,
            )
        except Exception as exc:
            logger.info("Nominatim OSM indisponível (%s); usando catálogo regional.", exc)
            return None
