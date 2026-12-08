"""Discover the tools of every MCP server listed in config.py and expose them as LangChain tools."""

import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

from config import MCP_SERVERS, mcp_url


def build_client() -> MultiServerMCPClient:
    connections = {
        name: {"transport": "streamable_http", "url": mcp_url(name)}   # client side: underscore
        for name in MCP_SERVERS
    }
    return MultiServerMCPClient(connections)


async def load_tools() -> tuple[list, list[str]]:
    """Return (tools from every reachable server, names of the servers that could not be reached).

    Loading server by server means one server being down doesn't take the whole agent down:
    the agent simply has fewer tools, and we can tell it (and the user) which ones are missing.
    """
    client = build_client()
    tools, unavailable = [], []
    for name in MCP_SERVERS:
        try:
            tools.extend(await client.get_tools(server_name=name))
        except Exception:      # connection refused, timeout... (may arrive wrapped in an ExceptionGroup)
            unavailable.append(name)
    return tools, unavailable


async def _demo() -> None:
    tools, unavailable = await load_tools()
    for tool in tools:
        print(f"- {tool.name}: {tool.description.splitlines()[0]}")
        print(f"    args: {tool.args}")
    if unavailable:
        print("Unavailable servers:", ", ".join(unavailable))
    calculator = next((t for t in tools if t.name == "calculate"), None)
    if calculator:
        print("calculate ->", await calculator.ainvoke({"expression": "(85 + 45 + 10 + 30) * 5"}))


if __name__ == "__main__":
    asyncio.run(_demo())     # python -m agent.mcp_client
