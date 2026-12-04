"""Geração automática de Missão, Visão, Valores, SWOT e riscos."""

from __future__ import annotations

from decimal import Decimal

from app.domain.catalog.aipex_incentives import list_aipex_incentives_for_sector
from app.domain.catalog.sadc_sector_intelligence import classify_country_sector
from app.domain.entities.project import Project


class StrategicInsightsService:
    def generate(self, project: Project) -> dict:
        sector_label = project.sector.label_pt
        country_label = project.country.label_pt
        country_code = project.country.value
        location = project.company_municipality or project.company_province or country_label
        investment = project.investment_amount
        sadc = classify_country_sector(country_code, project.sector.value)
        agency = sadc["agency_name"]

        mission = (
            f"Desenvolver e operar {project.name} em {location}, "
            f"entregando valor sustentável no sector {sector_label} "
            f"com impacto económico e social positivo em {country_label}."
        )
        vision = (
            f"Tornar-se referência em {sector_label} em {country_label}, "
            f"reconhecida pela qualidade, eficiência operacional e contribuição "
            f"para o desenvolvimento económico nacional e regional SADC."
        )
        core_values = [
            "Integridade e transparência",
            "Excelência operacional",
            f"Inovação orientada ao mercado ({country_label})",
            "Responsabilidade social e ambiental",
            "Foco no cliente e nos stakeholders",
        ]

        swot = self._build_swot(project, sector_label, investment, country_label, agency, sadc)
        risks = self._build_risks(project, sector_label)
        aipex = list_aipex_incentives_for_sector(project.sector.value)

        return {
            "mission": mission,
            "vision": vision,
            "core_values": core_values,
            "swot_analysis": swot,
            "risk_register": risks,
            "aipex_incentives": aipex,
            "sadc_classification": sadc,
        }

    def _build_swot(
        self,
        project: Project,
        sector_label: str,
        investment: Decimal,
        country_label: str,
        agency: str,
        sadc: dict,
    ) -> dict:
        opportunities = [
            f"Procura estrutural e expansão de mercado em {sector_label} ({country_label})",
            f"Enquadramento e incentivos institucionais junto da agência {agency}",
            "Digitalização e modernização de processos produtivos",
            "Integração em cadeias de valor regionais (SADC / AfCFTA)",
        ]
        if sadc.get("is_promoted") and sadc.get("incentive_guidance_pt"):
            opportunities[1] = f"Sector prioritário com incentivos ({agency}): {sadc['incentive_guidance_pt']}"
        if sadc.get("is_structural_need") and sadc.get("structural_guidance_pt"):
            opportunities[0] = f"Necessidade estrutural de mercado: {sadc['structural_guidance_pt']}"

        return {
            "strengths": [
                f"Projecto estruturado com investimento de {investment:,.0f} {project.currency.value}",
                f"Localização em {project.company_municipality or project.company_province or country_label}",
                f"Actividade alinhada ao sector {sector_label}",
                "Processo de viabilidade rastreável com dados de mercado",
            ],
            "weaknesses": [
                f"Dependência das condições macroeconómicas em {country_label}",
                "Necessidade de capital de giro inicial",
                "Curva de aprendizagem operacional no arranque",
            ],
            "opportunities": opportunities,
            "threats": [
                f"Volatilidade cambial ({project.currency.value} / USD)",
                "Concorrência de operadores estabelecidos",
                "Pressão inflacionária nos custos OPEX",
                "Alterações regulatórias ou aduaneiras",
            ],
        }

    def _build_risks(self, project: Project, sector_label: str) -> list[dict]:
        return [
            {
                "code": "macro_fx",
                "title": "Risco cambial",
                "severity": "alta",
                "mitigation": "Contratos indexados e cobertura parcial de importações CAPEX.",
            },
            {
                "code": "market_demand",
                "title": "Risco de procura",
                "severity": "média",
                "mitigation": "Validação comercial prévia e cenários pessimista/base/optimista.",
            },
            {
                "code": "opex_inflation",
                "title": "Inflação operacional",
                "severity": "média",
                "mitigation": "Cláusulas de revisão de preços e contratos plurianuais com fornecedores.",
            },
            {
                "code": "regulatory",
                "title": "Risco regulatório / AIPEX",
                "severity": "média",
                "mitigation": "Acompanhamento de elegibilidade fiscal e documentação de compliance.",
            },
            {
                "code": "execution",
                "title": "Risco de execução",
                "severity": "média",
                "mitigation": f"Cronograma faseado e equipa técnica especializada em {sector_label}.",
            },
        ]
