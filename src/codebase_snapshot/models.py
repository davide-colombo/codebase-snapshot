"""Data models for codebase snapshot extraction."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class FileMetadata:
    """Filesystem metadata for a single discovered file."""

    relative_path: Path
    last_modified: datetime
    size_bytes: int
    line_count: int


@dataclass(frozen=True)
class FunctionInfo:
    """Extracted metadata for a single function or method definition."""

    name: str
    signature: str
    docstring_first_line: str | None = None


@dataclass(frozen=True)
class DataclassFieldInfo:
    """A single field in a dataclass."""

    name: str
    annotation: str
    has_default: bool = False


@dataclass(frozen=True)
class ClassInfo:
    """Extracted metadata for a single class definition."""

    name: str
    bases: list[str] = field(default_factory=list)
    docstring_first_line: str | None = None
    is_dataclass: bool = False
    fields: list[DataclassFieldInfo] = field(default_factory=list)


@dataclass(frozen=True)
class ConstantInfo:
    """A module-level constant (UPPER_SNAKE_CASE assignment)."""

    name: str
    value_repr: str


@dataclass(frozen=True)
class ModuleSnapshot:
    """Complete structural snapshot of a single Python module."""

    docstring_first_paragraph: str | None
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    constants: list[ConstantInfo] = field(default_factory=list)


@dataclass(frozen=True)
class ProjectMeta:
    """Project-level metadata extracted from pyproject.toml."""

    name: str
    version: str
    description: str
    python_requires: str
    build_backend: str
    dependencies: list[str] = field(default_factory=list)
    optional_dependencies: dict[str, list[str]] = field(default_factory=dict)
    entry_points: dict[str, str] = field(default_factory=dict)
