"""Acceptance checks for currency-mcp."""

import importlib

import pytest

from conftest import has_error

cur = importlib.import_module("mcp_servers.currency_server")


def test_same_currency_is_identity():
    result = cur.convert_currency(250, "EUR", "eur")
    assert result["source"] == "identity"
    assert result["rate"] == 1
    assert result["converted"] == pytest.approx(250)


def test_offline_usd_to_eur(offline):
    result = cur.convert_currency(100, "USD", "EUR")
    assert not has_error(result), result
    assert result["source"] == "fallback"
    assert result["from"] == "USD" and result["to"] == "EUR"
    assert result["converted"] == pytest.approx(92.0, abs=0.01)


def test_offline_reverse_and_cross_rates(offline):
    assert cur.convert_currency(92, "EUR", "USD")["converted"] == pytest.approx(100, abs=0.01)
    # cross rate through USD: 1 EUR = 9.8 / 0.92 MAD
    assert cur.convert_currency(10, "eur", "mad")["converted"] == pytest.approx(10 * 9.8 / 0.92, abs=0.01)


@pytest.mark.parametrize("args", [(100, "USD", "XYZ"), (100, "ABC", "EUR"), (-5, "USD", "EUR")])
def test_bad_input_returns_error(offline, args):
    assert has_error(cur.convert_currency(*args))


@pytest.mark.live
def test_live_ecb_rate(online):
    result = cur.convert_currency(100, "USD", "EUR")
    assert result["source"] == "ecb", result
    assert 50 < result["converted"] < 150


@pytest.mark.live
def test_live_currency_not_in_ecb_still_works(online):
    result = cur.convert_currency(100, "USD", "MAD")  # ECB has no MAD rate
    assert not has_error(result), result
    assert result["converted"] > 0
