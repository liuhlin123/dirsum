"""Output formatters for scan results."""

from __future__ import annotations

import csv
import io
import json

from .models import DuplicateGroup, ScanResult


def _human_size(num: int) -> str:
    """Render a byte count in a compact, human-friendly unit."""
    value = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(value) < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"  # pragma: no cover


def format_table(
    result: ScanResult,
    *,
    top: int = 5,
    duplicates: list[DuplicateGroup] | None = None,
) -> str:
    """Render a scan result as a plain-text report."""
    lines = [
        f"Directory : {result.root}",
        f"Files     : {result.file_count:,}",
        f"Folders   : {result.directory_count:,}",
        f"Total size: {_human_size(result.total_size)}",
        "",
        "By extension (largest first):",
    ]

    stats = result.by_extension()
    if not stats:
        lines.append("  (no files)")
    else:
        width = max(len(stat.extension) for stat in stats)
        for stat in stats:
            share = stat.total_size / result.total_size if result.total_size else 0
            lines.append(
                f"  {stat.extension:<{width}}  {stat.count:>6,} files  "
                f"{_human_size(stat.total_size):>10}  {share:>5.1%}"
            )

    biggest = result.largest(top)
    if biggest:
        lines += ["", f"Top {len(biggest)} largest files:"]
        for item in biggest:
            lines.append(f"  {_human_size(item.size):>10}  {item.path.relative_to(result.root)}")

    if duplicates:
        reclaimable = sum(group.wasted_bytes for group in duplicates)
        lines += [
            "",
            f"Duplicate files: {len(duplicates)} groups, {_human_size(reclaimable)} reclaimable:",
        ]
        for group in duplicates:
            lines.append(
                f"  {_human_size(group.size)} x {len(group.files)}  "
                f"sha256:{group.digest[:12]}  "
                f"{', '.join(str(f.path.relative_to(result.root)) for f in group.files[:3])}"
            )

    if result.errors:
        lines += ["", f"Warnings ({len(result.errors)}):"]
        lines += [f"  {err}" for err in result.errors[:5]]

    return "\n".join(lines)


def format_json(
    result: ScanResult,
    *,
    top: int = 5,
    duplicates: list[DuplicateGroup] | None = None,
) -> str:
    """Render a scan result as JSON."""
    payload = {
        "root": str(result.root),
        "file_count": result.file_count,
        "directory_count": result.directory_count,
        "total_size": result.total_size,
        "by_extension": [
            {
                "extension": stat.extension,
                "count": stat.count,
                "total_size": stat.total_size,
                "average_size": round(stat.average_size, 2),
            }
            for stat in result.by_extension()
        ],
        "largest_files": [
            {"path": str(item.path.relative_to(result.root)), "size": item.size}
            for item in result.largest(top)
        ],
        "errors": result.errors,
    }
    if duplicates is not None:
        payload["duplicates"] = [
            {
                "sha256": group.digest,
                "size": group.size,
                "wasted_bytes": group.wasted_bytes,
                "files": [str(f.path.relative_to(result.root)) for f in group.files],
            }
            for group in duplicates
        ]
        payload["reclaimable_bytes"] = sum(group.wasted_bytes for group in duplicates)
    return json.dumps(payload, indent=2, ensure_ascii=False)


def format_csv(
    result: ScanResult,
    *,
    duplicates: list[DuplicateGroup] | None = None,
) -> str:
    """Render one row per file, suitable for spreadsheets."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")

    header = ["path", "extension", "size_bytes", "size_human"]
    if duplicates is not None:
        header += ["sha256", "duplicate_group"]
    writer.writerow(header)

    group_of: dict[str, tuple[int, str]] = {}
    if duplicates:
        for index, group in enumerate(duplicates, start=1):
            for item in group.files:
                group_of[str(item.path)] = (index, group.digest)

    for item in sorted(result.files, key=lambda f: str(f.path)):
        row = [
            str(item.path.relative_to(result.root)),
            item.extension,
            item.size,
            _human_size(item.size),
        ]
        if duplicates is not None:
            info = group_of.get(str(item.path))
            row += [info[1] if info else "", info[0] if info else ""]
        writer.writerow(row)

    return buffer.getvalue()
