"""Filesystem walking logic for dirsum."""

from __future__ import annotations

import fnmatch
from pathlib import Path

from .models import FileInfo, ScanResult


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
