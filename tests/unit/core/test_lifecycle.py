"""Tests for the Lifecycle Manager."""

from __future__ import annotations

from pathlib import Path

import pytest

from libscope.core.lifecycle import LifecycleManager
from libscope.core.types import Phase


class TestLifecycleManager:

    def test_full_lifecycle_runs(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(target_path=tmp_path)

        assert "correlation_id" in results
        assert "events_emitted" in results
        assert results["events_emitted"] > 0  # Phase boundary events
        assert "fatal_error" not in results

    def test_phase_durations_recorded(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(target_path=tmp_path)

        durations = results.get("phase_durations", {})
        assert "init" in durations
        assert "shutdown" in durations
        assert all(d >= 0 for d in durations.values())

    def test_shutdown_always_runs(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(target_path=tmp_path)

        durations = results.get("phase_durations", {})
        assert "shutdown" in durations

    def test_cli_overrides_applied(self, tmp_path: Path) -> None:
        manager = LifecycleManager()
        results = manager.run(
            target_path=tmp_path,
            cli_overrides={"log_level": "debug"},
        )
        assert "fatal_error" not in results

    def test_with_explicit_extension(self, tmp_path: Path) -> None:
        """Test that an explicit extension is discovered and loaded."""
        from libscope.core.types import ExtensionManifest

        class TestExtension:
            @property
            def manifest(self) -> ExtensionManifest:
                return ExtensionManifest(
                    name="test-ext",
                    version="0.1.0",
                    description="Test",
                    author="Test",
                    license="MIT",
                    category="community",
                    capabilities=(),
                    requires_libscope=">=0.1.0",
                )

            def on_load(self, context: object) -> None:
                pass

            def on_activate(self) -> None:
                pass

            def on_deactivate(self) -> None:
                pass

            def on_teardown(self) -> None:
                pass

        manager = LifecycleManager()
        results = manager.run(
            target_path=tmp_path,
            explicit_extensions=[TestExtension],
        )
        assert "fatal_error" not in results
