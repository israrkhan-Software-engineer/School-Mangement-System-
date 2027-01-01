from pathlib import Path
from uuid import uuid4

from app.config import settings


class StorageError(Exception):
    pass


def save_document(
    *,
    tenant_id: str,
    filename: str,
    content: bytes,
    allowed_extensions: set[str] | None = None,
    max_bytes: int = 10 * 1024 * 1024,
) -> str:
    if len(content) > max_bytes:
        raise StorageError("File exceeds size limit")
    suffix = Path(filename).suffix.lower()
    if allowed_extensions and suffix not in allowed_extensions:
        raise StorageError("File type is not allowed")
    if settings.storage_backend == "s3":
        return _save_s3(
            tenant_id=tenant_id,
            filename=filename,
            content=content,
            suffix=suffix,
        )
    if settings.storage_backend != "local":
        raise StorageError("S3-compatible storage adapter is not configured")

    root = Path(settings.local_storage_root).resolve()
    tenant_root = root / tenant_id
    tenant_root.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid4().hex}{suffix}"
    path = tenant_root / safe_name
    path.write_bytes(content)
    return str(path.relative_to(root)).replace("\\", "/")


def validate_file_magic(filename: str, head: bytes) -> None:
    suffix = Path(filename).suffix.lower()
    signatures = {
        ".pdf": (b"%PDF-",),
        ".png": (b"\x89PNG\r\n\x1a\n",),
        ".jpg": (b"\xff\xd8\xff",),
        ".jpeg": (b"\xff\xd8\xff",),
    }
    if suffix in signatures and not any(head.startswith(signature) for signature in signatures[suffix]):
        raise StorageError("File content does not match its extension")
    if suffix in {".doc", ".docx", ".xlsx"}:
        if not head.startswith(b"PK\x03\x04") and not head.startswith(b"\xd0\xcf\x11\xe0"):
            raise StorageError("File content does not match its extension")


def open_document(*, tenant_id: str, storage_key: str) -> bytes:
    if settings.storage_backend == "s3":
        if not storage_key.startswith(f"{tenant_id}/"):
            raise StorageError("Invalid storage key")
        return _open_s3(storage_key)
    if settings.storage_backend != "local":
        raise StorageError("S3-compatible storage adapter is not configured")
    root = Path(settings.local_storage_root).resolve()
    path = (root / storage_key).resolve()
    if path.parent != root / tenant_id and root / tenant_id not in path.parents:
        raise StorageError("Invalid storage key")
    if not path.is_file():
        raise StorageError("Document not found")
    return path.read_bytes()


def _save_s3(*, tenant_id: str, filename: str, content: bytes, suffix: str) -> str:
    try:
        import boto3
    except ImportError as exc:
        raise StorageError("S3 storage dependencies are not configured") from exc
    if not settings.s3_bucket:
        raise StorageError("S3 bucket is not configured")
    key = f"{tenant_id}/{uuid4().hex}{suffix}"
    client_kwargs = {"region_name": settings.s3_region}
    if settings.s3_endpoint_url:
        client_kwargs["endpoint_url"] = settings.s3_endpoint_url
    if settings.s3_access_key:
        client_kwargs["aws_access_key_id"] = settings.s3_access_key
        client_kwargs["aws_secret_access_key"] = (
            settings.s3_secret_key.get_secret_value()
            if settings.s3_secret_key
            else None
        )
    boto3.client("s3", **client_kwargs).put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=content,
        ContentType="application/octet-stream",
    )
    return key


def _open_s3(storage_key: str) -> bytes:
    try:
        import boto3
    except ImportError as exc:
        raise StorageError("S3 storage dependencies are not configured") from exc
    if not settings.s3_bucket:
        raise StorageError("S3 bucket is not configured")
    client_kwargs = {"region_name": settings.s3_region}
    if settings.s3_endpoint_url:
        client_kwargs["endpoint_url"] = settings.s3_endpoint_url
    if settings.s3_access_key:
        client_kwargs["aws_access_key_id"] = settings.s3_access_key
        client_kwargs["aws_secret_access_key"] = (
            settings.s3_secret_key.get_secret_value()
            if settings.s3_secret_key
            else None
        )
    response = boto3.client("s3", **client_kwargs).get_object(
        Bucket=settings.s3_bucket,
        Key=storage_key,
    )
    return response["Body"].read()
