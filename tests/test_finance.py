"""Acceptance checks for finance-mcp."""

import importlib

import pytest

from conftest import has_error

fin = importlib.import_module("mcp_servers.finance_server")

CATEGORIES = {"accommodation", "food", "local_transport", "activities"}


def test_barcelona_mid_five_days():
    result = fin.estimate_budget("Barcelona", 5)
    assert not has_error(result), result
    assert result["currency"] == "USD"
    assert result["source"] == "table"
    assert set(result["breakdown"]) == CATEGORIES
    assert result["total"] == pytest.approx((85 + 45 + 10 + 30) * 5)
    assert result["total"] == pytest.approx(sum(result["breakdown"].values()))


def test_case_and_spaces_ignored():
    assert fin.estimate_budget("  barcelona ", 2)["total"] == fin.estimate_budget("Barcelona", 2)["total"]


def test_styles_are_ordered():
    totals = [fin.estimate_budget("Rome", 4, style=s)["total"] for s in ("budget", "mid", "luxury")]
    assert totals[0] < totals[1] < totals[2]


def test_scales_with_travelers_and_days():
    one = fin.estimate_budget("Lisbon", 3)["total"]
    assert fin.estimate_budget("Lisbon", 3, travelers=2)["total"] == pytest.approx(2 * one)
    assert fin.estimate_budget("Lisbon", 6)["total"] == pytest.approx(2 * one)


def test_unknown_city_uses_default():
    result = fin.estimate_budget("Ouarzazate", 2)
    assert not has_error(result), result
    assert result["source"] == "default"
    assert result["total"] == pytest.approx((80 + 40 + 10 + 25) * 2)


@pytest.mark.parametrize("kwargs", [{"days": 0}, {"days": -3}, {"days": 3, "travelers": 0}, {"days": 3, "style": "cheap"}])
def test_bad_input_returns_error(kwargs):
    assert has_error(fin.estimate_budget("Paris", **kwargs))
