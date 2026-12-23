"""Conectores universais ERP/CRM (VFTA-DQ-001)."""

from app.infrastructure.erp.connectors.base_connector import (
    BaseErpCrmConnector,
    ErpConnectorError,
    safe_erp_get_json,
)
from app.infrastructure.erp.connectors.contabiliza_connector import (
    ALLOWED_CONTABILIZA_WEBHOOK_EVENTS,
    MIN_K_ANONYMITY,
    ContabilizaConnector,
    normalize_financial_pack,
    normalize_hr_pack_aggregated,
    normalize_sales_pack_prices,
    normalize_valuation_inputs,
    verify_contabiliza_webhook_signature,
)

__all__ = [
    "ALLOWED_CONTABILIZA_WEBHOOK_EVENTS",
    "BaseErpCrmConnector",
    "ContabilizaConnector",
    "ErpConnectorError",
    "MIN_K_ANONYMITY",
    "normalize_financial_pack",
    "normalize_hr_pack_aggregated",
    "normalize_sales_pack_prices",
    "normalize_valuation_inputs",
    "safe_erp_get_json",
    "verify_contabiliza_webhook_signature",
]
