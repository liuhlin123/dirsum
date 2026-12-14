import json

from dirsum.cli import main
from dirsum.models import FileInfo, ScanResult
from dirsum.report import format_json, format_table
from dirsum.scanner import find_duplicates, scan


def _make_result(tmp_path, files: dict[str, bytes]) -> ScanResult:
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return scan(tmp_path)


def test_finds_identical_files(tmp_path) -> None:
    result = _make_result(
        tmp_path,
        {"a.txt": b"hello world", "b.txt": b"hello world", "c.txt": b"different"},
    )
    groups, errors = find_duplicates(result)
    assert errors == []
    assert len(groups) == 1
    assert len(groups[0].files) == 2
    assert groups[0].size == 11
    assert groups[0].wasted_bytes == 11


def test_groups_separate_content_separately(tmp_path) -> None:
    result = _make_result(
        tmp_path,
        {
            "a1.txt": b"aaa",
            "a2.txt": b"aaa",
            "b1.txt": b"bbb",
            "b2.txt": b"bbb",
            "b3.txt": b"bbb",
        },
    )
    groups, _ = find_duplicates(result)
    assert len(groups) == 2
    assert sorted(len(g.files) for g in groups) == [2, 3]
    assert groups[0].wasted_bytes > groups[1].wasted_bytes


def test_nested_paths_are_detected(tmp_path) -> None:
    result = _make_result(
        tmp_path,
        {"one/data.bin": b"payload", "two/data.bin": b"payload"},
    )
    groups, _ = find_duplicates(result)
    assert len(groups) == 1
    assert {f.path.parent.name for f in groups[0].files} == {"one", "two"}


def test_no_duplicates(tmp_path) -> None:
    result = _make_result(tmp_path, {"a.txt": b"one", "b.txt": b"two"})
    groups, _ = find_duplicates(result)
    assert groups == []


def test_min_size_filter(tmp_path) -> None:
    result = _make_result(
        tmp_path,
        {"a.txt": b"xx", "b.txt": b"xx", "c.txt": b"longer content here" * 10},
    )
    groups, _ = find_duplicates(result, min_size=10)
    assert groups == []


def test_table_reports_reclaimable_space(tmp_path) -> None:
    result = _make_result(tmp_path, {"a.txt": b"same", "b.txt": b"same"})
    groups, _ = find_duplicates(result)
    text = format_table(result, duplicates=groups)
    assert "Duplicate files: 1 groups" in text
    assert "reclaimable" in text


def test_json_contains_duplicate_details(tmp_path) -> None:
    result = _make_result(tmp_path, {"a.txt": b"same", "b.txt": b"same"})
    groups, _ = find_duplicates(result)
    data = json.loads(format_json(result, duplicates=groups))
    assert data["reclaimable_bytes"] == 4
    assert len(data["duplicates"]) == 1
    assert len(data["duplicates"][0]["files"]) == 2
    assert len(data["duplicates"][0]["sha256"]) == 64


def test_cli_duplicates_flag(tmp_path, capsys) -> None:
    (tmp_path / "a.txt").write_bytes(b"identical")
    (tmp_path / "b.txt").write_bytes(b"identical")
    assert main([str(tmp_path), "--duplicates", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["reclaimable_bytes"] == 9
