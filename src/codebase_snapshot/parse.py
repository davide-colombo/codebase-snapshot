"""Parse Python modules with AST analysis to extract snapshot-friendly structure metadata."""

import ast
import logging
import re
from pathlib import Path

from codebase_snapshot.models import ClassInfo, ConstantInfo, DataclassFieldInfo, FunctionInfo, ModuleSnapshot

logger = logging.getLogger(__name__)

# Restrict constant extraction to conventional module-level constant names so
# regular assignments do not flood the report.
_UPPER_SNAKE_RE = re.compile(r"^[A-Z][A-Z0-9_]+$")
_MAX_VALUE_REPR = 80


def _first_paragraph(text: str | None) -> str | None:
    """Extract and normalise the first paragraph of a docstring.

    Args:
        text: Raw docstring text, or None.

    Returns:
        The first paragraph collapsed to a single line, or None if absent.

    """
    if not text:
        return None
    paragraph = text.split("\n\n")[0].strip()
    return " ".join(paragraph.split())


def _format_arg(arg: ast.arg, default: ast.expr | None = None) -> str:
    """Format a single argument as ``name: Type = default``.

    Args:
        arg: The AST argument node.
        default: Optional default value expression.

    Returns:
        Formatted argument string, or empty string for ``self``/``cls``.

    """
    name = arg.arg
    if name in ("self", "cls"):
        return ""
    annotation = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
    default_str = f" = {ast.unparse(default)}" if default is not None else ""
    return f"{name}{annotation}{default_str}"


def _collect_positional_params(args: ast.arguments) -> list[str]:
    """Collect positional-only and regular positional parameters.

    Args:
        args: The arguments node from a function definition.

    Returns:
        List of formatted parameter strings.

    """
    # `ast.arguments.defaults` is right-aligned across positional-only and
    # regular positional parameters, so we offset indexes before pairing them.
    all_pos = args.posonlyargs + args.args
    defaults_offset = len(all_pos) - len(args.defaults)

    params: list[str] = []
    for i, arg in enumerate(all_pos):
        default_idx = i - defaults_offset
        default = args.defaults[default_idx] if default_idx >= 0 else None
        formatted = _format_arg(arg, default)
        if formatted:
            params.append(formatted)

    return params


def _collect_variadic_params(args: ast.arguments) -> list[str]:
    """Collect *args, keyword-only, and **kwargs parameters.

    Args:
        args: The arguments node from a function definition.

    Returns:
        List of formatted parameter strings.

    """
    params: list[str] = []
    if args.vararg:
        annotation = f": {ast.unparse(args.vararg.annotation)}" if args.vararg.annotation else ""
        params.append(f"*{args.vararg.arg}{annotation}")
    elif args.kwonlyargs:
        params.append("*")

    for i, arg in enumerate(args.kwonlyargs):
        formatted = _format_arg(arg, args.kw_defaults[i])
        if formatted:
            params.append(formatted)

    if args.kwarg:
        annotation = f": {ast.unparse(args.kwarg.annotation)}" if args.kwarg.annotation else ""
        params.append(f"**{args.kwarg.arg}{annotation}")

    return params


def _build_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Reconstruct a human-readable signature from an AST function node.

    Args:
        node: An ``ast.FunctionDef`` or ``ast.AsyncFunctionDef`` node.

    Returns:
        Signature string of the form ``(param: Type, ...) -> ReturnType``.

    """
    # Rebuild the signature from the AST instead of source slices so the output
    # stays stable even when formatting or comments differ in the original file.
    params = _collect_positional_params(node.args) + _collect_variadic_params(node.args)
    sig = f"({', '.join(params)})"
    if node.returns:
        sig += f" -> {ast.unparse(node.returns)}"
    return sig


def _extract_functions(tree: ast.Module) -> list[FunctionInfo]:
    """Extract top-level public function metadata from a module AST.

    Args:
        tree: Parsed module AST.

    Returns:
        List of :class:`~codebase_snapshot.models.FunctionInfo` instances.

    """
    functions: list[FunctionInfo] = []
    for node in ast.iter_child_nodes(tree):
        # Only top-level function definitions belong in the module summary;
        # methods are captured as part of their parent classes elsewhere.
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        if node.name.startswith("_"):
            continue
        docstring_raw = ast.get_docstring(node)
        docstring_first_line = docstring_raw.splitlines()[0].strip() if docstring_raw else None
        functions.append(
            FunctionInfo(
                name=node.name,
                signature=_build_signature(node),
                docstring_first_line=docstring_first_line,
            ),
        )
    return functions


def _extract_dataclass_fields(class_node: ast.ClassDef) -> list[DataclassFieldInfo]:
    """Extract annotated field definitions from a dataclass body.

    Args:
        class_node: The class AST node.

    Returns:
        List of :class:`~codebase_snapshot.models.DataclassFieldInfo` instances.

    """
    fields: list[DataclassFieldInfo] = []
    for node in class_node.body:
        # Dataclass fields are represented as annotated assignments in the class
        # body, so other statement types do not contribute field metadata.
        if not isinstance(node, ast.AnnAssign):
            continue
        if not isinstance(node.target, ast.Name):
            continue
        fields.append(
            DataclassFieldInfo(
                name=node.target.id,
                annotation=ast.unparse(node.annotation),
                has_default=node.value is not None,
            ),
        )
    return fields


def _is_dataclass_decorated(class_node: ast.ClassDef) -> bool:
    """Check whether a class is decorated with ``@dataclass``.

    Args:
        class_node: The class AST node.

    Returns:
        True if any decorator resolves to ``dataclass`` or ``dataclasses.dataclass``.

    """
    for decorator in class_node.decorator_list:
        # Match bare @dataclass, @dataclass(...), @dataclasses.dataclass, @dataclasses.dataclass(...)
        if isinstance(decorator, ast.Name) and decorator.id == "dataclass":
            return True
        if isinstance(decorator, ast.Attribute) and decorator.attr == "dataclass":
            return True
        if isinstance(decorator, ast.Call):
            func = decorator.func
            if isinstance(func, ast.Name) and func.id == "dataclass":
                return True
            if isinstance(func, ast.Attribute) and func.attr == "dataclass":
                return True
    return False


def _extract_classes(tree: ast.Module) -> list[ClassInfo]:
    """Extract top-level public class metadata from a module AST.

    Args:
        tree: Parsed module AST.

    Returns:
        List of :class:`~codebase_snapshot.models.ClassInfo` instances.

    """
    classes: list[ClassInfo] = []
    for node in ast.iter_child_nodes(tree):
        # Ignore nested classes and private implementation details to keep the
        # snapshot focused on the public module surface.
        if not isinstance(node, ast.ClassDef):
            continue
        if node.name.startswith("_"):
            continue
        docstring_raw = ast.get_docstring(node)
        docstring_first_line = docstring_raw.splitlines()[0].strip() if docstring_raw else None
        is_dc = _is_dataclass_decorated(node)
        fields = _extract_dataclass_fields(node) if is_dc else []
        classes.append(
            ClassInfo(
                name=node.name,
                bases=[ast.unparse(base) for base in node.bases],
                docstring_first_line=docstring_first_line,
                is_dataclass=is_dc,
                fields=fields,
            ),
        )
    return classes


def _extract_constants(tree: ast.Module) -> list[ConstantInfo]:
    """Extract module-level UPPER_SNAKE_CASE constants from a module AST.

    Args:
        tree: Parsed module AST.

    Returns:
        List of :class:`~codebase_snapshot.models.ConstantInfo` instances.

    """
    constants: list[ConstantInfo] = []
    for node in ast.iter_child_nodes(tree):
        name: str | None = None
        value_node: ast.expr | None = None

        if isinstance(node, ast.Assign):
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                value_node = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name = node.target.id
            value_node = node.value

        if name and value_node and _UPPER_SNAKE_RE.match(name):
            raw = ast.unparse(value_node)
            value_repr = raw if len(raw) <= _MAX_VALUE_REPR else f"{raw[:_MAX_VALUE_REPR]}…"
            constants.append(ConstantInfo(name=name, value_repr=value_repr))

    return constants


def parse_module(path: Path) -> ModuleSnapshot:
    """Parse a Python source file and extract its structural metadata.

    Args:
        path: Path to the ``.py`` file to analyse.

    Returns:
        A :class:`~codebase_snapshot.models.ModuleSnapshot` with functions,
        classes, and constants extracted via static AST analysis.

    """
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        logger.warning("Could not read %s: %s", path, exc)
        return ModuleSnapshot(docstring_first_paragraph="[could not read file]")

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError:
        logger.warning("Syntax error in %s — skipping AST extraction", path)
        return ModuleSnapshot(docstring_first_paragraph="[syntax error — could not parse]")

    raw_doc = ast.get_docstring(tree)
    docstring = _first_paragraph(raw_doc)

    return ModuleSnapshot(
        docstring_first_paragraph=docstring,
        functions=_extract_functions(tree),
        classes=_extract_classes(tree),
        constants=_extract_constants(tree),
    )
