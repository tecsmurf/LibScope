"""Diagnostic events — framework and extension error reporting."""

from __future__ import annotations

from dataclasses import dataclass, field

from libscope.events.base import Event


@dataclass(frozen=True)
class ExtensionErrorOccurredEvent(Event):
    """Emitted when an extension raises an error during operation."""

    extension_name: str = ""
    error_message: str = ""
    error_type: str = ""
    phase: str = ""
    event_type: str = field(default="diagnostic.extension.error.occurred", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class HandlerErrorOccurredEvent(Event):
    """Emitted when an event handler raises an error."""

    handler_name: str = ""
    handled_event_type: str = ""
    error_message: str = ""
    error_type: str = ""
    event_type: str = field(default="diagnostic.handler.error.occurred", init=False)
    version: int = field(default=1, init=False)
