"""SDK Decorators — syntactic sugar for extension authors.

Decorators are SDK-only convenience (not core). Extension authors can
use them for declarative patterns instead of manual event subscriptions.

Architecture reference: §10.2 (SDK-only), §17.8.
"""

from __future__ import annotations

from typing import Any, Callable

from libscope.core.types import ExtensionManifest


def handles(
    event_type: str,
    priority: int = 100,
    min_version: int = 1,
    max_version: int | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Mark a method as an event handler.

    When used with SDK base classes, this decorator stores metadata
    that the base class uses to auto-subscribe to events.

    Args:
        event_type: Event type to handle (supports wildcards).
        priority: Handler priority (lower = earlier).
        min_version: Minimum event schema version to accept.
        max_version: Maximum event schema version to accept (None = any).

    Example::

        class MyAnalyzer(BaseAnalyzer):
            @handles("artifact.dependency.discovered")
            def on_artifact(self, event):
                self._artifacts.append(event)
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        # Store handler metadata on the function
        if not hasattr(func, "_libscope_handlers"):
            func._libscope_handlers = []  # type: ignore[attr-defined]
        func._libscope_handlers.append({  # type: ignore[attr-defined]
            "event_type": event_type,
            "priority": priority,
            "min_version": min_version,
            "max_version": max_version,
        })
        return func

    return decorator


def extension(
    name: str,
    version: str,
    description: str,
    author: str = "",
    license: str = "MIT",
    category: str = "community",
    capabilities: tuple[str, ...] = (),
    requires_libscope: str = ">=0.1.0",
    **kwargs: Any,
) -> Callable[[type], type]:
    """Class decorator that attaches an ExtensionManifest to a class.

    Convenience alternative to implementing the ``manifest`` property manually.

    Args:
        name: Extension name.
        version: Extension version.
        description: Human-readable description.
        author: Author name.
        license: SPDX license identifier.
        category: Extension category.
        capabilities: Capability types provided.
        requires_libscope: Compatible LibScope version range.

    Example::

        @extension(
            name="my-extension",
            version="0.1.0",
            description="Does something useful",
            capabilities=("observer", "analyzer"),
        )
        class MyExtension(BaseExtension):
            def on_load(self, context):
                ...
    """

    def decorator(cls: type) -> type:
        manifest = ExtensionManifest(
            name=name,
            version=version,
            description=description,
            author=author,
            license=license,
            category=category,
            capabilities=capabilities,
            requires_libscope=requires_libscope,
            **kwargs,
        )

        # Attach manifest as a property
        cls._libscope_manifest = manifest  # type: ignore[attr-defined]

        # Add manifest property if not already defined
        if not hasattr(cls, "manifest") or not isinstance(
            getattr(cls, "manifest", None), property
        ):
            cls.manifest = property(lambda self: self._libscope_manifest)  # type: ignore[attr-defined]

        return cls

    return decorator
