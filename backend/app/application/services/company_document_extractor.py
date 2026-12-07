"""Extracção inteligente de dados e dossier de empresa a partir de PDF/DOCX/TXT."""

from __future__ import annotations

import re
from io import BytesIO
from typing import Any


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
        text = self._read_text(file_bytes, filename)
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
            )
            if value
        )

        return {
            "document_type": doc_type,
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
            "text_preview": cleaned[:2000],
            "fields_found": fields_found,
        }

    def _read_text(self, file_bytes: bytes, filename: str) -> str:
        lower = filename.lower()
        if lower.endswith(".pdf"):
            return self._read_pdf(file_bytes)
        if lower.endswith((".txt", ".csv")):
            return file_bytes.decode("utf-8", errors="ignore")
        raise ValueError("Formato não suportado. Use PDF ou TXT.")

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

    @staticmethod
    def _find_capex_items(text: str) -> list[dict[str, Any]]:
        """Extrai cotações de equipamentos e máquinas de facturas pró-forma."""
        items: list[dict[str, Any]] = []
        # Look for table lines like: 1 | Trator Massey Ferguson | 1 un | 25.000.000 Kz
        lines = text.splitlines()
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Regex for item description followed by numbers/currency
            m = re.search(
                r"(?:^|\s)([\w\s\-\/\.]{4,45})\s+([0-9]{1,3})\s*(?:un|unid|pç|kg|m2|m3)?\s+([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?|[0-9]{5,10})",
                line,
                re.I,
            )
            if m:
                desc = m.group(1).strip()
                if desc.lower() in ("total", "subtotal", "iva", "imposto", "desconto", "descrição", "artigo", "quantidade"):
                    continue
                qty = int(m.group(2))
                price_str = m.group(3).replace(".", "").replace(",", ".")
                try:
                    price = float(price_str)
                    items.append({
                        "name": desc,
                        "quantity": qty,
                        "unit_price": price,
                        "total": qty * price,
                    })
                except ValueError:
                    pass
            if len(items) >= 10:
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
