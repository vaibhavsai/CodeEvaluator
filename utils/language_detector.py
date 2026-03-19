"""Optional language detection utility based on file extension."""

import os
from pathlib import Path
from typing import Optional, Dict


class LanguageDetector:
    """Detects programming language from file extension using configurable mapping."""
    
    DEFAULT_EXTENSIONS = {
        ".py": "Python",
        ".java": "Java",
        ".cpp": "C++",
        ".cc": "C++",
        ".cxx": "C++",
        ".c": "C",
        ".h": "C",
        ".hpp": "C++",
        ".hxx": "C++",
        ".cs": "C#",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript",
        ".jsx": "JavaScript",
        ".go": "Go",
        ".rs": "Rust",
        ".rb": "Ruby",
        ".php": "PHP",
        ".swift": "Swift",
        ".kt": "Kotlin",
        ".scala": "Scala",
    }
    
    def __init__(self, extension_map: Optional[Dict[str, str]] = None):
        """
        Stores the extension-to-language map (injectable from config) or uses the default mapping.
        
        Args:
            extension_map: Injectable config mapping file extensions to language names.
                          Keys should include the dot (e.g. ".py", ".java").
                          If None, uses DEFAULT_EXTENSIONS.
        """
        self._extension_map = extension_map if extension_map is not None else self.DEFAULT_EXTENSIONS.copy()
    
    def detect(self, file_path_or_key: str) -> Optional[str]:
        """
        Extracts the file extension, lowercases it, and looks it up in the extension map.
        
        Args:
            file_path_or_key: File path (e.g. /path/to/submission.py) or S3 key (e.g. submissions/user123.py)
            
        Returns:
            Language name (e.g. "Python", "Java") or None if extension is unknown
        """
        # Extract extension - handle both paths and S3 keys
        ext = Path(file_path_or_key).suffix
        if not ext:
            return None
        # Normalize to lowercase for lookup (extensions are case-insensitive on most systems)
        ext_lower = ext.lower()
        return self._extension_map.get(ext_lower)
