"""Platform-appropriate locations for config and log files.

Uses the XDG base directory spec on Linux/macOS and %APPDATA% on Windows,
falling back sensibly if the environment variables are unset.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "pyfetch2csv"


def config_dir() -> Path:
    """Directory where the default datasources.yaml lives."""
    path = _base_config_dir() / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_dir() -> Path:
    """Directory where log files are written."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    path = base / APP_NAME / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_config_file() -> Path:
    """Default path for the datasources YAML file if the user hasn't picked one."""
    return config_dir() / "datasources.yaml"


def _base_config_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
