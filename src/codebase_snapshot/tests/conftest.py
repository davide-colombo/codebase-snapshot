"""Shared pytest fixtures for codebase_snapshot tests."""

from pathlib import Path

import pytest

_PYPROJECT_TOML = """\
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-package"
version = "1.0.0"
description = "A sample package for testing."
requires-python = ">=3.11"
dependencies = ["requests>=2.0"]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[project.scripts]
my-tool = "my_package.cli:main"
"""

_INIT_PY = '''\
"""My package initialisation."""

__version__ = "1.0.0"
'''

_CORE_PY = '''\
"""Core processing module for my_package."""

from dataclasses import dataclass


MAX_RETRIES = 5


@dataclass
class Config:
    """Configuration object."""

    name: str
    value: int = 0


def process_data(items: list[str], threshold: int = 10) -> dict[str, int]:
    """Process a list of items and return counts.

    Args:
        items: List of string items to process.
        threshold: Maximum threshold value.

    Returns:
        Dictionary mapping items to counts.
    """
    return {item: len(item) for item in items}


def _helper() -> None:
    """Private helper function."""
'''

_UTILS_PY = '''\
"""Utility functions for my_package."""


def format_output(data: dict) -> str:
    """Format output data as a string.

    Args:
        data: Data dictionary to format.

    Returns:
        Formatted string representation.
    """
    return str(data)
'''


@pytest.fixture
def sample_project(tmp_path: Path) -> Path:
    """Create a minimal Python project tree for testing."""
    (tmp_path / "pyproject.toml").write_text(_PYPROJECT_TOML)

    pkg = tmp_path / "src" / "my_package"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(_INIT_PY)
    (pkg / "core.py").write_text(_CORE_PY)
    (pkg / "utils.py").write_text(_UTILS_PY)

    # Excluded directories: __pycache__ with both a .pyc and a .py file
    pycache = pkg / "__pycache__"
    pycache.mkdir()
    (pycache / "core.cpython-311.pyc").write_bytes(b"dummy pyc")
    (pycache / "core.cpython-311.py").write_text("# cached module\n")

    # Excluded directory: .git with a Python file inside
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "hook.py").write_text("# git hook\n")

    return tmp_path


@pytest.fixture
def empty_project(tmp_path: Path) -> Path:
    """Create a project directory with only a pyproject.toml and no Python files."""
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "empty"\nversion = "0.0.1"\n')
    return tmp_path
