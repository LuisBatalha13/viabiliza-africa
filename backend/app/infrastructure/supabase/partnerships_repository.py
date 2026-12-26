"""Repositório Supabase para Parcerias Institucionais, Anexos de Contacto & Feed Público."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import re
from typing import Any
from uuid import UUID

from supabase import Client

from app.domain.catalog.partnerships_catalog import (
    ALLOWED_ATTACHMENT_MIMES,
    MAX_ATTACHMENT_BYTES,
    PARTNERSHIP_DOCUMENT_TYPES,
    PARTNERSHIP_STATUSES,
    PARTNER_TYPES,
    PUBLIC_FEED_ACTIVE_STATUSES,
)
from app.infrastructure.supabase.response_helpers import get_rows

_DATA_URI_RE = re.compile(r"^data:([^;]+);base64,(.+)$", re.DOTALL)
_SAFE_LOGO_URI_RE = re.compile(r"^data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=\s]+$", re.IGNORECASE)


def _clean_logo_data_uri(raw_val: Any) -> str | None:
    if not isinstance(raw_val, str):
        return None
    cleaned = raw_val.strip() or None
    if not cleaned:
        return None
    if len(cleaned) > 650_000:
        raise ValueError("Logótipo excede o tamanho máximo suportado.")
    if not _SAFE_LOGO_URI_RE.match(cleaned):
        raise ValueError("Logótipo inválido: utilize apenas imagem PNG, JPEG ou WEBP em Base64.")
    return cleaned


def _clean_website_url(raw_val: Any) -> str | None:
    if not raw_val:
        return None
    cleaned = str(raw_val).strip()[:300]
    if cleaned and not cleaned.lower().startswith(("http://", "https://")):
        raise ValueError("Website institucional deve começar por http:// ou https://.")
    return cleaned or None


def _is_missing_partnerships_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "institutional_partnerships" in msg
        or "partnership_attachments" in msg
        or "42p01" in msg
        or "pgrst205" in msg
        or "does not exist" in msg
    )


def decode_and_validate_attachment(
    *,
    file_name: str,
    mime_type: str | None,
    raw_b64_or_data_uri: str,
) -> tuple[str, str, int]:
    """Valida tipo MIME e tamanho (<= 2 MB) e devolve (mime_type, clean_b64, size_bytes)."""
    raw = (raw_b64_or_data_uri or "").strip()
    detected_mime = (mime_type or "").strip().lower()
    m = _DATA_URI_RE.match(raw)
    if m:
        if not detected_mime:
            detected_mime = m.group(1).strip().lower()
        b64_payload = re.sub(r"\s+", "", m.group(2))
    else:
        b64_payload = re.sub(r"\s+", "", raw)

    if not detected_mime:
        fn_low = (file_name or "").lower()
        if fn_low.endswith(".pdf"):
            detected_mime = "application/pdf"
        elif fn_low.endswith(".png"):
            detected_mime = "image/png"
        elif fn_low.endswith((".jpg", ".jpeg")):
            detected_mime = "image/jpeg"
        elif fn_low.endswith(".webp"):
            detected_mime = "image/webp"
        elif fn_low.endswith(".docx"):
            detected_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    if detected_mime not in ALLOWED_ATTACHMENT_MIMES:
        raise ValueError(
            "Formato de anexo não suportado. Utilize PDF, PNG, JPEG, WEBP ou DOCX."
        )

    max_b64_len = ((MAX_ATTACHMENT_BYTES * 4) // 3) + 64
    if len(b64_payload) > max_b64_len:
        raise ValueError("Anexo excede o limite máximo permitido de 2 MB.")
    try:
        decoded = base64.b64decode(b64_payload, validate=True)
    except Exception as exc:
        raise ValueError("Conteúdo Base64 do anexo inválido.") from exc

    size_bytes = len(decoded)
    if size_bytes <= 0:
        raise ValueError("O ficheiro anexo está vazio.")
    if size_bytes > MAX_ATTACHMENT_BYTES:
        raise ValueError("Anexo excede o limite máximo permitido de 2 MB.")

    return detected_mime, b64_payload, size_bytes


class SupabasePartnershipsRepository:
    PARTNERSHIPS_TABLE = "institutional_partnerships"
    ATTACHMENTS_TABLE = "partnership_attachments"
    _PARTNERSHIPS_COLS = "acronym,address,contact_email,contact_name,contact_phone,country,created_at,created_by,ecosystem_role,id,institution_name,logo_data_uri,notes,owner_department,partner_type,priority_tier,program_focus,protocol_expires_at,protocol_signed_at,protocol_years,show_in_public_feed,source,status,strategic_benefit,tagline,updated_at,website_url"

    def __init__(self, client: Client) -> None:
        self._client = client

    def list_partnerships(
        self,
        *,
        status: str | None = None,
        partner_type: str | None = None,
        country: str | None = None,
        priority_tier: str | None = None,
        search: str | None = None,
        public_only: bool = False,
        limit: int = 120,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.PARTNERSHIPS_TABLE)
                .select(self._PARTNERSHIPS_COLS, count="exact")
                .order("created_at", desc=True)
                .limit(limit)
            )
            if status and status in PARTNERSHIP_STATUSES:
                q = q.eq("status", status)
            if partner_type and partner_type in PARTNER_TYPES:
                q = q.eq("partner_type", partner_type)
            if country and country.strip().upper() != "ALL":
                q = q.eq("country", country.strip().upper())
            if priority_tier:
                q = q.eq("priority_tier", priority_tier.strip().lower())
            if public_only:
                q = q.eq("show_in_public_feed", True)
            res = q.execute()
            rows = get_rows(res)
            if public_only:
                rows = [r for r in rows if str(r.get("status") or "") in PUBLIC_FEED_ACTIVE_STATUSES]
            if search:
                needle = search.strip().lower()
                rows = [
                    r
                    for r in rows
                    if needle in str(r.get("institution_name") or "").lower()
                    or needle in str(r.get("acronym") or "").lower()
                    or needle in str(r.get("program_focus") or "").lower()
                    or needle in str(r.get("ecosystem_role") or "").lower()
                    or needle in str(r.get("contact_email") or "").lower()
                ]
            att_counts = self._attachment_counts_by_partnership()
            for r in rows:
                r["attachments_count"] = att_counts.get(str(r.get("id")), 0)
            total = len(rows) if (search or public_only or (country and country.strip().upper() != "ALL")) else int(getattr(res, "count", None) or len(rows))
            return {"items": rows, "total": total, "migration_required": False}
        except Exception as exc:
            if _is_missing_partnerships_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def _attachment_counts_by_partnership(self) -> dict[str, int]:
        try:
            res = self._client.table(self.ATTACHMENTS_TABLE).select("id,partnership_id").limit(1000).execute()
            counts: dict[str, int] = {}
            for row in get_rows(res):
                pid = str(row.get("partnership_id") or "")
                if pid:
                    counts[pid] = counts.get(pid, 0) + 1
            return counts
        except Exception:
            return {}

    def get_partnership(self, partnership_id: UUID | str) -> dict[str, Any] | None:
        try:
            res = self._client.table(self.PARTNERSHIPS_TABLE).select(self._PARTNERSHIPS_COLS).eq("id", str(partnership_id)).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_partnerships_table(exc):
                return None
            raise

    def create_partnership(
        self,
        payload: dict[str, Any],
        *,
        created_by: UUID | None = None,
    ) -> dict[str, Any]:
        ptype = str(payload.get("partner_type") or "professional_order").strip().lower()
        if ptype not in PARTNER_TYPES:
            ptype = "other"
        status = str(payload.get("status") or "prospect").strip().lower()
        if status not in PARTNERSHIP_STATUSES:
            status = "prospect"
        logo_uri = _clean_logo_data_uri(payload.get("logo_data_uri"))
        raw_website = _clean_website_url(payload.get("website_url"))

        row = {
            "institution_name": str(payload["institution_name"]).strip()[:220],
            "acronym": (str(payload["acronym"]).strip()[:40] if payload.get("acronym") else None),
            "partner_type": ptype,
            "program_focus": (str(payload["program_focus"]).strip()[:160] if payload.get("program_focus") else None),
            "country": str(payload.get("country") or "AO").strip().upper()[:10],
            "contact_name": (str(payload["contact_name"]).strip()[:200] if payload.get("contact_name") else None),
            "contact_email": str(payload["contact_email"]).strip().lower()[:200],
            "contact_phone": (str(payload["contact_phone"]).strip()[:40] if payload.get("contact_phone") else None),
            "website_url": raw_website,
            "logo_data_uri": logo_uri,
            "tagline": (str(payload["tagline"]).strip()[:240] if payload.get("tagline") else None),
            "status": status,
            "show_in_public_feed": bool(payload.get("show_in_public_feed", False)),
            "protocol_years": max(1, min(int(payload.get("protocol_years") or 3), 20)),
            "protocol_signed_at": payload.get("protocol_signed_at") or None,
            "protocol_expires_at": payload.get("protocol_expires_at") or None,
            "source": str(payload.get("source") or "summit_portal")[:32],
            "notes": (str(payload["notes"]).strip()[:2500] if payload.get("notes") else None),
            "created_by": str(created_by) if created_by else None,
        }
        if payload.get("priority_tier"):
            row["priority_tier"] = str(payload["priority_tier"]).strip().lower()[:24]
        if payload.get("ecosystem_role"):
            row["ecosystem_role"] = str(payload["ecosystem_role"]).strip()[:240]
        if payload.get("strategic_benefit"):
            row["strategic_benefit"] = str(payload["strategic_benefit"]).strip()[:240]
        if payload.get("owner_department"):
            row["owner_department"] = str(payload["owner_department"]).strip().lower()[:40]
        if payload.get("address"):
            row["address"] = str(payload["address"]).strip()[:600]
        res = self._client.table(self.PARTNERSHIPS_TABLE).insert(row).execute()
        rows = get_rows(res)
        return rows[0] if rows else row

    def update_partnership(self, partnership_id: UUID | str, patch: dict[str, Any]) -> dict[str, Any] | None:
        clean: dict[str, Any] = {}
        for k in (
            "institution_name",
            "acronym",
            "program_focus",
            "contact_name",
            "contact_phone",
            "tagline",
            "notes",
            "protocol_signed_at",
            "protocol_expires_at",
            "priority_tier",
            "ecosystem_role",
            "strategic_benefit",
            "owner_department",
            "address",
        ):
            if k in patch:
                clean[k] = patch[k]
        if "website_url" in patch:
            clean["website_url"] = _clean_website_url(patch.get("website_url"))
        if "contact_email" in patch and patch["contact_email"]:
            clean["contact_email"] = str(patch["contact_email"]).strip().lower()[:200]
        if "country" in patch and patch["country"]:
            clean["country"] = str(patch["country"]).strip().upper()[:10]
        if "partner_type" in patch and patch["partner_type"] in PARTNER_TYPES:
            clean["partner_type"] = patch["partner_type"]
        if "status" in patch and patch["status"] in PARTNERSHIP_STATUSES:
            clean["status"] = patch["status"]
        if "show_in_public_feed" in patch:
            clean["show_in_public_feed"] = bool(patch["show_in_public_feed"])
        if "protocol_years" in patch and patch["protocol_years"] is not None:
            clean["protocol_years"] = max(1, min(int(patch["protocol_years"]), 20))
        if "logo_data_uri" in patch:
            clean["logo_data_uri"] = _clean_logo_data_uri(patch.get("logo_data_uri"))
        if not clean:
            return self.get_partnership(partnership_id)
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        res = self._client.table(self.PARTNERSHIPS_TABLE).update(clean).eq("id", str(partnership_id)).execute()
        rows = get_rows(res)
        return rows[0] if rows else None

    def delete_partnership(self, partnership_id: UUID | str) -> bool:
        res = self._client.table(self.PARTNERSHIPS_TABLE).delete().eq("id", str(partnership_id)).execute()
        return len(get_rows(res)) > 0

    def list_attachments(
        self,
        *,
        partnership_id: UUID | str | None = None,
        marketing_contact_id: UUID | str | None = None,
    ) -> dict[str, Any]:
        try:
            q = (
                self._client.table(self.ATTACHMENTS_TABLE)
                .select(
                    "id,partnership_id,marketing_contact_id,document_type,title,file_name,mime_type,file_size_bytes,uploaded_by_label,notes,created_at"
                )
                .order("created_at", desc=True)
                .limit(200)
            )
            if partnership_id:
                q = q.eq("partnership_id", str(partnership_id))
            if marketing_contact_id:
                q = q.eq("marketing_contact_id", str(marketing_contact_id))
            res = q.execute()
            rows = get_rows(res)
            return {"items": rows, "total": len(rows), "migration_required": False}
        except Exception as exc:
            if _is_missing_partnerships_table(exc):
                return {"items": [], "total": 0, "migration_required": True}
            raise

    def get_attachment(self, attachment_id: UUID | str, *, include_data: bool = False) -> dict[str, Any] | None:
        cols = "*" if include_data else "id,partnership_id,marketing_contact_id,document_type,title,file_name,mime_type,file_size_bytes,uploaded_by_label,notes,created_at"
        try:
            res = self._client.table(self.ATTACHMENTS_TABLE).select(cols).eq("id", str(attachment_id)).limit(1).execute()
            rows = get_rows(res)
            return rows[0] if rows else None
        except Exception as exc:
            if _is_missing_partnerships_table(exc):
                return None
            raise

    def add_attachment(self, payload: dict[str, Any]) -> dict[str, Any]:
        pid = payload.get("partnership_id")
        cid = payload.get("marketing_contact_id")
        if not pid and not cid:
            raise ValueError("Indique a parceria ou contacto institucional a associar ao anexo.")

        file_name = str(payload.get("file_name") or "documento.pdf").strip()[:220]
        doc_type = str(payload.get("document_type") or "outreach_letter").strip().lower()
        if doc_type not in PARTNERSHIP_DOCUMENT_TYPES:
            doc_type = "other"

        mime_type, b64_payload, size_bytes = decode_and_validate_attachment(
            file_name=file_name,
            mime_type=payload.get("mime_type"),
            raw_b64_or_data_uri=str(payload.get("file_data_b64") or ""),
        )

        row = {
            "partnership_id": str(pid) if pid else None,
            "marketing_contact_id": str(cid) if cid else None,
            "document_type": doc_type,
            "title": str(payload.get("title") or file_name).strip()[:200],
            "file_name": file_name,
            "mime_type": mime_type,
            "file_size_bytes": size_bytes,
            "file_data_b64": b64_payload,
            "uploaded_by_label": (str(payload["uploaded_by_label"])[:160] if payload.get("uploaded_by_label") else None),
            "notes": (str(payload["notes"])[:1000] if payload.get("notes") else None),
        }
        res = self._client.table(self.ATTACHMENTS_TABLE).insert(row).execute()
        rows = get_rows(res)
        saved = rows[0] if rows else row
        return {k: v for k, v in saved.items() if k != "file_data_b64"}

    def delete_attachment(self, attachment_id: UUID | str) -> bool:
        res = self._client.table(self.ATTACHMENTS_TABLE).delete().eq("id", str(attachment_id)).execute()
        return len(get_rows(res)) > 0

    def list_public_partners_feed(self, *, summit_sponsors: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Feed público de publicidade contendo todas as instituições parceiras activas/publicadas."""
        res = self.list_partnerships(public_only=True, limit=120)
        items: list[dict[str, Any]] = []
        seen_names: set[str] = set()
        for p in res.get("items") or []:
            name = str(p.get("institution_name") or "").strip()
            if not name:
                continue
            seen_names.add(name.lower())
            items.append(
                {
                    "id": str(p.get("id") or ""),
                    "institution_name": name,
                    "acronym": p.get("acronym") or "",
                    "partner_type": p.get("partner_type") or "professional_order",
                    "program_focus": p.get("program_focus") or "",
                    "country": p.get("country") or "AO",
                    "website_url": p.get("website_url") or "",
                    "logo_data_uri": p.get("logo_data_uri") or "",
                    "tagline": p.get("tagline") or "",
                    "status": p.get("status") or "active_partner",
                    "kind": "institutional_partnership",
                }
            )

        for sp in summit_sponsors or []:
            if str(sp.get("status") or "") not in {"confirmed", "paid"}:
                continue
            org = str(sp.get("organization_name") or "").strip()
            if not org or org.lower() in seen_names:
                continue
            seen_names.add(org.lower())
            items.append(
                {
                    "id": str(sp.get("id") or ""),
                    "institution_name": org,
                    "acronym": "",
                    "partner_type": sp.get("tier") or "institutional_partner",
                    "program_focus": f"Summit 2028 · {str(sp.get('tier') or 'partner').replace('_', ' ').title()}",
                    "country": sp.get("country") or "AO",
                    "website_url": "",
                    "logo_data_uri": "",
                    "tagline": "",
                    "status": str(sp.get("status") or "confirmed"),
                    "kind": "summit_sponsor",
                }
            )

        return {
            "items": items,
            "total": len(items),
            "migration_required": bool(res.get("migration_required", False)),
        }
