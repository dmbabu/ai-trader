from __future__ import annotations

import math

from ai_trader.engine.instruments import Instrument


def position_size(equity: float, risk_pct: float, entry: float, stop: float,
                  inst: Instrument) -> int:
    """Largest whole quantity whose loss at the stop stays within risk_pct of equity.

    Returns 0 when even one unit would risk too much (common with small accounts
    and full-size futures, which is why the plan uses micro contracts).
    """
    if equity <= 0:
        return 0
    distance = abs(entry - stop)
    if distance == 0:
        raise ValueError("entry and stop are equal; a stop distance is required")
    budget = equity * risk_pct / 100
    loss_per_unit = distance * inst.usd_per_point(entry)
    return max(0, math.floor(budget / loss_per_unit + 1e-9))
