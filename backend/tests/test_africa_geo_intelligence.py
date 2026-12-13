"""Testes Pan-Africanos de Geolocalização, Telemetria Real (Mercado/Energia/Água), Corredores & Sinergias."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.services.africa_geo_engine import (
    analyze_spatial_synergies_and_clusters,
    compute_nearest_corridor,
    compute_site_telemetry,
)
from app.infrastructure.geocoding.location_geocoder import LocationGeocoder


class AfricaGeoIntelligenceTests(unittest.TestCase):
    def test_pan_african_geocoder_covers_ao_sadc_east_west_north_africa(self) -> None:
        geocoder = LocationGeocoder()

        ao = geocoder.geocode(country_code="AO", province_code="benguela", municipality_code="lobito", allow_live_osm=False)
        self.assertEqual(ao.source, "ine")
        self.assertAlmostEqual(ao.latitude, -12.3644, places=2)

        za = geocoder.geocode(country_code="ZA", province_code="Gauteng", municipality_code="Johannesburg", allow_live_osm=False)
        self.assertEqual(za.source, "africa_hub")
        self.assertAlmostEqual(za.latitude, -26.2041, places=2)

        ke = geocoder.geocode(country_code="KE", province_code="Mombasa", municipality_code="Mombasa", allow_live_osm=False)
        self.assertEqual(ke.source, "africa_hub")
        self.assertAlmostEqual(ke.latitude, -4.0435, places=2)

        ng = geocoder.geocode(country_code="NG", province_code="Lagos", municipality_code="Lagos", allow_live_osm=False)
        self.assertEqual(ng.source, "africa_hub")
        self.assertAlmostEqual(ng.latitude, 6.5244, places=2)

        ma = geocoder.geocode(country_code="MA", province_code="Tanger", municipality_code="Tanger-Med", allow_live_osm=False)
        self.assertEqual(ma.source, "africa_hub")
        self.assertAlmostEqual(ma.latitude, 35.8861, places=2)

    def test_corridor_detection_lobito_optimal_50_to_100km_and_continental_corridors(self) -> None:
        # ~62 km a sul da linha férrea do Corredor do Lobito (faixa industrial óptima 25-100 km)
        lob = compute_nearest_corridor(-13.22, 14.60)
        self.assertEqual(lob["code"], "lobito_corridor")
        self.assertGreaterEqual(lob["distance_km"], 25.0)
        self.assertLessEqual(lob["distance_km"], 100.0)
        self.assertEqual(lob["band"], "optimal_industrial_25_100km")

        # Corredor de Maputo
        mp = compute_nearest_corridor(-25.85, 32.10)
        self.assertEqual(mp["code"], "maputo_corridor")

        # Corredor Norte África Oriental (Mombasa–Nairobi–Kampala)
        ea = compute_nearest_corridor(-2.10, 37.90)
        self.assertEqual(ea["code"], "northern_east_africa_corridor")

        # Corredor Costeiro Abidjan–Lagos (CEDEAO)
        wa = compute_nearest_corridor(5.75, 0.25)
        self.assertEqual(wa["code"], "abidjan_lagos_corridor")

    @patch("app.domain.services.africa_geo_engine._query_osm_overpass_facilities")
    @patch("app.domain.services.africa_geo_engine._query_osrm_road_route")
    def test_live_osrm_and_osm_overpass_site_telemetry(self, mock_osrm, mock_osm) -> None:
        mock_osrm.side_effect = [(34.6, 0.62), (78.4, 1.35)]
        mock_osm.return_value = {
            "elements_scanned": 12,
            "power": (4.2, "Subestação Biópio 60kV"),
            "water": (2.8, "Rio Catumbela"),
            "road": (1.4, "EN100"),
            "railway": (18.5, "Caminho de Ferro de Benguela"),
        }
        tel = compute_site_telemetry(latitude=-12.48, longitude=13.78, country_code="AO", query_live_apis=True)
        self.assertTrue(tel["osrm_live_verified"])
        self.assertTrue(tel["osm_live_verified"])
        self.assertEqual(tel["distance_to_market_km"], 34.6)
        self.assertEqual(tel["distance_to_power_grid_km"], 4.2)
        self.assertEqual(tel["power_facility_name"], "Subestação Biópio 60kV")
        self.assertEqual(tel["distance_to_water_km"], 2.8)
        self.assertEqual(tel["water_source_name"], "Rio Catumbela")
        self.assertEqual(tel["nearest_corridor"]["code"], "lobito_corridor")
        self.assertTrue(tel["has_power_near"])
        self.assertTrue(tel["has_water_near"])
        self.assertTrue(tel["has_road_near"])

    def test_spatial_synergies_and_real_time_geo_statistics(self) -> None:
        projects = [
            SimpleNamespace(
                id=uuid4(),
                name="Central Solar Biópio 25 MW",
                company_name="AngoSolar SA",
                country=Country.ANGOLA,
                company_province="benguela",
                company_municipality="lobito",
                sector=ProjectSector.ENERGY,
                status=ProjectStatus.APPROVED,
                vim_stage="implementar",
                currency=Currency.USD,
                investment_amount=Decimal("18000000"),
                company_latitude=Decimal("-12.4600"),
                company_longitude=Decimal("13.7200"),
                geocode_source="ine",
                bankable_dossier={},
                created_at=datetime.now(timezone.utc),
            ),
            SimpleNamespace(
                id=uuid4(),
                name="Fazenda Planalto Milho",
                company_name="AgroHuambo Lda",
                country=Country.ANGOLA,
                company_province="benguela",
                company_municipality="catumbela",
                sector=ProjectSector.AGRICULTURE,
                status=ProjectStatus.APPROVED,
                vim_stage="execucao",
                currency=Currency.AOA,
                investment_amount=Decimal("915000000"),
                company_latitude=Decimal("-12.5200"),
                company_longitude=Decimal("13.9500"),
                geocode_source="ine",
                bankable_dossier={},
                created_at=datetime.now(timezone.utc),
            ),
            SimpleNamespace(
                id=uuid4(),
                name="Plataforma Logística Mombasa",
                company_name="KenyaPort Logistics Ltd",
                country=Country.KENYA,
                company_province="Mombasa",
                company_municipality="Mombasa",
                sector=ProjectSector.TRANSPORT,
                status=ProjectStatus.DRAFT,
                vim_stage="analisar",
                currency=Currency.USD,
                investment_amount=Decimal("5500000"),
                company_latitude=Decimal("-4.0435"),
                company_longitude=Decimal("39.6682"),
                geocode_source="africa_hub",
                bankable_dossier={},
                created_at=datetime.now(timezone.utc),
            ),
        ]

        # Simular implantação de nova indústria moageira perto de Catumbela/Benguela (raio 100 km)
        res = analyze_spatial_synergies_and_clusters(
            projects=projects,
            target_lat=-12.50,
            target_lng=13.85,
            target_sector="manufacturing",
            radius_km=100.0,
        )
        self.assertEqual(res["summary"]["total_projects"], 3)
        self.assertEqual(res["summary"]["mapped_projects"], 3)
        self.assertEqual(res["summary"]["countries_active"], 2)
        # Deve detectar apenas os 2 projectos complementares em Benguela (não o do Quénia a >3000km)
        self.assertEqual(len(res["synergies"]), 2)
        synergy_names = {s["project_name"] for s in res["synergies"]}
        self.assertIn("Central Solar Biópio 25 MW", synergy_names)
        self.assertIn("Fazenda Planalto Milho", synergy_names)
        self.assertTrue(all(s["synergy_type"] == "complementary_value_chain" for s in res["synergies"]))
        self.assertGreaterEqual(len(res["by_corridor"]), 2)


if __name__ == "__main__":
    unittest.main()
