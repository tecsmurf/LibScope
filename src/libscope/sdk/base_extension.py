"""Base Extension — ABC for guided extension implementation.

Core defines the ExtensionProtocol. SDK provides this ABC that implements
the boilerplate so extension authors can focus on their logic.

Architecture reference: §17.2, §10.2.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from libscope.core.types import ExtensionManifest


class BaseExtension(ABC):
    """Abstract base class for LibScope extensions.

    Provides default no-op implementations for optional lifecycle methods.
    Extension authors override only what they need.

    Example::

        class MyExtension(BaseExtension):
            @property
            def manifest(self) -> ExtensionManifest:
                return ExtensionManifest(
                    name="my-extension",
                    version="0.1.0",
                    description="My extension",
                    author="Me",
                    license="MIT",
                    category="community",
                    capabilities=("observer",),
                    requires_libscope=">=0.1.0",
                )

            def on_load(self, context: Any) -> None:
                # Register capabilities here
                pass
    """

    @property
    @abstractmethod
    def manifest(self) -> ExtensionManifest:
        """Return the extension manifest."""
        ...

    def on_load(self, context: Any) -> None:
        """Called when the extension is loaded.

        Override to register capabilities, subscribe to events, etc.
        The context provides access to services, config, and the manifest.
        """

    def on_activate(self) -> None:
        """Called when the extension becomes active.

        Override to start background work or prepare resources.
        """

    def on_deactivate(self) -> None:
        """Called when the extension is temporarily deactivated.

        Override to pause work but keep resources.
        """

    def on_teardown(self) -> None:
        """Called during shutdown. Release ALL resources.

        This is always called, even after errors. Must not throw.
        """
