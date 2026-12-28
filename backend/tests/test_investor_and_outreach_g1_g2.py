"""Testes unitários dos Sprints G1 & G2:
- Viabiliza+ Investor (Banco de Projectos, SQL 085 RLS, UserRole.INVESTOR)
- Ponte automática Financiador/Investidor -> InvestControl 360
- Gantt 2027-2028 expandido (Talento 80-95%, Investor, Ponte Industrial China->SADC)
- Motor de Ofícios PDF Timbrados & Emails Institucionais Automatizados
"""

from pathlib import Path
import unittest

from app.domain.catalog.admin_command_catalog import (
    ANGOLA_2027_AGENDA_EVENTS,
    PRIORITY_ANGOLA_INSTITUTIONS,
)
from app.domain.enums.user_role import UserRole
from app.domain.services.partnership_outreach_service import (
    OUTREACH_TEMPLATES,
    PLATFORM_INSTITUTIONAL_POLICIES,
    build_oficio_pdf_bytes,
    build_outreach_email_content,
    resolve_template_for_partner,
)


class TestInvestorAndOutreachG1G2(unittest.TestCase):
    def test_investor_role_and_sql_085_strict_rls(self):
        self.assertIn("investor", UserRole.values())
        self.assertEqual(UserRole.INVESTOR.value, "investor")

        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "085_investor_deal_room_and_outreach.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for tbl in (
            "public.investor_profiles",
            "public.project_deal_room_listings",
            "public.deal_room_interests",
            "public.partnership_outreach_logs",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {tbl}", sql)
            self.assertIn(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY", sql)
            self.assertIn(f"REVOKE ALL ON TABLE {tbl} FROM anon, authenticated", sql)

    def test_expanded_gantt_institutions_and_4_policies(self):
        self.assertEqual(len(PLATFORM_INSTITUTIONAL_POLICIES), 4)
        acronyms = {p["acronym"] for p in PRIORITY_ANGOLA_INSTITUTIONS}
        for req in ("OCPCA", "OEA", "OEAng", "INEFOP", "CINFOTEC", "FSDEA", "FADA", "FACRA", "CAC-CHINA"):
            self.assertIn(req, acronyms)
        self.assertGreaterEqual(len(ANGOLA_2027_AGENDA_EVENTS), 16)
        titles = " ".join(e["title"] for e in ANGOLA_2027_AGENDA_EVENTS)
        self.assertIn("80–95%", titles)
        self.assertIn("Viabiliza+ Investor", titles)
        self.assertIn("Leasing Industrial Tripartido", titles)

    def test_oficio_pdf_and_outreach_email_generation_all_templates(self):
        self.assertEqual(len(OUTREACH_TEMPLATES), 6)
        tpl_order = resolve_template_for_partner("professional_order", "OEAng")
        self.assertEqual(tpl_order["id"], "professional_order_talent")

        tpl_china = resolve_template_for_partner("enterprise", "CAC-CHINA")
        self.assertEqual(tpl_china["id"], "china_oem_industrial_leasing")

        pdf_bytes, ref_code = build_oficio_pdf_bytes(
            institution_name="Ordem dos Engenheiros de Angola (OEAng)",
            acronym="OEAng",
            contact_name="Bastonário OEAng",
            country="AO",
            template=tpl_order,
            custom_note="Reunião proposta para a 2.ª semana de Abril 2027.",
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 2000)
        self.assertTrue(ref_code.startswith("OF-VAF-"))

        subj, txt, html = build_outreach_email_content(
            institution_name="Ordem dos Engenheiros de Angola (OEAng)",
            acronym="OEAng",
            contact_name="Bastonário OEAng",
            template=tpl_order,
            ref_code=ref_code,
        )
        self.assertIn(ref_code, subj)
        self.assertIn("80%–95%", txt)
        self.assertIn("https://www.viabiliza-africa.com/institucional", html)

    def test_sql_087_scheduled_outreach_and_cron_runner_registered(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "087_scheduled_partner_outreach.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        self.assertIn("scheduled_for", sql)
        self.assertIn("auto_followup_days", sql)
        self.assertIn("'scheduled'", sql)
        self.assertIn("'cancelled'", sql)

        from app.presentation.api.v1.cron_routes import _CRON_JOB_RUNNERS

        self.assertIn("outreach", _CRON_JOB_RUNNERS)


if __name__ == "__main__":
    unittest.main()
