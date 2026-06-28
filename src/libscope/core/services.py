"""Service Container — dependency injection for extensions.

Wraps the ServiceRegistry with a convenience API that extensions use
to access core services. Extensions receive the ServiceContainer via
their context objects — they never interact with the raw registry.

Architecture references: §9.7, §33.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeVar

from libscope.core.registries import CapabilityRegistry, ServiceRegistry

if TYPE_CHECKING:
    from libscope.core.config import Config
    from libscope.core.event_bus import EventBus

T = TypeVar("T")


class ServiceContainer:
    """Convenience wrapper around the ServiceRegistry.

    Provides typed accessors for common core services and a generic
    accessor for all registered services.

    Example::

        container = ServiceContainer(service_registry)
        bus = container.get_event_bus()
        config = container.get_config()
    """

    def __init__(self, registry: ServiceRegistry) -> None:
        self._registry = registry

    def get_service(self, name: str) -> Any:
        """Get a service by name.

        Args:
            name: Service name.

        Returns:
            The service instance.

        Raises:
            FrameworkError: If the service is not registered.
        """
        return self._registry.get(name)

    def get_service_typed(self, name: str, expected_type: type[T]) -> T:
        """Get a service with runtime type checking.

        Args:
            name: Service name.
            expected_type: Expected type.

        Returns:
            The service instance, typed.

        Raises:
            FrameworkError: If not registered or type mismatch.
        """
        return self._registry.get_typed(name, expected_type)

    def get_event_bus(self) -> EventBus:
        """Get the Event Bus service.

        Returns:
            The EventBus instance.
        """
        from libscope.core.event_bus import EventBus

        return self._registry.get_typed("event_bus", EventBus)

    def get_config(self) -> Config:
        """Get the Configuration service.

        Returns:
            The Config instance.
        """
        from libscope.core.config import Config

        return self._registry.get_typed("config", Config)

    def get_capability_registry(self) -> CapabilityRegistry:
        """Get the Capability Registry.

        Returns:
            The CapabilityRegistry instance.
        """
        return self._registry.get_typed("capability_registry", CapabilityRegistry)

    def has_service(self, name: str) -> bool:
        """Check if a service is registered.

        Args:
            name: Service name.

        Returns:
            True if registered.
        """
        return self._registry.has(name)
