from enum import Enum


class ReportType(str, Enum):
    INTERNATIONAL = "international"
    ACADEMIC = "academic"
    WORLD_BANK = "world_bank"
    IFC = "ifc"
    AFDB = "afdb"
    ADB = "adb"
    UNIDO = "unido"
    MIT = "mit"
    BFA = "bfa"
    BDA = "bda"
    FADA = "fada"

    @classmethod
    def values(cls) -> list[str]:
        return [t.value for t in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    @classmethod
    def institutional_values(cls) -> tuple[str, ...]:
        return ("world_bank", "ifc", "afdb", "adb", "unido", "mit")

    def is_institutional_model(self) -> bool:
        return self.value in self.institutional_values()

    def label(self, language: str = "pt") -> str:
        lcode = (language or "pt").strip().lower()
        if lcode == "fr":
            return {
                ReportType.INTERNATIONAL: "Rapport Viabiliza+Africa (VUIFF v1.0)",
                ReportType.ACADEMIC: "Rapport Académique & Universitaire (Didactique)",
                ReportType.WORLD_BANK: "Module Banque Mondiale (PPP & Infrastructures)",
                ReportType.IFC: "Module SFI / IFC (Financement de Projet & PS1–PS8)",
                ReportType.AFDB: "Module BAD / AfDB (Développement Africain — High 5s)",
                ReportType.ADB: "Module BAD Asie / CBA & Prix Fictifs",
                ReportType.UNIDO: "Module ONUDI / UNIDO (COMFAR III & Industrie PME)",
                ReportType.MIT: "Module MIT (Modélisation Académique & Options Réelles)",
                ReportType.BFA: "Rapport BFA (Avis BNA 10/2020)",
                ReportType.BDA: "Formulaire Officiel BDA (EVTEF)",
                ReportType.FADA: "Rapport Agricole Officiel FADA",
            }[self]
        if lcode == "en":
            return {
                ReportType.INTERNATIONAL: "Viabiliza+Africa Report (VUIFF v1.0)",
                ReportType.ACADEMIC: "Academic & University Report (Didactic)",
                ReportType.WORLD_BANK: "World Bank Module (PPP & Infrastructure)",
                ReportType.IFC: "IFC Module (Project Finance, PE & PS1–PS8)",
                ReportType.AFDB: "AfDB Module (African Development — High 5s)",
                ReportType.ADB: "ADB Module (Economic Analysis CBA & Shadow Pricing)",
                ReportType.UNIDO: "UNIDO Module (COMFAR III & IPPA Industrial)",
                ReportType.MIT: "MIT Module (Academic Modelling & Real Options)",
                ReportType.BFA: "BFA Report (BNA Notice 10/2020)",
                ReportType.BDA: "BDA Official EVTEF Form",
                ReportType.FADA: "FADA Official Agricultural Report",
            }[self]
        return {
            ReportType.INTERNATIONAL: "Relatório Viabiliza+Africa (VUIFF v1.0)",
            ReportType.ACADEMIC: "Relatório Académico & Universitário (Didáctico)",
            ReportType.WORLD_BANK: "Módulo Banco Mundial (World Bank — PPP & Infraestruturas)",
            ReportType.IFC: "Módulo IFC (Project Finance, Private Equity & PS1–PS8)",
            ReportType.AFDB: "Módulo AfDB / BAD (Desenvolvimento África — High 5s)",
            ReportType.ADB: "Módulo ADB (Análise Económica CBA & Shadow Pricing)",
            ReportType.UNIDO: "Módulo UNIDO (COMFAR III & IPPA Industrial / PME)",
            ReportType.MIT: "Módulo MIT (Modelagem Académica & Opções Reais)",
            ReportType.BFA: "Relatório BFA (Aviso BNA 10/2020)",
            ReportType.BDA: "Formulário BDA",
            ReportType.FADA: "Relatório Oficial FADA (Desenvolvimento Agrário)",
        }[self]
