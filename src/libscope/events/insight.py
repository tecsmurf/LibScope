"""Insight events — analysis results and suggestions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from libscope.core.types import InsightSeverity
from libscope.events.base import Event


@dataclass(frozen=True)
class InsightEvent(Event):
    """An actionable finding produced by an analyzer.

    This is the primary output of the Intelligence layer (Layer 3).
    Output Providers (Layer 4) consume these to produce user-facing output.

    Attributes:
        severity: info, warning, error, or critical.
        code: Machine-readable code (e.g., "UNUSED_ARTIFACT").
        title: Short human-readable title.
        message: Detailed explanation.
        suggestion: Actionable suggestion for the user.
        evidence: Supporting data (file paths, line numbers, etc.).
    """

    severity: InsightSeverity = InsightSeverity.INFO
    code: str = ""
    title: str = ""
    message: str = ""
    suggestion: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    event_type: str = field(default="insight.info.emitted", init=False)
    version: int = field(default=1, init=False)

    def __post_init__(self) -> None:
        # Dynamically set event_type based on severity
        object.__setattr__(
            self,
            "event_type",
            f"insight.{self.severity.value}.emitted",
        )
