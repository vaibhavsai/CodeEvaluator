"""Abstract base class for storage interfaces."""

from abc import ABC, abstractmethod
from typing import List, Dict


class StorageInterface(ABC):
    """Abstract interface for fetching submission files."""
    
    @abstractmethod
    def fetch_file(self, key: str) -> str:
        """
        Fetch a single file from storage.
        
        Args:
            key: The storage key/path for the file
            
        Returns:
            File contents as string
        """
        pass
    
    @abstractmethod
    def fetch_batch(self, keys: List[str]) -> Dict[str, str]:
        """
        Fetch multiple files from storage in batch.
        
        Args:
            keys: List of storage keys/paths for the files
            
        Returns:
            Dictionary mapping keys to file contents
        """
        pass
