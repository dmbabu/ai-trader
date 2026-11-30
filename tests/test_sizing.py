import pytest

from ai_trader.engine.risk.sizing import position_size


def test_micro_gold(instruments):
    # 0.5% of 20,000 = 100 USD; 10 USD stop x 10 oz = 100 USD per contract
    assert position_size(20_000, 0.5, 2000, 1990, instruments["MGC"]) == 1


def test_micro_eurusd_future(instruments):
    # 50 pips x 12,500 = 62.50 USD per contract
    assert position_size(10_000, 0.5, 1.1000, 1.0950, instruments["M6E"]) == 0
    assert position_size(10_000, 1.0, 1.1000, 1.0950, instruments["M6E"]) == 1


def test_short_side_is_symmetric(instruments):
    assert position_size(10_000, 1.0, 5000, 5010, instruments["MES"]) == 2  # 50 USD per contract


def test_spot_fx_usd_quote(instruments):
    # 0.5% of 10,000 = 50 USD; 0.0050 stop -> 10,000 EUR
    assert position_size(10_000, 0.5, 1.1000, 1.0950, instruments["EURUSD"]) == 10_000


def test_spot_fx_usd_base_converts_from_jpy(instruments):
    # 1 yen stop at 150 = 1/150 USD per dollar of size -> 50 / (1/150) = 7,500
    assert position_size(10_000, 0.5, 150.0, 149.0, instruments["USDJPY"]) == 7_500


def test_stock(instruments):
    assert position_size(10_000, 0.5, 200, 195, instruments["AAPL"]) == 10


def test_zero_distance_is_an_error(instruments):
    with pytest.raises(ValueError):
        position_size(10_000, 0.5, 100, 100, instruments["AAPL"])


def test_no_equity_no_size(instruments):
    assert position_size(0, 0.5, 200, 195, instruments["AAPL"]) == 0
