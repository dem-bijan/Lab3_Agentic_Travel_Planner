# Lab 3 — Agentic Travel Planning Assistant (LangChain + MCP)

A LangChain agent that plans trips by choosing, on its own, among five tools that each run as an independent **MCP server** (destination search, budget, weather, currency, calculator), with a **Streamlit** GUI, a **critic** agent and automatic **re-planning** under a budget.

Lab handout: `Lab3_Agentic_AI.pdf` (*Building an Agentic Travel Planning Assistant*).

## Report

| Deliverable | File |
|---|---|
| Full lab report (PDF, with diagrams and screenshots) | [docs/report/Lab3_Agentic_Travel_Planner_Report.pdf](docs/report/Lab3_Agentic_Travel_Planner_Report.pdf) |
| Discussion questions (lab section 10) | [docs/report/discussion_answers.md](docs/report/discussion_answers.md) |
| Exercise results (lab section 9) | [docs/report/exercises_results.md](docs/report/exercises_results.md) |
| Raw run logs | [docs/report/runs/](docs/report/runs/) |
| Diagrams (Graphviz sources + PDF/PNG) | [docs/report/diagrams/](docs/report/diagrams/) |
| GUI screenshots | [docs/report/screenshots/](docs/report/screenshots/) |
| LaTeX source of the report | [docs/report/latex/](docs/report/latex/) |

## Project structure

| Path | Content |
|---|---|
| `mcp_servers/` | the five MCP tool servers (`*_server.py`), HTTP helper, offline data |
| `agent/llm.py` | chat model configured from `.env` |
| `agent/mcp_client.py` | tool discovery from every MCP server |
| `agent/travel_agent.py` | coordinator agent (ReAct), live event stream, plan facts extraction |
| `agent/critic.py` | critic agent (Exercise 2) |
| `agent/planner.py` | budget constraint and re-planning loop (Exercise 3) |
| `app.py` | Streamlit GUI, live tool calls (Exercise 1) |

## Supporting files

| File | Purpose |
|---|---|
| `requirements.txt` | dependencies (note: `mcp<2`, because `langchain-mcp-adapters` doesn't support mcp 2.x yet) |
| `.env.example` | LLM settings (Groq by default; Gemini / OpenAI / Ollama ready to uncomment) |
| `config.py` | the five servers: names, modules, ports 8001–8005, `mcp_url()` |
| `mcp_servers/common.py` | `get_json()` HTTP helper, `ExternalAPIError`, `LAB3_OFFLINE` switch |
| `mcp_servers/fallback_data.py` | 12 cities: attractions, activities, daily costs, monthly climate; FX rates; weather codes |
| `run_servers.py` | starts every MCP server, logs to `logs/` |
| `scripts/smoke_mcp.py` | calls each running server over real MCP (no LLM) |
| `tests/` | 52 offline + 5 live checks (`pytest`, `pytest -m live`) |

## Quick start

```bash
source venv/bin/activate
cp .env.example .env        # then paste your Groq key into .env
pytest                      # 52 offline checks
python run_servers.py       # terminal 1: MCP servers
streamlit run app.py        # terminal 2: GUI at http://localhost:8501
```

## Architecture

```
Streamlit GUI (app.py)
   │
   ▼
planner.py ── budget check + critic.py ── re-plan loop (Ex. 2, 3)
   │
   ▼
travel_agent.py: LangChain coordinator (create_agent, ReAct) ◀──▶ LLM (OpenAI-compatible)
   │  MultiServerMCPClient (streamable HTTP)
   ▼
travel-search :8001 · finance :8002 · weather :8003 · currency :8004 · calculator :8005
   │                                   │                 │
Wikivoyage                        Open-Meteo        Frankfurter (ECB)     (+ offline fallback data)
```
