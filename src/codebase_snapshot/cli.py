"""Expose the command-line entry point that orchestrates snapshot generation."""

import argparse
import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from codebase_snapshot.discover import build_directory_tree, discover_python_files, get_file_metadata
from codebase_snapshot.infra import detect_conda_env, get_installed_versions, parse_pyproject
from codebase_snapshot.parse import parse_module
from codebase_snapshot.render import render_code_snapshot, render_infrastructure

if TYPE_CHECKING:
    from codebase_snapshot.models import FileMetadata, ModuleSnapshot

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for the ``codebase-snapshot`` CLI.

    Returns:
        Configured :class:`argparse.ArgumentParser` instance.

    """
    parser = argparse.ArgumentParser(
        prog="codebase-snapshot",
        description="Generate structural snapshots of Python projects for Claude Project knowledge bases.",
    )
    parser.add_argument(
        "source_dir",
        type=Path,
        help="Path to the project root to snapshot.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path.cwd(),
        metavar="DIR",
        help="Output directory for the generated Markdown files. Default: current directory.",
    )
    parser.add_argument(
        "--exclude",
        "-e",
        action="append",
        metavar="PATTERN",
        default=None,
        help="Additional directory/file patterns to exclude. May be repeated.",
    )
    parser.add_argument(
        "--no-infra",
        action="store_true",
        help="Skip infrastructure.md generation.",
    )
    parser.add_argument(
        "--no-code",
        action="store_true",
        help="Skip code-snapshot.md generation.",
    )
    return parser


def main() -> None:
    """Entry point for the ``codebase-snapshot`` CLI.

    Orchestrates file discovery, parsing, and Markdown rendering based on
    command-line arguments.

    Returns:
        None. Process results are emitted as Markdown files and log messages.

    Raises:
        SystemExit: Raised for explicit CLI exit conditions and argument parsing.

    """
    parser = build_parser()
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")

    if args.no_infra and args.no_code:
        logger.warning("Both --no-infra and --no-code are set — nothing to do.")
        sys.exit(0)

    source_dir: Path = args.source_dir.resolve()
    if not source_dir.exists():
        logger.error("Source directory does not exist: %s", source_dir)
        sys.exit(1)

    output_dir: Path = args.output.resolve()
    exclude: list[str] | None = args.exclude

    if not args.no_infra:
        # Infrastructure output is independent from AST parsing, so it can be
        # skipped or generated on its own without affecting code snapshots.
        meta = parse_pyproject(source_dir)
        all_deps: list[str] = list(meta.dependencies) if meta else []
        for group_deps in meta.optional_dependencies.values() if meta else []:
            all_deps.extend(group_deps)
        installed = get_installed_versions(all_deps)
        conda_env = detect_conda_env(source_dir)
        tree = build_directory_tree(source_dir, exclude=exclude)
        infra_path = output_dir / "infrastructure.md"
        render_infrastructure(meta, tree, conda_env, installed, infra_path)
        size = infra_path.stat().st_size
        logger.info("Wrote infrastructure.md (%d bytes)", size)

    if not args.no_code:
        # The code snapshot path is a straight pipeline: discover files, derive
        # filesystem metadata, parse each module, then render the combined report.
        py_files = discover_python_files(source_dir, exclude=exclude)
        modules: list[tuple[FileMetadata, ModuleSnapshot]] = []
        for py_file in py_files:
            file_meta = get_file_metadata(py_file, source_dir)
            snapshot = parse_module(py_file)
            modules.append((file_meta, snapshot))
        code_path = output_dir / "code-snapshot.md"
        render_code_snapshot(modules, code_path)
        size = code_path.stat().st_size
        logger.info("Wrote code-snapshot.md (%d modules, %d bytes)", len(modules), size)


if __name__ == "__main__":
    main()
