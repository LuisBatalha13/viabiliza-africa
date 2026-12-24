"""Implementação Supabase do repositório do Módulo de Inteligência de Importações."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from supabase import Client

from app.domain.entities.import_intelligence import (
    ImportAlert,
    ImportAlertRule,
    ImportStatistic,
    IneImportCategory,
)
from app.domain.exceptions.domain_exceptions import EntityNotFoundError
from app.domain.repositories.import_repository import IImportRepository
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row


def _dt(val: str | None) -> datetime | None:
    if not val:
        return None
    return datetime.fromisoformat(str(val).replace("Z", "+00:00"))


def _date(val: str | date) -> date:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    return date.fromisoformat(str(val)[:10])


def _map_category(row: dict) -> IneImportCategory:
    return IneImportCategory(
        code=row["code"],
        name_pt=row["name_pt"],
        name_en=row["name_en"],
        mapped_sectors=list(row.get("mapped_sectors") or []),
        primary_upstream_sectors=list(row.get("primary_upstream_sectors") or []),
        secondary_downstream_sectors=list(row.get("secondary_downstream_sectors") or []),
        default_conversion_rate=Decimal(str(row.get("default_conversion_rate", "0.80"))),
        is_applicable=bool(row.get("is_applicable", True)),
        sort_order=int(row.get("sort_order", 100)),
    )


def _map_stat(row: dict) -> ImportStatistic:
    return ImportStatistic(
        id=UUID(row["id"]),
        category_code=row["category_code"],
        hs_code=row.get("hs_code"),
        product_label=row.get("product_label"),
        period=row["period"],
        period_type=row.get("period_type", "monthly"),
        period_date=_date(row["period_date"]),
        import_value_aoa=Decimal(str(row.get("import_value_aoa", 0))),
        import_value_usd=(
            Decimal(str(row["import_value_usd"]))
            if row.get("import_value_usd") is not None
            else None
        ),
        exchange_rate_bna=(
            Decimal(str(row["exchange_rate_bna"]))
            if row.get("exchange_rate_bna") is not None
            else None
        ),
        structure_pct=Decimal(str(row.get("structure_pct", 0))),
        yoy_growth=Decimal(str(row.get("yoy_growth", 0))),
        origin_country_top5=list(row.get("origin_country_top5") or []),
        continent_share=dict(row.get("continent_share") or {}),
        source=row.get("source", "INE"),
        source_document=row.get("source_document"),
        data_status=row.get("data_status", "definitive"),
        created_by=UUID(row["created_by"]) if row.get("created_by") else None,
        created_at=_dt(row.get("created_at")),
        updated_at=_dt(row.get("updated_at")),
    )


def _map_rule(row: dict) -> ImportAlertRule:
    return ImportAlertRule(
        id=UUID(row["id"]),
        user_id=UUID(row["user_id"]),
        rule_type=row["rule_type"],
        category_code=row.get("category_code"),
        province=row.get("province"),
        threshold_value=Decimal(str(row.get("threshold_value", 70))),
        notify_in_app=bool(row.get("notify_in_app", True)),
        is_active=bool(row.get("is_active", True)),
        created_at=_dt(row.get("created_at")),
        updated_at=_dt(row.get("updated_at")),
    )


def _map_alert(row: dict) -> ImportAlert:
    return ImportAlert(
        id=UUID(row["id"]),
        alert_type=row["alert_type"],
        severity=row.get("severity", "high"),
        category_code=row.get("category_code"),
        province=row.get("province"),
        commodity_tag=row.get("commodity_tag"),
        title=row["title"],
        summary=row["summary"],
        recommendation=row.get("recommendation"),
        metrics=dict(row.get("metrics") or {}),
        status=row.get("status", "active"),
        dedup_key=row["dedup_key"],
        triggered_by=UUID(row["triggered_by"]) if row.get("triggered_by") else None,
        acknowledged_by=UUID(row["acknowledged_by"]) if row.get("acknowledged_by") else None,
        acknowledged_at=_dt(row.get("acknowledged_at")),
        created_at=_dt(row.get("created_at")),
        updated_at=_dt(row.get("updated_at")),
    )


class SupabaseImportRepository(IImportRepository):
    CATS_TABLE = "ine_import_categories"
    STATS_TABLE = "import_statistics"
    RULES_TABLE = "import_alert_rules"
    ALERTS_TABLE = "import_alerts"
    _CATS_COLS = "code,created_at,default_conversion_rate,is_applicable,mapped_sectors,name_en,name_pt,primary_upstream_sectors,secondary_downstream_sectors,sort_order"
    _STATS_COLS = "category_code,continent_share,created_at,created_by,data_status,exchange_rate_bna,hs_code,id,import_value_aoa,import_value_usd,origin_country_top5,period,period_date,period_type,product_label,source,source_document,structure_pct,updated_at,yoy_growth"
    _ALERTS_COLS = "acknowledged_at,acknowledged_by,alert_type,category_code,commodity_tag,created_at,dedup_key,id,metrics,province,recommendation,severity,status,summary,title,triggered_by,updated_at"
    _RULES_COLS = "category_code,created_at,id,is_active,notify_in_app,province,rule_type,threshold_value,updated_at,user_id"

    def __init__(self, client: Client) -> None:
        self._client = client

    def list_categories(self) -> list[IneImportCategory]:
        res = (
            self._client.table(self.CATS_TABLE)
            .select(self._CATS_COLS)
            .order("sort_order")
            .execute()
        )
        return [_map_category(r) for r in get_rows(res)]

    def list_statistics(
        self,
        *,
        category_code: str | None = None,
        period: str | None = None,
        source: str | None = None,
        limit: int = 240,
    ) -> list[ImportStatistic]:
        query = (
            self._client.table(self.STATS_TABLE)
            .select(self._STATS_COLS)
            .order("period_date", desc=True)
            .limit(limit)
        )
        if category_code:
            query = query.eq("category_code", category_code)
        if period:
            query = query.eq("period", period)
        if source:
            query = query.eq("source", source)
        return [_map_stat(r) for r in get_rows(query.execute())]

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
        clean_hs = hs_code.strip() if hs_code and hs_code.strip() else None
        payload = {
            "category_code": category_code,
            "hs_code": clean_hs,
            "product_label": product_label,
            "period": period.strip(),
            "period_type": period_type,
            "period_date": period_date.isoformat(),
            "import_value_aoa": str(import_value_aoa),
            "import_value_usd": str(import_value_usd) if import_value_usd is not None else None,
            "exchange_rate_bna": str(exchange_rate_bna) if exchange_rate_bna is not None else None,
            "structure_pct": str(structure_pct),
            "yoy_growth": str(yoy_growth),
            "origin_country_top5": origin_country_top5 or [],
            "continent_share": continent_share or {},
            "source": source,
            "source_document": source_document,
            "data_status": data_status,
            "created_by": str(created_by) if created_by else None,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        # Verificar existência considerando hs_code anulável
        q = (
            self._client.table(self.STATS_TABLE)
            .select("id")
            .eq("category_code", category_code)
            .eq("period", period.strip())
            .eq("source", source)
        )
        q = q.eq("hs_code", clean_hs) if clean_hs else q.is_("hs_code", "null")
        existing = get_single_row(q.limit(1).execute())
        if existing:
            res = (
                self._client.table(self.STATS_TABLE)
                .update(payload)
                .eq("id", existing["id"])
                .execute()
            )
            row = get_single_row(res)
        else:
            res = self._client.table(self.STATS_TABLE).insert(payload).execute()
            row = get_single_row(res)
        if not row:
            raise RuntimeError("Falha ao gravar estatística de importação")
        return _map_stat(row)

    def bulk_upsert_statistics(self, rows: list[dict], *, created_by: UUID | None) -> int:
        count = 0
        for item in rows:
            self.upsert_statistic(
                category_code=item["category_code"],
                hs_code=item.get("hs_code"),
                product_label=item.get("product_label"),
                period=item["period"],
                period_type=item.get("period_type", "monthly"),
                period_date=item["period_date"],
                import_value_aoa=Decimal(str(item["import_value_aoa"])),
                import_value_usd=(
                    Decimal(str(item["import_value_usd"]))
                    if item.get("import_value_usd") is not None
                    else None
                ),
                exchange_rate_bna=(
                    Decimal(str(item["exchange_rate_bna"]))
                    if item.get("exchange_rate_bna") is not None
                    else None
                ),
                structure_pct=Decimal(str(item.get("structure_pct", 0))),
                yoy_growth=Decimal(str(item.get("yoy_growth", 0))),
                origin_country_top5=item.get("origin_country_top5") or [],
                continent_share=item.get("continent_share") or {},
                source=item.get("source", "INE"),
                source_document=item.get("source_document"),
                data_status=item.get("data_status", "definitive"),
                created_by=created_by,
            )
            count += 1
        return count

    def list_alerts(
        self,
        *,
        status: str | None = None,
        alert_type: str | None = None,
        limit: int = 100,
    ) -> list[ImportAlert]:
        query = (
            self._client.table(self.ALERTS_TABLE)
            .select(self._ALERTS_COLS)
            .order("created_at", desc=True)
            .limit(limit)
        )
        if status:
            query = query.eq("status", status)
        if alert_type:
            query = query.eq("alert_type", alert_type)
        return [_map_alert(r) for r in get_rows(query.execute())]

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
        existing = get_single_row(
            self._client.table(self.ALERTS_TABLE)
            .select(self._ALERTS_COLS)
            .eq("dedup_key", dedup_key)
            .limit(1)
            .execute()
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "alert_type": alert_type,
            "severity": severity,
            "category_code": category_code,
            "province": province,
            "commodity_tag": commodity_tag,
            "title": title,
            "summary": summary,
            "recommendation": recommendation,
            "metrics": metrics or {},
            "dedup_key": dedup_key,
            "updated_at": now_iso,
        }
        if existing:
            res = (
                self._client.table(self.ALERTS_TABLE)
                .update(payload)
                .eq("id", existing["id"])
                .execute()
            )
            row = get_single_row(res) or existing
            return _map_alert(row), False

        payload["status"] = "active"
        payload["triggered_by"] = str(triggered_by) if triggered_by else None
        res = self._client.table(self.ALERTS_TABLE).insert(payload).execute()
        row = get_single_row(res)
        if not row:
            raise RuntimeError("Falha ao criar alerta de importação")
        return _map_alert(row), True

    def update_alert_status(
        self,
        alert_id: UUID,
        *,
        status: str,
        actor_id: UUID,
    ) -> ImportAlert:
        now_iso = datetime.now(timezone.utc).isoformat()
        payload: dict = {"status": status, "updated_at": now_iso}
        if status in {"acknowledged", "resolved"}:
            payload["acknowledged_by"] = str(actor_id)
            payload["acknowledged_at"] = now_iso
        res = (
            self._client.table(self.ALERTS_TABLE)
            .update(payload)
            .eq("id", str(alert_id))
            .execute()
        )
        row = get_single_row(res)
        if not row:
            raise EntityNotFoundError("Alerta de importação", str(alert_id))
        return _map_alert(row)

    def list_alert_rules(
        self,
        *,
        user_id: UUID | None = None,
        active_only: bool = True,
    ) -> list[ImportAlertRule]:
        query = (
            self._client.table(self.RULES_TABLE)
            .select(self._RULES_COLS)
            .order("created_at", desc=True)
        )
        if user_id:
            query = query.eq("user_id", str(user_id))
        if active_only:
            query = query.eq("is_active", True)
        return [_map_rule(r) for r in get_rows(query.execute())]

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
        payload = {
            "user_id": str(user_id),
            "rule_type": rule_type,
            "category_code": category_code or None,
            "province": province or None,
            "threshold_value": str(threshold_value),
            "notify_in_app": notify_in_app,
            "is_active": True,
        }
        res = self._client.table(self.RULES_TABLE).insert(payload).execute()
        row = get_single_row(res)
        if not row:
            raise RuntimeError("Falha ao criar regra de alerta")
        return _map_rule(row)

    def toggle_alert_rule(
        self, rule_id: UUID, *, user_id: UUID, is_active: bool
    ) -> ImportAlertRule:
        res = (
            self._client.table(self.RULES_TABLE)
            .update({"is_active": is_active, "updated_at": datetime.now(timezone.utc).isoformat()})
            .eq("id", str(rule_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        row = get_single_row(res)
        if not row:
            raise EntityNotFoundError("Regra de alerta", str(rule_id))
        return _map_rule(row)

    def delete_alert_rule(self, rule_id: UUID, *, user_id: UUID) -> None:
        res = (
            self._client.table(self.RULES_TABLE)
            .delete()
            .eq("id", str(rule_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        if not get_rows(res):
            raise EntityNotFoundError("Regra de alerta", str(rule_id))
