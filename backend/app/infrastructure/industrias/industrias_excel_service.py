"""Serviço Excel (.xlsx) para ingestão auditável do DST 001/2026 (Viabiliza+Indústrias).

- Gera template oficial de 4 folhas (``A_EMPRESAS``, ``B_DADOS_BRUTOS``,
  ``CALENDARIO_FERIADOS``, ``INE_IPI_OFICIAL``) usando ``openpyxl``.
- Faz *dry-run* seguro de uploads ``.xlsx`` (bloqueia ``.xlsm``/macros, limita a 10 MB,
  calcula ``SHA-256``, valida cabeçalhos, tipos, datas, pesos e detecta duplicados).
"""

from __future__ import annotations

import hashlib
import io
from datetime import date, datetime
from typing import Any

import openpyxl
from openpyxl.styles import Font, PatternFill

from app.domain.financial.industrias_index_engine import (
    IndustryCompany,
    RawObservation,
    VALID_SECTORS,
    VALID_STOPPAGE_REASONS,
    validate_sector_weights,
)

MAX_EXCEL_BYTES = 10 * 1024 * 1024  # 10 MB

SHEET_EMPRESAS = "A_EMPRESAS"
SHEET_BRUTOS = "B_DADOS_BRUTOS"
SHEET_FERIADOS = "CALENDARIO_FERIADOS"
SHEET_INE = "INE_IPI_OFICIAL"

EXPECTED_EMPRESAS_COLS = [
    "codigo_externo",
    "sector",
    "subsector_cae",
    "provincia",
    "peso_intra_sector",
    "data_entrada",
    "data_saida",
    "estado",
]

EXPECTED_BRUTOS_COLS = [
    "data_referencia",
    "codigo_externo",
    "producao_qtd",
    "unidade",
    "var_diaria_pct",
    "vendas_valor",
    "capacidade_pct",
    "paragem_sim_nao",
    "motivo_paragem",
    "tipo_registo",
]

EXPECTED_FERIADOS_COLS = ["data_feriado", "descricao", "pais"]
EXPECTED_INE_COLS = [
    "mes_referencia",
    "ipi_ine_primeira_pub",
    "ipi_ine_revisto",
    "data_publicacao_ine",
    "source_reference",
]


def _style_header_row(ws: Any) -> None:
    fill = PatternFill(start_color="0F2B46", end_color="0F2B46", fill_type="solid")
    font = Font(color="FFFFFF", bold=True, size=10)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font


def generate_dst001_template_xlsx() -> bytes:
    """Gera template oficial ``.xlsx`` DST 001/2026 (Base Janeiro 2027 = 100)."""
    wb = openpyxl.Workbook()

    ws_emp = wb.active
    ws_emp.title = SHEET_EMPRESAS
    ws_emp.append(EXPECTED_EMPRESAS_COLS)
    _style_header_row(ws_emp)
    # Linhas de exemplo claramente marcadas como SIMULAÇÃO (D5)
    ws_emp.append(["SIM-P01", "primario", "0610", "Luanda", 0.50, "2027-01-01", "", "activa"])
    ws_emp.append(["SIM-P02", "primario", "0111", "Huambo", 0.50, "2027-01-01", "", "activa"])
    ws_emp.append(["SIM-S01", "secundario", "1061", "Benguela", 0.50, "2027-01-01", "", "activa"])
    ws_emp.append(["SIM-S02", "secundario", "2394", "Luanda", 0.50, "2027-01-01", "", "activa"])
    ws_emp.append(["SIM-T01", "terciario", "4923", "Luanda", 0.50, "2027-01-01", "", "activa"])
    ws_emp.append(["SIM-T02", "terciario", "5210", "Huíla", 0.50, "2027-01-01", "", "activa"])

    ws_bru = wb.create_sheet(SHEET_BRUTOS)
    ws_bru.append(EXPECTED_BRUTOS_COLS)
    _style_header_row(ws_bru)
    ws_bru.append(["2027-01-04", "SIM-P01", 1000.0, "bbl", 0.0, 85000000, 82.0, "nao", "", "original"])
    ws_bru.append(["2027-01-05", "SIM-P01", 1020.0, "bbl", 2.0, 86700000, 83.5, "nao", "", "original"])

    ws_fer = wb.create_sheet(SHEET_FERIADOS)
    ws_fer.append(EXPECTED_FERIADOS_COLS)
    _style_header_row(ws_fer)
    ws_fer.append(["2027-01-01", "Ano Novo", "AO"])
    ws_fer.append(["2027-02-04", "Dia do Início da Luta Armada", "AO"])
    ws_fer.append(["2027-11-11", "Dia da Independência Nacional", "AO"])

    ws_ine = wb.create_sheet(SHEET_INE)
    ws_ine.append(EXPECTED_INE_COLS)
    _style_header_row(ws_ine)
    ws_ine.append(["2027-01-01", "", "", "", "INE Angola — Boletim Mensal IPI (aguarda publicação)"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _parse_date(val: Any) -> date | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()
    if not s:
        return None
    return date.fromisoformat(s[:10])


def _parse_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(" ", "").replace(",", ".")
    if not s:
        return None
    return float(s)


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    return s in ("1", "true", "sim", "s", "yes", "y")


def parse_and_validate_excel_bytes(file_bytes: bytes, file_name: str = "upload.xlsx") -> dict[str, Any]:
    """Lê e valida um ficheiro ``.xlsx`` DST 001/2026 em memória (dry-run seguro)."""
    lower_name = (file_name or "").lower()
    if not lower_name.endswith(".xlsx"):
        return {
            "ok": False,
            "errors": [{"sheet": "FILE", "row": 0, "message": "Apenas ficheiros .xlsx (sem macros .xlsm) são aceites."}],
        }
    if not file_bytes or len(file_bytes) > MAX_EXCEL_BYTES:
        return {
            "ok": False,
            "errors": [{"sheet": "FILE", "row": 0, "message": f"Ficheiro vazio ou excede o limite de {MAX_EXCEL_BYTES // (1024 * 1024)} MB."}],
        }

    sha256_hash = hashlib.sha256(file_bytes).hexdigest()
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)

    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    companies: list[IndustryCompany] = []
    observations: list[RawObservation] = []
    holidays: list[dict[str, str]] = []
    ine_rows: list[dict[str, Any]] = []

    if SHEET_EMPRESAS not in wb.sheetnames or SHEET_BRUTOS not in wb.sheetnames:
        wb.close()
        return {
            "ok": False,
            "sha256_hash": sha256_hash,
            "errors": [{"sheet": "FILE", "row": 0, "message": f"Folhas obrigatórias em falta: {SHEET_EMPRESAS}, {SHEET_BRUTOS}."}],
        }

    # 1. A_EMPRESAS
    ws_emp = wb[SHEET_EMPRESAS]
    emp_rows = list(ws_emp.iter_rows(values_only=True))
    if not emp_rows:
        errors.append({"sheet": SHEET_EMPRESAS, "row": 1, "message": "Folha vazia."})
    else:
        hdr = [str(h or "").strip() for h in emp_rows[0]]
        missing_cols = [c for c in EXPECTED_EMPRESAS_COLS if c not in hdr]
        if missing_cols:
            errors.append({"sheet": SHEET_EMPRESAS, "row": 1, "message": f"Colunas em falta: {', '.join(missing_cols)}"})
        else:
            idx = {c: hdr.index(c) for c in EXPECTED_EMPRESAS_COLS}
            seen_codes: set[str] = set()
            for r_num, row in enumerate(emp_rows[1:], start=2):
                if not row or all(v is None or str(v).strip() == "" for v in row):
                    continue
                try:
                    code = str(row[idx["codigo_externo"]] or "").strip()
                    sector = str(row[idx["sector"]] or "").strip().lower()
                    peso = _parse_float(row[idx["peso_intra_sector"]])
                    dt_in = _parse_date(row[idx["data_entrada"]])
                    dt_out = _parse_date(row[idx["data_saida"]])
                    estado = str(row[idx["estado"]] or "activa").strip().lower()
                    if not code:
                        raise ValueError("codigo_externo obrigatório")
                    if code in seen_codes:
                        raise ValueError(f"codigo_externo duplicado: {code}")
                    if sector not in VALID_SECTORS:
                        raise ValueError(f"sector inválido '{sector}' (use primario/secundario/terciario)")
                    if peso is None or peso <= 0 or peso > 1:
                        raise ValueError("peso_intra_sector deve estar em (0, 1]")
                    if dt_in is None:
                        raise ValueError("data_entrada inválida")
                    if estado not in ("activa", "reserva", "substituida"):
                        raise ValueError(f"estado inválido: {estado}")
                    seen_codes.add(code)
                    companies.append(
                        IndustryCompany(
                            codigo_externo=code,
                            sector=sector,
                            subsector_cae=str(row[idx["subsector_cae"]] or "0000").strip(),
                            provincia=str(row[idx["provincia"]] or "Luanda").strip(),
                            peso_intra_sector=peso,
                            data_entrada=dt_in,
                            data_saida=dt_out,
                            estado=estado,
                        )
                    )
                except Exception as exc:
                    errors.append({"sheet": SHEET_EMPRESAS, "row": r_num, "message": str(exc)})

    known_codes = {c.codigo_externo for c in companies}

    # 2. B_DADOS_BRUTOS
    ws_bru = wb[SHEET_BRUTOS]
    bru_rows = list(ws_bru.iter_rows(values_only=True))
    seen_keys: set[tuple[str, str, str]] = set()
    if bru_rows:
        hdr = [str(h or "").strip() for h in bru_rows[0]]
        missing_cols = [c for c in EXPECTED_BRUTOS_COLS if c not in hdr]
        if missing_cols:
            errors.append({"sheet": SHEET_BRUTOS, "row": 1, "message": f"Colunas em falta: {', '.join(missing_cols)}"})
        else:
            idx = {c: hdr.index(c) for c in EXPECTED_BRUTOS_COLS}
            for r_num, row in enumerate(bru_rows[1:], start=2):
                if not row or all(v is None or str(v).strip() == "" for v in row):
                    continue
                try:
                    dt_ref = _parse_date(row[idx["data_referencia"]])
                    code = str(row[idx["codigo_externo"]] or "").strip()
                    tipo = str(row[idx["tipo_registo"]] or "original").strip().lower()
                    if dt_ref is None:
                        raise ValueError("data_referencia inválida")
                    if code not in known_codes:
                        raise ValueError(f"codigo_externo '{code}' não existe em {SHEET_EMPRESAS}")
                    if tipo not in ("original", "correccao"):
                        raise ValueError(f"tipo_registo inválido: {tipo}")
                    dup_key = (dt_ref.isoformat(), code, tipo)
                    if dup_key in seen_keys and tipo == "original":
                        warnings.append({"sheet": SHEET_BRUTOS, "row": r_num, "message": f"Duplicado 'original' para {code} em {dt_ref.isoformat()} — use 'correccao'."})
                    seen_keys.add(dup_key)

                    motivo = str(row[idx["motivo_paragem"]] or "").strip().lower() or None
                    if motivo is not None and motivo not in VALID_STOPPAGE_REASONS:
                        raise ValueError(f"motivo_paragem inválido: {motivo}")

                    prod = _parse_float(row[idx["producao_qtd"]])
                    if prod is not None and prod < 0:
                        raise ValueError("producao_qtd não pode ser negativa")
                    cap = _parse_float(row[idx["capacidade_pct"]])
                    if cap is not None and (cap < 0 or cap > 150):
                        raise ValueError("capacidade_pct fora de [0, 150]")

                    observations.append(
                        RawObservation(
                            data_referencia=dt_ref,
                            codigo_externo=code,
                            producao_qtd=prod,
                            unidade=str(row[idx["unidade"]] or "unit").strip(),
                            var_diaria_pct=_parse_float(row[idx["var_diaria_pct"]]),
                            vendas_valor=_parse_float(row[idx["vendas_valor"]]),
                            capacidade_pct=cap,
                            paragem_sim_nao=_parse_bool(row[idx["paragem_sim_nao"]]),
                            motivo_paragem=motivo,
                            tipo_registo=tipo,
                        )
                    )
                except Exception as exc:
                    errors.append({"sheet": SHEET_BRUTOS, "row": r_num, "message": str(exc)})

    # 3. Folhas opcionais: CALENDARIO_FERIADOS & INE_IPI_OFICIAL
    if SHEET_FERIADOS in wb.sheetnames:
        fer_rows = list(wb[SHEET_FERIADOS].iter_rows(values_only=True))
        for row in fer_rows[1:]:
            if row and row[0]:
                dt = _parse_date(row[0])
                if dt:
                    holidays.append({"data_feriado": dt.isoformat(), "descricao": str(row[1] or ""), "pais": str(row[2] or "AO")})

    if SHEET_INE in wb.sheetnames:
        ine_sheet_rows = list(wb[SHEET_INE].iter_rows(values_only=True))
        for row in ine_sheet_rows[1:]:
            if row and row[0]:
                dt = _parse_date(row[0])
                if dt:
                    ine_rows.append(
                        {
                            "mes_referencia": dt.isoformat(),
                            "ipi_ine_primeira_pub": _parse_float(row[1]) if len(row) > 1 else None,
                            "ipi_ine_revisto": _parse_float(row[2]) if len(row) > 2 else None,
                            "data_publicacao_ine": _parse_date(row[3]).isoformat() if len(row) > 3 and _parse_date(row[3]) else None,
                            "source_reference": str(row[4] or "") if len(row) > 4 else "",
                        }
                    )

    wb.close()

    weights_check = validate_sector_weights(companies)
    if not weights_check["valid"]:
        for msg in weights_check["issues"]:
            warnings.append({"sheet": SHEET_EMPRESAS, "row": 0, "message": msg})

    return {
        "ok": len(errors) == 0,
        "file_name": file_name,
        "sha256_hash": sha256_hash,
        "companies_count": len(companies),
        "observations_count": len(observations),
        "holidays_count": len(holidays),
        "ine_rows_count": len(ine_rows),
        "weights_check": weights_check,
        "errors": errors,
        "warnings": warnings,
        "companies": companies,
        "observations": observations,
        "holidays": holidays,
        "ine_rows": ine_rows,
    }
