"""Instrument definitions and USD value per point."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Instrument:
    key: str
    type: str  # forex | future | stock
    asset_class: str
    symbol: str = ""
    pair: str = ""
    exchange: str = ""
    currency: str = "USD"
    multiplier: float = 1.0

    @property
    def base(self) -> str:
        return self.pair[:3] if self.type == "forex" else self.symbol

    @property
    def quote(self) -> str:
        return self.pair[3:] if self.type == "forex" else self.currency

    def usd_per_point(self, price: float) -> float:
        """USD value of a 1.0 price move for one unit (share, contract, or currency unit)."""
        if self.type == "forex":
            if self.quote == "USD":
                return 1.0
            if self.base == "USD":
                return 1.0 / price
            raise ValueError(f"{self.key}: cross pairs without USD are not supported yet")
        if self.currency != "USD":
            raise ValueError(f"{self.key}: non-USD instruments are not supported yet")
        return self.multiplier

    def usd_notional(self, price: float, quantity: float) -> float:
        """Gross USD exposure of a position."""
        if self.type == "forex":
            return abs(quantity) * (price if self.quote == "USD" else 1.0)
        return abs(quantity) * price * self.multiplier


DEFAULT_INSTRUMENTS = [
    Instrument("EURUSD", "forex", "fx", pair="EURUSD", exchange="IDEALPRO"),
    Instrument("GBPUSD", "forex", "fx", pair="GBPUSD", exchange="IDEALPRO"),
    Instrument("USDJPY", "forex", "fx", pair="USDJPY", exchange="IDEALPRO"),
    Instrument("MGC", "future", "commodity", symbol="MGC", exchange="COMEX", multiplier=10),
    Instrument("MES", "future", "equity_index", symbol="MES", exchange="CME", multiplier=5),
    Instrument("M6E", "future", "fx", symbol="M6E", exchange="CME", multiplier=12500),
    Instrument("AAPL", "stock", "stock", symbol="AAPL", exchange="SMART"),
    Instrument("MSFT", "stock", "stock", symbol="MSFT", exchange="SMART"),
]
