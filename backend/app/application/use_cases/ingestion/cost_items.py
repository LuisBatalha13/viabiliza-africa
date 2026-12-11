from decimal import Decimal
from uuid import UUID

from app.application.interfaces.excel_parser import IExcelParser
from app.application.interfaces.hash_service import IHashService
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.fx_service import normalize_currency
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.use_cases.ingestion.mappers import to_cost_item_output
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.audit_entity_type import AuditEntityType
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.data_source import DataSource
from app.domain.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from app.domain.repositories.audit_trail_repository import IAuditTrailRepository
from app.domain.repositories.budget_repository import IBudgetRepository
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.infrastructure.scraping.agt_nif_lookup import AgtNifLookupService
from app.infrastructure.scraping.http_utils import convert_scraped_price


def _convert_price_to_project_currency(
    unit_price: Decimal,
    source_currency: str | None,
    target_currency: str,
) -> tuple[Decimal, str | None, Decimal]:
    """Converte preço unitário opcional da moeda informada para a moeda do projecto."""
    target = normalize_currency(target_currency)
    if not source_currency:
        return unit_price.quantize(Decimal("0.01")), None, unit_price
    source = normalize_currency(source_currency, default=target)
    if source == target:
        return unit_price.quantize(Decimal("0.01")), None, unit_price
    converted = convert_scraped_price(unit_price, source, target)
    if converted is None:
        return unit_price.quantize(Decimal("0.01")), None, unit_price
    return converted, source, unit_price


def _invalidate_budgets_on_cost_change(
    budget_repository: IBudgetRepository | None,
    project_repository: IProjectRepository | None,
    project_id: UUID,
) -> int:
    """Superintende orçamentos activos quando os custos sofrem alterações."""
    superseded = 0
    if budget_repository is not None and hasattr(budget_repository, "mark_superseded_by_project"):
        superseded = budget_repository.mark_superseded_by_project(project_id)
    if project_repository is not None and hasattr(project_repository, "set_has_approved_budget"):
        project_repository.set_has_approved_budget(project_id, False)
    return superseded


def _resolve_supplier_metadata(
    nif_lookup: AgtNifLookupService,
    *,
    supplier_nif: str | None,
    supplier_name: str | None,
    asset_class: str | None = None,
    cost_center: str | None = None,
    cost_group: str | None = None,
    fx_from: str | None = None,
    original_price: Decimal | None = None,
) -> tuple[str | None, str | None, dict]:
    cleaned_nif = (supplier_nif or "").strip().upper().replace(" ", "")
    resolved_name = (supplier_name or "").strip() or None
    metadata: dict = {
        "source_display": "Manual",
        "price_source": "manual",
    }

    if cleaned_nif:
        try:
            company = nif_lookup.lookup(cleaned_nif)
            resolved_name = company.company_name or resolved_name
            metadata = {
                "source_display": resolved_name or "Manual",
                "price_source": "manual",
                "supplier": {
                    "nif": company.nif,
                    "name": company.company_name,
                    "address": company.address,
                    "activity": company.activity,
                    "status": company.status,
                    "source_url": company.source_url,
                    "fields": company.raw_fields,
                },
            }
        except (ValueError, LookupError) as exc:
            raise ValidationError(str(exc)) from exc
        except Exception as exc:
            if resolved_name:
                metadata = {
                    "source_display": resolved_name,
                    "price_source": "manual",
                    "supplier": {
                        "nif": cleaned_nif,
                        "name": resolved_name,
                        "status": "unverified_offline",
                        "note": f"Portal AGT temporariamente indisponível ({exc})",
                    },
                }
            else:
                raise ValidationError(
                    f"Falha ao consultar NIF do fornecedor na AGT: {exc}"
                ) from exc

    if asset_class and asset_class.strip():
        metadata["asset_class"] = asset_class.strip()
    if cost_center and cost_center.strip():
        metadata["cost_center"] = cost_center.strip()
    if cost_group and cost_group.strip():
        metadata["cost_group"] = cost_group.strip()
    if fx_from and original_price is not None:
        metadata["fx_converted_from"] = fx_from
        metadata["original_price"] = str(original_price)

    return cleaned_nif or None, resolved_name, metadata


class CreateCostItemUseCase:
    """UC12 — Importar dados manualmente (fornecedor via NIF/AGT)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        nif_lookup: AgtNifLookupService,
        budget_repository: IBudgetRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._nif = nif_lookup
        self._budgets = budget_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        item_type: str,
        category: str,
        description: str,
        quantity: Decimal,
        unit: str,
        unit_price: Decimal,
        currency: str | None = None,
        supplier_nif: str | None = None,
        supplier_name: str | None = None,
        asset_class: str | None = None,
        cost_center: str | None = None,
        cost_group: str | None = None,
        ip_address: str | None = None,
    ):
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)
        self._validate(item_type, category, description, quantity, unit_price)

        effective_price, fx_from, orig_price = _convert_price_to_project_currency(
            unit_price, currency, ctx.project.currency.value
        )
        cleaned_nif, resolved_name, metadata = _resolve_supplier_metadata(
            self._nif,
            supplier_nif=supplier_nif,
            supplier_name=supplier_name,
            asset_class=asset_class,
            cost_center=cost_center,
            cost_group=cost_group,
            fx_from=fx_from,
            original_price=orig_price if fx_from else None,
        )

        item_type_enum = CostItemType(item_type)
        data_hash = self._hash_builder.build_hash(
            project_id=project_id,
            item_type=item_type_enum,
            category=category,
            description=description,
            quantity=quantity,
            unit=unit,
            unit_price=effective_price,
            source=DataSource.MANUAL,
            supplier_name=resolved_name,
        )

        item = self._items.create(
            project_id=project_id,
            item_type=item_type_enum,
            category=category.strip(),
            description=description.strip(),
            quantity=quantity,
            unit=unit.strip(),
            unit_price=effective_price,
            currency=ctx.project.currency,
            source=DataSource.MANUAL,
            data_hash=data_hash,
            supplier_name=resolved_name,
            supplier_nif=cleaned_nif,
            supplier_url=None,
            scraping_result_id=None,
            metadata=metadata,
            created_by=actor_id,
        )

        superseded = _invalidate_budgets_on_cost_change(self._budgets, self._projects, project_id)
        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.COST_ITEM,
            entity_id=item.id,
            action=AuditAction.CREATED,
            actor_id=actor_id,
            data_hash=data_hash,
            ip_address=ip_address,
            metadata={
                "source": "manual",
                "supplier_nif": cleaned_nif,
                "fx_converted_from": fx_from,
                "superseded_budgets": superseded,
            },
        )
        return to_cost_item_output(item)

    @staticmethod
    def _validate(item_type, category, description, quantity, unit_price) -> None:
        if not CostItemType.is_valid(item_type):
            raise ValidationError("Tipo deve ser 'opex' ou 'capex'")
        if not category.strip() or not description.strip():
            raise ValidationError("Categoria e descrição são obrigatórias")
        if quantity <= 0 or unit_price < 0:
            raise ValidationError("Quantidade e preço inválidos")


class BulkCreateCostItemsUseCase:
    """Importação em lote de múltiplos itens de custo (ex: Catálogo Cost DB / formulário rápido)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        hash_service: IHashService,
        nif_lookup: AgtNifLookupService,
        budget_repository: IBudgetRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._hash = hash_service
        self._nif = nif_lookup
        self._budgets = budget_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        items_data: list[dict],
        ip_address: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)
        if not items_data:
            raise ValidationError("Informe pelo menos um item para adicionar em lote")

        existing_hashes = {i.data_hash for i in self._items.find_by_project(project_id)}
        payloads: list[dict] = []
        skipped_duplicates = 0

        for raw in items_data:
            item_type_str = str(raw["item_type"])
            category = str(raw["category"]).strip()
            description = str(raw["description"]).strip()
            quantity = Decimal(str(raw["quantity"]))
            unit = str(raw.get("unit") or "un").strip()
            unit_price = Decimal(str(raw["unit_price"]))
            CreateCostItemUseCase._validate(item_type_str, category, description, quantity, unit_price)

            effective_price, fx_from, orig_price = _convert_price_to_project_currency(
                unit_price, raw.get("currency"), ctx.project.currency.value
            )
            cleaned_nif, resolved_name, metadata = _resolve_supplier_metadata(
                self._nif,
                supplier_nif=raw.get("supplier_nif"),
                supplier_name=raw.get("supplier_name"),
                asset_class=raw.get("asset_class"),
                cost_center=raw.get("cost_center"),
                cost_group=raw.get("cost_group"),
                fx_from=fx_from,
                original_price=orig_price if fx_from else None,
            )

            item_type_enum = CostItemType(item_type_str)
            data_hash = self._hash_builder.build_hash(
                project_id=project_id,
                item_type=item_type_enum,
                category=category,
                description=description,
                quantity=quantity,
                unit=unit,
                unit_price=effective_price,
                source=DataSource.MANUAL,
                supplier_name=resolved_name,
            )
            if data_hash in existing_hashes:
                skipped_duplicates += 1
                continue
            existing_hashes.add(data_hash)

            total = (quantity * effective_price).quantize(Decimal("0.01"))
            payloads.append(
                {
                    "project_id": str(project_id),
                    "item_type": item_type_enum.value,
                    "category": category,
                    "description": description,
                    "quantity": str(quantity),
                    "unit": unit,
                    "unit_price": str(effective_price),
                    "total_amount": str(total),
                    "currency": ctx.project.currency.value,
                    "source": DataSource.MANUAL.value,
                    "data_hash": data_hash,
                    "supplier_name": resolved_name,
                    "supplier_nif": cleaned_nif,
                    "metadata": metadata,
                    "created_by": str(actor_id),
                }
            )

        created_items = self._items.create_many(payloads) if payloads else []
        superseded = (
            _invalidate_budgets_on_cost_change(self._budgets, self._projects, project_id)
            if created_items
            else 0
        )
        if created_items:
            chain_hash = self._hash.hash_chain(*[item.data_hash for item in created_items])
            self._audit.create(
                project_id=project_id,
                entity_type=AuditEntityType.COST_ITEM,
                entity_id=project_id,
                action=AuditAction.CREATED,
                actor_id=actor_id,
                data_hash=chain_hash,
                ip_address=ip_address,
                metadata={
                    "source": "bulk_manual",
                    "count": len(created_items),
                    "skipped_duplicates": skipped_duplicates,
                    "superseded_budgets": superseded,
                },
            )

        return {
            "imported": len(created_items),
            "skipped_duplicates": skipped_duplicates,
            "items": [to_cost_item_output(i) for i in created_items],
        }


class ImportCostItemsExcelUseCase:
    """UC13 — Importar dados via Excel/CSV (máx. 1000 linhas)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        hash_service: IHashService,
        excel_parser: IExcelParser,
        budget_repository: IBudgetRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._hash = hash_service
        self._excel = excel_parser
        self._budgets = budget_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        file_bytes: bytes,
        ip_address: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)

        rows = self._excel.parse_cost_items(file_bytes)
        existing_hashes = {i.data_hash for i in self._items.find_by_project(project_id)}
        payloads = []
        skipped_duplicates = 0

        for row in rows:
            item_type = CostItemType(row.item_type)
            supplier_nif = getattr(row, "supplier_nif", None)
            effective_price, fx_from, orig_price = _convert_price_to_project_currency(
                row.unit_price, getattr(row, "currency", None), ctx.project.currency.value
            )
            data_hash = self._hash_builder.build_hash(
                project_id=project_id,
                item_type=item_type,
                category=row.category,
                description=row.description,
                quantity=row.quantity,
                unit=row.unit,
                unit_price=effective_price,
                source=DataSource.EXCEL,
                supplier_name=row.supplier_name,
            )
            if data_hash in existing_hashes:
                skipped_duplicates += 1
                continue
            existing_hashes.add(data_hash)

            meta = {
                "import_row": True,
                "source_display": "Excel",
                "price_source": "excel",
            }
            if getattr(row, "cost_center", None):
                meta["cost_center"] = row.cost_center
            if getattr(row, "asset_class", None):
                meta["asset_class"] = row.asset_class
            if getattr(row, "cost_group", None):
                meta["cost_group"] = row.cost_group
            if fx_from:
                meta["fx_converted_from"] = fx_from
                meta["original_price"] = str(orig_price)

            total = (row.quantity * effective_price).quantize(Decimal("0.01"))
            payloads.append(
                {
                    "project_id": str(project_id),
                    "item_type": item_type.value,
                    "category": row.category,
                    "description": row.description,
                    "quantity": str(row.quantity),
                    "unit": row.unit,
                    "unit_price": str(effective_price),
                    "total_amount": str(total),
                    "currency": ctx.project.currency.value,
                    "source": DataSource.EXCEL.value,
                    "data_hash": data_hash,
                    "supplier_name": row.supplier_name,
                    "supplier_nif": supplier_nif,
                    "metadata": meta,
                    "created_by": str(actor_id),
                }
            )

        created_items = self._items.create_many(payloads) if payloads else []
        superseded = (
            _invalidate_budgets_on_cost_change(self._budgets, self._projects, project_id)
            if created_items
            else 0
        )

        if created_items:
            chain_hash = self._hash.hash_chain(*[item.data_hash for item in created_items])
            self._audit.create(
                project_id=project_id,
                entity_type=AuditEntityType.COST_ITEM,
                entity_id=project_id,
                action=AuditAction.IMPORTED,
                actor_id=actor_id,
                data_hash=chain_hash,
                ip_address=ip_address,
                metadata={
                    "count": len(created_items),
                    "skipped_duplicates": skipped_duplicates,
                    "source": "excel",
                    "superseded_budgets": superseded,
                },
            )

        return {
            "imported": len(created_items),
            "skipped_duplicates": skipped_duplicates,
            "items": [to_cost_item_output(i) for i in created_items],
        }


class ListCostItemsUseCase:
    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository

    def execute(
        self, *, actor_id: UUID, project_id: UUID, item_type: str | None = None
    ) -> dict:
        self._ctx.resolve(actor_id, project_id)
        parsed_type = CostItemType(item_type) if item_type else None
        items = self._items.find_by_project(project_id, item_type=parsed_type)
        return {
            "items": [to_cost_item_output(i) for i in items],
            "total": len(items),
        }


class DeleteCostItemUseCase:
    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        audit_trail_repository: IAuditTrailRepository,
        budget_repository: IBudgetRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._audit = audit_trail_repository
        self._budgets = budget_repository
        self._projects = project_repository

    def execute(
        self, *, actor_id: UUID, project_id: UUID, item_id: UUID, ip_address: str | None = None
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)
        item = self._items.find_by_id(item_id)
        if item is None or item.project_id != project_id:
            raise EntityNotFoundError("Item de custo", str(item_id))

        previous = self._audit.get_last_hash_for_entity(
            AuditEntityType.COST_ITEM, item_id
        )
        # budget_items.cost_item_id → ON DELETE RESTRICT
        if self._budgets is not None:
            self._budgets.delete_budget_items_by_cost_item(item_id)
        superseded = _invalidate_budgets_on_cost_change(self._budgets, self._projects, project_id)
        self._items.delete(item_id)
        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.COST_ITEM,
            entity_id=item_id,
            action=AuditAction.DELETED,
            actor_id=actor_id,
            data_hash=item.data_hash,
            previous_hash=previous,
            ip_address=ip_address,
            metadata={"superseded_budgets": superseded},
        )
        return {"message": "Item removido com sucesso", "superseded_budgets": superseded}


class UpdateCostItemUseCase:
    """Actualizar item de custo manualmente (re-hash SHA-256)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        budget_repository: IBudgetRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._budgets = budget_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        item_id: UUID,
        category: str | None = None,
        description: str | None = None,
        quantity: Decimal | None = None,
        unit: str | None = None,
        unit_price: Decimal | None = None,
        currency: str | None = None,
        asset_class: str | None = None,
        cost_center: str | None = None,
        cost_group: str | None = None,
        ip_address: str | None = None,
    ):
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)

        item = self._items.find_by_id(item_id)
        if item is None or item.project_id != project_id:
            raise EntityNotFoundError("Item de custo", str(item_id))

        new_category = category.strip() if category else item.category
        new_description = description.strip() if description else item.description
        new_quantity = quantity if quantity is not None else item.quantity
        new_unit = unit.strip() if unit else item.unit

        fx_from = None
        orig_price = None
        if unit_price is not None:
            new_unit_price, fx_from, orig_price = _convert_price_to_project_currency(
                unit_price, currency, ctx.project.currency.value
            )
        else:
            new_unit_price = item.unit_price

        if not new_category or not new_description:
            raise ValidationError("Categoria e descrição são obrigatórias")
        if new_quantity <= 0 or new_unit_price < 0:
            raise ValidationError("Quantidade e preço inválidos")

        data_hash = self._hash_builder.build_hash(
            project_id=project_id,
            item_type=item.item_type,
            category=new_category,
            description=new_description,
            quantity=new_quantity,
            unit=new_unit,
            unit_price=new_unit_price,
            source=item.source,
            supplier_name=item.supplier_name,
        )

        metadata = dict(item.metadata or {})
        metadata["last_manual_edit"] = True
        if fx_from and orig_price is not None:
            metadata["fx_converted_from"] = fx_from
            metadata["original_price"] = str(orig_price)
        if asset_class is not None:
            if asset_class.strip():
                metadata["asset_class"] = asset_class.strip()
            else:
                metadata.pop("asset_class", None)
        if cost_center is not None:
            if cost_center.strip():
                metadata["cost_center"] = cost_center.strip()
            else:
                metadata.pop("cost_center", None)
        if cost_group is not None:
            if cost_group.strip():
                metadata["cost_group"] = cost_group.strip()
            else:
                metadata.pop("cost_group", None)

        updated = self._items.update(
            item_id,
            category=new_category,
            description=new_description,
            quantity=new_quantity,
            unit=new_unit,
            unit_price=new_unit_price,
            data_hash=data_hash,
            metadata=metadata,
        )

        superseded = _invalidate_budgets_on_cost_change(self._budgets, self._projects, project_id)
        previous = self._audit.get_last_hash_for_entity(
            AuditEntityType.COST_ITEM, item_id
        )
        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.COST_ITEM,
            entity_id=item_id,
            action=AuditAction.UPDATED,
            actor_id=actor_id,
            data_hash=data_hash,
            previous_hash=previous,
            ip_address=ip_address,
            metadata={"source": item.source.value, "superseded_budgets": superseded},
        )
        return to_cost_item_output(updated)
