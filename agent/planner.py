"""Exercise 3: enforce a budget constraint and re-plan automatically (plan → check → critic → feedback)."""

import asyncio
import sys
from collections.abc import Callable

from agent.critic import CriticVerdict, critique
from agent.travel_agent import TravelPlan, stream_travel_agent

EventHandler = Callable[[dict], None]
EVIDENCE_TOOLS = {"estimate_budget", "convert_currency"}


def _compose_request(user_request: str, max_budget: float | None, currency: str,
                     feedback: str | None, previous: TravelPlan | None) -> str:
    """The message the coordinator sees: the original request + the constraint + what to fix."""
    parts = [user_request]
    if max_budget:
        parts.append(f"\nHard constraint: the total cost must not exceed {max_budget:g} {currency}. "
                     f"Give the total in {currency}.")
    if feedback:
        parts.append("\nYour previous plan was rejected. Fix these problems:\n" + feedback)
    if previous is not None:
        parts.append(f"\nPrevious plan (total {previous.total_cost:g} {previous.currency}), for reference:\n"
                     + previous.itinerary_markdown)
    return "\n".join(parts)


def _check_budget(plan: TravelPlan, max_budget: float | None, currency: str) -> tuple[bool, str]:
    """Deterministic check in plain Python: no LLM decides whether a number is below another."""
    if not max_budget:
        return True, "no budget limit"
    if plan.currency.strip().upper() != currency:
        return False, f"the total is in {plan.currency}, but the limit is in {currency}: give the total in {currency}"
    if plan.total_cost <= max_budget:
        return True, f"{plan.total_cost:g} {currency} is within the {max_budget:g} {currency} limit"
    over = plan.total_cost - max_budget
    return False, f"total {plan.total_cost:g} {currency} is {over:g} {currency} over the {max_budget:g} {currency} limit"


def _check_against_tools(plan: TravelPlan, evidence: list[dict]) -> tuple[bool, str]:
    """Deterministic: the plan may not be cheaper than what its own budget tool said is possible.

    Free activities can legitimately remove the "activities" line, but accommodation, food and
    local transport can't be wished away. So the floor is the cheapest estimate_budget result
    minus its activities. (The LLM critic, even when shown these numbers, approved plans below it.)
    """
    floors = [e["output"]["total"] - e["output"]["breakdown"]["activities"]
              for e in evidence
              if e["tool"] == "estimate_budget" and isinstance(e["output"], dict) and "total" in e["output"]]
    if not floors:
        return True, "no budget estimate to compare with"
    floor_usd = min(floors)
    rate = 1.0
    if plan.currency.strip().upper() != "USD":
        rates = [e["output"]["rate"] for e in evidence
                 if e["tool"] == "convert_currency" and isinstance(e["output"], dict)
                 and e["output"].get("from") == "USD" and e["output"].get("to") == plan.currency.strip().upper()]
        if not rates:
            return True, "no USD rate to compare with"
        rate = rates[-1]
    floor = round(floor_usd * rate, 2)
    if plan.total_cost + 0.01 < floor:
        return False, (f"total {plan.total_cost:g} {plan.currency} is below {floor:g} {plan.currency}, the cheapest "
                       f"accommodation + food + transport that estimate_budget returned: these costs were invented")
    return True, f"consistent with the tool estimates (floor {floor:g} {plan.currency})"


def _feedback(budget_ok: bool, budget_note: str, verdict: CriticVerdict) -> str:
    lines = []
    if not budget_ok:
        lines.append(f"- Budget: {budget_note}. Ways to cut cost: call estimate_budget with style "
                     f"\"budget\", prefer free attractions, drop paid activities. Keep the number of days. "
                     f"Never lower the tool's accommodation, food or transport figures: if the trip can't fit "
                     f"the limit, say so clearly in the plan.")
    lines += [f"- {issue}" for issue in verdict.issues]
    lines += [f"- Suggestion: {suggestion}" for suggestion in verdict.suggestions]
    return "\n".join(lines)


async def plan_with_budget(user_request: str, max_budget: float | None = None, currency: str = "USD",
                           max_rounds: int = 3, on_event: EventHandler | None = None) -> dict:
    """Plan, check, criticise, re-plan... until the plan passes or max_rounds is reached.

    on_event receives every agent event (tagged with its round) plus
    {"type": "round_start"} and {"type": "review", "budget_ok", "budget_note", "verdict"}.
    Returns {"status": "approved" | "best_effort" | "failed", "plan", "rounds": [...]}.
    """
    emit = on_event or (lambda event: None)
    currency = currency.strip().upper()
    constraints = {"max_budget": max_budget, "currency": currency} if max_budget else {}
    rounds: list[dict] = []
    feedback, previous = None, None

    for round_no in range(1, max_rounds + 1):            # the round limit is what makes the loop safe
        emit({"type": "round_start", "round": round_no})
        message = _compose_request(user_request, max_budget, currency, feedback, previous)

        plan, evidence = None, []
        async for event in stream_travel_agent(message, with_facts=True):
            emit({**event, "round": round_no})
            if event["type"] == "plan":
                plan = event["plan"]
            elif event["type"] == "tool_result" and event["name"] in EVIDENCE_TOOLS:
                evidence.append({"tool": event["name"], "output": event["output"]})
        if plan is None:
            emit({"type": "warning", "round": round_no, "text": "The agent returned no structured plan."})
            feedback = "- You must finish by returning the TravelPlan."
            continue

        budget_ok, budget_note = _check_budget(plan, max_budget, currency)
        consistent, consistency_note = _check_against_tools(plan, evidence)
        if not consistent:
            budget_ok, budget_note = False, consistency_note
        # The critic sees what the tools really returned, so the plan can't just write smaller numbers.
        verdict = await critique(user_request, plan.itinerary_markdown, constraints, evidence)
        emit({"type": "review", "round": round_no, "budget_ok": budget_ok,
              "budget_note": budget_note, "verdict": verdict})
        rounds.append({"round": round_no, "plan": plan, "budget_ok": budget_ok, "consistent": consistent,
                       "budget_note": budget_note, "verdict": verdict})

        if budget_ok and verdict.approved:
            return {"status": "approved", "plan": plan, "rounds": rounds}
        feedback, previous = _feedback(budget_ok, budget_note, verdict), plan

    if not rounds:
        return {"status": "failed", "plan": None, "rounds": rounds}
    return {"status": "best_effort", "plan": best_attempt(rounds)["plan"], "rounds": rounds}


def best_attempt(rounds: list[dict]) -> dict:
    """Out of rounds: never prefer a plan with invented costs, then prefer one within budget,
    then the cheapest. (Without the first rule, the invented 260 USD Dubai plan "won".)"""
    return min(rounds, key=lambda r: (not r["consistent"], not r["budget_ok"], r["plan"].total_cost))


def _print_event(event: dict) -> None:
    if event["type"] == "round_start":
        print(f"\n===== ROUND {event['round']} =====")
    elif event["type"] == "tool_call":
        print(f"  tool  {event['name']}({event['args']})")
    elif event["type"] == "review":
        verdict = event["verdict"]
        print(f"  budget: {'OK' if event['budget_ok'] else 'OVER'}: {event['budget_note']}")
        print(f"  critic: {'approved' if verdict.approved else 'rejected'} {verdict.issues}")


if __name__ == "__main__":
    # python -m agent.planner 600 USD "5 days in Paris"
    limit, cur = float(sys.argv[1]), sys.argv[2]
    request = " ".join(sys.argv[3:])
    result = asyncio.run(plan_with_budget(request, limit, cur, on_event=_print_event))
    print(f"\nSTATUS: {result['status']}")
    if result["plan"]:
        print(f"TOTAL: {result['plan'].total_cost:g} {result['plan'].currency}")
