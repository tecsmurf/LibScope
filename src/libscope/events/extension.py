"""Extension events — emitted during extension lifecycle transitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from libscope.events.base import Event


@dataclass(frozen=True)
class ExtensionLoadedEvent(Event):
    """Emitted when an extension is successfully loaded."""

    extension_name: str = ""
    extension_version: str = ""
    load_time_ms: float = 0.0
    capabilities: tuple[str, ...] = ()
    event_type: str = field(default="extension.loaded", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class ExtensionFailedEvent(Event):
    """Emitted when an extension fails to load."""

    extension_name: str = ""
    error_message: str = ""
    error_type: str = ""
    event_type: str = field(default="extension.failed", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class ExtensionCapabilitiesRegisteredEvent(Event):
    """Emitted when an extension's capabilities are registered."""

    extension_name: str = ""
    capabilities: tuple[str, ...] = ()
    event_type: str = field(default="extension.capabilities.registered", init=False)
    version: int = field(default=1, init=False)
