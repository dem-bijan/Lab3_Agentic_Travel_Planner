"""Shared fixtures for the acceptance checks."""

import pytest


@pytest.fixture
def offline(monkeypatch):
    """Make mcp_servers.common.get_json fail, so tools must use fallback data."""
    monkeypatch.setenv("LAB3_OFFLINE", "1")


@pytest.fixture
def online(monkeypatch):
    monkeypatch.setenv("LAB3_OFFLINE", "0")


def has_error(result) -> bool:
    return isinstance(result, dict) and "error" in result
