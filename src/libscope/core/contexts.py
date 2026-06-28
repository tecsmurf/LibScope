"""Execution Contexts — typed, read-only parameter bundles for each lifecycle phase.

Instead of passing dozens of individual parameters, each phase provides
a typed context object that bundles the services and parameters needed.

Design decisions (ADR-012):
    - Contexts over parameter lists: Evolvable, least-privilege, bundled.
    - Read-only: Contexts provide access, not mutation.
    - Phase-scoped: Each context type is valid only during its phase.
    - Created by Lifecycle Manager, not by extensions.

Architecture references: §12, ADR-012.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from libscope.core.config import Config
    from libscope.core.event_bus import EventBus
    from libscope.core.registries import CapabilityRegistry
    from libscope.core.services import ServiceContainer
    from libscope.core.types import ExtensionManifest


@dataclass(frozen=True)
class ExtensionContext:
    """Context provided to extensions during ``on_load()``.

    Gives extensions access to core services, configuration, and
    their own manifest.
    """

    services: ServiceContainer
    config: Config
    manifest: ExtensionManifest


@dataclass(frozen=True)
class ObservationContext:
    """Context provided to observers during the OBSERVE phase.

    Contains everything an observer needs to discover artifacts,
    detect imports, and emit events.
    """

    event_bus: EventBus
    config: Config
    target_path: Path = field(default_factory=lambda: Path("."))
    correlation_id: str | None = None
    timeout: float = 30.0


@dataclass(frozen=True)
class AnalysisContext:
    """Context provided to analyzers during the ANALYZE phase.

    Contains the event bus for emitting insights and configuration
    for analyzer-specific settings.
    """

    event_bus: EventBus
    config: Config
    correlation_id: str | None = None


@dataclass(frozen=True)
class OutputContext:
    """Context provided to output providers during the OUTPUT phase.

    Contains configuration for output formatting and destination.
    """

    event_bus: EventBus
    config: Config
    output_path: Path | None = None
    format_options: dict[str, Any] = field(default_factory=dict)
    correlation_id: str | None = None
