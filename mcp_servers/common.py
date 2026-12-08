"""HTTP helper shared by the MCP servers.

Use get_json() for every external API call. It:
  - sends a generic User-Agent (Wikimedia rejects requests without one),
  - times out after a few seconds instead of hanging the agent,
  - raises ExternalAPIError for ANY failure (network, HTTP status, bad JSON),
  - fails immediately when LAB3_OFFLINE=1, so tests can force the fallback path.

Each server calls get_json() and, on ExternalAPIError, uses fallback_data.
"""

import os

import httpx

USER_AGENT = "lab3-travel-agent/0.1 (course lab; python-httpx)"
DEFAULT_TIMEOUT = 8.0


class ExternalAPIError(Exception):
    """Any failure talking to an external API. Catch this and fall back."""


def offline() -> bool:
    return os.getenv("LAB3_OFFLINE", "0") == "1"


def get_json(url: str, params: dict | None = None, timeout: float = DEFAULT_TIMEOUT):
    """GET url with query params and return the decoded JSON body."""
    if offline():
        raise ExternalAPIError("LAB3_OFFLINE=1: external calls disabled")
    try:
        response = httpx.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            follow_redirects=True,
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ExternalAPIError(f"{url}: {exc}") from exc
