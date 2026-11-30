"""The risk gate: every trade proposal passes here before any order exists.

Pure functions over plain data. No broker calls, no AI, no I/O, so it is easy
to test and hard to bypass.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ai_trader.engine.instruments import Instrument
from ai_trader.engine.risk.limits import RiskLimits
from ai_trader.engine.risk.sizing import position_size


@dataclass(frozen=True)
class TradeProposal:
    key: str
    direction: str  # "long" or "short"
    entry: float
    stop: float
    target: float
    reason: str = ""


@dataclass(frozen=True)
class Position:
    key: str
    asset_class: str
    usd_notional: float


@dataclass(frozen=True)
class AccountState:
    equity: float
    peak_equity: float
    day_start_equity: float
    positions: tuple[Position, ...] = ()
    halted: bool = False  # set after a drawdown breach; cleared only by hand


@dataclass(frozen=True)
class Decision:
    approved: bool
    quantity: int = 0
    risk_usd: float = 0.0
    reward_risk: float = 0.0
    reasons: list[str] = field(default_factory=list)
    halt: bool = False  # caller must persist this and stop all strategies


class RiskGate:
    def __init__(self, limits: RiskLimits, instruments: dict[str, Instrument]):
        self.limits = limits
        self.instruments = instruments

    def evaluate(self, p: TradeProposal, acct: AccountState) -> Decision:
        L = self.limits
        reasons: list[str] = []

        if acct.halted:
            return Decision(False, reasons=["Trading is halted; reset it by hand after review"])

        drawdown = (acct.peak_equity - acct.equity) / acct.peak_equity * 100 if acct.peak_equity > 0 else 0
        if drawdown >= L.max_drawdown_pct:
            return Decision(False, halt=True, reasons=[
                f"Drawdown {drawdown:.1f}% reached the {L.max_drawdown_pct}% limit; halting"])

        inst = self.instruments.get(p.key)
        if inst is None:
            return Decision(False, reasons=[f"{p.key} is not on the instrument allow-list"])

        # Shape of the trade: stop and target on the correct sides of entry.
        if p.direction not in {"long", "short"}:
            return Decision(False, reasons=[f"Unknown direction {p.direction!r}"])
        sign = 1 if p.direction == "long" else -1
        if (p.entry - p.stop) * sign <= 0:
            return Decision(False, reasons=["Stop must be below entry for longs and above for shorts"])
        if (p.target - p.entry) * sign <= 0:
            return Decision(False, reasons=["Target must be above entry for longs and below for shorts"])

        rr = abs(p.target - p.entry) / abs(p.entry - p.stop)
        if rr < L.min_reward_risk:
            reasons.append(f"Reward to risk {rr:.2f} is below the {L.min_reward_risk} minimum")

        daily_loss = (acct.day_start_equity - acct.equity) / acct.day_start_equity * 100 \
            if acct.day_start_equity > 0 else 0
        if daily_loss >= L.max_daily_loss_pct:
            reasons.append(f"Today's loss {daily_loss:.1f}% reached the {L.max_daily_loss_pct}% limit")

        if any(pos.key == p.key for pos in acct.positions):
            reasons.append(f"Already holding {p.key}")
        if len(acct.positions) >= L.max_open_positions:
            reasons.append(f"Already at {L.max_open_positions} open positions")
        same_class = sum(1 for pos in acct.positions if pos.asset_class == inst.asset_class)
        if same_class >= L.max_positions_per_asset_class:
            reasons.append(f"Already at {L.max_positions_per_asset_class} {inst.asset_class} positions")

        qty = position_size(acct.equity, L.risk_per_trade_pct, p.entry, p.stop, inst)
        if qty == 0:
            reasons.append("Stop is too wide for this account: even 1 unit risks more than the limit")

        gross = sum(pos.usd_notional for pos in acct.positions) + inst.usd_notional(p.entry, qty)
        if acct.equity > 0 and gross / acct.equity > L.max_gross_leverage:
            reasons.append(f"Gross leverage would be {gross / acct.equity:.2f}x, "
                           f"above the {L.max_gross_leverage}x limit")

        risk_usd = qty * abs(p.entry - p.stop) * inst.usd_per_point(p.entry)
        if reasons:
            return Decision(False, quantity=0, reward_risk=rr, reasons=reasons)
        return Decision(True, quantity=qty, risk_usd=round(risk_usd, 2), reward_risk=round(rr, 2),
                        reasons=["All checks passed"])
