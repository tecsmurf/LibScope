# LibScope — Architecture Design Document

> **Version:** 0.3.0-final  
> **Status:** Approved  
> **Date:** 2026-06-27  

---

> **LibScope does not solve problems.**  
> **LibScope creates a platform where problems can be solved.**

---

## Table of Contents

**Part I — Identity**
1. [Identity & Philosophy](#1-identity--philosophy)
2. [Vision](#2-vision)
3. [Architecture Goals](#3-architecture-goals)
4. [Architecture Constraints](#4-architecture-constraints)
5. [Architectural Invariants](#5-architectural-invariants)
6. [Design Philosophy](#6-design-philosophy)
7. [What Belongs Outside LibScope](#7-what-belongs-outside-libscope)

**Part II — System Design**
8. [System Architecture](#8-system-architecture)
9. [Core Components](#9-core-components)
10. [Core vs SDK Boundaries](#10-core-vs-sdk-boundaries)
11. [Capability Architecture](#11-capability-architecture)
12. [Execution Contexts](#12-execution-contexts)

**Part III — Event System**
13. [Event System](#13-event-system)
14. [Event Naming Convention](#14-event-naming-convention)
15. [Event Payload Guidelines](#15-event-payload-guidelines)
16. [Event Versioning Policy](#16-event-versioning-policy)

**Part IV — Extension Architecture**
17. [Extension Architecture](#17-extension-architecture)
18. [Extension Dependency Rules](#18-extension-dependency-rules)
19. [Extension Resource Management](#19-extension-resource-management)
20. [Long-Running Extensions](#20-long-running-extensions)
21. [Observer Architecture](#21-observer-architecture)
22. [Analyzer Architecture](#22-analyzer-architecture)
23. [Output Provider Architecture](#23-output-provider-architecture)

**Part V — Runtime**
24. [Lifecycle State Machine](#24-lifecycle-state-machine)
25. [Configuration System](#25-configuration-system)
26. [Configuration Philosophy](#26-configuration-philosophy)
27. [Failure Philosophy & Recovery](#27-failure-philosophy--recovery)

**Part VI — Quality & Trust**
28. [Security & Privacy Philosophy](#28-security--privacy-philosophy)
29. [Performance Philosophy](#29-performance-philosophy)
30. [Extension Performance Budget](#30-extension-performance-budget)
31. [Self-Observability](#31-self-observability)
32. [Dependency Philosophy](#32-dependency-philosophy)
33. [Dependency Injection Philosophy](#33-dependency-injection-philosophy)
34. [Testing Philosophy](#34-testing-philosophy)

**Part VII — Governance & Evolution**
35. [Feature Maturity Lifecycle](#35-feature-maturity-lifecycle)
36. [Versioning Philosophy](#36-versioning-philosophy)
37. [Compatibility Promise](#37-compatibility-promise)
38. [Extension Ecosystem](#38-extension-ecosystem)
39. [Evolution Strategy](#39-evolution-strategy)
40. [Extension Review Guidelines](#40-extension-review-guidelines)
41. [AI Architecture](#41-ai-architecture)
42. [Future Language Support](#42-future-language-support)

**Part VIII — Standards & Structure**
43. [Reserved Namespaces & Event IDs](#43-reserved-namespaces--event-ids)
44. [Naming Conventions](#44-naming-conventions)
45. [Coding Standards](#45-coding-standards)
46. [Repository Structure](#46-repository-structure)

**Part IX — Community**
47. [Documentation Strategy](#47-documentation-strategy)
48. [Open Source Governance](#48-open-source-governance)
49. [Community Philosophy](#49-community-philosophy)
50. [Development Roadmap](#50-development-roadmap)

**Part X — Reference**
51. [Architectural Risks & Mitigations](#51-architectural-risks--mitigations)
52. [Architecture FAQ](#52-architecture-faq)
53. [Glossary](#53-glossary)
54. [Appendix: Decision Records](#54-appendix-decision-records)

---

# Part I — Identity

---

# 1. Identity & Philosophy

## 1.1 The LibScope Principles

These seven principles define LibScope's permanent identity. Every contributor, maintainer, and extension author should know them by heart. They are not guidelines — they are **laws** of the architecture.

### ① Everything is an Event

All communication, observation, and data flow is represented as typed, immutable events. There is no side-channel. If it happened, there is an event for it.

### ② Everything is an Extension

Every capability in LibScope — observing, analyzing, outputting, storing, providing rules, providing AI insights — is an extension point that can be implemented, replaced, or composed by extensions.

### ③ Everything is Observable

LibScope observes dependencies. But LibScope also observes *itself*. Extension load times, event throughput, dropped events, memory usage — the framework's own behavior is observable through the same event system it provides to extensions.

### ④ Everything is Replaceable

No component is sacred. The event bus, the configuration system, the extension manager, the CLI — every major subsystem can be swapped out by an extension that implements the same contract.

### ⑤ Core Knows Nothing

The core has no knowledge of Pandas, NumPy, Requests, TensorFlow, PyTorch, FastAPI, OpenAI, HTML, JSON, or any other specific technology. It provides mechanisms. Extensions provide intelligence.

### ⑥ Documentation is Architecture

If a component cannot be understood without reading its implementation, the architecture has failed. Documentation is not a byproduct — it is a structural element of the system.

### ⑦ Mechanism over Policy

The core provides **mechanisms** (how to emit events, how to load extensions, how to route data). Extensions provide **policies** (what to analyze, what thresholds matter, what to report). This separation is what allows the framework to evolve for decades.

## 1.2 The Platform Statement

LibScope is not a tool. It is a **platform**.

A tool solves a specific problem. A platform creates an environment where an entire class of problems can be solved — by the core team, by the community, by enterprises, by individuals.

pytest is a platform for testing. VS Code is a platform for editing. LibScope is a platform for dependency intelligence.

---

# 2. Vision

## 2.1 Purpose

LibScope exists to answer a question every developer eventually asks but no tool answers well:

> *"What are my dependencies actually doing?"*

Existing tools tell you *what* is installed (`pip list`), or *how fast* your code runs (profilers). None of them tell you whether your dependencies are being used efficiently, whether you have phantom imports, or how a library behaves at runtime — all in one coherent platform.

## 2.2 Mission

Empower every developer to **understand, observe, and optimize** their dependency ecosystem — locally, transparently, and without modifying any third-party code.

## 2.3 Goals

| Goal | Description |
|---|---|
| **Observability** | Surface what artifacts are installed, imported, and actually used at runtime. |
| **Intelligence** | Provide actionable insights about artifact behavior, performance, and efficiency. |
| **Extensibility** | Enable the community to build extensions for any library, any analysis, any output format. |
| **Simplicity** | Keep the core small enough that a single developer can understand it in one afternoon. |
| **Longevity** | Design for a 10-year evolution horizon without core API breakage. |
| **Adoption** | Make LibScope as natural to install as pytest or ruff. |

## 2.4 Non-Goals

| Non-Goal | Rationale |
|---|---|
| Modifying third-party code | LibScope is read-only. Observation, never mutation. |
| Being a general profiler | Profiling is a means, not the mission. LibScope profiles dependencies, not arbitrary code. |
| Hardcoding library knowledge | No library-specific logic in core. All library intelligence lives in extensions. |
| Requiring cloud connectivity | Local-first. Cloud is an optional extension. |
| Designing around AI | AI-powered insights are an extension, not a core dependency. |
| Optimizing for today's feature set | Optimize for the architecture that survives the next decade. |

---

# 3. Architecture Goals

These goals serve as the **benchmark** against which every future change is evaluated. Before merging any architectural change, ask: *"Does this advance or regress these goals?"*

| Goal | Description | Measurement |
|---|---|---|
| **Extensible** | New capabilities added without modifying core | Any new feature can be delivered as an extension |
| **Predictable** | Deterministic, understandable behavior | Same inputs and config → same outputs |
| **Testable** | Every component testable in isolation | Core >95% coverage; every extension point has SDK test utilities |
| **Low Coupling** | Interact through contracts, not implementations | No cross-boundary imports; all communication via events or services |
| **High Cohesion** | Single, well-defined responsibility per component | Every module answers "what does this do?" in one sentence |
| **Backward Compatible** | Existing extensions work across minor releases | Compatibility tests against last 3 minor releases |
| **Extension Friendly** | Writing an extension is easy and well-documented | Working extension in < 30 minutes from docs alone |
| **Language Aware** | Language-agnostic abstractions where possible | Core uses "artifact," "dependency," "module" (see [§42](#42-future-language-support)) |

---

# 4. Architecture Constraints

Constraints are **hard rules** that protect the architecture from gradual degradation. Violating a constraint requires an RFC with explicit justification and approval from ≥ 2 core maintainers.

| # | Constraint | Rationale |
|---|---|---|
| **C1** | Core must remain under **15 modules** (files in `libscope/core/`). | Forces simplicity. If core grows, something belongs in SDK or an extension. |
| **C2** | Core must have **zero runtime dependencies** beyond Python stdlib (+ `tomli` for 3.10). | Supply chain security. Installable anywhere. |
| **C3** | **No circular imports** across layers. Enforced by CI. | Architectural layering has no meaning if imports violate it. |
| **C4** | **Extension API changes require an RFC.** No exceptions. | API stability is a contract with the community. |
| **C5** | Event Bus must remain **synchronous by default** unless an RFC approves otherwise. | Async dispatch fundamentally changes the programming model. |
| **C6** | Every **public API** must have a docstring and at least one test. | Undocumented/untested APIs are not public APIs — they are accidents. |
| **C7** | New **extension points** (new protocol in `core/types.py`) require architectural review by ≥ 2 core maintainers. | Extension points are the most permanent part of the API surface. |

---

# 5. Architectural Invariants

Invariants are **permanent truths** about LibScope. They are not constraints (constraints can be relaxed via RFC). Invariants **never change.** If an invariant is violated, it is a bug.

| # | Invariant |
|---|---|
| **I1** | Events are **immutable**. Once emitted, no component may modify an event. |
| **I2** | Extensions **never communicate directly**. All inter-extension communication flows through events. |
| **I3** | Core has **no knowledge of specific libraries** (Pandas, NumPy, Requests, etc.). |
| **I4** | All capabilities are **registered** in the Capability Registry. Unregistered capabilities do not participate. |
| **I5** | Core **never imports** from Layer 2 (Observation), Layer 3 (Intelligence), or Layer 4 (Interface). |
| **I6** | Event dispatch order is **deterministic**. Given the same subscribers and priorities, dispatch order is identical. |
| **I7** | The Lifecycle Manager enforces **forward-only phase transitions**. No phase can revert to a prior phase. |
| **I8** | Configuration is **immutable after the CONFIGURE phase**. |
| **I9** | LibScope **never modifies third-party code**. Observation only. |
| **I10** | Extensions **opt-in**. No extension is activated unless explicitly installed and not disabled. |

---

# 6. Design Philosophy

## 6.1 Core Design Principles

| Principle | Application in LibScope |
|---|---|
| **SOLID** | Single responsibility per component. Open for extension, closed for modification. Dependencies inverted via injection. |
| **KISS** | Core is ~10 modules. No pattern unless it solves a concrete problem. |
| **YAGNI** | Features not implemented until architecture is documented and RFC accepted. |
| **DRY** | Common behaviors extracted into Extension SDK. |
| **Composition over Inheritance** | Extensions compose capabilities rather than inheriting from monolithic base. |
| **Event-Driven** | All inter-component communication through typed events. |
| **Extension-First** | If a feature *can* be an extension, it *must* be. |
| **Contract-Driven** | Every extension point defined by a Protocol. Structural, not nominative. |

## 6.2 Ranked Principles

When two principles conflict, the higher-ranked principle wins:

1. **Mechanism over Policy** — Never put library-specific knowledge in core.
2. **Extension First** — If it can be an extension, it must be.
3. **Event Driven** — All communication through events.
4. **Stable Core, Unstable Edge** — Innovation at edges, stability at center.
5. **Local First** — Everything works offline.
6. **Replaceable Components** — Every subsystem is swappable.
7. **Open Source First** — Design for contributors, not just users.

---

# 7. What Belongs Outside LibScope

This section explicitly defines what is **not part of LibScope core or SDK** — and never should be.

| Concern | Where It Belongs | Why |
|---|---|---|
| Documentation generator | Extension | Policy, not mechanism |
| VS Code integration | Extension (separate repo) | IDE-specific logic |
| GitHub Action | Extension (separate repo) | CI-specific logic |
| AI assistant | Extension | One insight provider among many |
| Web dashboard | Extension (separate repo) | UI, not framework |
| Extension marketplace | **Separate service** | Web infrastructure, not a Python library |
| Cloud sync / team features | Extension | Network, accounts, auth — not local-first |
| Library-specific analysis | Extension | Core Knows Nothing |
| Specific output formats (HTML, SARIF) | Extension | Policy, not mechanism |
| Linting / formatting rules | Extension | Policy, not mechanism |
| Security scanning databases | Extension | External data source |

### The Litmus Test

> If you can describe the feature without referencing LibScope internals — only using extension points (events, capabilities, protocols) — it belongs outside core.

---

# Part II — System Design

---

# 8. System Architecture

## 8.1 Layered Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                       LAYER 4: INTERFACE                            │
│                                                                     │
│   CLI  ·  Output Providers  ·  Integrations  ·  VS Code  ·  CI/CD  │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                       LAYER 3: INTELLIGENCE                         │
│                                                                     │
│   Analyzers · Insight Providers · Rule Engine · AI Providers        │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                       LAYER 2: OBSERVATION                          │
│                                                                     │
│   Artifact Observer · Import Observer · Runtime Observer             │
│   Memory Observer · CPU Observer · Custom Observers                  │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                       LAYER 1: CORE                                 │
│                                                                     │
│   Event Bus · Extension Manager · Registries · Configuration        │
│   Lifecycle Manager · Service Container · Extension Loader          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Name | Responsibility | Stability |
|---|---|---|---|
| **1** | **Core** | Foundational mechanisms: event routing, extension loading, configuration, lifecycle management. Knows nothing about specific technologies. | **Extremely stable.** Changes require RFC. |
| **2** | **Observation** | Observes environment and runtime. Emits raw events. Observers are extensions. | **Stable interfaces, evolving implementations.** |
| **3** | **Intelligence** | Consumes raw events, produces insights. Analyzers, rule engines, AI providers. All extensions. | **Rapidly evolving.** Most community innovation. |
| **4** | **Interface** | Presents results. CLI, output providers, IDE integrations. All extensions. | **Moderately evolving.** |

### Why Four Layers?

> **Trade-off:** Three layers (Core / Logic / Interface) vs. Four.
>
> **Decision:** Four. Observation and Intelligence have fundamentally different concerns. Observers are I/O-bound, side-effect-producing. Analyzers are CPU-bound, pure-function transformers. Collapsing them violates Single Responsibility at the architectural level.

## 8.2 Communication Model

```mermaid
graph LR
    subgraph Core ["Layer 1: Core"]
        EB["Event Bus"]
    end

    subgraph Observation ["Layer 2: Observation"]
        O1["Artifact Observer"]
        O2["Import Observer"]
        O3["Runtime Observer"]
    end

    subgraph Intelligence ["Layer 3: Intelligence"]
        A1["Dependency Analyzer"]
        A2["Performance Analyzer"]
        A3["AI Insight Provider"]
    end

    subgraph Interface ["Layer 4: Interface"]
        R1["Console Output"]
        R2["JSON Output"]
        R3["HTML Output"]
    end

    O1 -->|"artifact.discovered"| EB
    O2 -->|"import.detected"| EB
    O3 -->|"runtime.call.completed"| EB

    EB -->|"artifact.*"| A1
    EB -->|"runtime.*"| A2
    EB -->|"*"| A3

    A1 -->|"insight.warning.emitted"| EB
    A2 -->|"insight.suggestion.emitted"| EB
    A3 -->|"insight.ai.emitted"| EB

    EB -->|"insight.*"| R1
    EB -->|"insight.*"| R2
    EB -->|"insight.*"| R3
```

### Communication Rules

1. **Observers → Event Bus:** Pure producers. Emit raw observation events.
2. **Event Bus → Analyzers:** Subscribe to event types. Consume raw events, emit insights.
3. **Event Bus → Output Providers:** Subscribe to insights, produce output.
4. **No cross-layer direct calls.** Invariant I5.
5. **Core services injectable** via Service Container.

## 8.3 Dependency Direction

```
Interface  ──depends-on──►  Core
Intelligence  ──depends-on──►  Core
Observation  ──depends-on──►  Core
```

No upward dependencies. No lateral dependencies. Enforced by import linting (CI).

## 8.4 Component Diagram

```mermaid
graph TB
    subgraph Core ["Core (Layer 1)"]
        EB[Event Bus]
        EM[Extension Manager]
        PR[Extension Registry]
        CR[Capability Registry]
        SR[Service Registry]
        CFG[Configuration]
        LM[Lifecycle Manager]
        SC[Service Container]
        EL[Extension Loader]
        ESR[Event Schema Registry]
    end

    subgraph SDK ["Extension SDK"]
        BP[Base Extension]
        BO[Base Observer]
        BA[Base Analyzer]
        BOP[Base Output Provider]
        DEC[Decorators]
        TST[Test Utilities]
        EVB[Event Builders]
    end

    SDK -->|uses| Core
    EM -->|uses| EL
    EM -->|populates| PR
    SC -->|wraps| SR
    LM -->|queries| CR
    LM -->|drives| EB
```

## 8.5 Extension Points

| Extension Point | Contract | Layer | Purpose |
|---|---|---|---|
| `Observer` | `ObserverProtocol` | 2 | Observe and emit raw events |
| `Analyzer` | `AnalyzerProtocol` | 3 | Consume events, produce insights |
| `InsightProvider` | `InsightProviderProtocol` | 3 | High-level insights (AI, rules) |
| `RuleProvider` | `RuleProviderProtocol` | 3 | Configurable analysis rules |
| `OutputProvider` | `OutputProviderProtocol` | 4 | Format and output results |
| `Exporter` | `ExporterProtocol` | 4 | Export to external systems |
| `Visualizer` | `VisualizerProtocol` | 4 | Visual representations |
| `StorageProvider` | `StorageProtocol` | 1 | Persist events and insights |
| `ConfigProvider` | `ConfigProviderProtocol` | 1 | Custom configuration sources |
| `CLICommand` | `CLICommandProtocol` | 4 | Extend CLI |
| `EventFilter` | `EventFilterProtocol` | 1 | Filter/transform events |
| `LifecycleHook` | `LifecycleHookProtocol` | 1 | React to lifecycle transitions |

### Why Protocols over ABCs?

> Protocols enable structural subtyping — extensions implement the contract without importing from LibScope. SDK provides optional ABC base classes for guided implementation.

---

# 9. Core Components

## 9.1 Event Bus

**Responsibility:** Route events from producers to consumers.

Synchronous, in-process, publish-subscribe broker with topic-based routing, wildcards, priority-ordered dispatch, pre-dispatch filtering, and opt-in tracing.

```
EventBus:
    subscribe(event_type, handler, priority=100) → Subscription
    unsubscribe(subscription) → None
    emit(event) → None
    emit_and_collect(event) → list[Event]
```

| Decision | Choice | Rationale |
|---|---|---|
| Sync vs Async | **Synchronous** | Batch primary use case. Async adapter can be extension. |
| In-process vs IPC | **In-process** | Single process. IPC is future extension. |
| Broker vs Mediator | **Broker** | Routes, no business logic. |
| Typed vs Untyped | **Typed (dataclass)** | Type safety, IDE support. |

**Why not `blinker`, `pypubsub`?** ~200 lines, zero deps. Owning critical infrastructure = full control. Cost of ownership low; cost of coupling high.

## 9.2 Extension Manager

**Responsibility:** Discover, load, validate, and manage extension lifecycle.

Discovery mechanisms (precedence order):

| Mechanism | Use Case | How |
|---|---|---|
| **Entry Points** | Installed extensions | `importlib.metadata.entry_points()` group `libscope.extensions` |
| **Configuration** | Project-specific | `[extensions]` in `libscope.toml` |
| **File System** | Development / local | Scans `extensions/` directory |
| **Explicit** | Programmatic / tests | `extension_manager.register(MyExt)` |

## 9.3 Registries

Three specialized registries with distinct responsibilities:

### 9.3.1 Extension Registry

Tracks all discovered and loaded extensions.

```
ExtensionRegistry:
    register(extension_manifest) → None
    get(name) → ExtensionInfo | None
    get_all() → dict[str, ExtensionInfo]
    get_by_category(category) → list[ExtensionInfo]
    is_loaded(name) → bool
```

### 9.3.2 Capability Registry

Tracks all capabilities provided by all extensions.

```
CapabilityRegistry:
    register(capability_type, name, instance, extension_name) → None
    get(capability_type, name) → instance | None
    get_all(capability_type) → dict[str, instance]
    get_by_extension(extension_name) → list[CapabilityInfo]
    has(capability_type, name) → bool
```

### 9.3.3 Service Registry

Tracks core services for dependency injection.

```
ServiceRegistry:
    register(name, instance, service_type) → None
    get(name) → instance
    get_typed(name, expected_type) → instance
    has(name) → bool
```

### Why Three?

Different lifecycles and query patterns. Extension Registry populated during discovery. Capability Registry during activation. Service Registry during INIT. Collapsing them creates a God Object.

## 9.4 Configuration

Five-layer precedence (highest wins):

```
CLI args > Env vars > Project config > User config > Defaults
```

Format: TOML. See [§25](#25-configuration-system) and [§26](#26-configuration-philosophy).

## 9.5 Lifecycle Manager

Orchestrates lifecycle phases. See [§24](#24-lifecycle-state-machine).

## 9.6 Extension Loader

Low-level utility: load modules from file paths, entry points, dotted imports. Handles import errors. Validates protocols. Pure utility, no state, testable independently.

## 9.7 Service Container

Wraps Service Registry with convenient API for extensions:

```
ServiceContainer:
    get_service(name) → instance
    get_service_typed(name, expected_type) → instance
    get_event_bus() → EventBus
    get_config() → Config
    get_capability_registry() → CapabilityRegistry
```

---

# 10. Core vs SDK Boundaries

## 10.1 What Belongs in Core (`libscope/core/`)

| Belongs in Core | Example |
|---|---|
| Mechanisms that ALL extensions depend on | Event Bus, Registries, Lifecycle Manager |
| Protocols that define extension contracts | `ObserverProtocol`, `AnalyzerProtocol` |
| Type definitions shared across all layers | `Event`, `InsightEvent`, `PluginManifest` |
| Configuration loading and merging | TOML parsing, precedence resolution |
| Extension discovery and loading | Entry point scanning, module importing |
| Error types and classification | `LibScopeError`, `ExtensionError` |

## 10.2 What Belongs in SDK (`libscope/sdk/`)

| Belongs in SDK | Example |
|---|---|
| Base classes that implement boilerplate | `BaseExtension`, `BaseObserver`, `BaseAnalyzer` |
| Decorators for declarative patterns | `@handles("artifact.discovered")` |
| Event builder utilities | `EventBuilder.artifact_discovered(...)` |
| Test utilities and mocks | `MockEventBus`, `MockConfig`, `ExtensionTestHarness` |
| Schema declaration helpers | `declare_event_schema(...)` |
| Extension template scaffolding | Cookiecutter template, CLI `libscope new extension` |
| Documentation templates | README templates for extensions |

## 10.3 What is Forbidden in Core

| Forbidden | Rationale |
|---|---|
| Convenience methods for specific use cases | That's SDK territory. Core provides mechanisms. |
| Pretty printing, formatting, color | Interface layer concern. |
| Default observers, analyzers, output providers | Extension (`libscope-stdlib`). Core Knows Nothing. |
| HTTP clients, database connectors | External I/O is an extension capability. |
| Rich error messages with suggestions | SDK can wrap core errors with helpful messages. |
| Decorator-based APIs | Decorators are syntactic sugar — SDK territory. |

## 10.4 What is Allowed Only in SDK

| SDK-Only | Rationale |
|---|---|
| Importing from core internals (non-public APIs) | SDK is the only authorized consumer of core internals beyond public protocols. |
| Providing opinionated defaults | Core is unopinionated. SDK provides "blessed" patterns. |
| Backward-compatibility shims | When core evolves, SDK can provide shims for old patterns. |

## 10.5 The Boundary Rule

> If a contributor asks "should this go in core or SDK?", apply this test:
>
> **Could LibScope function without this code?**
> - **No** → Core.
> - **Yes, but extensions would be harder to write** → SDK.
> - **Yes, and it's specific to a library or use case** → Extension.

---

# 11. Capability Architecture

## 11.1 The Capability Model

```
Extension → Capabilities → Implementations
```

A single extension can expose **multiple capabilities** of different types. A Pandas extension might provide an observer, an analyzer, *and* an output provider — all registered as separate capabilities of the same extension.

## 11.2 Capability Types

| Capability | Protocol | Layer | Purpose |
|---|---|---|---|
| **Observer** | `ObserverProtocol` | 2 | Observe environment/runtime, emit raw events |
| **Analyzer** | `AnalyzerProtocol` | 3 | Consume events, produce insights |
| **OutputProvider** | `OutputProviderProtocol` | 4 | Format and present results |
| **RuleProvider** | `RuleProviderProtocol` | 3 | Configurable analysis rules |
| **AIProvider** | `AIProviderProtocol` | 3 | AI-powered insights |
| **StorageProvider** | `StorageProviderProtocol` | 1 | Persist events and insights |
| **ConfigProvider** | `ConfigProviderProtocol` | 1 | Custom configuration sources |
| **CLICommand** | `CLICommandProtocol` | 4 | Extend CLI |
| **Exporter** | `ExporterProtocol` | 4 | Export to external systems |
| **Visualizer** | `VisualizerProtocol` | 4 | Visual representations |

## 11.3 Capability Registration

```python
# Conceptual
class PandasExtension:
    def on_load(self, services):
        registry = services.get_capability_registry()
        registry.register("observer", "pandas-usage", self.pandas_observer)
        registry.register("analyzer", "pandas-efficiency", self.pandas_analyzer)
        registry.register("output_provider", "pandas-report", self.pandas_output)
```

## 11.4 Capability Registration Flow

```mermaid
sequenceDiagram
    participant EM as Extension Manager
    participant EXT as Extension
    participant CR as Capability Registry
    participant EB as Event Bus

    EM->>EXT: on_load(services)
    EXT->>CR: register("observer", "pandas", observer_impl)
    EXT->>CR: register("analyzer", "pandas", analyzer_impl)
    EXT->>EB: subscribe("artifact.discovered", handler)
    CR-->>EM: registration confirmed
    EM->>EB: emit(extension.capabilities.registered)
```

## 11.5 Why Capabilities over Monolithic Extension Types?

> Real-world extensions rarely fit one category. A Pandas extension needs to observe DataFrames (observer), analyze usage (analyzer), and produce a summary (output provider). Forcing three separate extensions for one library is artificial. Capabilities solve this through composition.

---

# 12. Execution Contexts

## 12.1 Why Contexts?

Passing dozens of individual parameters to every observer, analyzer, and output provider is fragile and hard to evolve. Instead, LibScope provides **typed context objects** that bundle the services and parameters each lifecycle phase needs.

## 12.2 Context Types

| Context | Available During | Contains |
|---|---|---|
| **ExtensionContext** | `on_load()` (all extensions) | Service Container, Config, Extension manifest |
| **ObservationContext** | OBSERVE phase (observers) | Event Bus, Config, target path, scope, filters, timeout |
| **AnalysisContext** | ANALYZE phase (analyzers) | Event Bus, Config, collected event summary, correlation ID |
| **OutputContext** | OUTPUT phase (output providers) | Event Bus, Config, insights summary, output path, format options |

## 12.3 Context Design Rules

1. **Contexts are read-only.** They provide access; they don't accept mutations.
2. **Contexts are phase-scoped.** An `ObservationContext` is invalid outside the OBSERVE phase.
3. **Contexts are created by the Lifecycle Manager**, not by extensions.
4. **Contexts bundle services + parameters.** Extensions don't need to know how to obtain individual services.

```python
# Conceptual — Observer receives a context, not individual params
class MyObserver:
    def observe(self, context: ObservationContext) -> None:
        for artifact in context.discover_artifacts():
            context.emit(ArtifactDiscoveredEvent(...))
```

## 12.4 Why Not Just Pass the Service Container?

> The Service Container exposes all services. Contexts expose only what's relevant to the current phase. An observer doesn't need access to output configuration. An output provider doesn't need the observation scope. Contexts enforce the principle of least privilege at the API level.

---

# Part III — Event System

---

# 13. Event System

## 13.1 Event Model

Every event is a **frozen dataclass** with a common envelope and type-specific payload.

### Base Event Envelope

| Field | Type | Description |
|---|---|---|
| `event_id` | `str (UUID)` | Globally unique identifier |
| `event_type` | `str` | Hierarchical type (e.g., `"artifact.discovered"`) |
| `timestamp` | `float` | Unix timestamp |
| `source` | `str` | Component that emitted this event |
| `version` | `int` | Schema version (starts at 1) |
| `metadata` | `dict[str, Any]` | Extensible key-value metadata |
| `correlation_id` | `str | None` | Optional correlation ID |

### Why Frozen Dataclasses?

Immutability is a correctness guarantee (Invariant I1). No handler can modify an event that another handler will also receive.

### Why Not Pydantic?

Adds runtime dependency to core (violates Constraint C2) and has initialization overhead for high-frequency events.

## 13.2 Event Categories

Fifteen **reserved** categories. Extensions use these namespaces:

| Category | Namespace | Purpose |
|---|---|---|
| **Artifact** | `artifact.*` | Artifact discovery and metadata |
| **Import** | `import.*` | Import detection and resolution |
| **Runtime** | `runtime.*` | Runtime behavior observation |
| **Insight** | `insight.*` | Analysis results and suggestions |
| **Metric** | `metric.*` | Quantitative measurements |
| **Diagnostic** | `diagnostic.*` | Framework and extension diagnostics |
| **Security** | `security.*` | Security-related findings |
| **Audit** | `audit.*` | Audit trail events |
| **Telemetry** | `telemetry.*` | Self-observability metrics |
| **Lifecycle** | `lifecycle.*` | Framework lifecycle transitions |
| **Extension** | `extension.*` | Extension state changes |
| **Capability** | `capability.*` | Capability registration events |
| **Rule** | `rule.*` | Rule engine events |
| **AI** | `ai.*` | AI provider events |
| **Custom** | `custom.*` | User-defined / community events |

## 13.3 Event Schema Registry

```
EventSchemaRegistry:
    register(event_type, schema) → None
    get_schema(event_type) → EventSchema | None
    get_all_schemas() → dict[str, EventSchema]
    validate(event) → ValidationResult
```

**EventSchema fields:** `event_type`, `version`, `producer`, `consumers`, `fields`, `examples`, `deprecated`, `deprecated_by`.

Core registers base schemas during BOOTSTRAP. Extensions register custom schemas during LOAD.

## 13.4 Event Lifecycle

```mermaid
sequenceDiagram
    participant O as Observer
    participant EB as Event Bus
    participant F as Event Filter
    participant H1 as Handler (Priority 50)
    participant H2 as Handler (Priority 100)

    O->>EB: emit(ArtifactEvent)
    EB->>F: filter(event)
    F-->>EB: allow / deny / modify
    alt Event allowed
        EB->>H1: handle(event)
        H1-->>EB: (may queue new events)
        EB->>H2: handle(event)
        H2-->>EB: (may queue new events)
    end
    Note over EB: Process queued events iteratively
```

1. **Emission** — Component calls `event_bus.emit(event)`.
2. **Filtering** — Pre-dispatch filters may allow, suppress, or transform (returning new immutable instance).
3. **Dispatch** — To subscribers in priority order (Invariant I6).
4. **Handling** — Each handler receives event. May emit new events (queued, not recursive).
5. **Queue processing** — Queued events processed iteratively (prevents stack overflow).

## 13.5 Event Priorities

| Range | Intended Use |
|---|---|
| 0–49 | Core infrastructure (tracing, security filters) |
| 50–99 | High-priority extensions |
| 100 | Default |
| 101–199 | Normal extensions |
| 200+ | Low-priority (loggers, telemetry) |

## 13.6 Event Tracing

When enabled (`libscope.debug.trace_events = true`):

```
[TRACE] EMIT artifact.discovered source=observer.artifact id=abc-123
[TRACE] DISPATCH artifact.discovered → handler=dep_analyzer priority=100
[TRACE] DISPATCH artifact.discovered → handler=sec_scanner priority=150
```

## 13.7 Event Flow Diagram

```mermaid
graph TD
    subgraph OBSERVE ["OBSERVE Phase"]
        AO[Artifact Observer] -->|"artifact.discovered"| EB1[Event Bus]
        IO[Import Observer] -->|"import.detected"| EB1
        RO[Runtime Observer] -->|"runtime.call.completed"| EB1
    end

    subgraph ANALYZE ["ANALYZE Phase"]
        EB1 -->|"artifact.*"| DA[Dependency Analyzer]
        EB1 -->|"runtime.*"| PA[Performance Analyzer]
        DA -->|"insight.warning.emitted"| EB2[Event Bus]
        PA -->|"insight.suggestion.emitted"| EB2
    end

    subgraph OUTPUT ["OUTPUT Phase"]
        EB2 -->|"insight.*"| CO[Console Output]
        EB2 -->|"insight.*"| JO[JSON Output]
    end
```

---

# 14. Event Naming Convention

## 14.1 Grammar

All event names follow a strict grammar:

```
{category}.{noun}.{past_participle}
```

| Component | Rule | Examples |
|---|---|---|
| `category` | Reserved namespace (§13.2) | `artifact`, `import`, `runtime`, `insight` |
| `noun` | The subject of the event | `artifact`, `call`, `module`, `warning` |
| `past_participle` | What happened (past tense) | `discovered`, `detected`, `completed`, `emitted` |

## 14.2 Examples

| ✅ Correct | ❌ Incorrect | Why |
|---|---|---|
| `artifact.dependency.discovered` | `package_found` | No category, no grammar |
| `import.module.detected` | `import.detect` | Not past tense |
| `runtime.call.completed` | `runtime.function_call` | Missing verb |
| `insight.warning.emitted` | `warn` | No category, no noun |
| `lifecycle.phase.started` | `lifecycle.start` | Missing noun |
| `telemetry.metric.recorded` | `metric` | Too vague |
| `extension.capability.registered` | `plugin.loaded` | Use "extension," not "plugin" |

## 14.3 Compound Nouns

When a single noun is insufficient, use dot-separated compound:

```
artifact.dependency.discovered     ✅
runtime.function.call.completed    ✅
security.vulnerability.detected    ✅
```

## 14.4 Why Strict Grammar?

> Consistent naming enables: (1) predictable wildcard subscriptions (`artifact.*`), (2) tooling that auto-generates documentation from event names, (3) grep-ability across the codebase, (4) reduced cognitive load for contributors encountering new events. Every `*.discovered` event means "something was found." Every `*.completed` event means "an action finished."

---

# 15. Event Payload Guidelines

## 15.1 Size Limits

| Rule | Limit | Rationale |
|---|---|---|
| Maximum serialized payload | **1 MB** | Prevents memory exhaustion from event accumulation |
| Maximum metadata keys | **50** | Prevents metadata abuse |
| Maximum metadata value size | **10 KB per value** | Metadata is supplementary, not primary data |

## 15.2 Prohibited Content

| ❌ Prohibited | Why | ✅ Alternative |
|---|---|---|
| Raw DataFrames | Huge, non-serializable, mutable | Include shape, dtypes, sample rows as dict |
| Binary blobs (images, files) | Memory, serialization | Include file path or hash |
| Live objects (connections, sockets) | Non-serializable, lifecycle hazard | Include identifier or URI |
| Credentials, tokens, secrets | Security | Include redacted reference |
| Entire file contents | Memory | Include path and relevant line range |
| Tracebacks as strings > 5KB | Memory, noise | Include top 3 frames + exception type |

## 15.3 Metadata Conventions

- **Namespace keys** by extension: `"pandas.dataframe_shape"`, `"security.cve_id"`
- **Core keys** use `"libscope."` prefix
- **Metadata is supplementary.** Primary data goes in typed event fields.
- **Values must be JSON-serializable.** No custom objects in metadata.

## 15.4 Why Payload Guidelines?

> Without guidelines, extension authors will stuff entire DataFrames, raw HTTP responses, and stack traces into events. The Event Bus accumulates events in memory during a run. Large payloads cause OOM errors. These guidelines prevent the tragedy of the commons.

---

# 16. Event Versioning Policy

## 16.1 Version Increment Rules

| Change Type | Version Action | Example |
|---|---|---|
| New optional field | **No increment** | Adding `context: str | None` |
| New required field | **Increment** | Adding `scope: str` |
| Field type change | **Increment** | `count: int` → `count: float` |
| Field removal | **Increment** | Removing `old_field` |
| Semantic change | **Increment** | `duration` ms → seconds |

## 16.2 Backward Compatibility Contract

1. Additive changes are backward compatible.
2. Breaking changes increment schema version.
3. Old versions supported for ≥ 2 minor releases.
4. SDK provides version-aware handlers:

```python
# Conceptual
@handles("artifact.dependency.discovered", min_version=1, max_version=2)
def handle_artifact(event): ...
```

## 16.3 Event Deprecation Process

1. **Announce:** New event type introduced. Old marked `deprecated=True` in schema registry.
2. **Emit both:** Framework emits old and new for 2 minor releases.
3. **Remove:** Old event removed in next major release.
4. **Migration guide:** Docs explain handler migration.

---

# Part IV — Extension Architecture

---

# 17. Extension Architecture

## 17.1 Extension Manifest

Every extension includes a **manifest** — structured metadata (VS Code `package.json` inspired):

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | `str` | ✅ | Unique identifier (e.g., `"libscope-pandas"`) |
| `version` | `str` | ✅ | Semantic version |
| `description` | `str` | ✅ | Human-readable description |
| `author` | `str` | ✅ | Author name or organization |
| `license` | `str` | ✅ | SPDX license identifier |
| `website` | `str` | ❌ | Homepage URL |
| `repository` | `str` | ❌ | Source code URL |
| `tags` | `list[str]` | ❌ | Searchable tags |
| `category` | `str` | ✅ | Extension category (§17.3) |
| `capabilities` | `list[str]` | ✅ | Capability types provided |
| `dependencies` | `list[str]` | ❌ | Other extensions depended on |
| `requires_libscope` | `str` | ✅ | Compatible LibScope version range |
| `requires_python` | `str` | ❌ | Compatible Python version range |
| `permissions` | `list[str]` | ❌ | Declared permissions (future) |
| `min_sdk_version` | `str` | ❌ | Minimum SDK version |
| `feature_flags` | `list[str]` | ❌ | Required feature flags |

## 17.2 Extension Contract

```
ExtensionProtocol:
    manifest: ExtensionManifest

    def on_load(context: ExtensionContext) → None
    def on_activate() → None
    def on_deactivate() → None
    def on_teardown() → None
```

## 17.3 Extension Categories

| Category | Description | Trust Level |
|---|---|---|
| **Core** | Ships with LibScope. Essential mechanisms. | Full trust |
| **Official** | Maintained by LibScope team. Separately distributed. | Full trust |
| **Community** | Built by community. Published on PyPI. | User trust |
| **Experimental** | Unstable / in-development. May break. | User trust |
| **Enterprise** | Organization-specific. | Org trust |

## 17.4 Extension Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Discovered
    Discovered --> Loaded: on_load()
    Loaded --> Validated: validate_manifest()
    Validated --> Initialized: initialize()
    Initialized --> Registered: register_capabilities()
    Registered --> Active: on_activate()
    Active --> Running: lifecycle_phase()
    Running --> Active: phase_complete
    Active --> Inactive: on_deactivate()
    Inactive --> Active: on_activate()
    Active --> Unloading: on_teardown()
    Inactive --> Unloading: on_teardown()
    Unloading --> [*]
```

## 17.5 Extension Loading Flow

```mermaid
sequenceDiagram
    participant EM as Extension Manager
    participant EL as Extension Loader
    participant PR as Extension Registry
    participant EXT as Extension
    participant CR as Capability Registry
    participant EB as Event Bus

    EM->>EL: discover(entry_points)
    EL-->>EM: ExtensionMetadata[]
    EM->>EM: topological_sort(dependencies)
    loop For each extension
        EM->>EL: load_module(entry_point)
        EL-->>EM: ExtensionClass
        EM->>EXT: instantiate()
        EM->>EXT: validate_manifest()
        EM->>PR: register(manifest)
        EM->>EXT: on_load(context)
        EXT->>CR: register_capabilities()
        EM->>EB: emit(extension.loaded)
    end
```

## 17.6 Extension Isolation

No isolation in v1. All extensions run in-process. Future: sandboxed mode for untrusted marketplace extensions.

## 17.7 Extension Packaging

Standard Python packages: `libscope-{name}` on PyPI, `libscope_{name}` as Python package.

```
libscope-pandas/
├── pyproject.toml
├── README.md
├── src/
│   └── libscope_pandas/
│       ├── __init__.py       # Extension class with manifest
│       ├── observer.py       # Observer capability
│       ├── analyzer.py       # Analyzer capability
│       └── output.py         # Output provider capability
└── tests/
```

## 17.8 Extension SDK

The Extension SDK (`libscope/sdk/`) provides:

- **Base classes** (boilerplate), **Test utilities** (mocks), **Event builders**, **Decorators** (`@handles`), **Schema utilities**, **Extension template** (cookiecutter), **Documentation templates**

SDK is convenience. Extensions can implement protocols directly with stdlib alone.

---

# 18. Extension Dependency Rules

## 18.1 Allowed Dependencies

```
✅ ALLOWED                          ❌ FORBIDDEN

Extension A                         Extension A
    │                                   │
    ▼                                   ▼
   Core                             Extension B (undeclared)

Extension A                         Extension A
    │                                   │
    ▼                                   ▼
Extension B (declared in manifest)  Core internals (non-public APIs)
```

## 18.2 Dependency Types

| Type | Declaration | Behavior |
|---|---|---|
| **Hard dependency** | `dependencies: ["libscope-dataframe-core"]` | Extension will not load if dependency is missing. |
| **Optional dependency** | `optional_dependencies: ["libscope-ai"]` | Extension loads without it; features degrade gracefully. |
| **Cyclic dependency** | — | **Always forbidden.** Detected by topological sort; both extensions rejected with clear error. |

## 18.3 Inter-Extension Communication

Extensions communicate **exclusively through events** (Invariant I2). If Extension A needs Extension B's analysis, Extension A subscribes to Extension B's events.

### Why No Direct API?

> Direct APIs create tight coupling. If Extension B changes its API, Extension A breaks. Events are contract-based (event schema), not implementation-based. Schemas evolve more slowly than APIs.

## 18.4 Dependency Resolution

```mermaid
graph TD
    A["Discover all extensions"] --> B["Build dependency graph"]
    B --> C{"Cycles detected?"}
    C -->|Yes| D["Reject cyclic extensions with error"]
    C -->|No| E["Topological sort"]
    E --> F["Load in dependency order"]
    F --> G{"Missing dependency?"}
    G -->|Hard| H["Reject dependent extension"]
    G -->|Optional| I["Load with degraded features"]
    G -->|No| J["Load normally"]
```

---

# 19. Extension Resource Management

## 19.1 Resource Ownership Rules

| Resource | Owner | Lifecycle |
|---|---|---|
| File handles opened by extension | **Extension** | Must close in `on_teardown()` |
| Temporary files created by extension | **Extension** | Must delete in `on_teardown()` |
| Sockets, connections | **Extension** | Must close in `on_teardown()` |
| Subprocesses | **Extension** | Must terminate in `on_teardown()` |
| Memory (caches, buffers) | **Extension** | Must release in `on_teardown()` |
| Events emitted | **Framework** | Framework owns event lifecycle after emission |
| Registered capabilities | **Framework** | Framework deregisters during unload |
| Event subscriptions | **Framework** | Framework unsubscribes during unload |

## 19.2 Cleanup Contract

```
Extension Lifecycle:
    on_load()      → Acquire resources
    on_activate()  → Start using resources
    on_deactivate() → Stop using resources (but keep handles)
    on_teardown()  → Release ALL resources. This is the last call.
```

### Rules

1. **`on_teardown()` is always called**, even after errors. Extensions must implement it.
2. **`on_teardown()` must not throw.** Exceptions are logged and swallowed.
3. **Extensions must be re-entrant.** `on_activate()` / `on_deactivate()` can be called multiple times.
4. **The framework cleans up what it owns.** Event subscriptions, capability registrations, and registry entries are removed automatically during unload.

## 19.3 Temporary File Convention

Extensions that need temporary files must use the framework-provided temp directory:

```python
# Conceptual
temp_dir = context.get_temp_dir()  # Returns extension-scoped temp directory
# Framework deletes this directory after on_teardown()
```

---

# 20. Long-Running Extensions

## 20.1 The Problem

Future extensions will involve long-running operations: AI inference, network calls, cloud sync, live monitoring. These need contracts that short-lived extensions don't.

## 20.2 Long-Running Extension Contract

| Mechanism | Purpose | How |
|---|---|---|
| **Cancellation** | User or framework requests stop | Extension receives `CancellationToken` via context. Must check `token.is_cancelled` periodically. |
| **Timeout** | Prevent runaway extensions | Configurable per-extension timeout. Framework sends cancellation after timeout. |
| **Heartbeat** | Detect stuck extensions | Extension calls `context.heartbeat()` periodically. Framework kills extensions that miss heartbeats. |
| **Graceful shutdown** | Clean shutdown on SIGTERM | `on_deactivate()` is called before `on_teardown()`. Extension has a grace period to finish. |

## 20.3 Design

```python
# Conceptual — long-running observer
class MonitorObserver:
    def observe(self, context: ObservationContext) -> None:
        while not context.cancellation_token.is_cancelled:
            context.heartbeat()
            data = self.collect_metrics()
            context.emit(MetricEvent(...))
            context.wait(interval=5.0)  # Cancellation-aware wait
```

## 20.4 Why Reserve Space Now?

> These mechanisms require specific context fields (`CancellationToken`, `heartbeat()`). Designing contexts without these fields means retrofitting them later — which either breaks the context API or requires a v2 context. Reserving space in the architecture (not implementation) is cheap insurance.

---

# 21. Observer Architecture

## 21.1 Purpose

**Layer 2 capabilities.** Observe environment and runtime. Emit raw events.

**Rule:** Observers observe. They never analyze. They never suggest. They only report what they see.

## 21.2 Observer Protocol

```
ObserverProtocol:
    name: str
    description: str

    def observe(context: ObservationContext) → None
```

## 21.3 Observer Categories

| Category | Observes | Example Events |
|---|---|---|
| **Artifact** | Installed artifacts, versions | `artifact.dependency.discovered` |
| **Import** | Import statements, runtime imports | `import.module.detected` |
| **Runtime** | Function calls, attribute access | `runtime.call.completed` |
| **Resource** | Memory, CPU, I/O | `metric.memory.recorded` |
| **Environment** | Runtime version, OS, venv | `diagnostic.environment.detected` |
| **Filesystem** | File changes, dependency files | `diagnostic.filesystem.changed` |
| **Network** | HTTP calls by dependencies | `runtime.network.completed` |

All extensions. Core ships **zero observers** (in `libscope-stdlib`).

---

# 22. Analyzer Architecture

## 22.1 Purpose

**Layer 3 capabilities.** Consume raw events, produce insights.

**Rule:** Analyzers transform data into knowledge. No observation. No formatting.

## 22.2 Analyzer Protocol

```
AnalyzerProtocol:
    name: str
    description: str
    consumes: list[str]
    produces: list[str]

    def on_event(event: Event) → None
    def finalize(context: AnalysisContext) → list[InsightEvent]
```

Two-phase: streaming (`on_event`) + finalization (`finalize`). Some analyses require all events before concluding.

## 22.3 InsightEvent

```
InsightEvent:
    event_type: "insight.{severity}.emitted"
    severity: "info" | "warning" | "error" | "critical"
    code: str           # Machine-readable (e.g., "UNUSED_ARTIFACT")
    title: str
    message: str
    suggestion: str | None
    evidence: dict
```

---

# 23. Output Provider Architecture

## 23.1 Purpose

**Layer 4 capabilities.** Consume insights, produce output.

**Rule:** Output providers format. They don't analyze.

## 23.2 Output Provider Protocol

```
OutputProviderProtocol:
    name: str
    description: str
    output_format: str

    def on_insight(insight: InsightEvent) → None
    def generate(context: OutputContext) → OutputResult
```

## 23.3 Output Types

**Standard (`libscope-stdlib`):** Console, JSON, Markdown.

**Community extensions:** HTML, SARIF, Dashboard, Webhook, Slack, VS Code, GitHub.

## 23.4 Multiple Providers

Multiple active simultaneously. Configuration:

```toml
[libscope.output]
enabled = ["console", "json"]

[libscope.output.json]
path = "libscope-report.json"
pretty = true
```

---

# Part V — Runtime

---

# 24. Lifecycle State Machine

## 24.1 Full State Machine

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> BOOTSTRAP
    BOOTSTRAP --> CONFIGURE
    CONFIGURE --> DISCOVER
    DISCOVER --> LOAD
    LOAD --> VALIDATE
    VALIDATE --> OBSERVE
    OBSERVE --> ANALYZE
    ANALYZE --> OUTPUT
    OUTPUT --> SHUTDOWN
    SHUTDOWN --> [*]

    INIT --> SHUTDOWN: Fatal error
    BOOTSTRAP --> SHUTDOWN: Fatal error
    CONFIGURE --> SHUTDOWN: Fatal error
    DISCOVER --> SHUTDOWN: Fatal error
    LOAD --> SHUTDOWN: Fatal error
    VALIDATE --> SHUTDOWN: Fatal error
    OBSERVE --> SHUTDOWN: Non-fatal captured
    ANALYZE --> SHUTDOWN: Non-fatal captured
    OUTPUT --> SHUTDOWN: Non-fatal captured
```

## 24.2 Phase Descriptions

| Phase | What Happens | Failure |
|---|---|---|
| **INIT** | Core services created. Minimal, cannot fail. | Fatal → abort |
| **BOOTSTRAP** | Self-observability initialized. Feature flags loaded. Base event schemas registered. | Fatal → abort |
| **CONFIGURE** | Configuration loaded and merged (5-layer precedence). | Fatal → abort |
| **DISCOVER** | Extensions discovered (entry points, config, filesystem). Manifests read. No imports. | Fatal → abort |
| **LOAD** | Modules imported, objects instantiated, `on_load()` called. Per-extension failure is recoverable. | Per-extension: recoverable |
| **VALIDATE** | Manifests validated. Capabilities verified. Dependency graph checked. | Per-extension: recoverable |
| **OBSERVE** | Observers run, emit raw events. | Per-observer: recoverable |
| **ANALYZE** | Analyzers process events, `finalize()` called. | Per-analyzer: recoverable |
| **OUTPUT** | Output providers generate output. | Per-provider: recoverable |
| **SHUTDOWN** | Extensions deactivated, torn down. Resources released. Final telemetry. | Best-effort. Errors logged. |

## 24.3 Phase Transition Rules

1. **Forward only.** No backward transitions (Invariant I7).
2. **Complete before proceed.** All work completes before next phase.
3. **Events mark boundaries.** `lifecycle.phase.started` / `lifecycle.phase.completed`.
4. **Shutdown always reachable.** Any phase can transition to SHUTDOWN.
5. **Extension hooks at boundaries.** `LifecycleHook` capability reacts to transitions.

---

# 25. Configuration System

## 25.1 Sources

```
CLI args > Env vars > Project config > User config > Defaults
```

- **Defaults:** Hardcoded in core.
- **User config:** `~/.config/libscope/config.toml` (XDG) or `%APPDATA%\libscope\config.toml`.
- **Project config:** `libscope.toml` (canonical) or `[tool.libscope]` in `pyproject.toml` (fallback).
- **Env vars:** `LIBSCOPE_` prefix. Nested: `LIBSCOPE_EXTENSION__PANDAS__TRACK_MEMORY`.
- **CLI args:** Highest precedence.

## 25.2 Extension Configuration

```toml
[libscope.extension.pandas]
track_memory = true
warn_on_copy = true
```

Extensions declare schemas; validated at load time.

---

# 26. Configuration Philosophy

| Question | Answer | Rationale |
|---|---|---|
| **Immutable during runtime?** | **Yes** (Invariant I8). Frozen after CONFIGURE. | Mutable config = race conditions, unpredictable behavior. |
| **Hot reload?** | **No (v1).** Future feature flag. | Significant complexity deferred. |
| **Extension override?** | **Yes.** Extensions declare defaults; project config overrides. | Users customize without forking extensions. |
| **Environment override?** | **Yes.** Env vars override file config. | Essential for CI/CD. |
| **Validation?** | **At load time** (CONFIGURE phase). | Fail fast. |

Configuration is **static settings**, not dynamic state. Event Bus handles runtime state.

---

# 27. Failure Philosophy & Recovery

## 27.1 Core Principle

> **A failure in one component should not prevent other components from doing their work.**

## 27.2 Error Classification

| Error Type | Severity | Example | Default Behavior |
|---|---|---|---|
| **Fatal** | Framework cannot continue | Event Bus init fails | Abort with clear error |
| **Recoverable** | Component failed, framework continues | Extension throws during analysis | Disable component, continue |
| **Extension Error** | An extension misbehaved | `on_event()` throws | Catch, log, disable if threshold exceeded |
| **Framework Error** | Core bug | Registry corruption | Abort with diagnostic + bug report link |
| **User Error** | Invalid config or usage | Bad TOML, unknown extension | Clear error + suggested fix |
| **Configuration Error** | Config validation failure | Wrong types | Clear error + schema reference |
| **Compatibility Error** | Version mismatch | Extension requires LibScope ≥2.0 | Skip extension with explanation |

## 27.3 Per-Component Failure Behavior

| Component | Failure | Action |
|---|---|---|
| Extension `on_load()` | Throws | Mark FAILED. Others continue. |
| Extension `on_event()` | Throws | Catch. Increment counter. Disable if > threshold. Emit `diagnostic.extension.error.occurred`. |
| Extension `finalize()` | Throws | Catch. Emit partial results. |
| Extension `on_teardown()` | Throws | Log and ignore. Shutdown must not block. |
| Observer | Throws/hangs | Catch/timeout. Skip. Others continue. |
| Analyzer | Throws | Catch. Disable. Others continue. |
| Output provider | Throws | Catch. Try others. Fallback to stderr. |
| Config | Parse error | Abort with line number. |
| Event handler | Throws | Catch. Continue dispatching to others. |

## 27.4 Recovery Strategies

| Strategy | When Used |
|---|---|
| **Retry** | Transient failures (file lock, temp I/O error) |
| **Ignore** | Non-critical extension failures |
| **Fallback** | Config provider fails → use defaults |
| **Safe Mode** | `libscope scan --safe-mode` disables all extensions |
| **Recovery Events** | All recoverable failures emit `diagnostic.*` events |

---

# Part VI — Quality & Trust

---

# 28. Security & Privacy Philosophy

## 28.1 Security

| Principle | Description |
|---|---|
| **No telemetry** | Zero analytics, crash reports, usage tracking. |
| **No tracking** | No cookies, fingerprinting, identification. |
| **No network** | Core makes zero network calls. |
| **No cloud** | Everything offline. Cloud is optional extension. |
| **Everything local** | All analysis on user's machine. |
| **Transparent** | Extension permissions visible to user. |

## 28.2 Privacy — A Permanent Commitment

> **Your code never leaves your computer.**

| Guarantee | Description |
|---|---|
| Local analysis | All analysis happens locally. |
| AI is optional | AI extensions not installed by default. |
| Cloud is optional | Dashboard, teams — optional extensions. |
| Offline by default | Works without network. |
| No data collection | Zero user/project/environment data collection. |

Baked into architecture (zero network deps in core). Not a feature flag.

---

# 29. Performance Philosophy

## 29.1 Performance Targets

| Metric | Target | Rationale |
|---|---|---|
| **Startup** | < 500ms | Developers won't wait. |
| **Extension loading** (per ext) | < 50ms | 20 extensions = 1s. Must stay bounded. |
| **Event dispatch** (per event) | < 10μs | High-frequency runtime events. |
| **Memory baseline** (core + stdlib) | < 50MB | CI, minimal containers. |
| **Full scan** (medium project, ~100 deps) | < 10s | Pre-commit hook, CI step. |

## 29.2 Performance Rules

1. **Measure, don't guess.** Benchmarks in CI.
2. **Budget per extension.** Load time measured and reported.
3. **Sampling for high-frequency events.** Configurable rates.
4. **Lazy loading.** Discovered eagerly, loaded lazily.
5. **No premature optimization.** Clarity over micro-optimization.

---

# 30. Extension Performance Budget

Every extension should target these budgets. These are **guidelines**, not enforcement (except marketplace-verified extensions):

| Metric | Budget | Consequence if Exceeded |
|---|---|---|
| **Load time** | < 50ms | Warning in self-observability output |
| **Memory** | < 20MB per extension | Warning in self-observability output |
| **Startup overhead** | < 100ms contribution to total startup | Warning in self-observability output |
| **Per-event handling** | < 1ms average | Warning + sampling recommendation |
| **Total CPU** | < 5% of total run time (for non-primary extensions) | Profiling recommendation |

### Why Budgets?

> Without guidance, extension authors have no baseline. "Is 200ms load time acceptable?" — the budget answers this. It also enables future marketplace quality scoring ([§38.2](#38-extension-ecosystem)).

---

# 31. Self-Observability

LibScope observes itself through the same event system.

## 31.1 Internal Metrics

| Metric | Event Type | Description |
|---|---|---|
| Extension load time | `telemetry.extension.load_time.recorded` | Per-extension (ms) |
| Event count | `telemetry.event.count.recorded` | Per event type |
| Dropped events | `telemetry.event.dropped.recorded` | Suppressed by filters |
| Dispatch time | `telemetry.dispatch.time.recorded` | Average (μs) |
| Memory | `telemetry.memory.usage.recorded` | Per phase boundary |
| CPU time | `telemetry.cpu.usage.recorded` | Per phase |
| Extension errors | `telemetry.extension.error.recorded` | Per extension |
| Queue size | `telemetry.queue.depth.recorded` | Max secondary event queue |
| Phase duration | `telemetry.phase.duration.recorded` | Per lifecycle phase |

Always on, lightweight. Detailed tracing (`trace_events`) is opt-in.

---

# 32. Dependency Philosophy

## 32.1 Core

| Rule | Description |
|---|---|
| Zero unnecessary dependencies | Core = Python stdlib only. |
| Exception: `tomli` | Backport for Python 3.10 (conditional). |
| No runtime deps | No requests, click, rich, pydantic. |
| CLI deps isolated | Interface layer concern. |

## 32.2 Extensions

| Rule | Description |
|---|---|
| Extensions own dependencies | Pandas extension depends on pandas. Core doesn't. |
| No dependency leaking | Extension deps don't leak into core namespace. |
| Pin ranges, not exact | Avoid dependency hell. |
| Document deps | Manifest declares Python package deps. |

> Every dependency is liability: supply chain risk, version conflicts, maintenance. Zero-dep core installs anywhere.

---

# 33. Dependency Injection Philosophy

## 33.1 Why DI?

| Problem | Solution |
|---|---|
| Globals → untestable | Service Container provides isolated instances |
| Hidden deps → coupling | Explicit injection makes deps visible |
| Multi-instance → corruption | Each run gets own container |

## 33.2 Service Lifetimes

| Lifetime | Scope | Example |
|---|---|---|
| **Singleton** | Per LibScope run | Event Bus, Config, Registries |
| **Per-Phase** | Per lifecycle phase | ObservationContext, AnalysisContext |
| **Transient** | Per request | Event instances, OutputResult |

---

# 34. Testing Philosophy

## 34.1 Testing Levels

| Level | Tests | Speed | Location |
|---|---|---|---|
| **Unit** | Single function/class | < 1s | `tests/unit/` |
| **Integration** | Multiple components | < 5s | `tests/integration/` |
| **Extension** | Extension vs real SDK | Medium | `tests/extension/` |
| **Compatibility** | Extension vs multiple core versions | Slow | CI matrix |
| **Regression** | Known bugs don't recur | Fast | `tests/regression/` |
| **Performance** | Benchmarks meet targets | Medium | `benchmarks/` |
| **Stress** | 10K events, 100 extensions | Slow | `tests/stress/` |
| **End-to-End** | Full CLI to output | < 30s | `tests/e2e/` |

## 34.2 Requirements

- Core coverage > 95%. SDK > 90%.
- All public APIs have tests.
- All event types have round-trip tests.
- Extension SDK provides: `MockEventBus`, `MockConfig`, `MockServiceContainer`, `ExtensionTestHarness`.

---

# Part VII — Governance & Evolution

---

# 35. Feature Maturity Lifecycle

## 35.1 Lifecycle Stages

```mermaid
graph LR
    A["Experimental"] --> B["Preview"]
    B --> C["Stable"]
    C --> D["Deprecated"]
    D --> E["Removed"]
```

| Stage | Visibility | API Stable | Entry Criteria | Exit Criteria |
|---|---|---|---|---|
| **Experimental** | Behind flag | ❌ | RFC accepted | Tests pass, 1+ user feedback |
| **Preview** | Opt-in, with banner | ❌ | Experimental criteria met + docs | 2 minor releases without breaking changes |
| **Stable** | Default | ✅ | Preview criteria met + API review | Deprecation RFC accepted |
| **Deprecated** | With warning | ✅ Frozen | Replacement available | 2 minor releases with warnings |
| **Removed** | Gone | — | Deprecated criteria met | Next major version |

## 35.2 Configuration

```toml
[libscope.features]
streaming_mode = "experimental"
legacy_output = "deprecated"
```

## 35.3 Hidden Features

Internal/debug features not documented publicly. Enabled via env var or debug config. Not part of the maturity lifecycle — they can appear and disappear at any time.

---

# 36. Versioning Philosophy

## 36.1 Separate Version Tracks

| Component | Example | What Changes Mean |
|---|---|---|
| **Framework Version** (`libscope`) | `1.5.0` | Core behavior, CLI, bundled features |
| **Extension API Version** (`ExtensionProtocol`) | `2` | Extension contract changes |
| **SDK Version** (`libscope.sdk`) | `1.3.0` | Base classes, decorators, test utilities |
| **Event Schema Version** (per type) | `1` | Individual event structure |

## 36.2 Semantic Versioning

SemVer 2.0.0. Pre-1.0: minor may break.

---

# 37. Compatibility Promise

This is a **permanent commitment** to the LibScope developer community.

## 37.1 Public API Guarantees

| Guarantee | Duration | Scope |
|---|---|---|
| **Extension API stability** | Minimum **3 years** from 1.0 release | `ExtensionProtocol`, `ObserverProtocol`, `AnalyzerProtocol`, `OutputProviderProtocol` |
| **Event schema stability** | Minimum **2 years** per schema version | All registered event schemas |
| **Configuration key stability** | Minimum **2 years** | All documented configuration keys |
| **CLI interface stability** | Minimum **2 years** | All documented CLI commands and flags |

## 37.2 What "Stability" Means

1. **No removal** without deprecation cycle (≥ 2 minor releases warning).
2. **No semantic changes** to existing behavior.
3. **Additive changes** are not breaking.
4. **Migration guides** for every breaking change in major releases.
5. **Compatibility tests** run against prior versions in CI.

## 37.3 What Is NOT Guaranteed

- Internal APIs (modules, functions, classes not exported from `__init__.py`)
- Experimental features
- Hidden features
- Output formatting (exact text of console output)
- Performance characteristics (may improve or regress)

## 37.4 Why This Promise Matters

> Extension authors invest time building on LibScope. If they fear breakage, they won't invest. The compatibility promise is the foundation of ecosystem trust. pytest has maintained backward compatibility for over a decade — that's why it has 900+ plugins. LibScope aims for the same.

---

# 38. Extension Ecosystem

## 38.1 Ecosystem Model

```
┌──────────────────────────────────────────┐
│              Marketplace                  │   (Future: web service for discovery)
├──────────────────────────────────────────┤
│         Enterprise Extensions             │   (Organization-private)
├──────────────────────────────────────────┤
│         Community Extensions              │   (Published on PyPI)
├──────────────────────────────────────────┤
│         Official Extensions               │   (Maintained by LibScope team)
├──────────────────────────────────────────┤
│         Extension SDK                     │   (Base classes, testing, scaffolding)
├──────────────────────────────────────────┤
│              Core                         │   (Mechanisms only)
└──────────────────────────────────────────┘
```

This is the long-term vision. Each layer builds on the ones below.

## 38.2 Marketplace Tiers (Future)

| Tier | Requirements |
|---|---|
| **Official** | LibScope org review, CI, full test coverage |
| **Verified** | Passes automated compatibility, manifest validation, license check |
| **Community** | Valid manifest, published on PyPI |
| **Enterprise** | Private registry, org-specific distribution |

## 38.3 Extension Scoring (Future)

| Factor | Weight |
|---|---|
| Compatibility | 25% |
| Downloads | 20% |
| Rating | 15% |
| Maintainer activity | 15% |
| Security | 15% |
| Performance (within budget) | 10% |

---

# 39. Evolution Strategy

How LibScope evolves without breaking users.

## 39.1 Evolution Phases

```mermaid
graph LR
    A["Phase 1<br/>Foundation"] --> B["Phase 2<br/>Ecosystem"]
    B --> C["Phase 3<br/>Platform"]
    C --> D["Phase 4<br/>Enterprise"]
    D --> E["Phase 5<br/>Multi-Language"]
```

| Phase | Focus | Core Changes | Extension Growth |
|---|---|---|---|
| **1. Foundation** (v0.1–v1.0) | Core stability, API design | Rapid iteration, breaking OK | First-party only |
| **2. Ecosystem** (v1.0–v2.0) | Community extensions, SDK maturity | Minimal, RFC-required | Community + Official |
| **3. Platform** (v2.0–v3.0) | Marketplace, integrations | Rare, major version | Marketplace + Verified |
| **4. Enterprise** (v3.0+) | Team features, enterprise integrations | Almost never | Enterprise + Cloud |
| **5. Multi-Language** (v4.0+) | Beyond Python | Core abstractions may evolve | Language-specific extensions |

## 39.2 Evolution Rules

1. **Core shrinks over time, not grows.** As patterns stabilize, move them to SDK.
2. **New capabilities are always extensions.** Core adds mechanisms; capabilities are extensions.
3. **Breaking changes only in major versions.** With migration guides.
4. **Extension API evolves more slowly than core.** Extensions depend on API stability.
5. **Backward compatibility tests are permanent.** Never remove a compat test.

---

# 40. Extension Review Guidelines

## 40.1 Review Checklist (for Marketplace / Official Extensions)

| # | Check | Pass Criteria |
|---|---|---|
| 1 | **Manifest** | All required fields present, valid semver, correct category |
| 2 | **Naming** | Follows `libscope-{name}` convention |
| 3 | **Event naming** | Follows grammar (§14): `{category}.{noun}.{past_participle}` |
| 4 | **Event schemas** | All emitted events have registered schemas |
| 5 | **Permissions** | Declared if accessing filesystem, network, subprocesses |
| 6 | **Tests** | ≥ 80% coverage, uses SDK test utilities |
| 7 | **Documentation** | README with installation, configuration, usage, events |
| 8 | **API compatibility** | `requires_libscope` range is valid, tested against current release |
| 9 | **Performance** | Meets extension performance budget (§30) |
| 10 | **No direct extension deps** | Communicates via events, not imports (unless declared) |
| 11 | **Resource cleanup** | `on_teardown()` releases all resources |
| 12 | **No core monkey-patching** | Does not modify core internals |

---

# 41. AI Architecture

## 41.1 AI Is an Implementation, Not Architecture

```
InsightProvider (Capability)
├── RuleEngine          ← Deterministic rules
├── StaticAnalysis      ← AST/code analysis
├── KnowledgeBase       ← CVE databases, lookups
├── AIProvider          ← LLM-powered
│   ├── LocalLLM        ← Ollama, llama.cpp
│   └── CloudLLM        ← OpenAI, Anthropic
└── ResearchEngine      ← Documentation research
```

AI is one `InsightProvider` implementation. Core has no AI concepts.

## 41.2 Privacy

- Local AI providers process data on user's machine.
- Cloud providers require explicit opt-in + data transmission warning.
- No AI enabled by default.

---

# 42. Future Language Support

## 42.1 Language-Agnostic Terminology

| Python-Specific | Language-Agnostic | Used In Architecture |
|---|---|---|
| Package | **Artifact** | ✅ Events, analyzers, output |
| pip install | **Artifact installation** | ✅ Documentation |
| import statement | **Dependency reference** | ✅ Events |
| `.py` file | **Source module** | ✅ Observers |
| `pyproject.toml` | **Project manifest** | ✅ Configuration |

Python-specific terms OK in implementation internals and user-facing CLI help.

---

# Part VIII — Standards & Structure

---

# 43. Reserved Namespaces & Event IDs

## 43.1 Reserved Namespaces

| Namespace | Owner | Purpose |
|---|---|---|
| `libscope.*` | Core | Core events, services, metadata |
| `artifact.*` | Core/stdlib | Artifact events |
| `import.*` | Core/stdlib | Import events |
| `runtime.*` | Core/stdlib | Runtime events |
| `lifecycle.*` | Core | Lifecycle events |
| `extension.*` | Core | Extension state events |
| `capability.*` | Core | Capability registration |
| `telemetry.*` | Core | Self-observability |
| `diagnostic.*` | Core | Framework diagnostics |
| `metric.*` | Core/stdlib | Measurements |
| `insight.*` | Core/stdlib | Analysis results |
| `security.*` | Official | Security events |
| `ai.*` | Official | AI provider events |
| `rule.*` | Official | Rule engine events |
| `audit.*` | Official | Audit trail |
| `custom.*` | Community | Community events |

## 43.2 Community Namespace Pattern

```
custom.{author}.{name}.{noun}.{verb}
# Example: custom.jdoe.network.request.completed
```

## 43.3 Reserved Core Event IDs

These event types are defined by core and must not be redefined by extensions:

```
lifecycle.phase.started
lifecycle.phase.completed
extension.loaded
extension.failed
extension.capabilities.registered
extension.deactivated
extension.error.occurred
telemetry.* (all telemetry events)
diagnostic.* (all diagnostic events)
```

---

# 44. Naming Conventions

## 44.1 Component Naming

| Component | Convention | Example |
|---|---|---|
| **Events** | `{category}.{noun}.{past_participle}` | `artifact.dependency.discovered` |
| **Extensions** | `libscope-{name}` (PyPI), `libscope_{name}` (Python) | `libscope-pandas` |
| **Observers** | `{target}_observer` | `artifact_observer`, `runtime_observer` |
| **Analyzers** | `{domain}_analyzer` | `dependency_analyzer` |
| **Output Providers** | `{format}_output` | `console_output`, `json_output` |
| **Capabilities** | `snake_case` | `observer`, `output_provider` |
| **Packages** | `libscope.{layer}.{module}` | `libscope.core.event_bus` |
| **Modules** | `snake_case.py` | `event_bus.py` |
| **Directories** | `snake_case/` | `core/`, `sdk/` |
| **Classes** | `PascalCase` | `EventBus`, `ObserverProtocol` |
| **Functions** | `snake_case` | `emit_event()` |
| **Constants** | `UPPER_SNAKE_CASE` | `DEFAULT_PRIORITY` |
| **Config keys** | `snake_case` | `libscope.debug.trace_events` |

## 44.2 File Naming

| Type | Convention | Example |
|---|---|---|
| Source | `snake_case.py` | `event_bus.py` |
| Tests | `test_{module}.py` | `test_event_bus.py` |
| Config | `libscope.toml` | — |
| Docs | `kebab-case.md` | `writing-an-extension.md` |
| ADRs | `NNN-{short-title}.md` | `001-sync-event-bus.md` |
| RFCs | `NNNN-{short-title}.md` | `0001-capability-model.md` |

---

# 45. Coding Standards

## 45.1 Mandatory Standards

| Standard | Description |
|---|---|
| **Type hints mandatory** | All signatures, all attributes. `mypy --strict`. |
| **100% public API docs** | Every public class, function, method has docstring. |
| **Tests required** | No merge without tests. |
| **No circular imports** | CI-enforced. |
| **Protocols preferred** | Contracts via Protocols. ABCs only in SDK. |
| **Composition over inheritance** | No deep hierarchies. |
| **Immutable data** | Events frozen. Config read-only after CONFIGURE. |
| **Explicit over implicit** | Dependencies injected, not imported globally. |

## 45.2 Tools

`ruff` (lint/format), `mypy` (strict), `pytest`, `pytest-cov`, `import-linter`.

## 45.3 Commits

[Conventional Commits](https://www.conventionalcommits.org/):
```
feat(core): add wildcard event subscriptions
fix(sdk): handle None metadata in event builder
docs(guides): add observer writing guide
```

---

# 46. Repository Structure

```
libscope/                              # Repository root
│
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml
│   │   ├── feature_request.yml
│   │   └── extension_request.yml
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── release.yml
│   │   ├── docs.yml
│   │   └── compatibility.yml
│   └── PULL_REQUEST_TEMPLATE.md
│
├── docs/
│   ├── architecture/
│   │   ├── overview.md
│   │   ├── event-system.md
│   │   ├── extension-system.md
│   │   ├── capability-model.md
│   │   └── decisions/                 # ADRs
│   ├── rfcs/
│   ├── guides/
│   │   ├── getting-started.md
│   │   ├── writing-an-extension.md
│   │   ├── writing-an-observer.md
│   │   ├── writing-an-analyzer.md
│   │   ├── writing-an-output-provider.md
│   │   ├── contributing.md
│   │   ├── coding-standards.md
│   │   ├── versioning.md
│   │   └── releasing.md
│   ├── roadmap/
│   └── api/
│
├── examples/
│   ├── basic-scan/
│   ├── custom-observer/
│   ├── custom-analyzer/
│   ├── custom-output-provider/
│   └── multi-capability-extension/
│
├── benchmarks/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── extension/
│   ├── regression/
│   ├── stress/
│   ├── e2e/
│   ├── conftest.py
│   └── fixtures/
│
├── src/
│   └── libscope/
│       ├── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── event_bus.py
│       │   ├── extension_manager.py
│       │   ├── registries.py
│       │   ├── config.py
│       │   ├── lifecycle.py
│       │   ├── loader.py
│       │   ├── services.py
│       │   ├── types.py
│       │   ├── errors.py
│       │   └── schemas.py            # Event Schema Registry
│       ├── sdk/
│       │   ├── __init__.py
│       │   ├── base_extension.py
│       │   ├── base_observer.py
│       │   ├── base_analyzer.py
│       │   ├── base_output.py
│       │   ├── decorators.py
│       │   ├── testing.py
│       │   ├── events.py
│       │   └── schemas.py
│       ├── events/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── artifact.py
│       │   ├── import_.py
│       │   ├── runtime.py
│       │   ├── metric.py
│       │   ├── insight.py
│       │   ├── lifecycle.py
│       │   ├── extension.py
│       │   ├── telemetry.py
│       │   ├── diagnostic.py
│       │   └── security.py
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py
│       │   └── commands/
│       └── utils/
│           ├── __init__.py
│           ├── logging.py
│           ├── versions.py
│           └── paths.py
│
├── extensions/                        # First-party extensions (monorepo)
│   ├── libscope-stdlib/
│   │   ├── pyproject.toml
│   │   ├── src/
│   │   │   └── libscope_stdlib/
│   │   │       ├── observers/
│   │   │       ├── analyzers/
│   │   │       └── output_providers/
│   │   └── tests/
│   └── ...
│
├── scripts/
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── ROADMAP.md
├── LICENSE
├── pyproject.toml
└── .gitignore
```

---

# Part IX — Community

---

# 47. Documentation Strategy

Follows [Diátaxis](https://diataxis.fr/): Tutorials, How-To Guides, Reference, Explanation.

| Document | Audience | Purpose |
|---|---|---|
| Architecture Overview | Contributors | System design |
| Capability Model | Extension authors | How capabilities work |
| Extension Guide | Extension authors | Step-by-step creation |
| Observer Guide | Extension authors | Writing observers |
| Analyzer Guide | Extension authors | Writing analyzers |
| Output Provider Guide | Extension authors | Writing output providers |
| Event Guide | Extension authors | Event model, lifecycle |
| Event Schema Reference | Extension authors | Auto-generated |
| Contributor Guide | Contributors | Dev setup, PR process |
| RFC Process | Contributors | Proposing changes |
| ADR Index | Contributors | All decisions |
| Coding Standards | Contributors | Style, naming, testing |
| Versioning Policy | Extension authors | SemVer, compat, deprecation |
| Compatibility Promise | Extension authors | Stability guarantees |
| Release Process | Maintainers | Cutting releases |
| API Reference | Everyone | Auto-generated |
| Architecture FAQ | Everyone | Pre-answered questions |
| Glossary | Everyone | Terminology |

**Tooling:** MkDocs + Material for MkDocs.

---

# 48. Open Source Governance

## 48.1 Contribution Workflow

```mermaid
graph TD
    A["Issue / Idea"] --> B{"Significant?"}
    B -->|"Yes"| C["Write RFC"]
    B -->|"No"| D["Open PR"]
    C --> E["Discussion (7+ days)"]
    E --> F{"Accepted?"}
    F -->|"Yes"| G["Create ADR"]
    F -->|"No"| H["Close RFC"]
    G --> D
    D --> I["Code Review"]
    I --> J{"Approved?"}
    J -->|"Yes"| K["Merge"]
    J -->|"No"| L["Revise"]
    L --> I
```

## 48.2 Issue Templates

Bug Report, Feature Request, Extension Request, Documentation Issue.

## 48.3 Maintainer Roles

| Role | Responsibilities |
|---|---|
| **Core Maintainer** | Core merges, releases, architecture |
| **Extension Maintainer** | First-party extension merges, API review |
| **Documentation Maintainer** | Doc review, deployment |
| **Community Manager** | Triage, onboarding, Code of Conduct |

## 48.4 Review Process

- All PRs: ≥ 1 approval.
- Core changes: ≥ 2 approvals (including core maintainer).
- API changes: RFC + ADR required.

## 48.5 Deprecation Policy

Announce → warn for ≥ 2 minor releases → remove in next major.

---

# 49. Community Philosophy

| Principle | Description |
|---|---|
| **Beginner Friendly** | First PR within a day. Good first issues. |
| **Architecture First** | No feature without documented architecture. |
| **Documentation First** | Docs written alongside code, not after. |
| **Reviews are Mentorship** | Teach, don't gatekeep. |
| **Transparent Decisions** | All decisions public (RFCs, ADRs). |
| **RFC Driven** | Significant changes via community discussion. |
| **Diversity of Contributions** | Docs, tests, examples, designs valued equally. |

---

# 50. Development Roadmap

## Milestone 0: Foundation (v0.1.0)

Core mechanisms. Extension can load, events emitted, capabilities registered.

**Deliverables:** Event Bus, Extension Manager, Triple Registry, Config, Lifecycle (11 phases), Service Container, Extension Loader, Error classification, Base event types, Event Schema Registry, Extension SDK, Extension manifest, Self-observability, CLI skeleton, Tests, CI, ADRs 001-012, Architecture docs.

## Milestone 1: First Useful Scan (v0.2.0)

Scan a project. Produce useful output.

**Deliverables:** `libscope-stdlib` (Artifact Observer, Import Observer, Dependency Analyzer, Console Output, JSON Output), Feature flags.

## Milestone 2: Runtime Observation (v0.3.0)

Observe runtime dependency behavior.

**Deliverables:** Runtime Observer, Usage Analyzer, Performance Analyzer, Markdown Output.

## Milestone 3: Intelligence Layer (v0.4.0)

Actionable insights. Rule engine. HTML output.

## Milestone 4: Ecosystem Readiness (v0.5.0)

SDK finalized. Extension template. Example extensions. Performance benchmarks. Extension compatibility matrix.

## Milestone 5: Stability (v1.0.0)

API freeze. Compatibility promise active. Migration guide. ≥ 5 community extensions.

## Post-1.0

AI Insights, Security Analysis, VS Code, GitHub Actions, Dashboard, Marketplace, Streaming Mode, Multi-Language — all extensions, not core.

---

# Part X — Reference

---

# 51. Architectural Risks & Mitigations

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| 1 | Event Bus bottleneck | Medium | High | Sampling, filtering, benchmarks, async future |
| 2 | Extension API insufficient | Medium | High | 3+ diverse extensions before API freeze |
| 3 | Extension crashes framework | Medium | Medium | Exception catching, error threshold, safe mode |
| 4 | Config complexity | Low | Medium | Sensible defaults, zero-config works |
| 5 | Runtime observation overhead | High | Medium | Dev tool positioning, sampling |
| 6 | Event schema maintenance | Low | High | Minimize breaks, SDK version-aware handlers |
| 7 | Narrow contributor funnel | Medium | High | Docs, good first issues, template, mentorship |
| 8 | stdlib extension becomes monolith | Medium | Medium | Split if > 20 modules |
| 9 | Python version limits | Low | Medium | Min 3.10 (95%+ coverage) |
| 10 | Scope creep | High | High | Extension First. If not mechanism, it's extension. |

---

# 52. Architecture FAQ

### Why events instead of direct method calls?
Direct calls require the caller to know the callee. Events decouple producers from consumers. Any extension can react to any activity without modifying existing components. This is the foundation of the extension ecosystem.

### Why synchronous Event Bus?
LibScope's primary use case is batch: scan → analyze → output. Async adds complexity (error handling, ordering, debugging) without clear benefit. An async adapter can be added as an extension. (ADR-001)

### Why Protocols instead of ABCs?
Protocols enable structural subtyping — extensions implement contracts without importing from LibScope. Reduces coupling, improves testability. SDK provides ABCs for guided implementation. (ADR-003)

### Why not Pydantic for events?
Adds a runtime dependency to core (violates Constraint C2). Initialization overhead for high-frequency events. Dataclasses are stdlib, zero-dependency, sufficient. Extensions can use Pydantic for their own data.

### Why not Rich for console output?
Rich is an interface concern, not core. Console output is an extension (`libscope-stdlib`). That extension may use Rich — that's its choice. Core has zero opinion on formatting.

### Why not Click for CLI?
Click is an interface concern. CLI is in Layer 4. The CLI extension may use Click, argparse, or Typer. Core provides `CLICommandProtocol`; extensions provide implementation.

### Why not use an existing Event Bus library?
~200 lines, zero deps. Owning critical infrastructure = full control over behavior, performance, API stability. External libraries evolve on their own schedule.

### Why three registries instead of one?
Different lifecycles (discovery vs activation vs initialization), different query patterns, different responsibilities. One registry = God Object. (ADR-009)

### Why capabilities instead of typed extensions?
Real extensions rarely fit one category. A Pandas extension needs observer + analyzer + output. Forcing three separate extensions is artificial. Capabilities enable natural composition. (ADR-008)

### Why "Observer" not "Collector"?
"Observer" is more generic: filesystem observer, network observer, memory observer are natural. "Filesystem collector" is awkward. (ADR-010)

### Why "Output Provider" not "Reporter"?
"Reporter" implies a document. Output providers encompass console, JSON, dashboards, webhooks, Slack, VS Code diagnostics — all outputs, not just reports. (ADR-010)

### Why frozen config after CONFIGURE?
Mutable config during runtime creates race conditions and makes behavior unpredictable. Config answers "how should this run?" — that question has one answer, determined before execution.

### Why zero core dependencies?
Every dependency is liability: supply chain risk, version conflicts, maintenance. Zero-dep core installs anywhere — airgapped, minimal containers, ancient CI. Extensions can be dependency-heavy; core must be featherweight. (Constraint C2)

### Why not design for async from the start?
Async would infect the entire API surface (every protocol method becomes `async def`). Extension authors who don't need async still pay the complexity cost. Starting sync with an async adapter path keeps the common case simple.

---

# 53. Glossary

| Term | Definition |
|---|---|
| **Artifact** | A dependency unit (package, library, module) managed by a package manager. Language-agnostic term replacing "package." |
| **Extension** | A self-contained unit of functionality that implements one or more capabilities and is loaded by the Extension Manager. The umbrella term for all add-ons. |
| **Capability** | A specific unit of functionality an extension provides — the *thing it can do*. Observer, Analyzer, OutputProvider are capability types. |
| **Observer** | A Layer 2 capability that observes the environment or runtime and emits raw events. Formerly "Collector." |
| **Analyzer** | A Layer 3 capability that consumes events and produces insights. |
| **Output Provider** | A Layer 4 capability that formats insights into human-readable or machine-readable output. Formerly "Reporter." |
| **Insight** | An actionable finding produced by an analyzer — a suggestion, warning, or informational result. |
| **Event** | An immutable, typed data object representing something that happened. The fundamental unit of communication. |
| **Event Bus** | The synchronous, in-process publish-subscribe broker that routes events between components. |
| **Event Schema** | The formal definition of an event type's structure (fields, types, version). Registered in the Event Schema Registry. |
| **Manifest** | Structured metadata describing an extension — name, version, capabilities, compatibility, etc. |
| **Protocol** | A Python Protocol (PEP 544) defining the contract an extension point expects. Structural subtyping. |
| **Registry** | A lookup table for named services, extensions, or capabilities. LibScope has three: Extension, Capability, Service. |
| **Service Container** | The dependency injection mechanism providing core services to extensions. |
| **Lifecycle** | The deterministic sequence of phases (INIT → SHUTDOWN) that every LibScope run follows. |
| **Rule** | A configurable analysis predicate provided by a `RuleProvider` capability. |
| **SDK (Extension SDK)** | Convenience library for extension authors: base classes, decorators, test utilities. |
| **Telemetry** | Self-observability metrics emitted by the framework about its own performance. |
| **Correlation ID** | An optional identifier linking related events across phases (e.g., all events from one scan). |

---

# 54. Appendix: Decision Records

## ADR-001: Synchronous Event Bus
**Decision:** Synchronous by default. **Rationale:** Batch primary. **Alternatives rejected:** Async (premature), hybrid (two codepaths).

## ADR-002: TOML Configuration
**Decision:** TOML + `pyproject.toml` fallback. **Rationale:** Python standard. **Rejected:** YAML (typing hazard), JSON (no comments).

## ADR-003: Protocols over ABCs
**Decision:** Protocols primary, ABCs in SDK. **Rationale:** Structural subtyping. **Rejected:** ABCs only (forces inheritance).

## ADR-004: No Built-in Observers/Analyzers/Outputs
**Decision:** All in `libscope-stdlib`. **Rationale:** Dogfooding. **Rejected:** Batteries-included core.

## ADR-005: Phased Lifecycle
**Decision:** 11-phase state machine. **Rationale:** Matches mental model. **Rejected:** Free-form (unpredictable).

## ADR-006: `src/` Layout
**Decision:** `src/libscope/`. **Rationale:** Prevents accidental imports. **Rejected:** Flat layout.

## ADR-007: Minimum Python 3.10
**Decision:** 3.10+. **Rationale:** Match statements, typing. **Rejected:** 3.8 (old), 3.12 (limits adoption).

## ADR-008: Capability Model
**Decision:** Extension → Capabilities → Implementations. **Rationale:** Composition over monolithic types. **Rejected:** One-type-per-extension.

## ADR-009: Triple Registry
**Decision:** Extension + Capability + Service. **Rationale:** Different lifecycles. **Rejected:** Single (God Object).

## ADR-010: Observer & Output Provider Naming
**Decision:** Observer (not Collector), Output Provider (not Reporter). **Rationale:** More generic, future-proof. **Rejected:** Collector (too specific), Reporter (too narrow).

## ADR-011: Capability-Based Resource Management
**Decision:** Extensions own their resources. Framework cleans framework resources. **Rationale:** Clear ownership prevents leaks. **Rejected:** Framework manages all resources (too complex, too magical).

## ADR-012: Execution Contexts over Parameter Lists
**Decision:** Typed context objects per lifecycle phase. **Rationale:** Evolvable, least-privilege, bundled. **Rejected:** Raw service container (too broad), parameter lists (fragile, hard to extend).

---

> **End of Architecture Design Document — v3 (Final)**
>
> The architecture is complete. From this point, stability is more valuable than new ideas. The challenge is no longer design — it is **faithful implementation** and **disciplined protection** of the decisions recorded here.
