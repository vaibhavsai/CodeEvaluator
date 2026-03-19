"""Storage abstraction layer for fetching submission files."""

from .base import StorageInterface
from .local_storage import LocalStorage

__all__ = ["StorageInterface", "LocalStorage", "S3Storage"]

try:
    from .s3_storage import S3Storage
except ImportError:
    S3Storage = None  # boto3 not installed
