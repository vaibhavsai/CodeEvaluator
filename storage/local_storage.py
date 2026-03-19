"""Local filesystem implementation of storage interface."""

from pathlib import Path
from typing import List, Dict

from .base import StorageInterface


class LocalStorage(StorageInterface):
    """Fetches files from local filesystem. Keys are paths relative to base_path."""

    def __init__(self, base_path: str):
        """
        base_path: Root directory for all file lookups (e.g. project root or submissions/)
        """
        self.base_path = Path(base_path).resolve()

    def _resolve_path(self, key: str) -> Path:
        """Resolves key to absolute path, ensuring it stays under base_path."""
        path = (self.base_path / key).resolve()
        if not str(path).startswith(str(self.base_path)):
            raise ValueError(f"Path escapes base: {key}")
        return path

    def fetch_file(self, key: str) -> str:
        """
        Reads a single file from local storage.
        """
        path = self._resolve_path(key)
        return path.read_text(encoding="utf-8")

    def fetch_batch(self, keys: List[str]) -> Dict[str, str]:
        """
        Fetches each key; skips missing files.
        """
        result = {}
        for key in keys:
            try:
                result[key] = self.fetch_file(key)
            except (FileNotFoundError, OSError):
                pass
        return result

    def fetch_folder(self, folder: str) -> Dict[str, str]:
        """
        Lists all files under folder (recursive), then fetches each.
        """
        dir_path = self._resolve_path(folder)
        if not dir_path.is_dir():
            return {}
        code_extensions = {".cpp", ".cc", ".cxx", ".c", ".py", ".java", ".js", ".ts", ".go", ".rs"}
        keys = []
        for p in dir_path.rglob("*"):
            if p.is_file() and p.suffix.lower() in code_extensions:
                keys.append(str(p.relative_to(self.base_path)))
        return self.fetch_batch(keys)
