"""Configuration loading and injection."""

import os
from pathlib import Path
from typing import Dict, Any

import yaml


def load_config(config_path: str = None) -> Dict[str, Any]:
    """
    Reads a YAML file from the given path (or config/config.yaml next to this module) and returns the parsed dict.
    
    Args:
        config_path: Path to config file. If None, looks for config.yaml in the same config/ directory
            as this module.
        
    Returns:
        Configuration dictionary
    """
    if config_path is None:
        config_path = Path(__file__).parent / "config.yaml"
    
    if not os.path.exists(config_path):
        return {}
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f) or {}


def load_extension_map(config: Dict[str, Any] = None, config_path: str = None) -> Dict[str, str]:
    """
    Pulls extension_to_language from config (or default_extensions.yaml), normalizes keys to lowercase.
    
    Args:
        config: Full config dict. If None, loads from config_path or default_extensions.yaml.
        config_path: Path to config file (used if config is None).
        
    Returns:
        Mapping of extension (e.g. ".py") to language name (e.g. "Python").
        Keys are normalized to lowercase.
    """
    if config is None:
        # Try main config first, then default_extensions.yaml
        config = load_config(config_path)
        if not config:
            ext_path = Path(__file__).parent / "default_extensions.yaml"
            if ext_path.exists():
                with open(ext_path, "r") as f:
                    config = yaml.safe_load(f) or {}
    
    ext_map = config.get("extension_to_language", {})
    
    # Normalize keys to lowercase for case-insensitive lookup
    return {k.lower(): v for k, v in ext_map.items()}
