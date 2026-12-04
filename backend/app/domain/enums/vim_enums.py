"""Enumerações oficiais da Metodologia VIM® (Viabiliza Investment Methodology®)."""

from __future__ import annotations

from enum import Enum


class VIMStage(str, Enum):
    """7 Estágios sequenciais do ciclo de investimento VIM®."""

    IDEAR = "idear"
    ANALISAR = "analisar"
    VALIDAR = "validar"
    ESTRUTURAR = "estruturar"
    FINANCIAR = "financiar"
    IMPLEMENTAR = "implementar"
    MONITORIZAR = "monitorizar"

    @classmethod
    def values(cls) -> list[str]:
        return [item.value for item in cls]

    @property
    def order(self) -> int:
        return list(type(self)).index(self) + 1

    @property
    def label_pt(self) -> str:
        return {
            self.IDEAR: "1. Idear (Identificação)",
            self.ANALISAR: "2. Analisar (Mercado & Técnica)",
            self.VALIDAR: "3. Validar (Viabilidade & Lab)",
            self.ESTRUTURAR: "4. Estruturar (Capital & Risco)",
            self.FINANCIAR: "5. Financiar (Funding & IPO)",
            self.IMPLEMENTAR: "6. Implementar (WBS & PIP)",
            self.MONITORIZAR: "7. Monitorizar (KPIs & Covenants)",
        }[self]

    @property
    def label_en(self) -> str:
        return {
            self.IDEAR: "1. Ideate (Identification)",
            self.ANALISAR: "2. Analyze (Market & Technical)",
            self.VALIDAR: "3. Validate (Feasibility & Lab)",
            self.ESTRUTURAR: "4. Structure (Capital & Risk)",
            self.FINANCIAR: "5. Finance (Funding & IPO)",
            self.IMPLEMENTAR: "6. Implement (WBS & PIP)",
            self.MONITORIZAR: "7. Monitor (KPIs & Covenants)",
        }[self]


class StudyTier(str, Enum):
    """Grau de precisão Stage-Gate alinhado com UNIDO IPPA Módulo 1."""

    OPPORTUNITY = "opportunity"
    PRE_FEASIBILITY = "pre_feasibility"
    FULL_FEASIBILITY = "full_feasibility"
    BANKABLE_APPRAISAL = "bankable_appraisal"

    @classmethod
    def values(cls) -> list[str]:
        return [item.value for item in cls]

    @property
    def error_margin_pct(self) -> int:
        return {
            self.OPPORTUNITY: 30,
            self.PRE_FEASIBILITY: 20,
            self.FULL_FEASIBILITY: 10,
            self.BANKABLE_APPRAISAL: 5,
        }[self]

    @property
    def study_cost_range_pct(self) -> str:
        return {
            self.OPPORTUNITY: "0.2% – 1.0%",
            self.PRE_FEASIBILITY: "0.25% – 1.5%",
            self.FULL_FEASIBILITY: "0.25% – 1.0% (Grande) / 1.0% – 3.0% (PME)",
            self.BANKABLE_APPRAISAL: "0.15% – 0.5% (Due Diligence)",
        }[self]

    @property
    def label_pt(self) -> str:
        return {
            self.OPPORTUNITY: "Estudo de Oportunidade (±30%)",
            self.PRE_FEASIBILITY: "Pré-Viabilidade (±20%)",
            self.FULL_FEASIBILITY: "Viabilidade Completa (±10%)",
            self.BANKABLE_APPRAISAL: "Appraisal Bancável / DFI (±5%)",
        }[self]

    @property
    def label_en(self) -> str:
        return {
            self.OPPORTUNITY: "Opportunity Study (±30%)",
            self.PRE_FEASIBILITY: "Pre-Feasibility Study (±20%)",
            self.FULL_FEASIBILITY: "Full Feasibility Study (±10%)",
            self.BANKABLE_APPRAISAL: "Bankable / DFI Appraisal (±5%)",
        }[self]


class ProjectMode(str, Enum):
    """Modo de implantação — Greenfield vs Expansão/Modernização (UNIDO IPPA Módulo 6)."""

    GREENFIELD = "greenfield"
    EXPANSION_MODERNIZATION = "expansion_modernization"

    @classmethod
    def values(cls) -> list[str]:
        return [item.value for item in cls]

    @property
    def label_pt(self) -> str:
        return {
            self.GREENFIELD: "Novo Empreendimento (Greenfield)",
            self.EXPANSION_MODERNIZATION: "Expansão / Modernização (Brownfield · IPPA Mód. 6)",
        }[self]

    @property
    def label_en(self) -> str:
        return {
            self.GREENFIELD: "New Venture (Greenfield)",
            self.EXPANSION_MODERNIZATION: "Expansion / Modernization (Brownfield · IPPA Mod. 6)",
        }[self]
