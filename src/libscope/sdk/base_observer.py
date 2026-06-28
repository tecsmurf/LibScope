"""Base Observer — ABC for guided observer implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseObserver(ABC):
    """Abstract base class for LibScope observers (Layer 2).

    Observers observe the environment and runtime, emitting raw events.
    They never analyze or suggest — only report what they see.

    Example::

        class MyObserver(BaseObserver):
            name = "my-observer"
            description = "Observes something"

            def observe(self, context: Any) -> None:
                context.event_bus.emit(SomeEvent(...))
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique observer name."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        ...

    @abstractmethod
    def observe(self, context: Any) -> None:
        """Run observation and emit events via the context.

        Args:
            context: ObservationContext with event_bus, config, target_path, etc.
        """
        ...
