"""Command line interface for dirsum."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .report import format_json, format_table
from .scanner import find_duplicates, scan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dirsum",
        description="Summarize a directory by file type, size and largest files.",
    )
    parser.add_argument("path", nargs="?", default=".", help="directory to scan (default: .)")
    parser.add_argument(
        "--top", type=int, default=5, metavar="N", help="show the N largest files (default: 5)"
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GLOB",
        help="exclude matching names or paths; repeatable",
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=0,
        metavar="BYTES",
        help="ignore files smaller than this many bytes",
    )
    parser.add_argument(
        "--duplicates",
        action="store_true",
        help="detect files with identical content and show reclaimable space",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument("--version", action="version", version=f"dirsum {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = scan(
            args.path,
            exclude=tuple(args.exclude),
            min_size=args.min_size,
        )
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(f"dirsum: error: {exc}", file=sys.stderr)
        return 2

    groups: list = []
    if args.duplicates:
        groups, dup_errors = find_duplicates(result)
        result.errors.extend(dup_errors)

    if args.json:
        output = format_json(result, top=args.top, duplicates=groups if args.duplicates else None)
    else:
        output = format_table(result, top=args.top, duplicates=groups if args.duplicates else None)
    print(output)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
