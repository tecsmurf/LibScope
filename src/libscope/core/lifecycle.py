"""Lifecycle Manager — the 11-phase state machine.

Orchestrates the full lifecycle of a LibScope run:
    INIT → BOOTSTRAP → CONFIGURE → DISCOVER → LOAD → VALIDATE →
    OBSERVE → ANALYZE → OUTPUT → SHUTDOWN

Forward-only transitions (Invariant I7). Phase boundary events emitted
on the Event Bus. Error handling per-phase (fatal vs recoverable).

Architecture references: §24, Invariant I7.
"""

from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path
from typing import Any

from libscope.core.config import Config
from libscope.core.contexts import AnalysisContext, ObservationContext, OutputContext
from libscope.core.errors import FatalError, LifecycleError
from libscope.core.event_bus import EventBus
from libscope.core.extension_manager import ExtensionManager
from libscope.core.registries import CapabilityRegistry, ExtensionRegistry, ServiceRegistry
from libscope.core.schemas import EventSchemaRegistry
from libscope.core.services import ServiceContainer
from libscope.core.types import Phase, PHASE_ORDER

logger = logging.getLogger(__name__)


class LifecycleManager:
    """Orchestrates the LibScope lifecycle — 11 phases from INIT to SHUTDOWN.

    The Lifecycle Manager is the top-level coordinator. It:
    - Creates core services (INIT)
    - Configures the framework (CONFIGURE)
    - Discovers and loads extensions (DISCOVER, LOAD, VALIDATE)
    - Runs observers, analyzers, and output providers (OBSERVE, ANALYZE, OUTPUT)
    - Shuts everything down cleanly (SHUTDOWN)

    Thread safety: Not thread-safe. Single-threaded execution.

    Example::

        manager = LifecycleManager()
        results = manager.run(target_path=Path("."))
    """

    def __init__(self) -> None:
        self._current_phase: Phase | None = None
        self._phase_durations: dict[Phase, float] = {}

        # Core services — created during INIT
        self._event_bus: EventBus | None = None
        self._extension_registry: ExtensionRegistry | None = None
        self._capability_registry: CapabilityRegistry | None = None
        self._service_registry: ServiceRegistry | None = None
        self._service_container: ServiceContainer | None = None
        self._schema_registry: EventSchemaRegistry | None = None
        self._config: Config | None = None
        self._extension_manager: ExtensionManager | None = None

        # Run correlation ID
        self._correlation_id: str = str(uuid.uuid4())

    @property
    def current_phase(self) -> Phase | None:
        """The current lifecycle phase."""
        return self._current_phase

    @property
    def phase_durations(self) -> dict[Phase, float]:
        """Duration of each completed phase in seconds."""
        return dict(self._phase_durations)

    def run(
        self,
        target_path: Path | None = None,
        cli_overrides: dict[str, Any] | None = None,
        explicit_extensions: list[type] | None = None,
    ) -> dict[str, Any]:
        """Execute the full lifecycle.

        This is the main entry point for a LibScope run.

        Args:
            target_path: Project directory to analyze.
            cli_overrides: CLI-provided configuration overrides.
            explicit_extensions: Extension classes to register explicitly.

        Returns:
            A dict with run results and metadata.
        """
        target = target_path or Path(".")
        results: dict[str, Any] = {
            "correlation_id": self._correlation_id,
            "target_path": str(target),
            "phases_completed": [],
            "extensions_loaded": 0,
            "events_emitted": 0,
        }

        try:
            # INIT — create core services
            self._execute_phase(Phase.INIT, lambda: self._phase_init())

            # BOOTSTRAP — register base schemas, set up self-observability
            self._execute_phase(Phase.BOOTSTRAP, lambda: self._phase_bootstrap())

            # CONFIGURE — load configuration
            self._execute_phase(
                Phase.CONFIGURE,
                lambda: self._phase_configure(target, cli_overrides),
            )

            # DISCOVER — find extensions
            self._execute_phase(Phase.DISCOVER, lambda: self._phase_discover(explicit_extensions))

            # LOAD — import and instantiate extensions
            self._execute_phase(Phase.LOAD, lambda: self._phase_load())

            # VALIDATE — validate manifests and capabilities
            self._execute_phase(Phase.VALIDATE, lambda: self._phase_validate())

            # OBSERVE — run observers
            self._execute_phase(Phase.OBSERVE, lambda: self._phase_observe(target))

            # ANALYZE — run analyzers
            self._execute_phase(Phase.ANALYZE, lambda: self._phase_analyze())

            # OUTPUT — run output providers
            self._execute_phase(Phase.OUTPUT, lambda: self._phase_output(target))

            results["phases_completed"] = [p.value for p in self._phase_durations]

        except FatalError as exc:
            logger.error("Fatal error during %s: %s", self._current_phase, exc)
            results["fatal_error"] = str(exc)
        except Exception as exc:
            logger.exception("Unexpected error during %s", self._current_phase)
            results["unexpected_error"] = str(exc)
        finally:
            # SHUTDOWN — always runs
            self._execute_phase(Phase.SHUTDOWN, lambda: self._phase_shutdown())
            results["phase_durations"] = {
                p.value: d for p, d in self._phase_durations.items()
            }
            if self._event_bus:
                results["events_emitted"] = self._event_bus.emit_count

        return results

    # ------------------------------------------------------------------
    # Phase implementations
    # ------------------------------------------------------------------

    def _phase_init(self) -> None:
        """INIT — create core services. Minimal, cannot fail."""
        self._event_bus = EventBus()
        self._extension_registry = ExtensionRegistry()
        self._capability_registry = CapabilityRegistry()
        self._service_registry = ServiceRegistry()
        self._schema_registry = EventSchemaRegistry()
        self._service_container = ServiceContainer(self._service_registry)

        # Register core services
        self._service_registry.register("event_bus", self._event_bus)
        self._service_registry.register("extension_registry", self._extension_registry)
        self._service_registry.register("capability_registry", self._capability_registry)
        self._service_registry.register("service_registry", self._service_registry)
        self._service_registry.register("schema_registry", self._schema_registry)

    def _phase_bootstrap(self) -> None:
        """BOOTSTRAP — register base event schemas, set up tracing."""
        assert self._event_bus is not None
        assert self._config is None  # Config not yet loaded

        # Enable tracing if requested via env var (config not loaded yet)
        import os

        if os.environ.get("LIBSCOPE_DEBUG__TRACE_EVENTS", "").lower() in ("true", "1"):
            self._event_bus.set_trace_callback(
                lambda msg: logger.debug("[TRACE] %s", msg)
            )

    def _phase_configure(
        self,
        target: Path,
        cli_overrides: dict[str, Any] | None,
    ) -> None:
        """CONFIGURE — load and merge configuration."""
        assert self._service_registry is not None

        self._config = Config.load(
            project_path=target,
            cli_overrides=cli_overrides,
        )
        self._service_registry.register("config", self._config)

        # Enable tracing from config
        if self._config.get("debug.trace_events", False) and self._event_bus:
            self._event_bus.set_trace_callback(
                lambda msg: logger.debug("[TRACE] %s", msg)
            )

    def _phase_discover(self, explicit_extensions: list[type] | None) -> None:
        """DISCOVER — find extensions from all sources."""
        assert self._extension_registry is not None
        assert self._capability_registry is not None
        assert self._service_container is not None
        assert self._event_bus is not None
        assert self._config is not None

        self._extension_manager = ExtensionManager(
            extension_registry=self._extension_registry,
            capability_registry=self._capability_registry,
            service_container=self._service_container,
            event_bus=self._event_bus,
            config=self._config,
        )
        self._service_registry.register("extension_manager", self._extension_manager)  # type: ignore[union-attr]

        # Register explicit extensions
        if explicit_extensions:
            for ext_class in explicit_extensions:
                self._extension_manager.register_explicit(ext_class)

        self._extension_manager.discover()

    def _phase_load(self) -> None:
        """LOAD — import and instantiate extensions."""
        assert self._extension_manager is not None
        self._extension_manager.load_all()

    def _phase_validate(self) -> None:
        """VALIDATE — validate manifests and capabilities."""
        assert self._extension_manager is not None
        self._extension_manager.activate_all()

    def _phase_observe(self, target: Path) -> None:
        """OBSERVE — run all registered observers."""
        assert self._capability_registry is not None
        assert self._event_bus is not None
        assert self._config is not None

        observers = self._capability_registry.get_all("observer")
        if not observers:
            logger.info("No observers registered — skipping OBSERVE phase")
            return

        context = ObservationContext(
            event_bus=self._event_bus,
            config=self._config,
            target_path=target,
            correlation_id=self._correlation_id,
        )

        for name, observer in observers.items():
            try:
                logger.debug("Running observer: %s", name)
                observer.observe(context)
            except Exception as exc:
                logger.warning("Observer '%s' failed: %s", name, exc)

    def _phase_analyze(self) -> None:
        """ANALYZE — run all registered analyzers."""
        assert self._capability_registry is not None
        assert self._event_bus is not None
        assert self._config is not None

        analyzers = self._capability_registry.get_all("analyzer")
        if not analyzers:
            logger.info("No analyzers registered — skipping ANALYZE phase")
            return

        context = AnalysisContext(
            event_bus=self._event_bus,
            config=self._config,
            correlation_id=self._correlation_id,
        )

        for name, analyzer in analyzers.items():
            try:
                logger.debug("Running analyzer: %s", name)
                analyzer.finalize(context)
            except Exception as exc:
                logger.warning("Analyzer '%s' failed: %s", name, exc)

    def _phase_output(self, target: Path) -> None:
        """OUTPUT — run all registered output providers."""
        assert self._capability_registry is not None
        assert self._event_bus is not None
        assert self._config is not None

        providers = self._capability_registry.get_all("output_provider")
        if not providers:
            logger.info("No output providers registered — skipping OUTPUT phase")
            return

        context = OutputContext(
            event_bus=self._event_bus,
            config=self._config,
            correlation_id=self._correlation_id,
        )

        for name, provider in providers.items():
            try:
                logger.debug("Running output provider: %s", name)
                provider.generate(context)
            except Exception as exc:
                logger.warning("Output provider '%s' failed: %s", name, exc)

    def _phase_shutdown(self) -> None:
        """SHUTDOWN — teardown all extensions, release resources."""
        if self._extension_manager is not None:
            self._extension_manager.deactivate_all()
            self._extension_manager.teardown_all()

    # ------------------------------------------------------------------
    # Phase execution wrapper
    # ------------------------------------------------------------------

    def _execute_phase(self, phase: Phase, action: Any) -> None:
        """Execute a lifecycle phase with timing and validation.

        Enforces forward-only transitions (Invariant I7).
        Emits phase boundary events on the Event Bus.

        Args:
            phase: The phase to execute.
            action: Callable to run during this phase.
        """
        # Validate forward-only transition
        if self._current_phase is not None:
            current_idx = PHASE_ORDER.index(self._current_phase)
            next_idx = PHASE_ORDER.index(phase)
            if next_idx <= current_idx and phase != Phase.SHUTDOWN:
                raise LifecycleError(
                    f"Cannot transition from {self._current_phase.value} "
                    f"to {phase.value} — forward-only transitions"
                )

        self._current_phase = phase
        start = time.perf_counter()

        logger.debug("Phase started: %s", phase.value)

        # Emit phase start event (if bus exists)
        if self._event_bus is not None:
            from libscope.events.lifecycle import PhaseStartedEvent

            self._event_bus.emit(PhaseStartedEvent(
                phase=phase.value,
                source="lifecycle_manager",
                correlation_id=self._correlation_id,
            ))

        try:
            action()
        finally:
            elapsed = time.perf_counter() - start
            self._phase_durations[phase] = elapsed

            logger.debug("Phase completed: %s (%.3fs)", phase.value, elapsed)

            # Emit phase completed event (if bus exists)
            if self._event_bus is not None:
                from libscope.events.lifecycle import PhaseCompletedEvent

                self._event_bus.emit(PhaseCompletedEvent(
                    phase=phase.value,
                    duration_seconds=elapsed,
                    source="lifecycle_manager",
                    correlation_id=self._correlation_id,
                ))
