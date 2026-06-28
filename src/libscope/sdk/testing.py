"""SDK Test Utilities — mocks and harness for extension testing.

Extension authors use these to test their extensions in isolation
without standing up the full LibScope framework.

Architecture reference: §34.2, §10.2.
"""

from __future__ import annotations

from typing import Any

from libscope.core.config import Config
from libscope.core.contexts import ExtensionContext
from libscope.core.event_bus import EventBus
from libscope.core.registries import CapabilityRegistry, ExtensionRegistry, ServiceRegistry
from libscope.core.services import ServiceContainer
from libscope.core.types import ExtensionManifest, ExtensionProtocol
from libscope.events.base import Event


class MockEventBus(EventBus):
    """An EventBus that records emitted events for assertions.

    Extends the real EventBus so subscriptions and dispatch work normally.
    Adds an ``emitted_events`` list for test assertions.

    Example::

        bus = MockEventBus()
        bus.emit(SomeEvent(...))
        assert len(bus.emitted_events) == 1
        assert bus.emitted_events[0].event_type == "artifact.dependency.discovered"
    """

    def __init__(self) -> None:
        super().__init__()
        self.emitted_events: list[Event] = []

    def emit(self, event: Event) -> None:
        """Record the event and dispatch normally."""
        self.emitted_events.append(event)
        super().emit(event)

    def get_events_by_type(self, event_type: str) -> list[Event]:
        """Filter recorded events by type.

        Args:
            event_type: Event type to filter by (exact match).

        Returns:
            List of matching events.
        """
        return [e for e in self.emitted_events if e.event_type == event_type]

    def assert_emitted(self, event_type: str, count: int | None = None) -> None:
        """Assert that events of a given type were emitted.

        Args:
            event_type: Event type to check.
            count: If specified, assert exactly this many were emitted.

        Raises:
            AssertionError: If the assertion fails.
        """
        matching = self.get_events_by_type(event_type)
        if count is not None:
            assert len(matching) == count, (
                f"Expected {count} events of type '{event_type}', "
                f"got {len(matching)}"
            )
        else:
            assert len(matching) > 0, (
                f"Expected at least one event of type '{event_type}', got none"
            )

    def assert_not_emitted(self, event_type: str) -> None:
        """Assert that no events of a given type were emitted.

        Args:
            event_type: Event type to check.

        Raises:
            AssertionError: If any matching events were emitted.
        """
        matching = self.get_events_by_type(event_type)
        assert len(matching) == 0, (
            f"Expected no events of type '{event_type}', got {len(matching)}"
        )

    def reset(self) -> None:
        """Clear recorded events and subscriptions."""
        self.emitted_events.clear()
        self.clear()


class MockConfig(Config):
    """A Config pre-populated with test values.

    Does not read from files or environment variables.

    Example::

        config = MockConfig({"log_level": "debug", "extension": {"pandas": {"track": True}}})
    """

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        super().__init__(data or {})


class MockServiceContainer(ServiceContainer):
    """A pre-wired ServiceContainer for testing.

    Creates a MockEventBus, MockConfig, and fresh registries automatically.

    Example::

        container = MockServiceContainer()
        bus = container.get_event_bus()
        bus.emit(SomeEvent(...))
    """

    def __init__(
        self,
        config_data: dict[str, Any] | None = None,
        event_bus: MockEventBus | None = None,
    ) -> None:
        registry = ServiceRegistry()

        self._mock_event_bus = event_bus or MockEventBus()
        self._mock_config = MockConfig(config_data)
        self._mock_capability_registry = CapabilityRegistry()

        registry.register("event_bus", self._mock_event_bus)
        registry.register("config", self._mock_config)
        registry.register("capability_registry", self._mock_capability_registry)

        super().__init__(registry)

    @property
    def mock_event_bus(self) -> MockEventBus:
        """Access the mock event bus for assertions."""
        return self._mock_event_bus

    @property
    def mock_config(self) -> MockConfig:
        """Access the mock config."""
        return self._mock_config

    @property
    def mock_capability_registry(self) -> CapabilityRegistry:
        """Access the mock capability registry."""
        return self._mock_capability_registry


class ExtensionTestHarness:
    """Test harness for loading and running an extension in isolation.

    Provides the full extension lifecycle without the real framework.

    Example::

        harness = ExtensionTestHarness(MyExtension)
        harness.load()
        harness.activate()

        # Check registered capabilities
        assert harness.capability_registry.has("observer", "my-observer")

        # Check emitted events
        harness.event_bus.assert_emitted("artifact.dependency.discovered")

        harness.teardown()
    """

    def __init__(
        self,
        extension_class: type,
        config_data: dict[str, Any] | None = None,
    ) -> None:
        self._extension_class = extension_class
        self._container = MockServiceContainer(config_data=config_data)
        self._instance: Any = None

    @property
    def event_bus(self) -> MockEventBus:
        """The mock event bus."""
        return self._container.mock_event_bus

    @property
    def config(self) -> MockConfig:
        """The mock config."""
        return self._container.mock_config

    @property
    def capability_registry(self) -> CapabilityRegistry:
        """The capability registry."""
        return self._container.mock_capability_registry

    @property
    def instance(self) -> Any:
        """The extension instance."""
        return self._instance

    def load(self) -> None:
        """Instantiate the extension and call ``on_load()``."""
        self._instance = self._extension_class()
        context = ExtensionContext(
            services=self._container,
            config=self._container.mock_config,
            manifest=self._instance.manifest,
        )
        self._instance.on_load(context)

    def activate(self) -> None:
        """Call ``on_activate()`` on the extension."""
        if self._instance is not None:
            self._instance.on_activate()

    def deactivate(self) -> None:
        """Call ``on_deactivate()`` on the extension."""
        if self._instance is not None:
            self._instance.on_deactivate()

    def teardown(self) -> None:
        """Call ``on_teardown()`` on the extension."""
        if self._instance is not None:
            self._instance.on_teardown()
