"""Tests for codebase_snapshot.infra."""

from pathlib import Path

from codebase_snapshot.infra import detect_conda_env, get_installed_versions, parse_pyproject


def test_parse_pyproject_fields(sample_project: Path) -> None:
    meta = parse_pyproject(sample_project)
    assert meta is not None
    assert meta.name == "my-package"
    assert meta.version == "1.0.0"
    assert meta.python_requires == ">=3.11"
    assert meta.build_backend == "hatchling.build"


def test_parse_pyproject_dependencies(sample_project: Path) -> None:
    meta = parse_pyproject(sample_project)
    assert meta is not None
    assert any("requests" in dep for dep in meta.dependencies)


def test_parse_pyproject_optional_deps(sample_project: Path) -> None:
    meta = parse_pyproject(sample_project)
    assert meta is not None
    assert "dev" in meta.optional_dependencies
    assert any("pytest" in dep for dep in meta.optional_dependencies["dev"])


def test_parse_pyproject_entry_points(sample_project: Path) -> None:
    meta = parse_pyproject(sample_project)
    assert meta is not None
    assert "my-tool" in meta.entry_points
    assert meta.entry_points["my-tool"] == "my_package.cli:main"


def test_parse_pyproject_missing(tmp_path: Path) -> None:
    result = parse_pyproject(tmp_path)
    assert result is None


def test_get_installed_versions_found() -> None:
    result = get_installed_versions(["pytest"])
    assert "pytest" in result
    assert result["pytest"] is not None


def test_get_installed_versions_not_found() -> None:
    result = get_installed_versions(["nonexistent_pkg_12345"])
    assert "nonexistent_pkg_12345" in result
    assert result["nonexistent_pkg_12345"] is None


def test_detect_conda_env_not_found(sample_project: Path) -> None:
    result = detect_conda_env(sample_project)
    assert result is None


def test_detect_conda_env_found(tmp_path: Path) -> None:
    (tmp_path / "environment.yml").write_text("name: test-env\ndependencies:\n  - python=3.11\n")
    result = detect_conda_env(tmp_path)
    assert result == "test-env"
