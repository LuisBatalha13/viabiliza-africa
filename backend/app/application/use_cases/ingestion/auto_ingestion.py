"""Pipeline de ingestão automática: catálogo → preços reais → orçamento → proforma."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from statistics import median
import time
from uuid import UUID

from app.application.interfaces.hash_service import IHashService
from app.application.interfaces.market_scraper import ScrapedProduct
from app.application.interfaces.qr_code_service import IQRCodeService
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.ingestion.mappers import (
    label_for_price_source,
    to_budget_output,
    to_cost_item_output,
    to_proforma_output,
)
from app.config import Config
from app.domain.catalog.angolan_market_price_board import (
    MARKET_BOARD_VALID_AS_OF,
    lookup_market_board,
)
from app.domain.catalog.angolan_retail_suppliers import (
    ALL_RETAIL_SUPPLIERS,
    GENERAL_MARKETPLACE_CODES,
    resolve_sources_for_item,
)
from app.domain.catalog.sector_item_catalog import CatalogItem, SectorItemCatalog
from app.domain.catalog.sector_modules import SectorModuleRegistry
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.audit_entity_type import AuditEntityType
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.data_source import DataSource
from app.domain.enums.scraping_job_status import ScrapingJobStatus
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.repositories.audit_trail_repository import IAuditTrailRepository
from app.domain.repositories.budget_repository import IBudgetRepository
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.repositories.scraping_repository import IScrapingRepository
from app.infrastructure.scraping.http_utils import convert_scraped_price
from app.infrastructure.scraping.scraping_orchestrator import ScrapingOrchestrator


class PreviewAutoIngestionUseCase:
    """Pré-visualiza itens do catálogo setorial sem gravar."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        catalog: SectorItemCatalog,
    ) -> None:
        self._ctx = context_resolver
        self._catalog = catalog

    def execute(self, *, actor_id: UUID, project_id: UUID) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)
        sector = ctx.project.sector.value
        items = self._catalog.to_preview(sector)
        primary, esg, related = SectorModuleRegistry.resolve(sector)
        retail_names = [s.name for s in ALL_RETAIL_SUPPLIERS[:12]]
        return {
            "sector": sector,
            "project_name": ctx.project.name,
            "currency": ctx.project.currency.value,
            "items": items,
            "total_items": len(items),
            "sector_module": {
                "primary_code": primary.code,
                "primary_name": primary.name_pt,
                "esg_code": esg.code,
                "related_codes": [m.code for m in related],
                "catalog_guidance": (
                    f"Catálogo orientado pelo módulo «{primary.name_pt}» com camada ESG. "
                    f"Inclui itens específicos do sector e referências dos casos de uso UC60–UC100."
                ),
            },
            "sources_hint": [
                *GENERAL_MARKETPLACE_CODES,
                *[s.code for s in ALL_RETAIL_SUPPLIERS if s.scrape_enabled][:20],
            ],
            "retail_suppliers_count": len(ALL_RETAIL_SUPPLIERS),
            "retail_suppliers_sample": retail_names,
        }


class RunAutoIngestionUseCase:
    """
    Ingestão automática completa:
    1) Lista itens necessários do setor
    2) Pesquisa preços em fontes credíveis
    3) Cria cost_items com rastreio da fonte
    4) Gera orçamento + fatura proforma
    5) Devolve documento de transparência (preço + fonte por item)
    """

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        catalog: SectorItemCatalog,
        orchestrator: ScrapingOrchestrator,
        scraping_repository: IScrapingRepository,
        cost_item_repository: ICostItemRepository,
        budget_repository: IBudgetRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        hash_service: IHashService,
        qr_service: IQRCodeService,
        config: Config,
        subscription_service: SubscriptionService | None = None,
        connect_cost_repository: IConnectCostRepository | None = None,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._catalog = catalog
        self._orchestrator = orchestrator
        self._scraping = scraping_repository
        self._items = cost_item_repository
        self._budgets = budget_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._hash = hash_service
        self._qr = qr_service
        self._config = config
        self._subscription = subscription_service
        self._cost_db = connect_cost_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        sources: list[str] | None = None,
        replace_existing: bool = False,
        generate_proforma: bool = True,
        item_overrides: list[dict] | None = None,
        ip_address: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)

        existing = self._items.find_by_project(project_id)
        if existing and not replace_existing:
            raise ValidationError(
                "O projecto já tem itens de custo. "
                "Confirme replace_existing=true para regenerar a ingestão automática."
            )

        active_rows = self._scraping.get_active_sources()
        self._orchestrator.register_dynamic_sources(active_rows)
        available = {s["code"] for s in active_rows}
        impl = set(self._orchestrator.available_sources())
        usable = (available & impl) if available else impl
        project_country = ctx.project.country.value
        country_sources = [
            s["code"]
            for s in active_rows
            if str(s.get("country") or "AO").upper() in (project_country, "SADC")
            and s["code"] in usable
        ]

        global_selected = None
        if sources:
            global_selected = [s for s in sources if s in impl][:10]

        try:
            catalog_items = self._catalog.list_for_sector(ctx.project.sector.value, country=project_country)
        except TypeError:
            catalog_items = self._catalog.list_for_sector(ctx.project.sector.value)
        catalog_items = self._apply_item_overrides(catalog_items, item_overrides)
        if not catalog_items:
            raise ValidationError(
                "Nenhum item seleccionado para ingestão. "
                "Indique pelo menos um item com quantidade > 0."
            )

        if self._subscription:
            self._subscription.ensure_auto_ingestion(
                ctx.actor, catalog_items_count=len(catalog_items)
            )

        transparency: list[dict] = []
        created = []
        currency = ctx.project.currency.value
        sources_used: set[str] = set()

        job = self._scraping.create_job(
            project_id=project_id,
            search_query=f"auto-ingestion:{ctx.project.sector.value}",
            sources=global_selected
            or resolve_sources_for_item("Equipamento", available=usable, max_sources=10),
            created_by=actor_id,
        )
        self._scraping.update_job_status(job.id, status=ScrapingJobStatus.RUNNING)

        scrape_payloads: list[dict] = []

        # Pré-calcular fontes por item e resolver preços em paralelo controlado (4 workers)
        item_sources_list: list[list[str]] = []
        for catalog_item in catalog_items:
            item_sources = global_selected or resolve_sources_for_item(
                catalog_item.category,
                available=usable,
                max_sources=12,
            )
            if not global_selected and country_sources:
                merged_sources: list[str] = []
                for sc in country_sources + item_sources:
                    if sc not in merged_sources:
                        merged_sources.append(sc)
                item_sources = merged_sources[:12]
            if not item_sources:
                item_sources = [s for s in GENERAL_MARKETPLACE_CODES if s in impl][:4]
            item_sources_list.append(item_sources)
            sources_used.update(item_sources)

        # Carregar preços regionais do Africa Cost DB + fallback paramétrico dos 700 produtos para o país
        cost_db_rows: list[dict] = []
        if self._cost_db is not None:
            try:
                cost_db_rows = list(self._cost_db.list_prices(country_code=project_country))
                present_codes = {str(r.get("product_code") or "") for r in cost_db_rows}
                all_prods = self._cost_db.list_products()
                if all_prods:
                    from app.application.services import fx_service as _fx
                    from app.domain.catalog.cost_intelligence_seed import PROVINCE_LOGISTICS_FACTORS

                    reg_m = next(
                        (v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == project_country.upper()),
                        PROVINCE_LOGISTICS_FACTORS["AO:Luanda"],
                    )
                    for prod in all_prods:
                        p_code = str(prod.get("product_code") or "")
                        if not p_code or p_code in present_codes:
                            continue
                        mult = reg_m["wage_factor"] if prod.get("category") == "labor" else reg_m["factor"]
                        px_aoa = float(prod.get("base_price_aoa") or 0.0) * float(mult)
                        if px_aoa <= 0:
                            continue
                        px_ccy = _fx.convert_amount(px_aoa, "AOA", currency)
                        cost_db_rows.append(
                            {
                                "product_code": p_code,
                                "product_name": prod.get("name_pt") or p_code,
                                "country_code": reg_m["country"],
                                "province": reg_m["province"],
                                "supplier_name": "Africa Cost DB (Catálogo Regional)",
                                "price": round(px_ccy, 2),
                                "currency": currency,
                                "unit": prod.get("unit") or "Unidade",
                            }
                        )
            except Exception:
                cost_db_rows = []

        deadline_ts = time.monotonic() + 25.0

        def _resolve_task(idx_and_item: tuple[int, CatalogItem, list[str]]) -> tuple[int, dict | None, str | None]:
            idx, c_item, src_list = idx_and_item
            try:
                res = self._resolve_price(
                    c_item,
                    src_list,
                    currency=currency,
                    country=project_country,
                    cost_db_rows=cost_db_rows,
                    deadline_ts=deadline_ts,
                )
                return idx, res, None
            except ValidationError as exc:
                return idx, None, str(exc)

        resolved_by_idx: dict[int, tuple[dict | None, str | None]] = {}
        tasks_input = [
            (idx, catalog_items[idx], item_sources_list[idx])
            for idx in range(len(catalog_items))
        ]
        if len(tasks_input) <= 1:
            for t_in in tasks_input:
                i_res, off_res, err_res = _resolve_task(t_in)
                resolved_by_idx[i_res] = (off_res, err_res)
        else:
            with ThreadPoolExecutor(max_workers=min(4, len(tasks_input))) as pool:
                for i_res, off_res, err_res in pool.map(_resolve_task, tasks_input):
                    resolved_by_idx[i_res] = (off_res, err_res)

        resolved_pairs: list[tuple[CatalogItem, dict]] = []
        for idx, catalog_item in enumerate(catalog_items):
            offer, skip_err = resolved_by_idx[idx]
            if offer is None:
                transparency.append(
                    {
                        "item_id": None,
                        "description": catalog_item.description,
                        "category": catalog_item.category,
                        "item_type": catalog_item.item_type,
                        "quantity": format(catalog_item.quantity, "f"),
                        "unit": catalog_item.unit,
                        "unit_price": None,
                        "total_amount": None,
                        "currency": currency,
                        "source": "não_encontrado",
                        "source_url": None,
                        "product_name": None,
                        "supplier_name": None,
                        "selection_method": "skipped",
                        "price_origin_tier": "unavailable",
                        "from_marketplace": False,
                        "skip_reason": skip_err or "Sem preço encontrado",
                    }
                )
                continue
            resolved_pairs.append((catalog_item, offer))

        if not resolved_pairs:
            self._scraping.update_job_status(
                job.id,
                status=ScrapingJobStatus.FAILED,
                results_count=0,
                error_message="Nenhum item com preço encontrado nas fontes consultadas.",
            )
            raise ValidationError(
                "Nenhum item com preço encontrado nas fontes consultadas. "
                "Os itens anteriores foram preservados; tente novamente ou adicione itens manualmente."
            )

        # Só substitui os itens/orçamentos antigos após garantir nova resolução válida
        if replace_existing and existing:
            if hasattr(self._budgets, "delete_by_project"):
                self._budgets.delete_by_project(project_id)
            if self._projects is not None and hasattr(self._projects, "set_has_approved_budget"):
                self._projects.set_has_approved_budget(project_id, False)
            if hasattr(self._items, "delete"):
                for old_item in existing:
                    self._items.delete(old_item.id)

        for catalog_item, offer in resolved_pairs:

            unit_price = offer["unit_price"]
            source_display = label_for_price_source(
                offer.get("source"),
                supplier_name=offer.get("supplier_name"),
            )
            from app.infrastructure.scraping.supplier_contacts import (
                codes_from_reference_context,
            )

            contact_codes: list[str] = []
            if offer.get("source") == "referencia_sectorial":
                contact_codes = codes_from_reference_context(
                    reference_note=catalog_item.reference_note,
                    category=catalog_item.category,
                    catalog_key=catalog_item.key,
                    description=catalog_item.description,
                )
            elif offer.get("source"):
                contact_codes = [str(offer["source"])]
            for cand in offer.get("candidates") or []:
                src = cand.get("source") if isinstance(cand, dict) else None
                if src and src not in contact_codes:
                    contact_codes.append(str(src))

            meta = {
                "auto_ingestion": True,
                "catalog_key": catalog_item.key,
                "pricing_mode": catalog_item.pricing_mode,
                "search_query": catalog_item.search_query,
                "price_source": offer["source"],
                "price_source_url": offer.get("source_url"),
                "source_display": source_display,
                "supplier_name": offer.get("supplier_name"),
                "product_name": offer.get("product_name"),
                "candidates": offer.get("candidates", []),
                "selection_method": offer.get("selection_method"),
                "price_origin_tier": offer.get("price_origin_tier"),
                "price_valid_as_of": offer.get("price_valid_as_of"),
                "fx_converted_from": offer.get("fx_converted_from"),
                "reference_note": catalog_item.reference_note,
                "contact_source_codes": contact_codes[:6],
            }

            item_type = CostItemType(catalog_item.item_type)
            data_hash = self._hash_builder.build_hash(
                project_id=project_id,
                item_type=item_type,
                category=catalog_item.category,
                description=catalog_item.description,
                quantity=catalog_item.quantity,
                unit=catalog_item.unit,
                unit_price=unit_price,
                source=DataSource.SCRAPING if offer["from_scrape"] else DataSource.MANUAL,
                supplier_name=offer.get("supplier_name"),
            )

            item = self._items.create(
                project_id=project_id,
                item_type=item_type,
                category=catalog_item.category,
                description=catalog_item.description,
                quantity=catalog_item.quantity,
                unit=catalog_item.unit,
                unit_price=unit_price,
                currency=ctx.project.currency,
                source=DataSource.SCRAPING if offer["from_scrape"] else DataSource.MANUAL,
                data_hash=data_hash,
                supplier_name=offer.get("supplier_name"),
                supplier_nif=None,
                supplier_url=offer.get("source_url"),
                scraping_result_id=None,
                metadata=meta,
                created_by=actor_id,
            )
            created.append(item)

            line = {
                "item_id": str(item.id),
                "description": catalog_item.description,
                "category": catalog_item.category,
                "item_type": catalog_item.item_type,
                "quantity": format(catalog_item.quantity, "f"),
                "unit": catalog_item.unit,
                "unit_price": format(unit_price, "f"),
                "total_amount": format(item.total_amount, "f"),
                "currency": currency,
                "source": offer["source"],
                "source_url": offer.get("source_url"),
                "product_name": offer.get("product_name"),
                "supplier_name": offer.get("supplier_name"),
                "selection_method": offer.get("selection_method"),
                "price_origin_tier": offer.get("price_origin_tier"),
                "price_valid_as_of": offer.get("price_valid_as_of"),
                "from_marketplace": offer["from_scrape"],
            }
            transparency.append(line)

            if offer.get("raw_products"):
                for product in offer["raw_products"][:5]:
                    scrape_payloads.append(
                        {
                            "job_id": str(job.id),
                            "project_id": str(project_id),
                            "source": product.source,
                            "supplier_name": product.supplier_name,
                            "product_name": f"[{catalog_item.key}] {product.product_name}",
                            "price": str(product.price),
                            "currency": product.currency,
                            "product_url": product.product_url,
                            "data_hash": self._hash.hash_dict(
                                {
                                    "catalog": catalog_item.key,
                                    "source": product.source,
                                    "product": product.product_name,
                                    "price": str(product.price),
                                }
                            ),
                        }
                    )

        if scrape_payloads:
            self._scraping.create_results(scrape_payloads)
        self._scraping.update_job_status(
            job.id,
            status=ScrapingJobStatus.COMPLETED,
            results_count=len(scrape_payloads),
        )

        if not created:
            raise ValidationError(
                "Nenhum item com preço encontrado nas fontes consultadas. "
                "Tente novamente ou adicione itens manualmente."
            )

        # Orçamento rastreável
        item_hashes = [i.data_hash for i in created]
        verification_hash = self._hash.hash_chain(*item_hashes)
        budget_number = self._budgets.next_budget_number()
        total = sum(i.total_amount for i in created)
        verify_url = f"{self._config.FRONTEND_BASE_URL}/verify/budget/{verification_hash}"
        qr = self._qr.generate(verify_url)
        budget_items_payload = [
            {
                "cost_item_id": str(item.id),
                "item_type": item.item_type.value,
                "category": item.category,
                "description": item.description,
                "quantity": str(item.quantity),
                "unit": item.unit,
                "unit_price": str(item.unit_price),
                "total_amount": str(item.total_amount),
                "item_hash": item.data_hash,
                "supplier_name": item.supplier_name,
                "line_order": index,
            }
            for index, item in enumerate(created)
        ]
        budget = self._budgets.create_budget(
            project_id=project_id,
            budget_number=budget_number,
            title=f"Orçamento automático — {ctx.project.name}",
            total_amount=total,
            currency=currency,
            verification_hash=verification_hash,
            qr_code_data=qr.data,
            qr_code_image=qr.image_base64,
            created_by=actor_id,
            items=budget_items_payload,
        )

        marketplace_count = sum(1 for t in transparency if t.get("from_marketplace"))
        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.BUDGET,
            entity_id=budget.id,
            action=AuditAction.BUDGET_GENERATED,
            actor_id=actor_id,
            data_hash=verification_hash,
            ip_address=ip_address,
            metadata={
                "auto_ingestion": True,
                "budget_number": budget_number,
                "items": len(created),
                "sources": sorted(sources_used),
                "transparency_summary": {
                    "items_count": len(created),
                    "marketplace_count": marketplace_count,
                    "reference_count": max(0, len(created) - marketplace_count),
                    "sources_count": len(sources_used),
                },
            },
        )

        proforma_out = None
        if generate_proforma:
            if hasattr(self._budgets, "approve_budget"):
                budget = self._budgets.approve_budget(budget.id, actor_id)
                if self._projects is not None and hasattr(self._projects, "set_has_approved_budget"):
                    self._projects.set_has_approved_budget(project_id, True)
                self._audit.create(
                    project_id=project_id,
                    entity_type=AuditEntityType.BUDGET,
                    entity_id=budget.id,
                    action=AuditAction.BUDGET_APPROVED,
                    actor_id=actor_id,
                    data_hash=verification_hash,
                    ip_address=ip_address,
                    metadata={"auto_ingestion": True, "budget_number": budget_number},
                )
            invoice_number = self._budgets.next_invoice_number()
            proforma_hash = self._hash.hash_dict(
                {
                    "budget_hash": verification_hash,
                    "client": ctx.project.company_name,
                    "invoice": invoice_number,
                }
            )
            verify_url = (
                f"{self._config.FRONTEND_BASE_URL}/verify/budget/{verification_hash}"
            )
            qr = self._qr.generate(verify_url)
            invoice = self._budgets.create_proforma(
                budget_id=budget.id,
                project_id=project_id,
                invoice_number=invoice_number,
                client_name=ctx.project.company_name,
                client_tax_id=ctx.project.company_tax_id,
                total_amount=budget.total_amount,
                currency=budget.currency,
                verification_hash=proforma_hash,
                notes=(
                    "Fatura proforma gerada pela ingestão automática. "
                    "Cada linha tem fonte de preço documentada no relatório de transparência."
                ),
                created_by=actor_id,
                qr_code_data=qr.data,
                qr_code_image=qr.image_base64,
            )
            self._audit.create(
                project_id=project_id,
                entity_type=AuditEntityType.PROFORMA,
                entity_id=invoice.id,
                action=AuditAction.PROFORMA_GENERATED,
                actor_id=actor_id,
                data_hash=proforma_hash,
                ip_address=ip_address,
                metadata={"auto_ingestion": True, "invoice_number": invoice_number},
            )
            proforma_out = to_proforma_output(invoice)

        transparency_doc = {
            "title": "Documento de transparência de preços",
            "project_id": str(project_id),
            "project_name": ctx.project.name,
            "sector": ctx.project.sector.value,
            "company_name": ctx.project.company_name,
            "company_tax_id": ctx.project.company_tax_id,
            "currency": currency,
            "sources_consulted": sorted(sources_used),
            "methodology": (
                "Para bens materiais, o sistema consulta marketplaces angolanos "
                "(Jumia, Jiji, Kikolo, Socia, Praça Digital) e retalhistas locais "
                "por categoria (supermercados, construção, eléctrico, IT, móveis, "
                "auto, farmácias, eletrodomésticos, papelarias, agricultura, EPI). "
                "Selecciona o preço mediano entre ofertas válidas. Para serviços e "
                "mão-de-obra, combina pesquisa com referências setoriais quando o "
                "marketplace não devolve preço."
            ),
            "lines": transparency,
            "totals": {
                "capex": format(
                    sum(
                        i.total_amount
                        for i in created
                        if i.item_type == CostItemType.CAPEX
                    ),
                    "f",
                ),
                "opex": format(
                    sum(
                        i.total_amount
                        for i in created
                        if i.item_type == CostItemType.OPEX
                    ),
                    "f",
                ),
                "grand_total": format(total, "f"),
            },
            "verification_hash": verification_hash,
            "verify_url": verify_url,
            "next_steps": [
                "Rever o documento de transparência (preço + fonte por item)",
                "Aprovar o orçamento se estiver conforme",
                "Calcular demonstrações / indicadores na tab Análise",
                "Gerar o relatório final do projecto",
            ],
        }

        return {
            "items": [to_cost_item_output(i) for i in created],
            "items_count": len(created),
            "budget": to_budget_output(budget, items_count=len(created)),
            "proforma": proforma_out,
            "transparency_document": transparency_doc,
            "scraping_job_id": str(job.id),
            "sources_used": sorted(sources_used),
        }

    @staticmethod
    def _apply_item_overrides(
        catalog_items: list[CatalogItem],
        item_overrides: list[dict] | None,
    ) -> list[CatalogItem]:
        """Aplica seleção e quantidades enviadas pelo modal de ingestão."""
        if not item_overrides:
            return catalog_items

        by_key = {row.get("key"): row for row in item_overrides if row.get("key")}
        if not by_key:
            return catalog_items

        selected: list[CatalogItem] = []
        for item in catalog_items:
            ov = by_key.get(item.key)
            if ov is None:
                continue
            if ov.get("include") is False:
                continue
            qty_raw = ov.get("quantity", item.quantity)
            qty = Decimal(str(qty_raw))
            if qty <= 0:
                continue
            selected.append(replace(item, quantity=qty))
        return selected

    @staticmethod
    def _lookup_cost_db_products(
        query: str,
        *,
        cost_db_rows: list[dict],
        currency: str,
        country: str,
    ) -> list[ScrapedProduct]:
        if not cost_db_rows:
            return []
        tokens = [t.strip(".,;:/()").lower() for t in query.split() if len(t.strip(".,;:/()")) >= 3]
        if not tokens:
            return []

        scored: list[tuple[int, ScrapedProduct]] = []
        for row in cost_db_rows:
            name = str(row.get("product_name") or "").strip()
            code = str(row.get("product_code") or "").strip()
            hay = f"{name} {code}".lower()
            hits = sum(1 for t in tokens if t in hay)
            if hits <= 0:
                continue
            raw_price = Decimal(str(row.get("price") or 0))
            if raw_price <= 0:
                continue
            src_ccy = str(row.get("currency") or "AOA").upper()
            converted = convert_scraped_price(raw_price, src_ccy, currency)
            if converted is None or converted <= 0:
                continue
            prov = str(row.get("province") or country)
            supplier = str(row.get("supplier_name") or "Africa Cost DB")
            scored.append(
                (
                    hits,
                    ScrapedProduct(
                        product_name=name or code,
                        price=converted.quantize(Decimal("0.01")),
                        currency=currency,
                        product_url=None,
                        source="africa_cost_db",
                        supplier_name=f"{supplier} ({prov})",
                    ),
                )
            )
        if not scored:
            return []
        max_hits = max(s for s, _ in scored)
        return [p for s, p in scored if s == max_hits][:8]

    def _resolve_price(
        self,
        catalog_item: CatalogItem,
        sources: list[str],
        *,
        currency: str,
        country: str = "AO",
        cost_db_rows: list[dict] | None = None,
        deadline_ts: float | None = None,
    ) -> dict:
        products: list[ScrapedProduct] = []
        ref_converted = convert_scraped_price(
            catalog_item.reference_price, "AOA", currency
        )
        fx_origin = "AOA" if currency.upper() != "AOA" else None

        # reference puro: converte referência AOA para a moeda do projecto sem bloquear em scrapers
        if catalog_item.pricing_mode == "reference" and ref_converted is not None:
            return {
                "unit_price": ref_converted,
                "source": "referencia_sectorial",
                "source_url": None,
                "supplier_name": f"Referência setorial ({currency})",
                "product_name": catalog_item.description,
                "selection_method": "sector_reference",
                "price_origin_tier": "sector_benchmark_reference",
                "price_valid_as_of": MARKET_BOARD_VALID_AS_OF,
                "fx_converted_from": fx_origin,
                "from_scrape": False,
                "candidates": [],
                "raw_products": [],
                "reference_note": catalog_item.reference_note,
            }

        # Para projectos fora de Angola, priorizar Africa Cost DB regional antes do board estático de Angola
        if country.upper() != "AO" and cost_db_rows and catalog_item.pricing_mode in ("scrape", "hybrid"):
            products = self._lookup_cost_db_products(
                catalog_item.search_query,
                cost_db_rows=cost_db_rows,
                currency=currency,
                country=country,
            )

        within_deadline = deadline_ts is None or time.monotonic() < deadline_ts
        if not products and within_deadline and catalog_item.pricing_mode in ("scrape", "hybrid"):
            products = self._orchestrator.search(
                catalog_item.search_query,
                sources,
                currency=currency,
                country=country,
                stop_after=6,
                include_slow_remote=True,
                use_market_board=(not bool(cost_db_rows)),
            )

        # SSoT: consultar Africa Cost Intelligence DB antes do board estático se o scrape não encontrou
        if not products and cost_db_rows:
            products = self._lookup_cost_db_products(
                catalog_item.search_query,
                cost_db_rows=cost_db_rows,
                currency=currency,
                country=country,
            )

        # Garantir fallback directo à tabela de mercado convertida para `currency` se ainda vazio
        if not products:
            products = lookup_market_board(
                catalog_item.search_query, currency=currency
            )

        # P2: Protecção contra outliers extremos face à referência sectorial convertida
        if products and ref_converted is not None and ref_converted > 0:
            low_bound = ref_converted * Decimal("0.15")
            high_bound = ref_converted * Decimal("6.0")
            bounded = [p for p in products if low_bound <= p.price <= high_bound]
            if bounded:
                products = bounded

        candidates = [
            {
                "source": p.source,
                "product_name": p.product_name,
                "supplier_name": p.supplier_name,
                "price": format(p.price, "f"),
                "url": p.product_url,
            }
            for p in products[:12]
        ]

        if products:
            prices = sorted(p.price for p in products)
            chosen_price = median(prices)
            best = min(products, key=lambda p: abs(p.price - chosen_price))
            if best.source == "africa_cost_db":
                return {
                    "unit_price": Decimal(best.price).quantize(Decimal("0.01")),
                    "source": "africa_cost_db",
                    "source_url": None,
                    "supplier_name": best.supplier_name,
                    "product_name": best.product_name,
                    "selection_method": "africa_cost_db",
                    "price_origin_tier": "africa_cost_db",
                    "price_valid_as_of": None,
                    "fx_converted_from": fx_origin,
                    "from_scrape": False,
                    "candidates": candidates,
                    "raw_products": products,
                }
            board_offers = lookup_market_board(
                catalog_item.search_query, currency=currency
            )
            board_codes = {p.source for p in board_offers}
            is_board_fallback = (
                best.source in board_codes and len(products) <= len(board_codes) + 1
            )
            method = "angolan_market_board" if is_board_fallback else "median_closest_offer"
            return {
                "unit_price": Decimal(best.price).quantize(Decimal("0.01")),
                "source": best.source,
                "source_url": best.product_url,
                "supplier_name": best.supplier_name,
                "product_name": best.product_name,
                "selection_method": method,
                "price_origin_tier": (
                    "market_board_reference" if is_board_fallback else "live_scrape"
                ),
                "price_valid_as_of": (
                    MARKET_BOARD_VALID_AS_OF if is_board_fallback else None
                ),
                "fx_converted_from": (
                    fx_origin if is_board_fallback else None
                ),
                "from_scrape": not is_board_fallback,
                "candidates": candidates,
                "raw_products": products,
            }

        if ref_converted is not None:
            return {
                "unit_price": ref_converted,
                "source": "referencia_sectorial",
                "source_url": None,
                "supplier_name": f"Referência setorial ({currency})",
                "product_name": catalog_item.description,
                "selection_method": "sector_reference",
                "price_origin_tier": "sector_benchmark_reference",
                "price_valid_as_of": MARKET_BOARD_VALID_AS_OF,
                "fx_converted_from": fx_origin,
                "from_scrape": False,
                "candidates": candidates,
                "raw_products": [],
                "reference_note": catalog_item.reference_note,
            }

        raise ValidationError(
            f"Sem preço encontrado para «{catalog_item.description}» "
            f"(pesquisa: {catalog_item.search_query})."
        )
