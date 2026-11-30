import pytest

from ai_trader.engine.broker.connection import verify_accounts
from ai_trader.engine.settings import LIVE_CONFIRM_PHRASE, SafetyError, Settings, check_mode


def test_default_is_paper_gateway():
    s = Settings()
    check_mode(s)
    assert s.mode == "paper" and s.port == 4002 and not s.is_live


@pytest.mark.parametrize("port", [4001, 7496])
def test_paper_mode_refuses_live_ports(port):
    with pytest.raises(SafetyError):
        check_mode(Settings(port=port))


def test_live_mode_needs_exact_phrase():
    with pytest.raises(SafetyError):
        check_mode(Settings(port=4001, mode="live"), "yes")


def test_live_mode_refuses_paper_port():
    with pytest.raises(SafetyError):
        check_mode(Settings(port=4002, mode="live"), LIVE_CONFIRM_PHRASE)


def test_live_mode_with_phrase_and_live_port():
    check_mode(Settings(port=4001, mode="live"), LIVE_CONFIRM_PHRASE)


def test_unknown_mode_rejected():
    with pytest.raises(SafetyError):
        check_mode(Settings(mode="yolo"))


def test_paper_mode_rejects_real_account():
    s = Settings()
    verify_accounts(s, ["DU1234567"])
    with pytest.raises(SafetyError):
        verify_accounts(s, ["U7654321"])
    with pytest.raises(SafetyError):
        verify_accounts(s, [])
