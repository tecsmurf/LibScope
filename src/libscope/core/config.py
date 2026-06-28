"""Configuration system — 5-layer precedence, TOML-based.

Loads configuration from (lowest to highest precedence):
    1. Built-in defaults
    2. User config (~/.config/libscope/config.toml)
    3. Project config (libscope.toml or pyproject.toml [tool.libscope])
    4. Environment variables (LIBSCOPE_ prefix)
    5. CLI overrides

Design decisions:
    - TOML format (ADR-002): Python ecosystem standard, supports comments.
    - tomllib (3.11+) or tomli (3.10): Zero/conditional dependency.
    - Immutable after construction (Invariant I8).
    - No external config libraries (dynaconf, pydantic-settings).

Architecture references: §9.4, §25, §26, ADR-002.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any

from libscope.core.errors import ConfigurationError

logger = logging.getLogger(__name__)

# Import tomllib (3.11+) or tomli (3.10)
if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ImportError as exc:
        raise ImportError(
            "LibScope requires 'tomli' on Python 3.10. "
            "Install it with: pip install tomli"
        ) from exc


# Built-in defaults
_DEFAULTS: dict[str, Any] = {
    "log_level": "warning",
    "output_providers": ["console"],
    "observer_timeout": 30,
    "debug": {
        "trace_events": False,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep merge two dictionaries. Override values win.

    Nested dicts are merged recursively. Non-dict values are replaced.
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _load_toml(path: Path) -> dict[str, Any]:
    """Load a TOML file. Returns empty dict if file doesn't exist."""
    if not path.is_file():
        return {}
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception as exc:
        raise ConfigurationError(
            f"Failed to parse TOML file: {path}: {exc}",
            key=str(path),
        ) from exc


def _get_user_config_path() -> Path:
    """Get the user config path (XDG on Linux/macOS, APPDATA on Windows)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "libscope" / "config.toml"


def _env_to_dict(prefix: str = "LIBSCOPE_") -> dict[str, Any]:
    """Extract environment variables with the given prefix into a nested dict.

    LIBSCOPE_LOG_LEVEL=debug -> {"log_level": "debug"}
    LIBSCOPE_DEBUG__TRACE_EVENTS=true -> {"debug": {"trace_events": True}}

    Double underscores separate nesting levels.
    """
    result: dict[str, Any] = {}

    for key, value in os.environ.items():
        if not key.startswith(prefix):
            continue

        # Remove prefix and lowercase
        stripped = key[len(prefix):].lower()

        # Parse value
        parsed_value: Any = value
        if value.lower() in ("true", "1", "yes"):
            parsed_value = True
        elif value.lower() in ("false", "0", "no"):
            parsed_value = False
        elif value.isdigit():
            parsed_value = int(value)

        # Split on double underscore for nesting
        parts = stripped.split("__")
        current = result
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        current[parts[-1]] = parsed_value

    return result


class Config:
    """LibScope configuration — immutable after construction.

    Merges configuration from 5 sources in precedence order.
    After construction, the configuration is frozen (Invariant I8).

    Example::

        config = Config.load(project_path=Path("."))
        level = config.get("log_level", "info")
        pandas_cfg = config.get_extension_config("pandas")
    """

    def __init__(self, data: dict[str, Any]) -> None:
        self._data: dict[str, Any] = data
        self._frozen = True

    @classmethod
    def load(
        cls,
        project_path: Path | None = None,
        cli_overrides: dict[str, Any] | None = None,
    ) -> Config:
        """Load configuration from all sources.

        Args:
            project_path: Path to the project root (for libscope.toml).
            cli_overrides: Configuration overrides from CLI arguments.

        Returns:
            A frozen Config instance.
        """
        # Layer 1: Built-in defaults
        merged = dict(_DEFAULTS)

        # Layer 2: User config
        user_path = _get_user_config_path()
        user_data = _load_toml(user_path)
        if user_data:
            logger.debug("Loaded user config from %s", user_path)
            merged = _deep_merge(merged, user_data)

        # Layer 3: Project config
        if project_path is not None:
            project_data = cls._load_project_config(project_path)
            if project_data:
                logger.debug("Loaded project config from %s", project_path)
                merged = _deep_merge(merged, project_data)

        # Layer 4: Environment variables
        env_data = _env_to_dict()
        if env_data:
            logger.debug("Loaded %d env var overrides", len(env_data))
            merged = _deep_merge(merged, env_data)

        # Layer 5: CLI overrides
        if cli_overrides:
            merged = _deep_merge(merged, cli_overrides)

        return cls(merged)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Config:
        """Create a Config from a dictionary. Useful for testing.

        Args:
            data: Configuration dictionary.

        Returns:
            A frozen Config instance.
        """
        return cls(_deep_merge(dict(_DEFAULTS), data))

    @staticmethod
    def _load_project_config(project_path: Path) -> dict[str, Any]:
        """Load project-level config.

        Tries libscope.toml first, falls back to [tool.libscope] in pyproject.toml.
        """
        # Try libscope.toml (canonical)
        libscope_toml = project_path / "libscope.toml"
        data = _load_toml(libscope_toml)
        if data:
            # libscope.toml may or may not have a [libscope] wrapper
            return data.get("libscope", data)

        # Fallback: pyproject.toml [tool.libscope]
        pyproject = project_path / "pyproject.toml"
        pyproject_data = _load_toml(pyproject)
        if pyproject_data:
            tool_section = pyproject_data.get("tool", {})
            libscope_section = tool_section.get("libscope", {})
            if libscope_section:
                return libscope_section

        return {}

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by dot-separated key.

        Args:
            key: Dot-separated key (e.g., "debug.trace_events").
            default: Default value if key not found.

        Returns:
            The configuration value.
        """
        parts = key.split(".")
        current: Any = self._data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
                if current is None:
                    return default
            else:
                return default
        return current

    def get_section(self, section: str) -> dict[str, Any]:
        """Get an entire configuration section.

        Args:
            section: Section name (e.g., "debug").

        Returns:
            The section as a dict, or empty dict if not found.
        """
        value = self.get(section)
        if isinstance(value, dict):
            return dict(value)
        return {}

    def get_extension_config(self, extension_name: str) -> dict[str, Any]:
        """Get configuration for a specific extension.

        Reads from the ``extension.{name}`` section.

        Args:
            extension_name: Extension name (e.g., "pandas").

        Returns:
            Extension-specific config dict, or empty dict.
        """
        extensions = self._data.get("extension", {})
        if isinstance(extensions, dict):
            config = extensions.get(extension_name, {})
            if isinstance(config, dict):
                return dict(config)
        return {}

    def as_dict(self) -> dict[str, Any]:
        """Return the full configuration as a dictionary.

        Returns a shallow copy — nested dicts are shared.
        """
        return dict(self._data)
