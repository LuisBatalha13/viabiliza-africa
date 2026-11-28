from enum import Enum


class ReportTemplate(str, Enum):
    """Estilos visuais disponíveis para geração de relatórios (PDF e Word)."""

    CLASSIC = "classic"
    MODERN = "modern"
    MINIMAL = "minimal"
    EXECUTIVE = "executive"
    CORPORATE = "corporate"

    @classmethod
    def values(cls) -> list[str]:
        return [item.value for item in cls]

    @classmethod
    def is_valid(cls, value: str | None) -> bool:
        return bool(value and value in cls.values())

    def label(self, lang: str = "pt") -> str:
        labels_pt = {
            "classic": "Clássico Editorial (Terracota & Marfim)",
            "modern": "Moderno Executivo (Azul Noite & Esmeralda)",
            "minimal": "Minimalista Suíço (Carvão & Papel Puro)",
            "executive": "Executive Banking (Azul Real & Ouro)",
            "corporate": "Corporativo Agro & ESG (Verde Floresta)",
        }
        labels_en = {
            "classic": "Editorial Classic (Terracotta & Ivory)",
            "modern": "Modern Executive (Midnight Navy & Emerald)",
            "minimal": "Swiss Minimalist (Charcoal & Pure Paper)",
            "executive": "Executive Banking (Royal Navy & Gold)",
            "corporate": "Corporate ESG & Agro (Forest Green)",
        }
        return (labels_en if lang == "en" else labels_pt)[self.value]

    def description(self, lang: str = "pt") -> str:
        desc_pt = {
            "classic": "Capa assimétrica split, tipografia serifada, barra lateral mogno, filete verde e tabelas contabilísticas PGC.",
            "modern": "Layout contemporâneo de alta densidade, cabeçalhos esmeralda, painéis KPI e gráficos de alto contraste.",
            "minimal": "Design suíço limpo com foco tipográfico, linhas finas horizontais e máxima respiração visual.",
            "executive": "Estética de banca privada com faixa imperial, acentos dourados e molduras solenes para conselhos e investidores.",
            "corporate": "Identidade verde floresta e âmbar projectada para agronegócio, indústria e pareceres ESG / FADA.",
        }
        desc_en = {
            "classic": "Asymmetric split cover, editorial serif headings, mahogany sidebar, olive accent rule, and PGC-style tables.",
            "modern": "Contemporary high-clarity layout with midnight/emerald headers, KPI cards, and vibrant analytical charts.",
            "minimal": "Clean Swiss typographic layout with hairline dividers, open tables, and generous white space.",
            "executive": "Private banking aesthetic with imperial navy spine, aged gold highlights, and board-grade framing.",
            "corporate": "Deep forest green and amber visual identity tailored for agribusiness, industrial, and ESG submissions.",
        }
        return (desc_en if lang == "en" else desc_pt)[self.value]

    def preview_meta(self) -> dict:
        palettes = {
            "classic": {
                "primary": "#4D2011",
                "secondary": "#9A3412",
                "accent": "#2F6B3B",
                "surface": "#FAF7F2",
                "cover_layout": "split_right",
            },
            "modern": {
                "primary": "#0A2540",
                "secondary": "#0F2942",
                "accent": "#0D9488",
                "surface": "#F8FAFC",
                "cover_layout": "hero_banner",
            },
            "minimal": {
                "primary": "#18181B",
                "secondary": "#3F3F46",
                "accent": "#0F766E",
                "surface": "#FFFFFF",
                "cover_layout": "swiss_minimal",
            },
            "executive": {
                "primary": "#0F172A",
                "secondary": "#1E3A8A",
                "accent": "#B48A3E",
                "surface": "#FCFBF7",
                "cover_layout": "split_left",
            },
            "corporate": {
                "primary": "#064E3B",
                "secondary": "#047857",
                "accent": "#D97706",
                "surface": "#F4FBF7",
                "cover_layout": "split_right",
            },
        }
        return {
            "id": self.value,
            "label_pt": self.label("pt"),
            "label_en": self.label("en"),
            "description_pt": self.description("pt"),
            "description_en": self.description("en"),
            "colors": palettes[self.value],
        }
