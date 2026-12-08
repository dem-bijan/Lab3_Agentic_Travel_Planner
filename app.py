"""Streamlit GUI for the agentic travel planner (lab section 8 + exercises 1, 2 and 3).

    python run_servers.py      # terminal 1
    streamlit run app.py       # terminal 2 → http://localhost:8501
"""

import asyncio
import json
import socket

import streamlit as st

from agent.llm import describe_llm
from agent.planner import plan_with_budget
from config import MCP_HOST, MCP_SERVERS

EXAMPLE = "Plan a 5-day trip to Barcelona with an estimated budget and suggested activities."
CURRENCIES = ["USD", "EUR", "GBP", "MAD", "JPY", "CHF", "CAD"]


def server_is_up(port: int) -> bool:
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((MCP_HOST, port)) == 0


def short(value, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + "…"


class RunView:
    """Turns the planner's events into Streamlit elements, live (Exercise 1)."""

    def __init__(self, container):
        self.container = container
        self.status = None
        self.calls: dict[str, str] = {}     # tool_call_id → tool name
        self.tool_counts: dict[str, int] = {}

    def __call__(self, event: dict) -> None:
        kind = event["type"]
        if kind == "round_start":
            if self.status is not None:
                self.status.update(state="complete", expanded=False)
            self.status = self.container.status(f"Round {event['round']}: planning…", expanded=True)
        elif kind == "warning":
            self.status.warning(event["text"])
        elif kind == "tool_call":
            self.calls[event["id"]] = event["name"]
            self.tool_counts[event["name"]] = self.tool_counts.get(event["name"], 0) + 1
            self.status.markdown(f"🔧 **{event['name']}** `{short(event['args'])}`")
        elif kind == "tool_result":
            output = event["output"]
            source = output.get("source") if isinstance(output, dict) else None
            label = f"↳ result of {event['name']}" + (f" (source: {source})" if source else "")
            if isinstance(output, dict) and "error" in output:
                self.status.markdown(f"⚠️ {label}: `{output['error']}`")
            else:
                self.status.caption(label)
                self.status.json(output, expanded=False)
        elif kind == "plan":
            plan = event["plan"]
            self.status.markdown(f"📝 Plan written: **{plan.days} days, total {plan.total_cost:g} {plan.currency}**")
        elif kind == "review":
            verdict = event["verdict"]
            icon = "✅" if event["budget_ok"] else "❌"
            self.status.markdown(f"{icon} **Budget check:** {event['budget_note']}")
            if verdict.approved:
                self.status.markdown("✅ **Critic:** approved")
            else:
                self.status.markdown("❌ **Critic:** rejected\n" + "\n".join(f"- {i}" for i in verdict.issues))
            approved = event["budget_ok"] and verdict.approved
            self.status.update(label=f"Round {event['round']}: " + ("approved" if approved else "needs changes"),
                               state="complete" if approved else "error", expanded=not approved)


st.set_page_config(page_title="Agentic Travel Planner (MCP)", page_icon="🧭", layout="wide")

with st.sidebar:
    st.header("System")
    st.caption(f"LLM: `{describe_llm()}`")
    st.subheader("MCP tool servers")
    for name, spec in MCP_SERVERS.items():
        st.markdown(f"{'🟢' if server_is_up(spec['port']) else '🔴'} `{name}` :{spec['port']}")
    st.caption("Start them with `python run_servers.py`.")
    max_rounds = st.slider("Max planning rounds", 1, 4, 3)

st.title("🧭 Agentic Travel Planner (MCP)")
st.write("A LangChain agent picks its own tools from five MCP servers, a critic reviews the plan, "
         "and the plan is redone automatically if it breaks your budget.")

query = st.text_area("Describe your trip", placeholder=EXAMPLE, height=90)
col_budget, col_currency, col_button = st.columns([2, 1, 1], vertical_alignment="bottom")
max_budget = col_budget.number_input("Max budget (0 = no limit)", min_value=0.0, step=50.0, value=0.0)
currency = col_currency.selectbox("Currency", CURRENCIES)
go = col_button.button("Plan My Trip", type="primary", use_container_width=True)

if go:
    request = query.strip() or EXAMPLE
    st.subheader("Agent activity")
    view = RunView(st.container())
    try:
        result = asyncio.run(plan_with_budget(request, max_budget or None, currency,
                                              max_rounds=max_rounds, on_event=view))
    except Exception as exc:   # show something useful instead of a stack trace
        st.error(f"The planner stopped: {exc}")
        st.info("Check that the MCP servers are running (sidebar) and that LLM_API_KEY is set in .env.")
        st.stop()
    if view.status is not None:
        view.status.update(expanded=False)
    st.session_state["result"] = result
    st.session_state["tool_counts"] = view.tool_counts

result = st.session_state.get("result")
if result and result["plan"]:
    plan = result["plan"]
    rounds = len(result["rounds"])
    if result["status"] == "approved":
        st.success(f"Approved after {rounds} round(s). Total: {plan.total_cost:g} {plan.currency}")
    else:
        st.warning(f"No plan passed every check after {rounds} round(s); showing the best attempt "
                   f"(total {plan.total_cost:g} {plan.currency}).")
    counts = st.session_state.get("tool_counts", {})
    if counts:
        st.caption("Tools used: " + ", ".join(f"{name} ×{n}" for name, n in counts.items()))
    st.subheader("Travel Plan")
    st.markdown(plan.itinerary_markdown)
elif result:
    st.error("The agent did not produce a plan.")
