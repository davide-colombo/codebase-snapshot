"""Tests for codebase_snapshot.parse."""

from pathlib import Path

from codebase_snapshot.parse import parse_module


def test_parse_module_docstring(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    assert snapshot.docstring_first_paragraph is not None
    assert "Core" in snapshot.docstring_first_paragraph


def test_parse_public_function(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    names = [fn.name for fn in snapshot.functions]
    assert "process_data" in names

    fn = next(f for f in snapshot.functions if f.name == "process_data")
    assert "items" in fn.signature
    assert "list[str]" in fn.signature
    assert "threshold" in fn.signature
    assert "dict[str, int]" in fn.signature


def test_parse_private_function_excluded(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    names = [fn.name for fn in snapshot.functions]
    assert "_helper" not in names


def test_parse_dataclass_detected(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    cls_names = {c.name: c for c in snapshot.classes}
    assert "Config" in cls_names
    assert cls_names["Config"].is_dataclass is True


def test_parse_dataclass_fields(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    config = next(c for c in snapshot.classes if c.name == "Config")
    field_map = {f.name: f for f in config.fields}
    assert "name" in field_map
    assert "value" in field_map
    assert field_map["name"].annotation == "str"
    assert field_map["name"].has_default is False
    assert field_map["value"].annotation == "int"
    assert field_map["value"].has_default is True


def test_parse_constant(sample_project: Path) -> None:
    core = sample_project / "src" / "my_package" / "core.py"
    snapshot = parse_module(core)
    const_map = {c.name: c for c in snapshot.constants}
    assert "MAX_RETRIES" in const_map
    assert "5" in const_map["MAX_RETRIES"].value_repr


def test_parse_syntax_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("def broken(\n", encoding="utf-8")
    snapshot = parse_module(bad)
    assert snapshot.docstring_first_paragraph is not None
    assert "syntax error" in snapshot.docstring_first_paragraph.lower()
    assert snapshot.functions == []
    assert snapshot.classes == []
    assert snapshot.constants == []


def test_parse_empty_file(tmp_path: Path) -> None:
    empty = tmp_path / "empty.py"
    empty.write_text("", encoding="utf-8")
    snapshot = parse_module(empty)
    assert snapshot.docstring_first_paragraph is None
    assert snapshot.functions == []
    assert snapshot.classes == []
    assert snapshot.constants == []
