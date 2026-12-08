"""calculator-mcp: exact arithmetic for the agent, evaluated safely with the ast module."""

import ast
import operator

from mcp.server.fastmcp import FastMCP

from config import MCP_HOST, mcp_port

mcp = FastMCP("calculator-mcp", host=MCP_HOST, port=mcp_port("calculator-mcp"))

# The only operators we allow, mapped to the Python function that computes them.
BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

MAX_EXPONENT = 100      # 9 ** 9 ** 9 would freeze the server for hours
MAX_LENGTH = 300        # an arithmetic expression for a trip budget is never longer


def _evaluate(node: ast.AST) -> float:
    """Walk the syntax tree and compute it, refusing every node type we didn't allow."""
    # A number. bool is a subclass of int, so check the exact type to refuse True/False.
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    # left <op> right
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError(f"exponents above {MAX_EXPONENT} are not allowed")
        return BINARY_OPS[type(node.op)](left, right)

    # -x or +x
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
        return UNARY_OPS[type(node.op)](_evaluate(node.operand))

    # round(x) or round(x, n): the only function call we accept
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "round"
        and not node.keywords
        and 1 <= len(node.args) <= 2
    ):
        args = [_evaluate(arg) for arg in node.args]
        if len(args) == 2 and not isinstance(args[1], int):
            raise ValueError("the second argument of round() must be a whole number")
        return round(*args)

    raise ValueError(f"'{ast.unparse(node)}' is not allowed; use numbers, + - * / % ** ( ) and round()")


@mcp.tool()
def calculate(expression: str) -> dict:
    """Evaluate an arithmetic expression exactly.

    Use this for ANY arithmetic (totals, per-day costs, sums of a budget breakdown,
    percentages) instead of computing in your head.

    Accepted syntax: numbers, + - * / % ** and parentheses, plus round(x) or round(x, n).
    No variables or units: write the numbers themselves.
    Example: "(85 + 45 + 10 + 30) * 5"  or  "round(1240 * 0.92, 2)".

    Returns {"expression": ..., "result": <number>} or {"expression": ..., "error": <reason>}.
    """
    if not expression.strip():
        return {"expression": expression, "error": "empty expression"}
    if len(expression) > MAX_LENGTH:
        return {"expression": expression, "error": f"expression longer than {MAX_LENGTH} characters"}
    try:
        tree = ast.parse(expression, mode="eval")
        result = _evaluate(tree.body)
    except SyntaxError:
        return {"expression": expression, "error": "invalid syntax"}
    except ZeroDivisionError:
        return {"expression": expression, "error": "division by zero"}
    except (ValueError, OverflowError) as exc:
        return {"expression": expression, "error": str(exc)}
    return {"expression": expression, "result": result}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
