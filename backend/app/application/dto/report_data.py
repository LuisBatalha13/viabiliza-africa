from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID


@dataclass
class ReportProjectData:
    id: UUID
    name: str
    description: str | None
    company_name: str
    company_tax_id: str | None
    sector: str
    country: str
    currency: str
    investment_amount: Decimal
    horizon_years: int
    discount_rate: Decimal | None
    status: str
    owner_name: str | None = None
    company_province: str | None = None
    company_municipality: str | None = None
    company_address: str | None = None
    company_activity: str | None = None
    company_latitude: str | None = None
    company_longitude: str | None = None
    company_phone: str | None = None
    company_email: str | None = None
    rep_full_name: str | None = None
    rep_id_number: str | None = None
    rep_email: str | None = None
    rep_phone: str | None = None
    rep_role: str | None = None
    mission: str | None = None
    vision: str | None = None
    core_values: list | None = None
    swot_analysis: dict | None = None
    risk_register: list | None = None
    aipex_incentives: list | None = None
    bankable_dossier: dict | None = None
    promoter_type: str = "private_corporate"


@dataclass
class ReportDataBundle:
    """Pacote completo de dados para geração institucional de relatórios."""

    project: ReportProjectData
    cost_items: list[dict] = field(default_factory=list)
    capex_total: Decimal = Decimal("0")
    opex_total: Decimal = Decimal("0")
    budgets: list[dict] = field(default_factory=list)
    assumptions: dict | None = None
    latest_analysis: dict | None = None
    indicators: list[dict] = field(default_factory=list)
    indicators_summary: dict = field(default_factory=dict)
    cash_flows: dict = field(default_factory=dict)
    monte_carlo: dict | None = None
    sensitivity: dict | None = None
    benchmarks: list[dict] = field(default_factory=list)
    audit_trail_count: int = 0
    audit_trail_sample: list[dict] = field(default_factory=list)
    tasks_summary: dict = field(default_factory=dict)
    integrity_warnings: list[str] = field(default_factory=list)
    report_currency: str = "AOA"
    report_language: str = "pt"
    exchange_rate: float = 1.0
    verification_hash: str | None = None
    template_style: str = "classic"
    cover_model: str | None = None
    deliverable_format: str = "feasibility_study"
    bankable_diagnostics: dict = field(default_factory=dict)
    sector_kpis: list[dict] = field(default_factory=list)
    ine_import_context: dict = field(default_factory=dict)
    include_teacher_guide: bool = True
    include_editorial_photos: bool = False
    project_photos: list[dict | str] = field(default_factory=list)
