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
            "classic": "Clássico Editorial (Chevron Foto)",
            "modern": "Moderno Executivo (Diagonal)",
            "minimal": "Minimalista & Campus / Clínicas",
            "executive": "Executive Banking & Editorial BDC",
            "corporate": "Corporativo Agro, Energia & ESG",
        }
        labels_en = {
            "classic": "Editorial Classic (Chevron Photo)",
            "modern": "Modern Executive (Diagonal)",
            "minimal": "Swiss Minimalist & Campus",
            "executive": "Executive Banking & BDC Editorial",
            "corporate": "Corporate Agro, Energy & ESG",
        }
        labels_fr = {
            "classic": "Classique Éditorial (Photo Chevron)",
            "modern": "Moderne Exécutif (Diagonale)",
            "minimal": "Minimaliste Suisse & Campus",
            "executive": "Exécutif Bancaire & Éditorial BDC",
            "corporate": "Corporate Agro, Énergie & ESG",
        }
        if lang == "fr":
            return labels_fr[self.value]
        return (labels_en if lang == "en" else labels_pt)[self.value]

    def description(self, lang: str = "pt") -> str:
        desc_pt = {
            "classic": "Recorte lateral chevron em ângulo com foto do sector tonalizada, emblema hexagonal e quadros PGC.",
            "modern": "Canto geométrico superior, triângulos de destaque e fotografia sectorial diagonal na base.",
            "minimal": "Design suíço com quadro fotográfico arquitectónico no topo direito (ideal Academia & Saúde).",
            "executive": "Estética institucional BDC: azul-marinho real, ouro âmbar, índice em pílulas romanas e demonstrações IFRS/PGC limpas.",
            "corporate": "Chevron verde floresta & âmbar com fotografia sectorial de agronegócio, energia ou ESG.",
        }
        desc_en = {
            "classic": "Angled chevron right split with sector-tinted photography, hexagonal crest & PGC tables.",
            "modern": "Upper geometric corner, accent triangles & diagonal bottom-right sector photography.",
            "minimal": "Clean Swiss typographic layout with top-right framed sector photo (ideal Academy & Health).",
            "executive": "BDC institutional editorial style: Royal Navy, warm gold, Roman pill index & crisp IFRS/PGC financial tables.",
            "corporate": "Deep forest green & amber chevron cut featuring agribusiness, energy or ESG photography.",
        }
        desc_fr = {
            "classic": "Découpe latérale en chevron avec photo sectorielle, emblème hexagonal et tableaux comptables.",
            "modern": "Angle géométrique supérieur, triangles d'accent et photographie sectorielle en diagonale.",
            "minimal": "Mise en page suisse épurée avec photographie architecturale en haut à droite.",
            "executive": "Style institutionnel BDC : bleu marine royal, or ambré, index romain et états financiers IFRS/OHADA.",
            "corporate": "Chevron vert forêt et ambre avec photographie agro-industrie, énergie ou ESG.",
        }
        if lang == "fr":
            return desc_fr[self.value]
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
                "primary": "#0B2265",
                "secondary": "#1E3A8A",
                "accent": "#F5A623",
                "surface": "#EFE6DC",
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
