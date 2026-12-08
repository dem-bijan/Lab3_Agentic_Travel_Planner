"""Deterministic checks of the re-planning loop (Exercise 3). No LLM, no network."""

import pytest

from agent.planner import _check_against_tools, _check_budget
from agent.travel_agent import TravelPlan

ESTIMATE = {"tool": "estimate_budget", "output": {
    "total": 412.4, "breakdown": {"accommodation": 176, "food": 108, "local_transport": 38.4, "activities": 90}}}


def plan(total, currency="USD"):
    return TravelPlan(destination="Dubai", days=4, total_cost=total, currency=currency,
                      approximate=False, itinerary_markdown="...")


@pytest.mark.parametrize("total, limit, ok", [(280, 300, True), (300, 300, True), (301, 300, False)])
def test_budget_limit(total, limit, ok):
    assert _check_budget(plan(total), limit, "USD")[0] is ok


def test_no_limit_always_passes():
    assert _check_budget(plan(10_000), None, "USD")[0]


def test_currency_mismatch_fails():
    assert not _check_budget(plan(200, "EUR"), 300, "USD")[0]


def test_total_below_tool_floor_is_rejected():
    ok, note = _check_against_tools(plan(280), [ESTIMATE])   # floor = 412.4 - 90 = 322.4
    assert not ok and "invented" in note


def test_dropping_paid_activities_is_allowed():
    assert _check_against_tools(plan(330), [ESTIMATE])[0]


def test_floor_is_converted_to_the_plan_currency():
    rate = {"tool": "convert_currency", "output": {"from": "USD", "to": "EUR", "rate": 0.92}}
    assert not _check_against_tools(plan(280, "EUR"), [ESTIMATE, rate])[0]   # floor 296.61 EUR
    assert _check_against_tools(plan(300, "EUR"), [ESTIMATE, rate])[0]


def test_without_evidence_nothing_to_compare():
    assert _check_against_tools(plan(1), [])[0]


def test_best_attempt_never_prefers_invented_costs():
    from agent.planner import best_attempt
    rounds = [
        {"plan": plan(260), "budget_ok": False, "consistent": False},   # invented, cheapest
        {"plan": plan(412.4), "budget_ok": False, "consistent": True},
    ]
    assert best_attempt(rounds)["plan"].total_cost == 412.4
