"""Download historical bars from IBKR into the local BarStore.

IBKR caps how much history one request may return per bar size, and throttles
requests (about 60 per 10 minutes for small bars). So we walk backwards in
chunks and wait between requests.
"""
from __future__ import annotations

import asyncio
import logging
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pandas as pd

from ai_trader.engine.broker.contracts import history_contract, what_to_show
from ai_trader.engine.data.store import BarStore
from ai_trader.engine.instruments import Instrument

log = logging.getLogger(__name__)

_UNIT_DAYS = {"D": 1, "W": 7, "M": 30, "Y": 365}


@dataclass(frozen=True)
class BackfillSpec:
    bar_size: str        # IBKR wording, e.g. "1 day", "1 hour"
    duration_years: int
    chunk: str           # per-request duration, e.g. "1 Y", "1 M"


def chunk_days(chunk: str) -> int:
    """'1 M' -> 30, '1 Y' -> 365 (approximate, used only to step the end date)."""
    n, unit = chunk.split()
    return int(n) * _UNIT_DAYS[unit.upper()]


def plan_chunks(spec: BackfillSpec, now: datetime) -> list[datetime]:
    """End timestamps for each request, newest first."""
    step = chunk_days(spec.chunk)
    count = math.ceil(spec.duration_years * 365 / step)
    return [now - timedelta(days=step * i) for i in range(count)]


async def _request(ib, contract, end, duration: str, spec: BackfillSpec, show: str) -> pd.DataFrame:
    from ib_async import util

    bars = await ib.reqHistoricalDataAsync(
        contract,
        endDateTime=end,
        durationStr=duration,
        barSizeSetting=spec.bar_size,
        whatToShow=show,
        useRTH=False,
        formatDate=2,  # UTC
    )
    return util.df(bars) if bars else pd.DataFrame()


async def backfill_instrument(ib, store: BarStore, inst: Instrument, spec: BackfillSpec,
                              pacing_seconds: float = 10.0) -> int:
    contract = history_contract(inst)
    qualified = await ib.qualifyContractsAsync(contract)
    if not qualified or not getattr(qualified[0], "conId", 0):
        log.error("%s: IBKR could not find this contract, skipping", inst.key)
        return 0
    show = what_to_show(inst)

    if inst.type == "future":
        # Continuous futures only accept an empty end date, so one request.
        duration = f"{spec.duration_years} Y" if spec.bar_size == "1 day" else spec.chunk
        if duration != f"{spec.duration_years} Y":
            log.warning("%s: continuous futures give only %s of %s bars", inst.key, duration, spec.bar_size)
        df = await _request(ib, contract, "", duration, spec, show)
        total = store.write(inst.key, spec.bar_size, df)
        log.info("%s %s: %d new bars, %d stored", inst.key, spec.bar_size, len(df), total)
        return total

    total = 0
    ends = plan_chunks(spec, datetime.now(timezone.utc))
    for i, end in enumerate(ends):
        df = await _request(ib, contract, end, spec.chunk, spec, show)
        total = store.write(inst.key, spec.bar_size, df)
        log.info("%s %s chunk %d/%d ending %s: %d bars (%d stored)",
                 inst.key, spec.bar_size, i + 1, len(ends), end.date(), len(df), total)
        if df.empty:
            log.info("%s: no older data, stopping", inst.key)
            break
        if i < len(ends) - 1:
            await asyncio.sleep(pacing_seconds)
    return total
