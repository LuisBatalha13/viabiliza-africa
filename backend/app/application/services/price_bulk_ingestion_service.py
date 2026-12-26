"""Ingestão em Massa Excel/CSV para o Observatório de Preços Pan-Africano (SQL 079 + SQL 080).

Funcionalidades:
- Lê `.xlsx` (openpyxl) e `.csv` (UTF-8/Latin-1, separador `,` ou `;` auto-detectado) até 5.000 linhas/lote.
- Normalização automática de unidades base (`g -> kg`, `t/ton -> kg`, `ml -> L`, `saco 50kg -> kg`).
- Conversão cambial automática para `unit_price_usd` via `fx_service` (USD-pivot do dia).
- Quarentena estatística de outliers (IQR 1.5x / razão 5x mediana) — nunca apaga dados silenciosamente.
- Deduplicação por SHA-256 (`observation_hash`) + recálculo de agregados canónicos (`k >= 5` para D3).
- Relatório de cobertura por Macro-Sector (Primário -> Quaternário) e País rumo à meta de 10.000+ itens.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import io
import re
import statistics
from typing import Any

from app.application.services import fx_service
from app.application.services.price_observatory_service import persist_price_batch_to_observatory

_MAX_BULK_ROWS = 5000
_TARGET_ITEMS_GOAL = 10_000

_SECTOR_ALIASES: dict[str, str] = {
    "primary": "primary",
    "primario": "primary",
    "primário": "primary",
    "agricultura": "primary",
    "pescas": "primary",
    "mineracao": "primary",
    "mineração": "primary",
    "petroleo": "primary",
    "petróleo": "primary",
    "secondary": "secondary",
    "secundario": "secondary",
    "secundário": "secondary",
    "industria": "secondary",
    "indústria": "secondary",
    "construcao": "secondary",
    "construção": "secondary",
    "energia": "secondary",
    "tertiary": "tertiary",
    "terciario": "tertiary",
    "terciário": "tertiary",
    "comercio": "tertiary",
    "comércio": "tertiary",
    "servicos": "tertiary",
    "serviços": "tertiary",
    "logistica": "tertiary",
    "logística": "tertiary",
    "turismo": "tertiary",
    "quaternary": "quaternary",
    "quaternario": "quaternary",
    "quaternário": "quaternary",
    "tecnologia": "quaternary",
    "ti": "quaternary",
    "software": "quaternary",
    "consultoria": "quaternary",
}

_PACK_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|g|l|ml|t|ton|m3|m2|un|cx|pct)\b", re.I)


def normalize_unit_and_pack(raw_unit: str | None, raw_name: str = "") -> tuple[str, float]:
    """Normaliza unidade para base canónica (`kg`, `L`, `m3`, `m2`, `unit`) e devolve `pack_qty_base`."""
    u = (raw_unit or "").strip().lower()
    # Verificar se a unidade ou o nome trazem embalagem explícita (ex.: "saco 50kg", "garrafa 500ml")
    m = _PACK_RE.search(u) or _PACK_RE.search(raw_name or "")
    if m:
        qty = float(m.group(1).replace(",", "."))
        unit_tok = m.group(2).lower()
        if qty > 0:
            if unit_tok == "kg":
                return "kg", round(qty, 6)
            if unit_tok == "g":
                return "kg", round(qty / 1000.0, 6)
            if unit_tok in ("t", "ton"):
                return "kg", round(qty * 1000.0, 6)
            if unit_tok == "l":
                return "L", round(qty, 6)
            if unit_tok == "ml":
                return "L", round(qty / 1000.0, 6)
            if unit_tok == "m3":
                return "m3", round(qty, 6)
            if unit_tok == "m2":
                return "m2", round(qty, 6)
            if unit_tok in ("un", "cx", "pct"):
                return "unit", round(qty, 6)

    if u in ("kg", "quilo", "kilograma"):
        return "kg", 1.0
    if u in ("g", "gr", "grama"):
        return "kg", 0.001
    if u in ("t", "ton", "tonelada"):
        return "kg", 1000.0
    if u in ("l", "lt", "litro"):
        return "L", 1.0
    if u in ("ml", "mililitro"):
        return "L", 0.001
    if u in ("m3", "m³"):
        return "m3", 1.0
    if u in ("m2", "m²"):
        return "m2", 1.0
    return "unit", 1.0


def _parse_float(raw: Any) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw > 0 else None
    s = re.sub(r"[^\d.,\-]", "", str(raw).strip())
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) <= 2:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        v = float(s)
        return v if v > 0 else None
    except ValueError:
        return None


def _read_rows_from_file(file_bytes: bytes, filename: str) -> list[dict[str, Any]]:
    ext = (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()
    if ext in ("xlsx", "xlsm"):
        import openpyxl

        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        ws = wb.active
        it = ws.iter_rows(values_only=True)
        headers = [str(c or "").strip().lower() for c in next(it, ())]
        rows: list[dict[str, Any]] = []
        for idx, vals in enumerate(it):
            if idx >= _MAX_BULK_ROWS:
                break
            if not any(v is not None and str(v).strip() for v in vals):
                continue
            rows.append({headers[i]: vals[i] for i in range(min(len(headers), len(vals))) if headers[i]})
        return rows

    # CSV (UTF-8 com BOM ou Latin-1, auto-detectar ';' vs ',')
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1", errors="ignore")
    first_line = text.splitlines()[0] if text.splitlines() else ""
    delim = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    out: list[dict[str, Any]] = []
    for idx, row in enumerate(reader):
        if idx >= _MAX_BULK_ROWS:
            break
        clean_row = {str(k or "").strip().lower(): v for k, v in row.items() if k}
        if any(str(v or "").strip() for v in clean_row.values()):
            out.append(clean_row)
    return out


def _pick(row: dict[str, Any], *keys: str) -> Any:
    for k in keys:
        if k in row and row[k] is not None and str(row[k]).strip() != "":
            return row[k]
    return None


def _apply_iqr_quarantine(observations: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for obs in observations:
        k = (str(obs["country"]), str(obs["normalized_key"]), str(obs["base_unit"]))
        groups.setdefault(k, []).append(obs)

    canonical: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    for grp in groups.values():
        vals = sorted(float(x["unit_price_usd"]) for x in grp)
        low_bound = 0.0
        high_bound = float("inf")
        if len(vals) >= 4:
            qs = statistics.quantiles(vals, n=4, method="inclusive")
            iqr = max(qs[2] - qs[0], 1e-6)
            med = statistics.median(vals)
            mad = statistics.median(sorted(abs(v - med) for v in vals))
            iqr_low = max(0.0, qs[0] - 1.5 * iqr)
            iqr_high = qs[2] + 1.5 * iqr
            mad_band = max(3.5 * 1.4826 * mad, med * 0.35)
            low_bound = max(0.0, min(iqr_low, med - mad_band))
            high_bound = min(iqr_high, med + max(mad_band, med * 1.5))
        elif len(vals) == 3:
            med = statistics.median(vals)
            low_bound = med * 0.2
            high_bound = med * 5.0

        for obs in grp:
            px = float(obs["unit_price_usd"])
            if px < low_bound or px > high_bound:
                obs["validation_status"] = "quarantined"
                obs["quarantine_reason"] = "iqr_outlier"
                quarantined.append(obs)
            else:
                obs["validation_status"] = "validated"
                obs["quarantine_reason"] = None
                canonical.append(obs)

    return canonical, quarantined


def import_price_spreadsheet_to_observatory(
    sb_client: Any,
    *,
    file_bytes: bytes,
    filename: str,
    default_country: str = "AO",
    default_currency: str = "AOA",
    default_macro_sector: str = "secondary",
    quality_class: str = "D3",
    evidence_level: str = "E1",
) -> dict[str, Any]:
    """Importa Excel/CSV de preços para o Observatório (SQL 079/080) com normalização, FX e quarentena IQR."""
    if not file_bytes:
        raise ValueError("Ficheiro vazio.")
    raw_rows = _read_rows_from_file(file_bytes, filename)
    if not raw_rows:
        raise ValueError("Nenhuma linha válida encontrada no ficheiro.")

    fx_snap = fx_service.get_fx_snapshot() or {}
    rates = fx_snap.get("rates") or {}
    now_iso = datetime.now(timezone.utc).isoformat()
    today_iso = datetime.now(timezone.utc).date().isoformat()
    def_cc = (default_country or "AO").strip().upper()[:2]
    def_ccy = (default_currency or "AOA").strip().upper()[:3]
    def_sec = _SECTOR_ALIASES.get((default_macro_sector or "secondary").strip().lower(), "secondary")
    q_cls = quality_class if quality_class in ("D1", "D2", "D3", "D4", "D6") else "D3"
    ev_lvl = evidence_level if evidence_level in ("E0", "E1", "E2", "E3", "E4") else "E1"

    parsed_obs: list[dict[str, Any]] = []
    skipped_invalid = 0
    seen_hashes: set[str] = set()

    for row in raw_rows:
        raw_name = str(_pick(row, "name", "raw_name", "descricao", "descrição", "produto", "item", "mercadoria") or "").strip()
        raw_price = _parse_float(_pick(row, "price", "raw_price", "preco", "preço", "valor", "unit_price"))
        if not raw_name or raw_price is None:
            skipped_invalid += 1
            continue

        cc = str(_pick(row, "country", "pais", "país") or def_cc).strip().upper()[:2]
        ccy = str(_pick(row, "currency", "moeda") or def_ccy).strip().upper()[:3]
        raw_unit = str(_pick(row, "unit", "unidade", "base_unit") or "unit").strip()
        base_unit, pack_qty = normalize_unit_and_pack(raw_unit, raw_name)
        unit_price_local = round(raw_price / max(pack_qty, 1e-6), 6)

        if ccy == "USD":
            unit_price_usd = unit_price_local
        else:
            fx_rate = _parse_float(rates.get(ccy))
            unit_price_usd = round(unit_price_local / fx_rate, 6) if fx_rate else unit_price_local

        sec_raw = str(_pick(row, "macro_sector", "sector", "setor") or def_sec).strip().lower()
        macro_sector = _SECTOR_ALIASES.get(sec_raw, def_sec)
        category = str(_pick(row, "category", "categoria") or f"bulk_{macro_sector}").strip()[:64]
        hs_code = str(_pick(row, "hs_code", "pauta", "codigo_hs") or "").strip()[:16] or None
        obs_date = str(_pick(row, "observation_date", "data", "date") or today_iso).strip()[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", obs_date):
            obs_date = today_iso
        price_type = str(_pick(row, "price_type", "tipo_preco") or "market_observed").strip().lower()
        if price_type not in (
            "market_observed", "fob", "cif", "customs_value",
            "estimated_landed_cost", "actual_landed_cost", "wholesale", "retail", "erp_invoice",
        ):
            price_type = "market_observed"

        norm_key = re.sub(r"[^a-z0-9]+", "_", raw_name.lower()).strip("_")[:56] or "item"
        obs_hash = hashlib.sha256(
            f"bulk|{cc}|{norm_key}|{base_unit}|{obs_date}|{ccy}|{unit_price_local}|{price_type}".encode("utf-8")
        ).hexdigest()
        if obs_hash in seen_hashes:
            continue
        seen_hashes.add(obs_hash)

        parsed_obs.append(
            {
                "observation_hash": obs_hash,
                "source_id": "BULK_EXCEL_CSV_IMPORT",
                "source_url": None,
                "country": cc,
                "category": category,
                "raw_name": raw_name[:240],
                "normalized_key": norm_key,
                "observation_date": obs_date,
                "ingestion_timestamp": now_iso,
                "currency": ccy,
                "raw_price": round(raw_price, 4),
                "base_unit": base_unit,
                "pack_qty_base": pack_qty,
                "unit_price_local": unit_price_local,
                "unit_price_usd": unit_price_usd,
                "quality_class": q_cls,
                "price_type": price_type,
                "evidence_level": ev_lvl,
                "hs_code": hs_code,
                "macro_sector": macro_sector,
            }
        )

    canonical, quarantined = _apply_iqr_quarantine(parsed_obs)
    persisted = persist_price_batch_to_observatory(sb_client, {"canonical": canonical, "quarantined": quarantined})

    return {
        "ok": True,
        "filename": filename,
        "rows_read": len(raw_rows),
        "skipped_invalid": skipped_invalid,
        "deduped_count": len(parsed_obs),
        "canonical_count": len(canonical),
        "quarantined_count": len(quarantined),
        **persisted,
    }


def get_sector_country_coverage(sb_client: Any) -> dict[str, Any]:
    """Calcula cobertura real por Macro-Sector (Primário -> Quaternário) e por País SADC/África."""
    sectors = {"primary": 0, "secondary": 0, "tertiary": 0, "quaternary": 0, "unclassified": 0}
    countries: dict[str, int] = {}
    canonical_total = 0
    quarantined_total = 0

    if sb_client is not None:
        res = (
            sb_client.table("price_observations_raw")
            .select("country,macro_sector,validation_status")
            .limit(20000)
            .execute()
        )
        for r in res.data or []:
            cc = str(r.get("country") or "XX").upper()
            countries[cc] = countries.get(cc, 0) + 1
            sec = str(r.get("macro_sector") or "unclassified").lower()
            if sec in sectors:
                sectors[sec] += 1
            else:
                sectors["unclassified"] += 1
            if str(r.get("validation_status") or "") == "quarantined":
                quarantined_total += 1
            else:
                canonical_total += 1

    total = canonical_total + quarantined_total
    progress_pct = round(min(100.0, (total / _TARGET_ITEMS_GOAL) * 100.0), 2)
    top_countries = sorted(
        [{"country": k, "count": v} for k, v in countries.items()],
        key=lambda x: x["count"],
        reverse=True,
    )
    return {
        "total_observations": total,
        "canonical_total": canonical_total,
        "quarantined_total": quarantined_total,
        "target_goal": _TARGET_ITEMS_GOAL,
        "progress_pct": progress_pct,
        "by_macro_sector": sectors,
        "countries_covered": len(countries),
        "by_country": top_countries[:25],
    }


def generate_price_import_template_csv() -> str:
    """Devolve modelo CSV pronto a preencher com exemplos dos 4 sectores (Primário -> Quaternário)."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["name", "price", "currency", "unit", "country", "macro_sector", "category", "hs_code", "price_type", "observation_date"])
    today = datetime.now(timezone.utc).date().isoformat()
    w.writerows(
        [
            ["Milho amarelo em grão saco 50kg", "28500", "AOA", "saco 50kg", "AO", "primary", "agricultura_graos", "1005.90", "wholesale", today],
            ["Arroz agulha saco 25kg", "22000", "AOA", "saco 25kg", "AO", "primary", "alimentacao_basica", "1006.30", "wholesale", today],
            ["Cimento Portland 42.5N saco 50kg", "5800", "AOA", "saco 50kg", "AO", "secondary", "construcao_civil", "2523.29", "retail", today],
            ["Varão de aço 12mm barra 12m", "9400", "AOA", "un", "AO", "secondary", "construcao_civil", "7214.20", "wholesale", today],
            ["Gerador Diesel 100 kVA trifásico", "18500", "USD", "un", "ZA", "secondary", "energia_equipamentos", "8502.12", "fob", today],
            ["Frete rodoviário Luanda-Huambo camião 30t", "1450000", "AOA", "un", "AO", "tertiary", "logistica_transporte", "", "market_observed", today],
            ["Licença ERP Empresarial Cloud anual", "1200", "USD", "un", "AO", "quaternary", "software_ti", "8523.49", "market_observed", today],
            ["Servidor Rack Xeon 64GB RAM", "3400", "USD", "un", "NA", "quaternary", "infraestrutura_ti", "8471.50", "cif", today],
        ]
    )
    return buf.getvalue()
