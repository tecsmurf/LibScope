"""Tests for the Event Schema Registry."""

from __future__ import annotations

from libscope.core.schemas import EventSchemaRegistry
from libscope.core.types import EventSchema
from libscope.events.base import Event


class TestEventSchemaRegistry:

    def test_register_and_get(self, schema_registry: EventSchemaRegistry) -> None:
        schema = EventSchema(
            event_type="artifact.dependency.discovered",
            version=1,
            producer="libscope-stdlib",
            description="Artifact discovered",
        )
        schema_registry.register("artifact.dependency.discovered", schema)
        result = schema_registry.get_schema("artifact.dependency.discovered")
        assert result is not None
        assert result.version == 1

    def test_get_nonexistent(self, schema_registry: EventSchemaRegistry) -> None:
        assert schema_registry.get_schema("nonexistent") is None

    def test_get_all(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("a", EventSchema(event_type="a", version=1, producer="test"))
        schema_registry.register("b", EventSchema(event_type="b", version=1, producer="test"))
        assert len(schema_registry.get_all_schemas()) == 2

    def test_validate_matching_version(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("test.event", EventSchema(
            event_type="test.event", version=1, producer="test",
        ))
        event = Event(event_type="test.event", source="test", version=1)
        result = schema_registry.validate(event)
        assert result.valid

    def test_validate_mismatched_version(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("test.event", EventSchema(
            event_type="test.event", version=2, producer="test",
        ))
        event = Event(event_type="test.event", source="test", version=1)
        result = schema_registry.validate(event)
        assert not result.valid
        assert any("version" in e for e in result.errors)

    def test_validate_no_schema_passes(self, schema_registry: EventSchemaRegistry) -> None:
        event = Event(event_type="unregistered.event", source="test")
        result = schema_registry.validate(event)
        assert result.valid

    def test_is_registered(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("test.event", EventSchema(
            event_type="test.event", version=1, producer="test",
        ))
        assert schema_registry.is_registered("test.event")
        assert not schema_registry.is_registered("other.event")

    def test_get_deprecated(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("old.event", EventSchema(
            event_type="old.event", version=1, producer="test",
            deprecated=True, deprecated_by="new.event",
        ))
        schema_registry.register("new.event", EventSchema(
            event_type="new.event", version=1, producer="test",
        ))
        deprecated = schema_registry.get_deprecated()
        assert len(deprecated) == 1
        assert deprecated[0].event_type == "old.event"

    def test_clear(self, schema_registry: EventSchemaRegistry) -> None:
        schema_registry.register("test", EventSchema(event_type="test", version=1, producer="t"))
        schema_registry.clear()
        assert schema_registry.get_all_schemas() == {}
