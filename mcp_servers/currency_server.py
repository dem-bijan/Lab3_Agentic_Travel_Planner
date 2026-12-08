"""currency-mcp: convert amounts with live ECB rates (Frankfurter), falling back to a static table."""

from mcp.server.fastmcp import FastMCP

from config import MCP_HOST, mcp_port
from mcp_servers.common import ExternalAPIError, get_json
from mcp_servers.fallback_data import FALLBACK_RATES_PER_USD

mcp = FastMCP("currency-mcp", host=MCP_HOST, port=mcp_port("currency-mcp"))

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"


def _live_rate(from_code: str, to_code: str) -> float:
    """Units of to_code per 1 from_code, from the European Central Bank. Raises on any problem."""
    data = get_json(FRANKFURTER_URL, params={"base": from_code, "symbols": to_code})
    return float(data["rates"][to_code])     # KeyError if the ECB doesn't publish this currency


def _fallback_rate(from_code: str, to_code: str) -> float | None:
    """Cross rate through USD: (to per USD) / (from per USD)."""
    if from_code not in FALLBACK_RATES_PER_USD or to_code not in FALLBACK_RATES_PER_USD:
        return None
    return FALLBACK_RATES_PER_USD[to_code] / FALLBACK_RATES_PER_USD[from_code]


@mcp.tool()
def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    """Convert an amount of money from one currency to another.

    Use this when the user wants prices in a currency other than USD (the budget tool
    returns USD), e.g. euros (EUR) or Moroccan dirhams (MAD).
    Currencies are ISO 4217 codes such as USD, EUR, GBP, MAD, JPY.

    Returns {"amount", "from", "to", "rate", "converted", "source"} where source is
    "ecb" (live European Central Bank rate), "fallback" (approximate static rate:
    tell the user) or "identity" (same currency). On bad input returns {"error": ...}.
    """
    from_code = from_currency.strip().upper()
    to_code = to_currency.strip().upper()
    if amount < 0:
        return {"error": "amount must not be negative"}

    if from_code == to_code:
        rate, source = 1.0, "identity"
    else:
        try:
            rate, source = _live_rate(from_code, to_code), "ecb"
        except (ExternalAPIError, KeyError, ValueError):
            rate, source = _fallback_rate(from_code, to_code), "fallback"
            if rate is None:
                return {"error": f"unknown currency: {from_code} or {to_code}"}

    return {
        "amount": amount,
        "from": from_code,
        "to": to_code,
        "rate": round(rate, 6),
        "converted": round(amount * rate, 2),
        "source": source,
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
