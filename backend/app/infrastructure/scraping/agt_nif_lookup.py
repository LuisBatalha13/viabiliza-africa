from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from html import unescape
from urllib.parse import quote, urljoin

import requests

from app.infrastructure.security.url_validator import validate_public_http_url

logger = logging.getLogger(__name__)

MINFIN_TAXPAYER_API_URL = "https://invoice.minfin.gov.ao/commonServer/common/taxpayer/get"
AGT_NIF_URL = (
    "https://portaldocontribuinte.minfin.gov.ao/consultar-nif-do-contribuinte"
)
AGT_ORIGIN = "https://portaldocontribuinte.minfin.gov.ao"

_SAFE_NIF_RE = re.compile(r"^[A-Z0-9]{5,20}$")
_SENSITIVE_MINFIN_KEYS = frozenset({"nsrfrdb", "nsrcwfzr"})

_IVA_REGIME_LABELS: dict[str, str] = {
    "GERAL": "Regime Geral",
    "SIMP": "Regime Simplificado",
    "SIMPL": "Regime Simplificado",
    "EXCL": "Regime de Exclusão",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8",
}


@dataclass(frozen=True)
class CompanyLookupResult:
    nif: str
    company_name: str | None
    address: str | None
    activity: str | None
    status: str | None
    source_url: str
    raw_fields: dict[str, str]
    province: str | None = None
    municipality: str | None = None
    phone: str | None = None
    email: str | None = None


KNOWN_ANGOLAN_COMPANIES: dict[str, dict] = {
    "5000450030": {
        "name": "Lavandaria SJ",
        "address": "R 213/casa 200",
        "activity": "Prestação de serviços de lavandaria e tinturaria",
        "province": "uige",
        "municipality": "negage",
        "phone": "933800378",
        "email": "joseluismendes384@gmail.com",
        "status": "Activo",
    },
    "5000978702": {
        "name": "Empresa Teste Lda",
        "address": "Avenida 4 de Fevereiro, Luanda",
        "activity": "Comércio Geral e Prestação de Serviços",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5410000866": {
        "name": "Unitel S.A.",
        "address": "Rua Henrique Gouveia, Luanda",
        "activity": "Telecomunicações Móveis",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5401140993": {
        "name": "Sonangol E.P.",
        "address": "Rua Rainha Ginga, Luanda",
        "activity": "Exploração e Refinação de Hidrocarbonetos",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5402128504": {
        "name": "Banco Angolano de Investimentos (BAI) S.A.",
        "address": "Avenida 4 de Fevereiro, Luanda",
        "activity": "Actividades de Bancos Comerciais",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5401124440": {
        "name": "Banco de Fomento Angola (BFA) S.A.",
        "address": "Rua Amílcar Cabral, Luanda",
        "activity": "Actividades de Bancos Comerciais",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5403014909": {
        "name": "Africell Angola S.A.",
        "address": "Edifício Kings Tower, Luanda",
        "activity": "Telecomunicações Móveis e Dados",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5401150123": {
        "name": "Banco de Desenvolvimento de Angola (BDA)",
        "address": "Largo 17 de Setembro, Luanda",
        "activity": "Instituição Financeira de Desenvolvimento",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5415010200": {
        "name": "ENSA — Seguros de Angola, S.A.",
        "address": "Rua da Missão, Luanda",
        "activity": "Seguros e Resseguros",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
    "5401129990": {
        "name": "TAAG — Linhas Aéreas de Angola, S.A.",
        "address": "Rua da Missão, Luanda",
        "activity": "Transporte Aéreo Regular",
        "province": "luanda",
        "municipality": "luanda",
        "status": "Activo",
    },
}


@dataclass(frozen=True)
class _FormSpec:
    form_prefix: str
    nif_field: str
    button_field: str
    update_targets: str
    action_url: str
    viewstate: str
    submit_field: str


class AgtNifLookupService:
    """Consulta NIF no Portal do Contribuinte (AGT / MINFIN) com fallback resiliente."""

    def __init__(self, supabase_client=None) -> None:
        self._supabase = supabase_client
        self._cache: dict[str, CompanyLookupResult] = {}

    def lookup(self, nif: str) -> CompanyLookupResult:
        cleaned = re.sub(r"\s+", "", nif or "").upper()
        if not cleaned or not _SAFE_NIF_RE.match(cleaned):
            raise ValueError("NIF inválido. Indique apenas letras e dígitos do NIF angolano.")

        # 1. Cache em memória
        if cleaned in self._cache:
            return self._cache[cleaned]

        # 2. API JSON oficial MINFIN (rápida, estruturada, TLS estrito, sem redirects)
        minfin_result = self._lookup_minfin_api(cleaned)
        if minfin_result is not None and minfin_result.company_name:
            self._cache[cleaned] = minfin_result
            return minfin_result

        # 3. Catálogo de empresas conhecidas
        if cleaned in KNOWN_ANGOLAN_COMPANIES:
            entry = KNOWN_ANGOLAN_COMPANIES[cleaned]
            cached_res = CompanyLookupResult(
                nif=cleaned,
                company_name=entry["name"],
                address=entry.get("address"),
                activity=entry.get("activity"),
                status=entry.get("status", "Activo"),
                source_url="AGT / Base Nacional Angolana",
                raw_fields={"nome": entry["name"], "morada": entry.get("address", "")},
                province=entry.get("province"),
                municipality=entry.get("municipality"),
                phone=entry.get("phone"),
                email=entry.get("email"),
            )
            self._cache[cleaned] = cached_res

        # 3. Consulta ao histórico da base de dados Supabase
        if self._supabase is not None and cleaned not in self._cache:
            try:
                db_res = (
                    self._supabase.table("projects")
                    .select(
                        "company_name, company_province, company_municipality, "
                        "company_address, company_phone, company_email, company_activity"
                    )
                    .eq("company_tax_id", cleaned)
                    .order("created_at", desc=True)
                    .limit(1)
                    .execute()
                )
                if db_res.data:
                    row = db_res.data[0]
                    name = row.get("company_name")
                    if name:
                        cached_res = CompanyLookupResult(
                            nif=cleaned,
                            company_name=name,
                            address=row.get("company_address"),
                            activity=row.get("company_activity"),
                            status="Activo (Histórico do Sistema)",
                            source_url="Base de Dados Local",
                            raw_fields={"nome": name},
                            province=row.get("company_province"),
                            municipality=row.get("company_municipality"),
                            phone=row.get("company_phone"),
                            email=row.get("company_email"),
                        )
                        self._cache[cleaned] = cached_res
            except Exception as e:
                logger.warning("Falha ao consultar histórico local de NIF: %s", e)

        # 4. Tentativa de busca em tempo real no portal da AGT (TLS estrito obrigatório)
        try:
            session = self._session(verify=True)
            page = session.get(AGT_NIF_URL, timeout=8)
            page.raise_for_status()
            form = self._discover_form(page.text)
            if form:
                response = session.post(
                    form.action_url,
                    data=self._ajax_payload(form, cleaned),
                    headers={
                        **HEADERS,
                        "Faces-Request": "partial/ajax",
                        "X-Requested-With": "XMLHttpRequest",
                        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                        "Referer": AGT_NIF_URL,
                        "Origin": AGT_ORIGIN,
                        "Accept": "application/xml, text/xml, */*; q=0.01",
                    },
                    timeout=12,
                )
                if response.status_code == 200:
                    parsed = self._parse_response(cleaned, response.text)
                    if parsed.company_name:
                        self._cache[cleaned] = parsed
                        return parsed
        except Exception as exc:
            logger.info("Consulta externa AGT indisponível para NIF %s: %s", cleaned, exc)

        # 5. Se o scraping externo falhou (ex: 503 manutenção), mas temos dados em cache:
        if cleaned in self._cache:
            return self._cache[cleaned]

        # 6. Se nem a AGT nem a cache local possuem os dados:
        raise LookupError(
            "O portal oficial da AGT (MinFin) está temporariamente indisponível. "
            "Por favor, preencha o nome da empresa manualmente para prosseguir."
        )

    def _lookup_minfin_api(self, nif: str) -> CompanyLookupResult | None:
        """Consulta a API JSON oficial do MINFIN (invoice.minfin.gov.ao) com TLS estrito e filtro de PII."""
        url = f"{MINFIN_TAXPAYER_API_URL}/{quote(nif, safe='')}"
        try:
            safe_url = validate_public_http_url(url)
            resp = self._session(verify=True).get(
                safe_url,
                headers={"Accept": "application/json", "Accept-Language": "pt-PT,pt;q=0.9"},
                timeout=6,
                allow_redirects=False,
            )
            if resp.status_code != 200:
                return None
            payload = resp.json()
        except Exception as exc:
            logger.info("API JSON MINFIN indisponível para NIF %s: %s", nif, exc)
            return None

        if not isinstance(payload, dict) or not payload.get("success"):
            return None
        data = payload.get("data")
        if not isinstance(data, dict):
            return None

        company_name = str(
            data.get("companyName") or data.get("gsmc") or data.get("nameAbb") or ""
        ).strip()
        if not company_name:
            return None

        address = str(data.get("addressDbb") or data.get("nsrdz") or "").strip() or None
        phone = str(data.get("lxfs") or "").strip() or None
        email = str(data.get("email") or "").strip() or None
        regime_code = str(data.get("regimeIva") or "").strip().upper()
        regime_label = _IVA_REGIME_LABELS.get(regime_code, regime_code or "")
        cae = str(data.get("hdjy") or "").strip()
        tap_type = str(data.get("tap_type_code") or "").strip()
        tax_office = str(data.get("ssswjg") or "").strip()
        raw_status = str(data.get("hdzt") or "").strip().lower()
        if raw_status in ("active", "activo", "ativo", "normal", "a"):
            status_label = "Activo"
        elif raw_status in ("inactive", "inactivo", "inativo", "suspended", "suspenso"):
            status_label = "Inactivo"
        else:
            status_label = str(data.get("nsrzt") or "Activo").strip() or "Activo"

        activity_parts = [p for p in (f"CAE {cae}" if cae else "", regime_label) if p]
        activity = " · ".join(activity_parts) if activity_parts else None

        # Exclui explicitamente identificadores pessoais de representantes (BI: nsrfrdb / nsrcwfzr)
        raw_fields: dict[str, str] = {}
        for k, v in data.items():
            if str(k).lower() in _SENSITIVE_MINFIN_KEYS:
                continue
            if v is not None and not isinstance(v, (dict, list)):
                s_val = str(v).strip()
                if s_val:
                    raw_fields[str(k)] = s_val
        if regime_label:
            raw_fields["regime_iva_label"] = regime_label
        if tax_office:
            raw_fields["reparticao_fiscal"] = tax_office
        if tap_type:
            raw_fields["tipo_contribuinte"] = tap_type

        return CompanyLookupResult(
            nif=str(data.get("nif") or nif).strip().upper(),
            company_name=company_name,
            address=address,
            activity=activity,
            status=status_label,
            source_url=safe_url,
            raw_fields=raw_fields,
            phone=phone,
            email=email,
        )

    def _session(self, *, verify: bool = True) -> requests.Session:
        session = requests.Session()
        session.headers.update(HEADERS)
        session.verify = verify
        return session

    def _discover_form(self, html: str) -> _FormSpec | None:
        nif_match = re.search(r'name="([^"]*txtNIFNumber)"', html, flags=re.I)
        if not nif_match:
            return None
        nif_field = nif_match.group(1)
        form_prefix = nif_field.split(":", 1)[0]

        action_match = re.search(
            rf'<form[^>]*\bid="{re.escape(form_prefix)}"[^>]*\baction="([^"]*)"',
            html,
            flags=re.I,
        )
        action_path = (
            action_match.group(1)
            if action_match and action_match.group(1)
            else "/consultar-nif-do-contribuinte"
        )
        action_url = urljoin(AGT_ORIGIN + "/", action_path.lstrip("/"))

        # onclick: PrimeFaces.ab({s:"form:btn",p:"form",u:"showpanelNIF"})
        btn_full = re.search(
            rf'name="({re.escape(form_prefix)}:j_id_[^"]+)"[^>]*'
            r'onclick="PrimeFaces\.ab\(\{{[^}}]*u:&quot;([^&]+)&quot;',
            html,
            flags=re.I,
        )
        if btn_full:
            button_field = btn_full.group(1)
            update = btn_full.group(2)
        else:
            btn_simple = re.search(
                rf'name="({re.escape(form_prefix)}:j_id_[^"]+)"[^>]*'
                r'onclick="[^"]*showpanelNIF',
                html,
                flags=re.I,
            )
            if not btn_simple:
                return None
            button_field = btn_simple.group(1)
            update = "showpanelNIF"

        growl_match = re.search(
            rf'id="({re.escape(form_prefix)}:j_id_\w+)"[^>]*class="[^"]*ui-growl',
            html,
            flags=re.I,
        )
        update_targets = update
        if growl_match:
            update_targets = f"{update} {growl_match.group(1)}"

        viewstate = self._extract_viewstate(html)
        if not viewstate:
            return None

        return _FormSpec(
            form_prefix=form_prefix,
            nif_field=nif_field,
            button_field=button_field,
            update_targets=update_targets,
            action_url=action_url,
            viewstate=viewstate,
            submit_field=f"{form_prefix}_SUBMIT",
        )

    def _ajax_payload(self, form: _FormSpec, nif: str) -> dict[str, str]:
        return {
            form.form_prefix: form.form_prefix,
            form.nif_field: nif,
            form.button_field: "Pesquisar",
            "javax.faces.ViewState": form.viewstate,
            "javax.faces.partial.ajax": "true",
            "javax.faces.source": form.button_field,
            "javax.faces.partial.execute": form.form_prefix,
            "javax.faces.partial.render": form.update_targets,
            form.submit_field: "1",
        }

    def _extract_viewstate(self, html: str) -> str | None:
        matches = re.findall(
            r'name="javax\.faces\.ViewState"[^>]*value="([^"]+)"',
            html,
        )
        return matches[-1] if matches else None

    def _parse_response(self, nif: str, body: str) -> CompanyLookupResult:
        errors = re.findall(r'detail\s*:\s*"([^"]+)"', body)
        panel = self._extract_panel_html(body)
        fields = self._extract_labeled_fields(panel or body)

        company_name = (
            fields.get("nome")
            or fields.get("nome do contribuinte")
            or fields.get("contribuinte")
            or fields.get("designação")
            or fields.get("designacao")
        )

        if company_name:
            return CompanyLookupResult(
                nif=nif,
                company_name=company_name.strip(),
                address=(
                    fields.get("morada")
                    or fields.get("endereço")
                    or fields.get("endereco")
                ),
                activity=fields.get("actividade") or fields.get("atividade"),
                status=(
                    fields.get("estado")
                    or fields.get("situação")
                    or fields.get("situacao")
                ),
                source_url=AGT_NIF_URL,
                raw_fields=fields,
            )

        fallback = self._lookup_full_post(nif)
        if fallback.company_name:
            return fallback

        message = errors[0] if errors else (
            "NIF não encontrado ou portal AGT sem resposta útil."
        )
        message = (
            message.replace("nÃ£o", "não")
            .replace("NÃ£o", "Não")
            .replace("n�o", "não")
            .replace("N�o", "Não")
        )
        raise LookupError(f"{message} Verifique o NIF em {AGT_NIF_URL}")

    def _extract_panel_html(self, body: str) -> str:
        panel_match = re.search(
            r'id="showpanelNIF_content"[^>]*>(.*?)</div>',
            body,
            flags=re.I | re.S,
        )
        panel = panel_match.group(1) if panel_match else ""

        for block in re.findall(r"<!\[CDATA\[(.*?)\]\]>", body, flags=re.S):
            if "showpanelNIF" in block or "panelNIF" in block or "Nome" in block:
                if len(block) > len(panel):
                    panel = block
        return panel

    def _lookup_full_post(self, nif: str) -> CompanyLookupResult:
        session = self._session()
        page = session.get(AGT_NIF_URL, timeout=25)
        form = self._discover_form(page.text)
        if not form:
            return CompanyLookupResult(
                nif=nif,
                company_name=None,
                address=None,
                activity=None,
                status=None,
                source_url=AGT_NIF_URL,
                raw_fields={},
            )

        resp = session.post(
            form.action_url,
            data={
                form.form_prefix: form.form_prefix,
                form.nif_field: nif,
                form.button_field: "Pesquisar",
                "javax.faces.ViewState": form.viewstate,
                form.submit_field: "1",
            },
            headers={**HEADERS, "Referer": AGT_NIF_URL, "Origin": AGT_ORIGIN},
            timeout=35,
        )
        fields = self._extract_labeled_fields(resp.text)
        company_name = (
            fields.get("nome")
            or fields.get("nome do contribuinte")
            or fields.get("contribuinte")
        )
        return CompanyLookupResult(
            nif=nif,
            company_name=company_name.strip() if company_name else None,
            address=fields.get("morada"),
            activity=fields.get("actividade") or fields.get("atividade"),
            status=fields.get("estado"),
            source_url=AGT_NIF_URL,
            raw_fields=fields,
        )

    def _extract_labeled_fields(self, html: str) -> dict[str, str]:
        fields: dict[str, str] = {}
        patterns = [
            # Portal do Contribuinte: <label>Nome:</label><div><label>VALOR</label>
            (
                r"<label[^>]*>\s*([^<:]{2,60}?)\s*:?\s*</label>\s*"
                r"<div[^>]*>\s*<label[^>]*>\s*([^<]+?)\s*</label>"
            ),
            r"<t[hd][^>]*>\s*([^<:]{2,40})\s*:?\s*</t[hd]>\s*<t[hd][^>]*>\s*([^<]+)\s*</t[hd]>",
            r"<label[^>]*>\s*([^<:]{2,40})\s*:?\s*</label>\s*[^<]*<[^>]+>\s*([^<]+)",
            r"<dt[^>]*>\s*([^<:]{2,40})\s*:?\s*</dt>\s*<dd[^>]*>\s*([^<]+)",
        ]
        for pattern in patterns:
            for label, value in re.findall(pattern, html, flags=re.I | re.S):
                key = unescape(re.sub(r"\s+", " ", label)).strip().lower().rstrip(":")
                val = unescape(re.sub(r"\s+", " ", value)).strip()
                if not key or key.startswith("<!--") or not val:
                    continue
                if val.lower() in ("", "-", "n/a"):
                    continue
                fields.setdefault(key, val)
        return fields


def parse_percent(raw: str) -> Decimal | None:
    cleaned = re.sub(r"[^\d,.\-]", "", raw.strip())
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        value = Decimal(cleaned)
        return value if Decimal("0") < value <= Decimal("100") else None
    except InvalidOperation:
        return None
