# codebase-snapshot

Auto-generate structural snapshots of Python projects for Claude Project knowledge bases.

## What it does

`codebase-snapshot` walks a Python project's source tree, extracts structural
metadata via AST parsing, and produces two Markdown files. Upload those files
to a Claude Project to give Claude accurate, up-to-date knowledge of your
codebase's structure, dependencies, and public API without pasting raw source.

## Installation

```bash
# Standard install
git clone https://github.com/your-org/codebase-snapshot.git
cd codebase-snapshot
pip install .

# Editable install with dev tools
pip install -e ".[dev]"
```

## Usage

```bash
# Basic: snapshot a project, write output to ./snapshot/
codebase-snapshot /path/to/project --output ./snapshot

# Skip infrastructure.md (dependencies, entry points, directory tree)
codebase-snapshot /path/to/project -o ./snapshot --no-infra

# Skip code-snapshot.md (per-module AST analysis)
codebase-snapshot /path/to/project -o ./snapshot --no-code

# Exclude additional directories (repeatable)
codebase-snapshot /path/to/project -o ./snapshot -e "migrations" -e "legacy"
```

## Output files

| File | Contents |
|---|---|
| `infrastructure.md` | Project metadata (name, version, Python requirement, build backend), dependency table with installed versions, entry points, and ASCII directory tree. |
| `code-snapshot.md` | Per-module sections with file metadata, module docstring, public functions with signatures, classes with dataclass fields, and module-level constants. |

Upload both files to your Claude Project's knowledge base. Claude will use them
to answer questions about your codebase, review changes in context, and suggest
modifications that respect your existing architecture.

## License

MIT — see [LICENSE](LICENSE).
