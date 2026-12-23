"""Conector oficial read-only Contabiliza → Viabiliza+Africa (VFTA-DQ-001 & Lei 22/11 APD).

Endpoints oficiais:
- GET /api/ecosystem/v1/manifest
- GET /api/ecosystem/v1/companies
- GET /api/ecosystem/v1/financial-pack?companyId={id}&year={year}
- GET /api/ecosystem/v1/valuation-inputs?companyId={id}&year={year}
- GET /api/ecosystem/v1/sales-pack?companyId={id}&year={year}&anonymized=1
- GET /api/ecosystem/v1/hr-pack?companyId={id}&year={year}&anonymized=1
"""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any
from urllib.parse import quote, urlencode

from app.infrastructure.erp.connectors.base_connector import (
    BaseErpCrmConnector,
    ErpConnectorError,
    safe_erp_get_json,
)

SOURCE_ID = "CONTABILIZA_ERP"
MIN_K_ANONYMITY = 5

ALLOWED_CONTABILIZA_WEBHOOK_EVENTS: frozenset[str] = frozenset(
    {
        "month.closed",
        "invoice.paid",
        "journal.posted",
        "cashflow.low_alert",
        "tax.deadline",
    }
)

_PII_KEYS: frozenset[str] = frozenset(
    {
        "customer",
        "customername",
        "customer_name",
        "client",
        "clientname",
        "client_name",
        "cliente",
        "buyer",
        "comprador",
        "email",
        "phone",
        "telefone",
        "nif",
        "taxid",
        "tax_id",
        "address",
        "morada",
        "iban",
        "bi",
        "employee",
        "employeename",
        "employee_name",
        "colaborador",
        "employees",
        "colaboradores",
        "funcionarios",
        "payrolllines",
        "payroll_lines",
        "individualsalaries",
        "individual_salaries",
    }
)


def _strip_pii(obj: Any) -> Any:
    """Remove recursivamente quaisquer campos pessoais (PII) conforme Lei n.º 22/11 APD."""
    if isinstance(obj, dict):
        return {
            k: _strip_pii(v)
            for k, v in obj.items()
            if str(k).lower().strip() not in _PII_KEYS
        }
    if isinstance(obj, list):
        return [_strip_pii(item) for item in obj]
    return obj


def _f(val: Any) -> float | None:
    if val is None or isinstance(val, bool) or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def payload_sha256(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def verify_contabiliza_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    secret: str | None,
) -> bool:
    """Verifica assinatura HMAC-SHA256 (`X-Contabiliza-Signature`) em tempo constante (fail-closed)."""
    if not secret or not signature_header:
        return False
    provided = signature_header.strip()
    if provided.lower().startswith("sha256="):
        provided = provided[7:].strip()
    if not provided:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body or b"", hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), provided.lower())


def normalize_financial_pack(raw: dict[str, Any]) -> dict[str, Any]:
    """Mapeia /financial-pack para Schema Canónico Viabiliza com verificação de identidade contabilística."""
    entity = raw.get("entity") if isinstance(raw.get("entity"), dict) else {}
    kpis = raw.get("kpis") if isinstance(raw.get("kpis"), dict) else {}
    statements = raw.get("statements") if isinstance(raw.get("statements"), dict) else {}
    current_stmt = statements.get("currentYear") if isinstance(statements.get("currentYear"), dict) else {}
    balanco = current_stmt.get("balanco") if isinstance(current_stmt.get("balanco"), dict) else {}

    total_assets = _f(kpis.get("totalAssets"))
    total_equity = _f(kpis.get("totalEquity"))
    total_liabilities = _f(
        kpis.get("totalLiabilities")
        if kpis.get("totalLiabilities") is not None
        else (balanco.get("totalPassivo") if isinstance(balanco, dict) else None)
    )
    balance_diff: float | None = None
    validation_status = "validated"
    quality_class = "D3"
    if total_assets is not None and total_equity is not None and total_liabilities is not None:
        balance_diff = round(total_assets - (total_equity + total_liabilities), 2)
        if abs(balance_diff) > 1.0:
            validation_status = "quarantined"
            quality_class = "D6"

    revenue = _f(kpis.get("revenue")) or 0.0
    ebitda = _f(kpis.get("ebitda")) or 0.0
    net_income = _f(kpis.get("netIncome")) or 0.0
    total_debt = _f(kpis.get("totalDebt")) or 0.0
    cash = _f(kpis.get("cashAndEquivalents")) or 0.0
    net_debt = _f(kpis.get("netDebt"))
    if net_debt is None:
        net_debt = round(total_debt - cash, 2)

    canonical = {
        "company": str(entity.get("name") or ""),
        "external_company_id": str(entity.get("companyId") or ""),
        "country_code": str(entity.get("countryCode") or "AO").upper(),
        "currency": str(entity.get("currency") or "AOA").upper(),
        "year": entity.get("year"),
        "previous_year": entity.get("previousYear"),
        "revenue": round(revenue, 2),
        "revenue_previous": _f(kpis.get("revenuePrevious")),
        "revenue_growth_pct": _f(kpis.get("revenueGrowthPct")),
        "ebitda": round(ebitda, 2),
        "ebitda_margin_pct": _f(kpis.get("ebitdaMarginPct")),
        "netIncome": round(net_income, 2),
        "net_margin_pct": _f(kpis.get("netMarginPct")),
        "assets": round(total_assets, 2) if total_assets is not None else None,
        "equity": round(total_equity, 2) if total_equity is not None else None,
        "liabilities": round(total_liabilities, 2) if total_liabilities is not None else None,
        "cash_and_equivalents": round(cash, 2),
        "total_debt": round(total_debt, 2),
        "net_debt": round(net_debt, 2),
        "working_capital": _f(kpis.get("workingCapital")),
        "current_ratio": _f(kpis.get("currentRatio")),
        "balance_identity_diff": balance_diff,
    }
    return {
        "canonical": canonical,
        "vfta_meta": {
            "source_id": SOURCE_ID,
            "pack_type": "financial_pack",
            "quality_class": quality_class,
            "validation_status": validation_status,
            "transformation_version": "1.0.0",
            "payload_sha256": payload_sha256(raw),
        },
    }


def normalize_valuation_inputs(raw: dict[str, Any]) -> dict[str, Any]:
    """Normaliza /valuation-inputs preservando séries históricas para DCF/Valuation."""
    entity = raw.get("entity") if isinstance(raw.get("entity"), dict) else {}
    dcf = raw.get("dcfSummary") if isinstance(raw.get("dcfSummary"), dict) else {}
    series = raw.get("historicalSeries") if isinstance(raw.get("historicalSeries"), list) else []

    clean_series = []
    for row in series:
        if not isinstance(row, dict):
            continue
        clean_series.append(
            {
                "year": row.get("year"),
                "revenue": _f(row.get("revenue")),
                "ebitda": _f(row.get("ebitda")),
                "ebit": _f(row.get("ebit")),
                "netIncome": _f(row.get("netIncome")),
                "operatingCashFlow": _f(row.get("operatingCashFlow")),
                "capex": _f(row.get("capex")),
                "freeCashFlow": _f(row.get("freeCashFlow")),
                "cashBalance": _f(row.get("cashBalance")),
                "totalEquity": _f(row.get("totalEquity")),
                "totalDebt": _f(row.get("totalDebt")),
            }
        )

    return {
        "entity": {
            "company_id": str(entity.get("companyId") or ""),
            "country_code": str(entity.get("countryCode") or "AO").upper(),
            "currency": str(entity.get("currency") or "AOA").upper(),
        },
        "dcf_summary": {
            "base_year": dcf.get("baseYear"),
            "revenue_cagr_2y_pct": _f(dcf.get("revenueCagr2yPct")),
            "latest_free_cash_flow": _f(dcf.get("latestFreeCashFlow")),
            "latest_ebitda": _f(dcf.get("latestEbitda")),
            "latest_net_debt": _f(dcf.get("latestNetDebt")),
            "latest_equity_book_value": _f(dcf.get("latestEquityBookValue")),
        },
        "historical_series": clean_series,
        "vfta_meta": {
            "source_id": SOURCE_ID,
            "pack_type": "valuation_inputs",
            "quality_class": "D3",
            "validation_status": "validated" if clean_series else "pending",
            "transformation_version": "1.0.0",
            "payload_sha256": payload_sha256(raw),
        },
    }


def normalize_sales_pack_prices(raw: dict[str, Any]) -> dict[str, Any]:
    """Anonimiza /sales-pack (zero PII de clientes) e encaminha preços para quarentena D6."""
    entity = raw.get("entity") if isinstance(raw.get("entity"), dict) else {}
    summary = _strip_pii(raw.get("summary") or {})
    monthly = _strip_pii(raw.get("monthlySeries") or [])

    return {
        "entity": {
            "company_id": str(entity.get("companyId") or ""),
            "country_code": str(entity.get("countryCode") or "AO").upper(),
            "currency": str(entity.get("currency") or "AOA").upper(),
            "year": entity.get("year"),
        },
        "summary": summary if isinstance(summary, dict) else {},
        "monthly_series": monthly if isinstance(monthly, list) else [],
        "pii_stripped": True,
        "vfta_meta": {
            "source_id": SOURCE_ID,
            "pack_type": "sales_pack",
            "quality_class": "D6",
            "validation_status": "quarantined",
            "transformation_version": "1.0.0",
            "payload_sha256": payload_sha256(raw),
        },
    }


def normalize_hr_pack_aggregated(raw: dict[str, Any]) -> dict[str, Any]:
    """Aplica k-anonimato (k >= 5) e remove PII de colaboradores em /hr-pack (Lei 22/11 APD)."""
    entity = raw.get("entity") if isinstance(raw.get("entity"), dict) else {}
    summary_raw = raw.get("summary") if isinstance(raw.get("summary"), dict) else {}
    payroll_raw = raw.get("payrollHistory") if isinstance(raw.get("payrollHistory"), list) else []

    active_raw = summary_raw.get("activeEmployees")
    active_count = int(_f(active_raw) or 0) if active_raw is not None else 0
    k_passed = active_count >= MIN_K_ANONYMITY

    if k_passed:
        summary_out = _strip_pii(summary_raw)
        payroll_out = _strip_pii(payroll_raw)
        suppressed = False
        val_status = "pending"
    else:
        summary_out = {
            "activeEmployees": None,
            "avgGrossSalary": None,
            "avgTotalPersonnelCost": None,
            "suppression_reason": f"k_anonymity_threshold_not_met (min={MIN_K_ANONYMITY})",
        }
        payroll_out = []
        suppressed = True
        val_status = "quarantined"

    return {
        "entity": {
            "company_id": str(entity.get("companyId") or ""),
            "country_code": str(entity.get("countryCode") or "AO").upper(),
            "currency": str(entity.get("currency") or "AOA").upper(),
            "year": entity.get("year"),
        },
        "k_anonymity_min": MIN_K_ANONYMITY,
        "k_anonymity_passed": k_passed,
        "suppressed_for_k_anonymity": suppressed,
        "summary": summary_out,
        "payroll_history": payroll_out,
        "pii_stripped": True,
        "vfta_meta": {
            "source_id": SOURCE_ID,
            "pack_type": "hr_pack",
            "quality_class": "D6",
            "validation_status": val_status,
            "transformation_version": "1.0.0",
            "payload_sha256": payload_sha256(raw),
        },
    }


class ContabilizaConnector(BaseErpCrmConnector):
    """Adaptador HTTPS read-only para https://contabiliza.website/api/ecosystem/v1."""

    provider_code = "contabiliza"

    def __init__(
        self,
        *,
        base_url: str = "https://www.contabiliza.website",
        api_key: str = "",
        timeout: float = 15.0,
    ) -> None:
        raw_base = (base_url or "https://www.contabiliza.website").strip().rstrip("/")
        if raw_base.lower() == "https://contabiliza.website":
            raw_base = "https://www.contabiliza.website"
        self._base_url = raw_base
        self._api_key = (api_key or "").strip()
        self._timeout = float(timeout)

    def _auth_headers(self) -> dict[str, str]:
        if not self._api_key:
            raise ErpConnectorError(
                "CONTABILIZA_API_KEY não configurada (configure via env ou IntegrationConfigService)."
            )
        return {"Authorization": f"Bearer {self._api_key}"}

    def _pack_url(self, path: str, company_id: str, year: int, *, anonymized: bool = False) -> str:
        cid = str(company_id or "").strip()
        if not cid:
            raise ErpConnectorError("companyId em falta.")
        yr = int(year)
        if yr < 2000 or yr > 2100:
            raise ErpConnectorError(f"Ano inválido: {year}")
        params: dict[str, str] = {"companyId": cid, "year": str(yr)}
        if anonymized:
            params["anonymized"] = "1"
        return f"{self._base_url}/api/ecosystem/v1/{quote(path.strip('/'))}?{urlencode(params)}"

    def fetch_manifest(self) -> dict[str, Any]:
        return safe_erp_get_json(
            f"{self._base_url}/api/ecosystem/v1/manifest",
            timeout=self._timeout,
        )

    def list_companies(self) -> list[dict[str, Any]]:
        data = safe_erp_get_json(
            f"{self._base_url}/api/ecosystem/v1/companies",
            headers=self._auth_headers(),
            timeout=self._timeout,
        )
        rows = data.get("companies") or data.get("items") or data.get("data") or []
        if not isinstance(rows, list):
            return []
        # Respeita opt-in explícito e normaliza aliases comuns de campos (id/companyId, name/nome/legalName)
        normalized: list[dict[str, Any]] = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            if r.get("viabilizaEnabled") is False or r.get("viabiliza_enabled") is False:
                continue
            cid = str(r.get("companyId") or r.get("company_id") or r.get("id") or r.get("_id") or "").strip()
            name = str(
                r.get("name")
                or r.get("companyName")
                or r.get("company_name")
                or r.get("legalName")
                or r.get("tradeName")
                or r.get("nome")
                or r.get("razaoSocial")
                or cid
                or "Empresa"
            ).strip()
            normalized.append(
                {
                    **r,
                    "companyId": cid,
                    "name": name,
                    "taxId": str(r.get("taxId") or r.get("tax_id") or r.get("nif") or "").strip() or None,
                    "countryCode": str(r.get("countryCode") or r.get("country_code") or r.get("country") or "AO").upper(),
                    "currency": str(r.get("currency") or r.get("moeda") or "AOA").upper(),
                    "viabilizaEnabled": bool(r.get("viabilizaEnabled", r.get("viabiliza_enabled", True))),
                }
            )
        return normalized

    def fetch_financial_pack(self, company_id: str, year: int) -> dict[str, Any]:
        return safe_erp_get_json(
            self._pack_url("financial-pack", company_id, year),
            headers=self._auth_headers(),
            timeout=self._timeout,
        )

    def fetch_valuation_inputs(self, company_id: str, year: int) -> dict[str, Any]:
        return safe_erp_get_json(
            self._pack_url("valuation-inputs", company_id, year),
            headers=self._auth_headers(),
            timeout=self._timeout,
        )

    def fetch_sales_pack(self, company_id: str, year: int) -> dict[str, Any]:
        return safe_erp_get_json(
            self._pack_url("sales-pack", company_id, year, anonymized=True),
            headers=self._auth_headers(),
            timeout=self._timeout,
        )

    def fetch_hr_pack(self, company_id: str, year: int) -> dict[str, Any]:
        return safe_erp_get_json(
            self._pack_url("hr-pack", company_id, year, anonymized=True),
            headers=self._auth_headers(),
            timeout=self._timeout,
        )
