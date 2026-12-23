import sys, os
from decimal import Decimal
from uuid import UUID

sys.path.insert(0, os.getcwd())
from dotenv import load_dotenv
load_dotenv(override=False)

from app.config import Config
from app.di.container import build_container
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.report_type import ReportType

cfg = Config()
c = build_container(cfg)

pid = UUID('0733eeeb-24fd-45ec-9fc2-23f164b13f70')
u = c.user_repository.find_by_email('admin@viabiliza.africa')
p = c.project_repository.find_by_id(pid)

print(f"Project: {p.name} (ID: {p.id})")
print(f"User: {u.email} (ID: {u.id})")
print(f"Company: {p.company_name}, NIF: {p.company_tax_id}, Rep BI: {p.rep_id_number}")

# Check Cost Items
items = c.cost_item_repository.find_by_project(pid)
print(f"Cost Items count: {len(items)}")
if not items:
    print("Creating sample CAPEX cost item...")
    item = c.create_cost_item_use_case.execute(
        actor_id=u.id,
        project_id=pid,
        item_type="capex",
        category="Equipamentos",
        description="Equipamento Industrial de Processamento",
        quantity=Decimal("2"),
        unit="unidade",
        unit_price=Decimal("25000000"),
        supplier_nif="5000978702",
        supplier_name="Fornecedor Teste",
    )
    print(f"Created cost item: {getattr(item, 'id', item)}")
    items = c.cost_item_repository.find_by_project(pid)

# Check Financial Indicators
analyses = c.analysis_repository.find_by_project(pid)
print(f"Financial Analyses count: {len(analyses)}")
if not analyses:
    print("Calculating indicators...")
    c.calculate_indicators_use_case.execute(actor_id=u.id, project_id=pid)
    analyses = c.analysis_repository.find_by_project(pid)
    print(f"Calculated indicators! Latest VPL: {analyses[0].indicators.get('vpl')}")
else:
    print(f"Latest VPL: {analyses[0].indicators.get('vpl')}")

# Check Monte Carlo Simulation
mc_runs = c.monte_carlo_repository.find_by_project(pid)
print(f"Monte Carlo runs count: {len(mc_runs)}")
if not mc_runs:
    print("Running Monte Carlo simulation (1000 iterations)...")
    mc_res = c.run_monte_carlo_use_case.execute(
        actor_id=u.id,
        project_id=pid,
        iterations=1000,
    )
    print(f"Monte Carlo executed successfully! Iterations: {getattr(mc_res, 'iterations', 1000)}")

# Check Budgets
budgets = c.budget_repository.find_by_project(pid)
print(f"Budgets count: {len(budgets)}")
approved_budget = None
for b in budgets:
    print(f" - Budget #{b.budget_number} ({b.title}): status={b.status.value}, hash={b.verification_hash[:10] if b.verification_hash else 'none'}")
    if b.status.value == "approved":
        approved_budget = b

if not budgets:
    print("Generating traceable budget...")
    b_out = c.generate_budget_use_case.execute(
        actor_id=u.id,
        project_id=pid,
        title="Orçamento Base de Investimento",
    )
    b_id = getattr(b_out, "id", None) or b_out["id"]
    b_num = getattr(b_out, "budget_number", None) or b_out.get("budget_number")
    print(f"Budget created: #{b_num} (ID: {b_id})")
    print("Approving budget...")
    c.approve_budget_use_case.execute(
        actor_id=u.id,
        project_id=pid,
        budget_id=b_id if isinstance(b_id, UUID) else UUID(str(b_id)),
    )
    print("Budget approved!")
elif not approved_budget:
    print(f"Approving existing budget {budgets[0].id}...")
    c.approve_budget_use_case.execute(
        actor_id=u.id,
        project_id=pid,
        budget_id=budgets[0].id,
    )
    print("Budget approved!")

# Validate Prerequisites
from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
val = ReportPrerequisitesValidator(
    c.project_repository,
    c.cost_item_repository,
    c.budget_repository,
    c.analysis_repository,
    c.monte_carlo_repository,
)

for rtype in [ReportType.BFA, ReportType.INTERNATIONAL]:
    pending = val.collect_pending(pid, rtype, currency="AOA")
    print(f"Prerequisites for {rtype.value}: Pending items = {pending}")

# Generate BFA Report
print("\n--- Testing BFA Report Generation ---")
bfa_res = c.generate_report_use_case.execute(
    actor_id=u.id,
    project_id=pid,
    report_type="bfa",
    language="pt",
    currency="AOA",
)
print("BFA Report generated successfully!")
print(f"Report ID: {bfa_res['id']}")
print(f"File size: {bfa_res['file_size_bytes']} bytes")
print(f"Download URL: {bfa_res['download_url']}")
print(f"Verification Hash: {bfa_res['verification_hash']}")

# Generate International Report
print("\n--- Testing International Report Generation ---")
intl_res = c.generate_report_use_case.execute(
    actor_id=u.id,
    project_id=pid,
    report_type="international",
    language="pt",
    currency="AOA",
)
print("International Report generated successfully!")
print(f"Report ID: {intl_res['id']}")
print(f"File size: {intl_res['file_size_bytes']} bytes")
print(f"Download URL: {intl_res['download_url']}")

print("\nALL REPORT TESTS PASSED SUCCESSFULLY!")
