"""Casos de uso do Chat Analítico EAC/WBS: Conversar, Precificar via Scraping/APIs, Commit & Exportar ERP."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import BytesIO
from statistics import median
import time
from typing import Any
from uuid import UUID

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from app.application.interfaces.hash_service import IHashService
from app.application.interfaces.qr_code_service import IQRCodeService
from app.application.services import fx_service as _fx
from app.application.services.cost_item_hash_builder import CostItemHashBuilder
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.wbs_inventory_chat_service import (
    WbsInventoryChatService,
    summarize_wbs,
)
from app.application.use_cases.ingestion.auto_ingestion import RunAutoIngestionUseCase
from app.application.use_cases.ingestion.mappers import (
    label_for_price_source,
    to_budget_output,
    to_cost_item_output,
)
from app.config import Config
from app.domain.catalog.angolan_market_price_board import (
    MARKET_BOARD_VALID_AS_OF,
    lookup_market_board,
)
from app.domain.catalog.angolan_retail_suppliers import (
    GENERAL_MARKETPLACE_CODES,
    resolve_sources_for_item,
)
from app.domain.catalog.cost_intelligence_seed import PROVINCE_LOGISTICS_FACTORS
from app.domain.enums.audit_action import AuditAction
from app.domain.enums.audit_entity_type import AuditEntityType
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.data_source import DataSource
from app.domain.enums.scraping_job_status import ScrapingJobStatus
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.repositories.analysis_repository import IFinancialAssumptionsRepository
from app.domain.repositories.audit_trail_repository import IAuditTrailRepository
from app.domain.repositories.budget_repository import IBudgetRepository
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.repositories.scraping_repository import IScrapingRepository
from app.infrastructure.scraping.http_utils import convert_scraped_price
from app.infrastructure.scraping.scraping_orchestrator import ScrapingOrchestrator


def _build_cost_db_rows(
    cost_db: IConnectCostRepository | None,
    *,
    country_code: str,
    currency: str,
) -> list[dict]:
    if cost_db is None:
        return []
    try:
        rows = list(cost_db.list_prices(country_code=country_code))
        present = {str(r.get("product_code") or "") for r in rows}
        all_prods = cost_db.list_products()
        if all_prods:
            reg_m = next(
                (v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == country_code.upper()),
                PROVINCE_LOGISTICS_FACTORS["AO:Luanda"],
            )
            for prod in all_prods:
                p_code = str(prod.get("product_code") or "")
                if not p_code or p_code in present:
                    continue
                mult = reg_m["wage_factor"] if prod.get("category") == "labor" else reg_m["factor"]
                px_aoa = float(prod.get("base_price_aoa") or 0.0) * float(mult)
                if px_aoa <= 0:
                    continue
                px_ccy = _fx.convert_amount(px_aoa, "AOA", currency)
                rows.append(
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
        return rows
    except Exception:
        return []


class ConverseWbsInventoryUseCase:
    """Gera e refina a Estrutura Analítica de Custos & Produtos (CAP/OPE/PRD) via chat."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        chat_service: WbsInventoryChatService,
    ) -> None:
        self._ctx = context_resolver
        self._chat = chat_service

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        message: str = "",
        current_items: list[dict[str, Any]] | None = None,
        blueprint_key: str | None = None,
        language: str = "pt",
    ) -> dict[str, Any]:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_read(ctx)
        return self._chat.converse(
            project=ctx.project,
            message=message,
            current_items=current_items,
            blueprint_key=blueprint_key,
            language=language,
        )


class PriceWbsInventoryUseCase:
    """Precifica em lote a inventariação EAC/WBS via Scraping, Africa Cost DB, Market Board & APIs FX."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        orchestrator: ScrapingOrchestrator,
        scraping_repository: IScrapingRepository,
        connect_cost_repository: IConnectCostRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._orchestrator = orchestrator
        self._scraping = scraping_repository
        self._cost_db = connect_cost_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        items: list[dict[str, Any]],
        sources: list[str] | None = None,
        use_live_scraping: bool = True,
    ) -> dict[str, Any]:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)
        if not items:
            raise ValidationError("Lista EAC/WBS vazia para precificação.")

        country = ctx.project.country.value
        currency = ctx.project.currency.value
        cost_db_rows = _build_cost_db_rows(self._cost_db, country_code=country, currency=currency)

        active_rows = self._scraping.get_active_sources()
        self._orchestrator.register_dynamic_sources(active_rows)
        available = {s["code"] for s in active_rows}
        impl = set(self._orchestrator.available_sources())
        usable = (available & impl) if available else impl
        country_sources = [
            s["code"]
            for s in active_rows
            if str(s.get("country") or "AO").upper() in (country.upper(), "SADC") and s["code"] in usable
        ]
        global_selected = [s for s in sources if s in impl][:10] if sources else None

        reg_m = next(
            (v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == country.upper()),
            PROVINCE_LOGISTICS_FACTORS["AO:Luanda"],
        )
        # Orçamento temporal curto para não estourar serverless em listas 100+ itens
        deadline_ts = time.monotonic() + (18.0 if use_live_scraping else 0.0)
        sources_consulted: set[str] = set()
        scrape_queries_done = 0

        def _price_single(idx: int, raw: dict[str, Any]) -> tuple[int, dict[str, Any]]:
            row = dict(raw)
            if row.get("selected") is False:
                return idx, row

            qty = max(0.0, float(row.get("quantity") or 0.0))
            query = str(row.get("search_query") or row.get("description") or "").strip()
            p_mode = str(row.get("pricing_mode") or "hybrid").lower()
            ref_aoa = Decimal(str(row.get("reference_price_aoa") or 0.0))
            if ref_aoa > 0:
                is_hr = "recursos humanos" in str(row.get("section_title") or "").lower() or "pessoal" in str(row.get("category") or "").lower()
                mult = Decimal(str(reg_m["wage_factor"] if is_hr else reg_m["factor"]))
                ref_converted = convert_scraped_price(ref_aoa * mult, "AOA", currency)
            else:
                ref_converted = None

            offers = []
            # 1) Referências puras (licenças, RH, tarifas energia, serviços B2B) usam factor país + FX sem bloquear em scrapers
            if p_mode != "reference" and row.get("item_kind") != "product":
                # 2) Africa Cost DB (BD regional)
                if cost_db_rows and query:
                    offers = RunAutoIngestionUseCase._lookup_cost_db_products(
                        query,
                        cost_db_rows=cost_db_rows,
                        currency=currency,
                        country=country,
                    )
                # 3) Live Scraping (limitado pelo deadline e quota de chamadas remotas para não lentificar >18s)
                if (
                    not offers
                    and use_live_scraping
                    and time.monotonic() < deadline_ts
                    and query
                ):
                    item_sources = global_selected or resolve_sources_for_item(
                        str(row.get("category") or "Equipamento"),
                        available=usable,
                        max_sources=8,
                    )
                    if not global_selected and country_sources:
                        merged = list(dict.fromkeys(country_sources + item_sources))
                        item_sources = merged[:8]
                    if not item_sources:
                        item_sources = [s for s in GENERAL_MARKETPLACE_CODES if s in impl][:4]
                    sources_consulted.update(item_sources)
                    offers = self._orchestrator.search(
                        query,
                        item_sources,
                        currency=currency,
                        country=country,
                        stop_after=4,
                        include_slow_remote=False,
                        use_market_board=(not bool(cost_db_rows)),
                    )
                # 4) Board angolano convertido se vazio
                if not offers and query:
                    offers = lookup_market_board(query, currency=currency)

            # Protecção contra outliers face à referência setorial
            if offers and ref_converted is not None and ref_converted > 0:
                lo, hi = ref_converted * Decimal("0.15"), ref_converted * Decimal("6.0")
                bounded = [p for p in offers if lo <= p.price <= hi]
                if bounded:
                    offers = bounded

            if offers:
                med = median(sorted(p.price for p in offers))
                best = min(offers, key=lambda p: abs(p.price - med))
                unit_p = float(Decimal(best.price).quantize(Decimal("0.01")))
                src_code = best.source
                src_label = label_for_price_source(src_code, supplier_name=best.supplier_name)
                src_url = best.product_url
                supp_name = best.supplier_name
                conf = "high" if src_code == "africa_cost_db" or bool(src_url) else "medium"
                sources_consulted.add(src_code)
            elif ref_converted is not None and ref_converted > 0:
                unit_p = float(Decimal(ref_converted).quantize(Decimal("0.01")))
                src_code = "referencia_sectorial"
                src_label = f"Referência SADC/{country} ({MARKET_BOARD_VALID_AS_OF})"
                src_url = None
                supp_name = f"Benchmark Setorial {country} ({currency})"
                conf = "estimated"
                sources_consulted.add(src_code)
            else:
                unit_p = float(row.get("unit_price") or 0.0)
                src_code = "manual"
                src_label = "Valor Manual"
                src_url = None
                supp_name = None
                conf = "estimated"

            row["unit_price"] = round(unit_p, 2)
            row["total_price"] = round(unit_p * qty, 2)
            row["price_source"] = src_code
            row["price_source_label"] = src_label
            row["source_url"] = src_url
            row["supplier_name"] = supp_name
            row["confidence"] = conf
            return idx, row

        priced_by_idx: dict[int, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            for idx_res, row_res in pool.map(lambda pair: _price_single(*pair), enumerate(items)):
                priced_by_idx[idx_res] = row_res

        priced_items = [priced_by_idx[i] for i in range(len(items))]
        summary = summarize_wbs(priced_items)

        # Registar job de scraping sintético para rastreabilidade no separador Fontes
        try:
            job = self._scraping.create_job(
                project_id=project_id,
                search_query=f"wbs-analytic:{ctx.project.sector.value} ({summary['selected_items']} itens)",
                sources=sorted(sources_consulted)[:12] or ["africa_cost_db", "referencia_sectorial"],
                created_by=actor_id,
            )
            self._scraping.update_job_status(
                job.id,
                status=ScrapingJobStatus.COMPLETED,
                results_count=summary["priced_count"],
            )
            job_id_str = str(job.id)
        except Exception:
            job_id_str = None

        return {
            "currency": currency,
            "country": country,
            "items": priced_items,
            "summary": summary,
            "sources_consulted": sorted(sources_consulted),
            "scraping_job_id": job_id_str,
        }


class CommitWbsInventoryUseCase:
    """Transfere EAC/WBS precificada para CAPEX/OPEX (`cost_items`), Receitas (`revenue_streams`) e Orçamento."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        budget_repository: IBudgetRepository,
        audit_trail_repository: IAuditTrailRepository,
        hash_builder: CostItemHashBuilder,
        hash_service: IHashService,
        qr_service: IQRCodeService,
        config: Config,
        assumptions_repository: IFinancialAssumptionsRepository,
        project_repository: IProjectRepository | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._budgets = budget_repository
        self._audit = audit_trail_repository
        self._hash_builder = hash_builder
        self._hash = hash_service
        self._qr = qr_service
        self._config = config
        self._assumptions_repo = assumptions_repository
        self._projects = project_repository

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        items: list[dict[str, Any]],
        replace_existing: bool = True,
        generate_budget: bool = True,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        ctx = self._ctx.resolve(actor_id, project_id)
        self._ctx.require_ingest(ctx)

        selected = [dict(r) for r in items if isinstance(r, dict) and r.get("selected", True)]
        if not selected:
            raise ValidationError("Seleccione pelo menos um item da EAC/WBS para transferir.")

        cost_rows = [r for r in selected if r.get("item_kind") in ("capex", "opex")]
        product_rows = [r for r in selected if r.get("item_kind") == "product"]

        existing = self._items.find_by_project(project_id)
        if replace_existing and existing:
            if hasattr(self._budgets, "delete_by_project"):
                self._budgets.delete_by_project(project_id)
            if self._projects is not None and hasattr(self._projects, "set_has_approved_budget"):
                self._projects.set_has_approved_budget(project_id, False)
            if hasattr(self._items, "delete"):
                for old in existing:
                    self._items.delete(old.id)

        created_items = []
        for row in cost_rows:
            itype = CostItemType(str(row["item_kind"]))
            category = str(row.get("category") or row.get("section_title") or "Geral")[:100]
            code = str(row.get("code") or "").strip()
            raw_desc = str(row.get("description") or "").strip()
            description = f"[{code}] {raw_desc}" if code and not raw_desc.startswith(f"[{code}]") else raw_desc
            qty = Decimal(str(row.get("quantity") or 1)).quantize(Decimal("0.0001"))
            unit = str(row.get("unit") or "un")[:30]
            unit_price = Decimal(str(row.get("unit_price") or 0)).quantize(Decimal("0.01"))
            src_code = str(row.get("price_source") or "referencia_sectorial")
            from_scrape = src_code not in ("referencia_sectorial", "manual", "africa_cost_db")
            data_source = DataSource.SCRAPING if from_scrape else DataSource.MANUAL
            supp_name = row.get("supplier_name") or row.get("price_source_label")
            meta = {
                "wbs_analytic": True,
                "wbs_code": code,
                "section_code": row.get("section_code"),
                "section_title": row.get("section_title"),
                "cost_center": row.get("cost_center") or "CC-01",
                "cost_group": f"{row.get('section_code', '')} - {row.get('section_title', '')}".strip(" -"),
                "asset_class": row.get("asset_class") if itype == CostItemType.CAPEX else None,
                "price_source": src_code,
                "source_display": row.get("price_source_label") or supp_name or src_code,
                "price_source_url": row.get("source_url"),
                "confidence": row.get("confidence"),
            }
            dhash = self._hash_builder.build_hash(
                project_id=project_id,
                item_type=itype,
                category=category,
                description=description,
                quantity=qty,
                unit=unit,
                unit_price=unit_price,
                source=data_source,
                supplier_name=supp_name,
            )
            created = self._items.create(
                project_id=project_id,
                item_type=itype,
                category=category,
                description=description,
                quantity=qty,
                unit=unit,
                unit_price=unit_price,
                currency=ctx.project.currency,
                source=data_source,
                data_hash=dhash,
                supplier_name=supp_name,
                supplier_nif=None,
                supplier_url=row.get("source_url"),
                scraping_result_id=None,
                metadata=meta,
                created_by=actor_id,
            )
            created_items.append(created)

        budget_out = None
        if generate_budget and created_items:
            verification_hash = self._hash.hash_chain(*[i.data_hash for i in created_items])
            budget_number = self._budgets.next_budget_number()
            total = sum((i.total_amount for i in created_items), Decimal("0"))
            verify_url = f"{self._config.FRONTEND_BASE_URL}/verify/budget/{verification_hash}"
            qr = self._qr.generate(verify_url)
            budget = self._budgets.create_budget(
                project_id=project_id,
                budget_number=budget_number,
                title=f"Orçamento EAC/WBS — {ctx.project.name}",
                total_amount=total,
                currency=ctx.project.currency.value,
                verification_hash=verification_hash,
                qr_code_data=qr.data,
                qr_code_image=qr.image_base64,
                created_by=actor_id,
                items=[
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
                        "line_order": idx,
                    }
                    for idx, item in enumerate(created_items)
                ],
            )
            budget_out = to_budget_output(budget, items_count=len(created_items))

        # Injectar Produtos Comerciais (PRD-*) como `revenue_streams` em saved assumptions
        revenue_streams = []
        annual_rev_total = Decimal("0")
        for pr in product_rows:
            vol = Decimal(str(pr.get("quantity") or 0))
            uprice = Decimal(str(pr.get("unit_price") or 0))
            amt = (vol * uprice).quantize(Decimal("0.01"))
            annual_rev_total += amt
            revenue_streams.append(
                {
                    "code": str(pr.get("code") or ""),
                    "name": str(pr.get("description") or ""),
                    "category": str(pr.get("category") or "Receita Comercial"),
                    "unit": str(pr.get("unit") or "un"),
                    "volume": str(vol),
                    "unit_price": str(uprice),
                    "annual_amount": str(amt),
                    "enabled": True,
                    "wbs_source": True,
                }
            )

        if revenue_streams or created_items:
            saved = dict(self._assumptions_repo.find_by_project(project_id) or {})
            if revenue_streams:
                saved["revenue_streams"] = revenue_streams
                if annual_rev_total > 0:
                    saved["annual_revenue_year1"] = str(annual_rev_total)
            capex_sum = sum((i.total_amount for i in created_items if i.item_type == CostItemType.CAPEX), Decimal("0"))
            opex_sum = sum((i.total_amount for i in created_items if i.item_type == CostItemType.OPEX), Decimal("0"))
            if capex_sum > 0:
                saved["capex_total"] = str(capex_sum)
            if opex_sum > 0:
                saved["opex_annual"] = str(opex_sum)
            self._assumptions_repo.upsert(project_id, saved, updated_by=actor_id)

        self._audit.create(
            project_id=project_id,
            entity_type=AuditEntityType.COST_ITEM,
            entity_id=created_items[0].id if created_items else project_id,
            action=AuditAction.IMPORTED,
            actor_id=actor_id,
            data_hash=self._hash.hash_dict(
                {"cost_items": len(created_items), "revenue_streams": len(revenue_streams)}
            ),
            ip_address=ip_address,
            metadata={"wbs_analytic_commit": True, "cost_items": len(created_items), "products": len(revenue_streams)},
        )

        return {
            "committed_cost_items": len(created_items),
            "committed_products": len(revenue_streams),
            "annual_revenue_year1": format(annual_rev_total, "f"),
            "capex_total": format(
                sum((i.total_amount for i in created_items if i.item_type == CostItemType.CAPEX), Decimal("0")), "f"
            ),
            "opex_total": format(
                sum((i.total_amount for i in created_items if i.item_type == CostItemType.OPEX), Decimal("0")), "f"
            ),
            "items": [to_cost_item_output(i) for i in created_items],
            "budget": budget_out,
        }


def build_wbs_erp_export_xlsx(
    *,
    project_name: str,
    currency: str,
    items: list[dict[str, Any]],
) -> bytes:
    """Exporta a Estrutura Analítica EAC/WBS codificada (SAP/Odoo/Dynamics) em Excel multi-folha."""
    wb = Workbook()
    navy_fill = PatternFill(start_color="0B2265", end_color="0B2265", fill_type="solid")
    sub_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    hdr_font = Font(color="FFFFFF", bold=True)
    bold_font = Font(bold=True)

    summary = summarize_wbs(items)
    ws_sum = wb.active
    ws_sum.title = "Resumo EAC"
    ws_sum.append(["Estrutura Analítica de Custos & Receitas (EAC / WBS)", project_name, currency])
    ws_sum.append(["Bloco", "N.º Linhas", f"Subtotal ({currency})"])
    ws_sum.append(["CAPEX — Investimento Inicial (CAP-*)", summary["capex_count"], summary["capex_total"]])
    ws_sum.append(["OPEX — Custos Operacionais Anuais (OPE-*)", summary["opex_count"], summary["opex_total"]])
    ws_sum.append(["Produtos Comerciais — Receitas Ano 1 (PRD-*)", summary["product_count"], summary["revenue_total"]])
    for col in range(1, 4):
        ws_sum.cell(row=2, column=col).fill = navy_fill
        ws_sum.cell(row=2, column=col).font = hdr_font
        ws_sum.column_dimensions[get_column_letter(col)].width = 36

    sheets = [
        ("CAPEX (CAP)", "capex"),
        ("OPEX (OPE)", "opex"),
        ("Produtos (PRD)", "product"),
    ]
    headers = [
        "Código",
        "Pacote WBS",
        "Grupo",
        "Descrição",
        "Unidade",
        "Quantidade",
        f"Preço Unitário ({currency})",
        f"Total ({currency})",
        "Fonte Cotação",
        "Centro Custo",
        "Classe Activo",
    ]
    for title, kind in sheets:
        ws = wb.create_sheet(title=title)
        ws.append(headers)
        for idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=idx)
            cell.fill = navy_fill
            cell.font = hdr_font
            ws.column_dimensions[get_column_letter(idx)].width = 18 if idx not in (3, 4, 9) else 32
        rows = [r for r in items if r.get("selected", True) and r.get("item_kind") == kind]
        from app.infrastructure.security.input_sanitizers import sanitize_spreadsheet_cell

        for r in rows:
            ws.append(
                [
                    sanitize_spreadsheet_cell(r.get("code", "")),
                    sanitize_spreadsheet_cell(r.get("section_code", "")),
                    sanitize_spreadsheet_cell(r.get("section_title", "")),
                    sanitize_spreadsheet_cell(r.get("description", "")),
                    sanitize_spreadsheet_cell(r.get("unit", "")),
                    float(r.get("quantity") or 0),
                    float(r.get("unit_price") or 0),
                    float(r.get("total_price") or 0),
                    sanitize_spreadsheet_cell(r.get("price_source_label") or r.get("price_source") or ""),
                    sanitize_spreadsheet_cell(r.get("cost_center") or ""),
                    sanitize_spreadsheet_cell(r.get("asset_class") or ""),
                ]
            )
        tot_row = ws.max_row + 1
        ws.append(["", "", "", "SUBTOTAL", "", "", "", sum(float(r.get("total_price") or 0) for r in rows), "", "", ""])
        for idx in range(1, len(headers) + 1):
            c = ws.cell(row=tot_row, column=idx)
            c.fill = sub_fill
            c.font = bold_font

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
