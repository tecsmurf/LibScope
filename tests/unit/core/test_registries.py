"""Tests for the Triple Registry — Extension, Capability, and Service."""

from __future__ import annotations

import pytest

from libscope.core.errors import FrameworkError
from libscope.core.registries import CapabilityRegistry, ExtensionRegistry, ServiceRegistry
from libscope.core.types import ExtensionManifest, ExtensionState


class TestExtensionRegistry:

    def test_register_and_get(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        info = extension_registry.get(sample_manifest.name)
        assert info is not None
        assert info.manifest.name == "test-extension"
        assert info.state == ExtensionState.DISCOVERED

    def test_get_nonexistent(self, extension_registry: ExtensionRegistry) -> None:
        assert extension_registry.get("nonexistent") is None

    def test_get_all(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        all_ext = extension_registry.get_all()
        assert len(all_ext) == 1
        assert "test-extension" in all_ext

    def test_get_by_category(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        community = extension_registry.get_by_category("community")
        assert len(community) == 1
        assert extension_registry.get_by_category("official") == []

    def test_is_loaded(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        assert not extension_registry.is_loaded("test-extension")

        extension_registry.update_state("test-extension", ExtensionState.LOADED)
        assert extension_registry.is_loaded("test-extension")

    def test_update_state(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        extension_registry.update_state("test-extension", ExtensionState.ACTIVE)
        info = extension_registry.get("test-extension")
        assert info is not None
        assert info.state == ExtensionState.ACTIVE

    def test_update_state_nonexistent_raises(self, extension_registry: ExtensionRegistry) -> None:
        with pytest.raises(FrameworkError):
            extension_registry.update_state("nonexistent", ExtensionState.ACTIVE)

    def test_mark_failed(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        extension_registry.mark_failed("test-extension", "boom")
        info = extension_registry.get("test-extension")
        assert info is not None
        assert info.state == ExtensionState.FAILED
        assert info.error == "boom"

    def test_get_by_state(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        discovered = extension_registry.get_by_state(ExtensionState.DISCOVERED)
        assert len(discovered) == 1

    def test_clear(self, extension_registry: ExtensionRegistry, sample_manifest: ExtensionManifest) -> None:
        extension_registry.register(sample_manifest)
        extension_registry.clear()
        assert extension_registry.get_all() == {}


class TestCapabilityRegistry:

    def test_register_and_get(self, capability_registry: CapabilityRegistry) -> None:
        observer = object()
        capability_registry.register("observer", "artifact", observer, "test-ext")
        assert capability_registry.get("observer", "artifact") is observer

    def test_get_nonexistent(self, capability_registry: CapabilityRegistry) -> None:
        assert capability_registry.get("observer", "nonexistent") is None

    def test_get_all_by_type(self, capability_registry: CapabilityRegistry) -> None:
        obs1, obs2 = object(), object()
        capability_registry.register("observer", "artifact", obs1, "ext-a")
        capability_registry.register("observer", "import", obs2, "ext-b")
        capability_registry.register("analyzer", "dep", object(), "ext-c")

        observers = capability_registry.get_all("observer")
        assert len(observers) == 2
        assert "artifact" in observers
        assert "import" in observers

    def test_get_by_extension(self, capability_registry: CapabilityRegistry) -> None:
        capability_registry.register("observer", "a", object(), "my-ext")
        capability_registry.register("analyzer", "b", object(), "my-ext")
        capability_registry.register("observer", "c", object(), "other-ext")

        caps = capability_registry.get_by_extension("my-ext")
        assert len(caps) == 2

    def test_has(self, capability_registry: CapabilityRegistry) -> None:
        capability_registry.register("observer", "test", object(), "ext")
        assert capability_registry.has("observer", "test")
        assert not capability_registry.has("observer", "nonexistent")

    def test_clear(self, capability_registry: CapabilityRegistry) -> None:
        capability_registry.register("observer", "test", object(), "ext")
        capability_registry.clear()
        assert not capability_registry.has("observer", "test")


class TestServiceRegistry:

    def test_register_and_get(self, service_registry: ServiceRegistry) -> None:
        service = {"key": "value"}
        service_registry.register("my_service", service)
        assert service_registry.get("my_service") is service

    def test_get_nonexistent_raises(self, service_registry: ServiceRegistry) -> None:
        with pytest.raises(FrameworkError):
            service_registry.get("nonexistent")

    def test_get_typed(self, service_registry: ServiceRegistry) -> None:
        service_registry.register("config", {"a": 1})
        result = service_registry.get_typed("config", dict)
        assert result == {"a": 1}

    def test_get_typed_wrong_type_raises(self, service_registry: ServiceRegistry) -> None:
        service_registry.register("config", {"a": 1})
        with pytest.raises(FrameworkError):
            service_registry.get_typed("config", list)

    def test_has(self, service_registry: ServiceRegistry) -> None:
        service_registry.register("svc", object())
        assert service_registry.has("svc")
        assert not service_registry.has("nonexistent")

    def test_get_all_names(self, service_registry: ServiceRegistry) -> None:
        service_registry.register("a", object())
        service_registry.register("b", object())
        names = service_registry.get_all_names()
        assert "a" in names
        assert "b" in names

    def test_clear(self, service_registry: ServiceRegistry) -> None:
        service_registry.register("svc", object())
        service_registry.clear()
        assert not service_registry.has("svc")
