import logging
import os
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from supabase import Client

logger = logging.getLogger(__name__)

from app.domain.entities.report import BankReportSubmission, Report, ReportShareLink
from app.domain.enums.bank_code import BankCode
from app.domain.enums.report_language import ReportLanguage
from app.domain.enums.report_type import ReportType
from app.domain.repositories.report_repository import (
    IBankSubmissionRepository,
    IReportRepository,
    IReportShareRepository,
)
from app.infrastructure.supabase.response_helpers import get_rows, get_single_row


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _map_report(row: dict) -> Report:
    return Report(
        id=UUID(row["id"]),
        project_id=UUID(row["project_id"]),
        report_type=ReportType(row["report_type"]),
        language=ReportLanguage(row["language"]),
        currency=row["currency"],
        title=row["title"],
        verification_hash=row["verification_hash"],
        pdf_storage_path=row["pdf_storage_path"],
        file_size_bytes=row["file_size_bytes"],
        qr_code_data=row.get("qr_code_data"),
        qr_code_image=row.get("qr_code_image"),
        metadata=row.get("metadata") or {},
        generated_by=UUID(row["generated_by"]),
        created_at=_parse_dt(row["created_at"]),
    )


class FileReportStorage:
    """Armazenamento local de PDFs (pode migrar para Supabase Storage)."""

    def __init__(self, base_dir: str | None = None) -> None:
        import tempfile
        default_dir = (
            "/tmp/storage/reports"
            if (os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
            else "storage/reports"
        )
        self._base = Path(base_dir or os.getenv("REPORT_STORAGE_DIR", default_dir))
        try:
            self._base.mkdir(parents=True, exist_ok=True)
        except OSError:
            self._base = Path(tempfile.gettempdir()) / "storage" / "reports"
            self._base.mkdir(parents=True, exist_ok=True)

    def write(self, relative_path: str, content: bytes) -> None:
        path = self._base / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def read(self, relative_path: str) -> bytes:
        return (self._base / relative_path).read_bytes()


class SupabaseReportRepository(IReportRepository):
    TABLE = "reports"
    _COLS = "created_at,currency,file_size_bytes,generated_by,id,language,metadata,pdf_storage_path,project_id,qr_code_data,qr_code_image,report_type,title,verification_hash"
    STORAGE_BUCKET = os.getenv("SUPABASE_REPORTS_BUCKET", "reports").strip() or "reports"

    def __init__(self, client: Client, storage: FileReportStorage | None = None) -> None:
        self._client = client
        self._storage = storage or FileReportStorage()
        self._bucket_checked = False

    def _ensure_bucket(self) -> None:
        if self._bucket_checked:
            return
        try:
            self._client.storage.create_bucket(
                self.STORAGE_BUCKET,
                options={"public": False},
            )
        except Exception:
            # Bucket já existe ou o client não tem permissão para criar; tenta upload na mesma
            pass
        self._bucket_checked = True

    def _upload_remote(self, storage_path: str, content: bytes) -> None:
        lower = storage_path.lower()
        if lower.endswith(".docx"):
            ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif lower.endswith(".pptx"):
            ctype = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        elif lower.endswith(".xlsx"):
            ctype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        else:
            ctype = "application/pdf"
        try:
            self._ensure_bucket()
            self._client.storage.from_(self.STORAGE_BUCKET).upload(
                storage_path,
                content,
                file_options={"content-type": ctype, "upsert": "true"},
            )
        except Exception as exc:
            logger.warning("Upload para Supabase Storage falhou (%s); mantido cache local: %s", storage_path, exc)

    def _download_remote(self, storage_path: str) -> bytes | None:
        try:
            data = self._client.storage.from_(self.STORAGE_BUCKET).download(storage_path)
            if isinstance(data, (bytes, bytearray)) and len(data) > 0:
                return bytes(data)
        except Exception as exc:
            logger.warning("Download do Supabase Storage indisponível (%s): %s", storage_path, exc)
        return None

    def find_by_id(self, report_id: UUID) -> Report | None:
        response = (
            self._client.table(self.TABLE).select(self._COLS).eq("id", str(report_id)).limit(1).execute()
        )
        row = get_single_row(response)
        return _map_report(row) if row else None

    def find_by_project(self, project_id: UUID, *, limit: int = 20) -> list[Report]:
        response = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("project_id", str(project_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [_map_report(r) for r in get_rows(response)]

    def find_by_verification_hash(self, verification_hash: str) -> Report | None:
        response = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("verification_hash", verification_hash)
            .limit(1)
            .execute()
        )
        row = get_single_row(response)
        return _map_report(row) if row else None

    def create(
        self,
        *,
        project_id: UUID,
        report_type: ReportType,
        language: ReportLanguage,
        currency: str,
        title: str,
        verification_hash: str,
        pdf_storage_path: str,
        file_size_bytes: int,
        qr_code_data: str | None,
        qr_code_image: str | None,
        metadata: dict,
        generated_by: UUID,
    ) -> Report:
        payload = {
            "project_id": str(project_id),
            "report_type": report_type.value,
            "language": language.value,
            "currency": currency,
            "title": title,
            "verification_hash": verification_hash,
            "pdf_storage_path": pdf_storage_path,
            "file_size_bytes": file_size_bytes,
            "qr_code_data": qr_code_data,
            "qr_code_image": qr_code_image,
            "metadata": metadata,
            "generated_by": str(generated_by),
        }
        response = self._client.table(self.TABLE).insert(payload).execute()
        row = get_single_row(response)
        return _map_report(row)

    def read_pdf_bytes(self, storage_path: str) -> bytes:
        try:
            return self._storage.read(storage_path)
        except (FileNotFoundError, OSError):
            remote = self._download_remote(storage_path)
            if remote is not None:
                try:
                    self._storage.write(storage_path, remote)
                except OSError:
                    pass
                return remote
            raise

    def write_pdf_bytes(self, storage_path: str, content: bytes) -> None:
        self._storage.write(storage_path, content)
        self._upload_remote(storage_path, content)

    def store_pdf(self, project_id: UUID, content: bytes) -> str:
        rel = f"{project_id}/{uuid4()}.pdf"
        self.write_pdf_bytes(rel, content)
        return rel


class SupabaseReportShareRepository(IReportShareRepository):
    TABLE = "report_share_links"
    _COLS = "created_at,created_by,expires_at,id,report_id,token"

    def __init__(self, client: Client) -> None:
        self._client = client

    def find_by_token(self, token: str) -> ReportShareLink | None:
        response = (
            self._client.table(self.TABLE).select(self._COLS).eq("token", token).limit(1).execute()
        )
        row = get_single_row(response)
        if not row:
            return None
        return ReportShareLink(
            id=UUID(row["id"]),
            report_id=UUID(row["report_id"]),
            token=row["token"],
            expires_at=_parse_dt(row["expires_at"]),
            created_by=UUID(row["created_by"]),
            created_at=_parse_dt(row["created_at"]),
        )

    def create(
        self,
        *,
        report_id: UUID,
        token: str,
        expires_at: datetime,
        created_by: UUID,
    ) -> ReportShareLink:
        payload = {
            "report_id": str(report_id),
            "token": token,
            "expires_at": expires_at.isoformat(),
            "created_by": str(created_by),
        }
        response = self._client.table(self.TABLE).insert(payload).execute()
        row = get_single_row(response)
        return ReportShareLink(
            id=UUID(row["id"]),
            report_id=UUID(row["report_id"]),
            token=row["token"],
            expires_at=_parse_dt(row["expires_at"]),
            created_by=UUID(row["created_by"]),
            created_at=_parse_dt(row["created_at"]),
        )


class SupabaseBankSubmissionRepository(IBankSubmissionRepository):
    TABLE = "bank_report_submissions"
    _COLS = "bank_code,created_at,external_ref,id,project_id,report_id,request_payload,response_payload,status,submitted_by"

    def __init__(self, client: Client) -> None:
        self._client = client

    def create(
        self,
        *,
        report_id: UUID,
        project_id: UUID,
        bank_code: BankCode,
        status: str,
        request_payload: dict,
        response_payload: dict,
        external_ref: str | None,
        submitted_by: UUID,
    ) -> BankReportSubmission:
        payload = {
            "report_id": str(report_id),
            "project_id": str(project_id),
            "bank_code": bank_code.value,
            "status": status,
            "request_payload": request_payload,
            "response_payload": response_payload,
            "external_ref": external_ref,
            "submitted_by": str(submitted_by),
        }
        response = self._client.table(self.TABLE).insert(payload).execute()
        row = get_single_row(response)
        return BankReportSubmission(
            id=UUID(row["id"]),
            report_id=UUID(row["report_id"]),
            project_id=UUID(row["project_id"]),
            bank_code=BankCode(row["bank_code"]),
            status=row["status"],
            request_payload=row["request_payload"],
            response_payload=row["response_payload"],
            external_ref=row.get("external_ref"),
            submitted_by=UUID(row["submitted_by"]),
            created_at=_parse_dt(row["created_at"]),
        )

    def find_by_project(self, project_id: UUID, *, limit: int = 20) -> list[BankReportSubmission]:
        response = (
            self._client.table(self.TABLE)
            .select(self._COLS)
            .eq("project_id", str(project_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        results = []
        for row in get_rows(response):
            results.append(
                BankReportSubmission(
                    id=UUID(row["id"]),
                    report_id=UUID(row["report_id"]),
                    project_id=UUID(row["project_id"]),
                    bank_code=BankCode(row["bank_code"]),
                    status=row["status"],
                    request_payload=row["request_payload"],
                    response_payload=row["response_payload"],
                    external_ref=row.get("external_ref"),
                    submitted_by=UUID(row["submitted_by"]),
                    created_at=_parse_dt(row["created_at"]),
                )
            )
        return results
