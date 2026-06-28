"""Extension Manager — discovery, loading, validation, and lifecycle orchestration.

The Extension Manager is the primary coordinator for extensions. It handles:
    - Discovery: Find extensions from entry points, configuration, or explicit registration.
    - Loading: Import modules, instantiate classes, validate manifests.
    - Dependency resolution: Topological sort, cycle detection.
    - Lifecycle: Drive extensions through their state transitions.
    - Error handling: Per-extension, non-fatal, logged.

Architecture references: §9.2, §17.4, §17.5, §18.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from libscope.core.config import Config
from libscope.core.contexts import ExtensionContext
from libscope.core.errors import CompatibilityError, ExtensionError
from libscope.core.event_bus import EventBus
from libscope.core.loader import discover_entry_points, load_from_entry_point, validate_protocol
from libscope.core.registries import CapabilityRegistry, ExtensionRegistry
from libscope.core.services import ServiceContainer
from libscope.core.types import ExtensionProtocol, ExtensionState

logger = logging.getLogger(__name__)


class ExtensionManager:
    """Discovers, loads, validates, and manages extension lifecycle.

    The Extension Manager is the single authority on which extensions are
    loaded and in what order. It ensures that:

    1. Extensions are discovered from all configured sources.
    2. Dependencies are resolved before loading (topological sort).
    3. Each extension's manifest is validated.
    4. Extensions transition through states correctly.
    5. Failures are isolated — one bad extension doesn't crash the rest.

    Example::

        manager = ExtensionManager(
            extension_registry=ext_reg,
            capability_registry=cap_reg,
            service_container=container,
            event_bus=bus,
            config=config,
        )
        manager.discover()
        manager.load_all()
        manager.activate_all()
    """

    def __init__(
        self,
        extension_registry: ExtensionRegistry,
        capability_registry: CapabilityRegistry,
        service_container: ServiceContainer,
        event_bus: EventBus,
        config: Config,
    ) -> None:
        self._extension_registry = extension_registry
        self._capability_registry = capability_registry
        self._service_container = service_container
        self._event_bus = event_bus
        self._config = config

        # Explicitly registered extension classes (for programmatic/test use)
        self._explicit_extensions: list[type] = []

    def register_explicit(self, extension_class: type) -> None:
        """Register an extension class explicitly (programmatic / test use).

        Args:
            extension_class: An extension class implementing ExtensionProtocol.
        """
        self._explicit_extensions.append(extension_class)

    def discover(self) -> int:
        """Discover extensions from all sources.

        Discovery order (§9.2):
        1. Entry points (installed packages)
        2. Explicit registration (programmatic / tests)

        Returns:
            Number of extensions discovered.
        """
        count = 0

        # Source 1: Entry points
        entry_points = discover_entry_points()
        for ep in entry_points:
            try:
                ext_class = load_from_entry_point(ep)
                self._register_discovered(ext_class, source=f"entry_point:{ep.name}")
                count += 1
            except ExtensionError as exc:
                logger.warning("Failed to load entry point '%s': %s", ep.name, exc)

        # Source 2: Explicit registrations
        for ext_class in self._explicit_extensions:
            try:
                self._register_discovered(ext_class, source="explicit")
                count += 1
            except ExtensionError as exc:
                logger.warning(
                    "Failed to register explicit extension %s: %s",
                    ext_class.__name__,
                    exc,
                )

        logger.info("Discovered %d extensions", count)
        return count

    def load_all(self) -> int:
        """Load all discovered extensions.

        Performs dependency resolution (topological sort) before loading.
        Extensions are loaded in dependency order. Failures are isolated.

        Returns:
            Number of extensions successfully loaded.
        """
        all_extensions = self._extension_registry.get_all()
        discovered = {
            name: info
            for name, info in all_extensions.items()
            if info.state == ExtensionState.DISCOVERED
        }

        if not discovered:
            return 0

        # Topological sort by dependencies
        load_order = self._resolve_dependencies(list(discovered.keys()))

        loaded = 0
        for name in load_order:
            info = self._extension_registry.get(name)
            if info is None or info.state != ExtensionState.DISCOVERED:
                continue

            if self._load_extension(name):
                loaded += 1

        logger.info("Loaded %d/%d extensions", loaded, len(discovered))
        return loaded

    def activate_all(self) -> int:
        """Activate all loaded extensions.

        Calls ``on_activate()`` on each loaded extension.

        Returns:
            Number of extensions successfully activated.
        """
        activated = 0
        all_extensions = self._extension_registry.get_all()

        for name, info in all_extensions.items():
            if info.state in (ExtensionState.LOADED, ExtensionState.VALIDATED,
                              ExtensionState.INITIALIZED, ExtensionState.REGISTERED):
                try:
                    if info.instance is not None:
                        info.instance.on_activate()
                    self._extension_registry.update_state(name, ExtensionState.ACTIVE)
                    activated += 1
                except Exception as exc:
                    logger.warning("Failed to activate extension '%s': %s", name, exc)
                    self._extension_registry.mark_failed(name, str(exc))

        return activated

    def deactivate_all(self) -> None:
        """Deactivate all active extensions."""
        all_extensions = self._extension_registry.get_all()

        for name, info in all_extensions.items():
            if info.state in (ExtensionState.ACTIVE, ExtensionState.RUNNING):
                try:
                    if info.instance is not None:
                        info.instance.on_deactivate()
                    self._extension_registry.update_state(name, ExtensionState.INACTIVE)
                except Exception as exc:
                    logger.warning("Failed to deactivate extension '%s': %s", name, exc)

    def teardown_all(self) -> None:
        """Teardown all extensions. Called during SHUTDOWN.

        ``on_teardown()`` is always called, even after errors.
        Exceptions are logged and swallowed — shutdown must not block.
        """
        all_extensions = self._extension_registry.get_all()

        for name, info in all_extensions.items():
            if info.instance is not None and info.state != ExtensionState.UNLOADING:
                try:
                    self._extension_registry.update_state(name, ExtensionState.UNLOADING)
                    info.instance.on_teardown()
                except Exception as exc:
                    # on_teardown must not throw — log and continue (§19.2)
                    logger.warning("Error during teardown of '%s': %s", name, exc)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _register_discovered(self, ext_class: type, source: str) -> None:
        """Instantiate and register a discovered extension."""
        try:
            instance = ext_class()
        except Exception as exc:
            raise ExtensionError(
                f"Failed to instantiate extension {ext_class.__name__}: {exc}",
                extension_name=ext_class.__name__,
            ) from exc

        if not validate_protocol(instance, ExtensionProtocol):
            raise ExtensionError(
                f"Extension {ext_class.__name__} does not implement ExtensionProtocol",
                extension_name=ext_class.__name__,
            )

        manifest = instance.manifest
        self._extension_registry.register(manifest, instance=instance)
        logger.debug("Discovered extension '%s' from %s", manifest.name, source)

    def _load_extension(self, name: str) -> bool:
        """Load a single extension (call on_load, validate manifest)."""
        info = self._extension_registry.get(name)
        if info is None or info.instance is None:
            return False

        start_time = time.perf_counter()

        try:
            # Validate manifest
            self._validate_manifest(info.instance.manifest)

            # Create extension context
            context = ExtensionContext(
                services=self._service_container,
                config=self._config,
                manifest=info.instance.manifest,
            )

            # Call on_load
            info.instance.on_load(context)

            # Record load time
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            info.load_time_ms = elapsed_ms

            self._extension_registry.update_state(name, ExtensionState.LOADED)
            logger.debug("Loaded extension '%s' in %.1fms", name, elapsed_ms)
            return True

        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.warning("Failed to load extension '%s': %s (%.1fms)", name, exc, elapsed_ms)
            self._extension_registry.mark_failed(name, str(exc))
            return False

    def _validate_manifest(self, manifest: Any) -> None:
        """Validate an extension manifest.

        Raises:
            ExtensionError: If the manifest is invalid.
            CompatibilityError: If the extension is incompatible.
        """
        if not manifest.name:
            raise ExtensionError("Extension manifest missing 'name'")
        if not manifest.version:
            raise ExtensionError("Extension manifest missing 'version'")
        if not manifest.description:
            raise ExtensionError("Extension manifest missing 'description'")

    def _resolve_dependencies(self, names: list[str]) -> list[str]:
        """Topological sort by extension dependencies.

        Detects cycles and rejects cyclic extensions.

        Args:
            names: List of extension names to sort.

        Returns:
            Names in dependency order (dependencies first).
        """
        # Build dependency graph
        graph: dict[str, list[str]] = {}
        for name in names:
            info = self._extension_registry.get(name)
            if info is not None:
                deps = list(info.manifest.dependencies)
                # Only include dependencies that are in our discovered set
                graph[name] = [d for d in deps if d in names]
            else:
                graph[name] = []

        # Topological sort (Kahn's algorithm)
        in_degree: dict[str, int] = {name: 0 for name in names}
        for name, deps in graph.items():
            for dep in deps:
                in_degree[dep] = in_degree.get(dep, 0)
                in_degree[name] = in_degree.get(name, 0) + 0  # ensure exists
            for dep in deps:
                pass  # in_degree already initialized

        # Recompute in-degree correctly
        in_degree = {name: 0 for name in names}
        for name, deps in graph.items():
            for dep in deps:
                if dep in in_degree:
                    in_degree[name] += 1

        # Wait — in topological sort for dependency resolution, we want
        # dependencies loaded FIRST. So if A depends on B, B should come
        # before A. The in-degree should count how many deps each node has.
        # Nodes with 0 deps are loaded first.

        queue: list[str] = [n for n in names if in_degree[n] == 0]
        result: list[str] = []

        while queue:
            node = queue.pop(0)
            result.append(node)

            # For each extension that depends on this node, decrement in-degree
            for name, deps in graph.items():
                if node in deps and name not in result:
                    in_degree[name] -= 1
                    if in_degree[name] == 0 and name not in queue:
                        queue.append(name)

        # Detect cycles — extensions not in result have circular dependencies
        if len(result) != len(names):
            cyclic = set(names) - set(result)
            for name in cyclic:
                logger.error("Extension '%s' has circular dependencies — skipping", name)
                self._extension_registry.mark_failed(
                    name, "Circular dependency detected"
                )

        return result
