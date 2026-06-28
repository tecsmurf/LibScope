"""Tests for the Service Container."""

from __future__ import annotations

from libscope.core.event_bus import EventBus
from libscope.core.registries import ServiceRegistry
from libscope.core.services import ServiceContainer


class TestServiceContainer:

    def test_get_service(self) -> None:
        reg = ServiceRegistry()
        reg.register("my_svc", {"key": "val"})
        container = ServiceContainer(reg)
        assert container.get_service("my_svc") == {"key": "val"}

    def test_get_service_typed(self) -> None:
        reg = ServiceRegistry()
        reg.register("my_svc", [1, 2, 3])
        container = ServiceContainer(reg)
        result = container.get_service_typed("my_svc", list)
        assert result == [1, 2, 3]

    def test_get_event_bus(self) -> None:
        reg = ServiceRegistry()
        bus = EventBus()
        reg.register("event_bus", bus)
        container = ServiceContainer(reg)
        assert container.get_event_bus() is bus

    def test_has_service(self) -> None:
        reg = ServiceRegistry()
        reg.register("svc", object())
        container = ServiceContainer(reg)
        assert container.has_service("svc")
        assert not container.has_service("missing")
