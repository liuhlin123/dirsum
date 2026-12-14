"""Data structures shared by the scanner and the reporters."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FileInfo:
    """A single file discovered during a scan."""

    path: Path
    size: int

    @property
    def extension(self) -> str:
        """Lower-cased extension including the leading dot, or ``<none>``."""
        return self.path.suffix.lower() or "<none>"


@dataclass
class ExtensionStat:
    """Aggregated statistics for one file extension."""

    extension: str
    count: int = 0
    total_size: int = 0

    @property
    def average_size(self) -> float:
        return self.total_size / self.count if self.count else 0.0


@dataclass
class DuplicateGroup:
    """Two or more files with identical content."""

    digest: str
    files: list[FileInfo]

    @property
    def size(self) -> int:
        """Size of each individual file in the group."""
        return self.files[0].size if self.files else 0

    @property
    def wasted_bytes(self) -> int:
        """Bytes that could be freed by keeping only one copy."""
        return self.size * (len(self.files) - 1)


@dataclass
class ScanResult:
    """Everything the scanner learned about a directory."""

    root: Path
    files: list[FileInfo] = field(default_factory=list)
    directory_count: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def total_size(self) -> int:
        return sum(item.size for item in self.files)

    @property
    def file_count(self) -> int:
        return len(self.files)

    def by_extension(self) -> list[ExtensionStat]:
        """Group files by extension, sorted by total size descending."""
        stats: dict[str, ExtensionStat] = {}
        for item in self.files:
            ext = item.extension
            stat = stats.setdefault(ext, ExtensionStat(extension=ext))
            stat.count += 1
            stat.total_size += item.size
        return sorted(stats.values(), key=lambda s: s.total_size, reverse=True)

    def largest(self, limit: int = 5) -> list[FileInfo]:
        """Return the biggest files, largest first."""
        ordered = sorted(self.files, key=lambda f: f.size, reverse=True)
        return ordered[:limit]
