from decimal import Decimal, InvalidOperation

from app.domain.catalog.sector_drivers import compute_operational_projections
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.entities.cost_item import CostItem
from app.domain.entities.project import Project
from app.domain.enums.cost_item_type import CostItemType
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions


def _as_decimal(value, default: str = "0") -> Decimal:
    """Converte qualquer valor numérico/string para Decimal de forma segura."""
    if value is None:
        return Decimal(default)
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


class AnalysisContextBuilder:
    """Constrói pressupostos e investimento a partir do projecto e custos."""

    def build_assumptions(
        self,
        project: Project,
        cost_items: list[CostItem],
        overrides: dict | None = None,
        saved: dict | None = None,
    ) -> FinancialAssumptions:
        capex_total = sum(
            (_as_decimal(i.total_amount) for i in cost_items if i.item_type == CostItemType.CAPEX),
            Decimal("0"),
        )
        opex_annual = sum(
            (_as_decimal(i.total_amount) for i in cost_items if i.item_type == CostItemType.OPEX),
            Decimal("0"),
        )

        override_keys = set(overrides.keys()) if isinstance(overrides, dict) else set()

        base_data: dict = {}
        if isinstance(saved, dict):
            base_data.update(saved)
        if isinstance(overrides, dict):
            base_data.update(overrides)

        # Single Source of Truth: itens CAPEX/OPEX validados prevalecem sobre cache obsoleto em `saved`
        if "capex_total" not in override_keys and capex_total > 0:
            base_data["capex_total"] = str(capex_total)

        op_drivers = base_data.get("operational_drivers")
        sector_val = project.sector.value if hasattr(project.sector, "value") else str(project.sector)
        if isinstance(op_drivers, dict) and op_drivers:
            driver_errors = SectorTemplateRegistry.validate_drivers(sector_val, op_drivers)
            if driver_errors:
                raise ValidationError("; ".join(driver_errors))
            base_data["sector"] = sector_val
        proj_calc = compute_operational_projections(sector_val, op_drivers)
        raw_streams = base_data.get("revenue_streams")
        if not isinstance(raw_streams, list) and isinstance(op_drivers, dict):
            raw_streams = op_drivers.get("revenue_streams")
        streams_rev_total = Decimal("0")
        if isinstance(raw_streams, list) and raw_streams:
            for st in raw_streams:
                if not isinstance(st, dict):
                    continue
                if st.get("enabled", True) is False:
                    continue
                if str(st.get("regulatory_status") or "allowed").lower().strip() == "excluded_by_regulation":
                    continue
                raw_amt = st.get("annual_amount")
                if raw_amt in (None, ""):
                    vol_d = _as_decimal(st.get("volume"), "0")
                    up_d = _as_decimal(st.get("unit_price"), "0")
                    amt_d = vol_d * up_d
                else:
                    amt_d = _as_decimal(raw_amt, "0")
                if amt_d > 0:
                    streams_rev_total += amt_d

        raw_opex_bd = base_data.get("opex_breakdown")
        opex_bd_total = Decimal("0")
        if isinstance(raw_opex_bd, list) and raw_opex_bd:
            for ob in raw_opex_bd:
                if isinstance(ob, dict):
                    val_ob = _as_decimal(ob.get("annual_amount"), "0")
                    if val_ob > 0:
                        opex_bd_total += val_ob

        if "annual_revenue_year1" not in override_keys and streams_rev_total > 0:
            base_data["annual_revenue_year1"] = str(streams_rev_total)
        elif proj_calc is not None and "annual_revenue_year1" not in override_keys:
            base_data["annual_revenue_year1"] = str(proj_calc.annual_revenue_year1)

        if "opex_annual" not in override_keys:
            if opex_annual > 0:
                base_data["opex_annual"] = str(opex_annual)
            elif opex_bd_total > 0:
                base_data["opex_annual"] = str(opex_bd_total)
            elif proj_calc is not None and proj_calc.opex_annual > 0:
                base_data["opex_annual"] = str(proj_calc.opex_annual)

        if "annual_revenue_year1" not in base_data:
            investment = self.resolve_investment_decimal(project, cost_items, base_data)
            base_data["annual_revenue_year1"] = str(
                investment * Decimal("1.5") if investment > 0 else Decimal("1000000")
            )

        if "capex_total" not in base_data and capex_total > 0:
            base_data["capex_total"] = str(capex_total)
        if "opex_annual" not in base_data and opex_annual > 0:
            base_data["opex_annual"] = str(opex_annual)

        if project.discount_rate is not None and "discount_rate" not in base_data:
            base_data["discount_rate"] = str(project.discount_rate)

        raw_country = getattr(project, "country", None) or "AO"
        country_val = raw_country.value if hasattr(raw_country, "value") else str(raw_country)
        base_data["country"] = country_val
        base_data.setdefault("sector", sector_val)
        if "tax_rate" not in base_data or base_data.get("tax_rate") in (None, ""):
            from app.domain.catalog.country_packs import get_country_pack

            base_data["tax_rate"] = str(get_country_pack(country_val)["corporate_tax_rate_pct"])
        if "project_mode" not in base_data:
            base_data["project_mode"] = getattr(project, "project_mode", None) or "greenfield"

        raw_legal = base_data.get("use_legal_depreciation_table")
        use_legal = raw_legal if isinstance(raw_legal, bool) else str(raw_legal or "").strip().lower() in ("true", "1", "yes", "sim")
        if use_legal:
            from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule

            salv_pct = float(_as_decimal(base_data.get("salvage_value_pct"), "10"))
            constr_y = int(base_data.get("construction_years") or 0)
            dep_y = int(base_data.get("depreciation_years") or 5)
            sched = compute_legal_depreciation_schedule(
                cost_items,
                horizon_years=project.project_horizon_years,
                construction_years=constr_y,
                salvage_value_pct=salv_pct,
                fallback_capex=float(capex_total or getattr(project, "investment_amount", 0) or 0),
                fallback_depreciation_years=dep_y,
                country=country_val,
            )
            base_data["legal_depreciation_series"] = sched["annual_series_base"]
            if "depreciation_years" not in override_keys and sched["weighted_useful_life_years"] > 0:
                base_data["depreciation_years"] = max(1, round(sched["weighted_useful_life_years"]))
        else:
            # Limpa série legal obsoleta se o modo legal foi desligado
            base_data.pop("legal_depreciation_series", None)
            was_legal = bool(
                isinstance(saved, dict)
                and (
                    saved.get("use_legal_depreciation_table") is True
                    or str(saved.get("use_legal_depreciation_table") or "").strip().lower() in ("true", "1", "yes", "sim")
                )
            )
            if was_legal and "depreciation_years" not in override_keys:
                base_data["depreciation_years"] = "5"

        if "project_mode" not in base_data and getattr(project, "project_mode", None):
            base_data["project_mode"] = str(project.project_mode)

        return FinancialAssumptions.from_dict(base_data)

    def resolve_investment_decimal(
        self,
        project: Project,
        cost_items: list[CostItem],
        assumptions_data: dict | None = None,
    ) -> Decimal:
        if assumptions_data and assumptions_data.get("capex_total") not in (None, ""):
            return _as_decimal(assumptions_data["capex_total"])

        capex_total = sum(
            (_as_decimal(i.total_amount) for i in cost_items if i.item_type == CostItemType.CAPEX),
            Decimal("0"),
        )
        if capex_total > 0:
            return capex_total
        return _as_decimal(getattr(project, "investment_amount", 0))

    def resolve_investment(
        self,
        project: Project,
        cost_items: list[CostItem],
        assumptions_data: dict | None = None,
    ) -> float:
        """Retorna float para os motores financeiros (VPL/TIR/Monte Carlo)."""
        return float(self.resolve_investment_decimal(project, cost_items, assumptions_data))
