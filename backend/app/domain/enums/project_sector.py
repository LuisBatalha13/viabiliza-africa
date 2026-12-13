from enum import Enum


class ProjectSector(str, Enum):
    """Setores económicos suportados (Primário, Secundário, Terciário & Infraestrutura Pública Africana)."""

    AGRICULTURE = "agriculture"
    LIVESTOCK = "livestock"
    FISHERIES = "fisheries"
    MINING = "mining"
    AGROINDUSTRY = "agroindustry"
    MANUFACTURING = "manufacturing"
    SERVICES = "services"
    ENERGY = "energy"
    CONSTRUCTION = "construction"
    ROADS_BRIDGES = "roads_bridges"
    PORTS_MARITIME = "ports_maritime"
    AIRPORTS = "airports"
    WATER_SANITATION = "water_sanitation"
    TOURISM = "tourism"
    TECHNOLOGY = "technology"
    HEALTH = "health"
    EDUCATION = "education"
    RETAIL = "retail"
    TRANSPORT = "transport"
    REAL_ESTATE = "real_estate"
    OTHER = "other"

    @classmethod
    def values(cls) -> list[str]:
        return [s.value for s in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    @property
    def label_pt(self) -> str:
        labels = {
            ProjectSector.AGRICULTURE: "Agricultura",
            ProjectSector.LIVESTOCK: "Pecuária",
            ProjectSector.FISHERIES: "Pescas & Aquacultura",
            ProjectSector.MINING: "Mineração",
            ProjectSector.AGROINDUSTRY: "Agroindústria",
            ProjectSector.MANUFACTURING: "Indústria",
            ProjectSector.SERVICES: "Serviços",
            ProjectSector.ENERGY: "Energia",
            ProjectSector.CONSTRUCTION: "Construção & Obras Públicas",
            ProjectSector.ROADS_BRIDGES: "Estradas, Pontes & Obras Viárias",
            ProjectSector.PORTS_MARITIME: "Portos & Terminais Marítimos",
            ProjectSector.AIRPORTS: "Aeroportos & Infraestrutura Aeronáutica",
            ProjectSector.WATER_SANITATION: "Água, Saneamento & Utilities",
            ProjectSector.TOURISM: "Turismo & Hotelaria",
            ProjectSector.TECHNOLOGY: "Tecnologia / Fintech",
            ProjectSector.HEALTH: "Saúde, Clínicas & Consultórios",
            ProjectSector.EDUCATION: "Educação & Universidades",
            ProjectSector.RETAIL: "Retalho & Comércio",
            ProjectSector.TRANSPORT: "Aviação, Transportes & Logística",
            ProjectSector.REAL_ESTATE: "Imobiliário",
            ProjectSector.OTHER: "Outro",
        }
        return labels.get(self, self.value)

    @property
    def label_en(self) -> str:
        labels = {
            ProjectSector.AGRICULTURE: "Agriculture",
            ProjectSector.LIVESTOCK: "Livestock",
            ProjectSector.FISHERIES: "Fisheries & Aquaculture",
            ProjectSector.MINING: "Mining",
            ProjectSector.AGROINDUSTRY: "Agro-industry",
            ProjectSector.MANUFACTURING: "Manufacturing",
            ProjectSector.SERVICES: "Services",
            ProjectSector.ENERGY: "Energy & Renewables",
            ProjectSector.CONSTRUCTION: "Construction & Public Works",
            ProjectSector.ROADS_BRIDGES: "Roads, Bridges & Highways",
            ProjectSector.PORTS_MARITIME: "Ports & Maritime Terminals",
            ProjectSector.AIRPORTS: "Airports & Aviation Infrastructure",
            ProjectSector.WATER_SANITATION: "Water, Sanitation & Utilities",
            ProjectSector.TOURISM: "Tourism & Hospitality",
            ProjectSector.TECHNOLOGY: "Technology & Fintech",
            ProjectSector.HEALTH: "Healthcare & Clinics",
            ProjectSector.EDUCATION: "Education & Universities",
            ProjectSector.RETAIL: "Retail & Commerce",
            ProjectSector.TRANSPORT: "Aviation, Transport & Logistics",
            ProjectSector.REAL_ESTATE: "Real Estate",
            ProjectSector.OTHER: "Other",
        }
        return labels.get(self, self.value)

    @property
    def label_fr(self) -> str:
        labels = {
            ProjectSector.AGRICULTURE: "Agriculture",
            ProjectSector.LIVESTOCK: "Élevage",
            ProjectSector.FISHERIES: "Pêche & Aquaculture",
            ProjectSector.MINING: "Mines & Extraction",
            ProjectSector.AGROINDUSTRY: "Agro-industrie",
            ProjectSector.MANUFACTURING: "Industrie manufacturière",
            ProjectSector.SERVICES: "Services",
            ProjectSector.ENERGY: "Énergie & Renouvelables",
            ProjectSector.CONSTRUCTION: "BTP & Construction",
            ProjectSector.ROADS_BRIDGES: "Routes, Ponts & Voiries",
            ProjectSector.PORTS_MARITIME: "Ports & Terminaux maritimes",
            ProjectSector.AIRPORTS: "Aéroports & Infrastructures aériennes",
            ProjectSector.WATER_SANITATION: "Eau, Assainissement & Services publics",
            ProjectSector.TOURISM: "Tourisme & Hôtellerie",
            ProjectSector.TECHNOLOGY: "Technologie / Fintech",
            ProjectSector.HEALTH: "Santé & Cliniques",
            ProjectSector.EDUCATION: "Éducation & Universités",
            ProjectSector.RETAIL: "Commerce & Distribution",
            ProjectSector.TRANSPORT: "Aviation, Transports & Logistique",
            ProjectSector.REAL_ESTATE: "Immobilier",
            ProjectSector.OTHER: "Autre",
        }
        return labels.get(self, self.value)

    def label(self, lang: str = "pt") -> str:
        code = (lang or "pt").strip().lower()
        if code.startswith("en"):
            return self.label_en
        if code.startswith("fr"):
            return self.label_fr
        return self.label_pt
