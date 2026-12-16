"""Local replacements for tools removed from strands-agents-tools in v0.9.0.

strands-agents-tools 0.9.0 removed calculator, current_time, image_reader,
file_read, file_write and python_repl. This module keeps the same tool names
so the lab prompts and explanations still apply:

- calculator, current_time, image_reader, file_read, file_write: small local
  implementations defined below.
- python_repl: re-exported from strands.vended_tools (ships with strands-agents).
"""

import ast
import math
import operator
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from strands import tool
from strands.vended_tools import python_repl  # noqa: F401  (re-exported)

__all__ = [
    "calculator",
    "current_time",
    "image_reader",
    "file_read",
    "file_write",
    "python_repl",
]


# ---------------------------------------------------------------------------
# calculator
# ---------------------------------------------------------------------------
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
    "factorial": math.factorial,
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "pow": pow,
    "min": min,
    "max": max,
}
_CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}
_MAX_EXPONENT = 10_000
_MAX_FACTORIAL = 1_000
_MAX_RESULT_BITS = 100_000


def _eval_node(node):
    """Evaluate an AST node, allowing only arithmetic and math functions."""
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            if abs(right) > _MAX_EXPONENT:
                raise ValueError(f"Exponent too large (limit {_MAX_EXPONENT})")
            if abs(left) > 1 and right > 0 and right * math.log2(abs(left)) > _MAX_RESULT_BITS:
                raise ValueError("Result too large")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS and not node.keywords:
        args = [_eval_node(a) for a in node.args]
        if node.func.id == "factorial":
            if len(args) != 1 or args[0] != int(args[0]) or not 0 <= args[0] <= _MAX_FACTORIAL:
                raise ValueError(f"factorial needs one integer between 0 and {_MAX_FACTORIAL}")
            args = [int(args[0])]
        return _FUNCTIONS[node.func.id](*args)
    raise ValueError(f"Unsupported element in expression: {ast.dump(node)[:60]}")


def evaluate_expression(expression: str):
    """Safely evaluate a math expression string (no arbitrary code execution)."""
    expr = expression.strip().replace("^", "**").replace("×", "*").replace("÷", "/")
    expr = re.sub(r"(\d+)\s*!(?!=)", r"factorial(\1)", expr)  # 5! -> factorial(5)
    expr = re.sub(r"(?<![\w.])(\d{1,3}(?:,\d{3})+)(?![\d])", lambda m: m.group(1).replace(",", ""), expr)
    return _eval_node(ast.parse(expr, mode="eval"))


def _format_number(value, precision: int) -> str:
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{round(value, precision):.{precision}f}".rstrip("0").rstrip(".")


@tool
def calculator(expression: str, precision: int = 10) -> str:
    """Evaluate a mathematical expression and return the exact numeric result.

    Supports + - * / // % ** (or ^), parentheses, n! factorial notation, the
    constants pi, e, tau, and the functions sqrt, cbrt, factorial, exp, log, ln,
    log10, log2, sin, cos, tan, asin, acos, atan, abs, round, floor, ceil, pow,
    min and max.

    Args:
        expression: The mathematical expression to evaluate, e.g. "sqrt(1764)" or "(123 + 456) / 23".
        precision: Number of decimal places for non-integer results (default 10).

    Returns:
        The result of the calculation, or an error message.
    """
    try:
        result = evaluate_expression(expression)
        return f"Result: {_format_number(result, precision)}"
    except Exception as e:  # report the problem to the model instead of crashing
        return f"Error evaluating '{expression}': {e}"


# ---------------------------------------------------------------------------
# current_time
# ---------------------------------------------------------------------------
@tool
def current_time(timezone: str = "UTC") -> str:
    """Get the current date and time in ISO 8601 format.

    Args:
        timezone: IANA timezone name, e.g. "UTC", "US/Pacific" or "Europe/London" (default "UTC").

    Returns:
        The current date and time in the requested timezone.
    """
    try:
        return datetime.now(ZoneInfo(timezone)).isoformat()
    except (ZoneInfoNotFoundError, ValueError):
        return f"Error: unknown timezone '{timezone}'. Use an IANA name such as 'UTC' or 'US/Pacific'."


# ---------------------------------------------------------------------------
# image_reader
# ---------------------------------------------------------------------------
_IMAGE_FORMATS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp"}
_MAX_IMAGE_BYTES = 3_750_000  # Amazon Bedrock Converse per-image limit


def _error(message: str) -> dict:
    return {"status": "error", "content": [{"text": message}]}


@tool
def image_reader(image_path: str) -> dict:
    """Read an image file (png, jpg, jpeg, gif or webp) so you can see and analyze it.

    Args:
        image_path: Path to the image file.

    Returns:
        The image as an image content block you can view directly.
    """
    path = os.path.abspath(os.path.expanduser(image_path))
    fmt = _IMAGE_FORMATS.get(os.path.splitext(path)[1].lower())
    if fmt is None:
        return _error(f"Unsupported image type for '{image_path}'. Use png, jpg, jpeg, gif or webp.")
    if not os.path.isfile(path):
        return _error(f"Image not found: '{image_path}'")
    size = os.path.getsize(path)
    if size > _MAX_IMAGE_BYTES:
        return _error(f"Image '{image_path}' is {size} bytes; the limit is {_MAX_IMAGE_BYTES} bytes.")
    with open(path, "rb") as f:
        data = f.read()
    return {
        "status": "success",
        "content": [
            {"text": f"Image loaded from {image_path}"},
            {"image": {"format": fmt, "source": {"bytes": data}}},
        ],
    }


# ---------------------------------------------------------------------------
# file_read / file_write
# ---------------------------------------------------------------------------
_MAX_READ_CHARS = 100_000
_MAX_TREE_ENTRIES = 500


def _tree(root: str) -> str:
    if os.path.isfile(root):
        return root
    lines = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        depth = os.path.relpath(dirpath, root).count(os.sep) + (0 if dirpath == root else 1)
        lines.append(f"{'  ' * depth}{os.path.basename(dirpath) or dirpath}/")
        for name in sorted(filenames):
            if not name.startswith("."):
                lines.append(f"{'  ' * (depth + 1)}{name}  ({os.path.join(dirpath, name)})")
        if len(lines) > _MAX_TREE_ENTRIES:
            lines.append("... (truncated)")
            break
    return "\n".join(lines)


@tool
def file_read(
    path: str,
    mode: str = "view",
    action: str | None = None,
    search_pattern: str | None = None,
    start_line: int | None = None,
    end_line: int | None = None,
) -> str:
    """Read files and explore directories on the local file system.

    Modes (pass as `mode`; `action` is accepted as an alias):
    - "view" or "read": return the full content of a file.
    - "tree", "find" or "list": list the files under a directory.
    - "lines": return lines start_line..end_line (1-indexed, inclusive) of a file.
    - "search": return the lines of a file that contain search_pattern (case-insensitive regex).

    Args:
        path: File or directory path.
        mode: One of view, read, tree, find, list, lines, search (default "view").
        action: Alias for mode.
        search_pattern: Text or regular expression to look for in "search" mode.
        start_line: First line to return in "lines" mode.
        end_line: Last line to return in "lines" mode.

    Returns:
        The requested content or listing, or an error message.
    """
    mode = (action or mode or "view").lower()
    target = os.path.expanduser(path)
    if not os.path.exists(target):
        return f"Error: path not found: '{path}'"
    if mode in ("tree", "find", "list"):
        return _tree(target)
    if os.path.isdir(target):
        return f"'{path}' is a directory. Use mode='tree' to list its files.\n" + _tree(target)
    try:
        with open(target, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError as e:
        return f"Error reading '{path}': {e}"
    if mode in ("view", "read"):
        text = "\n".join(lines)
        return text if len(text) <= _MAX_READ_CHARS else text[:_MAX_READ_CHARS] + "\n... (truncated)"
    if mode == "lines":
        start = max(start_line or 1, 1)
        end = min(end_line or len(lines), len(lines))
        return "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    if mode == "search":
        if not search_pattern:
            return "Error: search mode needs search_pattern."
        try:
            pattern = re.compile(search_pattern, re.IGNORECASE)
        except re.error:
            pattern = re.compile(re.escape(search_pattern), re.IGNORECASE)
        hits = [f"{i}: {line}" for i, line in enumerate(lines, 1) if pattern.search(line)]
        return "\n".join(hits) if hits else f"0 matches for '{search_pattern}' in '{path}'."
    return f"Error: unknown mode '{mode}'. Use view, read, tree, find, list, lines or search."


@tool
def file_write(path: str, content: str) -> str:
    """Create or overwrite a text file with the given content.

    Args:
        path: Path of the file to write. Parent directories are created if needed.
        content: The full text content to write.

    Returns:
        A confirmation message, or an error message.
    """
    target = os.path.expanduser(path)
    try:
        parent = os.path.dirname(target)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Wrote {len(content)} characters to '{path}'."
    except OSError as e:
        return f"Error writing '{path}': {e}"
