"""Sanitizadores partilhados de segurança (PostgREST, CSV/Excel Formula Injection e headers HTTP)."""

from __future__ import annotations

import re

_POSTGREST_META_RE = re.compile(r'[,().%_*;\\"\'\r\n\0]+')
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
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


def sanitize_filename(raw: str | None, default: str = "download") -> str:
    """Remove quebras de linha, aspas e separadores de caminho em Content-Disposition."""
    base = (raw or "").replace("\\", "/").split("/")[-1]
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned[:150] or default
