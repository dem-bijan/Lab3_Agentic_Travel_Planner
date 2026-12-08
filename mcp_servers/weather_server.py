"""weather-mcp: forecast, last year's weather, or climate averages for the trip dates (Open-Meteo)."""

import calendar
from datetime import date, timedelta

from mcp.server.fastmcp import FastMCP

from config import MCP_HOST, mcp_port
from mcp_servers.common import ExternalAPIError, get_json
from mcp_servers.fallback_data import CITIES, WMO_CODES

mcp = FastMCP("weather-mcp", host=MCP_HOST, port=mcp_port("weather-mcp"))

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY_FIELDS = "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code"
FORECAST_HORIZON_DAYS = 15     # Open-Meteo forecasts today + 15 days
ARCHIVE_DELAY_DAYS = 7         # the archive lags a few days behind today
MAX_DAYS = 30


def _shift_years(day: date, years: int) -> date:
    """Same day `years` years earlier; 29 February becomes 28 February."""
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def _geocode(destination: str) -> tuple[float, float]:
    data = get_json(GEOCODING_URL, params={"name": destination, "count": 1})
    place = data["results"][0]          # KeyError when nothing matches
    return place["latitude"], place["longitude"]


def _fetch_daily(url: str, lat: float, lon: float, start: date, end: date) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": DAILY_FIELDS,
        "timezone": "auto",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
    }
    return get_json(url, params=params)["daily"]


def _online(destination: str, start: date, days: int) -> tuple[str, list[dict]]:
    end = start + timedelta(days=days - 1)
    today = date.today()
    lat, lon = _geocode(destination)

    if start >= today and end <= today + timedelta(days=FORECAST_HORIZON_DAYS):
        source, daily = "forecast", _fetch_daily(FORECAST_URL, lat, lon, start, end)
    else:
        # Too far ahead (or in the past): use the same dates in the most recent year the archive has.
        years = 0
        while _shift_years(end, years) > today - timedelta(days=ARCHIVE_DELAY_DAYS):
            years += 1
        daily = _fetch_daily(ARCHIVE_URL, lat, lon, _shift_years(start, years), _shift_years(end, years))
        source = "historical"

    result = []
    for i in range(days):
        code = daily["weather_code"][i]
        result.append({
            "date": (start + timedelta(days=i)).isoformat(),   # the trip's date, even for historical data
            "temp_max_c": daily["temperature_2m_max"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "precipitation_mm": daily["precipitation_sum"][i],
            "summary": WMO_CODES.get(code, "unknown") if code is not None else "unknown",
        })
    return source, result


def _from_climate(city: dict, start: date, days: int) -> list[dict]:
    """Monthly averages, using each day's own month (a trip can cross a month boundary)."""
    result = []
    for i in range(days):
        day = start + timedelta(days=i)
        month = day.month - 1
        rain_days = city["climate"]["rain_days"][month]
        days_in_month = calendar.monthrange(day.year, day.month)[1]
        result.append({
            "date": day.isoformat(),
            "temp_max_c": city["climate"]["high_c"][month],
            "temp_min_c": city["climate"]["low_c"][month],
            "precipitation_mm": None,
            "summary": f"typical for {calendar.month_name[day.month]}: rain on about "
                       f"{round(100 * rain_days / days_in_month)}% of days",
            "rain_chance": rain_days / days_in_month,
        })
    return result


def _is_rainy(day: dict) -> bool:
    if day.get("precipitation_mm") is not None:
        return day["precipitation_mm"] >= 2
    return day.get("rain_chance", 0) >= 0.4


def _advice(days: list[dict]) -> str:
    """Simple rules the agent can act on: indoor vs outdoor, heat, cold."""
    if not days:
        return "No weather data available: plan a mix of indoor and outdoor activities."
    avg_high = sum(d["temp_max_c"] for d in days) / len(days)
    rainy = sum(_is_rainy(d) for d in days)
    tips = []
    if rainy > len(days) / 2:
        tips.append("Rain is likely on most days: prefer museums, markets and other indoor activities, "
                    "and keep outdoor visits flexible.")
    elif rainy:
        tips.append(f"Rain is possible on {rainy} of {len(days)} days: put indoor activities on those days.")
    else:
        tips.append("Mostly dry: good for outdoor sightseeing.")
    if avg_high >= 32:
        tips.append("Very hot: plan outdoor visits early in the morning or late afternoon.")
    elif avg_high <= 8:
        tips.append("Cold: pack warm clothes and favour indoor activities in the evening.")
    elif avg_high <= 15:
        tips.append("Cool: bring a jacket.")
    return " ".join(tips)


@mcp.tool()
def get_weather(destination: str, start_date: str, days: int) -> dict:
    """Get the weather for the trip dates, to decide between outdoor and indoor activities.

    Use this when the plan includes outdoor activities (beaches, parks, walking tours,
    excursions) or the user asks about the weather.

    Args:
        destination: city name, e.g. "Barcelona".
        start_date: first day of the trip, YYYY-MM-DD. If the user gave no date, use a
            date in the near future; if they gave only a month, use the 1st of that month.
        days: number of days (1 to 30).

    "source" tells you how reliable it is: "forecast" (real forecast, next ~2 weeks),
    "historical" (the same dates last year, as typical weather), "climate" (monthly
    averages) or "none" (no data). "advice" summarises what it means for activities.
    """
    try:
        start = date.fromisoformat(start_date)
    except ValueError:
        return {"error": "start_date must be a real date in YYYY-MM-DD format"}
    if not 1 <= days <= MAX_DAYS:
        return {"error": f"days must be between 1 and {MAX_DAYS}"}
    if start < date.today():
        # LLMs often pick "July" of the current year even when it's already December.
        # The prompt asks for future dates, but only the tool can guarantee it.
        return {"error": f"start_date {start} is in the past (today is {date.today()}). "
                         f"Trips are in the future: did you mean {_shift_years(start, -1)}?"}

    try:
        source, day_list = _online(destination, start, days)
    except (ExternalAPIError, KeyError, IndexError, TypeError):
        city = CITIES.get(destination.strip().lower())
        if city:
            source, day_list = "climate", _from_climate(city, start, days)
        else:
            source, day_list = "none", []

    return {"destination": destination.strip(), "source": source, "days": day_list, "advice": _advice(day_list)}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
