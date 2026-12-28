"""Motor de Políticas Institucionais, Ofícios PDF Timbrados & Emails Automatizados (Viabiliza+Africa)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PLATFORM_INSTITUTIONAL_POLICIES: tuple[dict[str, str], ...] = (
    {
        "id": "vdi_independence",
        "code": "POL-01",
        "title_pt": "Política de Independência Técnica (VDI)",
        "summary_pt": (
            "Não fazemos os números justificar decisões; fazemos as evidências orientar decisões. "
            "Todos os estudos passam por motor determinístico, validação de pressupostos e parecer independente "
            "(GO / CONDITIONAL GO / REDESIGN / DEFER / NO-GO)."
        ),
    },
    {
        "id": "investor_360_transparency",
        "code": "POL-02",
        "title_pt": "Política de Protecção ao Investidor & Acesso Automático InvestControl 360",
        "summary_pt": (
            "Todo o investidor institucional ou individual (nacional ou internacional) que financie um projecto "
            "através do Viabiliza+ Investor recebe acesso automático ao Terminal InvestControl 360 (EVM, covenants, "
            "co-aprovação de Change Orders e Click-to-Source Audit Trail)."
        ),
    },
    {
        "id": "national_talent_80_95",
        "code": "POL-03",
        "title_pt": "Política de Conteúdo Local & Talento Nacional (80%–95%) + Ponte Prática",
        "summary_pt": (
            "Nenhum projecto financiado via Viabiliza+ Investor fica sem recursos humanos qualificados. "
            "Compromisso de 80% a 95% de quadros nacionais formados em universidades/centros técnicos locais "
            "ou estrangeiros, com experiência prática prévia via protocolos com Ordens Profissionais (OEAng, OEA, OCPCA) "
            "e Universidades, sob consentimento explícito Opt-In e DPA (Lei 22/11 e 30 países africanos)."
        ),
    },
    {
        "id": "industrial_leasing_bridge",
        "code": "POL-04",
        "title_pt": "Política de Industrialização SADC & Ponte de Leasing Tripartido (China → África)",
        "summary_pt": (
            "Articulação entre fabricantes industriais (OEMs verificados com inspecção SGS/BV e kit de peças 24 meses), "
            "bancos/DFIs parceiros em regime de Leasing Tripartido, cálculo aduaneiro determinístico (VCI) e "
            "transferência de conhecimento técnico para engenheiros nacionais."
        ),
    },
)

OUTREACH_TEMPLATES: dict[str, dict[str, Any]] = {
    "bank_dfi": {
        "id": "bank_dfi",
        "label_pt": "Bancos Comerciais, Fomento & DFIs",
        "subject_pt": "Proposta de Parceria Institucional — Viabiliza+Africa · Estudos Bancáveis, VDI & InvestControl 360",
        "opening_pt": (
            "Apresentamos à Vossa Direcção Executiva e Direcção de Crédito a infraestrutura tecnológica "
            "Viabiliza+Africa para padronização de estudos de viabilidade bancáveis, parecer independente (VDI), "
            "auditoria Click-to-Source até aos documentos originais e controlo automático pós-desembolso via InvestControl 360."
        ),
        "pillars_pt": [
            "Piloto institucional gratuito de 60 dias com 10 dossiers reais da carteira de crédito.",
            "Acesso automático ao Terminal InvestControl 360 assim que o financiamento é aprovado (EVM, covenants e Change Orders).",
            "Mitigação do risco operacional: projectos financiados dotados com 80%–95% de engenheiros e gestores nacionais com prática verificada (OEAng, OEA, OCPCA e Universidades).",
            "Integração futura com linhas de Leasing Industrial Tripartido (equipamentos verificados + cálculo aduaneiro VCI).",
        ],
        "cta_pt": "Solicitamos o agendamento de uma demonstração executiva de 15 minutos em tempo real com a Vossa Direcção de Crédito e Risco.",
    },
    "investor_deal_room": {
        "id": "investor_deal_room",
        "label_pt": "Investidores Institucionais, Fundos & Diáspora",
        "subject_pt": "Convite Institucional — Banco de Projectos Viabiliza+ Investor & Monitorização InvestControl 360",
        "opening_pt": (
            "Convidamos a Vossa Instituição a integrar o Banco de Projectos curado do Viabiliza+ Investor, "
            "com acesso exclusivo a projectos africanos pré-auditados pelo motor VDI (GO / CONDITIONAL GO), "
            "Cloud Data Room sob NDA e acesso automático ao Terminal InvestControl 360 após decisão de investimento."
        ),
        "pillars_pt": [
            "Originação auditável: cada número do Balanço e Fluxo de Caixa é rastreável por clique até facturas pro-forma e orçamentos na nuvem.",
            "Acesso imediato ao InvestControl 360 (CPI, SPI, covenants e alertas de desvio) para investidores institucionais e individuais, nacionais e internacionais.",
            "Equipa de execução garantida: política de 80%–95% de talento nacional qualificado e com experiência prática prévia.",
            "Cobertura multi-país SADC (30 países africanos) com conformidade integral de protecção de dados.",
        ],
        "cta_pt": "Disponibilizamos credenciais de acesso qualificado ao Deal Room e uma sessão privada de apresentação da carteira actual.",
    },
    "professional_order_talent": {
        "id": "professional_order_talent",
        "label_pt": "Ordens Profissionais (OEAng, OEA, OCPCA)",
        "subject_pt": "Protocolo Institucional — Certificação Conjunta, Ponte Prática & Alocação em Projectos Financiados",
        "opening_pt": (
            "Propomos o estabelecimento de um Protocolo de Cooperação Estratégica com a Vossa Ordem para "
            "garantir que todos os projectos financiados via Viabiliza+ Investor contem com profissionais "
            "certificados, experientes e com selo de rigor técnico-económico."
        ),
        "pillars_pt": [
            "Programa Ponte Prática: estágios e residências técnicas supervisionadas por membros seniores antes da alocação em novas unidades industriais e empresariais.",
            "Bolsa de Talento Certificado (modelo 100% legal Opt-In com DPA — Lei 22/11): membros interessados autorizam o contacto directo para projectos financiados (meta 80%–95% quadros nacionais).",
            "Certificação Conjunta e partilha transparente de receitas de formação (80% Viabiliza+ / 10% Ordem / 10% Fundo de Formação).",
            "Participação no Conselho Técnico de Revisão e validação independente de estudos bancáveis.",
        ],
        "cta_pt": "Propomos uma reunião institucional para apresentação do Memorando de Entendimento (MoU) e do Acordo de Protecção de Dados (DPA).",
    },
    "university_technical_talent": {
        "id": "university_technical_talent",
        "label_pt": "Universidades, Institutos Médios & Centros Técnicos",
        "subject_pt": "Parceria Académica & Empregabilidade — Viabiliza Pontes (Meta 80%–95% Talento Nacional)",
        "opening_pt": (
            "Apresentamos o programa Viabiliza Pontes & Academia Viabiliza, desenhado para ligar directamente "
            "os estudantes finalistas e recém-formados da Vossa Instituição aos projectos reais financiados "
            "em Angola e na SADC através da plataforma Viabiliza+Africa."
        ),
        "pillars_pt": [
            "Compromisso de empregabilidade: todos os projectos no Viabiliza+ Investor adoptam meta de 80%–95% de quadros nacionais qualificados.",
            "Ponte Prática obrigatória em articulação com Ordens Profissionais e empresas parceiras para consolidar experiência prática antes da alocação definitiva.",
            "Licenças académicas piloto (90 dias), formação de docentes e casos reais africanos de viabilidade económica e Project Finance.",
            "Adesão voluntária (Opt-In) dos diplomados com conformidade rigorosa à Lei 22/11 de Protecção de Dados.",
        ],
        "cta_pt": "Gostaríamos de agendar uma reunião com a Reitoria / Direcção Pedagógica para formalizar o Piloto Académico de 90 dias.",
    },
    "government_impact": {
        "id": "government_impact",
        "label_pt": "Governos, Ministérios & Agências (AIPEX / MEP)",
        "subject_pt": "Colaboração Institucional — Observatório de Impacto Económico, Emprego Nacional & Projectos Bancáveis",
        "opening_pt": (
            "Colocamos à disposição da Vossa Instituição a plataforma Viabiliza+Africa para estruturar "
            "projectos de investimento privado bancáveis e gerar estatísticas agregadas de impacto económico, "
            "empregos gerados e conteúdo local (com rigorosa anonimização k >= 5 e conformidade com a Lei 22/11)."
        ),
        "pillars_pt": [
            "Relatórios Oficiais de Impacto Governamental (PDF/Excel): empregos directos/indirectos, CAPEX e receitas fiscais por província e sector.",
            "Política de Conteúdo Local (80%–95% quadros nacionais) monitorizada durante a execução via InvestControl 360.",
            "Observatório de Preços e Inteligência Aduaneira (VCI) para previsibilidade de custos de importação industrial.",
            "Canal estruturado de captação de investidores nacionais e internacionais alinhado à Lei 10/18.",
        ],
        "cta_pt": "Solicitamos audiência institucional para demonstração do Painel de Impacto Governamental e do Banco de Projectos.",
    },
    "china_oem_industrial_leasing": {
        "id": "china_oem_industrial_leasing",
        "label_pt": "Indústrias OEM (China) & Câmaras Bilaterais — Ponte de Leasing",
        "subject_pt": "Strategic Industrial Bridge — China OEM Equipment Supply, VCI Landed Cost & Tripartite Leasing for Angola & SADC",
        "opening_pt": (
            "Apresentamos a iniciativa Viabiliza Industrial Bridge, destinada a conectar fabricantes industriais "
            "verificados (OEMs) dos 4 sectores produtivos (Agroindústria, Transformação, Energia/Logística e Tecnologia) "
            "a projectos bancáveis financiados em Angola e na região SADC, numa perspectiva de Leasing Industrial Tripartido."
        ),
        "pillars_pt": [
            "Integração de catálogos OEM no Connect & Cost DB com simulação determinística de custos aduaneiros e portuários (VCI).",
            "Estruturação de Leasing Tripartido (OEM + Banco/DFI/Sinosure + Viabiliza VDI & InvestControl 360), reduzindo risco de crédito.",
            "Padrão de qualidade obrigatório: inspecção pré-embarque (SGS/Bureau Veritas), kit de peças sobressalentes 24 meses e garantia técnica.",
            "Transferência de conhecimento: formação técnica de engenheiros locais (rede OEAng & Universidades) para operação e manutenção contínua.",
        ],
        "cta_pt": "Convidamos a Vossa Câmara/Indústria para uma reunião técnica de alinhamento do catálogo OEM e Memorando de Entendimento (MoU).",
    },
}


def resolve_template_for_partner(partner_type: str | None, acronym: str | None = None, explicit_template: str | None = None) -> dict[str, Any]:
    if explicit_template and explicit_template in OUTREACH_TEMPLATES:
        return OUTREACH_TEMPLATES[explicit_template]
    acr = (acronym or "").strip().upper()
    if any(tok in acr for tok in ("CHINA", "CCPIT", "OEM", "FOCAC")):
        return OUTREACH_TEMPLATES["china_oem_industrial_leasing"]
    if any(tok in acr for tok in ("FSDEA", "FADA", "FACRA", "INVEST")):
        return OUTREACH_TEMPLATES["investor_deal_room"]
    pt = (partner_type or "").strip().lower()
    mapping = {
        "bank": "bank_dfi",
        "dfi": "bank_dfi",
        "professional_order": "professional_order_talent",
        "university": "university_technical_talent",
        "government": "government_impact",
        "enterprise": "china_oem_industrial_leasing",
        "association": "investor_deal_room",
    }
    return OUTREACH_TEMPLATES[mapping.get(pt, "bank_dfi")]


def generate_oficio_ref_code(acronym: str) -> str:
    now = datetime.now(timezone.utc)
    digest = hashlib.sha256(f"{acronym}:{now.isoformat()}".encode("utf-8")).hexdigest()[:6].upper()
    clean_acr = "".join(ch for ch in (acronym or "INST").upper() if ch.isalnum())[:10] or "INST"
    return f"OF-VAF-{now.strftime('%Y%m')}-{clean_acr}-{digest}"


def build_oficio_pdf_bytes(
    *,
    institution_name: str,
    acronym: str,
    contact_name: str | None = None,
    country: str = "AO",
    template: dict[str, Any],
    custom_note: str | None = None,
    ref_code: str | None = None,
) -> tuple[bytes, str]:
    """Gera Ofício Institucional PDF timbrado (ReportLab) com código de referência auditável."""
    ref = ref_code or generate_oficio_ref_code(acronym)
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"Ofício Institucional {ref} - {institution_name}",
        author="Viabiliza+Africa",
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0B1F3A")
    emerald = colors.HexColor("#0F766E")
    slate = colors.HexColor("#475569")

    s_brand = ParagraphStyle("Brand", parent=styles["Heading1"], fontSize=15, textColor=navy, spaceAfter=2)
    s_sub = ParagraphStyle("Sub", parent=styles["Normal"], fontSize=8.5, textColor=emerald, spaceAfter=8)
    s_meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9, textColor=slate, leading=13)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=11, textColor=navy, spaceBefore=10, spaceAfter=4)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#1E293B"), leading=14, spaceAfter=6)
    s_bullet = ParagraphStyle("Bullet", parent=s_body, leftIndent=12, spaceAfter=4)
    s_pol = ParagraphStyle("Pol", parent=styles["Normal"], fontSize=8, textColor=slate, leading=11)

    date_str = datetime.now(timezone.utc).strftime("%d/%m/%Y")
    story: list[Any] = [
        Paragraph("VIABILIZA+AFRICA · DIRECÇÃO DE RELAÇÕES INSTITUCIONAIS", s_brand),
        Paragraph("Infraestrutura Africana de Decisão de Investimento, Inteligência Económica & Controlo 360°", s_sub),
        HRFlowable(width="100%", thickness=1.5, color=emerald, spaceAfter=10),
        Table(
            [
                [
                    Paragraph(f"<b>Ref.ª Oficial:</b> {ref}<br/><b>Data:</b> {date_str} · Luanda / SADC ({country})", s_meta),
                    Paragraph(f"<b>Destinatário:</b> {institution_name} ({acronym})<br/><b>À Atenção de:</b> {contact_name or 'Direcção Executiva'}", s_meta),
                ]
            ],
            colWidths=[8.2 * cm, 8.8 * cm],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            ),
        ),
        Spacer(1, 10),
        Paragraph(f"<b>Assunto:</b> {template['subject_pt']}", s_h2),
        Paragraph("Excelentíssimos Senhores,", s_body),
        Paragraph(template["opening_pt"], s_body),
        Paragraph("<b>Pilares Concretos da Cooperação Proposta:</b>", s_h2),
    ]
    for p in template["pillars_pt"]:
        story.append(Paragraph(f"• {p}", s_bullet))

    if custom_note and custom_note.strip():
        story.append(Spacer(1, 4))
        story.append(Paragraph(f"<b>Nota Específica da Reunião / Agenda:</b> {custom_note.strip()}", s_body))

    story.append(Spacer(1, 6))
    story.append(Paragraph(template["cta_pt"], s_body))
    story.append(Spacer(1, 8))
    story.append(Paragraph("<b>Carta de Compromissos Institucionais da Plataforma Viabiliza+Africa:</b>", s_h2))
    for pol in PLATFORM_INSTITUTIONAL_POLICIES:
        story.append(Paragraph(f"<b>[{pol['code']}] {pol['title_pt']}:</b> {pol['summary_pt']}", s_pol))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 14))
    story.append(Paragraph("Com os nossos melhores cumprimentos institucionais,", s_body))
    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>Direcção Executiva & Relações Institucionais · Viabiliza+Africa</b>", s_body))
    story.append(Paragraph("www.viabiliza-africa.com/institucional · contacto@viabiliza-africa.com", s_meta))

    doc.build(story)
    return buf.getvalue(), ref


def build_outreach_email_content(
    *,
    institution_name: str,
    acronym: str,
    contact_name: str | None,
    template: dict[str, Any],
    ref_code: str,
    custom_note: str | None = None,
) -> tuple[str, str, str]:
    """Devolve (subject, body_text, body_html) personalizados para envio SMTP com anexo PDF."""
    subject = f"[{ref_code}] {template['subject_pt']}"
    greeting = f"Exmo(a). {contact_name}," if contact_name else f"Exma. Direcção — {institution_name} ({acronym}),"
    bullets_txt = "\n".join(f"- {p}" for p in template["pillars_pt"])
    note_txt = f"\nNota adicional: {custom_note.strip()}\n" if (custom_note and custom_note.strip()) else ""
    body_text = (
        f"{greeting}\n\n"
        f"{template['opening_pt']}\n\n"
        f"Pilares da proposta (Ofício oficial {ref_code} em anexo):\n{bullets_txt}\n"
        f"{note_txt}\n"
        f"{template['cta_pt']}\n\n"
        f"Dossier Institucional: https://www.viabiliza-africa.com/institucional\n"
        f"Viabiliza+Africa — Não fazemos os números justificar decisões. Fazemos as evidências orientar decisões.\n"
    )
    bullets_html = "".join(f"<li style='margin-bottom:6px;'>{p}</li>" for p in template["pillars_pt"])
    note_html = (
        f"<p style='background:#f8fafc;border-left:3px solid #0f766e;padding:8px 12px;'><strong>Nota adicional:</strong> {custom_note.strip()}</p>"
        if (custom_note and custom_note.strip())
        else ""
    )
    body_html = f"""
    <div style="font-family:Arial,sans-serif;color:#0f172a;max-width:640px;line-height:1.55;">
      <div style="border-bottom:2px solid #0f766e;padding-bottom:8px;margin-bottom:16px;">
        <strong style="color:#0b1f3a;font-size:16px;">VIABILIZA+AFRICA</strong>
        <span style="color:#0f766e;font-size:12px;display:block;">Ofício Institucional {ref_code}</span>
      </div>
      <p>{greeting}</p>
      <p>{template['opening_pt']}</p>
      <p><strong>Pilares da cooperação proposta (Ofício PDF timbrado em anexo):</strong></p>
      <ul>{bullets_html}</ul>
      {note_html}
      <p>{template['cta_pt']}</p>
      <p style="margin-top:18px;">
        <a href="https://www.viabiliza-africa.com/institucional" style="background:#0f766e;color:#ffffff;padding:10px 16px;text-decoration:none;border-radius:6px;font-weight:bold;">
          Consultar Dossier Institucional
        </a>
      </p>
      <p style="font-size:12px;color:#64748b;margin-top:20px;">
        Viabiliza+Africa · Política de Independência VDI · Meta 80%–95% Talento Nacional · Conformidade 30 Países Africanos
      </p>
    </div>
    """.strip()
    return subject, body_text, body_html


def dispatch_due_scheduled_outreach(container: Any, *, limit: int = 25) -> dict[str, Any]:
    """Processa emails institucionais agendados (scheduled_for <= now) e follow-ups automáticos."""
    from datetime import timedelta

    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return {"skipped": True, "reason": "supabase_unavailable"}

    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.isoformat()
    sent_count = 0
    failed_count = 0
    followup_count = 0

    # 1. Envios agendados vencidos (status='scheduled' e scheduled_for <= now)
    try:
        due_rows = (
            sb.table("partnership_outreach_logs")
            .select("*")
            .eq("status", "scheduled")
            .lte("scheduled_for", now_iso)
            .order("scheduled_for", desc=False)
            .limit(limit)
            .execute()
        ).data or []
    except Exception as exc:
        if "scheduled_for" in str(exc) or "partnership_outreach_logs" in str(exc):
            return {"migration_required": True, "sent": 0, "failed": 0, "followups": 0}
        raise

    for row in due_rows:
        recipient = str(row.get("recipient_email") or "").strip()
        if not recipient or "@" not in recipient:
            sb.table("partnership_outreach_logs").update({"status": "failed"}).eq("id", row["id"]).execute()
            failed_count += 1
            continue

        tpl = resolve_template_for_partner(
            None,
            row.get("institution_acronym"),
            explicit_template=row.get("template_id"),
        )
        meta = row.get("metadata") or {}
        ref_code = str(row.get("document_ref_code") or generate_oficio_ref_code(str(row.get("institution_acronym") or "INST")))
        pdf_bytes, _ = build_oficio_pdf_bytes(
            institution_name=str(row.get("institution_name") or "Instituição Parceira"),
            acronym=str(row.get("institution_acronym") or "INST"),
            contact_name=meta.get("contact_name"),
            country=str(meta.get("country") or "AO"),
            template=tpl,
            custom_note=row.get("custom_note"),
            ref_code=ref_code,
        )
        subject, body_text, body_html = build_outreach_email_content(
            institution_name=str(row.get("institution_name") or "Instituição Parceira"),
            acronym=str(row.get("institution_acronym") or "INST"),
            contact_name=meta.get("contact_name"),
            template=tpl,
            ref_code=ref_code,
            custom_note=row.get("custom_note"),
        )
        filename = f"{ref_code}.pdf"
        try:
            container.email_service.send_report_email(
                recipient,
                subject=subject,
                body_html=body_html,
                body_text=body_text,
                pdf_bytes=pdf_bytes,
                filename=filename,
            )
            sb.table("partnership_outreach_logs").update(
                {"status": "sent", "sent_at": now_iso, "subject": subject}
            ).eq("id", row["id"]).execute()
            sent_count += 1
            pid = row.get("partnership_id")
            if pid:
                try:
                    from uuid import UUID

                    container.partnerships_repository.update_partnership(UUID(str(pid)), {"status": "proposal_sent"})
                except Exception:
                    pass
        except Exception as exc:
            sb.table("partnership_outreach_logs").update(
                {"status": "failed", "metadata": {**meta, "error": str(exc)[:300]}}
            ).eq("id", row["id"]).execute()
            failed_count += 1

    # 2. Follow-ups automáticos (enviados há >= auto_followup_days sem resposta/avanço de estado)
    try:
        sent_rows = (
            sb.table("partnership_outreach_logs")
            .select("*")
            .eq("status", "sent")
            .is_("followup_sent_at", "null")
            .not_.is_("auto_followup_days", "null")
            .limit(limit)
            .execute()
        ).data or []
        partners_list = container.partnerships_repository.list_partnerships(limit=300).get("items") or []
        partner_status_map = {str(p.get("id")): str(p.get("status") or "") for p in partners_list}

        for row in sent_rows:
            sent_at_raw = row.get("sent_at") or row.get("created_at")
            days = int(row.get("auto_followup_days") or 0)
            if not sent_at_raw or days < 1:
                continue
            try:
                sent_dt = datetime.fromisoformat(str(sent_at_raw).replace("Z", "+00:00"))
            except ValueError:
                continue
            if now_utc < sent_dt + timedelta(days=days):
                continue
            # Só envia follow-up se a parceria ainda estiver em proposal_sent (não avançou para negociação/piloto/activo)
            pid = str(row.get("partnership_id") or "")
            if pid and partner_status_map.get(pid) not in ("", "prospect", "contacted", "proposal_sent"):
                sb.table("partnership_outreach_logs").update({"followup_sent_at": now_iso}).eq("id", row["id"]).execute()
                continue

            recipient = str(row.get("recipient_email") or "").strip()
            if not recipient or "@" not in recipient:
                continue
            tpl = resolve_template_for_partner(None, row.get("institution_acronym"), explicit_template=row.get("template_id"))
            meta = row.get("metadata") or {}
            ref_code = str(row.get("document_ref_code") or "OF-VAF")
            pdf_bytes, _ = build_oficio_pdf_bytes(
                institution_name=str(row.get("institution_name") or "Instituição Parceira"),
                acronym=str(row.get("institution_acronym") or "INST"),
                contact_name=meta.get("contact_name"),
                country=str(meta.get("country") or "AO"),
                template=tpl,
                custom_note=f"Seguimento institucional (Follow-up) ao Ofício {ref_code}.",
                ref_code=ref_code,
            )
            subject = f"Seguimento [{ref_code}] — {tpl['subject_pt']}"
            body_text = (
                f"Exma. Direcção — {row.get('institution_name')},\n\n"
                f"Retomamos respeitosamente o contacto referente ao nosso Ofício {ref_code} (novamente em anexo), "
                f"colocando-nos à disposição para agendar uma breve demonstração executiva de 15 minutos.\n\n"
                f"Viabiliza+Africa · https://www.viabiliza-africa.com/institucional"
            )
            body_html = f"<p>Exma. Direcção — <strong>{row.get('institution_name')}</strong>,</p><p>Retomamos respeitosamente o contacto referente ao nosso Ofício <strong>{ref_code}</strong> (novamente em anexo), colocando-nos à disposição para agendar uma demonstração executiva de 15 minutos.</p><p>Viabiliza+Africa · <a href='https://www.viabiliza-africa.com/institucional'>Dossier Institucional</a></p>"
            try:
                container.email_service.send_report_email(
                    recipient,
                    subject=subject,
                    body_html=body_html,
                    body_text=body_text,
                    pdf_bytes=pdf_bytes,
                    filename=f"{ref_code}.pdf",
                )
                sb.table("partnership_outreach_logs").update({"followup_sent_at": now_iso}).eq("id", row["id"]).execute()
                followup_count += 1
            except Exception:
                pass
    except Exception:
        pass

    return {
        "checked_at": now_iso,
        "due_found": len(due_rows),
        "sent": sent_count,
        "failed": failed_count,
        "followups_sent": followup_count,
    }
