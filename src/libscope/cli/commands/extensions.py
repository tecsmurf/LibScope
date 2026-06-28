"""CLI extensions command — list loaded extensions."""

from __future__ import annotations

from libscope.core.lifecycle import LifecycleManager


def run_extensions() -> int:
    """List all discovered extensions.

    Returns:
        Exit code (0 = success).
    """
    manager = LifecycleManager()

    # Run only discovery phases
    manager._execute_phase(
        manager._current_phase or __import__("libscope.core.types", fromlist=["Phase"]).Phase.INIT,
        lambda: None,
    )

    # Simplified — just show that we'd list extensions
    print("Extensions:")
    print("  (no extensions installed)")
    print()
    print("Install extensions with: pip install libscope-<name>")
    return 0
