"""Tests for SDK test utilities."""

from __future__ import annotations

from libscope.core.types import ExtensionManifest, InsightSeverity
from libscope.events.artifact import ArtifactDiscoveredEvent
from libscope.events.base import Event
from libscope.sdk.testing import (
    ExtensionTestHarness,
    MockConfig,
    MockEventBus,
    MockServiceContainer,
)


class TestMockEventBus:

    def test_records_emitted_events(self) -> None:
        bus = MockEventBus()
        bus.emit(Event(event_type="test.event", source="test"))
        assert len(bus.emitted_events) == 1

    def test_get_events_by_type(self) -> None:
        bus = MockEventBus()
        bus.emit(Event(event_type="a.event", source="test"))
        bus.emit(Event(event_type="b.event", source="test"))
        bus.emit(Event(event_type="a.event", source="test"))
        assert len(bus.get_events_by_type("a.event")) == 2

    def test_assert_emitted(self) -> None:
        bus = MockEventBus()
        bus.emit(Event(event_type="test.event", source="test"))
        bus.assert_emitted("test.event")
        bus.assert_emitted("test.event", count=1)

    def test_assert_not_emitted(self) -> None:
        bus = MockEventBus()
        bus.assert_not_emitted("test.event")

    def test_reset(self) -> None:
        bus = MockEventBus()
        bus.emit(Event(event_type="test", source="test"))
        bus.reset()
        assert len(bus.emitted_events) == 0


class TestMockConfig:

    def test_empty_config(self) -> None:
        config = MockConfig()
        assert config.get("nonexistent") is None

    def test_with_data(self) -> None:
        config = MockConfig({"key": "value"})
        assert config.get("key") == "value"


class TestMockServiceContainer:

    def test_has_event_bus(self) -> None:
        container = MockServiceContainer()
        assert container.mock_event_bus is not None
        assert container.get_event_bus() is container.mock_event_bus

    def test_has_config(self) -> None:
        container = MockServiceContainer(config_data={"log_level": "debug"})
        assert container.mock_config.get("log_level") == "debug"

    def test_has_capability_registry(self) -> None:
        container = MockServiceContainer()
        assert container.mock_capability_registry is not None


class TestExtensionTestHarness:

    def _make_extension_class(self) -> type:
        class TestExt:
            _loaded = False
            _activated = False
            _torn_down = False

            @property
            def manifest(self) -> ExtensionManifest:
                return ExtensionManifest(
                    name="test-ext", version="1.0.0", description="Test",
                    author="Test", license="MIT", category="community",
                    capabilities=("observer",), requires_libscope=">=0.1.0",
                )

            def on_load(self, context: object) -> None:
                self._loaded = True

            def on_activate(self) -> None:
                self._activated = True

            def on_deactivate(self) -> None:
                pass

            def on_teardown(self) -> None:
                self._torn_down = True

        return TestExt

    def test_load_extension(self) -> None:
        harness = ExtensionTestHarness(self._make_extension_class())
        harness.load()
        assert harness.instance is not None
        assert harness.instance._loaded

    def test_activate_extension(self) -> None:
        harness = ExtensionTestHarness(self._make_extension_class())
        harness.load()
        harness.activate()
        assert harness.instance._activated

    def test_teardown_extension(self) -> None:
        harness = ExtensionTestHarness(self._make_extension_class())
        harness.load()
        harness.teardown()
        assert harness.instance._torn_down

    def test_event_bus_accessible(self) -> None:
        harness = ExtensionTestHarness(self._make_extension_class())
        assert harness.event_bus is not None
