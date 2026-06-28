"""Shared test fixtures for LibScope."""

from __future__ import annotations

import pytest

from libscope.core.event_bus import EventBus
from libscope.core.registries import CapabilityRegistry, ExtensionRegistry, ServiceRegistry
from libscope.core.schemas import EventSchemaRegistry
from libscope.core.types import ExtensionManifest
from libscope.events.base import Event


@pytest.fixture
def event_bus() -> EventBus:
    """Fresh EventBus for each test."""
    return EventBus()


@pytest.fixture
def extension_registry() -> ExtensionRegistry:
    """Fresh ExtensionRegistry for each test."""
    return ExtensionRegistry()


@pytest.fixture
def capability_registry() -> CapabilityRegistry:
    """Fresh CapabilityRegistry for each test."""
    return CapabilityRegistry()


@pytest.fixture
def service_registry() -> ServiceRegistry:
    """Fresh ServiceRegistry for each test."""
    return ServiceRegistry()


@pytest.fixture
def schema_registry() -> EventSchemaRegistry:
    """Fresh EventSchemaRegistry for each test."""
    return EventSchemaRegistry()


@pytest.fixture
def sample_manifest() -> ExtensionManifest:
    """A sample extension manifest for testing."""
    return ExtensionManifest(
        name="test-extension",
        version="1.0.0",
        description="A test extension",
        author="Test Author",
        license="MIT",
        category="community",
        capabilities=("observer",),
        requires_libscope=">=0.1.0",
    )


@pytest.fixture
def sample_event() -> Event:
    """A sample event for testing."""
    return Event(
        event_type="artifact.dependency.discovered",
        source="test",
    )
