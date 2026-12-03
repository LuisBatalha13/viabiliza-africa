"""Entidade de domínio do módulo autónomo IPO & Corporate Valuation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class IpoMandate:
    """Mandato de preparação de IPO & Valuation Corporativo para Bolsas Africanas."""

    id: UUID
    owner_id: UUID
    company_name: str
    exchange_code: str = "BODIVA"
    listing_segment: str | None = None
    country: str = "AO"
    currency: str = "AOA"
    sector: str = "services"
    is_fintech: bool = False
    auditor_name: str | None = None
    legal_advisor: str | None = None
    lead_coordinator: str | None = None
    client_company_id: UUID | None = None
    project_id: UUID | None = None
    historical_financials: list[dict[str, Any]] = field(default_factory=list)
    valuation_inputs: dict[str, Any] = field(default_factory=dict)
    readiness_checklist: dict[str, str] = field(default_factory=dict)
    last_valuation_result: dict[str, Any] = field(default_factory=dict)
    status: str = "structuring"
    last_calculated_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
