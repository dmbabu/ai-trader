import pytest

from trader.broker.connection import verify_accounts
from trader.settings import LIVE_CONFIRM_PHRASE, SafetyError, load_settings


def env(**kw):
    base = {"IB_PORT": "4002", "TRADER_MODE": "paper"}
    base.update(kw)
    return base


def test_default_is_paper_gateway():
    s = load_settings({})
    assert s.mode == "paper" and s.port == 4002 and not s.is_live


@pytest.mark.parametrize("port", ["4001", "7496"])
def test_paper_mode_refuses_live_ports(port):
    with pytest.raises(SafetyError):
        load_settings(env(IB_PORT=port))


def test_live_mode_needs_exact_phrase():
    with pytest.raises(SafetyError):
        load_settings(env(IB_PORT="4001", TRADER_MODE="live", TRADER_LIVE_CONFIRM="yes"))


def test_live_mode_refuses_paper_port():
    with pytest.raises(SafetyError):
        load_settings(env(IB_PORT="4002", TRADER_MODE="live", TRADER_LIVE_CONFIRM=LIVE_CONFIRM_PHRASE))


def test_live_mode_with_phrase_and_live_port():
    s = load_settings(env(IB_PORT="4001", TRADER_MODE="live", TRADER_LIVE_CONFIRM=LIVE_CONFIRM_PHRASE))
    assert s.is_live


def test_unknown_mode_rejected():
    with pytest.raises(SafetyError):
        load_settings(env(TRADER_MODE="yolo"))


def test_paper_mode_rejects_real_account():
    s = load_settings({})
    verify_accounts(s, ["DU1234567"])
    with pytest.raises(SafetyError):
        verify_accounts(s, ["U7654321"])
    with pytest.raises(SafetyError):
        verify_accounts(s, [])
