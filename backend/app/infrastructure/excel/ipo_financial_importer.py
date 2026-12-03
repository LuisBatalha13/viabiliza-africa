"""Importador Inteligente de Demonstrações Financeiras Históricas Auditadas (3–5 Anos) em Excel/CSV.

Suporta:
  - Template oficial ViabilizA+ (.xlsx com linhas DRE, Balanço & Fluxo de Caixa × anos 2021..2025);
  - Exportações de ERPs (Primavera, PHC, Sage, Contabiliza) em Excel (.xlsx) ou CSV (PT/EN);
  - Orientação vertical (anos nas colunas) e orientação horizontal (anos nas linhas).
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.domain.exceptions.domain_exceptions import ValidationError

_NAVY = "0B2265"
_GOLD = "F5A623"
_CREAM = "FAF5EE"

_TEMPLATE_ROWS: list[tuple[str, str, str]] = [
    ("revenue", "Receitas / Volume de Negócios", "DRE"),
    ("cogs", "Custos Directos / CMVMC (COGS)", "DRE"),
    ("gross_profit", "Lucro Bruto", "DRE"),
    ("opex", "Custos Operacionais (OPEX)", "DRE"),
    ("ebitda", "EBITDA", "DRE"),
    ("depreciation", "Depreciações & Amortizações (D&A)", "DRE"),
    ("ebit", "EBIT (Resultado Operacional)", "DRE"),
    ("interest", "Juros & Encargos Financeiros", "DRE"),
    ("ebt", "EBT (Resultado Antes de Impostos)", "DRE"),
    ("taxes", "Impostos sobre o Rendimento", "DRE"),
    ("net_income", "Lucro Líquido / Resultado Líquido", "DRE"),
    ("cash", "Caixa & Equivalentes", "Balanço"),
    ("receivables", "Clientes / Contas a Receber", "Balanço"),
    ("inventory", "Inventários / Existências", "Balanço"),
    ("current_assets", "Total Activo Corrente", "Balanço"),
    ("fixed_assets", "Activos Fixos / Imobilizado Líquido", "Balanço"),
    ("total_assets", "Total Activos", "Balanço"),
    ("current_liabilities", "Total Passivo Corrente", "Balanço"),
    ("debt_total", "Dívida Financeira Total", "Balanço"),
    ("total_liabilities", "Total Passivos", "Balanço"),
    ("equity", "Capital Próprio Total", "Balanço"),
    ("cfo", "Fluxo de Caixa Operacional (FCO)", "Fluxos"),
    ("cfi", "Fluxo de Caixa de Investimento (FCI)", "Fluxos"),
    ("cff", "Fluxo de Caixa de Financiamento (FCF)", "Fluxos"),
    ("fcf", "Free Cash Flow (FCF)", "Fluxos"),
]

_ALIASES: dict[str, tuple[str, ...]] = {
    "revenue": ("revenue", "receita", "receitas", "vendas", "volume de negocios", "turnover", "sales", "faturacao", "prestacao de servicos"),
    "cogs": ("cogs", "cmvmc", "custo das mercadorias", "custos directos", "cost of goods", "cost of sales"),
    "gross_profit": ("gross profit", "lucro bruto", "margem bruta valor", "resultado bruto"),
    "opex": ("opex", "custos operacionais", "despesas operacionais", "operating expenses", "fse", "gastos gerais"),
    "ebitda": ("ebitda", "resultado antes de depreciacoes", "ebitda ajustado"),
    "depreciation": ("depreciation", "depreciacoes", "amortizacoes", "d&a", "d a"),
    "ebit": ("ebit", "resultado operacional", "operating profit", "operating income"),
    "interest": ("interest", "juros", "encargos financeiros", "despesas financeiras", "finance costs"),
    "ebt": ("ebt", "resultado antes de impostos", "rai", "profit before tax", "pbt"),
    "taxes": ("taxes", "impostos", "imposto industrial", "irpc", "income tax"),
    "net_income": ("net income", "net profit", "lucro liquido", "resultado liquido", "resultado do exercicio"),
    "cash": ("cash", "caixa", "disponibilidades", "caixa e bancos", "cash and equivalents"),
    "receivables": ("receivables", "clientes", "contas a receber", "trade receivables"),
    "inventory": ("inventory", "inventarios", "existencias", "stock", "inventories"),
    "current_assets": ("current assets", "activo corrente", "ativo corrente", "ativos circulantes"),
    "fixed_assets": ("fixed assets", "activos fixos", "ativos fixos", "imobilizado", "ppe", "non current assets"),
    "total_assets": ("total assets", "total activo", "total ativo", "total activos", "activos totais", "ativos totais"),
    "current_liabilities": ("current liabilities", "passivo corrente", "passivos correntes", "dividas curto prazo"),
    "debt_total": ("debt total", "total debt", "divida total", "divida financeira", "financiamentos obtidos", "emprestimos"),
    "total_liabilities": ("total liabilities", "passivo total", "total passivo", "passivos totais"),
    "equity": ("equity", "capital proprio", "total equity", "patrimonio liquido", "shareholders equity"),
    "cfo": ("cfo", "operating cash flow", "fluxo operacional", "fluxo de caixa operacional", "fco"),
    "cfi": ("cfi", "investing cash flow", "fluxo investimento", "fluxo de investimento", "fci"),
    "cff": ("cff", "financing cash flow", "fluxo financiamento", "fluxo de financiamento", "fcf financiamento"),
    "fcf": ("fcf", "free cash flow", "fluxo de caixa livre", "fcff"),
}

_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")


def _norm(txt: Any) -> str:
    raw = str(txt or "").strip().lower()
    raw = unicodedata.normalize("NFKD", raw)
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
    raw = re.sub(r"[^a-z0-9\s]", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()


def _parse_num(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s in ("-", "—", "N/A", "n/a"):
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1]
    # Limpar moeda e espaços
    s = re.sub(r"[^\d,.\-]", "", s)
    if not s:
        return None
    # Detectar separador decimal (último , vs .)
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) in (1, 2):
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        n = float(s)
        return -n if neg else n
    except ValueError:
        return None


def _match_field(label: Any) -> str | None:
    normed = _norm(label)
    if not normed:
        return None
    if normed in _ALIASES:
        return normed
    for field_key, kws in _ALIASES.items():
        if normed == field_key:
            return field_key
        for kw in kws:
            if kw == normed or (len(kw) >= 4 and kw in normed):
                return field_key
    return None


def _extract_year(cell: Any) -> str | None:
    m = _YEAR_RE.search(str(cell or ""))
    return m.group(1) if m else None


def build_historical_template_xlsx(currency: str = "AOA") -> bytes:
    """Gera modelo Excel oficial para importação de 3–5 anos de DFs auditadas."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Historico_Auditado"
    ws["A1"] = "ViabilizA+ IPO — Template de Demonstrações Financeiras Históricas Auditadas (3–5 Anos)"
    ws["A1"].font = Font(name="Calibri", size=13, bold=True, color=_NAVY)
    ws["A2"] = f"Preencha os valores na moeda funcional ({currency}). As colunas correspondem aos exercícios auditados."
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    headers = ["Rubrica Financeira", "Grupo", "Código", "2021", "2022", "2023", "2024", "2025"]
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_fill = PatternFill("solid", fgColor=_NAVY)
    zebra = PatternFill("solid", fgColor=_CREAM)

    for c_i, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=c_i, value=h)
        cell.fill = hdr_fill
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="left" if c_i <= 3 else "right")
        cell.border = border

    sample_revs = [95_000_000, 118_000_000, 145_000_000, 178_000_000, 215_000_000]
    for r_off, (key, label, grp) in enumerate(_TEMPLATE_ROWS):
        r = 5 + r_off
        ws.cell(row=r, column=1, value=label).border = border
        ws.cell(row=r, column=2, value=grp).border = border
        ws.cell(row=r, column=3, value=key).border = border
        for y_off, rev in enumerate(sample_revs):
            col = 4 + y_off
            val_num = _sample_value(key, rev)
            c = ws.cell(row=r, column=col, value=round(val_num, 2))
            c.number_format = "#,##0.00"
            c.border = border
            if r % 2 == 1:
                c.fill = zebra

    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 22
    for col_l in ("D", "E", "F", "G", "H"):
        ws.column_dimensions[col_l].width = 18

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _sample_value(key: str, rev: float) -> float:
    ratios = {
        "revenue": 1.0,
        "cogs": 0.56,
        "gross_profit": 0.44,
        "opex": 0.21,
        "ebitda": 0.23,
        "depreciation": 0.045,
        "ebit": 0.185,
        "interest": 0.025,
        "ebt": 0.16,
        "taxes": 0.04,
        "net_income": 0.12,
        "cash": 0.14,
        "receivables": 0.15,
        "inventory": 0.10,
        "current_assets": 0.39,
        "fixed_assets": 0.58,
        "total_assets": 0.97,
        "current_liabilities": 0.19,
        "debt_total": 0.26,
        "total_liabilities": 0.385,
        "equity": 0.585,
        "cfo": 0.145,
        "cfi": -0.09,
        "cff": -0.02,
        "fcf": 0.055,
    }
    return rev * ratios.get(key, 0.0)


def _read_grid(filename: str, raw_bytes: bytes) -> list[list[Any]]:
    ext = (filename or "").lower().rsplit(".", 1)[-1]
    if ext in ("xlsx", "xlsm"):
        wb = load_workbook(io.BytesIO(raw_bytes), data_only=True, read_only=True)
        ws = wb.active
        return [list(row) for row in ws.iter_rows(values_only=True)]
    if ext == "csv":
        text = None
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text = raw_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValidationError("Não foi possível descodificar o ficheiro CSV.")
        try:
            dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t")
            delim = dialect.delimiter
        except csv.Error:
            delim = ";" if ";" in text[:512] else ","
        return [row for row in csv.reader(io.StringIO(text), delimiter=delim)]
    raise ValidationError("Formato não suportado para importação histórica. Utilize .xlsx ou .csv.")


def parse_historical_financials_file(filename: str, raw_bytes: bytes) -> list[dict[str, Any]]:
    """Extrai de 1 a 10 exercícios históricos auditados de um ficheiro .xlsx ou .csv."""
    if not raw_bytes:
        raise ValidationError("Ficheiro vazio.")
    grid = _read_grid(filename, raw_bytes)
    if not grid:
        raise ValidationError("Ficheiro sem linhas de dados.")

    # Tentar Orientação A: cabeçalho com anos nas colunas
    year_cols: dict[int, str] = {}
    header_row_idx = -1
    for r_idx, row in enumerate(grid[:12]):
        found: dict[int, str] = {}
        for c_idx, cell in enumerate(row):
            yr = _extract_year(cell)
            if yr:
                found[c_idx] = yr
        if len(found) >= 2:
            year_cols = found
            header_row_idx = r_idx
            break

    by_year: dict[str, dict[str, Any]] = {}
    if year_cols:
        for yr in year_cols.values():
            by_year.setdefault(yr, {"year": yr, "audited": True})
        for row in grid[header_row_idx + 1 :]:
            if not row:
                continue
            field_key = None
            # Verificar coluna código explícita ou rótulo textual nas primeiras 3 colunas
            for col_scan in range(min(3, len(row))):
                candidate = str(row[col_scan] or "").strip().lower()
                if candidate in _ALIASES:
                    field_key = candidate
                    break
                matched = _match_field(row[col_scan])
                if matched:
                    field_key = matched
                    break
            if not field_key:
                continue
            for c_idx, yr in year_cols.items():
                if c_idx < len(row):
                    num = _parse_num(row[c_idx])
                    if num is not None:
                        by_year[yr][field_key] = num
    else:
        # Tentar Orientação B: anos nas linhas e métricas nas colunas
        col_fields: dict[int, str] = {}
        hdr_idx = -1
        for r_idx, row in enumerate(grid[:10]):
            found_f: dict[int, str] = {}
            for c_idx, cell in enumerate(row):
                fk = _match_field(cell)
                if fk:
                    found_f[c_idx] = fk
            if len(found_f) >= 2:
                col_fields = found_f
                hdr_idx = r_idx
                break
        if col_fields:
            for row in grid[hdr_idx + 1 :]:
                if not row:
                    continue
                yr = _extract_year(row[0]) or (len(row) > 1 and _extract_year(row[1]))
                if not yr:
                    continue
                rec = by_year.setdefault(yr, {"year": yr, "audited": True})
                for c_idx, fk in col_fields.items():
                    if c_idx < len(row):
                        num = _parse_num(row[c_idx])
                        if num is not None:
                            rec[fk] = num

    valid = [
        rec
        for rec in sorted(by_year.values(), key=lambda x: x["year"])
        if any(isinstance(rec.get(k), (int, float)) for k in ("revenue", "ebitda", "net_income", "total_assets", "equity"))
    ]
    if not valid:
        raise ValidationError(
            "Não foram detectados exercícios financeiros válidos (Receita, EBITDA, Activos ou Capital Próprio) com anos (ex.: 2022, 2023, 2024)."
        )
    return valid[-8:]
