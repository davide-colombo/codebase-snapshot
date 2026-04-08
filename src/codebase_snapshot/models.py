"""Define typed data structures shared across discovery, parsing, and rendering."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class FileMetadata:
    """Filesystem metadata captured for each discovered Python file."""

    relative_path: Path
    last_modified: datetime
    size_bytes: int
    line_count: int


@dataclass(frozen=True)
class FunctionInfo:
    """Public function metadata captured from a parsed module."""

    name: str
    signature: str
    docstring_first_line: str | None = None


@dataclass(frozen=True)
class DataclassFieldInfo:
    """A single dataclass field rendered when a class is marked as a dataclass."""

    name: str
    annotation: str
    has_default: bool = False


@dataclass(frozen=True)
class ClassInfo:
    """Public class metadata captured from a parsed module."""

    name: str
    bases: list[str] = field(default_factory=list)
    docstring_first_line: str | None = None
    is_dataclass: bool = False
    fields: list[DataclassFieldInfo] = field(default_factory=list)


@dataclass(frozen=True)
class ConstantInfo:
    """A module-level constant included in snapshots when it uses UPPER_SNAKE_CASE."""

    name: str
    value_repr: str


@dataclass(frozen=True)
class ModuleSnapshot:
    """Complete structural snapshot assembled for one parsed Python module."""

    docstring_first_paragraph: str | None
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    constants: list[ConstantInfo] = field(default_factory=list)


@dataclass(frozen=True)
class ProjectMeta:
    """Project metadata loaded from ``pyproject.toml`` for infrastructure reports."""

    name: str
    version: str
    description: str
    python_requires: str
    build_backend: str
    dependencies: list[str] = field(default_factory=list)
    optional_dependencies: dict[str, list[str]] = field(default_factory=dict)
    entry_points: dict[str, str] = field(default_factory=dict)
