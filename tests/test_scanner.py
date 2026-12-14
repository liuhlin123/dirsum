from pathlib import Path

import pytest

from dirsum.scanner import scan


def _tree(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "readme.md").write_text("hello", encoding="utf-8")
    (tmp_path / "app.py").write_text("print('hi')", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("x" * 100, encoding="utf-8")
    return tmp_path


def test_scan_counts_files_and_directories(tmp_path: Path) -> None:
    result = scan(_tree(tmp_path))
    assert result.file_count == 3
    assert result.directory_count == 1
    assert result.total_size > 0
    assert result.errors == []


def test_scan_groups_by_extension(tmp_path: Path) -> None:
    result = scan(_tree(tmp_path))
    stats = {stat.extension: stat for stat in result.by_extension()}
    assert stats[".md"].count == 1
    assert stats[".py"].count == 1
    assert stats[".txt"].total_size == 100


def test_scan_excludes_by_name(tmp_path: Path) -> None:
    result = scan(_tree(tmp_path), exclude=("*.md",))
    assert all("readme.md" not in item.path.name for item in result.files)
    assert result.file_count == 2


def test_scan_respects_min_size(tmp_path: Path) -> None:
    result = scan(_tree(tmp_path), min_size=50)
    assert result.file_count == 1
    assert result.files[0].path.name == "notes.txt"


def test_scan_largest_is_sorted(tmp_path: Path) -> None:
    result = scan(_tree(tmp_path))
    biggest = result.largest(2)
    assert biggest[0].size >= biggest[1].size


def test_scan_missing_path_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        scan(tmp_path / "does-not-exist")


def test_scan_file_path_raises(tmp_path: Path) -> None:
    target = _tree(tmp_path) / "app.py"
    with pytest.raises(NotADirectoryError):
        scan(target)
