"""Helpers partilhados para validação segura de query params e payloads nas rotas API."""

from __future__ import annotations

from datetime import datetime
import json
import math
from typing import Any
from uuid import UUID

from app.domain.exceptions.domain_exceptions import ValidationError


def parse_int_param(
    raw: Any,
    field: str,
    *,
    default: int | None = None,
    min_val: int | None = None,
    max_val: int | None = None,
) -> int | None:
    if raw is None or raw == "":
        return default
    try:
        val = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Parâmetro '{field}' deve ser um número inteiro válido.") from exc
    if min_val is not None:
        val = max(min_val, val)
    if max_val is not None:
        val = min(max_val, val)
    return val


def parse_float_param(
    raw: Any,
    field: str,
    *,
    default: float | None = None,
    min_val: float | None = None,
    max_val: float | None = None,
) -> float | None:
    if raw is None or raw == "":
        return default
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Parâmetro '{field}' deve ser numérico válido.") from exc
    if not math.isfinite(val):
        raise ValidationError(f"Parâmetro '{field}' deve ser finito.")
    if min_val is not None:
        val = max(min_val, val)
    if max_val is not None:
        val = min(max_val, val)
    return val


def parse_uuid_param(raw: Any, field: str) -> UUID | None:
    if raw is None or raw == "":
        return None
    try:
        return UUID(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Parâmetro '{field}' deve ser um UUID válido.") from exc


def parse_iso_datetime_param(raw: Any, field: str) -> datetime | None:
    if raw is None or raw == "":
        return None
    try:
        return datetime.fromisoformat(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Parâmetro '{field}' deve estar no formato ISO-8601.") from exc


def parse_json_obj_param(raw: Any, field: str) -> Any:
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Campo '{field}' contém JSON inválido.") from exc
    return raw
