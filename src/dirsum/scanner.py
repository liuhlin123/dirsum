"""Filesystem walking logic for dirsum."""

from __future__ import annotations

import fnmatch
import hashlib
from collections import defaultdict
from pathlib import Path

from .models import DuplicateGroup, FileInfo, ScanResult


def _is_excluded(relative: Path, patterns: tuple[str, ...]) -> bool:
    """Check a relative path against a set of glob-style exclusion patterns."""
    parts = relative.parts
    for pattern in patterns:
        if fnmatch.fnmatch(relative.as_posix(), pattern):
            return True
        if any(fnmatch.fnmatch(part, pattern) for part in parts):
            return True
    return False


def scan(
    root: str | Path,
    *,
    exclude: tuple[str, ...] = (),
    min_size: int = 0,
) -> ScanResult:
    """Walk ``root`` and collect file metadata.

    Unreadable entries are recorded in ``ScanResult.errors`` instead of
    aborting the whole scan.
    """
    base = Path(root).expanduser().resolve()
    if not base.exists():
        raise FileNotFoundError(f"path does not exist: {base}")
    if not base.is_dir():
        raise NotADirectoryError(f"path is not a directory: {base}")

    result = ScanResult(root=base)

    for current, dirnames, filenames in base.walk():
        current_rel = current.relative_to(base)
        kept_dirs = []
        for name in dirnames:
            rel = current_rel / name
            if _is_excluded(rel, exclude):
                continue
            kept_dirs.append(name)
        dirnames[:] = kept_dirs
        result.directory_count += len(kept_dirs)

        for name in filenames:
            rel = current_rel / name
            if _is_excluded(rel, exclude):
                continue
            path = current / name
            try:
                size = path.stat().st_size
            except OSError as exc:
                result.errors.append(f"{path}: {exc}")
                continue
            if size < min_size:
                continue
            result.files.append(FileInfo(path=path, size=size))

    return result


_CHUNK_SIZE = 1024 * 1024


def _digest(path: Path) -> str:
    """Stream a file through SHA-256 without loading it all into memory."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def find_duplicates(
    result: ScanResult,
    *,
    min_size: int = 1,
) -> tuple[list[DuplicateGroup], list[str]]:
    """Find files with identical content among the scanned files.

    Files are first bucketed by size; only buckets with two or more members
    are hashed. Returns the duplicate groups plus any read errors.
    """
    buckets: dict[int, list[FileInfo]] = defaultdict(list)
    for item in result.files:
        if item.size < min_size:
            continue
        buckets[item.size].append(item)

    by_hash: dict[tuple[int, str], list[FileInfo]] = defaultdict(list)
    errors: list[str] = []
    for size, candidates in buckets.items():
        if len(candidates) < 2:
            continue
        for item in candidates:
            try:
                digest = _digest(item.path)
            except OSError as exc:
                errors.append(f"{item.path}: {exc}")
                continue
            by_hash[(size, digest)].append(item)

    groups = [
        DuplicateGroup(digest=digest, files=sorted(group, key=lambda f: str(f.path)))
        for (_size, digest), group in by_hash.items()
        if len(group) > 1
    ]
    groups.sort(key=lambda g: g.wasted_bytes, reverse=True)
    return groups, errors
