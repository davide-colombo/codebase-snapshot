"""Tests for codebase_snapshot.cli."""

from pathlib import Path

import pytest

from codebase_snapshot.cli import main


def test_cli_end_to_end(sample_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out_dir = tmp_path / "out"
    monkeypatch.setattr("sys.argv", ["codebase-snapshot", str(sample_project), "--output", str(out_dir)])
    main()
    assert (out_dir / "infrastructure.md").exists()
    assert (out_dir / "code-snapshot.md").exists()


def test_cli_no_infra_flag(sample_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out_dir = tmp_path / "out"
    monkeypatch.setattr(
        "sys.argv",
        ["codebase-snapshot", str(sample_project), "--output", str(out_dir), "--no-infra"],
    )
    main()
    assert not (out_dir / "infrastructure.md").exists()
    assert (out_dir / "code-snapshot.md").exists()


def test_cli_no_code_flag(sample_project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out_dir = tmp_path / "out"
    monkeypatch.setattr(
        "sys.argv",
        ["codebase-snapshot", str(sample_project), "--output", str(out_dir), "--no-code"],
    )
    main()
    assert (out_dir / "infrastructure.md").exists()
    assert not (out_dir / "code-snapshot.md").exists()


def test_cli_nonexistent_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "does_not_exist"
    out_dir = tmp_path / "out"
    monkeypatch.setattr("sys.argv", ["codebase-snapshot", str(fake), "--output", str(out_dir)])
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 1
