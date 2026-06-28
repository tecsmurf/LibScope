<p align="center">
  <h1 align="center">LibScope</h1>
  <p align="center">
    <strong>Observability and intelligence platform for Python dependencies.</strong>
  </p>
  <p align="center">
    <a href="#installation">Installation</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#extending-libscope">Extending</a> •
    <a href="#contributing">Contributing</a>
  </p>
</p>

---

> *LibScope does not solve problems. LibScope creates a platform where problems can be solved.*

LibScope is an open-source, extensible framework that helps developers understand their Python dependencies — what's installed, what's imported, what's actually used, and whether it's being used well.

LibScope **never** modifies your code. It only observes, analyzes, and provides insights.

## Status

⚠️ **Pre-alpha** — Under active development. APIs will change.

| | |
|---|---|
| **Python** | 3.10 · 3.11 · 3.12 · 3.13 |
| **License** | MIT |
| **Dependencies** | Zero runtime (stdlib only) |

## Installation

```bash
pip install libscope
```

For development:

```bash
git clone https://github.com/libscope/libscope.git
cd libscope
pip install -e ".[dev]"
```

## Quick Start

```bash
# Show version
libscope version

# Scan current project for dependency insights
libscope scan

# Scan a specific directory
libscope scan /path/to/project

# List loaded extensions
libscope extensions list
```

## Core Principles

| Principle | Meaning |
|---|---|
| **Everything is an Event** | All data flows as typed, immutable events through the Event Bus |
| **Everything is an Extension** | All functionality beyond the core is delivered via extensions |
| **Everything is Observable** | The framework itself emits telemetry events |
| **Everything is Replaceable** | Every component can be swapped via the extension system |
| **Core Knows Nothing** | The core has zero knowledge of specific libraries or domains |
| **Mechanism over Policy** | Core provides mechanisms; extensions decide policy |

## Architecture

LibScope follows a strict **four-layer architecture** where each layer only depends on the layers below it. Communication between layers happens exclusively through **typed events** on the Event Bus.

### Layer Diagram

```mermaid
graph TB
    subgraph "Layer 4 · Interface"
        CLI["CLI Commands"]
        OUT["Output Providers"]
        EXP["Exporters"]
        VIS["Visualizers"]
    end

    subgraph "Layer 3 · Intelligence"
        ANA["Analyzers"]
        INS["Insight Providers"]
        RUL["Rule Providers"]
    end

    subgraph "Layer 2 · Observation"
        OBS_A["Artifact Observer"]
        OBS_I["Import Observer"]
        OBS_R["Runtime Observer"]
    end

    subgraph "Layer 1 · Core"
        EB["Event Bus"]
        REG["Triple Registry"]
        CFG["Configuration"]
        LCM["Lifecycle Manager"]
        EXT["Extension Manager"]
        SVC["Service Container"]
    end

    CLI --> EB
    OUT --> EB
    EXP --> EB
    VIS --> EB
    ANA --> EB
    INS --> EB
    RUL --> EB
    OBS_A --> EB
    OBS_I --> EB
    OBS_R --> EB

    style EB fill:#6366f1,stroke:#4f46e5,color:#fff
    style REG fill:#6366f1,stroke:#4f46e5,color:#fff
    style CFG fill:#6366f1,stroke:#4f46e5,color:#fff
    style LCM fill:#6366f1,stroke:#4f46e5,color:#fff
    style EXT fill:#6366f1,stroke:#4f46e5,color:#fff
    style SVC fill:#6366f1,stroke:#4f46e5,color:#fff
    style OBS_A fill:#0ea5e9,stroke:#0284c7,color:#fff
    style OBS_I fill:#0ea5e9,stroke:#0284c7,color:#fff
    style OBS_R fill:#0ea5e9,stroke:#0284c7,color:#fff
    style ANA fill:#f59e0b,stroke:#d97706,color:#fff
    style INS fill:#f59e0b,stroke:#d97706,color:#fff
    style RUL fill:#f59e0b,stroke:#d97706,color:#fff
    style CLI fill:#10b981,stroke:#059669,color:#fff
    style OUT fill:#10b981,stroke:#059669,color:#fff
    style EXP fill:#10b981,stroke:#059669,color:#fff
    style VIS fill:#10b981,stroke:#059669,color:#fff
```

### Event Flow

The full lifecycle runs through **10 phases** in strict forward-only order. Here's how events flow through the system during a scan:

```mermaid
sequenceDiagram
    participant CLI as CLI
    participant LCM as Lifecycle Manager
    participant EM as Extension Manager
    participant OBS as Observers
    participant EB as Event Bus
    participant ANA as Analyzers
    participant OUT as Output Providers

    CLI->>LCM: run(target_path)

    Note over LCM: INIT · BOOTSTRAP · CONFIGURE

    LCM->>EM: discover()
    EM-->>EB: extension.loaded

    Note over LCM: DISCOVER · LOAD · VALIDATE

    LCM->>OBS: observe(context)
    OBS-->>EB: artifact.dependency.discovered
    OBS-->>EB: import.module.detected

    Note over LCM: OBSERVE

    EB->>ANA: on_event(artifact_event)
    LCM->>ANA: finalize(context)
    ANA-->>EB: insight.warning.emitted

    Note over LCM: ANALYZE

    EB->>OUT: on_insight(insight_event)
    LCM->>OUT: generate(context)
    OUT-->>CLI: OutputResult

    Note over LCM: OUTPUT · SHUTDOWN
```

### Extension Architecture

Extensions plug into the framework by providing **capabilities** — implementations of well-defined protocols:

```mermaid
graph LR
    subgraph "Extension Package"
        EXT["Extension Class"]
        MAN["Manifest"]
        CAP1["Observer"]
        CAP2["Analyzer"]
    end

    subgraph "Core"
        ER["Extension Registry"]
        CR["Capability Registry"]
        EB["Event Bus"]
    end

    EXT --> MAN
    EXT --> CAP1
    EXT --> CAP2
    MAN -.->|register| ER
    CAP1 -.->|register| CR
    CAP2 -.->|register| CR
    CAP1 -.->|emit| EB
    CAP2 -.->|subscribe| EB

    style EXT fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style MAN fill:#a78bfa,stroke:#8b5cf6,color:#fff
    style CAP1 fill:#0ea5e9,stroke:#0284c7,color:#fff
    style CAP2 fill:#f59e0b,stroke:#d97706,color:#fff
    style ER fill:#6366f1,stroke:#4f46e5,color:#fff
    style CR fill:#6366f1,stroke:#4f46e5,color:#fff
    style EB fill:#6366f1,stroke:#4f46e5,color:#fff
```

### Core Components

| Component | Responsibility |
|---|---|
| **Event Bus** | Synchronous pub-sub with wildcard matching, priority ordering, filtering, and tracing |
| **Extension Registry** | Tracks all discovered/loaded extensions and their lifecycle state |
| **Capability Registry** | Indexes capabilities by (type, name) — observers, analyzers, output providers, etc. |
| **Service Registry** | Dependency injection for core services |
| **Configuration** | 5-layer TOML config: defaults → user → project → env vars → CLI |
| **Lifecycle Manager** | Orchestrates the 10-phase state machine (INIT → SHUTDOWN) |
| **Extension Manager** | Discovery (entry points + explicit), dependency resolution, failure isolation |
| **Extension Loader** | Low-level module import from entry points, dotted paths, or file paths |
| **Schema Registry** | Formal event type definitions for validation and documentation |

### Capability Types

Extensions can provide any combination of these capabilities:

| Capability | Layer | Protocol | Purpose |
|---|---|---|---|
| **Observer** | 2 | `ObserverProtocol` | Observe environment/runtime, emit raw events |
| **Analyzer** | 3 | `AnalyzerProtocol` | Consume events, produce insights |
| **Insight Provider** | 3 | `InsightProviderProtocol` | High-level analysis (AI, rules) |
| **Rule Provider** | 3 | `RuleProviderProtocol` | Configurable analysis rules |
| **Output Provider** | 4 | `OutputProviderProtocol` | Format insights into output |
| **CLI Command** | 4 | `CLICommandProtocol` | Extend the CLI |
| **Exporter** | 4 | `ExporterProtocol` | Export to external systems |
| **Visualizer** | 4 | `VisualizerProtocol` | Visual representations |
| **Storage** | 1 | `StorageProtocol` | Persist events/insights |
| **Config Provider** | 1 | `ConfigProviderProtocol` | Custom config sources |

## Extending LibScope

### Writing an Extension

```python
from libscope.sdk.base_extension import BaseExtension
from libscope.sdk.base_observer import BaseObserver
from libscope.sdk.decorators import extension
from libscope.core.types import ExtensionManifest


@extension(
    name="my-extension",
    version="0.1.0",
    description="Discovers something useful",
    capabilities=("observer",),
)
class MyExtension(BaseExtension):

    def on_load(self, context):
        # Register capabilities
        cap_reg = context.services.get_capability_registry()
        cap_reg.register("observer", "my-observer", MyObserver(), "my-extension")


class MyObserver(BaseObserver):
    name = "my-observer"
    description = "Observes something"

    def observe(self, context):
        # Emit events via the event bus
        from libscope.sdk.events import EventBuilder
        event = EventBuilder.artifact_discovered(
            source="my-observer",
            artifact_name="example-package",
            artifact_version="1.0.0",
        )
        context.event_bus.emit(event)
```

### Testing Extensions

```python
from libscope.sdk.testing import ExtensionTestHarness

def test_my_extension():
    harness = ExtensionTestHarness(MyExtension)
    harness.load()
    harness.activate()

    # Verify capabilities registered
    assert harness.capability_registry.has("observer", "my-observer")

    harness.teardown()
```

### Distribution

Extensions are distributed as standard Python packages with an entry point:

```toml
# pyproject.toml of your extension package
[project.entry-points."libscope.extensions"]
my-extension = "my_extension:MyExtension"
```

## Project Structure

```
src/libscope/
├── __init__.py              # Package root, version
├── core/                    # Layer 1 — zero external dependencies
│   ├── types.py             # Protocols, enums, dataclasses
│   ├── errors.py            # Error classification
│   ├── event_bus.py         # Synchronous pub-sub
│   ├── registries.py        # Extension, Capability, Service registries
│   ├── config.py            # 5-layer TOML configuration
│   ├── services.py          # Service container (DI)
│   ├── loader.py            # Extension module loader
│   ├── schemas.py           # Event schema registry
│   ├── lifecycle.py         # 10-phase state machine
│   ├── extension_manager.py # Discovery, loading, dependency resolution
│   └── contexts.py          # Phase execution contexts
├── events/                  # Typed event definitions
│   ├── base.py              # Base Event dataclass
│   ├── artifact.py          # Artifact discovery events
│   ├── import_.py           # Import detection events
│   ├── lifecycle.py         # Phase boundary events
│   ├── extension.py         # Extension lifecycle events
│   ├── telemetry.py         # Self-observability events
│   ├── diagnostic.py        # Error reporting events
│   ├── insight.py           # Analysis result events
│   └── metric.py            # Quantitative measurement events
├── sdk/                     # Extension SDK — convenience layer
│   ├── base_extension.py    # BaseExtension ABC
│   ├── base_observer.py     # BaseObserver ABC
│   ├── base_analyzer.py     # BaseAnalyzer ABC
│   ├── base_output.py       # BaseOutputProvider ABC
│   ├── decorators.py        # @handles, @extension decorators
│   ├── events.py            # EventBuilder fluent factory
│   └── testing.py           # MockEventBus, ExtensionTestHarness
└── cli/                     # CLI interface
    ├── main.py              # Entry point (argparse)
    └── commands/
        ├── version.py       # libscope version
        ├── scan.py          # libscope scan
        └── extensions.py    # libscope extensions list
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and contribution guidelines.

```bash
# Run tests
pytest tests/ -v

# Type checking
mypy src/libscope --strict

# Lint
ruff check src/ tests/
```

## Architecture Specification

For the complete architecture specification including ADRs, invariants, constraints, and design rationale, see [libscope_architecture.md](libscope_architecture.md).

## License

MIT — see [LICENSE](LICENSE).
