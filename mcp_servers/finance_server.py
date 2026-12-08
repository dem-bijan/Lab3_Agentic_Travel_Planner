"""finance-mcp: itemised trip cost estimate from the cost table in fallback_data.py."""

from mcp.server.fastmcp import FastMCP

from config import MCP_HOST, mcp_port
from mcp_servers.fallback_data import CITIES, COST_CATEGORIES, DEFAULT_DAILY_COST_USD, STYLE_MULTIPLIERS

mcp = FastMCP("finance-mcp", host=MCP_HOST, port=mcp_port("finance-mcp"))


@mcp.tool()
def estimate_budget(destination: str, days: int, travelers: int = 1, style: str = "mid") -> dict:
    """Estimate the total cost of a trip in USD, itemised by category.

    Use this whenever the user wants a budget or cost estimate.
    Included: accommodation (shared double room), food, local transport and paid
    activities, for the whole trip and all travelers. NOT included: flights.

    Args:
        destination: city name, e.g. "Barcelona".
        days: number of days of the trip (at least 1).
        travelers: number of people (at least 1).
        style: "budget" (hostels, street food, free sights), "mid" (3-star hotels,
            restaurants) or "luxury" (4-5 star hotels, fine dining, private tours).

    Amounts are rough estimates in USD; convert them with the currency tool if the user
    wants another currency. "source" is "table" for a known city and "default" for a
    generic estimate (say so to the user).
    """
    style = style.strip().lower()
    if days < 1:
        return {"error": "days must be at least 1"}
    if travelers < 1:
        return {"error": "travelers must be at least 1"}
    if style not in STYLE_MULTIPLIERS:
        return {"error": f"style must be one of {', '.join(STYLE_MULTIPLIERS)}"}

    city = CITIES.get(destination.strip().lower())
    base_cost = city["daily_cost_usd"] if city else DEFAULT_DAILY_COST_USD
    multipliers = STYLE_MULTIPLIERS[style]

    per_person_per_day = {cat: round(base_cost[cat] * multipliers[cat], 2) for cat in COST_CATEGORIES}
    breakdown = {cat: round(cost * days * travelers, 2) for cat, cost in per_person_per_day.items()}

    return {
        "destination": destination.strip(),
        "days": days,
        "travelers": travelers,
        "style": style,
        "currency": "USD",
        "per_person_per_day": per_person_per_day,
        "breakdown": breakdown,
        "total": round(sum(breakdown.values()), 2),
        "source": "table" if city else "default",
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
