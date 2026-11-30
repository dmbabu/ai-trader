"""Instrument definitions loaded from config/instruments.yaml."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from trader.settings import CONFIG_DIR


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


@dataclass(frozen=True)
class BackfillSpec:
    bar_size: str
    duration_years: int
    chunk: str


def load_instruments(path: Path | None = None) -> dict[str, Instrument]:
    raw = yaml.safe_load((path or CONFIG_DIR / "instruments.yaml").read_text())
    out: dict[str, Instrument] = {}
    for item in raw["instruments"]:
        inst = Instrument(**item)
        if inst.key in out:
            raise ValueError(f"Duplicate instrument key {inst.key}")
        out[inst.key] = inst
    return out


def load_backfill_specs(path: Path | None = None) -> list[BackfillSpec]:
    raw = yaml.safe_load((path or CONFIG_DIR / "instruments.yaml").read_text())
    return [BackfillSpec(**b) for b in raw.get("backfill", [])]
