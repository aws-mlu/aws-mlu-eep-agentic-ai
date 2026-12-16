"""Local replacement for the calculator tool removed from strands-agents-tools in v0.9.0.

Keeps the original tool name and the `precision` argument, which the
Verification Agent fixes to 4 decimal places for monetary values.
Expressions are parsed with `ast` and only arithmetic and math functions are
allowed, so no arbitrary code is executed.
"""

import ast
import math
import operator
import re

from strands import tool

__all__ = ["calculator"]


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
