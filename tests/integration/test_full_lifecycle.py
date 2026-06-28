"""Integration test — full lifecycle with a test extension."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from libscope.core.contexts import ExtensionContext, ObservationContext
from libscope.core.lifecycle import LifecycleManager
from libscope.core.types import ExtensionManifest
from libscope.events.artifact import ArtifactDiscoveredEvent


class _TestObserver:
    """A minimal observer for integration testing."""

    @property
    def name(self) -> str:
        return "test-observer"

    @property
    def description(self) -> str:
        return "Emits a test artifact event"

    def observe(self, context: ObservationContext) -> None:
        context.event_bus.emit(ArtifactDiscoveredEvent(
            source="test-observer",
            artifact_name="test-package",
            artifact_version="1.0.0",
            correlation_id=context.correlation_id,
        ))


class _TestExtension:
    """A minimal extension that registers an observer."""

    @property
    def manifest(self) -> ExtensionManifest:
        return ExtensionManifest(
            name="test-integration-ext",
            version="0.1.0",
            description="Integration test extension",
            author="Test",
            license="MIT",
            category="community",
            capabilities=("observer",),
            requires_libscope=">=0.1.0",
        )

    def on_load(self, context: Any) -> None:
        cap_reg = context.services.get_capability_registry()
        cap_reg.register("observer", "test-observer", _TestObserver(), "test-integration-ext")

    def on_activate(self) -> None:
        pass

    def on_deactivate(self) -> None:
        pass

    def on_teardown(self) -> None:
        pass


class TestFullLifecycle:
    """Integration: INIT → SHUTDOWN with a real extension."""

    def test_extension_loads_and_observer_runs(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(
            target_path=tmp_path,
            explicit_extensions=[_TestExtension],
        )

        assert "fatal_error" not in results
        assert results["events_emitted"] > 0

        durations = results.get("phase_durations", {})
        assert "init" in durations
        assert "observe" in durations
        assert "shutdown" in durations

    def test_no_extensions_still_completes(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(target_path=tmp_path)

        assert "fatal_error" not in results
        durations = results.get("phase_durations", {})
        assert "shutdown" in durations

    def test_failing_extension_doesnt_crash(self, tmp_path: Path) -> None:
        class BadExtension:
            @property
            def manifest(self) -> ExtensionManifest:
                return ExtensionManifest(
                    name="bad-ext", version="0.1.0", description="Fails",
                    author="Test", license="MIT", category="community",
                    capabilities=(), requires_libscope=">=0.1.0",
                )

            def on_load(self, context: Any) -> None:
                raise RuntimeError("Intentional failure")

            def on_activate(self) -> None:
                pass

            def on_deactivate(self) -> None:
                pass

            def on_teardown(self) -> None:
                pass

        manager = LifecycleManager()
        results = manager.run(
            target_path=tmp_path,
            explicit_extensions=[BadExtension],
        )

        # Framework should continue despite the failing extension
        assert "fatal_error" not in results
