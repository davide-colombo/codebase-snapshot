# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] — 2026-04-08

### Added

- Initial release.
- CLI tool `codebase-snapshot` with `--output`, `--exclude`, `--no-infra`,
  and `--no-code` flags.
- `infrastructure.md` generation from `pyproject.toml`: project metadata,
  dependency list with installed versions, conda environment detection,
  ASCII directory tree.
- `code-snapshot.md` generation via AST parsing: module docstrings, public
  function signatures, class declarations, dataclass field listings,
  module-level constants.
- Pattern-based default exclusions (`.venv*`, `*.egg-info`, etc.).
- 40+ tests covering all modules.
