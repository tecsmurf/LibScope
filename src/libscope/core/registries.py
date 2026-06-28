"""Triple Registry — Extension, Capability, and Service registries.

Three specialized registries with distinct responsibilities (ADR-009):
    - ExtensionRegistry: Tracks discovered/loaded extensions by name.
    - CapabilityRegistry: Tracks capabilities by (type, name) tuples.
    - ServiceRegistry: Tracks core services for dependency injection.

Design decisions:
    - Separate classes, not one God Object — different lifecycles and query patterns.
    - ExtensionRegistry is populated during DISCOVER/LOAD.
    - CapabilityRegistry is populated during extension activation.
    - ServiceRegistry is populated during INIT.

Architecture references: §9.3, ADR-009.
"""

from __future__ import annotations

import logging
from typing import Any, TypeVar

from libscope.core.errors import FrameworkError
from libscope.core.types import CapabilityInfo, ExtensionInfo, ExtensionManifest, ExtensionState

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ExtensionRegistry:
    """Tracks all discovered and loaded extensions.

    Keyed by extension name (from manifest). Stores ExtensionInfo
    which includes manifest, state, instance, and error information.
    """

    def __init__(self) -> None:
        self._extensions: dict[str, ExtensionInfo] = {}

    def register(self, manifest: ExtensionManifest, instance: Any = None) -> None:
        """Register an extension.

        Args:
            manifest: The extension's manifest.
            instance: The extension object (may be None during discovery).
        """
        info = ExtensionInfo(manifest=manifest, instance=instance)
        self._extensions[manifest.name] = info
        logger.debug("Extension registered: %s", manifest.name)

    def get(self, name: str) -> ExtensionInfo | None:
        """Get extension info by name.

        Args:
            name: Extension name.

        Returns:
            ExtensionInfo or None if not found.
        """
        return self._extensions.get(name)

    def get_all(self) -> dict[str, ExtensionInfo]:
        """Get all registered extensions.

        Returns:
            Dict of name -> ExtensionInfo.
        """
        return dict(self._extensions)

    def get_by_category(self, category: str) -> list[ExtensionInfo]:
        """Get all extensions in a category.

        Args:
            category: Category name (e.g., "official", "community").

        Returns:
            List of ExtensionInfo in that category.
        """
        return [
            info
            for info in self._extensions.values()
            if info.manifest.category == category
        ]

    def get_by_state(self, state: ExtensionState) -> list[ExtensionInfo]:
        """Get all extensions in a given state.

        Args:
            state: The ExtensionState to filter by.

        Returns:
            List of ExtensionInfo in that state.
        """
        return [info for info in self._extensions.values() if info.state == state]

    def is_loaded(self, name: str) -> bool:
        """Check if an extension is loaded (past DISCOVERED state).

        Args:
            name: Extension name.

        Returns:
            True if the extension has been loaded.
        """
        info = self._extensions.get(name)
        if info is None:
            return False
        return info.state not in (ExtensionState.DISCOVERED, ExtensionState.FAILED)

    def update_state(self, name: str, state: ExtensionState) -> None:
        """Update an extension's lifecycle state.

        Args:
            name: Extension name.
            state: New state.

        Raises:
            FrameworkError: If the extension is not registered.
        """
        info = self._extensions.get(name)
        if info is None:
            raise FrameworkError(f"Extension '{name}' not in registry")
        info.state = state

    def mark_failed(self, name: str, error: str) -> None:
        """Mark an extension as failed.

        Args:
            name: Extension name.
            error: Error message.
        """
        info = self._extensions.get(name)
        if info is not None:
            info.state = ExtensionState.FAILED
            info.error = error

    def clear(self) -> None:
        """Remove all extensions. Used in testing."""
        self._extensions.clear()


class CapabilityRegistry:
    """Tracks capabilities provided by extensions.

    Capabilities are indexed by (capability_type, name) tuples.
    Multiple extensions can provide capabilities of the same type
    but with different names.

    Example entries:
        ("observer", "artifact") -> ArtifactObserver from libscope-stdlib
        ("analyzer", "dependency") -> DependencyAnalyzer from libscope-stdlib
        ("output_provider", "json") -> JsonOutput from libscope-stdlib
    """

    def __init__(self) -> None:
        # (capability_type, name) -> CapabilityInfo
        self._capabilities: dict[tuple[str, str], CapabilityInfo] = {}

    def register(
        self,
        capability_type: str,
        name: str,
        instance: Any,
        extension_name: str,
    ) -> None:
        """Register a capability.

        Args:
            capability_type: Type of capability ("observer", "analyzer", etc.).
            name: Unique name within the capability type.
            instance: The capability implementation object.
            extension_name: Name of the extension providing this capability.
        """
        key = (capability_type, name)
        info = CapabilityInfo(
            capability_type=capability_type,
            name=name,
            instance=instance,
            extension_name=extension_name,
        )
        self._capabilities[key] = info
        logger.debug(
            "Capability registered: %s/%s (from %s)",
            capability_type,
            name,
            extension_name,
        )

    def get(self, capability_type: str, name: str) -> Any | None:
        """Get a capability instance by type and name.

        Args:
            capability_type: Type of capability.
            name: Capability name.

        Returns:
            The capability instance, or None if not found.
        """
        info = self._capabilities.get((capability_type, name))
        return info.instance if info is not None else None

    def get_all(self, capability_type: str) -> dict[str, Any]:
        """Get all capabilities of a given type.

        Args:
            capability_type: Type of capability (e.g., "observer").

        Returns:
            Dict of name -> instance for all capabilities of that type.
        """
        return {
            info.name: info.instance
            for info in self._capabilities.values()
            if info.capability_type == capability_type
        }

    def get_by_extension(self, extension_name: str) -> list[CapabilityInfo]:
        """Get all capabilities provided by a specific extension.

        Args:
            extension_name: Extension name.

        Returns:
            List of CapabilityInfo for that extension.
        """
        return [
            info
            for info in self._capabilities.values()
            if info.extension_name == extension_name
        ]

    def has(self, capability_type: str, name: str) -> bool:
        """Check if a capability is registered.

        Args:
            capability_type: Type of capability.
            name: Capability name.

        Returns:
            True if registered.
        """
        return (capability_type, name) in self._capabilities

    def get_all_info(self) -> list[CapabilityInfo]:
        """Get all registered capability infos.

        Returns:
            List of all CapabilityInfo.
        """
        return list(self._capabilities.values())

    def clear(self) -> None:
        """Remove all capabilities. Used in testing."""
        self._capabilities.clear()


class ServiceRegistry:
    """Tracks core services for dependency injection.

    Services are singleton instances available throughout a LibScope run.
    The ServiceContainer wraps this with convenience methods.
    """

    def __init__(self) -> None:
        self._services: dict[str, tuple[Any, type | None]] = {}

    def register(self, name: str, instance: Any, service_type: type | None = None) -> None:
        """Register a service.

        Args:
            name: Service name (e.g., "event_bus", "config").
            instance: The service instance.
            service_type: Optional type for runtime type checking.
        """
        self._services[name] = (instance, service_type)
        logger.debug("Service registered: %s", name)

    def get(self, name: str) -> Any:
        """Get a service by name.

        Args:
            name: Service name.

        Returns:
            The service instance.

        Raises:
            FrameworkError: If the service is not registered.
        """
        entry = self._services.get(name)
        if entry is None:
            raise FrameworkError(f"Service '{name}' not registered")
        return entry[0]

    def get_typed(self, name: str, expected_type: type[T]) -> T:
        """Get a service with type checking.

        Args:
            name: Service name.
            expected_type: Expected type of the service.

        Returns:
            The service instance, cast to the expected type.

        Raises:
            FrameworkError: If not registered or type mismatch.
        """
        instance = self.get(name)
        if not isinstance(instance, expected_type):
            raise FrameworkError(
                f"Service '{name}' is {type(instance).__name__}, "
                f"expected {expected_type.__name__}"
            )
        return instance  # type: ignore[return-value]

    def has(self, name: str) -> bool:
        """Check if a service is registered.

        Args:
            name: Service name.

        Returns:
            True if registered.
        """
        return name in self._services

    def get_all_names(self) -> list[str]:
        """Get names of all registered services.

        Returns:
            List of service names.
        """
        return list(self._services.keys())

    def clear(self) -> None:
        """Remove all services. Used in testing."""
        self._services.clear()
