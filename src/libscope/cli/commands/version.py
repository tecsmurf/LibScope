"""CLI version command."""

from __future__ import annotations

import libscope


def run_version() -> int:
    """Print LibScope version and exit."""
    print(f"libscope {libscope.__version__}")
    return 0
