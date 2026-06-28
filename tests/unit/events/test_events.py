"""Tests for event type definitions."""

from __future__ import annotations

from libscope.core.types import InsightSeverity
from libscope.events.artifact import ArtifactDiscoveredEvent
from libscope.events.base import Event, create_event
from libscope.events.extension import ExtensionLoadedEvent
from libscope.events.import_ import ImportModuleDetectedEvent
from libscope.events.insight import InsightEvent
from libscope.events.lifecycle import PhaseCompletedEvent, PhaseStartedEvent
from libscope.events.metric import MetricRecordedEvent
from libscope.events.telemetry import PhaseDurationRecordedEvent


class TestBaseEvent:

    def test_event_has_id(self) -> None:
        event = Event(event_type="test", source="test")
        assert event.event_id
        assert len(event.event_id) == 36  # UUID4

    def test_event_has_timestamp(self) -> None:
        event = Event(event_type="test", source="test")
        assert event.timestamp > 0

    def test_event_is_frozen(self) -> None:
        event = Event(event_type="test", source="test")
        with __import__("pytest").raises(AttributeError):
            event.event_type = "modified"  # type: ignore[misc]

    def test_unique_ids(self) -> None:
        e1 = Event(event_type="test", source="test")
        e2 = Event(event_type="test", source="test")
        assert e1.event_id != e2.event_id

    def test_create_event_factory(self) -> None:
        event = create_event("test.event", source="factory")
        assert event.event_type == "test.event"
        assert event.source == "factory"
        assert event.version == 1

    def test_metadata(self) -> None:
        event = Event(event_type="test", source="test", metadata={"key": "value"})
        assert event.metadata["key"] == "value"

    def test_correlation_id(self) -> None:
        event = Event(event_type="test", source="test", correlation_id="abc-123")
        assert event.correlation_id == "abc-123"


class TestArtifactEvents:

    def test_artifact_discovered(self) -> None:
        event = ArtifactDiscoveredEvent(
            source="observer",
            artifact_name="pandas",
            artifact_version="2.1.0",
        )
        assert event.event_type == "artifact.dependency.discovered"
        assert event.artifact_name == "pandas"
        assert event.artifact_version == "2.1.0"


class TestImportEvents:

    def test_import_detected(self) -> None:
        event = ImportModuleDetectedEvent(
            source="observer",
            module_name="pandas",
            file_path="app.py",
            line_number=5,
        )
        assert event.event_type == "import.module.detected"
        assert event.module_name == "pandas"


class TestLifecycleEvents:

    def test_phase_started(self) -> None:
        event = PhaseStartedEvent(source="lifecycle", phase="init")
        assert event.event_type == "lifecycle.phase.started"
        assert event.phase == "init"

    def test_phase_completed(self) -> None:
        event = PhaseCompletedEvent(source="lifecycle", phase="init", duration_seconds=0.5)
        assert event.event_type == "lifecycle.phase.completed"
        assert event.duration_seconds == 0.5


class TestExtensionEvents:

    def test_extension_loaded(self) -> None:
        event = ExtensionLoadedEvent(
            source="manager",
            extension_name="libscope-pandas",
            extension_version="1.0.0",
            load_time_ms=42.5,
        )
        assert event.event_type == "extension.loaded"
        assert event.load_time_ms == 42.5


class TestInsightEvent:

    def test_severity_sets_event_type(self) -> None:
        warning = InsightEvent(
            source="analyzer",
            severity=InsightSeverity.WARNING,
            code="UNUSED",
            title="Unused artifact",
            message="pandas is installed but not used",
        )
        assert warning.event_type == "insight.warning.emitted"

    def test_error_severity(self) -> None:
        error = InsightEvent(
            source="analyzer",
            severity=InsightSeverity.ERROR,
            code="MISSING",
            title="Missing artifact",
            message="required package not found",
        )
        assert error.event_type == "insight.error.emitted"


class TestMetricEvent:

    def test_metric_recorded(self) -> None:
        event = MetricRecordedEvent(
            source="observer",
            metric_name="memory.rss",
            value=150.5,
            unit="MB",
        )
        assert event.event_type == "metric.measurement.recorded"
        assert event.value == 150.5


class TestTelemetryEvents:

    def test_phase_duration(self) -> None:
        event = PhaseDurationRecordedEvent(
            source="lifecycle",
            phase="observe",
            duration_seconds=1.23,
        )
        assert event.event_type == "telemetry.phase.duration.recorded"
