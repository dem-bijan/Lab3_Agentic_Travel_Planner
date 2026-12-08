"""Acceptance checks for travel-search-mcp."""

import importlib

import pytest

from conftest import has_error

ts = importlib.import_module("mcp_servers.travel_search_server")


def test_offline_known_city(offline):
    result = ts.search_destination("Barcelona")
    assert not has_error(result), result
    assert result["source"] == "fallback"
    assert "Sagrada Família" in result["attractions"]
    assert result["activities"]


def test_offline_unknown_city_does_not_crash(offline):
    result = ts.search_destination("Ouarzazate")
    assert result["source"] == "none"
    assert result["attractions"] == [] and result["activities"] == []


def test_empty_destination_returns_error(offline):
    assert has_error(ts.search_destination("   "))


@pytest.mark.live
def test_live_wikivoyage(online):
    result = ts.search_destination("Marrakesh")
    assert result["source"] == "wikivoyage", result
    assert len(result["attractions"]) >= 3
    assert all(isinstance(x, str) and x == x.strip() for x in result["attractions"])
