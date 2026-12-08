"""Acceptance checks for calculator-mcp."""

import importlib

import pytest

from conftest import has_error

calc = importlib.import_module("mcp_servers.calculator_server")


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("2 + 3 * 4", 14),
        ("(85 + 45 + 10 + 30) * 5", 850),
        ("1200 / 4", 300),
        ("2 ** 10", 1024),
        ("-5 + 3", -2),
        ("10 % 3", 1),
        ("round(1234.567, 2)", 1234.57),
        ("round(100 * 0.92)", 92),
    ],
)
def test_valid_expressions(expression, expected):
    result = calc.calculate(expression)
    assert not has_error(result), result
    assert result["result"] == pytest.approx(expected)
    assert result["expression"] == expression


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('echo hacked')",  # code execution
        "open('/etc/passwd').read()",              # file access
        "price * 2",                               # unknown names
        "(lambda: 1)()",                           # lambdas
        "[1, 2, 3]",                               # non-numeric literals
        "'a' * 10",                                # strings
        "9 ** 9 ** 9",                             # huge exponent (would hang the server)
        "1 / 0",                                   # division by zero
        "2 +",                                     # syntax error
        "",                                        # empty
    ],
)
def test_rejects_unsafe_or_invalid(expression):
    result = calc.calculate(expression)
    assert has_error(result), f"{expression!r} should return {{'error': ...}}, got {result!r}"
