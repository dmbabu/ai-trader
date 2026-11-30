import pytest

from ai_trader.engine.risk.gate import AccountState, Position, RiskGate, TradeProposal


@pytest.fixture
def gate(limits, instruments):
    return RiskGate(limits, instruments)


def acct(equity=20_000, peak=None, day_start=None, positions=(), halted=False):
    return AccountState(equity=equity, peak_equity=peak or equity,
                        day_start_equity=day_start or equity, positions=tuple(positions), halted=halted)


GOLD_LONG = TradeProposal("MGC", "long", entry=2000, stop=1990, target=2020)


def test_good_trade_is_approved_and_sized(gate):
    d = gate.evaluate(GOLD_LONG, acct())
    assert d.approved and d.quantity == 1 and d.risk_usd == 100 and d.reward_risk == 2


def test_short_trade(gate):
    # 20 point stop x 5 USD = 100 USD per contract; 25,000 notional on 20,000 equity
    d = gate.evaluate(TradeProposal("MES", "short", 5000, 5020, 4960), acct(20_000))
    assert d.approved and d.quantity == 1 and d.risk_usd == 100


def test_not_on_allow_list(gate):
    d = gate.evaluate(TradeProposal("TSLA", "long", 100, 95, 110), acct())
    assert not d.approved and "allow-list" in d.reasons[0]


@pytest.mark.parametrize("p", [
    TradeProposal("MGC", "long", 2000, 2010, 2020),   # stop above entry on a long
    TradeProposal("MGC", "long", 2000, 1990, 1980),   # target below entry on a long
    TradeProposal("MGC", "short", 2000, 1990, 1980),  # stop below entry on a short
    TradeProposal("MGC", "sideways", 2000, 1990, 2020),
])
def test_malformed_trades_rejected(gate, p):
    assert not gate.evaluate(p, acct()).approved


def test_low_reward_risk_rejected(gate):
    d = gate.evaluate(TradeProposal("MGC", "long", 2000, 1990, 2010), acct())
    assert not d.approved and any("Reward to risk" in r for r in d.reasons)


def test_daily_loss_limit(gate):
    d = gate.evaluate(GOLD_LONG, acct(equity=19_500, day_start=20_000, peak=20_000))
    assert not d.approved and any("Today's loss" in r for r in d.reasons)


def test_drawdown_halts_everything(gate):
    d = gate.evaluate(GOLD_LONG, acct(equity=17_900, peak=20_000, day_start=17_900))
    assert not d.approved and d.halt


def test_halted_account_rejects(gate):
    d = gate.evaluate(GOLD_LONG, acct(halted=True))
    assert not d.approved and "halted" in d.reasons[0]


def test_duplicate_position_rejected(gate):
    d = gate.evaluate(GOLD_LONG, acct(positions=[Position("MGC", "commodity", 20_000)]))
    assert not d.approved and any("Already holding" in r for r in d.reasons)


def test_asset_class_limit(gate):
    held = [Position("EURUSD", "fx", 1_000), Position("USDJPY", "fx", 1_000)]
    d = gate.evaluate(TradeProposal("M6E", "long", 1.1000, 1.0950, 1.1100), acct(20_000, positions=held))
    assert not d.approved and any("fx positions" in r for r in d.reasons)


def test_open_position_limit(gate, limits):
    held = [Position(f"X{i}", f"c{i}", 100) for i in range(limits.max_open_positions)]
    d = gate.evaluate(GOLD_LONG, acct(positions=held))
    assert not d.approved and any("open positions" in r for r in d.reasons)


def test_leverage_limit(gate):
    held = [Position("MES", "equity_index", 39_000)]
    d = gate.evaluate(GOLD_LONG, acct(positions=held))  # +20,000 notional on 20,000 equity
    assert not d.approved and any("leverage" in r for r in d.reasons)


def test_stop_too_wide_for_small_account(gate):
    d = gate.evaluate(TradeProposal("MGC", "long", 2000, 1900, 2200), acct(5_000))
    assert not d.approved and any("too wide" in r for r in d.reasons)
