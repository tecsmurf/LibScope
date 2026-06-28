"""Base event dataclass — the foundation of all LibScope events.

Every event in LibScope is a frozen dataclass with a common envelope
(Architecture §13.1). Events are immutable (Invariant I1).

Design decisions:
    - Frozen dataclass: Immutability enforced at the language level.
    - UUID event_id: Globally unique, generated at creation time.
    - Hierarchical event_type: Enables wildcard subscriptions.
    - Monotonic timestamp: Consistent ordering within a run.
    - dict metadata: Extensible without schema changes.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Event:
    """Base event — the common envelope for all LibScope events.

    All event types in LibScope extend this base by adding payload fields.
    The base fields form the "envelope" that the Event Bus uses for
    routing, filtering, and tracing.

    Attributes:
        event_id: Globally unique identifier (UUID4).
        event_type: Hierarchical type string (e.g., "artifact.dependency.discovered").
        timestamp: Unix timestamp (time.time()).
        source: Identifier of the component that emitted this event.
        version: Schema version of this event type (starts at 1).
        metadata: Extensible key-value metadata. Plugins can attach data here.
        correlation_id: Optional ID to correlate related events across phases.
    """

    event_type: str
    source: str
    version: int = 1
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)
    correlation_id: str | None = None


def create_event(
    event_type: str,
    source: str,
    version: int = 1,
    metadata: dict[str, Any] | None = None,
    correlation_id: str | None = None,
    **kwargs: Any,
) -> Event:
    """Factory function for creating base events with sensible defaults.

    For typed event subclasses, use their constructors directly.
    This function is useful for creating ad-hoc or dynamic events.

    Args:
        event_type: Hierarchical event type string.
        source: Component identifier.
        version: Schema version (default 1).
        metadata: Optional metadata dict.
        correlation_id: Optional correlation ID.
        **kwargs: Additional fields (ignored for base Event, used by subclasses).

    Returns:
        A new frozen Event instance.
    """
    return Event(
        event_type=event_type,
        source=source,
        version=version,
        metadata=metadata or {},
        correlation_id=correlation_id,
    )
