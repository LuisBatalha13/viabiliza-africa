"""Interface do repositório para o Módulo de Inteligência de Importações."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.domain.entities.import_intelligence import (
    ImportAlert,
    ImportAlertRule,
    ImportStatistic,
    IneImportCategory,
)


class IImportRepository(ABC):
    @abstractmethod
    def list_categories(self) -> list[IneImportCategory]:
        ...

    @abstractmethod
    def list_statistics(
        self,
        *,
        category_code: str | None = None,
        period: str | None = None,
        source: str | None = None,
        limit: int = 240,
    ) -> list[ImportStatistic]:
        ...

    @abstractmethod
    def upsert_statistic(
        self,
        *,
        category_code: str,
        hs_code: str | None,
        product_label: str | None,
        period: str,
        period_type: str,
        period_date: date,
        import_value_aoa: Decimal,
        import_value_usd: Decimal | None,
        exchange_rate_bna: Decimal | None,
        structure_pct: Decimal,
        yoy_growth: Decimal,
        origin_country_top5: list[dict],
        continent_share: dict,
        source: str,
        source_document: str | None,
        data_status: str,
        created_by: UUID | None,
    ) -> ImportStatistic:
        ...

    @abstractmethod
    def bulk_upsert_statistics(self, rows: list[dict], *, created_by: UUID | None) -> int:
        ...

    @abstractmethod
    def list_alerts(
        self,
        *,
        status: str | None = None,
        alert_type: str | None = None,
        limit: int = 100,
    ) -> list[ImportAlert]:
        ...

    @abstractmethod
    def upsert_alert(
        self,
        *,
        alert_type: str,
        severity: str,
        category_code: str | None,
        province: str | None,
        commodity_tag: str | None,
        title: str,
        summary: str,
        recommendation: str | None,
        metrics: dict,
        dedup_key: str,
        triggered_by: UUID | None,
    ) -> tuple[ImportAlert, bool]:
        """Devolve (alerta, created_or_reopened)."""
        ...

    @abstractmethod
    def update_alert_status(
        self,
        alert_id: UUID,
        *,
        status: str,
        actor_id: UUID,
    ) -> ImportAlert:
        ...

    @abstractmethod
    def list_alert_rules(
        self,
        *,
        user_id: UUID | None = None,
        active_only: bool = True,
    ) -> list[ImportAlertRule]:
        ...

    @abstractmethod
    def create_alert_rule(
        self,
        *,
        user_id: UUID,
        rule_type: str,
        category_code: str | None,
        province: str | None,
        threshold_value: Decimal,
        notify_in_app: bool = True,
    ) -> ImportAlertRule:
        ...

    @abstractmethod
    def toggle_alert_rule(self, rule_id: UUID, *, user_id: UUID, is_active: bool) -> ImportAlertRule:
        ...

    @abstractmethod
    def delete_alert_rule(self, rule_id: UUID, *, user_id: UUID) -> None:
        ...
