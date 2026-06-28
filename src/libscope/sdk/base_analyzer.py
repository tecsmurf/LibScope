"""Base Analyzer — ABC for guided analyzer implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from libscope.events.base import Event


class BaseAnalyzer(ABC):
    """Abstract base class for LibScope analyzers (Layer 3).

    Analyzers consume raw events from observers, accumulate data,
    and produce insight events during finalization.

    Two-phase design:
    - ``on_event()``: Called for each matching event (streaming).
    - ``finalize()``: Called after all events are processed.

    Example::

        class MyAnalyzer(BaseAnalyzer):
            name = "my-analyzer"
            description = "Analyzes something"
            consumes = ["artifact.*"]
            produces = ["insight.warning.emitted"]

            def __init__(self):
                self._events = []

            def on_event(self, event: Event) -> None:
                self._events.append(event)

            def finalize(self, context: Any) -> list[Any]:
                # Analyze accumulated events
                return [InsightEvent(...)]
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique analyzer name."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        ...

    @property
    @abstractmethod
    def consumes(self) -> list[str]:
        """Event types this analyzer subscribes to."""
        ...

    @property
    @abstractmethod
    def produces(self) -> list[str]:
        """Event types this analyzer produces."""
        ...

    @abstractmethod
    def on_event(self, event: Event) -> None:
        """Called for each matching event.

        Override to accumulate or process events in real-time.
        """
        ...

    @abstractmethod
    def finalize(self, context: Any) -> list[Any]:
        """Called after all events. Returns insight events.

        Args:
            context: AnalysisContext with event_bus and config.

        Returns:
            List of InsightEvent instances.
        """
        ...
