"""Gerador PDF para o Relatório Académico & Universitário Bilingue (PT/EN) — Modo Didáctico."""

from __future__ import annotations

import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, SimpleDocTemplate, Spacer, Table, TableStyle

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.academic_didactic import build_academic_pedagogical_pack
from app.infrastructure.pdf.editorial_layouts import SectionEntryAnchor
from app.infrastructure.pdf.international_report import (
    InternationalNumberedCanvas,
    InternationalReportPdf,
)
from app.infrastructure.pdf.pdf_base import Paragraph


class AcademicReportPdf(InternationalReportPdf):
    """
    Relatório Geral Académico & Universitário — ViabilizA+ Academia (PT & EN).
    Suporta universidades africanas de língua inglesa (ZA, NG, KE, GH) e lusófona (AO, MZ).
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
        self._is_en = self._pack.get("language") in ("en", "fr")
        self._is_fr = self._pack.get("language") == "fr"

    def _build_academic_toc_and_objectives(self, toc_registry: dict | None = None) -> None:
        p = self.data.project
        h = self._horizon
        capm = self._pack["capm_breakdown"]
        self._footnote("[1] Brealey, Myers & Allen — Principles of Corporate Finance (McGraw-Hill Education).")
        self._footnote("[2] Damodaran, A. — Investment Valuation (John Wiley & Sons).")

        reg_secs = {
            str(s.get("code")): int(s["page"])
            for s in ((toc_registry or {}).get("sections") or [])
            if isinstance(s, dict) and s.get("code") and s.get("page")
        }

        def _pg(code: str, fallback: str) -> str:
            if code in reg_secs:
                return f"{self._t('Pág.', 'P.', 'P.')} {reg_secs[code]}"
            return fallback

        if self._is_fr:
            self.elements.append(
                self._banner_header(
                    "CAHIER ACADÉMIQUE",
                    "OBJECTIFS PÉDAGOGIQUES, PLAN DU COURS & SOMMAIRE",
                    "Guide Universitaire de Finance d'Entreprise, Évaluation de Projets & Économie du Développement [1][2]",
                )
            )
            mode_lbl = (
                "Édition Enseignant (Inclut Exercices + Corrigé Commenté)"
                if self.include_teacher_guide
                else "Édition Étudiant (Inclut Étude de Cas — Sans Corrigé)"
            )
            meta_rows = [
                ["Cours Recommandés", "Finance d'Entreprise · Financement de Projets · Normes IFRS · Économie du Développement"],
                ["Cas Pratique Réel", f"{p.name} — {p.company_name or p.name} ({capm['country_label']}) · Horizon {h} Ans"],
                ["Mode de Diffusion", mode_lbl],
                ["Compétences Acquises", "Ventilation I0, MEDAF/CAPM Souverain (Ke) & Fisher, FCFF, Actualisation (1+r)^-t, VAN, TRI, DSCR & VAB"],
            ]
            has_body_photos = bool(getattr(self, "include_editorial_photos", False) or getattr(self, "_project_photos", None))
            sec_t2 = "02 · Profil Sectoriel (Photo HD), Marché & Macro VAB" if has_body_photos else "02 · Profil Sectoriel, Marché & Macro VAB"
            sec_d2 = (
                "Planche visuelle, TAM/SAM/SOM, statistiques et pont VAB"
                if has_body_photos
                else "Profil opérationnel, TAM/SAM/SOM, contexte commercial et pont VAB"
            )
            toc_rows = [
                ["01 · Résumé du Cas & Indicateurs Clés", "Cadrage de l'investissement, CMPC/WACC, VAN, TRI et verdict", _pg("1", "Sec. 1")],
                [sec_t2, sec_d2, _pg("2", "Sec. 2")],
                ["03 · CAPEX (I0), Financement, Compte de Résultat & Seuil", "CAPEX + BFR0, masse salariale, compte de résultat et seuil de rentabilité", _pg("3", "Sec. 3")],
                ["04 · Flux FCFF, Bilan & Ratios Financiers", "CFADS, couverture de dette DSCR, bilan et liquidité/ROE", _pg("4", "Sec. 4")],
                ["05 · Risques (Tornado/Monte-Carlo) & Radar ESG IFC", "Simulation stochastique, normes IFC PS1–PS8 et bancabilité A–F", _pg("5", "Sec. 5")],
                ["06 · Amortissement de la Dette & Inventaire des Coûts", "Échéancier Annuité/Linéaire, CFADS vs Dette et principaux coûts", _pg("6", "Sec. 6")],
                ["07 · Audit Boîte Ouverte : Calculs Pas-à-Pas & CAPM/Fisher", "Formules détaillées, données réelles et preuve d'actualisation (1+r)^-t", _pg("M1", "Mod. I")],
                ["08 · Concepts de Cours & Glossaire Multilingue (PT/EN/FR)", "Théorie vs pratique bancaire et dictionnaire des sigles financiers", _pg("M2", "Mod. II")],
                ["09 · Cahier d'Étude de Cas (6 Exercices de Séminaire)", "Questions quantitatives et stratégiques sur les chiffres du projet", _pg("M3", "Mod. III")],
            ]
            if self.include_teacher_guide:
                toc_rows.append(["10 · Corrigé Enseignant & Test de Résistance", "Solutions détaillées et choc monétaire +4,0 p.p. sur le WACC", _pg("TG", "Corrigé")])
            toc_rows.append(["11 · Bibliographie Académique & Sceau QR SHA-256", "Ouvrages [1]–[7], normes IFRS/BAD et certification QR", _pg("BIB", "Fin")])
            col_hdrs1 = ["FICHE PÉDAGOGIQUE UNIVERSITAIRE", "SPÉCIFICATION POUR L'ENSEIGNEMENT"]
            col_hdrs2 = ["MODULE DIDACTIQUE", "CONTENU PÉDAGOGIQUE & OUTILS", "SECTION"]
        elif self._is_en:
            self.elements.append(
                self._banner_header(
                    "ACADEMIC WORKBOOK",
                    "LEARNING OBJECTIVES, SYLLABUS MAP & TABLE OF CONTENTS",
                    "University Guide for Corporate Finance, Project Appraisal & African Development Economics [1][2]",
                )
            )
            mode_lbl = (
                "Instructor Edition (Includes Exercises + Solution Key & Grading Notes)"
                if self.include_teacher_guide
                else "Student Edition (Includes Case Exercises — Solution Key Hidden)"
            )
            meta_rows = [
                ["Recommended Courses", "Corporate Finance · Project Finance · IFRS Accounting · Infrastructure / Development Economics"],
                ["Live Case Subject", f"{p.name} — {p.company_name or p.name} ({capm['country_label']}) · Horizon {h} Years"],
                ["Distribution Mode", mode_lbl],
                ["Analytical Skills", "I0 Breakdown, CAPM Sovereign Risk (Ke) & Fisher, FCFF, (1+r)^-t Discounting, NPV, IRR, DSCR & GVA"],
            ]
            has_body_photos = bool(getattr(self, "include_editorial_photos", False) or getattr(self, "_project_photos", None))
            sec_t2 = "02 · Sector Profile (HD Photo), Market & Macro GVA" if has_body_photos else "02 · Sector Profile, Market & Macro GVA"
            sec_d2 = (
                "Visual plate, TAM/SAM/SOM, trade context and GVA waterfall"
                if has_body_photos
                else "Operational profile, TAM/SAM/SOM, trade context and GVA waterfall"
            )
            toc_rows = [
                ["01 · Executive Case Summary & KPIs", "Investment framing, WACC, NPV, IRR and viability verdict", _pg("1", "Sec. 1")],
                [sec_t2, sec_d2, _pg("2", "Sec. 2")],
                ["03 · CAPEX (I0), Financing, Income Statement & Break-Even", "CAPEX + NWC0, payroll, P&L and Break-Even analysis", _pg("3", "Sec. 3")],
                ["04 · FCFF Cash Flows, Balance Sheet & Financial Ratios", "CFADS, DSCR debt coverage, Balance Sheet & liquidity/ROE", _pg("4", "Sec. 4")],
                ["05 · Risk (Tornado/Monte Carlo) & IFC ESG Radar", "Stochastic simulation, IFC PS1–PS8 and Bankability A–F", _pg("5", "Sec. 5")],
                ["06 · Debt Amortization & Cost Schedule", "Annuity/Linear schedule, CFADS vs Debt & top cost items", _pg("6", "Sec. 6")],
                ["07 · Open-Box Audit: Step-by-Step Math & CAPM/Fisher", "Worked formulas, real numbers and (1+r)^-t discounting proof", _pg("M1", "Mod. I")],
                ["08 · Classroom Concepts & Multilingual Glossary (PT/EN/FR)", "Theory vs bank practice and finance acronym reference", _pg("M2", "Mod. II")],
                ["09 · Case Study Workbook (6 Seminar Questions)", "Quantitative & policy questions built on project actuals", _pg("M3", "Mod. III")],
            ]
            if self.include_teacher_guide:
                toc_rows.append(["10 · Instructor Solution Key & Stress Test", "Worked solutions and +4.0 pp WACC monetary shock proof", _pg("TG", "Teacher")])
            toc_rows.append(["11 · Academic Bibliography & SHA-256 QR", "Textbooks [1]–[7], IFRS/AfDB norms and QR seal", _pg("BIB", "End")])
            col_hdrs1 = ["UNIVERSITY SYLLABUS CARD", "CLASSROOM SPECIFICATION"]
            col_hdrs2 = ["DIDACTIC MODULE", "PEDAGOGICAL CONTENT & TOOLS", "SECTION"]
        else:
            self.elements.append(
                self._banner_header(
                    "CADERNO DIDÁCTICO",
                    "ROTEIRO PEDAGÓGICO, OBJECTIVOS DE APRENDIZAGEM & ÍNDICE",
                    "Guia Universitário de Finanças Corporativas, Avaliação de Projectos e Economia Aplicada [1][2]",
                )
            )
            mode_lbl = (
                "Edição do Docente (Inclui Exercícios + Gabarito Comentado)"
                if self.include_teacher_guide
                else "Edição do Estudante (Inclui Exercícios — Sem Folha de Soluções)"
            )
            meta_rows = [
                ["Disciplinas Recomendadas", "Finanças Corporativas · Avaliação de Projectos · Contabilidade (IFRS / Normativo Nacional) · Economia Aplicada"],
                ["Objecto de Estudo Real", f"{p.name} — {p.company_name or p.name} ({capm['country_label']}) · Horizonte {h} Anos"],
                ["Modo de Distribuição", mode_lbl],
                ["Competências Trabalhadas", "I0, CAPM Soberano (Ke) & Fisher, DRE, FCFF, Factor (1+r)^-t, VAL, TIR, DSCR, Risco e VAB"],
            ]
            has_body_photos = bool(getattr(self, "include_editorial_photos", False) or getattr(self, "_project_photos", None))
            pt_t2 = "02 · Perfil Sectorial (Foto HD), Mercado & Macro VAB" if has_body_photos else "02 · Perfil Sectorial, Mercado & Macro VAB"
            pt_d2 = (
                "Prancha fotográfica, TAM/SAM/SOM, INE e Ponte Waterfall VAB"
                if has_body_photos
                else "Enquadramento operacional, TAM/SAM/SOM, estatísticas e Ponte Waterfall VAB"
            )
            pt_t5 = "05 · Riscos (Tornado/Monte Carlo) & ESG Radar (Foto HD)" if has_body_photos else "05 · Riscos (Tornado/Monte Carlo) & ESG Radar (IFC)"
            toc_rows = [
                ["01 · Sumário do Caso de Estudo & KPIs", "Enquadramento do investimento, WACC, VAL, TIR e Parecer", _pg("1", "Pág. 3")],
                [pt_t2, pt_d2, _pg("2", "Pág. 4–6")],
                ["03 · CAPEX (I0), Financiamento, DRE & Break-Even", "CAPEX + NFM0, RH/INSS, DRE e Gráfico Ponto de Equilíbrio", _pg("3", "Pág. 7–8")],
                ["04 · Fluxos FCFF, Balanço & Rácios Financeiros", "CFADS, DSCR, Balanço Patrimonial e Liquidez/ROA/ROE", _pg("4", "Pág. 9–11")],
                [pt_t5, "Simulação estocástica, IFC PS1–PS8 e Radar Bancável A–F", _pg("5", "Pág. 12–14")],
                ["06 · Amortização da Dívida & Inventário de Custos", "Tabela Price/SAC, Gráfico Capital vs CFADS e Top Custos", _pg("6", "Pág. 15–16")],
                ["07 · Caixa Aberta: Memória de Cálculo & CAPM/Fisher", "Fórmulas, substituições reais e tabela de desconto (1+r)^-t", _pg("M1", "Mód. I")],
                ["08 · Conceitos-Chave & Glossário Multilingue (PT/EN/FR)", "Teoria vs prática e dicionário de siglas financeiras", _pg("M2", "Mód. II")],
                ["09 · Roteiro de Estudo de Caso (6 Exercícios)", "Questões de seminário/exame baseadas nos números do projecto", _pg("M3", "Mód. III")],
            ]
            if self.include_teacher_guide:
                toc_rows.append(["10 · Folha de Soluções & Notas do Professor", "Gabarito comentado e stress-test WACC +4 p.p.", _pg("TG", "Docente")])
            toc_rows.append(["11 · Bibliografia Académica & Certificação QR", "Referências universitárias [1]–[7], normas e selo SHA-256", _pg("BIB", "Finais")])
            col_hdrs1 = ["FICHA PEDAGÓGICA UNIVERSITÁRIA", "ESPECIFICAÇÃO PARA SALA DE AULA"]
            col_hdrs2 = ["MÓDULO / CAPÍTULO DIDÁCTICO", "CONTEÚDO PEDAGÓGICO & FERRAMENTAS", "SECÇÃO"]

        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(self._exec_table(col_hdrs1, meta_rows, col_widths=[5.2 * cm, 12.8 * cm]))
        self.elements.append(Spacer(1, 0.28 * cm))
        self.elements.append(self._exec_table(col_hdrs2, toc_rows, col_widths=[6.4 * cm, 9.6 * cm, 2.0 * cm]))
        self.elements.append(PageBreak())

    def _build_academic_calculation_memory(self) -> None:
        self._footnote("[1] Brealey, Myers & Allen — Valuation, Discount Factors, WACC & CAPM.")
        self._footnote("[3] Ross, Westerfield & Jaffe — Working Capital Cycle & Discounted Payback.")

        if self._is_fr:
            self.elements.append(
                self._banner_header(
                    "MODULE DIDACTIQUE I",
                    "AUDIT DES CALCULS PAS-À-PAS (BOÎTE OUVERTE)",
                    "Démonstration Mathématique Complète avec Flux Réels, MEDAF Souverain & Facteur (1 + WACC)^-t [1][3]",
                )
            )
            sub_h1 = "<b>A.1. Formules Centrales d'Évaluation, MEDAF (CAPM) & Substitutions Numériques</b>"
            tbl_hdrs1 = ["CONCEPT / INDICATEUR", "FORMULE & VARIABLES", "SUBSTITUTION RÉELLE & NOTE PÉDAGOGIQUE"]
            note_prefix = "Note Enseignant"
            banner_sub = f"TABLEAU D'ACTUALISATION ANNUELLE AU CMPC / WACC ({float(self._pack['wacc_pct']):.2f}%)"
            banner_desc = "Preuve Algébrique Année par Année de la VAN et du Payback Actualisé — Vérification Manuelle [1]"
            tbl_hdrs2 = ["ANNÉE (t)", "FCFF_t", "FACTEUR (1+r)^-t", "VALEUR ACT. VA_t", "VA CUMULÉE", "EXPRESSION DE CALCUL"]
            callout_verify = (
                f"<b>Vérification Académique :</b> La somme de la colonne <i>Valeur Act. (VA_t)</i> de t=0 à "
                f"t={self._pack['horizon']} donne exactement <b>{self._safe_money(self._pack['vpl'])}</b> (VAN). "
                f"Le passage de la <i>VA Cumulée</i> en territoire positif identifie le <b>Payback Actualisé ({self._pack['payback_str']})</b>."
            )
        elif self._is_en:
            self.elements.append(
                self._banner_header(
                    "DIDACTIC MODULE I",
                    "STEP-BY-STEP CALCULATION AUDIT (OPEN-BOX VALUATION)",
                    "Complete Mathematical Proof Using Real Project Cash Flows, Sovereign CAPM & (1 + WACC)^-t [1][3]",
                )
            )
            sub_h1 = "<b>A.1. Core Valuation Formulas, CAPM & Numerical Substitutions</b>"
            tbl_hdrs1 = ["CONCEPT / METRIC", "FORMULA & VARIABLES", "REAL SUBSTITUTION & INSTRUCTOR NOTE"]
            note_prefix = "Instructor Note"
            banner_sub = f"ANNUAL DISCOUNTING SCHEDULE AT WACC ({float(self._pack['wacc_pct']):.2f}%)"
            banner_desc = "Year-by-Year Algebraic Proof of NPV & Discounted Payback — Manual Classroom Check [1]"
            tbl_hdrs2 = ["YEAR (t)", "FCFF_t", "FACTOR (1+r)^-t", "PRESENT VAL PV_t", "CUMULATIVE PV", "DISCOUNT FORMULA"]
            callout_verify = (
                f"<b>Academic Verification:</b> Summing column <i>Present Val (PV_t)</i> from t=0 to "
                f"t={self._pack['horizon']} equals exactly <b>{self._safe_money(self._pack['vpl'])}</b> (NPV). "
                f"The point where <i>Cumulative PV</i> crosses from negative to positive marks <b>Discounted Payback ({self._pack['payback_str']})</b>."
            )
        else:
            self.elements.append(
                self._banner_header(
                    "MÓDULO DIDÁCTICO I",
                    "MEMÓRIA DE CÁLCULO PASSO-A-PASSO (CAIXA ABERTA)",
                    "Dedução Matemática Completa com Números Reais, CAPM Soberano & Tabela (1 + WACC)^-t [1][3]",
                )
            )
            sub_h1 = "<b>A.1. Passo-a-Passo das Fórmulas Centrais do Estudo & CAPM Soberano</b>"
            tbl_hdrs1 = ["CONCEITO / INDICADOR", "FÓRMULA & VARIÁVEIS", "APLICAÇÃO NUMÉRICA & NOTA PEDAGÓGICA"]
            note_prefix = "Nota Docente"
            banner_sub = f"TABELA DEMONSTRATIVA DE ACTUALIZAÇÃO AO WACC ({float(self._pack['wacc_pct']):.2f}%)"
            banner_desc = "Prova Matemática Ano-a-Ano do VAL (VPL) e do Payback Descontado — Conferência Manual [1]"
            tbl_hdrs2 = ["ANO (t)", "FLUXO FCFF_t", "FACTOR (1+r)^-t", "VALOR ACTUAL VA_t", "VA ACUMULADO", "EXPRESSÃO DE CÁLCULO"]
            callout_verify = (
                f"<b>Conferência Académica:</b> Somando a coluna <i>Valor Actual (VA_t)</i> de t=0 até "
                f"t={self._pack['horizon']}, obtém-se exactamente <b>{self._safe_money(self._pack['vpl'])}</b> (VAL). "
                f"Quando o <i>VA Acumulado</i> passa a positivo identifica-se o <b>Payback Descontado ({self._pack['payback_str']})</b>."
            )

        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(sub_h1, self.styles["ExecH2"]))
        fw_rows = [
            [
                f["topic"],
                Paragraph(f"<b>{f['formula']}</b><br/><font size='6.4' color='#475569'>{f['variables']}</font>", self.styles["ExecCell"]),
                Paragraph(f"<b>{f['substitution']}</b><br/><font size='6.4' color='#0F766E'><i>{note_prefix}: {f['pedagogical_note']}</i></font>", self.styles["ExecCell"]),
            ]
            for f in self._pack["formulas_walkthrough"]
        ]
        self.elements.append(self._exec_table(tbl_hdrs1, fw_rows, col_widths=[3.6 * cm, 6.4 * cm, 8.0 * cm]))
        self.elements.append(PageBreak())

        lbl_mod_ib = self._t("MÓDULO DIDÁCTICO I-B", "DIDACTIC MODULE I-B", "MODULE DIDACTIQUE I-B")
        self.elements.append(self._banner_header(lbl_mod_ib, banner_sub, banner_desc))
        self.elements.append(Spacer(1, 0.25 * cm))
        yr_lbl = self._t("Ano", "Year", "An")
        disc_rows = [
            [
                f"{yr_lbl} {row['year']}",
                self._safe_money_nowrap(row["fcff"]),
                f"{row['discount_factor']:.4f}",
                self._safe_money_nowrap(row["pv"]),
                self._safe_money_nowrap(row["cum_pv"]),
                row["formula_note"],
            ]
            for row in self._pack["discounting_schedule"]
        ]
        self.elements.append(
            self._exec_table(
                tbl_hdrs2,
                disc_rows,
                col_widths=[1.6 * cm, 3.2 * cm, 2.3 * cm, 3.2 * cm, 3.3 * cm, 4.4 * cm],
                h_pad=1.3,
            )
        )
        self.elements.append(Spacer(1, 0.3 * cm))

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
        self._footnote("[2] Damodaran, A. — Investment Valuation (Cash Flows, WACC, Sovereign Risk & Multiples).")
        if self._is_fr:
            self.elements.append(
                self._banner_header(
                    "MODULE DIDACTIQUE II",
                    "CONCEPTS CLÉS DE COURS & GLOSSAIRE MULTILINGUE (PT/EN/FR)",
                    "Pièges Méthodologiques Fréquents et Terminologie Internationale de Finance d'Entreprise [2]",
                )
            )
            h_concepts = "<b>B.1. Points d'Attention en Cours (Théorie vs. Pratique Bancaire)</b>"
            c_hdrs = ["CONCEPT FONDAMENTAL", "EXPLICATION PÉDAGOGIQUE POUR L'ÉTUDIANT"]
            h_gloss = "<b>B.2. Glossaire Académique & Sigles Essentiels (FR / EN)</b>"
            g_hdrs = ["SIGLE", "TERME INTERNATIONAL", "DÉFINITION & APPLICATION PRATIQUE"]
        elif self._is_en:
            self.elements.append(
                self._banner_header(
                    "DIDACTIC MODULE II",
                    "KEY CLASSROOM CONCEPTS & MULTILINGUAL GLOSSARY (PT/EN/FR)",
                    "Common Conceptual Pitfalls & International Corporate Finance Terminology [2]",
                )
            )
            h_concepts = "<b>B.1. Classroom Focus Points (Theory vs. Bankable Practice)</b>"
            c_hdrs = ["CORE CONCEPT", "DIDACTIC EXPLANATION FOR STUDENTS"]
            h_gloss = "<b>B.2. Academic Glossary & Core Acronyms (EN / PT)</b>"
            g_hdrs = ["ACRONYM", "INTERNATIONAL TERM", "DEFINITION & PRACTICAL USE"]
        else:
            self.elements.append(
                self._banner_header(
                    "MÓDULO DIDÁCTICO II",
                    "CONCEITOS-CHAVE DE AULA & GLOSSÁRIO TÉCNICO MULTILINGUE (PT/EN/FR)",
                    "Armadilhas Metodológicas Frequentes e Terminologia Internacional de Finanças Corporativas [2]",
                )
            )
            h_concepts = "<b>B.1. Pontos de Atenção em Sala de Aula (Teoria vs. Prática Bancária)</b>"
            c_hdrs = ["CONCEITO FUNDAMENTAL", "EXPLICAÇÃO DIDÁCTICA PARA O ESTUDANTE"]
            h_gloss = "<b>B.2. Glossário Académico & Siglas Essenciais (PT / EN)</b>"
            g_hdrs = ["SIGLA", "TERMO INTERNACIONAL (EN)", "DEFINIÇÃO & APLICAÇÃO PRÁTICA"]

        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(Paragraph(h_concepts, self.styles["ExecH2"]))
        c_rows = [
            [Paragraph(f"<b>{c['title']}</b>", self.styles["ExecCellBold"]), Paragraph(c["body"], self.styles["ExecCell"])]
            for c in self._pack["didactic_callouts"]
        ]
        self.elements.append(self._exec_table(c_hdrs, c_rows, col_widths=[6.0 * cm, 12.0 * cm]))
        self.elements.append(Spacer(1, 0.3 * cm))

        self.elements.append(Paragraph(h_gloss, self.styles["ExecH2"]))
        g_rows = [
            [Paragraph(f"<b>{sigla}</b>", self.styles["ExecCellBold"]), en_term, desc]
            for sigla, en_term, desc in self._pack["glossary"]
        ]
        self.elements.append(self._exec_table(g_hdrs, g_rows, col_widths=[2.6 * cm, 5.2 * cm, 10.2 * cm], h_pad=1.5))
        self.elements.append(PageBreak())

    def _build_academic_case_study_and_teacher_guide(self) -> None:
        p = self.data.project
        self._footnote("[4] Case Teaching Method (Harvard / IFC) — Applied Finance & Development Economics.")
        if self._is_fr:
            self.elements.append(
                self._banner_header(
                    "MODULE DIDACTIQUE III",
                    "CAHIER D'ÉTUDE DE CAS : EXERCICES DE SÉMINAIRE & D'EXAMEN",
                    f"Atelier Pratique Appliqué à «{p.name}» — Cahier de l'Étudiant [4]",
                )
            )
            q_hdrs = ["N°", "QUESTION ANALYTIQUE / DÉFI ÉTUDIANT", "OBJECTIF PÉDAGOGIQUE"]
        elif self._is_en:
            self.elements.append(
                self._banner_header(
                    "DIDACTIC MODULE III",
                    "CASE STUDY WORKBOOK: SEMINAR & EXAM QUESTIONS",
                    f"Applied Workshop on «{p.name}» — Student Workbook [4]",
                )
            )
            q_hdrs = ["NO.", "ANALYTICAL QUESTION / STUDENT CHALLENGE", "LEARNING OBJECTIVE"]
        else:
            self.elements.append(
                self._banner_header(
                    "MÓDULO DIDÁCTICO III",
                    "ROTEIRO DE ESTUDO DE CASO: EXERCÍCIOS PARA SALA DE AULA",
                    f"Seminário Prático Aplicado ao Projecto «{p.name}» — Guião do Estudante [4]",
                )
            )
            q_hdrs = ["N.º", "QUESTÃO / DESAFIO ANALÍTICO PARA OS ESTUDANTES", "OBJECTIVO PEDAGÓGICO"]

        self.elements.append(Spacer(1, 0.25 * cm))
        q_rows = [
            [
                f"Q{q['num']}",
                Paragraph(q["question"], self.styles["ExecCell"]),
                Paragraph(f"<i>{q['objective']}</i>", self.styles["ExecCell"]),
            ]
            for q in self._pack["case_study_questions"]
        ]
        self.elements.append(self._exec_table(q_hdrs, q_rows, col_widths=[1.0 * cm, 11.4 * cm, 5.6 * cm]))
        self.elements.append(PageBreak())

        if self.include_teacher_guide:
            if self._is_fr:
                self._footnote("[1][2][5] Corrigé calculé dynamiquement en régime SSoT à partir des flux et sensibilités du projet.")
                self.elements.append(
                    self._banner_header(
                        "GUIDE ENSEIGNANT",
                        "CORRIGÉ TYPE & BARÈME PÉDAGOGIQUE COMMENTÉ",
                        "Réponses Modèles Calculées Directement sur les Flux & Sensibilités du Cas [Copie Enseignant]",
                    )
                )
                ans_hdrs = ["N°", "COMPÉTENCE ÉVALUÉE", "RÉPONSE MODÈLE / CORRIGÉ COMMENTÉ"]
                topic_lbl = "Axe"
            elif self._is_en:
                self._footnote("[1][2][5] Solution key dynamically computed under Single Source of Truth (SSoT) cash flows.")
                self.elements.append(
                    self._banner_header(
                        "INSTRUCTOR GUIDE",
                        "SOLUTION KEY & TEACHING GRADING NOTES",
                        "Model Answers Derived Directly from Case Cash Flows & Sensitivities [Instructor Copy]",
                    )
                )
                ans_hdrs = ["NO.", "COMPETENCY ASSESSED", "MODEL ANSWER / GRADING KEY"]
                topic_lbl = "Focus"
            else:
                self._footnote("[1][2][5] Gabarito calculado dinamicamente em regime SSoT a partir dos fluxos e sensibilidades.")
                self.elements.append(
                    self._banner_header(
                        "MÓDULO DO DOCENTE",
                        "FOLHA DE SOLUÇÕES & GABARITO COMENTADO DO PROFESSOR",
                        "Critérios de Correcção e Respostas Resolvidas com os Dados Reais do Caso [Uso Exclusivo do Docente]",
                    )
                )
                ans_hdrs = ["N.º", "COMPETÊNCIA AVALIADA", "RESPOSTA MODELO / GABARITO COMENTADO"]
                topic_lbl = "Tópico"

            self.elements.append(Spacer(1, 0.25 * cm))
            ans_rows = [
                [
                    f"Q{q['num']}",
                    Paragraph(f"<b>{topic_lbl}:</b> {q['objective']}", self.styles["ExecCell"]),
                    Paragraph(q["teacher_answer"], self.styles["ExecCell"]),
                ]
                for q in self._pack["case_study_questions"]
            ]
            self.elements.append(self._exec_table(ans_hdrs, ans_rows, col_widths=[1.0 * cm, 4.8 * cm, 12.2 * cm]))
            self.elements.append(PageBreak())

    def _build_academic_bibliography(self) -> None:
        if self._is_fr:
            self._footnote("[1]–[7] Manuels Internationaux de Finance, Normes IFRS & Cadres Réglementaires des IFD Africaines.")
            self.elements.append(
                self._banner_header(
                    "BIBLIOGRAPHIE",
                    "RÉFÉRENCES ACADÉMIQUES, NORMES & CADRE RÉGLEMENTAIRE AFRICAIN",
                    "Bibliographie Universitaire Recommandée & Standards Financiers Continentaux [1]–[7]",
                )
            )
            bib_hdrs = ["RÉF.", "AUTEUR / INSTITUTION", "OUVRAGE / NORME", "APPLICATION DIDACTIQUE"]
            note_txt = (
                "<b>Note d'Intégrité Académique :</b> Ce Cahier Universitaire a été généré sous architecture Single Source of Truth "
                "(SSoT) par ViabilizA+ Africa, garantissant une reproductibilité exacte pour l'enseignement supérieur et la recherche."
            )
        elif self._is_en:
            self._footnote("[1]–[7] International Finance Textbooks, IFRS Standards & African DFI Regulatory Frameworks.")
            self.elements.append(
                self._banner_header(
                    "BIBLIOGRAPHY",
                    "ACADEMIC REFERENCES, STANDARDS & AFRICAN REGULATORY FRAMEWORK",
                    "Recommended University Reading List & Continental Financial Standards [1]–[7]",
                )
            )
            bib_hdrs = ["REF.", "AUTHOR / INSTITUTION", "WORK / STANDARD", "DIDACTIC APPLICATION"]
            note_txt = (
                "<b>Academic Integrity Note:</b> This University Case Workbook was generated under Single Source of Truth "
                "(SSoT) computation by ViabilizA+ Africa, ensuring exact reproducibility for university teaching and research."
            )
        else:
            self._footnote("[1]–[7] Fontes Académicas Internacionais e Quadro Normativo Nacional / Africano.")
            self.elements.append(
                self._banner_header(
                    "BIBLIOGRAFIA",
                    "REFERÊNCIAS ACADÉMICAS, MANUAIS & QUADRO NORMATIVO",
                    "Bibliografia Recomendada para Disciplinas Universitárias em África [1]–[7]",
                )
            )
            bib_hdrs = ["REF.", "AUTOR / INSTITUIÇÃO", "OBRA / NORMA", "APLICAÇÃO DIDÁCTICA NO ESTUDO"]
            note_txt = (
                "<b>Nota Académica de Integridade:</b> Este Caderno Universitário foi gerado em regime "
                "Single Source of Truth (SSoT) pela plataforma ViabilizA+ África, garantindo reprodutibilidade exacta."
            )

        self.elements.append(Spacer(1, 0.3 * cm))
        bib_rows = [[f"[{num}]", author, title, scope] for num, author, title, scope in self._pack["bibliography"]]
        self.elements.append(self._exec_table(bib_hdrs, bib_rows, col_widths=[1.1 * cm, 4.4 * cm, 5.8 * cm, 6.7 * cm]))
        self.elements.append(Spacer(1, 0.35 * cm))
        self.elements.append(Paragraph(note_txt, self.styles["ExecBody"]))

    def _populate_academic_story(self, toc_registry: dict | None = None) -> None:
        self.elements = []
        self._build_page1_cover()
        self._build_page1b_inner_guard()
        self._build_academic_toc_and_objectives(toc_registry=toc_registry)
        self.elements.append(SectionEntryAnchor("1", self._t("Sumário Executivo", "Executive Summary", "Résumé Exécutif"), group="sec"))
        self._build_page3_executive_summary_and_kpis()
        self._build_expansion_appraisal_section()
        self.elements.append(SectionEntryAnchor("2", self._t("Mercado & Contexto Económico", "Market & Economic Context", "Marché & Contexte Économique"), group="sec"))
        self._build_page4_business_and_market()
        self._build_page4b_economic_environment_and_vab()
        self._build_page5_strategic_swot_regulatory()
        self.elements.append(SectionEntryAnchor("3", self._t("CAPEX & DRE", "CAPEX & Income Statement", "CAPEX & Compte de Résultat"), group="sec"))
        self._build_page6_capex_opex_financing()
        self._build_page7_income_statement_dre()
        self.elements.append(SectionEntryAnchor("4", self._t("Fluxo de Caixa & Balanço", "Cash Flow & Balance", "Flux de Trésorerie & Bilan"), group="sec"))
        self._build_page8_cash_flows_and_dscr()
        self._build_page8b_balance_sheet_and_charts()
        self._build_page8c_financial_ratios_and_liquidity()
        self.elements.append(SectionEntryAnchor("5", self._t("Risco & Monte Carlo", "Risk & Monte Carlo", "Risque & Monte-Carlo"), group="sec"))
        self._build_page9_risk_sensitivity_monte_carlo()
        self.elements.append(SectionEntryAnchor("6", self._t("Dívida & Custos", "Debt & Cost Schedule", "Dette & Inventaire des Coûts"), group="sec"))
        self._build_page9c_debt_amortization_schedule()
        self._build_page9f_detailed_cost_inventory()
        self.elements.append(SectionEntryAnchor("M1", self._t("Memória de Cálculo", "Open-Box Math", "Calculs Boîte Ouverte"), group="sec"))
        self._build_academic_calculation_memory()
        self.elements.append(SectionEntryAnchor("M2", self._t("Glossário", "Glossary", "Glossaire"), group="sec"))
        self._build_academic_glossary_and_concepts()
        self.elements.append(SectionEntryAnchor("M3", self._t("Estudo de Caso & Gabarito", "Case Study & Key", "Étude de Cas & Corrigé"), group="sec"))
        self._build_academic_case_study_and_teacher_guide()
        self._build_page11_honor_declaration_and_certification()
        self.elements.append(SectionEntryAnchor("BIB", self._t("Bibliografia", "Bibliography", "Bibliographie"), group="sec"))
        self._build_academic_bibliography()
        self._build_back_cover()

    def build(self) -> bytes:
        """Gera o Relatório Académico & Universitário completo (2 passagens para índice dinâmico exacto)."""
        doc_title = self._t(
            f"Estudo Académico & Didáctico — {self.data.project.name}",
            f"University Case Study & Workbook — {self.data.project.name}",
            f"Étude Académique & Cahier d'Exercices — {self.data.project.name}",
        )

        def _make_doc(out_buf: io.BytesIO) -> SimpleDocTemplate:
            return SimpleDocTemplate(
                out_buf,
                pagesize=A4,
                leftMargin=1.5 * cm,
                rightMargin=1.5 * cm,
                topMargin=1.4 * cm,
                bottomMargin=2.15 * cm,
                title=doc_title,
                author="ViabilizA+ Academia",
            )

        prefix = self._t("Caso Académico:", "Academic Case:", "Cas Académique :")

        def _make_canvas_factory(toc_reg: dict | None):
            def make_canvas(*args, **kwargs):
                c = InternationalNumberedCanvas(*args, **kwargs)
                c.theme = self.theme
                c.project_name = f"{prefix} {self.data.project.name}"
                c.company_name = self.data.project.company_name or ""
                c.company_tax_id = self.data.project.company_tax_id
                c.currency = self.currency
                c.sector = self.data.project.sector
                c.promoter_type = getattr(self.data.project, "promoter_type", None)
                c.report_kind = "academic"
                c.teaser_mode = False
                c.lang = self.lang
                c.country_label = self._country_name
                c.sector_label = self._sector_pt
                c.toc_registry = toc_reg
                return c

            return make_canvas

        # Passagem 1: recolhe paginação real
        toc_registry: dict = {"sections": [], "figures": [], "tables": [], "frozen": False}
        self._populate_academic_story(toc_registry)
        _make_doc(io.BytesIO()).build(self.elements, canvasmaker=_make_canvas_factory(toc_registry))
        toc_registry["frozen"] = True

        # Passagem 2: renderiza índice exacto
        buffer = io.BytesIO()
        self._populate_academic_story(toc_registry)
        _make_doc(buffer).build(self.elements, canvasmaker=_make_canvas_factory(toc_registry))
        return buffer.getvalue()
