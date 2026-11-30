from enum import Enum


class PromoterType(str, Enum):
    """Perfil institucional do promotor do projecto (Privado, Governo, PPP, Universidade, ONG/DFI)."""

    PRIVATE_CORPORATE = "private_corporate"
    GOVERNMENT_PUBLIC = "government_public"
    PPP_CONCESSION = "ppp_concession"
    UNIVERSITY_ACADEMIC = "university_academic"
    NGO_DFI = "ngo_dfi"

    @classmethod
    def values(cls) -> list[str]:
        return [t.value for t in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    @property
    def label_pt(self) -> str:
        return {
            PromoterType.PRIVATE_CORPORATE: "Empresa Privada / Sociedade Comercial",
            PromoterType.GOVERNMENT_PUBLIC: "Governo / Ministério / Município / Entidade Pública",
            PromoterType.PPP_CONCESSION: "Parceria Público-Privada (PPP) / Concessionária SPV",
            PromoterType.UNIVERSITY_ACADEMIC: "Universidade / Instituto Superior / Centro Investigação",
            PromoterType.NGO_DFI: "ONG / Cooperativa / Agência DFI",
        }[self]

    @property
    def label_en(self) -> str:
        return {
            PromoterType.PRIVATE_CORPORATE: "Private Corporate / Commercial Company",
            PromoterType.GOVERNMENT_PUBLIC: "Government / Ministry / Municipality / SOE",
            PromoterType.PPP_CONCESSION: "Public-Private Partnership (PPP) / SPV Concession",
            PromoterType.UNIVERSITY_ACADEMIC: "University / Business School / Research Institute",
            PromoterType.NGO_DFI: "NGO / Cooperative / DFI Agency",
        }[self]
