"""Tipos de financiamento bancário para projectos."""

from enum import Enum


class FinancingType(str, Enum):
    INVESTMENT_CREDIT = "investment_credit"
    CREDIT_LINE = "credit_line"
    LEASING = "leasing"
    MIXED = "mixed"
    GRANT = "grant"

    @classmethod
    def values(cls) -> list[str]:
        return [m.value for m in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    @property
    def label_pt(self) -> str:
        return _LABELS.get(self, self.value)

    @property
    def label_en(self) -> str:
        return _LABELS_EN.get(self, self.value)

    @property
    def label_fr(self) -> str:
        return _LABELS_FR.get(self, self.value)

    def label(self, lang: str = "pt") -> str:
        code = (lang or "pt").strip().lower()
        if code.startswith("en"):
            return self.label_en
        if code.startswith("fr"):
            return self.label_fr
        return self.label_pt


_LABELS = {
    FinancingType.INVESTMENT_CREDIT: "Crédito de investimento",
    FinancingType.CREDIT_LINE: "Linha de crédito",
    FinancingType.LEASING: "Leasing financeiro",
    FinancingType.MIXED: "Misto (capital + dívida)",
    FinancingType.GRANT: "Subsídio / grant",
}

_LABELS_EN = {
    FinancingType.INVESTMENT_CREDIT: "Investment Credit",
    FinancingType.CREDIT_LINE: "Credit Line",
    FinancingType.LEASING: "Financial Leasing",
    FinancingType.MIXED: "Blended (Equity + Debt)",
    FinancingType.GRANT: "Grant / Subsidy",
}

_LABELS_FR = {
    FinancingType.INVESTMENT_CREDIT: "Crédit d'investissement",
    FinancingType.CREDIT_LINE: "Ligne de crédit",
    FinancingType.LEASING: "Crédit-bail (Leasing)",
    FinancingType.MIXED: "Mixte (fonds propres + dette)",
    FinancingType.GRANT: "Subvention / Don",
}
