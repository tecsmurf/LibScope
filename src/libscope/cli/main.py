"""LibScope CLI — command-line entry point.

Uses argparse (stdlib) — no Click, Typer, or other external CLI deps.
CLI is Layer 4 (Interface). The actual commands live in libscope.cli.commands.

Architecture references: §32.1 (no runtime deps), §8.1 (Layer 4).
"""

from __future__ import annotations

import argparse
import sys

import libscope
from libscope.cli.commands.extensions import run_extensions
from libscope.cli.commands.scan import run_scan
from libscope.cli.commands.version import run_version


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="libscope",
        description="LibScope — observability and intelligence platform for Python dependencies.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # version
    subparsers.add_parser("version", help="Show LibScope version")

    # scan
    scan_parser = subparsers.add_parser("scan", help="Scan a project for dependency insights")
    scan_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project directory to scan (default: current directory)",
    )
    scan_parser.add_argument(
        "--safe-mode",
        action="store_true",
        help="Disable all extensions (core only)",
    )

    # extensions
    ext_parser = subparsers.add_parser("extensions", help="Manage extensions")
    ext_sub = ext_parser.add_subparsers(dest="ext_command", help="Extension commands")
    ext_sub.add_parser("list", help="List loaded extensions")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).

    Returns:
        Exit code (0 = success).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "version":
        return run_version()

    if args.command == "scan":
        return run_scan(args.path, safe_mode=args.safe_mode)

    if args.command == "extensions":
        if args.ext_command == "list":
            return run_extensions()
        parser.parse_args(["extensions", "--help"])
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
