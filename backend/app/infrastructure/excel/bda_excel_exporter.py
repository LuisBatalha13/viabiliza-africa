from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)


class BdaExcelExporter:
    """Exportação oficial no modelo Formulário BDA (`BDA_Formulario` .xlsx).

    Espelha as folhas e regras oficiais do Banco de Desenvolvimento de Angola (BDA):
      Inicial · Instruções · Checklist 501 · Empresa · Projecto · Garantias ·
      Pl. Financiamento · Pressupostos · Analise SWOT · Mapas - EP ·
      Mapas - CF · Mapas - BP · Indicadores
    """

    BDA_ORANGE = "D95F02"
    BDA_DARK = "1E293B"
    BDA_GOLD = "F59E0B"
    BDA_SOFT = "FFF7ED"
    ALT_BG = "F8FAFC"
    TOTAL_BG = "FFEDD5"
    OK_BG = "DCFCE7"
    OK_FG = "166534"
    WARN_BG = "FEF3C7"
    WARN_FG = "92400E"
    BAD_BG = "FEE2E2"
    BAD_FG = "991B1B"
    BORDER_HEX = "CBD5E1"
    WHITE = "FFFFFF"

    def export(self, data: ReportDataBundle) -> bytes:
        self.data = data
        self.p = data.project
        self.cf = data.cash_flows or {}
        self.summary = data.indicators_summary or {}
        self.assump = data.assumptions or {}
        self.fx = float(data.exchange_rate or 1.0)
        self.currency = data.report_currency or self.p.currency or "USD"
        self.lang = normalize_report_lang(data.report_language)
        self.horizon = self._resolve_horizon()
        self.generated_at = datetime.now(timezone.utc)
        self._styles = self._build_styles()

        wb = Workbook()
        ws_init = wb.active
        ws_init.title = "Inicial"
        ws_instr = wb.create_sheet("Instruções")
        ws_chk = wb.create_sheet("Checklist 501")
        ws_emp = wb.create_sheet("Empresa")
        ws_proj = wb.create_sheet("Projecto")
        ws_gar = wb.create_sheet("Garantias")
        ws_fin = wb.create_sheet("Pl. Financiamento")
        ws_press = wb.create_sheet("Pressupostos")
        ws_swot = wb.create_sheet("Analise SWOT")
        ws_ep = wb.create_sheet("Mapas - EP")
        ws_cf = wb.create_sheet("Mapas - CF")
        ws_bp = wb.create_sheet("Mapas - BP")
        ws_ind = wb.create_sheet("Indicadores")

        # Construção por ordem de dependência ou referências cruzadas explícitas
        self._sheet_instrucoes(ws_instr)
        self._sheet_checklist(ws_chk)
        self._sheet_empresa(ws_emp)
        self._sheet_projecto(ws_proj)
        self._sheet_pressupostos(ws_press)
        self._sheet_swot(ws_swot)
        self._sheet_plano_financiamento(ws_fin)
        self._sheet_garantias(ws_gar)
        self._sheet_mapas_ep(ws_ep)
        self._sheet_mapas_cf(ws_cf)
        self._sheet_mapas_bp(ws_bp)
        self._sheet_indicadores(ws_ind)
        self._sheet_inicial(ws_init)

        for ws in wb.worksheets:
            ws.views.sheetView[0].showGridLines = True

        buf = BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def _t(self, pt: str, en: str, fr: str | None = None) -> str:
        return trilingue(self.lang, pt, en, fr)

    @staticmethod
    def _num(val: Any, default: float = 0.0) -> float:
        if val is None or val == "":
            return default
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _m(self, val: Any, default: float = 0.0) -> float:
        return round(self._num(val, default) * self.fx, 2)

    def _resolve_horizon(self) -> int:
        yrs = self.cf.get("years") or []
        op = [int(y) for y in yrs if isinstance(y, (int, float)) and int(y) >= 1]
        if op:
            return max(op)
        return max(int(self.p.horizon_years or 5), 1)

    def _series(self, key: str) -> list[float]:
        arr = self.cf.get(key) or []
        if not isinstance(arr, list):
            return [0.0] * self.horizon
        vals = arr[1:] if len(arr) == self.horizon + 1 else arr[: self.horizon]
        out = [self._m(v, 0.0) for v in vals]
        while len(out) < self.horizon:
            out.append(0.0)
        return out

    def _build_styles(self) -> dict[str, Any]:
        thin = Side(style="thin", color=self.BORDER_HEX)
        med_orange = Side(style="medium", color=self.BDA_ORANGE)
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        total_border = Border(left=thin, right=thin, top=thin, bottom=med_orange)
        return {
            "banner": PatternFill("solid", fgColor=self.BDA_ORANGE),
            "dark_hdr": PatternFill("solid", fgColor=self.BDA_DARK),
            "sub_hdr": PatternFill("solid", fgColor=self.BDA_SOFT),
            "alt": PatternFill("solid", fgColor=self.ALT_BG),
            "total": PatternFill("solid", fgColor=self.TOTAL_BG),
            "ok": PatternFill("solid", fgColor=self.OK_BG),
            "warn": PatternFill("solid", fgColor=self.WARN_BG),
            "bad": PatternFill("solid", fgColor=self.BAD_BG),
            "f_banner": Font(name="Calibri", size=13, bold=True, color=self.WHITE),
            "f_sub": Font(name="Calibri", size=9.5, italic=True, color=self.BDA_SOFT),
            "f_th": Font(name="Calibri", size=10, bold=True, color=self.WHITE),
            "f_sec": Font(name="Calibri", size=10.5, bold=True, color=self.BDA_ORANGE),
            "f_lbl": Font(name="Calibri", size=10, bold=True, color=self.BDA_DARK),
            "f_val": Font(name="Calibri", size=10, bold=False, color=self.BDA_DARK),
            "f_tot": Font(name="Calibri", size=10, bold=True, color=self.BDA_DARK),
            "f_ok": Font(name="Calibri", size=10, bold=True, color=self.OK_FG),
            "f_warn": Font(name="Calibri", size=10, bold=True, color=self.WARN_FG),
            "f_bad": Font(name="Calibri", size=10, bold=True, color=self.BAD_FG),
            "border": border,
            "total_border": total_border,
            "num_fmt": "#,##0.00",
            "pct_fmt": "0.00%",
        }

    def _banner(self, ws, title: str, subtitle: str, max_col: int = 8) -> int:
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
        c1 = ws.cell(1, 1, f"{self._t('BANCO DE DESENVOLVIMENTO DE ANGOLA (BDA)', 'DEVELOPMENT BANK OF ANGOLA (BDA)', 'BANQUE DE DÉVELOPPEMENT D’ANGOLA (BDA)')} · {title}")
        c1.fill = self._styles["banner"]
        c1.font = self._styles["f_banner"]
        c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 28

        c2 = ws.cell(
            2,
            1,
            f"{subtitle} | {self._t('Projecto', 'Project', 'Projet')}: {self.p.name} | {self._t('Moeda', 'Currency', 'Devise')}: {self.currency} | {self._t('Gerado', 'Generated', 'Généré le')}: {self.generated_at.strftime('%d/%m/%Y')}",
        )
        c2.fill = self._styles["dark_hdr"]
        c2.font = self._styles["f_sub"]
        c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 20
        return 4

    def _style_header_row(self, ws, row: int, headers: list[str]) -> None:
        ws.row_dimensions[row].height = 22
        for idx, text in enumerate(headers, start=1):
            c = ws.cell(row, idx, text)
            c.fill = self._styles["dark_hdr"]
            c.font = self._styles["f_th"]
            c.border = self._styles["border"]
            c.alignment = Alignment(horizontal="center" if idx > 1 else "left", vertical="center", wrap_text=True)

    def _apply_col_widths(self, ws, widths: dict[int, float]) -> None:
        for col_idx, width in widths.items():
            ws.column_dimensions[get_column_letter(col_idx)].width = width

    def _sheet_inicial(self, ws) -> None:
        r = self._banner(
            ws,
            self._t(
                "FSC · FORMULÁRIO DE SOLICITAÇÃO DE CRÉDITO (PÁGINA INICIAL)",
                "FSC · CREDIT APPLICATION FORM (COVER SHEET)",
                "FSC · FORMULAIRE DE DEMANDE DE CRÉDIT (PAGE D’ACCUEIL)",
            ),
            self._t("Painel Executivo & Controlo BDA", "Executive Dashboard & BDA Controls", "Tableau de Bord Exécutif & Contrôle BDA"),
            max_col=4,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("CAMPO / INDICADOR OFICIAL BDA", "OFFICIAL BDA FIELD / INDICATOR", "CHAMP / INDICATEUR OFFICIEL BDA"),
                self._t("VALOR / FÓRMULA", "VALUE / FORMULA", "VALEUR / FORMULE"),
                self._t("CRITÉRIO REGULAMENTAR BDA", "BDA REGULATORY CRITERION", "CRITÈRE RÉGLEMENTAIRE BDA"),
                self._t("OBSERVAÇÕES", "NOTES", "OBSERVATIONS"),
            ],
        )
        r += 1
        eq_ratio = (100.0 - self._num(self.assump.get("debt_ratio"), 40.0)) / 100.0
        last_col = get_column_letter(2 + self.horizon - 1)
        complete_lbl = self._t("Completo", "Complete", "Complet")
        incomplete_lbl = self._t("Incompleto", "Incomplete", "Incomplet")
        comply_lbl = self._t("Cumpre", "Compliant", "Conforme")
        noncomply_lbl = self._t("Não Cumpre", "Non-Compliant", "Non Conforme")
        comply10_lbl = self._t("Cumpre (>=10%)", "Compliant (>=10%)", "Conforme (>=10%)")
        noncomply10_lbl = self._t("Não Cumpre (<10%)", "Non-Compliant (<10%)", "Non Conforme (<10%)")
        no_lbl = self._t("Não", "No", "Non")
        rows = [
            (
                self._t("Tipologia de Candidato", "Applicant Type", "Type de Candidat"),
                self._t("Pessoa Colectiva (Sociedade Comercial)", "Corporate Entity (Commercial Company)", "Personne Morale (Société Commerciale)"),
                self._t("FSC Secção Inicial", "FSC Cover Section", "FSC Section Initiale"),
                self.p.company_name or self.p.name,
            ),
            (
                self._t("Tipologia de Financiamento", "Financing Type", "Type de Financement"),
                self._t("Projecto de Investimento Produtivo / Expansão", "Productive Investment / Expansion Project", "Projet d’Investissement Productif / Expansion"),
                self._t("Elegibilidade BDA", "BDA Eligibility", "Éligibilité BDA"),
                (self.p.sector or "").replace("_", " ").title(),
            ),
            (
                self._t("Entidade Promotora", "Promoting Entity", "Entité Promotrice"),
                "=Empresa!B5",
                self._t("Identificação Fiscal", "Tax Identification", "Identification Fiscale"),
                f"{self._t('NIF', 'Tax ID', 'NIF')}: {self.p.company_tax_id or self._t('Em tramitação', 'Pending', 'En cours')}",
            ),
            (
                self._t("Estado do Formulário", "Form Status", "Statut du Formulaire"),
                f'=IF(COUNTA(\'Checklist 501\'!A5:A14)>=10,"{complete_lbl}","{incomplete_lbl}")',
                self._t("Preenchimento Integral", "Full Completion", "Remplissage Intégral"),
                self._t("Todas as folhas preenchidas via SSoT", "All sheets populated via SSoT", "Toutes les feuilles remplies via SSoT"),
            ),
            (
                self._t("Investimento Total do Projecto (I₀)", "Total Project Investment (I₀)", "Investissement Total du Projet (I₀)"),
                "='Pl. Financiamento'!B5",
                "CAPEX + NFM₀",
                f"{self._t('Moeda Plano', 'Plan Currency', 'Devise du Plan')}: {self.currency}",
            ),
            (
                self._t("Financiamento Solicitado ao BDA", "BDA Loan Requested", "Financement Demandé à la BDA"),
                "='Pl. Financiamento'!B6",
                self._t("Crédito em Kwanzas (AOA)", "Credit in Kwanzas (AOA)", "Crédit en Kwanzas (AOA)"),
                f"{self._t('Taxa Juro', 'Interest Rate', 'Taux d’Intérêt')}: {self._num(self.assump.get('interest_rate'), 15.0):.1f}%",
            ),
            (
                self._t("Recursos Próprios (%)", "Promoter Equity (%)", "Fonds Propres (%)"),
                "='Pl. Financiamento'!C7",
                self._t("Mínimo Obrigatório >= 10%", "Mandatory Minimum >= 10%", "Minimum Obligatoire >= 10%"),
                f'=IF(\'Pl. Financiamento\'!C7>=0.1,"{comply10_lbl}","{noncomply10_lbl}")',
            ),
            (
                self._t("Regra Recursos Próprios BDA (>= 10%)", "BDA Equity Rule (>= 10%)", "Règle Fonds Propres BDA (>= 10%)"),
                f'=IF(\'Pl. Financiamento\'!C7>=0.1,"{comply_lbl}","{noncomply_lbl}")',
                self._t("Normativo BDA (>= 10%)", "BDA Regulation (>= 10%)", "Règlement BDA (>= 10%)"),
                f"{self._t('Equity actual', 'Current equity', 'Fonds propres actuels')}: {eq_ratio*100:.1f}%",
            ),
            (
                self._t("Cash-Flow Acumulado no Último Ano", "Cumulative Cash Flow (Final Year)", "Cash-Flow Cumulé (Dernière Année)"),
                f"='Mapas - CF'!{last_col}14",
                self._t("Sustentabilidade de Tesouraria", "Treasury Sustainability", "Soutien de Trésorerie"),
                f"{self._t('Horizonte', 'Horizon', 'Horizon')}: {self.horizon} {self._t('anos', 'years', 'ans')}",
            ),
            (
                self._t("Cumprimento do Serviço da Dívida", "Debt Service Compliance", "Respect du Service de la Dette"),
                f'=IF(COUNTIF(\'Mapas - CF\'!B17:{last_col}17,"{no_lbl}")>0,"{noncomply_lbl}","{comply_lbl}")',
                self._t("DSCR & Cobertura Fluxos", "DSCR & Cash Flow Coverage", "DSCR & Couverture des Flux"),
                self._t("Verifica cobertura em todos os anos", "Checks coverage across all years", "Vérifie la couverture sur toutes les années"),
            ),
            (
                self._t("Hash de Autenticação Digital", "Digital Authentication Hash", "Empreinte d’Authentification Numérique"),
                self.data.verification_hash or self._t("N/D", "N/A", "N/D"),
                self._t("Integridade SHA-256", "SHA-256 Integrity", "Intégrité SHA-256"),
                self._t("Verificável no portal ViabilizA+", "Verifiable on ViabilizA+ portal", "Vérifiable sur le portail ViabilizA+"),
            ),
        ]
        for idx, (lbl, val, crit, obs) in enumerate(rows):
            ws.row_dimensions[r].height = 21
            bg = self._styles["alt"] if idx % 2 == 1 else None
            for col_i, cell_val in enumerate((lbl, val, crit, obs), start=1):
                c = ws.cell(r, col_i, cell_val)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if col_i == 1 else self._styles["f_val"]
                if bg:
                    c.fill = bg
                if col_i == 2 and idx in (4, 5, 8):
                    c.number_format = self._styles["num_fmt"]
                elif col_i == 2 and idx == 6:
                    c.number_format = self._styles["pct_fmt"]
            r += 1
        self._apply_col_widths(ws, {1: 38, 2: 34, 3: 32, 4: 38})

    def _sheet_instrucoes(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("INSTRUÇÕES OFICIAIS DE PREENCHIMENTO", "OFFICIAL COMPLETION INSTRUCTIONS", "INSTRUCTIONS OFFICIELLES DE REMPLISSAGE"),
            self._t("Guia BDA_MU_Formulario_v0.5", "BDA_MU_Formulario_v0.5 Guide", "Guide BDA_MU_Formulario_v0.5"),
            max_col=3,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("TEMA / SECÇÃO BDA", "BDA TOPIC / SECTION", "THÈME / SECTION BDA"),
                self._t("REGRA OFICIAL DO BANCO DE DESENVOLVIMENTO DE ANGOLA", "OFFICIAL DEVELOPMENT BANK OF ANGOLA RULE", "RÈGLE OFFICIELLE DE LA BANQUE DE DÉVELOPPEMENT D’ANGOLA"),
                self._t("APLICAÇÃO NESTE MODELO", "APPLICATION IN THIS MODEL", "APPLICATION DANS CE MODÈLE"),
            ],
        )
        r += 1
        rules = [
            (
                self._t("Moeda do Financiamento", "Financing Currency", "Devise du Financement"),
                self._t(
                    "Todos os financiamentos concedidos pelo BDA são contratados em Kwanzas (AOA). O Plano de Negócios pode ser apresentado em USD ou AOA.",
                    "All BDA loans are contracted in Angolan Kwanzas (AOA). The Business Plan may be submitted in USD or AOA.",
                    "Tous les financements accordés par la BDA sont contractés en Kwanzas (AOA). Le Plan d’Affaires peut être présenté en USD ou en AOA.",
                ),
                self._t(
                    f"Plano gerado em {self.currency} (taxa {self.fx:.4f}).",
                    f"Plan generated in {self.currency} (rate {self.fx:.4f}).",
                    f"Plan généré en {self.currency} (taux {self.fx:.4f}).",
                ),
            ),
            (
                self._t("Recursos Próprios Mínimos", "Minimum Promoter Equity", "Fonds Propres Minimums"),
                self._t(
                    "Participação mínima obrigatória de 10% do investimento total em capitais próprios do promotor.",
                    "Mandatory minimum promoter equity contribution of 10% of total investment.",
                    "Participation minimale obligatoire de 10 % de l’investissement total en fonds propres du promoteur.",
                ),
                self._t(
                    "Verificado automaticamente na folha 'Pl. Financiamento'.",
                    "Automatically verified in the 'Pl. Financiamento' sheet.",
                    "Vérifié automatiquement dans la feuille 'Pl. Financiamento'.",
                ),
            ),
            (
                self._t("Elegibilidade de Activos", "Asset Eligibility", "Éligibilité des Actifs"),
                self._t(
                    "O BDA apenas financia bens e equipamentos em estado NOVO (proibido equipamento usado ou refinanciamento de dívidas).",
                    "BDA only finances BRAND-NEW goods and equipment (used equipment and debt refinancing are ineligible).",
                    "La BDA finance uniquement des biens et équipements NEUFS (équipements d’occasion et refinancement de dettes exclus).",
                ),
                self._t(
                    "Itens CAPEX validados com factura pró-forma.",
                    "CAPEX items validated against pro-forma invoices.",
                    "Postes CAPEX validés sur facture pro-forma.",
                ),
            ),
            (
                self._t("Período de Carência & Maturidade", "Grace Period & Maturity", "Période de Différé & Maturité"),
                self._t(
                    "Carência de capital (com pagamento ou capitalização de juros) e maturidade compatível com o retorno operacional.",
                    "Principal grace period (with interest payment or capitalization) and maturity aligned with operational payback.",
                    "Différé d’amortissement du capital (avec paiement ou capitalisation des intérêts) et maturité alignée sur le rendement opérationnel.",
                ),
                self._t(
                    f"Horizonte configurado: {self.horizon} anos.",
                    f"Configured horizon: {self.horizon} years.",
                    f"Horizon configuré : {self.horizon} ans.",
                ),
            ),
            (
                self._t("Cumprimento do Serviço da Dívida", "Debt Service Compliance", "Respect du Service de la Dette"),
                self._t(
                    "O Cash Flow operacional deve cobrir o reembolso de capital e juros ao longo de toda a vida útil do crédito.",
                    "Operating Cash Flow must cover principal and interest repayments throughout the entire life of the loan.",
                    "Le Cash-Flow opérationnel doit couvrir le remboursement du capital et des intérêts sur toute la durée du crédit.",
                ),
                self._t(
                    "Controlado automaticamente na folha 'Mapas - CF' linha 17.",
                    "Automatically monitored in the 'Mapas - CF' sheet, row 17.",
                    "Contrôlé automatiquement dans la feuille 'Mapas - CF', ligne 17.",
                ),
            ),
        ]
        for idx, row_vals in enumerate(rules):
            ws.row_dimensions[r].height = 28
            for ci, v in enumerate(row_vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                c.alignment = Alignment(wrap_text=True, vertical="center")
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 30, 2: 65, 3: 42})

    def _sheet_checklist(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("CHECKLIST OFICIAL DE DOCUMENTOS (MODELO 501)", "OFFICIAL DOCUMENT CHECKLIST (FORM 501)", "LISTE DE CONTRÔLE OFFICIELLE DES DOCUMENTS (MODÈLE 501)"),
            self._t("Candidatura & Pré-Desembolso BDA", "BDA Application & Pre-Disbursement", "Candidature & Pré-Décaissement BDA"),
            max_col=4,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("FASE / GRUPO BDA", "BDA PHASE / GROUP", "PHASE / GROUPE BDA"),
                self._t("DOCUMENTO EXIGIDO (MODELO 501)", "REQUIRED DOCUMENT (FORM 501)", "DOCUMENT EXIGÉ (MODÈLE 501)"),
                self._t("ESTADO", "STATUS", "STATUT"),
                self._t("OBSERVAÇÕES", "NOTES", "OBSERVATIONS"),
            ],
        )
        r += 1
        to_attach = self._t("A Anexar", "To Attach", "À Joindre")
        grp_co = self._t("I. Candidatura (Empresa)", "I. Application (Company)", "I. Candidature (Entreprise)")
        grp_pr = self._t("I. Candidatura (Projecto)", "I. Application (Project)", "I. Candidature (Projet)")
        items = [
            (grp_co, self._t("Carta de Solicitação de Crédito + Formulário BDA preenchido", "Credit Request Letter + Completed BDA Form", "Lettre de Demande de Crédit + Formulaire BDA rempli"), self._t("Preparado", "Prepared", "Préparé"), self._t("Gerado via ViabilizA+", "Generated via ViabilizA+", "Généré via ViabilizA+")),
            (grp_co, self._t("Cópia BI, NIF e Registo Criminal dos Sócios e Gestores + CVs", "ID, Tax ID & Criminal Record of Shareholders and Managers + CVs", "Copies CNI, NIF et Casier Judiciaire des Associés & Dirigeants + CV"), to_attach, self._t("Incluir cônjuges se aplicável", "Include spouses if applicable", "Inclure les conjoints le cas échéant")),
            (grp_co, self._t("Certidão Constituição (DR), Estatutos, Registo Comercial, NIF e Alvará", "Incorporation Gazette, Bylaws, Commercial Registry, Tax ID & License", "Acte de Constitution, Statuts, Registre du Commerce, NIF & Licence"), to_attach, self._t("Cópia autenticada", "Certified copy", "Copie certifiée conforme")),
            (grp_co, self._t("Certidão Regularizada AGT (Impostos) e INSS (Segurança Social)", "AGT Tax Clearance & INSS Social Security Clearance Certificates", "Attestations de Régularité Fiscale (AGT) et Sociale (INSS)"), to_attach, self._t("Validade em vigor", "Currently valid", "En cours de validité")),
            (grp_co, self._t("Identificação do Beneficiário Efectivo (Ultimate Owner) & IBAN Empresa", "Ultimate Beneficial Owner (UBO) Identification & Company IBAN", "Identification du Bénéficiaire Effectif (UBO) & IBAN de l’Entreprise"), to_attach, self._t("Compliance BNA/BDA", "BNA/BDA Compliance", "Conformité BNA/BDA")),
            (grp_pr, self._t("EVTEF Completo (8 Capítulos) + Facturas Pró-Forma de Bens NOVOS", "Full EVTEF Feasibility Study (8 Chapters) + Pro-Forma Invoices (NEW Assets)", "Étude EVTEF Complète (8 Chapitres) + Factures Pro-Forma d’Actifs NEUFS"), self._t("Concluído", "Completed", "Terminé"), self._t("PDF EVTEF + Mapas Excel", "EVTEF PDF + Excel Schedules", "PDF EVTEF + Tableaux Excel")),
            (grp_pr, self._t("Declaração de Conformidade Ambiental (Art.º 28.º Dec. Pres. 117/20)", "Environmental Compliance Statement (Art. 28 Pres. Decree 117/20)", "Déclaration de Conformité Environnementale (Art. 28 Décr. Prés. 117/20)"), self._t("A Verificar", "To Verify", "À Vérifier"), self._t("Consoante categoria ambiental", "According to environmental category", "Selon la catégorie environnementale")),
            (self._t("I. Candidatura (Financ.)", "I. Application (Finance)", "I. Candidature (Financ.)"), self._t("Comprovativos de capacidade de aporte dos Recursos Próprios (>= 10%)", "Proof of Promoter Equity Contribution Capacity (>= 10%)", "Justificatifs de capacité d’apport des Fonds Propres (>= 10%)"), to_attach, self._t("Extractos/Imobilizado", "Bank statements / Fixed assets", "Relevés bancaires / Immobilisations")),
            (self._t("I. Candidatura (Decisão)", "I. Application (Decision)", "I. Candidature (Décision)"), self._t("Acta de Deliberação dos Sócios aprovando crédito e garantias", "Shareholders’ Resolution approving credit facility and collateral", "Procès-Verbal des Associés approuvant le crédit et les garanties"), to_attach, self._t("Assinada pelos sócios", "Signed by shareholders", "Signé par les associés")),
            (self._t("II. Pré-Desembolso", "II. Pre-Disbursement", "II. Pré-Décaissement"), self._t("Alvará Sectorial (IDF/Pescas/Minas/Indústria) + Registo Hipoteca/Penhor", "Sector License (Forestry/Fisheries/Mining/Industry) + Mortgage/Pledge Registration", "Licence Sectorielle + Inscription Hypothèque/Nantissement"), self._t("Pós-Aprovação", "Post-Approval", "Post-Approbation"), self._t("Obrigatório antes do 1º desembolso", "Mandatory prior to 1st disbursement", "Obligatoire avant le 1er décaissement")),
        ]
        for idx, (grp, doc, st, obs) in enumerate(items):
            ws.row_dimensions[r].height = 22
            for ci, v in enumerate((grp, doc, st, obs), start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 28, 2: 64, 3: 18, 4: 34})

    def _sheet_empresa(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("APRESENTAÇÃO DA PESSOA COLECTIVA (EMPRESA)", "CORPORATE ENTITY PROFILE (COMPANY)", "PRÉSENTATION DE LA PERSONNE MORALE (ENTREPRISE)"),
            self._t("Identificação, Contactos e Representação", "Identification, Contacts & Legal Representation", "Identification, Contacts & Représentation Légale"),
            max_col=3,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("CAMPO OFICIAL BDA", "OFFICIAL BDA FIELD", "CHAMP OFFICIEL BDA"),
                self._t("DADO DO PROMOTOR", "PROMOTER INFORMATION", "DONNÉES DU PROMOTEUR"),
                self._t("CONFORMIDADE", "COMPLIANCE", "CONFORMITÉ"),
            ],
        )
        r += 1
        mand = self._t("Obrigatório", "Mandatory", "Obligatoire")
        qual = self._t("Qualitativo", "Qualitative", "Qualitatif")
        rows = [
            (self._t("Denominação Social", "Legal Name", "Dénomination Sociale"), self.p.company_name or self.p.name, mand),
            (self._t("NIF / Contribuinte Fiscal", "Tax ID / Fiscal Number", "NIF / Numéro Fiscal"), self.p.company_tax_id or self._t("Em tramitação", "Pending", "En cours"), mand),
            (self._t("Sector / CAE Principal", "Sector / Primary Activity Code", "Secteur / Activité Principale"), self.p.company_activity or (self.p.sector or "").replace("_", " ").title(), mand),
            (self._t("Província / Município", "Province / Municipality", "Province / Municipalité"), f"{self.p.company_province or 'Luanda'} / {self.p.company_municipality or '—'}", mand),
            (self._t("Endereço Sede", "Registered Office Address", "Adresse du Siège"), self.p.company_address or "—", mand),
            (self._t("Telefone / Email Empresa", "Company Phone / Email", "Téléphone / E-mail Entreprise"), f"{self.p.company_phone or '—'} | {self.p.company_email or '—'}", mand),
            (self._t("Representante Legal", "Legal Representative", "Représentant Légal"), self.p.rep_full_name or self.p.owner_name or "—", mand),
            (self._t("BI do Representante / Cargo", "Representative ID / Role", "Pièce d’Identité / Fonction"), f"{self.p.rep_id_number or '—'} ({self.p.rep_role or self._t('Gerente', 'Managing Director', 'Gérant')})", mand),
            (self._t("Missão Corporativa", "Corporate Mission", "Mission d’Entreprise"), self.p.mission or "—", qual),
            (self._t("Visão Corporativa", "Corporate Vision", "Vision d’Entreprise"), self.p.vision or "—", qual),
        ]
        for idx, vals in enumerate(rows):
            ws.row_dimensions[r].height = 21
            for ci, v in enumerate(vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 32, 2: 58, 3: 20})

    def _sheet_projecto(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("APRESENTAÇÃO DO PROJECTO & ITENS DE INVESTIMENTO", "PROJECT OVERVIEW & INVESTMENT ITEMS", "PRÉSENTATION DU PROJET & POSTES D’INVESTISSEMENT"),
            self._t("Caracterização, CAPEX e OPEX", "Characterization, CAPEX & OPEX", "Caractérisation, CAPEX et OPEX"),
            max_col=5,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("TIPO", "TYPE", "TYPE"),
                self._t("CATEGORIA", "CATEGORY", "CATÉGORIE"),
                self._t("DESCRIÇÃO DO ACTIVO / CUSTO", "ASSET / COST DESCRIPTION", "DESCRIPTION DE L’ACTIF / COÛT"),
                self._t(f"MONTANTE ({self.currency})", f"AMOUNT ({self.currency})", f"MONTANT ({self.currency})"),
                self._t("ORIGEM", "ORIGIN", "ORIGINE"),
            ],
        )
        r += 1
        items = self.data.cost_items or []
        if not items:
            items = [{
                "item_type": "capex",
                "category": self._t("Investimento Global", "Global Investment", "Investissement Global"),
                "description": self.p.name,
                "total_amount": float(self.p.investment_amount or 0),
                "origin": "local",
            }]
        for idx, it in enumerate(items):
            vals = (
                str(it.get("type") or it.get("item_type") or "capex").upper(),
                str(it.get("category") or self._t("Geral", "General", "Général")),
                str(it.get("description") or "—"),
                self._m(it.get("total") if it.get("total") is not None else it.get("total_amount"), 0.0),
                str(it.get("origin") or "local").title(),
            )
            for ci, v in enumerate(vals, start=1):
                c = ws.cell(r, ci, v)
                c.border = self._styles["border"]
                c.font = self._styles["f_val"]
                if ci == 4:
                    c.number_format = self._styles["num_fmt"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        ws.cell(r, 1, self._t("TOTAL ITENS REGISTADOS", "TOTAL REGISTERED ITEMS", "TOTAL DES ÉLÉMENTS ENREGISTRÉS")).font = self._styles["f_tot"]
        ws.cell(r, 1).fill = self._styles["total"]
        ws.cell(r, 4, f"=SUM(D5:D{r-1})").font = self._styles["f_tot"]
        ws.cell(r, 4).fill = self._styles["total"]
        ws.cell(r, 4).number_format = self._styles["num_fmt"]
        for ci in range(1, 6):
            ws.cell(r, ci).border = self._styles["total_border"]
            ws.cell(r, ci).fill = self._styles["total"]
        self._apply_col_widths(ws, {1: 14, 2: 26, 3: 48, 4: 22, 5: 16})

    def _sheet_pressupostos(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("PRESSUPOSTOS DO PROJECTO (MACROECONÓMICOS E OPERACIONAIS)", "PROJECT ASSUMPTIONS (MACROECONOMIC & OPERATIONAL)", "HYPOTHÈSES DU PROJET (MACROÉCONOMIQUES ET OPÉRATIONNELLES)"),
            self._t("Base de Cálculo SSoT", "SSoT Calculation Basis", "Base de Calcul SSoT"),
            max_col=3,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("PARÂMETRO FINANCEIRO", "FINANCIAL PARAMETER", "PARAMÈTRE FINANCIER"),
                self._t("VALOR / TAXA", "VALUE / RATE", "VALEUR / TAUX"),
                self._t("DESCRIÇÃO / BASE", "DESCRIPTION / BASIS", "DESCRIPTION / BASE"),
            ],
        )
        r += 1
        rows = [
            (self._t("Horizonte Previsional (Anos)", "Forecast Horizon (Years)", "Horizon Prévisionnel (Années)"), self.horizon, self._t("Horizonte de avaliação EVTEF BDA", "BDA EVTEF appraisal horizon", "Horizon d’évaluation EVTEF BDA")),
            (self._t("Taxa de Câmbio Aplicada", "Applied Exchange Rate", "Taux de Change Appliqué"), self.fx, self._t(f"Conversão para moeda {self.currency}", f"Conversion to {self.currency}", f"Conversion en devise {self.currency}")),
            (self._t("Receita Anual Ano 1", "Year 1 Annual Revenue", "Chiffre d’Affaires Année 1"), self._m(self.assump.get("annual_revenue_year1"), self._num((self.cf.get("revenue") or [0, 0])[1] if len(self.cf.get("revenue") or []) > 1 else 0)), self.currency),
            (self._t("Taxa de Crescimento Anual da Receita (%)", "Annual Revenue Growth Rate (%)", "Taux de Croissance Annuel du CA (%)"), self._num(self.assump.get("revenue_growth_rate"), 8.0) / 100.0, self._t("Crescimento anual composto", "Compound annual growth", "Croissance annuelle composée")),
            (self._t("OPEX Anual Base", "Base Annual OPEX", "OPEX Annuel de Base"), self._m(self.assump.get("opex_annual"), self._num((self.cf.get("opex") or [0, 0])[1] if len(self.cf.get("opex") or []) > 1 else 0)), self.currency),
            (self._t("Taxa de Crescimento OPEX (%)", "OPEX Growth Rate (%)", "Taux de Croissance OPEX (%)"), self._num(self.assump.get("opex_growth_rate"), 5.0) / 100.0, self._t("Indexação de custos", "Cost indexation", "Indexation des coûts")),
            (self._t("Taxa de Actualização / WACC (%)", "Discount Rate / WACC (%)", "Taux d’Actualisation / WACC (%)"), self._num(self.assump.get("discount_rate"), 12.0) / 100.0, self._t("Custo de oportunidade do capital", "Opportunity cost of capital", "Coût d’opportunité du capital")),
            (self._t("Imposto Industrial Angola (%)", "Corporate Income Tax (%)", "Impôt sur les Sociétés (%)"), self._num(self.assump.get("tax_rate"), 25.0) / 100.0, self._t("Regime geral / Código Industrial", "General regime / Industrial Tax Code", "Régime général / Code Industriel")),
            (self._t("Rácio de Financiamento Dívida (%)", "Debt Financing Ratio (%)", "Ratio de Financement par Dette (%)"), self._num(self.assump.get("debt_ratio"), 40.0) / 100.0, self._t("Parcela financiada por crédito BDA", "Share financed by BDA credit", "Part financée par crédit BDA")),
            (self._t("Taxa de Juro Anual BDA (%)", "Annual BDA Interest Rate (%)", "Taux d’Intérêt Annuel BDA (%)"), self._num(self.assump.get("interest_rate"), 15.0) / 100.0, self._t("Taxa nominal do financiamento", "Nominal financing rate", "Taux nominal du financement")),
            (self._t("Período de Carência (Anos)", "Grace Period (Years)", "Période de Différé (Années)"), int(self._num(self.assump.get("grace_period_years"), 0)), self._t("Carência de amortização de capital", "Principal repayment grace period", "Différé d’amortissement du capital")),
            (self._t("Prazo de Maturidade do Empréstimo (Anos)", "Loan Maturity Term (Years)", "Durée de Maturité du Prêt (Années)"), int(self._num(self.assump.get("loan_term_years"), self.horizon)), self._t("Prazo total do reembolso", "Total repayment term", "Durée totale de remboursement")),
        ]
        for idx, (lbl, val, desc) in enumerate(rows):
            ws.row_dimensions[r].height = 20
            c1 = ws.cell(r, 1, lbl)
            c2 = ws.cell(r, 2, val)
            c3 = ws.cell(r, 3, desc)
            for ci, c in enumerate((c1, c2, c3), start=1):
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            if idx in (3, 5, 6, 7, 8, 9):
                c2.number_format = self._styles["pct_fmt"]
            elif idx in (2, 4):
                c2.number_format = self._styles["num_fmt"]
            r += 1
        self._apply_col_widths(ws, {1: 42, 2: 24, 3: 44})

    def _sheet_swot(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("ANÁLISE SWOT DO PROJECTO", "PROJECT SWOT ANALYSIS", "ANALYSE SWOT DU PROJET"),
            self._t("Forças, Fraquezas, Oportunidades & Ameaças", "Strengths, Weaknesses, Opportunities & Threats", "Forces, Faiblesses, Opportunités & Menaces"),
            max_col=2,
        )
        self._style_header_row(ws, r, [self._t("QUADRANTE SWOT", "SWOT QUADRANT", "QUADRANT SWOT"), self._t("FACTORES IDENTIFICADOS", "IDENTIFIED FACTORS", "FACTEURS IDENTIFIÉS")])
        r += 1
        swot = self.p.swot_analysis if isinstance(self.p.swot_analysis, dict) else {}
        quads = [
            (self._t("Forças (Strengths)", "Strengths", "Forces (Strengths)"), swot.get("strengths") or [self._t("Enquadramento nos sectores produtivos prioritários do BDA", "Alignment with BDA priority productive sectors", "Alignement sur les secteurs productifs prioritaires de la BDA")]),
            (self._t("Fraquezas (Weaknesses)", "Weaknesses", "Faiblesses (Weaknesses)"), swot.get("weaknesses") or [self._t("Dependência inicial de insumos técnicos importados", "Initial reliance on imported technical inputs", "Dépendance initiale vis-à-vis des intrants techniques importés")]),
            (self._t("Oportunidades (Opportunities)", "Opportunities", "Opportunités (Opportunities)"), swot.get("opportunities") or [self._t("Substituição de importações e incentivos PRODESI/AIPEX", "Import substitution and PRODESI/AIPEX incentives", "Substitution des importations et incitations PRODESI/AIPEX")]),
            (self._t("Ameaças (Threats)", "Threats", "Menaces (Threats)"), swot.get("threats") or [self._t("Volatilidade cambial e variação dos custos logísticos", "FX volatility and logistics cost fluctuations", "Volatilité du change et variation des coûts logistiques")]),
        ]
        for idx, (q, items) in enumerate(quads):
            text = "\n".join(f"• {x}" for x in items) if isinstance(items, list) else str(items)
            ws.row_dimensions[r].height = 48
            c1 = ws.cell(r, 1, q)
            c2 = ws.cell(r, 2, text)
            c1.font = self._styles["f_lbl"]
            c2.font = self._styles["f_val"]
            c2.alignment = Alignment(wrap_text=True, vertical="center")
            c1.border = self._styles["border"]
            c2.border = self._styles["border"]
            if idx % 2 == 1:
                c1.fill = self._styles["alt"]
                c2.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 30, 2: 85})

    def _sheet_plano_financiamento(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("PLANO FINANCEIRO E ESTRUTURA DE CAPITAL BDA", "BDA FINANCIAL PLAN & CAPITAL STRUCTURE", "PLAN FINANCIER ET STRUCTURE DU CAPITAL BDA"),
            self._t("Fontes de Financiamento & Serviço da Dívida", "Funding Sources & Debt Service", "Sources de Financement & Service de la Dette"),
            max_col=6,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("COMPONENTE DE FINANCIAMENTO", "FINANCING COMPONENT", "COMPOSANTE DE FINANCEMENT"),
                self._t(f"MONTANTE ({self.currency})", f"AMOUNT ({self.currency})", f"MONTANT ({self.currency})"),
                self._t("PESO (%)", "WEIGHT (%)", "POIDS (%)"),
                self._t("REGRA BDA", "BDA RULE", "RÈGLE BDA"),
                self._t("CONFORMIDADE", "COMPLIANCE", "CONFORMITÉ"),
                self._t("CONDIÇÕES", "TERMS", "CONDITIONS"),
            ],
        )
        r += 1

        capex_i = self._m(self.cf.get("capex_initial") or self.data.capex_total or self.p.investment_amount, 0.0)
        nfm_i = self._m(self.cf.get("nfm_initial") or self.summary.get("nfm_initial"), 0.0)
        total_i0 = self._m(self.cf.get("global_investment_i0") or self.summary.get("initial_investment"), 0.0)
        if total_i0 <= 0:
            total_i0 = round(capex_i + nfm_i, 2) or self._m(self.p.investment_amount, 0.0)

        debt_ratio = max(0.0, min(100.0, self._num(self.assump.get("debt_ratio"), 40.0))) / 100.0
        bda_amt = round(total_i0 * debt_ratio, 2)
        other_amt = 0.0
        eq_amt = round(total_i0 - bda_amt - other_amt, 2)

        req_lbl = self._t("Solicitado", "Requested", "Demandé")
        nodebt_lbl = self._t("Sem Dívida", "No Debt", "Sans Dette")
        comp10 = self._t("Cumpre (>=10%)", "Compliant (>=10%)", "Conforme (>=10%)")
        noncomp10 = self._t("Não Cumpre (<10%)", "Non-Compliant (<10%)", "Non Conforme (<10%)")

        # Row 5: Total I0
        ws.cell(5, 1, self._t("Investimento Total do Projecto (I₀)", "Total Project Investment (I₀)", "Investissement Total du Projet (I₀)")).font = self._styles["f_tot"]
        ws.cell(5, 2, "=SUM(B6:B8)").font = self._styles["f_tot"]
        ws.cell(5, 2).number_format = self._styles["num_fmt"]
        ws.cell(5, 3, "=SUM(C6:C8)").number_format = self._styles["pct_fmt"]
        ws.cell(5, 4, "CAPEX + NFM₀")
        ws.cell(5, 5, self._t("Base Auditada", "Audited Basis", "Base Auditée"))
        ws.cell(5, 6, f"CAPEX {capex_i:,.2f} | NFM₀ {nfm_i:,.2f}")
        for ci in range(1, 7):
            ws.cell(5, ci).fill = self._styles["total"]
            ws.cell(5, ci).border = self._styles["total_border"]

        # Row 6: BDA Loan
        ws.cell(6, 1, self._t("Financiamento Solicitado ao BDA", "BDA Loan Requested", "Financement Demandé à la BDA"))
        ws.cell(6, 2, bda_amt).number_format = self._styles["num_fmt"]
        ws.cell(6, 3, "=IFERROR(B6/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(6, 4, self._t("Crédito em Kwanzas (AOA)", "Credit in Kwanzas (AOA)", "Crédit en Kwanzas (AOA)"))
        ws.cell(6, 5, f'=IF(C6>0,"{req_lbl}","{nodebt_lbl}")')
        ws.cell(6, 6, f"{self._t('Taxa', 'Rate', 'Taux')} {self._num(self.assump.get('interest_rate'), 15.0):.1f}% · {int(self._num(self.assump.get('loan_term_years'), self.horizon))} {self._t('anos', 'years', 'ans')}")

        # Row 7: Equity (>= 10% BDA Rule!)
        ws.cell(7, 1, self._t("Recursos Próprios do Promotor", "Promoter Equity", "Fonds Propres du Promoteur"))
        ws.cell(7, 2, eq_amt).number_format = self._styles["num_fmt"]
        ws.cell(7, 3, "=IFERROR(B7/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(7, 4, self._t("Mínimo >= 10% do Investimento", "Minimum >= 10% of Investment", "Minimum >= 10% de l’Investissement"))
        ws.cell(7, 5, f'=IF(C7>=0.1,"{comp10}","{noncomp10}")')
        ws.cell(7, 6, self._t("Aporte em capitais próprios", "Equity contribution", "Apport en fonds propres"))

        # Row 8: Other
        ws.cell(8, 1, self._t("Financiamento de Outras Fontes", "Other Funding Sources", "Autres Sources de Financement"))
        ws.cell(8, 2, other_amt).number_format = self._styles["num_fmt"]
        ws.cell(8, 3, "=IFERROR(B8/$B$5,0)").number_format = self._styles["pct_fmt"]
        ws.cell(8, 4, self._t("Cofinanciamento", "Co-financing", "Cofinancement"))
        ws.cell(8, 5, "—")
        ws.cell(8, 6, self._t("Sem dívidas adicionais", "No additional debt", "Aucune dette supplémentaire"))

        for rr in (6, 7, 8):
            ws.row_dimensions[rr].height = 21
            for ci in range(1, 7):
                ws.cell(rr, ci).border = self._styles["border"]
                ws.cell(rr, ci).font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]

        # Cronograma Serviço Dívida BDA a partir da linha 11
        r = 11
        ws.cell(r, 1, self._t("MAPA ANUAL DO SERVIÇO DA DÍVIDA BDA", "ANNUAL BDA DEBT SERVICE SCHEDULE", "TABLEAU ANNUEL DU SERVICE DE LA DETTE BDA")).font = self._styles["f_sec"]
        r += 1
        self._style_header_row(
            ws,
            r,
            [
                self._t("ANO", "YEAR", "ANNÉE"),
                self._t("AMORTIZAÇÃO CAPITAL", "PRINCIPAL REPAYMENT", "AMORTISSEMENT CAPITAL"),
                self._t("JUROS", "INTEREST", "INTÉRÊTS"),
                self._t("PRESTAÇÃO TOTAL (CAP+JUR)", "TOTAL INSTALLMENT (P+I)", "ÉCHÉANCE TOTALE (CAP+INT)"),
                self._t("SALDO DEVEDOR FINAL", "ENDING DEBT BALANCE", "SOLDE RESTANT DÛ"),
                self._t("DSCR ANUAL", "ANNUAL DSCR", "DSCR ANNUEL"),
            ],
        )
        r += 1
        principals = self._series("debt_principal")
        interests = self._series("interest")
        balances = self._series("debt_balance")
        dscrs = self.cf.get("dscr_annual") or []
        dscr_vals = dscrs[1:] if len(dscrs) == self.horizon + 1 else dscrs[: self.horizon]
        yr_lbl = self._t("Ano", "Year", "Année")

        for i in range(self.horizon):
            ws.row_dimensions[r].height = 20
            ws.cell(r, 1, f"{yr_lbl} {i + 1}")
            ws.cell(r, 2, principals[i]).number_format = self._styles["num_fmt"]
            ws.cell(r, 3, interests[i]).number_format = self._styles["num_fmt"]
            ws.cell(r, 4, f"=B{r}+C{r}").number_format = self._styles["num_fmt"]
            ws.cell(r, 5, balances[i]).number_format = self._styles["num_fmt"]
            d_val = self._num(dscr_vals[i], 0.0) if i < len(dscr_vals) and dscr_vals[i] is not None else None
            ws.cell(r, 6, round(d_val, 2) if d_val is not None else "—")
            if d_val is not None:
                ws.cell(r, 6).number_format = "0.00"
            for ci in range(1, 7):
                ws.cell(r, ci).border = self._styles["border"]
                ws.cell(r, ci).font = self._styles["f_val"]
                if i % 2 == 1:
                    ws.cell(r, ci).fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 34, 2: 22, 3: 16, 4: 26, 5: 24, 6: 28})

    def _sheet_garantias(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("GARANTIAS A PRESTAR AO BDA", "COLLATERAL & GUARANTEES FOR BDA", "GARANTIES À FOURNIR À LA BDA"),
            self._t("Cobertura Patrimonial do Crédito", "Credit Asset Coverage", "Couverture Patrimoniale du Crédit"),
            max_col=4,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("TIPO DE GARANTIA", "COLLATERAL TYPE", "TYPE DE GARANTIE"),
                self._t("DESCRIÇÃO / SUPORTE", "DESCRIPTION / SUPPORT", "DESCRIPTION / SUPPORT"),
                self._t(f"VALOR ESTIMADO ({self.currency})", f"ESTIMATED VALUE ({self.currency})", f"VALEUR ESTIMÉE ({self.currency})"),
                self._t("RÁCIO SOBRE DÍVIDA", "COVERAGE RATIO ON DEBT", "RATIO SUR LA DETTE"),
            ],
        )
        r += 1
        loan_expr = "'Pl. Financiamento'!B6"
        items = [
            (self._t("Garantia de Estado / FGC", "State Guarantee / FGC", "Garantie d’État / FGC"), self._t("Suporte institucional ou Fundo de Garantia de Crédito", "Institutional support or Credit Guarantee Fund", "Soutien institutionnel ou Fonds de Garantie de Crédit"), f"={loan_expr}*0.20"),
            (self._t("Consignação de Receitas", "Revenue Assignment", "Domiciliation de Recettes"), self._t("Receitas contratuais domiciliadas em conta BDA", "Contractual revenues domiciled in a BDA account", "Recettes contractuelles domiciliées sur compte BDA"), f"={loan_expr}*0.25"),
            (self._t("Hipoteca de Imóveis", "Real Estate Mortgage", "Hypothèque Immobilière"), self._t("Instalações industriais / imóveis afectos ao projecto", "Industrial facilities / real estate allocated to the project", "Installations industrielles / immeubles affectés au projet"), f"={loan_expr}*0.80"),
            (self._t("Penhor de Bens Móveis / Equipamentos", "Chattel / Equipment Pledge", "Nantissement de Biens Meubles / Équipements"), self._t("Equipamentos novos financiados com factura pró-forma", "New equipment financed against pro-forma invoice", "Équipements neufs financés sur facture pro-forma"), f"={loan_expr}*0.50"),
        ]
        for idx, (t, desc, val_f) in enumerate(items):
            ws.row_dimensions[r].height = 22
            ws.cell(r, 1, t).font = self._styles["f_lbl"]
            ws.cell(r, 2, desc).font = self._styles["f_val"]
            c3 = ws.cell(r, 3, val_f)
            c3.number_format = self._styles["num_fmt"]
            c4 = ws.cell(r, 4, f"=IFERROR(C{r}/{loan_expr},0)")
            c4.number_format = self._styles["pct_fmt"]
            for ci in range(1, 5):
                ws.cell(r, ci).border = self._styles["border"]
                if idx % 2 == 1:
                    ws.cell(r, ci).fill = self._styles["alt"]
            r += 1
        ws.cell(r, 1, self._t("COBERTURA TOTAL DE GARANTIAS", "TOTAL COLLATERAL COVERAGE", "COUVERTURE TOTALE DES GARANTIES")).font = self._styles["f_tot"]
        ws.cell(r, 3, f"=SUM(C5:C{r-1})").number_format = self._styles["num_fmt"]
        ws.cell(r, 4, f"=IFERROR(C{r}/{loan_expr},0)").number_format = self._styles["pct_fmt"]
        for ci in range(1, 5):
            ws.cell(r, ci).fill = self._styles["total"]
            ws.cell(r, ci).border = self._styles["total_border"]
        self._apply_col_widths(ws, {1: 32, 2: 46, 3: 24, 4: 22})

    def _sheet_mapas_ep(self, ws) -> None:
        max_c = 1 + self.horizon
        r = self._banner(
            ws,
            self._t("MAPAS - EP · CONTA DE EXPLORAÇÃO PREVISIONAL (DRE)", "MAPAS - EP · PROJECTED INCOME STATEMENT (P&L)", "MAPAS - EP · COMPTE D’EXPLOITATION PRÉVISIONNEL (P&L)"),
            self._t("Projecção Anual com Fórmulas BDA & Desagregação Operacional", "Annual Forecast with BDA Formulas & Operational Taxonomy", "Prévision Annuelle avec Formules BDA & Taxonomie Opérationnelle"),
            max_col=max_c,
        )
        yr_lbl = self._t("Ano", "Year", "Année")
        self._style_header_row(ws, r, [self._t("RUBRICA CONTABILÍSTICA (MAPAS - EP)", "P&L LINE ITEM (MAPAS - EP)", "POSTE COMPTABLE (MAPAS - EP)")] + [f"{yr_lbl} {y}" for y in range(1, self.horizon + 1)])

        revs = self._series("revenue")
        opex = self._series("opex")
        dep = self._series("depreciation")
        intr = self._series("interest")
        tax_rate = self._num(self.assump.get("tax_rate"), 25.0) / 100.0

        labels = [
            (5, self._t("1. Volume de vendas (+)", "1. Gross Revenue (+)", "1. Chiffre d’affaires (+)"), False),
            (6, self._t("2. Custos Operacionais / OPEX (-)", "2. Operating Expenses / OPEX (-)", "2. Charges Opérationnelles / OPEX (-)"), False),
            (7, "3. EBITDA (1 - 2)", True),
            (8, self._t("4. Amortizações e depreciações (-)", "4. Depreciation & Amortization (-)", "4. Dotations aux amortissements (-)"), False),
            (9, "5. EBIT (3 - 4)", True),
            (10, self._t("6. Encargos Financeiros (-)", "6. Interest Expense (-)", "6. Charges Financières (-)"), False),
            (11, self._t("7. Resultado antes de Imposto (5 - 6)", "7. Profit Before Tax (5 - 6)", "7. Résultat avant Impôt (5 - 6)"), True),
            (12, self._t(f"8. Imposto Industrial ({tax_rate*100:.0f}%)", f"8. Corporate Income Tax ({tax_rate*100:.0f}%)", f"8. Impôt sur les Sociétés ({tax_rate*100:.0f}%)"), False),
            (13, self._t("9. Resultado Líquido (7 - 8)", "9. Net Profit (7 - 8)", "9. Résultat Net (7 - 8)"), True),
        ]
        for row_idx, lbl, is_tot in labels:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for i in range(self.horizon):
            col = 2 + i
            cl = get_column_letter(col)
            ws.cell(5, col, revs[i])
            ws.cell(6, col, opex[i])
            ws.cell(7, col, f"={cl}5-{cl}6")
            ws.cell(8, col, dep[i])
            ws.cell(9, col, f"={cl}7-{cl}8")
            ws.cell(10, col, f"='Pl. Financiamento'!C{13+i}")
            ws.cell(11, col, f"={cl}9-{cl}10")
            ws.cell(12, col, f"=MAX(0,{cl}11*{tax_rate:.4f})")
            ws.cell(13, col, f"={cl}11-{cl}12")
            for row_idx, _, is_tot in labels:
                cell = ws.cell(row_idx, col)
                cell.number_format = self._styles["num_fmt"]
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        from app.domain.catalog.operational_taxonomy import build_operational_model_summary

        op_mod = build_operational_model_summary(
            sector=self.p.sector,
            country=getattr(self.p, "country", "AO") or "AO",
            currency=self.currency,
            language=self.lang,
            assumptions=self.assump,
            cost_items=self.data.cost_items,
            cash_flows=self.cf,
        )
        if op_mod and (op_mod.get("revenue_streams") or op_mod.get("cost_groups")):
            r_op = 15
            self._style_header_row(
                ws,
                r_op,
                [
                    self._t("TAXONOMIA OPERACIONAL (FONTES DE RECEITA & BLOCOS DE CUSTO)", "OPERATIONAL TAXONOMY (REVENUE STREAMS & COST BLOCKS)", "TAXONOMIE OPÉRATIONNELLE (SOURCES DE REVENUS & BLOCS DE COÛTS)"),
                    self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})", f"ANNÉE 1 ({self.currency})"),
                    self._t("PESO (%)", "SHARE (%)", "PART (%)"),
                ],
            )
            r_op += 1
            for st in op_mod.get("revenue_streams") or []:
                ws.cell(r_op, 1, f"[+] {st.get('label') or st.get('code') or '—'}").font = self._styles["f_val"]
                c_v = ws.cell(r_op, 2, self._m(st.get("annual_amount_base") or 0.0))
                c_v.number_format = self._styles["num_fmt"]
                c_s = ws.cell(r_op, 3, self._num(st.get("share_pct") or 0.0) / 100.0)
                c_s.number_format = self._styles["pct_fmt"]
                for ci in range(1, 4):
                    ws.cell(r_op, ci).border = self._styles["border"]
                r_op += 1
            for grp in op_mod.get("cost_groups") or []:
                ws.cell(r_op, 1, f"[-] {grp.get('label') or grp.get('code') or '—'}").font = self._styles["f_val"]
                c_v = ws.cell(r_op, 2, self._m(grp.get("annual_amount_base") or 0.0))
                c_v.number_format = self._styles["num_fmt"]
                c_s = ws.cell(r_op, 3, self._num(grp.get("share_pct") or 0.0) / 100.0)
                c_s.number_format = self._styles["pct_fmt"]
                for ci in range(1, 4):
                    ws.cell(r_op, ci).border = self._styles["border"]
                r_op += 1

        widths = {1: 42}
        for i in range(self.horizon):
            widths[2 + i] = 17
        self._apply_col_widths(ws, widths)
        self._write_signatory_block(ws, max_col=max_c, statement_kind="dre")

    def _sheet_mapas_cf(self, ws) -> None:
        max_c = 1 + self.horizon
        r = self._banner(
            ws,
            self._t("MAPAS - CF · MAPA DE CASH FLOWS & SERVIÇO DA DÍVIDA", "MAPAS - CF · CASH FLOW STATEMENT & DEBT SERVICE", "MAPAS - CF · TABLEAU DES FLUX DE TRÉSORERIE & SERVICE DE LA DETTE"),
            self._t("Controlo BDA: Cash flow Positivo? & Cumpre Serviço Dívida?", "BDA Control: Positive Cash Flow? & Debt Service Met?", "Contrôle BDA : Cash-Flow Positif ? & Service de la Dette Respecté ?"),
            max_col=max_c,
        )
        yr_lbl = self._t("Ano", "Year", "Année")
        self._style_header_row(ws, r, [self._t("RUBRICA DE FLUXOS DE CAIXA (MAPAS - CF)", "CASH FLOW LINE ITEM (MAPAS - CF)", "POSTE DE FLUX DE TRÉSORERIE (MAPAS - CF)")] + [f"{yr_lbl} {y}" for y in range(1, self.horizon + 1)])

        delta_nfm = self._series("delta_working_capital")
        grace_yrs = int(self._num(self.assump.get("grace_period_years"), 0))
        yes_lbl = self._t("Sim", "Yes", "Oui")
        no_lbl = self._t("Não", "No", "Non")
        grace_lbl = self._t("Carência", "Grace", "Différé")

        specs = [
            (5, self._t("1. Volume de vendas (+)", "1. Gross Revenue (+)", "1. Chiffre d’affaires (+)"), False),
            (6, self._t("2. Custos Operacionais / OPEX (-)", "2. Operating Expenses / OPEX (-)", "2. Charges Opérationnelles / OPEX (-)"), False),
            (7, self._t("3. Variação Necessidades Fundo de Maneio (-)", "3. Change in Working Capital (-)", "3. Variation du BFR (-)"), False),
            (8, self._t("4. Cash Flow Operacional (1 - 2 - 3)", "4. Operating Cash Flow (1 - 2 - 3)", "4. Cash-Flow Opérationnel (1 - 2 - 3)"), True),
            (9, self._t("5. Investimento CAPEX / NFM Inicial (-)", "5. Initial CAPEX / Working Capital (-)", "5. Investissement CAPEX / BFR Initial (-)"), False),
            (10, self._t("6. Reembolso BDA Capital (-)", "6. BDA Principal Repayment (-)", "6. Remboursement BDA Capital (-)"), False),
            (11, self._t("7. Reembolso BDA Juros (-)", "7. BDA Interest Payment (-)", "7. Paiement Intérêts BDA (-)"), False),
            (12, self._t("8. Impostos (-)", "8. Corporate Taxes (-)", "8. Impôts (-)"), False),
            (13, self._t("9. Cash Flow Líquido do Ano", "9. Net Annual Cash Flow", "9. Cash-Flow Net Annuel"), True),
            (14, self._t("10. Cash Flow Acumulado", "10. Cumulative Cash Flow", "10. Cash-Flow Cumulé"), True),
            (15, self._t("Número do Ano", "Year Index", "Numéro d’Année"), False),
            (16, self._t("Cash flow Positivo?", "Positive Cash Flow?", "Cash-Flow Positif ?"), True),
            (17, self._t("Cumpre o serviço da dívida?", "Debt Service Compliant?", "Service de la dette respecté ?"), True),
        ]
        for row_idx, lbl, is_tot in specs:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for i in range(self.horizon):
            col = 2 + i
            cl = get_column_letter(col)
            prev_cl = get_column_letter(col - 1)
            ws.cell(5, col, f"='Mapas - EP'!{cl}5")
            ws.cell(6, col, f"='Mapas - EP'!{cl}6")
            ws.cell(7, col, delta_nfm[i])
            ws.cell(8, col, f"={cl}5-{cl}6-{cl}7")
            ws.cell(9, col, f"='Pl. Financiamento'!B7" if i == 0 else 0.0)
            ws.cell(10, col, f"='Pl. Financiamento'!B{13+i}")
            ws.cell(11, col, f"='Pl. Financiamento'!C{13+i}")
            ws.cell(12, col, f"='Mapas - EP'!{cl}12")
            ws.cell(13, col, f"={cl}8-{cl}10-{cl}11-{cl}12" if i > 0 else f"={cl}8-'Pl. Financiamento'!B5+{cl}9-{cl}10-{cl}11-{cl}12")
            ws.cell(14, col, f"={cl}13" if i == 0 else f"={prev_cl}14+{cl}13")
            ws.cell(15, col, i + 1)
            ws.cell(16, col, f'=IF(({cl}8-{cl}12)>=0,"{yes_lbl}","{no_lbl}")')
            if i < grace_yrs:
                ws.cell(17, col, f'=IF(({cl}8-{cl}12)>={cl}11,"{grace_lbl}","{no_lbl}")')
            else:
                ws.cell(17, col, f'=IF(({cl}8-{cl}12)>=({cl}10+{cl}11),"{yes_lbl}","{no_lbl}")')

            for row_idx, _, is_tot in specs:
                cell = ws.cell(row_idx, col)
                if 5 <= row_idx <= 14:
                    cell.number_format = self._styles["num_fmt"]
                elif row_idx >= 16:
                    cell.alignment = Alignment(horizontal="center")
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        widths = {1: 42}
        for i in range(self.horizon):
            widths[2 + i] = 17
        self._apply_col_widths(ws, widths)
        self._write_signatory_block(ws, max_col=max_c, statement_kind="dre")

    def _sheet_mapas_bp(self, ws) -> None:
        bs = self.cf.get("balance_sheet") or []
        bs_rows = [row for row in bs if isinstance(row, dict)]
        max_c = max(2, 1 + len(bs_rows))
        r = self._banner(
            ws,
            self._t("MAPAS - BP · BALANÇO PREVISIONAL (PGC ANGOLA)", "MAPAS - BP · PROJECTED BALANCE SHEET (PGC ANGOLA)", "MAPAS - BP · BILAN PRÉVISIONNEL (PGC ANGOLA)"),
            self._t("Equilíbrio Activo = Passivo + Capitais Próprios", "Balance Check: Assets = Liabilities + Equity", "Équilibre Actif = Passif + Capitaux Propres"),
            max_col=max_c,
        )
        yr_lbl = self._t("Ano", "Year", "Année")
        headers = [self._t("RUBRICA DE BALANÇO (MAPAS - BP)", "BALANCE SHEET ITEM (MAPAS - BP)", "POSTE DE BILAN (MAPAS - BP)")] + [f"{yr_lbl} {int(self._num(row.get('year'), idx))}" for idx, row in enumerate(bs_rows)]
        self._style_header_row(ws, r, headers)

        line_specs = [
            (5, self._t("Activo Fixo Líquido", "Net Fixed Assets", "Immobilisations Nettes"), "fixed_assets_net", False),
            (6, self._t("Caixa e Equivalentes", "Cash & Cash Equivalents", "Trésorerie et Équivalents"), "cash", False),
            (7, self._t("Necessidades de Fundo de Maneio", "Working Capital Requirements", "Besoin en Fonds de Roulement"), "working_capital", False),
            (8, self._t("TOTAL ACTIVO", "TOTAL ASSETS", "TOTAL ACTIF"), "total_assets", True),
            (9, self._t("Dívida Financeira BDA", "BDA Financial Debt", "Dette Financière BDA"), "debt_balance", False),
            (10, self._t("Capitais Próprios", "Shareholders’ Equity", "Capitaux Propres"), "equity", False),
            (11, self._t("TOTAL PASSIVO + CAPITAL PRÓPRIO", "TOTAL LIABILITIES + EQUITY", "TOTAL PASSIF + CAPITAUX PROPRES"), None, True),
            (12, self._t("Check Balanço (Activo - Passivo - CP)", "Balance Sheet Check (Assets - Liab. - Equity)", "Contrôle Bilan (Actif - Passif - CP)"), None, True),
        ]
        for row_idx, lbl, _, is_tot in line_specs:
            ws.row_dimensions[row_idx].height = 20
            c = ws.cell(row_idx, 1, lbl)
            c.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
            c.border = self._styles["total_border"] if is_tot else self._styles["border"]
            if is_tot:
                c.fill = self._styles["total"]

        for idx, row_data in enumerate(bs_rows):
            col = 2 + idx
            cl = get_column_letter(col)
            fixed_net = row_data.get("non_current_net") if row_data.get("non_current_net") is not None else row_data.get("fixed_assets_net")
            cash_val = row_data.get("cash")
            nfm_val = row_data.get("inventory", 0.0) if row_data.get("current_assets") is not None else row_data.get("working_capital", 0.0)
            if row_data.get("current_assets") is not None:
                nfm_val = self._num(row_data.get("current_assets"), 0.0) - self._num(row_data.get("cash"), 0.0)
            debt_val = (self._num(row_data.get("debt_long_term"), 0.0) + self._num(row_data.get("current_liabilities"), 0.0)) if row_data.get("debt_long_term") is not None else row_data.get("debt_balance")
            eq_val = row_data.get("total_equity") if row_data.get("total_equity") is not None else row_data.get("equity")
            ws.cell(5, col, self._m(fixed_net, 0.0))
            ws.cell(6, col, self._m(cash_val, 0.0))
            ws.cell(7, col, self._m(nfm_val, 0.0))
            ws.cell(8, col, f"=SUM({cl}5:{cl}7)")
            ws.cell(9, col, self._m(debt_val, 0.0))
            ws.cell(10, col, self._m(eq_val, 0.0))
            ws.cell(11, col, f"={cl}9+{cl}10")
            ws.cell(12, col, f"=ROUND({cl}8-{cl}11,2)")
            for row_idx, _, _, is_tot in line_specs:
                cell = ws.cell(row_idx, col)
                cell.number_format = self._styles["num_fmt"]
                cell.border = self._styles["total_border"] if is_tot else self._styles["border"]
                cell.font = self._styles["f_tot"] if is_tot else self._styles["f_val"]
                if is_tot:
                    cell.fill = self._styles["total"]

        widths = {1: 38}
        for idx in range(len(bs_rows)):
            widths[2 + idx] = 17
        self._apply_col_widths(ws, widths)
        self._write_signatory_block(ws, max_col=max_c, statement_kind="balanco")

    def _sheet_indicadores(self, ws) -> None:
        r = self._banner(
            ws,
            self._t("INDICADORES DE RENTABILIDADE E BANCABILIDADE BDA", "BDA PROFITABILITY & BANKABILITY INDICATORS", "INDICATEURS DE RENTABILITÉ ET BANCABILITÉ BDA"),
            self._t("VAL, TIR, Payback, DSCR, Net Debt/EBITDA & Expansão Brownfield", "NPV, IRR, Payback, DSCR, Net Debt/EBITDA & Brownfield Appraisal", "VAN, TRI, Payback, DSCR, Dette Nette/EBITDA & Extension Brownfield"),
            max_col=4,
        )
        self._style_header_row(
            ws,
            r,
            [
                self._t("INDICADOR OFICIAL BDA", "OFFICIAL BDA METRIC", "INDICATEUR OFFICIEL BDA"),
                self._t("VALOR APURADO", "COMPUTED VALUE", "VALEUR CALCULÉE"),
                self._t("REFERÊNCIA / META BDA", "BENCHMARK / TARGET", "RÉFÉRENCE / CIBLE BDA"),
                self._t("PARECER", "VERDICT", "AVIS"),
            ],
        )
        r += 1

        npv = self._m(self.summary.get("vpl") if self.summary.get("vpl") is not None else self.summary.get("npv"), 0.0)
        irr = self._num(self.summary.get("tir") if self.summary.get("tir") is not None else self.summary.get("irr"), 0.0)
        payback = self.summary.get("payback_years")
        pi = self.summary.get("pi") if self.summary.get("pi") is not None else self.summary.get("profitability_index")
        dscr_min = self.summary.get("dscr_min") or self.summary.get("min_dscr")
        ebitda_s = self._series("ebitda")
        ebitda_y1 = ebitda_s[0] if ebitda_s else 0.0

        viable_lbl = self._t("Viável", "Viable", "Viable")
        review_lbl = self._t("Rever", "Review", "À Revoir")
        attr_lbl = self._t("Atrativa", "Attractive", "Attractive")
        below_wacc_lbl = self._t("Abaixo WACC", "Below WACC", "Sous le WACC")
        val_create_lbl = self._t("Criação Valor", "Value Creation", "Création de Valeur")
        low_margin_lbl = self._t("Margem Baixa", "Low Margin", "Marge Faible")
        bankable_lbl = self._t("Bancável BDA", "BDA Bankable", "Bancable BDA")
        adj_lbl = self._t("Ajuste Necessário", "Adjustment Needed", "Ajustement Requis")
        healthy_lbl = self._t("Alavancagem Saudável", "Healthy Leverage", "Levier Sain")
        high_lev_lbl = self._t("Elevada", "Elevated", "Élevé")

        rows = [
            (
                self._t(f"VAL — Valor Actual Líquido ({self.currency})", f"NPV — Net Present Value ({self.currency})", f"VAN — Valeur Actuelle Nette ({self.currency})"),
                npv,
                self._t("VAL > 0", "NPV > 0", "VAN > 0"),
                f'=IF(B5>0,"{viable_lbl}","{review_lbl}")',
                self._styles["num_fmt"],
            ),
            (
                self._t("TIR — Taxa Interna de Rentabilidade", "IRR — Internal Rate of Return", "TRI — Taux de Rentabilité Interne"),
                irr / 100.0,
                f"> {self._num(self.assump.get('discount_rate'), 12.0):.1f}% (WACC)",
                f'=IF(B6>Pressupostos!B11,"{attr_lbl}","{below_wacc_lbl}")',
                self._styles["pct_fmt"],
            ),
            (
                self._t("Payback Period (Anos)", "Discounted Payback (Years)", "Délai de Récupération (Ans)"),
                self._num(payback, 0.0) if payback is not None else "—",
                f"<= {self.horizon} {self._t('anos', 'yrs', 'ans')}",
                self._t("Recuperação do Capital", "Capital Recovery", "Récupération du Capital"),
                "0.00",
            ),
            (
                self._t("Índice de Lucratividade (IL)", "Profitability Index (PI)", "Indice de Profitabilité (IP)"),
                self._num(pi, 0.0) if pi is not None else "—",
                "> 1.00x",
                f'=IF(ISNUMBER(B8),IF(B8>1,"{val_create_lbl}","{low_margin_lbl}"),"—")',
                "0.00",
            ),
            (
                self._t("DSCR Mínimo (Cobertura Dívida)", "Minimum DSCR (Debt Coverage)", "DSCR Minimum (Couverture Dette)"),
                self._num(dscr_min, 0.0) if dscr_min is not None else "—",
                ">= 1.25x",
                f'=IF(ISNUMBER(B9),IF(B9>=1.25,"{bankable_lbl}","{adj_lbl}"),"—")',
                "0.00",
            ),
            (
                self._t("Net Debt / EBITDA (Ano 1)", "Net Debt / EBITDA (Year 1)", "Dette Nette / EBITDA (Année 1)"),
                f"=IFERROR('Pl. Financiamento'!B6/'Mapas - EP'!B7,0)" if ebitda_y1 > 0 else "—",
                "<= 4.00x",
                f'=IF(ISNUMBER(B10),IF(B10<=4,"{healthy_lbl}","{high_lev_lbl}"),"—")',
                "0.00",
            ),
            (
                self._t("Net Debt / Capitais Próprios", "Net Debt / Equity", "Dette Nette / Fonds Propres"),
                "=IFERROR('Pl. Financiamento'!B6/'Pl. Financiamento'!B7,0)",
                self._t("Estrutura Equilibrada", "Balanced Capital", "Structure Équilibrée"),
                self._t("Rácio Dívida / Equity", "Debt / Equity Ratio", "Ratio Dette / Fonds Propres"),
                "0.00",
            ),
            (
                self._t("Conformidade Capital Próprio (>= 10%)", "Promoter Equity Rule (>= 10%)", "Conformité Fonds Propres (>= 10%)"),
                "='Inicial'!B8",
                ">= 10%",
                self._t("Regra BDA Obrigatória", "Mandatory BDA Rule", "Règle BDA Obligatoire"),
                "@",
            ),
            (
                self._t("Cumprimento Serviço da Dívida", "Debt Service Compliance", "Respect du Service de la Dette"),
                "='Inicial'!B10",
                self._t("Todos os anos positivos", "All Years Positive", "Toutes les années positives"),
                self._t("Controlo Cash-Flow", "Cash-Flow Check", "Contrôle Cash-Flow"),
                "@",
            ),
        ]
        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=self.cf,
            indicators_summary=self.summary,
            assumptions=self.assump,
            exchange_rate=self.fx,
            language=self.lang,
        )
        if exp_ctx:
            for lbl, val, note in exp_ctx["summary_rows"]:
                rows.append((f"[Brownfield] {lbl}", float(val), self.currency, note, self._styles["num_fmt"]))
            if exp_ctx.get("consolidated_min_dscr") is not None:
                rows.append((
                    self._t("[Brownfield] DSCR Consolidado Mínimo", "[Brownfield] Consolidated Min. DSCR", "[Brownfield] DSCR Consolidé Minimum"),
                    float(exp_ctx["consolidated_min_dscr"]),
                    ">= 1.20x",
                    self._t("Dívida Pré-Existente + Nova", "Existing + New Debt", "Dette Préexistante + Nouvelle"),
                    "0.00",
                ))

        for idx, (lbl, val, ref, verdict, fmt) in enumerate(rows):
            ws.row_dimensions[r].height = 21
            c1 = ws.cell(r, 1, lbl)
            c2 = ws.cell(r, 2, val)
            c3 = ws.cell(r, 3, ref)
            c4 = ws.cell(r, 4, verdict)
            c2.number_format = fmt
            for ci, c in enumerate((c1, c2, c3, c4), start=1):
                c.border = self._styles["border"]
                c.font = self._styles["f_lbl"] if ci == 1 else self._styles["f_val"]
                if idx % 2 == 1:
                    c.fill = self._styles["alt"]
            r += 1
        self._apply_col_widths(ws, {1: 44, 2: 24, 3: 28, 4: 30})
        self._write_signatory_block(ws, max_col=4, statement_kind="termo")

    def _write_signatory_block(self, ws, *, max_col: int = 4, statement_kind: str = "dre") -> None:
        bd = self.p.bankable_dossier.get("branding") if isinstance(getattr(self.p, "bankable_dossier", None), dict) else {}
        db = getattr(self.data, "branding", None)
        merged = {**(bd if isinstance(bd, dict) else {}), **(db if isinstance(db, dict) else {})}
        sig = extract_signatory_profile(
            merged,
            country_code=getattr(self.p, "country", "AO"),
            project_mode=getattr(self.p, "project_mode", "greenfield"),
            fallback_rep_name=getattr(self.p, "rep_full_name", "") or "",
            fallback_rep_role=getattr(self.p, "rep_role", "") or "",
            lang=self.lang,
        )
        rows = build_statement_signatory_rows(sig, lang=self.lang, statement_kind=statement_kind)
        r = (ws.max_row or 1) + 2
        cols = max(2, max_col)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=cols)
        hdr = ws.cell(r, 1, rows["scope_label"])
        hdr.fill = self._styles["dark_hdr"]
        hdr.font = self._styles["f_th"]
        ws.row_dimensions[r].height = 20
        r += 1
        items = [
            (self._t("Responsável Técnico", "Technical Lead", "Responsable Technique"), rows["tech_title"]),
            (self._t("Ordem & Cédula Profissional", "Body & License No.", "Ordre & Licence N°"), rows["reg_line"]),
        ]
        if rows.get("eng_line"):
            items.append((self._t("Co-Assinatura Engenharia", "Engineering Co-Signatory", "Co-Signature Ingénierie"), rows["eng_line"]))
        if rows.get("joint_seal_badge"):
            items.append((self._t("Selo Certificado", "Certified Seal", "Label Certifié"), rows["joint_seal_badge"]))
        if rows.get("hist_line"):
            items.append((self._t("Contabilista Histórico", "Historical Accountant", "Comptable Historique"), rows["hist_line"]))
        items.append((self._t("Enquadramento Legal", "Legal Compliance", "Conformité Légale"), rows["legal_note"]))
        for lbl, val in items:
            ws.cell(r, 1, lbl).font = self._styles["f_lbl"]
            ws.cell(r, 1).border = self._styles["border"]
            if cols > 2:
                ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=cols)
            vc = ws.cell(r, 2, val)
            vc.font = self._styles["f_val"]
            vc.alignment = Alignment(wrap_text=True, vertical="center")
            for ci in range(2, cols + 1):
                ws.cell(r, ci).border = self._styles["border"]
            ws.row_dimensions[r].height = 34 if lbl == items[-1][0] else 20
            r += 1
