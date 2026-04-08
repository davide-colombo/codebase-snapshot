"""Load project packaging and environment metadata for infrastructure snapshots."""

import importlib.metadata
import logging
import re
import tomllib
from pathlib import Path

from codebase_snapshot.models import ProjectMeta

logger = logging.getLogger(__name__)

_PKG_NAME_RE = re.compile(r"^[A-Za-z0-9_\-]+")


def parse_pyproject(root: Path) -> ProjectMeta | None:
    """Parse ``pyproject.toml`` from a project root and return structured metadata.

    Args:
        root: Root directory of the project to inspect.

    Returns:
        A :class:`~codebase_snapshot.models.ProjectMeta` instance, or ``None``
        if no ``pyproject.toml`` is found.

    Raises:
        OSError: Propagated if the file exists but cannot be read.

    """
    toml_path = root / "pyproject.toml"
    if not toml_path.exists():
        logger.debug("No pyproject.toml found in %s", root)
        return None

    try:
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        logger.warning("Failed to parse pyproject.toml: %s", exc)
        return None

    project = data.get("project", {})
    build_system = data.get("build-system", {})

    return ProjectMeta(
        name=project.get("name", ""),
        version=project.get("version", ""),
        description=project.get("description", ""),
        python_requires=project.get("requires-python", ""),
        build_backend=build_system.get("build-backend", ""),
        dependencies=list(project.get("dependencies", [])),
        optional_dependencies={k: list(v) for k, v in project.get("optional-dependencies", {}).items()},
        entry_points=dict(project.get("scripts", {})),
    )


def get_installed_versions(dependencies: list[str]) -> dict[str, str | None]:
    """Look up installed versions for a list of dependency specifier strings.

    Args:
        dependencies: List of PEP 508 dependency strings (e.g. ``"requests>=2.0"``).

    Returns:
        Dict mapping bare package name → installed version string, or ``None``
        if the package is not found in the current environment.

    """
    result: dict[str, str | None] = {}
    for dep in dependencies:
        match = _PKG_NAME_RE.match(dep.strip())
        if not match:
            continue
        name = match.group(0)
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    return result


def detect_conda_env(root: Path) -> str | None:
    """Detect a conda environment name from an ``environment.yml`` file.

    Args:
        root: Root directory of the project.

    Returns:
        The conda environment name if found, otherwise ``None``.

    """
    for candidate in ("environment.yml", "environment.yaml"):
        env_file = root / candidate
        if not env_file.exists():
            continue
        try:
            for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if stripped.startswith("name:"):
                    return stripped.removeprefix("name:").strip()
        except OSError as exc:
            logger.warning("Could not read %s: %s", env_file, exc)
    return None
