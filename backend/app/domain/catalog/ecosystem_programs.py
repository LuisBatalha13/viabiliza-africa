"""Catálogo SSoT Sprint 3: Piloto 90 Dias, Certificações EAC/CCI/OEAng/Academia e Split Estrito.

Regra de Receita Partilhada:
  A partilha de receitas aplica-se EXCLUSIVAMENTE a acções conjuntas de:
    - Formação (`training`): 60% ViabilizA+ · 30% Ordem/Universidade · 10% Fundo Desenvolvimento
    - Certificação (`certification`): 50% ViabilizA+ · 40% Ordem/Universidade · 10% Fundo Desenvolvimento
  Todas as outras receitas (Licenciamento SaaS, Consultoria, Subscrições, Estudos) NÃO têm
  partilha de receitas e permanecem 100% na receita própria da plataforma (são rejeitadas/ignoradas).
"""

from __future__ import annotations

from typing import Any

# Apenas estes 2 fluxos entram no motor de partilha com Ordens/Universidades & Fundo 10%
ELIGIBLE_JOINT_REVENUE_STREAMS: dict[str, dict[str, Any]] = {
    "training": {
        "label_pt": "Formação Conjunta (Cursos, Workshops & Capacitação)",
        "label_en": "Joint Training & Workshops",
        "label_fr": "Formation Conjointe & Ateliers",
        "viabiliza_pct": 60.0,
        "partner_pct": 30.0,
        "fund_pct": 10.0,
    },
    "certification": {
        "label_pt": "Certificação Conjunta (EAC · CCI · OEAng · Academia)",
        "label_en": "Joint Professional Certification (EAC · CCI · Engineering · Academy)",
        "label_fr": "Certification Conjointe (EAC · CCI · Ingénierie · Académie)",
        "viabiliza_pct": 50.0,
        "partner_pct": 40.0,
        "fund_pct": 10.0,
    },
}

CERTIFICATION_PROGRAMS: dict[str, dict[str, str]] = {
    "eac_oea": {
        "code": "eac_oea",
        "short": "EAC",
        "order_default": "OEA — Ordem dos Economistas de Angola",
        "title_pt": "Economista Avaliador Certificado (EAC)",
        "title_en": "Certified Valuation Economist (EAC)",
        "title_fr": "Économiste Évaluateur Certifié (EAC)",
    },
    "cci_ocpca": {
        "code": "cci_ocpca",
        "short": "CCI",
        "order_default": "OCPCA — Ordem dos Contabilistas e Peritos Contabilistas de Angola",
        "title_pt": "Contabilista Consultor de Investimentos (CCI)",
        "title_en": "Certified Investment Advisory Accountant (CCI)",
        "title_fr": "Comptable Conseiller en Investissements (CCI)",
    },
    "eng_oeang": {
        "code": "eng_oeang",
        "short": "ENG-INV",
        "order_default": "OEAng — Ordem dos Engenheiros de Angola",
        "title_pt": "Engenharia & Viabilidade de Investimentos (OEAng)",
        "title_en": "Engineering & Investment Appraisal Specialist",
        "title_fr": "Spécialiste Ingénierie & Évaluation d'Investissement",
    },
    "academia_cert": {
        "code": "academia_cert",
        "short": "ACAD",
        "order_default": "Universidade Parceira · Academia Viabiliza",
        "title_pt": "Certificado Prático ViabilizA+ Academia (Valuation & Modelação)",
        "title_en": "ViabilizA+ Academy Practical Certificate (Valuation & Modelling)",
        "title_fr": "Certificat Pratique ViabilizA+ Académie (Évaluation & Modélisation)",
    },
}

DEFAULT_PILOT_90D_MILESTONES: list[dict[str, Any]] = [
    {
        "month_phase": "month_1_formalization",
        "metric_key": "protocol_signed",
        "title": "Mês 1 · Assinatura do protocolo e criação do Comité Técnico Conjunto",
        "target_value": 1,
    },
    {
        "month_phase": "month_1_formalization",
        "metric_key": "kpis_and_cohort_selection",
        "title": "Mês 1 · Definição de indicadores de desempenho e selecção de participantes",
        "target_value": 1,
    },
    {
        "month_phase": "month_2_training",
        "metric_key": "professionals_trained",
        "title": "Mês 2 · Formação de 100 profissionais e finalistas (Viabilidade, Valuation, Modelação, Risco)",
        "target_value": 100,
    },
    {
        "month_phase": "month_3_real_projects",
        "metric_key": "studies_produced",
        "title": "Mês 3 · Produção de 10 estudos de viabilidade em projectos reais",
        "target_value": 10,
    },
    {
        "month_phase": "month_3_real_projects",
        "metric_key": "valuations_completed",
        "title": "Mês 3 · Conclusão de 5 exercícios reais de Valuation empresarial",
        "target_value": 5,
    },
    {
        "month_phase": "month_3_real_projects",
        "metric_key": "pilot_evaluation_report",
        "title": "Mês 3 · 1 relatório final de avaliação do piloto & transição permanente",
        "target_value": 1,
    },
]


def compute_joint_revenue_split(revenue_stream: str, gross_amount: float) -> dict[str, Any]:
    """Calcula a repartição estrita apenas para Formação (60/30/10) e Certificação (50/40/10)."""
    stream = (revenue_stream or "").strip().lower()
    if stream not in ELIGIBLE_JOINT_REVENUE_STREAMS:
        raise ValueError(
            "Receita partilhada aplica-se exclusivamente a Formação (60/30/10) ou Certificação Conjunta (50/40/10). Outras receitas ficam 100% fora da partilha."
        )
    gross = round(float(gross_amount or 0.0), 2)
    if gross <= 0:
        raise ValueError("O montante bruto da receita conjunta deve ser superior a zero.")

    rule = ELIGIBLE_JOINT_REVENUE_STREAMS[stream]
    v_pct = float(rule["viabiliza_pct"])
    p_pct = float(rule["partner_pct"])
    f_pct = float(rule["fund_pct"])

    v_amt = round(gross * (v_pct / 100.0), 2)
    p_amt = round(gross * (p_pct / 100.0), 2)
    # Garantir soma exacta até ao cêntimo atribuindo resíduo de arredondamento ao fundo/viabiliza
    f_amt = round(gross - v_amt - p_amt, 2)

    return {
        "revenue_stream": stream,
        "gross_amount": gross,
        "viabiliza_share_pct": v_pct,
        "viabiliza_amount": v_amt,
        "partner_share_pct": p_pct,
        "partner_amount": p_amt,
        "fund_share_pct": f_pct,
        "fund_amount": f_amt,
    }
