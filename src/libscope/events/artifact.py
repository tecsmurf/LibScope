"""Artifact events — emitted during artifact discovery and analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from libscope.events.base import Event


@dataclass(frozen=True)
class ArtifactDiscoveredEvent(Event):
    """Emitted when an installed artifact (package/library) is discovered.

    Produced by: Artifact Observer (Layer 2).
    Consumed by: Dependency Analyzer, Security Scanner (Layer 3).
    """

    artifact_name: str = ""
    artifact_version: str = ""
    location: str = ""
    installer: str = ""
    event_type: str = field(default="artifact.dependency.discovered", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class ArtifactVersionResolvedEvent(Event):
    """Emitted when an artifact's version metadata is fully resolved."""

    artifact_name: str = ""
    installed_version: str = ""
    latest_version: str = ""
    is_outdated: bool = False
    event_type: str = field(default="artifact.version.resolved", init=False)
    version: int = field(default=1, init=False)
