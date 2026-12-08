"""Shared settings: which MCP servers exist, which module runs each, which port each uses.

run_servers.py, scripts/smoke_mcp.py and agent/mcp_client.py all read from here, so the
ports are defined in one place.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")

# name (as in the lab's Table 1) -> Python module + port.
# Run one server on its own with:  python -m mcp_servers.finance_server
MCP_SERVERS: dict[str, dict] = {
    "travel-search-mcp": {"module": "mcp_servers.travel_search_server", "port": 8001},
    "finance-mcp": {"module": "mcp_servers.finance_server", "port": 8002},
    "weather-mcp": {"module": "mcp_servers.weather_server", "port": 8003},
    "currency-mcp": {"module": "mcp_servers.currency_server", "port": 8004},
    "calculator-mcp": {"module": "mcp_servers.calculator_server", "port": 8005},
}


def mcp_port(name: str) -> int:
    """Port for one server, e.g. mcp_port("finance-mcp") -> 8002."""
    return MCP_SERVERS[name]["port"]


def mcp_url(name: str) -> str:
    """Streamable-HTTP endpoint of one server. FastMCP serves it under /mcp."""
    return f"http://{MCP_HOST}:{mcp_port(name)}/mcp"
