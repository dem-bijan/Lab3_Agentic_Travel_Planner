"""Exercise 2: a critic agent that reviews a travel plan and returns a structured verdict."""

import asyncio
import json
from datetime import date

from pydantic import BaseModel, Field

from agent.llm import get_llm


class CriticVerdict(BaseModel):
    approved: bool = Field(description="True only if the plan has no blocking issue from the checklist.")
    issues: list[str] = Field(
        default_factory=list,
        description="Concrete problems, each pointing at the exact place (e.g. 'Day 3 has no activities'). "
                    "Empty if approved.",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="Specific changes that would fix the issues (e.g. 'use the budget style for accommodation').",
    )


CRITIC_PROMPT = """You are a strict reviewer of travel plans written by another agent.
Today's date is {today}. Weather marked as a forecast comes from a real forecast service.
Check the plan against the user's request and the constraints, using this checklist:

1. Days: the itinerary covers exactly the number of days requested, and every day has activities.
2. Places: every place is in (or a realistic day trip from) the destination.
3. Weather: if the plan mentions the weather, activities fit it (indoor options on rainy days,
   no midday outdoor activities in extreme heat).
4. Budget: there is a budget section; its breakdown adds up to its total; it is in the currency
   the user asked for.
5. Constraints: the plan respects every constraint given (for example a maximum budget).
6. Honesty: approximate or generic figures are presented as approximate.
7. Evidence: costs must agree with the TOOL EVIDENCE (the raw outputs of the budget and currency
   tools). A cost lower than the tool's estimate for the cheapest style, without a concrete reason
   (e.g. an activity removed), is an invented number: report it.

Approve only if nothing blocks the plan. Minor style preferences are NOT issues.
Every issue must be specific and actionable. Don't invent problems."""


async def critique(user_request: str, plan: str, constraints: dict | None = None,
                   evidence: list[dict] | None = None) -> CriticVerdict:
    # temperature 0: we want the same verdict for the same plan, not creativity.
    # method="function_calling" works with every OpenAI-compatible provider (Groq, Gemini, OpenAI).
    reviewer = get_llm(temperature=0).with_structured_output(CriticVerdict, method="function_calling")
    review_request = (
        f"USER REQUEST:\n{user_request}\n\n"
        f"CONSTRAINTS:\n{json.dumps(constraints or {}, ensure_ascii=False)}\n\n"
        f"TOOL EVIDENCE:\n{json.dumps(evidence or [], ensure_ascii=False)}\n\n"
        f"PLAN TO REVIEW:\n{plan}"
    )
    return await reviewer.ainvoke([
        {"role": "system", "content": CRITIC_PROMPT.format(today=date.today().isoformat())},
        {"role": "user", "content": review_request},
    ])


if __name__ == "__main__":
    # python -m agent.critic   → reviews a deliberately broken plan
    broken_plan = """# 3 days in Rome
Day 1: Colosseum, Roman Forum. Day 2: Vatican Museums.
Budget: accommodation $270, food $135, transport $27, activities $90. Total: $400."""
    verdict = asyncio.run(critique("Plan 3 days in Rome with a budget", broken_plan))
    print(verdict.model_dump_json(indent=2))
