"""Serviço de Exportação de Modelo e Importação Excel (.xlsx) para Agenda & Gantt Institucional."""

from __future__ import annotations

from datetime import date, datetime
import io
import re
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from app.domain.catalog.admin_command_catalog import (
    AGENDA_CONFIRMATION_STATUSES,
    PARTNER_PRIORITY_TIERS,
    VALID_DEPARTMENT_IDS,
)
from app.domain.exceptions.domain_exceptions import ValidationError

_STATUS_ALIASES: dict[str, str] = {
    "confirmado": "confirmed",
    "confirmed": "confirmed",
    "sim": "confirmed",
    "desconfirmado": "unconfirmed",
    "unconfirmed": "unconfirmed",
    "reagendar": "unconfirmed",
    "pendente": "awaiting_confirmation",
    "aguardando": "awaiting_confirmation",
    "awaiting_confirmation": "awaiting_confirmation",
    "planeado": "planned",
    "planificado": "planned",
    "planned": "planned",
    "concluido": "completed",
    "completed": "completed",
    "realizado": "completed",
    "cancelado": "cancelled",
    "cancelled": "cancelled",
}

_PRIORITY_ALIASES: dict[str, str] = {
    "muito alta": "very_high",
    "very_high": "very_high",
    "critica": "very_high",
    "alta": "high",
    "high": "high",
    "media-alta": "medium_high",
    "medium_high": "medium_high",
    "media": "medium",
    "medium": "medium",
}


def _parse_date_cell(val: Any) -> str | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()
    raw = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            continue
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", raw)
    return m.group(1) if m else None


def build_agenda_template_xlsx(country: str = "AO") -> bytes:
    """Gera ficheiro Excel (.xlsx) modelo pronto para carregar calendários institucionais."""
    cc = (country or "AO").strip().upper() or "AO"
    wb = Workbook()
    ws = wb.active
    ws.title = "Agenda_Institucional"

    headers = [
        "Pais",
        "Sigla",
        "Instituicao",
        "Titulo_Encontro",
        "Objectivo",
        "Data_Inicio",
        "Data_Fim",
        "Hora_Reuniao",
        "Local_ou_Link",
        "Direccao",
        "Prioridade",
        "Estado_Confirmacao",
        "Dias_Alerta",
    ]
    ws.append(headers)

    hdr_fill = PatternFill("solid", fgColor="0B2265")
    hdr_font = Font(color="FFFFFF", bold=True, size=10)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[cell.column_letter].width = 22 if col_idx not in (1, 2, 13) else 12

    samples = [
        [
            cc,
            "OCPCA",
            "OCPCA – Ordem dos Contabilistas e Peritos Contabilistas de Angola",
            "Reunião 1 · Proposta Certificação CCI",
            "Assinar protocolo de formação em Project Finance e auditoria bancável",
            "2027-01-11",
            "2027-01-15",
            "2027-01-12T10:00",
            "Edifício Goya, Maculusso, Luanda",
            "partnerships",
            "very_high",
            "awaiting_confirmation",
            5,
        ],
        [
            cc,
            "OEA",
            "Ordem dos Economistas de Angola (OEA)",
            "Reunião 2 · Centro Nacional de Projetos Bancáveis",
            "Lançar Observatório Económico & Certificação EAC",
            "2027-01-18",
            "2027-01-22",
            "2027-01-19T14:30",
            "Sede OEA, Luanda",
            "partnerships",
            "very_high",
            "confirmed",
            5,
        ],
    ]
    for row in samples:
        ws.append(row)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def parse_agenda_xlsx(file_bytes: bytes, *, default_country: str = "AO") -> list[dict[str, Any]]:
    """Lê e valida linhas de calendário institucional carregadas via Excel (.xlsx)."""
    if not file_bytes:
        raise ValidationError("Ficheiro Excel vazio.")
    try:
        wb = load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    except Exception as exc:
        raise ValidationError(f"Não foi possível abrir o ficheiro Excel (.xlsx): {exc}") from exc

    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    try:
        raw_headers = next(rows_iter)
    except StopIteration as exc:
        raise ValidationError("A folha Excel não contém cabeçalhos nem linhas.") from exc

    col_map: dict[str, int] = {}
    for idx, h in enumerate(raw_headers):
        key = re.sub(r"[^a-z0-9]+", "_", str(h or "").strip().lower()).strip("_")
        if key:
            col_map[key] = idx

    def _get(row: tuple[Any, ...], *aliases: str) -> Any:
        for a in aliases:
            if a in col_map and col_map[a] < len(row):
                return row[col_map[a]]
        return None

    events: list[dict[str, Any]] = []
    def_cc = (default_country or "AO").strip().upper() or "AO"
    for row_num, row in enumerate(rows_iter, start=2):
        if not row or all(v is None or str(v).strip() == "" for v in row):
            continue
        inst = _get(row, "instituicao", "institution", "institution_name") or (row[2] if len(row) > 2 else None)
        title = _get(row, "titulo_encontro", "titulo", "title", "objectivo") or (row[3] if len(row) > 3 else None)
        start_raw = _get(row, "data_inicio", "start_date", "inicio") or (row[5] if len(row) > 5 else None)
        start_iso = _parse_date_cell(start_raw)
        if not inst or not title or not start_iso:
            raise ValidationError(
                f"Linha {row_num} inválida: preencha Instituição, Título do Encontro e Data Início (AAAA-MM-DD)."
            )
        end_iso = _parse_date_cell(_get(row, "data_fim", "end_date", "fim") or (row[6] if len(row) > 6 else None)) or start_iso
        if end_iso < start_iso:
            end_iso = start_iso

        cc_raw = _get(row, "pais", "country") or (row[0] if len(row) > 0 else None)
        cc = str(cc_raw or def_cc).strip().upper()[:10] or def_cc
        acronym = _get(row, "sigla", "acronym", "institution_acronym") or (row[1] if len(row) > 1 else None)
        obj = _get(row, "objectivo", "objective", "notas") or (row[4] if len(row) > 4 else None)
        dt_raw = _get(row, "hora_reuniao", "meeting_datetime", "data_hora") or (row[7] if len(row) > 7 else None)
        loc = _get(row, "local_ou_link", "location_or_link", "local") or (row[8] if len(row) > 8 else None)
        dept_raw = str(_get(row, "direccao", "department") or (row[9] if len(row) > 9 else "partnerships")).strip().lower()
        dept = dept_raw if dept_raw in VALID_DEPARTMENT_IDS else "partnerships"

        prio_raw = str(_get(row, "prioridade", "priority", "priority_tier") or (row[10] if len(row) > 10 else "high")).strip().lower()
        prio = _PRIORITY_ALIASES.get(prio_raw, prio_raw if prio_raw in PARTNER_PRIORITY_TIERS else "high")

        st_raw = str(_get(row, "estado_confirmacao", "confirmation_status", "estado") or (row[11] if len(row) > 11 else "planned")).strip().lower()
        cstatus = _STATUS_ALIASES.get(st_raw, st_raw if st_raw in AGENDA_CONFIRMATION_STATUSES else "planned")

        alert_raw = _get(row, "dias_alerta", "alert_days_before") or (row[12] if len(row) > 12 else 3)
        try:
            alert_days = max(0, min(int(alert_raw), 30))
        except (TypeError, ValueError):
            alert_days = 3

        dt_str: str | None = None
        if isinstance(dt_raw, datetime):
            dt_str = dt_raw.isoformat()
        elif dt_raw:
            dt_str = str(dt_raw).strip()

        events.append(
            {
                "country": cc,
                "institution_acronym": str(acronym).strip().upper()[:40] if acronym else None,
                "institution_name": str(inst).strip()[:220],
                "title": str(title).strip()[:220],
                "objective": str(obj).strip()[:2000] if obj else None,
                "start_date": start_iso,
                "end_date": end_iso,
                "meeting_datetime": dt_str,
                "location_or_link": str(loc).strip()[:300] if loc else None,
                "department": dept,
                "priority_tier": prio,
                "confirmation_status": cstatus,
                "alert_days_before": alert_days,
                "is_opening_priority": prio == "very_high",
            }
        )

    if not events:
        raise ValidationError("Nenhuma linha válida encontrada no ficheiro Excel.")
    return events
