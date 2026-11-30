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

    def label(self) -> str:
        return {
            ReportType.INTERNATIONAL: "Relatório Viabiliza+Africa (VUIFF v1.0)",
            ReportType.ACADEMIC: "Relatório Académico & Universitário (Didáctico)",
            ReportType.WORLD_BANK: "Banco Mundial (World Bank — PPP & Infraestruturas)",
            ReportType.IFC: "IFC (Project Finance, Private Equity & PS1–PS8)",
            ReportType.AFDB: "AfDB / BAD (Desenvolvimento África — High 5s)",
            ReportType.ADB: "ADB (Análise Económica CBA & Shadow Pricing)",
            ReportType.UNIDO: "UNIDO (COMFAR Projetos Industriais & PME)",
            ReportType.MIT: "MIT (Modelagem Académica & Opções Reais)",
            ReportType.BFA: "Relatório BFA (Aviso BNA 10/2020)",
            ReportType.BDA: "Formulário BDA",
            ReportType.FADA: "Relatório Oficial FADA (Desenvolvimento Agrário)",
        }[self]
