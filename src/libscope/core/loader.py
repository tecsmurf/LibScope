"""Extension Loader — low-level module loading utility.

Handles the mechanics of importing extension modules from various sources:
    - Entry points (installed packages)
    - Dotted import paths (e.g., "libscope_pandas.extension")
    - File system paths (development/local)

This is a stateless utility — no instance state, testable in isolation.
The ExtensionManager uses this as a building block.

Architecture references: §9.6.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from libscope.core.errors import ExtensionError

logger = logging.getLogger(__name__)


def load_from_entry_point(entry_point: importlib.metadata.EntryPoint) -> Any:
    """Load an extension class from a setuptools entry point.

    Args:
        entry_point: An EntryPoint from importlib.metadata.

    Returns:
        The loaded object (typically an extension class).

    Raises:
        ExtensionError: If loading fails.
    """
    try:
        return entry_point.load()
    except Exception as exc:
        raise ExtensionError(
            f"Failed to load entry point '{entry_point.name}': {exc}",
            extension_name=entry_point.name,
        ) from exc


def load_from_dotted_path(dotted_path: str) -> Any:
    """Load an object from a dotted Python path.

    The path should be in the format ``module.path:ClassName`` or
    ``module.path.ClassName``.

    Args:
        dotted_path: Dotted path (e.g., "libscope_pandas:PandasExtension").

    Returns:
        The loaded object.

    Raises:
        ExtensionError: If loading fails.
    """
    try:
        if ":" in dotted_path:
            module_path, attr_name = dotted_path.rsplit(":", 1)
        elif "." in dotted_path:
            module_path, attr_name = dotted_path.rsplit(".", 1)
        else:
            raise ValueError(f"Invalid dotted path format: '{dotted_path}'")

        module = importlib.import_module(module_path)
        return getattr(module, attr_name)
    except Exception as exc:
        raise ExtensionError(
            f"Failed to load from path '{dotted_path}': {exc}",
            extension_name=dotted_path,
        ) from exc


def load_from_file_path(file_path: Path) -> ModuleType:
    """Load a Python module from a file system path.

    Used for development/local extension discovery.

    Args:
        file_path: Absolute path to a .py file.

    Returns:
        The loaded module.

    Raises:
        ExtensionError: If loading fails.
    """
    if not file_path.is_file():
        raise ExtensionError(
            f"Extension file not found: {file_path}",
            extension_name=str(file_path),
        )

    try:
        # Generate a unique module name from the path
        module_name = f"libscope._ext_{file_path.stem}"

        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            raise ExtensionError(
                f"Cannot create module spec for: {file_path}",
                extension_name=str(file_path),
            )

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    except ExtensionError:
        raise
    except Exception as exc:
        raise ExtensionError(
            f"Failed to load module from '{file_path}': {exc}",
            extension_name=str(file_path),
        ) from exc


def discover_entry_points(group: str = "libscope.extensions") -> list[importlib.metadata.EntryPoint]:
    """Discover extension entry points from installed packages.

    Args:
        group: Entry point group name.

    Returns:
        List of discovered entry points.
    """
    try:
        eps = importlib.metadata.entry_points()
        # Python 3.12+ returns a SelectableGroups, 3.10/3.11 returns dict
        if isinstance(eps, dict):
            return list(eps.get(group, []))
        return list(eps.select(group=group))
    except Exception:
        logger.exception("Failed to discover entry points for group '%s'", group)
        return []


def validate_protocol(instance: Any, protocol: type) -> bool:
    """Check if an object satisfies a protocol.

    Uses runtime_checkable Protocol isinstance checks.

    Args:
        instance: Object to validate.
        protocol: Protocol class to check against.

    Returns:
        True if the instance satisfies the protocol.
    """
    try:
        return isinstance(instance, protocol)
    except TypeError:
        # Protocol is not runtime_checkable
        return False
