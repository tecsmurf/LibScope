"""Metric events — quantitative measurements."""

from __future__ import annotations

from dataclasses import dataclass, field

from libscope.events.base import Event


@dataclass(frozen=True)
class MetricRecordedEvent(Event):
    """A quantitative measurement recorded during observation.

    Produced by: Resource observers (memory, CPU, I/O).
    Consumed by: Performance analyzers.
    """

    metric_name: str = ""
    value: float = 0.0
    unit: str = ""
    labels: dict[str, str] = field(default_factory=dict)
    event_type: str = field(default="metric.measurement.recorded", init=False)
    version: int = field(default=1, init=False)
