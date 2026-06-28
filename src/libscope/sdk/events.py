"""SDK Event Builders — fluent API for creating well-formed events.

Provides convenient factory functions so extension authors don't need
to remember field names and event type strings.

Architecture reference: §10.2 (SDK-only).
"""

from __future__ import annotations

from typing import Any

from libscope.core.types import InsightSeverity
from libscope.events.artifact import ArtifactDiscoveredEvent, ArtifactVersionResolvedEvent
from libscope.events.base import Event
from libscope.events.diagnostic import ExtensionErrorOccurredEvent, HandlerErrorOccurredEvent
from libscope.events.extension import (
    ExtensionCapabilitiesRegisteredEvent,
    ExtensionFailedEvent,
    ExtensionLoadedEvent,
)
from libscope.events.import_ import ImportModuleDetectedEvent, ImportModuleResolvedEvent
from libscope.events.insight import InsightEvent
from libscope.events.metric import MetricRecordedEvent


class EventBuilder:
    """Fluent factory for creating well-formed LibScope events.

    Extension authors use this instead of constructing event dataclasses
    directly. It enforces naming conventions and provides IDE discoverability.

    Example::

        from libscope.sdk.events import EventBuilder

        event = EventBuilder.artifact_discovered(
            source="my-observer",
            artifact_name="pandas",
            artifact_version="2.1.0",
        )
    """

    @staticmethod
    def artifact_discovered(
        source: str,
        artifact_name: str,
        artifact_version: str = "",
        location: str = "",
        installer: str = "",
        correlation_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ArtifactDiscoveredEvent:
        """Create an artifact.dependency.discovered event."""
        return ArtifactDiscoveredEvent(
            source=source,
            artifact_name=artifact_name,
            artifact_version=artifact_version,
            location=location,
            installer=installer,
            correlation_id=correlation_id,
            metadata=metadata or {},
        )

    @staticmethod
    def artifact_version_resolved(
        source: str,
        artifact_name: str,
        installed_version: str,
        latest_version: str = "",
        is_outdated: bool = False,
        correlation_id: str | None = None,
    ) -> ArtifactVersionResolvedEvent:
        """Create an artifact.version.resolved event."""
        return ArtifactVersionResolvedEvent(
            source=source,
            artifact_name=artifact_name,
            installed_version=installed_version,
            latest_version=latest_version,
            is_outdated=is_outdated,
            correlation_id=correlation_id,
        )

    @staticmethod
    def import_detected(
        source: str,
        module_name: str,
        file_path: str = "",
        line_number: int = 0,
        is_conditional: bool = False,
        correlation_id: str | None = None,
    ) -> ImportModuleDetectedEvent:
        """Create an import.module.detected event."""
        return ImportModuleDetectedEvent(
            source=source,
            module_name=module_name,
            file_path=file_path,
            line_number=line_number,
            is_conditional=is_conditional,
            correlation_id=correlation_id,
        )

    @staticmethod
    def import_resolved(
        source: str,
        module_name: str,
        artifact_name: str = "",
        resolved: bool = False,
        correlation_id: str | None = None,
    ) -> ImportModuleResolvedEvent:
        """Create an import.module.resolved event."""
        return ImportModuleResolvedEvent(
            source=source,
            module_name=module_name,
            artifact_name=artifact_name,
            resolved=resolved,
            correlation_id=correlation_id,
        )

    @staticmethod
    def insight(
        source: str,
        severity: InsightSeverity,
        code: str,
        title: str,
        message: str,
        suggestion: str | None = None,
        evidence: dict[str, Any] | None = None,
        correlation_id: str | None = None,
    ) -> InsightEvent:
        """Create an insight event."""
        return InsightEvent(
            source=source,
            severity=severity,
            code=code,
            title=title,
            message=message,
            suggestion=suggestion,
            evidence=evidence or {},
            correlation_id=correlation_id,
        )

    @staticmethod
    def metric(
        source: str,
        metric_name: str,
        value: float,
        unit: str = "",
        labels: dict[str, str] | None = None,
        correlation_id: str | None = None,
    ) -> MetricRecordedEvent:
        """Create a metric.measurement.recorded event."""
        return MetricRecordedEvent(
            source=source,
            metric_name=metric_name,
            value=value,
            unit=unit,
            labels=labels or {},
            correlation_id=correlation_id,
        )

    @staticmethod
    def extension_loaded(
        source: str,
        extension_name: str,
        extension_version: str,
        load_time_ms: float = 0.0,
        capabilities: tuple[str, ...] = (),
    ) -> ExtensionLoadedEvent:
        """Create an extension.loaded event."""
        return ExtensionLoadedEvent(
            source=source,
            extension_name=extension_name,
            extension_version=extension_version,
            load_time_ms=load_time_ms,
            capabilities=capabilities,
        )

    @staticmethod
    def extension_failed(
        source: str,
        extension_name: str,
        error_message: str,
        error_type: str = "",
    ) -> ExtensionFailedEvent:
        """Create an extension.failed event."""
        return ExtensionFailedEvent(
            source=source,
            extension_name=extension_name,
            error_message=error_message,
            error_type=error_type,
        )
