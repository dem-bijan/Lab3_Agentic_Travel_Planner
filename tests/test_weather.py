"""Acceptance checks for weather-mcp."""

from datetime import date, timedelta

import importlib

import pytest

from conftest import has_error

wx = importlib.import_module("mcp_servers.weather_server")

DAY_KEYS = {"date", "temp_max_c", "temp_min_c", "precipitation_mm", "summary"}


def test_offline_uses_climate_table(offline):
    result = wx.get_weather("Barcelona", "2027-07-10", 3)
    assert not has_error(result), result
    assert result["source"] == "climate"
    assert [d["date"] for d in result["days"]] == ["2027-07-10", "2027-07-11", "2027-07-12"]
    for day in result["days"]:
        assert DAY_KEYS <= set(day)
        assert day["temp_max_c"] == pytest.approx(29)  # July average high in fallback_data
        assert day["temp_min_c"] == pytest.approx(20)
    assert isinstance(result["advice"], str) and result["advice"]


def test_offline_unknown_city_does_not_crash(offline):
    result = wx.get_weather("Ouarzazate", "2027-03-01", 2)
    assert isinstance(result, dict)
    assert has_error(result) or result["source"] == "none"


@pytest.mark.parametrize("start, days", [("next friday", 3), ("2027-02-30", 3), ("2027-03-01", 0), ("2027-03-01", 31)])
def test_bad_input_returns_error(offline, start, days):
    assert has_error(wx.get_weather("Paris", start, days))


@pytest.mark.live
def test_live_forecast_for_next_days(online):
    start = (date.today() + timedelta(days=1)).isoformat()
    result = wx.get_weather("Barcelona", start, 3)
    assert result["source"] == "forecast", result
    assert len(result["days"]) == 3


@pytest.mark.live
def test_live_far_future_uses_last_year(online):
    start = (date.today() + timedelta(days=120)).isoformat()
    result = wx.get_weather("Lisbon", start, 3)
    assert result["source"] == "historical", result
    assert len(result["days"]) == 3
