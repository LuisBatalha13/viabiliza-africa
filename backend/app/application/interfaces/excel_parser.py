from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ExcelCostItemRow:
    item_type: str
    category: str
    description: str
    quantity: Decimal
    unit: str
    unit_price: Decimal
    supplier_name: str | None
    supplier_nif: str | None = None
    cost_center: str | None = None
    asset_class: str | None = None
    cost_group: str | None = None
    currency: str | None = None


class IExcelParser(ABC):
    """Contrato para parsing de ficheiros Excel/CSV OPEX/CAPEX."""

    MAX_ROWS: int = 1000
    MAX_FILE_BYTES: int = 4 * 1024 * 1024

    @abstractmethod
    def parse_cost_items(self, file_bytes: bytes) -> list[ExcelCostItemRow]:
        ...
