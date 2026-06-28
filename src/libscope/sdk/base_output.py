"""Base Output Provider — ABC for guided output provider implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from libscope.core.types import OutputResult
from libscope.events.insight import InsightEvent


class BaseOutputProvider(ABC):
    """Abstract base class for LibScope output providers (Layer 4).

    Output providers consume insight events and produce formatted output.
    They never analyze — only format and present.

    Example::

        class MyOutput(BaseOutputProvider):
            name = "my-output"
            description = "Outputs to custom format"
            output_format = "custom"

            def __init__(self):
                self._insights = []

            def on_insight(self, insight: InsightEvent) -> None:
                self._insights.append(insight)

            def generate(self, context: Any) -> OutputResult:
                content = format_insights(self._insights)
                return OutputResult(format="custom", content=content)
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique output provider name."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        ...

    @property
    @abstractmethod
    def output_format(self) -> str:
        """Output format identifier (e.g., "console", "json", "html")."""
        ...

    @abstractmethod
    def on_insight(self, insight: InsightEvent) -> None:
        """Called for each insight event.

        Override to accumulate insights for later formatting.
        """
        ...

    @abstractmethod
    def generate(self, context: Any) -> OutputResult:
        """Produce final output.

        Args:
            context: OutputContext with config and output_path.

        Returns:
            An OutputResult with the formatted content.
        """
        ...
