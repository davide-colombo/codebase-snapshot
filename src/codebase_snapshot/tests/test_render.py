"""Tests for codebase_snapshot.render."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from codebase_snapshot.models import FileMetadata, FunctionInfo, ModuleSnapshot, ProjectMeta
from codebase_snapshot.render import render_code_snapshot, render_infrastructure


@pytest.fixture
def sample_meta() -> ProjectMeta:
    return ProjectMeta(
        name="my-package",
        version="1.0.0",
        description="A test package.",
        python_requires=">=3.11",
        build_backend="hatchling.build",
        dependencies=["requests>=2.0"],
        optional_dependencies={"dev": ["pytest>=8.0"]},
        entry_points={"my-tool": "my_package.cli:main"},
    )


@pytest.fixture
def sample_file_meta() -> FileMetadata:
    return FileMetadata(
        relative_path=Path("src/my_package/core.py"),
        last_modified=datetime(2024, 1, 1, 12, 0, tzinfo=UTC),
        size_bytes=500,
        line_count=40,
    )


@pytest.fixture
def sample_snapshot() -> ModuleSnapshot:
    return ModuleSnapshot(
        docstring_first_paragraph="Core processing module.",
        functions=[
            FunctionInfo(
                name="process_data",
                signature="(items: list[str], threshold: int = 10) -> dict[str, int]",
                docstring_first_line="Process a list of items and return counts.",
            ),
        ],
    )


def test_render_infrastructure_creates_file(sample_meta: ProjectMeta, tmp_path: Path) -> None:
    out = tmp_path / "infrastructure.md"
    render_infrastructure(sample_meta, "root\n└── src", None, {}, out)
    assert out.exists()
    assert out.stat().st_size > 0


def test_render_infrastructure_contains_metadata(sample_meta: ProjectMeta, tmp_path: Path) -> None:
    out = tmp_path / "infrastructure.md"
    render_infrastructure(sample_meta, "root", None, {}, out)
    content = out.read_text()
    assert "my-package" in content
    assert "1.0.0" in content
    assert ">=3.11" in content


def test_render_infrastructure_no_pyproject(tmp_path: Path) -> None:
    out = tmp_path / "infrastructure.md"
    render_infrastructure(None, "root\n└── src", None, {}, out)
    content = out.read_text()
    assert out.exists()
    assert "No pyproject.toml" in content
    assert "root" in content


def test_render_code_snapshot_creates_file(
    sample_file_meta: FileMetadata,
    sample_snapshot: ModuleSnapshot,
    tmp_path: Path,
) -> None:
    out = tmp_path / "code-snapshot.md"
    render_code_snapshot([(sample_file_meta, sample_snapshot)], out)
    assert out.exists()
    assert out.stat().st_size > 0


def test_render_code_snapshot_contains_function(
    sample_file_meta: FileMetadata,
    sample_snapshot: ModuleSnapshot,
    tmp_path: Path,
) -> None:
    out = tmp_path / "code-snapshot.md"
    render_code_snapshot([(sample_file_meta, sample_snapshot)], out)
    content = out.read_text()
    assert "process_data" in content
    assert "list[str]" in content


def test_render_code_snapshot_omits_empty_sections(
    sample_file_meta: FileMetadata,
    tmp_path: Path,
) -> None:
    snapshot = ModuleSnapshot(docstring_first_paragraph="A module.", functions=[])
    out = tmp_path / "code-snapshot.md"
    render_code_snapshot([(sample_file_meta, snapshot)], out)
    content = out.read_text()
    assert "### Functions" not in content


def test_render_code_snapshot_sorted_by_path(tmp_path: Path) -> None:
    def _make(rel: str) -> tuple[FileMetadata, ModuleSnapshot]:
        meta = FileMetadata(
            relative_path=Path(rel),
            last_modified=datetime(2024, 1, 1, tzinfo=UTC),
            size_bytes=10,
            line_count=1,
        )
        return meta, ModuleSnapshot(docstring_first_paragraph=None)

    out = tmp_path / "code-snapshot.md"
    render_code_snapshot([_make("z_module.py"), _make("a_module.py")], out)
    content = out.read_text()
    assert content.index("a_module.py") < content.index("z_module.py")
