"""Discover Python files and filesystem context used to build project snapshots."""

import fnmatch
import logging
from datetime import UTC, datetime
from pathlib import Path

from codebase_snapshot.models import FileMetadata

logger = logging.getLogger(__name__)

DEFAULT_EXCLUDE_PATTERNS: tuple[str, ...] = (
    "__pycache__",
    ".git",
    ".venv*",
    "venv",
    "node_modules",
    ".tox",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "*.egg-info",
)


def _is_excluded(name: str, patterns: tuple[str, ...] | list[str]) -> bool:
    """Check whether a directory name matches any exclusion pattern.

    Args:
        name: Directory or file name to check.
        patterns: Glob patterns to match against with :func:`fnmatch.fnmatch`.

    Returns:
        True if the name matches at least one pattern.

    """
    # Pattern matching keeps default excludes effective for generated directories
    # such as `.venv-workbooks` and `my_package.egg-info`.
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def discover_python_files(root: Path, exclude: list[str] | None = None) -> list[Path]:
    """Walk a directory tree and return all Python source files.

    Args:
        root: Root directory to search.
        exclude: Additional glob patterns to skip beyond
            :data:`DEFAULT_EXCLUDE_PATTERNS`.

    Returns:
        Sorted list of absolute paths to discovered `.py` files.

    Raises:
        FileNotFoundError: If ``root`` does not exist.

    """
    if not root.exists():
        msg = f"Root directory not found: {root}"
        raise FileNotFoundError(msg)

    all_excludes = DEFAULT_EXCLUDE_PATTERNS + tuple(exclude or [])

    discovered: list[Path] = []
    for path in root.rglob("*.py"):
        if any(_is_excluded(part, all_excludes) for part in path.parts):
            logger.debug("Skipping excluded path: %s", path)
            continue
        discovered.append(path.resolve())

    discovered.sort()
    logger.debug("Discovered %d Python files under %s", len(discovered), root)
    return discovered


def get_file_metadata(path: Path, root: Path) -> FileMetadata:
    """Build filesystem metadata for a single Python file.

    Args:
        path: Absolute path to the file.
        root: Project root used to compute the relative path.

    Returns:
        A :class:`~codebase_snapshot.models.FileMetadata` instance.

    Raises:
        OSError: Propagated if filesystem metadata cannot be read from ``path``.

    """
    stat = path.stat()
    last_modified = datetime.fromtimestamp(stat.st_mtime, tz=UTC)
    size_bytes = stat.st_size

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        line_count = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
    except OSError:
        logger.warning("Could not read file for line count: %s", path)
        line_count = 0

    return FileMetadata(
        relative_path=path.relative_to(root),
        last_modified=last_modified,
        size_bytes=size_bytes,
        line_count=line_count,
    )


def build_directory_tree(root: Path, max_depth: int = 3, exclude: list[str] | None = None) -> str:
    """Produce an ASCII tree representation of the directory structure.

    Args:
        root: Root directory to render.
        max_depth: Maximum recursion depth (root is depth 0).
        exclude: Additional glob patterns to skip beyond
            :data:`DEFAULT_EXCLUDE_PATTERNS`.

    Returns:
        Multi-line string with the ASCII tree.

    """
    all_excludes = DEFAULT_EXCLUDE_PATTERNS + tuple(exclude or [])

    lines: list[str] = [root.name]

    def _render(directory: Path, prefix: str, depth: int) -> None:
        if depth > max_depth:
            return

        entries = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        # Keep `.github` visible because repository automation often matters in a
        # publication snapshot even though it is technically hidden.
        visible: list[Path] = []
        for entry in entries:
            name = entry.name
            # Hidden directories are usually editor or VCS noise; `.github` is
            # the exception because workflow configuration is often relevant.
            if name.startswith(".") and name != ".github":
                continue
            if entry.is_dir() and _is_excluded(name, all_excludes):
                continue
            visible.append(entry)

        for idx, entry in enumerate(visible):
            is_last = idx == len(visible) - 1
            connector = "└──" if is_last else "├──"
            lines.append(f"{prefix}{connector} {entry.name}")
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                _render(entry, prefix + extension, depth + 1)

    _render(root, "", 1)
    return "\n".join(lines)
