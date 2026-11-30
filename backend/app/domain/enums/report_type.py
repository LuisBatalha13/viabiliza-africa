from enum import Enum


class ReportType(str, Enum):
    INTERNATIONAL = "international"
    ACADEMIC = "academic"
    BFA = "bfa"
    BDA = "bda"
    FADA = "fada"

    @classmethod
    def values(cls) -> list[str]:
        return [t.value for t in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    def label(self) -> str:
        return {
            ReportType.INTERNATIONAL: "Relatório Viabiliza+Africa (VUIFF v1.0)",
            ReportType.ACADEMIC: "Relatório Académico & Universitário (Didáctico)",
            ReportType.BFA: "Relatório BFA (Aviso BNA 10/2020)",
            ReportType.BDA: "Formulário BDA",
            ReportType.FADA: "Relatório Oficial FADA (Desenvolvimento Agrário)",
        }[self]
