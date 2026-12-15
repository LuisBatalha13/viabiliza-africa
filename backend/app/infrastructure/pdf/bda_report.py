from __future__ import annotations

from datetime import datetime
from typing import Any
from xml.sax.saxutils import escape as _xml_esc

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Spacer

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics
from app.domain.catalog.operational_taxonomy import build_operational_model_summary
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
from app.domain.catalog.signatory_compliance import (
    build_statement_signatory_rows,
    extract_signatory_profile,
)
from app.infrastructure.pdf.editorial_layouts import (
    build_pareto_cover_for_bundle,
    build_pareto_signatory_box,
    extract_pareto_cover_context,
)
from app.infrastructure.pdf.pdf_base import Paragraph, PdfReportBuilder
from app.infrastructure.pdf.report_charts import (
    build_cumulative_cashflow_chart,
    build_revenue_opex_ebitda_chart,
)
from app.infrastructure.pdf.report_themes import build_section_accent_heading


class BdaReportPdf(PdfReportBuilder):
    """
    Relatório Institucional Oficial BDA — Banco de Desenvolvimento de Angola.

    Estrutura alinhada integralmente aos documentos oficiais do BDA:
      1. EVTEF (`BDA - Informações e Dados Mínimos Requeridos para Elaboração do EVTEF`)
         em 8 capítulos técnicos oficiais;
      2. Formulário de Solicitação de Crédito (`FSC / BDA_Formulario`) — Página Inicial
         (indicadores de conformidade: Capital Próprio >= 10%, Cumprimento Serviço Dívida),
         Mapas - EP (Exploração Previsional), Mapas - CF (Fluxos de Caixa + Flags BDA),
         Mapas - BP (Balanço Previsional PGC), Garantias e Indicadores de Rentabilidade
         (VAL, TIR, Payback, IL, DSCR, Net Debt/EBITDA, Net Debt/Capitais Próprios);
      3. Checklist Oficial de Documentos BDA (`MODELO 501` — Candidatura & Pré-Desembolso).
    """

    BDA_ACCENT = colors.HexColor("#E65100")  # Laranja institucional EVTEF BDA
    BDA_GOLD = colors.HexColor("#F59E0B")
    BDA_SOFT = colors.HexColor("#FFF7ED")
    BDA_OK_BG = colors.HexColor("#DCFCE7")
    BDA_OK_FG = colors.HexColor("#166534")
    BDA_WARN_BG = colors.HexColor("#FEF3C7")
    BDA_WARN_FG = colors.HexColor("#92400E")
    BDA_BAD_BG = colors.HexColor("#FEE2E2")
    BDA_BAD_FG = colors.HexColor("#991B1B")

    def __init__(
        self,
        data: ReportDataBundle,
        *,
        verification_url: str,
        qr_image_b64: str | None,
        template_style: str | None = None,
    ) -> None:
        super().__init__(
            data,
            verification_url=verification_url,
            qr_image_b64=qr_image_b64,
            template_style=template_style,
        )
        self.lang = normalize_report_lang(self.lang)
        self._setup_bda_styles()

    def _sig_profile(self) -> dict:
        p = self.data.project
        bd = p.bankable_dossier.get("branding") if isinstance(getattr(p, "bankable_dossier", None), dict) else {}
        db = getattr(self.data, "branding", None)
        merged = {**(bd if isinstance(bd, dict) else {}), **(db if isinstance(db, dict) else {})}
        return extract_signatory_profile(
            merged,
            country_code=getattr(p, "country", "AO"),
            project_mode=getattr(p, "project_mode", "greenfield"),
            fallback_rep_name=getattr(p, "rep_full_name", "") or "",
            fallback_rep_role=getattr(p, "rep_role", "") or "",
            lang=self.lang,
        )

    def _setup_bda_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="BdaSubHead",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=10,
                leading=13,
                textColor=self.theme.primary,
                spaceBefore=8,
                spaceAfter=4,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BdaSmallNote",
                parent=self.styles["Normal"],
                fontName=self.theme.font_body,
                fontSize=8,
                leading=11,
                textColor=self.theme.text_muted,
                alignment=TA_LEFT,
                spaceAfter=4,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BdaBadgeCenter",
                parent=self.styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=8.5,
                leading=11,
                alignment=TA_CENTER,
                textColor=self.theme.text_dark,
            )
        )

    @staticmethod
    def _num(val: Any, default: float = 0.0) -> float:
        if val is None or val == "":
            return default
        try:
            return float(val)
        except (TypeError, ValueError):
            return default

    def _opt_num(self, val: Any) -> float | None:
        if val is None or val == "":
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return None

    def _money_safe(self, amount: Any, default: float = 0.0) -> str:
        val = self._num(amount, default)
        try:
            return self._money(val)
        except Exception:
            return f"{val:,.2f} {self.currency}"

    def _pct(self, val: Any, suffix: str = "%") -> str:
        num = self._opt_num(val)
        if num is None:
            return "—"
        return f"{num:.2f}{suffix}"

    def _years_count(self) -> int:
        cf = self.data.cash_flows or {}
        yrs = cf.get("years") or []
        op_yrs = [int(y) for y in yrs if isinstance(y, (int, float)) and int(y) >= 1]
        if op_yrs:
            return max(op_yrs)
        return max(int(self.data.project.horizon_years or 5), 1)

    def _slice_year_series(self, values: list[Any], total_years: int) -> list[Any]:
        """Normaliza séries Year 1..N (removendo Ano 0 se len == total_years + 1)."""
        if not isinstance(values, list):
            return []
        if len(values) == total_years + 1:
            return values[1:]
        return values[:total_years]

    def _financing_metrics(self) -> dict[str, Any]:
        p = self.data.project
        cf = self.data.cash_flows or {}
        s = self.data.indicators_summary or {}
        a = self.data.assumptions or {}

        capex_i = self._num(cf.get("capex_initial") or self.data.capex_total or p.investment_amount, 0.0)
        nfm_i = self._num(cf.get("nfm_initial") or s.get("nfm_initial"), 0.0)
        total_i0 = self._num(cf.get("global_investment_i0") or s.get("initial_investment"), capex_i + nfm_i)
        if total_i0 <= 0:
            total_i0 = self._num(p.investment_amount, 0.0)

        debt_ratio = self._num(a.get("debt_ratio"), 40.0)
        debt_ratio = max(0.0, min(100.0, debt_ratio))
        equity_ratio = max(0.0, 100.0 - debt_ratio)
        bda_amount = round(total_i0 * (debt_ratio / 100.0), 2)
        equity_amount = round(total_i0 - bda_amount, 2)

        interest_rate = self._num(a.get("interest_rate"), 15.0)
        loan_term = int(self._num(a.get("loan_term_years"), p.horizon_years or 5))
        grace_years = int(self._num(a.get("grace_period_years"), 0))
        amort_sys = str(a.get("amortization_system") or "price").upper()

        dscr_min = self._opt_num(s.get("dscr_min") or s.get("min_dscr"))
        dscr_avg = self._opt_num(s.get("dscr_avg") or s.get("avg_dscr"))
        if dscr_min is None:
            dscr_series = [self._opt_num(v) for v in (cf.get("dscr_annual") or []) if self._opt_num(v) is not None]
            if dscr_series:
                dscr_min = min(dscr_series)
                dscr_avg = sum(dscr_series) / len(dscr_series)

        total_years = self._years_count()
        cum_fcf = self._slice_year_series(cf.get("cumulative_fcf") or [], total_years)
        closing_cash = self._slice_year_series(cf.get("closing_cash") or [], total_years)
        cum_final = self._num(cum_fcf[-1], 0.0) if cum_fcf else self._num(s.get("npv"), 0.0)
        any_neg_cash = any(self._num(v, 0.0) < 0 for v in closing_cash)

        equity_ok = equity_ratio >= 10.0 - 1e-6
        if debt_ratio <= 0:
            debt_service_status = self._t(
                "Recursos Próprios (Sem Dívida)",
                "Equity Only (No Debt)",
                "Fonds Propres Uniquement (Sans Dette)",
            )
            debt_service_ok = True
        elif dscr_min is not None and dscr_min >= 1.25 and not any_neg_cash:
            debt_service_status = self._t(
                "Cumpre (DSCR >= 1.25x)",
                "Compliant (DSCR >= 1.25x)",
                "Conforme (DSCR >= 1,25x)",
            )
            debt_service_ok = True
        elif dscr_min is not None and dscr_min >= 1.0:
            debt_service_status = self._t(
                "Cumpre Parcialmente (Margem Justa)",
                "Marginally Compliant",
                "Conformité Limite (Marge Étroite)",
            )
            debt_service_ok = True
        else:
            debt_service_status = self._t(
                "Requer Ajuste (DSCR / Fluxo)",
                "Requires Adjustment",
                "Ajustement Requis (DSCR / Flux)",
            )
            debt_service_ok = False

        ebitda_series = self._slice_year_series(cf.get("ebitda") or [], total_years)
        ebitda_y1 = self._num(ebitda_series[0], 0.0) if ebitda_series else 0.0
        net_debt_ebitda = (bda_amount / ebitda_y1) if ebitda_y1 > 0 else None
        net_debt_equity = (bda_amount / equity_amount) if equity_amount > 0 else None

        return {
            "capex_i": capex_i,
            "nfm_i": nfm_i,
            "total_i0": total_i0,
            "debt_ratio": debt_ratio,
            "equity_ratio": equity_ratio,
            "bda_amount": bda_amount,
            "equity_amount": equity_amount,
            "interest_rate": interest_rate,
            "loan_term_years": loan_term,
            "grace_years": grace_years,
            "amort_system": amort_sys,
            "dscr_min": dscr_min,
            "dscr_avg": dscr_avg,
            "cum_final": cum_final,
            "equity_ok": equity_ok,
            "debt_service_status": debt_service_status,
            "debt_service_ok": debt_service_ok,
            "net_debt_ebitda": net_debt_ebitda,
            "net_debt_equity": net_debt_equity,
        }

    def _heading(self, code: str, title: str) -> None:
        self.elements.append(build_section_accent_heading(self.theme, f"{code} · {title}", width=17.0 * cm))
        self.elements.append(Spacer(1, 0.16 * cm))

    def _subhead(self, text: str) -> None:
        self.elements.append(Paragraph(text, self.styles["BdaSubHead"]))

    def _body(self, text: str) -> None:
        self.elements.append(Paragraph(text, self.styles["BodyJustify"]))
        self.elements.append(Spacer(1, 0.22 * cm))

    def add_table(
        self,
        headers: list[str],
        rows: list[list],
        col_widths: list | None = None,
        *,
        table_title: str | None = None,
    ) -> None:
        start_idx = len(self.elements)
        super().add_table(headers, rows, col_widths, table_title=table_title)
        if len(rows) <= 14 and len(self.elements) >= start_idx + 2:
            # Mantém o banner da tabela unido às suas linhas evitando cabeçalhos órfãos no fim da página
            chunk = self.elements[start_idx:-1]
            spacer = self.elements[-1]
            del self.elements[start_idx:]
            self.elements.append(KeepTogether(chunk))
            self.elements.append(spacer)

    def _build_bda_pareto_cover(self) -> None:
        p = self.data.project
        normative = "BDA EVTEF · FSC · MODELO 501 · PGC"
        self._cover_normative = normative
        self._pareto_cover_kwargs = extract_pareto_cover_context(
            self.data,
            report_kind="bda",
            unit_label=self._t("BDA · EVTEF & Modelo 501", "BDA · EVTEF & Model 501", "BDA · EVTEF & Modèle 501"),
            normative_label=normative,
            lang=self.lang,
        )
        self.elements.extend(
            build_pareto_cover_for_bundle(
                self.data,
                eyebrow=self._t(
                    "BANCO DE DESENVOLVIMENTO DE ANGOLA (BDA) · MODELO 501",
                    "DEVELOPMENT BANK OF ANGOLA (BDA) · MODEL 501",
                    "BANQUE DE DÉVELOPPEMENT DE L'ANGOLA (BDA) · MODÈLE 501",
                ),
                headline=self._t(
                    f"Estudo de Viabilidade BDA (EVTEF & FSC) — {p.name}",
                    f"BDA Feasibility Study (EVTEF & FSC) — {p.name}",
                    f"Étude de Faisabilité BDA (EVTEF & FSC) — {p.name}",
                ),
                scope_label=self._t("Dossiê BDA — EVTEF & FSC", "BDA Dossier — EVTEF & FSC", "Dossier BDA — EVTEF & FSC"),
                normative_short="BDA EVTEF · FSC · PGC",
                primary_color=self.theme.primary,
                width=17.4 * cm,
                horizon_years=self._years_count(),
            )
        )

    def build(self) -> bytes:
        p = self.data.project
        self._build_bda_pareto_cover()

        fin = self._financing_metrics()
        diag = self.data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
            sector=p.sector,
            dossier=getattr(p, "bankable_dossier", None),
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            cost_items=self.data.cost_items,
            province=getattr(p, "company_province", None),
        )
        op_drivers = (self.data.assumptions or {}).get("operational_drivers") if isinstance(self.data.assumptions, dict) else None
        skpis = self.data.sector_kpis or compute_sector_specific_kpis(
            p.sector,
            op_drivers,
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            currency=self.currency,
        )

        # Página 2: Página Inicial BDA (FSC) + Sumário Executivo
        self._build_fsc_initial_panel(fin, diag)

        # Capítulo 1 & 2 (EVTEF): Introdução, Identificação da Empresa & Governança
        self._build_chapter_1_2_company(diag)

        # Capítulo 3 (EVTEF): Projecto, Localização, Processo Produtivo, Investimento & Financiamento
        self._build_chapter_3_project_and_financing(fin, diag)

        # Capítulo 4 & 5 (EVTEF): Mercado, Concorrência, KPIs Sectoriais & Análise SWOT
        self._build_chapter_4_5_market_and_swot(diag, skpis)

        # Capítulo 6 (EVTEF): Plano de Negócios (CAPEX/OPEX, Mapas EP, CF, BP & Indicadores)
        self._build_chapter_6_business_plan(fin, diag)

        # Garantias & Serviço da Dívida BDA
        self._build_guarantees_and_debt_schedule(fin)

        # Capítulo 7 & 8 (EVTEF): Conclusão Técnica & Checklist Oficial BDA Modelo 501
        self._build_chapter_7_8_conclusion_and_checklist(fin)

        # Página Final: Certificação Digital & QR Code + SHA-256 Completo
        self.add_qr_verification_page()
        if self.data.verification_hash:
            self.elements.append(Spacer(1, 0.25 * cm))
            self.elements.append(
                Paragraph(
                    f"<b>Hash SHA-256:</b> {self.data.verification_hash}",
                    self.styles["BdaSmallNote"],
                )
            )
        return self.build_pdf()

    def _build_fsc_initial_panel(self, fin: dict[str, Any], diag: dict[str, Any]) -> None:
        p = self.data.project
        s = self.data.indicators_summary or {}
        bi = (diag or {}).get("bankability_index")
        readiness = self._num(bi.get("overall_score_pct") if isinstance(bi, dict) else bi, 0.0)

        self._heading(
            "FSC",
            self._t(
                "Página Inicial do Formulário de Solicitação de Crédito (BDA) & Síntese Executiva",
                "BDA Credit Application Cover Panel & Executive Summary",
                "Page d'Accueil du Formulaire de Demande de Crédit (BDA) & Synthèse Exécutive",
            ),
        )

        eq_badge = (
            self._t("CUMPRE >= 10%", "COMPLIANT >= 10%", "CONFORME >= 10%")
            if fin["equity_ok"]
            else self._t("NÃO CUMPRE < 10%", "NON-COMPLIANT < 10%", "NON CONFORME < 10%")
        )
        form_rows = [
            [
                self._t("Tipologia de Candidato", "Applicant Type", "Type de Demandeur"),
                self._t("Pessoa Colectiva (Sociedade Comercial / Promotor)", "Corporate Entity (Company / Promoter)", "Personne Morale (Société Commerciale / Promoteur)"),
                self._t("Estado do Formulário", "Form Status", "Statut du Formulaire"),
                self._t("Completo (EVTEF + Mapas)", "Complete (EVTEF + Schedules)", "Complet (EVTEF + Tableaux)"),
            ],
            [
                self._t("Sector / Actividade", "Sector / Activity", "Secteur / Activité"),
                f"{(p.sector or '—').replace('_', ' ').title()} · {p.company_activity or '—'}",
                self._t("Regra Recursos Próprios (>= 10%)", "Minimum Equity Rule (>= 10%)", "Règle Fonds Propres (>= 10%)"),
                f"{fin['equity_ratio']:.1f}% — {eq_badge}",
            ],
            [
                self._t("Moeda Financiamento BDA", "BDA Financing Currency", "Devise de Financement BDA"),
                self._t("AOA (Regra BDA: desembolso em Kwanzas)", "AOA (BDA Rule: disbursed in Kwanzas)", "AOA (Règle BDA : décaissement en Kwanzas)"),
                self._t("Cumprimento Serviço da Dívida", "Debt Service Compliance", "Conformité Service de la Dette"),
                fin["debt_service_status"],
            ],
            [
                self._t("Moeda do Plano de Negócios", "Business Plan Currency", "Devise du Plan d'Affaires"),
                f"{self.currency} ({self._t('Taxa câmbio aplicada', 'Applied FX rate', 'Taux de change appliqué')}: {self.data.exchange_rate:.4f})",
                self._t("Prontidão Bancável (A–F)", "Bankability Readiness (A–F)", "Préparation Bancable (A–F)"),
                f"{readiness:.1f}%",
            ],
            [
                self._t("Investimento Global (I0)", "Global Investment (I0)", "Investissement Global (I0)"),
                self._money_safe(fin["total_i0"]),
                self._t("Cash-Flow Acumulado (Ano N)", "Cumulative Cash Flow (Year N)", "Flux de Trésorerie Cumulé (Année N)"),
                self._money_safe(fin["cum_final"]),
            ],
        ]
        self.add_table(
            [
                self._t("CAMPO FSC BDA", "BDA FSC FIELD", "CHAMP FSC BDA"),
                self._t("VALOR / CONFIGURAÇÃO", "VALUE / CONFIG", "VALEUR / CONFIGURATION"),
                self._t("INDICADOR DE CONTROLO BDA", "BDA CONTROL INDICATOR", "INDICATEUR DE CONTRÔLE BDA"),
                self._t("SITUAÇÃO", "STATUS", "STATUT"),
            ],
            form_rows,
            col_widths=[4.2 * cm, 4.8 * cm, 4.3 * cm, 3.7 * cm],
            table_title=self._t("Painel de Controlo do Formulário BDA", "BDA Application Control Panel", "Tableau de Contrôle du Formulaire BDA"),
        )

        # Síntese executiva dos principais indicadores
        npv_val = self._money_safe(s.get("vpl") if s.get("vpl") is not None else s.get("npv"), 0.0)
        irr_val = self._pct(s.get("tir") if s.get("tir") is not None else s.get("irr"))
        yr_u = self._t("anos", "yrs", "ans")
        payback_val = (
            f"{self._num(s.get('payback_years')):.2f} {yr_u}"
            if self._opt_num(s.get("payback_years")) is not None
            else "—"
        )
        pi_raw = s.get("pi") if s.get("pi") is not None else s.get("profitability_index")
        pi_val = f"{self._num(pi_raw):.2f}x" if self._opt_num(pi_raw) is not None else "—"
        dscr_txt = f"{fin['dscr_min']:.2f}x" if fin["dscr_min"] is not None else "—"

        summary_txt = self._t(
            f"O presente Estudo de Viabilidade Técnica, Económica e Financeira (EVTEF) apresenta o projecto "
            f"<b>{p.name}</b>, promovido por <b>{p.company_name or p.name}</b> (NIF {p.company_tax_id or 'em tramitação'}), "
            f"com investimento global estimado de <b>{self._money_safe(fin['total_i0'])}</b> em horizonte de <b>{self._years_count()} anos</b>. "
            f"A estrutura propõe <b>{fin['debt_ratio']:.1f}%</b> ({self._money_safe(fin['bda_amount'])}) em financiamento BDA e "
            f"<b>{fin['equity_ratio']:.1f}%</b> ({self._money_safe(fin['equity_amount'])}) em recursos próprios. "
            f"Os indicadores de viabilidade registam VAL de <b>{npv_val}</b>, TIR de <b>{irr_val}</b>, "
            f"Payback de <b>{payback_val}</b>, Índice de Lucratividade de <b>{pi_val}</b> e DSCR mínimo de <b>{dscr_txt}</b>.",
            f"This EVTEF presents <b>{p.name}</b> by <b>{p.company_name or p.name}</b>, requiring total investment of "
            f"<b>{self._money_safe(fin['total_i0'])}</b> over <b>{self._years_count()} years</b> ({fin['debt_ratio']:.1f}% debt / {fin['equity_ratio']:.1f}% equity). "
            f"Key metrics: NPV {npv_val}, IRR {irr_val}, Payback {payback_val}, PI {pi_val}, min DSCR {dscr_txt}.",
            f"La présente Étude de Faisabilité Technique, Économique et Financière (EVTEF) présente le projet "
            f"<b>{p.name}</b>, porté par <b>{p.company_name or p.name}</b>, pour un investissement total de "
            f"<b>{self._money_safe(fin['total_i0'])}</b> sur <b>{self._years_count()} ans</b> ({fin['debt_ratio']:.1f}% dette BDA / {fin['equity_ratio']:.1f}% fonds propres). "
            f"Indicateurs clés : VAN <b>{npv_val}</b>, TRI <b>{irr_val}</b>, Payback <b>{payback_val}</b>, Indice de Profitabilité <b>{pi_val}</b> et DSCR minimum <b>{dscr_txt}</b>.",
        )
        self._body(summary_txt)

    def _build_chapter_1_2_company(self, diag: dict[str, Any]) -> None:
        p = self.data.project
        gov = (diag or {}).get("governance") or {}
        rep_name = p.rep_full_name or p.owner_name or "—"
        rep_role = p.rep_role or self._t("Sócio-Gerente / Director Geral", "Managing Director", "Gérant / Directeur Général")

        self._heading(
            "01–02",
            self._t(
                "Introdução, Apresentação da Empresa & Órgãos de Gestão",
                "Introduction, Company Profile & Management Governance",
                "Introduction, Présentation de l'Entreprise & Organes de Gouvernance",
            ),
        )
        self._body(
            p.description
            or self._t(
                f"O projecto {p.name} visa expandir a capacidade produtiva e comercial da {p.company_name or p.name} "
                f"em Angola, com foco no sector de {(p.sector or '').replace('_', ' ')}, substituição de importações e criação de emprego formal.",
                f"{p.name} expands productive and commercial capacity in Angola with strong import-substitution and job-creation impact.",
                f"Le projet {p.name} vise à développer les capacités productives et commerciales de {p.company_name or p.name} "
                f"en Angola, dans le secteur {(p.sector or '').replace('_', ' ')}, avec un fort impact en substitution aux importations et création d'emplois formels.",
            )
        )

        yes_pt_en_fr = (self._t("Sim", "Yes", "Oui"), self._t("Não", "No", "Non"))
        comp_rows = [
            [self._t("Denominação Social", "Company Name", "Raison Sociale"), p.company_name or p.name],
            [self._t("NIF (Contribuinte)", "Tax ID (NIF)", "NIF (Identifiant Fiscal)"), p.company_tax_id or self._t("Em tramitação", "Pending", "En cours")],
            [self._t("Objecto Social / CAE", "Main Activity / CAE", "Objet Social / Activité"), p.company_activity or (p.sector or "—").replace("_", " ").title()],
            [self._t("Localização / Sede", "Headquarters", "Localisation / Siège"), f"{p.company_address or '—'} · {p.company_municipality or '—'}, {p.company_province or 'Luanda'}"],
            [self._t("Contactos da Empresa", "Company Contacts", "Contacts de l'Entreprise"), f"Tel: {p.company_phone or '—'} · Email: {p.company_email or '—'}"],
            [self._t("Representante Legal / BI", "Legal Rep / ID", "Représentant Légal / Pièce ID"), f"{rep_name} ({rep_role}) · BI: {p.rep_id_number or '—'}"],
            [self._t("Contactos do Representante", "Rep Contacts", "Contacts du Représentant"), f"Tel: {p.rep_phone or '—'} · Email: {p.rep_email or '—'}"],
            [
                self._t("Governação & Sucessão (Secção E)", "Governance & Succession", "Gouvernance & Succession (Section E)"),
                self._t(
                    f"Conselho de Administração: {'Sim' if gov.get('has_board') else 'Não'} ({int(self._num(gov.get('directors_count'), 3))} membros) · "
                    f"Auditoria Externa: {'Sim' if gov.get('has_audit') else 'Não'} · Score Governação: {self._num(gov.get('governance_score_pct'), 100):.0f}%",
                    f"Board: {'Yes' if gov.get('has_board') else 'No'} ({int(self._num(gov.get('directors_count'), 3))} members) · Audit: {'Yes' if gov.get('has_audit') else 'No'}",
                    f"Conseil d'Administration : {yes_pt_en_fr[0] if gov.get('has_board') else yes_pt_en_fr[1]} ({int(self._num(gov.get('directors_count'), 3))} membres) · "
                    f"Audit Externe : {yes_pt_en_fr[0] if gov.get('has_audit') else yes_pt_en_fr[1]} · Score Gouvernance : {self._num(gov.get('governance_score_pct'), 100):.0f}%",
                ),
            ],
        ]
        if p.mission or p.vision:
            comp_rows.append([self._t("Missão & Visão", "Mission & Vision", "Mission & Vision"), f"{p.mission or '—'} | {p.vision or '—'}"])

        self.add_table(
            [self._t("ELEMENTO EVTEF BDA", "BDA EVTEF FIELD", "ÉLÉMENT EVTEF BDA"), self._t("INFORMAÇÃO DOCUMENTADA", "DOCUMENTED INFORMATION", "INFORMATION DOCUMENTÉE")],
            comp_rows,
            col_widths=[5.5 * cm, 11.5 * cm],
            table_title=self._t("2.1–2.4 Dados da Entidade Promotora", "2.1–2.4 Company Identification", "2.1–2.4 Identification de l'Entité Promotrice"),
        )

    def _build_chapter_3_project_and_financing(self, fin: dict[str, Any], diag: dict[str, Any]) -> None:
        p = self.data.project
        tech = (diag or {}).get("technical") or {}
        oper = (diag or {}).get("operational") or {}

        self._heading(
            "03",
            self._t(
                "Apresentação do Projecto, Infraestruturas, Investimento & Financiamento BDA",
                "Project Profile, Infrastructure, Investment & BDA Financing",
                "Présentation du Projet, Infrastructures, Investissement & Financement BDA",
            ),
        )

        hq_lbl = self._t("Sede", "HQ", "Siège")
        tech_rows = [
            [
                self._t("3.1 Localização & Acessos", "3.1 Location & Access", "3.1 Localisation & Accès"),
                self._t(
                    f"Província de {p.company_province or 'Luanda'} ({p.company_municipality or hq_lbl}). Distância ao mercado/escoamento: {self._num(tech.get('distance_to_market_km'), 0.0):.1f} km.",
                    f"{p.company_province or 'Luanda'} ({p.company_municipality or hq_lbl}). Distance to market: {self._num(tech.get('distance_to_market_km'), 0.0):.1f} km.",
                    f"Province de {p.company_province or 'Luanda'} ({p.company_municipality or hq_lbl}). Distance au marché : {self._num(tech.get('distance_to_market_km'), 0.0):.1f} km.",
                ),
            ],
            [
                self._t("3.2–3.3 Energia, Água & Infraestruturas", "3.2–3.3 Power, Water & Utilities", "3.2–3.3 Énergie, Eau & Infrastructures"),
                self._t(
                    f"Prontidão infraestrutural declarada: {self._num(tech.get('infra_readiness_pct'), 100.0):.0f}%. Utilização da capacidade instalada: {self._num(tech.get('utilization_pct'), 80.0):.1f}%.",
                    f"Infrastructure readiness: {self._num(tech.get('infra_readiness_pct'), 100.0):.0f}%. Capacity utilization: {self._num(tech.get('utilization_pct'), 80.0):.1f}%.",
                    f"Disponibilité des infrastructures : {self._num(tech.get('infra_readiness_pct'), 100.0):.0f}%. Utilisation des capacités : {self._num(tech.get('utilization_pct'), 80.0):.1f}%.",
                ),
            ],
            [
                self._t("3.4–3.6 Processo Produtivo, Insumos & Mão-de-Obra", "3.4–3.6 Operations & Workforce", "3.4–3.6 Processus Productif, Intrants & Main-d'Œuvre"),
                self._t(
                    f"Efectivo previsto: {int(self._num(oper.get('workers_count'), 12))} colaboradores (INSS 8% patronal / 3% trabalhador). "
                    f"Produtividade estimada: {self._num(oper.get('productivity_per_worker'), 0.0):,.1f} un/trab · Lead time operacional: {self._num(oper.get('lead_time_days'), 5.0):.1f} dias.",
                    f"Planned workforce: {int(self._num(oper.get('workers_count'), 12))} employees. Lead time: {self._num(oper.get('lead_time_days'), 5.0):.1f} days.",
                    f"Effectif prévu : {int(self._num(oper.get('workers_count'), 12))} employés. Délai d'exécution (lead time) : {self._num(oper.get('lead_time_days'), 5.0):.1f} jours.",
                ),
            ],
            [
                self._t("Elegibilidade de Bens (Norma BDA)", "Asset Eligibility (BDA Rule)", "Éligibilité des Actifs (Norme BDA)"),
                self._t(
                    "O BDA apenas financia bens/equipamentos em estado NOVO com factura pró-forma (exclui equipamentos usados e dívidas anteriores).",
                    "BDA strictly finances NEW equipment supported by pro-forma invoices.",
                    "La BDA finance strictement les équipements NEUFS appuyés par des factures pro-forma (à l'exclusion du matériel d'occasion et des dettes antérieures).",
                ),
            ],
        ]
        self.add_table(
            [self._t("COMPONENTE TÉCNICA EVTEF", "TECHNICAL COMPONENT", "COMPOSANTE TECHNIQUE EVTEF"), self._t("PARÂMETROS DECLARADOS", "DECLARED PARAMETERS", "PARAMÈTRES DÉCLARÉS")],
            tech_rows,
            col_widths=[5.5 * cm, 11.5 * cm],
            table_title=self._t("3.1–3.6 Diagnóstico Técnico-Operacional", "3.1–3.6 Technical & Operational Profile", "3.1–3.6 Diagnostic Technique et Opérationnel"),
        )

        # Quadro 3.8 Estrutura de Financiamento BDA
        yr_u = self._t("anos", "yrs", "ans")
        fin_rows = [
            [
                self._t("1. Recursos Próprios (mín. BDA 10%)", "1. Promoter Equity (BDA min 10%)", "1. Fonds Propres (min. BDA 10%)"),
                self._money_safe(fin["equity_amount"]),
                f"{fin['equity_ratio']:.1f}%",
                self._t("Cumpre" if fin["equity_ok"] else "Abaixo de 10%", "OK" if fin["equity_ok"] else "Below 10%", "Conforme" if fin["equity_ok"] else "Inférieur à 10%"),
            ],
            [
                self._t("2. Financiamento Solicitado ao BDA", "2. Requested BDA Loan", "2. Financement Demandé à la BDA"),
                self._money_safe(fin["bda_amount"]),
                f"{fin['debt_ratio']:.1f}%",
                f"{self._t('Taxa', 'Rate', 'Taux')} {fin['interest_rate']:.1f}% · {fin['loan_term_years']} {yr_u} ({fin['amort_system']})",
            ],
            [
                self._t("3. Financiamento de Outras Fontes", "3. Other Financing Sources", "3. Autres Sources de Financement"),
                self._money_safe(0.0),
                "0.0%",
                "—",
            ],
            [
                self._t("TOTAL INVESTIMENTO GLOBAL (I0 = CAPEX + NFM0)", "TOTAL INVESTMENT (I0 = CAPEX + NWC0)", "INVESTISSEMENT GLOBAL TOTAL (I0 = CAPEX + BFR0)"),
                self._money_safe(fin["total_i0"]),
                "100.0%",
                self._t(
                    f"CAPEX: {self._money_safe(fin['capex_i'])} | Fundo Maneio (NFM0): {self._money_safe(fin['nfm_i'])}",
                    f"CAPEX: {self._money_safe(fin['capex_i'])} | NWC0: {self._money_safe(fin['nfm_i'])}",
                    f"CAPEX : {self._money_safe(fin['capex_i'])} | BFR0 : {self._money_safe(fin['nfm_i'])}",
                ),
            ],
        ]
        self.add_table(
            [
                self._t("FONTES E USOS DO FINANCIAMENTO", "FUNDING SOURCES", "SOURCES DE FINANCEMENT"),
                self._t(f"MONTANTE ({self.currency})", f"AMOUNT ({self.currency})", f"MONTANT ({self.currency})"),
                "%",
                self._t("CONDIÇÕES & CONFORMIDADE BDA", "BDA TERMS & COMPLIANCE", "CONDITIONS & CONFORMITÉ BDA"),
            ],
            fin_rows,
            col_widths=[5.6 * cm, 3.8 * cm, 1.8 * cm, 5.8 * cm],
            table_title=self._t("3.7–3.9 Quadro de Financiamento e Serviço da Dívida BDA", "3.7–3.9 BDA Financing & Debt Terms", "3.7–3.9 Structure de Financement et Service de la Dette BDA"),
        )

    def _build_chapter_4_5_market_and_swot(self, diag: dict[str, Any], skpis: list[dict[str, Any]]) -> None:
        p = self.data.project
        comm = (diag or {}).get("commercial") or {}

        self._heading(
            "04–05",
            self._t(
                "Estudo de Mercado, KPIs do Sector & Análise SWOT",
                "Market & Competition Analysis, Sector KPIs & SWOT",
                "Étude de Marché, KPI Sectoriels & Analyse SWOT",
            ),
        )

        mkt_rows = [
            [
                self._t("Mercado Total (TAM) / Endereçável (SAM) / Alvo (SOM)", "TAM / SAM / SOM", "Marché Total (TAM) / Accessible (SAM) / Cible (SOM)"),
                f"{self._money_safe(comm.get('tam_aoa'))} / {self._money_safe(comm.get('sam_aoa'))} / {self._money_safe(comm.get('som_aoa'))}",
            ],
            [
                self._t("CAGR do Mercado & Quota Prevista", "Market CAGR & Share", "TCAC du Marché & Part Prévue"),
                f"CAGR: {self._num(comm.get('cagr_pct'), 8.0):.2f}% · {self._t('Quota', 'Share', 'Part')}: {self._num(comm.get('market_share_pct'), 0.0):.2f}%",
            ],
            [
                self._t("Perfil de Clientes, Ticket Médio & LTV", "Customers, Avg Ticket & LTV", "Profil Clients, Panier Moyen & LTV"),
                f"{self._t('Clientes/Ano', 'Customers/Yr', 'Clients/An')}: {int(self._num(comm.get('target_customers') or comm.get('customers_count'), 0))} · Ticket: {self._money_safe(comm.get('avg_ticket_aoa'))} · LTV: {self._money_safe(comm.get('client_ltv_aoa') or comm.get('ltv_aoa'))}",
            ],
            [
                self._t("Estratégia Comercial & Concorrência", "Commercial Strategy & Rivals", "Stratégie Commerciale & Concurrence"),
                self._t(
                    "Diferenciação por produção nacional em conformidade normativa, canais B2B/B2C locais e menor exposição cambial.",
                    "Competitive positioning through local value-addition, reliable supply and import substitution.",
                    "Positionnement compétitif par la production locale conforme aux normes, des canaux B2B/B2C locaux et une moindre exposition au change.",
                ),
            ],
        ]
        self.add_table(
            [self._t("DIMENSÃO DE MERCADO (CAP. 4 EVTEF)", "MARKET DIMENSION", "DIMENSION DU MARCHÉ (CHAP. 4 EVTEF)"), self._t("DADOS & PARÂMETROS", "DATA & PARAMETERS", "DONNÉES & PARAMÈTRES")],
            mkt_rows,
            col_widths=[6.0 * cm, 11.0 * cm],
            table_title=self._t("4.1–4.6 Enquadramento de Mercado (Secção A)", "4.1–4.6 Commercial Viability", "4.1–4.6 Viabilité Commerciale (Section A)"),
        )

        if skpis:
            sk_rows = [
                [
                    str(item.get("label_fr") if (self.lang == "fr" and item.get("label_fr")) else trilingue(self.lang, item.get("label_pt") or item.get("key"), item.get("label_en") or item.get("label_pt") or item.get("key"))),
                    f"{self._num(item.get('value')):,.2f} {item.get('unit') or ''}".strip()
                    if isinstance(item.get("value"), (int, float))
                    else str(item.get("value") or "—"),
                    str(item.get("formula") or "—"),
                ]
                for item in skpis[:8]
            ]
            self.add_table(
                [self._t("KPI SECTORIAL", "SECTOR KPI", "KPI SECTORIEL"), self._t("VALOR", "VALUE", "VALEUR"), self._t("FÓRMULA / CRITÉRIO", "FORMULA / BENCHMARK", "FORMULE / CRITÈRE")],
                sk_rows,
                col_widths=[5.6 * cm, 4.4 * cm, 7.0 * cm],
                table_title=self._t("Indicadores Específicos do Sector", "Sector-Specific Benchmarks", "Indicateurs Spécifiques du Secteur"),
            )

        # Matriz SWOT (Cap. 5 EVTEF / Aba Análise SWOT BDA)
        swot = p.swot_analysis if isinstance(p.swot_analysis, dict) else {}
        strengths = swot.get("strengths") or [
            self._t("Enquadramento prioritário no portfólio produtivo do BDA", "Alignment with BDA priority productive sectors", "Alignement avec les secteurs productifs prioritaires de la BDA"),
            self._t("Estrutura financeira testada com DSCR e fluxos previsionais", "Validated DSCR and financial stress testing", "Structure financière validée par tests DSCR et prévisions de trésorerie"),
        ]
        weaknesses = swot.get("weaknesses") or [
            self._t("Necessidade de cumprimento documental contínuo (Modelo 501)", "Strict ongoing compliance documentation", "Exigence de conformité documentaire continue (Modèle 501)"),
            self._t("Dependência inicial de insumos técnicos especializados", "Initial reliance on technical inputs", "Dépendance initiale vis-à-vis d'intrants techniques spécialisés"),
        ]
        opportunities = swot.get("opportunities") or [
            self._t("Substituição de importações e incentivos PRODESI / AIPEX", "Import substitution and PRODESI/AIPEX incentives", "Substitution aux importations et incitations PRODESI / AIPEX"),
            self._t("Financiamento de longo prazo em Kwanzas via BDA", "Long-term AOA funding via BDA", "Financement à long terme en Kwanzas via la BDA"),
        ]
        threats = swot.get("threats") or [
            self._t("Volatilidade cambial e inflação de custos operacionais", "FX volatility and operating cost inflation", "Volatilité du change et inflation des coûts opérationnels"),
            self._t("Atrasos logísticos ou na cadeia de abastecimento", "Supply chain and utility reliability risks", "Risques logistiques ou d'approvisionnement"),
        ]

        def _fmt_bullets(items: Any) -> str:
            if isinstance(items, list):
                return "<br/>".join(f"• {str(x)}" for x in items[:5])
            return f"• {str(items)}"

        swot_rows = [
            [
                f"<b>{self._t('FORÇAS (Strengths)', 'STRENGTHS', 'FORCES')}</b><br/>{_fmt_bullets(strengths)}",
                f"<b>{self._t('FRAQUEZAS (Weaknesses)', 'WEAKNESSES', 'FAIBLESSES')}</b><br/>{_fmt_bullets(weaknesses)}",
            ],
            [
                f"<b>{self._t('OPORTUNIDADES (Opportunities)', 'OPPORTUNITIES', 'OPPORTUNITÉS')}</b><br/>{_fmt_bullets(opportunities)}",
                f"<b>{self._t('AMEAÇAS (Threats)', 'THREATS', 'MENACES')}</b><br/>{_fmt_bullets(threats)}",
            ],
        ]
        self.add_table(
            [self._t("FACTORES POSITIVOS", "POSITIVE FACTORS", "FACTEURS POSITIFS"), self._t("DESAFIOS & MITIGAÇÃO", "CHALLENGES & RISK FACTORS", "DÉFIS & ATTÉNUATION")],
            swot_rows,
            col_widths=[8.5 * cm, 8.5 * cm],
            table_title=self._t("5. Matriz Estratégica SWOT (Folha Análise SWOT BDA)", "5. SWOT Strategic Matrix", "5. Matrice Stratégique SWOT"),
        )

    def _build_chapter_6_business_plan(self, fin: dict[str, Any], diag: dict[str, Any]) -> None:
        self.elements.append(PageBreak())
        self._heading(
            "06",
            self._t(
                "Plano de Negócios — Investimentos, Mapas Financeiros BDA (EP, CF, BP) & Indicadores",
                "Business Plan — Investments, BDA Financial Maps & Profitability Indicators",
                "Plan d'Affaires — Investissements, Tableaux Financiers BDA (CR, FT, Bilan) & Indicateurs",
            ),
        )

        # 6.1 Itens de Investimento (CAPEX) e Custos Operacionais
        items = self.data.cost_items or []
        if items:
            item_rows = [
                [
                    str(it.get("type") or it.get("item_type") or "capex").upper(),
                    str(it.get("category") or "—")[:26],
                    str(it.get("description") or "—")[:42],
                    self._money_safe(it.get("total") if it.get("total") is not None else it.get("total_amount"), 0.0),
                    str(it.get("origin") or "local").title(),
                ]
                for it in items[:18]
            ]
            self.add_table(
                [
                    self._t("TIPO", "TYPE", "TYPE"),
                    self._t("CATEGORIA", "CATEGORY", "CATÉGORIE"),
                    self._t("DESCRIÇÃO", "DESCRIPTION", "DESCRIPTION"),
                    self._t(f"VALOR ({self.currency})", f"AMOUNT ({self.currency})", f"MONTANT ({self.currency})"),
                    self._t("ORIGEM", "ORIGIN", "ORIGINE"),
                ],
                item_rows,
                col_widths=[1.8 * cm, 3.4 * cm, 6.4 * cm, 3.4 * cm, 2.0 * cm],
                table_title=self._t("6.1 Quadro Discriminado de Investimentos e Custos (CAPEX / OPEX)", "6.1 CAPEX & OPEX Breakdown", "6.1 Détail des Investissements et Coûts (CAPEX / OPEX)"),
            )

        # 6.1.B Modelo Financeiro Operacional (Taxonomia SSoT: Fontes de Receita, OPEX Funcional & Normas)
        p = self.data.project
        op_mod = build_operational_model_summary(
            sector=getattr(p, "sector", None),
            country=getattr(p, "country", "AO"),
            currency=self.currency,
            language=self.lang,
            assumptions=self.data.assumptions or {},
            cost_items=self.data.cost_items or [],
            cash_flows=self.data.cash_flows or {},
        )
        if op_mod.get("revenue_streams") or op_mod.get("opex_groups"):
            rev_rows = []
            for st in (op_mod.get("revenue_streams") or [])[:10]:
                status_lbl = (
                    self._t("Permitida", "Allowed", "Autorisée")
                    if st.get("enabled", True)
                    else self._t("Excluída (Norma)", "Excluded (Rule)", "Exclue (Règle)")
                )
                amt_lbl = (
                    self._money_safe(st.get("annual_amount_base"), 0.0)
                    if st.get("enabled", True)
                    else self._t("0,00 (Vedado)", "0.00 (Excluded)", "0,00 (Exclu)")
                )
                rev_rows.append([
                    _xml_esc(str(st.get("name") or "")),
                    _xml_esc(str(st.get("billing_model") or "")),
                    amt_lbl,
                    f"{float(st.get('share_pct') or 0.0):.1f}%",
                    status_lbl,
                ])
            if rev_rows:
                self.add_table(
                    [
                        self._t("FONTE DE RECEITA", "REVENUE STREAM", "SOURCE DE REVENUS"),
                        self._t("MODELO / BASE", "BILLING MODEL", "MODÈLE DE FACTURATION"),
                        self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})", f"AN 1 ({self.currency})"),
                        self._t("PESO", "SHARE", "PART"),
                        self._t("ENQUADRAMENTO", "STATUS", "STATUT"),
                    ],
                    rev_rows,
                    col_widths=[5.2 * cm, 4.3 * cm, 3.2 * cm, 1.5 * cm, 2.8 * cm],
                    table_title=self._t(
                        "6.1.B Fontes de Receita &amp; Enquadramento Regulatório",
                        "6.1.B Revenue Streams &amp; Regulatory Compliance",
                        "6.1.B Sources de Revenus &amp; Conformité Réglementaire",
                    ),
                )
            reg_notes = op_mod.get("regulatory_notes") or []
            if reg_notes:
                notes_html = " · ".join(_xml_esc(str(n)) for n in reg_notes[:4])
                self.elements.append(
                    Paragraph(
                        f"<b>{self._t('Notas Regulatórias Sectoriais:', 'Sector Regulatory Notes:', 'Notes Réglementaires Sectorielles :')}</b> {notes_html}",
                        self.styles["BodyText"] if "BodyText" in self.styles else self.styles["Normal"],
                    )
                )
                self.elements.append(Spacer(1, 0.2 * cm))

            opx_mod_rows = []
            for grp in (op_mod.get("opex_groups") or [])[:6]:
                opx_mod_rows.append([
                    f"<b>{_xml_esc(str(grp.get('label') or '').upper())}</b>",
                    f"<b>{self._t('Subtotal do bloco', 'Group subtotal', 'Sous-total du bloc')}</b>",
                    f"<b>{self._money_safe(grp.get('total_base'), 0.0)}</b>",
                    f"<b>{float(grp.get('share_pct') or 0.0):.1f}%</b>",
                ])
                for si in (grp.get("items") or [])[:8]:
                    opx_mod_rows.append([
                        "",
                        f"• {_xml_esc(str(si.get('label') or ''))}",
                        self._money_safe(si.get("annual_amount_base"), 0.0),
                        f"{float(si.get('share_pct') or 0.0):.1f}%",
                    ])
            if opx_mod_rows:
                self.add_table(
                    [
                        self._t("BLOCO OPEX", "OPEX GROUP", "BLOC OPEX"),
                        self._t("SUB-RUBRICA OPERACIONAL", "OPERATING SUB-ITEM", "SOUS-RUBRIQUE OPÉRATIONNELLE"),
                        self._t(f"ANO 1 ({self.currency})", f"YEAR 1 ({self.currency})", f"AN 1 ({self.currency})"),
                        self._t("PESO", "SHARE", "PART"),
                    ],
                    opx_mod_rows,
                    col_widths=[4.4 * cm, 7.6 * cm, 3.3 * cm, 1.7 * cm],
                    table_title=self._t(
                        "6.1.C Estrutura Funcional de OPEX (2 Níveis)",
                        "6.1.C Two-Level Functional OPEX Breakdown",
                        "6.1.C Structure Fonctionnelle des OPEX (2 Niveaux)",
                    ),
                )

        cf = self.data.cash_flows or {}
        total_years = self._years_count()
        revs = self._slice_year_series(cf.get("revenue") or [], total_years)
        opex = self._slice_year_series(cf.get("opex") or [], total_years)
        ebitda = self._slice_year_series(cf.get("ebitda") or [], total_years)
        depreciation = self._slice_year_series(cf.get("depreciation") or [], total_years)
        ebit = self._slice_year_series(cf.get("ebit") or [], total_years)
        interest = self._slice_year_series(cf.get("interest") or [], total_years)
        taxes = self._slice_year_series(cf.get("tax") or [], total_years)
        net_inc = self._slice_year_series(cf.get("net_income") or [], total_years)
        fcf = self._slice_year_series(cf.get("free_cash_flow") or [], total_years)
        cum_fcf = self._slice_year_series(cf.get("cumulative_fcf") or [], total_years)
        principal = self._slice_year_series(cf.get("debt_principal") or [], total_years)
        dscr_arr = self._slice_year_series(cf.get("dscr_annual") or [], total_years)
        closing_cash = self._slice_year_series(cf.get("closing_cash") or [], total_years)
        delta_nfm = self._slice_year_series(cf.get("delta_working_capital") or [], total_years)

        n = len(revs)
        if n > 0:
            years_list = list(range(1, n + 1))
            # Gráficos vetoriais nativos
            try:
                fx = float(self.data.exchange_rate or 1.0)
                chart1 = build_revenue_opex_ebitda_chart(
                    years_list,
                    [self._num(v) * fx for v in revs],
                    [self._num(v) * fx for v in opex],
                    [self._num(v) * fx for v in ebitda],
                    currency=self.currency,
                    width=480,
                    height=155,
                    theme=self.theme,
                    language=self.lang,
                )
                self.elements.append(chart1)
                self.elements.append(Spacer(1, 0.25 * cm))
            except Exception:
                pass

            # Mapas - EP (Exploração Previsional / DRE) dividido em blocos de até 5 anos para legibilidade A4
            for start_idx in range(0, n, 5):
                end_idx = min(n, start_idx + 5)
                yr_cols = [self._t(f"Ano {y}", f"Year {y}", f"An {y}") for y in range(start_idx + 1, end_idx + 1)]
                col_w = [5.5 * cm] + [(11.5 / len(yr_cols)) * cm] * len(yr_cols)

                def _row(label: str, arr: list[Any], *, neg: bool = False) -> list[str]:
                    vals = []
                    for i in range(start_idx, end_idx):
                        v = self._num(arr[i], 0.0) if i < len(arr) else 0.0
                        if neg and v > 0:
                            v = -v
                        vals.append(self._money_safe(v))
                    return [label] + vals

                ep_rows = [
                    _row(self._t("1. Volume de Vendas (+)", "1. Sales Revenue (+)", "1. Chiffre d'Affaires (+)"), revs),
                    _row(self._t("2. Custos Operacionais / OPEX (-)", "2. Operating Costs / OPEX (-)", "2. Coûts d'Exploitation / OPEX (-)"), opex, neg=True),
                    _row(self._t("3. EBITDA (1 - 2)", "3. EBITDA (1 - 2)", "3. EBE / EBITDA (1 - 2)"), ebitda),
                    _row(self._t("4. Amortizações e Depreciações (-)", "4. Depreciation & Amortization (-)", "4. Amortissements & Dotations (-)"), depreciation, neg=True),
                    _row(self._t("5. EBIT / Resultado Operacional (3 - 4)", "5. EBIT / Operating Income (3 - 4)", "5. EBIT / Résultat d'Exploitation (3 - 4)"), ebit),
                    _row(self._t("6. Encargos Financeiros / Juros (-)", "6. Financial Charges / Interest (-)", "6. Charges Financières / Intérêts (-)"), interest, neg=True),
                    _row(self._t("7. Imposto Industrial (-)", "7. Corporate Income Tax (-)", "7. Impôt sur les Sociétés (-)"), taxes, neg=True),
                    _row(self._t("8. Resultado Líquido do Exercício (5 - 6 - 7)", "8. Net Income for the Year (5 - 6 - 7)", "8. Résultat Net de l'Exercice (5 - 6 - 7)"), net_inc),
                ]
                self.add_table(
                    [self._t("RUBRICA (MAPAS - EP)", "LINE ITEM (MAPAS - EP)", "POSTE (MAPAS - EP)")] + yr_cols,
                    ep_rows,
                    col_widths=col_w,
                    table_title=self._t(
                        f"6.3 Mapas - EP: Conta de Exploração Previsional (Anos {start_idx + 1}–{end_idx})",
                        f"6.3 Income Statement Projection (Years {start_idx + 1}–{end_idx})",
                        f"6.3 Compte de Résultat Prévisionnel (Ans {start_idx + 1}–{end_idx})",
                    ),
                )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(
                build_pareto_signatory_box(
                    self._sig_profile(),
                    lang=self.lang,
                    statement_kind="dre",
                    theme=self.theme,
                    width=17.0 * cm,
                )
            )
            self.elements.append(Spacer(1, 0.18 * cm))

            # Mapas - CF (Fluxos de Caixa + Flags Oficiais BDA)
            for start_idx in range(0, n, 5):
                end_idx = min(n, start_idx + 5)
                yr_cols = [self._t(f"Ano {y}", f"Year {y}", f"An {y}") for y in range(start_idx + 1, end_idx + 1)]
                col_w = [5.5 * cm] + [(11.5 / len(yr_cols)) * cm] * len(yr_cols)

                cf_rows = []
                cf_op = [
                    self._num(ebitda[i], 0.0) - self._num(taxes[i], 0.0) - (self._num(delta_nfm[i], 0.0) if i < len(delta_nfm) else 0.0)
                    for i in range(n)
                ]

                def _cf_row(label: str, arr: list[Any], *, neg: bool = False) -> list[str]:
                    vals = []
                    for i in range(start_idx, end_idx):
                        v = self._num(arr[i], 0.0) if i < len(arr) else 0.0
                        if neg and v > 0:
                            v = -v
                        vals.append(self._money_safe(v))
                    return [label] + vals

                cf_rows.append(_cf_row(self._t("1. Cash-Flow Operacional Líquido (+)", "1. Net Operating Cash Flow (+)", "1. Flux de Trésorerie Opérationnel Net (+)"), cf_op))
                cf_rows.append(_cf_row(self._t("2. Reembolso BDA Capital (-)", "2. BDA Principal Repayment (-)", "2. Remboursement Principal BDA (-)"), principal, neg=True))
                cf_rows.append(_cf_row(self._t("3. Reembolso BDA Juros (-)", "3. BDA Interest Payment (-)", "3. Paiement Intérêts BDA (-)"), interest, neg=True))
                cf_rows.append(_cf_row(self._t("4. Free Cash Flow Projecto (FCFF)", "4. Project Free Cash Flow (FCFF)", "4. Flux de Trésorerie Disponible (FCFF)"), fcf))
                cf_rows.append(_cf_row(self._t("5. Cash-Flow Acumulado", "5. Cumulative Cash Flow", "5. Flux de Trésorerie Cumulé"), cum_fcf))

                pos_flags = [self._t("Cash flow Positivo?", "Positive Cash Flow?", "Trésorerie Positive ?")]
                debt_flags = [self._t("Cumpre Serviço da Dívida?", "Debt Service Compliant?", "Service de la Dette Couvert ?")]
                for i in range(start_idx, end_idx):
                    cc = self._num(closing_cash[i], 0.0) if i < len(closing_cash) else self._num(cum_fcf[i], 0.0)
                    pos_flags.append(self._t("Sim", "Yes", "Oui") if cc >= 0 else self._t("Não", "No", "Non"))
                    pr = self._num(principal[i], 0.0) if i < len(principal) else 0.0
                    ir = self._num(interest[i], 0.0) if i < len(interest) else 0.0
                    ds_val = self._opt_num(dscr_arr[i]) if i < len(dscr_arr) else None
                    if pr == 0 and ir == 0:
                        debt_flags.append(self._t("Sem Serviço", "No Service", "Sans Service"))
                    elif pr == 0 and ir > 0:
                        debt_flags.append(self._t("Carência", "Grace", "Différé") if (ds_val is None or ds_val >= 1.0) else self._t("Não", "No", "Non"))
                    elif ds_val is not None and ds_val >= 1.0:
                        debt_flags.append(f"{self._t('Sim', 'Yes', 'Oui')} ({ds_val:.2f}x)")
                    else:
                        debt_flags.append(self._t("Não", "No", "Non"))
                cf_rows.append(pos_flags)
                cf_rows.append(debt_flags)

                self.add_table(
                    [self._t("FLUXOS & CONTROLO (MAPAS - CF)", "CASH FLOW & BDA CHECKS", "FLUX & CONTRÔLE (MAPAS - CF)")] + yr_cols,
                    cf_rows,
                    col_widths=col_w,
                    table_title=self._t(
                        f"6.3 Mapas - CF: Cash Flows e Serviço da Dívida (Anos {start_idx + 1}–{end_idx})",
                        f"6.3 Cash Flow Statement & Debt Compliance (Years {start_idx + 1}–{end_idx})",
                        f"6.3 Tableau des Flux de Trésorerie & Service de la Dette (Ans {start_idx + 1}–{end_idx})",
                    ),
                )

            try:
                fx = float(self.data.exchange_rate or 1.0)
                chart2 = build_cumulative_cashflow_chart(
                    years_list,
                    [self._num(v) * fx for v in cum_fcf],
                    currency=self.currency,
                    width=480,
                    height=145,
                    theme=self.theme,
                    language=self.lang,
                )
                self.elements.append(chart2)
                self.elements.append(Spacer(1, 0.25 * cm))
            except Exception:
                pass

        # Mapas - BP (Balanço Previsional PGC resumido)
        bs = cf.get("balance_sheet") or []
        if isinstance(bs, list) and len(bs) > 1:
            bs_slice = [row for row in bs if isinstance(row, dict)][:6]
            bp_rows = [
                [
                    self._t(f"Ano {int(self._num(row.get('year'), idx))}", f"Year {int(self._num(row.get('year'), idx))}", f"An {int(self._num(row.get('year'), idx))}"),
                    self._money_safe(row.get("non_current_net") if row.get("non_current_net") is not None else row.get("fixed_assets_net"), 0.0),
                    self._money_safe(row.get("current_assets") if row.get("current_assets") is not None else (self._num(row.get("cash"), 0.0) + self._num(row.get("working_capital"), 0.0))),
                    self._money_safe(row.get("total_assets"), 0.0),
                    self._money_safe(row.get("total_equity") if row.get("total_equity") is not None else row.get("equity"), 0.0),
                    self._money_safe(self._num(row.get("debt_long_term"), 0.0) + self._num(row.get("current_liabilities"), 0.0) if row.get("debt_long_term") is not None else row.get("debt_balance"), 0.0),
                ]
                for idx, row in enumerate(bs_slice)
            ]
            self.add_table(
                [
                    self._t("PERÍODO", "PERIOD", "PÉRIODE"),
                    self._t("ACTIVO FIXO LÍQ.", "NET FIXED ASSETS", "ACTIF IMMOBILISÉ NET"),
                    self._t("ACTIVO CIRCULANTE", "CURRENT ASSETS", "ACTIF CIRCULANT"),
                    self._t("TOTAL ACTIVO", "TOTAL ASSETS", "TOTAL ACTIF"),
                    self._t("CAPITAIS PRÓPRIOS", "EQUITY", "CAPITAUX PROPRES"),
                    self._t("PASSIVO / DÍVIDA", "DEBT / LIABILITIES", "DETTES / PASSIF"),
                ],
                bp_rows,
                col_widths=[1.8 * cm, 3.0 * cm, 3.1 * cm, 3.1 * cm, 3.0 * cm, 3.0 * cm],
                table_title=self._t("6.3 Mapas - BP: Balanço Previsional (PGC Angola)", "6.3 Projected Balance Sheet", "6.3 Bilan Prévisionnel (PGC Angola)"),
            )
            self.elements.append(Spacer(1, 0.12 * cm))
            self.elements.append(
                build_pareto_signatory_box(
                    self._sig_profile(),
                    lang=self.lang,
                    statement_kind="balanco",
                    theme=self.theme,
                    width=17.0 * cm,
                )
            )
            self.elements.append(Spacer(1, 0.18 * cm))

        # 6.4 Indicadores de Rentabilidade BDA + ESG
        s = self.data.indicators_summary or {}
        esg = (diag or {}).get("esg") or {}
        nd_ebitda = f"{fin['net_debt_ebitda']:.2f}x" if fin["net_debt_ebitda"] is not None else "—"
        nd_eq = f"{fin['net_debt_equity']:.2f}x" if fin["net_debt_equity"] is not None else "—"
        npv_raw = s.get("vpl") if s.get("vpl") is not None else s.get("npv")
        irr_raw = s.get("tir") if s.get("tir") is not None else s.get("irr")
        pi_raw = s.get("pi") if s.get("pi") is not None else s.get("profitability_index")
        yr_u = self._t("anos", "yrs", "ans")

        ind_rows = [
            [
                self._t("VAL — Valor Actual Líquido (NPV)", "NPV — Net Present Value", "VAN — Valeur Actuelle Nette"),
                self._money_safe(npv_raw, 0.0),
                self._t("VAL > 0", "NPV > 0", "VAN > 0"),
                self._t("Viável" if self._num(npv_raw, 0.0) > 0 else "Inviável", "Viable" if self._num(npv_raw, 0.0) > 0 else "Non-viable", "Viable" if self._num(npv_raw, 0.0) > 0 else "Non viable"),
            ],
            [
                self._t("TIR — Taxa Interna de Rentabilidade (IRR)", "IRR — Internal Rate of Return", "TRI — Taux de Rentabilité Interne"),
                self._pct(irr_raw),
                self._t("TIR > WACC", "IRR > WACC", "TRI > CMPC"),
                self._t("Atrativa", "Attractive", "Attractive") if (self._opt_num(irr_raw) or 0) > self._num((self.data.assumptions or {}).get("discount_rate"), 12.0) else self._t("Atenção", "Caution", "Attention"),
            ],
            [
                self._t("Payback Period (Recuperação do Investimento)", "Payback Period (Investment Recovery)", "Délai de Récupération (Payback)"),
                f"{self._num(s.get('payback_years')):.2f} {yr_u}" if self._opt_num(s.get("payback_years")) is not None else "—",
                f"<= {self._years_count()} {yr_u}",
                self._t("Recuperável no horizonte", "Recovers in horizon", "Récupérable sur l'horizon"),
            ],
            [
                self._t("Índice de Lucratividade (IL / PI)", "Profitability Index (PI)", "Indice de Profitabilité (IP)"),
                f"{self._num(pi_raw):.2f}x" if self._opt_num(pi_raw) is not None else "—",
                self._t("IL > 1.0x", "PI > 1.0x", "IP > 1,0x"),
                self._t("Criação de Valor" if self._num(pi_raw, 0.0) >= 1.0 else "Abaixo de 1.0x", "Value Creation" if self._num(pi_raw, 0.0) >= 1.0 else "Below 1.0x", "Création de Valeur" if self._num(pi_raw, 0.0) >= 1.0 else "Inférieur à 1,0x"),
            ],
            [
                self._t("DSCR Mínimo / Médio (Rácio Cobertura Dívida)", "Min / Avg DSCR (Debt Service Coverage)", "DSCR Min / Moyen (Couverture Dette)"),
                f"{fin['dscr_min']:.2f}x / {fin['dscr_avg']:.2f}x" if fin["dscr_min"] is not None else "—",
                ">= 1.25x (BDA)",
                fin["debt_service_status"],
            ],
            [
                self._t("Net Debt / EBITDA (Alavancagem Ano 1)", "Net Debt / EBITDA (Year 1 Leverage)", "Dette Nette / EBITDA (Levier An 1)"),
                nd_ebitda,
                self._t("<= 4.0x (Referência BDA)", "<= 4.0x (BDA Benchmark)", "<= 4,0x (Référence BDA)"),
                self._t("Sustentável" if (fin["net_debt_ebitda"] or 0) <= 4.0 else "Elevada", "Sustainable" if (fin["net_debt_ebitda"] or 0) <= 4.0 else "High", "Soutenable" if (fin["net_debt_ebitda"] or 0) <= 4.0 else "Élevé"),
            ],
            [
                self._t("Net Debt / Capitais Próprios", "Net Debt / Equity", "Dette Nette / Capitaux Propres"),
                nd_eq,
                self._t("Estrutura Capital", "Capital Structure", "Structure du Capital"),
                f"Eq: {fin['equity_ratio']:.1f}% | Debt: {fin['debt_ratio']:.1f}%",
            ],
            [
                self._t("Impacto Socioeconómico & ESG (Secção F)", "Socio-Economic Impact & ESG (Section F)", "Impact Socio-Économique & ESG (Section F)"),
                f"{int(self._num(esg.get('jobs_created'), 12))} {self._t('empregos', 'jobs', 'emplois')} · Score {self._num(esg.get('esg_score_pct'), 0):.0f}%",
                "Art. 28 DP 117/20",
                f"{self._t('Mulheres', 'Women', 'Femmes')} {self._num(esg.get('women_pct'), 0):.0f}% · {self._t('Jovens', 'Youth', 'Jeunes')} {self._num(esg.get('youth_pct'), 0):.0f}%",
            ],
        ]
        self.add_table(
            [self._t("INDICADOR BDA", "BDA INDICATOR", "INDICATEUR BDA"), self._t("RESULTADO", "RESULT", "RÉSULTAT"), self._t("CRITÉRIO DE REFERÊNCIA", "BENCHMARK", "CRITÈRE DE RÉFÉRENCE"), self._t("PARECER", "ASSESSMENT", "AVIS")],
            ind_rows,
            col_widths=[5.5 * cm, 4.0 * cm, 3.7 * cm, 3.8 * cm],
            table_title=self._t("6.4 Quadro de Indicadores de Rentabilidade e Bancabilidade BDA", "6.4 BDA Profitability & Bankability Indicators", "6.4 Indicateurs de Rentabilité et Bancabilité BDA"),
        )

    def _build_guarantees_and_debt_schedule(self, fin: dict[str, Any]) -> None:
        self._heading(
            "GAR",
            self._t(
                "Garantias Propostas & Cronograma do Serviço da Dívida BDA",
                "Proposed Collateral Guarantees & BDA Debt Service Schedule",
                "Garanties Proposées & Échéancier du Service de la Dette BDA",
            ),
        )

        loan = fin["bda_amount"]
        sec_str = str(getattr(self.data.project, "sector", "") or "").lower()
        is_asset_light = any(k in sec_str for k in ("fintech", "tech", "soft", "consult", "educa", "commerce", "retail", "service"))
        prim_guarantee_lbl = (
            self._t("1. Consignação Contratual / Activos Tecnológicos & Imobiliário", "1. Revenue Assignment / Tech Assets & Premises", "1. Domiciliation Contractuelle / Actifs Technologiques & Locaux")
            if is_asset_light
            else self._t("1. Hipoteca de Imóveis / Instalações Produtivas do Projecto", "1. Real Estate / Production Facility Mortgage", "1. Hypothèque sur Biens Immobiliers / Installations du Projet")
        )
        gar_rows = [
            [
                prim_guarantee_lbl,
                self._money_safe(loan * 0.80),
                self._t("Avaliação Independente + Registo Predial exigido pré-desembolso", "Independent valuation required", "Évaluation indépendante + inscription foncière requises avant décaissement"),
            ],
            [
                self._t("2. Penhor de Equipamentos & Bens Móveis Financiados", "2. Pledge of Financed Equipment", "2. Nantissement des Équipements Financés"),
                self._money_safe(fin["capex_i"] * 0.50),
                self._t("Facturas Pró-Forma + Comprovativo propriedade sem ónus", "Pro-forma + clean title", "Factures pro-forma + titre de propriété libre de charges"),
            ],
            [
                self._t("3. Consignação de Receitas / Caução Bancária", "3. Revenue Assignment / Cash Collateral", "3. Domiciliation des Recettes / Dépôt de Garantie"),
                self._money_safe(loan * 0.25),
                self._t("IBAN da conta consignada livre de penhoras a terceiros", "Unencumbered project IBAN", "IBAN du compte séquestre libre de toute saisie"),
            ],
            [
                self._t("4. Garantia Soberana / FGC / Aval dos Sócios (conforme aplicável)", "4. State / FGC / Shareholder Guarantee", "4. Garantie Souveraine / FGC / Caution des Associés"),
                self._money_safe(loan * 0.20),
                self._t("Suporte contratual ou FGC quando aplicável ao sector", "Contractual support / FGC", "Support contractuel ou garantie FGC selon le secteur"),
            ],
        ]
        self.add_table(
            [self._t("CATEGORIA DE GARANTIA BDA (ABA GARANTIAS)", "BDA GUARANTEE CATEGORY", "CATÉGORIE DE GARANTIE BDA"), self._t(f"COBERTURA EST. ({self.currency})", "EST. COVERAGE", f"COUVERTURE EST. ({self.currency})"), self._t("EXIGÊNCIA DOCUMENTAL", "DOCUMENTATION REQUIREMENT", "EXIGENCE DOCUMENTAIRE")],
            gar_rows,
            col_widths=[6.0 * cm, 3.8 * cm, 7.2 * cm],
            table_title=self._t("Quadro Resumo de Garantias (Cobertura >= 125% do Financiamento)", "Guarantee Coverage Summary", "Synthèse de Couverture des Garanties (>= 125% du Crédit)"),
        )

        # Tabela Serviço da Dívida anual derivada do cash_flows
        cf = self.data.cash_flows or {}
        total_years = self._years_count()
        principals = self._slice_year_series(cf.get("debt_principal") or [], total_years)
        services = self._slice_year_series(cf.get("debt_service") or [], total_years)
        interests = self._slice_year_series(cf.get("interest") or [], total_years)
        balances = self._slice_year_series(cf.get("debt_balance") or [], total_years)
        dscrs = self._slice_year_series(cf.get("dscr_annual") or [], total_years)

        if loan > 0 and principals:
            sched_rows = []
            for i in range(min(len(principals), total_years)):
                pr = self._num(principals[i], 0.0)
                ir = self._num(interests[i], 0.0) if i < len(interests) else 0.0
                sv = self._num(services[i], pr + ir) if i < len(services) else (pr + ir)
                bl = self._num(balances[i], 0.0) if i < len(balances) else 0.0
                ds = self._opt_num(dscrs[i]) if i < len(dscrs) else None
                sched_rows.append(
                    [
                        self._t(f"Ano {i + 1}", f"Year {i + 1}", f"An {i + 1}"),
                        self._money_safe(pr),
                        self._money_safe(ir),
                        self._money_safe(sv),
                        self._money_safe(bl),
                        f"{ds:.2f}x" if ds is not None else "—",
                    ]
                )
            self.add_table(
                [
                    self._t("ANO", "YEAR", "ANNÉE"),
                    self._t("AMORTIZAÇÃO CAPITAL", "PRINCIPAL", "AMORTISSEMENT"),
                    self._t("JUROS", "INTEREST", "INTÉRÊTS"),
                    self._t("PRESTAÇÃO TOTAL", "TOTAL DEBT SERVICE", "ÉCHÉANCE TOTALE"),
                    self._t("SALDO DEVEDOR", "CLOSING BALANCE", "CAPITAL RESTANT DÛ"),
                    "DSCR",
                ],
                sched_rows,
                col_widths=[1.8 * cm, 3.2 * cm, 2.8 * cm, 3.4 * cm, 3.8 * cm, 2.0 * cm],
                table_title=self._t("Plano Financeiro: Mapa Anual de Serviço da Dívida BDA", "Annual BDA Debt Service Schedule", "Plan Financier : Échéancier Annuel de la Dette BDA"),
            )

        from app.domain.catalog.expansion_helper import build_expansion_report_context

        exp_ctx = build_expansion_report_context(
            cash_flows=self.data.cash_flows,
            indicators_summary=self.data.indicators_summary,
            assumptions=self.data.assumptions,
            exchange_rate=1.0,
            language=self.lang,
        )
        if exp_ctx:
            exp_rows = [
                [lbl, self._money_safe(val), note]
                for lbl, val, note in exp_ctx["summary_rows"]
            ]
            if exp_ctx.get("consolidated_min_dscr") is not None:
                exp_rows.append([
                    self._t("DSCR Consolidado Mínimo (Dívida Antiga + BDA)", "Consolidated Min. DSCR (Existing + BDA Debt)", "DSCR Consolidé Minimum (Dette Existante + BDA)"),
                    f"{exp_ctx['consolidated_min_dscr']:.2f}x",
                    self._t("Cobertura global dos encargos financeiros da empresa", "Consolidated corporate debt coverage", "Couverture globale des charges financières de l'entreprise"),
                ])
            self.add_table(
                [self._t("RUBRICA BROWNFIELD", "BROWNFIELD ITEM", "POSTE BROWNFIELD"), f"{self._t('MONTANTE', 'AMOUNT', 'MONTANT')} ({self.currency})", self._t("ENQUADRAMENTO BDA", "CREDIT REVIEW", "ANALYSE CRÉDIT BDA")],
                exp_rows,
                col_widths=[5.8 * cm, 4.2 * cm, 7.0 * cm],
                table_title=self._t("Avaliação Incremental de Expansão / Modernização (Brownfield)", "Brownfield Expansion & Incremental Viability", "Évaluation Incrémentale d'Expansion / Modernisation (Brownfield)"),
            )

    def _build_chapter_7_8_conclusion_and_checklist(self, fin: dict[str, Any]) -> None:
        self.elements.append(PageBreak())
        p = self.data.project
        rep_name = p.rep_full_name or p.owner_name or self._t("Promotor Responsável", "Project Sponsor", "Promoteur Responsable")
        rep_role = p.rep_role or self._t("Representante Legal", "Legal Representative", "Représentant Légal")

        self._heading("07", self._t("Conclusão Técnica & Termo de Responsabilidade", "Technical Conclusion & Sign-off", "Conclusion Technique & Attestation de Responsabilité"))
        s_ind = self.data.indicators_summary or {}
        npv_val_num = self._num(s_ind.get("vpl") if s_ind.get("vpl") is not None else s_ind.get("npv"), 0.0)
        npv_pos = npv_val_num > 0
        conclusion_txt = self._t(
            f"Com base nos elementos técnicos, mercadológicos e mapas financeiros auditados nesta plataforma, conclui-se que o projecto "
            f"<b>{p.name}</b> apresenta <b>{'viabilidade técnica e económico-financeira positiva' if npv_pos else 'necessidade de revisão de premissas operacionais'}</b>. "
            f"A participação de Recursos Próprios é de <b>{fin['equity_ratio']:.1f}%</b> ({'conforme mínimo regulamentar de 10% do BDA' if fin['equity_ok'] else 'abaixo do mínimo regulamentar de 10% do BDA'}) "
            f"e o estado do Serviço da Dívida regista <b>{fin['debt_service_status']}</b>. "
            f"As garantias propostas cobrem adequadamente o prazo de maturidade ({fin['loan_term_years']} anos) e o período de carência ({fin['grace_years']} anos), "
            f"recomendando-se a instrução do processo junto ao Comité de Crédito do Banco de Desenvolvimento de Angola (BDA).",
            f"Based on the audited EVTEF schedules, <b>{p.name}</b> shows {'positive technical and financial viability' if npv_pos else 'need for assumption tuning'}, "
            f"equity share of <b>{fin['equity_ratio']:.1f}%</b> and debt service status <b>{fin['debt_service_status']}</b>.",
            f"Sur la base des tableaux EVTEF audités, le projet <b>{p.name}</b> présente {'une viabilité technique et économico-financière positive' if npv_pos else 'un besoin de révision des hypothèses'}, "
            f"avec une part de fonds propres de <b>{fin['equity_ratio']:.1f}%</b> et un statut de service de la dette <b>{fin['debt_service_status']}</b>. "
            f"Il est recommandé de soumettre le dossier au Comité de Crédit de la Banque de Développement de l'Angola (BDA).",
        )
        self._body(conclusion_txt)

        # Bloco de Assinatura (Promotor + Responsável Técnico & Cédula)
        sig = self._sig_profile()
        sig_rows_txt = build_statement_signatory_rows(sig, lang=self.lang, statement_kind="termo")
        sign_rows = [
            [
                self._t("Pela Entidade Promotora", "For the Promoter", "Pour l'Entité Promotrice"),
                f"{rep_name} · {rep_role}",
                self._t("Data / Assinatura", "Date / Signature", "Date / Signature"),
                datetime.now().strftime("%d/%m/%Y") + "  ___________________",
            ],
            [
                self._t("Responsável Técnico", "Technical Lead", "Responsable Technique"),
                sig_rows_txt["tech_title"],
                sig_rows_txt["reg_line"],
                "___________________",
            ],
        ]
        self.add_table(
            [self._t("RESPONSÁVEL", "RESPONSIBLE", "RESPONSABLE"), self._t("NOME / CARGO", "NAME / ROLE", "NOM / FONCTION"), self._t("VALIDAÇÃO / CÉDULA", "VALIDATION / LICENSE", "VALIDATION / LICENCE"), self._t("ASSINATURA", "SIGNATURE", "SIGNATURE")],
            sign_rows,
            col_widths=[3.2 * cm, 4.6 * cm, 4.8 * cm, 4.4 * cm],
        )
        if sig_rows_txt.get("eng_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_rows_txt['eng_line'])}</b>", self.styles["BdaSmallNote"]))
        if sig_rows_txt.get("joint_seal_badge"):
            self.elements.append(Paragraph(f"<font color='#047857'><b>✓ {_xml_esc(sig_rows_txt['joint_seal_badge'])}</b></font>", self.styles["BdaSmallNote"]))
        if sig_rows_txt.get("hist_line"):
            self.elements.append(Paragraph(f"<b>{_xml_esc(sig_rows_txt['hist_line'])}</b>", self.styles["BdaSmallNote"]))
        self.elements.append(Paragraph(_xml_esc(sig_rows_txt["legal_note"]), self.styles["BdaSmallNote"]))

        # Capítulo 8: Checklist Oficial de Documentos BDA Modelo 501
        self._heading(
            "08",
            self._t(
                "Anexo: Checklist Oficial de Documentos BDA (MODELO 501)",
                "Annex: Official BDA Document Checklist (MODELO 501)",
                "Annexe : Liste de Contrôle Officielle des Documents BDA (MODÈLE 501)",
            ),
        )
        st_app = self._t("I. Candidatura & Análise", "I. Application & Appraisal", "I. Candidature & Instruction")
        st_pre = self._t("II. Pré-Desembolso (Pós-Aprov.)", "II. Pre-Disbursement", "II. Pré-Décaissement (Post-Approb.)")
        lbl_mand = self._t("Obrigatório", "Mandatory", "Obligatoire")
        lbl_incl = self._t("Incluído neste Dossiê", "Included", "Inclus dans ce Dossier")
        lbl_att = self._t("Anexar Cópia", "Attach", "Joindre Copie")
        lbl_orig = self._t("Anexar Original", "Attach", "Joindre Original")
        lbl_if = self._t("Quando Aplicável", "If Applicable", "Si Applicable")
        lbl_pre = self._t("Pré-Desembolso", "Pre-Disbursement", "Pré-Décaissement")
        checklist_rows = [
            [st_app, self._t("1. Carta de Solicitação de Crédito + Formulário BDA preenchido (Mín. 10% Recursos Próprios)", "1. Credit Request Letter + Completed BDA Application Form (Min. 10% Equity)", "1. Lettre de Demande de Crédit + Formulaire BDA complété (Min. 10% Fonds Propres)"), lbl_mand],
            [st_app, self._t("2. EVTEF completo (8 Capítulos) + Facturas Pró-Forma de bens NOVOS", "2. Full EVTEF Study (8 Chapters) + Pro-Forma Invoices for NEW Equipment", "2. Étude EVTEF complète (8 Chapitres) + Factures Pro-Forma d'équipements NEUFS"), lbl_incl],
            [st_app, self._t("3. Constituição, Estatutos (DR), Registo Comercial, NIF, Alvará e Cartão Estatístico", "3. Articles of Incorporation, Commercial Registry, Tax ID & Business License", "3. Statuts, Registre du Commerce, NIF, Licence d'Exploitation & Carte Statistique"), lbl_att],
            [st_app, self._t("4. BI, NIF e Registo Criminal dos Sócios/Gestores + CVs + Beneficiário Efectivo", "4. ID, Tax ID & Police Clearance of Directors/UBO + Executive CVs", "4. Pièce d'identité, NIF & Casier judiciaire des dirigeants/bénéficiaires + CV"), lbl_att],
            [st_app, self._t("5. Certidão de Situação Fiscal (AGT) e Segurança Social (INSS) + DFs Históricas / Balancete", "5. Tax Clearance (AGT) & Social Security (INSS) Certificates + Financial Statements", "5. Attestations Fiscale (AGT) & Sécurité Sociale (INSS) + États Financiers"), lbl_orig],
            [st_app, self._t("6. Declaração de Conformidade Ambiental (Art.º 28.º do Dec. Pres. 117/20)", "6. Environmental Compliance Statement (Presidential Decree 117/20 Art. 28)", "6. Déclaration de Conformité Environnementale (Décret Prés. 117/20 Art. 28)"), lbl_if],
            [st_app, self._t("7. Acta de Deliberação dos Sócios aprovando o recurso ao financiamento e garantias", "7. Shareholders Resolution Approving Debt Facility & Collateral", "7. Procès-verbal d'Assemblée approuvant le financement et les garanties"), lbl_mand],
            [st_pre, self._t("8. Alvará Sectorial Específico (IDF, Pescas, Minas, Indústria, Transportes)", "8. Sector-Specific Operating License (Industry, Mining, Fisheries, Transport)", "8. Agrément Sectoriel Spécifique (Industrie, Mines, Pêche, Transports)"), lbl_pre],
            [st_pre, self._t("9. Registo Definitivo de Hipoteca/Penhor + Avaliação Independente das Garantias", "9. Registered Mortgage/Pledge + Independent Collateral Valuation", "9. Inscription Définitive d'Hypothèque/Nantissement + Évaluation des Garanties"), lbl_pre],
            [st_pre, self._t("10. Comprovativo de Aporte dos Recursos Próprios (>= 10%) e Conta Consignada (IBAN)", "10. Proof of Equity Contribution (>= 10%) & Designated Bank Account (IBAN)", "10. Justificatif d'Apport en Fonds Propres (>= 10%) & Compte Séquestre (IBAN)"), lbl_pre],
        ]
        self.add_table(
            [self._t("FASE BDA (MODELO 501)", "BDA STAGE", "PHASE BDA (MODÈLE 501)"), self._t("DOCUMENTO EXIGIDO", "REQUIRED DOCUMENT", "DOCUMENT EXIGÉ"), self._t("ESTADO / ACÇÃO", "STATUS / ACTION", "STATUT / ACTION")],
            checklist_rows,
            col_widths=[4.0 * cm, 9.6 * cm, 3.4 * cm],
            table_title=self._t("Checklist de Admissibilidade e Desembolso — Modelo 501 BDA", "BDA Modelo 501 Admissibility Checklist", "Liste de Contrôle d'Admissibilité et Décaissement — Modèle 501 BDA"),
        )
        self.elements.append(Spacer(1, 0.25 * cm))
        self.elements.append(
            build_pareto_signatory_box(
                self._sig_profile(),
                lang=self.lang,
                statement_kind="termo",
                theme=self.theme,
                width=17.0 * cm,
            )
        )
