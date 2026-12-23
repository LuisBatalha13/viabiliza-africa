"""Sanitizadores partilhados de segurança (PostgREST, CSV/Excel Formula Injection e headers HTTP)."""

from __future__ import annotations

import re

_POSTGREST_META_RE = re.compile(r'[,().%_*;\\"\'\r\n\0]+')
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_DANGEROUS_EXCEL_FORMULA_RE = re.compile(
    r"^\s*=\s*(?:cmd|powershell|wscript|cscript|mshta|regsvr32|rundll32|hyperlink|importxml|importhtml|importdata|importfeed|importrange|webservice|filterxml|call|register\.id|exec|shell|dde)\b|^\s*=\s*[a-zA-Z0-9_]+\|",
    re.IGNORECASE,
)
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_postgrest_term(raw: str | None, *, max_length: int = 120) -> str:
    """Remove metacaracteres PostgREST que permitem injecção de cláusulas em .or_()."""
    if not raw:
        return ""
    cleaned = _POSTGREST_META_RE.sub(" ", str(raw))
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_length]


def sanitize_spreadsheet_cell(value: object) -> object:
    """Previne CSV/Excel Formula Injection prefixando apóstrofo em fórmulas de texto."""
    if isinstance(value, str) and value and value[0] in _FORMULA_PREFIXES:
        return f"'{value}"
    return value


def sanitize_workbook_dangerous_formulas(wb: object) -> int:
    """Neutraliza apenas fórmulas perigosas (DDE/CMD/HYPERLINK/IMPORT*/WEBSERVICE) e prefixos '@'/'\\t'/'\\r'.

    Preserva integralmente fórmulas Excel legítimas (=SUM, =IF, =NPV, =IRR, =AVERAGE, ='Aba'!A1).
    """
    sanitized = 0
    worksheets = getattr(wb, "worksheets", []) or []
    for ws in worksheets:
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if not isinstance(val, str) or not val:
                    continue
                if val[0] in ("@", "\t", "\r") or _DANGEROUS_EXCEL_FORMULA_RE.match(val):
                    cell.value = f"'{val}"
                    sanitized += 1
    return sanitized


def sanitize_filename(raw: str | None, default: str = "download") -> str:
    """Remove quebras de linha, aspas e separadores de caminho em Content-Disposition."""
    base = (raw or "").replace("\\", "/").split("/")[-1]
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned[:150] or default


def read_upload_bounded(file_storage: object, max_bytes: int = 8 * 1024 * 1024) -> bytes:
    """Lê upload em streaming até max_bytes + 1 para impedir OOM por ficheiros gigantes (V-SEC-25)."""
    stream = getattr(file_storage, "stream", file_storage)
    data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(
            f"Ficheiro excede o limite máximo permitido ({max_bytes // (1024 * 1024)} MB)."
        )
    return data
