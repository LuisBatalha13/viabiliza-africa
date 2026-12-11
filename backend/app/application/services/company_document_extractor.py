"""Extracção inteligente de dados e dossier de empresa a partir de PDF/DOCX/TXT."""

from __future__ import annotations

import base64
import logging
import os
import re
from io import BytesIO
from typing import Any

logger = logging.getLogger(__name__)


_NIF_RE = re.compile(r"\b(?:NIF|N\.?I\.?F\.?|Contribuinte|N)\s*[:\-]?\s*([0-9]{9,14})\b", re.I)
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"(?:\+244\s?)?(?:9\d{2}|222)[\s\-]?\d{3}[\s\-]?\d{3}")
_COMPANY_HINT_RE = re.compile(
    r"(?:Denomina(?:ção|cao)|Raz[aã]o\s+Social|Empresa|Firma|Requerente|Cliente)\s*[:\-]\s*(.+)",
    re.I,
)
_CAPITAL_RE = re.compile(
    r"(?:Capital\s+Social|Capital)\s*[:\-]?\s*(?:(?:Kz|KZ|AOA|USD)\s*)?([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?|[0-9]+(?:\.[0-9]{2})?)\s*(?:Kz|KZ|AOA|Kwanzas)?",
    re.I,
)
_PARTNERS_RE = re.compile(
    r"(?:S[oó]cios?|Accionistas?|Ger[eê]ncia|Administra(?:ção|cao)|Titular(?:es)?)\s*[:\-]\s*(.+)",
    re.I,
)

ANGOLA_PROVINCES = {
    "luanda": "luanda",
    "benguela": "benguela",
    "huambo": "huambo",
    "huila": "huila",
    "huíla": "huila",
    "uige": "uige",
    "uíge": "uige",
    "cabinda": "cabinda",
    "malanje": "malanje",
    "namibe": "namibe",
    "kwanza sul": "cuanza_sul",
    "cuanza sul": "cuanza_sul",
    "kwanza norte": "cuanza_norte",
    "cuanza norte": "cuanza_norte",
    "zaire": "zaire",
    "bie": "bie",
    "bié": "bie",
    "lunda norte": "lunda_norte",
    "lunda sul": "lunda_sul",
    "moxico": "moxico",
    "cunene": "cunene",
    "cuando cubango": "cuando_cubango",
}


class CompanyDocumentExtractor:
    def extract(self, file_bytes: bytes, *, filename: str) -> dict[str, Any]:
        text, extraction_method, is_scanned, ocr_warning = self._read_text_with_meta(file_bytes, filename)
        cleaned = " ".join(text.split())
        doc_type = self._detect_document_type(text, filename)
        nif = self._find_nif(cleaned) or self._find_nif(text)
        name = self._find_company_name(text)
        email = self._find_first(_EMAIL_RE, text)
        phone = self._find_first(_PHONE_RE, text)
        address = self._find_address(text)
        province = self._find_province(text)
        municipality = self._find_municipality(text, province)
        activity = self._find_activity(text)
        share_capital = self._find_share_capital(text)
        partners = self._find_partners(text)
        capex_items = self._find_capex_items(text)
        total_budget = self._find_total_amount(text) or (
            sum(item["total"] for item in capex_items if "total" in item) if capex_items else None
        )
        financial_metrics = self._find_financial_metrics(text)
        historical_years = self._extract_historical_years(file_bytes, filename, text)
        if historical_years:
            financial_metrics["historical_years"] = historical_years

        fields_found = sum(
            1
            for value in (
                nif,
                name,
                email,
                phone,
                address,
                activity,
                share_capital,
                partners,
                capex_items,
                historical_years,
            )
            if value
        )

        return {
            "document_type": doc_type,
            "extraction_method": extraction_method,
            "is_scanned_pdf": is_scanned,
            "ocr_warning": ocr_warning,
            "nif": nif,
            "company_name": name,
            "email": email,
            "phone": phone,
            "address": address,
            "province": province,
            "municipality": municipality,
            "activity": activity,
            "share_capital": share_capital,
            "partners": partners,
            "capex_items": capex_items,
            "total_budget": total_budget,
            "financial_metrics": financial_metrics,
            "historical_years": historical_years,
            "text_preview": cleaned[:2000],
            "fields_found": fields_found,
        }

    def _read_text(self, file_bytes: bytes, filename: str) -> str:
        text, _, _, _ = self._read_text_with_meta(file_bytes, filename)
        return text

    def _read_text_with_meta(
        self, file_bytes: bytes, filename: str
    ) -> tuple[str, str, bool, str | None]:
        lower = filename.lower()
        if lower.endswith(".pdf"):
            text = self._read_pdf(file_bytes)
            if len(text.strip()) >= 50:
                return text, "pdf_text", False, None
            ocr_text, method = self._try_ocr_extract(file_bytes, filename, is_pdf=True)
            if ocr_text and len(ocr_text.strip()) >= 10:
                return ocr_text, method, True, None
            return (
                text,
                "scanned_no_ocr",
                True,
                "PDF digitalizado sem camada de texto detectada. Configure OCR/Vision (OPENAI_API_KEY) ou importe o Excel/DOCX/CSV original.",
            )
        if lower.endswith(".docx"):
            return self._read_docx(file_bytes), "docx_text", False, None
        if lower.endswith((".xlsx", ".xlsm")):
            return self._read_xlsx(file_bytes), "xlsx_text", False, None
        if lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
            ocr_text, method = self._try_ocr_extract(file_bytes, filename, is_pdf=False)
            if ocr_text and len(ocr_text.strip()) >= 10:
                return ocr_text, method, True, None
            return (
                "",
                "image_no_ocr",
                True,
                "Imagem carregada sem motor OCR configurado. Configure OPENAI_API_KEY ou pytesseract para transcrição automática.",
            )
        if lower.endswith((".txt", ".csv")):
            return file_bytes.decode("utf-8-sig", errors="ignore"), "plain_text", False, None
        raise ValueError(
            "Formato não suportado. Use PDF, DOCX, XLSX, CSV, TXT ou imagem (PNG/JPG)."
        )

    @staticmethod
    def _read_pdf(file_bytes: bytes) -> str:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("Dependência pypdf necessária para ler PDF") from exc

        reader = PdfReader(BytesIO(file_bytes))
        pages = []
        for page in reader.pages[:30]:
            pages.append(page.extract_text() or "")
        return "\n".join(pages)

    @staticmethod
    def _read_docx(file_bytes: bytes) -> str:
        try:
            from docx import Document
        except ImportError as exc:
            raise ValueError("Dependência python-docx necessária para ler DOCX") from exc

        doc = Document(BytesIO(file_bytes))
        parts: list[str] = []
        for p in doc.paragraphs:
            txt = (p.text or "").strip()
            if txt:
                parts.append(txt)
        for tbl in doc.tables:
            for row in tbl.rows:
                cells = [re.sub(r"\s+", " ", (c.text or "").strip()) for c in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        return "\n".join(parts)

    @staticmethod
    def _read_xlsx(file_bytes: bytes) -> str:
        from openpyxl import load_workbook

        wb = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)
        lines: list[str] = []
        for ws in wb.worksheets[:4]:
            for row in ws.iter_rows(values_only=True):
                vals = [str(c).strip() if c is not None else "" for c in row]
                if any(vals):
                    lines.append(" | ".join(vals))
        return "\n".join(lines)

    @staticmethod
    def _try_ocr_extract(
        file_bytes: bytes, filename: str, *, is_pdf: bool
    ) -> tuple[str | None, str]:
        """Tenta OCR local (pytesseract) ou OpenAI Vision caso configurado no ambiente."""
        image_bytes_list: list[bytes] = []
        if is_pdf:
            try:
                from pypdf import PdfReader

                reader = PdfReader(BytesIO(file_bytes))
                for page in reader.pages[:3]:
                    for img in getattr(page, "images", []) or []:
                        data = getattr(img, "data", None)
                        if data:
                            image_bytes_list.append(data)
                            break
            except Exception:
                pass
        else:
            image_bytes_list.append(file_bytes)

        # 1) pytesseract local se disponível
        if image_bytes_list:
            try:
                import pytesseract  # type: ignore[import-not-found]
                from PIL import Image

                ocr_pages = []
                for raw_img in image_bytes_list[:3]:
                    im = Image.open(BytesIO(raw_img))
                    ocr_pages.append(pytesseract.image_to_string(im, lang="por+eng"))
                combined = "\n".join(p.strip() for p in ocr_pages if p and p.strip())
                if combined:
                    return combined, "ocr_tesseract"
            except Exception:
                pass

        # 2) OpenAI Vision API (gpt-4o-mini) se OPENAI_API_KEY presente
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if api_key and image_bytes_list:
            try:
                import requests

                b64 = base64.b64encode(image_bytes_list[0]).decode("ascii")
                mime = "image/jpeg" if filename.lower().endswith((".jpg", ".jpeg")) else "image/png"
                resp = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": (
                                            "Transcreve fielmente todo o texto, tabelas, NIF, valores e rubricas "
                                            "deste documento financeiro/proforma em texto plano legível."
                                        ),
                                    },
                                    {
                                        "type": "image_url",
                                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                                    },
                                ],
                            }
                        ],
                        "max_tokens": 1800,
                    },
                    timeout=18,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = (
                        ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
                        or ""
                    ).strip()
                    if content:
                        return content, "ocr_vision"
            except Exception as exc:
                logger.warning("Fallback OCR Vision falhou para %s: %s", filename, exc)

        return None, "none"

    @classmethod
    def _extract_historical_years(
        cls, file_bytes: bytes, filename: str, text: str
    ) -> list[dict[str, Any]]:
        """Extrai séries plurianuais (ex: 2021..2025) de XLSX/CSV ou tabelas de texto."""
        lower = filename.lower()
        if lower.endswith((".xlsx", ".xlsm", ".csv")):
            try:
                from app.infrastructure.excel.ipo_financial_importer import (
                    parse_historical_financials_file,
                )

                return parse_historical_financials_file(filename, file_bytes)
            except Exception:
                pass

        # Tentativa de detectar cabeçalho multi-ano em texto extraído (ex: Receitas | 2022 | 2023 | 2024)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        year_cols: list[str] = []
        hdr_idx = -1
        for idx, ln in enumerate(lines[:30]):
            yrs = re.findall(r"\b(20[1-2]\d)\b", ln)
            if len(yrs) >= 2:
                year_cols = list(dict.fromkeys(yrs))[:6]
                hdr_idx = idx
                break
        if not year_cols:
            return []

        by_year: dict[str, dict[str, Any]] = {y: {"year": y, "audited": True} for y in year_cols}
        metric_patterns = {
            "revenue": r"(?:volume\s+de\s+neg[oó]cios|receitas?|vendas|turnover)",
            "opex": r"(?:custos?\s+operacionais|opex|gastos\s+operacionais)",
            "ebitda": r"\bebitda\b",
            "net_income": r"(?:resultado\s+l[ií]quido|lucro\s+l[ií]quido|net\s+income)",
            "total_assets": r"(?:total\s+(?:do\s+)?act?ivo|act?ivo\s+total|total\s+assets)",
            "debt_total": r"(?:d[ií]vida\s+total|empr[eé]stimos|financiamentos)",
            "equity": r"(?:capital\s+pr[oó]prio|equity|patrim[oó]nio)",
        }
        num_tokens_re = re.compile(r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,[0-9]{1,2})?")
        for ln in lines[hdr_idx + 1 : hdr_idx + 60]:
            low = ln.lower()
            matched_key = next((k for k, pat in metric_patterns.items() if re.search(pat, low, re.I)), None)
            if not matched_key:
                continue
            nums = [
                cls._parse_pt_number(tok)
                for tok in num_tokens_re.findall(ln)
            ]
            nums = [n for n in nums if n is not None and n >= 100]
            if len(nums) >= len(year_cols):
                for y, val in zip(year_cols, nums[-len(year_cols):]):
                    by_year[y][matched_key] = round(val, 2)
        return [
            rec for rec in sorted(by_year.values(), key=lambda x: x["year"])
            if any(k in rec for k in ("revenue", "ebitda", "net_income", "total_assets"))
        ]

    @staticmethod
    def _detect_document_type(text: str, filename: str) -> str:
        t = (text + " " + filename).lower()
        if any(w in t for w in ("certidão", "certidao", "registo comercial", "pacto social", "guichet")):
            return "certidao_comercial"
        if any(w in t for w in ("pro-forma", "proforma", "pró-forma", "cotação", "cotacao", "orçamento", "orcamento", "fatura")):
            return "factura_proforma"
        if any(w in t for w in ("balanço", "balanco", "balancete", "demonstração de resultados", "modelo 1", "imposto industrial")):
            return "balanco_contabilistico"
        if any(w in t for w in ("alvará", "alvara", "licença", "licenca")):
            return "alvara_licenca"
        return "dossier_geral"

    @staticmethod
    def _find_nif(text: str) -> str | None:
        match = _NIF_RE.search(text)
        if match:
            candidate = match.group(1).strip()
            if 9 <= len(candidate) <= 14:
                return candidate
        fallback = re.search(r"\b(5[0-9]{9})\b", text)
        if fallback:
            return fallback.group(1)
        fallback_gen = re.search(r"\b([0-9]{10})\b", text)
        return fallback_gen.group(1) if fallback_gen else None

    @staticmethod
    def _find_company_name(text: str) -> str | None:
        match = _COMPANY_HINT_RE.search(text)
        if match:
            name = match.group(1).strip().split("\n")[0].strip(" .,-")
            if len(name) >= 3:
                return name[:200]
        # Look for corporate suffixes
        corporate_match = re.search(
            r"([A-Z0-9\s&,.\-]{4,60}\s+(?:L(?:IMI)?TA(?:DA)?|S\.?A\.?|S\.?U\.?|E\.?N\.?I\.?))\b",
            text,
        )
        if corporate_match:
            candidate = corporate_match.group(1).strip()
            if len(candidate) > 4 and not candidate.startswith("DE "):
                return candidate[:200]

        lines = [line.strip() for line in text.splitlines() if line.strip()]
        for line in lines[:8]:
            if len(line) >= 5 and not line.isdigit() and not line.startswith("Page"):
                return line[:200]
        return None

    @staticmethod
    def _find_first(pattern: re.Pattern[str], text: str) -> str | None:
        match = pattern.search(text)
        return match.group(0).strip() if match else None

    @staticmethod
    def _find_address(text: str) -> str | None:
        match = re.search(
            r"(?:Morada|Endere(?:ço|co)|Sede(?:\s+Social)?)\s*[:\-]\s*(.+)",
            text,
            re.I,
        )
        if match:
            return match.group(1).strip().split("\n")[0][:300]
        return None

    @staticmethod
    def _find_province(text: str) -> str | None:
        t = text.lower()
        for prov_name, prov_code in ANGOLA_PROVINCES.items():
            if re.search(rf"\b{re.escape(prov_name)}\b", t):
                return prov_code
        return None

    @staticmethod
    def _find_municipality(text: str, province: str | None) -> str | None:
        # Common municipalities
        mun_match = re.search(r"(?:Município|Municipio)\s*(?:de)?\s*[:\-]?\s*([a-zA-Z\s]{3,30})", text, re.I)
        if mun_match:
            m = mun_match.group(1).strip().split("\n")[0].strip()
            return m.lower().replace(" ", "_")
        return None

    @staticmethod
    def _find_activity(text: str) -> str | None:
        match = re.search(
            r"(?:Actividade(?:\s+Principal)?|Atividade|Objecto\s+Social|Ramo\s+de\s+Actividade)\s*[:\-]\s*(.+)",
            text,
            re.I,
        )
        if match:
            return match.group(1).strip().split("\n")[0][:300]
        return None

    @staticmethod
    def _find_share_capital(text: str) -> str | None:
        match = _CAPITAL_RE.search(text)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def _find_partners(text: str) -> list[str]:
        match = _PARTNERS_RE.search(text)
        if match:
            raw = match.group(1).strip().split("\n")[0]
            # split by semicolon or comma or " e "
            items = [item.strip() for item in re.split(r"[;,]|(?:\se\s)", raw) if item.strip()]
            return items[:5]
        return []

    @classmethod
    def _find_capex_items(cls, text: str) -> list[dict[str, Any]]:
        """Extrai cotações de equipamentos, bens e serviços de facturas pró-forma."""
        items: list[dict[str, Any]] = []
        lines = text.splitlines()
        currency_match = re.search(r"\b(USD|EUR|ZAR|AOA|Kz)\b", text, re.I)
        default_currency = "AOA"
        if currency_match:
            tok = currency_match.group(1).upper()
            default_currency = "AOA" if tok == "KZ" else tok

        opex_keywords = ("manut", "servi", "alug", "licen", "consult", "combust", "energia", "agua", "internet", "seguro")
        ignore_desc = ("total", "subtotal", "iva", "imposto", "desconto", "descrição", "descricao", "artigo", "quantidade", "ref", "item", "rubrica")
        for line in lines:
            line = line.strip()
            if not line:
                continue

            desc = None
            qty: float | None = None
            unit = "un"
            price: float | None = None

            if "|" in line:
                cols = [c.strip() for c in line.split("|") if c.strip()]
                if len(cols) >= 3:
                    cand_desc = cols[0]
                    qty_m = re.match(
                        r"^([0-9]{1,5}(?:[.,][0-9]{1,2})?)\s*(un|unid|pç|kg|l|m2|m3|mês|mes|hora)?$",
                        cols[1],
                        re.I,
                    )
                    if qty_m and not cand_desc[0].isdigit():
                        desc = cand_desc
                        qty = cls._parse_pt_number(qty_m.group(1))
                        unit = (qty_m.group(2) or "un").strip()
                        price_col = cols[2]
                        if len(cols) >= 4 and re.fullmatch(r"(?:un|unid|pç|kg|l|m2|m3|mês|mes|hora)", price_col, re.I):
                            unit = price_col.strip()
                            price_col = cols[3]
                        price = cls._parse_pt_number(price_col)

            if desc is None:
                m = re.search(
                    r"(?:^|\s)([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9\s\-\/\.,]{3,60}?)\s+\b([0-9]{1,4}(?:[.,][0-9]{1,2})?)\s*(un|unid|pç|kg|l|m2|m3|mês|mes|hora)?\s+(?:(?:Kz|KZ|AOA|USD|EUR|ZAR)\s*)?([0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]{1,2})?|[0-9]{3,12}(?:[.,][0-9]{1,2})?)",
                    line,
                    re.I,
                )
                if m:
                    desc = m.group(1).strip(" |-–")
                    qty = cls._parse_pt_number(m.group(2))
                    unit = (m.group(3) or "un").strip()
                    price = cls._parse_pt_number(m.group(4))

            if desc and price is not None and price > 0 and len(desc) >= 3:
                low_desc = desc.lower()
                if any(low_desc == bad or low_desc.startswith(f"{bad} ") for bad in ignore_desc):
                    continue
                eff_qty = qty or 1.0
                is_opex = any(kw in low_desc for kw in opex_keywords)
                items.append({
                    "name": desc,
                    "quantity": eff_qty,
                    "unit": unit,
                    "unit_price": round(price, 2),
                    "total": round(eff_qty * price, 2),
                    "currency": default_currency,
                    "suggested_item_type": "opex" if is_opex else "capex",
                })
            if len(items) >= 25:
                break
        return items

    @staticmethod
    def _find_total_amount(text: str) -> float | None:
        match = re.search(
            r"(?:Total(?:\s+Geral|\s+da\s+Proposta|\s+Líquido|\s+Factura)?)\s*[:\-]?\s*(?:(?:Kz|KZ|AOA|USD)\s*)?([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?|[0-9]{5,12})",
            text,
            re.I,
        )
        if match:
            val_str = match.group(1).replace(".", "").replace(",", ".")
            try:
                return float(val_str)
            except ValueError:
                return None
        return None

    @staticmethod
    def _parse_pt_number(raw: str | None) -> float | None:
        if not raw:
            return None
        s = re.sub(r"[^\d,\.\-]", "", raw.strip())
        if not s:
            return None
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
        elif "," in s:
            parts = s.split(",")
            s = s.replace(",", "") if len(parts) == 2 and len(parts[1]) == 3 else s.replace(",", ".")
        elif re.match(r"^\d{1,3}(\.\d{3})+$", s):
            s = s.replace(".", "")
        try:
            val = float(s)
            return val if val >= 0 else None
        except ValueError:
            return None

    @classmethod
    def _find_financial_metrics(cls, text: str) -> dict[str, Any]:
        """Extrai métricas numéricas e textuais de Balanços, DRE e Modelo 1 AGT."""
        metrics: dict[str, Any] = {}
        num_re = r"(?:(?:Kz|KZ|AOA|USD|EUR)\s*)?([0-9]{1,3}(?:[\.\s][0-9]{3})*(?:,[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)"
        patterns = {
            "revenue": rf"(?:Volume\s+de\s+Neg[oó]cios|Vendas\s+e\s+Servi[çc]os\s+Prestados|Receita\s+Total|Total\s+de\s+Vendas|Receitas)\s*[:\-]?\s*{num_re}",
            "opex": rf"(?:Custos\s+Operacionais|Gastos\s+Operacionais|Custos\s+e\s+Perdas\s+Operacionais|CMVMC(?:\s*\+\s*FSE)?)\s*[:\-]?\s*{num_re}",
            "ebitda": rf"(?:EBITDA|Resultados?\s+Operacionais?|Resultado\s+Antes\s+de\s+Amortiza[çc][oõ]es)\s*[:\-]?\s*{num_re}",
            "net_income": rf"(?:Resultado\s+L[ií]quido(?:\s+do\s+Exerc[ií]cio)?|Lucro\s+L[ií]quido)\s*[:\-]?\s*{num_re}",
            "total_assets": rf"(?:Total\s+do\s+Act?ivo|Act?ivo\s+Total|Imobilizado\s+L[ií]quido)\s*[:\-]?\s*{num_re}",
            "total_debt": rf"(?:Empr[eé]stimos\s+Obtidos|Passivo\s+Banc[aá]rio|D[ií]vida\s+Financeira(?:\s+Total)?|Financiamentos\s+Obtidos)\s*[:\-]?\s*{num_re}",
            "equity": rf"(?:Total\s+do\s+Capital\s+Pr[oó]prio|Capital\s+Pr[oó]prio|Fundos\s+Pr[oó]prios|Situa[çc][aã]o\s+L[ií]quida)\s*[:\-]?\s*{num_re}",
            "cash": rf"(?:Caixa\s+e\s+Equivalentes|Disponibilidades|Meios\s+Monet[aá]rios)\s*[:\-]?\s*{num_re}",
        }
        numeric: dict[str, float] = {}
        for key, pat in patterns.items():
            m = re.search(pat, text, re.I)
            if m:
                raw_val = m.group(1).strip()
                parsed = cls._parse_pt_number(raw_val)
                if parsed is not None and parsed > 0:
                    metrics[key] = raw_val
                    numeric[key] = round(parsed, 2)
        if "opex" not in numeric and "revenue" in numeric and "ebitda" in numeric:
            implied_opex = round(max(0.0, numeric["revenue"] - numeric["ebitda"]), 2)
            if implied_opex > 0:
                numeric["opex"] = implied_opex
        if numeric:
            metrics["numeric"] = numeric
        return metrics
