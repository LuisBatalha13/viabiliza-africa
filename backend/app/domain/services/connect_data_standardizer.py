"""ViabilizA+ Connect Data Standardizer (Multi-ERP, SAF-T AO XML & Banking Connectors).

Converte automaticamente balancetes, demonstrações financeiras (SAP, Primavera, Sage,
Dynamics, Odoo, QuickBooks, SAF-T AO XML) e extractos bancários (BAI, BFA, Standard Bank,
Access Bank) num único Schema Canónico interno utilizado pelos motores de Viabilidade,
Valuation, IPO e Monitorização Bancária.
"""

from __future__ import annotations

import csv
import io
import json
import re
from typing import Any
import unicodedata
import xml.etree.ElementTree as ET

from openpyxl import load_workbook

SUPPORTED_ERP_SYSTEMS = (
    "contabiliza",
    "sap",
    "primavera",
    "sage",
    "dynamics",
    "odoo",
    "quickbooks",
    "oracle",
    "saft_ao",
    "generic_erp",
)

SUPPORTED_BANKS = (
    "bai",
    "bfa",
    "standard_bank",
    "access_bank",
    "millennium_atlantico",
    "open_banking",
)

# Sinónimos normalizados de contas SAP / Primavera PGC / Sage / QuickBooks / Odoo
_ERP_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "revenue": (
        "revenue", "vendas", "volume de negocios", "sales", "turnover", "total revenue",
        "receita", "receitas", "prestacao de servicos", "71", "72", "operating revenue",
    ),
    "cogs": (
        "cogs", "cmvmc", "cost of sales", "cost of goods sold", "custo das mercadorias",
        "custos directos", "direct costs", "61",
    ),
    "opex": (
        "opex", "operating expenses", "fse", "despesas operacionais", "gastos gerais",
        "fornecimentos e servicos", "despesas administrativas", "62", "63",
    ),
    "ebitda": ("ebitda", "resultados operacionais antes amortizacoes", "operating cash profit"),
    "ebit": ("ebit", "operating income", "resultado operacional", "lucro operacional"),
    "net_income": ("net income", "net_income", "netincome", "lucro liquido", "resultado liquido", "profit after tax", "88"),
    "assets": ("assets", "total assets", "activo total", "ativos totais", "total do activo"),
    "liabilities": ("liabilities", "total liabilities", "passivo total", "passivos totais", "total do passivo"),
    "equity": ("equity", "total equity", "capital proprio", "capitais proprios", "shareholders equity", "51"),
    "operating_cashflow": ("operating cashflow", "cfo", "fluxo operacional", "operating cash flow"),
    "expenses": ("expenses", "total expenses", "gastos totais", "despesas totais", "total costs"),
}


def _norm(txt: Any) -> str:
    s = str(txt or "").strip().lower()
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _num(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    raw = str(val).strip()
    if not raw or raw in ("-", "—", "N/A"):
        return None
    raw = re.sub(r"[^\d,.\-]", "", raw)
    if not raw:
        return None
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        parts = raw.split(",")
        if len(parts) == 2 and len(parts[1]) <= 2:
            raw = raw.replace(",", ".")
        else:
            raw = raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _match_canonical_field(label: str) -> str | None:
    n = _norm(label)
    if not n:
        return None
    for canon, aliases in _ERP_FIELD_ALIASES.items():
        for al in aliases:
            if n == al or n.startswith(f"{al} ") or (len(al) > 3 and al in n):
                return canon
    return None


def _finalize_erp_canonical(
    raw_vals: dict[str, float],
    *,
    source_system: str,
    company_name: str,
    period_label: str,
    currency: str,
    mapped_labels: list[str],
) -> dict[str, Any]:
    rev = float(raw_vals.get("revenue") or 0.0)
    cogs = float(raw_vals.get("cogs") or 0.0)
    opex = float(raw_vals.get("opex") or 0.0)
    expenses = float(raw_vals.get("expenses") or (cogs + opex))
    ebitda = float(raw_vals.get("ebitda") or max(0.0, rev - expenses))
    ebit = float(raw_vals.get("ebit") or (ebitda * 0.88))
    net_inc = float(raw_vals.get("net_income") or max(0.0, ebit * 0.72))
    assets = float(raw_vals.get("assets") or (rev * 1.45 if rev > 0 else 0.0))
    liabilities = float(raw_vals.get("liabilities") or (assets * 0.45 if assets > 0 else 0.0))
    equity = float(raw_vals.get("equity") or max(0.0, assets - liabilities))
    cfo = float(raw_vals.get("operating_cashflow") or round(net_inc + max(0.0, ebitda - ebit), 2))

    # Calcular rácio de confiança conforme quantos campos primários vieram do ERP
    core_hits = sum(1 for k in ("revenue", "expenses", "ebitda", "net_income", "assets", "liabilities") if k in raw_vals or (k == "expenses" and ("cogs" in raw_vals or "opex" in raw_vals)))
    conf = min(100, max(45, round((core_hits / 5.0) * 100)))

    return {
        "company": company_name,
        "period": period_label,
        "currency": currency.upper(),
        "source_system": source_system,
        "revenue": round(rev, 2),
        "expenses": round(expenses, 2),
        "cogs": round(cogs, 2),
        "opex": round(opex, 2),
        "ebitda": round(ebitda, 2),
        "ebit": round(ebit, 2),
        "netIncome": round(net_inc, 2),
        "assets": round(assets, 2),
        "liabilities": round(liabilities, 2),
        "equity": round(equity, 2),
        "operatingCashflow": round(cfo, 2),
        "mapping_confidence_pct": conf,
        "mapped_columns": mapped_labels,
    }


_UNSAFE_XML_DECL_RE = re.compile(rb"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


def _parse_saft_ao_xml(raw_bytes: bytes, *, default_company: str, default_period: str, default_ccy: str) -> dict[str, Any]:
    if len(raw_bytes) > 10 * 1024 * 1024:
        raise ValueError("Ficheiro XML SAF-T excede o limite de 10 MB.")
    if _UNSAFE_XML_DECL_RE.search(raw_bytes[:65536]):
        raise ValueError("Declarações DTD/ENTITY não são permitidas no XML SAF-T por segurança.")
    try:
        import defusedxml.ElementTree as SafeET  # type: ignore[import-not-found]
        root = SafeET.fromstring(raw_bytes)
    except ImportError:
        root = ET.fromstring(raw_bytes)
    comp = default_company
    period = default_period
    ccy = default_ccy
    rev = 0.0
    expenses = 0.0
    assets = 0.0
    liab = 0.0

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag == "CompanyName" and elem.text:
            comp = elem.text.strip()
        elif tag == "CurrencyCode" and elem.text:
            ccy = elem.text.strip().upper()
        elif tag == "FiscalYear" and elem.text:
            period = elem.text.strip()
        elif tag in ("TotalCredit", "GrossTotal", "NetTotal") and elem.text:
            v = _num(elem.text) or 0.0
            rev += v
        elif tag in ("TotalDebit",) and elem.text:
            v = _num(elem.text) or 0.0
            expenses += v

    if expenses == 0 and rev > 0:
        expenses = round(rev * 0.65, 2)
    return _finalize_erp_canonical(
        {"revenue": rev, "expenses": expenses, "assets": assets, "liabilities": liab},
        source_system="saft_ao",
        company_name=comp,
        period_label=period,
        currency=ccy,
        mapped_labels=["SAF-T AO XML (CompanyName, FiscalYear, Credit/Debit Totals)"],
    )


def standardize_erp_payload(
    *,
    source_system: str,
    company_name: str,
    period_label: str,
    currency: str,
    json_payload: dict[str, Any] | None = None,
    filename: str | None = None,
    raw_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Normaliza exportações SAP, Primavera, Sage, Dynamics, Odoo, QuickBooks e SAF-T AO."""
    sys_code = (source_system or "generic_erp").strip().lower()
    raw_vals: dict[str, float] = {}
    mapped_labels: list[str] = []

    if raw_bytes and filename and filename.lower().endswith(".xml"):
        return _parse_saft_ao_xml(raw_bytes, default_company=company_name, default_period=period_label, default_ccy=currency)

    if json_payload and isinstance(json_payload, dict):
        for k, v in json_payload.items():
            canon = _match_canonical_field(k)
            val = _num(v)
            if canon and val is not None:
                raw_vals[canon] = raw_vals.get(canon, 0.0) + val
                mapped_labels.append(f"{k} -> {canon}")
        return _finalize_erp_canonical(
            raw_vals,
            source_system=sys_code,
            company_name=str(json_payload.get("company") or json_payload.get("company_name") or company_name),
            period_label=str(json_payload.get("period") or period_label),
            currency=str(json_payload.get("currency") or currency),
            mapped_labels=mapped_labels,
        )

    if raw_bytes:
        ext = (filename or "").lower().rsplit(".", 1)[-1]
        if ext == "json":
            parsed = json.loads(raw_bytes.decode("utf-8-sig"))
            if isinstance(parsed, dict):
                return standardize_erp_payload(
                    source_system=sys_code,
                    company_name=company_name,
                    period_label=period_label,
                    currency=currency,
                    json_payload=parsed,
                )
        grid: list[list[Any]] = []
        if ext in ("xlsx", "xlsm"):
            wb = load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
            grid = [list(r) for r in wb.active.iter_rows(values_only=True)]
        else:
            text = raw_bytes.decode("utf-8-sig", errors="replace")
            delim = ";" if text[:2048].count(";") > text[:2048].count(",") else ","
            grid = [list(r) for r in csv.reader(io.StringIO(text), delimiter=delim)]

        # Estratégia Linha-a-Linha ("Conta/Descrição" -> "Saldo/Valor")
        for row in grid:
            if not row:
                continue
            label_cand = " ".join(str(c) for c in row[:2] if c is not None).strip()
            canon = _match_canonical_field(label_cand)
            if canon:
                vals = [_num(c) for c in row[1:] if _num(c) is not None]
                if vals:
                    raw_vals[canon] = raw_vals.get(canon, 0.0) + abs(float(vals[-1]))
                    mapped_labels.append(f"{label_cand[:32]} -> {canon}")

        # Fallback por cabeçalho em colunas
        if not raw_vals and len(grid) >= 2:
            headers = [str(h or "") for h in grid[0]]
            first_data = grid[1]
            for h_idx, h in enumerate(headers):
                canon = _match_canonical_field(h)
                if canon and h_idx < len(first_data):
                    v = _num(first_data[h_idx])
                    if v is not None:
                        raw_vals[canon] = raw_vals.get(canon, 0.0) + v
                        mapped_labels.append(f"{h} -> {canon}")

    if not raw_vals:
        raise ValueError(
            "Não foi possível mapear contas financeiras no ficheiro/payload enviado. "
            "Verifique se contém colunas ou linhas como Receita/Vendas/Revenue, Despesas/COGS, Activo/Assets ou Passivo."
        )

    return _finalize_erp_canonical(
        raw_vals,
        source_system=sys_code,
        company_name=company_name,
        period_label=period_label,
        currency=currency,
        mapped_labels=mapped_labels,
    )


def standardize_banking_payload(
    *,
    bank_code: str,
    account_number: str,
    currency: str,
    json_payload: dict[str, Any] | None = None,
    filename: str | None = None,
    raw_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Normaliza extractos e feeds Open Banking (BAI, BFA, Standard Bank, Access Bank)."""
    bank = (bank_code or "open_banking").strip().lower()

    if json_payload and isinstance(json_payload, dict):
        inflows = float(_num(json_payload.get("inflows") or json_payload.get("credits")) or 0.0)
        outflows = float(_num(json_payload.get("outflows") or json_payload.get("debits")) or 0.0)
        bal = float(_num(json_payload.get("balance") or json_payload.get("closing_balance")) or max(0.0, inflows - outflows))
        return {
            "bank": bank,
            "account": str(json_payload.get("account") or account_number),
            "currency": str(json_payload.get("currency") or currency).upper(),
            "balance": round(bal, 2),
            "inflows": round(inflows, 2),
            "outflows": round(outflows, 2),
            "netCashflow": round(inflows - outflows, 2),
            "transactionsCount": int(json_payload.get("transactions_count") or 1),
        }

    inflows = 0.0
    outflows = 0.0
    last_balance: float | None = None
    tx_count = 0

    if raw_bytes:
        ext = (filename or "").lower().rsplit(".", 1)[-1]
        grid: list[list[Any]] = []
        if ext in ("xlsx", "xlsm"):
            wb = load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
            grid = [list(r) for r in wb.active.iter_rows(values_only=True)]
        else:
            text = raw_bytes.decode("utf-8-sig", errors="replace")
            delim = ";" if text[:2048].count(";") > text[:2048].count(",") else ","
            grid = [list(r) for r in csv.reader(io.StringIO(text), delimiter=delim)]

        col_idx: dict[str, int] = {}
        header_row = 0
        for r_i, row in enumerate(grid[:15]):
            joined = " ".join(_norm(c) for c in row)
            if any(k in joined for k in ("credito", "credit", "entrada", "valor", "amount", "debito", "debit")):
                header_row = r_i
                for c_i, cell in enumerate(row):
                    nc = _norm(cell)
                    if any(k in nc for k in ("credito", "credit", "entrada", "inflow")):
                        col_idx.setdefault("credit", c_i)
                    elif any(k in nc for k in ("debito", "debit", "saida", "outflow")):
                        col_idx.setdefault("debit", c_i)
                    elif any(k in nc for k in ("valor", "amount", "montante")):
                        col_idx.setdefault("amount", c_i)
                    elif any(k in nc for k in ("saldo", "balance")):
                        col_idx.setdefault("balance", c_i)
                break

        for row in grid[header_row + 1 :]:
            if not row:
                continue
            cr = _num(row[col_idx["credit"]]) if "credit" in col_idx and col_idx["credit"] < len(row) else None
            db = _num(row[col_idx["debit"]]) if "debit" in col_idx and col_idx["debit"] < len(row) else None
            amt = _num(row[col_idx["amount"]]) if "amount" in col_idx and col_idx["amount"] < len(row) else None
            bal = _num(row[col_idx["balance"]]) if "balance" in col_idx and col_idx["balance"] < len(row) else None

            if cr is not None or db is not None:
                inflows += max(0.0, float(cr or 0.0))
                outflows += abs(float(db or 0.0))
                tx_count += 1
            elif amt is not None:
                if amt >= 0:
                    inflows += amt
                else:
                    outflows += abs(amt)
                tx_count += 1
            if bal is not None:
                last_balance = bal

    if tx_count == 0:
        raise ValueError("Nenhuma transacção bancária detectada. Verifique as colunas de Crédito/Débito ou Valor/Saldo.")

    closing = last_balance if last_balance is not None else max(0.0, inflows - outflows)
    return {
        "bank": bank,
        "account": account_number,
        "currency": currency.upper(),
        "balance": round(closing, 2),
        "inflows": round(inflows, 2),
        "outflows": round(outflows, 2),
        "netCashflow": round(inflows - outflows, 2),
        "transactionsCount": tx_count,
    }
