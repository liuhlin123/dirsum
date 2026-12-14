import json

from dirsum.cli import main


def test_cli_default_scan(tmp_path, capsys) -> None:
    (tmp_path / "hello.txt").write_text("hello", encoding="utf-8")
    code = main([str(tmp_path)])
    assert code == 0
    assert "hello.txt" in capsys.readouterr().out


def test_cli_json_output(tmp_path, capsys) -> None:
    (tmp_path / "hello.txt").write_text("hello", encoding="utf-8")
    assert main([str(tmp_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["file_count"] == 1


def test_cli_excludes_files(tmp_path, capsys) -> None:
    (tmp_path / "keep.py").write_text("x", encoding="utf-8")
    (tmp_path / "skip.log").write_text("x", encoding="utf-8")
    assert main([str(tmp_path), "--json", "--exclude", "*.log"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["file_count"] == 1


def test_cli_missing_path_returns_error(tmp_path, capsys) -> None:
    code = main([str(tmp_path / "nope")])
    assert code == 2
    assert "error" in capsys.readouterr().err
