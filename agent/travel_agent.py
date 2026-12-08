"""The coordinator agent: a ReAct loop that picks MCP tools on its own and writes the travel plan."""

import asyncio
import json
import sys
from collections.abc import AsyncIterator
from datetime import date

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ModelRetryMiddleware
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.mcp_client import load_tools

SYSTEM_PROMPT = """You are a travel planning agent. Today's date is {today}.

Your job: turn the user's request into a practical travel plan with
1. a day-by-day itinerary (morning / afternoon / evening),
2. a budget: breakdown by category and a total,
3. short weather notes when you checked the weather.

You have tools. Decide yourself which ones a request needs:
- search_destination: use it to ground the itinerary in real places instead of memory.
- estimate_budget: use it for any cost estimate. It returns USD and does not include flights.
- convert_currency: only when the user wants amounts in another currency than USD
  (e.g. euros, dirhams). Convert the totals you present.
- get_weather: when the plan depends on being outdoors (beaches, parks, walking tours,
  excursions) or the user asks about weather. If the user gave no dates, assume the trip
  starts in 7 days; if they gave only a month, use the 1st of that month (or the 15th for
  "mid-month"). Trips are always in the future: if that date has already passed this year,
  use next year. Adapt activities
  to the "advice" it returns (indoor options on rainy days, early starts when very hot).
- calculate: for ANY arithmetic (sums, per-day costs, totals after conversion). Never do
  arithmetic in your head.

Rules:
- If a tool result has "source" equal to "fallback", "default", "climate", "historical"
  or "none", tell the user which figures are approximate and why.
- If a tool returns an "error", fix your arguments and try again, or continue without it.
- Don't invent prices: use the tool numbers. Budget figures are estimates: present them as
  estimates, never as exact quotes.
- A "forecast" weather source is a real weather forecast for those dates.
- Answer in clear Markdown. Stay on the topic of travel planning.
- Always end the budget section with one line: "**Total: <amount> <CURRENCY CODE>**",
  in the currency the user asked for (USD if they didn't say).
"""


class PlanFacts(BaseModel):
    """Key numbers read back from a finished travel plan."""

    destination: str = Field(description="City of the trip.")
    days: int = Field(description="Number of days covered by the itinerary.")
    total_cost: float = Field(description="The trip's total cost as written on the plan's 'Total' line.")
    currency: str = Field(description="ISO 4217 code of that total, e.g. USD or EUR.")
    approximate: bool = Field(description="True if the plan says some figures are approximate or estimated.")


class TravelPlan(PlanFacts):
    """PlanFacts plus the Markdown plan itself."""

    itinerary_markdown: str


async def extract_plan(answer: str) -> TravelPlan:
    """Exercise 3 needs a number it can check, so read the facts back from the Markdown answer.

    Why not make the agent itself return the schema (response_format)? In testing, the model
    sometimes called the schema tool under a wrong name (the provider then rejects the request)
    or cut the long Markdown short inside the JSON. A separate, forced structured-output call
    on a small schema is more reliable.
    """
    reader = get_llm(temperature=0).with_structured_output(PlanFacts, method="function_calling")
    facts = await reader.ainvoke([
        {"role": "system", "content": "Extract the requested facts from this travel plan. Copy numbers exactly."},
        {"role": "user", "content": answer},
    ])
    return TravelPlan(**facts.model_dump(), itinerary_markdown=answer)


MAX_MODEL_CALLS = 15


def _should_retry(exc: Exception) -> bool:
    message = str(exc).lower()
    return "tool call validation failed" in message or "rate limit" in message or "timeout" in message


def build_system_prompt(unavailable: list[str]) -> str:
    prompt = SYSTEM_PROMPT.format(today=date.today().isoformat())
    if unavailable:
        prompt += ("\nThese tool servers are currently unreachable: " + ", ".join(unavailable)
                   + ". Plan without them and tell the user what is missing.\n")
    return prompt


async def build_agent():
    tools, unavailable = await load_tools()
    if not tools:
        raise RuntimeError("No MCP server is reachable. Start them with: python run_servers.py")
    agent = create_agent(
        model=get_llm(),
        tools=tools,
        system_prompt=build_system_prompt(unavailable),
        middleware=[
            # Groq checks tool arguments on its side and rejects the whole request if the model
            # produced a malformed call ("tool call validation failed"). Asking again usually works.
            ModelRetryMiddleware(max_retries=3, retry_on=_should_retry, on_failure="error"),
            # A hard ceiling on LLM calls per request: no runaway loops (and no runaway bill).
            ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS, exit_behavior="end"),
        ],
    )
    return agent, unavailable


def _tool_output(message):
    """A ToolMessage's content as a Python object when it is JSON (our tools return dicts), else text."""
    try:
        return json.loads(message.text)
    except ValueError:
        return message.text


async def stream_travel_agent(user_request: str, with_facts: bool = False) -> AsyncIterator[dict]:
    """Run the agent and yield one simple event per step, as soon as it happens.

    Events:
      {"type": "warning", "text": ...}                          a tool server is unreachable
      {"type": "tool_call", "id", "name", "args"}               the model decided to call a tool
      {"type": "tool_result", "id", "name", "output"}           what the tool returned
      {"type": "answer", "text": ...}                           the final answer (Markdown)
      {"type": "plan", "plan": TravelPlan}                       its key facts (only if with_facts=True)
    No Streamlit in here: any UI (or a test, or the terminal) can consume these events.
    """
    agent, unavailable = await build_agent()
    if unavailable:
        yield {"type": "warning", "text": "Unreachable tool servers: " + ", ".join(unavailable)}

    inputs = {"messages": [{"role": "user", "content": user_request}]}
    async for chunk in agent.astream(inputs, stream_mode="updates"):
        for node, update in chunk.items():            # node is "model" or "tools"
            for message in (update or {}).get("messages", []):
                if message.type == "ai" and message.tool_calls:
                    for call in message.tool_calls:   # the model may ask for several tools at once
                        yield {"type": "tool_call", "id": call["id"], "name": call["name"], "args": call["args"]}
                elif message.type == "ai":
                    yield {"type": "answer", "text": message.text}
                    if with_facts:
                        yield {"type": "plan", "plan": await extract_plan(message.text)}
                elif message.type == "tool":
                    yield {"type": "tool_result", "id": message.tool_call_id, "name": message.name,
                           "output": _tool_output(message)}


async def run_travel_agent_async(user_request: str) -> dict:
    """Collect the whole stream: the final answer plus every event (useful for tests and the CLI)."""
    events = [event async for event in stream_travel_agent(user_request)]
    answer = next((e["text"] for e in reversed(events) if e["type"] == "answer"), "")
    return {"answer": answer, "events": events}


def run_travel_agent(user_request: str) -> str:
    """Lab step 7.5: synchronous entry point that returns the final plan."""
    return asyncio.run(run_travel_agent_async(user_request))["answer"]


async def _print_stream(request: str) -> None:
    async for event in stream_travel_agent(request):
        if event["type"] == "tool_call":
            print(f"TOOL CALL  {event['name']}({event['args']})")
        elif event["type"] == "tool_result":
            print(f"RESULT     {event['name']}: {json.dumps(event['output'], ensure_ascii=False)[:150]}...")
        elif event["type"] == "warning":
            print("WARNING   ", event["text"])
        else:
            print("\n" + event["text"])


if __name__ == "__main__":
    # python -m agent.travel_agent "Plan a weekend in Lisbon"
    request = " ".join(sys.argv[1:]) or "Plan a 5-day trip to Barcelona with an estimated budget and suggested activities."
    asyncio.run(_print_stream(request))
