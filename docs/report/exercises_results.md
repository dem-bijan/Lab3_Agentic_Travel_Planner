# Exercise results (lab section 9)

All runs used `openai/gpt-oss-120b` on Groq's free tier on 2026-12-08. The raw logs are in [runs/](runs/) and the screenshots in [screenshots/](screenshots/).

## Exercise 1 — Display each tool call in the GUI

**Implementation.** `agent/travel_agent.py::stream_travel_agent()` runs the agent with `astream(stream_mode="updates")` and turns each step into a plain event:

| Event | Content |
|---|---|
| `tool_call` | tool name, arguments chosen by the model, call id |
| `tool_result` | the tool's output (parsed JSON, including its `source`) |
| `answer` | the final Markdown plan |
| `plan` | the plan's key numbers (`PlanFacts`), used by Exercise 3 |

The agent package never imports Streamlit. `app.py` passes a callback (`RunView`) that writes each event into an `st.status` box as it arrives. One box per round, tool arguments inline, results collapsible, sources visible, and a summary line "Tools used: search_destination ×1, get_weather ×1, estimate_budget ×1".

**Result.** Tool calls appear live while the agent works ([02_live_tool_calls.jpg](screenshots/02_live_tool_calls.jpg)). The finished round shows every call, the budget check and the critic's verdict ([03_round_review.jpg](screenshots/03_round_review.jpg)).

## Exercise 2 — Critic agent that validates itineraries

**Implementation.** `agent/critic.py`: a second LLM role, temperature 0, with forced structured output `CriticVerdict(approved, issues, suggestions)`. Its checklist covers day count, places, weather fit, budget consistency and currency, constraints, honesty about approximations, and agreement with the tool evidence.

**Results.**

| Test | Verdict |
|---|---|
| Deliberately broken Rome plan (3 days asked, 2 written; lines sum to 522 USD, total says 400) | rejected: "Day 3 has no activities listed…", "The budget breakdown does not add up: $270 + $135 + $27 + $90 = $522, but the stated total is $400." |
| Barcelona, lab example | approved (850 USD) |
| Paris, round 1 | rejected: activity prices did not add up to the subtotal; a recommended transport pass was missing from the budget |
| Paris, round 2 (after feedback) | approved (534 USD) |

## Exercise 3 — Enforce a budget constraint and re-plan automatically

**Implementation.** `agent/planner.py::plan_with_budget()`:

1. Give the coordinator the request + the limit as a hard constraint.
2. Read the plan's total back into a small schema (`PlanFacts`) and compare it to the limit **in Python**.
3. Ask the critic, giving it the plan, the constraints, and the raw outputs of the budget and currency tools as evidence.
4. If either check fails, send the budget gap + the critic's issues and suggestions back as feedback, and plan again.
5. Stop at approval or after `max_rounds` (3), and return the best attempt (within budget first, then cheapest).

**Results.**

| Scenario | Result | What happened |
|---|---|---|
| Barcelona 5 days, no limit | approved, 1 round | 850 USD |
| Paris 5 days, max 600 USD | approved, 2 rounds | Round 1 at 520.5 USD was within budget but the critic found inconsistent activity costs; round 2 fixed them with the calculator: 534 USD |
| Dubai 4 days luxury, max 1000 USD | approved, 1 round | the agent read the limit, checked the luxury estimate, downgraded itself: 848 USD ([05_dubai_budget.jpg](screenshots/05_dubai_budget.jpg)) |
| Dubai 4 days, max 300 USD, critic **without** tool evidence | approved, 3 rounds | **Flaw found:** the agent "fitted" 300 USD by writing costs below its own `estimate_budget` result (about 412 USD in budget style). The critic couldn't know. Log: [runs/ex3_dubai_300usd_before_evidence_fix.txt](runs/ex3_dubai_300usd_before_evidence_fix.txt) |
| Dubai 4 days, max 300 USD, critic **with** tool evidence | approved, 1 round | **Still wrong:** 280 USD, below the tool's floor; the LLM critic saw the evidence and approved anyway. Log: [runs/ex3_dubai_300usd_critic_with_evidence.txt](runs/ex3_dubai_300usd_critic_with_evidence.txt) |
| Dubai 4 days, max 300 USD, **deterministic floor check** in code | best_effort after 3 rounds | Round 1: 260 USD flagged "costs were invented" (floor 322.4 USD = cheapest accommodation + food + transport). Round 2: honest 412.4 USD, over the limit. Round 3: still over → stops and reports that the trip doesn't fit. Log: [runs/ex3_dubai_300usd.txt](runs/ex3_dubai_300usd.txt) |

**Lesson.** A budget check on the number the LLM reports is only as good as that number. Showing the LLM critic the tool outputs was **not** enough: it still approved invented costs. What fixed it was a check in code (`planner._check_against_tools`): a plan may only go below the cheapest `estimate_budget` result by dropping paid activities. Anything that must hold belongs in code, not in a prompt. The same run exposed one more bug: the "best attempt" was the cheapest round, which was the invented one. `best_attempt()` now ranks honest rounds first (covered by a unit test).

## Resilience check — one MCP server down

With `weather-mcp` stopped, the agent loaded the four other tools, warned "Unreachable tool servers: weather-mcp", and the plan told the user the forecast service was unavailable and gave typical December values instead. Log: [runs/resilience_weather_server_down.txt](runs/resilience_weather_server_down.txt).
