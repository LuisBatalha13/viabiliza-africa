"""Entidades de domínio do Módulo Independente de Inteligência de Importações (INE/AGT)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID


@dataclass
class IneImportCategory:
    code: str
    name_pt: str
    name_en: str
    mapped_sectors: list[str] = field(default_factory=list)
    primary_upstream_sectors: list[str] = field(default_factory=list)
    secondary_downstream_sectors: list[str] = field(default_factory=list)
    default_conversion_rate: Decimal = Decimal("0.80")
    is_applicable: bool = True
    sort_order: int = 100


@dataclass
class ImportStatistic:
    id: UUID
    category_code: str
    hs_code: str | None
    product_label: str | None
    period: str
    period_type: str
    period_date: date
    import_value_aoa: Decimal
    import_value_usd: Decimal | None
    exchange_rate_bna: Decimal | None
    structure_pct: Decimal
    yoy_growth: Decimal
    origin_country_top5: list[dict] = field(default_factory=list)
    continent_share: dict = field(default_factory=dict)
    source: str = "INE"
    source_document: str | None = None
    data_status: str = "definitive"
    created_by: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ImportAlertRule:
    id: UUID
    user_id: UUID
    rule_type: str
    category_code: str | None
    province: str | None
    threshold_value: Decimal
    notify_in_app: bool = True
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ImportAlert:
    id: UUID
    alert_type: str
    severity: str
    category_code: str | None
    province: str | None
    commodity_tag: str | None
    title: str
    summary: str
    recommendation: str | None
    metrics: dict = field(default_factory=dict)
    status: str = "active"
    dedup_key: str = ""
    triggered_by: UUID | None = None
    acknowledged_by: UUID | None = None
    acknowledged_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
