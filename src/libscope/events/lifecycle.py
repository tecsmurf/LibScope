"""Lifecycle events — emitted at phase boundaries."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from libscope.events.base import Event


@dataclass(frozen=True)
class PhaseStartedEvent(Event):
    """Emitted when a lifecycle phase begins."""

    phase: str = ""
    event_type: str = field(default="lifecycle.phase.started", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class PhaseCompletedEvent(Event):
    """Emitted when a lifecycle phase completes."""

    phase: str = ""
    duration_seconds: float = 0.0
    event_type: str = field(default="lifecycle.phase.completed", init=False)
    version: int = field(default=1, init=False)
