from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml

from trader.settings import CONFIG_DIR


@dataclass(frozen=True)
class RiskLimits:
    risk_per_trade_pct: float
    max_daily_loss_pct: float
    max_drawdown_pct: float
    max_open_positions: int
    max_positions_per_asset_class: int
    max_gross_leverage: float
    min_reward_risk: float

    def __post_init__(self) -> None:
        # Guard rails on the guard rails: refuse obviously dangerous configs.
        if not 0 < self.risk_per_trade_pct <= 2:
            raise ValueError("risk_per_trade_pct must be in (0, 2]")
        if not 0 < self.max_daily_loss_pct <= 10:
            raise ValueError("max_daily_loss_pct must be in (0, 10]")
        if not 0 < self.max_drawdown_pct <= 50:
            raise ValueError("max_drawdown_pct must be in (0, 50]")
        if self.max_open_positions < 1 or self.max_positions_per_asset_class < 1:
            raise ValueError("position limits must be at least 1")
        if not 0 < self.max_gross_leverage <= 10:
            raise ValueError("max_gross_leverage must be in (0, 10]")
        if self.min_reward_risk < 0:
            raise ValueError("min_reward_risk cannot be negative")


def load_limits(path: Path | None = None) -> RiskLimits:
    raw = yaml.safe_load((path or CONFIG_DIR / "risk.yaml").read_text())
    expected = {f.name for f in fields(RiskLimits)}
    missing, extra = expected - raw.keys(), raw.keys() - expected
    if missing or extra:
        raise ValueError(f"risk.yaml keys wrong. Missing: {sorted(missing)}, unknown: {sorted(extra)}")
    return RiskLimits(**raw)
