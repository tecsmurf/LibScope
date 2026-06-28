"""Event Bus — the nervous system of LibScope.

A synchronous, in-process, publish-subscribe message broker (ADR-001).

Features:
    - Topic-based routing with hierarchical event types.
    - Wildcard subscriptions ("artifact.*", "*").
    - Priority-ordered dispatch (lower number = higher priority).
    - Pre-dispatch event filtering.
    - Secondary event queue (iterative, not recursive — prevents stack overflow).
    - Opt-in tracing via callback.
    - emit_and_collect for request-response patterns.

Design decisions:
    - Synchronous: Batch processing is the primary use case.
    - In-process: Single Python process, no IPC overhead.
    - ~200 lines: Owning this critical infrastructure keeps it simple and stable.
    - No external dependencies.

Architecture references: §9.1, §13.4, ADR-001.
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from typing import Any, Callable

from libscope.core.types import FilterResult, Subscription
from libscope.events.base import Event

logger = logging.getLogger(__name__)

# Type alias for event handlers
EventHandler = Callable[[Event], None]

# Type alias for trace callbacks
TraceCallback = Callable[[str], None]


class EventBus:
    """Synchronous, in-process publish-subscribe event broker.

    The Event Bus routes typed events from producers to consumers using
    topic-based subscriptions with wildcard support.

    Thread safety: Not thread-safe. LibScope runs in a single thread.
    If future use cases require concurrency, an async adapter can be
    built as an extension.

    Example::

        bus = EventBus()
        bus.subscribe("artifact.dependency.discovered", my_handler)
        bus.emit(ArtifactDiscoveredEvent(...))
    """

    def __init__(self) -> None:
        # Exact subscriptions: event_type -> list of (priority, sub_id, handler)
        self._subscriptions: dict[str, list[tuple[int, str, EventHandler]]] = defaultdict(list)

        # Pre-dispatch filters
        self._filters: list[Any] = []  # list of EventFilterProtocol

        # Trace callback (opt-in)
        self._trace_callback: TraceCallback | None = None

        # Secondary event queue for events emitted by handlers
        self._event_queue: list[Event] = []

        # Guard against re-entrant emit (handled via queue)
        self._dispatching: bool = False

        # Telemetry counters
        self._emit_count: int = 0
        self._dropped_count: int = 0

    def subscribe(
        self,
        event_type: str,
        handler: EventHandler,
        priority: int = 100,
    ) -> Subscription:
        """Subscribe a handler to an event type.

        Args:
            event_type: Event type to subscribe to. Supports wildcards:
                - ``"artifact.dependency.discovered"`` — exact match
                - ``"artifact.*"`` — matches all artifact events
                - ``"*"`` — matches all events
            handler: Callable that receives an Event instance.
            priority: Dispatch priority (lower = earlier). Default 100.

        Returns:
            A Subscription object that can be passed to ``unsubscribe()``.
        """
        sub_id = str(uuid.uuid4())
        subscription = Subscription(
            event_type=event_type,
            handler=handler,
            priority=priority,
            subscription_id=sub_id,
        )

        self._subscriptions[event_type].append((priority, sub_id, handler))
        # Keep sorted by priority (stable sort — equal priorities preserve order)
        self._subscriptions[event_type].sort(key=lambda x: x[0])

        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        """Remove a subscription.

        Args:
            subscription: The Subscription object returned by ``subscribe()``.
        """
        handlers = self._subscriptions.get(subscription.event_type)
        if handlers is None:
            return

        self._subscriptions[subscription.event_type] = [
            (p, sid, h) for p, sid, h in handlers if sid != subscription.subscription_id
        ]

        # Clean up empty lists
        if not self._subscriptions[subscription.event_type]:
            del self._subscriptions[subscription.event_type]

    def add_filter(self, event_filter: Any) -> None:
        """Add a pre-dispatch event filter.

        Filters are invoked in order before dispatch. Each filter can:
        - Return FilterResult.ALLOW — event passes through.
        - Return FilterResult.DENY — event is suppressed.
        - Return a new Event — event is replaced (original is immutable).

        Args:
            event_filter: An object implementing EventFilterProtocol.
        """
        self._filters.append(event_filter)

    def remove_filter(self, event_filter: Any) -> None:
        """Remove a pre-dispatch event filter.

        Args:
            event_filter: The filter to remove.
        """
        self._filters = [f for f in self._filters if f is not event_filter]

    def emit(self, event: Event) -> None:
        """Emit an event to all matching subscribers.

        If called during dispatch (a handler emits a new event), the new
        event is queued and processed after the current dispatch completes.
        This prevents stack overflow from event cascades.

        Args:
            event: The event to emit.
        """
        if self._dispatching:
            # Queue for later — don't dispatch recursively
            self._event_queue.append(event)
            return

        self._dispatching = True
        try:
            self._dispatch(event)

            # Process queued events iteratively
            while self._event_queue:
                queued = self._event_queue.pop(0)
                self._dispatch(queued)
        finally:
            self._dispatching = False

    def emit_and_collect(self, event: Event) -> list[Event]:
        """Emit an event and collect all events emitted by handlers.

        Useful for request-response patterns where the caller wants to
        gather responses from multiple handlers.

        Args:
            event: The event to emit.

        Returns:
            List of events emitted by handlers during dispatch (excluding
            the original event).
        """
        collected: list[Event] = []

        # Temporarily subscribe to "*" to capture all secondary events
        def _collector(evt: Event) -> None:
            if evt is not event:
                collected.append(evt)

        sub = self.subscribe("*", _collector, priority=99999)
        try:
            self.emit(event)
        finally:
            self.unsubscribe(sub)

        return collected

    def set_trace_callback(self, callback: TraceCallback | None) -> None:
        """Set or clear the trace callback.

        When set, the callback is invoked with a trace message string for
        every emit and dispatch operation.

        Args:
            callback: A callable that receives trace message strings,
                or None to disable tracing.
        """
        self._trace_callback = callback

    @property
    def emit_count(self) -> int:
        """Total number of events emitted (including filtered)."""
        return self._emit_count

    @property
    def dropped_count(self) -> int:
        """Total number of events suppressed by filters."""
        return self._dropped_count

    def clear(self) -> None:
        """Remove all subscriptions and filters. Used in testing."""
        self._subscriptions.clear()
        self._filters.clear()
        self._event_queue.clear()
        self._emit_count = 0
        self._dropped_count = 0

    # ------------------------------------------------------------------
    # Internal dispatch
    # ------------------------------------------------------------------

    def _dispatch(self, event: Event) -> None:
        """Dispatch a single event to matching handlers."""
        self._emit_count += 1

        if self._trace_callback:
            self._trace_callback(
                f"EMIT {event.event_type} source={event.source} id={event.event_id}"
            )

        # Apply filters
        filtered_event = self._apply_filters(event)
        if filtered_event is None:
            self._dropped_count += 1
            return

        # Find matching handlers
        handlers = self._get_matching_handlers(filtered_event.event_type)

        # Dispatch in priority order
        for priority, _sub_id, handler in handlers:
            if self._trace_callback:
                handler_name = getattr(handler, "__qualname__", repr(handler))
                self._trace_callback(
                    f"DISPATCH {filtered_event.event_type} → "
                    f"handler={handler_name} priority={priority}"
                )
            try:
                handler(filtered_event)
            except Exception:
                # Extension errors don't crash the bus (Architecture §27.3)
                logger.exception(
                    "Handler %r raised an exception for event %s",
                    handler,
                    filtered_event.event_type,
                )

    def _apply_filters(self, event: Event) -> Event | None:
        """Apply all filters to an event.

        Returns:
            The (possibly modified) event, or None if the event was denied.
        """
        current: Event = event
        for event_filter in self._filters:
            try:
                result = event_filter.filter(current)
                if result is FilterResult.DENY:
                    return None
                if result is FilterResult.ALLOW:
                    continue
                if isinstance(result, Event):
                    current = result
                # Anything else is treated as ALLOW
            except Exception:
                logger.exception("Event filter %r raised an exception", event_filter)
                # Filter errors don't suppress the event
                continue
        return current

    def _get_matching_handlers(
        self, event_type: str
    ) -> list[tuple[int, str, EventHandler]]:
        """Find all handlers matching an event type, including wildcards.

        Matching rules:
        - Exact match: "artifact.dependency.discovered" matches subscription
          for "artifact.dependency.discovered"
        - Wildcard: "artifact.*" matches any event starting with "artifact."
        - Global: "*" matches everything

        Returns:
            Merged list of handlers sorted by priority.
        """
        matched: list[tuple[int, str, EventHandler]] = []

        for sub_type, handlers in self._subscriptions.items():
            if self._matches(sub_type, event_type):
                matched.extend(handlers)

        # Sort merged results by priority (stable)
        matched.sort(key=lambda x: x[0])
        return matched

    @staticmethod
    def _matches(pattern: str, event_type: str) -> bool:
        """Check if a subscription pattern matches an event type.

        Args:
            pattern: Subscription pattern (may include wildcards).
            event_type: The event type to match against.

        Returns:
            True if the pattern matches the event type.
        """
        if pattern == "*":
            return True

        if pattern == event_type:
            return True

        # Wildcard: "artifact.*" matches "artifact.dependency.discovered"
        if pattern.endswith(".*"):
            prefix = pattern[:-2]  # Remove ".*"
            return event_type == prefix or event_type.startswith(prefix + ".")

        return False
