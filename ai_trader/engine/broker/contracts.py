"""Turn config instruments into ib_async contracts."""
from __future__ import annotations

from ib_async import ContFuture, Contract, Forex, Stock

from ai_trader.engine.instruments import Instrument


def history_contract(inst: Instrument) -> Contract:
    """Contract used for historical data. Futures use IBKR's continuous contract."""
    if inst.type == "forex":
        return Forex(inst.pair)
    if inst.type == "stock":
        return Stock(inst.symbol, inst.exchange or "SMART", inst.currency)
    if inst.type == "future":
        return ContFuture(inst.symbol, inst.exchange, currency=inst.currency)
    raise ValueError(f"Unknown instrument type {inst.type!r} for {inst.key}")


def what_to_show(inst: Instrument) -> str:
    # IBKR has no TRADES data for spot FX; MIDPOINT is the standard choice.
    return "MIDPOINT" if inst.type == "forex" else "TRADES"
