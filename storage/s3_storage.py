"""S3 implementation of storage interface."""

from typing import List, Dict
import boto3
from botocore.exceptions import ClientError

from .base import StorageInterface


class S3Storage(StorageInterface):
    """S3 implementation for fetching files from AWS S3."""
    
    def __init__(self, bucket_name: str, prefix: str = "", **kwargs):
        """
        Creates boto3 S3 client and stores bucket name plus optional key prefix for all operations.
        
        Args:
            bucket_name: Name of the S3 bucket
            prefix: Optional prefix for all keys (e.g. "submissions/")
            **kwargs: Additional boto3 S3 client configuration (region_name, endpoint_url, etc.)
        """
        self.bucket_name = bucket_name
        self.prefix = prefix.rstrip("/") + "/" if prefix else ""
        self._client = boto3.client("s3", **kwargs)
    
    def _resolve_key(self, key: str) -> str:
        """Prepends the configured prefix to the key if it is not already present."""
        if self.prefix and not key.startswith(self.prefix):
            return self.prefix + key.lstrip("/")
        return key
    
    def fetch_file(self, key: str) -> str:
        """
        Downloads one S3 object via GetObject and returns its body as a utf-8 string.
        
        Args:
            key: S3 object key (path to file)
            
        Returns:
            File contents as string (decoded as utf-8)
            
        Raises:
            ClientError: If the object does not exist or cannot be accessed
        """
        resolved_key = self._resolve_key(key)
        response = self._client.get_object(Bucket=self.bucket_name, Key=resolved_key)
        return response["Body"].read().decode("utf-8")
    
    def fetch_batch(self, keys: List[str]) -> Dict[str, str]:
        """
        Fetches each key via fetch_file; skips failures and returns a key->content map.
        
        Args:
            keys: List of S3 object keys
            
        Returns:
            Dictionary mapping keys to file contents. Keys that fail to fetch are omitted.
        """
        result = {}
        for key in keys:
            try:
                result[key] = self.fetch_file(key)
            except ClientError:
                # Skip failed fetches; caller can check for missing keys
                pass
        return result
    
    def fetch_folder(self, folder_prefix: str) -> Dict[str, str]:
        """
        Lists all objects under the prefix with list_objects_v2, then fetches each via fetch_batch.
        
        Args:
            folder_prefix: S3 prefix (e.g. "submissions/batch_001/") - objects under this path are fetched
            
        Returns:
            Dictionary mapping object keys to file contents
        """
        prefix = self._resolve_key(folder_prefix)
        if not prefix.endswith("/"):
            prefix += "/"
        
        paginator = self._client.get_paginator("list_objects_v2")
        keys = []
        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                # Skip directory placeholders
                if not key.endswith("/"):
                    keys.append(key)
        
        return self.fetch_batch(keys)
