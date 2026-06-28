"""CLI scan command — runs the full lifecycle."""

from __future__ import annotations

import sys
from pathlib import Path

from libscope.core.lifecycle import LifecycleManager


def run_scan(path: str, safe_mode: bool = False) -> int:
    """Run a LibScope scan on the given path.

    Args:
        path: Project directory to scan.
        safe_mode: If True, disable all extensions.

    Returns:
        Exit code (0 = success).
    """
    target = Path(path).resolve()

    if not target.is_dir():
        print(f"Error: '{path}' is not a directory", file=sys.stderr)
        return 1

    cli_overrides = {}
    if safe_mode:
        cli_overrides["safe_mode"] = True

    manager = LifecycleManager()
    results = manager.run(
        target_path=target,
        cli_overrides=cli_overrides if cli_overrides else None,
    )

    # Print summary
    phases = results.get("phases_completed", [])
    events = results.get("events_emitted", 0)
    print(f"Scan complete: {len(phases)} phases, {events} events emitted")

    if "fatal_error" in results:
        print(f"Fatal error: {results['fatal_error']}", file=sys.stderr)
        return 1

    return 0
