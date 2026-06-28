"""Core type definitions — protocols, enums, and data structures.

This module defines every protocol (extension point contract), enumeration,
and shared data structure used by the LibScope core. It is the single source
of truth for the type system.

Design decisions:
    - Protocols (PEP 544) for all extension contracts — structural subtyping.
    - Frozen dataclasses for immutable data structures.
    - Enums for fixed sets of values.
    - No external dependencies — stdlib only.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class Phase(enum.Enum):
    """Lifecycle phases — the 11-state state machine.

    Transitions are forward-only (Invariant I7).
    """

    INIT = "init"
    BOOTSTRAP = "bootstrap"
    CONFIGURE = "configure"
    DISCOVER = "discover"
    LOAD = "load"
    VALIDATE = "validate"
    OBSERVE = "observe"
    ANALYZE = "analyze"
    OUTPUT = "output"
    SHUTDOWN = "shutdown"


# Ordered list for forward-only transition validation
PHASE_ORDER: list[Phase] = list(Phase)


class ExtensionState(enum.Enum):
    """Extension lifecycle states."""

    DISCOVERED = "discovered"
    LOADED = "loaded"
    VALIDATED = "validated"
    INITIALIZED = "initialized"
    REGISTERED = "registered"
    ACTIVE = "active"
    RUNNING = "running"
    INACTIVE = "inactive"
    FAILED = "failed"
    UNLOADING = "unloading"


class ErrorSeverity(enum.Enum):
    """Error classification levels."""

    FATAL = "fatal"
    RECOVERABLE = "recoverable"
    EXTENSION = "extension"
    FRAMEWORK = "framework"
    USER = "user"
    CONFIGURATION = "configuration"
    COMPATIBILITY = "compatibility"


class FilterResult(enum.Enum):
    """Result of an event filter evaluation."""

    ALLOW = "allow"
    DENY = "deny"


class InsightSeverity(enum.Enum):
    """Severity levels for insight events."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ExtensionManifest:
    """Structured metadata describing an extension.

    Inspired by VS Code's extension manifest. Every extension must provide
    a manifest — it enables validation, compatibility checking, marketplace
    indexing, and user-facing information.
    """

    name: str
    version: str
    description: str
    author: str
    license: str
    category: str
    capabilities: tuple[str, ...]
    requires_libscope: str

    # Optional fields
    website: str = ""
    repository: str = ""
    tags: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    requires_python: str = ""
    permissions: tuple[str, ...] = ()
    min_sdk_version: str = ""
    feature_flags: tuple[str, ...] = ()


@dataclass
class ExtensionInfo:
    """Runtime information about a loaded extension.

    Mutable — state changes as the extension moves through its lifecycle.
    """

    manifest: ExtensionManifest
    state: ExtensionState = ExtensionState.DISCOVERED
    instance: Any = None
    error: str | None = None
    load_time_ms: float = 0.0


@dataclass(frozen=True)
class CapabilityInfo:
    """Metadata about a registered capability."""

    capability_type: str
    name: str
    instance: Any
    extension_name: str


@dataclass(frozen=True)
class Subscription:
    """Represents an event bus subscription.

    Returned by ``EventBus.subscribe()`` and used to unsubscribe.
    """

    event_type: str
    handler: Any  # Callable[[Event], None]
    priority: int
    subscription_id: str


@dataclass(frozen=True)
class EventSchema:
    """Formal definition of an event type's structure.

    Registered in the EventSchemaRegistry for validation and documentation.
    """

    event_type: str
    version: int
    producer: str
    description: str = ""
    consumers: tuple[str, ...] = ()
    fields: dict[str, Any] = field(default_factory=dict)
    examples: tuple[dict[str, Any], ...] = ()
    deprecated: bool = False
    deprecated_by: str | None = None


@dataclass(frozen=True)
class ValidationResult:
    """Result of event schema validation."""

    valid: bool
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class OutputResult:
    """Result produced by an output provider."""

    format: str
    content: str | bytes
    output_path: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Protocols — Extension Point Contracts
# ---------------------------------------------------------------------------
# These define the structural contracts that extensions implement.
# Extensions do NOT need to import or inherit from these — they just need
# to have matching method signatures (structural subtyping via PEP 544).
#
# runtime_checkable enables isinstance() checks during extension validation.
# ---------------------------------------------------------------------------


@runtime_checkable
class ExtensionProtocol(Protocol):
    """The minimal contract every extension must satisfy."""

    @property
    def manifest(self) -> ExtensionManifest: ...

    def on_load(self, context: Any) -> None:
        """Called when the extension is loaded. Receives ExtensionContext."""
        ...

    def on_activate(self) -> None:
        """Called when the extension becomes active."""
        ...

    def on_deactivate(self) -> None:
        """Called when the extension is temporarily deactivated."""
        ...

    def on_teardown(self) -> None:
        """Called during shutdown. Must release all resources."""
        ...


@runtime_checkable
class ObserverProtocol(Protocol):
    """Layer 2 capability — observes environment and runtime."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def observe(self, context: Any) -> None:
        """Run observation and emit events via the context."""
        ...


@runtime_checkable
class AnalyzerProtocol(Protocol):
    """Layer 3 capability — consumes events, produces insights."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def consumes(self) -> list[str]: ...

    @property
    def produces(self) -> list[str]: ...

    def on_event(self, event: Any) -> None:
        """Called for each matching event during streaming phase."""
        ...

    def finalize(self, context: Any) -> list[Any]:
        """Called after all events processed. Returns insight events."""
        ...


@runtime_checkable
class OutputProviderProtocol(Protocol):
    """Layer 4 capability — formats insights into output."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def output_format(self) -> str: ...

    def on_insight(self, insight: Any) -> None:
        """Called for each insight event during streaming phase."""
        ...

    def generate(self, context: Any) -> OutputResult:
        """Produce final output."""
        ...


@runtime_checkable
class InsightProviderProtocol(Protocol):
    """Layer 3 capability — provides high-level insights (AI, rules, etc.)."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def analyze(self, events: list[Any], context: Any) -> list[Any]:
        """Analyze events and return insight events."""
        ...


@runtime_checkable
class RuleProviderProtocol(Protocol):
    """Layer 3 capability — provides configurable analysis rules."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def get_rules(self) -> list[Any]:
        """Return the list of rules this provider supplies."""
        ...


@runtime_checkable
class StorageProtocol(Protocol):
    """Layer 1 capability — persists events and insights."""

    @property
    def name(self) -> str: ...

    def store(self, events: list[Any]) -> None:
        """Store a batch of events."""
        ...

    def retrieve(self, query: dict[str, Any]) -> list[Any]:
        """Retrieve events matching a query."""
        ...


@runtime_checkable
class ConfigProviderProtocol(Protocol):
    """Layer 1 capability — provides configuration from custom sources."""

    @property
    def name(self) -> str: ...

    def load(self) -> dict[str, Any]:
        """Load and return configuration as a dictionary."""
        ...


@runtime_checkable
class CLICommandProtocol(Protocol):
    """Layer 4 capability — extends the CLI with new commands."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def execute(self, args: Any) -> int:
        """Execute the command. Return exit code (0 = success)."""
        ...


@runtime_checkable
class ExporterProtocol(Protocol):
    """Layer 4 capability — exports data to external systems."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def export(self, data: Any, context: Any) -> None:
        """Export data to the external system."""
        ...


@runtime_checkable
class VisualizerProtocol(Protocol):
    """Layer 4 capability — produces visual representations."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    def visualize(self, data: Any, context: Any) -> Any:
        """Produce a visual representation."""
        ...


@runtime_checkable
class EventFilterProtocol(Protocol):
    """Layer 1 — filters or transforms events before dispatch."""

    def filter(self, event: Any) -> FilterResult | Any:
        """Return FilterResult.ALLOW, FilterResult.DENY, or a new event."""
        ...


@runtime_checkable
class LifecycleHookProtocol(Protocol):
    """Layer 1 — reacts to framework lifecycle transitions."""

    def on_phase_start(self, phase: Phase) -> None:
        """Called when a lifecycle phase begins."""
        ...

    def on_phase_end(self, phase: Phase) -> None:
        """Called when a lifecycle phase ends."""
        ...
