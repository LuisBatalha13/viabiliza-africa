"""Casos de uso do Módulo Independente de Inteligência de Importações (INE/AGT)."""

from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal
import io
import json
from typing import Any
from uuid import UUID

from app.application.services.notification_service import NotificationService
from app.domain.catalog.import_taxonomy import classify_project_import_alignment
from app.domain.entities.import_intelligence import ImportAlert, ImportAlertRule, ImportStatistic
from app.domain.entities.project import Project
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, EntityNotFoundError, ValidationError
from app.domain.repositories.analysis_repository import IFinancialAssumptionsRepository
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.import_repository import IImportRepository
from app.domain.repositories.project_repository import IProjectRepository, ProjectFilters
from app.domain.repositories.user_repository import IUserRepository
from app.domain.services.import_intelligence_engine import (
    compute_import_intelligence,
    extract_project_capacity_snapshot,
)


def _stat_to_dict(s: ImportStatistic) -> dict:
    return {
        "id": str(s.id),
        "category_code": s.category_code,
        "hs_code": s.hs_code,
        "product_label": s.product_label,
        "period": s.period,
        "period_type": s.period_type,
        "period_date": s.period_date.isoformat(),
        "import_value_aoa": float(s.import_value_aoa),
        "import_value_usd": float(s.import_value_usd) if s.import_value_usd is not None else None,
        "exchange_rate_bna": float(s.exchange_rate_bna) if s.exchange_rate_bna is not None else None,
        "structure_pct": float(s.structure_pct),
        "yoy_growth": float(s.yoy_growth),
        "origin_country_top5": s.origin_country_top5,
        "continent_share": s.continent_share,
        "source": s.source,
        "source_document": s.source_document,
        "data_status": s.data_status,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }


def _alert_to_dict(a: ImportAlert) -> dict:
    return {
        "id": str(a.id),
        "alert_type": a.alert_type,
        "severity": a.severity,
        "category_code": a.category_code,
        "province": a.province,
        "commodity_tag": a.commodity_tag,
        "title": a.title,
        "summary": a.summary,
        "recommendation": a.recommendation,
        "metrics": a.metrics,
        "status": a.status,
        "dedup_key": a.dedup_key,
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
        "acknowledged_at": a.acknowledged_at.isoformat() if a.acknowledged_at else None,
    }


def _rule_to_dict(r: ImportAlertRule) -> dict:
    return {
        "id": str(r.id),
        "user_id": str(r.user_id),
        "rule_type": r.rule_type,
        "category_code": r.category_code,
        "province": r.province,
        "threshold_value": float(r.threshold_value),
        "notify_in_app": r.notify_in_app,
        "is_active": r.is_active,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


class ImportIntelligenceLoader:
    """Carrega séries INE/AGT + snapshots de capacidade da carteira de projetos."""

    def __init__(
        self,
        import_repository: IImportRepository,
        project_repository: IProjectRepository,
        assumptions_repository: IFinancialAssumptionsRepository | None = None,
        cost_item_repository: ICostItemRepository | None = None,
    ) -> None:
        self._imports = import_repository
        self._projects = project_repository
        self._assumptions = assumptions_repository
        self._items = cost_item_repository

    def compute(
        self,
        *,
        reveal_entity_details: bool = False,
        source: str | None = None,
    ) -> dict:
        categories = self._imports.list_categories()
        cats_by_code = {c.code: c for c in categories}
        statistics = self._imports.list_statistics(source=source, limit=300)

        projects = self._projects.find_all(
            ProjectFilters(include_deleted=False),
            limit=300,
            offset=0,
        )

        snapshots = []
        for proj in projects:
            assump = None
            items_dicts: list[dict] | None = None
            if proj.status.value in {"approved", "in_progress", "under_review"}:
                if self._assumptions is not None:
                    try:
                        assump = self._assumptions.find_by_project(proj.id)
                    except Exception:
                        assump = None
                if self._items is not None:
                    try:
                        raw_items = self._items.find_by_project(proj.id)
                        items_dicts = [
                            {
                                "total_amount": float(it.total_amount),
                                "metadata": it.metadata or {},
                            }
                            for it in raw_items
                        ]
                    except Exception:
                        items_dicts = None

            snapshots.append(
                extract_project_capacity_snapshot(
                    proj,
                    assumptions=assump,
                    cost_items=items_dicts,
                    categories_by_code=cats_by_code,
                )
            )

        return compute_import_intelligence(
            categories=categories,
            statistics=statistics,
            project_snapshots=snapshots,
            reveal_entity_details=reveal_entity_details,
        )


class GetImportDashboardUseCase:
    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
        loader: ImportIntelligenceLoader,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository
        self._loader = loader

    def execute(
        self,
        *,
        actor_id: UUID,
        source: str | None = None,
        category_code: str | None = None,
        province: str | None = None,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))

        reveal_details = actor.role in {UserRole.ADMIN, UserRole.BANK}
        payload = self._loader.compute(
            reveal_entity_details=reveal_details,
            source=source,
        )

        if category_code:
            payload["categories"] = [
                c for c in payload["categories"] if c["category_code"] == category_code
            ]
            payload["industrialization_opportunities"] = [
                o
                for o in payload["industrialization_opportunities"]
                if o["ine_category_code"] == category_code
            ]
        if province:
            prov_norm = province.strip().lower()
            payload["industrialization_opportunities"] = [
                o
                for o in payload["industrialization_opportunities"]
                if (o["province_code"] or "").lower() == prov_norm
            ]

        persisted_alerts = self._imports.list_alerts(limit=80)
        rules = self._imports.list_alert_rules(user_id=actor.id, active_only=False)
        cats = self._imports.list_categories()

        payload["alerts"] = [_alert_to_dict(a) for a in persisted_alerts]
        payload["active_alerts_count"] = sum(1 for a in persisted_alerts if a.status == "active")
        payload["alert_rules"] = [_rule_to_dict(r) for r in rules]
        payload["category_catalog"] = [
            {
                "code": c.code,
                "name_pt": c.name_pt,
                "name_en": c.name_en,
                "mapped_sectors": c.mapped_sectors,
                "default_conversion_rate": float(c.default_conversion_rate),
            }
            for c in cats
        ]
        payload["permissions"] = {
            "can_manage_statistics": actor.role in {UserRole.ADMIN, UserRole.FINANCIAL},
            "can_evaluate_alerts": True,
            "can_resolve_alerts": actor.role in {UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK},
            "reveal_entity_details": reveal_details,
        }
        return payload


class ListImportStatisticsUseCase:
    def __init__(self, import_repository: IImportRepository) -> None:
        self._imports = import_repository

    def execute(
        self,
        *,
        category_code: str | None = None,
        period: str | None = None,
        source: str | None = None,
        limit: int = 120,
    ) -> dict:
        rows = self._imports.list_statistics(
            category_code=category_code,
            period=period,
            source=source,
            limit=limit,
        )
        return {
            "items": [_stat_to_dict(r) for r in rows],
            "total": len(rows),
        }


class UpsertImportStatisticUseCase:
    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository

    def execute(self, *, actor_id: UUID, data: dict) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        if actor.role not in {UserRole.ADMIN, UserRole.FINANCIAL}:
            raise AuthorizationError("Apenas administradores ou analistas financeiros podem atualizar séries INE/AGT")

        cats = {c.code for c in self._imports.list_categories()}
        cat_code = str(data.get("category_code", "")).strip()
        if cat_code not in cats:
            raise ValidationError(f"Categoria INE inválida: {cat_code}")

        p_date = data["period_date"]
        if isinstance(p_date, str):
            p_date = date.fromisoformat(p_date[:10])

        val_aoa = Decimal(str(data["import_value_aoa"]))
        val_usd = Decimal(str(data["import_value_usd"])) if data.get("import_value_usd") is not None else None
        fx_bna = Decimal(str(data["exchange_rate_bna"])) if data.get("exchange_rate_bna") is not None else None
        if val_usd is None and fx_bna and fx_bna > 0:
            val_usd = (val_aoa / fx_bna).quantize(Decimal("0.01"))

        saved = self._imports.upsert_statistic(
            category_code=cat_code,
            hs_code=data.get("hs_code"),
            product_label=data.get("product_label"),
            period=str(data["period"]).strip(),
            period_type=str(data.get("period_type") or "monthly"),
            period_date=p_date,
            import_value_aoa=val_aoa,
            import_value_usd=val_usd,
            exchange_rate_bna=fx_bna,
            structure_pct=Decimal(str(data.get("structure_pct", 0))),
            yoy_growth=Decimal(str(data.get("yoy_growth", 0))),
            origin_country_top5=data.get("origin_country_top5") or [],
            continent_share=data.get("continent_share") or {},
            source=str(data.get("source") or "INE").upper(),
            source_document=data.get("source_document"),
            data_status=str(data.get("data_status") or "definitive"),
            created_by=actor.id,
        )
        return _stat_to_dict(saved)


class BulkImportStatisticsFileUseCase:
    """Parser seguro para importação CSV/XLSX de boletins INE ou pauta AGT."""

    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        filename: str,
        raw_bytes: bytes,
        dry_run: bool = False,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        if actor.role not in {UserRole.ADMIN, UserRole.FINANCIAL}:
            raise AuthorizationError("Apenas administradores ou analistas financeiros podem importar ficheiros INE/AGT")

        valid_cats = {c.code for c in self._imports.list_categories()}
        parsed_rows = self._parse_file(filename, raw_bytes, valid_cats)
        if not parsed_rows:
            raise ValidationError("Nenhuma linha válida encontrada no ficheiro. Verifique as colunas obrigatórias.")

        if dry_run:
            return {
                "dry_run": True,
                "rows_count": len(parsed_rows),
                "preview": [
                    {
                        **r,
                        "period_date": r["period_date"].isoformat(),
                    }
                    for r in parsed_rows[:25]
                ],
            }

        saved_count = self._imports.bulk_upsert_statistics(parsed_rows, created_by=actor.id)
        return {
            "dry_run": False,
            "imported_count": saved_count,
        }

    def _parse_file(self, filename: str, raw_bytes: bytes, valid_cats: set[str]) -> list[dict]:
        lower = (filename or "").lower()
        raw_dicts: list[dict[str, Any]] = []
        if lower.endswith(".xlsx") or lower.endswith(".xlsm"):
            import openpyxl

            wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True)
            ws = wb.active
            rows_iter = ws.iter_rows(values_only=True)
            headers = [str(h or "").strip().lower() for h in next(rows_iter, ())]
            for row in rows_iter:
                if not any(row):
                    continue
                raw_dicts.append({headers[i]: row[i] for i in range(min(len(headers), len(row)))})
        else:
            text = raw_bytes.decode("utf-8-sig", errors="replace")
            delimiter = ";" if text.count(";") > text.count(",") else ","
            reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
            for row in reader:
                raw_dicts.append({str(k or "").strip().lower(): v for k, v in row.items()})

        normalized: list[dict] = []
        for idx, r in enumerate(raw_dicts, 2):
            cat = str(r.get("category_code") or "").strip().lower()
            if cat not in valid_cats:
                raise ValidationError(f"Linha {idx}: category_code inválido '{cat}'")
            period = str(r.get("period") or "").strip()
            if not period:
                raise ValidationError(f"Linha {idx}: period é obrigatório (ex: 2026-10)")
            p_date_raw = r.get("period_date")
            if isinstance(p_date_raw, datetime):
                p_date = p_date_raw.date()
            elif isinstance(p_date_raw, date):
                p_date = p_date_raw
            elif p_date_raw:
                p_date = date.fromisoformat(str(p_date_raw).strip()[:10])
            else:
                # Inferir 1.º dia do mês a partir de YYYY-MM
                p_date = date.fromisoformat(f"{period[:7]}-01") if len(period) >= 7 and "-" in period else date.today()

            aoa_val = float(str(r.get("import_value_aoa") or "0").replace(" ", "").replace(",", "."))
            usd_raw = r.get("import_value_usd")
            usd_val = float(str(usd_raw).replace(" ", "").replace(",", ".")) if usd_raw not in (None, "") else None
            struct_val = float(str(r.get("structure_pct") or "0").replace("%", "").replace(",", "."))
            yoy_val = float(str(r.get("yoy_growth") or "0").replace("%", "").replace(",", "."))

            top5_raw = r.get("origin_country_top5")
            top5 = []
            if isinstance(top5_raw, str) and top5_raw.strip().startswith("["):
                top5 = json.loads(top5_raw)
            cont_raw = r.get("continent_share")
            cont = {}
            if isinstance(cont_raw, str) and cont_raw.strip().startswith("{"):
                cont = json.loads(cont_raw)

            normalized.append(
                {
                    "category_code": cat,
                    "hs_code": str(r.get("hs_code") or "").strip() or None,
                    "product_label": str(r.get("product_label") or "").strip() or None,
                    "period": period,
                    "period_type": str(r.get("period_type") or "monthly").strip().lower(),
                    "period_date": p_date,
                    "import_value_aoa": aoa_val,
                    "import_value_usd": usd_val,
                    "exchange_rate_bna": None,
                    "structure_pct": struct_val,
                    "yoy_growth": yoy_val,
                    "origin_country_top5": top5,
                    "continent_share": cont,
                    "source": str(r.get("source") or "INE").strip().upper(),
                    "source_document": str(r.get("source_document") or filename).strip(),
                    "data_status": str(r.get("data_status") or "definitive").strip().lower(),
                }
            )
        return normalized


class EvaluateImportAlertsUseCase:
    """Botão 'Avaliar e Disparar Alertas Agora' — gera alertas persistentes e envia notificações in-app."""

    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
        loader: ImportIntelligenceLoader,
        notification_service: NotificationService | None = None,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository
        self._loader = loader
        self._notifications = notification_service

    def execute(self, *, actor_id: UUID, notify_subscribers: bool = True) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))

        reveal_details = actor.role in (UserRole.ADMIN, UserRole.BANK)
        analysis = self._loader.compute(reveal_entity_details=reveal_details)
        candidates = list(analysis.get("alert_candidates") or [])

        # Também verificar regras personalizadas subscritas por utilizadores
        active_rules = self._imports.list_alert_rules(active_only=True)
        cats_by_code = {c["category_code"]: c for c in analysis.get("categories", [])}
        opps = analysis.get("industrialization_opportunities", [])

        for rule in active_rules:
            thresh = float(rule.threshold_value)
            target_cats = [cats_by_code[rule.category_code]] if rule.category_code and rule.category_code in cats_by_code else list(cats_by_code.values())
            if rule.rule_type == "high_imi":
                for c in target_cats:
                    if c["imi_pct"] >= thresh:
                        candidates.append(
                            {
                                "alert_type": "high_imi",
                                "severity": "high",
                                "category_code": c["category_code"],
                                "province": None,
                                "commodity_tag": None,
                                "title": f"Regra IMI ≥ {thresh:.0f}% atingida em {c['name_pt']}",
                                "summary": f"IMI actual é {c['imi_pct']:.1f}% (SCR Líquido {c['scr_net_pct']:.1f}%).",
                                "recommendation": "Avaliar novos projectos nesta categoria prioritária.",
                                "metrics": {"imi_pct": c["imi_pct"], "rule_id": str(rule.id)},
                                "dedup_key": f"rule:{rule.id}:high_imi:{c['category_code']}",
                            }
                        )
            elif rule.rule_type == "yoy_surge":
                for c in target_cats:
                    if c["yoy_growth_pct"] >= thresh:
                        candidates.append(
                            {
                                "alert_type": "yoy_surge",
                                "severity": "high",
                                "category_code": c["category_code"],
                                "province": None,
                                "commodity_tag": None,
                                "title": f"Regra Crescimento ≥ {thresh:.0f}% em {c['name_pt']}",
                                "summary": f"Importações cresceram {c['yoy_growth_pct']:+.1f}% em {c['latest_period']}.",
                                "recommendation": "Acelerar projectos de substituição local.",
                                "metrics": {"yoy_growth_pct": c["yoy_growth_pct"], "rule_id": str(rule.id)},
                                "dedup_key": f"rule:{rule.id}:yoy_surge:{c['category_code']}",
                            }
                        )
            elif rule.rule_type == "agro_industrial_gap":
                for o in opps:
                    if rule.province and (o["province_code"] or "").lower() != rule.province.lower():
                        continue
                    if o["opportunity_score"] >= thresh:
                        candidates.append(
                            {
                                "alert_type": "agro_industrial_gap",
                                "severity": "critical",
                                "category_code": o["ine_category_code"],
                                "province": o["province_code"],
                                "commodity_tag": o["commodity_tag"],
                                "title": f"Ponto Cego Detectado: {o['commodity_label_pt']} · {o['province_label']}",
                                "summary": f"Score {o['opportunity_score']:.0f}/100 ({o['upstream_projects_count']} proj. agrícolas vs {o['downstream_projects_count']} industriais).",
                                "recommendation": o["recommended_plant_pt"],
                                "metrics": {"opportunity_score": o["opportunity_score"], "prefill_query": o["prefill_query"]},
                                "dedup_key": f"rule:{rule.id}:gap:{o['province_code']}:{o['commodity_tag']}",
                            }
                        )

        created_count = 0
        updated_count = 0
        saved_alerts: list[ImportAlert] = []
        for cand in candidates:
            alert, is_new = self._imports.upsert_alert(
                alert_type=cand["alert_type"],
                severity=cand["severity"],
                category_code=cand.get("category_code"),
                province=cand.get("province"),
                commodity_tag=cand.get("commodity_tag"),
                title=cand["title"],
                summary=cand["summary"],
                recommendation=cand.get("recommendation"),
                metrics=cand.get("metrics") or {},
                dedup_key=cand["dedup_key"],
                triggered_by=actor.id,
            )
            saved_alerts.append(alert)
            if is_new:
                created_count += 1
            else:
                updated_count += 1

        notified_users = 0
        if notify_subscribers and self._notifications is not None and saved_alerts:
            recipient_ids = {actor.id}
            for r in active_rules:
                if r.notify_in_app:
                    recipient_ids.add(r.user_id)
            top_alerts = [a for a in saved_alerts if a.status == "active"][:3]
            if top_alerts:
                headline = top_alerts[0].title
                body = (
                    f"{len(saved_alerts)} alertas avaliados ({created_count} novos). "
                    f"Destaque: {top_alerts[0].summary[:160]}"
                )
                for uid in recipient_ids:
                    try:
                        self._notifications.notify(
                            user_id=uid,
                            type="import_intelligence_alert",
                            title=headline[:120],
                            body=body,
                            href="/importacoes?tab=alerts",
                            metadata={"created_count": created_count, "total_evaluated": len(saved_alerts)},
                        )
                        notified_users += 1
                    except Exception:
                        pass

        return {
            "evaluated": len(saved_alerts),
            "created": created_count,
            "updated": updated_count,
            "notified_users": notified_users,
            "alerts": [_alert_to_dict(a) for a in self._imports.list_alerts(limit=80)],
        }


class UpdateImportAlertStatusUseCase:
    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository

    def execute(self, *, actor_id: UUID, alert_id: UUID, status: str) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        if actor.role not in {UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK}:
            raise AuthorizationError("Apenas analistas, instituições financiadoras ou administradores podem gerir o estado dos alertas")
        if status not in {"active", "acknowledged", "resolved"}:
            raise ValidationError("Estado de alerta inválido")
        updated = self._imports.update_alert_status(alert_id, status=status, actor_id=actor.id)
        return _alert_to_dict(updated)


class ManageImportAlertRuleUseCase:
    def __init__(
        self,
        user_repository: IUserRepository,
        import_repository: IImportRepository,
    ) -> None:
        self._users = user_repository
        self._imports = import_repository

    def create(
        self,
        *,
        actor_id: UUID,
        rule_type: str,
        category_code: str | None,
        province: str | None,
        threshold_value: Decimal,
        notify_in_app: bool = True,
    ) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))
        if rule_type not in {"high_imi", "yoy_surge", "origin_concentration", "agro_industrial_gap"}:
            raise ValidationError("Tipo de regra inválido")
        rule = self._imports.create_alert_rule(
            user_id=actor.id,
            rule_type=rule_type,
            category_code=category_code,
            province=province,
            threshold_value=threshold_value,
            notify_in_app=notify_in_app,
        )
        return _rule_to_dict(rule)

    def toggle(self, *, actor_id: UUID, rule_id: UUID, is_active: bool) -> dict:
        rule = self._imports.toggle_alert_rule(rule_id, user_id=actor_id, is_active=is_active)
        return _rule_to_dict(rule)

    def delete(self, *, actor_id: UUID, rule_id: UUID) -> None:
        self._imports.delete_alert_rule(rule_id, user_id=actor_id)


class GetProjectImportContextUseCase:
    """Fornece contexto macro INE em tempo real para um projecto específico (Relatórios + Visão Geral)."""

    def __init__(
        self,
        import_repository: IImportRepository,
        loader: ImportIntelligenceLoader,
    ) -> None:
        self._imports = import_repository
        self._loader = loader

    def execute_for_project(self, project: Project) -> dict:
        classified = classify_project_import_alignment(
            sector=project.sector.value,
            name=project.name,
            description=project.description,
            company_activity=project.company_activity,
            explicit_categories=getattr(project, "matched_import_categories", None) or None,
            explicit_commodities=getattr(project, "commodity_tags", None) or None,
        )
        if not classified["is_applicable"]:
            return {
                "is_applicable": False,
                "matched_import_categories": ["not_applicable"],
                "commodity_tags": [],
                "latest_period": None,
                "primary_category": None,
                "regional_opportunity": None,
            }

        dashboard = self._loader.compute(reveal_entity_details=False)
        cats_map = {c["category_code"]: c for c in dashboard.get("categories", [])}
        primary_code = classified["matched_import_categories"][0] if classified["matched_import_categories"] else None
        primary_cat = cats_map.get(primary_code) if primary_code else None

        prov = (project.company_province or "").strip().lower()
        tags = set(classified["commodity_tags"])
        matching_opp = None
        for o in dashboard.get("industrialization_opportunities", []):
            if (o.get("province_code") or "").lower() == prov and (not tags or o.get("commodity_tag") in tags):
                matching_opp = o
                break

        return {
            "is_applicable": True,
            "matched_import_categories": classified["matched_import_categories"],
            "commodity_tags": classified["commodity_tags"],
            "chain_stage": classified["chain_stage"],
            "latest_period": dashboard.get("latest_period"),
            "primary_category": primary_cat,
            "regional_opportunity": matching_opp,
        }
