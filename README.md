# codebase-snapshot

Generate structural snapshots of Python projects — function signatures,
dataclass fields, dependencies, directory trees — as Markdown files ready for
[Claude Projects](https://support.anthropic.com/en/articles/9517075-what-are-projects)
and other LLM context windows.

## Why

If you use Claude Projects (or any LLM workspace) for coding assistance, you
face a recurring problem: the AI doesn't know your codebase. You can upload
files manually, but they go stale every time you change a function signature,
add a module, or update a dependency.

`codebase-snapshot` solves this by auto-generating two Markdown files that
capture the *structure* of your project — not the full source code, just the
signals an LLM needs to give informed answers: what modules exist, what
functions they expose, what their signatures are, what dataclasses carry which
fields, and what the project depends on.

Run it after code changes, re-upload, and your AI assistant is current again.

## What it produces

**`infrastructure.md`** — project metadata from `pyproject.toml`:

- Name, version, description, Python requirement, build backend
- Dependency list with installed versions
- Entry points (CLI commands)
- Conda environment detection
- ASCII directory tree

**`code-snapshot.md`** — per-module structural metadata from AST parsing:

- File path, last-modified date, size, line count
- Module docstring (first paragraph)
- Public function signatures with full type annotations
- Class declarations with base classes
- Dataclass field listings (name, type, default status)
- Module-level constants (`UPPER_SNAKE_CASE`)

No source code is included — only structural metadata. The files are compact
enough to fit in a Claude Project knowledge base without consuming excessive
context.

## Installation

```bash
# Clone and install
git clone https://github.com/davide-colombo/codebase-snapshot.git
cd codebase-snapshot
pip install .

# Or install directly from GitHub
pip install git+https://github.com/davide-colombo/codebase-snapshot.git

# For development
pip install -e ".[dev]"
```

Requires Python 3.11 or later. No external dependencies — the tool uses only
the standard library.

## Usage

```bash
# Basic usage — snapshot a project into the current directory
codebase-snapshot /path/to/your/project

# Specify output directory
codebase-snapshot /path/to/your/project --output ./snapshot

# Exclude additional directories
codebase-snapshot /path/to/your/project -e "migrations" -e "legacy" -e "vendor"

# Skip one of the output files
codebase-snapshot /path/to/your/project --no-infra    # only code-snapshot.md
codebase-snapshot /path/to/your/project --no-code     # only infrastructure.md

# Run as a module
python -m codebase_snapshot /path/to/your/project --output ./snapshot
```

### Default exclusions

The following directories are excluded automatically:

`__pycache__`, `.git`, `.venv*`, `venv`, `node_modules`, `.tox`,
`.mypy_cache`, `.ruff_cache`, `.pytest_cache`, `*.egg-info`

Use `--exclude` / `-e` to add your own patterns (fnmatch syntax).

## Workflow with Claude Projects

1. Run `codebase-snapshot` on your project.
2. Upload `infrastructure.md` and `code-snapshot.md` to your Claude Project.
3. Write code, add modules, refactor.
4. Re-run `codebase-snapshot`, re-upload the two files.

That's it. Your Claude Project always has an accurate, up-to-date map of your
codebase.

## Example output

Running against a real project:

```
$ codebase-snapshot ~/projects/my-pipeline --output ./snapshot
INFO  Wrote infrastructure.md (1075 bytes)
INFO  Wrote code-snapshot.md (170 modules, 48231 bytes)
```

The `code-snapshot.md` file contains entries like:

```markdown
## `src/my_pipeline/core.py`

| Field | Value |
|---|---|
| Last modified | 2026-04-08 07:21 |
| Size | 3875 bytes |
| Lines | 115 |

> Core data processing logic for the pipeline.

### Functions

- `process_data(items: list[str], threshold: int = 10) -> dict[str, int]`
  Process input items and return frequency counts above threshold.

### Classes

- `Config` — Pipeline configuration.
  - Fields (dataclass): `name: str`, `value: int = 0`, `debug: bool = False`

### Constants

- `MAX_RETRIES` = `5`
```

## License

MIT — see [LICENSE](LICENSE).
