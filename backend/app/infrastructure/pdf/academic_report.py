"""Gerador PDF para o Relatório Académico & Universitário (Modo Didáctico para Aulas e Estudos de Caso)."""

from __future__ import annotations

import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack
from app.infrastructure.pdf.international_report import (
    InternationalNumberedCanvas,
    InternationalReportPdf,
)


class AcademicReportPdf(InternationalReportPdf):
    """
    Relatório Geral Académico & Universitário — ViabilizA+ Academia.

    Conceito pedagógico: reaproveita os dados Single Source of Truth (SSoT),
    fotografias 300 DPI, gráficos minimalistas e citações em rodapé do modelo
    internacional, acrescentando:
      - Memória de Cálculo Passo-a-Passo ("Caixa Aberta": VAL, TIR, WACC, NFM0, DSCR, VAB);
      - Tabela didáctica de Factores de Desconto (1 + WACC)^-t ano a ano;
      - Caixas "Conceito-Chave & Erros Comuns em Sala de Aula";
      - Glossário Técnico Bilingue (PT/EN);
      - Roteiro de Estudo de Caso (6 Questões Analíticas para Estudantes);
      - [Opcional] Folha de Soluções & Notas Pedagógicas do Professor (Gabarito Comentado);
      - Bibliografia Académica (Brealey/Myers, Damodaran, Ross) + Normas Angolanas/IFC.
    """

    def __init__(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
        include_teacher_guide: bool | None = None,
    ) -> None:
        super().__init__(
            data,
            verification_url=verification_url,
            qr_image_b64=qr_image_b64,
            template_style=template_style,
            summary_2p=False,
        )
        self.include_teacher_guide = (
            bool(include_teacher_guide)
            if include_teacher_guide is not None
            else bool(getattr(data, "include_teacher_guide", True))
        )
        self._pack = build_academic_pedagogical_pack(
            data,
            include_teacher_guide=self.include_teacher_guide,
        )

    def _build_academic_toc_and_objectives(self) -> None:
        p = self.data.project
        h = self._horizon
        self._footnote("[1] Brealey, Myers & Allen — Principles of Corporate Finance (McGraw-Hill Education).")
        self._footnote("[2] Damodaran, A. — Investment Valuation (John Wiley & Sons).")
        self.elements.append(
            self._banner_header(
                "CADERNO DIDÁCTICO",
                "ROTEIRO PEDAGÓGICO, OBJECTIVOS DE APRENDIZAGEM & ÍNDICE",
                "Guia Universitário de Finanças Corporativas, Avaliação de Projectos e Economia Aplicada [1][2]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        mode_lbl = (
            "Edição do Docente (Inclui Exercícios + Gabarito Comentado)"
            if self.include_teacher_guide
            else "Edição do Estudante (Inclui Exercícios — Sem Folha de Soluções)"
        )
        meta_rows = [
            ["Disciplinas Recomendadas", "Finanças Corporativas · Avaliação de Projectos · Contabilidade (PGC) · Economia Agrária/Industrial"],
            ["Objecto de Estudo Real", f"{p.name} — {p.company_name or p.name} ({p.company_province or 'Angola'}) · Horizonte {h} Anos"],
            ["Modo de Distribuição", mode_lbl],
            ["Competências Trabalhadas", "Construção de I0, DRE PGC, FCFF, Factor de Desconto (1+r)^-t, VAL, TIR, DSCR, Risco e VAB"],
        ]
        self.elements.append(
            self._exec_table(
                ["FICHA PEDAGÓGICA UNIVERSITÁRIA", "ESPECIFICAÇÃO PARA SALA DE AULA"],
                meta_rows,
                col_widths=[5.2 * cm, 12.8 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.28 * cm))

        toc_rows = [
            ["01 · Sumário do Caso de Estudo & KPIs", "Enquadramento do investimento, WACC, VAL, TIR e Parecer", "Pág. 3"],
            ["02 · Perfil Sectorial (Foto HD), Mercado & Macro VAB", "Prancha fotográfica, TAM/SAM/SOM, INE e Ponte Waterfall VAB", "Pág. 4–6"],
            ["03 · CAPEX (I0), Financiamento, DRE & Break-Even", "CAPEX + NFM0, RH/INSS, DRE PGC e Gráfico Ponto de Equilíbrio", "Pág. 7–8"],
            ["04 · Fluxos FCFF, Balanço PGC & Rácios Financeiros", "CFADS, DSCR, Balanço Patrimonial e Liquidez/ROA/ROE", "Pág. 9–11"],
            ["05 · Riscos (Tornado/Monte Carlo) & ESG Radar (Foto HD)", "Simulação estocástica, IFC PS1–PS8 e Radar Bancável A–F", "Pág. 12–14"],
            ["06 · Amortização da Dívida & Inventário de Custos", "Tabela Price/SAC, Gráfico Capital vs CFADS e Top Custos", "Pág. 15–16"],
            ["07 · Caixa Aberta: Memória de Cálculo Passo-a-Passo", "Fórmulas, substituições reais e tabela de desconto (1+r)^-t", "Pág. 17–18"],
            ["08 · Conceitos-Chave & Glossário Bilingue (PT/EN)", "Teoria vs prática e dicionário de siglas financeiras", "Pág. 19–20"],
            ["09 · Roteiro de Estudo de Caso (6 Exercícios)", "Questões de seminário/exame baseadas nos números do projecto", "Pág. 21"],
        ]
        if self.include_teacher_guide:
            toc_rows.append(["10 · Folha de Soluções & Notas do Professor", "Gabarito comentado e stress-test WACC +4 p.p.", "Pág. 22"])
        toc_rows.append(["11 · Bibliografia Académica & Certificação QR", "Referências universitárias [1]–[7], normas e selo SHA-256", "Finais"])

        self.elements.append(
            self._exec_table(
                ["MÓDULO / CAPÍTULO DIDÁCTICO", "CONTEÚDO PEDAGÓGICO & FERRAMENTAS", "SECÇÃO"],
                toc_rows,
                col_widths=[6.4 * cm, 9.6 * cm, 2.0 * cm],
            )
        )
        self.elements.append(PageBreak())

    def _build_academic_calculation_memory(self) -> None:
        self._footnote("[1] Brealey, Myers & Allen — Cap. 2 & 5 (Valor Actual Líquido, Fluxos de Caixa e Custo do Capital).")
        self._footnote("[3] Ross, Westerfield & Jaffe — Corporate Finance (Ciclo de Caixa, NFM e Payback Descontado).")

        self.elements.append(
            self._banner_header(
                "MÓDULO DIDÁCTICO I",
                "MEMÓRIA DE CÁLCULO PASSO-A-PASSO (CAIXA ABERTA)",
                "Dedução Matemática Completa com os Números Reais do Projecto & Tabela de Desconto (1 + WACC)^-t [1][3]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph("<b>A.1. Passo-a-Passo das Fórmulas Centrais do Estudo</b>", self.styles["ExecH2"]))
        fw_rows = [
            [
                f["topic"],
                Paragraph(f"<b>{f['formula']}</b><br/><font size='6.4' color='#475569'>{f['variables']}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{f['substitution']}</b><br/><font size='6.4' color='#0F766E'><i>Nota Docente: {f['pedagogical_note']}</i></font>", self.styles["ExecCell"]),
            ]
            for f in self._pack["formulas_walkthrough"]
        ]
        self.elements.append(
            self._exec_table(
                ["CONCEITO / INDICADOR", "FÓRMULA & VARIÁVEIS", "APLICAÇÃO NUMÉRICA & NOTA PEDAGÓGICA"],
                fw_rows,
                col_widths=[3.6 * cm, 6.4 * cm, 8.0 * cm],
            )
        )
        self.elements.append(PageBreak())

        # Sub-página: Tabela Completa do Factor de Desconto (1+r)^-t
        wacc_pct = float(self._pack["wacc_pct"])
        self.elements.append(
            self._banner_header(
                "MÓDULO DIDÁCTICO I-B",
                f"TABELA DEMONSTRATIVA DE ACTUALIZAÇÃO AO WACC ({wacc_pct:.2f}%)",
                "Prova Matemática Ano-a-Ano do VAL (VPL) e do Payback Descontado — Exercício de Conferência Manual [1]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        disc_rows = []
        for row in self._pack["discounting_schedule"]:
            disc_rows.append(
                [
                    f"Ano {row['year']}",
                    self._safe_money_nowrap(row["fcff"]),
                    f"{row['discount_factor']:.4f}",
                    self._safe_money_nowrap(row["pv"]),
                    self._safe_money_nowrap(row["cum_pv"]),
                    row["formula_note"],
                ]
            )
        self.elements.append(
            self._exec_table(
                ["ANO (t)", "FLUXO FCFF_t", "FACTOR (1+r)^-t", "VALOR ACTUAL VA_t", "VA ACUMULADO", "EXPRESSÃO DE CÁLCULO"],
                disc_rows,
                col_widths=[1.6 * cm, 3.2 * cm, 2.3 * cm, 3.2 * cm, 3.3 * cm, 4.4 * cm],
                h_pad=1.3,
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        callout_verify = (
            f"<b>Conferência Académica do Resultado:</b> Somando a coluna <i>Valor Actual (VA_t)</i> de t=0 até "
            f"t={self._pack['horizon']}, obtém-se exactamente o saldo final acumulado de <b>{self._safe_money(self._pack['vpl'])}</b> (VAL). "
            f"O ponto em que a coluna <i>VA Acumulado</i> muda de negativo para positivo identifica o <b>Payback Descontado ({self._pack['payback_str']})</b>."
        )
        t_box = Table([[Paragraph(callout_verify, self.styles["ExecCell"])]], colWidths=[18.0 * cm])
        t_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.EMERALD_BG),
                    ("BOX", (0, 0), (-1, -1), 0.9, self.EMERALD),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        self.elements.append(t_box)
        self.elements.append(PageBreak())

    def _build_academic_glossary_and_concepts(self) -> None:
        self._footnote("[2] Damodaran, A. — Investment Valuation (Cash Flows, WACC, Multiples & Country Risk).")
        self.elements.append(
            self._banner_header(
                "MÓDULO DIDÁCTICO II",
                "CONCEITOS-CHAVE DE AULA & GLOSSÁRIO TÉCNICO BILINGUE (PT/EN)",
                "Armadilhas Metodológicas Frequentes e Terminologia Internacional de Finanças Corporativas [2]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        self.elements.append(Paragraph("<b>B.1. Pontos de Atenção em Sala de Aula (Teoria vs. Prática Bancária)</b>", self.styles["ExecH2"]))
        c_rows = [
            [Paragraph(f"<b>{c['title']}</b>", self.styles["ExecCellBold"]), Paragraph(c["body"], self.styles["ExecCell"])]
            for c in self._pack["didactic_callouts"]
        ]
        self.elements.append(
            self._exec_table(
                ["CONCEITO FUNDAMENTAL", "EXPLICAÇÃO DIDÁCTICA PARA O ESTUDANTE"],
                c_rows,
                col_widths=[6.0 * cm, 12.0 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph("<b>B.2. Glossário Académico & Siglas Essenciais (PT / EN)</b>", self.styles["ExecH2"]))
        g_rows = [
            [Paragraph(f"<b>{sigla}</b>", self.styles["ExecCellBold"]), en_term, desc]
            for sigla, en_term, desc in self._pack["glossary"]
        ]
        self.elements.append(
            self._exec_table(
                ["SIGLA", "TERMO INTERNACIONAL (EN)", "DEFINIÇÃO & APLICAÇÃO PRÁTICA"],
                g_rows,
                col_widths=[2.6 * cm, 5.2 * cm, 10.2 * cm],
                h_pad=1.5,
            )
        )
        self.elements.append(PageBreak())

    def _build_academic_case_study_and_teacher_guide(self) -> None:
        p = self.data.project
        self._footnote("[4] Método de Caso (Harvard / IFC Case Teaching) — Aplicação Prática em Finanças & Desenvolvimento.")
        self.elements.append(
            self._banner_header(
                "MÓDULO DIDÁCTICO III",
                "ROTEIRO DE ESTUDO DE CASO: EXERCÍCIOS PARA SALA DE AULA",
                f"Seminário Prático Aplicado ao Projecto «{p.name}» — Guião do Estudante [4]",
            )
        )
        self.elements.append(Spacer(1, 0.25 * cm))

        q_rows = [
            [
                f"Q{q['num']}",
                Paragraph(q["question"], self.styles["ExecCell"]),
                Paragraph(f"<i>{q['objective']}</i>", self.styles["ExecCell"]),
            ]
            for q in self._pack["case_study_questions"]
        ]
        self.elements.append(
            self._exec_table(
                ["N.º", "QUESTÃO / DESAFIO ANALÍTICO PARA OS ESTUDANTES", "OBJECTIVO PEDAGÓGICO"],
                q_rows,
                col_widths=[1.0 * cm, 11.4 * cm, 5.6 * cm],
            )
        )
        self.elements.append(PageBreak())

        if self.include_teacher_guide:
            self._footnote("[1][2][5] Gabarito calculado dinamicamente em regime SSoT a partir dos fluxos e sensibilidades do projecto.")
            self.elements.append(
                self._banner_header(
                    "MÓDULO DO DOCENTE",
                    "FOLHA DE SOLUÇÕES & GABARITO COMENTADO DO PROFESSOR",
                    "Critérios de Correcção e Respostas Resolvidas com os Dados Reais do Caso [Uso Exclusivo do Docente]",
                )
            )
            self.elements.append(Spacer(1, 0.25 * cm))
            ans_rows = [
                [
                    f"Q{q['num']}",
                    Paragraph(f"<b>Tópico:</b> {q['objective']}", self.styles["ExecCell"]),
                    Paragraph(q["teacher_answer"], self.styles["ExecCell"]),
                ]
                for q in self._pack["case_study_questions"]
            ]
            self.elements.append(
                self._exec_table(
                    ["N.º", "COMPETÊNCIA AVALIADA", "RESPOSTA MODELO / GABARITO COMENTADO"],
                    ans_rows,
                    col_widths=[1.0 * cm, 4.8 * cm, 12.2 * cm],
                )
            )
            self.elements.append(PageBreak())

    def _build_academic_bibliography(self) -> None:
        self._footnote("[1]–[7] Fontes Académicas Internacionais e Normativos Oficiais da República de Angola.")
        self.elements.append(
            self._banner_header(
                "BIBLIOGRAFIA",
                "REFERÊNCIAS ACADÉMICAS, MANUAIS & QUADRO NORMATIVO",
                "Bibliografia Recomendada para Disciplinas Universitárias e Quadro Legal Angolano [1]–[7]",
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

        bib_rows = [
            [f"[{num}]", author, title, scope]
            for num, author, title, scope in self._pack["bibliography"]
        ]
        self.elements.append(
            self._exec_table(
                ["REF.", "AUTOR / INSTITUIÇÃO", "OBRA / DIPLOMA LEGAL", "APLICAÇÃO DIDÁCTICA NO ESTUDO"],
                bib_rows,
                col_widths=[1.1 * cm, 4.4 * cm, 5.8 * cm, 6.7 * cm],
            )
        )
        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(
            Paragraph(
                "<b>Nota Académica de Integridade:</b> Este Caderno Universitário foi gerado automaticamente em regime "
                "Single Source of Truth (SSoT) pela plataforma ViabilizA+ África, garantindo reprodutibilidade exacta dos "
                "cálculos para fins de ensino, investigação e extensão universitária.",
                self.styles["ExecBody"],
            )
        )

    def build(self) -> bytes:
        """Gera o Relatório Académico & Universitário completo."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=1.5 * cm,
            rightMargin=1.5 * cm,
            topMargin=1.4 * cm,
            bottomMargin=2.15 * cm,
            title=f"Estudo Académico & Didáctico — {self.data.project.name}",
            author="ViabilizA+ Academia",
        )

        self._build_page1_cover()
        self._build_academic_toc_and_objectives()
        self._build_page3_executive_summary_and_kpis()
        self._build_page4_business_and_market()
        self._build_page4b_economic_environment_and_vab()
        self._build_page5_strategic_swot_regulatory()
        self._build_page6_capex_opex_financing()
        self._build_page7_income_statement_dre()
        self._build_page8_cash_flows_and_dscr()
        self._build_page8b_balance_sheet_and_charts()
        self._build_page8c_financial_ratios_and_liquidity()
        self._build_page9_risk_sensitivity_monte_carlo()
        self._build_page9c_debt_amortization_schedule()
        self._build_page9f_detailed_cost_inventory()
        self._build_academic_calculation_memory()
        self._build_academic_glossary_and_concepts()
        self._build_academic_case_study_and_teacher_guide()
        self._build_page11_honor_declaration_and_certification()
        self._build_academic_bibliography()

        def make_canvas(*args, **kwargs):
            c = InternationalNumberedCanvas(*args, **kwargs)
            c.theme = self.theme
            c.project_name = f"Caso Académico: {self.data.project.name}"
            c.company_name = self.data.project.company_name or ""
            c.company_tax_id = self.data.project.company_tax_id
            c.currency = self.currency
            c.teaser_mode = False
            return c

        doc.build(self.elements, canvasmaker=make_canvas)
        return buffer.getvalue()
