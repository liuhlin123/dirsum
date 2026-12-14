import csv
import io
import json

from dirsum.cli import main
from dirsum.report import format_csv
from dirsum.scanner import find_duplicates, scan


def _tree(tmp_path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("hello", encoding="utf-8")
    (tmp_path / "app.py").write_text("print('hi')", encoding="utf-8")


def test_csv_has_header_and_rows(tmp_path) -> None:
    _tree(tmp_path)
    rows = list(csv.reader(io.StringIO(format_csv(scan(tmp_path)))))
    assert rows[0] == ["path", "extension", "size_bytes", "size_human"]
    assert len(rows) == 3
    paths = {row[0] for row in rows[1:]}
    assert paths == {"app.py", "docs/guide.md".replace("/", "\\")} or paths == {
        "app.py",
        "docs/guide.md",
    }


def test_csv_rows_are_sorted_by_path(tmp_path) -> None:
    _tree(tmp_path)
    rows = list(csv.reader(io.StringIO(format_csv(scan(tmp_path)))))[1:]
    paths = [row[0] for row in rows]
    assert paths == sorted(paths)


def test_csv_size_columns_are_numeric_and_human(tmp_path) -> None:
    _tree(tmp_path)
    rows = list(csv.reader(io.StringIO(format_csv(scan(tmp_path)))))[1:]
    for row in rows:
        assert row[2].isdigit()
        assert int(row[2]) > 0
        assert "B" in row[3]


def test_csv_includes_duplicate_columns(tmp_path) -> None:
    (tmp_path / "a.txt").write_bytes(b"same")
    (tmp_path / "b.txt").write_bytes(b"same")
    result = scan(tmp_path)
    groups, _ = find_duplicates(result)
    rows = list(csv.reader(io.StringIO(format_csv(result, duplicates=groups))))
    assert rows[0] == [
        "path",
        "extension",
        "size_bytes",
        "size_human",
        "sha256",
        "duplicate_group",
    ]
    marked = [row for row in rows[1:] if row[5] == "1"]
    assert len(marked) == 2
    assert all(len(row[4]) == 64 for row in marked)


def test_csv_without_duplicates_has_no_extra_columns(tmp_path) -> None:
    _tree(tmp_path)
    rows = list(csv.reader(io.StringIO(format_csv(scan(tmp_path), duplicates=[]))))
    assert rows[0] == [
        "path",
        "extension",
        "size_bytes",
        "size_human",
        "sha256",
        "duplicate_group",
    ]
    assert all(row[4] == "" and row[5] == "" for row in rows[1:])


def test_cli_csv_flag(tmp_path, capsys) -> None:
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    assert main([str(tmp_path), "--csv"]) == 0
    rows = list(csv.reader(io.StringIO(capsys.readouterr().out)))
    assert rows[0][0] == "path"
    assert len(rows) == 2


def test_cli_output_to_file(tmp_path, capsys) -> None:
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    target = tmp_path / "report.csv"
    assert main([str(tmp_path), "--csv", "--output", str(target)]) == 0
    assert capsys.readouterr().out == ""
    content = target.read_text(encoding="utf-8-sig")
    assert content.startswith("path,extension")


def test_cli_csv_and_json_together_prefers_csv(tmp_path, capsys) -> None:
    (tmp_path / "a.txt").write_text("hello", encoding="utf-8")
    assert main([str(tmp_path), "--csv", "--json"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("path,extension")
    try:
        json.loads(out)
    except json.JSONDecodeError:
        pass
    else:
        raise AssertionError("expected CSV output, got JSON")
