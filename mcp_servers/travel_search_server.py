"""travel-search-mcp: attractions and activities from Wikivoyage, with a curated fallback list."""

import re

from mcp.server.fastmcp import FastMCP

from config import MCP_HOST, mcp_port
from mcp_servers.common import ExternalAPIError, get_json
from mcp_servers.fallback_data import CITIES

mcp = FastMCP("travel-search-mcp", host=MCP_HOST, port=mcp_port("travel-search-mcp"))

WIKIVOYAGE_API = "https://en.wikivoyage.org/w/api.php"
MAX_ITEMS = 12          # everything we return goes into the LLM's context: keep it short
MIN_GOOD_RESULTS = 5    # fewer than this from Wikivoyage → add the curated list


def _listing_names(wikitext: str, kind: str) -> list[str]:
    """Names of {{see | name=... }} or {{do | name=... }} listings."""
    # The name is plain text or a wiki link, and a link can itself contain "|": [[Page|Text]]
    pattern = r"\{\{\s*" + kind + r"\s*\|[^}]*?\bname\s*=\s*((?:\[\[[^\]]*\]\]|[^|\n}])+)"
    names = []
    for raw in re.findall(pattern, wikitext, flags=re.IGNORECASE):
        name = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", raw)   # [[Page|Text]] → Text
        name = name.replace("'''", "").replace("''", "").strip()
        if name and name not in names:
            names.append(name)
    return names


def _from_wikivoyage(destination: str) -> tuple[list[str], list[str]]:
    data = get_json(WIKIVOYAGE_API, params={
        "action": "parse",
        "page": destination.strip().title(),
        "prop": "wikitext",
        "format": "json",
        "formatversion": 2,
        "redirects": 1,
    })
    wikitext = data["parse"]["wikitext"]    # KeyError if the page doesn't exist
    return _listing_names(wikitext, "see"), _listing_names(wikitext, "do")


def _prioritise(items: list[str], interests: str) -> list[str]:
    """Move items matching the user's interests to the front; never drop anything."""
    keywords = [w for w in re.split(r"[,\s]+", interests.lower()) if len(w) >= 3]
    if not keywords:
        return items
    matches = [item for item in items if any(k in item.lower() for k in keywords)]
    return matches + [item for item in items if item not in matches]


def _merge(primary: list[str], extra: list[str]) -> list[str]:
    return primary + [item for item in extra if item not in primary]


@mcp.tool()
def search_destination(destination: str, interests: str = "") -> dict:
    """Find tourist attractions (things to see) and activities (things to do) in a city.

    Call this at the start of planning so the itinerary is built on real places.

    Args:
        destination: city name, e.g. "Marrakesh".
        interests: optional, what the user likes, e.g. "museums, food, beaches";
            matching items are listed first.

    "source" is "wikivoyage" (live), "wikivoyage+fallback", "fallback" (curated list)
    or "none" (no data: plan from general knowledge and say so).
    """
    if not destination.strip():
        return {"error": "destination must not be empty"}

    attractions, activities, source = [], [], "none"
    try:
        attractions, activities = _from_wikivoyage(destination)
        if attractions or activities:
            source = "wikivoyage"
    except (ExternalAPIError, KeyError):
        pass

    # Big cities keep their listings on district pages, so the main page can be thin.
    city = CITIES.get(destination.strip().lower())
    if city and len(attractions) < MIN_GOOD_RESULTS:
        attractions = _merge(city["attractions"], attractions)
        activities = _merge(city["activities"], activities)
        source = "fallback" if source == "none" else "wikivoyage+fallback"

    return {
        "destination": destination.strip(),
        "source": source,
        "attractions": _prioritise(attractions, interests)[:MAX_ITEMS],
        "activities": _prioritise(activities, interests)[:MAX_ITEMS],
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
