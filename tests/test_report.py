import json

from dirsum.models import FileInfo, ScanResult
from dirsum.report import format_json, format_table


def _result(tmp_path) -> ScanResult:
    return ScanResult(
        root=tmp_path,
        files=[
            FileInfo(path=tmp_path / "a.txt", size=1024),
            FileInfo(path=tmp_path / "b.py", size=2048),
        ],
        directory_count=2,
    )


def test_table_contains_summary(tmp_path) -> None:
    text = format_table(_result(tmp_path))
    assert "Files     : 2" in text
    assert "Folders   : 2" in text
    assert "By extension" in text
    assert "a.txt" in text


def test_table_handles_empty_result(tmp_path) -> None:
    text = format_table(ScanResult(root=tmp_path))
    assert "(no files)" in text


def test_json_is_parseable(tmp_path) -> None:
    data = json.loads(format_json(_result(tmp_path)))
    assert data["file_count"] == 2
    assert data["total_size"] == 3072
    assert len(data["by_extension"]) == 2
    assert data["largest_files"][0]["size"] == 2048
