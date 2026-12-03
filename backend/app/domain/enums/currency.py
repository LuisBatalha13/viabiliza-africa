from enum import Enum


class Currency(str, Enum):
    """Moedas suportadas para estudos de viabilidade pan-africanos e internacionais."""

    USD = "USD"
    EUR = "EUR"
    AOA = "AOA"
    ZAR = "ZAR"
    NGN = "NGN"
    KES = "KES"
    GHS = "GHS"
    MZN = "MZN"
    TZS = "TZS"
    XOF = "XOF"
    XAF = "XAF"
    EGP = "EGP"
    MAD = "MAD"
    ETB = "ETB"
    BWP = "BWP"
    NAD = "NAD"
    RWF = "RWF"
    UGX = "UGX"
    ZMW = "ZMW"
    CDF = "CDF"
    ZWG = "ZWG"
    MGA = "MGA"
    MWK = "MWK"
    MUR = "MUR"
    SZL = "SZL"
    LSL = "LSL"
    SCR = "SCR"
    KMF = "KMF"
    CVE = "CVE"

    @classmethod
    def values(cls) -> list[str]:
        return [c.value for c in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value.upper() in cls.values()
