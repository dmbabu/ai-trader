"""Bridge between Frappe DocTypes and the pure-Python engine."""
from __future__ import annotations

import frappe

from ai_trader.engine.instruments import Instrument
from ai_trader.engine.risk import AccountState, Position, RiskLimits
from ai_trader.engine.settings import SafetyError, Settings, check_mode

ASSET_CLASS = {"FX": "fx", "Commodity": "commodity", "Equity Index": "equity_index", "Stock": "stock"}
OPEN_SIGNAL_STATUSES = ("Approved",)


def get_settings() -> Settings:
    doc = frappe.get_cached_doc("Trading Settings")
    settings = Settings(
        host=doc.ib_host or "127.0.0.1",
        port=int(doc.ib_port or 4002),
        client_id=int(doc.client_id or 17),
        mode=(doc.trading_mode or "Paper").lower(),
    )
    try:
        check_mode(settings, doc.live_confirmation or "")
    except SafetyError as e:
        frappe.throw(str(e), title="Safety check")
    return settings


def get_limits() -> RiskLimits:
    rp = frappe.get_cached_doc("Risk Profile")
    try:
        return RiskLimits(
            risk_per_trade_pct=rp.risk_per_trade_pct,
            max_daily_loss_pct=rp.max_daily_loss_pct,
            max_drawdown_pct=rp.max_drawdown_pct,
            max_open_positions=rp.max_open_positions,
            max_positions_per_asset_class=rp.max_positions_per_asset_class,
            max_gross_leverage=rp.max_gross_leverage,
            min_reward_risk=rp.min_reward_risk,
        )
    except ValueError as e:
        frappe.throw(str(e), title="Risk Profile")


def to_engine_instrument(doc) -> Instrument:
    return Instrument(
        key=doc.instrument_key,
        type=doc.instrument_type.lower(),
        asset_class=ASSET_CLASS[doc.asset_class],
        symbol=doc.symbol or "",
        pair=(doc.pair or "").replace(".", "").replace("/", "").upper(),
        exchange=doc.exchange or "",
        currency=doc.currency or "USD",
        multiplier=float(doc.multiplier or 1),
    )


def get_instruments(enabled_only: bool = True) -> dict[str, Instrument]:
    filters = {"enabled": 1} if enabled_only else {}
    names = frappe.get_all("Trading Instrument", filters=filters, pluck="name")
    return {n: to_engine_instrument(frappe.get_cached_doc("Trading Instrument", n)) for n in names}


def account_state(instruments: dict[str, Instrument], exclude_signal: str | None = None) -> AccountState:
    """Account state for the risk gate.

    Equity comes from the last IBKR sync, falling back to the capital in the
    Risk Profile. Until order placement exists, approved signals stand in for
    open positions.
    """
    ts = frappe.get_cached_doc("Trading Settings")
    rp = frappe.get_cached_doc("Risk Profile")
    equity = float(ts.net_liquidation or rp.trading_capital or 0)
    peak = max(float(ts.peak_equity or 0), equity)
    day_start = float(ts.day_start_equity or 0) or equity

    positions = []
    for s in frappe.get_all("Trade Signal",
                            filters={"status": ["in", OPEN_SIGNAL_STATUSES], "name": ["!=", exclude_signal or ""]},
                            fields=["instrument", "entry_price", "quantity"]):
        inst = instruments.get(s.instrument)
        if inst:
            positions.append(Position(inst.key, inst.asset_class,
                                      inst.usd_notional(s.entry_price, s.quantity or 0)))
    return AccountState(equity=equity, peak_equity=peak, day_start_equity=day_start,
                        positions=tuple(positions), halted=bool(rp.trading_halted))


def halt_trading(reason: str) -> None:
    frappe.db.set_single_value("Risk Profile", {"trading_halted": 1, "halted_reason": reason})
    frappe.clear_document_cache("Risk Profile", "Risk Profile")


def bars_dir() -> str:
    return frappe.get_site_path("private", "ai_trader", "bars")
