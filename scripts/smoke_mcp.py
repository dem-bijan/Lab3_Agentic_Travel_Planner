"""Check the running MCP servers over the real protocol, without any LLM.

    python run_servers.py          # terminal 1
    python scripts/smoke_mcp.py    # terminal 2

For each server it: connects, lists the tools (name + description + input schema the
LLM will see), and calls the expected tool once with sample arguments.
It uses the plain MCP client (not LangChain), which shows that any MCP client can use the servers.
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp import ClientSession  # noqa: E402
from mcp.client.streamable_http import streamable_http_client  # noqa: E402

from config import MCP_SERVERS, mcp_url  # noqa: E402

SAMPLE_CALLS = {
    "travel-search-mcp": ("search_destination", {"destination": "Barcelona"}),
    "finance-mcp": ("estimate_budget", {"destination": "Barcelona", "days": 5}),
    "weather-mcp": ("get_weather", {"destination": "Barcelona", "start_date": "2027-04-10", "days": 3}),
    "currency-mcp": ("convert_currency", {"amount": 850, "from_currency": "USD", "to_currency": "EUR"}),
    "calculator-mcp": ("calculate", {"expression": "(85 + 45 + 10 + 30) * 5"}),
}


async def check(name: str) -> bool:
    url = mcp_url(name)
    tool_name, args = SAMPLE_CALLS[name]
    print(f"\n=== {name}  {url}")
    try:
        async with streamable_http_client(url) as (read, write, _), ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            for tool in tools:
                print(f"  tool  {tool.name}: {(tool.description or '').strip().splitlines()[0] if tool.description else '(no docstring!)'}")
                print(f"        inputs: {json.dumps(tool.inputSchema.get('properties', {}))}")
            if tool_name not in {t.name for t in tools}:
                print(f"  FAIL  expected a tool named {tool_name!r}")
                return False
            result = await session.call_tool(tool_name, args)
            text = " ".join(block.text for block in result.content if hasattr(block, "text"))
            print(f"  call  {tool_name}({args})")
            print(f"  ->    {text[:600]}")
            if result.isError:
                print("  FAIL  the tool raised an exception (return {'error': ...} instead)")
                return False
            return True
    except Exception as exc:  # connection refused, etc.
        print(f"  FAIL  {type(exc).__name__}: {exc}  (is it running? python run_servers.py)")
        return False


async def main() -> int:
    names = sys.argv[1:] or list(MCP_SERVERS)
    results = {name: await check(name) for name in names}
    print("\n" + "  ".join(f"{n}: {'ok' if ok else 'FAIL'}" for n, ok in results.items()))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
