"""Telemetry events — self-observability metrics (Architecture §31)."""

from __future__ import annotations

from dataclasses import dataclass, field

from libscope.events.base import Event


@dataclass(frozen=True)
class ExtensionLoadTimeRecordedEvent(Event):
    """Records the load time of an extension."""

    extension_name: str = ""
    load_time_ms: float = 0.0
    event_type: str = field(default="telemetry.extension.load_time.recorded", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class EventCountRecordedEvent(Event):
    """Records event counts by type."""

    counted_event_type: str = ""
    count: int = 0
    event_type: str = field(default="telemetry.event.count.recorded", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class DispatchTimeRecordedEvent(Event):
    """Records average dispatch time."""

    average_us: float = 0.0
    event_type: str = field(default="telemetry.dispatch.time.recorded", init=False)
    version: int = field(default=1, init=False)


@dataclass(frozen=True)
class PhaseDurationRecordedEvent(Event):
    """Records duration of a lifecycle phase."""

    phase: str = ""
    duration_seconds: float = 0.0
    event_type: str = field(default="telemetry.phase.duration.recorded", init=False)
    version: int = field(default=1, init=False)
