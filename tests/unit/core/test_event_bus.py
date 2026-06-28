"""Tests for the Event Bus — the most critical core component."""

from __future__ import annotations

import pytest

from libscope.core.event_bus import EventBus
from libscope.core.types import FilterResult
from libscope.events.base import Event


class TestSubscribeAndEmit:
    """Basic subscribe/emit functionality."""

    def test_subscribe_and_receive(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("artifact.dependency.discovered", received.append)

        event = Event(event_type="artifact.dependency.discovered", source="test")
        event_bus.emit(event)

        assert len(received) == 1
        assert received[0].event_type == "artifact.dependency.discovered"

    def test_no_match_no_delivery(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("artifact.dependency.discovered", received.append)

        event = Event(event_type="import.module.detected", source="test")
        event_bus.emit(event)

        assert len(received) == 0

    def test_multiple_subscribers(self, event_bus: EventBus) -> None:
        received_a: list[Event] = []
        received_b: list[Event] = []
        event_bus.subscribe("artifact.dependency.discovered", received_a.append)
        event_bus.subscribe("artifact.dependency.discovered", received_b.append)

        event = Event(event_type="artifact.dependency.discovered", source="test")
        event_bus.emit(event)

        assert len(received_a) == 1
        assert len(received_b) == 1

    def test_unsubscribe(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        sub = event_bus.subscribe("artifact.dependency.discovered", received.append)

        event_bus.unsubscribe(sub)
        event_bus.emit(Event(event_type="artifact.dependency.discovered", source="test"))

        assert len(received) == 0


class TestWildcardMatching:
    """Wildcard subscription patterns."""

    def test_star_wildcard_matches_all(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("*", received.append)

        event_bus.emit(Event(event_type="artifact.dependency.discovered", source="test"))
        event_bus.emit(Event(event_type="import.module.detected", source="test"))

        assert len(received) == 2

    def test_category_wildcard(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("artifact.*", received.append)

        event_bus.emit(Event(event_type="artifact.dependency.discovered", source="test"))
        event_bus.emit(Event(event_type="artifact.version.resolved", source="test"))
        event_bus.emit(Event(event_type="import.module.detected", source="test"))

        assert len(received) == 2

    def test_nested_wildcard(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("runtime.*", received.append)

        event_bus.emit(Event(event_type="runtime.call.completed", source="test"))
        event_bus.emit(Event(event_type="runtime.function.call.completed", source="test"))

        assert len(received) == 2

    def test_wildcard_no_partial_match(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("art.*", received.append)

        event_bus.emit(Event(event_type="artifact.dependency.discovered", source="test"))

        assert len(received) == 0  # "art" != "artifact"


class TestPriorityOrdering:
    """Priority-ordered dispatch."""

    def test_lower_priority_first(self, event_bus: EventBus) -> None:
        order: list[int] = []
        event_bus.subscribe("test.event", lambda _: order.append(3), priority=200)
        event_bus.subscribe("test.event", lambda _: order.append(1), priority=50)
        event_bus.subscribe("test.event", lambda _: order.append(2), priority=100)

        event_bus.emit(Event(event_type="test.event", source="test"))

        assert order == [1, 2, 3]

    def test_same_priority_preserves_order(self, event_bus: EventBus) -> None:
        order: list[str] = []
        event_bus.subscribe("test.event", lambda _: order.append("a"), priority=100)
        event_bus.subscribe("test.event", lambda _: order.append("b"), priority=100)

        event_bus.emit(Event(event_type="test.event", source="test"))

        assert order == ["a", "b"]


class TestFiltering:
    """Pre-dispatch event filtering."""

    def test_deny_filter_blocks_event(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("test.event", received.append)

        class DenyFilter:
            def filter(self, event: Event) -> FilterResult:
                return FilterResult.DENY

        event_bus.add_filter(DenyFilter())
        event_bus.emit(Event(event_type="test.event", source="test"))

        assert len(received) == 0
        assert event_bus.dropped_count == 1

    def test_allow_filter_passes_event(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("test.event", received.append)

        class AllowFilter:
            def filter(self, event: Event) -> FilterResult:
                return FilterResult.ALLOW

        event_bus.add_filter(AllowFilter())
        event_bus.emit(Event(event_type="test.event", source="test"))

        assert len(received) == 1

    def test_remove_filter(self, event_bus: EventBus) -> None:
        received: list[Event] = []
        event_bus.subscribe("test.event", received.append)

        class DenyFilter:
            def filter(self, event: Event) -> FilterResult:
                return FilterResult.DENY

        f = DenyFilter()
        event_bus.add_filter(f)
        event_bus.emit(Event(event_type="test.event", source="test"))
        assert len(received) == 0

        event_bus.remove_filter(f)
        event_bus.emit(Event(event_type="test.event", source="test"))
        assert len(received) == 1


class TestSecondaryEventQueue:
    """Events emitted by handlers are queued, not recursive."""

    def test_handler_emitted_events_processed(self, event_bus: EventBus) -> None:
        received: list[str] = []

        def handler_a(event: Event) -> None:
            received.append("a")
            event_bus.emit(Event(event_type="secondary.event", source="handler_a"))

        def handler_b(event: Event) -> None:
            received.append("b")

        event_bus.subscribe("primary.event", handler_a)
        event_bus.subscribe("secondary.event", handler_b)

        event_bus.emit(Event(event_type="primary.event", source="test"))

        assert "a" in received
        assert "b" in received


class TestEmitAndCollect:
    """emit_and_collect gathers handler-emitted events."""

    def test_collect_secondary_events(self, event_bus: EventBus) -> None:
        def handler(event: Event) -> None:
            event_bus.emit(Event(event_type="response.event", source="handler"))

        event_bus.subscribe("request.event", handler)
        collected = event_bus.emit_and_collect(
            Event(event_type="request.event", source="test")
        )

        assert len(collected) == 1
        assert collected[0].event_type == "response.event"


class TestTracing:
    """Opt-in tracing via callback."""

    def test_trace_callback_receives_messages(self, event_bus: EventBus) -> None:
        traces: list[str] = []
        event_bus.set_trace_callback(traces.append)
        event_bus.subscribe("test.event", lambda _: None)

        event_bus.emit(Event(event_type="test.event", source="test"))

        assert any("EMIT" in t for t in traces)
        assert any("DISPATCH" in t for t in traces)

    def test_disable_tracing(self, event_bus: EventBus) -> None:
        traces: list[str] = []
        event_bus.set_trace_callback(traces.append)
        event_bus.set_trace_callback(None)

        event_bus.emit(Event(event_type="test.event", source="test"))

        assert len(traces) == 0


class TestErrorHandling:
    """Handler exceptions don't crash the bus."""

    def test_handler_exception_caught(self, event_bus: EventBus) -> None:
        received: list[Event] = []

        def bad_handler(event: Event) -> None:
            raise ValueError("boom")

        event_bus.subscribe("test.event", bad_handler, priority=50)
        event_bus.subscribe("test.event", received.append, priority=100)

        event_bus.emit(Event(event_type="test.event", source="test"))

        # Second handler should still receive the event
        assert len(received) == 1


class TestTelemetry:
    """Event bus counters."""

    def test_emit_count(self, event_bus: EventBus) -> None:
        event_bus.emit(Event(event_type="a", source="test"))
        event_bus.emit(Event(event_type="b", source="test"))

        assert event_bus.emit_count == 2

    def test_clear_resets_state(self, event_bus: EventBus) -> None:
        event_bus.subscribe("test", lambda _: None)
        event_bus.emit(Event(event_type="test", source="test"))
        event_bus.clear()

        assert event_bus.emit_count == 0
