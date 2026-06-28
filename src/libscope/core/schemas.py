"""Event Schema Registry — formal event type definitions.

Tracks event schemas for validation, documentation, and tooling.
Core registers base schemas during BOOTSTRAP. Extensions register
custom schemas during their LOAD phase.

Architecture references: §13.3.
"""

from __future__ import annotations

import logging
from typing import Any

from libscope.core.types import EventSchema, ValidationResult
from libscope.events.base import Event

logger = logging.getLogger(__name__)


class EventSchemaRegistry:
    """Registry for event type schemas.

    Each event type can have a registered schema that describes its
    structure, producer, consumers, and deprecation status. The schema
    registry enables validation and auto-generated documentation.

    Example::

        registry = EventSchemaRegistry()
        registry.register("artifact.dependency.discovered", EventSchema(
            event_type="artifact.dependency.discovered",
            version=1,
            producer="libscope-stdlib",
            description="Emitted when an installed artifact is discovered.",
            fields={"name": "str", "version": "str"},
        ))
    """

    def __init__(self) -> None:
        self._schemas: dict[str, EventSchema] = {}

    def register(self, event_type: str, schema: EventSchema) -> None:
        """Register a schema for an event type.

        Args:
            event_type: The event type string.
            schema: The EventSchema definition.
        """
        self._schemas[event_type] = schema
        logger.debug("Event schema registered: %s (v%d)", event_type, schema.version)

    def get_schema(self, event_type: str) -> EventSchema | None:
        """Get the schema for an event type.

        Args:
            event_type: The event type string.

        Returns:
            The EventSchema, or None if not registered.
        """
        return self._schemas.get(event_type)

    def get_all_schemas(self) -> dict[str, EventSchema]:
        """Get all registered schemas.

        Returns:
            Dict of event_type -> EventSchema.
        """
        return dict(self._schemas)

    def validate(self, event: Event) -> ValidationResult:
        """Validate an event against its registered schema.

        Performs basic structural validation:
        - Checks that the event type has a registered schema.
        - Checks that the event version matches the schema version.

        Args:
            event: The event to validate.

        Returns:
            A ValidationResult indicating success or failure with error messages.
        """
        schema = self._schemas.get(event.event_type)
        if schema is None:
            return ValidationResult(valid=True)  # No schema = no validation

        errors: list[str] = []

        # Version check
        if event.version != schema.version:
            errors.append(
                f"Event version {event.version} does not match "
                f"schema version {schema.version}"
            )

        # Deprecation warning (not an error)
        if schema.deprecated:
            logger.warning(
                "Event type '%s' is deprecated. Use '%s' instead.",
                event.event_type,
                schema.deprecated_by or "(no replacement)",
            )

        # Field validation: check that required fields from schema exist
        # on the event as attributes (for typed event subclasses)
        for field_name, _field_type in schema.fields.items():
            if not hasattr(event, field_name):
                errors.append(f"Missing required field: '{field_name}'")

        return ValidationResult(
            valid=len(errors) == 0,
            errors=tuple(errors),
        )

    def is_registered(self, event_type: str) -> bool:
        """Check if an event type has a registered schema.

        Args:
            event_type: The event type string.

        Returns:
            True if a schema is registered.
        """
        return event_type in self._schemas

    def get_deprecated(self) -> list[EventSchema]:
        """Get all deprecated event schemas.

        Returns:
            List of deprecated EventSchema instances.
        """
        return [s for s in self._schemas.values() if s.deprecated]

    def clear(self) -> None:
        """Remove all schemas. Used in testing."""
        self._schemas.clear()
