from enum import Enum


class ProjectStatus(str, Enum):
    """Estados do ciclo de vida de um projeto de viabilidade."""

    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    ARCHIVED = "archived"

    @classmethod
    def values(cls) -> list[str]:
        return [s.value for s in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    def is_editable(self) -> bool:
        return self == ProjectStatus.DRAFT

    @property
    def label_pt(self) -> str:
        labels = {
            ProjectStatus.DRAFT: "Rascunho",
            ProjectStatus.IN_PROGRESS: "Em Andamento",
            ProjectStatus.UNDER_REVIEW: "Em Revisão",
            ProjectStatus.APPROVED: "Aprovado",
            ProjectStatus.ARCHIVED: "Arquivado",
        }
        return labels[self]

    @property
    def label_en(self) -> str:
        return {
            ProjectStatus.DRAFT: "Draft",
            ProjectStatus.IN_PROGRESS: "In Progress",
            ProjectStatus.UNDER_REVIEW: "Under Review",
            ProjectStatus.APPROVED: "Approved",
            ProjectStatus.ARCHIVED: "Archived",
        }[self]

    @property
    def label_fr(self) -> str:
        return {
            ProjectStatus.DRAFT: "Brouillon",
            ProjectStatus.IN_PROGRESS: "En cours",
            ProjectStatus.UNDER_REVIEW: "En révision",
            ProjectStatus.APPROVED: "Approuvé",
            ProjectStatus.ARCHIVED: "Archivé",
        }[self]

    def label(self, lang: str = "pt") -> str:
        code = (lang or "pt").strip().lower()
        if code.startswith("en"):
            return self.label_en
        if code.startswith("fr"):
            return self.label_fr
        return self.label_pt
