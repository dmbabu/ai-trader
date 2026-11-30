import pytest

from ai_trader.engine.instruments import Instrument
from ai_trader.engine.risk.limits import RiskLimits


@pytest.fixture
def instruments():
    return {
        "EURUSD": Instrument(key="EURUSD", type="forex", pair="EURUSD", asset_class="fx"),
        "USDJPY": Instrument(key="USDJPY", type="forex", pair="USDJPY", asset_class="fx"),
        "MGC": Instrument(key="MGC", type="future", symbol="MGC", exchange="COMEX",
                          multiplier=10, asset_class="commodity"),
        "MES": Instrument(key="MES", type="future", symbol="MES", exchange="CME",
                          multiplier=5, asset_class="equity_index"),
        "M6E": Instrument(key="M6E", type="future", symbol="M6E", exchange="CME",
                          multiplier=12500, asset_class="fx"),
        "AAPL": Instrument(key="AAPL", type="stock", symbol="AAPL", exchange="SMART",
                           asset_class="stock"),
    }


@pytest.fixture
def limits():
    return RiskLimits(risk_per_trade_pct=0.5, max_daily_loss_pct=2.0, max_drawdown_pct=10.0,
                      max_open_positions=5, max_positions_per_asset_class=2,
                      max_gross_leverage=2.0, min_reward_risk=1.5)
