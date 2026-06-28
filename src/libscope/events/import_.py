"""Import events — emitted during import detection."""

from __future__ import annotations

from dataclasses import dataclass, field

from libscope.events.base import Event


@dataclass(frozen=True)
class ImportModuleDetectedEvent(Event):
    """Emitted when an import statement is detected in source code.

    Produced by: Import Observer (Layer 2).
    Consumed by: Dependency Analyzer (Layer 3).
    """

    module_name: str = ""
    file_path: str = ""
    line_number: int = 0
    is_conditional: bool = False
    event_type: str = field(default="import.module.detected", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class ImportModuleResolvedEvent(Event):
    """Emitted when an import is resolved to an installed artifact."""

    module_name: str = ""
    artifact_name: str = ""
    resolved: bool = False
    event_type: str = field(default="import.module.resolved", init=False)
    version: int = field(default=1, init=False)
