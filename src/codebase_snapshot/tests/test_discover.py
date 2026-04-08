"""Tests for codebase_snapshot.discover."""

from pathlib import Path

import pytest

from codebase_snapshot.discover import build_directory_tree, discover_python_files, get_file_metadata


def test_discover_finds_all_py_files(sample_project: Path) -> None:
    files = discover_python_files(sample_project)
    names = {f.name for f in files}
    assert names == {"__init__.py", "core.py", "utils.py"}
    assert len(files) == 3


def test_discover_excludes_pycache(sample_project: Path) -> None:
    files = discover_python_files(sample_project)
    for f in files:
        assert "__pycache__" not in f.parts


def test_discover_excludes_git(sample_project: Path) -> None:
    files = discover_python_files(sample_project)
    for f in files:
        assert ".git" not in f.parts


def test_discover_excludes_venv_variants(sample_project: Path) -> None:
    venv_variant = sample_project / ".venv-workbooks"
    venv_variant.mkdir()
    (venv_variant / "ignored.py").write_text("print('ignore me')\n")

    files = discover_python_files(sample_project)

    assert all(".venv-workbooks" not in f.parts for f in files)


def test_discover_excludes_egg_info(sample_project: Path) -> None:
    egg_info = sample_project / "my_package.egg-info"
    egg_info.mkdir()
    (egg_info / "ignored.py").write_text("print('ignore me')\n")

    files = discover_python_files(sample_project)

    assert all("my_package.egg-info" not in f.parts for f in files)


def test_discover_custom_exclude(sample_project: Path) -> None:
    files = discover_python_files(sample_project, exclude=["utils*"])
    names = {f.name for f in files}
    assert "utils.py" not in names
    assert "__init__.py" in names
    assert "core.py" in names


def test_discover_nonexistent_root_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        discover_python_files(tmp_path / "does_not_exist")


def test_file_metadata_line_count(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    meta = get_file_metadata(core, sample_project)
    expected = len(core.read_text().splitlines())
    assert meta.line_count == expected


def test_file_metadata_relative_path(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    meta = get_file_metadata(core, sample_project)
    assert meta.relative_path == Path("src") / "my_package" / "core.py"
    assert not meta.relative_path.is_absolute()


def test_directory_tree_structure(sample_project: Path) -> None:
    tree = build_directory_tree(sample_project)
    assert "src" in tree
    assert "my_package" in tree
    assert "pyproject.toml" in tree
    assert "__pycache__" not in tree


def test_directory_tree_excludes_venv_variants(sample_project: Path) -> None:
    venv_variant = sample_project / ".venv-workbooks"
    venv_variant.mkdir()
    (venv_variant / "ignored.py").write_text("print('ignore me')\n")

    tree = build_directory_tree(sample_project)

    assert ".venv-workbooks" not in tree


def test_directory_tree_max_depth(sample_project: Path) -> None:
    tree = build_directory_tree(sample_project, max_depth=1)
    assert "src" in tree
    assert "my_package" not in tree
